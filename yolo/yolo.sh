#!/usr/bin/env bash
# Lanza YOLO con el entorno del carrito (ROS 2 Jazzy, dominio 88) y el venv ~/venvs/yolo_ros.
# Ejemplos:  ./yolo.sh   |   ./yolo.sh --webcam   |   ./yolo.sh --topic /x/compressed
DIR="$(cd "$(dirname "$0")" && pwd)"
source "$DIR/../carrito_env.sh" >/dev/null
export YOLO_OFFLINE=1
exec "$HOME/venvs/yolo_ros/bin/python" "$DIR/yolo_camara.py" "$@"
