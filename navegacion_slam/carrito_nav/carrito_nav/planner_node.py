"""Nodo planificador RRT*.

Entradas:  /nav/map (OccupancyGrid), /nav/odom (pose del carro)
           /goal_pose (PoseStamped, p.ej. "2D Goal Pose" de RViz)   meta con orientación
           /nav/goal_point (PointStamped, "Publish Point" de RViz)   meta sin orientación
           /nav/replan (std_msgs/Empty)                              re-planear a la meta actual
Salidas:   /nav/plan (Path), /nav/rrt_tree (Marker, árbol para figuras), /nav/plan_info (String)
Métricas:  una fila por plan en <results_dir>/planes.csv
"""
import csv
import math
import os
import time

import numpy as np
import rclpy
from geometry_msgs.msg import Point, PointStamped, PoseStamped
from nav_msgs.msg import OccupancyGrid, Odometry, Path
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import Empty, String
from visualization_msgs.msg import Marker

from .geom import set_quat, yaw_from_quat
from .grid import inflate
from .inaccesible import de_occupancy, muestrear, trayectoria_de_mapeo
from .rrt_star import RRTStar


class PlannerNode(Node):
    def __init__(self):
        super().__init__("planner_nav")
        p = self.declare_parameter
        self.map_frame = p("map_frame", "orb_map").value
        self.robot_radius = p("robot_radius", 0.22).value   # medio ancho + margen
        self.unknown_is_obstacle = p("unknown_is_obstacle", True).value
        self.occ_threshold = p("occupied_threshold", 55).value
        self.use_goal_yaw = p("use_goal_yaw", True).value
        self.nogo_msg, self.nogo = None, None    # /nav/inaccesible: muebles, paredes virtuales, fallas (inaccesible_node)
        self.results_dir = os.path.expanduser(p("results_dir", "~/carrito_nav/resultados").value)
        self.rrt_args = dict(step=p("step", 0.35).value, goal_bias=p("goal_bias", 0.10).value,
                             neighbor_radius=p("neighbor_radius", 0.9).value, max_iter=p("max_iter", 6000).value,
                             time_budget=p("time_budget", 1.5).value, turn_radius=p("turn_radius", 0.6).value)
        # Ruta aprendida: la trayectoria con la que se hizo el mapa. Si el carro y la meta están sobre ella y la meta va
        # hacia adelante en la vuelta, se sigue ese camino (por ahí ya pasó el carro) en vez de buscar con RRT*:
        # el mapa del LiDAR puede tener obstáculos falsos (8-dic: una línea entre m11 y m12 que el carro sí cruzó).
        self.tray = trayectoria_de_mapeo(p("map_name", "").value) if p("ruta_aprendida", True).value else None
        if self.tray is not None:
            self.tray_s = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(self.tray[:, :2], axis=0).T))])
            self.get_logger().info("Ruta aprendida del mapeo: %.1f m" % self.tray_s[-1])
        self.map_msg = None
        self.free = None
        self.free_stamp = None
        self.pose = None
        self.goal = None  # (x, y, yaw | None)
        self.n_plans = 0
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.plan_pub = self.create_publisher(Path, "/nav/plan", latched)
        self.tree_pub = self.create_publisher(Marker, "/nav/rrt_tree", latched)
        self.info_pub = self.create_publisher(String, "/nav/plan_info", 10)
        self.create_subscription(OccupancyGrid, "/nav/map", self.on_map, latched)
        self.create_subscription(Odometry, "/nav/odom", self.on_odom, 10)
        self.create_subscription(PoseStamped, "/goal_pose", self.on_goal_pose, 10)
        self.create_subscription(PointStamped, "/nav/goal_point", self.on_goal_point, 10)
        self.create_subscription(Empty, "/nav/replan", lambda _m: self.plan(replan=True), 10)
        self.create_subscription(OccupancyGrid, "/nav/inaccesible", self.on_nogo, latched)
        os.makedirs(self.results_dir, exist_ok=True)
        self.csv_path = os.path.join(self.results_dir, "planes.csv")
        self.get_logger().info("RRT* listo. Metas en /goal_pose (RViz '2D Goal Pose') o /nav/goal_point")

    def on_map(self, m):
        self.map_msg = m

    def on_nogo(self, m):
        self.nogo_msg = m

    def nogo_mask(self, m):
        """Lugares inaccesibles (/nav/inaccesible) en la rejilla del mapa m, o None."""
        if self.nogo_msg is None:
            return None
        a, org, res = de_occupancy(self.nogo_msg)
        return muestrear(a, org, res, (m.info.height, m.info.width),
                         (m.info.origin.position.x, m.info.origin.position.y), m.info.resolution)

    def on_odom(self, m):
        self.pose = (m.pose.pose.position.x, m.pose.pose.position.y, yaw_from_quat(m.pose.pose.orientation))

    def on_goal_pose(self, m):
        self.goal = (m.pose.position.x, m.pose.position.y,
                     yaw_from_quat(m.pose.orientation) if self.use_goal_yaw else None)
        self.plan()

    def on_goal_point(self, m):
        self.goal = (m.point.x, m.point.y, None)
        self.plan()

    def free_mask(self):
        m = self.map_msg
        clave = (m.header.stamp.sec, m.header.stamp.nanosec, id(self.nogo_msg))
        if self.free is not None and self.free_stamp == clave:
            return self.free
        occ = np.array(m.data, dtype=np.int16).reshape(m.info.height, m.info.width)
        obstacle = occ >= self.occ_threshold
        if self.unknown_is_obstacle:
            obstacle |= occ < 0
        self.nogo = self.nogo_mask(m)
        if self.nogo is not None:
            obstacle |= self.nogo
        self.free = ~inflate(obstacle, int(math.ceil(self.robot_radius / m.info.resolution)))
        self.free_stamp = clave
        return self.free

    def plan(self, replan=False):
        if self.goal is None:
            return
        if self.map_msg is None or self.pose is None:
            self.info("sin mapa (/nav/map) o sin pose (/nav/odom): no puedo planear")
            return
        t0 = time.monotonic()
        free = self.free_mask()
        m = self.map_msg
        if self.nogo is not None:
            org, res = (m.info.origin.position.x, m.info.origin.position.y), m.info.resolution
            gi = (int((self.goal[1] - org[1]) / res), int((self.goal[0] - org[0]) / res))
            if 0 <= gi[0] < free.shape[0] and 0 <= gi[1] < free.shape[1] and self.nogo[gi]:
                self.plan_pub.publish(Path(header=self.header()))
                self.info("SIN RUTA a (%.2f, %.2f): lugar inaccesible (mueble, pared virtual o meta que ya falló; "
                          "se ve en RViz)" % (self.goal[0], self.goal[1]))
                return
        rrt = RRTStar(free, m.info.resolution, (m.info.origin.position.x, m.info.origin.position.y), **self.rrt_args)
        path = self.ruta_aprendida()
        if path is not None:
            largo = float(sum(np.hypot(*(b - a)) for a, b in zip(path[:-1], path[1:])))
            st = {"ok": True, "motivo": "ruta aprendida del mapeo", "iteraciones": 0, "nodos": len(path),
                  "largo_final_m": largo, "curvatura_max": 0.0}
        else:
            path = rrt.plan(self.pose[:2], self.goal[:2], start_yaw=self.pose[2], goal_yaw=self.goal[2])
            st = rrt.stats
            self.publish_tree(rrt)
        st["tiempo_total_s"] = time.monotonic() - t0
        self.n_plans += 1
        self.log_csv(st, replan)
        if path is None:
            self.plan_pub.publish(Path(header=self.header()))  # ruta vacía = detenerse
            self.info("SIN RUTA a (%.2f, %.2f): %s" % (self.goal[0], self.goal[1], st.get("motivo", "")))
            return
        msg = Path(header=self.header())
        for i, q in enumerate(path):
            ps = PoseStamped(header=msg.header)
            ps.pose.position.x, ps.pose.position.y = float(q[0]), float(q[1])
            nxt = path[min(i + 1, len(path) - 1)]
            prv = path[max(i - 1, 0)]
            set_quat(ps.pose.orientation, math.atan2(nxt[1] - prv[1], nxt[0] - prv[0]))
            msg.poses.append(ps)
        if self.goal[2] is not None:
            set_quat(msg.poses[-1].pose.orientation, self.goal[2])
        self.plan_pub.publish(msg)
        if st.get("motivo") == "ruta aprendida del mapeo":
            self.info("%s: %.2f m por la ruta aprendida del mapeo" % ("Re-plan" if replan else "Plan", st["largo_final_m"]))
        else:
            self.info("%s: %.2f m, %d iter, %d nodos, %.2f s, curvatura máx %.2f 1/m" % (
                "Re-plan" if replan else "Plan", st["largo_final_m"], st["iteraciones"], st["nodos"],
                st["tiempo_total_s"], st["curvatura_max"]))

    def ruta_aprendida(self, cerca=0.45, cerca_meta=0.40, maximo=6.0):
        """Puntos de la trayectoria del mapeo desde el carro hasta la meta, si ambos están sobre ella y la meta queda
        adelante (en el sentido en que se recorrió). None si no aplica."""
        if self.tray is None:
            return None
        T, s = self.tray, self.tray_s
        x, y, th = self.pose
        d0 = np.hypot(T[:, 0] - x, T[:, 1] - y)
        mismo = np.abs(np.arctan2(np.sin(T[:, 2] - th), np.cos(T[:, 2] - th))) < math.radians(75)
        c0 = np.nonzero((d0 < cerca) & mismo)[0]
        gx, gy = self.goal[0], self.goal[1]
        d1 = np.hypot(T[:, 0] - gx, T[:, 1] - gy)
        c1 = np.nonzero(d1 < cerca_meta)[0]
        if len(c0) == 0 or len(c1) == 0:
            return None
        mejor = None
        for i0 in c0[np.argsort(d0[c0])][:30]:
            adelante = c1[(s[c1] > s[i0] + 0.05) & (s[c1] - s[i0] < maximo)]
            if len(adelante):
                i1 = int(adelante[np.argmin(d1[adelante])])
                if mejor is None or d0[i0] + d1[i1] < mejor[2]:
                    mejor = (int(i0), i1, d0[i0] + d1[i1])
        if mejor is None:
            return None
        i0, i1, _ = mejor
        h = np.array([math.cos(th), math.sin(th)])
        pts = [np.array([x, y])]
        for k in range(i0, i1 + 1):
            q = T[k, :2]
            if np.dot(q - pts[0], h) < 0.05 and len(pts) == 1:
                continue                         # no regresar a puntos que el carro ya dejó atrás
            if np.hypot(*(q - pts[-1])) >= 0.10:
                pts.append(q.copy())
        g = np.array([gx, gy])
        if np.hypot(*(g - pts[-1])) > 0.03:
            pts.append(g)
        return pts if len(pts) >= 2 else None

    def header(self):
        from std_msgs.msg import Header
        return Header(stamp=self.get_clock().now().to_msg(), frame_id=self.map_frame)

    def publish_tree(self, rrt):
        mk = Marker(header=self.header(), ns="rrt", id=0, type=Marker.LINE_LIST, action=Marker.ADD)
        mk.scale.x = 0.01
        mk.color.r, mk.color.g, mk.color.b, mk.color.a = 0.3, 0.6, 1.0, 0.6
        mk.pose.orientation.w = 1.0
        if rrt.tree is not None:
            pts, parent = rrt.tree
            for i in range(1, len(pts)):
                if parent[i] >= 0:
                    a, b = pts[parent[i]], pts[i]
                    mk.points.append(Point(x=float(a[0]), y=float(a[1])))
                    mk.points.append(Point(x=float(b[0]), y=float(b[1])))
        self.tree_pub.publish(mk)

    def log_csv(self, st, replan):
        new = not os.path.exists(self.csv_path)
        cols = ["fecha", "replan", "inicio_x", "inicio_y", "inicio_yaw", "meta_x", "meta_y", "meta_yaw", "ok", "motivo",
                "iteraciones", "nodos", "primera_solucion_iter", "tiempo_s", "tiempo_total_s", "largo_rrt_m",
                "largo_final_m", "curvatura_max"]
        row = {"fecha": time.strftime("%Y-%m-%d %H:%M:%S"), "replan": int(replan),
               "inicio_x": self.pose[0], "inicio_y": self.pose[1], "inicio_yaw": self.pose[2],
               "meta_x": self.goal[0], "meta_y": self.goal[1], "meta_yaw": self.goal[2] if self.goal[2] is not None else "",
               **{k: st.get(k, "") for k in cols[8:]}}
        with open(self.csv_path, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            if new:
                w.writeheader()
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items()})

    def info(self, text):
        self.get_logger().info(text)
        self.info_pub.publish(String(data=text))


def main():
    rclpy.init()
    n = PlannerNode()
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass
    finally:
        n.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
