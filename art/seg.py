"""Segmentazione dell'illustrazione dell'utente in classi di colore."""
from PIL import Image, ImageFilter
import numpy as np

PAL = {  # nome: colori rappresentativi (RGB)
    'line': [(41, 34, 33), (13, 13, 14)],
    'sky': [(158, 139, 184), (150, 132, 179)],
    'pants': [(156, 119, 153), (116, 89, 95)],
    'hair': [(81, 55, 45)],
    'skin': [(248, 177, 120), (245, 170, 114), (179, 132, 103)],
    'cream': [(244, 224, 184)],
    'moon': [(204, 189, 184)],
    'heart': [(224, 137, 148)],
    'white': [(251, 251, 251)],
    'lips': [(170, 70, 75), (195, 98, 89), (140, 50, 60)],
}
NAMES = list(PAL)


def load():
    im = Image.open('src/illustrazione.png').convert('RGB')
    a = np.asarray(im).astype(np.float32)
    sm = np.asarray(im.filter(ImageFilter.MedianFilter(5))).astype(np.float32)
    return im, a, sm


def classify(sm):
    best = None
    lab = np.zeros(sm.shape[:2], np.int32)
    for ci, n in enumerate(NAMES):
        for c in PAL[n]:
            d = ((sm - np.array(c, np.float32)) ** 2).sum(-1)
            if best is None:
                best = d.copy()
                lab[:] = ci
            else:
                m = d < best
                best[m] = d[m]
                lab[m] = ci
    return lab


if __name__ == '__main__':
    im, a, sm = load()
    lab = classify(sm)
    cols = np.array([(0, 0, 0), (120, 160, 255), (160, 0, 160), (120, 70, 20), (255, 230, 200), (255, 255, 120),
                     (180, 180, 180), (255, 100, 160), (255, 255, 255), (255, 0, 0)], np.uint8)
    Image.fromarray(cols[lab]).save('out/classes.png')
    for i, n in enumerate(NAMES):
        print(n, int((lab == i).sum()))


def line_mask(a):
    from scipy import ndimage as ndi
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
    lum = ndi.gaussian_filter(lum, 1.0)
    return lum < 48


def pieces(a, sm):
    """Ritorna (classe per pixel, componenti separate dalle linee, classe di maggioranza per componente)."""
    from scipy import ndimage as ndi
    lab = classify(sm)
    lines = line_mask(a)
    comp, n = ndi.label(~lines)
    idx = np.arange(1, n + 1)
    maj = np.zeros(n + 1, int)
    best = None
    for ci in range(len(NAMES)):
        if NAMES[ci] == 'line':
            continue
        cnt = ndi.sum(lab == ci, comp, index=idx)
        if best is None:
            best = cnt.copy()
            maj[1:] = ci
        else:
            m = cnt > best
            best[m] = cnt[m]
            maj[1:][m] = ci
    areas = ndi.sum(np.ones(comp.shape), comp, index=idx)
    return lab, lines, comp, n, maj, areas
