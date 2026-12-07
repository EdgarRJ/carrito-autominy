"""Zona recorrida al mapear: por donde el carro de verdad pasó.

El LiDAR ve una rebanada horizontal a unos 20 cm del piso. De mesas, escritorios y sillas solo ve las patas, y por
una puerta abierta ve el pasillo: en el mapa todo eso queda "libre" aunque el carro no deba ir ahí. Lo que sí se sabe
transitable es por donde el carro pasó al mapear. Las metas automáticas y las rutas se limitan a esa zona, ensanchada.

La trayectoria se toma de la corrida que hizo el mapa (la última que empezó antes de guardarlo) y se guarda junto al
mapa como <mapa>_recorrido.txt. Si no se encuentra, no se limita nada (como antes).
"""
import glob
import math
import os
import time

import numpy as np

from .grid import inflate


def trayectoria_de_mapeo(mapa, carpeta="~/carrito_nav"):
    """(N, 2) con x, y del carro al mapear, en el marco del mapa; None si no se sabe."""
    base = os.path.expanduser(carpeta)
    guardada = os.path.join(base, "mapas", mapa + "_recorrido.txt")
    if os.path.exists(guardada):
        return np.loadtxt(guardada, ndmin=2)[:, :2]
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
        if t0 <= t_mapa and os.path.exists(e) and os.path.getsize(e) > 0:
            mejor = (t0, e)
    if mejor is None or t_mapa - mejor[0] > 3600:
        return None
    try:
        xy = np.loadtxt(mejor[1], ndmin=2)[:, 1:3]
    except ValueError:
        return None
    if len(xy) < 10:
        return None
    try:
        np.savetxt(guardada, xy[::5], fmt="%.3f", header="recorrido al mapear %s (de %s)" % (mapa, mejor[1]))
    except OSError:
        pass
    return xy


def mascara(xy, shape, origin, res, radio):
    """Celdas a 'radio' m o menos de la trayectoria, en una rejilla (ny, nx) con ese origen y resolución."""
    m = np.zeros(shape, dtype=bool)
    ix = np.floor((xy[:, 0] - origin[0]) / res).astype(np.int64)
    iy = np.floor((xy[:, 1] - origin[1]) / res).astype(np.int64)
    ok = (ix >= 0) & (ix < shape[1]) & (iy >= 0) & (iy < shape[0])
    m[iy[ok], ix[ok]] = True
    return inflate(m, int(math.ceil(radio / res)))


def largo(xy):
    return float(np.hypot(*np.diff(xy, axis=0).T).sum()) if xy is not None and len(xy) > 1 else 0.0
