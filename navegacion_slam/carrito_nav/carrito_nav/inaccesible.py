"""Lugares inaccesibles que el LiDAR no ve.

El LiDAR mide una rebanada horizontal a ~20 cm del piso: en el mapa quedan los muros, pero de escritorios, mesas y sillas
solo unas patas (o nada), y por una puerta abierta se ve el pasillo como libre. Esta capa junta cuatro fuentes:

  profundidad  la cámara RealSense ve en 3D: lo que esté entre 'z_min' y 'z_max' (la altura del carro) es obstáculo; ver
               el piso en una celda le quita evidencia (así se borran las personas que pasaron).
  muebles      YOLO dice QUÉ es (silla, mesa, sillón...) y la profundidad DÓNDE: se marca la huella del mueble completo,
               aunque el carro quepa entre las patas. A las personas no se les marca (se mueven).
  paredes      paredes virtuales: 2 clics en RViz ("Publish Point"), p.ej. para cerrar una puerta (YOLO no conoce puertas).
  fallas       metas donde el carro no pudo llegar.

Se guarda en una rejilla fija de 40 x 40 m (5 cm) en el marco del mapa, así no depende del recorte del mapa publicado.
"""
import glob
import math
import os
import time

import numpy as np

from .grid import inflate

# clases de COCO (las que conoce YOLO) que el carro debe evitar, y su nombre en el mapa
MUEBLES = {"chair": "silla", "couch": "sillón", "bench": "banca", "bed": "cama", "dining table": "mesa/escritorio",
           "potted plant": "maceta", "suitcase": "maleta", "backpack": "mochila", "refrigerator": "refrigerador",
           "tv": "pantalla", "laptop": "laptop", "toilet": "inodoro", "oven": "horno", "sink": "lavabo"}
FONDO = {"dining table": 1.0, "couch": 0.9, "bed": 1.5, "bench": 0.8}     # qué tan profundo es el objeto (m)
RES, ORIGEN, N = 0.05, -20.0, 800
TOPE = 10.0


def puntos_camara(depth_m, K, paso=6, caja=None, rango=(0.25, 3.0), excluir=()):
    """Puntos 3D (marco óptico: x derecha, y abajo, z adelante) de una imagen de profundidad en metros.
    caja: solo dentro de (x0, y0, x1, y1) en píxeles; excluir: cajas que no se usan (p.ej. personas)."""
    h, w = depth_m.shape
    x0, y0, x1, y1 = (0, 0, w, h) if caja is None else caja
    x0, y0 = max(int(x0), 0), max(int(y0), 0)
    x1, y1 = min(int(x1), w), min(int(y1), h)
    if x1 <= x0 or y1 <= y0:
        return np.zeros((0, 3))
    v, u = np.mgrid[y0:y1:paso, x0:x1:paso]
    d = depth_m[v, u]
    ok = (d > rango[0]) & (d < rango[1])
    for e in excluir:
        ok &= ~((u >= e[0]) & (u < e[2]) & (v >= e[1]) & (v < e[3]))
    u, v, d = u[ok].astype(float), v[ok].astype(float), d[ok]
    fx, fy, cx, cy = K[0], K[4], K[2], K[5]
    return np.column_stack([(u - cx) * d / fx, (v - cy) * d / fy, d])


def a_base(P, T_bc):
    """Puntos de la cámara al marco del carro (base_link). T_bc: 4x4 base_link <- cámara."""
    return P @ T_bc[:3, :3].T + T_bc[:3, 3]


def plano_piso(B, previo=(0.0, 0.0, 0.0)):
    """Plano del piso z = a + b x + c y (marco del carro), ajustado a los puntos bajos. Corrige si la cámara está un poco
    más inclinada o alta de lo que dice el TF. Si no hay suficiente piso a la vista, devuelve el previo."""
    a, b, c = previo
    cerca = np.hypot(B[:, 0], B[:, 1]) < 2.5
    for tol in (0.10, 0.04, 0.025):
        r = B[:, 2] - (a + b * B[:, 0] + c * B[:, 1])
        s = cerca & (np.abs(r) < tol)
        if s.sum() < 150:
            return previo
        A = np.column_stack([np.ones(s.sum()), B[s, 0], B[s, 1]])
        a, b, c = np.linalg.lstsq(A, B[s, 2], rcond=None)[0]
    if abs(a) > 0.10 or abs(b) > 0.12 or abs(c) > 0.12:
        return previo
    return float(a), float(b), float(c)


def a_mapa(B, pose, piso=(0.0, 0.0, 0.0)):
    """Puntos del carro al marco del mapa; z pasa a ser la altura sobre el piso."""
    c, s = math.cos(pose[2]), math.sin(pose[2])
    h = B[:, 2] - (piso[0] + piso[1] * B[:, 0] + piso[2] * B[:, 1])
    return np.column_stack([pose[0] + c * B[:, 0] - s * B[:, 1], pose[1] + s * B[:, 0] + c * B[:, 1], h])


def mueble_en_mapa(P, T_bc, pose, piso, fondo, z_min=0.05):
    """Puntos de la caja de YOLO -> puntos del mueble en el mapa: sin el piso y sin lo que está detrás del mueble
    (la pared de atrás): se queda con lo que está a 'fondo' m o menos de lo más cercano."""
    xyz = a_mapa(a_base(P, T_bc), pose, piso)
    alto = xyz[:, 2] > z_min
    if alto.sum() < 8:
        return xyz[:0]
    d = P[alto, 2]
    return xyz[alto][d <= np.percentile(d, 15) + fondo]


def T_optica(x, y, z, roll, pitch, yaw):
    """4x4 base_link <- frame óptico, para una cámara en (x, y, z) con esa orientación de camera_link."""
    def R(eje, a):
        c, s = math.cos(a), math.sin(a)
        if eje == "x":
            return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
        if eje == "y":
            return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    T = np.eye(4)
    T[:3, :3] = R("z", yaw) @ R("y", pitch) @ R("x", roll) @ R("z", -math.pi / 2) @ R("x", -math.pi / 2)
    T[:3, 3] = (x, y, z)
    return T


class Capa:
    def __init__(self):
        self.geo = np.zeros((N, N), np.float32)     # evidencia de algo a la altura del carro (profundidad)
        self.mue = np.zeros((N, N), np.float32)     # evidencia de mueble (YOLO + profundidad)
        self.paredes = []                           # [x0, y0, x1, y1]
        self.fallas = []                            # [x, y]
        self.objetos = []                           # [clase, x, y, veces]
        self.cambio = 0

    @staticmethod
    def celdas(xy):
        i = np.floor((np.asarray(xy, dtype=float) - ORIGEN) / RES).astype(np.int64)
        ok = (i[:, 0] >= 0) & (i[:, 0] < N) & (i[:, 1] >= 0) & (i[:, 1] < N)
        return np.unique(i[ok][:, 1] * N + i[ok][:, 0])      # índice plano (fila = y)

    def sumar_profundidad(self, xyz, z_min=0.07, z_max=0.40, z_piso=0.03):
        """Una imagen de profundidad ya en el mapa: +1 donde hay algo a la altura del carro, -0.5 donde se ve el piso."""
        obst = self.celdas(xyz[(xyz[:, 2] > z_min) & (xyz[:, 2] < z_max), :2])
        piso = np.setdiff1d(self.celdas(xyz[np.abs(xyz[:, 2]) < z_piso, :2]), obst)
        g = self.geo.reshape(-1)
        g[obst] = np.minimum(g[obst] + 1.0, TOPE)
        g[piso] = np.maximum(g[piso] - 0.5, 0.0)
        self.cambio += 1
        return len(obst)

    def sumar_mueble(self, clase, xyz, z_min=0.05, z_max=1.3):
        """Puntos de un mueble detectado por YOLO, ya en el mapa. Devuelve (x, y) del mueble o None."""
        p = xyz[(xyz[:, 2] > z_min) & (xyz[:, 2] < z_max)]
        if len(p) < 6:
            return None
        c = self.celdas(p[:, :2])
        m = self.mue.reshape(-1)
        m[c] = np.minimum(m[c] + 1.0, TOPE)
        x, y = float(np.median(p[:, 0])), float(np.median(p[:, 1]))
        for o in self.objetos:
            if o[0] == clase and math.hypot(o[1] - x, o[2] - y) < 0.6:
                o[1], o[2], o[3] = (o[1] * o[3] + x) / (o[3] + 1), (o[2] * o[3] + y) / (o[3] + 1), o[3] + 1
                break
        else:
            self.objetos.append([clase, x, y, 1])
        self.cambio += 1
        return x, y

    def pared(self, a, b):
        self.paredes.append([float(a[0]), float(a[1]), float(b[0]), float(b[1])])
        self.cambio += 1

    def falla(self, x, y):
        self.fallas.append([float(x), float(y)])
        self.cambio += 1

    def limpiar_huella(self, xy, radio=0.25):
        """Donde estuvo el carro no hay mueble: borra la capa en un disco de 'radio' (el tamaño del carro) en cada (x, y).
        También olvida los muebles con nombre cuyo centro cae ahí (casi siempre una persona junto al carro)."""
        xy = np.atleast_2d(np.asarray(xy, dtype=float))[:, :2]
        if not len(xy):
            return 0
        r = int(math.ceil(radio / RES))
        dy, dx = np.mgrid[-r:r + 1, -r:r + 1]
        k = (dx ** 2 + dy ** 2) * RES ** 2 <= radio ** 2
        c = self.celdas((xy[:, None, :] + RES * np.column_stack([dx[k], dy[k]])[None]).reshape(-1, 2))
        g, m = self.geo.reshape(-1), self.mue.reshape(-1)
        n = int(np.count_nonzero((g[c] > 0) | (m[c] > 0)))
        g[c] = np.minimum(g[c], 0.0)
        m[c] = np.minimum(m[c], 0.0)
        if self.objetos:
            self.objetos = [o for o in self.objetos if np.min(np.hypot(xy[:, 0] - o[1], xy[:, 1] - o[2])) > radio]
        if n:
            self.cambio += 1
        return n

    def borrar(self):
        self.__init__()
        self.cambio = 1

    def mascara(self, umbral_geo=3.0, umbral_mue=2.0, radio_falla=0.25):
        """Rejilla N x N (fila = y) con True donde no se debe ir."""
        m = (self.geo >= umbral_geo) | (self.mue >= umbral_mue)
        m = m | inflate(m, 1) if m.any() else m       # cierra huecos de 5 cm entre puntos
        for x0, y0, x1, y1 in self.paredes:
            k = max(2, int(math.hypot(x1 - x0, y1 - y0) / (RES / 2)))
            t = np.linspace(0, 1, k)[:, None]
            m.reshape(-1)[self.celdas(np.array([x0, y0]) + t * np.array([x1 - x0, y1 - y0]))] = True
        if self.fallas:
            f = np.zeros_like(m)
            f.reshape(-1)[self.celdas(np.array(self.fallas))] = True
            m |= inflate(f, int(math.ceil(radio_falla / RES)))
        return m

    def objetos_vistos(self, minimo=2):
        return [o for o in self.objetos if o[3] >= minimo]

    def guardar(self, ruta):
        np.savez_compressed(ruta, geo=self.geo, mue=self.mue, paredes=np.array(self.paredes, float).reshape(-1, 4),
                            fallas=np.array(self.fallas, float).reshape(-1, 2),
                            obj_clase=np.array([o[0] for o in self.objetos], dtype="U32"),
                            obj_xyn=np.array([o[1:] for o in self.objetos], float).reshape(-1, 3))

    def cargar(self, ruta):
        d = np.load(ruta)
        self.geo, self.mue = d["geo"].astype(np.float32), d["mue"].astype(np.float32)
        self.paredes, self.fallas = d["paredes"].tolist(), d["fallas"].tolist()
        self.objetos = [[str(c), float(x), float(y), int(n)] for c, (x, y, n) in zip(d["obj_clase"], d["obj_xyn"])]
        return self


def en_rejilla(mascara_global, shape, origin, res):
    """La máscara global (N x N, 5 cm) muestreada en los centros de otra rejilla (ny, nx) con ese origen y resolución."""
    ny, nx = shape
    gx = np.floor((origin[0] + (np.arange(nx) + 0.5) * res - ORIGEN) / RES).astype(np.int64)
    gy = np.floor((origin[1] + (np.arange(ny) + 0.5) * res - ORIGEN) / RES).astype(np.int64)
    okx, oky = (gx >= 0) & (gx < N), (gy >= 0) & (gy < N)
    out = np.zeros(shape, dtype=bool)
    out[np.ix_(oky, okx)] = mascara_global[np.ix_(gy[oky], gx[okx])]
    return out


def de_occupancy(msg):
    """Máscara (ny, nx), origen y resolución de un OccupancyGrid de /nav/inaccesible."""
    a = np.array(msg.data, dtype=np.int16).reshape(msg.info.height, msg.info.width) >= 50
    return a, (msg.info.origin.position.x, msg.info.origin.position.y), msg.info.resolution


def muestrear(mask, origin, res, shape_dest, origin_dest, res_dest):
    """Como en_rejilla, pero desde una máscara cualquiera (p.ej. la de /nav/inaccesible) a otra rejilla."""
    ny, nx = shape_dest
    gx = np.floor((origin_dest[0] + (np.arange(nx) + 0.5) * res_dest - origin[0]) / res).astype(np.int64)
    gy = np.floor((origin_dest[1] + (np.arange(ny) + 0.5) * res_dest - origin[1]) / res).astype(np.int64)
    okx, oky = (gx >= 0) & (gx < mask.shape[1]), (gy >= 0) & (gy < mask.shape[0])
    out = np.zeros(shape_dest, dtype=bool)
    out[np.ix_(oky, okx)] = mask[np.ix_(gy[oky], gx[okx])]
    return out


def transformar(capa, dx, dy, dth):
    """La capa de otro mapeo, llevada a este mapa: p_aquí = R(dth) p_allá + (dx, dy) (p.ej. de alinear los mapas del
    LiDAR con ScanMatcher). Sirve para usar los muebles reconocidos al mapear con un mapa de ORB-SLAM3 que sí quedó bien."""
    c, s = math.cos(dth), math.sin(dth)
    centros = ORIGEN + (np.arange(N) + 0.5) * RES
    X, Y = np.meshgrid(centros, centros)                       # destino (fila = y)
    xs, ys = c * (X - dx) + s * (Y - dy), -s * (X - dx) + c * (Y - dy)
    ix, iy = np.floor((xs - ORIGEN) / RES).astype(np.int64), np.floor((ys - ORIGEN) / RES).astype(np.int64)
    ok = (ix >= 0) & (ix < N) & (iy >= 0) & (iy < N)
    nueva = Capa()
    for k in ("geo", "mue"):
        a = getattr(capa, k)
        b = np.zeros_like(a)
        b[ok] = a[iy[ok], ix[ok]]
        setattr(nueva, k, b)
    f = lambda x, y: (dx + c * x - s * y, dy + s * x + c * y)
    nueva.objetos = [[o[0], *f(o[1], o[2]), o[3]] for o in capa.objetos]
    nueva.paredes = [[*f(w[0], w[1]), *f(w[2], w[3])] for w in capa.paredes]
    nueva.fallas = [list(f(*p)) for p in capa.fallas]
    nueva.cambio = 1
    return nueva


def unir(a, b):
    """Las dos capas juntas (lo marcado en cualquiera; los muebles iguales y cercanos se cuentan como uno)."""
    u = Capa()
    u.geo, u.mue = np.maximum(a.geo, b.geo), np.maximum(a.mue, b.mue)
    u.paredes, u.fallas = a.paredes + b.paredes, a.fallas + b.fallas
    for o in a.objetos + b.objetos:
        for q in u.objetos:
            if q[0] == o[0] and math.hypot(q[1] - o[1], q[2] - o[2]) < 0.6:
                q[1], q[2], q[3] = (q[1] * q[3] + o[1] * o[3]) / (q[3] + o[3]), (q[2] * q[3] + o[2] * o[3]) / (q[3] + o[3]), q[3] + o[3]
                break
        else:
            u.objetos.append(list(o))
    u.cambio = 1
    return u


def trayectoria_de_mapeo(mapa, carpeta="~/carrito_nav"):
    """(N, 3) x, y, yaw del carro al hacer el mapa: la corrida que empezó antes de guardarlo (a menos de 1 h). None si no."""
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
        a = np.loadtxt(mejor[1], ndmin=2)
    except ValueError:
        return None
    if len(a) < 10 or a.shape[1] < 3:
        return None
    if a.shape[1] >= 8:          # formato TUM: t x y z qx qy qz qw
        qx, qy, qz, qw = a[:, 4], a[:, 5], a[:, 6], a[:, 7]
        yaw = np.arctan2(2 * (qw * qz + qx * qy), 1 - 2 * (qy * qy + qz * qz))
    elif a.shape[1] >= 4:
        yaw = a[:, 3]
    else:
        yaw = np.zeros(len(a))
    return np.column_stack([a[:, 1:3], yaw])


def puntos_huella(tray, adelante=0.12):
    """Centro del cuerpo del carro (el punto de la trayectoria es el eje trasero)."""
    return np.column_stack([tray[:, 0] + adelante * np.cos(tray[:, 2]), tray[:, 1] + adelante * np.sin(tray[:, 2])])
