"""The places the handcar rolls through. Each: a sky, and a strip of country PERIOD units long that comes round again. Something stands by the
rails every BEAT units, so one goes by on every beat of the copy that is being followed; something bigger every four."""
import math
import numpy as np
import filmset as G
from filmset import T, Sc, Rx, Ry, Rz, rod, lin, hexc, v3, smooth, Kit
BEAT, PERIOD = 4.0, 64.0


def noise(seed, o=5):
    """A smooth function of (x, z) that comes round every PERIOD along x; about -1..1."""
    r = np.random.default_rng(seed); W = [(k, r.uniform(-1, 1) * .30 * f, r.uniform(0, 6.3), 1 / f ** .9) for f in range(1, o + 1) for k in (f, f + 1)]; s = sum(w[3] for w in W) * .55
    return lambda x, z: sum(a * np.sin(2 * np.pi * k * x / PERIOD + b * z + p) for k, b, p, a in W) / s


def ground(K, h, col, z0=-120., z1=26., kind=1, step=.8, rough=.95):
    x = np.linspace(0, PERIOD, int(PERIOD / step) + 1); z = np.r_[-np.geomspace(-z0, 6, 46), np.linspace(-5.6, 5.6, 25), np.geomspace(6, z1, 16)]; X, Z = np.meshgrid(x, z, indexing='ij'); Y = h(X, Z); K.sheet(np.stack([X, Y, Z], -1), col(X, Y, Z).reshape(-1, 3), kind=kind, rough=rough)


def mix(a, b, t): t = np.asarray(t)[..., None]; return np.asarray(a) * (1 - t) + np.asarray(b) * t


def rails(K, bed=None, sleeper=hexc('6e4a32')):
    for z in (-.50, .50): K.add('slab', T(PERIOD / 2, -.035, z) @ Sc(PERIOD, .09, .07), hexc('9aa2ae'), rough=.2, rim=1.)
    for x in np.arange(0, PERIOD, BEAT / 5): K.add('slab', T(x, -.11, 0) @ Sc(.26, .11, 1.66), sleeper, kind=3)
    if bed is not None:
        r = np.random.default_rng(2)
        for _ in range(520): z = r.normal(0, .72); K.add('rock', T(r.uniform(0, PERIOD), -.17 - .05 * abs(z), z) @ Ry(r.uniform(0, 6)) @ Sc(r.uniform(.05, .11)), tuple(np.array(bed) * r.uniform(.7, 1.2)))


def scatter(r, n, z0, z1, gap=2.6):
    """Places away from the rails, more of them near."""
    for _ in range(n): s = -1 if r.random() < .78 else 1; yield r.uniform(0, PERIOD), s * (gap + (abs(z0 if s < 0 else z1) - gap) * r.random() ** 1.6)
beats = lambda: np.arange(0, PERIOD, BEAT)


def viaduct(K, stone, deep, lamp=None):
    for x in np.arange(0, PERIOD, 8.): K.add('box', T(x, -deep / 2 - .4, 0) @ Sc(1.5, deep, 2.1), stone, kind=4); K.add('box', T(x, -deep - .2, 0) @ Sc(2.3, .9, 2.9), stone, kind=4)
    n = 11; P = []
    for a0 in np.arange(0, PERIOD, 8.):
        q = np.linspace(0, math.pi, n); xs = a0 + 4 - 3.25 * np.cos(q); ys = -4.4 + 3.4 * np.sin(q)
        for z in (-1.05, 1.05): P_ = np.stack([np.stack([xs, ys, np.full(n, z)], -1), np.stack([xs, np.full(n, -.55), np.full(n, z)], -1)], 1); K.sheet(P_, stone, kind=4); 
        K.sheet(np.stack([np.stack([xs, ys, np.full(n, z)], -1) for z in (-1.05, 1.05)], 1), tuple(np.array(stone) * .8), kind=4)
    K.add('box', T(PERIOD / 2, -.40, 0) @ Sc(PERIOD, .42, 2.5), stone, kind=4)
    for z in (-1.22, 1.22):
        K.add('box', T(PERIOD / 2, -.02, z) @ Sc(PERIOD, .34, .16), stone, kind=4); [K.add('box', T(x, .02, z) @ Sc(.30, .46, .26), stone, kind=4) for x in np.arange(0, PERIOD, 2.)]


def lamp(K, x, z, h, post, glow, e=5., s=1.): K.add('post', T(x, -.2, z) @ Sc(.05 * s, h, .05 * s), post); K.add('disc', T(x, h - .2, z) @ Sc(.10 * s, .04, .10 * s), post); K.add('blob', T(x, h - .02, z) @ Sc(.14 * s), glow, emit=e); K.add('disc', T(x, h + .13 * s, z) @ Sc(.15 * s, .05, .15 * s), post)


def meadow(seed):
    r = np.random.default_rng(seed); N, M_ = noise(seed), noise(seed + 1, 7); K = Kit()
    h = lambda x, z: np.where(1, (-.22 + smooth(1.6, 9, np.abs(z)) * (.5 * N(x, z) + .25) + smooth(8, 60, -z) * (5.5 + 5 * M_(x, z * .6)) + smooth(45, 115, -z) * (9 + 9 * N(x + 9, z * .4))), 0)
    def col(x, y, z): c = mix(hexc('7fae3c'), hexc('d9c04e'), np.clip(.5 + .8 * M_(x, z), 0, 1)); f = np.clip((np.sin(z * .30 + 2 * N(x, z)) - .2) * 4, 0, 1) * smooth(12, 20, -z); c = mix(c, hexc('e2a63c') * np.ones(3), f * .8); return mix(c, hexc('4f8a86'), smooth(55, 112, -z) * .8)
    ground(K, h, col); rails(K, hexc('a89a88'))
    for x, z in scatter(r, 900, -26, 9, 1.9): y = float(h(x, z)); c = [hexc('ff5a3c'), hexc('fff2c8'), hexc('ffb52e'), hexc('d865c4')][int(r.integers(4))]; K.add('can', T(x, y - .1, z) @ Sc(.012, .34, .012), hexc('4c7a2a')); K.add('dot', T(x, y + .27, z) @ Sc(.075, .06, .075), c)
    for x, z in scatter(r, 130, -75, 14, 5.5):
        y = float(h(x, z)); q = r.uniform(.8, 1.5); K.add('post', T(x, y - .1, z) @ Sc(.16 * q, 1.7 * q, .16 * q), hexc('6b4a30')); g = [hexc('5d9a34'), hexc('86b23c'), hexc('e08a2c')][int(r.integers(3))]
        for _ in range(4): K.add('blob', T(x + r.normal(0, .45) * q, y + (2.1 + r.uniform(-.3, .8)) * q, z + r.normal(0, .4) * q) @ Sc(r.uniform(.6, 1.0) * q), g, rough=1.)
    for x in beats():
        K.add('post', T(x, -.3, -2.1) @ Sc(.065, 4.3, .065), hexc('6a4a34')); K.add('box', T(x, 3.65, -2.1) @ Ry(.0) @ Sc(.08, .09, 1.15), hexc('6a4a34')); [K.add('dot', T(x, 3.78, -2.1 + z) @ Sc(.05), hexc('bfe8ee')) for z in (-.48, .48)]
        for z in (-.48, .48): q = np.linspace(0, 1, 9); L = [(x + BEAT * a, 3.80 - .42 * 4 * a * (1 - a), -2.1 + z) for a in q]; [K.add('rod', rod(a, b, .009), hexc('2a2a33')) for a, b in zip(L[:-1], L[1:])]
    for x in (14., 45.):      # a farm and a mill
        y = float(h(x, -17)); K.add('box', T(x, y + 1.2, -17) @ Sc(4.2, 2.8, 3), hexc('c8432e')); K.add('prism', T(x, y + 2.5, -17) @ Sc(3.3, 1.9, 2.6) @ Ry(math.pi / 4), hexc('f0e6d2')); K.add('flat', T(x, y + .95, -15.47) @ Sc(1.2, 1.7, 1), hexc('f0e6d2'))
    sky = dict(top=hexc('4aa0e0'), hor=hexc('ffd9a0'), low=hexc('c8d49a'), sun=(-.55, .20, -.8), suncol=np.array(hexc('ffc87a')) * 1.6, sunr=.055, cloud=.9, key=np.array(hexc('ffd59a')) * 3.3, key_dir=(-.55, .62, .55), amb=np.array(hexc('a8cdf6')) * .95, amb2=np.array(hexc('b8a860')) * .45, fog=.00013, expo=.92); return sky, K


def sea(seed):
    r = np.random.default_rng(seed); N = noise(seed); K = Kit(); viaduct(K, hexc('d9b48c'), 9); rails(K); ground(K, lambda x, z: np.full_like(x, -7.0), lambda x, y, z: np.broadcast_to(hexc('0f7f8c'), x.shape + (3,)), z0=-400, z1=60, kind=2, step=8, rough=.1)
    for x in beats(): lamp(K, x, -1.45, 2.3, hexc('2c3a46'), hexc('ffd9a0'), 3.)
    for k in range(9): x, z = r.uniform(0, PERIOD), -r.uniform(18, 80); q = r.uniform(2, 6); K.add('rock', T(x, -7.6, z) @ Ry(r.uniform(0, 6)) @ Sc(q * 1.4, q, q), hexc('b0705a'), kind=4); [K.add('blob', T(x + r.normal(0, q * .5), -7.6 + q * .86, z + r.normal(0, q * .3)) @ Sc(q * .22), hexc('5f8a3c')) for _ in range(5)]
    for k in range(10):      # boats
        x, z = r.uniform(0, PERIOD), -r.uniform(8, 60); q = r.uniform(.8, 1.4); c = [hexc('f4efe2'), hexc('ff8a5c'), hexc('ffd24a')][k % 3]; K.add('blob', T(x, -6.95, z) @ Sc(1.2 * q, .35 * q, .42 * q), hexc('7a3b2c')); K.add('rod', rod((x, -7, z), (x, -7 + 3.4 * q, z), .04), hexc('5a4030')); P = np.stack([np.stack([[x + .1, -6.4 + 3 * q * a, z] for a in np.linspace(0, 1, 6)]), np.stack([[x + .1 + 1.3 * q * (1 - a) + .01, -6.4 + 3 * q * a, z + .5 * math.sin(a * 3)] for a in np.linspace(0, 1, 6)])], 1); K.sheet(P, c, kind=0, emit=.10)
    sky = dict(top=hexc('3a5fb4'), hor=hexc('ff9a6a'), low=hexc('ff9a6a'), sun=(-.25, .10, -1), suncol=np.array(hexc('ffb060')) * 1.9, sunr=.085, cloud=.8, key=np.array(hexc('ffb47c')) * 3.0, key_dir=(-.5, .5, .65), amb=np.array(hexc('b0a8ee')) * .9, amb2=np.array(hexc('ff9a80')) * .35, fog=.00006, expo=.95); return sky, K


def pines(seed):
    r = np.random.default_rng(seed); N, M_ = noise(seed), noise(seed + 1, 6); K = Kit(); h = lambda x, z: -.18 + smooth(1.5, 8, np.abs(z)) * (.55 * N(x, z) + .45) + smooth(6, 50, -z) * (4 + 3 * M_(x, z * .6)) + smooth(45, 110, -z) * (16 + 12 * N(x + 5, z * .3))
    ground(K, h, lambda x, y, z: mix(hexc('d6e4f6'), hexc('9fb8e0'), np.clip(.5 + .6 * M_(x, z), 0, 1))); rails(K)
    for x, z in scatter(r, 330, -70, 13, 3.4):
        y = float(h(x, z)); q = r.uniform(1.8, 4.6); a = r.uniform(0, 6); K.add('fir', T(x, y - .1, z) @ Ry(a) @ Sc(q * 1.15, q, q * 1.15), tuple(np.array(hexc('2c5a50')) * r.uniform(.7, 1.25))); K.add('fir', T(x, y - .1 + .055 * q, z) @ Ry(a) @ Sc(q * .98, q, q * .98), hexc('e6eefa')); K.add('can', T(x, y - .3, z) @ Sc(.05 * q, .3 * q, .05 * q), hexc('4a3428'))
    for x in beats(): lamp(K, x, -1.75, 2.1, hexc('20222c'), hexc('ffb45a'), 7., 1.15); y = -.16; K.add('dome', T(x, y - .02, -1.75) @ Sc(.42, .14, .42), hexc('e6eefa'))
    for x in (9., 38.):
        z = -9.5; y = float(h(x, z)); K.add('box', T(x, y + .9, z) @ Sc(3.2, 2.2, 2.4), hexc('7a4a30'), kind=3); K.add('prism', T(x, y + 1.95, z) @ Sc(2.75, 1.7, 2.3) @ Ry(math.pi / 4), hexc('eef4ff')); [K.add('flat', T(x + a, y + 1.0, z + 1.22) @ Sc(.6, .7, 1), hexc('ffb95e'), emit=4.) for a in (-.85, .85)]; K.add('box', T(x + .9, y + 3.2, z) @ Sc(.42, 1.1, .42), hexc('5a4a48'))
    sky = dict(top=hexc('0c1440'), hor=hexc('4a62a8'), low=hexc('4a62a8'), sun=(.35, .42, -1), suncol=np.array(hexc('dfe8ff')) * .9, sunr=.05, stars=.9, key=np.array(hexc('a8c0ff')) * 1.35, key_dir=(.4, .75, .5), amb=np.array(hexc('5a78d0')) * .75, amb2=np.array(hexc('30488a')) * .5, fog=.00035, sparkle=.8, expo=1.25, cut=.8); return sky, K


def mesa(seed):
    r = np.random.default_rng(seed); N, M_ = noise(seed), noise(seed + 1, 6); K = Kit(); h = lambda x, z: -.2 + smooth(1.6, 9, np.abs(z)) * (.4 * N(x, z) + .3) + smooth(10, 70, -z) * 2.5 * (1 + M_(x, z * .5)); ground(K, h, lambda x, y, z: mix(hexc('d9713a'), hexc('f0a860'), np.clip(.5 + .7 * M_(x, z), 0, 1))); rails(K, hexc('b87a58'))
    for k in range(13): x, z = r.uniform(0, PERIOD), -r.uniform(20, 95); q = r.uniform(3, 8); hh = r.uniform(7, 21) * (.5 + abs(z) / 90); K.add('post', T(x, float(h(x, z)) - 1, z) @ Ry(r.uniform(0, 6)) @ Sc(q * 1.7, hh * .35, q * 1.4), hexc('c4562e'), kind=4); K.add('box', T(x, float(h(x, z)) + hh * .5, z) @ Ry(r.uniform(-.5, .5)) @ Sc(q * 1.7, hh, q * 1.3), hexc('cf5c30'), kind=4)
    def cactus(x, z, q, c=hexc('5d8a48')): y = float(h(x, z)) - .1; f = lambda a, b, w: (K.add('rod', rod((x + a[0] * q, y + a[1] * q, z), (x + b[0] * q, y + b[1] * q, z), w * q), c), K.add('blob', T(x + b[0] * q, y + b[1] * q, z) @ Sc(w * q), c)); f((0, 0), (0, 2.2), .19); f((0, .9), (.55, 1.0), .12); f((.55, 1.0), (.58, 1.7), .12); f((0, 1.25), (-.5, 1.32), .11); f((-.5, 1.32), (-.52, 1.85), .11); K.add('dot', T(x, y + 2.42 * q, z) @ Sc(.10 * q), hexc('ff5f8a'))
    for x in beats(): cactus(x, -2.2, 1.12)
    for x, z in scatter(r, 60, -45, 14, 4.5): cactus(x, z, r.uniform(.6, 1.5))
    for x, z in scatter(r, 160, -50, 12, 2.2): K.add('rock', T(x, float(h(x, z)), z) @ Ry(r.uniform(0, 6)) @ Sc(r.uniform(.08, .5)), hexc('b04a2a'), kind=4)
    sky = dict(top=hexc('1f7fb8'), hor=hexc('ffd2a0'), low=hexc('f0a870'), sun=(.5, .30, -1), suncol=np.array(hexc('fff0c8')) * 1.7, sunr=.05, cloud=.35, key=np.array(hexc('ffe0b0')) * 3.4, key_dir=(.62, .60, .5), amb=np.array(hexc('9ccdf0')) * .85, amb2=np.array(hexc('e08050')) * .5, fog=.00012, expo=.90); return sky, K


def shroom(seed):
    r = np.random.default_rng(seed); N, M_ = noise(seed), noise(seed + 1, 6); K = Kit(); h = lambda x, z: -.2 + smooth(1.6, 8, np.abs(z)) * (.6 * N(x, z) + .4) + smooth(8, 50, -z) * (3 + 3 * M_(x, z * .6)); ground(K, h, lambda x, y, z: mix(hexc('1f5a5c'), hexc('4a2f7a'), np.clip(.5 + .8 * M_(x, z), 0, 1))); rails(K, hexc('4a4470'))
    caps = [hexc('ff4f8a'), hexc('ff7a3c'), hexc('9a5cff'), hexc('2fd0c0')]
    def shroom_(x, z, q, c, e=.35):
        y = float(h(x, z)) - .1; K.add('post', T(x, y, z) @ Sc(.24 * q, 1.5 * q, .24 * q), hexc('f0dcc8'), emit=.12); K.add('cap', T(x, y + 1.38 * q, z) @ Sc(1.0 * q, 1.0 * q, 1.0 * q), c, emit=e, rough=.35); K.add('disc', T(x, y + 1.30 * q, z) @ Sc(.80 * q, .05 * q, .80 * q), hexc('ffd9a8'), emit=1.2)
        for j in range(7): a = j * 2.4; u = .25 + .55 * (j / 7); K.add('blob', T(x + u * .92 * q * math.cos(a), y + (1.38 + .72 * (1 - u ** 1.9)) * q, z + u * .92 * q * math.sin(a)) @ Sc(.10 * q, .05 * q, .10 * q), hexc('fff4e0'), emit=.5)
    for k, x in enumerate(beats()): shroom_(x, -2.7, 1.25, caps[k % 4], .5)
    for x, z in scatter(r, 95, -60, 13, 4.6): shroom_(x, z, r.uniform(.5, 1.6) * (1 + abs(z) / 22), caps[int(r.integers(4))])
    for x, z in scatter(r, 420, -30, 9, 1.8): c = [hexc('5affd0'), hexc('ffd24a'), hexc('ff7ac0')][int(r.integers(3))]; y = float(h(x, z)); K.add('can', T(x, y - .1, z) @ Sc(.012, .30, .012), hexc('2a7a6a')); K.add('dot', T(x, y + .23, z) @ Sc(.045), c, emit=2.6)
    sky = dict(top=hexc('120a34'), hor=hexc('5a2f8a'), low=hexc('3a1f6a'), sun=(-.3, .32, -1), suncol=np.array(hexc('9affe8')) * .8, sunr=.10, stars=.7, key=np.array(hexc('8ae0e0')) * 1.5, key_dir=(-.45, .7, .55), amb=np.array(hexc('8a5ad0')) * .85, amb2=np.array(hexc('2a6a7a')) * .6, fog=.0006, expo=1.15, cut=.8); return sky, K


def clouds(seed):
    r = np.random.default_rng(seed); N = noise(seed, 6); K = Kit(); viaduct(K, hexc('e8d4e6'), 14); rails(K, None, hexc('b08ab0'))
    ground(K, lambda x, z: -6.2 + 1.8 * N(x, z * .8) + smooth(20, 120, -z) * 4, lambda x, y, z: mix(hexc('f7c4d8'), hexc('fff4ee'), np.clip((y + 7.4) / 3.2, 0, 1)), z0=-200, z1=60, kind=0, step=1.)
    for k in range(190): x, z = r.uniform(0, PERIOD), -r.uniform(3.5, 90) if r.random() < .85 else r.uniform(4, 20); q = r.uniform(.9, 2.6) * (1 + abs(z) / 60); K.add('blob', T(x, -6.0 + r.uniform(-.6, 1.1) * q, z) @ Sc(q * 1.35, q * .85, q), mix(hexc('ffd4de'), hexc('fffaf4'), r.random()).ravel(), rough=1.)
    for x in beats(): K.add('ring', T(x, .9, 0) @ Ry(math.pi / 2) @ Sc(2.25, 2.25, 1.2), hexc('ffd98a') if (x / 4) % 4 else hexc('ff8ab0'), emit=.5, rough=.3)
    for k in range(9):      # balloons
        x, y, z = r.uniform(0, PERIOD), r.uniform(1, 13), -r.uniform(12, 50); q = r.uniform(1.0, 2.2); c = [hexc('ff6a5a'), hexc('ffd24a'), hexc('4ab0e8')][k % 3]
        for j in range(8): a = j * math.pi / 4; K.add('blob', T(x + .30 * q * math.cos(a), y, z + .30 * q * math.sin(a)) @ Sc(.86 * q, 1.12 * q, .86 * q), c if j % 2 else hexc('fff2dc'))
        K.add('box', T(x, y - 1.9 * q, z) @ Sc(.5 * q, .4 * q, .5 * q), hexc('9a6a40')); [K.add('rod', rod((x + a * q, y - 1.75 * q, z), (x + a * 2.2 * q, y - .7 * q, z), .02), hexc('6a4a34')) for a in (-.22, .22)]
    sky = dict(top=hexc('5a6ad0'), hor=hexc('ffc4c0'), low=hexc('ffc4c0'), sun=(.35, .16, -1), suncol=np.array(hexc('ffe0b0')) * 1.5, sunr=.09, cloud=.5, stars=.25, key=np.array(hexc('ffdcc0')) * 2.7, key_dir=(.55, .55, .55), amb=np.array(hexc('b8b0f4')) * .95, amb2=np.array(hexc('ffc0c8')) * .6, fog=.00010, expo=.90); return sky, K


def city(seed):
    r = np.random.default_rng(seed); K = Kit(); viaduct(K, hexc('4a4e66'), 9); rails(K, None, hexc('3c3a4a')); ground(K, lambda x, z: np.full_like(x, -9.), lambda x, y, z: np.broadcast_to(hexc('1a2036'), x.shape + (3,)), kind=2, step=8)
    for k in range(60):
        x, z = r.uniform(0, PERIOD), -r.uniform(7, 70) if k % 7 else r.uniform(11, 18); w, d = r.uniform(2.2, 4.6), r.uniform(2.5, 4); H = r.uniform(8, 17) + abs(z) * .28 if z < 0 else 7; c = [hexc('3a3f6a'), hexc('5a3a5e'), hexc('2c4a66'), hexc('70444a')][k % 4]; K.add('slab', T(x, -9 + H / 2, z) @ Sc(w, H, d), c); warm = [hexc('ffc46a'), hexc('ffe2a8'), hexc('8ad8ff'), hexc('ff9a6a')]
        for i in range(int(w / .62)):
            for j in range(int(H / .95)):
                if r.random() < .46: K.add('flat', T(x - w / 2 + .42 + .62 * i, -9 + .8 + .95 * j, z + d / 2 + .02) @ Sc(.32, .50, 1), warm[int(r.choice(4, p=[.5, .3, .1, .1]))], emit=r.uniform(1., 3.4))
        if k % 3 == 0: K.add('post', T(x, -9 + H, z) @ Sc(.55, .9, .55), hexc('5a4038')); K.add('prism', T(x, -9 + H + .9, z) @ Sc(.7, .5, .7), hexc('3a2c30'))
        if k % 5 == 1: K.add('rod', rod((x, -9 + H, z), (x, -9 + H + 2.4, z), .04), hexc('20222c')); K.add('dot', T(x, -9 + H + 2.4, z) @ Sc(.12), hexc('ff3a3a'), emit=6)
    neon = [hexc('ff3a8a'), hexc('2ad8ff'), hexc('ffb02a'), hexc('8aff6a')]
    for k, x in enumerate(beats()): c = neon[k % 4]; K.add('box', T(x, 1.3, -1.55) @ Sc(.12, 3.4, .12), hexc('20222c')); K.add('box', T(x, 3.0, 0) @ Sc(.12, .12, 3.2), hexc('20222c')); K.add('box', T(x, 1.3, 1.55) @ Sc(.12, 3.4, .12), hexc('20222c')); K.add('rod', rod((x + .08, 2.9, -1.4), (x + .08, 2.9, 1.4), .035), c, emit=6)
    sky = dict(top=hexc('0a0e30'), hor=hexc('6a3a7a'), low=hexc('2a2450'), sun=(-.35, .30, -1), suncol=np.array(hexc('ffd8b0')) * .9, sunr=.09, stars=.5, cloud=.25, key=np.array(hexc('b0a8ff')) * 1.2, key_dir=(-.4, .7, .6), amb=np.array(hexc('6a6ad0')) * .75, amb2=np.array(hexc('a04a7a')) * .45, fog=.00022, expo=1.2, cut=.8); return sky, K


def blossom(seed):
    r = np.random.default_rng(seed); N, M_ = noise(seed), noise(seed + 1, 6); K = Kit(); h = lambda x, z: -.2 + smooth(1.6, 8, np.abs(z)) * (.5 * N(x, z) + .3) + smooth(8, 50, -z) * (3 + 3 * M_(x, z * .6)) + smooth(50, 112, -z) * (10 + 10 * N(x, z * .4)); ground(K, h, lambda x, y, z: mix(mix(hexc('8cc46a'), hexc('f2a8c0'), np.clip(.5 + 1.1 * M_(x, z), 0, 1)), hexc('8ab0d8'), smooth(50, 112, -z) * .8)); rails(K, hexc('b0a4a4'))
    def tree(x, z, q):
        y = float(h(x, z)) - .1; b = hexc('5a3a38'); p = v3(x, y, z); K.add('rod', rod(p, p + v3(.12, 1.5, 0) * q, .17 * q), b)
        for j in range(4): a = j * 1.7 + x; e = p + v3(.12 + .9 * math.cos(a), 2.25 + .2 * (j % 2), .8 * math.sin(a)) * q; K.add('rod', rod(p + v3(.1, 1.3, 0) * q, e, .08 * q), b); [K.add('blob', T(e + r.normal(0, .34, 3) * q) @ Sc(r.uniform(.42, .72) * q), [hexc('ff9ec0'), hexc('ffc4d6'), hexc('ff82ac'), hexc('ffe4ec')][int(r.integers(4))], rough=1., emit=.06) for _ in range(4)]
    for x in beats(): tree(x + 2, -2.9, 1.0); c = hexc('d8402e'); [K.add('post', T(x, -.3, z) @ Sc(.11, 3.5, .11), c) for z in (-1.5, 1.5)]; K.add('box', T(x, 3.15, 0) @ Sc(.18, .20, 4.2), c); K.add('box', T(x, 2.72, 0) @ Sc(.12, .13, 3.3), c)
    for x, z in scatter(r, 60, -55, 13, 5.): tree(x, z, r.uniform(.9, 1.7))
    sky = dict(top=hexc('5ab8e8'), hor=hexc('ffe0e0'), low=hexc('ffe0e0'), sun=(-.4, .4, -1), suncol=np.array(hexc('fff0d8')) * 1.3, sunr=.045, cloud=.8, key=np.array(hexc('fff0dc')) * 3.0, key_dir=(-.5, .7, .55), amb=np.array(hexc('c0d4ff')) * .95, amb2=np.array(hexc('f0b0c0')) * .5, fog=.00016, expo=.88); return sky, K
LANDS = dict(meadow=meadow, sea=sea, pines=pines, mesa=mesa, shroom=shroom, clouds=clouds, city=city, blossom=blossom)
