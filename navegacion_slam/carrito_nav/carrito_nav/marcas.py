"""Vuelta de marcas: el carro da la vuelta al laboratorio solo y se detiene en N puntos para marcar el piso.

  ros2 run carrito_nav metas_carro marcas --mapa lab8 [--n 20] [--pausa 20]      (./carro.sh marcas)

1. La vuelta es la misma que se hizo al mapear (la trayectoria del mapeo: por ahí se sabe que el carro cabe), repartida
   en N paradas. Cada parada se ajusta al lugar libre más cercano lejos de muros (LiDAR) y de muebles (/nav/inaccesible).
2. En cada parada: avisa (parpadea el LED si el carro tiene un tópico de LED; además mueve las llantas a los lados dos
   veces, sin avanzar), espera --pausa s para que se marque en el piso el CENTRO DEL EJE TRASERO y guarda dónde cree el
   carro que quedó: m1..mN en puntos_<mapa>.json (lo mismo que 'metas guardar') y marcas_<mapa>.csv (filtro y LiDAR).
3. Al final regresa a la marca de inicio.

Después: ./carro.sh metas probar m1 m2 ... m20 --mapa lab8 lo manda de nuevo a cada marca y se mide con cinta cuánto se
desvió. Así el error se mide contra el piso, no contra lo que cree el carro.
"""
import csv
import glob
import json
import math
import os
import re
import time
from collections import deque

import numpy as np

from .grid import inflate
from .metas_auto import Inaccesible, ReferenciaLidar, cargar

COLUMNAS = ["fecha", "marca", "meta_x", "meta_y", "meta_yaw_deg", "resultado", "duracion_s", "filtro_x", "filtro_y",
            "filtro_yaw_deg", "lidar_x", "lidar_y", "score_lidar", "lidar_vs_filtro_m", "error_creido_m"]


def trayectoria_de_mapeo(mapa, carpeta="~/carrito_nav"):
    """(N, 2) x, y del carro al hacer el mapa: la corrida que empezó antes de guardarlo (a menos de 1 h). None si no."""
    base = os.path.expanduser(carpeta)
    npz = os.path.join(base, "mapas", mapa + ".npz")
    if not os.path.exists(npz):
        return None
    t_mapa = os.path.getmtime(npz)
    mejor = None
    for d in sorted(glob.glob(os.path.join(base, "resultados", "corrida_*"))):
        try:
            t0 = time.mktime(time.strptime(os.path.basename(d)[len("corrida_"):], "%Y%m%d_%H%M%S"))
        except ValueError:
            continue
        e = os.path.join(d, "ekf.txt")
        if t0 <= t_mapa - 10 and os.path.exists(e) and os.path.getsize(e) > 0:     # un mapeo dura más de 10 s
            mejor = (t0, e)
    if mejor is None or t_mapa - mejor[0] > 3600:
        return None
    try:
        xy = np.loadtxt(mejor[1], ndmin=2)[:, 1:3]
    except ValueError:
        return None
    return xy if len(xy) >= 10 else None


def paradas_en_vuelta(base, tray, n, prohibido=None, margen_muro=0.40, margen_capa=0.35, separacion=0.7):
    """n paradas repartidas a lo largo de la trayectoria 'tray' (sin el primer y último metro, que son la marca de inicio),
    cada una movida al lugar válido más cercano (libre, alcanzable, lejos de muros y muebles). Yaw = sentido de la vuelta."""
    g, p = cargar(base)
    res, ox, oy = g.res, g.origin[0], g.origin[1]
    malo = ~g.touched | (p >= 0.5)
    capa = prohibido(malo.shape, (ox, oy), res) if prohibido is not None else np.zeros_like(malo)
    paso = ~inflate(malo | capa, int(math.ceil(0.27 / res)))
    ny, nx = malo.shape
    # alcanzable desde la marca (0, 0)
    libres = np.argwhere(paso)
    iy, ix = int(-oy / res), int(-ox / res)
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
    valido = alc & ~inflate(malo, int(math.ceil(margen_muro / res)))
    if capa.any():
        valido &= ~inflate(capa, int(math.ceil(margen_capa / res)))
    cand = np.argwhere(valido)
    if len(cand) == 0:
        raise SystemExit("!! No hay lugares válidos para las paradas en este mapa")
    cxy = np.column_stack([ox + (cand[:, 1] + 0.5) * res, oy + (cand[:, 0] + 0.5) * res])
    # trayectoria por largo de arco
    d = np.hypot(*np.diff(tray, axis=0).T)
    s = np.concatenate([[0.0], np.cumsum(d)])
    L = s[-1]
    if L < 3.0:
        raise SystemExit("!! La trayectoria del mapeo mide solo %.1f m" % L)
    paradas = []
    for k in range(1, n + 1):
        sk = 1.0 + (L - 2.0) * (k - 0.5) / n
        x, y = np.interp(sk, s, tray[:, 0]), np.interp(sk, s, tray[:, 1])
        xa, ya = np.interp(max(sk - 0.3, 0), s, tray[:, 0]), np.interp(max(sk - 0.3, 0), s, tray[:, 1])
        xb, yb = np.interp(min(sk + 0.3, L), s, tray[:, 0]), np.interp(min(sk + 0.3, L), s, tray[:, 1])
        dist = np.hypot(cxy[:, 0] - x, cxy[:, 1] - y)
        if paradas:
            dist = np.where(np.hypot(cxy[:, 0] - paradas[-1][0], cxy[:, 1] - paradas[-1][1]) < separacion, np.inf, dist)
        i = int(np.argmin(dist))
        if dist[i] > 0.8:
            continue
        paradas.append((float(cxy[i, 0]), float(cxy[i, 1]), math.atan2(yb - ya, xb - xa)))
    return paradas, L


class Senal:
    """Aviso de 'ya puedes marcar': LED (si el carro tiene un tópico de LED/luces) y llantas a los lados dos veces."""
    TIPOS = ("std_msgs/msg/Bool", "std_msgs/msg/Int8", "std_msgs/msg/UInt8", "std_msgs/msg/Int16", "std_msgs/msg/UInt16",
             "std_msgs/msg/Int32", "std_msgs/msg/UInt32", "std_msgs/msg/String", "std_msgs/msg/ColorRGBA")

    def __init__(self, nodo):
        from autominy_msgs.msg import NormalizedSteeringCommand
        self.nodo = nodo
        self.Steer = NormalizedSteeringCommand
        self.steer = nodo.create_publisher(NormalizedSteeringCommand, "/actuators/steering_normalized", 10)
        self.led, self.led_tipo, self.led_topic = None, None, None
        nodo.espera(lambda: False, 1.0)
        for nombre, tipos in nodo.get_topic_names_and_types():
            if re.search(r"led|light|luz|lamp", nombre, re.I) and not nombre.startswith("/nav") and tipos[0] in self.TIPOS:
                import importlib
                mod, _, cls = tipos[0].split("/")
                self.led_tipo = getattr(importlib.import_module(mod + ".msg"), cls)
                self.led = nodo.create_publisher(self.led_tipo, nombre, 10)
                self.led_topic = "%s (%s)" % (nombre, tipos[0])
                break

    def describir(self):
        return ("LED en " + self.led_topic if self.led else "sin tópico de LED en este carro") + " + llantas a los lados"

    def _led(self, prendido):
        m = self.led_tipo()
        if hasattr(m, "data"):
            m.data = (bool(prendido) if isinstance(m.data, bool) else ("on" if prendido else "off") if isinstance(m.data, str)
                      else int(prendido))
        else:                                  # ColorRGBA
            m.r = m.g = m.b = m.a = 1.0 if prendido else 0.0
        self.led.publish(m)

    def _llantas(self, v):
        m = self.Steer()
        m.header.stamp = self.nodo.get_clock().now().to_msg()
        m.value = float(v)
        self.steer.publish(m)

    def avisar(self, veces=2):
        for _ in range(veces):
            for prendido, v in ((True, 0.7), (False, -0.7)):
                if self.led:
                    self._led(prendido)
                self._llantas(v)
                self.nodo.espera(lambda: False, 0.45)
        self._llantas(0.0)
        if self.led:
            self._led(False)


def marcar(nodo, a, puntos, ruta_puntos):
    base = os.path.expanduser("~/carrito_nav/mapas/%s" % a.mapa)
    if not os.path.exists(base + ".npz"):
        raise SystemExit("!! No existe el mapa %s" % base)
    ref = ReferenciaLidar(nodo, base)
    print("Esperando a que el carro esté ubicado (ORB-SLAM3 y LiDAR)...", flush=True)
    t0 = time.monotonic()
    while not (nodo.pose is not None and ref.score >= 0.6):
        if time.monotonic() - t0 > 300:
            raise SystemExit("!! En 5 minutos el carro no se ubicó (¿navegar corriendo? ¿carro en la marca?)")
        nodo.espera(lambda: False, 1.0)
    tray = trayectoria_de_mapeo(a.mapa)
    if tray is None:
        raise SystemExit("!! No encontré la trayectoria con la que se hizo el mapa %s (resultados/corrida_*/ekf.txt)" % a.mapa)
    capa = Inaccesible(nodo)
    nodo.espera(lambda: capa.msg is not None, 5.0)
    print("Lugares inaccesibles: %s" % capa.resumen(), flush=True)
    paradas, L = paradas_en_vuelta(base, tray, a.n, capa.en)
    senal = Senal(nodo)
    print("Vuelta del mapeo: %.1f m. %d paradas, %d s cada una. Aviso: %s" % (L, len(paradas), a.pausa, senal.describir()), flush=True)
    for i, m in enumerate(paradas, 1):
        print("   m%-3d (%5.2f, %5.2f) %4.0f°" % (i, m[0], m[1], math.degrees(m[2])), flush=True)
    out = os.path.expanduser("~/carrito_nav/resultados/marcas_%s.csv" % a.mapa)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(out):
        os.rename(out, out.replace(".csv", "_%s.csv" % time.strftime("%Y%m%d_%H%M%S")))
    hechas, fallas = 0, 0
    for i, meta in enumerate(paradas + [(0.0, 0.0, 0.0)], 1):
        casa = i > len(paradas)
        print("\n[%d/%d] %s" % (i, len(paradas) + 1, "regreso a la marca de inicio" if casa else "parada"), flush=True)
        res, dur = nodo.ir(meta, a.limite)
        if casa:
            print("   %s en %.0f s: vuelta terminada." % (res.upper(), dur), flush=True)
            break
        nodo.espera(lambda: False, 1.5)                 # que termine de frenar
        f = {c: "" for c in COLUMNAS}
        f.update(fecha=time.strftime("%Y-%m-%d %H:%M:%S"), meta_x=round(meta[0], 3), meta_y=round(meta[1], 3),
                 meta_yaw_deg=round(math.degrees(meta[2]), 1), resultado=res, duracion_s=round(dur, 1))
        if res == "llego" and nodo.pose is not None:
            hechas += 1
            nombre = "m%d" % hechas
            t_llegada = time.monotonic()
            senal.avisar(2)
            print("   >>> MARCA %s: marquen el piso bajo el CENTRO DEL EJE TRASERO. Sigo en %d s <<<" % (nombre, a.pausa), flush=True)
            nodo.espera(lambda: False, 1.0)
            x, y, th = nodo.pose
            puntos[nombre] = [x, y, th]
            json.dump(puntos, open(ruta_puntos, "w"), indent=1)
            f.update(marca=nombre, filtro_x=round(x, 3), filtro_y=round(y, 3), filtro_yaw_deg=round(math.degrees(th), 1),
                     error_creido_m=round(math.hypot(x - meta[0], y - meta[1]), 3))
            r = ref.medir(nodo, nodo.pose)
            if r is not None:
                (lx, ly, _), sc = r
                f.update(lidar_x=round(lx, 3), lidar_y=round(ly, 3), score_lidar=round(sc, 3),
                         lidar_vs_filtro_m=round(math.hypot(lx - x, ly - y), 3))
            print("   guardada %s = (%.3f, %.3f, %.0f°)%s" % (nombre, x, y, math.degrees(th),
                  "; el LiDAR la ve a %.1f cm de ahí" % (100 * f["lidar_vs_filtro_m"]) if f["lidar_vs_filtro_m"] != "" else ""), flush=True)
            while time.monotonic() - t_llegada < a.pausa:
                faltan = a.pausa - (time.monotonic() - t_llegada)
                print("   ... %2.0f s" % faltan, flush=True)
                nodo.espera(lambda: False, min(5.0, max(faltan, 0.1)))
            senal.avisar(1)                              # aviso corto: ya me voy
            fallas = 0
        else:
            fallas += 1
            print("   %s: no se marca esta parada" % res.upper(), flush=True)
            if res in ("abandonada", "sin ruta", "tiempo agotado"):
                capa.marcar_falla(meta)
        nuevo = not os.path.exists(out)
        with open(out, "a", newline="") as h:
            w = csv.DictWriter(h, fieldnames=COLUMNAS)
            if nuevo:
                w.writeheader()
            w.writerow(f)
        if res == "cancelada":
            print("!! Alguien frenó el carro: detengo la vuelta", flush=True)
            break
        if res == "sin navegacion" or fallas >= 3:
            print("!! %s: detengo la vuelta" % ("se perdió la navegación" if res == "sin navegacion" else "3 paradas fallidas seguidas"), flush=True)
            nodo.parar()
            break
    print("\n===== %d marcas hechas (m1..m%d). Resultados en %s =====" % (hechas, hechas, out), flush=True)
    if hechas:
        print("Para medir: ./carro.sh metas probar %s --mapa %s" % (" ".join("m%d" % k for k in range(1, hechas + 1)), a.mapa), flush=True)
