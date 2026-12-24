"""The toys of `shadowplay`, carved here from distance fields (smooth unions of tapered rods and eggs), painted per vertex. Pure numpy.

    V, F, col, rough, metal = toys.make('horse')          # z up, turns about the z axis, facing +x; colours linear 0..1
    toys.flip(V, F)                                       # the same toy seen in a mirror (depth reversed): see silhouette()

silhouette(): the shadow in level, parallel light travelling along y keeps only x and z. Turn a toy by +a, and its depth-mirrored twin by -a:
x and z of every point are the same, so the two shadows are the same picture and nothing in it can say which way the toy turns."""
import math
import numpy as np
from tex import rgb

TAU = 2 * math.pi


def lin(h): c = rgb(h) if isinstance(h, str) else np.asarray(h, np.float32); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).astype(np.float32)


# ---- distance fields: functions of an (N, 3) array
def rod(a, b, ra, rb):
    a, b = np.array(a, np.float32), np.array(b, np.float32); d = b - a; L = float(d @ d) + 1e-9
    def f(P): t = np.clip(((P - a) @ d) / L, 0, 1); return np.linalg.norm(P - a - t[:, None] * d, axis=1) - (ra + (rb - ra) * t)
    return f


def egg(c, r, tilt=0.0, about='y'):
    c, r = np.array(c, np.float32), np.array(r, np.float32); k, s = math.cos(tilt), math.sin(tilt)
    def f(P):
        q = P - c
        if tilt:
            i, j = {'y': (0, 2), 'x': (1, 2), 'z': (0, 1)}[about]; q = q.copy(); u, v = q[:, i] * k + q[:, j] * s, -q[:, i] * s + q[:, j] * k; q[:, i], q[:, j] = u, v
        m = np.linalg.norm(q / r, axis=1); n = np.linalg.norm(q / (r * r), axis=1) + 1e-9; return m * (m - 1) / n
    return f


def chain(pts, rad): return [rod(pts[k], pts[k + 1], rad[k], rad[k + 1]) for k in range(len(pts) - 1)]


def curve(ctrl, rad, n=14):
    """A smooth tapered tube through control points."""
    c = np.array(ctrl, float); t = np.linspace(0, len(c) - 1, n); i = np.minimum(t.astype(int), len(c) - 2); f = (t - i)[:, None]
    p = lambda k: c[np.clip(k, 0, len(c) - 1)]; q = .5 * (2 * p(i) + (p(i + 1) - p(i - 1)) * f + (2 * p(i - 1) - 5 * p(i) + 4 * p(i + 1) - p(i + 2)) * f ** 2 + (3 * p(i) - p(i - 1) - 3 * p(i + 1) + p(i + 2)) * f ** 3)
    rods = chain(q, np.interp(t, np.arange(len(rad)) * (len(c) - 1) / (len(rad) - 1), rad)); return [lambda P: np.minimum.reduce([g(P) for g in rods])]      # one field: blending its pieces would bead it


def blend(fs, k=.06):
    def f(P):
        d = fs[0](P)
        for g in fs[1:]: e = g(P); h = np.clip(.5 + .5 * (d - e) / k, 0, 1); d = d * (1 - h) + e * h - k * h * (1 - h)
        return d
    return f


def both(fs):      # and the same on the other side
    m = np.array([1, -1, 1], np.float32); return list(fs) + [(lambda g: lambda P: g(P * m))(g) for g in fs]


def cut(f, g, grow=0.0): return lambda P: np.maximum(f(P) - grow, g(P))
def minus(f, g): return lambda P: np.maximum(f(P), -g(P))
def slab(axis, lo, hi): return lambda P: np.maximum(lo - P[:, axis], P[:, axis] - hi)


def turned(profile):
    """A shape from the lathe: [(radius, z), ...] from bottom to top, outside only."""
    p = np.array(profile, np.float32)
    def f(P):
        r = np.hypot(P[:, 0], P[:, 1]); z = P[:, 2]; d = np.full(len(P), 1e9, np.float32)
        q = np.concatenate([[[0, p[0, 1]]], p, [[0, p[-1, 1]]]])
        for a, b in zip(q[:-1], q[1:]): e = b - a; t = np.clip(((r - a[0]) * e[0] + (z - a[1]) * e[1]) / (e @ e + 1e-12), 0, 1); d = np.minimum(d, np.hypot(r - a[0] - t * e[0], z - a[1] - t * e[1]))
        ins = (r < np.interp(z, p[:, 1], p[:, 0])) & (z > p[0, 1]) & (z < p[-1, 1]); return np.where(ins, -d, d)
    return f


def skin(f, lo, hi, step):
    """The surface of a field as quads (surface nets): coarse blocks first, fine cells only where the surface runs."""
    lo = np.array(lo, np.float32); n = np.ceil((np.array(hi) - lo) / step).astype(int) + 1; B = 8; nb = n // B + 1
    g = np.stack(np.meshgrid(*[np.arange(k) for k in nb], indexing='ij'), -1).reshape(-1, 3); near = np.abs(f(lo + (g + .5).astype(np.float32) * B * step)) < B * step * 1.5
    D = np.full(tuple(nb * B + 1), 1e3, np.float32); o = np.stack(np.meshgrid(*[np.arange(B + 1)] * 3, indexing='ij'), -1).reshape(-1, 3)
    for k in range(0, int(near.sum()), 64):
        b = g[near][k:k + 64]; I = (b[:, None] * B + o[None]).reshape(-1, 3); D[I[:, 0], I[:, 1], I[:, 2]] = f(lo + I.astype(np.float32) * step)
    known = D < 999; s = D < 0; C = np.zeros(tuple(k - 1 for k in D.shape), np.int8); ok = np.ones(C.shape, bool); c8 = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]; sl = lambda a, i: slice(i, a - 1 + i)
    for i, j, k in c8: q = (sl(D.shape[0], i), sl(D.shape[1], j), sl(D.shape[2], k)); C += s[q]; ok &= known[q]
    cell = np.argwhere((C > 0) & (C < 8) & ok); idx = np.full(C.shape, -1, np.int64); idx[tuple(cell.T)] = np.arange(len(cell)); acc = np.zeros((len(cell), 3), np.float32); cnt = np.zeros(len(cell), np.float32)
    for a in c8:
        for ax in range(3):
            if a[ax]: continue
            b = list(a); b[ax] = 1; da = D[tuple((cell + a).T)]; db = D[tuple((cell + b).T)]; x = (da < 0) != (db < 0); t = np.where(x, da / np.where(x, da - db, 1), 0); p = np.array(a, np.float32) + t[:, None] * np.eye(3, dtype=np.float32)[ax]; acc[x] += p[x]; cnt[x] += 1
    V = lo + (cell + acc / cnt[:, None]) * step; F = []
    for ax in range(3):
        u, v = [(1, 2), (2, 0), (0, 1)][ax]; e = np.eye(3, dtype=int); q = [slice(None)] * 3; q2 = list(q); q[ax] = slice(0, -1); q2[ax] = slice(1, None); w = np.argwhere((s[tuple(q)] != s[tuple(q2)]) & known[tuple(q)] & known[tuple(q2)])
        w = w[(w[:, u] > 0) & (w[:, v] > 0) & (w[:, u] < C.shape[u]) & (w[:, v] < C.shape[v]) & (w[:, ax] < C.shape[ax])]; Q = np.stack([idx[tuple((w - m).T)] for m in (e[u] * 0, e[u], e[u] + e[v], e[v])], 1); inside = s[tuple(w.T)]; Q[~inside] = Q[~inside][:, ::-1]; F.append(Q[(Q >= 0).all(1)])
    return V.astype(np.float32), np.concatenate(F)


def normals(f, V, h=.004): return (lambda g: g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9))(np.stack([f(V + h * e) - f(V - h * e) for e in np.eye(3, dtype=np.float32)], 1))


# ---- paint
def grain(V, dark, mid, light, k=15.0, seed=0):
    """Solid wood: rings round a slanting heart, so a carved shape shows real contour lines."""
    r = np.hypot(V[:, 2] * 1.0 + .10 * V[:, 0] - 1.9 + .06 * np.sin(V[:, 0] * 2.1 + seed), V[:, 1] * 1.0 + .35); r = r + .012 * np.sin(V[:, 0] * 5 + V[:, 1] * 7) + .006 * np.sin(V[:, 0] * 13 + 2 * V[:, 2]); p = np.mod(r * k, 1); late = np.clip((p - .3) / .6, 0, 1) ** 2 * np.clip((1 - p) / .1, 0, 1)
    rg = np.random.default_rng(seed); fib = np.zeros(len(V)); 
    for _ in range(14): a, b, c = rg.normal(0, 3), rg.normal(0, 60), rg.normal(0, 60); fib += np.sin(a * V[:, 0] + b * V[:, 1] + c * V[:, 2] + rg.uniform(0, 6))
    t = np.clip(.60 - .30 * late + .035 * fib, 0, 1)[:, None]; d, m, l = lin(dark), lin(mid), lin(light); return np.where(t < .5, d + (m - d) * t * 2, m + (l - m) * (t * 2 - 1)).astype(np.float32)


class Toy:
    def __init__(self): self.parts = []; self.n = 0

    def add(self, f, lo, hi, step, col, rough=.35, metal=0.0, age=.35, near=None):
        """Carve one part and paint it: `col` a colour or a function of the points; hollows a little darker, as old varnish is.
        near: the field of the neighbours, so that dirt also gathers where parts meet."""
        V, F = skin(f, lo, hi, step); c = col(V) if callable(col) else np.repeat(lin(col)[None], len(V), 0); N = normals(f, V); g = near or f; o = np.clip(g(V + N * .09) / .09, 0, 1); o = .5 * o + .5 * np.clip(g(V + N * .035) / .035, 0, 1)
        c = c * (1 - age * (1 - o)[:, None] * np.array([.8, 1.0, 1.15], np.float32)); self.parts.append((V, F + self.n, np.clip(c, 0, 1), np.full(len(V), rough, np.float32) + .2 * (1 - o), np.full(len(V), metal, np.float32))); self.n += len(V); return self

    def done(self): return tuple(np.concatenate([p[k] for p in self.parts]) for k in range(5))


def pole(z0, z1, r=.045, turns=9):
    def f(P): a = np.arctan2(P[:, 1], P[:, 0]); return (np.hypot(P[:, 0], P[:, 1]) - r - .011 * np.cos(2 * a + P[:, 2] * turns * 2)) * .8
    return cut(f, slab(2, z0, z1))


def base(t, wood, r=.62, h=.20, step=.010, rim=True):
    f = turned([(r, 0), (r * 1.02, .03), (r * 1.0, .07), (r * .93, .09), (r * .93, h - .07), (r * .86, h - .02), (r * .82, h)]); t.add(f, (-r - .05, -r - .05, -.03), (r + .05, r + .05, h + .03), step, wood, .38)
    if rim: t.add(turned([(r * .945, .095), (r * .965, .11), (r * .945, .125)]), (-r - .05, -r - .05, .06), (r + .05, r + .05, .16), .008, '#c8984a', .25, 1.0)


def horse(q=1.0):
    t = Toy(); s = .0125 / q; O = np.array([0, 0, 1.30])
    P = lambda *a: tuple(np.array(a) + O)
    neck = curve([P(.40, 0, .08), P(.60, 0, .34), P(.70, 0, .60), P(.77, 0, .80)], [.25, .185, .135, .115], 12); head = [rod(P(.80, 0, .80), P(1.05, 0, .565), .118, .070), rod(P(1.0, 0, .60), P(1.09, 0, .525), .066, .060), egg(P(.83, 0, .73), (.115, .072, .10), .3)]
    leg = lambda pts, r: chain([P(*p) for p in pts], r)
    # a carousel jumper: forelegs folded, hind legs thrown back; left and right not quite together
    legs = leg([(.42, .13, -.10), (.74, .15, -.20), (.60, .15, -.54), (.42, .15, -.62)], [.135, .076, .046, .050]) + leg([(.42, -.13, -.10), (.86, -.15, -.08), (.84, -.15, -.44), (.70, -.15, -.58)], [.135, .076, .046, .050]) \
        + leg([(-.46, .14, -.04), (-.56, .16, -.34), (-.88, .16, -.44), (-1.08, .16, -.68)], [.20, .094, .050, .052]) + leg([(-.46, -.14, -.04), (-.44, -.16, -.38), (-.74, -.16, -.58), (-.88, -.16, -.84)], [.20, .094, .050, .052])
    body = blend([egg(P(.28, 0, .0), (.36, .265, .30)), egg(P(-.08, 0, -.02), (.46, .275, .275)), egg(P(-.42, 0, .04), (.31, .27, .29))] + neck + head, .09); ears = both(chain([P(.755, .055, .87), P(.765, .075, 1.02)], [.042, .008])); whole = blend([body, blend(legs, .05)] + ears, .07)
    def coat(V):
        c = np.repeat(lin('#efe6d3')[None], len(V), 0); d = V - O
        m = np.clip((.075 - np.linalg.norm(d - np.array([1.09, 0, .525]), axis=1)) / .05, 0, 1)[:, None] * .55; return c * (1 - m) + lin('#d99a8c') * m
    t.add(whole, P(-1.3, -.42, -.98), P(1.3, .42, 1.12), s, coat, .24, near=whole)
    for a, b in (((.60, .15, -.54), (.42, .15, -.62)), ((.84, -.15, -.44), (.70, -.15, -.58)), ((-.88, .16, -.44), (-1.08, .16, -.68)), ((-.74, -.16, -.58), (-.88, -.16, -.84))):      # hooves: short flared cones, cut flat
        a, b = np.array(P(*a)), np.array(P(*b)); u = (b - a) / np.linalg.norm(b - a); e = b + u * .10; h_ = cut(rod(b - u * .02, e + u * .05, .056, .092), lambda Q, e=e, u=u: (Q - e.astype(np.float32)) @ u.astype(np.float32)); t.add(h_, b - .18, b + .18, .009, '#3a2417', .3)
    for y in (1, -1): t.add(egg(P(.872, .080 * y, .765), (.022, .014, .022)), P(.84, .08 * y - .03, .73), P(.90, .08 * y + .03, .80), .004, '#120c08', .08)
    # mane: locks that fall to both sides of the crest; tail: strands in one sweep
    crest = np.array([(.80, .0, .93), (.70, 0, .88), (.60, 0, .78), (.52, 0, .66), (.44, 0, .54), (.35, 0, .42), (.26, 0, .33)]); M = []
    for k, (x, _, z) in enumerate(crest):
        for y in (1, -1): w = 1 if k else .7; M += curve([P(x, .015 * y, z), P(x - .07 * w, .10 * y, z - .03), P(x - .05, .155 * y + .02 * k * y * .5, z - .15), P(x - .13, .15 * y + .02 * k * y * .5, z - .25)], [.05, .052, .036, .006], 7)
    M += curve([P(.80, 0, .93), P(.90, 0, .94), P(.95, 0, .84)], [.045, .04, .008], 6); mane = blend(M, .018); t.add(mane, P(-.05, -.36, .0), P(1.02, .36, 1.06), s * .9, '#c08a34', .3, .15, .6)
    T = []
    for k in range(7): a = k / 7 * TAU; o = np.array([0, .05 * math.cos(a), .05 * math.sin(a)]); T += curve([P(-.68, 0, .14), P(*(np.array([-.88, 0, .22]) + o * .7)), P(*(np.array([-1.04, 0, .02]) + o * 1.3)), P(*(np.array([-1.08, 0, -.26]) + o * 1.5)), P(*(np.array([-1.20, 0, -.48 - .03 * k]) + o))], [.05, .055, .052, .04, .006], 11)
    t.add(blend(T, .016), P(-1.36, -.22, -.80), P(-.55, .22, .42), s * .9, '#c08a34', .3, .15, .6)
    # blanket, saddle, girth, bridle: slices of a skin laid over the body
    tr = egg(P(-.05, 0, .25), (.34, .6, .36)); bl = egg(P(-.05, 0, .16), (.42, .7, .40)); seat = blend([cut(body, tr, .038), cut(egg(P(-.33, 0, .29), (.09, .22, .11)), slab(0, -9, 9)), egg(P(.20, 0, .32), (.055, .10, .085))], .05)
    t.add(cut(body, bl, .020), P(-.55, -.4, -.35), P(.45, .4, .62), s * .8, '#1f6d70', .4, age=.3); t.add(lambda Q: np.maximum(np.abs(bl(Q)) - .017, body(Q) - .027), P(-.55, -.4, -.35), P(.45, .4, .62), s * .7, '#c8963f', .25, .9); t.add(seat, P(-.5, -.4, -.25), P(.4, .4, .62), s * .8, '#a5242a', .28, age=.5)
    st = [slab(0, .30 + O[0], .345 + O[0])]; t.add(cut(cut(body, st[0], .022), slab(2, O[2] - .4, O[2] + .34)), P(.27, -.4, -.4), P(.38, .4, .4), s * .7, '#a5242a', .35)
    hd = blend(neck + head, .09); ax = np.array([.25, 0, -.235]); ax = ax / np.linalg.norm(ax)
    for u in (.10, .245): t.add(cut(hd, (lambda u: lambda Q: np.abs((Q - np.array(P(.80, 0, .80), np.float32)) @ ax.astype(np.float32) - u) - .013)(u), .012), P(.66, -.2, .45), P(1.16, .2, .95), .007, '#a5242a', .35)
    t.add(pole(.16, 2.86, .040), (-.08, -.08, .1), (.08, .08, 2.92), .007, '#d2a24e', .2, 1.0); t.add(egg((0, 0, 2.9), (.085, .085, .085)), (-.1, -.1, 2.8), (.1, .1, 3.0), .007, '#d2a24e', .18, 1.0)
    base(t, lambda V: grain(V * [1, 1, 2], '#4a2c18', '#7d5130', '#a06f45', 18)); return t.done()


def dancer(q=1.0):
    t = Toy(); s = .0095 / q; skin_ = '#f3ded0'; Z = .20
    L = lambda x, y, z: (x, y, z + Z)
    stand = curve([L(0, 0, .02), L(.0, 0, .13), L(.005, 0, .55), L(0, 0, 1.0), L(0, .045, 1.30)], [.014, .034, .046, .062, .10], 14); up = curve([L(0, -.05, 1.30), L(.20, -.26, 1.16), L(.42, -.34, 1.02)], [.10, .080, .056], 9) + curve([L(.42, -.34, 1.02), L(.24, -.17, .86), L(.07, -.05, .72)], [.056, .044, .018], 9)
    torso = [egg(L(0, 0, 1.36), (.105, .135, .11)), egg(L(-.005, 0, 1.54), (.075, .10, .15)), egg(L(.012, 0, 1.70), (.082, .125, .11)), rod(L(-.01, -.115, 1.785), L(-.01, .115, 1.785), .042, .042)]; neck = [rod(L(-.01, 0, 1.78), L(.0, 0, 1.94), .040, .034)]
    arms = curve([L(-.01, .125, 1.785), L(.06, .33, 1.92), L(.10, .33, 2.18), L(.07, .10, 2.38)], [.040, .034, .028, .013], 14) + curve([L(-.01, -.125, 1.785), L(.16, -.30, 1.72), L(.40, -.36, 1.70), L(.60, -.24, 1.78)], [.040, .034, .028, .013], 14)
    head = [egg(L(.022, 0, 2.045), (.088, .076, .105), -.12), rod(L(.098, 0, 2.035), L(.114, 0, 2.02), .012, .010)]; flesh = blend([blend(stand + up, .03), blend(torso, .05), blend(neck + head, .025), blend(arms, .02)], .035)
    shoe = lambda V: np.minimum(np.where(V[:, 2] < Z + .20, V[:, 2] - Z - .16, 9), np.linalg.norm(V - np.array(L(.07, -.05, .72), np.float32), axis=1) - .13)
    def skinc(V): k = np.clip(-shoe(V) / .012, 0, 1)[:, None]; b = np.clip((.035 - np.linalg.norm(V - np.array(L(.10, .045, 2.01), np.float32), axis=1)) / .03, 0, 1)[:, None] * .3; c = lin(skin_) * (1 - k) + lin('#d98c93') * k; return (c * (1 - b) + lin('#d98c86') * b).astype(np.float32)
    t.add(flesh, L(-.2, -.48, -.02), L(.70, .48, 2.46), s, skinc, .14, age=.35)
    bod = cut(blend(torso, .05), lambda P: P[:, 2] - (Z + 1.70 + .55 * np.abs(P[:, 1]) - .02), .013); t.add(bod, L(-.2, -.2, 1.22), L(.2, .2, 1.86), s * .9, '#c9707c', .35)
    def tutu(P):
        r = np.hypot(P[:, 0], P[:, 1]); a = np.arctan2(P[:, 1], P[:, 0]); d = 1e9
        for k, (R, z, th) in enumerate(((.70, 1.375, .0), (.655, 1.335, .5), (.60, 1.295, .25))): w = np.clip(r / R, 0, 1); zz = Z + z - .05 * w ** 2 + .020 * w ** 2 * np.sin(28 * a + th * TAU) ; e = np.maximum((np.abs(P[:, 2] - zz) - .010) * .75, r - R - .018 * np.sin(28 * a + th * TAU + 1)); d = np.minimum(d, e)
        return d
    t.add(tutu, L(-.76, -.76, 1.18), L(.76, .76, 1.44), .0095 / q, lambda V: (lin('#f0c3c4') + (lin('#fbeee9') - lin('#f0c3c4')) * np.clip(np.hypot(V[:, 0], V[:, 1]) / .7, 0, 1)[:, None]).astype(np.float32), .5, age=.15)
    hair = blend([cut(egg(L(.0, 0, 2.065), (.098, .088, .108)), lambda P: (P[:, 0] - .035) * .9 - (P[:, 2] - Z - 2.065) * .55), egg(L(-.085, 0, 2.15), (.055, .055, .055))], .03); t.add(hair, L(-.2, -.14, 1.92), L(.14, .14, 2.24), .0075, '#4a2a1c', .3)
    t.add(lambda P: np.hypot(np.hypot(P[:, 0] + .062, P[:, 2] - Z - 2.13) - .048, P[:, 1] * .3) - .012, L(-.16, -.08, 2.05), L(.04, .08, 2.22), .006, '#c8984a', .25, 1.0)
    base(t, lambda V: np.repeat(lin('#f1e7dc')[None], len(V), 0), .52, .20); return t.done()


def elephant(q=1.0):
    t = Toy(); s = .0125 / q; Z = .22; L = lambda x, y, z: (x - .25, y, z + Z)
    legs = both(chain([L(.36, .20, .62), L(.38, .22, .30), L(.39, .22, .02)], [.20, .165, .175]) + chain([L(-.42, .20, .62), L(-.42, .22, .32), L(-.40, .22, .02)], [.22, .170, .175])); foot = lambda P: Z - P[:, 2]
    body = [egg(L(-.06, 0, .93), (.66, .43, .47)), egg(L(-.38, 0, .90), (.38, .40, .45)), egg(L(.30, 0, 1.02), (.36, .36, .40))]; head = [egg(L(.72, 0, 1.33), (.27, .245, .30)), egg(L(.70, 0, 1.52), (.17, .19, .15))]
    trunk = curve([L(.90, 0, 1.26), L(1.10, 0, 1.06), L(1.20, 0, .84), L(1.36, 0, .78), L(1.46, 0, .92), L(1.42, 0, 1.06)], [.165, .125, .092, .076, .064, .052], 18); all_ = cut(blend(body + legs + head + trunk, .10), foot)
    W = lambda V: grain(V, '#3a2114', '#74472a', '#9a6640', 10); t.add(all_, L(-.92, -.52, -.03), L(1.62, .52, 1.75), s, W, .36, age=.55)
    ear = both([minus(egg(L(.52, .40, 1.28), (.29, .055, .36), .28, 'y'), egg(L(.54, .485, 1.27), (.22, .055, .28), .28, 'y'))]); e2 = blend(ear, .001)
    def tilt(P): Q = P.copy(); sg = np.sign(P[:, 1]); y = np.abs(P[:, 1]); a = .42; x0, y0 = .45, .22; dx, dy = P[:, 0] - x0, y - y0; Q[:, 0] = x0 + dx * math.cos(a) + dy * math.sin(a); Q[:, 1] = sg * (y0 + -dx * math.sin(a) + dy * math.cos(a)); return e2(Q)
    t.add(tilt, L(.0, -.85, .8), L(1.1, .85, 1.75), .0105 / q, lambda V: grain(V * [1, .3, 1], '#5b331f', '#9a6640', '#bb875a', 11, 3), .42, near=lambda P: np.minimum(all_(P), tilt(P)), age=.6)
    for y in (1, -1): t.add(blend(curve([L(.90, .13 * y, 1.16), L(1.06, .17 * y, 1.02), L(1.20, .17 * y, 1.02)], [.036, .030, .008], 8), .01), L(.82, .13 * y - .1, .92), L(1.26, .13 * y + .1, 1.24), .007, '#efe3cc', .22); t.add(egg(L(.915, .172 * y, 1.40), (.022, .018, .024)), L(.87, .172 * y - .04, 1.36), L(.96, .172 * y + .04, 1.45), .005, '#0f0a07', .08)
    t.add(blend(curve([L(-.72, 0, 1.12), L(-.86, 0, .98), L(-.88, 0, .74)], [.034, .024, .020], 8) + [egg(L(-.885, 0, .68), (.035, .035, .07))], .02), L(-1.0, -.08, .56), L(-.6, .08, 1.24), .008, W, .4)
    bl = egg(L(-.10, 0, 1.30), (.36, .9, .55)); full = blend(body, .10); t.add(cut(full, bl, .022), L(-.55, -.52, .7), L(.35, .52, 1.5), .011, '#c7502f', .6, age=.3); t.add(lambda Q: np.maximum(np.abs(bl(Q)) - .018, full(Q) - .032), L(-.55, -.52, .7), L(.35, .52, 1.5), .009, '#d8a948', .3, .8)
    t.add(egg(L(-.10, 0, 1.415), (.17, .17, .05)), L(-.3, -.2, 1.34), L(.1, .2, 1.49), .008, '#2c6a6c', .5); t.add(egg(L(-.10, 0, 1.50), (.06, .06, .06)), L(-.18, -.08, 1.42), L(-.02, .08, 1.58), .006, '#d2a24e', .2, 1.0)
    base(t, lambda V: grain(V * [1, 1, 2], '#7c5533', '#b5875a', '#d0a677', 16, 5), .84, .22); return t.done()


def birds(q=1.0):
    """A nursery mobile: five carved birds on threads round a wooden hoop."""
    t = Toy(); s = .0095 / q; R = .74; top = 2.72; cols = ('#d9583b', '#efe5d2', '#2f7f86', '#e6ad3a', '#efe5d2'); drop = (1.02, 1.62, .78, 1.42, 1.98)
    hoop = lambda P: np.hypot(np.hypot(P[:, 0], P[:, 1]) - R, P[:, 2] - top) - .030; t.add(hoop, (-.8, -.8, top - .06), (.8, .8, top + .06), .009, lambda V: grain(V * [1, 1, 2], '#9a6c43', '#c99a6b', '#dfb98d', 12), .42)
    for k in range(5):
        a = k * TAU / 5 + .3; x, y = R * math.cos(a), R * math.sin(a); z = top - drop[k] + .12; h = a + math.pi / 2; ch, sh = math.cos(h), math.sin(h); size = 1.18
        def loc(P, x=x, y=y, z=z, ch=ch, sh=sh): q = (P - np.array([x, y, z], np.float32)) / size; return np.stack([q[:, 0] * ch + q[:, 1] * sh, -q[:, 0] * sh + q[:, 1] * ch, q[:, 2]], 1)
        bd = blend([egg((0, 0, 0), (.23, .105, .115), .16), egg((.19, 0, .095), (.092, .084, .086))] + chain([(-.15, 0, -.03), (-.42, 0, -.07)], [.07, .022]) + [egg((-.40, 0, -.068), (.10, .075, .014), .10)], .06); beak = rod((.265, 0, .095), (.345, 0, .080), .026, .004)
        wing = both([egg((-.05, .20, .085), (.115, .185, .020), .42, 'x'), egg((-.14, .36, .165), (.075, .15, .014), .50, 'x')]); w = blend(wing, .04); f = lambda P, bd=bd, loc=loc: bd(loc(P)) * size; g = lambda P, w=w, loc=loc: w(loc(P)) * size; b = np.array([x, y, z]); e = .62
        t.add(f, b - e, b + e, s, cols[k], .34, near=f, age=.4); t.add(g, b - e, b + e, s * .85, '#efe5d2' if cols[k] != '#efe5d2' else '#c9a071', .4, near=lambda P, f=f, g=g: np.minimum(f(P), g(P)), age=.4); t.add(lambda P, loc=loc, bk=beak: bk(loc(P)) * size, b - e, b + e, .007, '#d98a2b', .3)
        for sy in (1, -1): p = np.array([.225, .074 * sy, .115]) * size; w_ = b + [p[0] * ch - p[1] * sh, p[0] * sh + p[1] * ch, p[2]]; t.add(egg(w_, (.015,) * 3), w_ - .03, w_ + .03, .004, '#120c08', .08)
        t.add(rod((x, y, z + .10), (x, y, top), .0055, .0055), (x - .02, y - .02, z + .06), (x + .02, y + .02, top + .02), .0045, '#d9cdb8', .8)
    for k in range(3): a = k * TAU / 3 + .1; t.add(rod((R * math.cos(a), R * math.sin(a), top), (0, 0, top + .62), .0055, .0055), (min(0, R * math.cos(a)) - .02, min(0, R * math.sin(a)) - .02, top - .02), (max(0, R * math.cos(a)) + .02, max(0, R * math.sin(a)) + .02, top + .64), .0045, '#d9cdb8', .8)
    t.add(rod((0, 0, top + .6), (0, 0, top + 4.2), .007, .007), (-.02, -.02, top + .55), (.02, .02, top + 4.2), .005, '#d9cdb8', .8); t.add(egg((0, 0, top + .62), (.045,) * 3), (-.06, -.06, top + .55), (.06, .06, top + .69), .006, '#c99a6b', .4); return t.done()


TOYS = {'horse': horse, 'dancer': dancer, 'elephant': elephant, 'birds': birds}
SIZE = {'horse': 1.0, 'dancer': 1.16, 'elephant': .93, 'birds': .92}


def make(name, q=1.0): V, F, c, r, m = TOYS[name](q); return V * np.float32(SIZE[name]), F, c, r, m
def flip(V, F): return V * np.array([1, -1, 1], V.dtype), F[:, ::-1]


def silhouette(V, F, angle, box, px, ss=3):
    """The shadow in level parallel light after a turn of `angle` radians: the picture (x0, z0, x1, z1) at `px` pixels a unit, 0..1."""
    import cv2
    c, s = math.cos(angle), math.sin(angle); x = V[:, 0] * c - V[:, 1] * s; k = px * ss; w, h = int(round((box[2] - box[0]) * px)) * ss, int(round((box[3] - box[1]) * px)) * ss
    p = np.round(np.stack([(x - box[0]) * k, (box[3] - V[:, 2]) * k], 1) * 16).astype(np.int32); m = np.zeros((h, w), np.uint8)
    for q in p[F]: cv2.fillConvexPoly(m, q, 255, cv2.LINE_8, 4)
    return cv2.resize(m, (w // ss, h // ss), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
