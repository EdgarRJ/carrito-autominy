#!/usr/bin/env python3
"""Prueba de los nodos completos con el simulador ligero. NO mueve el carro: usa otro dominio y solo localhost.

  python3 test/prueba_ros.py [--offset 0.11]     (con ROS y carrito_nav ya en el entorno; sirve en la laptop y en el NUC)
"""
import argparse
import json
import math
import os
import signal
import subprocess
import sys
import tempfile
import time

ap = argparse.ArgumentParser()
ap.add_argument("--offset", type=float, default=0.11, help="reverse_offset")
ap.add_argument("--dominio", default="43")
A = ap.parse_args()
os.environ.update(ROS_DOMAIN_ID=A.dominio, ROS_LOCALHOST_ONLY="1")
os.environ.pop("CYCLONEDDS_URI", None)
os.environ.pop("ROS_AUTOMATIC_DISCOVERY_RANGE", None)
D = tempfile.mkdtemp(prefix="prueba_ros_")
os.environ["HOME"] = D      # mapas, resultados y calibración van a una carpeta temporal

import numpy as np  # noqa: E402
import rclpy  # noqa: E402
from nav_msgs.msg import Odometry  # noqa: E402

from carrito_nav.grid import GridMap  # noqa: E402
from carrito_nav.metas_carro import Metas  # noqa: E402
from carrito_nav.sim_node import hall_lab  # noqa: E402

INI = (1.0, 1.0, 0.0)
# en coordenadas del hall; las dos últimas obligan a dar la vuelta
METAS = [(10.5, 1.3, 0), (7.2, 3.0, 90), (10.6, 6.2, 90), (4.5, 5.2, 180), (1.2, 5.0, -90), (1.5, 1.0, 0), (5.0, 1.0, 0), (1.5, 2.0, 180)]


def mapa():
    occ, res = hall_lab()
    g = GridMap(0.05, 40.0)
    a = np.linspace(-math.pi, math.pi, 360, endpoint=False)
    t = np.arange(0.15, 8.0, res * 0.5)
    for x in np.arange(0.8, 11.5, 0.8):
        for y in np.arange(0.8, 7.5, 0.8):
            if occ[int(y / res), int(x / res)]:
                continue
            ix = ((x + np.cos(a)[:, None] * t) / res).astype(int)
            iy = ((y + np.sin(a)[:, None] * t) / res).astype(int)
            fuera = (ix < 0) | (iy < 0) | (ix >= occ.shape[1]) | (iy >= occ.shape[0])
            h = fuera | occ[np.clip(iy, 0, occ.shape[0] - 1), np.clip(ix, 0, occ.shape[1] - 1)]
            r = np.where(h.any(1), t[h.argmax(1)], np.inf)
            g.integrate_scan((x - INI[0], y - INI[1], 0.0), (0.0, 0.0, 0.0), r, a[0], a[1] - a[0], 0.15, 12.0)
    g.save(os.path.join(D, "carrito_nav/mapas/prueba"))


mapa()
with open(os.path.join(D, "carrito_nav/calibracion.yaml"), "w") as f:
    f.write("follower_nav:\n  ros__parameters:\n    reverse_offset: %.2f\n" % A.offset)
log = open(os.path.join(D, "log.txt"), "w")
P = [subprocess.Popen(c, stdout=log, stderr=log, preexec_fn=os.setsid) for c in (
    ["ros2", "run", "carrito_nav", "sim_node", "--ros-args", "-p", "orb_noise:=[0.02,0.02,0.01]"],
    ["ros2", "launch", "carrito_nav", "nav.launch.py", "modo:=navegar", "mapa:=prueba"])]
rc = 1
try:
    time.sleep(8)
    rclpy.init()
    n = Metas()
    real, est = [], {}
    n.create_subscription(Odometry, "/sim/ground_truth", lambda m: real.append(m), 10)
    errs, ok = [], 0

    def xy(m):
        return m.pose.pose.position.x, m.pose.pose.position.y

    def on_nav(m):
        if real:
            errs.append(math.hypot(m.pose.pose.position.x - xy(real[-1])[0], m.pose.pose.position.y - xy(real[-1])[1]))
    n.create_subscription(Odometry, "/nav/odom", on_nav, 10)
    for x, y, g in METAS:
        meta = (x - INI[0], y - INI[1], math.radians(g))
        res, dur = n.ir(meta, 150.0)
        n.espera(lambda: False, 1.0)
        e = math.hypot(xy(real[-1])[0] - meta[0], xy(real[-1])[1] - meta[1]) if real else float("nan")
        ok += res == "llego" and e < 0.30
        print("meta (%.1f, %.1f): %s, error real %.1f cm, %.0f s" % (x, y, res, 100 * e, dur), flush=True)
    print("RESULTADO offset=%.2f: %d de %d metas.  Error del filtro: media %.1f cm, máx %.1f cm" % (
        A.offset, ok, len(METAS), 100 * np.mean(errs), 100 * np.max(errs)))
    cpu = subprocess.run("ps -eo pcpu,args | grep 'lib/[c]arrito_nav' | awk '{print $1, $NF, $4}' | cut -c1-60", shell=True,
                         capture_output=True, text=True).stdout
    print("CPU (%% por proceso):\n%s" % cpu)
    rc = 0 if ok == len(METAS) else 1
finally:
    for q in P:
        try:
            os.killpg(q.pid, signal.SIGINT)
        except ProcessLookupError:
            pass
    time.sleep(3)
    for q in P:
        try:
            os.killpg(q.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    print("bitácora:", os.path.join(D, "log.txt"))
sys.exit(rc)
