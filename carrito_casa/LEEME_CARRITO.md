# Carrito AutoMiny 88: todo para trabajar en casa (17 nov 2026)

## Contenido del zip

| Carpeta | Qué es |
|---|---|
| `carro_NUC/autominy_ws_src/` | **Código fuente completo del carro** (`~/autominy_ws/src` del NUC): URDF, mallas 3D, simulador Gazebo, controladores, localización, mensajes |
| `carro_NUC/robot_description.urdf` | URDF ya resuelto (el que publica el carro real) |
| `carro_NUC/topicos.txt`, `nodos.txt` | Tópicos (con tipo) y nodos del carro real funcionando |
| `carro_NUC/frames_*.pdf / .gv` | Árbol de TF del carro real |
| `carro_NUC/paquetes_ros_humble.txt` | Paquetes ROS instalados en el carro (versiones exactas) |
| `carro_NUC/autostart.sh`, `autominy.service.txt`, `sistema.txt` | Cómo arranca el carro, SO, USB |
| `laptop/carrito/` | Carpeta del proyecto en la laptop: scripts de conexión, PDFs, `yolo/`, `mapa3d/` |
| `laptop/ros2_ws_src/carrito_ps5/` | Paquete del mando PS5 |

---

## 1. El carro real

- **Computadora**: Intel NUC (`NUC2`), Ubuntu 22.04, **ROS 2 Humble**, x86_64.
- **Red**: WiFi del carro `carrito` (sin internet). Carro `10.10.10.2`; laptop `10.10.10.215` (manual, >210).
  SSH `karr@10.10.10.2` (contraseña en `autominy_instructions.pdf`).
- **DDS**: `ROS_DOMAIN_ID=88`, `RMW_IMPLEMENTATION=rmw_cyclonedds_cpp`, interfaz del carro `wlp0s20f3`.
- **Arranque**: `autominy.service` → `~/autostart.sh` → `ros2 launch autominy Live.launch` → `Core.launch`
  (sensores, autonomics, control, actuadores).
- **Sensores**: RealSense **D435** (USB 3.2), RPLidar A2 (`/sensors/scan`), IMU BNO055 (`/sensors/imu`),
  Arduino (ticks de rueda, ángulo de dirección, voltaje), odometría de ruedas + EKF (`ekf_se_map`).
- **Geometría** (de `sim_car_controller`): distancia entre ejes **0.26 m**, entre ruedas **0.165 m**,
  diámetro de rueda **0.063 m**. Ackermann (no gira sobre su eje).

### Tópicos clave (lista completa en `carro_NUC/topicos.txt`)
| Tópico | Tipo | Nota |
|---|---|---|
| `/actuators/speed_normalized` | `autominy_msgs/NormalizedSpeedCommand` | -1..1 (lo usa el mando PS5) |
| `/actuators/steering_normalized` | `autominy_msgs/NormalizedSteeringCommand` | izquierda=+1, derecha=-1 |
| `/actuators/speed_pwm`, `/actuators/steering_pwm` | PWM | los usa el controlador simulado |
| `/sensors/odom` | `nav_msgs/Odometry` | odometría de ruedas |
| `/sensors/scan` | `sensor_msgs/LaserScan` | lidar |
| `/sensors/imu` | `sensor_msgs/Imu` | |
| `/sensors/arduino/ticks`, `/steering_angle`, `/voltage` | autominy_msgs | |
| `/sensors/map`, `/sensors/localization/filtered_map` | mapa y pose localizada | `map_server` + EKF |
| `/simulation/odom_ground_truth` | `nav_msgs/Odometry` | sólo en simulación |

### TF
`map → odom → base_link → board → camera_board → camera_bottom_screw_frame → camera_link → camera_depth_frame → camera_color_frame → camera_color_optical_frame`
(+ `laser`, `imu`, `bno055`, `rear_camera_*`). `map→odom` lo publica el EKF del carro.
Cámara respecto a `base_link`: **x=0.007, y=0.017, z=0.257 m, pitch 11.46° hacia abajo** (según URDF).

### Cámara RealSense D435
- **Por defecto el carro NO lanza el driver de la RealSense**: corre `camera_comp/camera_node`, que abre
  `/dev/video4` y publica **gris 320×240 a 10 Hz** en `/camera/image_raw/compressed`.
- El driver `realsense2_camera` 4.56.4 sí está instalado. Nuestro script lo lanza en `/sensors/camera`
  (color + profundidad alineada 640×480 a 15 Hz, `backlight_compensation=true`, `saturation=70`).
- Intrínsecos color 640×480: **fx=615.35, fy=615.50, cx=324.86, cy=248.31**, sin distorsión.
- Profundidad: buena hasta ~3.5 m; a 5–6 m el ruido produce "rayas".
- El carro **no** tiene plugins de compresión de image_transport → usamos `mapa3d/rs_compress.py`.

---

## 2. Simulador que YA trae el carro (`autominy_ws_src/autominy_simulator`)

- **Gazebo Classic (gazebo 11) + ROS 2 Humble** (`gazebo_ros`, `gazebo_ros2_control`).
- Lanzar todo: `ros2 launch autominy Simulated.launch` (= `Core.launch` con `live:=false` +
  `autominy_sim/Simulation.launch.py`). También `ThreeSimulatedVehicles.launch`.
- Mundo: `world_description/urdf/circuits/lab.urdf` + `model/world.dae` (el laboratorio, con
  `wall.png` de 46 MB incluido).
- Plugins del carro (`car_description/urdf/car.xacro`):
  - `gazebo_ros2_control` + controlador propio `sim_car_controller` (escucha `/actuators/speed_pwm`
    y `/actuators/steering_pwm`, publica ticks/ángulo/voltaje como el Arduino real).
  - IMU → `/sensors/imu`; lidar 360 muestras, 0.15–8 m, 10 Hz.
  - Cámara color 640×480 15 Hz (FOV 0.954 rad) → `/sensors/camera/color/image_rect_color`.
  - Cámara de profundidad 640×480 15 Hz (FOV 1.39 rad) → `/sensors/camera/depth/image_rect_raw`
    (**no está alineada al color**, a diferencia del carro real).
  - `p3d` → `/simulation/odom_ground_truth` (pose perfecta, útil para evaluar SLAM).

## 3. Cómo emularlo en casa

Tu laptop es **Ubuntu 24.04 + ROS 2 Jazzy en ARM64**. Gazebo Classic **no existe para Jazzy/24.04**,
así que hay dos caminos:

### Opción A (recomendada): contenedor Humble, simulador tal cual
```bash
sudo apt install -y docker.io && sudo usermod -aG docker $USER   # cerrar sesión y volver a entrar
xhost +local:docker
docker run -it --name autominy --net=host --ipc=host -e DISPLAY=$DISPLAY \
  -v /tmp/.X11-unix:/tmp/.X11-unix -v ~/carrito_casa/carro_NUC/autominy_ws_src:/ws/src \
  --device /dev/dri osrf/ros:humble-desktop bash
# dentro del contenedor:
apt update && apt install -y ros-humble-gazebo-ros-pkgs ros-humble-gazebo-ros2-control \
  ros-humble-ros2-control ros-humble-ros2-controllers ros-humble-robot-localization \
  ros-humble-nav2-map-server ros-humble-xacro python3-colcon-common-extensions
cd /ws && rosdep update && rosdep install --from-paths src -i -y --skip-keys "librealsense2 realsense2_camera"
colcon build --symlink-install && source install/setup.bash
export ROS_DOMAIN_ID=88 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp   # (apt install ros-humble-rmw-cyclonedds-cpp)
ros2 launch autominy Simulated.launch
```
- Con `--net=host` y el mismo `ROS_DOMAIN_ID`, desde la laptop (Jazzy) ves los tópicos del simulador,
  igual que con el carro real (el mando PS5, YOLO y RTAB-Map funcionan desde fuera del contenedor).
  **Para casa usa otro dominio** (p. ej. `ROS_DOMAIN_ID=42`) y un `CYCLONEDDS_URI` con la interfaz `lo`,
  para no chocar con nada.
- `osrf/ros:humble-desktop` existe para arm64; si Gazebo Classic falla en ARM, usar la opción B.
- Algunos paquetes del workspace son de hardware (serial, bno055, arduino, rplidar): si no compilan,
  `colcon build --packages-skip <paquete>` — en simulación no se usan.

### Opción B: portar a Gazebo Harmonic + Jazzy (nativo)
- `sudo apt install ros-jazzy-ros-gz ros-jazzy-gz-ros2-control` (antes `sudo apt update`).
- En `car.xacro`: `libgazebo_ros2_control.so` → `gz_ros2_control-system`; cámaras/lidar/IMU → sensores
  `gz` + `ros_gz_bridge`; `spawn_entity.py` → `ros_gz_sim create`; `p3d` → `OdometryPublisher`.
- Recompilar `sim_car_controller` contra Jazzy (la API de ros2_control cambia poco).
- Más trabajo, pero queda nativo y con mejor rendimiento.

### Nuestras herramientas con el simulador
- Mando: `mando` (usa `/actuators/*_normalized`; verificar si el simulador los procesa o sólo PWM —
  en el carro real los convierte `hardware_calibration` de `Core.launch`, que también corre en simulación).
- YOLO: `yolo/yolo.sh --topic /sensors/camera/color/image_rect_color`.
- Mapa 3D: en simulación color y profundidad no están alineados y no hay compresión → correr RTAB-Map
  directo con `rgb_topic`/`depth_topic` crudos (sin `descomprimir.py`) o registrar la profundidad con
  `depth_image_proc/register`.

---

## 4. Lo que hicimos en la laptop (`laptop/carrito/`)

| Archivo | Uso |
|---|---|
| `carrito_env.sh` | Entorno: Jazzy, dominio 88, CycloneDDS en `wlp1s0f0`, alias `mando`, `vel0`, `camara`, `carro_ssh` |
| `LEEME_sin_internet.txt` | Pasos para conectar y manejar con el mando |
| `yolo/yolo.sh` | YOLO11n sobre la cámara (auto-detecta tópico; `--webcam`, `--topic`, `--imgsz`). Venv `~/venvs/yolo_ros` (numpy 1.26, torch CPU) |
| `mapa3d/carro_camara3d.sh` | `iniciar` / `estado` / `restaurar` la cámara del carro (RealSense + compresor) |
| `mapa3d/rs_compress.py` | Corre en el carro: JPEG + PNG 16 bits, ~1 MB/s, best effort, vigilante que rehace la suscripción |
| `mapa3d/descomprimir.py` | Corre en la laptop: descomprime a `/mapa3d/color` y `/mapa3d/depth` |
| `mapa3d/mapa3d.sh` | RTAB-Map + rtabmap_viz con odometría del carro; frame `rtabmap_map`, no publica TF. Guarda mapas viejos en `mapas/` |
| `mapa3d/exportar.sh` | Exporta nube `.ply` + malla `.obj` + trayectoria desde `rtabmap.db` |
| `mapa3d/export/rtabmap_20261117_1031/` | Primer mapa exportado (tomado casi sin mover el carro) |

## 5. Lecciones aprendidas (problemas que ya resolvimos)

1. La laptop tiene **un solo WiFi**: en `carrito` no hay internet.
2. `ros2 daemon stop` después de cada cambio de red.
3. Humble (carro) ↔ Jazzy (laptop) se entienden para mensajes normales. Los errores
   `string data is not null-terminated / invalid data size (serdata.cpp:384)` en el carro son ruido.
4. Por WiFi **nunca publicar en RELIABLE imágenes grandes**: el publicador se traba para siempre.
   Imágenes crudas (23 MB/s) no caben en el WiFi → comprimir en el carro.
5. En el propio carro, una suscripción **best effort** a imágenes crudas se quedaba muda → RELIABLE local.
6. `rtabmap.launch.py compressed:=true` está roto en Jazzy (pasa mal los argumentos a `republish`).
7. `pkill -f X` dentro de `ssh host "...X..."` mata su propia sesión → mandar los comandos por `bash -s`.
8. El reloj del carro va ~40 s atrasado respecto a la laptop (por ahora no afecta; sincronizar si se
   integra con otros sistemas).
9. Mapa 3D: **hay que recorrer el espacio** (no girar en un punto) y cerrar el recorrido donde empezó.
   Si el carro se mueve a mano, la odometría de ruedas no lo ve → usar odometría visual.
10. Color: con contraluz (ventanas) las personas salían oscuras → `backlight_compensation=true`.
    Medir la autoexposición sólo en el centro lo empeoró.

## 6. Pendientes / ideas
- Integrar con el SLAM del compañero (acordar frames: quién publica `map→odom`).
- Modo de odometría visual para mover la cámara a mano.
- Sincronizar relojes (chrony) carro ↔ laptop.
- Opcional: instalar llave SSH (`ssh-copy-id karr@10.10.10.2`) para no teclear la contraseña.
