"""What the subway films are built from (Blender's bpy, Cycles on the processor): materials, and solids whose points are worked out with numpy and
put into a mesh again for every picture, so that any picture can be drawn alone."""
import math, os, warnings; warnings.filterwarnings('ignore', category=DeprecationWarning)
import bpy, numpy as np
FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'fonts'); TAU = 2 * math.pi


def ease(t, a, b): x = min(1., max(0., (t - a) / max(b - a, 1e-6))); return x * x * (3 - 2 * x)


def keys(t, *ks):
    """A smooth way through (time, value or list): monotone, never past a key."""
    if t <= ks[0][0]: return np.asarray(ks[0][1], float)
    for (a, u), (b, v) in zip(ks, ks[1:]):
        if t < b: k = ease(t, a, b); return np.asarray(u, float) * (1 - k) + np.asarray(v, float) * k
    return np.asarray(ks[-1][1], float)


def spring(a, k=8, f=20): return 0. if a < 0 else 1 - math.exp(-a * k) * math.cos(a * f)
def ring(a, k=7, f=24): return 0. if a < 0 else math.exp(-a * k) * math.sin(a * f)
def lin(h): h = h.lstrip('#'); return tuple((lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.,)


def mat(name, col, rough=.35, coat=.4, sss=0., emit=0., metal=0., bump=0., scale=60.):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; c = lin(col); b.inputs['Base Color'].default_value = c; b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .08; b.inputs['Metallic'].default_value = metal
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (.5, .2, .1); b.inputs['Subsurface Scale'].default_value = .05
    if emit: b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = emit
    if bump: n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; u = t.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = .01; t.links.new(n.outputs[0], u.inputs['Height']); t.links.new(u.outputs[0], b.inputs['Normal'])
    return m


def tint(m, rgba): m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = rgba


def pane(name, col='#e9fbff', edge=.55, gloss=.02):
    """Glass that bends nothing: clear, and a mirror towards its edge. No noise."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new; o, mx, tr, gl, f, k = [N(x) for x in ('ShaderNodeOutputMaterial', 'ShaderNodeMixShader', 'ShaderNodeBsdfTransparent', 'ShaderNodeBsdfGlossy', 'ShaderNodeFresnel', 'ShaderNodeMath')]
    f.inputs['IOR'].default_value = 1.4; gl.inputs['Roughness'].default_value = gloss; tr.inputs[0].default_value = lin(col); k.operation = 'MULTIPLY'; k.inputs[1].default_value = edge
    t.links.new(f.outputs[0], k.inputs[0]); t.links.new(k.outputs[0], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(gl.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0]); return m


def haze(name, col, much):
    """See-through and lit by itself: smell, breath on glass."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new; o, mx, tr, e, w = [N(x) for x in ('ShaderNodeOutputMaterial', 'ShaderNodeMixShader', 'ShaderNodeBsdfTransparent', 'ShaderNodeEmission', 'ShaderNodeLayerWeight')]
    e.inputs[0].default_value = lin(col); q = N('ShaderNodeMapRange'); q.inputs['From Min'].default_value = 0; q.inputs['From Max'].default_value = .75; q.inputs['To Min'].default_value = much; q.inputs['To Max'].default_value = 0; w.inputs[0].default_value = .5; q.name = 'much'
    t.links.new(w.outputs['Facing'], q.inputs[0]); t.links.new(q.outputs[0], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(e.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0]); return m


def mist(name):
    """Breath on a pane: white in the middle, nothing at its edge (the object is a square from -1 to 1)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new; o, mx, tr, e, g, l, r, k = [N(x) for x in ('ShaderNodeOutputMaterial', 'ShaderNodeMixShader', 'ShaderNodeBsdfTransparent', 'ShaderNodeEmission', 'ShaderNodeTexCoord', 'ShaderNodeVectorMath', 'ShaderNodeMapRange', 'ShaderNodeMath')]
    e.inputs[0].default_value = (.80, .88, .95, 1); l.operation = 'LENGTH'; r.interpolation_type = 'SMOOTHSTEP'; r.inputs['From Min'].default_value = 1; r.inputs['From Max'].default_value = .2; k.operation = 'MULTIPLY'; k.name = 'much'
    t.links.new(g.outputs['Object'], l.inputs[0]); t.links.new(l.outputs['Value'], r.inputs[0]); t.links.new(r.outputs[0], k.inputs[0]); t.links.new(k.outputs[0], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(e.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0]); return m


def picture(name, rgb, emit=1., rough=.4):
    """A material that shows an array (height x width x 3, 0..1 as on a screen), lit by itself by `emit` (0: paper)."""
    h, w = rgb.shape[:2]; im = bpy.data.images.get(name) or bpy.data.images.new(name, w, h); a = np.ones((h, w, 4), 'f4'); a[..., :3] = rgb[::-1]; im.pixels.foreach_set(a.ravel()); im.update(); im.pack()
    m = bpy.data.materials.get(name)
    if not m:
        m = mat(name, '#000000', rough, .3); t = m.node_tree; x = t.nodes.new('ShaderNodeTexImage'); x.image = im; b = t.nodes['Principled BSDF']; t.links.new(x.outputs[0], b.inputs['Emission Color' if emit else 'Base Color'])
        if emit: b.inputs['Emission Strength'].default_value = emit
    return m


def fill(me, v, f, angle=None, mats=None):
    me.clear_geometry(); v = np.asarray(v, 'f4'); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); q = [np.asarray(x, 'i4') for x in f if len(x)]
    n = sum(x.size for x in q); me.loops.add(n); me.loops.foreach_set('vertex_index', np.concatenate([x.ravel() for x in q])); tot = np.concatenate([np.full(len(x), x.shape[1]) for x in q]); me.polygons.add(len(tot))
    me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(tot)[:-1]]).astype('i4'))
    if mats is not None: me.polygons.foreach_set('material_index', np.asarray(mats, 'i4'))
    me.update(calc_edges=True); me.shade_smooth()
    if angle: me.set_sharp_from_angle(angle=math.radians(angle))


def grid(rows, cols, wrap=True, at=0):
    i, j = np.meshgrid(np.arange(rows - 1), np.arange(cols if wrap else cols - 1), indexing='ij'); a = i * cols + j; b = i * cols + (j + 1) % cols; return np.stack([a, b, b + cols, a + cols], -1).reshape(-1, 4) + at


def obj(name, m, me=None):
    o = bpy.data.objects.new(name, me or bpy.data.meshes.new(name)); bpy.context.scene.collection.objects.link(o)
    if not me or not len(me.materials):
        for x in (m if isinstance(m, (list, tuple)) else [m]): o.data.materials.append(x)
    return o


_ball = {}
def ball_vf(n=32):
    if n not in _ball:
        a = np.linspace(1e-3, math.pi - 1e-3, n // 2 + 1); b = np.arange(n) * TAU / n; v = np.stack([np.sin(a)[:, None] * np.cos(b), np.sin(a)[:, None] * np.sin(b), np.cos(a)[:, None] * np.ones(n)], -1).reshape(-1, 3); _ball[n] = v, [grid(n // 2 + 1, n)[:, ::-1]]
    return _ball[n]


def tube_vf(P, R, n=20, cap=True):
    """A round worm along points P with radii R; its ends are domes."""
    P = np.asarray(P, float); R = np.broadcast_to(np.asarray(R, float), (len(P),)).copy()
    if cap:
        d0 = P[0] - P[1]; d0 /= np.linalg.norm(d0) + 1e-9; d1 = P[-1] - P[-2]; d1 /= np.linalg.norm(d1) + 1e-9; a = np.linspace(math.pi / 2 - .02, .25, 5)
        P = np.vstack([P[0] + d0 * R[0] * np.sin(a)[:, None], P, P[-1] + d1 * R[-1] * np.sin(a[::-1])[:, None]]); R = np.r_[R[0] * np.cos(a), R, R[-1] * np.cos(a[::-1])]
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; u = np.cross(T[0], [0, 0, 1.] if abs(T[0][2]) < .9 else [1., 0, 0]); u /= np.linalg.norm(u); U = []
    for t in T: u = u - t * (u @ t); u /= np.linalg.norm(u) + 1e-9; U.append(u)
    U = np.array(U); V = np.cross(T, U); b = np.arange(n) * TAU / n; v = P[:, None] + R[:, None, None] * (U[:, None] * np.cos(b)[None, :, None] + V[:, None] * np.sin(b)[None, :, None]); m = len(P)
    return v.reshape(-1, 3), [grid(m, n), np.arange(n)[::-1][None], (np.arange(n) + (m - 1) * n)[None]]


def bez(a, b, c, n=14): t = np.linspace(0, 1, n)[:, None]; return (1 - t) ** 2 * np.asarray(a, float) + 2 * t * (1 - t) * np.asarray(b, float) + t * t * np.asarray(c, float)


def rot(rx=0, ry=0, rz=0):
    c, s = math.cos, math.sin; X = np.array([[1, 0, 0], [0, c(rx), -s(rx)], [0, s(rx), c(rx)]]); Y = np.array([[c(ry), 0, s(ry)], [0, 1, 0], [-s(ry), 0, c(ry)]]); Z = np.array([[c(rz), -s(rz), 0], [s(rz), c(rz), 0], [0, 0, 1]]); return Z @ Y @ X


def box(name, size, m, at=(0, 0, 0), r=.03, parent=None, seg=3):
    x, y, z = [s / 2 for s in size]; v = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]; o = obj(name, m); fill(o.data, v, [[(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]]); o.data.shade_flat(); o.location = at; o.parent = parent
    if r: b = o.modifiers.new('b', 'BEVEL'); b.width = min(r, min(size) * .48); b.segments = seg; o.data.shade_smooth(); w = o.modifiers.new('n', 'WEIGHTED_NORMAL'); w.keep_sharp = False
    return o


def rod(name, a, b, r, m, parent=None, n=20): o = obj(name, m); fill(o.data, *tube_vf([a, (np.asarray(a, float) + b) / 2, b], r, n)); o.parent = parent; return o


def sheet(name, w, h, m, at, rz=0., parent=None):
    """A picture hung up: it looks towards -y, turned by rz."""
    o = obj(name, m); fill(o.data, [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [[(0, 1, 2, 3)]]); u = o.data.uv_layers.new(); u.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1]); o.location = at; o.rotation_euler = (0, 0, rz); o.parent = parent; return o


def frame_vf(w, h, r, t, d, n=10):
    """A rounded window frame round the origin, looking along y: opening w x h, corner r, bar t wide and d deep."""
    q = [(sx * (w / 2 - r) + r * math.cos(a), sz * (h / 2 - r) + r * math.sin(a)) for sx, sz, a0 in ((1, 1, 0), (-1, 1, math.pi / 2), (-1, -1, math.pi), (1, -1, math.pi * 1.5)) for a in np.linspace(a0, a0 + math.pi / 2, n)]; q = np.array(q); c = np.sign(q) * [w / 2 - r, h / 2 - r]; u = (q - c) / r; k = len(q); b = np.linspace(0, TAU, 13)[:-1]
    v = np.concatenate([np.stack([q[:, 0] + u[:, 0] * (t / 2 + t / 2 * math.cos(x)), np.full(k, d / 2 * math.sin(x)), q[:, 1] + u[:, 1] * (t / 2 + t / 2 * math.cos(x))], -1) for x in b]); i, j = np.meshgrid(np.arange(12), np.arange(k), indexing='ij'); f = lambda i, j: (i % 12) * k + j % k; return v, [np.stack([f(i, j), f(i, j + 1), f(i + 1, j + 1), f(i + 1, j)], -1).reshape(-1, 4)]


def wall_hole_vf(W, H, holes, d):
    """A flat wall in the x-z plane, W = (x0, x1), H = (z0, z1), with rounded openings (cx, cz, w, h, r), d thick. Cut by Blender's own triangles."""
    c = bpy.data.curves.new('wall', 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = d / 2
    def poly(p): s = c.splines.new('POLY'); s.points.add(len(p) - 1); s.points.foreach_set('co', np.c_[np.asarray(p, float), np.zeros(len(p)), np.ones(len(p))].ravel()); s.use_cyclic_u = True
    poly([(W[0], H[0]), (W[1], H[0]), (W[1], H[1]), (W[0], H[1])])
    for cx, cz, w, h, r in holes: poly([(cx + sx * (w / 2 - r) + r * math.cos(a), cz + sz * (h / 2 - r) + r * math.sin(a)) for sx, sz, a0 in ((1, 1, 0), (-1, 1, math.pi / 2), (-1, -1, math.pi), (1, -1, math.pi * 1.5)) for a in np.linspace(a0, a0 + math.pi / 2, 8)])
    o = bpy.data.objects.new('tmp', c); me = bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o); return me
