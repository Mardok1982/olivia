"""Piccoli aiuti geometrici: curve morbide da liste di punti, sempre in comandi M/L/C/Z assoluti."""
import math


def _cr(pts, closed, t=0.5):
    """Catmull-Rom -> segmenti di Bezier cubiche."""
    n = len(pts)
    segs = []
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if (closed or i > 0) else pts[i]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (closed or i + 2 < n) else pts[(i + 1) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) * t / 3, p1[1] + (p2[1] - p0[1]) * t / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * t / 3, p2[1] - (p3[1] - p1[1]) * t / 3)
        segs.append((c1, c2, p2))
    return segs


def f(v):
    return f'{v:.1f}'.rstrip('0').rstrip('.')


def smooth(pts, closed=True, t=1.0):
    segs = _cr(pts, closed, t)
    d = f'M{f(pts[0][0])} {f(pts[0][1])}'
    for c1, c2, p in segs:
        d += f' C{f(c1[0])} {f(c1[1])} {f(c2[0])} {f(c2[1])} {f(p[0])} {f(p[1])}'
    if closed:
        d += ' Z'
    return d


def mixed(parts, closed=True):
    """parts: lista di ('s', [punti]) curve morbide oppure ('l', [punti]) segmenti dritti.
    I pezzi sono concatenati; l'ultimo punto di un pezzo è il primo del successivo."""
    d = ''
    first = True
    for kind, pts in parts:
        if first:
            d = f'M{f(pts[0][0])} {f(pts[0][1])}'
            first = False
        if kind == 'l':
            for p in pts[1:]:
                d += f' L{f(p[0])} {f(p[1])}'
        else:
            for c1, c2, p in _cr(pts, False, 1.0):
                d += f' C{f(c1[0])} {f(c1[1])} {f(c2[0])} {f(c2[1])} {f(p[0])} {f(p[1])}'
    if closed:
        d += ' Z'
    return d


def ellipse(cx, cy, rx, ry, rot=0):
    k = 0.5523
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)

    def tr(x, y):
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)
    p = [tr(rx, 0), tr(0, ry), tr(-rx, 0), tr(0, -ry)]
    c = [(tr(rx, ry * k), tr(rx * k, ry)), (tr(-rx * k, ry), tr(-rx, ry * k)),
         (tr(-rx, -ry * k), tr(-rx * k, -ry)), (tr(rx * k, -ry), tr(rx, -ry * k))]
    d = f'M{f(p[0][0])} {f(p[0][1])}'
    for i in range(4):
        q = p[(i + 1) % 4]
        d += (f' C{f(c[i][0][0])} {f(c[i][0][1])} {f(c[i][1][0])} {f(c[i][1][1])} '
              f'{f(q[0])} {f(q[1])}')
    return d + ' Z'


def cloud(x, y, w, h=None):
    """Nuvola stile illustrazione: gobbe tonde e base piatta. (x,y) = angolo sinistro della base."""
    h = h or w * 0.42
    pts = [(x, y), (x + w * 0.02, y - h * 0.35), (x + w * 0.16, y - h * 0.62),
           (x + w * 0.3, y - h * 0.6), (x + w * 0.42, y - h * 0.98), (x + w * 0.6, y - h * 1.0),
           (x + w * 0.72, y - h * 0.68), (x + w * 0.86, y - h * 0.7), (x + w * 0.98, y - h * 0.35),
           (x + w, y)]
    return mixed([('s', pts), ('l', [(x + w, y), (x, y)])])


def drop(x, y, s, rot=0):
    """Goccia / petalo crema."""
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    pts = [(0, -1.2), (0.55, 0.15), (0.45, 0.6), (0, 0.85), (-0.45, 0.6), (-0.55, 0.15)]
    pts = [(x + (px * ca - py * sa) * s, y + (px * sa + py * ca) * s) for px, py in pts]
    return smooth(pts, True, 0.9)


def daisy(cx, cy, r, n=12, rot=0):
    """Ritorna (petali_d, centro_d)."""
    petals = []
    for i in range(n):
        a = math.radians(rot + i * 360 / n)
        px, py = cx + math.cos(a) * r * 0.62, cy + math.sin(a) * r * 0.62
        petals.append(ellipse(px, py, r * 0.42, r * 0.17, math.degrees(a)))
    return petals, ellipse(cx, cy, r * 0.32, r * 0.32)
