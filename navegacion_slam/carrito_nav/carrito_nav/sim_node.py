"""Simulador mínimo del AutoMiny para probar la navegación sin el carro.

Modelo de bicicleta cinemática (origen en el eje trasero) comandado por /actuators/*_normalized.
Publica lo mismo que el carro + ORB-SLAM3, con errores realistas:
  /sensors/odom   odometría de ruedas con error de escala y deriva de giro
  /sensors/imu    giroscopio z con sesgo y ruido
  /sensors/scan   LiDAR 360° (frame 'laser', girado 180° como en el URDF)
  /orbslam3/odom  pose en orb_map (= pose inicial) con ruido y retraso; /orbslam3/state = 2
  /sim/ground_truth  pose real en orb_map (para métricas)
  TF map->odom (identidad) y odom->base_link
"""
import math
from collections import deque

import numpy as np
import rclpy
from autominy_msgs.msg import NormalizedSpeedCommand, NormalizedSteeringCommand
from geometry_msgs.msg import TransformStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node
from sensor_msgs.msg import Imu, LaserScan
from std_msgs.msg import Int32
from tf2_ros import StaticTransformBroadcaster, TransformBroadcaster

from .geom import compose, inverse, set_quat, wrap


def hall_lab(res=0.05):
    """Hall de 12 x 8 m: paredes, columnas, mesas y un muro con dos pasos."""
    nx, ny = int(12 / res), int(8 / res)
    occ = np.zeros((ny, nx), dtype=bool)
    t = 3
    occ[:t, :] = occ[-t:, :] = occ[:, :t] = occ[:, -t:] = True

    def box(x0, y0, x1, y1):
        occ[int(y0 / res):int(y1 / res), int(x0 / res):int(x1 / res)] = True
    box(6.0, 0.0, 6.2, 2.5)
    box(6.0, 3.6, 6.2, 6.4)
    for cx, cy in [(3.0, 4.0), (9.0, 2.0), (9.0, 5.5)]:
        box(cx - 0.2, cy - 0.2, cx + 0.2, cy + 0.2)
    box(1.5, 6.3, 3.5, 7.0)     # mesa
    box(8.0, 7.0, 11.0, 7.7)    # mesa larga
    return occ, res


class SimNode(Node):
    def __init__(self):
        super().__init__("sim_carrito")
        p = self.declare_parameter
        self.world, self.res = hall_lab()
        self.wheelbase = 0.255
        self.max_left, self.max_right = 0.50, 0.50
        self.speed_gain = p("speed_gain", 2.0).value     # m/s por unidad normalizada (hardware_calibration del carro)
        # Como el carro real: reversa débil, postes propios en el LiDAR, IMU sin sincronizar y freno de emergencia
        self.como_carro = p("como_carro", True).value
        self.dt = 0.02
        self.init = tuple(p("initial_pose", [1.0, 1.0, 0.0]).value)
        self.truth = list(self.init)
        self.v = 0.0
        self.delta = 0.0
        self.cmd_v = 0.0
        self.cmd_d = 0.0
        self.odo = [0.0, 0.0, 0.0]
        self.odo_scale = p("odom_scale_error", 1.04).value
        self.odo_yaw_per_m = p("odom_yaw_drift_rad_per_m", 0.03).value
        self.gyro_bias = p("gyro_bias", 0.004).value
        self.orb_noise = p("orb_noise", [0.01, 0.01, 0.008]).value
        self.orb_delay = p("orb_delay_s", 0.08).value
        self.orb_lost = p("orb_lost_box", [0.0, 0.0, 0.0, 0.0]).value  # x0 y0 x1 y1: zona sin textura
        self.rng = np.random.default_rng(1)
        self.orb_queue = deque()
        self.t = 0.0
        self.k = 0
        self.create_subscription(NormalizedSpeedCommand, "/actuators/speed_normalized", lambda m: setattr(self, "cmd_v", m.value), 10)
        self.create_subscription(NormalizedSteeringCommand, "/actuators/steering_normalized", lambda m: setattr(self, "cmd_d", m.value), 10)
        self.odom_pub = self.create_publisher(Odometry, "/sensors/odom", 10)
        self.imu_pub = self.create_publisher(Imu, "/sensors/imu", 10)
        self.scan_pub = self.create_publisher(LaserScan, "/sensors/scan", 10)
        self.orb_pub = self.create_publisher(Odometry, "/orbslam3/odom", 10)
        self.state_pub = self.create_publisher(Int32, "/orbslam3/state", 10)
        self.gt_pub = self.create_publisher(Odometry, "/sim/ground_truth", 10)
        self.tf = TransformBroadcaster(self)
        st = StaticTransformBroadcaster(self)
        ident = TransformStamped()
        ident.header.frame_id, ident.child_frame_id = "map", "odom"
        ident.transform.rotation.w = 1.0
        st.sendTransform(ident)
        self.create_timer(self.dt, self.step)
        self.imu_w = 0.0
        self.ahead = self.behind = False
        self.create_timer(0.0101, self.publish_imu)
        self.get_logger().info("Simulador listo: hall 12x8 m, carro en %s" % (self.init,))

    def step(self):
        self.k += 1
        now = self.get_clock().now()
        # dinámica: primer orden en velocidad y dirección
        target_v = self.cmd_v * self.speed_gain
        if self.como_carro and target_v != 0.0:
            # PWM = v*189.4 + 21 (21 = lo que cuesta vencer la fricción): en reversa el +21 resta fuerza
            pwm = 0.0 if abs(target_v) < 0.05 else target_v * 189.4 + 21.0
            target_v = math.copysign(max(0.0, abs(pwm) - 21.0) / 189.4, pwm)
            if (target_v > 0 and self.ahead) or (target_v < 0 and self.behind):
                target_v = 0.0
        self.v += (target_v - self.v) * min(1.0, self.dt / 0.25)
        tgt_d = self.cmd_d * (self.max_left if self.cmd_d >= 0 else self.max_right)
        self.delta += (tgt_d - self.delta) * min(1.0, self.dt / 0.10)
        x, y, th = self.truth
        dth = self.v / self.wheelbase * math.tan(self.delta) * self.dt
        nx_, ny_ = x + self.v * math.cos(th + dth / 2) * self.dt, y + self.v * math.sin(th + dth / 2) * self.dt
        if not self.collides(nx_, ny_, th + dth):
            self.truth = [nx_, ny_, wrap(th + dth)]
            ds = self.v * self.dt
        else:
            self.v, ds, dth = 0.0, 0.0, 0.0
        # odometría con errores
        ds_o = ds * self.odo_scale
        dth_o = dth + self.odo_yaw_per_m * abs(ds)
        self.odo = list(compose(self.odo, (ds_o, 0.0, dth_o)))
        stamp = now.to_msg()
        o = Odometry()
        o.header.stamp, o.header.frame_id, o.child_frame_id = stamp, "odom", "base_link"
        o.pose.pose.position.x, o.pose.pose.position.y = self.odo[0], self.odo[1]
        set_quat(o.pose.pose.orientation, self.odo[2])
        o.twist.twist.linear.x = self.v
        self.odom_pub.publish(o)
        t = TransformStamped()
        t.header.stamp, t.header.frame_id, t.child_frame_id = stamp, "odom", "base_link"
        t.transform.translation.x, t.transform.translation.y = self.odo[0], self.odo[1]
        set_quat(t.transform.rotation, self.odo[2])
        self.tf.sendTransform(t)
        self.imu_w = dth / self.dt
        rel = compose(inverse(self.init), self.truth)  # pose en orb_map
        gt = Odometry()
        gt.header.stamp, gt.header.frame_id, gt.child_frame_id = stamp, "orb_map", "base_link"
        gt.pose.pose.position.x, gt.pose.pose.position.y = rel[0], rel[1]
        set_quat(gt.pose.pose.orientation, rel[2])
        self.gt_pub.publish(gt)
        if self.k % 5 == 0:
            self.publish_scan(stamp)
        if self.k % 3 == 0:  # ~15 Hz como la cámara
            lost = self.orb_lost[0] <= self.truth[0] <= self.orb_lost[2] and self.orb_lost[1] <= self.truth[1] <= self.orb_lost[3]
            self.state_pub.publish(Int32(data=4 if lost else 2))
            if not lost:
                n = self.rng.normal(0, self.orb_noise)
                self.orb_queue.append((now.nanoseconds + int(self.orb_delay * 1e9), stamp, (rel[0] + n[0], rel[1] + n[1], rel[2] + n[2])))
        while self.orb_queue and self.orb_queue[0][0] <= now.nanoseconds:
            _, st, z = self.orb_queue.popleft()
            m = Odometry()
            m.header.stamp, m.header.frame_id, m.child_frame_id = st, "orb_map", "base_link"
            m.pose.pose.position.x, m.pose.pose.position.y = z[0], z[1]
            set_quat(m.pose.pose.orientation, z[2])
            cov = [0.0] * 36
            cov[0] = cov[7] = 0.02 ** 2
            cov[35] = 0.02 ** 2
            m.pose.covariance = cov
            self.orb_pub.publish(m)

    def publish_imu(self):
        imu = Imu()
        imu.header.stamp, imu.header.frame_id = self.get_clock().now().to_msg(), "imu"
        imu.angular_velocity.z = self.imu_w + self.gyro_bias + self.rng.normal(0, 0.003)
        imu.orientation.w = 1.0
        self.imu_pub.publish(imu)

    def occupied(self, xs, ys):
        ix = (np.asarray(xs) / self.res).astype(int)
        iy = (np.asarray(ys) / self.res).astype(int)
        ny, nx = self.world.shape
        out = (ix < 0) | (ix >= nx) | (iy < 0) | (iy >= ny)
        ok = ~out
        out[ok] = self.world[iy[ok], ix[ok]]
        return out

    def collides(self, x, y, th):
        # rectángulo del carro: de -0.08 a 0.33 m en x, ±0.11 m en y
        c, s = math.cos(th), math.sin(th)
        u = np.array([-0.08, 0.1, 0.33, -0.08, 0.1, 0.33])
        v = np.array([-0.11, -0.11, -0.11, 0.11, 0.11, 0.11])
        return bool(np.any(self.occupied(x + c * u - s * v, y + s * u + c * v)))

    def publish_scan(self, stamp):
        n = 360
        x, y, th = self.truth
        lx, ly = x + math.cos(th) * 0.14, y + math.sin(th) * 0.14
        a = np.linspace(-math.pi, math.pi, n, endpoint=False)
        world_a = th + math.pi + a
        t = np.arange(0.15, 8.0, self.res * 0.5)
        xs = lx + np.cos(world_a)[:, None] * t[None, :]
        ys = ly + np.sin(world_a)[:, None] * t[None, :]
        occ = self.occupied(xs, ys)
        first = np.where(occ.any(axis=1), occ.argmax(axis=1), -1)
        r = np.where(first >= 0, t[np.maximum(first, 0)], np.inf) + self.rng.normal(0, 0.01, n)
        if self.como_carro:
            b = np.abs(np.arctan2(np.sin(a + math.pi), np.cos(a + math.pi)))
            self.ahead = bool(np.any((b < 0.35) & (r > 0.07) & (r <= 0.52)))
            self.behind = bool(np.any((b > math.pi - 0.35) & (r > 0.28) & (r <= 0.73)))
            for grados, d in ((164, 0.23), (165, 0.23), (-84, 0.18), (-83, 0.18)):   # medido en el carro
                r[int(round((math.radians(grados) % math.tau) / math.tau * n)) % n] = d
        m = LaserScan()
        m.header.stamp, m.header.frame_id = stamp, "laser"
        m.angle_min, m.angle_max, m.angle_increment = -math.pi, math.pi - 2 * math.pi / n, 2 * math.pi / n
        m.range_min, m.range_max = 0.15, 8.0
        m.ranges = r.astype(float).tolist()
        self.scan_pub.publish(m)


def main():
    rclpy.init()
    n = SimNode()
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
