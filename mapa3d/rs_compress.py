#!/usr/bin/env python3
"""Corre EN EL CARRO. Comprime las imágenes de la RealSense para mandarlas por WiFi.

El carro no tiene instalados los plugins compressed/compressedDepth de image_transport,
así que este nodo los reemplaza:
  /sensors/camera/color/image_raw                   -> .../image_raw/compressed       (JPEG)
  /sensors/camera/aligned_depth_to_color/image_raw  -> .../image_raw/compressedDepth  (PNG 16 bits, sin pérdida)
Formato compatible con compressed_depth_image_transport (header de 12 bytes + PNG).
Publica en BEST_EFFORT: con RELIABLE se trababa para siempre cuando el WiFi se degradaba.
En la laptop se descomprime con descomprimir.py (también best effort).

  python3 rs_compress.py [--rate 10] [--jpeg 80]
"""
import argparse
import struct
import time

import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from sensor_msgs.msg import CompressedImage, Image

COLOR = "/sensors/camera/color/image_raw"
DEPTH = "/sensors/camera/aligned_depth_to_color/image_raw"
# ConfigHeader{ int32 format (0=INV_DEPTH, 1=PNG?); float depthParam[2] } -> para 16UC1 sólo importa el tamaño
DEPTH_HEADER = struct.pack("<iff", 0, 0.0, 0.0)


class RsCompress(Node):
    def __init__(self, rate, jpeg):
        super().__init__("rs_compress")
        self.periodo = 1.0 / rate
        self.jpeg = [cv2.IMWRITE_JPEG_QUALITY, jpeg]
        self.png = [cv2.IMWRITE_PNG_COMPRESSION, 1]
        out_qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT,  # nunca bloquea si el WiFi falla
                             history=HistoryPolicy.KEEP_LAST)
        self.pub_c = self.create_publisher(CompressedImage, COLOR + "/compressed", out_qos)
        self.pub_d = self.create_publisher(CompressedImage, DEPTH + "/compressedDepth", out_qos)
        # Entrada RELIABLE: es local (mismo NUC); una imagen cruda son ~600 fragmentos UDP y en
        # best effort perder uno tira la imagen entera (la suscripción best effort se quedaba muda).
        self.in_qos = QoSProfile(depth=2, reliability=ReliabilityPolicy.RELIABLE,
                                 history=HistoryPolicy.KEEP_LAST)
        self.subs = []
        self.suscribir()
        self.t_c = self.t_d = 0.0
        self.n = 0
        self.rx = 0                       # imágenes crudas recibidas (color + profundidad)
        self.ultimo_rx = time.monotonic()
        self.reintentos = 0
        self.create_timer(10.0, self.reporte)
        self.create_timer(1.0, self.vigilar)
        self.get_logger().info(f"Comprimiendo a {rate} Hz (JPEG q={jpeg}, depth PNG)")

    def suscribir(self):
        for s in self.subs:
            self.destroy_subscription(s)
        self.subs = [self.create_subscription(Image, COLOR, self.cb_color, self.in_qos),
                     self.create_subscription(Image, DEPTH, self.cb_depth, self.in_qos)]

    def vigilar(self):
        # si la RealSense deja de llegar 5 s, rehace las suscripciones (antes se quedaba trabado)
        if time.monotonic() - self.ultimo_rx > 5.0:
            self.reintentos += 1
            self.get_logger().warn(f"Sin imágenes de la RealSense hace 5 s; resuscribiendo (#{self.reintentos})")
            self.suscribir()
            self.ultimo_rx = time.monotonic()

    def toca(self, attr, msg):
        self.rx += 1
        self.ultimo_rx = time.monotonic()
        t = time.monotonic()
        if t - getattr(self, attr) < self.periodo * 0.9:
            return False
        setattr(self, attr, t)
        return True

    def cb_color(self, msg):
        if not self.toca("t_c", msg):
            return
        img = np.frombuffer(msg.data, np.uint8).reshape(msg.height, msg.step)[:, :msg.width * 3]
        img = img.reshape(msg.height, msg.width, 3)
        if msg.encoding == "rgb8":
            img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        ok, buf = cv2.imencode(".jpg", img, self.jpeg)
        if ok:
            self.pub_c.publish(CompressedImage(header=msg.header, format=f"{msg.encoding}; jpeg compressed bgr8",
                                               data=buf.tobytes()))
            self.n += 1

    def cb_depth(self, msg):
        if msg.encoding not in ("16UC1", "mono16") or not self.toca("t_d", msg):
            return
        d = np.frombuffer(msg.data, np.uint16).reshape(msg.height, msg.step // 2)[:, :msg.width]
        ok, buf = cv2.imencode(".png", np.ascontiguousarray(d), self.png)
        if ok:
            self.pub_d.publish(CompressedImage(header=msg.header, format="16UC1; compressedDepth png",
                                               data=DEPTH_HEADER + buf.tobytes()))

    def reporte(self):
        self.get_logger().info(f"{self.n / 10.0:.1f} imágenes color/s publicadas "
                               f"({self.rx / 10.0:.0f}/s crudas recibidas, resuscripciones: {self.reintentos})")
        self.n = 0
        self.rx = 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--rate", type=float, default=10.0)
    p.add_argument("--jpeg", type=int, default=80)
    a, ros_args = p.parse_known_args()
    rclpy.init(args=ros_args)
    node = RsCompress(a.rate, a.jpeg)
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
