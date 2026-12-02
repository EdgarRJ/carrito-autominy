#!/usr/bin/env bash
# Instalación única: ROS 2 Jazzy + CycloneDDS + plugins de cámara, compila autominy_msgs y conecta al WiFi 'carrito'.
set -e
CARRITO_DIR="/home/ubuntu/Documentos/proyectos/Robótica/carrito"

if [ ! -f /opt/ros/jazzy/setup.bash ] || ! dpkg -s ros-jazzy-rmw-cyclonedds-cpp ros-jazzy-joy >/dev/null 2>&1; then
  echo "== Instalando ROS 2 Jazzy (pedirá tu contraseña de sudo) =="
  sudo apt update
  sudo apt install -y curl software-properties-common
  sudo add-apt-repository -y universe
  VER=$(curl -s https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest | grep -F tag_name | awk -F'"' '{print $4}')
  curl -L -o /tmp/ros2-apt-source.deb \
    "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${VER}/ros2-apt-source_${VER}.$(. /etc/os-release && echo $VERSION_CODENAME)_all.deb"
  sudo dpkg -i /tmp/ros2-apt-source.deb
  sudo apt update
  sudo apt install -y ros-jazzy-ros-base ros-dev-tools \
    ros-jazzy-rmw-cyclonedds-cpp \
    ros-jazzy-rqt-image-view ros-jazzy-compressed-image-transport ros-jazzy-image-transport-plugins \
    ros-jazzy-joy
fi

# .bashrc: el source de humble ya no existe tras pasar a 24.04 -> usar el entorno del carrito
if grep -q '^source /opt/ros/humble/setup.bash' ~/.bashrc; then
  sed -i "s|^source /opt/ros/humble/setup.bash|source \"$CARRITO_DIR/carrito_env.sh\"|" ~/.bashrc
fi

echo "== Compilando workspace =="
source /opt/ros/jazzy/setup.bash
cd ~/ros2_ws  # sin acentos en la ruta: rosidl falla con "Robótica"
colcon build

echo "== Conectando al WiFi 'carrito' (IP 10.10.10.215) =="
nmcli con up carrito || echo "!! No se pudo conectar a 'carrito'; revisa que el carro esté encendido."
echo "== Listo =="
