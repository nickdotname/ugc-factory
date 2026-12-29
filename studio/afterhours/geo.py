"""Things in the print, as meshes made of numbers (no files): a row is x y z, normal, colour, a place on the thing itself, material, id.
Materials: 0 plain, 1 robe, 2 head (its face is a drawing), 3 wood, 4 fish, 5 oar, 6 skin."""
import os, hashlib, tempfile
import numpy as np
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def srgb(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255.
INK, SKIN, ROBE, WHITE, WOOD, HAIR, OAR = map(srgb, ('#14243a', '#f3e6cd', '#27528a', '#f6ecd9', '#dfb872', '#1b2433', '#c99a58'))
def rot(ax, a):
    c, s = np.cos(a), np.sin(a); return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])


class M:
    """a mesh: V, F and what each vertex is"""
    def __init__(s, V, F, col=(1, 1, 1), mat=0, id=1, loc=None, N=None):
        s.V, s.F = np.asarray(V, float), np.asarray(F, np.int32); s.col, s.mat, s.id = col, mat, id; s.loc = s.V.copy() if loc is None else np.asarray(loc, float); s.N = normals(s.V, s.F) if N is None else N
    def at(s, R=None, t=(0, 0, 0), k=1.0, id=None, col=None):
        R = np.eye(3) if R is None else R; return M(s.V * k @ R.T + np.asarray(t), s.F, s.col if col is None else col, s.mat, s.id if id is None else id, s.loc, s.N @ R.T)


def normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); o = np.zeros_like(V)
    for j in range(3):
        for k in range(3): o[:, k] += np.bincount(F[:, j], n[:, k], len(V))
    return unit(o)


def pack(ms):
    """one buffer for all: (rows float32, faces int32)"""
    R, F, o = [], [], 0
    for m in ms: n = len(m.V); R.append(np.concatenate([m.V, m.N, np.broadcast_to(m.col, (n, 3)), m.loc, np.full((n, 1), m.mat), np.full((n, 1), m.id)], 1)); F.append(m.F + o); o += n
    return np.concatenate(R).astype('f4'), np.concatenate(F).astype('i4')


def grid(a, b, wrap=True):
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b if wrap else b - 1), indexing='ij'); k = (j + 1) % b if wrap else j + 1; p, q, r, s = i * b + j, i * b + k, (i + 1) * b + k, (i + 1) * b + j
    return np.concatenate([np.stack([p, q, r], -1).reshape(-1, 3), np.stack([p, r, s], -1).reshape(-1, 3)])


def spline(P, k):
    P = np.asarray(P, float); n = len(P); t = np.linspace(0, n - 1 - 1e-6, k); i = t.astype(int); u = (t - i)[:, None]; g = lambda j: P[np.clip(j, 0, n - 1)]; a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
    return .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - 3 * c + d - a) * u ** 3)


def tube(P, r, n=14, up=(0, 0, 1), **kw):
    """a round thing along P; r: (k,) or (k, 2) = side, up; both ends closed"""
    P = np.asarray(P, float); r = np.asarray(r, float); r = np.broadcast_to(r, (len(P),)) if r.ndim < 2 else r; r = np.stack([r, r], -1) if r.ndim == 1 else r; d0, d1 = unit(P[0] - P[1]), unit(P[-1] - P[-2]); P = np.concatenate([[P[0] + d0 * 1e-3], P, [P[-1] + d1 * 1e-3]]); r = np.concatenate([r[:1] * .02, r, r[-1:] * .02])
    T = unit(np.gradient(P, axis=0)); u = np.asarray(up, float); a = u - T[0] * (u @ T[0]); a = unit(a if np.linalg.norm(a) > .05 else np.array([1., 0, 0]) - T[0] * T[0][0]); N = [a]
    for i in range(1, len(P)): a = N[-1] - T[i] * (N[-1] @ T[i]); N.append(unit(a))
    N = np.array(N); B = np.cross(T, N); q = np.linspace(0, 2 * np.pi, n, endpoint=False); V = P[:, None] + B[:, None] * (np.cos(q)[None, :, None] * r[:, None, :1]) + N[:, None] * (np.sin(q)[None, :, None] * r[:, None, 1:]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    loc = np.stack([np.repeat(np.cos(q)[None], len(P), 0), np.repeat(s[:, None], n, 1), np.repeat(np.sin(q)[None], len(P), 0)], -1).reshape(-1, 3); return M(V.reshape(-1, 3), grid(len(P), n), loc=kw.pop('loc', loc), **kw)


def ball(c, r, n=24, **kw):
    a = np.linspace(0, np.pi, n // 2 + 1)[:, None]; b = np.linspace(0, 2 * np.pi, n, endpoint=False)[None]; N = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a) * np.ones_like(b)], -1).reshape(-1, 3); return M(N * np.asarray(r, float) + np.asarray(c, float), grid(n // 2 + 1, n)[:, ::-1], loc=N, N=unit(N / np.asarray(r, float)), **kw)


# ---- hands, carved out of distances --------------------------------------------------------------------------------
def cap(p, a, b, ra, rb): a, b = np.asarray(a, 'f4'), np.asarray(b, 'f4'); ab = b - a; h = np.clip(((p - a) @ ab) / max(float(ab @ ab), 1e-9), 0, 1); return np.linalg.norm(p - a - h[..., None] * ab, axis=-1) - (ra + (rb - ra) * h)
def su(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def box(p, c, h, r): q = np.abs(p - np.asarray(c, 'f4')) - (np.asarray(h, 'f4') - r); return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r


def carve(name, f, lo, hi, step):
    key = os.path.join(tempfile.gettempdir(), 'ah_%s_%s.npz' % (name, hashlib.md5(open(__file__, 'rb').read()).hexdigest()[:8]))
    if not os.path.exists(key):
        from skimage.measure import marching_cubes
        ax = [np.arange(a, b + step, step, 'f4') for a, b in zip(lo, hi)]; p = np.stack(np.meshgrid(*ax, indexing='ij'), -1); V, F, _, _ = marching_cubes(f(p), 0.0, spacing=(step,) * 3); V = V + np.asarray(lo); F = F[:, ::-1]; N = normals(V, F)
        if (f((V + N * step).astype('f4')) < f((V - N * step).astype('f4'))).mean() > .5: F = F[:, ::-1]
        np.savez(key, V=V, F=F)
    z = np.load(key); return z['V'], z['F'].astype(np.int32)


def fist(p):
    """a left hand round a shaft along x (radius .021) at the origin; the back of the hand looks up and away (+y, +z), the wrist comes from -y"""
    d = box(p, (0, -.030, .012), (.043, .036, .017), .014); k = [(-.036, .0088), (-.012, .0096), (.012, .0096), (.036, .0085)]
    for x, r in k:
        a = np.radians([118, 62, 5, -58, -118, -165]); R = np.array([.036, .037, .036, .034, .033, .033]) + (r - .009); P = [np.array([x * (1 - .05 * i), R[i] * np.cos(a[i]), R[i] * np.sin(a[i])]) for i in range(6)]; P[0] = np.array([x, -.018, .030]); f = 9.
        for i in range(5): f = np.minimum(f, cap(p, P[i], P[i + 1], r * (1.12 - .05 * i), r * (1.07 - .05 * i)))
        d = su(d, f, .005)
    t = np.minimum(cap(p, (.040, -.050, -.002), (.052, -.012, -.028), .0145, .0118), cap(p, (.052, -.012, -.028), (.034, .024, -.034), .0118, .0095)); d = su(d, t, .008); return su(d, cap(p, (0, -.045, .006), (0, -.105, -.004), .027, .025), .02)


def palm(p):
    """an open left hand, fingers up (+z), the palm towards +y"""
    d = box(p, (0, 0, .045), (.041, .014, .046), .013)
    for x, L, r, s in ((-.034, .062, .0082, -.30), (-.012, .078, .0092, -.08), (.012, .082, .0094, .10), (.034, .072, .0090, .28)):
        a = np.array([x, 0, .082]); b = a + L * .55 * np.array([np.sin(s), .05, np.cos(s)]); c = b + L * .5 * np.array([np.sin(s), .28, np.cos(s)]); d = su(d, np.minimum(cap(p, a, b, r * 1.1, r), cap(p, b, c, r, r * .85)), .006)
    d = su(d, np.minimum(cap(p, (.034, .004, .02), (.070, .012, .050), .0135, .0115), cap(p, (.070, .012, .050), (.088, .020, .082), .0115, .0092)), .010); return su(d, cap(p, (0, 0, .01), (0, 0, -.06), .025, .024), .02)


_H = {}
def hand(kind, right=False, fine=True):
    k = (kind, right, fine)
    if k not in _H:
        V, F = carve(kind + ('f' if fine else 'c'), *((fist, (-.075, -.125, -.06), (.085, .06, .065)) if kind == 'fist' else (palm, (-.08, -.04, -.09), (.11, .07, .20))), .0024 if fine else .006)
        for _ in range(6):                                           # the lattice's small steps out of the skin, else the ink sees creases there
            a = np.zeros_like(V); c = np.zeros(len(V))
            for i, j in ((0, 1), (1, 2), (2, 0)):
                for q in range(3): a[:, q] += np.bincount(F[:, i], V[F[:, j], q], len(V)) + np.bincount(F[:, j], V[F[:, i], q], len(V))
                c += np.bincount(F[:, i], minlength=len(V)) + np.bincount(F[:, j], minlength=len(V))
            V = .4 * V + .6 * a / np.maximum(c, 1)[:, None]
        if right: V = V * [-1, 1, 1]; F = F[:, ::-1]
        _H[k] = M(V, F, SKIN, 6)
    return _H[k]


# ---- the crew ------------------------------------------------------------------------------------------------------
def elbow(a, b, l1, l2, pole):
    d = b - a; n = np.linalg.norm(d); d = d / n; n = min(n, (l1 + l2) * .995); c = (l1 ** 2 - l2 ** 2 + n ** 2) / (2 * n); p = np.asarray(pole, float); p = unit(p - d * (p @ d)); return a + d * c + p * np.sqrt(max(l1 ** 2 - c ** 2, 1e-6))


def rower(base, i, lean=.9, turn=0., nod=0., look=0., hands=None, kind='fist', big=1.0, twist=0., headtilt=0., fine=False, hop=0., lift=0.):
    """one of the crew, sitting in the boat at `base`, looking forward (+y). lean: how far bent; turn: the head round to us (pi); hands: two places"""
    o = np.asarray(base, float) + [0, 0, hop]; I = i * 20; Z = rot('z', twist); hip = np.array([0, 0, .10]); ln = np.array([0, np.sin(lean), np.cos(lean)]); mid = hip + .30 * unit(ln * .6 + [0, 0, .55]); neck = mid + .30 * ln; P = spline([hip - [0, 0, .12], hip + [0, 0, .06], mid, neck - .05 * ln, neck + .03 * ln], 14); q = lambda v: v @ Z.T + o
    out = [tube(q(P), np.interp(np.linspace(0, 1, 14), [0, .2, .55, .82, .93, 1], [.27, .27, .25, .235, .12, .085])[:, None] * [1.08, .80], 22, up=(0, 1, .2), col=ROBE, mat=1, id=I + 1)]
    H = Z @ rot('x', -.35 * lean + nod) @ rot('z', turn) @ rot('y', headtilt); hc = q(neck + .16 * unit(ln + [0, .1, .9]) + [0, 0, .02 + lift]); r = .165 * big; hd = ball((0, 0, 0), (r * .90, r * .98, r * 1.10), 36, mat=2, id=I + 2, col=SKIN); hd = hd.at(H, hc); out.append(hd); hr = lambda v: np.asarray(v, float) * r @ H.T + hc
    out.append(tube(hr(spline([(0, -.80, .62), (0, -.62, 1.02), (0, -.2, 1.26), (0, .22, 1.22)], 9)), np.array([.10, .15, .17, .17, .16, .15, .14, .13, .10]) * r, 10, up=(1, 0, 0), col=HAIR, id=I + 3))          # the topknot, brought forward
    a = np.linspace(0, 2 * np.pi, 33); out.append(tube(hr(np.stack([.93 * np.sin(a), 1.01 * np.cos(a), .40 + .06 * np.cos(a)], 1)), (.095 + .02 * np.sin(a * 9)) * r, 8, col=WHITE, id=I + 4))                    # the twisted headband
    for s in (-1, 1): out.append(ball((0, 0, 0), (.10 * r, .16 * r, .25 * r), 12, col=SKIN, mat=6, id=I + 2).at(H, hr((s * .92, -.02, -.05))))
    if hands is not None:
        sh = [q(neck - .07 * ln + np.array([s * .22, 0, 0])) for s in (-1, 1)]
        for s, a, b, j in zip((-1, 1), sh, hands, (0, 1)):
            b = np.asarray(b, float); e = elbow(a, b, .30, .30, np.array([s * .9, -.3, -.6]) if kind == 'fist' else np.array([s * 1., -.1, -.25])); w = e + (b - e) * .74; out.append(tube(spline([a, a + (e - a) * .55, e, e + (w - e) * .5], 12), np.interp(np.linspace(0, 1, 12), [0, .5, 1], [.105, .115, .15]), 14, col=ROBE, mat=1, id=I + 6 + j)); out.append(tube([e + (w - e) * .3, w, b], [.045, .040, .034], 10, col=SKIN, mat=6, id=I + 10 + j)); f = unit(b - e)
            if kind == 'fist': y = f; x = unit(np.cross(y, [0, 0, 1.])); z = np.cross(x, y); h = hand('fist', s > 0, fine).at(np.stack([x, y, z], 1), b, 1.15, id=I + 10 + j)
            else: z = f; x = unit(np.cross(np.array([0, 1., 0]), z)); y = np.cross(z, x); h = hand('palm', s > 0, fine).at(np.stack([x, y, z], 1), b, 1.25, id=I + 10 + j)
            out.append(h)
    return out, hc, H, r


def fish(p, R, k, bend, id=900):
    """a red sea bream: a deep body, a tail, fins; `bend` its curve"""
    n = 26; u = np.linspace(0, 1, n); x = u - .45; y = bend * (.25 * np.sin((u - .3) * 3.2) * u); P = np.stack([x, y, 0 * u], 1); h = np.interp(u, [0, .06, .2, .4, .62, .82, .93, 1], [.02, .10, .20, .245, .18, .075, .05, .045]); w = np.interp(u, [0, .1, .3, .6, .9, 1], [.02, .07, .105, .07, .025, .02]); lo = None
    b = tube(P, np.stack([w, h], 1), 20, up=(0, 0, 1), col=srgb('#e8432e'), mat=4, id=id); q = np.concatenate([P[:1], P, P[-1:]]); b.loc = np.stack([np.repeat(np.concatenate([u[:1], u, u[-1:]])[:, None], 20, 1).ravel(), (b.V[:, 2] / .25), np.sign(b.N[:, 1])], 1)
    def fin(pts, id, c='#f2694a'):
        pts = np.asarray(pts, float); c0 = pts.mean(0); m = len(pts); V = np.concatenate([[c0 + [0, .012, 0]], pts, [c0 - [0, .012, 0]]]); F = [[0, 1 + i, 1 + (i + 1) % m] for i in range(m)] + [[m + 1, 1 + (i + 1) % m, 1 + i] for i in range(m)]; g = M(V, F, srgb(c), 4, id); g.loc = np.stack([V[:, 0] * 0 + 2 + V[:, 0], V[:, 2] / .25, V[:, 1] * 0], 1); return g
    e = P[-1]; d = unit(P[-1] - P[-3]); sw = lambda a, z, l: e + d * l * np.cos(a) + np.array([0, bend * .10 * abs(l) * 4, z]); s = [b, fin([e - d * .03, sw(0, .10, .10), sw(0, .23, .21), sw(0, .12, .15), sw(0, 0, .11), sw(0, -.12, .15), sw(0, -.23, .21), sw(0, -.10, .10)], id + 1), fin([(-.27, 0, .17), (-.20, 0, .33), (-.02, 0, .37), (.18, 0, .30), (.30, 0, .15), (.05, 0, .19)], id + 2), fin([(.05, 0, -.19), (.12, 0, -.30), (.24, 0, -.24), (.27, 0, -.12)], id + 3), fin([(-.13, .115, -.02), (.03, .20, .03), (.09, .21, -.06), (.0, .17, -.12)], id + 4)]
    return [m.at(R, p, k) for m in s]


# ---- the boat ------------------------------------------------------------------------------------------------------
def boat(id=600, y0=-3.2, y1=8.6):
    """an oshiokuri-bune: long, narrow, the bow lifted"""
    n, m = 60, 17; u = np.linspace(0, 1, n); y = y0 + (y1 - y0) * u; w = .82 * np.interp(u, [0, .2, .55, .8, .93, 1], [.80, .95, 1, .72, .34, .06]); z = .04 + 1.75 * np.clip((u - .55) / .45, 0, 1) ** 2.1; h = .46 + .25 * np.clip((u - .6) / .4, 0, 1); a = np.linspace(-1, 1, m); out = []
    for k, (off, up) in enumerate(((0., 1), (.055, -1))):
        X = (w + off)[:, None] * np.sign(a) * np.abs(a) ** .8; Z = (z - off)[:, None] + (h + off)[:, None] * np.clip((np.abs(a) - .42) / .58, 0, 1) ** 1.25; V = np.stack([X, np.repeat(y[:, None], m, 1), Z], -1).reshape(-1, 3); F = grid(n, m, False); out.append(M(V, F if up < 0 else F[:, ::-1], WOOD, 3, id + k, loc=np.stack([np.repeat(a[None], n, 0).ravel(), V[:, 1], np.full(len(V), k)], 1)))
    for s in (-1, 1): out.append(tube(np.stack([s * (w + .02), y, z + h + .01], 1)[::2], [[.05, .04]] * 30, 8, col=srgb('#b9833f'), mat=3, id=id + 3 + (s > 0)))
    for yy in (.75, 2.05, 3.35, 4.65): x = .80; out.append(tube([(-x, yy, .33), (x, yy, .33)], [[.09, .025]] * 2, 8, up=(0, 0, 1), col=srgb('#c8964e'), mat=3, id=id + 6))
    P = np.stack([0 * y, y, z + h], 1)[-1]; out.append(tube(spline([P + [0, -.35, -.05], P + [0, 0, .15], P + [0, .22, .42]], 8), np.linspace(.09, .05, 8), 10, col=srgb('#b9833f'), mat=3, id=id + 7)); return out


def oar(a, b, id):
    """a shaft from a to b and a flat blade at b's end"""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; return [tube([a, a + d * .6, a + d * .85, b], [[.021, .021], [.023, .023], [.09, .018], [.10, .012]], 12, col=OAR, mat=5, id=id)]


# ---- the claws of foam: in the wave's own places (y, d past the lip, h inward) ---------------------------------------
def claws(L=24., seed=4):
    """rows: y, d, h, normal (3), shade, id, size-for-writhing"""
    r = np.random.default_rng(seed); R, F, o = [], [], 0; k = 0
    def finger(y, d, h, ang, sp, ln, rad, hook, depth):
        nonlocal o, k
        n, m = 15, 10; P = [np.array([y, d, h])]; a = ang; st = ln / (n - 1)
        for i in range(n - 1): a += hook * (.35 + 1.5 * (i / n)) / n; P.append(P[-1] + st * np.array([sp * (1 - .6 * i / n), np.cos(a), np.sin(a)]))
        P = np.array(P); u = np.linspace(0, 1, n); t = tube(P, rad * (1 - u ** 1.5 * .93) * (1 + .18 * np.sin(u * 7)), m, up=(1, 0, 0)); k += 1; q = len(t.V); R.append(np.concatenate([t.V, t.N, np.repeat(np.concatenate([[0], u, [1]]), m)[:, None], np.full((q, 1), k), np.full((q, 1), r.random())], 1)); F.append(t.F + o); o += q
        if depth:
            for j in range(3): i = 3 + 2 * j + r.integers(0, 2); finger(*P[min(i, n - 2)], a - hook * (.75 - .2 * j) + r.uniform(-.5, .3), sp + r.uniform(.35, .8) * r.choice([-1, 1]), ln * r.uniform(.34, .5), rad * (.62 - .10 * j), hook * r.uniform(.9, 1.3), 0)
    y = 0.
    while y < L:                                                     # few and big, like his: a hand of claws, a small one behind it, and the round foam they grow out of
        s = r.uniform(.8, 1.35); finger(y, -.35 * s, r.uniform(-.05, .15), r.uniform(-.1, .3), r.uniform(-.25, .25), 2.7 * s, .34 * s, r.uniform(2.5, 3.5), 1)
        finger(y + r.uniform(.2, .5), -1.3 - r.random() * .7, .10, r.uniform(.5, .9), r.uniform(-.5, .5), 1.5 * s, .24 * s, r.uniform(1.9, 2.7), 1)
        for _ in range(3): c = (y + r.uniform(-.5, .5), r.uniform(-1.9, .1), r.uniform(-.05, .10)); b = ball(c, r.uniform(.22, .46) * np.array([1, 1, .7]), 14); k += 1; q = len(b.V); R.append(np.concatenate([b.V, b.N, np.zeros((q, 1)) + .15, np.full((q, 1), k), np.full((q, 1), r.random())], 1)); F.append(b.F + o); o += q
        y += .98 * s
    return np.concatenate(R).astype('f4'), np.concatenate(F).astype('i4')
