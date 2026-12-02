#!/usr/bin/env python3
import sys
import cv2
import numpy as np

import rclpy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from sensor_msgs.msg import CompressedImage


class CameraCapture(Node):
    def __init__(self):
        super().__init__('camera')
        self.img_pub = self.create_publisher(CompressedImage, '/camera/image_raw/compressed', 10)
        self.cam = cv2.VideoCapture(4)
        self.cam.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.cam.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
        self.timer = self.create_timer(1.0 / 10.0 , self.update)#self.timer = self.create_timer(1.0 / 120.0 , self.update)

    def publish_compressed_img(self, img):
        msg = CompressedImage()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.format = 'jpeg'
        # Encode to JPEG and assign bytes to msg.data
        success, enc = cv2.imencode('.jpg', img)
        if not success:
            self.get_logger().warn('JPEG encode failed; skipping frame')
            return
        msg.data = enc.tobytes()
        self.img_pub.publish(msg)

    def update(self):
        if not self.cam.isOpened():
            self.get_logger().warn('Camera is not opened')
            return
        ret, frame = self.cam.read()
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        frame = cv2.resize(frame, (0,0), fx=0.5, fy=0.5)
        if not ret:
            self.get_logger().warn('Failed to read frame from camera')
            return
        # (Calibration removed as requested)
        self.publish_compressed_img(frame)

    def stop(self):
        if self.timer is not None:
            self.timer.cancel()
        if self.cam is not None:
            self.cam.release()
        cv2.destroyAllWindows()
        self.get_logger().info('Camera stopped')

    def destroy_node(self):
        # Ensure resources are released on shutdown
        self.stop()
        super().destroy_node()


# --- main (as requested pattern) ---

def main(args=None):
    rclpy.init(args=args)

    node = CameraCapture()

    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
