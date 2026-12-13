"""Prepara los datos reales para las animaciones del video (mapas en PNG y trayectorias en JSON).

Uso (desde la raíz del repo):  /usr/bin/python3 video/herramientas/datos_video.py
Salida: video/remotion/public/datos/{mapaA,mapaB,mapaB_capa,mapaC}.png y datos.json
Todo sale de reporte/datos/*.tar.gz, con los mismos criterios que los scripts del reporte.
"""
import calendar, csv, glob, json, math, os, re, sys, tarfile, tempfile, time
import numpy as np
from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "navegacion_slam", "carrito_nav"))
from carrito_nav.grid import GridMap, inflate  # noqa: E402
from carrito_nav.rrt_star import RRTStar  # noqa: E402

OUT = os.path.join(RAIZ, "video", "remotion", "public", "datos")
os.makedirs(OUT, exist_ok=True)
ESC = 4                                   # píxeles por celda en los PNG
ep = lambda s: calendar.timegm(time.strptime(s, "%Y-%m-%d %H:%M:%S")) + 6 * 3600   # CSV en hora de México


def extraer(tar):
    d = tempfile.mkdtemp(prefix="video_")
    with tarfile.open(os.path.join(RAIZ, "reporte", "datos", tar)) as tf:
        tf.extractall(d, filter="data")
    return os.path.join(d, "carrito_nav")


def tum(p):
    a = np.loadtxt(p)
    yaw = np.arctan2(2 * (a[:, 7] * a[:, 6] + a[:, 4] * a[:, 5]), 1 - 2 * (a[:, 5] ** 2 + a[:, 6] ** 2))
    return np.column_stack([a[:, 0], a[:, 1], a[:, 2], yaw])


def mapa(B, nombre, archivo, capa=False, margen=12):
    g = GridMap(0.05, 40.0)
    g.load(os.path.join(B, "mapas", nombre), size_m=40.0)
    y0, y1, x0, x1 = g.bounds(margin=margen)
    occ = g.occupancy(y0, y1, x0, x1)
    rgba = np.zeros(occ.shape + (4,), np.uint8)
    rgba[occ >= 0] = (24, 42, 78, 235)                 # libre: azul marino
    rgba[occ >= 55] = (225, 245, 255, 255)             # ocupado: blanco
    img = Image.fromarray(np.flipud(rgba)).resize((occ.shape[1] * ESC, occ.shape[0] * ESC), Image.NEAREST)
    img.save(os.path.join(OUT, archivo + ".png"))
    info = dict(img=archivo + ".png", x0=g.origin[0] + x0 * g.res, y0=g.origin[1] + y0 * g.res, res=g.res,
                w=occ.shape[1] * ESC, h=occ.shape[0] * ESC, esc=ESC)
    if capa:
        ina = np.load(os.path.join(B, "mapas", nombre + "_inaccesible.npz"))
        nogo = ((ina["geo"] >= 3) | (ina["mue"] >= 2))[y0:y1, x0:x1]
        c = np.zeros(occ.shape + (4,), np.uint8)
        c[nogo] = (255, 61, 127, 200)
        Image.fromarray(np.flipud(c)).resize((occ.shape[1] * ESC, occ.shape[0] * ESC), Image.NEAREST).save(
            os.path.join(OUT, archivo + "_capa.png"))
        info["capa"] = archivo + "_capa.png"
    return info, g


def tray(a, t0, hz=10, salto=0.3):
    """[[t, x, y], ...] a hz, con null donde hay un salto (para no dibujar rayas)."""
    out, ult = [], -1e9
    prev = None
    for r in a:
        if r[0] - ult < 1.0 / hz:
            continue
        if prev is not None and math.hypot(r[1] - prev[1], r[2] - prev[2]) > salto:
            out.append(None)
        out.append([round(r[0] - t0, 2), round(r[1], 3), round(r[2], 3)])
        ult, prev = r[0], r
    return out


D = {}
# ---------------- mapa A (E3, AN5) y RRT* (ESC09) ----------------
B = extraer("carro_4dic.tar.gz")
D["mapaA"], gA = mapa(B, "lab3", "mapaA")
c = os.path.join(B, "resultados", "corrida_20261204_121929")
ekf, ru = tum(os.path.join(c, "ekf.txt")), tum(os.path.join(c, "ruedas.txt"))
i = int(np.argmin(np.abs(ru[:, 0] - ekf[0, 0])))      # ruedas alineadas al inicio del filtro (evaluar_carro.empezar_igual)
a = ekf[0, 3] - ru[i, 3]
cs, sn = math.cos(a), math.sin(a)
x, y = ru[i:, 1] - ru[i, 1], ru[i:, 2] - ru[i, 2]
ru = np.column_stack([ru[i:, 0], ekf[0, 1] + cs * x - sn * y, ekf[0, 2] + sn * x + cs * y, ru[i:, 3] + a])
t0 = ekf[0, 0]
D["an5"] = dict(ekf=tray(ekf, t0), ruedas=tray(ru, t0, salto=5), dur=round(ekf[-1, 0] - t0, 1))

occ = gA.occupancy()
libre = ~inflate((occ >= 55) | (occ < 0), int(math.ceil(0.20 / 0.05)))
mejor = None
cy, cx = np.nonzero(libre)
cand = np.column_stack([gA.origin[0] + (cx + 0.5) * 0.05, gA.origin[1] + (cy + 0.5) * 0.05])
dist = np.hypot(cand[:, 0], cand[:, 1])
cand = cand[(dist > 4.5) & (dist < 6.5)]
rng = np.random.default_rng(11)
for semilla in range(40):
    meta = tuple(np.round(cand[rng.integers(len(cand))], 2))
    rrt = RRTStar(libre, 0.05, gA.origin, seed=semilla)
    ruta = rrt.plan(np.array([0.0, 0.0]), np.array(meta), start_yaw=0.0)
    if ruta is not None and rrt.tree is not None and len(rrt.tree[0]) > 150 and rrt.stats["largo_final_m"] > 5:
        mejor = (rrt, ruta, meta)
        break
rrt, ruta, meta = mejor
pts, par = rrt.tree
ramas = [[round(pts[k, 0], 3), round(pts[k, 1], 3), round(pts[par[k], 0], 3), round(pts[par[k], 1], 3)]
         for k in range(1, len(pts)) if par[k] >= 0]
D["rrt"] = dict(ramas=ramas, ruta=[[round(p[0], 3), round(p[1], 3)] for p in ruta], meta=list(meta),
                n=len(ramas), largo=round(rrt.stats["largo_final_m"], 2), tiempo=round(rrt.stats["tiempo_s"], 2))

# ---------------- mapa B (E5, AN6, AN2) ----------------
B = extraer("carro_8dic.tar.gz")
D["mapaB"], gB = mapa(B, "lab8", "mapaB", capa=True)
RES = os.path.join(B, "resultados")
med = list(csv.DictReader(open(os.path.join(RES, "medicion_lab8.csv"))))
vuelta, prev, filas = 0, None, []
for r in med:
    t = ep(r["fecha"])
    if prev is None or t - prev > 180:
        vuelta += 1
    prev = t
    filas.append((vuelta, r["punto"], t, r["resultado"]))
v4 = [f for f in filas if f[0] == 4]
marcas = json.load(open(os.path.join(B, "mapas", "puntos_lab8.json")))
P = lambda m: "P%d" % (int(m[1:]) - 6)
ekf = tum(os.path.join(RES, "corrida_20261208_141515", "ekf.txt"))
dur1 = float([r for r in med if ep(r["fecha"]) == v4[0][2]][0]["duracion_s"])
ti, tf = v4[0][2] - dur1 - 1.0, v4[-1][2] + 1.5
w = (ekf[:, 0] >= ti) & (ekf[:, 0] <= tf)
D["an6"] = dict(ekf=tray(ekf[w], ti, hz=15), dur=round(tf - ti, 1),
                marcas=[dict(n=P(k), x=round(marcas[k][0], 3), y=round(marcas[k][1], 3)) for k in ["m%d" % j for j in range(7, 18)]],
                llegadas=[dict(n=P(f[1]), t=round(f[2] - ti, 1), ok=f[3] == "llego") for f in v4])
mapeo = tum(glob.glob(os.path.join(RES, "corrida_20261207_*", "ekf.txt"))[0])
D["an6"]["mapeo"] = tray(mapeo, mapeo[0, 0], hz=4)

# AN2: ORB-SLAM3 (15 Hz, ruido) contra el filtro (100 Hz, suave) en 3 s con el carro en movimiento
orb = tum(os.path.join(RES, "corrida_20261208_141515", "orb.txt"))
ekf_all = ekf
best = None
for t in np.arange(orb[0, 0] + 5, orb[-1, 0] - 5, 0.5):
    mo = (orb[:, 0] >= t) & (orb[:, 0] < t + 3)
    me = (ekf_all[:, 0] >= t) & (ekf_all[:, 0] < t + 3)
    if mo.sum() < 25 or me.sum() < 45:
        continue
    E = ekf_all[me]
    v = math.hypot(E[-1, 1] - E[0, 1], E[-1, 2] - E[0, 2]) / 3
    if v < 0.10:
        continue
    d = np.array([E[-1, 1] - E[0, 1], E[-1, 2] - E[0, 2]]); d /= np.linalg.norm(d)
    av = lambda A: (A[:, 1] - E[0, 1]) * d[0] + (A[:, 2] - E[0, 2]) * d[1]     # avance a lo largo de la ruta
    lo, le = av(orb[mo]), av(E)
    if best is None or v > best[0]:                    # la ventana más rápida: los escalones de 15 Hz se ven mejor
        best = (v, t, orb[mo, 0] - t, lo, E[:, 0] - t, le, v)
r, t, to, lo, te, le, v = best
D["an2"] = dict(orb=[[round(a, 3), round(100 * b, 2)] for a, b in zip(to, lo)],
                ekf=[[round(a, 3), round(100 * b, 2)] for a, b in zip(te, le)],
                vel=round(v, 2), hz_orb=round(len(to) / 3, 1))

# ---------------- mapa C (E6, AN3, AN7) ----------------
B = extraer("carro_10dic_explorar.tar.gz")
D["mapaC"], gC = mapa(B, "auto8", "mapaC")
RES = os.path.join(B, "resultados")
log = open(os.path.join(RES, "nav_explorar_auto8_20261210.log"), errors="replace").read()
orblog = open(os.path.join(B, "orbslam3", "orbslam3_auto8.log"), errors="replace").read()
t_fin = float(re.search(r"\[(\d+\.\d+)\] \[explorador_nav\]: EXPLORACIÓN TERMINADA", log).group(1))
ekf, orb = tum(os.path.join(RES, "corrida_20261210_145949", "ekf.txt")), tum(os.path.join(RES, "corrida_20261210_145949", "orb.txt"))
dentro = ekf[ekf[:, 0] <= t_fin]
ex = [x for x in csv.DictReader(open(os.path.join(RES, "exploracion.csv"))) if x["fecha"] >= "2026-12-10 15:00"]
D["an7"] = dict(ekf=tray(dentro, dentro[0, 0], hz=4), dur=round(t_fin - dentro[0, 0], 1),
                metas=[dict(x=float(x["meta_x"]), y=float(x["meta_y"]), t=round(ep(x["fecha"]) - dentro[0, 0], 1),
                            ok=x["resultado"] == "llegó") for x in ex if not x["resultado"].startswith("ya se")])
perd = [float(x) for x in re.findall(r"\[(\d+\.\d+)\] \[orbslam3\]: Estado ORB-SLAM3: 3", orblog)]
m = (orb[:, 0] > perd[-1] + 2) & (orb[:, 0] < perd[-1] + 32)
me = (ekf[:, 0] > perd[-1] + 2) & (ekf[:, 0] < perd[-1] + 32)
D["an3"] = dict(orb=tray(orb[m], perd[-1] + 2, hz=10, salto=99), ekf=[round(float(np.median(ekf[me, 1])), 3), round(float(np.median(ekf[me, 2])), 3)],
                sep=round(float(np.median(np.hypot(orb[m, 1] - np.median(ekf[me, 1]), orb[m, 2] - np.median(ekf[me, 2])))), 2))

json.dump(D, open(os.path.join(OUT, "datos.json"), "w"), separators=(",", ":"))
print("datos.json %.0f kB" % (os.path.getsize(os.path.join(OUT, "datos.json")) / 1024))
for k in ("an5", "an6", "an7"):
    print(k, "duración %.0f s" % D[k]["dur"])
print("an6 llegadas", [(l["n"], l["t"], l["ok"]) for l in D["an6"]["llegadas"]])
print("an2 %.2f m/s, ORB %.1f Hz" % (D["an2"]["vel"], D["an2"]["hz_orb"]), "| an3 separación %.2f m" % D["an3"]["sep"],
      "| rrt", D["rrt"]["n"], "ramas, largo", D["rrt"]["largo"], "| an7 metas", len(D["an7"]["metas"]))
for k in ("mapaA", "mapaB", "mapaC"):
    print(k, D[k]["w"], "x", D[k]["h"])
