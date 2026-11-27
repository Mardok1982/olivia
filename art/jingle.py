"""Jingle originale pop-rock di 10 secondi per la schermata di vittoria (melodia scritta per il gioco)."""
import os
import subprocess
import wave

import numpy as np

SR = 32000
BPM = 132
BEAT = 60 / BPM
DUR = 10.0
N = int(SR * DUR)
rng = np.random.default_rng(3)
mix = np.zeros(N)


def note_hz(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def add(sig, t0, gain=1.0):
    i = int(t0 * SR)
    if i >= N:
        return
    j = min(N, i + len(sig))
    mix[i:j] += sig[: j - i] * gain


def env(n, a=0.005, r=0.08):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr and nr < n:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def kick():
    t = np.arange(int(0.25 * SR)) / SR
    f = 150 * np.exp(-t * 18) + 45
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def snare():
    t = np.arange(int(0.2 * SR)) / SR
    return (rng.normal(0, 0.6, len(t)) * np.exp(-t * 22) + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30) * 0.5)


def hat():
    t = np.arange(int(0.05 * SR)) / SR
    x = rng.normal(0, 1, len(t))
    x = np.diff(np.concatenate([[0], x]))
    return x * np.exp(-t * 80) * 0.5


def saw(freq, dur, detune=0.0):
    t = np.arange(int(dur * SR)) / SR
    out = np.zeros(len(t))
    for d in (-detune, 0, detune):
        ph = (t * freq * (1 + d)) % 1.0
        out += 2 * ph - 1
    return out / 3


def lowpass(x, k):
    y = np.zeros_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += k * (v - acc)
        y[i] = acc
    return y


def guitar_chord(notes, dur):
    s = sum(saw(note_hz(n), dur, 0.004) for n in notes) / len(notes)
    s = np.tanh(s * 3.5) * 0.6
    return lowpass(s, 0.25) * env(len(s), 0.003, 0.03)


def lead(n, dur):
    t = np.arange(int(dur * SR)) / SR
    fr = note_hz(n) * (1 + 0.006 * np.sin(2 * np.pi * 5.5 * t) * np.clip(t * 4, 0, 1))
    ph = np.cumsum(fr) / SR
    tri = 2 * np.abs(2 * (ph % 1) - 1) - 1
    sq = np.sign(np.sin(2 * np.pi * ph)) * 0.25
    return (tri + sq) * env(len(t), 0.01, 0.06)


def bass(n, dur):
    t = np.arange(int(dur * SR)) / SR
    x = np.sin(2 * np.pi * note_hz(n) * t) + 0.3 * np.sin(4 * np.pi * note_hz(n) * t)
    return x * env(len(t), 0.004, 0.04)


# progressione (Re maggiore): D  A  Bm  G  |  D  A  G  A  -> accordo finale D
chords = [(50, [62, 66, 69]), (45, [57, 61, 64]), (47, [59, 62, 66]), (43, [55, 59, 62]),
          (50, [62, 66, 69]), (45, [57, 61, 64]), (43, [55, 59, 62]), (45, [57, 61, 64])]
bar = BEAT * 2  # due battiti per accordo
t = 0.25
for root, triad in chords:
    for k in range(4):  # ottavi "palm muted"
        add(guitar_chord([triad[0] - 12, triad[0] - 5, triad[0]], BEAT / 2 * 0.9), t + k * BEAT / 2, 0.35)
        add(bass(root - 12 + 12, BEAT / 2 * 0.95), t + k * BEAT / 2, 0.45)
    t += bar
end_t = t
# batteria
bt = 0.25
while bt < end_t:
    i = round((bt - 0.25) / (BEAT / 2))
    if i % 4 == 0:
        add(kick(), bt, 0.9)
    if i % 4 == 2:
        add(snare(), bt, 0.55)
    if i % 8 == 7:
        add(kick(), bt, 0.6)
    add(hat(), bt, 0.25)
    bt += BEAT / 2
# fill di rullante prima della chiusura
for k in range(4):
    add(snare(), end_t - BEAT + k * BEAT / 4, 0.3 + k * 0.1)

# melodia originale (numeri MIDI, durata in battiti)
mel = [(74, .5), (76, .5), (78, 1), (76, .5), (74, .5), (73, 1),
       (71, .5), (73, .5), (74, 1), (78, .5), (81, 1.5),
       (79, .5), (78, .5), (76, 1), (74, .5), (76, .5), (78, 1),
       (79, .5), (78, .5), (76, .5), (73, .5), (74, 2)]
mt = 0.25 + bar * 0  # parte subito
mt = 0.25
for n, b in mel:
    add(lead(n, b * BEAT * 0.95), mt, 0.28)
    mt += b * BEAT

# accordo finale che risuona
fin = end_t
ring = guitar_chord([50, 57, 62, 66, 69], DUR - fin)
ring *= np.exp(-np.arange(len(ring)) / SR * 0.9)
add(ring * 1.6, fin, 0.5)
add(kick(), fin, 1.0)
add(bass(38, 1.2) * np.exp(-np.arange(int(1.2 * SR)) / SR * 2), fin, 0.6)
add(lead(86, 1.5) * np.exp(-np.arange(int(1.5 * SR)) / SR * 2), fin, 0.2)

# master
mix = np.tanh(mix * 1.1)
fade = int(0.6 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)
mix /= np.max(np.abs(mix)) * 1.05

here = os.path.dirname(os.path.abspath(__file__))
os.makedirs(os.path.join(here, 'out'), exist_ok=True)
wav = os.path.join(here, 'out', 'jingle.wav')
with wave.open(wav, 'wb') as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())
raw = os.path.join(here, '..', 'app', 'src', 'main', 'res', 'raw')
os.makedirs(raw, exist_ok=True)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-c:a', 'libvorbis', '-q:a', '4',
                os.path.join(raw, 'jingle.ogg')], check=True)
print('jingle pronto', round(len(mix) / SR, 1), 's')
