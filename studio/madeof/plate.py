"""The rooms, rendered once in Blender (Cycles) and kept in studio/madeof/plates; the nightly renderer never needs bpy.

    python studio/madeof/plate.py OUT.png ROOM ASPECT PASS SCALE SAMPLES

ROOM one of ROOMS; ASPECT the picture's w/h; PASS `room` (white canvas, empty jars), or `white` / `black` (the same with
each jar full of matte white or black powder: the difference of the two is how light falls on powder behind that glass,
the black one alone is the glass's own reflections). SCALE 1 = 1080x1920."""
import math, os, sys, random
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo as G

ROOMS = {
    # wall, table, sun colour, sun strength, sun direction (x, y, z it travels), sky colour, sky strength
    'morning': dict(wall=(.50, .47, .40), wood=((.30, .165, .075), (.17, .085, .035)), sun=(1, .82, .60), sp=5.2, dir=(.80, .62, -.52), sky=(.72, .84, 1), fill=17),
    'evening': dict(wall=(.17, .215, .25), wood=((.20, .10, .045), (.10, .045, .02)), sun=(1, .60, .30), sp=6.4, dir=(.86, .60, -.36), sky=(.62, .76, 1), fill=17),
    'studio': dict(wall=(.16, .19, .135), wood=((.33, .21, .11), (.20, .115, .055)), sun=(1, .88, .72), sp=4.2, dir=(.74, .66, -.60), sky=(.86, .92, 1), fill=22),
}
out, room, aspect, what, scale, spp = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4], float(sys.argv[5]), int(sys.argv[6])
R = ROOMS[room]
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; C = S.collection


def mat(name, col=None, rough=.6, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    if col: b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    for k, v in kw.items(): b.inputs[k.replace('_', ' ')].default_value = v
    return m, m.node_tree, b


def obj(name, verts, faces, m, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update(); o = bpy.data.objects.new(name, me); C.objects.link(o)
    me.materials.append(m)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o


def box(name, c, s, m, rot=(0, 0, 0), bevel=.003):
    x, y, z = (q / 2 for q in s); v = [(a * x, b * y, d * z) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]
    o = obj(name, v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m); o.location = c; o.rotation_euler = rot
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3
    return o


def lathe(name, prof, m, at=(0, 0, 0), n=96):
    v, f = [], []; k = len(prof)
    for i in range(n):
        a = 2 * math.pi * i / n; v += [(r * math.cos(a), r * math.sin(a), z) for r, z in prof]
    for i in range(n):
        for j in range(k - 1): a, b = i * k + j, ((i + 1) % n) * k + j; f.append((a, b, b + 1, a + 1))
    o = obj(name, v, f, m, True); o.location = at
    bm_fix(o); return o


def bm_fix(o):
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free()


def wood(name, light, dark, sc=(1.2, 14, 14), rough=.42, rot=0.0):
    m, t, b = mat(name, light, rough); n = t.nodes; l = t.links
    tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = sc; mp.inputs['Rotation'].default_value = (0, 0, rot)
    no = n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 3.2; no.inputs['Detail'].default_value = 9; no.inputs['Distortion'].default_value = 1.1
    r = n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .33; r.color_ramp.elements[1].position = .68
    r.color_ramp.elements[0].color = (*dark, 1); r.color_ramp.elements[1].color = (*light, 1)
    bu = n.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .18; bu.inputs['Distance'].default_value = .002
    l.new(tc.outputs['Object'], mp.inputs[0]); l.new(mp.outputs[0], no.inputs['Vector']); l.new(no.outputs['Fac'], r.inputs[0]); l.new(r.outputs[0], b.inputs['Base Color'])
    l.new(no.outputs['Fac'], bu.inputs['Height']); l.new(bu.outputs[0], b.inputs['Normal']); return m


# ---- the room
wm, t, b = mat('wall', R['wall'], .9); no = t.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 5; no.inputs['Detail'].default_value = 12
bu = t.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .35; bu.inputs['Distance'].default_value = .012
t.links.new(no.outputs['Fac'], bu.inputs['Height']); t.links.new(bu.outputs[0], b.inputs['Normal'])
box('wall', (0, 1.02, .6), (6, .1, 5), wm, bevel=0)
tab = wood('table', *R['wood'])
for k in range(5): box('plank%d' % k, (0, -.53 + .262 * k, -.02), (2.6, .2605, .04), tab, bevel=.002).data.transform(__import__('mathutils').Matrix.Translation((0, 0, 0)))
box('apron', (0, -.62, -.10), (2.5, .03, .12), tab)
ease = wood('easel', (.42, .27, .14), (.27, .155, .07), (14, 14, 1.4))
cw, ch = G.canvas(aspect); L = G.LEAN; up = Vector((0, math.sin(L), math.cos(L))); base = Vector((0, G.CANVAS_Y, G.CANVAS_Z))
flat = wood('ledge', (.42, .27, .14), (.27, .155, .07), (1.4, 14, 14))
box('ledge', base + Vector((0, .0, -.014)), (min(cw + .06, .66), .062, .026), flat)
for s in (-1, 1):
    a, z = Vector((s * .30, G.CANVAS_Y + .015, .0)), base + up * (ch + .02) + Vector((s * .05, .05, 0)); d = z - a
    o = box('leg', (a + z) / 2, (.03, .022, d.length), ease); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
o = box('mast', base + up * (ch / 2 - .06) + Vector((0, .045, 0)), (.045, .02, ch + .32), ease, (-L, 0, 0))
box('clamp', base + up * (ch + .012) + Vector((0, .012, 0)), (.07, .05, .024), ease, (-L, 0, 0))
cm, _, _ = mat('canvas', (.8, .8, .8), 1.0, Specular_IOR_Level=0.0)
box('canvas', base + up * ch / 2 + Vector((0, G.DEEP / 2, 0)), (cw, G.DEEP, ch), cm, (-L, 0, 0), bevel=.0015)
# ---- the jars
glass, _, _ = mat('glass', (.97, 1, .985), 0.0, Transmission_Weight=1.0, IOR=1.47)
paper, _, _ = mat('paper', (.80, .74, .61), .9, Specular_IOR_Level=.1)
powder, _, _ = mat('powder', (.8, .8, .8) if what == 'white' else (0, 0, 0), 1.0, Specular_IOR_Level=0.0)
r, w, h = G.JAR_R, G.WALL, G.SHOULDER
prof = [(0, 0), (r - .006, 0), (r - .0015, .0015), (r, .006), (r, h), (r - .004, h + .010), (G.NECK_R + .004, h + .021), (G.NECK_R + .002, h + .026), (G.NECK_R + .002, G.TOP - .008),
        (G.NECK_R + .0055, G.TOP - .006), (G.NECK_R + .0055, G.TOP - .001), (G.NECK_R + .003, G.TOP), (G.NECK_R - .001, G.TOP - .001), (G.NECK_R - .0015, h + .026), (r - .007, h + .012),
        (r - w, h), (r - w, G.BASE + .004), (r - w - .004, G.BASE), (0, G.BASE)]
for j in range(G.JARS):
    at = (G.jar_x(j), G.JAR_Y, 0.0006); lathe('jar%d' % j, prof, glass, at)
    a0 = G.LABEL[2]; n = 24; vs, fs = [], []
    for i in range(n + 1):
        a = -a0 + 2 * a0 * i / n; rr = r + .0006; vs += [(rr * math.sin(a), -rr * math.cos(a), G.LABEL[0]), (rr * math.sin(a), -rr * math.cos(a), G.LABEL[1])]
        if i: k = 2 * i; fs.append((k - 2, k, k + 1, k - 1))
    o = obj('label%d' % j, vs, fs, paper, True); o.location = at
    if what in ('white', 'black'):
        rr = r - w - .0004; lathe('fill%d' % j, [(0, G.BASE + .0004), (rr - .004, G.BASE + .0004), (rr, G.BASE + .0045), (rr, h - .001), (0, h - .001)], powder, at)
# ---- things of the trade, out of the way
cer, _, _ = mat('pot', (.55, .47, .36), .35); br, _, _ = mat('bristle', (.12, .07, .03), .8); hnd, _, _ = mat('handle', (.32, .06, .03), .25); met, _, _ = mat('ferrule', (.7, .7, .7), .25, Metallic=1.0)
lathe('pot', [(0, 0), (.05, 0), (.058, .03), (.052, .11), (.056, .13), (.052, .13), (.047, .11), (.05, .03), (0, .01)], cer, (.395, .38, 0))
rnd = random.Random(4)
def brush(a, z, k):
    d = (z - a).normalized(); q = d.to_track_quat('Z', 'Y').to_euler(); ln = (z - a).length
    for m, p, l_ in ((hnd if k % 2 else ease, [(0, 0), (.003, .0), (.0055, .5 * ln), (.004, .8 * ln), (0, .8 * ln)], 0), (met, [(0, .8 * ln), (.0045, .8 * ln), (.0055, .89 * ln), (0, .89 * ln)], 0), (br, [(0, .89 * ln), (.0055, .89 * ln), (.0075, .94 * ln), (.001, ln), (0, ln)], 0)):
        o = lathe('b', p, m, a, 20); o.rotation_euler = q
for k in range(7): x = rnd.uniform(-.03, .03); brush(Vector((.395 + x, .38 + rnd.uniform(-.02, .02), .02)), Vector((.395 + x * 3.6, .38 + rnd.uniform(-.05, .05), .30 + rnd.uniform(0, .09))), k)
brush(Vector((-.33, -.36, .007)), Vector((-.02, -.39, .007)), 1); brush(Vector((.12, -.395, .007)), Vector((.36, -.345, .007)), 2)
# ---- light: the sun through a real window frame out of shot, the sky through the same window, a soft fill
fm, _, _ = mat('frame', (.02, .02, .02), 1.0)
d = Vector(R['dir']).normalized(); tgt = Vector((.0, .5, .60)); c = tgt - d * 2.3
u = d.cross(Vector((0, 0, 1))).normalized(); v = u.cross(d)
def slab(a0, a1, b0, b1): obj('g', [tuple(c + u * p + v * q) for p, q in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))], [(0, 1, 2, 3)], fm).visible_camera = False
ww, wh = .52, .60
slab(-6, -ww, -6, 6); slab(ww, 6, -6, 6); slab(-ww, ww, wh, 6); slab(-ww, ww, -6, -wh)
slab(-.022, .022, -wh, wh); slab(-ww, ww, .33, .36); slab(-ww, ww, -.40, -.37)
sl = bpy.data.lights.new('sun', 'SUN'); sl.energy = R['sp']; sl.color = R['sun']; sl.angle = .010; so = bpy.data.objects.new('sun', sl); so.rotation_euler = (-d).to_track_quat('Z', 'Y').to_euler(); C.objects.link(so)
def area(at, to, sx, sy, p, col):
    a = bpy.data.lights.new('a', 'AREA'); a.shape = 'RECTANGLE'; a.size = sx; a.size_y = sy; a.energy = p; a.color = col
    o = bpy.data.objects.new('a', a); o.location = at; o.rotation_euler = (Vector(at) - Vector(to)).to_track_quat('Z', 'Y').to_euler(); C.objects.link(o)
area((-1.5, -.9, 1.25), (0, .1, .4), .9, 1.5, R['fill'], R['sky']); area((-.75, -1.45, .50), (.05, -.15, .10), .55, .55, R['fill'] * .85, (1, .86, .70)); area((1.6, -1.6, 1.3), (0, 0, .4), 1.2, 1.2, R['fill'] * .3, (1, .9, .78))
wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (*R['sky'], 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .22
# ---- camera
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); C.objects.link(co); S.camera = co; co.location = (0, G.CAM_Y, G.CAM_Z); co.rotation_euler = (math.pi / 2, 0, 0)
cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 36; cam.lens = 36 * G.F / G.H; cam.shift_y = -(G.H / 2 - G.VC) / G.H
cam.dof.use_dof = True; cam.dof.focus_distance = -G.CAM_Y + .02; cam.dof.aperture_fstop = 5.6
S.render.engine = 'CYCLES'; S.cycles.samples = spp; S.cycles.use_denoising = True; S.cycles.max_bounces = 14; S.cycles.transmission_bounces = 14; S.cycles.caustics_refractive = True; S.cycles.sample_clamp_indirect = 4
S.render.resolution_x = int(1080 * scale); S.render.resolution_y = int(1920 * scale); S.render.resolution_percentage = 100
S.view_settings.view_transform = 'Standard'; S.view_settings.exposure = -1.0       # half as bright, so the sunny patches keep their detail; undone by the renderer
S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGB'; S.render.image_settings.color_depth = '16'
if what != 'room':                                                                # only the strip the jars stand in
    S.render.use_border = True; S.render.use_crop_to_border = False; S.render.border_min_x, S.render.border_max_x = 0, 1; S.render.border_min_y, S.render.border_max_y = 1 - 1640 / 1920, 1 - 1000 / 1920
S.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
