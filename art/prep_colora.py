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

from scena import load

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'app', 'src', 'main', 'assets', 'colora')
IMAGES = {2: 'tramonto', 3: 'chitarra', 4: 'cuffie', 5: 'milkshake'}
MAX_BUCKETS = 8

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
    # --- palette
    px = sm.reshape(-1, 3)
    sample = px[rng.choice(len(px), 60000, replace=False)]
    cent, _ = kmeans2(sample, 14, minit='++', seed=n)
    d = ((sm[..., None, :] - cent[None, None]) ** 2).sum(-1)
    lab = d.argmin(-1)
    clum = cent @ np.array([0.299, 0.587, 0.114])
    ink_c = [i for i in range(len(cent)) if clum[i] < 48]
    ink = np.isin(lab, ink_c) | protect
    # cluster colorati, uniti finché sono al massimo MAX_BUCKETS
    groups = {i: [i] for i in range(len(cent)) if i not in ink_c}
    counts = {i: int((lab == i).sum()) for i in groups}
    for i in list(groups):
        if counts[i] < H * W * 0.004:            # colori quasi assenti: si uniscono al più vicino
            pass
    def gcol(g):
        w = np.array([counts[i] for i in groups[g]], float)
        return (cent[groups[g]] * w[:, None]).sum(0) / max(w.sum(), 1)
    while True:
        keys = list(groups)
        small = [k for k in keys if sum(counts[i] for i in groups[k]) < H * W * 0.006]
        if len(keys) <= MAX_BUCKETS and not small:
            break
        best = None
        cand = small if small else keys
        for k1 in cand:
            for k2 in keys:
                if k1 == k2:
                    continue
                dd = np.abs(gcol(k1) - gcol(k2)).sum()
                if best is None or dd < best[0]:
                    best = (dd, k1, k2)
        _, k1, k2 = best
        groups[k2] += groups.pop(k1)
    gid = {}
    for b, (k, members) in enumerate(groups.items()):
        for i in members:
            gid[i] = b
    blab = np.full((H, W), -1, int)
    for i, b in gid.items():
        blab[lab == i] = b
    blab[ink] = -1
    # pulizia: macchioline di un colore dentro un altro
    for _ in range(2):
        for b in range(len(groups)):
            m = blab == b
            comp, k = ndi.label(m)
            if k == 0:
                continue
            areas = ndi.sum(m, comp, range(1, k + 1))
            tiny = np.isin(comp, np.nonzero(areas < 300)[0] + 1)
            blab[tiny] = -2
    # --- pezzi: colore x metà (sinistra/destra), solo zone abbastanza grandi
    label = np.zeros((H, W), np.int32)
    pieces = []
    white_b = [b for b, k in enumerate(groups) if gcol(k).min() > 232]
    top, bot, left, right = __import__('scena').frame_box(lum)
    inside = np.zeros((H, W), bool)
    inside[top:bot, left:right] = True
    for b in range(len(groups)):
        if b in white_b:
            continue                              # il bianco resta carta bianca
        m = (blab == b) & inside
        # i frammenti dello stesso colore (quadretti, pieghe) si uniscono in una zona sola
        m = ndi.binary_closing(m, iterations=6) & ((blab == b) | (blab < 0)) & inside
        comp, k = ndi.label(m)
        if k == 0:
            continue
        areas = ndi.sum(m, comp, range(1, k + 1))
        big = np.isin(comp, np.nonzero(areas >= H * W * 0.004)[0] + 1) & (label == 0)
        xx = np.arange(W)[None, :]
        for side in (big & (xx < W / 2), big & (xx >= W / 2)):
            side = side & (label == 0)
            if side.sum() < H * W * 0.004:
                continue
            pieces.append(b)
            label[side] = len(pieces)
    idx = ndi.distance_transform_edt(label == 0, return_distances=False, return_indices=True)
    label = label[idx[0], idx[1]]
    used = set()
    colors, names = [], []
    for b in range(len(groups)):
        m = blab == b
        c = np.median(a[m], axis=0) if m.any() else gcol(list(groups)[b])
        nm = color_name(c, used)
        used.add(nm)
        colors.append(tuple(int(v) for v in c))
        names.append(nm)
    # i secchielli senza pezzi non servono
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
    return label


if __name__ == '__main__':
    todo = [int(x) for x in sys.argv[1:]] or list(IMAGES)
    for n in todo:
        process(n, IMAGES[n])
