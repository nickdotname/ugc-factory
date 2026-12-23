"""The places: one for each material, drawn here as plain shapes and then made of the same stuff as the two in front of it.

A set is a list of pieces, far to near. A piece is a picture with a depth (0 = the horizon, 1 = where they stand, 2 = in front of
the lens) and a way of moving. Everything is our own drawing; no known picture is copied. The colours come in palettes, so the
same place is not the same twice."""
import math
import numpy as np, cv2
from .hand import noise, blur, ss
from .people import art
from . import stuff as S

W, H, M = 1080, 1920, 170                                     # M: what the camera may see beyond the frame
TAU = 2 * math.pi
def rgb(s): return np.array([int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


class Art:
    def __init__(s, w, h, bg=None, ox=0, oy=0): s.w, s.h, s.ox, s.oy = w, h, ox, oy; s.im = np.zeros((h, w, 3), np.float32); s.a = np.zeros((h, w), np.float32); s.reg = np.zeros((h, w), np.uint8); s.n = 0; (bg is not None) and s.poly([(-9, -9), (w + 9, -9), (w + 9, h + 9), (-9, h + 9)], bg, raw=True)
    def poly(s, pts, col, to=None, raw=False, g=None, new=True):
        """to: the colour at the far end of g = (x0, y0, x1, y1)."""
        p = np.asarray(pts, np.float32) + (0 if raw else np.array([s.ox, s.oy], np.float32)); m = np.zeros((s.h, s.w), np.uint8); cv2.fillPoly(m, [np.round(p * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); s.n += new; k = (m.astype(np.float32) / 255)[..., None]; c = rgb(col) if isinstance(col, str) else np.asarray(col, np.float32)
        if to is not None:
            c2 = rgb(to) if isinstance(to, str) else np.asarray(to, np.float32); x0, y0, x1, y1 = np.array(g, np.float32) + (0 if raw else np.array([s.ox, s.oy] * 2)); yy, xx = np.mgrid[0:s.h, 0:s.w].astype(np.float32); u = ss(0, 1, ((xx - x0) * (x1 - x0) + (yy - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2)).astype(np.float32)[..., None]; c = c * (1 - u) + c2 * u
        s.im = s.im * (1 - k) + c * k; s.a = np.maximum(s.a, k[..., 0]); s.reg[m > 127] = 1 + (s.n - 1) % 250; return s
    def ell(s, x, y, a, b=None, col='ffffff', r=0., **k): t = np.linspace(0, TAU, 72, endpoint=False); b = b or a; c, q = math.cos(r), math.sin(r); return s.poly(np.stack([x + a * np.cos(t) * c - b * np.sin(t) * q, y + a * np.cos(t) * q + b * np.sin(t) * c], 1), col, **k)
    def tape(s, pts, wd, col, **k):
        p = curve(pts); d = np.gradient(p, axis=0); n = np.stack([-d[:, 1], d[:, 0]], 1) / (np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-6); u = np.linspace(0, 1, len(p)); w = np.interp(u, np.linspace(0, 1, len(np.atleast_1d(wd))), np.atleast_1d(wd))[:, None] / 2; return s.poly(np.vstack([p + n * w, (p - n * w)[::-1]]), col, **k)
    def frame(s, seed=1): return art(s.im, s.a, s.reg, seed)


def curve(p, n=10): return S.smooth_line(p, n)
def wavy(x0, x1, y, amp, k, ph=0., n=60, up=0.): x = np.linspace(x0, x1, n); return np.stack([x, y + amp * np.sin((x - x0) / (x1 - x0) * TAU * k + ph) + amp * .4 * np.sin((x - x0) / (x1 - x0) * TAU * k * 2.3 + ph * 2) + up * ((x - (x0 + x1) / 2) / (x1 - x0)) ** 2 * 4], 1)
def ground(line, bottom): return np.vstack([line, [[line[-1, 0], bottom], [line[0, 0], bottom]]])
def star(x, y, r, n=5, k=.45, a0=-math.pi / 2): t = a0 + np.arange(2 * n) * math.pi / n; q = np.where(np.arange(2 * n) % 2, r * k, r); return np.stack([x + q * np.cos(t), y + q * np.sin(t)], 1)
def leaf(x, y, l, w, a): t = np.linspace(0, 1, 14); u = np.concatenate([t, t[::-1]]) * l; v = np.concatenate([np.sin(t * math.pi) ** .8, -np.sin(t[::-1] * math.pi) ** .8]) * w; c, s = math.cos(a), math.sin(a); return np.stack([x + u * c - v * s, y + u * s + v * c], 1)


def flower(A, x, y, r, pet, eye, n=9, k=.34, a0=0., two=None):
    if two:
        for i in range(n): a = a0 + TAU * (i + .5) / n; A.poly(leaf(x + r * .2 * math.cos(a), y + r * .2 * math.sin(a), r * .88, r * k * .62, a), two)
    for i in range(n): a = a0 + TAU * i / n; A.poly(leaf(x + r * .15 * math.cos(a), y + r * .15 * math.sin(a), r * .8, r * k * .6, a), pet)
    A.ell(x, y, r * .3, None, eye); return A


class Piece:
    """pic: RGBA 0-255; at: its middle on the 1080 x 1920 plane; go(t, b): dx, dy, turn, size on top of that (t seconds, b beats)."""
    def __init__(s, out, at, depth, go=None, add=None):
        o = np.dstack([np.clip(out[0], 0, 1), np.clip(out[1], 0, 1)]); s.pic = (o * 255 + .5).astype(np.uint8); s.at, s.depth, s.go = at, depth, go; s.add = None
        if len(out) > 2: s.add = np.clip(cv2.resize(out[2], None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA) * 160, 0, 255).astype(np.uint8)


BACK = (W / 2, H / 2)
def back(bg=None): return Art(W + 2 * M, H + 2 * M, bg, M, M)
def sway(k, sp=1., ph=0., dx=0.): return lambda t, b: (dx * math.sin(b * math.pi / 2 * sp + ph), 0, k * math.sin(b * math.pi / 2 * sp + ph), 1.)
def spin(per, pop=.0): return lambda t, b: (0, 0, TAU * b / per, 1 + pop * math.exp(-(b % 1) * 4))
def fly(x0, x1, per, y=0., amp=40, ph=0., tilt=.12): return lambda t, b: ((x0 + (x1 - x0) * ((b / per + ph) % 1)), y + amp * math.sin(b * math.pi / 2 + ph * 9), tilt * math.cos(b * math.pi / 2 + ph * 9), 1.)


# ---------------------------------------------------------------- oil: a low sun over a field, the sky turning round it
def oil(r, pal):
    top, mid, low, sun, hill, hill2, fld, pet = {0: ('12426b', '2f8f9d', 'f39a4a', 'ffe08a', '4b3b78', '27566b', '4f7a35', 'ffb51f'), 1: ('3a1d5c', 'c2417a', 'ffa35c', 'fff0b0', '27406e', '472a5e', '2e6b5a', 'ff5d3d'), 2: ('0c2350', '2459a6', '6fc0d8', 'fff3a6', '183a5f', '11505a', '1d6b4a', 'ffd23d')}[pal]
    A = back(top); sy = 640; A.poly([(-M, -M), (W + M, -M), (W + M, 1300), (-M, 1300)], top, mid, g=(0, 100, 0, 760)); A.poly(ground(wavy(-M, W + M, 700, 60, 1.3), 1300), mid, low, g=(0, 700, 0, 1120))
    for i in range(16): a = r.random() * TAU; q = 380 + 70 * i % 720 + r.random() * 60; A.tape([(540 + q * math.cos(a + u), sy + q * .92 * math.sin(a + u)) for u in np.linspace(0, .9 + .6 * r.random(), 5)], [4, 44, 30, 4], [low, sun, mid, 'ffffff', mid][i % 5])
    for q, c in ((345, low), (290, 'ffc766'), (232, sun)): A.ell(540, sy, q, None, c)
    yy, xx = np.mgrid[0:A.h, 0:A.w].astype(np.float32); fld_ = np.arctan2(yy - sy - M, xx - 540 - M) + math.pi / 2 + .5 * np.sin(np.hypot(xx - 540 - M, yy - sy - M) * .012); f = A.frame(2); P = [Piece(S.oil(f, 1.2, field=fld_, big=1.5), BACK, .22, lambda t, b: (0, 0, 0, 1.0))]
    A = Art(780, 780); 
    for i in range(18): a = TAU * i / 18; A.poly(leaf(390 + 240 * math.cos(a), 390 + 240 * math.sin(a), 130 if i % 2 else 90, 15, a), sun if i % 2 else 'ff9d3c')
    P.append(Piece(S.oil(A.frame(3), 1.2), (540, sy), .22, spin(24, .05)))
    A = Art(W + 2 * M, 900, None, M, -1020); A.poly(ground(wavy(-M, W + M, 1180, 70, 1.6, 1.), 1980), hill, hill2, g=(0, 1100, 0, 1500)); A.poly(ground(wavy(-M, W + M, 1300, 60, 1.1, 3.), 1980), hill2, fld, g=(0, 1260, 0, 1600)); f = A.frame(4); P.append(Piece(S.oil(f, 1.25, field=np.full(f.a.shape, .12, np.float32), big=1.4), (W / 2, 1470), .5))
    for k, (x, y, R, d, ph) in enumerate([(70, 1240, 210, .85, 0), (1010, 1180, 230, .85, 2), (-20, 1690, 330, 1.7, 1), (1090, 1730, 350, 1.7, 3)]):
        A = Art(int(R * 2.3), int(R * 3.6)); c = R * 1.15; A.tape([(c, R * 3.6), (c + 20, R * 2.4), (c, c)], R * .13, '3f7a35'); A.poly(leaf(c, R * 2.7, R * .9, R * .22, -.6), '5c9a3e'); A.poly(leaf(c, R * 3.0, R * .9, R * .22, math.pi + .5), '3f7a35'); flower(A, c, c, R * 1.12, pet, '5a2d1a', 13, .30, k, 'e8791e' if pal != 1 else 'c22a4a'); A.ell(c, c, R * .19, None, '8a4a1f'); f = A.frame(5 + k); yy, xx = np.mgrid[0:A.h, 0:A.w].astype(np.float32); P.append(Piece(S.oil(f, 1.3, field=np.where(yy < 2.3 * R, np.arctan2(yy - c, xx - c), math.pi / 2).astype(np.float32)), (x, y + R * .65), d, sway(.10 + .03 * (d > 1), 1, ph, 14)))
    return P


# ---------------------------------------------------------------- glass: a rose window that turns a petal a beat
def glass(r, pal):
    cs, bg = {0: (['c81f3a', 'f0a81c', '1f5fd0', 'f4e3a0', '7a2fb0', '12a08a'], ['14246e', '1c3fa0', '10306a', '2a59c8']), 1: (['e0451f', 'ffd257', '1fa89a', 'fff0c0', 'd12f7a', '2a62c9'], ['0f4a4f', '14706a', '0c3a4a', '1c8a80']), 2: (['f0b429', 'e23a55', '6a3bd0', 'ffe9a8', '2a8fe0', 'f07a2a'], ['3a1460', '56218c', '2a1050', '7434b4'])}[pal]
    A = back(bg[0]); n = 0
    for j in range(-1, 16):
        for i in range(-2, 8): x, y = i * 190 + (j % 2) * 95 - 60, j * 150 - 60; A.poly([(x, y - 98), (x + 95, y - 48), (x + 95, y + 52), (x, y + 102), (x - 95, y + 52), (x - 95, y - 48)], bg[(i * 7 + j * 3 + r.randrange(2)) % 4])
    for q in (0, 1): X = 0 if q == 0 else W; sg = 1 if q == 0 else -1; A.tape([(X - sg * 60, 2000), (X + sg * 70, 1500), (X + sg * 10, 1050), (X + sg * 90, 600), (X, 180)], [40, 26, 16], '1d8a4a'); [A.poly(leaf(X + sg * (30 + 40 * (i % 2)), 1800 - i * 190, 190, 48, (-.7 if q == 0 else math.pi + .7) + (.9 if i % 2 else -.3) * sg), ['2fae5a', '8fcf3a', '178a6a'][i % 3]) for i in range(9)]
    P = [Piece(S.glass(A.frame(2), 1.1, gap=120, lead=5, glow=.92), BACK, .3)]
    R = 540; A = Art(2 * R + 20, 2 * R + 20); c = R + 10; A.ell(c, c, R, None, '2a2433')
    for rr, k, (c1, c2), w_ in ((R * .97, 24, (cs[2], cs[4]), .24), (R * .72, 12, (cs[0], cs[1]), .30), (R * .40, 12, (cs[5], cs[3]), .21)):
        for i in range(k):
            a = TAU * i / k; b = TAU / k; t = np.linspace(a, a + b, 6); q = rr - R * w_; A.poly(np.vstack([np.stack([c + rr * np.cos(t), c + rr * np.sin(t)], 1), np.stack([c + q * np.cos(t[::-1]), c + q * np.sin(t[::-1])], 1)]), c1 if i % 2 else c2)
            if k == 12 or i % 2: m = a + b / 2; A.ell(c + (rr - R * w_ * .5) * math.cos(m), c + (rr - R * w_ * .5) * math.sin(m), R * w_ * .30, None, cs[(i // (1 if k == 12 else 2) + k) % 6])
    A.ell(c, c, R * .185, None, cs[1]); A.poly(star(c, c, R * .17, 8, .55), cs[3]); f = A.frame(3); f.rose = 1
    P.append(Piece(S.glass(f, .92, gap=100, lead=5.5, glow=1.15), (540, 660), .35, lambda t, b: (0, 0, TAU / 12 * (math.floor(b) + ss(0, .35, b % 1)), 1 + .03 * math.exp(-(b % 1) * 5))))
    for k, (x, y, ph) in enumerate([(130, 1330, 0), (960, 1270, .5)]):            # two glass birds beating their wings
        A = Art(420, 320); A.poly(leaf(60, 180, 290, 50, -.12), 'fff0c8'); A.poly(leaf(180, 160, 190, 46, -2.1 if k else -1.2), cs[1]); A.poly(leaf(200, 170, 170, 40, -1.7 if k else -.8), cs[0]); A.poly(leaf(80, 190, 90, 26, 2.8), cs[2]); A.poly([(345, 138), (395, 150), (345, 160)], cs[1]); A.ell(318, 144, 8, None, '101020'); P.append(Piece(S.glass(A.frame(8 + k), 1.1, gap=60, lead=4, glow=1.35), (x, y), .8, lambda t, b, ph=ph: (30 * math.sin(b * .8 + ph * 6), 40 * math.sin(b * math.pi / 2 + ph * 6), .18 * math.sin(b * math.pi / 2 + ph * 6), 1.)))
    return P


# ---------------------------------------------------------------- thread: a night garden on indigo cloth, a needle at work
def thread(r, pal):
    cloth, moon, a_, b_, c_, lf = {0: ('1d2547', 'f6e9c4', 'e2543f', 'f2a65a', 'f4c9c0', '3f8f6a'), 1: ('4a1730', 'ffd9a0', 'ff8a5c', '6fc3c0', 'ffe6d2', '6fa05a'), 2: ('123a3a', 'fff1cf', 'f07fa0', 'f5c542', 'fbe9ef', '58b07a')}[pal]
    h, w = H + 2 * M, W + 2 * M; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); wv = .5 + .25 * np.sin(xx * TAU / 6) * np.sign(np.sin(yy * TAU / 12)) + .25 * np.sin(yy * TAU / 6) * np.sign(np.sin(xx * TAU / 12)); n = noise(h, w, 90, 4); lin = rgb(cloth) * (.62 + .5 * wv + .28 * n + .08 * noise(h, w, 3, 5))[..., None]; lin += .10 * np.clip(1 - np.hypot(xx - w * .4, yy - h * .3) / 1100, 0, 1)[..., None]; P = [Piece((lin, np.ones((h, w), np.float32)), BACK, .3)]
    A = Art(720, 720); A.ell(360, 360, 330, None, moon); A.ell(300, 280, 70, 60, 'e9d3a0'); A.ell(450, 420, 96, 84, 'e9d3a0'); A.ell(330, 500, 48, 40, 'e9d3a0'); f = A.frame(3); y_, x_ = np.mgrid[0:720, 0:720].astype(np.float32); P.append(Piece(S.thread(f, 1.1, field=np.arctan2(y_ - 360, x_ - 360) + math.pi / 2, long=1.5), (540, 620), .3, lambda t, b: (0, 0, .05 * b, 1 + .02 * math.exp(-(b % 1) * 4))))
    A = Art(W + 2 * M, 900, None, M, 0)
    for i in range(34): x, y = r.randint(-M, W + M), r.randint(20, 880); (abs(x - 540) > 360 or y < 210) and A.poly(star(x, y, r.choice([12, 18, 28]), 4, .3, r.random()), moon)
    f = A.frame(4); P.append(Piece(S.thread(f, 1.), (W / 2, 450), .4))
    for k, (x, y, R, d, ph, col, c2) in enumerate([(60, 1010, 170, .75, 0, a_, c_), (1015, 960, 180, .75, 2, b_, a_), (180, 1420, 130, .9, 1, c_, b_), (930, 1450, 140, .9, 4, a_, b_), (-10, 1650, 290, 1.7, 3, b_, a_), (1100, 1690, 300, 1.7, 5, c_, a_)]):
        hh = int(R * 4.4); A = Art(int(R * 2.6), hh); c = R * 1.3; A.tape([(c - 10, hh), (c + R * .3, hh * .7), (c, c)], [R * .10, R * .13, R * .09], lf)
        for j in range(4): A.poly(leaf(c + R * .12, hh * (.62 + .1 * j), R * .95, R * .2, (-.6 if j % 2 else math.pi + .6)), lf if j % 2 else '8fc48a')
        flower(A, c, c, R * 1.15, col, moon, 8 + k % 3, .52, k * .3, c2); f = A.frame(6 + k); y_, x_ = np.mgrid[0:A.h, 0:A.w].astype(np.float32); fd = np.where(np.hypot(x_ - c, y_ - c) < R * 1.25, np.arctan2(y_ - c, x_ - c), .6); P.append(Piece(S.thread(f, 1.15, field=fd.astype(np.float32), long=1.3), (x, y + hh * .5 - c), d, sway(.08, 1, ph, 10)))
    A = Art(900, 60); A.poly([(10, 30), (120, 19), (860, 16), (892, 30), (860, 44), (120, 41)], 'dfe4ea'); im = A.im * (.55 + .6 * np.exp(-((np.arange(60)[:, None] - 24) / 6.) ** 2))[..., None]; al = A.a.copy(); cv2.ellipse(al, (840, 30), (32, 6), 0, 0, 360, 0, -1); P.append(Piece((im, al), (0, 0), 1.35, lambda t, b: (540 + 700 * math.cos(b * math.pi / 4 + 2.4), 420 + 330 * math.sin(b * math.pi / 2 + 1.), -.5 + .5 * math.cos(b * math.pi / 4), .75)))
    return P


# ---------------------------------------------------------------- clay: a rainbow you could pick up
def clay(r, pal):
    sky, rb, h1, h2, tr, cl = {0: ('7cc4e8', ['e8453c', 'f58a2c', 'fbd13b', '5cb85a', '3a86d6', '8a56c4'], '7cc255', '4f9f4a', 'e8564a', 'fdf6ea'), 1: ('f7b7a6', ['7a3fa8', 'd8457f', 'f47a4a', 'fcc84a', 'fff0c2'], '4fb0a0', '2f8088', 'f4c23c', 'fff4ea'), 2: ('fbd873', ['1f6fb5', '2fa5a0', '7cc25c', 'f7f0d8', 'f07a5a', 'd43d5a'], 'f08a4a', 'c95a3f', '3a9a7a', 'ffffff')}[pal]
    A = back(sky); P = [Piece(S.clay(A.frame(2), 1.1, puff=20), BACK, .2)]
    n = len(rb); R0 = 640; A = Art(1500, 1000); [A.tape([(750 - (R0 - i * 68) * math.cos(t), 760 - (R0 - i * 68) * math.sin(t)) for t in np.linspace(-.35, math.pi + .35, 26)], 72, c) for i, c in enumerate(rb)]; P.append(Piece(S.clay(A.frame(3), 1.2, puff=34, lift=1.3), (540, 760), .35, lambda t, b: (0, -10 * math.exp(-(b % 1) * 4), 0, 1 + .025 * math.exp(-(b % 1) * 4))))
    for k, (x, y, s_, ph) in enumerate([(150, 250, 1., 0), (900, 330, 1.2, 2), (620, 90, .8, 4)]):
        A = Art(560, 320, None, 50, 40); [A.ell(60 + 85 * i, 150 - q, 62 + q * .35, None, cl, new=(i == 0)) for i, q in enumerate((0, 38, 60, 30, 0))]; A.ell(230, 170, 190, 50, cl, new=False); P.append(Piece(S.clay(A.frame(4 + k), 1.1, puff=60, lift=1.2), (x, y), .45, lambda t, b, ph=ph, s_=s_: (60 * math.sin(b * .4 + ph), 14 * math.sin(b * math.pi / 2 + ph), .04 * math.sin(b * math.pi / 2 + ph), s_)))
    A = Art(W + 2 * M, 900, None, M, -1020); A.poly(ground(wavy(-M, W + M, 1240, 80, 1.3, .6), 1990), h1); A.poly(ground(wavy(-M, W + M, 1400, 70, .9, 2.8), 1990), h2); P.append(Piece(S.clay(A.frame(7), 1.2, puff=70, lift=1.2), (540, 1470), .6))
    for k, (x, y, R, d, ph) in enumerate([(70, 1190, 130, .75, 0), (1010, 1130, 150, .75, 1), (900, 1370, 95, .85, 3), (10, 1700, 210, 1.7, 2), (1090, 1740, 190, 1.7, 4)]):
        A = Art(int(R * 2.5), int(R * 3.6)); c = R * 1.25
        if k in (0, 1, 2): A.tape([(c, R * 3.5), (c, R * 1.4)], R * .3, 'a8683c'); A.ell(c, c, R, None, [tr, 'f7d046', tr][k]); [A.ell(c + R * .55 * math.cos(a), c + R * .55 * math.sin(a), R * .13, None, 'fff3df') for a in np.arange(5) * 1.26 + k]
        else: A.tape([(c, R * 3.5), (c, R * 1.3)], [R * .7, R * .5], 'fff0dc'); t = np.linspace(math.pi, TAU, 20); A.poly(np.vstack([np.stack([c + R * 1.15 * np.cos(t), R * 1.5 + R * 1.15 * np.sin(t)], 1), [(c + R * .9, R * 1.75), (c - R * .9, R * 1.75)]]), tr); [A.ell(c + q * R, R * z, R * .17, None, 'fffaf0') for q, z in ((-.6, 1.15), (0, .8), (.55, 1.2))]
        P.append(Piece(S.clay(A.frame(9 + k), 1.2, puff=R * .5, lift=1.1), (x, y + R * .7), d, lambda t, b, ph=ph: (0, 0, .07 * math.sin(b * math.pi / 2 + ph), 1 + .05 * math.exp(-(b % 1) * 4))))
    A = Art(420, 420); [A.tape([(210 + 120 * math.cos(a), 210 + 120 * math.sin(a)), (210 + 195 * math.cos(a), 210 + 195 * math.sin(a))], 34, 'f7a531') for a in np.arange(10) * TAU / 10]; A.ell(210, 210, 118, None, 'ffd23f'); P.insert(1, Piece(S.clay(A.frame(20), 1.1, puff=60), (820, 170), .3, spin(16, .06)))
    return P


# ---------------------------------------------------------------- paper: a box of cut sheets, lit from the back
def paper(r, pal):
    c = {0: ['fff2c4', 'ffd98a', 'ffb36b', 'f5835f', 'd9566a', '9c3f7c', '5b2f7a', '2f2260'], 1: ['fffbe6', 'd9f2d0', 'a3dcc0', '62bdb0', '3492a4', '27668f', '20426e', '18244a'], 2: ['fff0e4', 'ffd3cf', 'ffa8b4', 'f27a9b', 'c9538f', '87408a', '4b3179', '262459']}[pal]
    A = back(c[0]); P = [Piece(S.paper(A.frame(2), 1., steps=1), BACK, .12)]; A = Art(700, 700); A.ell(350, 350, 320, None, 'ffffff'); A.ell(350, 350, 262, None, c[1]); P.append(Piece(S.paper(A.frame(3), 1., steps=1), (540, 640), .15, lambda t, b: (0, 0, 0, 1 + .05 * math.exp(-(b % 1) * 4))))
    for k in range(6):                                                          # sheet after sheet, the hole a little wider each time
        A = back(); w_, h_ = W + 2 * M, H + 2 * M; rx, ry, cy = 300 + k * 62, 330 + k * 84, 660 + k * 12; t = np.linspace(0, TAU, 220, endpoint=False); n = 7 + k; ph = r.random() * 6; q = 1 + .085 * np.abs(np.sin(t * n / 2 + ph)) * (1 if k % 2 else -1) + .05 * np.sin(t * 3 + ph)
        A.poly([(-M - 9, -M - 9), (W + M + 9, -M - 9), (W + M + 9, H + M + 9), (-M - 9, H + M + 9)], c[k + 1]); hole = np.stack([540 + rx * q * np.cos(t), cy + ry * q * np.sin(t)], 1); m = np.zeros((A.h, A.w), np.uint8); cv2.fillPoly(m, [np.round((hole + M) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); A.a = 1 - m / 255.; A.reg[m > 127] = 0; A.a = A.a.astype(np.float32)
        P.append(Piece(shadowed(S.paper(A.frame(4 + k), 1., steps=1), 20 + 3 * k), BACK, .2 + .1 * k, lambda t, b, k=k: (0, 0, .03 * math.sin(b * math.pi / 4 + k * .9), 1 + .02 * math.sin(b * math.pi / 2 - k * .7))))
    for k, (x, y, R, d, ph, col) in enumerate([(250, 300, 74, .7, 0, 'ffffff'), (850, 260, 92, .8, 2, c[2]), (560, 150, 56, .6, 4, c[1]), (90, 700, 62, .8, 5, c[3])]):  # stars on strings
        A = Art(260, 900); A.tape([(130, 0), (130, 700)], 4, 'fffaf0'); A.poly(star(130, 760, R * 1.25, 5, .5), col); P.append(Piece(shadowed(S.paper(A.frame(12 + k), 1., steps=1), 14), (x, y - 310), d, lambda t, b, ph=ph: (0, 24 * math.sin(b * math.pi / 2 + ph), .07 * math.sin(b * math.pi / 2 + ph), 1.)))
    A = Art(420, 260); A.poly([(10, 130), (410, 20), (170, 170)], 'ffffff'); A.poly([(410, 20), (170, 170), (200, 245)], c[2]); A.poly([(410, 20), (200, 245), (250, 180)], c[3]); P.append(Piece(shadowed(S.paper(A.frame(18), 1., steps=1), 16), (0, 0), 1.3, lambda t, b: (-300 + 1700 * ((b / 8 + .1) % 1), 760 - 640 * math.sin(((b / 8 + .1) % 1) * math.pi) + 330, -.45 + .9 * ((b / 8 + .1) % 1), .8)))
    for k, (x, sg) in enumerate([(-10, 1), (1090, -1)]):                       # ferns at the lens
        A = Art(640, 900); A.tape([(320, 900), (320 + sg * 60, 500), (320 + sg * 190, 120)], [26, 16, 6], c[7]); [A.poly(leaf(320 + sg * (10 + 180 * (u ** 1.6)), 860 - 720 * u, 260 * (1 - .55 * u), 44 * (1 - .4 * u), (-.5 if q else math.pi + .5) - sg * -.0), c[6 + (i % 2)]) for i, u in enumerate(np.linspace(.08, .95, 8)) for q in (0, 1)]; P.append(Piece(shadowed(S.paper(A.frame(20 + k), 1., steps=1), 24), (x, 1620), 1.7, sway(.07, 1, k * 2, 12)))
    return P


def shadowed(o, s):
    """A sheet that throws its shadow on whatever lies behind it."""
    im, a = o; sh = cv2.warpAffine(blur(a, s), np.float32([[1, 0, s * .4], [0, 1, s * .9]]), a.shape[::-1], borderMode=cv2.BORDER_REPLICATE) * .5; A = a + (1 - a) * sh; return im * (a / np.maximum(A, 1e-3))[..., None], A


# ---------------------------------------------------------------- neon: rings that come at you down a wet street
def neon(r, pal):
    c = {0: [(1, .16, .55), (.15, .85, 1), (1, .72, .2), (.55, .3, 1), (.3, 1, .6)], 1: [(1, .35, .15), (1, .15, .75), (.2, .6, 1), (.2, 1, .9), (1, .85, .3)], 2: [(.2, 1, .75), (.6, .3, 1), (1, .25, .45), (.25, .6, 1), (1, .9, .4)]}[pal]; h, w = H + 2 * M, W + 2 * M
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); d = np.hypot(xx - w / 2, (yy - 830) * .8) / 1000; br = ((yy // 46) % 2 * 60 + xx) % 120; mort = ((yy % 46) < 5) | (br < 5); wall = (np.array([.050, .035, .095]) * (.75 + .6 * noise(h, w, 30, 3))[..., None] + np.exp(-d[..., None] ** 2 * 5) * np.array(c[3]) * .16) * np.where(mort, .45, 1.)[..., None]; P = [Piece((wall, np.ones((h, w), np.float32)), BACK, .3)]
    def tubes(A, seed, cols, wide=4.6): return S.neon(A.frame(seed), wide=wide, body=0., cols=[(0, 0, 0)] + cols + [(1, 1, 1)] * 250)
    shp = {0: lambda R: star(0, 0, R * 1.18, 3, .5, -math.pi / 2), 1: lambda R: np.stack([R * np.cos(np.arange(6) * TAU / 6 + math.pi / 6), R * np.sin(np.arange(6) * TAU / 6 + math.pi / 6)], 1), 2: lambda R: np.stack([R * np.cos(np.linspace(0, TAU, 60, endpoint=False)), R * np.sin(np.linspace(0, TAU, 60, endpoint=False))], 1)}[(pal + r.randrange(3)) % 3]
    for k in range(6):
        A = Art(1300, 1300, None, 650, 650); A.poly(shp(560), '000000'); o = tubes(A, 3 + k, [c[k % 5]], 7.); a = np.clip(o[2].max(-1) * 0 + (o[0].max(-1) > .5), 0, 1).astype(np.float32); a = blur(a, 1.2); P.append(Piece((o[0], a, o[2]), (540, 720), .3, lambda t, b, k=k: (0, 0, .5 * (((b / 6 + k / 6) % 1)) + .1 * math.sin(b * .4), .16 + 2.2 * ((b / 6 + k / 6) % 1) ** 1.9)))
    for k, (x, y, d_, ph) in enumerate([(120, 1090, .8, 0), (985, 1040, .8, 2)]):       # palms
        A = Art(620, 1200); A.tape([(300, 1190), (330, 800), (300, 330)], [44, 30, 22], '000000'); 
        for i, a in enumerate((-2.9, -2.35, -1.75, -1.1, -.5, .1)): A.poly(np.vstack([curve([(300, 330), (300 + 170 * math.cos(a), 330 + 170 * math.sin(a) - 30), (300 + 270 * math.cos(a), 330 + 250 * math.sin(a) + 70)]), curve([(300 + 270 * math.cos(a), 330 + 250 * math.sin(a) + 70), (300 + 150 * math.cos(a), 330 + 140 * math.sin(a) + 30), (300, 330)])]), '000000')
        o = tubes(A, 12 + k, [c[2]] + [c[4 - k * 3]] * 6); a = blur((o[0].max(-1) > .5).astype(np.float32), 1.2); P.append(Piece((o[0], a, o[2]), (x, y), d_, sway(.04, 1, ph)))
    for k, (x, y, d_, col) in enumerate([(170, 330, .6, c[2]), (930, 300, .6, c[1])]):                                # a bolt and a star
        A = Art(400, 480); A.poly([(230, 30), (90, 260), (190, 260), (150, 450), (320, 200), (215, 200), (290, 30)] if k == 0 else star(200, 240, 190), '000000'); o = tubes(A, 15 + k, [col]); a = blur((o[0].max(-1) > .5).astype(np.float32), 1.2); P.append(Piece((o[0], a, o[2]), (x, y), d_, lambda t, b, k=k: (0, 0, .12 * math.sin(b * math.pi / 2 + k), 1 + .12 * math.exp(-((b + k) % 2) * 3))))
    return P


# ---------------------------------------------------------------- wood: a red sun, and the sea getting up
def wood(r, pal):
    pap, sun, s1, sea, sea2, foam, mt = {0: ('f1e4c6', 'd8402c', '9cc3c4', '2b4a80', '4f83ab', 'fbf3df', '5b6f8f'), 1: ('f6dcb8', 'e8642c', 'e79a78', '1f5a5a', '4d9a8a', 'fff6e2', '7a4a5f'), 2: ('dfe6da', 'f0b03a', '6f9fc0', '27325f', '6a5fa0', 'fdf5ea', '3f5a7a')}[pal]
    kw = dict(paper_=tuple(rgb(pap)), line=4.2); A = back(pap); A.poly([(-M, -M), (W + M, -M), (W + M, 520), (-M, 520)], s1, pap, g=(0, -80, 0, 500), new=False); A.poly([(-M, 700), (W + M, 700), (W + M, 1300), (-M, 1300)], pap, 'f0b48a', g=(0, 760, 0, 1150), new=False); f = A.frame(2); f.kind = np.where(f.kind > 0, 1, 0).astype(np.uint8); P = [Piece(S.wood(f, **kw), BACK, .15)]
    A = Art(760, 760); A.ell(380, 380, 350, None, sun, to='a8242a' if pal == 0 else None, g=(0, 300, 0, 760)); P.append(Piece(S.wood(A.frame(3), **kw), (540, 640), .2, lambda t, b: (0, -26 * math.sin(b * math.pi / 16) ** 2, 0, 1 + .03 * math.exp(-(b % 1) * 4))))
    A = Art(W + 2 * M, 620, None, M, -760); A.poly(np.vstack([curve([(560, 1250), (760, 1040), (880, 850), (960, 846), (1070, 1020), (1290, 1250)])]), mt); A.poly([(845, 905), (880, 850), (960, 846), (1003, 905), (960, 890), (925, 930), (890, 888)], foam); P.append(Piece(S.wood(A.frame(4), **kw), (540, 1070), .3))
    for k in range(3):                                                           # clouds as long bars
        A = Art(620, 150); y = 0; A.poly(np.vstack([curve([(40, 90), (90, 40), (330, 34), (400, 60), (560, 62), (590, 90), (540, 112), (100, 116)])]), foam if k % 2 else 'f6d8b8'); P.append(Piece(S.wood(A.frame(5 + k), **kw), (0, 0), .35, lambda t, b, k=k: (-400 + 1900 * ((b / 32 + k * .33) % 1), 190 + 150 * k, 0, 1 - .15 * k)))
    for k, (y, d, c1, c2, sp, amp, ph) in enumerate([(1120, .6, sea2, sea, 1, 60, 0), (1330, .8, sea, sea2, -1, 90, 2), (1660, 1.6, sea2, sea, 1, 120, 4)]):
        w_ = 2000; n = 3 if k == 2 else 4; A = Art(w_, 760); X = np.linspace(0, w_, 240); u = (X / w_ * n) % 1; crest = np.where(u < .62, ss(0, .62, u), 1 - ss(.62, 1., u)); Y = 330 - 210 * crest + 16 * np.sin(X * .02); line = np.stack([X + 60 * crest ** 3 * sp, Y], 1); A.poly(ground(line, 780), c1, c2, g=(0, 120, 0, 620))
        for q in range(1, 5): A.tape([(x, y_ + 44 * q + 18 * math.sin(x * .01 + q)) for x, y_ in line[::8]], [10 + 2 * q], c2 if q % 2 else foam)
        for i in range(n):                                                       # foam: fingers along each crest
            cx = (i + .62) * w_ / n
            for j in range(9): x = cx - 150 + 34 * j; yy_ = float(np.interp(x, line[:, 0], line[:, 1])) if sp > 0 else float(np.interp(x, np.sort(line[:, 0]), line[np.argsort(line[:, 0]), 1])); A.ell(x, yy_ + 4, 25 + 7 * (j % 3), 21 + 5 * (j % 2), foam); j % 2 == 0 and A.ell(x + 14 * sp, yy_ - 40 - 9 * (j % 3), 9 + 2 * (j % 3), None, foam)
        P.append(Piece(S.wood(A.frame(10 + k), **kw), (540, y + 260), d, lambda t, b, sp=sp, amp=amp, ph=ph: (sp * (250 * math.sin(b * math.pi / 8 + ph)), amp * math.sin(b * math.pi / 2 + ph) * .55, .035 * math.sin(b * math.pi / 2 + ph), 1.)))
    for k in range(3):                                                           # cranes
        A = Art(420, 300); A.poly(leaf(120, 160, 180, 26, -.06), foam); A.tape([(290, 148), (340, 120), (392, 124)], [16, 9, 6], foam); A.poly([(388, 116), (418, 126), (388, 131)], '1d2338'); A.ell(384, 119, 8, None, sun); A.poly(leaf(215, 150, 170, 38, -1.9), foam); A.poly(leaf(200, 152, 150, 30, -2.4), '1d2338'); A.poly(leaf(225, 150, 150, 30, -1.2), foam); A.tape([(130, 164), (20, 176)], 7, '1d2338'); P.append(Piece(S.wood(A.frame(14 + k), **dict(kw, line=3.)), (0, 0), .7, lambda t, b, k=k: (-250 + 1600 * ((b / 16 + k * .30) % 1), 250 + 130 * k + 40 * math.sin(b * math.pi / 2 + k), .10 * math.sin(b * math.pi / 2 + k), 1.05 - .2 * k)))
    A = Art(820, 460); A.tape([(0, 90), (330, 170), (620, 130), (800, 210)], [54, 36, 22, 8], '5a3a2c')
    for i, (x, y) in enumerate([(180, 90), (330, 120), (470, 90), (620, 90), (730, 170), (420, 220), (590, 200)]): t = np.linspace(math.pi, TAU, 16); A.poly(np.vstack([np.stack([x + 98 * np.cos(t), y + 52 * np.sin(t)], 1), [(x + 80, y + 18), (x - 80, y + 18)]]), '35594b' if i % 2 else '5f8a5c')
    P.append(Piece(S.wood(A.frame(18), **kw), (130, 180), 1.5, sway(.04, 1, 1, 10))); return P


# ---------------------------------------------------------------- the room it was filmed in: a cream wall, a wooden floor
def room(r, pal):
    h, w = H + 2 * M, W + 2 * M; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); g = 1.02 - .16 * np.clip((xx - 300) / w, 0, 1) - .12 * np.clip((yy - 700) / 1300, 0, 1) + .012 * (noise(h, w, 260, 3) - .5) + .012 * (noise(h, w, 2, 4) - .5); im = np.array([.905, .885, .840], np.float32) * g[..., None]; y0 = 1905 + M
    im = np.where((yy > y0)[..., None], np.array([.50, .34, .20]) * (.8 + .3 * noise(h, w, 6, 5, 40))[..., None], im); im = np.where(((yy > y0 - 74) & (yy <= y0))[..., None], np.array([.95, .94, .91]) * (1 - .25 * (np.abs(yy - y0 + 70) < 4))[..., None], im); return [Piece((im.astype(np.float32), np.ones((h, w), np.float32)), BACK, .75)]


BUILD = dict(oil=oil, thread=thread, glass=glass, clay=clay, paper=paper, neon=neon, wood=wood, real=room)
