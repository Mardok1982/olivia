"""Prepara l'illustrazione dell'utente (src/illustrazione.png) per i due giochi.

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
os.makedirs(os.path.join(ASSETS, 'colora'), exist_ok=True)
Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).save(os.path.join(ASSETS, 'colora', 'base.webp'), quality=92)
im.save(os.path.join(ASSETS, 'colora', 'full.webp'), quality=92)
lbl = np.zeros((H, W, 3), np.uint8)
lbl[..., 0] = label.astype(np.uint8)
Image.fromarray(lbl).save(os.path.join(ASSETS, 'colora', 'label.png'), optimize=True)
with open(os.path.join(ASSETS, 'colora', 'pezzi.txt'), 'w') as f:
    f.write(f'# {W} {H}\n')
    for (name, nome), col in zip(TARGETS, colors):
        f.write('C|#%02X%02X%02X|%s\n' % (col + (nome,)))
    for i, b in enumerate(pieces, start=1):
        f.write(f'P|{i}|{b}\n')

# ------------------------------------------------------------------ collage: figura ritagliata
skin = lab == C['skin']
fig0 = (lab == C['hair']) | skin | (lab == C['pants']) | lips
cream = lab == C['cream']
ccomp, cn = ndi.label(cream)
touch = np.unique(ccomp[ndi.binary_dilation(skin, iterations=8) & cream])
cream_fig = np.isin(ccomp, touch[touch > 0])
clouds = cream & ~cream_fig
_cc, _cn = ndi.label(clouds)
_keep = [k + 1 for k in range(_cn) if ((_cc == k + 1) & ~in_moon).sum() > 3000]
clouds = np.isin(_cc, _keep)
_near = ndi.binary_dilation(clouds, iterations=40)
_bits = [k + 1 for k in range(_cn) if (k + 1) not in _keep and ((_cc == k + 1) & _near).any()]
cloud_bits = np.isin(_cc, _bits)
bg_cls = (lab == C['sky']) | (lab == C['moon']) | (lab == C['heart']) | (lab == C['white']) | clouds | cloud_bits
inklines = lum < 90
figmask = (fig0 | cream_fig | (ndi.binary_dilation(fig0 | cream_fig, iterations=4) & inklines)) & ~bg_cls
figmask = ndi.binary_opening(figmask, iterations=1) | (fig0 & ~bg_cls)
alpha = (ndi.gaussian_filter(figmask.astype(np.float32), 0.6) * 255).astype(np.uint8)
fig_rgba = np.dstack([a.astype(np.uint8), alpha])
os.makedirs(os.path.join(ASSETS, 'collage'), exist_ok=True)
Image.fromarray(fig_rgba, 'RGBA').save(os.path.join(ASSETS, 'collage', 'figura.webp'), lossless=True)

# nuvole: componenti crema grandi fuori dalla figura
cc, cn = ndi.label(clouds)
careas = ndi.sum(clouds, cc, range(1, cn + 1))
cloud_boxes = []
for k in np.nonzero(careas > 3000)[0]:
    sl = ndi.find_objects((cc == k + 1).astype(int))[0]
    cloud_boxes.append((sl[1].start, sl[0].start, sl[1].stop, sl[0].stop))
cloud_boxes.sort(key=lambda b: (b[1], b[0]))
print('nuvole:', cloud_boxes)

# sfondo senza luna e nuvole
big_disk = np.hypot(xx - mcx, yy - mcy) <= mr + 25
remove = (big_disk | ndi.binary_dilation(clouds | cloud_bits, iterations=7)) & ~ndi.binary_dilation(figmask, iterations=1)
border = np.zeros((H, W), bool)
border[:22, :] = border[-22:, :] = True
border[:, :22] = border[:, -22:] = True
remove &= ~(border & protect)
remove &= ~(lab == C['white'])
# colore del cielo interpolato dai dintorni (convoluzione normalizzata) + grana
S = ((lab == C['sky']) & ~remove & ~(lum < 115)).astype(np.float32)
S = ndi.binary_erosion(S > 0, iterations=3).astype(np.float32)
fillc = np.zeros_like(a)
wsum = np.zeros((H, W, 1), np.float32)
for sig in (40, 160):
    den = ndi.gaussian_filter(S, sig)
    col = np.dstack([ndi.gaussian_filter(a[..., c] * S, sig) for c in range(3)]) / (den[..., None] + 1e-6)
    w = np.clip(den * 8, 0, 1)[..., None] if sig == 40 else (1 - wsum)
    fillc += col * w
    wsum += w
noise = np.dstack([ndi.gaussian_filter(rng.normal(0, 15, (H, W)), 0.6) for _ in range(3)]) * 0.5 + \
    ndi.gaussian_filter(rng.normal(0, 15, (H, W)), 0.6)[..., None] * 0.6
bgimg = a.copy()
bgimg[remove] = fillc[remove] + noise[remove]
Image.fromarray(np.clip(bgimg, 0, 255).astype(np.uint8)).save(os.path.join(ASSETS, 'collage', 'sfondo.webp'), quality=92)

# luna intera (le parti coperte si completano col colore della luna)
r = int(np.ceil(mr)) + 6
x0, y0 = int(mcx) - r, int(mcy) - r
size = 2 * r
moon_rgba = np.zeros((size, size, 4), np.float32)
moon_cream = np.median(a[(lab == C['cream']) & in_moon & ~clouds], axis=0).astype(np.float32)
clouds_d = ndi.binary_dilation(clouds, iterations=6) | ndi.binary_dilation(lum < 150, iterations=2)
for y in range(size):
    for x in range(size):
        gx, gy = x0 + x, y0 + y
        d = np.hypot(gx - mcx, gy - mcy)
        if d > mr + 3:
            continue
        if d > mr - 3:
            moon_rgba[y, x] = (29, 25, 23, 255)
            continue
        inside = 0 <= gx < W and 0 <= gy < H
        if (inside and d < mr - 7 and lab[gy, gx] in (C['moon'], C['sky'], C['cream']) and not clouds_d[gy, gx]
                and not figmask[gy, gx]):
            moon_rgba[y, x, :3] = a[gy, gx]
        else:
            moon_rgba[y, x, :3] = moon_cream + rng.normal(0, 4)
        moon_rgba[y, x, 3] = 255
Image.fromarray(np.clip(moon_rgba, 0, 255).astype(np.uint8), 'RGBA').save(
    os.path.join(ASSETS, 'collage', 'luna.webp'), lossless=True)


# nuvole disegnate nello stile dell'illustrazione (gobbe tonde, base piatta con righine)
def cloud_svg(w, h, seed):
    rr = np.random.default_rng(seed)
    pad = 8
    base = h - pad
    n = max(3, int(w / 70))
    xs_ = np.linspace(pad, w - pad, n + 1)
    pts = [(pad, base)]
    tops = []
    for i in range(n):
        cx = (xs_[i] + xs_[i + 1]) / 2
        bump = (h - 2 * pad) * (0.55 + 0.45 * np.sin(np.pi * (i + 0.5) / n)) * rr.uniform(0.8, 1.0)
        tops.append((cx, base - bump))
    pts = [(pad, base), (pad + 6, base - (h - 2 * pad) * 0.25)] + tops + [(w - pad - 6, base - (h - 2 * pad) * 0.25),
                                                                          (w - pad, base)]
    d = mixed([('s', pts), ('l', [(w - pad, base), (pad, base)])])
    inner = ''.join(
        f'<path d="M{xs_[i + 1] - 6:.0f} {base - 4:.0f} C{xs_[i + 1] - 10:.0f} {base - 26:.0f} '
        f'{xs_[i + 1] + 14:.0f} {base - 34:.0f} {xs_[i + 1] + 24:.0f} {base - 22:.0f}" fill="none" '
        f'stroke="#1D1917" stroke-width="4" stroke-linecap="round"/>' for i in range(0, n - 1, 2))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<path d="{d}" fill="#F4E1B9" stroke="#1D1917" stroke-width="4.5" stroke-linejoin="round"/>'
            f'{inner}</svg>')


def render(svg, w, h, grain_amt=5):
    png = subprocess.run(['rsvg-convert', '-w', str(w), '-h', str(h)], input=svg.encode(),
                         capture_output=True, check=True).stdout
    img = np.asarray(Image.open(io.BytesIO(png)).convert('RGBA')).astype(np.float32)
    img[..., :3] += rng.normal(0, grain_amt, img.shape[:2])[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGBA')


objects = [('luna', mcx, mcy, 0, 0)]
cc2, _ = ndi.label(clouds)
for i, (bx0, by0, bx1, by1) in enumerate(cloud_boxes[:3], start=1):
    k = cc2[(by0 + by1) // 2, :][(cc2[(by0 + by1) // 2, :] > 0)]
    m = np.zeros((H, W), bool)
    for kk in np.unique(cc2[by0:by1, bx0:bx1]):
        if kk and (cc2[by0:by1, bx0:bx1] == kk).sum() > 3000:
            m |= cc2 == kk
    m = ndi.binary_fill_holes(m)
    ring = ndi.binary_dilation(m, iterations=6) & ~m
    pad = 10
    y0, y1, x0, x1 = max(0, by0 - pad), min(H, by1 + pad), max(0, bx0 - pad), min(W, bx1 + pad)
    rgba = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    sub_m, sub_r = m[y0:y1, x0:x1], ring[y0:y1, x0:x1]
    rgba[sub_m, :3] = a[y0:y1, x0:x1][sub_m]
    rgba[sub_r, :3] = (29, 25, 23)
    rgba[..., 3] = ((sub_m | sub_r) * 255).astype(np.uint8)
    rgba[..., 3] = (ndi.gaussian_filter(rgba[..., 3].astype(np.float32), 0.6)).astype(np.uint8)
    Image.fromarray(rgba, 'RGBA').save(os.path.join(ASSETS, 'collage', f'nuvola{i}.webp'), lossless=True)
    objects.append((f'nuvola{i}', (x0 + x1) / 2, (y0 + y1) / 2, 0, 0))

# occhiali da sole a cuore e braccialetto con ciondoli
INK = '#1D1917'
heart = lambda cx, cy, s: (f'M{cx} {cy - 0.35 * s} C{cx} {cy - 0.85 * s} {cx - 0.95 * s} {cy - 0.9 * s} {cx - 0.95 * s} {cy - 0.25 * s} '
                           f'C{cx - 0.95 * s} {cy + 0.25 * s} {cx - 0.35 * s} {cy + 0.5 * s} {cx} {cy + 0.85 * s} '
                           f'C{cx + 0.35 * s} {cy + 0.5 * s} {cx + 0.95 * s} {cy + 0.25 * s} {cx + 0.95 * s} {cy - 0.25 * s} '
                           f'C{cx + 0.95 * s} {cy - 0.9 * s} {cx} {cy - 0.85 * s} {cx} {cy - 0.35 * s} Z')
gl = (f'<svg xmlns="http://www.w3.org/2000/svg" width="320" height="130" viewBox="0 0 320 130">'
      f'<path d="M14 40 C40 30 280 30 306 40" fill="none" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>'
      f'<path d="{heart(88, 62, 62)}" fill="#E7889A" fill-opacity=".92" stroke="{INK}" stroke-width="6"/>'
      f'<path d="{heart(232, 62, 62)}" fill="#E7889A" fill-opacity=".92" stroke="{INK}" stroke-width="6"/>'
      f'<path d="M136 44 C150 32 170 32 184 44" fill="none" stroke="{INK}" stroke-width="6"/>'
      f'<path d="M52 44 C62 34 76 32 86 38" fill="none" stroke="#FFF6EC" stroke-width="6" stroke-linecap="round"/>'
      f'<path d="M196 44 C206 34 220 32 230 38" fill="none" stroke="#FFF6EC" stroke-width="6" stroke-linecap="round"/>'
      f'</svg>')
render(gl, 320, 130, 3).save(os.path.join(ASSETS, 'collage', 'occhiali.webp'), lossless=True)

beads = ''
cols = ['#9D86C8', '#F4E1B9', '#E7889A', '#F4E1B9']
# solo il davanti del braccialetto: un arco di perline visto di fronte, con i ciondoli
for i in range(13):
    t = np.pi * (0.1 + 0.8 * i / 12)
    x, y = 150 - 125 * np.cos(t), 30 + 52 * np.sin(t)
    beads += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="12" fill="{cols[i % 4]}" stroke="{INK}" stroke-width="4"/>'
    beads += f'<circle cx="{x - 4:.1f}" cy="{y - 4:.1f}" r="3.2" fill="#FFFDF5" opacity=".8"/>'
string = f'<path d="M28 44 Q150 128 272 44" fill="none" stroke="{INK}" stroke-width="3"/>'
star = 'M150 104 L157 120 L174 121 L161 132 L166 149 L150 139 L134 149 L139 132 L126 121 L143 120 Z'
br = (f'<svg xmlns="http://www.w3.org/2000/svg" width="300" height="160" viewBox="0 0 300 160">{string}'
      f'<path d="M150 84 L150 104" stroke="{INK}" stroke-width="4"/>'
      f'<path d="M100 74 L98 92" stroke="{INK}" stroke-width="3.5"/>{beads}'
      f'<path d="{star}" fill="#F4E1B9" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
      f'<path d="{heart(97, 104, 15)}" fill="#E7889A" stroke="{INK}" stroke-width="3.5"/></svg>')
render(br, 300, 160, 3).save(os.path.join(ASSETS, 'collage', 'braccialetto.webp'), lossless=True)
objects += [('occhiali', W * 0.5, H * 0.3, 1, 0), ('braccialetto', W * 0.5, H * 0.6, 1, 0)]
with open(os.path.join(ASSETS, 'collage', 'oggetti.txt'), 'w') as f:
    f.write(f'# {W} {H}\n')
    for o in objects:
        f.write(f'{o[0]}|{o[1]:.0f}|{o[2]:.0f}|{o[3]}|{o[4]}\n')

# ------------------------------------------------------------------ anteprime di controllo
os.makedirs(OUT, exist_ok=True)
prev = Image.new('RGB', (W * 3, H), 'white')
prev.paste(Image.open(os.path.join(ASSETS, 'colora', 'base.webp')), (0, 0))
pal = np.random.default_rng(3).integers(40, 255, (256, 3)).astype(np.uint8)
pal[0] = 255
prev.paste(Image.fromarray(pal[label]), (W, 0))
coll = Image.open(os.path.join(ASSETS, 'collage', 'sfondo.webp')).convert('RGBA')
for name, x, y, front, placed in objects:
    if front or not placed:
        continue
    o = Image.open(os.path.join(ASSETS, 'collage', name + '.webp'))
    coll.alpha_composite(o, (int(x - o.width / 2), int(y - o.height / 2)))
coll.alpha_composite(Image.open(os.path.join(ASSETS, 'collage', 'figura.webp')))
for name, px, py in [('occhiali', 0.455, 0.235), ('braccialetto', 0.66, 0.38)]:
    o = Image.open(os.path.join(ASSETS, 'collage', name + '.webp'))
    coll.alpha_composite(o, (int(W * px - o.width / 2), int(H * py - o.height / 2)))
prev.paste(coll.convert('RGB'), (W * 2, 0))
prev.resize((W * 3 // 2, H // 2)).save(os.path.join(OUT, 'prep.png'))
print('fatto')
