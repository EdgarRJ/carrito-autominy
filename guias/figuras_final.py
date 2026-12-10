"""Figuras de la guía final a partir de los datos guardados en git.  python3 figuras_final.py

  figs/f_lab8_marcas.png   mapa lab8 (7-dic, con YOLO), las 17 marcas del piso y el último recorrido de medición (8-dic)
  figs/f_explorar_sim.png  se copia a mano de test/prueba_explorar.py (mapeo autónomo en el simulador)
"""
import json
import os
import sys
import tarfile
import tempfile

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

G = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(G)
sys.path.insert(0, os.path.join(R, "navegacion_slam", "carrito_nav"))
from carrito_nav.grid import GridMap  # noqa: E402

T = tempfile.mkdtemp(prefix="figs_final_")
with tarfile.open(os.path.join(R, "reporte", "datos", "carro_8dic.tar.gz")) as tf:
    tf.extractall(T, filter="data")
B = os.path.join(T, "carrito_nav")
g = GridMap(0.05, 40.0)
g.load(os.path.join(B, "mapas", "lab8"), size_m=40.0)
y0, y1, x0, x1 = g.bounds(margin=10)
occ = g.occupancy(y0, y1, x0, x1)
org = (g.origin[0] + x0 * g.res, g.origin[1] + y0 * g.res)
marcas = json.load(open(os.path.join(B, "mapas", "puntos_lab8.json")))
ekf = np.loadtxt(os.path.join(B, "resultados", "corrida_20261208_141515", "ekf.txt"))
paso = np.hypot(*np.diff(ekf[:, 1:3], axis=0).T)
ekf = ekf[np.concatenate([[True], paso < 0.3])]          # sin saltos de pose

TINTA, AZUL, NARANJA = "#14242d", "#257de0", "#f47230"
fig, ax = plt.subplots(figsize=(6.4, 6.4))
ext = [org[0], org[0] + occ.shape[1] * g.res, org[1], org[1] + occ.shape[0] * g.res]
ax.imshow(np.where(occ < 0, 0.86, np.where(occ >= 55, 0.25, 1.0)), origin="lower", extent=ext, cmap="gray", vmin=0, vmax=1)
ax.plot(ekf[:, 1], ekf[:, 2], color=AZUL, lw=2, label="recorrido solo, 8-dic (m6 a m17)")
nombres = sorted((k for k in marcas if k.startswith("m")), key=lambda k: int(k[1:]))
xy = np.array([marcas[k][:2] for k in nombres])
ax.scatter(xy[:, 0], xy[:, 1], s=46, color=NARANJA, edgecolor="white", linewidth=1.5, zorder=3, label="marcas en el piso")
for k, (x, y) in zip(nombres, xy):
    ax.annotate(k, (x, y), xytext=(5, 4), textcoords="offset points", fontsize=8, color=TINTA)
ax.plot(0, 0, marker="s", ms=8, color=TINTA, zorder=4)
ax.annotate("inicio", (0, 0), xytext=(6, -10), textcoords="offset points", fontsize=8, color=TINTA)
ax.set_xlabel("x (m)", color=TINTA)
ax.set_ylabel("y (m)", color=TINTA)
ax.tick_params(colors="#51646f", labelsize=8)
for s in ax.spines.values():
    s.set_color("#c5d0d6")
ax.legend(loc="lower left", fontsize=8, frameon=True, framealpha=0.95)
ax.set_aspect("equal")
fig.tight_layout()
fig.savefig(os.path.join(G, "figs", "f_lab8_marcas.png"), dpi=150)
print("figs/f_lab8_marcas.png")
