"""Nodo de lugares inaccesibles (ver inaccesible.py): lo que el LiDAR no ve, visto con la cámara y YOLO.

Entradas:  profundidad alineada al color de la RealSense, /nav/odom, /yolo/detecciones (String JSON, del yolo_camara de
           la laptop; opcional), /clicked_point (RViz "Publish Point": 2 clics = pared virtual),
           /nav/inaccesible_meta (PointStamped: meta a la que no se pudo llegar).
Salidas:   /nav/inaccesible (OccupancyGrid: 100 = no ir), /nav/inaccesible_marcas (MarkerArray: nombre de cada mueble),
           ~/carrito_nav/mapas/<mapa>_inaccesible.npz (se carga al volver a navegar con ese mapa).
Servicio:  /nav/inaccesible_borrar (Trigger).
"""
import collections
import json
import math
import os
import time

import numpy as np
import rclpy
import rclpy.executors
from geometry_msgs.msg import PointStamped
from nav_msgs.msg import OccupancyGrid, Odometry
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from sensor_msgs.msg import CameraInfo, Image
from std_msgs.msg import String
from std_srvs.srv import Trigger
from visualization_msgs.msg import Marker, MarkerArray

from .inaccesible import (FONDO, MUEBLES, N, ORIGEN, RES, Capa, T_optica, a_base, a_mapa, mueble_en_mapa, plano_piso,
                          puntos_camara, puntos_huella, trayectoria_de_mapeo)


def yaw_de(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


def t_de(stamp):
    return stamp.sec + 1e-9 * stamp.nanosec


class InaccesibleNode(Node):
    def __init__(self):
        super().__init__("inaccesible_nav")
        p = self.declare_parameter
        self.map_frame = p("map_frame", "orb_map").value
        self.base_frame = p("base_frame", "base_link").value
        self.cam_frame = p("camera_frame", "camera_color_optical_frame").value
        self.fallback = list(p("fallback_base_to_camera_link", [0.02, 0.0, 0.26, 0.0, 0.2, 0.0]).value)
        self.usar_prof = p("usar_profundidad", True).value
        self.hz = p("hz_profundidad", 2.0).value
        self.z_max = p("altura_carro", 0.40).value
        mapa = p("map_name", "").value
        self.ruta = os.path.expanduser("~/carrito_nav/mapas/%s_inaccesible.npz" % mapa) if mapa else None
        self.capa = Capa()
        if self.ruta and os.path.exists(self.ruta):
            try:
                self.capa.cargar(self.ruta)
                self.get_logger().info("Cargué %s: %d muebles, %d paredes virtuales, %d fallas" % (
                    self.ruta, len(self.capa.objetos_vistos()), len(self.capa.paredes), len(self.capa.fallas)))
            except Exception as e:  # noqa: BLE001
                self.get_logger().warn("No pude leer %s: %s" % (self.ruta, e))
        if mapa:
            tray = trayectoria_de_mapeo(mapa)
            if tray is not None:
                n = self.capa.limpiar_huella(puntos_huella(tray), 0.35)
                self.get_logger().info("Por donde pasó el carro al mapear no hay muebles: quité %d celdas" % n)
        self.guardado = self.capa.cambio
        self.huella = None
        self.publicado = -1
        self.K = None
        self.T_bc = None
        self.t_tf0 = time.monotonic()
        self.piso = (0.0, 0.0, 0.0)
        self.prof = collections.deque(maxlen=30)       # (t, msg)
        self.poses = collections.deque(maxlen=600)     # (t, x, y, yaw)
        self.camino = []                               # (x, y, yaw) cada 10 cm de esta sesión: por ahí sí se pasa
        self.personas = (0.0, [])                      # (t, cajas) de la última detección de YOLO
        self.clic = None
        self.n_prof = self.n_det = self.n_sin_pose = 0
        self.ultimo_prof = 0.0

        from tf2_ros import Buffer, TransformListener
        self.tf = Buffer()
        self.tf_l = TransformListener(self.tf, self)
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.pub = self.create_publisher(OccupancyGrid, "/nav/inaccesible", latched)
        self.pub_mk = self.create_publisher(MarkerArray, "/nav/inaccesible_marcas", latched)
        self.create_subscription(Image, p("depth_topic", "/sensors/camera/aligned_depth_to_color/image_raw").value,
                                 self.on_depth, qos_profile_sensor_data)
        for t in (p("info_topic", "/sensors/camera/aligned_depth_to_color/camera_info").value, "/sensors/camera/color/camera_info"):
            self.create_subscription(CameraInfo, t, self.on_info, qos_profile_sensor_data)
        self.create_subscription(Odometry, "/nav/odom", self.on_odom, 20)
        self.create_subscription(String, "/yolo/detecciones", self.on_yolo, 10)
        self.create_subscription(PointStamped, "/clicked_point", self.on_clic, 10)
        self.create_subscription(PointStamped, "/nav/inaccesible_meta", self.on_falla, 10)
        self.create_service(Trigger, "/nav/inaccesible_borrar", self.on_borrar)
        self.create_service(Trigger, "/nav/inaccesible_limpiar_camino", self.on_limpiar_camino)
        self.create_timer(1.0 / max(self.hz, 0.1), self.procesar_profundidad)
        self.create_timer(1.0, self.publicar)
        self.create_timer(15.0, self.reportar)
        self.create_timer(10.0, lambda: self.capa.cambio != self.guardado and self.guardar())
        self.get_logger().info("Lugares inaccesibles: profundidad %s, YOLO en /yolo/detecciones, paredes con 'Publish Point'"
                               % ("sí" if self.usar_prof else "no"))

    # ---------- entradas
    def on_info(self, m):
        if self.K is None:
            self.K = list(m.k)

    def on_odom(self, m):
        q = (t_de(m.header.stamp), m.pose.pose.position.x, m.pose.pose.position.y, yaw_de(m.pose.pose.orientation))
        self.poses.append(q)
        if self.huella is None or math.hypot(q[1] - self.huella[0], q[2] - self.huella[1]) > 0.05:
            self.huella = q[1:3]
            self.capa.limpiar_huella(puntos_huella(np.array([q[1:]])), 0.35)     # donde está el carro no hay mueble
        if not self.camino or math.hypot(q[1] - self.camino[-1][0], q[2] - self.camino[-1][1]) > 0.10:
            self.camino.append(q[1:])

    def on_depth(self, m):
        self.prof.append((t_de(m.header.stamp), m))

    def pose_en(self, t, tol=0.25):
        if not self.poses:
            return None
        best = min(self.poses, key=lambda q: abs(q[0] - t))
        return best[1:] if abs(best[0] - t) <= tol else None

    def camara(self):
        if self.T_bc is not None:
            return self.T_bc
        try:
            tr = self.tf.lookup_transform(self.base_frame, self.cam_frame, rclpy.time.Time())
            q, v = tr.transform.rotation, tr.transform.translation
            x, y, z, w = q.x, q.y, q.z, q.w
            R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                          [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            T = np.eye(4)
            T[:3, :3], T[:3, 3] = R, (v.x, v.y, v.z)
            self.T_bc = T
            self.get_logger().info("Cámara: TF %s->%s t=(%.3f, %.3f, %.3f)" % (self.base_frame, self.cam_frame, v.x, v.y, v.z))
        except Exception:  # noqa: BLE001
            if time.monotonic() - self.t_tf0 > 15.0:
                self.T_bc = T_optica(*self.fallback)
                self.get_logger().warn("Sin TF %s->%s: uso fallback_base_to_camera_link" % (self.base_frame, self.cam_frame))
        return self.T_bc

    @staticmethod
    def depth_m(m):
        if m.encoding in ("16UC1", "mono16"):
            a = np.frombuffer(m.data, dtype=np.uint16).reshape(m.height, m.step // 2)[:, :m.width]
            return a.astype(np.float32) / 1000.0
        if m.encoding == "32FC1":
            return np.frombuffer(m.data, dtype=np.float32).reshape(m.height, m.step // 4)[:, :m.width]
        return None

    def procesar_profundidad(self):
        if not self.usar_prof or not self.prof or self.K is None or self.camara() is None:
            return
        t, m = self.prof[-1]
        if t <= self.ultimo_prof:
            return
        self.ultimo_prof = t
        d = self.depth_m(m)
        if d is None:
            return
        excl = self.personas[1] if abs(self.personas[0] - t) < 1.0 else []
        sx = m.width / self.personas[2] if len(self.personas) > 2 else 1.0
        B = a_base(puntos_camara(d, self.K, paso=8, rango=(0.3, 2.5), excluir=[[c * sx for c in e] for e in excl]), self.T_bc)
        if len(B) < 50:
            return
        self.piso = plano_piso(B, self.piso)       # no necesita saber dónde está el carro
        pose = self.pose_en(t)
        if pose is None:
            self.n_sin_pose += 1
            return
        self.capa.sumar_profundidad(a_mapa(B, pose, self.piso), z_max=self.z_max)
        self.n_prof += 1

    def on_yolo(self, msg):
        try:
            j = json.loads(msg.data)
        except ValueError:
            return
        t, W = float(j.get("t", 0.0)), float(j.get("w", 640))
        dets = j.get("d", [])
        self.personas = (t, [d[2:6] for d in dets if d[0] == "person"], W)
        muebles = [d for d in dets if d[0] in MUEBLES and d[1] >= 0.45]
        if not muebles or self.K is None or self.camara() is None or not self.prof:
            return
        tm, m = min(self.prof, key=lambda q: abs(q[0] - t))
        pose = self.pose_en(t)
        if abs(tm - t) > 0.1 or pose is None:
            self.n_sin_pose += 1
            return
        d = self.depth_m(m)
        if d is None:
            return
        s = m.width / W
        for clase, conf, x0, y0, x1, y1 in muebles:
            dx, dy = 0.1 * (x1 - x0), 0.1 * (y1 - y0)       # sin las orillas de la caja (fondo)
            P = puntos_camara(d, self.K, paso=4, caja=(s * (x0 + dx), s * (y0 + dy), s * (x1 - dx), s * (y1 - dy)), rango=(0.3, 3.5))
            xyz = mueble_en_mapa(P, self.T_bc, pose, self.piso, FONDO.get(clase, 0.6))
            if len(xyz):
                xy = self.capa.sumar_mueble(MUEBLES[clase], xyz)
                if xy:
                    self.n_det += 1

    def on_clic(self, m):
        x, y = m.point.x, m.point.y
        if self.clic is None or time.monotonic() - self.clic[2] > 60.0:
            self.clic = (x, y, time.monotonic())
            self.get_logger().info("Pared virtual: primer punto (%.2f, %.2f). Haz el segundo clic con 'Publish Point'" % (x, y))
            return
        self.capa.pared(self.clic[:2], (x, y))
        self.get_logger().info("Pared virtual de (%.2f, %.2f) a (%.2f, %.2f)" % (self.clic[0], self.clic[1], x, y))
        self.clic = None

    def on_falla(self, m):
        self.capa.falla(m.point.x, m.point.y)
        self.get_logger().info("Meta inaccesible marcada en (%.2f, %.2f)" % (m.point.x, m.point.y))

    def on_limpiar_camino(self, _req, res):
        """Borra la capa sobre todo el camino que recorrió el carro en esta sesión. La cámara marca lo que ve después
        sobre ese camino (casi siempre gente detrás del carro) y le tapaba el regreso al mapeo autónomo (10-dic)."""
        n = self.capa.limpiar_huella(puntos_huella(np.array(self.camino)), 0.35) if self.camino else 0
        res.success, res.message = True, "camino recorrido despejado: %d celdas (%d puntos)" % (n or 0, len(self.camino))
        self.get_logger().info(res.message)
        return res

    def on_borrar(self, _req, res):
        self.capa.borrar()
        if self.ruta and os.path.exists(self.ruta):
            os.remove(self.ruta)
        res.success, res.message = True, "capa de lugares inaccesibles borrada"
        return res

    # ---------- salidas
    def publicar(self):
        if self.capa.cambio == self.publicado:
            return
        self.publicado = self.capa.cambio
        mk = self.capa.mascara()
        ys, xs = np.nonzero(mk)
        g = OccupancyGrid()
        g.header.frame_id, g.header.stamp = self.map_frame, self.get_clock().now().to_msg()
        g.info.resolution = RES
        if len(xs):
            x0, x1, y0, y1 = max(xs.min() - 2, 0), min(xs.max() + 3, N), max(ys.min() - 2, 0), min(ys.max() + 3, N)
        else:
            x0, x1, y0, y1 = 0, 1, 0, 1
        g.info.width, g.info.height = int(x1 - x0), int(y1 - y0)
        g.info.origin.position.x, g.info.origin.position.y = ORIGEN + x0 * RES, ORIGEN + y0 * RES
        g.info.origin.orientation.w = 1.0
        g.data = (mk[y0:y1, x0:x1].astype(np.int8) * 100).reshape(-1).tolist()
        self.pub.publish(g)
        self.pub_mk.publish(self.marcas())

    def guardar(self):
        if not self.ruta:
            return
        try:
            os.makedirs(os.path.dirname(self.ruta), exist_ok=True)
            self.capa.guardar(self.ruta)
            self.guardado = self.capa.cambio
        except OSError as e:
            self.get_logger().warn("No pude guardar %s: %s" % (self.ruta, e))

    def marcas(self):
        arr = MarkerArray()
        borrar = Marker(action=Marker.DELETEALL)
        borrar.header.frame_id = self.map_frame
        arr.markers.append(borrar)
        k = 0
        for nombre, x, y, n in self.capa.objetos_vistos():
            for tipo in (Marker.CYLINDER, Marker.TEXT_VIEW_FACING):
                m = Marker(type=tipo, action=Marker.ADD, ns="muebles", id=k)
                k += 1
                m.header.frame_id = self.map_frame
                m.pose.position.x, m.pose.position.y = x, y
                m.pose.orientation.w = 1.0
                if tipo == Marker.CYLINDER:
                    m.pose.position.z = 0.2
                    m.scale.x, m.scale.y, m.scale.z = 0.35, 0.35, 0.4
                    m.color.r, m.color.g, m.color.b, m.color.a = 1.0, 0.55, 0.0, 0.5
                else:
                    m.pose.position.z = 0.65
                    m.scale.z = 0.18
                    m.text = "%s (%d)" % (nombre, n)
                    m.color.r, m.color.g, m.color.b, m.color.a = 1.0, 1.0, 1.0, 1.0
                arr.markers.append(m)
        if self.capa.paredes:
            m = Marker(type=Marker.LINE_LIST, action=Marker.ADD, ns="paredes_virtuales", id=k)
            k += 1
            m.header.frame_id = self.map_frame
            m.pose.orientation.w = 1.0
            m.scale.x = 0.06
            m.color.r, m.color.a = 1.0, 0.9
            from geometry_msgs.msg import Point
            for x0, y0, x1, y1 in self.capa.paredes:
                m.points += [Point(x=x0, y=y0, z=0.05), Point(x=x1, y=y1, z=0.05)]
            arr.markers.append(m)
        for x, y in self.capa.fallas:
            m = Marker(type=Marker.TEXT_VIEW_FACING, action=Marker.ADD, ns="fallas", id=k)
            k += 1
            m.header.frame_id = self.map_frame
            m.pose.position.x, m.pose.position.y, m.pose.position.z = x, y, 0.3
            m.pose.orientation.w = 1.0
            m.scale.z = 0.15
            m.text = "no llegó"
            m.color.r, m.color.g, m.color.b, m.color.a = 1.0, 0.2, 0.2, 1.0
            arr.markers.append(m)
        return arr

    def reportar(self):
        c = collections.Counter(o[0] for o in self.capa.objetos_vistos())
        self.get_logger().info("Inaccesible: %d celdas · muebles: %s · %d paredes · %d fallas · profundidad %d img, YOLO %d "
                               "detecciones, %d sin pose · piso a %+.3f m del TF, inclinado %+.1f° / %+.1f°" % (
                                   int(self.capa.mascara().sum()), ", ".join("%s×%d" % kv for kv in c.items()) or "ninguno",
                                   len(self.capa.paredes), len(self.capa.fallas), self.n_prof, self.n_det, self.n_sin_pose,
                                   self.piso[0], math.degrees(math.atan(self.piso[1])), math.degrees(math.atan(self.piso[2]))))


def main():
    rclpy.init()
    n = InaccesibleNode()
    try:
        rclpy.spin(n)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        n.guardar()
        n.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
