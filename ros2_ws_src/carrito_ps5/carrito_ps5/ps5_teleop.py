"""Mando de PS5 -> /actuators/speed_normalized y /actuators/steering_normalized.

Controles (por defecto):
  R2            acelerar (adelante)
  L2            reversa (con la fuerza extra que necesita el carro: reverse_offset)
  stick izq X   dirección
  mantener L1   hombre muerto: sin L1 presionado se manda velocidad 0 medio segundo y luego el mando se calla
                (10-dic: mandaba ceros todo el tiempo y, abierto junto a la navegación, el carro avanzaba a tirones)
Si deja de llegar /joy (mando desconectado) se manda velocidad 0.
"""
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Joy
from autominy_msgs.msg import NormalizedSpeedCommand, NormalizedSteeringCommand


class PS5Teleop(Node):
    def __init__(self):
        super().__init__('ps5_teleop')
        p = self.declare_parameter
        self.axis_steer = p('axis_steering', 0).value     # stick izq X: izquierda = +1
        self.axis_fwd = p('axis_forward', 5).value      # R2
        self.axis_rev = p('axis_reverse', 2).value      # L2
        self.btn_enable = p('button_enable', 4).value   # L1 (-1 = sin hombre muerto)
        self.max_speed = p('max_speed', 0.3).value
        # el carro necesita más fuerza para ir en reversa que de frente (lo mide 'calibrar': reverse_offset 0.12);
        # sin esto, con max_speed bajo, L2 no lo mueve
        self.reverse_offset = p('reverse_offset', 0.12).value
        self.invert_steering = p('invert_steering', False).value
        self.invert_speed = p('invert_speed', False).value
        self.timeout = p('timeout', 0.5).value
        self.zero_tail = p('zero_tail', 0.5).value     # s mandando 0 al soltar L1, antes de callarse
        self.enabled, self.idle_since = False, None

        self.pub_speed = self.create_publisher(NormalizedSpeedCommand, '/actuators/speed_normalized', 10)
        self.pub_steer = self.create_publisher(NormalizedSteeringCommand, '/actuators/steering_normalized', 10)
        self.create_subscription(Joy, 'joy', self.on_joy, 10)
        self.create_timer(1.0 / p('rate', 20.0).value, self.publish)

        self.speed = 0.0
        self.steering = 0.0
        self.last_joy = None
        self.get_logger().info(f'max_speed={self.max_speed}  reverse_offset={self.reverse_offset}  (L1 + R2/L2 para moverse)')

    @staticmethod
    def trigger(value):
        # joy (SDL): gatillo suelto = 1.0, a fondo = -1.0  ->  0..1
        return min(max((1.0 - value) / 2.0, 0.0), 1.0)

    def on_joy(self, msg):
        self.last_joy = self.get_clock().now()
        a, b = msg.axes, msg.buttons
        enabled = self.btn_enable < 0 or (self.btn_enable < len(b) and bool(b[self.btn_enable]))
        self.enabled = enabled
        v = self.max_speed * (self.trigger(a[self.axis_fwd]) - self.trigger(a[self.axis_rev]))
        if v < -0.005:
            v -= self.reverse_offset
        self.speed = v * (-1 if self.invert_speed else 1) if enabled else 0.0
        self.steering = a[self.axis_steer] * (-1 if self.invert_steering else 1)

    def publish(self):
        now = self.get_clock().now()
        if self.last_joy is None or (now - self.last_joy).nanoseconds * 1e-9 > self.timeout:
            self.speed, self.enabled = 0.0, False
        if self.enabled:
            self.idle_since = None
        else:
            # sin L1: unos ceros para que el carro se quede quieto y luego silencio, para no pelear con la navegación
            if self.idle_since is None:
                self.idle_since = now
            if (now - self.idle_since).nanoseconds * 1e-9 > self.zero_tail:
                return
        stamp = now.to_msg()
        speed = NormalizedSpeedCommand(value=float(self.speed))
        steer = NormalizedSteeringCommand(value=float(self.steering))
        speed.header.stamp = steer.header.stamp = stamp
        self.pub_speed.publish(speed)
        self.pub_steer.publish(steer)

    def stop(self):
        self.pub_speed.publish(NormalizedSpeedCommand(value=0.0))


def main():
    rclpy.init()
    node = PS5Teleop()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.stop()
        node.destroy_node()
        rclpy.try_shutdown()
