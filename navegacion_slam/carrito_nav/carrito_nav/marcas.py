"""Vuelta de marcas: el carro da la vuelta al laboratorio solo y se detiene en N puntos para marcar el piso.

  ros2 run carrito_nav metas_carro marcas --mapa lab8 [--n 20] [--pausa 10]      (./carro.sh marcas)

1. La vuelta es la misma que se hizo al mapear (la trayectoria del mapeo: por ahí se sabe que el carro cabe), repartida
   en N paradas. Cada parada se ajusta al lugar libre más cercano lejos de muros (LiDAR) y de muebles (/nav/inaccesible).
2. En cada parada: avisa (mueve las llantas a los lados dos veces, sin avanzar), espera --pausa s (10) para que se marque en el piso el CENTRO DEL EJE TRASERO y guarda dónde cree el
   carro que quedó: m1..mN en puntos_<mapa>.json (lo mismo que 'metas guardar') y marcas_<mapa>.csv (filtro y LiDAR).
3. Al final regresa a la marca de inicio.

Después: ./carro.sh metas probar m1 m2 ... m20 --mapa lab8 lo manda de nuevo a cada marca y se mide con cinta cuánto se
desvió. Así el error se mide contra el piso, no contra lo que cree el carro.
"""
import csv
import json
import math
import os
import time

import numpy as np

from .grid import inflate
from .inaccesible import trayectoria_de_mapeo
from .metas_auto import Inaccesible, ReferenciaLidar, cargar

COLUMNAS = ["fecha", "marca", "meta_x", "meta_y", "meta_yaw_deg", "resultado", "duracion_s", "filtro_x", "filtro_y",
            "filtro_yaw_deg", "lidar_x", "lidar_y", "score_lidar", "lidar_vs_filtro_m", "error_creido_m"]


def paradas_en_vuelta(base, tray, n, prohibido=None, radio=0.22, ventana=0.45, separacion=0.6):
    """n paradas sobre la trayectoria del mapeo (por ahí cupo el carro), repartidas por distancia recorrida sin el primer
    y último metro (la marca de inicio). En cada tramo se escoge el punto con más espacio libre alrededor (muros del
    LiDAR y capa de inaccesibles); yaw = sentido en que iba el carro."""
    g, p = cargar(base)
    res, ox, oy = g.res, g.origin[0], g.origin[1]
    malo = ~g.touched | (p >= 0.5)
    if prohibido is not None:
        malo = malo | prohibido(malo.shape, (ox, oy), res)
    holgura = np.zeros(malo.shape, np.float32)          # distancia aproximada (m) al obstáculo más cercano
    for r in np.arange(0.10, 0.61, 0.05):
        holgura[~inflate(malo, int(round(r / res)))] = r
    ny, nx = malo.shape
    iy = np.clip(((tray[:, 1] - oy) / res).astype(int), 0, ny - 1)
    ix = np.clip(((tray[:, 0] - ox) / res).astype(int), 0, nx - 1)
    h = holgura[iy, ix]
    d = np.hypot(*np.diff(tray[:, :2], axis=0).T)
    s = np.concatenate([[0.0], np.cumsum(d)])
    L = s[-1]
    if L < 3.0:
        raise SystemExit("!! La trayectoria del mapeo mide solo %.1f m" % L)
    paradas, s_prev = [], 0.5
    for k in range(1, n + 1):
        sk = 1.0 + (L - 2.0) * (k - 0.5) / n
        for v in (ventana, 2 * ventana, 3 * ventana):     # si el tramo está apretado, se busca un poco más lejos
            idx = np.nonzero((np.abs(s - sk) <= v) & (h > radio) & (s > s_prev))[0]
            if paradas:
                idx = idx[np.hypot(tray[idx, 0] - paradas[-1][0], tray[idx, 1] - paradas[-1][1]) >= separacion]
            if len(idx):
                break
        else:
            continue
        i = idx[np.argmax(h[idx] - 0.2 * np.abs(s[idx] - sk))]      # más holgura, sin alejarse mucho del tramo
        a, b = np.searchsorted(s, s[i] - 0.25), min(np.searchsorted(s, s[i] + 0.25), len(s) - 1)
        s_prev = s[i] + 0.3
        paradas.append((float(tray[i, 0]), float(tray[i, 1]), math.atan2(tray[b, 1] - tray[a, 1], tray[b, 0] - tray[a, 0])))
    return paradas, L


class Senal:
    """Aviso de 'ya puedes marcar': las llantas delanteras giran a los lados (sin avanzar)."""

    def __init__(self, nodo):
        from autominy_msgs.msg import NormalizedSteeringCommand
        self.nodo = nodo
        self.Steer = NormalizedSteeringCommand
        self.steer = nodo.create_publisher(NormalizedSteeringCommand, "/actuators/steering_normalized", 10)

    def describir(self):
        return "llantas a los lados"

    def _llantas(self, v):
        m = self.Steer()
        m.header.stamp = self.nodo.get_clock().now().to_msg()
        m.value = float(v)
        self.steer.publish(m)

    def avisar(self, veces=2):
        for _ in range(veces):
            for v in (0.7, -0.7):
                self._llantas(v)
                self.nodo.espera(lambda: False, 0.45)
        self._llantas(0.0)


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
    desde = max(1, getattr(a, "desde", 1))
    if desde > 1:                                    # seguir una vuelta interrumpida: m1..m(desde-1) ya están en el piso
        print("Sigo desde la parada %d (m1..m%d ya marcadas)" % (desde, desde - 1), flush=True)
        paradas = paradas[desde - 1:]
    elif os.path.exists(out):
        os.rename(out, out.replace(".csv", "_%s.csv" % time.strftime("%Y%m%d_%H%M%S")))
    hechas, fallas = desde - 1, 0
    for i, meta in enumerate(paradas + [(0.0, 0.0, 0.0)], 1):
        casa = i > len(paradas)
        print("\n[%d/%d] %s" % (i, len(paradas) + 1, "regreso a la marca de inicio" if casa else "parada"), flush=True)
        res, dur = nodo.ir(meta, a.limite)
        if res in ("abandonada", "sin ruta", "tiempo agotado") and not casa:
            print("   %s: espero 5 s (¿alguien enfrente?) y lo intento otra vez" % res.upper(), flush=True)
            nodo.espera(lambda: False, 5.0)
            res, dur2 = nodo.ir(meta, a.limite)
            dur += dur2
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
