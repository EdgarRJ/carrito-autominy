#!/usr/bin/env python3
"""Mide los errores de una corrida y hace las figuras para el reporte.

  /usr/bin/python3 simulacion/evaluar.py ~/carrito_nav/resultados/sim_mapear [~/carrito_nav/mapas/sim_lab]

ATE = qué tan lejos está cada trayectoria de la real (RMSE, en metros).
  "sin alinear": tal cual, en las coordenadas del mapa (lo que importa para navegar).
  "alineado":    tras empalmar las dos trayectorias (lo que suele reportarse en los artículos).
RPE = cuánto se equivoca por cada metro recorrido.
"""
import csv
import os
import sys

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

NOMBRES = {"ekf": ("EKF (fused)", "#0072B2"), "orb": ("ORB-SLAM3", "#CC79A7"), "ruedas": ("Wheel odometry", "#D55E00")}


def wrap(a):
    return np.arctan2(np.sin(a), np.cos(a))


def leer(ruta):
    """t, x, y, yaw de un archivo TUM."""
    if not os.path.exists(ruta) or os.path.getsize(ruta) == 0:
        return None
    d = np.loadtxt(ruta, ndmin=2)
    x, y, z, w = d[:, 4], d[:, 5], d[:, 6], d[:, 7]
    yaw = np.arctan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
    t, u = np.unique(d[:, 0], return_index=True)
    return np.column_stack([t, d[u, 1], d[u, 2], yaw[u]])


def asociar(est, real):
    """Pose real interpolada en los tiempos de la estimada."""
    est = est[(est[:, 0] >= real[0, 0]) & (est[:, 0] <= real[-1, 0])]
    yr = np.unwrap(real[:, 3])
    r = np.column_stack([est[:, 0]] + [np.interp(est[:, 0], real[:, 0], c) for c in (real[:, 1], real[:, 2], yr)])
    return est, r


def alinear(p, q):
    """Giro y traslación 2D que mejor llevan p a q (sin escala)."""
    mp, mq = p.mean(0), q.mean(0)
    u, _, vt = np.linalg.svd((p - mp).T @ (q - mq))
    d = np.diag([1, np.sign(np.linalg.det(vt.T @ u.T))])
    R = vt.T @ d @ u.T
    return (p - mp) @ R.T + mq


def rpe(est, real, dist=1.0):
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(real[:, 1:3], axis=0).T))])
    j = np.searchsorted(s, s + dist)
    i = np.nonzero(j < len(s))[0]
    if i.size == 0:
        return np.nan, np.nan
    j = j[i]

    def rel(p):
        dx, dy, c, n = p[j, 1] - p[i, 1], p[j, 2] - p[i, 2], np.cos(p[i, 3]), np.sin(p[i, 3])
        return np.column_stack([c * dx + n * dy, -n * dx + c * dy, wrap(p[j, 3] - p[i, 3])])
    e = rel(est) - rel(real)
    return np.sqrt(np.mean(e[:, 0] ** 2 + e[:, 1] ** 2)), np.degrees(np.sqrt(np.mean(wrap(e[:, 2]) ** 2)))


def main():
    d = os.path.expanduser(sys.argv[1])
    mapa = os.path.expanduser(sys.argv[2]) if len(sys.argv) > 2 else None
    real = leer(os.path.join(d, "real.txt"))
    out = []
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.6), gridspec_kw={"width_ratios": [1.4, 1]})
    if mapa and os.path.exists(mapa + ".npz"):
        m = np.load(mapa + ".npz")
        o, res = m["origin"], float(m["res"])
        img = np.where(m["touched"], 1 / (1 + np.exp(m["logodds"])), 0.6)
        a1.imshow(img, cmap="gray", origin="lower", vmin=0, vmax=1,
                  extent=[o[0], o[0] + img.shape[1] * res, o[1], o[1] + img.shape[0] * res])
        out.append("Mapa: %.1f m² libres, %.1f m² ocupados" % (
            np.sum(m["touched"] & (m["logodds"] < -0.5)) * res ** 2, np.sum(m["touched"] & (m["logodds"] > 0.5)) * res ** 2))
    largo = np.sum(np.hypot(*np.diff(real[::10, 1:3], axis=0).T))
    out.append("Recorrido real: %.1f m en %.0f s" % (largo, real[-1, 0] - real[0, 0]))
    out.append("%-16s %12s %12s %10s %12s %14s" % ("", "ATE (m)", "ATE alin (m)", "max (m)", "giro (°)", "RPE por metro"))
    for k in ("ruedas", "orb", "ekf"):
        e = leer(os.path.join(d, k + ".txt"))
        if e is None or len(e) < 20:
            out.append("%-16s sin datos" % k)
            continue
        e, r = asociar(e, real)
        err = np.hypot(*(e[:, 1:3] - r[:, 1:3]).T)
        al = np.hypot(*(alinear(e[:, 1:3], r[:, 1:3]) - r[:, 1:3]).T)
        g = np.degrees(np.sqrt(np.mean(wrap(e[:, 3] - r[:, 3]) ** 2)))
        rp, rg = rpe(e, r)
        out.append("%-16s %12.3f %12.3f %10.3f %12.2f %8.3f m %4.2f°" % (
            k, np.sqrt(np.mean(err ** 2)), np.sqrt(np.mean(al ** 2)), err.max(), g, rp, rg))
        n, col = NOMBRES[k]
        a1.plot(e[:, 1], e[:, 2], color=col, lw=1, label=n)
        a2.plot(e[:, 0] - real[0, 0], err, color=col, lw=1, label=n)
    a1.plot(real[:, 1], real[:, 2], "k--", lw=0.8, label="Ground truth")
    a1.set_xlabel("x (m)"), a1.set_ylabel("y (m)"), a1.set_aspect("equal"), a1.legend(fontsize=7, loc="upper right")
    a2.set_xlabel("time (s)"), a2.set_ylabel("position error (m)"), a2.set_yscale("log"), a2.grid(alpha=.3), a2.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(d, "trayectorias.png"), dpi=160)

    st = os.path.join(d, "estado.csv")
    if os.path.exists(st):
        s = np.loadtxt(st, delimiter=",", ndmin=2)
        s = s[s[:, 1] >= 0]
        if len(s):
            out.append("ORB-SLAM3 ubicado el %.1f %% del tiempo; freno de emergencia activo %.1f s" % (
                100 * np.mean(s[:, 1] == 2), np.sum(s[:, 2]) * 0.1))
    mt = os.path.join(d, "metas_reales.csv")
    if os.path.exists(mt):
        f = list(csv.DictReader(open(mt)))
        dice = [x for x in f if x["resultado"] == "llegó"]
        ok = [x for x in dice if float(x["error_real_m"]) <= 0.30]
        out.append("\nMetas: llegó a %d de %d (a 30 cm o menos de verdad); el carro creyó llegar a %d" % (len(ok), len(f), len(dice)))
        for x in f:
            if x not in ok:
                out.append("  meta %s (%s, %s): %s, quedó a %s m" % (x["meta"], x["x"], x["y"], x["resultado"], x["error_real_m"]))
        if ok:
            def v(c):
                return np.array([float(x[c]) for x in ok])
            for c, u in (("error_real_m", "m"), ("error_real_grados", "°"), ("error_creido_m", "m"), ("duracion_s", "s"),
                         ("recorrido_m", "m")):
                out.append("  %-18s media %.3f  mediana %.3f  máx %.3f %s" % (c, v(c).mean(), np.median(v(c)), v(c).max(), u))
    txt = "\n".join(out)
    print(txt)
    open(os.path.join(d, "resumen.txt"), "w").write(txt + "\n")


if __name__ == "__main__":
    main()
