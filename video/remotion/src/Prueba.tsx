// Prueba del entorno: título con rebote, contador y subtítulo palabra por palabra.
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

const palabras = ["regresa", "a", "5", "cm", "de", "donde", "lo", "pidas"];

export const Prueba = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({ frame: f, fps, config: { damping: 9, stiffness: 160 } });
  const cm = interpolate(f, [10, 55], [0, 5.2], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const activa = Math.floor(interpolate(f, [30, 85], [0, palabras.length], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
  return (
    <AbsoluteFill style={{ background: "radial-gradient(circle at 30% 20%, #1d2b64, #0b0b12)", alignItems: "center", justifyContent: "center" }}>
      <div style={{ fontFamily: "Anton", fontSize: 150, color: "white", transform: `scale(${pop})`, letterSpacing: 2 }}>ERROR DE REGRESO</div>
      <div style={{ fontFamily: "Bebas Neue", fontSize: 260, color: "#00e5ff", lineHeight: 1 }}>{cm.toFixed(1)} cm</div>
      <div style={{ position: "absolute", bottom: 90, fontFamily: "Montserrat", fontWeight: 900, fontSize: 70, textTransform: "uppercase" }}>
        {palabras.map((p, i) => (
          <span key={i} style={{ margin: "0 12px", color: i === activa - 1 ? "#ffe600" : "white", WebkitTextStroke: "6px black", paintOrder: "stroke fill",
            display: "inline-block", transform: i === activa - 1 ? "scale(1.15)" : "none", opacity: i < activa ? 1 : 0.25 }}>{p}</span>
        ))}
      </div>
    </AbsoluteFill>
  );
};
