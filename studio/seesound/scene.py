"""The desk by the window in Blender (bpy, Cycles on the processor): a red box with one big knob, a bench scope, two cables. Our own designs, no maker's
name or shape. What is on the glass, how bright the lamps are and where the knobs stand all come from the sound (scope.py, sound.py), picture by picture.

    python studio/seesound/scene.py OUT_DIR --data DIR (glass/00001.png .., film.json) --pictures 0,1,2 | --at 0.5,7.2 [--w 1080] [--samples 48]"""
import json, math, os, sys
import warnings; warnings.filterwarnings('ignore', category=DeprecationWarning)
import bpy, numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sound as S
FONTS = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'fonts'); TAU = 2 * math.pi
sm = lambda t, a, b: float(S.smooth(t, a, b))
PED = Vector((0, -.95, 0)); FRONT = 1.15; GW, GH, GZ = 2.36, 2.065, 1.83                       # the box on the desk; the scope's face, its glass
LAND = S.BEAT


def lin(h): h = h.lstrip('#'); return tuple((lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.,)


def link(o, parent=None): bpy.context.scene.collection.objects.link(o); o.parent = parent; return o
def empty(name, parent=None, at=(0, 0, 0)): o = link(bpy.data.objects.new(name, None), parent); o.location = at; return o


def mat(name, col, rough=.4, metal=0., coat=0., emit=0., bump=None, trans=0., ior=1.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; c = lin(col); I = b.inputs; I['Base Color'].default_value = c; I['Roughness'].default_value = rough; I['Metallic'].default_value = metal; I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .08; I['Transmission Weight'].default_value = trans; I['IOR'].default_value = ior
    if emit: I['Emission Color'].default_value = c; I['Emission Strength'].default_value = emit
    if bump:                                                                               # (grain size, how deep): powder coat, leather, plaster
        n = t.nodes.new('ShaderNodeTexNoise'); g = t.nodes.new('ShaderNodeTexCoord'); u = t.nodes.new('ShaderNodeBump'); n.inputs['Scale'].default_value = bump[0]; n.inputs['Detail'].default_value = 3; u.inputs['Strength'].default_value = bump[1]; u.inputs['Distance'].default_value = .01
        t.links.new(g.outputs['Object'], n.inputs['Vector']); t.links.new(n.outputs[0], u.inputs['Height']); t.links.new(u.outputs[0], I['Normal']); r = t.nodes.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value = rough - .07; r.inputs['To Max'].default_value = rough + .09; t.links.new(n.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], I['Roughness'])
    return m


def wood(name, dark, light, scale=1., rough=.38, planks=1.25):
    """Oiled oak: long grain, rings, pores, and boards with a thin gap."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes.new, t.links.new; b = t.nodes['Principled BSDF']; g = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); L(g.outputs['Object'], sp.inputs[0])
    def M(op, a, b_=None, c=None):
        q = N('ShaderNodeMath'); q.operation = op
        for i, v in enumerate((a, b_, c)):
            if v is None: continue
            if hasattr(v, 'links'): L(v, q.inputs[i])
            else: q.inputs[i].default_value = v
        return q.outputs[0]
    row = M('DIVIDE', sp.outputs[1], planks); idx = M('FLOOR', row); fr = M('FRACT', row); wn = N('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '1D'; L(idx, wn.inputs['W'])
    cv = N('ShaderNodeCombineXYZ'); L(M('ADD', M('MULTIPLY', sp.outputs[0], .22 * scale), M('MULTIPLY', wn.outputs[0], 37.)), cv.inputs[0]); L(M('MULTIPLY', sp.outputs[1], 1.9 * scale), cv.inputs[1]); L(sp.outputs[2], cv.inputs[2])
    a = N('ShaderNodeTexNoise'); a.inputs['Scale'].default_value = 1.5; a.inputs['Detail'].default_value = 5; a.inputs['Distortion'].default_value = .5; L(cv.outputs[0], a.inputs['Vector']); ring = M('FRACT', M('MULTIPLY', a.outputs[0], 9.)); ring = M('POWER', ring, 2.2)
    c2 = N('ShaderNodeCombineXYZ'); L(M('MULTIPLY', sp.outputs[0], 1.4), c2.inputs[0]); L(M('MULTIPLY', sp.outputs[1], 46.), c2.inputs[1]); L(wn.outputs[0], c2.inputs[2]); p = N('ShaderNodeTexNoise'); p.inputs['Scale'].default_value = 1.6; p.inputs['Detail'].default_value = 6; L(c2.outputs[0], p.inputs['Vector'])
    f = M('ADD', M('MULTIPLY', ring, .42), M('ADD', M('MULTIPLY', p.outputs[0], .75), M('MULTIPLY', wn.outputs[0], .18))); r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = lin(light); r.color_ramp.elements[1].color = lin(dark); r.color_ramp.elements[0].position = .28; r.color_ramp.elements[1].position = 1.0; L(f, r.inputs[0])
    gap = M('MULTIPLY', M('GREATER_THAN', fr, .008), M('LESS_THAN', fr, .992)); x = N('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = lin('#160c06'); L(gap, x.inputs[0]); L(r.outputs[0], x.inputs[7]); L(x.outputs[2], b.inputs['Base Color'])
    L(M('ADD', rough, M('MULTIPLY', p.outputs[0], .22)), b.inputs['Roughness']); u = N('ShaderNodeBump'); u.inputs['Strength'].default_value = .35; u.inputs['Distance'].default_value = .012; L(M('ADD', M('MULTIPLY', f, -.5), M('MULTIPLY', gap, 1.)), u.inputs['Height']); L(u.outputs[0], b.inputs['Normal']); b.inputs['Coat Weight'].default_value = .12; return m


def fill(me, v, f, angle=35):
    me.clear_geometry(); v = np.asarray(v, 'f4'); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); q = [np.asarray(x, 'i4') for x in f if len(x)]; n = sum(x.size for x in q); me.loops.add(n); me.loops.foreach_set('vertex_index', np.concatenate([x.ravel() for x in q])); tot = np.concatenate([np.full(len(x), x.shape[1]) for x in q]); me.polygons.add(len(tot))
    me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(tot)[:-1]]).astype('i4')); me.update(calc_edges=True); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(angle))


def grid(r, c, wrap=True): i, j = np.meshgrid(np.arange(r - 1), np.arange(c if wrap else c - 1), indexing='ij'); a = i * c + j; b = i * c + (j + 1) % c; return np.stack([a, b, b + c, a + c], -1).reshape(-1, 4)
def obj(name, me, m, parent=None): o = link(bpy.data.objects.new(name, me), parent); me.materials.append(m); return o


def lathe(name, prof, m, parent=None, at=(0, 0, 0), n=96, axis='z', knurl=None, angle=35):
    """A turned solid, prof [(radius, height)]; knurl (teeth, depth, from height, to height)."""
    a = np.arange(n) * TAU / n; rows = []
    for r, h in prof: rr = np.full(n, float(r)) - (knurl[1] * (.5 + .5 * np.cos(a * knurl[0])) if knurl and knurl[2] <= h <= knurl[3] else 0); rows.append(np.stack([rr * np.cos(a), rr * np.sin(a), np.full(n, h)], -1))
    v = np.concatenate(rows); v = v if axis == 'z' else np.stack([v[:, 0], -v[:, 2], v[:, 1]], -1) if axis == 'y' else np.stack([v[:, 2], v[:, 0], v[:, 1]], -1)
    me = bpy.data.meshes.new(name); k = len(prof) - 1; fill(me, v, [grid(len(prof), n)] + [np.arange(n)[::-1][None]] * (prof[0][0] > .001) + [(np.arange(n) + k * n)[None]] * (prof[-1][0] > .001), angle); o = obj(name, me, m, parent); o.location = at; return o


def block(name, size, r, m, parent=None, at=(0, 0, 0), slope=0.):
    """A box with round edges; slope: how much lower its top is at the front."""
    me = bpy.data.meshes.new(name); x, y, z = [q / 2 for q in size]; v = [(a * x, b * y, c * z - (slope if c > 0 and b < 0 else 0)) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]; fill(me, v, [[(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]]); o = obj(name, me, m, parent); o.location = at
    b = o.modifiers.new('b', 'BEVEL'); b.width = r; b.segments = 5; w = o.modifiers.new('n', 'WEIGHTED_NORMAL'); w.keep_sharp = False; return o


def words(s, size, m, parent, at, rot=(0, 0, 0), font='BarlowCondensed-Bold.ttf', deep=.004, align='CENTER'):
    c = bpy.data.curves.new(s, 'FONT'); c.body = s; c.font = bpy.data.fonts.load(os.path.join(FONTS, font), check_existing=True); c.size = size; c.align_x = align; c.align_y = 'CENTER'; c.extrude = deep; c.space_character = 1.05; o = link(bpy.data.objects.new(s, c), parent); o.location = at; o.rotation_euler = rot; c.materials.append(m); return o


def tube(name, m, r, parent=None):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 5; c.resolution_u = 20; o = link(bpy.data.objects.new(name, c), parent); c.materials.append(m); return o


def path(o, pts):
    c = o.data; c.splines.clear(); s = c.splines.new('BEZIER'); s.bezier_points.add(len(pts) - 1)
    for b, p in zip(s.bezier_points, pts): b.co = p; b.handle_left_type = b.handle_right_type = 'AUTO'


# the eye: (film second, where it stands, what it looks at, lens). One take: it never cuts.
EYE = [(0., (.55, -6.5, 3.35), (.02, -.05, 1.86), 50), (1.7, (.25, -6.2, 3.15), (0, .05, 1.82), 50), (3.5, (-.35, -5.8, 2.95), (0, .3, 1.88), 50), (5.4, (-.75, -5.2, 2.8), (0, .5, 1.92), 50), (7.3, (-1.05, -4.75, 2.6), (.0, .05, 1.76), 50), (9.9, (.80, -4.75, 2.7), (.0, .05, 1.76), 50),
       (11.6, (1.35, -5.0, 2.8), (0, .2, 1.80), 50), (14.2, (.45, -4.4, 2.5), (0, .1, 1.73), 50), (17.0, (-.85, -4.95, 2.7), (0, .15, 1.78), 50), (19.6, (-.35, -5.0, 2.65), (0, .3, 1.84), 50), (21.4, (.10, -4.9, 2.7), (0, .3, 1.88), 50), (23.6, (.12, -4.0, 2.4), (0, .8, 1.94), 50), (25.8, (.02, -2.75, 2.1), (0, 1.15, 2.02), 50), (27.35, (0, -2.45, 2.04), (0, 1.15, 2.03), 50),
       (28.25, (-.35, -6.1, 3.0), (0, .1, 1.84), 50), (31.0, (.15, -6.4, 3.2), (0, -.02, 1.84), 50), (S.T_END, (.55, -6.5, 3.35), (.02, -.05, 1.86), 50)]


def eye(t):
    """Position, target and lens at film time t: a monotone cubic through EYE, so it eases and never overshoots."""
    T = np.array([e[0] for e in EYE]); P = np.array([list(e[1]) + list(e[2]) + [e[3]] for e in EYE], float); h = np.diff(T)[:, None]; q = np.diff(P, axis=0) / h; m = np.zeros_like(P); a, b = q[:-1], q[1:]; w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    with np.errstate(divide='ignore', invalid='ignore'): m[1:-1] = np.where(a * b > 0, (w1 + w2) / (w1 / a + w2 / b), 0)
    i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 2)); u = (t - T[i]) / h[i, 0]; H = h[i, 0]; r = (2 * u ** 3 - 3 * u * u + 1) * P[i] + (u ** 3 - 2 * u * u + u) * H * m[i] + (-2 * u ** 3 + 3 * u * u) * P[i + 1] + (u ** 3 - u * u) * H * m[i + 1]; return r[:3], r[3:6], r[6]


def box_pose(t):
    """The red box: it drops onto the desk on beat two, knocks once more, sits; in the last half second it hops, which is where the film begins again."""
    g = 34.; z0, v0 = 1.75, -(1.75 - g * LAND ** 2 / 2) / LAND                               # units are 10 cm: a light, slightly slow fall
    if t < LAND: z = z0 + v0 * t - g * t * t / 2; k = 1 - t / LAND; return max(z, 0), .34 * k ** .8, -.42 * k ** .8, .30 * k
    if t > S.T_END - .62:
        q = t - (S.T_END - .62); g2, T = 30., .62; v = (z0 + g2 * T * T / 2) / T; z = v * q - g2 * q * q / 2; k = sm(q, 0, T); return max(z, 0), .34 * k, -.42 * k, .30 * k
    q = t - LAND; T1, T2 = .17, .09
    if q < T1: return g / 2 * q * (T1 - q), .05 * math.sin(math.pi * q / T1), -.035 * math.sin(math.pi * q / T1), 0
    q -= T1
    if q < T2: return g / 2 * q * (T2 - q), 0, .015 * math.sin(math.pi * q / T2), 0
    return 0, 0, 0, 0


class Desk:
    def __init__(self, data, w=1080, samples=48):
        self.data = data; self.film = json.load(open(os.path.join(data, 'film.json'))); bpy.ops.wm.read_factory_settings(use_empty=True); s = self.s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.adaptive_min_samples = 12; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 4; c.transparent_max_bounces = 8; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 3; c.sample_clamp_direct = 12
        r = s.render; r.resolution_x, r.resolution_y = w, w * 16 // 9; r.image_settings.file_format = 'PNG'; r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .4; s.view_settings.view_transform = 'Khronos PBR Neutral'; s.render.fps = 30; s.view_settings.exposure = .35
        self.room(); self.scope(); self.box(); self.cables(); self.guitar()
        k = bpy.data.cameras.new('eye'); self.cam = link(bpy.data.objects.new('eye', k)); s.camera = self.cam; k.sensor_fit = 'HORIZONTAL'; k.sensor_width = 36; k.dof.use_dof = True; k.dof.aperture_fstop = .62; k.clip_end = 200; k.clip_start = .05

    def room(self):
        w = bpy.data.worlds.new('w'); self.s.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = lin('#b9cbe6'); b.inputs[1].default_value = .16
        block('desk', (18, 13.4, .5), .06, wood('oak', '#5a3418', '#bd8046'), None, (0, -1.4, -.25)); wall = mat('wall', '#8f9c96', .85, bump=(9, .25)); y = 6.4
        for at, size in (((-6.9, y, 4), (3.8, .3, 14)), ((4.6, y, 4), (12.2, .3, 14)), ((-3.25, y, -1.9), (3.6, .3, 6.0)), ((-3.25, y, 9.6), (3.6, .3, 4.0))): block('wall', size, .01, wall, None, at)
        fr = mat('frame', '#e9e2d2', .45, coat=.2)
        for x in (-4.95, -3.25, -1.55): block('bar', (.20, .22, 6.7), .03, fr, None, (x, y - .05, 4.35))
        for z in (1.15, 4.35, 7.55): block('bar', (3.5, .15, .16), .03, fr, None, (-3.25, y - .05, z))
        block('sill', (4.1, .9, .16), .04, fr, None, (-3.25, y - .35, 1.02)); m = bpy.data.materials.new('sky'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N, L = t.nodes.new, t.links.new; e, o, n, r, g, mp = N('ShaderNodeEmission'), N('ShaderNodeOutputMaterial'), N('ShaderNodeTexNoise'), N('ShaderNodeValToRGB'), N('ShaderNodeTexCoord'), N('ShaderNodeSeparateXYZ')
        L(g.outputs['Object'], n.inputs['Vector']); L(g.outputs['Object'], mp.inputs[0]); n.inputs['Scale'].default_value = .55; n.inputs['Detail'].default_value = 3; a = N('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; L(mp.outputs[2], a.inputs[0]); a.inputs[1].default_value = .16; L(n.outputs[0], a.inputs[2]); q = r.color_ramp; q.elements[0].position = .0; q.elements[0].color = lin('#3f5a3a'); q.elements[1].position = 1.; q.elements[1].color = lin('#d7ecff'); k = q.elements.new(.34); k.color = lin('#8fae7a'); k = q.elements.new(.52); k.color = lin('#ffe9c4'); L(a.outputs[0], r.inputs[0]); L(r.outputs[0], e.inputs[0]); L(e.outputs[0], o.inputs[0]); self.sky = e.inputs[1]
        me = bpy.data.meshes.new('sky'); fill(me, [(-9, 0, -5), (9, 0, -5), (9, 0, 8), (-9, 0, 8)], [[(0, 1, 2, 3)]]); o = obj('sky', me, m); o.location = (-3.4, 12, 3); o.visible_shadow = False
        def area(name, at, to, size, power, col): l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = lin(col)[:3]; o = link(bpy.data.objects.new(name, l)); o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return l
        area('window', (-3.25, 6.1, 4.4), (0, 0, .4), (3.1, 6), 520, '#dfeaff'); area('left', (-8.5, -2.6, 5.6), (0, 0, .8), (4, 4), 430, '#fff0dc'); area('back', (6.5, -6.5, 4.5), (0, 0, 1.2), (6, 5), 90, '#ffd9b8')
        l = bpy.data.lights.new('sun', 'SUN'); l.angle = math.radians(1.6); l.color = lin('#ffd9a0')[:3]; self.sun = l; o = link(bpy.data.objects.new('sun', l)); o.rotation_euler = Vector((1.0, -.62, -.92)).to_track_quat('-Z', 'Y').to_euler()
        # a slatted shade outside the left edge of the picture lays bars of sun over the desk
        sh = mat('shade', '#30302c', .8)
        for i in range(9): q = block('slat', (.05, 9, .34), .01, sh, None, (-7.2, 3.6, 3.2 + i * .78)); q.visible_camera = q.visible_glossy = False
        pot = mat('pot', '#c7663f', .8, bump=(20, .3)); lathe('pot', [(.34, 0), (.46, .72), (.50, .72), (.50, .86), (.42, .86), (.40, .7), (.001, .7)], pot, None, (-3.95, 6.0, 1.1)); leaf = mat('leaf', '#3f7d3c', .45, coat=.3); r = np.random.RandomState(2)
        for i in range(26):
            a, u = r.uniform(0, TAU), r.uniform(.5, 1.25); o = lathe('leaf', [(max(.001, .17 * math.sin(q)), -.5 * math.cos(q)) for q in np.linspace(0, math.pi, 10)], leaf, None, (-3.95 + .32 * math.cos(a), 6.0 + .2 * math.sin(a), 2.0 + u * .55), 16); o.scale = (1, .14, 1.0 + .3 * u); o.rotation_euler = (r.uniform(-.5, .5), .9 * math.cos(a), a)

    def scope(self):
        E = self.sc = empty('scope', None, (0, FRONT, 0)); body = mat('enamel', '#d9cdb2', .42, coat=.25, bump=(60, .16)); face = mat('face', '#2b2e2f', .5, bump=(90, .12)); dark = mat('dark', '#0c0d0d', .5); steel = mat('steel', '#c9c6be', .25, 1.); cream = mat('print', '#f3ead6', .5); X, Z = 3.12, 3.30
        block('body', (X, 3.6, Z), .16, body, E, (0, 1.80, Z / 2 + .16)); block('front', (X - .22, .10, Z - .22), .07, face, E, (0, -.02, Z / 2 + .16))
        # the hood round the glass: a rounded frame swept from a profile
        n = 96; a = np.arange(n) * TAU / n; sq = lambda hx, hy, p=.16: np.stack([hx * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** p, hy * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** p], -1); rows = []
        for gx, y in ((.21, -.05), (.21, -.30), (.17, -.345), (.10, -.345), (.06, -.31), (.0, -.10)): q = sq(GW / 2 + gx, GH / 2 + gx); rows.append(np.stack([q[:, 0], np.full(n, y), q[:, 1] + GZ + .16], -1))
        me = bpy.data.meshes.new('hood'); fill(me, np.concatenate(rows), [grid(len(rows), n)[:, ::-1]], 40); obj('hood', me, mat('hood', '#191b1c', .38, coat=.3), E)
        # the glass: slightly domed, the picture shines from just under it
        nx, ny = 40, 36; u, v = np.meshgrid(np.linspace(-1, 1, nx), np.linspace(-1, 1, ny)); y = -.10 - .10 * (1 - .5 * (u * u + v * v)); P = np.stack([u * GW / 2 * 1.03, y, v * GH / 2 * 1.03 + GZ + .16], -1).reshape(-1, 3); me = bpy.data.meshes.new('glass'); fill(me, P, [grid(ny, nx, False)], 180); uv = me.uv_layers.new(name='uv'); vi = np.zeros(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', vi); T = np.stack([u * 1.03 / 2 + .5, v * 1.03 / 2 + .5], -1).reshape(-1, 2); uv.data.foreach_set('uv', T[vi].astype('f4').ravel())
        m = bpy.data.materials.new('glass'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; I = b.inputs; I['Base Color'].default_value = (.004, .012, .012, 1); I['Roughness'].default_value = .12; I['Coat Weight'].default_value = .35; I['Coat Roughness'].default_value = .03; I['Specular IOR Level'].default_value = .35; self.tex = t.nodes.new('ShaderNodeTexImage'); self.tex.extension = 'EXTEND'; self.tex.interpolation = 'Cubic'; t.links.new(self.tex.outputs[0], I['Emission Color']); I['Emission Strength'].default_value = 1.55; obj('glass', me, m, E)
        # below the glass: four knobs, a switch, two sockets; on top a handle; feet
        kn = mat('knob', '#111213', .35, coat=.4)
        for i, x in enumerate((-1.18, -.72, .72, 1.18)): q = empty('k', E, (x, -.07, .47)); lathe('ring', [(.19, 0), (.19, .015), (.001, .015)], steel, q, axis='y', n=48); lathe('kn', [(.155, .01), (.15, .20), (.13, .225), (.001, .225)], kn, q, axis='y', n=96, knurl=(24, .014, .01, .2)); z = block('mark', (.022, .012, .11), .004, cream, q, (0, -.23, .07)); q.rotation_euler = (0, (-.7, .5, 1.1, -.2)[i], 0)
        for x, c in ((-.22, '#ffb02e'), (.22, '#19d8c0')): lathe('sock', [(.13, 0), (.13, .06), (.085, .06), (.085, .16), (.055, .16), (.055, .05), (.001, .05)], steel, E, (x, -.07, .45), axis='y', n=48); lathe('dot', [(.165, 0), (.165, .02), (.13, .02)], mat('dot', c, .4), E, (x, -.07, .45), axis='y', n=48)
        for x in (-1, 1): lathe('foot', [(.16, 0), (.18, .18), (.001, .18)], dark, E, (x * 1.25, .35, 0)); lathe('foot', [(.16, 0), (.18, .18), (.001, .18)], dark, E, (x * 1.25, 3.2, 0)); block('ear', (.16, .34, .34), .05, steel, E, (x * 1.12, 1.0, Z + .26))
        h = tube('handle', mat('leather', '#3a2418', .6, bump=(30, .5)), .115, E); path(h, [(-1.12, 1.0, Z + .34), (-.95, 1.0, Z + .62), (0, 1.0, Z + .70), (.95, 1.0, Z + .62), (1.12, 1.0, Z + .34)]); self.sockL, self.sockR = Vector((-.22, FRONT - .10, .45)), Vector((.22, FRONT - .10, .45))

    def box(self):
        R = self.red = empty('box', None, PED); paint = mat('red', '#c8261a', .30, coat=.75, bump=(140, .10)); alu = mat('alu', '#dcdad4', .22, 1.); black = mat('blk', '#101112', .34, coat=.35); cream = mat('ink', '#fff1d8', .45); X, Y, Zb, sl = 1.86, 2.05, .80, .30; block('case', (X, Y, Zb), .10, paint, R, (0, 0, Zb / 2 + .05), sl); block('plate', (X - .1, Y - .1, .05), .02, black, R, (0, 0, .035)); tilt = math.atan2(sl, Y)
        T = self.top = empty('top', R, (0, 0, Zb + .05 - sl / 2)); T.rotation_euler = (tilt, 0, 0)                                          # everything on the lid stands on its slope
        for x in (-1, 1):
            for y in (-1, 1): lathe('screw', [(.055, -.01), (.055, .015), (.04, .025), (.001, .025)], alu, T, (x * (X / 2 - .14), y * (Y / 2 - .14), 0), 32)
        K = (-.20, .20); r0 = .46
        for d, lab in ((1, '1'), (10, '10'), (100, '100'), (1000, '1000')): a = self.turn(d); words(lab, .125, cream, T, (K[0] + (r0 + .16) * math.sin(a), K[1] + (r0 + .15) * math.cos(a), .004))
        for i in range(31): a = math.radians(-150 + 10 * i); big = abs(((i * 10 - 150) + 150) / 75 % 1) < .01; q = block('tick', (.012 if not big else .02, .055 if not big else .08, .006), .001, cream, T, (K[0] + (r0 + .055) * math.sin(a), K[1] + (r0 + .055) * math.cos(a), .002)); q.rotation_euler = (0, 0, -a)
        self.k = empty('big', T, (K[0], K[1], 0)); lathe('skirt', [(r0, .01), (r0, .05), (r0 - .05, .075), (.40, .085), (.40, .10)], alu, self.k, n=128); lathe('grip', [(.41, .08), (.40, .40), (.375, .44), (.33, .45), (.001, .45)], black, self.k, n=240, knurl=(40, .018, .07, .41)); lathe('cap', [(.30, .445), (.30, .462), (.28, .47), (.001, .47)], alu, self.k, n=96); block('point', (.045, .21, .02), .006, cream, self.k, (0, .285, .468)); block('side', (.045, .02, .30), .004, cream, self.k, (0, .403, .25)); block('skirtmark', (.03, .085, .02), .004, black, self.k, (0, .425, .078))
        self.c = empty('small', T, (.67, .60, 0)); lathe('skirt2', [(.17, .0), (.17, .03), (.15, .04), (.001, .04)], alu, self.c, n=64); lathe('grip2', [(.145, .03), (.135, .24), (.12, .26), (.001, .26)], black, self.c, n=120, knurl=(20, .012, .03, .24)); block('p2', (.028, .11, .012), .003, cream, self.c, (0, .07, .262)); words('COPIES', .105, cream, T, (.67, .345, .004)); words('HOW LATE?', .19, cream, T, (K[0], -.555, .004)); words('ms', .11, cream, T, (K[0], K[1] - r0 - .10, .004))
        self.lamps = []
        for x, col, lab in ((-.62, '#ffa51f', 'GUITAR'), (.30, '#12e6c8', 'COPY')): lathe('bezel', [(.105, 0), (.105, .035), (.08, .045), (.075, .02), (.001, .02)], alu, T, (x, -.80, 0), 48); m = mat('lamp' + lab, col, .12, coat=1., emit=.3); lathe('jewel', [(.075, .02), (.07, .055), (.045, .085), (.001, .095)], m, T, (x, -.80, 0), 40, angle=60); self.lamps.append(m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']); words(lab, .13, cream, T, (x + .14, -.80, .004), align='LEFT')
        for x in (-1, 1): q = lathe('jack', [(.15, 0), (.15, .05), (.10, .05), (.10, .10), (.001, .10)], alu, R, (x * X / 2, .45, .42), 48, 'x'); q.scale = (x, 1, 1)
        self.jin, self.jout = Vector((-X / 2, .45, .42)), Vector((X / 2, .45, .42)); self.plugs = []
        for x, c in ((-1, '#ffb02e'), (1, '#19d8c0')): q = lathe('plug', [(.085, .08), (.12, .10), (.12, .42), (.10, .46), (.062, .47), (.055, .62), (.001, .62)], alu, R, (x * X / 2, .45, .42), 48, 'x'); q.scale = (x, 1, 1); q = lathe('band', [(.124, .20), (.124, .28)], mat('band', c, .4), R, (x * X / 2, .45, .42), 48, 'x'); q.scale = (x, 1, 1)

    def cables(self):
        self.gold, self.teal = tube('gold', mat('goldc', '#e79a1c', .5, coat=.2, bump=(120, .4)), .058), tube('teal', mat('tealc', '#0fae9d', .5, coat=.2, bump=(120, .4)), .058); alu = mat('alu2', '#dcdad4', .22, 1.); lathe('plugS', [(.085, .02), (.115, .05), (.115, .33), (.09, .37), (.06, .38), (.055, .5), (.001, .5)], alu, None, self.sockR, 48, 'y'); g = tube('goldS', self.gold.data.materials[0], .058); lathe('plugG', [(.085, .02), (.115, .05), (.115, .33), (.09, .37), (.06, .38), (.055, .5), (.001, .5)], alu, None, self.sockL, 48, 'y'); a = self.sockL
        path(g, [a + Vector((0, -.45, 0)), a + Vector((-.10, -.66, -.22)), Vector((-.85, .38, .06)), Vector((-1.75, .50, .06)), Vector((-2.5, 1.3, .06)), Vector((-3.4, 2.4, .06)), Vector((-4.5, 2.6, .06))])
        m = mat('pick', '#ffb02e', .25, coat=.6); n = 60; a_ = np.arange(n) * TAU / n; rr = .20 * (1 + .16 * np.cos(3 * a_ + math.pi / 2 * 0)); me = bpy.data.meshes.new('pick'); fill(me, np.concatenate([np.stack([rr * np.cos(a_), rr * np.sin(a_), np.full(n, z)], -1) for z in (.0, .022)]), [grid(2, n), np.arange(n)[::-1][None], (np.arange(n) + n)[None]], 40); o = obj('pick', me, m); o.location = (1.62, -1.75, .004); o.rotation_euler = (0, 0, .5)

    def guitar(self):
        """A guitar of no make, leaning on the wall behind, out of focus: where the sound comes from."""
        G = empty('guitar', None, (2.75, 5.0, 2.05)); G.rotation_euler = (math.radians(-13), math.radians(-7), math.radians(8)); G.scale = (1.22,) * 3; pts = [(0, -1.55), (.75, -1.5), (1.28, -1.02), (1.22, -.35), (.86, .1), (.98, .62), (1.02, 1.12), (.66, 1.22), (.36, .84), (0, .78), (-.36, .84), (-.78, 1.42), (-1.16, 1.22), (-1.0, .55), (-.84, .08), (-1.16, -.42), (-1.25, -1.05), (-.75, -1.5)]
        c = bpy.data.curves.new('gb', 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = .16; c.bevel_depth = .06; c.bevel_resolution = 4; s = c.splines.new('BEZIER'); s.use_cyclic_u = True; s.bezier_points.add(len(pts) - 1)
        for b, p in zip(s.bezier_points, pts): b.co = (*p, 0); b.handle_left_type = b.handle_right_type = 'AUTO'
        o = link(bpy.data.objects.new('gb', c), G); o.rotation_euler = (math.pi / 2, 0, 0); c.materials.append(mat('gpaint', '#1f7f86', .22, coat=.9)); neck = mat('neck', '#c98f4e', .4, coat=.3); fing = mat('finger', '#3a1f12', .5); cr = mat('chrome', '#e8e8e8', .12, 1.); cream = mat('gcream', '#efe5cc', .4, coat=.3)
        block('neck', (.40, .18, 4.6), .05, neck, G, (0, -.20, 3.0)); block('fb', (.38, .06, 4.7), .01, fing, G, (0, -.31, 2.95)); block('head', (.62, .16, 1.0), .08, neck, G, (.05, -.16, 5.7)); block('bridge', (.72, .12, .26), .03, cr, G, (0, -.28, -.75))
        for z in (-.30, .28): block('pu', (.72, .12, .26), .05, cream, G, (0, -.27, z))
        for i in range(6): lathe('string', [(.008, -.75), (.008, 5.3)], cr, G, (-.15 + .06 * i, -.37, 0), 6)
        for i in range(17): block('fret', (.38, .02, .02), .004, cr, G, (0, -.345, 1.0 + 4.3 * (1 - 2 ** (-i / 12)) * 1.45))

    @staticmethod
    def turn(ms): return math.radians(-150 + 75 * (math.log10(max(ms, .1)) + 1))

    def set(self, t, blur=True):
        """Everything as it is at film time t (keys either side of it, so that fast things blur)."""
        i = min(int(t * 30 + 1e-6), self.film['n'] - 1); img = bpy.data.images.load(os.path.join(self.data, 'glass', '%05d.png' % (i + 1))); old = self.tex.image; self.tex.image = img
        if old: bpy.data.images.remove(old)
        for inp, k in zip(self.lamps, ('gold', 'teal')): inp.default_value = .25 + 9 * self.film[k][i]
        open_ = sm(t, S.T_BAND - .03, S.T_BAND + .75) * (1 - sm(t, S.T_END - 2.2, S.T_END - .6)); self.sun.energy = 1.2 + 6.5 * open_; self.sky.default_value = 1.5 + 1.0 * open_
        for f, q in ((0, t - 1 / 60), (1, t + 1 / 60)):
            q = min(max(q, 0), S.T_END - 1e-4); z, rx, ry, rz = box_pose(q); R = self.red; R.location = PED + Vector((.10 * z, -.05 * z, z)); R.rotation_euler = (rx, ry, rz); a = self.turn(float(S.knob(q))); self.k.rotation_euler = (0, 0, -a); n = max(0., min(13., (q - S.T_HALL) / S.BEAT + 1)) if q > S.T_HALL - S.BEAT else 0.
            n = 13 * sm(q, S.HOOK[2] - .1, S.HOOK[2] + .25) * (1 - sm(q, 2.6, 3.3)) if q < 5 else n * (1 - sm(q, S.T_BAND + 1, S.T_BAND + 2)); self.c.rotation_euler = (0, 0, math.radians(150 - 300 * n / 13)); p, l, lens = eye(q); self.cam.location = p; self.cam.rotation_euler = (Vector(l) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
            for o in (R, self.cam): o.keyframe_insert('location', frame=f * 2)
            for o in (R, self.k, self.c, self.cam): o.keyframe_insert('rotation_euler', frame=f * 2)
        for ac in bpy.data.actions:
            for fc in (ac.fcurves if hasattr(ac, 'fcurves') else [c for l in ac.layers for s in l.strips for b in s.channelbags for c in b.fcurves]):
                for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        self.s.frame_set(1); self.cam.data.lens = lens; self.cam.data.dof.focus_distance = max(1.2, (Vector((0, FRONT - .1, 1.6)) - Vector(p)).length - 1.0 * (1 - sm(t, 23, 25.5) * (1 - sm(t, S.T_BAND, S.T_BAND + .7))))
        z, rx, ry, rz = box_pose(t); M = Matrix.Translation(PED + Vector((.10 * z, -.05 * z, z))) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X'); a, a2 = M @ (self.jin + Vector((-.58, 0, 0))), M @ (self.jin + Vector((-.95, .02, -.06))); lift = .5 * z; b, b2 = M @ (self.jout + Vector((.58, 0, 0))), M @ (self.jout + Vector((.92, .06, -.05)))
        path(self.gold, [a, a2, Vector((-2.35, -.75, .06 + lift * .9)), Vector((-2.75, -1.6, .06 + lift * .3)), Vector((-3.6, -2.2, .06)), Vector((-5.5, -2.0, .06))]); c = self.sockR + Vector((0, -.45, 0)); path(self.teal, [b, b2, Vector((2.35, -.22, .06 + lift)), Vector((2.15, .42, .06 + .4 * lift)), Vector((1.15, .60, .06 + .2 * lift)), c + Vector((.10, -.16, -.18)), c])

    def render(self, t, out): self.set(t); self.s.cycles.seed = int(t * 30); self.s.render.filepath = out; bpy.ops.render.render(write_still=True)


def main():
    a = sys.argv[1:]; opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d; out = a[0]; os.makedirs(out, exist_ok=True); D = Desk(opt('--data'), int(opt('--w', 1080)), int(opt('--samples', 48)))
    for i in ([round(float(x) * 30) for x in opt('--at').split(',')] if '--at' in a else [int(x) for x in opt('--pictures').split(',')]): D.render((i + .5) / 30, os.path.abspath(os.path.join(out, '%05d.png' % i)))


if __name__ == '__main__': main()
