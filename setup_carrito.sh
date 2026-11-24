#!/usr/bin/env bash
# Instalación única en una laptop/PC: ROS 2 (Humble en Ubuntu 22.04, Jazzy en 24.04) + CycloneDDS +
# paquetes que usa el proyecto, y arma ~/ros2_ws con los paquetes de este repositorio.
#   ./setup_carrito.sh            (pide la contraseña de sudo)
set -e
CARRITO_DIR="$(cd "$(dirname "$0")" && pwd)"
CODENAME=$(. /etc/os-release && echo "$VERSION_CODENAME")
case "$CODENAME" in
  jammy) DISTRO=humble ;;
  noble) DISTRO=jazzy ;;
  *) echo "Ubuntu $CODENAME no soportado (usar 22.04 o 24.04)"; exit 1 ;;
esac
echo "== Ubuntu $CODENAME -> ROS 2 $DISTRO"

PKGS="ros-$DISTRO-desktop ros-dev-tools ros-$DISTRO-rmw-cyclonedds-cpp ros-$DISTRO-joy
  ros-$DISTRO-rqt-image-view ros-$DISTRO-compressed-image-transport ros-$DISTRO-image-transport-plugins
  ros-$DISTRO-rtabmap-ros ros-$DISTRO-robot-localization ros-$DISTRO-nav2-map-server
  ros-$DISTRO-tf-transformations ros-$DISTRO-cv-bridge ros-$DISTRO-message-filters
  python3-numpy python3-venv"
if [ ! -f /opt/ros/$DISTRO/setup.bash ] || ! dpkg -s ros-$DISTRO-rmw-cyclonedds-cpp ros-$DISTRO-rtabmap-ros >/dev/null 2>&1; then
  echo "== Instalando ROS 2 $DISTRO y dependencias (pedirá tu contraseña de sudo) =="
  sudo apt update
  sudo apt install -y curl software-properties-common
  sudo add-apt-repository -y universe
  if [ ! -f /etc/apt/sources.list.d/ros2.sources ] && [ ! -f /etc/apt/sources.list.d/ros2.list ]; then
    VER=$(curl -s https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest | grep -F tag_name | awk -F'"' '{print $4}')
    curl -L -o /tmp/ros2-apt-source.deb \
      "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${VER}/ros2-apt-source_${VER}.${CODENAME}_all.deb"
    sudo dpkg -i /tmp/ros2-apt-source.deb
    sudo apt update
  fi
  # shellcheck disable=SC2086
  sudo apt install -y $PKGS
fi

# .bashrc: cargar el entorno del carrito en cada terminal
if ! grep -q "carrito_env.sh" ~/.bashrc; then
  sed -i "s|^source /opt/ros/$DISTRO/setup.bash|# &  (lo hace carrito_env.sh)|" ~/.bashrc
  echo "source \"$CARRITO_DIR/carrito_env.sh\"" >> ~/.bashrc
fi

echo "== Armando ~/ros2_ws =="
# Sin acentos en la ruta del workspace: rosidl falla con "Robótica". autominy_msgs se COPIA (tiene .msg);
# los paquetes Python se enlazan para editar en el repo.
mkdir -p ~/ros2_ws/src
[ -e ~/ros2_ws/src/autominy_msgs ] || cp -r "$CARRITO_DIR/ros2_ws_src/autominy_msgs" ~/ros2_ws/src/
ln -sfn "$CARRITO_DIR/ros2_ws_src/carrito_ps5" ~/ros2_ws/src/carrito_ps5
for p in autominy_pure_pursuit autominy_metrics autominy_teleop; do
  ln -sfn "$CARRITO_DIR/navegacion_autonoma/src/$p" ~/ros2_ws/src/$p
done
ln -sfn "$CARRITO_DIR/navegacion_slam/carrito_nav" ~/ros2_ws/src/carrito_nav
source /opt/ros/$DISTRO/setup.bash
cd ~/ros2_ws
if [ -d build/autominy_msgs ] && [ ! -L build/autominy_msgs/ament_cmake_python/autominy_msgs/autominy_msgs ]; then
  # workspace viejo compilado sin --symlink-install: solo los paquetes Python con symlink
  colcon build --packages-select autominy_msgs
  colcon build --symlink-install --packages-skip autominy_msgs
else
  colcon build --symlink-install
fi

echo "== Conectando al WiFi 'carrito' =="
nmcli con up carrito 2>/dev/null || echo "!! Conéctate una vez a la red 'carrito' desde el menú de WiFi (sin internet)."
echo "== Listo. Abre una terminal nueva (o: source $CARRITO_DIR/carrito_env.sh) =="
