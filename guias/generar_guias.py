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
s = [Paragraph("Guía del laboratorio: el carrito en físico", T), Paragraph("Proyecto final · 3 de diciembre de 2026 · unas 4 horas", SU),
     no("<b>El carro todavía no se ha movido con este código.</b> Todo se probó con el carro quieto y en simulación. Vayan en orden y no se salten la calibración."),
     tb([["Parte", "Qué se logra", "Tiempo"], ["1. Preparar", "Conectados y con el código nuevo en el carro", "20 min"], ["2. Calibrar", "El carro sabe hacia dónde gira y cuánta fuerza pide la reversa", "15 min"],
         ["3. Mapear", "Mapa del hall guardado", "40 min"], ["4. Primeras metas", "El carro va solo a puntos cercanos", "30 min"], ["5. Medir 20 metas", "Los números del reporte", "70 min"],
         ["6. Obstáculo y video", "Grabaciones para el video", "40 min"], ["7. Guardar", "Todo copiado a la laptop", "15 min"]], [4, 10, 3]),
     p("<b>Para copiar y pegar usen COMANDOS_LABORATORIO.txt</b>, no este PDF. La contraseña del carro es <b>robotrobot</b>."),
     h2("Qué llevar"), *ch("Laptop cargada, mando de PS5 y su cable", "Cinta métrica y cinta adhesiva", "Una caja de unos 40 cm (obstáculo)", "Algo firme para levantar el carro: cuatro ruedas en el aire, sin tapar el LiDAR", "Celular y tripié para grabar"),
     h2("Quién hace qué"), p("<b>Persona 1:</b> laptop. <b>Persona 2:</b> siempre junto al carro, lista para levantarlo. <b>Persona 3 (si hay):</b> mide y graba."),
     no("<b>Cómo detener el carro.</b> Navegando: ENTER en la terminal de <b>./carro.sh freno</b>, o levantarlo. Con el mando: soltar L1. <b>Si lo frenas justo cuando está calculando la ruta (tarda 1.5 s), puede volver a arrancar: ENTER otra vez.</b>"),
     h2("Las 4 terminales"), tb([["Terminal", "Para qué", "¿Queda ocupada?"], ["A", "Comandos", "No"], ["B", "RViz: el mapa en pantalla", "Sí"], ["C", "Mando de PS5", "Sí"], ["D", "Botón de alto (freno)", "Sí"]], [3, 9, 5]),
     p("En A, B y D, lo primero es entrar a la carpeta: <b>cd ~/Documentos/proyectos/Robótica/carrito</b>"),
     h1("1. Preparar"), *ch("Enciende el carro y espera 1 minuto.", "Conéctate, en la terminal A (te quedas sin internet):"), co("nmcli con up carrito\nros2 daemon stop\ncd ~/Documentos/proyectos/Robótica/carrito"),
     *ch("Sube el código nuevo. <b>Es obligatorio</b>: hoy hubo cambios después de la última copia."), co("./carro.sh subir"), p("Deben salir <b>7 líneas que empiezan con OK</b>; después lista unas carpetas. Tarda 1 a 2 minutos."),
     h1("2. Calibrar, con las ruedas en el aire"), *ch("Sube el carro a una base. Deja 1 m libre adelante y atrás, a la altura del LiDAR.", "Corre:"), co("./carro.sh calibrar"),
     tb([["Te pregunta", "Qué haces"], ["¿Cuatro ruedas en el aire?", "Escribe <b>aire</b>"], ["¿Apuntan a la izquierda?", "Mira las ruedas delanteras. Izquierda = la del carro viendo al frente"],
         ["¿Giraron hacia adelante?", "s o n"], ["Reversa", "Nada: él sube la fuerza poco a poco"], ["Giro de 90°", "Enter, y gira el carro 90° a la izquierda en 6 segundos"]], [5.5, 11.5]),
     p("<b>Anota el valor reverse_offset</b>: va en el reporte. Lo esperado es 0.10 o 0.12. Si dice que las ruedas no giraron, revisa batería e interruptor."),
     h1("3. Mapear"), *ch("Pon el carro en el piso. <b>Marca con cinta su posición y dirección</b>: ahí es el punto (0, 0)."), p("<b>Terminal A.</b> Repite estado hasta que diga ORB OK:"), co("./carro.sh mapear lab\n./carro.sh estado"), p("<b>Terminal B:</b>"), co("cd ~/Documentos/proyectos/Robótica/carrito\n./carro.sh rviz"),
     p("<b>Terminal C:</b>"), co("mando max_speed:=0.12"), no("<b>Nunca abran mando sin max_speed</b>: por defecto va a 0.6 m/s. Para moverse: mantener L1 y apretar R2. La reversa del mando puede no tener fuerza."),
     *li("Empieza a manejar en cuanto diga ORB OK. Quieto también guarda fotos y se hace lento.", "Despacio, con curvas amplias. <b>Recorre cada pasillo de ida y de regreso.</b>", "Pasa otra vez por lugares ya vistos.", "Termina exactamente en la marca de inicio."),
     p("<b>¿Quedó bien?</b> Con el carro en la marca, <b>./carro.sh estado</b> muestra su posición:"),
     tb([["Qué ves", "Decisión"], ["A menos de 15 cm de (0, 0) y paredes limpias en RViz", "Mapa bueno. Anota la posición: va en el reporte"], ["Más de 15 cm, o paredes dobles", "Mapear de nuevo, con <b>otro nombre</b>: lab2"]], [8.5, 8.5]),
     *ch("Cierra mando con Ctrl+C en la terminal C.", "Guarda, en la terminal A. Debe decir <b>mapa guardado</b> y <b>ORB-SLAM3 detenido</b>:"), co("./carro.sh terminar\n./carro.sh traer"),
     no("No repitan un nombre de mapa: el plano del LiDAR se sobrescribe. Si usan lab2, va también en navegar lab2, y al final de metas y evaluar_carro: --mapa lab2."),
     h1("4. Primeras metas"), *ch("Carro en la marca de inicio. <b>mando cerrado.</b>"), p("<b>Terminal A.</b> Repite estado hasta ver ORB OK y LiDAR de 0.7 o más:"), co("./carro.sh navegar lab\n./carro.sh estado"), p("<b>Terminal B</b>, si cerraste RViz:"), co("cd ~/Documentos/proyectos/Robótica/carrito\n./carro.sh rviz"),
     p("<b>Terminal D</b>, siempre después de navegar, y déjala abierta. Debe decir <b>Carro a la vista. Navegación lista.</b>"), co("cd ~/Documentos/proyectos/Robótica/carrito\n./carro.sh freno"), p("En RViz: botón <b>2D Goal Pose</b>, clic en el destino y arrastrar hacia donde debe mirar. Una por una:"),
     tb([["Prueba", "Debe pasar"], ["1 m derecho al frente", "Llega y se detiene. <b>Si algo se ve raro, ENTER en freno</b>"], ["3 m con una curva", "Sigue la línea verde"], ["Un punto detrás del carro", "Maniobra en reversa"], ["Un punto lejano del hall", "Llega solo"]], [6, 11]),
     h1("5. Medir 20 metas"), *ch("Terminal C: con <b>mando max_speed:=0.12</b> lleva el carro a un lugar. Marca en el piso el <b>centro del eje trasero</b>.", "Terminal A: guárdalo, y repite hasta tener 10 puntos (p1 a p10):"), co("./carro.sh metas guardar p1"),
     *ch("<b>Cierra mando</b> en C. D sigue con freno abierto.", "Mide, en la terminal A. Córrelo dos veces: 20 metas."), co("./carro.sh metas probar p1 p2 p3 p4 p5 p6 p7 p8 p9 p10"),
     p("Al llegar te pide los centímetros entre la marca y el centro del eje trasero. También se guardan las fallas: <b>no borren intentos malos</b>."),
     h1("6. Obstáculo sorpresa y video"), *ch("Manda una meta de 4 m o más y pon la caja a media ruta. Debe parar, retroceder y rodearla.", "Graba 3 metas <b>sin cortes</b>, con la pantalla y el carro en cuadro.", "Graba la pantalla con RViz.", "El guion está en reporte/GUION_VIDEO_Y_DEMO.md."),
     h1("7. Guardar y salir"), co("./carro.sh terminar\n./carro.sh traer\n./carro.sh restaurar\npython3 evaluar_carro.py --mapa lab\nnmcli con up wls-Robotica"), p("Los números y figuras quedan en <b>reporte/figuras</b>."),
     h1("Si algo falla"), tb([["Síntoma", "Qué hacer"], ["No conecta o ros2 no muestra nada", "Revisa el WiFi, ros2 daemon stop, carro encendido"], ["Dice EKF esperando, ORB perdido, o El carro no sabe dónde está", "No se ubica: llévalo a la marca, viendo hacia donde empezó"],
        ["LiDAR menor a 0.5", "Cambió el lugar o el mapa salió mal: mapear de nuevo"], ["SIN RUTA", "Meta sin explorar o a menos de 25 cm de un obstáculo"], ["Estado dice OTRO NODO manda velocidad", "Cierra mando"], ["No retrocede", "Repite calibrar"],
        ["Se va al lado contrario", "ENTER en freno y repite calibrar"], ["Se para a 70 cm de una pared", "Normal: es el freno de fábrica"], ["TrackRGBD mayor a 66 seguido", "Cambia orb_features a 1000 en orbslam3/ros2/orbslam3_ros2/config/orbslam3.yaml, corre subir y mapea otra vez"]], [6, 11]),
     PageBreak(), h1("Hoja para anotar"), p("reverse_offset: ________    Posición al volver a la marca: x ______ y ______ ángulo ______    Batería: ______ V"),
     p("Tamaño del hall: ______ × ______ m    TrackRGBD más alto manejando: ______ ms"),
     tb([["#", "Punto", "¿Llegó?", "Error (cm)", "Segundos", "Notas"]] + [[i, "", "", "", "", ""] for i in range(1, 21)], [1, 3, 2.2, 2.5, 2.3, 6])]
hacer("1_GUIA_LABORATORIO.pdf", "Guía del laboratorio", s)

# ================================================================= REPORTE DE IMPLEMENTACIONES
F = "/tmp/guia_figs"; os.makedirs(F, exist_ok=True); plt.rcParams.update({"font.size": 8})
fig, ax = plt.subplots(figsize=(6.4, 2.5)); v = np.linspace(-.5, .5, 400); c = np.where(abs(v) < .05, 0, v * 189.4 + 21)
ax.plot(v, c, lw=2); ax.axhline(0, color="k", lw=.6); ax.plot([.16, -.16, -.38], [51.3, -9.3, -51], "o", color="tab:red"); ax.grid(alpha=.3)
for x, y, t in ((.16, 51, "adelante 0.16: +51"), (-.16, -9, "reversa 0.16: solo −9"), (-.38, -51, "compensada: −51")): ax.annotate(t, (x, y), xytext=(6, -11), textcoords="offset points")
ax.set_xlabel("velocidad pedida (m/s)"); ax.set_ylabel("orden al motor"); fig.tight_layout(); fig.savefig(F + "/pwm.png", dpi=170); plt.close(fig)
f = lambda *a: os.path.join(R, *a)
s = [Paragraph("Qué hicimos y cómo funciona", T), Paragraph("Reporte de implementaciones · Proyecto final AutoMiny · 2 de diciembre de 2026", SU),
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
     h2("Filtro EKF · ekf.py y ekf_node.py"), p("Promedia según la confianza. Primero <b>predice</b> con ruedas y giroscopio (rápido, pero se desvía). Luego <b>corrige</b> con cámara y LiDAR. Una medida demasiado rara para ser verdad se rechaza (prueba de Mahalanobis al 99.9 %)."),
     h2("Árbitro LiDAR · scanmatch.py"), p("Pone los puntos del LiDAR sobre el mapa y califica de 0 a 1 qué tan bien caen en las paredes. Además ajusta la posición. Si ORB-SLAM3 insiste 15 veces en que el carro está en otro lado, solo se le cree si ahí el LiDAR cuadra mejor."),
     h2("Rejilla · grid.py y mapper_node.py"), p("Cada rayo del LiDAR dice: lo que cruzó está libre, donde pegó está ocupado. Con muchos rayos, cada cuadrito acumula evidencia. Solo se actualiza si el carro está seguro de dónde está."),
     h2("Planificador RRT* · rrt_star.py y planner_node.py"), p("Engorda los obstáculos 25 cm (para tratar al carro como un punto), lanza ramas al azar hasta la meta y reacomoda las ramas si halla un camino más corto. Mejora durante 1.5 s y redondea esquinas a 60 cm, porque el carro no gira en su lugar."),
     h2("Seguidor · follower_node.py"), p("Calcula cuánto girar el volante para alcanzar el punto de 40 cm adelante: κ = 2y/L², δ = atan(0.255·κ). Va a 0.24 m/s. Si algo lo bloquea 2 s, retrocede 50 cm y pide otra ruta (hasta 4 veces). Si la meta está atrás, da vuelta en tres tiempos."),
     h2("Otras herramientas"), tb([["Archivo", "Qué hace"], ["vigilante_node.py", "A bordo: si dejan de llegar órdenes 0.5 s, detiene el carro"], ["freno.py", "Botón de alto en la laptop"], ["calibrar.py", "Mide signos, fuerza de reversa y giroscopio"], ["metas_carro.py", "Guarda puntos con nombre y mide errores"], ["registro_node.py", "Graba cada recorrido"], ["evaluar_carro.py", "Saca tablas y figuras"],
        ["carro.sh", "Un solo comando para todo"], ["yolo_camara.py", "Detecta personas cerca (PyTorch) y avisa para frenar"], ["carrito_ps5", "Manejo con el mando"], ["simulacion/", "Gazebo: mundo, carro y pruebas"], ["mapa3d/", "RTAB-Map: mapa 3D, respaldo"]], [5, 12]),
     h1("3. Qué cambió de Gazebo al carro"), p("Leímos los sensores y el código del carro antes de moverlo. Esto habría fallado:"),
     tb([["Problema", "Cómo lo supimos", "Corrección", "Prueba"], ["El LiDAR ve partes del carro y bloquea la reversa", "Barrido real: puntos a 0.18 y 0.23 m", "lidar.py ignora lo que está a menos de 25 cm, salvo al frente", "Prueba automática"],
         ["Reversa sin fuerza", "Código del carro: orden = 189.4·v + 21", "Se suma reverse_offset", "Simulado: de 1 a 8 metas de 8"], ["Contaba doble el giro", "Ruedas e IMU a 100 Hz sin sincronizar", "Solo giroscopio si está vivo", "Cálculo: error de 4 a 16 %"],
         ["Guarda la última velocidad", "No vimos un corte en el código del NUC", "vigilante a bordo", "Se detuvo en 0.5 a 0.6 s"], ["No guardaba el mapa", "Falló en la prueba real", "La señal va directo al nodo", "Guardó y recargó"],
         ["La WiFi se satura", "Mapa 640 kB/s; cámara en RViz 14 MB/s", "Mapa recortado; RViz sin cámara", "Falta verlo en el carro"], ["Seguía andando sin LiDAR", "Lectura del código", "Se detiene a los 0.6 s", "0.63 s"]], [3.7, 4.6, 5, 3.7]),
     im(F + "/pwm.png", 13, "Orden al motor según el código del carro. En reversa, el +21 resta en vez de ayudar."),
     h1("4. Resultados"), h2("En Gazebo (hecho en casa)"),
     tb([["Prueba", "Resultado"], ["Mapear 107 m", "Error típico del filtro 2.6 cm (RMS); ruedas solas 2.3 m"], ["20 metas, 145 m", "20 de 20; 3.4 cm en promedio, 6.7 la peor; 37 s por meta"], ["ORB-SLAM3 solo, navegando", "Se equivocó hasta 4.7 m; el filtro nunca más de 12.4 cm"], ["Caja sorpresa", "2 de 2"]], [5, 12]),
     im(f("simulacion/resultados/navegacion_20_metas/trayectorias.png"), 16.5, "20 metas en Gazebo. Derecha: error en escala logarítmica. Los picos son de ORB-SLAM3."),
     h2("En el carro, sin moverlo"), tb([["Prueba", "Resultado"], ["Compilar en Humble y pruebas sin ROS", "7 de 7"], ["Navegar con carro simulado dentro del NUC", "8 de 8; error medio del filtro 1.7 cm"], ["ORB-SLAM3 con cámara real", "17 a 28 ms por imagen al inicio (límite 66)"], ["Guardar, cargar y ubicarse", "A la primera, en (0.00, 0.00); LiDAR 0.91 a 0.93"]], [7, 10]),
     h2("Frenos, probados en la laptop con datos falsos"), tb([["Situación", "Se detuvo en"], ["Obstáculo a 45 cm", "0.08 s"], ["Persona cerca (YOLO)", "0.10 s"], ["Sin posición", "0.55 s"], ["Sin LiDAR", "0.63 s"], ["Seguidor muerto de golpe", "0.60 s"], ["Mando cortado", "0.50 s"]], [8, 5]),
     h1("5. Lo que NO está probado"), *li("<b>El carro no se ha movido</b> con este código. No hay metas reales todavía.", "El valor de la reversa sale de una fórmula; la calibración lo confirma o lo corrige.", "No se repitió Gazebo después de las correcciones.", "El árbitro ayuda, pero no hace milagros: en un mundo muy repetitivo el error llegó a 1.26 m.",
        "La orientación final no es precisa (28° en promedio en Gazebo). La guía solo pide el punto.", "En una sesión larga y quieta hubo imágenes de 32 a 126 ms. Causa probable: siguió guardando fotos clave sin moverse."),
     h1("6. Preguntas que pueden hacer los asesores"),
     tb([["Pregunta", "Respuesta corta"], ["¿Por qué no solo ORB-SLAM3?", "Da puntos sueltos, no dice por dónde se puede pasar, y puede saltar a un lugar falso"], ["¿Por qué no solo LiDAR?", "Un plano se parece en muchos lugares. La cámara reconoce mejor dónde arrancó"], ["¿Qué hace el Kalman?", "Predice con ruedas y giroscopio, y corrige con cámara y LiDAR según su confianza"],
        ["¿Y si ORB-SLAM3 se pierde?", "Sigue con ruedas, giroscopio y LiDAR contra el mapa"], ["¿Por qué RRT* y no A*?", "Recorre bien espacios grandes y mejora con el tiempo. Redondeamos las esquinas para el radio del carro"], ["¿Dónde usan cuaterniones?", "En todos los mensajes de orientación; el filtro 2D usa el ángulo"],
        ["¿Dónde está PyTorch?", "YOLO, para frenar ante personas"], ["¿Cómo saben que mide bien?", "En Gazebo, contra la posición verdadera. En el carro, con cinta métrica"], ["¿Usa marcas?", "No. La cinta del piso es solo para que nosotros midamos"], ["¿Usaron IA?", "Sí, y se declara en el reporte"]], [5.3, 11.7]),
     h1("7. Dónde está cada cosa"), co("carro.sh                        comando principal\nevaluar_carro.py                métricas del carro\nnavegacion_slam/carrito_nav/    filtro, mapa, planificador, seguidor, frenos, pruebas\norbslam3/                       ORB-SLAM3 y su nodo\nsimulacion/                     Gazebo y resultados\nyolo/  mapa3d/  ros2_ws_src/    personas, mapa 3D, mando y mensajes\nreporte/                        reporte IEEE, guion del video y plan de la demo\nguias/                          estas guías")]
hacer("2_REPORTE_IMPLEMENTACIONES.pdf", "Qué hicimos y cómo funciona", s)
