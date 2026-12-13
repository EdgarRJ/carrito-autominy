import { continueRender, delayRender, staticFile } from "remotion";

export const FPS = 30;
export const W = 1920;
export const H = 1080;

export const C = {
  fondo: "#121314",
  fondo2: "#1a1c1e",
  blanco: "#ffffff",
  azul: "#3d9be0",
  cian: "#56B4E9",
  rosa: "#CC79A7",
  amarillo: "#F0E442",
  verde: "#1fa982",
  naranja: "#E69F00",
  rojo: "#D55E00",
  gris: "#a3a6aa",
  panel: "rgba(24,26,28,0.92)",
  borde: "rgba(255,255,255,0.14)",
};

export const F = { titulo: "Inter", num: "Inter", sub: "Inter", txt: "Inter" };

// Las fuentes se cargan antes del primer cuadro (si no, Chrome dibuja con la de respaldo)
const fuentes: [string, string, string, string?][] = [
  ["Anton", "Anton-Regular.ttf", "400"],
  ["Bebas Neue", "BebasNeue-Regular.ttf", "400"],
  ["Montserrat", "Montserrat-VF.ttf", "100 900"],
  ["Montserrat", "Montserrat-Italic-VF.ttf", "100 900", "italic"],
  ["Inter", "Inter-VF.ttf", "100 900"],
];
if (typeof document !== "undefined") {
  const h = delayRender("fuentes");
  Promise.all(
    fuentes.map(([f, a, w, s]) =>
      new FontFace(f, `url(${staticFile("fonts/" + a)})`, { weight: w, style: s ?? "normal" }).load().then((ff) => document.fonts.add(ff)),
    ),
  ).then(() => continueRender(h));
}
