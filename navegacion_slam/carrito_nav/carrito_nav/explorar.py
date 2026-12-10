"""Exploración por fronteras (Yamauchi, 1997) sobre la rejilla de ocupación: funciones sin ROS.

Frontera = celda libre y conocida que toca una celda desconocida. Las fronteras se agrupan (8-vecinos); cada grupo da
una meta de aproximación: una celda navegable (como la ve el planificador: lejos de obstáculos y de lo desconocido por
el radio del carro) cerca del grupo, alcanzable desde el carro por el espacio libre conocido. Las metas se puntúan por
lo que prometen descubrir (largo de la frontera), lo que cuesta llegar (camino por la rejilla, no línea recta) y el
giro que exige (el carro no gira en su lugar: una meta atrás cuesta una vuelta en tres tiempos).
"""
import math
from collections import deque
from dataclasses import dataclass

import numpy as np

from .grid import inflate

N8 = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))


@dataclass
class Candidata:
    meta: tuple            # (x, y) en el marco del mapa
    celdas: int            # celdas de frontera del grupo
    largo_m: float         # largo aproximado de la frontera
    centro: tuple          # centro del grupo (x, y)
    distancia_m: float     # camino por la rejilla desde el carro
    giro_rad: float        # cuánto tiene que girar el carro para ir hacia la meta
    puntaje: float = 0.0


def clases(occ, libre_max=50, ocupado_min=55):
    """De un OccupancyGrid (-1 desconocido, 0..100) a máscaras libre / ocupado / desconocido.
    Libre = más probable libre que ocupado: una celda vista una o dos veces queda en ~30-40 (no en 0)."""
    occ = np.asarray(occ)
    desconocido = occ < 0
    ocupado = occ >= ocupado_min
    libre = (occ >= 0) & (occ < libre_max)
    return libre, ocupado, desconocido


def _vecino(mask):
    """True donde algún 8-vecino es True (sin envolver los bordes)."""
    out = np.zeros_like(mask)
    ny, nx = mask.shape
    for dy, dx in N8:
        ty0, ty1 = max(0, -dy), ny - max(0, dy)
        tx0, tx1 = max(0, -dx), nx - max(0, dx)
        out[ty0:ty1, tx0:tx1] |= mask[ty0 + dy:ty1 + dy, tx0 + dx:tx1 + dx]
    return out


def fronteras(libre, desconocido):
    """Celdas libres que tocan lo desconocido."""
    return libre & _vecino(desconocido)


def desconocido_util(libre, ocupado, desconocido, min_celdas):
    """Lo desconocido que de verdad falta explorar:
      - sin rendijas entre rayos (celdas desconocidas con 4 o más vecinos libres: lejos, los rayos se separan),
      - sin lo que está pegado a paredes (detrás de una pared vista de lado quedan huecos que no llevan a ningún lado),
      - solo pedazos grandes (desconocido_grande)."""
    n = np.zeros(libre.shape, dtype=np.int8)
    ny, nx = libre.shape
    for dy, dx in N8:
        ty0, ty1 = max(0, -dy), ny - max(0, dy)
        tx0, tx1 = max(0, -dx), nx - max(0, dx)
        n[ty0:ty1, tx0:tx1] += libre[ty0 + dy:ty1 + dy, tx0 + dx:tx1 + dx]
    d = desconocido & (n < 4) & ~inflate(ocupado, 2)
    return desconocido_grande(d, min_celdas)


def desconocido_grande(desconocido, min_celdas):
    """Solo los pedazos de desconocido que valen la pena: los de al menos min_celdas o los que tocan la orilla del mapa
    (lo que falta por recorrer). Quita huecos encerrados como el que queda bajo el propio carro (el LiDAR mide desde
    15 cm) o la sombra de una pata de silla; si no, el explorador avanza a pasitos hacia ellos."""
    out = np.zeros_like(desconocido)
    ny, nx = desconocido.shape
    for g in agrupar(desconocido):
        orilla = (g[:, 0].min() == 0) or (g[:, 1].min() == 0) or (g[:, 0].max() == ny - 1) or (g[:, 1].max() == nx - 1)
        if orilla or len(g) >= min_celdas:
            out[g[:, 0], g[:, 1]] = True
    return out


def agrupar(mask, min_celdas=1):
    """Componentes 8-conexas de mask: lista de arreglos (k, 2) con (fila, columna)."""
    ny, nx = mask.shape
    visto = np.zeros_like(mask, dtype=bool)
    grupos = []
    for y0, x0 in zip(*np.nonzero(mask)):
        if visto[y0, x0]:
            continue
        visto[y0, x0] = True
        cola, celdas = deque([(y0, x0)]), []
        while cola:
            y, x = cola.popleft()
            celdas.append((y, x))
            for dy, dx in N8:
                v, u = y + dy, x + dx
                if 0 <= v < ny and 0 <= u < nx and mask[v, u] and not visto[v, u]:
                    visto[v, u] = True
                    cola.append((v, u))
        if len(celdas) >= min_celdas:
            grupos.append(np.array(celdas))
    return grupos


def distancias(navegable, inicio):
    """Distancia por la rejilla (m en celdas; diagonal = sqrt 2) desde la celda inicio a cada celda navegable.
    Dijkstra con cubetas en una cuadrícula: suficiente para mapas de unos cientos de celdas por lado."""
    import heapq
    ny, nx = navegable.shape
    d = np.full((ny, nx), np.inf)
    y0, x0 = inicio
    if not (0 <= y0 < ny and 0 <= x0 < nx) or not navegable[y0, x0]:
        return d
    d[y0, x0] = 0.0
    h = [(0.0, y0, x0)]
    paso = [(dy, dx, math.hypot(dy, dx)) for dy, dx in N8]
    while h:
        dist, y, x = heapq.heappop(h)
        if dist > d[y, x]:
            continue
        for dy, dx, c in paso:
            v, u = y + dy, x + dx
            if 0 <= v < ny and 0 <= u < nx and navegable[v, u]:
                nd = dist + c
                if nd < d[v, u]:
                    d[v, u] = nd
                    heapq.heappush(h, (nd, v, u))
    return d


def celda_navegable_cercana(navegable, celda, radio):
    """La celda navegable más cercana a celda (en línea recta) dentro de radio celdas, o None."""
    y0, x0 = celda
    ny, nx = navegable.shape
    ys, xs = slice(max(0, y0 - radio), min(ny, y0 + radio + 1)), slice(max(0, x0 - radio), min(nx, x0 + radio + 1))
    v, u = np.nonzero(navegable[ys, xs])
    if v.size == 0:
        return None
    v, u = v + ys.start, u + xs.start
    k = int(np.argmin((v - y0) ** 2 + (u - x0) ** 2))
    return (int(v[k]), int(u[k])) if (v[k] - y0) ** 2 + (u[k] - x0) ** 2 <= radio * radio else None


def candidatas(occ, origen, res, pose, radio_carro=0.20, prohibido=None, vetadas=(), min_largo=0.4,
               acercamiento=0.6, min_dist=0.8, peso_largo=1.0, tope_largo=3.0, peso_giro=1.0, max_dist=None,
               min_desconocido=0.3, radio_propio=0.6, peso_camino=0.2, limite=None):
    """Metas de exploración ordenadas de mejor a peor.

    occ: rejilla int (-1..100); origen: (x, y) de la celda [0, 0]; res: m por celda; pose: (x, y, yaw) del carro.
    prohibido: máscara opcional de lugares inaccesibles (muebles, paredes virtuales) en la misma rejilla.
    vetadas: [(x, y, radio)] metas que ya fallaron.
    min_desconocido: m² mínimos de un hueco desconocido encerrado para que cuente; radio_propio: alrededor del carro no
    hay fronteras (lo que no se ve está bajo el propio carro).
    limite: (x, y, radio) opcional: no se eligen metas más lejos que radio de (x, y) (p. ej. no salir del laboratorio).
    Devuelve (lista de Candidata, info) con info = dict de máscaras útiles para dibujar y depurar.
    """
    libre, ocupado, desconocido = clases(occ)
    obst = ocupado | desconocido
    if prohibido is not None:
        obst = obst | prohibido
    navegable = ~inflate(obst, int(math.ceil(radio_carro / res)))
    fr = fronteras(libre, desconocido_util(libre, ocupado, desconocido, int(min_desconocido / (res * res))))
    if prohibido is not None:
        fr &= ~prohibido
    yy, xx = np.ogrid[:occ.shape[0], :occ.shape[1]]
    cx, cy = (pose[0] - origen[0]) / res - 0.5, (pose[1] - origen[1]) / res - 0.5
    fr &= (xx - cx) ** 2 + (yy - cy) ** 2 > (radio_propio / res) ** 2
    grupos = agrupar(fr, min_celdas=max(1, int(min_largo / res)))
    ny, nx = occ.shape
    cel = lambda x, y: (int((y - origen[1]) / res), int((x - origen[0]) / res))  # noqa: E731
    xy = lambda c: (origen[0] + (c[1] + 0.5) * res, origen[1] + (c[0] + 0.5) * res)  # noqa: E731
    inicio = cel(pose[0], pose[1])
    if not (0 <= inicio[0] < ny and 0 <= inicio[1] < nx) or not navegable[inicio]:
        # junto a una pared el carro queda dentro del margen inflado: arranca desde lo navegable más cercano
        cerca = celda_navegable_cercana(navegable, inicio, int(0.6 / res))
        inicio = cerca if cerca is not None else inicio
    dist = distancias(navegable, inicio) * res
    info = {"navegable": navegable, "fronteras": fr, "grupos": grupos, "dist": dist, "inicio": inicio}
    r_ac = int(math.ceil(acercamiento / res))
    out = []
    for g in grupos:
        # celdas navegables y alcanzables a menos de 'acercamiento' de la frontera (en una ventana alrededor del grupo)
        y0, x0 = max(0, g[:, 0].min() - r_ac), max(0, g[:, 1].min() - r_ac)
        y1, x1 = min(ny, g[:, 0].max() + r_ac + 1), min(nx, g[:, 1].max() + r_ac + 1)
        m = np.zeros((y1 - y0, x1 - x0), dtype=bool)
        m[g[:, 0] - y0, g[:, 1] - x0] = True
        cerca = inflate(m, r_ac) & np.isfinite(dist[y0:y1, x0:x1])
        if not cerca.any():
            continue
        v, u = np.nonzero(cerca)
        v, u = v + y0, u + x0
        # hacia el centro de la frontera (si es la sombra de una puerta, el centro queda dentro del otro cuarto: el carro
        # cruza la puerta en vez de arrimarse a pasitos), sin quedar encima del carro (no descubriría nada nuevo)
        dd = dist[v, u]
        lejos = dd >= min_dist
        if not lejos.any():
            continue
        v, u, dd = v[lejos], u[lejos], dd[lejos]
        gy, gx = g.mean(axis=0)
        costo = np.hypot(v - gy, u - gx) * res + peso_camino * dd
        orden = np.argsort(costo)
        k = None
        for i in orden[:400]:
            q = xy((v[i], u[i]))
            if not any(math.hypot(q[0] - a, q[1] - b) < r for a, b, r in vetadas):
                k = int(i)
                break
        if k is None:
            continue
        meta = xy((v[k], u[k]))
        if max_dist is not None and dd[k] > max_dist:
            continue
        if limite is not None and math.hypot(meta[0] - limite[0], meta[1] - limite[1]) > limite[2]:
            continue
        cy, cx = g.mean(axis=0)
        centro = xy((cy, cx))
        giro = abs(math.remainder(math.atan2(meta[1] - pose[1], meta[0] - pose[0]) - pose[2], math.tau))
        largo = len(g) * res
        c = Candidata(meta=meta, celdas=len(g), largo_m=largo, centro=centro, distancia_m=float(dd[k]), giro_rad=giro)
        c.puntaje = peso_largo * min(largo, tope_largo) - c.distancia_m - peso_giro * giro / math.pi
        out.append(c)
    out.sort(key=lambda c: -c.puntaje)
    return out, info


def sigue_siendo_frontera(info, meta, origen, res, radio=0.8):
    """True si todavía hay frontera a menos de radio m de la meta (si no, ya se descubrió lo que había ahí)."""
    fr = info["fronteras"]
    y, x = int((meta[1] - origen[1]) / res), int((meta[0] - origen[0]) / res)
    r = int(math.ceil(radio / res))
    ys, xs = slice(max(0, y - r), y + r + 1), slice(max(0, x - r), x + r + 1)
    return bool(fr[ys, xs].any())


def area_conocida(occ, res):
    """m² libres y m² ocupados conocidos."""
    libre, ocupado, _ = clases(occ)
    return float(libre.sum() * res * res), float(ocupado.sum() * res * res)
