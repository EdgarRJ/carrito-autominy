"""Vigila el mapeo en vivo (en la laptop): ¿ORB-SLAM3 sigue ubicado?, ¿vamos muy rápido?, ¿qué muebles lleva YOLO?

  python3 -m carrito_nav.monitor_mapeo

ORB-SLAM3 parte el mapa si pierde el rastro unos segundos (el 7-dic: giro de 80° en 6 s, la vuelta 3 veces más rápida
que la buena). Si aquí sale PERDIENDO, soltar el mando y regresar despacio por donde se vino: suele reubicarse
("Relocalized") antes de empezar otro mapa. Si sale OTRO MAPA, ese mapa ya no sirve para navegar.
"""
import collections
import math
import time

import rclpy
import rclpy.executors
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import Int32
from visualization_msgs.msg import MarkerArray

ESTADOS = {-1: "SIN ARRANCAR", 0: "SIN IMÁGENES", 1: "INICIANDO", 2: "OK", 3: "PERDIENDO", 4: "PERDIDO", 5: "OK"}
ROJO, AMARILLO, VERDE, NEGRITA, FIN = "\033[1;37;41m", "\033[1;33m", "\033[1;32m", "\033[1m", "\033[0m"


def yaw_de(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


class Monitor(Node):
    def __init__(self):
        super().__init__("monitor_mapeo")
        self.estado, self.t_estado = None, 0.0
        self.poses = collections.deque(maxlen=200)          # (t, x, y, yaw) del filtro
        self.orb_prev = None
        self.saltos = 0
        self.perdidas = 0
        self.recorrido = 0.0
        self.muebles = collections.Counter()
        self.t0 = time.monotonic()
        self.create_subscription(Int32, "/orbslam3/state", self.on_estado, 10)
        self.create_subscription(Odometry, "/nav/odom", self.on_odom, 20)
        self.create_subscription(Odometry, "/orbslam3/odom", self.on_orb, 20)
        self.create_subscription(MarkerArray, "/nav/inaccesible_marcas", self.on_marcas,
                                 QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.create_timer(0.5, self.dibujar)

    def on_estado(self, m):
        if self.estado == 2 and m.data in (3, 4):
            self.perdidas += 1
            print("\a", end="")
        self.estado, self.t_estado = m.data, time.monotonic()

    def on_odom(self, m):
        p = m.pose.pose.position
        t = time.monotonic()
        if self.poses:
            self.recorrido += math.hypot(p.x - self.poses[-1][1], p.y - self.poses[-1][2])
        self.poses.append((t, p.x, p.y, yaw_de(m.pose.pose.orientation)))

    def on_orb(self, m):
        p = m.pose.pose.position
        if self.orb_prev is not None and math.hypot(p.x - self.orb_prev[0], p.y - self.orb_prev[1]) > 0.5:
            self.saltos += 1                 # ORB-SLAM3 brincó: casi siempre es que empezó otro mapa
            print("\a", end="")
        self.orb_prev = (p.x, p.y)

    def on_marcas(self, m):
        self.muebles = collections.Counter(k.text.rsplit(" (", 1)[0] for k in m.markers if k.ns == "muebles" and k.text)

    def velocidad(self):
        if len(self.poses) < 2:
            return 0.0, 0.0
        t1, x1, y1, a1 = self.poses[-1]
        viejos = [q for q in self.poses if t1 - q[0] >= 1.0]
        t0, x0, y0, a0 = viejos[-1] if viejos else self.poses[0]
        dt = max(t1 - t0, 1e-3)
        da = math.atan2(math.sin(a1 - a0), math.cos(a1 - a0))
        return math.hypot(x1 - x0, y1 - y0) / dt, math.degrees(da) / dt

    def dibujar(self):
        v, w = self.velocidad()
        e = self.estado
        viejo = time.monotonic() - self.t_estado > 3.0
        print("\033[2J\033[H", end="")
        print(NEGRITA + "MAPEO EN VIVO  %4.0f s   recorrido %.1f m" % (time.monotonic() - self.t0, self.recorrido) + FIN)
        print()
        if e is None or viejo:
            print(AMARILLO + "  ORB-SLAM3: sin datos (¿WiFi carrito? ¿mapear corriendo?)" + FIN)
        elif e in (2, 5):
            print(VERDE + "  ORB-SLAM3: OK, ubicado" + FIN)
        elif e in (3, 4):
            print(ROJO + "  ORB-SLAM3 %s: SUELTA EL MANDO. Regresa despacio por donde venías, viendo muebles  " % ESTADOS[e] + FIN)
        else:
            print(AMARILLO + "  ORB-SLAM3: %s (no muevas el carro todavía)" % ESTADOS.get(e, e) + FIN)
        if self.saltos:
            print(ROJO + "  ORB-SLAM3 EMPEZÓ OTRO MAPA (%d): este mapa ya no sirve. En CONTROL: pon el carro en la marca y n + ENTER  "
                  % self.saltos + FIN)
        print()
        rapido = v > 0.12 or abs(w) > 25
        color = AMARILLO if rapido else ""
        print(color + "  velocidad %.2f m/s   giro %+4.0f °/s   %s" % (v, w, "<- MÁS DESPACIO" if rapido else "") + FIN)
        print("  pérdidas momentáneas: %d" % self.perdidas)
        print()
        print("  Muebles que ya vio YOLO: " + (", ".join("%s ×%d" % kv for kv in self.muebles.most_common()) or "ninguno todavía"))
        print()
        print("  Despacio (como lab4: ~0.09 m/s), giros suaves, de frente a sillas y escritorios, sin pegarse a paredes lisas.")
        print("  Termina regresando a la marca, viendo hacia donde empezó.")


def main():
    rclpy.init()
    n = Monitor()
    try:
        rclpy.spin(n)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
