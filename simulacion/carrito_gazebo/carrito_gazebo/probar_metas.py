"""Manda una lista de metas, una tras otra, y mide el error contra la pose real de Gazebo.

Las metas están en coordenadas del mundo de Gazebo y se pasan a orb_map (origen = donde arrancó el mapeo).
Escribe <carpeta>/metas_reales.csv. Columnas principales:
  error_real_m / error_real_grados   distancia entre la meta y donde quedó de verdad el carro
  error_creido_m                     la misma distancia según el EKF (lo único que se sabe en el carro real)
  freno_s                            segundos que actuó el freno de emergencia
"""
import csv
import math
import os
import time

import rclpy
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool, Int32, String
from std_srvs.srv import Trigger

from .adaptador import wrap, yaw_de

ORIGEN = (1.5, 2.0, 0.0)  # donde nace el carro al mapear (gazebo.launch.py)
METAS = [  # x, y (m), orientación final (grados)
    (5.0, 2.6, 0), (9.0, 2.4, 0), (12.4, 4.5, 90), (11.0, 8.2, 180), (5.2, 8.0, 180), (1.5, 6.0, -90),
    (2.6, 2.0, 0), (9.3, 6.4, 90), (3.2, 8.2, 180), (12.4, 2.6, -90), (1.6, 3.2, 180), (8.6, 8.0, 0),
    (6.0, 5.6, 90), (12.3, 7.2, 90), (4.2, 1.8, 180), (9.0, 4.4, 45), (2.2, 5.0, -90), (11.4, 1.8, 0),
    (5.6, 3.4, 180), (1.8, 8.0, 90)]


class Pruebas(Node):
    def __init__(self):
        super().__init__("probar_metas")
        d = os.path.expanduser(self.declare_parameter("carpeta", "~/carrito_nav/resultados/sim_navegar").value)
        self.limite = self.declare_parameter("tiempo_max", 180.0).value
        propias = self.declare_parameter("metas", "").value   # "x,y,grados; x,y,grados" (si no, las 20 de la lista)
        self.metas = [tuple(float(v) for v in m.split(",")) for m in propias.split(";")] if propias else METAS
        self.n = self.declare_parameter("cuantas", len(self.metas)).value
        os.makedirs(d, exist_ok=True)
        self.csv = os.path.join(d, "metas_reales.csv")
        self.gt = self.ekf = self.llego = None
        self.motivo, self.estado, self.orb, self.freno = "", "", -1, False
        self.cerca = math.inf
        self.pub = self.create_publisher(PoseStamped, "/goal_pose", 10)
        self.cancelar = self.create_client(Trigger, "/nav/cancelar")
        self.create_subscription(Odometry, "/sim/ground_truth", lambda m: setattr(self, "gt", self.pose(m)), 10)
        self.create_subscription(Odometry, "/nav/odom", lambda m: setattr(self, "ekf", self.pose(m)), 10)
        self.create_subscription(Bool, "/nav/goal_reached", lambda m: setattr(self, "llego", m.data), 10)
        self.create_subscription(Bool, "/sim/freno", lambda m: setattr(self, "freno", m.data), 10)
        self.create_subscription(Int32, "/orbslam3/state", lambda m: setattr(self, "orb", m.data), 10)
        self.create_subscription(String, "/nav/plan_info", lambda m: setattr(self, "motivo", m.data), 10)
        self.create_subscription(String, "/nav/estado", lambda m: setattr(self, "estado", m.data), 10)
        self.create_subscription(LaserScan, "/sensors/scan", self.on_scan, qos_profile_sensor_data)

    @staticmethod
    def pose(m):
        p = m.pose.pose
        return p.position.x, p.position.y, yaw_de(p.orientation)

    def on_scan(self, m):
        r = [v for v in m.ranges if math.isfinite(v)]
        if r:
            self.cerca = min(self.cerca, min(r))

    def ahora(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def gira(self, seg):
        t0 = time.monotonic()
        while time.monotonic() - t0 < seg:
            rclpy.spin_once(self, timeout_sec=0.05)

    def error(self, pose, meta):
        return math.hypot(pose[0] - meta[0], pose[1] - meta[1]), abs(math.degrees(wrap(pose[2] - meta[2])))

    def correr(self):
        self.get_logger().info("Espero la pose del carro (ORB-SLAM3 ubicándose)...")
        while self.ekf is None or self.gt is None or self.orb != 2 or self.pub.get_subscription_count() == 0:
            rclpy.spin_once(self, timeout_sec=0.1)
        self.gira(2.0)
        filas = []
        for i, (wx, wy, g) in enumerate(self.metas[:self.n]):
            x0, y0, t0 = ORIGEN
            c, s = math.cos(t0), math.sin(t0)
            meta = (c * (wx - x0) + s * (wy - y0), -s * (wx - x0) + c * (wy - y0), wrap(math.radians(g) - t0))
            m = PoseStamped()
            m.header.frame_id = "orb_map"
            m.header.stamp = self.get_clock().now().to_msg()
            m.pose.position.x, m.pose.position.y = meta[0], meta[1]
            m.pose.orientation.z, m.pose.orientation.w = math.sin(meta[2] / 2), math.cos(meta[2] / 2)
            self.llego, self.motivo, self.cerca = None, "", math.inf
            ini, rec, freno, perdido = self.gt, 0.0, 0.0, 0.0
            prev, t_ini = self.gt, self.ahora()
            t_prev = t_ini
            self.pub.publish(m)
            res = "tiempo agotado"
            while self.ahora() - t_ini < self.limite:
                rclpy.spin_once(self, timeout_sec=0.05)
                t = self.ahora()
                freno += (t - t_prev) * self.freno
                perdido += (t - t_prev) * (self.orb != 2)
                rec += math.hypot(self.gt[0] - prev[0], self.gt[1] - prev[1])
                prev, t_prev = self.gt, t
                if self.llego is not None:
                    res = "llegó" if self.llego else "abandonada"
                    break
                if self.motivo.startswith("SIN RUTA"):
                    res = "sin ruta"
                    break
            dur = self.ahora() - t_ini
            if res in ("tiempo agotado", "sin ruta") and self.cancelar.service_is_ready():
                self.cancelar.call_async(Trigger.Request())
            self.gira(1.5)  # que termine de frenar
            er, eg = self.error(self.gt, meta)
            ec, _ = self.error(self.ekf, meta)
            f = {"meta": i + 1, "x": wx, "y": wy, "grados": g, "resultado": res, "error_real_m": er, "error_real_grados": eg,
                 "error_creido_m": ec, "distancia_recta_m": math.hypot(ini[0] - meta[0], ini[1] - meta[1]), "recorrido_m": rec,
                 "duracion_s": dur, "freno_s": freno, "orb_perdido_s": perdido, "lidar_min_m": self.cerca}
            filas.append({k: round(v, 3) if isinstance(v, float) else v for k, v in f.items()})
            with open(self.csv, "w", newline="") as h:
                w = csv.DictWriter(h, fieldnames=list(f))
                w.writeheader()
                w.writerows(filas)
            self.get_logger().info("Meta %d (%.1f, %.1f): %s, error real %.2f m y %.0f°, %.0f s, %.1f m  [%s]" % (
                i + 1, wx, wy, res, er, eg, dur, rec, self.estado))
        ok = sum(f["resultado"] == "llegó" and f["error_real_m"] <= 0.30 for f in filas)
        self.get_logger().info("PRUEBA TERMINADA: llegó a %d de %d metas. Resultados en %s" % (ok, len(filas), self.csv))


def main():
    rclpy.init()
    n = Pruebas()
    try:
        n.correr()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
