#!/usr/bin/env python3
"""Corre EN LA LAPTOP. Descomprime lo que manda rs_compress.py desde el carro.

  /sensors/camera/color/image_raw/compressed                    -> /mapa3d/color  (bgr8)
  /sensors/camera/aligned_depth_to_color/image_raw/compressedDepth -> /mapa3d/depth (16UC1)

Suscribe en BEST_EFFORT (si el WiFi pierde una imagen, sigue con la siguiente; nunca se traba)
y avisa si deja de llegar imagen por más de 3 s.
"""
import time

import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CompressedImage, Image

CAM = "/sensors/camera"


class Descomprimir(Node):
    def __init__(self):
        super().__init__("mapa3d_descomprimir")
        self.pub_c = self.create_publisher(Image, "/mapa3d/color", 5)
        self.pub_d = self.create_publisher(Image, "/mapa3d/depth", 5)
        self.create_subscription(CompressedImage, CAM + "/color/image_raw/compressed",
                                 self.cb_color, qos_profile_sensor_data)
        self.create_subscription(CompressedImage, CAM + "/aligned_depth_to_color/image_raw/compressedDepth",
                                 self.cb_depth, qos_profile_sensor_data)
        self.ultimo = time.monotonic()
        self.n = 0
        self.avisado = False
        self.create_timer(1.0, self.vigilar)
        self.create_timer(10.0, self.reporte)

    def cb_color(self, msg):
        img = cv2.imdecode(np.frombuffer(msg.data, np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            return
        h, w = img.shape[:2]
        self.pub_c.publish(Image(header=msg.header, height=h, width=w, encoding="bgr8",
                                 step=w * 3, data=img.tobytes()))
        self.ultimo = time.monotonic()
        self.n += 1

    def cb_depth(self, msg):
        # header de 12 bytes (ConfigHeader de compressed_depth_image_transport) + PNG 16 bits
        d = cv2.imdecode(np.frombuffer(msg.data[12:], np.uint8), cv2.IMREAD_UNCHANGED)
        if d is None or d.dtype != np.uint16:
            return
        h, w = d.shape[:2]
        self.pub_d.publish(Image(header=msg.header, height=h, width=w, encoding="16UC1",
                                 step=w * 2, data=d.tobytes()))

    def vigilar(self):
        sin = time.monotonic() - self.ultimo
        if sin > 3.0 and not self.avisado:
            self.get_logger().warn(f"Sin imágenes del carro hace {sin:.0f} s "
                                   "(¿WiFi? ¿./carro_camara3d.sh estado?)")
            self.avisado = True
        elif sin <= 3.0 and self.avisado:
            self.get_logger().info("Imágenes del carro llegando otra vez")
            self.avisado = False

    def reporte(self):
        self.get_logger().info(f"{self.n / 10.0:.1f} imágenes/s del carro")
        self.n = 0


def main():
    rclpy.init()
    node = Descomprimir()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
