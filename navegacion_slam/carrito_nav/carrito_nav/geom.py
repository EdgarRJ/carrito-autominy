"""Utilidades geométricas. La orientación se maneja con cuaterniones en los mensajes (x, y, z, w)
y con yaw en el filtro 2D."""
import math


def wrap(a):
    """Ángulo a (-pi, pi]."""
    return math.atan2(math.sin(a), math.cos(a))


def yaw_from_quat(q):
    """Yaw (rad) de un cuaternión geometry_msgs/Quaternion."""
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


def quat_from_yaw(yaw):
    """Cuaternión (x, y, z, w) de una rotación pura en yaw."""
    return 0.0, 0.0, math.sin(yaw / 2.0), math.cos(yaw / 2.0)


def set_quat(msg_q, yaw):
    msg_q.x, msg_q.y, msg_q.z, msg_q.w = quat_from_yaw(yaw)


def compose(a, b):
    """Composición de poses 2D a ⊕ b, con a = (x, y, yaw)."""
    c, s = math.cos(a[2]), math.sin(a[2])
    return (a[0] + c * b[0] - s * b[1], a[1] + s * b[0] + c * b[1], wrap(a[2] + b[2]))


def inverse(a):
    c, s = math.cos(a[2]), math.sin(a[2])
    return (-c * a[0] - s * a[1], s * a[0] - c * a[1], -a[2])
