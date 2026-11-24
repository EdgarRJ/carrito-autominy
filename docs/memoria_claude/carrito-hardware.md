---
name: carrito-hardware
description: "AutoMiny cart 88 internals — NUC Humble at 10.10.10.2, RealSense D435 not launched by default, cart WiFi has no internet, 3D map setup in carrito/mapa3d"
metadata:
  node_type: memory
  type: project
  originSessionId: 75182050-6dd2-4959-b302-74429fe1df75
  modified: 2026-11-17T16:03:14.856Z
---

Cart (carrito 88): NUC2, Ubuntu 22.04, ROS Humble, `ssh karr@10.10.10.2`. Boots `autominy.service` → `~/autostart.sh` → `ros2 launch autominy Live.launch`. Has RealSense D435, RPLidar (/sensors/scan), BNO055 IMU, wheel odometry + EKF (`ekf_se_map` publishes map->odom; odom->base_link exists). URDF already has camera_* frames.

By default the RealSense driver is NOT launched; `camera_comp/camera_node` opens /dev/video4 and publishes grayscale 320x240 @10Hz on /camera/image_raw/compressed. Cart lacks image_transport compression plugins and has no internet.

3D map setup (2026-11-17), in `~/Documentos/proyectos/Robótica/carrito/mapa3d/`: `carro_camara3d.sh [iniciar|estado|restaurar]` (stops camera_node, launches realsense2_camera in /sensors/camera + `rs_compress.py` compressor, ~1 MB/s), `mapa3d.sh` (RTAB-Map on laptop, cart odom, frame rtabmap_map, no TF publish). Verified working.

**Why / gotchas:**
- Laptop has one WiFi: switching to `carrito` kills Claude's internet. Do cart work inside one Bash call that switches, works, and restores `wls-Robotica` in a trap.
- rtabmap.launch.py `compressed:=true` is broken on Jazzy (passes republish transports positionally); laptop uses own `descomprimir.py`.
- A RELIABLE publisher over the cart WiFi stalled permanently after ~2 min of driving; cart compressor and laptop decompressor are BEST_EFFORT (verified recovering after an 8 s WiFi cut).
- Humble(cart)↔Jazzy(laptop) logs `string data is not null-terminated / invalid data size (serdata.cpp:384)` on the cart: harmless noise.
- `pkill -f X` inside `ssh host "...X..."` kills its own shell; send remote commands via `ssh host 'bash -s'` on stdin.
- Cart clock is ~40 s behind the laptop (consistent stamps, so harmless so far).
- User declined/blocked a persistent SSH key for the cart; scripts prompt for password.

Cart's own simulator (`~/autominy_ws/src/autominy_simulator`, `ros2 launch autominy Simulated.launch`) is Gazebo Classic + Humble — not available on the laptop's Jazzy/24.04; options: Humble Docker or port to Gazebo Harmonic. Full take-home bundle (cart src, URDF, topics, TF, README) at `~/Documentos/proyectos/Robótica/carrito_casa_2026-11-17.zip` (2026-11-17).

`mapa3d.sh` now moves the previous rtabmap.db to `mapas/` instead of deleting it (user lost a map once to --delete_db_on_start).

Related: [[carrito-yolo-setup]]

NUC survey 2026-11-24: i5-8259U 4c/8t x86_64 AVX2, 7.6 GB RAM (6.2 free under Live.launch, ~20% CPU), 85 GB free, gcc 11.4, cmake 3.22, OpenCV 4.5.4, Eigen 3.4, Boost 1.74. Missing for ORB-SLAM3: Pangolin, libglew/libepoxy/libgl dev, libssl-dev; no torch, no rtabmap. Decision: try ORB-SLAM3 onboard (hybrid ORB-SLAM3+EKF+LiDAR grid+RRT*, RTAB-Map as reference). Non-interactive ssh works with SSH_ASKPASS + SSH_ASKPASS_REQUIRE=force (temp askpass in scratchpad, deleted after). Full project snapshot + CONTEXTO_PROYECTO.md: ~/Escritorio/proyecto_carrito_2026-11-24.zip.
