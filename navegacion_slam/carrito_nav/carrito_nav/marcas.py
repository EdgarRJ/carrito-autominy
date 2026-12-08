"""Vuelta de marcas: el carro da la vuelta al laboratorio solo y se detiene en N puntos para marcar el piso.

  ros2 run carrito_nav metas_carro marcas --mapa lab8 [--n 20] [--pausa 5]      (./carro.sh marcas)

1. La vuelta es la misma que se hizo al mapear (la trayectoria del mapeo: por ahí se sabe que el carro cabe), repartida
   en N paradas. Cada parada se ajusta al lugar libre más cercano lejos de muros (LiDAR) y de muebles (/nav/inaccesible).
2. En cada parada: avisa (mueve las llantas a los lados dos veces, sin avanzar), espera --pausa s (5) para que se marque en el piso el CENTRO DEL EJE TRASERO y guarda dónde cree el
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


def paradas_en_vuelta(base, tray, n, prohibido=None, radio=0.22, ventana=0.45, separacion=0.6, alternativas=5):
    """n paradas sobre la trayectoria del mapeo (por ahí cupo el carro), repartidas por distancia recorrida sin el primer
    y último metro (la marca de inicio). Cada parada es una lista de poses a intentar en orden: primero el punto del tramo
    con más espacio libre (muros del LiDAR y capa de inaccesibles), luego otros puntos del mismo tramo. yaw = sentido en
    que iba el carro. Devuelve (lista de n listas, largo de la vuelta, función arco -> pose)."""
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

    def pose(i):
        a, b = np.searchsorted(s, s[i] - 0.25), min(np.searchsorted(s, s[i] + 0.25), len(s) - 1)
        return (float(tray[i, 0]), float(tray[i, 1]), math.atan2(tray[b, 1] - tray[a, 1], tray[b, 0] - tray[a, 0]))

    def en_arco(sk, v=0.6, minimo=0.0):
        idx = np.nonzero((np.abs(s - sk) <= v) & (h > minimo))[0]
        return None if len(idx) == 0 else pose(idx[np.argmax(h[idx] - 0.2 * np.abs(s[idx] - sk))])

    paradas, s_prev, prev = [], 0.5, None
    for k in range(1, n + 1):
        sk = 1.0 + (L - 2.0) * (k - 0.5) / n
        cands = []
        for v, minimo in ((ventana, radio), (2 * ventana, radio), (3 * ventana, radio), (2 * ventana, 0.12), (3 * ventana, 0.0)):
            idx = np.nonzero((np.abs(s - sk) <= v) & (h > minimo) & (s > s_prev))[0]
            if prev is not None:
                idx = idx[np.hypot(tray[idx, 0] - prev[0], tray[idx, 1] - prev[1]) >= separacion * (0.6 if minimo < radio else 1)]
            for i in idx[np.argsort(-(h[idx] - 0.2 * np.abs(s[idx] - sk)))]:
                q = pose(i)
                if all(math.hypot(q[0] - c[0], q[1] - c[1]) >= 0.25 for c in cands):
                    cands.append(q)
                    if len(cands) >= alternativas:
                        break
            if len(cands) >= alternativas:
                break
        if cands:
            prev = cands[0]
            j = int(np.argmin(np.hypot(tray[:, 0] - prev[0], tray[:, 1] - prev[1]) + 10 * (s <= s_prev)))
            s_prev = s[j] + 0.3
        paradas.append(cands)
    return paradas, L, en_arco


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
    while nodo.pose is None:
        if time.monotonic() - t0 > 300:
            raise SystemExit("!! En 5 minutos el carro no se ubicó (¿navegar corriendo?)")
        nodo.espera(lambda: False, 1.0)
    nodo.espera(lambda: ref.score >= 0.5, 30.0)          # con gente o muebles movidos el LiDAR cuadra menos: se sigue igual
    print("Ubicado en (%.2f, %.2f); el LiDAR cuadra %.2f" % (nodo.pose[0], nodo.pose[1], ref.score), flush=True)
    tray = trayectoria_de_mapeo(a.mapa)
    if tray is None:
        raise SystemExit("!! No encontré la trayectoria con la que se hizo el mapa %s (resultados/corrida_*/ekf.txt)" % a.mapa)
    capa = Inaccesible(nodo)
    nodo.espera(lambda: capa.msg is not None, 5.0)
    print("Lugares inaccesibles: %s" % capa.resumen(), flush=True)
    paradas, L, en_arco = paradas_en_vuelta(base, tray, a.n, capa.en)
    senal = Senal(nodo)
    print("Vuelta del mapeo: %.1f m. %d paradas, %d s cada una. Aviso: %s" % (L, len(paradas), a.pausa, senal.describir()), flush=True)
    for k, c in enumerate(paradas, 1):
        if c:
            print("   parada %-3d (%5.2f, %5.2f) %4.0f°  (+%d alternativas)" % (k, c[0][0], c[0][1], math.degrees(c[0][2]), len(c) - 1), flush=True)
    out = os.path.expanduser("~/carrito_nav/resultados/marcas_%s.csv" % a.mapa)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    desde = max(1, getattr(a, "desde", 1))
    if desde > 1:                                    # seguir una vuelta interrumpida: m1..m(desde-1) ya están en el piso
        print("Sigo desde la parada %d (m1..m%d ya marcadas)" % (desde, desde - 1), flush=True)
    elif os.path.exists(out):
        os.rename(out, out.replace(".csv", "_%s.csv" % time.strftime("%Y%m%d_%H%M%S")))
    limite = min(a.limite, 60.0)
    estado = {"hechas": desde - 1}
    for k in [k for k in puntos if k.startswith("m") and k[1:].isdigit() and int(k[1:]) >= desde]:
        del puntos[k]                                # marcas de un intento anterior desde aquí: se rehacen
    json.dump(puntos, open(ruta_puntos, "w"), indent=1)

    def anotar(f):
        nuevo = not os.path.exists(out)
        with open(out, "a", newline="") as h:
            w = csv.DictWriter(h, fieldnames=COLUMNAS)
            if nuevo:
                w.writeheader()
            w.writerow(f)

    def ir(meta):
        """Como nodo.ir, pero si se cae la navegación espera y reintenta. 'cancelada' (freno) sí detiene todo."""
        for _ in range(12):
            res, dur = nodo.ir(meta, limite)
            if res not in ("sin navegacion", "sin respuesta"):
                return res, dur
            print("   %s: espero 10 s a que vuelva la navegación" % res.upper(), flush=True)
            nodo.espera(lambda: False, 10.0)
        return res, dur

    def ultima():
        q = puntos.get("m%d" % estado["hechas"])
        return q if q is not None else None

    def intentar(cands, etiqueta):
        """Prueba cada pose hasta llegar a una y la marca. True si quedó marcada; None si alguien frenó el carro.
        Nunca marca a menos de 'separacion' m de la marca anterior."""
        u = ultima()
        if u is not None:
            cands = [c for c in cands if math.hypot(c[0] - u[0], c[1] - u[1]) >= a.separacion]
        for n_int, meta in enumerate(cands[:3], 1):
            if n_int > 1:
                print("   intento %d de %s: (%.2f, %.2f)" % (n_int, etiqueta, meta[0], meta[1]), flush=True)
            res, dur = ir(meta)
            nodo.espera(lambda: False, 1.5)              # que termine de frenar
            f = {c: "" for c in COLUMNAS}
            f.update(fecha=time.strftime("%Y-%m-%d %H:%M:%S"), meta_x=round(meta[0], 3), meta_y=round(meta[1], 3),
                     meta_yaw_deg=round(math.degrees(meta[2]), 1), resultado=res, duracion_s=round(dur, 1))
            if res == "llego" and nodo.pose is not None:
                estado["hechas"] += 1
                nombre = "m%d" % estado["hechas"]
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
                anotar(f)
                print("   guardada %s = (%.3f, %.3f, %.0f°)%s" % (nombre, x, y, math.degrees(th),
                      "; el LiDAR la ve a %.1f cm de ahí" % (100 * f["lidar_vs_filtro_m"]) if f["lidar_vs_filtro_m"] != "" else ""), flush=True)
                while time.monotonic() - t_llegada < a.pausa:
                    faltan = a.pausa - (time.monotonic() - t_llegada)
                    print("   ... %2.0f s" % faltan, flush=True)
                    nodo.espera(lambda: False, min(5.0, max(faltan, 0.1)))
                senal.avisar(1)                          # aviso corto: ya me voy
                return True
            anotar(f)
            if res == "cancelada":
                return None
            print("   %s: pruebo otro punto del mismo tramo" % res.upper(), flush=True)
            nodo.espera(lambda: False, 1.0)
        return False

    frenado = False
    u = ultima()
    if desde > 1 and u is not None and nodo.pose is not None and math.hypot(nodo.pose[0] - u[0], nodo.pose[1] - u[1]) > 0.6:
        print("\n[voy primero a m%d (%.2f, %.2f), sin marcar]" % (desde - 1, u[0], u[1]), flush=True)
        res, dur = ir(tuple(u))
        print("   %s en %.0f s" % (res.upper(), dur), flush=True)
        if res == "cancelada":
            frenado = True
    pendientes = []                                  # tramos donde no se pudo: se reponen al final
    for k in range(desde, a.n + 1):
        if frenado or estado["hechas"] >= a.n:
            break
        print("\n[parada %d de %d] siguiente marca: m%d" % (k, a.n, estado["hechas"] + 1), flush=True)
        r = intentar(paradas[k - 1], "la parada %d" % k)
        if r is None:
            frenado = True
            break
        if not r:
            print("   no llegué a ningún punto de este tramo: la marca se repone más adelante", flush=True)
            pendientes.append(k)
    # si faltan marcas, se hacen a medio camino entre paradas (sin regresar mucho)
    if not frenado and estado["hechas"] < a.n:
        extra = [1.0 + (L - 2.0) * k / a.n for k in range(max(desde, 1), a.n)]
        for sk in sorted(extra, key=lambda v: -v):
            if estado["hechas"] >= a.n:
                break
            q = en_arco(sk)
            if q is None:
                continue
            print("\n[repuesto] siguiente marca: m%d" % (estado["hechas"] + 1), flush=True)
            r = intentar([q], "repuesto")
            if r is None:
                frenado = True
                break
    if frenado:
        print("!! Alguien frenó el carro (freno): detengo la vuelta", flush=True)
        nodo.parar()
    else:
        print("\n[regreso a la marca de inicio]", flush=True)
        res, dur = ir((0.0, 0.0, 0.0))
        print("   %s en %.0f s: vuelta terminada." % (res.upper(), dur), flush=True)
    hechas = estado["hechas"]
    print("\n===== %d marcas en total (m1..m%d). Resultados en %s =====" % (hechas, hechas, out), flush=True)
    if hechas:
        print("Para medir: ./carro.sh metas probar %s --mapa %s" % (" ".join("m%d" % k for k in range(1, hechas + 1)), a.mapa), flush=True)


def medir(nodo, a, puntos, nombres):
    """Recorrido de medición: va a cada marca guardada (solo posición, sin exigir orientación) y se detiene para medir
    con cinta del CENTRO DEL EJE TRASERO a la marca del piso. Con --cinta pregunta el error y lo guarda en el CSV; si no,
    espera a.pausa s. No se detiene por fallas (si no puede afinar, se mide donde quedó); solo con el freno."""
    base = os.path.expanduser("~/carrito_nav/mapas/%s" % a.mapa)
    ref = ReferenciaLidar(nodo, base)
    print("Esperando a que el carro esté ubicado...", flush=True)
    t0 = time.monotonic()
    while nodo.pose is None:
        if time.monotonic() - t0 > 300:
            raise SystemExit("!! En 5 minutos el carro no se ubicó (¿navegar corriendo?)")
        nodo.espera(lambda: False, 1.0)
    senal = Senal(nodo)
    print("Ubicado en (%.2f, %.2f). Voy a: %s." % (nodo.pose[0], nodo.pose[1], " ".join(nombres)), flush=True)
    if a.cinta:
        input("Enter para arrancar (aléjense del carro)...")
    else:
        print("Arranco en 10 s: aléjense del carro.", flush=True)
        senal.avisar(1)
        nodo.espera(lambda: False, 10.0)
    out = os.path.expanduser("~/carrito_nav/resultados/medicion_%s.csv" % a.mapa)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cols = ["fecha", "punto", "meta_x", "meta_y", "resultado", "duracion_s", "filtro_x", "filtro_y", "filtro_yaw_deg",
            "error_creido_m", "lidar_x", "lidar_y", "score_lidar", "error_lidar_m", "error_cinta_m"]
    limite = min(a.limite, 60.0)
    hechas, cintas = [], []
    for i, nombre in enumerate(nombres, 1):
        q = puntos[nombre]
        meta = (q[0], q[1], None)
        print("\n[%d/%d] voy a %s (%.2f, %.2f)" % (i, len(nombres), nombre, meta[0], meta[1]), flush=True)
        for intento in (1, 2):
            for _ in range(12):
                res, dur = nodo.ir(meta, limite)
                if res not in ("sin navegacion", "sin respuesta"):
                    break
                print("   %s: espero 10 s a que vuelva la navegación" % res.upper(), flush=True)
                nodo.espera(lambda: False, 10.0)
            if res in ("llego", "cancelada"):
                break
            cerca = nodo.pose is not None and math.hypot(nodo.pose[0] - meta[0], nodo.pose[1] - meta[1]) < 0.5
            if cerca:
                print("   %s, pero quedó a menos de 50 cm: se mide aquí" % res.upper(), flush=True)
                res = "cerca"
                break
            if intento == 1:
                print("   %s: lo intento una vez más" % res.upper(), flush=True)
                nodo.espera(lambda: False, 2.0)
        if res == "cancelada":
            print("!! Alguien frenó el carro (freno): detengo el recorrido", flush=True)
            break
        nodo.espera(lambda: False, 1.5)              # que termine de frenar
        f = {c: "" for c in cols}
        f.update(fecha=time.strftime("%Y-%m-%d %H:%M:%S"), punto=nombre, meta_x=round(meta[0], 3), meta_y=round(meta[1], 3),
                 resultado=res, duracion_s=round(dur, 1))
        if nodo.pose is not None:
            x, y, th = nodo.pose
            f.update(filtro_x=round(x, 3), filtro_y=round(y, 3), filtro_yaw_deg=round(math.degrees(th), 1),
                     error_creido_m=round(math.hypot(x - meta[0], y - meta[1]), 3))
            r = ref.medir(nodo, nodo.pose)
            if r is not None:
                (lx, ly, _), sc = r
                f.update(lidar_x=round(lx, 3), lidar_y=round(ly, 3), score_lidar=round(sc, 3),
                         error_lidar_m=round(math.hypot(lx - meta[0], ly - meta[1]), 3))
        if res in ("llego", "cerca"):
            hechas.append(nombre)
        senal.avisar(2)
        print("   >>> EN %s (%s): MIDAN con cinta del CENTRO DEL EJE TRASERO a la marca %s <<<" % (nombre, res, nombre), flush=True)
        print("   el carro cree que quedó a %s cm; el LiDAR dice %s cm" % (
            "%.1f" % (100 * f["error_creido_m"]) if f["error_creido_m"] != "" else "?",
            "%.1f" % (100 * f["error_lidar_m"]) if f["error_lidar_m"] != "" else "?"), flush=True)
        if a.cinta:
            while True:
                t = input("   Error con cinta para %s, en cm (Enter = no medido): " % nombre).strip().replace(",", ".")
                try:
                    if t:
                        f["error_cinta_m"] = round(float(t) / 100, 4)
                        cintas.append(float(t))
                    break
                except ValueError:
                    print("   no entendí '%s'; escribe solo el número, p. ej. 4.5" % t)
            if cintas:
                print("   guardado. Con cinta van %d marcas: promedio %.1f cm, máximo %.1f cm" % (
                    len(cintas), sum(cintas) / len(cintas), max(cintas)), flush=True)
        else:
            t1 = time.monotonic()
            while time.monotonic() - t1 < a.pausa:
                faltan = a.pausa - (time.monotonic() - t1)
                print("   ... %2.0f s" % faltan, flush=True)
                nodo.espera(lambda: False, min(5.0, max(faltan, 0.1)))
        nuevo = not os.path.exists(out)
        with open(out, "a", newline="") as h:
            w = csv.DictWriter(h, fieldnames=cols)
            if nuevo:
                w.writeheader()
            w.writerow(f)
        senal.avisar(1)
    print("\n===== Medición: llegó a %d de %d marcas (%s). Guardado en %s =====" % (
        len(hechas), len(nombres), " ".join(hechas), out), flush=True)
    if cintas:
        print("Error con cinta: %d marcas, promedio %.1f cm, máximo %.1f cm" % (len(cintas), sum(cintas) / len(cintas), max(cintas)), flush=True)
