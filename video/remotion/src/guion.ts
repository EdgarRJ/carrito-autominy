import VOCES from "./voces.json";
// Línea de tiempo del video (Parte 2 de GUION_VIDEO.md). Tiempos en segundos.
// voz.ini: segundo de la escena en que entra la voz. pend: tomas a cámara que faltan (se marcan en pantalla).
export type Voz = { id: string; quien: "Alan" | "Sergio"; ini: number; texto: string };
export type Escena = { id: string; dur: number; durGuion?: number; seccion?: string; num?: string; sub?: string; voz?: Voz[]; pend?: string; cola?: number };
export type Palabra = { w: string; a: number; b: number };
export const V = VOCES as Record<string, { dur: number; archivo: string; palabras: Palabra[] }>;

export const SECCIONES = ["Título", "Resumen", "Introducción", "Estado del arte", "Metodología", "Resultados", "Conclusiones"];

export const ESCENAS: Escena[] = [
  { id: "ESC01", dur: 8 },
  { id: "ESC02", dur: 6, seccion: "Título" },
  { id: "ESC03", dur: 26, seccion: "Resumen",
    voz: [{ id: "A01", quien: "Alan", ini: 0.4, texto: "Hola, nosotros somos Alan Rangel y Sergio Arizmendi. Nuestro carro robótico hace el mapeo del Laboratorio de Robótica sin ninguna clase de baliza ni marcas en el camino. Después navega solo hasta el punto que nosotros le indiquemos. Para ubicarse utiliza la cámara con ORB-SLAM3, y el LiDAR revisa que esa posición tenga sentido." }] },
  { id: "ESC04", dur: 17.5, seccion: "Introducción", num: "I",
    voz: [{ id: "S01", quien: "Sergio", ini: 0.4, texto: "Para navegar, el auto necesita saber dónde está y por dónde puede pasar. Además, no gira en su lugar; su radio mínimo de giro es de 47 centímetros. Y si el SLAM visual se ubica en un lugar equivocado, el auto sigue avanzando con esa posición equivocada." }] },
  { id: "ESC05", dur: 16, seccion: "Estado del arte", num: "II",
    voz: [{ id: "A02", quien: "Alan", ini: 0.4, texto: "Revisamos SLAM visual, como ORB-SLAM3, SLAM con LiDAR, como Cartographer, la fusión con filtros de Kalman y planeadores como RRT* y Nav2. El LiDAR mide bien la geometría y la cámara reconoce mejor los lugares, así que usamos las dos." }] },
  { id: "ESC06", dur: 14, seccion: "Metodología", num: "III", sub: "Arquitectura",
    voz: [{ id: "A03", quien: "Alan", ini: 0.4, texto: "Todo corre en ROS 2. La computadora del auto ejecuta el SLAM, el filtro, el mapa, el planeador y el control. La laptop solo muestra RViz y corre un detector YOLO en PyTorch." }] },
  { id: "ESC07", dur: 21, seccion: "Metodología", num: "III", sub: "Localización",
    voz: [{ id: "S02", quien: "Sergio", ini: 0.4, texto: "ORB-SLAM3 da la pose de la cámara como cuaternión, y de ahí sacamos el rumbo. Un filtro de Kalman la combina con las ruedas y el giroscopio y publica a 100 hertz. Cuando ORB-SLAM3 salta a otra posición, el LiDAR compara las dos poses contra el mapa y solo acepta el salto si con la nueva el escaneo coincide mejor con las paredes." }] },
  { id: "ESC08", dur: 17, seccion: "Metodología", num: "III", sub: "Mapa",
    voz: [{ id: "A04", quien: "Alan", ini: 0.4, texto: "El mapa es una rejilla de 5 centímetros. El LiDAR solo ve a unos 20 centímetros del piso, así que de una mesa únicamente detecta las patas. Por eso agregamos una capa que marca como inaccesible lo que ven la cámara de profundidad y YOLO." }] },
  { id: "ESC09", dur: 15, seccion: "Metodología", num: "III", sub: "Planeación y control",
    voz: [{ id: "S03", quien: "Sergio", ini: 0.4, texto: "RRT* planea rutas con curvas que el auto puede seguir, y donde ya pasó al mapear, reutiliza ese camino. Pure pursuit sigue la ruta, y el auto se detiene si hay un obstáculo o una persona enfrente, o si pierde su pose." }] },
  { id: "ESC10", dur: 10, seccion: "Metodología", num: "III", sub: "Exploración",
    voz: [{ id: "A05", quien: "Alan", ini: 0.4, texto: "También hicimos un explorador por fronteras, que arma el mapa sin conductor. Va eligiendo metas en el límite entre lo que ya conoce y lo que no, hasta que no quedan zonas por explorar." }] },
  { id: "ESC11", dur: 9, seccion: "Resultados", num: "IV", sub: "Diseño experimental",
    voz: [{ id: "S04", quien: "Sergio", ini: 0.4, texto: "Para evaluarlo hicimos 6 experimentos. Revisamos si la localización es confiable, si llega a las metas que le pedimos, con qué precisión llega y si puede mapear sin conductor." }] },
  { id: "ESC12", dur: 15, seccion: "Resultados", num: "IV", sub: "E1 · Simulación",
    voz: [{ id: "A06", quien: "Alan", ini: 0.4, texto: "En Gazebo, donde conocemos la posición real, llegó a 20 de 20 metas con 3.4 centímetros de error. ORB-SLAM3 llegó a equivocarse hasta por 4.7 metros, y el filtro se mantuvo dentro de 12 centímetros." }] },
  { id: "ESC13", dur: 11.5, seccion: "Resultados", num: "IV", sub: "E2 · Del simulador al auto",
    voz: [{ id: "S05", quien: "Sergio", ini: 0.4, texto: "En el auto real encontramos nueve diferencias con la simulación. Algunos ejemplos es que el giroscopio se contaba dos veces y la reversa era débil. Corregimos cada una." }] },
  { id: "ESC14", dur: 11.5, seccion: "Resultados", num: "IV", sub: "E3 · Mapeo con el control",
    voz: [{ id: "A07", quien: "Alan", ini: 0.4, texto: "Mapeamos la sala con el control en un poco más de 2 minutos. Con solo la odometría de las ruedas, la posición llega a separarse 6.5 metros de la del filtro." }] },
  { id: "ESC15", dur: 15.5, seccion: "Resultados", num: "IV", sub: "E4 · Metas en tiempo de ejecución",
    voz: [{ id: "A08", quien: "Alan", ini: 4, texto: "Después elegimos metas en RViz mientras el auto estaba corriendo, y llegó a las 4. También lo levantamos y lo cambiamos de lugar, y se volvió a ubicar sin reiniciar." }] },
  { id: "ESC16", dur: 24.5, seccion: "Resultados", num: "IV", sub: "E5 · Precisión",
    voz: [{ id: "S06", quien: "Sergio", ini: 0.4, texto: "Para medir la precisión, pegamos 11 marcas de cinta en el piso, que el auto no detecta. Con la configuración final, llegó a las 11 sin detenerse. En 31 llegadas, el error medio fue de 5.2 centímetros, con un intervalo de confianza de 3.9 a 6.6. La mayor parte es que se pasa unos 4 centímetros de la marca, y eso se puede compensar." }] },
  { id: "ESC17", dur: 13, seccion: "Resultados", num: "IV", sub: "E6 · Mapeo sin conductor",
    voz: [{ id: "A09", quien: "Alan", ini: 0.4, texto: "El explorador mapeó la sala en 9 minutos. Al final, alguien giró el auto a mano. ORB-SLAM3 se perdió y lo ubicó a 4.8 metros de donde estaba. El LiDAR rechazó ese salto." }] },
  { id: "ESC18", dur: 18.5, cola: 0.25, seccion: "Conclusiones", num: "V",
    voz: [
      { id: "S07", quien: "Sergio", ini: 0.4, texto: "El auto llega a puntos del mapa con unos 5 centímetros de error aproximadamente, y la localización es confiable, ya que gracias al LiDAR puede rechazar lo que dice la cámara." },
      { id: "A10", quien: "Alan", ini: 11.5, texto: "Nos falta controlar la orientación final y medir con una referencia externa. Gracias." },
    ] },
  { id: "ESC19", dur: 6 },
];

// Con voces grabadas, cada escena dura al menos lo que su voz + 0.6 s (múltiplos de 0.5 s), o + cola si se indica
for (const e of ESCENAS) {
  e.durGuion = e.dur;
  let fin = 0;
  (e.voz ?? []).forEach((v, k) => {
    if (k > 0) v.ini = Math.max(v.ini, fin + 0.3);
    fin = v.ini + (V[v.id]?.dur ?? 0);
  });
  if (fin > 0) e.dur = Math.max(e.dur, e.cola !== undefined ? Math.ceil((fin + e.cola) * 30) / 30 : Math.ceil((fin + 0.6) * 2) / 2);
}

export const INICIO: number[] = [];
{
  let t = 0;
  for (const e of ESCENAS) { INICIO.push(t); t += e.dur; }
}
export const TOTAL = ESCENAS.reduce((a, e) => a + e.dur, 0);
