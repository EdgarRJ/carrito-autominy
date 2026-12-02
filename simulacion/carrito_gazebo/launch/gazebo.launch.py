"""Gazebo + carro + puente + adaptador. Publica los mismos tópicos que el carro real.

  ros2 launch carrito_gazebo gazebo.launch.py                ventana de Gazebo
  ros2 launch carrito_gazebo gazebo.launch.py gui:=false     sin ventana (más ligero)
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription, OpaqueFunction, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
import xacro


def montar(ctx):
    share = get_package_share_directory("carrito_gazebo")
    c = {k: LaunchConfiguration(k).perform(ctx) for k in ("gui", "mundo", "x", "y", "yaw", "freno")}
    mundo = os.path.join(share, "worlds", c["mundo"] + ".sdf")
    urdf = xacro.process_file(os.path.join(share, "urdf", "autominy.urdf.xacro")).toxml()
    gz_args = "-r -v2 " + ("" if c["gui"] == "true" else "-s --headless-rendering ") + mundo
    sim = [{"use_sim_time": True}]
    camara = []
    if c["gui"] == "true":  # ver el hall completo desde arriba
        camara = [TimerAction(period=8.0, actions=[ExecuteProcess(cmd=[
            "gz", "service", "-s", "/gui/move_to/pose", "--reqtype", "gz.msgs.GUICamera", "--reptype", "gz.msgs.Boolean",
            "--timeout", "5000", "--req", "pose: {position: {x: 7, y: -1.5, z: 11.5}, "
            "orientation: {x: -0.3536, y: 0.3536, z: 0.6124, w: 0.6124}}"])])]
    return camara + [
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(
                get_package_share_directory("ros_gz_sim"), "launch", "gz_sim.launch.py")),
            launch_arguments={"gz_args": gz_args, "on_exit_shutdown": "true"}.items()),
        Node(package="robot_state_publisher", executable="robot_state_publisher",
             parameters=[{"robot_description": urdf, "use_sim_time": True}]),
        Node(package="ros_gz_sim", executable="create", output="screen",
             arguments=["-world", "hall", "-name", "autominy", "-topic", "robot_description",
                        "-x", c["x"], "-y", c["y"], "-z", "0.01", "-Y", c["yaw"]]),
        Node(package="ros_gz_bridge", executable="parameter_bridge", name="puente",
             parameters=[{"config_file": os.path.join(share, "config", "puente.yaml"), "use_sim_time": True}]),
        Node(package="carrito_gazebo", executable="adaptador", output="screen",
             parameters=[{"use_sim_time": True, "freno_emergencia": c["freno"] == "true"}]),
        # en el carro lo publica ekf_se_map
        Node(package="tf2_ros", executable="static_transform_publisher", name="map_a_odom",
             arguments=["--frame-id", "map", "--child-frame-id", "odom"], parameters=sim),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("gui", default_value="true"),
        DeclareLaunchArgument("mundo", default_value="hall_lab"),
        DeclareLaunchArgument("x", default_value="1.5"),
        DeclareLaunchArgument("y", default_value="2.0"),
        DeclareLaunchArgument("yaw", default_value="0.0"),
        DeclareLaunchArgument("freno", default_value="true", description="imitar el freno de emergencia del carro"),
        OpaqueFunction(function=montar),
    ])
