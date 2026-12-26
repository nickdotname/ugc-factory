"""A drawn picture made into pixel art: a dark line where something stands in front of something else, a fixed set of colours with
ordered dots between them, and the words in our own 5x7 letters (studio/mathviz/pixel.py). Works on 270 x 480; finish.py makes it 4x."""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'mathviz'))
from pixel import G
G = dict(G); G["’"] = G["'"]; G['@'] = '.###.#...##.####.#.##.####.....####'; G['_'] = '.' * 30 + '#####'
PAL = '''1a2c36 1f463f 28604a 387a50 4f9a56 74b863 a6d678 d6ee9c  141430 20224e 2c3b78 3563a8 4591c4 6fc0d8 aee6e6  2a1a44 482a6a 6c428e 9864b4 c896d6  54203a 86303f bf453f e46c46 f49a54 ffcc66 fff0a4
3a2632 5a3a38 805240 a87448 d0a062 ecce94  b84c76 e6869e ffbcc6  46466a 6a6c90 9498b4 c2c6da eceef6 fffcee'''.split()
PAL = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in PAL], np.float32); INK = (20, 16, 40)
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + .5) / 16 - .5


def lab(c):
    c = np.asarray(c, np.float32) / 255; c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); m = c @ np.array([[.4122, .2119, .0883], [.5363, .6807, .2817], [.0514, .1074, .6300]], np.float32); m = np.cbrt(m); return m @ np.array([[.2105, 1.9780, .0259], [.7936, -2.4286, .7828], [-.0041, .4506, -.8087]], np.float32)


def flatten(a, dots=.045):
    """Every pixel to its nearest colour of the set, dots deciding between two."""
    h, w = a.shape[:2]; L = lab(a); L[..., 0] += dots * np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]; P = lab(PAL); d = ((L[:, :, None] - P) ** 2 * np.array([1, 2.2, 2.2], np.float32)).sum(-1); return PAL[d.argmin(-1)]


def line(a, z, px):
    """z: how far each pixel is. Whatever is in front gets a dark edge."""
    t = .16 + 1.7 * px; e = np.zeros(z.shape, bool)
    for ax in (0, 1):
        for s in (-1, 1): e |= (np.roll(z, s, ax) - z) > t
    e[0] = e[-1] = e[:, 0] = e[:, -1] = False; e &= a.min(-1) < 170; a = a.copy(); a[e] = a[e] * .34 + np.array(INK) * .30; return a


def letters(s, k=1):
    s = s.upper(); m = np.zeros((7, max(1, len(s) * 6 - 1)), bool)
    for j, ch in enumerate(s): m[:, j * 6:j * 6 + 5] = np.array([c == '#' for c in G.get(ch, G[' '])]).reshape(7, 5)
    return np.kron(m, np.ones((k, k), bool))


def stamp(a, m, x, y, col):
    H, W = a.shape[:2]; ys, xs = np.nonzero(m); ys, xs = ys + int(y), xs + int(x); ok = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W); a[ys[ok], xs[ok]] = col


def plate(a, x0, y0, x1, y1, fill, edge, glow=None):
    """A box with its corners off, one pixel of edge; glow: a soft halo of that colour, in dots."""
    H, W = a.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]
    if glow is not None:
        d = np.hypot(np.maximum(0, np.maximum(x0 - xx, xx - x1 + 1)), np.maximum(0, np.maximum(y0 - yy, yy - y1 + 1))); k = np.clip(1 - d / 9, 0, 1) * .75; on = k > np.tile(BAYER + .5, (H // 4 + 1, W // 4 + 1))[:H, :W]; a[on] = a[on] * .45 + np.array(glow) * .55
    c = lambda q: (xx >= x0 + q) & (xx < x1 - q) & (yy >= y0 + q) & (yy < y1 - q); cut = lambda q: ~(((xx < x0 + q + 2) | (xx >= x1 - q - 2)) & ((yy < y0 + q + 2) | (yy >= y1 - q - 2)) & ((np.minimum(xx - x0 - q, x1 - q - 1 - xx) + np.minimum(yy - y0 - q, y1 - q - 1 - yy)) < 2)); a[c(0) & cut(0)] = edge; a[c(1) & cut(1)] = fill


LOOK = dict(ask=((255, 252, 238), (20, 16, 40), None, (72, 44, 106)), tag=((214, 112, 38), (255, 224, 140), (255, 176, 72), (255, 250, 232)), silver=((120, 132, 176), (236, 240, 255), (190, 204, 244), (255, 255, 255)), old=((150, 82, 44), (226, 168, 96), None, (255, 236, 200)), hole=((255, 252, 238), (20, 16, 40), None, (72, 44, 106)))
def tag(a, x, y, s, look, k=2):
    """A name plate whose bottom middle is at (x, y)."""
    f, e, g, t = LOOK[look]; m = letters(s, k); h, w = m.shape; p = 3 * k // 2 + 1; x0, y0 = int(round(x - w / 2 - p)), int(round(y - h - 2 * p)); x0 = min(x0, a.shape[1] - 8 - w - 2 * p) if look == 'ask' else x0; plate(a, x0, y0, x0 + w + 2 * p, y0 + h + 2 * p, f, e, g)
    if look in ('hole', 'ask'): [a.__setitem__((slice(y0 + h + 2 * p - 1 + j, y0 + h + 2 * p + j), slice(int(x) - 3 + j, int(x) + 4 - j)), f if j else f) for j in range(4)]
    if look == 'tag' and k > 1: stamp(a, m, x0 + p + 1, y0 + p + 1, (132, 58, 26))
    stamp(a, m, x0 + p, y0 + p, t)


WHO = [(232, 90, 110), (70, 150, 220), (240, 160, 60), (90, 180, 110), (170, 110, 210), (60, 170, 180)]
def comment(a, x, y, s, k=2, top=0):
    """Somebody's comment, the way the app shows one: a round picture of nobody, the words, a small heart. Its bottom middle is at (x, y)."""
    H, W = a.shape[:2]; m = letters(s, k); h, w = m.shape; d = h + 2; p = 2 * k + 1; tw = p + d + 2 * k + w + (0 if k == 1 else 2 * k + 9) + p; hh = h + 2 * p; x0 = int(round(min(max(4, x - tw / 2), W - 4 - tw))); y0 = max(top, int(round(y - hh - 3))); plate(a, x0, y0, x0 + tw, y0 + hh, (255, 252, 238), INK)
    for j in range(4): xx = int(min(max(x, x0 + 8), x0 + tw - 9)); yy = y0 + hh - 1 + j; 0 <= yy < H and a.__setitem__((yy, slice(max(0, xx - 3 + j), max(0, xx + 4 - j))), (255, 252, 238))
    c = WHO[sum(map(ord, s)) % len(WHO)]; yy, xx = np.mgrid[0:d, 0:d]; r = (d - 1) / 2; disc = np.hypot(yy - r, xx - r) <= r + .3; stamp(a, disc, x0 + p, y0 + p - 1, c); stamp(a, disc & ((np.hypot(yy - r * .72, xx - r) <= r * .38) | (np.hypot((yy - d) * 1.1, xx - r) <= r * .75)), x0 + p, y0 + p - 1, (255, 244, 224)); stamp(a, m, x0 + p + d + 2 * k, y0 + p, (60, 38, 92))
    if k > 1: q = np.array([[ch == '#' for ch in r_] for r_ in ('.##.##.', '#######', '#######', '.#####.', '..###..', '...#...')]); stamp(a, q, x0 + tw - p - 7, y0 + p + (h - 6) // 2, (232, 70, 96))
    return hh + 3


def cover(a, k, t, dry=()):
    """Snow: the greens go white from the top of the hills down, in dots, and flakes fall."""
    H, W = a.shape[:2]; r = np.random.default_rng(5); n = r.random((H // 5 + 2, W // 5 + 2)); n = np.kron(n, np.ones((5, 5)))[:H, :W]; n = (n + np.roll(n, 2, 0) + np.roll(n, 3, 1)) / 3 * .8 + .2 * r.random((H, W)); g = (a[..., 1] > a[..., 0] + 12) & (a[..., 1] > a[..., 2] + 6); v = a.mean(-1); yy, xx = np.mgrid[0:H, 0:W]
    for x_, y_, r_ in dry: g &= np.hypot(xx - x_, yy - y_) > r_
    on = g & (n < k * .80 + .05 * (k > 0)); a[on] = np.where((v[on] > 105)[:, None], (255, 252, 246), np.where((v[on] > 68)[:, None], (208, 214, 236), (148, 152, 190)))
    f = r.random((230, 4)); x = (f[:, 0] * W + 9 * np.sin(t * 1.6 + f[:, 2] * 9)) % W; y = (f[:, 1] * H + t * (46 + 40 * f[:, 3])) % H; z = 1 + (f[:, 3] > .55).astype(int)
    for i in range(int(230 * min(1, k * 2))): a[int(y[i]):int(y[i]) + z[i], int(x[i]):int(x[i]) + z[i]] = (255, 255, 255)


def words(a, rows, y=52, k=2):
    """The caption: rows of (text, bubble?), the first at y."""
    W = a.shape[1]
    for s, bub, *lit in rows:
        if bub: y += comment(a, W / 2, y + 7 * k + 11, s, k) + 6; continue
        kk = k
        while letters(s, kk).shape[1] > W - 26 and kk > 1: kk -= 1
        m = letters(s, kk); h, w = m.shape; x = (W - w) // 2
        if bub:
            plate(a, x - 9, y - 7, x + w + 9, y + h + 7, (255, 252, 238), INK)
            for j in range(7): a[y + h + 6 + j, x - 2:x + 8 - j] = (255, 252, 238); a[y + h + 6 + j, x + 8 - j] = INK; a[y + h + 6 + j, x - 3] = INK
            stamp(a, m, x, y, (72, 42, 106)); y += h + 18
        else:
            o = np.zeros((h + 2 * kk + 1, w + 2 * kk + 1), bool)
            for i in range(-1, 2):
                for j in range(-1, 2): q = np.zeros_like(o); q[kk + i * kk if kk + i * kk >= 0 else 0:][:h, kk + j * kk:][:, :w] |= m; o |= q
            stamp(a, o, x - kk, y - kk, INK); stamp(a, o, x - kk, y - kk + 1, INK); stamp(a, m, x, y, (255, 240, 176)); y += h + 6
            if lit:
                q = m.copy(); q[:, :len(' '.join(s.split()[:lit[0]])) * 6 * kk] = False; stamp(a, q, x, y - h - 6, (150, 158, 196))
    return a


def picture(rgb, z, px, tags=(), rows=(), snow=0, t=0, dry=()):
    """rgb and distance of one drawn frame -> its pixels. tags: (x, y, text, look, size)."""
    a = flatten(line(np.asarray(rgb, np.float32), z, px)); snow and cover(a, snow, t, dry); [comment(a, q[0], q[1], q[2], q[4], 102 if rows and not rows[0][1] else 0) if q[3] in ('comment', 'was') else tag(a, *q) for q in tags if q[3] != 'was' or 26 < q[0] < a.shape[1] - 26]; words(a, rows); return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
