#!/usr/bin/env python3
"""Metas en CUALQUIER punto libre del mapa real B (lab8), sin ROS: el RRT* real del carro (rrt_star.py, con los
parámetros de nav.yaml) más un seguidor sin simular el seguimiento (el seguidor real tiene paros y maniobras que aquí no se modelan).

Para cada prueba: inicio y meta al azar en el espacio libre navegable (rejilla inflada 0.20 m + capa de inaccesibles),
orientación inicial al azar. Mide: éxito del plan, tiempo, largo contra el camino más corto en la rejilla (Dijkstra),
holgura mínima del plan y de la trayectoria simulada a los obstáculos reales, curvatura máxima, maniobras y error final.

  /usr/bin/python3 reporte/planeacion_mapa_real.py [--n 200]
  /usr/bin/python3 reporte/planeacion_mapa_real.py --mapa B [--sin-capa]     (A = lab3, B = lab8, C = auto8)
Salidas: reporte/figuras/plan_offline_<mapa>.png y plan_offline_<mapa>_resumen.txt
El RRT* es "anytime" con presupuesto de 1.5 s: las cifras cambian un poco de una corrida a otra.
"""
import argparse
import heapq
import math
import os
import sys
import tarfile
import tempfile
from multiprocessing import Pool

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(RAIZ, "navegacion_slam", "carrito_nav"))
from carrito_nav.grid import GridMap, inflate  # noqa: E402
from carrito_nav.rrt_star import RRTStar  # noqa: E402

FIG = os.path.join(AQUI, "figuras")
RES, RADIO, OCC = 0.05, 0.20, 55                 # nav.yaml: robot_radius 0.20, occupied_threshold 55
KMAX = 1 / 0.47                                   # curvatura máxima del carro (radio mínimo 0.47 m, Tabla I)

MAPA = sys.argv[sys.argv.index("--mapa") + 1] if "--mapa" in sys.argv else "A"
SIN_CAPA = "--sin-capa" in sys.argv
TAR, NOMBRE, MAPEO = {"A": ("carro_4dic.tar.gz", "lab3", "corrida_20261204_121929"),
                      "B": ("carro_8dic.tar.gz", "lab8", "corrida_20261207_133848"),
                      "C": ("carro_10dic_explorar.tar.gz", "auto8", "corrida_20261210_145949")}[MAPA]
T = tempfile.mkdtemp(prefix="plan_offline_")
with tarfile.open(os.path.join(AQUI, "datos", TAR)) as tf:
    tf.extractall(T, filter="data")
B = os.path.join(T, "carrito_nav")
g = GridMap(RES, 40.0)
g.load(os.path.join(B, "mapas", NOMBRE), size_m=40.0)
occ = g.occupancy()
obst_real = occ >= OCC                                           # paredes y muebles que vio el LiDAR
fina = os.path.join(B, "mapas", NOMBRE + "_inaccesible.npz")
if os.path.exists(fina) and not SIN_CAPA:                                         # capa de inaccesibles (criterio de inaccesible.py)
    ina = np.load(fina)
    nogo = (ina["geo"] >= 3) | (ina["mue"] >= 2)
else:
    nogo = np.zeros_like(obst_real)
obst = obst_real | (occ < 0) | nogo                              # lo que el planeador trata como obstáculo
libre = ~inflate(obst, int(math.ceil(RADIO / RES)))
import glob as _glob
_tray = _glob.glob(os.path.join(B, "**", MAPEO, "ekf.txt"), recursive=True)
TRAY = np.loadtxt(_tray[0])[:, 1:3] if _tray else np.zeros((0, 2))   # recorrido del mapeo (para medir metas fuera de él)
ORIG = g.origin

# componente navegable que contiene el origen del mapa (donde empezó el mapeo)
def componente(mask, semilla):
    comp = np.zeros_like(mask)
    pila = [semilla]
    while pila:
        y, x = pila.pop()
        if 0 <= y < mask.shape[0] and 0 <= x < mask.shape[1] and mask[y, x] and not comp[y, x]:
            comp[y, x] = True
            pila += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    return comp

c0 = (int((0 - ORIG[1]) / RES), int((0 - ORIG[0]) / RES))
sys.setrecursionlimit(10000)
nav = componente(libre, c0)
cel = np.argwhere(nav)

# distancia de cada celda al obstáculo real más cercano (holgura), por barrido de discos (sin scipy)
def distancia_obstaculo(o, rmax=1.0):
    d = np.full(o.shape, rmax)
    r = int(rmax / RES)
    ys, xs = np.nonzero(o)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            dd = math.hypot(dx, dy) * RES
            if dd >= rmax:
                continue
            yy, xx = ys + dy, xs + dx
            k = (yy >= 0) & (yy < o.shape[0]) & (xx >= 0) & (xx < o.shape[1])
            np.minimum.at(d, (yy[k], xx[k]), dd)
    return d

DIST = distancia_obstaculo(obst_real | nogo)

def a_celda(p):
    return int((p[1] - ORIG[1]) / RES), int((p[0] - ORIG[0]) / RES)

def a_xy(c):
    return np.array([ORIG[0] + (c[1] + 0.5) * RES, ORIG[1] + (c[0] + 0.5) * RES])

def holgura(pts):
    return min(DIST[a_celda(p)] for p in pts)

def dijkstra(a, b):
    """Largo del camino más corto en la rejilla navegable (8 vecinos)."""
    dist = {a: 0.0}
    cola = [(0.0, a)]
    pasos = [(dy, dx, math.hypot(dy, dx) * RES) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]
    while cola:
        d, u = heapq.heappop(cola)
        if u == b:
            return d
        if d > dist.get(u, 1e9):
            continue
        for dy, dx, w in pasos:
            v = (u[0] + dy, u[1] + dx)
            if nav[v] and d + w < dist.get(v, 1e9):
                dist[v] = d + w
                heapq.heappush(cola, (d + w, v))
    return float("nan")

def tramos_cerrados(ruta, window=0.20):
    """Posiciones (m desde el inicio) donde la curvatura supera la del carro; mismo método que rrt_star.max_curvature."""
    q = np.asarray(ruta)
    seg = np.hypot(*np.diff(q, axis=0).T)
    s_ac = np.concatenate([[0.0], np.cumsum(seg)])
    k = max(1, int(round(window / max(np.median(seg), 1e-3))))
    pos = []
    for i in range(k, len(q) - k):
        a, b, c = q[i - k], q[i], q[i + k]
        ab, bc, ca = np.hypot(*(b - a)), np.hypot(*(c - b)), np.hypot(*(a - c))
        area2 = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
        if ab * bc * ca > 1e-9 and 2.0 * area2 / (ab * bc * ca) > KMAX:
            pos.append(s_ac[i])
    return pos

def prueba(k):
    rng = np.random.default_rng(1000 + k)
    while True:
        a, b = cel[rng.integers(len(cel))], cel[rng.integers(len(cel))]
        if np.hypot(*(a - b)) * RES >= 1.0:              # metas a 1 m o más del inicio
            break
    p0, pm, th0 = a_xy(a), a_xy(b), rng.uniform(-math.pi, math.pi)
    rrt = RRTStar(libre, RES, ORIG, seed=k)              # parámetros por defecto = nav.yaml (paso 0.35, 10 %, 0.9 m, 1.5 s)
    ruta = rrt.plan(p0, pm, start_yaw=th0)
    r = dict(k=k, ini=p0, meta=pm, ok=ruta is not None and len(ruta) > 1, geo=dijkstra(tuple(a), tuple(b)),
             fuera=float(np.min(np.hypot(TRAY[:, 0] - pm[0], TRAY[:, 1] - pm[1]))) if len(TRAY) else float("nan"))
    if r["ok"]:
        s = rrt.stats
        tc = tramos_cerrados(ruta)
        r.update(cerr_ini=bool(tc) and max(tc) <= 1.0, cerr_otro=bool(tc) and max(tc) > 1.0)
        r.update(t=s["tiempo_s"], largo=s["largo_final_m"], curv=s["curvatura_max"], hplan=holgura(ruta), ruta=np.asarray(ruta))
    return r

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--mapa", default="A")
    ap.add_argument("--sin-capa", action="store_true")
    n = ap.parse_args().n
    with Pool(min(os.cpu_count() or 4, 20)) as pool:
        R = pool.map(prueba, range(n))
    ok = [r for r in R if r["ok"]]
    lleg = ok
    arr = lambda c, rs=ok: np.array([r[c] for r in rs], dtype=float)
    out = []
    p = out.append
    p("METAS AL AZAR EN EL MAPA REAL %s (%s), RRT* real del carro; %d pruebas" % (MAPA, NOMBRE, n))
    p("  espacio navegable: %.1f m² (rejilla inflada %.2f m%s), metas a >= 1 m del inicio" % (nav.sum() * RES * RES, RADIO, " + capa de inaccesibles" if nogo.any() else ", sin capa"))
    p("  planes encontrados: %d de %d (%.1f %%)" % (len(ok), n, 100 * len(ok) / n))
    p("  tiempo de planeación: media %.2f s, máx %.2f s" % (arr("t").mean(), arr("t").max()))
    rel = arr("largo") / arr("geo")
    p("  largo del plan / camino más corto en la rejilla: mediana %.2f, p90 %.2f (largo medio %.1f m, máx %.1f m)" % (
        np.median(rel), np.percentile(rel, 90), arr("largo").mean(), arr("largo").max()))
    p("  holgura mínima del plan a obstáculos reales: mínimo %.2f m, mediana %.2f m" % (arr("hplan").min(), np.median(arr("hplan"))))
    cv = arr("curv")
    p("  curvatura máxima del plan: mediana %.2f 1/m; planes que exceden la del carro (%.2f 1/m): %d (%.1f %%)" % (
        np.median(cv), KMAX, (cv > KMAX).sum(), 100 * (cv > KMAX).mean()))
    p("    de ellos, solo en el primer metro (giro de arranque): %d; más adelante (esquinas o puertas): %d" % (
        sum(r["cerr_ini"] for r in ok), sum(r["cerr_otro"] for r in ok)))
    fu = np.array([r["fuera"] for r in R])
    p("  metas a más de 0.45 m del recorrido de mapeo (fuera de la ruta aprendida): %d de %d (%.0f %%); a más de 1 m: %d" % (
        (fu > 0.45).sum(), n, 100 * (fu > 0.45).mean(), (fu > 1.0).sum()))
    texto = "\n".join(out)
    print(texto)
    open(os.path.join(FIG, "plan_offline_%s%s_resumen.txt" % (MAPA, "_sin_capa" if SIN_CAPA else "")), "w").write(texto + "\n")

    # figura: mapa B con las metas (verde = llegó, rojo = no) y algunas rutas
    y0, y1 = np.nonzero(g.touched.any(axis=1))[0][[0, -1]]
    x0, x1 = np.nonzero(g.touched.any(axis=0))[0][[0, -1]]
    sub = occ[y0:y1, x0:x1]
    ext = [ORIG[0] + x0 * RES, ORIG[0] + x1 * RES, ORIG[1] + y0 * RES, ORIG[1] + y1 * RES]
    fig, ax = plt.subplots(figsize=(3.5, 3.4))
    img = np.where(sub < 0, 0.86, np.where(sub >= OCC, 0.2, 1.0))
    img = np.where(nogo[y0:y1, x0:x1] & (sub >= 0) & (sub < OCC), 0.7, img)
    ax.imshow(img, origin="lower", extent=ext, cmap="gray", vmin=0, vmax=1)
    for r in ok[:12]:
        ax.plot(r["ruta"][:, 0], r["ruta"][:, 1], color="#0072B2", lw=0.8, alpha=0.8)
    m_ok = np.array([r["meta"] for r in lleg])
    m_no = np.array([r["meta"] for r in R if not (r["ok"])] or np.zeros((0, 2)))
    ax.scatter(m_ok[:, 0], m_ok[:, 1], s=5, color="#009E73", label="Path found (%d)" % len(m_ok), zorder=3)
    if len(m_no):
        ax.scatter(m_no[:, 0], m_no[:, 1], s=12, marker="x", color="#D55E00", label="No path (%d)" % len(m_no), zorder=4)
    ax.plot([], [], color="#0072B2", lw=0.8, label="Planned paths (12 shown)")
    ax.set_xlabel("x (m)", fontsize=7), ax.set_ylabel("y (m)", fontsize=7)
    ax.tick_params(labelsize=6), ax.legend(fontsize=5.5, loc="lower left", framealpha=0.95), ax.set_aspect("equal")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "plan_offline_%s%s.png" % (MAPA, "_sin_capa" if SIN_CAPA else "")), dpi=220, bbox_inches="tight", pad_inches=0.03)

if __name__ == "__main__":
    main()
