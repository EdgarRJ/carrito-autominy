#!/usr/bin/env python3
"""Prueba cada freno de seguridad con datos falsos. NO mueve el carro: otro dominio y solo localhost.

  python3 test/prueba_paros.py      (con ROS y carrito_nav ya en el entorno)
"""
import math
import os
import signal
import subprocess
import sys
import tempfile
import time

os.environ.update(ROS_DOMAIN_ID="45", ROS_LOCALHOST_ONLY="1")
os.environ.pop("CYCLONEDDS_URI", None)
os.environ.pop("ROS_AUTOMATIC_DISCOVERY_RANGE", None)
D = tempfile.mkdtemp(prefix="prueba_paros_")
os.environ["HOME"] = D

import rclpy  # noqa: E402
from autominy_msgs.msg import NormalizedSpeedCommand, Speed  # noqa: E402
from geometry_msgs.msg import PoseStamped  # noqa: E402
from nav_msgs.msg import Odometry, Path  # noqa: E402
from rclpy.qos import DurabilityPolicy, QoSProfile  # noqa: E402
from sensor_msgs.msg import LaserScan  # noqa: E402
from std_msgs.msg import Bool, String  # noqa: E402

log = open(os.path.join(D, "log.txt"), "w")


def lanza(exe, nombre, *extra):
    return subprocess.Popen(["ros2", "run", "carrito_nav", exe, "--ros-args", "-r", "__node:=" + nombre, *extra],
                            stdout=log, stderr=log, preexec_fn=os.setsid)


def mata(p, s=signal.SIGKILL):
    try:
        os.killpg(p.pid, s)
    except ProcessLookupError:
        pass


rclpy.init()
n = rclpy.create_node("falso")
latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
odom, scan = n.create_publisher(Odometry, "/nav/odom", 10), n.create_publisher(LaserScan, "/sensors/scan", 10)
plan, per = n.create_publisher(Path, "/nav/plan", latched), n.create_publisher(Bool, "/yolo/persona", 10)
meta = n.create_publisher(PoseStamped, "/goal_pose", 10)
vel = n.create_publisher(NormalizedSpeedCommand, "/actuators/speed_normalized", 10)
medida = n.create_publisher(Speed, "/sensors/speed", 10)
E = {"odom": True, "scan": True, "cerca": None, "carro": True, "atras": False, "persona": None, "x": 0.0, "cmd": [], "estado": "",
     "rapido": None}
n.create_subscription(NormalizedSpeedCommand, "/actuators/speed_normalized", lambda m: E["cmd"].append((time.monotonic(), m.value)), 50)
n.create_subscription(String, "/nav/estado", lambda m: E.__setitem__("estado", m.data), 10)


def tick():
    t = n.get_clock().now().to_msg()
    v = E["cmd"][-1][1] if E["cmd"] else 0.0
    E["x"] += 2.0 * v * 0.05                  # se mueve según lo que le mandan
    if E["odom"]:
        o = Odometry()
        o.header.stamp, o.header.frame_id = t, "orb_map"
        o.pose.pose.position.x, o.pose.pose.orientation.w = E["x"], 1.0
        odom.publish(o)
    if E["scan"]:
        s = LaserScan()
        s.header.stamp, s.header.frame_id = t, "laser"
        s.angle_min, s.angle_increment, s.range_min, s.range_max = -math.pi, 2 * math.pi / 720, 0.15, 12.0
        s.ranges = [3.0] * 720
        if E["carro"]:                        # el LiDAR ve al propio carro, como en el real
            s.ranges[328] = s.ranges[329] = s.ranges[330] = 0.23
        if E["cerca"]:                        # distancia desde el LiDAR; la defensa delantera está a 0.19 m
            for i in (*range(0, 15), *range(705, 720)):
                s.ranges[i] = E["cerca"]
        if E["atras"]:
            for i in range(345, 375):
                s.ranges[i] = 0.5
        scan.publish(s)
    if E["persona"] is not None:
        per.publish(Bool(data=E["persona"]))
    if E["rapido"] is not None:
        medida.publish(Speed(value=E["rapido"]))


n.create_timer(0.05, tick)


def gira(s):
    t0 = time.monotonic()
    while time.monotonic() - t0 < s:
        rclpy.spin_once(n, timeout_sec=0.02)


def manda_plan(largo=60.0, con_meta=True):
    if con_meta:
        meta.publish(PoseStamped())
        gira(0.3)
    p = Path()
    p.header.frame_id = "orb_map"
    for i in range(int(largo / 0.05)):
        q = PoseStamped()
        q.pose.position.x, q.pose.orientation.w = E["x"] + 0.05 * i, 1.0
        p.poses.append(q)
    plan.publish(p)


def ultimo(seg=0.3):
    c = [v for t, v in E["cmd"] if time.monotonic() - t < seg]
    return c[-1] if c else None


def hasta_cero(limite):
    """Segundos hasta que el último comando es 0 (None si nunca)."""
    t0 = time.monotonic()
    while time.monotonic() - t0 < limite:
        gira(0.02)
        if E["cmd"] and E["cmd"][-1][0] > t0 and E["cmd"][-1][1] == 0.0:
            return time.monotonic() - t0
    return None


malas = 0


def revisa(nombre, ok, detalle=""):
    global malas
    malas += not ok
    print("%s %s %s" % ("OK   " if ok else "FALLA", nombre, detalle), flush=True)


seg, vig = lanza("follower_node", "follower_nav", "-p", "reverse_offset:=0.11"), None
try:
    gira(4.0)
    manda_plan()
    gira(1.5)
    revisa("avanza con todo en orden", (ultimo() or 0) > 0, "(v=%s)" % ultimo())
    E["scan"] = False
    t = hasta_cero(3.0)
    revisa("se pierde el LiDAR: se detiene", t is not None and "LIDAR" in E["estado"] or t is not None, "en %.2f s" % (t or -1))
    E["scan"] = True
    gira(1.0)
    revisa("vuelve el LiDAR: sigue", (ultimo() or 0) > 0)
    E["odom"] = False
    t = hasta_cero(3.0)
    revisa("se pierde la posición: se detiene", t is not None, "en %.2f s" % (t or -1))
    E["odom"] = True
    gira(1.0)
    E["persona"] = True
    t = hasta_cero(3.0)
    revisa("persona cerca: se detiene", t is not None, "en %.2f s" % (t or -1))
    gira(1.0)
    revisa("persona sigue ahí: no avanza", ultimo() == 0.0)
    E["persona"] = None
    gira(2.5)
    revisa("YOLO se apaga: a los 1.5 s sigue", (ultimo() or 0) > 0)
    E["rapido"] = 0.40
    t = hasta_cero(2.0)
    revisa("las ruedas miden 0.40 m/s: suelta el motor", t is not None, "en %.2f s" % (t or -1))
    E["rapido"] = 0.15
    k = len(E["cmd"])
    gira(1.5)
    sube = [v for _, v in E["cmd"][k:] if v > 0][:12]
    revisa("baja a 0.15 m/s: vuelve a avanzar", (ultimo() or 0) > 0, "(v=%s)" % ultimo())
    E["rapido"] = None
    E["cerca"] = 0.50
    gira(1.5)
    revisa("obstáculo a 31 cm de la defensa: NO se detiene (zona de 25 cm)", (ultimo() or 0) > 0, "(v=%s)" % ultimo())
    E["cerca"] = 0.40
    t = hasta_cero(3.0)
    revisa("obstáculo a 21 cm de la defensa: se detiene", t is not None, "en %.2f s" % (t or -1))
    k = len(E["cmd"])
    gira(3.0)
    v = min(v for t, v in E["cmd"] if time.monotonic() - t < 1.0)
    revisa("obstáculo 2 s: retrocede (aunque el LiDAR vea al propio carro)", v < -0.12, "(v=%.2f, con compensación)" % v)
    tc = [t for t, v in E["cmd"][k:] if v == 0.0]
    tr = [t for t, v in E["cmd"][k:] if v < 0.0]
    revisa("antes de cambiar de sentido se queda quieto >= 0.4 s", bool(tc and tr) and tr[0] - tc[0] >= 0.4,
           "(%.2f s)" % ((tr[0] - tc[0]) if tc and tr else -1))
    revisa("arranca en rampa, no de golpe", len(sube) > 3 and sube[0] < max(sube), "(primeras órdenes %s)" % [round(v, 3) for v in sube[:4]])
    E["cerca"] = None
    gira(6.0)
    manda_plan()
    gira(1.0)
    print("     --- vigilante ---")
    vig = lanza("vigilante_node", "vigilante_nav")
    gira(3.0)
    manda_plan()
    gira(1.0)
    antes = ultimo()
    mata(seg)
    t = hasta_cero(4.0)
    revisa("el seguidor se muere de golpe (kill -9): el vigilante detiene", t is not None and (antes or 0) > 0, "en %.2f s (iba a v=%s)" % (t or -1, antes))
    gira(2.0)
    k = len(E["cmd"])
    gira(1.5)
    revisa("después se calla (no estorba a otros)", len(E["cmd"]) == k)
    for _ in range(20):
        vel.publish(NormalizedSpeedCommand(value=0.1))
        gira(0.05)
    t = hasta_cero(4.0)
    revisa("se corta el mando a media marcha: el vigilante detiene", t is not None, "en %.2f s" % (t or -1))
    print("     --- botón de alto ---")
    seg = lanza("follower_node", "follower_nav")
    fr = subprocess.Popen(["ros2", "run", "carrito_nav", "freno"], stdin=subprocess.PIPE, stdout=log, stderr=log, preexec_fn=os.setsid)
    gira(5.0)
    manda_plan()
    gira(1.5)
    antes = ultimo()
    fr.stdin.write(b"\n")
    fr.stdin.flush()
    t = hasta_cero(3.0)
    revisa("botón de alto (./carro.sh freno)", t is not None and (antes or 0) > 0, "en %.2f s" % (t or -1))
    gira(3.0)
    revisa("y no vuelve a arrancar solo", all(v == 0.0 for t, v in E["cmd"] if time.monotonic() - t < 2.0))
    print("     --- ruta que llega tarde ---")
    meta.publish(PoseStamped())
    gira(0.5)
    fr.stdin.write(b"\n")
    fr.stdin.flush()
    gira(1.5)
    manda_plan(con_meta=False)          # el planificador termina después del alto
    gira(2.0)
    revisa("alto mientras calcula la ruta: no arranca", all(v == 0.0 for t, v in E["cmd"] if time.monotonic() - t < 1.8))
    mata(seg)
    seg = lanza("follower_node", "follower_nav")
    k = time.monotonic()
    gira(5.0)
    revisa("se reinicia el seguidor: no sigue una ruta vieja", all(v == 0.0 for t, v in E["cmd"] if t > k))
    manda_plan()
    gira(1.5)
    revisa("con una meta nueva sí avanza", (ultimo() or 0) > 0)
    mata(fr)
finally:
    for p in (seg, vig):
        if p is not None:
            mata(p)
print("RESULTADO: %s" % ("todo bien" if malas == 0 else "%d fallas" % malas))
sys.exit(malas != 0)
