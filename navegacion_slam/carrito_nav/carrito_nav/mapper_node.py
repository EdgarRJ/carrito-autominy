"""Nodo de mapeo: rejilla de ocupación 2D en orb_map con el LiDAR y la pose del EKF.

Entradas:  /sensors/scan (LaserScan), /nav/odom (pose filtrada)
Salidas:   /nav/map (OccupancyGrid, latched, ~1 Hz)
           /nav/map_ref (OccupancyGrid, latched) el mapa cargado, sin cambios: con él se ubica el EKF
Servicios: /nav/guardar_mapa (Trigger) -> <map_dir>/<map_name>.{pgm,yaml,npz}
Parámetros clave: map_load (nombre a cargar al iniciar), update (seguir actualizando con el LiDAR)
"""
import array
import math
import os

import rclpy
from nav_msgs.msg import OccupancyGrid, Odometry
from std_msgs.msg import Float64MultiArray
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import LaserScan
from std_srvs.srv import Trigger
from tf2_ros import Buffer, TransformException, TransformListener

from .geom import yaw_from_quat
from .grid import GridMap
from .lidar import sin_carro


class MapperNode(Node):
    def __init__(self):
        super().__init__("mapper_nav")
        p = self.declare_parameter
        self.map_frame = p("map_frame", "orb_map").value
        self.base_frame = p("base_frame", "base_link").value
        self.map_dir = os.path.expanduser(p("map_dir", "~/carrito_nav/mapas").value)
        self.map_name = p("map_name", "lab").value
        self.update = p("update", True).value
        self.max_range = p("max_range", 6.0).value
        self.max_std = p("max_pose_std", 0.15).value          # no integrar si la pose es dudosa
        self.max_yaw_rate = p("max_yaw_rate", 0.8).value      # no integrar en giros rápidos
        self.max_pose_age = p("max_pose_age", 0.3).value
        # Con un mapa cargado (navegar): no actualizar si el LiDAR casi no coincide con el mapa guardado: el carro está
        # mal ubicado y pintaría paredes donde no van (10-dic con lab4: 0.25-0.5).
        self.min_score = p("min_lidar_score", 0.5).value
        self.score, self.score_t = None, 0.0
        self.fallback_laser = p("fallback_base_to_laser", [0.14, 0.0, math.pi]).value  # x y yaw (URDF)
        res = p("resolution", 0.05).value
        size = p("size_m", 40.0).value
        self.grid = GridMap(res, size)
        load = p("map_load", "").value
        if load:
            base = load if os.path.isabs(load) else os.path.join(self.map_dir, load)
            self.grid.load(base, size_m=size)
            self.get_logger().info("Mapa cargado: %s (%.0f%% conocido)" % (base, 100.0 * self.grid.touched.mean()))

        self.pose = None
        self.pose_time = None
        self.pose_std = math.inf
        self.prev_pose = None
        self.yaw_rate = 0.0
        self.sensor = None
        self.n_scans = 0
        self.last_used = None
        self.tf_buf = Buffer()
        self.tf_listener = TransformListener(self.tf_buf, self)
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.pub = self.create_publisher(OccupancyGrid, "/nav/map", latched)
        self.create_subscription(Odometry, p("odom_topic", "/nav/odom").value, self.on_odom, 20)
        self.create_subscription(LaserScan, p("scan_topic", "/sensors/scan").value, self.on_scan, qos_profile_sensor_data)
        self.create_subscription(Float64MultiArray, "/nav/ekf_info", self.on_info, 10)
        self.cargado = bool(load)
        self.create_service(Trigger, "/nav/guardar_mapa", self.on_save)
        self.create_timer(1.0 / p("publish_hz", 1.0).value, self.publish)
        self.publish()
        if load:
            self.ref_pub = self.create_publisher(OccupancyGrid, "/nav/map_ref", latched)
            self.ref_pub.publish(self.grid_msg())

    def on_info(self, m):
        if len(m.data) > 6:
            self.score, self.score_t = float(m.data[6]), self.get_clock().now().nanoseconds * 1e-9

    def on_odom(self, m):
        now = Time.from_msg(m.header.stamp).nanoseconds * 1e-9
        pose = (m.pose.pose.position.x, m.pose.pose.position.y, yaw_from_quat(m.pose.pose.orientation))
        if self.prev_pose is not None and now > self.prev_pose[1]:
            dth = math.atan2(math.sin(pose[2] - self.prev_pose[0][2]), math.cos(pose[2] - self.prev_pose[0][2]))
            dt = now - self.prev_pose[1]
            if dt > 0.02:
                self.yaw_rate = dth / dt
                self.prev_pose = (pose, now)
        else:
            self.prev_pose = (pose, now)
        c = m.pose.covariance
        self.pose_std = math.sqrt(max(c[0], c[7]))
        self.pose = pose
        self.pose_time = self.get_clock().now()

    def laser_pose(self, frame):
        if self.sensor is None:
            try:
                t = self.tf_buf.lookup_transform(self.base_frame, frame, Time())
                self.sensor = (t.transform.translation.x, t.transform.translation.y, yaw_from_quat(t.transform.rotation))
                self.get_logger().info("LiDAR en base_link: (%.3f, %.3f, %.0f°) desde TF" % (
                    self.sensor[0], self.sensor[1], math.degrees(self.sensor[2])))
            except TransformException:
                self.sensor = tuple(self.fallback_laser)
                self.get_logger().warn("Sin TF %s->%s; uso fallback_base_to_laser %s" % (
                    self.base_frame, frame, self.fallback_laser))
        return self.sensor

    def on_scan(self, m):
        if not self.update or self.pose is None:
            return
        age = (self.get_clock().now() - self.pose_time).nanoseconds * 1e-9
        if age > self.max_pose_age or self.pose_std > self.max_std or abs(self.yaw_rate) > self.max_yaw_rate:
            return
        if self.cargado and self.score is not None and self.score < self.min_score:
            return
        # Quieto, el mismo escaneo repetido no aporta: solo uno cada medio segundo
        now, q = self.get_clock().now().nanoseconds * 1e-9, self.last_used
        if q is not None and now - q[1] < 0.5 and math.hypot(self.pose[0] - q[0][0], self.pose[1] - q[0][1]) < 0.02 \
                and abs(math.remainder(self.pose[2] - q[0][2], math.tau)) < 0.02:
            return
        self.last_used = (self.pose, now)
        sensor = self.laser_pose(m.header.frame_id)
        ranges = sin_carro(m.ranges, m.angle_min, m.angle_increment, sensor[2])
        self.grid.integrate_scan(self.pose, sensor, ranges, m.angle_min,
                                 m.angle_increment, m.range_min, m.range_max, self.max_range)
        self.n_scans += 1

    def publish(self):
        self.pub.publish(self.grid_msg())

    def grid_msg(self):
        g = OccupancyGrid()
        g.header.stamp = self.get_clock().now().to_msg()
        g.header.frame_id = self.map_frame
        g.info.resolution = float(self.grid.res)
        # solo la parte conocida (más 1 m): la rejilla completa de 40 x 40 m son 640 kB por mensaje
        ny, nx = self.grid.shape
        y0, y1, x0, x1 = self.grid.bounds(margin=20) or (ny // 2 - 20, ny // 2 + 20, nx // 2 - 20, nx // 2 + 20)
        g.info.width, g.info.height = int(x1 - x0), int(y1 - y0)
        g.info.origin.position.x = float(self.grid.origin[0] + x0 * self.grid.res)
        g.info.origin.position.y = float(self.grid.origin[1] + y0 * self.grid.res)
        g.info.origin.orientation.w = 1.0
        g.data = array.array("b", self.grid.occupancy(y0, y1, x0, x1).reshape(-1).tobytes())
        return g

    def on_save(self, req, res):
        try:
            base = self.grid.save(os.path.join(self.map_dir, self.map_name))
            res.success, res.message = True, "mapa guardado en %s.{pgm,yaml,npz} (%d scans)" % (base, self.n_scans)
        except Exception as e:  # noqa: BLE001
            res.success, res.message = False, str(e)
        self.get_logger().info(res.message)
        return res


def main():
    rclpy.init()
    n = MapperNode()
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass
    finally:
        n.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
