"""Prepara las voces para el video: limpia el audio, mide su duración y saca los tiempos de cada palabra.

Uso (desde video/):  env -u PYTHONPATH .venv/bin/python herramientas/voces.py
Lee material/voz/<ID>.<ext> o build/voz/<ID>.wav (los deja ahí herramientas/tomas.py) y escribe:
  remotion/public/voz/<ID>.wav   voz filtrada, sin silencios al inicio y al final, a −16 LUFS
  remotion/src/voces.json        {ID: {dur, archivo, palabras: [{w, a, b}]}}
Los subtítulos usan el texto de guion.ts (lo que se dijo en la grabación) con los tiempos de Whisper, palabra por palabra.
Las voces de las tomas a cámara (<ID>_toma.wav) no se recortan: ya vienen cortadas en sincronía con su video.
"""
import ctypes, difflib, glob, json, os, re, subprocess, sys, unicodedata

import nvidia.cublas, nvidia.cudnn
for m in (nvidia.cublas, nvidia.cudnn):
    for so in sorted(glob.glob(os.path.join(list(m.__path__)[0], "lib", "lib*.so.*"))):
        ctypes.CDLL(so, mode=ctypes.RTLD_GLOBAL)
from faster_whisper import WhisperModel  # noqa: E402
import subprocess as _sp, numpy as _np
def cargar(f):
    """Audio a 16 kHz mono con ffmpeg (la versión de PyAV instalada no abre algunos m4a)."""
    raw = _sp.run(["ffmpeg", "-v", "error", "-i", f, "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return _np.frombuffer(raw, _np.int16).astype(_np.float32) / 32768.0


AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAL = os.path.join(AQUI, "remotion", "public", "voz")
os.makedirs(SAL, exist_ok=True)

guion = open(os.path.join(AQUI, "remotion", "src", "guion.ts"), encoding="utf-8").read()
TEXTOS = dict(re.findall(r'id: "([AS]\d\d)", quien: "\w+", ini: [\d.]+, texto: "([^"]+)"', guion))

def norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in w if unicodedata.category(c) != "Mn"))

def limpiar(src, dst, recortar=True):
    corte = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.15,areverse,"
             "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.15,areverse,") if recortar else ""
    f = "highpass=f=80,afftdn=nf=-25,acompressor=threshold=-18dB:ratio=3:attack=5:release=80," + corte + "loudnorm=I=-16:TP=-1.5:LRA=11"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-af", f, "-ar", "48000", "-ac", "1", dst], check=True)
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", dst],
                                capture_output=True, text=True).stdout)

def alinear(texto, oidas):
    """Tiempos de Whisper sobre las palabras del guion; las que no coinciden se interpolan."""
    ref = texto.split()
    a, b = [norm(w) for w in ref], [norm(w["w"]) for w in oidas]
    t = [None] * len(ref)
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            t[blk.a + k] = (oidas[blk.b + k]["a"], oidas[blk.b + k]["b"])
    ini, fin = (oidas[0]["a"], oidas[-1]["b"]) if oidas else (0.0, 1.0)
    conocidos = [i for i, x in enumerate(t) if x]
    for i in range(len(ref)):
        if t[i] is None:
            prev = max([j for j in conocidos if j < i], default=None)
            sig = min([j for j in conocidos if j > i], default=None)
            ta = t[prev][1] if prev is not None else ini
            tb = t[sig][0] if sig is not None else fin
            n = (sig if sig is not None else len(ref)) - (prev if prev is not None else -1) - 1
            k = i - (prev if prev is not None else -1)
            d = (tb - ta) / max(n, 1)
            t[i] = (ta + d * (k - 1), ta + d * k)
    return [dict(w=w, a=round(x[0], 3), b=round(x[1], 3)) for w, x in zip(ref, t)], len(conocidos) / max(len(ref), 1)

def main():
    archivos = {}
    for p in glob.glob(os.path.join(AQUI, "material", "voz", "*")) + glob.glob(os.path.join(AQUI, "build", "voz", "*.wav")):
        m = re.match(r"([AS]\d\d)", os.path.basename(p).upper())
        if m and m.group(1) in TEXTOS:
            archivos[m.group(1)] = p
    if not archivos:
        sys.exit("No hay voces en material/voz/ (nombres A01.m4a … S07.m4a)")
    modelo = WhisperModel("large-v3", device="cuda", compute_type="float16")
    out = {}
    for vid in sorted(archivos):
        dst = os.path.join(SAL, vid + ".wav")
        dur = limpiar(archivos[vid], dst, recortar=not archivos[vid].endswith("_toma.wav"))
        segs, _ = modelo.transcribe(cargar(dst), language="es", word_timestamps=True, vad_filter=False,
                                    initial_prompt="LiDAR, ORB-SLAM3, RRT estrella, ROS 2, YOLO, Kalman, RViz, Gazebo, INAOE.")
        oidas = [dict(w=w.word.strip(), a=w.start, b=w.end) for s in segs for w in s.words]
        palabras, cob = alinear(TEXTOS[vid], oidas)
        out[vid] = dict(dur=round(dur, 2), archivo="voz/%s.wav" % vid, palabras=palabras)
        aviso = "" if cob > 0.8 else "  ← revisa: el texto leído difiere del guion"
        print("%s  %.1f s  %d palabras  coincidencia %.0f %%%s" % (vid, dur, len(palabras), 100 * cob, aviso))
        print("    oído: " + " ".join(w["w"] for w in oidas))
    faltan = sorted(set(TEXTOS) - set(out))
    if faltan:
        print("Faltan: " + ", ".join(faltan) + " (sus escenas quedan con subtítulos estimados)")
    json.dump(out, open(os.path.join(AQUI, "remotion", "src", "voces.json"), "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
