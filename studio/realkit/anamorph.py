"""One solid, two outlines: the geometry behind `mirrorshape` (studio/mirrorshape_video.py). Pure numpy.

The principle (an ambiguous cylinder): a camera looking down at a block on a table sees its top edge along one set of rays, a mirror
standing behind the block shows the same edge along another. A top edge that is a bent curve in space can lie on both sets at once and
so look like two different flat shapes. The shapes here are our own and the solids are solved here from two outlines:

  the camera is at C = (0, -D cos e, D sin e + h); the mirror stands at y = m, so its picture is what a camera at C' = (0, 2m + D cos e, ..) sees
  a flat shape lying at height h, seen from C or C', is a cone of rays; rays from C to (x, a, h) and from C' to (x, b, h) lie in one plane
  (both cameras have the same height and x = 0), so they always cross: that crossing is a point of the solid's top edge.

So any two outlines work that share their width and that every line x = const cuts once (an upper and a lower boundary). Each chain
pairs the near side of one with the far side of the other, as the mirror turns front to back. The top is ruled across at constant x."""
import math
import numpy as np

E, D, M, HGT = math.radians(43), 48.0, 1.7, .85       # the camera's height angle and distance, the mirror behind the block, the flat shape's height (block half-width = 1)


# ---- outlines: (lower, upper), each a list of (x, y) with x from -1 to 1, never going back; a repeated x is a step
def _arc(f, n=121):
    x = -np.cos(np.linspace(0, math.pi, n)); return [(float(a), float(f(a))) for a in x]


def circle(): return _arc(lambda x: -math.sqrt(max(0, 1 - x * x))), _arc(lambda x: math.sqrt(max(0, 1 - x * x)))
def square(s=.94): return [(-1, -s), (1, -s)], [(-1, s), (1, s)]


def heart():
    up = _arc(lambda x: .30 + .62 * math.sqrt(max(0, 1 - (2 * abs(x) - 1) ** 2)) ** .92 - .0 * x, 241)
    def lo(x):
        a = abs(x); return -1.12 + 1.42 * (a ** 1.32 * .80 + .20 * (1 - math.sqrt(max(0, 1 - a ** 4))))
    return _arc(lo, 241), up


def _soft(line, by=.045, n=241):
    """The boundary with its corners rounded over, as a carved thing has them."""
    x = np.linspace(-1, 1, n); y = np.interp(x, *np.array(line).T); k = np.exp(-.5 * (np.arange(-60, 61) * (2 / (n - 1)) / by) ** 2); p = np.pad(y, 60, 'reflect', reflect_type='odd')
    return list(zip(x.tolist(), np.convolve(p, k / k.sum(), 'valid').tolist()))


def star(r=.60, turn=0.0):
    """Five points, plump (the inner corners at `r` of the outer): fat enough that no upright line cuts a side twice."""
    p = [(math.sin(k * math.pi / 5) * (1 if k % 2 == 0 else r), math.cos(k * math.pi / 5) * (1 if k % 2 == 0 else r)) for k in range(10)]      # 0 the top point, clockwise
    w = p[2][0]; q = [(x / w, y / w * .98) for x, y in p]
    up = [q[8], q[9], q[0], q[1], q[2]]; lo = [q[8], q[7], q[6], q[5], q[4], q[3], q[2]]
    fix = lambda c: [(max(c[k][0], max(a for a, _ in c[:k + 1])), c[k][1]) for k in range(len(c))]
    return _soft(fix(lo)), _soft(fix(up))


def house():
    lo = [(-1, .02), (-.80, .02), (-.80, -.98), (.80, -.98), (.80, .02), (1, .02)]
    return lo, [(-1, .14), (0, 1.0), (1, .14)]


T_ = .40                                                                   # a letter's stroke
def letter_h(t=T_): return [(-1, -.98), (-1 + t, -.98), (-1 + t, -.20), (1 - t, -.20), (1 - t, -.98), (1, -.98)], [(-1, .98), (-1 + t, .98), (-1 + t, .20), (1 - t, .20), (1 - t, .98), (1, .98)]
def letter_y(t=T_): return [(-1, .80), (-t * .56, -.20), (-t * .56, -.98), (t * .56, -.98), (t * .56, -.20), (1, .80)], [(-1, .98), (-1 + t * 1.25, .98), (0, .26), (1 - t * 1.25, .98), (1, .98)]
def letter_w(t=T_): return [(-1, .55), (-.74, -.98), (-.34, -.98), (0, -.16), (.34, -.98), (.74, -.98), (1, .55)], [(-1, .98), (-1 + t, .98), (-.50, -.10), (-.17, .58), (.17, .58), (.50, -.10), (1 - t, .98), (1, .98)]


def letter_u(t=T_):
    r = 1.0; k = 1 - t
    lo = _arc(lambda x: -.98 + .98 * (1 - math.sqrt(max(0, 1 - abs(x) ** 2.4))))
    up = [(-1, .98), (-k, .98)] + [(x * k, -.12 - .46 * math.sqrt(max(0, 1 - x * x))) for x in np.linspace(-1, 1, 41)] + [(k, .98), (1, .98)]
    return lo, up


SHAPES = {'circle': circle, 'square': square, 'heart': heart, 'star': star, 'house': house, 'H': letter_h, 'U': letter_u, 'W': letter_w, 'Y': letter_y}
# per pair, a list of blocks side by side: (what the camera sees, what the mirror shows)
PAIRS = {'round': [('circle', 'square')], 'love': [('heart', 'star')], 'home': [('house', 'heart')], 'word': [('H', 'W'), ('U', 'H'), ('H', 'Y')], 'coins': [('circle', 'square')] * 3}


def sides(line, x):
    """The height of a boundary just left and just right of each x."""
    px = np.array([p[0] for p in line], float); py = np.array([p[1] for p in line], float); L, R = np.empty(len(x)), np.empty(len(x))
    for k, v in enumerate(x):
        i = np.searchsorted(px, v - 1e-9); j = np.searchsorted(px, v + 1e-9, 'right') - 1        # the first and last points at this x, if any
        if i <= j: L[k], R[k] = py[i], py[j]
        else: L[k] = R[k] = np.interp(v, px, py)
        if v <= px[0] + 1e-9: L[k] = R[k]
        if v >= px[-1] - 1e-9: R[k] = L[k]
    return L, R


def cross(x, a, b, e=E, d=D, m=M, h=HGT):
    """Where the camera's ray to (x, a, h) meets the mirror camera's ray to (x, b, h) (the mirror's far side is +y there, b measured upwards in its picture)."""
    cy, cz = d * math.cos(e), d * math.sin(e); y1, y2 = -cy, 2 * m + cy          # both cameras: height h + cz, x = 0
    # points on them after a share s of the way down: (x s, y1 + (a - y1) s, h + cz (1 - s)); the same height means the same s
    b = -b; s = (y2 - y1) / ((a - y1) - (b - y2)); return np.stack([x * s, y1 + (a - y1) * s, h + cz * (1 - s)], -1)


def solid(first, second, n=220, at=0.0, size=1.0):
    """(near edge, far edge) of the top as (K, 3) arrays at matching x: the solid is the ruled top and the walls down to the table.
    A block `size` big standing `at` to the side is solved for its own place, and given about its own foot."""
    (al, au), (bl, bu) = SHAPES[first](), SHAPES[second]()
    x = np.unique(np.round(np.concatenate([-np.cos(np.linspace(0, math.pi, n))] + [[p[0] for p in c] for c in (al, au, bl, bu)]), 6))
    S = [sides(c, x) for c in (al, au, bl, bu)]; X, V = [], []
    for k in range(len(x)):
        l, r = [s[0][k] for s in S], [s[1][k] for s in S]; X.append(x[k]); V.append(l)
        if max(abs(p - q) for p, q in zip(l, r)) > 1e-9: X.append(x[k]); V.append(r)
    X = np.array(X); V = np.array(V)
    X = X * size + at; V = V * size; off = np.array([at, 0, 0]); h = HGT * size
    return cross(X, V[:, 0], V[:, 3], h=h) - off, cross(X, V[:, 1], V[:, 2], h=h) - off                 # near: the camera's lower edge is the mirror's upper one


def seen(P, turned=False, mirror=False, at=0.0, size=1.0, e=E, d=D, m=M):
    """Where points of the solid seem to lie on the flat plane z = h: from the camera, or in the mirror (then y is upwards in the picture)."""
    P = np.asarray(P, float) * ([-1, -1, 1] if turned else [1, 1, 1]) + [at, 0, 0]; h = HGT * size; cy, cz = d * math.cos(e), d * math.sin(e)
    c = np.array([0, 2 * m + cy if mirror else -cy, h + cz]); s = cz / (c[2] - P[..., 2]); q = c + (P - c) * s[..., None]
    return np.stack([q[..., 0] - at, -q[..., 1] if mirror else q[..., 1]], -1) / size


def outline(near, far): return np.concatenate([near, far[::-1]])


def flat(name):
    lo, up = SHAPES[name](); return np.array(list(lo) + list(up)[::-1], float)


def overlap(p, q, px=220, box=1.35):
    """Intersection over union of two filled outlines."""
    import cv2
    m = []
    for a in (p, q):
        g = np.zeros((int(2 * box * px),) * 2, np.uint8); cv2.fillPoly(g, [np.round((np.asarray(a) + box) * px * 16).astype(np.int32)], 1, cv2.LINE_8, 4); m.append(g > 0)
    return float((m[0] & m[1]).sum() / (m[0] | m[1]).sum())


def check(first, second, at=0.0, size=1.0):
    """How well the solid's outline is each shape, 0..1: from the camera, in the mirror, and both again after half a turn."""
    t = outline(*solid(first, second, at=at, size=size)); see = lambda **k: seen(t, at=at, size=size, **k); f, s = flat(first), flat(second); mir = lambda a: a * [-1, 1]
    return dict(camera=overlap(see(), f), mirror=overlap(see(mirror=True), s),
                turned_camera=overlap(see(turned=True), mir(s)), turned_mirror=overlap(see(turned=True, mirror=True), mir(f)))


def row(pair):
    """Where the blocks of a pair stand: [(first, second, x, size)]."""
    b = PAIRS[pair]; k = len(b)
    if k == 1: return [(*b[0], 0.0, 1.0)]
    size = .49; return [(p, q, (j - (k - 1) / 2) * 2.42 * size, size) for j, (p, q) in enumerate(b)]
