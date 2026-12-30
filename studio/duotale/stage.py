"""Blender's part: one mesh a thing, made and moved by numbers (vertices written each frame), lit and drawn by Cycles on the processor."""
import os
import numpy as np


class Stage:
    def __init__(s, W, H, spp, flat=False, bounces=1):
        s.flat = flat
        import bpy
        s.b = bpy; bpy.ops.wm.read_factory_settings(use_empty=True); sc = s.sc = bpy.context.scene; r = sc.render; r.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = False; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_quality = 'FAST'; c.denoising_prefilter = 'NONE'; c.use_light_tree = False; c.max_bounces = bounces; c.diffuse_bounces = bounces; c.glossy_bounces = 1; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 3; c.seed = 3
        r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.image_settings.color_depth = '16'; r.use_persistent_data = True; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
        s.cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(s.cam); sc.camera = s.cam; s.cam.data.sensor_fit = 'VERTICAL'; s.cam.data.clip_start = .02; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; s.bg = w.node_tree.nodes['Background']; s.lights = {}; s.mesh = None
        m = s.mat = bpy.data.materials.new('paint'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'col'; e = nt.nodes.new('ShaderNodeAttribute'); e.attribute_name = 'em'; nt.links.new(a.outputs['Color'], b.inputs['Base Color']); nt.links.new(a.outputs['Color'], b.inputs['Emission Color']); nt.links.new(e.outputs['Fac'], b.inputs['Emission Strength']); g = nt.nodes.new('ShaderNodeAttribute'); g.attribute_name = 'ro'; nt.links.new(g.outputs['Fac'], b.inputs['Roughness']); b.inputs['Specular IOR Level'].default_value = .3

    def world(s, col, k): s.bg.inputs[0].default_value = (*col, 1); s.bg.inputs[1].default_value = k

    def light(s, name, kind, pos, energy, col, size=.6, at=None, angle=70):
        import mathutils
        if name not in s.lights: o = s.b.data.objects.new(name, s.b.data.lights.new(name, kind)); s.sc.collection.objects.link(o); s.lights[name] = o
        o = s.lights[name]; d = o.data; o.location = pos; d.energy = float(energy); d.color = [float(x) for x in col]
        if kind == 'AREA': d.size = size
        else: d.shadow_soft_size = size
        if kind == 'SPOT': d.spot_size = np.radians(angle); d.spot_blend = .8
        if at is not None: o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (mathutils.Vector(at) - mathutils.Vector(pos)).to_track_quat('-Z', 'Y')
        o.hide_render = bool(energy <= 0)

    def set(s, V, F, C, E, R=None):
        R = np.full(len(V), .62) if R is None else R
        b = s.b; n = len(V)
        if s.mesh is None or len(s.mesh.vertices) != n or len(s.mesh.polygons) != len(F):
            if s.mesh is not None: b.data.objects.remove(s.ob); b.data.meshes.remove(s.mesh)
            me = s.mesh = b.data.meshes.new('all'); me.vertices.add(n); me.loops.add(3 * len(F)); me.polygons.add(len(F)); me.loops.foreach_set('vertex_index', np.asarray(F, np.int32).ravel()); me.polygons.foreach_set('loop_start', np.arange(0, 3 * len(F), 3, dtype=np.int32)); me.polygons.foreach_set('loop_total', np.full(len(F), 3, np.int32)); me.attributes.new('col', 'FLOAT_COLOR', 'POINT'); me.attributes.new('em', 'FLOAT', 'POINT'); me.attributes.new('ro', 'FLOAT', 'POINT'); s.ob = b.data.objects.new('all', me); s.sc.collection.objects.link(s.ob); me.materials.append(s.mat); me.vertices.foreach_set('co', np.asarray(V, 'f4').ravel()); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.full(len(F), not s.flat))
        me = s.mesh; me.vertices.foreach_set('co', np.asarray(V, 'f4').ravel()); me.attributes['col'].data.foreach_set('color', np.concatenate([C, np.ones((n, 1))], 1).astype('f4').ravel()); me.attributes['em'].data.foreach_set('value', np.asarray(E, 'f4')); me.attributes['ro'].data.foreach_set('value', np.asarray(R, 'f4')); me.update()

    def shoot(s, eye, at, fov, path, roll=0.):
        import mathutils, cv2
        q = (mathutils.Vector(at) - mathutils.Vector(eye)).to_track_quat('-Z', 'Y').to_matrix() @ mathutils.Matrix.Rotation(roll, 3, 'Z'); M = q.to_4x4(); M.translation = mathutils.Vector(eye); s.cam.matrix_world = M; s.cam.data.angle = np.radians(fov); s.sc.render.filepath = path; s.b.ops.render.render(write_still=True); return cv2.imread(path, cv2.IMREAD_UNCHANGED)[..., ::-1].astype('f4') / 65535.
