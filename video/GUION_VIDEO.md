# Video final — guion y plan de edición (máximo 5:00)

**Proyecto:** *LiDAR-Verified ORB-SLAM3 and RRT\* Navigation for an Autonomous Ackermann Robotic Car*
**Equipo:** Edgar Alan Rangel Jiménez (Alan) y Sergio Jafet Arizmendi Rojas (Sergio), INAOE
**Entrega:** 14 de diciembre de 2026, junto con el reporte. **Idioma:** español.

Este documento sirve a dos lectores:

- **Alan y Sergio:** leen la Parte 1 (qué grabar y cómo) y el Apéndice A (su texto, para leer en voz alta).
- **Claude, como editor:** lee todo, sobre todo las Partes 2 y 3. Es su especificación de trabajo: el guion
  escena por escena, con qué se arma cada escena, qué hacer si falta una toma y cómo comprobar el resultado.

---

## 0. Reglas duras (no se negocian)

1. **Duración ≤ 4:55.** La guía rechaza automáticamente un video de más de 5:00. Objetivo: entre 4:40 y 4:50.
2. **Tiene los mismos elementos que el reporte**, en este orden y visibles en pantalla con su etiqueta de sección:
   - Título
   - Resumen
   - I. Introducción
   - II. Estado del arte
   - III. Metodología
   - IV. Resultados experimentales
   - V. Conclusiones
3. **Los nombres son los del reporte:**
   - mapas A, B y C;
   - marcas P1–P11;
   - experimentos E1–E6;
   - preguntas Q1–Q4.

   No deben aparecer en pantalla `lab3`, `lab8`, `auto8`, `m7`…`m17` ni fechas. Si una terminal o una ventana los
   muestra, se recorta o se difumina.
4. **Ningún número que no esté en el reporte** (ver la lista de la Parte 4). Si una toma se acelera, lleva la
   etiqueta `×4`, `×8`, etc.
5. **Herramientas que pide la guía y que deben verse o escucharse:**
   - ROS 2
   - ORB-SLAM3
   - PyTorch (YOLO)
   - cuaterniones
   - filtro de Kalman (y su suavizado)
   - métricas cuantitativas
   - figuras

   El guion ya las incluye; no hay que quitarlas al recortar.

---

# PARTE 1 — Lo que Alan y Sergio entregan

## 1.1 Carpetas y nombres de archivo

Todo va en `video/material/`, una carpeta por tipo. Los nombres exactos son los que usa Claude para encontrar cada cosa.

```
video/material/
  camara/    C1.mp4  C2.mp4  C3.mp4  C4.mp4             ← ustedes hablando a cámara
  voz/       A02.m4a A03.m4a … S06.m4a                   ← voz en off, un archivo por línea
  tomas/     T01_a.mp4  T01_b.mp4  T02_a.mp4 …           ← el carro (celular)
  pantalla/  P01_a.mp4  P02_a.mp4 …                      ← grabaciones de pantalla de la laptop
  musica/    fondo.mp3                                   ← opcional, música libre de derechos
  notas.txt                                              ← opcional: "en A08 dije 'sitio' en vez de 'lugar'", "T06_b es la mejor", etc.
```

- Varios intentos de una misma toma se nombran `_a`, `_b`, `_c`. Para la voz entreguen **solo la mejor toma**
  de cada línea.
- `.mov`, `.wav` u otros formatos también sirven; Claude los convierte.
- **No suban `material/` a git:** pesa mucho y ya está en `.gitignore`.

## 1.2 Cómo grabar (5 minutos de lectura que ahorran una hora)

**Celular**
- Siempre en **horizontal**, 1080p a 30 fps (4K también sirve).
- Fijen exposición y enfoque: dejen el dedo presionado sobre la pantalla.
- Limpien la lente.

**A cámara (C1–C4)**
- Celular en tripié o sobre libros, a la altura de los ojos y a 1–1.5 m.
- Encuadre del pecho hacia arriba, ligeramente a un lado del centro.
- La luz de frente, nunca una ventana detrás.
- De fondo, el laboratorio con el carro visible.
- Apaguen el aire acondicionado si hace ruido.
- Un clip por línea: 2 s de silencio, hablan, 2 s de silencio. Si se equivocan, corten y repitan; entreguen el bueno.

**Voz en off (A02–A09, S02–S06)**
- Grábenla con la app de grabadora del celular, a 15–20 cm de la boca y un poco de lado para que no "truenen"
  las *p*.
- Háganlo en un cuarto con muebles, ropa o cortinas (eco bajo), no en el pasillo.
- Cada persona graba todas sus líneas en el mismo lugar y con el mismo celular.
- 1 s de silencio antes y después.
- Lean con calma, a unas 150 palabras por minuto. Los números se dicen como están escritos ("tres punto cuatro
  centímetros").
- Los `…` del texto son pausas cortas.
- **Ensayo con cronómetro, antes de grabar.** Lean todo el Apéndice A seguido, sin pausas entre líneas:
  - **4:00 o menos:** perfecto;
  - **más de 4:10:** lean un poco más rápido o recorten palabras sueltas, porque el video no cabría en 4:55.

  Anoten en `notas.txt` lo que cambien.

**Grabar la pantalla de la laptop (P01–P08)**
- Usen la grabadora de Ubuntu (tecla `Impr` → modo video) o este comando (se detiene con `q`):
  ```bash
  ffmpeg -f x11grab -framerate 30 -video_size $(xdpyinfo | awk '/dimensions/{print $2}') -i $DISPLAY \
         -c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p P01_a.mp4
  ```
  Si sale negro (sesión Wayland), usen la grabadora de Ubuntu u OBS.
- Que **RViz ocupe toda la pantalla**.
- Que no se vean terminales con `lab8` ni otros nombres internos. Si se ven, no pasa nada: Claude recorta.

## 1.3 Lista de tomas

**Prioridad:** ★ obligatoria, ◆ muy recomendable, ○ opcional (si falta, Claude usa su alternativa animada).

**Antes de empezar**
- Navegación sobre el **mapa B**: `./carro.sh navegar lab8` y `./carro.sh rviz`. Cierren `mando` antes.
- El explorador usa un **nombre nuevo**, `./carro.sh explorar video`, para no pisar ningún mapa.

### A cámara (hablan ustedes)
| ID | Prioridad | Quién | Qué | Texto |
|---|---|---|---|---|
| C1 | ★ | Alan y Sergio juntos | Plano de dos, de pie junto al carro. Habla Alan y Sergio está a cuadro. | A01 |
| C2 | ★ | Sergio | Plano medio. Mismo lugar, otro ángulo. | S01 |
| C3 | ★ | Sergio | Mismo encuadre que C2. | S07 |
| C4 | ★ | Alan | Plano medio, mismo fondo. | A10 |

### El carro (celular)
| ID | Prioridad | Qué grabar | Duración |
|---|---|---|---|
| T01 | ★ | **Toma principal.** El carro va solo a una meta lejana. Celular a ras de piso (~30 cm), con el carro acercándose y pasando junto a la cámara. Nadie con el control a cuadro. 2–3 intentos. | 15 s c/u |
| T02 | ★ | Detalles del carro: cámara D435 de frente, LiDAR girando (arriba), la NUC y una vuelta lenta de 360° alrededor del carro. | 4 s c/detalle |
| T03 | ○ | Maniobra de tres puntos: una meta detrás del carro, grabada desde arriba (de pie, celular hacia abajo). | 10–15 s |
| T04 | ★ | Vista lateral a ras de piso: el LiDAR junto a una silla o mesa, para que se vea que el láser pasa a ~20 cm y solo "toca" las patas. Si pueden, una cinta métrica vertical junto al LiDAR. Toma fija y luego un acercamiento lento. | 8 s |
| T05 | ★ | Mapeo con el control PS5: por encima del hombro de quien maneja, con el carro a cuadro. | 10 s |
| T06 | ★ | **Demo central, grabada junto con P01.** Una persona elige una meta en RViz y el carro va solo. Para sincronizar: al empezar, apunten el celular 3 s a la pantalla de la laptop mientras hacen el clic en *2D Goal Pose* y luego sigan al carro hasta que se detenga. 3 metas: una lejana, una en otra zona de la sala y una **detrás** del carro (se ve la maniobra). | 30–60 s c/meta |
| T07 | ★ | **Robot secuestrado, junto con P02.** Levanten el carro, llévenlo 2–3 m a otro lugar y déjenlo. En RViz se ve que se vuelve a ubicar. | 15–20 s |
| T08 | ★ | Marca en el piso: un acercamiento a un trozo de cinta y luego el carro deteniéndose encima, de preferencia desde arriba. Para lograrlo: `./carro.sh metas guardar video1` con el carro sobre la cinta, lo alejan y `./carro.sh metas ir video1`. | 10 s |
| T09 | ○ | **Explorador, junto con P03.** `./carro.sh explorar video`: 30 s del carro yendo a una frontera. P03 graba el mapa creciendo durante toda la corrida (Claude la acelera). | 30 s + corrida |
| T10 | ○ | Paro por persona: con `./carro.sh yolo` corriendo, alguien se cruza frente al carro mientras navega y el carro se detiene. | 8 s |

### Pantalla de la laptop
| ID | Prioridad | Qué grabar | Comando | Duración |
|---|---|---|---|---|
| P01 | ★ | RViz durante T06: mapa B, capa de inaccesibles, el clic en *2D Goal Pose* y la ruta planeada. | `./carro.sh rviz` | toda T06 |
| P02 | ★ | RViz durante T07: la pose se pierde y regresa al lugar correcto. | `./carro.sh rviz` | toda T07 |
| P03 | ○ | RViz durante el explorador: el mapa se construye solo. | `./carro.sh rviz` | toda T09 |
| P04 | ◆ | Ventana de YOLO detectando sillas, mesas y una persona. | `./carro.sh yolo` | 10 s |
| P05 | ◆ | Lo que ve ORB-SLAM3 (puntos que sigue) con el carro en movimiento. | `./carro.sh slam` | 10 s |
| P06 | ◆ | Tablero en vivo: cuaterniones, filtro de Kalman y LiDAR. | `./carro.sh tablero` | 8 s |
| P07 | ◆ | Vista 3D de ORB-SLAM3 (nube de puntos y keyframes), girándola lento con el mouse. | `./carro.sh rviz3d` | 10 s |
| P08 | ○ | Gazebo con el carro navegando en la simulación (en esta PC). | `simulacion/sim.sh navegar` | 10 s |

**Mínimo indispensable si se acaba el tiempo:** C1–C4, todas las voces, T01, T02, T04, T05, T06 con P01,
T07 con P02 y T08. Todo lo demás tiene alternativa.

---

# PARTE 2 — Guion escena por escena

Duraciones estimadas a 2.5 palabras por segundo. Claude las ajusta a la duración real de cada voz (ver 3.5).

**Leyenda**
- **Sección:** etiqueta fija en la esquina superior izquierda.
- **Visual:** qué se ve.
- **Voz:** quién habla y el texto exacto.
- **En pantalla:** textos sobrepuestos.
- **Si falta:** alternativa.

| # | Tiempo | Dur. | Sección | Quién |
|---|---|---|---|---|
| ESC01 | 0:00 | 8 s | — | (sin voz) |
| ESC02 | 0:08 | 6 s | Título | (sin voz) |
| ESC03 | 0:14 | 19 s | Resumen | Alan a cámara |
| ESC04 | 0:33 | 22 s | I. Introducción | Sergio a cámara + tomas |
| ESC05 | 0:55 | 16 s | II. Estado del arte | Alan en off |
| ESC06 | 1:11 | 14 s | III. Metodología · arquitectura | Alan en off |
| ESC07 | 1:25 | 21 s | III. Metodología · localización | Sergio en off |
| ESC08 | 1:46 | 18 s | III. Metodología · mapa | Alan en off |
| ESC09 | 2:04 | 15 s | III. Metodología · planeación y control | Sergio en off |
| ESC10 | 2:19 | 10 s | III. Metodología · exploración | Alan en off |
| ESC11 | 2:29 | 9 s | IV. Resultados · diseño | Sergio en off |
| ESC12 | 2:38 | 15 s | IV. Resultados · E1 simulación | Alan en off |
| ESC13 | 2:53 | 12 s | IV. Resultados · E2 del simulador al carro | Sergio en off |
| ESC14 | 3:05 | 12 s | IV. Resultados · E3 mapeo | Alan en off |
| ESC15 | 3:17 | 21 s | IV. Resultados · E4 metas elegidas por una persona | demo + Alan en off |
| ESC16 | 3:38 | 27 s | IV. Resultados · E5 precisión | Sergio en off |
| ESC17 | 4:05 | 14 s | IV. Resultados · E6 mapeo sin conductor | Alan en off |
| ESC18 | 4:19 | 19 s | V. Conclusiones | Sergio y Alan a cámara |
| ESC19 | 4:38 | 6 s | — | (sin voz) |
| | **4:44** | | | |

---

### ESC01 · Apertura (0:00–0:08) · sin voz
- **Visual:** T01, el carro avanzando solo hacia la cámara a ras de piso. Corte a negro justo cuando pasa junto a la lente.
- **Audio:** sonido ambiente del carro (motor, servo); la música entra suave en el segundo 2.
- **En pantalla:** al centro abajo, con fundido, "Nadie maneja este auto." (0:01–0:04) y luego "Sin balizas ni
  marcas artificiales." (0:04–0:07).
- **Transición:** corte a negro y luego al título.
- **Si falta T01:** la mejor parte de T06, o P07 (vista 3D de ORB-SLAM3) girando.

### ESC02 · Título (0:08–0:14) · sin voz
- **Visual:** tarjeta de título con fondo claro y, a la derecha y difuminada, una imagen fija de T02 (el carro).
- **En pantalla:**
  - **LiDAR-Verified ORB-SLAM3 and RRT\* Navigation for an Autonomous Ackermann Robotic Car**
  - *Navegación autónoma de un auto robótico con ORB-SLAM3 verificado por LiDAR y RRT\**
  - Edgar Alan Rangel Jiménez · Sergio Jafet Arizmendi Rojas
  - Instituto Nacional de Astrofísica, Óptica y Electrónica (INAOE) · Proyecto final
- **Transición:** fundido de 0.4 s.

### ESC03 · Resumen (0:14–0:33) · Alan a cámara (C1)
- **Visual:** C1, Alan y Sergio juntos. A partir de "La idea central", inserto de 3 s de P07 (nube 3D) con la voz de Alan encima.
- **Voz (A01, Alan):**
  > Hola, somos Alan Rangel y Sergio Arizmendi. Nuestro auto robótico hace el mapa del Laboratorio de Robótica sin balizas ni marcas, y después navega solo hasta el punto que le indiquemos. Para ubicarse usa la cámara con ORB-SLAM3, y el LiDAR revisa que esa posición tenga sentido.
- **En pantalla:** cintillo inferior con dos nombres al decirlos ("Edgar Alan Rangel Jiménez" a la izquierda y
  "Sergio Jafet Arizmendi Rojas" a la derecha). Al final, "cámara propone · LiDAR verifica" en dos colores (azul y
  negro).
- **Si falta C1:** voz de A01 en off sobre T02 (detalles del carro).

### ESC04 · I. Introducción (0:33–0:55) · Sergio a cámara (C2) + tomas
- **Visual:**
  - C2 los primeros 6 s.
  - Con "radio mínimo", T03 (maniobra de tres puntos) con un arco dibujado de radio 0.47 m.
  - Con "el SLAM visual puede ubicarse en un lugar equivocado", animación AN3-mini: un punto rosa salta lejos y
    el carro "cree" estar ahí.
  - Regreso a C2 para cerrar.
- **Voz (S01, Sergio):**
  > Para navegar, el auto necesita saber dónde está y por dónde puede pasar. Además, no gira en su lugar; su radio mínimo de giro es de 47 centímetros. Y si el SLAM visual se ubica en un lugar equivocado, el auto sigue avanzando con esa posición equivocada.
- **En pantalla:** tres viñetas que entran una a una con la voz: "¿Dónde estoy?", "¿Dónde están los obstáculos?",
  "¿Por dónde voy?". Luego "radio mínimo 0.47 m".
- **Si falta T03:** animación del auto Ackermann dibujando su arco mínimo (rectángulo y arco, matplotlib).

### ESC05 · II. Estado del arte (0:55–1:11) · Alan en off (A02)
- **Visual:** animación AN0 con cuatro tarjetas que aparecen en orden con la voz:
  - SLAM visual: ORB-SLAM3, RTAB-Map;
  - SLAM con LiDAR: GMapping, Hector, Cartographer;
  - Fusión: EKF, robot_localization;
  - Planeación y control: RRT\*, Hybrid A\*, Nav2, pure pursuit.

  Al final se resaltan en azul ORB-SLAM3, EKF y RRT\* y una línea las une con "LiDAR", con la etiqueta
  "nuestra combinación". Debajo, pequeño: "Exploración por fronteras (Yamauchi) · YOLO".
- **Voz (A02, Alan):**
  > Revisamos SLAM visual, como ORB-SLAM3, SLAM con LiDAR, como Cartographer, la fusión con filtros de Kalman y planeadores como RRT\* y Nav2. El LiDAR mide bien la geometría y la cámara reconoce mejor los lugares, así que usamos los dos.
- **En pantalla:** cita discreta en cada tarjeta, como en el reporte (por ejemplo "[2] Campos et al., 2021").

### ESC06 · III. Metodología: arquitectura (1:11–1:25) · Alan en off (A03)
- **Visual:**
  - Animación AN1: el diagrama de la Fig. 1 del reporte, redibujado. Los bloques aparecen en el orden de la voz:
    cámara → ORB-SLAM3 → EKF y árbitro LiDAR → rejilla y capa de inaccesibles → RRT\* → pure pursuit → motor.
  - Las flechas se dibujan.
  - La línea punteada cámara→capa aparece al decir YOLO.
- **Voz (A03, Alan):**
  > Todo corre en ROS 2. La computadora del auto ejecuta el SLAM, el filtro, el mapa, el planeador y el control. La laptop solo muestra RViz y corre un detector YOLO en PyTorch.
- **En pantalla:** chips "ROS 2 Humble", "Intel NUC a bordo" y "Laptop: RViz + YOLO11 (PyTorch)".
- **Si falta algo:** no depende de tomas.

### ESC07 · III. Metodología: localización (1:25–1:46) · Sergio en off (S02)
- **Visual:**
  1. P05, los puntos de ORB-SLAM3 (3 s).
  2. Tarjeta del cuaternión con la ecuación del reporte, θ = atan2(2(q_w q_z + q_x q_y), 1 − 2(q_y² + q_z²)), y una
     flecha del auto que gira (4 s).
  3. AN2, datos reales: posición de ORB-SLAM3 (puntos rosas, 15 por segundo, con ruido) contra el filtro (línea
     azul, 100 Hz, suave) en una ventana de 3 s del recorrido 4 (5 s).
  4. AN3-concepto: el puntaje del LiDAR. Los puntos del escaneo caen sobre las paredes del mapa cuando la pose es
     correcta (verde) y fuera de ellas cuando no (rojo), con "S(z) > S(x) + 0.05 → se acepta el salto" (6 s).
  5. Si existe, P06 (tablero) en un recuadro durante el paso 2.
- **Voz (S02, Sergio):**
  > ORB-SLAM3 da la pose de la cámara como cuaternión, y de ahí sacamos el rumbo. Un filtro de Kalman la combina con las ruedas y el giroscopio y publica a 100 hertz. Cuando ORB-SLAM3 salta a otra posición, el LiDAR compara las dos poses contra el mapa y solo acepta el salto si con la nueva el escaneo coincide mejor con las paredes.
- **En pantalla:** "EKF · 100 Hz" contra "ORB-SLAM3 · 15 Hz"; "compuerta χ² = 16.27".
- **Si falta P05:** P07; si faltan las dos, se alarga el paso 2.

### ESC08 · III. Metodología: mapa (1:46–2:04) · Alan en off (A04)
- **Visual:**
  1. P01 recortado al mapa (rejilla) con un acercamiento lento (4 s).
  2. T04, el LiDAR a 20 cm junto a la silla, con una línea roja horizontal sobrepuesta que marca el plano del láser (5 s).
  3. P04, YOLO detectando sillas (4 s).
  4. P01 con la capa de inaccesibles resaltada (5 s).
- **Voz (A04, Alan):**
  > El mapa es una rejilla de 5 centímetros. El LiDAR solo ve a unos 20 centímetros del piso, así que de una mesa únicamente detecta las patas. Por eso agregamos una capa que marca como inaccesible lo que ven la cámara de profundidad y YOLO.
- **En pantalla:** "rejilla de 5 cm", "plano del LiDAR ≈ 20 cm", "YOLO11 · 14 clases de muebles", "capa de
  inaccesibles".
- **Si falta T04:** esquema lateral animado (mesa con patas, plano rojo a 20 cm, el LiDAR que solo toca las patas).
  **Si falta P04:** imagen fija de `reporte/figuras/real_lab8.png` con acercamiento.

### ESC09 · III. Metodología: planeación y control (2:04–2:19) · Sergio en off (S03)
- **Visual:**
  1. P01, la ruta planeada al momento del clic, con arcos visibles (5 s).
  2. T06, el carro siguiendo la ruta (5 s).
  3. T10, una persona se cruza y el carro se detiene (4 s).
- **Voz (S03, Sergio):**
  > RRT\* planea rutas con curvas que el auto puede seguir, y donde ya pasó al mapear, reutiliza ese camino. Pure pursuit sigue la ruta, y el auto se detiene si hay un obstáculo o una persona enfrente, o si pierde su pose.
- **En pantalla:** "RRT\* + arcos de 0.6 m", "ruta aprendida del mapeo", "pure pursuit", "paro: obstáculo ·
  persona · pose perdida".
- **Si falta T10:** P04 (YOLO con una persona) y la etiqueta "paro por persona: 0.10 s".

### ESC10 · III. Metodología: exploración (2:19–2:29) · Alan en off (A05)
- **Visual:**
  - P03 acelerado ×8 (el mapa crece) o, si falta, AN7: trayectoria del mapa C dibujándose sobre el mapa.
  - Fórmula sobrepuesta: J = min(ℓ, 3 m) − d − |Δθ|/π.
- **Voz (A05, Alan):**
  > También hicimos un explorador por fronteras, que arma el mapa sin conductor. Va eligiendo metas en el límite entre lo que ya conoce y lo que no, hasta que no quedan zonas por explorar.
- **En pantalla:** "frontera = libre junto a desconocido"; la etiqueta "×8" si se aceleró.

### ESC11 · IV. Resultados: diseño experimental (2:29–2:38) · Sergio en off (S04)
- **Visual:** tabla animada (versión simple de la Tabla II del reporte). Las cuatro preguntas aparecen con la voz y
  luego, debajo, E1–E6 con una flecha a la pregunta que responden.
- **Voz (S04, Sergio):**
  > Para evaluarlo hicimos seis experimentos. Revisamos si la localización es confiable, si llega a las metas que le pedimos, con qué precisión llega y si puede mapear sin conductor.
- **En pantalla:**
  - Q1 localización · Q2 metas elegidas por una persona · Q3 precisión · Q4 mapeo sin conductor.
  - E1 Gazebo · E2 del simulador al carro · E3 mapeo · E4 metas en RViz · E5 marcas P1–P11 · E6 explorador.

### ESC12 · E1, simulación con verdad de terreno (2:38–2:53) · Alan en off (A06)
- **Visual:**
  1. P08, Gazebo (3 s).
  2. `reporte/figuras/sim_navigation.png` con acercamiento lento a la gráfica de error, donde se ven los picos de ORB-SLAM3 (6 s).
  3. `reporte/figuras/sim_jumps.png` (5 s).
- **Voz (A06, Alan):**
  > En Gazebo, donde conocemos la posición real, llegó a 20 de 20 metas con 3.4 centímetros de error. ORB-SLAM3 llegó a equivocarse hasta por 4.7 metros, y el filtro se mantuvo dentro de 12 centímetros.
- **En pantalla:** contadores grandes "20/20 metas", "3.4 cm" y luego "ORB-SLAM3: 4.7 m → filtro: 12.4 cm".
- **Si falta P08:** se empieza directo con la figura.

### ESC13 · E2, del simulador al carro real (2:53–3:05) · Sergio en off (S05)
- **Visual:** T02 (detalles del carro) de fondo, oscurecido. Encima, la lista de las 9 diferencias de la Tabla V
  del reporte, que sube como créditos rápidos. Se resaltan dos: "giroscopio contado dos veces → giros 4–16 % de más"
  y "reversa débil: +51 adelante, −9 atrás".
- **Voz (S05, Sergio):**
  > En el auto real encontramos nueve diferencias con la simulación; por ejemplo, el giroscopio se contaba dos veces y la reversa era débil. Corregimos cada una.
- **En pantalla:** "9 diferencias · 9 soluciones".

### ESC14 · E3, mapeo con el control (3:05–3:17) · Alan en off (A07)
- **Visual:**
  1. T05, mapeo con el control PS5 (4 s).
  2. AN5, datos reales del mapa A: sobre el mapa se dibujan a la par la odometría de las ruedas (naranja) y el
     filtro (azul); una línea punteada une las dos estimaciones (8 s).
- **Voz (A07, Alan):**
  > Mapeamos la sala con el control en poco más de dos minutos. Con solo la odometría de las ruedas, la posición llega a separarse 6.5 metros de la del filtro.
- **En pantalla:** "mapa A · 143 s · 82.4 m² libres"; "odometría sola: se separa hasta 6.5 m".
- **Si falta T05:** se empieza con AN5.

### ESC15 · E4, metas elegidas por una persona (3:17–3:38) · demo + Alan en off (A08)
Es la escena más importante: es exactamente lo que piden los asesores.

- **Visual:**
  1. 5 s sin voz: **pantalla dividida**, P01 a la izquierda (el clic en *2D Goal Pose* y la ruta) y T06 a la
     derecha (el carro arranca). Se oye el carro.
  2. Con la voz, sigue la pantalla dividida, acelerada ×2 si hace falta, hasta que el carro se detiene en la meta.
     Si se ve la maniobra (la meta detrás del carro), úsenla.
  3. Con "Si lo cargamos", T07 (lo levantan y lo mueven) en pantalla dividida con P02 (la pose se recupera).
- **Voz (A08, Alan), entra en el segundo 5 de la escena:**
  > Después elegimos metas en RViz mientras el auto estaba corriendo, y llegó a las cuatro. También lo levantamos y lo cambiamos de lugar, y se volvió a ubicar sin reiniciar.
- **En pantalla:** "meta elegida en tiempo de ejecución"; contador "4/4 metas"; "robot secuestrado → se relocaliza";
  "×2" si se aceleró.
- **Si falta P01:** T06 a pantalla completa. **Si falta T06:** P01 a pantalla completa y `real_map.png` con las 4 metas.

### ESC16 · E5, precisión en marcas (3:38–4:05) · Sergio en off (S06)
- **Visual:**
  1. T08, acercamiento a la cinta y el carro deteniéndose encima (4 s).
  2. AN6, datos reales: el recorrido 4 sobre el mapa B, acelerado ×4. Las marcas P1–P11 se encienden en verde al
     llegar y un contador sube "1/11 … 11/11" (8 s).
  3. `reporte/figuras/real_errors.png` a pantalla completa: primero las barras, luego un acercamiento a la dispersión
     de la derecha, con una flecha hacia arriba y "se pasa ~4 cm" (10 s).
  4. Tarjeta final con los números (5 s).
- **Voz (S06, Sergio):**
  > Para medir la precisión pegamos 11 marcas de cinta en el piso, que el auto no detecta. Con la configuración final llegó a las 11 sin detenerse. En 31 llegadas, el error medio fue de 5.2 centímetros, con un intervalo de confianza de 3.9 a 6.6. La mayor parte es que se pasa unos 4 centímetros de la marca, y eso se puede compensar.
- **En pantalla:**
  - "la cinta solo sirve para evaluar";
  - "recorrido 4: 11/11 · 0 paros · 7.8 s por marca";
  - tarjeta: "error medio 5.2 cm (IC95 3.9–6.6) · sesgo +4.2 cm · desviación 1.2 / 1.9 cm".

### ESC17 · E6, mapeo sin conductor y el árbitro (4:05–4:19) · Alan en off (A09)
- **Visual:**
  1. T09 (2 s) o AN7, la trayectoria del explorador sobre el mapa C (4 s).
  2. AN3, datos reales: sobre el mapa C, el filtro (azul) se queda quieto mientras ORB-SLAM3 (rosa) salta a 4.8 m.
     Cada pose rechazada parpadea con una ✕ y un contador sube hasta 1167 (8 s).
- **Voz (A09, Alan):**
  > El explorador mapeó la sala en 9 minutos. Al final, alguien giró el auto a mano, ORB-SLAM3 se perdió y lo ubicó a 4.8 metros de donde estaba. El LiDAR rechazó ese salto.
- **En pantalla:** "mapa C · 9 min · 94.5 m² libres · sin conductor"; "ORB-SLAM3: salto de 4.8 m · 1167 poses
  rechazadas · puntaje LiDAR 0.96".

### ESC18 · V. Conclusiones (4:19–4:38) · Sergio (C3) y Alan (C4) a cámara
- **Visual:** C3 y luego C4. A la derecha, sobre el video, aparece una lista de verificación con las respuestas:
  - ✓ Q1 · el LiDAR rechaza saltos de 4.7 m (simulación) y 4.8 m (real)
  - ✓ Q2 · 20/20 metas en simulación · 4/4 en el auto real
  - ✓ Q3 · 5.2 cm (IC95 3.9–6.6) · desviación 1.2 / 1.9 cm
  - ✓ Q4 · mapa de la sala en 9 min sin conductor
- **Voz (S07, Sergio):**
  > El auto llega a puntos del mapa con unos 5 centímetros de error, y la localización es confiable porque el LiDAR puede rechazar lo que dice la cámara.
- **Voz (A10, Alan):**
  > Nos falta controlar la orientación final y medir con una referencia externa. Gracias.
- **En pantalla:** durante A10, "Trabajo futuro: orientación final · referencia externa (captura de movimiento)".

### ESC19 · Cierre (4:38–4:44) · sin voz
- **Visual:** tarjeta final: nombres, INAOE, el título y "ROS 2 · ORB-SLAM3 · EKF · RRT\* · PyTorch". De fondo, la
  última toma de T01 difuminada.
- **Audio:** la música termina con un fundido de 1.5 s.

---

# PARTE 3 — Instrucciones de edición (prompt para Claude)

> **Tu papel:** eres el editor del video final. Con el material de `video/material/` y los datos del
> repositorio, produce un video de **≤ 4:55** que siga la Parte 2. Trabaja en `video/build/` (intermedios) y entrega
> en `video/salida/`. No inventes números ni resultados: todo sale del reporte (`reporte/reporte.tex`) y de la
> Parte 4. Si falta algo obligatorio (★), usa la alternativa de la escena y anótalo en el informe. Pregunta al
> equipo solo si faltan C1–C4 o alguna voz.

## 3.0 Estilo dinámico (tipo TikTok) — entorno instalado y probado el 13-dic
El equipo pidió un video **dinámico y llamativo**, sin perder los 7 elementos del reporte ni el tope de 4:55, en
**16:9 a 1920×1080** (se proyecta ante el jurado). Ritmo: cortes cada 2–4 s, gancho en los primeros 3 s, subtítulos
animados palabra por palabra, zooms de golpe, contadores animados para los números, efectos de sonido en cada
transición y cortes al ritmo de la música. Las herramientas de 3.1 siguen sirviendo para preparar el material
(recortar, estabilizar, normalizar audio, armado final).

| Herramienta | Dónde | Cómo se usa |
|---|---|---|
| **Remotion 4.0.549** (React; renderiza con su propio Chrome) | `video/remotion/` | Composiciones en `src/`; `npx remotion studio` para previsualizar; `npx remotion render src/index.ts <Id> ../build/<id>.mp4`. `src/Prueba.tsx` es un ejemplo funcional (título con rebote, contador y subtítulo karaoke). Paquetes: `@remotion/captions`, `transitions`, `media-utils`, `shapes`, `paths`, `noise`, `motion-blur`, `layout-utils`. Los videos que use deben ir en `remotion/public/` (sirve un enlace simbólico a `../material`). |
| **Subtítulos por palabra** (Whisper large-v3 en la RTX 5090) | `video/herramientas/transcribir.py` | Desde `video/`: `env -u PYTHONPATH .venv/bin/python herramientas/transcribir.py material/voz/*.m4a` → `build/subs/<voz>.json` en formato `Caption` de `@remotion/captions` (usa `createTikTokStyleCaptions`). Corrige a mano los términos técnicos mal transcritos. |
| **Ritmo de la música** (librosa) | `video/herramientas/ritmo.py` | `env -u PYTHONPATH .venv/bin/python herramientas/ritmo.py material/musica/fondo.mp3` → `build/ritmo_fondo.json` (bpm, golpes y acentos fuertes, en s). Corta en los acentos. |
| **Efectos de sonido propios** (sin derechos de terceros) | `video/sfx/*.wav` | `whoosh`, `whoosh_salida`, `pop`, `click`, `impacto`, `riser`, `ding`, `tick`. Regenerar: `herramientas/sfx.py`. Mezclarlos a −12…−18 dB bajo la voz. |
| **Fuentes** | `remotion/public/fonts/` (y en el sistema) | **Anton** o **Bebas Neue** para títulos y números grandes; **Montserrat** 800–900 para subtítulos; **Inter** para textos chicos. Contorno de subtítulos: `WebkitTextStroke` + `paintOrder: "stroke fill"` (sin esto la fuente variable muestra marcas dentro de las letras). |
| **Codificación por GPU** | ffmpeg | `-c:v h264_nvenc -preset p7 -cq 19` para intermedios rápidos; el archivo final con `libx264 -crf 18`. |

**Edición ya armada (13-dic).** El video completo está en `remotion/src/` (`guion.ts` = línea de tiempo y textos de voz,
`escenas.tsx` = ESC01–ESC19, `Video.tsx` = ensamble, subtítulos, música y efectos). Material preparado en `remotion/public/`:
`clips/` (V1–V7 recodificados; `V4p` = pantalla de la laptop recortada para que no se vean la fecha ni las pestañas),
`fotos/`, `figs/` (figuras del reporte), `datos/` (mapas y trayectorias reales, de `herramientas/datos_video.py`),
`audio/musica.wav` (música propia, de `herramientas/musica.py`) y `sfx/`.
- **Voces y tomas (llegaron el 13-dic, sin renombrar).** `herramientas/tomas.py` asigna cada grabación de
  `material/voz/` a su ID (identificadas con Whisper contra el guion) y corta las 4 tomas de `material/tomas/`
  (A01, S01, S07, A10; vienen en espejo y se voltean): deja la voz en `build/voz/` y el video en
  `remotion/public/clips/C1–C4.mp4`, con 0.4 s de video antes de la voz para que queden sincronizados. Después,
  `env -u PYTHONPATH .venv/bin/python herramientas/voces.py` limpia y transcribe cada voz (`remotion/src/voces.json`).
  Los subtítulos usan lo que se dijo en la grabación (en `guion.ts`), no el texto original del guion.
- **Cortes elegidos:** A01 sin el "¡Vamos!" final; A10 es el último intento de la toma (los anteriores tienen arranques
  en falso), y el clip termina antes de que Alan estire la mano al teléfono.
- **Render final:** `cd remotion && npx remotion render src/index.ts Video ../build/render.mp4 --codec=h264 --crf=18
  --pixel-format=yuv420p --audio-bitrate=192k`; luego `loudnorm=I=-16:TP=-2` con ffmpeg a `salida/video_final.mp4`.

Siempre ejecuta Python de `.venv` con `env -u PYTHONPATH` (el entorno de ROS agrega rutas que no son de este proyecto).

## 3.1 Herramientas disponibles (verificadas en esta PC el 13-dic)
- **ffmpeg 6.1** con `xfade`, `drawtext`, `zoompan`, `loudnorm`, `afftdn` y `vidstabdetect`/`vidstabtransform`;
  también `ffprobe`.
- **`/usr/bin/python3`** con matplotlib 3.6, numpy y PIL 10.2. **No** uses el python3 de conda: no trae matplotlib.
  No hay moviepy; no hace falta.
- **Fuentes:** **Lato** (títulos y textos) y **DejaVu Sans Mono** (números y código).
- **Gráficos de texto y tarjetas:** genéralos como PNG con PIL o matplotlib y súbelos con `overlay`. Se ven mejor que
  `drawtext`.

## 3.2 Estilo
- **Formato:** 1920×1080, 30 fps.
- **Fondo de tarjetas:** `#F7F7F5`. Texto `#1A1A1A`.
- **Colores** (los mismos de las figuras del reporte):

  | Uso | Color |
  |---|---|
  | Filtro | azul `#0072B2` |
  | Odometría | naranja `#E69F00` |
  | ORB-SLAM3 | rosa `#CC79A7` |
  | Marcas y alertas | bermellón `#D55E00` |
  | Correcto (✓) | verde `#009E73` |
  | LiDAR | negro |

- **Etiqueta de sección:** arriba a la izquierda, siempre visible salvo en ESC01, ESC02 y ESC19. Rectángulo
  redondeado blanco al 85 %, texto Lato Bold 28 px, por ejemplo "III. Metodología · localización".
- **Cintillos y textos sobrepuestos:** Lato 36–44 px, caja semitransparente oscura (`#000` al 55 %) con texto blanco
  y margen de 60 px a los bordes. Entran con un deslizamiento de 0.3 s.
- **Números grandes:** DejaVu Sans Mono Bold 96 px. Cuentan de 0 a su valor en 0.6 s.
- **Figuras del reporte:** sobre fondo `#F7F7F5`, centradas, con un acercamiento lento de 1.00 a 1.08 en la duración
  de la toma (`zoompan`). Nunca se estiran.
- **Transiciones:**
  - corte directo dentro de una misma sección;
  - fundido de 0.4 s (`xfade=fade`) al cambiar de sección;
  - fundido a negro de 0.3 s entre ESC01 y ESC02.
- **Tomas del celular:**
  - si una viene vertical, va centrada sobre una copia de sí misma difuminada que llena el cuadro;
  - si tiembla, se estabiliza con `vidstab`;
  - color: un `eq` leve (contraste 1.05, saturación 1.05) solo si se ve apagada.
- **Aceleraciones:** `setpts`, con la etiqueta "×N" abajo a la derecha. Sin audio del carro acelerado.

## 3.3 Animaciones con datos reales
Antes de escribir código, **lee los scripts que ya cargan estos datos** y reutiliza sus funciones:
`reporte/errores_lab8.py`, `reporte/explorar_10dic.py` y `evaluar_carro.py`.

**Formatos y fechas**
- Los datos están en `reporte/datos/*.tar.gz`. Extráelos a `video/build/datos/`.
- Las trayectorias (`ekf.txt`, `orb.txt`, `ruedas.txt`) están en formato TUM: `t x y z qx qy qz qw`, con t en
  epoch y el rumbo sacado del cuaternión.
- Las fechas de los CSV son hora de México. Para pasarlas a epoch: `calendar.timegm(...) + 6*3600`, como en los
  scripts.
- Cada animación se renderiza con matplotlib a PNG a 30 fps y se codifica con ffmpeg.

| ID | Escena | Datos | Qué mostrar |
|---|---|---|---|
| AN0 | ESC05 | — | Las 4 tarjetas del estado del arte y el resaltado final. |
| AN1 | ESC06 | — | El diagrama de la Fig. 1, redibujado con los mismos bloques y flechas del TikZ de `reporte.tex` y revelado por partes. Como referencia: `pdftoppm -f 2 -l 2 -r 200 reporte/reporte.pdf`. |
| AN2 | ESC07 | `carro_8dic.tar.gz` → `resultados/corrida_20261208_141515/{orb,ekf}.txt` | Ventana de 3 s con el carro en movimiento: x(t) de ORB-SLAM3 como puntos rosas y del filtro como línea azul. Amplía para que se note la diferencia. Si no se nota, muestra el rumbo θ(t). |
| AN3 | ESC17 (y versión corta en ESC04) | `carro_10dic_explorar.tar.gz` → `corrida_20261210_145949/{ekf,orb}.txt`, mapa `mapas/auto8.npz` | Usa `t_fin` y la ventana del giro tal como las calcula `explorar_10dic.py` (de +10 a +60 s después de terminar). El filtro queda fijo y ORB-SLAM3 salta a unos 4.8 m. El contador llega a 1167, el total que reporta el script. La versión corta para ESC04 es esquemática, sin números. |
| AN5 | ESC14 | `carro_4dic.tar.gz` → corridas `121929`, `123947`, `131506` y el mapa `lab3` | Lo mismo que `figuras/real_map.png` (de `evaluar_carro.py --mapa lab3`), pero dibujándose: la odometría (`ruedas.txt`, naranja) contra el filtro (azul). |
| AN6 | ESC16 | `carro_8dic.tar.gz` → `mapas/lab8.npz`, `resultados/corrida_20261208_141515/ekf.txt`, `marcas_lab8.csv`, `medicion_lab8.csv` | Igual que `figuras/real_lab8.png`, pero con el carro (un punto con estela azul) recorriendo el recorrido 4 a ×4. Cada marca se enciende al llegar, según la hora de llegada en `medicion_lab8.csv`. **Etiquetas P1–P11:** m7→P1 … m17→P11, con la función `P()` de `errores_lab8.py`. |
| AN7 | ESC10 y ESC17 | `corrida_20261210_145949/ekf.txt` y `mapas/auto8.npz` | La trayectoria del explorador dibujándose sobre el mapa C, a ×8 hasta `t_fin`, como en `figuras/real_explore.png`. |

## 3.4 Audio
- **Voces:**
  - Filtrado `highpass=f=80,afftdn=nf=-25`, luego un compresor suave
    (`acompressor=threshold=-18dB:ratio=3:attack=5:release=80`).
  - Recorta los silencios del inicio y del final, dejando 0.15 s.
  - Cada escena con voz dura voz + 0.6 s como mínimo.
- **Audio de C1–C4:** usa el de la cámara. Si hay mucho eco o ruido, aplica `afftdn` más fuerte; no lo sustituyas.
- **Sonido ambiente de las tomas:**
  - −22 dB bajo la voz;
  - −12 dB donde no hay voz (ESC01 y el inicio de ESC15).
- **Música (solo si existe `material/musica/fondo.mp3`):**
  - −30 dB bajo la voz, con atenuación automática por `sidechaincompress`;
  - −20 dB sin voz;
  - fundido de entrada de 2 s y de salida de 1.5 s.
- **Mezcla final:** `loudnorm=I=-16:TP=-1.5:LRA=11`, en dos pasadas.

## 3.5 Procedimiento
1. **Inventario.**
   - Ejecuta `ffprobe` sobre cada archivo de `material/`.
   - Escribe `build/inventario.md` con: encontrado o falta, duración, orientación y fps.
   - Aplica la alternativa de cada escena donde falte algo.
   - Lee `material/notas.txt` si existe.
2. **Voces.** Procésalas y mide su duración real. **Subtítulos:** usa el texto del Apéndice A, corregido con
   `notas.txt` si avisaron cambios.
3. **Línea de tiempo.**
   - Escribe `build/linea_de_tiempo.json` con la escena, el inicio, la duración y las capas (video, cintillos,
     audio).
   - Cada duración es el máximo entre voz + 0.6 s y el mínimo visual de la Parte 2.
   - **Si el total pasa de 4:50:**
     1. recorta las tomas sin voz (ESC01 hasta 6 s, ESC02 hasta 5 s, ESC19 hasta 5 s);
     2. acelera las tomas de demostración (con etiqueta);
     3. acorta los momentos solo de imagen.
   - **Nunca recortes voz.** Si aun así no cabe, detente y di al equipo qué líneas acortar y cuántos segundos.
4. **Gráficos y animaciones** en `build/graficos/`. Revisa visualmente un fotograma de cada uno: genera el PNG y
   ábrelo.
5. **Escenas.** Renderiza cada una como MP4 independiente en `build/escenas/ESCxx.mp4`, con su audio.
6. **Ensamble.**
   - Usa `xfade` y `acrossfade` en los cambios de sección y `concat` en el resto.
   - Mezcla la música.
   - Aplica `loudnorm`.
7. **Control de calidad.** Repite hasta que todo pase (ver 3.6).
8. **Entrega** (ver 3.7).

## 3.6 Control de calidad (todo debe pasar)
- [ ] Duración ≤ 4:55 según `ffprobe -show_entries format=duration`.
- [ ] Aparecen los 7 elementos del reporte con su etiqueta: título, resumen, introducción, estado del arte,
      metodología, resultados experimentales y conclusiones.
- [ ] Se ven o escuchan ROS 2, ORB-SLAM3, PyTorch/YOLO, el cuaternión, el filtro de Kalman y su suavizado, métricas
      con intervalo de confianza y figuras del reporte.
- [ ] Todos los números en pantalla están en la Parte 4.
- [ ] No aparecen `lab3`, `lab8`, `auto8`, `m7`…`m17` ni fechas. Revisa también las grabaciones de pantalla.
- [ ] Sin cuadros negros de más de 0.5 s salvo la transición de ESC01 (`blackdetect=d=0.5`) y sin congelamientos
      involuntarios (`freezedetect=n=0.003:d=1.5`).
- [ ] Sonoridad de −16 ± 1 LUFS, pico ≤ −1.5 dBTP, sin saturación.
- [ ] Extrae un fotograma de la mitad de cada escena a `salida/revision/ESCxx.png` y **míralos todos**: textos
      legibles, nada cortado, la etiqueta de sección correcta y los colores consistentes.
- [ ] Los subtítulos coinciden con la voz (revisa tres puntos al azar).

## 3.7 Entrega en `video/salida/`
- `video_final.mp4`: H.264 High, `-crf 18 -preset slow -pix_fmt yuv420p`, AAC 48 kHz 192 kbps y `-movflags +faststart`.
- `video_final_subtitulado.mp4`: el mismo con subtítulos en español quemados (Lato 34 px, borde negro, abajo al centro).
- `subtitulos.srt`.
- `informe_edicion.md`, con:
  - la duración final y la de cada escena;
  - qué tomas se usaron;
  - qué alternativas se aplicaron;
  - el resultado de cada punto del control de calidad;
  - lo que el equipo debería volver a grabar si quiere mejorar algo.
- `revision/ESCxx.png`.

---

# PARTE 4 — Números permitidos en pantalla (todos salen del reporte)

| Dónde | Número |
|---|---|
| Carro | radio mínimo 0.47 m; LiDAR a ~20 cm del piso; rejilla de 5 cm; EKF a 100 Hz; cámara a 15 Hz; compuerta χ²₃,₀.₉₉₉ = 16.27; S(z) > S(x) + 0.05; arcos de 0.6 m; YOLO11 a 29 ms por imagen; 14 clases de muebles; paro por persona en 0.10 s y por obstáculo en 0.08 s |
| E1 Gazebo | 20/20 metas; error real 3.4 cm (máx. 6.7); ORB-SLAM3 hasta 4.7 m; filtro ≤ 12.4 cm; ORB-SLAM3 localizado el 91.4 % del tiempo; RPE 0.417 → 0.021 m/m; mundo repetitivo: ORB-SLAM3 hasta 9.8 m, RMS 1.93 → 0.26 m; caja sorpresa 2/2 |
| E2 | 9 diferencias; giroscopio 4–16 % de más; reversa +51 / −9 |
| E3 mapa A | 143 s; 20.7 m; 82.4 m² libres; odometría separada 3.4 m en promedio y 6.5 m como máximo; ORB-SLAM3 a ≤ 9.8 cm del filtro; puntaje LiDAR 0.91–0.93 al reiniciar |
| E3 mapa B | 238 s; 20.9 m; 80.8 m² libres; 28 objetos (14 sillas); 13.5 m² inaccesibles |
| E4 | 4/4 metas; error según el filtro 2.6–14.9 cm (media 7.5); rutas de 2.9–6.7 m |
| E5 | 11 marcas P1–P11; recorrido 4: 11/11, 0 paros, 7.8 s por marca; 31 llegadas; LiDAR 5.2 cm (IC95 3.9–6.6 por bootstrap de marcas; 4.1–6.2 con t); filtro 2.9 cm; ORB-SLAM3 3.3 cm; sesgo a lo largo +4.2 cm; lateral +0.3 cm (no significativo); repetibilidad 1.2 / 1.9 cm |
| E6 mapa C | 540 s (9 min); 61.7 m; 94.5 m² libres; 4 metas alcanzadas, 7 vetadas; simulación: 99.9 % de cobertura, 11 min, 79 m; árbitro: salto de 4.8 m, 1167 poses rechazadas, 77 vetos, puntaje 0.96, giro a mano de 119° |

---

# Apéndice A — Texto para leer (por persona)

Lean exactamente esto. Si cambian una palabra, anótenlo en `material/notas.txt` (para los subtítulos).

### Alan
| ID | Tipo | Texto |
|---|---|---|
| A01 | a cámara (C1, con Sergio a cuadro) | Hola, somos Alan Rangel y Sergio Arizmendi. Nuestro auto robótico hace el mapa del Laboratorio de Robótica sin balizas ni marcas, y después navega solo hasta el punto que le indiquemos. Para ubicarse usa la cámara con ORB-SLAM3, y el LiDAR revisa que esa posición tenga sentido. |
| A02 | en off | Revisamos SLAM visual, como ORB-SLAM3, SLAM con LiDAR, como Cartographer, la fusión con filtros de Kalman y planeadores como RRT estrella y Nav2. El LiDAR mide bien la geometría y la cámara reconoce mejor los lugares, así que usamos los dos. |
| A03 | en off | Todo corre en ROS 2. La computadora del auto ejecuta el SLAM, el filtro, el mapa, el planeador y el control. La laptop solo muestra RViz y corre un detector YOLO en PyTorch. |
| A04 | en off | El mapa es una rejilla de 5 centímetros. El LiDAR solo ve a unos 20 centímetros del piso, así que de una mesa únicamente detecta las patas. Por eso agregamos una capa que marca como inaccesible lo que ven la cámara de profundidad y YOLO. |
| A05 | en off | También hicimos un explorador por fronteras, que arma el mapa sin conductor. Va eligiendo metas en el límite entre lo que ya conoce y lo que no, hasta que no quedan zonas por explorar. |
| A06 | en off | En Gazebo, donde conocemos la posición real, llegó a 20 de 20 metas con 3.4 centímetros de error. ORB-SLAM3 llegó a equivocarse hasta por 4.7 metros, y el filtro se mantuvo dentro de 12 centímetros. |
| A07 | en off | Mapeamos la sala con el control en poco más de dos minutos. Con solo la odometría de las ruedas, la posición llega a separarse 6.5 metros de la del filtro. |
| A08 | en off | Después elegimos metas en RViz mientras el auto estaba corriendo, y llegó a las cuatro. También lo levantamos y lo cambiamos de lugar, y se volvió a ubicar sin reiniciar. |
| A09 | en off | El explorador mapeó la sala en 9 minutos. Al final, alguien giró el auto a mano, ORB-SLAM3 se perdió y lo ubicó a 4.8 metros de donde estaba. El LiDAR rechazó ese salto. |
| A10 | a cámara (C4) | Nos falta controlar la orientación final y medir con una referencia externa. Gracias. |

### Sergio
| ID | Tipo | Texto |
|---|---|---|
| S01 | a cámara (C2) | Para navegar, el auto necesita saber dónde está y por dónde puede pasar. Además, no gira en su lugar; su radio mínimo de giro es de 47 centímetros. Y si el SLAM visual se ubica en un lugar equivocado, el auto sigue avanzando con esa posición equivocada. |
| S02 | en off | ORB-SLAM3 da la pose de la cámara como cuaternión, y de ahí sacamos el rumbo. Un filtro de Kalman la combina con las ruedas y el giroscopio y publica a 100 hertz. Cuando ORB-SLAM3 salta a otra posición, el LiDAR compara las dos poses contra el mapa y solo acepta el salto si con la nueva el escaneo coincide mejor con las paredes. |
| S03 | en off | RRT estrella planea rutas con curvas que el auto puede seguir, y donde ya pasó al mapear, reutiliza ese camino. Pure pursuit sigue la ruta, y el auto se detiene si hay un obstáculo o una persona enfrente, o si pierde su pose. |
| S04 | en off | Para evaluarlo hicimos seis experimentos. Revisamos si la localización es confiable, si llega a las metas que le pedimos, con qué precisión llega y si puede mapear sin conductor. |
| S05 | en off | En el auto real encontramos nueve diferencias con la simulación; por ejemplo, el giroscopio se contaba dos veces y la reversa era débil. Corregimos cada una. |
| S06 | en off | Para medir la precisión pegamos 11 marcas de cinta en el piso, que el auto no detecta. Con la configuración final llegó a las 11 sin detenerse. En 31 llegadas, el error medio fue de 5.2 centímetros, con un intervalo de confianza de 3.9 a 6.6. La mayor parte es que se pasa unos 4 centímetros de la marca, y eso se puede compensar. |
| S07 | a cámara (C3) | El auto llega a puntos del mapa con unos 5 centímetros de error, y la localización es confiable porque el LiDAR puede rechazar lo que dice la cámara. |

*Pronunciación:* "RRT\*" se dice "RRT estrella"; "ORB-SLAM3" se dice "orb slam tres"; "LiDAR" se dice "láidar";
"RViz" se dice "ar-vis".
