"""The town between the landmarks: blocks, avenues, roofs. Made up, but standing where New York's do and built the way they are (brick with a cornice and a water tank,
limestone with setbacks, glass)."""
import math
import numpy as np
from .bl import Heap, Mat, mesh, plain, rgba
rnd = np.random.RandomState
BRICK = ['#b5654f', '#c4775c', '#9a5a5e', '#d08f6e', '#a65f6c', '#c98a78']; STONE = ['#e6c3a4', '#dcb9a6', '#ecd0b8', '#d8a890', '#cfa7a0']; GLASS = ['#8f7fae', '#a58ab0', '#77709f']


def tank(H, x, y, z, s=1.0):
    H.lathe((x, y, z + 2.4 * s), [(1.6 * s, 0), (1.55 * s, 3.0 * s)], '#8a5442', 12); H.lathe((x, y, z + 5.4 * s), [(1.8 * s, 0), (.05, 1.3 * s)], '#4a2b48', 12); [H.box((x + a * s, y + b * s, z), (.22, .22, 2.4 * s), '#3a2440') for a in (-1, 1) for b in (-1, 1)]


def house(H, D, r, x, y, w, d, h, kind, turn=0.0, near=False, z=0.0):
    """One building on its lot, (x, y) its middle."""
    c = [BRICK, STONE, GLASS][kind][r.randint([6, 5, 3][kind])]; sd = r.uniform(); fh = r.uniform(3.4, 4.0); px = r.uniform(2.2, 3.1); gl = [.40, .46, .90][kind] + r.uniform(-.05, .05); px = px if kind < 2 else 1.7; ca, sa = math.cos(turn), math.sin(turn); P = lambda a, b: (x + ca * a - sa * b, y + sa * a + ca * b)
    def box(w, d, z0, z1): H.prism([P(-w / 2, -d / 2), P(w / 2, -d / 2), P(w / 2, d / 2), P(-w / 2, d / 2)], z0, z1, c, (w / max(1, round(w / px)), fh, gl, sd), top='#8f6a76')
    top = h
    if kind == 0 or h < 45:
        box(w, d, z, h)
        if near and kind < 2:
            D.box((x, y, h - .2), (w + 1.5, d + 1.5, .5), '#e6bda6', turn); D.box((x, y, h - .9), (w + .8, d + .8, .7), '#b98a80', turn); D.box((x, y, 4.6), (w + .5, d + .5, .5), '#e0b8a4', turn)
            for a, b, n, L in ((1, 0, d, w), (-1, 0, d, w), (0, 1, w, d), (0, -1, w, d)):
                for q in np.arange(-n / 2 + .5, n / 2, 1.05): D.box((*P(a * (L / 2 + .45) + (0 if a else q), b * (L / 2 + .45) + (q if a else 0)), h - .85), (.5, .3, .6) if a else (.3, .5, .6), '#e6bda6', turn)
    else:
        k = [1.0, .80, .60, .42]; zs = [z, h * .55, h * .78, h * .92, h]; n = 4 if kind == 1 else 1
        if kind == 2: box(w * .9, d * .9, z, h); D.box((x, y, h), (w * .5, d * .5, 4), '#6d5570', turn)
        else:
            for i in range(n): box(w * k[i], d * k[i], zs[i], zs[i + 1])
            if near:
                for i in range(n): D.box((x, y, zs[i + 1] - .5), (w * k[i] + .7, d * k[i] + .7, .9), '#f0d3bf', turn)
            D.lathe((x, y, h), [(w * .10, 0), (.1, h * .10)], '#9a80a0', 8) if r.uniform() < .4 else None
    if (kind == 0 or h < 45):
        if r.uniform() < .6: a, b = P(r.uniform(-.25, .25) * w, r.uniform(-.25, .25) * d); tank(D, a, b, top, r.uniform(.9, 1.25))
        a, b = P(r.uniform(-.3, .3) * w, r.uniform(-.3, .3) * d); D.box((a, b, top), (3, 3.4, 2.6), '#8a5a66', turn)
        if near:
            for _ in range(3): a, b = P(r.uniform(-.4, .4) * w, r.uniform(-.4, .4) * d); D.box((a, b, top), (1.3, 1.3, 1.1), '#c9b3cf', turn)


def escape(D, x, y, n, h, L=5.0):
    """A fire escape on a wall that faces n = +-1 in x."""
    for z in np.arange(5.5, h - 3, 3.7):
        D.box((x + n * .6, y, z), (1.2, L, .08), '#3a2440'); [D.box((x + n * 1.18, y, z + q), (.05, L, .05), '#3a2440') for q in (.5, 1.0)]; [D.box((x + n * 1.18, y + k, z), (.05, .05, 1.0), '#3a2440') for k in np.arange(-L / 2, L / 2 + .1, L / 6)]; D.tube([(x + n * .5, y - L * .35, z), (x + n * .5, y + L * .30, z + 3.7)], .07, '#3a2440', 4); D.tube([(x + n * .9, y - L * .35, z), (x + n * .9, y + L * .30, z + 3.7)], .07, '#3a2440', 4)


def road_mat():
    m = Mat('road'); P = m.pos(); n = m.noise(P, .35, 7, .7); f = m.noise(P, 6, 5); m.set(Base_Color=m.mix(m.ramp(n, (.35, 0.0), (.7, 1.0)), '#4b3a50', '#6a5468'), Roughness=m.ramp(n, (.3, .38), (.7, .75)), Normal=m.bump(f, .2, .02)); return m.done()


def car(D, G, x, y, turn, c):
    """A parked or passing car, seen for a few frames."""
    a = math.radians(turn); D.box((x, y, .35), (4.4, 1.85, .62), c, a); D.box((x - .2 * math.cos(a), y - .2 * math.sin(a), .97), (2.3, 1.6, .55), '#2b2140', a, top=c); ca, sa = math.cos(a), math.sin(a)
    for s in (-.6, .6): G.box((x + 2.2 * ca - s * sa, y + 2.2 * sa + s * ca, .6), (.1, .35, .16), '#ffe9b0', a); G.box((x - 2.2 * ca - s * sa, y - 2.2 * sa + s * ca, .65), (.1, .35, .14), '#c81830', a)


def tree(D, x, y, h, r):
    D.tube([(x, y, 0), (x + .2, y, h * .5)], [.22, .13], '#4a3040', 6)
    for _ in range(26): a, b = r.uniform(0, 6.28), r.uniform(.1, 1) ** .5; q = np.array([x + b * h * .30 * math.cos(a), y + b * h * .30 * math.sin(a), h * (.72 + .28 * r.uniform(-1, 1) * (1 - b * .5))]); s = h * r.uniform(.09, .16); D.lathe(q, [(.05, -s), (s, -s * .3), (s * .9, s * .4), (.05, s)], ['#8a7a4a', '#a98a48', '#7a7050', '#c08a48'][r.randint(4)], 7, rot=a)
