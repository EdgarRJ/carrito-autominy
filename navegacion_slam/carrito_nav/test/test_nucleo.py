"""Pruebas sin ROS del EKF, la rejilla y RRT*:  python3 -m pytest test/  (o python3 test/test_nucleo.py)"""
import math
import os
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from carrito_nav.ekf import EKF2D  # noqa: E402
from carrito_nav.explorar import agrupar, candidatas, fronteras, clases, sigue_siendo_frontera  # noqa: E402
from carrito_nav.grid import GridMap, inflate  # noqa: E402
from carrito_nav.lidar import sin_carro  # noqa: E402
from carrito_nav.rrt_star import RRTStar, max_curvature, path_length  # noqa: E402
from carrito_nav.scanmatch import ScanMatcher, scan_points  # noqa: E402


def mundo_lab(res=0.05):
    """Hall de 10 x 6 m con columnas y una pared con puerta."""
    nx, ny = int(10 / res), int(6 / res)
    occ = np.zeros((ny, nx), dtype=bool)
    occ[:2, :] = occ[-2:, :] = occ[:, :2] = occ[:, -2:] = True
    occ[: int(4.2 / res), int(5 / res): int(5.2 / res)] = True        # pared con hueco arriba
    for cx, cy in [(2.5, 3.0), (7.5, 2.0), (7.5, 4.2)]:               # columnas
        occ[int((cy - 0.25) / res): int((cy + 0.25) / res), int((cx - 0.25) / res): int((cx + 0.25) / res)] = True
    return occ, (0.0, 0.0), res


def test_lidar_no_ve_al_propio_carro():
    # LiDAR girado 180°: el índice 0 (ángulo -pi) es el frente. Valores medidos en el carro el 2-dic-2026
    inc = 2 * math.pi / 720
    r = np.full(720, 3.0)
    atras, derecha = 720 // 2 - 32, 720 - int(math.radians(83) / inc)
    r[atras], r[derecha], r[0], r[180] = 0.23, 0.18, 0.15, 0.60     # poste, costado, un pie al frente, pared al lado
    q = sin_carro(r, -math.pi, inc, math.pi)
    assert np.isinf(q[atras]) and np.isinf(q[derecha])
    assert q[0] == 0.15 and q[180] == 0.60 and np.isfinite(q).sum() == 718


def test_mapa_recortado_igual_al_completo():
    g = GridMap(0.05, 20.0)
    g.integrate_scan((1.0, 2.0, 0.3), (0.14, 0.0, math.pi), np.full(360, 2.5), -math.pi, 2 * math.pi / 360, 0.15, 12.0)
    y0, y1, x0, x1 = g.bounds(margin=20)
    assert np.array_equal(g.occupancy(y0, y1, x0, x1), g.occupancy()[y0:y1, x0:x1])
    assert (g.occupancy() >= 0).sum() == (g.occupancy(y0, y1, x0, x1) >= 0).sum()


def test_rrt_star_esquiva_pared():
    occ, origin, res = mundo_lab()
    free = ~inflate(occ, int(math.ceil(0.22 / res)))
    rrt = RRTStar(free, res, origin, seed=1, time_budget=1.0)
    path = rrt.plan((1.0, 1.0), (9.0, 1.0), start_yaw=0.0)
    assert path is not None, rrt.stats
    assert all(rrt.segment_free(a, b) for a, b in zip(path[:-1], path[1:]))
    assert np.allclose(path[0], (1.0, 1.0)) and np.hypot(*(np.array(path[-1]) - (9.0, 1.0))) < 0.2
    # tiene que subir hasta el hueco (y > 4.2) para cruzar la pared en x = 5 m
    assert max(p[1] for p in path) > 4.2
    print("RRT*:", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in rrt.stats.items()})


def test_rrt_meta_inalcanzable():
    occ, origin, res = mundo_lab()
    occ[int(4.2 / 0.05):, int(5 / 0.05): int(5.2 / 0.05)] = True    # cerrar la puerta
    free = ~inflate(occ, 5)
    rrt = RRTStar(free, res, origin, seed=2, time_budget=0.3, max_iter=1500)
    assert rrt.plan((1.0, 1.0), (9.0, 1.0)) is None


def test_rejilla_con_lidar_simulado_y_guardado():
    occ, origin, res = mundo_lab()
    g = GridMap(resolution=0.05, size_m=20.0, origin=(-5.0, -7.0))
    ang = np.linspace(-math.pi, math.pi, 360, endpoint=False)
    for pose in [(1.0, 1.0, 0.0), (2.0, 4.5, 0.5), (4.0, 5.0, -0.3)]:
        r = raycast(occ, origin, res, pose, ang)
        g.integrate_scan(pose, (0.0, 0.0, 0.0), r, ang[0], ang[1] - ang[0], 0.15, 12.0)
    o = g.occupancy()
    ix, iy, _ = g.world_to_cell(np.array([0.075, 1.0]), np.array([1.025, 1.025]))
    assert o[iy[0], ix[0]] > 50 and 0 <= o[iy[1], ix[1]] < 50   # pared ocupada, posición libre
    with tempfile.TemporaryDirectory() as d:
        g.save(os.path.join(d, "lab"))
        h = GridMap().load(os.path.join(d, "lab"), size_m=20.0)
        ix2, iy2, _ = h.world_to_cell(np.array([0.075]), np.array([1.025]))
        assert h.occupancy()[iy2[0], ix2[0]] > 50
        assert os.path.getsize(os.path.join(d, "lab.pgm")) > 100


def test_ekf_fusiona_y_rechaza_atipicos():
    rng = np.random.default_rng(0)
    ekf = EKF2D()
    truth = np.array([0.0, 0.0, 0.0])
    ekf.reset(*truth)
    R = np.diag([0.02 ** 2, 0.02 ** 2, 0.02 ** 2])
    err_odo, odo = [], truth.copy()
    for k in range(400):
        ds, dyaw = 0.01, 0.004
        truth = truth + [ds * math.cos(truth[2] + dyaw / 2), ds * math.sin(truth[2] + dyaw / 2), dyaw]
        ds_m, dyaw_m = ds * 1.05, dyaw + 0.0005           # odometría con sesgo
        odo = odo + [ds_m * math.cos(odo[2] + dyaw_m / 2), ds_m * math.sin(odo[2] + dyaw_m / 2), dyaw_m]
        ekf.predict(ds_m, dyaw_m)
        if k % 5 == 0:
            z = truth + rng.normal(0, [0.02, 0.02, 0.02])
            if k == 200:
                z = z + [2.0, 0.0, 0.0]                    # salto falso: debe rechazarse
            ekf.update_pose(z, R)
    e_ekf = np.hypot(*(ekf.x[:2] - truth[:2]))
    e_odo = np.hypot(*(odo[:2] - truth[:2]))
    assert 1 <= ekf.n_rejected <= 4 and e_ekf < 0.05 and e_ekf < e_odo / 5
    print("EKF: error final %.3f m (solo odometría %.3f m), rechazados %d" % (e_ekf, e_odo, ekf.n_rejected))


def test_scanmatch_corrige_pose_y_detecta_pose_falsa():
    occ, origin, res = mundo_lab()
    ang = np.linspace(-math.pi, math.pi, 360, endpoint=False)
    sm = ScanMatcher(occ, res, origin)
    rng = np.random.default_rng(1)
    errs = []
    for pose in [(1.0, 1.0, 0.0), (2.0, 4.5, 0.5), (4.0, 5.0, -0.3), (8.5, 1.5, 2.0)]:
        r = raycast(occ, origin, res, pose, ang) + rng.normal(0, 0.01, ang.size)
        pts = scan_points(r, ang[0], ang[1] - ang[0], 0.15, 12.0, (0.0, 0.0, 0.0))
        p, cov, sc = sm.match(np.array(pose) + [0.12, -0.10, 0.06], pts)
        errs.append(math.hypot(p[0] - pose[0], p[1] - pose[1]))
        assert errs[-1] < 0.06 and abs(p[2] - pose[2]) < 0.03, (pose, p)
        assert sc > 0.7 and np.all(np.linalg.eigvalsh(cov) > 0)
        falsa = (pose[0] + 1.0, pose[1], pose[2] + math.pi)      # relocalización falsa, volteada 180°
        assert sm.score(falsa, pts) < 0.6 * sm.score(pose, pts), (sm.score(falsa, pts), sm.score(pose, pts))
    print("scan matching: error máximo %.3f m (entrando con 0.16 m)" % max(errs))


def raycast(occ, origin, res, pose, ang, rmax=12.0):
    out = np.full(ang.size, np.inf)
    t = np.arange(0.0, rmax, res * 0.5)
    for i, a in enumerate(ang):
        xs = pose[0] + np.cos(pose[2] + a) * t
        ys = pose[1] + np.sin(pose[2] + a) * t
        ix = ((xs - origin[0]) / res).astype(int)
        iy = ((ys - origin[1]) / res).astype(int)
        ok = (ix >= 0) & (ix < occ.shape[1]) & (iy >= 0) & (iy < occ.shape[0])
        hit = np.nonzero(~ok | occ[np.clip(iy, 0, occ.shape[0] - 1), np.clip(ix, 0, occ.shape[1] - 1)])[0]
        if hit.size:
            out[i] = t[hit[0]]
    return out



def test_inaccesible_silla_vista_con_profundidad():
    """Una silla de 40x40 cm a 1.5 m frente al carro: la profundidad la pone en el mapa; el piso no se marca."""
    from carrito_nav.inaccesible import (Capa, T_optica, a_base, a_mapa, en_rejilla, mueble_en_mapa, plano_piso,
                                         puntos_camara)
    K = [380.0, 0, 320.0, 0, 380.0, 240.0, 0, 0, 1]
    T = T_optica(0.02, 0.0, 0.26, 0.0, 0.2, 0.0)              # como en el carro: 26 cm de alto, 11° hacia abajo
    Ti = np.linalg.inv(T)
    v, u = np.mgrid[0:480, 0:640]
    rayo = np.stack([(u - 320.0) / 380.0, (v - 240.0) / 380.0, np.ones_like(u, float)], -1)   # óptico, z = 1
    R, t = T[:3, :3], T[:3, 3]
    d_base = rayo @ R.T                                      # dirección del rayo en el marco del carro
    prof = np.full((480, 640), 0.0)
    with np.errstate(divide="ignore", invalid="ignore"):
        s_piso = -t[2] / d_base[..., 2]                       # choque con el piso (z = 0)
        prof = np.where(s_piso > 0, s_piso, 0.0)
        for cara_x in np.linspace(1.5, 1.9, 9):              # silla: caja de x 1.5-1.9, y -0.2..0.2, z 0-0.45
            s_c = (cara_x - t[0]) / d_base[..., 0]
            p = t + d_base * s_c[..., None]
            dentro = (s_c > 0) & (np.abs(p[..., 1]) < 0.2) & (p[..., 2] > 0) & (p[..., 2] < 0.45) & ((prof == 0) | (s_c < prof))
            prof = np.where(dentro, s_c, prof)
    B = a_base(puntos_camara(prof.astype(np.float32), K, paso=8, rango=(0.3, 2.5)), T)
    piso = plano_piso(B)
    assert abs(piso[0]) < 0.01, piso
    capa = Capa()
    for _ in range(4):                                        # varias imágenes desde el mismo lugar
        capa.sumar_profundidad(a_mapa(B, (1.0, 2.0, math.pi / 2), piso))
    m = en_rejilla(capa.mascara(), (100, 100), (-1.5, 0.5), 0.05)   # rejilla de 5 x 5 m alrededor
    cel = lambda x, y: m[int((y - 0.5) / 0.05), int((x + 1.5) / 0.05)]
    assert cel(1.0, 2.0 + 1.55), "la silla (1.5 m adelante del carro, que mira a +y) debe quedar marcada"
    assert not cel(1.0, 2.0 + 0.8) and not cel(1.6, 3.0), "el piso no se marca"
    # YOLO: caja de la silla en la imagen (holgada, con piso delante y detrás): solo debe quedar la silla
    for caja in ((265, 105, 375, 232), (200, 80, 440, 400)):
        P = puntos_camara(prof.astype(np.float32), K, paso=4, caja=caja, rango=(0.3, 3.5))
        xy = capa.sumar_mueble("silla", mueble_en_mapa(P, T, (1.0, 2.0, math.pi / 2), piso, 0.6))
        assert xy and abs(xy[0] - 1.0) < 0.15 and 3.45 < xy[1] < 4.0, (caja, xy)
    assert [o[0] for o in capa.objetos_vistos()] == ["silla"]
    # pared virtual y falla
    capa.pared((0.0, 0.0), (0.0, 1.0))
    capa.falla(-1.0, -1.0)
    g = capa.mascara()
    m2 = en_rejilla(g, (60, 60), (-1.5, -1.5), 0.05)
    assert m2[int(1.5 / 0.05), int(1.5 / 0.05)] and m2[int(0.5 / 0.05), int(0.5 / 0.05)]
    import tempfile
    ruta = tempfile.mktemp(suffix=".npz")
    capa.guardar(ruta)
    c2 = Capa().cargar(ruta)
    assert (c2.mascara() == g).all() and c2.objetos_vistos()[0][0] == "silla"



def _dos_cuartos():
    """Cuarto A (conocido, x < 3 m) y cuarto B (desconocido, x > 3.2 m) unidos por una puerta de 1 m; un pasillo
    sin salida de 0.30 m (más angosto que el carro) también da a lo desconocido."""
    res = 0.05
    occ = np.full((100, 140), -1, dtype=np.int16)      # 7 x 5 m
    occ[:, :64] = 0
    occ[:3, :64] = occ[-3:, :64] = occ[:, :3] = 100
    occ[:, 60:64] = 100                                 # pared entre cuartos en x = 3.0-3.2 m
    occ[40:60, 60:64] = 0                               # puerta de 1 m (y de 2 a 3 m)
    occ[80:86, 20:64] = 0                               # pasillo de 0.30 m hacia la derecha...
    occ[78:80, 20:64] = occ[86:88, 20:64] = 100         # ...con paredes
    return occ, (0.0, 0.0), res


def test_fronteras_y_grupos():
    occ, org, res = _dos_cuartos()
    libre, ocupado, desconocido = clases(occ)
    fr = fronteras(libre, desconocido)
    assert fr[:, 63].any() and not fr[:, 30].any()    # solo en la orilla de lo conocido
    grupos = agrupar(fr, min_celdas=4)
    assert len(grupos) >= 2                           # la puerta y la boca del pasillo


def test_candidata_va_a_la_puerta_y_no_al_pasillo_angosto():
    occ, org, res = _dos_cuartos()
    c, info = candidatas(occ, org, res, (1.0, 2.5, 0.0))
    assert c, "sin candidatas"
    x, y = c[0].meta
    assert 2.3 < x < 3.0 and 1.9 < y < 3.1, c[0]      # frente a la puerta, del lado conocido
    # ninguna candidata dentro del pasillo de 0.30 m: el carro (radio 0.20) no cabe
    assert all(not (1.0 < q.meta[0] < 3.2 and 3.9 < q.meta[1] < 4.4) for q in c)
    # la meta es navegable y alcanzable por la rejilla
    i, j = int(y / res), int(x / res)
    assert info["navegable"][i, j] and np.isfinite(info["dist"][i, j])


def test_meta_vetada_y_frontera_descubierta():
    occ, org, res = _dos_cuartos()
    c, _ = candidatas(occ, org, res, (1.0, 2.5, 0.0))
    m = c[0].meta
    c2, _ = candidatas(occ, org, res, (1.0, 2.5, 0.0), vetadas=[(m[0], m[1], 0.5)])
    assert all(math.hypot(q.meta[0] - m[0], q.meta[1] - m[1]) >= 0.5 for q in c2)
    occ2 = occ.copy()
    occ2[occ2 < 0] = 0                                 # se descubrió todo
    occ2[:3, :] = occ2[-3:, :] = occ2[:, -3:] = 100
    c3, info3 = candidatas(occ2, org, res, (1.0, 2.5, 0.0))
    assert not c3 and not sigue_siendo_frontera(info3, m, org, res)



def test_explora_hall_completo_sin_ros():
    """Exploración completa por fronteras en el hall del simulador (sin ROS ni dinámica): debe ver casi todo."""
    sys.path.insert(0, os.path.dirname(__file__))
    from explorar_rapido import explorar
    r = explorar("hall")
    assert r["cobertura"] >= 0.95 and r["metas"] < 40, (r["cobertura"], r["metas"])
    print("   hall: %d metas, %.1f m, cobertura %.1f %%" % (r["metas"], r["recorrido_m"], 100 * r["cobertura"]))


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("OK", name)
    occ, origin, res = mundo_lab()
    free = ~inflate(occ, 5)
    rrt = RRTStar(free, res, origin, seed=3)
    p = rrt.plan((1.0, 1.0), (9.0, 5.0), start_yaw=math.pi / 2)
    print("ruta 2: largo %.2f m, curvatura máx %.2f 1/m (radio mín del carro 0.46 m -> 2.2 1/m)"
          % (path_length(p), max_curvature(p)))
