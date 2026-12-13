# CONTINUAR — Proyecto final IntRob 2026: navegación autónoma con SLAM (AutoMiny 88)

> ## 13 de diciembre de 2026 (noche): video final terminado (rama `mapeo-autonomo`)
> Para seguir en una sesión nueva: *"lee CONTINUAR.md (sección 13-dic noche) y la sección 3.0 de video/GUION_VIDEO.md"*.
> - **Video final:** `video/salida/video_final.mp4` (4:46.6, 1080p30, −15.8 LUFS, pico −1.7 dB; sin congelamientos).
>   No está en git (pesa mucho): vive solo en esta PC, igual que `video/material/` (lo que grabó el equipo).
> - **Cómo está hecho:** Remotion en `video/remotion/` (`src/guion.ts` = escenas, duraciones y texto de cada voz;
>   `src/escenas.tsx` = ESC01–ESC19; `src/Video.tsx` = ensamble, subtítulos, música y efectos). Herramientas en
>   `video/herramientas/`: `tomas.py` (asigna las grabaciones crudas a A01–S07 y corta las tomas a cámara C1–C4),
>   `voces.py` (limpia y transcribe con Whisper → `src/voces.json`), `datos_video.py` (mapas y trayectorias reales),
>   `musica.py` (música propia; regenera `public/audio/musica.wav`, que no va a git), `sfx.py`, `ritmo.py`.
>   Rehacer todo: `/usr/bin/python3 video/herramientas/tomas.py`, luego
>   `env -u PYTHONPATH video/.venv/bin/python video/herramientas/voces.py` y el render de la sección 3.0 del guion.
> - **Decisiones tomadas:** narración en español; estilo sobrio (se quitaron a propósito los rasgos típicos de texto y
>   diseño hechos con IA: frases tipo lema, "no X sino Y", neón, brillos, rebotes); colores y tipografía del reporte.
>   Las 17 líneas que grabó el equipo están en `video/LINEAS_A_GRABAR.pdf`. Los subtítulos siguen lo que se dijo en la
>   grabación, no el guion. Cortes: A01 sin el "¡Vamos!" final; A10 = último intento de la toma (los anteriores
>   tienen arranques en falso). Las tomas llegaron en espejo (se voltean) y su audio es de 44.1 kHz.
> - **Pendiente:** que el equipo vea el video y apruebe esos cortes; subir reporte (`reporte/reporte_overleaf.zip`
>   compila solo en Overleaf) y video el 14-dic. Tope de la guía: 5:00 (se rechaza si pasa).

> ## 13 de diciembre de 2026: reporte actualizado con los datos del 7, 8 y 10-dic (rama `mapeo-autonomo`)
> - **Entrega reprogramada al 14 de diciembre de 2026** (la guía decía 12-dic, 7 a.m.; el reporte y el video van ese día).
> - **Revisión con un "profesor" (subagente con rúbrica):** 7.6 → 8.1 en cinco rondas. Se agregaron un bootstrap por marca,
>   las 16 metas del 7-dic elegidas por un programa, 300 metas al azar planeadas sin ROS sobre los mapas reales
>   (`reporte/planeacion_mapa_real.py`) y los 4 ensayos del explorador. Lo que falta para subir más es evidencia nueva en el
>   carro, que ya no se puede hacer.
> - **Video (≤ 5:00, en español):** guion y plan de edición en `video/GUION_VIDEO.md` (19 escenas, 4:44; Partes 1 = qué
>   grabar, 2 = guion, 3 = instrucciones para que Claude edite, 4 = números permitidos). El equipo deja el material en
>   `video/material/` (ignorado por git) y Claude edita en `video/build/` y entrega en `video/salida/`.
> - `reporte/reporte.tex` (10 páginas) **sin pendientes** (correos puestos el 13-dic). Revisado punto por punto contra la guía en
>   español. Reestructurado como un diseño
>   experimental limpio: la metodología describe solo el diseño final, y la Sección IV plantea 4 preguntas (Q1–Q4) y 6
>   experimentos que las responden: E1 simulación, E2 paso al carro real, E3 mapeo con mando, E4 metas elegidas en RViz,
>   E5 repetibilidad en marcas (teoría de errores), E6 mapeo autónomo. Las conclusiones responden Q1–Q4.
> - **Nombres en el reporte → repositorio:** mapa A = `lab3` (4-dic), mapa B = `lab8` (7-dic), mapa C = `auto8` (10-dic);
>   marcas P1–P11 = `m7`–`m17` (P6 = `m12`); recorridos 1–4 = las 4 vueltas del 8-dic (4 = configuración final, 11/11).
>   La equivalencia está también en el comentario inicial de `reporte.tex`. Las pruebas de desarrollo (lab4–lab7, la
>   puerta, auto6/auto7) no aparecen; las lecciones quedan en la tabla de diferencias Gazebo–carro (E2).
> - Números y figuras se rehacen sin ROS desde los `.tar.gz`: `python3 reporte/errores_lab8.py` (marcas, 8-dic) y
>   `python3 reporte/explorar_10dic.py` (auto8). Resúmenes en `reporte/figuras/real_lab8_resumen.txt` y `real_explore_resumen.txt`.
> - Resultado central: 31 llegadas en 34 intentos (falló m12 tres veces); última vuelta 11 de 11. Error medio según el LiDAR
>   5.2 cm (IC95 4.1–6.2), filtro 2.9, ORB-SLAM3 3.3. El carro **se pasa ~4 cm** a lo largo (sesgo sistemático, t = 8);
>   lateral sin sesgo. Repetibilidad en la misma marca: 1.2 cm (x) y 1.9 cm (y).
> - **Corrección a la nota del 10-dic sobre auto8:** ORB-SLAM3 NO se perdió durante la exploración (0 poses rechazadas en
>   540 s). Se perdió ~21 s después de terminarla, cuando el carro giró 119° netos (el giroscopio) sin que se movieran las ruedas ni hubiera órdenes: lo giraron a mano. Sus poses del
>   mapa nuevo quedaron a 4.8 m y el filtro las rechazó todas (1167; 77 vetos del LiDAR): el árbitro funcionando en el
>   carro real. El reporte lo cuenta así; confirmar que lo giraron a mano.

> ## 10 de diciembre de 2026: mapeo autónomo (rama `mapeo-autonomo`)
> - Alternativa al mando para hacer un mapa nuevo: `./carro.sh explorar NOMBRE` (ver CARRO_REAL.md, "Alternativa: mapeo
>   autónomo"). Código: `explorar.py` (fronteras, sin ROS), `explorador_node.py`, `nav.launch modo:=explorar`.
> - Probado solo en simulación: `python3 test/explorar_rapido.py --mundo casa` (sin ROS, segundos) y
>   `python3 test/prueba_explorar.py` (ROS completo: 99.9 % de 5 cuartos, 11 min y 79 m con el regreso por el mismo
>   camino). En el carro real todavía NO.
> - Guías para la presentación final (12-dic) en `guias/`: `SLIDES_PRESENTACION_FINAL.html` (31 slides, sin internet),
>   `1_GUIA_PRESENTACION_FINAL.pdf`, `2_REPORTE_IMPLEMENTACIONES.pdf` y `COMANDOS_PRESENTACION_FINAL.txt`. Se rehacen con
>   `python3 guias/generar_slides.py` y `python3 guias/generar_guias.py` (figuras: `guias/figuras_final.py`).
> - Metas: RViz y `metas ir` van solo al punto (`use_goal_yaw: false` en nav.yaml), como el 11 de 11 del 8-dic.
> - **Pruebas reales del mapeo autónomo (10-dic tarde), datos en `reporte/datos/carro_10dic_explorar.tar.gz`:**
>   - `auto8`: 9 min, 62 m, 97 m² libres (lab8 con mando: 84 m²); paredes completas y el interior recorrido.
>   - Pero ORB-SLAM3 **se partió en 3 mapas** (se perdió dos veces): ese atlas no sirve para navegar. El explorador no
>     lo notó, porque ORB-SLAM3 se reinicia rápido y vuelve a decir "OK" en un mapa nuevo.
>   - Pendiente: que el explorador vigile la creación de mapas nuevos (`orbslam3.log`, "Creation of new map") y gire más
>     despacio.
>   - Para la demo: lab8, o un mapa nuevo con mando.
> - La rama sale de `carro-real` con la reversión de los 25 cm (commit c6fdfc0). Para el carro: `git switch
>   mapeo-autonomo` y `./carro.sh subir` ANTES de navegar (el carro todavía tiene la versión de 25 cm).
> - Pendiente en el carro: probar `explorar` en un cuarto controlado con el freno a la mano, medir tiempo, metros y
>   área contra el mapeo con mando (tabla de la sección 8 de navegacion_autonoma/contexto_mapeo_autonomo.md).
>
> ## Estado al 8 de diciembre de 2026, 14:30 (lo más reciente; rama `carro-real`)
> Para seguir en una sesión nueva: *"lee CONTINUAR.md (sección 8-dic) y sigue con la teoría de errores del reporte"*.
>
> **Datos.** Todo lo del 7 y 8 de diciembre está en `reporte/datos/carro_8dic.tar.gz`.
> Para usarlo: `tar -xzf reporte/datos/carro_8dic.tar.gz -C datos_carro`. Trae:
> - `mapas/`: el mapa lab8 (`lab8.npz/pgm/yaml`), la capa de muebles (`lab8_inaccesible.npz`), las marcas
>   (`puntos_lab8.json`) y una copia del mapa vivo del 8-dic.
> - `resultados/`: `medicion_lab8.csv` (cada llegada), `marcas_lab8.csv` (filtro y LiDAR al hacer cada marca),
>   `medicion_lab8_resumen.csv`, `planes.csv`, el log de navegación del último recorrido, la corrida del mapeo
>   (`corrida_20261207_133848`) y las 4 corridas del 8-dic (`orb.txt`, `ekf.txt`, `estado.csv` con la desviación
>   del filtro). La `fecha` de los CSV es hora de México y coincide con los tiempos epoch de las corridas.
>
> **Qué se hizo.**
> - **Mapa y marcas:** mapa nuevo lab8 (7-dic, con YOLO). Hay 17 marcas en el piso, m1–m17 (no hay m18–m20).
> - **Recorridos de medición:** `./carro.sh medir --desde 7` va solo a cada marca y se detiene 10 s.
>   - De m7 a m17 se hicieron 4 recorridos: 31 llegadas (m7–m11: 4 cada una, m13–m17: 2, m12: 1).
>   - m12 falló 3 veces: el mapa del LiDAR tiene una línea de obstáculo falsa entre m11 y m12.
>   - Se arregló con la **ruta aprendida** (commit ca761b3): si el carro y la meta están sobre el camino del mapeo,
>     el planner sigue ese camino en vez de usar RRT*. El último recorrido llegó a **11 de 11**, sin paradas,
>     retrocesos ni re-planes.
> - **Errores del último recorrido (cm):**
>
>   | Comparación | Promedio | Máximo |
>   |---|---|---|
>   | Lo que cree el filtro | 2.8 | 5.0 |
>   | LiDAR al llegar vs. LiDAR al marcar (la referencia) | 5.3 | 13.1 (m12) |
>   | LiDAR vs. la marca guardada | 8.3 | 17.6 |
>
> - **Sin cinta:** no se pudo medir con cinta porque el error es de pocos cm. Se decidió estimarlo comparando poses.
>
> **Teoría de errores (pendiente de escribir en `reporte/reporte.tex`, sección "Real car: navigation").**
> - **Definición:** el error de cada estimador (filtro, LiDAR, ORB-SLAM3) es la distancia entre su pose al llegar
>   y su propia pose cuando se hizo la marca.
> - **Estadísticos:** promedio, desviación estándar, error estándar, intervalo de confianza al 95 % (t de Student),
>   mediana, RMS y máximo.
> - **Sistemático contra aleatorio:** proyectar el desplazamiento en el eje del carro (se queda corto o se pasa)
>   y en el eje lateral.
> - **Repetibilidad:** desviación dentro de cada marca, agrupada.
> - **Propagación:** el ruido del LiDAR entra dos veces, una al llegar y otra al marcar.
> - **Límite:** el LiDAR no es del todo independiente del filtro, porque el filtro también lo usa.
>
> **Falta.**
> 1. **Ruido del LiDAR con el carro quieto**, un minuto sobre una marca. El intento del 8-dic no sirvió porque
>    el carro ya lo habían movido.
> 2. **m1–m6** no se midieron en recorrido.
> 3. **La prueba de la caja inesperada** en la ruta (el reporte la pide).
> 4. **Los `\PEND` del reporte**: la tabla `tab:real` dice "N of 20", y son 17 marcas. Falta la figura
>    `real_goals.png`.
> 5. **El video.**
>
> **Cambios en el carro del 8-dic** (ya en git y en el carro):
> - **Metas de medición:** sin orientación; si no puede afinar, mide donde quedó a menos de 50 cm.
> - **Velocidad:** crucero 0.09.
> - **Zonas de alto del follower** (`config/nav.yaml`): 0.38 m adelante y 0.55 m atrás.
> - **Freno de fábrica:** lo pone el nodo `freno_fabrica` al arrancar `nav.launch`, como el recorrido bueno del 8-dic
>   (brake_distance 0.35: ~23 cm adelante, ~41 cm atrás). El 10-dic se probaron 25 cm por lado y el carro se pegaba a los
>   objetos: se revirtió a las zonas del 8-dic.
> - **10-dic, prueba del usuario (con lab4):** la vuelta larga y los trabones venían sobre todo de que `navegar` actualizaba
>   el mapa con la cámara (ahora la cámara no suma obstáculos al navegar: `profundidad:=false`; el LiDAR sí corrige el mapa
>   en vivo, `actualizar:=true`, salvo si el carro está mal ubicado) y del mando abierto mandando ceros (ahora se calla sin L1).
> - **10-dic, maniobras:** rampa al acelerar, 0.5 s quieto antes de cambiar de sentido, tope con `/sensors/speed`
>   (0.25 m/s siguiendo, 0.15 al maniobrar) y `reverse_speed` 0.06. Pendiente probarlo en el carro.
> - **Mando PS5:** sin bloqueo de reversa (`reverse_offset` 0.12).
>
> **Cuidado:** al final del 8-dic ORB-SLAM3 no publicaba y el filtro seguía creyendo que el carro estaba en m17.
> Antes de navegar, confirmar que se ubique.

> Documento de traspaso. Explica el estado del proyecto al **24 de noviembre de 2026, 13:40**, cuando
> se pausó, para seguir desde otra computadora: la **HP con Ubuntu 22.04**.
> Si usas Claude Code en la HP, empieza con: *"lee CONTINUAR.md y sigue con los pendientes"*.
> Repo: `github.com/EdgarRJ/carrito-autominy` (privado).

> **Carro real (2-dic, 11:40): el código ya está en el carro, compilado y probado sin moverlo. Sigue `CARRO_REAL.md`.**
>
> **Actualización del 2 de diciembre de 2026: la práctica completa ya funciona en Gazebo**
> (mapear, ubicarse, 20 de 20 metas, obstáculo sorpresa). **Lee `simulacion/LEEME.md`**: trae los resultados,
> los pasos para el laboratorio y las fallas corregidas. Donde este documento diga que los nodos están
> "sin probar" o que falta el launch, vale lo de `simulacion/LEEME.md`.
> Lo que falta: copiarlo al carro (nada de esto se ha probado en el carro real), medir ahí, reporte y video.

---

## 0. Resumen en 30 segundos

- **Objetivo:** el carro AutoMiny tiene que hacer SLAM en el hall del Laboratorio de Robótica sin marcas
  artificiales, y luego ir solo a cualquier punto ya explorado del mapa, planeando una ruta libre de obstáculos.
- **Entrega: 12 de diciembre de 2026.** Ese día a las 7 am se entregan el reporte IEEE (6–12 páginas,
  en inglés) y el video (5 min máximo); la demo es ese mismo día.
- **Ya está hecho:** mapa 3D con RTAB-Map, YOLO sobre la cámara, navegación solo por odometría (práctica anterior).
  - **ORB-SLAM3 compilado en el carro** (con 3 parches propios) y un nodo de ROS 2 propio.
  - **EKF, rejilla 2D con LiDAR y RRT\*** probados sin ROS.
  - Nodos de ROS de navegación y un simulador **escritos pero sin probar**.
- **Siguiente paso:** mandar al carro las 2 correcciones del nodo de ORB-SLAM3 y repetir la prueba real
  (ver §8, paso 1).

---

## 1. Qué pide la guía (`IntRob2026_Proyectos_Finales.pdf`)

- Un sistema autónomo en ROS 2 sobre el AutoMiny v2, que tiene cámara RGB-D, IMU y LiDAR.
- SLAM en un entorno no estructurado (el hall del laboratorio) sin marcas ni balizas.
- Ir a cualquier punto ya explorado del mapa, que los asesores piden durante la demo.
- Planear una trayectoria libre de obstáculos.
- El cómputo puede ser a bordo o remoto. Cada equipo trabaja por separado.
- Herramientas recomendadas: ORB-SLAM, PyTorch, cuaterniones, filtro de Kalman, métricas cuantitativas
  y figuras.
- Reporte IEEE en inglés con: título, abstract, introducción, estado del arte, metodología, resultados
  y conclusiones. (La guía vigente es `IntRob2026_Proyectos_Finales_ES.pdf`, del 6-dic; ya no pide declarar el uso de IA.)
- Video de 5 minutos máximo y demo de 20 minutos máximo.
- **No hay prórroga**, y si el reporte o el video se pasan del límite se rechazan.

---

## 2. Arquitectura decidida

```
                 CARRO (NUC, Humble)                                   LAPTOP / HP
 RealSense D435 ──► ORB-SLAM3 RGB-D (orbslam3_ros2) ──► /orbslam3/odom ─┐
 ruedas ─────────► /sensors/odom ───────────────────────────────────────┤
 IMU BNO055 ─────► /sensors/imu ──────────────────────────────────────── ├─► ekf_node ──► /nav/odom
 RPLidar ────────► /sensors/scan ──► mapper_node (rejilla log-odds) ──► /nav/map
                                     planner_node (RRT*) ◄── /goal_pose (RViz "2D Goal Pose")
                                          └─► /nav/plan ──► follower_node (pure pursuit + paro LiDAR/YOLO)
                                                                └─► /actuators/{speed,steering}_normalized
 YOLO (PyTorch) en la laptop ──► /yolo/persona (Bool) ──► follower (paro)            RViz en la laptop
```

- **SLAM híbrido con ORB-SLAM3 al centro.** ORB-SLAM3 da la pose de la cámara. Un EKF propio la fusiona
  con la odometría de ruedas y el giroscopio; los mensajes llevan la orientación en cuaterniones. El LiDAR
  se proyecta con esa pose para construir la rejilla 2D donde planea RRT\*. **RTAB-Map** queda como
  **referencia** para las métricas (ATE/RPE) y como respaldo.
  - Motivo: ORB-SLAM3 no da una rejilla de obstáculos y puede perder el seguimiento.
- **Cómputo a bordo** (lo eligió el usuario). La revisión del NUC lo confirmó como factible.
  YOLO y RViz se quedan en la laptop/HP; si a bordo no alcanza, todo puede correr fuera.
- **Frames:** ORB-SLAM3 publica en **`orb_map`**, que coincide con `base_link` al arrancar el mapeo.
  **No se publica `map`**, porque el EKF del carro (`ekf_se_map`) ya publica map→odom. El `ekf_node`
  publica la TF **orb_map → map**, así el árbol queda orb_map → map → odom → base_link.

---

## 3. Estado detallado

| Componente | Dónde | Estado |
|---|---|---|
| Teleoperación PS5 | `ros2_ws_src/carrito_ps5` (atajo `mando`) | ✅ funciona |
| Mapa 3D RTAB-Map | `mapa3d/` | ✅ verificado 17-nov. ⚠️ **no hay `rtabmap.db` guardado**; solo el export en `mapa3d/export/` |
| YOLO | `yolo/` | ✅ funciona (cámara gris o RGB). Falta publicar `/yolo/persona` (Bool) |
| Navegación por odometría | `navegacion_autonoma/` | ✅ compila; ❌ no probada en el carro (es la práctica anterior) |
| ORB-SLAM3 + Pangolin en el NUC | `orbslam3/paquete_carro/` → carro `~/orbslam3` | ✅ **compilado en el carro** con parches |
| Nodo ROS 2 de ORB-SLAM3 | `orbslam3/ros2/orbslam3_ros2/` → carro `~/orb_ws` | ⚠️ compilado, pero la 1.ª prueba real falló por 2 errores **ya corregidos aquí, sin copiar al carro** (§5.3) |
| Script de manejo | `orbslam3/carro_orbslam.sh` | ✅ escrito (mapear/localizar/detener/estado/log/traer); falta probarlo |
| EKF / rejilla / RRT\* (núcleo) | `navegacion_slam/carrito_nav/carrito_nav/{ekf,grid,rrt_star}.py` | ✅ **probados**: `python3 test/test_nucleo.py` (4 OK) |
| Nodos ROS de navegación | `carrito_nav/{ekf,mapper,planner,follower}_node.py` | ✅ **probados en Gazebo** (2-dic); ❌ no probados en el carro. `sim_node.py` ya no se usa |
| Comparación LiDAR–mapa | `carrito_nav/scanmatch.py` | ✅ nuevo: corrige la pose y rechaza saltos falsos de ORB-SLAM3 |
| Launch y config de `carrito_nav` | `launch/nav.launch.py`, `config/nav.yaml`, `config/nav.rviz` | ✅ sirven igual en Gazebo y en el carro |
| Simulación Gazebo | `simulacion/` | ✅ ver `simulacion/LEEME.md` |
| Métricas y figuras | `simulacion/evaluar.py` | ✅ en simulación; ❌ faltan las del carro |
| Reporte y video | — | ❌ pendientes |

### Resultados de las pruebas del núcleo (test/test_nucleo.py)

- **EKF:** odometría con 5 % de error de escala y 0.05 rad/m de deriva, más ORB-SLAM3 con ruido de 2 cm
  y un salto falso de 2 m:
  - error final de **3 mm**, contra **37 cm** con solo odometría;
  - rechazó exactamente el salto falso (compuerta de Mahalanobis al 99.9 %).
- **RRT\*** en un hall sintético de 10 x 6 m con pared y puerta:
  - encuentra la ruta en ~1–1.5 s y detecta cuando la meta es inalcanzable;
  - con los filetes circulares de 0.6 m, la curvatura máxima mediana es **1.67 1/m**; el carro permite
    ~2.2 1/m (radio mínimo ≈ 0.46 m).
- **Rejilla:** integra escaneos, se guarda y se recarga (`.pgm` + `.yaml` de map_server, más `.npz` con los log-odds).

---

## 4. La HP con Ubuntu 22.04: cómo dejarla lista

Ubuntu 22.04 usa **ROS 2 Humble, la misma versión que el carro.** Ventajas:
- Se puede compilar y probar ahí el nodo de ORB-SLAM3, igual que en el carro.
- Se puede usar el **simulador Gazebo Classic del propio carro** (`autominy_simulator`, dentro del zip
  del release `v2026-11-24`), que no corría en la laptop con 24.04/Jazzy.
- Si la HP tiene **Ethernet**, puede quedarse con internet por cable mientras está conectada a la WiFi
  del carro. La laptop anterior tenía una sola tarjeta WiFi: al conectarse al carro perdía internet.

```bash
# 1. Clonar (la ruta da igual; los scripts detectan dónde están)
sudo apt install -y git gh && gh auth login
mkdir -p ~/Documentos/proyectos/Robótica && cd ~/Documentos/proyectos/Robótica
gh repo clone EdgarRJ/carrito-autominy carrito && cd carrito

# 2. ROS 2 Humble + dependencias + ~/ros2_ws (enlaza los paquetes del repo) + .bashrc
./setup_carrito.sh
#    Detecta Ubuntu 22.04 -> Humble. Copia autominy_msgs a ~/ros2_ws/src (rosidl falla con la "ó" de
#    "Robótica") y enlaza los paquetes Python: carrito_ps5, autominy_pure_pursuit, autominy_metrics,
#    autominy_teleop, carrito_nav. Compila con --symlink-install.

# 3. Probar el núcleo de navegación (no necesita ROS)
cd navegacion_slam/carrito_nav && python3 test/test_nucleo.py && cd -

# 4. venv de YOLO (opcional, con internet)
python3 -m venv --system-site-packages ~/venvs/yolo_ros
~/venvs/yolo_ros/bin/pip install -r yolo/requirements_yolo_ros.txt   # numpy fijado en 1.26.4
#    torch del requirements es +cpu: en x86 instalar con
#    --extra-index-url https://download.pytorch.org/whl/cpu

# 5. Conectarse al carro: WiFi 'carrito' (sin internet). La primera vez, desde el menú de WiFi.
source carrito_env.sh        # detecta Humble y la interfaz WiFi (o: export CARRITO_IFACE=wlo1)
ros2 daemon stop; ros2 topic list   # deben aparecer /sensors/... y /actuators/...
#    Si sale vacío: sudo ufw allow in from 10.10.10.0/24
```

Si la HP tiene dos interfaces (WiFi + Ethernet), CycloneDDS tiene que usar **la WiFi del carro**.
`carrito_env.sh` toma la primera interfaz wifi; para forzar otra, usa `export CARRITO_IFACE=<nombre>`
antes del `source`.

**Claude Code en la HP:** la memoria de Claude de esta laptop no viaja. Lo importante está en este archivo
y en `docs/memoria_claude/`.

---

## 5. ORB-SLAM3 en el carro

### 5.1 Qué hay en el NUC

| Ruta en el carro | Contenido |
|---|---|
| `~/orbslam3/Pangolin` → `~/orbslam3/local` | Pangolin v0.8 instalado ahí (nada en `/usr`) |
| `~/orbslam3/ORB_SLAM3` | ORB-SLAM3 v1.0 (UZ-SLAMLab) en C++17 con parches; `lib/libORB_SLAM3.so` y `Vocabulary/ORBvoc.txt` |
| `~/orbslam3/compilar.sh`, `todo.sh` | Recompilan ORB-SLAM3 (~15 min con J=3) y luego el nodo. Bitácoras: `compilar.log`, `~/orb_ws/colcon.log` |
| `~/orb_ws/src/orbslam3_ros2` | Nodo de ROS 2 (se compila con `colcon build` en `~/orb_ws`) |
| `~/orbslam3/datos/` | Atlas `.osa`, trayectorias TUM, configuración generada y logs |

- Se instalaron con `dpkg` 3 paquetes que faltaban: `wayland-protocols`, `libepoxy-dev` y `ninja-build`.
  El resto ya estaba: OpenCV 4.5.4, Eigen 3.4, Boost 1.74, libssl-dev, GLEW y GL.
- La revisión del NUC dio:
  - CPU i5-8259U, 4 núcleos / 8 hilos, x86_64 con AVX2;
  - 7.6 GB de RAM, con 6.2 GB libres mientras corre `Live.launch` (~20 % de CPU);
  - 85 GB libres en disco.

### 5.2 Parches a ORB-SLAM3 (marcados con `[carrito]` en el código)

1. `include/LoopClosing.h`: `mnFullBAIdx` pasa de `bool` a `int`. Hacer `++` sobre un bool no compila
   en C++17, y además era un bug: el contador nunca cambiaba después del primer ajuste global.
2. `src/Tracking.cc`:
   - En modo localización, `RECENTLY_LOST` también intenta relocalizar. Antes se atoraba ahí para siempre.
   - En modo localización, al perderse ya **no crea un mapa nuevo**. Antes cambiaba a un mapa vacío y
     nunca se recuperaba.
3. `System.h/.cc`: nueva función `LocalizeInLoadedMap()`. Después de cargar un atlas activa el mapa con
   más keyframes, arranca en LOST y activa el modo localización. Así el carro se ubica **en las
   coordenadas del mapa guardado**; sin esto, ORB-SLAM3 creaba un mapa nuevo con origen donde arrancaba.
- `CMakeLists.txt`: C++17 (lo pide Pangolin 0.8) y solo la librería, sin ejemplos.
  `-march=native` en todo (si no coincide entre librería y nodo, Eigen crashea por alineación).

### 5.3 Nodo `orbslam3_ros2` (`orbslam3/ros2/orbslam3_ros2/src/rgbd_node.cpp`)

- **Entradas:** `/sensors/camera/color/image_raw` (rgb8),
  `/sensors/camera/aligned_depth_to_color/image_raw` (16UC1, mm) y `camera_info`.
- **Configuración:** espera la `camera_info` y **genera el yaml de ORB-SLAM3** con los intrínsecos reales.
- **Salidas:**
  - `/orbslam3/odom` (Odometry de `base_link` en `orb_map`, con covarianza nominal);
  - `/orbslam3/path`;
  - `/orbslam3/state` (2 = OK, 3/4 = perdido).
- **Servicios:** `/orbslam3/localization_mode` (SetBool) y `/orbslam3/reset`.
- **Transformación:** `T_mb = T_bc · T_wc · T_bc⁻¹`, con T_bc = base_link → `camera_color_optical_frame`
  tomado de TF. Si no hay TF, usa la pose de `camera_link` del URDF: (0.02, 0, 0.26) m con 0.2 rad de
  inclinación hacia abajo.
- **Al cerrar** (Ctrl+C/SIGINT): guarda el atlas (si se pidió `atlas_save`) y las trayectorias TUM en
  `~/orbslam3/datos`. El launch espera hasta 120 s antes del SIGTERM, para no cortar el guardado.
- **Probado en la laptop** con un `System.h` falso (stub) y cámara simulada: arranca, genera la
  configuración, sincroniza color y profundidad, publica, responde servicios y guarda al cerrar.

**Primera prueba real (24-nov 13:27): falló al arrancar, por dos errores. Ya están corregidos en el
repo, pero falta copiarlos al carro:**
1. `libpango_windowing.so: cannot open shared object file`. Se corrigió con
   `-Wl,--disable-new-dtags` en `CMakeLists.txt` más `LD_LIBRARY_PATH` en el launch.
2. `malformed launch argument 'atlas_save:='`: ros2 launch no acepta valores vacíos. Ahora el launch
   tiene `atlas_save` vacío por defecto (no guarda), y solo el modo mapeo pasa el nombre.
   `carro_orbslam.sh` ya está ajustado.

### 5.4 Cómo se usa (desde la laptop/HP en la WiFi `carrito`)

```bash
cd orbslam3
./carro_orbslam.sh mapear lab       # RealSense + ORB-SLAM3 mapeando; maneja el carro con 'mando'
./carro_orbslam.sh estado           # procesos, CPU y log
./carro_orbslam.sh detener          # guarda ~/orbslam3/datos/lab.osa en el carro
./carro_orbslam.sh localizar lab    # carga lab.osa y solo se localiza (para navegar)
./carro_orbslam.sh traer            # copia ~/orbslam3/datos del carro a orbslam3/datos_carro/
../mapa3d/carro_camara3d.sh restaurar   # vuelve a la cámara gris de fábrica (reiniciar el carro también)
```

---

## 6. Paquete `carrito_nav` (`navegacion_slam/carrito_nav/`)

Es Python puro con numpy (sin scipy), así que funciona en Humble (numpy 1.21, el del carro) y en Jazzy.

| Archivo | Qué hace |
|---|---|
| `ekf.py` | EKF 2D [x, y, yaw]. Predice con incrementos de odometría (giro del giroscopio) y corrige con la pose de ORB-SLAM3. Compuerta χ² al 99.9 %; tras 15 rechazos seguidos se reinicia (relocalización). Actualización en forma de Joseph |
| `grid.py` | Rejilla log-odds: integra el LiDAR con trazado vectorizado de rayos, inflado por disco, y guarda/carga en `.pgm/.yaml/.npz` |
| `rrt_star.py` | RRT\*: muestrea en celdas libres, sesgo a la meta, elige el mejor padre, hace rewiring y sigue optimizando tras la 1.ª solución. Tramo inicial en la orientación del carro, atajos y **filetes circulares** (radio 0.6 m) |
| `ekf_node.py` | `/sensors/odom` + `/sensors/imu` + `/orbslam3/odom` → `/nav/odom` y TF orb_map→map |
| `mapper_node.py` | `/sensors/scan` + `/nav/odom` → `/nav/map`; servicio `/nav/guardar_mapa`; parámetros `map_load` y `update` |
| `planner_node.py` | `/goal_pose` (RViz) o `/nav/goal_point` → `/nav/plan`, `/nav/rrt_tree` (Marker); CSV `planes.csv` |
| `follower_node.py` | Pure pursuit sobre `/nav/plan` → `/actuators/*`. Paro si el LiDAR ve algo a menos de 0.30 m adelante o si llega `/yolo/persona`; re-plan si sigue bloqueado 2 s o se desvía más de 0.45 m; maniobra en reversa si la ruta queda atrás. CSV `metas.csv` |
| `sim_node.py` | Simulador: bicicleta cinemática, hall de 12x8 m, odometría con deriva, giroscopio con sesgo, LiDAR simulado y ORB-SLAM3 simulado con ruido y retraso |
| `test/test_nucleo.py` | Pruebas sin ROS (4 OK) |

Datos del carro que usa (sacados del URDF y de la práctica anterior):
- `base_link` está en el eje trasero; distancia entre ejes 0.255 m.
- Dirección máxima: 0.512 rad a la izquierda y 0.498 rad a la derecha (izquierda = +1 normalizado).
- LiDAR en `laser`: (0.14, 0, 0.143) m, girado 180°.
- IMU BNO055 girada 90° en yaw; el eje z no cambia.
- Cámara a ~0.25 m de altura, inclinada 0.2 rad.

---

## 7. Datos fijos del carro, la red y sus trucos (no perder)

- **NUC:** `ssh karr@10.10.10.2`, Ubuntu 22.04, Humble. La contraseña está en el comentario de
  `mapa3d/carro_camara3d.sh` (y también sirve para sudo). No hay llave SSH a propósito: no se quiso dejar
  una llave persistente.
  - Para SSH sin preguntar la contraseña (automatizado):
    `SSH_ASKPASS=<script que imprime la clave> SSH_ASKPASS_REQUIRE=force DISPLAY=:0 ssh ...`,
    con el script temporal en una carpeta privada, borrado al terminar.
- **Arranque del carro:** `autominy.service` → `~/autostart.sh` → `ros2 launch autominy Live.launch`.
  La RealSense **no** se lanza por defecto: `camera_node` publica gris 320x240 a 10 Hz en
  `/camera/image_raw/compressed`.
- **Tópicos:** `/sensors/odom`, `/sensors/imu`, `/sensors/scan`, `/sensors/steering`,
  `/actuators/speed_normalized`, `/actuators/steering_normalized`. La lista completa está en
  `carrito_casa_2026-11-17.zip` → `carro_NUC/topicos.txt`.
  - **Respaldo del NUC** (código del `autominy_ws`, URDF, tópicos, TF y el simulador Gazebo Classic):
    `carrito_casa_2026-11-17.zip`, 73 MB. Está en el **release** del repo, no en git:
    `gh release download v2026-11-24 -R EdgarRJ/carrito-autominy`.
- **Red:**
  - WiFi `carrito` (sin internet); la laptop queda en 10.10.10.215 y el NUC en 10.10.10.2.
  - `ROS_DOMAIN_ID=88`, CycloneDDS atado a la interfaz WiFi. En el NUC la interfaz es `wlp0s20f3`.
- **Problemas conocidos:**
  - Después de cambiar de red: `ros2 daemon stop`.
  - Para comandos remotos con `pkill -f X`, mandarlos por `ssh host 'bash -s'` con el script por stdin
    (si van en la línea de comandos, el pkill se mata a sí mismo).
  - Por la WiFi del carro, **los publicadores RELIABLE se traban a los ~2 min**; para imágenes usar BEST_EFFORT.
  - Humble ↔ Jazzy imprime `serdata.cpp:384` en el carro: es ruido inofensivo.
  - **El reloj del carro va ~40 s atrás:** los nodos usan la hora de llegada de los mensajes, no comparan
    `header.stamp` con `now()`. Al copiar archivos, tar avisa de "time stamp in the future"; es inofensivo.
  - El carro no tiene internet: lo que necesite se baja en otra máquina. Para `.deb`, hay un apt de jammy
    amd64 apuntando al `/var/lib/dpkg/status` del NUC.
  - `rtabmap.launch.py compressed:=true` está roto en Jazzy; por eso `mapa3d` usa `descomprimir.py`.
  - En la laptop anterior: compilar `~/ros2_ws` con `--packages-select` (autominy_msgs se compiló sin
    symlink-install). En la HP no aplica, porque el workspace es nuevo.

---

## 8. Pendientes en orden (estimado al 24-nov: ~8–12 h de trabajo + 2–3 sesiones de laboratorio)

1. **ORB-SLAM3 real (30 min, carro encendido):**
   ```bash
   # desde orbslam3/, en la WiFi 'carrito':
   tar -cf - -C ros2 orbslam3_ros2 | ssh karr@10.10.10.2 'rm -rf ~/orb_ws/src/orbslam3_ros2 && tar -xf - -C ~/orb_ws/src'
   ssh karr@10.10.10.2 'source /opt/ros/humble/setup.bash && cd ~/orb_ws && rm -rf build/orbslam3_ros2 && colcon build --cmake-args -DCMAKE_BUILD_TYPE=Release'
   ./carro_orbslam.sh mapear prueba   # esperar ~40 s; ./carro_orbslam.sh estado -> ver "Estado ORB-SLAM3: 2 (OK)" y "TrackRGBD xx ms"
   ./carro_orbslam.sh detener         # debe crear ~/orbslam3/datos/prueba.osa
   ./carro_orbslam.sh localizar prueba   # debe llegar a estado 2 relocalizado (prueba de los parches)
   ```
   Revisar también que exista la TF `base_link → camera_color_optical_frame`; si no, se usa el respaldo.
2. ✅ **HECHO el 2-dic en Gazebo** (`simulacion/LEEME.md`). ~~`carrito_nav`: launch y config, y probar en el simulador:~~
   - Escribir `launch/sim.launch.py` (sim + ekf + mapper + planner + follower),
     `launch/mapeo.launch.py` (ekf + mapper) y `launch/navegacion.launch.py` (ekf + mapper con
     `map_load` + planner + follower), más `config/nav.yaml` y un `.rviz`.
   - Compilar con `colcon build --symlink-install --packages-select carrito_nav`.
   - Correr el simulador y mandar metas con RViz "2D Goal Pose". Revisar `metas.csv` y `planes.csv`.
3. **Subir `carrito_nav` al carro** (Python; copiar a `~/orb_ws/src` y `colcon build`). Pasos en `simulacion/LEEME.md` §4.
   - Calibrar en el laboratorio: `steering_sign`, `speed_sign`, la equivalencia de velocidad normalizada
     a m/s, `imu_yaw_sign` y la TF del LiDAR.
4. **1.ª sesión de laboratorio:**
   - Mapear el hall manejando con `mando`, con `./carro_orbslam.sh mapear lab` y el `mapper_node`
     corriendo; guardar la rejilla con `ros2 service call /nav/guardar_mapa std_srvs/srv/Trigger`.
   - Luego `localizar lab` + navegación con metas desde RViz.
   - Grabar también un rosbag para RTAB-Map y las métricas.
5. **YOLO → `/yolo/persona`** (Bool) en `yolo/yolo_camara.py`, para que el seguidor se detenga ante personas.
6. **2.ª sesión:** unas 20 metas para las métricas. Medir error final de posición y orientación, tasa de
   éxito, tiempo y largo de ruta, re-planes, tiempo y nodos de RRT\*, y ATE/RPE de ORB-SLAM3 y del EKF
   contra RTAB-Map. Herramienta sugerida: `evo` (`pip install evo`) sobre las trayectorias TUM.
7. **Figuras y reporte IEEE** (inglés, 6–12 páginas), **video** de 5 min máximo
   y **ensayo completo de la demo** antes del 12-dic.

---

## 9. Estructura del repositorio

```
CONTINUAR.md                 este documento
IntRob2026_Proyectos_Finales.pdf, autominy_instructions.pdf, Guia_mando_PS5_carrito.pdf, LEEME_sin_internet.txt
carrito_env.sh               entorno ROS (Humble/Jazzy, interfaz autodetectada) + atajos
setup_carrito.sh             instalación única en una PC nueva (22.04 o 24.04)
abrir_terminal_carrito.sh
ros2_ws_src/                 autominy_msgs (mensajes del carro), carrito_ps5 (mando PS5)
mapa3d/                      RTAB-Map: carro_camara3d.sh, mapa3d.sh, exportar.sh, descomprimir.py, rs_compress.py, export/
yolo/                        yolo.sh, yolo_camara.py, yolo11n.pt, requirements_yolo_ros.txt
navegacion_autonoma/         práctica anterior: pure pursuit por odometría + métricas + teleop Xbox (LEEME.md)
orbslam3/
  carro_orbslam.sh           manejar ORB-SLAM3 en el carro desde la laptop
  paquete_carro/             lo que se copió al carro: Pangolin v0.8, ORB_SLAM3 parchado (+ vocabulario), debs/, compilar.sh
  ros2/orbslam3_ros2/        nodo ROS 2 (C++)
  terceros/                  (NO está en git: clones completos de Pangolin/ORB_SLAM3, 1.6 GB; se re-clonan si hace falta)
navegacion_slam/carrito_nav/ EKF + rejilla + RRT* + pure pursuit + simulador (ROS 2, Python)
docs/memoria_claude/         notas de contexto de Claude Code (historial de decisiones y trucos)
docs/odom_relativa_viejo.py  script viejo (tiene un bug: usa _init_ en vez de __init__)
```

Para re-clonar los terceros (solo si hace falta rehacer el paquete del carro):
```bash
git clone --depth 1 --branch v0.8 https://github.com/stevenlovegrove/Pangolin.git orbslam3/terceros/Pangolin
git clone --depth 1 https://github.com/UZ-SLAMLab/ORB_SLAM3.git orbslam3/terceros/ORB_SLAM3
```
Los parches ya aplicados están en `orbslam3/paquete_carro/ORB_SLAM3`; se pueden ver con
`diff -ru orbslam3/terceros/ORB_SLAM3 orbslam3/paquete_carro/ORB_SLAM3`.
