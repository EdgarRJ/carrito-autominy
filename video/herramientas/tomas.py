"""Prepara el material crudo de voz y de las tomas a cámara para voces.py y Remotion.

Uso (desde video/):  /usr/bin/python3 herramientas/tomas.py
Entrada (tal como llegó, sin renombrar):
  material/voz/Nueva grabación*.m4a.mp4     voces en off (se identificaron con Whisper contra el guion)
  material/tomas/WhatsApp Video *.mp4        tomas a cámara (A01, S01, S07, A10), grabadas en espejo
Salida:
  build/voz/<ID>.wav                         voz en off decodificada (voces.py le quita los silencios)
  build/voz/<ID>_toma.wav                    voz de una toma, cortada en [a, b] (voces.py no la recorta: debe quedar
                                             sincronizada con el video)
  remotion/public/clips/C1..C4.mp4           toma volteada, de a − ANTES a b + DESPUES, sin audio
En una escena, el segundo t del archivo C* corresponde a la voz en t − ANTES.
"""
import os, subprocess, unicodedata

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOZ = os.path.join(AQUI, "material", "voz")
TOM = os.path.join(AQUI, "material", "tomas")
SAL = os.path.join(AQUI, "build", "voz")
CLIPS = os.path.join(AQUI, "remotion", "public", "clips")
ANTES = 0.4

# Identificadas con Whisper large-v3 (coincidencia con el guion ≥ 0.89, revisadas a mano)
VOCES = {
    "Nueva grabación.m4a.mp4": "A02", "Nueva grabación 2.m4a.mp4": "A03", "Nueva grabación 3.m4a.mp4": "A04",
    "Nueva grabación 4.m4a.mp4": "A05", "Nueva grabación 5.m4a.mp4": "A06", "Nueva grabación 6.m4a.mp4": "A07",
    "Nueva grabación 7.m4a.mp4": "A08", "Nueva grabación 8.m4a.mp4": "A09", "Nueva grabación 9.m4a.mp4": "S02",
    "Nueva grabación 10.m4a.mp4": "S03", "Nueva grabación 11.m4a.mp4": "S04", "Nueva grabación 12.m4a.mp4": "S05",
    "Nueva grabación 13.m4a.mp4": "S06",
}
# ID: (archivo, inicio de la voz, fin de la voz, clip, segundos de video después de la voz)
# Cortes elegidos con la energía del audio (44.1 kHz) y revisando los cuadros:
#   A01 sin el "¡Vamos!" final (30.9 s); A10 es el último intento (16.6–21.3 s), sin arranques en falso;
#   en A10 Alan estira la mano al teléfono desde ~21.9 s, por eso el clip termina en 21.75 s.
TOMAS = {
    "A01": ("WhatsApp Video 2026-12-13 at 4.08.37 PM.mp4", 5.6, 30.25, "C1", 0.5),
    "S01": ("WhatsApp Video 2026-12-13 at 4.08.37 PM(1).mp4", 1.9, 18.2, "C2", 0.5),
    "S07": ("WhatsApp Video 2026-12-13 at 4.08.37 PM(2).mp4", 1.3, 13.9, "C3", 0.5),
    "A10": ("WhatsApp Video 2026-12-13 at 4.08.38 PM.mp4", 16.5, 21.45, "C4", 0.3),
}

def buscar(carpeta, nombre):
    """Ruta real del archivo aunque el nombre en disco use otra normalización Unicode (NFD/NFC)."""
    n = unicodedata.normalize("NFC", nombre)
    for f in os.listdir(carpeta):
        if unicodedata.normalize("NFC", f) == n:
            return os.path.join(carpeta, f)
    raise FileNotFoundError(os.path.join(carpeta, nombre))

def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)

def main():
    os.makedirs(SAL, exist_ok=True)
    for nombre, vid in VOCES.items():
        ff("-i", buscar(VOZ, nombre), "-vn", "-ac", "1", "-ar", "48000", os.path.join(SAL, vid + ".wav"))
        print(vid, "←", nombre)
    for vid, (nombre, a, b, clip, despues) in TOMAS.items():
        src = buscar(TOM, nombre)
        ff("-ss", "%.3f" % a, "-to", "%.3f" % b, "-i", src, "-vn", "-ac", "1", "-ar", "48000", os.path.join(SAL, vid + "_toma.wav"))
        ff("-ss", "%.3f" % (a - ANTES), "-to", "%.3f" % (b + despues), "-i", src, "-an",
           "-vf", "hflip,fps=30,eq=contrast=1.04:saturation=1.08", "-c:v", "libx264", "-crf", "16", "-preset", "slow",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", os.path.join(CLIPS, clip + ".mp4"))
        print(vid, "←", nombre, "[%.2f, %.2f] s  →  %s.mp4" % (a, b, clip))

if __name__ == "__main__":
    main()
