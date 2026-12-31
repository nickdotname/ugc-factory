"""Geometry for the painted films: small meshes made of numbers (no files), each vertex with a colour, a direction the brush follows and a brush size.
A Mesh is V (n,3), F (m,3), C (linear rgb), D (brush direction), S (brush size, 1 = the walls'), E (its own light)."""
import hashlib, os, tempfile
import numpy as np


def rgb(h, k=1.0):
    h = h.lstrip('#'); c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255.
    return np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4) * k


def sm(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a + (b - a) * t
def noise(p, f=1.0, s=0.0):
    """A cheap smooth noise in -1..1 (sums of turned sines)."""
    p = np.asarray(p, float) * f; x, y, z = p[..., 0], p[..., 1], p[..., 2]
    return (np.sin(1.7 * x + 2.3 * np.sin(1.1 * y + s) + s) + np.sin(2.1 * y + 1.9 * np.sin(1.3 * z + 2 * s) + 1.3) + np.sin(1.9 * z + 2.1 * np.sin(1.2 * x - s) + 2.1)) / 3
def rot(ax, a):
    c, s = np.cos(a), np.sin(a); return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Mesh:
    def __init__(s, V, F, C=(.5, .5, .5), D=(0, 0, 1), S=1.0, E=0.0):
        s.V = np.asarray(V, float); s.F = np.asarray(F, np.int32); n = len(s.V)
        s.C = np.broadcast_to(np.asarray(C, float), (n, 3)).copy(); s.D = np.broadcast_to(np.asarray(D, float), (n, 3)).copy()
        s.S = np.broadcast_to(np.asarray(S, float), (n,)).copy(); s.E = np.broadcast_to(np.asarray(E, float), (n,)).copy()
    def at(s, R=None, t=(0, 0, 0), k=1.0):
        R = np.eye(3) if R is None else R; m = Mesh(s.V * k @ R.T + np.asarray(t), s.F, s.C, s.D @ R.T, s.S, s.E); return m


def join(ms):
    ms = [m for m in ms if len(m.V)]; o = np.cumsum([0] + [len(m.V) for m in ms])
    return Mesh(np.concatenate([m.V for m in ms]), np.concatenate([m.F + o[i] for i, m in enumerate(ms)]), np.concatenate([m.C for m in ms]), np.concatenate([m.D for m in ms]), np.concatenate([m.S for m in ms]), np.concatenate([m.E for m in ms]))


def grid_faces(a, b, wrap=False):
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b if wrap else b - 1), indexing='ij'); k = (j + 1) % b
    p, q, r, s = i * b + j, i * b + k, (i + 1) * b + k, (i + 1) * b + j
    return np.concatenate([np.stack([p, q, r], -1).reshape(-1, 3), np.stack([p, r, s], -1).reshape(-1, 3)])


def frames(P, up=(0, 0, 1)):
    """Turn-free frames along a path: tangent, side, up."""
    P = np.asarray(P, float); T = unit(np.gradient(P, axis=0)); n = np.zeros_like(P); u = np.asarray(up, float)
    a = u - T[0] * (u @ T[0]); a = unit(a if np.linalg.norm(a) > 1e-3 else np.array([1., 0, 0]) - T[0] * T[0][0]); n[0] = a
    for i in range(1, len(P)): a = n[i - 1] - T[i] * (n[i - 1] @ T[i]); n[i] = unit(a)
    return T, np.cross(T, n), n


def sweep(P, r, n=16, up=(0, 0, 1), flat=None):
    """A tube along P with radii r (k,) or (k,2: side, up); -> vertices (k*n,3), brush direction along it. Faces: grid_faces(k, n, True)."""
    P = np.asarray(P, float); r = np.asarray(r, float); r = np.stack([r, r], -1) if r.ndim == 1 else r; T, B, N = frames(P, up); a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = P[:, None] + B[:, None] * (np.cos(a)[None, :, None] * r[:, None, :1]) + N[:, None] * (np.sin(a)[None, :, None] * r[:, None, 1:])
    return V.reshape(-1, 3), np.repeat(T, n, 0)


def tube(P, r, C, n=12, S=1.0, up=(0, 0, 1), E=0.0, caps=True):
    P = np.asarray(P, float); r = np.broadcast_to(np.asarray(r, float), (len(P),)) if np.ndim(r) < 2 else np.asarray(r, float); C = np.asarray(C, float)
    if C.ndim == 2: C = np.repeat(np.concatenate([C[:1], C, C[-1:]]) if caps else C, n, 0)      # a colour a ring
    if caps: d0, d1 = unit(P[0] - P[1]), unit(P[-1] - P[-2]); e = 1e-3; P = np.concatenate([[P[0] + d0 * e], P, [P[-1] + d1 * e]]); r = np.concatenate([r[:1] * .02, r, r[-1:] * .02])
    V, D = sweep(P, r, n, up); return Mesh(V, grid_faces(len(P), n, True), C, D, S, E)


def spline(P, k):
    """k points on a smooth curve through P."""
    P = np.asarray(P, float); n = len(P); t = np.linspace(0, n - 1 - 1e-6, k); i = t.astype(int); u = (t - i)[:, None]; g = lambda j: P[np.clip(j, 0, n - 1)]
    a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
    return .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - 3 * c + d - a) * u ** 3)


_BQ = [((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)), ((1, 1, -1), (-1, 1, -1), (-1, 1, 1), (1, 1, 1)), ((-1, 1, -1), (-1, -1, -1), (-1, -1, 1), (-1, 1, 1)), ((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)), ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), ((-1, 1, -1), (1, 1, -1), (1, -1, -1), (-1, -1, -1))]
def box(c, h, C, S=1.0, E=0.0, D=(0, 0, 1), sub=1):
    """A box with hard edges: centre, half sizes; every face cut sub x sub."""
    V, F, DD = [], [], []; h = np.asarray(h, float); g = np.linspace(0, 1, sub + 1); k = 0; D = np.asarray(D, float)
    for q in _BQ:
        a, b, cc, d = [np.array(p, float) * h for p in q]; X = np.array([[mix(mix(a, b, u), mix(d, cc, u), v) for u in g] for v in g]).reshape(-1, 3); n = unit(np.cross(b - a, d - a)); dd = D - n * (D @ n); dd = unit(b - a) if np.linalg.norm(dd) < .1 else unit(dd)
        V.append(X); F.append(grid_faces(sub + 1, sub + 1) + k); DD.append(np.broadcast_to(dd, X.shape)); k += len(X)
    return Mesh(np.concatenate(V) + np.asarray(c, float), np.concatenate(F), C, np.concatenate(DD), S, E)


def ball(c, r, C, n=20, S=1.0, E=0.0, D=(0, 0, 1)):
    a = np.linspace(0, np.pi, n // 2 + 1)[:, None]; b = np.linspace(0, 2 * np.pi, n, endpoint=False)[None]; N = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a) * np.ones_like(b)], -1).reshape(-1, 3)
    D = np.asarray(D, float); d = D - N * (N @ D)[:, None]; return Mesh(N * np.asarray(r, float) + np.asarray(c, float), grid_faces(n // 2 + 1, n, True)[:, ::-1], C, unit(d + 1e-6), S, E)


# ---- shapes by distance, for bodies and faces -----------------------------------------------------------------------
def ell(p, c, r): q = (p - np.asarray(c, 'f4')) / np.asarray(r, 'f4'); k = np.sqrt((q * q).sum(-1)); return (k - 1) * float(np.min(r)) * (.6 + .4 * np.clip(k, 0, 1))
def cap(p, a, b, ra, rb=None):
    a, b = np.asarray(a, 'f4'), np.asarray(b, 'f4'); rb = ra if rb is None else rb; ab = b - a; h = np.clip(((p - a) @ ab) / max(float(ab @ ab), 1e-9), 0, 1); return np.linalg.norm(p - a - h[..., None] * ab, axis=-1) - (ra + (rb - ra) * h)
def su(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def sd(a, b, k): return -su(-a, b, k)


def carve(f, lo, hi, step, name=None):
    """The surface of a distance function in a box; kept in the temp folder by its name and the code's own hash."""
    key = None
    if name:
        src = hashlib.md5(open(__file__, 'rb').read() + open(f.__code__.co_filename, 'rb').read()).hexdigest()[:10]; key = os.path.join(tempfile.gettempdir(), 'painted_%s_%s.npz' % (name, src))
        if os.path.exists(key): z = np.load(key); return z['V'], z['F']
    from skimage.measure import marching_cubes
    ax = [np.arange(a, b + step, step, 'f4') for a, b in zip(lo, hi)]; p = np.stack(np.meshgrid(*ax, indexing='ij'), -1); d = f(p); V, F, _, _ = marching_cubes(d, 0.0, spacing=(step,) * 3); V = V + np.asarray(lo); F = F[:, ::-1].astype(np.int32)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); q = V[F].mean(1); e = step * .7; o = unit(n)
    if (f((q + o * e).astype('f4')) < f((q - o * e).astype('f4'))).mean() > .5: F = F[:, ::-1]
    if key: np.savez(key, V=V, F=F)
    return V, F
