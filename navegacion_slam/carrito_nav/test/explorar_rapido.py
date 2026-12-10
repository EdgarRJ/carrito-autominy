#!/usr/bin/env python3
"""Exploración por fronteras sin ROS (segundos): el carro sigue el camino por la rejilla hasta cada meta, integrando el
LiDAR simulado cada 0.25 m. Sirve para ajustar explorar.py; la prueba completa con ROS es prueba_explorar.py.

  python3 test/explorar_rapido.py [--mundo casa] [--figura salida.png]
"""
import argparse
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from carrito_nav.explorar import candidatas, clases, N8  # noqa: E402
from carrito_nav.grid import GridMap, inflate  # noqa: E402
from carrito_nav.mundos import MUNDOS  # noqa: E402


def lidar(world, res, x, y, th, n=360, alcance=8.0):
    a = np.linspace(-math.pi, math.pi, n, endpoint=False)
    lx, ly = x + math.cos(th) * 0.14, y + math.sin(th) * 0.14
    wa = th + math.pi + a
    t = np.arange(0.15, alcance, res * 0.5)
    xs, ys = lx + np.cos(wa)[:, None] * t, ly + np.sin(wa)[:, None] * t
    ix, iy = (xs / res).astype(int), (ys / res).astype(int)
    occ = (ix < 0) | (iy < 0) | (ix >= world.shape[1]) | (iy >= world.shape[0])
    ok = ~occ
    occ[ok] = world[iy[ok], ix[ok]]
    return np.where(occ.any(1), t[occ.argmax(1)], np.inf), a


def camino(dist, meta_c):
    """De la meta al carro bajando por el campo de distancias."""
    y, x = meta_c
    out = [(y, x)]
    ny, nx = dist.shape
    while dist[y, x] > 0:
        mejor = min(((dist[y + dy, x + dx], y + dy, x + dx) for dy, dx in N8
                     if 0 <= y + dy < ny and 0 <= x + dx < nx), key=lambda q: q[0])
        if not mejor[0] < dist[y, x]:
            break
        y, x = mejor[1], mejor[2]
        out.append((y, x))
    return out[::-1]


def explorar(mundo="casa", ini=(1.0, 1.0, 0.0), max_metas=80, **kw):
    world, res = MUNDOS[mundo]()
    g = GridMap(0.05, 40.0)
    x, y, th = ini
    tray = [(x, y)]

    def mirar(x, y, th):
        for _ in range(3):              # el mapper integra varios escaneos en cada lugar
            r, a = lidar(world, res, x, y, th)
            g.integrate_scan((x - ini[0], y - ini[1], th), (0.14, 0.0, math.pi), r, a[0], a[1] - a[0], 0.15, 8.0, 6.0)
    mirar(x, y, th)
    metas, recorrido, t0, tiempos = 0, 0.0, time.monotonic(), []
    while metas < max_metas:
        # como el mapper: solo la parte conocida más 1 m
        y0, y1, x0, x1 = g.bounds(margin=20)
        occ = g.occupancy(y0, y1, x0, x1)
        org = (g.origin[0] + x0 * g.res + ini[0], g.origin[1] + y0 * g.res + ini[1])   # en coordenadas del mundo
        tc = time.monotonic()
        c, info = candidatas(occ, org, g.res, (x, y, th), **kw)
        tiempos.append(time.monotonic() - tc)
        if not c:
            break
        metas += 1
        meta = c[0].meta
        mc = (int((meta[1] - org[1]) / g.res), int((meta[0] - org[0]) / g.res))
        pasos = camino(info["dist"] / g.res, mc)
        acum = 0.0
        for (y0, x0), (y1, x1) in zip(pasos[:-1], pasos[1:]):
            px, py = org[0] + (x1 + 0.5) * g.res, org[1] + (y1 + 0.5) * g.res
            th = math.atan2(py - y, px - x)
            d = math.hypot(px - x, py - y)
            recorrido += d
            acum += d
            x, y = px, py
            tray.append((x, y))
            if acum >= 0.25:
                mirar(x, y, th)
                acum = 0.0
        mirar(x, y, th)
    occ = g.occupancy()
    libre, ocupado, _ = clases(occ)
    org = (g.origin[0] + ini[0], g.origin[1] + ini[1])
    real = ~inflate(world, 3)
    vy, vx = np.nonzero(libre)
    wx = ((org[0] + (vx + 0.5) * g.res) / res).astype(int)
    wy = ((org[1] + (vy + 0.5) * g.res) / res).astype(int)
    ok = (wx >= 0) & (wy >= 0) & (wx < world.shape[1]) & (wy < world.shape[0])
    m = np.zeros_like(world)
    m[wy[ok], wx[ok]] = True
    cobertura = (m & real).sum() / real.sum()
    return {"metas": metas, "recorrido_m": recorrido, "cobertura": cobertura, "s": time.monotonic() - t0,
            "t_candidatas": (float(np.mean(tiempos)), float(np.max(tiempos))) if tiempos else (0.0, 0.0),
            "tray": np.array(tray), "occ": occ, "org": org, "res": g.res, "world": world, "wres": res}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mundo", default="casa")
    ap.add_argument("--figura", default="")
    A = ap.parse_args()
    r = explorar(A.mundo)
    print("mundo %s: %d metas, %.1f m, cobertura %.1f %%, %.1f s de cómputo; elegir meta: media %.2f s, máx %.2f s" % (
        A.mundo, r["metas"], r["recorrido_m"], 100 * r["cobertura"], r["s"], *r["t_candidatas"]))
    if A.figura:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        occ, org, res = r["occ"], r["org"], r["res"]
        fig, ax = plt.subplots(figsize=(7, 5))
        ext = [org[0], org[0] + occ.shape[1] * res, org[1], org[1] + occ.shape[0] * res]
        ax.imshow(np.where(occ < 0, 0.75, 1 - occ / 100.0), origin="lower", extent=ext, cmap="gray", vmin=0, vmax=1)
        w = r["world"]
        ax.contour((np.arange(w.shape[1]) + 0.5) * r["wres"], (np.arange(w.shape[0]) + 0.5) * r["wres"], w.astype(float),
                   levels=[0.5], colors="tab:red", linewidths=0.6)
        ax.plot(r["tray"][:, 0], r["tray"][:, 1], color="tab:blue", lw=1)
        ax.set_aspect("equal")
        ax.set_title("%s: %d metas, %.0f m, cobertura %.0f %%" % (A.mundo, r["metas"], r["recorrido_m"], 100 * r["cobertura"]))
        fig.tight_layout()
        fig.savefig(A.figura, dpi=100)
