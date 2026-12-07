"""Prueba automática de metas: el carro elige sus puntos, va a cada uno y mide dónde quedó, sin que nadie haga nada.

  ros2 run carrito_nav metas_carro auto [--n 10] [--vueltas 2] [--margen 0.75] [--semilla 7] [--sin-casa]
  (desde la laptop: ./carro.sh automatico; sigue corriendo en el carro aunque se cierre la laptop)

1. Elige n puntos bien repartidos POR DONDE PASÓ EL CARRO AL MAPEAR (a 35 cm o menos de esa trayectoria), a --margen m
   o más de lo que ve el LiDAR. El mapa también marca libre lo que hay bajo mesas y escritorios (el LiDAR solo ve patas)
   y lo que se ve por una puerta abierta: el 7-dic eso mandó al carro casi fuera del laboratorio.
2. Los recorre --vueltas veces, en el mismo orden (la 2.ª vuelta mide si regresa al mismo lugar).
   Al final de cada vuelta regresa a la marca de inicio (0, 0) y espera 20 s: ahí sí se puede medir con cinta.
3. Al llegar, con el carro quieto, calcula dónde está con el LiDAR contra el mapa guardado (5 escaneos) y lo compara
   con la meta, con lo que cree el filtro y con lo que cree ORB-SLAM3 solo.

El LiDAR contra el mapa es una referencia medida, no la verdad: el filtro también usa el LiDAR, así que no puede
detectar un error del mapa mismo. Lo que sí detecta es cuando el filtro o ORB-SLAM3 creen estar en otro lado.

Resultados: ~/carrito_nav/resultados/metas_auto.csv   Puntos: auto1..autoN en puntos_<mapa>.json
"""
import csv
import json
import math
import os
import time
from collections import deque

import numpy as np
from rclpy.qos import qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Float64MultiArray
from tf2_ros import Buffer, TransformException, TransformListener

from .geom import yaw_from_quat
from .grid import GridMap, inflate
from .lidar import sin_carro
from .scanmatch import ScanMatcher, scan_points
from .zona import largo, mascara, trayectoria_de_mapeo

COLUMNAS = ["fecha", "vuelta", "punto", "x", "y", "yaw_deg", "resultado", "duracion_s", "error_creido_m", "error_orb_m",
            "error_lidar_m", "lidar_vs_filtro_m", "score_lidar", "lidar_x", "lidar_y", "filtro_x", "filtro_y"]


def cargar(base):
    g = GridMap().load(base)
    p = 1.0 - 1.0 / (1.0 + np.exp(g.logodds))
    return g, p


def elegir_metas(base, inicio, n, margen, semilla, recorrido=None, cerca=0.35):
    """n puntos repartidos en lo libre del mapa, a 'margen' m o más de lo ocupado o desconocido, alcanzables y, si se da
    'recorrido' (trayectoria del mapeo), a 'cerca' m o menos de ella."""
    g, p = cargar(base)
    res, ox, oy = g.res, g.origin[0], g.origin[1]
    malo = ~g.touched | (p >= 0.5)
    paso = ~inflate(malo, int(math.ceil(0.27 / res)))          # por donde cabe el carro (como el planificador)
    ny, nx = malo.shape
    libres = np.argwhere(paso)
    if libres.size == 0:
        raise SystemExit("!! El mapa no tiene espacio libre")
    iy, ix = int((inicio[1] - oy) / res), int((inicio[0] - ox) / res)
    sy, sx = libres[np.argmin((libres[:, 0] - iy) ** 2 + (libres[:, 1] - ix) ** 2)]
    alc = np.zeros_like(paso)
    alc[sy, sx] = True
    q = deque([(sy, sx)])
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            v, u = y + dy, x + dx
            if 0 <= v < ny and 0 <= u < nx and paso[v, u] and not alc[v, u]:
                alc[v, u] = True
                q.append((v, u))
    if recorrido is not None:
        alc &= mascara(recorrido, alc.shape, (ox, oy), res, cerca)
    for m in (margen, margen - 0.1, margen - 0.2, margen - 0.3, 0.35):
        cand = np.argwhere(alc & ~inflate(malo, int(math.ceil(m / res))))
        if len(cand) >= 5 * n:
            break
    if len(cand) < n:
        raise SystemExit("!! No hay %d lugares con espacio alrededor en este mapa" % n)
    xy = np.column_stack([ox + (cand[:, 1] + 0.5) * res, oy + (cand[:, 0] + 0.5) * res])
    casa = np.zeros(2)                             # la marca de inicio del mapa
    lejos = (np.hypot(*(xy - casa).T) > 1.2) & (np.hypot(xy[:, 0] - inicio[0], xy[:, 1] - inicio[1]) > 1.2)
    if lejos.sum() >= n:
        xy = xy[lejos]
    rng = np.random.default_rng(semilla)
    k = int(rng.integers(len(xy)))
    elegidos = [xy[k]]
    dmin = np.hypot(*(xy - xy[k]).T)
    while len(elegidos) < n:                       # el punto más lejano de los ya elegidos: cubre todo el hall
        k = int(np.argmax(dmin))
        elegidos.append(xy[k])
        dmin = np.minimum(dmin, np.hypot(*(xy - xy[k]).T))
    # recorrido en vuelta, saliendo de la marca y regresando a ella: vecino más cercano y luego 2-opt
    P = np.vstack([casa] + elegidos)
    D = np.hypot(P[:, None, 0] - P[None, :, 0], P[:, None, 1] - P[None, :, 1])
    ruta, resto = [0], set(range(1, len(P)))
    while resto:
        j = min(resto, key=lambda i: D[ruta[-1], i])
        ruta.append(j)
        resto.remove(j)
    mejora = True
    while mejora:
        mejora = False
        for i in range(1, len(ruta) - 1):
            for j in range(i + 1, len(ruta)):
                a_, b_, c_, d_ = ruta[i - 1], ruta[i], ruta[j], ruta[(j + 1) % len(ruta)]
                if D[a_, c_] + D[b_, d_] < D[a_, b_] + D[c_, d_] - 1e-9:
                    ruta[i:j + 1] = ruta[i:j + 1][::-1]
                    mejora = True
    orden = [P[i] for i in ruta]                   # orden[0] es la marca
    # cada meta mira en la dirección en que se llega desde la anterior; la marca, desde la última
    metas = [(float(orden[i][0]), float(orden[i][1]), math.atan2(orden[i][1] - orden[i - 1][1], orden[i][0] - orden[i - 1][0]))
             for i in range(1, len(orden))]
    yaw_casa = math.atan2(-orden[-1][1], -orden[-1][0])
    return metas, m, yaw_casa


class ReferenciaLidar:
    """Dónde está el carro según el LiDAR contra el mapa guardado."""

    def __init__(self, nodo, base):
        g, p = cargar(base)
        self.sm = ScanMatcher(g.touched & (p >= 0.6), g.res, (g.origin[0], g.origin[1]))
        self.scan, self.sensor = None, None
        self.score = -1.0
        self.tf = Buffer()
        self.tf_l = TransformListener(self.tf, nodo)
        nodo.create_subscription(LaserScan, "/sensors/scan", lambda m: setattr(self, "scan", m), qos_profile_sensor_data)
        nodo.create_subscription(Float64MultiArray, "/nav/ekf_info",
                                 lambda m: setattr(self, "score", m.data[6] if len(m.data) > 6 else -1.0), 10)

    def sensor_en(self, frame):
        if self.sensor is None:
            try:
                t = self.tf.lookup_transform("base_link", frame, Time())
                self.sensor = (t.transform.translation.x, t.transform.translation.y, yaw_from_quat(t.transform.rotation))
            except TransformException:
                return (0.14, 0.0, math.pi)         # como en el URDF (fallback_base_to_laser del filtro)
        return self.sensor

    def una(self, guess):
        m = self.scan
        if m is None or self.sm.empty:
            return None
        s = self.sensor_en(m.header.frame_id)
        r = sin_carro(m.ranges, m.angle_min, m.angle_increment, s[2])
        pts = scan_points(r, m.angle_min, m.angle_increment, m.range_min, m.range_max, s)
        out = self.sm.match(guess, pts[::max(1, len(pts) // 360)], iterations=30)
        if out is None or math.hypot(out[0][0] - guess[0], out[0][1] - guess[1]) > 0.8:
            return None
        return out[0], out[2]

    def medir(self, nodo, guess, n=5):
        """Mediana de n escaneos, con el carro quieto. Devuelve ((x, y, yaw), score) o None."""
        poses, scores = [], []
        for _ in range(n * 3):
            nodo.scan_visto = self.scan
            nodo.espera(lambda: self.scan is not nodo.scan_visto, 0.5)
            r = self.una(guess)
            if r is not None:
                poses.append(r[0])
                scores.append(r[1])
            if len(poses) >= n:
                break
        if not poses:
            return None
        P = np.array(poses)
        return (float(np.median(P[:, 0])), float(np.median(P[:, 1])), float(np.median(P[:, 2]))), float(np.mean(scores))


def correr(nodo, a, puntos, ruta_puntos):
    base = os.path.expanduser("~/carrito_nav/mapas/%s" % a.mapa)
    if not os.path.exists(base + ".npz"):
        raise SystemExit("!! No existe el mapa %s" % base)
    ref = ReferenciaLidar(nodo, base)
    print("Esperando a que el carro esté ubicado (ORB-SLAM3 y LiDAR)...", flush=True)
    t0 = time.monotonic()
    ok = lambda: nodo.pose is not None and ref.score >= 0.6
    while not ok():
        if time.monotonic() - t0 > 300:
            raise SystemExit("!! En 5 minutos el carro no se ubicó (¿navegar corriendo? ¿carro en la marca?)")
        nodo.espera(lambda: False, 1.0)
    recorrido = trayectoria_de_mapeo(a.mapa)
    if recorrido is None:
        print("!! No encontré la trayectoria con la que se hizo el mapa %s: las metas pueden caer bajo muebles" % a.mapa, flush=True)
    else:
        print("Metas solo por donde pasó el carro al mapear (%.1f m de recorrido)." % largo(recorrido), flush=True)
    metas, margen, yaw_casa = elegir_metas(base, nodo.pose, a.n, a.margen, a.semilla, recorrido)
    for i, m in enumerate(metas, 1):
        puntos["auto%d" % i] = list(m)
    json.dump(puntos, open(ruta_puntos, "w"), indent=1)
    print("Ubicado en (%.2f, %.2f). %d metas a %.2f m o más de cualquier obstáculo, %d vuelta(s):" % (
        nodo.pose[0], nodo.pose[1], len(metas), margen, a.vueltas), flush=True)
    for i, m in enumerate(metas, 1):
        print("   auto%-3d (%5.2f, %5.2f) %4.0f°" % (i, m[0], m[1], math.degrees(m[2])), flush=True)

    out = os.path.expanduser("~/carrito_nav/resultados/metas_auto.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out) and open(out).readline().strip().split(",") != COLUMNAS:
        os.rename(out, out.replace(".csv", "_%s.csv" % time.strftime("%Y%m%d_%H%M%S")))
    filas, fallas_seguidas = [], 0
    plan = [(v, "auto%d" % i, m) for v in range(1, a.vueltas + 1) for i, m in enumerate(metas, 1)]
    if a.casa:
        plan = [x for v in range(1, a.vueltas + 1) for x in [p for p in plan if p[0] == v] + [(v, "casa", (0.0, 0.0, yaw_casa))]]
    for k, (vuelta, nombre, meta) in enumerate(plan, 1):
        print("\n[%d/%d] vuelta %d, %s" % (k, len(plan), vuelta, nombre), flush=True)
        res, dur = nodo.ir(meta, a.limite)
        nodo.espera(lambda: False, 2.0)            # que termine de frenar y se asiente
        f = {c: "" for c in COLUMNAS}
        f.update(fecha=time.strftime("%Y-%m-%d %H:%M:%S"), vuelta=vuelta, punto=nombre, x=round(meta[0], 3), y=round(meta[1], 3),
                 yaw_deg=round(math.degrees(meta[2]), 1), resultado=res, duracion_s=round(dur, 1))
        if nodo.pose is not None:
            f.update(error_creido_m=round(math.hypot(nodo.pose[0] - meta[0], nodo.pose[1] - meta[1]), 3),
                     filtro_x=round(nodo.pose[0], 3), filtro_y=round(nodo.pose[1], 3), error_orb_m=nodo.error_orb(meta))
            r = ref.medir(nodo, nodo.pose)
            if r is not None:
                (lx, ly, _), sc = r
                f.update(error_lidar_m=round(math.hypot(lx - meta[0], ly - meta[1]), 3), score_lidar=round(sc, 3),
                         lidar_vs_filtro_m=round(math.hypot(lx - nodo.pose[0], ly - nodo.pose[1]), 3),
                         lidar_x=round(lx, 3), lidar_y=round(ly, 3))
        cm = lambda v: "%.0f cm" % (100 * v) if v != "" else "—"
        print("   %s en %.0f s · error según el LiDAR %s · el filtro cree %s · ORB-SLAM3 solo %s" % (
            res.upper(), dur, cm(f["error_lidar_m"]), cm(f["error_creido_m"]), cm(f["error_orb_m"])), flush=True)
        nuevo = not os.path.exists(out)
        with open(out, "a", newline="") as h:
            w = csv.DictWriter(h, fieldnames=COLUMNAS)
            if nuevo:
                w.writeheader()
            w.writerow(f)
        filas.append(f)
        fallas_seguidas = fallas_seguidas + 1 if res != "llego" else 0
        if res == "cancelada":
            print("!! Alguien frenó el carro: detengo la prueba automática", flush=True)
            break
        if res == "sin navegacion" or fallas_seguidas >= 3:
            print("!! %s: detengo la prueba" % ("se perdió la navegación" if res == "sin navegacion" else "3 metas fallidas seguidas"), flush=True)
            nodo.parar()
            break
        if nombre == "casa":
            print("   En la marca de inicio: 20 s para medir con cinta si quieren (opcional).", flush=True)
            nodo.espera(lambda: False, 20.0)
    resumen(filas, out)


def resumen(filas, out):
    metas = [f for f in filas if f["punto"] != "casa"]
    if not metas:
        return
    ok = [f for f in metas if f["resultado"] == "llego"]
    print("\n===== RESUMEN: %d de %d metas (%.0f %%) =====" % (len(ok), len(metas), 100.0 * len(ok) / len(metas)))
    for col, txt in (("error_lidar_m", "según el LiDAR contra el mapa"), ("error_creido_m", "lo que cree el filtro"),
                     ("error_orb_m", "ORB-SLAM3 solo")):
        v = np.array([f[col] for f in ok if f[col] != ""], dtype=float)
        if v.size:
            print("  error %-30s media %5.1f cm · mediana %5.1f · máx %5.1f  (%d metas)" % (
                txt, 100 * v.mean(), 100 * np.median(v), 100 * v.max(), v.size))
    d = np.array([f["duracion_s"] for f in ok], dtype=float)
    if d.size:
        print("  tiempo por meta: media %.0f s, máx %.0f s" % (d.mean(), d.max()))
    # repetibilidad: el mismo punto en distintas vueltas, según el LiDAR
    por = {}
    for f in ok:
        if f["lidar_x"] != "":
            por.setdefault(f["punto"], []).append((f["lidar_x"], f["lidar_y"]))
    rep = [math.hypot(v[0][0] - v[1][0], v[0][1] - v[1][1]) for v in por.values() if len(v) >= 2]
    if rep:
        print("  repetibilidad (mismo punto, vuelta 1 contra 2): media %.1f cm, máx %.1f cm" % (
            100 * np.mean(rep), 100 * np.max(rep)))
    print("Resultados en " + out, flush=True)
