"""Colora le parti per le immagini 2-5 (la 1 è in prep.py con i pezzi scelti a mano).

-> app/src/main/assets/colora/<n>/ base.webp (bianco e nero), full.webp, label.png, pezzi.txt
Colori: k-means sui colori dell'immagine, poi uniti fino a massimo 8 secchielli.
Pezzi: per ogni colore al massimo due pezzi (metà sinistra e metà destra); i dettagli piccoli
si attaccano al pezzo vicino, così i pezzi sono pochi e grandi.
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.cluster.vq import kmeans2

from scena import load, frame_box

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'app', 'src', 'main', 'assets', 'colora')
IMAGES = {1: 'illustrazione', 2: 'tramonto', 3: 'chitarra', 4: 'cuffie', 5: 'milkshake'}
MAX_BUCKETS = 9

NAMES = [('Lilla', (170, 150, 205)), ('Viola', (130, 95, 160)), ('Malva', (160, 120, 155)),
         ('Rosa', (238, 140, 165)), ('Fucsia', (220, 90, 150)), ('Rosso', (175, 65, 65)),
         ('Corallo', (240, 125, 110)), ('Arancio', (240, 160, 80)), ('Giallo', (245, 205, 90)),
         ('Pesca', (245, 175, 125)), ('Crema', (244, 225, 185)), ('Bianco', (250, 248, 240)),
         ('Marrone', (85, 55, 45)), ('Nero', (40, 35, 35)), ('Azzurro', (100, 185, 225)),
         ('Blu', (70, 100, 170)), ('Grigio', (150, 150, 165)), ('Jeans', (155, 160, 195)),
         ('Verde', (110, 170, 100)), ('Prugna', (95, 60, 95))]


def color_name(c, used):
    order = sorted(NAMES, key=lambda nc: np.abs(np.array(nc[1]) - c).sum())
    for nm, _ in order:
        if nm not in used:
            return nm
    return order[0][0] + ' 2'


def process(n, name):
    im, a, sm, lum = load(os.path.join(HERE, 'src', name + '.png'))
    H, W = lum.shape
    rng = np.random.default_rng(n)
    protect = lum < 45
    top, bot, left, right = frame_box(lum)
    inside = np.zeros((H, W), bool)
    inside[top:bot, left:right] = True
    # --- colori dell'immagine
    px = sm[inside].reshape(-1, 3)
    sample = px[rng.choice(len(px), 80000, replace=False)]
    cent, _ = kmeans2(sample, 16, minit='++', seed=n)
    lab = ((sm[..., None, :] - cent[None, None]) ** 2).sum(-1).argmin(-1)
    clum = cent @ np.array([0.299, 0.587, 0.114])
    ink_c = {i for i in range(len(cent)) if clum[i] < 48}
    ink = np.isin(lab, list(ink_c)) | protect
    # macchioline: prendono il colore del vicino più prossimo (veloce, tutto insieme)
    tiny = np.zeros((H, W), bool)
    for ci in range(len(cent)):
        if ci in ink_c:
            continue
        m = (lab == ci) & ~ink
        comp, k = ndi.label(m)
        if k == 0:
            continue
        areas = ndi.sum(m, comp, range(1, k + 1))
        small_ids = np.nonzero(areas < 250)[0] + 1
        tiny |= np.isin(comp, small_ids)
    known = ~tiny & ~ink
    idx = ndi.distance_transform_edt(~known, return_distances=False, return_indices=True)
    lab[tiny] = lab[idx[0][tiny], idx[1][tiny]]
    # --- secchielli: si uniscono solo colori davvero vicini
    counts = {i: int(((lab == i) & inside & ~ink).sum()) for i in range(len(cent)) if i not in ink_c}
    groups = {i: [i] for i in counts}

    def gcol(k):
        w = np.array([counts[i] for i in groups[k]], float) + 1
        return (cent[groups[k]] * w[:, None]).sum(0) / w.sum()

    def gsize(k):
        return sum(counts[i] for i in groups[k])
    while True:
        keys = list(groups)
        best = None
        for k1 in keys:
            for k2 in keys:
                if k1 >= k2:
                    continue
                dd = np.abs(gcol(k1) - gcol(k2)).sum()
                small = min(gsize(k1), gsize(k2)) < H * W * 0.004
                if dd < 55 or small or len(keys) > MAX_BUCKETS:
                    score = dd - (1000 if small else 0)
                    if best is None or score < best[0]:
                        best = (score, k1, k2)
        if best is None:
            break
        _, k1, k2 = best
        if gsize(k1) < gsize(k2):
            k1, k2 = k2, k1
        groups[k1] += groups.pop(k2)
    order = list(groups)
    gid = {i: b for b, k in enumerate(order) for i in groups[k]}
    blab = np.full((H, W), -1, int)
    for i, b in gid.items():
        blab[lab == i] = b
    blab[ink | ~inside] = -1
    white_b = {b for b, k in enumerate(order) if gcol(k).min() > 232}
    # --- pezzi: zone collegate dello stesso colore (separate dalle linee), abbastanza grandi
    label = np.zeros((H, W), np.int32)
    pieces = []
    for b in range(len(order)):
        if b in white_b:
            continue
        m = ndi.binary_closing(blab == b, iterations=1) & (blab == b)
        comp, k = ndi.label(m)
        if k == 0:
            continue
        areas = ndi.sum(m, comp, range(1, k + 1))
        for j in np.nonzero(areas >= H * W * 0.006)[0]:
            pieces.append(b)
            label[comp == j + 1] = len(pieces)
    # --- il resto va a un pezzo vicino dello STESSO colore (entro 45 px), altrimenti al più vicino
    rest = (label == 0) & inside
    for b in range(len(order)):
        ids = [i + 1 for i, pb in enumerate(pieces) if pb == b]
        if not ids:
            continue
        own = np.isin(label, ids)
        dist, idx = ndi.distance_transform_edt(~own, return_indices=True)
        sel = rest & (blab == b) & (dist <= 45)
        label[sel] = label[idx[0][sel], idx[1][sel]]
    rest = (label == 0) & inside
    idx = ndi.distance_transform_edt(label == 0, return_distances=False, return_indices=True)
    label[rest] = label[idx[0][rest], idx[1][rest]]
    label[~inside] = 0
    used = set()
    colors, names = [], []
    for b, k in enumerate(order):
        m = blab == b
        c = np.median(a[m], axis=0) if m.any() else gcol(k)
        nm = color_name(c, used)
        used.add(nm)
        colors.append(tuple(int(v) for v in c))
        names.append(nm)
    usedb = sorted(set(pieces))
    remap = {b: i for i, b in enumerate(usedb)}
    # --- uscite
    gray = a @ np.array([0.299, 0.587, 0.114], np.float32)
    paper = 252 + rng.normal(0, 2.5, (H, W)).astype(np.float32)
    bw = np.where(ink, np.minimum(gray, 200), paper)
    out = os.path.join(ASSETS, str(n))
    os.makedirs(out, exist_ok=True)
    Image.fromarray(np.clip(np.repeat(bw[..., None], 3, 2), 0, 255).astype(np.uint8)).save(
        os.path.join(out, 'base.webp'), quality=92)
    im.save(os.path.join(out, 'full.webp'), quality=92)
    lbl = np.zeros((H, W, 3), np.uint8)
    lbl[..., 0] = label.astype(np.uint8)
    Image.fromarray(lbl).save(os.path.join(out, 'label.png'), optimize=True)
    with open(os.path.join(out, 'pezzi.txt'), 'w') as f:
        f.write(f'# {W} {H}\n')
        for b in usedb:
            f.write('C|#%02X%02X%02X|%s\n' % (colors[b] + (names[b],)))
        for i, b in enumerate(pieces, start=1):
            f.write(f'P|{i}|{remap[b]}\n')
    print(name, 'secchielli:', [names[b] for b in usedb], 'pezzi:', len(pieces))
    assert len(pieces) < 255
    return label


if __name__ == '__main__':
    todo = [int(x) for x in sys.argv[1:]] or list(IMAGES)
    for n in todo:
        process(n, IMAGES[n])
