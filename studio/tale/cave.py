"""`cave`: red earth, charcoal and firelight on a limestone wall. Whatever they draw, comes: a deer, the rain, more hair. Then they draw somebody
far away who is looking at the wall. The stone is a height map lit by a moving flame; the paint sits on its high places."""
import math, cairocffi as cairo, cv2, numpy as np
from . import kit as k
from .kit import Pen, W, H, clamp, ease, lerp, ramp, back, out

RED, DARK, YEL, CHALK = '#8C2A16', '#271A14', '#C0802C', '#EFE3CB'
F, SMALL = 'CoveredByYourGrace.ttf', 'Fraunces-Italic.ttf'
WW = 4 * W                                           # the wall: a scene every 1080 pixels
STONE = None


def stone():
    h = k.noise(41, 330, WW, H, 4) * 60 + k.noise(42, 60, WW, H, 3) * 10 + k.noise(43, 7, WW, H, 2) * 1.6; r = np.random.RandomState(3); c = np.zeros((H, WW), 'f4')
    for _ in range(26):                                  # cracks
        x, y, a = r.uniform(0, WW), r.uniform(0, H), r.uniform(0, 6.3); pts = []
        for _ in range(60): pts.append((int(x), int(y))); a += r.normal(0, .35); x += 14 * math.cos(a); y += 14 * math.sin(a)
        cv2.polylines(c, [np.array(pts)], False, 1., 2)
    h -= cv2.GaussianBlur(c, (0, 0), 1.6) * 9; gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 34, cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 34
    base = np.array(k.rgb('#D3B88F')[::-1], 'f4') * (1 + .07 * k.noise(44, 420, WW, H, 3) + .05 * k.noise(45, 24, WW, H, 2))[..., None]; stain = np.clip(k.noise(46, 300, WW, H, 3) - .7, 0, 1)[..., None]
    grab = np.clip(.80 + .20 * k.noise(43, 7, WW, H, 2) + .16 * k.noise(47, 2, WW, H), .12, 1); return gx, gy, base * (1 - .28 * stain), grab.astype('f4')


def stroke(p, pts, c, w, q=1., closed=False):
    """A finger's line, drawn as far as q; a little uneven."""
    if q <= 0: return
    p.soft(pts, closed=closed); n = sum(math.dist(a, b) for a, b in zip(pts, pts[1:] + (pts[:1] if closed else []))) * 1.15
    if q < 1: p.c.set_dash([n * q, n * 3])
    p.line(c, w); p.c.set_dash([])


def deer(p, t, q=1., run=0., col=RED, head=0.):
    """About 760 long and 760 tall with the antlers, facing right, hooves at y = 0."""
    b = 16 * math.sin(run * 2); g = run != 0
    legs = [(-210, .0), (-150, .5), (170, .15), (230, .65)]
    for i, (x, o) in enumerate(legs):
        a = (.75 * math.sin(run + o * 2 * math.pi)) if g else (-.10, .08, -.06, .10)[i]; kx, ky = x + 130 * math.sin(a), -270 + 125 * math.cos(a) - b; a2 = a - (.55 + .55 * math.cos(run + o * 2 * math.pi) if g else .04) * (1 if x < 0 else -1) * .8; fx, fy = kx + 140 * math.sin(a2), ky + 140 * math.cos(a2)
        stroke(p, [(x, -300 - b), (kx, ky), (fx, fy)], DARK if i % 2 else col, 30 - 6 * (i % 2), clamp(q * 3 - 1.2 - .2 * i))
    body = [(-300, -360 - b), (-250, -455 - b), (-60, -440 - b), (90, -480 - b), (210, -540 - b), (300, -640 - b + head), (356, -676 - b + head), (450, -640 - b + head), (470, -606 - b + head), (400, -592 - b + head), (346, -560 - b + head), (300, -430 - b), (230, -300 - b), (20, -262 - b), (-170, -276 - b), (-290, -290 - b)]
    if q > .35: p.soft(body); p.fill(col, .90 * clamp(q * 2.5 - .9), keep=True); p.c.new_path()
    if q > .6: p.soft([(-240, -330 - b), (-60, -300 - b), (160, -300 - b), (100, -262 - b), (-160, -270 - b)]).fill(YEL, .8)
    stroke(p, body, DARK, 17, clamp(q * 1.6), True)
    for s in (0, 1):                                     # antlers
        x0, y0 = 330 - 26 * s, -676 - b + head; m = [(x0, y0), (x0 - 50 - 40 * s, y0 - 130), (x0 - 20 - 60 * s, y0 - 270), (x0 + 70 - 90 * s, y0 - 370)]; stroke(p, m, DARK, 19, clamp(q * 3 - 1.4))
        for j, (dx, dy) in enumerate(((95, -70), (110, -90), (80, -100))): e = m[1 + min(j, 2)]; stroke(p, [e, (e[0] + dx * .6, e[1] - 12), (e[0] + dx, e[1] + dy)], DARK, 14, clamp(q * 4 - 2.4 - .3 * j))
    if q > .7: p.oval(392, -640 - b + head, 9).fill(CHALK); stroke(p, [(-300, -400 - b), (-340, -380 - b), (-344, -340 - b)], DARK, 16)


def folk(p, t, hop=0., arms=1., hair=0., s=1., col=DARK, big=False, sway=0.):
    """A person the way they drew people. hair: 0 none .. 1 ridiculous."""
    y = -46 * hop; hx, hy = 14 * sway, -430 + y
    for q in (-1, 1): stroke(p, [(0, -200 + y), (q * 46, -100 + y * .5), (q * 58 + 10 * q * hop, 0 + y * .3)], col, 26); stroke(p, [(0, -330 + y), (q * 90, -330 - 40 * arms + y), (q * 120, -350 - 110 * arms + y + 16 * math.sin(t * 9 + q))], col, 22)
    stroke(p, [(0, -350 + y), (4, -270 + y), (0, -190 + y)], col, 58)
    if hair > 0:
        r = np.random.RandomState(4); n = 34
        for i in range(n):
            a = math.radians(-205 + 230 * i / (n - 1)); L = (90 + 330 * hair * r.uniform(.65, 1.1)) * clamp(hair * 3); wv = 26 * math.sin(t * 3 + i * .5 + sway); e = (hx + math.cos(a) * L * .8 + wv, hy + math.sin(a) * L + 120 * hair * abs(math.cos(a))); stroke(p, [(hx + 50 * math.cos(a), hy + 50 * math.sin(a)), (hx + math.cos(a) * L * .55, hy + math.sin(a) * L * .72 - 20), e], (RED, DARK, '#A8431F')[i % 3], 17)
    p.oval(hx, hy, 58, 62).fill(col)
    if big:
        for q in (-1, 1): p.oval(hx + q * 21, hy - 8, 9, 11).fill(CHALK)
        stroke(p, [(hx - 24, hy + 22), (hx, hy + 34), (hx + 24, hy + 22)], CHALK, 8)


def palm(p, r=0.):
    """A hand, about 330 tall, open."""
    p.soft([(-84, 40), (-78, -46), (-40, -76), (50, -76), (84, -30), (76, 60), (40, 128), (-44, 128)]); p.c.close_path()
    for x, a, L, w in ((-66, -14, 150, 40), (-20, -4, 182, 43), (28, 5, 172, 42), (70, 15, 132, 37), (74, 62, 126, 44)):
        y = -40 if a < 50 else 40
        with p.at(x, y, a): p.box(-w / 2, -L, w, L + 40, w / 2)


class Film:
    rate = 12

    def __init__(self, R, B, credit, seed):
        global STONE
        if STONE is None: STONE = stone()
        self.R, self.B, self.credit = R, B, credit; L = self.L = R.lines; n = lambda t: B.next(t) if len(B.t) else t
        self.c1 = R.said(0, 'the') - .1; self.r0, self.r1 = L[1]['a'] - .35, R.said(1, 'the', 1) - .12; self.g0 = L[2]['a'] - .4; self.hair = R.said(2, 'hair') - .1; self.g1 = L[3]['a'] - .1; self.f0 = L[4]['a'] - .4; self.hit = n(L[4]['b'] + .55); self.you = L[5]['a']; self.came = R.said(5, 'came'); self.dur = L[5]['b'] + 2.3
        self.caps = R.caps(900, F, 118, 2); self.caps[0] = (0,) + self.caps[0][1:]; self.hands = []
        r = np.random.RandomState(8); t = self.hit; i = 0; spots = [(270, 420), (820, 330), (180, 1180), (900, 1130), (540, 210), (560, 1290), (90, 760), (985, 730), (330, 930), (770, 900), (300, 130), (840, 1400), (130, 1480), (700, 560)]
        while i < len(spots) and t < self.dur - .5: self.hands.append((t, *spots[i], r.uniform(-35, 35), r.uniform(.72, 1.0), r.randint(2), (RED, DARK, YEL, RED)[i % 4])); t = n(t + .1) if len(B.t) and i < 3 else t + .19; i += 1
        self.sfx = [('burn', x, .22) for x in np.arange(0, self.dur, 1.5)] + [('thud', self.c1 + .25 * i, .5) for i in range(5)] + [('water', self.r1, .9), ('pop', self.hair, 1), ('thud', self.came, 1.2)] + [('clunk', h[0], .45) for h in self.hands]
        self.hush = [(self.f0, self.hit, .6)]
        self.grid = np.mgrid[0:H:2, 0:W:2].astype('f4')

    def lay(self, img, p, g, a=1.):
        c, al = p.layer(); al2 = al * np.clip(g[..., None] * 1.25 - .12, 0, 1) * a; return img * (1 - al2) + (c / np.maximum(al, 1e-3)) * al2

    def draw(self, t):
        t = min(t, self.dur - 1e-3); L = self.L; b = self.B.pulse(t); u = lambda a, w=.9: ease(ramp(t, a, a + w)); cam = W * (u(self.r0) + u(self.g0) + u(self.f0)); X = int(min(cam, WW - W)); s = slice(X, X + W); gx, gy, base, grab = STONE; img = base[:, s].copy(); g = grab[:, s]; wet = 0
        def at(scene, x, y, sc=1.): return pn.at(x + scene * W - X, y, 0, sc)
        pn = Pen()
        if cam < W:                                      # the deer, and the deer
            q = .84 + .3 * ramp(t, 0, self.c1 - .1); go = max(0, t - self.c1)
            if go > 0:
                for i, (dx, y, sc, d) in enumerate(((-900, 760, .52, .0), (-1500, 1010, .62, .1), (-1100, 1330, .70, .2), (-2100, 700, .45, .15), (-2300, 1210, .66, .3))):
                    with at(0, 540 + dx + 1050 * max(0, go - d), y + 8 * math.sin(t * 12 + i), sc): deer(pn, t, 1.2, run=1 + t * 11 + i, col=(RED, YEL, RED, DARK, RED)[i])
            with at(0, 470 + 30 * math.sin(go * 3) * min(1, go), 1290, 1.16 + .03 * b): deer(pn, t, q, run=0 if go < .25 else .4 + go * 9, head=26 * math.sin(t * 2.6) if go == 0 else 12 * math.sin(t * 9))
        if 0 < cam < 2 * W:                              # rain
            q = ramp(t, self.r0 + .5, self.r1 - .2); fall = max(0, t - self.r1); r = np.random.RandomState(6)
            with at(1, 540, 300): [stroke(pn, [(-330 + 70 * i, 40 * math.sin(i * 1.3) - 40), (-280 + 70 * i, -120 + 30 * math.sin(i * 2)), (-220 + 70 * i, 30 * math.sin(i * 1.7) - 30)], DARK, 40, clamp(q * 3 - .15 * i)) for i in range(9)]
            for i in range(64):
                x, y, w = r.uniform(30, 1050), r.uniform(0, 1), r.uniform(9, 17); y = 420 + ((y * 1150 + (fall * r.uniform(1100, 1700) if fall else 0)) % 1150)
                if i / 64 < q * 1.1:
                    with at(1, 0, 0): stroke(pn, [(x, y), (x - 12, y + 50), (x - 22, y + 104)], (DARK, RED, DARK)[i % 3], w)
            wet = ease(ramp(t, self.r1, self.r1 + 1.6)) * (cam > 200)
            for i, x in enumerate((300, 560, 800)):
                with at(1, x, 1400, .62): folk(pn, t + i, hop=fall and abs(math.sin(t * 8 + i)) * .6, arms=lerp(-.4, 1, clamp(fall * 3)), col=(RED, DARK, RED)[i])
        if W < cam < 3 * W:                              # Gruk
            hr = back(ramp(t, self.hair, self.hair + .45), 1.6) * .85 + .15 * ramp(t, self.hair + .5, self.g1 + 1.5); hp = t > self.g1
            with at(2, 540, 1230, 1.62): folk(pn, t, hop=.5 * b if hp else 0, arms=1 if t > self.hair else -.2, hair=max(0, hr) if t > self.hair else 0, big=True, sway=2 * math.sin(t * 4) * hp)
            for i, x in enumerate((110, 250, 830, 970)):
                a = back(ramp(t, self.g1 + .12 * i, self.g1 + .12 * i + .25))
                if a > .02:
                    with at(2, x, 1390 + 14 * (i % 2), .60 * a): folk(pn, t + i, hop=abs(math.sin(t * 7 + i * 1.3)), arms=1, col=(RED, DARK)[i % 2])
        light2 = 0
        if cam > 2 * W:                                  # somebody, far away
            q = ramp(t, self.f0 + .7, self.R.said(4, 'looking') + .5); zz = 1 + .10 * ease(ramp(t, self.f0 + 1, self.dur)); fade = 1
            with at(3, 540, 1330, 1.55 * zz):
                stroke(pn, [(-20, 0), (-34, -130), (0, -250)], DARK, 40, clamp(q * 4)); stroke(pn, [(60, 0), (50, -130), (6, -250)], DARK, 40, clamp(q * 4 - .4)); stroke(pn, [(0, -240), (-26, -360), (0, -470)], DARK, 84, clamp(q * 4 - .8)); stroke(pn, [(-8, -440), (60, -350), (150, -392)], DARK, 30, clamp(q * 4 - 1.6)); stroke(pn, [(6, -470), (40, -520)], DARK, 40, clamp(q * 4 - 1.8))
                if q > .5: pn.oval(58, -552, 62 * clamp(q * 5 - 2.5), 68 * clamp(q * 5 - 2.5)).fill(DARK)
                if q > .75: light2 = back(ramp(q, .75, .95)); pn.c.save(); pn.c.translate(170, -436); pn.c.rotate(.24); pn.c.scale(light2, light2); pn.box(-34, -62, 68, 124, 10).fill(CHALK); pn.c.restore()
        img = self.lay(img, pn, g, .94)
        if t >= self.hit:                                # hands
            for i, (a, x, y, r_, sc, m, c) in enumerate(self.hands):
                if t < a: continue
                hp = Pen()
                with hp.at(x, y, r_, sc * (-1 if m else 1), sc): palm(hp); hp.fill('#ffffff')
                hm = hp.raw()[..., 3].astype('f4') / 255; q = out(ramp(t, a, a + .2)); yy, xx = self.grid; d = np.sqrt((xx - x) ** 2 + (yy - y + 40 * sc) ** 2) / (250 * sc * (.6 + .4 * q)); sp = cv2.resize(np.clip(1.25 - d, 0, 1) ** 1.3, (W, H)) * np.clip(.72 + .55 * k.noise(60 + i % 4, 5, W, H, 2), 0, 1) * (1 - hm) * q * .92; img = img * (1 - sp[..., None]) + np.array(k.rgb(c)[::-1], 'f4') * sp[..., None]
        if t >= self.came - .04:                         # the big one
            hp = Pen(); q = back(ramp(t, self.came - .04, self.came + .2), 1.2)
            with hp.at(540, 850, -4, lerp(3.2, 2.5, q)): palm(hp); hp.fill(RED)
            img = self.lay(img, hp, np.clip(g * 1.0, 0, 1), min(1, q * 1.0) * .97)
        # fire: from below, moving, warm; and the little screen, cool
        i = int(t * self.rate); fl = 1 + .05 * math.sin(t * 7.3) + .04 * math.sin(t * 12.1 + 1) + .02 * math.sin(t * 19); lx, ly = 540 + 150 * math.sin(t * 1.3) + 40 * math.sin(t * 5.1), 1000 + 60 * math.sin(t * 1.9); yy, xx = self.grid; dx, dy = lx - xx, ly - yy; d2 = dx * dx + dy * dy; hgt = 560.; inv = 1 / np.sqrt(d2 + hgt * hgt)
        GX, GY = cv2.resize(gx[:, s], (W // 2, H // 2)), cv2.resize(gy[:, s], (W // 2, H // 2)); lam = np.clip((-GX * dx * 1.0 - GY * dy * 1.0 + hgt * .9) * inv, 0, 2) / np.sqrt(1 + GX * GX + GY * GY); fall_ = 1 / (1 + d2 / (980. ** 2)); lum = cv2.resize(lam * fall_ * 1.42 * fl + .10, (W, H))[..., None]
        img = img * lum * np.array([.70, .90, 1.10], 'f4')
        if wet: rv = np.clip(np.roll(k.noise(51, 40, W, H // 8, 2), 0, 0), -1, 2); st = cv2.resize(rv, (W, H)); st = np.clip(st * .8, 0, 1)[..., None] * wet * (1 - u(self.g0)); img = img * (1 - .32 * st) + .05 * st * lum
        if light2:
            x, y = 540 + 170 * 1.55 + 3 * W - X, 1330 - 436 * 1.55; yy, xx = self.grid; gl = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * 190. ** 2)) * light2 * (.75 + .1 * math.sin(t * 5)); img = img + cv2.resize(gl, (W, H))[..., None] * np.array([.42, .44, .36], 'f4') * .8
        tp = Pen(); cap = next((c for c in self.caps if c[0] <= t < c[1]), None)
        if cap:
            for i, r_ in enumerate(cap[3]): tp.text(r_, 540, 1590 + i * 112 - (len(cap[3]) - 1) * 56, 128, F, CHALK)
        tp.text(self.credit, 540, 1772, 32, SMALL, CHALK, a=.75); lay = tp.layer(); img = k.cast_shadow(img, lay, 0, 4, 18, .85, '#140B07'); img = k.over(img, lay)
        j = int(t * self.rate); img = img + .010 * np.roll(k.noise(9, 1.5), (j * 37 % 97, j * 53 % 89), (0, 1))[..., None]
        return (np.clip(img, 0, 1) * 255).astype(np.uint8)
