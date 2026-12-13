"""Genera efectos de sonido propios (sin derechos de terceros) en video/sfx/*.wav, 48 kHz.

Uso:  video/.venv/bin/python video/herramientas/sfx.py
"""
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt  # viene con librosa

SR = 48000
rng = np.random.default_rng(7)
t = lambda d: np.arange(int(d * SR)) / SR

def env(n, a=0.005, r=0.1):
    e = np.ones(n); na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na); e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e

def barrido(d, f0, f1, ancho=0.6):
    """Ruido filtrado con una banda que se desplaza de f0 a f1 (whoosh, riser)."""
    x = rng.normal(0, 1, int(d * SR)); y = np.zeros_like(x); bloques = 64
    for i, idx in enumerate(np.array_split(np.arange(len(x)), bloques)):
        fc = f0 * (f1 / f0) ** (i / (bloques - 1))
        sos = butter(2, [fc * (1 - ancho / 2), min(fc * (1 + ancho / 2), SR / 2 - 100)], btype="band", fs=SR, output="sos")
        y[idx] = sosfilt(sos, x[max(0, idx[0] - 2000):idx[-1] + 1])[-len(idx):]
    return y

def norm(x, db=-3):
    return x / (np.abs(x).max() + 1e-9) * 10 ** (db / 20)

def guardar(nombre, x):
    x = norm(x); sf.write("sfx/%s.wav" % nombre, np.stack([x, x], 1).astype(np.float32), SR, subtype="PCM_16")
    print("sfx/%s.wav  %.2f s" % (nombre, len(x) / SR))

w = barrido(0.55, 300, 4000); guardar("whoosh", w * np.sin(np.linspace(0, np.pi, len(w))) ** 1.5)
w = barrido(0.45, 4000, 350); guardar("whoosh_salida", w * np.sin(np.linspace(0, np.pi, len(w))) ** 1.5)
tt = t(0.12); guardar("pop", np.sin(2 * np.pi * (900 * tt - 2500 * tt ** 2)) * np.exp(-tt * 45))
tt = t(0.05); guardar("click", (rng.normal(0, 1, len(tt)) * 0.4 + np.sin(2 * np.pi * 2400 * tt)) * np.exp(-tt * 160))
tt = t(0.9); guardar("impacto", (np.sin(2 * np.pi * (85 * tt - 25 * tt ** 2)) * np.exp(-tt * 5)
                                + sosfilt(butter(4, 400, fs=SR, output="sos"), rng.normal(0, 1, len(tt))) * np.exp(-tt * 18) * 0.6))
r = barrido(2.0, 200, 6000, 0.4); guardar("riser", r * np.linspace(0, 1, len(r)) ** 2 * env(len(r), 0.01, 0.03))
tt = t(1.2); guardar("ding", sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * k) * a for f, k, a in [(1318.5, 4, 1), (2637, 7, 0.35), (3955, 11, 0.15)]))
tt = t(0.25); guardar("tick", np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt * 70) * 0.8)
