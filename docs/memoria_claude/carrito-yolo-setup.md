---
name: carrito-yolo-setup
description: "YOLO on the AutoMiny cart camera — use venv ~/venvs/yolo_ros (old ~/venvs/yolo is broken), launcher yolo/yolo.sh"
metadata:
  node_type: memory
  type: project
  originSessionId: 75182050-6dd2-4959-b302-74429fe1df75
  modified: 2026-11-17T15:31:54.089Z
---

YOLO over the cart's (carrito 88, ROS 2 Jazzy) camera lives in `~/Documentos/proyectos/Robótica/carrito/yolo/` (`yolo.sh` → `yolo_camara.py`, model `yolo11n.pt`). User confirmed it runs well on 2026-11-17.

**Why:** `~/venvs/yolo` was made with Python 3.10 before the upgrade to 24.04 and is empty/broken; `~/venvs/yolo_ros` (system-site-packages, numpy pinned 1.26.4 for ROS compatibility, torch CPU) replaced it. On the cart's WiFi there is no internet, so dependencies/weights must be fetched beforehand on wls-Robotica.

**How to apply:** install new pip deps into `~/venvs/yolo_ros` with numpy constrained to 1.26.4, and only while on internet. Python tests that import rclpy must not use `-I` (ROS lives on PYTHONPATH).
