"""Mapeo autónomo en el carro real (10-dic, mapa auto8): figura y números para el reporte.

  python3 reporte/explorar_10dic.py      (lee reporte/datos/carro_10dic_explorar.tar.gz; no necesita ROS)

Salidas en reporte/figuras: real_explore.png y real_explore_resumen.txt
"""
import csv
import os
import re
import sys
import tarfile
import tempfile

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), "navegacion_slam", "carrito_nav"))
from carrito_nav.grid import GridMap  # noqa: E402

FIG = os.path.join(AQUI, "figuras")
T = tempfile.mkdtemp(prefix="explorar_10dic_")
with tarfile.open(os.path.join(AQUI, "datos", "carro_10dic_explorar.tar.gz")) as tf:
    tf.extractall(T, filter="data")
B = os.path.join(T, "carrito_nav")
RES = os.path.join(B, "resultados")
log = open(os.path.join(RES, "nav_explorar_auto8_20261210.log"), errors="replace").read()
orblog = open(os.path.join(B, "orbslam3", "orbslam3_auto8.log"), errors="replace").read()
ekf = np.loadtxt(os.path.join(RES, "corrida_20261210_145949", "ekf.txt"))
orb = np.loadtxt(os.path.join(RES, "corrida_20261210_145949", "orb.txt"))

out = []
p = out.append
fin = re.search(r"\[(\d+\.\d+)\] \[explorador_nav\]: EXPLORACIÓN TERMINADA \(([^)]*)\): (.*)", log)
t_fin = float(fin.group(1))
p("auto8: EXPLORACIÓN TERMINADA (%s): %s" % (fin.group(2), fin.group(3)))
ini = re.search(r"\[(\d+\.\d+)\] \[explorador_nav\]", log)
p("  primer mensaje del explorador: %.0f s antes del final" % (t_fin - float(ini.group(1))))
rech = [int(x) for x in re.findall(r"ORB OK  act=\d+ rech=(\d+)", log)]
vet = [int(x) for x in re.findall(r"vetos=(\d+)", log)]
tt = [float(x) for x in re.findall(r"\[(\d+\.\d+)\] \[ekf_nav\]: pose", log)]
antes = [r for r, t in zip(rech, tt) if t <= t_fin]
p("  poses de ORB-SLAM3 rechazadas por el filtro durante la exploración: %d; al final del registro: %d (vetos del LiDAR %d)" % (
    max(antes), rech[-1], vet[-1]))
perd = [float(x) for x in re.findall(r"\[(\d+\.\d+)\] \[orbslam3\]: Estado ORB-SLAM3: 3", orblog)]
nuevos = len(re.findall(r"Creation of new map with id", orblog))
p("  ORB-SLAM3: %d mapas creados; pérdidas a %s s del final de la exploración" % (
    nuevos, ", ".join("%+.0f" % (t - t_fin) for t in perd)))
i = np.searchsorted(ekf[:, 0], perd[0])
w = (ekf[:, 0] > t_fin + 10) & (ekf[:, 0] < t_fin + 45)      # de 10 a 45 s después del final
yaw = np.degrees(np.unwrap(np.arctan2(2 * (ekf[w, 7] * ekf[w, 6] + ekf[w, 4] * ekf[w, 5]),
                                      1 - 2 * (ekf[w, 5] ** 2 + ekf[w, 6] ** 2))))
ru = np.loadtxt(os.path.join(RES, "corrida_20261210_145949", "ruedas.txt"))
wr = (ru[:, 0] > t_fin + 10) & (ru[:, 0] < t_fin + 45)
p("  de 10 a 45 s después del final (seguidor detenido, sin órdenes): el giroscopio giró %.0f° netos (de %.0f° a %.0f°, "
  "barrido %.0f°); el filtro se trasladó %.2f m y la odometría de fábrica %.3f m: el carro lo giraron a mano" % (
      yaw[-1] - yaw[0], yaw[0], yaw[-1], yaw.max() - yaw.min(),
      np.hypot(*(ekf[w, 1:3].max(axis=0) - ekf[w, 1:3].min(axis=0))),
      np.hypot(*(ru[wr, 1:3].max(axis=0) - ru[wr, 1:3].min(axis=0)))))
m = orb[:, 0] > perd[-1] + 2
j = np.searchsorted(ekf[:, 0], orb[m, 0]).clip(0, len(ekf) - 1)
sep = np.hypot(orb[m, 1] - ekf[j, 1], orb[m, 2] - ekf[j, 2])
p("  después: ORB-SLAM3 (en su mapa nuevo) a %.2f m del filtro (mediana); el filtro no lo siguió" % np.median(sep))
dentro = ekf[ekf[:, 0] <= t_fin]
paso = np.hypot(*np.diff(dentro[:, 1:3], axis=0).T)
p("  recorrido del filtro durante la exploración: %.1f m (saltos > 0.3 m: %d)" % (paso.sum(), (paso > 0.3).sum()))
z = np.load(os.path.join(B, "mapas", "auto8.npz"))
lo, toc, r = z["logodds"], z["touched"], float(z["res"])
p("  mapa guardado: %.1f m² libres, %.1f m² ocupados (mismo criterio que lab3 y lab8)" % (
    (toc & (lo < -0.5)).sum() * r * r, (toc & (lo > 0.5)).sum() * r * r))
ina = np.load(os.path.join(B, "mapas", "auto8_inaccesible.npz"))      # criterio de inaccesible.py: geo >= 3 o mue >= 2
p("  capa de inaccesibles: %.1f m² (profundidad %.1f, muebles de YOLO %.1f; objetos etiquetados %d)" % (
    ((ina["geo"] >= 3) | (ina["mue"] >= 2)).sum() * r * r, (ina["geo"] >= 3).sum() * r * r, (ina["mue"] >= 2).sum() * r * r,
    len(ina["obj_clase"])))
ex = [x for x in csv.DictReader(open(os.path.join(RES, "exploracion.csv"))) if x["fecha"] >= "2026-12-10 15:00"]
res = {}
for x in ex:
    res[x["resultado"]] = res.get(x["resultado"], 0) + 1
p("  metas de frontera (exploracion.csv): %d: %s" % (len(ex), ", ".join("%s %d" % kv for kv in sorted(res.items()))))
texto = "\n".join(out)
print(texto)
open(os.path.join(FIG, "real_explore_resumen.txt"), "w").write(texto + "\n")

g = GridMap(0.05, 40.0)
g.load(os.path.join(B, "mapas", "auto8"), size_m=40.0)
y0, y1, x0, x1 = g.bounds(margin=10)
occ = g.occupancy(y0, y1, x0, x1)
org = (g.origin[0] + x0 * g.res, g.origin[1] + y0 * g.res)
ext = [org[0], org[0] + occ.shape[1] * g.res, org[1], org[1] + occ.shape[0] * g.res]
fig, ax = plt.subplots(figsize=(3.5, 3.5))
ax.imshow(np.where(occ < 0, 0.86, np.where(occ >= 55, 0.2, 1.0)), origin="lower", extent=ext, cmap="gray", vmin=0, vmax=1)
ax.plot(dentro[:, 1], dentro[:, 2], color="#0072B2", lw=1.0, label="Autonomous exploration (filter)")
gl = [x for x in ex if x["resultado"] == "llegó"]
ax.plot([float(x["meta_x"]) for x in gl], [float(x["meta_y"]) for x in gl], "o", ms=4, mfc="none", mec="#009E73",
        label="Frontier goals reached")
vt = [x for x in ex if x["resultado"] not in ("llegó",) and not x["resultado"].startswith("ya se")]
ax.plot([float(x["meta_x"]) for x in vt], [float(x["meta_y"]) for x in vt], "x", ms=4, color="#D55E00",
        label="Frontier goals vetoed")
ax.plot(ekf[i, 1], ekf[i, 2], "*", ms=8, color="#CC79A7", label="ORB-SLAM3 lost (after the end)")
ax.plot(0, 0, marker="^", ms=6, color="k", zorder=4)
ax.set_xlabel("x (m)", fontsize=7), ax.set_ylabel("y (m)", fontsize=7)
ax.tick_params(labelsize=6)
ax.legend(loc="lower left", fontsize=5.5, framealpha=0.95)
ax.set_aspect("equal")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "real_explore.png"), dpi=220, bbox_inches="tight", pad_inches=0.03)
print("figuras: real_explore.png, real_explore_resumen.txt")
