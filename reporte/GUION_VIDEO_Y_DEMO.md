# Video (máximo 5:00; si se pasa, lo rechazan). Meta: 4:40

La guía pide los mismos elementos que el reporte.

| Tiempo | Parte | Qué se ve | Qué se dice |
|---|---|---|---|
| 0:00–0:20 | Título y resumen | Título, equipo, el carro llegando a una meta | Qué hace el sistema, en dos frases |
| 0:20–0:50 | Introducción | El hall y el carro | Mapear sin marcas e ir a cualquier punto. Un auto no gira en su lugar |
| 0:50–1:20 | Estado del arte | Tabla: ORB-SLAM3, RTAB-Map, Cartographer, Nav2 | La cámara reconoce lugares; el LiDAR mide bien. Usamos los dos |
| 1:20–2:30 | Metodología | Diagrama; luego RViz con mapa, árbol RRT* y ruta | ORB-SLAM3, filtro de Kalman, LiDAR como árbitro, RRT*, pure pursuit |
| 2:30–2:50 | Gazebo | Navegación en Gazebo acelerada | 20 de 20 metas, 3.4 cm |
| 2:50–4:10 | **Carro real** | Pantalla y carro a la vez: mapeo acelerado, 3 metas sin cortes, la caja sorpresa | Los números medidos con cinta |
| 4:10–4:40 | Conclusiones | Tabla de diferencias Gazebo–carro | Qué aprendimos, qué falta, uso de IA |

Graba las metas **sin cortes**, con la pantalla y el carro en cuadro, para que se vea que nadie lo maneja.

# Demo (máximo 20 minutos)

**La noche anterior:** batería cargada, mapa `lab3` guardado, copia con `./carro.sh traer`, carga de repuesto.

| Minuto | Qué |
|---|---|
| Antes | Carro en la marca, `./carro.sh navegar lab3`, `./carro.sh rviz`, `estado` con ORB OK y LiDAR ≥ 0.7 |
| 0–3 | Explicar el sistema con el diagrama |
| 3–5 | Una meta conocida, para mostrar que funciona |
| 5–15 | **Las metas que pidan los asesores** (2D Goal Pose en RViz) |
| 15–18 | Caja sorpresa en el camino |
| 18–20 | Resultados y preguntas |

**Plan B**
- No se ubica: llevarlo a la marca de inicio y repetir `./carro.sh navegar lab3`.
- Cambiaron muebles: mapear de nuevo toma unos 10 minutos (`mapear lab4`). Decidirlo antes de empezar.
- La meta está pegada a la pared: explicar el freno de fábrica (70 cm) y pedir un punto cercano.
