# Video (máximo 5:00; si se pasa, lo rechazan). Meta: 4:40

La guía pide los mismos elementos que el reporte.

| Tiempo | Parte | Qué se ve | Qué se dice |
|---|---|---|---|
| 0:00–0:20 | Título y resumen | Título, equipo, el carro llegando a una meta | Qué hace el sistema, en dos frases |
| 0:20–0:50 | Introducción | El hall y el carro | Mapear sin marcas e ir a cualquier punto. Un auto no gira en su lugar |
| 0:50–1:20 | Estado del arte | Tabla: ORB-SLAM3, RTAB-Map, Cartographer, Nav2 | La cámara reconoce lugares; el LiDAR mide bien. Usamos los dos |
| 1:20–2:30 | Metodología | Diagrama; `./carro.sh rviz3d` (nube de puntos, keyframes y grafo de ORB-SLAM3, árbol RRT* y ruta); `./carro.sh slam`; `./carro.sh tablero` (cuaterniones y Kalman) | ORB-SLAM3, cuaterniones, filtro de Kalman (prueba χ²), LiDAR como árbitro, RRT*, pure pursuit |
| 2:30–2:50 | Gazebo | Navegación en Gazebo acelerada | 20 de 20 metas, 3.4 cm |
| 2:50–4:10 | **Carro real** | Pantalla y carro a la vez: mapeo acelerado, 3 metas sin cortes, la caja sorpresa, una persona frente al carro con `./carro.sh yolo` (PyTorch) | Los números medidos con cinta |
| 4:10–4:40 | Conclusiones | Tabla de diferencias Gazebo–carro | Qué aprendimos y qué falta |

Graba las metas **sin cortes**, con la pantalla y el carro en cuadro, para que se vea que nadie lo maneja.
Grabar pantalla en Ubuntu: Ctrl+Alt+Mayús+R (inicia y detiene). Abre las vistas (`rviz3d`, `slam`, `tablero`, `yolo`)
después de medir las 20 metas: todas pasan por el WiFi del carro.

# Demo (máximo 20 minutos)

La guía completa, con comandos y qué decir: **guias/SLIDES_PRESENTACION_FINAL.html** (abre sin internet), la versión
impresa `guias/1_GUIA_PRESENTACION_FINAL.pdf` y la hoja para copiar y pegar `guias/COMANDOS_PRESENTACION_FINAL.txt`.

**La víspera:** rama `mapeo-autonomo` instalada con `./carro.sh subir`, ensayo con `navegar lab8` y 3 marcas,
respaldo con `./carro.sh traer`, baterías cargadas.

| Minuto | Qué |
|---|---|
| Antes | Carro en la marca, `./carro.sh navegar lab8`, `rviz`, `freno`, `tablero`; `estado` con ORB OK y LiDAR ≥ 0.7 |
| 0–3 | Explicar el sistema con el diagrama |
| 3–5 | Que vean que sabe dónde está: tablero (cuaterniones, Kalman), `camara`, `slam`, `rviz3d` |
| 5–7 | Una meta conocida: `./carro.sh metas ir m9 --mapa lab8` |
| 7–14 | **Los puntos que pidan los asesores** (2D Goal Pose en RViz, o `./carro.sh metas ir X Y`) |
| 14–16 | Caja sorpresa y persona frente al carro con `./carro.sh yolo` |
| 16–18 | Opcional: el carro mapea solo (`./carro.sh explorar demo1`), solo si funcionó en el ensayo |
| 18–20 | Resultados y preguntas |

**Plan B**
- No se ubica: llevarlo a la marca de inicio y repetir `./carro.sh navegar lab8`.
- Cambiaron muebles (LiDAR < 0.6): usar el mapa nuevo de la víspera (con mando o con `explorar`).
- La meta está pegada a una pared o mueble (SIN RUTA): pedir un punto a 30 cm, en zona blanca.
- Va y viene en una puerta: ENTER en el freno, sacarlo con el mando y mandar la meta otra vez.
