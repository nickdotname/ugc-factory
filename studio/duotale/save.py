"""retro.vibes.arcade: "you paused this game in 2003." The two of them have been stuck mid-jump ever since. x Won't Be the Same Again"""
import json, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from kit import *
import duo
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 30; W0, H0, SPP, FLAT = 432, 768, 6, False
SONG, S_IN = 'wont-be-the-same-again', 41.351; BAR = 4 * 60 / 140; DROP = 9.2; END = DROP + 8 * BAR; N = round(END * FPS); B = [DROP + k * BAR for k in range(9)]
SKY, SKYT = rgb('#8fd3ff'), rgb('#3f8df0'); G1, G2, DIRT, DIRT2 = rgb('#57c23a'), rgb('#3fa52e'), rgb('#c9803f'), rgb('#9c5a2c'); GOLD = rgb('#ffc21a'); PI = np.pi


def island(c, r, h=1.6, n=40, seed=0):
    a = np.linspace(0, 2 * PI, n, endpoint=False); rr = np.array([0, .35, .7, .93, 1.0, .97, .72, .35, .02]) * r; zz = np.array([0, 0, 0, 0, -.05, -.22, -.55 * h, -.85 * h, -h]); wob = 1 + .06 * np.sin(3 * a + seed) + .04 * np.sin(7 * a + 2 * seed)
    X = np.stack([rr[:, None] * np.cos(a) * wob, rr[:, None] * np.sin(a) * wob, np.broadcast_to(zz[:, None], (9, n))], -1).reshape(-1, 3); chk = (np.floor((X[:, 0] + 50) / .9) + np.floor((X[:, 1] + 50) / .9)) % 2; C = np.where((np.arange(9 * n) // n < 5)[:, None], np.where(chk[:, None] > 0, G1, G2), np.where((np.arange(9 * n) % 3 == 0)[:, None], DIRT, DIRT2)); return Mesh(X + np.asarray(c, float), grid_faces(9, n, True)[:, ::-1], C, S=.9)


def field(s=26, y0=-14, y1=60):
    x = np.arange(-s, s + .1, .5); y = np.arange(y0, y1 + .1, .5); X, Y = np.meshgrid(x, y, indexing='ij'); d = np.hypot(X, Y); Z = 1.1 * np.sin(.23 * X + 1) * np.sin(.19 * Y) * sm(6, 16, np.abs(X)) + 2.6 * sm(9, 24, np.abs(X)); chk = (np.floor((X + 50) / 1.) + np.floor((Y + 50) / 1.)) % 2; C = np.where(chk[..., None] > 0, G1, G2); path = np.abs(X - .8 * np.sin(.25 * Y)) < 1.25; C = np.where(path[..., None], np.where(chk[..., None] > 0, rgb('#e8b565'), rgb('#d79c4c')), C); return Mesh(np.stack([X, Y, Z], -1).reshape(-1, 3), grid_faces(len(x), len(y)), C.reshape(-1, 3), S=.9)


def tree(c, k=1., s=0):
    o = [tube(spline([(0, 0, -.2), (.05, 0, .8), (.0, .05, 1.7)], 8), .17, DIRT2, 8, .9)]; cols = [rgb('#2f9a34'), rgb('#4fc13f'), rgb('#86dd4a')]
    for i, z in enumerate((1.6, 2.3, 2.95)): r = 1.05 - .27 * i; o.append(tube([(0, 0, z), (0, 0, z + .35), (0, 0, z + 1.05)], [r, r * .72, .03], cols[i], 9, .9))
    return join(o).at(rot('z', s), c, k)


def coin(c, t, k=1.):
    a = np.linspace(0, 2 * PI, 20); o = [tube([(0, -.05, 0), (0, .05, 0)], .30, GOLD, 18, .25, up=(0, 0, 1), E=.12), tube([(0, -.07, 0), (0, .07, 0)], .19, rgb('#ffe88a'), 14, .25, E=.7)]; return join(o).at(rot('z', 3.4 * t + c[0]), c, k)


def cloud(c, k): return join([ball((x, 0, z), r, rgb('#eaf2ff') * .8, 14, .95, .12) for x, z, r in ((-1.1, 0, .7), (0, .25, 1.0), (1.05, .05, .75), (.4, -.15, .8))]).at(None, c, k)


def castle(c, k=1.):
    o = []; ST, ST2, RF = rgb('#e2c59f'), rgb('#d8b894'), rgb('#e0486a')
    for x, y, h, r in ((0, 0, 7, 1.7), (-3, .4, 4.6, 1.1), (3, .4, 4.6, 1.1), (-1.7, 1.4, 6, .9), (1.7, 1.4, 6, .9)): o += [tube([(x, y, 0), (x, y, h)], r, ST, 14, .9), tube([(x, y, h), (x, y, h + .3)], r * 1.12, ST2, 14, .9), tube([(x, y, h + .3), (x, y, h + .3 + 2.2 * r)], [r * 1.05, .02], RF, 14, .8), ball((x, y - r * .97, h * .62), (.25, .1, .42), rgb('#ffd86a'), 8, .5, .9)]
    o.append(box((0, .2, 1.6), (3.2, .5, 1.6), ST, .9)); return join(o).at(None, c, k)


def rainbow(P, w=1.3):
    P = np.asarray(P, float); T, S_, U = frames(P); cols = [rgb(h) for h in ('#ff4a4a', '#ff9a2a', '#ffe03a', '#4adf5a', '#3fa0ff', '#9a5aff')]; o = []
    for i, c in enumerate(cols): a, b = (i / 6 - .5) * 2 * w, ((i + 1) / 6 - .5) * 2 * w; V = np.stack([P + S_ * a, P + S_ * b], 1).reshape(-1, 3); o.append(Mesh(np.concatenate([V, V - [0, 0, .08]]), np.concatenate([grid_faces(len(P), 2), grid_faces(len(P), 2)[:, ::-1] + 2 * len(P)]), c * .85, S=.4, E=.12))
    return join(o)


def weeds(c, n=46, seed=1, h=.62):
    r = np.random.default_rng(seed); o = []
    for i in range(n): a = r.uniform(0, 6.28); d = r.uniform(.05, .55) ** .8; x, y = c[0] + d * np.cos(a), c[1] + d * np.sin(a); q = h * r.uniform(.5, 1.15); b = r.uniform(-.2, .2, 2); o.append(tube([(x, y, -.02), (x + b[0] * .4, y + b[1] * .4, q * .6), (x + b[0], y + b[1], q)], [.022, .016, .003], rgb('#7f9a55') * r.uniform(.7, 1.2), 5, .95))
    return join(o)


class Film:
    def __init__(s):
        s.r, s.b = duo.two(); r = np.random.default_rng(2); tr = [tree((x * (1 if i % 2 else -1), y, 0), r.uniform(.8, 1.3), r.uniform(0, 6)) for i, (x, y) in enumerate(zip(r.uniform(3.2, 7.5, 34), np.linspace(-9, 46, 34)))]
        s.land = join([field(), *tr, castle((0, 40, 0), 1.7), cloud((-8, 30, 13), 1.6), cloud((7, 36, 15), 1.9), cloud((-2, 44, 20), 2.2), cloud((12, 22, 11), 1.3)]); s.weed = join([weeds((-.52, 0), 40, 1), weeds((.52, .1), 70, 2), weeds((0, -.6), 30, 5, .4)])
        s.isl = join([island((0, 0, 0), 2.2, 2.2, seed=1), island((4.6, .4, .7), 1.5, 1.6, seed=2), island((8.8, -.3, 1.5), 1.9, 2.0, seed=3), island((13.4, .3, 2.3), 1.6, 1.8, seed=4), tree((-.9, .9, 0), .55), tree((9.6, .9, 1.5), .6), cloud((2, 9, 3), 1.2), cloud((9, 11, 6), 1.6), cloud((15, 10, 1), 1.4), cloud((6, 12, -3), 1.8), castle((14, 26, -4), 1.5)])
        s.far = join([island((0, 0, 0), 9, 5, 60, 3), *[tree((6.2 * np.cos(a), 6.2 * np.sin(a), 0), .9, a) for a in np.linspace(0, 6.28, 11)[:-1]], castle((0, 2, 0), .62), *[cloud((q * np.cos(a), q * np.sin(a), z), 1.1) for a, q, z in ((.4, 7, 5), (2.2, 8, 7), (3.7, 7, 9), (5.2, 8, 6), (1.3, 9, 12))]]); s.top = join([tube([(0, 0, -1.2), (0, 0, 0)], [3.4, 3.4], rgb('#d8b894'), 40, .9), *[box((3.2 * np.cos(a), 3.2 * np.sin(a), .2), (.28, .28, .3), rgb('#f1dcc0'), .9) for a in np.linspace(0, 6.28, 17)[:-1]], cloud((-6, 9, 1), 1.6), cloud((6, 11, 4), 1.9), cloud((0, 13, 7), 2.2)])
        X = np.linspace(-14, 60, 150); s.road = lambda y: np.array([2.2 * np.sin(.17 * y), y, 1.1 * np.sin(.23 * y) + .02 * y]); s.rain = join([rainbow([s.road(y) for y in X]), *[cloud((x, y, z), 1.3) for x, y, z in ((-6, 4, -1), (6, 10, 1), (-7, 18, 3), (7, 26, 0), (-5, 34, 4), (5, 42, 6), (-8, 50, 2))], castle((0, 66, -2), 2.)])
        s.cliff = join([island((0, 1.2, 0), 2.6, 3, seed=6), tree((-1.7, 1.6, 0), .8), island((-7, 16, -3), 3, 3, seed=7), island((8, 20, -1), 2.6, 3, seed=8), cloud((-9, 26, 4), 2), cloud((9, 28, 6), 2.2)])
        s.shots = [(0, s.wide), (2.5, s.red), (4.5, s.blue), (6.5, s.menu), (B[0], s.land_), (B[1], s.run), (B[2], s.hop), (B[3], s.up), (B[4], s.dance), (B[5], s.sing), (B[6], s.slide), (B[7], s.sit)]; s.shots = [(a, n, f) for (a, f), n in zip(s.shots, [q[0] for q in s.shots[1:]] + [END])]
    def of(s, t): return next(x for x in reversed(s.shots) if t >= x[0] - 1e-6)
    SUN = [('sun', 'SUN', (3, -5, 7), 2.3, (1, .93, .78), .05, (0, 0, 0))]
    @staticmethod
    def grey(m, k=1., keep=.12):
        g = (m.C @ [.3, .59, .11])[:, None] * np.array([.78, .86, .92]); m.C = mix(m.C, mix(g, m.C, keep), k if np.ndim(k) == 0 else k[:, None]); m.E = m.E * (1 - .85 * k); return m
    # stuck: Red in the middle of a jump for a coin, Blue in the middle of a step
    def stuck(s, look=0., wide=.0, shake=0., t=0):
        R = s.r.pose(at=(-.52, 0, .80), yaw=.25, head=(-.10 + .0 * look + shake, -.12, .05), lean=.1, hands=((.36, -.05, 1.75), (-.42, .1, .95)), grip=('open', 'open'), legs=((.12, -.25, .28), (-.14, .28, .12)), face=dict(lid=.72 + .25 * wide, brow=.2 + .5 * wide, smile=.35 - .5 * wide, jaw=.25, gaze=(-.42 * look, -.10 - .10 * look), sad=.4 + .6 * wide))
        Q = s.b.pose(at=(.52, .1, 0), yaw=-.25, head=(.12 - shake, 0, -.04), lean=.25, hands=((.34, -.32, 1.0), (-.34, .22, .92)), walk=.55, face=dict(lid=.70 + .28 * wide, brow=.1 + .6 * wide, smile=.15 - .4 * wide, jaw=0, gaze=(.40 * look, -.06), sad=.5 + .5 * wide)); return R, Q
    COIN = (.10, -.12, 3.02)
    def old(s, *m): return [s.grey(q) for q in m]
    def wide(s, t, u): R, Q = s.stuck(0); return s.old(join([s.land, s.weed]), R, Q, coin(s.COIN, 0)), ((.0, -5.6 + .25 * u, 1.75), (0, 0, 1.62), 41), [('sun', 'SUN', (3, -5, 7), 1.5, (.9, .95, 1), .3, (0, 0, 0))], ((.42, .50, .58), .72)
    def red(s, t, u): n = float(sm(.22, .42, u)); R, Q = s.stuck(n); return s.old(join([s.land, s.weed]), R, Q, coin(s.COIN, 0)), ((-.38, -2.3 + .05 * u, 2.20), (-.46, 0, 2.20), 36), [('sun', 'SUN', (3, -5, 7), 1.5, (.9, .95, 1), .3, (0, 0, 0))], ((.42, .50, .58), .72)
    def blue(s, t, u): n = float(sm(.05, .2, u) - .9 * sm(.55, .7, u)); R, Q = s.stuck(n); return s.old(join([s.land, s.weed]), R, Q, coin(s.COIN, 0)), ((.58, -2.2 + .05 * u, 1.45), (.50, 0, 1.45), 38), [('sun', 'SUN', (3, -5, 7), 1.5, (.9, .95, 1), .3, (0, 0, 0))], ((.42, .50, .58), .72)
    def menu(s, t, u): q = t - 6.5; f = float(sm(.6, .8, q) - .6 * sm(1.9, 2.1, q)); R, Q = s.stuck(1., f, .10 * np.sin(26 * q) * f); return s.old(join([s.land, s.weed]), R, Q, coin(s.COIN, 0)), ((0, -5.0, 1.75), (0, 0, 1.62), 41), [('sun', 'SUN', (3, -5, 7), 1.5, (.9, .95, 1), .3, (0, 0, 0))], ((.42, .50, .58), .72)
    def hop_(s, t, x, y, ph, who, k=.55, **a):
        z = k * abs(np.sin(PI * (t - DROP) / (BAR / 4) + ph)); return who.pose(at=(x, y, z), **{**dict(hands=((.42, -.10, 1.72 + .1 * np.sin(9 * t)), (-.42, -.10, 1.72 - .1 * np.sin(9 * t))), grip=('open', 'open'), face=dict(lid=.6, smile=1., jaw=.75, brow=.7, sad=.2), legs=((.13, -.05, .07 + .12 * z), (-.13, .05, .07 + .12 * z))), **a})
    def land_(s, t, u):
        q = t - DROP; wv = q * 26; got = q > .10; z = max(0, .80 + 1.6 * q - 7 * q * q); L = join([s.land]); d = np.hypot(L.V[:, 0], L.V[:, 1]); s.grey(L, 1 - sm(wv, wv - 3, d)); L.E = L.E + .35 * np.exp(-((d - wv) / 1.2) ** 2)
        if z > 0: R = s.r.pose(at=(-.52, 0, z), yaw=.15, hands=((.36, -.05, 1.8), (-.42, .1, 1.0)), grip=('hold', 'open'), face=dict(lid=.95, smile=1, jaw=.9, brow=1), legs=((.12, -.25, .28), (-.14, .28, .12)))
        else: R = s.hop_(t, -.50, 0, 0, s.r, yaw=.15)
        o = [L, R, s.hop_(t, .55, .1, .6, s.b, yaw=-.15)]; r = np.random.default_rng(3); W = s.weed.V.copy(); o += [Mesh(W * (1, 1, 0) + [0, 0, .02] + W * (0, 0, max(0, 1 - 4 * q)), s.weed.F, s.weed.C)] if q < .25 else []
        for i in range(26): a = r.uniform(0, 6.28); v = r.uniform(1.5, 4.5); p = np.array([-.3 + v * q * np.cos(a), -.2 + .6 * v * q * np.sin(a), 2.6 + r.uniform(1, 5) * q - 5 * q * q]); o.append(coin(p, t + i, .45)) if p[2] > .1 else None
        return o, ((.0, -5.9 + .5 * np.exp(-6 * q), 1.7), (0, 0, 1.5), 41 + 6 * np.exp(-5 * q)), s.SUN, (SKYT, .72)
    def runner(s, who, t, x, y, z=0, ph=0, **a):
        w = 2 * PI * 2.33 * t + ph; k = np.sin(w); return who.pose(at=(x, y, z + .05 * abs(np.cos(w))), **{**dict(walk=w, stride=1.25, lean=.55, bob=.02, hands=((.30, -.30 * k - .12, 1.02 + .10 * k), (-.30, .30 * k - .12, 1.02 - .10 * k)), grip=('hold', 'hold'), face=dict(lid=.7, smile=1, jaw=.45 + .3 * np.sin(6 * t + ph), brow=.5, sad=.2)), **a})
    def run(s, t, u):
        q = t - B[1]; y = 26 - 8.2 * q; px = lambda y: .8 * np.sin(.25 * y); o = [s.land, s.runner(s.r, t, px(y) - .55, y), s.runner(s.b, t, px(y + .5) + .55, y + .5, ph=1.3)] + [coin((px(v) + sg * 1.15, v, .95), 0 * t + .3, .8) for v in np.arange(6, y + 9, 2.4) for sg in (-1, 1) if v > y - 1.3]; return o, ((px(y - 3.2) + .3 * np.sin(2 * t), y - 3.3, .75 + .25 * u), (px(y), y, 1.25), 50), s.SUN, (SKYT, .72)
    def hop(s, t, u):
        X = np.array([0, 4.6, 8.8, 13.4]); Z = np.array([0, .7, 1.5, 2.3]); g = lambda v: (float(np.interp(v, range(4), X)), float(np.interp(v, range(4), Z) + 1.5 * np.sin(PI * (v % 1)) * (v < 3))); o = [s.isl]; w = u * 2.75
        for who, d, y in ((s.r, 0, -.35), (s.b, -.38, .35)): v = max(0, w + d); x, z = g(v); air = np.sin(PI * (v % 1)); o.append(who.pose(at=(x, y, z), yaw=PI / 2, lean=.3, hands=((.40, -.25, 1.25 + .5 * air), (-.40, -.05, 1.25 + .4 * air)), grip=('open', 'open'), legs=((.11, -.42 * air, .07 + .22 * air), (-.11, .40 * air, .07 + .10 * air)), face=dict(lid=.7, smile=1, jaw=.6 * air, brow=.5)))
        for i in range(3):
            for k in np.linspace(.22, .78, 5): c = i + k; x, z = g(c); (o.append(coin((x, 0, z + 1.1), t, .85)) if c > w + .1 else None)
        x, z = g(max(0, w - .15)); return o, ((x + .6, -7.4, z * .6 + 1.9), (x + .5, 0, z * .7 + 1.0), 44), s.SUN, (SKYT, .72)
    def up(s, t, u):
        q = t - B[3]; z = 3 + 9.5 * q; o = [s.far]; a = 1.5 * q
        for who, ph in ((s.r, 0), (s.b, PI)): x, y = .75 * np.cos(a + ph), .75 * np.sin(a + ph); m = who.pose(yaw=-a * .4 + ph * .12, head=(0, -.55, 0), hands=((.34, -.10, 1.85), (-.34, -.10, 1.85)), grip=('open', 'open'), legs=((.16, .1 + .1 * np.sin(9 * t), .06), (-.16, .1 - .1 * np.sin(9 * t), .06)), face=dict(lid=.85, smile=1, jaw=.8, brow=.8, gaze=(0, .2))); o.append(m.at(None, (x, y, z)))
        for zz in np.arange(6, 26, 3.0): r = 2.0 + .1 * np.sin(5 * t + zz); th = np.linspace(0, 2 * PI, 40); o.append(tube(np.stack([r * np.cos(th), r * np.sin(th), zz + 0 * th], 1), .13, GOLD, 8, .25, E=.2, caps=False))
        return o, ((.5, -1.7, z + 5.2), (0, .15, z + .9), 62), [('sun', 'SUN', (3, -5, 9), 2.2, (1, .93, .78), .05, (0, 0, 0))], (SKYT, .75)
    def dance(s, t, u):
        w = 2 * PI * (t - B[4]) / (BAR / 2); k = np.sin(w); o = [s.top]; cols = None
        for i, (x, y) in enumerate(((-.62, 0), (.62, 0), (-1.75, 1.2), (1.75, 1.2), (-.60, 1.7), (.60, 1.7))):
            who = (s.r, s.b)[i % 2]; m = who.pose(at=(x + .16 * k, y, .10 * abs(np.cos(w))), yaw=.25 * k, lean=.1, head=(.2 * k, 0, .22 * k), hands=((.46, -.25, 1.25 + .5 * max(0, k)), (-.46, -.25, 1.25 + .5 * max(0, -k))), grip=('point', 'point'), legs=((.17 + .05 * k, 0, .07 + .10 * max(0, k)), (-.17 + .05 * k, 0, .07 + .10 * max(0, -k))), face=dict(lid=.6, smile=1, jaw=.4 + .4 * abs(k), brow=.4)); m.C = m.C * (1 if i < 2 else .85); o.append(m)
        r = np.random.default_rng(9)
        for j in range(4):
            c = np.array([(-2.6, 7, 5.4), (2.4, 8, 6.4), (-.6, 9, 7.4), (3.4, 9, 4.2)][j]); a = max(0, t - B[4] - j * BAR / 4); col = [rgb(h) for h in ('#ff5a7a', '#ffd24a', '#5affc0', '#7ab0ff')][j]
            if a > 0: o += [ball(c + 2.4 * (1 - np.exp(-3 * a)) * d - [0, 0, .5 * a * a], .085 * max(.1, 1 - a / 1.6), col, 6, .5, 2.5) for d in unit(r.normal(size=(30, 3)))]
        return o, ((0, -5.4 + .3 * u, 1.35), (0, .4, 1.7), 44), [('sun', 'SUN', (-3, -5, 4), 2.2, (1, .72, .5), .05, (0, 0, 0))], (rgb('#5a3ab8'), .7)
    def sing(s, t, u):
        q = t - B[5]; j = .5 + .5 * np.sin(2 * PI * 4.67 * q); o = [s.r.pose(at=(-.27, 0, 0), yaw=.25, head=(.05, -.05 * j, .14 * np.sin(7.3 * q)), hands=((.60, .1, 1.22), (-.62, -.2, 1.35)), grip=('hold', 'open'), face=dict(lid=.45, smile=.8, jaw=.35 + .6 * j, brow=.6, sad=.9)), s.b.pose(at=(.29, .05, 0), yaw=-.25, head=(-.05, -.05 * j, .14 * np.sin(7.3 * q + .6)), hands=((.62, -.2, 1.35), (-.62, -.1, 1.28)), grip=('hold', 'open'), face=dict(lid=.35, smile=.8, jaw=.30 + .6 * (1 - .6 * j), brow=.7, sad=.9)), s.top]; return o, ((.25 * np.sin(1.2 * q), -2.75 + .25 * u, 1.45), (.02, 0, 1.56), 42), [('sun', 'SUN', (-3, -5, 4), 1.9, (1, .75, .5), .05, (0, 0, 0))], (rgb('#d85a92'), .62), .10 * np.sin(3.66 * q)
    def slide(s, t, u):
        y = 2 + 11 * (t - B[6]); o = [s.rain]; T = lambda v: s.road(v)
        for who, x, d in ((s.r, -.5, 0), (s.b, .5, .9)): p = T(y + d); m = who.pose(sit=.25, lean=.25, yaw=0, hands=((.62, -.05, 1.25 + .2 * np.sin(6 * t)), (-.62, -.05, 1.25 - .2 * np.sin(6 * t))), grip=('open', 'open'), legs=((.20, -.26, .07), (-.20, .24, .07)), head=(.15 * np.sin(4 * t), 0, .2 * np.sin(3 * t)), face=dict(lid=.7, smile=1, jaw=.6, brow=.6)); o.append(m.at(rot('y', .16 * np.sin(3 * t + d)), p + [x, 0, .03]))
        r = np.random.default_rng(1); o += [ball(np.array([r.uniform(-7, 7), y + r.uniform(-2, 40), r.uniform(-3, 12)]), .06, (1, 1, 1), 6, .5, 3.) for _ in range(90)]; e = T(y - 3.6); c = T(y + .3); return o, ((e[0] + .5, e[1], e[2] + 1.0), (c[0], c[1], c[2] + 1.15), 58), [('sun', 'SUN', (-2, -5, 5), 2.4, (1, .8, 1), .05, (0, 0, 0))], (rgb('#3a2a8a'), 1.0)
    def sit(s, t, u):
        q = min(t, END - .75) - B[7]; n = float(sm(.25, .5, q)); v = np.sin(16 * q) * n; o = [s.cliff, s.r.pose(at=(-.45, -.55, .02), yaw=PI, sit=1., bob=-.36, head=(-1.7 * n, 0, 0), hands=((.34, .05, .42), (-.62, .05 + .1 * v, 1.25 * n + .3)), grip=('rest', 'open'), legs=((.12, -.62, .02), (-.12, -.62, .02)), face=dict(lid=.6, smile=1, jaw=.3 * n, brow=.4)), s.b.pose(at=(.45, -.50, .02), yaw=PI, sit=1., bob=-.36, head=(.10, -.1, .06), hands=((.34, .05, .42), (-.34, .05, .42)), legs=((.12, -.62, .02), (-.12, -.62, .02)), face=dict(lid=.6, smile=.6))]
        o.append(ball((0, 40, 5.5), 4.2, rgb('#ffd05a'), 40, .5, 1.25)); m = s.grey(join(o)) if t > END - .75 else join(o); return [m], ((0, -4.4 + .15 * q, 1.35), (0, 0, 1.15), 40), [('sun', 'SUN', (0, 9, 2.2), 2.6, (1, .62, .35), .1, (0, 0, 0)), ('sun2', 'SUN', (1, -6, 4), .8, (.8, .6, 1), .1, (0, 0, 0))], ((rgb('#ff9a6a') if t < END - .75 else np.array((.40, .43, .48))), .75)
    def at(s, t):
        a, n, f = s.of(t); x = f(t, (t - a) / (n - a)); m = join(x[0]); e = np.array(x[1][0]); d = np.linalg.norm(m.V - e, axis=1); fc = np.array(x[3][0]) * min(1, x[3][1]); k = (.80 * sm(16, 60, d))[:, None] * (m.E < 1.2)[:, None]; m.C = mix(m.C, fc, k); m.E = np.maximum(m.E, k[:, 0] * .55); return m, x[1], x[2], x[3], (x[4] if len(x) > 4 else 0.)

    # ---- what the machine writes over it
    F = {}
    @classmethod
    def font(c, px, it=True):
        if (px, it) not in c.F: f = ImageFont.truetype('/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat%s[wght].ttf' % ('-Italic' if it else ''), px); f.set_variation_by_axes([900 if it else 800]); c.F[px, it] = f
        return c.F[px, it]
    def words(s):
        if not hasattr(s, 'W'):
            with open(os.path.join(HERE, '..', 'songs', SONG, 'lines.json')) as f: L = json.load(f)
            import re; w = [(re.sub('(?i)shit', 'S***', re.sub('(?i)fuck', 'F***', a)).strip(',.').upper(), DROP + b - S_IN) for _, l in L for a, b in l]; w = [x for x in w if DROP + .3 < x[1] < END - .85]; s.W = []; c = []
            for i, x in enumerate(w):                               # by twos and threes, broken where he breathes
                if c and (len(c) == 3 or x[1] - c[-1][1] > .55 or sum(len(q[0]) for q in c) + len(x[0]) > 13): s.W.append(c); c = []
                c.append(x)
            s.W.append(c)
        return s.W
    def over(s, im, t):
        im = Image.fromarray(im); d = ImageDraw.Draw(im); f = s.font; big = lambda y, w, px, a, b, k=1., sw=None: s.title(im, w, y, px, a, b, k, sw); PA = t < DROP or t > END - .75
        if PA:
            q = t if t < DROP else t - (END - .75); y0 = 330; big(y0, 'PAUSED', 128, (255, 255, 255), (150, 190, 230))
            if t < DROP:
                sel = 1 if 6.95 < t < 8.35 else 0; press = t > DROP - .16
                for i, w in enumerate(('RESUME', 'QUIT')):
                    y = y0 + 128 + i * 74; on = i == sel; big(y, w, 58 + (6 if on and press else 0), (255, 226, 90) if on else (150, 160, 176), (255, 150, 30) if on else (110, 120, 140))
                    if on: x = 540 - f(58).getlength(w) / 2 - 58 + 5 * np.sin(8 * t); d.polygon([(x, y - 20), (x + 32, y), (x, y + 20)], fill=(255, 226, 90), outline=(20, 16, 40))
            txt = 'you paused this game in 2003' if t < 2.5 else None
            if txt: d.text((510, 1270), txt, font=f(54, False), fill=(255, 255, 255), anchor='mm', stroke_width=7, stroke_fill=(10, 12, 24)); d.text((510, 1340), 'time paused: 23 years', font=f(38, False), fill=(190, 214, 240), anchor='mm', stroke_width=6, stroke_fill=(10, 12, 24))
            for a, b, p, w, c in ((2.75, 4.45, 'P1', 'is he back?', (232, 52, 62)), (4.7, 6.45, 'P2', 'he said five minutes.', (48, 110, 240)), (7.15, 8.5, 'P1', 'no no no no no', (232, 52, 62)), (END - .55, END + 1, 'P2', 'again??', (48, 110, 240))):
                if a <= t < b:
                    n = int((t - a) * 30) + 1; d.rounded_rectangle((90, 1200, 930, 1400), 26, fill=(16, 20, 44), outline=(236, 240, 250), width=7); d.rounded_rectangle((120, 1160, 262, 1236), 18, fill=c, outline=(236, 240, 250), width=6); d.text((191, 1198), p, font=f(44, False), fill=(255, 255, 255), anchor='mm'); d.text((134, 1318), w[:n], font=f(60, False), fill=(255, 255, 255), anchor='lm')
        else:
            for c in s.words():
                nx = min([w[0][1] for w in s.W if w[0][1] > c[0][1]] + [c[-1][1] + 1.0]); e = min(nx - .02, c[-1][1] + 1.0)
                if c[0][1] - .02 <= t < e:
                    shown = [w for w, b in c if b <= t + .03]; q = t - c[len(shown) - 1][1] if shown else 0; tx = ' '.join(shown); px = min(118, int(118 * 860 / max(1, f(118).getlength(' '.join(w for w, _ in c))))); big(345, tx, px, (255, 240, 120), (255, 120, 20), 1 + .14 * np.exp(-q * 16))
        big(1478, "Won't Be the Same Again · Close Quarters", 30, (255, 255, 255), (220, 230, 245), 1, 5)
        return np.array(im)
    def title(s, im, w, y, px, a, b, k=1., sw=None):
        """A game's lettering: fill from a to b, a dark edge, a white one."""
        if not w: return
        f = s.font(int(px * k)); L = int(f.getlength(w)) + 60; h = int(px * 1.7); sw = max(5, px // 11) if sw is None else sw; m = Image.new('L', (L, h)); ImageDraw.Draw(m).text((L / 2, h / 2), w, font=f, fill=255, anchor='mm'); o = Image.new('L', (L, h)); ImageDraw.Draw(o).text((L / 2, h / 2), w, font=f, fill=255, anchor='mm', stroke_width=sw)
        g = np.linspace(0, 1, h)[:, None, None]; g = np.clip((g - .25) / .5, 0, 1); G = Image.fromarray((np.broadcast_to(np.array(a) * (1 - g) + np.array(b) * g, (h, L, 3))).astype(np.uint8)); x, y = int(510 - L / 2), int(y - h / 2); im.paste((18, 14, 40), (x, y + max(2, px // 22)), o); im.paste((18, 14, 40), (x, y), o); im.paste(G, (x, y), m)


# the sound before the song: a paused game. What makes each noise is in soundtrack.py
SOUNDS = [(0, 'hum', DROP), (2.75, 'type', 11), (4.7, 'type', 21), (6.95, 'move', 0), (7.15, 'type', 14), (8.35, 'move', 1), (DROP - .16, 'press', 0)]
AFTER = [(DROP + .02 + .055 * i, 'coin', i) for i in range(5)] + [(END - .75, 'pause', 0), (END - .55, 'type', 7)]; CUT = END - .75
