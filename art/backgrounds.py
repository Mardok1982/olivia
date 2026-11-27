"""Sfondi nello stile dell'illustrazione allegata: colori piatti, nuvole con contorno nero e base piatta,
gocce/petali crema e grana di carta. Più icona dell'app e texture di grana per i disegni a runtime."""
import io
import os
import random
import subprocess

import numpy as np
from PIL import Image
from geom import cloud, drop, daisy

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


def scene(bg, cloud_fill, drop_fill, seed, clouds, frame=True, daisies=0):
    r = random.Random(seed)
    body = [f'<rect width="{W}" height="{H}" fill="{bg}"/>']
    for x, y, w in clouds:
        body.append(f'<path d="{cloud(x, y, w, w * 0.42)}" fill="{cloud_fill}" stroke="{LINE}" '
                    f'stroke-width="6" stroke-linejoin="round"/>')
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
    scene('#5BB8DE', '#DCEBEA', '#F6EDD3', 3, sky_clouds).save(os.path.join(out, 'bg_cielo.webp'), quality=88)
    pink_clouds = [(-60, 380, 460), (660, 300, 440), (500, 1000, 520), (-80, 1500, 480), (620, 1960, 460)]
    scene('#EE7F95', '#F6EDD3', '#FFFDF5', 7, pink_clouds, daisies=3).save(os.path.join(out, 'bg_rosa.webp'), quality=88)
    cream_clouds = [(-80, 300, 440), (700, 420, 400), (-40, 1900, 420), (660, 2100, 440)]
    scene('#F6EDD3', '#BFE3F2', '#EE7F95', 11, cream_clouds).save(os.path.join(out, 'bg_crema.webp'), quality=88)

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
