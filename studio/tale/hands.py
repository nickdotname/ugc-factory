"""`hands`: shadow animals on a bedroom wall. Lamplight (lemon to umber), nothing else. A pose is a handful of rounded fingers, drawn twice: small and
near, the hands; large and soft, their shadow. Then the hands come down, and the bird stays up."""
import math, cv2, numpy as np
from . import kit as k
from .kit import Pen, W, H, clamp, ease, lerp, ramp, back, out

F, SMALL = 'Poppins-Bold.ttf', 'Inter-Medium.otf'
ARM_R, ARM_D = [([(0, 40), (10, 200), (30, 520)], 118)], [([(-60, 40), (-70, 200), (-60, 520)], 120)]


def fingers(p, caps):
    """[(points, width)]: soft lines with round ends."""
    for pts, w in caps: p.soft(pts, closed=False) if len(pts) > 2 else p.poly(pts, False); p.line('#ffffff', w)


# Every pose stands on (0, 0), the wrist, about 500 tall. holes: where the light comes through (an eye).
def rabbit(t, m=0.):
    a, b = 10 * math.sin(t * 3.1), 12 * math.sin(t * 2.3 + 1); n = 5 * math.sin(t * 9)
    return [([(0, 40), (-6, -60), (4, -150)], 120), ([(-20, -170), (40, -190), (84, -180)], 128), ([(60, -205), (130, -186), (164, -160 + n)], 62), ([(40, -140), (110, -132), (146, -138 + n)], 44), ([(-26, -220), (-50 + a, -330), (-34 + 2 * a, -452)], 52), ([(26, -226), (44 + b, -340), (84 + 2 * b, -446)], 50)], [(76, -206, 13)]


def dog(t, m=0.):
    j = 34 * m; e = 12 * math.sin(t * 2.7)
    return [([(-60, 40), (-52, -60), (-30, -150)], 122), ([(-30, -190), (40, -206), (100, -198)], 118), ([(60, -226), (170, -222), (262, -200)], 56), ([(60, -196), (170, -190), (256, -176)], 50), ([(20, -150), (120, -130 + j * .5), (206, -122 + j)], 46), ([(-40, -230), (-58, -296), (-24 + e, -352)], 46), ([(-4, -236), (10, -290), (44 + e, -322)], 36)], [(74, -218, 12)]


def bird(t, m=0., flap=None):
    f = math.sin(t * 6.2) if flap is None else flap; o = []
    for s in (-1, 1):
        for i, (L, up) in enumerate(((330, 190), (345, 120), (320, 52), (270, -8))): y = -230 - (up + 20) * (.55 + .45 * f) * 1.1; o.append(([(s * 24, -196), (s * (110 + 18 * i), -236 - 80 * (.5 + .5 * f) + 16 * i), (s * L, y + 34 * i)], 50 - 3 * i))
        o.append(([(s * 20, -170), (s * 78, -190)], 92))
    o += [([(0, -160), (0, -230)], 92), ([(-6, -236), (-14, -290), (22, -318)], 44), ([(22, -318), (62, -308)], 22)]
    return o, [(8, -306, 8)]


def forearms(t):
    """The bird's own two arms: only the real hands have them."""
    return [([(-24, -170), (-90, -20), (-170, 180)], 104), ([(24, -170), (90, -20), (170, 180)], 104)]


def shrug(t):
    """Two empty hands, held up."""
    o = []
    for s in (-1, 1):
        o += [([(s * 270, 700), (s * 240, 200), (s * 236, -10)], 104), ([(s * 236, -40), (s * 250, -70)], 118)]
        for a, L in ((-34, 120), (-12, 160), (8, 164), (28, 142)): r = math.radians(a + 14 * s); o.append(([(s * 246 + 80 * math.sin(r), -80 - 60 * math.cos(r)), (s * 246 + (80 + L) * math.sin(r), -80 - (40 + L) * math.cos(r))], 38))
        o.append(([(s * 190, -40), (s * 140, -110)], 42))
    return o, []


def reach(t):
    """Two hands of shadow, from nowhere, about to do something."""
    o = []
    for s in (-1, 1):
        o += [([(s * 330, 420), (s * 270, 120), (s * 170, -90)], 112), ([(s * 160, -110), (s * 130, -140)], 126)]
        for i, L in enumerate((150, 176, 170, 140)): a = s * (-20 - 17 * i) + 7 * math.sin(t * 4 + i); r = math.radians(a); o.append(([(s * 140 + 50 * math.sin(r), -160 - 50 * math.cos(r)), (s * 140 + (60 + L) * math.sin(r * 1.35), -160 - (30 + L) * math.cos(r * 1.35))], 40))
        o.append(([(s * 120, -110), (s * 36, -150 + 8 * math.sin(t * 5))], 44))
    return o, []


def dad(p, t, m=0., smile=0., nod=0.):
    """His own head and shoulders, from the side, with the fingers it is made of still in it."""
    p.c.save(); p.c.rotate(math.radians(nod)); j = 20 * m
    p.soft([(-150, -430), (-60, -520), (60, -520), (140, -470), (158, -400), (150, -366), (176, -330), (222, -262), (212, -240), (170, -232), (178, -206), (196, -190), (172, -176), (150, -168)], closed=False); p.c.line_to(150, -160); p.c.curve_to(182, -154 + j, 190, -136 + j, 176, -122 + j); p.c.curve_to(190, -90 + j, 170, -52 + j, 130, -44 + j); p.c.curve_to(80, -40, 60, 10, 66, 70); p.c.line_to(-150, 90); p.c.curve_to(-140, -60, -210, -120, -214, -260); p.c.curve_to(-214, -330, -190, -390, -150, -430); p.fill('#ffffff')
    p.c.restore()
    p.soft([(-420, 330), (-380, 160), (-240, 80), (-140, 40), (70, 40), (180, 90), (290, 180), (340, 330), (360, 700), (-440, 700)]).fill('#ffffff')
    with p.at(0, 0, nod):
        for i in range(6): a = -150 + 34 * i; w = 6 * math.sin(t * 3 + i); p.soft([(a, -490), (a - 8 + w, -548), (a + 26 + w, -590 + 10 * abs(i - 2))], closed=False); p.line('#ffffff', 40)        # hair: fingers
    return [(108, -330, 24 if smile < .5 else 0)], nod


class Film:
    rate = 15

    def __init__(self, R, B, credit, seed):
        self.R, self.B, self.credit = R, B, credit; L = self.L = R.lines; n = lambda t: B.near(t) if len(B.t) else t
        self.t1, self.t2 = L[1]['a'] - .28, L[2]['a'] - .28; self.off = L[3]['a'] - .55; self.land = L[3]['b'] + .75; self.reach = L[4]['a'] - .25; self.hit = n(L[5]['a'] - .5); self.click = L[6]['b'] + 1.05; self.dur = self.click + 1.1
        self.caps = R.caps(900, F, 88, 2); self.caps[0] = (0,) + self.caps[0][1:]
        self.sfx = [('whoosh', self.t1 - .1, .35), ('whoosh', self.t2 - .1, .35), ('whoosh', self.off + .5, .9), ('purr', self.off + .2, .6), ('whoosh', self.land + .1, .6), ('thud', self.hit, 1.3), ('clunk', self.click, 1.5)] + [('chirp', self.t2 + .5, .6)]
        self.hush = [(L[3]['a'] - .4, self.hit, .40), (self.click, self.dur, .12)]
        y, x = np.mgrid[0:H, 0:W].astype('f4'); d = np.sqrt(((x - 540) / 700) ** 2 + ((y - 720) / 830) ** 2); self.pool = np.clip(1.10 - .62 * d ** 1.7, .05, 1.1); st = .5 + .5 * np.sin(x * 2 * math.pi / 90); st = (st > .5) * .035; dots = ((x % 90 - 67) ** 2 + ((y + (x // 90 % 2) * 60) % 120 - 60) ** 2 < 120) * .07
        self.wall = np.array(k.rgb('#F6DB8C')[::-1], 'f4') * (self.pool * (1 - st - dots + .020 * k.noise(70, 3) + .02 * k.noise(71, 200, octaves=3)))[..., None] ** np.array([1.55, 1.12, .92], 'f4')

    def mask(self, pose, x, y, s, r=0., extra=None, flip=1):
        p = Pen(); 
        with p.at(x, y, r, s * flip, s): fingers(p, pose[0] + (extra or [])); [p.oval(a, b, c).fill('#000000') for a, b, c in pose[1]]
        a = p.raw(); return a[..., 0].astype('f4') / 255

    def shadow(self, t):
        """How dark the wall is (0..1), and how soft the edge."""
        b = self.B.pulse(t); X, Y, S = 540, 1180, 1.62
        def morph(A, C, q): q = clamp(q); return np.clip((cv2.GaussianBlur(A, (0, 0), 1 + 34 * math.sin(math.pi * q)) * (1 - q) + cv2.GaussianBlur(C, (0, 0), 1 + 34 * math.sin(math.pi * q)) * q - .5) * (3 + 5 * abs(1 - 2 * q)) + .5, 0, 1) if 0 < q < 1 else (C if q >= 1 else A)
        w = 16 * math.sin(t * 1.7)
        if t < self.t1 + .3:
            hop = 40 * abs(math.sin(t * 5.2)) * (.4 < t); A = self.mask(rabbit(t), X - 40 + w, Y - hop, S * 1.12, 3 * math.sin(t * 2), ARM_R)
            if t < self.t1: return A
            return morph(A, self.mask(dog(t), X - 110, Y, S * 1.08, 0, ARM_D), (t - self.t1) / .3)
        if t < self.t2 + .3:
            u = t - self.t1; bark = max(0, math.sin((u - .5) * 13)) * (u > .5) * (u < 2.4); A = self.mask(dog(t, bark), X - 110 + w, Y - 16 * bark, S * 1.08, -5 * bark, ARM_D)
            return A if t < self.t2 else morph(A, self.mask(bird(t), X, Y + 40, S), (t - self.t2) / .3)
        if t < self.off: return self.mask(bird(t), X + w, Y + 40 + 20 * math.sin(t * 6.2 + 2), S)
        def flight(q): return X + 430 * math.sin(q * 2.3) * min(1, q * 1.2), Y + 40 - 250 * math.sin(min(q, 2.2) * 1.4) + 40 * math.sin(t * 6.2 + 2), S * (1 - .30 * math.sin(min(q, 1.6) / 1.6 * math.pi))
        lp = lambda s_, e: ease(ramp(t, s_, e))
        if t < self.land:                                # nobody is doing this
            x, y, s = flight(t - self.off); q = lp(self.land - .7, self.land); x, y, s = lerp(x, X, q), lerp(y, Y + 40, q), lerp(s, S, q); return self.mask(bird(t), x, y, s, 14 * math.cos((t - self.off) * 2.3) * (1 - q))
        if t < self.reach + .4: q = (t - self.reach) / .4; A = self.mask(bird(t), X, Y + 40 + 12 * math.sin(t * 5), S); return A if q < 0 else morph(A, self.mask(reach(t), X, Y + 60, S), q)
        if t < self.hit: return self.mask(reach(t), X, Y + 60 + 8 * math.sin(t * 3), S * (1 + .02 * math.sin(t * 9)))
        p = Pen(); m = clamp(self.R.level(t)); done = t > self.L[6]['a']
        with p.at(X - 10, 1130, 1.2 * math.sin(t * 1.3), 1.60 + .015 * b): dad(p, t, m, 1 if done and t > self.L[6]['b'] + .3 else 0, 5 * math.sin(ramp(t, self.L[6]['b'] + .15, self.L[6]['b'] + .75) * math.pi * 2) - 3 * m)
        D = p.raw()[..., 0].astype('f4') / 255; ho = Pen()
        with ho.at(X - 10, 1130, 1.2 * math.sin(t * 1.3), 1.60): ho.oval(112, -330, 17, 17 if not (t % 2.3 < .14) else 2).fill('#ffffff')
        D = D * (1 - ho.raw()[..., 0].astype('f4') / 255); q = (t - self.hit) / .5; return D if q >= 1 else morph(self.mask(reach(t), X, Y + 60, S), D, q)

    def draw(self, t):
        t = min(t, self.dur - 1e-3); i = int(t * self.rate); sway = 1 + .012 * math.sin(t * 2.1); m = self.shadow(t); m2 = cv2.resize(cv2.GaussianBlur(cv2.resize(m, (W // 2, H // 2)), (0, 0), 3.2), (W, H)); far = cv2.resize(cv2.GaussianBlur(cv2.resize(m, (W // 4, H // 4)), (0, 0), 9), (W, H)); m = np.clip(.86 * m2 + .14 * far, 0, 1)[..., None]
        img = self.wall * sway * (1 - m) + self.wall * m * np.array([.10, .14, .20], 'f4')
        # the real hands, near and out of the light
        x, y, s = 540, 1500, .74; h = None; d = lambda a: 60 * math.sin(math.pi * ramp(t, a, a + .3))
        if t < self.t1 + .15: h = (rabbit(t), ARM_R, -40)
        elif t < self.t2 + .15: h = (dog(t, max(0, math.sin((t - self.t1 - .5) * 13)) * (self.t1 + .5 < t < self.t1 + 2.4)), ARM_D, -60)
        elif t < self.off + .25: h = (bird(t), forearms(t), 0); y += 700 * ease(ramp(t, self.off, self.off + .25))
        elif t < self.hit + .1: h = (shrug(t), [], 0); y = lerp(2300, 1530, back(ramp(t, self.off + .3, self.off + .75), 1.2)) + 8 * math.sin(t * 2.2) + 500 * ease(ramp(t, self.reach + .3, self.hit + .1))
        if h:
            y += d(self.t1 - .15) + d(self.t2 - .15); hm = self.mask(h[0], x + h[2], y, s, 0, h[1]); L_ = cv2.GaussianBlur(hm[::2, ::2], (0, 0), 7); g = cv2.resize(np.clip(-cv2.Sobel(L_, cv2.CV_32F, 0, 1, ksize=3) * -1.0, 0, 1), (W, H)) * hm; hm = cv2.GaussianBlur(hm, (0, 0), 1.2)[..., None]
            img = img * (1 - hm) + np.array(k.rgb('#5A3218')[::-1], 'f4') * hm + g[..., None] * np.array([.14, .38, .62], 'f4') * 1.5
        if t >= self.click: 
            img = img * .035 + np.array([.020, .012, .010], 'f4'); e = Pen()            # the lamp is out; his eye is not
            if t > self.click + .25 and not .52 < t - self.click < .62: e.oval(710, 602, 25).fill('#F6DB8C'); a = cv2.GaussianBlur(e.raw()[..., 3].astype('f4') / 255, (0, 0), 3); img = img + (a + .35 * cv2.GaussianBlur(a, (0, 0), 26))[..., None] * np.array([.36, .72, .92], 'f4')
        p = Pen(); cap = next((c for c in self.caps if c[0] <= t < c[1]), None)
        if cap:
            for j, r_ in enumerate(cap[3]): p.text(r_, 540, 1590 + j * 98 - (len(cap[3]) - 1) * 49, 88, F, '#FFF3CF')
        p.text(self.credit, 540, 1735, 32, SMALL, '#FFF3CF', a=.75); lay = p.layer(); img = k.cast_shadow(img, lay, 0, 4, 20, .8, '#1C0D05'); img = k.over(img, lay)
        return (np.clip(img + .010 * np.roll(k.noise(9, 1.4), (i * 37 % 97, i * 53 % 89), (0, 1))[..., None], 0, 1) * 255).astype(np.uint8)
