"""Things made of brush strokes. A Heap holds strokes in space: where each one sits (P), the way it runs (T), the way its surface faces (N; zero = both
sides), length, width, two colours. Forms are sown once; where they stand is worked out for every frame, so the paint rides on them."""
import numpy as np
import brushwork

RNG = np.random.default_rng
K3 = ('P', 'T', 'N', 'C', 'D')
K1 = ('L', 'B', 'K', 'Z', 'q', 'h', 'al', 'tb')        # length, width, bend, height, order nudge, phase 0..1, alpha, birth (s)


def rgb(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
def smooth(a, b, x): u = np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def out(u, p=3): return 1 - (1 - np.clip(u, 0, 1)) ** p
def back(u, s=1.7): u = np.clip(u, 0, 1) - 1; return 1 + (s + 1) * u ** 3 + s * u ** 2
def mix(a, b, u): return a + (b - a) * u
def unit(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
def V(*a): return np.array(a, np.float32)


def rot(rx=0, ry=0, rz=0):
    cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], np.float32) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], np.float32) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], np.float32)


class Heap:
    def __init__(s, n, **kw):
        s.n = n
        for k in K3: setattr(s, k, np.zeros((n, 3), np.float32))
        for k, d in zip(K1, (.2, .06, 0, 1, 0, 0, 1, -99)): setattr(s, k, np.full(n, d, np.float32))
        for k, v in kw.items(): s.set(k, v)

    def set(s, k, v):
        v = np.asarray(v, np.float32); setattr(s, k, np.broadcast_to(v, (s.n, 3) if k in K3 else (s.n,)).astype(np.float32).copy()); return s

    def but(s, **kw):
        """A copy that shares what is not named."""
        o = Heap.__new__(Heap); o.__dict__.update(s.__dict__)
        for k, v in kw.items(): o.set(k, v)
        return o

    def take(s, m):
        o = Heap.__new__(Heap)
        for k in K3 + K1: setattr(o, k, getattr(s, k)[m])
        o.n = len(o.L); return o

    def move(s, R=None, at=(0, 0, 0), k=1.):
        at = np.asarray(at, np.float32)
        if R is None: return s.but(P=s.P * k + at, L=s.L * k, B=s.B * k)
        return s.but(P=s.P * k @ R.T + at, T=s.T @ R.T, N=s.N @ R.T, L=s.L * k, B=s.B * k)


def heap(hs):
    hs = [h for h in hs if h is not None and h.n]; o = Heap.__new__(Heap)
    for k in K3 + K1: setattr(o, k, np.concatenate([getattr(h, k) for h in hs]))
    o.n = len(o.L); return o


def ramp(stops, x):
    """Colours from a palette (dark to light) at x in 0..1."""
    S = np.array([rgb(c) for c in stops]); x = np.clip(x, 0, 1) * (len(S) - 1); i = np.minimum(x.astype(int), len(S) - 2); f = (x - i)[:, None]; return (S[i] * (1 - f) + S[i + 1] * f).astype(np.float32)


def tint(h, stops, light, seed, amb=.34, jit=.13, rim=None):
    """Colour a heap by the light on it: palette first, never black; the second colour on the brush is a neighbour on the palette."""
    r = RNG(seed); j = r.normal(size=h.n) * jit; j2 = r.normal(size=h.n) * jit * 1.7; d = np.clip(h.N @ unit(V(*light)), -1, 1); x = amb + (1 - amb) * (d * .5 + .5) ** 1.4
    h = h.but(C=ramp(stops, x + j), D=ramp(stops, x + j2 + .06))
    if rim is not None:
        (vx, vy, vz), c, k = rim; e = np.clip(h.N @ unit(V(vx, vy, vz)), 0, 1)[:, None] ** 1.5 * k; h = h.but(C=mix(h.C, rgb(c), e), D=mix(h.D, rgb(c), e))
    return h


def ball(n, r, seed, L=.2, B=.06, way='round', half=False):
    """Strokes over an ellipsoid of radii r. way: round (parallels), down (meridians), swirl (spirals about the z axis)."""
    g = RNG(seed); i = np.arange(n) + .5; ph = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** .5) * i; q = np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1); q = unit(q + g.normal(size=q.shape) * .05)
    r = np.broadcast_to(np.asarray(r, float), 3); N = unit(q / r)
    if way == 'round': T = np.cross(N, V(0, 1, 0) + g.normal(size=(n, 3)) * .15)
    elif way == 'down': T = np.cross(np.cross(N, V(0, 1, 0) + g.normal(size=(n, 3)) * .12), N)
    else: T = np.cross(N, V(0, 0, 1) + g.normal(size=(n, 3)) * .10)
    h = Heap(n, P=q * r, N=N, T=unit(T), L=L * g.uniform(.75, 1.25, n), B=B * g.uniform(.8, 1.25, n), h=g.random(n)); return h.take(q[:, 2] < .35) if half else h


class Limb:
    """A tube through moving points: its strokes keep their place on it (share of the length, angle round it)."""
    def __init__(s, n, seed, L=.16, B=.05, way='along'):
        g = RNG(seed); i = np.arange(n); s.u = (i + g.random(n)) / n; s.a = (i * .618034 + g.random(n) * .10) % 1 * 2 * np.pi; s.L = L * g.uniform(.75, 1.25, n); s.B = B * g.uniform(.8, 1.25, n); s.way = way; s.j = g.normal(size=n) * .18; s.h = g.random(n); s.n = n

    def at(s, pts, rad, shut=True):
        """pts: k x 3 points of the spine; rad: radius at each."""
        p = np.asarray(pts, float); m = 24; k = len(p) - 1; w = np.linspace(0, k, m); i = np.minimum(w.astype(int), k - 1); f = w - i; g = lambda j: p[np.clip(j, 0, k)]
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2); f = f[:, None]; q = .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)
        R = np.interp(w, np.arange(k + 1), rad); t = unit(np.gradient(q, axis=0)); ref = V(.13, .21, 1.); n1 = unit(np.cross(t, ref)); n2 = np.cross(t, n1)
        x = s.u * (m - 1); j = np.minimum(x.astype(int), m - 2); f = (x - j)[:, None]; I = lambda z: z[j] * (1 - f) + z[j + 1] * f
        T, A, C = unit(I(t)), unit(I(n1)), unit(I(n2)); rr = R[j] * (1 - f[:, 0]) + R[j + 1] * f[:, 0]
        if shut: rr = rr * np.sqrt(np.clip(1 - np.clip((np.abs(s.u - .5) - .44) / .06, 0, 1) ** 2, .02, 1))
        N = A * np.cos(s.a)[:, None] + C * np.sin(s.a)[:, None]; around = np.cross(N, T); way = T + around * (s.j[:, None] if s.way == 'along' else 2.2)
        return Heap(s.n, P=I(q) + N * rr[:, None], N=N, T=unit(way), L=s.L, B=s.B, h=s.h)


class Cam:
    def __init__(s, at, look, f=1300, roll=0., up=(0, 1, 0), mid=(540, 960)):
        s.at = np.asarray(at, float); z = unit(np.asarray(look, float) - s.at); x = unit(np.cross(np.asarray(up, float), z)); y = np.cross(z, x); c, k = np.cos(roll), np.sin(roll)
        s.R = np.stack([x * c + y * k, -x * k + y * c, z]); s.f, s.mid = f, mid

    def see(s, P):
        q = (P - s.at) @ s.R.T; z = np.maximum(q[:, 2], 1e-3); return s.mid[0] + s.f * q[:, 0] / z, s.mid[1] - s.f * q[:, 1] / z, q[:, 2]


def slide(h, t, sp=.5, reach=1.):
    """The paint travels: every stroke slides along its own way, swelling and thinning, for ever."""
    u = (h.h + t * sp) % 1; k = np.sin(np.pi * u) ** .5
    return h.but(P=h.P + h.T * (h.L * (u - .5) * reach)[:, None], L=h.L * (.35 + .65 * k), B=h.B * (.25 + .75 * k), al=h.al * np.clip(k * 2.2, 0, 1))


def born(h, t, d=.22):
    """Strokes with a birth time are brushed on: each grows from its tail."""
    g = out((t - h.tb) / d, 2).astype(np.float32); m = g > .02; h = h.take(m); g = g[m]
    return h.but(P=h.P - h.T * (h.L * (1 - g) * .5)[:, None], L=h.L * g, B=h.B * (.5 + .5 * g))


def lay(h, cam, layer=0, fog=None, big=80, small=1.6, near=.25, t=0., fade=0.):
    """Project a heap: rows for brushwork.raster and their order (far first; layers over layers). Strokes far too close to the lens are thinned out."""
    p, q = h.P - h.T * (h.L / 2)[:, None], h.P + h.T * (h.L / 2)[:, None]; x0, y0, z0 = cam.see(p); x1, y1, z1 = cam.see(q); xc, yc, zc = cam.see(h.P)
    ok = (z0 > near) & (z1 > near); two = (h.N ** 2).sum(1) < .01; face = -((h.P - cam.at) * h.N).sum(1); ok &= two | (face > 0)
    dx, dy = x1 - x0, y1 - y0; ln = np.hypot(dx, dy) + 1e-6; a = ln / 2; b = cam.f * h.B / 2 / np.maximum(zc, near)
    if not two.all():                                    # width seen from the side is thinner
        s = np.cross(h.N, h.T); xs, ys, _ = cam.see(h.P + s * (h.B / 2)[:, None]); w = np.abs((xs - xc) * -dy + (ys - yc) * dx) / ln; b = np.where(two, b, np.clip(w, b * .38, b))
    ux, uy = dx / ln, dy / ln; al = h.al * (1 - smooth(big, big * 2.6, b)); b = np.minimum(b, big); a = np.clip(np.maximum(a, b * .9), 0, 520)
    if fade: al = al * smooth(near, near + fade, zc)
    ok &= (xc + a > -20) & (xc - a < brushwork.W + 20) & (yc + a > -20) & (yc - a < brushwork.H + 20) & (b > .35) & (al > .03)
    i = np.nonzero(ok)[0]; C, D = h.C[i], h.D[i]
    if fog is not None: c, za, zb, k = fog; e = (smooth(za, zb, zc[i]) * k)[:, None]; C, D = mix(C, rgb(c), e), mix(D, rgb(c), e)
    b = np.maximum(b[i], small); a = a[i]; out_ = np.empty((len(i), brushwork.F), np.float32)
    out_[:, 0], out_[:, 1], out_[:, 2], out_[:, 3], out_[:, 4], out_[:, 5] = xc[i], yc[i], ux[i], uy[i], a, b
    out_[:, 6] = h.K[i] * a; out_[:, 7] = al[i]; out_[:, 8] = h.Z[i] * np.clip(b * .55, 1.2, 11); out_[:, 9:12] = C; out_[:, 12:15] = D; out_[:, 15] = (h.h[i] * 977) % brushwork.NT; out_[:, 16] = (h.h[i] * 7919) % 1 - .5
    return out_, layer * 1e4 - zc[i] + h.q[i]


def flat(h, layer=5, small=1.6):
    """A heap already in screen pixels (x, y down) as rows for brushwork.raster."""
    ln = np.hypot(h.T[:, 0], h.T[:, 1]) + 1e-6; o = np.empty((h.n, brushwork.F), np.float32); o[:, 0:2] = h.P[:, :2]; o[:, 2] = h.T[:, 0] / ln; o[:, 3] = h.T[:, 1] / ln; o[:, 4] = h.L / 2; o[:, 5] = np.maximum(h.B / 2, small)
    o[:, 6] = h.K * o[:, 4]; o[:, 7] = h.al; o[:, 8] = h.Z * np.clip(o[:, 5] * .55, 1.2, 11); o[:, 9:12] = h.C; o[:, 12:15] = h.D; o[:, 15] = (h.h * 977) % brushwork.NT; o[:, 16] = (h.h * 7919) % 1 - .5
    return o, layer * 1e4 + h.q
