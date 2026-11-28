"""Analisi generica di un'illustrazione: linee, cielo (o parete) di sfondo, nuvole."""
from collections import deque

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi


def load(path):
    im = Image.open(path).convert('RGB')
    a = np.asarray(im).astype(np.float32)
    sm = np.asarray(im.filter(ImageFilter.MedianFilter(5))).astype(np.float32)
    lum = ndi.gaussian_filter(a @ np.array([0.299, 0.587, 0.114], np.float32), 1.0)
    return im, a, sm, lum


def frame_box(lum):
    """Riquadro interno alla cornice nera (esclude il margine bianco esterno e la cornice)."""
    H, W = lum.shape
    dark = lum < 90

    def inner(line):
        i = 0
        while i < len(line) and not line[i]:
            i += 1
        while i < len(line) and line[i]:
            i += 1
        return i + 2

    xs = [int(W * f) for f in (0.3, 0.5, 0.7)]
    ys = [int(H * f) for f in (0.3, 0.5, 0.7)]
    top = int(np.median([inner(dark[:, x]) for x in xs]))
    bot = H - int(np.median([inner(dark[::-1, x]) for x in xs]))
    left = int(np.median([inner(dark[y, :]) for y in ys]))
    right = W - int(np.median([inner(dark[y, ::-1]) for y in ys]))
    return top, bot, left, right


def flood_sky(sm, lum, box, tol=12.0, max_y=0.72):
    """Cielo / parete di fondo = zone che toccano il bordo in alto o i lati (nella parte alta),
    allargate tra colori vicini (sfumature comprese) senza attraversare le linee nere.
    Le zone chiuse dentro i capelli non toccano i bordi, quindi restano della figura."""
    H, W = lum.shape
    g = np.dstack([ndi.gaussian_filter(sm[..., c], 4.0) for c in range(3)])
    top, bot, left, right = box
    ok = np.zeros((H, W), bool)
    ok[top:bot, left:right] = True
    ok &= ndi.minimum_filter(lum, 3) > 100          # le linee (anche sottili) fanno da muro
    sky = np.zeros((H, W), bool)
    ylim = int(H * max_y)
    top_seeds = [(top + 7, x) for x in range(left + 7, right - 7, 3)]
    seeds = top_seeds + [(y, left + 7) for y in range(top + 7, ylim, 3)] + [(y, right - 8) for y in range(top + 7, ylim, 3)]
    n_top = len(top_seeds)
    refs = []
    for si, (sy, sx) in enumerate(seeds):
        if not ok[sy, sx] or sky[sy, sx] or lum[sy, sx] < 110:
            continue
        sky[sy, sx] = True
        ref = g[sy, sx].copy()
        q = deque([(sy, sx)])
        added = [(sy, sx)]
        while q:
            y, x = q.popleft()
            c = g[y, x]
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < H and 0 <= nx < W and ok[ny, nx] and not sky[ny, nx]:
                    if np.abs(g[ny, nx] - c).sum() < tol and np.abs(g[ny, nx] - ref).sum() < 125:
                        sky[ny, nx] = True
                        q.append((ny, nx))
                        added.append((ny, nx))
        # zone color crema/bianco (nuvole tagliate dal bordo, luna) non sono cielo
        ys_, xs_ = np.array(added).T
        col = g[ys_, xs_].mean(0)
        if col.min() > 165 and col.max() - col.min() < 80:
            sky[ys_, xs_] = False
        elif si < n_top:
            if len(added) > 500:
                refs.append(col)
        elif not refs or min(np.abs(col - r_).sum() for r_ in refs) > 95:
            sky[ys_, xs_] = False          # zona sul lato ma di un altro colore (chitarra, letto...)
    comp, n = ndi.label(sky)
    if n:
        areas = ndi.sum(sky, comp, range(1, n + 1))
        sky = np.isin(comp, np.nonzero(areas > H * W * 0.004)[0] + 1)
    sky = ndi.binary_closing(sky, iterations=2) & ok
    return sky


def clouds_in(sm, lum, sky, box, min_area=2500):
    """Nuvole: zone chiare e poco sature, circondate dal cielo, più larghe che alte."""
    H, W = lum.shape
    r, g, b = sm[..., 0], sm[..., 1], sm[..., 2]
    light = (lum > 175) & ((np.max(sm, 2) - np.min(sm, 2)) < 95) & ~sky
    comp, n = ndi.label(light)
    out = np.zeros((H, W), bool)
    boxes = []
    sky_d = ndi.binary_dilation(sky, iterations=10)
    for k, sl in enumerate(ndi.find_objects(comp), start=1):
        if sl is None:
            continue
        m = comp[sl] == k
        area = m.sum()
        if area < min_area:
            continue
        h = sl[0].stop - sl[0].start
        w = sl[1].stop - sl[1].start
        ring = ndi.binary_dilation(m, iterations=10) & ~ndi.binary_dilation(m, iterations=4)
        near_sky = sky_d[sl][ring].mean() if ring.any() else 0
        if w / max(h, 1) > 1.15 and near_sky > 0.3:
            out[sl] |= m
            boxes.append((sl[1].start, sl[0].start, sl[1].stop, sl[0].stop))
    return out, boxes


def fill_from(a, src_mask, sigmas=(30, 120)):
    """Colore interpolato dai pixel di src_mask (convoluzione normalizzata a due scale)."""
    S = src_mask.astype(np.float32)
    out = np.zeros_like(a)
    wsum = np.zeros(a.shape[:2] + (1,), np.float32)
    for i, sig in enumerate(sigmas):
        den = ndi.gaussian_filter(S, sig)
        col = np.dstack([ndi.gaussian_filter(a[..., c] * S, sig) for c in range(3)]) / (den[..., None] + 1e-6)
        w = np.clip(den * 8, 0, 1)[..., None] if i < len(sigmas) - 1 else (1 - wsum)
        out += col * w
        wsum += w
    return out


def grain_like(shape, rng, amount=7.0):
    H, W = shape
    n1 = ndi.gaussian_filter(rng.normal(0, amount * 2, (H, W)), 0.6)[..., None] * 0.6
    n3 = np.dstack([ndi.gaussian_filter(rng.normal(0, amount * 2, (H, W)), 0.6) for _ in range(3)]) * 0.4
    return (n1 + n3).astype(np.float32)


def small_in_sky(lum, sky, clouds, max_frac=0.012):
    """Stelline e piccoli disegni dentro il cielo (con il loro contorno): fanno parte dello sfondo."""
    H, W = lum.shape
    other = ~sky & ~clouds & (lum > 100)
    comp, n = ndi.label(other)
    out = np.zeros((H, W), bool)
    for k, sl in enumerate(ndi.find_objects(comp), start=1):
        if sl is None:
            continue
        m = comp[sl] == k
        if m.sum() > H * W * max_frac:
            continue
        y0, y1 = max(0, sl[0].start - 12), min(H, sl[0].stop + 12)
        x0, x1 = max(0, sl[1].start - 12), min(W, sl[1].stop + 12)
        mm = np.zeros((y1 - y0, x1 - x0), bool)
        mm[sl[0].start - y0:sl[0].stop - y0, sl[1].start - x0:sl[1].stop - x0] = m
        ring = ndi.binary_dilation(mm, iterations=10) & ~ndi.binary_dilation(mm, iterations=5)
        if ring.any() and sky[y0:y1, x0:x1][ring].mean() > 0.8:
            out[y0:y1, x0:x1] |= ndi.binary_dilation(mm, iterations=5)
    return out


def sky_texture(a, sky, H, W):
    """Grana vera del cielo: alte frequenze di un blocco quadrato tutto di cielo, ripetuto a specchio."""
    dist = ndi.distance_transform_edt(sky)
    cy, cx = np.unravel_index(np.argmax(dist), dist.shape)
    r = int(min(dist[cy, cx] * 0.7, 160))
    r = max(r, 12)
    blur = np.dstack([ndi.gaussian_filter(a[..., c], 3) for c in range(3)])
    H_, W_ = sky.shape
    r = min(r, cy, cx, H_ - cy, W_ - cx)
    r = max(r, 4)
    hp = (a - blur)[max(0, cy - r):cy + r, max(0, cx - r):cx + r]
    if hp.shape[0] < 4 or hp.shape[1] < 4:
        return np.zeros_like(a)
    tile = np.concatenate([hp, hp[:, ::-1]], axis=1)
    tile = np.concatenate([tile, tile[::-1]], axis=0)
    reps = (H // tile.shape[0] + 1, W // tile.shape[1] + 1, 1)
    return np.tile(tile, reps)[:H, :W]


def clean_small(mask, min_area):
    comp, n = ndi.label(mask)
    if n == 0:
        return mask
    areas = ndi.sum(mask, comp, range(1, n + 1))
    return np.isin(comp, np.nonzero(areas >= min_area)[0] + 1)
