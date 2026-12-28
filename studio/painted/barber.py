"""The barber's shop: the man in the chair, the man in the mirror, the barber, and the mirror itself (a hole in the wall with the same room behind it, the other way round)."""
import numpy as np
from kit import *
from dinner import Folk, Gran, family, hair_son, sky, MUST, BLOOD, TEAL, CREAM, INKT

YM = 1.25; MX, MZ0, MZ1 = .66, 1.0, 2.28                              # the mirror: where, half its width, its bottom and top
CHROME = rgb('#a9d6d2')
def flip(m, y=YM):
    """The same thing in the mirror."""
    return Mesh(m.V * (1, -1, 1) + [0, 2 * y, 0], m.F[:, ::-1], m.C, m.D * (1, -1, 1), m.S, m.E)


def hair_barber(p):
    """Black, high, and combed every hour; and the moustache."""
    d = ell(p, (0, .22, .40), (.88, .98, .84)); d = np.maximum(d, -(p[..., 2] - (.55 - .60 * (p[..., 1] + .50)))); d = np.maximum(d, -(p[..., 1] + .80))
    for x, y, z, r in ((-.32, -.55, 1.15, .30), (.0, -.74, 1.30, .34), (.34, -.55, 1.20, .30), (0, -.30, 1.45, .32), (-.25, .0, 1.35, .30), (.25, .05, 1.33, .30)): d = su(d, np.linalg.norm(p - np.array([x, y, z], 'f4'), axis=-1) - r, .18)
    q = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1); m = su(cap(q, (.05, -1.09, -.50), (.36, -.93, -.58), .085, .06), cap(q, (.36, -.93, -.58), (.54, -.78, -.42), .06, .025), .05); b = ell(p, (0, -.35, .0), (.70, .62, .55)); return np.minimum(d, m)
class Barber(Folk):
    def cloth(s, X, C): a = np.arctan2(X[..., 0], -X[..., 1]); C = mix(C, CREAM, (np.abs(a - .42) < .05)[..., None]); return mix(C, rgb('#ffb02e'), ((np.abs(a - .30) < .035) & (np.sin(X[..., 2] * 40) > .75))[..., None])
class Him(Folk): PAT = 'knit'


def cast():
    him = Him(name='son', skin=rgb('#f0a37c'), hair=rgb('#c4501c'), sheen=rgb('#ff9a3a'), coat=rgb('#12808a'), coat2=rgb('#7fd0c0'), coatd=rgb('#0a4a58'), iris=rgb('#3f8f7a'), hairf=hair_son, bag=1., head=(.97, 1, 1.03))
    bar = Barber(name='barber', skin=rgb('#a45a34'), hair=rgb('#1c1420'), sheen=rgb('#3a4a9a'), coat=rgb('#0f8a86'), coat2=rgb('#3fc0b0'), coatd=rgb('#f0b02a'), iris=rgb('#5a3418'), hairf=hair_barber, build=1.12, head=(1.02, 1, 1.04), lip=rgb('#a83a3a'), bag=.15, stub=.12); return him, bar


def strands(grow, t=0., n=46, seed=2, wind=1.):
    """Hair that did not stop: on a head at 0, in the head's own size."""
    r = np.random.default_rng(seed); o = []; q = np.linspace(0, 1, 9)
    for i in range(n):
        a = r.uniform(-2.9, 2.9); e = r.uniform(.25, 1.35); d = np.array([np.sin(a) * np.cos(e), -.9 * np.cos(a) * np.cos(e), np.sin(e)]); p = d * (.95, 1.02, .92) + [0, .18, .50]; L = grow * r.uniform(.6, 1.2); w = .22 * np.sin(1.6 * t + i) * wind; g = p + d * L * q[:, None] * (1 - .35 * q[:, None]) + np.stack([w * q ** 2 * L + .10 * np.sin(q * 9 + i) * L * q, .1 * np.cos(q * 8 + i) * L * q, -1.0 * L * q ** 2.2 * (.9 - .6 * d[2])], 1); o.append(tube(g, .085 * (1 - .75 * q) * min(1, .4 + grow), mix(rgb('#c4501c'), rgb('#ff9a3a'), r.random()), 7, .5))
    return join(o)


def cape(t=0., spread=1.):
    """The barber's cape on somebody who sits facing -y; 0 is the floor under him."""
    n, m = 60, 20; th = np.linspace(0, 2 * np.pi, n, endpoint=False); k = np.linspace(0, 1, m); f = np.maximum(-np.sin(th), 0); z = np.interp(k, [0, .08, .22, .45, .72, 1], [1.135, 1.125, 1.10, .82, .66, .42]); rx = np.interp(k, [0, .08, .22, .45, .72, 1], [.095, .19, .375, .45, .48, .53]); ry = np.interp(k, [0, .08, .22, .45, .72, 1], [.09, .15, .25, .28, .30, .33]); fr = np.interp(k, [0, .22, .45, .72, 1], [0, .03, .20, .46, .56])
    fold = 1 + .05 * np.sin(11 * th[None] + 2 * np.sin(3 * k[:, None])) * k[:, None]; X = np.stack([rx[:, None] * np.cos(th) * fold, ry[:, None] * np.sin(th) * fold - fr[:, None] * f[None] ** .7, z[:, None] + .05 * f[None] * sm(.4, .75, k)[:, None] * (1 - k[:, None]) * 3 + .008 * np.sin(1.5 * t + 3 * th) * k[:, None]], -1); st = np.sin(th * 14) > .1; C = np.where(st[None, :, None], CREAM * .95, rgb('#ff8f1f')); C = np.broadcast_to(C, X.shape).copy(); C[0:1] = CREAM; D = np.gradient(X, axis=0).reshape(-1, 3)
    return join([Mesh(X.reshape(-1, 3), grid_faces(m, n, True)[:, ::-1], C.reshape(-1, 3), unit(D), .85), tube(np.stack([.10 * np.cos(th), .092 * np.sin(th) + .005, 1.135 + 0 * th], 1), .020, CREAM, 8, .5, caps=False)])


def chair():
    """Blood orange leather, chrome; he sits facing -y."""
    o = [box((0, .30, .74), (.25, .06, .25), BLOOD * 1.1, .85, sub=4), box((0, .335, .74), (.26, .03, .26), BLOOD * .8, .8, sub=3), box((0, .34, 1.0), (.27, .035, .018), CHROME, .5), box((0, .02, .50), (.28, .28, .07), BLOOD, .85, D=(1, 0, 0), sub=4), tube([(0, 0, .06), (0, 0, .44)], .06, CHROME, 14, .6), ball((0, 0, .04), (.30, .30, .04), CHROME * .9, 26, .7, D=(1, 0, 0)), box((0, -.52, .22), (.18, .06, .025), CHROME, .6)]
    for sg in (-1, 1): o += [box((sg * .32, .02, .70), (.045, .25, .035), BLOOD * .9, .7, D=(0, 1, 0), sub=2), tube([(sg * .32, .22, .5), (sg * .32, .22, .68)], .022, CHROME, 8, .5), tube([(sg * .14, -.20, .45), (sg * .14, -.50, .22)], .018, CHROME, 8, .5)]
    return join(o)


def bulbs(on=1., cx=0., cz=None, hw=MX, hh=None, k=1.):
    cz = (MZ0 + MZ1) / 2 if cz is None else cz; hh = (MZ1 - MZ0) / 2 if hh is None else hh; o = [box((cx + sg * (hw + .055 * k), 0, cz), (.055 * k, .04, hh + .11 * k), BLOOD * 1.1, .75, sub=2) for sg in (-1, 1)] + [box((cx, 0, cz + sg * (hh + .055 * k)), (hw, .04, .055 * k), BLOOD * 1.1, .75, D=(1, 0, 0), sub=2) for sg in (-1, 1)]
    for sg in (-1, 1):
        for q in np.linspace(-1, 1, 6): o.append(ball((cx + sg * (hw + .055 * k), -.05, cz + q * (hh + .04)), .036 * k, rgb('#ffd98a'), 10, .35, 1.7 * on))
    for q in np.linspace(-.72, .72, 5): o.append(ball((cx + q * hw, -.05, cz + hh + .055 * k), .036 * k, rgb('#ffd98a'), 10, .35, 1.7 * on))
    return join(o)


class Shop:
    W, H, Y0 = 1.9, 3.0, -3.4
    def __init__(s):
        W, H, a, b = s.W, s.H, s.Y0, YM; o = []
        def wall(P, U, w, h, nrm, holes=()):
            """Mustard above, teal tiles below, a blood orange rail; holes: (from, to, bottom, top) along U."""
            U = np.asarray(U, float); nu, nv = int(w / .042), int(h / .042); u, v = np.meshgrid(np.linspace(0, w, nu), np.linspace(0, h, nv), indexing='ij'); X = (np.asarray(P, float) + u[..., None] * U + v[..., None] * np.array([0, 0, 1.])).reshape(-1, 3); q, z = u.ravel(), v.ravel(); C = mix(MUST, rgb('#d58a10'), (.35 + .35 * np.sin(q * 5 + 2 * np.sin(z * 2.3)))[:, None]); ca = (q + .21 * (np.floor(z / .42) % 2)) % .42 - .21; cb = z % .42 - .21; dia = np.abs(ca) + np.abs(cb); C = mix(C, rgb('#ffcf5a'), (sm(.075, .055, dia))[:, None]); C = mix(C, BLOOD, (sm(.040, .025, dia))[:, None]); lo = z < 1.06; tile = ((q % .19) < .022) | ((z % .19) < .022); T = mix(TEAL * 1.1, rgb('#19a09a'), (.5 + .5 * np.sin(np.floor(q / .19) * 5.1 + np.floor(z / .19) * 3.3))[:, None]); T[tile] = rgb('#0a3f4a'); C[lo] = T[lo]; r = np.abs(z - 1.06) < .045; C[r] = BLOOD; D = np.where(lo[:, None], U, np.array([0, 0, 1.]) + .3 * U); F = grid_faces(nu, nv); F = F if nrm else F[:, ::-1]; c = np.stack([q, z], 1)[F].mean(1)
            for h0, h1, z0, z1 in holes: F = F[~((c[:, 0] > h0) & (c[:, 0] < h1) & (c[:, 1] > z0) & (c[:, 1] < z1))]; c = np.stack([q, z], 1)[F].mean(1)
            return Mesh(X, F, C, unit(D), 1.0)
        s.front = wall((-W, b, 0), (1, 0, 0), 2 * W, H, 0, [(W - MX, W + MX, MZ0, MZ1)]); o += [wall((-W, a, 0), (0, 1, 0), b - a, H, 1), wall((W, b, 0), (0, -1, 0), b - a, H, 1), wall((W, a, 0), (-1, 0, 0), 2 * W, H, 0)]
        n = 34; fx, fy = np.meshgrid(np.linspace(-W, W, n), np.linspace(a, b, n + 6), indexing='ij'); X = np.stack([fx, fy, 0 * fx], -1).reshape(-1, 3); C = np.where(((np.floor(X[:, 0] / .36) + np.floor(X[:, 1] / .36)) % 2 == 0)[:, None], CREAM * .9, TEAL * .9); o.append(Mesh(X, grid_faces(n, n + 6), C, (1, .4, 0), 1.0)); X = X + [0, 0, H]; o.append(Mesh(X, grid_faces(n, n + 6)[:, ::-1], mix(rgb('#0f5a62'), rgb('#17807e'), sm(-.5, .5, noise(X, 1.6))[:, None]), unit(np.stack([np.cos(1.5 * X[:, 1]), np.sin(2 * X[:, 0]) + .1, 0 * X[:, 0]], 1)), 1.1))
        # behind him: a door with the evening in it, two haircuts nobody has, a pole
        o += [box((.75, a + .04, 1.1), (.48, .03, 1.1), BLOOD * .9, .8, sub=2), box((.75, a + .08, 1.35), (.36, .02, .70), rgb('#1f6fa8'), .8, .5, sub=5), ball((.90, a + .11, 1.62), (.13, .01, .13), rgb('#ffcf6a'), 16, .5, 1.6), ball((.36, a + .12, 1.0), .035, MUST, 10, .4)]
        for x, c in ((-.45, rgb('#19a09a')), (-1.15, rgb('#ff8f1f'))): o += [box((x, a + .05, 1.75), (.27, .03, .36), rgb('#5a2410'), .7), box((x, a + .09, 1.75), (.22, .015, .31), c, .7, sub=3), ball((x, a + .11, 1.68), (.10, .012, .14), rgb('#f0b48a'), 14, .5), ball((x, a + .115, 1.84), (.13, .014, .09), INKT, 14, .5)]
        s.room = join(o); s.desk = join([box((0, b - .16, .90), (1.25, .16, .035), rgb('#ff8f1f'), .8, D=(1, 0, 0), sub=6), box((0, b - .10, .45), (1.2, .10, .42), rgb('#a8301a'), .9, sub=5)] + s.things()); s.frame = bulbs().at(None, (0, b - .02, 0))
    def things(s):
        o = []; y = YM - .17
        for x, h, c in ((-.98, .20, rgb('#19a09a')), (-.84, .15, BLOOD), (-.72, .24, MUST), (.74, .17, rgb('#d9381e')), (.86, .22, rgb('#3fc0b0')), (.99, .14, rgb('#ffcf5a'))): o += [tube([(x, y, .935), (x, y, .935 + h * .68), (x, y, .935 + h * .8), (x, y, .935 + h)], np.array([.042, .042, .016, .015]), c, 12, .45), ball((x, y, .94 + h), .021, CREAM, 9, .35)]
        o.append(tube([(.52, y, .935), (.52, y, 1.12)], .042, rgb('#2a7fd0'), 14, .45)); return o + [tube([(.52 + d, y, .98), (.52 + 2.2 * d, y - .01, 1.24)], .011, c, 6, .3) for d, c in ((-.02, BLOOD), (.015, CREAM), (.0, INKT))]
    @staticmethod
    def pole(t, p=(-1.55, YM - .14, 1.75)):
        n, m = 30, 20; th = np.linspace(0, 2 * np.pi, m, endpoint=False); z = np.linspace(-.36, .36, n); X = np.stack([np.broadcast_to(.085 * np.cos(th), (n, m)), np.broadcast_to(.085 * np.sin(th), (n, m)), np.broadcast_to(z[:, None], (n, m))], -1); q = np.sin(2 * th[None] + z[:, None] * 17 - 3.2 * t); C = np.where((q > .33)[..., None], BLOOD * 1.1, np.where((q < -.33)[..., None], TEAL * 1.3, CREAM)); return join([Mesh(X.reshape(-1, 3), grid_faces(n, m, True), C.reshape(-1, 3), (.6, 0, 1), .6, .25), ball((0, 0, .40), .10, CHROME, 14, .5), ball((0, 0, -.40), .10, CHROME, 14, .5)]).at(None, p)


def scissors(op=.2):
    o = []
    for sg in (-1, 1): Q = rot('y', sg * op); o.append(join([tube([(0, 0, 0), (0, 0, .13)], (.010, .003), CHROME * 1.1, 6, .3), tube([(0, 0, 0), (sg * -.012, 0, -.07)], .007, CHROME, 6, .3), tube(np.stack([sg * -.022 + .024 * np.cos(np.linspace(0, 6.28, 14)), 0 * np.linspace(0, 1, 14), -.092 + .026 * np.sin(np.linspace(0, 6.28, 14))], 1), .007, BLOOD, 6, .3, caps=False)]).at(Q))
    return join(o)


def hand_mirror(inside, R=.16):
    """A round mirror on a handle, its glass towards -y. inside: what is seen in it (at 0, for a ring of radius 1, behind the glass towards +y)."""
    th = np.linspace(0, 2 * np.pi, 34); o = [tube(np.stack([1.06 * np.cos(th), 0 * th, 1.06 * np.sin(th)], 1), .12, BLOOD * 1.1, 10, .45, caps=False), tube([(0, 0, -1.1), (0, 0, -2.1)], (.13, .16), BLOOD, 10, .45)]; n = 10; r = np.linspace(1.0, 1.02, 2); X = np.concatenate([np.stack([1.0 * np.cos(th[:-1]), 0 * th[:-1] + y, 1.0 * np.sin(th[:-1])], 1) for y in (0, 2.6)]); o.append(Mesh(X, grid_faces(2, 33, True), TEAL * 1.1, (0, 1, 0), .6, .25)); o.append(ball((0, 2.6, 0), (1.02, .02, 1.02), rgb('#ffb63a'), 26, .6, .5)); return join(o + list(inside)).at(None, k=R)
def somebody(gran):
    """The back of a head that is not his: white, with a bun."""
    f = gran.face(lid=.5); return f.at(rot('z', np.pi) @ rot('x', .15), (0, .75, -.12), .62)
