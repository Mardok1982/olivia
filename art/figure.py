"""Illustrazione originale della ragazza (stile linea nera piatta) divisa in zone da colorare.

Scrive:
  ../app/src/main/assets/figure.txt   zone e linee lette dall'app
  out/figure_color.svg / figure_blank.svg  anteprime
Formato figure.txt (una riga per elemento, in ordine di disegno):
  R|id|bucket|d      zona da colorare (bucket 0 rosa, 1 azzurro, 2 marrone, 3 pesca)
  F|#hex|d           zona già colorata (crema, nuvole, margherita...)
  L|spessore|d       solo linea (dettagli)
"""
import os
from geom import smooth, mixed, ellipse, cloud, drop, daisy

W, H = 1000, 1250
BUCKETS = ['#EE7F95', '#5BB8DE', '#4A3A2E', '#F4B489']
CREAM = '#F6EDD3'
CLOUD = '#DCEBEA'
LINE = '#1D1A17'

items = []


def R(id_, b, d):
    items.append(('R', id_, b, d))


def F(col, d):
    items.append(('F', col, d))


def L(w, d):
    items.append(('L', w, d))


# ------------------------------------------------------------------ cielo
R('cielo', 1, f'M0 0 L{W} 0 L{W} {H} L0 {H} Z')

# nuvole (a strati, base piatta)
F(CLOUD, cloud(-60, 330, 420, 190))
F(CLOUD, cloud(60, 420, 300, 120))
F(CLOUD, cloud(690, 250, 360, 150))
F(CLOUD, cloud(80, 900, 260, 105))
F(CLOUD, cloud(700, 1010, 330, 130))
F(CLOUD, cloud(-40, 1160, 230, 90))

# ------------------------------------------------------------------ capelli dietro (mossi dal vento verso destra)
hair_back = [
    (520, 168), (600, 150), (680, 180), (750, 240), (830, 285), (920, 305), (975, 322),
    (930, 352), (860, 372), (915, 420), (962, 480), (980, 520), (920, 512), (850, 482),
    (872, 550), (900, 620), (900, 650), (850, 618), (780, 570), (772, 640), (750, 720),
    (720, 690), (690, 620), (640, 580), (590, 500),
]
R('capelli_dietro', 2, smooth(hair_back, True, 0.75))

# ------------------------------------------------------------------ gambe (sotto il vestito)
R('gamba_dietro', 3, smooth([(536, 820), (584, 820), (586, 900), (578, 980), (570, 1050),
                             (550, 1052), (544, 980), (536, 900)], True, 0.8))
F(CREAM, mixed([('s', [(546, 1000), (575, 1000)]), ('l', [(575, 1000), (571, 1112)]),
                ('s', [(571, 1112), (574, 1132), (556, 1146), (512, 1150), (498, 1140), (520, 1126),
                       (548, 1112)]), ('l', [(548, 1112), (546, 1000)])]))
L(4, smooth([(546, 1016), (575, 1016)], False))
R('gamba_davanti', 3, smooth([(470, 820), (526, 820), (524, 910), (512, 990), (504, 1060),
                              (480, 1062), (476, 990), (470, 910)], True, 0.8))
F(CREAM, mixed([('s', [(478, 1008), (510, 1008)]), ('l', [(510, 1008), (503, 1128)]),
                ('s', [(503, 1128), (508, 1152), (490, 1170), (430, 1174), (412, 1164), (440, 1146),
                       (476, 1128)]), ('l', [(476, 1128), (478, 1008)])]))
L(4, smooth([(478, 1024), (509, 1024)], False))

# ------------------------------------------------------------------ vestitino crema con balza
dress = [(455, 720), (640, 720), (662, 790), (680, 860), (650, 872), (620, 862), (590, 876),
         (560, 862), (530, 878), (500, 864), (470, 878), (440, 866), (442, 790)]
F(CREAM, smooth(dress, True, 0.6))
L(3.5, smooth([(452, 842), (490, 850), (540, 846), (590, 850), (650, 846)], False))

# ------------------------------------------------------------------ braccio dietro (manica)
R('manica_dietro', 0, smooth([(610, 520), (660, 560), (676, 650), (684, 740), (650, 752),
                              (630, 660), (604, 590)], True, 0.8))
F(CREAM, smooth([(648, 742), (688, 732), (694, 772), (654, 782)], True, 0.4))
R('mano_dietro', 3, smooth([(656, 778), (690, 770), (698, 806), (684, 836), (664, 830),
                            (652, 804)], True, 0.8))

# ------------------------------------------------------------------ giacca rosa (corpo)
jacket = [(470, 492), (560, 486), (624, 512), (650, 600), (664, 700), (672, 790), (620, 800),
          (560, 806), (500, 802), (440, 796), (430, 700), (434, 600), (446, 530)]
R('giacca', 0, smooth(jacket, True, 0.75))
# collo bianco della camicia
F(CREAM, smooth([(470, 492), (512, 482), (556, 486), (530, 530), (500, 556), (478, 528)], True, 0.7))
L(4, smooth([(512, 486), (505, 540)], False))
# pieghe della giacca
L(3.5, smooth([(560, 560), (590, 640), (600, 720)], False))
L(3.5, smooth([(520, 600), (540, 690), (548, 770)], False))
L(3.5, smooth([(620, 600), (636, 680)], False))

# ------------------------------------------------------------------ collo
R('collo', 3, smooth([(486, 410), (548, 404), (556, 470), (540, 500), (508, 504), (488, 478)],
                     True, 0.7))

# ------------------------------------------------------------------ viso (profilo verso sinistra)
face = [(522, 178), (474, 194), (450, 232), (444, 272), (438, 302), (424, 334), (418, 350),
        (432, 358), (428, 372), (434, 384), (430, 396), (440, 418), (462, 432), (498, 440),
        (540, 424), (574, 362), (580, 280), (560, 210)]
R('viso', 3, smooth(face, True, 0.55))
# occhio, sopracciglio, labbra, orecchio
L(4.5, smooth([(452, 284), (470, 278), (488, 282)], False))
F(LINE, ellipse(468, 291, 7, 5))
L(4, smooth([(456, 293), (468, 297), (482, 292)], False))
L(4.5, smooth([(446, 262), (470, 252), (494, 258)], False))
F('#D2452C', smooth([(429, 373), (438, 371), (444, 383), (437, 394), (430, 396), (435, 384)],
                    True, 0.6))
L(3, smooth([(432, 384), (445, 383)], False))
L(4, smooth([(520, 300), (536, 290), (548, 310), (540, 334), (526, 340)], False))
L(3, smooth([(430, 344), (436, 350)], False))

# ------------------------------------------------------------------ capelli sulla testa (sopra il viso)
hair_head = [(522, 168), (470, 186), (452, 220), (484, 210), (530, 222), (560, 260), (570, 320),
             (590, 400), (612, 470), (600, 540), (640, 530), (660, 440), (660, 330), (640, 230),
             (600, 178), (560, 162)]
R('capelli_testa', 2, smooth(hair_head, True, 0.7))
L(3.5, smooth([(548, 196), (600, 240), (620, 330), (632, 440)], False))
L(3.5, smooth([(580, 186), (630, 250), (646, 360)], False))
L(3.5, smooth([(700, 260), (790, 320), (880, 352)], False))
L(3.5, smooth([(690, 420), (760, 450), (830, 470)], False))
L(3.5, smooth([(700, 520), (750, 560)], False))

# fermaglio a stella
F('#F5D45A', smooth([(552, 216), (560, 232), (578, 234), (564, 244), (568, 262), (552, 252),
                     (536, 262), (540, 244), (526, 234), (544, 232)], True, 0.15))

# ------------------------------------------------------------------ braccio davanti (manica)
R('manica_davanti', 0, smooth([(450, 520), (480, 560), (476, 660), (470, 760), (424, 768),
                               (420, 660), (430, 570)], True, 0.8))
L(3.5, smooth([(448, 620), (452, 700)], False))
F(CREAM, smooth([(418, 756), (474, 748), (478, 792), (420, 800)], True, 0.4))
F(LINE, ellipse(462, 774, 6, 6))
R('mano_davanti', 3, smooth([(424, 796), (472, 790), (482, 826), (470, 860), (440, 866),
                             (422, 840)], True, 0.8))
L(3, smooth([(440, 830), (468, 826)], False))
L(3, smooth([(442, 846), (466, 844)], False))

# ------------------------------------------------------------------ margherita
L(6, smooth([(452, 862), (446, 910), (430, 960)], False))
petals, center = daisy(428, 990, 52, 13, 10)
for p in petals:
    F('#FFFDF5', p)
F('#F5C542', center)

# ------------------------------------------------------------------ petali crema che volano
for x, y, s, r in [(900, 140, 18, 40), (870, 640, 16, 120), (350, 1080, 14, 200),
                   (700, 900, 15, 300), (150, 600, 13, 80), (320, 210, 12, 250),
                   (860, 1150, 16, 20), (600, 1190, 12, 160)]:
    F(CREAM, drop(x, y, s, r))


# ------------------------------------------------------------------ output
def write():
    here = os.path.dirname(os.path.abspath(__file__))
    asset = os.path.join(here, '..', 'app', 'src', 'main', 'assets', 'figure.txt')
    os.makedirs(os.path.dirname(asset), exist_ok=True)
    with open(asset, 'w') as fh:
        fh.write(f'# {W} {H}\n')
        for it in items:
            fh.write('|'.join(str(x) for x in it) + '\n')
    os.makedirs(os.path.join(here, 'out'), exist_ok=True)
    for name, colored in [('figure_color', True), ('figure_blank', False)]:
        body = []
        for it in items:
            if it[0] == 'R':
                fill = BUCKETS[it[2]] if colored else '#FFFFFF'
                body.append(f'<path d="{it[3]}" fill="{fill}" stroke="{LINE}" stroke-width="5" '
                            f'stroke-linejoin="round"/>')
            elif it[0] == 'F':
                sw = 0 if it[1] == LINE else 5
                body.append(f'<path d="{it[2]}" fill="{it[1]}" stroke="{LINE}" stroke-width="{sw}" '
                            f'stroke-linejoin="round"/>')
            else:
                body.append(f'<path d="{it[2]}" fill="none" stroke="{LINE}" stroke-width="{it[1]}" '
                            f'stroke-linecap="round"/>')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
               f'viewBox="0 0 {W} {H}">{"".join(body)}'
               f'<rect x="4" y="4" width="{W-8}" height="{H-8}" fill="none" stroke="{LINE}" '
               f'stroke-width="8"/></svg>')
        with open(os.path.join(here, 'out', name + '.svg'), 'w') as fh:
            fh.write(svg)


if __name__ == '__main__':
    write()
    print(len(items), 'elementi,', sum(1 for i in items if i[0] == 'R'), 'zone')
