"""Hace que el carro de Gazebo se vea por ROS igual que el carro real.

Imita lo que hace el NUC (código leído del respaldo del 17-nov):
  hardware_calibration  velocidad normalizada x 2.0 = m/s; por debajo de 0.05 m/s manda 0.
                        Dirección: +1 = 0.512 rad a la izquierda, -1 = 0.498 rad a la derecha.
  emergency_stop        frena si el LiDAR ve algo en un cono de ±0.35 rad a menos de 0.52 m (adelante)
                        o entre 0.28 y 0.73 m (atrás), medido desde el LiDAR.
  odometry              integra velocidad y dirección con distancia entre ejes 0.27 (la real es ~0.255):
                        por eso el giro de /sensors/odom sale ~6 % corto.

Entradas (ROS):  /actuators/speed_normalized, /actuators/steering_normalized
Entradas (gz):   /sim/wheel_odom, /sim/scan, /sim/camera/depth_image, /sim/camera/camera_info, /sim/ground_truth_world
Salidas:         /sim/cmd_vel (a Gazebo), /sensors/odom + TF odom->base_link, /sensors/scan,
                 /sensors/camera/color/camera_info,
                 /sensors/camera/aligned_depth_to_color/{image_raw (16UC1, mm), camera_info}
Solo métricas (no existen en el carro):  /sim/ground_truth (pose real, en el marco orb_map)
                                         /sim/freno (Bool: el freno de emergencia está activo)
"""
import array
import math

import numpy as np
import rclpy
from autominy_msgs.msg import NormalizedSpeedCommand, NormalizedSteeringCommand
from geometry_msgs.msg import TransformStamped, Twist
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CameraInfo, Image, LaserScan
from std_msgs.msg import Bool
from tf2_ros import TransformBroadcaster


def wrap(a):
    return math.atan2(math.sin(a), math.cos(a))


def yaw_de(q):
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


class Adaptador(Node):
    def __init__(self):
        super().__init__("adaptador")
        p = self.declare_parameter
        self.gain = p("speed_gain", 2.0).value            # m/s por unidad normalizada (hardware_calibration)
        self.deadband = p("deadband", 0.05).value         # m/s
        self.L = p("wheelbase", 0.255).value
        self.left, self.right = p("max_left", 0.512).value, p("max_right", 0.498).value
        self.estop_on = p("freno_emergencia", True).value
        self.front_dist = p("brake_distance", 0.45).value + 0.07
        self.back_min, self.back_max = 0.28, p("brake_distance_back", 0.45).value + 0.28
        self.half_cone = p("cono", 0.35).value
        # errores de la odometría de ruedas
        self.k_v = p("odom_scale", 1.02).value
        self.k_w = p("odom_yaw_scale", 0.255 / 0.27).value
        # profundidad de la D435: ruido que crece con la distancia al cuadrado
        self.depth_noise = p("depth_noise", 0.003).value
        self.depth_max = p("depth_max", 8.0).value
        self.rng = np.random.default_rng(7)

        self.speed = self.steer = 0.0
        self.ahead = self.behind = False
        self.prev = None
        self.odo = [0.0, 0.0, 0.0]
        self.gt0 = None

        self.cmd_pub = self.create_publisher(Twist, "/sim/cmd_vel", 10)
        self.odom_pub = self.create_publisher(Odometry, "/sensors/odom", 10)
        self.scan_pub = self.create_publisher(LaserScan, "/sensors/scan", 10)
        self.depth_pub = self.create_publisher(Image, "/sensors/camera/aligned_depth_to_color/image_raw", 5)
        self.info_pub = self.create_publisher(CameraInfo, "/sensors/camera/color/camera_info", 5)
        self.dinfo_pub = self.create_publisher(CameraInfo, "/sensors/camera/aligned_depth_to_color/camera_info", 5)
        self.gt_pub = self.create_publisher(Odometry, "/sim/ground_truth", 10)
        self.estop_pub = self.create_publisher(Bool, "/sim/freno", 10)
        self.tf = TransformBroadcaster(self)
        self.create_subscription(NormalizedSpeedCommand, "/actuators/speed_normalized", self.on_speed, 1)
        self.create_subscription(NormalizedSteeringCommand, "/actuators/steering_normalized", self.on_steer, 1)
        self.create_subscription(Odometry, "/sim/wheel_odom", self.on_wheel, 20)
        self.create_subscription(LaserScan, "/sim/scan", self.on_scan, qos_profile_sensor_data)
        self.create_subscription(Image, "/sim/camera/depth_image", self.on_depth, 5)
        self.create_subscription(CameraInfo, "/sim/camera/camera_info", self.on_info, 5)
        self.create_subscription(Odometry, "/sim/ground_truth_world", self.on_gt, 20)
        self.create_timer(0.02, self.send_cmd)

    # ---------- actuadores ----------
    def on_speed(self, m):
        self.speed = max(-1.0, min(1.0, m.value))

    def on_steer(self, m):
        self.steer = max(-1.0, min(1.0, m.value))

    def send_cmd(self):
        v = self.speed * self.gain
        if abs(v) < self.deadband:
            v = 0.0
        stop = self.estop_on and ((v > 0 and self.ahead) or (v < 0 and self.behind))
        self.estop_pub.publish(Bool(data=stop))
        if stop:
            v = 0.0
        delta = self.steer * (self.left if self.steer >= 0 else self.right)
        t = Twist()
        t.linear.x = v
        t.angular.z = v * math.tan(delta) / self.L
        self.cmd_pub.publish(t)

    # ---------- sensores ----------
    def on_scan(self, m):
        self.scan_pub.publish(m)
        r = np.asarray(m.ranges)
        # el LiDAR va montado al revés: el ángulo ±180° del láser es el frente del carro
        a = m.angle_min + m.angle_increment * np.arange(r.size) + math.pi
        a = np.arctan2(np.sin(a), np.cos(a))
        ok = np.isfinite(r)
        self.ahead = bool(np.any(ok & (np.abs(a) < self.half_cone) & (r > 0.07) & (r <= self.front_dist)))
        back = np.abs(a) > math.pi - self.half_cone
        self.behind = bool(np.any(ok & back & (r > self.back_min) & (r <= self.back_max)))

    def on_wheel(self, m):
        cur = (m.pose.pose.position.x, m.pose.pose.position.y, yaw_de(m.pose.pose.orientation))
        if self.prev is not None:
            dx, dy, dth = cur[0] - self.prev[0], cur[1] - self.prev[1], wrap(cur[2] - self.prev[2])
            ds = (dx * math.cos(self.prev[2] + dth / 2) + dy * math.sin(self.prev[2] + dth / 2)) * self.k_v
            dth *= self.k_w
            self.odo[0] += ds * math.cos(self.odo[2] + dth / 2)
            self.odo[1] += ds * math.sin(self.odo[2] + dth / 2)
            self.odo[2] = wrap(self.odo[2] + dth)
        self.prev = cur
        o = Odometry()
        o.header.stamp = m.header.stamp
        o.header.frame_id, o.child_frame_id = "odom", "base_link"
        o.pose.pose.position.x, o.pose.pose.position.y = self.odo[0], self.odo[1]
        o.pose.pose.orientation.z, o.pose.pose.orientation.w = math.sin(self.odo[2] / 2), math.cos(self.odo[2] / 2)
        o.twist.twist.linear.x = m.twist.twist.linear.x * self.k_v
        o.twist.twist.angular.z = m.twist.twist.angular.z * self.k_w
        self.odom_pub.publish(o)
        t = TransformStamped()
        t.header = o.header
        t.child_frame_id = "base_link"
        t.transform.translation.x, t.transform.translation.y = self.odo[0], self.odo[1]
        t.transform.rotation = o.pose.pose.orientation
        self.tf.sendTransform(t)

    def on_depth(self, m):
        z = np.frombuffer(m.data, dtype=np.float32).reshape(m.height, m.width)
        z = np.where(np.isfinite(z), z, 0.0)
        z = z + self.rng.standard_normal(z.shape, dtype=np.float32) * self.depth_noise * z * z
        mm = np.where((z > 0.2) & (z < self.depth_max), z * 1000.0, 0.0).astype(np.uint16)
        out = Image()
        out.header = m.header
        out.header.frame_id = "camera_color_optical_frame"
        out.height, out.width, out.encoding, out.step = m.height, m.width, "16UC1", m.width * 2
        out.data = array.array("B", mm.tobytes())
        self.depth_pub.publish(out)

    def on_info(self, m):
        m.header.frame_id = "camera_color_optical_frame"
        self.info_pub.publish(m)
        self.dinfo_pub.publish(m)

    def on_gt(self, m):
        x, y, th = m.pose.pose.position.x, m.pose.pose.position.y, yaw_de(m.pose.pose.orientation)
        if self.gt0 is None:
            self.gt0 = (x, y, th)
            self.get_logger().info("Pose inicial en el mundo: (%.2f, %.2f, %.0f°)" % (x, y, math.degrees(th)))
        x0, y0, th0 = self.gt0
        c, s = math.cos(th0), math.sin(th0)
        g = Odometry()
        g.header.stamp = m.header.stamp
        g.header.frame_id, g.child_frame_id = "orb_map", "base_link"
        g.pose.pose.position.x = c * (x - x0) + s * (y - y0)
        g.pose.pose.position.y = -s * (x - x0) + c * (y - y0)
        d = wrap(th - th0)
        g.pose.pose.orientation.z, g.pose.pose.orientation.w = math.sin(d / 2), math.cos(d / 2)
        g.twist = m.twist
        self.gt_pub.publish(g)


def main():
    rclpy.init()
    n = Adaptador()
    try:
        rclpy.spin(n)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        n.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
