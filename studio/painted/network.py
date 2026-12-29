"""The night forest, what runs under it, and who speaks for it: an old, kind, slightly smug mushroom the size of a bus stop. (Somebody to talk to. Never food, never something to take.)
What it claims: plants and fungi have been trading underground for 407 million years at least (fossil roots with fungus in them, the Rhynie chert). It does not say that trees talk through it: that is not shown (Karst and others, 2023)."""
import numpy as np
from kit import *
from cast import Guy, eye, lids
from dinner import Folk

UV, UV2, LILA, BONE, ACID, DARK = rgb('#4a18c0'), rgb('#7a2cf0'), rgb('#b98aff'), rgb('#f4ead6'), rgb('#b6ff2e'), rgb('#1c0a4e')


# ---- threads -----------------------------------------------------------------------------------------------------------
class Web:
    """Points joined to their neighbours by thin living lines; light runs along them."""
    def __init__(s, P, k=3, r=.018, seed=1, wig=.12, col=ACID, far=1e9, square=False, n=9, m=5, S=.4):
        from scipy.spatial import cKDTree
        rg = np.random.default_rng(seed); P = np.asarray(P, float); s.P = P; _d, I = cKDTree(P).query(P, k + 1); E = {(min(a, b), max(a, b)) for a in range(len(P)) for b in I[a][1:] if np.linalg.norm(P[a] - P[b]) < far}; s.E = sorted(E); V, D, Q, A = [], [], [], []; t = np.linspace(0, 1, n)
        for i, (a, b) in enumerate(s.E):
            p, q = P[a], P[b]; L = np.linalg.norm(q - p)
            if square: c = np.array([q[0], p[1], (p[2] + q[2]) / 2]) if i % 2 else np.array([p[0], q[1], (p[2] + q[2]) / 2]); X = np.where(t[:, None] < .5, mix(p, c, np.minimum(t * 2, 1)[:, None]), mix(c, q, np.maximum(t * 2 - 1, 0)[:, None]))
            else: w = rg.normal(size=(2, 3)) * wig * L; X = p + (q - p) * t[:, None] + w[0] * np.sin(np.pi * t)[:, None] + w[1] * np.sin(2 * np.pi * t)[:, None] * .5
            rr = r * rg.uniform(.6, 1.5) * (1 + .5 * np.abs(2 * t - 1) ** 3); v, d = sweep(X + rg.normal(size=(n, 3)) * 1e-5, rr, m); V.append(v); D.append(d); Q.append(np.repeat(t * L, m) + rg.uniform(0, 6)); A.append(np.repeat(np.linalg.norm(X, axis=1), m))
        F = grid_faces(n, m, True); s.m = Mesh(np.concatenate(V), np.concatenate([F + i * n * m for i in range(len(V))]), col, unit(np.concatenate(D) + 1e-9), S); s.q = np.concatenate(Q); s.far = np.concatenate(A)
    def pose(s, t, on=1., speed=2.2, gap=3.2, base=.35, peak=2.2, col=None):
        """on: how lit, a number or one a vertex."""
        w = ((s.q - speed * t) % gap) / gap; e = (base + peak * np.exp(-((w - .5) / .10) ** 2)) * on; c = s.m.C if col is None else np.broadcast_to(col, s.m.C.shape); return Mesh(s.m.V, s.m.F, mix(c, BONE, np.clip(e * .22, 0, .55)[:, None] if np.ndim(e) else min(.5, e * .2)), s.m.D, s.m.S, e)


# ---- the forest --------------------------------------------------------------------------------------------------------
def lay(x, y): return .16 * np.sin(.7 * x + 1.2 * np.sin(.5 * y)) + .12 * np.sin(1.1 * y + .6 * x) + .02 * np.hypot(x, y)
class Forest:
    def __init__(s, seed=4):
        r = np.random.default_rng(seed); n = 90; g = np.linspace(-11, 11, n); X, Y = np.meshgrid(g, np.linspace(-6, 20, n + 10), indexing='ij'); P = np.stack([X, Y, lay(X, Y)], -1).reshape(-1, 3); q = noise(P, 1.7); C = mix(rgb('#2a0f7a'), rgb('#4c1cb8'), sm(-.5, .5, q)[:, None]); C = mix(C, rgb('#1c5a6a'), (.6 * sm(.3, .8, noise(P, 2.9, 4)))[:, None]); C = mix(C, LILA, (.45 * sm(.55, .9, noise(P, 4.3, 7)))[:, None]); s.ground = Mesh(P, grid_faces(n, n + 10), C, unit(np.stack([np.cos(q * 4), np.sin(q * 4), 0 * q], 1) + 1e-6), 1.05, .05)
        o, s.T = [], []
        for i in range(30):
            for _ in range(50):
                x, y = r.uniform(-8.5, 8.5), r.uniform(-1.5, 17)
                if (abs(x) > 1.9 + .10 * max(0, 4 - y) or y > 9) and all(np.hypot(x - a, y - b) > 1.35 for a, b, _c in s.T) and np.hypot(x - 1.3, y - 1.6) > 2.6: break
            R = r.uniform(.22, .52); s.T.append((x, y, R)); h = r.uniform(9, 13); k = np.linspace(0, 1, 16); z0 = lay(x, y) - .1; px = x + .35 * np.sin(k * 4 + i) * k; py = y + .3 * np.cos(k * 3 + 2 * i) * k; rr = R * (1 - .55 * k) * (1 + 1.1 * np.exp(-k * 26)); m = 16; V, D = sweep(np.stack([px, py, z0 + h * k ** 1.5], 1), rr, m); a = np.tile(np.arange(m) * 2 * np.pi / m, 16); V[:, :2] += (V[:, :2] - np.repeat(np.stack([px, py], 1), m, 0)) * (.16 * np.sin(5 * a + i) * np.exp(-np.repeat(k, m) * 5))[:, None]; C = mix(rgb('#35108f'), rgb('#6d2be0'), (.5 + .5 * np.sin(a * 4 + i + 3 * np.repeat(k, m)))[:, None]); C = mix(C, BONE * .8, (.5 * sm(.72, .98, np.sin(a * 3 + 9 * np.repeat(k, m) + i)))[:, None]); o.append(Mesh(V, grid_faces(16, m, True), C, D, .95))
            for j in range(5): b = j * 1.257 + r.uniform(0, .8); L = R * r.uniform(2.4, 4.2); tt = np.linspace(0, 1, 7); rx, ry = x + np.cos(b + .5 * tt) * (R * .7 + L * tt), y + np.sin(b + .5 * tt) * (R * .7 + L * tt); o.append(tube(np.stack([rx, ry, lay(rx, ry) + .10 * (1 - tt) ** 2], 1), .13 * R / .4 * (1 - .85 * tt) + .012, rgb('#5a22cc'), 7, .7))
        s.trees = join(o); P = [(0., -.6)] + [(1.3, 1.6)] * 1 + [(a, b) for a, b, _r in s.T] + [(r.uniform(-7, 7), r.uniform(-3.5, 13)) for _ in range(330)]; P = np.array(P); s.web = Web(np.stack([P[:, 0], P[:, 1], lay(P[:, 0], P[:, 1]) + .035], 1), 4, .011, 2, .16, far=3.2)
        a = np.linspace(0, np.pi, 46)[:, None]; b = np.linspace(0, 2 * np.pi, 80, endpoint=False)[None]; N = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a) + 0 * b], -1).reshape(-1, 3); f = N * 3; q = noise(f, 1.1, 2); C = mix(rgb('#150848'), rgb('#3a15a0'), sm(-.4, .6, q)[:, None]); C = mix(C, rgb('#8a3cff'), (.7 * sm(.4, .85, noise(f, 1.9, 6)))[:, None]); C = mix(C, rgb('#9adf3a'), (.55 * sm(.62, .92, noise(f, 2.6, 3)))[:, None]); e = 1e-2; g_ = np.stack([(noise(f + e * np.eye(3)[i], 1.1, 2) - q) / e for i in range(3)], 1); s.dome = Mesh(N * 30 + [0, 5, -2], grid_faces(46, 80, True), C, unit(np.cross(N, g_) + 1e-6), 1.25, .55)
        P = np.array([d * 28 + np.array([0, 5, -2]) for d in unit(np.stack([r.uniform(-1, 1, 60), r.uniform(-.2, 1, 60), r.uniform(.25, 1, 60)], 1))]); s.stars = join([ball(p, r.uniform(.07, .20), BONE, 7, .5, 2.4) for p in P]); s.kids = join([toadstool((x, y, lay(x, y) - .02), h) for x, y, h in ((-1.25, -.2, .34), (-1.5, .1, .22), (.62, -1.3, .20), (-.75, -1.5, .15), (2.6, -.4, .42), (-2.2, 1.2, .55), (2.9, .1, .26), (-.9, 2.8, .36), (.2, 3.6, .30))])
    def pose(s, t, on=1., sky=True, **k): return [s.ground, s.trees, s.web.pose(t, on, **k), s.kids] + ([s.dome, s.stars] if sky else [])
def toadstool(p, h, E=.5):
    a = np.linspace(0, np.pi / 2, 7)[:, None]; b = np.linspace(0, 2 * np.pi, 16, endpoint=False)[None]; X = np.stack([.42 * h * np.cos(a) * np.cos(b), .42 * h * np.cos(a) * np.sin(b), h * .82 + .30 * h * np.sin(a) + 0 * b], -1).reshape(-1, 3); return join([Mesh(X, grid_faces(7, 16, True), LILA, (0, .3, 1), .5, E * .5), tube([(0, 0, 0), (.03 * h, 0, h * .5), (0, 0, h * .85)], (.08 * h, .06 * h, .05 * h), BONE, 8, .4, E=.15), ball((0, 0, h * .81), (.37 * h, .37 * h, .02 * h), ACID, 14, .4, E * 2)]).at(None, p)


# ---- the old one -------------------------------------------------------------------------------------------------------
def _elder(p):
    """Its face (1 = 0.55 m): a stem that has been leaned on by weather until it had a nose."""
    x = np.abs(p[..., 0]); q = np.stack([x, p[..., 1], p[..., 2]], -1); r = np.hypot(p[..., 0], p[..., 1]); d = (r - (.98 + .10 * np.sin(1.6 * p[..., 2] + .5) + .16 * np.clip(-p[..., 2] - 1.2, 0, 2) ** 1.5 + 1.0 * np.clip(p[..., 2] - 1.35, 0, 1.1) ** 1.8 + .012 * np.sin(np.arctan2(p[..., 1], p[..., 0]) * 18))) * .85; d = np.maximum(d, np.abs(p[..., 2] + .1) - 3.1)
    d = su(d, cap(q, (.16, -.98, .62), (.66, -.76, .52), .15), .18); d = su(d, ell(q, (.52, -.74, -.12), (.32, .28, .26)), .20); d = sd(d, ell(q, (.40, -1.10, .28), (.29, .26, .20)), .14); n = cap(p, (0, -.95, .40), (.04, -1.34, -.12), .13, .25); n = su(n, ell(q, (.24, -1.12, -.20), (.17, .18, .14)), .08); d = su(d, n, .12)
    d = su(d, ell(p, (0, -.80, -.62), (.52, .34, .34)), .18); d = su(d, cap(q, (0, -1.13, -.50), (.42, -.94, -.54), .075, .045), .05); d = su(d, cap(q, (0, -1.10, -.70), (.38, -.94, -.62), .095, .045), .05); return sd(d, ell(q, (0, -1.0, -.60), (.42, .50, .030)), .02)


class Elder:
    K = .55
    def __init__(s):
        V, F = carve(_elder, (-2.4, -2.4, -3.3), (2.4, 2.4, 3.15), .06, 'elder'); s.V, s.F = V, F; x, y, z = V.T; ax = np.abs(x); a = np.arctan2(y, x); C = mix(BONE, rgb('#cdb8f0'), (.5 + .5 * np.sin(a * 18))[:, None] * .5); C = mix(C, rgb('#9a78e0'), (.55 * sm(-.6, -2.6, z) + .4 * sm(1.2, 2.4, z))[:, None]); C = mix(C, rgb('#e6c0ff'), (.6 * np.exp(-((ax - .55) / .25) ** 2 - ((z + .1) / .2) ** 2) * (y < -.4))[:, None]); C = mix(C, LILA, (.7 * np.exp(-(x / .25) ** 2 - ((z + .1) / .22) ** 2) * (y < -1.0))[:, None]); lp = np.maximum(np.exp(-((ax / .42) ** 4 + ((z + .50 + .05 * ax) / .06) ** 2)), np.exp(-((ax / .38) ** 4 + ((z + .69 - .1 * ax) / .075) ** 2))) * (y < -.85); C = mix(C, rgb('#8a4ad8'), (.8 * lp)[:, None]); C[(np.abs(z + .60) < .05) & (ax < .43) & (y > -.98) & (y < -.4)] = rgb('#1a0638'); C = mix(C, rgb('#8fd83a'), (.5 * sm(.45, .9, noise(V, 2.7, 9)) * (y > -.5))[:, None])
        n = np.zeros_like(V); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); [np.add.at(n, F[:, i], fn) for i in range(3)]; n = unit(n); D = np.stack([.1 * x, 0 * x, -1 + 0 * z], 1); near = np.exp(-((ax / .6) ** 2 + ((z + .6) / .26) ** 2))[:, None] * (y < -.5)[:, None]; D = mix(D, np.stack([1 + 0 * x, 0 * x, -.4 * x], 1), near); s.C, s.D, s.S = C, unit(D - n * (D * n).sum(1, keepdims=True) + 1e-6), .78 - .2 * near[:, 0]
        nt, nr = 72, 22; th = np.linspace(0, 2 * np.pi, nt, endpoint=False)[None]; k = np.linspace(0, 1, nr)[:, None]; R = 4.7; lip = 1 + .035 * np.sin(5 * th) + .02 * np.sin(9 * th + 1); rr = R * np.sin(k * np.pi / 2) ** .92 * lip; zz = 2.35 + 1.75 * np.cos(k * np.pi / 2) ** .8 - .35 * k ** 6 + .06 * np.sin(5 * th) * k; X = np.stack([rr * np.cos(th), rr * np.sin(th), zz], -1).reshape(-1, 3); C = mix(rgb('#5a1fd8'), rgb('#8f3cff'), sm(-.5, .5, noise(X, 1.3))[:, None]); C = mix(C, rgb('#2a0a86'), (.6 * np.repeat(k[:, 0] ** 5, nt))[:, None]); rg = np.random.default_rng(3); s.spots = []
        for i in range(34): a, q = rg.uniform(0, 6.28), rg.uniform(.10, .93); c = np.array([R * np.sin(q * np.pi / 2) ** .92 * np.cos(a), R * np.sin(q * np.pi / 2) ** .92 * np.sin(a), 2.35 + 1.75 * np.cos(q * np.pi / 2) ** .8]); C = mix(C, BONE, sm(1., .82, np.linalg.norm(X - c, axis=1) / rg.uniform(.18, .48))[:, None])
        top = Mesh(X, grid_faces(nr, nt, True), C, unit(np.stack([X[:, 0], X[:, 1], -.6 * np.hypot(X[:, 0], X[:, 1])], 1) + 1e-6), 1.0); o = []; ng = 36
        for i in range(ng): a = 2 * np.pi * i / ng; r0 = np.linspace(.9, R * .97, 8); u = np.array([np.cos(a), np.sin(a)]); w = np.array([-u[1], u[0]]); zt = 2.32 + .10 * (1 - r0 / R) - .55 * (r0 / R) ** 6; dp = .42 * np.sin(np.pi * np.clip(r0 / R, .06, .98)) ** .7; V2 = np.concatenate([np.stack([u[0] * r0 + sg * w[0] * .05, u[1] * r0 + sg * w[1] * .05, zt - dp * q], 1) for sg in (-1, 1) for q in (0, 1)]); f = []; [f.extend(grid_faces(2, 8) + 16 * h) for h in (0, 1)]; o.append(Mesh(V2, np.array(f), [ACID, mix(LILA, BONE, .4)][i % 2], (u[0], u[1], 0), .6, .28))
        und = np.stack([np.linspace(.6, R * .985, 9)[:, None] * np.cos(th), np.linspace(.6, R * .985, 9)[:, None] * np.sin(th), 2.36 - .55 * (np.linspace(.6, R * .985, 9)[:, None] / R) ** 6 + 0 * th], -1).reshape(-1, 3); s.capm = join([top, Mesh(und, grid_faces(9, nt, True)[:, ::-1], mix(rgb('#0f1a3a'), rgb('#1f4a2a'), sm(1.0, 4.0, np.hypot(und[:, 0], und[:, 1]))[:, None]), unit(und * (1, 1, 0) + 1e-6), 1.0, .02)] + o); r = np.linspace(1.0, 1.25, 2); s.ring = tube(np.stack([1.14 * np.cos(np.linspace(0, 6.283, 30)), 1.14 * np.sin(np.linspace(0, 6.283, 30)), 1.28 + .05 * np.sin(np.linspace(0, 6.283, 30) * 7)], 1), np.array([[.10, .16]] * 30), LILA, 8, .7, caps=False)
    def pose(s, t, at=(0, 0, 0), yaw=0., jaw=0., wide=0., lid=.5, low=.3, gaze=(0, 0), smile=.35, brow=0., tilt=0., nod=0., k=1., glow=1., puff=0.):
        V = s.V.copy(); x, y, z = V.T; zm = -.60; ax = np.abs(x); w = sm(zm + .005, zm - .015, z) * sm(.75, .45, ax) * sm(.0, -.6, y) * sm(-1.7, -1.05, z); a = (-.045 + .34 * jaw) * w; yy, zz = y + .1, z + .35; V[:, 1] = -.1 + yy * np.cos(a) + zz * np.sin(a); V[:, 2] = -.35 + zz * np.cos(a) + yy * np.sin(a); m = np.exp(-((ax / .55) ** 4 + ((z - zm) / .26) ** 2)) * (y < -.6); V[:, 0] *= 1 + m * (.14 * wide - .05 * jaw); cor = np.exp(-(((ax - .42) / .15) ** 2 + ((z - zm) / .18) ** 2)) * (y < -.6); V[:, 2] += cor * .13 * smile; bend = lambda q: q + np.stack([.05 * np.sin(.8 * t) * (q[:, 2] + 3.2) ** 2 * .06 + tilt * (q[:, 2] + 3.2) * .3, -nod * np.maximum(q[:, 2] + 3.2, 0) * .3, 0 * q[:, 0]], 1); o = [Mesh(V, s.F, s.C, s.D, s.S), s.ring]
        tt = np.linspace(0, 1, 12); r = np.random.default_rng(6)
        for i in range(34): bx = r.uniform(-.62, .62); L = r.uniform(.5, 1.35) * (1 - .5 * abs(bx)); y0 = -1.0 - .10 * np.cos(bx * 2) + .30 * bx * bx; o.append(tube(np.stack([bx + .10 * np.sin(tt * 5 + i + .9 * t) * tt, y0 - .16 * np.sin(tt * 2.5) + .05 * np.sin(tt * 6 + 2 * i), -.80 - .10 * abs(bx) - L * tt - .10 * jaw], 1), .030 * (1 - .8 * tt), mix(BONE, ACID, .25 + .6 * r.random()), 5, .4, E=.35 * glow))
        for sg in (-1, 1):
            c = np.array([sg * .40, -.86, .27]); o += eye(c, .27, gaze[0], gaze[1], rgb('#7ad81e'), .56, .34, BONE, slot=False); u = mix(-.30, .80, lid) + .2 * gaze[1]; l = mix(-.30, -.62, low); o += lids(c, .27, max(u, l + .01), l, 0, 21, 9, 1.5, mix(BONE, LILA, .55), rgb('#4a1a9a'), tilt=sg * .10); q = np.linspace(0, 1, 9); o.append(tube(np.stack([sg * (.12 + .62 * q), -1.14 + .32 * q ** 1.6, .66 + .10 * brow + .10 * np.sin(q * 3) - .16 * q ** 2], 1), np.stack([.06 + 0 * q, .10 * np.sin(np.pi * (.15 + .8 * q))], -1), mix(BONE, ACID, .15), 8, .4))
        c = s.capm.at(rot('y', .02 * np.sin(.8 * t) + tilt * .3) @ rot('x', nod * .3), (0, 0, 0), 1 + .02 * puff); c.E = c.E * glow; m = join(o + [c]); m.V = bend(m.V); return m.at(rot('z', yaw), np.asarray(at, float) + [0, 0, 3.0 * s.K * k], s.K * k)


# ---- him ---------------------------------------------------------------------------------------------------------------
def hair_sam(p):
    d = ell(p, (0, .16, .46), (.94, 1.04, .88)); d = np.maximum(d, -(p[..., 2] - (.46 - .62 * (p[..., 1] + .55)))); d = np.maximum(d, -(p[..., 1] + .90)); r = np.random.default_rng(12)
    for _ in range(70):
        a, e = r.uniform(-2.7, 2.7), r.uniform(.0, 1.4); c = np.array([.96 * np.sin(a) * np.cos(e), .16 - 1.02 * np.cos(a) * np.cos(e), .50 + .94 * np.sin(e)])
        if c[2] > .58 - .62 * (c[1] + .5): d = su(d, np.linalg.norm(p - c.astype('f4'), axis=-1) - r.uniform(.11, .17), .05)
    return d
class Sam(Folk):
    """A puffer jacket, a backpack, one bar."""
    GLASS = None
    def cloth(s, X, C): q = np.sin(X[..., 2] * 46); X *= 1.; return mix(C * (.72 + .28 * sm(-.9, .2, q))[..., None], ACID * .8, (np.abs(np.arctan2(X[..., 0], -X[..., 1])) < .06)[..., None])
def sam(): return Sam(name='sam', skin=rgb('#a8714a'), blush=rgb('#9c5f42'), hair=rgb('#160a20'), sheen=rgb('#6a3cff'), coat=rgb('#f0e4d0'), coat2=rgb('#ffffff'), coatd=rgb('#8adf1e'), iris=rgb('#5a3418'), hairf=hair_sam, build=1.12, head=(1.02, 1., .97), lip=rgb('#8f5048'), bag=.5, stub=.25)
def phone(on=1., bars=1):
    o = [box((0, 0, 0), (.045, .007, .09), rgb('#120632'), .4), box((0, -.0085, 0), (.040, .001, .083), mix(UV2, LILA, .5), .4, .8 * on, D=(1, 0, 0), sub=2)]
    for i in range(4): h = .010 + .010 * i; o.append(box((-.022 + .0145 * i, -.0108, -.03 + h), (.0048, .0008, h), ACID if i < bars else rgb('#2a1080'), .22, 3. * on if i < bars else .3))
    return join(o)
