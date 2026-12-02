from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    max_speed = LaunchConfiguration('max_speed')
    invert_steering = LaunchConfiguration('invert_steering')
    return LaunchDescription([
        DeclareLaunchArgument('max_speed', default_value='0.3'),
        DeclareLaunchArgument('invert_steering', default_value='false'),
        Node(package='joy', executable='joy_node',
             parameters=[{'deadzone': 0.05, 'autorepeat_rate': 20.0}]),
        Node(package='carrito_ps5', executable='ps5_teleop', output='screen',
             parameters=[{'max_speed': max_speed, 'invert_steering': invert_steering}]),
    ])
