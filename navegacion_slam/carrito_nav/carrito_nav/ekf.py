"""Filtro de Kalman extendido 2D para la pose del carro en el mapa de ORB-SLAM3.

Estado  x = [x, y, yaw]  (orb_map), covarianza P (3x3).
Predicción: modelo de odometría con incrementos en el marco del robot (avance ds, lateral dl, giro dyaw).
            ds/dl salen de la odometría de ruedas; dyaw del giroscopio de la IMU (o de la odometría).
Corrección: pose absoluta de ORB-SLAM3 (H = I) con compuerta de Mahalanobis (chi² 3 gdl).
            Si ORB-SLAM3 se relocaliza y la pose "salta", tras N rechazos seguidos se acepta y se reinicia.
"""
import math

import numpy as np

from .geom import wrap

CHI2_3DOF_999 = 16.266  # compuerta al 99.9 %: los saltos reales de ORB-SLAM3 dan d² de miles


class EKF2D:
    def __init__(self, sigma_ds=0.15, sigma_dyaw=0.15, sigma_dyaw_per_m=0.15, sigma_min=1e-4,
                 gate=CHI2_3DOF_999, max_rejects=15):
        # Ruido de proceso proporcional al movimiento (desliz de ruedas, deriva del giroscopio)
        self.sigma_ds = sigma_ds              # m de error por m recorrido
        self.sigma_dyaw = sigma_dyaw          # rad de error por rad girado
        self.sigma_dyaw_per_m = sigma_dyaw_per_m  # rad de error por m recorrido
        self.sigma_min = sigma_min
        self.gate = gate
        self.max_rejects = max_rejects
        self.x = None
        self.P = None
        self.rejects = 0
        self.n_updates = 0
        self.n_rejected = 0

    @property
    def initialized(self):
        return self.x is not None

    def reset(self, x, y, yaw, P=None):
        self.x = np.array([x, y, wrap(yaw)], dtype=float)
        self.P = np.diag([0.05 ** 2, 0.05 ** 2, 0.05 ** 2]) if P is None else np.array(P, dtype=float)
        self.rejects = 0

    def predict(self, ds, dyaw, dl=0.0):
        """Propaga con un incremento de odometría (marco del robot)."""
        if self.x is None:
            return
        th = self.x[2]
        mid = th + 0.5 * dyaw
        c, s = math.cos(mid), math.sin(mid)
        self.x = self.x + np.array([ds * c - dl * s, ds * s + dl * c, dyaw])
        self.x[2] = wrap(self.x[2])
        F = np.array([[1.0, 0.0, -ds * s - dl * c],
                      [0.0, 1.0, ds * c - dl * s],
                      [0.0, 0.0, 1.0]])
        # Jacobiano respecto a las entradas (ds, dl, dyaw)
        G = np.array([[c, -s, -0.5 * (ds * s + dl * c)],
                      [s, c, 0.5 * (ds * c - dl * s)],
                      [0.0, 0.0, 1.0]])
        dist = math.hypot(ds, dl)
        q_ds = self.sigma_ds * abs(ds) + self.sigma_min
        q_dl = self.sigma_ds * abs(dl) + 0.2 * self.sigma_ds * abs(ds) + self.sigma_min
        q_dyaw = self.sigma_dyaw * abs(dyaw) + self.sigma_dyaw_per_m * dist + self.sigma_min
        Q = np.diag([q_ds ** 2, q_dl ** 2, q_dyaw ** 2])
        self.P = F @ self.P @ F.T + G @ Q @ G.T

    def update_pose(self, z, R, allow_reset=None, count=True):
        """Corrige con una pose absoluta z = (x, y, yaw) con covarianza R (3x3).
        allow_reset: función que decide si se acepta un salto tras max_rejects rechazos (None = siempre).
        count=False: un rechazo de esta fuente no cuenta para reiniciar (se usa con el LiDAR).
        Devuelve (aceptada, distancia de Mahalanobis²)."""
        z = np.asarray(z, dtype=float)
        R = np.asarray(R, dtype=float)
        if self.x is None:
            self.reset(z[0], z[1], z[2], R)
            self.n_updates += 1
            return True, 0.0
        innov = z - self.x
        innov[2] = wrap(innov[2])
        S = self.P + R
        d2 = float(innov @ np.linalg.solve(S, innov))
        if d2 > self.gate:
            if not count:
                return False, d2
            self.rejects += 1
            self.n_rejected += 1
            if self.rejects < self.max_rejects:
                return False, d2
            if allow_reset is not None and not allow_reset(z):
                self.rejects = 0          # el salto no se confirma: seguir igual y volver a preguntar más tarde
                return False, d2
            # Rechazos persistentes: ORB-SLAM3 se relocalizó o la odometría derivó demasiado -> reinicio
            self.reset(z[0], z[1], z[2], R + np.diag([0.02 ** 2, 0.02 ** 2, 0.02 ** 2]))
            self.n_updates += 1
            return True, d2
        K = self.P @ np.linalg.inv(S)
        self.x = self.x + K @ innov
        self.x[2] = wrap(self.x[2])
        I_KH = np.eye(3) - K
        self.P = I_KH @ self.P @ I_KH.T + K @ R @ K.T  # forma de Joseph (simétrica y PD)
        if count:
            self.rejects = 0
            self.n_updates += 1
        return True, d2

    def std(self):
        return np.sqrt(np.maximum(np.diag(self.P), 0.0)) if self.P is not None else np.full(3, np.inf)
