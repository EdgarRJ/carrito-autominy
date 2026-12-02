"""Guarda las trayectorias (formato TUM) para comparar contra la pose real de Gazebo.

  real.txt (Gazebo)  ekf.txt (/nav/odom)  orb.txt (/orbslam3/odom)  ruedas.txt (/sensors/odom)
  estado.csv: tiempo, estado de ORB-SLAM3, freno de emergencia activo
"""
import os

import rclpy
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import Bool, Int32


class Registro(Node):
    def __init__(self):
        super().__init__("registro")
        d = os.path.expanduser(self.declare_parameter("carpeta", "~/carrito_nav/resultados/sim").value)
        os.makedirs(d, exist_ok=True)
        self.f = {}
        for nombre, topico in (("real", "/sim/ground_truth"), ("ekf", "/nav/odom"), ("orb", "/orbslam3/odom"),
                               ("ruedas", "/sensors/odom")):
            self.f[nombre] = open(os.path.join(d, nombre + ".txt"), "w")
            self.create_subscription(Odometry, topico, lambda m, n=nombre: self.guarda(n, m), 50)
        self.e = open(os.path.join(d, "estado.csv"), "w")
        self.orb, self.freno = -1, False
        self.create_subscription(Int32, "/orbslam3/state", lambda m: setattr(self, "orb", m.data), 10)
        self.create_subscription(Bool, "/sim/freno", lambda m: setattr(self, "freno", m.data), 10)
        self.create_timer(0.1, self.estado)

    def guarda(self, n, m):
        t = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9
        p, q = m.pose.pose.position, m.pose.pose.orientation
        self.f[n].write("%.4f %.5f %.5f %.5f %.6f %.6f %.6f %.6f\n" % (t, p.x, p.y, p.z, q.x, q.y, q.z, q.w))

    def estado(self):
        self.e.write("%.2f,%d,%d\n" % (self.get_clock().now().nanoseconds * 1e-9, self.orb, self.freno))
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
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
