"""Slides de la PRESENTACIÓN FINAL ante el jurado, en un solo HTML que abre sin internet.
  python3 generar_slides.py [salida_para_artifact.html]      ->  SLIDES_PRESENTACION_FINAL.html
Guía para el equipo: la víspera, el montaje, las terminales (cámara, ORB-SLAM3, YOLO, tablero...), la demo de 20 minutos
minuto a minuto, qué decir, preguntas del jurado y qué hacer si algo falla. Actualizada el 10 de diciembre de 2026.
"""
import base64, html, os, sys
G = os.path.dirname(os.path.abspath(__file__))
E = html.escape
CD = "cd ~/Documentos/proyectos/Robótica/carrito"
TERM = {"A": "Comandos", "B": "RViz", "C": "Mando", "D": "ALTO", "E": "Cámara", "F": "ORB-SLAM3", "G": "Tablero", "H": "YOLO", "I": "Monitor"}
ETAPAS = [("0", "La presentación", ""), ("1", "La víspera", "11-dic"), ("2", "Montaje", "30 min antes"), ("3", "Las vistas", "terminales"),
          ("4", "La demo", "20 min"), ("5", "Qué decir", ""), ("6", "Preguntas", ""), ("?", "Si algo falla", "")]
S, n_chk = [], [0]


def fig(n, pie=""):
    f = os.path.join(G, "figs", n)
    if not os.path.exists(f):
        return '<figure class="fig"><div class="falta">Falta %s</div></figure>' % n
    if n.endswith(".svg"):
        cuerpo = open(f, encoding="utf-8").read()
        cuerpo = cuerpo[cuerpo.index("<svg"):]
    else:
        mime = "image/png" if n.endswith(".png") else "image/jpeg"
        cuerpo = '<img alt="%s" src="data:%s;base64,%s">' % (E(pie), mime, base64.b64encode(open(f, "rb").read()).decode())
    return '<figure class="fig">%s%s</figure>' % (cuerpo, "<figcaption>%s</figcaption>" % pie if pie else "")


def t(letra, cmd):
    return ('<div class="term t%s"><div class="barra"><b>%s</b> %s<button type="button" class="copia">Copiar</button></div>'
            '<pre><code>%s</code></pre></div>' % (letra, letra, TERM[letra], E(cmd)))


def sale(txt):
    return '<div class="sale"><span>Debe salir</span><pre>%s</pre></div>' % E(txt)


def chk(*items):
    o = ""
    for x in items:
        n_chk[0] += 1
        o += '<label class="chk"><input type="checkbox" id="c%d"><span>%s</span></label>' % (n_chk[0], x)
    return '<div class="chks">%s</div>' % o


p = lambda x: "<p>%s</p>" % x
ojo = lambda x: '<p class="ojo"><b>Ojo.</b> %s</p>' % x
alto = lambda x: '<p class="peligro"><b>Cuidado.</b> %s</p>' % x
di = lambda x: '<p class="di"><b>Qué decir.</b> %s</p>' % x
lista = lambda *x: "<ul>%s</ul>" % "".join("<li>%s</li>" % i for i in x)
L = lambda k: "<b class='l%s'>%s</b>" % (k.lower(), k)


def tabla(cab, *filas):
    return '<div class="tw"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (
        "".join("<th>%s</th>" % c for c in cab), "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % c for c in f) for f in filas))


def slide(et, titulo, izq, der="", clase=""):
    S.append((et, titulo, izq, der, clase))


# ============================================================== 0. LA PRESENTACIÓN
ruta = '<ol class="ruta">%s</ol>' % "".join("<li><b>%s</b><span>%s</span><em>%s</em></li>" % e for e in ETAPAS[1:])
slide("0", "Presentación final: guía del equipo",
      p("Demostración ante el jurado el <b>12 de diciembre de 2026</b>. El reporte y el video se entregan ese mismo día, <b>a las 7 am</b>.")
      + tabla(("Lo que pide la guía del proyecto", "Cómo lo cumplimos"),
              ("Sistema <b>completamente autónomo</b>", "Todo corre dentro del carro; la laptop solo mira, manda metas y tiene el freno"),
              ("Los asesores piden <b>en vivo</b> ir a un punto del mapa", "Clic en RViz (2D Goal Pose) o <code>./carro.sh metas ir X Y</code>"),
              ("Toda la sala del Laboratorio de Robótica", "Mapa lab8 (7-dic, con YOLO), probado yendo solo a 11 de 11 marcas el 8-dic"),
              ("Demostración de <b>20 minutos como máximo</b>", "Guion minuto a minuto en la etapa 4"))
      + p("Avanza con <kbd>←</kbd> <kbd>→</kbd>. Las casillas se quedan marcadas en esta computadora."), ruta, "portada")
slide("0", "Lo más importante: cómo detenerlo",
      tabla(("Si el carro…", "Haz esto"), ("va solo a una meta", "<b>ENTER</b> en la terminal roja " + L("D")),
            ("está mapeando solo (explorar)", "<b>ENTER</b> en " + L("D") + ": detiene <b>y pausa</b> la exploración; no vuelve a arrancar sola"),
            ("lo manejas con el mando", "<b>Suelta L1</b>"), ("hace algo raro", "<b>Levántalo</b>"))
      + alto("Siempre hay una persona junto al carro, lista para levantarlo. También durante la demo, aunque el jurado esté mirando.")
      + p("Además se detiene solo: si algo queda a unos <b>20 cm al frente</b> (o unos 40 cm atrás al retroceder), si pierde su posición o el LiDAR, o si deja de recibir órdenes medio segundo."),
      fig("f_paro.svg"))
slide("0", "Qué vamos a demostrar",
      lista("<b>Mapa sin marcas:</b> la cámara (ORB-SLAM3) reconoce el lugar, el LiDAR mide las paredes y YOLO marca los muebles que el LiDAR no ve.",
            "<b>Se ubica solo</b> en el mapa guardado, aunque lo carguen con la mano a otro lugar.",
            "<b>Va solo a cualquier punto</b> que pidan los asesores: busca una ruta (RRT*) y la sigue (pure pursuit).",
            "<b>Es seguro:</b> frena ante obstáculos y personas, retrocede y busca otra ruta.",
            "<b>Nuevo:</b> también puede <b>hacer el mapa solo</b>, sin mando (mapeo autónomo por fronteras).")
      + di("«Es un carro de tipo automóvil: no gira en su lugar. Todo lo que van a ver lo decide el carro; nosotros solo le decimos a dónde ir.»"),
      fig("f_idea.svg"))
slide("0", "Quién hace qué y qué llevar",
      tabla(("Quién", "Qué hace durante la demo"), ("Persona 1", "La laptop: terminales " + L("A") + ", " + L("B") + " y " + L("D") + " (el freno, siempre con el cursor)"),
            ("Persona 2", "<b>Junto al carro, siempre.</b> Pone la caja sorpresa"), ("Persona 3", "Habla con el jurado y abre las vistas (" + L("E") + " a " + L("H") + ")"),
            ("Persona 4, si hay", "Mide con cinta y graba"))
      + chk("Laptop cargada y su cargador", "Batería del carro cargada (y la de repuesto)", "Mando de PS5 y su cable", "Cinta métrica y cinta adhesiva",
            "Caja de unos 40 cm (obstáculo sorpresa)", "Impresas: COMANDOS_PRESENTACION_FINAL.txt y la guía en PDF"),
      fig("f_llevar.svg"))

# ============================================================== 1. LA VÍSPERA
slide("1", "Instala la versión final", p("Con internet (WiFi <b>wls-Robotica</b>) trae la versión final; luego, en el WiFi del carro, súbela.")
      + t("A", CD + "\ngit switch mapeo-autonomo\ngit pull")
      + t("A", "nmcli con up carrito\nros2 daemon stop\n./carro.sh subir")
      + alto("Sin <code>subir</code> el carro se queda con la versión del 10-dic en la mañana (25 cm), con la que se pegaba a los objetos."),
      sale("OK test_lidar_no_ve_al_propio_carro\nOK test_mapa_recortado_igual_al_completo\nOK test_rrt_star_esquiva_pared\nOK test_rrt_meta_inalcanzable\n"
           "OK test_rejilla_con_lidar_simulado_y_guardado\nOK test_ekf_fusiona_y_rechaza_atipicos\nOK test_scanmatch_corrige_pose_y_detecta_pose_falsa\n"
           "OK test_inaccesible_silla_vista_con_profundidad\nOK test_fronteras_y_grupos\nOK test_candidata_va_a_la_puerta_y_no_al_pasillo_angosto\n"
           "OK test_meta_vetada_y_frontera_descubierta\nOK test_explora_hall_completo_sin_ros")
      + chk("Salieron <b>12</b> líneas con OK") + p("<b>¿Sale «!!!! … NO COMPILÓ»?</b> Se quedó la versión anterior, que funciona. Toma foto del error."), "ancha")
slide("1", "Ensayo general", p("Igual que el día de la demo, con el mapa <b>lab8</b> y el carro en la marca de inicio:")
      + t("A", "./carro.sh navegar lab8\n./carro.sh estado") + t("D", CD + "\n./carro.sh freno")
      + t("A", "./carro.sh metas ir m9 --mapa lab8\n./carro.sh metas ir m14 --mapa lab8\n./carro.sh metas ir m2 --mapa lab8"),
      chk("<code>estado</code> dice <b>ORB OK</b> y LiDAR de <b>0.7 o más</b>", "Llegó a las 3 marcas (mide con cinta desde la cruz)",
          "Probé el <b>ENTER</b> del freno a media ruta", "Probé la caja sorpresa", "Probé YOLO con una persona enfrente",
          "Abrí todas las vistas de la etapa 3 al menos una vez", "Respaldo: <code>./carro.sh traer</code>", "Baterías cargando toda la noche")
      + ojo("Las marcas m1 a m17 siguen en el piso desde el 8-dic. Si alguien las quitó, guarda puntos nuevos: <code>./carro.sh metas guardar p1 --mapa lab8</code>."))
slide("1", "Decide el mapa de la demo",
      tabla(("Si en el ensayo…", "Usen"),
            ("Se ubicó (LiDAR ≥ 0.7) y llegó a las marcas", "<b class='bien'>lab8</b>. No toquen nada más"),
            ("LiDAR menor a 0.6 o no se ubica: movieron muebles", "Un mapa nuevo, <b>lab9</b>. Con mando (la forma probada, ~10 min) o solo con <code>explorar</code> si ya lo probaron"),
            ("El mapa nuevo dice «ORB-SLAM3 SE PERDIÓ»", "Repítanlo con otro nombre (lab10), más despacio"))
      + p("Con un mapa nuevo: guarden 3 o 4 puntos con nombre para la demo (<code>metas guardar p1 --mapa lab9</code>) y usen <code>--mapa lab9</code> en todo."),
      t("A", "# mapa nuevo con el mando (terminal C: mando max_speed:=0.12)\n./carro.sh mapear lab9\n./carro.sh terminar\n\n# o el mapa nuevo SOLO (sin mando)\n./carro.sh explorar lab9\n./carro.sh explorar ver\n./carro.sh terminar"))
slide("1", "Prueben el mapeo autónomo", p("Probado en simulación (5 cuartos: 99.9 % del área) y <b>una vez en el carro (10-dic): mapeó el laboratorio solo en 5.5 min</b> (32 m). El regreso se atoró y ya se corrigió: pruébenlo otra vez la víspera, con las puertas cerradas.")
      + chk("<b>Puertas cerradas</b> (o tapadas con pared virtual: en RViz, <b>Publish Point</b> en cada orilla)", "Mando cerrado; freno " + L("D") + " abierto",
            "Carro en una marca nueva, con espacio alrededor")
      + t("A", "./carro.sh explorar prueba1\n./carro.sh explorar ver\n./carro.sh explorar pausar\n./carro.sh explorar continuar\n./carro.sh terminar"),
      lista("Va solo a las <b>fronteras</b> (orilla entre lo conocido y lo que falta). En RViz: naranja = fronteras, azul = metas posibles, verde = la meta, rojo = vetadas.",
            "Si no quedan fronteras, <b>regresa por el mismo camino en sentido contrario</b> (así ORB-SLAM3 ve los pasillos en los dos sentidos) y guarda.",
            "Si en el regreso no encuentra camino, espera y reintenta 3 veces; si no, <b>se pausa</b> con el mapa ya guardado. También se pausa si ORB-SLAM3 se pierde 3 veces o si queda atorado.")
      + ojo("Solo entra a la demo (etapa 4, minuto 16) si aquí funcionó. Si no, se muestra la figura del simulador."), "ancha")

# ============================================================== 2. MONTAJE
slide("2", "Prende y conéctate", chk("Enciende el carro y espera 1 minuto", "Carro en la <b>marca de inicio</b> (la cinta del 7-dic), mirando como al mapear")
      + t("A", "nmcli con up carrito\nros2 daemon stop\n" + CD) + sale("Conexión activada con éxito …")
      + ojo("Te quedas sin internet. Ten abierto antes lo que necesites (esta guía ya funciona sin internet)."), fig("f_wifi.svg"))
slide("2", "Arranca la navegación", t("A", "./carro.sh navegar lab8\n./carro.sh estado") + sale("pose (0.00, 0.00, 0°)  …  ORB OK  …  LiDAR 0.93")
      + p("Repite <code>estado</code> hasta ver <b>ORB OK</b> y <b>LiDAR de 0.7 o más</b> (qué tan bien caen las paredes sobre el mapa).")
      + p("<b>¿No sale ORB OK?</b> Gira el carro con la mano unos grados hacia donde miraba al mapear."),
      t("D", CD + "\n./carro.sh freno") + sale("Carro a la vista.  Navegación lista.\n>>> ENTER = ALTO   (Ctrl+C para salir)")
      + chk("Freno " + L("D") + " abierto, a la vista y con el cursor ahí", "Mando cerrado", "YOLO cerrado (con alguien junto al carro, lo frenaría)"), "ancha")
slide("2", "Las terminales de la demo", p("Cada vista en su terminal. Todas empiezan con <code>" + E(CD) + "</code>.")
      + tabla(("Terminal", "Comando", "Qué muestra", "Cuándo"),
              (L("A"), "<code>./carro.sh …</code>", "Comandos: navegar, estado, metas", "Siempre"),
              (L("B"), "<code>./carro.sh rviz</code>", "El mapa, el carro, la ruta; aquí se dan las metas", "Siempre, en grande"),
              (L("D"), "<code>./carro.sh freno</code>", "Botón de alto", "Siempre, a la vista"),
              (L("G"), "<code>./carro.sh tablero</code>", "Cuaterniones, filtro de Kalman, LiDAR, errores", "Siempre, a un lado"),
              (L("E"), "<code>./carro.sh camara</code>", "La cámara del carro en vivo", "Al explicar"),
              (L("F"), "<code>./carro.sh slam</code>", "Lo que ve ORB-SLAM3: los puntos que sigue", "Al explicar"),
              ("3D", "<code>./carro.sh rviz3d</code>", "Nube de puntos y grafo de ORB-SLAM3", "Al explicar; luego ciérralo"),
              (L("H"), "<code>./carro.sh yolo</code>", "YOLO: personas y muebles", "Solo en el minuto de la persona"),
              (L("I"), "<code>./carro.sh monitor</code>", "Alarma si ORB-SLAM3 se pierde", "Solo al mapear"),
              (L("C"), "<code>mando max_speed:=0.12</code>", "Manejar con el mando", "Solo para rescatarlo o mapear a mano"))
      + ojo("Todas las vistas pasan por el WiFi del carro. Abre cámara, ORB-SLAM3 y 3D para explicar y <b>ciérralas antes de mandar metas</b>."), "", "sola")

# ============================================================== 3. LAS VISTAS
slide("3", "RViz: el mapa", t("B", CD + "\n./carro.sh rviz")
      + lista("Gris = no explorado, blanco = libre, negro = paredes. Los <b>muebles que vio YOLO</b> salen con su nombre.",
              "Al mandar una meta: línea <b>verde</b> = la ruta de RRT*; el árbol azul = los caminos que probó.",
              "<b>2D Goal Pose</b>: clic en el destino y suelta (la flecha ya no importa: va solo al punto).",
              "<b>Publish Point</b> en una orilla y luego en la otra = <b>pared virtual</b> (cierra una puerta).",
              "En modo explorar: fronteras naranjas, metas posibles azules, la meta en verde."),
      fig("f_rviz_meta.svg"))
slide("3", "Tablero: cuaterniones y filtro de Kalman", t("G", CD + "\n./carro.sh tablero")
      + p("Corre dentro del carro y se ve en la terminal. Agrándala. Si pide contraseña, está al inicio de <code>COMANDOS_PRESENTACION_FINAL.txt</code>; al escribirla no se ve nada.")
      + di("«ORB-SLAM3 da la orientación como <b>cuaternión</b> (|q| = 1); de ahí sale el ángulo yaw. El <b>filtro de Kalman</b> junta cámara, ruedas, giroscopio y LiDAR; "
           "si una medida es demasiado rara (d² mayor que 16.27, la prueba χ² al 99.9 %), la rechaza. Abajo: qué tanto se separaron las ruedas solas.»"),
      sale("ORB-SLAM3 (cámara RGB-D)   estado: OK\n  cuaternión  w=+0.9617 x=+0.0000 y=+0.0000 z=+0.2743 |q|=1.0000\n  → ángulos   roll=+0.0° pitch=+0.0° yaw=+31.8°\n"
           "FILTRO DE KALMAN EXTENDIDO  x̂ = [x, y, θ]\n  incertidumbre σx= 0.3 cm  σy= 0.3 cm  σθ= 0.2°\n  corrección ORB d² = 0.94 vs χ²(3) = 16.27 → aceptada\n"
           "  LiDAR vs mapa guardado: 0.96\nODOMETRÍA DE RUEDAS  se separó del EKF 0.12 m\nYOLO11 (PyTorch)  persona cerca: no")
      + p("Salir: <kbd>Ctrl</kbd>+<kbd>C</kbd>. Solo escucha: no manda nada al carro."), "ancha")
slide("3", "La cámara y lo que ve ORB-SLAM3", t("E", CD + "\n./carro.sh camara") + t("F", CD + "\n./carro.sh slam")
      + p("Teclas en las dos ventanas: <kbd>f</kbd> pantalla completa, <kbd>q</kbd> o <kbd>Esc</kbd> cerrar.")
      + di("«Estos puntos son esquinas y texturas que ORB-SLAM3 reconoce; el color es la distancia. Con ellos sabe cuánto se movió la cámara y reconoce el lugar al volver.»"),
      ojo("Llegan comprimidas (unas 7 imágenes por segundo): la imagen cruda satura el WiFi. Ciérralas antes de mandar metas.")
      + p("<b>¿Ventana negra?</b> ORB-SLAM3 todavía no arranca o no hay WiFi del carro: revisa <code>./carro.sh estado</code>."))
slide("3", "RViz 3D: la nube y el grafo de ORB-SLAM3", t("B", CD + "\n./carro.sh rviz3d")
      + lista("Nube de puntos 3D del mapa de ORB-SLAM3.", "<b>Keyframes</b> (azul): las fotos clave que guardó al mapear.",
              "<b>Grafo de covisibilidad</b> (verde) y <b>cierres de lazo</b> (rojo): cómo se conectan esas fotos.", "La ruta y el carro, igual que en el RViz normal.")
      + di("«Así se ve el mapa que hizo la cámara. Cuando reconoció un lugar por el que ya había pasado, cerró el lazo (rojo) y corrigió lo acumulado.»"),
      ojo("Es la vista más pesada. Ábrela para explicar y ciérrala; para las metas basta el RViz normal.") + chk("Lo abrí y lo cerré antes de las metas"))
slide("3", "YOLO: personas y muebles", t("H", CD + "\n./carro.sh yolo")
      + lista("YOLO11 con PyTorch, en la laptop, sobre la cámara del carro (unos 30 ms por imagen).",
              "<b>Persona cerca:</b> avisa al carro y este se detiene.", "<b>Muebles</b> (sillas, mesas): con la profundidad de la cámara los marca como inaccesibles; salen con nombre en RViz."),
      alto("Ciérralo mientras van a las metas de los asesores: con la persona que cuida el carro enfrente, YOLO lo detiene.")
      + p("Ábrelo solo en el minuto de la persona (etapa 4) y luego <kbd>Ctrl</kbd>+<kbd>C</kbd>.") + p("<b>Dice que no encuentra el entorno?</b> Debe existir <code>~/venvs/yolo_ros</code> en la laptop."))
slide("3", "Monitor y mando: solo si hacen falta", t("I", CD + "\n./carro.sh monitor") + p("Al mapear (con mando o solo): en <b>ROJO</b> si ORB-SLAM3 se está perdiendo o si van muy rápido, y qué muebles lleva YOLO.")
      + t("C", "mando max_speed:=0.12") + lista("Mantén <b>L1</b>; <b>R2</b> avanza, <b>L2</b> retrocede, stick izquierdo gira.", "Al soltar L1 el mando se calla: ya no estorba a la navegación."),
      alto("Nunca abras <code>mando</code> sin <code>max_speed:=0.12</code>.") + ojo("Para la demo, el mando solo sirve para rescatar el carro si queda atorado. Ciérralo después.")
      + fig("f_mando.svg"))

# ============================================================== 4. LA DEMO
slide("4", "El plan de 20 minutos",
      tabla(("Minuto", "Qué", "Quién / dónde"),
            ("Antes", "Carro en la marca, <code>navegar lab8</code>, ORB OK y LiDAR ≥ 0.7; " + L("B") + ", " + L("D") + " y " + L("G") + " abiertas", "Persona 1"),
            ("0–3", "Explicar el sistema (diagrama)", "Persona 3"),
            ("3–5", "Que vean que sabe dónde está: tablero, cámara, ORB-SLAM3, 3D", L("G") + " " + L("E") + " " + L("F") + " 3D"),
            ("5–7", "Una meta conocida: una marca del piso", L("A")),
            ("7–14", "<b>Los puntos que pidan los asesores</b>", L("B") + " o " + L("A")),
            ("14–16", "Caja sorpresa y persona frente al carro (YOLO)", "Persona 2, " + L("H")),
            ("16–18", "Opcional: el carro mapea solo (si funcionó en el ensayo)", L("A") + " " + L("B")),
            ("18–20", "Resultados y preguntas", "Persona 3"))
      + ojo("Lo que más cuenta son los minutos 7 a 14: que el carro vaya solo a donde pidan. Si algo se atrasa, recorten los minutos 3–5 y 16–18."), "", "sola")
slide("4", "Minutos 0–3: explica el sistema",
      lista("<b>¿Dónde estoy?</b> ORB-SLAM3 (cámara) reconoce el lugar.", "<b>¿Seguro?</b> Un filtro de Kalman junta cámara, ruedas, giroscopio y LiDAR. El LiDAR es el árbitro: si la cámara dice un disparate, la contradice.",
            "<b>¿Qué hay alrededor?</b> Un plano de cuadritos de 5 cm: libre, ocupado o desconocido; YOLO agrega los muebles que el LiDAR no ve.",
            "<b>¿Por dónde voy?</b> RRT* busca una ruta libre y la suaviza, porque el carro no gira en su lugar.", "<b>¿Cómo manejo?</b> Pure pursuit: persigue un punto 40 cm adelante en la ruta.")
      + di("«Probamos todo primero en Gazebo y luego en el carro. En el carro encontramos diferencias que la simulación no mostraba; les contamos algunas al final.»"),
      fig("f_idea.svg"))
slide("4", "Minutos 3–5: que vean que sabe dónde está",
      chk("Tablero " + L("G") + ": cuaternión y filtro de Kalman en vivo", "Cámara " + L("E") + " y ORB-SLAM3 " + L("F") + ": los puntos que sigue",
          "RViz 3D: la nube y el grafo (y ciérralo)", "Cierra " + L("E") + ", " + L("F") + " y el 3D antes de seguir")
      + p("<b>Opcional, si hay tiempo:</b> Persona 2 levanta el carro y lo pone un metro a un lado. En RViz el carro brinca a su nuevo lugar: ORB-SLAM3 se reubicó y el LiDAR lo confirmó."),
      di("«Las ruedas solas se equivocan metros en una vuelta; por eso hace falta el SLAM. Aquí el filtro tiene una incertidumbre de milímetros.»"))
slide("4", "Minutos 5–7: una meta conocida", t("A", "./carro.sh metas ir m9 --mapa lab8")
      + sale("Meta (-1.50, -5.33, sin orientación). El carro está en (0.00, 0.00, 0°).\n   Plan: … m por la ruta …\n   siguiendo: meta a 1.20 m, v=0.09 …\nLLEGO en 40 s")
      + p("Las marcas m1 a m17 están en el piso. Al llegar, Persona 4 muestra con la cinta que el <b>eje trasero</b> quedó sobre la cruz."),
      fig("f_lab8_marcas.png", "Mapa lab8 y las 17 marcas. Azul: el recorrido que hizo solo el 8-dic, de m6 a m17 (11 de 11)."))
slide("4", "Minutos 7–14: los puntos que pidan los asesores",
      p("<b>Forma 1, la más clara: en RViz.</b> Que el asesor señale el lugar en la pantalla o en el piso; Persona 1 da <b>2D Goal Pose</b> ahí.")
      + p("<b>Forma 2: con coordenadas</b>, en metros desde la marca de inicio: <b>x</b> hacia donde miraba el carro al empezar, <b>y</b> a su izquierda.")
      + t("A", "./carro.sh metas ir 2.0 -3.5")
      + chk("El punto está en zona <b>blanca</b> del mapa", "A más de 30 cm de paredes y muebles", "Persona 2 junto al carro; Persona 1 con el cursor en " + L("D")),
      di("«La línea verde es la ruta de RRT*; el árbol azul, los caminos que probó. Va despacio, unos 15 cm por segundo, porque la cámara necesita ver bien.»")
      + tabla(("Si responde…", "Qué pasa y qué decir"), ("SIN RUTA", "El punto está pegado a algo o sin explorar: pidan uno a 30 cm"),
              ("Se detiene y retrocede", "Vio algo muy cerca: retrocede, vuelve a planear y sigue (normal)"),
              ("Da una vuelta en tres tiempos", "La meta quedó atrás y no puede girar en su lugar (normal)"))
      + ojo("Todas las metas van solo al <b>punto</b>: la flecha de 2D Goal Pose ya no obliga a llegar con esa orientación (así fue el 11 de 11 del 8-dic). La guía del proyecto pide el punto."), "ancha")
slide("4", "Minutos 14–16: caja sorpresa y persona",
      p("<b>Caja:</b> manda una meta de 3 m o más; cuando ya vaya andando, Persona 2 pone la caja a media ruta.")
      + chk("Se detuvo antes de tocarla", "Retrocedió y buscó otra ruta", "La rodeó y llegó")
      + p("<b>Persona:</b> abre YOLO, manda una meta y que alguien se pare enfrente. Luego cierra YOLO.") + t("H", CD + "\n./carro.sh yolo")
      + chk("Se detuvo con la persona", "Siguió cuando se quitó", "Cerré YOLO"),
      fig("f_caja.svg"))
slide("4", "Minutos 16–18 (opcional): el carro mapea solo",
      p("<b>Solo si funcionó en el ensayo.</b> Muestra que ya no hace falta manejar con el mando para hacer el mapa.")
      + t("A", "./carro.sh terminar\n./carro.sh explorar demo1\n./carro.sh explorar ver")
      + lista("En RViz: el mapa nuevo crece; naranja = fronteras, verde = a dónde va.", "A los 2 minutos: ENTER en " + L("D") + " (se pausa) y <code>./carro.sh explorar terminar</code>.")
      + di("«Busca la orilla entre lo que ya conoce y lo que no (exploración por fronteras, Yamauchi 1997), va ahí con el mismo planificador y repite. En el carro mapeó este laboratorio solo en cinco minutos y medio; en simulación, 5 cuartos con 99.9 % del área.»")
      + ojo("Para volver a navegar después: <code>./carro.sh terminar</code> y <code>./carro.sh navegar lab8</code> (1 minuto)."),
      fig("f_explorar_sim.png", "Simulación: departamento de 5 cuartos mapeado solo. Rojo: las paredes reales; gris: el mapa que hizo."))
slide("4", "Minutos 18–20: resultados y cierre",
      tabla(("Prueba", "Resultado"), ("Gazebo, 20 metas", "<b>20 de 20</b>, 3.4 cm de error real en promedio"),
            ("Carro, 4-dic (mapa lab3)", "4 de 4 metas"), ("Carro, 8-dic (mapa lab8): fue solo a las marcas", "<b>11 de 11</b>, m7 a m17, sin paradas ni retrocesos"),
            ("Error al llegar (8-dic)", "El carro cree 2.8 cm; el LiDAR contra lo que midió al marcar, 5.3 cm (máx. 13 cm)"),
            ("Mapeo autónomo (simulación)", "99.9 % del área de 5 cuartos, sin mando (11 min con el regreso)"),
            ("Mapeo autónomo en el carro (10-dic)", "El laboratorio en <b>5.5 min</b> y 32 m, sin mando"))
      + di("«La cinta no alcanzó a medir errores tan chicos: la referencia fue el LiDAR, comparando dónde quedó el carro con dónde estaba cuando hicimos la marca.»")
      + p("Cierre: «Gracias. ¿Preguntas?»"), fig("f_lab8_marcas.png"))

# ============================================================== 5. QUÉ DECIR
slide("5", "Del simulador al carro: lo que aprendimos",
      tabla(("En el carro real", "Qué causaba", "Qué hicimos"),
            ("El LiDAR ve partes del propio carro", "La reversa siempre «bloqueada»", "Se ignoran esos puntos"),
            ("La reversa recibe menos fuerza (y en el piso, a veces más)", "No retrocedía / retrocedía brusco", "Compensación calibrada, rampa y tope con la velocidad medida"),
            ("El carro guarda la última velocidad", "Si se cae la WiFi seguiría andando", "Vigilante a bordo: lo detiene en 0.5 s"),
            ("ORB-SLAM3 se perdió en una vuelta rápida", "El mapa quedó partido en dos", "Mapear despacio; aviso en <code>estado</code>"),
            ("Una línea falsa en el mapa del LiDAR", "No pasaba de m11 a m12", "Ruta aprendida: si ya pasó por ahí al mapear, sigue ese camino"),
            ("La gente y la cámara sumaban obstáculos", "Cerraban pasillos y daba vueltas largas", "Al navegar solo el LiDAR corrige el mapa (la gente se borra al moverse)"),
            ("El mando mandaba ceros todo el tiempo", "Avanzaba a tirones con el mando abierto", "El mando se calla sin L1"))
      + di("«La simulación puede ser exacta en geometría y aun así esconder problemas de señales, tiempos y motores.»"), "", "sola")
slide("5", "Qué es nuestro y qué usamos", tabla(("Parte", "De dónde viene"),
            ("ORB-SLAM3", "Librería abierta (Campos et al., 2021). Le corregimos un error de compilación, la recuperación al perderse y que arranque en el mapa guardado"),
            ("Filtro de Kalman, árbitro LiDAR, rejilla, RRT*, seguidor", "<b>Escritos por nosotros</b> en Python (ROS 2)"),
            ("Mapeo autónomo por fronteras", "<b>Nuestro</b>, con la idea de Yamauchi (1997)"),
            ("YOLO11", "Modelo preentrenado (COCO), sin reentrenar; lo usamos en la laptop con PyTorch"),
            ("El carro (AutoMiny)", "Su código de fábrica: motores, sensores y su propio freno de emergencia"))
      + di("«Usamos un asistente de IA para programar y revisar; las decisiones y las pruebas en el carro son nuestras.»"), "", "sola")

# ============================================================== 6. PREGUNTAS
slide("6", "Preguntas probables (1 de 2)", tabla(("Pregunta", "Respuesta corta"),
            ("¿Por qué no solo ORB-SLAM3?", "Da puntos sueltos, no dice por dónde se puede pasar, y a veces salta a un lugar falso: en Gazebo se equivocó hasta 4.7 m y el filtro nunca más de 12 cm"),
            ("¿Por qué no solo LiDAR?", "Un plano se parece en muchos lugares; la cámara reconoce dónde está. El LiDAR mide bien las distancias. Usamos los dos"),
            ("¿Qué hace el filtro de Kalman?", "Predice con ruedas y giroscopio y corrige con cámara y LiDAR; rechaza medidas raras con la prueba χ² (99.9 %)"),
            ("¿Dónde usan cuaterniones?", "ORB-SLAM3 da la orientación 3D como cuaternión; de ahí sacamos el ángulo del carro (el tablero lo muestra)"),
            ("¿Por qué RRT* y no A*?", "Explora bien espacios grandes y mejora la ruta con el tiempo; luego redondeamos las esquinas porque el carro no gira en su lugar"),
            ("¿Qué pasa si ORB-SLAM3 se pierde?", "Sigue con ruedas, giroscopio y LiDAR contra el mapa; si no puede, se detiene")), "", "sola")
slide("6", "Preguntas probables (2 de 2)", tabla(("Pregunta", "Respuesta corta"),
            ("¿Cómo saben que llega bien?", "En Gazebo contra la posición verdadera (3.4 cm). En el carro, marcas en el piso: el 8-dic 11 de 11; el LiDAR dice 5.3 cm en promedio"),
            ("¿Usan marcas o códigos en el piso?", "No. La cinta es solo para que nosotros midamos"),
            ("¿Dónde está la IA / PyTorch?", "YOLO11 en la laptop: frena ante personas y marca muebles que el LiDAR no ve"),
            ("¿Cómo hace el mapa solo?", "Exploración por fronteras: va a la orilla de lo conocido, mira, y repite; al final regresa por el mismo camino. En el carro mapeó el laboratorio en 5.5 min"),
            ("¿Qué no funciona todavía?", "La orientación final no es precisa; RRT* a veces traza curvas más cerradas de lo que gira el carro (en puertas); el mapeo autónomo no se ha probado tanto en el carro"),
            ("¿Qué harían con más tiempo?", "Un planificador que respete el radio de giro desde el principio, y que el mapeo autónomo vuelva a mirar las paredes que vio pocas veces")), "", "sola")

# ============================================================== ?. SI ALGO FALLA
slide("?", "Si algo falla", tabla(("Qué pasa", "Qué hacer"),
            ("<code>ros2</code> no muestra nada / «NO SE VE»", "Revisa el WiFi <b>carrito</b> y corre <code>ros2 daemon stop</code>"),
            ("No sale ORB OK", "Lleva el carro a la marca de inicio, viendo como al mapear; gíralo un poco con la mano"),
            ("LiDAR menor a 0.6", "Movieron muebles: usen el mapa nuevo de la víspera, o muéstrenlo en otra zona"),
            ("SIN RUTA", "Meta pegada a algo o sin explorar: un punto a 30 cm, en zona blanca"),
            ("¡OTRO NODO manda velocidad!", "Cierra el mando (" + L("C") + ")"),
            ("Se detiene y no sigue", "Algo está a menos de 20 cm: quítalo; si no, ENTER en " + L("D") + " y manda la meta otra vez"),
            ("Va y viene en una puerta", "ENTER en " + L("D") + ", sácalo con el mando (L1) y manda la meta otra vez"),
            ("Se detiene con una persona cerca", "Es YOLO: ciérralo"),
            ("explorar: «PAUSADO … atorado»", "Sácalo con el mando y <code>./carro.sh explorar continuar</code>"),
            ("explorar: «no encuentro camino de regreso»", "El mapa ya está guardado: quiten lo que estorbe y <code>explorar continuar</code>, o <code>./carro.sh terminar</code>"),
            ("Batería baja (va lento o no retrocede)", "Cambia la batería; luego <code>navegar lab8</code> otra vez")), "", "sola")
slide("?", "Al terminar", t("A", "./carro.sh terminar\n./carro.sh traer\n./carro.sh restaurar\nnmcli con up wls-Robotica"),
      chk("Dijo «navegación cerrada» y «ORB-SLAM3 detenido»", "Se copiaron los datos a la laptop (<code>traer</code>)", "Cámara restaurada para los demás equipos (<code>restaurar</code>)", "Carro apagado y cargando")
      + p("<b>Entrega: 12 de diciembre, 7 am:</b> reporte (6 a 12 páginas) y video (5 minutos como máximo)."))

CSS = """
/* Plan: instructivo de armado. Una slide por acción; cada terminal tiene letra y color fijos; el rojo solo es ALTO o peligro. */
:root{--bg:#e9eef1;--panel:#fbfcfd;--ink:#14242d;--muted:#51646f;--line:#c5d0d6;--a:#17609c;--b:#1c7a4c;--c:#6a479f;--d:#c0282d;--e:#0e7480;--f:#b4501a;--g:#7a5c00;--h:#a3306f;--i:#4b5b67;--tape:#e3b21c;--ok:#1c7a4c;--car:#2f4350;--floor:#dbe3e7;--code:#14242d;--codefg:#eaf1f4;
--t:Ubuntu,"Segoe UI",system-ui,sans-serif;--m:"Ubuntu Mono","Cascadia Mono",ui-monospace,monospace}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0f1a20;--panel:#182730;--ink:#e6eef2;--muted:#9db0ba;--line:#33464f;--a:#6cb2ee;--b:#63c791;--c:#b79be6;--d:#ff7f7c;--e:#5fc6cf;--f:#f39a62;--g:#e0bd4f;--h:#f08cc0;--i:#a9b8c2;--tape:#f0c74a;--ok:#63c791;--car:#8ba3b0;--floor:#22343e;--code:#0a1216;--codefg:#dfe9ee;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#0f1a20;--panel:#182730;--ink:#e6eef2;--muted:#9db0ba;--line:#33464f;--a:#6cb2ee;--b:#63c791;--c:#b79be6;--d:#ff7f7c;--e:#5fc6cf;--f:#f39a62;--g:#e0bd4f;--h:#f08cc0;--i:#a9b8c2;--tape:#f0c74a;--ok:#63c791;--car:#8ba3b0;--floor:#22343e;--code:#0a1216;--codefg:#dfe9ee;color-scheme:dark}
*{box-sizing:border-box}html,body{height:100%;margin:0}
body{background:var(--bg);color:var(--ink);font:18px/1.5 var(--t);padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
main{max-width:1240px;margin:0 auto;padding-block:22px 96px}
section{display:flex;flex-direction:column;gap:20px}
.et{display:flex;gap:10px;align-items:center;color:var(--muted);font-size:16px}
.et b{display:inline-grid;place-items:center;width:30px;height:30px;border-radius:50%;background:var(--ink);color:var(--bg)}
h1{font-size:clamp(28px,4vw,46px);line-height:1.12;margin:0;text-wrap:balance}
.cols{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:36px;align-items:start}
.ancha .cols{grid-template-columns:minmax(0,1.35fr) minmax(0,1fr)}.sola .cols{grid-template-columns:minmax(0,1fr)}
.col{display:flex;flex-direction:column;gap:14px;min-width:0}
p,ul{margin:0;max-width:62ch}ul{padding-left:1.2em}li+li{margin-top:6px}
code,kbd{font-family:var(--m);background:var(--floor);border-radius:4px;padding:1px 6px;font-size:.95em}kbd{border:1px solid var(--line)}
.fig{margin:0;background:var(--panel);border:1px solid var(--line);padding:14px}.fig svg{display:block;width:100%;height:auto;max-height:62vh;font-family:var(--t)}.fig img{display:block;width:100%;height:auto;max-height:60vh;object-fit:contain;background:#fff}
figcaption{font-size:15px;color:var(--muted);margin-top:8px}.falta{padding:60px 0;text-align:center;color:var(--d)}
.term{border:2px solid var(--k);min-width:0}.tA{--k:var(--a)}.tB{--k:var(--b)}.tC{--k:var(--c)}.tD{--k:var(--d)}.tE{--k:var(--e)}.tF{--k:var(--f)}.tG{--k:var(--g)}.tH{--k:var(--h)}.tI{--k:var(--i)}
.barra{display:flex;align-items:center;gap:10px;background:var(--k);color:var(--panel);padding:4px 10px;font-size:16px}.barra b{font-size:20px}
.copia{margin-left:auto;font:inherit;font-size:15px;border:1px solid currentColor;background:transparent;color:inherit;padding:2px 12px;cursor:pointer}
.copia:hover{background:var(--panel);color:var(--k)}
.term pre{margin:0;background:var(--code);color:var(--codefg);padding:10px 12px;overflow-x:auto}.term code{background:none;padding:0;font-size:17px}
.sale{border-left:0;background:var(--floor);padding:8px 12px;min-width:0}.sale span{font-size:14px;color:var(--muted)}.sale pre{margin:2px 0 0;font:16px/1.45 var(--m);overflow-x:auto}
.chks{display:flex;flex-direction:column;gap:8px}.chk{display:flex;gap:12px;align-items:flex-start;cursor:pointer}.chk input{width:22px;height:22px;margin:3px 0 0;flex:none;accent-color:var(--ok)}.chk input:checked+span{color:var(--muted);text-decoration:line-through}
.ojo,.peligro{padding:10px 14px;border:2px solid var(--tape);background:var(--panel)}.peligro{border-color:var(--d)}.peligro b:first-child{color:var(--d)}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;background:var(--panel)}th,td{text-align:left;padding:8px 12px;border:1px solid var(--line);vertical-align:top}th{background:var(--floor);font-weight:600}
.la{color:var(--a)}.lb,.bien{color:var(--b)}.lc{color:var(--c)}.ld,.mal{color:var(--d)}.le{color:var(--e)}.lf{color:var(--f)}.lg{color:var(--g)}.lh{color:var(--h)}.li{color:var(--i)}.di{margin:0;max-width:62ch;padding:10px 14px;border:2px solid var(--a);background:var(--panel)}.di b:first-child{color:var(--a)}
.ruta{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;background:var(--panel);border:1px solid var(--line)}.ruta li{display:flex;gap:16px;align-items:center;padding:10px 16px;margin:0}.ruta li+li{border-top:1px solid var(--line)}
.ruta b{display:inline-grid;place-items:center;width:34px;height:34px;border-radius:50%;background:var(--tape);color:#14242d;flex:none}.ruta em{margin-left:auto;font-style:normal;color:var(--muted);font-variant-numeric:tabular-nums}
nav{position:fixed;inset:auto 0 0 0;background:var(--panel);border-top:1px solid var(--line);padding:8px max(16px,env(safe-area-inset-right,0px)) calc(8px + env(safe-area-inset-bottom,0px)) max(16px,env(safe-area-inset-left,0px));display:flex;gap:12px;align-items:center;justify-content:center}
nav button,nav select{font:inherit;font-size:17px;padding:8px 16px;border:1px solid var(--line);background:var(--bg);color:var(--ink);min-height:44px;min-width:0}nav button{cursor:pointer}nav #sig{background:var(--ink);color:var(--bg);border-color:var(--ink)}nav button:disabled{opacity:.35;cursor:default}nav select{flex:0 1 420px}
#num{font-variant-numeric:tabular-nums;color:var(--muted);white-space:nowrap}
:focus-visible{outline:3px solid var(--tape);outline-offset:2px}
@media(max-width:860px){.cols,.ancha .cols{grid-template-columns:minmax(0,1fr)}body{font-size:17px}#num{display:none}nav button{padding:8px 12px}}
"""

JS = """
(function(){
var s=[].slice.call(document.querySelectorAll('main section')),i=0,sel=document.getElementById('ir'),a=document.getElementById('ant'),g=document.getElementById('sig'),n=document.getElementById('num');
function ver(k,sinHash){i=Math.max(0,Math.min(s.length-1,k));s.forEach(function(x,j){x.hidden=j!==i});sel.value=String(i);a.disabled=i===0;g.disabled=i===s.length-1;n.textContent=(i+1)+' de '+s.length;window.scrollTo(0,0);
 if(!sinHash){try{history.replaceState(null,'','#s'+(i+1))}catch(e){}}}
function leer(){var m=/^#s(\\d+)$/.exec(location.hash);ver(m?+m[1]-1:0,true)}
a.onclick=function(){ver(i-1)};g.onclick=function(){ver(i+1)};sel.onchange=function(){ver(+sel.value);sel.blur()};
addEventListener('hashchange',leer);
addEventListener('keydown',function(e){if(e.target===sel||e.ctrlKey||e.metaKey||e.altKey)return;if(e.key==='ArrowRight'||e.key==='PageDown'){ver(i+1);e.preventDefault()}if(e.key==='ArrowLeft'||e.key==='PageUp'){ver(i-1);e.preventDefault()}});
document.querySelectorAll('.copia').forEach(function(b){b.onclick=function(){var c=b.closest('.term').querySelector('code');
 function marca(){var r=document.createRange();r.selectNodeContents(c);var w=getSelection();w.removeAllRanges();w.addRange(r)}
 function fin(t){b.textContent=t;setTimeout(function(){b.textContent='Copiar'},1600)}
 function viejo(){marca();var ok=false;try{ok=document.execCommand('copy')}catch(e){}fin(ok?'Copiado':'Usa Ctrl+C')}
 if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(c.textContent).then(function(){fin('Copiado')},viejo);else viejo()}});
document.querySelectorAll('.chk input').forEach(function(x){var k='final-'+x.id;try{x.checked=localStorage.getItem(k)==='1'}catch(e){}x.onchange=function(){try{localStorage.setItem(k,x.checked?'1':'0')}catch(e){}}});
leer()})();
"""

secs, opts, prev = "", "", None
nombres = dict((e[0], e[1]) for e in ETAPAS)
for k, (et, tit, izq, der, cl) in enumerate(S):
    nom = nombres[et]
    secs += '<section id="s%d" class="%s"><div class="et"><b>%s</b> %s</div><h1>%s</h1><div class="cols"><div class="col">%s</div>%s</div></section>\n' % (
        k + 1, cl, et, nom, tit, izq, '<div class="col">%s</div>' % der if der else "")
    if et != prev:
        opts += ("</optgroup>" if prev is not None else "") + '<optgroup label="%s">' % E(("%s. " % et if et.isdigit() else "") + nom)
        prev = et
    opts += '<option value="%d">%s</option>' % (k, E(tit))
opts += "</optgroup>"
cuerpo = ('<meta name="claude:viewport-fit-sides" content="cover">\n<title>Presentación final</title>\n<style>%s</style>\n<main>\n%s</main>\n'
          '<nav aria-label="Slides"><button type="button" id="ant">Atrás</button><select id="ir" aria-label="Ir a">%s</select><span id="num"></span><button type="button" id="sig">Siguiente</button></nav>\n<script>%s</script>\n') % (CSS, secs, opts, JS)
open(os.path.join(G, "SLIDES_PRESENTACION_FINAL.html"), "w", encoding="utf-8").write(
    '<!doctype html>\n<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><style>[hidden]{display:none!important}img{max-width:100%%}</style></head><body>\n%s</body></html>\n' % cuerpo)
if len(sys.argv) > 1:
    open(sys.argv[1], "w", encoding="utf-8").write(cuerpo)
print(len(S), "slides;", "faltan figuras" if "Falta f_" in cuerpo else "todas las figuras", "; %d kB" % (len(cuerpo) // 1024))
