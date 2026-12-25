"""Blender helpers for the New York films (studio/nycmore): colours, one short way to wire a material, haze that belongs to the sky, the sunset, meshes from arrays.
Metres; x east, y north, z up. Written for bpy 4.2 and later."""
import math, os
import numpy as np
import bpy
from mathutils import Matrix, Vector

INK, CREAM = '#2a1a3e', '#fff6e6'


def lin(h):
    if not isinstance(h, str): return tuple(h[:3])
    h = h.lstrip('#'); c = [int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


def rgba(h): return lin(h) + (1.0,)


SKY = dict(                                        # the city of the pigeon's own game: peach, rose, purple
    sunset=dict(stops=[(-.02, '#f7a07e'), (.03, '#ffc58c'), (.12, '#ffb887'), (.30, '#f79a8c'), (.60, '#b9789f'), (1.0, '#6d5a9c')], glow='#ffd98a', sun='#ffc790', shade='#a7a2ea', power=4.4, el=10, az=289, haze=1 / 2100, k=1.0),
    dusk=dict(stops=[(-.02, '#d9788a'), (.03, '#f59a80'), (.10, '#d9809a'), (.28, '#8a62a8'), (.55, '#4b4590'), (1.0, '#262a62')], glow='#ffb27a', sun='#ff9a62', shade='#7f86dc', power=1.5, el=4, az=262, haze=1 / 4200, k=.62),
)


class Mat:
    """m('ShaderNodeX', Input=value-or-socket): a node; the spelled-out inputs are set or linked."""
    def __init__(self, name, fog=True):
        self.m = bpy.data.materials.new(name); self.m.use_nodes = True; self.t = self.m.node_tree; self.b = self.t.nodes['Principled BSDF']; self.out = self.t.nodes['Material Output']; self.fog = fog

    def __call__(self, kind, _set=None, **inp):
        n = self.t.nodes.new(kind)
        for k, v in (_set or {}).items(): setattr(n, k, v)
        self.put(n, inp); return n

    def put(self, n, inp):
        for k, v in inp.items():
            s = n.inputs[int(k[1:])] if k[0] == 'i' and k[1:].isdigit() else n.inputs[k.replace('_', ' ')]
            if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, s)
            else: s.default_value = v

    def set(self, **inp): self.put(self.b, inp); return self
    def math(self, op, a, b=0.0, c=None, clamp=False):
        n = self('ShaderNodeMath', dict(operation=op, use_clamp=clamp), i0=a, i1=b)
        if c is not None: self.put(n, {'i2': c})
        return n.outputs[0]
    def mix(self, f, a, b, how='MIX'):
        n = self('ShaderNodeMix', dict(data_type='RGBA', blend_type=how)); a, b = [rgba(x) if isinstance(x, (str, tuple)) else x for x in (a, b)]; self.put(n, {'i0': f, 'i6': a, 'i7': b}); return n.outputs[2]
    def attr(self, name, out='Color'): return self('ShaderNodeAttribute', dict(attribute_name=name)).outputs[out]
    def noise(self, vec, scale, detail=4, rough=.55): return self('ShaderNodeTexNoise', Vector=vec, Scale=scale, Detail=detail, Roughness=rough).outputs[0]
    def pos(self): return self('ShaderNodeNewGeometry').outputs['Position']
    def obj(self): return self('ShaderNodeTexCoord').outputs['Object']
    def uv(self): return self('ShaderNodeUVMap', dict(uv_map='uv')).outputs[0]
    def ramp(self, f, *stops):
        n = self('ShaderNodeValToRGB', Fac=f); e = n.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = rgba(c) if isinstance(c, (str, tuple)) else (c, c, c, 1)
        return n.outputs['Color']
    def bump(self, h, strength=.3, dist=.02): return self('ShaderNodeBump', Height=h, Strength=strength, Distance=dist).outputs[0]

    def done(self, shader=None):
        """Puts the haze on: what a camera ray sees fades with distance into the sky behind it. No noise, no volume."""
        sh = shader or self.b.outputs[0]
        if self.fog and HAZE['tree']:
            h = self('ShaderNodeGroup'); h.node_tree = HAZE['tree']; m = self('ShaderNodeMixShader', i0=h.outputs[0], i1=sh, i2=h.outputs[1]); sh = m.outputs[0]
        self.t.links.new(sh, self.out.inputs[0]); self.m.cycles.emission_sampling = 'NONE'; return self.m


HAZE = dict(tree=None)


def sky_nodes(nt, stops, glow, az, vec):
    """Colour of the sky in a direction, as nodes in nt."""
    N, L = nt.nodes.new, nt.links.new
    s = N('ShaderNodeSeparateXYZ'); L(vec, s.inputs[0]); r = N('ShaderNodeValToRGB'); e = r.color_ramp.elements; r.color_ramp.interpolation = 'EASE'
    m = N('ShaderNodeMapRange'); L(s.outputs[2], m.inputs[0]); m.inputs[1].default_value = -.1; m.inputs[2].default_value = 1
    while len(e) < len(stops): e.new(.5)
    for q, (p, c) in zip(e, stops): q.position = (p + .1) / 1.1; q.color = rgba(c)
    L(m.outputs[0], r.inputs[0]); a = math.radians(az); d = N('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; L(vec, d.inputs[0]); d.inputs[1].default_value = Vector((math.sin(a), math.cos(a), .10)).normalized()
    c = N('ShaderNodeMath'); c.operation = 'MAXIMUM'; L(d.outputs['Value'], c.inputs[0]); c.inputs[1].default_value = 0; out = r.outputs[0]
    for pw, k in ((5, .42), (60, .55)):
        p = N('ShaderNodeMath'); p.operation = 'POWER'; L(c.outputs[0], p.inputs[0]); p.inputs[1].default_value = pw; q = N('ShaderNodeMath'); q.operation = 'MULTIPLY'; L(p.outputs[0], q.inputs[0]); q.inputs[1].default_value = k
        x = N('ShaderNodeMix'); x.data_type = 'RGBA'; L(q.outputs[0], x.inputs[0]); L(out, x.inputs[6]); x.inputs[7].default_value = rgba(glow); out = x.outputs[2]
    return out


def setup(sky='sunset', spp=24, scale=100, seed=0, exposure=0.0, clouds=True, sunk=1.0):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; S = dict(SKY[sky]); s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.adaptive_min_samples = 8
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 4; c.transparent_max_bounces = 6; c.sample_clamp_indirect = 3; c.sample_clamp_direct = 12; c.caustics_reflective = c.caustics_refractive = False; c.seed = seed; c.blur_glossy = 1
    r = s.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, scale; r.fps = 30; r.image_settings.file_format = 'PNG'; r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .5
    s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.exposure = exposure
    w = bpy.data.worlds.new('sky'); s.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; g = nt.nodes.new('ShaderNodeTexCoord'); col = sky_nodes(nt, S['stops'], S['glow'], S['az'], g.outputs['Generated'])
    if clouds: col = cloud_nodes(nt, col, g.outputs['Generated'], S)
    lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; gl = nt.nodes.new('ShaderNodeMath'); gl.operation = 'MULTIPLY'; nt.links.new(lp.outputs['Is Diffuse Ray'], gl.inputs[0]); gl.inputs[1].default_value = .62; nt.links.new(gl.outputs[0], mx.inputs[0]); nt.links.new(col, mx.inputs[6]); mx.inputs[7].default_value = rgba(S['shade'])      # what lights the shadows is cooler than what we see: violet, so blue stays blue
    nt.links.new(mx.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = S['k']
    h = bpy.data.node_groups.new('haze', 'ShaderNodeTree'); o = h.nodes.new('NodeGroupOutput'); h.interface.new_socket('f', in_out='OUTPUT', socket_type='NodeSocketFloat'); h.interface.new_socket('s', in_out='OUTPUT', socket_type='NodeSocketShader')
    N, L = h.nodes.new, h.links.new; geo = N('ShaderNodeNewGeometry'); neg = N('ShaderNodeVectorMath'); neg.operation = 'SCALE'; L(geo.outputs['Incoming'], neg.inputs[0]); neg.inputs['Scale'].default_value = -1
    fl = N('ShaderNodeVectorMath'); fl.operation = 'MULTIPLY_ADD'; L(neg.outputs[0], fl.inputs[0]); fl.inputs[1].default_value = (1, 1, .35); fl.inputs[2].default_value = (0, 0, .03); nn = N('ShaderNodeVectorMath'); nn.operation = 'NORMALIZE'; L(fl.outputs[0], nn.inputs[0])
    col = sky_nodes(h, S['stops'], S['glow'], S['az'], nn.outputs[0]); em = N('ShaderNodeEmission'); L(col, em.inputs[0]); em.inputs[1].default_value = S['k'] * .97; L(em.outputs[0], o.inputs[1])
    lp = N('ShaderNodeLightPath'); cam = N('ShaderNodeCameraData'); a = N('ShaderNodeMath'); a.operation = 'MULTIPLY'; L(cam.outputs['View Distance'], a.inputs[0]); a.inputs[1].default_value = -S['haze']; b = N('ShaderNodeMath'); b.operation = 'EXPONENT'; L(a.outputs[0], b.inputs[0]); d = N('ShaderNodeMath'); d.operation = 'SUBTRACT'; d.inputs[0].default_value = 1; L(b.outputs[0], d.inputs[1])
    e = N('ShaderNodeMath'); e.operation = 'MULTIPLY'; L(d.outputs[0], e.inputs[0]); L(lp.outputs['Is Camera Ray'], e.inputs[1]); L(e.outputs[0], o.inputs[0]); HAZE['tree'] = h
    l = bpy.data.lights.new('sun', 'SUN'); l.color = lin(S['sun']); l.energy = S['power'] * sunk; l.angle = math.radians(1.6); so = bpy.data.objects.new('sun', l); link(so); so.rotation_euler = sun_dir(S).to_track_quat('Z', 'Y').to_euler()
    return s, S


def cloud_nodes(nt, col, vec, S):
    """A few long evening clouds, lit from under."""
    N, L = nt.nodes.new, nt.links.new; s = N('ShaderNodeSeparateXYZ'); L(vec, s.inputs[0]); z = N('ShaderNodeMath'); z.operation = 'MAXIMUM'; L(s.outputs[2], z.inputs[0]); z.inputs[1].default_value = .02; z2 = N('ShaderNodeMath'); z2.operation = 'ADD'; L(z.outputs[0], z2.inputs[0]); z2.inputs[1].default_value = .12
    c = N('ShaderNodeCombineXYZ')
    for i in (0, 1): d = N('ShaderNodeMath'); d.operation = 'DIVIDE'; L(s.outputs[i], d.inputs[0]); L(z2.outputs[0], d.inputs[1]); L(d.outputs[0], c.inputs[i])
    mp = N('ShaderNodeMapping'); L(c.outputs[0], mp.inputs[0]); mp.inputs['Scale'].default_value = (.55, 1.25, 1); mp.inputs['Rotation'].default_value = (0, 0, .5); n = N('ShaderNodeTexNoise'); L(mp.outputs[0], n.inputs['Vector']); n.inputs['Scale'].default_value = 1.1; n.inputs['Detail'].default_value = 7; n.inputs['Roughness'].default_value = .56
    r = N('ShaderNodeMapRange'); L(n.outputs[0], r.inputs[0]); r.inputs[1].default_value = .53; r.inputs[2].default_value = .74; r.interpolation_type = 'SMOOTHSTEP'; f = N('ShaderNodeMapRange'); L(s.outputs[2], f.inputs[0]); f.inputs[1].default_value = .02; f.inputs[2].default_value = .16; k = N('ShaderNodeMath'); k.operation = 'MULTIPLY'; L(r.outputs[0], k.inputs[0]); L(f.outputs[0], k.inputs[1]); k2 = N('ShaderNodeMath'); k2.operation = 'MULTIPLY'; L(k.outputs[0], k2.inputs[0]); k2.inputs[1].default_value = .8
    x = N('ShaderNodeMix'); x.data_type = 'RGBA'; L(k2.outputs[0], x.inputs[0]); L(col, x.inputs[6]); x.inputs[7].default_value = rgba('#ffd2b0' if S['k'] > .9 else '#e58a9a'); return x.outputs[2]


def sun_dir(S): a, e = math.radians(S['az']), math.radians(S['el']); return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
def link(o): bpy.context.scene.collection.objects.link(o); return o


def mesh(name, v, faces, mats, uv=None, col=None, which=None, smooth=False, attrs=None):
    """v (n,3); faces list of index tuples or an (m,4) array; uv one per corner (or per vertex when it has n rows); col one per vertex (linear rgb or rgba)."""
    me = bpy.data.meshes.new(name); v = np.asarray(v, 'f4')
    if isinstance(faces, np.ndarray):
        m, k = faces.shape; me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(m * k); me.loops.foreach_set('vertex_index', faces.astype('i4').ravel()); me.polygons.add(m); me.polygons.foreach_set('loop_start', np.arange(m, dtype='i4') * k); me.update(calc_edges=True); li = faces.ravel()
    else:
        me.from_pydata(v.tolist(), [], [tuple(int(i) for i in f) for f in faces]); li = np.array([i for f in faces for i in f])
    if uv is not None: uv = np.asarray(uv, 'f4'); uv = uv[li] if len(uv) == len(v) and len(uv) != len(li) else uv; me.uv_layers.new(name='uv').data.foreach_set('uv', uv.ravel())
    if col is not None: c = np.ones((len(v), 4), 'f4'); c[:, :np.shape(col)[1]] = col; me.attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', c.ravel())
    for k, a in (attrs or {}).items(): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(a, 'f4').ravel())
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(m)
    if which is not None: me.polygons.foreach_set('material_index', np.asarray(which, 'i4'))
    me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), smooth)); me.update(); return link(bpy.data.objects.new(name, me))


class Heap:
    """Quads gathered into one mesh: position, uv (metres), a colour per vertex and four spare numbers per vertex (what the wall shader reads)."""
    def __init__(self): self.v, self.f, self.uv, self.c, self.w, self.n = [], [], [], [], [], 0
    def add(self, v, f, c, uv=None, w=(0, 0, 0, 0)):
        v = np.asarray(v, 'f8').reshape(-1, 3); k = len(v); self.v.append(v); self.f.append(np.asarray(f, int).reshape(-1, 4) + self.n); self.uv.append(np.zeros((k, 2)) if uv is None else np.asarray(uv, float).reshape(-1, 2)); c = np.asarray(lin(c) if isinstance(c, str) else c, float); self.c.append(np.broadcast_to(c, (k, 3)) if c.ndim == 1 else c); self.w.append(np.broadcast_to(np.asarray(w, float), (k, 4))); self.n += k
    def quad(self, p, c, uv=None, w=(0, 0, 0, 0)): self.add(p, [[0, 1, 2, 3]], c, uv, w)
    def prism(self, poly, z0, z1, c, w=(0, 0, 0, 0), top=None, cap=True, taper=1.0, u0=0.0, about=None):
        """Upright walls over a counter-clockwise outline, each wall with uv in metres (u along it, v height above z0)."""
        p = np.asarray(poly, float); q = p if taper == 1 else (p - (p.mean(0) if about is None else about)) * taper + (p.mean(0) if about is None else about); n = len(p); u = u0
        for i in range(n):
            a, b, a1, b1 = p[i], p[(i + 1) % n], q[i], q[(i + 1) % n]; L = float(np.hypot(*(b - a))); self.add([(*a, z0), (*b, z0), (*b1, z1), (*a1, z1)], [[0, 1, 2, 3]], c, [(u, z0), (u + L, z0), (u + L, z1), (u, z1)], w); u += L
        if cap: self.cap(q, z1, top or c)
    def cap(self, p, z, c):
        p = np.asarray(p, float); n = len(p); m = p.mean(0); v = [(*x, z) for x in p] + [(*m, z)]
        self.add(v, [(i, (i + 1) % n, n, n) for i in range(n)] if n != 4 else [(0, 1, 2, 3)], c, np.array(v)[:, :2])
    def box(self, c, s, col, rot=0.0, w=(0, 0, 0, 0), top=None):
        """Centre of its foot c, size s."""
        x, y, z = s[0] / 2, s[1] / 2, s[2]; a, b = math.cos(rot), math.sin(rot); P = [(c[0] + a * i - b * j, c[1] + b * i + a * j) for i, j in ((-x, -y), (x, -y), (x, y), (-x, y))]; self.prism(P, c[2], c[2] + z, col, w, top); self.add([(*q, c[2]) for q in P[::-1]], [[0, 1, 2, 3]], col)
    def tube(self, pts, r, col, n=8, closed=False):
        p = np.asarray(pts, float); m = len(p); T = np.gradient(p, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; up = np.where(np.abs(T[:, 2:3]) > .9, [[1.0, 0, 0]], [[0, 0, 1.0]]); A = np.cross(T, up); A /= np.linalg.norm(A, axis=1)[:, None]; B = np.cross(T, A); a = np.arange(n) * 2 * math.pi / n; r = np.broadcast_to(r, m)[:, None, None]
        v = p[:, None] + r * (np.cos(a)[None, :, None] * A[:, None] + np.sin(a)[None, :, None] * B[:, None]); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]; self.add(v.reshape(-1, 3), f, col, np.stack([np.repeat(np.arange(m), n), np.tile(a, m)], 1))
    def lathe(self, c, prof, col, n=24, w=(0, 0, 0, 0), rot=0.0):
        """prof: (radius, z) from the bottom up."""
        a = np.arange(n) * 2 * math.pi / n + rot; v = np.array([[(c[0] + r * math.cos(t), c[1] + r * math.sin(t), c[2] + z) for t in a] for r, z in prof]); m = len(prof); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]
        r0 = max(p[0] for p in prof); self.add(v.reshape(-1, 3), f, col, np.stack([np.tile(a * r0, m), np.repeat([p[1] for p in prof], n)], 1), w)
    def move(self, M): M = np.asarray(M, float); self.v = [x @ M[:3, :3].T + M[:3, 3] for x in self.v]; return self
    def join(self, h, M=None):
        for v, f, uv, c, w in zip(h.v, h.f, h.uv, h.c, h.w):
            self.v.append(v if M is None else v @ np.asarray(M)[:3, :3].T + np.asarray(M)[:3, 3]); self.uv.append(uv); self.c.append(c); self.w.append(w)
        self.f += [f + self.n for f in h.f]; self.n += h.n; return self
    def make(self, name, mat, smooth=False):
        w = np.concatenate(self.w); f = np.concatenate(self.f); o = mesh(name, np.concatenate(self.v), [tuple(q) if q[2] != q[3] else tuple(q[:3]) for q in f.tolist()] if (f[:, 2] == f[:, 3]).any() else f, mat, None, np.concatenate(self.c), smooth=smooth, attrs={'w%d' % i: w[:, i] for i in range(4)})
        uv = np.concatenate(self.uv); li = np.zeros(len(o.data.loops), 'i4'); o.data.loops.foreach_get('vertex_index', li); o.data.uv_layers.new(name='uv').data.foreach_set('uv', uv[li].astype('f4').ravel()); return o


def frame(T, up=(0, 0, 1)):
    """4x4 whose x looks along T."""
    x = Vector(T).normalized(); y = Vector(up).cross(x).normalized(); z = x.cross(y); m = Matrix((x, y, z)).transposed().to_4x4(); return m


def plain(name, col, rough=.55, metal=0.0, spec=.4, emit=0.0, noise=.12, scale=3.0, coat=0.0, bump=0.0, vert=False):
    m = Mat(name); c = m.attr('col') if vert else rgba(col); n = m.noise(m.obj(), scale, 5); c = m.mix(noise, c, m.mix(1.0, c, m.ramp(n, (.25, 0.35), (.75, 1.0)), 'MULTIPLY')); m.set(Base_Color=c, Roughness=rough, Metallic=metal, Specular_IOR_Level=spec, Coat_Weight=coat, Coat_Roughness=.08)
    if emit: m.set(Emission_Color=c, Emission_Strength=emit)
    if bump: m.set(Normal=m.bump(m.noise(m.obj(), scale * 6, 6), bump))
    return m.done()
