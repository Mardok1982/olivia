"""Genera MIDI segnaposto ORIGINALI (10 secondi) per ogni canzone in assets/canzoni.
Servono solo a far funzionare il video finché non vengono sostituiti dai file veri."""
import os
import random
import re
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, '..', 'app', 'src', 'main', 'assets', 'canzoni')
SRC = os.path.join(HERE, '..', 'app', 'src', 'main', 'java', 'it', 'mardok', 'olivia', 'WinActivity.java')
TPQ = 480


def vlq(n):
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))


def slug(t):
    s = t.lower().replace("'", "").replace("’", "")
    return re.sub(r'[^a-z0-9]+', '_', s).strip('_')


PROGS = [[0, 7, 9, 5], [9, 5, 0, 7], [0, 5, 9, 7], [0, 9, 5, 7], [2, 7, 0, 0], [9, 7, 5, 7]]
MAJOR = [0, 2, 4, 5, 7, 9, 11]


def make(seed):
    r = random.Random(seed)
    bpm = r.choice([104, 116, 124, 132, 140, 150])
    key = r.choice([0, 2, 4, 5, 7, 9]) + 60
    prog = r.choice(PROGS)
    beats = round(10 * bpm / 60)          # circa 10 secondi
    ev = []                               # (tick, bytes)

    def note(t, ch, n, v, dur):
        ev.append((t, bytes([0x90 | ch, n, v])))
        ev.append((t + dur, bytes([0x80 | ch, n, 0])))

    ev.append((0, b'\xff\x51\x03' + struct.pack('>I', 60_000_000 // bpm)[1:]))
    ev.append((0, bytes([0xC0, r.choice([80, 81, 0, 4])])))     # melodia
    ev.append((0, bytes([0xC1, 33])))                             # basso
    ev.append((0, bytes([0xC2, r.choice([29, 30, 0, 27])])))     # accordi
    bars = beats // 4
    for b in range(bars):
        root = key - 12 + prog[b % 4]
        triad = [root, root + (3 if prog[b % 4] == 9 else 4), root + 7]
        for k in range(8):
            t = (b * 4) * TPQ + k * TPQ // 2
            note(t, 1, root - 12, 95, TPQ // 2 - 20)
            for n in triad:
                note(t, 2, n, 58, TPQ // 2 - 30)
        for k in range(8):
            t = (b * 4) * TPQ + k * TPQ // 2
            if k % 4 == 0:
                note(t, 9, 36, 110, 100)
            if k % 4 == 2:
                note(t, 9, 38, 100, 100)
            note(t, 9, 42, 60, 60)
    # melodia originale casuale sulla scala maggiore
    t, deg = 0, r.choice([0, 2, 4])
    while t < bars * 4 * TPQ - TPQ:
        dur = r.choice([TPQ // 2, TPQ // 2, TPQ, TPQ * 3 // 2])
        deg = max(0, min(9, deg + r.choice([-2, -1, -1, 1, 1, 2, 0])))
        n = key + 12 * (deg // 7) + MAJOR[deg % 7]
        note(t, 0, n, 100, dur - 20)
        t += dur
    end = bars * 4 * TPQ
    note(end, 0, key + 12, 100, TPQ * 2)
    note(end, 2, key - 12, 80, TPQ * 2)
    note(end, 9, 49, 110, TPQ)
    ev.sort(key=lambda e: (e[0], e[1][0] & 0xF0 == 0x90))
    data, last = b'', 0
    for tick, msg in ev:
        data += vlq(tick - last) + msg
        last = tick
    data += b'\x00\xff\x2f\x00'
    return b'MThd' + struct.pack('>IHHH', 6, 0, 1, TPQ) + b'MTrk' + struct.pack('>I', len(data)) + data, bpm


src = open(SRC).read()
block = src[src.index('SONGS = {'):src.index('};', src.index('SONGS = {'))]
songs = re.findall(r'"([^"]+)"', block)
os.makedirs(DIR, exist_ok=True)
for i, s in enumerate(songs):
    mid, bpm = make(1000 + i)
    open(os.path.join(DIR, slug(s) + '.mid'), 'wb').write(mid)
print(len(songs), 'file MIDI segnaposto')
