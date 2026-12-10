"""Mundos del simulador ligero (rejillas booleanas, 5 cm): sin ROS, para usarlos también en pruebas."""
import numpy as np


def hall_lab(res=0.05):
    """Hall de 12 x 8 m: paredes, columnas, mesas y un muro con dos pasos."""
    nx, ny = int(12 / res), int(8 / res)
    occ = np.zeros((ny, nx), dtype=bool)
    t = 3
    occ[:t, :] = occ[-t:, :] = occ[:, :t] = occ[:, -t:] = True

    def box(x0, y0, x1, y1):
        occ[int(y0 / res):int(y1 / res), int(x0 / res):int(x1 / res)] = True
    box(6.0, 0.0, 6.2, 2.5)
    box(6.0, 3.6, 6.2, 6.4)
    for cx, cy in [(3.0, 4.0), (9.0, 2.0), (9.0, 5.5)]:
        box(cx - 0.2, cy - 0.2, cx + 0.2, cy + 0.2)
    box(1.5, 6.3, 3.5, 7.0)     # mesa
    box(8.0, 7.0, 11.0, 7.7)    # mesa larga
    return occ, res


def casa(res=0.05):
    """Departamento de 14 x 10 m con cinco cuartos unidos por puertas de 1.2 m y algunos muebles: desde ningún punto
    el LiDAR ve todo, así que sirve para probar el mapeo autónomo (explorador_node)."""
    nx, ny = int(14 / res), int(10 / res)
    occ = np.zeros((ny, nx), dtype=bool)
    t = 3
    occ[:t, :] = occ[-t:, :] = occ[:, :t] = occ[:, -t:] = True

    def box(x0, y0, x1, y1):
        occ[int(y0 / res):int(y1 / res), int(x0 / res):int(x1 / res)] = True

    def pared_h(y, x0, x1, puertas):
        box(x0, y - 0.08, x1, y + 0.08)
        for a, b in puertas:
            occ[int((y - 0.1) / res):int((y + 0.1) / res) + 1, int(a / res):int(b / res)] = False

    def pared_v(x, y0, y1, puertas):
        box(x - 0.08, y0, x + 0.08, y1)
        for a, b in puertas:
            occ[int(a / res):int(b / res), int((x - 0.1) / res):int((x + 0.1) / res) + 1] = False
    pared_h(5.0, 0.0, 14.0, [(2.5, 3.7), (9.0, 10.2)])
    pared_v(7.0, 0.0, 5.0, [(2.0, 3.2)])
    pared_v(5.0, 5.0, 10.0, [(7.0, 8.2)])
    pared_v(10.0, 5.0, 10.0, [(7.8, 9.0)])
    box(1.8, 1.6, 2.2, 2.0)       # columna
    box(10.4, 2.2, 11.6, 2.8)     # mesa
    box(7.3, 8.3, 7.7, 8.7)       # columna
    box(2.0, 8.3, 3.0, 8.8)       # mesa
    return occ, res


MUNDOS = {"hall": hall_lab, "casa": casa}
