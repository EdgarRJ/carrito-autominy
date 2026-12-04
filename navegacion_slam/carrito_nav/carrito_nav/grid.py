"""Rejilla de ocupación 2D (log-odds) construida con el LiDAR y la pose filtrada.

La matriz es [fila = y, columna = x], con el origen (esquina inferior izquierda) en `origin`,
igual que nav_msgs/OccupancyGrid. Se guarda en formato map_server (.pgm + .yaml) y además en .npy
(log-odds exactos) para poder seguir actualizándola.
"""
import math
import os

import numpy as np

L_FREE = -0.40
L_OCC = 0.85
L_MIN, L_MAX = -4.0, 4.0


class GridMap:
    clear_no_echo = False  # True: un rayo sin eco marca libre hasta max_range

    def __init__(self, resolution=0.05, size_m=40.0, origin=None):
        self.res = float(resolution)
        n = int(round(size_m / self.res))
        self.logodds = np.zeros((n, n), dtype=np.float32)
        self.touched = np.zeros((n, n), dtype=bool)
        self.origin = np.array(origin if origin is not None else (-size_m / 2.0, -size_m / 2.0), dtype=float)

    @property
    def shape(self):
        return self.logodds.shape  # (ny, nx)

    def world_to_cell(self, xs, ys):
        ix = np.floor((np.asarray(xs) - self.origin[0]) / self.res).astype(np.int64)
        iy = np.floor((np.asarray(ys) - self.origin[1]) / self.res).astype(np.int64)
        ny, nx = self.shape
        ok = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny)
        return ix, iy, ok

    def cell_center(self, ix, iy):
        return self.origin[0] + (np.asarray(ix) + 0.5) * self.res, self.origin[1] + (np.asarray(iy) + 0.5) * self.res

    def integrate_scan(self, pose, sensor, ranges, angle_min, angle_inc, range_min, range_max, max_range=6.0):
        """pose = (x, y, yaw) de base_link en el mapa; sensor = (x, y, yaw) del LiDAR en base_link."""
        r = np.asarray(ranges, dtype=np.float64)
        ang = angle_min + angle_inc * np.arange(r.size)
        valid = np.isfinite(r) & (r > range_min)
        # Sin eco (inf / > range_max): por defecto no se usa. Puede ser espacio vacío, pero también vidrio o una
        # superficie negra; liberar esos rayos abría huecos a través de los muebles.
        no_echo = ~np.isfinite(r) | (r >= range_max)
        r = np.where(no_echo, max_range, r)
        valid = (valid | no_echo) if self.clear_no_echo else (valid & ~no_echo)
        hit = valid & ~no_echo & (r < max_range)
        r_free = np.minimum(r, max_range)
        if not np.any(valid):
            return 0
        x, y, th = pose
        sx, sy, sth = sensor
        c, s = math.cos(th), math.sin(th)
        ox = x + c * sx - s * sy
        oy = y + s * sx + c * sy
        a = th + sth + ang[valid]
        rf = r_free[valid]
        step = 0.5 * self.res
        n_steps = int(math.ceil(rf.max() / step))
        t = np.arange(n_steps) * step
        mask = t[None, :] < (rf[:, None] - self.res)
        px = ox + np.cos(a)[:, None] * t[None, :]
        py = oy + np.sin(a)[:, None] * t[None, :]
        fx, fy, ok = self.world_to_cell(px[mask], py[mask])
        ny, nx = self.shape
        free_idx = np.unique(fy[ok] * nx + fx[ok])
        ah = th + sth + ang[hit]
        hx, hy, okh = self.world_to_cell(ox + np.cos(ah) * r[hit], oy + np.sin(ah) * r[hit])
        occ_idx = np.unique(hy[okh] * nx + hx[okh])
        free_idx = np.setdiff1d(free_idx, occ_idx, assume_unique=True)
        flat = self.logodds.reshape(-1)
        tflat = self.touched.reshape(-1)
        flat[free_idx] += L_FREE
        flat[occ_idx] += L_OCC
        np.clip(flat, L_MIN, L_MAX, out=flat)
        tflat[free_idx] = True
        tflat[occ_idx] = True
        return int(occ_idx.size)

    def occupancy(self, y0=0, y1=None, x0=0, x1=None):
        """int8 estilo OccupancyGrid: -1 desconocido, 0..100 probabilidad de ocupado."""
        v = (slice(y0, y1), slice(x0, x1))
        p = 1.0 - 1.0 / (1.0 + np.exp(self.logodds[v]))
        occ = np.round(p * 100.0).astype(np.int8)
        occ[~self.touched[v]] = -1
        return occ

    def load_occupancy(self, occ, origin, resolution):
        """Carga una rejilla desde un OccupancyGrid/pgm (-1 desconocido, 0..100)."""
        occ = np.asarray(occ)
        self.res = float(resolution)
        self.origin = np.array(origin[:2], dtype=float)
        self.touched = occ >= 0
        p = np.clip(occ.astype(np.float32) / 100.0, 0.02, 0.98)
        self.logodds = np.where(self.touched, np.log(p / (1.0 - p)), 0.0).astype(np.float32)

    # ---------- guardar / cargar ----------
    def bounds(self, margin=10):
        ys, xs = np.nonzero(self.touched)
        if xs.size == 0:
            return None
        ny, nx = self.shape
        return (max(ys.min() - margin, 0), min(ys.max() + margin + 1, ny),
                max(xs.min() - margin, 0), min(xs.max() + margin + 1, nx))

    def save(self, base):
        """Guarda base.pgm + base.yaml (map_server) y base.npz (log-odds), recortado a lo conocido."""
        b = self.bounds()
        if b is None:
            raise RuntimeError("el mapa está vacío")
        y0, y1, x0, x1 = b
        lo = self.logodds[y0:y1, x0:x1]
        tc = self.touched[y0:y1, x0:x1]
        origin = (self.origin[0] + x0 * self.res, self.origin[1] + y0 * self.res)
        os.makedirs(os.path.dirname(os.path.abspath(base)), exist_ok=True)
        np.savez_compressed(base + ".npz", logodds=lo, touched=tc, origin=np.array(origin), res=self.res)
        p = 1.0 - 1.0 / (1.0 + np.exp(lo))
        img = np.full(lo.shape, 205, dtype=np.uint8)            # desconocido
        img[tc] = np.round(254 * (1.0 - p[tc])).astype(np.uint8)  # libre = blanco, ocupado = negro
        img = np.flipud(img)  # la imagen empieza arriba; la rejilla, abajo
        with open(base + ".pgm", "wb") as f:
            f.write(b"P5\n%d %d\n255\n" % (img.shape[1], img.shape[0]))
            f.write(img.tobytes())
        with open(base + ".yaml", "w") as f:
            f.write("image: %s.pgm\nmode: trinary\nresolution: %.4f\norigin: [%.4f, %.4f, 0.0]\n"
                    "negate: 0\noccupied_thresh: 0.65\nfree_thresh: 0.25\n"
                    % (os.path.basename(base), self.res, origin[0], origin[1]))
        return base

    def load(self, base, size_m=None):
        """Carga base.npz (o base.pgm/.yaml) dentro de una rejilla de trabajo de tamaño size_m."""
        if os.path.exists(base + ".npz"):
            d = np.load(base + ".npz")
            lo, tc, origin, res = d["logodds"], d["touched"], d["origin"], float(d["res"])
        else:
            meta = {}
            with open(base + ".yaml") as f:
                for line in f:
                    if ":" in line:
                        k, v = line.split(":", 1)
                        meta[k.strip()] = v.strip()
            res = float(meta["resolution"])
            origin = [float(v) for v in meta["origin"].strip("[]").split(",")[:2]]
            with open(base + ".pgm", "rb") as f:
                data = f.read()
            parts = data.split(maxsplit=4)
            w, h = int(parts[1]), int(parts[2])
            img = np.flipud(np.frombuffer(parts[4][-w * h:], dtype=np.uint8).reshape(h, w))
            tc = img != 205
            p = np.clip(1.0 - img.astype(np.float32) / 254.0, 0.02, 0.98)
            lo = np.where(tc, np.log(p / (1.0 - p)), 0.0).astype(np.float32)
        self.res = res
        if size_m is not None:
            # Rejilla de trabajo más grande, centrada en lo cargado, para poder seguir mapeando
            n = int(round(size_m / res))
            cx = origin[0] + lo.shape[1] * res / 2.0
            cy = origin[1] + lo.shape[0] * res / 2.0
            self.origin = np.array([cx - size_m / 2.0, cy - size_m / 2.0])
            self.logodds = np.zeros((n, n), dtype=np.float32)
            self.touched = np.zeros((n, n), dtype=bool)
            ox = int(round((origin[0] - self.origin[0]) / res))
            oy = int(round((origin[1] - self.origin[1]) / res))
            # El redondeo podía dejar el mapa medio cuadro (2.5 cm) fuera de lugar: el origen se alinea a lo cargado
            self.origin = np.array([origin[0] - ox * res, origin[1] - oy * res])
            hy, hx = lo.shape
            if ox < 0 or oy < 0 or ox + hx > n or oy + hy > n:
                raise RuntimeError("el mapa cargado no cabe en size_m=%.1f m" % size_m)
            self.logodds[oy:oy + hy, ox:ox + hx] = lo
            self.touched[oy:oy + hy, ox:ox + hx] = tc
        else:
            self.origin = np.array(origin, dtype=float)
            self.logodds = lo.astype(np.float32)
            self.touched = tc.astype(bool)
        return self


def inflate(obstacle, radius_cells):
    """Dilatación binaria con un disco (sin scipy): obstáculos agrandados por el radio del carro."""
    if radius_cells <= 0:
        return obstacle.copy()
    out = obstacle.copy()
    ny, nx = obstacle.shape
    r = int(radius_cells)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy > r * r or (dx == 0 and dy == 0):
                continue
            ys0, ys1 = max(dy, 0), ny + min(dy, 0)
            xs0, xs1 = max(dx, 0), nx + min(dx, 0)
            out[ys0:ys1, xs0:xs1] |= obstacle[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
    return out
