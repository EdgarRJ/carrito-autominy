#!/usr/bin/env bash
# El proyecto final en el carro real. Se usa desde la laptop, conectada al WiFi 'carrito'. Ver CARRO_REAL.md
#
#   ./carro.sh subir             copia el código al carro, lo compila y corre las pruebas sin ROS
#   ./carro.sh probar            prueba la navegación completa DENTRO del carro con un simulador (no se mueve)
#   ./carro.sh calibrar          ruedas en el aire: signos y fuerza de la reversa
#   ./carro.sh mapear NOMBRE     empieza un mapa nuevo (pide nombre: no se pisa lab3); se maneja con 'mando' desde otra terminal
#   ./carro.sh explorar NOMBRE   mapa nuevo SIN mando: el carro va solo a las fronteras de lo conocido y al acabar
#                                regresa y guarda el mapa 2D (ver | pausar | continuar | terminar). Alternativa a 'mapear'
#   ./carro.sh navegar [mapa]    carga el mapa y espera metas (cerrar antes 'mando')
#   ./carro.sh rviz              ver el mapa y mandar metas con "2D Goal Pose"
#   ./carro.sh rviz3d            lo mismo en 3D, con la nube de puntos, keyframes y grafo de ORB-SLAM3 (para el video)
#   ./carro.sh camara            ventana con la cámara del carro en vivo (q = cerrar, f = pantalla completa)
#   ./carro.sh slam              ventana con lo que ve ORB-SLAM3: puntos que sigue (color = distancia) y su estado
#   ./carro.sh yolo              YOLO en la laptop sobre la cámara del carro (frena si hay una persona cerca)
#   ./carro.sh tablero           tablero en vivo en la terminal: cuaterniones, filtro de Kalman, LiDAR, YOLO y métricas
#   ./carro.sh monitor           al mapear: avisa en ROJO si ORB-SLAM3 se pierde, si vas rápido, y qué muebles vio YOLO
#   ./carro.sh automatico        prueba sola: el carro elige 10 puntos, los recorre 2 veces y mide con el LiDAR (ver | parar)
#   ./carro.sh marcas            vuelta al lab: 20 paradas de 5 s para marcar el piso; guarda m1..m20 (ver | parar)
#   ./carro.sh medir --desde 7   va solo a m7, m8, ... y se detiene 10 s en cada una para medir con cinta (ver | parar)
#   ./carro.sh metas ...         guardar NOMBRE | lista | ir NOMBRE | ir X Y [GRADOS] | probar A B C  (--mapa lab8)
#   ./carro.sh freno             botón de alto: se deja abierto y con ENTER detiene el carro
#   ./carro.sh PARAR             lo mismo, una vez (tarda más; puede pedir contraseña)
#   ./carro.sh estado            qué está corriendo, estado de ORB-SLAM3, filtro y batería
#   ./carro.sh terminar          guarda (si estaba mapeando) y cierra todo
#   ./carro.sh traer             copia mapas y resultados a datos_carro/
#   ./carro.sh restaurar         regresa la cámara de fábrica del carro
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CARRO=karr@10.10.10.2
SSH=(ssh -o ControlMaster=auto -o ControlPath="/tmp/ssh-carro-$USER" -o ControlPersist=300 -o ConnectTimeout=10)
ORB="$DIR/orbslam3/carro_orbslam.sh"
MAPA="${2:-lab3}"   # lab3: el mapa bueno del 4-dic (lab quedó partido)
[[ "$MAPA" =~ ^[A-Za-z0-9_]+$ ]] || [ "$1" = metas ] || [ "$1" = camara ] || [ "$1" = slam ] || [ "$1" = yolo ] || [ "$1" = automatico ] || [ "$1" = marcas ] || [ "$1" = medir ] || { echo "El nombre del mapa solo puede llevar letras, números y _"; exit 1; }

BASE='source /opt/ros/humble/setup.bash; source ~/autominy_ws/install/setup.bash; [ -f ~/orb_ws/install/setup.bash ] && source ~/orb_ws/install/setup.bash
export ROS_DOMAIN_ID=88 ROS_LOCALHOST_ONLY=0 RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI="<CycloneDDS><Domain><General><Interfaces><NetworkInterface name=\"wlp0s20f3\"/></Interfaces></General></Domain></CycloneDDS>"
mkdir -p ~/carrito_nav/mapas ~/carrito_nav/resultados'
remoto() { { echo "$BASE"; cat; } | "${SSH[@]}" "$CARRO" 'bash -s'; }
interactivo() { printf '%s\n' "$BASE" | "${SSH[@]}" "$CARRO" 'cat > ~/carrito_nav_env.sh'; "${SSH[@]}" -t "$CARRO" "source ~/carrito_nav_env.sh; $1"; }

CERRAR_NAV='if pgrep -f "[n]av.launch.py" >/dev/null; then pkill -INT -f "[n]av.launch.py"; sleep 1; pkill -INT -f "lib/[c]arrito_nav/"
  for i in $(seq 1 15); do pgrep -f "lib/[c]arrito_nav/" >/dev/null || break; sleep 1; done
  pkill -KILL -f "lib/[c]arrito_nav/" && echo "(hubo que forzar el cierre)"; echo "navegación cerrada"; fi'
# velocidad 0 pase lo que pase
CERO='timeout 4 ros2 topic pub -t 5 -r 10 /actuators/speed_normalized autominy_msgs/msg/NormalizedSpeedCommand "{value: 0.0}" >/dev/null 2>&1'

lanzar_nav() {   # modo
  remoto <<FIN
$CERRAR_NAV
if [ $1 = navegar ] && [ ! -f ~/carrito_nav/mapas/$MAPA.npz ]; then echo "No existe el mapa $MAPA:"; ls ~/carrito_nav/mapas; exit 1; fi
[ -f ~/carrito_nav/calibracion.yaml ] || echo "!! AVISO: falta calibrar (./carro.sh calibrar). La reversa puede no moverse."
setsid nohup env --default-signal=INT ros2 launch carrito_nav nav.launch.py modo:=$1 mapa:=$MAPA > ~/carrito_nav/nav.log 2>&1 < /dev/null &
sleep 4; pgrep -f "lib/[c]arrito_nav/" >/dev/null && echo "navegación lanzada: modo $1, mapa $MAPA" || { echo "!! no arrancó:"; tail -20 ~/carrito_nav/nav.log; }
FIN
}

case "$1" in
subir)
  F=$(date +%Y%m%d_%H%M%S)
  tar -C "$DIR/orbslam3/ros2" --exclude=__pycache__ -cf - orbslam3_ros2 -C "$DIR/navegacion_slam" carrito_nav | "${SSH[@]}" "$CARRO" \
    "set -e; mkdir -p ~/orb_ws/src ~/orb_ws/respaldos/$F; cd ~/orb_ws/src; for p in orbslam3_ros2 carrito_nav; do [ -e \$p ] && mv \$p ~/orb_ws/respaldos/$F/ || true; done
     touch ~/orb_ws/respaldos/COLCON_IGNORE; tar -xmf - ; ls" || exit 1
  remoto <<'FIN'
cd ~/orb_ws && rm -rf build/orbslam3_ros2 build/carrito_nav respaldos/install_previo && mkdir -p respaldos/install_previo
for p in orbslam3_ros2 carrito_nav; do [ -d install/$p ] && mv install/$p respaldos/install_previo/; done
colcon build --packages-select orbslam3_ros2 carrito_nav --cmake-args -DCMAKE_BUILD_TYPE=Release 2>&1 | tail -15
# Si algo no compiló, regresa lo que ya funcionaba: el carro nunca se queda sin ORB-SLAM3 ni navegación
for f in orbslam3_ros2/lib/orbslam3_ros2/rgbd_node carrito_nav/share/carrito_nav/package.xml; do
  p=${f%%/*}; [ -f install/$f ] && continue
  rm -rf install/$p; mv respaldos/install_previo/$p install/ 2>/dev/null
  echo "!!!! $p NO COMPILÓ: se dejó la versión anterior (sí funciona). Copia el error de arriba."
done
echo "== pruebas sin ROS"; python3 ~/orb_ws/src/carrito_nav/test/test_nucleo.py 2>&1 | grep -E "^OK|Error|assert" ; ls ~/orb_ws/install
FIN
  ;;
probar)
  remoto <<'FIN'
cd ~/orb_ws/src/carrito_nav && timeout 560 python3 test/prueba_ros.py --offset 0.11
FIN
  ;;
calibrar)  interactivo 'ros2 run carrito_nav calibrar' ;;
mapear)    [ -n "$2" ] || { echo "Ponle nombre al mapa nuevo, p. ej.: ./carro.sh mapear lab4  (lab3 es el bueno)"; exit 1; }
           "$ORB" mapear "$MAPA" && lanzar_nav mapear && echo "Ahora maneja con 'mando'. Al acabar: ./carro.sh terminar" ;;
explorar)  case "$2" in
             pausar|continuar|terminar) remoto <<FIN
timeout 10 ros2 service call /nav/explorar/$2 std_srvs/srv/Trigger 2>/dev/null | grep -o "message='[^']*'" || echo "!! el explorador no contestó (¿corre ./carro.sh explorar NOMBRE?)"
FIN
             ;;
             ver) remoto <<'FIN'
grep -a "explorador_nav" ~/carrito_nav/nav.log | tail -15 | sed -E 's/^.*\[explorador_nav\]: //'
echo "== ahora: $(timeout 6 ros2 topic echo --once /nav/explorador/estado 2>/dev/null | sed -n 's/^data: //p')"
FIN
             ;;
             "") echo "Ponle nombre al mapa nuevo, p. ej.: ./carro.sh explorar lab9"; exit 1 ;;
             *) "$ORB" mapear "$MAPA" && lanzar_nav explorar && echo "Explorando SOLO: mapa '$MAPA'. Ten abierto ./carro.sh freno (pausa la exploración). Avance: ./carro.sh explorar ver. Al acabar: ./carro.sh terminar" ;;
           esac ;;
navegar)   "$ORB" localizar "$MAPA" && lanzar_nav navegar && echo "Cierra 'mando'. Mueve un poco el carro a mano si no se ubica (./carro.sh estado)" ;;
rviz|rviz3d) [ "$1" = rviz3d ] && cfg=nav_slam3d || cfg=nav_carro
           source "$DIR/carrito_env.sh" >/dev/null; ros2 daemon stop >/dev/null 2>&1; exec ros2 run rviz2 rviz2 -d "$DIR/navegacion_slam/carrito_nav/config/$cfg.rviz" ;;
freno)     source "$DIR/carrito_env.sh" >/dev/null; exec ros2 run carrito_nav freno ;;
camara)    shift; source "$DIR/carrito_env.sh" >/dev/null; exec python3 "$DIR/ver_camara.py" "$@" ;;
monitor)   source "$DIR/carrito_env.sh" >/dev/null; cd "$DIR/navegacion_slam/carrito_nav" && exec python3 -m carrito_nav.monitor_mapeo ;;
slam)      shift; source "$DIR/carrito_env.sh" >/dev/null
           exec python3 "$DIR/ver_camara.py" --topic /orbslam3/imagen/compressed --titulo "ORB-SLAM3" "$@" ;;
yolo)      shift; cd "$DIR/yolo" && exec ./yolo.sh --topic /sensors/camera/color/image_raw/compressed --imgsz 320 "$@" ;;
tablero)   interactivo "ros2 run carrito_nav tablero" ;;
marcas)
  shift
  [[ "$*" =~ ^[-A-Za-z0-9_.\ ]*$ ]] || { echo "Opciones no válidas: $*"; exit 1; }
  case "$1" in
  ver) remoto <<'FIN'
tail -n 30 ~/carrito_nav/marcas.log 2>/dev/null || echo "Todavía no se ha corrido"
pgrep -f "[m]etas_carro marcas" >/dev/null && echo "(sigue corriendo)" || echo "(ya terminó)"
FIN
  ;;
  parar) remoto <<FIN
pkill -INT -f "[m]etas_carro marcas" && echo "deteniendo la vuelta de marcas..."; sleep 3
$CERO
echo "velocidad 0 enviada"
FIN
  ;;
  *) remoto <<FIN
m=\$(pgrep -fa "[n]av.launch.py modo:=navegar" | grep -o "mapa:=[A-Za-z0-9_]*" | head -1 | cut -d= -f2)
[ -n "\$m" ] || { echo "!! No corre la navegación: primero ./carro.sh navegar lab8, con el carro en la marca de ese mapa"; exit 1; }
pkill -INT -f "[m]etas_carro (auto|marcas)"; sleep 1
PYTHONUNBUFFERED=1 setsid nohup env --default-signal=INT ros2 run carrito_nav metas_carro marcas --mapa \$m $* > ~/carrito_nav/marcas.log 2>&1 < /dev/null &
sleep 8; tail -n 26 ~/carrito_nav/marcas.log
echo "Vuelta de marcas corriendo EN EL CARRO con el mapa \$m. Avance: ./carro.sh marcas ver   Detener: ENTER en freno, o ./carro.sh marcas parar"
FIN
  ;;
  esac ;;
medir)
  shift
  [[ "$*" =~ ^[-A-Za-z0-9_.\ ]*$ ]] || { echo "Opciones no válidas: $*"; exit 1; }
  case "$1" in
  ver) remoto <<'FIN'
tail -n 30 ~/carrito_nav/medir.log 2>/dev/null || echo "Todavía no se ha corrido"
pgrep -f "[m]etas_carro medir" >/dev/null && echo "(sigue corriendo)" || echo "(ya terminó)"
FIN
  ;;
  parar) remoto <<FIN
pkill -INT -f "[m]etas_carro medir" && echo "deteniendo el recorrido de medición..."; sleep 3
$CERO
echo "velocidad 0 enviada"
FIN
  ;;
  *) remoto <<FIN
m=\$(pgrep -fa "[n]av.launch.py modo:=navegar" | grep -o "mapa:=[A-Za-z0-9_]*" | head -1 | cut -d= -f2)
[ -n "\$m" ] || { echo "!! No corre la navegación: primero ./carro.sh navegar lab8, con el carro en la marca de ese mapa"; exit 1; }
pkill -INT -f "[m]etas_carro (auto|marcas|medir)"; sleep 1
PYTHONUNBUFFERED=1 setsid nohup env --default-signal=INT ros2 run carrito_nav metas_carro medir --mapa \$m $* > ~/carrito_nav/medir.log 2>&1 < /dev/null &
sleep 8; tail -n 26 ~/carrito_nav/medir.log
echo "Recorrido de medición corriendo EN EL CARRO con el mapa \$m. Avance: ./carro.sh medir ver   Detener: ENTER en freno, o ./carro.sh medir parar"
FIN
  ;;
  esac ;;
automatico)
  shift
  [[ "$*" =~ ^[-A-Za-z0-9_.\ ]*$ ]] || { echo "Opciones no válidas: $*"; exit 1; }
  case "$1" in
  ver) remoto <<'FIN'
tail -n 30 ~/carrito_nav/auto.log 2>/dev/null || echo "Todavía no se ha corrido"
pgrep -f "[m]etas_carro auto" >/dev/null && echo "(sigue corriendo)" || echo "(ya terminó)"
FIN
  ;;
  parar) remoto <<FIN
pkill -INT -f "[m]etas_carro auto" && echo "deteniendo la prueba automática..."; sleep 3
$CERO
echo "velocidad 0 enviada"
FIN
  ;;
  *) remoto <<FIN
m=\$(pgrep -fa "[n]av.launch.py modo:=navegar" | grep -o "mapa:=[A-Za-z0-9_]*" | head -1 | cut -d= -f2)
[ -n "\$m" ] || { echo "!! No corre la navegación: primero ./carro.sh navegar lab4 (o lab3), con el carro en la marca de ese mapa"; exit 1; }
pkill -INT -f "[m]etas_carro auto"; sleep 1
PYTHONUNBUFFERED=1 setsid nohup env --default-signal=INT ros2 run carrito_nav metas_carro auto --mapa \$m $* > ~/carrito_nav/auto.log 2>&1 < /dev/null &
sleep 6; tail -n 4 ~/carrito_nav/auto.log
echo "Prueba automática corriendo EN EL CARRO con el mapa \$m. Sigue aunque cierres esto o cambies de WiFi."
echo "Avance: ./carro.sh automatico ver     Detener: ENTER en freno, o ./carro.sh automatico parar"
FIN
  ;;
  esac ;;
metas)     shift; interactivo "ros2 run carrito_nav metas_carro $*" ;;
PARAR|parar)
  remoto <<FIN
$CERO &
timeout 6 ros2 service call /nav/cancelar std_srvs/srv/Trigger 2>/dev/null | grep -o "message='[^']*'"
wait; echo "velocidad 0 enviada"
FIN
  ;;
estado)
  remoto <<'FIN'
echo "== procesos"; pgrep -fa "[r]gbd_node|[r]ealsense2_camera_node|lib/[c]arrito_nav/|[c]amera_comp" | sed 's/--ros-args.*//' | cut -c1-110
echo "== carga"; uptime | sed 's/.*load/load/'; free -h | sed -n 2p
echo "== ORB-SLAM3"; grep -E "Estado|TrackRGBD|Atlas|listo|ERROR|error" ~/orbslam3/datos/orbslam3.log 2>/dev/null | tail -3 | cut -c1-150
n=$(grep -c "Creation of new map with id" ~/orbslam3/datos/orbslam3.log 2>/dev/null)
pgrep -f "[n]av.launch.py modo:=(mapear|explorar)" >/dev/null && [ "${n:-0}" -gt 1 ] && echo "!!!! ORB-SLAM3 SE PERDIÓ Y EMPEZÓ OTRO MAPA ($n mapas). Este mapa NO sirve para navegar: ./carro.sh terminar y mapea de nuevo con otro nombre"
echo "== navegación"; grep -vE "^\s*$" ~/carrito_nav/nav.log 2>/dev/null | tail -5 | cut -c1-200
echo "== batería"; timeout 5 ros2 topic echo --once /sensors/arduino/voltage 2>/dev/null | grep value
FIN
  ;;
terminar)
  remoto <<FIN
if pgrep -f "[n]av.launch.py modo:=(mapear|explorar)" >/dev/null; then timeout 20 ros2 service call /nav/guardar_mapa std_srvs/srv/Trigger 2>/dev/null | grep -o "message='[^']*'"
  n=\$(grep -c "Creation of new map with id" ~/orbslam3/datos/orbslam3.log 2>/dev/null)
  [ "\${n:-0}" -gt 1 ] && echo "!!!! ORB-SLAM3 SE PERDIÓ AL MAPEAR (\$n mapas). Este mapa NO sirve para navegar: repítelo con otro nombre" || echo "ORB-SLAM3: un solo mapa, bien"
fi
$CERO
$CERRAR_NAV
FIN
  "$ORB" detener
  ;;
traer)
  mkdir -p "$DIR/datos_carro"
  "${SSH[@]}" "$CARRO" 'tar -C ~ -cf - carrito_nav orbslam3/datos' | tar -xmf - -C "$DIR/datos_carro" && find "$DIR/datos_carro" -maxdepth 3 | head -40
  ;;
restaurar) "$DIR/mapa3d/carro_camara3d.sh" restaurar ;;
*) sed -n 2,27p "$0"; exit 1 ;;
esac
