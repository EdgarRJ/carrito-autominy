"""Nodo EKF: fusiona odometría de ruedas + giroscopio (IMU) + pose de ORB-SLAM3.

Entradas:  /sensors/odom (Odometry)   incrementos de avance/giro (predicción)
           /sensors/imu (Imu)         velocidad angular z (opcional, reemplaza el giro de la odometría)
           /orbslam3/odom (Odometry)  pose absoluta en orb_map (corrección), solo si /orbslam3/state es OK
Salidas:   /nav/odom (Odometry)       pose filtrada de base_link en orb_map + covarianza
           /nav/ekf_info (Float64MultiArray) [d² Mahalanobis, aceptada, std_x, std_y, std_yaw, ORB_ok]
           TF orb_map -> <tf_child> (por defecto 'map', la raíz del árbol del carro), para RViz
"""
import math

import numpy as np
import rclpy
from geometry_msgs.msg import TransformStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import Imu
from std_msgs.msg import Float64MultiArray, Int32
from tf2_ros import Buffer, TransformBroadcaster, TransformException, TransformListener

from .ekf import EKF2D
from .geom import compose, inverse, set_quat, yaw_from_quat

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

        self.prev_odom = None
        self.gyro_int = 0.0
        self.gyro_n = 0
        self.last_imu_t = None
        self.orb_state = -1
        self.orb_state_time = None
        self.last_out = None

        self.pub = self.create_publisher(Odometry, "/nav/odom", 10)
        self.info_pub = self.create_publisher(Float64MultiArray, "/nav/ekf_info", 10)
        self.tf_pub = TransformBroadcaster(self) if self.publish_tf else None
        self.tf_buf = Buffer()
        self.tf_listener = TransformListener(self.tf_buf, self) if self.publish_tf else None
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
            self.gyro_n += 1
        self.last_imu_t = t

    def on_odom(self, m):
        pose = (m.pose.pose.position.x, m.pose.pose.position.y, yaw_from_quat(m.pose.pose.orientation))
        if self.prev_odom is None:
            self.prev_odom = pose
            self.gyro_int, self.gyro_n = 0.0, 0
            return
        d = compose(inverse(self.prev_odom), pose)  # incremento en el marco del robot
        self.prev_odom = pose
        dyaw = d[2]
        if self.use_imu and self.gyro_n > 0:
            dyaw = self.gyro_int
        self.gyro_int, self.gyro_n = 0.0, 0
        if abs(d[0]) > 0.5 or abs(d[1]) > 0.5:  # salto de la odometría (reinicio del nodo del carro)
            return
        self.ekf.predict(d[0], dyaw, d[1])
        self.publish(m.header.stamp)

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
        c = np.array(m.pose.covariance).reshape(6, 6)
        s = np.array(self.orb_min_std)
        R = np.diag(np.maximum([c[0, 0], c[1, 1], c[5, 5]], s ** 2))
        ok, d2 = self.ekf.update_pose(z, R)
        std = self.ekf.std()
        self.info_pub.publish(Float64MultiArray(data=[d2, float(ok), *std.tolist(), 1.0]))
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
        if self.tf_pub is not None:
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
        self.get_logger().info("pose (%.2f, %.2f, %.0f°)  σ=(%.3f m, %.3f m, %.1f°)  ORB %s  act=%d rech=%d" % (
            self.ekf.x[0], self.ekf.x[1], math.degrees(self.ekf.x[2]), s[0], s[1], math.degrees(s[2]),
            "OK" if self.orb_ok() else "perdido(%d)" % self.orb_state, self.ekf.n_updates, self.ekf.n_rejected),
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
