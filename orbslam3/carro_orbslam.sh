#!/usr/bin/env bash
# ORB-SLAM3 a bordo del carro. Se ejecuta desde la laptop, ya conectada al WiFi 'carrito'.
#
#   ./carro_orbslam.sh mapear [nombre]      prende la RealSense (si no corre) y ORB-SLAM3 en modo mapeo.
#                                           Al detener guarda ~/orbslam3/datos/<nombre>.osa en el carro (default: lab).
#                                           Si ya existía, el anterior se renombra con la fecha (no se pierde).
#   ./carro_orbslam.sh localizar [nombre]   carga <nombre>.osa y SOLO se localiza en ese mapa (para navegar)
#   ./carro_orbslam.sh detener              Ctrl+C a ORB-SLAM3: guarda atlas y trayectorias (puede tardar ~1 min)
#   ./carro_orbslam.sh estado               procesos, carga del CPU y últimas líneas del log
#   ./carro_orbslam.sh log                  sigue el log en vivo (Ctrl+C para salir)
#   ./carro_orbslam.sh traer                copia ~/orbslam3/datos del carro a orbslam3/datos_carro/
#
# Tópicos (se ven desde la laptop): /orbslam3/odom  /orbslam3/path  /orbslam3/state (2 = OK, 3/4 = perdido)
# Servicios: /orbslam3/localization_mode (SetBool)   /orbslam3/reset (Trigger)
# La contraseña del carro se pide una vez por comando (conexión SSH compartida).
CARRO=karr@10.10.10.2
DIR="$(cd "$(dirname "$0")" && pwd)"
ACCION="${1:-estado}"
NOMBRE="${2:-lab}"
SOCK="/tmp/ssh-carro-$USER"
SSH=(ssh -o ControlMaster=auto -o ControlPath="$SOCK" -o ControlPersist=60 -o ConnectTimeout=10 "$CARRO")

ENV='source /opt/ros/humble/setup.bash; source ~/autominy_ws/install/setup.bash; source ~/orb_ws/install/setup.bash
export ROS_DOMAIN_ID=88 ROS_LOCALHOST_ONLY=0 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI="<CycloneDDS><Domain><General><Interfaces><NetworkInterface name=\"wlp0s20f3\"/></Interfaces></General></Domain></CycloneDDS>"
mkdir -p ~/orbslam3/datos'

# Igual que mapa3d/carro_camara3d.sh iniciar: RealSense color+profundidad alineada + compresor para la laptop
REALSENSE='if ! pgrep -f realsense2_camera_node >/dev/null; then
  pkill -INT -f camera_comp/lib/camera_comp/camera_node && echo "camera_node detenido"; sleep 2
  setsid nohup ros2 launch realsense2_camera rs_launch.py camera_namespace:=sensors camera_name:=camera \
    enable_color:=true enable_depth:=true align_depth.enable:=true enable_infra1:=false enable_infra2:=false \
    pointcloud.enable:=false rgb_camera.color_profile:=640,480,15 depth_module.depth_profile:=640,480,15 \
    rgb_camera.backlight_compensation:=true rgb_camera.saturation:=70 > /tmp/realsense.log 2>&1 < /dev/null &
  echo "RealSense lanzada"; sleep 6
  pgrep -f mapa3d_rs_compress.py >/dev/null || [ ! -f ~/mapa3d_rs_compress.py ] || \
    { setsid nohup python3 ~/mapa3d_rs_compress.py --rate 10 > /tmp/rs_compress.log 2>&1 < /dev/null & echo "compresor lanzado"; }
else echo "RealSense ya estaba corriendo"; fi'

# La señal va directo al nodo: lo que se lanza con & por ssh nace ignorando Ctrl+C, y 'ros2 launch' no la pasaba
# (el 2-dic el mapa no se guardaba por eso).
DETENER='if pgrep -f orbslam3_ros2/lib/orbslam3_ros2/rgbd_node >/dev/null; then
  pkill -INT -f orbslam3_ros2/lib/orbslam3_ros2/rgbd_node; echo -n "Deteniendo ORB-SLAM3 (guardando)"
  for i in $(seq 1 120); do pgrep -f orbslam3_ros2/lib/orbslam3_ros2/rgbd_node >/dev/null || break; sleep 1; echo -n .; done; echo
  pgrep -f orbslam3_ros2/lib/orbslam3_ros2/rgbd_node >/dev/null && echo "!! sigue corriendo" || echo "ORB-SLAM3 detenido"
else echo "ORB-SLAM3 no estaba corriendo"; fi'

remoto() { "${SSH[@]}" "NOMBRE='$NOMBRE' bash -s"; }

case "$ACCION" in
mapear)
  remoto <<EOF
$ENV
$REALSENSE
$DETENER
cd ~/orbslam3/datos
[ -f "\$NOMBRE.osa" ] && mv "\$NOMBRE.osa" "\${NOMBRE}_\$(date +%Y%m%d_%H%M%S).osa" && echo "atlas anterior respaldado"
setsid nohup env --default-signal=INT ros2 launch orbslam3_ros2 orbslam3.launch.py atlas_save:="\$NOMBRE" > ~/orbslam3/datos/orbslam3.log 2>&1 < /dev/null &
echo "ORB-SLAM3 MAPEANDO -> ~/orbslam3/datos/\$NOMBRE.osa al detener"
EOF
  ;;
localizar)
  remoto <<EOF
$ENV
[ -f ~/orbslam3/datos/\$NOMBRE.osa ] || { echo "No existe ~/orbslam3/datos/\$NOMBRE.osa en el carro"; ls ~/orbslam3/datos/*.osa 2>/dev/null; exit 1; }
$REALSENSE
$DETENER
setsid nohup env --default-signal=INT ros2 launch orbslam3_ros2 orbslam3.launch.py atlas_load:="\$NOMBRE" localizar:=true \
  > ~/orbslam3/datos/orbslam3.log 2>&1 < /dev/null &
echo "ORB-SLAM3 LOCALIZANDO en \$NOMBRE.osa (mueve un poco el carro hasta que /orbslam3/state sea 2)"
EOF
  ;;
detener)
  remoto <<EOF
$ENV
$DETENER
EOF
  ;;
estado)
  remoto <<'EOF'
echo "== procesos"; pgrep -fa "rgbd_node|realsense2_camera_node|mapa3d_rs_compress|camera_node" | cut -c1-110
echo "== carga"; uptime; free -h | sed -n 2p
echo "== atlas"; ls -lh ~/orbslam3/datos/*.osa 2>/dev/null || echo "(ninguno)"
echo "== log"; tail -8 ~/orbslam3/datos/orbslam3.log 2>/dev/null
EOF
  ;;
log)
  "${SSH[@]}" -t 'tail -f ~/orbslam3/datos/orbslam3.log'
  ;;
traer)
  mkdir -p "$DIR/datos_carro"
  "${SSH[@]}" 'tar -C ~/orbslam3/datos -cf - .' | tar -xf - -C "$DIR/datos_carro" && echo "Copiado a $DIR/datos_carro" && ls -lh "$DIR/datos_carro"
  ;;
*)
  sed -n 2,16p "$0"; exit 1 ;;
esac
