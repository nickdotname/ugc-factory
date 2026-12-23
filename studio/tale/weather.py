"""`weather`: an enamelled weather board with rubber magnets, mint sea and lemon land, a forecaster's hand. The country is Greg, in profile.
At night the board clears, and the lake with the lashes turns out to be an eye."""
import math, cv2, numpy as np
from . import kit as k
from .kit import Pen, W, H, clamp, ease, lerp, ramp, back, out
from .relief import Set

F, LAB, SMALL = 'Montserrat-ExtraBold.ttf', 'Fraunces-Italic.ttf', 'Inter-Medium.otf'
SEA, LAND, WHITE, GREY, RED, INKC, SUN = '#9ED3C2', '#F2D35E', '#FBFAF3', '#A9B4B4', '#D8432F', '#2C3A3C', '#F59A23'
# Greg, looking right: brow, nose, lips, chin, throat, the long back coast
COAST = [(560, 215), (690, 262), (770, 345), (792, 440), (778, 520), (800, 566), (868, 660), (880, 706), (838, 738), (800, 742), (806, 780), (846, 806), (842, 838), (800, 850), (836, 872), (834, 910), (786, 940), (800, 1000), (776, 1066), (690, 1100), (606, 1096), (560, 1150), (548, 1270), (330, 1270), (316, 1120), (240, 960), (176, 800), (160, 600), (200, 420), (300, 280), (430, 222)]


class Film:
    rate = 15

    def __init__(self, R, B, credit, seed):
        self.R, self.B, self.credit = R, B, credit; L = self.L = R.lines; n = lambda t: B.near(t) if len(B.t) else t; sd = R.said
        self.band = sd(1, 'doubt') - .15; self.sun = sd(2, 'bright') + .1; self.girl = sd(3, 'girl') - .1; self.since = sd(3, 'nineteen') - .1; self.hit = n(sd(4, 'clears') + .15); self.day = L[5]['a'] - .3; self.bird = sd(6, 'bird') - .05; self.dur = L[6]['b'] + 2.1
        self.caps = [(a, b, w, [r.replace('nineteen ninety-eight', '1998').replace(' nineteen', '').replace('nineteen ', '').replace('ninety-eight', '1998') for r in rows]) for a, b, w, rows in R.caps(940, F, 72, 2)]; self.caps[0] = (0,) + self.caps[0][1:]
        self.sfx = [('ding', 0, .4), ('clunk', self.band + .25, 1), ('clunk', self.band + .5, .7), ('clunk', self.sun + .2, 1), ('clunk', self.sun + .75, .7), ('clunk', self.girl + .2, 1), ('bell', self.girl + .4, .8), ('clunk', self.since + .15, .7), ('clunk', self.hit, 1.2), ('clunk', self.hit + .16, 1), ('clunk', self.hit + .3, .9), ('whoosh', self.hit, 1), ('bell', self.hit + .7, 1), ('clunk', self.day + .35, .9), ('chirp', self.bird, 1.3), ('clunk', self.bird + .12, .5), ('chirp', self.bird + 1.0, 1)]

    def magnet(self, S, d, c, x=0, y=0, a=1., thick=9, shine=.35):
        """A rubber shape on the enamel; a: how far on it is (it comes from the front and slaps down)."""
        if a <= 0: return
        S.piece(d, c, 0, round_=thick, drop=.34, dist=10 + 34 * (1 - min(1, a)), shine=shine)

    def cloud(self, S, x, y, s, a, c=GREY, rain=0, t=0.):
        def d(p):
            with p.at(x, y, 0, s * (1 + .8 * (1 - min(1, a)))): p.oval(-70, 10, 62); p.oval(0, -30, 80); p.oval(78, 8, 60); p.box(-110, 6, 224, 66, 33); p.fill(c)
        self.magnet(S, d, c, a=a)
        for i in range(rain):
            q = (t * 1.5 + i * .37) % 1; X, Y = x + (-70 + 46 * i) * s, y + (110 + 70 * q) * s
            self.magnet(S, lambda p: (p.oval(X, Y, 11 * s, 17 * s), p.fill(INKC)), INKC, a=a, thick=5)

    def arm(self, S, x, y, a):
        """The forecaster's hand, in from the bottom right; the finger tip is at (x, y)."""
        if a <= .01: return
        dx, dy = 520 * (1 - a), 760 * (1 - a); X, Y = x + dx, y + dy
        S.piece(lambda p: (p.soft([(X + 120, Y + 210), (X + 300, Y + 480), (X + 560, Y + 900)], closed=False), p.line('#4B6B58', 210)), '#4B6B58', 0, round_=46, drop=.4, dist=26); S.piece(lambda p: (p.soft([(X + 96, Y + 176), (X + 132, Y + 232)], closed=False), p.line(WHITE, 176)), WHITE, 0, round_=22, drop=.2, dist=10)
        def hd(p): p.soft([(X + 30, Y + 60), (X + 66, Y + 116), (X + 100, Y + 160)], closed=False); p.line('#C98A63', 128); p.soft([(X, Y), (X + 24, Y + 46), (X + 50, Y + 100)], closed=False); p.line('#C98A63', 46); p.soft([(X - 18, Y + 96), (X + 8, Y + 112), (X + 50, Y + 130)], closed=False); p.line('#C98A63', 42)
        S.piece(hd, '#C98A63', 0, round_=18, drop=.45, dist=20); S.piece(lambda p: p.oval(X + 2, Y + 3, 13, 17, -28).fill('#F0C6A8'), '#F0C6A8', 0, round_=5, drop=0)

    def bike(self, p, x, y, s, t):
        for q in (-62, 62):
            p.oval(x + q * s, y, 44 * s); p.line(INKC, 11 * s)
            for i in range(3): a = t * 5 + i * 1.047; p.c.move_to(x + q * s - 40 * s * math.cos(a), y - 40 * s * math.sin(a)); p.c.line_to(x + q * s + 40 * s * math.cos(a), y + 40 * s * math.sin(a))
            p.line(INKC, 4 * s)
        p.poly([(x - 62 * s, y), (x - 18 * s, y - 60 * s), (x + 44 * s, y - 60 * s), (x, y), (x - 62 * s, y)]); p.line(INKC, 11 * s); p.poly([(x + 62 * s, y), (x + 44 * s, y - 84 * s)], False); p.line(INKC, 11 * s)

    def girl_(self, S, x, y, s, a, t):
        if a <= 0: return
        z = s * (1 + .8 * (1 - min(1, a))); hair = 12 * math.sin(t * 6)
        self.magnet(S, lambda p: p.box(x - 132 * z, y - 226 * z, 264 * z, 290 * z, 40 * z).fill(WHITE), WHITE, a=a)
        S.piece(lambda p: self.bike(p, x, y, z, t), None, 0, round_=4, drop=.2, dist=4); w = t * 5
        def g(p):
            kn = (x + 14 * z + 18 * z * math.cos(w), y - 40 * z + 14 * z * math.sin(w)); p.soft([(x - 18 * z, y - 76 * z), kn, (x + 16 * z * math.cos(w), y + 14 * z * math.sin(w))], closed=False); p.line('#E7A987', 15 * z); p.poly([(x - 24 * z, y - 142 * z), (x + 8 * z, y - 142 * z), (x + 20 * z, y - 70 * z), (x - 46 * z, y - 66 * z)]).fill(RED); p.soft([(x - 6 * z, y - 128 * z), (x + 24 * z, y - 104 * z), (x + 44 * z, y - 86 * z)], closed=False); p.line('#E7A987', 12 * z); p.oval(x - 4 * z, y - 172 * z, 27 * z).fill('#E7A987'); p.soft([(x + 14 * z, y - 196 * z), (x - 20 * z, y - 206 * z), (x - 38 * z, y - 172 * z), (x - 76 * z, y - (158 * z) + hair), (x - 34 * z, y - 142 * z), (x - 22 * z, y - 172 * z)]).fill('#6B3B1F'); p.oval(x + 10 * z, y - 172 * z, 4 * z).fill(INKC)
        S.piece(g, None, 0, round_=4, drop=.2, dist=4)

    def draw(self, t):
        t = min(t, self.dur - 1e-3); b = self.B.pulse(t); u = lambda a, w=.3: back(ramp(t, a, a + w), 1.3) if t > a else 0.; nt = ease(ramp(t, self.hit, self.hit + .5)) * (1 - ease(ramp(t, self.day, self.day + .5))); day2 = t > self.day + .25; fall = max(0, t - self.hit)
        z = 1.10 - .10 * out(ramp(t, 0, 1.4)) + .05 * ramp(t, 1.4, self.hit) + .16 * nt + (.14 * ease(ramp(t, self.bird - .6, self.bird + 1.6)) if day2 else 0); fx, fy = (540, 760) if not nt else (lerp(540, 610, nt), lerp(760, 640, nt))
        if day2: q = ease(ramp(t, self.bird - .6, self.bird + 1.6)); fx, fy = lerp(fx, 640, q), lerp(fy, 640, q)
        T = lambda p: (p.c.translate(540, 760), p.c.scale(z, z), p.c.translate(-fx, -fy)); X = lambda x: 540 + (x - fx) * z; Y = lambda y: 760 + (y - fy) * z
        sea, land = k.mix(SEA, '#17423E', nt), k.mix(LAND, '#6E7F45', nt); p = Pen(sea)
        with p:
            T(p)
            for i in range(17): p.c.move_to(-300 + i * 110, -300); p.c.line_to(-300 + i * 110, 2100); p.c.move_to(-300, -200 + i * 130); p.c.line_to(1500, -200 + i * 130)
            p.line(WHITE, 2.5, .28 * (1 - .6 * nt))
            for j in range(3): p.soft([(x + (12 + 9 * j) * (1 if x > 500 else -1) * 1.5, y) for x, y in COAST]); p.line(WHITE, 4, (.5, .3, .16)[j])
        S = Set(p.bgr().astype('f4') / 255)
        blink = 1 if (t % 2.9) < .13 else 0; smile = ease(ramp(t, self.bird + .5, self.bird + 1.1)) if day2 else 0; coast = [(x + (10 * smile if 730 < y < 860 and x > 790 else 0), y - (10 * smile if 730 < y < 860 else 0)) for x, y in COAST]
        def ld(p):
            with p: T(p); p.soft(coast, k=.8); p.fill(land)
        S.piece(ld, land, 0, round_=10, drop=.30, dist=12, shine=.15)
        q = Pen(); vis = 1 - .75 * nt
        with q:
            T(q)
            for x, y, r, s in ((430, 380, -8, 'Browborough'), (300, 775, 0, 'Great Ear'), (930, 645, 0, 'Nose Point'), (690, 800, 0, 'Upper Lip'), (690, 880, 0, 'Lower Lip'), (640, 1030, 4, 'Chin-on-Sea'), (440, 1215, 0, 'The Neck')):
                with q.at(x, y, r): q.text(s, 0, 0, 38, LAB, k.mix(INKC, WHITE, nt), a=vis)
            for x, y in ((360, 410), (650, 830), (560, 1040)): q.oval(x, y - 44, 8).fill(RED, vis)
            q.soft([(236, 560), (270, 520), (330, 540), (330, 620), (280, 700), (250, 690)], closed=False).line(k.mix(INKC, WHITE, nt), 7, .55)
            q.text('GREG', 390, 950, 128, F, k.mix('#C9A93A', '#8FA05C', nt), a=.8)
        S.img = k.over(S.img, q.layer())
        # the lake; at night, an eye
        ex, ey = 640, 520; op = max(nt, 1. if day2 else 0); op = op * (1 - blink * (op > .9))
        def white(p):
            with p: T(p); h = lerp(20, 46, op); p.soft([(ex - 92, ey + 6), (ex - 40, ey - h), (ex + 36, ey - h), (ex + 88, ey), (ex + 34, ey + h * .7), (ex - 40, ey + h * .72)]); p.fill(k.mix('#5FA79A', WHITE, clamp(op * 1.6)))
        S.piece(white, None, 0, round_=8, drop=.25, dist=5)
        if op > .15:
            lk = (.9, -.1 + .5 * math.sin(t * 1.3)) if not day2 else (0.1, 0.) if t < self.bird - .2 else (.35, -1.0); wm = Pen(); white(wm); wa = wm.raw()[..., 3:].astype('f4') / 255; ir = Pen()
            with ir: T(ir); x, y = ex + 30 * lk[0], ey - 2 + 24 * lk[1]; ir.oval(x, y, 36).fill('#4E8F6C'); ir.oval(x, y, 19).fill('#10201E'); ir.oval(x - 11, y - 13, 8).fill(WHITE)
            c, a = ir.layer(); S.img = S.img * (1 - a * wa) + c * wa
        lash = Pen()
        with lash:
            T(lash)
            for i in range(4): lash.c.move_to(ex - 30 + 34 * i, ey - lerp(22, 46, op)); lash.c.line_to(ex - 26 + 44 * i, ey - lerp(44, 78, op))
            lash.line(INKC, 8, .9)
        S.img = k.over(S.img, lash.layer())
        if nt > .05:                                       # he can see for miles
            bm = Pen(); a = math.radians(-6 + 9 * math.sin(t * .9)); x0, y0 = X(ex + 40), Y(ey); bm.poly([(x0, y0 - 14), (x0 + 1500 * math.cos(a - .17), y0 + 1500 * math.sin(a - .17)), (x0 + 1500 * math.cos(a + .17), y0 + 1500 * math.sin(a + .17)), (x0, y0 + 14)]).fill('#F9EDB2', .42 * nt); r = np.random.RandomState(5)
            for i in range(46): x, y = r.uniform(180, 780), r.uniform(280, 1220); tw = .6 + .4 * math.sin(t * 4 + i); bm.oval(X(x), Y(y), 5 * tw + 2).fill('#FFE9A0', nt * tw) if (x - 470) ** 2 / 290 ** 2 + (y - 640) ** 2 / 400 ** 2 < 1 else None
            for i in range(40): x, y = r.uniform(-100, 1180), r.uniform(-60, 1500); bm.oval(X(x), Y(y), 3.5).fill(WHITE, nt * (.4 + .4 * math.sin(t * 3 + i))) if (x - 470) ** 2 / 390 ** 2 + (y - 700) ** 2 / 560 ** 2 > 1 else None
            c, a = bm.layer(); S.img = S.img * (1 - a) + c
        # magnets. At `hit` they lose their hold
        drop = lambda i: 1900 * max(0, fall - .06 * i) ** 2 if not day2 else 0; dr = 34 * max(0, t - self.band) if t < self.hit else 34 * (self.hit - self.band)
        if t < self.day + .2:
            a = u(self.band)
            for i, (x, y, s, c) in enumerate(((110, 420, 1.0, GREY), (190, 640, 1.15, '#8C989A'), (90, 870, .95, GREY))):
                if a > 0 and drop(i) < 1700: self.cloud(S, X(x + dr * (1 + .2 * i) - 300 * (1 - min(1, a)) + 6 * math.sin(t * 2 + i)), Y(y) + drop(i), s * z, min(1, a), c, 4 if fall == 0 else 0, t)
            if a > .9 and drop(3) < 1700:
                fxx = 300 + dr; fr = [(fxx + 40 * math.sin(j * .9 + t), 330 + j * 90) for j in range(8)]
                S.piece(lambda p: (p.soft([(X(x), Y(y) + drop(3)) for x, y in fr], closed=False), p.line(INKC, 13)), INKC, 0, round_=5, drop=.3, dist=7)
                for j in range(1, 7): x, y = X(fr[j][0]), Y(fr[j][1]) + drop(3); S.piece(lambda p: p.poly([(x, y - 26), (x + 40, y), (x, y + 26)]).fill(INKC), INKC, 0, round_=5, drop=.3, dist=6)
                x, y = X(fxx + 30), Y(300) + drop(4); w = k.width('DOUBT', F, 58) / 2 + 26; S.piece(lambda p: p.box(x - w, y - 52, 2 * w, 76, 16).fill(WHITE), WHITE, 0, round_=7, drop=.35, dist=9); q = Pen(); q.text('DOUBT', x, y + 7, 58, F, INKC); S.img = k.over(S.img, q.layer())
            a = u(self.sun)
            for i, (x, y, s, d) in enumerate(((520, 800, 1., 0), (700, 985, .62, .5))):
                a = u(self.sun + d)
                if a > 0 and drop(i + 4) < 1700:
                    zz = s * z * (1 + .8 * (1 - min(1, a))) * (1 + .05 * b); xx, yy = X(x), Y(y) + drop(i + 4)
                    self.magnet(S, lambda p: p.poly([(xx + (118 if j % 2 else 84) * zz * math.cos(j * math.pi / 12 + t * .5), yy + (118 if j % 2 else 84) * zz * math.sin(j * math.pi / 12 + t * .5)) for j in range(24)]).fill(SUN), SUN, a=a); self.magnet(S, lambda p: p.oval(xx, yy, 66 * zz).fill('#FFC53A'), '#FFC53A', a=a)
        elif day2:
            a = u(self.day + .3); [self.cloud(S, X(x + 20 * (t - self.day) + 6 * math.sin(t * 2 + i)), Y(y), s * z, min(1, a), c, 3, t) for i, (x, y, s, c) in enumerate(((110, 440, .95, GREY), (200, 660, 1.05, '#8C989A')))]
        self.girl_(S, X(905), Y(1130), .86 * z, u(self.girl), t if t > self.girl else 0)                # she stays
        a = u(self.since)
        if a > 0:
            x, y = X(905), Y(1236); q = min(1.3, a); S.piece(lambda p: p.box(x - 104 * z * q, y - 40 * z * q, 208 * z * q, 72 * z * q, 14).fill(RED), RED, 0, round_=6, drop=.3, dist=8); g = Pen(); g.text('since 1998', x, y + 12 * z, 38 * z, F, WHITE, track=-.02); S.img = k.over(S.img, g.layer()) if a > .8 else S.img
        if t > self.bird - .02:                            # the bird
            q = out(ramp(t, self.bird - .02, self.bird + .5), 2); hop = abs(math.sin((t - self.bird) * 5)) * 16 * (t > self.bird + .6); x, y = X(lerp(1180, 676, q)), Y(lerp(120, 236, q)) - 150 * math.sin(math.pi * q) * (q < 1) - hop; s = 1.0 * z; fl = math.sin(t * 24) if q < 1 else -.6 + .3 * math.sin(t * 5) * (hop > 6)
            S.piece(lambda p: (p.poly([(x - 8 * s, y + 34 * s), (x - 12 * s, y + 62 * s)], False), p.poly([(x + 14 * s, y + 34 * s), (x + 14 * s, y + 62 * s)], False), p.line(INKC, 7 * s)), INKC, 0, round_=2, drop=.3, dist=5)
            S.piece(lambda p: p.soft([(x - 66 * s, y - 34 * s), (x - 30 * s, y - 58 * s), (x + 10 * s, y - 40 * s), (x + 60 * s, y - 14 * s), (x + 116 * s, y - 34 * s), (x + 108 * s, y + 4 * s), (x + 50 * s, y + 32 * s), (x - 20 * s, y + 38 * s), (x - 60 * s, y + 8 * s)]).fill(RED), RED, 0, round_=11, drop=.4, dist=11, shine=.4); S.piece(lambda p: p.poly([(x - 62 * s, y - 34 * s), (x - 104 * s, y - 20 * s), (x - 60 * s, y - 10 * s)]).fill(SUN), SUN, 0, round_=5, drop=.2, dist=5)
            S.piece(lambda p: p.soft([(x - 6 * s, y - 14 * s), (x + 40 * s, y - (18 + 70 * fl) * s), (x + 78 * s, y - (6 + 50 * fl) * s), (x + 40 * s, y + 14 * s)]).fill('#A82F20'), '#A82F20', 0, round_=6, drop=.3, dist=6); g = Pen(); g.oval(x - 40 * s, y - 32 * s, 7 * s).fill(INKC); S.img = k.over(S.img, g.layer())
        # the hand that puts things on
        for a0, x, y, w in ((-.4, 640, 300, 1.7), (self.band + .02, 330, 470, .75), (self.sun + .0, 600, 860, 1.3), (self.girl, 960, 1080, 1.1)):
            a = ease(ramp(t, a0 - .3, a0 + .12)) * (1 - ease(ramp(t, a0 + w, a0 + w + .4)))
            if a > .01: self.arm(S, X(x + 26 * math.sin(t * 3)), Y(y), a)
        img = S.img; p = Pen()                             # the frame of the board, the strip below
        p.box(0, 1370, W, 600).fill(k.mix('#EFE9DA', '#22302E', nt)); p.box(0, 1370, W, 10).fill(RED); cap = next((c for c in self.caps if c[0] <= t < c[1]), None)
        if cap:
            for i, r_ in enumerate(cap[3]): p.text(r_, 540, 1540 + i * 88 - (len(cap[3]) - 1) * 42, 76, F, k.mix(INKC, WHITE, nt), track=-.02)
        p.text(self.credit, 540, 1716, 30, SMALL, k.mix(INKC, WHITE, nt), a=.75); img = k.over(img, p.layer())
        yy = np.linspace(0, 1, H, dtype='f4')[:, None, None]; sh = np.clip(1 - np.abs(yy * H - 260 - 40 * math.sin(t * .6)) / 170, 0, 1) * .10 * (1 - nt); img = img + sh * (1 - img)            # a studio lamp on the enamel
        return (np.clip(img * k.paper(12, .006, .006), 0, 1) * 255).astype(np.uint8)
