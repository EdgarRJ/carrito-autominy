# Del Gazebo al carro real: pasos del laboratorio

Estado al 7 de diciembre de 2026. **El carro ya navegó solo (4-dic): 4 de 4 metas.** El mapa bueno es **`lab3`**.
Todo se hace desde la laptop, con `./carro.sh`. Entrega: **12 de diciembre, 7 am** (reporte y video) y demo.

## Lunes 7-dic: qué sigue

> **Actualización del 6-dic (reporte):** `reporte/reporte.tex` ya está redactado; solo faltan, en rojo, los datos de las 20 metas
> con cinta, la caja sorpresa en el carro real y los nombres. Cómo terminarlo: comentario al inicio de `reporte.tex`.
> - `metas probar` ahora guarda también dónde creía estar ORB-SLAM3 al llegar (columna `error_orb_m`). Llega al carro con `./carro.sh subir`.
> - **Por qué importa:** el 4-dic, en el último tramo, ORB-SLAM3 y el filtro se separaron hasta 86 cm (`reporte/figuras/real_consistency.png`).
>   La cinta dirá cuál de los dos acertaba. Medir con cuidado: es el resultado central del reporte.
> - La entrega es el **martes**: si es a las 7 am, las 20 metas tienen que quedar el **lunes**.

1. `nmcli con up carrito`, `ros2 daemon stop` y **`./carro.sh subir`** (7 líneas OK). Trae lo que el carro todavía no
   tiene: las vistas de ORB-SLAM3 (`slam`, `rviz3d`), el `tablero`, el arreglo del mapa movido medio cuadro y `metas` con
   `error_orb_m` y reenvío. Si sale `!!!! … NO COMPILÓ`, el carro se queda con la versión anterior (funciona): seguir.
2. Carro en la marca de `lab3`: `./carro.sh navegar lab3` y `estado` hasta `ORB OK` y LiDAR ≥ 0.7.
3. **Lo que falta para el reporte: 10 puntos con cinta y 20 metas medidas** (Sesión 2, pasos 4 y 5).
   La cinta va **bajo el centro del eje trasero** (ese es el punto que el carro llama su posición).
   Probar primero `./carro.sh metas ir 1.0 0 0`: el 4-dic no movió el carro (RViz sí). Ahora espera al planner, reenvía la
   meta y dice en qué paso va. Si no se mueve, copiar lo que imprime y usar 2D Goal Pose mientras.
   **O automático:** con `navegar` corriendo y el carro en la marca, `./carro.sh automatico` (avance: `automatico ver`). Elige 10 puntos
   a ≥ 75 cm de obstáculos, los recorre 2 veces, regresa a la marca al final de cada vuelta (20 s quieto, para medir con cinta si se
   quiere) y en cada punto mide dónde quedó con el LiDAR contra el mapa guardado (`resultados/metas_auto.csv`). Es una referencia
   medida, no la cinta: decirlo así en el reporte. Probado en el simulador: 8 de 8, 2.6 cm según el LiDAR.
   **7-dic 12:17, primer intento con lab4:** llegó a 4 metas (2–16 cm según el LiDAR), pero la 5.ª estaba hacia la puerta y
   casi sale del laboratorio. El LiDAR ve una rebanada a ~20 cm del piso: en RViz se ven los muros, pero de mesas,
   escritorios y sillas solo unas patas, y por una puerta abierta ve el pasillo; en el mapa todo eso queda "libre".
   (Limitar metas y rutas a lo recorrido al mapear se probó a las 12:36 y se descartó: le quita capacidad al carro y
   no detecta nada.) **Arreglo: capa de lugares inaccesibles** (`inaccesible.py`, `inaccesible_node`, corre con `navegar`):
   - *Profundidad*: lo que la RealSense ve entre 7 y 40 cm sobre el piso (la altura del carro) se marca; ver el piso en
     una celda le quita evidencia (así se borra una persona que pasó). El plano del piso se ajusta solo.
   - *YOLO* (`./carro.sh yolo`, en la laptop): dice QUÉ es (silla, mesa, sillón...) y la profundidad DÓNDE; se marca
     la huella del mueble y su nombre aparece en RViz. A las personas no se les marca.
   - *Paredes virtuales*: 2 clics con "Publish Point" en RViz (p.ej. cerrar la puerta: YOLO no conoce puertas).
   - *Fallas*: una meta automática a la que no llegó se marca y no se vuelve a intentar.
   El planner trata la capa como obstáculo (meta encima: `SIN RUTA: lugar inaccesible`), la prueba automática no elige
   metas ahí y antes de cada meta vuelve a revisar (si quedó sobre un mueble: `INACCESIBLE`, la salta). Se guarda como
   `mapas/<mapa>_inaccesible.npz`. Para llenarla: con `navegar`, `yolo` y `rviz` abiertos, mover el carro despacio a mano
   frente a sillas y escritorios. Borrarla: `ros2 service call /nav/inaccesible_borrar std_srvs/srv/Trigger`.
   **13:17–13:25, mapeo con YOLO (lab5, lab6, lab7):** la capa se llenó bien al mapear (13 sillas, 6 mesas/escritorios,
   sillón, refrigerador, pantalla; 15 m² marcados), pero ORB-SLAM3 partió el mapa (lab7: en la esquina de arriba a la
   izquierda, giro de ~80° en 6 s; la vuelta tomó 76 s contra 245 s de lab4). Mapear DESPACIO y girar suave. Como lab5
   y lab7 empezaron en la marca de lab4, sus mapas del LiDAR se alinearon con lab4 (ScanMatcher: lab5 a 1 mm y 0.5°,
   lab7 a 6 cm y 1.5°) y sus capas se llevaron a lab4 (`inaccesible.transformar` + `unir`), más una pared virtual en la
   abertura de abajo a la derecha (0.4, −7.25)–(3.4, −7.25). Metas automáticas: 55 cm de los muros, 45 cm de los muebles.
4. Tomas del video (`reporte/GUION_VIDEO_Y_DEMO.md`): metas sin cortes con pantalla y carro en cuadro.
   En pantalla: `./carro.sh rviz3d` (mapa, LiDAR, ruta RRT* y, en 3D, la nube de puntos, keyframes y grafo de
   ORB-SLAM3), `./carro.sh slam` (puntos que sigue, color = distancia) y `./carro.sh yolo` (frena con personas).
   `./carro.sh tablero` (otra terminal): pose de ORB-SLAM3 y del filtro con sus cuaterniones y ángulos, incertidumbre σ,
   prueba χ² de cada corrección, deriva de las ruedas, cámara (TF compuestas con cuaterniones), LiDAR, YOLO y error por meta.
   Durante las 20 metas medidas basta `./carro.sh rviz` (menos carga en la WiFi) y sin YOLO (la persona junto al carro lo frena).
   Grabar pantalla en Ubuntu: Ctrl+Alt+Mayús+R (inicia y detiene).
5. Al final: `terminar`, `traer`, `restaurar` y
   `python3 evaluar_carro.py --mapa lab3 --corridas 121929 123947 131506 20261207`.

## Resultados del 4-dic (copia en `reporte/datos/carro_4dic.tar.gz`)

| Qué | Resultado |
|---|---|
| Calibración | Reversa: `reverse_offset` 0.12. Giro de 90° medido: 90° |
| Mapa `lab` | **Partido, no usar.** ORB-SLAM3 se perdió en una vuelta en U y guardó 2 mapas; al cargarlo abre el que no coincide con el LiDAR |
| Mapa `lab2` | Casi vacío (se cortó al empezar) |
| Mapa `lab3` | Bueno: 82 m² libres, paredes limpias. Mapeo: corrida `121929` (20.7 m, ORB-SLAM3 ubicado 100 %) |
| Navegación con `lab3` | Corridas `123947` y `131506`. **4 de 4 metas** (2D Goal Pose). Error que cree el carro: 2.6 a 14.9 cm (media 7.5). Plan de 2.9 a 6.7 m, cálculo 1.5 s |
| Odometría de ruedas sola | Se separa del filtro 3 a 7.5 m en promedio: por eso hace falta el SLAM |
| Relocalización | 12:45: cargaron el carro de vuelta a la marca; ORB-SLAM3 se ubicó y el LiDAR lo confirmó |
| Sin medir todavía | Error con cinta (no se corrió `metas probar`) |
| Cámara en la laptop | `./carro.sh camara`: llega a ~7 cuadros/s por el WiFi |

Lo que se cambió el 7-dic (requiere `subir`): `./carro.sh slam` muestra todos los puntos ORB y los que sigue con color por
distancia; ORB-SLAM3 publica su nube de puntos y su grafo (`./carro.sh rviz3d`); `./carro.sh tablero` (cuaterniones, Kalman,
métricas); `./carro.sh yolo` (320 px, 15 img/s en la laptop); `metas` espera al planner y reenvía la meta; `subir` regresa la
versión anterior si algo no compila.

Lo que se cambió el 4-dic: `estado` y `terminar` avisan si ORB-SLAM3 partió el mapa; `navegar`, `metas` y
`evaluar_carro.py` usan `lab3` si no se da nombre; `mapear` exige nombre (para no pisar `lab3`);
`evaluar_carro.py --corridas` elige corridas de un solo mapa (cada mapa tiene su propio origen).

## Ya probado en el carro (quieto, 2-dic)

| Prueba | Resultado |
|---|---|
| Compilar en el NUC (Humble) y pruebas sin ROS | 7 de 7 |
| Navegación completa dentro del NUC, con carro simulado | 8 de 8 metas |
| ORB-SLAM3 con la cámara real | Funciona; 17 a 28 ms por imagen al arrancar (límite: 66) |
| Guardar mapa, cerrar, cargar y ubicarse | Se ubicó a la primera, en (0.00, 0.00) |

**Pendiente de vigilar:** en una sesión larga, a los ~3 minutos hubo imágenes de 32 a 126 ms.
Si al manejar pasa de 66 seguido, baja `orb_features` a 1000 en `orbslam3/ros2/orbslam3_ros2/config/orbslam3.yaml` y repite `./carro.sh subir`.

## Reglas de seguridad

- **Cuatro terminales fijas:** A comandos, B `./carro.sh rviz`, C `mando max_speed:=0.12`, D `./carro.sh freno`.
  B, C y D quedan ocupadas. En A, B y D primero: `cd ~/Documentos/proyectos/Robótica/carrito`.
- Una persona junto al carro, lista para levantarlo. **Para detenerlo:** terminal D con `./carro.sh freno`; con ENTER se detiene. Ábrela después de `navegar`.
  Si lo frenas justo cuando calcula la ruta (1.5 s), puede volver a arrancar: ENTER otra vez.
- **Cierra `mando` antes de navegar.** Aunque no lo toques, manda ceros todo el tiempo y el carro avanza a tirones.
- El carro se detiene solo si: hay algo a menos de 57 cm al frente, se pierde la posición, se pierde el LiDAR,
  YOLO ve a una persona cerca, o dejan de llegarle comandos por medio segundo.

## Sesión 1: calibrar y mapear (1 a 2 horas)

1. Terminal A: `nmcli con up carrito`, `ros2 daemon stop` y **`./carro.sh subir`** (obligatorio; deben salir 7 líneas OK).
2. **Calibra con las cuatro ruedas en el aire** y 1 m libre adelante y atrás. Responde lo que pregunta:
   ```bash
   ./carro.sh calibrar
   ```
   Guarda el resultado en el carro. **Sin este paso la reversa no se mueve.**
3. Marca con cinta el lugar y la dirección donde empieza el carro: ahí es el origen del mapa.
4. **Mapea.** Terminal A: `./carro.sh mapear lab`. Terminal B: `./carro.sh rviz`. Terminal C: `mando max_speed:=0.12`.
   - Espera a que `./carro.sh estado` diga `ORB OK` antes de moverte.
   - Despacio, curvas amplias. **Recorre cada pasillo en los dos sentidos** (la cámara solo ve al frente).
   - Cierra vueltas: regresa a lugares por donde ya pasaste y termina en la marca.
   - Si en RViz salen paredes dobles, repite el mapa con otro nombre (`lab2`).
   - Con otro nombre: `navegar lab2`, y `--mapa lab2` al final de `metas` y de `evaluar_carro.py`.
5. **Guarda:** cierra `mando` (C) y corre `./carro.sh terminar` (A). Tiene que decir `mapa guardado` y `ORB-SLAM3 detenido`.

### Alternativa: mapeo autónomo, sin mando (rama `mapeo-autonomo`, 10-dic)

En vez del paso 4, el carro recorre solo el lugar: va a las **fronteras** (la orilla entre lo ya mapeado y lo que
falta) hasta que no queda ninguna alcanzable, regresa al inicio y guarda el mapa 2D. Usa el mismo planificador (RRT*),
el mismo seguidor y **todos los mismos frenos**. Solo elige metas que el carro cabe (radio 0.20 m) y se aleja de lo
desconocido. Si algo falla la deja vetada y busca otra.

0. **Cierren las puertas** del laboratorio (o tápenlas con paredes virtuales: RViz, "Publish Point" a cada lado).
   Probado sobre el mapa real lab8: dentro del laboratorio no aparecen fronteras falsas, pero sí en las puertas que
   dan al pasillo, y el carro saldría por ahí. También se puede limitar con `radio_max_m` en `nav.yaml`.
1. Carro en la marca de inicio, con espacio alrededor. Cierra `mando` y abre el **freno** en otra terminal:
   `./carro.sh freno`. ENTER detiene el carro **y pausa la exploración** (no vuelve a arrancar sola).
2. Terminal A: `./carro.sh explorar lab9` (nombre nuevo). Terminal B: `./carro.sh rviz`: en naranja las fronteras, en
   azul las metas posibles, en verde la meta actual y en rojo las vetadas.
3. Avance: `./carro.sh explorar ver`. Pausa/sigue: `./carro.sh explorar pausar` / `continuar`. Acabar antes:
   `./carro.sh explorar terminar`.
4. Cuando ya no quedan fronteras, **regresa al inicio por el mismo camino en sentido contrario**, para que ORB-SLAM3
   vea cada pasillo en los dos sentidos (como pide el paso 4). Luego dice `EXPLORACIÓN TERMINADA` con el tiempo, los
   metros y el área. Después **`./carro.sh terminar`**, que guarda también el mapa de ORB-SLAM3. Cada meta queda en
   `resultados/exploracion.csv`.
5. Si ORB-SLAM3 pierde el seguimiento, el carro se detiene; si no se recupera en 4 s, regresa despacio a donde sí
   veía y ya no vuelve a esa meta ni a ese lugar. Si se pierde 3 veces, o sigue perdido 60 s, la exploración termina:
   sigan con el mando.
6. Si el carro queda **atorado** (3 metas seguidas sin poder moverse, p. ej. de lado en una puerta), la exploración se
   pausa: sáquenlo con el mando (L1) y luego `./carro.sh explorar continuar`.

Límites: no planea por lo desconocido (por eso avanza de frontera en frontera); la cámara ve solo al frente, así que el
mapa de ORB-SLAM3 sale mejor si después se recorren los pasillos en el otro sentido. Probado en el simulador
(`python3 test/prueba_explorar.py`) y una vez en el carro (10-dic, mapa `auto2`): el laboratorio en 5.5 min y 32 m. Ese
día el regreso se atoró (la cámara había marcado gente sobre el camino de ida); ahora despeja el camino recorrido,
reintenta 3 veces y, si no puede, se pausa con el mapa ya guardado. Al navegar con un mapa así, el LiDAR completa en vivo
las paredes que quedaron débiles.

## Sesión 2: navegar y medir (2 horas)

1. Pon el carro en la marca de inicio. Terminal A:
   ```bash
   ./carro.sh navegar lab3
   ./carro.sh estado
   ```
   Repite `estado` hasta ver `ORB OK` y `LiDAR` de 0.7 o más. Después abre D: `./carro.sh freno` (debe decir `Navegación lista`).
2. Primera meta: **a 1 m, en línea recta**, con alguien junto al carro. En RViz (B), botón **2D Goal Pose**.
3. Después: una curva, una meta atrás del carro y una caja en el camino.
4. **Guarda unos 10 puntos.** Con `mando` (C) lleva el carro a cada uno, pega cinta en el piso y guárdalo (A). Cierra `mando` al acabar.
   ```bash
   ./carro.sh metas guardar puerta
   ./carro.sh metas lista
   ```
5. **Mide unas 20 metas** (da dos vueltas a los puntos). Al llegar te pide el error medido con cinta, en cm:
   ```bash
   ./carro.sh metas probar puerta mesa columna
   ```
6. Guarda y saca los números (terminal A, todavía en el WiFi `carrito`). Escribe `reporte/figuras/real_*.png` y `real_resumen.txt`:
   ```bash
   ./carro.sh terminar
   ./carro.sh traer
   ./carro.sh restaurar
   python3 evaluar_carro.py --mapa lab3
   ```

**Freno por personas (opcional), en la laptop:** `cd yolo && ./yolo.sh --topic /sensors/camera/color/image_raw/compressed --imgsz 416`

## Si algo falla

| Síntoma | Qué hacer |
|---|---|
| `el LiDAR no cuadra ahí` aunque el carro está en la marca y ORB-SLAM3 dice (0, 0) | Mapa equivocado o partido. Revisa el nombre en `navegar` (pasó el 4-dic con `lab`) |
| `!!!! ORB-SLAM3 SE PERDIÓ Y EMPEZÓ OTRO MAPA` al mapear | Ese mapa no sirve: `terminar` y mapear de nuevo con otro nombre. Gira despacio, viendo muebles, no paredes lisas |
| `EKF esperando`, `ORB perdido` o `El carro no sabe dónde está` | ORB-SLAM3 no se ubica. Lleva el carro a un lugar bien mapeado, viendo hacia donde se vio al mapear |
| `el LiDAR no cuadra` | ORB-SLAM3 se equivocó de lugar y el LiDAR lo frenó. Mueve el carro un poco |
| `SIN RUTA` | La meta está sin explorar o a menos de 25 cm de un obstáculo |
| `SIN RUTA ... lugar inaccesible` | La meta cae sobre un mueble que vio la cámara, una pared virtual o una meta que ya falló (en RViz: capa "Inaccesible") |
| `metas ir`/`probar` no mueve el carro (RViz sí) | Desde el 7-dic `metas` espera, reenvía la meta hasta 3 veces y dice en qué paso se quedó (sin `/nav/odom`, nadie escucha `/goal_pose`, el planner no contesta). Copia ese mensaje; mientras, 2D Goal Pose en RViz |
| `¡OTRO NODO manda velocidad!` | Cierra `mando` |
| No retrocede | Falta `./carro.sh calibrar` |
| Se va al lado contrario | Repite la calibración |
| Se detiene lejos de la meta, frente a una pared | Es el freno del carro: `freno_fabrica` lo deja como el 8-dic (`brake_distance` 0.35: frena a ~23 cm adelante y ~41 cm atrás). El 10-dic se probaron 25 cm por lado y el carro se pegaba a los objetos |

## Qué cambió respecto a Gazebo

| En el carro real | Qué causaba | Corrección |
|---|---|---|
| El LiDAR ve partes del carro (0.18 y 0.23 m) | La reversa salía siempre "bloqueada" y había obstáculos falsos | `lidar.py` las quita |
| La reversa recibe menos fuerza | En la simulación con este efecto: 1 de 8 metas; corregido: 8 de 8 | `reverse_offset`, lo mide `calibrar` |
| Ruedas e IMU sin sincronizar | Giraba de 4 a 16 % de más | `ekf_node.py` usa solo el giroscopio |
| Conserva la última velocidad | Si se cae la WiFi seguiría andando | `vigilante_node.py`, a bordo |
| Los procesos lanzados por SSH ignoran Ctrl+C | El mapa de ORB-SLAM3 no se guardaba | `carro_orbslam.sh` avisa directo al nodo |
| La WiFi es lenta | El mapa pesaba 640 kB por segundo | Se publica solo lo explorado |
| Tope de dirección 0.50 rad | Gazebo usaba 0.512 y 0.498 | `nav.yaml` |
