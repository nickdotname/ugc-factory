"""The drawings that cut into a spirit episode (2026-12-21): while a voice explains the idea, the scene dims and a glowing line
drawing acts it out for a few seconds. Each is fn(ink, u, t): u runs 0..1 over the drawing's time, t is seconds. Coordinates are a
1080 x 1920 page; keep things between y 330 and 1240 (Instagram's bars, and the subtitles under). Drawn with OpenCV, no assets.

    python -m paint.inserts sheet.png            every drawing at five moments (run in studio/)"""
import math
import random

W, H = 1080, 1920
GOLD, WHITE, BLUE, ROSE = (255, 214, 130), (246, 244, 255), (130, 200, 255), (255, 140, 170)
SH = 4                                                        # OpenCV's sub-pixel bits


def ease(a, b, x):
    x = max(0.0, min(1.0, (x - a) / (b - a))) if b != a else float(x >= a)
    return x * x * (3 - 2 * x)


class Ink:
    """A black page to draw light on. RGB, uint8; `done` adds the glow."""
    def __init__(self, scale=1.0):
        import cv2
        import numpy as np
        self.cv, self.np, self.k = cv2, np, scale
        self.oy = -95                                       # the drawings sit clear of the subtitles
        self.im = np.zeros((int(H * scale), int(W * scale), 3), np.uint8)

    def _c(self, c, a): return tuple(int(v * max(0.0, min(1.0, a))) for v in c)

    def path(self, pts, c=WHITE, w=5, a=1.0, prog=1.0, closed=False):
        if a <= 0 or prog <= 0 or len(pts) < 2: return
        if closed: pts = list(pts) + [pts[0]]
        if prog < 1:
            L = [math.dist(p, q) for p, q in zip(pts, pts[1:])]; left = sum(L) * prog; out = [pts[0]]
            for (p, q), l in zip(zip(pts, pts[1:]), L):
                if left >= l: out.append(q); left -= l
                else:
                    if l: out.append((p[0] + (q[0] - p[0]) * left / l, p[1] + (q[1] - p[1]) * left / l))
                    break
            pts = out
        P = ((self.np.array(pts, self.np.float64) + (0, self.oy)) * self.k * (1 << SH)).round().astype(self.np.int32).reshape(-1, 1, 2)
        self.cv.polylines(self.im, [P], False, self._c(c, a), max(1, round(w * self.k)), self.cv.LINE_AA, SH)

    def arc(self, x, y, r, c=WHITE, w=5, a=1.0, prog=1.0, start=-90, ry=None, n=72):
        ry = r if ry is None else ry
        self.path([(x + r * math.cos(math.radians(start + 360 * prog * i / n)), y + ry * math.sin(math.radians(start + 360 * prog * i / n))) for i in range(n + 1)], c, w, a)

    def dot(self, x, y, r, c=WHITE, a=1.0):
        if a <= 0 or r <= 0: return
        s = self.k * (1 << SH); self.cv.circle(self.im, (round(x * s), round((y + self.oy) * s)), max(1, round(r * s)), self._c(c, a), -1, self.cv.LINE_AA, SH)

    def text(self, s, x, y, size=1.5, c=WHITE, a=1.0, w=3):
        f = self.cv.FONT_HERSHEY_DUPLEX; z = size * self.k; (tw, th), _ = self.cv.getTextSize(s, f, z, max(1, round(w * self.k)))
        self.cv.putText(self.im, s, (round(x * self.k - tw / 2), round((y + self.oy) * self.k + th / 2)), f, z, self._c(c, a), max(1, round(w * self.k)), self.cv.LINE_AA)

    def man(self, x, y, h, c=WHITE, w=5, a=1.0, lean=0.0, step=0.0, up=1, hat=None):
        """A line person standing with their feet at (x, y); up=-1 hangs downward. step swings the legs."""
        g = lambda dx, dy: (x + (dx * math.cos(lean) + dy * math.sin(lean)) * h, y - up * (dy * math.cos(lean) - dx * math.sin(lean)) * h)
        hip, neck, head = g(0, .46), g(0, .8), g(0, .9)
        self.arc(head[0], head[1], .1 * h, c, w, a)
        self.path([hip, neck], c, w, a); s = .13 * math.sin(step) if step else .1
        self.path([g(-s, 0), hip, g(s, 0)], c, w, a); self.path([g(-.17, .5), g(0, .74), g(.17, .5)], c, w, a)
        if hat: self.path([g(-.1, .96), g(.02, 1.2), g(.1, .96)], hat, w, a, closed=True)

    def done(self):
        sm = self.cv.resize(self.im, None, fx=.25, fy=.25, interpolation=self.cv.INTER_AREA)
        gl = self.cv.GaussianBlur(sm, (0, 0), 5 * self.k); g2 = self.cv.GaussianBlur(sm, (0, 0), 16 * self.k)
        gl = self.cv.addWeighted(gl, .95, g2, .8, 0)
        return self.cv.add(self.im, self.cv.resize(gl, (self.im.shape[1], self.im.shape[0]), interpolation=self.cv.INTER_LINEAR))


RED_HAT, BLUE_HAT = (255, 90, 90), (90, 160, 255)


def globe(k, u, t):          # two people on opposite sides of the planet, then the planet goes and neither is upside down
    x, y, r = 540, 790, 210; gone = ease(.62, .8, u); sp = t * .5
    k.arc(x, y, r, BLUE, 6, 1 - gone, ease(0, .2, u))
    for i in range(3): k.arc(x, y, abs(r * math.cos(sp + i * 1.05)), BLUE, 3, .5 * (1 - gone) * ease(.1, .3, u), ry=r)
    k.arc(x, y, r, BLUE, 3, .5 * (1 - gone) * ease(.1, .3, u), ry=40)
    lean = gone * .9 * math.sin(t * .8)
    k.man(x, y - r - 60 * gone, 190, GOLD, 7, ease(.15, .25, u), lean, hat=RED_HAT); k.man(x, y + r + 60 * gone, 190, GOLD, 7, ease(.3, .4, u), -lean, up=-1, hat=BLUE_HAT)
    if gone < 1:
        for s, a in ((-1, .4), (1, .5)): k.path([(x, y - s * -(r - 30)), (x, y - s * -60)], ROSE, 5, ease(a, a + .1, u) * (1 - gone)); k.path([(x - 18, y + s * 84), (x, y + s * 58), (x + 18, y + s * 84)], ROSE, 5, ease(a, a + .1, u) * (1 - gone))


def branch(k, u, t):         # one person, and the paths that keep splitting: someone at the end of each
    def go(x, y, d, lo, hi, p0):
        a = ease(p0, p0 + .17, u)
        if a <= 0: return
        if d == 4: k.man(x, y - 8, 78, GOLD if abs(x - 540) > 60 else ROSE, 4, a, .12 * math.sin(t * 2 + x)); return
        for s in (0, 1):
            nx = lo + (hi - lo) * (.25 + .5 * s); pts = [(x + (nx - x) * (i / 14), y - 165 * i / 14 - 18 * math.sin(math.pi * i / 14)) for i in range(15)]
            k.path(pts, WHITE, 5 - d, .95, a); go(nx, y - 165, d + 1, lo if s == 0 else (lo + hi) / 2, (lo + hi) / 2 if s == 0 else hi, p0 + .15)
    k.man(540, 1240, 170, GOLD, 7, ease(0, .1, u), hat=RED_HAT); go(540, 1030, 0, 60, 1020, .08)


def _hand(x, y, s, m=1):
    P = [(-60, 150), (-66, 20), (-100, -40), (-84, -60), (-50, -24), (-46, -130), (-24, -130), (-20, -34), (-14, -160), (10, -160), (12, -34), (24, -146), (46, -142), (40, -26), (60, -104), (80, -96), (66, 30), (56, 150)]
    return [(x + m * a * s, y + b * s) for a, b in P]


def hand(k, u, t):           # the rubber hand: a brush strokes the false one, the real one behind the board fades, "mine" moves over
    a = ease(0, .15, u); k.path(_hand(300, 820, 1.5), GOLD, 6, a * (1 - .75 * ease(.55, .8, u))); k.path(_hand(780, 820, 1.5, -1), ROSE, 6, a)
    k.path([(540, 480), (540, 1130)], WHITE, 7, a, ease(.05, .25, u))
    for x in (300, 780): y = 700 + 90 * math.sin(t * 5); k.path([(x + 20, y), (x + 120, y - 150)], WHITE, 6, ease(.2, .3, u)); k.path([(x - 6, y + 26), (x + 20, y), (x + 40, y + 14)], WHITE, 6, ease(.2, .3, u))
    m = ease(.5, .75, u); k.text('MINE', 300 + 480 * m, 1200, 1.7, WHITE, ease(.3, .4, u)); k.text('HIDDEN', 300, 440, 1.0, BLUE, a); k.text('RUBBER', 780, 440, 1.0, BLUE, a)


def dominos(k, u, t):        # a row of falling dominoes, each knocked by the last; the final one is labelled I CHOSE
    n = 11
    for i in range(n):
        f = ease(.12 + i * .058, .2 + i * .058, u) * (1.12 if i < n - 1 else .9); x = 130 + i * 80; y = 980; h = 210
        c, s = math.cos(f), math.sin(f); P = [(x, y), (x + h * s, y - h * c), (x + h * s + 24 * c, y - h * c + 24 * s), (x + 24 * c, y + 24 * s)]
        k.path(P, GOLD if i == n - 1 else WHITE, 6 if i == n - 1 else 5, ease(i * .012, .1 + i * .012, u), closed=True)
    k.path([(70, 1006), (1010, 1006)], BLUE, 4, ease(0, .1, u)); k.text('"I CHOSE THIS"', 830, 640, 1.25, GOLD, ease(.78, .88, u)); k.text('?', 110, 640, 2.4, ROSE, ease(.02, .1, u))


def flatland(k, u, t):       # a ball passes through a flat sheet: from the side, and what the flat people see
    k.path([(170, 640), (700, 640), (910, 780), (380, 780)], BLUE, 5, 1, ease(0, .12, u), closed=True); z = 230 - 460 * ease(.15, .95, u); cy = 710 - z; R = 150
    k.arc(540, cy, R, GOLD, 6, ease(.08, .16, u)); k.arc(540, cy, R, GOLD, 3, .5 * ease(.08, .16, u), ry=36); r = math.sqrt(max(0, R * R - z * z)); k.arc(540, 710, r, ROSE, 8, 1.0 if r > 2 else 0, ry=r * .32)
    k.path([(250, 1140), (830, 1140)], BLUE, 3, .6); k.text('WHAT THEY SEE', 540, 1215, 1.1, BLUE, ease(.1, .2, u)); k.arc(540, 1060, r * .72, ROSE, 8, 1.0 if r > 2 else 0)
    if r <= 2 and u > .2: k.text('...', 540, 1060, 2, ROSE, .8)


def moon(k, u, t):           # an eye looks at the moon; it blinks, and the moon isn't drawn while it is shut
    bl = 1 if .42 < u < .6 or .8 < u < .9 else 0; a = ease(0, .15, u); o = 1 - bl
    k.arc(540, 560, 150, GOLD, 7, a * o + .0)
    for x, y, r in ((500, 520, 30), (590, 600, 42), (520, 630, 18), (600, 500, 14)): k.arc(x, y, r, GOLD, 4, .7 * a * o)
    if bl:
        for i in range(12): b = i / 12 * 360; k.arc(540, 560, 150, BLUE, 3, .35, .04, b)
        k.text('?', 540, 560, 3, BLUE, .7)
    up = [(300 + 480 * i / 30, 1020 - (110 * o + 2) * math.sin(math.pi * i / 30)) for i in range(31)]; lo = [(300 + 480 * i / 30, 1020 + 90 * math.sin(math.pi * i / 30)) for i in range(31)]
    k.path(up if o else lo, WHITE, 7, a); k.path(lo, WHITE, 7, a)
    if o: k.arc(540, 1000, 62, BLUE, 6, a); k.dot(540, 1000, 26, WHITE, a); k.path([(540, 890), (540, 740)], WHITE, 3, .4 * a)
    else:
        for i in range(5): x = 380 + i * 80; k.path([(x, 1100), (x + (i - 2) * 10, 1140)], WHITE, 5)


def cells(k, u, t):          # a person made of thousands of dots; closer, each dot is a little thing with nothing to say
    R = random.Random(5); z = 1 + 5.2 * ease(.45, .85, u) ** 1.5; cx, cy = 540, 760
    for i in range(1100):
        q = R.random(); v = R.random()
        if q < .16: a = R.random() * 6.283; r = 74 * math.sqrt(v); x, y = 540 + r * math.cos(a), 480 + r * math.sin(a)
        elif q < .56: x, y = 540 + (R.random() - .5) * 170, 570 + 260 * v
        elif q < .76: s = R.choice((-1, 1)); x, y = 540 + s * (100 + 62 * v) + (R.random() - .5) * 42, 590 + 250 * v
        else: s = R.choice((-1, 1)); x, y = 540 + s * (48 + 16 * v) + (R.random() - .5) * 60, 830 + 310 * v
        x += 3 * math.sin(t * 2 + i); y += 3 * math.cos(t * 1.7 + i * 1.3); X, Y = cx + (x - cx) * z, cy + (y - cy) * z
        if not (0 < X < W and 250 < Y < 1330): continue
        a = ease(i / 1500 * .3, i / 1500 * .3 + .06, u); k.dot(X, Y, 3.2 * z ** .55, GOLD if i % 3 else ROSE, a * (.9 - .7 * ease(1.6, 3.4, z)))
        if z > 2.6: k.arc(X, Y, 5.4 * z, GOLD if i % 3 else ROSE, 3, ease(2.6, 4, z) * .55, n=20)
    k.text('30,000,000,000,000', 540, 350, 1.5, WHITE, ease(.1, .2, u) * (1 - ease(.5, .6, u))); k.text('"WHO?"', 540, 350, 1.8, WHITE, ease(.8, .88, u))


def pages(k, u, t):          # a life laid out as pages: every moment there at once, and a light that seems to move along them
    n = 9; on = (u * 1.25 - .15) * n
    for i in range(n):
        x = 90 + i * 92; y = 560 + i * 26; a = ease(i * .03, .1 + i * .03, u); lit = math.exp(-(i - on) ** 2 * 1.2)
        k.path([(x, y), (x + 150, y - 46), (x + 150, y + 270), (x, y + 316)], WHITE, 4 + 4 * lit, a * (.4 + .6 * max(lit, ease(.82, .95, u))), closed=True)
        h = 60 + 150 * math.sin(math.pi * min(1, (i + 1) / 7)) ** 1 if i < 7 else 60 + 150 * .75; k.man(x + 76, y + 256, h if i < 8 else 130, GOLD, 4, a * (.45 + .55 * max(lit, ease(.82, .95, u))), .25 if i == 7 else 1.2 if i == 8 else 0)
    k.text('BORN', 150, 1010, 1.0, BLUE, ease(.1, .2, u)); k.text('NOW?', 90 + max(0, min(8, on)) * 92 + 75, 470 + max(0, min(8, on)) * 26, 1.2, ROSE, ease(.12, .2, u) * (1 - ease(.82, .9, u))); k.text('ALL OF IT', 700, 1220, 1.6, ROSE, ease(.86, .94, u))


def sentence(k, u, t):       # a sentence that says of itself that it cannot be proved
    k.path([(150, 600), (930, 600), (930, 860), (150, 860)], WHITE, 6, 1, ease(0, .2, u), closed=True); k.text('THIS SENTENCE', 540, 685, 1.9, GOLD, ease(.12, .22, u)); k.text("CAN'T BE PROVED", 540, 780, 1.9, GOLD, ease(.2, .3, u))
    P = [(540 + 470 * math.cos(b) * .72, 860 + 230 * math.sin(b)) for b in [math.pi * i / 40 for i in range(41)]]; k.path(P, ROSE, 6, 1, ease(.32, .55, u))
    if u > .55: x, y = P[-1]; k.path([(x - 24, y + 34), (x, y), (x + 26, y + 32)], ROSE, 6)
    k.text('PROVE IT: IT IS FALSE', 540, 1180, 1.1, BLUE, ease(.55, .65, u)); k.text("DON'T: IT IS TRUE", 540, 1240, 1.1, BLUE, ease(.7, .8, u))


def guess(k, u, t):          # a head: guesses run down, signals run up, and where they meet is what you see
    P = [(640, 1130), (640, 1000), (720, 960), (730, 880), (770, 850), (725, 760), (720, 640), (640, 520), (500, 480), (370, 530), (310, 650), (330, 790), (400, 890), (410, 1130)]
    k.path(P, WHITE, 6, 1, ease(0, .25, u))
    for i in range(6):
        a = ease(.2, .35, u); q = (t * .7 + i / 6) % 1; k.dot(520, 560 + 200 * q, 9, GOLD, a * math.sin(math.pi * q)); k.dot(520, 1080 - 260 * q, 9, BLUE, a * math.sin(math.pi * q))
    k.arc(520, 790, 46 + 6 * math.sin(t * 6), ROSE, 7, ease(.4, .55, u)); k.text('GUESS', 520, 440, 1.3, GOLD, ease(.2, .3, u)); k.text('SIGNAL', 520, 1190, 1.3, BLUE, ease(.25, .35, u)); k.text('WHAT YOU SEE', 830, 1040, 1.0, ROSE, ease(.5, .6, u))


def life(k, u, t):           # Conway's Game of Life: three rules, and something that walks
    n = 22; g = {(1, 0), (2, 1), (0, 2), (1, 2), (2, 2), (12, 4), (13, 4), (12, 5), (13, 5), (6, 12), (7, 12), (8, 12), (7, 11), (15, 14), (16, 14), (17, 14), (16, 15), (16, 13)}
    for _ in range(int(max(0, u - .12) * 46)):
        c = {}
        for x, y in g:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx or dy: c[(x + dx, y + dy)] = c.get((x + dx, y + dy), 0) + 1
        g = {p for p, q in c.items() if (q == 3 or (q == 2 and p in g)) and 0 <= p[0] < n and 0 <= p[1] < n}
    s = 40; x0, y0 = 100, 370
    for i in range(n + 1): k.path([(x0 + i * s, y0), (x0 + i * s, y0 + n * s)], BLUE, 2, .3 * ease(0, .1, u)); k.path([(x0, y0 + i * s), (x0 + n * s, y0 + i * s)], BLUE, 2, .3 * ease(0, .1, u))
    for x, y in g: X, Y = x0 + x * s, y0 + y * s; k.path([(X + 7, Y + 20), (X + 33, Y + 20)], GOLD, 26, ease(.02, .1, u))


def nest(k, u, t):           # a world on a screen, watched by someone in a world on a screen
    z = 2.4 ** ((t * .45) % 1)
    for i in range(-1, 6):
        s = z * 2.4 ** (-i); w, h = 330 * s, 420 * s
        if w > 1500 or w < 8: continue
        a = ease(0, .12, u) * min(1, w / 60) * (1 - ease(520, 900, w)); k.path([(540 - w, 800 - h), (540 + w, 800 - h), (540 + w, 800 + h), (540 - w, 800 + h)], WHITE, max(2, 6 * min(1.3, s)), a, closed=True)
        k.man(540 - w * .68, 800 + h * .93, h * .62, GOLD, max(2, 6 * min(1.3, s)), a)


def teleport(k, u, t):       # the machine: apart here, together there; and then the first one is still standing here
    for x in (270, 810): k.arc(x, 1100, 130, BLUE, 6, ease(0, .1, u), ry=36); k.arc(x, 520, 130, BLUE, 6, ease(0, .1, u), ry=36)
    a = 1 - ease(.18, .32, u) * (1 - ease(.68, .8, u)); k.man(270, 1095, 420, GOLD, 8, ease(.03, .1, u) * a, hat=RED_HAT); k.man(810, 1095, 420, ROSE if u > .7 else GOLD, 8, ease(.45, .6, u), hat=RED_HAT); R = random.Random(2)
    for i in range(160):
        q = ease(.2 + .15 * R.random(), .42 + .15 * R.random(), u); x, y = 270 + R.uniform(-70, 70), 1095 - R.random() * 420
        if 0 < q < 1: k.dot(x + 540 * q, y - 260 * math.sin(math.pi * q) * R.random(), 5, WHITE)
    k.text('WHICH ONE?', 540, 1230, 1.6, ROSE, ease(.82, .9, u))


def eyes(k, u, t):           # an eye with an eye in it with an eye in it
    z = 2.9 ** ((t * .4) % 1)
    for i in range(-1, 6):
        s = z * 2.9 ** (-i); w = 400 * s
        if w > 2400 or w < 10: continue
        a = ease(0, .12, u) * min(1, w / 50) * (1 - ease(800, 1500, w)); lw = max(2, 7 * min(1.2, s)); h = .55 * w
        for g in (-1, 1): k.path([(540 - w + 2 * w * j / 30, 800 + g * h * math.sin(math.pi * j / 30)) for j in range(31)], WHITE, lw, a)
        k.arc(540, 800, .5 * w, GOLD if i % 2 else BLUE, lw, a)


def nothing(k, u, t):        # take everything out of the frame; then the frame; what is that
    R = random.Random(3)
    for i in range(70): x, y, r = R.uniform(200, 880), R.uniform(460, 1120), R.uniform(4, 34); p = .12 + .28 * R.random(); g = ease(p, p + .07, u); k.arc(x, y, r * (1 - g), (GOLD, BLUE, ROSE, WHITE)[i % 4], 4, ease(0, .08, u) * (1 - g), n=20)
    k.path([(170, 430), (910, 430), (910, 1150), (170, 1150)], WHITE, 6, 1 - ease(.62, .75, u), ease(0, .12, u), closed=True); k.text('EMPTY', 540, 790, 1.6, WHITE, ease(.48, .54, u) * (1 - ease(.6, .66, u))); k.text('STILL SPACE', 540, 790, 1.6, BLUE, ease(.76, .84, u))


def loop(k, u, t):           # someone walks round a circle; the tally of laps does not stop
    k.arc(540, 780, 300, BLUE, 6, 1, ease(0, .2, u)); b = -math.pi / 2 + u * u * 40; x, y = 540 + 300 * math.cos(b), 780 + 300 * math.sin(b); k.man(x, y, 150, GOLD, 6, ease(.05, .12, u), b + math.pi / 2, step=t * 14, hat=BLUE_HAT)
    n = int(10 ** (u * 9.2)); k.text('{:,}'.format(n), 540, 780, 1.5 if n < 1e7 else 1.15, WHITE, ease(.15, .25, u))


def orbit(k, u, t):          # throw a ball harder and harder: it falls, it falls further, and then it falls all the way round
    x, y, r = 540, 860, 190; k.arc(x, y, r, BLUE, 6, 1, ease(0, .12, u)); k.man(x, y - r, 90, GOLD, 5, ease(.06, .14, u), hat=RED_HAT)
    for i, (reach, a) in enumerate(((50, .14), (115, .3), (360, .46))):
        p = ease(a, a + (.12 if i < 2 else .3), u)
        if p <= 0: continue
        h = lambda b: r + 56 * (1 - (b / reach) ** 2) if i < 2 else r + 90
        P = [(x + h(b) * math.sin(math.radians(b)), y - h(b) * math.cos(math.radians(b))) for b in [reach * j / 60 for j in range(int(60 * p) + 1)]]
        k.path(P, ROSE if i == 2 else WHITE, 6 if i == 2 else 4, 1 if i == 2 else .6); k.dot(P[-1][0], P[-1][1], 11, ROSE if i == 2 else WHITE)
    k.text('STILL FALLING', x, 1230, 1.6, ROSE, ease(.78, .86, u))


def scales(k, u, t):         # ring inside ring: out from an atom to a galaxy, and the same small figure says "here is the middle"
    z = u * 5.2; names = ('ATOM', 'CELL', 'YOU', 'EARTH', 'GALAXY', '?')
    for i, nm in enumerate(names):
        r = 330 * 5.0 ** (i - z)
        if r < 6 or r > 1500: continue
        a = min(1, r / 40) * (1 - ease(520, 1100, r)); k.arc(540, 800, r, (ROSE, BLUE, GOLD, BLUE, ROSE, WHITE)[i], 6, a); k.text(nm, 540, 800 - r - 40, 1.5, (ROSE, BLUE, GOLD, BLUE, ROSE, WHITE)[i], a * ease(60, 160, r))
    k.dot(540, 800, 8, WHITE); k.text('THE MIDDLE', 540, 1240, 1.3, WHITE, ease(.05, .12, u))


def twocolors(k, u, t):      # one apple, two heads; in each head the apple has another colour; both say the same word
    def apple(x, y, r, c, a, w=7): k.path([(x + r * (math.cos(g) * (1 + .12 * math.sin(g))), y - r * .95 * math.sin(g) + (r * .22 if abs(g - math.pi / 2) < .3 else 0)) for g in [i / 40 * 2 * math.pi for i in range(41)]], c, w, a); k.path([(x, y - r * .75), (x + r * .18, y - r * 1.35)], c, w, a)
    apple(540, 1110, 80, WHITE, ease(0, .1, u))
    for x, c, hat, q in ((250, (255, 80, 80), RED_HAT, .18), (830, (80, 170, 255), BLUE_HAT, .3)):
        a = ease(.06, .16, u); k.arc(x, 1000, 70, GOLD, 7, a); k.path([(x - 66, 960), (x + 10, 830), (x + 66, 960)], hat, 7, a, closed=True)
        g = ease(q, q + .1, u); [k.dot(x + (540 - x) * .12 * j, 800 - 34 * j, 6 + 4 * j, WHITE, g) for j in range(2)]; k.arc(x + (540 - x) * .2, 590, 150, WHITE, 5, g, ry=125); apple(x + (540 - x) * .2, 600, 62, c, g)
        k.text('RED', x, 1140, 1.7, WHITE, ease(.52, .6, u))


def halves(k, u, t):         # one second, half a second, a quarter: the steps never stop and the line is never passed
    x0, x1, y = 130, 950, 820; k.path([(x0, y), (x1, y)], BLUE, 5, .7, ease(0, .1, u)); k.path([(x1, y - 150), (x1, y + 150)], ROSE, 8, ease(.02, .1, u)); k.text('THE END', x1 - 130, y - 210, 1.3, ROSE, ease(.06, .14, u)); a, n = x0, 0
    for i in range(14):
        b = a + (x1 - a) / 2; q = ease(.12 + .8 * (1 - .8 ** i), .12 + .8 * (1 - .8 ** (i + 1)), u)
        if q <= 0: break
        k.path([(a + (b - a) * j / 20, y - (b - a) * .55 * math.sin(math.pi * j / 20)) for j in range(21)], GOLD, 7, 1, q); n = i + 1 if q > .5 else n; k.path([(b, y - 24), (b, y + 24)], GOLD, 5, q); a = b
    k.text('THOUGHTS: %s' % (max(1, n)), 540, y + 300, 1.6, WHITE, ease(.14, .2, u))


def oneline(k, u, t):        # one line runs up and down through time; where it crosses NOW there is somebody, every time
    n, top, bot, now = 9, 430, 1160, 800; p = [(110 + 860 * i / n, (bot, top)[i % 2]) for i in range(n + 1)]; q = ease(.1, .7, u)
    k.path([(80, now), (1000, now)], BLUE, 6, .9, ease(0, .1, u)); k.text('NOW', 540, now + 440, 1.5, BLUE, ease(.04, .12, u)); k.path(p, GOLD, 6, .85, q)
    for i in range(n):
        x = 110 + 860 * (i + .5) / n; a = ease((i + .5) / n - .02, (i + .5) / n + .06, q * 1.05)
        if a > 0: k.dot(x, now, 9, WHITE, a); k.man(x, now - 4, 150, (GOLD, ROSE, WHITE)[i % 3], 6, a, hat=(RED_HAT, BLUE_HAT)[i % 2])
    k.text('HOW MANY PEOPLE?', 540, 350, 1.5, ROSE, ease(.8, .88, u))


def swapped(k, u, t):        # what he remembers crosses over to the other one, and the other way; then the hats go too, and nothing has changed
    m, h = ease(.2, .5, u), ease(.62, .82, u); a = ease(0, .1, u); R = random.Random(5)
    for x, w, c in ((290, 1, (255, 90, 90)), (790, -1, (90, 160, 255))):
        k.man(x, 1150, 460, WHITE, 8, a); hx, hy = x + w * 500 * h, 690 - 150 * math.sin(math.pi * h); k.path([(hx - 48, hy), (hx + 8, hy - 120), (hx + 48, hy)], c, 9, a, closed=True)
        for i in range(34):
            g, r = R.random() * 6.28, 34 * math.sqrt(R.random()); d = max(0, min(1, m * 1.5 - .5 * R.random())); k.dot(x + r * math.cos(g) + w * 500 * d, 736 + r * math.sin(g) - 190 * math.sin(math.pi * d) * (.6 + .6 * R.random()), 6, c, a)
    k.text('WHAT MOVED?', 540, 1240, 1.6, GOLD, ease(.86, .94, u))


def climb(k, u, t):          # down the hole he gets smaller while the clock runs forward; up the other side he grows and it runs back
    x0, x1, top, bot = 330, 750, 480, 1130; a = ease(0, .1, u); d, c = ease(.1, .45, u), ease(.55, .92, u)
    for x in (x0 - 130, x0 + 130, x1 - 130, x1 + 130): k.path([(x, top), (x, bot + 40)], BLUE, 5, .8 * a)
    k.path([(x0 - 260, top), (x0 - 130, top)], BLUE, 5, a); k.path([(x0 + 130, top), (x1 - 130, top)], BLUE, 5, a); k.path([(x1 + 130, top), (x1 + 260, top)], BLUE, 5, a)
    if u < .5: h = 210 - 160 * d; k.man(x0, top + (bot - top) * d, h, GOLD, 6, a, step=t * 9, hat=RED_HAT)
    else: h = 50 + 160 * c; k.man(x1, bot - (bot - top) * c, h, GOLD, 6, 1, step=t * 9, hat=RED_HAT)
    m = 10 * d if u < .5 else 10 * (1 - c); k.arc(540, 800, 78, WHITE, 6, a); g = 2 * math.pi * m / 10; k.path([(540, 800), (540 + 60 * math.sin(g), 800 - 60 * math.cos(g))], ROSE, 7, a)
    k.text('%d MIN' % round(m), 540, 1240, 1.7, ROSE, a)


DRAW = {f.__name__: f for f in (climb, twocolors, halves, oneline, swapped, globe, branch, hand, dominos, flatland, moon, cells, pages, sentence, guess, life, nest, teleport, eyes, nothing, loop, orbit, scales)}


def over(frame, name, u, t, k):
    """The frame (RGB uint8, 1080 x 1920) dimmed by k (0..1) with the drawing at u laid over it."""
    import cv2
    import numpy as np
    ink = Ink(); DRAW[name](ink, u, t); im = ink.done()
    base = cv2.addWeighted(frame, 1 - .86 * k, np.full_like(frame, (10, 10, 40)), .8 * k, 0)
    return cv2.add(base, cv2.convertScaleAbs(im, alpha=k))


if __name__ == '__main__':
    import sys
    import cv2
    import numpy as np
    rows = []
    for nm in DRAW:
        row = []
        for u in (.12, .35, .6, .8, .97): row.append(cv2.resize(over(np.full((H, W, 3), 90, np.uint8), nm, u, u * 4.5, 1.0), (180, 320), interpolation=cv2.INTER_AREA))
        rows.append(np.hstack(row))
    a = np.vstack(rows[:4]), np.vstack(rows[4:8]), np.vstack(rows[8:12]), np.vstack(rows[12:16]), np.vstack(rows[16:20]), np.vstack((rows[20:] * 4)[:4]); cv2.imwrite(sys.argv[1], cv2.cvtColor(np.hstack(a), cv2.COLOR_RGB2BGR))
