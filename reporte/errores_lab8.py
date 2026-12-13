"""Teoría de errores de los recorridos de medición del 8-dic (mapa lab8, marcas m7-m17).

  python3 reporte/errores_lab8.py      (lee reporte/datos/carro_8dic.tar.gz; no necesita ROS)

Error de cada estimador = distancia entre su pose al llegar y SU PROPIA pose cuando se hizo la marca (8-dic 13:38-13:41):
  filtro    medicion_lab8.csv (filtro_x/y) contra la meta (= pose del filtro al marcar)
  LiDAR     lidar_x/y al llegar contra lidar_x/y al marcar (marcas_lab8.csv); scan matching contra el mapa guardado
  ORB-SLAM3 mediana de orb.txt en los 4 s después de llegar contra la de los 4 s después de marcar (carro quieto)
Salidas en reporte/figuras: real_lab8.png, real_errors.png, real_lab8_resumen.txt
"""
import calendar
import csv
import glob
import json
import math
import os
import sys
import tarfile
import tempfile
import time

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(RAIZ, "navegacion_slam", "carrito_nav"))
from carrito_nav.grid import GridMap  # noqa: E402

FIG = os.path.join(AQUI, "figuras")
P = lambda m: "P%d" % (int(m[1:]) - 6)          # nombre en el reporte: m7 -> P1 ... m17 -> P11
T = tempfile.mkdtemp(prefix="errores_lab8_")
with tarfile.open(os.path.join(AQUI, "datos", "carro_8dic.tar.gz")) as tf:
    tf.extractall(T, filter="data")
B = os.path.join(T, "carrito_nav")
RES = os.path.join(B, "resultados")
# Las fechas de los CSV son hora del centro de México (UTC-6, sin horario de verano) y coinciden con el epoch de las corridas
ep = lambda s: calendar.timegm(time.strptime(s, "%Y-%m-%d %H:%M:%S")) + 6 * 3600

corr = []
for d in sorted(glob.glob(os.path.join(RES, "corrida_*"))):
    if os.path.exists(os.path.join(d, "orb.txt")):
        corr.append((np.loadtxt(os.path.join(d, "orb.txt")), np.loadtxt(os.path.join(d, "ekf.txt"))))


def quieto(t, cual, w=4.0):
    """Mediana de la pose (x, y) entre t y t+w s (el carro está detenido) y su desviación."""
    for o, e in corr:
        a = o if cual == "orb" else e
        m = (a[:, 0] >= t) & (a[:, 0] <= t + w)
        if m.sum() >= 3:
            return np.median(a[m, 1:3], axis=0), a[m, 1:3].std(axis=0)
    return None, None


med = list(csv.DictReader(open(os.path.join(RES, "medicion_lab8.csv"))))
mar = {}
for r in csv.DictReader(open(os.path.join(RES, "marcas_lab8.csv"))):
    if r["marca"] and r["resultado"] == "llego":
        mar[r["marca"]] = r                       # la última vez que se hizo cada marca

# vueltas: un hueco de más de 3 min entre llegadas empieza otra
vuelta, prev = 0, None
filas = []
for r in med:
    t = ep(r["fecha"])
    if prev is None or t - prev > 180:
        vuelta += 1
    prev = t
    m = mar[r["punto"]]
    f = dict(vuelta=vuelta, punto=r["punto"], ok=r["resultado"] == "llego", dur=float(r["duracion_s"]),
             yaw=math.radians(float(r["filtro_yaw_deg"])))
    f["eF"] = np.array([float(r["filtro_x"]) - float(r["meta_x"]), float(r["filtro_y"]) - float(r["meta_y"])])
    f["eL"] = np.array([float(r["lidar_x"]) - float(m["lidar_x"]), float(r["lidar_y"]) - float(m["lidar_y"])])
    f["L"] = np.array([float(r["lidar_x"]), float(r["lidar_y"])])
    po, so = quieto(t, "orb")
    pm, _ = quieto(ep(m["fecha"]), "orb")
    f["eO"] = po - pm if po is not None and pm is not None else None
    f["sO"] = so
    filas.append(f)

ok = [f for f in filas if f["ok"]]
out = []
p = out.append
p("RECORRIDOS DE MEDICIÓN, 8-dic, mapa lab8 (marcas m7-m17)")
p("  intentos registrados %d, llegadas %d, abandonadas %d (%s)" % (
    len(filas), len(ok), len(filas) - len(ok), ", ".join("%s v%d" % (f["punto"], f["vuelta"]) for f in filas if not f["ok"])))
for v in sorted({f["vuelta"] for f in filas}):
    fv = [f for f in filas if f["vuelta"] == v]
    p("  vuelta %d: %d de %d (%s a %s)" % (v, sum(f["ok"] for f in fv), len(fv), fv[0]["punto"], fv[-1]["punto"]))
cnt = {}
for f in ok:
    cnt[f["punto"]] = cnt.get(f["punto"], 0) + 1
p("  llegadas por marca: " + ", ".join("%s %d" % (k, cnt[k]) for k in sorted(cnt, key=lambda s: int(s[1:]))))
d = np.array([f["dur"] for f in ok])
p("  tiempo por meta (s): media %.1f, mediana %.1f, máx %.1f" % (d.mean(), np.median(d), d.max()))


def t975(n):
    """Cuantil 0.975 de la t de Student con n grados de libertad (tabla; sin scipy)."""
    tab = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
           11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
           25: 2.060, 30: 2.042, 40: 2.021, 60: 2.000, 120: 1.980}
    if n in tab:
        return tab[n]
    ks = sorted(tab)
    for a, b in zip(ks, ks[1:]):
        if a < n < b:
            return tab[a] + (tab[b] - tab[a]) * (n - a) / (b - a)
    return 1.960


def stats(v):
    v = np.asarray(v, float)
    n = len(v)
    m, s = v.mean(), v.std(ddof=1)
    se = s / math.sqrt(n)
    h = t975(n - 1) * se
    return dict(n=n, mean=m, sd=s, se=se, lo=m - h, hi=m + h, med=np.median(v), rms=math.sqrt((v ** 2).mean()), max=v.max())


def linea(nombre, st, u=100.0, unidad="cm"):
    return ("  %-34s n=%2d  media %5.2f  s %5.2f  EE %4.2f  IC95 [%5.2f, %5.2f]  mediana %5.2f  RMS %5.2f  máx %5.2f %s"
            % (nombre, st["n"], st["mean"] * u, st["sd"] * u, st["se"] * u, st["lo"] * u, st["hi"] * u, st["med"] * u,
               st["rms"] * u, st["max"] * u, unidad))


p("\nERROR DE POSICIÓN AL LLEGAR (norma; cada estimador contra su propia pose al marcar)")
S = {}
for clave, nombre in (("eF", "filtro (lo que cree el carro)"), ("eL", "LiDAR vs mapa (referencia)"), ("eO", "ORB-SLAM3 solo")):
    v = [np.hypot(*f[clave]) for f in ok if f[clave] is not None]
    S[clave] = stats(v)
    p(linea(nombre, S[clave]))
ult = [f for f in ok if f["vuelta"] == max(x["vuelta"] for x in filas)]
p("  última vuelta (%d de %d): filtro %.1f / %.1f cm, LiDAR %.1f / %.1f cm, ORB %.1f / %.1f cm (media / máx)" % (
    len(ult), sum(1 for f in filas if f["vuelta"] == ult[0]["vuelta"]),
    *[x for k in ("eF", "eL", "eO") for x in (100 * np.mean([np.hypot(*f[k]) for f in ult]),
                                              100 * np.max([np.hypot(*f[k]) for f in ult]))]))

du4 = np.array([f["dur"] for f in ult])
p("  última vuelta: tiempo por meta %.1f / %.1f s (media / máx)" % (du4.mean(), du4.max()))
p("  nombres en el reporte: m7..m17 = P1..P11 (m12 = P6); lab3 = mapa A, lab8 = mapa B, auto8 = mapa C")

p("\nSISTEMÁTICO CONTRA ALEATORIO: desplazamiento LiDAR en ejes del carro al llegar")
al = np.array([f["eL"][0] * math.cos(f["yaw"]) + f["eL"][1] * math.sin(f["yaw"]) for f in ok])
la = np.array([-f["eL"][0] * math.sin(f["yaw"]) + f["eL"][1] * math.cos(f["yaw"]) for f in ok])
for nombre, v in (("a lo largo (+ = se pasa)", al), ("lateral (+ = a la izquierda)", la)):
    st = stats(v)
    p("  %-30s media %+5.2f cm  s %4.2f  IC95 [%+5.2f, %+5.2f]  t=%.2f" % (
        nombre, 100 * st["mean"], 100 * st["sd"], 100 * st["lo"], 100 * st["hi"], st["mean"] / st["se"]))
p("  (si el IC95 no incluye 0, hay un sesgo sistemático en ese eje)")
alF = np.array([f["eF"][0] * math.cos(f["yaw"]) + f["eF"][1] * math.sin(f["yaw"]) for f in ok])
laF = np.array([-f["eF"][0] * math.sin(f["yaw"]) + f["eF"][1] * math.cos(f["yaw"]) for f in ok])
for nombre, v in (("filtro a lo largo", alF), ("filtro lateral", laF)):
    st = stats(v)
    p("  %-30s media %+5.2f cm  s %4.2f  IC95 [%+5.2f, %+5.2f]" % (nombre, 100 * st["mean"], 100 * st["sd"],
                                                                     100 * st["lo"], 100 * st["hi"]))
eLm = np.array([f["eL"] for f in ok])
sesgo = eLm.mean(axis=0)
p("  sesgo medio del LiDAR en el mapa: (%.1f, %.1f) cm, |sesgo| %.1f cm; sin sesgo, RMS %.1f cm" % (
    100 * sesgo[0], 100 * sesgo[1], 100 * np.hypot(*sesgo), 100 * math.sqrt(((eLm - sesgo) ** 2).sum(axis=1).mean())))

p("\nREPETIBILIDAD: dispersión de la pose LiDAR al llegar a la misma marca (desviación agrupada)")
grupos = {}
for f in ok:
    grupos.setdefault(f["punto"], []).append(f["L"])
num, gl = np.zeros(2), 0
for k, v in grupos.items():
    v = np.array(v)
    if len(v) >= 2:
        num += ((v - v.mean(axis=0)) ** 2).sum(axis=0)
        gl += len(v) - 1
sp = np.sqrt(num / gl)
p("  marcas con >=2 llegadas: %d, grados de libertad %d" % (sum(len(v) >= 2 for v in grupos.values()), gl))
p("  s_x = %.1f cm, s_y = %.1f cm, radial sqrt(s_x^2+s_y^2) = %.1f cm" % (100 * sp[0], 100 * sp[1], 100 * np.hypot(*sp)))
eO_s = np.array([f["sO"] for f in ok if f["sO"] is not None])
p("  ruido de ORB-SLAM3 con el carro quieto (4 s): s_x mediana %.2f mm, s_y %.2f mm" % (
    1000 * np.median(eO_s[:, 0]), 1000 * np.median(eO_s[:, 1])))

sL = math.sqrt((sp ** 2).mean())
p("\nPROPAGACIÓN: e_L = d + n_llegada - n_marca (d = desplazamiento real; n = error de la pose LiDAR)")
p("  n_marca es el mismo en todas las llegadas a una marca, así que la dispersión dentro de cada marca es var(d) + s_L^2:")
p("  s_L <= %.1f cm por eje (media cuadrática de s_x y s_y). Al restar dos medidas, el ruido por eje es <= %.1f cm;" % (
    100 * sL, 100 * math.sqrt(2) * sL))
p("  con d = 0, la norma de e_L tendría media <= %.1f cm (Rayleigh: sigma*sqrt(pi/2))" % (
    100 * math.sqrt(2) * sL * math.sqrt(math.pi / 2)))
ms = (np.hypot(al, la) ** 2).mean()
p("  descomposición de la media cuadrática de e_L (cm²): total %.1f = sesgo a lo largo %.1f + sesgo lateral %.1f + "
  "aleatorio %.1f (de ese aleatorio, ruido de la referencia <= %.1f)" % (
      1e4 * ms, 1e4 * al.mean() ** 2, 1e4 * la.mean() ** 2, 1e4 * (al.var() + la.var()), 1e4 * 4 * sL ** 2))
alO = np.array([f["eO"][0] * math.cos(f["yaw"]) + f["eO"][1] * math.sin(f["yaw"]) for f in ok])
laO = np.array([-f["eO"][0] * math.sin(f["yaw"]) + f["eO"][1] * math.cos(f["yaw"]) for f in ok])
for nombre, v in (("ORB-SLAM3 a lo largo", alO), ("ORB-SLAM3 lateral", laO)):
    st = stats(v)
    p("  %-30s media %+5.2f cm  s %4.2f  IC95 [%+5.2f, %+5.2f]" % (nombre, 100 * st["mean"], 100 * st["sd"],
                                                                     100 * st["lo"], 100 * st["hi"]))

# ---- comparación entre estimadores, llegada por llegada
eO = [f for f in ok if f["eO"] is not None]
dif = np.array([np.hypot(*(f["eL"] - f["eO"])) for f in eO])
p("\n|e_LiDAR - e_ORB| (mismo desplazamiento visto por los dos): media %.1f cm, máx %.1f cm" % (100 * dif.mean(), 100 * dif.max()))
dif = np.array([np.hypot(*(f["eL"] - f["eF"])) for f in ok])
p("|e_LiDAR - e_filtro|: media %.1f cm, máx %.1f cm" % (100 * dif.mean(), 100 * dif.max()))

# ---- planes y maniobras de cada llegada (metas.csv viene en carro_10dic.tar.gz, que lo trae completo)
with tarfile.open(os.path.join(AQUI, "datos", "carro_10dic.tar.gz")) as tf:
    tf.extractall(os.path.join(T, "d10"), filter="data")
metas = list(csv.DictReader(open(os.path.join(T, "d10", "carrito_nav", "resultados", "metas.csv"))))
mt = [(ep(x["fecha"]), x) for x in metas if x["fecha"].startswith("2026-12-08")]
for f, r in zip(filas, med):
    t = ep(r["fecha"])
    c = [x for tt, x in mt if -5 <= t - tt <= 3]           # la fila de metas.csv se escribe al llegar, antes que medicion
    f["metas"] = c[-1] if c else None
okm = [f["metas"] for f in ok if f["metas"]]
tot = lambda c, fs: sum(int(float(x[c])) for x in fs)
p("\nMANIOBRAS en las %d llegadas con fila en metas.csv: paros %d, retrocesos %d, re-planes %d" % (
    len(okm), tot("paros", okm), tot("retrocesos", okm), tot("replans", okm)))
um = [f["metas"] for f in ult if f["metas"]]
p("  última vuelta: paros %d, retrocesos %d, re-planes %d; ruta planeada %.2f m en promedio (máx %.2f)" % (
    tot("paros", um), tot("retrocesos", um), tot("replans", um), np.mean([float(x["largo_plan_m"]) for x in um]),
    np.max([float(x["largo_plan_m"]) for x in um])))
lp = np.array([float(x["largo_plan_m"]) for x in okm])
rc = np.array([float(x["recorrido_m"]) for x in okm])
p("  ruta planeada por meta: media %.2f m (%.2f-%.2f); recorrido %.2f m en promedio" % (lp.mean(), lp.min(), lp.max(), rc.mean()))
t0, t1 = ep(med[0]["fecha"]) - 60, ep(med[-1]["fecha"]) + 30
# planes.csv tiene un tramo de bytes nulos (el carro se apagó escribiendo): se quitan
pl = [x for x in csv.DictReader(open(os.path.join(RES, "planes.csv")).read().replace("\x00", "").splitlines())
      if x["fecha"] and t0 <= ep(x["fecha"]) <= t1]
prim = [x for x in pl if x["replan"] in ("0", "False") and x["ok"] in ("1", "True")]
p("  primeros planes de cada meta: %d; por la ruta aprendida %d, RRT* %d" % (
    len(prim), sum(x["motivo"] == "ruta aprendida del mapeo" for x in prim),
    sum(float(x["iteraciones"]) > 0 for x in prim)))
u0 = min(ep(r["fecha"]) for f, r in zip(filas, med) if f["vuelta"] == ult[0]["vuelta"]) - 40
pu = [x for x in prim if ep(x["fecha"]) >= u0]
p("  última vuelta: recorrido %.2f m por meta; primeros planes %d: ruta aprendida %d, RRT* %d, otros %s" % (
    np.mean([float(x["recorrido_m"]) for x in um]), len(pu), sum(x["motivo"] == "ruta aprendida del mapeo" for x in pu),
    sum(float(x["iteraciones"]) > 0 for x in pu),
    sorted({x["motivo"] for x in pu if x["motivo"] != "ruta aprendida del mapeo" and float(x["iteraciones"]) == 0})))
rr = np.array([float(x["tiempo_total_s"]) for x in pl if x["ok"] in ("1", "True") and float(x["iteraciones"]) > 0])
p("  RRT* en los recorridos: %d planes, %.2f s en promedio (máx %.2f)" % (rr.size, rr.mean(), rr.max()))

# ---- mapa lab8
g = GridMap(0.05, 40.0)
g.load(os.path.join(B, "mapas", "lab8"), size_m=40.0)
nz = np.load(os.path.join(B, "mapas", "lab8.npz"))
lo = nz["logodds"]
toc = nz["touched"] if "touched" in nz.files else np.abs(lo) > 1e-6
p("\nMAPA lab8: %.1f m² libres, %.1f m² ocupados" % ((toc & (lo < -0.5)).sum() * 0.0025, (toc & (lo > 0.5)).sum() * 0.0025))
ina = np.load(os.path.join(B, "mapas", "lab8_inaccesible.npz"))
p("  capa de lugares inaccesibles: %.1f m² (profundidad %.1f, muebles de YOLO %.1f; objetos etiquetados %d)" % (
    ((ina["geo"] >= 3) | (ina["mue"] >= 2)).sum() * 0.0025, (ina["geo"] >= 3).sum() * 0.0025, (ina["mue"] >= 2).sum() * 0.0025,
    len(ina["obj_clase"])))

texto = "\n".join(out)
print(texto)
# ---- pedidos de la revisión: IC por bootstrap agrupado por marca (las llegadas a una misma marca no son
# independientes), recorrido 4 aparte, y la cota de ruido de la referencia por eje (sin suponer isotropía)
rng = np.random.default_rng(0)
porm = {}
for f in ok:
    porm.setdefault(f["punto"], []).append(f)
claves = sorted(porm)
extra = ["\nREVISIÓN: IC95 bootstrap agrupado por marca (10000 remuestreos de las %d marcas)" % len(claves)]
for k, nom in (("eF", "filtro"), ("eO", "ORB-SLAM3"), ("eL", "LiDAR")):
    med = []
    for _ in range(10000):
        sel = rng.choice(len(claves), len(claves))
        v = [100 * np.hypot(*f[k]) for i in sel for f in porm[claves[i]] if f[k] is not None]
        med.append(np.mean(v))
    extra.append("  %-10s media %.2f  IC95 bootstrap [%.2f, %.2f] cm" % (nom, np.mean([100 * np.hypot(*f[k]) for f in ok if f[k] is not None]), *np.percentile(med, [2.5, 97.5])))
extra.append("RECORRIDO 4 solo (n = %d, t de Student)" % len(ult))
for k, nom in (("eF", "filtro"), ("eO", "ORB-SLAM3"), ("eL", "LiDAR")):
    v = np.array([100 * np.hypot(*f[k]) for f in ult if f[k] is not None])
    h = t975(len(v)) * v.std(ddof=1) / math.sqrt(len(v))
    extra.append("  %-10s media %.2f  s %.2f  IC95 [%.2f, %.2f] cm" % (nom, v.mean(), v.std(ddof=1), v.mean() - h, v.mean() + h))
# media de |n_arr - n_mark| si el carro parara exacto en la marca: gaussiana 2D con sigma_x = sqrt2*s_x, sigma_y = sqrt2*s_y
z = rng.standard_normal((200000, 2)) * (math.sqrt(2) * sp)
extra.append("Cota por eje sigma_L <= %.1f cm (x), %.1f cm (y); ruido 2*(sx^2+sy^2) = %.1f cm^2; media de la norma si el carro parara exacto: %.1f cm" % (
    100 * sp[0], 100 * sp[1], 2e4 * (sp ** 2).sum(), 100 * np.hypot(z[:, 0], z[:, 1]).mean()))
texto = texto + "\n".join(extra)
print("\n".join(extra))
open(os.path.join(FIG, "real_lab8_resumen.txt"), "w").write(texto + "\n")

# ================= figuras (inglés, para el reporte) =================
TINTA = "#14242d"
y0, y1, x0, x1 = g.bounds(margin=10)
occ = g.occupancy(y0, y1, x0, x1)
org = (g.origin[0] + x0 * g.res, g.origin[1] + y0 * g.res)
ext = [org[0], org[0] + occ.shape[1] * g.res, org[1], org[1] + occ.shape[0] * g.res]
marcas = json.load(open(os.path.join(B, "mapas", "puntos_lab8.json")))
mapeo = np.loadtxt(glob.glob(os.path.join(RES, "corrida_20261207_*", "ekf.txt"))[0])
ekf = np.loadtxt(os.path.join(RES, "corrida_20261208_141515", "ekf.txt"))
cortar = lambda a: a[np.concatenate([[True], np.hypot(*np.diff(a[:, 1:3], axis=0).T) < 0.3])]
mapeo, ekf = cortar(mapeo), cortar(ekf)
fig, ax = plt.subplots(figsize=(3.5, 3.7))
ax.imshow(np.where(occ < 0, 0.86, np.where(occ >= 55, 0.2, 1.0)), origin="lower", extent=ext, cmap="gray", vmin=0, vmax=1)
ax.plot(mapeo[:, 1], mapeo[:, 2], color="#E69F00", lw=1.0, label="Mapping drive")
ax.plot(ekf[:, 1], ekf[:, 2], color="#0072B2", lw=1.4, label="Run 4 (final configuration)")
# en el reporte las marcas medidas m7..m17 se llaman P1..P11 (m1-m6 no se usaron en los recorridos)
nombres = ["m%d" % k for k in range(7, 18)]
xy = np.array([marcas[k][:2] for k in nombres])
ax.scatter(xy[:, 0], xy[:, 1], s=16, color="#D55E00", edgecolor="white", linewidth=0.6, zorder=3, label="Floor marks P1-P11")
for k, (x, y) in zip(nombres, xy):
    izq = x < -2.5 and y > -4.6                     # lado oeste: la etiqueta a la izquierda, lejos de la ruta
    ax.annotate(P(k), (x, y), xytext=(-4, -1) if izq else (3, 2), textcoords="offset points", fontsize=5.5,
                color=TINTA, ha="right" if izq else "left")
ax.plot(0, 0, marker="^", ms=6, color="k", zorder=4)
ax.set_xlabel("x (m)", fontsize=7), ax.set_ylabel("y (m)", fontsize=7)
ax.tick_params(labelsize=6)
ax.legend(loc="lower left", fontsize=5.5, framealpha=0.95)
ax.set_aspect("equal")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "real_lab8.png"), dpi=220, bbox_inches="tight", pad_inches=0.03)

fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.0, 2.4), gridspec_kw=dict(width_ratios=[2.2, 1]))
i = np.arange(len(ok))
v = lambda k: [100 * np.hypot(*f[k]) if f[k] is not None else np.nan for f in ok]
a1.bar(i - 0.27, v("eL"), 0.27, color="#000000", label="LiDAR vs. stored map (reference)")
a1.bar(i, v("eO"), 0.27, color="#CC79A7", label="ORB-SLAM3 alone")
a1.bar(i + 0.27, v("eF"), 0.27, color="#0072B2", label="Filter (what the car believes)")
for k in range(1, len(ok)):
    if ok[k]["vuelta"] != ok[k - 1]["vuelta"]:
        a1.axvline(k - 0.5, color="0.6", lw=0.6, ls="--")
a1.set_xticks(i), a1.set_xticklabels([P(f["punto"])[1:] for f in ok], fontsize=5.5)
for v_ in sorted({f["vuelta"] for f in ok}):
    ks = [k for k, f in enumerate(ok) if f["vuelta"] == v_]
    a1.text(np.mean(ks), 13.6, "Run %d" % v_, ha="center", fontsize=6, color="0.3")
a1.set_ylim(0, 14.5)
a1.set_xlabel("mark P1-P11", fontsize=7), a1.set_ylabel("position error (cm)", fontsize=7)
a1.tick_params(axis="y", labelsize=6), a1.legend(fontsize=5.5, loc="upper left", bbox_to_anchor=(0, 0.93)), a1.grid(axis="y", alpha=.3)
a2.axhline(0, color="0.7", lw=0.6), a2.axvline(0, color="0.7", lw=0.6)
a2.scatter(100 * la, 100 * al, s=10, color="#000000", label="LiDAR")
a2.scatter(100 * laF, 100 * alF, s=10, color="#0072B2", marker="x", label="Filter")
a2.set_xlabel("lateral error (cm, + left)", fontsize=7), a2.set_ylabel("along-track error (cm, + overshoot)", fontsize=7)
a2.tick_params(labelsize=6), a2.set_aspect("equal"), a2.grid(alpha=.3), a2.legend(fontsize=5.5)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "real_errors.png"), dpi=220)
print("figuras: real_lab8.png, real_errors.png, real_lab8_resumen.txt")
