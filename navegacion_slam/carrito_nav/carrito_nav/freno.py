"""Botón de alto: se deja abierto en una terminal de la laptop y, al dar Enter, detiene el carro.

  ./carro.sh freno
Ya está conectado cuando se necesita (no arranca nada ni pide contraseña en ese momento).
"""
import threading
import time

import rclpy
from autominy_msgs.msg import NormalizedSpeedCommand
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_srvs.srv import Trigger


class Freno(Node):
    def __init__(self):
        super().__init__("freno_nav")
        self.pub = self.create_publisher(NormalizedSpeedCommand, "/actuators/speed_normalized", 10)
        self.cli = self.create_client(Trigger, "/nav/cancelar")
        self.explorar = self.create_client(Trigger, "/nav/explorar/pausar")   # el mapeo autónomo no debe seguir solo

    def alto(self):
        t0 = time.monotonic()
        if self.explorar.service_is_ready():
            self.explorar.call_async(Trigger.Request())
        fut = self.cli.call_async(Trigger.Request()) if self.cli.service_is_ready() else None
        for _ in range(20):
            m = NormalizedSpeedCommand()
            m.header.stamp = self.get_clock().now().to_msg()
            self.pub.publish(m)
            time.sleep(0.05)
        if fut is None:
            return "velocidad 0 enviada (la navegación no está corriendo o no se ve)"
        while not fut.done() and time.monotonic() - t0 < 2.0:
            time.sleep(0.02)
        return "velocidad 0 enviada; " + (fut.result().message if fut.done() else "!! la navegación NO contestó")


def main():
    rclpy.init()
    n = Freno()
    h = threading.Thread(target=lambda: _gira(n), daemon=True)
    h.start()
    time.sleep(2.0)
    carro = n.pub.get_subscription_count() > 0
    print("Carro %s.  Navegación %s." % ("a la vista" if carro else "NO SE VE (¿WiFi carrito?)",
                                        "lista" if n.cli.service_is_ready() else "todavía no corre"), flush=True)
    try:
        while True:
            input(">>> ENTER = ALTO   (Ctrl+C para salir) ")
            print("    " + n.alto(), flush=True)
    except (KeyboardInterrupt, EOFError):
        pass
    rclpy.try_shutdown()


def _gira(n):
    try:
        rclpy.spin(n)
    except (ExternalShutdownException, KeyboardInterrupt):
        pass
    except Exception:  # noqa: BLE001  (al cerrar)
        pass


if __name__ == "__main__":
    main()
