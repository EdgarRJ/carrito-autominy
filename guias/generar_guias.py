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

# ================================================================= GUÍA DEL LABORATORIO
s = [Paragraph("Guía del laboratorio: el carrito en físico", T), Paragraph("Proyecto final · actualizada el 7 de diciembre de 2026 · última sesión", SU),
     no("<b>El 4 de diciembre el carro ya navegó solo: 4 de 4 metas con el mapa lab3.</b> La calibración (reverse_offset 0.12) y el mapa ya están hechos. "
        "Hoy falta lo que pide el reporte: <b>20 metas medidas con cinta</b> y las tomas del video. Las partes 2 y 3 solo se repiten si algo cambió."),
     tb([["Parte", "Qué se logra", "Tiempo"], ["1. Preparar", "Conectados y con el código nuevo en el carro", "15 min"], ["2. Calibrar", "Hecho el 4-dic. Solo si cambian ruedas o batería", "—"],
         ["3. Mapear", "Hecho: <b>lab3</b>. Solo si movieron muebles (lab4)", "—"], ["4. Primeras metas", "Confirmar que va solo, también con metas desde la terminal", "15 min"], ["5. Medir 20 metas", "Los números del reporte", "70 min"],
         ["6. Obstáculo y video", "Grabaciones con las vistas nuevas", "40 min"], ["7. Guardar", "Todo copiado a la laptop", "15 min"]], [4, 10, 3]),
     p("<b>Para copiar y pegar usen COMANDOS_LABORATORIO.txt</b>, no este PDF. La contraseña del carro es <b>robotrobot</b>."),
     h2("Qué llevar"), *ch("Laptop cargada, mando de PS5 y su cable", "Cinta métrica y cinta adhesiva", "Una caja de unos 40 cm (obstáculo)", "Celular y tripié para grabar"),
     h2("Quién hace qué"), p("<b>Persona 1:</b> laptop. <b>Persona 2:</b> siempre junto al carro, lista para levantarlo. <b>Persona 3 (si hay):</b> mide y graba."),
     no("<b>Cómo detener el carro.</b> Navegando: ENTER en la terminal de <b>./carro.sh freno</b>, o levantarlo. Con el mando: soltar L1. <b>Si lo frenas justo cuando está calculando la ruta (tarda 1.5 s), puede volver a arrancar: ENTER otra vez.</b>"),
     h2("Las 4 terminales (y las vistas para el video)"), tb([["Terminal", "Para qué", "¿Queda ocupada?"], ["A", "Comandos", "No"], ["B", "RViz: el mapa en pantalla", "Sí"], ["C", "Mando de PS5", "Sí"], ["D", "Botón de alto (freno)", "Sí"],
        ["E, F… (opcionales)", "Vistas del video: slam, tablero, yolo", "Sí"]], [3.5, 9, 4.5]),
     p("En todas, lo primero es entrar a la carpeta: <b>cd ~/Documentos/proyectos/Robótica/carrito</b>. Mientras la laptop está en el WiFi <b>carrito</b> no hay internet."),
     h1("1. Preparar"), *ch("Enciende el carro y espera 1 minuto.", "Conéctate, en la terminal A (te quedas sin internet):"), co("nmcli con up carrito\nros2 daemon stop\ncd ~/Documentos/proyectos/Robótica/carrito"),
     *ch("Sube el código nuevo. <b>Es obligatorio</b>: trae las vistas nuevas de ORB-SLAM3, el tablero, el arreglo del mapa y metas que reenvía."), co("./carro.sh subir"),
     p("Deben salir <b>7 líneas que empiezan con OK</b>. Tarda 1 a 3 minutos. Si sale una línea con <b>!!!! … NO COMPILÓ</b>, el carro se queda con la versión anterior (sí funciona): "
       "sigue con las metas y guarda el error para revisarlo después."),
     h1("2. Calibrar (solo si hace falta)"), p("Ya está hecha: reverse_offset 0.12 y giro de 90° medido en 90°. Repetirla solo si cambian ruedas, motor o el carro no retrocede. "
       "Con las cuatro ruedas en el aire y 1 m libre adelante y atrás:"), co("./carro.sh calibrar"),
     tb([["Te pregunta", "Qué haces"], ["¿Cuatro ruedas en el aire?", "Escribe <b>aire</b>"], ["¿Apuntan a la izquierda?", "Mira las ruedas delanteras. Izquierda = la del carro viendo al frente"],
         ["¿Giraron hacia adelante?", "s o n"], ["Reversa", "Nada: él sube la fuerza poco a poco"], ["Giro de 90°", "Enter, y gira el carro 90° a la izquierda en 6 segundos"]], [5.5, 11.5]),
     h1("3. Mapear (solo si cambió el laboratorio)"), p("<b>lab3 es el mapa bueno</b> (82 m² libres, paredes limpias). <b>lab</b> quedó partido: no usarlo. Si hay que mapear, con un nombre nuevo; "
       "<b>mapear</b> ya no acepta quedarse sin nombre, para no pisar lab3."),
     *ch("Carro en la marca de inicio. Terminal A, repite estado hasta ORB OK:"), co("./carro.sh mapear lab4\n./carro.sh estado"), p("<b>Terminal B</b> y <b>terminal C</b>:"), co("./carro.sh rviz\nmando max_speed:=0.12"),
     *li("Despacio, con curvas amplias. <b>Cada pasillo de ida y de regreso.</b> Gira viendo muebles, no paredes lisas.", "Termina exactamente en la marca.",
         "Si estado dice <b>ORB-SLAM3 SE PERDIÓ Y EMPEZÓ OTRO MAPA</b>, ese mapa no sirve: terminar y repetir con otro nombre."),
     *ch("Cierra mando (C). Terminal A: debe decir <b>mapa guardado</b>, <b>un solo mapa, bien</b> y <b>ORB-SLAM3 detenido</b>:"), co("./carro.sh terminar\n./carro.sh traer"),
     no("Con un mapa nuevo, su nombre va en navegar (navegar lab4) y al final de metas y evaluar_carro (--mapa lab4)."),
     h1("4. Primeras metas"), *ch("Carro en la marca de inicio de lab3. <b>mando cerrado.</b>"), p("<b>Terminal A.</b> Repite estado hasta ver ORB OK y LiDAR de 0.7 o más:"), co("./carro.sh navegar lab3\n./carro.sh estado"),
     p("<b>Terminal B</b> (RViz) y <b>terminal D</b> (freno, siempre después de navegar). D debe decir <b>Carro a la vista. Navegación lista.</b>"), co("./carro.sh rviz\n./carro.sh freno"),
     p("Primera meta <b>desde la terminal</b> (el 4-dic no movió el carro; ahora espera, reenvía y dice en qué paso va):"), co("./carro.sh metas ir 1.0 0 0"),
     co("Meta (1.00, 0.00, 0°). El carro está en (0.00, 0.00, 1°).\n   Plan: 1.00 m, ...\n   siguiendo: meta a 0.27 m, ...\nLLEGO en 9 s"),
     p("Si no se mueve: <b>copien el mensaje</b> y sigan con <b>2D Goal Pose</b> en RViz (clic en el destino y arrastrar hacia donde debe mirar)."),
     h1("5. Medir 20 metas"), *ch("Terminal C: con <b>mando max_speed:=0.12</b> lleva el carro a un lugar. Marca en el piso el <b>centro del eje trasero</b> (ese es el punto que el carro llama su posición).",
         "Terminal A: guárdalo, y repite hasta tener 10 puntos (p1 a p10):"), co("./carro.sh metas guardar p1\n./carro.sh metas lista"),
     *ch("<b>Cierra mando</b> en C. D sigue con freno abierto. Sin YOLO: la persona junto al carro lo frenaría.", "Mide, en la terminal A. Córrelo dos veces: 20 metas."), co("./carro.sh metas probar p1 p2 p3 p4 p5 p6 p7 p8 p9 p10"),
     p("Al llegar te pide los centímetros entre la marca y el centro del eje trasero. También se guardan las fallas: <b>no borren intentos malos</b>."),
     no("<b>Opción automática (sin mando ni cinta):</b> con navegar corriendo y el carro en la marca, <b>./carro.sh automatico</b>. El carro elige 10 puntos "
        "a 75 cm o más de cualquier obstáculo, los recorre 2 veces y regresa a la marca al final de cada vuelta (20 s quieto: ahí sí se puede medir con cinta). "
        "Al llegar a cada punto mide dónde quedó con el LiDAR contra el mapa guardado. Corre dentro del carro: sigue aunque la laptop cambie de WiFi. "
        "Avance: <b>./carro.sh automatico ver</b>. Alto: ENTER en freno (detiene toda la prueba). Resultados: metas_auto.csv. "
        "El LiDAR contra el mapa es una referencia medida, no la cinta: dígalo así en el reporte."),
     h1("6. Obstáculo sorpresa y video"), *ch("Manda una meta de 4 m o más y pon la caja a media ruta. Debe parar, retroceder y rodearla.", "Graba 3 metas <b>sin cortes</b>, con la pantalla y el carro en cuadro.",
         "Graba la pantalla: Ctrl+Alt+Mayús+R inicia y detiene.", "El guion está en reporte/GUION_VIDEO_Y_DEMO.md."),
     tb([["Comando (cada uno en su terminal)", "Qué muestra"], ["./carro.sh rviz3d", "RViz en 3D: mapa, LiDAR, ruta RRT*, nube de puntos de ORB-SLAM3, keyframes (cámaras azules), grafo de covisibilidad (verde), cierres de lazo (rojo) y lo que ve ahora"],
        ["./carro.sh slam", "La imagen de ORB-SLAM3: puntos ORB (gris), los que sigue (color = distancia) con su movimiento, y el tamaño del mapa"],
        ["./carro.sh tablero", "En la terminal: pose con cuaterniones y ángulos, filtro de Kalman (x̂, σ, prueba χ²), deriva de las ruedas, cámara (TF compuestas), LiDAR, YOLO y error por meta"],
        ["./carro.sh yolo", "YOLO11 (PyTorch) sobre la cámara del carro; si una persona está cerca, el carro se detiene. Una persona frente al carro lo demuestra"],
        ["./carro.sh camara", "La cámara tal cual. No abrirla junto con yolo (YOLO ya la muestra)"]], [5.2, 11.8]),
     h1("7. Guardar y salir"), co("./carro.sh terminar\n./carro.sh traer\n./carro.sh restaurar\nnmcli con up wls-Robotica\npython3 evaluar_carro.py --mapa lab3 --corridas 121929 123947 131506 20261207"),
     p("Las corridas 121929, 123947 y 131506 son del 4-dic con lab3; 20261207 toma todas las de hoy. Los números y figuras quedan en <b>reporte/figuras</b>."),
     h1("Si algo falla"), tb([["Síntoma", "Qué hacer"], ["No conecta o ros2 no muestra nada", "Revisa el WiFi, ros2 daemon stop, carro encendido"],
        ["subir dice !!!! NO COMPILÓ", "Se quedó la versión anterior, que funciona. Sigue y guarda el error"],
        ["el LiDAR no cuadra ahí, aunque está en la marca", "Mapa equivocado o partido: navegar lab3"],
        ["EKF esperando, ORB perdido, o El carro no sabe dónde está", "No se ubica: llévalo a la marca, viendo hacia donde empezó"],
        ["metas ir o probar no mueve el carro", "Copia lo que imprime (dice en qué paso se quedó). Mientras, 2D Goal Pose en RViz"],
        ["SIN RUTA", "Meta sin explorar o a menos de 25 cm de un obstáculo"], ["Estado dice OTRO NODO manda velocidad", "Cierra mando"], ["No retrocede", "Repite calibrar"],
        ["Se va al lado contrario", "ENTER en freno y repite calibrar"], ["Se para a 70 cm de una pared", "Normal: es el freno de fábrica"],
        ["YOLO: No llegan imágenes", "¿navegar corriendo? Cierra camara y slam para no saturar el WiFi"],
        ["TrackRGBD mayor a 66 seguido", "Cambia orb_features a 1000 en orbslam3/ros2/orbslam3_ros2/config/orbslam3.yaml y corre subir"]], [6, 11]),
     PageBreak(), h1("Hoja para anotar"), p("Batería al llegar: ______ V    ¿subir con 7 OK? ______    LiDAR al arrancar navegar: ______"),
     p("Tamaño del hall: ______ × ______ m    TrackRGBD más alto manejando: ______ ms"),
     tb([["#", "Punto", "¿Llegó?", "Error (cm)", "Segundos", "Notas"]] + [[i, "", "", "", "", ""] for i in range(1, 21)], [1, 3, 2.2, 2.5, 2.3, 6])]
hacer("1_GUIA_LABORATORIO.pdf", "Guía del laboratorio", s)

# ================================================================= REPORTE DE IMPLEMENTACIONES
import tempfile; F = tempfile.mkdtemp(prefix="guia_figs_"); plt.rcParams.update({"font.size": 8})
fig, ax = plt.subplots(figsize=(6.4, 2.5)); v = np.linspace(-.5, .5, 400); c = np.where(abs(v) < .05, 0, v * 189.4 + 21)
ax.plot(v, c, lw=2); ax.axhline(0, color="k", lw=.6); ax.plot([.16, -.16, -.38], [51.3, -9.3, -51], "o", color="tab:red"); ax.grid(alpha=.3)
for x, y, t in ((.16, 51, "adelante 0.16: +51"), (-.16, -9, "reversa 0.16: solo −9"), (-.38, -51, "compensada: −51")): ax.annotate(t, (x, y), xytext=(6, -11), textcoords="offset points")
ax.set_xlabel("velocidad pedida (m/s)"); ax.set_ylabel("orden al motor"); fig.tight_layout(); fig.savefig(F + "/pwm.png", dpi=170); plt.close(fig)
f = lambda *a: os.path.join(R, *a)
s = [Paragraph("Qué hicimos y cómo funciona", T), Paragraph("Reporte de implementaciones · Proyecto final AutoMiny · actualizado el 7 de diciembre de 2026", SU),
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
     h2("Planificador RRT* · rrt_star.py y planner_node.py"), p("Engorda los obstáculos 25 cm (para tratar al carro como un punto), lanza ramas al azar hasta la meta y reacomoda las ramas si halla un camino más corto. Mejora durante 1.5 s y redondea esquinas a 60 cm, porque el carro no gira en su lugar."),
     h2("Seguidor · follower_node.py"), p("Calcula cuánto girar el volante para alcanzar el punto de 40 cm adelante: κ = 2y/L², δ = atan(0.255·κ). Va a 0.24 m/s. Si algo lo bloquea 2 s, retrocede 50 cm y pide otra ruta (hasta 4 veces). Si la meta está atrás, da vuelta en tres tiempos."),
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
         ["Meta desde la terminal no movía el carro", "Con RViz sí; no quedó el mensaje", "Espera, reenvía hasta 3 veces y dice en qué paso va", "Simulador: 2 de 2"]], [3.7, 4.6, 5, 3.7]),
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
     h2("Frenos, probados en la laptop con datos falsos"), tb([["Situación", "Se detuvo en"], ["Obstáculo a 45 cm", "0.08 s"], ["Persona cerca (YOLO)", "0.10 s"], ["Sin posición", "0.55 s"], ["Sin LiDAR", "0.63 s"], ["Seguidor muerto de golpe", "0.60 s"], ["Mando cortado", "0.50 s"]], [8, 5]),
     h1("5. Lo que NO está probado"), *li("El error <b>medido con cinta</b>: se mide el 7-dic (20 metas).", "En el carro: metas desde la terminal, el tablero y las vistas 3D de ORB-SLAM3 (probados en el simulador y compilados en la laptop).", "No se repitió Gazebo después de las correcciones.", "El árbitro ayuda, pero no hace milagros: en un mundo muy repetitivo el error llegó a 1.26 m.",
        "La orientación final no es precisa (28° en promedio en Gazebo). La guía solo pide el punto.", "En una sesión larga y quieta hubo imágenes de 32 a 126 ms. Causa probable: siguió guardando fotos clave sin moverse."),
     h1("6. Preguntas que pueden hacer los asesores"),
     tb([["Pregunta", "Respuesta corta"], ["¿Por qué no solo ORB-SLAM3?", "Da puntos sueltos, no dice por dónde se puede pasar, y puede saltar a un lugar falso"], ["¿Por qué no solo LiDAR?", "Un plano se parece en muchos lugares. La cámara reconoce mejor dónde arrancó"], ["¿Qué hace el Kalman?", "Predice con ruedas y giroscopio, y corrige con cámara y LiDAR según su confianza"],
        ["¿Y si ORB-SLAM3 se pierde?", "Sigue con ruedas, giroscopio y LiDAR contra el mapa"], ["¿Por qué RRT* y no A*?", "Recorre bien espacios grandes y mejora con el tiempo. Redondeamos las esquinas para el radio del carro"], ["¿Dónde usan cuaterniones?", "ORB-SLAM3 da la pose 3D como cuaternión; las TF de la cámara se componen con producto de cuaterniones; el filtro 2D usa θ y lo publica como (cos θ/2, 0, 0, sin θ/2). El tablero lo muestra en vivo"],
        ["¿Dónde está PyTorch?", "YOLO11 en la laptop, para frenar ante personas (./carro.sh yolo)"], ["¿Cómo saben que mide bien?", "En Gazebo, contra la posición verdadera. En el carro, con cinta métrica"], ["¿Usa marcas?", "No. La cinta del piso es solo para que nosotros midamos"], ["¿Usaron IA?", "Sí, como asistente de programación. La guía vigente (6-dic) ya no pide declararlo en el reporte"]], [5.3, 11.7]),
     h1("7. Dónde está cada cosa"), co("carro.sh                        comando principal (subir, navegar, metas, rviz3d, slam, tablero, yolo...)\nevaluar_carro.py                métricas del carro\nver_camara.py                   cámara o imagen de ORB-SLAM3 en la laptop\nnavegacion_slam/carrito_nav/    filtro, mapa, planificador, seguidor, frenos, pruebas\norbslam3/                       ORB-SLAM3 y su nodo\nsimulacion/                     Gazebo y resultados\nyolo/  mapa3d/  ros2_ws_src/    personas, mapa 3D, mando y mensajes\nreporte/                        reporte IEEE, guion del video y plan de la demo\nguias/                          estas guías")]
hacer("2_REPORTE_IMPLEMENTACIONES.pdf", "Qué hicimos y cómo funciona", s)
