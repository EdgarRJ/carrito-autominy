"""Nodo seguidor: pure pursuit sobre /nav/plan con paro de seguridad por LiDAR (y por persona, con YOLO).

Entradas:  /nav/plan (Path), /nav/odom (pose filtrada), /sensors/scan, /yolo/persona (Bool, opcional),
           /sensors/speed (velocidad medida en las ruedas, opcional: limita la velocidad real)
Salidas:   /actuators/speed_normalized, /actuators/steering_normalized (solo mientras sigue una ruta)
           /nav/estado (String), /nav/carrot (PointStamped), /nav/goal_reached (Bool), /nav/replan (Empty)
Servicio:  /nav/cancelar (Trigger)
Métricas:  una fila por meta en <results_dir>/metas.csv
"""
import csv
import math
import os
import time

import numpy as np
import rclpy
from autominy_msgs.msg import NormalizedSpeedCommand, NormalizedSteeringCommand, Speed
from geometry_msgs.msg import PointStamped, PoseStamped
from nav_msgs.msg import Odometry, Path
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool, Empty, String
from std_srvs.srv import Trigger

from .geom import wrap, yaw_from_quat
from .lidar import sin_carro


class FollowerNode(Node):
    def __init__(self):
        super().__init__("follower_nav")
        p = self.declare_parameter
        self.map_frame = p("map_frame", "orb_map").value
        self.wheelbase = p("wheelbase", 0.255).value
        self.max_left = p("max_left_steering_angle_rad", 0.512).value
        self.max_right = p("max_right_steering_angle_rad", 0.498).value
        self.max_steer_norm = p("max_steering_normalized", 0.9).value
        self.steering_sign = p("steering_sign", 1.0).value
        self.speed_sign = p("speed_sign", 1.0).value
        self.cruise = p("cruise_speed", 0.12).value
        self.min_speed = p("min_speed", 0.07).value
        self.reverse_speed = p("reverse_speed", 0.08).value
        # El carro convierte m/s a PWM como v*189.4 + 21: ese +21 ayuda al ir adelante y ESTORBA en reversa
        # (reverse_speed 0.08 daría PWM -9, contra +51 de frente). Aquí se compensa.
        self.reverse_offset = p("reverse_offset", 0.0).value
        # El carro no controla la velocidad: manda una potencia fija al motor. Al corregir la ruta (retroceder, dar la
        # vuelta) cambiaba de sentido de golpe y en reversa iba más rápido que de frente (8-dic: 0.17 contra 0.15 m/s,
        # picos de 0.6). Ahora: rampa al acelerar, pausa al cambiar de sentido y tope con la velocidad medida.
        self.maneuver_speed = p("maneuver_speed", 0.07).value      # de frente, al dar la vuelta
        self.accel = p("speed_ramp", 0.25).value                   # cuánto puede subir la orden por segundo
        self.flip_pause = p("direction_change_pause", 0.5).value   # s detenido antes de cambiar de sentido
        self.cap_follow = p("max_measured_speed", 0.25).value      # m/s reales siguiendo la ruta
        self.cap_maneuver = p("max_measured_speed_maneuver", 0.15).value   # m/s reales al retroceder o dar la vuelta
        self.speed_timeout = p("speed_timeout", 0.3).value
        self.cmd, self.t_send, self.last_dir, self.flip_t = 0.0, time.monotonic(), 0, None
        self.v_meas, self.v_meas_t = 0.0, -1e9
        self.curv_gain = p("curvature_speed_gain", 0.5).value
        self.lookahead = p("lookahead", 0.40).value
        self.goal_tol = p("goal_tolerance", 0.15).value
        self.goal_stop_ahead = p("goal_stop_ahead", 0.03).value  # parar cuando falte esto hacia adelante (lo que tarda en frenar)
        self.slow_radius = p("slow_radius", 0.6).value
        self.replan_dev = p("replan_deviation", 0.45).value
        self.pose_timeout = p("pose_timeout", 0.5).value
        # Seguridad con LiDAR (marco base_link: origen en el eje trasero)
        self.front_x = p("front_x", 0.33).value     # defensa delantera
        self.rear_x = p("rear_x", 0.08).value       # defensa trasera
        self.half_width = p("half_width", 0.11).value
        self.safety_margin = p("safety_margin", 0.05).value
        # Espacio libre que se exige delante y detrás de las defensas. El freno de fábrica del carro se ajusta a lo
        # mismo (freno_fabrica.py), para que el carro no se quede empujando contra él en lugares estrechos.
        self.clear_front = p("clear_front", 0.25).value
        self.clear_back = p("clear_back", 0.25).value
        self.replan_after = p("replan_after_blocked_s", 2.0).value
        self.estop_cone = p("estop_cone", 0.35).value       # medio ángulo, como el de fábrica (angle_front 0.7)
        self.back_min = p("estop_back_min", 0.28).value      # atrás, más cerca de esto el LiDAR ve al propio carro
        self.recover_distance = p("recover_distance", 0.50).value
        self.max_recoveries = p("max_recoveries", 4).value
        self.stuck_time = p("stuck_time", 4.0).value
        self.laser = p("fallback_base_to_laser", [0.14, 0.0, math.pi]).value
        self.scan_timeout = p("scan_timeout", 0.6).value       # sin LiDAR reciente no se avanza
        self.person_timeout = p("person_timeout", 1.5).value   # si YOLO deja de avisar, ya no cuenta
        self.stop_on_person = p("stop_on_person", True).value
        self.results_dir = os.path.expanduser(p("results_dir", "~/carrito_nav/resultados").value)
        os.makedirs(self.results_dir, exist_ok=True)

        self.path = None
        self.pending = False      # hay una meta pedida cuya ruta todavía no llega
        self.goal_yaw = None
        self.idx = 0
        self.pose = None
        self.pose_time = None
        self.scan_pts = None
        self.person = False
        self.person_t = self.scan_t = -1e9
        self.reversing = False
        self.turn_side, self.turn_dir, self.turn_from = 1.0, -1, None
        self.turn_target, self.turn_t0 = None, 0.0
        self.turn_timeout = p("turn_timeout", 40.0).value
        self.turn_max = p("turn_max_distance", 0.9).value   # m por tramo al dar la vuelta
        self.recover_from = None      # pose donde empezó a retroceder
        self.recover_t0 = 0.0
        self.moved_pose = None        # última pose en la que sí avanzó
        self.moved_time = 0.0
        self.best_d = math.inf
        self.blocked_since = None
        self.last_replan = 0.0
        self.trial = None

        self.speed_pub = self.create_publisher(NormalizedSpeedCommand, "/actuators/speed_normalized", 10)
        self.steer_pub = self.create_publisher(NormalizedSteeringCommand, "/actuators/steering_normalized", 10)
        self.state_pub = self.create_publisher(String, "/nav/estado", 10)
        self.carrot_pub = self.create_publisher(PointStamped, "/nav/carrot", 10)
        self.reached_pub = self.create_publisher(Bool, "/nav/goal_reached", 10)
        self.replan_pub = self.create_publisher(Empty, "/nav/replan", 10)
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        # antes que la ruta: solo se acepta una ruta si alguien pidió la meta y no se canceló
        self.create_subscription(PoseStamped, "/goal_pose", self.on_goal, 10)
        self.create_subscription(PointStamped, "/nav/goal_point", self.on_goal, 10)
        self.create_subscription(Path, "/nav/plan", self.on_plan, latched)
        self.create_subscription(Odometry, "/nav/odom", self.on_odom, 20)
        self.create_subscription(LaserScan, p("scan_topic", "/sensors/scan").value, self.on_scan, qos_profile_sensor_data)
        self.create_subscription(Bool, "/yolo/persona", self.on_person, 10)
        self.create_subscription(Speed, "/sensors/speed", self.on_speed, qos_profile_sensor_data)
        self.create_service(Trigger, "/nav/cancelar", self.on_cancel)
        self.create_timer(1.0 / p("rate_hz", 20.0).value, self.control)
        self.status = "en espera"
        self.create_timer(0.5, lambda: self.state_pub.publish(String(data=self.status)))

    # ---------- entradas ----------
    def on_goal(self, _m):
        self.pending = True

    def on_plan(self, m):
        # El planificador tarda ~1.5 s y no se entera de /nav/cancelar: sin esto, una ruta que llega después del alto
        # (o la última guardada, al reiniciar este nodo) hacía arrancar al carro.
        if not self.pending and self.path is None:
            self.get_logger().warn("Ruta ignorada: no hay meta vigente (se canceló o es vieja)")
            return
        self.pending = False
        if not m.poses:
            if self.path is not None:
                self.finish("sin_ruta")
            return
        pts = np.array([[q.pose.position.x, q.pose.position.y] for q in m.poses])
        new_goal = self.trial is None or np.hypot(*(pts[-1] - self.trial["meta"][:2])) > 0.05
        self.path = pts
        self.goal_yaw = yaw_from_quat(m.poses[-1].pose.orientation)
        self.idx = 0
        self.reversing = False
        self.recover_from = None
        self.blocked_since = None
        self.moved_pose = None
        self.best_d = math.inf
        if new_goal:
            self.trial = {"inicio": time.time(), "meta": (pts[-1][0], pts[-1][1], self.goal_yaw),
                          "largo_plan": float(np.sum(np.hypot(*np.diff(pts, axis=0).T))), "recorrido": 0.0,
                          "replans": 0, "paros": 0, "retrocesos": 0, "prev": None}
        else:
            self.trial["replans"] += 1
        self.status = "siguiendo ruta (%d puntos)" % len(pts)
        self.check_rivals()

    def check_rivals(self):
        """'mando' publica ceros todo el tiempo aunque no se toque: con él abierto el carro avanza a tirones."""
        otros = {i.node_name for i in self.get_publishers_info_by_topic("/actuators/speed_normalized")}
        otros -= {self.get_name(), "vigilante_nav", "freno_nav", "_CREATE_PUBLISHER_INFO_ENTRY_"}
        if otros:
            self.get_logger().error("¡OTRO NODO manda velocidad (%s)! Ciérralo (¿mando, nav?)" % ", ".join(sorted(otros)))

    def on_odom(self, m):
        self.pose = (m.pose.pose.position.x, m.pose.pose.position.y, yaw_from_quat(m.pose.pose.orientation))
        self.pose_time = self.get_clock().now()
        if self.trial is not None and self.path is not None:
            if self.trial["prev"] is not None:
                self.trial["recorrido"] += math.hypot(self.pose[0] - self.trial["prev"][0], self.pose[1] - self.trial["prev"][1])
            self.trial["prev"] = self.pose

    def on_scan(self, m):
        self.scan_t = time.monotonic()
        r = sin_carro(m.ranges, m.angle_min, m.angle_increment, self.laser[2])
        a = m.angle_min + m.angle_increment * np.arange(r.size)
        ok = np.isfinite(r) & (r > max(m.range_min, 0.05)) & (r < 2.0)
        lx, ly, lth = self.laser
        x = lx + r[ok] * np.cos(a[ok] + lth)
        y = ly + r[ok] * np.sin(a[ok] + lth)
        self.scan_pts = np.stack([x, y], axis=1)

    def on_speed(self, m):
        self.v_meas, self.v_meas_t = float(m.value), time.monotonic()

    def speed_fresh(self):
        return time.monotonic() - self.v_meas_t < self.speed_timeout

    def on_person(self, m):
        self.person, self.person_t = bool(m.data), time.monotonic()

    def on_cancel(self, req, res):
        waiting, self.pending = self.pending, False
        if self.path is None:
            res.success = waiting
            res.message = "meta cancelada antes de arrancar" if waiting else "no hay ruta activa"
        else:
            self.finish("cancelada")
            res.success, res.message = True, "ruta cancelada"
        return res

    # ---------- control ----------
    def shape(self, v, cap):
        """Suaviza la orden: frenar es inmediato; acelerar, en rampa; cambiar de sentido, solo tras detenerse."""
        now = time.monotonic()
        dt = min(max(now - self.t_send, 0.0), 0.1)
        self.t_send = now
        if v != 0.0:
            d = 1 if v > 0 else -1
            if self.last_dir and d != self.last_dir:
                if self.flip_t is None:
                    self.flip_t = now
                rodando = self.speed_fresh() and abs(self.v_meas) > 0.04
                if now - self.flip_t < self.flip_pause or (rodando and now - self.flip_t < 2.0):
                    v = 0.0
                else:
                    self.flip_t, self.last_dir = None, d
            else:
                self.flip_t, self.last_dir = None, d
        if v != 0.0 and abs(v) > abs(self.cmd):
            v = math.copysign(min(abs(v), abs(self.cmd) + self.accel * dt), v)
        if v != 0.0 and cap is not None and self.speed_fresh() and abs(self.v_meas) > cap:
            v = 0.0           # va más rápido de lo permitido: se suelta el motor hasta que baje
        self.cmd = v
        return v

    def send(self, speed, steer, cap=None):
        speed = self.shape(speed, cap)
        st = self.get_clock().now().to_msg()
        s = NormalizedSpeedCommand()
        s.header.stamp = st
        if speed < 0.0:
            speed -= self.reverse_offset
        s.value = float(self.speed_sign * speed)
        d = NormalizedSteeringCommand()
        d.header.stamp = st
        d.value = float(self.steering_sign * steer)
        self.speed_pub.publish(s)
        self.steer_pub.publish(d)

    def blocked(self, forward):
        if self.scan_pts is None:
            return False
        x, y = self.scan_pts[:, 0], self.scan_pts[:, 1]
        w = self.half_width + self.safety_margin
        # caja del ancho del carro con clear_front/clear_back de largo, más el mismo cono que el freno de fábrica
        if forward:
            box = (x > self.front_x - 0.05) & (x < self.front_x + self.clear_front) & (np.abs(y) < w)
        else:
            box = (x < -self.rear_x + 0.05) & (x > -self.rear_x - self.clear_back) & (np.abs(y) < w)
        dx, dy = x - self.laser[0], y - self.laser[1]
        r, a = np.hypot(dx, dy), np.abs(np.arctan2(dy, dx))
        if forward:
            cone = (r <= self.front_x - self.laser[0] + self.clear_front) & (a < self.estop_cone)
        else:
            cone = (r > self.back_min) & (r <= self.laser[0] + self.rear_x + self.clear_back) & (a > math.pi - self.estop_cone)
        return int(np.count_nonzero(box)) >= 2 or bool(np.any(cone))

    def recover(self, why):
        """Retrocede un tramo recto y vuelve a planear. Con los intentos agotados, abandona la meta."""
        if self.trial["retrocesos"] >= self.max_recoveries:
            self.get_logger().warn("Meta abandonada tras %d retrocesos (%s)" % (self.trial["retrocesos"], why))
            self.finish("bloqueado")
            return
        self.trial["retrocesos"] += 1
        self.recover_from, self.recover_t0 = self.pose, time.monotonic()
        self.reversing = False
        self.blocked_since = None
        self.get_logger().info("Retrocedo %.2f m: %s" % (self.recover_distance, why))

    def recover_step(self):
        d = math.hypot(self.pose[0] - self.recover_from[0], self.pose[1] - self.recover_from[1])
        if d >= self.recover_distance or self.blocked(forward=False) or time.monotonic() - self.recover_t0 > 8.0:
            self.send(0.0, 0.0)
            self.recover_from = None
            self.moved_pose = None
            self.request_replan("después de retroceder %.2f m" % d)
            return
        self.send(-self.reverse_speed, 0.0, cap=self.cap_maneuver)
        self.status = "retrocediendo (%.2f m)" % d

    def bearing(self, q):
        return wrap(math.atan2(q[1] - self.pose[1], q[0] - self.pose[0]) - self.pose[2])

    def turn_step(self, x, y):
        t = self.turn_target
        if abs(self.bearing(t)) < math.radians(40) or math.hypot(t[0] - x, t[1] - y) < 0.25:
            self.send(0.0, 0.0)
            self.reversing = False
            self.moved_pose = None
            self.request_replan("ya dio la vuelta")   # ruta nueva que salga derecho desde aquí
            return
        if time.monotonic() - self.turn_t0 > self.turn_timeout:
            self.recover("no logró dar la vuelta en %.0f s" % self.turn_timeout)
            return
        fwd = self.turn_dir > 0
        far = math.hypot(x - self.turn_from[0], y - self.turn_from[1]) > self.turn_max
        if far or self.blocked(forward=fwd) or self.stuck():
            if self.blocked(forward=not fwd):
                self.send(0.0, 0.0)
                self.status = "sin espacio para dar la vuelta"
                self.recover(self.status)
                return
            self.turn_dir, self.turn_from, self.moved_pose = -self.turn_dir, self.pose, None
            fwd = not fwd
        # en reversa, girar al revés lleva la nariz al objetivo
        self.send(self.maneuver_speed if fwd else -self.reverse_speed, self.turn_dir * self.turn_side * self.max_steer_norm,
                  cap=self.cap_maneuver)
        self.status = "dando la vuelta (%s)" % ("adelante" if fwd else "reversa")

    def stuck(self):
        """True si se le manda avanzar y lleva stuck_time s sin moverse (p. ej. lo detuvo el freno del carro)."""
        now = time.monotonic()
        if self.moved_pose is None or math.hypot(self.pose[0] - self.moved_pose[0], self.pose[1] - self.moved_pose[1]) > 0.04:
            self.moved_pose, self.moved_time = self.pose, now
        return now - self.moved_time > self.stuck_time

    def control(self):
        if self.path is None:
            return
        if self.pose is None or (self.get_clock().now() - self.pose_time).nanoseconds * 1e-9 > self.pose_timeout:
            self.send(0.0, 0.0)
            self.status = "SIN POSE (/nav/odom): detenido"
            return
        if time.monotonic() - self.scan_t > self.scan_timeout:
            self.send(0.0, 0.0)
            self.status = "SIN LIDAR (/sensors/scan): detenido"
            return
        x, y, th = self.pose
        pts = self.path
        d_goal = math.hypot(pts[-1][0] - x, pts[-1][1] - y)
        if d_goal < self.goal_tol:
            # dentro de la tolerancia: seguir hasta el punto más cercano, para no parar siempre en la orilla del círculo
            ahead = math.cos(th) * (pts[-1][0] - x) + math.sin(th) * (pts[-1][1] - y)
            self.best_d = min(self.best_d, d_goal)
            if ahead < self.goal_stop_ahead or d_goal > self.best_d + 0.01 or self.reversing \
                    or self.recover_from is not None or self.blocked(forward=True):
                self.finish("ok")
                return
        elif self.best_d < math.inf:      # entró al círculo y se salió: también cuenta como llegada
            self.finish("ok")
            return
        if self.recover_from is not None:
            self.recover_step()
            return
        # avance monotónico sobre la ruta
        w = pts[self.idx:min(self.idx + 60, len(pts))]
        dists = np.hypot(w[:, 0] - x, w[:, 1] - y)
        self.idx += int(np.argmin(dists))
        cross = float(dists.min())
        if cross > self.replan_dev and time.monotonic() - self.last_replan > 3.0:
            self.request_replan("desvío de %.2f m" % cross)
        # punto objetivo (zanahoria) a distancia >= lookahead
        rest = np.hypot(pts[self.idx:, 0] - x, pts[self.idx:, 1] - y)
        far = np.nonzero(rest >= self.lookahead)[0]
        tgt = pts[self.idx + far[0]] if far.size else pts[-1]
        c, s = math.cos(th), math.sin(th)
        dx, dy = tgt[0] - x, tgt[1] - y
        xr, yr = c * dx + s * dy, -s * dx + c * dy
        alpha = math.atan2(yr, xr)
        self.carrot_pub.publish(PointStamped(header=self.hdr(), point=self.pt(tgt)))

        # meta detrás del carro: vuelta en tres tiempos (reversa, adelante, reversa...) hasta que quede al frente
        if not self.reversing and abs(alpha) > math.radians(110):
            self.reversing = True
            # punto fijo, 1 m más adelante en la ruta: si se persiguiera la zanahoria, cambiaría de lado a cada instante
            arc = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(pts[self.idx:], axis=0).T))])
            self.turn_target = pts[self.idx + min(int(np.searchsorted(arc, 1.0)), len(arc) - 1)]
            self.turn_side = math.copysign(1.0, self.bearing(self.turn_target))
            self.turn_t0 = time.monotonic()
            self.turn_dir = 1 if self.blocked(forward=False) else -1
            self.turn_from, self.moved_pose = self.pose, None
        if self.reversing:
            self.turn_step(x, y)
            return

        L = max(math.hypot(xr, yr), 1e-3)
        kappa = 2.0 * yr / (L * L)
        delta = math.atan(self.wheelbase * kappa)
        steer = delta / self.max_left if delta >= 0 else delta / self.max_right
        steer = max(-self.max_steer_norm, min(self.max_steer_norm, steer))
        speed = self.cruise / (1.0 + self.curv_gain * abs(kappa))
        if d_goal < self.slow_radius:
            speed *= max(0.4, d_goal / self.slow_radius)
        speed = max(self.min_speed, speed)

        stop_reason = None
        if self.blocked(forward=True):
            stop_reason = "obstáculo adelante"
        elif self.stop_on_person and self.person and time.monotonic() - self.person_t < self.person_timeout:
            stop_reason = "persona detectada (YOLO)"
        if stop_reason:
            self.send(0.0, steer)
            if self.blocked_since is None:
                self.blocked_since = time.monotonic()
                if self.trial:
                    self.trial["paros"] += 1
            elif time.monotonic() - self.blocked_since > self.replan_after and stop_reason.startswith("obst"):
                self.recover(stop_reason)
                return
            self.status = "DETENIDO: " + stop_reason
            return
        self.blocked_since = None
        if self.stuck():
            self.recover("no avanza (¿freno de emergencia del carro?)")
            return
        self.send(speed, steer, cap=self.cap_follow)
        self.status = "siguiendo: meta a %.2f m, v=%.2f, dir=%.2f" % (d_goal, speed, steer)

    def request_replan(self, why):
        self.last_replan = time.monotonic()
        self.get_logger().info("Pido re-plan: " + why)
        self.replan_pub.publish(Empty())

    def finish(self, result):
        for _ in range(3):
            self.send(0.0, 0.0)
        t = self.trial
        if t is not None and self.pose is not None:
            ex, ey = self.pose[0] - t["meta"][0], self.pose[1] - t["meta"][1]
            eyaw = wrap(self.pose[2] - t["meta"][2]) if t["meta"][2] is not None else float("nan")
            row = {"fecha": time.strftime("%Y-%m-%d %H:%M:%S"), "resultado": result,
                   "meta_x": t["meta"][0], "meta_y": t["meta"][1], "meta_yaw": t["meta"][2],
                   "final_x": self.pose[0], "final_y": self.pose[1], "final_yaw": self.pose[2],
                   "error_pos_m": math.hypot(ex, ey), "error_yaw_deg": math.degrees(eyaw),
                   "duracion_s": time.time() - t["inicio"], "largo_plan_m": t["largo_plan"],
                   "recorrido_m": t["recorrido"], "replans": t["replans"], "paros": t["paros"], "retrocesos": t["retrocesos"]}
            path = os.path.join(self.results_dir, "metas.csv")
            new = not os.path.exists(path)
            with open(path, "a", newline="") as f:
                wr = csv.DictWriter(f, fieldnames=list(row))
                if new:
                    wr.writeheader()
                wr.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items()})
            self.get_logger().info("Meta %s: error %.3f m, %.1f°, %.1f s" % (
                result, row["error_pos_m"], row["error_yaw_deg"], row["duracion_s"]))
        self.reached_pub.publish(Bool(data=(result == "ok")))
        self.status = "meta alcanzada" if result == "ok" else "detenido (%s)" % result
        self.path = None
        self.trial = None

    def hdr(self):
        from std_msgs.msg import Header
        return Header(stamp=self.get_clock().now().to_msg(), frame_id=self.map_frame)

    @staticmethod
    def pt(q):
        from geometry_msgs.msg import Point
        return Point(x=float(q[0]), y=float(q[1]))


def main():
    rclpy.init()
    n = FollowerNode()
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass
    finally:
        if n.path is not None:
            n.send(0.0, 0.0)
        n.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
