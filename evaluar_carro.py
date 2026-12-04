#!/usr/bin/env python3
"""Métricas y figuras del carro REAL para el reporte. Se corre en la laptop después de './carro.sh traer'.

  python3 evaluar_carro.py [--mapa lab] [--datos datos_carro/carrito_nav] [--salida reporte/figuras]
  python3 evaluar_carro.py --mapa lab3 --corridas 121929 123947 131506    solo esas corridas (las de ese mapa)

En el carro no hay posición verdadera: el error real es el medido con cinta (metas_medidas.csv).
Las trayectorias se comparan entre sí: cuánto se separan las ruedas solas y ORB-SLAM3 del filtro.
"""
import argparse
import csv
import glob
import os
import time

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def leer_tum(f):
    if not os.path.exists(f) or os.path.getsize(f) == 0:
        return None
    d = np.loadtxt(f, ndmin=2)
    yaw = np.arctan2(2 * (d[:, 7] * d[:, 6] + d[:, 4] * d[:, 5]), 1 - 2 * (d[:, 5] ** 2 + d[:, 6] ** 2))
    t, u = np.unique(d[:, 0], return_index=True)
    return np.column_stack([t, d[u, 1], d[u, 2], yaw[u]])


def leer_csv(f):
    return list(csv.DictReader(open(f))) if os.path.exists(f) else []


def largo(p):
    return float(np.sum(np.hypot(*np.diff(p[::5, 1:3], axis=0).T)))


def empezar_igual(p, ref):
    """Mueve la trayectoria p para que empiece en la misma pose que ref."""
    i = int(np.argmin(np.abs(p[:, 0] - ref[0, 0])))
    a = ref[0, 3] - p[i, 3]
    c, s = np.cos(a), np.sin(a)
    x, y = p[i:, 1] - p[i, 1], p[i:, 2] - p[i, 2]
    return np.column_stack([p[i:, 0], ref[0, 1] + c * x - s * y, ref[0, 2] + s * x + c * y, p[i:, 3] + a])


def cortar_saltos(p, salto=0.5):
    """Copia de p con NaN entre muestras a más de 'salto' m (relocalización, carro cargado): sin rayas falsas."""
    i = np.where(np.hypot(*np.diff(p[:, 1:3], axis=0).T) > salto)[0] + 1
    return np.insert(p.astype(float), i, np.nan, axis=0)


def separacion(p, ref):
    m = (p[:, 0] >= ref[0, 0]) & (p[:, 0] <= ref[-1, 0])
    if m.sum() < 5:
        return None
    return np.hypot(p[m, 1] - np.interp(p[m, 0], ref[:, 0], ref[:, 1]), p[m, 2] - np.interp(p[m, 0], ref[:, 0], ref[:, 2]))


def resumen(nombre, v, u):
    return "  %-28s media %.3f  mediana %.3f  desv %.3f  máx %.3f %s" % (nombre, v.mean(), np.median(v), v.std(), v.max(), u)


def main():
    aqui = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datos", default=os.path.join(aqui, "datos_carro", "carrito_nav"))
    ap.add_argument("--mapa", default="lab3")   # el mapa bueno del 4-dic
    ap.add_argument("--salida", default=os.path.join(aqui, "reporte", "figuras"))
    ap.add_argument("--corridas", nargs="*", default=None,
                    help="solo las corridas cuyo nombre contenga alguno de estos textos (p. ej. 123947). Cada mapa tiene su propio origen: no mezclar corridas de mapas distintos")
    a = ap.parse_args()
    res = os.path.join(a.datos, "resultados")
    os.makedirs(a.salida, exist_ok=True)
    out = []
    corridas = []
    for d in sorted(glob.glob(os.path.join(res, "corrida_*"))):
        if a.corridas and not any(c in os.path.basename(d) for c in a.corridas):
            continue
        e = leer_tum(os.path.join(d, "ekf.txt"))
        if e is not None and len(e) > 50 and largo(e) > 1.0:
            corridas.append((d, e))
    if not corridas:
        raise SystemExit("No hay corridas con movimiento en %s. ¿Corriste ./carro.sh traer?" % res)

    out.append("TRAYECTORIAS (cuánto se separan del filtro, en metros)")
    for d, e in corridas:
        fila = "  %s: %.1f m en %.0f s" % (os.path.basename(d), largo(e), e[-1, 0] - e[0, 0])
        for k, n in (("ruedas", "ruedas"), ("orb", "ORB-SLAM3")):
            p = leer_tum(os.path.join(d, k + ".txt"))
            if p is None or len(p) < 20:
                continue
            s = separacion(empezar_igual(p, e) if k == "ruedas" else p, e)
            if s is not None:
                fila += " | %s: media %.3f máx %.3f" % (n, s.mean(), s.max())
        out.append(fila)
        est = leer_csv(os.path.join(d, "estado.csv"))
        o = np.array([int(r["orb"]) for r in est if int(r["orb"]) >= 0])
        li = np.array([float(r["lidar"]) for r in est if r["lidar"] not in ("", "nan") and float(r["lidar"]) >= 0])
        if len(o):
            out.append("     ORB-SLAM3 ubicado %.1f %% del tiempo%s" % (
                100 * np.mean(o == 2), "; LiDAR contra mapa %.2f (mín %.2f)" % (li.mean(), li.min()) if len(li) else ""))

    # ---- figura 1: mapa y trayectoria más larga
    d, e = max(corridas, key=lambda c: largo(c[1]))
    fig, ax = plt.subplots(figsize=(6.5, 5))
    npz = os.path.join(a.datos, "mapas", a.mapa + ".npz")
    if os.path.exists(npz):
        m = np.load(npz)
        o, r = m["origin"], float(m["res"])
        img = np.where(m["touched"], 1 / (1 + np.exp(m["logodds"])), 0.6)
        ax.imshow(img, cmap="gray", origin="lower", vmin=0, vmax=1, extent=[o[0], o[0] + img.shape[1] * r, o[1], o[1] + img.shape[0] * r])
        out.insert(0, "MAPA %s: %.1f m² libres, %.1f m² ocupados" % (
            a.mapa, np.sum(m["touched"] & (m["logodds"] < -0.5)) * r ** 2, np.sum(m["touched"] & (m["logodds"] > 0.5)) * r ** 2))
    for k, n, col in (("ruedas", "Wheel odometry", "#D55E00"), ("orb", "ORB-SLAM3", "#CC79A7")):
        p = leer_tum(os.path.join(d, k + ".txt"))
        if p is not None and len(p) > 20:
            p = empezar_igual(p, e) if k == "ruedas" else p
            p = cortar_saltos(p)
            ax.plot(p[:, 1], p[:, 2], color=col, lw=1, label=n)
    ef = cortar_saltos(e)
    ax.plot(ef[:, 1], ef[:, 2], color="#0072B2", lw=1.4, label="EKF (fused)")
    med = leer_csv(os.path.join(res, "metas_medidas.csv"))
    # metas mandadas desde RViz (metas.csv, del seguidor), solo las del rango de tiempo de las corridas elegidas
    t_ini, t_fin = min(c[1][0, 0] for c in corridas), max(c[1][-1, 0] for c in corridas)
    seg = [x for x in leer_csv(os.path.join(res, "metas.csv"))
           if t_ini <= time.mktime(time.strptime(x["fecha"], "%Y-%m-%d %H:%M:%S")) <= t_fin + 5]
    if med:
        ax.plot([float(x["x"]) for x in med], [float(x["y"]) for x in med], "k*", ms=8, label="Goals")
    elif seg:
        ax.plot([float(x["meta_x"]) for x in seg], [float(x["meta_y"]) for x in seg], "k*", ms=9, label="Goals")
        ax.plot([float(x["final_x"]) for x in seg], [float(x["final_y"]) for x in seg], "o", mfc="none", mec="k",
                ms=7, label="Final pose (EKF)")
    ax.set_xlabel("x (m)"), ax.set_ylabel("y (m)"), ax.set_aspect("equal"), ax.legend(fontsize=7)
    fig.tight_layout(), fig.savefig(os.path.join(a.salida, "real_map.png"), dpi=170)

    # ---- figura 2: error por meta
    if med:
        ok = [x for x in med if x["resultado"] == "llego"]
        out.append("\nMETAS MEDIDAS: llegó a %d de %d" % (len(ok), len(med)))
        dur = np.array([float(x["duracion_s"]) for x in ok])
        cre = np.array([float(x["error_creido_m"]) for x in ok])
        if len(ok):
            out += [resumen("tiempo por meta", dur, "s"), resumen("error que cree el carro", cre, "m")]
        real = [(i, float(x["error_medido_m"])) for i, x in enumerate(med) if x["error_medido_m"]]
        if real:
            v = np.array([r[1] for r in real])
            out.append(resumen("error medido con cinta (n=%d)" % len(v), v, "m"))
            fig, ax = plt.subplots(figsize=(6.5, 2.8))
            ax.bar([i + 0.8 for i, _ in real], 100 * v, 0.4, color="#0072B2", label="Tape measure")
            ax.bar([i + 1.2 for i in range(len(med))], [100 * float(x["error_creido_m"]) for x in med], 0.4, color="#E69F00", label="EKF estimate")
            ax.set_xlabel("goal"), ax.set_ylabel("final position error (cm)"), ax.legend(fontsize=7), ax.grid(axis="y", alpha=.3)
            fig.tight_layout(), fig.savefig(os.path.join(a.salida, "real_goals.png"), dpi=170)
        else:
            out.append("  (ninguna meta tiene error medido con cinta)")
    pl = [x for x in leer_csv(os.path.join(res, "planes.csv")) if x["ok"] in ("1", "True")
          and t_ini <= time.mktime(time.strptime(x["fecha"], "%Y-%m-%d %H:%M:%S")) <= t_fin + 5]
    if pl:
        out.append("\nPLANES: %d (%d re-planes)" % (len(pl), sum(x["replan"] == "1" for x in pl)))
        for c, n, u in (("tiempo_total_s", "tiempo de cálculo", "s"), ("largo_final_m", "largo", "m"), ("curvatura_max", "curvatura máxima", "1/m")):
            out.append(resumen(n, np.array([float(x[c]) for x in pl]), u))
    mt = seg
    if mt:
        out.append("\nSEGUIDOR: %d metas, %d ok, %d paros, %d retrocesos, %d re-planes" % (
            len(mt), sum(x["resultado"] == "ok" for x in mt), *(sum(int(x[c]) for x in mt) for c in ("paros", "retrocesos", "replans"))))
        ok = [x for x in mt if x["resultado"] == "ok"]
        if ok:
            for c, n, u in (("error_pos_m", "error que cree el carro", "m"), ("duracion_s", "tiempo por meta", "s"),
                            ("largo_plan_m", "largo del plan", "m"), ("recorrido_m", "recorrido real", "m")):
                out.append(resumen(n, np.array([float(x[c]) for x in ok]), u))
    txt = "\n".join(out)
    print(txt)
    open(os.path.join(a.salida, "real_resumen.txt"), "w").write(txt + "\n")
    print("\nFiguras en", a.salida)


if __name__ == "__main__":
    main()
