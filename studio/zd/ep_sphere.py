"""Math episode `sphere` v2 (the 3D math page, style math3d): why a sphere's skin is exactly 4 of its circles (4πr²),
Archimedes' way. Bright studio look (soft blue sky, a floor, real shadows), its own clock in seconds, a cut every 2-4 s.

  0.0  hook: the sphere, four flat circles slide out of it          2.6  whip: a glass cylinder drops around it
  6.0  whip: one thin slice lights up and pushes out to the glass  10.5 side view: wider, but shorter: same area
  14.0 whip: every slice pushes out                                  18.0 the cylinder unrolls: 2πr by 2r
  23.0 the rectangle splits into 4 strips that become 4 circles      27.0 the sphere comes back over them: 4πr²
Why a band keeps its area: pushed out from radius r·cosφ to r it gets wider by 1/cosφ, and it is cosφ times as tall as
the slanted band it came from. The two cancel. A strip πr/2 wide and 2r tall has area πr², a circle of radius r."""
import math
import bpy
import bmesh
from mathutils import Vector
import kit

LENGTH = 30.0
CAPS = [(0.15, 'why is a sphere\'s skin exactly 4 circles?', '4 circles?'), (2.75, 'wrap it in a glass cylinder', 'cylinder'),
        (6.15, 'take one thin slice', 'slice'), (8.0, 'push it straight out', None), (10.65, 'it gets wider', 'wider'),
        (11.9, 'but shorter', 'shorter'), (13.0, 'same area', 'same area'), (14.15, 'do it for every slice', None),
        (18.15, 'now unroll the cylinder', 'unroll'), (20.6, '2πr wide, 2r tall', None), (23.15, 'cut it in 4', '4'),
        (24.9, 'each one is a circle', 'circle'), (27.15, 'so a sphere = 4πr²', '4πr²')]
CUTS = [(2.6, 'whip', 'left'), (6.0, 'whip', 'left'), (10.5, 'whip', 'up'), (14.0, 'whip', 'left'), (18.0, 'whip', 'up'),
        (27.0, 'zoom')]
R = 1.0
NB = 16
FLOOR = -2.9
DISC = [(-1.12, 1.15), (1.12, 1.15), (-1.12, -1.15), (1.12, -1.15)]      # (x, z) of the four circles at the end
SPH_END = Vector((0, 0, 4.1))


def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def eout(t, p=3): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** p
def lerp(a, b, t): return a + (b - a) * t
def lerpv(a, b, t): return Vector(a).lerp(Vector(b), t)


def pmat(name, col, rough=0.35, emit=0.0, coat=0.5, alpha=1.0, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = coat
    b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    b.inputs['Alpha'].default_value = alpha
    return m


def glass(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.05
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (0.85, 0.93, 1.0, 1)
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.25
    mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(lw.outputs['Fresnel'], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    return m


def band_mesh(name, z0, z1, rad0, rad1, n=96):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    a = [bm.verts.new((rad0 * math.cos(2 * math.pi * k / n), rad0 * math.sin(2 * math.pi * k / n), z0)) for k in range(n)]
    b = [bm.verts.new((rad1 * math.cos(2 * math.pi * k / n), rad1 * math.sin(2 * math.pi * k / n), z1)) for k in range(n)]
    for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_smooth(); o.select_set(False)
    return o


def grid(name, nu, nv, mats):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    V = [[bm.verts.new((0, 0, 0)) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu): bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for m in mats: o.data.materials.append(m)
    if len(mats) > 1:
        mod = o.modifiers.new('w', 'WIREFRAME'); mod.thickness = 0.004; mod.use_replace = False; mod.material_offset = 1
    return o


def label(txt, size, col=(1, 1, 1), emit=0.4):
    cu = bpy.data.curves.new('lab', 'FONT'); cu.body = txt; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.size = size; cu.extrude = 0.02
    o = bpy.data.objects.new('lab', cu); bpy.context.scene.collection.objects.link(o); o.rotation_euler = (math.radians(90), 0, 0)
    o.data.materials.append(pmat('lab', col, 0.4, emit=emit, coat=0.0)); o.hide_render = True
    return o


class Episode:
    def __init__(self, seed=1, w=540, h=960, samples=14):
        self.sc, self.cam, self.cd, _ = kit.scene(w, h, samples=samples, night=True)
        for o in list(bpy.data.objects):
            if o.type == 'LIGHT': bpy.data.objects.remove(o)
        try: self.sc.view_settings.look = 'AgX - Punchy'
        except Exception: pass
        # a bright studio: soft blue sky gradient, a pale floor far below, big soft lights
        nt = self.sc.world.node_tree; nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = 0.6
        # the backdrop the camera sees is a screen-space gradient (deep blue at the top, pale at the bottom); everything
        # else (reflections, light) sees an even pale sky
        tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Window'], sep.inputs[0])
        rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = 0.42; rp.color_ramp.elements[0].color = (0.62, 0.70, 0.84, 1)
        rp.color_ramp.elements[1].position = 1.0; rp.color_ramp.elements[1].color = (0.03, 0.18, 0.66, 1)
        nt.links.new(sep.outputs['Y'], rp.inputs['Fac'])
        lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        mx.inputs[6].default_value = (0.55, 0.68, 0.9, 1); nt.links.new(rp.outputs['Color'], mx.inputs[7]); nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0])
        nt.links.new(mx.outputs[2], bg.inputs['Color']); nt.links.new(bg.outputs[0], out.inputs['Surface'])
        fl = pmat('floor', (0.50, 0.63, 0.82), 0.95, coat=0.0); fb = fl.node_tree.nodes['Principled BSDF']; fb.inputs['Emission Strength'].default_value = 0.25
        if 'Specular IOR Level' in fb.inputs: fb.inputs['Specular IOR Level'].default_value = 0.0
        kit.add('plane', fl, loc=(0, 0, FLOOR), size=4000)
        k = kit.lamp((4, -6, 7), 1400, (1.0, 0.97, 0.92), 3.0, 'AREA'); k.data.size = 5; k.rotation_euler = (math.radians(45), 0, math.radians(35))
        f = kit.lamp((-6, -3, 3), 500, (0.85, 0.92, 1.0), 3.0, 'AREA'); f.data.size = 6; f.rotation_euler = (math.radians(70), 0, math.radians(-60))
        rm = kit.lamp((0, 6, 5), 900, (1.0, 0.95, 0.9), 2.0, 'AREA'); rm.data.size = 4; rm.rotation_euler = (math.radians(-50), 0, 0)
        # the sphere with faint latitude lines
        bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=128, ring_count=64); self.sphere = bpy.context.object
        bpy.ops.object.shade_smooth(); self.sphere.data.materials.append(pmat('sph', (0.03, 0.22, 0.85), 0.18, coat=1.0))
        lm = pmat('lines', (0.85, 0.92, 1.0), 0.3, emit=0.6, coat=0.0)
        for k_ in range(1, NB):
            z = -R + 2 * R * k_ / NB; rr = math.sqrt(max(0, R * R - z * z))
            bpy.ops.mesh.primitive_torus_add(major_radius=rr * 1.002, minor_radius=0.004, location=(0, 0, z), major_segments=128, minor_segments=6)
            o = bpy.context.object; o.data.materials.append(lm); o.parent = self.sphere
        # the glass cylinder with white rims
        bpy.ops.mesh.primitive_cylinder_add(radius=R * 1.003, depth=2 * R, vertices=160, end_fill_type='NOTHING'); self.cyl = bpy.context.object
        bpy.ops.object.shade_smooth(); self.cyl.data.materials.append(glass('glass'))
        for z in (-R, R):
            bpy.ops.mesh.primitive_torus_add(major_radius=R * 1.003, minor_radius=0.014, location=(0, 0, z), major_segments=160, minor_segments=10)
            o = bpy.context.object; o.data.materials.append(pmat('rim', (0.95, 0.97, 1.0), 0.2, emit=0.3)); o.parent = self.cyl
        # bands on the sphere and their pushed-out copies
        cols = [(1.0, 0.45, 0.08), (1.0, 0.72, 0.1), (0.98, 0.3, 0.4), (0.45, 0.85, 0.2)]
        self.bands = []
        for k_ in range(NB):
            z0, z1 = -R + 2 * R * k_ / NB, -R + 2 * R * (k_ + 1) / NB
            r0, r1 = math.sqrt(max(0, R * R - z0 * z0)), math.sqrt(max(0, R * R - z1 * z1))
            m = pmat('band%d' % k_, cols[k_ % 4], 0.25, emit=0.08, coat=0.5)
            s = band_mesh('sb%d' % k_, z0, z1, r0 * 1.006, r1 * 1.006); s.data.materials.append(m)
            c = band_mesh('cb%d' % k_, z0, z1, R * 1.006, R * 1.006); c.data.materials.append(m)
            self.bands.append((s, c, m, z0, z1, r0, r1))
        # the unrolling sheet, then four strips that each turn into a circle
        sm = pmat('sheet', (1.0, 0.45, 0.06), 0.3, emit=0.05, coat=0.5); wm = pmat('wire', (0.55, 0.22, 0.03), 0.4)
        self.nu, self.nv = 128, 16
        self.sheet = grid('sheet', self.nu, self.nv, [sm, wm])
        scol = [(1.0, 0.45, 0.08), (1.0, 0.72, 0.1), (0.98, 0.3, 0.4), (0.45, 0.85, 0.2)]
        self.strips = [grid('strip%d' % q, 32, 16, [pmat('st%d' % q, scol[q], 0.3, emit=0.05, coat=0.5)]) for q in range(4)]
        self.lab_w = label('2πr', 0.6, (0.02, 0.04, 0.12), 0.0); self.lab_h = label('2r', 0.6, (0.02, 0.04, 0.12), 0.0)
        self.lab_c = [label('πr²', 0.5, (0.02, 0.04, 0.12), 0.0) for _ in range(4)]
        self.lab_end = label('= 4πr²', 0.8, (1.0, 0.8, 0.1), 2.5)
        # four flat circles for the hook
        self.hook = []
        for q in range(4):
            bpy.ops.mesh.primitive_cylinder_add(radius=R, depth=0.05, vertices=96); o = bpy.context.object
            o.data.materials.append(pmat('hk%d' % q, scol[q], 0.35, emit=0.15)); o.hide_render = True; self.hook.append(o)

    def unroll(self, t):
        co = []
        for j in range(self.nv + 1):
            z = -R + 2 * R * j / self.nv
            for i in range(self.nu + 1):
                th = 2 * math.pi * i / self.nu - math.pi / 2 + 1e-4
                cx, cy = R * 1.006 * math.cos(th), R * 1.006 * math.sin(th)
                fx, fy = (i / self.nu - 0.5) * 2 * math.pi * R, -R
                co += [cx + (fx - cx) * t, cy + (fy - cy) * t, z]
        self.sheet.data.vertices.foreach_set('co', co); self.sheet.data.update()

    def strip(self, q, t, fly):
        """Strip q of the flat rectangle (u across, v up) morphs into a circle of radius R; area-preserving (r = R·sqrt(v))."""
        o = self.strips[q]; nu, nv = 32, 16; w = math.pi * R / 2; x0 = -math.pi * R + q * w
        cx, cz = DISC[q]; co = []
        for j in range(nv + 1):
            v = j / nv
            for i in range(nu + 1):
                u = i / nu
                sx, sz = x0 + u * w, -R + 2 * R * v
                a = 2 * math.pi * u + math.pi / 2; rr = R * math.sqrt(v)
                dx, dz = cx + rr * math.cos(a), cz + rr * math.sin(a)
                # first the strip slides so its middle sits on its circle's centre (fly), then it bends into the circle
                gx = sx + (cx - (x0 + w / 2)) * fly; gz = sz + cz * fly
                co += [lerp(gx, dx, t), -R - 0.012 * q, lerp(gz, dz, t)]
        o.data.vertices.foreach_set('co', co); o.data.update()

    def frame(self, t):
        cam = self.cam
        self.sphere.rotation_euler = (0, 0, t * 0.25)
        hidden = []
        # --- the hook: four circles slide out of the sphere, then go away
        for q, o in enumerate(self.hook):
            on = eout((t - 0.7 - 0.15 * q) / 0.7) if t < 2.6 else 0.0
            o.hide_render = on <= 0.0
            tx, tz = DISC[q]; o.location = (lerp(0, tx * 1.12, on), lerp(0, -0.6, on), lerp(0, tz * 1.0 - 0.25, on))
            o.rotation_euler = (math.radians(90) * on, 0, 0); s = lerp(0.3, 0.6, on); o.scale = (s, s, 1)
        if t < 2.6:
            u = t / 2.6; kit.look(cam, lerpv((1.6, -5.4, 0.9), (0.8, -4.6, 0.5), eout(u, 2)), (0, 0, -0.25), lens=27, fstop=5.6)
            self.sphere.location = (0, 0, 0.35 * ease(u / 0.3))
        else:
            self.sphere.location = (0, 0, 0)
        # --- the cylinder
        drop = eout((t - 2.75) / 1.4); self.cyl.location = (0, 0, 4.5 * (1 - drop))
        cyl_on = 2.6 <= t < 19.0
        if t < 2.6: pass
        elif t < 6.0:
            u = (t - 2.6) / 3.4; a = math.radians(-120 + 40 * eout(u, 2))
            kit.look(cam, (6.2 * math.cos(a), 6.2 * math.sin(a), lerp(-0.6, 0.9, eout(u, 2))), (0, 0, 0.2), lens=30, fstop=8)
        elif 6.0 <= t < 10.5:                # tight on the one band
            u = (t - 6.0) / 4.5; a = math.radians(-100 + 25 * eout(u, 2))
            kit.look(cam, (3.4 * math.cos(a), 3.4 * math.sin(a), 0.75 + 0.3 * u), (0, 0, 0.45), lens=32, fstop=4)
        elif 10.5 <= t < 14.0:               # side view, long lens: slanted band vs straight band
            u = (t - 10.5) / 3.5; kit.look(cam, (lerp(-0.8, 0.2, u), -11.0, 0.4), (0, 0, 0.35), lens=70, fstop=11)
        elif 14.0 <= t < 18.0:               # wide orbit as every slice goes out
            u = (t - 14.0) / 4.0; a = math.radians(-60 + 70 * eout(u, 2))
            kit.look(cam, (6.8 * math.cos(a), 6.8 * math.sin(a), 2.4 - 1.0 * u), (0, 0, 0), lens=30, fstop=8)
        elif 18.0 <= t < 27.0:               # front-on: unroll, split, circles
            u = eout((t - 18.0) / 1.6, 2); z_t = lerp(0, 0.0, u)
            if t < 23.0: kit.look(cam, lerpv((3.0, -7.0, 2.0), (0, -17.0, 0.2), u), (0, -R, z_t), lens=lerp(30, 26, u), fstop=16)
            else:
                u2 = ease((t - 23.0) / 2.5); kit.look(cam, lerpv((0, -17.0, 0.2), (0, -13.5, 0.0), u2), (0, -R, 0), lens=28, fstop=16)
        else:                                # the sphere comes back over the four circles
            u = (t - 27.0) / 3.0; kit.look(cam, lerpv((0, -19.0, 1.5), (0, -17.0, 1.3), eout(u, 2)), (0, -R, 0.35), lens=34, fstop=16)
        self.cyl.hide_render = not cyl_on
        for o in self.cyl.children: o.hide_render = not cyl_on
        # --- bands
        for k_, (s, c, m, z0, z1, r0, r1) in enumerate(self.bands):
            if k_ == NB // 2 + 2:
                on = ease((t - 6.3) / 0.6); push = eout((t - 8.2) / 1.6)
            else:
                d = 0.12 * abs(k_ - NB / 2); on = ease((t - 14.4 - d) / 0.4); push = eout((t - 14.8 - d) / 1.0)
            on = on * (1 - ease((t - 19.2) / 0.5))
            s.hide_render = on <= 0.01; c.hide_render = on <= 0.01 or push <= 0.01
            c.scale = ((min(r0, r1) + (R - min(r0, r1)) * push) / R,) * 2 + (1,)
        # --- the sheet unrolls, then splits into strips that become circles
        sheet_on = 18.8 <= t < 23.2
        self.sheet.hide_render = not sheet_on
        if sheet_on: self.unroll(eout((t - 19.0) / 2.0, 2))
        st_on = t >= 23.2
        for q, o in enumerate(self.strips):
            o.hide_render = not st_on
            if st_on: self.strip(q, ease((t - 24.5 - 0.1 * q) / 0.55), ease((t - 23.3 - 0.08 * q) / 0.9))
        self.sphere.hide_render = 19.2 <= t < 27.0
        for o in self.sphere.children: o.hide_render = self.sphere.hide_render
        if t >= 27.0:
            u = eout((t - 27.0) / 0.8); self.sphere.location = SPH_END; self.sphere.scale = (u, u, u)
        else: self.sphere.scale = (1, 1, 1)
        # --- labels
        self.lab_w.hide_render = not (20.6 <= t < 23.2); self.lab_h.hide_render = self.lab_w.hide_render
        self.lab_w.location = (0, -R - 0.05, -R - 0.45); self.lab_h.location = (math.pi * R + 0.38, -R - 0.05, 0)
        for q, o in enumerate(self.lab_c):
            o.hide_render = not (25.6 <= t); o.location = (DISC[q][0], -R - 0.08, DISC[q][1]); o.scale = (eout((t - 25.6 - 0.1 * q) / 0.4),) * 3
        self.lab_end.hide_render = t < 27.6; self.lab_end.location = (0, -R - 0.05, SPH_END.z - 1.75); self.lab_end.scale = (eout((t - 27.6) / 0.4),) * 3
