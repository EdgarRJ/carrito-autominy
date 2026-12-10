# Contexto del proyecto: exploración, mapeo y navegación autónoma

## 1. Propósito

Evolucionar el carro robótico existente para que pueda explorar un entorno desconocido, construir su mapa sin conducción manual, guardar el resultado y posteriormente navegar hacia destinos seleccionados. Se busca reutilizar el hardware y software existentes, preservando una versión funcional como respaldo.

## 2. Estado actual reportado

El carro ya funciona físicamente. Según la revisión previa de las diapositivas y el procedimiento de laboratorio, dispone de:

- ROS 2, ORB-SLAM3 para SLAM visual, LiDAR y cámara frontal.
- Odometría, giroscopio, fusión sensorial mediante EKF y corrección mediante scan matching.
- Generación de mapas de ocupación.
- Planificación de rutas mediante RRT* y navegación autónoma hacia objetivos.
- Detección y evasión de obstáculos, frenado de seguridad y visualización en RViz.
- Control manual mediante mando PS5 y simulación en Gazebo.
- Dirección mediante ruedas delanteras: no puede girar sobre su propio eje.

Estos elementos fueron descritos en la conversación previa; todavía no se ha inspeccionado el código fuente completo ni validado independientemente su implementación.

### Flujo actual

```text
Mando PS5 -> movimiento -> ORB-SLAM3 + LiDAR + EKF
-> construcción del mapa -> guardado -> selección manual de destino
-> RRT* -> navegación autónoma
```

Comandos reportados:

```bash
./carro.sh mapear lab
./carro.sh terminar
./carro.sh navegar lab
./carro.sh rviz
./carro.sh freno
```

El procedimiento previo describe el guardado de archivos `.pgm`, `.yaml` y `.npz`. Debe verificarse el significado y formato exacto de cada archivo en el código.

## 3. Propuesta técnica

Utilizar Frontier-Based Exploration (exploración basada en fronteras), técnica propuesta por Brian Yamauchi en 1997, junto con RRT* y ORB-SLAM3. La frontera es el límite entre espacio libre conocido y espacio desconocido. El explorador debe elegir metas en espacio libre seguro próximo a dichas fronteras, no directamente en celdas desconocidas.

No se propone reemplazar inicialmente el SLAM ni el planificador. Se propone añadir una capa de decisión y adaptar la navegación para trabajar con un mapa dinámico.

```text
Sensores + SLAM + fusión sensorial
        |
Mapa de ocupación actualizado
        |
Detección y agrupación de fronteras
        |
Selección de meta segura y alcanzable
        |
RRT* + seguimiento de trayectoria
        |
Movimiento y actualización del mapa
        |
¿Quedan fronteras alcanzables?
  Sí -> repetir
  No -> intentar retorno al origen -> guardar mapa -> finalizar
```

El retorno al origen debe ser opcional y depender de que exista una ruta segura. No encontrar fronteras alcanzables no demuestra que todo el entorno esté explorado.

### Alternativas consideradas

| Método | Dificultad orientativa | Calidad esperada |
|---|---:|---|
| Seguimiento de paredes | 3/10 | Media |
| Movimiento aleatorio | 3/10 | Baja |
| Exploración por fronteras | 5/10 | Alta; opción preferida |
| Exploración basada en RRT | 6/10 | Alta |
| Active SLAM | 8/10 | Potencialmente muy alta |
| Aprendizaje por refuerzo | 9/10 | Variable; innecesario inicialmente |

Existen exploradores ROS 2 orientados a Nav2; no se presupone que sean compatibles directamente con el navegador propio.

## 4. Nodo propuesto

Nombre tentativo: `exploracion_autonoma.py`, escrito en Python con ROS 2.

| Función propuesta | Responsabilidad |
|---|---|
| `detectar_fronteras()` | Identificar y agrupar límites libre/desconocido |
| `seleccionar_meta()` | Elegir una meta segura y alcanzable |
| `enviar_meta()` | Enviar objetivo al navegador existente |
| `verificar_llegada()` | Confirmar llegada o fallo |
| `verificar_progreso()` | Detectar nueva área conocida y falta de avance |
| `descartar_meta()` | Evitar insistir en objetivos inaccesibles |
| `verificar_localizacion()` | Supervisar estado del SLAM y posición |
| `regresar_inicio()` | Intentar volver al origen si es seguro |
| `guardar_mapa()` | Reutilizar el mecanismo de persistencia existente |

### Integración sugerida (pendiente de inspección)

- Identificar tópicos, servicios, acciones, mensajes y marcos TF reales; no asumir sus nombres.
- Obtener el mapa de ocupación, pose del robot y estado del navegador.
- Si se utiliza `nav_msgs/OccupancyGrid`, considerar -1 como desconocido, 0 como libre y los valores de ocupación según los umbrales configurados.
- Agrupar fronteras, descartar grupos pequeños y buscar puntos de aproximación en espacio libre con margen para la huella del carro.
- Puntuar metas por ganancia de información, coste de ruta, seguridad y viabilidad cinemática.
- Revalidar metas y rutas al actualizarse el mapa; gestionar cancelación, replanificación y fallos.
- Implementar estados de espera, selección, navegación, recuperación, finalización y parada segura.
- Evitar bucles de metas fallidas mediante exclusión temporal y reintentos limitados.

### Interfaz de usuario propuesta

```bash
# Mapeo manual existente
./carro.sh mapear lab
# NUEVO: exploración autónoma
./carro.sh explorar lab
# Visualización
./carro.sh rviz
# Freno de emergencia
./carro.sh freno
# Navegación posterior
./carro.sh navegar lab
```

`explorar` es un comando propuesto, no implementado. Verificar también la disponibilidad exacta de los comandos existentes.

## 5. Retos y seguridad

### Cinemática

La dirección delantera impide giros sobre el eje. Medir radio mínimo de giro, dimensiones, límites de dirección y capacidad de reversa. Verificar que RRT* y el controlador generen trayectorias ejecutables; si no, adaptar la planificación a restricciones cinemáticas. Evitar metas en pasillos estrechos sin salida viable.

### SLAM visual

La cámara observa hacia adelante. El procedimiento previo recomienda curvas amplias, recorridos de ida y regreso y revisitas a zonas conocidas. Favorecer movimientos suaves, supervisar pérdida de seguimiento y contemplar recuperación o parada. La exploración geométrica por LiDAR no garantiza una localización visual válida.

### Mapa dinámico

El flujo actual separa mapeo y navegación. El reto principal es comprobar si ambos pueden coexistir y si RRT* puede recibir mapas actualizados sin reiniciar ni perder referencias de posición. Revisar TF, sincronización, actualizaciones de ocupación, cambios por cierre de bucle y concurrencia.

### Seguridad física

Se reportó frenado ante obstáculos a menos de 57 cm, pérdida de posición y ausencia de órdenes, además de freno de emergencia. Conservar estas protecciones y verificar su funcionamiento. La velocidad inicial sugerida anteriormente fue 0.12 m/s como máximo de prueba, no como límite validado de seguridad. Ajustarla tras medir distancia de frenado, latencia y condiciones reales. Mantener parada de emergencia independiente, supervisión humana y arbitraje entre mando y explorador. Probar primero en simulación y después en un área física controlada.

## 6. Plan de implementación

| Etapa | Objetivo | Dificultad orientativa |
|---|---|---:|
| V1 | Explorar autónomamente una habitación | 4/10 |
| V2 | Explorar el laboratorio mediante fronteras | 6/10 |
| V3 | Optimizar exploración, retorno y guardado automático | 7/10 |

Trabajar en una rama separada y conservar la versión funcional. Antes de implementar, inspeccionar el repositorio y documentar interfaces reales. Validar primero mapa dinámico y navegación concurrente; después integrar el explorador y finalmente automatizar la persistencia.

### Estimación previa de esfuerzo

| Actividad | Horas |
|---|---:|
| Revisar nodos y tópicos | 1–2 |
| Detección de fronteras | 2–4 |
| Selección automática de metas | 2–3 |
| Adaptación a mapa dinámico | 3–6 |
| Criterios de finalización | 1–2 |
| Pruebas en Gazebo | 2–4 |
| Pruebas físicas | 3–6 |
| Total | 14–27 |

Estimación preliminar, no compromiso. Puede aumentar significativamente si el navegador requiere cambios cinemáticos o arquitectónicos. Dificultad global estimada anteriormente: 5–6/10.

## 7. Hardware

En principio no se requieren compras adicionales: LiDAR, cámara, sensores de odometría, giroscopio y computadora ya están reportados como disponibles. ROS 2, Gazebo y el navegador también están disponibles según el contexto previo. Comprobar carga de CPU, memoria, latencias y frecuencia de actualización con todos los nodos activos.

## 8. Validación e investigación

Comparar mapeo manual y autónomo bajo condiciones equivalentes, con varias repeticiones y criterios de evaluación definidos antes de las pruebas.

| Métrica | Manual | Autónomo |
|---|---|---|
| Tiempo de construcción del mapa | Pendiente | Pendiente |
| Distancia recorrida | Pendiente | Pendiente |
| Porcentaje del área explorada | Pendiente | Pendiente |
| Error de localización | Pendiente | Pendiente |
| Intervenciones humanas | Pendiente | Pendiente |
| Calidad del mapa | Pendiente | Pendiente |
| Precisión de navegación posterior | Pendiente | Pendiente |

Para medir cobertura y error absoluto se necesita una referencia independiente apropiada. Registrar fallos de planificación, pérdida de seguimiento, paradas de seguridad y fronteras inaccesibles. No declarar éxito únicamente porque el explorador se detenga.

Título académico propuesto: **Exploración, mapeo y navegación autónoma de un robot móvil mediante SLAM visual, fusión sensorial y planificación RRT*.**

## 9. Archivos necesarios para continuar

- Script `carro.sh`.
- Código fuente de los nodos ROS 2 y manifiestos de paquetes.
- Implementación de RRT* y controlador de trayectoria.
- Código de generación y guardado del mapa de ocupación.
- Archivos launch y configuraciones YAML.
- Archivos de simulación Gazebo y descripción del robot.
- Versiones de ROS 2, sistema operativo y dependencias.
- Si están disponibles, registros de ejecución, árbol TF y listado de tópicos, servicios y acciones.

Preferentemente compartir el repositorio comprimido, sin contraseñas, tokens ni credenciales.

## 10. Instrucciones para retomar el proyecto con otro asistente

Usar este documento como contexto inicial, no como especificación verificada del repositorio. Inspeccionar el código antes de proponer modificaciones concretas. Identificar archivos e interfaces reales, explicar incompatibilidades, conservar las funciones existentes y presentar un plan incremental con pruebas. No afirmar que un nodo, comando o función propuesta ya existe. No modificar protecciones de seguridad sin justificación y validación. No sustituir ORB-SLAM3 ni RRT* sin demostrar que sea necesario.

## 11. Procedencia y limitaciones

Este documento consolida la conversación previa sobre el proyecto y añade detalles de integración sugeridos para facilitar su continuación. La respuesta anterior hacía referencia a las diapositivas de laboratorio (líneas 44–47 sobre funciones y seguridad, 113–116 sobre recorridos, 163–169 sobre guardado y navegación). El archivo original y el repositorio no se han vuelto a inspeccionar para elaborar este Markdown. Las interfaces, estimaciones y propuestas deben verificarse. No se ha implementado ni probado código nuevo.

Referencia conceptual: Brian Yamauchi, *A Frontier-Based Approach for Autonomous Exploration*, 1997.
