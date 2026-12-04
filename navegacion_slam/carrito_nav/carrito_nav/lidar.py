"""Limpieza del LiDAR del carro real.

El RPLidar ve partes del propio carro (medido el 2-dic-2026 con el carro quieto: un poste a 0.23 m atrás y algo a
0.18 m a la derecha). En Gazebo no pasa porque ahí el alcance mínimo del LiDAR es 0.20 m y no hay postes.
Sin esto: la reversa siempre sale "bloqueada" y el mapa se llena de obstáculos pegados al carro.
"""
import math

import numpy as np

BODY_RANGE = 0.25   # m desde el LiDAR
FRONT = math.radians(60)   # al frente no se quita nada: ahí no hay partes del carro y sí puede haber un pie


def sin_carro(ranges, angle_min, angle_inc, sensor_yaw, body_range=BODY_RANGE, front=FRONT):
    """Copia de 'ranges' con inf donde el LiDAR ve al propio carro. sensor_yaw: giro del LiDAR en base_link."""
    r = np.array(ranges, dtype=float)
    a = angle_min + angle_inc * np.arange(r.size) + sensor_yaw
    a = np.arctan2(np.sin(a), np.cos(a))
    r[(r < body_range) & (np.abs(a) > front)] = np.inf
    return r
