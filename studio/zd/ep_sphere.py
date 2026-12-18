"""Math episode `sphere` (the 3D math page, style math3d): why a sphere's surface is exactly 4 pi r^2, Archimedes' way.

  0-8    a glowing sphere turns in the dark                              hook: "why is it exactly 4πr²?"
  8-18   a glass cylinder of the same height slides down around it
  18-30  one thin band of the sphere lights up and is pushed straight out to the cylinder: the same area
  30-42  every band goes out: the cylinder's whole side has the sphere's area
  42-56  the cylinder unrolls flat: a rectangle 2πr wide, 2r tall
  56-64  2πr × 2r = 4πr²
Why a band keeps its area: pushed out from radius r·cosφ to r it gets wider by 1/cosφ, and it is cosφ times as tall
as the slanted band it came from. The two cancel. Drawn here exactly: band edges at the same heights on both."""
import math
import bpy
import bmesh
from mathutils import Vector
import kit

CAPS = [(0.2, 'why is a sphere\'s area', None), (3.5, 'exactly 4πr²?', '4πr²?'), (8.5, 'wrap it in a cylinder', 'cylinder'),
        (18, 'take one thin slice', None), (23, 'push it straight out', None), (26.5, 'same area. every time.', 'same area.'),
        (31, 'do it for every slice', None), (42, 'now unroll the cylinder', 'unroll'), (50, '2πr wide, 2r tall', None),
        (56, '2πr × 2r = 4πr²', '4πr²')]
BEATS = 64
R = 1.0
NB = 16                                    # bands


def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


def emit_mat(name, col, s, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*col, 1); em.inputs['Strength'].default_value = s
    if alpha < 1:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    else:
        nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m


def glossy(name, col, rough=0.25, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = 0.6
    b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m


def band_mesh(name, z0, z1, rad0, rad1, n=96):
    """A ring band between heights z0 and z1 with radii rad0 (at z0) and rad1 (at z1)."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    a = [bm.verts.new((rad0 * math.cos(2 * math.pi * k / n), rad0 * math.sin(2 * math.pi * k / n), z0)) for k in range(n)]
    b = [bm.verts.new((rad1 * math.cos(2 * math.pi * k / n), rad1 * math.sin(2 * math.pi * k / n), z1)) for k in range(n)]
    for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


class Episode:
    def __init__(self, seed=1, w=540, h=960, samples=14):
        self.sc, self.cam, self.cd, _ = kit.scene(w, h, samples=samples, night=True)
        wd = self.sc.world.node_tree.nodes['Background']; wd.inputs['Strength'].default_value = 0.0      # a black studio
        for o in list(bpy.data.objects):
            if o.type == 'LIGHT': bpy.data.objects.remove(o)
        kit.lamp((3, -4, 5), 900, (0.9, 0.95, 1.0), 2.0, 'AREA'); kit.lamp((-4, 2, 2), 300, (0.6, 0.75, 1.0), 2.0, 'AREA')
        kit.lamp((0, 4, -3), 200, (1.0, 0.6, 0.3), 2.0, 'AREA')
        bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=96, ring_count=48); self.sphere = bpy.context.object
        bpy.ops.object.shade_smooth(); self.sphere.data.materials.append(glossy('sph', (0.10, 0.35, 0.75), 0.18, 0.15))
        # latitude / longitude lines on the sphere
        lm = emit_mat('lines', (0.5, 0.8, 1.0), 1.4)
        for k in range(1, NB):
            z = -R + 2 * R * k / NB; rr = math.sqrt(max(0, R * R - z * z))
            bpy.ops.mesh.primitive_torus_add(major_radius=rr * 1.003, minor_radius=0.0035, location=(0, 0, z), major_segments=96, minor_segments=6)
            o = bpy.context.object; o.data.materials.append(lm); o.parent = self.sphere
        # the glass cylinder (open ends) with glowing rims
        bpy.ops.mesh.primitive_cylinder_add(radius=R, depth=2 * R, vertices=128, end_fill_type='NOTHING'); self.cyl = bpy.context.object
        self.cyl.data.materials.append(emit_mat('glass', (0.55, 0.8, 1.0), 0.25, alpha=0.12))
        for z in (-R, R):
            bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=0.008, location=(0, 0, z), major_segments=128, minor_segments=8)
            o = bpy.context.object; o.data.materials.append(emit_mat('rim', (0.6, 0.85, 1.0), 6.0)); o.parent = self.cyl
        # bands on the sphere and their pushed-out copies on the cylinder
        cols = [(1.0, 0.55, 0.15), (1.0, 0.78, 0.2), (0.95, 0.35, 0.45), (0.6, 0.9, 0.3)]
        self.bands = []
        for k in range(NB):
            z0, z1 = -R + 2 * R * k / NB, -R + 2 * R * (k + 1) / NB
            r0, r1 = math.sqrt(max(0, R * R - z0 * z0)), math.sqrt(max(0, R * R - z1 * z1))
            m = emit_mat('band%d' % k, cols[k % 4], 0.0)
            s = band_mesh('sb%d' % k, z0, z1, r0 * 1.004, r1 * 1.004); s.data.materials.append(m)
            c = band_mesh('cb%d' % k, z0, z1, R * 1.004, R * 1.004); c.data.materials.append(m)
            self.bands.append((s, c, m, z0, z1, r0, r1))
        # the unrolling sheet: a grid that morphs from the cylinder's side to a flat rectangle
        self.nu, self.nv = 96, 16
        me = bpy.data.meshes.new('sheet'); bm = bmesh.new()
        V = [[bm.verts.new((0, 0, 0)) for i in range(self.nu + 1)] for j in range(self.nv + 1)]
        for j in range(self.nv):
            for i in range(self.nu): bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
        bm.to_mesh(me); bm.free(); self.sheet = bpy.data.objects.new('sheet', me); self.sc.collection.objects.link(self.sheet)
        self.sheet_m = emit_mat('sheet', (1.0, 0.55, 0.18), 0.7, alpha=0.85); self.sheet.data.materials.append(self.sheet_m)
        self.labels = []
        for txt, loc, rot in (('2πr', (0, -R - 0.02, -R - 0.42), (math.radians(90), 0, 0)), ('2r', (math.pi * R - 0.45, -R - 0.02, R + 0.18), (math.radians(90), 0, 0))):
            cu = bpy.data.curves.new('lab', 'FONT'); cu.body = txt; cu.align_x = 'CENTER'; cu.size = 0.42
            o = bpy.data.objects.new('lab', cu); self.sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
            o.data.materials.append(emit_mat('lab', (1.0, 1.0, 1.0), 2.0)); self.labels.append(o)
        mod = self.sheet.modifiers.new('w', 'WIREFRAME'); mod.thickness = 0.006; mod.use_replace = False
        self.sheet.data.materials.append(emit_mat('sheetwire', (1.0, 0.85, 0.6), 1.6)); mod.material_offset = 1

    def unroll(self, t):
        """t=0: the cylinder's side; t=1: flat, 2πR wide, facing the camera, standing on z=-R."""
        co = []
        for j in range(self.nv + 1):
            z = -R + 2 * R * j / self.nv
            for i in range(self.nu + 1):
                th = 2 * math.pi * i / self.nu - math.pi / 2 + 1e-4
                cx, cy = R * math.cos(th), R * math.sin(th)
                # flat: unrolled about the front line (th = -π/2 is the seam at the back)
                s = (i / self.nu - 0.5) * 2 * math.pi * R; fx, fy = s, -R
                co += [cx + (fx - cx) * t, cy + (fy - cy) * t, z]
        self.sheet.data.vertices.foreach_set('co', co); self.sheet.data.update()

    def frame(self, b):
        cam = self.cam
        # camera: a slow orbit, then front-on and back for the flat rectangle
        a = math.radians(-70 + 25 * math.sin(b * 0.05) + b * 1.2)
        dist = 7.5 - 1.2 * ease((b - 18) / 4) + 1.2 * ease((b - 30) / 4)
        if b < 42:
            kit.look(cam, (dist * math.cos(a), dist * math.sin(a), 2.2 - 1.0 * ease((b - 18) / 6)), (0, 0, 0), lens=32, fstop=8)
        else:
            t = ease((b - 42) / 6); eye = Vector((dist * math.cos(a), dist * math.sin(a), 0.8)).lerp(Vector((0, -14.0, 0.6)), t)
            kit.look(cam, eye, (0, -R * t, 0), lens=32 - 7 * t, fstop=11)
        self.sphere.rotation_euler = (0, 0, b * 0.08)
        # cylinder slides down around the sphere
        drop = ease((b - 8) / 6); self.cyl.location = (0, 0, 4.0 * (1 - drop)); self.cyl.hide_render = b < 8
        sheet_on = b >= 42
        self.cyl.hide_render = self.cyl.hide_render or sheet_on
        for o in self.cyl.children: o.hide_render = self.cyl.hide_render
        # bands
        for k, (s, c, m, z0, z1, r0, r1) in enumerate(self.bands):
            if k == NB // 2 + 2:                                 # the one shown first
                on = ease((b - 18.5) / 1.5); push = ease((b - 23) / 3)
            else:
                on = ease((b - 31 - 0.35 * abs(k - NB / 2)) / 1.0); push = ease((b - 32 - 0.35 * abs(k - NB / 2)) / 2.0)
            on = on * (1 - ease((b - 42) / 1.5))
            m.node_tree.nodes['Emission'].inputs['Strength'].default_value = 1.1 * on
            s.hide_render = on <= 0.01; c.hide_render = on <= 0.01 or push <= 0.01
            sc_ = 1 + 0.0
            # the copy travels from the sphere's band out to the cylinder
            for v, (zz, rr) in zip(range(2), ((z0, r0), (z1, r1))): pass
            c.scale = ((min(r0, r1) + (R - min(r0, r1)) * push) / R,) * 2 + (1,)
        self.sheet.hide_render = not sheet_on
        if sheet_on: self.unroll(ease((b - 44) / 7))
        for o in self.labels: o.hide_render = b < 50.5
        self.sphere.hide_render = b >= 49
        for o in self.sphere.children: o.hide_render = self.sphere.hide_render
