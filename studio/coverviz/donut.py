"""The donut: every programmer's first ASCII animation (a torus turned into letters), iced, lit, dusted with sprinkles, and
eaten: a bite goes on the first beat of every bar, crumbs fall, and on the last bar it is whole again. Our own code and
picture; the idea of a spinning ASCII torus is an old one everybody writes for themselves. The panel shows the code under
the rule. Built 2026-12-21, see horizon.py for why.
"""
FILE = 'donut.py'
TITLE, ARTIST, YEAR = 'Donut', '', ''
PALETTE = dict(accent=(255, 110, 180), hud=(236, 226, 236))
CELL = (9, 16); GRID = (60, 120)
INK = 1.05
# ---
# the donut every programmer writes. this one gets eaten
import numpy as np
from ink import blank, ramp, mix

DOUGH, CRUMB, ICING = (226, 150, 70), (255, 222, 150), (255, 84, 164)
SWEETS = np.array([(255, 240, 90), (90, 230, 255), (255, 255, 255),
                   (120, 255, 140), (255, 150, 50)], np.float32)
R1, R2 = 1.0, 2.0                 # the ring's thickness, its radius
SUN = np.array([-.45, .62, -.64])


def setup(s):
    global S, P, N, C, bites, crumbs
    S = s
    # the ring: a circle swept round a circle, as points
    v, w = np.meshgrid(np.linspace(0, 2 * np.pi, 330, False),
                       np.linspace(0, 2 * np.pi, 900, False))
    N = np.stack([np.cos(v) * np.cos(w), np.sin(v),
                  np.cos(v) * np.sin(w)], -1).reshape(-1, 3)
    mid = np.stack([np.cos(w), 0 * w, np.sin(w)], -1).reshape(-1, 3)
    P = mid * R2 + N * R1
    v, w = v.ravel(), w.ravel()
    # icing to a wavy edge, and three hundred sprinkles pushed in it
    edge = .12 + .13 * np.sin(5 * w) + .09 * np.sin(11 * w + 1)
    iced = np.sin(v) > edge
    C = np.where(iced[:, None], ICING, DOUGH).astype(np.float32)
    r = np.random.default_rng(s.seed)
    for k in range(300):
        a, b = r.uniform(.5, 2.64), r.uniform(0, 6.283)
        lean = r.uniform(0, 3.14)
        dv, dw = v - a, (w - b + 3.1416) % 6.2832 - 3.1416
        dw = dw * (R2 + np.cos(a))
        along = dv * np.cos(lean) + dw * np.sin(lean)
        off = dv * np.sin(lean) - dw * np.cos(lean)
        hit = iced & (np.abs(along) < .13) & (np.abs(off) < .04)
        C[hit] = SWEETS[k % 5]
    # the mouth stays where it is, the donut turns into it: a bite
    # every two beats, three teeth each, until it is all gone
    bites, last = [], np.ceil(s.beat[-1])
    for when in np.arange(np.ceil(s.beat[0]) + 1, last - 1, 2):
        a = -.95 - way(when)
        for tooth in (-.27, 0, .27):
            at = np.array([np.cos(a + tooth), 0, np.sin(a + tooth)])
            bites.append((when, at * (R2 + .1), 1.3))
    crumbs = r.normal(0, 1, (60, 3))


def way(b):
    # how far it has turned by beat b: once round in the clip
    return 6.28 * (b - S.beat[0]) / (S.beat[-1] - S.beat[0])


def bitten(p, b):
    # which points of p are inside a bite taken before beat b
    out = np.zeros(len(p), bool)
    for when, c, size in bites:
        if when <= b:
            out |= ((p - c) ** 2).sum(1) < size * size
    return out


def draw(i):
    b, t = S.beat[i], i / S.fps
    gone = bitten(P, b)
    pts, nrm, tint = [P[~gone]], [N[~gone]], [C[~gone]]
    # inside a bite you see the crumb: the bite's own ball, seen
    # from within, wherever that ball is inside the ring
    ball = N[::9]
    for when, c, size in bites:
        if when <= b:
            q = c + ball * size
            out = np.hypot(q[:, 0], q[:, 2]) - R2
            ring = np.hypot(out, q[:, 1]) < R1
            ring &= ~bitten(c + ball * size * 1.02, b)
            pts.append(q[ring]); nrm.append(-ball[ring])
            tint.append(np.tile(np.float32(CRUMB), (ring.sum(), 1)))
    p, n, c = map(np.concatenate, (pts, nrm, tint))
    # tip it towards us, turn it, nod it on the beat
    turn, tip = way(b), .92 + .16 * np.sin(.9 * t) - .07 * S.pulse[i]
    ca, sa = np.cos(turn), np.sin(turn)
    cb, sb = np.cos(tip), np.sin(tip)
    spin = np.array([[ca, 0, -sa], [0, 1, 0], [sa, 0, ca]])
    spin = np.array([[1, 0, 0], [0, cb, sb], [0, -sb, cb]]) @ spin
    p, n = p @ spin.T, n @ spin.T
    z = p[:, 2] + 7.7 - .25 * S.pulse[i]
    col_ = (60 + 1.02 * 1080 / 9 * p[:, 0] / z).astype(int)
    row_ = (34 - 1.02 * 1080 / 16 * p[:, 1] / z).astype(int)
    see = (col_ >= 0) & (col_ < S.C) & (row_ >= 0) & (row_ < S.R)
    k = np.nonzero(see)[0]
    k = k[np.argsort(-z[k])]                   # far points first
    # sun, sky and a hard shine on the icing
    light = np.clip(n[k] @ SUN, 0, 1)
    shine = np.clip(n[k] @ (SUN + (0, 0, -1)) / 1.81, 0, 1) ** 26
    glow = .30 + .22 * np.clip(n[k, 1], 0, 1) + .74 * light
    glow = np.where(c[k, 2] == CRUMB[2], .55 + .45 * glow, glow)
    ch, col = blank(S.R, S.C)
    bright = np.clip(.2 + glow * .8, 0, 1)
    ch[row_[k], col_[k]] = ramp(bright, '.:-=+*%#@')
    hue = np.clip(c[k] * glow[:, None], 0, 255)
    col[row_[k], col_[k]] = mix(hue, np.full_like(hue, 255), shine * .8)
    # crumbs fly from the mouth after every bite
    f = min([(b - when) for when, _, _ in bites if when <= b] or [9])
    if f < 1.6:
        x = 84 + 5 * crumbs[:, 0] + 15 * crumbs[:, 2] * f
        y = 44 + 3 * crumbs[:, 1] - 9 * f + 14 * f * f
        ok = (x > 0) & (x < S.C) & (y > 0) & (y < S.R)
        ch[y[ok].astype(int), x[ok].astype(int)] = '*'
        col[y[ok].astype(int), x[ok].astype(int)] = CRUMB
    return ch, col
