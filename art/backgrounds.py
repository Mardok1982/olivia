"""Sfondi nello stile dell'illustrazione allegata: colori piatti, nuvole con contorno nero e base piatta,
gocce/petali crema e grana di carta. Più icona dell'app e texture di grana per i disegni a runtime."""
import io
import os
import random
import subprocess

import numpy as np
from PIL import Image
from geom import drop, daisy

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, '..', 'app', 'src', 'main', 'res')
W, H = 1080, 2160
LINE = '#1D1A17'


def grain(img, amount=16, seed=1):
    rng = np.random.default_rng(seed)
    a = np.asarray(img.convert('RGB')).astype(np.int16)
    n = rng.normal(0, amount, a.shape[:2]).astype(np.int16)[..., None]
    speck = (rng.random(a.shape[:2]) > 0.9985)[..., None] * -40
    return Image.fromarray(np.clip(a + n + speck, 0, 255).astype(np.uint8))


def svg_to_img(svg, w, h):
    png = subprocess.run(['rsvg-convert', '-w', str(w), '-h', str(h)], input=svg.encode(),
                         capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png)).convert('RGBA')


def puffy(x, y, w, fill, seed, lw=6):
    """Nuvola tonda: gobbe circolari sopra e base morbida con le estremità arrotondate.
    (x, y) = angolo sinistro della base. Contorno nero solo sul bordo esterno."""
    r = random.Random(seed)
    bh = w * 0.2                       # altezza della base
    shapes = [f'<rect x="{x}" y="{y - bh}" width="{w}" height="{bh}" rx="{bh / 2}"/>']
    n = 3 if w < 380 else 4
    for i in range(n):
        t = (i + 0.5) / n
        cx = x + w * (0.12 + 0.76 * t)
        big = 0.55 + 0.45 * (1 - abs(t - 0.5) * 2) ** 0.7
        rad = w * 0.17 * big * r.uniform(0.9, 1.1)
        shapes.append(f'<circle cx="{cx:.0f}" cy="{y - bh * 0.75:.0f}" r="{rad:.0f}"/>')
    shapes.append(f'<circle cx="{x + w * 0.42:.0f}" cy="{y - bh - w * 0.11:.0f}" r="{w * 0.15:.0f}"/>')
    g = ''.join(shapes)
    inner = (f'<path d="M{x + w * 0.62:.0f} {y - bh * 0.95:.0f} Q{x + w * 0.7:.0f} {y - bh * 1.6:.0f} '
             f'{x + w * 0.8:.0f} {y - bh * 1.05:.0f}" fill="none" stroke="{LINE}" stroke-width="{lw * 0.8}" '
             f'stroke-linecap="round"/>')
    return (f'<g fill="{LINE}" stroke="{LINE}" stroke-width="{lw * 2}">{g}</g>'
            f'<g fill="{fill}">{g}</g>{inner}')


def torn(cx, cy, w, h, rot, seed, fill='#C9A27A', rim='#F6EFE0'):
    """Pezzo di cartone strappato: bordi frastagliati, orlo chiaro di fibre e puntini scuri."""
    r = random.Random(seed)

    def edge(p0, p1, n, amp):
        pts = []
        for i in range(n):
            t = i / n
            x = p0[0] + (p1[0] - p0[0]) * t
            y = p0[1] + (p1[1] - p0[1]) * t
            nx, ny = -(p1[1] - p0[1]), p1[0] - p0[0]
            ln = (nx * nx + ny * ny) ** 0.5 or 1
            d = r.uniform(-amp, amp)
            pts.append((x + nx / ln * d, y + ny / ln * d))
        return pts
    c = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    outer, inner = [], []
    for i in range(4):
        a, b = c[i], c[(i + 1) % 4]
        L = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
        n = max(8, int(L / 9))
        outer += edge(a, b, n, 6)
    for (x, y) in outer:
        k = 0.965 + r.uniform(-0.012, 0.012)
        inner.append((x * k, y * k))
    P = lambda pts: 'M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in pts) + ' Z'
    dots = ''.join(f'<circle cx="{r.uniform(-w / 2.3, w / 2.3):.0f}" cy="{r.uniform(-h / 2.3, h / 2.3):.0f}" '
                   f'r="{r.uniform(1, 2.6):.1f}" fill="#7A5B3E" opacity="{r.uniform(.3, .7):.2f}"/>' for _ in range(int(w * h / 900)))
    lines = ''.join(f'<path d="M{-w / 2:.0f} {y:.0f} L{w / 2:.0f} {y:.0f}" stroke="#B48E66" stroke-width="2" opacity=".5"/>'
                    for y in [-h / 2 + h * k / 7 for k in range(1, 7)])
    return (f'<g transform="translate({cx} {cy}) rotate({rot})">'
            f'<path d="{P(outer)}" transform="translate(5 8)" fill="#1D1A17" opacity=".18"/>'
            f'<path d="{P(outer)}" fill="{rim}"/><path d="{P(inner)}" fill="{fill}"/>'
            f'<g clip-path="url(#c{seed})">{lines}{dots}</g>'
            f'<clipPath id="c{seed}"><path d="{P(inner)}"/></clipPath></g>')


def scene(bg, cloud_fill, drop_fill, seed, clouds, frame=True, daisies=0, scraps=()):
    r = random.Random(seed)
    body = [f'<rect width="{W}" height="{H}" fill="{bg}"/>']
    for i, sc in enumerate(scraps):
        body.append(torn(*sc, seed=seed * 100 + i))
    for i, (x, y, w) in enumerate(clouds):
        body.append(puffy(x, y, w, cloud_fill, seed * 10 + i))
    for _ in range(14):
        body.append(f'<path d="{drop(r.uniform(40, W - 40), r.uniform(40, H - 40), r.uniform(14, 24), r.uniform(0, 360))}" '
                    f'fill="{drop_fill}" stroke="{LINE}" stroke-width="5"/>')
    for i in range(daisies):
        pet, cen = daisy(r.uniform(80, W - 80), r.uniform(200, H - 200), r.uniform(38, 60), 12, r.uniform(0, 30))
        for d in pet:
            body.append(f'<path d="{d}" fill="#FFFDF5" stroke="{LINE}" stroke-width="5"/>')
        body.append(f'<path d="{cen}" fill="#F5C542" stroke="{LINE}" stroke-width="5"/>')
    if frame:
        body.append(f'<rect x="18" y="18" width="{W - 36}" height="{H - 36}" fill="none" '
                    f'stroke="{LINE}" stroke-width="7"/>')
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{"".join(body)}</svg>'
    return grain(svg_to_img(svg, W, H))


def main():
    out = os.path.join(RES, 'drawable-nodpi')
    os.makedirs(out, exist_ok=True)
    sky_clouds = [(-80, 330, 520), (60, 430, 360), (640, 230, 480), (720, 820, 420), (-60, 1150, 380),
                  (560, 1500, 520), (40, 1860, 400), (700, 2080, 360)]
    scene('#5BB8DE', '#DCEBEA', '#F6EDD3', 3, sky_clouds,
          scraps=[(900, 150, 380, 170, -12), (120, 1320, 420, 190, 9), (980, 1820, 300, 150, -20)]).save(os.path.join(out, 'bg_cielo.webp'), quality=88)
    pink_clouds = [(-60, 380, 460), (660, 300, 440), (500, 1000, 520), (-80, 1500, 480), (620, 1960, 460)]
    scene('#EE7F95', '#F6EDD3', '#FFFDF5', 7, pink_clouds, daisies=3,
          scraps=[(140, 160, 400, 170, 10), (960, 1200, 360, 170, -14), (200, 2000, 380, 160, 6)]).save(os.path.join(out, 'bg_rosa.webp'), quality=88)
    cream_clouds = [(-80, 300, 440), (700, 420, 400), (-40, 1900, 420), (660, 2100, 440)]
    scene('#F6EDD3', '#BFE3F2', '#EE7F95', 11, cream_clouds,
          scraps=[(980, 120, 360, 150, 14), (90, 1050, 300, 140, -10), (1000, 1600, 320, 150, 8)]).save(os.path.join(out, 'bg_crema.webp'), quality=88)

    # striscia di cartone strappato da mettere dietro il titolo del menu
    strip = f'<svg xmlns="http://www.w3.org/2000/svg" width="700" height="260" viewBox="-350 -130 700 260">{torn(0, 0, 640, 200, 0, 99)}</svg>'
    sim = svg_to_img(strip, 700, 260)
    a_ = np.asarray(sim).astype(np.int16)
    a_[..., :3] += np.random.default_rng(4).normal(0, 10, a_.shape[:2]).astype(np.int16)[..., None]
    Image.fromarray(np.clip(a_, 0, 255).astype(np.uint8), 'RGBA').save(os.path.join(out, 'strappo.webp'), quality=90)

    # texture di grana trasparente (sovrapposta alle illustrazioni disegnate dall'app)
    rng = np.random.default_rng(5)
    n = rng.normal(0, 1, (256, 256))
    a = np.zeros((256, 256, 4), np.uint8)
    a[..., :3] = np.where(n[..., None] > 0, 255, 0)
    a[..., 3] = np.clip(np.abs(n) * 14, 0, 60).astype(np.uint8)
    Image.fromarray(a, 'RGBA').save(os.path.join(out, 'grana.png'))

    # icona
    icon = scene('#5BB8DE', '#DCEBEA', '#F6EDD3', 2, [(-40, 260, 300), (300, 140, 260)], frame=False)
    icon = icon.crop((0, 0, 512, 512)).convert('RGBA')
    st = Image.open(os.path.join(out, 'st_margherita.webp')).convert('RGBA')
    st.thumbnail((380, 380))
    icon.alpha_composite(st, ((512 - st.width) // 2, (512 - st.height) // 2 + 10))
    for folder, size in [('mipmap-xxhdpi', 144), ('mipmap-xxxhdpi', 192), ('mipmap-xhdpi', 96),
                         ('mipmap-hdpi', 72), ('mipmap-mdpi', 48)]:
        os.makedirs(os.path.join(RES, folder), exist_ok=True)
        icon.resize((size, size), Image.LANCZOS).save(os.path.join(RES, folder, 'ic_launcher.png'))
    print('sfondi e icona pronti')


if __name__ == '__main__':
    main()
