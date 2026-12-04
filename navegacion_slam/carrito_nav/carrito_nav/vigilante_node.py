"""Hombre muerto a bordo: si alguien mandó avanzar y deja de mandar comandos, detiene el carro.

El carro guarda el último comando de velocidad para siempre. Si se cae la WiFi mientras se maneja con 'mando', o se
cierra de golpe el seguidor, seguiría avanzando. Este nodo corre en el NUC, así que no depende de la WiFi.
"""
import time

import rclpy
from autominy_msgs.msg import NormalizedSpeedCommand
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

TOPIC = "/actuators/speed_normalized"


class Vigilante(Node):
    def __init__(self):
        super().__init__("vigilante_nav")
        self.timeout = self.declare_parameter("timeout_s", 0.5).value
        self.last, self.moving, self.zeros = time.monotonic(), False, 0
        self.pub = self.create_publisher(NormalizedSpeedCommand, TOPIC, 10)
        self.create_subscription(NormalizedSpeedCommand, TOPIC, self.on_cmd, 10)
        self.create_timer(0.1, self.check)

    def on_cmd(self, m):
        if m.value != 0.0:
            self.last, self.moving, self.zeros = time.monotonic(), True, 0
        elif self.zeros == 0:      # un 0 de otro nodo; los propios no cuentan
            self.moving = False

    def check(self):
        if not self.moving or time.monotonic() - self.last < self.timeout:
            return
        if self.zeros == 0:
            self.get_logger().warn("Sin comandos desde hace %.1f s y el carro iba andando: LO DETENGO" % self.timeout)
        self.stop()
        self.zeros += 1
        if self.zeros >= 10:
            self.moving, self.zeros = False, 0

    def stop(self):
        m = NormalizedSpeedCommand()
        m.header.stamp = self.get_clock().now().to_msg()
        self.pub.publish(m)


def main():
    rclpy.init()
    n = Vigilante()
    try:
        rclpy.spin(n)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if rclpy.ok():
            n.stop()
        n.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
