"""The still board for `marble`, drawn in Blender (needs bpy; not run at night, its pictures are in studio/toys/plates/):

    python board.py HEIGHT.npy OUT_PREFIX WIDTH SAMPLES      -> PREFIX_sun.png, PREFIX_shade.png (the same without the sun)

HEIGHT.npy: how deep the wood is cut, from toys_marble.py --height. 1 unit = 100 px of the film, x right, y down, seen straight on."""
import math, sys
import numpy as np, bpy
from mathutils import Vector

HGT, OUT, WID, SPP = np.load(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); sys.path.insert(0, __file__.rsplit('/', 1)[0])
PEGS = np.load(sys.argv[1].replace('.npy', '_pegs.npy'))
def lin(c): return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = 'CYCLES'; c = S.cycles; c.device = 'CPU'; c.samples = SPP; c.use_adaptive_sampling = True; c.adaptive_threshold = .015; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 4; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 5
S.render.resolution_x, S.render.resolution_y = WID, WID * 16 // 9; S.render.image_settings.file_format = 'PNG'; S.view_settings.view_transform = 'Filmic'; S.view_settings.look = 'Medium High Contrast'; S.view_settings.exposure = .25
h, w = HGT.shape; X, Y = np.meshgrid((np.arange(w) + .5) / w * 12.4 - 6.2, 11.0 - (np.arange(h) + .5) / h * 22.0); v = np.stack([X, Y, HGT], 2).reshape(-1, 3).astype(np.float32); i = np.arange(w * h).reshape(h, w); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], 2).reshape(-1, 4).astype(np.int32)
me = bpy.data.meshes.new('board'); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.ravel()); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', np.arange(0, q.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(q), bool)); o = bpy.data.objects.new('board', me); S.collection.objects.link(o)
m = bpy.data.materials.new('wood'); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; I = nt.nodes['Principled BSDF'].inputs; I['Roughness'].default_value = .42; I['Coat Weight'].default_value = .22; I['Coat Roughness'].default_value = .18; geo = N('ShaderNodeNewGeometry')
def noise(s, st, d=6, dis=.6): mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = st; n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = d; n.inputs['Roughness'].default_value = .62; n.inputs['Distortion'].default_value = dis; L(geo.outputs['Position'], mp.inputs[0]); L(mp.outputs[0], n.inputs['Vector']); return n
def ramp(n, a, b, p=(.34, .68)): r = N('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position, e[1].position = p; e[0].color = (*lin(a), 1); e[1].color = (*lin(b), 1); L(n.outputs[0], r.inputs[0]); return r
n1 = noise(.9, (.32, 5.2, 1.2)); top, low = ramp(n1, '#b87437', '#dda86a'), ramp(n1, '#5f3016', '#8a4f28'); sz = N('ShaderNodeSeparateXYZ'); L(geo.outputs['Position'], sz.inputs[0]); mr = N('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -.035; mr.inputs['From Max'].default_value = -.16; L(sz.outputs[2], mr.inputs[0]); mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(mr.outputs[0], mx.inputs['Factor']); L(top.outputs[0], mx.inputs['A']); L(low.outputs[0], mx.inputs['B']); L(mx.outputs['Result'], I['Base Color'])
n2 = noise(6, (.35, 7, 2), 5); b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = .16; b.inputs['Distance'].default_value = .02; L(n2.outputs[0], b.inputs['Height']); L(b.outputs[0], I['Normal']); me.materials.append(m)
br = bpy.data.materials.new('brass'); br.use_nodes = True; I = br.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value = (*lin('#e0b050'), 1); I['Metallic'].default_value = 1; I['Roughness'].default_value = .24
rb = bpy.data.materials.new('red'); rb.use_nodes = True; I = rb.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value = (*lin('#d92c22'), 1); I['Roughness'].default_value = .25; I['Coat Weight'].default_value = .6
for x, y, r, z0, z1, k in PEGS:
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=float(r), depth=float(z1 - z0), location=(float(x) - 5.4, 9.6 - float(y), float(z0 + z1) / 2)); o = bpy.context.object; bv = o.modifiers.new('b', 'BEVEL'); bv.width = float(r) * .35; bv.segments = 5; o.data.materials.append(rb if k else br)
    for f in o.data.polygons: f.use_smooth = True
SUN = Vector((-1.0, 1.05, 1.25)).normalized()
def light(kind, at, e, col, size=5): l = bpy.data.lights.new('l', kind); l.energy = e; l.color = col; o = bpy.data.objects.new('l', l); S.collection.objects.link(o); o.location = at; o.rotation_euler = Vector(at).to_track_quat('Z', 'Y').to_euler(); (setattr(l, 'size', size) if kind == 'AREA' else setattr(l, 'angle', .03)); return o
sun = light('SUN', tuple(SUN * 20), 4.3, (1, .85, .64)); light('AREA', (-9, 10, 14), 1100, (.88, .94, 1), 9); light('AREA', (10, -6, 15), 420, (1, .92, .84), 12)
wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.72, .78, .92, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .40
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); S.collection.objects.link(co); S.camera = co; cam.sensor_fit = 'VERTICAL'; cam.angle = 2 * math.atan(9.6 / 60); co.location = (0, 0, 60)
S.render.filepath = OUT + '_sun.png'; bpy.ops.render.render(write_still=True); sun.data.energy = 0; S.render.filepath = OUT + '_shade.png'; bpy.ops.render.render(write_still=True)
