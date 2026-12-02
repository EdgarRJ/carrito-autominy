# Entorno para conectarse al carrito (AutoMiny) — ROS 2 Jazzy + CycloneDDS
CARRITO_DIR="/home/ubuntu/Documentos/proyectos/Robótica/carrito"
if [ -n "$ZSH_VERSION" ]; then _sh=zsh; else _sh=bash; fi
source /opt/ros/jazzy/setup.$_sh
[ -f "$HOME/ros2_ws/install/setup.$_sh" ] && source "$HOME/ros2_ws/install/setup.$_sh"
export ROS_DOMAIN_ID=88
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
export CYCLONEDDS_URI='<CycloneDDS><Domain><General><Interfaces><NetworkInterface name="wlp1s0f0"/></Interfaces></General></Domain></CycloneDDS>'
case "$PS1" in *"(carrito"*) ;; *)
  if [ "$_sh" = zsh ]; then PS1="%F{yellow}%B(carrito D$ROS_DOMAIN_ID)%b%f $PS1"
  else PS1="\[\e[1;33m\](carrito D$ROS_DOMAIN_ID)\[\e[0m\] $PS1"; fi;; esac

alias vel0="ros2 topic pub --once /actuators/speed_normalized autominy_msgs/msg/NormalizedSpeedCommand '{value: 0.0}'"
alias camara="ros2 run rqt_image_view rqt_image_view"
alias carro_ssh="ssh karr@10.10.10.1"

echo "ROS_DOMAIN_ID=$ROS_DOMAIN_ID  RMW=$RMW_IMPLEMENTATION  iface=wlp1s0f0"
echo "WiFi: $(nmcli -t -f ACTIVE,SSID dev wifi | grep '^sí\|^yes' | cut -d: -f2)  IP: $(ip -4 -br addr show wlp1s0f0 | awk '{print $3}')"
echo "Atajos: ros2 topic list | camara | vel0 | carro_ssh | mando"
alias mando="ros2 launch carrito_ps5 ps5.launch.py"   # mando max_speed:=0.5
