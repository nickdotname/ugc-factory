"""Who and what stands in the windows: Dylan, a mouse, a fish, dice, cards, cookies."""
import math
import numpy as np
from .kit import *

BROWN = (96, 44, 14)

def eye(g, x, y, r, look=(0, 0), lid=0., iris=(110, 60, 20)):
    g.pane(ell(x, y, r, r * (1.12 - lid)), CREAM, None, 7, 3, .02); a, b = x + look[0] * r * .42, y + look[1] * r * .42
    g.paint(ell(a, b, r * .56, r * .56 * (1 - lid * .5)), 0, .95, iris, True, True); g.paint(ell(a, b, r * .33, r * .33 * (1 - lid * .4)), 0, 1, (8, 5, 5), True, True); g.paint(ell(a - r * .18, b - r * .2, r * .13), 0, 1, (255, 255, 250), True, True)

def hand(g, x, y, rot=0., s=1., col=SKIN, spread=1.):
    with g.at(x, y, rot, s):
        for i in range(4): a = math.radians(-90 + (i - 1.5) * 21 * spread); g.pane(limb([(0, 0), (46 * math.cos(a), 46 * math.sin(a)), (74 * math.cos(a), 74 * math.sin(a))], 24, 20), col, None, 6, i)
        g.pane(limb([(0, 8), (34, 2), (54, -18)], 24, 20), col, None, 6, 9); g.pane(ell(0, 4, 36, 34), col, None, 6, 7)

def arm(g, a, b, c, rot=0., w=74, s=1., col=JACKET, skin=SKIN, spread=1.):
    """Sleeve from shoulder a over elbow b to wrist c, woolly cuff, hand."""
    g.pane(limb([a, b, c], w, w * .74), col, 62, 9, 11); hand(g, c[0], c[1], rot, s, skin, spread); r = math.radians(rot)
    for i in (-1, 0, 1): g.pane(ell(c[0] - math.sin(r) * 20 * s * -1 + i * 22 * s * math.cos(r), c[1] + math.cos(r) * 26 * s + i * 22 * s * math.sin(r), 20 * s), CREAM, None, 6, i)

def mouth(g, kind, o=0., y=96):
    """o 0..1: how open it is, singing."""
    if kind == 'sad': g.paint(smooth([(-46, y + 14), (0, y - 10 - 12 * o), (46, y + 14)], 8, False), 11, 1)
    elif kind == 'flat': g.paint([(-44, y), (44, y - 6)], 11, 1)
    if kind in ('sad', 'flat') and o < .12: return
    w, h = dict(sad=(40, 50), flat=(44, 46), grin=(74, 58), yell=(76, 120), chew=(34, 24), huge=(118, 190)).get(kind, (50, 60)); h = max(10, h * (.25 + .75 * o)); m = smooth([(-w, y - h * .22), (0, y - h * .42), (w, y - h * .22), (w * .72, y + h * .5), (0, y + h * .72), (-w * .72, y + h * .5)], 7)
    g.pane(m, (96, 8, 22), None, 9, 4, .05)
    if h > 26: g.pane(smooth([(-w * .5, y + h * .42), (0, y + h * .2), (w * .5, y + h * .42), (0, y + h * .66)], 6), ROSE, None, 5, 5); g.pane([(-w * .74, y - h * .26), (0, y - h * .38), (w * .74, y - h * .26), (w * .6, y - h * .08), (-w * .6, y - h * .08)], CREAM, None, 5, 6, .03)

def curls(g, t, front=False, col=HAIR, amp=1.):
    n = 15; R = [(math.pi * 1.0 + math.pi * i / (n - 1) * 1.0, 1.) for i in range(n)]
    if not front:
        for i in range(13): a = math.pi * (.86 + 1.28 * i / 12); r = 208 + 14 * math.sin(i * 2.3); b = 5 * amp * math.sin(t * 7 + i * 1.3); X, Y = (r + b) * math.cos(a) * .98, -52 + (r * .92 + b) * math.sin(a); q = 62 + 9 * math.sin(i * 1.7); g.pane(ell(X, Y, q), mix(col, BROWN, .55 * h1(i, 3)), None, 9, i, .3); g.spiral(X, Y, q * .7, 1.6, i + t * .6 * amp)
        for i in range(8): a = math.pi * (.98 + 1.04 * i / 7); X, Y = 142 * math.cos(a), -76 + 118 * math.sin(a); g.pane(ell(X, Y, 58), mix(col, GOLD, .28 * h1(i, 8)), None, 9, i + 20, .3); g.spiral(X, Y, 40, 1.6, -i - t * .5)
    else:
        for i in range(6): X = -122 + i * 49; Y = -112 - 26 * math.sin(math.pi * i / 5) + 4 * amp * math.sin(t * 6 + i * 2); g.pane(ell(X, Y, 41 + 5 * (i % 2)), mix(col, GOLD, .34 * h1(i, 4)), None, 8, i + 40, .3); g.spiral(X, Y, 29, 1.5, i * 2 + t * .8)

def face_pts(): return smooth([(-128, -90), (0, -132), (128, -90), (140, 0), (118, 96), (62, 168), (0, 190), (-62, 168), (-118, 96), (-140, 0)], 6)

def head(g, t, kind='flat', o=0., look=(0, 0), brow=0., lid=0., skin=SKIN, fill=None, mouse=0., cheeks=0., visor=0.):
    """Dylan's head, chin at y 190, about 520 across the hair. fill: (colour, 0..1) climbs the face from the chin. mouse 0..1 grows ears, nose, whiskers."""
    if mouse > 0:
        for d in (-1, 1):
            with g.at(d * 186, -210, d * 14 + 7 * math.sin(t * 13 + d), back(mouse, 3)): g.pane(ell(0, 0, 118), (150, 116, 104), 90, 11, 5); g.pane(ell(0, 10, 74), ROSE, None, 7, 6)
    curls(g, t)
    for d in (-1, 1): g.pane(ell(d * 146, 14, 28, 40), skin, None, 8, 2)
    f = face_pts() * (1 + .16 * cheeks, 1); g.pane(f, skin, None, 10, 8, .04)
    if fill and fill[1] > 0:
        y = 195 - 340 * fill[1]; q = f.copy(); m = q[:, 1] < y; q[m, 1] = y + 7 * np.sin(q[m, 0] * .05 + t * 14); g.pane(q, fill[0], None, 7, 9, .05)
    for d in (-1, 1): g.lead([(d * 62, 26), (d * 100, 60), (d * 136 * (1 + .16 * cheeks), 58)], 5); g.lead([(d * 40, 134), (d * 62, 168)], 5); g.paint(ell(d * 88, 78, 26 + 16 * cheeks, 20 + 14 * cheeks), 0, .3, (226, 40, 60), True, True)
    g.lead([(-34, -128), (-20, -84), (20, -84), (34, -128)], 5)
    for d in (-1, 1): eye(g, d * 58, -14, 38, look, lid); g.pane(limb([(d * 98, -66 + brow * 8), (d * 58, -80 - abs(brow) * 3), (d * 22, -64 - brow * 20)], 17, 24), BROWN, None, 5, 5)
    mouth(g, kind, o)
    if mouse > .3:
        for d in (-1, 1):
            for k in (-1, 0, 1): g.lead(smooth([(d * 40, 48 + k * 9), (d * 130, 36 + k * 26), (d * 232 * mouse, 34 + k * 52 + 9 * math.sin(t * 20 + k))], 6, False), 7)
        g.pane(ell(0, 40, 34 * mouse, 27 * mouse), ROSE, None, 8, 8); g.pane(rect(-24, 84, 0, 84 + 50 * mouse), CREAM, None, 6, 1, .02); g.pane(rect(0, 84, 24, 84 + 50 * mouse), CREAM, None, 6, 2, .02)
    else: g.lead(smooth([(6, -6), (24, 34), (4, 46), (-12, 40)], 6, False), 8)
    curls(g, t, True)
    if visor > 0: g.pane(smooth([(-168, -106), (0, -146), (168, -106), (196, -40), (0, -72), (-196, -40)], 6), (20, 190, 84), 80, 10, 4)

def torso(g, t, y=170, col=JACKET, wide=1., bottom=760):
    """Neck, shirt, jacket, woolly collar; head's own coordinates."""
    g.pane(rect(-46, 150, 46, 260), mix(SKIN, BROWN, .25), None, 9, 3)
    g.pane(smooth([(-70, 236), (70, 236), (330 * wide, 330), (370 * wide, 480), (372 * wide, bottom), (-372 * wide, bottom), (-370 * wide, 480), (-330 * wide, 330)], 6), col, 104, 11, 21, .3)
    g.pane([(-74, 240), (74, 240), (96, bottom), (-96, bottom)], TURQ, 84, 9, 22, .25)
    for d in (-1, 1):
        for i in range(8): X = d * (92 + 8 * math.sin(i) + i * 5); Y = 232 + i * 62; g.pane(ell(X, Y + 3 * math.sin(t * 6 + i), 40, 38), CREAM, None, 8, i, .08); g.spiral(X, Y, 24, 1.2, i * 1.3, 3)

def body(g, t, run=0., skin=SKIN):
    """Small and whole, side on, pushing towards the left. The head is put on by the caller."""
    for k, c in ((0, (30, 50, 120)), (1, (44, 72, 160))): a = run + k * math.pi; x, y = 60 * math.cos(a), -34 * max(0, math.sin(a)); g.pane(limb([(20, 170), (30 + x * .7, 250 + y * .4), (44 + x, 338 + y)], 62, 46), c, 60, 8, 3 + k); g.pane(smooth([(20 + x, 326 + y), (50 + x, 316 + y), (74 + x, 340 + y), (70 + x, 362 + y), (-22 + x, 362 + y)], 5), RUBY, None, 8, 4)
    g.pane(smooth([(-54, -20), (40, -30), (82, 60), (70, 190), (-30, 196), (-66, 90)], 6), JACKET, 62, 9, 5, .3)

def card(g, w, suit, col, seed=1, pale=CREAM):
    h = w * 1.42; g.pane(rect(-w / 2, -h / 2, w / 2, h / 2), pale, w * .5, 9, seed, .07); r = w * .27
    if suit == 0: p = smooth([(0, r * 1.05), (-r, -r * .05), (-r * .62, -r * .8), (0, -r * .36), (r * .62, -r * .8), (r, -r * .05)], 6)
    elif suit == 1: p = np.array([(0, -r * 1.2), (r * .82, 0), (0, r * 1.2), (-r * .82, 0)])
    elif suit == 2: p = np.concatenate([ell(-r * .25, r * .7, r * .5, r * .38, 20, -.3)]); g.pane(limb([(r * .16, r * .66), (r * .16, -r * .2), (r * .16, -r)], r * .16), col, None, 5, 2); g.pane(smooth([(r * .1, -r * 1.05), (r * .8, -r * .4), (r * .66, r * .1), (r * .5, -r * .3), (r * .1, -r * .6)], 5), col, None, 5, 3)
    else: p = smooth([(0, -r * 1.05), (r, r * .2), (r * .55, r * .75), (r * .1, r * .45), (r * .3, r * 1.1), (-r * .3, r * 1.1), (-r * .1, r * .45), (-r * .55, r * .75), (-r, r * .2)], 5)
    g.pane(p, col, r * 1.2, 7, seed + 4)

def die(g, cx, cy, s, R, col, eyes=None, depth=3.2):
    """A glass die turned by the matrix R; the far faces show through."""
    F = [((0, 0, 1), (1, 0, 0), (0, 1, 0), 1), ((0, 0, -1), (-1, 0, 0), (0, 1, 0), 6), ((1, 0, 0), (0, 0, -1), (0, 1, 0), 3), ((-1, 0, 0), (0, 0, 1), (0, 1, 0), 4), ((0, 1, 0), (1, 0, 0), (0, 0, -1), 2), ((0, -1, 0), (1, 0, 0), (0, 0, 1), 5)]
    D = {1: [(0, 0)], 2: [(-.45, -.45), (.45, .45)], 3: [(-.5, -.5), (0, 0), (.5, .5)], 4: [(-.45, -.45), (.45, -.45), (-.45, .45), (.45, .45)], 5: [(-.5, -.5), (.5, -.5), (0, 0), (-.5, .5), (.5, .5)], 6: [(-.45, -.55), (-.45, 0), (-.45, .55), (.45, -.55), (.45, 0), (.45, .55)]}
    def P(v): v = R @ np.asarray(v, float); k = depth / (depth - v[2]); return cx + v[0] * s * k, cy + v[1] * s * k
    o = sorted(((R @ np.array(f[0], float))[2], i) for i, f in enumerate(F))
    for z, i in o:
        if z < .06: continue
        n, u, v, k = [np.array(q, float) if j < 3 else q for j, q in enumerate(F[i])]; f = lambda a, b: P(n + u * a + v * b); q = [f(a, b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; sh = .62 + .5 * z; g.pane(q, tuple(min(255, c * sh) for c in col), s * .62, 13, 30 + i, .2)
        for a, b in D[k]:
            r = .36 if k == 1 else .21; e = np.array([f(a + r * math.cos(w), b + r * math.sin(w)) for w in np.linspace(0, TAU, 20, endpoint=False)]); g.pane(e, CREAM, None, 9, 3, .03)
            if k == 1 and eyes: m = e.mean(0); lk, big = eyes; rr = np.linalg.norm(e - m, axis=1).mean(); g.paint(ell(m[0] + lk[0] * rr * .4, m[1] + lk[1] * rr * .4, rr * .24 * big, rr * .62), 0, 1, (6, 4, 6), True, True)

def rotm(a, b, c):
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]]) @ np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]]) @ np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])

def cookie(g, x, y, r, rot=0., bites=(), seed=1, chips=9):
    a = np.linspace(0, TAU, 72, endpoint=False); p = np.stack([r * np.cos(a), r * np.sin(a)], 1) * (1 + .015 * np.sin(a * 9))[:, None]
    for (bx, by, br) in bites:                                    # a bite pushes the rim in, scalloped
        d = p - (bx * r, by * r); l = np.linalg.norm(d, axis=1); m = l < br * r; v = p[m]; n = np.linalg.norm(v, axis=1)[:, None] + 1e-6; dr = v / n; B = np.array([bx * r, by * r]); q = (dr * B).sum(1); w = q - np.sqrt(np.maximum(0, q * q - (B @ B) + (br * r) ** 2)); p[m] = dr * np.maximum(w, r * .04)[:, None] * (1 + .05 * np.sin(np.arctan2(dr[:, 1], dr[:, 0]) * 30))[:, None]
    small = r < 130
    with g.at(x, y, rot):
        g.pane(p, lambda X, Y, k: mix((226, 138, 48), (176, 90, 26), h1(k[0], k[1], seed)), max(36, r * .36) if r > 130 else None, 12 if r > 130 else 9, seed, .2)
        for i in range(chips):
            q = r * (.0 if i == 0 else .42 if i < 5 else .74); b = i * 2.4 + seed * (i > 0); X, Y = q * math.cos(b), q * math.sin(b)
            if any(math.hypot(X - bx * r, Y - by * r) < br * r + r * .1 for bx, by, br in bites): continue
            g.pane(smooth([(X - r * .1, Y + r * .06), (X, Y - r * .11), (X + r * .11, Y + r * .04), (X + r * .02, Y + r * .11)], 5), (52, 18, 8), None, 3 if small else 7, i, .1)

def mouse(g, t, look=(0, 0), col=(156, 124, 116), o=0., curl=True):
    """A real one, head and paws; Dylan's hair."""
    g.pane(smooth([(-190, 420), (-150, 190), (0, 120), (150, 190), (190, 420)], 6), col, 96, 10, 5)
    for d in (-1, 1):
        with g.at(d * 150, -130, d * 10 + 8 * math.sin(t * 12 + d)): g.pane(ell(0, 0, 112), col, 90, 10, 5 + d); g.pane(ell(0, 8, 70), ROSE, None, 7, 6)
    g.pane(smooth([(-142, -60), (0, -122), (142, -60), (128, 66), (52, 158), (0, 178), (-52, 158), (-128, 66)], 6), col, 100, 10, 9, .15)
    for d in (-1, 1):
        eye(g, d * 66, -4, 42, look)
        for k in (-1, 0, 1): g.lead(smooth([(d * 40, 98 + k * 8), (d * 130, 84 + k * 24), (d * 220, 80 + k * 46 + 10 * math.sin(t * 22 + k + d))], 6, False), 7)
    g.pane(rect(-22, 140, 0, 194), CREAM, None, 6, 1, .02); g.pane(rect(0, 140, 22, 194), CREAM, None, 6, 2, .02); g.pane(ell(0, 92, 38, 30), ROSE, None, 8, 8)
    if curl:
        for i in range(5): X = -76 + i * 38; Y = -112 - 22 * math.sin(math.pi * i / 4); g.pane(ell(X, Y, 34), mix(HAIR, GOLD, .3 * (i % 2)), None, 7, i + 40, .3); g.spiral(X, Y, 24, 1.5, i + t)

def fish(g, t, L=420, o=0., col=(255, 104, 52)):
    """A whole salmon, nose to the right, swimming."""
    x = np.linspace(-1, 1, 26); wv = lambda q: 34 * np.sin(t * 13 - q * 2.6) * (1 - q) * .8; th = np.maximum(.02, np.sqrt(np.clip(1 - np.abs((x - .12) / 1.14) ** 2.3, 0, 1))) * .4; th[:4] = np.linspace(.09, th[4], 4)
    ta = -L * .96; w0 = wv(-1.); g.pane(smooth([(ta, w0 - 30), (ta - 170, w0 - 150 + 50 * math.sin(t * 13 + 3.6)), (ta - 100, w0 + 20 * math.sin(t * 13 + 3.6)), (ta - 170, w0 + 150 + 50 * math.sin(t * 13 + 3.6)), (ta, w0 + 30)], 6), RUBY, 74, 10, 3)
    g.pane(smooth([(-90, -L * .36 + wv(-.2)), (-40, -L * .6 + wv(-.1)), (90, -L * .52), (110, -L * .36)], 6), RUBY, 60, 9, 4); g.pane(smooth([(-30, L * .3), (-90, L * .56), (30, L * .5), (90, L * .34)], 6), RUBY, 60, 9, 5)
    p = np.concatenate([np.stack([x * L, wv(x) - th * L], 1), np.stack([x * L, wv(x) + th * L * .92], 1)[::-1]]); g.pane(p, lambda X, Y, k: mix(col, (255, 190, 170), clamp(.5 + Y / 260) * .9 + .1 * h1(*k)), 74, 12, 9, .2, .8)
    for i in range(5): X = -L * .55 + i * L * .2; g.paint(smooth([(X - 26, -L * .22), (X + 14, 0), (X - 26, L * .24)], 6, False), 10, .5, (255, 236, 214))
    g.lead(smooth([(L * .42, -L * .3), (L * .33, 0), (L * .44, L * .28)], 8, False), 10); eye(g, L * .62, -L * .1, 40, (.5, 0), 0, (20, 20, 60)); a = L * (.05 + .30 * o); y = L * .04
    g.pane([(L * .66, y), (L * 1.01, y - a * .62), (L * 1.07, y - a * .30), (L * 1.05, y + a * .62), (L * .93, y + a * .92)], (96, 8, 22), None, 13, 4)
    for d, e in ((-1, .62), (1, .92)):
        for k in (.62, .82): X = lerp(L * .66, L * (1.01 if d < 0 else .93), k); Y = y + d * a * e * k; g.pane([(X - 15, Y), (X + 17, Y + d * 4), (X, Y - d * a * .30)], CREAM, None, 5, 3, .02)
    g.pane(smooth([(L * .2, L * .06), (L * .02, L * .26 + 24 * math.sin(t * 11)), (L * .1, L * .02)], 6), GOLD, None, 9, 7)

RUNNER = dict(body=np.concatenate([[(930, 560)], smooth([(860, 470), (740, 390), (560, 330), (380, 350), (250, 440), (215, 560), (300, 640), (560, 665), (800, 640)], 5, False)]), ear=ell(690, 370, 92, 100, 24), tail=limb([(240, 560), (130, 520), (20, 420)], 40, 14), a=limb([(700, 620), (720, 700), (770, 745)], 52, 34), b=limb([(360, 610), (330, 700), (380, 745)], 62, 36))
def runner(g):
    """A mouse from the side, off with the cookie: the pieces that run along the floor."""
    for k in ('tail', 'a', 'b'): g.pane(RUNNER[k], ROSE, None, 16, 4)
    g.pane(RUNNER['body'], (190, 150, 142), 150, 20, 8, .25); g.pane(RUNNER['ear'], ROSE, None, 20, 3); g.pane(ell(820, 500, 26), (10, 6, 8), None, 4, 2); g.paint(ell(812, 492, 9), 0, 1, (255, 255, 255), True, True); g.pane(ell(918, 556, 24), RUBY, None, 8, 3)
