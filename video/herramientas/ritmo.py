"""Detecta los golpes de la música para hacer los cortes al ritmo.

Uso:  video/.venv/bin/python video/herramientas/ritmo.py material/musica/fondo.mp3
Salida: build/ritmo_<nombre>.json con el tempo (bpm), los golpes y los acentos fuertes (en segundos).
"""
import json, os, sys
import librosa, numpy as np

r = sys.argv[1]
y, sr = librosa.load(r, sr=22050, mono=True)
tempo, golpes = librosa.beat.beat_track(y=y, sr=sr, units="time")
fuerza = librosa.onset.onset_strength(y=y, sr=sr)
picos = librosa.onset.onset_detect(onset_envelope=fuerza, sr=sr, units="time")
energia = np.interp(picos, librosa.times_like(fuerza, sr=sr), fuerza)
fuertes = picos[energia >= np.percentile(energia, 85)] if len(picos) else picos
os.makedirs("build", exist_ok=True)
dst = "build/ritmo_%s.json" % os.path.splitext(os.path.basename(r))[0]
json.dump({"bpm": float(np.atleast_1d(tempo)[0]), "duracion_s": len(y) / sr, "golpes_s": [round(float(t), 3) for t in golpes],
           "acentos_s": [round(float(t), 3) for t in fuertes]}, open(dst, "w"), indent=1)
print("%s: %.0f bpm, %d golpes, %d acentos -> %s" % (r, float(np.atleast_1d(tempo)[0]), len(golpes), len(fuertes), dst))
