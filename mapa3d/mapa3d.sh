#!/usr/bin/env bash
# Mapa 3D RGB en tiempo real con RTAB-Map (corre en la laptop, WiFi 'carrito').
# Antes: ./carro_camara3d.sh   (lanza RealSense + compresor en el carro)
#
#   ./mapa3d.sh              mapa nuevo (el anterior se guarda en mapas/) con la odometría del carro (TF odom->base_link)
#   ./mapa3d.sh continuar    sigue agregando al mapa guardado
#   ./mapa3d.sh sinviz       sin ventana de rtabmap_viz (pruebas)
#
# El mapa se guarda en mapa3d/rtabmap.db  (abrir después con: rtabmap-databaseViewer rtabmap.db,
# o exportar la nube a .ply desde ahí: File > Export 3D clouds).
#
# Frames: el mapa usa el frame 'rtabmap_map' y NO publica TF, para no pelear con el
# map->odom del EKF del carro ni con el SLAM del compañero.
#
# Nota: el carro manda las imágenes comprimidas (JPEG + PNG de 16 bits, ~1 MB/s). Se descomprimen
# aquí con descomprimir.py (best effort). No se usa 'compressed:=true' del launch de RTAB-Map porque en
# Jazzy pasa mal los argumentos a republish y no descomprime nada.
DIR="$(cd "$(dirname "$0")" && pwd)"
source "$DIR/../carrito_env.sh" >/dev/null

DB_ARGS="--delete_db_on_start"
VIZ=true
for a in "$@"; do
  case $a in
    continuar) DB_ARGS="" ;;
    sinviz) VIZ=false ;;
  esac
done

# Mapa nuevo: el anterior NO se borra, se guarda en mapas/rtabmap_<fecha>.db (si tenía algo)
if [ -n "$DB_ARGS" ] && [ -s "$DIR/rtabmap.db" ]; then
  mkdir -p "$DIR/mapas"
  GUARDADO="$DIR/mapas/rtabmap_$(date -r "$DIR/rtabmap.db" +%Y%m%d_%H%M%S).db"
  mv "$DIR/rtabmap.db" "$GUARDADO" && echo "Mapa anterior guardado en $GUARDADO"
fi

CAM=/sensors/camera
# descompresor propio en best effort (image_transport republish suscribe en reliable y no se
# puede mezclar con el compresor del carro, que publica best effort para no trabarse)
python3 "$DIR/descomprimir.py" &
P1=$!
trap 'kill -INT $P1 2>/dev/null; wait $P1 2>/dev/null' EXIT

ros2 launch rtabmap_launch rtabmap.launch.py \
  rgb_topic:=/mapa3d/color depth_topic:=/mapa3d/depth camera_info_topic:=$CAM/color/camera_info \
  compressed:=false \
  frame_id:=base_link visual_odometry:=false odom_frame_id:=odom \
  map_frame_id:=rtabmap_map publish_tf_map:=false \
  approx_sync:=true wait_for_transform:=0.5 topic_queue_size:=5 \
  database_path:="$DIR/rtabmap.db" \
  rtabmap_viz:=$VIZ \
  rtabmap_args:="$DB_ARGS --Reg/Force3DoF true --RGBD/LinearUpdate 0.05 --RGBD/AngularUpdate 0.05 --Grid/RangeMax 3.5 --Grid/3D true --Grid/CellSize 0.02 --Grid/DepthDecimation 2 --Rtabmap/DetectionRate 2"
