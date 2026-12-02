#!/usr/bin/env bash
# Graba un recorrido completo (cámara, LiDAR, IMU, odometría y pose real) para probar ORB-SLAM3 sin repetir la simulación.
#   ./grabar_recorrido.sh [nombre]    -> ~/carrito_nav/bags/<nombre>   (unos 8 min y ~11 GB)
DIR="$(cd "$(dirname "$0")" && pwd)"; source "$DIR/sim_env.sh"
B="$HOME/carrito_nav/bags/${1:-recorrido}"
[ -e "$B" ] && { echo "Ya existe $B"; exit 1; }
mkdir -p "$(dirname "$B")"
LOG=$(mktemp)
GUI=false "$DIR/sim.sh" abrir > "$LOG" 2>&1 &
sleep 12
ros2 bag record -s mcap -o "$B" --max-cache-size 1000000000 --topics /sensors/camera/color/image_raw /sensors/camera/color/camera_info \
  /sensors/camera/aligned_depth_to_color/image_raw /sensors/odom /sensors/imu /sensors/scan /sim/ground_truth \
  /sim/ground_truth_world /tf /tf_static /robot_description --use-sim-time > "$LOG.bag" 2>&1 &
BAG=$!
sleep 4
ros2 run carrito_gazebo ruta_mapeo --ros-args -p use_sim_time:=true -p esperar_orb:=false > "$LOG.ruta" 2>&1 &
RUTA=$!
until grep -q "RECORRIDO TERMINADO" "$LOG.ruta" || ! kill -0 $RUTA 2>/dev/null; do sleep 2; done
tail -1 "$LOG.ruta"
sleep 1; pkill -INT -P $BAG 2>/dev/null; kill -TERM $BAG; kill -TERM $RUTA; wait $BAG
"$DIR/sim.sh" parar
ros2 bag info "$B" | head -30
