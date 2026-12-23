"""`xray`: a suitcase on the airport's screen. White, amber, green and steel; everything see-through, darker where it overlaps. The scanner is a good
one: it sees the dread (under 100 ml), a summer that is still running, and who really packed. Nobody mentions the cat."""
import math, cv2, numpy as np
from . import kit as k
from .kit import Pen, W, H, clamp, ease, lerp, ramp, back, out

AMB, GRN, STL, BLK, ORG = '#EE8E2C', '#4DA66A', '#2F5F80', '#20303A', '#D8571E'
F, MONO, SMALL = 'JetBrainsMono-Bold.ttf', 'JetBrainsMono-Bold.ttf', 'Inter-Medium.otf'


class Scan:
    """A sheet things are multiplied onto: mass takes light away, edges take more."""
    def __init__(self): self.img = np.ones((H, W, 3), 'f4')
    def put(self, draw, c, a=.42, edge=6., view=None, e=.55):
        """draw(pen) leaves a path; it is filled with c at a, and its edge again at e."""
        p = Pen()
        with p:
            if view is not None: p.c.translate(540, 830); p.c.scale(view[2], view[2]); p.c.translate(-view[0], -view[1])
            draw(p); p.ink('#ffffff', a); p.c.fill_preserve() if a else None; p.ink('#ffffff', e); p.c.set_line_width(edge); p.c.stroke()
        m = p.raw()[..., 3]; ys = np.flatnonzero(m[::4].max(1)); 
        if not len(ys): return
        s = slice(ys[0] * 4, min(H, ys[-1] * 4 + 4)); self.img[s] *= 1 - (m[s].astype('f4') / 255)[..., None] * (1 - np.array(k.rgb(c)[::-1], 'f4'))


def bone(p, a, b, w):
    """One bone, thick at both ends, between a and b."""
    d = math.dist(a, b); r = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    with p.at(*a, r): p.soft([(0, -w * .62), (d * .22, -w * .32), (d * .78, -w * .32), (d, -w * .6), (d + w * .3, 0), (d, w * .6), (d * .78, w * .32), (d * .22, w * .32), (0, w * .62), (-w * .3, 0)])


def hand(put, x, y, r, s, curl=0., flip=1, ring=False, flesh=True):
    """A hand the way the machine sees it. Wrist at (x, y), fingers up."""
    A = lambda px, py: (x + s * (px * flip * math.cos(math.radians(r)) - py * math.sin(math.radians(r))), y + s * (px * flip * math.sin(math.radians(r)) + py * math.cos(math.radians(r))))
    F_ = []
    for i, (bx, a, L) in enumerate(((-66, -16, (78, 56, 42)), (-22, -5, (90, 64, 46)), (22, 6, (84, 60, 44)), (62, 18, (66, 46, 36)))):
        base = (bx * .72, -60); kn = (bx, -190); pts = [base, kn]; an = math.radians(a)
        for j, l in enumerate(L): an += math.radians((26 * curl) * (1 if j else .4)) * (1 if a >= 0 else 1); q = pts[-1]; pts.append((q[0] + l * math.sin(an), q[1] - l * math.cos(an) * (1 - .32 * curl)))
        F_.append(pts)
    th = [(50, -40), (108, -110), (138, -170), (150 - 20 * curl, -222)]; F_.append(th)
    if flesh:
        def fl(p): p.soft([A(-78, 60), A(-96, -80), A(-94, -200), A(90, -200), A(100, -70), A(80, 60)])
        put(fl, AMB, .22, 4 * s, .35)
        for pts in F_: put(lambda p, pts=pts: _tube(p, [A(*q) for q in pts[1:]], 25 * s), AMB, .22, 4 * s, .30)
    for pts in F_:
        for a, b in zip(pts, pts[1:]): put(lambda p, a=a, b=b: bone(p, A(*a), A(*b), 21 * s), STL, .40, 3 * s, .5)
    for i in range(4): put(lambda p, i=i: p.oval(*A(-40 + 27 * i, -30 + 8 * (i % 2)), 17 * s, 14 * s), STL, .36, 3 * s, .5)
    for q in (-26, 30): put(lambda p, q=q: bone(p, A(q, 10), A(q * 1.1, 230), 34 * s), STL, .36, 3 * s, .5)
    if ring: q = F_[0]; m = A((q[1][0] * .45 + q[2][0] * .55), (q[1][1] * .45 + q[2][1] * .55)); put(lambda p: (p.oval(m[0], m[1], 25 * s, 10 * s, r - 14 * flip)), BLK, .75, 7 * s, .95)


def _tube(p, pts, w):
    """An outline round a line of points."""
    n = len(pts); L, R = [], []
    for i, (x, y) in enumerate(pts): a, b = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]; d = math.dist(a, b) or 1; nx, ny = -(b[1] - a[1]) / d, (b[0] - a[0]) / d; L.append((x + nx * w, y + ny * w)); R.append((x - nx * w, y - ny * w))
    a, b = pts[-2], pts[-1]; d = math.dist(a, b) or 1; tip = (b[0] + (b[0] - a[0]) / d * w, b[1] + (b[1] - a[1]) / d * w); p.soft(L + [tip] + R[::-1])


def person(put, x, y, s, t, c=AMB, ride=False, arms=.6):
    """Small and running, or on a bicycle."""
    w = t * 9; put(lambda p: p.oval(x, y - 200 * s, 34 * s, 38 * s), c, .5, 4 * s); put(lambda p: p.oval(x, y - 200 * s, 22 * s, 25 * s), STL, .2, 3 * s, .4); put(lambda p: _tube(p, [(x, y - 160 * s), (x - 4 * s, y - 110 * s), (x, y - 70 * s)], 26 * s), c, .45, 4 * s)
    for q in (-1, 1):
        a = math.sin(w) * q * (.9 if not ride else .5); kn = (x + 34 * s * math.sin(a), y - 38 * s); ft = (kn[0] + 34 * s * math.sin(a - .5), y + 4 * s - 12 * s * max(0, math.cos(w) * q)); put(lambda p: _tube(p, [(x, y - 74 * s), kn, ft], 11 * s), c, .45, 4 * s); put(lambda p: _tube(p, [(x, y - 140 * s), (x + q * 42 * s * (1 if not ride else .8), y - (130 + 50 * arms * (0 if ride else 1)) * s), (x + (q * 66 if not ride else 74) * s, y - (150 + 60 * arms * math.sin(w + q) if not ride else 116) * s)], 9 * s), c, .45, 4 * s)


def bicycle(put, x, y, s, t):
    for q in (-74, 74):
        put(lambda p, q=q: p.oval(x + q * s, y, 50 * s), STL, 0, 9 * s, .75)
        for i in range(5): a = t * 9 + i * math.pi / 5; put(lambda p, q=q, a=a: (p.c.move_to(x + q * s - 48 * s * math.cos(a), y - 48 * s * math.sin(a)), p.c.line_to(x + q * s + 48 * s * math.cos(a), y + 48 * s * math.sin(a))), STL, 0, 2.5 * s, .5)
    put(lambda p: p.poly([(x - 74 * s, y), (x - 24 * s, y - 66 * s), (x + 52 * s, y - 66 * s), (x, y), (x - 74 * s, y)]), STL, 0, 8 * s, .75); put(lambda p: p.poly([(x + 74 * s, y), (x + 50 * s, y - 84 * s), (x + 74 * s, y - 92 * s)], False), STL, 0, 8 * s, .75); put(lambda p: p.poly([(x, y), (x - 32 * s, y - 88 * s)], False), STL, 0, 8 * s, .75)


class Film:
    rate = 12

    def __init__(self, R, B, credit, seed):
        self.R, self.B, self.credit = R, B, credit; L = self.L = R.lines; n = lambda t: B.near(t) if len(B.t) else t
        self.d0 = L[2]['a'] - .25; self.d1 = L[4]['b'] + .3; self.s0 = L[5]['a'] - .2; self.hit = n(L[7]['b'] + .25); self.b0 = L[8]['a'] - .5; self.m0 = L[9]['a'] - .55; self.dur = L[9]['b'] + 2.3
        self.caps = R.caps(960, F, 66, 2); self.caps[0] = (0,) + self.caps[0][1:]
        self.sfx = [('beep', .05, 1), ('beep', self.d0, .8), ('beep', self.d0 + .22, .8), ('purr', self.d0 + .5, .7), ('beep', self.s0, .8), ('beep', self.s0 + .22, .8), ('chirp', self.hit + .2, 1), ('water', self.hit, .8), ('chirp', self.hit + 1.2, 1), ('whoosh', self.b0 - .1, .8), ('page', self.m0 + .6, 1), ('page', self.m0 + 1.5, 1), ('bell', self.m0 + .4, .8)]
        yy, xx = np.mgrid[0:H, 0:W].astype('f4'); self.grain = (1 + .012 * k.noise(80, 2) + .010 * np.repeat(np.random.RandomState(1).normal(0, 1, (H // 3, 1)), 3, 0).astype('f4'))[..., None]

    def view(self, t):
        u = lambda a, w: ease(ramp(t, a, a + w)); q0 = out(ramp(t, .25, 1.9)); v = np.array([lerp(470., 540., q0), lerp(610., 830., q0), lerp(1.5, 1.0, q0)]); D = np.array([332., 640., 2.7]); S_ = np.array([735., 1090., 3.3]); A = np.array([540., 830., 1.0]); Z = np.array([540., 800., 1.16])
        v = v + (D - v) * u(self.d0, .7); v = v + (A - v) * u(self.d1 - .1, .55); v = v + (S_ - v) * u(self.s0 + .15, .7); v = v + (A - v) * u(self.b0 - .1, .7); return v + (Z - v) * u(self.m0, 2.4)

    def bag(self, S, t, v, fold):
        put = lambda d, c, a=.42, edge=6., e=.55: S.put(d, c, a, edge, v, e); b = self.B.pulse(t)
        put(lambda p: p.box(110, 330, 860, 1010, 90), AMB, .10, 12, .42); put(lambda p: p.box(138, 358, 804, 954, 70), AMB, .06, 5, .35); put(lambda p: (p.box(400, 170, 28, 170), p.box(652, 170, 28, 170), p.box(386, 140, 308, 52, 24)), STL, .45, 5, .6)
        for i in range(34): put(lambda p, i=i: p.box(150 + i * 23, 826, 13, 14), STL, .55, 2, .5) if v[2] < 1.6 and i % 2 == 0 else None
        for x in (190, 890): put(lambda p, x=x: p.oval(x, 1356, 36), BLK, .5, 8, .7)
        # clothes: soft, wavy
        for i, (x, y, w, h) in enumerate(((220, 900, 330, 170), (560, 400, 330, 150))):
            fx = 0 if fold <= 0 else 5 * math.sin(t * 6)
            for j in range(3): put(lambda p: p.soft([(x + 10 * j, y + 40 * j), (x + w * .5, y - 12 + 40 * j + fx), (x + w - 8 * j, y + 36 * j), (x + w, y + h - 40 + 14 * j), (x + w * .5, y + h - 20 + 12 * j), (x, y + h - 36 + 12 * j)]), (AMB, ORG, AMB)[(i + j) % 3], .15, 4, .28)
        # laptop
        put(lambda p: p.box(570, 590, 330, 226, 16), STL, .40, 6, .6); put(lambda p: p.box(592, 612, 286, 120, 6), GRN, .30, 4, .4)
        for i in range(24): put(lambda p, i=i: p.box(596 + (i % 8) * 35, 742 + (i // 8) * 22, 28, 15, 3), BLK, .35, 2, .3) if v[2] < 1.4 or v[2] > 2 else None
        # shoes
        for i, (x, y, r) in enumerate(((250, 1190, -8), (450, 1220, 6))):
            def shoe(p, sole=False):
                with p.at(x, y, r): p.soft([(-110, 20), (-104, -56), (-40, -62), (10, -20), (96, -4), (120, 30), (110, 48), (-104, 50)]) if not sole else p.box(-112, 36, 234, 22, 10)
            put(shoe, ORG, .38, 5, .5); put(lambda p: shoe(p, True), BLK, .45, 3, .5)
        # the cat, asleep; nobody mentions it
        cx, cy = 430, 470; br = 3 * math.sin(t * 2); sp = [(cx - 110 + 220 * q, cy + 40 - 92 * math.sin(math.pi * q * .95) - br) for q in np.linspace(0, 1, 11)]
        put(lambda p: p.soft([(cx - 150, cy + 60), (cx - 120, cy - 40), (cx, cy - 86 - br), (cx + 118, cy - 40), (cx + 140, cy + 50), (cx, cy + 88)]), AMB, .24, 5, .40)
        for q in sp: put(lambda p, q=q: p.oval(*q, 12, 10), STL, .42, 3, .5)
        for q in sp[2:8]: put(lambda p, q=q: p.soft([q, (q[0] + 8, q[1] + 50), (q[0] - 10, q[1] + 82)], closed=False), STL, 0, 4, .55)
        ear = 5 * (math.sin(t * 5) > .8); put(lambda p: p.soft([(cx - 176, cy + 52), (cx - 178, cy + 2), (cx - 170, cy - 40 - ear), (cx - 144, cy - 14), (cx - 112, cy - 14), (cx - 88, cy - 40), (cx - 78, cy + 4), (cx - 82, cy + 50), (cx - 128, cy + 78)], k=.7), STL, .36, 5, .6); put(lambda p: (p.oval(cx - 150, cy + 18, 13, 11), p.oval(cx - 106, cy + 18, 13, 11)), BLK, .4, 3, .5)
        tl = [(cx + 130, cy + 40), (cx + 176, cy + 70), (cx + 176 + 20 * math.sin(t * 2.4), cy + 20), (cx + 200 + 34 * math.sin(t * 2.4), cy - 30)]
        for i in range(9): q = i / 8 * 2.99; j = int(q); f = q - j; put(lambda p: p.oval(lerp(tl[j][0], tl[j + 1][0], f), lerp(tl[j][1], tl[j + 1][1], f), 9 - i * .5), STL, .42, 2, .5)
        # the dread
        dx, dy = 332, 690
        put(lambda p: (p.box(dx - 62, dy - 110, 124, 190, 22)), GRN, .16, 6, .55); put(lambda p: p.box(dx - 30, dy - 146, 60, 40, 8), GRN, .4, 5, .55)
        for i in range(15): a = i * 2.4 + t * (.8 + .1 * (i % 5)); rr = 8 + 32 * ((i * .37) % 1); put(lambda p: p.oval(dx + rr * math.cos(a), dy - 8 + (i % 7 - 3) * 19 + 9 * math.sin(a * 1.3), 27 + 6 * math.sin(t * 3 + i), 21), BLK, .20, 2, .10)
        if v[2] > 1.4: o = 1 if ((t + 1) % 2.6) > .16 else .1; put(lambda p: (p.oval(dx - 19, dy - 18, 9, 11 * o), p.oval(dx + 19, dy - 18, 9, 11 * o)), '#000000', .92, 2, .9)
        # a summer, in a jar
        sx, sy = 735, 1090; op = ease(ramp(t, self.hit - .1, self.hit + .6)) * (1 - ease(ramp(t, self.b0 - .15, self.b0 + .4)))
        if op < .98: put(lambda p: (p.box(sx - 118, sy - 120, 236, 240, 44)), GRN, .10 * (1 - op), 7, .55 * (1 - op)); put(lambda p: p.box(sx - 92, sy - 158, 184, 42, 10), STL, .5 * (1 - op), 5, .6 * (1 - op))
        return sx, sy, op

    def summer(self, S, t, x, y, s, hush=1.):
        put = lambda d, c, a=.42, edge=6., e=.55, : S.put(d, c, a * hush, edge * s, None, e * hush); X = lambda q: x + q * s; Y = lambda q: y + q * s
        put(lambda p: p.oval(X(-190), Y(-330), 78 * s), AMB, .40, 6)
        for i in range(10): a = i * .628 + t * .6; put(lambda p: p.poly([(X(-190 + 96 * math.cos(a)), Y(-330 + 96 * math.sin(a))), (X(-190 + 140 * math.cos(a)), Y(-330 + 140 * math.sin(a)))], False), AMB, 0, 11, .5)
        put(lambda p: p.soft([(X(-900), Y(170)), (X(-300), Y(120)), (X(200), Y(150)), (X(900), Y(110)), (X(900), Y(1200)), (X(-900), Y(1200))]), GRN, .26, 6, .4)
        for tx, h_ in ((290, 1.), (-420, .7), (470, .8)):
            put(lambda p: _tube(p, [(X(tx), Y(150)), (X(tx + 6), Y(20)), (X(tx), Y(-90 * h_))], 15 * s), STL, .30, 4, .4)
            for i in range(5): put(lambda p: p.oval(X(tx + 70 * math.cos(i * 1.26) + 6 * math.sin(t * 2 + i)), Y(-190 * h_ + 52 * math.sin(i * 1.26)), 74 * s * h_), GRN, .20, 4, .35)
        q = (t * .55) % 1; bx = -360 + 760 * q; bicycle(put, X(bx), Y(262), .92 * s, t); person(put, X(bx - 22), Y(214), .74 * s, t, ORG, True)
        person(put, X(-120 + 30 * math.sin(t * 2)), Y(420), .95 * s, t, AMB); person(put, X(150 - 40 * math.sin(t * 2)), Y(470), .85 * s, t + .4, ORG)
        for i in range(16): a = -math.pi / 2 + (i - 7.5) * .13 + .5 * math.sin(t * 3); r = 60 + ((t * 420 + i * 47) % 260); put(lambda p: p.oval(X(20 + r * math.cos(a)), Y(610 + r * math.sin(a) + r * r * .0016), 7 * s, 12 * s), STL, .4, 2, .4)
        put(lambda p: p.box(X(0), Y(600), 40 * s, 26 * s, 6), STL, .5, 4, .5); kx, ky = 60 + 90 * math.sin(t * .9), -420 + 40 * math.sin(t * 1.7)
        put(lambda p: p.poly([(X(kx), Y(ky - 90)), (X(kx + 60), Y(ky)), (X(kx), Y(ky + 90)), (X(kx - 60), Y(ky))]), ORG, .4, 5, .5); put(lambda p: p.soft([(X(kx), Y(ky + 90)), (X(kx - 60 + 30 * math.sin(t * 4)), Y(ky + 300)), (X(-100), Y(250))], closed=False), STL, 0, 3.5, .5)

    def draw(self, t):
        t = min(t, self.dur - 1e-3); v = self.view(t); S = Scan(); fold = ramp(t, self.m0, self.m0 + .6)
        inside = ease(ramp(t, self.hit, self.hit + .55)) * (1 - ease(ramp(t, self.b0 - .15, self.b0 + .35))); 
        if inside < .97: sx, sy, op = self.bag(S, t, v, fold); S.img = 1 - (1 - S.img) * (1 - inside)
        else: sx, sy, op = 735, 1090, 1.
        cx, cy = 540 + (sx - v[0]) * v[2], 830 + (sy - v[1]) * v[2]; sc = lerp(.235 * v[2], 1.12, inside)
        if v[2] > 1.3 or inside > .02 or t < self.d0 or t > self.b0: 
            S3 = Scan(); self.summer(S3, t, lerp(cx, 540, inside), lerp(cy + 6 * v[2], 800, inside), sc, 1.); gl = Pen(); q = 1 + 5 * inside; gl.box(cx - 116 * v[2] * q, cy - 118 * v[2] * q, 232 * v[2] * q, 236 * v[2] * q, 42 * v[2] * q); gl.fill('#ffffff')      # it stays in its jar until somebody asks
            S.img = S.img * (1 - (1 - S3.img) * (gl.raw()[..., 3:].astype('f4') / 255))
        img = S.img
        if fold > 0:                                       # she is still at it
            S2 = Scan(); put = lambda d, c, a=.42, edge=6., e=.55: S2.put(d, c, a, edge, v, e); q = ease(fold); pt = math.sin((t - self.m0) * 4.4); pat = 22 * max(0, pt)
            hand(put, 235 - 260 * (1 - q), 1230 + 300 * (1 - q) - pat, 12, 1.12, .25 + .25 * max(0, pt), 1); hand(put, 850 + 260 * (1 - q), 1210 + 300 * (1 - q) - 22 * max(0, -pt), -12, 1.12, .25 + .25 * max(0, -pt), -1, ring=True); img = img * S2.img
        img = np.clip(img, .02, 1) ** 1.75 * np.array([.955, .985, .975], 'f4'); g = self.grain; img = img * np.roll(g, int(t * 40) * 3 % H, 0)
        # the operator's screen
        p = Pen(); p.box(0, 0, W, 120).fill('#22333A'); p.text('LANE 4', 44, 78, 40, MONO, '#A9D6BE', 'l'); p.text('BAG 0481', 1036, 78, 40, MONO, '#A9D6BE', 'r'); p.oval(540, 64, 13).fill('#E8693A' if t % 1 < .5 else '#7A4A38'); p.box(0, 1385, W, 600).fill('#22333A'); p.box(0, 1385, W, 8).fill('#A9D6BE')
        for a, b, x, y, w, h, s in ((self.d0 + .5, self.d1, 332, 672, 176, 260, 'DREAD  90 ML'), (self.s0 + .7, self.hit, 735, 1070, 270, 300, 'SUMMER' if t > self.L[6]['a'] else '? ? ?')):
            if a <= t < b:
                X, Y = 540 + (x - v[0]) * v[2], 830 + (y - v[1]) * v[2]; w, h = w * v[2], h * v[2]; q = back(ramp(t, a, a + .2)); X0, Y0 = X - w / 2 * q, Y - h / 2 * q
                for sx_, sy_ in ((0, 0), (1, 0), (0, 1), (1, 1)): px, py = X0 + w * q * sx_, Y0 + h * q * sy_; p.poly([(px + (44 if not sx_ else -44), py), (px, py), (px, py + (44 if not sy_ else -44))], False).line('#D8371E', 9)
                n = k.width(s, MONO, 44) + 36; p.box(clamp(X0, 20, W - n - 20), max(140, Y0 - 74), n, 60).fill('#D8371E'); p.text(s, clamp(X0, 20, W - n - 20) + 18, max(140, Y0 - 74) + 45, 44, MONO, '#FFFFFF', 'l')
        if t < self.d0 or self.d1 < t < self.s0: y = 130 + (t * 620) % 1250; p.box(0, y, W, 5).fill('#4DA66A', .7)
        cap = next((c for c in self.caps if c[0] <= t < c[1]), None)
        if cap:
            for i, r_ in enumerate(cap[3]): p.text(r_, 540, 1548 + i * 86 - (len(cap[3]) - 1) * 43, 70, F, '#F4F7F2' if cap[2] == 'officer' else '#F6B25E', track=-.03)
        p.text(self.credit, 540, 1716, 30, SMALL, '#A9D6BE', a=.85); img = k.over(img, p.layer()); return (np.clip(img, 0, 1) * 255).astype(np.uint8)
