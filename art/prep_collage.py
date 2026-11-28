"""Collage per tutte le illustrazioni + oggetti comuni.

Per ogni immagine -> app/src/main/assets/collage/<n>/
    sfondo.webp   l'illustrazione senza nuvole (e, nella prima, senza luna e cuore)
    figura.webp   tutto ciò che sta davanti al cielo (ragazza, oggetti, palme...) con trasparenza;
                  i buchi chiusi tra i capelli restano pieni, così la luna non si vede attraverso
Oggetti comuni -> app/src/main/assets/collage/oggetti/
    luna, nuvola1-3, cuore (dietro la ragazza), occhiali, corona (davanti)
"""
import io
import math
import os
import random
import shutil
import subprocess

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

from scena import load, frame_box, flood_sky, clouds_in, small_in_sky, fill_from, sky_texture, clean_small
from backgrounds import puffy

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'app', 'src', 'main', 'assets', 'collage')
OUT = os.path.join(HERE, 'out')
IMAGES = ['illustrazione', 'tramonto', 'chitarra', 'cuffie', 'milkshake']
INK = '#1D1917'
rng = np.random.default_rng(11)


def render(svg, w, h, grain_amt=4):
    png = subprocess.run(['rsvg-convert', '-w', str(w), '-h', str(h)], input=svg.encode(),
                         capture_output=True, check=True).stdout
    img = np.asarray(Image.open(io.BytesIO(png)).convert('RGBA')).astype(np.float32)
    img[..., :3] += rng.normal(0, grain_amt, img.shape[:2])[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGBA')


def scene(idx, name):
    im, a, sm, lum = load(os.path.join(HERE, 'src', name + '.png'))
    H, W = lum.shape
    box = frame_box(lum)
    top, bot, left, right = box
    inside = np.zeros((H, W), bool)
    inside[top:bot, left:right] = True
    sky = flood_sky(sm, lum, box)
    clouds, boxes = clouds_in(sm, lum, sky, box)
    stars = small_in_sky(lum, sky, clouds)
    extra = np.zeros((H, W), bool)
    heart_obj = None
    if name == 'illustrazione':
        yy, xx = np.mgrid[0:H, 0:W]
        dd = np.hypot(xx - 351, yy - 297)
        disk = dd <= 249
        skinish = (sm[..., 0] - sm[..., 2] > 85) & (lum > 120)
        mass = ndi.binary_opening(lum < 110, iterations=5) | ndi.binary_opening(skinish, iterations=2)
        moonish = disk & (lum > 135) & (sm[..., 0] - sm[..., 2] < 85) & ~ndi.binary_dilation(mass, iterations=2)
        moonish = ndi.binary_opening(moonish, iterations=1)
        rim = (np.abs(dd - 243) < 9) & ~ndi.binary_dilation(mass, iterations=4)
        extra |= moonish | rim                                           # solo la luna, non viso e capelli
        light = (lum > 175) & ~sky
        lc, ln = ndi.label(light)
        touch = np.unique(lc[ndi.binary_dilation(disk, iterations=12) & light])
        cl_moon = np.isin(lc, touch[touch > 0]) & ~ndi.binary_dilation(lum < 110, iterations=0)
        cl_moon &= ~(ndi.binary_dilation(sm[..., 0] > sm[..., 2] + 40, iterations=3))   # non la pelle
        clouds |= cl_moon & (yy < 450)                                   # nuvola sopra la luna
        pink = np.abs(sm - np.array([224, 137, 148])).sum(-1) < 70
        pink &= (xx > 820) & (yy < 330)
        heart = ndi.binary_fill_holes(ndi.binary_closing(pink, iterations=3))
        heart_full = ndi.binary_fill_holes(ndi.binary_dilation(heart, iterations=7))
        extra |= ndi.binary_dilation(heart_full, iterations=4)
        heart_obj = (heart_full, a)
    hairish = ndi.binary_opening(lum < 110, iterations=5)   # masse scure (capelli), non le linee
    fg0 = ~(sky | clouds | stars | extra) & (lum > 100) & inside
    fgcore = ndi.binary_opening(fg0, iterations=2) | (hairish & ~extra) | (hairish & extra & ~(lum < 60))
    lines = lum < 100
    figure = (fgcore | (lines & ndi.binary_dilation(fgcore, iterations=4))) & inside
    figure &= ~stars
    figure = clean_small(figure, H * W * 0.002)          # via i frammenti rimasti nel cielo
    holes = ndi.binary_fill_holes(figure) & ~figure       # buchini dentro i capelli: si chiudono
    figure |= holes & ~clean_small(holes, 2500) & ~sky
    figure |= holes & ~clean_small(holes, 400)
    removed = (ndi.binary_dilation(clouds, iterations=9) | extra) & ~figure & inside
    frame_lines = inside & ~ndi.binary_erosion(inside, iterations=6)
    removed &= ~(frame_lines & lines)
    src = sky & ~removed
    fill = fill_from(a, src) + sky_texture(a, src, H, W)
    bg = a.copy()
    bg[removed] = fill[removed]
    d = os.path.join(ASSETS, str(idx))
    os.makedirs(d, exist_ok=True)
    Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).save(os.path.join(d, 'sfondo.webp'), quality=92)
    alpha = (ndi.gaussian_filter(figure.astype(np.float32), 0.6) * 255).astype(np.uint8)
    Image.fromarray(np.dstack([a.astype(np.uint8), alpha]), 'RGBA').save(os.path.join(d, 'figura.webp'), lossless=True)
    print(name, 'nuvole tolte:', len(boxes))
    return heart_obj


def heart_sticker(heart_full, a):
    sl = ndi.find_objects(heart_full.astype(int))[0]
    pad = 6
    y0, y1 = sl[0].start - pad, sl[0].stop + pad
    x0, x1 = sl[1].start - pad, sl[1].stop + pad
    m = heart_full[y0:y1, x0:x1]
    rgba = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    rgba[..., :3] = a[y0:y1, x0:x1]
    rgba[..., 3] = (ndi.gaussian_filter(m.astype(np.float32), 0.6) * 255).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA')


def cloud_sticker(w, seed):
    h = int(w * 0.5)
    body = puffy(14, h - 12, w - 28, '#F4E1B9', seed, lw=4.5)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
           f'{body}</svg>')
    img = render(svg, w, h)
    return img.crop(img.getbbox())


def glasses():
    def heart(cx, cy, s):
        P = lambda x, y: f'{cx + x * s:.1f} {cy + y * s:.1f}'
        return (f'M{P(0, -.35)} C{P(0, -.85)} {P(-.95, -.9)} {P(-.95, -.25)} C{P(-.95, .25)} {P(-.35, .5)} {P(0, .85)} '
                f'C{P(.35, .5)} {P(.95, .25)} {P(.95, -.25)} C{P(.95, -.9)} {P(0, -.85)} {P(0, -.35)} Z')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="320" height="130" viewBox="0 0 320 130">'
           f'<path d="M14 40 C40 30 280 30 306 40" fill="none" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>'
           f'<path d="{heart(88, 62, 62)}" fill="#E7889A" fill-opacity=".92" stroke="{INK}" stroke-width="6"/>'
           f'<path d="{heart(232, 62, 62)}" fill="#E7889A" fill-opacity=".92" stroke="{INK}" stroke-width="6"/>'
           f'<path d="M136 44 C150 32 170 32 184 44" fill="none" stroke="{INK}" stroke-width="6"/>'
           f'<path d="M52 44 C62 34 76 32 86 38" fill="none" stroke="#FFF6EC" stroke-width="6" stroke-linecap="round"/>'
           f'<path d="M196 44 C206 34 220 32 230 38" fill="none" stroke="#FFF6EC" stroke-width="6" stroke-linecap="round"/>'
           f'</svg>')
    return render(svg, 320, 130, 3)


def crown():
    """Corona di fiori vista di fronte: arco di foglie con margherite, roselline e fiorellini lilla."""
    r = random.Random(5)
    W_, H_ = 440, 200
    parts = []
    pts = []
    for i in range(15):
        t = math.pi * (0.06 + 0.88 * i / 14)
        pts.append((220 - 190 * math.cos(t), 150 - 105 * math.sin(t)))
    # rametto di base
    d = 'M' + ' L'.join(f'{x:.0f} {y + 8:.0f}' for x, y in pts)
    parts.append(f'<path d="{d}" fill="none" stroke="#5E8C4A" stroke-width="9" stroke-linecap="round"/>')
    # foglie
    for i, (x, y) in enumerate(pts):
        ang = r.uniform(-70, 70) + (i % 2) * 180
        parts.append(f'<ellipse cx="{x:.0f}" cy="{y + 8:.0f}" rx="17" ry="8" transform="rotate({ang:.0f} {x:.0f} {y + 8:.0f})" '
                     f'fill="#8CC07A" stroke="{INK}" stroke-width="3.5"/>')
    # fiori alternati
    for i, (x, y) in enumerate(pts):
        kind = i % 3
        if kind == 0:   # margherita
            for k in range(10):
                a = k * 36
                parts.append(f'<ellipse cx="{x:.0f}" cy="{y - 13:.0f}" rx="6" ry="13" '
                             f'transform="rotate({a} {x:.0f} {y:.0f})" fill="#FFFDF5" stroke="{INK}" stroke-width="3"/>')
            parts.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="8" fill="#F5C542" stroke="{INK}" stroke-width="3"/>')
        elif kind == 1:  # rosellina
            parts.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="17" fill="#E7889A" stroke="{INK}" stroke-width="3.5"/>')
            parts.append(f'<path d="M{x - 7:.0f} {y + 2:.0f} C{x - 7:.0f} {y - 10:.0f} {x + 9:.0f} {y - 10:.0f} {x + 8:.0f} {y + 1:.0f} '
                         f'C{x + 7:.0f} {y + 9:.0f} {x - 3:.0f} {y + 8:.0f} {x - 2:.0f} {y + 1:.0f}" fill="none" '
                         f'stroke="{INK}" stroke-width="3"/>')
        else:            # fiorellino lilla a 5 petali
            for k in range(5):
                a = k * 72 - 90
                px, py = x + 9 * math.cos(math.radians(a)), y + 9 * math.sin(math.radians(a))
                parts.append(f'<circle cx="{px:.0f}" cy="{py:.0f}" r="8.5" fill="#B79CE0" stroke="{INK}" stroke-width="3"/>')
            parts.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="5" fill="#FFFDF5" stroke="{INK}" stroke-width="2.5"/>')
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W_}" height="{H_}" viewBox="0 0 {W_} {H_}">{"".join(parts)}</svg>'
    img = render(svg, W_, H_, 3)
    return img.crop(img.getbbox())


def main():
    objdir = os.path.join(ASSETS, 'oggetti')
    os.makedirs(objdir, exist_ok=True)
    heart_obj = None
    for i, n in enumerate(IMAGES, start=1):
        h = scene(i, n)
        if h is not None:
            heart_obj = h
    heart_sticker(*heart_obj).save(os.path.join(objdir, 'cuore.webp'), lossless=True)
    # la luna intera era già stata ricostruita da prep.py
    old = os.path.join(ASSETS, 'luna.webp')
    if os.path.exists(old):
        shutil.move(old, os.path.join(objdir, 'luna.webp'))
    for k, w in enumerate([380, 320, 260], start=1):
        cloud_sticker(w, 40 + k).save(os.path.join(objdir, f'nuvola{k}.webp'), lossless=True)
    glasses().save(os.path.join(objdir, 'occhiali.webp'), lossless=True)
    crown().save(os.path.join(objdir, 'corona.webp'), lossless=True)
    with open(os.path.join(ASSETS, 'oggetti.txt'), 'w') as f:
        f.write('# nome|x|y|davanti(1)/dietro(0)|già posato\n')
        for nm, front in [('luna', 0), ('nuvola1', 0), ('nuvola2', 0), ('nuvola3', 0), ('cuore', 0),
                          ('occhiali', 1), ('corona', 1)]:
            f.write(f'{nm}|0|0|{front}|0\n')
    # vecchi file della sola prima immagine
    for old in ['sfondo.webp', 'figura.webp', 'nuvola1.webp', 'nuvola2.webp', 'nuvola3.webp', 'occhiali.webp',
                'braccialetto.webp']:
        p = os.path.join(ASSETS, old)
        if os.path.exists(p):
            os.remove(p)


if __name__ == '__main__':
    main()
