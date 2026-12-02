#!/usr/bin/env python3
"""Genera worlds/hall_lab.sdf y sus texturas (siempre salen iguales: la semilla es fija).

  /usr/bin/python3 scripts/generar_mundo.py

NO es el plano real del laboratorio del INAOE: es un hall inventado de 14 x 10 m, parecido en estilo.
La cámara del carro va a 25 cm del suelo, así que la textura importante es la de abajo (piso y zócalos).
Coordenadas: esquina suroeste en (0, 0), x al este, y al norte.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
MUNDOS = os.path.join(AQUI, "..", "worlds")
TEX = os.path.join(MUNDOS, "texturas")
LX, LY, ALTO = 14.0, 10.0, 2.5
PPM = 160  # pixeles por metro
modelos = []


# ---------------------------------------------------------------- texturas
def ruido(rng, w, h, amp):
    """Manchas de varios tamaños (da esquinas que ORB puede seguir de cerca y de lejos)."""
    out = np.zeros((h, w))
    for esc, a in ((64, 1.0), (24, 0.8), (8, 0.6), (3, 0.4)):
        g = rng.normal(0, 1, (h // esc + 2, w // esc + 2)).astype(np.float32)
        out += a * np.asarray(Image.fromarray(g).resize((w, h), Image.BILINEAR))
    return out * amp


def base(rng, w, h, color, amp=7):
    a = np.array(color)[None, None, :] + ruido(rng, w, h, amp)[:, :, None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def color(rng, lo=20, hi=235):
    return tuple(int(c) for c in rng.integers(lo, hi, 3))


def cartel(rng, d, x, y, w, h):
    """Cartel con bloques y renglones de 'texto'."""
    d.rectangle([x, y, x + w, y + h], fill=color(rng, 120, 250), outline=(30, 30, 30), width=2)
    for _ in range(int(rng.integers(3, 7))):
        x0, y0 = x + rng.uniform(0, .7) * w, y + rng.uniform(0, .7) * h
        caja = [x0, y0, x0 + rng.uniform(.1, .3) * w, y0 + rng.uniform(.1, .3) * h]
        (d.rectangle if rng.random() < .6 else d.ellipse)(caja, fill=color(rng))
    yy = y + h * .5
    while yy < y + h - 6:
        xx = x + 5
        while xx < x + w - 10:
            p = rng.uniform(4, 16)
            d.rectangle([xx, yy, min(xx + p, x + w - 4), yy + 3], fill=(25, 25, 40))
            xx += p + rng.uniform(3, 7)
        yy += 8


def tex_muro(nombre, largo, rng, ventanas=False):
    w, h = int(largo * PPM), int(ALTO * PPM)
    im = base(rng, w, h, (212, 200, 170))
    d = ImageDraw.Draw(im)
    d.rectangle([0, h - 18, w, h], fill=(95, 80, 70))  # zócalo
    if ventanas:
        x = 12
        while x + 130 < w:
            d.rectangle([x, 60, x + 130, h - 150], fill=(35, 80, 160))
            for i in range(2):
                for j in range(2):
                    bx, by = x + 7 + i * 62, 67 + j * ((h - 222) // 2)
                    d.rectangle([bx, by, bx + 54, by + (h - 222) // 2 - 7], fill=color(rng, 170, 250))
                    for _ in range(6):
                        ex, ey = bx + rng.uniform(0, 40), by + rng.uniform(0, 50)
                        d.ellipse([ex, ey, ex + 14, ey + 12], fill=color(rng, 60, 180))
            x += 150
    for _ in range(int(largo * 2.2)):  # carteles bajos, donde mira la cámara
        pw, ph = rng.uniform(50, 120), rng.uniform(50, 110)
        cartel(rng, d, rng.uniform(4, w - pw - 4), rng.uniform(h - 175, h - ph - 22), pw, ph)
    for _ in range(int(largo * 1.2)):  # carteles altos
        pw, ph = rng.uniform(60, 130), rng.uniform(60, 120)
        cartel(rng, d, rng.uniform(4, w - pw - 4), rng.uniform(40, h - 320), pw, ph)
    for _ in range(int(largo * 40)):  # raspones
        x, y = rng.uniform(0, w), rng.uniform(h * .5, h)
        d.line([x, y, x + rng.normal(0, 10), y + rng.normal(0, 8)], fill=color(rng, 60, 190), width=int(rng.integers(1, 4)))
    im.save(os.path.join(TEX, nombre))


def tex_piso(nombre, rng):
    ppm = 200
    w, h, t = int(LX * ppm), int(LY * ppm), int(.33 * ppm)
    a = np.zeros((h, w, 3))
    for y in range(0, h, t):
        for x in range(0, w, t):
            a[y:y + t, x:x + t] = np.array([176, 172, 160]) + rng.normal(0, 13) + rng.normal(0, 4, 3)
    a += ruido(rng, w, h, 7)[:, :, None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for x in range(0, w, t):
        d.line([x, 0, x, h], fill=(110, 106, 100), width=3)
    for y in range(0, h, t):
        d.line([0, y, w, y], fill=(110, 106, 100), width=3)
    for _ in range(9000):  # manchas y desgaste
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(1.5, 7)
        d.ellipse([x, y, x + r, y + r * rng.uniform(.5, 1.6)], fill=color(rng, 70, 215))
    im.save(os.path.join(TEX, nombre))


def tex_objeto(nombre, rng, tono, carteles=3, w=384, h=384):
    im = base(rng, w, h, tono, 10)
    d = ImageDraw.Draw(im)
    d.rectangle([2, 2, w - 3, h - 3], outline=tuple(int(c * .5) for c in tono), width=5)
    for _ in range(carteles):
        pw, ph = rng.uniform(.2, .42) * w, rng.uniform(.18, .4) * h
        cartel(rng, d, rng.uniform(6, w - pw - 6), rng.uniform(6, h - ph - 6), pw, ph)
    for _ in range(110):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        d.line([x, y, x + rng.normal(0, 9), y + rng.normal(0, 9)], fill=color(rng, 20, 200), width=2)
    im.filter(ImageFilter.SMOOTH).save(os.path.join(TEX, nombre))


# ---------------------------------------------------------------- SDF
def material(tex):
    if isinstance(tex, str):
        return ("<material><diffuse>1 1 1 1</diffuse><specular>0.05 0.05 0.05 1</specular><pbr><metal>"
                f"<albedo_map>texturas/{tex}</albedo_map><roughness>0.95</roughness><metalness>0.0</metalness>"
                "</metal></pbr></material>")
    c = " ".join(f"{v:.2f}" for v in tex)
    return f"<material><ambient>{c} 1</ambient><diffuse>{c} 1</diffuse></material>"


def solido(nombre, geom, pose, tex):
    modelos.append(f"""    <model name="{nombre}"><static>true</static><pose>{pose}</pose><link name="l">
      <collision name="c"><geometry>{geom}</geometry></collision>
      <visual name="v"><geometry>{geom}</geometry>{material(tex)}</visual></link></model>""")


def caja(nombre, x, y, sx, sy, sz, tex, z0=0.0, yaw=0.0):
    solido(nombre, f"<box><size>{sx} {sy} {sz}</size></box>", f"{x} {y} {z0 + sz / 2} 0 0 {yaw}", tex)


def caja_caras(nombre, x, y, sx, sy, sz, texs, z0=0.0, yaw=0.0):
    """Caja con una textura distinta en cada cara (+x, -x, +y, -y). Con la misma en todas, un lado se ve idéntico
    al otro y ORB-SLAM3 cierra lazos falsos volteados 180° (nos pasó)."""
    e = 0.01
    caras = [(sx / 2 - e / 2, 0, e, sy), (-sx / 2 + e / 2, 0, e, sy), (0, sy / 2 - e / 2, sx - 2 * e, e), (0, -sy / 2 + e / 2, sx - 2 * e, e)]
    vis = "".join(f"""
      <visual name="v{i}"><pose>{cx} {cy} {-e / 2} 0 0 0</pose><geometry><box><size>{a} {b} {sz - e}</size></box></geometry>{material(t)}</visual>"""
                  for i, ((cx, cy, a, b), t) in enumerate(zip(caras, texs)))
    tapa = f"""
      <visual name="tapa"><pose>0 0 {sz / 2 - e / 2} 0 0 0</pose><geometry><box><size>{sx} {sy} {e}</size></box></geometry>{material(texs[0])}</visual>"""
    modelos.append(f"""    <model name="{nombre}"><static>true</static><pose>{x} {y} {z0 + sz / 2} 0 0 {yaw}</pose><link name="l">
      <collision name="c"><geometry><box><size>{sx} {sy} {sz}</size></box></geometry></collision>{vis}{tapa}</link></model>""")


def cilindro(nombre, x, y, r, h, tex, z0=0.0):
    solido(nombre, f"<cylinder><radius>{r}</radius><length>{h}</length></cylinder>", f"{x} {y} {z0 + h / 2} 0 0 0", tex)


def main():
    os.makedirs(TEX, exist_ok=True)
    for v in os.listdir(TEX):
        os.remove(os.path.join(TEX, v))
    semilla = [100]

    def rng():
        semilla[0] += 1
        return np.random.default_rng(semilla[0])

    tex_piso("piso.png", rng())
    caja("piso", LX / 2, LY / 2, LX + 1, LY + 1, 0.1, "piso.png", z0=-0.1)

    g = 0.1  # grosor de muro
    for i in range(4):  # muros sur y norte en 4 tramos, para que no se repita la textura
        x = (i + .5) * LX / 4
        for lado, y in (("sur", -g / 2), ("norte", LY + g / 2)):
            t = f"muro_{lado}_{i}.png"
            tex_muro(t, LX / 4, rng(), ventanas=(lado == "sur"))
            caja(f"muro_{lado}_{i}", x, y, LX / 4, g, ALTO, t)
    for i in range(3):
        y = (i + .5) * LY / 3
        for lado, x in (("oeste", -g / 2), ("este", LX + g / 2)):
            t = f"muro_{lado}_{i}.png"
            tex_muro(t, LY / 3, rng())
            caja(f"muro_{lado}_{i}", x, y, g, LY / 3, ALTO, t)
    # muro central en x = 7 con dos pasos de 1.8 m (y 2.4-4.2 y 7.0-8.8)
    for i, (y0, y1) in enumerate([(0, 2.4), (4.2, 7.0), (8.8, LY)]):
        ts = [f"muro_centro_{i}_{k}.png" for k in range(4)]
        for k, t in enumerate(ts):
            tex_muro(t, y1 - y0 if k < 2 else 0.8, rng())
        caja_caras(f"muro_centro_{i}", 7.0, (y0 + y1) / 2, 0.15, y1 - y0, ALTO, ts)

    def obj(nombre, x, y, sx, sy, sz, tono, yaw=0.0, carteles=3):
        ts = [f"{nombre}_{k}.png" for k in range(4)]
        for t in ts:
            tex_objeto(t, rng(), tono, carteles)
        caja_caras(nombre, x, y, sx, sy, sz, ts, yaw=yaw)

    beige, carton, madera, gris, rojo = (205, 190, 160), (176, 134, 88), (140, 98, 62), (135, 142, 150), (150, 60, 50)
    for i, (x, y) in enumerate([(3.5, 5.0), (10.3, 5.0)]):
        obj(f"columna_{i}", x, y, 0.4, 0.4, ALTO, beige)
    obj("gabinete_sur_0", 4.5, 0.30, 2.0, 0.5, 1.0, gris, carteles=6)
    obj("gabinete_sur_1", 9.5, 0.30, 1.5, 0.5, 0.8, madera, carteles=5)
    obj("gabinete_oeste", 0.30, 6.0, 0.5, 1.6, 1.2, gris, carteles=6)
    obj("lockers_este", 13.7, 5.5, 0.5, 2.0, 1.8, rojo, carteles=6)
    obj("escritorio_norte", 11.5, 9.65, 3.0, 0.6, 0.75, madera, carteles=6)
    obj("caja_0", 4.9, 4.7, 0.5, 0.5, 0.5, carton, yaw=0.4)
    obj("caja_1", 2.7, 3.7, 0.4, 0.4, 0.45, carton, yaw=-0.3)
    obj("caja_2", 8.0, 5.9, 0.6, 0.6, 0.6, carton, yaw=0.2)
    obj("caja_3", 11.2, 3.8, 0.5, 0.5, 0.5, carton, yaw=0.7)
    for i, (x, y) in enumerate([(0.5, 9.4), (6.5, 0.5), (7.6, 9.4)]):
        tex_objeto(f"bote_{i}.png", rng(), (60, 90, 120), 2)
        cilindro(f"bote_{i}", x, y, 0.2, 0.6, f"bote_{i}.png")
    # mesa: el LiDAR (a 14 cm) solo le ve las patas
    tex_objeto("mesa.png", rng(), madera, 1)
    caja("mesa_cubierta", 3.2, 6.6, 1.6, 0.8, 0.04, "mesa.png", z0=0.72)
    for i, (dx, dy) in enumerate([(-.72, -.34), (.72, -.34), (-.72, .34), (.72, .34)]):
        caja(f"mesa_pata_{i}", 3.2 + dx, 6.6 + dy, 0.06, 0.06, 0.72, "mesa.png")
    # pizarrón con patas
    tex_objeto("pizarron.png", rng(), (235, 235, 235), 2)
    caja("pizarron", 5.3, 9.5, 1.2, 0.04, 0.9, "pizarron.png", z0=0.6)
    for i, dx in enumerate((-.5, .5)):
        caja(f"pizarron_pata_{i}", 5.3 + dx, 9.5, 0.05, 0.4, 0.6, (0.2, 0.2, 0.2))

    sdf = f"""<?xml version="1.0"?>
<!-- Generado por scripts/generar_mundo.py. No editar a mano. -->
<sdf version="1.10">
  <world name="hall">
    <physics name="2ms" type="ignored"><max_step_size>0.002</max_step_size><real_time_factor>1.0</real_time_factor></physics>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <plugin filename="gz-sim-imu-system" name="gz::sim::systems::Imu"/>
    <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors"><render_engine>ogre2</render_engine></plugin>
    <scene><ambient>0.65 0.65 0.65 1</ambient><background>0.8 0.85 0.9 1</background><shadows>false</shadows><grid>false</grid></scene>
    <light type="directional" name="sol"><cast_shadows>false</cast_shadows><pose>0 0 10 0 0 0</pose>
      <diffuse>0.75 0.75 0.72 1</diffuse><specular>0.1 0.1 0.1 1</specular><direction>-0.4 0.3 -0.85</direction></light>
{chr(10).join(modelos)}
  </world>
</sdf>
"""
    with open(os.path.join(MUNDOS, "hall_lab.sdf"), "w") as f:
        f.write(sdf)
    print(f"{len(modelos)} modelos, {len(os.listdir(TEX))} texturas")


if __name__ == "__main__":
    main()
