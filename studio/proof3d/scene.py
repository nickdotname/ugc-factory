"""The toy world of topic `wheels` in Blender (bpy, Cycles on the processor): a wooden cart on four thick wheels, a goldfish in a bowl, a road
cut open like a cake. Every mesh that changes is built again for every picture from wheels.py, so any picture can be drawn on its own.

    python studio/proof3d/scene.py OUT_DIR --pictures 0,1,2 | --at 0.5,7.2 (seconds) [--w 1080] [--samples 48]"""
import json, math, os, sys
import warnings; warnings.filterwarnings('ignore', category=DeprecationWarning)
import bpy, numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import wheels as W
FONTS = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'fonts'); TAU = 2 * math.pi
ease = lambda *a: float(W.ease(*a))
# Blender is z up: film (x, y, depth) -> (x, -depth towards the eye.., y). Front of everything is y negative.
ROAD_Z, WHEEL_Y, WHEEL_W, BOWL_R, BOWL_Z = 1.78, 1.30, .62, 1.62, 2.28


def lin(h): h = h.lstrip('#'); return tuple((lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.,)


C = dict(sky='#3f7bff', sky2='#8fc4ff', top='#fff1d6', a='#ff5d8f', b='#7a2cf0', c='#ffb02e', wheel='#ffd21f', tip='#ff2f3d', cream='#fff3dc', cart='#13b8a6', cart2='#0d8f86', fish='#ff7a1a', water='#33d6ff', word='#ffffff', ink='#1b1464')


def mat(name, col, rough=.28, coat=.6, sss=0., emit=0., metal=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; c = lin(col); b.inputs['Base Color'].default_value = c; b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .06; b.inputs['Metallic'].default_value = metal
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (.5, .2, .1); b.inputs['Subsurface Scale'].default_value = .25
    if emit: b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = emit
    return m


def two_tone(name, col, col2, edge, wide=.012, **kw):
    """col inside the circle of radius `edge` round the object's own y axis, col2 outside it: what sticks out of the round wheel."""
    m = mat(name, col, **kw); t = m.node_tree; N = t.nodes.new; b = t.nodes['Principled BSDF']; g = N('ShaderNodeTexCoord'); s = N('ShaderNodeSeparateXYZ'); t.links.new(g.outputs['Object'], s.inputs[0])
    c = N('ShaderNodeCombineXYZ'); t.links.new(s.outputs[0], c.inputs[0]); t.links.new(s.outputs[2], c.inputs[1]); l = N('ShaderNodeVectorMath'); l.operation = 'LENGTH'; t.links.new(c.outputs[0], l.inputs[0])
    r = N('ShaderNodeMapRange'); r.inputs['From Min'].default_value = edge; r.inputs['From Max'].default_value = edge + wide; t.links.new(l.outputs['Value'], r.inputs[0])
    x = N('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = lin(col); x.inputs[7].default_value = lin(col2); t.links.new(r.outputs[0], x.inputs[0]); t.links.new(x.outputs[2], b.inputs['Base Color']); return m


def painted(name, col, col2, key):
    """col, and col2 where the mesh's own number `key` is 1."""
    m = mat(name, col, .3, .5); t = m.node_tree; N = t.nodes.new; g = N('ShaderNodeAttribute'); g.attribute_name = key; x = N('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = lin(col); x.inputs[7].default_value = lin(col2)
    r = N('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .46; r.inputs['From Max'].default_value = .54; t.links.new(g.outputs['Fac'], r.inputs[0]); t.links.new(r.outputs[0], x.inputs[0]); t.links.new(x.outputs[2], t.nodes['Principled BSDF'].inputs['Base Color']); return m


def clear(name, tint, ior, gloss=.03, edge=1.0, far=None):
    """Clean toy glass (far: the colour of its far wall, so what floats inside keeps its own): see-through and tinted, mirror-like towards its edge. No bent light, so no noise and the fish stays readable."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new; o = N('ShaderNodeOutputMaterial'); mx = N('ShaderNodeMixShader'); tr = N('ShaderNodeBsdfTransparent'); gl = N('ShaderNodeBsdfGlossy'); f = N('ShaderNodeFresnel')
    f.inputs['IOR'].default_value = ior; gl.inputs['Roughness'].default_value = gloss; tr.inputs[0].default_value = lin(tint); k = N('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = edge; k.use_clamp = True
    t.links.new(f.outputs[0], k.inputs[0]); t.links.new(k.outputs[0], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(gl.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0])
    if far: g = N('ShaderNodeNewGeometry'); x = N('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = lin(tint); x.inputs[7].default_value = lin(far); t.links.new(g.outputs['Backfacing'], x.inputs[0]); t.links.new(x.outputs[2], tr.inputs[0])
    return m


def fill(me, v, f, angle=40, mats=None):
    """Puts points and faces into a mesh again."""
    me.clear_geometry(); v = np.asarray(v, 'f4'); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); q = [np.asarray(x, 'i4') for x in f if len(x)]
    n = sum(x.size for x in q); me.loops.add(n); me.loops.foreach_set('vertex_index', np.concatenate([x.ravel() for x in q])); tot = np.concatenate([np.full(len(x), x.shape[1]) for x in q]); me.polygons.add(len(tot))
    me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(tot)[:-1]]).astype('i4'))
    if mats is not None: me.polygons.foreach_set('material_index', np.asarray(mats, 'i4'))
    me.update(calc_edges=True); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(angle))


def grid(rows, cols, wrap=True, at=0):
    """Faces between neighbouring rings of points."""
    i, j = np.meshgrid(np.arange(rows - 1), np.arange(cols if wrap else cols - 1), indexing='ij'); a = i * cols + j; b = i * cols + (j + 1) % cols; return np.stack([a, b, b + cols, a + cols], -1).reshape(-1, 4) + at


def obj(name, me, m, parent=None):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = parent
    for x in (m if isinstance(m, (list, tuple)) else [m]): me.materials.append(x)
    return o


def lathe(name, prof, m, parent=None, n=72, axis='z', angle=35):
    """A turned solid: prof is [(radius, height)]."""
    a = np.arange(n) * TAU / n; v = np.concatenate([np.stack([r * np.cos(a), r * np.sin(a), np.full(n, h)], -1) for r, h in prof])
    if axis == 'y': v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], -1)
    me = bpy.data.meshes.new(name); k = len(prof) - 1; caps = [np.arange(n)[::-1][None]] * (prof[0][0] > .001) + [(np.arange(n) + k * n)[None]] * (prof[-1][0] > .001); fill(me, v, [grid(len(prof), n)] + caps, angle); return obj(name, me, m, parent)


def ball(name, r, m, parent=None, at=(0, 0, 0), sc=(1, 1, 1), seg=48):
    p = [(max(r * math.sin(a), 1e-4), -r * math.cos(a)) for a in np.linspace(0, math.pi, seg // 2)]; o = lathe(name, p, m, parent, seg, angle=180); o.location = at; o.scale = sc; return o


def block(name, size, r, m, parent=None, at=(0, 0, 0)):
    me = bpy.data.meshes.new(name); x, y, z = [s / 2 for s in size]; v = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]; fill(me, v, [[(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]]); o = obj(name, me, m, parent); o.location = at
    b = o.modifiers.new('b', 'BEVEL'); b.width = r; b.segments = 6; w = o.modifiers.new('n', 'WEIGHTED_NORMAL'); w.keep_sharp = False; return o


class Scene:
    def __init__(self, film, words, w=1080, samples=48):
        self.F, self.words = film, words; bpy.ops.wm.read_factory_settings(use_empty=True); s = self.s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = samples; s.cycles.use_adaptive_sampling = True; s.cycles.adaptive_threshold = .03
        s.cycles.use_denoising = True; s.cycles.denoiser = 'OPENIMAGEDENOISE'; s.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; s.cycles.max_bounces = 7; s.cycles.diffuse_bounces = 2; s.cycles.glossy_bounces = 3; s.cycles.transparent_max_bounces = 16; s.cycles.caustics_reflective = s.cycles.caustics_refractive = False; s.cycles.sample_clamp_indirect = 4
        s.render.resolution_x, s.render.resolution_y = w, w * 16 // 9; s.render.resolution_percentage = 100; s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.exposure = 0.; s.render.image_settings.file_format = 'PNG'; s.render.use_persistent_data = False
        M = self.M = {k: mat(k, C[k]) for k in ('a', 'b', 'c', 'top', 'cream', 'cart', 'cart2')}; M.update({'s' + k: mat('s' + k, C[k], .5, 0) for k in 'abc'}); M['road'] = painted('road', C['top'], C['tip'], 'dip'); M['fish'] = mat('fish', C['fish'], .3, .8, .25); M['belly'] = mat('belly', '#ffd9a0', .3, .8, .2); M['white'] = mat('white', '#ffffff', .12, 1); M['black'] = mat('black', '#0a0a12', .08, 1); M['tip'] = mat('tip', C['tip'])
        M['wheel'] = two_tone('wheel', C['wheel'], C['tip'], 1.012); M['line'] = mat('line', '#ffffff', .3, .5, emit=1.1); M['word'] = mat('word', C['word'], .25, .8, emit=.22); M['side'] = mat('side', C['ink'], .3, .6); M['green'] = mat('green', '#19c37d', .4, .3); M['steel'] = mat('steel', '#ffcf5a', .18, .8, metal=.9)
        self.rig = bpy.data.objects.new('rig', None); s.collection.objects.link(self.rig); self.world(); self.lights(); self.cart(); self.fish(); self.road(); self.letters()
        c = bpy.data.cameras.new('cam'); self.cam = bpy.data.objects.new('cam', c); s.collection.objects.link(self.cam); s.camera = self.cam; c.lens = 90; c.dof.use_dof = True; c.dof.aperture_fstop = .11; c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 36; c.clip_end = 400

    # ---- what stands still
    def world(self):
        w = bpy.data.worlds.new('w'); self.s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#cfe2ff'); w.node_tree.nodes['Background'].inputs[1].default_value = .38
        m = bpy.data.materials.new('sky'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new; o, e, r, g, x = N('ShaderNodeOutputMaterial'), N('ShaderNodeEmission'), N('ShaderNodeValToRGB'), N('ShaderNodeTexCoord'), N('ShaderNodeSeparateXYZ')
        r.color_ramp.elements[0].color = lin(C['sky2']); r.color_ramp.elements[1].color = lin(C['sky']); r.color_ramp.elements[0].position = .40; r.color_ramp.elements[1].position = .72
        t.links.new(g.outputs['Generated'], x.inputs[0]); t.links.new(x.outputs[2], r.inputs[0]); t.links.new(r.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], o.inputs[0]); e.inputs[1].default_value = 1.
        me = bpy.data.meshes.new('sky'); fill(me, [(-60, 26, -40), (60, 26, -40), (60, 26, 50), (-60, 26, 50)], [[(0, 1, 2, 3)]]); o = obj('sky', me, m, self.rig); o.visible_shadow = False

    def lights(self):
        for name, at, size, power, col in (('key', (-5.5, -9, 11), 4, 2300, '#fff0d8'), ('rim', (7, 7, 8), 5, 900, '#ffd0f0'), ('fill', (8, -10, 3), 8, 330, '#c8dcff'), ('lowglow', (-2, -9, -2.5), 6, 160, '#ffd9ec')):
            l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = power; l.color = lin(col)[:3]; o = bpy.data.objects.new(name, l); self.s.collection.objects.link(o); o.parent = self.rig; o.location = at; o.rotation_euler = (Vector((0, 0, .8)) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()

    def cart(self):
        M = self.M; self.body = bpy.data.objects.new('body', None); self.s.collection.objects.link(self.body); y = WHEEL_Y - WHEEL_W / 2 - .10
        block('deck', (W.BASE + 1.9, 2 * y, .46), .16, M['cart'], self.body, (0, 0, .30)); block('lip', (W.BASE + 1.5, 2 * y - .25, .20), .09, M['cart2'], self.body, (0, 0, .58))
        for sx in (-1, 1): block('stop', (.30, 2 * y - .5, .55), .13, M['c'], self.body, (sx * (W.BASE / 2 + .55), 0, .80)); lathe('axle', [(.13, -WHEEL_Y - .45), (.13, WHEEL_Y + .45)], M['steel'], self.body, 32, 'y').location = (sx * W.BASE / 2, 0, 0)
        lathe('stand', [(1.05, .62), (1.12, .68), (1.12, .84), (.95, .92), (.80, .92)], M['c'], self.body, 72)
        self.wheels = []
        for w in (0, 1):
            for side in (-1, 1):
                e = bpy.data.objects.new('wheel%d%d' % (w, side), None); self.s.collection.objects.link(e); e.parent = self.body; e.location = ((w - .5) * W.BASE, side * WHEEL_Y, 0); me = bpy.data.meshes.new('tyre'); tyre = obj('tyre', me, M['wheel'], e); h = bpy.data.objects.new('hub', None); self.s.collection.objects.link(h); h.parent = e; f = WHEEL_W / 2
                lathe('plate', [(.70, f - .02), (.70, f + .05), (.66, f + .085), (.001, f + .085)], M['cream'], h, 72, 'y'); lathe('cap', [(.24, f + .06), (.24, f + .20), (.19, f + .26), (.001, f + .28)], M['tip'], h, 48, 'y')
                for k in range(4): a = k * TAU / 4; lathe('peg', [(.105, f + .06), (.105, f + .13), (.075, f + .16), (.001, f + .165)], M['cart'], h, 32, 'y').location = (.47 * math.cos(a), 0, .47 * math.sin(a))
                if side > 0: h.scale = (1, -1, 1)
                self.wheels.append((w, tyre, h))

    def fish(self):
        M = self.M; g = clear('glass', '#ffffff', 1.33, edge=.8); self.waterM = clear('water', '#eefcff', 1.2, edge=.7, far='#39c4ff'); R = BOWL_R
        p = [(R * math.sin(a), -R * math.cos(a)) for a in np.linspace(.55, 2.42, 44)]; self.rimz = p[-1][1]; self.rimr = p[-1][0]; lathe('bowl', [(.3, p[0][1])] + p, g, self.body, 96, angle=180).location = (0, 0, BOWL_Z)
        me = bpy.data.meshes.new('lip'); a, b = np.meshgrid(np.arange(96) * TAU / 96, np.arange(16) * TAU / 16, indexing='ij'); r = self.rimr + .075 * np.cos(b); v = np.stack([r * np.cos(a), r * np.sin(a), self.rimz + .075 * np.sin(b)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(96), np.arange(16), indexing='ij'); q = lambda i, j: (i % 96) * 16 + j % 16
        fill(me, v, [np.stack([q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)], -1).reshape(-1, 4)], 180); o = obj('liprim', me, clear('rimglass', '#d8f2ff', 1.5, edge=1.6), self.body); o.location = (0, 0, BOWL_Z)
        self.water = obj('water', bpy.data.meshes.new('water'), self.waterM, self.body); self.water.location = (0, 0, BOWL_Z); wm = mat('wtop', '#36d3ff', .06, 1, emit=.12); self.surf = obj('surf', bpy.data.meshes.new('surf'), wm, self.body); self.ring = obj('ring', bpy.data.meshes.new('ring'), mat('foam', '#eafcff', .2, .5, emit=.5), self.body); self.surf.location = self.ring.location = (0, 0, BOWL_Z); self.surf.visible_shadow = self.ring.visible_shadow = False; self.water.visible_shadow = False; bpy.data.objects['bowl'].visible_shadow = False
        gravel = np.random.RandomState(4)
        for k in range(70): a = gravel.uniform(0, TAU); r = 1.0 * math.sqrt(gravel.uniform(0, 1)); ball('gravel', gravel.uniform(.09, .15), [M['a'], M['c'], M['cream'], M['b']][k % 4], self.body, (r * math.cos(a), r * math.sin(a), BOWL_Z - math.sqrt(max(.1, (R - .16) ** 2 - r * r)) + gravel.uniform(0, .1)), seg=16)
        f = self.fishy = bpy.data.objects.new('fishy', None); self.s.collection.objects.link(f); f.parent = self.body
        ball('fbody', .74, M['fish'], f, (0, 0, 0), (1.12, .92, .94)); ball('fbelly', .60, M['belly'], f, (.14, -.16, -.20), (1.02, .96, .80))
        self.tail = bpy.data.objects.new('tail', None); self.s.collection.objects.link(self.tail); self.tail.parent = f; self.tail.location = (-.72, .10, .02)
        for s in (-1, 1): o = ball('tf', .42, M['fish'], self.tail, (-.30, 0, .24 * s), (1.05, .22, .60)); o.rotation_euler = (0, .62 * s, 0)
        o = ball('dorsal', .36, M['fish'], f, (-.12, .02, .70), (1.15, .22, .75)); o.rotation_euler = (0, -.35, 0); self.fins = []
        for s in (-1, 1): o = ball('fin', .28, M['fish'], f, (-.10, -.80 if s < 0 else .74, -.20), (.95, .26, .55)); self.fins.append((o, s))
        self.eyes = []; lidm = mat('lid', '#f0640c', .3, .8, .2)
        for s, at in ((-1, (.30, -.56, .26)), (1, (.74, -.12, .28))):                          # both look out of the bowl at us
            e = bpy.data.objects.new('eye', None); self.s.collection.objects.link(e); e.parent = f; e.location = at; ball('ew', .27, M['white'], e); pu = bpy.data.objects.new('pu', None); self.s.collection.objects.link(pu); pu.parent = e; ball('ep', .165, M['black'], pu, (0, -.165, 0), (1, .7, 1)); ball('eg', .05, mat('spark', '#ffffff', .2, 0, emit=3), pu, (-.06, -.275, .07), seg=16)
            up = lathe('lid', [(max(.295 * math.sin(a), 1e-4), .295 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 16)][::-1], lidm, e, 40, angle=180); lo = lathe('lidlo', [(max(.292 * math.sin(a), 1e-4), -.292 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 16)], lidm, e, 40, angle=180); self.eyes.append((e, pu, up, lo))
        self.mouth = lathe('mouth', [(.10 + .045 * math.cos(a), .045 * math.sin(a)) for a in np.linspace(0, TAU, 17)], lidm, f, 32, 'y', 180); self.smile = obj('smile', bpy.data.meshes.new('smile'), lidm, f); aa = np.linspace(-1.15, 1.15, 25); bb = np.arange(12) * TAU / 12; fill(self.smile.data, np.stack([(.30 + .042 * np.cos(bb)) * np.sin(aa)[:, None], np.broadcast_to(.042 * np.sin(bb), (25, 12)), -(.30 + .042 * np.cos(bb)) * np.cos(aa)[:, None]], -1).reshape(-1, 3), [grid(25, 12), np.arange(12)[None], (np.arange(12) + 288)[None]], 180); self.mouthin = ball('mi', .10, M['black'], self.mouth, (0, .02, 0), (1, .3, 1), 24)
        r = np.random.RandomState(9); self.drops = []; dm = clear('drop', '#7fe0ff', 1.6, edge=1.8); dm = mat('drop', '#5fdcff', .05, 1)
        for i, t in enumerate(self.F.thuds):
            for k in range(7): a = r.uniform(0, TAU); v = r.uniform(.5, 1.5); self.drops.append((t + r.uniform(0, .06), v * math.cos(a), v * math.sin(a) * .6 - .35, r.uniform(3.4, 6.6), r.uniform(-.7, .7), ball('drop', r.uniform(.05, .115), dm, None, seg=20)))

    def road(self):
        self.slab = obj('slab', bpy.data.meshes.new('slab'), [self.M['road'], self.M['sa'], self.M['sb'], self.M['sc']]); self.trail = obj('trail', bpy.data.meshes.new('trail'), self.M['line']); r = np.random.RandomState(12); self.Q = self.F.total / 9; self.peb, self.trees = [], []
        for k in range(16):
            x = (k + r.uniform(.1, .9)) * self.Q / 16; z = r.uniform(-5.4, -2.75); self.peb += [(x + j * self.Q, z, ball('peb', r.uniform(.10, .26), [self.M['top'], self.M['c'], self.M['wheelp'] if 'wheelp' in self.M else self.M['cream'], self.M['a']][k % 4], None, sc=(1, .35, r.uniform(.7, 1)), seg=24)) for j in range(-2, 3)]
        for k, (x, h, c) in enumerate(((.12, 2.0, 'a'), (.30, 3.1, 'green'), (.55, 1.5, 'c'), (.72, 2.5, 'green'), (.90, 1.7, 'a'))):
            for j in range(-4, 5):
                e = bpy.data.objects.new('tree', None); self.s.collection.objects.link(e); lathe('stem', [(.10, -3), (.10, h)], self.M['cream'], e, 20); ball('crown', .72 + .1 * (k % 3), self.M[c], e, (0, 0, h + .4), seg=40); self.trees.append((x * self.Q + j * self.Q, 6.2 + 1.7 * (k % 2), e))
        me = bpy.data.meshes.new('lawn'); fill(me, [(-60, 4.2, -2.2), (60, 4.2, -2.2), (60, 26, -.6), (-60, 26, -.6)], [[(0, 1, 2, 3)]]); obj('lawn', me, mat('lawn', '#b9a2ff', .6, .1), self.rig)

    def letters(self):
        font = bpy.data.fonts.load(os.path.join(FONTS, 'TitanOne-Regular.ttf')); self.text = []
        for q in self.words:
            e = bpy.data.objects.new('say', None); self.s.collection.objects.link(e); e.parent = self.rig; rows = q['rows']; y = 0
            for r, size in rows:
                c = bpy.data.curves.new('t', 'FONT'); c.body = r; c.font = font; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .16; c.bevel_depth = .045; c.offset = -.022; c.space_character = 1.06; c.bevel_resolution = 3; c.resolution_u = 8; o = bpy.data.objects.new('t', c); self.s.collection.objects.link(o); o.parent = e; o.rotation_euler = (math.pi / 2, 0, 0)
                o.location = (0, 0, y - size * .5); y -= size * .98; c.materials.append(self.M['word']); c.materials.append(self.M['side']); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); n = np.zeros(len(me.polygons) * 3, 'f4'); me.polygons.foreach_get('normal', n); me.polygons.foreach_set('material_index', (n.reshape(-1, 3)[:, 2] < .97).astype('i4'))
                k = obj('T', me, []); [me.materials.append(m) for m in ([] if len(me.materials) else [self.M['word'], self.M['side']])]; k.parent = e; k.matrix_local = o.matrix_local; bpy.data.objects.remove(o)
            self.text.append((q, e, -y))

    # ---- one moment
    def slosh(self, t):
        """(tilt of the water, height of its standing wave, jolt of the cart 0..1), from every slam so far; still at once when the road is right."""
        F = self.F; calm = math.exp(-5.5 * max(0, t - F.D)); s = w = j = 0.
        for i, a in enumerate(F.thuds[:-1] + [F.D]):
            q = t - a
            if q <= 0: continue
            k = 1. if i else 1.; s += k * .34 * math.exp(-1.5 * q) * math.sin(9.2 * q) * (1 if i % 2 else -1) ** 0; w += k * .20 * math.exp(-2.1 * q) * math.sin(15.5 * q); j += k * math.exp(-9 * q) * math.sin(26 * q)
        z = (1 - ease(t, F.dur - .3, F.dur)); return s * calm * z, w * calm * z, j * math.exp(-6 * max(0, t - F.D))

    def tyre(self, me, al, r):
        n = len(al); f = WHEEL_W / 2; rows = []
        for y, cut in ((-f - .0, .16), (-f, .10), (-f + .03, .035), (-f + .10, 0), (f - .10, 0), (f - .03, .035), (f, .10), (f, .16)): q = r - cut; rows.append(np.stack([q * np.sin(al), np.full(n, y), -q * np.cos(al)], -1))
        v = np.concatenate(rows); fill(me, v, [grid(8, n)[:, ::-1], np.arange(n)[None], (np.arange(n) + 7 * n)[None, ::-1]], 32)

    def set(self, t):
        F = self.F; t = min(max(t, 0), F.dur - 1e-6); X, Y = F.x(t), F.y(t); tilt, wave, jolt = self.slosh(t); self.rig.location = (X, 0, 0)
        i = max(0, int(np.searchsorted(F.thuds, t, 'right')) - 1); self.body.location = (X, 0, Y - .05 * max(0, jolt)); self.body.rotation_euler = (0, 0, 0)
        for w, tyre, h in self.wheels: self.tyre(tyre.data, *F.rim(t, w)); h.rotation_euler = (0, F.hub(t, w), 0)
        # water: the bowl's inside up to a tilted, waving top
        n, R = 96, BOWL_R - .035; a = np.arange(n) * TAU / n; lvl = .42; top = lambda x, y: lvl + tilt * x + wave * (np.cos(2.3 * np.hypot(x, y)) - .35) + .25 * tilt * y; z = np.full(n, lvl)
        for _ in range(30): q = np.sqrt(np.maximum(R * R - z * z, .01)); z = .5 * z + .5 * np.clip(top(q * np.cos(a), q * np.sin(a)), -1.2, self.rimz - .03)
        th = np.arccos(np.clip(-z / R, -1, 1)); rows = [np.stack([R * np.sin(th * k) * np.cos(a), R * np.sin(th * k) * np.sin(a), -R * np.cos(th * k)], -1) for k in np.linspace(.12, 1, 26)]; q = R * np.sin(th)
        for k in np.linspace(1, 0, 18)[1:-1]: x, y = k * q * np.cos(a), k * q * np.sin(a); e = k ** 8; rows.append(np.stack([x, y, e * z + (1 - e) * top(x, y)], -1))
        v = np.concatenate(rows[:26]); fill(self.water.data, v, [grid(26, n), np.arange(n)[::-1][None]], 180); v = np.concatenate(rows[25:]); m = len(rows) - 25; fill(self.surf.data, v, [grid(m, n), (np.arange(n) + (m - 1) * n)[None]], 180)
        b = np.arange(10) * TAU / 10; rr = (q - .012)[:, None] + .030 * np.cos(b); fill(self.ring.data, np.stack([rr * np.cos(a)[:, None], rr * np.sin(a)[:, None], z[:, None] + .030 * np.sin(b)], -1).reshape(-1, 3), [np.stack([i_ * 10 + j_, (i_ + 1) % n * 10 + j_, (i_ + 1) % n * 10 + (j_ + 1) % 10, i_ * 10 + (j_ + 1) % 10], -1).reshape(-1, 4) for i_, j_ in [np.meshgrid(np.arange(n), np.arange(10), indexing='ij')]], 180)
        # the fish: thrown about, then blissful
        joy = ease(t, F.D + .05, F.D + .45) * (1 - ease(t, F.dur - .30, F.dur - .02)); bob = math.sin(t * 2.2) * .05 * joy; f = self.fishy; q = t - F.thuds[i]; k = min(i + 1, len(F.thuds) - 1); fear = 1 - joy
        lift = Y * .35 * fear + .42 * fear * (math.exp(-3.4 * q) * math.sin(7.5 * q)); side = (-1) ** i * .30 * math.exp(-2.6 * q) * math.sin(6 * q) * fear if t < F.D + .5 else 0
        f.location = (.02 + side, -.12, BOWL_Z - .28 + lift + bob); f.rotation_euler = (.10 * math.sin(t * 1.7) * joy, -.10 * joy * math.sin(t * 2.2 + .6) + fear * .38 * math.exp(-2.2 * q) * math.sin(8 * q) * (-1) ** i, -.18 + .10 * joy * math.sin(t * 1.1)); f.scale = (1.0,) * 3
        self.tail.rotation_euler = (0, 0, (.55 + .1 * fear) * math.sin(t * (9 * joy + 24 * fear) if t < F.D else F.D * 24 + (t - F.D) * 9) * (1 - ease(t, F.dur - .3, F.dur)))
        for o, s in self.fins: o.rotation_euler = (s * (.3 + .35 * math.sin(t * 9)), .5, 0) if t < F.dur - .3 else (s * (.3 + .35 * math.sin(t * 9) * (1 - ease(t, F.dur - .3, F.dur))), .5, 0)
        for e, pu, lid, lo in self.eyes: lo.rotation_euler = (math.radians(70 - 62 * joy), 0, 0); b = 1.18 - .16 * joy; e.scale = (b,) * 3; pu.scale = (.62 + .55 * joy, 1, .62 + .55 * joy); pu.rotation_euler = (.12 * fear * math.sin(q * 20) * math.exp(-4 * q), 0, 0); lid.rotation_euler = (math.radians(-75 + 62 * joy), 0, 0); e.rotation_euler = (0, 0, .10)
        o = self.mouth; o.location = (.62, -.60, -.10); o.rotation_euler = (0, 0, .62); m = max(.001, 1.5 * (1 - 1.6 * joy)); o.scale = (m, 1.2, m); k = max(.001, 1.6 * joy - .6); self.smile.location = (.60, -.66, .06); self.smile.rotation_euler = (.12, 0, .62); self.smile.scale = (k, 1, k)
        for t0, vx, vy, vz, sx, o in self.drops:
            q = t - t0; z = BOWL_Z + self.rimz - .1 + vz * q - 7.5 * q * q; o.hide_render = not (0 < q < 1.4 and z > -.9 and q > .02)
            if not o.hide_render: x0 = F.x(t0); o.location = (x0 + sx + (X - x0) * .75 + vx * q, vy * q * 1.5, z); vz_ = vz - 15 * q; o.scale = (1, 1, 1 + min(.8, abs(vz_) * .10)); o.rotation_euler = (0, 0, 0)
        self.make_road(t, X); self.make_trail(t, X)
        for x, z, o in self.peb: d = x + 5 * self.Q * round((X - x) / (5 * self.Q)); o.location = (d, -ROAD_Z - .0, z)
        for x, y, e in self.trees: d = x + 9 * self.Q * round((X - x) / (9 * self.Q)); e.location = (d, y, -1.2)
        for q, e, tall in self.text:
            on = q['t0'] <= t < q['t1']; hide = not on
            for c in e.children: c.hide_render = hide
            if on: a = t - q['t0']; s = 1 if q.get('still') else 1 - .75 * math.exp(-a * 16) * math.cos(a * 22); out = ease(t, q['t1'] - .10, q['t1']) if not q.get('cut') else 0; e.scale = (s * (1 - .9 * out),) * 3; e.location = (q.get('x', 0), q.get('y', -.6), q['z'] + tall * s + .16 * max(0, jolt)); e.rotation_euler = (0, (0 if not q.get('still') else sum(.050 * (1 if k % 2 else -1) * min(1, k / 3) * (1 - math.exp(-14 * (t - h)) * math.cos(20 * (t - h))) - (.050 * (1 if (k - 1) % 2 else -1) * min(1, (k - 1) / 3) if k > 1 else 0) * (1 - math.exp(-14 * (t - h)) * math.cos(20 * (t - h))) for k, h in enumerate(F.thuds) if k and t > h)), 0)          # every slam knocks the question the other way
        self.look(t, X)

    def make_road(self, t, X):
        F = self.F; a, b = X - 13, X + 13; xs = np.union1d(np.round(np.arange(math.floor(a / .04), math.ceil(b / .04)) * .04, 5), F.cusps(t, a, b)); xs = xs[np.concatenate([[True], np.diff(xs) > 1e-4])]; g = F.ground(t, xs); n = len(xs); Z = ROAD_Z; rows = []
        cup = lambda k: -1 - k                                         # flat layers lower down
        for y, z in ((-Z, cup(4.6) - 2), (-Z, cup(3.15)), (-Z, cup(3.15)), (-Z, cup(1.55)), (-Z, cup(1.55)), (-Z, g - .24), (-Z, g - .24), (-Z, g - .05), (-Z + .015, g - .02), (-Z + .05, g), (Z - .05, g), (Z, g - .05), (Z, g - 5)): rows.append(np.stack([xs, np.full(n, y), np.broadcast_to(z, n)], -1))
        mats = np.repeat([3, 3, 2, 2, 1, 1, 0, 0, 0, 0, 0, 1], n - 1); me = self.slab.data; fill(me, np.concatenate(rows), [grid(13, n, False)], 38, mats)
        n0, n1, k = F.mix(t); deep = (1 - k) * (W.rim(n0, math.pi / n0) if n0 else 1) + k * (W.rim(n1, math.pi / n1) if n1 else 1) - 1 if t > F.D else 0; d = np.clip((-1 - g) / max(deep, .02) / .9, 0, 1) if t > F.D - .02 else np.zeros(n)          # 1/2 where the road is 45% of the way down: the red of the corners
        at = me.attributes.get('dip') or me.attributes.new('dip', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.tile(d, 13).astype('f4'))

    def make_trail(self, t, X):
        """The line the middle of the front wheel has drawn, as a round cord in front of the wheels. Before frame 0 it is flat, as the last loop left it."""
        F = self.F; h = W.BASE / 2; T = np.arange(max(0, t - 5), t, 1 / 120); T = np.append(T, t); xs = np.array([F.x(q) for q in T]) + h; ys = np.array([F.y(q) for q in T])
        if T[0] <= 0: xs = np.concatenate([[-14], xs]); ys = np.concatenate([[0], ys])
        k = np.concatenate([[True], np.hypot(np.diff(xs), np.diff(ys)) > .012]); xs, ys = xs[k], ys[k]
        if len(xs) < 2: xs, ys = np.array([-14, X + h]), np.zeros(2)
        dx, dy = np.gradient(xs), np.gradient(ys); L = np.hypot(dx, dy); nx, ny = -dy / L, dx / L; m = 14; a = np.arange(m) * TAU / m; r = .062; y0 = -WHEEL_Y - WHEEL_W / 2 - .34
        v = np.stack([xs[:, None] + nx[:, None] * r * np.cos(a), np.broadcast_to(y0 + r * np.sin(a), (len(xs), m)), ys[:, None] + ny[:, None] * r * np.cos(a)], -1).reshape(-1, 3); fill(self.trail.data, v, [grid(len(xs), m), np.arange(m)[None], (np.arange(m) + (len(xs) - 1) * m)[None]], 60)

    def look(self, t, X):
        F = self.F; D = F.D; e = F.dur; key = [(0, (2.7, -20.5, 3.0), (.05, 0, 1.95)), (D - .6, (2.3, -19.6, 2.6), (.05, 0, 1.9)), (D + .5, (4.4, -21.5, 3.6), (.1, 0, 1.85)), (F.parts[1][1] - 1.75, (3.2, -19.2, 1.7), (.1, 0, 1.75)), (F.parts[1][1], (3.0, -20., 2.2), (.1, 0, 1.85)), (e - 1.6, (3.7, -21., 3.2), (.05, 0, 1.95)), (e, (2.7, -20.5, 3.0), (.05, 0, 1.95))]
        i = max(j for j, k in enumerate(key) if t >= k[0]); i = min(i, len(key) - 2); k = ease(t, key[i][0], key[i + 1][0]); mixv = lambda j: [a + (b - a) * k for a, b in zip(key[i][j], key[i + 1][j])]; p, q = mixv(1), mixv(2)
        _s, _w, jolt = self.slosh(t); shake = .10 * jolt * (t < D + .4); c = Vector((X + p[0], p[1], p[2] + shake)); g = Vector((X + q[0], q[1], q[2] + shake * .5)); self.cam.location = c; self.cam.data.dof.focus_distance = (c - Vector((X, -WHEEL_Y, .6))).length; self.cam.rotation_euler = (g - c).to_track_quat('-Z', 'Y').to_euler()

    def shoot(self, t, path): self.set(t); self.s.render.filepath = path; bpy.ops.render.render(write_still=True)


def words(F):
    D = F.D; m = [t for _n, t in F.parts]; Z = 4.35
    return [dict(rows=[("why don't", .92), ('square wheels', .94), ('work?', 1.15)], t0=0, t1=D - .02, z=Z, still=True, cut=True), dict(rows=[('wrong', 1.75), ('road.', 1.75)], t0=D, t1=D + 6 * F.beat, z=Z), dict(rows=[('every corner', 1.05), ('gets a dip', 1.05)], t0=D + 6 * F.beat, t1=m[1], z=Z),
            dict(rows=[('5 sides', 1.6)], t0=m[1], t1=m[2], z=Z), dict(rows=[('6 sides', 1.6)], t0=m[2], t1=m[3], z=Z), dict(rows=[('8 sides', 1.6)], t0=m[3], t1=m[4], z=Z), dict(rows=[('round is for', 1.10), ('flat roads.', 1.25)], t0=m[4], t1=F.dur - .3, z=Z)]


def film():
    with open(os.path.join(os.path.dirname(HERE), 'songs', 'myth-of-sisyphus', 'song.json')) as f: b = json.load(f)['beat_times']
    i = min(range(len(b)), key=lambda j: abs(b[j] - 40.283)); return W.film_of(b, i - 16, i, i + 28)


if __name__ == '__main__':
    a = sys.argv[1:]; opt = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d; F = film(); S = Scene(F, words(F), opt('--w', 1080), opt('--samples', 48)); os.makedirs(a[0], exist_ok=True)
    if '--pictures' in a:
        for i in opt('--pictures', '').split(','): S.shoot(int(i) / 30, os.path.join(a[0], '%05d.png' % int(i)))
    elif '--at' in a:
        for x in opt('--at', '').split(','): S.shoot(float(x), os.path.join(a[0], 's%06.2f.png' % float(x)))
