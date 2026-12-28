"""`bus`: a bus ride in plasticine: lemon bus, powder sky, pink hills, thumbprints on everything, new dents every pose. It stops everywhere you have
been. Somebody small sits down beside him; the bus is already where the small one wants to go."""
import math, cv2, numpy as np
from . import kit as k
from .kit import Pen, W, H, clamp, ease, lerp, ramp, back, out
from .relief import Set, clay

F, SIGN, SMALL = 'BagelFatOne-Regular.ttf', 'BagelFatOne-Regular.ttf', 'Poppins-Bold.ttf'
BUS, SKY, HILL, HILL2, ROAD, SKIN, CREAM, DARK, TEAL, RED, SPACE = '#F4C62B', '#BFDDE0', '#EE9DA6', '#D97C8E', '#7C7480', '#EDAE8C', '#FFF4DC', '#2D2430', '#4FA79B', '#DB4A3A', '#1D2B2A'
CLAY = None


class Film:
    rate = 12

    def __init__(self, R, B, credit, seed):
        global CLAY
        if CLAY is None: CLAY = clay()
        self.R, self.B, self.credit = R, B, credit; L = self.L = R.lines; n = lambda t: B.near(t) if len(B.t) else t
        self.c1 = R.said(1, 'the') - .15; self.c2 = L[2]['a'] - .2; self.hit = n(L[3]['a'] + .05); self.c4 = L[4]['a'] - .75; self.c5 = L[8]['b'] + .30; self.dur = self.c5 + 3.4
        self.caps = R.caps(900, F, 88, 2); self.caps[0] = (0,) + self.caps[0][1:]
        self.sfx = [('ding', .0, .7), ('ding', L[1]['a'] - .5, .8), ('squeak', self.c1 - .1, .8), ('clunk', self.c1 + .15, .8), ('squeak', self.c2 + .3, .6), ('whoosh', self.hit, 1), ('whoosh', self.hit + .8, .7), ('squeak', self.c4 + .3, .6), ('pop', self.c4 + .55, .8), ('whoosh', self.c5, 1), ('bell', self.c5 + .2, 1), ('bell', self.c5 + 1.4, .7)]
        self.hush = [(L[7]['a'] - .2, self.c5, .5)]
        self.shots = [(0, 'road'), (self.c1, 'wedding'), (self.c2, 'seat'), (self.hit, 'loop'), (self.c4, 'two'), (self.c5, 'space')]

    def lump(self, S, d, c, x, y, r=0., th=20, drop=.38, dist=14, tex=1.):
        """One piece of plasticine; its prints move with it, and it is pressed again every pose."""
        S.piece(d, c, tex, (x + self.j[0], y + self.j[1]), r, 1., th, drop, dist, .10)

    def wob(self, pts, a=3.): return [(x + a * math.sin(self.i * 2.3 + q * 1.9), y + a * math.cos(self.i * 1.7 + q * 2.6)) for q, (x, y) in enumerate(pts)]

    def head(self, S, x, y, s, t, look=(0, 0), m=0., lid=0., age=40, sink=0., smile=0., tilt=0.):
        """The same person at any age: the ears, the nose and the cowlick do not change."""
        kid = age < 14; w = 1 - .10 * kid; sq = 1 - .18 * sink; L = lambda px, py: (x + s * (px * math.cos(math.radians(tilt)) - py * sq * math.sin(math.radians(tilt))), y + s * (px * math.sin(math.radians(tilt)) + py * sq * math.cos(math.radians(tilt)))); O = lambda px, py, rx, ry, c, th=14, **q: self.lump(S, lambda p: p.oval(*L(px, py), rx * s, ry * s * sq, tilt).fill(c), c, *L(px, py), th=th * s, **q)
        for q in (-1, 1): O(q * 132 * w, 6, 36, 48, SKIN); O(q * 134 * w, 8, 17, 27, '#D98F70', 7, drop=.1)
        self.lump(S, lambda p: p.soft(self.wob([L(-126 * w, 20), L(-112 * w, -84), L(-40, -138), L(46, -138), L(116 * w, -80), L(128 * w, 22), L(96, 112), L(0, 146), L(-94, 112)], 2.5 * s)).fill(SKIN), SKIN, x, y, th=46 * s, dist=20 * s)
        hair = '#7A4527' if age < 50 else '#C9C2B8'
        if age < 50 or age > 60:
            hh = 22 if not kid else 40; self.lump(S, lambda p: p.soft(self.wob([L(-134 * w, -20), L(-130 * w, -100), L(-60, -160 - hh * .3), L(40, -164 - hh * .3), L(124 * w, -106), L(134 * w, -22), L(112 * w, -72), L(50, -104 + hh * .5), L(-40, -98 + hh * .6), L(-112 * w, -66)], 3 * s)).fill(hair), hair, x, y, th=20 * s)
            for q in range(3): self.lump(S, lambda p: (p.soft([L(20 + q * 16, -160), L(30 + q * 24, -206 - 6 * q), L(62 + q * 26, -214 + 8 * q + 5 * math.sin(t * 6 + q))], closed=False), p.line(hair, 25 * s)), hair, x, y, th=9 * s, dist=7)
        for q in (-1, 1):
            ex, ey = q * 46, -18 - 6 * kid; r = 30 + 7 * kid; O(ex, ey, r, r * (1 - .82 * lid), CREAM, 10, dist=5)
            if lid < .7: O(ex + 11 * look[0], ey + 11 * look[1], 14, 15, DARK, 6, drop=.2, dist=3, tex=.4); O(ex + 11 * look[0] - 5, ey + 11 * look[1] - 6, 4.5, 4.5, CREAM, 2, drop=0, tex=0)
            br = -12 * sink * q; self.lump(S, lambda p: (p.poly([L(ex - 26, ey - r - 15 + br - 6 * smile), L(ex + 26, ey - r - 15 - br - 6 * smile)], False), p.line(hair, 13 * s)), hair, x, y, th=6 * s, dist=4)
        O(0, 28, 27, 25, '#E48F74', 14, dist=9)
        if m > .08: O(0, 84, 34 + 6 * kid, 8 + 24 * m, '#6B1F22', 7, drop=.1, dist=3); (kid and O(-10, 84 - 14 * m, 9, 8, CREAM, 4, drop=.1, dist=2))
        else: self.lump(S, lambda p: (p.soft([L(-34, 82 - 10 * smile + 8 * sink), L(0, 88 + 6 * smile - 5 * sink), L(34, 82 - 10 * smile + 8 * sink)], closed=False), p.line('#A8513F', 11 * s)), '#A8513F', x, y, th=5 * s, drop=.15, dist=3)

    def body(self, S, x, y, s, c, sink=0.): self.lump(S, lambda p: p.soft(self.wob([(x - 170 * s, y + 420 * s), (x - 165 * s, y + 120 * s), (x - 90 * s, y + 30 * s), (x + 90 * s, y + 30 * s), (x + 165 * s, y + 120 * s), (x + 170 * s, y + 420 * s)], 4 * s)).fill(c), c, x, y, th=44 * s, dist=22 * s); [self.lump(S, lambda p: (p.soft([(x + q * 138 * s, y + 130 * s), (x + q * 176 * s, y + 270 * s), (x + q * 70 * s, y + 350 * s)], closed=False), p.line(c, 74 * s)), c, x, y, th=24 * s, dist=10) or self.lump(S, lambda p: p.oval(x + q * 52 * s, y + 352 * s, 40 * s, 36 * s).fill(SKIN), SKIN, x, y, th=16 * s, dist=8) for q in (-1, 1)]; self.lump(S, lambda p: p.box(x - 40 * s, y - 14 * s, 80 * s, 70 * s, 30 * s).fill('#E39F7E'), '#E39F7E', x, y, th=16 * s, dist=8)

    def coach(self, S, x, y, s, t, faces=(), stretch=0., squash=0., mid=None):
        """The bus from its side, about 760 x 420, wheels on y. mid(u) bends it along a road."""
        by = y - 60 * s; h = 340 * s * (1 - .12 * squash); w = 760 * s * (1 + .10 * squash) * (1 + stretch); top = by - h
        self.lump(S, lambda p: p.box(x - w / 2, top, w, h, 80 * s).fill(BUS), BUS, x, y, th=44 * s, dist=26 * s); self.lump(S, lambda p: p.box(x - w / 2 - 6 * s, by - 86 * s, w + 12 * s, 40 * s, 20 * s).fill(RED), RED, x, y, th=12 * s, dist=7)
        n = 4
        for i in range(n):
            wx = x - w / 2 + (i + .5) * (w * .80) / n + 26 * s; ww = w * .165; self.lump(S, lambda p: p.box(wx - ww / 2, top + 48 * s, ww, 128 * s, 32 * s).fill('#E9F3EE'), '#E9F3EE', x, y, th=9 * s, drop=.16, dist=4, tex=.5)
            if i < len(faces) and faces[i]: a, lk, mm = faces[i]; self.head(S, wx, top + 122 * s, .36 * s * (1 if a > 14 else .86), t, lk, mm, 1 if (t * .9 + i * .4) % 2.7 < .12 else 0, a)
        self.lump(S, lambda p: p.box(x + w / 2 - 118 * s, top + 44 * s, 92 * s, 226 * s, 30 * s).fill(TEAL), TEAL, x, y, th=12 * s, dist=6); self.lump(S, lambda p: p.oval(x + w / 2 - 8 * s, by - 52 * s, 25 * s).fill(CREAM), CREAM, x, y, th=11 * s, dist=5)
        for q in (-.30, .28): wx = x + q * w; self.lump(S, lambda p: p.oval(wx, y - 48 * s, 66 * s).fill(DARK), DARK, wx, y, t * 300, 22 * s, dist=10); self.lump(S, lambda p: p.oval(wx, y - 48 * s, 28 * s).fill(CREAM), CREAM, wx, y, t * 300, 12 * s, dist=5); a = t * 7; self.lump(S, lambda p: p.oval(wx + 15 * s * math.cos(a), y - 48 * s + 15 * s * math.sin(a), 6 * s).fill(RED), RED, wx, y, th=4 * s, dist=2)

    def sign(self, S, x, y, rows, s=1., c=TEAL):
        w = max(k.width(r, SIGN, 62 * s) for r in rows) + 64 * s; h = (len(rows) * 70 + 34) * s; self.lump(S, lambda p: p.box(x - 14 * s, y, 28 * s, 420 * s, 12).fill(CREAM), CREAM, x, y, th=10 * s); self.lump(S, lambda p: p.box(x - w / 2, y - h, w, h, 28 * s).fill(c), c, x, y, th=18 * s, dist=14)
        def words(p):
            for i, r in enumerate(rows): p.letters(r, x, y - h + (74 + 70 * i) * s, 62 * s, SIGN)
            p.fill(CREAM)
        self.lump(S, words, CREAM, x, y, th=6 * s, dist=5, tex=.6)

    def land(self, S, t, sp, y=1180, up=0.):
        for i in range(4): x = (i * 420 - t * sp * .12) % 1680 - 300; yy = 250 + 90 * (i % 2) + 700 * up; self.lump(S, lambda p: (p.oval(x, yy, 96, 54), p.oval(x + 84, yy + 14, 74, 42), p.oval(x - 80, yy + 16, 66, 38), p.fill(CREAM)), CREAM, x, yy, th=26, drop=.22, dist=16)
        for j, (c, yy, a, q) in enumerate(((HILL, y - 330, 110, .3), (HILL2, y - 170, 80, .55))):
            pts = [(x, yy + a * math.sin((x + t * sp * q) * .0062 + j * 2) + a * .4 * math.sin((x + t * sp * q) * .013)) for x in range(-120, 1260, 90)]; self.lump(S, lambda p: p.soft(pts + [(1300, 2100), (-160, 2100)], k=.9).fill(c), c, -t * sp * q, yy, th=40, dist=20)
            for i in range(5): x = (i * 330 + j * 140 - t * sp * q) % 1650 - 240; yy2 = yy + a * math.sin((x + t * sp * q) * .0062 + j * 2) + a * .4 * math.sin((x + t * sp * q) * .013) + 14; self.lump(S, lambda p: p.box(x - 9, yy2 - 74, 18, 84, 8).fill('#8C5A44'), '#8C5A44', x, yy2, th=7, dist=6); self.lump(S, lambda p: p.oval(x, yy2 - 110, 46, 56).fill(TEAL), TEAL, x, yy2, th=24, dist=10)
        self.lump(S, lambda p: p.box(-60, y, W + 120, 900).fill(ROAD), ROAD, -t * sp, y, th=26, dist=0, drop=.2)
        for i in range(6): x = (i * 260 - t * sp) % 1560 - 200; self.lump(S, lambda p: p.box(x, y + 90, 130, 26, 13).fill(CREAM), CREAM, x, y, th=9, dist=5)

    def inside(self, S, t, sp, win=0.):
        """Two seats and a window with the world going by."""
        if win > 0:                                        # the road leaves the ground and nobody says so
            S.img[:] = S.img * (1 - win) + np.array(k.rgb(SPACE)[::-1], 'f4') * win; r = np.random.RandomState(6)
            for i in range(26): x, y, w = (r.uniform(90, 1100) - t * 40) % 1010 + 70, r.uniform(260, 800), r.uniform(4, 10) * win; self.lump(S, lambda p: p.oval(x, y, w).fill(CREAM), CREAM, x, y, th=4, drop=.2, dist=3)
            x = 1500 - 620 * win; self.lump(S, lambda p: p.oval(x, 430, 78).fill(HILL), HILL, x, 430, th=36, dist=10); self.lump(S, lambda p: p.oval(x, 430, 132, 28, -18).line(CREAM, 14), CREAM, x, 430, th=6, dist=5)
        if win < .99: self.land(S, t, sp, 1060 + 800 * win, win)
        def wall(p): p.box(-60, -60, W + 120, H + 120); p.box(110, 250, 860, 560, 120); p.c.set_fill_rule(1); p.fill(BUS)
        self.lump(S, wall, BUS, 0, 0, th=34, drop=.45, dist=24); self.lump(S, lambda p: (p.box(110, 250, 860, 560, 120), p.line(CREAM, 26)), CREAM, 0, 0, th=11, dist=8); self.lump(S, lambda p: p.box(-40, 120, W + 80, 34, 17).fill('#C9CFCB'), '#C9CFCB', 0, 0, th=12, dist=18)
        for x in (240, 540, 840): a = 8 * math.sin(t * 3 + x); self.lump(S, lambda p: (p.poly([(x, 140), (x + a, 206)], False), p.line(DARK, 13)), DARK, x, 0, th=5, dist=6); self.lump(S, lambda p: (p.oval(x + a * 1.4, 246, 36, 36), p.line(RED, 16)), RED, x, 0, th=7, dist=8)

    def draw(self, t):
        t = min(t, self.dur - 1e-3); self.i = int(t * self.rate); r = np.random.RandomState(self.i // 2 + 7); self.j = r.uniform(-5, 5, 2); a0, shot = [x for x in self.shots if t >= x[0]][-1]; u = t - a0; b = self.B.pulse(t); L = self.L; R = self.R; md, kd = min(1, R.level(t, 'man') * 1.1), min(1, R.level(t, 'kid') * 1.1); bl = lambda o: 1 if (t + o) % 2.9 < .15 else 0
        sky = np.zeros((H, W, 3), 'f4') + np.array(k.rgb(SKY)[::-1], 'f4') * np.linspace(1.03, .90, H, dtype='f4')[:, None, None]; S = Set(sky, CLAY)
        if shot == 'road':
            self.land(S, t, 520); self.sign(S, 1700 - 560 * min(t, 9), 640, ['MARKET', 'STREET'], 1.25); z = 1.42 - .12 * ease(ramp(t, .2, 1.6))
            self.coach(S, 520 + 8 * math.sin(t * 3), 1262 - 16 * b, z, t, ((70, (.5, 0), 0), (40, (.9 * math.cos(t * 1.8), .1), 0), None, (22, (.2, .6), 0)), squash=b)
        elif shot == 'wedding':                            # everybody is exactly where he left them
            st = out(ramp(u, 0, .5)); self.land(S, self.c1, 0, 1330); q = Pen()
            for i in range(9): x = 60 + i * 120; yy = 330 + 50 * math.sin(i * 1.05 + .5) + 4 * math.sin(t * 2 + i); c = (RED, CREAM, TEAL, BUS)[i % 4]; self.lump(S, lambda p: p.poly([(x - 40, yy), (x + 40, yy), (x, yy + 74)]).fill(c), c, x, yy, th=8, dist=8)
            self.sign(S, 250, 470, ['THE THING', 'YOU SAID'], .94, RED); tb = ramp(u, .45, .6); lk = (0, .1) if tb >= 1 else (-.9, 0)
            for i, (x, s, age) in enumerate(((150, .62, 66), (900, .62, 55), (720, .58, 30))): self.body(S, x, 900, s, ('#7E8E6A', '#8C5A7A', '#4E6E78')[i]); self.head(S, x, 800, s, t + i, lk, 0, bl(i * .7), age)
            self.lump(S, lambda p: p.soft([(330, 1330), (400, 960), (470, 900), (540, 960), (640, 1330)]).fill(CREAM), CREAM, 480, 1100, th=44, dist=22); self.head(S, 474, 790, .78, t + 2, lk, .55 * tb, 0, 28); self.lump(S, lambda p: p.soft([(360, 690), (474, 612), (590, 690), (640, 960), (566, 780), (380, 780), (310, 960)], k=.7).fill('#FFFFFF'), '#FFFFFF', 474, 700, th=16, dist=12)
            for i, (w, h, c) in enumerate(((170, 92, CREAM), (124, 78, HILL), (80, 64, CREAM))): yy = 1250 - 84 * i; self.lump(S, lambda p: p.box(850 - w / 2 * 1.2, yy - h, w * 1.2, h, 22).fill(c), c, 850, yy, th=18, dist=12)
            dr = 0 if u < .7 else min(90, 260 * (u - .7) ** 2); self.lump(S, lambda p: p.oval(850, 1000 - 26 + dr * 0, 20).fill(RED), RED, 850, 980, th=10, dist=6)
            self.lump(S, lambda p: p.box(-40, 1330, W + 80, 700, 40).fill(BUS), BUS, 0, 0, th=36, drop=.5, dist=-14)
        elif shot in ('seat', 'two'):
            two = shot == 'two'; sk = ease(ramp(u, .1, .6)) if not two else 0; sp_ = ease(ramp(t, L[7]['a'] - .1, L[8]['a'] - .1)) if two else 0.; self.inside(S, t, 460 if two else 60, sp_); jg = 7 * abs(math.sin(t * 5)) if two else 0
            self.lump(S, lambda p: p.box(60, 900, 960, 900, 90).fill(TEAL), TEAL, 0, 0, th=46, dist=26); self.lump(S, lambda p: p.box(530, 900, 20, 900, 10).fill('#3B867C'), '#3B867C', 0, 0, th=8, drop=.2, dist=4)
            mx = 540 if not two else 330; s = 1.38 if not two else 1.12; my = (780 if not two else 800) + 150 * sk - jg; self.body(S, mx, my + 150 * s, s, '#5B7A88')
            lk = (-.8 * math.cos(t * 5), 0) if not two and u < .5 else (.0, .75) if not two else (.95, .15) if self.R.now(t) in (4, 5, 6, 7) or t > L[4]['a'] else (.6, 0); self.head(S, mx, my, s, t, lk, md, bl(0), 40, sk)
            if two:
                sit = back(ramp(u, .15, .6), 1.4); ky = 960 + 700 * (1 - sit) - 9 * abs(math.sin(t * 5 + 1)); look = (-.9, -.35) if t < L[7]['b'] + .15 else (-.5, -.8); wow = t > L[8]['a'] - .1; self.body(S, 770, ky + 118, .80, RED); self.head(S, 770, ky, .84 * (1 + .04 * wow), t + 1.2, look, kd, bl(1.3) if not wow else 0, 7, smile=1 if t > L[4]['b'] else 0, tilt=-5 + 4 * math.sin(t * 2))
        elif shot == 'loop':                               # it does stop everywhere
            z = 1.0; self.land(S, t, 1500, 1500); pth = lambda q: (540 + 400 * math.sin(q * 2 * math.pi) * (1 - .15 * math.cos(q * 4 * math.pi)), 880 + 430 * math.sin(q * 4 * math.pi) * .78 + 60 * math.cos(q * 2 * math.pi)); rd = [pth(i / 60) for i in range(60)]
            self.lump(S, lambda p: (p.soft(rd), p.line(ROAD, 150)), ROAD, 0, 0, th=34, dist=22); self.lump(S, lambda p: (p.soft(rd), p.c.set_dash([46, 40]), p.line(CREAM, 12), p.c.set_dash([])), CREAM, 0, 0, th=5, dist=3)
            h0 = u * .30 + .05; ln = .20 + .16 * ease(ramp(u, .2, 1.4)); pts = [pth(h0 - ln * (1 - i / 14)) for i in range(15)]
            self.lump(S, lambda p: (p.soft(pts, closed=False), p.line(BUS, 176)), BUS, -u * 300, 0, th=44, dist=26); self.lump(S, lambda p: (p.soft(pts, closed=False), p.line(RED, 26)), RED, 0, 0, th=10, dist=5)
            for i in range(1, 14, 2): x, y = pts[i]; self.lump(S, lambda p: p.oval(x, y, 60, 60).fill('#E9F3EE'), '#E9F3EE', x, y, th=9, drop=.2, dist=4, tex=.5); self.head(S, x, y + 10, .34, t + i, (.6 * math.sin(t * 3 + i), 0), .3 if i % 4 == 1 else 0, bl(i * .4), (7, 12, 18, 22, 28, 34, 40)[i // 2])
            for i, (rows, x, y, c) in enumerate(((['FIRST', 'HAIRCUT'], 250, 560, HILL2), (['GYM CLASS'], 800, 470, TEAL), (['THAT', 'TUESDAY'], 840, 1235, RED), (['HER DOOR'], 235, 1290, DARK))):
                q = back(ramp(u, .15 + .28 * i, .4 + .28 * i)); q > .02 and self.sign(S, x, y - 30 * b, rows, .78 * q, c)
        else:                                              # they have been in space the whole time
            S = Set(np.zeros((H, W, 3), 'f4') + np.array(k.rgb(SPACE)[::-1], 'f4'), CLAY); q = out(ramp(u, 0, 2.2), 2); z = lerp(1.9, .62, q); r0 = 430 * z; cx, cy = 540, lerp(1880, 960, q); r = np.random.RandomState(3)
            self.lump(S, lambda p: p.box(-50, -50, W + 100, H + 100).fill(SPACE), SPACE, 0, 0, th=0, drop=0)
            for i in range(46): x, y, w = r.uniform(0, W), r.uniform(0, 1500), r.uniform(5, 13) * (1 + .4 * math.sin(t * 4 + i)); (y - cy) ** 2 + (x - cx) ** 2 > (r0 + 60) ** 2 and self.lump(S, lambda p: p.oval(x, y, w).fill(CREAM if i % 3 else BUS), CREAM if i % 3 else BUS, x, y, th=5, drop=.3, dist=5)
            self.lump(S, lambda p: p.oval(860, 380, 92).fill(HILL), HILL, 860, 380, th=44, dist=16); self.lump(S, lambda p: p.oval(860, 380, 152, 34, -18).line(CREAM, 17), CREAM, 860, 380, th=7, dist=8); self.lump(S, lambda p: p.oval(860, 380, 92, 92, 0, 182, 340).fill(HILL), HILL, 860, 380, th=30, drop=0)
            an = t * 26; self.lump(S, lambda p: p.oval(cx, cy, r0).fill(HILL2), HILL2, cx, cy, -an, 70 * z + 20, dist=30); self.lump(S, lambda p: (p.oval(cx, cy, r0 - 12 * z), p.line(ROAD, 56 * z)), ROAD, cx, cy, -an, 20 * z, dist=8)
            for i in range(9):
                a = math.radians(i * 40 - an - 90); X, Y = cx + (r0 + 10 * z) * math.cos(a), cy + (r0 + 10 * z) * math.sin(a); Q = lambda d, e: (X + math.cos(a) * d * z - math.sin(a) * e * z, Y + math.sin(a) * d * z + math.cos(a) * e * z)
                self.lump(S, lambda p: (p.poly([Q(-6, 0), Q(70, 0)], False), p.line('#8C5A44', 20 * z)), '#8C5A44', X, Y, th=7, dist=6); self.lump(S, lambda p: p.oval(*Q(112, 0), 56 * z, 46 * z, math.degrees(a)).fill(TEAL), TEAL, X, Y, th=22 * z, dist=10)
            self.coach(S, cx, cy - r0 + 14 * z - 10 * z * b, .74 * z, t, ((40, (.4, -.5), 0), (7, (0, -.8), .75 if u < 1.2 else .3), None, (70, (.3, 0), 0)), squash=b)
        img = S.img; yy, xx = np.mgrid[0:H:8, 0:W:8].astype('f4'); v = 1.06 - .24 * (((xx - 540) / 760) ** 2 + ((yy - 830) / 1200) ** 2); img = img * cv2.resize(np.clip(v, .5, 1.1), (W, H))[..., None]
        p = Pen(); cap = next((c for c in self.caps if c[0] <= t < c[1]), None)
        if cap:
            for i, s in enumerate(cap[3]): p.letters(s, 540, 1560 + i * 100 - (len(cap[3]) - 1) * 50, 94, F); p.line(DARK, 20, keep=True); p.fill(dict(speaker='#FFD95A', man=CREAM, kid='#FFB3B8')[cap[2]])
        p.text(self.credit, 540, 1735, 32, SMALL, CREAM, a=.9); img = k.cast_shadow(img, p.layer(), 0, 4, 12, .5, DARK); img = k.over(img, p.layer())
        return (np.clip(img, 0, 1) * 255).astype(np.uint8)
