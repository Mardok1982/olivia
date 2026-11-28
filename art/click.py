# Suono originale per i pulsanti: un "tock" breve e morbido (sinusoidi smorzate + un filo di rumore)
import numpy as np, subprocess, wave, os
sr = 44100
t = np.arange(int(sr * 0.09)) / sr
env = np.exp(-t * 60)
rng = np.random.default_rng(3)
s = (0.6 * np.sin(2 * np.pi * 880 * t * (1 - 0.25 * t / t[-1])) + 0.3 * np.sin(2 * np.pi * 1760 * t)) * env
noise = rng.normal(0, 1, len(t)) * np.exp(-t * 400) * 0.25
s = s + np.convolve(noise, np.ones(6) / 6, 'same')
s[:40] *= np.linspace(0, 1, 40)
s = s / np.abs(s).max() * 0.55
wav = '/tmp/click.wav'
with wave.open(wav, 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((s * 32767).astype(np.int16).tobytes())
out = os.path.join(os.path.dirname(__file__), '..', 'app', 'src', 'main', 'res', 'raw', 'click.ogg')
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-c:a', 'libvorbis', '-q:a', '5', out], check=True)
print('ok')
