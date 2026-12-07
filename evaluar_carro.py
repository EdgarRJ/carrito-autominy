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
import math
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


def cortar_saltos(p, salto=0.5, hueco=1.0):
    """Copia de p con NaN entre muestras a más de 'salto' m (relocalización, carro cargado) o separadas más de
    'hueco' s (ORB-SLAM3 perdido): sin rayas falsas por donde el carro nunca pasó."""
    i = np.where((np.hypot(*np.diff(p[:, 1:3], axis=0).T) > salto) | (np.diff(p[:, 0]) > hueco))[0] + 1
    return np.insert(p.astype(float), i, np.nan, axis=0)


def separacion(p, ref):
    m = (p[:, 0] >= ref[0, 0]) & (p[:, 0] <= ref[-1, 0])
    if m.sum() < 5:
        return None
    return np.hypot(p[m, 1] - np.interp(p[m, 0], ref[:, 0], ref[:, 1]), p[m, 2] - np.interp(p[m, 0], ref[:, 0], ref[:, 2]))


ACTIVO = ("siguiendo", "dando", "retroced", "DETENIDO", "maniobra", "obst")   # estados del seguidor con meta activa


def navegando(est):
    """Del estado.csv: tiempos, estado de ORB-SLAM3, puntaje del LiDAR y si el seguidor tenía una meta activa."""
    t = np.array([float(r["t"]) for r in est])
    orb = np.array([int(float(r["orb"])) for r in est])
    li = np.array([float(r["lidar"]) if r["lidar"] not in ("", "nan") and float(r["lidar"]) >= 0 else np.nan for r in est])
    act = np.array([r.get("seguidor", "").startswith(ACTIVO) for r in est])
    return t, orb, li, act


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
        if est:
            t, orb, lis, act = navegando(est)
            p = leer_tum(os.path.join(d, "orb.txt"))
            if act.any() and p is not None:
                # separación ORB-SLAM3 - filtro solo mientras había meta activa
                dt = np.median(np.diff(t))
                vivo = np.array([act[min(np.searchsorted(t, x), len(t) - 1)] for x in p[:, 0]])
                s = separacion(p[vivo], e) if vivo.sum() >= 5 else None
                out.append("     NAVEGANDO %.0f s: ORB-SLAM3 ubicado %.1f %%; LiDAR contra mapa media %.2f (mín %.2f)%s" % (
                    act.sum() * dt, 100 * np.mean(orb[act] == 2), np.nanmean(lis[act]), np.nanmin(lis[act]),
                    "; ORB-SLAM3 a %.2f m del filtro en mediana, p95 %.2f, máx %.2f" % (
                        np.median(s), np.percentile(s, 95), s.max()) if s is not None else ""))

    # ---- figura 1: mapa y trayectorias (una columna del reporte)
    d, e = max(corridas, key=lambda c: largo(c[1]))
    fig, ax = plt.subplots(figsize=(3.5, 3.9))
    npz = os.path.join(a.datos, "mapas", a.mapa + ".npz")
    lim = None
    if os.path.exists(npz):
        m = np.load(npz)
        o, r = m["origin"], float(m["res"])
        img = np.where(m["touched"], 1 / (1 + np.exp(m["logodds"])), 0.6)
        ax.imshow(img, cmap="gray", origin="lower", vmin=0, vmax=1, extent=[o[0], o[0] + img.shape[1] * r, o[1], o[1] + img.shape[0] * r])
        libre, ocup = m["touched"] & (m["logodds"] < -0.5), m["touched"] & (m["logodds"] > 0.5)
        out.insert(0, "MAPA %s: %.1f m² libres, %.1f m² ocupados" % (a.mapa, libre.sum() * r ** 2, ocup.sum() * r ** 2))
        # encuadre: donde está el mapa (sin los rayos sueltos que se cuelan por puertas y vidrios)
        ys, xs = np.nonzero(libre | ocup)
        px, py = o[0] + (xs + 0.5) * r, o[1] + (ys + 0.5) * r
        lim = (np.percentile(px, 0.5) - 0.6, np.percentile(px, 99.5) + 0.6, np.percentile(py, 0.5) - 0.6, np.percentile(py, 99.5) + 0.6)
        out.insert(1, "  marco del mapa: %.1f x %.1f m" % (lim[1] - lim[0] - 1.2, lim[3] - lim[2] - 1.2))
    p = leer_tum(os.path.join(d, "ruedas.txt"))
    if p is not None and len(p) > 20:
        p = cortar_saltos(empezar_igual(p, e))
        ax.plot(p[:, 1], p[:, 2], color="#D55E00", lw=0.8, alpha=0.8, label="Wheel odometry")
    primero = True
    for dd, ee in corridas:
        p = leer_tum(os.path.join(dd, "orb.txt"))
        if p is not None and len(p) > 20:
            p = cortar_saltos(p)
            ax.plot(p[:, 1], p[:, 2], color="#CC79A7", lw=0.8, label="ORB-SLAM3" if primero else None)
        ef = cortar_saltos(ee)
        ax.plot(ef[:, 1], ef[:, 2], color="#0072B2", lw=1.2, label="EKF (fused)" if primero else None)
        primero = False
    ax.plot(0, 0, "^", color="#009E73", ms=7, label="Start (map origin)")
    med = leer_csv(os.path.join(res, "metas_medidas.csv"))
    # metas mandadas desde RViz (metas.csv, del seguidor), solo las del rango de tiempo de las corridas elegidas
    t_ini, t_fin = min(c[1][0, 0] for c in corridas), max(c[1][-1, 0] for c in corridas)
    seg = [x for x in leer_csv(os.path.join(res, "metas.csv"))
           if t_ini <= time.mktime(time.strptime(x["fecha"], "%Y-%m-%d %H:%M:%S")) <= t_fin + 5]
    # prueba automática (./carro.sh automatico): metas elegidas por el carro y dónde quedó según el LiDAR
    auto = [x for x in leer_csv(os.path.join(res, "metas_auto.csv"))
            if t_ini <= time.mktime(time.strptime(x["fecha"], "%Y-%m-%d %H:%M:%S")) <= t_fin + 5]
    if med:
        ax.plot([float(x["x"]) for x in med], [float(x["y"]) for x in med], "k*", ms=8, label="Goals")
    elif auto:
        g = [x for x in auto if x["punto"] != "casa"]
        ax.plot([float(x["x"]) for x in g], [float(x["y"]) for x in g], "k*", ms=8, label="Goals")
        f = [x for x in g if x["lidar_x"]]
        ax.plot([float(x["lidar_x"]) for x in f], [float(x["lidar_y"]) for x in f], "o", mfc="none", mec="k",
                ms=6, label="Final pose (LiDAR vs map)")
    elif seg:
        ax.plot([float(x["meta_x"]) for x in seg], [float(x["meta_y"]) for x in seg], "k*", ms=8, label="Goals")
        ax.plot([float(x["final_x"]) for x in seg], [float(x["final_y"]) for x in seg], "o", mfc="none", mec="k",
                ms=6, label="Final pose (EKF)")
    if lim:
        ax.set_xlim(lim[0], lim[1]), ax.set_ylim(lim[2], lim[3])
    ax.set_xlabel("x (m)", fontsize=8), ax.set_ylabel("y (m)", fontsize=8), ax.tick_params(labelsize=7)
    ax.set_aspect("equal"), ax.legend(fontsize=6, loc="lower left", framealpha=0.9)
    fig.tight_layout(), fig.savefig(os.path.join(a.salida, "real_map.png"), dpi=220)

    # ---- figura 1b: ¿ORB-SLAM3 y el filtro estaban de acuerdo mientras navegaba? (la corrida con más navegación)
    mejor = None
    for dd, ee in corridas:
        est = leer_csv(os.path.join(dd, "estado.csv"))
        if est:
            t, orb, lis, act = navegando(est)
            if act.any() and (mejor is None or act.sum() > mejor[0]):
                mejor = (act.sum(), dd, ee, t, orb, lis, act)
    if mejor:
        _, dd, ee, t, orb, lis, act = mejor
        p = leer_tum(os.path.join(dd, "orb.txt"))
        a0, a1 = t[act][0] - 10, t[act][-1] + 10
        fig, (x1, x2) = plt.subplots(2, 1, figsize=(3.5, 2.9), sharex=True)
        if p is not None:
            w = (p[:, 0] >= max(a0, ee[0, 0])) & (p[:, 0] <= min(a1, ee[-1, 0]))
            s = np.hypot(p[w, 1] - np.interp(p[w, 0], ee[:, 0], ee[:, 1]), p[w, 2] - np.interp(p[w, 0], ee[:, 0], ee[:, 2]))
            q = cortar_saltos(np.column_stack([p[w, 0] - a0, s, np.zeros(w.sum())]), salto=1e9)
            x1.plot(q[:, 0], q[:, 1], color="#CC79A7", lw=0.9)
        w = (t >= a0) & (t <= a1)
        x2.plot(t[w] - a0, lis[w], color="#0072B2", lw=0.9)
        for ax_ in (x1, x2):
            ax_.fill_between(t[w] - a0, 0, 1, where=act[w], transform=ax_.get_xaxis_transform(), color="0.85", lw=0)
            ax_.tick_params(labelsize=7), ax_.grid(alpha=.3)
        x1.set_ylabel("ORB-SLAM3 to\nEKF (m)", fontsize=7), x2.set_ylabel("LiDAR score", fontsize=7)
        x2.set_ylim(0, 1), x2.set_xlabel("time (s); shaded: driving to a goal", fontsize=7)
        fig.tight_layout(), fig.savefig(os.path.join(a.salida, "real_consistency.png"), dpi=220)
        out.append("  (figura real_consistency.png: %s)" % os.path.basename(dd))

    # ---- figura 2: error por meta
    if med:
        ok = [x for x in med if x["resultado"] == "llego"]
        out.append("\nMETAS MEDIDAS: llegó a %d de %d" % (len(ok), len(med)))
        dur = np.array([float(x["duracion_s"]) for x in ok])
        cre = np.array([float(x["error_creido_m"]) for x in ok])
        if len(ok):
            out += [resumen("tiempo por meta", dur, "s"), resumen("error que cree el carro", cre, "m")]
            orbv = np.array([float(x["error_orb_m"]) for x in ok if x.get("error_orb_m")])
            if len(orbv):
                out.append(resumen("error según ORB-SLAM3 (n=%d)" % len(orbv), orbv, "m"))
        real = [(i, float(x["error_medido_m"])) for i, x in enumerate(med) if x["error_medido_m"]]
        if real:
            v = np.array([r[1] for r in real])
            out.append(resumen("error medido con cinta (n=%d)" % len(v), v, "m"))
            # cinta contra lo que creían el filtro y ORB-SLAM3: el que más se parece a la cinta es el que acertaba
            cre_all = np.array([float(x["error_creido_m"]) if x["error_creido_m"] not in ("", "nan") else np.nan for x in med])
            idx = [i for i, _ in real]
            out.append("  |cinta - filtro| por meta: media %.3f m" % np.nanmean(np.abs(v - cre_all[idx])))
            orb_all = [float(x["error_orb_m"]) if x.get("error_orb_m") else np.nan for x in med]
            if np.any(np.isfinite(orb_all)):
                oa = np.array(orb_all)[idx]
                out.append("  |cinta - ORB-SLAM3| por meta: media %.3f m (n=%d)" % (np.nanmean(np.abs(v - oa)), np.isfinite(oa).sum()))
            fig, ax = plt.subplots(figsize=(3.5, 2.2))
            n3 = np.any(np.isfinite(orb_all))
            wd = 0.27 if n3 else 0.38
            ax.bar([i + 1 - wd for i, _ in real], 100 * v, wd, color="#000000", label="Tape measure")
            ax.bar([i + 1 for i in range(len(med))], 100 * cre_all, wd, color="#0072B2", label="EKF estimate")
            if n3:
                ax.bar([i + 1 + wd for i in range(len(med))], [100 * x for x in orb_all], wd, color="#CC79A7", label="ORB-SLAM3 estimate")
            ax.set_xlabel("goal", fontsize=7), ax.set_ylabel("final position error (cm)", fontsize=7)
            ax.tick_params(labelsize=7), ax.legend(fontsize=6), ax.grid(axis="y", alpha=.3)
            fig.tight_layout(), fig.savefig(os.path.join(a.salida, "real_goals.png"), dpi=170)
        else:
            out.append("  (ninguna meta tiene error medido con cinta)")
    # ---- figura 3: prueba automática. Referencia: LiDAR contra el mapa guardado (medida, pero no es la cinta)
    g = [x for x in auto if x["punto"] != "casa"]
    if g:
        ok = [x for x in g if x["resultado"] == "llego"]
        out.append("\nPRUEBA AUTOMÁTICA: llegó a %d de %d (%s)" % (len(ok), len(g), ", ".join(
            "%s %d" % (r, sum(x["resultado"] == r for x in g)) for r in sorted({x["resultado"] for x in g}) if r != "llego") or "sin fallas"))
        col = lambda c, filas: np.array([float(x[c]) for x in filas if x[c] not in ("", "nan")])
        if ok:
            out += [resumen("error según el LiDAR contra el mapa (n=%d)" % len(col("error_lidar_m", ok)), col("error_lidar_m", ok), "m"),
                    resumen("error que cree el filtro", col("error_creido_m", ok), "m"),
                    resumen("|LiDAR - filtro| al llegar", col("lidar_vs_filtro_m", ok), "m"),
                    resumen("tiempo por meta", col("duracion_s", ok), "s")]
            if len(col("error_orb_m", ok)):
                out.append(resumen("error según ORB-SLAM3 solo (n=%d)" % len(col("error_orb_m", ok)), col("error_orb_m", ok), "m"))
            por = {}
            for x in ok:
                if x["lidar_x"]:
                    por.setdefault(x["punto"], []).append((float(x["lidar_x"]), float(x["lidar_y"])))
            rep_ = np.array([math.hypot(v[0][0] - v[1][0], v[0][1] - v[1][1]) for v in por.values() if len(v) >= 2])
            if rep_.size:
                out.append(resumen("repetibilidad: mismo punto, vuelta 1 contra 2 (n=%d)" % rep_.size, rep_, "m"))
            fig, ax = plt.subplots(figsize=(3.5, 2.2))
            nombres = ["%s/%s" % (x["vuelta"], x["punto"].replace("auto", "")) for x in ok]
            v = lambda c: [100 * float(x[c]) if x[c] not in ("", "nan") else np.nan for x in ok]
            i = np.arange(len(ok))
            ax.bar(i - 0.27, v("error_lidar_m"), 0.27, color="#000000", label="LiDAR vs saved map")
            ax.bar(i, v("error_creido_m"), 0.27, color="#0072B2", label="EKF estimate")
            ax.bar(i + 0.27, v("error_orb_m"), 0.27, color="#CC79A7", label="ORB-SLAM3 estimate")
            ax.set_xticks(i), ax.set_xticklabels(nombres, rotation=90, fontsize=5)
            ax.set_xlabel("lap/goal", fontsize=7), ax.set_ylabel("final position error (cm)", fontsize=7)
            ax.tick_params(axis="y", labelsize=7), ax.legend(fontsize=6), ax.grid(axis="y", alpha=.3)
            fig.tight_layout(), fig.savefig(os.path.join(a.salida, "real_auto.png"), dpi=170)
        casa = [x for x in auto if x["punto"] == "casa" and x["error_lidar_m"]]
        if casa:
            out.append("  regreso a la marca de inicio: " + ", ".join("%.1f cm" % (100 * float(x["error_lidar_m"])) for x in casa)
                       + " según el LiDAR (si se midió con cinta, comparar aquí)")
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
