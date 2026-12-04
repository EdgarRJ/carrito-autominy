"""Nodo EKF: fusiona odometría de ruedas + giroscopio (IMU) + pose de ORB-SLAM3.

Entradas:  /sensors/odom (Odometry)   incrementos de avance/giro (predicción)
           /sensors/imu (Imu)         velocidad angular z (opcional, reemplaza el giro de la odometría)
           /orbslam3/odom (Odometry)  pose absoluta en orb_map (corrección), solo si /orbslam3/state es OK
           mapa + /sensors/scan       (opcional, use_lidar) corrección fina comparando el LiDAR con la rejilla, y
                                      árbitro de los saltos de ORB-SLAM3: si el LiDAR lo contradice, no se aceptan
Salidas:   /nav/odom (Odometry)       pose filtrada de base_link en orb_map + covarianza
           /nav/ekf_info (Float64MultiArray) [d² Mahalanobis, aceptada, std_x, std_y, std_yaw, ORB_ok, lidar (0..1)]
           TF orb_map -> <tf_child> (por defecto 'map', la raíz del árbol del carro), para RViz
"""
import math
import time
from collections import deque

import numpy as np
import rclpy
from geometry_msgs.msg import TransformStamped
from nav_msgs.msg import OccupancyGrid, Odometry
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import Imu, LaserScan
from std_msgs.msg import Float64MultiArray, Int32
from tf2_ros import Buffer, TransformBroadcaster, TransformException, TransformListener

from .ekf import EKF2D
from .geom import compose, inverse, set_quat, wrap, yaw_from_quat
from .lidar import sin_carro
from .scanmatch import ScanMatcher, scan_points

ORB_OK = (2, 5)


class EkfNode(Node):
    def __init__(self):
        super().__init__("ekf_nav")
        p = self.declare_parameter
        self.map_frame = p("map_frame", "orb_map").value
        self.base_frame = p("base_frame", "base_link").value
        self.use_imu = p("use_imu_yaw", True).value
        self.imu_sign = p("imu_yaw_sign", 1.0).value
        self.publish_tf = p("publish_tf", True).value
        self.tf_child = p("tf_child_frame", "map").value
        self.orb_timeout = p("orb_state_timeout", 1.0).value
        self.orb_min_std = p("orb_min_std", [0.03, 0.03, 0.03]).value
        self.ekf = EKF2D(sigma_ds=p("sigma_ds", 0.15).value, sigma_dyaw=p("sigma_dyaw", 0.15).value,
                         sigma_dyaw_per_m=p("sigma_dyaw_per_m", 0.15).value,
                         max_rejects=p("max_rejects", 15).value)
        topic_odom = p("odom_topic", "/sensors/odom").value
        topic_imu = p("imu_topic", "/sensors/imu").value
        topic_orb = p("orb_topic", "/orbslam3/odom").value
        topic_state = p("orb_state_topic", "/orbslam3/state").value

        # LiDAR contra la rejilla
        self.use_lidar = p("use_lidar", True).value
        self.lidar_min_score = p("lidar_min_score", 0.55).value    # para corregir con él
        self.lidar_min_start = p("lidar_min_start", 0.40).value    # para creerle a ORB-SLAM3 al arrancar con mapa cargado
        self.lidar_max_fix = p("lidar_max_correction", [0.40, 0.25]).value  # m, rad
        self.lidar_min_std = p("lidar_min_std", [0.03, 0.03, 0.015]).value
        self.max_yaw_rate = p("lidar_max_yaw_rate", 1.0).value
        self.fallback_laser = p("fallback_base_to_laser", [0.14, 0.0, math.pi]).value
        # Al navegar se compara con el mapa guardado (/nav/map_ref), que no cambia. Si se comparara con el que se va
        # actualizando, un error de pose deformaría el mapa y el LiDAR le daría la razón (nos pasó en la simulación).
        self.ref_topic = p("lidar_map_topic", "/nav/map").value
        self.matcher = None
        self.map_time = -1e9
        self.sensor = None
        self.scan_pts = None          # (t, puntos en base_link) del último escaneo
        self.score = -1.0
        self.n_lidar = 0
        self.n_vetos = 0
        # Odometría pura acumulada: sirve para traer al presente una medición que llega tarde (ORB tarda 30-100 ms)
        self.dr = (0.0, 0.0, 0.0)
        self.dr_hist = deque(maxlen=200)
        self.yaw_rate = 0.0

        self.prev_odom = None
        self.gyro_int = 0.0
        self.last_imu_t = None
        self.last_imu_rx = None
        self.imu_timeout = p("imu_timeout", 0.2).value
        self.orb_state = -1
        self.orb_state_time = None
        self.last_out = None
        self.last_tf = 0.0

        self.pub = self.create_publisher(Odometry, "/nav/odom", 10)
        self.info_pub = self.create_publisher(Float64MultiArray, "/nav/ekf_info", 10)
        self.tf_pub = TransformBroadcaster(self) if self.publish_tf else None
        self.tf_buf = Buffer()
        self.tf_listener = TransformListener(self.tf_buf, self)
        if self.use_lidar:
            latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
            self.create_subscription(OccupancyGrid, self.ref_topic, self.on_map, latched)
            self.create_subscription(LaserScan, p("scan_topic", "/sensors/scan").value, self.on_scan, qos_profile_sensor_data)
        self.create_subscription(Odometry, topic_odom, self.on_odom, 50)
        self.create_subscription(Imu, topic_imu, self.on_imu, qos_profile_sensor_data)
        self.create_subscription(Odometry, topic_orb, self.on_orb, 10)
        self.create_subscription(Int32, topic_state, self.on_state, 10)
        self.create_timer(2.0, self.report)
        self.get_logger().info("EKF listo: odom=%s imu=%s(%s) orb=%s" % (topic_odom, topic_imu, self.use_imu, topic_orb))

    # ---------- predicción ----------
    def on_imu(self, m):
        t = Time.from_msg(m.header.stamp).nanoseconds * 1e-9
        if self.last_imu_t is not None and 0.0 < t - self.last_imu_t < 0.2:
            self.gyro_int += self.imu_sign * m.angular_velocity.z * (t - self.last_imu_t)
        self.last_imu_t = t
        self.last_imu_rx = time.monotonic()

    def on_odom(self, m):
        pose = (m.pose.pose.position.x, m.pose.pose.position.y, yaw_from_quat(m.pose.pose.orientation))
        if self.prev_odom is None:
            self.prev_odom = pose
            self.gyro_int = 0.0
            return
        d = compose(inverse(self.prev_odom), pose)  # incremento en el marco del robot
        self.prev_odom = pose
        # Con la IMU viva, el giro sale SOLO del giroscopio, aunque entre dos odometrías no haya llegado ninguna
        # lectura (la siguiente trae ese tramo). En el carro las dos van a 100 Hz sin sincronizar: rellenar el hueco
        # con el giro de las ruedas lo contaba doble (4-16 % de más).
        imu_ok = self.use_imu and self.last_imu_rx is not None and time.monotonic() - self.last_imu_rx < self.imu_timeout
        dyaw = self.gyro_int if imu_ok else d[2]
        self.gyro_int = 0.0
        if abs(d[0]) > 0.5 or abs(d[1]) > 0.5:  # salto de la odometría (reinicio del nodo del carro)
            return
        self.ekf.predict(d[0], dyaw, d[1])
        t = Time.from_msg(m.header.stamp).nanoseconds * 1e-9
        self.dr = compose(self.dr, (d[0], d[1], dyaw))
        if self.dr_hist and t > self.dr_hist[-1][0]:
            self.yaw_rate = 0.7 * self.yaw_rate + 0.3 * dyaw / (t - self.dr_hist[-1][0])
        self.dr_hist.append((t, self.dr))
        self.publish(m.header.stamp)

    def to_now(self, pose, t):
        """Trae al presente una pose medida en el instante t, con lo que avanzó la odometría desde entonces."""
        if not self.dr_hist or t >= self.dr_hist[-1][0] or t < self.dr_hist[0][0]:
            return pose
        for th, dr in reversed(self.dr_hist):
            if th <= t:
                return compose(pose, compose(inverse(dr), self.dr))
        return pose

    # ---------- LiDAR ----------
    def on_map(self, m):
        now = self.get_clock().now().nanoseconds * 1e-9
        if now - self.map_time < 1.5:
            return
        self.map_time = now
        occ = np.frombuffer(m.data, dtype=np.int8).reshape(m.info.height, m.info.width) >= 60
        sm = ScanMatcher(occ, m.info.resolution, (m.info.origin.position.x, m.info.origin.position.y))
        self.matcher = None if sm.empty else sm

    def laser_pose(self, frame):
        if self.sensor is None:
            try:
                t = self.tf_buf.lookup_transform(self.base_frame, frame, Time())
                self.sensor = (t.transform.translation.x, t.transform.translation.y, yaw_from_quat(t.transform.rotation))
            except TransformException:
                return tuple(self.fallback_laser)
        return self.sensor

    def on_scan(self, m):
        t = Time.from_msg(m.header.stamp).nanoseconds * 1e-9
        sensor = self.laser_pose(m.header.frame_id)
        ranges = sin_carro(m.ranges, m.angle_min, m.angle_increment, sensor[2])
        pts = scan_points(ranges, m.angle_min, m.angle_increment, m.range_min, m.range_max, sensor)
        self.scan_pts = (t, pts[::max(1, len(pts) // 360)])
        if self.matcher is None or not self.ekf.initialized:
            return
        # pose que el filtro cree que tenía cuando se tomó el escaneo
        x = tuple(self.ekf.x)
        past = compose(x, inverse(self.to_now((0.0, 0.0, 0.0), t)))
        r = self.matcher.match(past, self.scan_pts[1])
        if r is None:
            return
        p, cov, score = r
        before = self.matcher.score(past, self.scan_pts[1])
        self.score = before if self.score < 0 else 0.8 * self.score + 0.2 * before
        fix, rot = math.hypot(p[0] - past[0], p[1] - past[1]), abs(wrap(p[2] - past[2]))
        if score < self.lidar_min_score or fix > self.lidar_max_fix[0] or rot > self.lidar_max_fix[1] \
                or abs(self.yaw_rate) > self.max_yaw_rate:
            return
        R = cov + np.diag(np.square(self.lidar_min_std))
        z = self.to_now(tuple(p), t)
        if self.ekf.update_pose(z, R, count=False)[0]:
            self.n_lidar += 1

    def lidar_at(self, pose):
        """Qué tan bien cuadra el último escaneo con la rejilla si el carro estuviera en 'pose' (None = no se sabe)."""
        if self.matcher is None or self.scan_pts is None or len(self.scan_pts[1]) < 40:
            return None
        pose = compose(tuple(pose), inverse(self.to_now((0.0, 0.0, 0.0), self.scan_pts[0])))
        r = self.matcher.match(pose, self.scan_pts[1])
        if r is None or math.hypot(r[0][0] - pose[0], r[0][1] - pose[1]) > self.lidar_max_fix[0] \
                or abs(wrap(r[0][2] - pose[2])) > self.lidar_max_fix[1]:
            return self.matcher.score(pose, self.scan_pts[1])
        return r[2]

    def confirm_jump(self, z):
        """ORB-SLAM3 insiste en otra pose. Se acepta solo si ahí el LiDAR cuadra mejor que donde estamos."""
        new, old = self.lidar_at(z), self.lidar_at(self.ekf.x)
        ok = new is None or old is None or new > old + 0.05
        if not ok:
            self.n_vetos += 1
        self.get_logger().warn("ORB-SLAM3 salta de (%.2f, %.2f, %.0f°) a (%.2f, %.2f, %.0f°). LiDAR: %s -> %s. %s" % (
            self.ekf.x[0], self.ekf.x[1], math.degrees(self.ekf.x[2]), z[0], z[1], math.degrees(z[2]),
            "?" if old is None else "%.2f" % old, "?" if new is None else "%.2f" % new,
            "Aceptado" if ok else "RECHAZADO"), throttle_duration_sec=2.0)
        return ok

    # ---------- corrección ----------
    def on_state(self, m):
        self.orb_state = m.data
        self.orb_state_time = self.get_clock().now()

    def orb_ok(self):
        if self.orb_state_time is None:
            return True  # sin tópico de estado: confiar en que solo llegan poses válidas
        age = (self.get_clock().now() - self.orb_state_time).nanoseconds * 1e-9
        return self.orb_state in ORB_OK and age < self.orb_timeout

    def on_orb(self, m):
        if not self.orb_ok():
            return
        z = (m.pose.pose.position.x, m.pose.pose.position.y, yaw_from_quat(m.pose.pose.orientation))
        z = self.to_now(z, Time.from_msg(m.header.stamp).nanoseconds * 1e-9)
        if not self.ekf.initialized and self.use_lidar:
            sc = self.lidar_at(z)     # con mapa cargado: no arrancar en una relocalización falsa
            if sc is not None and sc < self.lidar_min_start:
                self.get_logger().warn("ORB-SLAM3 se ubica en (%.2f, %.2f, %.0f°) pero el LiDAR no cuadra ahí (%.2f). Espero." % (
                    z[0], z[1], math.degrees(z[2]), sc), throttle_duration_sec=2.0)
                return
        c = np.array(m.pose.covariance).reshape(6, 6)
        s = np.array(self.orb_min_std)
        R = np.diag(np.maximum([c[0, 0], c[1, 1], c[5, 5]], s ** 2))
        ok, d2 = self.ekf.update_pose(z, R, allow_reset=self.confirm_jump if self.use_lidar else None)
        std = self.ekf.std()
        self.info_pub.publish(Float64MultiArray(data=[d2, float(ok), *std.tolist(), 1.0, self.score]))
        self.publish(m.header.stamp)

    # ---------- salida ----------
    def publish(self, stamp):
        if not self.ekf.initialized:
            return
        x, y, th = self.ekf.x
        o = Odometry()
        o.header.stamp = stamp
        o.header.frame_id = self.map_frame
        o.child_frame_id = self.base_frame
        o.pose.pose.position.x, o.pose.pose.position.y = float(x), float(y)
        set_quat(o.pose.pose.orientation, th)
        cov = np.zeros((6, 6))
        cov[np.ix_([0, 1, 5], [0, 1, 5])] = self.ekf.P
        cov[2, 2] = cov[3, 3] = cov[4, 4] = 1e3
        o.pose.covariance = cov.reshape(-1).tolist()
        self.pub.publish(o)
        self.last_out = (x, y, th)
        # la TF (solo para RViz) a 20 Hz: la odometría del carro llega a 100 Hz
        if self.tf_pub is not None and time.monotonic() - self.last_tf > 0.045:
            self.last_tf = time.monotonic()
            self.publish_tf_root(stamp, (x, y, th))

    def publish_tf_root(self, stamp, pose):
        """orb_map -> raíz del carro: T = T(orb_map, base) * T(raíz, base)^-1 (el árbol sigue siendo árbol)."""
        try:
            t = self.tf_buf.lookup_transform(self.tf_child, self.base_frame, Time())
        except TransformException:
            return
        r = (t.transform.translation.x, t.transform.translation.y, yaw_from_quat(t.transform.rotation))
        T = compose(pose, inverse(r))
        tf = TransformStamped()
        tf.header.stamp = stamp
        tf.header.frame_id = self.map_frame
        tf.child_frame_id = self.tf_child
        tf.transform.translation.x, tf.transform.translation.y = T[0], T[1]
        set_quat(tf.transform.rotation, T[2])
        self.tf_pub.sendTransform(tf)

    def report(self):
        if not self.ekf.initialized:
            self.get_logger().info("EKF esperando la primera pose de ORB-SLAM3 (estado %d)..." % self.orb_state, throttle_duration_sec=10.0)
            return
        s = self.ekf.std()
        self.get_logger().info("pose (%.2f, %.2f, %.0f°)  σ=(%.3f m, %.3f m, %.1f°)  ORB %s  act=%d rech=%d  LiDAR %.2f act=%d vetos=%d" % (
            self.ekf.x[0], self.ekf.x[1], math.degrees(self.ekf.x[2]), s[0], s[1], math.degrees(s[2]),
            "OK" if self.orb_ok() else "perdido(%d)" % self.orb_state, self.ekf.n_updates, self.ekf.n_rejected,
            self.score, self.n_lidar, self.n_vetos),
            throttle_duration_sec=5.0)


def main():
    rclpy.init()
    n = EkfNode()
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
