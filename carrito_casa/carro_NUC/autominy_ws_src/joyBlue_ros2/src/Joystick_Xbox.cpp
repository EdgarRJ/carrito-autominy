import rclpy

from rclpy.node import Node
from rclpy.qos import QoSProfile, QoSReliabilityPolicy

from geometry_msgs.msg import Twist
from sensor_msgs.msg import Joy


class XboxTeleop(Node):

    def __init__(self):

        super().__init__('xbox_teleop')

        self.linear_scale = 0.15
        self.angular_scale = 0.8

        self.deadzone = 0.10

        qos = QoSProfile(
            depth=10,
            reliability=QoSReliabilityPolicy.RELIABLE
        )

        self.joy_subscriber = self.create_subscription(
            Joy,
            '/joy',
            self.joy_callback,
            qos
        )

        self.cmd_vel_publisher = self.create_publisher(
            Twist,
            '/cmd_vel',
            qos
        )

        self.get_logger().info('Xbox Teleop iniciado')


    def apply_deadzone(self, value):

        if abs(value) < self.deadzone:
            return 0.0

        return value

    def joy_callback(self, msg):

        A_button = msg.buttons[0]

        # Stick izquierdo
        left_x = msg.axes[0]
        left_y = msg.axes[1]

        left_x = self.apply_deadzone(left_x)
        left_y = self.apply_deadzone(left_y)

        cmd = Twist()

        if A_button:

            # En Xbox:
            # arriba normalmente = -1
            # por eso se invierte

            cmd.linear.x = -left_y * self.linear_scale

            # giro
            cmd.angular.z = left_x * self.angular_scale

        else:

            # STOP automático
            cmd.linear.x = 0.0
            cmd.angular.z = 0.0

        self.cmd_vel_publisher.publish(cmd)
        
        self.get_logger().info(
            f'Linear: {cmd.linear.x:.2f} | Angular: {cmd.angular.z:.2f}'
        )

def main(args=None):

    rclpy.init(args=args)

    node = XboxTeleop()

    try:

        rclpy.spin(node)

    except KeyboardInterrupt:

        pass

    finally:

        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':

    main()
