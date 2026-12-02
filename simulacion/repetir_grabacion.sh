#!/usr/bin/env bash
# Repite una grabación (de la simulación o del carro) con ORB-SLAM3 + EKF + rejilla, sin abrir Gazebo.
#   ./repetir_grabacion.sh <carpeta del bag> [nombre del mapa] [carpeta de resultados]
# Usa el dominio 43, así puede correr al mismo tiempo que la simulación (42).
DIR="$(cd "$(dirname "$0")" && pwd)"; source "$DIR/sim_env.sh"
export ROS_DOMAIN_ID=43
BAG="${1:?falta la carpeta del bag}"; MAPA="${2:-repetido}"; RES="${3:-$HOME/carrito_nav/resultados/$MAPA}"
LOG="$RES/log"; mkdir -p "$LOG"
setsid ros2 launch orbslam3_ros2 orbslam3.launch.py atlas_save:="$MAPA" use_sim_time:=true > "$LOG/orb.txt" 2>&1 & ORB=$!
setsid ros2 launch carrito_nav nav.launch.py modo:=mapear mapa:="$MAPA" use_sim_time:=true > "$LOG/nav.txt" 2>&1 & NAV=$!
setsid ros2 run carrito_gazebo registro --ros-args -p use_sim_time:=true -p carpeta:="$RES" > "$LOG/registro.txt" 2>&1 & REG=$!
sleep 3
# ORB-SLAM3 tarda unos segundos en cargar; mientras, el carro de la grabación aún está quieto
ros2 bag play "$BAG" --clock 200 --start-offset 0 --read-ahead-queue-size 2000 > "$LOG/bag.txt" 2>&1 < /dev/null
ros2 service call /nav/guardar_mapa std_srvs/srv/Trigger | tail -1
for p in $ORB $REG $NAV; do kill -INT -- -$p 2>/dev/null; done
for _ in $(seq 1 60); do kill -0 -- -$ORB 2>/dev/null || break; sleep 1; done
for p in $ORB $REG $NAV; do kill -TERM -- -$p 2>/dev/null; done
/usr/bin/python3 "$DIR/evaluar.py" "$RES" "$HOME/carrito_nav/mapas/$MAPA"
