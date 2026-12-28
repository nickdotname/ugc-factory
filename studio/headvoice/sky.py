"""Out of the chapel: evening sky, clouds going by at three depths, fields and the chapel far below, and an aeroplane with grandma at the front.
Drawn in the same ink as the room (art.py). fly() is one picture of it, a float BGR image 0..1."""
import cv2, numpy as np
from .art import *
from .room import bgr, big, RINGS



def cloud(p, x, y, s, c, o, seed):
    r = k.rnd(seed); B = [(-150, 0, 74), (-70, -46, 92), (30, -62, 104), (120, -20, 84), (190, 14, 60), (-210, 24, 50)]
    with p.at(x, y, 0, s):
        if o:
            for a, b, q in B: p.oval(a, b, q + o, q * (.86 + .1 * r.rand()) + o).fill(INK)
            p.box(-250, 10 - o, 500, 60 + 2 * o, 34).fill(INK)
        for a, b, q in B: p.oval(a, b, q, q * .88).fill(c)
        p.box(-250, 10, 500, 60, 30).fill(c)
        for a, b, q in B[:4]: p.oval(a - 14, b - 18, q * .62, q * .5).fill('#FFFFFF', .28)


def plane(p, T, riders, z=1.0, long=1.0):
    """The aeroplane at the origin, nose to the right, and who is on it: (x, dict of colours, acting, mouth, size)."""
    L = long; w = sin(T * 7)
    limb(p, [(40 * L, 60), (-120 * L, 10 + 26 * w), (-250 * L, 60 - 30 * w)], 30, '#E8485A', 8)
    for x, c, a, say, s in riders:
        with p.at(0, 0, 0, 1):
            p.poly([(-1100, -1200), (1100, -1200), (1100, 226), (-1100, 226)], True); p.c.clip(); player(p, T + x, x, -60 + 6 * sin(T * 5 + x), s, c, a, say, 1. if c['who'] != 'gran' else 0, seed=x * .01, blink=False, body=True, hatsway=2.2)
    solid(p, [(-300 * L, 236), (-372 * L, 80), (-300 * L, 80), (-216 * L, 214)], '#E8485A', 11); solid(p, [(-330 * L, 226), (-120 * L, 186), (200 * L, 186), (330 * L, 226), (366 * L, 268), (320 * L, 306), (180 * L, 330), (-150 * L, 326), (-300 * L, 284)], '#FFF3D6', 11, -10, -26, .3, .3)
    n = int(6 * L)
    for i in range(n): p.oval((-150 + 400 * i / max(1, n - 1)) * L - 40 * (L - 1), 250, 17, 19).both('#8FD6FF', INK, 7)
    p.soft([(262 * L, 206), (330 * L, 226), (352 * L, 258), (270 * L, 252)]); p.both('#8FD6FF', INK, 8); solid(p, [(-60, 290), (140, 290), (10, 420), (-190, 420)], '#F6B63C', 11); x = 372 * L; p.oval(x, 262, 15, 15).both('#E8485A', INK, 7); p.oval(x + 12, 262, 8, 92 * abs(sin(T * 47)) + 8).fill('#FFFFFF', .55)


def evening(T, lev):
    """The sky by itself: rings out of the sun."""
    y, x = np.mgrid[0:H // 4, 0:W // 4].astype('f4') * 4; v = y / H; hue = .5 + .5 * sin(T * .35); img = np.zeros((H // 4, W // 4, 3), 'f4')
    stops = [(0., '#3A2A7A'), (.30, '#A8479A'), (.52, '#F2836B'), (.72, '#FFCF7A'), (1., '#FFE6AE')]; c = np.stack([np.interp(v, [q for q, _ in stops], [bgr(h)[i] for _, h in stops]) for i in range(3)], -1).astype('f4')
    sx, sy = 700, 800; d = np.hypot(x - sx, y - sy); d = d + 22 * np.sin(x / 130 + T) + 20 * np.sin(y / 150 - T * .8); q = d / 120 - T * .42; i = np.floor(q).astype('i4'); f = q - i; C = np.array([bgr(h) for h in RINGS[2]], 'f4'); e = np.clip((f - .5) * 10 + .5, 0, 1)[..., None]; rg = C[i % 4] * (1 - e) + C[(i + 1) % 4] * e; m = np.clip(1.15 - d / 1050, 0, 1)[..., None] * (.55 + .25 * lev); img = c * (1 - m) + rg * m
    sun = np.clip((150 + 16 * lev - np.hypot(x - sx, y - sy)) / 6, 0, 1)[..., None]; img = img * (1 - sun) + bgr('#FFF6CF') * sun; img = img + np.exp(-(np.hypot(x - sx, y - sy) / 420) ** 2)[..., None] * bgr('#FFC36B') * (.25 + .3 * lev); img = big(img); return img


def fly(T, u0, lev, riders, loop, roll=0.):
    """T: seconds; u0: seconds since they left; lev: how loud the song is 0..1; loop: 0..1 through the loop."""
    img = evening(T, lev)
    p = Pen()
    with p.at(540, 1560 + 60 * min(1, u0 / 2), 0, 1):                                            # the ground, going away
        F = ['#5E9C6B', '#83B56A', '#C9B45C', '#4F8A74', '#A3C06F']; g = -(T * 210) % 270
        for j in range(3):
            for a in range(-4, 6): h0, h1 = 90 * j ** 1.25, 90 * (j + 1) ** 1.25 + (300 if j == 2 else 0); k0, k1 = 1 + .42 * j, 1 + .42 * (j + 1); X = (a * 270 - 270 + g) if 1 else 0; p.poly([(X * k0, h0), ((X + 270) * k0, h0), ((X + 270) * k1, h1), (X * k1, h1)]).both(F[(a * 2 + j - int(-T * 210 // 270)) % 5], INK, 5)
        X = 260 - 230 * u0; z = max(.35, 1 - .16 * u0)
        with p.at(X, 60, 0, z): box(p, -70, -90, 140, 110, '#F3E6CE', 6, 7); solid(p, [(-90, -86), (0, -160), (90, -86)], '#B0455C', 7); box(p, -26, -230, 52, 90, '#F3E6CE', 4, 7); solid(p, [(-36, -226), (0, -300), (36, -226)], '#B0455C', 7); p.box(-18, -40, 36, 60, 12).both('#6B4A3C', INK, 6)
    for sp, yy, s, col, o, n in ((150, 330, .55, '#F6B9B0', 0, 3), (330, 1240, .85, '#FFD9C2', 0, 3), (620, 1500, 1.25, '#FFF1E2', 9, 2)):
        for j in range(n): X = (j * (1900 / n) + 400 * s - sp * T) % 1900 - 410; cloud(p, X, yy + 60 * ((j * 7) % 3) - 40, s, col, o, j + 1)
    img = k.over(img, p.layer()); p = Pen()
    a = 2 * pi * loop; R_ = 330 * sin(pi * min(1, loop)) if 0 < loop < 1 else 0; X, Y = 520 + R_ * sin(a), 900 - R_ * (1 - cos(a)) * .62 + 26 * sin(T * 1.7) - 18 * lev; ent = ease(ramp(u0, -.12, .36)); X -= 900 * (1 - ent); Y += 500 * (1 - ent)
    for j in range(9): q = (T * 1.7 + j * .29) % 1; yy = 300 + 150 * j; p.poly([(1300 - 1800 * q, yy), (1560 - 1800 * q, yy)], False).line('#FFFFFF', 6, .42)
    with p.at(X, Y, -8 + 5 * sin(T * 1.3) - 360 * loop + roll - 16 * (1 - ent), .93 - .20 * sin(pi * loop)): plane(p, T, riders, 1, 1.45)
    img = k.over(img, p.layer()); p = Pen(); X = 1500 - (T * 1500) % 4200; cloud(p, X, 1690, 2.3, '#FFF7EC', 14, 5); c_, a_ = p.layer(); q = np.dstack([c_, a_]); q = cv2.resize(cv2.GaussianBlur(cv2.resize(q, (W // 4, H // 4)), (0, 0), 3), (W, H)); img = img * (1 - q[..., 3:]) + q[..., :3]
    b = cv2.resize(np.clip(img - .80, 0, 1), (W // 8, H // 8), interpolation=cv2.INTER_AREA); return np.clip(img + big(cv2.GaussianBlur(b, (0, 0), 9)) * .7, 0, 1).astype('f4')
