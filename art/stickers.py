"""Adesivi stile collage: disegni vettoriali originali con bordo bianco ritagliato e ombra morbida."""
import io
import math
import os
import subprocess

from PIL import Image, ImageFilter, ImageChops
from geom import smooth, mixed, ellipse, daisy, f

LINE = '#1D1A17'
S = 'stroke="#1D1A17" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'app', 'src', 'main', 'res', 'drawable-nodpi')


def p(d, fill, extra=''):
    return f'<path d="{d}" fill="{fill}" {S} {extra}/>'


def ln(d, w=6):
    return f'<path d="{d}" fill="none" stroke="{LINE}" stroke-width="{w}" stroke-linecap="round"/>'


def star_d(cx, cy, r1, r2, n=5, rot=-90):
    pts = []
    for i in range(n * 2):
        r = r1 if i % 2 == 0 else r2
        a = math.radians(rot + i * 180 / n)
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return 'M' + ' L'.join(f'{f(x)} {f(y)}' for x, y in pts) + ' Z'


def heart_d(cx, cy, s):
    def P(x, y):
        return f'{f(cx + x * s)} {f(cy + y * s)}'
    return (f'M{P(0, -0.4)} C{P(0, -0.85)} {P(-0.95, -0.9)} {P(-0.95, -0.25)} '
            f'C{P(-0.95, 0.25)} {P(-0.35, 0.5)} {P(0, 0.85)} C{P(0.35, 0.5)} {P(0.95, 0.25)} '
            f'{P(0.95, -0.25)} C{P(0.95, -0.9)} {P(0, -0.85)} {P(0, -0.4)} Z')


STICKERS = {}


def sticker(name):
    def deco(fn):
        STICKERS[name] = fn
        return fn
    return deco


@sticker('st_margherita')
def _():
    out = [ln('M150 170 C150 210 140 250 150 290', 8)]
    out.append(p(smooth([(150, 240), (190, 215), (215, 230), (180, 255)], True, 0.8), '#7CC36A'))
    pet, cen = daisy(150, 130, 105, 14, 0)
    out += [p(d, '#FFFDF5') for d in pet]
    out.append(p(cen, '#F5C542'))
    return ''.join(out)


@sticker('st_rosa')
def _():
    out = [ln('M150 170 C155 220 145 250 150 292', 8)]
    out.append(p(smooth([(150, 230), (100, 205), (80, 225), (120, 248)], True, 0.8), '#7CC36A'))
    out.append(p(smooth([(152, 260), (200, 235), (222, 250), (182, 272)], True, 0.8), '#7CC36A'))
    out.append(p(smooth([(70, 120), (110, 50), (190, 45), (232, 110), (210, 180), (150, 200),
                         (90, 180)], True, 0.8), '#E4566F'))
    out.append(ln(smooth([(150, 95), (185, 105), (180, 140), (145, 148), (120, 125), (130, 90),
                          (170, 75), (205, 100)], False, 0.8), 5))
    out.append(ln(smooth([(95, 140), (120, 170), (170, 172), (205, 150)], False), 5))
    return ''.join(out)


@sticker('st_farfalla')
def _():
    out = []
    out.append(p(smooth([(150, 140), (90, 50), (30, 60), (40, 140), (100, 160)], True, 0.8), '#B79CF0'))
    out.append(p(smooth([(150, 140), (210, 50), (270, 60), (260, 140), (200, 160)], True, 0.8), '#B79CF0'))
    out.append(p(smooth([(150, 150), (100, 170), (70, 240), (120, 250)], True, 0.8), '#EE7F95'))
    out.append(p(smooth([(150, 150), (200, 170), (230, 240), (180, 250)], True, 0.8), '#EE7F95'))
    out.append(p(ellipse(80, 100, 16, 16), '#FFFDF5'))
    out.append(p(ellipse(220, 100, 16, 16), '#FFFDF5'))
    out.append(p(ellipse(150, 165, 12, 62), '#2E2620'))
    out.append(ln('M146 105 C135 70 120 55 105 50', 5))
    out.append(ln('M154 105 C165 70 180 55 195 50', 5))
    return ''.join(out)


@sticker('st_occhiali')
def _():
    out = [ln('M30 130 C70 112 230 112 270 130', 8)]
    out.append(p(heart_d(95, 160, 62), '#EE5D7E'))
    out.append(p(heart_d(205, 160, 62), '#EE5D7E'))
    out.append(ln('M128 140 C140 128 160 128 172 140', 7))
    out.append(f'<path d="{smooth([(70, 135), (90, 125), (98, 140)], False)}" fill="none" '
               f'stroke="#FFFFFF" stroke-width="7" stroke-linecap="round"/>')
    out.append(f'<path d="{smooth([(180, 135), (200, 125), (208, 140)], False)}" fill="none" '
               f'stroke="#FFFFFF" stroke-width="7" stroke-linecap="round"/>')
    return ''.join(out)


@sticker('st_fiocco')
def _():
    out = []
    out.append(p(smooth([(140, 160), (110, 230), (90, 280), (130, 262), (150, 170)], True, 0.7), '#F39AB0'))
    out.append(p(smooth([(160, 160), (190, 230), (215, 280), (172, 262), (150, 170)], True, 0.7), '#F39AB0'))
    out.append(p(smooth([(150, 145), (90, 80), (30, 100), (40, 190), (100, 180)], True, 0.8), '#F39AB0'))
    out.append(p(smooth([(150, 145), (210, 80), (270, 100), (260, 190), (200, 180)], True, 0.8), '#F39AB0'))
    out.append(ln('M95 115 C110 130 120 140 130 145', 5))
    out.append(ln('M205 115 C190 130 180 140 170 145', 5))
    out.append(p(ellipse(150, 150, 30, 34), '#EE7F95'))
    return ''.join(out)


@sticker('st_stella')
def _():
    return p(star_d(150, 158, 125, 55), '#F5D45A') + p(star_d(150, 162, 40, 18), '#FFFDF5')


@sticker('st_scarpe')
def _():
    def shoe(dx, dy):
        def P(x, y):
            return f'{f(x + dx)} {f(y + dy)}'
        out = p(f'M{P(205, 95)} L{P(235, 95)} L{P(232, 128)} L{P(212, 128)} Z', '#2A2320')
        out += p(f'M{P(20, 95)} C{P(15, 65)} {P(40, 45)} {P(80, 40)} L{P(130, 40)} '
                 f'C{P(150, 62)} {P(190, 64)} {P(210, 42)} C{P(232, 44)} {P(240, 70)} {P(240, 95)} Z',
                 '#2A2320')
        out += p(f'M{P(128, 44)} L{P(150, 6)} L{P(170, 10)} L{P(152, 52)} Z', '#2A2320')
        out += p(ellipse(152 + dx, 26 + dy, 8, 8), '#F5D45A')
        out += (f'<path d="M{P(40, 62)} C{P(55, 52)} {P(75, 50)} {P(95, 50)}" fill="none" '
                f'stroke="#FFFFFF" stroke-width="7" stroke-linecap="round"/>')
        out += ln(f'M{P(22, 95)} L{P(238, 95)}', 5)
        return out
    return shoe(10, 70) + shoe(40, 150)


@sticker('st_stivali')
def _():
    def boot(x, y):
        d = mixed([('l', [(x, y), (x, y + 140)]),
                   ('s', [(x, y + 140), (x - 70, y + 150), (x - 85, y + 180), (x - 60, y + 196)]),
                   ('l', [(x - 60, y + 196), (x + 60, y + 196), (x + 60, y)]),
                   ('l', [(x + 60, y), (x, y)])])
        out = p(d, '#EE7F95')
        out += p(f'M{x - 8} {y - 4} L{x + 68} {y - 4} L{x + 68} {y + 22} L{x - 8} {y + 22} Z', '#F6EDD3')
        out += p(f'M{x - 75} {y + 196} L{x + 60} {y + 196} L{x + 60} {y + 212} L{x - 72} {y + 212} Z', '#2A2320')
        out += ln(f'M{x + 30} {y + 40} L{x + 30} {y + 150}', 5)
        return out
    return boot(120, 40) + boot(220, 60)


@sticker('st_sneakers')
def _():
    def sn(x, y):
        d = mixed([('s', [(x, y), (x + 20, y - 60), (x + 80, y - 70), (x + 110, y - 30),
                          (x + 170, y - 18), (x + 190, y + 8)]),
                   ('l', [(x + 190, y + 8), (x + 190, y + 22), (x, y + 22), (x, y)])])
        out = p(d, '#FFFDF5')
        out += p(f'M{x - 2} {y + 22} L{x + 192} {y + 22} L{x + 190} {y + 40} L{x} {y + 40} Z', '#EE7F95')
        out += ln(f'M{x + 60} {y - 50} L{x + 95} {y - 30}', 5) + ln(f'M{x + 50} {y - 35} L{x + 85} {y - 15}', 5)
        out += p(star_d(x + 40, y - 5, 18, 8), '#5BB8DE')
        return out
    return sn(30, 140) + sn(80, 235)


@sticker('st_chitarra')
def _():
    out = [p(f'M150 30 L168 30 L168 150 L150 150 Z', '#2E2620')]
    out.append(p(f'M140 10 L178 10 L176 45 L142 45 Z', '#2E2620'))
    body = smooth([(160, 140), (215, 130), (240, 175), (210, 205), (250, 245), (215, 290),
                   (160, 285), (105, 290), (70, 245), (110, 205), (80, 175), (105, 130)], True, 0.8)
    out.append(p(body, '#9B7BE0'))
    out.append(p(ellipse(160, 225, 34, 22), '#F6EDD3'))
    out.append(ln('M159 50 L159 260', 3))
    out.append(p(star_d(110, 255, 18, 8), '#F5D45A'))
    return ''.join(out)


@sticker('st_vinile')
def _():
    out = [p(ellipse(150, 150, 130, 130), '#1F1B19')]
    for r in (110, 92, 74):
        out.append(f'<circle cx="150" cy="150" r="{r}" fill="none" stroke="#4A423C" stroke-width="3"/>')
    out.append(p(ellipse(150, 150, 50, 50), '#EE7F95'))
    out.append(p(ellipse(150, 150, 9, 9), '#FFFDF5'))
    out.append('<path d="M70 85 A100 100 0 0 1 120 55" fill="none" stroke="#FFFFFF" '
               'stroke-width="7" stroke-linecap="round" opacity=".8"/>')
    return ''.join(out)


@sticker('st_ciliegie')
def _():
    out = [ln('M110 200 C120 120 150 70 185 45', 7), ln('M200 210 C195 140 190 90 185 45', 7)]
    out.append(p(smooth([(185, 45), (230, 30), (260, 55), (215, 70)], True, 0.8), '#7CC36A'))
    out.append(p(ellipse(105, 220, 52, 50), '#D9374B'))
    out.append(p(ellipse(205, 228, 52, 50), '#D9374B'))
    out.append(f'<path d="{smooth([(80, 205), (92, 190)], False)}" stroke="#FFFFFF" stroke-width="8" '
               f'stroke-linecap="round"/>')
    out.append(f'<path d="{smooth([(180, 213), (192, 198)], False)}" stroke="#FFFFFF" stroke-width="8" '
               f'stroke-linecap="round"/>')
    return ''.join(out)


@sticker('st_cuore')
def _():
    return (p(heart_d(150, 150, 135), '#F28AA0') + p(heart_d(150, 150, 70), '#FFFDF5') +
            f'<path d="M70 85 C80 70 95 62 110 62" fill="none" stroke="#FFFFFF" stroke-width="8" '
            f'stroke-linecap="round"/>')


@sticker('st_luna')
def _():
    d = mixed([('s', [(170, 30), (90, 60), (60, 150), (100, 240), (190, 270), (250, 230)]),
               ('s', [(250, 230), (170, 220), (120, 150), (130, 80), (170, 30)])])
    return (p(d, '#B79CF0') + p(star_d(220, 80, 30, 13), '#F5D45A') +
            p(star_d(240, 160, 18, 8), '#FFFDF5'))


@sticker('st_cuffie')
def _():
    out = [f'<path d="M60 170 C60 60 240 60 240 170" fill="none" stroke="#1D1A17" stroke-width="34" '
           f'stroke-linecap="round"/>',
           f'<path d="M60 170 C60 60 240 60 240 170" fill="none" stroke="#5BB8DE" stroke-width="22" '
           f'stroke-linecap="round"/>']
    out.append(p(smooth([(40, 150), (85, 145), (95, 220), (50, 235), (30, 195)], True, 0.8), '#EE7F95'))
    out.append(p(smooth([(260, 150), (215, 145), (205, 220), (250, 235), (270, 195)], True, 0.8), '#EE7F95'))
    return ''.join(out)


@sticker('st_cassetta')
def _():
    out = [p('M30 70 L270 70 L270 230 L30 230 Z', '#F6EDD3')]
    out.append(p('M55 90 L245 90 L245 160 L55 160 Z', '#EE7F95'))
    out.append(p(ellipse(110, 125, 20, 20), '#FFFDF5') + p(ellipse(190, 125, 20, 20), '#FFFDF5'))
    out.append(p('M80 230 L95 190 L205 190 L220 230 Z', '#B79CF0'))
    out.append(ln('M70 105 L230 105', 4))
    return ''.join(out)


@sticker('st_tulipani')
def _():
    out = []
    for x, c, tilt in [(110, '#EE7F95', -12), (150, '#F5D45A', 0), (190, '#B79CF0', 12)]:
        out.append(ln(f'M150 280 C{150 + tilt} 220 {x} 180 {x} 120', 7))
    for x, y, c in [(110, 110, '#EE7F95'), (190, 110, '#B79CF0'), (150, 80, '#F5D45A')]:
        out.append(p(mixed([('s', [(x - 32, y - 30), (x - 30, y + 20), (x, y + 38), (x + 30, y + 20),
                                   (x + 32, y - 30)]),
                            ('l', [(x + 32, y - 30), (x + 14, y - 10), (x, y - 36), (x - 14, y - 10),
                                   (x - 32, y - 30)])]), c))
    out.append(p('M110 220 L190 220 L175 290 L125 290 Z', '#F6EDD3'))
    out.append(p(f'M110 225 L190 225 L186 242 L114 242 Z', '#5BB8DE'))
    return ''.join(out)


def render(name, body, size=300):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
           f'viewBox="0 0 300 300">{body}</svg>')
    png = subprocess.run(['rsvg-convert', '-w', str(size), '-h', str(size)], input=svg.encode(),
                         capture_output=True, check=True).stdout
    art = Image.open(io.BytesIO(png)).convert('RGBA')
    pad = 30
    canvas = Image.new('RGBA', (size + pad * 2, size + pad * 2), (0, 0, 0, 0))
    canvas.paste(art, (pad, pad), art)
    a = canvas.split()[3].point(lambda v: 255 if v > 20 else 0)
    border = a.filter(ImageFilter.MaxFilter(25)).filter(ImageFilter.GaussianBlur(1.2))
    shadow = border.filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.28))
    out = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
    sh = Image.new('RGBA', canvas.size, (40, 30, 30, 255))
    sh.putalpha(ImageChops.offset(shadow, 4, 7))
    out = Image.alpha_composite(out, sh)
    white = Image.new('RGBA', canvas.size, (255, 253, 246, 255))
    white.putalpha(border)
    out = Image.alpha_composite(out, white)
    out = Image.alpha_composite(out, canvas)
    out = out.crop(out.getbbox())
    return out


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    imgs = []
    for name, fn in STICKERS.items():
        im = render(name, fn())
        im.save(os.path.join(OUT, name + '.webp'), 'WEBP', quality=90)
        imgs.append(im)
    # foglio di anteprima
    cols = 6
    cell = 200
    sheet = Image.new('RGBA', (cols * cell, ((len(imgs) + cols - 1) // cols) * cell), (91, 184, 222, 255))
    for i, im in enumerate(imgs):
        t = im.copy()
        t.thumbnail((cell - 20, cell - 20))
        sheet.alpha_composite(t, ((i % cols) * cell + 10, (i // cols) * cell + 10))
    sheet.save(os.path.join(HERE, 'out', 'stickers_sheet.png'))
    print(len(imgs), 'adesivi')
