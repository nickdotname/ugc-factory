"""Real 3D for the letter scenes: shapes as distance functions, a sphere-traced ray through every sixth of a letter,
normals, soft shadows and ambient occlusion, all vectorised in numpy (2026-12-16).

Why: the retired scenes (night train, lighthouse, record...) were flat fills: a region of ':' for sky, '#' for a town.
The pages Dylan compares us with draw from a lit render: the light falls off across a surface, shadows have soft
edges, creases darken, the far things fade into the night. A scene here builds its world from the shapes below,
lights it in a few lines of its own code, and hands the picture to shade.letters(), which sets it in type.

Speed: only the rays still marching are evaluated (they drop out as they hit or leave), so the sky is nearly free;
a 120 x 60 letter frame (240 x 180 rays) with shadows and occlusion is 60-150 ms on one core.
Points are arrays of shape (N, 3); y is up, z away from the eye.
"""
import numpy as np
import ink

SX, SY = 2, 3                      # rays a letter: across, down (shade.py reads a letter in these six parts)


def unit(v):
    v = np.asarray(v, np.float32)
    if v.ndim == 2 and v.shape[1] == 3:
        return v / (_len(v[:, 0], v[:, 1], v[:, 2])[:, None] + 1e-9)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def camera(R, C, eye, look, fov=50.0, roll=0.0):
    """Six rays a letter: (eye, directions (R*SY, C*SX, 3))."""
    eye = np.asarray(eye, np.float32); f = unit(np.asarray(look, np.float32) - eye)
    r = unit(np.cross((np.sin(roll), np.cos(roll), 0), f)); u = np.cross(f, r)
    k = np.tan(np.radians(fov) / 2); tall = R * ink.CH / (C * ink.CW)
    x = ((np.arange(C * SX) + .5) / (C * SX) * 2 - 1).astype(np.float32) * k
    y = (1 - (np.arange(R * SY) + .5) / (R * SY) * 2).astype(np.float32) * k * tall
    return eye, unit(f + x[None, :, None] * r + y[:, None, None] * u)


def march(f, eye, d, far=60.0, steps=90):
    """Sphere tracing: (distance to the first surface, inf where none; the points hit (N, 3); which rays hit).
    eye: one point, or one a ray (a flat camera looking straight down, `above`)."""
    D = d.reshape(-1, 3); t = np.full(len(D), 0.02, np.float32); live = np.arange(len(D)); hit = np.zeros(len(D), bool)
    E = np.broadcast_to(np.asarray(eye, np.float32), d.shape).reshape(-1, 3)
    for _ in range(steps):
        if not len(live): break
        p = E[live] + D[live] * t[live, None]
        s = f(p)
        t[live] += s * .92
        h = s < 1e-3 * (1 + t[live])
        hit[live[h]] = True
        live = live[~h & (t[live] < far)]
    t = np.where(hit, t, np.inf).astype(np.float32)
    on = np.isfinite(t)
    return t.reshape(d.shape[:2]), E[on] + D[on] * t[on, None], on.reshape(d.shape[:2])


def above(R, C, height):
    """A camera straight overhead with no perspective: one ray a sixth of a cell, x across and z down the picture in
    cells (cell (row, col) is the square x = col..col+1, z = row..row+1). -> (eyes (R*SY, C*SX, 3), directions)."""
    x = (np.arange(C * SX, dtype=np.float32) + .5) / SX
    z = (np.arange(R * SY, dtype=np.float32) + .5) / SY
    eye = np.stack(np.broadcast_arrays(x[None, :], np.float32(height), z[:, None]), -1)
    return eye, np.broadcast_to(np.float32([0, -1, 0]), eye.shape)


def normal(f, p, e=2e-3):
    """Surface normals at points p (N, 3), four evaluations (the tetrahedron trick)."""
    k = np.float32([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]])
    return unit(sum(k[j] * f(p + e * k[j])[:, None] for j in range(4)))


def shadow(f, p, n, to, soft=10.0, far=20.0, steps=28):
    """How much of the light in direction `to` (one, or one a point) reaches each point (0 dark .. 1 lit), soft-edged."""
    to = unit(to); to = np.broadcast_to(to, p.shape); o = p + n * 4e-3; t = np.full(len(p), .03, np.float32); res = np.ones(len(p), np.float32)
    live = np.arange(len(p))
    for _ in range(steps):
        if not len(live): break
        s = f(o[live] + to[live] * t[live, None])
        res[live] = np.minimum(res[live], soft * s / t[live])
        t[live] += np.clip(s, .02, .6)
        live = live[(res[live] > .01) & (t[live] < far)]
    return np.clip(res, 0, 1) ** 1.2


def occlusion(f, p, n, reach=.6):
    """Ambient occlusion: creases and the feet of things go dark (1 open .. 0 shut in)."""
    occ = np.zeros(len(p), np.float32)
    for j, h in enumerate(np.linspace(.04, reach, 4)):
        occ += (h - f(p + n * h)) / 2 ** j
    return np.clip(1 - 1.6 * occ / reach, 0, 1)


def scatter(on, value, shape, fill=0.0):
    """Values for the hit rays only -> a full picture (fill where nothing was hit)."""
    out = np.full(tuple(shape) + np.shape(value)[1:], fill, np.float32)
    out[on] = value
    return out


# ---------------------------------------------------------------- shapes (distance from points p (N, 3))

def _v(c):
    """A centre or size: three numbers, or three per point (any of them an array)."""
    if all(np.ndim(x) == 0 for x in c): return np.asarray(c, np.float32)
    return np.stack(np.broadcast_arrays(*[np.asarray(x, np.float32) for x in c]), -1)


def _len(x, y, z):
    return np.sqrt(x * x + y * y + z * z)


def sphere(p, c, r):
    c = _v(c)
    return _len(p[:, 0] - c[..., 0], p[:, 1] - c[..., 1], p[:, 2] - c[..., 2]) - r


def box(p, c, half, round_=0.0):
    c = _v(c); h = _v(half)
    qx = np.abs(p[:, 0] - c[..., 0]) - h[..., 0] + round_
    qy = np.abs(p[:, 1] - c[..., 1]) - h[..., 1] + round_
    qz = np.abs(p[:, 2] - c[..., 2]) - h[..., 2] + round_
    out = _len(np.maximum(qx, 0), np.maximum(qy, 0), np.maximum(qz, 0))
    return out + np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0) - round_


def column(p, c, r, y0, y1):
    """An upright cylinder at (x, z) = c, radius r, from y0 to y1."""
    d = np.hypot(p[:, 0] - c[0], p[:, 2] - c[1]) - r; h = np.abs(p[:, 1] - (y0 + y1) / 2) - (y1 - y0) / 2
    return np.minimum(np.maximum(d, h), 0) + np.hypot(np.maximum(d, 0), np.maximum(h, 0))


def disc(p, c, r, thick):
    """A flat round slab lying on the ground plane at height c[1]."""
    return column(p, (c[0], c[2]), r, c[1] - thick, c[1] + thick)


def torus(p, c, big, small):
    c = _v(c)
    return np.hypot(np.hypot(p[:, 0] - c[..., 0], p[:, 2] - c[..., 2]) - big, p[:, 1] - c[..., 1]) - small


def capsule(p, a, b, r):
    a = np.float32(a); b = np.float32(b); ba = b - a
    px, py, pz = p[:, 0] - a[0], p[:, 1] - a[1], p[:, 2] - a[2]
    h = np.clip((px * ba[0] + py * ba[1] + pz * ba[2]) / (ba @ ba), 0, 1)
    return _len(px - ba[0] * h, py - ba[1] * h, pz - ba[2] * h) - r


def lazy(p, bound, f, pad=.3):
    """A shape that sits inside a simple bound: its exact distance f(p) is worked out only for the points within `pad`
    of the bound (a lower bound on the distance, e.g. a sphere around it); far points keep the bound. Same picture,
    much less work when the shape is small in the frame."""
    d = np.asarray(bound, np.float32).copy(); m = d < pad
    if m.any(): d[m] = f(p[m])
    return d


def smin(a, b, k=.2):
    """A union that melts the two together over a distance k."""
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def which(*ds):
    """Which shape is nearest at each point (0, 1, ...): the material of a hit."""
    return np.argmin(np.stack(ds), 0)
