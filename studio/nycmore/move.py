"""Time and motion for the New York films: beats, smooth keyed curves, headings, and keys half a frame either side so that Blender blurs what moves."""
import math
import numpy as np
from mathutils import Matrix, Quaternion, Vector


def ease(x, a=0.0, b=1.0): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def lerp(a, b, x): return a + (b - a) * x
def pulse(x, w=.12, k=9.0): """0 before 0, up within w, then dies away"""; return 0.0 if x < 0 else min(1, x / w) * math.exp(-k * max(0, x - w))
def bump(t, a, b): return math.sin(math.pi * min(1, max(0, (t - a) / (b - a)))) ** 2


class Curve:
    """Keys (t, value...) joined by a C1 curve (monotone slopes for one number, so nothing overshoots; Catmull for places)."""
    def __init__(self, keys, mono=False, loop=None):
        self.t = np.array([k[0] for k in keys], float); v = [np.atleast_1d(np.asarray(k[1] if len(k) == 2 else k[1:], float)) for k in keys]; self.v = np.array(v); t, v = self.t, self.v; d = np.diff(v, axis=0) / np.diff(t)[:, None]; h = np.diff(t)[:, None]; m = np.zeros_like(v); m[1:-1] = (d[:-1] * h[1:] + d[1:] * h[:-1]) / (h[1:] + h[:-1]); m[0], m[-1] = d[0] * 0, d[-1] * 0
        if mono: s = np.sign(d[:-1]) == np.sign(d[1:]); lim = 3 * np.minimum(np.abs(d[:-1]), np.abs(d[1:])); m[1:-1] = np.where(s, np.clip(m[1:-1], -lim, lim), 0)
        self.m = m
    def slope(self, i, m): self.m[i] = m; return self
    def __call__(self, t):
        T = self.t; t = min(max(t, T[0]), T[-1] - 1e-9); i = int(np.searchsorted(T, t, 'right') - 1); h = T[i + 1] - T[i]; s = (t - T[i]) / h; a = 2 * s ** 3 - 3 * s * s + 1; b = s ** 3 - 2 * s * s + s; c = -2 * s ** 3 + 3 * s * s; d = s ** 3 - s * s; r = a * self.v[i] + b * h * self.m[i] + c * self.v[i + 1] + d * h * self.m[i + 1]; return float(r[0]) if len(r) == 1 else r


def look(p, at, roll=0.0): q = (Vector(at) - Vector(p)).to_track_quat('-Z', 'Y'); return q @ Quaternion((0, 0, 1), roll)
def facing(d, roll=0.0, up=(0, 0, 1)):
    """A rotation whose +x looks along d, its back up, rolled to the right by roll."""
    x = Vector(d).normalized(); y = Vector(up).cross(x); y = y.normalized() if y.length > 1e-4 else Vector((0, 1, 0)); z = x.cross(y); return Matrix((x, y, z)).transposed().to_quaternion() @ Quaternion((1, 0, 0), roll)


def key(o, f, a, b):
    """Object o is at a = (place, quaternion[, scale]) half a frame before f and at b half a frame after."""
    o.animation_data_clear(); o.rotation_mode = 'QUATERNION'; qa, qb = Quaternion(a[1]), Quaternion(b[1])
    if qa.dot(qb) < 0: qb.negate()
    for fr, (p, q, *s) in ((f - .5, (a[0], qa, *a[2:])), (f + .5, (b[0], qb, *b[2:]))):
        o.location = p; o.rotation_quaternion = q; o.keyframe_insert('location', frame=fr); o.keyframe_insert('rotation_quaternion', frame=fr)
        if s: o.scale = s[0]; o.keyframe_insert('scale', frame=fr)


def key_shape(o, f):
    k = o.data.shape_keys; k.animation_data_clear(); b = k.key_blocks['b']
    for fr, v in ((f - .5, 0.0), (f + .5, 1.0)): b.value = v; b.keyframe_insert('value', frame=fr)
