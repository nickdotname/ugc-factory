"""The workshop kit of `soundbuild` (studio/soundbuild_video.py): gloved hands, wax, paper, a bench by a window. Blender only.

Built on studio/realkit (bl.py: materials, light, camera; tex.py: drawn wood, plaster, paper). One unit is about 4 cm. Everything is made
here from numbers; the only pictures are the CC0 skies that ship inside Blender. The builder is a pair of gloves and two sleeves: no face, no skin."""
import math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'realkit'))
import bpy
import bl, tex
from bl import Mat, srgb
from mathutils import Matrix, Vector

TAU = math.tau; V3 = lambda *a: np.array(a, float)
RED, NAVY, CREAM, COPPER, WAX, WALL = '#8e2f22', '#2c3a5a', '#c08a4c', '#c9764a', '#a4530f', '#5f6673'


def T(x=0, y=0, z=0): m = np.eye(4); m[:3, 3] = x, y, z; return m
def S(x=1, y=None, z=None): return np.diag([x, x if y is None else y, x if z is None else z, 1.0])
def R(ax, a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4); i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[ax]; m[i, i] = m[j, j] = c; m[i, j] = -s; m[j, i] = s; return m
def at(o, M): o.matrix_world = Matrix(np.asarray(M).tolist())
def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
def ease(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def step(t, a, b): return ease((t - a) / max(1e-6, b - a))
def mix(a, b, k): return np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k


# ---- shapes: (vertices, quads) ---------------------------------------------------------------------------------------------------
def grid(n, m, wrap=False):
    a = np.arange(n * m).reshape(n, m); b = np.concatenate([a, a[:, :1]], 1) if wrap else a
    return np.stack([b[:-1, :-1], b[:-1, 1:], b[1:, 1:], b[1:, :-1]], -1).reshape(-1, 4)
def lathe(prof, n=64):
    """[(radius, height)] turned round Z."""
    p = np.asarray(prof, float); a = np.linspace(0, TAU, n, endpoint=False); return np.stack([p[:, :1] * np.cos(a), p[:, :1] * np.sin(a), p[:, 1:] * np.ones_like(a)], -1).reshape(-1, 3), grid(len(p), n, True)
def rounded(prof, n=6):
    """A profile rounded through its points (Catmull-Rom)."""
    p = np.asarray(prof, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); o = []
    for i in range(1, len(q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False): a, b, c, d = q[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(o + [p[-1]])
def disc(r, h, bev=.03, n=64, hole=0.0):
    """A turned disc from z -h/2 to h/2 with broken edges."""
    a, b = h / 2, min(bev, h / 3); return lathe([(hole, -a), (r - b, -a), (r - b * .3, -a + b * .3), (r, -a + b), (r, a - b), (r - b * .3, a - b * .3), (r - b, a), (hole, a)] + ([(hole, -a)] if hole else []), n)
def tube(path, r, n=16, cap=True):
    p = np.asarray(path, float); k = len(p); r = np.broadcast_to(np.asarray(r, float), (k,)); d = unit(np.gradient(p, axis=0)); up = V3(0, 0, 1) if abs(d[0][2]) < .9 else V3(0, 1, 0); x = unit(np.cross(up, d[0])); xs = []
    for i in range(k): x = unit(x - d[i] * np.dot(x, d[i])); xs.append(x)
    xs = np.array(xs); ys = np.cross(d, xs); a = np.linspace(0, TAU, n, endpoint=False); v = (p[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * xs[:, None] + np.sin(a)[None, :, None] * ys[:, None])).reshape(-1, 3); f = grid(k, n, True)
    if cap: v = np.vstack([v, p[0], p[-1]]); i = np.arange(n); j = (i + 1) % n; a = k * n; f = np.vstack([f, np.stack([j, i, np.full(n, a), np.full(n, a)], 1), np.stack([(k - 1) * n + i, (k - 1) * n + j, np.full(n, a + 1), np.full(n, a + 1)], 1)])
    return v, f
def gear(r, teeth, w, h=.16, spokes=0):
    """A spur gear round Z: a toothed rim, and either a web or spokes."""
    m = teeth * 8; a = np.arange(m) / m * TAU; q = (np.arange(m) % 8); rr = np.where((q >= 1) & (q <= 3), r + h / 2, r - h / 2); rr = np.where((q == 0) | (q == 4), r, rr); hub = r - h * 2.2 if spokes else .12
    P = [np.full(m, hub), rr, rr, np.full(m, hub), np.full(m, hub)]; Z = [-w / 2, -w / 2, w / 2, w / 2, -w / 2]
    v = np.stack([np.stack([p * np.cos(a), p * np.sin(a), np.full(m, z)], -1) for p, z in zip(P, Z)]).reshape(-1, 3); out = [(v, grid(5, m, True))]
    if spokes: out += [tube([[.2 * math.cos(b), .2 * math.sin(b), 0], [(hub + .02) * math.cos(b), (hub + .02) * math.sin(b), 0]], [.15, .10], 10) for b in np.arange(spokes) / spokes * TAU] + [disc(.34, w * 1.25, .05, 32)]
    return out
def screw(r, pitch, length, depth=.07, n=40):
    """A threaded rod along Z from 0: the surface itself is the helix."""
    m = int(length / pitch * 14); z = np.linspace(0, length, m)[:, None]; a = np.linspace(0, TAU, n, endpoint=False)[None]; k = (z / pitch - a / TAU) % 1; rr = r - depth * (np.abs(k - .5) * 2) ** .8
    return np.stack([rr * np.cos(a), rr * np.sin(a), z * np.ones_like(a)], -1).reshape(-1, 3), grid(m, n, True)


def put(shape, mat, M=None, smooth=True, sharp=38, name='x', along='X', lay=None):
    """A thing (one shape or a list) in the scene; angles sharper than `sharp` degrees stay edges."""
    L = shape if isinstance(shape, list) else [shape]; V, F, k = [], [], 0
    for v, f in L: V.append(v); F.append(f + k); k += len(v)
    v, f = np.vstack(V), np.vstack(F); me = bpy.data.meshes.new(name); tri = f[:, 2] == f[:, 3]; cnt = np.where(tri, 3, 4); keep = np.ones(f.shape, bool); keep[tri, 3] = False; ix = f[keep]
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype('f4').ravel()); me.loops.add(len(ix)); me.loops.foreach_set('vertex_index', ix.astype('i4')); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(cnt)[:-1]]).astype('i4')); me.polygons.foreach_set('use_smooth', np.full(len(f), smooth)); me.update(calc_edges=True); me.validate()
    if smooth and sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
    me.materials.append(mat.m if isinstance(mat, Mat) else mat); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.rotation_mode = 'QUATERNION'
    if lay: bl.lay(o, lay, along)
    if M is not None: at(o, M)
    return o


class Live:
    """A mesh whose points are set anew every frame (the shape keeps its size)."""
    def __init__(s, shape, mat, name='live'): s.o = put(shape, mat, sharp=0, name=name); s.n = len(shape[0])
    def set(s, v): s.o.data.vertices.foreach_set('co', np.asarray(v, 'f4').ravel()); s.o.data.update()


class Group:
    """Things that move together."""
    def __init__(s, M=None): s.e = bpy.data.objects.new('group', None); bpy.context.collection.objects.link(s.e); s.e.rotation_mode = 'QUATERNION'; M is not None and at(s.e, M)
    def add(s, *obs, M=None):
        for o in obs:
            e = o.e if isinstance(o, Group) else o; m = e.matrix_world.copy() if M is None else Matrix(M.tolist()); e.parent = s.e; e.matrix_parent_inverse = Matrix.Identity(4); e.matrix_basis = m
        return obs[0] if len(obs) == 1 else obs
    def at(s, M): at(s.e, M); return s


# ---- stuff -----------------------------------------------------------------------------------------------------------------------
_K = {}
def once(key, make):
    if key not in _K: _K[key] = make()
    return _K[key]


def steel(rough=.3, col='#b9b6b0'): return once(('steel', rough, col), lambda: _steel(rough, col))
def _steel(rough, col):
    m = Mat('steel'); v = m.coords((1, 1, 1)); f = m.noise(m.coords((40, 40, 1.5)), 3, 4, .7); p = m.noise(v, 1.8, 5, .65)
    m.set(Base_Color=m.mix(m.ramp(p, (.4, 0.0), (.75, .55)), srgb(col), srgb('#6d645a')), Metallic=1.0, Roughness=m.math('ADD', m.math('MULTIPLY', f, .22), rough - .1), Normal=m.bump(f, .05, .01)); return m


def copper(rough=.24, col=COPPER, dull='#7a3d22'): return once(('copper', rough, col), lambda: _copper(rough, col, dull))
def _copper(rough, col, dull):
    m = Mat('copper'); v = m.coords(); p = m.noise(v, 1.1, 6, .62, .4); q = m.noise(v, 9, 5, .7)
    m.set(Base_Color=m.mix(m.ramp(p, (.42, 0.0), (.72, .75)), srgb(col), srgb(dull)), Metallic=1.0, Roughness=m.math('ADD', m.math('MULTIPLY', q, .26), rough - .1), Normal=m.bump(m.noise(v, 5, 3), .05, .03)); return m


def enamel(col=RED, chipped=.8): return once(('enamel', col), lambda: _enamel(col, chipped))
def _enamel(col, chipped):
    """Old machine paint: thick, a little uneven, worn through to grey iron on the edges and in a few spots."""
    m = Mat('enamel'); v = m.coords(); c = srgb(col); n = m.noise(v, 1.6, 5, .6); bv = m('ShaderNodeBevel', dict(samples=4), Radius=.07); g = m('ShaderNodeNewGeometry'); e = m('ShaderNodeVectorMath', dict(operation='DOT_PRODUCT'), i0=bv.outputs[0], i1=g.outputs['Normal']).outputs['Value']
    edge = m.math('MULTIPLY', m.ramp(e, (.90, 1.0), (.985, 0.0)), m.ramp(m.noise(v, 6, 6, .75), (.44, 0.0), (.56, chipped))); base = m.mix(m.ramp(n, (.35, 0.0), (.75, .30)), c, tuple(x * .55 for x in c[:3]) + (1,))
    m.set(Base_Color=m.mix(edge, base, srgb('#6a635c')), Metallic=edge, Roughness=m.math('ADD', m.math('MULTIPLY', m.noise(v, 12, 5, .7), .28), .20), Coat_Weight=.25, Coat_Roughness=.15, Normal=m.bump(m.noise(v, 7, 4, .6), .10, .04)); return m


def wax(col=WAX, groove=None):
    """Soft brown wax: light goes a little way in. groove: a picture of the spiral (kit.groove_picture)."""
    m = Mat('wax'); v = m.coords(shift=False); n = m.noise(v, 1.3, 5, .6, .6); c = srgb(col); base = m.mix(m.ramp(n, (.35, 0.0), (.7, .45)), c, tuple(x * .55 for x in c[:3]) + (1,))
    m.set(Base_Color=base, Roughness=m.math('ADD', m.math('MULTIPLY', m.noise(v, 4, 4), .2), .24), Subsurface_Weight=.35, Subsurface_Radius=(.9, .35, .12), Subsurface_Scale=.22, Coat_Weight=.25, Coat_Roughness=.18, Normal=m.bump(m.noise(v, 6, 4, .6), .06, .03)); m.base = base; return m


def leather(col=CREAM): return once(('leather', col), lambda: _leather(col))
def _leather(col):
    m = Mat('leather'); v = m.coords(shift=False); a = m.noise(v, 1.1, 5, .62); b = m.noise(v, 26, 4, .7); vo = m('ShaderNodeTexVoronoi', dict(feature='DISTANCE_TO_EDGE'), Vector=v, Scale=11.0, Randomness=1.0).outputs['Distance']; c = srgb(col)
    wr = m.noise(v, 3.2, 5, .55, 1.6); base = m.mix(m.ramp(a, (.40, 0.0), (.70, .55)), c, srgb('#8a5a2c')); base = m.mix(m.ramp(m.noise(v, 2.1, 6, .7), (.58, 0.0), (.72, .45)), base, srgb('#5a3a20'))
    h = m.math('ADD', m.math('MULTIPLY', m.ramp(vo, (0.0, 0.0), (.16, 1.0)), .3), m.math('ADD', m.math('MULTIPLY', b, .35), m.math('MULTIPLY', wr, .7))); m.set(Base_Color=base, Roughness=.82, Sheen_Weight=.25, Sheen_Roughness=.5, Specular_IOR_Level=.3, Normal=m.bump(h, .55, .05)); return m


def cloth(col=NAVY, scale=7.0): return once(('cloth', col), lambda: _cloth(col, scale))
def _cloth(col, scale):
    m = Mat('cloth'); v = m.coords(shift=False); c = srgb(col); w1 = m('ShaderNodeTexWave', dict(wave_type='BANDS', bands_direction='DIAGONAL'), Vector=v, Scale=scale, Distortion=.6, Detail=2.0).outputs['Fac']; n = m.noise(v, 1.4, 5, .6); f = m.noise(v, 40, 3, .7)
    base = m.mix(m.ramp(n, (.35, 0.0), (.7, .4)), c, tuple(min(1, x * 1.9 + .012) for x in c[:3]) + (1,)); base = m.mix(m.math('MULTIPLY', w1, .35), base, tuple(min(1, x * 2.4 + .02) for x in c[:3]) + (1,))
    m.set(Base_Color=base, Roughness=.95, Sheen_Weight=.4, Specular_IOR_Level=.2, Normal=m.bump(m.math('ADD', m.math('MULTIPLY', w1, .5), f), .4, .02)); return m


def paper(col='#efe4cb'): return once(('paper', col), lambda: _paper(col))
def _paper(col):
    m = bl.picture(('paper', col), lambda: tex.paper(np.random.default_rng(3), col), .88, .08, .35, .012, 7.0); t = m('ShaderNodeBsdfTranslucent', Color=srgb('#f6e2ba')); a = m('ShaderNodeMixShader', i0=.32); m.t.links.new(m.b.outputs[0], a.inputs[1]); m.t.links.new(t.outputs[0], a.inputs[2]); m.t.links.new(a.outputs[0], m.out.inputs[0]); return m


def rope(): return once('rope', lambda: _rope())
def _rope():
    m = Mat('rope'); v = m.coords((1, 1, 1), shift=False); w = m('ShaderNodeTexWave', dict(bands_direction='DIAGONAL'), Vector=v, Scale=6.0, Distortion=1.0).outputs['Fac']; m.set(Base_Color=m.mix(w, srgb('#6e5533'), srgb('#c2a676')), Roughness=.95, Normal=m.bump(w, .8, .03)); return m
def glow(col, k): m = Mat('glow'); e = m('ShaderNodeEmission', Color=srgb(col), Strength=k); m.t.links.new(e.outputs[0], m.out.inputs[0]); return m


# ---- a hand in a work glove: a field of rounded bones, meshed --------------------------------------------------------------------
def nets(f, lo, h):
    """Naive surface nets: the zero surface of a sampled field as even quads."""
    s = f < 0; n = np.array(f.shape) - 1; idx = -np.ones(n, int); P = np.zeros((*n, 3)); C = np.zeros(n)
    for ax in range(3):
        o = [k for k in range(3) if k != ax]
        for a in (0, 1):
            for b in (0, 1):
                q0 = [slice(0, -1)] * 3; q1 = [slice(0, -1)] * 3; q1[ax] = slice(1, None)
                for k, w in zip(o, (a, b)): q0[k] = q1[k] = slice(w, f.shape[k] - 1 + w)
                f0, f1 = f[tuple(q0)], f[tuple(q1)]; c = (f0 < 0) != (f1 < 0); t = np.where(c, f0 / np.where(c, f0 - f1, 1), 0); v = np.zeros((*n, 3)); v[..., ax] = t; v[..., o[0]] = a; v[..., o[1]] = b; P += v * c[..., None]; C += c
    on = C > 0; idx[on] = np.arange(on.sum()); g = np.stack(np.nonzero(on), -1); v = lo + h * (g + P[on] / C[on][:, None]); F = []
    for ax in range(3):
        o = [(ax + 1) % 3, (ax + 2) % 3]; q0 = [slice(1, -1)] * 3; q1 = [slice(1, -1)] * 3; q0[ax] = slice(0, -1); q1[ax] = slice(1, None); a, b = s[tuple(q0)], s[tuple(q1)]; w = np.stack(np.nonzero(a != b), -1)
        if not len(w): continue
        inside = a[tuple(w.T)]; w = w.copy(); w[:, o[0]] += 1; w[:, o[1]] += 1; k = []
        for da, db in ((-1, -1), (0, -1), (0, 0), (-1, 0)): e = w.copy(); e[:, o[0]] += da; e[:, o[1]] += db; k.append(idx[tuple(e.T)])
        q = np.stack(k, 1); F.append(np.where(inside[:, None], q, q[:, ::-1]))
    F = np.vstack(F); return v, F[(F >= 0).all(1)]


def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def capsule(P, a, b, r0, r1): d = b - a; t = np.clip(((P - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(P - a - t[..., None] * d, axis=-1) - (r0 + (r1 - r0) * t)


FING = [(-.86, 2.45, (1.02, .66, .52), .355), (-.29, 2.60, (1.12, .74, .54), .37), (.30, 2.52, (1.02, .70, .52), .355), (.86, 2.28, (.80, .52, .46), .32)]      # base x, y, bone lengths, radius: index to little
POSES = {                                        # bends of each finger in degrees (three joints), then the thumb's three points after its root
    'pinch': ([(58, 42, 22), (62, 46, 24), (70, 62, 34), (76, 66, 38)], [(-1.35, 1.65, -.72), (-1.18, 2.35, -1.25), (-.82, 2.92, -1.62)]),
    'tips': ([(48, 34, 16), (52, 36, 18), (58, 46, 24), (64, 52, 28)], [(-1.42, 1.70, -.75), (-1.15, 2.55, -1.35), (-.72, 3.22, -1.80)]),
    'grip': ([(78, 82, 52), (80, 84, 52), (80, 84, 52), (80, 82, 50)], [(-1.40, 1.50, -.80), (-1.05, 2.05, -1.50), (-.35, 2.35, -1.85)]),
    'cup': ([(38, 40, 26), (38, 42, 26), (40, 42, 26), (42, 42, 26)], [(-1.75, 1.45, -.85), (-1.95, 2.10, -1.45), (-1.85, 2.70, -1.90)]),
    'flat': ([(10, 12, 8), (8, 10, 8), (10, 12, 8), (14, 14, 10)], [(-1.65, 1.35, -.30), (-1.95, 2.05, -.45), (-2.05, 2.65, -.55)]),
    'point': ([(10, 12, 8), (72, 82, 52), (78, 84, 52), (80, 82, 50)], [(-1.35, 1.50, -.80), (-1.00, 2.10, -1.35), (-.40, 2.45, -1.62)])}


def bones(pose):
    """-> ([(finger, a, b, r0, r1)], the point between thumb and first finger)"""
    B, th = POSES[pose] if isinstance(pose, str) else pose; out = []; tip = None
    for i, ((x, y, L, r), bend) in enumerate(zip(FING, B)):
        p = V3(x, y, 0); a = 0; sp = (-.07, -.02, .03, .09)[i]
        for j, (l, q) in enumerate(zip(L, bend)): a += math.radians(q); n = p + l * V3(math.sin(sp) * math.cos(a), math.cos(sp) * math.cos(a), -math.sin(a)); out.append((i, p, n, r * (1.0, .96, .92)[j], r * (.96, .92, .90)[j])); p = n
        if i == 0: tip = p
    p = V3(-.80, .55, -.12)
    for j, n in enumerate(th): n = V3(*n); out.append((4, p, n, (.50, .42, .38)[j], (.42, .38, .36)[j])); p = n
    return out, (tip + p) / 2


def glove_mesh(pose, h=.055):
    lo, hi = V3(-2.6, -.95, -3.1), V3(1.5, 5.7, .95); n = np.ceil((hi - lo) / h).astype(int) + 1; P = np.stack(np.meshgrid(*[lo[k] + h * np.arange(n[k]) for k in range(3)], indexing='ij'), -1); bs, pinch = bones(pose)
    q = np.abs(P - V3(.0, 1.35, 0)) - V3(.82, .92, .10); palm = np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - .40; e = P * V3(1, 1, 1.45); wrist = capsule(e, V3(0, -.9, 0), V3(0, .7, 0), .86, .84) * .8; body = smin(palm, wrist, .35); parts = {}
    for i, a, b, r0, r1 in bs: d = capsule(P, a, b, r0, r1); parts[i] = smin(parts[i], d, .10) if i in parts else d
    for i, a, b, r0, r1 in bs:                   # creases where a finger bends, a seam along its back
        u = unit(b - a); w = (P - a) @ u; near = np.linalg.norm(P - a, axis=-1) < r0 * 1.7; parts[i] = parts[i] + near * .020 * np.cos(np.clip(w / .13, -3, 3) * math.pi) * np.exp(-(w / .22) ** 2)
    f = body
    for i in (4, 0, 1, 2, 3): f = smin(f, parts[i], .30 if i == 4 else .16) if i in (4,) else smin(f, parts[i], .13)
    f = np.where(P[..., 1] < -.75, np.maximum(f, -.75 - P[..., 1]), f); v, F = nets(f, lo, h); return v, F, pinch


def seam_lines(pose, v):
    """Where the leather is sewn: down the side of every finger, and three darts on the back of the hand."""
    from mathutils.kdtree import KDTree
    kd = KDTree(len(v)); [kd.insert(p, i) for i, p in enumerate(v)]; kd.balance(); bs, _ = bones(pose); out = []
    def onto(P): return np.array([np.array(kd.find(p)[0]) for p in P])
    def soft(P): Q = P.copy(); [Q.__setitem__(slice(1, -1), (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4) for _ in range(4)]; return Q
    for i in range(5):
        b = [q for q in bs if q[0] == i]; P = [b[0][1]] + [q[2] for q in b]; tip = P[-1] + unit(P[-1] - P[-2]) * b[-1][4]; P = rounded(P + [tip], 7); d = unit(np.gradient(P, axis=0))
        for sd in ((-1,) if i == 4 else (-1, 1)): side = unit(np.cross(d, unit(np.cross(V3(sd, 0, 0), d)) if i < 4 else V3(0, 0, sd))); side = np.where((side * V3(sd, 0, 0)).sum(1, keepdims=True) < 0, -side, side) if i < 4 else side; r = np.linspace(b[0][3], b[-1][4] * .2, len(P))[:, None] * (1.0 if i < 4 else 1); out.append(soft(onto(P + side * r)))
    for x0, x1 in ((-.62, -.45), (-.02, .0), (.58, .42)): y = np.linspace(2.35, .55, 16); out.append(soft(onto(np.stack([np.linspace(x0, x1, 16), y, np.full(16, .7)], 1))))
    return out


_G = {}
class Hand:
    """A glove and its sleeve. side 'r' or 'l'. hold(M): the pinch point goes to M's origin, fingers along M's +Y, palm to its -Z."""
    def __init__(s, pose='pinch', side='r', cuff=RED, sleeve=NAVY, bend=(0, 0), arm=9.0):
        if pose not in _G: _G[pose] = glove_mesh(pose)
        v, f, pinch = _G[pose]; seams = seam_lines(pose, v); k = 1 if side == 'r' else -1; F = V3(k, 1, 1); s.pinch = pinch * F; s.g = Group(); g = put((v * F, f if k > 0 else f[:, ::-1]), leather(), sharp=0, name='glove'); m = g.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = 3; s.g.add(g); s.g.add(put([tube(q * F, .015, 6) for q in seams], bl.plain('#4a2a14', .8), sharp=0, name='seams'))
        a = np.linspace(0, TAU, 60, endpoint=False); y = np.linspace(-1.75, -.35, 26); rib = 1 + .018 * np.sin(a * 30)[None]; rr = (.90 + .05 * np.cos((y + 1.0) * 2.2))[:, None] * rib; s.g.add(put((np.stack([rr * np.cos(a), np.broadcast_to(y[:, None], rr.shape), rr * .76 * np.sin(a)], -1).reshape(-1, 3), grid(26, 60, True)[:, ::-1]), cloth(cuff, 14.0), sharp=0, name='cuff'))
        n = 90; y = -1.45 - np.linspace(0, arm, n); r = np.random.default_rng(4); w = np.linspace(0, 1, n); base = 1.02 + .55 * w ** .8; ph = r.uniform(0, TAU, 9); fold = sum(.045 * np.sin(y[:, None] * (1.9 + .7 * i) + (1 + i % 3) * a[None] * (1 if i % 2 else -1) + ph[i]) / (1 + .25 * i) for i in range(6)); fold += .05 * np.exp(-((np.abs(y + 1.75)[:, None]) / .12) ** 2)
        rr = base[:, None] + fold * (np.minimum(1, w * 9)[:, None] + .15); drop = np.stack([bend[0] * w ** 1.6, bend[1] * w ** 1.6], 1); rim = np.stack([.90 * np.cos(a), np.full(60, -1.75), .72 * np.sin(a)], -1)
        v = np.stack([rr * np.cos(a) + drop[:, :1], np.broadcast_to(y[:, None], rr.shape), rr * .84 * np.sin(a) + drop[:, 1:]], -1).reshape(-1, 3); s.g.add(put((np.vstack([rim, v]), grid(n + 1, 60, True)), cloth(sleeve), sharp=0, name='sleeve'))
    def hold(s, M): s.g.at(np.asarray(M) @ T(*-s.pinch)); return s
    def at(s, M): s.g.at(M); return s
    def hide(s, h=True):
        for o in s.g.e.children: o.hide_render = h


def aim(p, d, up=(0, 0, 1), roll=0.0):
    """A frame at p whose +Y is d and whose +Z leans to `up`."""
    y = unit(d); x = unit(np.cross(y, up)); z = np.cross(x, y); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, p; return m @ R('y', roll)


# ---- the room --------------------------------------------------------------------------------------------------------------------
def room(expo=0.0, sunny=1.0, back=True, top=True, beams=(1.5, 0, 4.5), turn=2.2):
    """A bench at z 0 in front of a wall, a window at the left. Light comes from there, late in the morning."""
    sc = bpy.context.scene; sc.view_settings.exposure = expo; bl.sky('interior', .24, turn); way = bl.toward((-78, 37)); bl.sun(way, 5.6 * sunny, '#ffdca6', .9); beams and bl.window_shadow(way, beams, (5.2, 6.4), .55, 30, 3, 2); bl.area((-15, -5, 13), (0, 0, 2), (9, 11), 5200, '#e4eeff'); bl.area((9, -13, 11), (0, 0, 3), (10, 8), 900, '#ffd9ae')
    if top: bl.boards(46, 17, 5, bl.wood('beech', .5, 13.0), 0.0, 1.5, .9, .02); bl.box((46, .5, 2.2), (0, -7.1, -1.4), bl.wood('oak', .5, 13.0), .05)
    if not back: return
    w = bl.plaster(WALL, 18.0); fr = bl.paint('#d9d2c4', .5, .1); bl.box((200, .5, 60), (0, 19, 14), w, 0); r = np.random.default_rng(8); oak = bl.wood('walnut', .55, 12.0)
    g = glow('#eaf3ff', 5.0); x0, x1, z0, z1 = -13.5, -4.0, 5.5, 20.0; bl.box((x1 - x0, .1, z1 - z0), ((x0 + x1) / 2, 18.7, (z0 + z1) / 2), g, 0)
    for k in range(3): bl.box((.45, .6, z1 - z0 + 1), (x0 + (x1 - x0) * k / 2, 18.4, (z0 + z1) / 2), fr, .04)
    for k in range(4): bl.box((x1 - x0 + 1, .6, .45), ((x0 + x1) / 2, 18.4, z0 + (z1 - z0) * k / 3), fr, .04)
    for z in (7.2, 12.4): bl.box((15, 3, .45), (8.5, 17, z), oak, .04)
    for z in (7.45, 12.65):
        x = 1.8
        while x < 15.4:
            h, q = r.uniform(1.4, 3.3), r.uniform(.5, 1.05); k = r.integers(4); m = (copper(.35), enamel('#2f4a6b', .4), bl.porcelain('#e7ddc8', .3), enamel(RED, .5))[k]; x += q
            put(lathe(rounded([(0, 0), (q, 0), (q, h * .7), (q * .55, h * .85), (q * .5, h), (0, h)], 4) if k != 1 else [(0, 0), (q, 0), (q, h), (q * .9, h), (q * .9, h + .12), (0, h + .12)], 28), m, T(x, 16.6 + r.uniform(-.5, .5), z)); x += q + r.uniform(.1, .7)
    for i, x in enumerate(np.arange(3.0, 15, 2.0)):              # tools on nails
        L = 3.6 - .35 * (i % 3); put([tube([[0, 0, 0], [0, 0, L * .55]], .22, 10), tube([[0, 0, L * .55], [0, 0, L]], .09, 8)] + ([tube([[-.6, 0, L], [.6, 0, L]], .22, 8)] if i % 2 else []), oak if i % 3 else steel(.4), T(x, 18.3, 16.2))


def lens(s, eye, look, width, focus=None, blur=.10, roll=0.0): s.cam.look(eye, look, width, focus, blur)
