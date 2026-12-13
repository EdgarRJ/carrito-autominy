"""Transcribe la voz con tiempos por palabra para los subtítulos animados.

Uso:  video/.venv/bin/python video/herramientas/transcribir.py material/voz/A03.m4a [más archivos...]
Salida: build/subs/<nombre>.json con el formato Caption de @remotion/captions
        (text, startMs, endMs, timestampMs, confidence); cada palabra lleva un espacio al inicio.
"""
import json, os, sys

# ctranslate2 busca cuBLAS y cuDNN; los instalamos con pip dentro de .venv
# (se precargan por ruta completa: LD_LIBRARY_PATH ya no surte efecto con el proceso en marcha)
import ctypes, glob  # noqa: E402
import nvidia.cublas, nvidia.cudnn  # noqa: E402
for m in (nvidia.cublas, nvidia.cudnn):
    for so in sorted(glob.glob(os.path.join(list(m.__path__)[0], "lib", "lib*.so.*"))):
        ctypes.CDLL(so, mode=ctypes.RTLD_GLOBAL)
from faster_whisper import WhisperModel  # noqa: E402

def main(rutas):
    modelo = WhisperModel("large-v3", device="cuda", compute_type="float16")
    os.makedirs("build/subs", exist_ok=True)
    for r in rutas:
        segs, info = modelo.transcribe(r, language="es", word_timestamps=True, vad_filter=True,
                                       initial_prompt="LiDAR, ORB-SLAM3, RRT*, ROS 2, AutoMiny, YOLO, Kalman, RViz, INAOE.")
        out = []
        for s in segs:
            for w in s.words:
                out.append({"text": " " + w.word.strip(), "startMs": round(w.start * 1000), "endMs": round(w.end * 1000),
                            "timestampMs": round((w.start + w.end) * 500), "confidence": round(w.probability, 3)})
        dst = os.path.join("build/subs", os.path.splitext(os.path.basename(r))[0] + ".json")
        json.dump(out, open(dst, "w"), ensure_ascii=False, indent=1)
        print("%s: %d palabras, %.1f s -> %s" % (r, len(out), info.duration, dst))
        print("  " + "".join(w["text"] for w in out))

if __name__ == "__main__":
    main(sys.argv[1:])
