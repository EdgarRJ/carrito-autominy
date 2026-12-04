"""Calibración del carro real, CON LAS RUEDAS EN EL AIRE. Escribe ~/carrito_nav/calibracion.yaml (lo lee nav.launch.py).

  ros2 run carrito_nav calibrar
Mide: lado de la dirección, sentido de avance, fuerza extra que necesita la reversa y signo del giroscopio.
"""
import math
import os
import time

import rclpy
from autominy_msgs.msg import NormalizedSpeedCommand, NormalizedSteeringCommand, Speed
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu, LaserScan

OUT = os.path.expanduser("~/carrito_nav/calibracion.yaml")
V = 0.08   # velocidad de prueba (normalizada)


class Calibrar(Node):
    def __init__(self):
        super().__init__("calibrar_nav")
        self.v_pub = self.create_publisher(NormalizedSpeedCommand, "/actuators/speed_normalized", 10)
        self.d_pub = self.create_publisher(NormalizedSteeringCommand, "/actuators/steering_normalized", 10)
        self.speeds, self.gyro, self.last_imu, self.scan = [], 0.0, None, None
        self.create_subscription(Speed, "/sensors/speed", lambda m: self.speeds.append(m.value), qos_profile_sensor_data)
        self.create_subscription(Imu, "/sensors/imu", self.on_imu, qos_profile_sensor_data)
        self.create_subscription(LaserScan, "/sensors/scan", lambda m: setattr(self, "scan", m), qos_profile_sensor_data)

    def on_imu(self, m):
        t = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9
        if self.last_imu is not None and 0.0 < t - self.last_imu < 0.2:
            self.gyro += m.angular_velocity.z * (t - self.last_imu)
        self.last_imu = t

    def send(self, v, d):
        a, b = NormalizedSpeedCommand(value=float(v)), NormalizedSteeringCommand(value=float(d))
        a.header.stamp = b.header.stamp = self.get_clock().now().to_msg()
        self.v_pub.publish(a)
        self.d_pub.publish(b)

    def hold(self, v, d, seg):
        """Manda (v, d) durante seg segundos y devuelve la velocidad media medida en la segunda mitad."""
        t0 = time.monotonic()
        self.speeds.clear()
        n = 0
        while time.monotonic() - t0 < seg:
            self.send(v, d)
            rclpy.spin_once(self, timeout_sec=0.02)
            if time.monotonic() - t0 < seg / 2:
                n = len(self.speeds)
        s = self.speeds[n:]
        return abs(sum(s) / len(s)) if s else float("nan")

    def stop(self):
        self.hold(0.0, 0.0, 0.8)

    def near(self):
        """Distancia mínima al frente y atrás, en las zonas que vigila el freno de emergencia del carro."""
        if self.scan is None:
            return None
        f = b = math.inf
        for i, r in enumerate(self.scan.ranges):
            a = abs(math.remainder(self.scan.angle_min + i * self.scan.angle_increment + math.pi, math.tau))
            if math.isfinite(r) and a < 0.35 and r > 0.07:
                f = min(f, r)
            elif math.isfinite(r) and a > math.pi - 0.35 and r > 0.28:
                b = min(b, r)
        return f, b


def si(texto):
    return input(texto + " (s/n): ").strip().lower().startswith("s")


def correr(n):
    n.hold(0.0, 0.0, 2.0)
    if not n.speeds or n.last_imu is None or n.scan is None:
        print("!! No llegan /sensors/speed, /sensors/imu o /sensors/scan. ¿Está encendido el carro?")
        return
    f, b = n.near()
    print("Espacio libre: %.2f m al frente, %.2f m atrás" % (f, b))
    if f <= 0.55 or b <= 0.76:
        print("!! Muy cerca: el freno de emergencia del carro no dejaría girar las ruedas.\n"
              "   Deja 1 m libre adelante y atrás, a la altura del LiDAR, y vuelve a correr esto.")
        return
    if input("¿El carro tiene LAS CUATRO RUEDAS EN EL AIRE? Escribe  aire  para seguir: ").strip() != "aire":
        print("Cancelado.")
        return

    print("\n1) Dirección")
    n.hold(0.0, 0.5, 1.5)
    steer_sign = 1.0 if si("   ¿Las ruedas delanteras apuntan a la IZQUIERDA del carro?") else -1.0
    n.stop()

    print("\n2) Avance")
    vf = n.hold(V, 0.0, 2.5)
    n.stop()
    print("   comando +%.2f -> %.2f m/s medidos" % (V, vf))
    if not vf > 0.03:
        print("!! Las ruedas no giraron. Revisa batería e interruptor del motor. No se guarda nada.")
        return
    speed_sign = 1.0 if si("   ¿Las ruedas giraron HACIA ADELANTE?") else -1.0

    print("\n3) Reversa (va subiendo la fuerza hasta igualar la velocidad de frente)")
    offset, v_best = None, 0.0
    for k in range(0, 9):
        o = 0.02 * k
        vr = n.hold(-speed_sign * (V + o), 0.0, 2.0)
        n.stop()
        print("   extra %.2f -> %.2f m/s" % (o, vr))
        offset, v_best = o, vr
        if vr >= 0.9 * vf:
            break
    if v_best < 0.5 * vf:
        print("!! La reversa no alcanzó ni la mitad de la velocidad de frente: anótalo, hay que revisarlo.")

    print("\n4) Giroscopio: con el carro apoyado en la mano o en el piso, gíralo 90° a la IZQUIERDA (visto desde arriba).")
    input("   Enter, y gíralo en los siguientes 6 segundos...")
    n.gyro = 0.0
    t0 = time.monotonic()
    while time.monotonic() - t0 < 6.0:
        rclpy.spin_once(n, timeout_sec=0.05)
    g = math.degrees(n.gyro)
    print("   el giroscopio midió %.0f°" % g)
    if abs(g) < 45:
        print("!! Muy poco giro para decidir el signo; se deja +1. Repite la calibración.")
    imu_sign = -1.0 if g < -45 else 1.0

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as h:
        h.write("# Hecho por 'ros2 run carrito_nav calibrar' el %s\n" % time.strftime("%Y-%m-%d %H:%M"))
        h.write("# frente %.3f m/s con %.2f; reversa %.3f m/s con %.2f (ruedas en el aire); giro de 90° medido: %.0f°\n"
                % (vf, V, v_best, V + offset, g))
        h.write("follower_nav:\n  ros__parameters:\n    steering_sign: %.1f\n    speed_sign: %.1f\n    reverse_offset: %.2f\n"
                % (steer_sign, speed_sign, offset))
        h.write("ekf_nav:\n  ros__parameters:\n    imu_yaw_sign: %.1f\n" % imu_sign)
    print("\nGuardado en %s:" % OUT)
    print(open(OUT).read())


def main():
    rclpy.init()
    n = Calibrar()
    try:
        correr(n)
    except (KeyboardInterrupt, EOFError):
        print("\nCancelado.")
    finally:
        for _ in range(5):
            n.send(0.0, 0.0)
            time.sleep(0.05)
        n.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
