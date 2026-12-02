"""EKF + rejilla, y opcionalmente planificador + seguidor. Sirve igual en el carro y en la simulación.

  mapear:   ros2 launch carrito_nav nav.launch.py modo:=mapear  mapa:=lab
            (guardar: ros2 service call /nav/guardar_mapa std_srvs/srv/Trigger)
  navegar:  ros2 launch carrito_nav nav.launch.py modo:=navegar mapa:=lab
En simulación agregar use_sim_time:=true
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

ARGS = {"modo": "mapear", "mapa": "lab", "use_sim_time": "false", "rviz": "false",
        "resultados": "~/carrito_nav/resultados", "actualizar": "true"}


def montar(ctx):
    share = get_package_share_directory("carrito_nav")
    g = {k: LaunchConfiguration(k).perform(ctx) for k in ARGS}
    if g["modo"] not in ("mapear", "navegar"):
        raise RuntimeError("modo debe ser mapear o navegar")
    sim = {"use_sim_time": g["use_sim_time"] == "true"}
    base = [os.path.join(share, "config", "nav.yaml"), sim]
    res = {"results_dir": g["resultados"]}
    nav = g["modo"] == "navegar"

    def nodo(exe, nombre, extra):
        return Node(package="carrito_nav", executable=exe, name=nombre, output="screen", parameters=base + [extra])

    mapa = {"map_name": g["mapa"], "update": not nav or g["actualizar"] == "true"}
    if nav:
        mapa["map_load"] = g["mapa"]
    nodos = [nodo("ekf_node", "ekf_nav", {"lidar_map_topic": "/nav/map_ref" if nav else "/nav/map"}), nodo("mapper_node", "mapper_nav", mapa)]
    if nav:
        nodos += [nodo("planner_node", "planner_nav", res), nodo("follower_node", "follower_nav", res)]
    if g["rviz"] == "true":
        nodos.append(Node(package="rviz2", executable="rviz2", parameters=[sim],
                          arguments=["-d", os.path.join(share, "config", "nav.rviz")]))
    return nodos


def generate_launch_description():
    return LaunchDescription([DeclareLaunchArgument(k, default_value=v) for k, v in ARGS.items()]
                             + [OpaqueFunction(function=montar)])
