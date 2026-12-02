"""RRT* sobre una rejilla de ocupación inflada, con atajos y suavizado.

- Muestreo uniforme sobre celdas LIBRES (no se desperdician muestras en paredes) + sesgo a la meta.
- Elección del mejor padre y "rewiring" en un radio fijo (RRT* de Karaman & Frazzoli).
- Anytime: tras la primera solución sigue optimizando hasta agotar el presupuesto de tiempo.
- Restricción no holonómica aproximada: la ruta arranca con un tramo recto en la orientación actual
  del carro (y, si se pide, termina con la orientación deseada); después se acorta y se suaviza
  (Chaikin) verificando colisiones, y se reporta la curvatura máxima.
"""
import math
import time

import numpy as np


class RRTStar:
    def __init__(self, free, resolution, origin, step=0.35, goal_bias=0.10, neighbor_radius=0.9,
                 max_iter=6000, time_budget=1.5, goal_tolerance=0.15, turn_radius=0.6, seed=None):
        self.free = np.asarray(free, dtype=bool)  # [ny, nx] True = transitable (ya inflado)
        self.res = float(resolution)
        self.origin = np.asarray(origin[:2], dtype=float)
        self.step = step
        self.goal_bias = goal_bias
        self.radius = neighbor_radius
        self.max_iter = max_iter
        self.time_budget = time_budget
        self.goal_tol = goal_tolerance
        self.turn_radius = turn_radius  # radio deseado en las esquinas (carro: mínimo ~0.46 m)
        self.rng = np.random.default_rng(seed)
        ys, xs = np.nonzero(self.free)
        self._free_cells = np.stack([xs, ys], axis=1)
        self.stats = {}
        self.tree = None  # (puntos, padres) para visualizar

    # ---------- consultas a la rejilla ----------
    def _cells(self, pts):
        ix = np.floor((pts[..., 0] - self.origin[0]) / self.res).astype(np.int64)
        iy = np.floor((pts[..., 1] - self.origin[1]) / self.res).astype(np.int64)
        return ix, iy

    def is_free(self, p):
        p = np.asarray(p, dtype=float)
        ix, iy = self._cells(p)
        ny, nx = self.free.shape
        ok = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny)
        out = np.zeros(np.shape(ix), dtype=bool)
        out[ok] = self.free[iy[ok], ix[ok]]
        return out

    def segment_free(self, a, b):
        a = np.asarray(a, dtype=float)
        b = np.asarray(b, dtype=float)
        d = float(np.hypot(*(b - a)))
        n = max(2, int(math.ceil(d / (0.5 * self.res))) + 1)
        t = np.linspace(0.0, 1.0, n)[:, None]
        return bool(np.all(self.is_free(a[None, :] + t * (b - a)[None, :])))

    def nearest_free(self, p, max_dist=0.6):
        """Celda libre más cercana a p (si p cae en zona inflada, p.ej. el carro pegado a una pared)."""
        if self._free_cells.size == 0:
            return None
        c = np.array([(self._free_cells[:, 0] + 0.5) * self.res + self.origin[0],
                      (self._free_cells[:, 1] + 0.5) * self.res + self.origin[1]]).T
        d2 = np.sum((c - np.asarray(p)[None, :2]) ** 2, axis=1)
        i = int(np.argmin(d2))
        return c[i] if d2[i] <= max_dist ** 2 else None

    def _sample(self, goal):
        if self.rng.random() < self.goal_bias:
            return goal.copy()
        c = self._free_cells[self.rng.integers(len(self._free_cells))]
        return (c + self.rng.random(2)) * self.res + self.origin

    # ---------- RRT* ----------
    def plan(self, start, goal, start_yaw=None, goal_yaw=None, lead=0.40):
        t0 = time.monotonic()
        start = np.asarray(start[:2], dtype=float)
        goal = np.asarray(goal[:2], dtype=float)
        self.stats = {"ok": False, "motivo": ""}
        prefix, suffix = [start], []

        s = start
        if not self.is_free(s):
            s = self.nearest_free(s)
            if s is None:
                self.stats["motivo"] = "inicio dentro de obstáculo"
                return None
            prefix.append(s)
        # Tramo recto inicial en la orientación del carro (no puede girar en su lugar)
        if start_yaw is not None:
            lead_pt = s + lead * np.array([math.cos(start_yaw), math.sin(start_yaw)])
            if self.segment_free(s, lead_pt):
                prefix.append(lead_pt)
                s = lead_pt
        g = goal
        if not self.is_free(g):
            g = self.nearest_free(g, max_dist=0.3)
            if g is None:
                self.stats["motivo"] = "meta en obstáculo o zona no explorada"
                return None
        if goal_yaw is not None:
            pre_goal = g - lead * np.array([math.cos(goal_yaw), math.sin(goal_yaw)])
            if self.is_free(pre_goal) and self.segment_free(pre_goal, g):
                suffix = [g]
                g = pre_goal

        if self.segment_free(s, g):  # línea recta directa
            raw = prefix + ([g] if not np.allclose(prefix[-1], g) else []) + suffix
            return self._finish(raw, t0, iters=0, nodes=1, first=0)

        N = self.max_iter + 2
        pts = np.zeros((N, 2))
        parent = np.full(N, -1, dtype=np.int64)
        cost = np.zeros(N)
        pts[0] = s
        n = 1
        best_goal_parent, best_goal_cost = -1, math.inf
        first_iter = None
        it = 0
        for it in range(1, self.max_iter + 1):
            if best_goal_parent >= 0 and time.monotonic() - t0 > self.time_budget:
                break
            if time.monotonic() - t0 > 4.0 * self.time_budget:  # sin solución: rendirse
                break
            q = self._sample(g)
            d2 = np.sum((pts[:n] - q) ** 2, axis=1)
            i_near = int(np.argmin(d2))
            d = math.sqrt(d2[i_near])
            if d < 1e-6:
                continue
            new = pts[i_near] + (q - pts[i_near]) * min(1.0, self.step / d)
            if not self.segment_free(pts[i_near], new):
                continue
            # Mejor padre dentro del radio
            dn = np.sqrt(np.sum((pts[:n] - new) ** 2, axis=1))
            near = np.nonzero(dn <= self.radius)[0]
            best_p, best_c = i_near, cost[i_near] + float(np.hypot(*(new - pts[i_near])))
            order = near[np.argsort(cost[near] + dn[near])]
            for j in order:
                cj = cost[j] + dn[j]
                if cj >= best_c:
                    break
                if j != i_near and self.segment_free(pts[j], new):
                    best_p, best_c = j, cj
                    break
            k = n
            pts[k], parent[k], cost[k] = new, best_p, best_c
            n += 1
            # Rewiring: los vecinos se cuelgan del nodo nuevo si les sale más barato
            for j in near:
                if j == best_p:
                    continue
                cj = best_c + dn[j]
                if cj + 1e-9 < cost[j] and self.segment_free(new, pts[j]):
                    delta = cost[j] - cj
                    parent[j] = k
                    # propagar la reducción de costo a los descendientes
                    stack = [j]
                    cost[j] = cj
                    while stack:
                        u = stack.pop()
                        kids = np.nonzero(parent[:n] == u)[0]
                        cost[kids] -= delta
                        stack.extend(kids.tolist())
            # ¿Conecta con la meta?
            dg = float(np.hypot(*(g - new)))
            if dg <= max(self.step, self.goal_tol) and best_c + dg < best_goal_cost and self.segment_free(new, g):
                best_goal_parent, best_goal_cost = k, best_c + dg
                if first_iter is None:
                    first_iter = it
        self.tree = (pts[:n].copy(), parent[:n].copy())
        if best_goal_parent < 0:
            self.stats.update(motivo="sin ruta (¿meta inalcanzable?)", iteraciones=it, nodos=n,
                              tiempo_s=time.monotonic() - t0)
            return None
        chain = []
        u = best_goal_parent
        while u >= 0:
            chain.append(pts[u].copy())
            u = parent[u]
        raw = prefix[:-1] + chain[::-1] + [g] + suffix
        return self._finish(raw, t0, iters=it, nodes=n, first=first_iter)

    # ---------- post-proceso ----------
    def _finish(self, raw, t0, iters, nodes, first):
        # Si el tramo recto inicial obliga a doblarse de regreso, se quita: la vuelta la da el seguidor
        if len(raw) > 2:
            a, b = np.subtract(raw[1], raw[0]), np.subtract(raw[2], raw[1])
            n = float(np.hypot(*a) * np.hypot(*b))
            if n > 1e-9 and float(a @ b) / n < math.cos(math.radians(100)) and self.segment_free(raw[0], raw[2]):
                raw = [raw[0]] + list(raw[2:])
        # Lo mismo al final: llegar al punto importa más que llegar con cierta orientación
        if len(raw) > 2:
            a, b = np.subtract(raw[-2], raw[-3]), np.subtract(raw[-1], raw[-2])
            n = float(np.hypot(*a) * np.hypot(*b))
            if n > 1e-9 and float(a @ b) / n < math.cos(math.radians(100)) and self.segment_free(raw[-3], raw[-1]):
                raw = list(raw[:-2]) + [raw[-1]]
        raw = [np.asarray(p, dtype=float) for p in raw]
        rrt_len = path_length(raw)
        fixed_head = 2 if len(raw) > 2 else 1  # no tocar inicio + tramo de orientación
        short = self.shortcut(raw, keep_head=fixed_head)
        smooth = self.fillet(short)
        dense = densify(smooth, 0.05)
        self.stats.update(ok=True, iteraciones=iters, nodos=nodes, primera_solucion_iter=first,
                          tiempo_s=time.monotonic() - t0, largo_rrt_m=rrt_len,
                          largo_final_m=path_length(dense), curvatura_max=max_curvature(dense),
                          puntos=len(dense))
        return dense

    def shortcut(self, path, iterations=150, keep_head=1):
        p = list(path)
        for _ in range(iterations):
            if len(p) <= keep_head + 2:
                break
            i = int(self.rng.integers(keep_head - 1, len(p) - 2))
            j = int(self.rng.integers(i + 2, len(p)))
            if self.segment_free(p[i], p[j]):
                p = p[:i + 1] + p[j:]
        return p

    def fillet(self, path, ds=0.05):
        """Redondea cada esquina con un arco de radio turn_radius (o el mayor que quepa y no choque)."""
        p = [np.asarray(q, dtype=float) for q in path]
        if len(p) < 3:
            return p
        out = [p[0]]
        n = len(p)
        for i in range(1, n - 1):
            a, b, c = p[i - 1], p[i], p[i + 1]
            l1, l2 = float(np.hypot(*(b - a))), float(np.hypot(*(c - b)))
            if l1 < 1e-6 or l2 < 1e-6:
                continue
            u1, u2 = (b - a) / l1, (c - b) / l2
            phi = math.acos(max(-1.0, min(1.0, float(u1 @ u2))))  # ángulo de giro en la esquina
            if phi < 1e-3:
                out.append(b)
                continue
            tan_half = math.tan(phi / 2.0)
            # tangente disponible: todo el tramo si el vecino es un extremo, la mitad si también se redondea
            t_max = min(l1 * (1.0 if i == 1 else 0.5), l2 * (1.0 if i == n - 2 else 0.5))
            R = min(self.turn_radius, t_max / tan_half)
            arc = None
            while R >= 0.05:
                d = R * tan_half
                p1 = b - u1 * d
                left = (u1[0] * u2[1] - u1[1] * u2[0]) > 0
                nrm = np.array([-u1[1], u1[0]]) if left else np.array([u1[1], -u1[0]])
                center = p1 + nrm * R
                a0 = math.atan2(p1[1] - center[1], p1[0] - center[0])
                sweep = phi if left else -phi
                k = max(2, int(math.ceil(R * phi / ds)))
                ang = a0 + sweep * np.linspace(0.0, 1.0, k + 1)
                cand = [center + R * np.array([math.cos(t), math.sin(t)]) for t in ang]
                if self.segment_free(out[-1], cand[0]) and all(
                        self.segment_free(u, v) for u, v in zip(cand[:-1], cand[1:])):
                    arc = cand
                    break
                R *= 0.6
            out.extend(arc if arc is not None else [b])
        out.append(p[-1])
        return out


def densify(path, ds):
    out = [np.asarray(path[0], dtype=float)]
    for a, b in zip(path[:-1], path[1:]):
        a = np.asarray(a, dtype=float)
        b = np.asarray(b, dtype=float)
        d = float(np.hypot(*(b - a)))
        k = max(1, int(math.ceil(d / ds)))
        for i in range(1, k + 1):
            out.append(a + (b - a) * i / k)
    return out


def path_length(path):
    p = np.asarray(path)
    return float(np.sum(np.hypot(*np.diff(p, axis=0).T))) if len(p) > 1 else 0.0


def max_curvature(path, window=0.20):
    """Curvatura máxima (1/m) estimada con el círculo por tres puntos separados ~window."""
    p = np.asarray(path)
    if len(p) < 3:
        return 0.0
    seg = np.hypot(*np.diff(p, axis=0).T)
    k = max(1, int(round(window / max(np.median(seg), 1e-3))))
    best = 0.0
    for i in range(k, len(p) - k):
        a, b, c = p[i - k], p[i], p[i + k]
        ab, bc, ca = np.hypot(*(b - a)), np.hypot(*(c - b)), np.hypot(*(a - c))
        area2 = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
        if ab * bc * ca > 1e-9:
            best = max(best, 2.0 * area2 / (ab * bc * ca))
    return float(best)
