# Entorno para conectarse al carrito (AutoMiny) — ROS 2 + CycloneDDS.
# Funciona en Ubuntu 22.04 (ROS 2 Humble) y 24.04 (ROS 2 Jazzy), en bash y zsh. Uso: source carrito_env.sh
if [ -n "$ZSH_VERSION" ]; then _sh=zsh; eval '_src=${(%):-%x}'; else _sh=bash; _src="${BASH_SOURCE[0]}"; fi
CARRITO_DIR="$(cd "$(dirname "$_src")" && pwd)"
for _d in jazzy humble; do [ -f "/opt/ros/$_d/setup.$_sh" ] && { CARRITO_ROS=$_d; break; }; done
source "/opt/ros/$CARRITO_ROS/setup.$_sh"
[ -f "$HOME/ros2_ws/install/setup.$_sh" ] && source "$HOME/ros2_ws/install/setup.$_sh"
# Interfaz WiFi para CycloneDDS: CARRITO_IFACE si se define; si no, la primera interfaz wifi
IFACE="${CARRITO_IFACE:-$(nmcli -t -f DEVICE,TYPE device 2>/dev/null | awk -F: '$2=="wifi"{print $1; exit}')}"
IFACE="${IFACE:-wlp1s0f0}"
export ROS_DOMAIN_ID=88
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI="<CycloneDDS><Domain><General><Interfaces><NetworkInterface name=\"$IFACE\"/></Interfaces></General></Domain></CycloneDDS>"
case "$PS1" in *"(carrito"*) ;; *)
  if [ "$_sh" = zsh ]; then PS1="%F{yellow}%B(carrito D$ROS_DOMAIN_ID)%b%f $PS1"
  else PS1="\[\e[1;33m\](carrito D$ROS_DOMAIN_ID)\[\e[0m\] $PS1"; fi;; esac

alias vel0="ros2 topic pub --once /actuators/speed_normalized autominy_msgs/msg/NormalizedSpeedCommand '{value: 0.0}'"
alias camara="ros2 run rqt_image_view rqt_image_view"
alias carro_ssh="ssh karr@10.10.10.2"
alias mando="ros2 launch carrito_ps5 ps5.launch.py"   # mando max_speed:=0.5

# Navegación por odometría (navegacion_autonoma/): pure pursuit + métricas
alias nav="ros2 launch autominy_pure_pursuit pure_pursuit.launch.py"
alias metricas="ros2 launch autominy_metrics metrics.launch.py"
alias origen0="ros2 service call /practica5/reset_origin std_srvs/srv/Trigger '{}'"
meta() { ros2 topic pub --once /practica5/goal_pose geometry_msgs/msg/Pose2D "{x: ${1:-1.0}, y: ${2:-0.0}, theta: ${3:-0.0}}"; }   # meta x y theta(rad)

echo "ROS 2 $CARRITO_ROS  ROS_DOMAIN_ID=$ROS_DOMAIN_ID  RMW=$RMW_IMPLEMENTATION  iface=$IFACE"
echo "WiFi: $(nmcli -t -f ACTIVE,SSID dev wifi 2>/dev/null | grep '^sí\|^yes' | cut -d: -f2)  IP: $(ip -4 -br addr show "$IFACE" 2>/dev/null | awk '{print $3}')"
echo "Atajos: ros2 topic list | camara | vel0 | carro_ssh | mando | nav | metricas | origen0 | meta x y th"
