"""Maneja el carro por todo el hall para mapear, en lugar de una persona con el mando.

Usa la pose real de Gazebo SOLO para manejar; el SLAM no la ve. En el laboratorio esto lo hace el mando PS5.
Recorre el hall en los dos sentidos: la cámara solo mira al frente, y si el mapa se hizo en un solo sentido,
ORB-SLAM3 no reconoce el lugar cuando el carro lo cruza al revés.
Al terminar guarda la rejilla (/nav/guardar_mapa) y avisa con "RECORRIDO TERMINADO".
"""
import math

import numpy as np
import rclpy
from autominy_msgs.msg import NormalizedSpeedCommand, NormalizedSteeringCommand
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import Int32
from std_srvs.srv import Trigger

from .adaptador import wrap, yaw_de

# Puntos en el mundo de Gazebo (ver generar_mundo.py)
IDA = [(1.5, 2.0), (3.5, 1.9), (5.2, 2.6), (7.0, 3.3), (9.0, 2.6), (11.2, 1.8), (12.6, 2.6), (12.5, 4.6), (12.3, 7.0),
       (11.2, 8.3), (9.0, 8.2), (7.0, 7.9), (5.2, 8.0), (3.0, 8.3), (1.5, 7.6), (1.4, 5.2), (1.4, 3.2)]
CIERRE = [(2.0, 1.7), (3.8, 1.6), (5.4, 2.2), (6.1, 3.6), (6.1, 5.4), (5.6, 7.0), (4.4, 8.2), (2.4, 8.3)]
VUELTA = [(1.4, 7.2), (1.4, 5.2), (1.7, 3.4), (2.9, 2.5), (5.2, 2.8), (7.0, 3.3), (8.4, 3.9), (9.2, 5.4), (9.4, 7.0),
          (8.5, 7.9), (7.0, 7.9), (5.2, 8.1), (3.0, 8.3), (1.5, 7.6), (1.5, 5.0), (1.5, 3.2), (2.4, 1.8), (4.0, 1.8), (5.4, 2.6),
          (7.0, 3.3), (8.4, 3.9), (9.2, 5.4), (9.8, 7.2), (11.2, 8.3), (12.4, 7.2), (12.6, 5.0), (12.5, 2.6), (11.2, 1.7),
          (9.0, 2.4), (7.0, 3.3), (5.2, 2.9), (3.8, 2.6), (2.0, 2.4)]


def curva(pts, ds=0.05):
    """Catmull-Rom por los puntos."""
    p = np.array([pts[0]] + list(pts) + [pts[-1]], float)
    out = []
    for i in range(1, len(p) - 2):
        n = max(2, int(np.hypot(*(p[i + 1] - p[i])) / ds))
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + [p[-1:]])


class Ruta(Node):
    def __init__(self):
        super().__init__("ruta_mapeo")
        vueltas = self.declare_parameter("completa", True).value
        self.esperar_orb = self.declare_parameter("esperar_orb", True).value
        self.v = self.declare_parameter("velocidad", 0.12).value
        self.ruta = curva(IDA + (CIERRE + VUELTA if vueltas else [(1.5, 2.0)]))
        self.i, self.pose, self.orb, self.fin = 0, None, -1, False
        self.espera = 0
        self.pv = self.create_publisher(NormalizedSpeedCommand, "/actuators/speed_normalized", 1)
        self.pd = self.create_publisher(NormalizedSteeringCommand, "/actuators/steering_normalized", 1)
        self.create_subscription(Odometry, "/sim/ground_truth_world", self.on_gt, 10)
        self.create_subscription(Int32, "/orbslam3/state", lambda m: setattr(self, "orb", m.data), 10)
        self.cli = self.create_client(Trigger, "/nav/guardar_mapa")
        self.create_timer(0.05, self.paso)
        largo = np.sum(np.hypot(*np.diff(self.ruta, axis=0).T))
        self.get_logger().info("Ruta de %.0f m. Espero a ORB-SLAM3..." % largo)

    def on_gt(self, m):
        q = m.pose.pose
        self.pose = (q.position.x, q.position.y, yaw_de(q.orientation))

    def manda(self, v, d):
        self.pv.publish(NormalizedSpeedCommand(value=float(v)))
        self.pd.publish(NormalizedSteeringCommand(value=float(d)))

    def paso(self):
        if self.fin or self.pose is None:
            return
        if self.espera < 60:  # 3 s con ORB-SLAM3 ya siguiendo
            self.espera += self.orb == 2 or not self.esperar_orb
            return
        x, y, th = self.pose
        w = self.ruta[self.i:self.i + 30]
        self.i += int(np.argmin(np.hypot(w[:, 0] - x, w[:, 1] - y)))
        if self.i >= len(self.ruta) - 4:
            self.manda(0, 0)
            self.fin = True
            self.get_logger().info("Fin de la ruta; guardando el mapa")
            if not self.cli.service_is_ready():
                self.get_logger().info("RECORRIDO TERMINADO (sin mapa que guardar)")
                return
            self.cli.call_async(Trigger.Request()).add_done_callback(self.listo)
            return
        r = np.hypot(self.ruta[self.i:, 0] - x, self.ruta[self.i:, 1] - y)
        far = np.nonzero(r >= 0.5)[0]
        tx, ty = self.ruta[self.i + far[0]] if far.size else self.ruta[-1]
        a = wrap(math.atan2(ty - y, tx - x) - th)
        delta = math.atan(0.255 * 2 * math.sin(a) / max(0.3, math.hypot(tx - x, ty - y)))
        self.manda(self.v, max(-0.95, min(0.95, delta / 0.505)))
        self.get_logger().info("%.0f %%  ORB %d" % (100 * self.i / len(self.ruta), self.orb), throttle_duration_sec=15.0)

    def listo(self, f):
        self.get_logger().info("%s\nRECORRIDO TERMINADO" % f.result().message)


def main():
    rclpy.init()
    n = Ruta()
    try:
        rclpy.spin(n)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
