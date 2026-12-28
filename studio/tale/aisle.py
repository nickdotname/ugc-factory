"""`aisle`: a nature film about a man in a supermarket, printed in three inks (coral, green, yellow) on cheap paper: halftone dots, overprint,
plates that never quite meet. The strange part is the print's own: at the cereal the plates come apart, and each of them is a man.
The milk is behind his head from the first picture to the last."""
import math, cv2, numpy as np
from . import kit as k
from .kit import Pen, W, H, clamp, ease, lerp, ramp, back, out

C, G, Y, P, K, O, L, M = (1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, 0), (.92, 1, .35), (.75, 0, 1), (0, .45, 1), (.35, 0, .1)      # what a shape prints: coral, green, yellow
INKS = [np.array(k.rgb(c)[::-1], 'f4') for c in ('#F0523A', '#0F7F69', '#FFC61E')]; PAPER = np.array(k.rgb('#F4EEE1')[::-1], 'f4')
FONT, SMALL = 'BarlowCondensed-Bold.ttf', 'BarlowCondensed-Medium.ttf'


def screens():
    yy, xx = np.mgrid[0:H, 0:W].astype('f4'); o = []
    for deg, cell in ((15, 11), (75, 11), (45, 11)):
        a = math.radians(deg); u, v = (xx * math.cos(a) + yy * math.sin(a)) * 2 * math.pi / cell, (-xx * math.sin(a) + yy * math.cos(a)) * 2 * math.pi / cell
        d = (np.cos(u) + np.cos(v)) / 4 + .5; r = np.sort(d[::7, ::7].ravel()); o.append(np.interp(d, r, np.linspace(0, 1, len(r))).astype('f4'))      # even steps: a tint prints as dark as it says
    return o


def print_it(cov, jit, grain=0):
    """Three coverages (H, W, 3: coral, green, yellow) -> the printed sheet."""
    img = np.broadcast_to(PAPER, (H, W, 3)).copy()
    for i in range(3):
        c = cv2.warpAffine(cov[..., i], np.float32([[1, 0, jit[i][0]], [0, 1, jit[i][1]]]), (W, H), borderMode=cv2.BORDER_REPLICATE); s = np.clip((c - 1 + print_it.s[i]) * 3.2 + .5, 0, 1); s = np.where(c > .97, 1, np.where(c < .03, 0, s))
        s = s * (.93 + .05 * np.clip(k.noise(20 + i, 3), -2, 1.4)); img *= 1 - s[..., None] * (1 - INKS[i])
    return img * k.paper(5, .022, .018)


print_it.s = None


def cov_of(p): a = p.raw().astype('f4') / 255; return a[..., [2, 1, 0]], a[..., 3:]


def carton(p, x, y, s, look=None, lid=0, r=0):
    """The milk."""
    with p.at(x, y, r, s):
        p.poly([(-34, 0), (-34, -92), (34, -92), (34, 0)]).both(P, K, 5); p.poly([(-34, -92), (-24, -122), (24, -122), (34, -92)]).both(P, K, 5); p.box(-26, -138, 52, 17).both(C, K, 5); p.box(-34, -34, 68, 16).fill(C)
        if look is None: p.text('MILK', 0, -52, 31, FONT, K)
        else:
            for q in (-13, 13): p.oval(q, -66, 9, 11 * (1 - lid) + .5).both(P, K, 4); p.oval(q + 3 * look, -65, 4, 5 * (1 - lid)).fill(K)
            p.c.move_to(-8, -46); p.c.line_to(8, -46); p.line(K, 4)


def shelf(p, y, x0, x1, seed, s=1., milk=(), dx=0.):
    """A row of goods standing on a shelf at y."""
    r = np.random.RandomState(seed); x = x0
    while x < x1:
        kind = r.randint(5); a = [C, G, Y, O, L][r.randint(5)]; b = [P, Y, C, P][r.randint(4)]; w = r.uniform(56, 92) * s; h = r.uniform(110, 180) * s; X = x + dx
        if any(q - 60 * s < x + w and x < q + 60 * s for q in milk): x += 24 * s; continue
        if kind in (0, 1): p.box(X, y - h, w, h).both(a, K, 4); p.box(X + w * .14, y - h * .75, w * .72, h * .4).fill(b); p.oval(X + w / 2, y - h * .55, w * .2).fill(K if r.rand() < .3 else a)
        elif kind == 2: h *= .62; p.box(X, y - h, w, h, 9).both(P, K, 4); p.box(X, y - h * .8, w, h * .6).fill(a); p.oval(X + w / 2, y - h * .5, w * .22).fill(b)
        elif kind == 3: p.box(X + w * .1, y - h * .66, w * .8, h * .66, 13).both(a, K, 4); p.box(X + w * .34, y - h, w * .32, h * .36, 4).both(b, K, 4); p.box(X + w * .1, y - h * .45, w * .8, h * .24).fill(P)
        else: p.poly([(X + 6, y), (X, y - h * .8), (X + w * .2, y - h * .92), (X + w * .8, y - h * .92), (X + w, y - h * .8), (X + w - 6, y)]).both(b, K, 4); p.oval(X + w / 2, y - h * .42, w * .3).fill(a)
        x += w + r.uniform(5, 14) * s
    for q in milk: carton(p, q + dx, y, 1.35 * s)
    p.box(x0 - 40, y, x1 - x0 + 80, 26 * s).both(P, K, 4); r = np.random.RandomState(seed + 1)
    for i in range(int((x1 - x0) / 170) + 1): p.box(x0 + i * 170 * s + dx + 30, y + 3, 66 * s, 20 * s).fill(Y)


def man(p, t=0., walk=None, look=(0, 0), lid=0., can=0., arm=0., col=None, hair=0, freeze=0., basket=True):
    """The adult male, 640 tall, feet at (0, 0). can: 0..1 the tin comes up before his face. col: one ink only."""
    ink = (lambda c: c) if col is None else (lambda c: tuple(v * max(.25, (sum(c) > 0) * 1.0) for v in col) if c != P else P); ln = K if col is None else col
    bob = 0 if walk is None else 10 * abs(math.sin(walk)); br = 4 * math.sin(t * 2.2) * (1 - freeze)
    for s in (-1, 1):                                    # legs
        a = 0 if walk is None else .42 * math.sin(walk) * s; x = s * 34; fx, fy = x + 190 * math.sin(a), -8 - (0 if walk is None else 26 * max(0, math.cos(walk) * s))
        p.poly([(x - 21, -230 - bob), (x + 21, -230 - bob), (fx + 17, fy), (fx - 17, fy)]).both(ink(G), ln, 5); p.soft([(fx - 22, fy + 8), (fx - 16, fy - 18), (fx + 16, fy - 18), (fx + 50, fy), (fx + 48, fy + 10)]).both(ink(K), ln, 4)
    with p.at(0, -bob):
        p.soft([(-80, -190), (-88, -330), (-74, -470), (-34, -498), (34, -498), (74, -470), (88, -330), (84, -190)], k=.7).both(ink(O), ln, 6)      # the coat
        p.c.move_to(0, -480); p.c.line_to(2, -192); p.line(ln, 4)
        for y in (-420, -350, -280): p.oval(14, y, 6).fill(ln)
        p.poly([(-34, -498), (0, -440), (34, -498)]).both(P, ln, 5)
        sw = 0 if walk is None else 16 * math.sin(walk)
        if basket:
            p.soft([(-76, -455), (-116, -360), (-104 + sw, -262)], closed=False).line(ln, 44); p.soft([(-76, -455), (-116, -360), (-104 + sw, -262)], closed=False).line(ink(O), 34); p.oval(-104 + sw, -252, 17).both(ink(M), ln, 5)
            p.c.move_to(-156 + sw, -196); p.c.curve_to(-150 + sw, -262, -60 + sw, -262, -54 + sw, -196); p.line(ln, 6); p.poly([(-170 + sw, -198), (-40 + sw, -198), (-56 + sw, -122), (-154 + sw, -122)]).both(ink(C), ln, 5)
            for q in (-138, -112, -86): p.c.move_to(q + sw, -194); p.c.line_to(q + 3 + sw, -126)
            p.line(ln, 3)
        y0 = lerp(-262, -585, ease(can)); x0 = lerp(112, 26, ease(can)) - sw * (1 - can) - 40 * arm; y0 -= 210 * arm
        def right():
            p.soft([(74, -455), (lerp(120, 134, can), lerp(-360, -470, can)), (x0 + 8, y0)], closed=False).line(ln, 44); p.soft([(74, -455), (lerp(120, 134, can), lerp(-360, -470, can)), (x0 + 8, y0)], closed=False).line(ink(O), 34)
        if can < .3: right(); p.oval(x0, y0, 17).both(ink(M), ln, 5)
        with p.at(6 * look[0], -556 + br - 4, 3 * look[0]):      # the head
            p.box(-16, 40, 32, 40).both(ink(M), ln, 5); p.soft([(-50, -20), (-42, -62), (0, -78), (42, -62), (50, -20), (44, 28), (18, 58), (-18, 58), (-44, 28)], k=.95).both(ink(M), ln, 6)
            for s in (-1, 1): p.oval(s * 53, -4, 10, 15).both(ink(M), ln, 5)
            p.soft([(-54, -16), (-56, -62), (-24, -96), (22, -100), (56, -66), (54, -16), (40, -48), (4, -58), (-34, -44)], k=.8).fill(ink(K)); 
            for i in range(3): p.c.move_to(-6 + 8 * i, -92); p.c.curve_to(-10 + 10 * i, -118, 6 + 12 * i, -126, 14 + 14 * i + 5 * math.sin(t * 3 + i), -118)
            p.line(ink(K), 5)
            for s in (-1, 1): p.oval(s * 23, -6, 20, 20 * (1 - .92 * lid)).both(P, ln, 5); p.oval(s * 23 + 9 * look[0], -6 + 8 * look[1], 8, 8 * (1 - .9 * lid)).fill(ln)
            p.c.move_to(-3, -8); p.c.line_to(3, -8); p.line(ln, 5); p.soft([(-2, 6), (9, 20), (-3, 24)], closed=False).line(ln, 5); p.c.move_to(-12, 40); p.c.line_to(14 if not freeze else 10, 40 - 3 * freeze); p.line(ln, 5)
        if can >= .3:
            with p.at(x0 - 26, y0 + 30): p.box(-54, -74, 108, 148, 12).both(P, ln, 6); p.box(-54, -46, 108, 92).fill(ink(C)); p.text('SOUP', 0, 13, 44, FONT, P if col is None else ln)
            right(); p.oval(x0 + 20, y0 + 20, 20).both(ink(M), ln, 5)


def leaf(p, x, y, r, s, c):
    with p.at(x, y, r, s): p.soft([(0, 0), (-70, -170), (-60, -380), (0, -560), (60, -380), (70, -170)], k=.9).both(c, K, 7); p.c.move_to(0, -10); p.c.line_to(0, -500); p.line(K if c != K else G, 6)


def box_face(p, x, y, w, h, i, look, lid, b):
    """A cereal box that would like to be chosen."""
    a = [C, Y, G, O, L, C, Y][i % 7]; c = [Y, C, Y, P, C, P, G][i % 7]; p.box(x - w / 2, y - h / 2, w, h).both(a, K, 6); p.poly([(x + w / 2, y - h / 2), (x + w / 2 + 16, y - h / 2 - 14), (x + w / 2 + 16, y + h / 2 - 14), (x + w / 2, y + h / 2)]).both(K, K, 4)
    cy = y + h * .04; n = [9, 0, 7, 12, 0, 5, 8][i % 7]; R = w * .33 * (1 + .05 * b)
    if n: p.poly([(x + (R if j % 2 else R * .74) * math.cos(j * math.pi / n), cy + (R if j % 2 else R * .74) * math.sin(j * math.pi / n)) for j in range(2 * n)]).both(c, K, 5)
    else: p.oval(x, cy, R, R * 1.1).both(c, K, 5)
    for s in (-1, 1): p.oval(x + s * R * .36, cy - R * .12, R * .27, R * .32 * (1 - .9 * lid)).both(P, K, 5); p.oval(x + s * R * .36 + look[0] * R * .12, cy - R * .12 + look[1] * R * .14, R * .12, R * .14 * (1 - .9 * lid)).fill(K)
    p.oval(x, cy + R * .38, R * .26, R * (.08 + .2 * b)).fill(K); p.text(['OATS', 'WOW', 'LOOPS', 'CRUNCH', 'HONEY', 'MORE', 'FLAKES'][i % 7], x, y - h * .33, h * .15, FONT, P if a in (C, G, O) else K)


def bride(p):
    """The one he marries, in the same one ink."""
    p.soft([(-60, -590), (0, -650), (60, -590), (120, -300), (150, -40), (-150, -40), (-120, -300)], k=.7).both((.12, 0, 0), C, 5)
    p.poly([(-34, -330), (34, -330), (160, 0), (-160, 0)]).both(P, C, 6); p.soft([(-52, -478), (0, -490), (52, -478), (38, -330), (-38, -330)], k=.4).both(P, C, 6)
    for s in (-1, 1): p.soft([(s * 48, -462), (s * 74, -390), (s * 12, -342)], closed=False).line(C, 26); p.soft([(s * 48, -462), (s * 74, -390), (s * 12, -342)], closed=False).line((.35, 0, 0), 16)
    p.box(-13, -520, 26, 40).fill((.35, 0, 0)); p.oval(0, -650, 30, 26).fill(C); p.oval(0, -570, 52, 60).fill(C); p.oval(0, -556, 38, 46).fill((.3, 0, 0))
    for s in (-1, 1): p.oval(s * 15, -560, 8, 10).fill(P); p.oval(s * 15 - 3, -559, 4).fill(C)
    p.soft([(-11, -532), (0, -526), (11, -532)], closed=False).line(C, 5)
    for i in range(7): p.oval(26 * math.cos(i * .9), -346 + 20 * math.sin(i * .9), 15).both((P, C)[i % 2], C, 4)


class Film:
    rate = 15

    def __init__(self, R, B, credit, seed):
        if print_it.s is None: print_it.s = screens()
        self.R, self.B, self.credit = R, B, credit; L = self.L = R.lines; c = lambda i, d=.12: L[i]['a'] - d
        self.cut = [0, c(1), c(2, .1), c(3, .2), c(4, .15), c(5, .2), c(6, .25)]; self.dur = L[6]['b'] + 1.9; self.said = R.said
        self.hit = B.near(R.said(4, 'divides') + .25) if len(B.t) else R.said(4, 'divides') + .25
        self.v = [R.said(5, 'one', i) for i in range(3)]
        self.caps = R.caps(900, FONT, 104, 2); self.caps[0] = (0,) + self.caps[0][1:]
        self.sfx = [('chirp', .5, 1), ('chirp', 2.1, .7), ('clunk', self.cut[2] + .15, .8), ('thud', R.said(2, 'freezes'), .8), ('squeak', R.said(2, 'label') - .1, .8), ('pop', self.cut[3] + .3, .7), ('whoosh', self.hit - .35, 1), ('thud', self.hit, 1), ('bell', self.v[0] + .5, 1), ('water', self.v[1] + .1, .7), ('beep', R.said(5, 'cornflakes') + .1, 1.4), ('beep', R.said(5, 'cornflakes') + .5, 1.4), ('chirp', L[6]['b'] + .5, 1)]
        self.sfx += [('beep', t, .4) for t in np.arange(self.cut[1] + .3, self.cut[2], .37)]

    def aisle(self, p, dx=0., milk=True, top=170, seed=0):
        p.ink(L, 1); p.c.paint(); p.ink((0, .18, .55)); p.c.paint()
        for j in range(5): shelf(p, 330 + j * 330, -260, W + 260, 40 + j + seed, 1.35, milk=((540 + 212, 540 - 236) if j == 1 else (770,) if j == 2 else ()) if milk else (), dx=dx)

    def alone(self, p, t, u, last=False):
        """The first shot and the last: him, seen from inside the vegetables, the milk at both ears."""
        z = 2.05 + .05 * u; b = self.B.pulse(t)
        with p.at(540, 1000, 0, 1.06 + .015 * u): p.c.translate(-540, -1000); self.aisle(p)
        look = ((0, 0), (-.9, -.2), (-.9, .3), (.2, 0), (0, 0), (.8, .5), (0, .1))[int(t * 1.3) % 7] if not last else (0, 0)
        with p.at(540, 1900, 1.2 * math.sin(t * 1.1), z): man(p, t, look=look, lid=1 if 1.7 < (t % 2.2) < .13 + 1.7 else 0)
        q = out(ramp(u + .4 if not last else 1 - .4 * u, 0, 1.)) * 190
        for i, (x, r, s, c) in enumerate(((60, -26, 1.55, G), (1010, 24, 1.6, G), (240, -14, 1.15, L), (840, 15, 1.2, L), (420, -7, .8, G), (680, 9, .78, G))): leaf(p, x + (-q if x < 540 else q) * (1.1 - abs(x - 540) / 900) , 1990 + (0 if abs(x - 540) > 400 else 60), r + 3 * math.sin(t * 1.4 + i) + 3 * b * (1 if x > 540 else -1), s, c)

    def tag(self, p, t, t0, x, y, tx, ty, s):
        """A field guide's label: a line and a word."""
        a = out(ramp(t, t0, t0 + .3))
        if a <= 0: return
        n = k.width(s, FONT, 54) + 44; p.c.move_to(x, y); p.c.line_to(lerp(x, tx, a), lerp(y, ty, a)); p.line(K, 7); p.oval(tx if a > .9 else -99, ty, 11).fill(K); p.box(x - n / 2, y - 46, n * a, 70).both(Y, K, 6)
        if a > .85: p.text(s, x, y + 8, 54, FONT, K)

    def picture(self, t):
        """(coverage, the men who are apart from it: [(coverage, alpha, (dx, dy))])"""
        c = self.cut; n = max(i for i, q in enumerate(c) if t >= q); u = t - c[n]; p = Pen(); b = self.B.pulse(t); beat = self.B.count(t)
        if n == 0:
            self.alone(p, t, u); self.tag(p, t, self.said(0, 'adult'), 215, 300, 415, 600, 'adult male'); self.tag(p, t, self.said(0, 'milk') + .1, 905, 300, 815, 470, 'milk')
        elif n == 1:                                     # forty minutes, in two seconds
            p.c.translate(540, 900); p.c.scale(1 + .03 * u, 1 + .03 * u); p.c.translate(-540, -900); self.aisle(p); p.box(-50, 1560, W + 100, 500).both((0, .15, .3), K, 6); d = c[2] - c[1]; h = u / d
            with p.at(540, 1640): man(p, 0, look=(0, 0), lid=1 if (t % .9) < .1 else 0)
            r = np.random.RandomState(5)
            for i in range(11):                          # everybody else
                x = -500 + ((h * 3.2 + i / 11) % 1) * 2100 * (1 if i % 2 else 1); x = x if i % 2 else W - x; y = 1690 + 28 * (i % 3); q = [C, G, Y][i % 3]
                for j in range(4): dd = (-1 if i % 2 else 1) * j * 62; p.box(x - 48 + dd, y - 470 - 30 * (i % 4), 96, 440, 46).fill(q, (.8, .4, .2, .1)[j]); p.oval(x + dd, y - 530 - 30 * (i % 4), 44).fill(q, (.8, .4, .2, .1)[j])
            for i in range(5): g = ramp(h, .1 * i, .1 * i + .5); leaf(p, 420 + i * 60, 1650, (-30, -12, 4, 18, 34)[i], .38 * g + .001, G)
            if h > .45: p.soft([(510, 960), (530, 930), (570, 930), (600, 950), (640, 944), (600, 975), (560, 984), (526, 980)]).both(Y, K, 6); p.oval(536, 945, 5).fill(K)      # something nests
            with p.at(800, 420): p.oval(0, 0, 150).both(P, K, 12); [p.box(-5, -138, 10, 24).fill(K) for _ in (0,)]; a = h * 40 / 60 * 2 * math.pi; p.c.move_to(0, 0); p.c.line_to(110 * math.sin(a * 1), -110 * math.cos(a)); p.line(K, 12); p.c.move_to(0, 0); p.c.line_to(70 * math.sin(1.2 + a / 12), -70 * math.cos(1.2 + a / 12)); p.line(C, 16)
            self.tag(p, t, self.said(1, 'forty') - .1, 270, 420, 270, 420, '%d minutes' % min(40, 1 + int(40 * out(h, 2))))
        elif n in (2, 3):                                # two of them
            fz, lb = self.said(2, 'freezes'), self.said(2, 'reads') + .1; can = back(ramp(t, lb, lb + .3), 1.2); far = ease(ramp(t, c[3] - .05, c[3] + .5)); other = ramp(t, self.said(2, 'someone'), self.said(2, 'someone') + .5); sh = 7 * math.sin(t * 60) * (1 - ramp(t, fz, fz + .4)) * (t >= fz)
            z = lerp(1.85, 1.12, far); p.ink((0, .16, .5)); p.c.paint()
            with p.at(540, 1000, 0, lerp(1.25, 1.0, far)): p.c.translate(-540, -1000); self.aisle(p, milk=True, dx=-60 * u * (1 - far), seed=7)
            p.box(-50, 1610, W + 100, 500).both((0, .15, .3), K, 6); pk = 0 if t < c[3] + .7 else (.24 * (beat % 2)); pk2 = 0 if t < c[3] + .7 else .24 * ((beat + 1) % 2)
            with p.at(lerp(430, 270, far) + sh, lerp(2080, 1690, far), 0, z): man(p, t, look=(.9, 0), can=can - pk, freeze=1 if t > fz else 0)
            x = lerp(1240, 880, out(other)); x = lerp(x, 810, far)
            with p.at(x, lerp(1560, 1690, far), 0, -lerp(.75, 1.12, far), lerp(.75, 1.12, far)): man(p, t + 1, look=(.9, 0), walk=t * 9 if other < 1 else None, can=max(0, back(ramp(t, c[3], c[3] + .3), 1.2)) - pk2, freeze=1 if t > fz else 0)
            if fz <= t < lb: p.oval(190, 700, 120).both(Y, K, 9); p.text('!', 190, 775, 220, FONT, K)
        elif n == 4:                                     # the cereal
            h = ramp(t, c[4], self.hit); w, hh = 236, 330; sw = ease(h); z = lerp(1.5, .92, sw); ap = ramp(t, self.hit, self.hit + .1); tw = 26 * max(0, t - self.hit)
            p.ink(K); p.c.paint()
            with p.at(540, 860, 3 * math.sin(t * .8) + tw, z + .12 * max(0, t - self.hit)):
                for i in range(-6, 7):
                    for j in range(-6, 7):
                        d = math.hypot(i, j * 1.3); wv = math.sin(d * 1.1 - t * 5) * 20 * sw; q = 1 + .10 * math.sin(d * 1.3 - t * 6) * sw
                        with p.at(i * (w + 14), j * (hh + 18) + wv, 7 * math.sin(d - t * 3) * sw, q): lx, ly = -i / (d + .5), (1.6 - j) / (d + .5); box_face(p, 0, 0, w, hh, (i * 3 + j * 5) % 7, (lx, ly), 1 if (t * 1.7 + i * .37 + j * .71) % 4 < .16 else 0, b)
            men = []; a = back(ramp(t, self.hit, self.hit + .45), 1.4) + .04 * max(0, t - self.hit - .45); q = Pen()
            with q.at(540, 1560, 0, lerp(1.35, 1.1, sw)): man(q, t, look=(0, -1) if t < self.hit else (0, .1), lid=1 if (t % 1.7) < .12 else 0)
            cv, al = cov_of(q)
            for i, (dx, dy) in enumerate(((-300, 30), (300, 30), (0, -420))): men.append((cv, al, i, (dx * a, dy * a)))
            return cov_of(p)[0], men, a > .02
        elif n == 5:                                     # what became of them
            p.ink(P); p.c.paint(); w2 = [back(ramp(t, v - .12, v + .18), .8) if i else 1. for i, v in enumerate(self.v)]; tot = sum(max(0, q) for q in w2); y = 0
            for i in range(3):
                hh = 1350 * max(0, w2[i]) / tot; y0 = y; y += hh; ink = (C, Y, G)[i]
                if hh < 8: continue
                s_ = max(hh / 640, .72)
                with p:
                    p.box(0, y0, W, hh).clip(); p.ink(tuple(v * .22 for v in ink)); p.c.paint()
                    if hh > 640: p.box(0, y0, W, hh).fill(ink, .0)
                    with p.at(540 - 540 * s_, y0 + hh - 640 * s_, 0, s_):
                        T = K
                        if i == 0:                       # a wedding, among the tins
                            for s in range(12): p.poly([(540, 700), (540 + 900 * math.cos(s * .524 + t * .4), 700 + 900 * math.sin(s * .524 + t * .4)), (540 + 900 * math.cos(s * .524 + .26 + t * .4), 700 + 900 * math.sin(s * .524 + .26 + t * .4))]).fill(C, .55)
                            with p.at(430, 655, 3 * math.sin(t * 6), .78): man(p, t, look=(.9, 0), col=C, basket=False); p.poly([(-26, -505), (0, -488), (26, -505), (26, -470), (0, -488), (-26, -470)]).fill(C)
                            with p.at(660, 655, -3 * math.sin(t * 6), .72): bride(p)
                            r = np.random.RandomState(1)
                            for x, v, z in zip(r.uniform(60, 1020, 34), r.uniform(0, 1, 34), r.uniform(160, 330, 34)): p.box(x + 20 * math.sin(t * 4 + x), (v * 700 + (t - self.v[0]) * z) % 700 - 30, 20, 14).fill(C)
                        elif i == 1:                     # Portugal
                            p.oval(760, 250, 150 + 8 * b).fill(Y); p.box(-400, 390, W + 800, 300).fill((0, 0, .6))
                            for j in range(5): p.soft([(x, 430 + j * 48 + 13 * math.sin(x * .012 + t * 3 + j)) for x in range(-400, 1500, 60)], closed=False).line(Y, 13)
                            with p.at(330, 640, -4, .86): man(p, t, look=(.8, -.4), col=(0, .28, 1), basket=False)
                            for s in (-1, 1): p.oval(330 + s * 20 + 6, 640 - 482, 19, 16).fill((.3, .8, 1))
                            p.c.move_to(560, 640); p.c.line_to(620, 210); p.line((0, .3, 1), 14); p.soft([(400, 270), (500, 120), (640, 90), (800, 170), (850, 300), (620, 215)], k=.8).both((0, .3, 1), (.2, .6, 1), 6)
                        else:                            # the cornflakes
                            p.box(-400, 470, W + 800, 180).both((0, .45, 0), G, 6); mv = (t * 260) % 90
                            for j in range(-4, 18): p.box(j * 90 - mv, 470, 8, 24).fill(G)
                            with p.at(290, 650, 0, .84): man(p, t, look=(.9, .2), col=G, basket=False)
                            x = 940 - 330 * ease(ramp(t, self.v[2], self.v[2] + 1.1)) ; p.box(x - 80, 210, 160, 262).both(P, G, 7); p.oval(x, 380, 52, 26).fill(G); p.text('CORN', x, 272, 58, FONT, G); p.text('FLAKES', x, 320, 46, FONT, G); p.box(800, 380, 250, 100, 10).both(G, G, 4); p.text('PAID', 925, 455, 74, FONT, P)
                p.box(-10, y - 6, W + 20, 12).fill(K)
        else:                                            # none of them
            a = 1 - ease(ramp(u, .1, 1.05)); with_milk = self.dur - t
            z = 2.05; q0 = 1.06
            with p.at(540, 1000, 0, q0): p.c.translate(-540, -1000); self.aisle(p)
            if t > self.L[6]['b'] + .1:                 # the milk has been watching
                e = t - self.L[6]['b'] - .1
                for x in (752, 304):
                    X = 540 + (x - 540) * q0; Y0 = 1000 + (660 - 1000) * q0; carton(p, X, Y0, 1.35 * 1.35 * q0, look=(-1 if x > 540 else 1) if e < .7 else 0, lid=1 if .7 < e < .82 else 0)
            q = Pen()
            with q.at(540, 1900, 1.2 * math.sin(t * 1.1), z): man(q, t, look=(0, .1) if u > 1.2 else (0, 0), lid=1 if (t % 2.2) < .13 else 0, walk=t * 9 if a > .02 else None)
            cv, al = cov_of(q); fg = Pen(); qq = 190 * (1 - .45 * ramp(u, 1, 3))
            for i, (x, r, s, cc) in enumerate(((60, -26, 1.55, G), (1010, 24, 1.6, G), (240, -14, 1.15, L), (840, 15, 1.2, L), (420, -7, .8, G), (680, 9, .78, G))): leaf(fg, x + (-qq if x < 540 else qq) * (1.1 - abs(x - 540) / 900), 1990 + (0 if abs(x - 540) > 400 else 60), r + 3 * math.sin(t * 1.4 + i), s, cc)
            return cov_of(p)[0], [(cv, al, i, (d[0] * a, d[1] * a)) for i, d in enumerate(((-820, 0), (820, 0), (0, 900)))], a > .02, cov_of(fg)
        return cov_of(p)[0], [], False

    def draw(self, t):
        t = min(t, self.dur - 1e-3); r = self.picture(t); cov, men = r[0].copy(), r[1]
        if men and not r[2]: cv, al, *_ = men[0]; cov = cov * (1 - al) + cv
        else:                                            # each man is one plate
            for cv, al, i, (dx, dy) in men:
                m = np.float32([[1, 0, dx], [0, 1, dy]]); a = cv2.warpAffine(al, m, (W, H)); own = np.zeros((H, W, 3), 'f4'); d = cv2.warpAffine(np.clip(cv[..., 0] * .5 + cv[..., 1] * .75, 0, 1), m, (W, H)); j = (0, 2, 1)[i]
                own[..., j] = a if j == 2 else np.where(d > .85, 1, .42 + .4 * d) * a
                if j == 2: own[..., 0] = np.where(d > .85, .8, 0) * a
                halo = cv2.resize(cv2.GaussianBlur(cv2.dilate(a[::4, ::4], np.ones((9, 9))), (0, 0), 1.2), (W, H)); cov = cov * (1 - np.maximum(halo, a)[..., None]) + own
        if len(r) > 3: cov = cov * (1 - r[3][1]) + r[3][0]
        p = Pen(); c = next((c for c in self.caps if c[0] <= t < c[1]), None)
        if c:
            for i, s in enumerate(c[3]):
                n = k.width(s, FONT, 104); y = (1490 if not self.cut[5] <= t < self.cut[6] else 1530) + i * 116 - (len(c[3]) - 1) * 58; p.box(540 - n / 2 - 26, y - 88, n + 52, 114).fill(P); p.text(s, 540, y, 104, FONT, K)
        n = k.width(self.credit, SMALL, 34); p.box(540 - n / 2 - 14, 1668, n + 28, 46).fill(P); p.text(self.credit, 540, 1702, 34, SMALL, K); cv, al = cov_of(p); cov = cov * (1 - al) + cv
        j = self.B.count(t); r = np.random.RandomState(j + 1); jit = [tuple(r.uniform(-3.5, 3.5, 2)) for _ in range(3)]
        return (np.clip(print_it(cov, jit), 0, 1) * 255).astype(np.uint8)
