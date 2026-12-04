"""Guarda la corrida del carro real para las métricas y figuras del reporte.

  ekf.txt (/nav/odom)  orb.txt (/orbslam3/odom)  ruedas.txt (/sensors/odom)   formato TUM
  estado.csv: tiempo, estado de ORB-SLAM3, ajuste del LiDAR (0..1), std_x, std_y, std_yaw, estado del seguidor
"""
import csv
import os
import time

import rclpy
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray, Int32, String


class Registro(Node):
    def __init__(self):
        super().__init__("registro_nav")
        base = os.path.expanduser(self.declare_parameter("results_dir", "~/carrito_nav/resultados").value)
        self.d = os.path.join(base, "corrida_" + time.strftime("%Y%m%d_%H%M%S"))
        os.makedirs(self.d, exist_ok=True)
        self.f, self.last = {}, {}
        for nombre, topico in (("ekf", "/nav/odom"), ("orb", "/orbslam3/odom"), ("ruedas", "/sensors/odom")):
            self.f[nombre], self.last[nombre] = open(os.path.join(self.d, nombre + ".txt"), "w"), 0.0
            self.create_subscription(Odometry, topico, lambda m, n=nombre: self.guarda(n, m), 20)
        self.e = open(os.path.join(self.d, "estado.csv"), "w", newline="")
        self.w = csv.writer(self.e)
        self.w.writerow(["t", "orb", "lidar", "std_x", "std_y", "std_yaw", "seguidor"])
        self.orb, self.info, self.nav = -1, [], ""
        self.create_subscription(Int32, "/orbslam3/state", lambda m: setattr(self, "orb", m.data), 10)
        self.create_subscription(Float64MultiArray, "/nav/ekf_info", lambda m: setattr(self, "info", list(m.data)), 10)
        self.create_subscription(String, "/nav/estado", lambda m: setattr(self, "nav", m.data), 10)
        self.create_timer(0.2, self.estado)
        self.get_logger().info("Guardando la corrida en " + self.d)

    def guarda(self, n, m):
        t = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9
        if t - self.last[n] < 0.045:      # 20 Hz bastan (la odometría llega a 100 Hz)
            return
        self.last[n] = t
        p, q = m.pose.pose.position, m.pose.pose.orientation
        self.f[n].write("%.4f %.5f %.5f %.5f %.6f %.6f %.6f %.6f\n" % (t, p.x, p.y, p.z, q.x, q.y, q.z, q.w))

    def estado(self):
        i = self.info + [float("nan")] * (7 - len(self.info))
        self.w.writerow(["%.2f" % (self.get_clock().now().nanoseconds * 1e-9), self.orb, "%.3f" % i[6], "%.4f" % i[2],
                         "%.4f" % i[3], "%.4f" % i[4], self.nav])
        for f in (*self.f.values(), self.e):
            f.flush()


def main():
    rclpy.init()
    n = Registro()
    try:
        rclpy.spin(n)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        n.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
