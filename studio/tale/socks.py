"""`socks`: a talk show for two sock puppets. Real-looking wool (every piece is a flat shape given stitches, a round shadow and a shadow on what is
behind it), a tomato curtain, a mustard desk. One of them has noticed the hand. The camera goes to look: down the arm, to whoever is moving it,
who is a sock, with an arm in it."""
import math, cv2, numpy as np
from . import kit as k
from .kit import Pen, W, H, clamp, ease, lerp, ramp, back, out

F, SMALL = 'TitanOne-Regular.ttf', 'Poppins-Bold.ttf'
TOMATO, MUST, CREAM, OAT, GREYW, FOREST, RUST, DARK, TEAL = '#C93A24', '#D99A2B', '#F2E3C4', '#D8C09A', '#8E8C86', '#3F6B45', '#A8452A', '#2A1D18', '#2E6E68'


def knit_tile(n=2600, cw=26, ch=20):
    """Stocking stitch: rows of little Vs, lit."""
    y, x = np.mgrid[0:ch * 4, 0:cw * 4].astype('f4') / 4; u = (x / cw) - .5; s = np.sign(u); v = (y / ch - (1 - np.abs(u) * 2) * .55) % 1.0; q = np.abs(np.abs(u) - .25) / .25
    h = np.sqrt(np.clip(1 - q ** 2, 0, 1)) * np.sqrt(np.clip(1 - (np.abs(v - .5) / .5) ** 2, 0, 1)); h = cv2.resize(h.astype('f4'), (cw, ch), interpolation=cv2.INTER_AREA); t = np.tile(h, (n // ch + 1, n // cw + 1))[:n, :n]
    f = k.noise(3, 3, n, n) * .10 + k.noise(4, 60, n, n, 2) * .05; return (.62 + .52 * t + f * .8).astype('f4')


KNIT = None


class Set:
    """A picture built from soft pieces, back to front."""
    def __init__(self, bg): self.img = bg

    def piece(self, draw, color=None, knit=1., at=(0, 0), turn=0., size=1., round_=26, drop=.42, dist=16, shine=0.):
        """draw(pen) makes the shape (any colours; color=None keeps them). knit: how much of the stitch shows; at/turn/size: where the wool's own grid is."""
        p = Pen(); draw(p); c, a = p.layer(); ys = np.flatnonzero(a[::8, ::8, 0].max(1)); xs = np.flatnonzero(a[::8, ::8, 0].max(0))
        if not len(ys): return
        m = 72; y0, y1, x0, x1 = max(0, ys[0] * 8 - m), min(H, ys[-1] * 8 + 8 + m), max(0, xs[0] * 8 - m), min(W, xs[-1] * 8 + 8 + m); s = (slice(y0, y1), slice(x0, x1)); c, a = c[s], a[s]; A = a[..., 0]
        if color is not None: c = np.array(k.rgb(color)[::-1], 'f4') * a
        if knit:
            q = math.radians(turn); n = KNIT.shape[0]; ct, st = math.cos(q) / size, math.sin(q) / size; M = np.float32([[ct, st, n / 2 + (x0 - at[0]) * ct + (y0 - at[1]) * st], [-st, ct, n / 2 + (x0 - at[0]) * -st + (y0 - at[1]) * ct]])
            w = cv2.warpAffine(KNIT, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_WRAP); c = c * (1 + knit * (w - 1))[..., None]
            e = cv2.GaussianBlur(A, (0, 0), 1.6); fz = np.clip((e - .5 + .30 * np.maximum(np.roll(k.noise(12, 2), (y0, x0), (0, 1))[:y1 - y0, :x1 - x0], -.7)) * 2.2 + .5, 0, 1); c = c / np.maximum(a, 1e-3) * np.minimum(fz, np.maximum(A, .0) * 1.0)[..., None]; a = np.minimum(fz, A)[..., None]; A = a[..., 0]
        if round_:                                         # round: the light is up and to the left
            d = 2; hh = cv2.GaussianBlur(cv2.resize(A, None, fx=1 / d, fy=1 / d, interpolation=cv2.INTER_AREA), (0, 0), round_ / d); gx = cv2.Sobel(hh, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(hh, cv2.CV_32F, 0, 1, ksize=3); L = (gx * .55 + gy * .85) * round_ / d * .42; L = cv2.resize(np.clip(L, -.55, .40) + .16 * (hh - .75), (x1 - x0, y1 - y0)); c = c * (1 + L)[..., None] + shine * np.maximum(L, 0)[..., None] * a
        if drop: sh = cv2.warpAffine(A, np.float32([[1, 0, dist * .5], [0, 1, dist]]), (x1 - x0, y1 - y0)); sh = cv2.resize(cv2.GaussianBlur(sh[::4, ::4], (0, 0), dist * .22), (x1 - x0, y1 - y0))[..., None]; self.img[s] *= 1 - drop * sh
        self.img[s] = self.img[s] * (1 - a) + c


def curtain(t, dx=0., dy=0., z=1.):
    x = (np.arange(W, dtype='f4') - 540) / z + 540 + dx; f = .5 + .5 * np.sin(x * .052 + .9 * np.sin(x * .011) + .10 * math.sin(t * 1.1)); f = f ** 1.4; y = np.linspace(1.04, .74, H, dtype='f4')[:, None]
    c = np.array(k.rgb(TOMATO)[::-1], 'f4') * (.36 + .80 * f)[None, :, None]; return np.repeat(c, H, 0) * y[..., None]


class Sock:
    """A puppet. (x, y) is where its neck meets the desk, s its size; m how open its mouth is; look its button eyes; tilt its whole head."""
    def __init__(self, main, heel, stripe=None, eyes=(34, 34), hair=None, tie=None, flip=1, brow=DARK): self.main, self.heel, self.stripe, self.eyes, self.hair, self.tie, self.flip, self.brow = main, heel, stripe, eyes, hair, tie, flip, brow

    def draw(self, S, x, y, s, t, m=0., look=(0, 0), tilt=0., sag=0., lid=0., worry=0., hand=True, length=560):
        """sag 1: nobody is in it."""
        q = self; f = q.flip; hx, hy = x + (30 * f + 130 * sag * f) * s, y - (length * (1 - .62 * sag)) * s; tl = tilt + 62 * sag * f; m = m * (1 - sag); top = hx, hy
        def body(p, w=1.):
            p.soft([(x - 120 * s, y + 200 * s), (x - 104 * s, y - 60 * s), (lerp(x, hx, .5) - 108 * s, lerp(y, hy, .55 + .2 * sag)), (hx - 96 * s, hy + 40 * s), (hx + 60 * s, hy + 60 * s), (lerp(x, hx, .5) + 104 * s, lerp(y, hy, .5 + .2 * sag)), (x + 112 * s, y - 60 * s), (x + 124 * s, y + 200 * s)], k=.9)
        S.piece(lambda p: (body(p), p.fill(q.main)), q.main, 1., (x, y), 0, 1.0 * s ** .5, 46 * s, .5, 26)
        if q.stripe:
            for i in range(4):
                def st(p, i=i): body(p); p.clip(); yy = y - 40 * s - i * 86 * s * (1 - .5 * sag); p.box(x - 300 * s, yy, 900 * s, 36 * s).fill(q.stripe)
                S.piece(st, q.stripe, 1., (x, y), 0, s ** .5, 46 * s, 0)
        # the head: a jaw below, a snout above, the dark in between
        def loc(p): p.c.translate(hx, hy); p.c.rotate(math.radians(tl)); p.c.scale(s * f, s)
        op = 38 * m
        def jaw(p):
            with p: loc(p); p.c.rotate(math.radians(op * .55)); p.soft([(-90, 20), (40, 6), (190, 22), (236, 62), (190, 104), (40, 116), (-80, 96)]).fill(q.heel)
        def gape(p):
            with p: loc(p); p.c.rotate(math.radians(op * .18)); p.soft([(-70, 0), (60, -20), (200, -10), (214, 40), (196, 70 + 20 * m), (60, 70), (-70, 60)]).fill('#5E1414')
        def tongue(p):
            with p: loc(p); p.c.rotate(math.radians(op * .45)); p.soft([(10, 22), (110, 16), (172, 34), (110, 56), (10, 54)]).fill('#D9705E')
        def head(p):
            with p: loc(p); p.c.rotate(math.radians(-op * .45)); p.soft([(-128, 70), (-150, -40), (-110, -150), (0, -186), (100, -140), (190, -72), (244, -20), (226, 26), (150, 40), (40, 34), (-40, 60), (-80, 108)]).fill(q.main)
        def toe(p):
            with p: loc(p); p.c.rotate(math.radians(-op * .45)); p.soft([(-128, 70), (-150, -40), (-110, -150), (0, -186), (100, -140), (190, -72), (244, -20), (226, 26), (150, 40), (40, 34), (-40, 60), (-80, 108)]).clip(); p.soft([(150, -120), (128, -30), (150, 60), (300, 60), (300, -120)]).fill(q.heel)
        S.piece(gape, '#5E1414', .5, (hx, hy), tl, s ** .5, 8, 0)
        if m > .1: S.piece(tongue, '#D9705E', .3, (hx, hy), tl, s ** .5, 10, .2, 6)
        S.piece(jaw, q.heel, 1., (hx, hy), tl, s ** .5, 24 * s, .4, 14); S.piece(head, q.main, 1., (hx, hy), tl - op * .45 * f, s ** .5, 52 * s, .45, 16); S.piece(toe, q.heel, 1., (hx, hy), tl - op * .45 * f, s ** .5, 46 * s, 0)
        if q.hair:
            def hair(p):
                with p:
                    loc(p); p.c.rotate(math.radians(-op * .45))
                    for i in range(9): a = -150 + i * 13 + 6 * math.sin(t * 5 + i); r = math.radians(a); p.soft([(-40 + i * 6, -166), (-40 + i * 9 + 60 * math.cos(r), -170 + 70 * math.sin(r)), (-40 + i * 11 + 92 * math.cos(r + .5), -170 + 104 * math.sin(r + .3))], closed=False).line(q.hair, 13)
            S.piece(hair, q.hair, 0, round_=5, drop=.4, dist=8)
        def eyes(p, which):
            with p:
                loc(p); p.c.rotate(math.radians(-op * .45))
                for i, (ex, ey) in enumerate(((-12, -128), (72, -112))):
                    r = q.eyes[i]
                    if which == 0: p.oval(ex, ey, r + 9).fill(CREAM)
                    elif which == 1: p.oval(ex + 9 * look[0] * f, ey + 9 * look[1], r * .72).fill('#241815')
                    elif which == 2: [p.oval(ex + 9 * look[0] * f + a, ey + 9 * look[1] + b, 3.2).fill('#C9B79C') for a in (-6, 6) for b in (-6, 6)]
                    elif which == 3:
                        with p: h = (r + 12) * 2 * lid; p.box(ex - r - 20, ey - r - 14, 2 * r + 40, h + 2).clip(); p.oval(ex, ey, r + 12).fill(q.main)
                    else: w = worry; p.soft([(ex - 34, ey - r - 18 + (16 if i == 0 else -14) * w), (ex, ey - r - 27), (ex + 34, ey - r - 18 + (-14 if i == 0 else 16) * w)], closed=False).line(q.brow, 13)
        S.piece(lambda p: eyes(p, 0), CREAM, 0, round_=9, drop=.35, dist=7); S.piece(lambda p: eyes(p, 1), None, 0, round_=8, drop=.3, dist=5, shine=1.6); S.piece(lambda p: eyes(p, 2), None, 0, round_=0, drop=0)
        if lid > .03: S.piece(lambda p: eyes(p, 3), q.main, .8, (hx, hy), tl, s ** .5, 10, .25, 5)
        S.piece(lambda p: eyes(p, 4), None, 0, round_=5, drop=.3, dist=6)
        if q.tie:
            bx, by = lerp(x, hx, .42) + 24 * f * s, lerp(y, hy, .52)
            S.piece(lambda p: p.poly([(bx - 58 * s, by - 34 * s), (bx, by - 6 * s), (bx + 58 * s, by - 34 * s), (bx + 58 * s, by + 34 * s), (bx, by + 6 * s), (bx - 58 * s, by + 34 * s)]).fill(q.tie), q.tie, .7, (bx, by), 90, .8, 12, .45, 9)
        return hx, hy


CARL = Sock(GREYW, RUST, None, (36, 36), None, TOMATO, 1)
DENNIS = Sock(OAT, FOREST, FOREST, (28, 38), RUST, None, -1)
HER = Sock('#C2703A', CREAM, CREAM, (40, 40), DARK, None, 1)


class Film:
    rate = 12

    def __init__(self, R, B, credit, seed):
        global KNIT
        if KNIT is None: KNIT = knit_tile()
        self.R, self.B, self.credit = R, B, credit; L = self.L = R.lines; n = lambda t: B.near(t) if len(B.t) else t
        self.look = L[5]['b'] + .35; self.hit = n(self.look + .75); self.up = L[6]['a'] - .28; self.drop = R.said(6, 'back') + .10; self.cut_voice = self.drop + .06; self.dur = self.drop + 2.1
        self.caps = R.caps(920, F, 80, 3); self.caps[0] = (0,) + self.caps[0][1:]; self.caps[-1] = self.caps[-1][:1] + (self.drop + .5, 'host', ["We'll be right ba\u2014"])
        self.sfx = [('laugh', L[2]['b'] - .1, 1.2), ('laugh', L[0]['a'] - .2, .5), ('squeak', L[3]['a'] - .2, .6), ('whoosh', self.look + .1, 1), ('thud', self.hit, .9), ('whoosh', self.hit + 1.15, .8), ('thud', self.hit + 1.75, 1.2), ('whoosh', self.up - .15, 1.2), ('thud', self.drop + .16, 1.1), ('thud', self.drop + .28, .9), ('clunk', self.drop + 1.2, .8)]
        self.hush = [(L[5]['a'] - .3, self.look, .35), (self.drop, self.dur, .06)]
        self.shots = [(0, 'two'), (L[1]['a'] - .12, 'd'), (L[2]['a'] - .1, 'c'), (L[3]['a'] - .15, 'd'), (L[4]['a'] - .1, 'c'), (L[4]['b'] + .2, 'd'), (self.look, 'down'), (self.up, 'two')]

    def desk(self, S, y, z, cx=540, sign=True, tall=1400):
        S.piece(lambda p: p.box(cx - 760 * z, y, 1520 * z, tall * z, 40).fill(MUST), MUST, .55, (cx, y), 0, 1.5 * z, 20, .5, 20)
        S.piece(lambda p: p.box(cx - 790 * z, y - 26 * z, 1580 * z, 62 * z, 28).fill(RUST), RUST, .7, (cx, y), 90, z, 14, .4, 12)
        if sign: S.piece(lambda p: p.text('THE SOCK HOUR', cx, y + 148 * z, 104 * z, F, CREAM), CREAM, .6, (cx, y), 0, .7 * z, 5, .4, 7)

    def mug(self, S, x, y, z, c):
        S.piece(lambda p: p.oval(x + 52 * z, y - 52 * z, 26 * z, 30 * z).line(c, 15 * z), c, .5, (x, y), 0, z, 6, .4, 8); S.piece(lambda p: p.box(x - 48 * z, y - 104 * z, 96 * z, 108 * z, 16 * z).fill(c), c, .6, (x, y), 0, .8 * z, 18, .45, 10)

    def arm(self, S, x, y0, y1, s, c, c2, sway=0., xb=None):
        """A sleeve, coming up."""
        xb = x if xb is None else xb; xm = lerp(x, xb, .28)
        def shape(p): p.soft([(x - 92 * s, y0), (xm - 112 * s + sway, (y0 + y1) / 2), (xb - 128 * s, y1), (xb + 128 * s, y1), (xm + 112 * s + sway, (y0 + y1) / 2), (x + 92 * s, y0)], k=.8)
        S.piece(lambda p: (shape(p), p.fill(c)), c, 1., (x, y0), 0, 1.2 * s ** .5, 44 * s, .5, 24)
        for i in range(int(abs(y1 - y0) / (150 * s)) + 1):
            def st(p, i=i): shape(p); p.clip(); p.box(x - 300 * s, y0 + (60 + i * 150) * s, 600 * s, 60 * s).fill(c2)
            S.piece(st, c2, 1., (x, y0), 0, 1.2 * s ** .5, 44 * s, 0)

    def draw(self, t):
        t = min(t, self.dur - 1e-3); R, L = self.R, self.L; b = self.B.pulse(t); shot = [n for a, n in self.shots if t >= a][-1]; sa = [a for a, n in self.shots if t >= a][-1]; u = t - sa; mc, md = min(1, R.level(t, 'host') * 1.1), min(1, R.level(t, 'dennis') * 1.1)
        if t >= self.cut_voice: mc = 0
        bl = lambda o, q=2.7: 1. if (t + o) % q < .14 and t > .4 else 0.; S = None; wv = lambda a, sp, o=0: a * math.sin(t * sp + o)
        if shot == 'two':
            gone = t >= self.up; sg = ease(clamp((t - self.drop) / .28)) if gone else 0; sgd = 1. if gone and t > self.drop + .12 else 0.; sgd = ease(clamp((t - self.drop - .12) / .28)) if gone else 0; z = 1 + .02 * u; S = Set(curtain(t, 0, 0, z)); y = 1230
            self.backdrop(S, t, b)
            lookc = ((.6, 0) if u < 1.6 and not gone else (0, 0)) if not gone else (0, 0); CARL.draw(S, 212, y + 60, 1.12 * z, t, mc, lookc, wv(3, 2.3) - 4 * mc - 5 * b * (1 - sg), sag=sg, lid=max(bl(0), .55 * sg)); DENNIS.draw(S, 872, y + 60, 1.08 * z, t + 1, md, (-.9, .2) if not gone else (0, .4), wv(3, 1.9, 1) + 4 * b * (1 - sgd), sag=sgd, lid=max(bl(1.1), .55 * sgd), worry=1)
            self.desk(S, y, 1.0); self.mug(S, 450, y - 22, 1, TEAL); self.mug(S, 612, y - 22, 1, CREAM)
        elif shot in 'cd':
            z = 1.62 + .05 * u; S = Set(curtain(t, -240 if shot == 'c' else 300, 0, 1.6)); y = 1310
            if shot == 'c': CARL.draw(S, 400, y + 60, z, t, mc, (.7 + .2 * math.sin(t), 0), wv(3, 2.3) - 5 * mc, lid=max(bl(0), .28 if t < self.L[3]['a'] else 0)); self.desk(S, y, 1.5, 700, False); self.mug(S, 850, y - 30, 1.5, TEAL)
            else:
                w = L[4]['b'] + .2 <= t < L[5]['a'] - .05; lk = (0, 1) if w else (-.9, 0) if md < .15 else (0, 0); tl = (12 + wv(4, 7)) if w else wv(4, 2.1) + 5 * md
                if L[3]['a'] <= t < L[4]['a']: lk = (0, .9) if math.sin(t * 3) > .2 else (0, -.1)
                DENNIS.draw(S, 640, y + 60, z, t, md, lk, tl, lid=bl(.5, 2.2), worry=1); self.desk(S, y, 1.5, 380, False); self.mug(S, 210, y - 30, 1.5, CREAM)
        else:                                            # down
            a = ease(ramp(u, .12, .85)); c = ease(ramp(t, self.hit + 1.1, self.hit + 1.75)); Y = lerp(0, 1500, a) + 1560 * c; dim = 1 - .30 * a; S = Set(curtain(t) * lerp(1, .62, a))
            if Y > 200:                                   # under the desk: two sleeves, and who they belong to
                g = 3260 - Y
                if Y > 1300: self.arm(S, 540, g - 260, g + 1900, 1.5, TEAL, CREAM, wv(10, 2))
                self.arm(S, 212, 1600 - Y, 3150 - Y, 1.05, HER.main, CREAM, wv(8, 3), 470); self.arm(S, 872, 1600 - Y, 3150 - Y, 1.05, HER.main, CREAM, wv(8, 2.6, 1), 610)
                lk = (0, -1) if t < self.hit + .35 else (0, 0) if t < self.hit + .85 else (0, 1); HER.draw(S, 510, 3180 - Y, 1.42, t, .55 * clamp((t - self.hit - .35) / .2) * (1 - c), lk, wv(3, 2) - 6 * (t < self.hit + .35), lid=1 if self.hit + .55 < t < self.hit + .7 else 0, length=500)
            if Y < 1500: self.backdrop(S, t, 0, -Y); CARL.draw(S, 212, 1290 - Y, 1.14, t, 0, (0, 1), 10); DENNIS.draw(S, 872, 1290 - Y, 1.10, t, 0, (0, 1), -10, worry=1)
            if Y < 1900: self.desk(S, 1230 - Y, 1.0, tall=600)
            S.img *= dim
        img = S.img; yy, xx = np.mgrid[0:H:8, 0:W:8].astype('f4'); v = 1.10 - .50 * (((xx - 540) / 760) ** 2 + ((yy - 830) / 1200) ** 2); img = img * cv2.resize(np.clip(v, .3, 1.1), (W, H))[..., None]
        p = Pen(); cap = next((c for c in self.caps if c[0] <= t < c[1]), None)
        if cap:
            for i, s in enumerate(cap[3]): p.letters(s, 540, (1580 if len(cap[3]) > 2 else 1530) + i * 96 - (len(cap[3]) - 1) * 46, 86, F); p.line('#2A130C', 17, keep=True); p.fill(CREAM if cap[2] == 'host' else '#FFD25E')
        p.text(self.credit, 540, 1735, 32, SMALL, CREAM, a=.8); img = k.cast_shadow(img, p.layer(), 0, 5, 12, .5); img = k.over(img, p.layer())
        i = int(t * self.rate); return (np.clip(img + .012 * np.roll(k.noise(9, 1.5), (i * 37 % 97, i * 53 % 89), (0, 1))[..., None], 0, 1) * 255).astype(np.uint8)

    def backdrop(self, S, t, b, dy=0.):
        """A felt moon and stars on strings."""
        for i, (x, y, r) in enumerate(((180, 330, 46), (400, 210, 34), (700, 250, 40), (910, 380, 50))):
            a = 5 * math.sin(t * 1.6 + i); y += dy
            S.piece(lambda p: (p.c.move_to(x, -20), p.c.line_to(x + a, y - r), p.line(CREAM, 4)), None, 0, round_=0, drop=.3, dist=8); S.piece(lambda p: p.poly([(x + a + (r if j % 2 == 0 else r * .5) * (1 + .15 * b) * math.sin(j * math.pi / 5 + a * .03), y - (r if j % 2 == 0 else r * .5) * (1 + .15 * b) * math.cos(j * math.pi / 5 + a * .03)) for j in range(10)]).fill(MUST), MUST, .4, (x, y), 0, .7, 9, .4, 12)
