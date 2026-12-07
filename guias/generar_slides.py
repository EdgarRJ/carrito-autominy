"""Arma las slides en un solo HTML que abre sin internet.  python3 generar_slides.py [salida_para_artifact.html]"""
import base64, html, os, sys
G = os.path.dirname(os.path.abspath(__file__))
E = html.escape
CD = "cd ~/Documentos/proyectos/Robótica/carrito"
TERM = {"A": "Comandos", "B": "Mapa (RViz)", "C": "Mando", "D": "ALTO"}
ETAPAS = [("0", "Antes", ""), ("1", "Preparar", "15 min"), ("2", "Calibrar", "hecho"), ("3", "Mapear", "hecho: lab3"), ("4", "Primeras metas", "15 min"),
          ("5", "Medir", "70 min"), ("6", "Caja y video", "40 min"), ("7", "Guardar", "15 min"), ("?", "Ayuda", "")]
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
lista = lambda *x: "<ul>%s</ul>" % "".join("<li>%s</li>" % i for i in x)


def tabla(cab, *filas):
    return '<div class="tw"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (
        "".join("<th>%s</th>" % c for c in cab), "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % c for c in f) for f in filas))


def slide(et, titulo, izq, der="", clase=""):
    S.append((et, titulo, izq, der, clase))


ruta = '<ol class="ruta">%s</ol>' % "".join("<li><b>%s</b><span>%s</span><em>%s</em></li>" % e for e in ETAPAS[1:8])
slide("0", "Última sesión: medir y grabar", p('Guía paso a paso para el laboratorio, actualizada el <b>7 de diciembre</b>.')
      + p('<b>El 4-dic el carro ya navegó solo: 4 de 4 metas con el mapa lab3.</b> La calibración y el mapa están hechos; las etapas 2 y 3 solo se repiten si algo cambió.')
      + ojo("Hoy falta lo que pide el reporte: <b>20 metas medidas con cinta</b> y las tomas del video, con las vistas nuevas (RViz 3D, ORB-SLAM3, tablero y YOLO).")
      + p('Avanza con las flechas <kbd>←</kbd> <kbd>→</kbd>. Las casillas se quedan marcadas en esta computadora.'), ruta, "portada")
slide("0", "Lo más importante: cómo detenerlo", tabla(("Si el carro…", "Haz esto"), ("va solo a una meta", "<b>ENTER</b> en la terminal roja (D)"), ("lo manejas con el mando", "<b>Suelta L1</b>"), ("hace algo raro", "<b>Levántalo</b>"))
      + alto("Siempre hay una persona junto al carro, lista para levantarlo.")
      + p("También se detiene solo si algo está a menos de 57 cm al frente, si pierde su posición o si deja de recibir órdenes."), fig("f_paro.svg"))
slide("0", "Qué hace el carro, en 30 segundos", lista("La <b>cámara</b> reconoce el lugar (eso es ORB-SLAM3).", "El <b>LiDAR</b> mide las paredes y revisa que la cámara no se equivoque.",
      "Con eso hace un <b>mapa</b> y sabe dónde está. A eso se le llama <b>SLAM</b>.", "Le das un punto, busca una <b>ruta</b> libre y <b>maneja solo</b>.")
      + p("Primero nosotros lo paseamos para que haga el mapa. Después ya va solo."), fig("f_idea.svg"))
slide("0", "Así ve el carro", p("Esta es una lectura <b>real</b> del LiDAR del carro, tomada el 2 de diciembre. Cada punto es algo que tocó el láser.")
      + p("Los puntos rojos son partes del propio carro. Antes creía que eran obstáculos atrás; ya los ignora.") + p("Las paredes del mapa lab3 salen de puntos como estos."), fig("f_lidar.svg"))
slide("0", "Qué llevar y quién hace qué", chk("Laptop cargada", "Mando de PS5 y su cable", "Cinta métrica y cinta adhesiva", "Caja de unos 40 cm", "Base firme para levantar el carro", "Celular y tripié")
      + tabla(("Quién", "Qué hace"), ("Persona 1", "Laptop"), ("Persona 2", "Junto al carro, siempre"), ("Persona 3, si hay", "Mide y graba")), fig("f_llevar.svg"))
slide("0", "Cuatro terminales, cuatro colores", p("Cada comando de esta guía dice en qué terminal va. Ábrelas cuando se te pida, no antes.")
      + tabla(("Terminal", "Para qué", "Cuándo"), ("<b class='la'>A</b>", "Comandos", "Siempre"), ("<b class='lb'>B</b>", "Ver el mapa", "Etapas 3 a 6"), ("<b class='lc'>C</b>", "Manejar con el mando", "Solo mientras manejas"), ("<b class='ld'>D</b>", "Botón de alto", "Cuando el carro va solo"))
      + ojo("Nunca dejes abierta la C cuando el carro va solo: se pelean y avanza a tirones.")
      + p("Si pide contraseña, está en la primera parte de <code>COMANDOS_LABORATORIO.txt</code>. Al escribirla no se ve nada; es normal."), fig("f_terminales.svg"))

slide("1", "Prende el carro y conéctate", chk("Enciende el carro y espera 1 minuto", "Conéctate a su WiFi") + t("A", "nmcli con up carrito\nros2 daemon stop\n" + CD) + sale("Conexión activada con éxito …")
      + ojo("Te quedas sin internet. Abre antes lo que necesites."), fig("f_wifi.svg"))
slide("1", "Sube el código nuevo", p("Es obligatorio: trae las vistas nuevas de ORB-SLAM3, el tablero, el arreglo del mapa y metas que reenvía. Tarda 1 a 3 minutos.") + t("A", "./carro.sh subir") + chk("Salieron 7 líneas con OK")
      + sale("OK test_lidar_no_ve_al_propio_carro\nOK test_mapa_recortado_igual_al_completo\nOK test_rrt_star_esquiva_pared\nOK test_rrt_meta_inalcanzable\nOK test_rejilla_con_lidar_simulado_y_guardado\nOK test_ekf_fusiona_y_rechaza_atipicos\nOK test_scanmatch_corrige_pose_y_detecta_pose_falsa"),
      p("<b>¿Salió una línea con «!!!! … NO COMPILÓ»?</b> El carro se quedó con la versión anterior, que sí funciona. Sigue con las metas y toma foto del error.")
      + p("<b>¿No salieron las 7 OK?</b> Repite el comando; si vuelve a fallar, toma foto del error."), "ancha")

slide("2", "Levanta el carro", ojo("<b>Ya se hizo el 4-dic</b> (reverse_offset 0.12; giro de 90° medido en 90°). Salta a la etapa 4 salvo que el carro no retroceda o cambien ruedas o motor.") + chk("Las <b>cuatro ruedas en el aire</b>, sobre algo firme", "1 m libre adelante y 1 m atrás, a la altura del LiDAR", "Nada tapa el LiDAR ni la cámara") + alto("Aquí las ruedas van a girar. Manos, cables y mangas lejos."), fig("f_base.svg"))
slide("2", "Calibra y contesta", t("A", "./carro.sh calibrar") + tabla(("Te pregunta", "Contestas"), ("¿El carro tiene las cuatro ruedas en el aire?", "Escribe <code>aire</code>"), ("¿Las delanteras apuntan a la izquierda?", "<code>s</code> o <code>n</code>"), ("¿Giraron hacia adelante?", "<code>s</code> o <code>n</code>"), ("Reversa", "Nada, solo mira"))
      + p("Izquierda es la del carro, viendo hacia su frente."), p("<b>Dice «Muy cerca»:</b> aleja lo que esté a menos de 1 m y repite.") + p("<b>Dice que las ruedas no giraron:</b> revisa batería e interruptor del motor.") + p("<b>Reversa:</b> sube la fuerza poco a poco hasta igualar la velocidad de frente. Puede tardar medio minuto."), "ancha")
slide("2", "Gira el carro 90°", p("Al final te pide girarlo con la mano. Da Enter y gíralo <b>90° a la izquierda</b> en 6 segundos.") + chk("El giro medido salió cerca de 90°", "Anoté el valor <b>reverse_offset</b>")
      + sale("el giroscopio midió 90°\nGuardado en …/calibracion.yaml:\n    steering_sign: …\n    speed_sign: …\n    reverse_offset: …") + p("El 4-dic salió 0.12. Si lo repites, el que salga va en el reporte."), fig("f_giro90.svg"))

slide("3", "Marca dónde empieza", ojo("<b>lab3 ya es el mapa bueno.</b> Mapea solo si movieron muebles, con un nombre nuevo (lab4). <code>lab</code> quedó partido: no lo uses.") + chk("Carro en el piso, con espacio al frente", "Marca con cinta su posición y hacia dónde apunta") + p("Ese lugar es el <b>punto (0, 0)</b> del mapa. Vas a regresar aquí varias veces."), fig("f_marca.svg"))
slide("3", "Prende el mapeo", t("A", "./carro.sh mapear lab4") + t("A", "./carro.sh estado") + p("Repite <code>estado</code> hasta que diga <b>ORB OK</b>. Tarda unos 15 segundos.") + t("B", CD + "\n./carro.sh rviz"),
      sale("pose (0.00, 0.00, -0°) … ORB OK … LiDAR 0.96") + p("<b>¿No aparece ORB OK?</b> Apunta el carro hacia algo con detalles, no a una pared lisa.") + ojo("En cuanto diga ORB OK, empieza a manejar. Parado mucho tiempo se hace lento."), "ancha")
slide("3", "Maneja con el mando", t("C", "mando max_speed:=0.12") + lista("Mantén <b>L1</b> todo el tiempo.", "<b>R2</b> avanza.", "<b>Stick izquierdo</b> gira.") + alto("Nunca abras <code>mando</code> sin <code>max_speed:=0.12</code>. Sin eso puede ir a 0.6 m/s.") + p("La reversa del mando puede no tener fuerza. Deja espacio para girar."), fig("f_mando.svg"))
slide("3", "Cómo recorrer el laboratorio", chk("Despacio y con curvas amplias", "Cada pasillo de <b>ida y de regreso</b>", "Pasé otra vez por lugares conocidos", "Terminé <b>exactamente</b> en la marca") + p("La cámara solo ve al frente. Si un pasillo lo vio de ida, de regreso no lo reconoce."), fig("f_recorrido.svg"))
slide("3", "¿Quedó bien el mapa?", p("Con el carro otra vez en la marca:") + t("A", "./carro.sh estado") + tabla(("Qué ves", "Qué haces"), ("Posición a menos de 15 cm de (0, 0) y paredes limpias", "<b class='bien'>Sigue.</b> Anota la posición"), ("Más de 15 cm, paredes dobles, o «SE PERDIÓ Y EMPEZÓ OTRO MAPA»", "<b class='mal'>Repite</b> con otro nombre: <code>lab5</code>"))
      + p("Si tienes que repetir: cierra C, corre <code>./carro.sh terminar</code> y usa el nombre nuevo en los siguientes pasos."), fig("f_paredes.svg"))
slide("3", "Guarda el mapa", chk("Cerré la terminal C con <kbd>Ctrl</kbd>+<kbd>C</kbd>") + t("A", "./carro.sh terminar") + sale("mapa guardado en …/mapas/lab4.{pgm,yaml,npz}\nORB-SLAM3: un solo mapa, bien\nnavegación cerrada\nORB-SLAM3 detenido") + t("A", "./carro.sh traer") + chk("Dice mapa guardado", "Dice ORB-SLAM3 detenido"),
      alto("No apagues el carro antes de ver «ORB-SLAM3 detenido»: se pierde el mapa.") + p("<code>traer</code> copia el mapa a la laptop, por si acaso.") + ojo("No uses dos veces el mismo nombre: borra el plano anterior."), "ancha")

slide("4", "Prepara la navegación", chk("Carro en la marca", "Terminal C <b>cerrada</b>") + t("A", "./carro.sh navegar lab3") + t("A", "./carro.sh estado") + t("B", CD + "\n./carro.sh rviz") + t("D", CD + "\n./carro.sh freno"),
      sale("ORB OK …  LiDAR 0.91") + p("El número de <b>LiDAR debe ser 0.7 o más</b>. Dice qué tan bien coinciden las paredes con el mapa.") + sale("Carro a la vista.  Navegación lista.\n>>> ENTER = ALTO") + p("Deja la terminal D a la vista y con el cursor ahí."), "ancha")
slide("4", "Mándalo a un punto", chk("Persona 2 junto al carro", "Terminal D abierta") + lista("En RViz, clic en <b>2D Goal Pose</b>.", "Clic en el destino <b>sin soltar</b>.", "Arrastra hacia donde debe mirar y suelta.") + p("Aparece una línea <b>verde</b>: es la ruta. El carro arranca solo."), fig("f_rviz_meta.svg"))
slide("4", "Primera meta desde la terminal", p("El 4-dic la meta por terminal no movió el carro (RViz sí). Ahora espera a que el planner la vea, la reenvía si no contesta y dice en qué paso va.")
      + t("A", "./carro.sh metas ir 1.0 0 0") + chk("Se movió y dijo LLEGO"),
      sale("Meta (1.00, 0.00, 0°). El carro está en (0.00, 0.00, 1°).\n   Plan: 1.00 m, …\n   siguiendo: meta a 0.27 m, …\nLLEGO en 9 s")
      + p("<b>¿No se movió?</b> Toma foto de lo que imprimió (dice en qué paso se quedó) y usa <b>2D Goal Pose</b> en RViz mientras tanto.")
      + ojo("Las 20 metas medidas usan <code>metas probar</code>, que manda las metas igual. Resuélvelo aquí, con 1 m, antes de seguir."), "ancha")
slide("4", "Las primeras cuatro pruebas", tabla(("#", "Meta", "Debe pasar"), ("1", "1 m derecho", "Llega y se para"), ("2", "3 m con curva", "Sigue la línea verde"), ("3", "Un punto atrás", "Maniobra en reversa"), ("4", "Un punto lejano", "Llega solo"))
      + chk("Prueba 1", "En la prueba 1 probé el <b>ENTER de la terminal D</b>", "Prueba 2", "Prueba 3", "Prueba 4") + ojo("No pases a la siguiente si la anterior salió mal."), fig("f_pruebas.svg"))
slide("4", "Cómo se vio en Gazebo", p("En simulación llegó a <b>20 de 20</b> puntos, a <b>3.4 cm</b> de cada uno en promedio.") + p("En el carro real espera <b>más error</b>: hay vibración, luz y ruedas que patinan. Lo que salga es el dato bueno para el reporte."), fig("f_gazebo.jpg", "Simulación en Gazebo, no es el laboratorio. Cada línea es un recorrido."))
slide("4", "Cómo nos fue el 4 de diciembre", tabla(("Qué", "Resultado"), ("Metas con 2D Goal Pose", "<b>4 de 4</b>"), ("Error que cree el carro", "2.6 a 14.9 cm (media 7.5)"), ("Rutas", "2.9 a 6.7 m; 1.1 s de cálculo"),
      ("Ruedas solas", "se separan 3.4 a 7.5 m: por eso el SLAM"), ("Relocalización", "Lo cargaron a la marca y se ubicó"))
      + p("Falta el número bueno: el error <b>medido con cinta</b>. Eso es la etapa 5."), fig("f_real_4dic.png", "Mapa lab3 y recorridos del carro real."))

slide("5", "Guarda 10 puntos", lista("Abre la terminal C y lleva el carro a un lugar.", "Marca una cruz en el piso, bajo el <b>centro del eje trasero</b>.", "Guárdalo con su nombre.", "Repite hasta <code>p10</code>.") + t("C", "mando max_speed:=0.12") + t("A", "./carro.sh metas guardar p1") + t("A", "./carro.sh metas lista") + chk("Tengo los 10 puntos", "<b>Cerré la terminal C</b>"), fig("f_eje.svg"))
slide("5", "Mide 20 metas", p("Da <b>dos vueltas</b> a los 10 puntos, con la terminal D abierta:") + t("A", "./carro.sh metas probar p1 p2 p3 p4 p5 p6 p7 p8 p9 p10") + sale("Enter para ir a 'p1' …\nLLEGO en 35 s. El carro cree que quedó a 2 cm.\n   Error medido con cinta, en cm (Enter = no medido):")
      + chk("Vuelta 1", "Vuelta 2") + ojo("Anota también cuando falle. Un intento malo también es un dato."), fig("f_medir.svg", "Mide de la cruz al centro del eje trasero. Los números de la izquierda son un ejemplo."))

slide("5", "O que lo haga solo", p("Con <code>navegar</code> corriendo y el carro en la marca:") + t("A", "./carro.sh automatico") + t("A", "./carro.sh automatico ver")
      + lista("Elige 10 puntos lejos de paredes y muebles, y los recorre <b>2 veces</b>.", "Al final de cada vuelta regresa a la marca y espera 20 s: ahí se puede medir con cinta.",
              "En cada punto mide dónde quedó con el <b>LiDAR contra el mapa</b>.", "Corre dentro del carro: sigue aunque la laptop cambie de WiFi."),
      sale("[3/22] vuelta 1, auto3\n   LLEGO en 30 s · error según el LiDAR 3 cm · el filtro cree 0 cm · ORB-SLAM3 solo 3 cm\n\n===== RESUMEN: 20 de 20 metas (100 %) =====")
      + alto("Alguien se queda junto al carro todo el tiempo. ENTER en el freno detiene toda la prueba.")
      + ojo("El LiDAR contra el mapa es una referencia medida, no la cinta. En el reporte se dice así."), "ancha")
slide("6", "Ponle una caja sorpresa", p("Mándalo a una meta de <b>4 m o más</b>. Cuando ya vaya andando, pon la caja a media ruta.") + chk("Se detuvo", "Retrocedió", "Rodeó la caja y llegó") + p("Espera unos 2 segundos antes de retroceder; es normal."), fig("f_caja.svg"))
slide("6", "Las vistas para el video", p("Cada una en su terminal (todas empiezan con <code>cd</code> a la carpeta). Ábrelas <b>después</b> de las 20 metas: cargan el WiFi.")
      + tabla(("Comando", "Qué se ve"), ("<code>./carro.sh rviz3d</code>", "RViz 3D: nube de puntos de ORB-SLAM3, keyframes (azul), grafo de covisibilidad (verde), cierres de lazo (rojo), ruta RRT*"),
              ("<code>./carro.sh slam</code>", "La imagen de ORB-SLAM3: puntos que sigue, color = distancia, con su movimiento"),
              ("<code>./carro.sh tablero</code>", "Cuaterniones, filtro de Kalman, LiDAR, YOLO y error por meta, en vivo"),
              ("<code>./carro.sh yolo</code>", "YOLO11 (PyTorch): una persona frente al carro lo detiene")),
      sale("ORB-SLAM3 (cámara RGB-D)   estado: OK\n  cuaternión  w=+0.9617 x=+0.0000 y=+0.0000 z=+0.2743 |q|=1.0000\n  → ángulos   roll=+0.0° pitch=+0.0° yaw=+31.8°\n"
           "FILTRO DE KALMAN EXTENDIDO  x̂ = [x, y, θ]\n  incertidumbre σx= 0.3 cm  σy= 0.3 cm  σθ= 0.2°\n  corrección ORB d² = 0.94 vs χ²(3) = 16.27 → aceptada\n  LiDAR vs mapa guardado: 0.96 ███████████████████· cuadra\n"
           "ODOMETRÍA DE RUEDAS  se separó del EKF 0.12 m\nYOLO11 (PyTorch)  persona cerca: no")
      + p("Así se ve el tablero (ejemplo del simulador). Agranda la terminal para que quepa."), "ancha")
slide("6", "Graba el video", chk("3 metas <b>sin cortes</b>, con pantalla y carro en cuadro", "La caja sorpresa", "RViz 3D y la imagen de ORB-SLAM3", "El tablero (cuaterniones y Kalman)", "YOLO frenando ante una persona") + p("Grabar pantalla en Ubuntu: <kbd>Ctrl</kbd>+<kbd>Alt</kbd>+<kbd>Mayús</kbd>+<kbd>R</kbd> inicia y detiene.")
      + p("El video final dura <b>5 minutos como máximo</b>. El guion está en <code>reporte/GUION_VIDEO_Y_DEMO.md</code>."), fig("f_video.svg"))

slide("7", "Guarda todo y despídete", t("A", "./carro.sh terminar\n./carro.sh traer\n./carro.sh restaurar") + t("A", "nmcli con up wls-Robotica\npython3 evaluar_carro.py --mapa lab3 --corridas 121929 123947 131506 20261207") + chk("Se copiaron los datos a la laptop", "Se crearon las gráficas", "Apagué el carro y quité las cintas"),
      p("<code>restaurar</code> regresa la cámara como la usan los demás equipos.") + p("Las gráficas y números quedan en <code>reporte/figuras</code>. Con eso se llena lo que falta del reporte.") + p("<b>Entrega: 12 de diciembre, 7 am.</b>"), "ancha")
slide("?", "Si algo falla", tabla(("Qué pasa", "Qué hacer"), ("ros2 no muestra nada", "Revisa el WiFi <b>carrito</b> y corre <code>ros2 daemon stop</code>"), ("subir dice «!!!! NO COMPILÓ»", "Se quedó la versión anterior, que funciona: sigue"), ("«el LiDAR no cuadra ahí» en la marca", "Mapa equivocado o partido: <code>navegar lab3</code>"),
      ("SIN POSE, o EKF esperando", "Lleva el carro a la marca, viendo como al inicio"), ("<code>metas</code> no mueve el carro", "Foto de lo que imprime; mientras, 2D Goal Pose en RViz"), ("LiDAR menor a 0.5", "Cambió el lugar o el mapa salió mal: mapea otra vez"), ("SIN RUTA", "La meta está sin explorar o a menos de 25 cm de algo"),
      ("OTRO NODO manda velocidad", "Cierra la terminal C"), ("No retrocede", "Repite la calibración"), ("Se va al lado contrario", "ENTER en D y repite la calibración"), ("Se para a 70 cm de una pared", "Es normal: es el freno de fábrica"), ("YOLO: «No llegan imágenes»", "¿<code>navegar</code> corriendo? Cierra <code>camara</code> y <code>slam</code>"),
      ("TrackRGBD pasa de 66 seguido", "Pon <code>orb_features: 1000</code> en orbslam3.yaml y corre <code>subir</code>")), "", "sola")

CSS = """
/* Plan: instructivo de armado. Una slide por acción; cada terminal tiene letra y color fijos; el rojo solo es ALTO o peligro. */
:root{--bg:#e9eef1;--panel:#fbfcfd;--ink:#14242d;--muted:#51646f;--line:#c5d0d6;--a:#17609c;--b:#1c7a4c;--c:#6a479f;--d:#c0282d;--tape:#e3b21c;--ok:#1c7a4c;--car:#2f4350;--floor:#dbe3e7;--code:#14242d;--codefg:#eaf1f4;
--t:Ubuntu,"Segoe UI",system-ui,sans-serif;--m:"Ubuntu Mono","Cascadia Mono",ui-monospace,monospace}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0f1a20;--panel:#182730;--ink:#e6eef2;--muted:#9db0ba;--line:#33464f;--a:#6cb2ee;--b:#63c791;--c:#b79be6;--d:#ff7f7c;--tape:#f0c74a;--ok:#63c791;--car:#8ba3b0;--floor:#22343e;--code:#0a1216;--codefg:#dfe9ee;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#0f1a20;--panel:#182730;--ink:#e6eef2;--muted:#9db0ba;--line:#33464f;--a:#6cb2ee;--b:#63c791;--c:#b79be6;--d:#ff7f7c;--tape:#f0c74a;--ok:#63c791;--car:#8ba3b0;--floor:#22343e;--code:#0a1216;--codefg:#dfe9ee;color-scheme:dark}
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
.term{border:2px solid var(--k);min-width:0}.tA{--k:var(--a)}.tB{--k:var(--b)}.tC{--k:var(--c)}.tD{--k:var(--d)}
.barra{display:flex;align-items:center;gap:10px;background:var(--k);color:var(--panel);padding:4px 10px;font-size:16px}.barra b{font-size:20px}
.copia{margin-left:auto;font:inherit;font-size:15px;border:1px solid currentColor;background:transparent;color:inherit;padding:2px 12px;cursor:pointer}
.copia:hover{background:var(--panel);color:var(--k)}
.term pre{margin:0;background:var(--code);color:var(--codefg);padding:10px 12px;overflow-x:auto}.term code{background:none;padding:0;font-size:17px}
.sale{border-left:0;background:var(--floor);padding:8px 12px;min-width:0}.sale span{font-size:14px;color:var(--muted)}.sale pre{margin:2px 0 0;font:16px/1.45 var(--m);overflow-x:auto}
.chks{display:flex;flex-direction:column;gap:8px}.chk{display:flex;gap:12px;align-items:flex-start;cursor:pointer}.chk input{width:22px;height:22px;margin:3px 0 0;flex:none;accent-color:var(--ok)}.chk input:checked+span{color:var(--muted);text-decoration:line-through}
.ojo,.peligro{padding:10px 14px;border:2px solid var(--tape);background:var(--panel)}.peligro{border-color:var(--d)}.peligro b:first-child{color:var(--d)}
.tw{overflow-x:auto}table{border-collapse:collapse;width:100%;background:var(--panel)}th,td{text-align:left;padding:8px 12px;border:1px solid var(--line);vertical-align:top}th{background:var(--floor);font-weight:600}
.la{color:var(--a)}.lb,.bien{color:var(--b)}.lc{color:var(--c)}.ld,.mal{color:var(--d)}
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
document.querySelectorAll('.chk input').forEach(function(x){var k='carrito-'+x.id;try{x.checked=localStorage.getItem(k)==='1'}catch(e){}x.onchange=function(){try{localStorage.setItem(k,x.checked?'1':'0')}catch(e){}}});
leer()})();
"""
secs, opts, prev = "", "", None
for k, (et, tit, izq, der, cl) in enumerate(S):
    nom = dict((e[0], e[1]) for e in ETAPAS)[et]
    secs += '<section id="s%d" class="%s"><div class="et"><b>%s</b> %s</div><h1>%s</h1><div class="cols"><div class="col">%s</div>%s</div></section>\n' % (
        k + 1, cl, et, nom, tit, izq, '<div class="col">%s</div>' % der if der else "")
    if et != prev:
        opts += ("</optgroup>" if prev is not None else "") + '<optgroup label="%s">' % E(("Etapa %s: " % et if et.isdigit() and et != "0" else "") + nom)
        prev = et
    opts += '<option value="%d">%s</option>' % (k, E(tit))
opts += "</optgroup>"
cuerpo = ('<meta name="claude:viewport-fit-sides" content="cover">\n<title>Carrito en físico</title>\n<style>%s</style>\n<main>\n%s</main>\n'
          '<nav aria-label="Slides"><button type="button" id="ant">Atrás</button><select id="ir" aria-label="Ir a">%s</select><span id="num"></span><button type="button" id="sig">Siguiente</button></nav>\n<script>%s</script>\n') % (CSS, secs, opts, JS)
open(os.path.join(G, "SLIDES_LABORATORIO.html"), "w", encoding="utf-8").write(
    '<!doctype html>\n<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><style>[hidden]{display:none!important}img{max-width:100%%}</style></head><body>\n%s</body></html>\n' % cuerpo)
if len(sys.argv) > 1:
    open(sys.argv[1], "w", encoding="utf-8").write(cuerpo)
print(len(S), "slides;", "faltan figuras" if "Falta f_" in cuerpo else "todas las figuras", "; %d kB" % (len(cuerpo) // 1024))
