# Simulación en Gazebo y cómo pasarla al carro real

La práctica completa funciona en Gazebo (2 de diciembre de 2026). El carro mapea un hall, se ubica en él
y va solo a los puntos que se le piden. Usa los mismos nodos, tópicos y marcos que el carro real.

- **Para usar la simulación:** sección 1.
- **Para la sesión del laboratorio:** secciones 3 a 6.

---

## 1. Cómo se usa

```bash
cd simulacion
./sim.sh mapear          # el carro recorre el hall solo y hace el mapa (unos 10 min)
./sim.sh parar           # SIEMPRE cerrar así: es cuando ORB-SLAM3 guarda su mapa
./sim.sh navegar         # carga el mapa. En RViz: botón "2D Goal Pose", clic y arrastrar
./sim.sh probar          # en otra terminal: manda 20 metas y mide el error
./sim.sh obstaculo 4 2   # pone una caja sorpresa; "./sim.sh quitar" la quita
./prueba_completa.sh     # todo lo anterior sin ventanas, con resultados (unos 25 min)
./probar_obstaculo.sh    # prueba del obstáculo sorpresa
```

Para no abrir ventanas: `GUI=false RVIZ=false ./sim.sh navegar`.

La simulación usa `ROS_DOMAIN_ID=42`, solo dentro de la PC. El carro usa el 88, así que la simulación
nunca le manda comandos.

**Requisitos:** Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic y ORB-SLAM3 compilado en `~/orbslam3`
(`orbslam3/compilar_pc.sh`). En la HP con Ubuntu 22.04 (Humble) no corre este Gazebo, pero sí todo lo que va al carro.

---

## 2. Resultados (en `resultados/`)

| Prueba | Resultado |
|---|---|
| Mapeo, 107 m | El filtro se equivocó **2.6 cm** en promedio (máximo 6 cm). Las ruedas solas: 2.3 m |
| 20 metas, 145 m | **Llegó a 20 de 20**, a **3.4 cm** de la meta en promedio (la peor, 6.7 cm) |
| Tiempo por meta | 37 s en promedio, 7.2 m recorridos |
| Planear una ruta | 0.87 s en promedio, 1.5 s máximo |
| Obstáculo sorpresa | 2 de 2 metas: se detuvo, retrocedió, rodeó la caja y llegó a 3 cm |
| Freno de emergencia | Nunca se activó |
| ORB-SLAM3 solo, navegando | 26 cm en promedio, con errores momentáneos de hasta **4.7 m** |
| Ubicarse al arrancar | Menos de 1 s |

"Error real" quiere decir contra la posición verdadera que da Gazebo, no contra lo que cree el carro.

**Lo que estos números no prueban:**
- Es una sola corrida de 20 metas, en un hall inventado y con buena textura. **No es el plano del INAOE.**
- En el carro real hay que esperar errores mayores: luz, vibración, derrape y personas.
- La orientación final no se controla bien (28° de error en promedio, hasta 165°). La práctica solo pide el punto.
- Siempre arrancó desde el mismo lugar donde empezó el mapa.

---

## 3. Qué se lleva al carro y qué no

| Se lleva igual | Solo es de simulación |
|---|---|
| `navegacion_slam/carrito_nav/` (filtro, mapa, planificador, seguidor) | `simulacion/` completa |
| `orbslam3/ros2/orbslam3_ros2/` (nodo de ORB-SLAM3) | `adaptador.py` imita los nodos del NUC; **no correrlo con el carro** |
| `carrito_nav/config/nav.yaml` y `launch/nav.launch.py` | `/sim/ground_truth` (posición verdadera) no existe en el carro |

Con el carro **no** se pone `use_sim_time`.

---

## 4. Pasos en el laboratorio

**Carro con las ruedas en el aire la primera vez.** Tener a la mano cómo detenerlo:
`ros2 service call /nav/cancelar std_srvs/srv/Trigger`.

1. **Copiar el código** (desde la raíz del repo, en la WiFi `carrito`; la contraseña está donde dice `CONTINUAR.md` §7):
   ```bash
   tar -cf - -C orbslam3/ros2 orbslam3_ros2 | ssh karr@10.10.10.2 'rm -rf ~/orb_ws/src/orbslam3_ros2 && tar -xf - -C ~/orb_ws/src'
   tar -cf - -C navegacion_slam carrito_nav | ssh karr@10.10.10.2 'rm -rf ~/orb_ws/src/carrito_nav && tar -xf - -C ~/orb_ws/src'
   ssh karr@10.10.10.2 'source /opt/ros/humble/setup.bash && source ~/autominy_ws/install/setup.bash && cd ~/orb_ws && rm -rf build/orbslam3_ros2 && colcon build --cmake-args -DCMAKE_BUILD_TYPE=Release'
   ```
   Esto se compiló y probó en Jazzy. **En Humble falta probarlo.** Verificar la ruta del workspace de
   `autominy_msgs` en el NUC.
2. **Prueba sin ROS en el carro:** `python3 ~/orb_ws/src/carrito_nav/test/test_nucleo.py` (deben salir 5 OK).
3. **Revisar signos, ruedas en el aire:**
   - velocidad +0.1 debe ir hacia adelante (`speed_sign`);
   - dirección +0.5 debe girar a la izquierda (`steering_sign`);
   - al girar el carro a mano a la izquierda, `/sensors/imu` debe dar z positiva (`imu_yaw_sign`).
   - Se cambian en `nav.yaml`. Con un signo mal, el carro se va al lado contrario.
4. **Mapear.** Una terminal por línea:
   ```bash
   ./orbslam3/carro_orbslam.sh mapear lab                        # desde la laptop
   ros2 launch carrito_nav nav.launch.py modo:=mapear mapa:=lab  # en el carro
   mando                                                         # manejar con el PS5
   ros2 service call /nav/guardar_mapa std_srvs/srv/Trigger      # al terminar
   ./orbslam3/carro_orbslam.sh detener                           # guarda el mapa de ORB-SLAM3
   ```
   - **Recorrer cada zona en los dos sentidos.** La cámara ve solo 55° al frente: si un pasillo se mapeó
     de ida, de regreso ORB-SLAM3 no lo reconoce.
   - Despacio (0.25 m/s), curvas amplias y cerrar vueltas por donde ya se pasó.
   - Marcar con cinta dónde empieza el carro: ahí es el origen del mapa.
5. **Navegar:**
   ```bash
   ./orbslam3/carro_orbslam.sh localizar lab
   ros2 launch carrito_nav nav.launch.py modo:=navegar mapa:=lab
   ```
   Esperar en el log de `ekf_nav` un "LiDAR" de 0.7 o más. Luego mandar metas cercanas con RViz.
6. **Medir** 20 metas con cinta métrica: en el carro no hay posición verdadera. `metas.csv` guarda lo que el carro cree.

---

## 5. Datos del carro que la simulación ya respeta

Leídos del código del NUC (`carrito_casa/carro_NUC/autominy_ws_src`):

- **Velocidad:** el valor normalizado × 2.0 = m/s. El crucero de 0.12 son 0.24 m/s. Menos de 0.025 no mueve el carro.
- **Dirección:** +1 = 0.512 rad a la izquierda; −1 = 0.498 rad a la derecha.
- **Freno de emergencia propio** (`emergency_stop`): para sin avisar si el LiDAR ve algo a 0.52 m o menos
  al frente (±0.35 rad) o entre 0.28 y 0.73 m atrás. El seguidor se detiene un poco antes (0.57 m) y busca otra ruta.
  Por eso **no puede llegar a una meta con una pared a menos de unos 70 cm al frente**.
- **Odometría:** usa 0.27 m entre ejes; el real es ~0.255, así que los giros le salen ~6 % cortos. El giroscopio lo corrige.
- **Reloj del NUC:** va ~40 s atrás. Los nodos solo comparan horas del propio carro.

---

## 6. Fallas que encontramos y ya están corregidas

Casi todas habrían pasado también en el carro.

| Falla | Corrección |
|---|---|
| ORB-SLAM3 se cerraba al arrancar: el nodo escribía `320` y exige `320.0` | `rgbd_node.cpp` escribe siempre decimales |
| El freno del carro lo detenía y el seguidor no se enteraba | El seguidor vigila la misma zona, retrocede y planea otra vez |
| ORB-SLAM3 salta a lugares falsos (hasta 9.8 m) | `scanmatch.py`: el LiDAR se compara con el mapa. **Si contradice a ORB-SLAM3, el salto se rechaza** |
| El mapa se deformaba con un error de posición, y el LiDAR lo daba por bueno | Al navegar se compara con `/nav/map_ref`, el mapa guardado que no cambia |
| Rayos del LiDAR sin regreso se tomaban como espacio libre (vidrio, negro) | Ya no marcan nada |
| La foto se juntaba con la profundidad de otro instante | `sync_max_ms`: máximo 25 ms de diferencia |
| El carro se atoraba dando la vuelta | Vuelta en tres tiempos y ruta nueva al terminar |
| Se detenía a 14 cm de la meta | Ahora sigue hasta el punto más cercano (3 cm) |
| Pangolin incompleto en el repo (`.gitignore` quitaba una carpeta `log/`) | Archivos restaurados |

**La protección del LiDAR, probada a propósito:** en un mundo con objetos iguales por todos lados,
ORB-SLAM3 se equivocó hasta 9.8 m (1.93 m en promedio). El filtro quedó en 0.26 m en promedio, 1.26 m máximo.
Eso fue **mapeando**: si ORB-SLAM3 cierra mal un lazo al mapear, conviene repetir el mapa.

**Si en el laboratorio pasa esto:**

| Síntoma | Qué revisar |
|---|---|
| `ekf_nav` dice muchas veces "RECHAZADO" | ORB-SLAM3 no reconoce el lugar. El LiDAR sostiene al carro, pero conviene mapear de nuevo |
| "ORB-SLAM3 se ubica en ... pero el LiDAR no cuadra" al arrancar | Mover el carro a un lugar bien mapeado, viendo hacia donde se vio al mapear |
| "LiDAR" menor a 0.5 | Mapa viejo, muebles movidos o mala TF del LiDAR |
| `SIN RUTA` | La meta está en zona no explorada o a menos de 25 cm de un obstáculo |
| `TrackRGBD` mayor a 66 ms | El NUC no alcanza los 15 Hz (en esta PC tarda 43 ms). Bajar `orb_features` en `orbslam3.yaml` o `fps`, o correr ORB-SLAM3 en la laptop |

---

## 7. Archivos

```
sim.sh                  abrir, mapear, navegar, probar, obstaculo, parar
prueba_completa.sh      mapear + 20 metas + medir
probar_obstaculo.sh     caja sorpresa a medio camino
grabar_recorrido.sh     graba un recorrido completo (10 GB)
repetir_grabacion.sh    corre ORB-SLAM3 + filtro + mapa sobre una grabación (sirve también con una del carro)
evaluar.py              errores y figuras para el reporte (etiquetas en inglés)
resultados/             tablas, figuras y mapa de las corridas de arriba
carrito_gazebo/         paquete ROS: mundo, modelo del carro, adaptador, ruta de mapeo, pruebas
  scripts/generar_mundo.py   genera el hall; cada cara de cada objeto lleva una imagen distinta, a propósito
```
