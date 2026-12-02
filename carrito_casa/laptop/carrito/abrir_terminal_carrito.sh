#!/usr/bin/env bash
# Abre una terminal lista para el carrito (corre la instalación si aún falta algo).
DIR="/home/ubuntu/Documentos/proyectos/Robótica/carrito"
gnome-terminal --title="Carrito" -- bash -c "
  if [ ! -f /opt/ros/jazzy/setup.bash ] || [ ! -f ~/ros2_ws/install/setup.bash ]; then '$DIR/setup_carrito.sh' || read -p 'Falló la instalación. Enter para continuar...'; fi
  exec bash --rcfile <(cat ~/.bashrc; echo 'cd ~/ros2_ws')
"
