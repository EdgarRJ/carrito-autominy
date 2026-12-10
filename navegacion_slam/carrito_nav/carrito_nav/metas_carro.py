"""Puntos con nombre y prueba de metas en el carro real.

  ros2 run carrito_nav metas_carro guardar puerta        guarda donde está el carro con ese nombre
  ros2 run carrito_nav metas_carro lista
  ros2 run carrito_nav metas_carro ir puerta             o con coordenadas del mapa:  ir 2.0 1.5 90
  ros2 run carrito_nav metas_carro probar a b c          va a cada una; pide el error medido con cinta y lo guarda
  ros2 run carrito_nav metas_carro cancelar              detiene el carro
  ros2 run carrito_nav metas_carro auto [--n 10] [--vueltas 2]   prueba automática: elige sus puntos y mide con el LiDAR
  ros2 run carrito_nav metas_carro marcas [--n 20] [--pausa 5]  vuelta al lab con paradas para marcar el piso (m1..mN)
  ros2 run carrito_nav metas_carro medir --desde 7 [--pausa 10]  va solo a m7, m8, ... y se detiene para medir con cinta

Puntos: ~/carrito_nav/mapas/puntos_<mapa>.json   Resultados: ~/carrito_nav/resultados/metas_medidas.csv
"""
import argparse
import csv
import json
import math
import os
import time

import rclpy
from geometry_msgs.msg import PointStamped, PoseStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node
from std_msgs.msg import Bool, Int32, String
from std_srvs.srv import Trigger

from .geom import set_quat, yaw_from_quat


class Metas(Node):
    def __init__(self):
        super().__init__("metas_carro")
        self.pose, self.llego, self.info, self.estado, self.orb = None, None, "", "", -1
        self.pub = self.create_publisher(PoseStamped, "/goal_pose", 10)
        self.pub_pt = self.create_publisher(PointStamped, "/nav/goal_point", 10)   # meta sin orientación
        self.cancel = self.create_client(Trigger, "/nav/cancelar")
        self.create_subscription(Odometry, "/nav/odom", self.on_odom, 10)
        self.create_subscription(Bool, "/nav/goal_reached", lambda m: setattr(self, "llego", m.data), 10)
        self.create_subscription(String, "/nav/plan_info", lambda m: setattr(self, "info", m.data), 10)
        self.create_subscription(String, "/nav/estado", lambda m: setattr(self, "estado", m.data), 10)
        self.create_subscription(Int32, "/orbslam3/state", lambda m: setattr(self, "orb", m.data), 10)
        # lo que cree ORB-SLAM3 solo (sin el filtro): sirve para ver, con la cinta, cuál de los dos acertaba
        self.orb_pose, self.orb_t = None, 0.0
        self.create_subscription(Odometry, "/orbslam3/odom", self.on_orb, 10)

    def on_orb(self, m):
        p = m.pose.pose
        self.orb_pose, self.orb_t = (p.position.x, p.position.y), time.monotonic()

    def error_orb(self, meta):
        """Distancia a la meta según ORB-SLAM3, si está ubicado y su pose es reciente; si no, ''."""
        if self.orb_pose is None or self.orb not in (2, 5) or time.monotonic() - self.orb_t > 1.0:
            return ""
        return round(math.hypot(self.orb_pose[0] - meta[0], self.orb_pose[1] - meta[1]), 3)

    def on_odom(self, m):
        p = m.pose.pose
        self.pose = (p.position.x, p.position.y, yaw_from_quat(p.orientation))

    def espera(self, cond, seg):
        t0 = time.monotonic()
        while not cond():
            if time.monotonic() - t0 > seg:
                return False
            rclpy.spin_once(self, timeout_sec=0.05)
        return True

    def parar(self):
        if not self.cancel.wait_for_service(timeout_sec=3.0):
            print("!! No responde /nav/cancelar")
            return
        fut = self.cancel.call_async(Trigger.Request())
        rclpy.spin_until_future_complete(self, fut, timeout_sec=3.0)
        print(fut.result().message if fut.done() else "!! sin respuesta de /nav/cancelar")

    def ir(self, meta, limite):
        """Manda la meta y espera. Devuelve (resultado, segundos)."""
        if not self.espera(lambda: self.pose is not None, 10.0):
            print("!! No llega /nav/odom: el carro no sabe dónde está, o no corre la navegación (./carro.sh navegar).")
            return "sin navegacion", 0.0
        if not self.espera(lambda: self.pub.get_subscription_count() > 0, 10.0):
            print("!! Nadie escucha /goal_pose: no corre el planner (./carro.sh navegar).")
            return "sin navegacion", 0.0
        # El planner también tiene que descubrir este publicador; si se publica al instante, la meta se puede perder.
        self.espera(lambda: False, 1.0)
        libre = len(meta) < 3 or meta[2] is None       # solo posición: el carro llega con la orientación que le salga
        if libre:
            m, pub = PointStamped(), self.pub_pt
            m.header.frame_id = "orb_map"
            m.point.x, m.point.y = float(meta[0]), float(meta[1])
        else:
            m, pub = PoseStamped(), self.pub
            m.header.frame_id = "orb_map"
            m.pose.position.x, m.pose.position.y = float(meta[0]), float(meta[1])
            set_quat(m.pose.orientation, meta[2])
        print("Meta (%.2f, %.2f, %s). El carro está en (%.2f, %.2f, %.0f°)." % (
            meta[0], meta[1], "sin orientación" if libre else "%.0f°" % math.degrees(meta[2]),
            self.pose[0], self.pose[1], math.degrees(self.pose[2])), flush=True)
        self.llego, self.info, t0, dicho, envios, t_envio, t_estado = None, "", time.monotonic(), "", 0, -99.0, 0.0
        while time.monotonic() - t0 < limite:
            # se reenvía hasta que el planner conteste (Plan / SIN RUTA); suele tardar 1.5 s
            if not self.info and time.monotonic() - t_envio > 6.0:
                if envios == 3:
                    print("!! El planner no contestó a 3 envíos. Revisa ./carro.sh estado; mientras, usa 2D Goal Pose en RViz.")
                    return "sin respuesta", time.monotonic() - t0
                if envios:
                    print("   (el planner no contestó; reenvío la meta)", flush=True)
                m.header.stamp = self.get_clock().now().to_msg()
                pub.publish(m)
                envios, t_envio = envios + 1, time.monotonic()
            rclpy.spin_once(self, timeout_sec=0.05)
            if self.info and self.info != dicho:
                dicho = self.info
                print("   " + dicho, flush=True)
            if self.estado and time.monotonic() - t_estado > 4.0:
                t_estado = time.monotonic()
                print("   " + self.estado, flush=True)
            if self.llego is not None:
                if not self.llego:            # ¿la canceló alguien (freno)? el seguidor lo dice en su estado
                    self.espera(lambda: "cancelada" in self.estado, 1.0)
                    if "cancelada" in self.estado:
                        return "cancelada", time.monotonic() - t0
                return ("llego" if self.llego else "abandonada"), time.monotonic() - t0
            if self.info.startswith("SIN RUTA") or self.info.startswith("sin mapa"):
                return "sin ruta", time.monotonic() - t0
        self.parar()
        return "tiempo agotado", time.monotonic() - t0

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("accion", choices=["guardar", "lista", "ir", "probar", "cancelar", "auto", "marcas", "medir"])
    ap.add_argument("resto", nargs="*")
    ap.add_argument("--mapa", default="lab3")   # el mapa bueno del 4-dic
    ap.add_argument("--limite", type=float, default=180.0, help="segundos máximos por meta")
    ap.add_argument("--n", type=int, default=None, help="auto: cuántos puntos (10); marcas: cuántas paradas (20)")
    ap.add_argument("--pausa", type=float, default=None, help="marcas: segundos en cada parada (5); medir: (10)")
    ap.add_argument("--separacion", type=float, default=0.6, help="marcas: distancia mínima (m) entre marcas seguidas")
    ap.add_argument("--cinta", action="store_true", help="medir: en cada marca pregunta el error medido con cinta y lo guarda")
    ap.add_argument("--desde", type=int, default=1, help="marcas: seguir desde esta parada (las anteriores ya se marcaron)")
    ap.add_argument("--vueltas", type=int, default=2, help="auto: cuántas veces se recorren")
    ap.add_argument("--margen", type=float, default=0.75, help="auto: distancia mínima (m) de las metas a cualquier obstáculo")
    ap.add_argument("--semilla", type=int, default=7, help="auto: otra semilla = otros puntos")
    ap.add_argument("--sin-casa", dest="casa", action="store_false", help="auto: no regresar a la marca al final de cada vuelta")
    a, extra = ap.parse_known_args()      # números negativos: argparse los deja en 'extra'
    a.resto += extra
    if a.n is None:
        a.n = 20 if a.accion == "marcas" else 10
    if a.pausa is None:
        a.pausa = 10.0 if a.accion == "medir" else 5.0
    ruta = os.path.expanduser("~/carrito_nav/mapas/puntos_%s.json" % a.mapa)
    puntos = json.load(open(ruta)) if os.path.exists(ruta) else {}
    if a.accion == "lista":
        for k, v in puntos.items():
            print("%-15s x=%.2f y=%.2f %.0f°" % (k, v[0], v[1], math.degrees(v[2])))
        return
    try:     # sin el manejador de rclpy, Ctrl+C deja vivo el contexto y se puede cancelar la ruta al salir
        from rclpy.signals import SignalHandlerOptions
        rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    except (ImportError, TypeError):
        rclpy.init()
    n = Metas()
    try:
        if a.accion == "cancelar":
            n.parar()
        elif a.accion == "auto":
            from .metas_auto import correr
            correr(n, a, puntos, ruta)
        elif a.accion == "marcas":
            from .marcas import marcar
            marcar(n, a, puntos, ruta)
        elif a.accion == "medir":
            from .marcas import medir
            nombres = a.resto or sorted((k for k in puntos if k[:1] == "m" and k[1:].isdigit() and int(k[1:]) >= a.desde),
                                        key=lambda k: int(k[1:]))
            falta = [k for k in nombres if k not in puntos]
            if falta or not nombres:
                raise SystemExit("!! No existen esos puntos: %s" % (", ".join(falta) or "ninguno"))
            medir(n, a, puntos, nombres)
        elif a.accion == "guardar":
            if not n.espera(lambda: n.pose is not None, 10.0):
                raise SystemExit("!! No llega /nav/odom: el carro todavía no sabe dónde está.")
            puntos[a.resto[0]] = list(n.pose)
            os.makedirs(os.path.dirname(ruta), exist_ok=True)
            json.dump(puntos, open(ruta, "w"), indent=1)
            print("Guardado %s: x=%.2f y=%.2f %.0f°" % (a.resto[0], n.pose[0], n.pose[1], math.degrees(n.pose[2])))
        elif a.accion == "ir":
            # Solo posición (como el recorrido de medición del 8-dic, 11 de 11): exigir orientación junto a una pared
            # obligaba a dar vueltas. Con grados (ir X Y GRADOS) sí llega con esa orientación.
            if a.resto and a.resto[0] in puntos:
                q = puntos[a.resto[0]]
                meta = (q[0], q[1], None)
            else:
                v = [float(x) for x in a.resto]
                meta = (v[0], v[1], math.radians(v[2]) if len(v) > 2 else None)
            res, dur = n.ir(meta, a.limite)
            print("%s en %.0f s  [%s]" % (res.upper(), dur, n.estado))
        else:
            falta = [k for k in a.resto if k not in puntos]
            if falta:
                raise SystemExit("!! No existen esos puntos: " + ", ".join(falta))
            out = os.path.expanduser("~/carrito_nav/resultados/metas_medidas.csv")
            os.makedirs(os.path.dirname(out), exist_ok=True)
            for k in a.resto:
                meta = puntos[k]
                input("Enter para ir a '%s' (%.2f, %.2f)..." % (k, meta[0], meta[1]))
                n.espera(lambda: False, 0.5)      # posición al día
                ini = n.pose
                res, dur = n.ir(meta, a.limite)
                n.espera(lambda: False, 1.5)      # que termine de frenar
                cree = math.hypot(n.pose[0] - meta[0], n.pose[1] - meta[1]) if n.pose else float("nan")
                eorb = n.error_orb(meta)
                print("%s en %.0f s. El carro cree que quedó a %.0f cm%s." % (res.upper(), dur, 100 * cree,
                      " (ORB-SLAM3 solo: %.0f cm)" % (100 * eorb) if eorb != "" else ""))
                t = input("   Error medido con cinta, en cm (Enter = no medido): ").strip().replace(",", ".")
                f = {"fecha": time.strftime("%Y-%m-%d %H:%M:%S"), "punto": k, "x": round(meta[0], 3), "y": round(meta[1], 3),
                     "resultado": res, "duracion_s": round(dur, 1), "error_creido_m": round(cree, 3),
                     "error_medido_m": round(float(t) / 100, 3) if t else "", "error_orb_m": eorb,
                     "inicio_x": round(ini[0], 3) if ini else "", "inicio_y": round(ini[1], 3) if ini else ""}
                if os.path.exists(out) and open(out).readline().strip().split(",") != list(f):
                    # archivo de una versión anterior, con otras columnas: se aparta para no desalinear los datos
                    os.rename(out, out.replace(".csv", "_%s.csv" % time.strftime("%Y%m%d_%H%M%S")))
                nuevo = not os.path.exists(out)
                with open(out, "a", newline="") as h:
                    w = csv.DictWriter(h, fieldnames=list(f))
                    if nuevo:
                        w.writeheader()
                    w.writerow(f)
            print("Resultados en " + out)
    except KeyboardInterrupt:
        print("\nInterrumpido: detengo el carro")
        n.parar()
    finally:
        n.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
