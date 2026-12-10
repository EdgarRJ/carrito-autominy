#!/usr/bin/env python3
"""Mapeo autónomo completo en el simulador ligero. NO mueve el carro: usa otro dominio y solo localhost.

  python3 test/prueba_explorar.py [--mundo casa] [--limite 900]

Arranca el simulador (mundo 'casa': 14 x 10 m, cinco cuartos) y nav.launch modo:=explorar, espera a que el explorador
termine y mide contra el mundo real del simulador:
  cobertura   % del espacio libre real (sin la franja de 15 cm junto a paredes) que quedó como libre en el mapa
  paredes     % de las celdas ocupadas del mapa que de verdad son pared o mueble (a 1 celda)
  holgura     distancia mínima del eje trasero del carro a una pared durante toda la prueba
"""
import argparse
import os
import signal
import subprocess
import sys
import tempfile
import time

ap = argparse.ArgumentParser()
ap.add_argument("--mundo", default="casa")
ap.add_argument("--limite", type=float, default=900.0, help="s máximos")
ap.add_argument("--offset", type=float, default=0.12, help="reverse_offset")
ap.add_argument("--dominio", default="44")
ap.add_argument("--inicio", default="1.0,1.0,0.0")
ap.add_argument("--orb-perdido", default="", help="x0,y0,x1,y1 del mundo: ahí ORB-SLAM3 pierde el seguimiento")
A = ap.parse_args()
os.environ.update(ROS_DOMAIN_ID=A.dominio, ROS_LOCALHOST_ONLY="1")
os.environ.pop("CYCLONEDDS_URI", None)
os.environ.pop("ROS_AUTOMATIC_DISCOVERY_RANGE", None)
D = tempfile.mkdtemp(prefix="prueba_explorar_")
os.environ["HOME"] = D

import numpy as np  # noqa: E402
import rclpy  # noqa: E402
from nav_msgs.msg import Odometry  # noqa: E402
from std_msgs.msg import String  # noqa: E402

from carrito_nav.explorar import clases  # noqa: E402
from carrito_nav.grid import GridMap, inflate  # noqa: E402
from carrito_nav.mundos import MUNDOS  # noqa: E402

INI = tuple(float(v) for v in A.inicio.split(","))
os.makedirs(os.path.join(D, "carrito_nav"), exist_ok=True)
with open(os.path.join(D, "carrito_nav/calibracion.yaml"), "w") as f:
    f.write("follower_nav:\n  ros__parameters:\n    reverse_offset: %.2f\n" % A.offset)
log = open(os.path.join(D, "log.txt"), "w")
P = [subprocess.Popen(c, stdout=log, stderr=log, preexec_fn=os.setsid) for c in (
    ["ros2", "run", "carrito_nav", "sim_node", "--ros-args", "-p", "mundo:=" + A.mundo,
     "-p", "initial_pose:=[%s]" % ",".join("%.3f" % v for v in INI), "-p", "orb_noise:=[0.02,0.02,0.01]"]
    + (["-p", "orb_lost_box:=[%s]" % A.orb_perdido] if A.orb_perdido else []),
    ["ros2", "launch", "carrito_nav", "nav.launch.py", "modo:=explorar", "mapa:=explorado"])]
world, wres = MUNDOS[A.mundo]()
# distancia de cada celda libre a la pared más cercana (para la holgura del carro)
yy, xx = np.nonzero(world)
rc = 1
try:
    rclpy.init()
    n = rclpy.create_node("prueba_explorar")
    E = {"estado": "", "gt": [], "visto": set()}

    def on_estado(m):
        if m.data != E["estado"]:
            print("   [%5.0f s] %s" % (time.monotonic() - t0, m.data[:140]), flush=True)
        E["estado"] = m.data
    n.create_subscription(String, "/nav/explorador/estado", on_estado, 10)
    n.create_subscription(Odometry, "/sim/ground_truth",
                          lambda m: E["gt"].append((m.pose.pose.position.x, m.pose.pose.position.y)), 10)
    t0 = time.monotonic()
    while time.monotonic() - t0 < A.limite and E["estado"] != "terminado" and not E["estado"].startswith("PAUSADO"):
        rclpy.spin_once(n, timeout_sec=0.2)
    if E["estado"].startswith("PAUSADO"):
        print("   se pausó solo (en el carro real, aquí lo sacan con el mando): " + E["estado"], flush=True)
    dur = time.monotonic() - t0
    fin = E["estado"] == "terminado"
    for _ in range(25):                 # que alcance a guardar el mapa
        rclpy.spin_once(n, timeout_sec=0.2)
    base = os.path.join(D, "carrito_nav/mapas/explorado")
    if not os.path.exists(base + ".npz"):
        subprocess.run(["ros2", "service", "call", "/nav/guardar_mapa", "std_srvs/srv/Trigger"], stdout=log, stderr=log, timeout=30)
    g = GridMap(0.05, 40.0)
    g.load(base)
    occ = g.occupancy()
    libre, ocupado, _ = clases(occ)
    # rejilla del mapa -> mundo: el marco orb_map empieza en la pose inicial del carro (sin giro)
    ny, nx = occ.shape
    cx = g.origin[0] + (np.arange(nx) + 0.5) * g.res + INI[0]
    cy = g.origin[1] + (np.arange(ny) + 0.5) * g.res + INI[1]
    wx = np.floor(cx / wres).astype(int)
    wy = np.floor(cy / wres).astype(int)
    dentro_x = (wx >= 0) & (wx < world.shape[1])
    dentro_y = (wy >= 0) & (wy < world.shape[0])
    W = np.ones((ny, nx), dtype=bool)
    W[np.ix_(dentro_y, dentro_x)] = world[np.ix_(wy[dentro_y], wx[dentro_x])]
    real_libre_mundo = ~inflate(world, 3)                      # sin la franja de 15 cm junto a paredes
    m_libre = np.zeros_like(world)
    iy, ix = np.nonzero(libre)
    ok = (wx[ix] >= 0) & (wx[ix] < world.shape[1]) & (wy[iy] >= 0) & (wy[iy] < world.shape[0])
    m_libre[wy[iy[ok]], wx[ix[ok]]] = True
    cobertura = (m_libre & real_libre_mundo).sum() / real_libre_mundo.sum()
    pared_cerca = inflate(W, 1)
    paredes_ok = (ocupado & pared_cerca).sum() / max(1, ocupado.sum())
    falso_libre = (libre & W & ~inflate(~W, 1)).sum()            # libre en el mapa pero dentro de una pared
    # holgura: distancia mínima del eje trasero a una pared
    pw = np.stack([(xx + 0.5) * wres, (yy + 0.5) * wres], axis=1)
    gt = np.array(E["gt"][::5]) + np.array(INI[:2]) if E["gt"] else np.zeros((0, 2))
    holgura = min((np.min(np.hypot(pw[:, 0] - x, pw[:, 1] - y)) for x, y in gt), default=float("nan"))
    rec = float(np.sum(np.hypot(*np.diff(np.array(E["gt"]), axis=0).T))) if len(E["gt"]) > 1 else 0.0
    print("RESULTADO mundo=%s: %s en %.0f s, %.1f m recorridos. Cobertura %.1f %%, paredes bien puestas %.1f %%, "
          "celdas libres dentro de paredes %d, holgura mínima %.2f m" % (
              A.mundo, "terminó" if fin else "NO terminó", dur, rec, 100 * cobertura, 100 * paredes_ok, falso_libre, holgura))
    csvp = os.path.join(D, "carrito_nav/resultados/exploracion.csv")
    if os.path.exists(csvp):
        filas = open(csvp).read().strip().splitlines()[1:]
        res = [f.split(",")[6] for f in filas]
        print("metas: %d (%s)" % (len(filas), ", ".join("%s %d" % (k, res.count(k)) for k in sorted(set(res)))))
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(7, 5))
        ext = [cx[0] - g.res / 2, cx[-1] + g.res / 2, cy[0] - g.res / 2, cy[-1] + g.res / 2]
        ax.imshow(np.where(occ < 0, 0.75, 1 - occ / 100.0), origin="lower", extent=ext, cmap="gray", vmin=0, vmax=1)
        ax.contour((np.arange(world.shape[1]) + 0.5) * wres, (np.arange(world.shape[0]) + 0.5) * wres, world.astype(float),
                   levels=[0.5], colors="tab:red", linewidths=0.6)
        if len(gt):
            ax.plot(gt[:, 0], gt[:, 1], color="tab:blue", lw=1.0, label="trayectoria real")
        ax.plot(INI[0], INI[1], "o", color="tab:green", label="inicio")
        ax.set_title("Mapeo autónomo (%s): cobertura %.0f %%, %.0f s, %.0f m" % (A.mundo, 100 * cobertura, dur, rec), fontsize=9)
        ax.legend(fontsize=7, loc="upper right")
        ax.set_aspect("equal")
        fig.tight_layout()
        fig.savefig(os.path.join(D, "exploracion.png"), dpi=110)
        print("figura:", os.path.join(D, "exploracion.png"))
    except Exception as e:  # noqa: BLE001
        print("sin figura:", e)
    rc = 0 if fin and cobertura >= 0.85 and falso_libre < 20 else 1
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
