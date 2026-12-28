"""The still toy, drawn once in Blender (needs bpy; not run at night, its pictures are in studio/toys/plates/):

    python plate.py OUT.png WIDTH SAMPLES LOOK [down]          (down: the button pressed in)

Everything but the rings, the bubbles and the light that moves. 1 unit = a ring's radius; x right, y up, z towards us; the camera is toys_video.CAM.
A water toy of our own shape: no name on it, nobody's logo, no character."""
import math, os, random, sys
import numpy as np, bpy, bmesh
from mathutils import Vector

OUT, WID, SPP, LOOK = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; DOWN = 'down' in sys.argv
LOOKS = {'sun': dict(body='#ffb400', button='#e8402c', peg='#fbf7ee', floor='#17a3b8', cap='#f4f1e8', leaf=((.10, .30, .05), (.42, .62, .14), (.95, .86, .45))),
         'pink': dict(body='#ee5f8f', button='#ffd23e', peg='#fbf7ee', floor='#6a4fc0', cap='#fbf3ea', leaf=((.16, .22, .40), (.62, .52, .62), (1.0, .80, .62)))}; K = LOOKS[LOOK]
B = lambda x, y, z: (x, -z, y)                                               # the toy's axes -> Blender's


def lin(c): return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))


def mat(name, col, rough=.3, coat=0.0, sss=0.0, bump=None, glow=0.0, dirt=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; I = nt.nodes['Principled BSDF'].inputs; c = lin(col) if isinstance(col, str) else col; I['Base Color'].default_value = (*c, 1); I['Roughness'].default_value = rough; I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .06
    if sss: I['Subsurface Weight'].default_value = sss; I['Subsurface Radius'].default_value = (.5, .28, .12); I['Subsurface Scale'].default_value = .5
    if glow: I['Emission Color'].default_value = (*c, 1); I['Emission Strength'].default_value = glow
    tc = N('ShaderNodeTexCoord')
    if dirt:
        n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.1; n.inputs['Detail'].default_value = 9; n.inputs['Roughness'].default_value = .75; L(tc.outputs['Object'], n.inputs['Vector']); r = N('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .35; r.inputs['From Max'].default_value = .7; r.inputs['To Min'].default_value = rough; r.inputs['To Max'].default_value = rough + dirt; L(n.outputs[0], r.inputs[0]); L(r.outputs[0], I['Roughness'])
    if bump: n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bump[0]; n.inputs['Detail'].default_value = 5; mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = bump[2] if len(bump) > 2 else (1, 1, 1); L(tc.outputs['Object'], mp.inputs[0]); L(mp.outputs[0], n.inputs['Vector']); b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = bump[1]; b.inputs['Distance'].default_value = .05; L(n.outputs[0], b.inputs['Height']); L(b.outputs[0], I['Normal'])
    return m


def obj(bm, m, loc=(0, 0, 0), smooth=True):
    me = bpy.data.meshes.new('m'); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.smooth = smooth
    bm.to_mesh(me); bm.free(); me.materials.append(m); o = bpy.data.objects.new('o', me); bpy.context.scene.collection.objects.link(o); o.location = loc; return o


def slab(w, h, d, r, m, at, e=.12, taper=0.0):
    """A box with round corners seen from the front (radius r) and soft front and back edges (e); taper: wider at the foot."""
    bm = bmesh.new(); pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)): pts += [(cx + r * math.cos(math.radians(a0 + 90 * k / 10)), cy + r * math.sin(math.radians(a0 + 90 * k / 10))) for k in range(11)]
    rows = []; prof = [(e * (1 - math.sin(math.pi / 2 * k / 5)), d / 2 - e * (1 - math.cos(math.pi / 2 * k / 5))) for k in range(6)]; prof = [(i, z) for i, z in prof]; prof = prof + [(i, -z) for i, z in prof[::-1]]
    for ins, z in prof:
        kx, ky = 1 - 2 * ins / w, 1 - 2 * ins / h; rows.append([bm.verts.new(B(x * kx * (1 + taper * (h / 2 - y) / h), y * ky, z)) for x, y in pts])
    n = len(pts)
    for a, b in zip(rows, rows[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(rows[0]); bm.faces.new(rows[-1][::-1]); return obj(bm, m, B(*at))


def lathe(prof, m, at, front=False, n=64):
    """Turned round the up axis; front: round the axis that points at us."""
    bm = bmesh.new(); R = []
    for r, z in prof: R.append([bm.verts.new(B(r * math.cos(6.28318 * k / n), r * math.sin(6.28318 * k / n), z) if front else B(r * math.cos(6.28318 * k / n), z, r * math.sin(6.28318 * k / n))) for k in range(n)] if r > 1e-5 else [bm.verts.new(B(0, 0, z) if front else B(0, z, 0))])
    for a, b in zip(R, R[1:]):
        for k in range(n):
            q = []
            for v in (a[k % len(a)], a[(k + 1) % len(a)], b[(k + 1) % len(b)], b[k % len(b)]):
                if v not in q: q.append(v)
            if len(q) > 2: bm.faces.new(q)
    return obj(bm, m, B(*at))


bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'; c = S.cycles; c.device = 'CPU'; c.samples = SPP; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 9; c.transmission_bounces = 7; c.transparent_max_bounces = 14; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.caustics_refractive = False; c.caustics_reflective = False; c.sample_clamp_indirect = 5
S.render.resolution_x, S.render.resolution_y = WID, WID * 16 // 9; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_depth = '8'; S.view_settings.view_transform = 'Filmic'; S.view_settings.look = 'High Contrast'; S.view_settings.exposure = .35
HT, W2, D2 = 10.2, 4.05, 1.36
body = mat('body', K['body'], .27, .5, .12, dirt=.22, bump=(60, .03)); cap = mat('cap', K['cap'], .3, .4, .1); btn = mat('btn', K['button'], .24, .7, .1, dirt=.12); pegm = mat('peg', K['peg'], .3, .3, .35); flo = mat('floor', K['floor'], .4, .2, .2)
# the foot: a wide soft box, a step on top, a ring round the button, two grooves
slab(10.5, 4.3, 4.6, 1.0, body, (0, -2.75, 0), .34, .05); slab(9.7, .62, 3.9, .28, body, (0, -.34, 0), .16)
BX, BY = 2.75, -2.75; lathe([(1.42, 0), (1.62, .02), (1.70, .10), (1.70, .20), (1.62, .28), (1.48, .30), (1.36, .24), (1.32, .1), (1.32, -.2)], body, (BX, BY, 2.24), True)
z = -.42 if DOWN else 0; lathe([(0, .62 + z), (.55, .60 + z), (.92, .52 + z), (1.12, .38 + z), (1.22, .18 + z), (1.24, -.4 + z)], btn, (BX, BY, 2.3), True)
for k in range(3): slab(3.9, .17, .16, .08, body, (-2.35, -2.2 - .55 * k, 2.30), .07)
# the lid and its plug
slab(9.7, 1.05, 3.9, .42, body, (0, HT + 1.12, 0), .2); lathe([(0, .52), (.62, .5), (.78, .42), (.82, .28), (.82, -.2)], cap, (-3.0, HT + 1.62, 0))
# the floor of the tank: a low mound with a hole, two pegs with a foot
slab(8.1, .5, 2.7, .2, flo, (0, -.25, 0), .08); lathe([(.24, .02), (.28, .12), (.42, .16), (.75, .10), (1.15, .02), (1.25, -.05)], flo, (0, 0, 0)); lathe([(0, .02), (.24, .02)], mat('dark', '#06323a', .9), (0, 0, 0))
for x, h in ((-1.85, 2.9), (1.85, 3.7)): lathe([(0, h + .17)] + [(.17 * math.sin(a * math.pi / 16), h + .17 * math.cos(a * math.pi / 16)) for a in range(1, 9)] + [(.17, .3), (.22, .14), (.42, .05), (.55, .0)], pegm, (x, 0, 0))
# the clear box: solid sides that bend the light, thin front and back
gl = bpy.data.materials.new('gl'); gl.use_nodes = True; nt = gl.node_tree; I = nt.nodes['Principled BSDF'].inputs; I['Transmission Weight'].default_value = 1; I['Roughness'].default_value = .03; I['IOR'].default_value = 1.42; I['Base Color'].default_value = (.93, .98, .98, 1)
for s in (-1, 1): slab(.42, HT + .95, 3.3, .1, gl, (s * (W2 + .23), HT / 2 + .25, 0), .1)
def pane(name, z, y0, y1, col, a, x=W2 + .02):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF']); t = nt.nodes.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (*col, 1); g = nt.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = .04; mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = a; nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(g.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], nt.nodes['Material Output'].inputs[0])
    bm = bmesh.new(); bm.faces.new([bm.verts.new(B(*p)) for p in ((-x, y0, z), (x, y0, z), (x, y1, z), (-x, y1, z))]); return obj(bm, m)
pane('back', -D2 - .1, 0, HT + .7, (.96, .985, .99), .05); pane('w1', -D2 + .05, 0, HT, (.36, .80, .94), .0); pane('w2', D2 - .05, 0, HT, (.86, .97, .98), .0); pane('front', D2 + .1, 0, HT + .7, (.98, .99, .99), .035)
# the top of the water: a bright line, a little higher at the sides
bm = bmesh.new(); xs = np.linspace(-W2, W2, 60); ed = lambda x: HT + .10 * math.exp(-(W2 - abs(x)) * 5); r0 = [bm.verts.new(B(x, ed(x), D2)) for x in xs]; r1 = [bm.verts.new(B(x, ed(x) + .02, -D2)) for x in xs]
for a in range(59): bm.faces.new((r0[a], r0[a + 1], r1[a + 1], r1[a]))
wm = mat('surf', (.75, .93, .97), .05); wm.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = .9; obj(bm, wm)
# the sill, the window behind it, and a garden nobody looks at
sill = mat('sill', '#efe7da', .45, .15, bump=(3, .12, (1, 9, 9)), dirt=.2); slab(60, .8, 22, .1, sill, (0, -5.32, -2), .1)
fr = mat('frame', '#f3ede2', .5); slab(.95, 40, .8, .1, fr, (-7.2, 10, -13), .1); slab(.95, 40, .8, .1, fr, (6.9, 10, -13), .1); slab(60, 2.2, 1.0, .1, fr, (0, -4.6, -13), .1)
rg = np.random.default_rng(8); h, w = 640, 512; a, b_, cc = [np.array(x, np.float32) for x in K['leaf']]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); sunny = np.exp(-(((xx - 90) / 190) ** 2 + ((yy - 470) / 170) ** 2))[..., None]; im = a * (.35 + .9 * (yy / h)[..., None]) + cc * 1.5 * sunny
for k in range(300):                                                            # leaves out of focus: small and dim low down, bright where the sun comes through
    x, y, r = rg.uniform(0, w), rg.uniform(0, h), rg.uniform(7, 21); s_ = float(sunny[int(y), int(x), 0]); d = np.hypot(xx - x, yy - y); t = rg.random(); col = (a * rg.uniform(.3, 1.6) if t < .55 else b_ * rg.uniform(.35, 1.0)) * (1 + 1.2 * s_) if t < .86 - .3 * s_ else cc * rg.uniform(.7, 1.7) * (.35 + 1.6 * s_); al = np.clip((r - d) / 5 + .5, 0, 1)[..., None] * rg.uniform(.25, .6); im = im * (1 - al) + col * al
k_ = np.exp(-np.linspace(-2.2, 2.2, 17) ** 2); k_ /= k_.sum(); im = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 8, mode='edge'), k_, 'valid'), 0, im); im = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 8, mode='edge'), k_, 'valid'), 1, im)
I_ = bpy.data.images.new('garden', w, h, float_buffer=True); I_.pixels.foreach_set(np.concatenate([im, np.ones((h, w, 1), np.float32)], 2).astype(np.float32).ravel()); gm = bpy.data.materials.new('garden'); gm.use_nodes = True; nt = gm.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = I_; e = nt.nodes.new('ShaderNodeEmission'); e.inputs[1].default_value = 1.5; nt.links.new(t.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], nt.nodes['Material Output'].inputs[0])
me = bpy.data.meshes.new('g'); me.from_pydata([B(-24, -13, -26), B(24, -13, -26), B(24, 40, -26), B(-24, 40, -26)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(); [setattr(uv.data[k], 'uv', v) for k, v in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; me.materials.append(gm); o = bpy.data.objects.new('g', me); S.collection.objects.link(o)
def light(kind, at, energy, col, size=5, to=(0, 4, 0)): l = bpy.data.lights.new('l', kind); l.energy = energy; l.color = col; o = bpy.data.objects.new('l', l); S.collection.objects.link(o); o.location = B(*at); o.rotation_euler = (Vector(B(*at)) - Vector(B(*to))).to_track_quat('Z', 'Y').to_euler(); (setattr(l, 'size', size) if kind == 'AREA' else setattr(l, 'angle', .03)); return o
light('SUN', (-9, 16, -11), 6.0, (1, .82, .56)); light('AREA', (-13, 15, 15), 5200, (1, .86, .66), 6); light('AREA', (16, 3, 16), 900, (.72, .84, 1), 10)
wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.62, .72, .85, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .35
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co; cam.sensor_fit = 'VERTICAL'; cam.angle = 2 * math.atan(9.9 / 48); co.location = B(0, 4.35, 48); co.rotation_euler = (math.radians(90), 0, 0)      # 19.8 units high at z = 0
if DOWN: S.render.use_border = True; S.render.use_crop_to_border = False; S.render.border_min_x, S.render.border_max_x, S.render.border_min_y, S.render.border_max_y = .56, .93, .02, .22
S.render.filepath = OUT; bpy.ops.render.render(write_still=True)
