"""Toys and light for the films of `heard`, in Blender (bpy, Cycles on the CPU). x right, y away from the camera, z up, metres.
Shapes are made from arrays so that a frame can bend them: tube() sweeps a round section along points and can be asked again each frame."""
import math
import numpy as np
import bpy
from mathutils import Matrix, Vector

FPS = 30


def lin(h):
    """'#rrggbb' (as seen on a screen) to the numbers Blender wants."""
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


def start(spp, scale, world='#101018', strength=.35, look=None, exposure=0.0, bounces=3):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.adaptive_min_samples = max(6, spp // 2)
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = max(bounces, 6); c.diffuse_bounces = bounces; c.glossy_bounces = 3; c.transmission_bounces = 6; c.transparent_max_bounces = 6; c.sample_clamp_indirect = 3; c.sample_clamp_direct = 12; c.caustics_reflective = False; c.caustics_refractive = False; c.blur_glossy = 1.0; c.use_light_tree = True; c.seed = 7
    r = s.render; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, scale; r.fps = FPS; r.use_persistent_data = True; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.use_motion_blur = False
    s.view_settings.view_transform = 'AgX'; s.view_settings.exposure = exposure
    if look:
        try: s.view_settings.look = look
        except TypeError: pass
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (*lin(world), 1); b.inputs[1].default_value = strength; return s


_m = {}


def mat(name, col='#ffffff', rough=.45, metal=0.0, coat=0.0, glow=0.0, glass=0.0, sss=0.0, tex=None, col2=None, size=.1, grout=.06, bump=.0, ior=1.45):
    """tex: None, 'tile' (square tiles, col2 = grout, size = a tile), 'check', 'stripe', 'planks'. UV is in metres."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; N, L = nt.nodes.new, nt.links.new; c = (*lin(col), 1); i = p.inputs
    i['Base Color'].default_value = c; i['Roughness'].default_value = rough; i['Metallic'].default_value = metal; i['Coat Weight'].default_value = coat; i['Coat Roughness'].default_value = .08; i['Transmission Weight'].default_value = glass; i['IOR'].default_value = ior
    i['Emission Color'].default_value = c; i['Emission Strength'].default_value = glow
    if sss: i['Subsurface Weight'].default_value = sss; i['Subsurface Radius'].default_value = (.06, .03, .02); i['Subsurface Scale'].default_value = .5
    if tex:
        uv = N('ShaderNodeUVMap'); uv.uv_map = 'uv'; mp = N('ShaderNodeMapping'); L(uv.outputs[0], mp.inputs[0]); k = 1 / size; c2 = (*lin(col2 or col), 1)
        if tex in ('tile', 'planks'):
            t = N('ShaderNodeTexBrick'); t.offset = 0 if tex == 'tile' else .43; mp.inputs['Scale'].default_value = (k, k, k); t.inputs['Color1'].default_value = c; d = .93 if tex == 'tile' else .74; t.inputs['Color2'].default_value = (c[0] * d, c[1] * d, c[2] * d, 1); t.inputs['Mortar'].default_value = c2; t.inputs['Scale'].default_value = 1; t.inputs['Mortar Size'].default_value = grout / 2; t.inputs['Mortar Smooth'].default_value = .25; t.inputs['Brick Width'].default_value = 1 if tex == 'tile' else 7; t.inputs['Row Height'].default_value = 1; L(mp.outputs[0], t.inputs[0]); L(t.outputs[0], i['Base Color'])
            b = N('ShaderNodeBump'); b.invert = True; b.inputs['Strength'].default_value = .5; b.inputs['Distance'].default_value = .004; L(t.outputs[1], b.inputs['Height']); L(b.outputs[0], i['Normal']); L(b.outputs[0], i['Coat Normal'])
        elif tex == 'check': t = N('ShaderNodeTexChecker'); mp.inputs['Scale'].default_value = (k, k, k); t.inputs['Scale'].default_value = 1; t.inputs[1].default_value = c; t.inputs[2].default_value = c2; L(mp.outputs[0], t.inputs[0]); L(t.outputs[0], i['Base Color'])
        elif tex == 'stripe':
            sx = N('ShaderNodeSeparateXYZ'); L(uv.outputs[0], sx.inputs[0]); a = N('ShaderNodeMath'); a.operation = 'PINGPONG'; a.inputs[1].default_value = size; L(sx.outputs[0], a.inputs[0]); g = N('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = size / 2; L(a.outputs[0], g.inputs[0]); x = N('ShaderNodeMix'); x.data_type = 'RGBA'; L(g.outputs[0], x.inputs[0]); x.inputs[6].default_value = c; x.inputs[7].default_value = c2; L(x.outputs[2], i['Base Color'])
    if bump: n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 60; b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = .01; tc = N('ShaderNodeTexCoord'); L(tc.outputs['Object'], n.inputs[0]); L(n.outputs[0], b.inputs['Height']); L(b.outputs[0], i['Normal'])
    m.cycles.emission_sampling = 'AUTO' if glow > 1.5 else 'NONE'; return m


def tint(m, col=None, glow=None, base=None):
    i = m.node_tree.nodes['Principled BSDF'].inputs
    if col is not None: i['Emission Color'].default_value = (*col, 1)
    if base is not None: i['Base Color'].default_value = (*base, 1)
    if glow is not None: i['Emission Strength'].default_value = glow


def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent is not None: o.parent = parent
    return o


def empty(at=(0, 0, 0), parent=None): o = bpy.data.objects.new('e', None); o.location = at; return link(o, parent)


def mesh(v, f, m=None, uv=None, smooth=True, parent=None, at=None):
    me = bpy.data.meshes.new('m'); me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(map(int, q)) for q in f])
    if uv is not None: me.uv_layers.new(name='uv').data.foreach_set('uv', np.asarray(uv, 'f4').ravel())
    for x in (m if isinstance(m, (list, tuple)) else [m]):
        if x: me.materials.append(x)
    me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons)); me.update(); o = bpy.data.objects.new('o', me)
    if at is not None: o.location = at
    return link(o, parent)


def plane(o, u, v, m, parent=None, uv0=(0, 0)):
    """A flat piece from corner o along u and v; UV in metres."""
    o, u, v = (np.array(a, float) for a in (o, u, v)); a, b = np.linalg.norm(u), np.linalg.norm(v); x, y = uv0
    return mesh([o, o + u, o + u + v, o + v], [(0, 1, 2, 3)], m, [(x, y), (x + a, y), (x + a, y + b), (x, y + b)], False, parent)


def rbox(size, at, m, r=.03, parent=None, seg=3, rot=None):
    """A box with round edges, at = its middle."""
    x, y, z = [s / 2 for s in size]; v = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]; f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    uv = []; s = size
    for q, (i, j) in zip(f, [(1, 2), (1, 2), (0, 2), (0, 2), (0, 1), (0, 1)]): uv += [(v[k][i], v[k][j]) for k in q]
    o = mesh(v, f, m, uv, True, parent, at); b = o.modifiers.new('b', 'BEVEL'); b.width = min(r, min(size) * .49); b.segments = seg; b.limit_method = 'NONE'; b.harden_normals = False
    if rot: o.rotation_euler = rot
    return o


def lathe(prof, m, at=(0, 0, 0), n=40, parent=None, scale=(1, 1, 1), sub=0, rot=None, caps=(True, True)):
    """prof: (radius, height) from bottom to top."""
    v, f = [], []; k = len(prof)
    for r, h in prof: v += [(max(r, 1e-4) * math.cos(2 * math.pi * i / n), max(r, 1e-4) * math.sin(2 * math.pi * i / n), h) for i in range(n)]
    for j in range(k - 1): f += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
    f += [tuple(range(n))[::-1]] * caps[0] + [tuple((k - 1) * n + i for i in range(n))] * caps[1]; o = mesh(v, f, m, None, True, parent, at); o.scale = scale
    if rot: o.rotation_euler = rot
    if sub: s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = sub
    return o


def ball(r, at, m, parent=None, scale=(1, 1, 1), n=28, cut=None, rot=None):
    """A sphere; cut = the height (share of r, -1..1) under which it is left out (a cap, a lid)."""
    a0 = -math.pi / 2 if cut is None else math.asin(cut); k = n // 2; p = [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(a0, math.pi / 2, k)]; return lathe(p, m, at, n, parent, scale, 0, rot)


def sweep(P, R, n=12):
    """Points (k,3) and radii to a tube's vertices; ends rounded by two extra rings."""
    P = np.asarray(P, float); R = np.broadcast_to(np.asarray(R, float), (len(P),)).copy(); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12
    a, b = P[0], P[-1]; Q, S, D = [], [], []
    for x, s in ((-1.0, .02), (-.92, .39), (-.7, .714), (-.38, .925)): Q.append(a + d[0] * R[0] * x); S.append(R[0] * s); D.append(d[0])
    Q += list(P); S += list(R); D += list(d)
    for x, s in ((.38, .925), (.7, .714), (.92, .39), (1.0, .02)): Q.append(b + d[-1] * R[-1] * x); S.append(R[-1] * s); D.append(d[-1])
    Q, S, D = map(np.array, (Q, S, D)); u = np.cross(D[0], [0, 0, 1.0]); u = u if np.linalg.norm(u) > .05 else np.cross(D[0], [1.0, 0, 0]); u /= np.linalg.norm(u); out = []; t = np.arange(n) * 2 * math.pi / n
    for q, s, e in zip(Q, S, D): u = u - e * (u @ e); u /= np.linalg.norm(u) + 1e-12; w = np.cross(e, u); out.append(q + s * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * w))
    return np.concatenate(out)


def bend(P, k=12):
    """A smooth line through a few points."""
    from scipy.interpolate import CubicSpline
    P = np.asarray(P, float)
    if len(P) == 2: return P[0] + (P[1] - P[0]) * np.linspace(0, 1, k)[:, None]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) + 1e-6)]; return CubicSpline(s, P, axis=0, bc_type='natural')(np.linspace(0, s[-1], k))


class Tube:
    """A round tube that can be given a new way every frame (always the same number of points)."""
    def __init__(self, P, R, m, k=12, n=12, parent=None):
        self.k, self.n = k, n; v = sweep(bend(P, k) if len(P) != k else P, self.rad(R), n); j = len(v) // n; f = [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for a in range(j - 1) for i in range(n)]; self.o = mesh(v, f, m, None, True, parent)
    def rad(self, R): R = np.atleast_1d(np.asarray(R, float)); return np.interp(np.linspace(0, 1, self.k), np.linspace(0, 1, len(R)), R)
    def set(self, P, R):
        v = sweep(bend(P, self.k) if len(P) != self.k else P, self.rad(R), self.n); self.o.data.vertices.foreach_set('co', v.astype('f4').ravel()); self.o.data.update()


def area(at, to, size, col, watts, shape='DISK', spread=None):
    l = bpy.data.lights.new('l', 'AREA'); l.shape = shape; l.size = size; l.color = lin(col); l.energy = watts
    if spread: l.spread = math.radians(spread)
    o = bpy.data.objects.new('l', l); o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return link(o)


def point(at, r, col, watts): l = bpy.data.lights.new('p', 'POINT'); l.shadow_soft_size = r; l.color = lin(col); l.energy = watts; o = bpy.data.objects.new('p', l); o.location = at; return link(o)


def spot(at, to, col, watts, angle=40, r=.1): l = bpy.data.lights.new('s', 'SPOT'); l.shadow_soft_size = r; l.color = lin(col); l.energy = watts; l.spot_size = math.radians(angle); l.spot_blend = .4; o = bpy.data.objects.new('s', l); o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); return link(o)


class Camera:
    def __init__(self, fstop=None): c = bpy.data.cameras.new('c'); c.sensor_fit = 'VERTICAL'; c.sensor_height = 24; c.clip_start = .02; self.c = c; self.o = link(bpy.data.objects.new('c', c)); bpy.context.scene.camera = self.o; c.dof.use_dof = bool(fstop); c.dof.aperture_fstop = fstop or 8
    def set(self, at, to, fov, roll=0.0, focus=None):
        """fov: up and down, degrees; roll in degrees."""
        self.o.location = at; q = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y'); self.o.rotation_mode = 'QUATERNION'; self.o.rotation_quaternion = q @ Matrix.Rotation(math.radians(roll), 4, 'Z').to_quaternion(); self.c.lens = 12 / math.tan(math.radians(fov) / 2)
        if focus: self.c.dof.focus_distance = focus


def turn(o, d, up=(0, 0, 1)):
    """Point an object's +y along d."""
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(d).to_track_quat('Y', 'Z')
