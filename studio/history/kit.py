"""The toy kit of `history` (studio/history_video.py): vinyl-toy people with acting faces, real materials and a dancing crowd.

Everything is made here from numbers (numpy -> bpy meshes, procedural Cycles shaders); nothing is loaded. A part is laid into a
Geo with a material name, a colour and its own local coordinates (`loc`: wood grain and weave follow the part, not the world).
Units: a toy person is about 2.1 high, feet at z 0, looking down -Y. Blender only."""
import math
import numpy as np
import bpy
from mathutils import Matrix, Vector

TAU = math.tau
RNG = np.random.default_rng(7)


def T(x=0, y=0, z=0): return np.array([[1, 0, 0, x], [0, 1, 0, y], [0, 0, 1, z], [0, 0, 0, 1.0]])
def S(x=1, y=None, z=None): return np.diag([x, x if y is None else y, x if z is None else z, 1.0])
def R(axis, a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4); i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[axis]
    m[i, i] = m[j, j] = c; m[i, j] = -s; m[j, i] = s; return m
def P(m, v): return v @ m[:3, :3].T + m[:3, 3]
def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
def frame_to(d, up=(0, 0, 1)):
    """A rotation whose +Z is d."""
    z = unit(d); x = np.cross(up, z); x = unit(x) if np.linalg.norm(x) > 1e-4 else np.array([1.0, 0, 0]); y = np.cross(z, x); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2] = x, y, z; return m
def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def back(x, k=1.9): x = min(1, max(0, x)) - 1; return 1 + (k + 1) * x ** 3 + k * x * x
def mix(a, b, k): return a + (b - a) * k
def rgb(h): h = h.lstrip('#'); return tuple(((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (0, 2, 4))


# ---- shapes: each returns (verts, faces) with faces an int array of 4 (a triangle repeats its last corner) ------------------
def grid_faces(n, m, wrap_u=False):
    """Quads of an n x m grid of points (row major)."""
    a = np.arange(n * m).reshape(n, m); b = np.concatenate([a, a[:, :1]], 1) if wrap_u else a
    return np.stack([b[:-1, :-1], b[:-1, 1:], b[1:, 1:], b[1:, :-1]], -1).reshape(-1, 4)


def ball(r=1.0, n=24, m=16, z0=-1.0, z1=1.0):
    """A sphere (or the slice between two heights of the unit sphere)."""
    th = np.linspace(math.acos(z1), math.acos(z0), m)[:, None]; ph = np.linspace(0, TAU, n, endpoint=False)[None]
    v = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th) * np.ones_like(ph)], -1).reshape(-1, 3)
    return v * np.asarray(r), grid_faces(m, n, True)[:, ::-1]


def lathe(prof, n=32, squash=1.0):
    """[(radius, z)] turned round Z."""
    p = np.asarray(prof, float); ph = np.linspace(0, TAU, n, endpoint=False)
    v = np.stack([p[:, :1] * np.cos(ph), p[:, :1] * np.sin(ph) * squash, p[:, 1:] * np.ones_like(ph)], -1).reshape(-1, 3)
    return v, grid_faces(len(p), n, True)


def smooth(prof, n=5):
    """A profile rounded through its points (Catmull-Rom)."""
    p = np.asarray(prof, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for i in range(1, len(q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = q[i - 1:i + 3]; out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    return np.array(out + [p[-1]])


def tube(path, r, n=12, flat=1.0, cap=True):
    """A tube along points; r a number or one a point; `flat` squeezes it along its second normal."""
    p = np.asarray(path, float); k = len(p); r = np.broadcast_to(np.asarray(r, float), (k,)).copy(); d = unit(np.gradient(p, axis=0))
    up = np.array([0, 0, 1.0]) if abs(d[0][2]) < .9 else np.array([0, 1.0, 0]); x = unit(np.cross(up, d[0])); xs = []
    for i in range(k): x = unit(x - d[i] * np.dot(x, d[i])); xs.append(x)
    xs = np.array(xs); ys = np.cross(d, xs); ph = np.linspace(0, TAU, n, endpoint=False)
    v = p[:, None] + r[:, None, None] * (np.cos(ph)[None, :, None] * xs[:, None] + flat * np.sin(ph)[None, :, None] * ys[:, None])
    v = v.reshape(-1, 3); f = grid_faces(k, n, True)
    if cap:
        v = np.vstack([v, p[0] - d[0] * r[0] * .5, p[-1] + d[-1] * r[-1] * .5]); a = k * n; i = np.arange(n); j = (i + 1) % n
        f = np.vstack([f, np.stack([j, i, np.full(n, a), np.full(n, a)], 1), np.stack([(k - 1) * n + i, (k - 1) * n + j, np.full(n, a + 1), np.full(n, a + 1)], 1)])
    return v, f


_BOX = None
def rbox(sx, sy, sz, r=.03):
    """A box with rounded edges and flat faces: (verts, faces, normals)."""
    global _BOX
    if _BOX is None:
        g = np.array([-1, -.55, -0.0, 0.0, .55, 1]); sg = np.array([-1, -1, -1, 1, 1, 1.0]); V, D, F = [], [], []; k = 0
        for ax in range(3):
            for s in (-1, 1):
                a, b = np.meshgrid(g, g, indexing='ij'); sa, sb = np.meshgrid(sg, sg, indexing='ij'); d = np.zeros((36, 3)); q = np.zeros((36, 3))
                u, w = (ax + 1) % 3, (ax + 2) % 3; d[:, ax] = s; d[:, u] = np.tan(a.ravel() * math.pi / 4); d[:, w] = np.tan(b.ravel() * math.pi / 4); q[:, ax] = s; q[:, u] = sa.ravel(); q[:, w] = sb.ravel()
                f = grid_faces(6, 6); D.append(unit(d)); V.append(q); F.append((f if s < 0 else f[:, ::-1]) + k); k += 36
        _BOX = np.vstack(V), np.vstack(D), np.vstack(F)
    q, d, f = _BOX; h = np.array([sx, sy, sz]) / 2; r = min(r, h.min() * .98)
    return q * (h - r) + d * r, f, d


def spikes(base, dirs, length, r, bend=(0, 0, 0)):
    """Hair: a three-sided spike with one knee at every base point."""
    b = np.asarray(base, float); d = unit(dirs); n = len(b); L = np.broadcast_to(np.asarray(length, float), (n,))[:, None]; x = unit(np.cross(d, unit(RNG.normal(size=(n, 3))))); y = np.cross(d, x); bend = np.asarray(bend, float)
    ring = lambda c, rr: [c + rr * (math.cos(a) * x + math.sin(a) * y) for a in (0, TAU / 3, 2 * TAU / 3)]
    knee = b + d * L * .55 + bend * L * .3; tip = b + d * L + bend * L; v = np.stack(ring(b, r) + ring(knee, r * .75) + [tip], 1).reshape(-1, 3); o = np.arange(n)[:, None] * 7
    f = np.vstack([o + np.array([[a, (a + 1) % 3, (a + 1) % 3 + 3, a + 3]]) for a in range(3)] + [o + np.array([[a + 3, (a + 1) % 3 + 3, 6, 6]]) for a in range(3)]); return v, f


class Geo:
    """Parts gathered into one mesh."""
    def __init__(s): s.v, s.f, s.c, s.l, s.m, s.n, s.k, s.mats = [], [], [], [], [], [], 0, []

    def add(s, shape, mat, col=(1, 1, 1), M=None, jitter=0.0, flat=False):
        v, f = shape[0], shape[1]; n = shape[2] if len(shape) > 2 else None; col = rgb(col) if isinstance(col, str) else col
        if mat not in s.mats: s.mats.append(mat)
        if n is None:
            fn = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]]); n = np.zeros_like(v)
            for k in range(4): np.add.at(n, f[:, k], fn)
            n = unit(n)
        c = np.broadcast_to(np.asarray(col, float), (len(v), 3)) * (1 + (RNG.uniform(-jitter, jitter) if jitter else 0)); s.l.append(v + RNG.uniform(-40, 40, 3)); s.c.append(c)
        if M is not None: v = P(M, v); n = unit(n @ np.linalg.inv(M[:3, :3])); f = f if np.linalg.det(M[:3, :3]) > 0 else f[:, ::-1]
        s.v.append(v); s.n.append(n); s.f.append(f + s.k); s.m.append(np.full(len(f), s.mats.index(mat))); s.k += len(v); return s

    def merge(s, g, M=None):
        """Another Geo laid into this one."""
        if not g.v: return s
        v, n, f = np.vstack(g.v), np.vstack(g.n), np.vstack(g.f); M = np.eye(4) if M is None else M; v = P(M, v); n = unit(n @ np.linalg.inv(M[:3, :3])); f = f if np.linalg.det(M[:3, :3]) > 0 else f[:, ::-1]
        for m in g.mats:
            if m not in s.mats: s.mats.append(m)
        look = np.array([s.mats.index(m) for m in g.mats]); s.v.append(v); s.n.append(n); s.f.append(f + s.k); s.c += g.c; s.l += g.l; s.m.append(look[np.concatenate(g.m)]); s.k += len(v); return s

    def mesh(s, name='part'):
        v, f, c, l, m, n = np.vstack(s.v), np.vstack(s.f), np.vstack(s.c), np.vstack(s.l), np.concatenate(s.m), np.vstack(s.n)
        tri = f[:, 2] == f[:, 3]; cnt = np.where(tri, 3, 4); start = np.concatenate([[0], np.cumsum(cnt)[:-1]]); keep = np.ones(f.shape, bool); keep[tri, 3] = False; idx = f[keep]
        me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype('f4').ravel()); me.loops.add(len(idx)); me.loops.foreach_set('vertex_index', idx.astype('i4'))
        me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', start.astype('i4')); me.polygons.foreach_set('material_index', m.astype('i4')); me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
        a = me.attributes.new('col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.hstack([c, np.ones((len(c), 1))]).astype('f4').ravel())
        a = me.attributes.new('loc', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', l.astype('f4').ravel())
        for k in s.mats: me.materials.append(material(k))
        me.update(calc_edges=True); me.normals_split_custom_set_from_vertices(n.tolist()); return me

    def obj(s, name='part', M=None): return put(s.mesh(name), M)


def put(mesh, M=None, name=None):
    o = bpy.data.objects.new(name or getattr(mesh, 'name', 'x'), mesh); bpy.context.scene.collection.objects.link(o)
    if M is not None: at(o, M)
    return o
def at(o, M): o.matrix_world = Matrix(M.tolist())


class Eye:
    """An eyeball and its two lids turning inside a stretched space (Blender keeps the shear only through a parent)."""
    def __init__(s, ball_, lids_=()):
        s.e = put(None, name='eye'); s.o = [put(m) for m in (ball_, *lids_)]
        for o in s.o: o.parent = s.e
    def set(s, E, look=(0, 0), up=.4, low=-.6, slant=0.0):
        at(s.e, E); ms = [R('z', look[0] * .5) @ R('x', -look[1] * .42), R('y', slant) @ R('x', -up), R('x', low)]
        for o, m in zip(s.o, ms): o.matrix_basis = Matrix(m.tolist())


class Dyn:
    """A mesh whose points are computed anew every frame. fn(*args) -> [(shape, mat, colour)], always the same shapes."""
    def __init__(s, fn, *args):
        s.fn = fn; g = Geo()
        for sh, mat, col in fn(*args): g.add(sh, mat, col)
        s.o = g.obj('dyn'); s.me = s.o.data; s.me.attributes.remove(s.me.attributes['custom_normal']) if 'custom_normal' in s.me.attributes else None

    def set(s, *args): s.me.vertices.foreach_set('co', np.vstack([q[0][0] for q in s.fn(*args)]).astype('f4').ravel()); s.me.update(); s.o.data.update_tag()


# ---- materials ---------------------------------------------------------------------------------------------------------
_M = {}
LEVEL = {}                                       # glow name -> the node that holds its strength (set every frame)


def material(name):
    if name not in _M or _M[name].name not in bpy.data.materials: _M[name] = _make(name)
    return _M[name]


def _make(name):
    kind = name.split(':')[0]; m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new
    def N(t, **k):
        n = nt.nodes.new('ShaderNode' + t)
        for a, v in k.items():
            if a.startswith('_'): setattr(n, a[1:], v)
            else: n.inputs[a.replace('__', ' ')].default_value = v
        return n
    att = N('Attribute', _attribute_name='col'); loc = N('Attribute', _attribute_name='loc'); col = att.outputs['Color']
    def scaled(x, y, z): q = N('Mapping'); q.inputs['Scale'].default_value = (x, y, z); L(loc.outputs['Vector'], q.inputs['Vector']); return q.outputs['Vector']
    def noise(vec, scale, detail=3, rough=.5): q = N('TexNoise', Scale=scale, Detail=detail, Roughness=rough); L(vec, q.inputs['Vector']); return q.outputs['Fac']
    def remap(x, a, z, c, d): q = N('MapRange'); q.inputs['From Min'].default_value = a; q.inputs['From Max'].default_value = z; q.inputs['To Min'].default_value = c; q.inputs['To Max'].default_value = d; L(x, q.inputs['Value']); return q.outputs['Result']
    def math_(op, x, y): q = N('Math', _operation=op); [L(v, q.inputs[i]) if hasattr(v, 'links') else setattr(q.inputs[i], 'default_value', v) for i, v in enumerate((x, y))]; return q.outputs[0]
    def times(c, x): q = N('VectorMath', _operation='SCALE'); L(c, q.inputs[0]); L(x, q.inputs['Scale']); return q.outputs[0]
    def bump(h, s, d=.02): q = N('Bump', Strength=s, Distance=d); L(h, q.inputs['Height']); L(q.outputs['Normal'], b.inputs['Normal'])
    def put_(k, v): b.inputs[k].default_value = v
    raw = scaled(1, 1, 1)
    if kind in ('skin', 'vinyl', 'dark'):
        L(times(col, remap(noise(raw, 3), .3, .7, .95, 1.05)), b.inputs['Base Color']); put_('Roughness', {'skin': .48, 'vinyl': .36, 'dark': .5}[kind]); put_('Coat Weight', .22 if kind != 'dark' else .05); put_('Coat Roughness', .28)
        if kind == 'skin': put_('Sheen Weight', .12); bump(noise(raw, 60), .06, .004)
    elif kind == 'gloss': L(col, b.inputs['Base Color']); put_('Roughness', .08); put_('Coat Weight', 1.0); put_('Coat Roughness', .03)
    elif kind in ('cloth', 'wool'):
        w = []
        for ax in ((1, 0, .35), (.0, 1, 0)):
            q = N('TexWave', Scale=1.0, _wave_type='BANDS', _bands_direction='X'); mp = N('Mapping'); mp.inputs['Scale'].default_value = (26, 26, 26); mp.inputs['Rotation'].default_value = (0, 0 if ax[0] else math.pi / 2, .4 * ax[2]); L(loc.outputs['Vector'], mp.inputs['Vector']); L(mp.outputs[0], q.inputs['Vector']); w.append(q.outputs['Fac'])
        h = math_('MAXIMUM', *w); L(times(col, math_('MULTIPLY', remap(h, 0, 1, .74, 1.1), remap(noise(raw, 4), .3, .7, .88, 1.1))), b.inputs['Base Color']); put_('Roughness', .92); put_('Sheen Weight', .45); put_('Sheen Roughness', .4); bump(h, .5, .008)
    elif kind == 'hair': L(times(col, remap(noise(scaled(9, 9, 2), 6), .3, .7, .7, 1.25)), b.inputs['Base Color']); put_('Roughness', .5); put_('Sheen Weight', .3); bump(noise(scaled(14, 14, 1.5), 5), .45, .015)
    elif kind == 'leather': L(times(col, remap(noise(raw, 9, 5), .3, .7, .7, 1.2)), b.inputs['Base Color']); put_('Roughness', .52); bump(noise(raw, 34, 2), .35, .006)
    elif kind in ('bronze', 'iron', 'gold'):
        geo = N('NewGeometry'); wear = remap(geo.outputs['Pointiness'], .5, .56, 1.0, 1.45); dirt = remap(noise(raw, 7, 4, .65), .35, .62, .76, 1.0); L(times(col, math_('MULTIPLY', wear, dirt)), b.inputs['Base Color']); put_('Metallic', 1.0)
        L(remap(noise(raw, 14, 2), .3, .7, .22 if kind != 'iron' else .35, .46), b.inputs['Roughness']); bump(noise(raw, 26, 2), .12, .006)
    elif kind == 'wood':
        g = noise(scaled(.55, 7, 7), 2.4, 4, .62); fine = noise(scaled(1.5, 40, 40), 2, 1); L(times(col, math_('MULTIPLY', remap(g, .3, .7, .5, 1.3), remap(fine, .3, .7, .82, 1.12))), b.inputs['Base Color']); put_('Roughness', .62); put_('Coat Weight', .08); bump(math_('ADD', g, math_('MULTIPLY', fine, .4)), .5, .02)
    elif kind == 'stone': g = noise(raw, 2.6, 4, .62); L(times(col, remap(g, .3, .7, .72, 1.18)), b.inputs['Base Color']); put_('Roughness', .9); bump(math_('ADD', g, math_('MULTIPLY', noise(raw, 14, 2), .5)), .55, .05)
    elif kind == 'sand': g = noise(raw, .7, 4, .62); L(times(col, remap(g, .3, .7, .78, 1.15)), b.inputs['Base Color']); put_('Roughness', .95); bump(math_('ADD', noise(raw, 3, 4, .6), math_('MULTIPLY', noise(raw, 40, 1), .25)), .5, .08)
    elif kind == 'water': L(col, b.inputs['Base Color']); put_('Roughness', .16); bump(noise(scaled(1, 2.5, 1), 1.3, 5), .5, .12)
    elif kind == 'eye':                              # the object's own -Y is the way it looks
        tc = N('TexCoord'); sep = N('SeparateXYZ'); nz = N('VectorMath', _operation='NORMALIZE'); L(tc.outputs['Object'], nz.inputs[0]); L(nz.outputs[0], sep.inputs[0]); rampn = N('ValToRGB'); el = rampn.color_ramp.elements
        iris = rgb(name.split(':')[1] if ':' in name else '#5a3416'); dk = tuple(c * .25 for c in iris); stops = [(0, (.93, .9, .85)), (.835, (.9, .87, .82)), (.85, dk), (.875, iris), (.945, tuple(min(1, c * 1.9) for c in iris)), (.957, (.004, .003, .003)), (1, (.004, .003, .003))]
        while len(el) < len(stops): el.new(.5)
        for e, (p_, c) in zip(el, stops): e.position = p_; e.color = (*c, 1)
        L(math_('MULTIPLY', sep.outputs['Y'], -1.0), rampn.inputs['Fac']); L(rampn.outputs['Color'], b.inputs['Base Color']); put_('Roughness', .12); put_('Coat Weight', 1.0); put_('Coat Roughness', .02)
    elif kind == 'glow':
        e = N('Emission', Strength=float(name.split(':')[2]) if name.count(':') > 1 else 4.0)
        if 'flame' in name or 'torch' in name:       # hotter where you look into it, red at its edge
            lw = N('LayerWeight', Blend=.45); rp = N('ValToRGB'); el = rp.color_ramp.elements; el[0].color = (1, .62, .14, 1); el[1].color = (.75, .05, .01, 1); el[1].position = .8; L(lw.outputs['Facing'], rp.inputs['Fac']); L(rp.outputs['Color'], e.inputs['Color'])
        else: L(col, e.inputs['Color'])
        L(e.outputs[0], nt.nodes['Material Output'].inputs['Surface']); LEVEL[name] = e.inputs['Strength']
    elif kind in ('beam', 'puff'):                   # light you can see through: brighter where you look along more of it, fading with length (loc.z 0..1 is set by beam())
        e = N('Emission', Strength=1.0); L(col, e.inputs['Color']); tr = N('BsdfTransparent'); lw = N('LayerWeight', Blend=.5); face = math_('POWER', math_('SUBTRACT', 1.0, lw.outputs['Facing']), 2.2 if kind == 'beam' else 1.6)
        sep = N('SeparateXYZ'); uv = N('Attribute', _attribute_name='fade'); L(uv.outputs['Vector'], sep.inputs[0]); f = math_('MULTIPLY', face, sep.outputs['X']); lv = N('Value'); lv.outputs[0].default_value = .5; LEVEL[name] = lv.outputs[0]
        L(math_('MULTIPLY', f, lv.outputs[0]), e.inputs['Strength']); ad = N('AddShader'); L(e.outputs[0], ad.inputs[0]); L(tr.outputs[0], ad.inputs[1]); L(ad.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    else: raise KeyError(name)
    return m


def level(name, v):
    material(name); LEVEL[name].default_value = float(v)


def beam(name, col, r0=.12, r1=1.3, length=14.0, power=1.5):
    """A shaft of light from the origin up +Z; its strength is level(name, x)."""
    k = 14; z = np.linspace(0, 1, k); v, f = lathe(np.stack([r0 + (r1 - r0) * z, z * length], 1), 28); g = Geo().add((v, f), name, col); o = g.obj('beam')
    a = o.data.attributes.new('fade', 'FLOAT_VECTOR', 'POINT'); q = np.zeros((len(v), 3), 'f4'); q[:, 0] = np.repeat((1 - z) ** power, 28); a.data.foreach_set('vector', q.ravel()); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; return o


# ---- a face: everything lies on the head's own surface ------------------------------------------------------------------
HA = np.array([.63, .56, .56]); HEADZ = 1.46
def head_w(z): return HA[0] * (1 - .10 * z / HA[2] - .05 * (z / HA[2]) ** 2)
def surf(x, z): return -HA[1] * np.sqrt(np.maximum(.02, 1 - (x / head_w(z)) ** 2 - (z / HA[2]) ** 2))
def on_face(x, z, off=0.0):
    y = surf(x, z); n = unit(np.stack([x / head_w(z) ** 2, y / HA[1] ** 2, z / HA[2] ** 2], -1)); return np.stack([x, y, z], -1) + n * off
def head_shape(n=48, m=36): v, f = ball(1, n, m); z = v[:, 2] * HA[2]; return np.stack([v[:, 0] * head_w(z), v[:, 1] * HA[1], z], 1), f


def mouth_parts(op, wide, smile, lip, zc=-.215):
    """The mouth for an opening 0-1, a width 0-1 and a smile -1..1."""
    w = .10 + .11 * wide; s = np.linspace(-1, 1, 21); z = lambda s_: zc + smile * .075 * (s_ ** 2 - .25); gap = lambda s_: (.004 + .215 * op) * np.maximum(0, 1 - s_ ** 2) ** .62
    def patch(ss, za, zb, off, rows=7): t = np.linspace(0, 1, rows)[:, None]; zz = za * (1 - t) + zb * t; xx = np.broadcast_to(w * ss, zz.shape); return on_face(xx, zz, off).reshape(-1, 3), grid_faces(rows, len(ss))[:, ::-1]
    s1 = s * .985; s2 = s * .86; s3 = s * .66; th = np.minimum(.055, gap(s2) * .42); tg = np.maximum(0, gap(s3) * .5 * (1 - (s / 1.02) ** 2))
    a = np.linspace(0, TAU, 40, endpoint=False); q = np.cos(a); zz = np.where(np.sin(a) >= 0, z(q), z(q) - gap(q)); rim = on_face(w * q, zz, .004); rim = np.vstack([rim, rim[:1]])
    return [(patch(s1, z(s1), z(s1) - gap(s1), .005), 'dark', (.10, .008, .012)), (patch(s2, z(s2) - .001, z(s2) - th, .014), 'gloss', (.9, .87, .8)), (patch(s3, z(s3) - gap(s3) + tg, z(s3) - gap(s3) + .004, .013), 'gloss', (.62, .12, .13)), (tube(rim, .013, 8, cap=False), 'skin', lip)]


def brow_parts(side, up, tilt, col, thick=.034):
    """One eyebrow: up 0 = resting, tilt > 0 = the inner end down (angry)."""
    s = np.linspace(-1, 1, 9); x = side * (.225 + .115 * s); z = .232 + .075 * up + .03 * (1 - s ** 2) + tilt * .062 * s; p = on_face(x, z, .012); return [(tube(p, thick * (1 - .45 * np.abs(s) ** 2.5) + .003, 8), 'hair', col)]


def lids(rad, col, lash):
    """(upper, lower) lid, half shells in the eye's own unit sphere."""
    out = []
    for up in (1, -1):
        v, f = ball(1.09, 28, 9, 0, 1); g = Geo().add((v * np.array([1, 1, up]), f if up > 0 else f[:, ::-1]), 'skin', col); a = np.linspace(math.pi * 1.03, math.pi * 1.97, 21); g.add(tube(np.stack([1.1 * np.cos(a), 1.1 * np.sin(a), 0 * a], 1), .085 if up > 0 else .03, 6), 'hair' if up > 0 else 'skin', lash if up > 0 else col); out.append(g.mesh('lid'))
    return out


# ---- people ---------------------------------------------------------------------------------------------------------------
def hand(kind, col):
    g = Geo(); g.add((ball(1, 18, 12)[0] * [.095, .06, .105], ball(1, 18, 12)[1]), 'skin', col, T(0, 0, .07))
    for i in range(4):
        x = -.066 + .044 * i; b = np.array([x, 0, .135])
        path = {'open': [b, b + [x * .25, -.008, .06], b + [x * .5, .0, .115]], 'fist': [b, b + [0, -.055, .035], b + [0, -.085, -.03], b + [0, -.05, -.065]], 'point': [b, b + [0, 0, .07], b + [0, 0, .14]] if i == 1 else [b, b + [0, -.055, .035], b + [0, -.085, -.03], b + [0, -.05, -.065]]}[kind]; g.add(tube(smooth(path, 4), .029, 8), 'skin', col)
    th = [[.07, 0, .04], [.125, -.02, .085], [.14, -.03, .14]] if kind == 'open' else [[.07, 0, .05], [.09, -.07, .08], [.03, -.105, .09]]; g.add(tube(smooth(th, 4), .031, 8), 'skin', col); return g


def crest(col, stripe, z0=.0, arc=(-.9, 2.5), n=900, h=.30, r=.66):
    """A horsehair brush over a helmet from front to back."""
    g = Geo(); a = RNG.uniform(arc[0], arc[1], n); x = RNG.uniform(-.045, .045, n); b = np.stack([x, np.sin(a) * r * .97, np.cos(a) * r], 1); d = unit(np.stack([x * 2.2, np.sin(a), np.cos(a)], 1) + RNG.normal(0, .06, (n, 3)))
    for part, c in ((np.abs(x) < .018, stripe), (np.abs(x) >= .018, col)): g.add(spikes(b[part], d[part], h * RNG.uniform(.86, 1.08, part.sum()), .014, (0, .12, -.05)), 'hair', c)
    t = np.linspace(arc[0], arc[1], 26); g.add(tube(np.stack([0 * t, np.sin(t) * r * .985, np.cos(t) * r * .985], 1), .062, 10), 'leather', '#5b2f1a'); return g


def helmet(metal, trim, plume=None, stripe='#efe3c4', cheeks=True, brim=.35):
    """An open Greek helmet; plume = its brush's colour."""
    g = Geo(); n, m = 56, 18; ph = np.linspace(0, TAU, n, endpoint=False); front = np.clip(-np.sin(ph), -1, 1); low = brim * np.maximum(0, front) ** .7 - .34 * np.maximum(0, -front) ** .8 + .02; t = np.linspace(0, 1, m)[:, None]
    zz = 1 - (1 - low / .62) * t ** 1.35; rr = np.sqrt(np.maximum(0, 1 - np.clip(zz, -1, 1) ** 2)); v = np.stack([rr * np.cos(ph) * .69, rr * np.sin(ph) * .64, zz * .625], -1).reshape(-1, 3); g.add((v, grid_faces(m, n, True)[:, ::-1]), 'bronze', metal)
    e = v[-n:] * 1.012; g.add(tube(np.vstack([e, e[:2]]), .026, 8, cap=False), 'gold', trim)
    a = np.linspace(-.95, .95, 17); g.add(tube(np.stack([.43 * np.sin(a), -.60 * np.cos(a * .8), .41 + .10 * np.cos(a * 1.6)], 1), .02, 8), 'gold', trim)                       # the brow ridge
    for q in np.linspace(-.78, .78, 7): g.add((ball(.021, 10, 6)), 'gold', trim, T(.655 * math.sin(q), -.60 * math.cos(q), .345))
    if cheeks:
        for sd in (-1, 1): g.add((lambda b: (b[0], b[1], b[2]))(rbox(.055, .20, .36, .05)), 'bronze', metal, T(sd * .612, -.14, -.13) @ R('z', sd * -.32) @ R('y', sd * .10)); g.add(ball(.034, 12, 8), 'gold', trim, T(sd * .655, -.15, -.02))
    if plume: g.merge(crest(plume, stripe), T(0, 0, .02))
    return g


def locks(rows, col, r=.075, curl=.5):
    """Curled locks of hair hanging from points on the head: [(x, y, z, length)]."""
    g = Geo()
    for x, y, z, L in rows:
        d = unit(np.array([x, y, 0.0])); t = np.linspace(0, 1, 8); s = curl * RNG.uniform(.7, 1.3); side = np.array([-d[1], d[0], 0]) * RNG.choice([-1, 1]); p = np.array([x, y, z]) + d * (.05 * np.sin(t * 5) * s)[:, None] - np.array([0, 0, 1]) * (t * L)[:, None] + side * (.03 * np.sin(t * 7) * s)[:, None]; g.add(tube(p, r * (1 - t ** 2 * .75) + .006, 8), 'hair', col, jitter=.12)
    return g


def beard(col, long=.24, full=1.0):
    """Rows of locks along the jaw, under the mouth."""
    rows = []
    for k, (z, w, L) in enumerate(((-.17, .56, .8), (-.30, .46, .95), (-.395, .30, 1.0))):
        for a in np.linspace(-1.12, 1.12, 15 - 3 * k) + RNG.normal(0, .02, 15 - 3 * k):
            x = w * math.sin(a) * 1.02
            if k < 2 and abs(x) < .245: continue
            y = -abs(surf(np.array(x), np.array(z))) if abs(x) < .55 else -.12; rows.append((x, y * .97, z + .03, long * L * RNG.uniform(.85, 1.15) * (1 - .3 * abs(a) / 1.1)))
    return locks(rows, col, .062 * full)


def moustache(col, w=.17):
    g = Geo()
    for sd in (-1, 1): s = np.linspace(0, 1, 9); g.add(tube(on_face(sd * (.015 + w * s), -.145 - .035 * np.sin(s * 2.2) + .05 * s ** 3, .03), .038 * (1 - s) ** .6 + .006, 8), 'hair', col)
    return g


def hair_cap(col, style='curls', low=-.1):
    g = Geo(); n = 0
    v, f = ball(1, 36, 14, -.25, 1); keep = v * [HA[0] * 1.03, HA[1] * 1.04, HA[2] * 1.12]; keep[:, 1] += .035; keep[:, 2] = np.where(keep[:, 1] < -.05, np.maximum(keep[:, 2], .40 - .1 * np.abs(keep[:, 0])), keep[:, 2]); g.add((keep, f), 'hair', col)
    if style == 'curls':
        for _ in range(420):
            d = unit(RNG.normal(size=3)); 
            if d[2] < -.35 or (d[1] < -.25 and d[2] < .66) : continue
            a = np.linspace(0, TAU * 1.2, 11); q = np.stack([.068 * np.cos(a) * (1 - a / 12), .068 * np.sin(a) * (1 - a / 12), .02 + a * .006], 1); g.add(tube(q, .032, 6), 'hair', col, T(*(d * HA * [1.05, 1.05, 1.12] + [0, .02, .01])) @ frame_to(d), jitter=.18)
    elif style == 'long':
        rows = [(.60 * math.sin(a), -.50 * math.cos(a), .16, RNG.uniform(.62, .85)) for a in np.linspace(1.35, TAU - 1.35, 22)]; g.merge(locks(rows, col, .085, .8))
        for sd in (-1, 1):
            for k in range(5): s = np.linspace(0, 1, 8); g.add(tube(np.stack([sd * (.04 + .56 * s ** .8), -.47 + .33 * s ** 1.5 + 0, .52 - .04 * k - .40 * s ** 2.2 - .01 * k], 1), .05 * (1 - .4 * s), 8), 'hair', col, jitter=.15)
    elif style == 'braid':
        for a in np.linspace(0, TAU, 22, endpoint=False): g.add((ball(1, 12, 8)[0] * [.10, .075, .065], ball(1, 12, 8)[1]), 'hair', col, T(.56 * math.cos(a), .02 + .52 * math.sin(a), .40 + .07 * math.sin(a) * -1) @ R('z', a + math.pi / 2) @ R('y', .5), jitter=.15)
        for k in range(8): g.add((ball(1, 12, 8)[0] * [.105 - .006 * k, .09, .085], ball(1, 12, 8)[1]), 'hair', col, T(.42 - .01 * k, .30, -.06 - .105 * k) @ R('y', .5 if k % 2 else -.5), jitter=.15)
    return g


def party_hat(col, trim='#f4efe6'):
    """The band's two hats: a soft cone that has fallen over, fur, a bobble."""
    g = Geo(); t = np.linspace(0, 1, 14); path = np.stack([.52 * t ** 2.2, .05 * t, .33 + .62 * np.sin(t * 1.9) * .82], 1); r = .54 * (1 - t) ** .75 + .045; g.add(tube(path, r, 26), 'cloth', col)
    a = RNG.uniform(0, TAU, 1500); b = RNG.uniform(-1, 1, 1500); c = np.stack([np.cos(a), np.sin(a), 0 * a], 1); g.add((lambda q: (q[0], q[1]))(tube(np.stack([.55 * np.cos(np.linspace(0, TAU, 40)), .51 * np.sin(np.linspace(0, TAU, 40)), .335 + 0 * np.linspace(0, 1, 40)], 1), .085, 10, cap=False)), 'cloth', trim)
    g.add(spikes(c * [.55, .51, 0] + c * .06 + np.stack([0 * b, 0 * b, .335 + b * .075], 1), c + np.stack([0 * b, 0 * b, b * .8], 1) + RNG.normal(0, .3, (1500, 3)), .075, .011), 'hair', trim); e = path[-1]; d = unit(RNG.normal(size=(600, 3))); g.add(ball(.10, 16, 10), 'cloth', trim, T(*e)); g.add(spikes(e + d * .09, d, .06, .011), 'hair', trim); return g


def headphones(col, cup='#1b1c20', on=True):
    """Bronze-age headphones: a band over the head, two shields as cups. on=False: round the neck."""
    g = Geo(); a = np.linspace(-1.5, 1.5, 24); g.add(tube(np.stack([.69 * np.sin(a), .02 + 0 * a, .66 * np.cos(a)], 1), .045, 10), 'leather', '#38231a')
    for sd in (-1, 1):
        M = T(sd * .665, 0, 0) @ R('y', sd * math.pi / 2); g.add(lathe(smooth([(0, .10), (.12, .10), (.19, .05), (.20, -.02), (.17, -.07), (0, -.07)], 4), 26), 'gold', col, M); g.add(lathe(smooth([(.0, .125), (.05, .12), (.07, .09)], 3), 18), 'gloss', cup, M)
    return g


def linen(body, trim, metal, straps=True, belt=True):
    """A Greek soldier's stiff linen cuirass, leather strips with studs under it, a belt whose buckle is a speaker."""
    g = Geo(); g.add(lathe(smooth([(.0, 1.02), (.20, 1.0), (.33, .94), (.375, .80), (.385, .62), (.40, .50), (.37, .47), (0, .47)], 4), 40, .82), 'cloth', body)
    for z, c in ((.88, trim), (.545, trim)): a = np.linspace(0, TAU, 41); r = .378 if z > .7 else .402; g.add(tube(np.stack([r * np.cos(a), r * .82 * np.sin(a), z + 0 * a], 1), .022, 8, cap=False), 'cloth', c)
    k = 0
    for a in np.linspace(0, TAU, 26, endpoint=False):                                      # a meander of little squares round the chest
        g.add(rbox(.045, .02, .045, .008), 'cloth', trim, T(.385 * math.cos(a), .385 * .82 * math.sin(a), .815 + .035 * (k % 2)) @ R('z', a + math.pi / 2)); k += 1
    for sd in (-1, 1): g.add(rbox(.15, .60, .055, .025), 'cloth', body, T(sd * .235, .0, .985) @ R('y', sd * .28)); g.add(ball(.035, 12, 8), 'gold', metal, T(sd * .22, -.29, .955))
    if straps:
        for row, (z, r, L, c) in enumerate(((.47, .40, .20, '#7a3b20'), (.44, .375, .27, '#5d2c18'))):
            for a in np.linspace(0, TAU, 20, endpoint=False) + row * .157: M = T(r * math.cos(a), r * .84 * math.sin(a), z) @ R('z', a + math.pi / 2) @ R('x', .16); g.add(rbox(.105, .03, L, .013), 'leather', c, M @ T(0, 0, -L / 2), jitter=.12); g.add(ball(.021, 8, 6), 'gold', metal, M @ T(0, -.02, -L + .045)); g.add(ball(.015, 8, 6), 'gold', metal, M @ T(0, -.02, -L * .5))
    if belt: M = T(0, -.335, .555) @ R('x', math.pi / 2); g.add(lathe(smooth([(0, .02), (.035, .045), (.05, .02), (.10, .05), (.125, .06), (.145, .03), (.145, 0)], 4), 30), 'gold', metal, M); g.add(ball(.04, 14, 8), 'dark', '#2a1a14', M @ T(0, 0, .025))
    return g


def robe(col, trim, n=22):
    """A long pleated dress."""
    prof = smooth([(.0, 1.02), (.19, 1.0), (.29, .93), (.31, .80), (.27, .66), (.34, .45), (.42, .20), (.47, .03), (.44, .02)], 5); v, f = lathe(prof, n * 6, .85); a = np.arctan2(v[:, 1], v[:, 0]); k = np.clip((.70 - v[:, 2]) / .6, 0, 1); v[:, :2] *= (1 + .055 * k * np.abs(np.sin(a * n / 2)))[:, None]; g = Geo().add((v, f), 'cloth', col)
    b = np.linspace(0, TAU, 60); g.add(tube(np.stack([.285 * np.cos(b), .285 * .85 * np.sin(b), .665 + 0 * b], 1), .032, 10, cap=False), 'gold', trim); g.add(tube(np.stack([.475 * np.cos(b), .475 * .85 * np.sin(b), .05 + 0 * b], 1), .02, 8, cap=False), 'cloth', trim)
    for sd in (-1, 1): g.add(ball(.045, 12, 8), 'gold', trim, T(sd * .24, -.14, .965))
    return g


def tunic(col, trim, rope='#c9a15a'):
    prof = smooth([(.0, 1.02), (.21, 1.0), (.33, .93), (.36, .78), (.34, .60), (.40, .42), (.44, .28), (.41, .27)], 5); v, f = lathe(prof, 96, .84); a = np.arctan2(v[:, 1], v[:, 0]); k = np.clip((.60 - v[:, 2]) / .3, 0, 1); v[:, :2] *= (1 + .05 * k * np.sin(a * 11))[:, None]; g = Geo().add((v, f), 'cloth', col); b = np.linspace(0, TAU, 60)
    g.add(tube(np.stack([.355 * np.cos(b), .355 * .84 * np.sin(b), .60 + .008 * np.sin(b * 30)], 1), .026, 8, cap=False), 'cloth', rope); g.add(tube(np.stack([.435 * np.cos(b), .435 * .84 * np.sin(b), .295 + 0 * b], 1), .022, 8, cap=False), 'cloth', trim); return g


def leg(skin, metal=None, boot='#6b3a20'):
    """A leg from the hip down -Z, .44 long."""
    g = Geo(); g.add(tube([[0, 0, .05], [0, 0, -.12], [0, 0, -.25], [0, 0, -.38]], [.135, .125, .10, .09], 16), 'skin', skin); g.add((ball(1, 18, 12)[0] * [.10, .165, .07], ball(1, 18, 12)[1]), 'skin', skin, T(0, -.055, -.385)); g.add(rbox(.21, .36, .045, .02), 'leather', boot, T(0, -.055, -.425))
    for z, y in ((-.345, -.12), (-.355, -.02), (-.28, .0)): a = np.linspace(0, TAU, 20); g.add(tube(np.stack([.105 * np.cos(a), y + (.10 if y > -.1 else .07) * np.sin(a), z + 0 * a], 1), .016, 6, cap=False), 'leather', boot)
    if metal: v, f = lathe(smooth([(.105, -.31), (.125, -.24), (.14, -.12), (.13, -.03)], 4), 24); g.add((v, f), 'bronze', metal); g.add(ball(.05, 12, 8), 'gold', metal, T(0, -.12, -.04))
    return g


def shield(face, trim, sign='cone'):
    """A round shield. Its emblem is what this war is about: a cone, a wave, bars."""
    g = Geo(); g.add(lathe(smooth([(0, .13), (.25, .115), (.44, .06), (.50, .03)], 4), 44), 'vinyl', face); g.add(lathe(smooth([(.47, .035), (.53, .06), (.565, .03), (.55, -.01), (.47, -.01), (0, -.0)], 4), 44), 'bronze', trim)
    if sign == 'cone':
        for r, c, z in ((.33, '#f0e2bf', .10), (.23, '#231815', .128), (.10, '#f0e2bf', .15)): g.add(lathe([(0, z), (r, z - r * .12), (r, z - .05)], 36), 'vinyl', c)
    elif sign == 'bars':
        for i, h in enumerate((.16, .34, .50, .28, .42)): g.add(rbox(.07, h, .05, .02), 'vinyl', '#f0e2bf', T(-.2 + .1 * i, 0, .11))
    elif sign == 'wave': x = np.linspace(-.36, .36, 40); g.add(tube(np.stack([x, .16 * np.sin(x * 17) * np.cos(x * 4), .135 - .35 * x ** 2], 1), .035, 8), 'vinyl', '#f0e2bf')
    return g


class Toy:
    """A person: static parts on a rig worked out in numbers, and a face, arms and a cape computed anew every frame.
    look: dict(skin, eye, brow, lip, torso=Geo, head=[Geo...], jaw=[Geo...], legs=dict or None, sleeve=(material, colour), cuff, cape, hands)."""
    def __init__(s, **k):
        s.k = k; sk = rgb(k['skin']); s.skin = sk; s.lip = tuple(np.array(sk) * [.72, .5, .48]); g = Geo(); g.add(head_shape(), 'skin', sk)
        for sd in (-1, 1): g.add((ball(1, 16, 12)[0] * [.05, .085, .12], ball(1, 16, 12)[1]), 'skin', sk, T(sd * .625, .03, -.02) @ R('z', sd * -.3)); g.add((ball(1, 12, 8)[0] * [.02, .045, .07], ball(1, 12, 8)[1]), 'skin', s.lip, T(sd * .668, .01, -.02))
        n = k.get('nose', 1.0); g.add((ball(1, 20, 14)[0] * [.068 * n, .095, .072 * n], ball(1, 20, 14)[1]), 'skin', np.array(sk) * [1.02, .93, .9], T(0, -.585, -.045))
        for sd in (-1, 1): g.add((ball(1, 14, 10)[0] * [.036 * n, .05, .034 * n], ball(1, 14, 10)[1]), 'skin', sk, T(sd * .055 * n, -.56, -.072)); g.add((ball(1, 16, 10)[0] * [.09, .02, .055], ball(1, 16, 10)[1]), 'skin', np.array(sk) * [1.12, .82, .78], T(sd * .37, -.42, -.12) @ R('z', sd * .72))
        for h in k.get('head', []): g.merge(h)
        s.head = g.obj('head'); s.jaw = None
        if k.get('jaw'):
            j = Geo(); [j.merge(q) for q in k['jaw']]; s.jaw = j.obj('jaw')
        s.torso = k['torso'].obj('torso'); lg = k.get('legs'); s.legs = [] if lg is None else [put(m, None) for m in [leg(sk, **lg).mesh('leg')] * 2]
        s.eyes = []; e = 'eye:' + k.get('eye', '#5a3416'); em = Geo().add(ball(1, 28, 20), e).mesh('eye'); lm = lids(1, np.array(sk) * [.97, .92, .9], k.get('brow', '#1d120c'))
        for sd in (-1, 1): s.eyes.append(Eye(em, lm))
        s.mouth = Dyn(lambda *a: mouth_parts(*a, s.lip), .3, .5, .3); s.brows = [Dyn(lambda u, t, sd=sd: brow_parts(sd, u, t, k.get('brow', '#1d120c'), k.get('browk', .034)), 0, 0) for sd in (-1, 1)]
        sl = k.get('sleeve') or ('skin', sk); s.arms = [Dyn(s._arm, *s.reach(sd, (sd * .6, -.2, .5))[:3]) for sd in (-1, 1)]; s.hm = {h: hand(h, sk).mesh('hand') for h in ('open', 'fist', 'point')}; s.hands = [put(s.hm['open']) for _ in (0, 1)]
        cf = Geo()
        if k.get('cuff'): cf.add(lathe(smooth([(.082, -.19), (.098, -.12), (.094, -.05), (.108, -.02), (.10, 0), (.07, 0)], 4), 22), 'bronze', k['cuff']); cf.add(tube(np.stack([.105 * np.cos(np.linspace(0, TAU, 24)), .105 * np.sin(np.linspace(0, TAU, 24)), -.015 + 0 * np.linspace(0, TAU, 24)], 1), .014, 6, cap=False), 'gold', k['cuff']); s.cuffs = [put(m) for m in [cf.mesh('cuff')] * 2]
        else: s.cuffs = []
        s.cape = Dyn(s._cape, 0, 0) if k.get('cape') else None; s.held = {}
        s.pose()

    def hold(s, side, geo, M=np.eye(4)): o = geo.obj('held'); s.held.setdefault(side, []).append((o, M)); return s
    def wear(s, geo, where='head', M=np.eye(4)): s.held.setdefault(where, []).append((geo.obj('worn'), M)); return s

    def reach(s, sd, hand_):
        """Shoulder, elbow, wrist of an arm whose hand is at a point of body space."""
        a = np.array([sd * .37, 0, .90]); h = np.asarray(hand_, float); d = h - a; L = np.linalg.norm(d); d = d / (L + 1e-9); L = min(L, .74); h = a + d * L; m = (a + h) / 2; b = math.sqrt(max(0, .375 ** 2 - (L / 2) ** 2)); pole = np.array([sd * .75, .35, -.75]); pole = unit(pole - d * np.dot(pole, d)); return a, m + pole * b, h
    def _arm(s, a, e, h):
        t = np.linspace(0, 1, 15)[:, None]; p = (1 - t) ** 2 * a + 2 * (1 - t) * t * (e + (e - (a + h) / 2) * .55) + t ** 2 * h; sl = s.k.get('sleeve'); r = np.interp(t[:, 0], [0, .15, .5, 1], [.125, .12, .098, .078]); out = [(tube(p, r, 14), 'skin', s.skin)]
        if sl: n = sl[2] if len(sl) > 2 else 6; out.append((tube(p[:n], np.interp(np.arange(n), [0, n - 1], [.145, .15 if n < 9 else .115]), 16), sl[0], sl[1]))
        return out
    def _cape(s, t, blow):
        u = np.linspace(-1, 1, 25); w = np.linspace(0, 1, 16); U, W = np.meshgrid(u, w); wave = np.sin(U * 7 + t * 5 - W * 4) * .05 * W + np.sin(U * 3 - t * 3.1) * .05 * W; x = U * (.36 + .30 * W); y = .22 + .16 * (1 - U ** 2) * (1 - W) + W * (.16 + .5 * blow) + wave * (1 + blow); z = .98 - W * (.82 - .25 * blow) - .05 * (U ** 2) * (1 - W); v = np.stack([x, y, z], -1).reshape(-1, 3); v2 = v + [0, .022, 0]; f = grid_faces(16, 25)
        return [((np.vstack([v, v2]), np.vstack([f, f[:, ::-1] + len(v)])), 'cloth', s.k['cape'])]

    def pose(s, x=0, y=0, z=0, yaw=0, lean=0, tilt=0, squash=1.0, hy=0, hp=0, hr=0, L=(-.55, -.2, .55), R_=(.55, -.2, .55), hl='open', hr_='open', look=(0, 0), lid=.75, low=0.0, slant=0, brow=0, tilt_b=0, mouth=(0, .5, .4), step=0.0, t=0.0, blow=0.0, scale=1.0, roll=(0, 0)):
        """Angles in radians; L/R_ hands in body space; look (right, up) -1..1; lid 0 shut..1 wide; low 0..1 a smile's lower lid."""
        q = 1 / math.sqrt(squash); W = T(x, y, z) @ R('z', yaw) @ S(scale * q, scale * q, scale * squash); s.W = W; B = W @ T(0, 0, .4) @ R('y', tilt) @ R('x', lean) @ T(0, 0, -.4); s.B = B; at(s.torso, B)
        H = B @ T(0, 0, HEADZ - .42) @ R('z', hy) @ R('y', hr) @ R('x', hp) @ T(0, 0, .42); s.H = H; at(s.head, H); op = mouth[0]
        if s.jaw: at(s.jaw, H @ T(0, 0, -.075 * op))
        for i, l in enumerate(s.legs): sd = (-1, 1)[i]; at(l, W @ T(sd * .175, 0, .45 + max(0, math.sin(step * TAU + i * math.pi)) * .10) @ R('x', .55 * math.sin(step * TAU + i * math.pi) if step else 0))
        for i, sd in enumerate((-1, 1)):
            rad = np.array([.128, .085, .158]) * s.k.get('eyes', 1.0); c = np.array([sd * .222, surf(np.array(.222), np.array(.0)) + .030, .0]); E = H @ T(*c) @ R('z', sd * .20) @ S(*rad); s.eyes[i].set(E, look, mix(-.72, .86, lid), mix(.95, .22, low), -sd * slant * .5)
        for d in s.brows: d.set(brow, tilt_b); at(d.o, H)
        s.mouth.set(*mouth); at(s.mouth.o, H)
        for i, (sd, h, kind) in enumerate(((-1, L, hl), (1, R_, hr_))):
            a, e, w = s.reach(sd, h); s.arms[i].set(a, e, w); at(s.arms[i].o, B); d = unit(w - e * .8 - a * .2); M = B @ T(*w) @ frame_to(d, (0, -1, .2)) @ R('z', roll[i]) @ S(-sd, 1, 1); s.hands[i].data = s.hm[kind]; at(s.hands[i], M @ T(0, 0, -.02))
            if s.cuffs: at(s.cuffs[i], M @ T(0, 0, .0))
            for o, m in s.held.get('LR'[i], []): at(o, B @ T(*w) @ frame_to(d, (0, -1, .2)) @ R('z', roll[i]) @ m)
        for o, m in s.held.get('head', []): at(o, H @ m)
        for o, m in s.held.get('body', []): at(o, B @ m)
        if s.cape: s.cape.set(t, blow); at(s.cape.o, B)

    def show(s, on):
        for o in [s.head, s.torso, s.mouth.o] + ([s.jaw] if s.jaw else []) + s.legs + sum([e.o for e in s.eyes], []) + [d.o for d in s.brows] + [a.o for a in s.arms] + s.hands + s.cuffs + ([s.cape.o] if s.cape else []) + [o for h in s.held.values() for o, _ in h]: o.hide_render = not on


# ---- the crowd -----------------------------------------------------------------------------------------------------------
def extra(skin, torso, head=(), jaw=(), eye='#241509', legs=True, sleeve=None, mouth=(.75, .7, .8)):
    """One dancer as three meshes: the body with its face, and each arm hanging from the shoulder up +Z."""
    sk = rgb(skin); g = Geo(); H = T(0, 0, HEADZ); g.add(head_shape(26, 18), 'skin', sk, H); lip = tuple(np.array(sk) * [.72, .5, .48]); g.add((ball(1, 12, 8)[0] * [.07, .09, .07], ball(1, 12, 8)[1]), 'skin', sk, H @ T(0, -.585, -.045))
    for sd in (-1, 1):
        c = (sd * .222, float(surf(np.array(.222), np.array(.0))) + .03, .0); g.add((ball(1, 14, 10)[0] * [.12, .08, .15], ball(1, 14, 10)[1]), 'gloss', '#efe8dc', H @ T(*c)); g.add((ball(1, 12, 8)[0] * [.075, .04, .10], ball(1, 12, 8)[1]), 'gloss', eye, H @ T(c[0] * .97, c[1] - .055, c[2])); g.merge(_parts(brow_parts(sd, .5, 0, '#1d120c')), H)
        if legs: g.merge(leg(sk), T(sd * .175, 0, .45))
    g.merge(_parts(mouth_parts(*mouth, lip)), H); g.merge(torso)
    for h in list(head) + list(jaw): g.merge(h, H)
    out = [g.mesh('extra')]
    for sd in (-1, 1): a = Geo(); a.add(tube([[0, 0, 0], [sd * .03, 0, .2], [sd * .02, -.02, .42], [0, -.05, .60]], [.12, .11, .09, .075], 10), 'skin', sk); a.merge(hand('open' if sd > 0 else 'fist', sk), T(0, -.05, .59)); (a.add(tube([[0, 0, -.02], [sd * .03, 0, .2]], [.14, .14], 12), *sleeve) if sleeve else None); out.append(a.mesh('arm'))
    return out


def _parts(ps):
    g = Geo()
    for sh, mat, col in ps: g.add(sh, mat, col)
    return g


class Crowd:
    """Copies of a few extras; every one dances to `beat` (a position in beats) in its own way."""
    def __init__(s, kinds, spots, face=None, seed=3):
        r = np.random.default_rng(seed); s.p = []
        for i, (x, y, z) in enumerate(spots):
            k = kinds[r.integers(len(kinds))]; yaw = (math.atan2(face[0] - x, -(face[1] - y)) if face else 0) + r.normal(0, .16); s.p.append(dict(o=[put(m) for m in k], x=x, y=y, z=z, yaw=yaw, ph=r.normal(0, .045), kind=r.integers(4), amp=r.uniform(.7, 1.2), sc=r.uniform(.9, 1.08), side=r.choice([-1, 1])))

    def frame(s, beat, energy=1.0, up=1.0, yaw=0.0, freeze=False):
        for q in s.p:
            b = beat + q['ph']; k = b % 1.0; hop = (0 if freeze else abs(math.sin(math.pi * k)) ** .8 * .26 * energy * q['amp']); land = 1 - .13 * energy * math.exp(-((k if k < .5 else k - 1) / .13) ** 2) * (not freeze); sway = math.sin(math.pi * b) * .13 * energy * q['side']; e = q['sc']
            W = T(q['x'], q['y'], q['z'] + hop) @ R('z', q['yaw'] + yaw + (.25 * math.sin(math.pi * b) if q['kind'] == 3 else 0)) @ R('y', sway) @ S(e / math.sqrt(land), e / math.sqrt(land), e * land); at(q['o'][0], W); pump = .5 + .5 * math.cos(TAU * k)
            for i, sd in enumerate((-1, 1)):
                kd = q['kind']; lift = up * (1 if kd in (0, 3) else (1 if (kd == 1) == (sd > 0) else .25)); a = mix(2.5, .28 + .22 * pump * energy, lift); at(q['o'][1 + i], W @ T(sd * .36, 0, .93) @ R('y', sd * a) @ R('x', .35 * pump * lift))
