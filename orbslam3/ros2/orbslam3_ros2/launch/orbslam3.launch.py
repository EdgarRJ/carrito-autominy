"""ORB-SLAM3 RGB-D en el carro.

  ros2 launch orbslam3_ros2 orbslam3.launch.py atlas_save:=lab                  mapeo, guarda ~/orbslam3/datos/lab.osa al cerrar
  ros2 launch orbslam3_ros2 orbslam3.launch.py atlas_load:=lab localizar:=true   solo localización en lab.osa (no guarda)
  (ros2 launch no acepta argumentos vacíos como atlas_save:="": para no guardar, simplemente no se pasa)
"""
from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
import os

from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    cfg = str(Path(get_package_share_directory("orbslam3_ros2")) / "config" / "orbslam3.yaml")
    args = [
        DeclareLaunchArgument("atlas_load", default_value=""),
        DeclareLaunchArgument("atlas_save", default_value=""),
        DeclareLaunchArgument("localizar", default_value="false"),
        DeclareLaunchArgument("use_sim_time", default_value="false"),  # true solo en la simulación
    ]
    node = Node(
        package="orbslam3_ros2", executable="rgbd_node", name="orbslam3", output="screen",
        # Guardar el atlas al cerrar puede tardar: no mandar SIGTERM/SIGKILL a los 5 s (default de launch)
        sigterm_timeout="120", sigkill_timeout="60",
        # Pangolin y ORB-SLAM3 viven en ~/orbslam3 (no en /usr): asegurar que el cargador los encuentre
        additional_env={"LD_LIBRARY_PATH": ":".join([
            os.path.expanduser("~/orbslam3/local/lib"), os.path.expanduser("~/orbslam3/ORB_SLAM3/lib"),
            os.path.expanduser("~/orbslam3/ORB_SLAM3/Thirdparty/DBoW2/lib"),
            os.path.expanduser("~/orbslam3/ORB_SLAM3/Thirdparty/g2o/lib"),
            os.environ.get("LD_LIBRARY_PATH", "")])},
        parameters=[cfg, {
            "atlas_load": ParameterValue(LaunchConfiguration("atlas_load"), value_type=str),
            "atlas_save": ParameterValue(LaunchConfiguration("atlas_save"), value_type=str),
            "localization_only": ParameterValue(LaunchConfiguration("localizar"), value_type=bool),
            "use_sim_time": ParameterValue(LaunchConfiguration("use_sim_time"), value_type=bool),
        }],
    )
    return LaunchDescription(args + [node])
