# Entorno de la SIMULACIÓN (no del carro). Uso: source simulacion/sim_env.sh
# Quita conda/pyenv del PATH (traen otro Python), y usa el dominio 42 solo dentro de esta PC:
# así la simulación nunca le manda comandos al carro real (dominio 88).
export PATH="$(echo "$PATH" | tr ':' '\n' | grep -v -E 'miniconda3|anaconda|\.pyenv' | paste -sd:)"
unset CONDA_PREFIX PYTHONHOME
source /opt/ros/jazzy/setup.bash
[ -f "$HOME/ros2_ws/install/setup.bash" ] && source "$HOME/ros2_ws/install/setup.bash"
export ROS_DOMAIN_ID=42 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
unset RMW_IMPLEMENTATION CYCLONEDDS_URI
# Que Gazebo dibuje con la tarjeta NVIDIA si hay (la laptop tiene dos)
command -v nvidia-smi >/dev/null && export __NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia
