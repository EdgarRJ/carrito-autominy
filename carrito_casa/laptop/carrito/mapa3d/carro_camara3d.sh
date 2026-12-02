#!/usr/bin/env bash
# Prepara la cámara del carro para el mapa 3D (ejecutar ya conectado al WiFi 'carrito').
#   ./carro_camara3d.sh            detiene camera_node y lanza RealSense (color+profundidad) + compresor
#   ./carro_camara3d.sh estado     muestra qué está corriendo en el carro
#   ./carro_camara3d.sh restaurar  apaga RealSense/compresor y vuelve a lanzar el camera_node original
# Reiniciar el carro también lo deja todo como estaba. Pide la contraseña del carro (robotrobot).
# Los comandos van por stdin (bash -s) para que pkill/pgrep -f no se encuentren a sí mismos.
CARRO=karr@10.10.10.2
DIR="$(cd "$(dirname "$0")" && pwd)"
ACCION="${1:-iniciar}"

ENV='source /opt/ros/humble/setup.bash; source ~/autominy_ws/install/setup.bash
export ROS_DOMAIN_ID=88 ROS_LOCALHOST_ONLY=0 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI="<CycloneDDS><Domain><General><Interfaces><NetworkInterface name=\"wlp0s20f3\"/></Interfaces></General></Domain></CycloneDDS>"'

case "$ACCION" in
iniciar)
  REMOTO="$ENV"'
pkill -INT -f camera_comp/lib/camera_comp/camera_node && echo "camera_node detenido"
if ! pgrep -f realsense2_camera_node >/dev/null; then
  sleep 2
  setsid nohup ros2 launch realsense2_camera rs_launch.py camera_namespace:=sensors camera_name:=camera \
    enable_color:=true enable_depth:=true align_depth.enable:=true enable_infra1:=false enable_infra2:=false \
    pointcloud.enable:=false rgb_camera.color_profile:=640,480,15 depth_module.depth_profile:=640,480,15 \
    rgb_camera.backlight_compensation:=true rgb_camera.saturation:=70 \
    > /tmp/realsense.log 2>&1 < /dev/null &
  echo "RealSense lanzada"
else echo "RealSense ya estaba corriendo"; fi
pkill -f mapa3d_rs_compress.py; sleep 1
setsid nohup python3 /home/karr/mapa3d_rs_compress.py --rate 10 > /tmp/rs_compress.log 2>&1 < /dev/null &
echo "Compresor lanzado (10 Hz)"'
  # un solo login: el script viaja en base64 dentro del mismo stdin
  B64=$(base64 -w0 "$DIR/rs_compress.py")
  printf '%s\n%s\n' "echo $B64 | base64 -d > /home/karr/mapa3d_rs_compress.py" "$REMOTO" | ssh $CARRO 'bash -s'
  ;;
estado)
  ssh $CARRO 'bash -s' <<'EOF'
pgrep -af 'realsense2_camera_node|mapa3d_rs_compress|camera_comp' | cut -c1-120
tail -2 /tmp/rs_compress.log 2>/dev/null
EOF
  ;;
restaurar)
  printf '%s\n' "$ENV" '
pkill -f mapa3d_rs_compress.py; pkill -INT -f realsense2_camera; sleep 3
setsid nohup ros2 run camera_comp camera_node --ros-args -r __node:=camera_node -r __ns:=/sensors > /tmp/camera_node.log 2>&1 < /dev/null &
echo "Restaurado: camera_node publicando /camera/image_raw/compressed"' | ssh $CARRO 'bash -s'
  ;;
*) echo "uso: $0 [iniciar|estado|restaurar]"; exit 1;;
esac
