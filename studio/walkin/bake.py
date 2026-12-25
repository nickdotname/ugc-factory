"""Paints every surface the room needs, once, from the scan:   python studio/walkin/bake.py SCAN.jpg OUTDIR
Walls and floor: the picture laid back on them where it shows them (furniture taken out), quilted strokes everywhere else."""
import os, sys, time
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import paint as P, bedroom as R

PX = 620                                                   # pixels a metre


def strokes(img, name):
    """The largest clean piece of the picture for this stuff (3000 wide)."""
    return [img[2 * y0:2 * y1, 2 * x0:2 * x1] for x0, y0, x1, y1 in R.SRC[name]]


def tile(img, name, h, w, block, seed=1, target=None, lam=1.0):
    ps = strokes(img, name); need = block + 10; ps = [cv2.resize(p, None, fx=max(1, need / p.shape[1], need / p.shape[0]), fy=max(1, need / p.shape[1], need / p.shape[0]), interpolation=cv2.INTER_CUBIC) for p in ps]
    H = max(p.shape[0] for p in ps); src = np.zeros((H, sum(p.shape[1] for p in ps), 3), 'f4'); ok = np.zeros(src.shape[:2], bool); x = 0
    for p in ps: src[:p.shape[0], x:x + p.shape[1]] = p; ok[:p.shape[0], x:x + p.shape[1]] = True; ok[:, x] = False; x += p.shape[1]
    return P.quilt(src, h, w, block, block // 3, seed=seed, ok=ok, target=target, lam=lam)


def masks():
    """Where the picture shows furniture (and things on the walls), 1500 wide."""
    m = np.zeros((R.H, R.W), 'u1')
    for g in (R.C1, R.C2, R.TABLE, R.THINGS, R.BED, R.PILLOWS, R.TOWEL, R.WALLED, R.RIGHTED):
        for q in g: cv2.fillPoly(m, [np.int32(q[1])], 1)
    for q in ([(770, 440), (890, 420), (890, 670), (770, 600)], [(735, 420), (890, 400), (890, 460), (780, 600)], [(255, 415), (425, 405), (505, 430), (420, 465)], [(935, 400), (1330, 390), (1330, 860), (940, 890)],
              [(245, 122), (276, 58), (314, 122)], [(645, 92), (720, 34), (800, 92)], [(686, 245), (720, 245), (720, 290), (686, 290)], [(300, 340), (320, 338), (330, 440), (290, 440)]): cv2.fillPoly(m, [np.int32(q)], 1)
    return cv2.dilate(m, np.ones((9, 9), 'u1'))


def lay(img, m, pts):
    """The picture as seen on the room points pts (h, w, 3): colours, and where it really shows them."""
    z = np.maximum(pts[..., 2], .05); u = (pts[..., 0] / z * R.F + R.CX).astype('f4'); v = (R.CY - (pts[..., 1] - R.EYE) / z * R.F).astype('f4')
    c = cv2.remap(img, u * 2, v * 2, cv2.INTER_AREA if 0 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype('f4'); k = cv2.remap(m, u, v, cv2.INTER_NEAREST, borderValue=1, borderMode=cv2.BORDER_CONSTANT)
    return c, (k == 0) & (u > 2) & (u < R.W - 3) & (v > 2) & (v < R.H - 3) & (pts[..., 2] > .5)


def join(a, k, b, e=14):
    """a where k, b elsewhere, over a ragged edge that follows b's strokes."""
    d = cv2.distanceTransform(k.astype('u1'), cv2.DIST_L2, 5); n = cv2.GaussianBlur(np.random.RandomState(4).normal(0, 1, k.shape).astype('f4'), (0, 0), sigmaX=2, sigmaY=9); n /= n.std() + 1e-6
    w = np.clip((d - e * .8 - n * e * .35) / 3 + .5, 0, 1)[..., None]; return a * w + b * (1 - w)


def plain(x):
    """The strokes without the bare, worn spots of the canvas: they read as stains when they come back every hand's breadth."""
    m = np.median(x.reshape(-1, 3), 0); d = x - m; f = np.clip((np.abs(d).max(-1, keepdims=True) - 16) / 22, 0, 1); f = cv2.GaussianBlur(cv2.dilate(f.astype('f4'), np.ones((5, 5), 'u1')), (0, 0), 2)[..., None]; return m + d * (1 - .8 * f)


def grid(a, b, h):
    """Points of an upright wall from floor point a to b (x, z), h high, row 0 at the top."""
    L = np.hypot(b[0] - a[0], b[1] - a[1]); w, n = int(L * PX), int(h * PX); u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(n) + .5) / n); return np.stack([a[0] + (b[0] - a[0]) * u, h * (1 - v), a[1] + (b[1] - a[1]) * u], -1)


def wide(c, k, s=60):
    """The colour of the known part, spread outwards: what the new strokes should follow."""
    q = 8; a = cv2.resize(np.where(k[..., None], c, 0).astype('f4'), None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA); b = cv2.resize(k.astype('f4'), None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA); o = np.zeros_like(a); d = np.zeros_like(b)
    for r in (s / q, s * 3 / q, s * 9 / q): e = 10. ** -(3 * np.log10(r + 1)); o += e * cv2.GaussianBlur(a, (0, 0), r); d += e * cv2.GaussianBlur(b, (0, 0), r)
    return cv2.resize(o / (d[..., None] + 1e-9), (c.shape[1], c.shape[0]), interpolation=cv2.INTER_LINEAR)


SKIRT = (52, 50, 88)                                       # the brown line where wall meets floor
INK, LINE = (96, 52, 28), (120, 78, 46)                     # his dark blue contour (BGR), and the softer one on the door


def wall(img, m, a, b, h, src, seed, lines=()):
    p = grid(a, b, h); c, k = lay(img, m, p); q = tile(img, src, p.shape[0], p.shape[1], 66, seed, wide(c, k) if k.sum() > 9000 else None, .8)
    for pts, w, col in lines: P.stroke(q, [(x * PX, (h - y) * PX) for x, y in pts], w, col, seed + len(pts) + int(w))
    return c, k, q


def bake(scan, out):
    os.makedirs(out, exist_ok=True); img = cv2.imread(scan); assert img.shape[1] == 2 * R.W; m = masks(); t = time.time(); A = lambda n, x: cv2.imwrite(os.path.join(out, n + '.jpg'), np.clip(x, 0, 255).astype('u1'), [cv2.IMWRITE_JPEG_QUALITY, 93])
    say = lambda n: print('%-8s %4d s' % (n, time.time() - t), flush=True)
    A('scan', img)
    def foot(x, s): P.stroke(x, [(0, len(x) - 7), (x.shape[1] * .3, len(x) - 10), (x.shape[1] * .7, len(x) - 6), (x.shape[1], len(x) - 8)], 15, SKIRT, s); return x
    c, k, q = wall(img, m, R.BL, R.BR, R.CEIL, 'wall2', 11); A('back', foot(join(c, k, q), 1)); say('back')
    c, k, q = wall(img, m, R.BR, R.RP, R.CEIL, 'wall', 12); A('right', foot(join(c, k, q), 2)); say('right')
    c, k, q = wall(img, m, R.RP, (R.RP[0], -.6), R.CEIL, 'door', 13); A('right2', foot(join(c, k, q), 3)); say('right2')
    # the left wall, from the front of the room to the back corner; the door stands in it as its own piece
    z = lambda v: v + .6; jam = [([(z(R.D1 + .05), 0), (z(R.D1 + .05), R.DH + .05)], 46, (178, 214, 214)), ([(z(R.D1 + .02), 0), (z(R.D1 + .02), R.DH + .02)], 26, (112, 130, 96)), ([(z(R.D1 + .085), 0), (z(R.D1 + .085), R.DH + .07)], 15, (140, 84, 40)),
        ([(z(R.D1), 0), (z(R.D1), R.DH)], 9, INK), ([(z(R.D0 - .04), 0), (z(R.D0 - .04), R.DH + .03)], 42, (178, 214, 214)), ([(z(R.D0 - .075), 0), (z(R.D0 - .075), R.DH + .06)], 13, INK), ([(z(R.D0 - .08), R.DH + .035), (z(R.D1 + .08), R.DH + .035)], 42, (178, 214, 214)), ([(z(R.D0 - .08), R.DH + .07), (z(R.D1 + .1), R.DH + .07)], 13, INK)]
    c, k, q = wall(img, m, (R.LX, -.6), R.BL, R.CEIL, 'wall', 14, jam); A('left', foot(q, 4)); say('left')
    w = R.D1 - R.D0; i = .115; panel = lambda x0, y0, x1, y1: [([(x0, y0), (x0, y1)], 9, LINE), ([(x0, y1), (x1, y1)], 9, LINE), ([(x1, y1), (x1, y0)], 9, INK), ([(x1, y0), (x0, y0)], 9, INK), ([(x0 + .025, y0 + .03), (x0 + .025, y1 - .02)], 5, (196, 158, 120)), ([(x0 + .02, y1 - .03), (x1 - .03, y1 - .03)], 5, (196, 158, 120))]
    ln = [([(.012, 0), (.012, R.DH)], 12, INK), ([(w - .012, 0), (w - .012, R.DH)], 12, INK), ([(0, R.DH - .012), (w, R.DH - .012)], 12, INK)] + panel(i, .22, w - i, .78) + panel(i, .95, w - i, 1.94)
    c, k, q = wall(img, m, (R.LX, R.D0), (R.LX, R.D1), R.DH, 'door', 15, ln); A('door', q); say('door')
    # the floor of both rooms
    x0, x1, z0, z1 = -6.0, 2.2, -.6, 6.4; S = 520; n, w = int((z1 - z0) * S), int((x1 - x0) * S); X, Z = np.meshgrid(x0 + (np.arange(w) + .5) / S, z1 - (np.arange(n) + .5) / S); p = np.stack([X, 0 * X, Z], -1).astype('f4')
    c, k = lay(img, m, p); inside = (X > R.LX + .02); k &= inside & (Z < 3.6)
    q = tile(img, 'floor', n, w, 132, 16); A('floor', join(c, k, q, 26)); say('floor')
    A('ceil', P.recolour(tile(img, 'wall2', 900, 900, 60, 17), (196, 176, 160), .7, .6)); A('red', plain(tile(img, 'red', 1100, 1500, 84, 18))); A('cream', tile(img, 'cream', 1100, 1500, 64, 19)); say('cloth')
    for i, (n, b) in enumerate((('bed', 110), ('head', 60), ('chair', 34), ('rush', 70), ('table', 36), ('green', 60), ('lime', 80), ('dark', 18), ('wall', 70), ('door', 60), ('white', 70))): A('s_' + n, tile(img, n, 800, 800, b, 30 + i))
    A('s_rail', P.recolour(cv2.imread(os.path.join(out, 's_head.jpg')).astype('f4'), (38, 142, 172), 1.0, .9)); say('stuffs')
    w = cv2.imread(os.path.join(out, 'cream.jpg')).astype('f4'); A('pale', P.recolour(w, (196, 226, 232), .8, .55)); g = cv2.imread(os.path.join(out, 's_green.jpg')).astype('f4'); A('leaf0', P.recolour(g, (56, 118, 82), 1.0, .9)); A('leaf1', P.recolour(g, (74, 120, 60), 1.0, .8)); w = cv2.imread(os.path.join(out, 's_white.jpg')).astype('f4'); A('ceil2', P.recolour(w, (176, 206, 202), .8, .6))
    petals(img, out); say('petals')


GOLD = [((28, 176, 238), (18, 158, 232), (40, 196, 244), (22, 140, 220)), ((20, 196, 250), (60, 220, 254), (10, 150, 232), (14, 120, 206), (90, 232, 255), (36, 180, 236))]
OCHRE = [((20, 140, 206), (16, 126, 196), (24, 152, 214), (14, 110, 186)), ((22, 158, 224), (44, 186, 236), (10, 122, 196), (16, 92, 172), (70, 204, 240), (30, 146, 206))]          # the bed's
LEMON = [((52, 200, 224), (44, 186, 214), (70, 212, 232), (40, 170, 200)), ((60, 214, 236), (110, 232, 246), (36, 178, 206), (30, 146, 176), (140, 240, 250), (70, 190, 190))]       # the chairs'


def petals(img, out):
    """Three sheets of eight petals, each a few loaded strokes from its foot to its tip, over the chair's yellow; two seed heads."""
    base = cv2.imread(os.path.join(out, 's_chair.jpg')).astype('f4')
    for n, (ground, col) in enumerate((GOLD, OCHRE, LEMON)):
        r = np.random.RandomState(7 + n); sheet = []
        for k in range(8):
            a = P.recolour(base[:512, 40 * k:40 * k + 256].copy(), ground[k % 4], 1.0, 1.0)
            for j in range(26):
                x = r.uniform(14, 242); c = np.float32(col[r.randint(6)]) + r.uniform(-10, 10, 3).astype('f4'); q = r.uniform(180, 330); P.stroke(a, [(128 + (x - 128) * .55, r.uniform(430, 508)), (128 + (x - 128) * .85, 400), (x, q), (128 + (x - 128) * .85, r.uniform(8, 150))], r.uniform(9, 21), c, 50 * k + j, .85, .6)
            for j in range(4): x = r.uniform(70, 186); P.stroke(a, [(x, 511), (x + r.uniform(-14, 14), r.uniform(330, 430))], 13, np.float32(col[3]) * .72, 900 + 50 * k + j, .8, .4)
            for s in (-1, 1): P.stroke(a, [(128 + s * 126, 500), (128 + s * 123, 260), (128 + s * 121, 10)], 11, (26, 70, 104), 700 + 9 * k + s, .85, .3)
            sheet.append(a)
        cv2.imwrite(os.path.join(out, 'petal%d.jpg' % n), np.clip(np.hstack(sheet), 0, 255).astype('u1'), [cv2.IMWRITE_JPEG_QUALITY, 94])
    for n, (ring, mid) in enumerate((([(20, 46, 86), (26, 72, 132), (30, 96, 168), (52, 44, 60)], [(46, 104, 96), (38, 126, 128), (30, 80, 92)]), ([(22, 60, 104), (34, 104, 160), (24, 40, 70), (30, 80, 130)], [(20, 34, 58), (26, 50, 84), (40, 52, 70)]))):
        r = np.random.RandomState(17 + n); b = np.zeros((512, 512, 3), 'f4'); b[:] = (24, 52, 88)
        for j in range(1700):
            d = np.sqrt(r.uniform()) * 262; an = r.uniform(0, 6.283); f = d / 256; c = ring[r.randint(4)] if f > .42 else mid[r.randint(3)]
            if f > .86: c = [(24, 120, 206), (20, 96, 176)][r.randint(2)]
            x, y = 256 + d * np.cos(an), 256 + d * np.sin(an); q = an + 1.0 + r.normal(0, .3); l = r.uniform(7, 15); P.stroke(b, [(x - l * np.cos(q), y - l * np.sin(q)), (x, y), (x + l * np.cos(q), y + l * np.sin(q))], r.uniform(7, 13), np.float32(c) + r.uniform(-9, 9, 3).astype('f4'), j, 1.0, .3)
        cv2.imwrite(os.path.join(out, 'seed%d.jpg' % n), np.clip(b, 0, 255).astype('u1'), [cv2.IMWRITE_JPEG_QUALITY, 94])


if __name__ == '__main__': cv2.setNumThreads(os.cpu_count() or 2); bake(sys.argv[1], sys.argv[2])
