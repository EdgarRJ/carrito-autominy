// Video completo: escenas + etiqueta de sección + subtítulos + barra de progreso + música + efectos.
import React from "react";
import { AbsoluteFill, Audio, interpolate, Sequence, staticFile, useCurrentFrame } from "remotion";
import { FPS } from "./estilo";
import { Destello, EscenaCtx, Etiqueta, estimar, Pendiente, Progreso, s2f, Subtitulos } from "./comp";
import { ESCENAS, INICIO, TOTAL, V } from "./guion";
import { COMPONENTES } from "./escenas";

const palabrasDe = (i: number) => {
  const e = ESCENAS[i];
  return (e.voz ?? []).flatMap((v, k) => {
    if (V[v.id]) return V[v.id].palabras.map((p) => ({ ...p, a: p.a + v.ini, b: p.b + v.ini }));   // voz grabada (voces.py)
    const fin = k + 1 < e.voz!.length ? e.voz![k + 1].ini - 0.3 : e.dur - 0.6;
    return estimar(v.texto, v.ini, fin);
  });
};

// Efectos: [segundo absoluto, archivo, volumen]
const idx = (id: string) => ESCENAS.findIndex((e) => e.id === id);
const en = (id: string, t: number) => INICIO[idx(id)] + t;
const SFX: [number, string, number][] = [
  [6.0, "riser", 0.55], [8.0, "impacto", 0.9],
  ...INICIO.slice(2).map((t) => [t - 0.28, "whoosh", 0.25] as [number, string, number]),
  [en("ESC12", 1.5), "ding", 0.5], [en("ESC15", 7.4), "ding", 0.5], [en("ESC16", 10.0), "ding", 0.5],
  ...[0, 1, 2, 3].map((i) => [en("ESC18", 0.8 + i * 2.4), "tick", 0.6] as [number, string, number]),
  [en("ESC10", 2.4), "click", 0.5], [en("ESC07", 18.4), "pop", 0.45], [en("ESC08", 10.8), "riser", 0.3],
];

// La música baja mientras alguien habla (≈ −18 dB respecto a los tramos sin voz)
const HABLA = ESCENAS.flatMap((e, k) => (e.voz ?? []).filter((v) => V[v.id]).map((v) => [INICIO[k] + v.ini, INICIO[k] + v.ini + V[v.id].dur]));
const duck = (t: number) => Math.max(0, ...HABLA.map(([a, b]) => interpolate(t, [a - 0.4, a, b, b + 0.5], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })));

/** Acercamiento lento y continuo (≈4 % por escena): evita cuadros congelados mientras un gráfico se queda en pantalla. */
const Deriva: React.FC<{ dur: number; children: React.ReactNode }> = ({ dur, children }) => {
  const f = useCurrentFrame();
  return <AbsoluteFill style={{ transform: `scale(${1 + 0.04 * Math.min(1, f / (dur * FPS))})` }}>{children}</AbsoluteFill>;
};

export const Video: React.FC<{ musica?: number }> = ({ musica = 0.5 }) => {
  const f = useCurrentFrame();
  const t = f / FPS;
  const i = Math.max(0, INICIO.findIndex((s, k) => t >= s && t < s + ESCENAS[k].dur));
  const e = ESCENAS[i];
  return (
    <AbsoluteFill style={{ background: "black" }}>
      {ESCENAS.map((esc, k) => {
        const Comp = COMPONENTES[esc.id];
        return (
          <Sequence key={esc.id} from={s2f(INICIO[k])} durationInFrames={s2f(esc.dur)}>
            <EscenaCtx.Provider value={{ durGuion: esc.durGuion ?? esc.dur, dur: esc.dur }}><Deriva dur={esc.dur}><Comp /></Deriva></EscenaCtx.Provider>
            {(esc.voz ?? []).filter((v) => V[v.id]).map((v) => (
              <Sequence key={v.id} from={s2f(v.ini)}><Audio src={staticFile(V[v.id].archivo)} /></Sequence>
            ))}
            {esc.seccion && esc.id !== "ESC02" && <Etiqueta seccion={esc.seccion} num={esc.num} sub={esc.sub} />}
            {esc.voz && <Subtitulos palabras={palabrasDe(k)} />}
            {esc.pend && <Pendiente texto={esc.pend} />}
          </Sequence>
        );
      })}
      {INICIO.slice(2).map((s, k) => (
        <Sequence key={"d" + k} from={s2f(s)} durationInFrames={7}><Destello /></Sequence>
      ))}
      <Sequence from={s2f(8)} durationInFrames={8}><Destello dur={8} /></Sequence>
      {e.id !== "ESC01" && e.id !== "ESC19" && <Progreso t={t} total={TOTAL} seccion={e.seccion} />}
      <Audio src={staticFile("audio/musica.wav")} volume={(fr) => musica * (1 - 0.875 * duck(fr / FPS)) * interpolate(fr / FPS, [TOTAL - 2.5, TOTAL], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })} />
      {SFX.map(([s, n, v], k) => (
        <Sequence key={"s" + k} from={Math.max(0, s2f(s))} durationInFrames={s2f(2.5)}>
          <Audio src={staticFile("sfx/" + n + ".wav")} volume={v} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
