"""Colora le parti per la prima illustrazione (src/illustrazione.png), con i pezzi scelti a mano.
(Il collage di tutte le immagini è in prep_collage.py, le altre immagini da colorare in prep_colora.py.)

Colora le parti -> app/src/main/assets/colora/
    full.webp   illustrazione originale (colori giusti)
    base.webp   punto di partenza: cielo, capelli, pantaloni e labbra in bianco (con velatura del colore giusto)
    label.png   canale rosso = numero del pezzo (0 = niente)
    pezzi.txt   colori dei secchielli e secchiello giusto per ogni pezzo
Collage -> app/src/main/assets/collage/
    sfondo.webp   cielo senza luna e nuvole
    figura.webp   la ragazza ritagliata (trasparente), disegnata sopra luna e nuvole
    luna.webp, nuvola1-3.webp, occhiali.webp, braccialetto.webp
    oggetti.txt   nome|x|y|davanti(1)/dietro(0)|già posato(1)/nel vassoio(0)
"""
import io
import os
import subprocess

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi

from seg import load, classify, NAMES
from geom import smooth, mixed, ellipse

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'app', 'src', 'main', 'assets')
OUT = os.path.join(HERE, 'out')
C = {n: i for i, n in enumerate(NAMES)}
rng = np.random.default_rng(7)

im, a, sm = load()
H, W = a.shape[:2]
lab = classify(sm)


# ------------------------------------------------------------------ pulizia della classificazione
def reassign_small(lab, max_area, only=None, into=None):
    out = lab.copy()
    for ci in range(len(NAMES)):
        if ci == C['line'] or (only and NAMES[ci] not in only):
            continue
        comp, n = ndi.label(out == ci)
        if n == 0:
            continue
        areas = ndi.sum(np.ones_like(comp), comp, index=np.arange(1, n + 1))
        objs = ndi.find_objects(comp)
        for k in np.nonzero(areas < max_area)[0]:
            sl = objs[k]
            y0, y1 = max(0, sl[0].start - 3), min(H, sl[0].stop + 3)
            x0, x1 = max(0, sl[1].start - 3), min(W, sl[1].stop + 3)
            m = comp[y0:y1, x0:x1] == k + 1
            ring = ndi.binary_dilation(m, iterations=2) & ~m
            vals = out[y0:y1, x0:x1][ring]
            vals = vals[(vals != C['line']) & (vals != ci)]
            if len(vals) == 0:
                continue
            best = np.bincount(vals, minlength=len(NAMES)).argmax()
            if into and NAMES[best] not in into:
                continue
            out[y0:y1, x0:x1][m] = best
    return out


lab = reassign_small(lab, 150)
lab = reassign_small(lab, 20000, only=['sky'], into=['pants'])   # cuciture chiare dei pantaloni
lab = reassign_small(lab, 3000, only=['pants'], into=['sky'])

lum = ndi.gaussian_filter(a @ np.array([0.299, 0.587, 0.114], np.float32), 1.0)
protect = lum < 45                       # anima delle linee nere: non si tocca mai

# ------------------------------------------------------------------ luna: cerchio che passa per il bordo visibile
# stima iniziale a occhio, poi rifinita sui pixel del contorno nero vicini al cerchio (lato sinistro e alto)
yy, xx = np.mgrid[0:H, 0:W]
mcx, mcy, mr = 345.0, 292.0, 240.0
for _ in range(3):
    dist = np.hypot(xx - mcx, yy - mcy)
    sel = protect & (np.abs(dist - mr) < 10) & ((xx < mcx + 60) | (yy < mcy - 120)) & (xx > 30) & (yy > 30)
    ys, xs = np.nonzero(sel)
    A = np.c_[2 * xs, 2 * ys, np.ones(len(xs))]
    sol = np.linalg.lstsq(A, xs ** 2 + ys ** 2, rcond=None)[0]
    mcx, mcy = sol[0], sol[1]
    mr = np.sqrt(sol[2] + mcx ** 2 + mcy ** 2)
print(f'luna: centro ({mcx:.0f},{mcy:.0f}) raggio {mr:.0f}')
in_moon = (xx - mcx) ** 2 + (yy - mcy) ** 2 <= (mr + 1) ** 2

# ------------------------------------------------------------------ pezzi da colorare
TARGETS = [('sky', 'Lilla'), ('hair', 'Marrone'), ('pants', 'Malva'), ('lips', 'Rosso'),
           ('skin', 'Pesca'), ('cream', 'Crema'), ('heart', 'Rosa')]
lips = ndi.binary_fill_holes(ndi.binary_closing(lab == C['lips'], iterations=2))
lcomp, ln_ = ndi.label(lips)
lareas = ndi.sum(lips, lcomp, range(1, ln_ + 1))
lips = np.isin(lcomp, np.nonzero(lareas >= 200)[0] + 1)
moonish = in_moon & np.isin(lab, [C['moon'], C['sky'], C['cream']])
cls = {'sky': (lab == C['sky']) & ~in_moon,
       'hair': lab == C['hair'],
       'pants': lab == C['pants'],
       'lips': lips,
       'skin': (lab == C['skin']) & ~lips,
       'cream': ((lab == C['cream']) | (lab == C['moon']) | moonish) & ~lips,
       'heart': lab == C['heart']}

# pezzi grandi e pochi: le componenti di ogni colore vengono raggruppate per zona
skin_d = ndi.binary_dilation(lab == C['skin'], iterations=8)
CX = W * 0.5


def group(name, m, cx, cy, area):
    """Chiave del pezzo a cui appartiene una componente (None = si attacca al pezzo vicino)."""
    if name in ('sky', 'hair', 'pants'):
        return f'{name}-{"L" if cx < CX else "R"}'
    if name in ('lips', 'heart'):
        return name
    if name == 'skin':
        if cy < H * 0.42 and W * 0.36 < cx < W * 0.64:
            return 'skin-viso'
        return 'skin-L' if cx < CX else 'skin-R'
    if name == 'cream':
        if in_moon[int(cy), int(cx)]:
            return 'luna'
        if (m & skin_d).any():
            return 'top'
        if area < 3000:
            return None                      # stelline e dettagli: vanno col cielo intorno
        return f'nuvola-{int(cx / W * 3)}{int(cy / H * 4)}'
    return name


label = np.zeros((H, W), np.int32)
pieces = []
keys = {}
for b, (name, _) in enumerate(TARGETS):
    m = cls[name] & ~protect
    comp, n = ndi.label(m)
    areas = ndi.sum(m, comp, range(1, n + 1))
    cms = ndi.center_of_mass(m, comp, range(1, n + 1))
    objs = ndi.find_objects(comp)
    for k in np.argsort(-areas):
        if areas[k] < (60 if name == 'lips' else 300):
            break
        sl = objs[k]
        cm = comp[sl] == k + 1
        full_m = np.zeros((H, W), bool)
        full_m[sl] = cm
        if name == 'hair':
            # capelli: solo due pezzi, divisi a metà sulla riga in mezzo (non per ciocche)
            for side, part in (('L', full_m & (xx < 575)), ('R', full_m & (xx >= 575))):
                if not part.any():
                    continue
                key = 'hair-' + side
                if key not in keys:
                    pieces.append(b)
                    keys[key] = len(pieces)
                label[part] = keys[key]
            continue
        key = group(name, full_m, cms[k][1], cms[k][0], areas[k])
        if key is None:
            continue
        if key not in keys:
            pieces.append(b)
            keys[key] = len(pieces)
        label[full_m] = keys[key]
print('gruppi:', list(keys))
# tutto il resto (pezzetti minuscoli, linee, bordo bianco) va al pezzo più vicino:
# così colorando tutti i pezzi si ricompone esattamente il disegno originale
idx = ndi.distance_transform_edt(label == 0, return_distances=False, return_indices=True)
label = label[idx[0], idx[1]]
print('pezzi:', len(pieces), {TARGETS[b][0]: pieces.count(b) for b in range(len(TARGETS))})
assert len(pieces) < 255

colors = []
for name, _ in TARGETS:
    colors.append(tuple(int(v) for v in np.median(a[cls[name] & ~protect], axis=0)))

# punto di partenza: solo le linee nere su carta bianca
gray = (a @ np.array([0.299, 0.587, 0.114], np.float32))
ink = (lab == C['line']) | protect
paper = 252 + rng.normal(0, 2.5, (H, W)).astype(np.float32)
bw = np.where(ink, np.minimum(gray, 200), paper)
base = np.repeat(bw[..., None], 3, axis=2)
os.makedirs(os.path.join(ASSETS, 'colora', '1'), exist_ok=True)
Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).save(os.path.join(ASSETS, 'colora', '1', 'base.webp'), quality=92)
im.save(os.path.join(ASSETS, 'colora', '1', 'full.webp'), quality=92)
lbl = np.zeros((H, W, 3), np.uint8)
lbl[..., 0] = label.astype(np.uint8)
Image.fromarray(lbl).save(os.path.join(ASSETS, 'colora', '1', 'label.png'), optimize=True)
with open(os.path.join(ASSETS, 'colora', '1', 'pezzi.txt'), 'w') as f:
    f.write(f'# {W} {H}\n')
    for (name, nome), col in zip(TARGETS, colors):
        f.write('C|#%02X%02X%02X|%s\n' % (col + (nome,)))
    for i, b in enumerate(pieces, start=1):
        f.write(f'P|{i}|{b}\n')

