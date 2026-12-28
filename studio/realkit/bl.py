"""Blender side of the photographed formats (`mirrorshape`, `shadowplay`): materials, light and places. Run by Blender's Python
(bpy 4.x): python bl.py JOB.json. Everything is made here from primitives and procedural textures; the light around it is one of the
small CC0 sky pictures that ship inside Blender. Length unit: about 4 cm."""
import json, math, os, random, sys, time
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tex


def srgb(h):
    h = h.lstrip('#'); c = [int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1.0,)


# ------------------------------------------------------------------ materials
class Mat:
    """A material and a short way to wire it: m('ShaderNodeX', input=value-or-socket)."""
    def __init__(self, name):
        self.m = bpy.data.materials.new(name); self.m.use_nodes = True; self.t = self.m.node_tree
        self.b = self.t.nodes['Principled BSDF']; self.out = self.t.nodes['Material Output']

    def __call__(self, kind, _set=None, **inp):
        n = self.t.nodes.new(kind)
        for k, v in (_set or {}).items(): setattr(n, k, v)
        self.put(n, inp); return n

    def put(self, n, inp):
        for k, v in inp.items():
            k = k.replace('_', ' '); s = n.inputs[int(k[1:])] if k[0] == 'i' and k[1:].isdigit() else n.inputs[k]
            if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, s)
            else: s.default_value = v

    def set(self, **inp): self.put(self.b, inp); return self

    def coords(self, scale=(1, 1, 1), kind='Object', rot=(0, 0, 0), shift=True):
        c = self('ShaderNodeTexCoord').outputs[kind]
        if shift:      # every object its own piece of the grain
            r = self('ShaderNodeObjectInfo').outputs['Random']; v = self('ShaderNodeCombineXYZ', X=self.math('MULTIPLY', r, 37.0), Y=self.math('MULTIPLY', r, 91.0), Z=self.math('MULTIPLY', r, 53.0)).outputs[0]
            c = self('ShaderNodeVectorMath', dict(operation='ADD'), i0=c, i1=v).outputs[0]
        return self('ShaderNodeMapping', Vector=c, Scale=scale, Rotation=rot).outputs[0]

    def math(self, op, a, b=0.0, c=None):
        n = self('ShaderNodeMath', dict(operation=op), i0=a, i1=b)
        if c is not None: self.put(n, {'i2': c})
        return n.outputs[0]

    def noise(self, vec, scale, detail=5, rough=.55, dist=0.0): return self('ShaderNodeTexNoise', Vector=vec, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist).outputs['Fac']

    def ramp(self, fac, *stops):
        n = self('ShaderNodeValToRGB', Fac=fac); e = n.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = srgb(c) if isinstance(c, str) else (c, c, c, 1)
        return n.outputs['Color']

    def mix(self, fac, a, b, how='MIX'):
        n = self('ShaderNodeMix', dict(data_type='RGBA', blend_type=how)); self.put(n, {'i0': fac, 'i6': a, 'i7': b}); return n.outputs[2]

    def bump(self, height, strength=.2, dist=.02, normal=None):
        n = self('ShaderNodeBump', Height=height, Strength=strength, Distance=dist)
        if normal is not None: self.put(n, {'Normal': normal})
        return n.outputs[0]


RNG = [np.random.default_rng(5)]; PICS = {}


def picture(key, make, rough, spread=.2, bump=.3, dist=.01, size=6.0, vary=0.0, coat=0.0, metallic=0.0):
    """A material from a drawn surface (tex.py): `size` = how many units one picture covers along its width (read by lay())."""
    if key in PICS: return PICS[key]
    col, h = make(); m = Mat(str(key)); im = []
    for n, a in (('c', col), ('h', np.repeat(h[..., None], 3, -1))):
        i = bpy.data.images.new(str(key) + n, a.shape[1], a.shape[0]); i.colorspace_settings.name = 'sRGB' if n == 'c' else 'Non-Color'
        i.pixels.foreach_set(np.concatenate([a, np.ones(a.shape[:2] + (1,), a.dtype)], -1)[::-1].astype(np.float32).ravel()); i.pack(); x = m('ShaderNodeTexImage'); x.image = i; im.append(x.outputs[0])
    base = im[0]
    if vary: base = m('ShaderNodeHueSaturation', Color=base, Value=m.math('ADD', m.math('MULTIPLY', m('ShaderNodeObjectInfo').outputs['Random'], vary), 1 - vary / 2)).outputs[0]
    m.set(Base_Color=base, Roughness=m.math('SUBTRACT', rough + spread / 2, m.math('MULTIPLY', im[1], spread)), Normal=m.bump(im[1], bump, dist), Coat_Weight=coat, Coat_Roughness=.2, Metallic=metallic)
    m.span = (size, size * col.shape[0] / col.shape[1]); m.im = im; PICS[key] = m; return m


def wood(tone='oak', gloss=.42, size=11.0): return picture(('wood', tone), lambda: tex.wood(tone, RNG[0]), gloss, .25, .35, .012, size, vary=.26)
def marble(): return picture('marble', lambda: tex.marble(RNG[0]), .16, .0, .0, .01, 15.0, coat=.3)
def linen(col='#e6dccb'): return picture(('linen', col), lambda: tex.linen(RNG[0], col), .93, .1, .8, .03, 9.0)
def plaster(col='#e9e2d6', size=14.0, rough=1.0): return picture(('plaster', col), lambda: tex.plaster(RNG[0], col, rough=rough), .9, .1, .7, .12, size)
def tile(col='#b9633f'): return picture(('tile', col), lambda: tex.tile(RNG[0], col), .62, .35, .5, .04, 5.0, vary=.22)


def lay(ob, mat=None, along='X', rnd=random):
    """Lay the pictures on a thing: each face gets the two axes it lies in, the grain along `along`, from a random corner."""
    me = ob.data; mats = [mt for mt in PICS.values() if mt.m in list(me.materials)]; span = (mat or (mats[0] if mats else None)); span = getattr(span, 'span', (6.0, 6.0))
    n = len(me.polygons); N = np.empty(n * 3, np.float32); me.polygons.foreach_get('normal', N); N = np.abs(N.reshape(-1, 3)); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
    L = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', L); ls = np.empty(n, np.int32); lt = np.empty(n, np.int32); me.polygons.foreach_get('loop_start', ls); me.polygons.foreach_get('loop_total', lt)
    ax = 'XYZ'.index(along); oth = [k for k in range(3) if k != ax]; dom = np.repeat(N.argmax(1), lt); P = V[L]
    u = np.where(dom == ax, P[:, oth[0]], P[:, ax]); v = np.where(dom == oth[0], P[:, oth[1]], P[:, oth[0]]); v = np.where(dom == ax, P[:, oth[1]], v)
    uv = np.stack([u / span[0] + rnd.random(), v / span[1] + rnd.random()], -1).astype(np.float32); (me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')).data.foreach_set('uv', uv.ravel()); return ob


def paint(col, rough=.32, coat=.35, worn=0.0, under='beech', brush=.05):
    """Lacquer on wood: barely uneven, a soft clear coat, optionally rubbed through on the edges."""
    m = Mat('paint'); v = m.coords((1, 1, 1)); n = m.noise(v, 2.2, 5, .6); c = srgb(col)
    base = m.mix(m.ramp(n, (.3, 0.0), (.75, .22)), c, tuple(x * .72 for x in c[:3]) + (1,))
    if worn:
        g = m('ShaderNodeNewGeometry').outputs['Pointiness']; e = m.math('MULTIPLY', m.ramp(g, (.52, 0.0), (.58, 1.0)), m.ramp(m.noise(v, 9, 6, .7), (.42, 0.0), (.6, worn)))
        base = m.mix(e, base, srgb(tex.WOODS[under][1]))
    m.set(Base_Color=base, Roughness=m.math('ADD', m.math('MULTIPLY', n, .15), rough - .07), Coat_Weight=coat, Coat_Roughness=.12, Normal=m.bump(m.noise(v, 14, 4, .6), brush, .03)); return m


def porcelain(col='#f4f0ea', rough=.12): m = Mat('porcelain'); m.set(Base_Color=srgb(col), Roughness=rough, Subsurface_Weight=.12, Subsurface_Radius=(.3, .2, .15), Subsurface_Scale=.2, Coat_Weight=.6, Coat_Roughness=.05, Normal=m.bump(m.noise(m.coords(), 3, 2), .03, .05)); return m


def brass(col='#c99a4b', rough=.28, brushed=(1, 40, 1)):
    m = Mat('brass'); f = m.noise(m.coords(brushed), 3, 4, .7); p = m.noise(m.coords(), 1.6, 5, .6)
    m.set(Base_Color=m.mix(m.ramp(p, (.35, 0.0), (.75, .6)), srgb(col), srgb('#8c6430')), Metallic=1.0, Roughness=m.math('ADD', m.math('MULTIPLY', f, .22), rough - .1), Normal=m.bump(f, .06, .01)); return m


def metal(col='#1c1c1e', rough=.45): m = Mat('metal'); m.set(Base_Color=srgb(col), Metallic=.6, Roughness=rough, Normal=m.bump(m.noise(m.coords(), 30, 3), .06, .01)); return m


def plain(col, rough=.6, **k): m = Mat('plain'); m.set(Base_Color=srgb(col), Roughness=rough, **k); return m


# ------------------------------------------------------------------ things
def mesh(name, V, F, mat=None, smooth=False, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F]); me.update()
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); ob.location = loc
    if mat: me.materials.append(mat.m if isinstance(mat, Mat) else mat)
    return ob


def box(size, loc, mat, bevel=.03, rot=(0, 0, 0), name='box', along='X', rnd=random):
    x, y, z = (a / 2 for a in size); V = [(i, j, k) for i in (-x, x) for j in (-y, y) for k in (-z, z)]
    ob = mesh(name, V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat, loc=loc); ob.rotation_euler = rot
    lay(ob, mat, along, rnd)
    if bevel: round_off(ob, bevel)
    return ob


def round_off(ob, w, seg=3, angle=35):
    b = ob.modifiers.new('bevel', 'BEVEL'); b.width = w; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(angle); b.harden_normals = False
    ob.data.polygons.foreach_set('use_smooth', [True] * len(ob.data.polygons)); wn = ob.modifiers.new('wn', 'WEIGHTED_NORMAL'); wn.keep_sharp = False


def boards(w, d, k, mat, z=0.0, y0=0.0, thick=.5, gap=.012, along='X', rnd=random):
    """A table top of k boards, their tops at height z."""
    s = d / k
    for j in range(k):
        y = y0 - d / 2 + (j + .5) * s
        if along == 'X': box((w, s - gap, thick), (rnd.uniform(-.2, .2), y, z - thick / 2 - rnd.uniform(0, .006)), mat, .018, rnd=rnd)
        else: box((s - gap, w, thick), (y - y0, y0 + rnd.uniform(-.2, .2), z - thick / 2 - rnd.uniform(0, .006)), mat, .018, along='Y', rnd=rnd)


def sky(name, strength, turn=0.0, blur=False):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes['Background']
    e = t.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(os.path.join(bpy.utils.system_resource('DATAFILES'), 'studiolights', 'world', name + '.exr'))
    c, mp = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = turn
    t.links.new(c.outputs['Generated'], mp.inputs[0]); t.links.new(mp.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength


def toward(d):
    """The direction light travels, for a sun at (compass angle, height angle) in degrees as seen from the table: 0 = behind the camera, 90 = its right."""
    a, h = (math.radians(x) for x in d); return Vector((-math.sin(a) * math.cos(h), math.cos(a) * math.cos(h), -math.sin(h)))


def sun(way, power, col='#fff0d8', soft=1.2):
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = power; l.color = srgb(col)[:3]; l.angle = math.radians(soft); o = bpy.data.objects.new('sun', l); bpy.context.collection.objects.link(o)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = way.to_track_quat('-Z', 'Y'); return o


def area(loc, target, size, power, col='#ffffff'):
    l = bpy.data.lights.new('area', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = srgb(col)[:3]; o = bpy.data.objects.new('area', l); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y'); o.visible_camera = False; return o


def in_front(ob, way, dist, at):
    """Put a flat thing (drawn in x, y) across the sunlight, `dist` before it reaches `at`."""
    ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = way.to_track_quat('-Z', 'Y'); ob.location = Vector(at) - way * dist; ob.visible_camera = False; ob.visible_glossy = False; ob.visible_diffuse = False; return ob


def window_shadow(way, at, pane=(4.2, 5.2), bar=.35, dist=26, rows=3, cols=2):
    """Window bars that fall across the table as shadow."""
    m = plain('#000000'); V, F = [], []
    def rect(x0, y0, x1, y1): k = len(V); V.extend([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)]); F.append((k, k + 1, k + 2, k + 3))
    w, h = cols * pane[0], rows * pane[1]
    for c in range(cols + 1): x = -w / 2 + c * pane[0]; rect(x - bar / 2, -h / 2, x + bar / 2, h / 2)
    for r in range(rows + 1): y = -h / 2 + r * pane[1]; rect(-w / 2, y - bar / 2, w / 2, y + bar / 2)
    for a in ((-60, -60, -w / 2, 60), (w / 2, -60, 60, 60), (-w / 2, h / 2, w / 2, 60), (-w / 2, -60, w / 2, -h / 2)): rect(*a)
    return in_front(mesh('window', V, F, m), way, dist, at)


def leaf_shadow(way, at, rnd, n=26, spread=(5, 6), size=(.5, 1.2), dist=16, clear=0.0):
    """Leaves on a few twigs outside the window: soft dapples on the table, kept off the middle by `clear`."""
    m = plain('#000000'); V, F = [], []
    for _ in range(n):
        x, y = rnd.gauss(0, spread[0] / 2), rnd.gauss(0, spread[1] / 2)
        if math.hypot(x, y) < clear: continue
        a, L = rnd.uniform(0, 6.283), rnd.uniform(*size); W = L * rnd.uniform(.28, .42); k = len(V); q = []
        for j in range(12):
            u = j / 12 * 6.283; px, py = L / 2 * math.cos(u), W / 2 * math.sin(u) * (1 - .35 * math.cos(u)); q.append((x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a), rnd.uniform(-.0, .0)))
        V += q; F.append(tuple(range(k, k + 12)))
    return in_front(mesh('leaves', V, F, m), way, dist, at)


# ------------------------------------------------------------------ camera and rendering
class Camera:
    def __init__(self, fstop=4.0):
        c = bpy.data.cameras.new('cam'); self.o = bpy.data.objects.new('cam', c); bpy.context.collection.objects.link(self.o); bpy.context.scene.camera = self.o; c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 36; c.clip_start = .1; c.clip_end = 2000
        c.dof.use_dof = True; c.dof.aperture_blades = 9; self.c = c; self.o.rotation_mode = 'QUATERNION'

    def look(self, eye, at, width, focus=None, blur=.02, shift=0.0):
        """`width`: how many units wide the picture is at `at`. `blur`: the lens opening's radius in units."""
        eye, at = Vector(eye), Vector(at); d = (at - eye).length; self.o.location = eye; self.o.rotation_quaternion = (at - eye).to_track_quat('-Z', 'Y')
        self.c.lens = 36 * d / width; self.c.dof.focus_distance = (Vector(focus) - eye).dot((at - eye).normalized()) if focus is not None else d
        self.c.dof.aperture_fstop = self.c.lens * 1e-3 / (2 * blur); self.c.shift_y = shift


def start(res=(1080, 1920), samples=48, exposure=0.0, look='AgX - Medium High Contrast', view='AgX'):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'
    c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.adaptive_min_samples = min(16, samples); c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'FAST'
    c.max_bounces = 6; c.diffuse_bounces = 3; c.glossy_bounces = 4; c.transmission_bounces = 4; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4.0; c.blur_glossy = 1.0; c.seed = 7
    s.render.resolution_x, s.render.resolution_y = res; s.render.resolution_percentage = 100; s.render.use_persistent_data = True; s.view_settings.view_transform = view; s.view_settings.look = look; s.view_settings.exposure = exposure
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGB'; s.render.image_settings.compression = 15; s.render.threads_mode = 'AUTO'; return s


def shoot(path, border=None, samples=None):
    s = bpy.context.scene; r = s.render; r.use_border = r.use_crop_to_border = border is not None
    if border: r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = border
    if samples: s.cycles.samples = samples
    r.filepath = path; t = time.time(); so = os.dup(1); null = os.open(os.devnull, os.O_WRONLY); os.dup2(null, 1)
    try: bpy.ops.render.render(write_still=True)
    finally: os.dup2(so, 1); os.close(null); os.close(so)
    return time.time() - t
