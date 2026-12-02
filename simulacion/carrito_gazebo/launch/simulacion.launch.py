"""Todo el proyecto en Gazebo: carro + ORB-SLAM3 + EKF + rejilla (+ RRT* + seguidor).

  mapear:   ros2 launch carrito_gazebo simulacion.launch.py modo:=mapear  mapa:=sim_lab ruta:=true
  navegar:  ros2 launch carrito_gazebo simulacion.launch.py modo:=navegar mapa:=sim_lab
Más fácil: simulacion/sim.sh
"""
import os

from ament_index_python.packages import get_package_share_directory as share
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

ARGS = {"modo": "mapear", "mapa": "sim_lab", "gui": "true", "rviz": "true", "ruta": "false", "freno": "true",
        "x": "1.5", "y": "2.0", "yaw": "0.0", "resultados": "~/carrito_nav/resultados/sim", "actualizar": "true"}


def montar(ctx):
    g = {k: LaunchConfiguration(k).perform(ctx) for k in ARGS}
    res = os.path.expanduser(g["resultados"])

    def inc(paquete, archivo, args):
        return IncludeLaunchDescription(PythonLaunchDescriptionSource(os.path.join(share(paquete), "launch", archivo)),
                                        launch_arguments=args.items())
    orb = {"use_sim_time": "true"}
    orb.update({"atlas_save": g["mapa"]} if g["modo"] == "mapear" else {"atlas_load": g["mapa"], "localizar": "true"})
    out = [
        inc("carrito_gazebo", "gazebo.launch.py", {k: g[k] for k in ("gui", "x", "y", "yaw", "freno")}),
        inc("orbslam3_ros2", "orbslam3.launch.py", orb),
        inc("carrito_nav", "nav.launch.py", {"modo": g["modo"], "mapa": g["mapa"], "use_sim_time": "true",
                                             "rviz": g["rviz"], "resultados": res, "actualizar": g["actualizar"]}),
        Node(package="carrito_gazebo", executable="registro", parameters=[{"use_sim_time": True, "carpeta": res}]),
    ]
    if g["ruta"] == "true":
        out.append(Node(package="carrito_gazebo", executable="ruta_mapeo", output="screen", parameters=[{"use_sim_time": True}]))
    return out


def generate_launch_description():
    return LaunchDescription([DeclareLaunchArgument(k, default_value=v) for k, v in ARGS.items()]
                             + [OpaqueFunction(function=montar)])
