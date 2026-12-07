"""Tablero en la terminal: lo que hace el carro en vivo, con cuaterniones, el filtro de Kalman, YOLO y métricas.

  ros2 run carrito_nav tablero        (desde la laptop: ./carro.sh tablero; Ctrl+C para salir)

Solo escucha tópicos: no manda nada al carro.
"""
import math
import sys
import time

import rclpy
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from sensor_msgs.msg import Imu, LaserScan
from std_msgs.msg import Bool, Float64MultiArray, Int32, String
from tf2_msgs.msg import TFMessage

from .ekf import CHI2_3DOF_999
from .geom import compose, inverse, wrap

try:
    from autominy_msgs.msg import Voltage
except ImportError:          # en la laptop puede no estar
    Voltage = None

G, Y, R, C, B, D, N = "\033[32m", "\033[33m", "\033[31m", "\033[36m", "\033[1m", "\033[2m", "\033[0m"
ORB_ESTADOS = {-1: "NO LISTO", 0: "SIN IMÁGENES", 1: "INICIANDO", 2: "OK", 3: "RECIÉN PERDIDO", 4: "PERDIDO", 5: "OK (KLT)"}


# ---------- cuaterniones q = (w, x, y, z) ----------
def q_msg(q):
    return (q.w, q.x, q.y, q.z)


def q_mul(a, b):
    """Producto de Hamilton a ⊗ b: primero rota b y luego a."""
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (aw * bw - ax * bx - ay * by - az * bz,
            aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw)


def q_conj(q):
    return (q[0], -q[1], -q[2], -q[3])


def q_rot(q, v):
    """Rota el vector v con q: q ⊗ (0, v) ⊗ q*."""
    return q_mul(q_mul(q, (0.0, *v)), q_conj(q))[1:]


def q_euler(q):
    """(roll, pitch, yaw) en grados, convención ZYX."""
    w, x, y, z = q
    roll = math.atan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y))
    pitch = math.asin(max(-1.0, min(1.0, 2 * (w * y - z * x))))
    yaw = math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
    return tuple(math.degrees(v) for v in (roll, pitch, yaw))


def q_angle(a, b):
    """Ángulo (grados) de la rotación que lleva de a a b: 2·acos|w| de a* ⊗ b."""
    w = abs(q_mul(q_conj(a), b)[0])
    return math.degrees(2 * math.acos(min(1.0, w)))


def q_txt(q):
    return "w=%+.4f  x=%+.4f  y=%+.4f  z=%+.4f   |q|=%.4f" % (*q, math.sqrt(sum(v * v for v in q)))


def barra(v, lleno, ancho=20):
    n = max(0, min(ancho, int(round(ancho * v / lleno)))) if lleno > 0 else 0
    return "█" * n + "·" * (ancho - n)


class Tablero(Node):
    def __init__(self):
        super().__init__("tablero")
        self.t = {}                     # tópico -> cuándo llegó lo último (monotónico)
        self.orb = self.ekf = self.rue = self.imu = self.scan = None
        self.orb_state, self.info, self.plan, self.estado, self.persona, self.volt = -1, None, "", "", None, None
        self.n_ok = self.n_rech = 0
        self.offset = None              # odometría de ruedas -> orb_map (se fija al primer dato)
        self.recorrido, self.prev = 0.0, None
        self.meta, self.errores = None, []
        self.tf = {}                    # hijo -> (padre, traslación, cuaternión), de /tf_static
        latched = QoSProfile(depth=100, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        sub = self.create_subscription
        sub(Odometry, "/orbslam3/odom", lambda m: self.guarda("orb", m), 10)
        sub(Int32, "/orbslam3/state", lambda m: self.guarda("orb_state", m.data), 10)
        sub(Odometry, "/nav/odom", self.on_ekf, 20)
        sub(Float64MultiArray, "/nav/ekf_info", self.on_info, 10)
        sub(Odometry, "/sensors/odom", lambda m: self.guarda("rue", m), 20)
        sub(Imu, "/sensors/imu", lambda m: self.guarda("imu", m), qos_profile_sensor_data)
        sub(LaserScan, "/sensors/scan", lambda m: self.guarda("scan", m), qos_profile_sensor_data)
        sub(String, "/nav/plan_info", lambda m: self.guarda("plan", m.data), 10)
        sub(String, "/nav/estado", lambda m: self.guarda("estado", m.data), 10)
        sub(Bool, "/yolo/persona", lambda m: self.guarda("persona", m.data), 10)
        sub(PoseStamped, "/goal_pose", lambda m: self.guarda("meta", (m.pose.position.x, m.pose.position.y)), 10)
        sub(Bool, "/nav/goal_reached", self.on_reached, 10)
        sub(TFMessage, "/tf_static", self.on_tf_static, latched)
        if Voltage is not None:
            sub(Voltage, "/sensors/arduino/voltage", lambda m: self.guarda("volt", m.value), 10)
        self.create_timer(0.25, self.dibuja)
        sys.stdout.write("\033[?25l\033[2J")   # sin cursor, pantalla limpia

    def guarda(self, nombre, valor):
        setattr(self, nombre, valor)
        self.t[nombre] = time.monotonic()

    def edad(self, nombre):
        return time.monotonic() - self.t[nombre] if nombre in self.t else math.inf

    def on_ekf(self, m):
        self.guarda("ekf", m)
        p = self.pose2d(m)
        if self.prev is not None:
            d = math.hypot(p[0] - self.prev[0], p[1] - self.prev[1])
            if d < 0.5:                 # un salto (relocalización) no es recorrido
                self.recorrido += d
        self.prev = p

    def on_info(self, m):
        self.guarda("info", list(m.data))
        if len(m.data) > 1:
            if m.data[1] > 0.5:
                self.n_ok += 1
            else:
                self.n_rech += 1

    def on_reached(self, m):
        if m.data and self.meta is not None and self.ekf is not None:
            p = self.pose2d(self.ekf)
            self.errores.append(math.hypot(p[0] - self.meta[0], p[1] - self.meta[1]))

    def on_tf_static(self, m):
        for t in m.transforms:
            tr = t.transform.translation
            self.tf[t.child_frame_id] = (t.header.frame_id, (tr.x, tr.y, tr.z), q_msg(t.transform.rotation))

    @staticmethod
    def pose2d(m):
        p, q = m.pose.pose.position, m.pose.pose.orientation
        return p.x, p.y, math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))

    def cadena_camara(self):
        """base_link -> cámara óptica componiendo las TF estáticas: q = q1 ⊗ q2 ⊗ ...  t = t1 + R(q1)·t2 ..."""
        hijo = next((k for k in self.tf if "color_optical" in k), None)
        if hijo is None:
            return None
        cadena = []
        while hijo in self.tf and len(cadena) < 10:
            padre, t, q = self.tf[hijo]
            cadena.append((padre, hijo, t, q))
            if padre == "base_link":
                break
            hijo = padre
        cadena.reverse()
        q, t = (1.0, 0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
        for _p, _h, ti, qi in cadena:
            r = q_rot(q, ti)
            t = (t[0] + r[0], t[1] + r[1], t[2] + r[2])
            q = q_mul(q, qi)
        return [c[0] for c in cadena] + [cadena[-1][1]], t, q

    # ---------- dibujo ----------
    def dibuja(self):
        L = []
        add = L.append
        ok = lambda s: G + s + N
        mal = lambda s: R + s + N
        vivo = lambda n, seg=1.0: self.edad(n) < seg
        add(B + "══ CARRITO AUTÓNOMO · tablero en vivo · %s ══" % time.strftime("%H:%M:%S") + N +
            ("   batería %.1f V" % self.volt if self.volt is not None and vivo("volt", 5) else ""))

        # ORB-SLAM3: pose 3D con su cuaternión
        est = ORB_ESTADOS.get(self.orb_state, str(self.orb_state)) if vivo("orb_state", 2) else "sin datos"
        add("")
        add(C + B + "ORB-SLAM3 (cámara RGB-D)" + N + "   estado: " + (ok(est) if self.orb_state in (2, 5) else mal(est)))
        if self.orb is not None:
            p, q = self.orb.pose.pose.position, q_msg(self.orb.pose.pose.orientation)
            r, pi, y = q_euler(q)
            add("  posición       x=%+7.3f  y=%+7.3f  z=%+7.3f m        %s" % (
                p.x, p.y, p.z, D + "(hace %.1f s)" % self.edad("orb") + N))
            add("  cuaternión     " + q_txt(q))
            add("  → ángulos      roll=%+6.1f°  pitch=%+6.1f°  yaw=%+7.1f°   %s" % (
                r, pi, y, D + "yaw = atan2(2(wz+xy), 1−2(y²+z²))" + N))
        else:
            add(D + "  (sin pose: ¿./carro.sh navegar corriendo? ¿ORB-SLAM3 ubicado?)" + N)

        # Filtro de Kalman extendido
        add("")
        add(C + B + "FILTRO DE KALMAN EXTENDIDO" + N + "  estado x̂ = [x, y, θ]  ·  predice con ruedas + giroscopio, "
            "corrige con ORB-SLAM3 y LiDAR")
        if self.ekf is not None:
            x, y, th = self.pose2d(self.ekf)
            cov = self.ekf.pose.covariance
            sx, sy, st = (math.sqrt(max(cov[i], 0.0)) for i in (0, 7, 35))
            q = q_msg(self.ekf.pose.pose.orientation)
            add("  x̂ = [%+7.3f m, %+7.3f m, %+7.1f°]      %s" % (x, y, math.degrees(th), D + "(hace %.1f s)" % self.edad("ekf") + N))
            add("  cuaternión     " + q_txt(q) + D + "   = (cos θ/2, 0, 0, sin θ/2)" + N)
            add("  incertidumbre  σx=%5.1f cm %s  σy=%5.1f cm %s  σθ=%4.1f° %s" % (
                100 * sx, barra(sx, 0.2, 8), 100 * sy, barra(sy, 0.2, 8), math.degrees(st), barra(st, 0.2, 8)))
            if self.info:
                d2, acept = self.info[0], self.info[1] > 0.5
                score = self.info[6] if len(self.info) > 6 else float("nan")
                add("  corrección ORB d² = νᵀS⁻¹ν = %8.2f  vs  χ²(3 g.l., 99.9%%) = %.2f  →  %s     aceptadas %d · rechazadas %d" % (
                    d2, CHI2_3DOF_999, ok("aceptada") if acept else mal("RECHAZADA"), self.n_ok, self.n_rech))
                if score == score and score >= 0:
                    add("  LiDAR vs mapa guardado: coincidencia %.2f %s %s" % (
                        score, barra(score, 1.0), ok("cuadra") if score >= 0.55 else mal("no cuadra")))
            if self.orb is not None and vivo("orb", 1.0):
                po = self.orb.pose.pose.position
                add("  ORB − EKF: %.1f cm, %.1f° %s" % (100 * math.hypot(po.x - x, po.y - y),
                                                       q_angle(q_msg(self.orb.pose.pose.orientation), q),
                                                       D + "(ángulo entre cuaterniones: 2·acos|w| de q_ekf* ⊗ q_orb)" + N))
        else:
            add(D + "  (el filtro todavía no arranca: espera a ORB-SLAM3)" + N)

        # Odometría de ruedas e IMU
        add("")
        add(C + B + "ODOMETRÍA DE RUEDAS E IMU" + N)
        if self.rue is not None:
            w = self.pose2d(self.rue)
            v = self.rue.twist.twist.linear.x
            linea = "  ruedas: v=%+.2f m/s   pose propia (%+.2f, %+.2f, %+.0f°)" % (v, w[0], w[1], math.degrees(w[2]))
            if self.ekf is not None:
                e = self.pose2d(self.ekf)
                if self.offset is None:
                    self.offset = compose(e, inverse(w))
                m = compose(self.offset, w)
                linea += "   se separó del EKF %s" % (Y + "%.2f m, %.0f°" % (math.hypot(m[0] - e[0], m[1] - e[1]),
                                                                          abs(math.degrees(wrap(m[2] - e[2])))) + N)
            add(linea)
        else:
            add(D + "  (sin /sensors/odom)" + N)
        if self.imu is not None:
            qi = q_msg(self.imu.orientation)
            a = self.imu.linear_acceleration
            add("  IMU: ω_z=%+.3f rad/s   a=(%+.2f, %+.2f, %+.2f) m/s²" % (
                self.imu.angular_velocity.z, a.x, a.y, a.z))
            if sum(v * v for v in qi) > 0.5:
                add("  IMU cuaternión " + q_txt(qi) + "   yaw=%+.1f°" % q_euler(qi)[2])

        # Cámara montada en el carro: cadena de TF estáticas compuesta con cuaterniones
        cam = self.cadena_camara()
        if cam is not None:
            marcos, t, q = cam
            r, pi, y = q_euler(q)
            add("")
            add(C + B + "CÁMARA EN EL CARRO" + N + "  " + D + " → ".join(marcos) + N)
            add("  t=(%+.3f, %+.3f, %+.3f) m   q = q₁⊗q₂⊗…: %s" % (*t, q_txt(q)))
            add("  → roll=%+.1f°  pitch=%+.1f°  yaw=%+.1f°   (la cámara mira hacia adelante, inclinada)" % (r, pi, y))

        # LiDAR
        if self.scan is not None:
            rs = self.scan.ranges
            # < 30 cm son partes del propio carro (el LiDAR ve el chasis a 0.18 y 0.23 m)
            val = [(r, i) for i, r in enumerate(rs) if max(0.30, self.scan.range_min) < r < self.scan.range_max]
            if val:
                r, i = min(val)
                ang = math.degrees(self.scan.angle_min + i * self.scan.angle_increment)
                add("")
                add(C + B + "LiDAR" + N + "  %d de %d rayos con eco · obstáculo más cercano a %.2f m (%+.0f° del LiDAR)" % (
                    len(val), len(rs), r, ang))

        # Navegación y métricas
        add("")
        add(C + B + "NAVEGACIÓN (RRT* + pure pursuit)" + N)
        if self.plan:
            add("  plan: " + self.plan)
        if self.estado:
            add("  ahora: " + (mal(self.estado) if self.estado.startswith(("DETENIDO", "SIN")) else self.estado))
        if self.meta is not None and self.ekf is not None:
            e = self.pose2d(self.ekf)
            add("  meta (%+.2f, %+.2f): a %.2f m" % (*self.meta, math.hypot(self.meta[0] - e[0], self.meta[1] - e[1])))
        linea = "  recorrido %.1f m" % self.recorrido
        if self.errores:
            linea += "   ·   %d metas: error (según el EKF) último %.1f cm, media %.1f cm, máx %.1f cm" % (
                len(self.errores), 100 * self.errores[-1], 100 * sum(self.errores) / len(self.errores), 100 * max(self.errores))
        add(linea)

        # YOLO (PyTorch)
        add("")
        if vivo("persona", 2.0):
            add(C + B + "YOLO11 (PyTorch)" + N + "  persona cerca: " + (mal("SÍ → el carro se detiene") if self.persona else ok("no")))
        else:
            add(C + B + "YOLO11 (PyTorch)" + N + D + "  sin datos (en la laptop: ./carro.sh yolo)" + N)

        sys.stdout.write("\033[H" + "\n".join(s + "\033[K" for s in L) + "\n\033[J")
        sys.stdout.flush()


def main():
    rclpy.init()
    n = Tablero()
    try:
        rclpy.spin(n)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        sys.stdout.write("\033[?25h\n")
        n.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
