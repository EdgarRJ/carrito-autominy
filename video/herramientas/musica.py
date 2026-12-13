"""Compone la música de fondo (original, sin derechos de terceros): electrónica a 120 bpm en La menor (Am-F-C-G).

Uso:  env -u PYTHONPATH video/.venv/bin/python video/herramientas/musica.py [duración_s]
Salida: video/remotion/public/audio/musica.wav (48 kHz, estéreo). Un compás = 2 s, así los cortes en segundos
pares caen en el tiempo fuerte.
"""
import os, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt

SR, BPM = 48000, 120
BEAT = 60 / BPM
BAR = 4 * BEAT
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 300.0
N = int(DUR * SR)
rng = np.random.default_rng(3)
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "remotion", "public", "audio", "musica.wav")

def hz(n):  # nota MIDI
    return 440.0 * 2 ** ((n - 69) / 12)

ACORDES = [(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [52, 55, 60]), (55, [55, 59, 62])]   # Am F C G

def secciones(t):
    """Capas activas según el tiempo (s): sigue la línea de tiempo del video (4:44)."""
    if t < 6:   return dict(pad=1, filtro=600)                       # intro (ESC01)
    if t < 8:   return dict(pad=1, filtro=1500, hats=0.5)            # subida al título
    if t < 14:  return dict(pad=1, kick=1, clap=1, hats=1, bass=1, arp=1, filtro=6000)   # título: entra todo
    if t < 256: return dict(pad=1, kick=1, clap=1, hats=1, bass=1, arp=0.6 if (t // 16) % 2 else 0, filtro=4000)
    if t < 260: return dict(pad=1, hats=0.6, filtro=2500)            # respiro antes de las conclusiones
    if t < 278: return dict(pad=1, kick=1, hats=1, bass=1, filtro=3500)
    return dict(pad=1, kick=1, clap=1, hats=1, bass=1, arp=1, filtro=6000)   # cierre

def env_exp(n, k):
    return np.exp(-np.arange(n) / SR * k)

def kick():
    t = np.arange(int(0.4 * SR)) / SR
    f = 45 + 80 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(len(t), 7) + 0.3 * rng.normal(0, 1, len(t)) * env_exp(len(t), 300)

def clap():
    n = int(0.25 * SR)
    x = sosfilt(butter(2, [900, 3500], btype="band", fs=SR, output="sos"), rng.normal(0, 1, n))
    e = env_exp(n, 18)
    for d in (0.0, 0.012, 0.024):
        i = int(d * SR); e[i:i + 200] += 0.6
    return x * e

def hat(abierto=False):
    n = int((0.25 if abierto else 0.05) * SR)
    x = sosfilt(butter(4, 7000, btype="high", fs=SR, output="sos"), rng.normal(0, 1, n))
    return x * env_exp(n, 12 if abierto else 90)

def saw(f, n, det=0.0):
    ph = np.cumsum(np.full(n, f * (1 + det)) / SR)
    return 2 * (ph % 1) - 1

L = np.zeros(N); R = np.zeros(N)
def poner(x, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N: return
    x = x[: N - i]
    L[i:i + len(x)] += x * g * (1 - pan) ; R[i:i + len(x)] += x * g * (1 + pan)

pump = np.ones(N)                                   # sidechain: el bombo "empuja" pad y bajo
K, C, HC, HO = kick(), clap(), hat(), hat(True)
pad_buf, bass_buf, arp_buf = np.zeros(N), np.zeros(N), np.zeros(N)
nbar = int(np.ceil(DUR / BAR))
for b in range(nbar):
    t0 = b * BAR
    raiz, notas = ACORDES[b % 4]
    s = secciones(t0)
    nb = int(BAR * SR)
    i0 = int(t0 * SR); i1 = min(N, i0 + nb); n = i1 - i0
    if n <= 0: break
    # pad: sierras desafinadas, ataque lento
    pad = sum(saw(hz(m + 12), n, d) for m in notas for d in (-0.004, 0.0, 0.005)) / 9
    att = np.minimum(1, np.arange(n) / (0.25 * SR))
    pad_buf[i0:i1] += pad * att * s.get("pad", 0)
    # bajo en corcheas
    if s.get("bass"):
        for k in range(8):
            j0 = i0 + int(k * BEAT / 2 * SR); m = int(BEAT / 2 * SR * 0.9)
            if j0 + m > N: break
            bass_buf[j0:j0 + m] += (0.6 * saw(hz(raiz - 12), m) + 0.4 * np.sin(2 * np.pi * hz(raiz - 24) * np.arange(m) / SR)) * env_exp(m, 4)
    # arpegio en semicorcheas
    if s.get("arp"):
        seq = [notas[0], notas[1], notas[2], notas[1] + 12, notas[2], notas[1], notas[0] + 12, notas[2]]
        for k in range(16):
            j0 = i0 + int(k * BEAT / 4 * SR); m = int(BEAT / 4 * SR)
            if j0 + m > N: break
            f = hz(seq[k % 8] + 12)
            arp_buf[j0:j0 + m] += np.sign(np.sin(2 * np.pi * f * np.arange(m) / SR)) * env_exp(m, 14) * s["arp"] * (1 if k % 2 == 0 else 0.7)
    for k in range(4):
        tb = t0 + k * BEAT
        if s.get("kick"):
            poner(K, tb, 0.9)
            j = int(tb * SR); m = min(int(0.3 * SR), N - j)
            pump[j:j + m] = np.minimum(pump[j:j + m], 1 - 0.65 * np.exp(-np.arange(m) / SR * 9))
        if s.get("clap") and k in (1, 3):
            poner(C, tb, 0.45, 0.1)
        if s.get("hats"):
            poner(HC, tb, 0.18 * s["hats"], -0.3)
            poner(HO, tb + BEAT / 2, 0.12 * s["hats"], 0.3)

# filtro paso-bajas variable (por compás) sobre el pad y el arpegio
def filtrar(x):
    y = np.zeros_like(x)
    for b in range(nbar):
        i0 = int(b * BAR * SR); i1 = min(N, int((b + 1) * BAR * SR))
        if i0 >= N: break
        fc = secciones(b * BAR)["filtro"]
        y[i0:i1] = sosfilt(butter(2, fc, fs=SR, output="sos"), x[max(0, i0 - 4000):i1])[-(i1 - i0):]
    return y

pad_f = filtrar(pad_buf) * pump
arp_f = filtrar(arp_buf) * pump
bass_f = sosfilt(butter(3, 900, fs=SR, output="sos"), bass_buf) * pump
L += 0.32 * pad_f + 0.10 * arp_f + 0.55 * bass_f
R += 0.32 * np.roll(pad_f, 240) + 0.10 * np.roll(arp_f, 600) + 0.55 * bass_f
# fundidos de entrada y salida
fi, fo = int(2.0 * SR), int(3.0 * SR)
for X in (L, R):
    X[:fi] *= np.linspace(0, 1, fi) ** 2
    X[-fo:] *= np.linspace(1, 0, fo) ** 2
est = np.stack([L, R], 1)
est = np.tanh(est / (np.abs(est).max() + 1e-9) * 1.6) * 0.89          # saturación suave y techo de −1 dBFS
os.makedirs(os.path.dirname(OUT), exist_ok=True)
sf.write(OUT, est.astype(np.float32), SR, subtype="PCM_16")
print("%s  %.1f s" % (OUT, DUR))
