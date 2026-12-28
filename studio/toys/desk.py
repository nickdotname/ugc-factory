"""The still desk for `bands`, drawn in Blender (needs bpy; not run at night, its pictures are in studio/toys/plates/):

    python desk.py OUT_PREFIX WIDTH SAMPLES          -> PREFIX_sun.png, PREFIX_shade.png (the same without the sun), PREFIX_depth.png (how far every point is)

x right, y away from us, z up, the desk is z = 0; the camera is bands.CAM. A cup of crayons, a sheet of squared paper, a pencil, a rubber: no name on anything."""
import math, sys
import numpy as np, bpy, bmesh
from mathutils import Vector

OUT, WID, SPP = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); CUP = (0, 3.9, 1.3, 3.3); PITCH = math.radians(40); DIST = 40.0; HALF = 7.25
def lin(c): return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))


def mat(name, col, rough=.4, coat=0.0, bump=None, two=None, sss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; I = nt.nodes['Principled BSDF'].inputs; I['Base Color'].default_value = (*lin(col), 1); I['Roughness'].default_value = rough; I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .1
    if sss: I['Subsurface Weight'].default_value = sss; I['Subsurface Radius'].default_value = (.2, .1, .05)
    tc = N('ShaderNodeTexCoord')
    def noise(s, st, d=6): mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = st; n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = d; n.inputs['Roughness'].default_value = .62; n.inputs['Distortion'].default_value = .5; L(tc.outputs['Object'], mp.inputs[0]); L(mp.outputs[0], n.inputs['Vector']); return n
    if two: n = noise(two[1], two[2]); r = N('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position, e[1].position = .36, .66; e[0].color = (*lin(col), 1); e[1].color = (*lin(two[0]), 1); L(n.outputs[0], r.inputs[0]); L(r.outputs[0], I['Base Color'])
    if bump: n = noise(bump[0], bump[2]); b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = bump[1]; b.inputs['Distance'].default_value = .03; L(n.outputs[0], b.inputs['Height']); L(b.outputs[0], I['Normal'])
    return m


def obj(bm, m, loc=(0, 0, 0), rot=(0, 0, 0)):
    me = bpy.data.meshes.new('m'); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.smooth = True
    bm.to_mesh(me); bm.free(); me.materials.append(m); o = bpy.data.objects.new('o', me); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; return o


def lathe(prof, m, loc=(0, 0, 0), rot=(0, 0, 0), n=72):
    bm = bmesh.new(); R = [[bm.verts.new((r * math.cos(math.tau * k / n), r * math.sin(math.tau * k / n), z)) for k in range(n)] if r > 1e-5 else [bm.verts.new((0, 0, z))] for r, z in prof]
    for a, b in zip(R, R[1:]):
        for k in range(n):
            q = []
            for v in (a[k % len(a)], a[(k + 1) % len(a)], b[(k + 1) % len(b)], b[k % len(b)]):
                if v not in q: q.append(v)
            if len(q) > 2: bm.faces.new(q)
    return obj(bm, m, loc, rot)


def box(sx, sy, sz, m, loc, rot=(0, 0, 0), b=.05):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts); bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b, segments=4, profile=.5, affect='EDGES'); return obj(bm, m, loc, rot)


bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'; c = S.cycles; c.device = 'CPU'; c.samples = SPP; c.use_adaptive_sampling = True; c.adaptive_threshold = .015; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 5; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 5
S.render.resolution_x, S.render.resolution_y = WID, WID * 16 // 9; S.render.image_settings.file_format = 'PNG'; S.view_settings.view_transform = 'Filmic'; S.view_settings.look = 'Medium High Contrast'; S.view_settings.exposure = .25
desk = mat('desk', '#a9652f', .38, .25, (2.2, .10, (1, 9, 1)), ('#cf9150', 1.1, (.55, 6.5, 1))); box(30, 30, 1, desk, (0, 0, -.51), (0, 0, .02), .02)
# squared paper
m = mat('paper', '#f7f3e8', .75, bump=(1.4, .10, (1, 1, 1))); nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; tc = N('ShaderNodeTexCoord'); sx = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sx.inputs[0]); prev = None
for ax in (0, 1):
    a = N('ShaderNodeMath'); a.operation = 'PINGPONG'; a.inputs[1].default_value = .225; L(sx.outputs[ax], a.inputs[0]); b = N('ShaderNodeMath'); b.operation = 'LESS_THAN'; b.inputs[1].default_value = .0075; L(a.outputs[0], b.inputs[0]); prev = b if prev is None else prev
    if ax: mx = N('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L(prev.outputs[0], mx.inputs[0]); L(b.outputs[0], mx.inputs[1])
cm = N('ShaderNodeMix'); cm.data_type = 'RGBA'; cm.inputs['A'].default_value = (*lin('#f7f3e8'), 1); cm.inputs['B'].default_value = (*lin('#a9c4dd'), 1); L(mx.outputs[0], cm.inputs['Factor']); L(cm.outputs['Result'], nt.nodes['Principled BSDF'].inputs['Base Color'])
g = bmesh.new(); bmesh.ops.create_grid(g, x_segments=90, y_segments=110, size=.5); bmesh.ops.scale(g, vec=(7.9, 9.4, 1), verts=g.verts)
for v in g.verts: k = max(0, v.co.x - 2.9) * max(0, -v.co.y - 3.3); v.co.z = .012 + .10 * k
obj(g, m, (.05, -2.0, 0), (0, 0, .045))
# the cup: enamel, a dark rim, crayons
x, y, R, H = CUP; tin = mat('tin', '#eef0ea', .22, .6); lathe([(0, .02), (R - .08, .02), (R - .02, .06), (R, .14), (R, H - .06), (R + .035, H - .02), (R + .03, H + .03), (R - .03, H + .04), (R - .06, H - .02), (R - .06, .2), (0, .2)], tin, (x, y, 0)); rim = mat('rim', '#27407c', .25, .6); lathe([(R - .035 + .05 * math.cos(a * math.tau / 14), H + .01 + .05 * math.sin(a * math.tau / 14)) for a in range(15)], rim, (x, y, 0))
rg = np.random.default_rng(6); cols = ['#d8352b', '#f08a1d', '#f4c81f', '#3f9d3c', '#2f77c9', '#7f49a8', '#e36a9c', '#6b4327', '#20a59b', '#f2efe6', '#e2571e']; at = [(0, 0)] + [(.60 * math.cos(a), .60 * math.sin(a)) for a in np.linspace(.3, .3 + math.tau, 6, endpoint=False)] + [(.98 * math.cos(a), .98 * math.sin(a)) for a in np.linspace(0, math.tau, 9, endpoint=False)]
for k, (u, v) in enumerate(at):
    q = cols[k % len(cols)]; wax = mat('wax%d' % k, q, .5, .1, sss=.15); d = tuple(min(1, w * 1.0) for w in lin(q)); h = H + rg.uniform(-.05, .55); lathe([(.215, 0), (.215, h - .30), (.20, h - .28), (.20, h - .16), (.10, h + .20), (.075, h + .24), (0, h + .25)], wax, (x + u * .92, y + v * .92, .25), (rg.uniform(-.03, .03), rg.uniform(-.03, .03), 0), 24)
# a pencil and a rubber at the edge
w6 = mat('yel', '#f0b21c', .3, .5); wood = mat('cone', '#e3bd86', .6); led = mat('led', '#2b2b30', .4); r90 = (0, math.radians(90), 1.36); lathe([(0, 0), (.17, 0), (.17, 5.2)], w6, (3.75, -6.7, .17), r90, 6); lathe([(.17, 5.2), (.05, 5.75)], wood, (3.75, -6.7, .17), r90, 6); lathe([(.05, 5.75), (0, 5.92)], led, (3.75, -6.7, .17), r90, 6)
box(1.5, .8, .42, mat('rub', '#ee8fa6', .8, sss=.2), (-3.35, 4.6, .21), (0, 0, .5), .1)
# light: a low sun through a window with one bar, a wide soft sky
def light(kind, at, e, col, size=5): l = bpy.data.lights.new('l', kind); l.energy = e; l.color = col; o = bpy.data.objects.new('l', l); S.collection.objects.link(o); o.location = at; o.rotation_euler = Vector(at).to_track_quat('Z', 'Y').to_euler(); (setattr(l, 'size', size) if kind == 'AREA' else setattr(l, 'angle', .022)); return o
SUN = Vector((-1.05, .62, 1.15)).normalized(); sun = light('SUN', tuple(SUN * 20), 4.6, (1, .84, .62)); light('AREA', (-9, 9, 13), 900, (.86, .93, 1), 9); light('AREA', (9, -7, 15), 420, (1, .93, .86), 12)
wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.70, .78, .92, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .42
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co; cam.sensor_fit = 'VERTICAL'; cam.angle = 2 * math.atan(HALF / DIST); co.location = (0, -DIST * math.sin(PITCH), DIST * math.cos(PITCH)); co.rotation_euler = (PITCH, 0, 0)
S.render.filepath = OUT + '_sun.png'; bpy.ops.render.render(write_still=True); sun.data.energy = 0; S.render.filepath = OUT + '_shade.png'; bpy.ops.render.render(write_still=True)
dg = bpy.context.evaluated_depsgraph_get(); w, h = 540, 960; Z = np.zeros((h, w), np.uint16); e = co.location; X = Vector((1, 0, 0)); U = Vector((0, math.cos(PITCH), math.sin(PITCH))); F = -e.normalized()
for j in range(h):
    for i in range(w):
        d = (F * DIST + X * (((i + .5) / w * 2 - 1) * HALF * 9 / 16) + U * ((1 - (j + .5) / h * 2) * HALF)).normalized(); r = S.ray_cast(dg, e, d); Z[j, i] = int(min(65535, ((r[1] - e).length - 30) * 3000)) if r[0] else 65535
import zlib, struct
raw = b''.join(b'\0' + Z[j].astype('>u2').tobytes() for j in range(h)); ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d)); open(OUT + '_depth.png', 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 16, 0, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))
