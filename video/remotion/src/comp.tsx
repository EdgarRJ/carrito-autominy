// Componentes reutilizables del video: fondos, clips, textos, contadores, mapas y subtítulos.
import React from "react";
import {
  AbsoluteFill, Easing, Img, interpolate, OffthreadVideo, spring, staticFile, useCurrentFrame, useVideoConfig,
} from "remotion";
import { C, F, FPS, H, W } from "./estilo";
import { SECCIONES } from "./guion";

export const s2f = (s: number) => Math.round(s * FPS);
/** Duración de la escena en curso: la del guion y la real (más larga si la voz lo pide). */
export const EscenaCtx = React.createContext({ durGuion: 0, dur: 0 });
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** Rampa 0→1 entre los segundos a y b de la escena (con suavizado). */
export const useRampa = (a: number, b: number, ease = Easing.bezier(0.22, 1, 0.36, 1)) => {
  const f = useCurrentFrame();
  return interpolate(f / FPS, [a, b], [0, 1], { ...clamp, easing: ease });
};

/** Resorte que arranca en el segundo `ini` de la escena. */
export const useResorte = (ini: number, damping = 24, stiffness = 150) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: f - s2f(ini), fps, config: { damping, stiffness } });
};

/** Visible solo entre los segundos a y b de la escena, con fundido corto. */
export const Ventana: React.FC<{ a: number; b: number; fade?: number; children: React.ReactNode }> = ({ a, b, fade = 0.2, children }) => {
  const f = useCurrentFrame();
  const t = f / FPS;
  if (t < a - 0.01 || t > b + 0.01) return null;
  const o = Math.min(interpolate(t, [a, a + fade], [0, 1], clamp), interpolate(t, [b - fade, b], [1, 0], clamp));
  return <AbsoluteFill style={{ opacity: o }}>{children}</AbsoluteFill>;
};

// ---------------------------------------------------------------- fondos
export const Fondo: React.FC<{ tono?: string }> = ({ tono = C.fondo2 }) => {
  return <AbsoluteFill style={{ background: `linear-gradient(180deg, ${tono} 0%, ${C.fondo} 100%)` }} />;
};

export const Vineta: React.FC<{ fuerza?: number }> = ({ fuerza = 0.55 }) => (
  <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 50%, transparent 55%, rgba(0,0,0,${fuerza}) 100%)`, pointerEvents: "none" }} />
);

// ---------------------------------------------------------------- video
type ClipProps = { src: string; desde: number; z0?: number; z1?: number; dur?: number; x?: number; y?: number; vel?: number; estilo?: React.CSSProperties };

/** Clip a pantalla completa (recorte tipo "cover") con acercamiento lento. */
export const Clip: React.FC<ClipProps> = ({ src, desde, z0 = 1.04, z1 = 1.12, dur = 6, x = 50, y = 50, vel = 1, estilo }) => {
  const f = useCurrentFrame();
  const z = interpolate(f, [0, s2f(dur)], [z0, z1], clamp);
  return (
    <AbsoluteFill style={{ overflow: "hidden", ...estilo }}>
      <OffthreadVideo
        src={staticFile("clips/" + src)}
        trimBefore={s2f(desde)}
        playbackRate={vel}
        muted
        style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: `${x}% ${y}%`, transform: `scale(${z})`, transformOrigin: `${x}% ${y}%` }}
      />
    </AbsoluteFill>
  );
};

/** Clip vertical en tarjeta flotante, con el mismo clip desenfocado de fondo. */
export const ClipVertical: React.FC<ClipProps & { cx?: number; alto?: number; giro?: number; fondo?: boolean; ini?: number; etiqueta?: string; zoom?: number; origen?: string }> = ({
  src, desde, vel = 1, cx = W / 2, alto = 900, giro = 0, fondo = true, ini = 0, etiqueta, x = 50, y = 50, zoom = 1, origen = "50% 50%",
}) => {
  const f = useCurrentFrame();
  const e = useResorte(ini, 14, 140);
  const ancho = (alto * 9) / 16;
  const flota = Math.sin(f / 40) * 6;
  return (
    <AbsoluteFill>
      {fondo && (
        <AbsoluteFill style={{ overflow: "hidden" }}>
          <OffthreadVideo src={staticFile("clips/" + src)} trimBefore={s2f(desde)} playbackRate={vel} muted
            style={{ width: "100%", height: "100%", objectFit: "cover", filter: "blur(38px) brightness(0.45) saturate(1.3)", transform: "scale(1.2)" }} />
        </AbsoluteFill>
      )}
      <div
        style={{
          position: "absolute", left: cx - ancho / 2, top: (H - alto) / 2 + flota, width: ancho, height: alto, borderRadius: 34, overflow: "hidden",
          boxShadow: "0 30px 80px rgba(0,0,0,0.6), 0 0 0 3px rgba(255,255,255,0.12)",
          transform: `scale(${0.85 + 0.15 * e}) rotate(${giro * (1 - 0.3 * e)}deg)`, opacity: e,
        }}
      >
        <OffthreadVideo src={staticFile("clips/" + src)} trimBefore={s2f(desde)} playbackRate={vel} muted
          style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: `${x}% ${y}%`, transform: `scale(${zoom})`, transformOrigin: origen }} />
        {etiqueta && (
          <div style={{ position: "absolute", left: 18, top: 18, padding: "6px 14px", borderRadius: 999, background: "rgba(0,0,0,0.55)", color: "white", fontFamily: F.sub, fontWeight: 700, fontSize: 22 }}>
            {etiqueta}
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};

/** Imagen fija en tarjeta (fotos o figuras del reporte) con acercamiento. */
export const Tarjeta: React.FC<{ src: string; x: number; y: number; w: number; h: number; ini?: number; z0?: number; z1?: number; dur?: number; fx?: number; fy?: number; papel?: boolean; ajuste?: "cover" | "contain" }> = ({
  src, x, y, w, h, ini = 0, z0 = 1, z1 = 1.08, dur = 6, fx = 50, fy = 50, papel = false, ajuste = "cover",
}) => {
  const f = useCurrentFrame();
  const e = useResorte(ini, 15, 140);
  const z = interpolate(f, [s2f(ini), s2f(ini + dur)], [z0, z1], clamp);
  return (
    <div style={{ position: "absolute", left: x, top: y, width: w, height: h, borderRadius: 26, overflow: "hidden", background: papel ? "white" : "black",
      boxShadow: "0 30px 80px rgba(0,0,0,0.55)", opacity: e, transform: `translateY(${(1 - e) * 60}px) scale(${0.92 + 0.08 * e})` }}>
      <Img src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: ajuste, transform: `scale(${z})`, transformOrigin: `${fx}% ${fy}%`, padding: papel ? 18 : 0 }} />
    </div>
  );
};

// ---------------------------------------------------------------- texto
export const Etiqueta: React.FC<{ seccion: string; num?: string; sub?: string }> = ({ seccion, num, sub }) => {
  const e = useResorte(0.05, 16, 160);
  const e2 = useResorte(0.25, 16, 160);
  return (
    <div style={{ position: "absolute", left: 60, top: 54, display: "flex", alignItems: "center", gap: 16, transform: `translateX(${(1 - e) * -30}px)`, opacity: e }}>
      {num && <div style={{ fontFamily: F.titulo, fontWeight: 800, fontSize: 30, color: C.fondo, background: "white", borderRadius: 4, padding: "0 12px", lineHeight: 1.35 }}>{num}</div>}
      <div style={{ fontFamily: F.titulo, fontWeight: 800, fontSize: 34, color: "white", textShadow: "0 2px 8px rgba(0,0,0,0.6)" }}>{seccion}</div>
      {sub && (
        <div style={{ fontFamily: F.sub, fontWeight: 500, fontSize: 28, color: "rgba(255,255,255,0.75)", opacity: e2, textShadow: "0 2px 8px rgba(0,0,0,0.7)" }}>{sub}</div>
      )}
    </div>
  );
};

/** Barra de progreso arriba, con los 7 elementos del reporte. */
export const Progreso: React.FC<{ t: number; total: number; seccion?: string }> = ({ t, total, seccion }) => (
  <div style={{ position: "absolute", left: 0, top: 0, width: W, height: 5, background: "rgba(255,255,255,0.12)" }}>
    <div style={{ width: `${(100 * t) / total}%`, height: "100%", background: "white" }} />
    {seccion && (
      <div style={{ position: "absolute", right: 24, top: 16, fontFamily: F.sub, fontWeight: 600, fontSize: 18, color: "rgba(255,255,255,0.7)" }}>
        {SECCIONES.indexOf(seccion) + 1}/7 {seccion}
      </div>
    )}
  </div>
);

export const Chip: React.FC<{ ini: number; color?: string; x: number; y: number; children: React.ReactNode; tam?: number; ancla?: "izq" | "centro" | "der" }> = ({
  ini, color = C.cian, x, y, children, tam = 32, ancla = "izq",
}) => {
  const e = useResorte(ini);
  const tx = ancla === "centro" ? "-50%" : ancla === "der" ? "-100%" : "0%";
  return (
    <div style={{ position: "absolute", left: x, top: y, transform: `translateX(${tx}) translateY(${(1 - e) * 14}px)`, opacity: e,
      padding: `${tam * 0.3}px ${tam * 0.55}px`, borderRadius: 4, background: C.panel, borderLeft: `6px solid ${color}`, color: "white",
      fontFamily: F.sub, fontWeight: 600, fontSize: tam * 0.92, whiteSpace: "nowrap", boxShadow: "0 6px 18px rgba(0,0,0,0.35)" }}>
      {children}
    </div>
  );
};

export const Grande: React.FC<{ ini: number; x?: number; y: number; tam?: number; color?: string; children: React.ReactNode; fuente?: string; ancho?: number; alinear?: "center" | "left" }> = ({
  ini, x = W / 2, y, tam = 120, color = "white", children, fuente = F.titulo, ancho = 1700, alinear = "center",
}) => {
  const e = useResorte(ini);
  return (
    <div style={{ position: "absolute", left: alinear === "center" ? x - ancho / 2 : x, top: y, width: ancho, textAlign: alinear, fontFamily: fuente, fontWeight: 800, fontSize: tam, color, lineHeight: 1.1,
      transform: `translateY(${(1 - e) * 20}px)`, opacity: e, textShadow: "0 4px 18px rgba(0,0,0,0.6)", letterSpacing: -0.5 }}>
      {children}
    </div>
  );
};

/** Número que cuenta desde 0 (o desde `de`) hasta `a`. */
export const Contador: React.FC<{ ini: number; dur?: number; de?: number; a: number; dec?: number; pre?: string; suf?: string; x: number; y: number; tam?: number; color?: string; ancla?: "izq" | "centro" }> = ({
  ini, dur = 1.2, de = 0, a, dec = 0, pre = "", suf = "", x, y, tam = 160, color = C.cian, ancla = "centro",
}) => {
  const f = useCurrentFrame();
  const t = f / FPS;
  const v = interpolate(t, [ini, ini + dur], [de, a], { ...clamp, easing: Easing.out(Easing.cubic) });
  const e = useResorte(ini);
  return (
    <div style={{ position: "absolute", left: x, top: y, transform: `translateX(${ancla === "centro" ? "-50%" : "0"})`, opacity: e,
      fontFamily: F.num, fontWeight: 700, fontSize: tam * 0.8, color, lineHeight: 1, whiteSpace: "nowrap", letterSpacing: -2, fontVariantNumeric: "tabular-nums" }}>
      {pre}{v.toFixed(dec)}{suf}
    </div>
  );
};

/** Aviso discreto de toma a cámara pendiente. */
export const Pendiente: React.FC<{ texto: string }> = ({ texto }) => (
  <div style={{ position: "absolute", right: 28, bottom: 26, padding: "8px 16px", borderRadius: 10, background: "rgba(255,159,28,0.92)", color: "#111",
    fontFamily: F.sub, fontWeight: 800, fontSize: 20 }}>
    ● Falta toma: {texto}
  </div>
);

// ---------------------------------------------------------------- mapas
export type MapInfo = { img: string; x0: number; y0: number; res: number; w: number; h: number; esc: number; capa?: string };
export type Pt = [number, number, number] | null;

export const aPx = (m: MapInfo) => (x: number, y: number): [number, number] => [((x - m.x0) / m.res) * m.esc, m.h - ((y - m.y0) / m.res) * m.esc];

/** Mapa ajustado a una caja; `foco` (m) y `zoom` mueven la cámara. Los hijos dibujan en píxeles del mapa. */
export const Mapa: React.FC<{ m: MapInfo; caja: [number, number, number, number]; zoom?: number; foco?: [number, number]; capa?: number; revelar?: React.ReactNode;
  children?: (P: (x: number, y: number) => [number, number], k: number) => React.ReactNode }> = ({ m, caja, zoom = 1, foco, capa = 0, revelar, children }) => {
  const [bx, by, bw, bh] = caja;
  const s = Math.min(bw / m.w, bh / m.h) * zoom;
  const P = aPx(m);
  const [fx, fy] = foco ? P(foco[0], foco[1]) : [m.w / 2, m.h / 2];
  const id = "rev" + m.img.replace(/\W/g, "");
  return (
    <div style={{ position: "absolute", left: bx, top: by, width: bw, height: bh, overflow: "hidden" }}>
      <div style={{ position: "absolute", left: bw / 2 - fx * s, top: bh / 2 - fy * s, width: m.w, height: m.h, transform: `scale(${s})`, transformOrigin: "0 0" }}>
        {revelar ? (
          <svg width={m.w} height={m.h} style={{ position: "absolute", left: 0, top: 0 }}>
            <defs><mask id={id}>{revelar}</mask></defs>
            <image href={staticFile("datos/" + m.img)} width={m.w} height={m.h} mask={`url(#${id})`} style={{ imageRendering: "pixelated" }} />
          </svg>
        ) : (
          <Img src={staticFile("datos/" + m.img)} style={{ position: "absolute", width: m.w, height: m.h, imageRendering: "pixelated" }} />
        )}
        {m.capa && capa > 0 && <Img src={staticFile("datos/" + m.capa)} style={{ position: "absolute", width: m.w, height: m.h, opacity: capa, imageRendering: "pixelated" }} />}
        <svg width={m.w} height={m.h} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>{children?.(P, 1 / s)}</svg>
      </div>
    </div>
  );
};

/** Trayectoria [t,x,y] dibujada hasta el tiempo `hasta` (s de datos); null = salto sin línea. */
export const camino = (pts: Pt[], hasta: number, P: (x: number, y: number) => [number, number]) => {
  let d = "";
  let nuevo = true;
  for (const p of pts) {
    if (p === null) { nuevo = true; continue; }
    if (p[0] > hasta) break;
    const [x, y] = P(p[1], p[2]);
    d += (nuevo ? "M" : "L") + x.toFixed(1) + " " + y.toFixed(1);
    nuevo = false;
  }
  return d;
};

export const ultimo = (pts: Pt[], hasta: number): [number, number] | null => {
  let u: [number, number] | null = null;
  for (const p of pts) {
    if (p === null) continue;
    if (p[0] > hasta) break;
    u = [p[1], p[2]];
  }
  return u;
};

// ---------------------------------------------------------------- subtítulos estilo TikTok
type Palabra = { w: string; a: number; b: number };

/** Tiempos estimados (sin voz todavía): ~2.6 palabras/s, más pausa en la puntuación. */
export const estimar = (texto: string, ini: number, fin: number): Palabra[] => {
  const ws = texto.split(/\s+/).filter(Boolean);
  const peso = ws.map((w) => w.replace(/[^\p{L}\p{N}*]/gu, "").length + 2 + (/[.,:;?!…]$/.test(w) ? 4 : 0));
  const tot = peso.reduce((a, b) => a + b, 0);
  const durTot = Math.min(fin - ini, ws.length / 2.6);
  let t = ini;
  return ws.map((w, i) => {
    const d = (durTot * peso[i]) / tot;
    const r = { w, a: t, b: t + d };
    t += d;
    return r;
  });
};

const paginas = (ps: Palabra[]) => {
  const out: Palabra[][] = [];
  let cur: Palabra[] = [];
  for (const p of ps) {
    cur.push(p);
    const largo = cur.map((c) => c.w).join(" ").length;
    if (cur.length >= 4 || largo > 22 || /[.,:;?!…]$/.test(p.w)) { out.push(cur); cur = []; }
  }
  if (cur.length) out.push(cur);
  return out;
};

export const Subtitulos: React.FC<{ palabras: Palabra[]; y?: number }> = ({ palabras, y = H - 190 }) => {
  const f = useCurrentFrame();
  const t = f / FPS;
  const pags = paginas(palabras);
  const pag = pags.find((pg) => t >= pg[0].a - 0.05 && t <= pg[pg.length - 1].b + 0.25);
  if (!pag) return null;
  const e = spring({ frame: f - s2f(pag[0].a - 0.05), fps: FPS, config: { damping: 12, stiffness: 260 } });
  return (
    <div style={{ position: "absolute", left: 0, top: y, width: W, display: "flex", justifyContent: "center", gap: 18, opacity: Math.min(1, e * 2) }}>
      {pag.map((p, i) => {
        const activa = t >= p.a && t < p.b + 0.02;
        const dicha = t >= p.a;
        return (
          <span key={i} style={{ fontFamily: F.sub, fontWeight: 800, fontSize: 56, color: activa ? C.amarillo : "white", opacity: dicha ? 1 : 0.6,
            WebkitTextStroke: "8px black", paintOrder: "stroke fill", display: "inline-block" }}>
            {p.w}
          </span>
        );
      })}
    </div>
  );
};

export const Destello: React.FC<{ color?: string; dur?: number }> = ({ color = "white", dur = 6 }) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, dur], [0.18, 0], clamp);
  return <AbsoluteFill style={{ background: color, opacity: o, pointerEvents: "none" }} />;
};
