#!/usr/bin/env python3

import math
import rclpy

from rclpy.node import Node
from nav_msgs.msg import Odometry
from tf_transformations import euler_from_quaternion, quaternion_from_euler


class OdomRelativa(Node):

    def _init_(self):
        super()._init_('odom_relativa')

        self.x0 = None
        self.y0 = None
        self.yaw0 = None

        self.subscription = self.create_subscription(
            Odometry,
            '/sensors/odom',
            self.odom_callback,
            10
        )

        self.publisher = self.create_publisher(
            Odometry,
            '/odom_relativa',
            10
        )

        self.get_logger().info(
            'Esperando odometria inicial del AutoMiny...'
        )

    def odom_callback(self, msg):

        x = msg.pose.pose.position.x
        y = msg.pose.pose.position.y

        q = msg.pose.pose.orientation

        _, _, yaw = euler_from_quaternion([
            q.x, q.y, q.z, q.w
        ])

        # Guardar el origen en la primera lectura
        if self.x0 is None:
            self.x0 = x
            self.y0 = y
            self.yaw0 = yaw

            self.get_logger().info(
                f'Origen establecido: '
                f'x={x:.3f}, y={y:.3f}, '
                f'yaw={yaw:.3f}'
            )

        # Desplazamiento respecto al origen
        dx = x - self.x0
        dy = y - self.y0

        # Rotar al sistema de coordenadas inicial
        c = math.cos(self.yaw0)
        s = math.sin(self.yaw0)

        x_rel = c * dx + s * dy
        y_rel = -s * dx + c * dy

        yaw_rel = math.atan2(
            math.sin(yaw - self.yaw0),
            math.cos(yaw - self.yaw0)
        )

        # Crear mensaje de odometria relativa
        odom = Odometry()

        odom.header = msg.header
        odom.header.frame_id = 'odom_relativa'
        odom.child_frame_id = msg.child_frame_id

        odom.pose.pose.position.x = x_rel
        odom.pose.pose.position.y = y_rel
        odom.pose.pose.position.z = msg.pose.pose.position.z

        q_rel = quaternion_from_euler(0.0, 0.0, yaw_rel)

        odom.pose.pose.orientation.x = q_rel[0]
        odom.pose.pose.orientation.y = q_rel[1]
        odom.pose.pose.orientation.z = q_rel[2]
        odom.pose.pose.orientation.w = q_rel[3]

        odom.twist = msg.twist

        # Covarianza de la posicion en el marco relativo
        odom.pose.covariance = list(msg.pose.covariance)
        odom.twist.covariance = list(msg.twist.covariance)

        self.publisher.publish(odom)


def main():
    rclpy.init()

    node = OdomRelativa()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
