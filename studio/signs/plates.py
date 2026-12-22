#!/usr/bin/env python3
"""The blank plates behind studio/sign_video.py, rendered once in Blender (Cycles) and kept in studio/signs/*.mp4.

    pip install bpy ; python studio/signs/plates.py deck|chalk|aisle|motel OUT_DIR [--scale .25] [--spp 32] [--frames 0,8]

Every scene is one locked shot of a thing with an empty writing surface, and one move that takes the writing away and
brings other writing back: a skateboard kickflips, a lecture-hall board slides up, an aisle sign turns on its chains, a
truck passes a motel sign. The move is rendered with the surface bare (`base`), and the frames named in REFS once more
with it covered in ink (`ink`); the nightly renderer carries that ink along with the surface, lit as the bare one is, and
shows it through the words, so chalk, paint and plastic letters take the scene's own light and shadow. meta.json holds where the surface's corners are, at SUB moments inside every frame's
shutter, so words blur with the thing they are on. Nothing here is run at night: only when a scene changes.
"""
import json, math, os, random, sys
import bpy
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
W, H, FPS, SUB, SHUTTER = 1080, 1920, 30, 7, 0.55
R = random.Random(4)
REFS = {'deck': [0], 'chalk': [0, -1], 'aisle': [0], 'motel': []}          # the frames also drawn covered in ink


# ------------------------------------------------------------------ small helpers
def reset(spp, scale):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
    s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = spp; c.use_denoising = True; c.max_bounces = 6; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.02
    s.render.resolution_x, s.render.resolution_y = W, H; s.render.resolution_percentage = int(scale * 100); s.render.fps = FPS
    s.view_settings.view_transform = 'AgX'; s.render.use_motion_blur = True; s.render.motion_blur_shutter = SHUTTER; s.render.image_settings.file_format = 'PNG'
    s.world = bpy.data.worlds.new('w'); s.world.use_nodes = True
    return s


def mat(name, color=(.8, .8, .8), rough=.6, metal=0.0, emit=None, power=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = power
    return m


def noisy(m, a, b, scale=6.0, detail=8, lo=.35, hi=.65, bump=0.0, bscale=60.0, stretch=(1, 1, 1), space='Object', bdist=.02):
    """Colour between a and b by noise, and a bump from finer noise."""
    t = m.node_tree; n, l = t.nodes, t.links; p = n['Principled BSDF']; tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch
    l.new(tc.outputs[space], mp.inputs[0]); x = n.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = detail; l.new(mp.outputs[0], x.inputs['Vector'])
    r = n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = lo; r.color_ramp.elements[1].position = hi; r.color_ramp.elements[0].color = (*a, 1); r.color_ramp.elements[1].color = (*b, 1)
    l.new(x.outputs[0], r.inputs[0]); l.new(r.outputs[0], p.inputs['Base Color'])
    if bump:
        y = n.new('ShaderNodeTexNoise'); y.inputs['Scale'].default_value = bscale; y.inputs['Detail'].default_value = 6; l.new(tc.outputs[space], y.inputs['Vector'])
        q = n.new('ShaderNodeBump'); q.inputs['Strength'].default_value = bump; q.inputs['Distance'].default_value = bdist; l.new(y.outputs[0], q.inputs['Height']); l.new(q.outputs[0], p.inputs['Normal'])
    return m


def put(ob, m=None, parent=None):
    if m: ob.data.materials.clear(); ob.data.materials.append(m)
    if parent: ob.parent = parent
    return ob


def box(size, at, m, parent=None, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at, rotation=rot); o = bpy.context.object; o.scale = size; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 4
    return put(o, m, parent)


class Pile:
    """Hundreds of plain boxes as one mesh a material: a thousand separate cubes took minutes to make."""
    def __init__(self): self.d = {}
    def add(self, size, at, m):
        v, f = self.d.setdefault(m.name, ([], [])); b = len(v); (a, c, e), (x, y, z) = [q / 2 for q in size], at
        v += [(x + i * a, y + j * c, z + k * e) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]; f += [tuple(b + q for q in r) for r in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    def done(self):
        for n, (v, f) in self.d.items():
            me = bpy.data.meshes.new(n); me.from_pydata(v, [], f); me.update(); me.materials.append(bpy.data.materials[n]); bpy.context.collection.objects.link(bpy.data.objects.new(n, me))


def cyl(r, depth, at, m, parent=None, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=at, rotation=rot, vertices=48); o = bpy.context.object
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 4
    for p in o.data.polygons: p.use_smooth = True
    return put(o, m, parent)


def empty(name='e', at=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); e.location = at; bpy.context.collection.objects.link(e); return e


def camera(at, look, lens, fstop=None, focus=None, shift=(0, 0)):
    c = bpy.data.cameras.new('c'); c.lens = lens; c.sensor_fit = 'VERTICAL'; c.sensor_height = 36; c.shift_x, c.shift_y = shift; o = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(o); o.location = at
    o.rotation_euler = (Vector(look) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.camera = o
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = focus
    return o


def area(at, look, size, power, color=(1, 1, 1), sy=None):
    d = bpy.data.lights.new('a', 'AREA'); d.energy = power; d.color = color; d.size = size
    if sy: d.shape = 'RECTANGLE'; d.size_y = sy
    o = bpy.data.objects.new('a', d); bpy.context.collection.objects.link(o); o.location = at; o.rotation_euler = (Vector(look) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); return o


def sky(top, bottom, power, lo=0.45, hi=0.7):
    t = bpy.context.scene.world.node_tree; n, l = t.nodes, t.links; tc = n.new('ShaderNodeTexCoord'); s = n.new('ShaderNodeSeparateXYZ'); r = n.new('ShaderNodeValToRGB'); m = n.new('ShaderNodeMapRange')
    l.new(tc.outputs['Generated'], s.inputs[0]); l.new(s.outputs[2], m.inputs[0]); m.inputs[1].default_value = -.1; m.inputs[2].default_value = 1; l.new(m.outputs[0], r.inputs[0])
    e = r.color_ramp.elements; e[0].position, e[1].position = lo, hi; e[0].color = (*bottom, 1); e[1].color = (*top, 1); b = n['Background']; l.new(r.outputs[0], b.inputs[0]); b.inputs[1].default_value = power
    return r


def key(ob, path, frame, value):
    setattr(ob, path, value); ob.keyframe_insert(path, frame=frame)


def words(text, font, size, at, m, bevel=.01, fill=False, extrude=0.0):
    c = bpy.data.curves.new('t', 'FONT'); c.body = text; c.font = bpy.data.fonts.load(os.path.join(REPO, 'fonts', font)); c.size = size; c.align_x = 'CENTER'; c.fill_mode = 'BOTH' if fill else 'NONE'; c.bevel_depth = bevel; c.extrude = extrude; c.resolution_u = 8
    o = bpy.data.objects.new('t', c); bpy.context.collection.objects.link(o); o.location = at; o.rotation_euler = (math.pi / 2, 0, 0); o.data.materials.append(m); return o


# ------------------------------------------------------------------ the scenes: each returns (frames, {panel: (object, 4 local corners)}, [(object, slot, base material, ink material)])
def deck():
    """A board on concrete, from above. Units: 10 cm. It pops itself, turns once under itself and lands."""
    sky((.35, .5, .8), (.8, .85, 1), .55)
    d = bpy.data.lights.new('s', 'SUN'); d.energy = 4.6; d.angle = .012; d.color = (1, .87, .7); s = bpy.data.objects.new('s', d); bpy.context.collection.objects.link(s); s.rotation_euler = Vector((-.62, .42, -.72)).to_track_quat('-Z', 'Y').to_euler()
    g = noisy(mat('ground', rough=.92), (.20, .19, .18), (.40, .385, .36), scale=.55, detail=14, lo=.3, hi=.72, bump=.55, bscale=9, bdist=.05); bpy.ops.mesh.primitive_plane_add(size=60); put(bpy.context.object, g)
    dark = mat('joint', (.055, .05, .045), 1); box((60, .07, .01), (0, 2.55, .001), dark, rot=(0, 0, .16)); box((.05, 60, .01), (-1.95, 0, .001), dark, rot=(0, 0, .16))
    leaf = [mat('leaf%d' % k, c, .7) for k, c in enumerate([(.42, .16, .04), (.5, .28, .05), (.3, .1, .04)])]          # a few dead leaves on the ground
    for k in range(9):
        x = R.choice([-1, 1]) * R.uniform(1.35, 2.1); y = R.uniform(-3, 4)
        bpy.ops.mesh.primitive_circle_add(vertices=7, radius=R.uniform(.09, .17), fill_type='NGON', location=(x, y, .05), rotation=(R.uniform(-.5, .5), R.uniform(-.5, .5), R.uniform(0, 6))); o = bpy.context.object; o.scale = (1, .55, 1); put(o, R.choice(leaf))
    root = empty('board')
    NV, NU, L, HW = 90, 18, 4.05, 1.03; vs, fs = [], []
    def half(v):
        a = max(0.0, (abs(v) - (L - 1.02)) / 1.02); return HW * max(0.0, 1 - a ** 2.3) ** (1 / 2.3)
    def up(u, v):
        k = max(0.0, abs(v) - 2.62); return .055 * u * u + (.36 * k - .12 * (1 - math.exp(-3 * k)) if k else 0)
    for i in range(NV + 1):
        v = -L * math.cos(math.pi * i / NV)
        for j in range(NU + 1): u = -1 + 2 * j / NU; vs.append((u * max(half(v), .02), v, up(u, v)))
    for i in range(NV):
        for j in range(NU): a = i * (NU + 1) + j; fs.append((a, a + 1, a + NU + 2, a + NU + 1))
    me = bpy.data.meshes.new('deck'); me.from_pydata(vs, [], fs); me.update(); o = bpy.data.objects.new('deck', me); bpy.context.collection.objects.link(o); o.parent = root
    for p in me.polygons: p.use_smooth = True
    grip = noisy(mat('grip', rough=.95), (.012, .012, .013), (.035, .034, .036), scale=2.2, detail=10, lo=.4, hi=.75, bump=.9, bscale=55, bdist=.012)
    paint = noisy(mat('paint', rough=.6), (.72, .70, .64), (.93, .91, .86), scale=14, detail=6, lo=.3, hi=.5, bump=.7, bscale=55, bdist=.012)
    ply = noisy(mat('ply', rough=.5), (.55, .33, .16), (.75, .52, .3), scale=3, stretch=(1, .1, 30)); under = noisy(mat('under', rough=.35), (.75, .12, .05), (.95, .42, .08), scale=1.1, detail=12, lo=.42, hi=.5)
    for m in (grip, under, ply): me.materials.append(m)
    so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .115; so.offset = -1; so.material_offset = 1; so.material_offset_rim = 2; o.modifiers.new('n', 'WEIGHTED_NORMAL')
    steel = mat('steel', (.62, .62, .64), .3, 1); white = noisy(mat('wheel', rough=.45), (.85, .82, .74), (.95, .93, .88), scale=3); bolt = mat('bolt', (.75, .75, .76), .25, 1)
    for s in (-1, 1):
        y = 2.12 * s; box((.55, .8, .06), (0, y, -.16), steel, root, .02); box((.34, .5, .3), (0, y, -.34), steel, root, .08); cyl(.13, 1.42, (0, y, -.47), steel, root, (0, math.pi / 2, 0)); cyl(.04, 2.06, (0, y, -.47), steel, root, (0, math.pi / 2, 0))
        for q in (-1, 1): cyl(.265, .34, (q * .84, y, -.47), white, root, (0, math.pi / 2, 0), .07)
        for q in (-1, 1):
            for z in (-1, 1): cyl(.048, .03, (q * .21, y + z * .29, .012), bolt, root, bevel=.012)
    rest = .735; N = 23; root.rotation_mode = 'XYZ'; turn = empty('turn'); turn.rotation_euler = (0, 0, -.07); root.parent = turn
    def pose(t):                                                    # t in frames
        air = min(1.0, max(0.0, (t - 2.5) / 16.0)); h = 3.0 * 4 * air * (1 - air); e = air * air * (3 - 2 * air) * .45 + air * .55
        pop = math.sin(math.pi * min(1, max(0, t / 5.0))) * .16 + (.10 * math.sin(math.pi * air)); land = max(0.0, t - 18.5); b = .07 * abs(math.sin(land * 1.1)) * math.exp(-land * .8)
        return rest + h + b, pop, -2 * math.pi * e
    for k in range(-4, N * 2 + 8):
        t = k / 2; z, p, r = pose(t); root.location = (0, 0, z); root.rotation_euler = (p, r, 0); root.keyframe_insert('location', frame=t); root.keyframe_insert('rotation_euler', frame=t)
    linear(root); camera((0, -2.3, 17.2), (0, .02, .7), 97)
    x, y = .86, 1.72; return N, {'a': (root, [(-x, y, .03), (x, y, .03), (x, -y, .03), (-x, -y, .03)])}, [(o, 0, grip, paint)]


def linear(ob):
    act = ob.animation_data.action
    curves = act.fcurves if hasattr(act, 'fcurves') else [f for la in act.layers for st in la.strips for bag in st.channelbags for f in bag.fcurves]
    for f in curves:
        for k in f.keyframe_points: k.interpolation = 'LINEAR'


def chalk():
    """A lecture hall's boards, seen from a seat. Units: metres. The front board slides up and leaves the one behind."""
    sky((.5, .5, .55), (.4, .4, .4), .10)
    slate = lambda n: noisy(mat(n, rough=.72), (.016, .045, .036), (.075, .125, .108), scale=1.3, detail=9, lo=.3, hi=.78, stretch=(.55, 1, 1.5), bump=.08, bscale=120, bdist=.002)
    A, B = slate('slateA'), slate('slateB'); ink = noisy(mat('chalk', rough=1), (.80, .80, .76), (.95, .94, .90), scale=40, lo=.3, hi=.6)
    alu = mat('alu', (.62, .62, .60), .38, 1); oak = noisy(mat('oak', rough=.45), (.27, .13, .055), (.42, .23, .10), scale=2.2, detail=8, stretch=(6, 6, .35)); dark = mat('dark', (.02, .02, .02), .8); wall = noisy(mat('wall', rough=.9), (.62, .58, .50), (.68, .64, .56), scale=3)
    box((9, .1, 8), (0, .30, 2), wall)
    for k in range(-9, 10): box((.44, .03, 1.02), (k * .45, .24, -.62), oak, bevel=.008)
    box((9, .05, .06), (0, .22, -.09), oak, bevel=.01)
    # the tall board behind, its rails
    HB, WB = 0.96, 3.3; back = box((WB, .03, HB * 2 + .10), (0, .16, HB + .02), B); box((WB + .1, .05, .06), (0, .15, 2 * HB + .10), alu, bevel=.006)
    for s in (-1, 1): box((.05, .13, 2 * HB + .3), (s * (WB / 2 + .03), .11, HB), alu, bevel=.006)
    front = empty('front'); face = box((WB - .02, .025, HB), (0, .06, HB / 2), A, front)
    for z in (.0, HB): box((WB, .055, .042), (0, .055, z), alu, front, .008)
    box((WB, .13, .016), (0, -.005, -.012), alu, front, .004)                                      # its own tray, with chalk left on it
    for x, r in ((-.62, .1), (-.5, -.3), (.55, .05)): cyl(.0085, .07 + .02 * R.random(), (x, -.03, .006), ink, front, (0, math.pi / 2, r), .002)
    box((.15, .05, .045), (.33, -.02, .022), noisy(mat('felt', rough=1), (.10, .09, .08), (.42, .40, .37), scale=20), front, .008)
    box((WB, .15, .02), (0, .03, -.05), alu, bevel=.004); 
    area((-1.4, -2.6, 3.9), (0, .1, 1.2), 2.8, 118, (1, .93, .82), .3); area((1.6, -3.4, 3.6), (.2, .1, 1), 2.4, 46, (.85, .93, 1), .3)
    N = 23
    for k in range(-4, N * 2 + 8):
        t = k / 2; u = min(1.0, max(0.0, t / 19.0)); e = u * u * (3 - 2 * u); land = max(0.0, t - 19); front.location = (0, 0, (HB + .05) * e - .012 * abs(math.sin(land * .9)) * math.exp(-land * .5)); front.keyframe_insert('location', frame=t)
    linear(front); camera((.10, -5.1, .84), (.0, .1, .82), 70)
    m = .70; pa = [(-m, .046, HB - .06), (m, .046, HB - .06), (m, .046, .06), (-m, .046, .06)]; pb = [(-m, .144, HB - .06), (m, .144, HB - .06), (m, .144, .07), (-m, .144, .07)]
    pt = [(-m, .144, 2 * HB - .02), (m, .144, 2 * HB - .02), (m, .144, HB + .10), (-m, .144, HB + .10)]; still = empty('still')
    full = [(-WB, .046, HB), (WB, .046, HB), (WB, -.07, -.03), (-WB, -.07, -.03)]
    return N, {'a': (front, pa), 'b': (still, pb), 'top': (still, pt), 'cover': (front, full)}, [(face, 0, A, ink), (back, 0, B, ink)]


def aisle():
    """The sign over a supermarket aisle. Units: metres. It turns half round on its chains and swings to rest."""
    sky((.9, .95, 1), (.9, .95, 1), .25)
    floor = mat('floor', (.62, .60, .55), .13); box((9, 40, .1), (0, 12, -.05), floor); ceil = mat('ceil', (.75, .76, .76), .9); box((9, 40, .1), (0, 12, 4.15), ceil)
    tube = mat('tube', emit=(1, .97, .9), power=9)
    for k in range(9):
        for x in (-1.15, 1.15): box((.22, 2.2, .04), (x, k * 3.2 - 1, 4.06), tube)
    shelf = mat('shelf', (.78, .78, .76), .4); pal = [(.75, .06, .04), (.90, .42, .03), (.95, .74, .06), (.05, .28, .62), (.10, .45, .16), (.85, .83, .78), (.55, .08, .32), (.03, .5, .55), (.88, .30, .38)]
    M = [mat('p%d' % k, c, .32) for k, c in enumerate(pal)]; tag = mat('tag', (.96, .93, .55), .6); pile = Pile()
    for s in (-1, 1):
        box((.06, 34, 2.7), (s * 2.55, 13, 1.35), shelf)
        for lv in range(5):
            z = .12 + lv * .52; box((.75, 34, .035), (s * 2.18, 13, z), shelf); y = -3.0
            while y < 24:
                w = R.uniform(.55, 1.5); m = R.choice(M); h = R.uniform(.26, .43); n = max(2, int(w / R.uniform(.13, .24))); pile.add((.05, .16, .05), (s * 1.79, y + w / 2, z - .01), tag)
                for q in range(n):
                    if R.random() < .95: pile.add((R.uniform(.28, .4), w / n * .92, h * R.uniform(.97, 1.0)), (s * 2.03, y + (q + .5) * w / n, z + .02 + h / 2), m)
                y += w + .02
    pile.done(); box((6, .1, 4.2), (0, 27, 2.1), mat('end', (.86, .84, .78), .7))
    root = empty('sign', (0, 0, 2.52)); green = noisy(mat('green', rough=.34), (.010, .115, .075), (.013, .135, .09), scale=1.2, lo=.3, hi=.7); white = mat('white', (.93, .92, .86), .4)
    p = box((1.50, .045, 1.30), (0, 0, 0), green, root, .02); trim = mat('trim', (.93, .92, .86), .35)
    for z in (-.665, .665): box((1.56, .06, .035), (0, 0, z), trim, root, .008)
    for x in (-.765, .765): box((.035, .06, 1.36), (x, 0, 0), trim, root, .008)
    steel = mat('steel', (.6, .6, .6), .3, 1); top = 1.58
    for x in (-.55, .55):
        for k in range(20):
            z = .70 + k * .045; bpy.ops.mesh.primitive_torus_add(major_radius=.021, minor_radius=.0052, location=(x, 0, z), rotation=(math.pi / 2, 0, (k % 2) * math.pi / 2)); o = bpy.context.object; o.scale = (1, 1.35, 1); put(o, steel, root)
    box((1.3, .05, .04), (0, 0, 1.62), steel, root)
    area((-1.2, -3.2, 3.6), (0, 0, 2.5), 1.6, 34, (1, .97, .92)); area((1.8, -2.6, 1.2), (0, 0, 2.5), 1.6, 9, (1, .95, .9))
    N = 40
    for k in range(-4, N * 2 + 8):
        t = k / 2; c, w = 13.0, .20                                    # a push, then a damped swing about the half turn
        a = math.pi * (0 if t <= 0 else (1 - math.cos(math.pi * min(1, t / c))) / 2) + (0 if t <= c * .62 else .20 * math.sin((t - c * .62) * w) * math.exp(-(t - c * .62) * .085) * min(1, (t - c * .62) / 5) * (1 if t < N - 8 else max(0, (N - t) / 8)))
        root.rotation_euler = (.05 * math.sin(min(t, N) / N * 2 * math.pi) * (0 if t <= 0 or t >= N else 1) * (1 - max(0, t) / N), 0, a); root.keyframe_insert('rotation_euler', frame=t)
    linear(root); camera((0, -5.15, 1.50), (0, 0, 2.24), 62, .9, 5.2)
    x, z, y = .69, .59, .024; f = [(-x, -y, z), (x, -y, z), (x, -y, -z), (-x, -y, -z)]; b = [(x, y, z), (-x, y, z), (-x, y, -z), (x, y, -z)]
    return N, {'a': (root, f), 'b': (root, b)}, [(p, 0, green, white)]


def motel():
    """A roadside motel's sign at dusk. Units: metres. A truck goes by close to the lens; after it the board reads otherwise."""
    r = sky((.035, .055, .19), (.95, .30, .10), .75, .08, .50); e = r.color_ramp.elements.new(.24); e.color = (.42, .13, .22, 1)
    asphalt = noisy(mat('asphalt', rough=.32), (.018, .018, .022), (.06, .06, .065), scale=2, lo=.35, hi=.7, bump=.3, bscale=30, bdist=.02); bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 20, 0)); put(bpy.context.object, asphalt)
    hills = mat('hills', (.012, .012, .02), 1)
    for k in range(16): bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(-34 + k * 4.6, 70 + R.uniform(-4, 4), 0)); o = bpy.context.object; o.scale = (6, 2, R.uniform(2.2, 5.0)); put(o, hills)
    # the motel behind: a long low block with doors and lit windows
    wall = mat('mw', (.24, .17, .14), .8); roof = mat('roof', (.05, .03, .03), .8); box((30, 5, 3), (3, 17, 1.5), wall); box((31, 6.4, .25), (3, 16.6, 3.1), roof)
    warm = [mat('win%d' % k, emit=c, power=p) for k, (c, p) in enumerate([((1, .60, .22), 5), ((1, .72, .4), 3), ((.35, .5, 1), 2.2)])]; off = mat('off', (.02, .02, .03), .2); door = mat('door', (.03, .22, .25), .5)
    for k in range(9):
        x = -10 + k * 3; box((1.4, .06, 1.1), (x, 14.46, 1.6), R.choice(warm + [warm[0], off])); box((.9, .06, 2.05), (x + 1.35, 14.46, 1.05), door); bpy.ops.mesh.primitive_uv_sphere_add(radius=.10, location=(x + 1.35, 14.3, 2.45)); put(bpy.context.object, mat('lamp', emit=(1, .75, .4), power=60))
    pole = mat('pole', (.02, .018, .02), .9)
    for x, y in ((-6.5, 24), (6.2, 30)): cyl(.13, 10, (x, y, 5), pole); box((2.4, .12, .12), (x, y, 9.3), pole)
    for q in (-1, 0, 1): cyl(.022, 60, (0, 27 , 9.35 - .0), pole, rot=(0, math.pi / 2, math.atan2(6, 12.7) + q * .015))
    # the sign
    steel = mat('steel', (.10, .10, .11), .5, .6); red = noisy(mat('redp', rough=.4), (.20, .022, .018), (.33, .045, .03), scale=3, lo=.3, hi=.7); cream = mat('cream', (.75, .62, .42), .5)
    for x in (-.72, .72): box((.13, .13, 3.2), (x, .12, .2), steel)
    Z = 2.32; BW, BH = 2.02, 1.42; box((BW + .16, .30, BH + .16), (0, .10, Z), steel, bevel=.03)
    face = mat('face', (.9, .88, .8), .35, emit=(1, .90, .70), power=1.55); t = face.node_tree; n, l = t.nodes, t.links; tc = n.new('ShaderNodeTexCoord'); wv = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Generated'], wv.inputs[0])   # three tubes behind the plastic: brighter across them
    mth = n.new('ShaderNodeMath'); mth.operation = 'MULTIPLY'; mth.inputs[1].default_value = 6 * math.pi; l.new(wv.outputs[2], mth.inputs[0]); sn = n.new('ShaderNodeMath'); sn.operation = 'COSINE'; l.new(mth.outputs[0], sn.inputs[0]); mr = n.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -1; mr.inputs[3].default_value = 1.75; mr.inputs[4].default_value = 1.15; l.new(sn.outputs[0], mr.inputs[0]); l.new(mr.outputs[0], n['Principled BSDF'].inputs['Emission Strength'])
    p = box((BW, .02, BH), (0, -.055, Z), face); rail = mat('rail', (.50, .46, .38), .4)
    for k in range(5): box((BW, .018, .012), (0, -.07, Z - BH / 2 + .012 + k * (BH - .024) / 4), rail)
    # the head: a red panel with the word in tubes, a cream arrow edge with bulbs
    HZ = 3.62; box((2.18, .26, .84), (0, .10, HZ), red, bevel=.05); box((2.30, .20, .06), (0, .10, HZ + .45), cream, bevel=.02); box((2.30, .20, .06), (0, .10, HZ - .45), cream, bevel=.02)
    neon = mat('neon', emit=(.12, .85, 1), power=16); words('MOTEL', 'Montserrat-ExtraBold.ttf', .62, (0, -.075, HZ - .215), neon, .0115)
    bulb = mat('bulb', emit=(1, .66, .28), power=22)
    for k in range(15):
        for z in (HZ + .45, HZ - .45): bpy.ops.mesh.primitive_uv_sphere_add(radius=.026, location=(-1.08 + k * 2.16 / 14, -.02, z)); put(bpy.context.object, bulb)
    box((1.40, .20, .40), (0, .10, 1.30), steel, bevel=.03); nr = mat('neonr', emit=(1, .055, .03), power=15); words('NO VACANCY', 'Montserrat-ExtraBold.ttf', .185, (0, -.02, 1.235), nr, .0042)
    # the truck: close, dark, marker lights along its foot and top
    tr = empty('truck'); side = noisy(mat('side', rough=.42), (.50, .51, .53), (.70, .70, .70), scale=.9, detail=10, lo=.3, hi=.7, stretch=(.4, 1, 1.6)); box((9.0, .1, 3.9), (4.5, -2.6, 2.35), side, tr)
    rib = mat('rib', (.42, .43, .45), .4); stripe = mat('stripe', (.62, .07, .03), .45); box((9.0, .02, .34), (4.5, -2.655, 1.62), stripe, tr); box((9.0, .02, .10), (4.5, -2.655, 1.30), stripe, tr)
    area((-1.0, -7.4, 3.6), (0, -2.6, 2.2), 2.2, 34, (.55, .66, 1)); area((2.4, -6.6, .8), (0, -2.6, 1.6), 1.0, 12, (1, .62, .35))      # the street's own light on its side
    for k in range(19): box((.03, .03, 3.9), (.25 + k * .48, -2.665, 2.35), rib, tr)
    amber = mat('amber', emit=(1, .35, .04), power=45)
    for k in range(7): box((.14, .04, .05), (.3 + k * 1.4, -2.68, .72), amber, tr); box((.14, .04, .05), (.3 + k * 1.4, -2.68, 4.0), amber, tr)
    N = 18; k0, k1 = 2.0, -11.6
    for k in range(-4, N * 2 + 8): t = k / 2; tr.location = (k0 + (k1 - k0) * t / (N - 1), 0, 0); tr.keyframe_insert('location', frame=t)
    linear(tr); camera((.0, -5.9, 1.45), (0, 0, 2.42), 50, 2.2, 5.95)
    x, z = BW / 2 - .05, BH / 2 - .015; g = empty('g')
    return N, {'a': (g, [(-x, -.075, Z + z), (x, -.075, Z + z), (x, -.075, Z - z), (-x, -.075, Z - z)]), 'edge': (tr, [(0, -2.66, 4.3), (9, -2.66, 4.3), (9, -2.66, .4), (0, -2.66, .4)])}, []


SCENES = dict(deck=deck, chalk=chalk, aisle=aisle, motel=motel)


def main():
    name, out = sys.argv[1], sys.argv[2]; opt = lambda k, d: type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
    os.makedirs(out, exist_ok=True); s = reset(opt('--spp', 96), opt('--scale', 1.0)); n, panels, swap = SCENES[name](); cam = s.camera
    which = [int(x) for x in opt('--frames', '').split(',') if x] or list(range(n)); half = 'half' in sys.argv
    meta = dict(scene=name, frames=n, w=W, h=H, sub=SUB, panels={k: [] for k in panels}, ink=[r % n for r in REFS[name]])
    for f in range(n):
        for k, (ob, cs) in panels.items():
            row = []
            for q in range(SUB):
                t = f + SHUTTER * (q / (SUB - 1) - .5); s.frame_set(int(math.floor(t)), subframe=t - math.floor(t)); bpy.context.view_layer.update()
                row.append([[round(v.x * W, 2), round((1 - v.y) * H, 2)] for v in (world_to_camera_view(s, cam, ob.matrix_world @ Vector(c)) for c in cs)])
            meta['panels'][k].append(row)
    json.dump(meta, open(os.path.join(out, 'meta.json'), 'w'))
    for kind in ('base', 'ink'):
        for ob, slot, a, b in swap: ob.data.materials[slot] = a if kind == 'base' else b
        for f in (which if kind == 'base' else [r for r in meta['ink'] if r in which]):
            p = os.path.join(out, '%s_%03d.png' % (kind, f))
            if os.path.exists(p) and '--resume' in sys.argv: continue
            s.frame_set(f); s.render.filepath = p; bpy.ops.render.render(write_still=True)


if __name__ == '__main__': main()
