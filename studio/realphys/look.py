"""The look of physics.bounce.lab's "with real physics" videos (after Dylan's reference): Blender's Workbench engine
(fast on a CPU) with studio light, soft shadows, cavity, outlines and anti-aliasing: a clean, illustrated 3D, like a
textbook figure come alive. Colours are per material (Workbench 'MATERIAL' colour)."""
import math
import bpy
from mathutils import Vector


def scene(w=540, h=960, aa='16'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = 100
    sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_shadows = True; sh.shadow_intensity = 0.25
    sh.show_specular_highlight = True
    sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.cavity_ridge_factor = 1.0; sh.cavity_valley_factor = 1.0
    sh.show_object_outline = True; sh.object_outline_color = (0.12, 0.12, 0.14)
    sh.background_type = 'WORLD' if hasattr(sh, 'background_type') else None
    sc.display.shadow_focus = 0.2
    try: sc.display.render_aa = aa
    except Exception: pass
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.color = (0.93, 0.93, 0.91)
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.compression = 10
    sc.view_settings.view_transform = 'Standard'
    cd = bpy.data.cameras.new('cam'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.clip_end = 500
    cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    return sc, cam


def mat(name, col):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*col, 1.0); return m


def box(name, col, loc, size, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2); bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat(name + '_m', col)); return o


def ball(name, col, loc, r, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(location=loc, radius=r, segments=seg, ring_count=seg // 2); o = bpy.context.object; o.name = name
    bpy.ops.object.shade_smooth(); o.data.materials.append(mat(name + '_m', col)); return o


def cyl(name, col, a, b, r, n=16):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, vertices=n, location=(a + b) / 2); o = bpy.context.object; o.name = name
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y'); bpy.ops.object.shade_smooth()
    o.data.materials.append(mat(name + '_m', col)); return o


def look(cam, eye, target, lens=30):
    cam.location = Vector(eye); cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (Vector(target) - Vector(eye)).to_track_quat('-Z', 'Y'); cam.data.lens = lens
