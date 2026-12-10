"""EKF + rejilla, y opcionalmente planificador + seguidor. Sirve igual en el carro y en la simulación.

  mapear:   ros2 launch carrito_nav nav.launch.py modo:=mapear  mapa:=lab
            (guardar: ros2 service call /nav/guardar_mapa std_srvs/srv/Trigger)
  navegar:  ros2 launch carrito_nav nav.launch.py modo:=navegar mapa:=lab
  explorar: ros2 launch carrito_nav nav.launch.py modo:=explorar mapa:=lab   (mapea solo, sin mando: explorador_node)
En simulación agregar use_sim_time:=true
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

ARGS = {"modo": "mapear", "mapa": "lab", "use_sim_time": "false", "rviz": "false",
        # Al navegar (10-dic tarde): actualizar = el LiDAR va corrigiendo el mapa en vivo (paredes que faltaron al mapear;
        # la gente se borra sola al moverse) y no lo hace si el carro está mal ubicado. profundidad = la cámara suma lo
        # que ve a los lugares inaccesibles: apagada, porque ahí la gente se queda marcada y cerraba pasillos (8 y 10-dic).
        "resultados": "~/carrito_nav/resultados", "actualizar": "true", "profundidad": "false",
        "calibracion": "~/carrito_nav/calibracion.yaml"}   # si existe, manda sobre nav.yaml (solo en el carro)


def montar(ctx):
    share = get_package_share_directory("carrito_nav")
    g = {k: LaunchConfiguration(k).perform(ctx) for k in ARGS}
    if g["modo"] not in ("mapear", "navegar", "explorar"):
        raise RuntimeError("modo debe ser mapear, navegar o explorar")
    sim = {"use_sim_time": g["use_sim_time"] == "true"}
    base = [os.path.join(share, "config", "nav.yaml"), sim]
    cal = os.path.expanduser(g["calibracion"])
    if not sim["use_sim_time"] and os.path.exists(cal):
        base.insert(1, cal)
    res = {"results_dir": g["resultados"]}
    nav = g["modo"] == "navegar"

    def nodo(exe, nombre, extra):
        return Node(package="carrito_nav", executable=exe, name=nombre, output="screen", parameters=base + [extra])

    mapa = {"map_name": g["mapa"], "update": not nav or g["actualizar"] == "true"}
    if nav:
        mapa["map_load"] = g["mapa"]
    nodos = [nodo("ekf_node", "ekf_nav", {"lidar_map_topic": "/nav/map_ref" if nav else "/nav/map"}), nodo("mapper_node", "mapper_nav", mapa)]
    if not sim["use_sim_time"]:     # carro real: hombre muerto a bordo, registro para las métricas y freno de fábrica a 25 cm
        nodos += [nodo("vigilante_node", "vigilante_nav", {}), nodo("registro_node", "registro_nav", res),
                  nodo("freno_fabrica", "freno_fabrica", {})]
    if nav:
        nodos += [nodo("planner_node", "planner_nav", {**res, "map_name": g["mapa"]}), nodo("follower_node", "follower_nav", res)]
    if g["modo"] == "explorar":     # mapeo autónomo: se mapea como siempre, pero las metas las elige explorador_node
        nodos += [nodo("planner_node", "planner_nav", {**res, "ruta_aprendida": False}),
                  nodo("follower_node", "follower_nav", res), nodo("explorador_node", "explorador_nav", res)]
    # lugares inaccesibles (cámara + YOLO): también al mapear, así el mapa nuevo ya sale con sus muebles
    # con actualizar:=false (navegar) tampoco se suman obstáculos de la cámara: la gente junto al carro cerraba pasillos
    nodos.append(nodo("inaccesible_node", "inaccesible_nav",
                      {"map_name": g["mapa"], "usar_profundidad": not nav or g["profundidad"] == "true"}))
    if g["rviz"] == "true":
        nodos.append(Node(package="rviz2", executable="rviz2", parameters=[sim],
                          arguments=["-d", os.path.join(share, "config", "nav.rviz")]))
    return nodos


def generate_launch_description():
    return LaunchDescription([DeclareLaunchArgument(k, default_value=v) for k, v in ARGS.items()]
                             + [OpaqueFunction(function=montar)])
