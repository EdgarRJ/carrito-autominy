// Escenas ESC01–ESC19 (Parte 2 de GUION_VIDEO.md). Los tiempos son segundos dentro de cada escena o tramo.
import React from "react";
import { AbsoluteFill, Easing, interpolate, Sequence, staticFile, useCurrentFrame, Img } from "remotion";
import { C, F, FPS, H, W } from "./estilo";
import {
  camino, Chip, Clip, EscenaCtx, ClipVertical, Contador, Fondo, Grande, Mapa, MapInfo, Pt, s2f, Tarjeta, ultimo, useResorte, useRampa, Vineta,
} from "./comp";
import { ESCENAS } from "./guion";
import DATOS from "../public/datos/datos.json";

const D = DATOS as any;
const MA = D.mapaA as MapInfo, MB = D.mapaB as MapInfo, MC = D.mapaC as MapInfo;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const useT = () => useCurrentFrame() / FPS;

/** Tramo de una escena: reinicia el tiempo, corta en seco y entra con un pequeño golpe de zoom. */
const Tramo: React.FC<{ a: number; b: number; children: React.ReactNode; golpe?: boolean; deriva?: boolean }> = ({ a, b, children, golpe = true, deriva = false }) => {
  const c = React.useContext(EscenaCtx);
  const fin = b >= c.durGuion - 0.01 ? Math.max(b, c.dur) : b;     // el último tramo se estira si la voz es más larga
  return (
    <Sequence from={s2f(a)} durationInFrames={s2f(fin - a)}>
      <Golpe activo={golpe} deriva={deriva}>{children}</Golpe>
    </Sequence>
  );
};
const Golpe: React.FC<{ activo: boolean; deriva?: boolean; children: React.ReactNode }> = ({ activo, deriva, children }) => {
  const f = useCurrentFrame();
  // deriva: acercamiento lento y continuo para que una animación terminada no se vea congelada
  const z = (activo ? interpolate(f, [0, 7], [1.06, 1], { ...clamp, easing: Easing.out(Easing.cubic) }) : 1) * (deriva ? 1 + f / FPS / 60 : 1);
  return <AbsoluteFill style={{ transform: `scale(${z})` }}>{children}</AbsoluteFill>;
};

const Panel: React.FC<{ x: number; y: number; w: number; h: number; ini?: number; children?: React.ReactNode; borde?: string }> = ({ x, y, w, h, ini = 0, children, borde = C.borde }) => {
  const e = useResorte(ini);
  return (
    <div style={{ position: "absolute", left: x, top: y, width: w, height: h, borderRadius: 8, background: C.panel, border: `2px solid ${borde}`,
      boxShadow: "0 30px 80px rgba(0,0,0,0.5)", opacity: e, transform: `translateY(${(1 - e) * 50}px)`, overflow: "hidden" }}>
      {children}
    </div>
  );
};

const Texto: React.FC<{ x: number; y: number; ini: number; tam?: number; color?: string; children: React.ReactNode; peso?: number; ancho?: number; fuente?: string }> = ({
  x, y, ini, tam = 44, color = "white", children, peso = 800, ancho = 900, fuente = F.sub,
}) => {
  const e = useResorte(ini);
  return (
    <div style={{ position: "absolute", left: x, top: y, width: ancho, fontFamily: fuente, fontWeight: peso, fontSize: tam, color, lineHeight: 1.15,
      opacity: e, transform: `translateX(${(1 - e) * -50}px)`, textShadow: "0 4px 18px rgba(0,0,0,0.6)" }}>
      {children}
    </div>
  );
};

const Insignia: React.FC<{ texto: string; ini?: number }> = ({ texto, ini = 0.3 }) => {
  const e = useResorte(ini);
  return (
    <div style={{ position: "absolute", right: 60, top: 120, fontFamily: F.sub, fontWeight: 600, fontSize: 28, color: "rgba(255,255,255,0.8)", opacity: e }}>
      Velocidad {texto}</div>
  );
};

const AutoIcono: React.FC<{ x: number; y: number; ang?: number; color?: string; tam?: number; op?: number }> = ({ x, y, ang = 0, color = C.azul, tam = 26, op = 1 }) => (
  <g transform={`translate(${x} ${y}) rotate(${-ang})`} opacity={op}>
    <rect x={-tam} y={-tam * 0.55} width={tam * 2} height={tam * 1.1} rx={tam * 0.25} fill={color} stroke="white" strokeWidth={tam * 0.12} />
    <polygon points={`${tam * 0.4},${-tam * 0.35} ${tam * 0.95},0 ${tam * 0.4},${tam * 0.35}`} fill="white" />
  </g>
);

// ============================================================ ESC01 · Apertura
export const ESC01 = () => (
  <AbsoluteFill style={{ background: "black" }}>
    <Tramo a={0} b={3.6} golpe={false}>
      <Clip src="V1.mp4" desde={2.8} z0={1.05} z1={1.2} dur={3.6} x={40} y={60} />
      <Vineta fuerza={0.7} />
      <Grande ini={0.7} x={110} y={860} tam={46} alinear="left" ancho={1400}>Laboratorio de Robótica, INAOE</Grande>
    </Tramo>
    <Tramo a={3.6} b={7.4}>
      <ClipVertical src="V7.mp4" desde={37} alto={1000} />
      <Vineta fuerza={0.6} />
      <Grande ini={0.4} x={110} y={860} tam={46} alinear="left" ancho={1400}>Mapeo y navegación sin balizas</Grande>
    </Tramo>
  </AbsoluteFill>
);

// ============================================================ ESC02 · Título
export const ESC02 = () => {
  const t = useT();
  const brillo = interpolate(t, [0, 0.5], [1.6, 1], clamp);
  return (
    <AbsoluteFill>
      <Clip src="V1.mp4" desde={20} z0={1.1} z1={1.2} dur={6} estilo={{ filter: `blur(12px) brightness(${0.32 * brillo})` }} />
      <AbsoluteFill style={{ background: "linear-gradient(90deg, rgba(6,10,20,0.95) 0%, rgba(6,10,20,0.7) 55%, rgba(6,10,20,0.1) 100%)" }} />
      <ClipVertical src="V7.mp4" desde={40} cx={1590} alto={780} fondo={false} giro={4} ini={0.3} />
      <Chip ini={0.15} x={110} y={190} tam={26} color={C.amarillo}>Proyecto final, Introducción a la Robótica</Chip>
      <Texto x={110} y={270} ini={0.3} tam={60} ancho={1180} peso={900}>LiDAR-Verified ORB-SLAM3 and RRT* Navigation <span style={{ color: C.cian }}>for an Autonomous Ackermann Robotic Car</span></Texto>
      <Texto x={110} y={510} ini={0.9} tam={30} ancho={1150} peso={500} color={C.gris}><i>Navegación autónoma de un auto robótico con ORB-SLAM3 verificado por LiDAR y RRT*</i></Texto>
      <Texto x={110} y={620} ini={1.4} tam={36} ancho={1200} peso={800}>Edgar Alan Rangel Jiménez y Sergio Jafet Arizmendi Rojas</Texto>
      <Texto x={110} y={680} ini={1.7} tam={26} ancho={1200} peso={500} color={C.gris}>Instituto Nacional de Astrofísica, Óptica y Electrónica (INAOE)</Texto>
    </AbsoluteFill>
  );
};

// ============================================================ ESC03 · Resumen
const Rotulo: React.FC<{ ini: number; x: number; nombre: string; der?: boolean }> = ({ ini, x, nombre, der }) => {
  const e = useResorte(ini);
  return (
    <div style={{ position: "absolute", left: x, top: 690, transform: `translateX(${der ? "-100%" : "0"}) translateY(${(1 - e) * 30}px)`, opacity: e }}>
      <div style={{ background: C.cian, height: 6, width: `${100 * e}%`, borderRadius: 3 }} />
      <div style={{ marginTop: 8, padding: "10px 20px", background: C.panel, borderRadius: 12, fontFamily: F.sub, fontWeight: 800, fontSize: 34, color: "white", whiteSpace: "nowrap" }}>{nombre}</div>
    </div>
  );
};

export const ESC03 = () => (
  <AbsoluteFill>
    {/* C1: Alan y Sergio a cámara (toma volteada; el segundo t del clip va con la voz en t − 0.4) */}
    <Tramo a={0} b={5.9} golpe={false}>
      <Clip src="C1.mp4" desde={0} z0={1.0} z1={1.04} dur={5.9} />
      <Rotulo ini={1.5} x={90} nombre="Edgar Alan Rangel Jiménez" />
      <Rotulo ini={2.6} x={W - 90} nombre="Sergio Jafet Arizmendi Rojas" der />
    </Tramo>
    <Tramo a={5.9} b={12.5}>
      <ClipVertical src="V5.mp4" desde={62} cx={1400} alto={880} />
      <Texto x={110} y={300} ini={0.2} tam={60} ancho={1020} peso={800}>Hace el mapa del laboratorio</Texto>
      <Chip ini={2.8} x={110} y={420} color={C.verde}>Sin balizas ni marcas artificiales</Chip>
    </Tramo>
    <Tramo a={12.5} b={16.5}>
      <Clip src="C1.mp4" desde={12.5} z0={1.18} z1={1.22} dur={4} x={38} y={40} />
    </Tramo>
    <Tramo a={16.5} b={26}>
      <ClipVertical src="V3.mp4" desde={60} alto={1000} />
      <AbsoluteFill style={{ background: "rgba(10,10,10,0.6)" }} />
      <Grande ini={0.4} x={110} y={330} tam={64} alinear="left" ancho={1500}>La cámara estima la posición con ORB-SLAM3.</Grande>
      <Grande ini={4.5} x={110} y={430} tam={64} alinear="left" ancho={1500} color={C.cian}>El LiDAR la compara con el mapa.</Grande>
    </Tramo>
  </AbsoluteFill>
);

// ============================================================ ESC04 · Introducción
const Ackermann: React.FC<{ ini: number }> = ({ ini }) => {
  const t = useT();
  const k = 520; // px por metro
  const R = 0.47 * k;
  const giro = interpolate(t, [ini, ini + 0.8], [0, 1], clamp);
  const arco = interpolate(t, [ini + 0.8, ini + 2.6], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  const L = 0.255 * k;
  const cx = 520, cy = 640;             // centro de giro
  const ax = cx, ay = cy - R;           // eje trasero
  const delta = Math.atan(L / R) * giro;
  const ang = arco * 300;               // grados del arco dibujado
  const pt = (a: number) => [cx + R * Math.sin((a * Math.PI) / 180), cy - R * Math.cos((a * Math.PI) / 180)];
  const [ex, ey] = pt(ang);
  const grande = ang > 180 ? 1 : 0;
  return (
    <svg width={W} height={H} style={{ position: "absolute" }}>
      <circle cx={cx} cy={cy} r={6} fill={C.amarillo} />
      <line x1={cx} y1={cy} x2={ax} y2={ay} stroke={C.amarillo} strokeWidth={3} strokeDasharray="10 8" opacity={giro} />
      {arco > 0 && <path d={`M ${ax} ${ay} A ${R} ${R} 0 ${grande} 1 ${ex} ${ey}`} fill="none" stroke={C.cian} strokeWidth={8} strokeLinecap="round" />}
      <g transform={`translate(${ax} ${ay})`}>
        <rect x={-30} y={-40} width={L + 60} height={80} rx={16} fill="rgba(47,140,255,0.25)" stroke={C.azul} strokeWidth={4} />
        {[-40, 40].map((dy) => <rect key={"r" + dy} x={-22} y={dy - 9} width={44} height={18} rx={5} fill="white" />)}
        {[-40, 40].map((dy) => (
          <g key={"f" + dy} transform={`translate(${L} ${dy}) rotate(${(-delta * 180) / Math.PI})`}><rect x={-22} y={-9} width={44} height={18} rx={5} fill={C.amarillo} /></g>
        ))}
      </g>
      <text x={cx + 18} y={cy - R / 2} fill={C.amarillo} fontFamily={F.num} fontSize={54} opacity={arco}>0.47 m</text>
    </svg>
  );
};

const SaltoEsquema: React.FC = () => {
  const t = useT();
  const salto = interpolate(t, [1.2, 1.8], [0, 1], { ...clamp, easing: Easing.out(Easing.back(2)) });
  const avanza = interpolate(t, [3.2, 6.5], [0, 1], clamp);
  return (
    <Mapa m={MA} caja={[80, 150, 1150, 740]} zoom={1.05}>
      {(P, k) => {
        const [rx, ry] = P(0.6 + avanza * 0.8, -2.2);
        const [gx, gy] = P(0.6 + (-2.8 - 0.6) * salto + avanza * 0.8, -2.2 + (-3.4 + 2.2) * salto);
        return (
          <>
            <AutoIcono x={rx} y={ry} tam={28 * k} />
            {salto > 0.02 && <line x1={rx} y1={ry} x2={gx} y2={gy} stroke={C.rosa} strokeWidth={4 * k} strokeDasharray={`${12 * k} ${10 * k}`} />}
            {salto > 0.02 && <AutoIcono x={gx} y={gy} color={C.rosa} tam={28 * k} op={0.85} />}
            {salto > 0.02 && <circle cx={gx} cy={gy} r={(40 + 20 * Math.sin(t * 8)) * k} fill="none" stroke={C.rosa} strokeWidth={3 * k} />}
          </>
        );
      }}
    </Mapa>
  );
};

export const ESC04 = () => (
  <AbsoluteFill>
    <Fondo />
    {/* C2: Sergio a cámara, recortado sobre él */}
    <Tramo a={0} b={5.4} golpe={false}>
      <Fondo />
      <ClipVertical src="C2.mp4" desde={0} cx={1460} alto={880} fondo={false} x={92} zoom={1.45} origen="50% 78%" />
      <Texto x={110} y={280} ini={1.8} tam={56} peso={800}>Saber dónde está</Texto>
      <Texto x={110} y={370} ini={3.2} tam={56} peso={800} color={C.cian}>y por dónde puede pasar</Texto>
    </Tramo>
    <Tramo a={5.4} b={9.8}>
      <Fondo />
      <Ackermann ini={0.3} />
      <ClipVertical src="V3.mp4" desde={13} cx={1500} alto={860} fondo={false} giro={3} etiqueta="maniobra" />
      <Chip ini={1.8} x={110} y={180} color={C.amarillo} tam={34}>Radio mínimo de giro: 0.47 m</Chip>
      <Chip ini={0.3} x={110} y={260} color={C.rosa} tam={30}>No puede girar sobre su eje</Chip>
    </Tramo>
    <Tramo a={9.8} b={17.5}>
      <Fondo />
      <SaltoEsquema />
      <Texto x={1260} y={280} ini={0.4} tam={44} peso={800} ancho={620}>Si ORB-SLAM3 se ubica en otro lugar</Texto>
      <Texto x={1260} y={450} ini={3.4} tam={40} peso={700} ancho={620} color={C.rosa}>el auto sigue con esa posición equivocada</Texto>
    </Tramo>
  </AbsoluteFill>
);

// ============================================================ ESC05 · Estado del arte
const CARTAS = [
  { t: "SLAM visual", c: C.cian, items: [["ORB-SLAM3", "[2]"], ["RTAB-Map", "[3]"]] },
  { t: "SLAM con LiDAR", c: C.amarillo, items: [["GMapping", "[4]"], ["Hector", "[5]"], ["Cartographer", "[6]"]] },
  { t: "Fusión", c: C.verde, items: [["EKF", "[10]"], ["robot_localization", "[11]"]] },
  { t: "Planeación y control", c: C.rosa, items: [["RRT*", "[14]"], ["Hybrid A*", "[15]"], ["Nav2", "[16]"], ["pure pursuit", "[17]"]] },
];
const NUESTRAS = ["ORB-SLAM3", "EKF", "RRT*"];

export const ESC05 = () => {
  const t = useT();
  const res = interpolate(t, [10.5, 11.3], [0, 1], clamp);
  return (
    <AbsoluteFill>
      <Fondo />
      {CARTAS.map((c, i) => (
        <Panel key={i} x={110 + i * 435} y={190} w={400} h={470} ini={0.5 + i * 2.2} borde={c.c}>
          <div style={{ padding: 28 }}>
            <div style={{ fontFamily: F.titulo, fontWeight: 800, fontSize: 34, color: c.c }}>{c.t}</div>
            {c.items.map(([n, r]) => {
              const nuestra = NUESTRAS.includes(n);
              return (
                <div key={n} style={{ marginTop: 22, fontFamily: F.sub, fontWeight: 800, fontSize: 34, color: "white", display: "flex", alignItems: "baseline", gap: 10,
                  opacity: nuestra ? 1 : 1 - 0.55 * res,
                  }}>
                  <span style={{ padding: nuestra ? `2px ${10 * res}px` : 0, borderRadius: 10, background: nuestra ? `rgba(47,140,255,${0.55 * res})` : "transparent" }}>{n}</span>
                  <span style={{ fontFamily: F.txt, fontWeight: 500, fontSize: 20, color: C.gris }}>{r}</span>
                </div>
              );
            })}
          </div>
        </Panel>
      ))}
      <Chip ini={11.2} x={W / 2} y={700} ancla="centro" color={C.azul} tam={34}>Usamos ORB-SLAM3, un EKF y RRT*, con el LiDAR como verificador</Chip>
      <Texto x={110} y={800} ini={12.2} tam={24} peso={600} color={C.gris} ancho={1700}>Además: exploración por fronteras (Yamauchi) [18] y YOLO [19]</Texto>
    </AbsoluteFill>
  );
};

// ============================================================ ESC06 · Arquitectura
const NODOS: Record<string, { x: number; y: number; t: string; ini: number; c?: string }> = {
  cam: { x: 230, y: 300, t: "Cámara RGB-D", ini: 0.6 },
  odo: { x: 230, y: 470, t: "Ruedas + giroscopio", ini: 0.8 },
  lid: { x: 230, y: 640, t: "LiDAR", ini: 1.0, c: C.amarillo },
  orb: { x: 620, y: 300, t: "ORB-SLAM3", ini: 2.4, c: C.cian },
  ekf: { x: 620, y: 470, t: "EKF + árbitro LiDAR", ini: 3.0, c: C.cian },
  map: { x: 620, y: 640, t: "Rejilla + capa de inaccesibles", ini: 3.6 },
  goal: { x: 1010, y: 300, t: "Meta: usuario o explorador", ini: 4.6 },
  rrt: { x: 1010, y: 470, t: "RRT*", ini: 4.2, c: C.rosa },
  pp: { x: 1400, y: 470, t: "Pure pursuit", ini: 5.0, c: C.rosa },
  car: { x: 1400, y: 300, t: "Motor y dirección", ini: 5.6 },
};
const ARISTAS: [string, string, number, boolean?][] = [
  ["cam", "orb", 2.6], ["orb", "ekf", 3.2], ["odo", "ekf", 3.2], ["lid", "ekf", 3.4], ["lid", "map", 3.8], ["ekf", "map", 3.9],
  ["ekf", "rrt", 4.4], ["map", "rrt", 4.5], ["goal", "rrt", 4.8], ["rrt", "pp", 5.2], ["pp", "car", 5.8], ["cam", "map", 9.4, true],
];
const BW = 320, BH = 104;
const borde = (a: { x: number; y: number }, b: { x: number; y: number }) => {
  const dx = b.x - a.x, dy = b.y - a.y;
  const s = Math.min(Math.abs(dx) > 0 ? BW / 2 / Math.abs(dx) : 1e9, Math.abs(dy) > 0 ? BH / 2 / Math.abs(dy) : 1e9);
  return [a.x + dx * s, a.y + dy * s];
};

export const ESC06 = () => {
  const t = useT();
  return (
    <AbsoluteFill>
      <Fondo />
      <svg width={W} height={H} style={{ position: "absolute" }}>
        <defs>
          <marker id="fl" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="white" /></marker>
        </defs>
        {ARISTAS.map(([a, b, ini, pun], i) => {
          const A = NODOS[a], B = NODOS[b];
          const [x1, y1] = a === "cam" && b === "map" ? [A.x - BW / 2 + 30, A.y + BH / 2] : borde(A, B);
          const [x2, y2] = a === "cam" && b === "map" ? [B.x - BW / 2 + 30, B.y - BH / 2] : borde(B, A);
          const p = interpolate(t, [ini, ini + 0.5], [0, 1], clamp);
          if (p <= 0) return null;
          const len = Math.hypot(x2 - x1, y2 - y1);
          const d = a === "cam" && b === "map" ? `M ${x1 - 60} ${y1} L ${x1 - 60} ${y2} L ${x2 - 6} ${y2}` : `M ${x1} ${y1} L ${x2} ${y2}`;
          const pulso = (t * 0.8 + i * 0.13) % 1;
          return (
            <g key={i}>
              <path d={d} fill="none" stroke={pun ? C.verde : "rgba(255,255,255,0.85)"} strokeWidth={4} strokeDasharray={pun ? "12 10" : `${len * 2}`}
                strokeDashoffset={pun ? 0 : len * 2 * (1 - p)} markerEnd="url(#fl)" opacity={pun ? p : 1} />

            </g>
          );
        })}
        {t > 9.4 && <text x={95} y={575} fill={C.verde} fontFamily={F.sub} fontWeight={800} fontSize={24} opacity={interpolate(t, [9.4, 9.9], [0, 1], clamp)}>YOLO + profundidad</text>}
      </svg>
      {Object.entries(NODOS).map(([k, n]) => (
        <Nodo key={k} {...n} />
      ))}
      <Chip ini={0.8} x={110} y={790} color={C.verde}>ROS 2 Humble</Chip>
      <Chip ini={2.0} x={430} y={790} color={C.cian}>Intel NUC a bordo</Chip>
      <Chip ini={8.6} x={830} y={790} color={C.amarillo}>Laptop: RViz + YOLO11 (PyTorch)</Chip>
    </AbsoluteFill>
  );
};
const Nodo: React.FC<{ x: number; y: number; t: string; ini: number; c?: string }> = ({ x, y, t, ini, c = "white" }) => {
  const e = useResorte(ini);
  return (
    <div style={{ position: "absolute", left: x - BW / 2, top: y - BH / 2, width: BW, height: BH, borderRadius: 6, background: C.panel, border: `2px solid ${c}`,
      display: "flex", alignItems: "center", justifyContent: "center", textAlign: "center", fontFamily: F.sub, fontWeight: 700, fontSize: 27, color: "white", padding: 10,
      opacity: e }}>{t}</div>
  );
};

// ============================================================ ESC07 · Localización
const Cuaternion: React.FC = () => {
  const t = useT();
  const th = 40 * Math.sin(t * 1.3) + 20;
  return (
    <>
      <Panel x={110} y={190} w={1050} h={560} ini={0}>
        <div style={{ padding: 50, color: "white", fontFamily: F.txt }}>
          <div style={{ fontFamily: F.sub, fontWeight: 800, fontSize: 34, color: C.cian }}>Orientación como cuaternión unitario</div>
          <div style={{ fontSize: 58, marginTop: 40, fontWeight: 600 }}>q = (q<sub>x</sub>, q<sub>y</sub>, q<sub>z</sub>, q<sub>w</sub>)</div>
          <div style={{ fontSize: 46, marginTop: 50, fontWeight: 600, lineHeight: 1.5 }}>
            θ = atan2( 2(q<sub>w</sub>q<sub>z</sub> + q<sub>x</sub>q<sub>y</sub>), 1 − 2(q<sub>y</sub><sup>2</sup> + q<sub>z</sub><sup>2</sup>) )
          </div>
          <div style={{ fontFamily: F.sub, fontWeight: 700, fontSize: 28, color: C.gris, marginTop: 40 }}>rumbo del auto en el plano</div>
        </div>
      </Panel>
      <svg width={W} height={H} style={{ position: "absolute" }}>
        <circle cx={1500} cy={470} r={230} fill="none" stroke="rgba(255,255,255,0.15)" strokeWidth={3} />
        <line x1={1500} y1={470} x2={1760} y2={470} stroke="rgba(255,255,255,0.3)" strokeWidth={3} strokeDasharray="10 8" />
        <path d={`M ${1500 + 150} 470 A 150 150 0 0 0 ${1500 + 150 * Math.cos((th * Math.PI) / 180)} ${470 - 150 * Math.sin((th * Math.PI) / 180)}`} fill="none" stroke={C.amarillo} strokeWidth={6} />
        <AutoIcono x={1500} y={470} ang={th} tam={80} />
        <text x={1500} y={790} textAnchor="middle" fill={C.amarillo} fontFamily={F.num} fontSize={90}>θ = {th.toFixed(0)}°</text>
      </svg>
    </>
  );
};

const GraficaAN2: React.FC = () => {
  const t = useT();
  const an = D.an2;
  const X0 = 200, X1 = 1360, Y0 = 230, Y1 = 760;
  const ys = [...an.orb.map((p: number[]) => p[1]), ...an.ekf.map((p: number[]) => p[1])];
  const lo = Math.min(...ys) - 1, hi = Math.max(...ys) + 1;
  const px = (s: number) => X0 + ((X1 - X0) * s) / 3;
  const py = (v: number) => Y1 - ((Y1 - Y0) * (v - lo)) / (hi - lo);
  const hasta = interpolate(t, [0.5, 4.5], [0, 3], clamp);
  let d = "";
  an.ekf.forEach((p: number[], i: number) => { if (p[0] <= hasta) d += (i ? "L" : "M") + px(p[0]).toFixed(1) + " " + py(p[1]).toFixed(1); });
  let esc = "";
  const vis = an.orb.filter((p: number[]) => p[0] <= hasta);
  vis.forEach((p: number[], i: number) => {
    const sig = i + 1 < vis.length ? vis[i + 1][0] : hasta;
    esc += (i ? "L" : "M") + px(p[0]).toFixed(1) + " " + py(p[1]).toFixed(1) + "L" + px(sig).toFixed(1) + " " + py(p[1]).toFixed(1);
  });
  return (
    <>
      <Panel x={110} y={170} w={1320} h={680} />
      <svg width={W} height={H} style={{ position: "absolute" }}>
        {[0, 1, 2, 3].map((s) => (
          <g key={s}>
            <line x1={px(s)} y1={Y0} x2={px(s)} y2={Y1} stroke="rgba(255,255,255,0.1)" strokeWidth={2} />
            <text x={px(s)} y={Y1 + 40} textAnchor="middle" fill={C.gris} fontFamily={F.txt} fontSize={24}>{s} s</text>
          </g>
        ))}
        <text x={X0} y={Y0 - 22} fill={C.gris} fontFamily={F.sub} fontWeight={700} fontSize={26}>avance a lo largo de la ruta (cm), 3 s del recorrido real</text>
        <path d={esc} fill="none" stroke={C.rosa} strokeWidth={4} opacity={0.8} />
        <path d={d} fill="none" stroke={C.azul} strokeWidth={7} strokeLinecap="round" />
        {an.orb.filter((p: number[]) => p[0] <= hasta).map((p: number[], i: number) => (
          <circle key={i} cx={px(p[0])} cy={py(p[1])} r={10} fill={C.rosa} stroke="white" strokeWidth={2} />
        ))}
      </svg>
      <Chip ini={0.6} x={1470} y={300} color={C.rosa}>ORB-SLAM3: 15 Hz</Chip>
      <Chip ini={1.2} x={1470} y={390} color={C.azul}>EKF: 100 Hz</Chip>
      <Chip ini={2.6} x={1470} y={480} color={C.verde} tam={28}>Señal más suave</Chip>
    </>
  );
};

// Esquema del árbitro: un escaneo cae sobre las paredes (pose correcta) o fuera de ellas (salto)
const ESCANEO = Array.from({ length: 70 }, (_, i) => {
  const a = (i / 70) * Math.PI * 2;
  const dx = Math.cos(a), dy = Math.sin(a);
  const tx = dx > 0 ? 380 / dx : dx < 0 ? -300 / dx : 1e9;
  const ty = dy > 0 ? 230 / dy : dy < 0 ? -220 / dy : 1e9;
  let r = Math.min(tx, ty);
  const muro = dy < 0 && dx > 0.2 && 120 / dx < r && -120 * (dy / dx) > -220 ? 120 / dx : 1e9;   // muro interior
  r = Math.min(r, muro);
  return [dx * r, dy * r];
});
const Arbitro: React.FC = () => {
  const t = useT();
  const mal = interpolate(t, [2.4, 3.2], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  const cx = 640, cy = 480;
  const rot = 0.5 * mal, sx = 150 * mal, sy = 70 * mal;
  return (
    <>
      <svg width={W} height={H} style={{ position: "absolute" }}>
        <rect x={cx - 300} y={cy - 220} width={680} height={450} fill="rgba(24,42,78,0.6)" stroke="white" strokeWidth={8} />
        <line x1={cx + 120} y1={cy - 220} x2={cx + 120} y2={cy - 40} stroke="white" strokeWidth={8} />
        {ESCANEO.map(([x, y], i) => {
          const xr = x * Math.cos(rot) - y * Math.sin(rot) + sx, yr = x * Math.sin(rot) + y * Math.cos(rot) + sy;
          return <circle key={i} cx={cx + xr} cy={cy + yr} r={8} fill={mal > 0.5 ? C.rojo : C.verde} />;
        })}
        <AutoIcono x={cx + sx} y={cy + sy} ang={(-rot * 180) / Math.PI} color={mal > 0.5 ? C.rosa : C.azul} tam={30} />
      </svg>
      <Chip ini={0.4} x={1100} y={250} color={C.verde} tam={28}>Pose del filtro: el escaneo coincide con las paredes</Chip>
      <Chip ini={2.8} x={1100} y={330} color={C.rojo} tam={28}>Pose del salto: no coincide</Chip>
      <Chip ini={3.8} x={1100} y={450} color={C.amarillo} tam={30}>Se acepta el salto si S(z) &gt; S(x) + 0.05</Chip>
      <Chip ini={4.8} x={1100} y={540} color={C.cian} tam={30}>Compuerta χ² = 16.27</Chip>
    </>
  );
};

export const ESC07 = () => (
  <AbsoluteFill>
    <Fondo />
    <Tramo a={0} b={4.6} golpe={false}>
      <div style={{ position: "absolute", left: 210, top: 170, width: 1500, height: 726, borderRadius: 28, overflow: "hidden", boxShadow: "0 30px 80px rgba(0,0,0,0.6)" }}>
        <Clip src="V4p.mp4" desde={2} z0={1.0} z1={1.08} dur={4.6} />
      </div>
      <Chip ini={0.4} x={W / 2} y={120} ancla="centro" color={C.cian}>Pantalla de la laptop: puntos de ORB-SLAM3 y el mapa</Chip>
    </Tramo>
    <Tramo a={4.6} b={9.2}><Fondo /><Cuaternion /></Tramo>
    <Tramo a={9.2} b={14.6}><Fondo /><GraficaAN2 /></Tramo>
    <Tramo a={14.6} b={21}><Fondo /><Arbitro /></Tramo>
  </AbsoluteFill>
);

// ============================================================ ESC08 · Mapa
const Rejilla: React.FC = () => {
  const t = useT();
  const z = interpolate(t, [0.3, 3.8], [1, 7], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  return (
    <Mapa m={MB} caja={[0, 0, W, H]} zoom={z * 0.9} foco={[-1.2, -3.0]}>
      {(_, k) => (
        <>
          <defs>
            <pattern id="celda" width={MB.esc} height={MB.esc} patternUnits="userSpaceOnUse">
              <path d={`M ${MB.esc} 0 L 0 0 0 ${MB.esc}`} fill="none" stroke="rgba(0,229,255,0.7)" strokeWidth={1.6 * k} />
            </pattern>
          </defs>
          <rect width={MB.w} height={MB.h} fill="url(#celda)" opacity={interpolate(z, [2.5, 4.5], [0, 1], clamp)} />
        </>
      )}
    </Mapa>
  );
};

const PlanoLidar: React.FC = () => {
  const t = useT();
  const k = 620, piso = 800, x0 = 260;
  const laser = interpolate(t, [0.8, 1.8], [0, 1], clamp);
  const mesa = { x: x0 + 1.3 * k, w: 1.2 * k, h: 0.75 * k };
  const patas = [mesa.x + 20, mesa.x + mesa.w - 40];
  const yL = piso - 0.2 * k;
  return (
    <svg width={W} height={H} style={{ position: "absolute" }}>
      <line x1={0} y1={piso} x2={W} y2={piso} stroke="rgba(255,255,255,0.5)" strokeWidth={4} />
      <rect x={mesa.x} y={piso - mesa.h} width={mesa.w} height={24} rx={6} fill="#c9d6ff" />
      {patas.map((x) => <rect key={x} x={x} y={piso - mesa.h} width={20} height={mesa.h} fill="#c9d6ff" />)}
      <rect x={x0} y={piso - 0.17 * k} width={0.36 * k} height={0.1 * k} rx={14} fill={C.azul} />
      <circle cx={x0 + 0.07 * k} cy={piso - 0.05 * k} r={0.045 * k} fill="#222" stroke="white" strokeWidth={4} />
      <circle cx={x0 + 0.29 * k} cy={piso - 0.05 * k} r={0.045 * k} fill="#222" stroke="white" strokeWidth={4} />
      <rect x={x0 + 0.12 * k} y={yL - 16} width={52} height={30} rx={8} fill={C.amarillo} />
      <line x1={x0 + 0.12 * k + 52} y1={yL} x2={x0 + 0.12 * k + 52 + (patas[0] - x0 - 0.12 * k - 52) * laser} y2={yL} stroke={C.rojo} strokeWidth={6} />
      <line x1={patas[0] + 20} y1={yL} x2={patas[0] + 20 + (patas[1] - patas[0] - 20) * laser} y2={yL} stroke={C.rojo} strokeWidth={6} opacity={0.6} strokeDasharray="14 10" />
      {laser >= 1 && patas.map((x) => <circle key={"p" + x} cx={x} cy={yL} r={14} fill={C.rojo} stroke="white" strokeWidth={3} />)}
      <line x1={x0 - 60} y1={piso} x2={x0 - 60} y2={yL} stroke={C.amarillo} strokeWidth={4} />
      <text x={x0 - 80} y={(piso + yL) / 2 + 14} textAnchor="end" fill={C.amarillo} fontFamily={F.num} fontSize={48}>≈ 20 cm</text>
      <text x={mesa.x + mesa.w / 2} y={piso - mesa.h - 30} textAnchor="middle" fill="white" fontFamily={F.sub} fontWeight={800} fontSize={34}>mesa</text>
    </svg>
  );
};

export const ESC08 = () => {
  return (
    <AbsoluteFill>
      <Fondo />
      <Tramo a={0} b={3.2} golpe={false}>
        <Fondo /><Rejilla />
        <Chip ini={0.4} x={110} y={170} color={C.cian} tam={36}>Rejilla de 5 cm</Chip>
      </Tramo>
      <Tramo a={3.2} b={10.2}>
        <Fondo /><PlanoLidar />
        <Chip ini={0.3} x={110} y={170} color={C.rojo} tam={34}>Plano del LiDAR: unos 20 cm sobre el piso</Chip>
        <Chip ini={2.2} x={110} y={260} color={C.amarillo}>De una mesa solo detecta las patas</Chip>
      </Tramo>
      <Tramo a={13.4} b={17}>
        <ClipVertical src="V5.mp4" desde={74} cx={1420} alto={880} />
        <Chip ini={0.3} x={110} y={300} color={C.amarillo} tam={34}>YOLO11: 14 clases de muebles</Chip>
        <Chip ini={1.0} x={110} y={390} color={C.cian}>29 ms por imagen</Chip>
        <Chip ini={1.7} x={110} y={470} color={C.verde}>Cámara de profundidad</Chip>
      </Tramo>
      <Tramo a={10.2} b={13.4}>
        <Fondo />
        <CapaInaccesible />
        <Chip ini={0.6} x={110} y={170} color={C.rosa} tam={34}>Capa de inaccesibles: 13.5 m²</Chip>
      </Tramo>
    </AbsoluteFill>
  );
};
const CapaInaccesible: React.FC = () => {
  const t = useT();
  return <Mapa m={MB} caja={[300, 120, 1320, 760]} capa={interpolate(t, [0.8, 2.0], [0, 1], clamp)} />;
};

// ============================================================ ESC09 · Planeación y control
const ArbolRRT: React.FC = () => {
  const t = useT();
  const r = D.rrt;
  const n = Math.floor(interpolate(t, [0.3, 3.6], [0, r.n], { ...clamp, easing: Easing.in(Easing.quad) }));
  const pr = interpolate(t, [3.8, 5.0], [0, 1], clamp);
  const ap = interpolate(t, [5.2, 6.0], [0, 1], clamp);
  return (
    <Mapa m={MA} caja={[60, 130, 1250, 760]}>
      {(P, k) => {
        let d = "";
        r.ruta.forEach((p: number[], i: number) => { const [x, y] = P(p[0], p[1]); d += (i ? "L" : "M") + x.toFixed(1) + " " + y.toFixed(1); });
        let ramas = "";
        for (let i = 0; i < n; i++) {
          const [a, b, c, e] = r.ramas[i];
          const [x1, y1] = P(a, b), [x2, y2] = P(c, e);
          ramas += `M${x1.toFixed(1)} ${y1.toFixed(1)}L${x2.toFixed(1)} ${y2.toFixed(1)}`;
        }
        const [sx, sy] = P(0, 0), [gx, gy] = P(r.meta[0], r.meta[1]);
        return (
          <>
            {ap > 0 && <path d={camino(D.an5.ekf as Pt[], 1e9, P)} fill="none" stroke={C.naranja} strokeWidth={6 * k} opacity={0.75 * ap} />}
            <path d={ramas} stroke="rgba(255,61,127,0.38)" strokeWidth={1.3 * k} fill="none" />
            <path d={d} fill="none" stroke={C.cian} strokeWidth={9 * k} strokeLinecap="round" pathLength={1} strokeDasharray="1" strokeDashoffset={1 - pr} />
            <circle cx={sx} cy={sy} r={14 * k} fill={C.azul} stroke="white" strokeWidth={3 * k} />
            <circle cx={gx} cy={gy} r={16 * k} fill={C.verde} stroke="white" strokeWidth={3 * k} />
          </>
        );
      }}
    </Mapa>
  );
};

export const ESC09 = () => (
  <AbsoluteFill>
    <Fondo />
    <Tramo a={0} b={6.6} golpe={false}>
      <Fondo /><ArbolRRT />
      <Chip ini={0.4} x={1360} y={250} color={C.rosa} tam={34}>Árbol de RRT*</Chip>
      <Chip ini={4.0} x={1360} y={340} color={C.cian} tam={30}>Ruta con arcos de 0.6 m</Chip>
      <Chip ini={5.3} x={1360} y={430} color={C.naranja} tam={30}>Ruta del mapeo, reutilizable</Chip>
    </Tramo>
    <Tramo a={6.6} b={11}>
      <ClipVertical src="V2.mp4" desde={9} cx={1350} alto={880} />
      <Texto x={110} y={330} ini={0.3} tam={64} peso={800}>Pure pursuit</Texto>
      <Texto x={110} y={420} ini={1.0} tam={36} peso={500} color={C.gris} ancho={800}>Calcula el ángulo de dirección para seguir la ruta</Texto>
    </Tramo>
    <Tramo a={11} b={15}>
      <ClipVertical src="V6.mp4" desde={4} cx={1350} alto={880} />
      <Texto x={110} y={250} ini={0.2} tam={52} peso={800}>Se detiene</Texto>
      <Chip ini={0.4} x={110} y={340} color={C.rojo}>Ante un obstáculo, en 0.08 s</Chip>
      <Chip ini={1.0} x={110} y={420} color={C.rojo}>Ante una persona, en 0.10 s</Chip>
      <Chip ini={1.6} x={110} y={500} color={C.rojo}>Si pierde su pose</Chip>
    </Tramo>
  </AbsoluteFill>
);

// ============================================================ ESC10 / ESC17 · Explorador (AN7)
const Explorador: React.FC<{ dur: number; caja: [number, number, number, number] }> = ({ dur, caja }) => {
  const t = useT();
  const a = D.an7;
  const hasta = interpolate(t, [0.2, dur], [0, a.dur], clamp);
  return (
    <Mapa m={MC} caja={caja}
      revelar={
        <g>
          {(a.ekf as Pt[]).filter((p, i) => p !== null && i % 3 === 0 && p[0] <= hasta).map((p, i) => {
            const P = (x: number, y: number) => [((x - MC.x0) / MC.res) * MC.esc, MC.h - ((y - MC.y0) / MC.res) * MC.esc];
            const [x, y] = P(p![1], p![2]);
            return <circle key={i} cx={x} cy={y} r={(3.2 / MC.res) * MC.esc} fill="white" />;
          })}
        </g>
      }>
      {(P, k) => {
        const u = ultimo(a.ekf, hasta);
        return (
          <>
            <path d={camino(a.ekf, hasta, P)} fill="none" stroke={C.cian} strokeWidth={6 * k} strokeLinejoin="round" />
            {a.metas.filter((m: any) => m.t <= hasta).map((m: any, i: number) => {
              const [x, y] = P(m.x, m.y);
              const s = 18 * k;
              return m.ok ? (
                <circle key={i} cx={x} cy={y} r={s} fill="none" stroke={C.verde} strokeWidth={5 * k} />
              ) : (
                <g key={i} stroke={C.rojo} strokeWidth={5 * k}><line x1={x - s} y1={y - s} x2={x + s} y2={y + s} /><line x1={x - s} y1={y + s} x2={x + s} y2={y - s} /></g>
              );
            })}
            {u && <circle cx={P(u[0], u[1])[0]} cy={P(u[0], u[1])[1]} r={16 * k} fill={C.azul} stroke="white" strokeWidth={4 * k} />}
          </>
        );
      }}
    </Mapa>
  );
};

export const ESC10 = () => (
  <AbsoluteFill>
    <Fondo />
    <Explorador dur={9.2} caja={[60, 120, 1200, 780]} />
    <Insignia texto="×60" />
    <Chip ini={0.8} x={1240} y={300} color={C.cian} tam={28}>Frontera: celda libre junto a una desconocida</Chip>
    <Chip ini={2.4} x={1240} y={390} color={C.amarillo} tam={30}>J = min(ℓ, 3 m) − d − |Δθ|/π</Chip>
    <Chip ini={4.0} x={1240} y={480} color={C.verde} tam={28}>Círculo: meta alcanzada</Chip>
    <Chip ini={4.4} x={1240} y={560} color={C.rojo} tam={28}>Cruz: meta descartada</Chip>
  </AbsoluteFill>
);

// ============================================================ ESC11 · Diseño experimental
const QS = [["Q1", "Localización confiable"], ["Q2", "Llegar a la meta pedida"], ["Q3", "Precisión"], ["Q4", "Mapeo sin conductor"]];
const ES = [["E1", "Gazebo", [0, 1]], ["E2", "Simulación vs. auto", []], ["E3", "Mapeo", [0]], ["E4", "Metas en RViz", [1]], ["E5", "Marcas P1–P11", [2]], ["E6", "Explorador", [3, 0]]] as [string, string, number[]][];
export const ESC11 = () => {
  const t = useT();
  const qx = (i: number) => 150 + i * 420, ex = (i: number) => 120 + i * 285;
  return (
    <AbsoluteFill>
      <Fondo />
      <svg width={W} height={H} style={{ position: "absolute" }}>
        {ES.map(([, , qs], i) =>
          qs.map((q) => {
            const p = interpolate(t, [6.2 + i * 0.12, 6.8 + i * 0.12], [0, 1], clamp);
            const x1 = ex(i) + 125, y1 = 560, x2 = qx(q) + 190, y2 = 390;
            return <line key={i + "-" + q} x1={x1} y1={y1} x2={x1 + (x2 - x1) * p} y2={y1 + (y2 - y1) * p} stroke={C.cian} strokeWidth={4} opacity={0.8} />;
          }),
        )}
      </svg>
      {QS.map(([q, txt], i) => (
        <Panel key={q} x={qx(i)} y={230} w={380} h={160} ini={0.4 + i * 1.3} borde={C.amarillo}>
          <div style={{ padding: 22, color: "white" }}>
            <div style={{ fontFamily: F.num, fontSize: 56, color: C.amarillo, lineHeight: 1 }}>{q}</div>
            <div style={{ fontFamily: F.sub, fontWeight: 800, fontSize: 28, marginTop: 6 }}>{txt}</div>
          </div>
        </Panel>
      ))}
      {ES.map(([e, txt], i) => (
        <Panel key={e} x={ex(i)} y={560} w={250} h={150} ini={5.3 + i * 0.15} borde={C.cian}>
          <div style={{ padding: 18, color: "white" }}>
            <div style={{ fontFamily: F.num, fontSize: 50, color: C.cian, lineHeight: 1 }}>{e}</div>
            <div style={{ fontFamily: F.sub, fontWeight: 700, fontSize: 24, marginTop: 6 }}>{txt}</div>
          </div>
        </Panel>
      ))}
    </AbsoluteFill>
  );
};

// ============================================================ ESC12 · E1 simulación
export const ESC12 = () => (
  <AbsoluteFill>
    <Fondo />
    <Tramo a={0} b={3.6} golpe={false}>
      <Fondo />
      <Contador ini={0.3} a={20} suf="/20" x={560} y={280} tam={260} color={C.verde} />
      <Texto x={420} y={560} ini={0.6} tam={44} ancho={400}>metas</Texto>
      <Contador ini={1.2} a={3.4} dec={1} suf=" cm" x={1340} y={280} tam={260} color={C.cian} />
      <Texto x={1180} y={560} ini={1.5} tam={44} ancho={500}>error real</Texto>
    </Tramo>
    <Tramo a={3.6} b={9.2}>
      <Fondo />
      <Tarjeta src="figs/sim_navigation.png" x={160} y={180} w={1600} h={680} papel ajuste="contain" z0={1} z1={1.5} dur={5.6} fx={85} fy={50} />
      <Chip ini={0.4} x={W - 60} y={118} ancla="der" color={C.cian} tam={24}>Figura del reporte (Gazebo)</Chip>
    </Tramo>
    <Tramo a={9.2} b={15}>
      <Fondo />
      <Tarjeta src="figs/sim_jumps.png" x={110} y={170} w={980} h={660} papel ajuste="contain" z0={1} z1={1.08} dur={5.8} />
      <Texto x={1170} y={210} ini={0.4} tam={40} color={C.rosa}>ORB-SLAM3 falló por</Texto>
      <Contador ini={0.6} a={4.7} dec={1} suf=" m" x={1170} y={270} tam={180} color={C.rosa} ancla="izq" />
      <Texto x={1170} y={500} ini={2.2} tam={40} color={C.azul}>el filtro se mantuvo en</Texto>
      <Contador ini={2.4} a={12.4} dec={1} suf=" cm" x={1170} y={560} tam={160} color={C.cian} ancla="izq" />
    </Tramo>
  </AbsoluteFill>
);

// ============================================================ ESC13 · E2 del simulador al auto
const DIFS = [
  ["El LiDAR ve la carrocería", "retroceso siempre bloqueado", "se quitan los retornos cercanos"],
  ["Reversa débil: +51 adelante, −9 atrás", "las maniobras no se mueven", "compensación de reversa calibrada"],
  ["Giroscopio contado dos veces", "giros 4–16 % de más", "rumbo solo del giroscopio"],
  ["Guarda la última velocidad", "sigue si el control muere", "watchdog a bordo"],
  ["Freno de fábrica silencioso", "paros sin explicación", "parámetros al arrancar"],
  ["Ancho de banda inalámbrico", "la rejilla completa satura el enlace", "rejilla recortada"],
  ["LiDAR a 20 cm del piso", "mesas y puertas parecen libres", "capa de inaccesibles"],
  ["Obstáculos falsos delgados", "pasillos parecen bloqueados", "ruta aprendida"],
  ["Personas junto al auto", "pasillos cerrados al navegar", "capa fija al navegar"],
];
export const ESC13 = () => {
  const t = useT();
  const y0 = interpolate(t, [0.8, 11.0], [900, -820], clamp);
  return (
    <AbsoluteFill>
      <Clip src="V1.mp4" desde={33} z0={1.1} z1={1.2} dur={11.5} estilo={{ filter: "brightness(0.25) blur(3px)" }} />
      <div style={{ position: "absolute", left: 0, top: 0, width: W, height: H, overflow: "hidden", maskImage: "linear-gradient(transparent 20%, black 30%, black 76%, transparent 86%)" }}>
        {DIFS.map((d, i) => {
          const y = y0 + i * 180;
          const centro = Math.abs(y + 70 - H / 2) < 140;
          const resalta = false && centro;
          return (
            <div key={i} style={{ position: "absolute", left: 160, top: y, width: 1600, height: 150, borderRadius: 22, background: resalta ? "rgba(255,230,0,0.16)" : C.panel,
              border: `3px solid ${resalta ? C.amarillo : C.borde}`, display: "flex", alignItems: "center", gap: 30, padding: "0 30px", color: "white",
              transform: `scale(${resalta ? 1.04 : 1})` }}>
              <div style={{ fontFamily: F.num, fontSize: 70, color: resalta ? C.amarillo : C.cian, width: 60 }}>{i + 1}</div>
              <div style={{ fontFamily: F.sub, fontWeight: 800, fontSize: 32, width: 640 }}>{d[0]}</div>
              <div style={{ fontFamily: F.sub, fontWeight: 600, fontSize: 26, width: 420, color: C.rosa }}>{d[1]}</div>
              <div style={{ fontFamily: F.sub, fontWeight: 600, fontSize: 26, width: 420, color: C.verde }}>{d[2]}</div>
            </div>
          );
        })}
      </div>
      <Grande ini={0.3} y={130} tam={52}>Diferencias entre la simulación y el auto real</Grande>
    </AbsoluteFill>
  );
};

// ============================================================ ESC14 · E3 mapeo con el control (AN5)
const OdometriaAN5: React.FC<{ dur: number }> = ({ dur }) => {
  const t = useT();
  const a = D.an5;
  const hasta = interpolate(t, [0.2, dur], [0, a.dur], clamp);
  return (
    <Mapa m={MA} caja={[60, 120, 1240, 780]} zoom={0.92}>
      {(P, k) => {
        const ue = ultimo(a.ekf, hasta), ur = ultimo(a.ruedas, hasta);
        return (
          <>
            <path d={camino(a.ruedas, hasta, P)} fill="none" stroke={C.naranja} strokeWidth={6 * k} strokeLinejoin="round" />
            <path d={camino(a.ekf, hasta, P)} fill="none" stroke={C.azul} strokeWidth={7 * k} strokeLinejoin="round" />
            {ur && ue && <line x1={P(ur[0], ur[1])[0]} y1={P(ur[0], ur[1])[1]} x2={P(ue[0], ue[1])[0]} y2={P(ue[0], ue[1])[1]} stroke="white" strokeWidth={3 * k} strokeDasharray={`${10 * k} ${8 * k}`} />}
            {ur && <circle cx={P(ur[0], ur[1])[0]} cy={P(ur[0], ur[1])[1]} r={14 * k} fill={C.naranja} stroke="white" strokeWidth={3 * k} />}
            {ue && <circle cx={P(ue[0], ue[1])[0]} cy={P(ue[0], ue[1])[1]} r={14 * k} fill={C.azul} stroke="white" strokeWidth={3 * k} />}
          </>
        );
      }}
    </Mapa>
  );
};
export const ESC14 = () => (
  <AbsoluteFill>
    <Fondo />
    <Tramo a={0} b={4} golpe={false}>
      <Clip src="V4.mp4" desde={16.6} z0={1.05} z1={1.15} dur={4} />
      <Vineta />
      <Chip ini={0.3} x={110} y={170} color={C.cian} tam={32}>Mapa A: 143 s de manejo, 82.4 m² libres</Chip>
    </Tramo>
    <Tramo a={4} b={11.5}>
      <Fondo />
      <OdometriaAN5 dur={7.2} />
      <Insignia texto="×20" />
      <Chip ini={0.3} x={1330} y={300} color={C.azul}>Filtro (EKF)</Chip>
      <Chip ini={0.6} x={1330} y={390} color={C.naranja}>Solo ruedas</Chip>
      <Chip ini={3.0} x={1330} y={500} color={C.amarillo} tam={28}>Diferencia máxima: 6.5 m</Chip>
    </Tramo>
  </AbsoluteFill>
);

// ============================================================ ESC15 · E4 metas en tiempo de ejecución
const Secuestro: React.FC = () => {
  const t = useT();
  const sube = interpolate(t, [0.6, 1.2], [0, 1], clamp);
  const mueve = interpolate(t, [1.2, 2.6], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  const baja = interpolate(t, [2.6, 3.0], [0, 1], clamp);
  const ok = interpolate(t, [3.6, 4.0], [0, 1], clamp);
  const A: [number, number] = [0.5, -1.0], B: [number, number] = [1.6, -5.2];
  const x = A[0] + (B[0] - A[0]) * mueve, y = A[1] + (B[1] - A[1]) * mueve;
  const alto = sube * (1 - baja);
  return (
    <Mapa m={MA} caja={[60, 120, 1240, 780]}>
      {(P, k) => {
        const [px, py] = P(x, y);
        const [bx, by] = P(B[0], B[1]);
        return (
          <>
            <ellipse cx={px} cy={py + 10 * k} rx={(30 + 20 * alto) * k} ry={(14 + 8 * alto) * k} fill="rgba(0,0,0,0.5)" />
            <g transform={`translate(0 ${-50 * alto * k})`}>
              <g transform={`translate(${px} ${py}) scale(${1 + 0.35 * alto}) translate(${-px} ${-py})`}><AutoIcono x={px} y={py} ang={90} tam={30 * k} /></g>
            </g>
            {ok > 0 && <circle cx={bx} cy={by} r={(40 + 120 * ok) * k} fill="none" stroke={C.verde} strokeWidth={5 * k} opacity={1 - ok * 0.6} />}
          </>
        );
      }}
    </Mapa>
  );
};
export const ESC15 = () => (
  <AbsoluteFill>
    <Fondo />
    <Tramo a={0} b={6.8} golpe={false}>
      <Fondo />
      <div style={{ position: "absolute", left: 60, top: 220, width: 880, height: 600, borderRadius: 26, overflow: "hidden", boxShadow: "0 30px 80px rgba(0,0,0,0.6)" }}>
        <Clip src="V4p.mp4" desde={4} z0={1.15} z1={1.3} dur={6.8} x={30} />
      </div>
      <div style={{ position: "absolute", left: 980, top: 220, width: 880, height: 600, borderRadius: 26, overflow: "hidden", boxShadow: "0 30px 80px rgba(0,0,0,0.6)" }}>
        <Clip src="V4.mp4" desde={16.2} z0={1.0} z1={1.1} dur={6.8} />
      </div>
      <Chip ini={0.4} x={80} y={150} color={C.cian} tam={28}>RViz en la laptop</Chip>
      <Chip ini={0.7} x={1000} y={150} color={C.verde} tam={28}>El auto en la sala</Chip>
      <Chip ini={4.2} x={W / 2} y={840} ancla="centro" color={C.amarillo} tam={30}>Meta elegida con el auto en marcha</Chip>
    </Tramo>
    <Tramo a={6.8} b={9.6}>
      <ClipVertical src="V5.mp4" desde={98} cx={1420} alto={880} />
      <Contador ini={0.3} a={4} suf="/4" x={480} y={230} tam={300} color={C.verde} />
      <Texto x={270} y={540} ini={0.6} tam={44} ancho={520}>metas alcanzadas</Texto>
      <Chip ini={1.0} x={110} y={660} color={C.cian} tam={28}>Error medio según el filtro: 7.5 cm</Chip>
    </Tramo>
    <Tramo a={9.6} b={15.5} deriva>
      <Fondo /><Secuestro />
      <Chip ini={0.6} x={1330} y={330} color={C.rosa} tam={30}>Lo cambiamos de lugar a mano</Chip>
      <Chip ini={3.0} x={1330} y={420} color={C.verde} tam={30}>Se volvió a ubicar sin reiniciar</Chip>
    </Tramo>
  </AbsoluteFill>
);

// ============================================================ ESC16 · E5 precisión (AN6)
const MarcasAN6: React.FC<{ dur: number }> = ({ dur }) => {
  const t = useT();
  const a = D.an6;
  const hasta = interpolate(t, [0.2, dur], [0, a.dur], clamp);
  const n = a.llegadas.filter((l: any) => l.t <= hasta && l.ok).length;
  return (
    <>
      <Mapa m={MB} caja={[60, 110, 1220, 800]} zoom={1.25} foco={[-1.6, -3.6]}>
        {(P, k) => {
          const u = ultimo(a.ekf, hasta);
          return (
            <>
              <path d={camino(a.mapeo, 1e9, P)} fill="none" stroke={C.naranja} strokeWidth={4 * k} opacity={0.45} />
              <path d={camino(a.ekf, hasta, P)} fill="none" stroke={C.azul} strokeWidth={6 * k} />
              {a.marcas.map((m: any) => {
                const [x, y] = P(m.x, m.y);
                const l = a.llegadas.find((q: any) => q.n === m.n);
                const on = l && l.t <= hasta;
                const pulso = on ? interpolate(hasta - l.t, [0, 6], [1, 0], clamp) : 0;
                return (
                  <g key={m.n}>
                    {pulso > 0 && <circle cx={x} cy={y} r={(14 + 40 * (1 - pulso)) * k} fill="none" stroke={C.verde} strokeWidth={4 * k} opacity={pulso} />}
                    <circle cx={x} cy={y} r={13 * k} fill={on ? C.verde : "#555"} stroke="white" strokeWidth={3 * k} />
                    <text x={x + 18 * k} y={y - 14 * k} fill="white" fontFamily={F.sub} fontWeight={800} fontSize={26 * k}>{m.n}</text>
                  </g>
                );
              })}
              {u && <circle cx={P(u[0], u[1])[0]} cy={P(u[0], u[1])[1]} r={15 * k} fill={C.azul} stroke="white" strokeWidth={4 * k} />}
            </>
          );
        }}
      </Mapa>
      <div style={{ position: "absolute", left: 1340, top: 230, fontFamily: F.num, fontWeight: 700, fontSize: 150, color: C.verde, lineHeight: 1, fontVariantNumeric: "tabular-nums" }}>{n}/11</div>
    </>
  );
};
export const ESC16 = () => (
  <AbsoluteFill>
    <Fondo />
    <Tramo a={0} b={5.4} golpe={false}>
      <ClipVertical src="V3.mp4" desde={40} cx={1380} alto={900} />
      <Tarjeta src="fotos/I3.jpg" x={180} y={210} w={420} h={560} ini={0.4} z1={1.1} dur={5.4} />
      <Chip ini={1.2} x={110} y={810} color={C.amarillo} tam={28}>La cinta es solo para medir; el auto no la ve</Chip>
    </Tramo>
    <Tramo a={5.4} b={10.3}>
      <Fondo />
      <MarcasAN6 dur={4.6} />
      <Insignia texto="×53" />
      <Chip ini={0.4} x={1340} y={500} color={C.azul} tam={26}>Recorrido 4, configuración final</Chip>
      <Chip ini={3.4} x={1340} y={580} color={C.verde} tam={26}>Sin paros, 7.8 s por marca</Chip>
    </Tramo>
    <Tramo a={10.3} b={15}>
      <Fondo />
      <Tarjeta src="figs/real_errors.png" x={110} y={180} w={1700} h={620} papel ajuste="contain" z0={1} z1={1.6} dur={4.7} fx={96} fy={45} />
      <Chip ini={0.4} x={W - 60} y={118} ancla="der" color={C.cian} tam={24}>Figura del reporte: 31 llegadas</Chip>
      <Chip ini={2.4} x={1180} y={815} color={C.amarillo} tam={30}>En promedio se pasa 4.2 cm de la marca</Chip>
    </Tramo>
    <Tramo a={15} b={24.5} deriva>
      <Fondo />
      <Texto x={110} y={200} ini={0.2} tam={44} color={C.gris} ancho={1500}>error medio de regreso (referencia LiDAR)</Texto>
      <Contador ini={0.3} a={5.2} dec={1} suf=" cm" x={110} y={280} tam={280} color={C.cian} ancla="izq" />
      <Chip ini={0.6} x={1100} y={270} color={C.cian} tam={32}>IC 95 %: de 3.9 a 6.6 cm</Chip>
      <Chip ini={2.8} x={1100} y={360} color={C.amarillo} tam={32}>Se pasa en promedio 4.2 cm</Chip>
      <Chip ini={4.5} x={1100} y={450} color={C.verde} tam={32}>Desviación por eje: 1.2 y 1.9 cm</Chip>
    </Tramo>
  </AbsoluteFill>
);

// ============================================================ ESC17 · E6 mapeo sin conductor y árbitro (AN7 + AN3)
const ORB3 = (D.an3.orb as Pt[]).filter((p) => p !== null) as [number, number, number][];
const FOCO_AN3: [number, number] = [
  (D.an3.ekf[0] + ORB3.reduce((s, p) => s + p[1], 0) / ORB3.length) / 2,
  (D.an3.ekf[1] + ORB3.reduce((s, p) => s + p[2], 0) / ORB3.length) / 2,
];
const SaltoAN3: React.FC = () => {
  const t = useT();
  const a = D.an3;
  const hasta = interpolate(t, [0.6, 6.5], [0, 30], clamp);
  const cnt = Math.round(interpolate(t, [0.6, 6.5], [0, 1167], { ...clamp, easing: Easing.out(Easing.quad) }));
  return (
    <>
      <Mapa m={MC} caja={[60, 120, 1240, 780]} zoom={1.35} foco={FOCO_AN3}>
        {(P, k) => {
          const [ex, ey] = P(a.ekf[0], a.ekf[1]);
          const pts = (a.orb as Pt[]).filter((p) => p !== null && p[0] <= hasta) as [number, number, number][];
          const u = pts.length ? P(pts[pts.length - 1][1], pts[pts.length - 1][2]) : null;
          return (
            <>
              {pts.map((p, i) => {
                const [x, y] = P(p[1], p[2]);
                const s = 9 * k;
                const reciente = hasta - p[0] < 1.2;
                return (
                  <g key={i} stroke={reciente ? C.rojo : C.rosa} strokeWidth={(reciente ? 4 : 2.5) * k} opacity={reciente ? 1 : 0.6}>
                    <line x1={x - s} y1={y - s} x2={x + s} y2={y + s} /><line x1={x - s} y1={y + s} x2={x + s} y2={y - s} />
                  </g>
                );
              })}
              {u && <line x1={ex} y1={ey} x2={u[0]} y2={u[1]} stroke="white" strokeWidth={3 * k} strokeDasharray={`${10 * k} ${8 * k}`} />}
              {u && <text x={(ex + u[0]) / 2} y={(ey + u[1]) / 2 - 16 * k} fill="white" fontFamily={F.num} fontSize={56 * k} textAnchor="middle">4.8 m</text>}
              <circle cx={ex} cy={ey} r={(30 + 10 * Math.sin(t * 6)) * k} fill="none" stroke={C.azul} strokeWidth={4 * k} />
              <circle cx={ex} cy={ey} r={16 * k} fill={C.azul} stroke="white" strokeWidth={4 * k} />
            </>
          );
        }}
      </Mapa>
      <div style={{ position: "absolute", left: 1330, top: 200, fontFamily: F.num, fontWeight: 700, fontSize: 130, color: C.rosa, lineHeight: 1, fontVariantNumeric: "tabular-nums" }}>{cnt}</div>
      <Texto x={1330} y={350} ini={0.6} tam={32} peso={600} ancho={560}>poses de ORB-SLAM3 rechazadas</Texto>
    </>
  );
};
export const ESC17 = () => (
  <AbsoluteFill>
    <Fondo />
    <Tramo a={0} b={5} golpe={false}>
      <Fondo />
      <Explorador dur={4.7} caja={[60, 120, 1200, 780]} />
      <Insignia texto="×120" />
      <Chip ini={0.4} x={1240} y={330} color={C.cian} tam={30}>Mapa C: 9 min sin conductor</Chip>
      <Chip ini={1.2} x={1240} y={420} color={C.verde} tam={30}>94.5 m² libres</Chip>
    </Tramo>
    <Tramo a={5} b={13} deriva>
      <Fondo /><SaltoAN3 />
      <Chip ini={1.0} x={1330} y={480} color={C.azul} tam={28}>El filtro no se mueve</Chip>
      <Chip ini={3.0} x={1330} y={565} color={C.amarillo} tam={28}>Giro a mano de 119°; 77 vetos</Chip>
      <Chip ini={4.4} x={1330} y={650} color={C.verde} tam={28}>Puntaje del LiDAR: 0.96</Chip>
    </Tramo>
  </AbsoluteFill>
);

// ============================================================ ESC18 · Conclusiones
const RESP = [
  ["Q1", "El LiDAR rechazó saltos de 4.7 m en simulación y de 4.8 m en el auto real."],
  ["Q2", "20 de 20 metas en simulación y 4 de 4 en el auto real."],
  ["Q3", "Error medio de 5.2 cm (IC 95 %: 3.9 a 6.6 cm)."],
  ["Q4", "Mapa de la sala en 9 min, sin conductor."],
];
const Palomita: React.FC<{ ini: number; q: string; txt: string; y: number }> = ({ ini, q, txt, y }) => {
  const e = useResorte(ini);
  return (
    <div style={{ position: "absolute", left: 960, top: y, width: 880, display: "flex", alignItems: "center", gap: 22, opacity: e, transform: `translateX(${(1 - e) * 80}px)` }}>
      <div style={{ fontFamily: F.num, fontWeight: 800, fontSize: 40, color: C.amarillo, width: 70 }}>{q}</div>
      <div style={{ fontFamily: F.sub, fontWeight: 600, fontSize: 30, color: "white", lineHeight: 1.25, flex: 1 }}>{txt}</div>
    </div>
  );
};
export const ESC18 = () => {
  const c = React.useContext(EscenaCtx);
  const a10 = ESCENAS.find((e) => e.id === "ESC18")!.voz![1].ini;   // inicio real de A10 (después de S07)
  return (
    <AbsoluteFill>
      {/* C3: Sergio (S07) y C4: Alan (A10); el clip C4 empieza 0.4 s antes de su voz */}
      <Tramo a={0} b={a10 - 0.3} golpe={false}>
        <ClipVertical src="C3.mp4" desde={0} cx={500} alto={900} x={92} zoom={1.45} origen="50% 78%" />
      </Tramo>
      <Tramo a={a10 - 0.3} b={c.dur} golpe={false}>
        <ClipVertical src="C4.mp4" desde={0.1} cx={500} alto={900} x={34} ini={-2} zoom={1.4} origen="50% 80%" />
      </Tramo>
      <AbsoluteFill style={{ background: "linear-gradient(90deg, transparent 40%, rgba(12,12,12,0.8) 55%)" }} />
      {RESP.map(([q, txt], i) => <Palomita key={q} ini={0.8 + i * 2.4} q={q} txt={txt} y={200 + i * 135} />)}
      <Chip ini={a10 + 0.2} x={960} y={770} color={C.naranja} tam={26}>Trabajo futuro: orientación final y medición con captura de movimiento</Chip>
    </AbsoluteFill>
  );
};

// ============================================================ ESC19 · Cierre
const ChipFila: React.FC<{ ini: number; color: string; children: React.ReactNode }> = ({ ini, color, children }) => {
  const e = useResorte(ini);
  return (
    <div style={{ transform: `scale(${e})`, opacity: Math.min(1, e * 1.5), padding: "10px 22px", borderRadius: 999, background: C.panel, border: `3px solid ${color}`,
      color: "white", fontFamily: F.sub, fontWeight: 800, fontSize: 30 }}>{children}</div>
  );
};
export const ESC19 = () => {
  const t = useT();
  const negro = interpolate(t, [4.8, 6], [0, 1], clamp);
  return (
    <AbsoluteFill>
      <Clip src="V7.mp4" desde={42} z0={1.1} z1={1.2} dur={6} estilo={{ filter: "blur(14px) brightness(0.35)" }} />
      <Grande ini={0.2} y={240} tam={72}>Gracias</Grande>
      <Texto x={W / 2 - 800} y={380} ini={0.5} tam={36} ancho={1600} peso={800}>
        <div style={{ textAlign: "center" }}>LiDAR-Verified ORB-SLAM3 and RRT* Navigation for an Autonomous Ackermann Robotic Car</div>
      </Texto>
      <Texto x={W / 2 - 800} y={500} ini={0.8} tam={34} ancho={1600} peso={700} color={C.cian}>
        <div style={{ textAlign: "center" }}>Edgar Alan Rangel Jiménez y Sergio Jafet Arizmendi Rojas, INAOE</div>
      </Texto>
      <div style={{ position: "absolute", left: 0, top: 640, width: W, display: "flex", justifyContent: "center", gap: 24 }}>
        <Texto x={0} y={0} ini={1.2} tam={30} peso={500} color={C.gris} ancho={W}><div style={{ textAlign: "center" }}>Hecho con ROS 2, ORB-SLAM3, un EKF, RRT* y PyTorch</div></Texto>
      </div>
      <AbsoluteFill style={{ background: "black", opacity: negro }} />
    </AbsoluteFill>
  );
};

export const COMPONENTES: Record<string, React.FC> = { ESC01, ESC02, ESC03, ESC04, ESC05, ESC06, ESC07, ESC08, ESC09, ESC10, ESC11, ESC12, ESC13, ESC14, ESC15, ESC16, ESC17, ESC18, ESC19 };
export { Img, staticFile };
