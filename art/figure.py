"""Illustrazione originale della ragazza (stile linea nera piatta) divisa in zone da colorare.

Scrive:
  ../app/src/main/assets/figure.txt   zone e linee lette dall'app
  out/figure_color.svg / figure_blank.svg  anteprime
Formato figure.txt (una riga per elemento, in ordine di disegno):
  R|id|bucket|d      zona da colorare (bucket 0 rosa, 1 azzurro, 2 marrone, 3 pesca)
  F|#hex|d           zona già colorata (crema, nuvole, margherita...)
  N|#[aa]hex|d       come F ma senza contorno (labbra, guance)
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
OFF = [0, 0]


def off(d):
    if OFF == [0, 0]:
        return d
    out, k = [], 0
    for tok in d.split():
        head = tok[0] if tok[0].isalpha() else ''
        num = tok[1:] if head else tok
        if num:
            v = float(num) + OFF[k % 2]
            k += 1
            num = f'{v:.1f}'.rstrip('0').rstrip('.')
        out.append(head + num)
    return ' '.join(out)


def R(id_, b, d):
    items.append(('R', id_, b, off(d)))


def F(col, d):
    items.append(('F', col, off(d)))


def N(col, d):
    items.append(('N', col, off(d)))


def L(w, d):
    items.append(('L', w, off(d)))


# ------------------------------------------------------------------ cielo
R('cielo', 1, f'M0 0 L{W} 0 L{W} {H} L0 {H} Z')

# nuvole (a strati, base piatta) lontane dalla figura
F(CLOUD, cloud(-70, 250, 400, 170))
F(CLOUD, cloud(40, 330, 300, 110))
F(CLOUD, cloud(700, 640, 340, 140))
F(CLOUD, cloud(60, 960, 280, 110))
F(CLOUD, cloud(760, 1120, 300, 120))
F(CLOUD, cloud(-50, 1210, 240, 90))

# petali crema che volano
for x, y, s, r in [(900, 120, 18, 40), (880, 520, 16, 120), (330, 1080, 14, 200), (700, 960, 15, 300),
                   (150, 560, 13, 80), (330, 150, 12, 250), (900, 900, 15, 20), (640, 1200, 12, 160),
                   (250, 720, 12, 60)]:
    F(CREAM, drop(x, y, s, r))

# ------------------------------------------------------------------ capelli lunghi mossi dal vento (dietro)
OFF[:] = [0, 20]
hair_back = [(600, 140), (700, 150), (800, 170), (890, 185), (945, 200), (962, 214), (950, 228),
             (890, 232), (820, 240), (795, 255), (830, 275), (900, 302), (940, 330), (950, 347), (932, 357),
             (880, 350), (820, 337), (795, 352), (812, 392), (830, 440), (834, 488), (822, 505), (806, 500),
             (786, 462), (755, 425), (735, 430), (736, 482), (722, 540), (708, 558), (692, 552), (684, 502),
             (664, 466), (642, 500), (624, 545), (610, 553), (598, 540), (603, 480), (600, 420), (582, 330),
             (570, 230)]
R('capelli_dietro', 2, smooth(hair_back, True, 0.85))
for pts in [[(640, 160), (740, 176), (840, 196), (920, 208)],
            [(660, 215), (760, 250), (860, 300), (925, 338)],
            [(670, 280), (750, 330), (800, 400), (818, 480)],
            [(650, 330), (690, 400), (712, 470), (712, 530)],
            [(630, 390), (640, 460), (622, 525)]]:
    L(3.5, smooth(pts, False))
OFF[:] = [0, 0]

# ------------------------------------------------------------------ braccio dietro
R('manica_dietro', 0, smooth([(612, 404), (640, 438), (650, 520), (660, 598), (632, 606), (626, 520),
                              (616, 452)], True, 0.8))
F(CREAM, smooth([(628, 598), (662, 592), (666, 622), (632, 628)], True, 0.3))
R('mano_dietro', 3, smooth([(633, 627), (663, 622), (668, 648), (657, 670), (640, 666), (632, 647)],
                           True, 0.8))

# ------------------------------------------------------------------ gambe lunghe
R('gamba_dietro', 3, smooth([(540, 712), (548, 800), (550, 895), (546, 960), (556, 1080), (578, 1080),
                             (586, 960), (578, 895), (588, 800), (602, 712)], True, 0.7))
R('gamba_davanti', 3, smooth([(462, 712), (458, 800), (466, 900), (458, 975), (476, 1095), (500, 1095),
                              (508, 990), (506, 905), (520, 800), (532, 712)], True, 0.7))
L(3, smooth([(470, 905), (486, 912), (500, 906)], False))
L(3, smooth([(553, 897), (566, 903), (577, 898)], False))
# calzettoni crema con piedini
F(CREAM, smooth([(549, 1000), (585, 998), (580, 1050), (578, 1094), (582, 1120), (572, 1138), (530, 1141),
                 (512, 1135), (517, 1122), (540, 1112), (556, 1094), (553, 1050)], True, 0.6))
L(3, smooth([(550, 1016), (584, 1014)], False))
F(CREAM, smooth([(461, 1010), (507, 1008), (502, 1060), (501, 1106), (504, 1132), (494, 1152), (448, 1156),
                 (428, 1149), (433, 1135), (458, 1124), (477, 1106), (474, 1060)], True, 0.6))
L(3, smooth([(462, 1026), (506, 1024)], False))

# ------------------------------------------------------------------ gonna crema a balze
skirt = [(452, 650), (640, 650), (650, 690), (664, 735), (640, 748), (616, 736), (592, 750), (566, 737),
         (540, 752), (514, 738), (488, 752), (462, 739), (440, 748), (444, 700)]
F(CREAM, smooth(skirt, True, 0.55))
L(3, smooth([(470, 690), (474, 735)], False))
L(3, smooth([(530, 692), (532, 740)], False))
L(3, smooth([(592, 690), (598, 738)], False))

# ------------------------------------------------------------------ collo
R('collo', 3, smooth([(476, 340), (536, 334), (548, 395), (478, 400)], True, 0.35))

# ------------------------------------------------------------------ giacca rosa oversize
jacket = [(450, 398), (500, 392), (560, 388), (612, 402), (628, 450), (632, 530), (640, 620), (642, 666),
          (590, 673), (540, 676), (490, 673), (452, 667), (446, 590), (444, 500), (440, 440)]
R('giacca', 0, smooth(jacket, True, 0.7))
F(CREAM, smooth([(480, 392), (512, 384), (546, 391), (528, 430), (510, 450), (492, 428)], True, 0.5))
L(3.5, smooth([(511, 388), (510, 446)], False))
L(3.5, smooth([(492, 428), (506, 490), (520, 548)], False))
L(3.5, smooth([(528, 430), (526, 490), (520, 548)], False))
L(3.5, smooth([(520, 548), (522, 666)], False))
F(CREAM, ellipse(532, 575, 7, 7))
L(3.5, smooth([(565, 600), (612, 596)], False))
L(3, smooth([(580, 440), (600, 520), (608, 600)], False))

# ------------------------------------------------------------------ viso di profilo (mento leggermente alzato)
OFF[:] = [0, 20]
face = [(540, 160), (512, 152), (480, 163), (463, 185), (457, 210), (456, 222), (461, 232), (458, 242),
        (452, 251), (445, 262), (439, 270), (441, 277), (450, 280), (452, 285), (446, 289), (447, 293),
        (452, 296), (448, 300), (450, 305), (457, 311), (455, 320), (462, 331), (488, 338), (515, 334),
        (535, 320), (553, 300), (562, 260), (558, 200)]
R('viso', 3, smooth(face, True, 0.6))
# guancia rosata
N('#88EE7F95', ellipse(494, 292, 17, 10))
# occhio di profilo con ciglia
F(LINE, smooth([(463, 238), (474, 233), (483, 236), (476, 242)], True, 0.5))
L(3.5, smooth([(460, 236), (472, 230), (486, 233)], False))
L(3, smooth([(484, 233), (492, 228)], False))
L(3, smooth([(481, 230), (487, 224)], False))
L(4, smooth([(461, 219), (476, 213), (493, 215)], False))
# labbra rosse
N('#D2452C', smooth([(451, 285), (446, 289), (447, 293), (451, 296), (448, 300), (450, 305), (456, 309),
                     (459, 302), (460, 291)], True, 0.5))
L(2.5, smooth([(452, 296), (461, 295)], False))
# narice e orecchio
L(2.5, smooth([(448, 274), (455, 276)], False))
L(3.5, smooth([(522, 262), (533, 256), (540, 270), (536, 288), (526, 294)], False))
L(2.5, smooth([(528, 268), (532, 278)], False))
F('#F5D45A', ellipse(526, 303, 5, 5))

# ------------------------------------------------------------------ capelli sulla testa
hair_head = [(462, 182), (478, 150), (520, 128), (575, 126), (625, 148), (655, 194), (665, 260), (660, 330),
             (652, 400), (634, 452), (606, 430), (588, 380), (568, 334), (554, 300), (546, 262), (545, 220),
             (535, 185), (505, 168), (478, 178)]
R('capelli_testa', 2, smooth(hair_head, True, 0.75))
L(3.5, smooth([(500, 150), (560, 160), (605, 210), (625, 290), (632, 380)], False))
L(3.5, smooth([(560, 140), (615, 175), (640, 250), (645, 330)], False))
L(3, smooth([(530, 172), (575, 205), (590, 260)], False))
# fermaglio a stella
F('#F5D45A', smooth([(602, 152), (609, 166), (625, 168), (613, 177), (617, 193), (602, 184), (587, 193),
                     (591, 177), (579, 168), (595, 166)], True, 0.1))
OFF[:] = [0, 0]

# ------------------------------------------------------------------ braccio davanti
R('manica_davanti', 0, smooth([(452, 400), (478, 422), (485, 480), (478, 560), (472, 622), (426, 628),
                               (426, 560), (430, 480), (437, 428)], True, 0.75))
L(3, smooth([(448, 470), (452, 540), (448, 600)], False))
F(CREAM, smooth([(423, 618), (475, 613), (479, 646), (425, 651)], True, 0.3))
F(LINE, ellipse(466, 632, 4.5, 4.5))
R('mano_davanti', 3, smooth([(430, 650), (472, 646), (477, 672), (470, 700), (455, 712), (438, 707),
                             (428, 684)], True, 0.75))
L(2.5, smooth([(438, 684), (461, 682)], False))
L(2.5, smooth([(441, 697), (459, 696)], False))
L(2.5, smooth([(473, 659), (466, 677)], False))

# ------------------------------------------------------------------ margherita
L(5, smooth([(452, 710), (444, 760), (420, 800)], False))
F('#7CC36A', smooth([(440, 765), (412, 748), (398, 760), (424, 776)], True, 0.8))
petals, center = daisy(414, 830, 46, 13, 10)
for p in petals:
    F('#FFFDF5', p)
F('#F5C542', center)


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
            elif it[0] in ('F', 'N'):
                col, op = it[1], 1
                if len(col) == 9:
                    op, col = int(col[1:3], 16) / 255, '#' + col[3:]
                sw = 0 if (it[1] == LINE or op < 1 or it[0] == 'N') else 5
                body.append(f'<path d="{it[2]}" fill="{col}" fill-opacity="{op:.2f}" stroke="{LINE}" '
                            f'stroke-width="{sw}" stroke-linejoin="round"/>')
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
