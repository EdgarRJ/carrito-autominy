# Navegación autónoma (Pure Pursuit + métricas)

Corre en la laptop (ROS 2 Jazzy). No hay que instalar nada en el carro.

Los paquetes de `src/` están enlazados (symlink) en `~/ros2_ws/src/` y ya compilados.
Si cambias un `.py` o un `.yaml` no hace falta recompilar (`--symlink-install`).
Si agregas archivos nuevos:

    cd ~/ros2_ws && colcon build --symlink-install \
      --packages-select autominy_pure_pursuit autominy_metrics autominy_teleop

(No compiles todo el workspace con `--symlink-install`: `autominy_msgs` se
compiló sin él y falla.)

## Uso (WiFi `carrito`, cada terminal con `source ../carrito_env.sh`)

Los README de cada paquete dicen Humble y `ROS_DOMAIN_ID=61`; **ignóralos**:
aquí es Jazzy y dominio 88, que ya pone `carrito_env.sh`.

    nav            # terminal 1: controlador pure pursuit (mueve el carro)
    metricas       # terminal 2: registra métricas en ./resultados/
    origen0        # pone el origen en la posición actual del carro
    meta 1.0 0.5 0 # ir a x=1.0 m, y=0.5 m, theta=0 rad (marco local)
    vel0           # parar

- No corras `nav` junto con `mando` (PS5) ni con el teleop Xbox: todos publican en `/actuators/*`.
- Usa `origen0` antes de cada prueba independiente.
- Usa la odometría de ruedas `/sensors/odom`; el error se acumula en recorridos largos.

## Teleop Xbox (`autominy_teleop`)

Es la alternativa al mando PS5 (`mando`): `ros2 launch autominy_teleop xbox_teleop.launch.py`.
Para moverse hay que mantener apretado el botón 0.
