"""Mapeo autónomo por fronteras: alternativa a manejar con el mando mientras se hace un mapa nuevo.

Corre junto al mapeo (nav.launch modo:=explorar = mapear + planificador + seguidor + este nodo). No mueve el carro
directamente: solo elige metas y se las pasa al planificador (RRT*) por /nav/goal_point. Todos los frenos del
seguidor y del carro siguen igual.

Ciclo: en la rejilla que va creciendo (/nav/map) busca fronteras (libre conocido junto a desconocido), elige la mejor
meta alcanzable (explorar.candidatas), la manda y vigila: si llega, si ya se descubrió lo que había ahí, si falla o si
no avanza (la veta y elige otra). Cuando no quedan fronteras alcanzables vuelve al inicio (opcional) y guarda el mapa 2D.
El mapa de ORB-SLAM3 se guarda como siempre, con ./carro.sh terminar.

Seguridad:
  - Si alguien frena (./carro.sh freno o /nav/cancelar desde fuera), el explorador se PAUSA y no vuelve a arrancar solo.
    Seguir: ./carro.sh explorar continuar  (o el servicio /nav/explorar/continuar).
  - Si ORB-SLAM3 pierde el seguimiento, detiene la ruta; si no se recupera, regresa despacio a donde sí lo tenía.
  - Límite de tiempo total.

Entradas:  /nav/map, /nav/odom, /nav/inaccesible (opcional), /nav/goal_reached, /nav/estado, /nav/plan_info,
           /orbslam3/state
Salidas:   /nav/goal_point, /nav/exploracion (MarkerArray para RViz), /nav/explorador/estado (String)
Servicios: /nav/explorar/pausar, /nav/explorar/continuar, /nav/explorar/terminar (Trigger)
Registro:  <results_dir>/exploracion.csv (una fila por meta) y un resumen en el log al terminar.
"""
import csv
import math
import os
import time

import numpy as np
import rclpy
from geometry_msgs.msg import Point, PointStamped
from nav_msgs.msg import OccupancyGrid, Odometry
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import Bool, ColorRGBA, Int32, String
from std_srvs.srv import Trigger
from visualization_msgs.msg import Marker, MarkerArray

from .explorar import Candidata, area_conocida, candidatas, sigue_siendo_frontera
from .geom import yaw_from_quat
from .inaccesible import de_occupancy, muestrear

ORB_OK = (2, 5)


class Explorador(Node):
    def __init__(self):
        super().__init__("explorador_nav")
        p = self.declare_parameter
        self.frame = p("map_frame", "orb_map").value
        self.periodo = p("periodo_s", 1.0).value
        self.radio_carro = p("robot_radius", 0.20).value          # el mismo margen que el planificador
        self.min_largo = p("min_frontera_m", 0.4).value            # fronteras más cortas son ruido
        self.acercamiento = p("acercamiento_m", 0.6).value         # qué tan cerca de la frontera se pone la meta
        self.min_dist = p("min_dist_m", 0.8).value                 # metas más cerca que esto no descubren nada
        self.peso_giro = p("peso_giro", 1.0).value                 # m de camino que "cuesta" una meta justo atrás
        self.llegada = p("llegada_m", 0.35).value                  # con esto basta: no hace falta afinar
        self.radio_veto = p("radio_veto_m", 0.5).value
        self.sin_avance_s = p("sin_avance_s", 30.0).value
        self.max_meta_s = p("max_meta_s", 120.0).value
        self.max_total_s = p("max_total_s", 1200.0).value
        self.radio_max = p("radio_max_m", 0.0).value               # > 0: no ir más lejos que esto del inicio
        self.fin_tras = p("fin_tras_evaluaciones", 4).value       # evaluaciones seguidas sin fronteras para terminar
        self.volver_inicio = p("volver_inicio", True).value
        # Al acabar, regresar por el mismo camino en sentido contrario: la cámara solo ve al frente y ORB-SLAM3 necesita
        # haber visto cada pasillo en los dos sentidos para ubicarse después (CARRO_REAL.md, paso 4). Si es false,
        # regresa al inicio por el camino más corto.
        self.regreso_por_camino = p("regreso_por_el_camino", True).value
        self.paso_regreso = p("paso_regreso_m", 1.2).value
        self.max_regreso_s = p("max_regreso_s", 900.0).value
        self.huella = []               # por dónde pasó (cada 0.4 m), para el regreso
        self.guardar = p("guardar_al_terminar", True).value
        self.orb_gracia = p("orb_gracia_s", 1.5).value
        self.orb_espera = p("orb_espera_s", 4.0).value             # quieto esperando a ORB antes de regresar
        self.orb_max = p("orb_max_s", 60.0).value                  # perdido más que esto: se detiene la exploración
        self.orb_max_veces = p("orb_max_veces", 3).value           # tantas pérdidas: se detiene la exploración
        self.orb_veces = 0
        self.max_atorado = p("max_atorado", 3).value               # metas seguidas sin poder moverse: pausa y pide ayuda
        self.atorado = 0
        self.usar_orb = p("usar_orb", True).value
        self.espera_inicial = p("espera_inicial_s", 3.0).value
        self.results_dir = os.path.expanduser(p("results_dir", "~/carrito_nav/resultados").value)
        os.makedirs(self.results_dir, exist_ok=True)
        self.csv_path = os.path.join(self.results_dir, "exploracion.csv")

        self.map_msg = self.nogo_msg = None
        self.pose = None
        self.orb_state, self.orb_t, self.orb_bien_t = None, 0.0, time.monotonic()
        self.orb_poses = []            # poses recientes con ORB bien: a donde regresar si se pierde
        self.estado = "esperando"
        self.pausa = False
        self.meta = None               # dict de la meta actual
        self.vetadas = []
        self.inicio = None
        self.t0 = None
        self.recorrido, self.prev = 0.0, None
        self.sin_fronteras = 0
        self.metas_ok = self.metas_mal = 0
        self.propio_cancel = 0.0       # momento en que el explorador mismo canceló (para no confundirlo con el freno)
        self.ultimo_estado_seg = ""
        self.plan_info = ("", 0.0)
        self.terminando = False
        self.cache = None

        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(OccupancyGrid, "/nav/map", lambda m: setattr(self, "map_msg", m), latched)
        self.create_subscription(OccupancyGrid, "/nav/inaccesible", lambda m: setattr(self, "nogo_msg", m), latched)
        self.create_subscription(Odometry, "/nav/odom", self.on_odom, 20)
        self.create_subscription(Bool, "/nav/goal_reached", self.on_reached, 10)
        self.create_subscription(String, "/nav/estado", self.on_estado_seguidor, 10)
        self.create_subscription(String, "/nav/plan_info", lambda m: setattr(self, "plan_info", (m.data, time.monotonic())), 10)
        self.create_subscription(Int32, "/orbslam3/state", self.on_orb, 10)
        self.goal_pub = self.create_publisher(PointStamped, "/nav/goal_point", 10)
        self.mk_pub = self.create_publisher(MarkerArray, "/nav/exploracion", latched)
        self.st_pub = self.create_publisher(String, "/nav/explorador/estado", 10)
        self.cancel = self.create_client(Trigger, "/nav/cancelar")
        self.guardar_cli = self.create_client(Trigger, "/nav/guardar_mapa")
        self.limpiar_cli = self.create_client(Trigger, "/nav/inaccesible_limpiar_camino")
        self.reintentos_regreso = p("reintentos_regreso", 3).value
        self.espera_regreso_s = p("espera_regreso_s", 4.0).value
        self.create_service(Trigger, "/nav/explorar/pausar", self.srv_pausar)
        self.create_service(Trigger, "/nav/explorar/continuar", self.srv_continuar)
        self.create_service(Trigger, "/nav/explorar/terminar", self.srv_terminar)
        self.create_timer(self.periodo, self.ciclo)
        self.create_timer(1.0, lambda: self.st_pub.publish(String(data=self.estado)))
        self.t_arranque = time.monotonic()
        self.get_logger().info("Explorador listo: espero mapa, pose y ORB-SLAM3. Pausar: ./carro.sh freno")

    # ---------- entradas ----------
    def on_odom(self, m):
        p = m.pose.pose
        self.pose = (p.position.x, p.position.y, yaw_from_quat(p.orientation))
        if self.prev is not None and self.t0 is not None:
            self.recorrido += math.hypot(self.pose[0] - self.prev[0], self.pose[1] - self.prev[1])
        self.prev = self.pose
        if self.t0 is not None and not self.terminando and \
                (not self.huella or math.hypot(self.pose[0] - self.huella[-1][0], self.pose[1] - self.huella[-1][1]) > 0.4):
            self.huella.append(self.pose[:2])
        if self.orb_bien():
            if not self.orb_poses or math.hypot(self.pose[0] - self.orb_poses[-1][0], self.pose[1] - self.orb_poses[-1][1]) > 0.2:
                self.orb_poses = (self.orb_poses + [self.pose])[-60:]

    def on_orb(self, m):
        self.orb_state, self.orb_t = m.data, time.monotonic()
        if m.data in ORB_OK:
            self.orb_bien_t = self.orb_t

    def orb_bien(self):
        if not self.usar_orb:
            return True
        return self.orb_state in ORB_OK and time.monotonic() - self.orb_t < 1.0

    def on_reached(self, m):
        if self.meta is None or time.monotonic() - self.meta["t"] < 0.5:
            return
        self.meta["resultado_seguidor"] = "ok" if m.data else "falla"

    def on_estado_seguidor(self, m):
        s = m.data
        if s.startswith("detenido (cancelada)") and self.ultimo_estado_seg != s:
            if time.monotonic() - self.propio_cancel > 3.0 and self.estado != "terminado" and not self.pausa:
                self.pausar("alguien frenó el carro (freno o /nav/cancelar)")
        self.ultimo_estado_seg = s

    # ---------- servicios ----------
    def pausar(self, por):
        self.pausa = True
        if self.meta is not None:
            self.meta = None
        self.estado = "PAUSADO: " + por
        self.get_logger().warn("Exploración PAUSADA (%s). Para seguir: ./carro.sh explorar continuar" % por)

    def srv_pausar(self, _req, res):
        if not self.pausa:
            self.cancelar_ruta()
            self.pausar("pedido")
        res.success, res.message = True, "exploración en pausa"
        return res

    def srv_continuar(self, _req, res):
        if self.estado == "terminado":
            res.success, res.message = False, "la exploración ya terminó"
            return res
        self.pausa = False
        self.estado = "eligiendo"
        self.sin_fronteras = 0
        self.get_logger().info("Exploración: continúo")
        res.success, res.message = True, "exploración sigue"
        return res

    def srv_terminar(self, _req, res):
        self.cancelar_ruta()
        self.terminar("pedido por el usuario", volver=False)
        res.success, res.message = True, "exploración terminada"
        return res

    def cancelar_ruta(self):
        self.propio_cancel = time.monotonic()
        if self.cancel.service_is_ready():
            self.cancel.call_async(Trigger.Request())

    # ---------- ciclo ----------
    def ciclo(self):
        if self.estado == "terminado" or self.pausa:
            return
        if self.map_msg is None or self.pose is None:
            self.estado = "esperando mapa y pose"
            return
        if time.monotonic() - self.t_arranque < self.espera_inicial:
            return
        if self.t0 is None:
            self.t0 = time.monotonic()
            self.inicio = self.pose
            self.get_logger().info("Exploración: empiezo en (%.2f, %.2f)" % self.pose[:2])
        if time.monotonic() - self.t0 > self.max_total_s and not self.terminando:
            self.terminar("se acabó el tiempo (%.0f s)" % self.max_total_s)
            return
        if self.vigilar_orb():
            return
        m = self.map_msg
        org, res = (m.info.origin.position.x, m.info.origin.position.y), m.info.resolution
        clave = (m.header.stamp.sec, m.header.stamp.nanosec, id(self.nogo_msg), len(self.vetadas))
        c = self.cache
        if c is None or c[0] != clave or math.hypot(self.pose[0] - c[1][0], self.pose[1] - c[1][1]) > 0.15:
            occ = np.array(m.data, dtype=np.int16).reshape(m.info.height, m.info.width)
            prohibido = None
            if self.nogo_msg is not None:
                a, o2, r2 = de_occupancy(self.nogo_msg)
                prohibido = muestrear(a, o2, r2, occ.shape, org, res)
            vetadas = [(x, y, self.radio_veto) for x, y in self.vetadas]
            cands, info = candidatas(occ, org, res, self.pose, radio_carro=self.radio_carro, prohibido=prohibido,
                                     vetadas=vetadas, min_largo=self.min_largo, acercamiento=self.acercamiento,
                                     min_dist=self.min_dist, peso_giro=self.peso_giro,
                                     limite=(self.inicio[0], self.inicio[1], self.radio_max) if self.radio_max > 0 else None)
            self.cache = (clave, self.pose, cands, info)
            self.dibujar(info, org, res, cands)
        else:
            cands, info = c[2], c[3]

        if self.terminando:
            self.vigilar_regreso()
            return
        if self.meta is not None:
            n_vetadas = len(self.vetadas)
            if not self.vigilar_meta(info, org, res):
                return        # la meta actual sigue en curso
            if len(self.vetadas) != n_vetadas or self.pausa:
                return        # se vetó: elegir en el siguiente ciclo, con las candidatas ya recalculadas
        if not cands:
            self.sin_fronteras += 1
            self.estado = "sin fronteras alcanzables (%d/%d)" % (self.sin_fronteras, self.fin_tras)
            if self.sin_fronteras >= self.fin_tras:
                self.terminar("ya no quedan fronteras alcanzables")
            return
        self.sin_fronteras = 0
        self.mandar(cands[0])

    def mandar(self, c, tipo="frontera"):
        msg = PointStamped()
        msg.header.frame_id = self.frame
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.point.x, msg.point.y = float(c.meta[0]), float(c.meta[1])
        self.goal_pub.publish(msg)
        d0 = math.hypot(c.meta[0] - self.pose[0], c.meta[1] - self.pose[1])
        self.meta = {"xy": c.meta, "t": time.monotonic(), "mejor": d0, "t_mejor": time.monotonic(), "cand": c,
                     "tipo": tipo, "resultado_seguidor": None, "recorrido0": self.recorrido, "p0": self.pose[:2]}
        self.estado = "yendo a %s (%.2f, %.2f): frontera de %.1f m, camino %.1f m" % (
            tipo, c.meta[0], c.meta[1], c.largo_m, c.distancia_m)
        self.get_logger().info("Meta de exploración %s (%.2f, %.2f): frontera %.1f m, camino %.1f m, giro %.0f°" % (
            tipo, c.meta[0], c.meta[1], c.largo_m, c.distancia_m, math.degrees(c.giro_rad)))

    def vigilar_meta(self, info, org, res):
        """True si hay que elegir otra meta (y ya se registró cómo terminó la actual)."""
        g, ahora = self.meta, time.monotonic()
        d = math.hypot(g["xy"][0] - self.pose[0], g["xy"][1] - self.pose[1])
        if d < g["mejor"] - 0.10:
            g["mejor"], g["t_mejor"] = d, ahora
        texto, t_info = self.plan_info
        if t_info > g["t"] and texto.startswith("SIN RUTA"):
            return self.cerrar_meta("sin ruta", vetar=True)
        if g["resultado_seguidor"] == "ok" or d < self.llegada:
            return self.cerrar_meta("llegó")
        if g["resultado_seguidor"] == "falla":
            return self.cerrar_meta("el seguidor no pudo", vetar=True)
        if g["tipo"] == "frontera" and not sigue_siendo_frontera(info, g["xy"], org, res, radio=self.acercamiento + 0.4):
            return self.cerrar_meta("ya se descubrió (re-elijo)")
        if ahora - g["t_mejor"] > self.sin_avance_s:
            self.cancelar_ruta()
            return self.cerrar_meta("no avanza", vetar=True)
        if ahora - g["t"] > self.max_meta_s:
            self.cancelar_ruta()
            return self.cerrar_meta("tardó demasiado", vetar=True)
        return False

    def cerrar_meta(self, resultado, vetar=False):
        g = self.meta
        movido = math.hypot(self.pose[0] - g["p0"][0], self.pose[1] - g["p0"][1])   # neto: ir y venir no cuenta
        if vetar:
            self.vetadas.append(g["xy"])
            self.metas_mal += 1
        elif resultado == "llegó":
            self.metas_ok += 1
        # atorado: varias metas seguidas en las que el carro no logró alejarse de donde estaba (p. ej. de lado en una
        # puerta, yendo y viniendo)
        self.atorado = self.atorado + 1 if (vetar and movido < 0.5) else 0
        self.registrar(g, resultado)
        self.get_logger().info("Meta (%.2f, %.2f): %s%s" % (g["xy"][0], g["xy"][1], resultado, " -> vetada" if vetar else ""))
        self.meta = None
        if self.atorado >= self.max_atorado:
            self.atorado = 0
            self.cancelar_ruta()
            self.pausar("el carro está atorado (%d metas sin poder moverse): sáquenlo con el mando" % self.max_atorado)
        return True

    # ---------- ORB-SLAM3 ----------
    def vigilar_orb(self):
        """True si ORB-SLAM3 está perdido y este ciclo se dedica a eso."""
        if self.orb_bien():
            if self.estado.startswith("ORB perdido"):
                self.get_logger().info("ORB-SLAM3 se recuperó: sigo explorando")
                self.estado = "eligiendo"
                if self.meta is not None and self.meta["tipo"] == "regreso por ORB":
                    self.meta = None
            return False
        perdido = time.monotonic() - self.orb_bien_t
        if perdido < self.orb_gracia:
            return False
        if not self.estado.startswith("ORB perdido"):
            self.orb_veces += 1
            self.get_logger().warn("ORB-SLAM3 perdió el seguimiento (%d de %d): detengo la ruta" % (self.orb_veces, self.orb_max_veces))
            self.cancelar_ruta()
            # no volver a lo mismo: se vetan la meta y el lugar donde se perdió (si no, regresa y se vuelve a perder)
            self.vetadas.append(self.pose[:2])
            if self.meta is not None and self.meta["tipo"] == "frontera":
                self.vetadas.append(self.meta["xy"])
                self.registrar(self.meta, "interrumpida: ORB perdido")
            self.meta = None
            self.estado = "ORB perdido: espero"
            if self.orb_veces >= self.orb_max_veces:
                self.terminar("ORB-SLAM3 se perdió %d veces: sigan con el mando" % self.orb_veces, volver=False)
                return True
        if perdido > self.orb_max:
            self.terminar("ORB-SLAM3 perdido más de %.0f s (muévanlo con el mando hacia donde ya pasó)" % self.orb_max,
                          volver=False)
            return True
        if perdido > self.orb_espera and self.meta is None and self.orb_poses:
            # regresar despacio a donde ORB sí veía (al menos 0.8 m atrás en el camino recorrido)
            atras = [q for q in reversed(self.orb_poses) if math.hypot(q[0] - self.pose[0], q[1] - self.pose[1]) > 0.8]
            if atras:
                q = atras[0]
                self.mandar(Candidata(meta=(q[0], q[1]), celdas=0, largo_m=0.0, centro=(q[0], q[1]),
                                      distancia_m=math.hypot(q[0] - self.pose[0], q[1] - self.pose[1]), giro_rad=0.0),
                            tipo="regreso por ORB")
                self.estado = "ORB perdido: regreso a (%.2f, %.2f), donde sí veía" % (q[0], q[1])
        elif self.meta is not None and self.meta["tipo"] == "regreso por ORB":
            g = self.meta
            if g["resultado_seguidor"] is not None or math.hypot(g["xy"][0] - self.pose[0], g["xy"][1] - self.pose[1]) < self.llegada:
                self.meta = None          # llegó y sigue perdido: espera; el límite orb_max decide
        return True

    # ---------- fin ----------
    def terminar(self, por, volver=None):
        volver = self.volver_inicio if volver is None else volver
        self.get_logger().info("Exploración: %s" % por)
        self.motivo_fin = por
        if volver and self.inicio is not None and math.hypot(self.inicio[0] - self.pose[0], self.inicio[1] - self.pose[1]) > 0.5:
            self.terminando = True
            self.t_regreso = time.monotonic()
            self.guardar_mapa("antes de regresar")      # si algo sale mal en el regreso, el mapa ya está guardado
            self.limpiar_camino()
            self.regreso = self.puntos_regreso() if self.regreso_por_camino else [self.inicio[:2]]
            self.get_logger().info("Regreso al inicio %s: %d puntos" % (
                "por el mismo camino, en sentido contrario" if self.regreso_por_camino else "directo", len(self.regreso)))
            self.siguiente_regreso()
            return
        self.finalizar()

    def puntos_regreso(self):
        """La huella al revés, cada paso_regreso m, sin repetir lugares (a menos de 1 m de uno ya elegido)."""
        out = []
        for q in reversed(self.huella):
            if out and math.hypot(q[0] - out[-1][0], q[1] - out[-1][1]) < self.paso_regreso:
                continue
            if any(math.hypot(q[0] - r[0], q[1] - r[1]) < 1.0 for r in out[:-1]):
                continue
            if math.hypot(q[0] - self.pose[0], q[1] - self.pose[1]) < self.paso_regreso and not out:
                continue
            out.append(q)
        if not out or math.hypot(out[-1][0] - self.inicio[0], out[-1][1] - self.inicio[1]) > 0.3:
            out.append(self.inicio[:2])
        return out

    def limpiar_camino(self):
        """Por donde ya pasó el carro se puede pasar: borra lo que la cámara marcó después sobre ese camino."""
        if self.limpiar_cli.service_is_ready():
            self.limpiar_cli.call_async(Trigger.Request())

    def guardar_mapa(self, cuando):
        if self.guardar and self.guardar_cli.service_is_ready():
            f = self.guardar_cli.call_async(Trigger.Request())
            f.add_done_callback(lambda r: self.get_logger().info("Mapa 2D (%s): %s" % (cuando, r.result().message if r.result() else "?")))

    def siguiente_regreso(self):
        if not self.regreso:
            self.meta = None
            return False
        q = self.regreso.pop(0)
        self.mandar(Candidata(meta=tuple(q), celdas=0, largo_m=0.0, centro=tuple(q), distancia_m=0.0, giro_rad=0.0),
                    tipo="regreso")
        self.estado = "regresando al inicio por el camino (faltan %d puntos)" % (len(self.regreso) + 1)
        return True

    def vigilar_regreso(self):
        g = self.meta
        if g is None:
            self.finalizar()
            return
        if g.get("espera_hasta"):
            if time.monotonic() < g["espera_hasta"]:
                return
            k = g["intentos"]
            self.mandar(g["cand"], tipo="regreso")      # mismo punto, otra vez
            self.meta["intentos"] = k
            self.estado = "regresando al inicio por el camino: reintento %d de %d" % (k, self.reintentos_regreso)
            return
        d = math.hypot(g["xy"][0] - self.pose[0], g["xy"][1] - self.pose[1])
        texto, t_info = self.plan_info
        agotado = time.monotonic() - self.t_regreso > self.max_regreso_s
        fin = g["resultado_seguidor"] is not None or d < self.llegada or time.monotonic() - g["t"] > self.max_meta_s \
            or (t_info > g["t"] and texto.startswith("SIN RUTA")) or agotado
        if fin:
            ok = d < self.llegada + 0.15
            if not ok and not agotado and g.get("intentos", 0) < self.reintentos_regreso:
                # sin ruta o atorado: casi siempre algo pasajero (gente junto al carro). Se despeja el camino
                # recorrido, se espera y se vuelve a intentar el mismo punto.
                self.cancelar_ruta()
                self.limpiar_camino()
                g["intentos"] = g.get("intentos", 0) + 1
                g["espera_hasta"] = time.monotonic() + self.espera_regreso_s
                self.get_logger().info("Regreso: no llego a (%.2f, %.2f); espero %.0f s y reintento (%d de %d)" % (
                    g["xy"][0], g["xy"][1], self.espera_regreso_s, g["intentos"], self.reintentos_regreso))
                self.estado = "regresando: espero y reintento (%d de %d)" % (g["intentos"], self.reintentos_regreso)
                return
            if self.regreso and not agotado:
                if not ok:          # un punto del regreso que no se alcanza: se salta
                    self.get_logger().info("Regreso: salto el punto (%.2f, %.2f)" % g["xy"])
                self.siguiente_regreso()
                return
            self.registrar(g, "llegó al inicio" if ok else "no pudo regresar (%.2f m)" % d)
            self.meta = None
            if not ok:
                self.cancelar_ruta()
                self.terminando = False
                self.pausar("no encuentro camino de regreso al inicio (a %.1f m). El mapa ya está guardado: quiten lo "
                            "que estorbe o llévenlo con el mando, y ./carro.sh explorar continuar (o ./carro.sh terminar)" % d)
                return
            self.finalizar()

    def finalizar(self):
        self.terminando = False
        self.estado = "terminado"
        m = self.map_msg
        libre = ocup = 0.0
        if m is not None:
            occ = np.array(m.data, dtype=np.int16).reshape(m.info.height, m.info.width)
            libre, ocup = area_conocida(occ, m.info.resolution)
        dur = time.monotonic() - self.t0 if self.t0 else 0.0
        self.resumen = {"duracion_s": dur, "recorrido_m": self.recorrido, "libre_m2": libre, "ocupado_m2": ocup,
                        "metas_ok": self.metas_ok, "metas_vetadas": self.metas_mal, "motivo": getattr(self, "motivo_fin", "")}
        self.get_logger().info(
            "EXPLORACIÓN TERMINADA (%s): %.0f s, %.1f m recorridos, %.1f m² libres y %.1f m² ocupados conocidos, "
            "%d metas alcanzadas, %d vetadas" % (self.resumen["motivo"], dur, self.recorrido, libre, ocup, self.metas_ok, self.metas_mal))
        self.guardar_mapa("al terminar")
        self.get_logger().info("Para guardar también el mapa de ORB-SLAM3 y cerrar: ./carro.sh terminar")

    # ---------- registro y RViz ----------
    def registrar(self, g, resultado):
        c = g["cand"]
        fila = {"fecha": time.strftime("%Y-%m-%d %H:%M:%S"), "tipo": g["tipo"], "meta_x": round(g["xy"][0], 3),
                "meta_y": round(g["xy"][1], 3), "frontera_m": round(c.largo_m, 2), "camino_m": round(c.distancia_m, 2),
                "resultado": resultado, "duracion_s": round(time.monotonic() - g["t"], 1),
                "recorrido_m": round(self.recorrido - g["recorrido0"], 2),
                "final_x": round(self.pose[0], 3), "final_y": round(self.pose[1], 3)}
        nuevo = not os.path.exists(self.csv_path)
        with open(self.csv_path, "a", newline="") as h:
            w = csv.DictWriter(h, fieldnames=list(fila))
            if nuevo:
                w.writeheader()
            w.writerow(fila)

    def dibujar(self, info, org, res, cands):
        arr = MarkerArray()
        hdr = lambda: self.get_clock().now().to_msg()  # noqa: E731

        def mk(ns, typ, color, escala):
            k = Marker()
            k.header.frame_id, k.header.stamp = self.frame, hdr()
            k.ns, k.id, k.type, k.action = ns, 0, typ, Marker.ADD
            k.pose.orientation.w = 1.0
            k.scale.x = k.scale.y = k.scale.z = escala
            k.color = ColorRGBA(r=color[0], g=color[1], b=color[2], a=color[3])
            return k
        fr = mk("fronteras", Marker.POINTS, (1.0, 0.55, 0.0, 0.9), res)
        v, u = np.nonzero(info["fronteras"])
        for y, x in zip(v[::2], u[::2]):
            fr.points.append(Point(x=org[0] + (x + 0.5) * res, y=org[1] + (y + 0.5) * res, z=0.02))
        arr.markers.append(fr)
        cs = mk("candidatas", Marker.SPHERE_LIST, (0.2, 0.6, 1.0, 0.8), 0.12)
        for c in cands[:15]:
            cs.points.append(Point(x=c.meta[0], y=c.meta[1], z=0.05))
        arr.markers.append(cs)
        me = mk("meta", Marker.SPHERE, (0.1, 0.9, 0.2, 0.95), 0.25)
        if self.meta is not None:
            me.pose.position.x, me.pose.position.y, me.pose.position.z = self.meta["xy"][0], self.meta["xy"][1], 0.1
        else:
            me.action = Marker.DELETE
        arr.markers.append(me)
        ve = mk("vetadas", Marker.SPHERE_LIST, (0.9, 0.1, 0.1, 0.8), 0.15)
        for x, y in self.vetadas:
            ve.points.append(Point(x=x, y=y, z=0.05))
        arr.markers.append(ve)
        self.mk_pub.publish(arr)


def main():
    rclpy.init()
    n = Explorador()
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
