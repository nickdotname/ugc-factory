"""A small Blender kit for the cinematic earth.data.live explainers (Zack D. Films look): Cycles with denoising,
AgX, a physical sky, PBR materials made from nodes (no downloaded assets), depth of field. Runs inside bpy."""
import math, random
import bpy
from mathutils import Vector, Euler


def scene(w=540, h=960, samples=24, sun_el=6.0, sun_rot=200.0, strength=1.0, night=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    cy = sc.cycles; cy.device = 'CPU'; cy.samples = samples; cy.use_denoising = True; cy.use_adaptive_sampling = True
    cy.max_bounces = 4; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.volume_bounces = 0
    if hasattr(cy, 'denoiser'): cy.denoiser = 'OPENIMAGEDENOISE'
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [i.identifier for i in sc.view_settings.bl_rna.properties['look'].enum_items_static] else 'None'
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.compression = 15
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree
    if night: return _night(sc, wd, w, h)
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_elevation = math.radians(sun_el); sky.sun_rotation = math.radians(sun_rot); sky.sun_intensity = 0.6
    bg = nt.nodes['Background']; bg.inputs['Strength'].default_value = 0.35 * strength
    nt.links.new(sky.outputs['Color'], bg.inputs['Color'])
    # a sun lamp matching the sky's sun
    sd = bpy.data.lights.new('sun', 'SUN'); sd.energy = 3.2 * strength; sd.angle = math.radians(1.2); sd.color = (1.0, 0.72, 0.48)
    so = bpy.data.objects.new('sun', sd); sc.collection.objects.link(so)
    so.rotation_euler = Euler((math.radians(90 - sun_el), 0, math.radians(sun_rot + 180 - 90)))
    cd = bpy.data.cameras.new('cam'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.clip_start = 0.02; cd.clip_end = 3000
    cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.8
    cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    return sc, cam, cd, sky


def mat(name, col=(0.5, 0.5, 0.5), metal=0.0, rough=0.5, emit=None, emit_s=0.0, noise=0.0, scale=8.0, col2=None, coat=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = coat
    if noise > 0:
        tx = nt.nodes.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value = scale; tx.inputs['Detail'].default_value = 8
        ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (*col, 1); ramp.color_ramp.elements[1].color = (*(col2 or [c * (1 - noise) for c in col]), 1)
        nt.links.new(tx.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
        rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = rough * 0.7; rr.inputs['To Max'].default_value = min(1, rough * 1.3)
        nt.links.new(tx.outputs['Fac'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], b.inputs['Roughness'])
        bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.15
        nt.links.new(tx.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    else:
        b.inputs['Base Color'].default_value = (*col, 1)
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = emit_s
    return m


def link(o):
    bpy.context.scene.collection.objects.link(o); return o


def add(kind, mtl, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), bevel=0.0, smooth=False, **kw):
    getattr(bpy.ops.mesh, 'primitive_%s_add' % kind)(location=loc, rotation=rot, **kw)
    o = bpy.context.object; o.scale = scale
    o.data.materials.append(mtl)
    if bevel:
        bm = o.modifiers.new('b', 'BEVEL'); bm.width = bevel; bm.segments = 3; bm.limit_method = 'ANGLE'
    if smooth: bpy.ops.object.shade_smooth()
    return o


def rod(mtl, a, b, r):
    """A cylinder from point a to point b."""
    a, b = Vector(a), Vector(b); d = b - a
    o = add('cylinder', mtl, loc=(a + b) / 2, radius=r, depth=d.length, vertices=10)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return o


def look(cam, eye, target, lens=None, focus=None, fstop=None):
    cam.location = Vector(eye); d = Vector(target) - Vector(eye)
    cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = d.to_track_quat('-Z', 'Y')
    if lens: cam.data.lens = lens
    cam.data.dof.focus_distance = focus if focus else d.length
    if fstop: cam.data.dof.aperture_fstop = fstop


def _night(sc, wd, w, h):
    """A clear night: deep blue gradient sky with stars, a cool moon key light; the camera as in scene()."""
    nt = wd.node_tree; bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    tc2 = nt.nodes.new('ShaderNodeNewGeometry')
    sep2 = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc2.outputs['Incoming'], sep2.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (0.010, 0.022, 0.06, 1)
    ramp.color_ramp.elements[1].position = 0.35; ramp.color_ramp.elements[1].color = (0.002, 0.004, 0.014, 1)
    e = ramp.color_ramp.elements.new(0.03); e.color = (0.03, 0.045, 0.10, 1)
    neg = nt.nodes.new('ShaderNodeMath'); neg.operation = 'MULTIPLY'; neg.inputs[1].default_value = -1
    nt.links.new(sep2.outputs['Z'], neg.inputs[0]); nt.links.new(neg.outputs[0], ramp.inputs['Fac'])
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 420
    st = nt.nodes.new('ShaderNodeMapRange'); st.inputs['From Min'].default_value = 0.0; st.inputs['From Max'].default_value = 0.035; st.inputs['To Min'].default_value = 4.0; st.inputs['To Max'].default_value = 0.0
    nt.links.new(vor.outputs['Distance'], st.inputs['Value'])
    add = nt.nodes.new('ShaderNodeMix'); add.data_type = 'RGBA'; add.blend_type = 'ADD'; add.inputs[0].default_value = 1.0
    nt.links.new(ramp.outputs['Color'], add.inputs[6]); nt.links.new(st.outputs['Result'], add.inputs[7])
    nt.links.new(add.outputs[2], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0
    md = bpy.data.lights.new('moon', 'SUN'); md.energy = 0.25; md.color = (0.55, 0.68, 1.0); md.angle = math.radians(0.6)
    mo = bpy.data.objects.new('moon', md); sc.collection.objects.link(mo); mo.rotation_euler = Euler((math.radians(55), 0, math.radians(-40)))
    cd = bpy.data.cameras.new('cam'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.clip_start = 0.02; cd.clip_end = 5000
    cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.8
    cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    return sc, cam, cd, None


def lamp(loc, energy, col=(1, 0.8, 0.6), radius=0.2, kind='POINT', rot=None, spot=None):
    d = bpy.data.lights.new('l', kind); d.energy = energy; d.color = col; d.shadow_soft_size = radius
    if spot: d.spot_size = math.radians(spot); d.spot_blend = 0.6
    o = bpy.data.objects.new('l', d); bpy.context.scene.collection.objects.link(o); o.location = loc
    if rot: o.rotation_euler = rot
    return o


def glass_glow(name, col):
    """A see-through glow (volumes of light: coverage beams): mostly transparent, emission on top."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*col, 1); em.inputs['Strength'].default_value = 0.0
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); ad = nt.nodes.new('ShaderNodeAddShader')
    nt.links.new(tr.outputs[0], ad.inputs[0]); nt.links.new(em.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], out.inputs['Surface'])
    return m
