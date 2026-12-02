#!/usr/bin/env bash
# El proyecto completo en Gazebo.
#   ./sim.sh abrir                solo Gazebo con el carro
#   ./sim.sh mapear [mapa]        el carro recorre el hall solo y hace el mapa (unos 10 min)
#   ./sim.sh navegar [mapa]       carga el mapa; en RViz usa "2D Goal Pose" para mandarlo a un punto
#   ./sim.sh probar [mapa]        manda una lista de metas y mide el error (con 'navegar' ya corriendo)
#   ./sim.sh obstaculo X Y        pone una caja sorpresa que no está en el mapa (metros del mundo de Gazebo)
#   ./sim.sh quitar               quita la caja sorpresa
#   ./sim.sh parar                cierra todo y guarda el mapa de ORB-SLAM3
# Sin ventanas:  GUI=false RVIZ=false ./sim.sh mapear        Mapa por defecto: sim_lab
DIR="$(cd "$(dirname "$0")" && pwd)"
source "$DIR/sim_env.sh"
MAPA="${2:-sim_lab}"; GUI="${GUI:-true}"; RVIZ="${RVIZ:-true}"
PIDF=/tmp/carrito_sim_$USER.pid
PROCESOS='[g]z sim .*hall_lab|lib/[c]arrito_gazebo/|lib/[c]arrito_nav/|[o]rbslam3_ros2/rgbd_node|[p]arameter_bridge.*puente|__node:=[m]ap_a_odom'

lanzar() {
  if pgrep -f "$PROCESOS" >/dev/null; then echo "Ya hay una simulación abierta. Ciérrala con: $0 parar"; exit 1; fi
  echo $$ > "$PIDF"
  exec ros2 launch "$@"
}

parar() {
  # 1) ORB-SLAM3 primero: al recibir la señal guarda el mapa, y eso puede tardar
  if pkill -INT -f '[o]rbslam3_ros2/rgbd_node'; then
    echo -n "Guardando el mapa de ORB-SLAM3"
    for _ in $(seq 1 120); do pgrep -f '[o]rbslam3_ros2/rgbd_node' >/dev/null || break; echo -n .; sleep 1; done; echo
  fi
  # 2) el resto
  [ -f "$PIDF" ] && kill -INT "$(cat "$PIDF")" 2>/dev/null && sleep 3
  for s in TERM KILL; do pgrep -f "$PROCESOS" >/dev/null || break; pkill -$s -f "$PROCESOS"; sleep 3; done
  [ -f "$PIDF" ] && kill -TERM "$(cat "$PIDF")" 2>/dev/null
  rm -f "$PIDF"
  if pgrep -f "$PROCESOS" >/dev/null; then echo "!! Siguen abiertos:"; pgrep -fa "$PROCESOS" | cut -c1-100; exit 1; fi
  echo "Simulación cerrada"
}

case "$1" in
abrir)   lanzar carrito_gazebo gazebo.launch.py gui:="$GUI" ;;
mapear)  lanzar carrito_gazebo simulacion.launch.py modo:=mapear mapa:="$MAPA" ruta:="${RUTA:-true}" gui:="$GUI" rviz:="$RVIZ" \
           resultados:="${RES:-$HOME/carrito_nav/resultados/sim_mapear}" ;;
navegar) lanzar carrito_gazebo simulacion.launch.py modo:=navegar mapa:="$MAPA" gui:="$GUI" rviz:="$RVIZ" \
           resultados:="${RES:-$HOME/carrito_nav/resultados/sim_navegar}" ;;
probar)  exec ros2 run carrito_gazebo probar_metas --ros-args -p use_sim_time:=true \
           -p carpeta:="${RES:-$HOME/carrito_nav/resultados/sim_navegar}" ${METAS:+-p "metas:='$METAS'"} ;;
obstaculo) gz service -s /world/hall/create --reqtype gz.msgs.EntityFactory --reptype gz.msgs.Boolean --timeout 3000 --req \
  "name: 'sorpresa', pose: {position: {x: $2, y: $3, z: 0.25}}, sdf: '<sdf version=\"1.9\"><model name=\"sorpresa\"><static>true</static><link name=\"l\"><collision name=\"c\"><geometry><box><size>0.45 0.45 0.5</size></box></geometry></collision><visual name=\"v\"><geometry><box><size>0.45 0.45 0.5</size></box></geometry><material><ambient>0.8 0.1 0.1 1</ambient><diffuse>0.8 0.1 0.1 1</diffuse></material></visual></link></model></sdf>'" ;;
quitar)  gz service -s /world/hall/remove --reqtype gz.msgs.Entity --reptype gz.msgs.Boolean --timeout 3000 --req "name: 'sorpresa', type: MODEL" ;;
parar)   parar ;;
*) sed -n '2,10p' "$0" ;;
esac
