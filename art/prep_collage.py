"""Collage: per ogni illustrazione la scena senza gli oggetti, e gli oggetti presi dalla scena stessa.

-> app/src/main/assets/collage/<n>/
    sfondo.webp     l'illustrazione ripulita (senza oggetti e nuvole)
    figura.webp     tutto ciò che sta davanti al cielo, con trasparenza (buchi tra i capelli chiusi)
    <oggetto>.webp  gli oggetti del vassoio
    oggetti.txt     nome|x|y|davanti(1)/dietro(0)|0   (x, y = posizione originale nella scena)
Gli oggetti parzialmente nascosti vengono completati (forma convessa) o ridisegnati (sole, arcobaleno,
luna dietro la testa) con i colori presi dall'immagine.
"""
import io
import os
import shutil
import subprocess
from collections import deque

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull

from scena import load, frame_box, flood_sky, clouds_in, small_in_sky, fill_from, sky_texture, clean_small, grain_like
from backgrounds import puffy

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'app', 'src', 'main', 'assets', 'collage')
INK = (29, 25, 23)
rng = np.random.default_rng(11)

# nome, tipo, riquadro, punto dentro l'oggetto, davanti?, opzioni
OBJECTS = {
    1: [('luna', 'luna1', None, None, 0, {}),
        ('cuore', 'cuore1', None, None, 0, {}),
        ('stellina', 'flood', (1000, 320, 1075, 400), None, 0, {})],
    2: [('sole', 'sole', (15, 465, 250, 615), None, 0, {}),
        ('palma', 'flood', (940, 325, 1072, 605), (1012, 380), 0, {}),
        ('stellina', 'flood', (95, 105, 205, 225), None, 0, {})],
    3: [('arcobaleno', 'arcobaleno', (700, 15, 1100, 320), (905, 70), 0, {}),
        ('cuore', 'rosa', (440, 1160, 570, 1270), None, 1, {}),
        ('fiore', 'flood', (765, 1230, 885, 1350), (825, 1290), 1, {}),
        ('stella', 'flood', (695, 1200, 800, 1295), (742, 1250), 1, {}),
        ('stellina', 'flood', (155, 60, 240, 180), None, 0, {})],
    # la lampada resta nella scena: sta davanti ai capelli e togliendola resterebbero tagliati
    4: [('stella', 'flood', (730, 255, 815, 345), None, 0, {}),
        ('polaroid', 'colorhull', (150, 30, 415, 310), None, 0, {}),
        ('vinile', 'vinile', (545, 0, 830, 250), (690, 120), 0, {'disc': (712, 118, 150)}),
        ('stellina', 'flood', (440, 55, 540, 150), None, 0, {})],
    5: [('luna', 'alone', None, None, 0, {}),
        ('farfalla', 'lilla', (605, 180, 770, 330), None, 1, {'patch': (60, 130)}),
        ('cassetta', 'flood', (400, 1185, 760, 1395), (580, 1290), 1, {}),
        ('auricolari', 'flood', (750, 1230, 1070, 1400), (830, 1300), 1, {}),
        ('stellina', 'flood', (150, 30, 240, 150), None, 0, {})],
}
# piano del tavolo (righe y0..y1, colonne x0..x1): sotto gli oggetti tolti si ricopia la grana del tavolo stesso
TABLE = {5: (1247, 1400, 15, 1096)}
IMAGES = {1: 'illustrazione', 2: 'tramonto', 3: 'chitarra', 4: 'cuffie', 5: 'milkshake'}


def render(svg, w, h, grain_amt=4):
    png = subprocess.run(['rsvg-convert', '-w', str(w), '-h', str(h)], input=svg.encode(),
                         capture_output=True, check=True).stdout
    img = np.asarray(Image.open(io.BytesIO(png)).convert('RGBA')).astype(np.float32)
    img[..., :3] += rng.normal(0, grain_amt, img.shape[:2])[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGBA')


def hexc(c):
    return '#%02X%02X%02X' % tuple(int(v) for v in c)


# ------------------------------------------------------------------ estrazione

def flood_bg(g, ok, tol=14.0, ref_lim=75.0):
    """Sfondo del riquadro: zone raggiungibili dal bordo tra colori vicini, senza passare le linee."""
    h, w = ok.shape
    bg = np.zeros((h, w), bool)
    border = [(0, x) for x in range(w)] + [(h - 1, x) for x in range(w)] + \
             [(y, 0) for y in range(h)] + [(y, w - 1) for y in range(h)]
    for sy, sx in border:
        if not ok[sy, sx] or bg[sy, sx]:
            continue
        ref = g[sy, sx].copy()
        bg[sy, sx] = True
        q = deque([(sy, sx)])
        while q:
            y, x = q.popleft()
            c = g[y, x]
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and ok[ny, nx] and not bg[ny, nx]:
                    cc = g[ny, nx]
                    if np.abs(cc - c).sum() < tol and np.abs(cc - ref).sum() < ref_lim:
                        bg[ny, nx] = True
                        q.append((ny, nx))
    return bg


def extract(a, sm, lum, box, seed, opts):
    H, W = lum.shape
    x0, y0, x1, y1 = box
    g = np.dstack([ndi.gaussian_filter(sm[y0:y1, x0:x1, c], 2.0) for c in range(3)])
    lc = lum[y0:y1, x0:x1]
    ok = ndi.minimum_filter(lc, 3) > opts.get('barrier', 95)
    bg = flood_bg(g, ok)
    obj = ~bg
    if opts.get('no_hair'):
        hair = ndi.binary_opening(lc < 105, iterations=4)
        skin = (g[..., 0] - g[..., 2] > 85) & (lc > 120)
        obj &= ~ndi.binary_dilation(hair | ndi.binary_opening(skin, iterations=3), iterations=2)
    comp, n = ndi.label(obj)
    if opts.get('all'):
        areas = ndi.sum(obj, comp, range(1, n + 1))
        m = ndi.binary_fill_holes(np.isin(comp, np.nonzero(areas > 400)[0] + 1))
        full = np.zeros((H, W), bool)
        full[y0:y1, x0:x1] = m
        return full
    if seed is None:
        seed = ((x0 + x1) // 2, (y0 + y1) // 2)
    sx, sy = seed[0] - x0, seed[1] - y0
    k = comp[sy, sx]
    if k == 0:
        idx = ndi.distance_transform_edt(comp == 0, return_distances=False, return_indices=True)
        k = comp[idx[0][sy, sx], idx[1][sy, sx]]
    m = ndi.binary_fill_holes(comp == k)
    m = ndi.binary_opening(m, iterations=opts.get('open', 1))
    m = largest(m)
    full = np.zeros((H, W), bool)
    full[y0:y1, x0:x1] = m
    return full


def sticker_from(a, mask, hull=False, rect=False):
    ys, xs = np.nonzero(mask)
    pad = 6
    y0, y1 = max(0, ys.min() - pad), ys.max() + pad + 1
    x0, x1 = max(0, xs.min() - pad), xs.max() + pad + 1
    m = mask[y0:y1, x0:x1]
    rgb = a[y0:y1, x0:x1].copy()
    if hull or rect:
        if rect:
            pad2 = 30
            mp = np.pad(m, pad2)
            hm = min_area_rect(mp)[pad2:-pad2, pad2:-pad2]
        else:
            pts = np.c_[np.nonzero(m)[1], np.nonzero(m)[0]]
            hv = pts[ConvexHull(pts).vertices]
            hm = Image.new('L', (m.shape[1], m.shape[0]), 0)
            ImageDraw.Draw(hm).polygon([tuple(int(v) for v in p) for p in hv], fill=255)
            hm = np.asarray(hm) > 0
        missing = hm & ~m
        if missing.any():
            if rect:
                # angolo nascosto: si completa con il colore della cornice (la parte più chiara)
                light = m & (rgb.mean(-1) > 200)
                fillc = np.median(rgb[light], axis=0) if light.any() else np.median(rgb[m], axis=0)
                rgb[missing] = fillc + rng.normal(0, 4, (missing.sum(), 1))
            else:
                idx = ndi.distance_transform_edt(~m, return_distances=False, return_indices=True)
                rgb[missing] = rgb[idx[0][missing], idx[1][missing]]
            ring = hm & ~ndi.binary_erosion(hm, iterations=4)
            rgb[ring & ndi.binary_dilation(missing, iterations=5)] = INK
        m = hm
    alpha = (ndi.gaussian_filter(m.astype(np.float32), 0.6) * 255).astype(np.uint8)
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), alpha]), 'RGBA')


def outlined_sticker(a, mask, lw=5):
    """Oggetto ritagliato per colore, con un contorno nero nuovo tutto intorno."""
    big = ndi.binary_dilation(mask, iterations=lw)
    ys, xs = np.nonzero(big)
    y0, y1, x0, x1 = ys.min() - 3, ys.max() + 4, xs.min() - 3, xs.max() + 4
    m, b = mask[y0:y1, x0:x1], big[y0:y1, x0:x1]
    rgb = np.zeros(m.shape + (3,), np.float32)
    rgb[:] = INK
    rgb[m] = a[y0:y1, x0:x1][m]
    alpha = (ndi.gaussian_filter(b.astype(np.float32), 0.6) * 255).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb.astype(np.uint8), alpha]), 'RGBA'), big


def largest(m):
    comp, n = ndi.label(m)
    if n == 0:
        return m
    areas = ndi.sum(m, comp, range(1, n + 1))
    return comp == (np.argmax(areas) + 1)


def dark_full(m, box, H, W):
    x0, y0, x1, y1 = box
    f = np.zeros((H, W), bool)
    f[y0:y1, x0:x1] = m
    return ndi.binary_dilation(f, iterations=3)


def vinyl_sticker(label_col, r):
    s = 2 * r + 20
    c = s / 2
    grooves = ''.join(f'<circle cx="{c}" cy="{c}" r="{r * k:.1f}" fill="none" stroke="#4A4240" stroke-width="2.5"/>'
                      for k in (0.86, 0.74, 0.62, 0.5))
    shine = (f'<path d="M{c - r * 0.55:.0f} {c - r * 0.62:.0f} A{r * 0.82:.0f} {r * 0.82:.0f} 0 0 1 {c + r * 0.2:.0f} {c - r * 0.8:.0f}" '
             f'fill="none" stroke="#B9A9B8" stroke-width="{r * 0.09:.0f}" stroke-linecap="round" opacity=".7"/>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{s}" height="{s}" viewBox="0 0 {s} {s}">'
           f'<circle cx="{c}" cy="{c}" r="{r}" fill="#221D1B" stroke="#1D1917" stroke-width="5"/>{grooves}{shine}'
           f'<circle cx="{c}" cy="{c}" r="{r * 0.34:.1f}" fill="{hexc(label_col)}" stroke="#1D1917" stroke-width="4"/>'
           f'<circle cx="{c}" cy="{c}" r="{r * 0.06:.1f}" fill="#F3E6D8" stroke="#1D1917" stroke-width="3"/></svg>')
    return render(svg, s, s)


def fill_surfaces(a, lum, R, tex, ring_w=30, k=4):
    """Riempie R con il colore piatto della superficie più vicina (tavolo, maglione...) più la sua grana."""
    from scipy.cluster.vq import kmeans2
    H, W = lum.shape
    ring = ndi.binary_dilation(R, iterations=ring_w) & ~R & (lum > 70)
    pix = a[ring]
    if len(pix) < 50:
        return a
    kk = min(k, max(1, len(pix) // 400))
    cent, lab = kmeans2(pix[::3].astype(float), kk, minit='++', seed=1)
    labr = ((pix[:, None, :] - cent[None]) ** 2).sum(-1).argmin(1)
    lab_img = np.full((H, W), -1, int)
    lab_img[ring] = labr
    idx = ndi.distance_transform_edt(lab_img < 0, return_distances=False, return_indices=True)
    near = lab_img[idx[0], idx[1]]
    out = a.copy()
    blur = np.dstack([ndi.gaussian_filter(a[..., c], 3) for c in range(3)])
    for c in range(kk):
        sel = R & (near == c)
        if not sel.any():
            continue
        col = np.median(pix[labr == c], axis=0)
        out[sel] = col + np.clip(tex[sel], -22, 22)
    return out


def min_area_rect(mask):
    """Rettangolo (anche ruotato) più piccolo che contiene la maschera: per completare la polaroid."""
    pts = np.c_[np.nonzero(mask)[1], np.nonzero(mask)[0]].astype(float)
    hull = pts[ConvexHull(pts).vertices]
    best = None
    for i in range(len(hull)):
        e = hull[(i + 1) % len(hull)] - hull[i]
        ang = np.arctan2(e[1], e[0])
        rot = np.array([[np.cos(-ang), -np.sin(-ang)], [np.sin(-ang), np.cos(-ang)]])
        p = hull @ rot.T
        mn, mx = p.min(0), p.max(0)
        area = (mx - mn).prod()
        if best is None or area < best[0]:
            corners = np.array([[mn[0], mn[1]], [mx[0], mn[1]], [mx[0], mx[1]], [mn[0], mx[1]]]) @ rot
            best = (area, corners)
    img = Image.new('L', (mask.shape[1], mask.shape[0]), 0)
    ImageDraw.Draw(img).polygon([tuple(c) for c in best[1]], fill=255)
    return np.asarray(img) > 0


# ------------------------------------------------------------------ oggetti ridisegnati

def disc_sticker(color, r):
    s = 2 * r + 20
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{s}" height="{s}" viewBox="0 0 {s} {s}">'
           f'<circle cx="{s / 2}" cy="{s / 2}" r="{r}" fill="{hexc(color)}" stroke="#1D1917" stroke-width="5"/></svg>')
    return render(svg, s, s)


def rainbow_sticker(cols, R=210, band=34):
    w, h = 2 * R + 20, R + 20
    cx, cy = w / 2, R + 8
    parts = []
    for i, c in enumerate(cols):
        ro = R - i * band
        ri = ro - band
        d = (f'M{cx - ro} {cy} A{ro} {ro} 0 0 1 {cx + ro} {cy} L{cx + ri} {cy} '
             f'A{ri} {ri} 0 0 0 {cx - ri} {cy} Z')
        parts.append(f'<path d="{d}" fill="{hexc(c)}" stroke="#1D1917" stroke-width="5" stroke-linejoin="round"/>')
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{"".join(parts)}</svg>'
    img = render(svg, w, h)
    return img.crop(img.getbbox())


def cloud_sticker(w, seed, color):
    h = int(w * 0.5)
    body = puffy(14, h - 12, w - 28, hexc(color), seed, lw=4.5)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{body}</svg>'
    img = render(svg, w, h)
    return img.crop(img.getbbox())


# ------------------------------------------------------------------ scena

def fill_lines(img, R, lum):
    """Prolunga le linee nere orizzontali e verticali che attraversavano un oggetto tolto."""
    ink = lum < 80
    for axis in (1, 0):
        RR = R if axis == 1 else R.T
        II = ink if axis == 1 else ink.T
        for i in np.nonzero(RR.any(axis=1))[0]:
            row = RR[i]
            js = np.nonzero(np.diff(np.r_[0, row.astype(int), 0]))[0]
            for s, e in zip(js[::2], js[1::2]):
                if (40 <= s and e + 40 <= len(row) and e - s < 300
                        and II[i, s - 40:s].all() and II[i, e:e + 40].all()):
                    if axis == 1:
                        img[i, s:e] = INK
                    else:
                        img[s:e, i] = INK


def scene(n, name):
    im, a, sm, lum = load(os.path.join(HERE, 'src', name + '.png'))
    H, W = lum.shape
    box = frame_box(lum)
    top, bot, left, right = box
    inside = np.zeros((H, W), bool)
    inside[top:bot, left:right] = True
    sky = flood_sky(sm, lum, box)
    clouds, cboxes = clouds_in(sm, lum, sky, box)
    stars = small_in_sky(lum, sky, clouds)
    out = os.path.join(ASSETS, str(n))
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)
    yy, xx = np.mgrid[0:H, 0:W]
    remove = np.zeros((H, W), bool)          # oggetti dietro: al loro posto torna il cielo
    remove_front = np.zeros((H, W), bool)    # oggetti davanti: al loro posto la superficie sotto
    patches = []                             # oggetti sostituiti da un pezzo vicino dell'immagine
    listing = []
    for (oname, kind, obox, seed, front, opts) in OBJECTS[n]:
        if kind == 'luna1':
            dd = np.hypot(xx - 351, yy - 297)
            skinish = (sm[..., 0] - sm[..., 2] > 85) & (lum > 120)
            mass = ndi.binary_opening(lum < 110, iterations=5) | ndi.binary_opening(skinish, iterations=2)
            moonish = (dd <= 249) & (lum > 135) & (sm[..., 0] - sm[..., 2] < 85) & ~ndi.binary_dilation(mass, iterations=2)
            rim = (np.abs(dd - 243) < 9) & ~ndi.binary_dilation(mass, iterations=4)
            remove |= ndi.binary_opening(moonish, iterations=1) | rim
            st = Image.open(os.path.join(HERE, 'src', 'oggetti_1', 'luna.webp'))
            pos = (351, 297)
        elif kind == 'cuore1':
            pink = (np.abs(sm - np.array([224, 137, 148])).sum(-1) < 70) & (xx > 820) & (yy < 330)
            heart = ndi.binary_fill_holes(ndi.binary_dilation(ndi.binary_fill_holes(
                ndi.binary_closing(pink, iterations=3)), iterations=7))
            remove |= ndi.binary_dilation(heart, iterations=4)
            st = Image.open(os.path.join(HERE, 'src', 'oggetti_1', 'cuore.webp'))
            ys, xs = np.nonzero(heart)
            pos = (xs.mean(), ys.mean())
        elif kind == 'sole':
            x0, y0, x1, y1 = obox
            yel = np.zeros((H, W), bool)
            yel[y0:y1, x0:x1] = ((sm[..., 0] > 215) & (sm[..., 1] > 135) & (sm[..., 2] < 120))[y0:y1, x0:x1]
            yel = ndi.binary_opening(yel, iterations=2)
            col = np.median(a[yel], axis=0)
            m = ndi.binary_dilation(yel, iterations=7) & ((lum < 110) | yel) & ~ndi.binary_opening(lum < 110, iterations=5)
            remove |= m | yel
            st = disc_sticker(col, 118)
            ys, xs = np.nonzero(yel)
            pos = (xs.mean(), ys.max() - 60)
        elif kind == 'arcobaleno':
            x0, y0, x1, y1 = obox
            r_, g_, b_ = sm[..., 0], sm[..., 1], sm[..., 2]
            band = (lum > 120) & ~((b_ > r_ + 25) & (b_ > g_)) & ~(r_ - b_ > 100)
            m = np.zeros((H, W), bool)
            m[y0:y1, x0:x1] = band[y0:y1, x0:x1]
            m = ndi.binary_opening(m, iterations=2) & ~stars
            m = clean_small(m, 600)
            pix = sm[m]
            from scipy.cluster.vq import kmeans2
            cent, lab3 = kmeans2(pix[::7], 3, minit='++', seed=3)
            pinkc = max(cent, key=lambda c: c[0] - c[1])
            lilac = max(cent, key=lambda c: c[2] - c[0])
            cream = max(cent, key=lambda c: c.sum())
            m_all = ndi.binary_dilation(m, iterations=6) & ((lum < 110) | m) & ~ndi.binary_opening(lum < 110, iterations=5)
            hair_m = ndi.binary_opening(lum < 110, iterations=5)
            remove |= (m_all | m | ndi.binary_dilation(m, iterations=10)) & ~ndi.binary_dilation(hair_m, iterations=2) & ~stars
            st = rainbow_sticker([pinkc, lilac, cream])
            ys, xs = np.nonzero(m)
            pos = (xs.mean(), ys.mean())
        elif kind == 'rosa':
            x0, y0, x1, y1 = obox
            pk = np.zeros((H, W), bool)
            pk[y0:y1, x0:x1] = ((sm[..., 0] > 170) & (sm[..., 0] - sm[..., 1] > 50))[y0:y1, x0:x1]
            pk = ndi.binary_fill_holes(ndi.binary_closing(pk, iterations=4))
            pk = largest(pk)
            st, big = outlined_sticker(a, pk)
            remove_front |= ndi.binary_dilation(pk, iterations=3)
            ys, xs = np.nonzero(pk)
            pos = (xs.mean(), ys.mean())
        elif kind == 'lilla':
            x0, y0, x1, y1 = obox
            li = np.zeros((H, W), bool)
            li[y0:y1, x0:x1] = ((sm[..., 2] > sm[..., 1] + 25) & (lum > 115))[y0:y1, x0:x1]
            li_all = li.copy()
            li = clean_small(ndi.binary_opening(li, iterations=1), 150)
            li = largest(ndi.binary_fill_holes(ndi.binary_closing(li, iterations=9)))
            st, big = outlined_sticker(a, li, lw=4)
            pr = ndi.binary_dilation(li | li_all, iterations=8)
            if 'patch' in opts:
                # al posto del fermaglio: un pezzo di capelli vicino, spostato
                dx, dy = opts['patch']
                ys_, xs_ = np.nonzero(pr)
                patches.append((ys_, xs_, dy, dx))
            else:
                remove_front |= pr
            ys, xs = np.nonzero(li)
            pos = (xs.mean(), ys.mean())
        elif kind == 'colorhull':
            x0, y0, x1, y1 = obox
            r_, g_, b_ = sm[..., 0], sm[..., 1], sm[..., 2]
            pc = ((r_ > 215) & (g_ > 190)) | ((r_ > 190) & (r_ - g_ > 45) & (b_ < r_))
            cm = np.zeros((H, W), bool)
            cm[y0:y1, x0:x1] = pc[y0:y1, x0:x1]
            cm = largest(ndi.binary_fill_holes(ndi.binary_closing(cm, iterations=4)))
            cm = ndi.binary_dilation(cm, iterations=5) & ((lum < 110) | cm) & ~ndi.binary_opening(lum < 110, iterations=5) | cm
            hair_m = ndi.binary_dilation(ndi.binary_opening(lum < 110, iterations=5), iterations=2)
            cm &= ~hair_m
            # margine: la polaroid sta in un riquadro più largo, così il rettangolo non viene tagliato
            st = sticker_from(a, cm, rect=True)
            remove |= ndi.binary_dilation(cm, iterations=2) & ~hair_m
            ys, xs = np.nonzero(cm)
            pos = (xs.mean(), ys.mean())
        elif kind == 'vinile':
            x0, y0, x1, y1 = obox
            sub = sm[y0:y1, x0:x1]
            pinkish = (sub[..., 0] > 180) & (sub[..., 0] - sub[..., 1] > 50)
            lab_col = np.median(sub[pinkish], axis=0) if pinkish.any() else (220, 120, 190)
            dark = ndi.binary_opening(lum[y0:y1, x0:x1] < 90, iterations=3) | pinkish
            dark = largest(ndi.binary_fill_holes(ndi.binary_closing(dark, iterations=3)))
            ys, xs = np.nonzero(dark)
            cx, cy = xs.mean() + x0, ys.mean() + y0
            rr = max(xs.max() - xs.min(), ys.max() - ys.min()) / 2
            cx, cy = (xs.max() + xs.min()) / 2 + x0, (ys.max() + ys.min()) / 2 + y0
            if 'disc' in opts:
                cx, cy, rad = opts['disc']
                rr = rad - 1
            else:
                rad = rr + 28
            disc = (np.hypot(xx - cx, yy - cy) <= rad) & ~(lum > 200) & ~ndi.binary_opening(lum < 110, iterations=9)
            disc |= (np.hypot(xx - cx, yy - cy) <= rr + 4)
            remove |= disc
            st = vinyl_sticker(lab_col, int(rr))
            pos = (cx, cy)
        elif kind == 'alone':
            sel = clouds & (yy < 420) & (np.abs(xx - W / 2) < 330)
            col = np.median(a[sel], axis=0) if sel.any() else (245, 225, 185)
            st = disc_sticker(col, 175)
            pos = (W / 2, 330)
        else:  # flood
            m = extract(a, sm, lum, obox, seed, opts)
            st = sticker_from(a, m, hull=opts.get('hull', False))
            hair_m = ndi.binary_dilation(ndi.binary_opening(lum < 110, iterations=5), iterations=1)
            if front:
                remove_front |= ndi.binary_dilation(m, iterations=8)
            else:
                remove |= ndi.binary_dilation(m, iterations=3) & ~(hair_m & ~m)
            ys, xs = np.nonzero(m)
            pos = (xs.mean(), ys.mean())
        st.save(os.path.join(out, oname + '.webp'), lossless=True)
        listing.append((oname, pos, front))
    # nuvole: ridisegnate intere con il colore di quelle dell'immagine
    if cboxes:
        ccol = np.median(a[clouds], axis=0)
        k = 0
        for (bx0, by0, bx1, by1) in cboxes:
            if n == 5 and abs((bx0 + bx1) / 2 - W / 2) < 150:
                continue                    # la luna dietro la testa non è una nuvola
            k += 1
            if k > min(3, 7 - len(OBJECTS[n])):
                break
            w = int(np.clip(bx1 - bx0 + 40, 220, 400))
            cloud_sticker(w, 40 + k + n * 7, ccol).save(os.path.join(out, f'nuvola{k}.webp'), lossless=True)
            listing.append((f'nuvola{k}', ((bx0 + bx1) / 2, (by0 + by1) / 2), 0))
    remove |= ndi.binary_dilation(clouds, iterations=9)
    remove &= inside
    remove_front &= inside
    frame_lines = inside & ~ndi.binary_erosion(inside, iterations=3)
    remove &= ~(frame_lines & (lum < 100))
    remove_front &= ~(frame_lines & (lum < 100))
    remove &= ~remove_front

    # figura = ciò che non è cielo (gli oggetti dietro diventano cielo, quelli davanti restano figura)
    hairish = ndi.binary_opening(lum < 110, iterations=5)
    gone = remove | remove_front
    fg0 = ~(sky | clouds | stars | gone) & (lum > 100) & inside
    fgcore = ndi.binary_opening(fg0, iterations=2) | (hairish & ~gone)
    lines = lum < 100
    figure = (fgcore | (lines & ndi.binary_dilation(fgcore, iterations=4))) & inside & ~stars & ~gone
    figure = clean_small(figure, H * W * 0.002)
    holes = ndi.binary_fill_holes(figure | remove_front) & ~figure & ~gone
    figure |= holes & ~clean_small(holes, 2500) & ~sky
    figure |= holes & ~clean_small(holes, 400)
    figure |= remove_front
    clean = a.copy()
    if remove.any():
        sky_src = sky & ~gone
        f1 = fill_from(a, sky_src) + sky_texture(a, sky_src, H, W)
        clean[remove] = f1[remove]
    if remove_front.any():
        f2 = fill_surfaces(a, lum, remove_front, sky_texture(a, sky & ~gone, H, W))
        clean[remove_front] = f2[remove_front]
        fill_lines(clean, remove_front, lum)
    if n in TABLE:
        ty0, ty1, tx0, tx1 = TABLE[n]
        rng = np.random.default_rng(5)
        ref = np.median(a[ty0:ty1, tx0:tx0 + 150].reshape(-1, 3), axis=0)
        okcol = np.abs(a - ref).sum(axis=2) < 60
        src = okcol & ~ndi.binary_dilation(remove_front, iterations=4)
        tmask = remove_front.copy()
        tmask[ty0:ty1, 400:tx1] |= ~okcol[ty0:ty1, 400:tx1]     # avanzi d'ombra degli oggetti tolti
        off = 0
        # bordo nero del tavolo: ricopiato dalla parte libera a sinistra
        for y in range(ty0 - 6, ty0):
            row = np.nonzero(remove_front[y, tx0:tx1])[0] + tx0
            clean[y, row] = a[y, tx0 + 10 + row % 150]
        # manica sopra il bordo, dove c'era l'angolo della cassetta: grana della manica nella stessa riga
        sref = np.median(a[ty0 - 45:ty0 - 10, 800:900].reshape(-1, 3), axis=0)
        sok = (np.abs(a - sref).sum(axis=2) < 70) & ~ndi.binary_dilation(remove_front, iterations=4)
        for y in range(ty0 - 60, ty0 - 6):
            tgt = np.nonzero(remove_front[y, tx0:tx1])[0] + tx0
            sx = np.nonzero(sok[y, tx0:tx1])[0] + tx0
            if len(tgt) and len(sx) >= 20:
                clean[y, tgt] = a[y, sx[(tgt + 37 * y) % len(sx)]]
        remove_front = tmask
        for y in range(ty0, ty1):
            if (y - ty0) % 6 == 0:
                off = int(rng.integers(0, 5000))
            tgt = np.nonzero(remove_front[y, tx0:tx1])[0] + tx0
            sx = np.nonzero(src[y, tx0:tx1])[0] + tx0
            if len(tgt) == 0 or len(sx) < 20:
                continue
            clean[y, tgt] = a[y, sx[(tgt + off) % len(sx)]]
    for ys_, xs_, dy, dx in patches:
        src_y = np.clip(ys_ + dy, 0, H - 1)
        src_x = np.clip(xs_ + dx, 0, W - 1)
        clean[ys_, xs_] = a[src_y, src_x]
    clean8 = np.clip(clean, 0, 255).astype(np.uint8)
    Image.fromarray(clean8).save(os.path.join(out, 'sfondo.webp'), quality=92)
    alpha = (ndi.gaussian_filter(figure.astype(np.float32), 0.6) * 255).astype(np.uint8)
    Image.fromarray(np.dstack([clean8, alpha]), 'RGBA').save(os.path.join(out, 'figura.webp'), lossless=True)
    with open(os.path.join(out, 'oggetti.txt'), 'w') as f:
        f.write('# nome|x|y|davanti(1)/dietro(0)|0\n')
        for oname, (px, py), front in listing:
            f.write(f'{oname}|{px:.0f}|{py:.0f}|{front}|0\n')
    print(name, [o[0] for o in listing])


if __name__ == '__main__':
    import sys
    todo = [int(x) for x in sys.argv[1:]] or list(IMAGES)
    for n in todo:
        scene(n, IMAGES[n])
    for old in ['oggetti', 'oggetti.txt']:
        p = os.path.join(ASSETS, old)
        if os.path.isdir(p):
            shutil.rmtree(p)
        elif os.path.exists(p):
            os.remove(p)
