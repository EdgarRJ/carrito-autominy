#!/usr/bin/env python3
"""YOLO sobre la cámara del carrito (ROS 2) o sobre la webcam local.

Uso:
  ./yolo.sh                      # auto-detecta el tópico de imagen del carro
  ./yolo.sh --topic /sensors/camera/color/image_raw/compressed
  ./yolo.sh --webcam             # prueba sin carro con /dev/video0
  ./yolo.sh --conf 0.4 --model yolo11n.pt --imgsz 416

Muestra una ventana con las detecciones ('q' para salir) y publica
la imagen anotada en /yolo/image/compressed (verla con: camara).
También publica /yolo/persona (Bool): hay una persona CERCA y al frente. Con eso el seguidor detiene el carro.
Y /yolo/detecciones (String JSON con la hora de la imagen): inaccesible_node pone los muebles en el mapa.
"""
import argparse
import os
import json
import time
from pathlib import Path

import cv2
import numpy as np

AQUI = Path(__file__).resolve().parent


def cargar_modelo(nombre):
    from ultralytics import YOLO
    ruta = Path(nombre)
    if not ruta.is_absolute() and (AQUI / ruta).exists():
        ruta = AQUI / ruta
    return YOLO(str(ruta))


class Detector:
    def __init__(self, args):
        self.model = cargar_modelo(args.model)
        self.conf = args.conf
        self.imgsz = args.imgsz
        self.t_prev = time.time()
        self.fps = 0.0

    def __call__(self, frame):
        res = self.model(frame, conf=self.conf, imgsz=self.imgsz, verbose=False)[0]
        out = res.plot()
        now = time.time()
        self.fps = 0.9 * self.fps + 0.1 / max(now - self.t_prev, 1e-6)
        self.t_prev = now
        cv2.putText(out, f"{self.fps:.1f} FPS  {len(res.boxes)} obj", (10, 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        return out, res


def persona_cerca(res, alto, ancho, min_alto):
    """Persona (clase 0) cuya caja ocupa al menos min_alto de la imagen y pasa por la franja central."""
    for b in res.boxes:
        x1, y1, x2, y2 = b.xyxy[0].tolist()
        if int(b.cls[0]) == 0 and (y2 - y1) >= min_alto * alto and x2 > 0.2 * ancho and x1 < 0.8 * ancho:
            return True
    return False


def mostrar(img):
    cv2.imshow("YOLO carrito", img)
    return (cv2.waitKey(1) & 0xFF) == ord("q")


def modo_webcam(args):
    det = Detector(args)
    cap = cv2.VideoCapture(args.device)
    if not cap.isOpened():
        raise SystemExit(f"No se pudo abrir la cámara {args.device}")
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        out, _ = det(frame)
        if mostrar(out):
            break
    cap.release()


def modo_ros(args):
    import rclpy
    from rclpy.executors import ExternalShutdownException
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import CompressedImage, Image
    from std_msgs.msg import Bool, String

    class YoloNode(Node):
        def __init__(self):
            super().__init__("yolo_camara")
            self.det = Detector(args)
            self.pub = self.create_publisher(CompressedImage, "/yolo/image/compressed", 1)
            self.pub_persona = self.create_publisher(Bool, "/yolo/persona", 10)
            # todo lo detectado, con la hora de la imagen: inaccesible_node lo ubica en el mapa con la profundidad
            self.pub_det = self.create_publisher(String, "/yolo/detecciones", 10)
            self.ultimo = None      # se procesa sólo el frame más reciente
            self.t_ultimo = time.monotonic()
            self.fps = 0.0
            self.create_timer(3.0, self.revisar)
            self.salir = False
            self.sub = None
            self.topic = args.topic
            if self.topic:
                self.suscribir(self.topic)
            else:
                self.get_logger().info("Buscando tópico de cámara...")
                self.timer_busca = self.create_timer(1.0, self.buscar_topic)

        def buscar_topic(self):
            topics = self.get_topic_names_and_types()
            comp = [n for n, t in topics if "sensor_msgs/msg/CompressedImage" in t
                    and not n.startswith("/yolo")]
            raw = [n for n, t in topics if "sensor_msgs/msg/Image" in t]
            # preferir color comprimido (mucho menos ancho de banda por WiFi)
            elegir = sorted(comp, key=lambda n: ("color" not in n, "depth" in n, n)) or \
                     sorted(raw, key=lambda n: ("color" not in n, "depth" in n, n))
            if elegir:
                self.timer_busca.cancel()
                self.get_logger().info("Tópicos de imagen: " + ", ".join(comp + raw))
                self.suscribir(elegir[0])
            else:
                self.get_logger().warn("Aún no hay tópicos de imagen (¿WiFi 'carrito', "
                                       "ROS_DOMAIN_ID=88, ros2 daemon stop?)",
                                       throttle_duration_sec=5.0)

        def suscribir(self, topic):
            self.topic = topic
            tipo = CompressedImage if topic.endswith("compressed") else Image
            self.get_logger().info(f"Suscrito a {topic} ({tipo.__name__})")
            self.sub = self.create_subscription(tipo, topic, self.cb, qos_profile_sensor_data)

        def cb(self, msg):
            self.ultimo = msg

        def revisar(self):
            if self.sub is not None and time.monotonic() - self.t_ultimo > 5.0:
                self.get_logger().warn("No llegan imágenes de %s desde hace %.0f s (¿'./carro.sh navegar' corriendo? "
                                       "¿WiFi carrito? ¿muchas ventanas de cámara abiertas?)"
                                       % (self.topic or "la cámara", time.monotonic() - self.t_ultimo))

        def procesar(self):
            msg, self.ultimo = self.ultimo, None
            if msg is None:
                return
            frame = decodificar(msg)
            if frame is None:
                return
            ahora = time.monotonic()
            self.fps = 0.8 * self.fps + 0.2 / max(ahora - self.t_ultimo, 1e-3)
            self.t_ultimo = ahora
            t0 = time.monotonic()
            out, res = self.det(frame)
            cv2.putText(out, "%.1f img/s  YOLO %.0f ms" % (self.fps, 1000 * (time.monotonic() - t0)),
                        (10, out.shape[0] - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 1, cv2.LINE_AA)
            dets = [[res.names[int(b.cls[0])], round(float(b.conf[0]), 3)] + [round(v, 1) for v in b.xyxy[0].tolist()]
                    for b in res.boxes]
            self.pub_det.publish(String(data=json.dumps({
                "t": msg.header.stamp.sec + 1e-9 * msg.header.stamp.nanosec, "w": frame.shape[1], "h": frame.shape[0], "d": dets})))
            cerca = persona_cerca(res, frame.shape[0], frame.shape[1], args.persona_alto)
            self.pub_persona.publish(Bool(data=cerca))
            if cerca:
                cv2.putText(out, "PERSONA CERCA: ALTO", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
            ok, buf = cv2.imencode(".jpg", out, [cv2.IMWRITE_JPEG_QUALITY, 80])
            if ok:
                m = CompressedImage(header=msg.header, format="jpeg", data=buf.tobytes())
                self.pub.publish(m)
            if not args.no_gui and mostrar(out):
                self.salir = True

    def decodificar(msg):
        if hasattr(msg, "format"):  # CompressedImage
            return cv2.imdecode(np.frombuffer(msg.data, np.uint8), cv2.IMREAD_COLOR)
        enc = msg.encoding.lower()
        a = np.frombuffer(msg.data, np.uint8)
        if enc in ("bgr8", "rgb8"):
            img = a.reshape(msg.height, msg.step // 3, 3)[:, :msg.width]
            return cv2.cvtColor(img, cv2.COLOR_RGB2BGR) if enc == "rgb8" else img.copy()
        if enc in ("mono8", "8uc1"):
            return cv2.cvtColor(a.reshape(msg.height, msg.step)[:, :msg.width], cv2.COLOR_GRAY2BGR)
        if enc in ("bgra8", "rgba8"):
            img = a.reshape(msg.height, msg.step // 4, 4)[:, :msg.width]
            return cv2.cvtColor(img, cv2.COLOR_RGBA2BGR if enc == "rgba8" else cv2.COLOR_BGRA2BGR)
        if enc in ("yuv422", "yuyv", "yuv422_yuy2"):
            return cv2.cvtColor(a.reshape(msg.height, msg.width, 2), cv2.COLOR_YUV2BGR_YUYV)
        print(f"Encoding no soportado: {msg.encoding}")
        return None

    rclpy.init()
    node = YoloNode()
    try:
        while rclpy.ok() and not node.salir:
            rclpy.spin_once(node, timeout_sec=0.01)
            try:
                node.procesar()
            except Exception:
                if rclpy.ok():
                    raise
                break       # Ctrl+C a media imagen: ROS ya se cerró
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--topic", help="tópico de imagen (default: auto-detectar)")
    p.add_argument("--webcam", action="store_true", help="usar cámara local en vez de ROS")
    p.add_argument("--device", type=int, default=0, help="índice de webcam (default 0)")
    p.add_argument("--model", default="yolo11n.pt")
    p.add_argument("--conf", type=float, default=0.35)
    p.add_argument("--imgsz", type=int, default=640)
    p.add_argument("--persona-alto", type=float, default=0.6, help="fracción de la imagen que debe ocupar la persona para detener")
    p.add_argument("--no-gui", action="store_true", help="sin ventana (p.ej. por ssh)")
    a = p.parse_args()
    os.environ.setdefault("YOLO_OFFLINE", "1")
    try:
        modo_webcam(a) if a.webcam else modo_ros(a)
    finally:
        cv2.destroyAllWindows()
