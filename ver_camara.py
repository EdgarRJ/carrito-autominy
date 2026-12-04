#!/usr/bin/env python3
"""Ventana con la cámara del carro en vivo. Se usa con:  ./carro.sh camara   (WiFi 'carrito')
                                   o lo que ve ORB-SLAM3:  ./carro.sh slam

Recibe la imagen comprimida (JPEG): la cruda pesa ~14 MB/s y el WiFi no la aguanta en tiempo real.
Siempre muestra el último cuadro que llegó (no se atrasa). Teclas: q o ESC = cerrar, f = pantalla completa.
"""
import argparse
import time

import cv2
import numpy as np
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import HistoryPolicy, QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import CompressedImage


class Camara(Node):
    def __init__(self, topic):
        super().__init__("ver_camara_laptop")
        qos = QoSProfile(depth=1, history=HistoryPolicy.KEEP_LAST, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.create_subscription(CompressedImage, topic, self.on_img, qos)
        self.ultimo, self.t_rx, self.llegadas = None, 0.0, []

    def on_img(self, m):
        self.ultimo, self.t_rx = m, time.monotonic()
        self.llegadas = [t for t in self.llegadas if self.t_rx - t < 2.0] + [self.t_rx]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", default="/sensors/camera/color/image_raw/compressed")
    ap.add_argument("--escala", type=float, default=1.5, help="tamaño de la ventana (1.5 = 960x720)")
    ap.add_argument("--titulo", default="Camara del carro")
    a = ap.parse_args()
    rclpy.init()
    n = Camara(a.topic)
    win = a.titulo + " (q = cerrar, f = pantalla completa)"
    cv2.namedWindow(win, cv2.WINDOW_NORMAL)
    t0, mostrado, avisado, completa, titulo_actual = time.monotonic(), None, False, False, win
    print("Esperando imágenes de %s ..." % a.topic, flush=True)
    try:
        while rclpy.ok():
            rclpy.spin_once(n, timeout_sec=0.01)
            m = n.ultimo
            if m is not None and m is not mostrado:
                mostrado = m
                img = cv2.imdecode(np.frombuffer(bytes(m.data), np.uint8), cv2.IMREAD_COLOR)
                if img is not None:
                    if a.escala != 1.0:
                        img = cv2.resize(img, None, fx=a.escala, fy=a.escala, interpolation=cv2.INTER_LINEAR)
                    fps = max(len(n.llegadas) - 1, 0) / 2.0
                    cv2.putText(img, "%.0f fps  %d kB" % (fps, len(m.data) // 1024), (10, img.shape[0] - 12),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                    cv2.imshow(win, img)
                    if not avisado:
                        print("Imagen llegando. q o ESC para cerrar.", flush=True)
                        avisado = True
            if m is None and time.monotonic() - t0 > 8 and not avisado:
                print("!! No llegan imágenes. ¿Estás en el WiFi 'carrito'? ¿Corre la cámara? (./carro.sh estado)", flush=True)
                avisado = True
            sin = m is not None and time.monotonic() - n.t_rx > 2.0
            titulo = "SIN IMAGEN hace %.0f s (WiFi?)" % (time.monotonic() - n.t_rx) if sin else win
            if titulo != titulo_actual:
                cv2.setWindowTitle(win, titulo)
                titulo_actual = titulo
            k = cv2.waitKey(1) & 0xFF
            if k in (ord("q"), 27) or cv2.getWindowProperty(win, cv2.WND_PROP_VISIBLE) < 1:
                break
            if k == ord("f"):
                completa = not completa
                cv2.setWindowProperty(win, cv2.WND_PROP_FULLSCREEN,
                                      cv2.WINDOW_FULLSCREEN if completa else cv2.WINDOW_NORMAL)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        cv2.destroyAllWindows()
        n.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
