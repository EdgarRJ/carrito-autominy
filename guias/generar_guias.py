import os
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import ParagraphStyle as PS
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Preformatted, Image, KeepTogether, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping
G = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(G)
D = "/usr/share/fonts/truetype/dejavu/"
for n, f in (("S", "DejaVuSans"), ("SB", "DejaVuSans-Bold"), ("SI", "DejaVuSans-Oblique"), ("M", "DejaVuSansMono")):
    pdfmetrics.registerFont(TTFont(n, D + f + ".ttf"))
addMapping("S", 0, 0, "S"); addMapping("S", 1, 0, "SB"); addMapping("S", 0, 1, "SI"); addMapping("S", 1, 1, "SB")
AZ, GR = colors.HexColor("#1f4e79"), colors.HexColor("#f2f4f7")
P = PS("p", fontName="S", fontSize=9.6, leading=13.6, spaceAfter=5)
T = PS("t", fontName="SB", fontSize=21, leading=26, textColor=AZ, alignment=1, spaceAfter=6)
SU = PS("s", parent=P, alignment=1, textColor=colors.HexColor("#555555"), spaceAfter=10)
H1 = PS("h", fontName="SB", fontSize=14, leading=18, textColor=AZ, spaceBefore=12, spaceAfter=5, keepWithNext=1)
H2 = PS("h2", fontName="SB", fontSize=11, leading=14, textColor=AZ, spaceBefore=8, spaceAfter=3, keepWithNext=1)
LI = PS("l", parent=P, leftIndent=14, bulletIndent=3, spaceAfter=2, bulletFontName="S")
CO = PS("c", fontName="M", fontSize=8.3, leading=11, backColor=GR, borderPadding=5, leftIndent=6, rightIndent=6, spaceBefore=6, spaceAfter=10)
CE = PS("ce", parent=P, fontSize=8.6, leading=11.2, spaceAfter=0)
CH = PS("ch", parent=CE, textColor=colors.white, fontName="SB")
NO = PS("n", parent=P, backColor=colors.HexColor("#fff4e0"), borderColor=colors.HexColor("#e0a030"), borderWidth=.6, borderPadding=6, leftIndent=6, rightIndent=6, spaceBefore=8, spaceAfter=12)
p = lambda t: Paragraph(t, P)
h1 = lambda t: Paragraph(t, H1)
h2 = lambda t: Paragraph(t, H2)
no = lambda t: Paragraph(t, NO)
co = lambda t: Preformatted(t.strip("\n"), CO, maxLineLength=96)
li = lambda *x: [Paragraph(t, LI, bulletText="•") for t in x]
ch = lambda *x: [Paragraph(t, LI, bulletText="☐") for t in x]
def tb(rows, w):
    t = Table([[Paragraph(str(c), CH if i == 0 else CE) for c in r] for i, r in enumerate(rows)], colWidths=[x * cm for x in w], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), AZ), ("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#c0c6d0")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GR]), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return KeepTogether([t, Spacer(1, 8)]) if len(rows) < 12 else t
def im(f, w, pie):
    i = Image(f); i.drawHeight = i.imageHeight * w * cm / i.imageWidth; i.drawWidth = w * cm
    return KeepTogether([i, Paragraph("<i>%s</i>" % pie, PS("pie", parent=P, fontSize=8.4, alignment=1))])
def hacer(nombre, titulo, s):
    def pie(c, d):
        c.setFont("S", 7.5); c.setFillGray(.5); c.drawString(2 * cm, 1.1 * cm, titulo); c.drawRightString(letter[0] - 2 * cm, 1.1 * cm, str(d.page))
    SimpleDocTemplate(os.path.join(G, nombre), pagesize=letter, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.7 * cm, bottomMargin=1.9 * cm, title=titulo).build(s, onFirstPage=pie, onLaterPages=pie)

# ================================================================= GUÍA DE LA PRESENTACIÓN FINAL
s = [Paragraph("Presentación final: guía del equipo", T), Paragraph("Proyecto final AutoMiny · demostración ante el jurado el 12 de diciembre de 2026 · actualizada el 10-dic", SU),
     no("<b>Qué evalúa el jurado</b> (guía del proyecto): el sistema debe ser <b>completamente autónomo</b>; los asesores piden, <b>en vivo</b>, ir a un punto del mapa "
        "construido; la zona es toda la sala del Laboratorio de Robótica; la demostración dura <b>20 minutos como máximo</b>. El reporte y el video se entregan ese día a las 7 am."),
     p("<b>Para copiar y pegar: COMANDOS_PRESENTACION_FINAL.txt.</b> La guía paso a paso con explicaciones: <b>SLIDES_PRESENTACION_FINAL.html</b> (abre sin internet)."),
     h2("Quién hace qué"), tb([["Quién", "Durante la demo"], ["Persona 1", "Laptop: terminales A (comandos), B (RViz) y D (freno, siempre con el cursor)"],
        ["Persona 2", "<b>Junto al carro, siempre</b>, lista para levantarlo. Pone la caja sorpresa"], ["Persona 3", "Habla con el jurado y abre las vistas (cámara, ORB-SLAM3, tablero, YOLO)"],
        ["Persona 4 (si hay)", "Mide con cinta y graba"]], [4, 13]),
     no("<b>Cómo detenerlo.</b> Va solo: ENTER en la terminal D (también <b>pausa</b> el mapeo autónomo; no vuelve a arrancar solo). Con el mando: soltar L1. "
        "Algo raro: levantarlo. Solo se detiene si algo está a ~20 cm al frente (~40 cm atrás al retroceder), si pierde su posición o el LiDAR, o sin órdenes 0.5 s."),
     h1("1. La víspera (11-dic)"),
     *ch("Con internet: <b>git switch mapeo-autonomo</b> y <b>git pull</b>. Luego, en el WiFi del carro: <b>./carro.sh subir</b> (12 líneas OK). Sin esto el carro queda con la versión de 25 cm.",
         "Ensayo: <b>./carro.sh navegar lab8</b>, <b>estado</b> con ORB OK y LiDAR ≥ 0.7, y 3 marcas: <b>./carro.sh metas ir m9 --mapa lab8</b> (m14, m2).",
         "Probar el ENTER del freno, la caja sorpresa, YOLO con una persona y abrir todas las vistas una vez.",
         "Decidir el mapa: si lab8 se ubica y llega, lab8. Si movieron muebles (LiDAR &lt; 0.6): mapa nuevo lab9, con mando (probado) o con <b>./carro.sh explorar lab9</b>.",
         "Probar el mapeo autónomo en una parte cerrada (puertas cerradas). Solo entra a la demo si funcionó.",
         "<b>./carro.sh traer</b> (respaldo) y baterías cargando toda la noche."),
     h1("2. Montaje (30 minutos antes)"),
     *ch("Carro encendido 1 minuto, en la <b>marca de inicio</b>, mirando como al mapear.", "<b>nmcli con up carrito</b>, <b>ros2 daemon stop</b> (te quedas sin internet).",
         "A: <b>./carro.sh navegar lab8</b> y <b>./carro.sh estado</b> hasta ORB OK y LiDAR ≥ 0.7.", "B: <b>./carro.sh rviz</b>. D: <b>./carro.sh freno</b>. G: <b>./carro.sh tablero</b>.",
         "Mando y YOLO <b>cerrados</b>."),
     h2("Las terminales"), tb([["Terminal", "Comando", "Para qué", "Cuándo"], ["A", "./carro.sh …", "Comandos", "Siempre"], ["B", "./carro.sh rviz", "Mapa y metas (2D Goal Pose)", "Siempre"],
        ["D", "./carro.sh freno", "ENTER = alto", "Siempre, a la vista"], ["G", "./carro.sh tablero", "Cuaterniones, Kalman, LiDAR, errores", "Siempre"],
        ["E", "./carro.sh camara", "Cámara en vivo (f, q)", "Al explicar"], ["F", "./carro.sh slam", "Puntos que sigue ORB-SLAM3", "Al explicar"],
        ["3D", "./carro.sh rviz3d", "Nube y grafo de ORB-SLAM3", "Al explicar; cerrar"], ["H", "./carro.sh yolo", "Personas y muebles", "Solo minuto de la persona"],
        ["I", "./carro.sh monitor", "Alarma si ORB-SLAM3 se pierde", "Solo al mapear"], ["C", "mando max_speed:=0.12", "Manejar (L1 + R2/L2)", "Solo rescate o mapeo a mano"]], [2, 4.4, 6, 4.6]),
     p("Las vistas pasan por el WiFi del carro: ábranlas para explicar y <b>ciérrenlas antes de mandar metas</b>. Con alguien junto al carro, YOLO lo frena: ciérrenlo durante las metas."),
     h1("3. La demo, minuto a minuto"),
     tb([["Minuto", "Qué", "Cómo"], ["0–3", "Explicar el sistema", "Cámara (ORB-SLAM3) + filtro de Kalman + LiDAR árbitro + rejilla + RRT* + pure pursuit"],
         ["3–5", "Que vean que sabe dónde está", "Tablero (cuaterniones, Kalman), cámara, ORB-SLAM3, RViz 3D; opcional: moverlo con la mano y que se reubique"],
         ["5–7", "Una meta conocida", "./carro.sh metas ir m9 --mapa lab8; mostrar con cinta que quedó sobre la cruz"],
         ["7–14", "<b>Los puntos que pidan los asesores</b>", "RViz 2D Goal Pose donde señalen, o ./carro.sh metas ir X Y (m desde la marca de inicio)"],
         ["14–16", "Caja sorpresa y persona", "Caja a media ruta: para, retrocede, rodea. YOLO abierto: para con la persona; cerrarlo"],
         ["16–18", "Opcional: mapea solo", "./carro.sh terminar; ./carro.sh explorar demo1; ENTER en D a los 2 min; explorar terminar"],
         ["18–20", "Resultados y preguntas", "Los números de abajo"]], [2, 5, 10]),
     h2("Los números para decir"), tb([["Prueba", "Resultado"], ["Gazebo, 20 metas", "20 de 20; 3.4 cm de error real en promedio"], ["Carro, 4-dic (lab3)", "4 de 4 metas"],
        ["Carro, 8-dic (lab8): solo a las marcas m7 a m17", "<b>11 de 11</b>, sin paradas ni retrocesos"],
        ["Error al llegar (8-dic)", "El carro cree 2.8 cm; el LiDAR contra lo medido al marcar 5.3 cm (máx. 13 cm). La cinta no alcanzó a resolverlo"],
        ["Mapeo autónomo (simulación)", "5 cuartos: 99.9 % del área, sin mando; 11 min y 79 m con el regreso por el mismo camino"],
        ["Mapeo autónomo en el carro (10-dic)", "El laboratorio en 5.5 min y 32 m, sin mando"]], [6, 11]),
     h1("Si algo falla"), tb([["Qué pasa", "Qué hacer"], ["ros2 no muestra nada", "WiFi carrito; ros2 daemon stop"], ["No sale ORB OK", "Carro a la marca de inicio; girarlo un poco con la mano"],
        ["LiDAR &lt; 0.6", "Movieron muebles: el mapa nuevo de la víspera"], ["SIN RUTA", "Punto pegado a algo o sin explorar: uno a 30 cm, en zona blanca"],
        ["OTRO NODO manda velocidad", "Cerrar el mando"], ["Va y viene en una puerta", "ENTER en D, sacarlo con el mando, mandar la meta otra vez"],
        ["Se para con una persona cerca", "Es YOLO: cerrarlo"], ["explorar: PAUSADO … atorado", "Sacarlo con el mando; ./carro.sh explorar continuar"],
        ["Batería baja", "Cambiarla; ./carro.sh navegar lab8 otra vez"]], [6, 11]),
     h2("Al terminar"), co("./carro.sh terminar\n./carro.sh traer\n./carro.sh restaurar\nnmcli con up wls-Robotica"),
     PageBreak(), h1("Hoja para anotar"), p("Batería al llegar: ______    ¿subir con 12 OK? ______    LiDAR al arrancar: ______    Mapa usado: ______"),
     tb([["#", "Punto que pidieron", "¿Llegó?", "Segundos", "Error (cm)", "Notas"]] + [[i, "", "", "", "", ""] for i in range(1, 16)], [1, 4.5, 2, 2.2, 2.3, 5])]
hacer("1_GUIA_PRESENTACION_FINAL.pdf", "Presentación final: guía del equipo", s)

# ================================================================= REPORTE DE IMPLEMENTACIONES
import tempfile; F = tempfile.mkdtemp(prefix="guia_figs_"); plt.rcParams.update({"font.size": 8})
fig, ax = plt.subplots(figsize=(6.4, 2.5)); v = np.linspace(-.5, .5, 400); c = np.where(abs(v) < .05, 0, v * 189.4 + 21)
ax.plot(v, c, lw=2); ax.axhline(0, color="k", lw=.6); ax.plot([.16, -.16, -.38], [51.3, -9.3, -51], "o", color="tab:red"); ax.grid(alpha=.3)
for x, y, t in ((.16, 51, "adelante 0.16: +51"), (-.16, -9, "reversa 0.16: solo −9"), (-.38, -51, "compensada: −51")): ax.annotate(t, (x, y), xytext=(6, -11), textcoords="offset points")
ax.set_xlabel("velocidad pedida (m/s)"); ax.set_ylabel("orden al motor"); fig.tight_layout(); fig.savefig(F + "/pwm.png", dpi=170); plt.close(fig)
f = lambda *a: os.path.join(R, *a)
s = [Paragraph("Qué hicimos y cómo funciona", T), Paragraph("Reporte de implementaciones · Proyecto final AutoMiny · actualizado el 10 de diciembre de 2026", SU),
     h1("1. La idea en un minuto"), p("El carro hace cinco cosas, una tras otra:"),
     tb([["Pregunta", "Quién responde", "Cómo"], ["¿Dónde estoy?", "ORB-SLAM3 (cámara)", "Reconoce puntos del lugar, como quien reconoce una esquina"], ["¿Seguro?", "Filtro EKF y LiDAR", "Junta cámara, ruedas, giroscopio y LiDAR. Si la cámara dice un disparate, el LiDAR la contradice"],
         ["¿Qué hay alrededor?", "Rejilla", "Plano de cuadritos de 5 cm: libre, ocupado o desconocido"], ["¿Por dónde voy?", "RRT*", "Prueba miles de caminos y mejora el más corto"], ["¿Cómo manejo?", "Pure pursuit", "Persigue un punto 40 cm adelante en la ruta"]], [3.6, 4, 9.4]),
     p("Todo eso corre <b>dentro del carro</b>. La laptop muestra el mapa, manda metas, detecta personas y tiene el botón de alto."),
     h2("El camino de los datos"), co("cámara  -> ORB-SLAM3 --\\\nruedas  --------------- > EKF -> posición --> RRT* -> ruta -> seguidor -> motor\ngiroscopio ------------/   ^                   ^                 ^\nLiDAR -----------------> comparar con mapa --> rejilla ----------/ (frena)"),
     h2("Palabras clave"), tb([["Palabra", "Significa"], ["SLAM", "Hacer el mapa y ubicarse en él al mismo tiempo"], ["Nodo / tópico", "Programa de ROS / canal por donde se mandan datos"], ["NUC", "La computadora del carro"], ["Odometría", "Calcular el avance contando vueltas de rueda. El error se acumula"],
        ["Pose", "Posición (x, y) y hacia dónde apunta"], ["Relocalizarse", "Reconocer el lugar en un mapa guardado"], ["Atlas (.osa)", "El mapa de ORB-SLAM3"]], [4, 13]),
     h1("2. Cada parte, explicada"),
     h2("ORB-SLAM3 · orbslam3/ros2/orbslam3_ros2"), p("Recibe foto y profundidad 15 veces por segundo. Encuentra esquinas y texturas, y calcula cuánto se movió la cámara. Al mapear guarda fotos clave; al navegar busca parecidos. Nuestro nodo pasa esa posición de la cámara al eje trasero del carro."),
     p("Le cambiamos tres cosas: un error que impedía compilar, que se recupere si se pierde, y que arranque <b>en el mapa guardado</b>."),
     p("Para verlo trabajar, el nodo publica (solo si alguien lo está viendo): la imagen con los puntos ORB y los que sigue, coloreados por distancia; "
       "la <b>nube de puntos 3D</b> del mapa; y los <b>keyframes</b> con el grafo de covisibilidad, el árbol y los cierres de lazo, como el visor original de ORB-SLAM3."),
     h2("Filtro EKF · ekf.py y ekf_node.py"), p("Promedia según la confianza. Primero <b>predice</b> con ruedas y giroscopio (rápido, pero se desvía). Luego <b>corrige</b> con cámara y LiDAR. Una medida demasiado rara para ser verdad se rechaza (prueba de Mahalanobis al 99.9 %): d² = νᵀS⁻¹ν contra χ²(3) = 16.27. El tablero muestra cada prueba en vivo."),
     h2("Árbitro LiDAR · scanmatch.py"), p("Pone los puntos del LiDAR sobre el mapa y califica de 0 a 1 qué tan bien caen en las paredes. Además ajusta la posición. Si ORB-SLAM3 insiste 15 veces en que el carro está en otro lado, solo se le cree si ahí el LiDAR cuadra mejor."),
     h2("Rejilla · grid.py y mapper_node.py"), p("Cada rayo del LiDAR dice: lo que cruzó está libre, donde pegó está ocupado. Con muchos rayos, cada cuadrito acumula evidencia. Solo se actualiza si el carro está seguro de dónde está."),
     h2("Planificador RRT* · rrt_star.py y planner_node.py"), p("Engorda los obstáculos 20 cm (para tratar al carro como un punto), lanza ramas al azar hasta la meta y reacomoda las ramas si halla un camino más corto. Mejora durante 1.5 s y redondea esquinas a 60 cm, porque el carro no gira en su lugar. "
       "<b>Ruta aprendida (8-dic):</b> si el carro y la meta están sobre el camino por donde se mapeó, sigue ese camino en vez de buscar: el mapa del LiDAR tenía una línea falsa entre m11 y m12 que el carro sí cruzaba. Las metas van solo al punto, sin orientación."),
     h2("Lugares inaccesibles · inaccesible.py e inaccesible_node.py"), p("El LiDAR solo ve paredes y patas: no ve escritorios ni sillas. La cámara de profundidad y YOLO (muebles con nombre) los marcan como inaccesibles; también las paredes virtuales que se ponen en RViz con Publish Point. Al navegar, el LiDAR corrige el mapa en vivo (paredes que faltaron al mapear; la gente se borra al moverse) y no lo hace si el carro está mal ubicado; la cámara ya no suma obstáculos al navegar, porque la gente se quedaba marcada y cerraba pasillos."),
     h2("Mapeo autónomo · explorar.py y explorador_node.py (nuevo, 10-dic)"), p("Alternativa a manejar con el mando: <b>./carro.sh explorar NOMBRE</b>. Empieza sin mapa. Busca <b>fronteras</b> (libre conocido junto a desconocido; exploración por fronteras, Yamauchi 1997), elige la que más promete y cuesta menos llegar (camino por la rejilla y giro), y manda ahí al planificador. Ignora el hueco bajo el propio carro, las rendijas entre rayos y lo que queda detrás de paredes. Cuando no quedan fronteras, regresa por el mismo camino en sentido contrario (ORB-SLAM3 ve cada pasillo en los dos sentidos) y guarda el mapa. El freno lo pausa; si ORB-SLAM3 se pierde regresa a donde veía y veta ese lugar; si se atora, se pausa y pide el mando."),
     h2("Seguidor · follower_node.py"), p("Calcula cuánto girar el volante para alcanzar el punto de 40 cm adelante: κ = 2y/L², δ = atan(0.255·κ). Va a unos 0.15 m/s. Si algo lo bloquea 2 s, retrocede 25 cm y pide otra ruta (hasta 4 veces). Si la meta está atrás, da vuelta en tres tiempos. "
       "Desde el 10-dic acelera en rampa, se queda quieto medio segundo antes de cambiar de sentido y suelta el motor si las ruedas miden más de 0.15 m/s al maniobrar: al corregir la ruta aceleraba de golpe. Zonas de alto: ~19 cm frente a la defensa, ~33 cm atrás; el freno propio del carro (freno_fabrica.py) queda en ~23 cm adelante y ~41 cm atrás. Con 25 cm por lado se pegaba a los objetos."),
     h2("Otras herramientas"), tb([["Archivo", "Qué hace"], ["vigilante_node.py", "A bordo: si dejan de llegar órdenes 0.5 s, detiene el carro"], ["freno.py", "Botón de alto en la laptop"], ["calibrar.py", "Mide signos, fuerza de reversa y giroscopio"], ["metas_carro.py", "Guarda puntos con nombre y mide errores. Espera a que el planner la vea y reenvía la meta si no contesta"],
        ["tablero.py", "Tablero en la terminal: cuaterniones, filtro de Kalman, deriva de las ruedas, LiDAR, YOLO y error por meta"], ["ver_camara.py", "La cámara o la imagen de ORB-SLAM3 en la laptop"],
        ["nav_slam3d.rviz", "RViz en 3D con la nube y el grafo de ORB-SLAM3"], ["registro_node.py", "Graba cada recorrido"], ["evaluar_carro.py", "Saca tablas y figuras"],
        ["carro.sh", "Un solo comando para todo"], ["yolo_camara.py", "Detecta personas cerca (PyTorch) y avisa para frenar"], ["carrito_ps5", "Manejo con el mando"], ["simulacion/", "Gazebo: mundo, carro y pruebas"], ["mapa3d/", "RTAB-Map: mapa 3D, respaldo"]], [5, 12]),
     h1("3. Qué cambió de Gazebo al carro"), p("Leímos los sensores y el código del carro antes de moverlo. Esto habría fallado:"),
     tb([["Problema", "Cómo lo supimos", "Corrección", "Prueba"], ["El LiDAR ve partes del carro y bloquea la reversa", "Barrido real: puntos a 0.18 y 0.23 m", "lidar.py ignora lo que está a menos de 25 cm, salvo al frente", "Prueba automática"],
         ["Reversa sin fuerza", "Código del carro: orden = 189.4·v + 21", "Se suma reverse_offset", "Simulado: de 1 a 8 metas de 8"], ["Contaba doble el giro", "Ruedas e IMU a 100 Hz sin sincronizar", "Solo giroscopio si está vivo", "Cálculo: error de 4 a 16 %"],
         ["Guarda la última velocidad", "No vimos un corte en el código del NUC", "vigilante a bordo", "Se detuvo en 0.5 a 0.6 s"], ["No guardaba el mapa", "Falló en la prueba real", "La señal va directo al nodo", "Guardó y recargó"],
         ["La WiFi se satura", "Mapa 640 kB/s; cámara en RViz 14 MB/s", "Mapa recortado; cámara comprimida; vistas solo si alguien las ve", "Cámara a ~7 img/s en la laptop"], ["Seguía andando sin LiDAR", "Lectura del código", "Se detiene a los 0.6 s", "0.63 s"],
         ["Mapa partido (lab)", "ORB-SLAM3 se perdió en una vuelta en U y guardó 2 mapas; al cargar abrió el equivocado", "Aviso en estado y terminar; mapear exige nombre; mapa lab3", "4 de 4 metas con lab3"],
         ["Mapa movido medio cuadro", "Redondeo al cargar la rejilla: 2.5 cm", "Origen alineado a lo cargado", "Prueba automática"],
         ["Meta desde la terminal no movía el carro", "Con RViz sí; no quedó el mensaje", "Espera, reenvía hasta 3 veces y dice en qué paso va", "Simulador: 2 de 2"],
         ["No pasaba de m11 a m12 y chocó (8-dic)", "Línea falsa de obstáculo en el mapa del LiDAR", "Ruta aprendida del mapeo", "11 de 11 marcas"],
         ["Vueltas largas y pasillos cerrados (8 y 10-dic)", "La cámara sumaba gente y objetos al mapa al navegar", "Al navegar, la cámara ya no suma obstáculos; solo el LiDAR corrige el mapa", "Recorridos del 8-dic"],
         ["Avanzaba a tirones con el mando abierto", "El mando mandaba ceros todo el tiempo", "El mando se calla sin L1", "Prueba en la laptop"],
         ["Aceleraba al corregir la ruta", "En el piso la reversa iba más rápido (0.17 contra 0.15 m/s)", "Rampa, pausa al cambiar de sentido y tope medido", "Pruebas de frenos: todas bien"]], [3.7, 4.6, 5, 3.7]),
     im(F + "/pwm.png", 13, "Orden al motor según el código del carro. En reversa, el +21 resta en vez de ayudar."),
     h1("4. Resultados"), h2("En Gazebo (hecho en casa)"),
     tb([["Prueba", "Resultado"], ["Mapear 107 m", "Error típico del filtro 2.6 cm (RMS); ruedas solas 2.3 m"], ["20 metas, 145 m", "20 de 20; 3.4 cm en promedio, 6.7 la peor; 37 s por meta"], ["ORB-SLAM3 solo, navegando", "Se equivocó hasta 4.7 m; el filtro nunca más de 12.4 cm"], ["Caja sorpresa", "2 de 2"]], [5, 12]),
     im(f("simulacion/resultados/navegacion_20_metas/trayectorias.png"), 16.5, "20 metas en Gazebo. Derecha: error en escala logarítmica. Los picos son de ORB-SLAM3."),
     h2("En el carro, sin moverlo"), tb([["Prueba", "Resultado"], ["Compilar en Humble y pruebas sin ROS", "7 de 7"], ["Navegar con carro simulado dentro del NUC", "8 de 8; error medio del filtro 1.7 cm"], ["ORB-SLAM3 con cámara real", "17 a 28 ms por imagen al inicio (límite 66)"], ["Guardar, cargar y ubicarse", "A la primera, en (0.00, 0.00); LiDAR 0.91 a 0.93"]], [7, 10]),
     h2("En el carro, navegando (4 de diciembre, mapa lab3)"), tb([["Prueba", "Resultado"], ["Mapear lab3", "20.7 m en 143 s; ORB-SLAM3 ubicado el 100 % del tiempo; 82 m² libres"],
        ["Metas con 2D Goal Pose", "<b>4 de 4</b>. Error que cree el carro: 2.6 a 14.9 cm (media 7.5). Con cinta: se mide el 7-dic"],
        ["Planificador", "16 planes (11 re-planes), 1.1 s de cálculo en promedio; rutas de 2.9 a 6.7 m"], ["Ruedas solas", "Se separan del filtro 3.4 a 7.5 m en promedio: por eso hace falta el SLAM"],
        ["Relocalización", "Cargaron el carro a la marca: ORB-SLAM3 se ubicó y el LiDAR lo confirmó"], ["YOLO en la laptop (CPU)", "29 ms por imagen a 320 px: sigue los 15 img/s de la cámara"]], [5, 12]),
     im(f("reporte/figuras/real_map.png"), 13, "Mapa lab3 del laboratorio y recorridos del carro real (4-dic)."),
     h2("En el carro, 7 y 8 de diciembre (mapa lab8)"), tb([["Prueba", "Resultado"], ["Mapear lab8 con YOLO (7-dic)", "Vuelta de 20.9 m; un solo mapa de ORB-SLAM3; 21 muebles marcados"],
        ["Vuelta de marcas (7 y 8-dic)", "17 marcas en el piso (m1 a m17), separadas al menos 0.6 m, sobre el camino del mapeo"],
        ["Fue solo a las marcas (8-dic, 4 recorridos)", "31 llegadas a m7–m17. El último recorrido: <b>11 de 11</b>, sin paradas, retrocesos ni re-planes"],
        ["Error al llegar (último recorrido)", "El carro cree 2.8 cm (máx. 5.0). El LiDAR contra lo que midió al hacer la marca: 5.3 cm (máx. 13.1, en m12)"],
        ["¿Y la cinta?", "Los errores eran tan chicos que no se podían leer con cinta (marcar el centro del eje a ojo cuesta 1–2 cm)"]], [5, 12]),
     im(os.path.join(G, "figs", "f_lab8_marcas.png"), 11, "Mapa lab8, las 17 marcas y el recorrido que hizo solo el 8-dic (m6 a m17)."),
     h2("Mapeo autónomo, en simulación (10-dic)"), tb([["Prueba", "Resultado"], ["Departamento de 5 cuartos (14 × 10 m), ROS completo", "<b>99.9 %</b> del área; paredes 99.6 % bien puestas; terminó en 11 min y 79 m, con el regreso por el mismo camino"],
        ["Sin ROS (explorar_rapido.py)", "Departamento 100 % con 12 metas; hall 100 % con 9"], ["Freno durante la exploración", "Se pausó; el carro no se movió en 9 s; con continuar siguió"],
        ["ORB-SLAM3 perdido en una puerta", "Se detuvo, regresó a donde veía y vetó el lugar; a la tercera pérdida se detuvo"],
        ["Mapa real lab8", "Sin fronteras falsas dentro del laboratorio; sí en las puertas al pasillo (hay que cerrarlas)"],
        ["<b>En el carro real (10-dic, mapa auto2)</b>", "El laboratorio en 5.5 min y 32.5 m, sin mando (94 m² libres; lab8 con mando: 84 m²). El regreso se atoró: la cámara había marcado gente sobre el camino de ida. Corregido: despeja el camino recorrido, reintenta y, si no puede, se pausa con el mapa guardado. Algunas paredes interiores quedaron débiles: al navegar, el LiDAR las corrige en vivo"]], [6, 11]),
     im(os.path.join(G, "figs", "f_explorar_sim.png"), 12, "Mapeo autónomo en simulación: rojo, las paredes reales; gris, el mapa que hizo el carro solo."),
     h2("Frenos, probados en la laptop con datos falsos"), tb([["Situación", "Se detuvo en"], ["Obstáculo a 45 cm", "0.08 s"], ["Persona cerca (YOLO)", "0.10 s"], ["Sin posición", "0.55 s"], ["Sin LiDAR", "0.63 s"], ["Seguidor muerto de golpe", "0.60 s"], ["Mando cortado", "0.50 s"]], [8, 5]),
     h1("5. Lo que NO está probado"), *li("El <b>mapeo autónomo en el carro real</b>: una sola prueba (10-dic); el regreso corregido no se ha probado en el carro.", "El error con cinta: no alcanzó a resolverlo; la referencia es el LiDAR, que no es del todo independiente del filtro.",
        "RRT* a veces traza curvas más cerradas de lo que gira el carro (en puertas): retrocede y vuelve a planear; el mapeo autónomo se pausa si se atora.", "No se repitió Gazebo después de las correcciones.", "El árbitro ayuda, pero no hace milagros: en un mundo muy repetitivo el error llegó a 1.26 m.",
        "La orientación final no es precisa (28° en promedio en Gazebo). La guía solo pide el punto.", "En una sesión larga y quieta hubo imágenes de 32 a 126 ms. Causa probable: siguió guardando fotos clave sin moverse."),
     h1("6. Preguntas que pueden hacer los asesores"),
     tb([["Pregunta", "Respuesta corta"], ["¿Por qué no solo ORB-SLAM3?", "Da puntos sueltos, no dice por dónde se puede pasar, y puede saltar a un lugar falso"], ["¿Por qué no solo LiDAR?", "Un plano se parece en muchos lugares. La cámara reconoce mejor dónde arrancó"], ["¿Qué hace el Kalman?", "Predice con ruedas y giroscopio, y corrige con cámara y LiDAR según su confianza"],
        ["¿Y si ORB-SLAM3 se pierde?", "Sigue con ruedas, giroscopio y LiDAR contra el mapa"], ["¿Por qué RRT* y no A*?", "Recorre bien espacios grandes y mejora con el tiempo. Redondeamos las esquinas para el radio del carro"], ["¿Dónde usan cuaterniones?", "ORB-SLAM3 da la pose 3D como cuaternión; las TF de la cámara se componen con producto de cuaterniones; el filtro 2D usa θ y lo publica como (cos θ/2, 0, 0, sin θ/2). El tablero lo muestra en vivo"],
        ["¿Dónde está PyTorch?", "YOLO11 en la laptop, para frenar ante personas (./carro.sh yolo)"], ["¿Cómo saben que mide bien?", "En Gazebo, contra la posición verdadera. En el carro, con cinta métrica"], ["¿Usa marcas?", "No. La cinta del piso es solo para que nosotros midamos"], ["¿Cómo hace el mapa solo?", "Exploración por fronteras: va a la orilla de lo conocido, mira y repite; al final regresa por el mismo camino"],
        ["¿Cómo midieron el error si la cinta no alcanzó?", "Con el LiDAR contra el mapa: dónde quedó el carro comparado con dónde estaba al hacer la marca (5.3 cm en promedio)"], ["¿Usaron IA?", "Sí, como asistente de programación. La guía vigente (6-dic) ya no pide declararlo en el reporte"]], [5.3, 11.7]),
     h1("7. Dónde está cada cosa"), co("carro.sh                        comando principal (subir, navegar, metas, rviz3d, slam, tablero, yolo...)\nevaluar_carro.py                métricas del carro\nver_camara.py                   cámara o imagen de ORB-SLAM3 en la laptop\nnavegacion_slam/carrito_nav/    filtro, mapa, planificador, seguidor, frenos, pruebas\norbslam3/                       ORB-SLAM3 y su nodo\nsimulacion/                     Gazebo y resultados\nyolo/  mapa3d/  ros2_ws_src/    personas, mapa 3D, mando y mensajes\nnavegacion_slam/carrito_nav/carrito_nav/explorar.py, explorador_node.py   mapeo autónomo\ntest/explorar_rapido.py, test/prueba_explorar.py   pruebas del mapeo autónomo\nreporte/                        reporte IEEE, guion del video y plan de la demo\nreporte/datos/carro_8dic.tar.gz mapa lab8, marcas y recorridos del 7 y 8-dic\nguias/                          estas guías, los slides y la hoja de comandos")]
hacer("2_REPORTE_IMPLEMENTACIONES.pdf", "Qué hicimos y cómo funciona", s)
