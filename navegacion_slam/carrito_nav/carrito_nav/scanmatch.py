"""Compara un escaneo del LiDAR con la rejilla (sin scipy, para que corra igual en el carro).

Con la rejilla se arma un campo de distancias: cuánto falta de cada celda al obstáculo más cercano.
  score(pose)  0..1  qué tan bien caen los puntos del LiDAR sobre las paredes del mapa en esa pose
  match(pose)        ajusta la pose (Gauss-Newton) para que los puntos caigan sobre las paredes, y da su
                     covarianza: en un pasillo liso, la dirección que el LiDAR no puede medir sale con error grande.
"""
import math

import numpy as np

from .geom import wrap


def distance_field(occ, res, max_dist=0.6):
    """Distancia (m) al obstáculo más cercano, recortada a max_dist. Aproximación por dilataciones."""
    d = np.where(occ, 0.0, max_dist).astype(np.float32)
    steps = ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
             (1, 1, math.sqrt(2)), (1, -1, math.sqrt(2)), (-1, 1, math.sqrt(2)), (-1, -1, math.sqrt(2)))
    ny, nx = d.shape
    for _ in range(int(math.ceil(max_dist / res))):
        prev = d
        d = prev.copy()
        for dy, dx, w in steps:
            a = (slice(max(dy, 0), ny + min(dy, 0)), slice(max(dx, 0), nx + min(dx, 0)))
            b = (slice(max(-dy, 0), ny + min(-dy, 0)), slice(max(-dx, 0), nx + min(-dx, 0)))
            np.minimum(d[a], prev[b] + w * res, out=d[a])
        if np.array_equal(d, prev):
            break
    return d


def scan_points(ranges, angle_min, angle_inc, range_min, range_max, sensor, max_range=6.0):
    """Puntos del LiDAR (x, y) en base_link. sensor = (x, y, yaw) del LiDAR en base_link."""
    r = np.asarray(ranges, dtype=float)
    a = angle_min + angle_inc * np.arange(r.size) + sensor[2]
    ok = np.isfinite(r) & (r > range_min) & (r < min(range_max, max_range))
    return np.column_stack([sensor[0] + r[ok] * np.cos(a[ok]), sensor[1] + r[ok] * np.sin(a[ok])])


class ScanMatcher:
    def __init__(self, occ, resolution, origin, max_dist=0.6, sigma=0.08):
        """occ: [ny, nx] bool, True = ocupado."""
        self.res, self.origin = float(resolution), (float(origin[0]), float(origin[1]))
        self.max_dist, self.sigma = max_dist, sigma
        ys, xs = np.nonzero(occ)
        self.empty = xs.size < 20
        if self.empty:
            return
        # solo la parte con paredes (más un margen): la rejilla de 40 x 40 m está casi toda vacía
        m = int(max_dist / self.res) + 2
        y0, x0 = max(ys.min() - m, 0), max(xs.min() - m, 0)
        sub = occ[y0:ys.max() + m + 1, x0:xs.max() + m + 1]
        self.origin = (self.origin[0] + x0 * self.res, self.origin[1] + y0 * self.res)
        self.d = distance_field(sub, self.res, max_dist)
        self.gy, self.gx = np.gradient(self.d, self.res)

    def _lookup(self, wx, wy):
        """Distancia y gradiente interpolados; fuera de la rejilla: max_dist y gradiente 0."""
        fx = (wx - self.origin[0]) / self.res - 0.5
        fy = (wy - self.origin[1]) / self.res - 0.5
        ny, nx = self.d.shape
        ok = (fx >= 0) & (fx < nx - 1) & (fy >= 0) & (fy < ny - 1)
        d, gx, gy = np.full(wx.shape, self.max_dist), np.zeros(wx.shape), np.zeros(wx.shape)
        ix, iy = np.floor(fx[ok]).astype(int), np.floor(fy[ok]).astype(int)
        u, v = fx[ok] - ix, fy[ok] - iy
        for tab, out in ((self.d, d), (self.gx, gx), (self.gy, gy)):
            out[ok] = ((1 - u) * (1 - v) * tab[iy, ix] + u * (1 - v) * tab[iy, ix + 1]
                       + (1 - u) * v * tab[iy + 1, ix] + u * v * tab[iy + 1, ix + 1])
        return d, gx, gy

    @staticmethod
    def _transform(pose, pts):
        c, s = math.cos(pose[2]), math.sin(pose[2])
        rx, ry = c * pts[:, 0] - s * pts[:, 1], s * pts[:, 0] + c * pts[:, 1]
        return rx, ry

    def score(self, pose, pts):
        if self.empty or len(pts) == 0:
            return 0.0
        rx, ry = self._transform(pose, pts)
        d, _, _ = self._lookup(pose[0] + rx, pose[1] + ry)
        return float(np.mean(np.exp(-0.5 * (d / self.sigma) ** 2)))

    def match(self, pose, pts, iterations=12):
        """Devuelve (pose ajustada, covarianza 3x3, score) o None si no hay con qué comparar."""
        if self.empty or len(pts) < 40:
            return None
        p = np.array(pose, dtype=float)
        H = None
        for _ in range(iterations):
            rx, ry = self._transform(p, pts)
            d, gx, gy = self._lookup(p[0] + rx, p[1] + ry)
            # los puntos que no están en el mapa (una persona, una caja nueva) casi no pesan
            w = np.where(d < 0.95 * self.max_dist, 1.0 / (1.0 + (d / self.sigma) ** 2) ** 2, 0.0)
            J = np.column_stack([gx, gy, -gx * ry + gy * rx])
            H = J.T @ (w[:, None] * J)
            b = -J.T @ (w * d)
            step = np.linalg.solve(H + np.diag([1e-3, 1e-3, 1e-3]), b)
            step = np.clip(step, [-0.1, -0.1, -0.1], [0.1, 0.1, 0.1])
            p += step
            if abs(step[0]) + abs(step[1]) + abs(step[2]) < 1e-4:
                break
        p[2] = wrap(p[2])
        # los errores de puntos vecinos se parecen: se cuentan como ~1/6 de puntos independientes
        cov = np.linalg.inv(H / (6.0 * self.sigma ** 2 / 4.0) + np.eye(3) * 1e-3)
        return p, cov, self.score(p, pts)
