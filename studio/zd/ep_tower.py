"""Episode `tower` v2 (earth.data.live, cinematic, Zack D. Films style): where your text goes. Opens on the Earth with
the question, rushes down to one cell tower at dusk, and ends back on the Earth (it loops). Runs on its own clock:
frame(t) gets seconds, and studio/zd_video.py draws the captions (CAPS, in seconds) and the cuts (CUTS).

  0.0  globe, question                              3.1  zoom cut: dropping out of the sky onto the tower
  5.7  whip: macro on the antenna panels            8.6  orbit above: the three sectors light up
  12.8 whip: rings of signal race across the fields 17.0 whip: down the cable, light runs into the fibre
  21.6 whip: rising over the map of towers           26.6 zoom cut: pulling back out to the Earth
The US count is CTIA's 2023 cell-site figure (432,469), said as "over 400,000"."""
import math, os, random
import bpy
from mathutils import Vector, Matrix, Quaternion
import kit, tower

LENGTH = 30.0
CAPS = [(0.15, 'where does your text actually go?', 'text'), (3.25, 'first, to this tower', 'tower'),
        (5.85, 'these panels catch your phone\'s signal', 'panels'), (8.75, 'every tower has 3 sides', '3 sides'),
        (10.7, 'each one covers a slice of the map', 'slice'), (12.95, 'one tower can hear phones', None),
        (14.8, 'up to 30 km away', '30 km'), (17.15, 'then your text drops into', None), (18.8, 'fibre-optic cable', 'fibre-optic'),
        (20.2, 'as pulses of light', 'light'), (21.75, 'it hops tower to tower', None), (23.8, 'the US has over 400,000', '400,000'),
        (26.75, 'and that\'s where your text goes', 'text')]
CUTS = [(3.1, 'zoom'), (5.7, 'whip', 'left'), (8.6, 'whip', 'left'), (12.8, 'whip', 'left'), (17.0, 'whip', 'down'),
        (21.6, 'whip', 'up'), (26.6, 'zoom')]
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')
NYC = (40.7, -74.0)
GLOBE = Vector((0, 0, 60000))                       # the Earth hangs far above the set; collections toggle per shot
SUN_EL, SUN_ROT = 38.0, 235.0


def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def ein(t, p=3): t = max(0.0, min(1.0, t)); return t ** p
def eout(t, p=3): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** p
def lerp(a, b, t): return a + (b - a) * t
def lerpv(a, b, t): return Vector(a).lerp(Vector(b), t)


def local_dir(lat, lon):
    """Object-space point of (lat, lon) under Blender's SPHERE image projection."""
    la, lo = math.radians(lat), math.radians(lon)
    return Vector((-math.cos(la) * math.cos(lo), -math.cos(la) * math.sin(lo), math.sin(la)))


def tex_mat(name, img, alpha_img=None, rough=None, spec_img=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    def tex(path, colour=True):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path); t.projection = 'SPHERE'
        if not colour: t.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(tc.outputs['Object'], t.inputs['Vector']); return t
    if img: nt.links.new(tex(img).outputs['Color'], b.inputs['Base Color'])
    if spec_img:
        sp = tex(spec_img, False); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.85; mr.inputs['To Max'].default_value = 0.28
        nt.links.new(sp.outputs['Color'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    elif rough is not None: b.inputs['Roughness'].default_value = rough
    if alpha_img:
        a = tex(alpha_img, False); nt.links.new(a.outputs['Color'], b.inputs['Alpha'])
        b.inputs['Base Color'].default_value = (1, 1, 1, 1)
    return m


def atmosphere_mat(sun):
    m = bpy.data.materials.new('atmo'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.2
    nt.links.new(lw.outputs['Facing'], pw.inputs[0])
    geo = nt.nodes.new('ShaderNodeNewGeometry'); dot = nt.nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = sun; nt.links.new(geo.outputs['Normal'], dot.inputs[0])
    lit = nt.nodes.new('ShaderNodeMapRange'); lit.inputs['From Min'].default_value = -0.35; lit.inputs['From Max'].default_value = 0.4
    nt.links.new(dot.outputs['Value'], lit.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; nt.links.new(pw.outputs[0], mul.inputs[0]); nt.links.new(lit.outputs['Result'], mul.inputs[1])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.32, 0.6, 1.0, 1); em.inputs['Strength'].default_value = 5.0
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mul.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    return m


class Episode:
    def __init__(self, seed=1, w=540, h=960, samples=14):
        self.sc, self.cam, self.cd, self.sky = kit.scene(w, h, samples=samples, sun_el=SUN_EL, sun_rot=SUN_ROT, strength=1.0)
        self.sc.view_settings.exposure = -0.55
        sn = bpy.data.objects['sun'].data; sn.color = (1.0, 0.94, 0.86); sn.energy = 4.0
        self.sun_dir = (bpy.data.objects['sun'].rotation_euler.to_quaternion() @ Vector((0, 0, 1))).normalized()
        self._world()
        tower.build(seed); self._town(seed)
        g = bpy.data.materials['grass'].node_tree.nodes
        for n in g:
            if n.type == 'VALTORGB': n.color_ramp.elements[0].color = (0.06, 0.13, 0.03, 1); n.color_ramp.elements[1].color = (0.11, 0.12, 0.04, 1)
        for n in bpy.data.materials['radome'].node_tree.nodes:
            if n.type == 'VALTORGB': n.color_ramp.elements[0].color = (0.6, 0.61, 0.6, 1); n.color_ramp.elements[1].color = (0.55, 0.56, 0.55, 1)
        for o in list(bpy.data.objects):
            if o.type != 'MESH' or not o.data.materials: continue
            if o.data.materials[0].name == 'grass': o.scale = (12, 12, 1)
            elif o.data.materials[0].name == 'bush' and o.location.x > 3 and o.location.y < 3: bpy.data.objects.remove(o)   # the fibre shot's foreground
        try: self.sc.view_settings.look = 'AgX - Punchy'
        except Exception: pass
        kit.lamp((0, 0, tower.H + 2.3), 40, (1, 0.05, 0.02), 0.1)
        H = tower.H
        rm = kit.mat('ring', (0.1, 0.5, 1.0), emit=(0.15, 0.6, 1.0), emit_s=14.0)
        self.rings = []
        for k in range(6):
            bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.035, location=(0, 0, -50)); o = bpy.context.object
            o.data.materials.append(rm); self.rings.append(o)
        import bmesh
        self.beams = []
        for k in range(3):
            a0 = math.radians(90 + 120 * k); m = kit.glass_glow('beam%d' % k, [(0.3, 0.8, 1.0), (1.0, 0.6, 0.25), (0.5, 1.0, 0.55)][k])
            me = bpy.data.meshes.new('pie'); bm = bmesh.new(); c0 = bm.verts.new((0, 0, 0))
            ring = [bm.verts.new((60 * math.cos(a0 + math.radians(118) * q / 24), 60 * math.sin(a0 + math.radians(118) * q / 24), 0)) for q in range(25)]
            for q in range(24): bm.faces.new((c0, ring[q], ring[q + 1]))
            bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('pie', me); self.sc.collection.objects.link(o)
            o.data.materials.append(m); o.location = (0, 0, -100); self.beams.append((o, m))
        self.key = kit.lamp((0, -6, 30), 0, (1.0, 0.85, 0.7), 1.5, 'AREA'); self.key.data.size = 4.0
        fm = kit.mat('fibre', (0, 0, 0), emit=(1.0, 0.7, 0.3), emit_s=6.0)
        self.fibre = kit.rod(fm, (3.6, 2.0, 0.65), (200, 150, 0.4), 0.06)
        self.beads = [kit.add('uv_sphere', kit.mat('bead', (0, 0, 0), emit=(1.0, 0.85, 0.5), emit_s=60.0), loc=(0, 0, -50), scale=(0.3, 0.3, 0.3), smooth=True) for _ in range(3)]
        steel = bpy.data.materials['steel']; red = bpy.data.materials['aviation']
        self.far = []; hm = kit.mat('hex', (0, 0, 0), emit=(0.3, 0.7, 1.0), emit_s=0.0)
        for i in range(-5, 6):
            for j in range(1, 10):
                x = i * 52 + (26 if j % 2 else 0); y = j * 45
                if abs(x) < 10 and y < 50: continue
                self.far.append(kit.rod(steel, (x, y, 0), (x, y, 30), 0.35)); self.far.append(kit.add('uv_sphere', red, loc=(x, y, 31), scale=(0.35, 0.35, 0.35)))
                bpy.ops.mesh.primitive_circle_add(vertices=6, radius=29, location=(x, y, 0.4), fill_type='NGON'); c = bpy.context.object
                c.data.materials.append(hm); mod = c.modifiers.new('w', 'WIREFRAME'); mod.thickness = 0.6
                self.far.append(c)
        # everything so far is the ground set; then the Earth in its own collection
        self.ground = bpy.data.collections.new('ground'); self.sc.collection.children.link(self.ground)
        for o in list(self.sc.collection.objects):
            if o.type == 'CAMERA' or o.name.startswith('sun'): continue
            self.sc.collection.objects.unlink(o); self.ground.objects.link(o)
        self.space = bpy.data.collections.new('space'); self.sc.collection.children.link(self.space)
        self._earth()

    # --- world: the dusk sky for the ground shots, black space with stars for the Earth shots
    def _world(self):
        nt = self.sc.world.node_tree; out = nt.nodes['World Output']; bg = nt.nodes['Background']
        sp = nt.nodes.new('ShaderNodeBackground'); sp.inputs['Strength'].default_value = 1.0
        vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 500
        st = nt.nodes.new('ShaderNodeMapRange'); st.inputs['From Max'].default_value = 0.03; st.inputs['To Min'].default_value = 3.0; st.inputs['To Max'].default_value = 0.0
        nt.links.new(vor.outputs['Distance'], st.inputs['Value']); nt.links.new(st.outputs['Result'], sp.inputs['Color'])
        self.wmix = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(bg.outputs[0], self.wmix.inputs[1]); nt.links.new(sp.outputs[0], self.wmix.inputs[2]); nt.links.new(self.wmix.outputs[0], out.inputs['Surface'])

    def _town(self, seed):
        """A small town to the north and farm trees: houses with roofs and lit windows, trees on the fields."""
        rnd = random.Random(seed + 5)
        walls = [kit.mat('wall%d' % k, c, rough=0.8, noise=0.1, scale=10) for k, c in enumerate([(0.75, 0.72, 0.66), (0.55, 0.32, 0.24), (0.62, 0.66, 0.70), (0.80, 0.78, 0.70)])]
        roof = kit.mat('roof', (0.16, 0.14, 0.14), rough=0.7); win = kit.mat('win', (0, 0, 0), emit=(1.0, 0.72, 0.4), emit_s=3.0)
        for gx in range(-14, 15):
            for gy in range(0, 7):
                if rnd.random() < 0.25: continue
                x = gx * 16 + rnd.uniform(-3, 3); y = 230 + gy * 18 + rnd.uniform(-3, 3); s = rnd.uniform(0.8, 1.3)
                kit.add('cube', rnd.choice(walls), loc=(x, y, 2.5 * s), scale=(4 * s, 3.5 * s, 2.5 * s))
                kit.add('cone', roof, loc=(x, y, 5 * s + 1.4 * s), rot=(0, 0, math.radians(45)), vertices=4, radius1=6.2 * s, depth=2.8 * s)
                if rnd.random() < 0.7: kit.add('cube', win, loc=(x + rnd.uniform(-2, 2), y - 3.52 * s, 2.6 * s), scale=(0.7, 0.05, 0.6))
        trunk = kit.mat('trunk', (0.12, 0.08, 0.05), rough=0.9); leaf = kit.mat('leaf', (0.10, 0.22, 0.05), rough=0.8, noise=0.5, scale=3, col2=(0.05, 0.12, 0.03))
        for _ in range(260):
            a = rnd.uniform(0, 2 * math.pi); r_ = rnd.uniform(25, 220); x, y = r_ * math.cos(a), r_ * math.sin(a)
            if r_ < 40 or abs(y - 0.75 * x) < 14 and x > 0: continue
            s = rnd.uniform(2.5, 5.0)
            kit.add('cylinder', trunk, loc=(x, y, s * 0.5), scale=(0.25, 0.25, s * 0.5), vertices=8)
            for q in range(3):
                dx, dy, dz = rnd.uniform(-0.4, 0.4) * s, rnd.uniform(-0.4, 0.4) * s, rnd.uniform(-0.2, 0.3) * s; k = rnd.uniform(0.4, 0.6) * s
                kit.add('ico_sphere', leaf, loc=(x + dx, y + dy, s * 1.25 + dz), scale=(k, k, k * 1.1), subdivisions=3, smooth=True)

    def _earth(self):
        prev = set(bpy.data.objects)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=192, ring_count=96, location=GLOBE); self.earth = bpy.context.object
        bpy.ops.object.shade_smooth()
        self.earth.data.materials.append(tex_mat('earth', os.path.join(ASSETS, 'earth_day.jpg'), spec_img=os.path.join(ASSETS, 'earth_spec.png')))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1.006, segments=192, ring_count=96, location=GLOBE); self.clouds = bpy.context.object
        bpy.ops.object.shade_smooth(); self.clouds.data.materials.append(tex_mat('clouds', None, alpha_img=os.path.join(ASSETS, 'earth_clouds.png'), rough=0.9))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1.03, segments=128, ring_count=64, location=GLOBE); self.atmo = bpy.context.object
        bpy.ops.object.shade_smooth(); self.atmo.data.materials.append(atmosphere_mat(self.sun_dir))
        for o in set(bpy.data.objects) - prev:
            for c in o.users_collection: c.objects.unlink(o)
            self.space.objects.link(o)
        # turn the Earth so New York faces a direction 72 degrees from the sun (late afternoon there), north up
        s = self.sun_dir; up = Vector((0, 0, 1))
        side = s.cross(up).normalized()
        self.n_nyc = (Quaternion(side, math.radians(-48)) @ s).normalized()
        p = local_dir(*NYC); north = Vector((0, 0, 1)) - p * p.z; north.normalize()
        n_up = up - self.n_nyc * self.n_nyc.dot(up); n_up.normalize()
        A = Matrix((p, north, p.cross(north))).transposed(); B = Matrix((self.n_nyc, n_up, self.n_nyc.cross(n_up))).transposed()
        self.R = (B @ A.inverted()).to_quaternion()
        for o in (self.earth, self.clouds): o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = self.R

    def globe_cam(self, d, ang, lens):
        """Camera at distance d (Earth radii) from the centre, `ang` degrees off the New York direction, looking at it."""
        up = Vector((0, 0, 1)); n = self.n_nyc; side = n.cross(up).normalized()
        v = Quaternion(side, math.radians(ang)) @ n
        kit.look(self.cam, GLOBE + v * d, GLOBE + n * (0.0 if d > 1.6 else lerp(1.0, 0.0, (d - 1.12) / 0.48)), lens=lens, fstop=64)

    def mode(self, space):
        self.space.hide_render = not space; self.ground.hide_render = space
        self.wmix.inputs[0].default_value = 1.0 if space else 0.0
        self.cam.data.clip_start = 0.0005 if space else 0.05; self.cam.data.clip_end = 100 if space else 5000

    def frame(self, t):
        cam = self.cam; H = tower.H; zt = H - 1.6
        self.clouds.rotation_quaternion = self.R @ Quaternion((0, 0, 1), t * 0.004)
        if t < 3.1 or t >= 26.6:
            self.mode(True)
            if t < 3.1:
                u = t / 3.1
                d = lerp(3.6, 2.9, ease(u / 0.68)) if u < 0.68 else lerp(2.9, 1.12, ein((u - 0.68) / 0.32, 2.4))
                ang = lerp(28, 12, ease(u / 0.68)) * (1 - ein((u - 0.68) / 0.32, 2)); lens = lerp(40, 30, ein((u - 0.68) / 0.32))
                self.globe_cam(d, ang, lens)
            else:
                u = (t - 26.6) / 3.4; self.globe_cam(lerp(1.12, 3.6, eout(u, 3)), lerp(0, 28, eout(u)), lerp(30, 40, eout(u)))
            return
        self.mode(False)
        if t < 5.7:                       # dropping out of the sky onto the tower top
            u = eout((t - 3.1) / 2.6, 3)
            kit.look(cam, lerpv((-60, -160, 420), (5.5, -9.0, H + 3.0), u), lerpv((0, 40, 0), (0, 0, H - 2.5), eout((t - 3.1) / 2.6, 2)), lens=lerp(18, 28, u), fstop=11)
        elif t < 8.6:                     # macro on the panels, trucking right to left
            u = (t - 5.7) / 2.9; e = 1 - (1 - u) ** 2.2
            kit.look(cam, lerpv((5.2, -6.4, zt - 1.6), (2.8, -4.6, zt - 0.6), e), (1.0, -1.95, zt + 0.1), lens=32, fstop=2.8)
        elif t < 12.8:                    # orbit above as the sectors light up
            u = ease((t - 8.6) / 4.2); a = math.radians(-110 + 90 * u)
            kit.look(cam, (75 * math.cos(a), 75 * math.sin(a), H + 55 - 10 * u), (0, 0, 4), lens=22, fstop=16)
        elif t < 17.0:                    # rings racing over the fields toward the town
            u = (t - 12.8) / 4.2; e = 1 - (1 - u) ** 2
            kit.look(cam, lerpv((-14, -18, H + 6), (-9, -6, H + 12), e), lerpv((0, 30, H - 10), (0, 160, 4), e), lens=lerp(24, 20, e), fstop=16)
        elif t < 21.6:                    # down the cable, light runs into the fibre and away
            u = (t - 17.0) / 4.6; e = 1 - (1 - u) ** 2.5
            kit.look(cam, lerpv((7, -6, 10), (9, -11, 5.5), e), lerpv((2.5, 1.0, 4.0), (60, 45, 0.5), e), lens=lerp(30, 24, e), fstop=8)
        else:                             # rising over the field of towers, faster at the end
            u = (t - 21.6) / 5.0; e = ease(u) * 0.75 + ein(u, 3) * 0.25
            kit.look(cam, lerpv((-30, -60, 18), (-20, -140, 330), e), lerpv((0, 40, 12), (0, 200, 0), e), lens=lerp(24, 20, e), fstop=16)
        if 5.7 <= t < 8.6: self.key.location = (4.0, -7.5, zt + 2.0); self.key.rotation_euler = (math.radians(70), 0, math.radians(25)); self.key.data.energy = 600
        elif 17.0 <= t < 21.6: self.key.location = (8.0, -4.0, 4.0); self.key.rotation_euler = (math.radians(65), 0, math.radians(60)); self.key.data.energy = 400
        else: self.key.data.energy = 0
        for k, o in enumerate(self.rings):
            if 12.8 <= t < 17.0:
                ph = ((t - 12.8) * 0.42 + k / len(self.rings)) % 1.0
                o.rotation_euler = (math.radians(90), 0, 0); o.location = (0, 3.0 + ph * 150, zt - ph * 26)
                s = 1.0 + ph * 22; o.scale = (s, s, s)
            else: o.location = (0, 0, -80)
        for k_, (o, m) in enumerate(self.beams):
            on = ease((t - 9.2 - 0.55 * k_) / 0.5) if 8.6 <= t < 12.8 else 0.0
            o.location = (0, 0, 1.0) if on > 0 else (0, 0, -200)
            m.node_tree.nodes['Emission'].inputs['Strength'].default_value = 1.2 * on
        for k, bd in enumerate(self.beads):
            if 18.0 <= t < 21.6:
                ph = ((t - 18.0) * 0.6 + k / 3) % 1.0
                bd.location = lerpv((3.6, 2.0, 0.7), (200, 150, 0.45), ph ** 1.6)
            else: bd.location = (0, 0, -60)
        show = t >= 21.6
        for o in self.far: o.hide_render = not show
        on = ease((t - 22.6) / 1.2) if show else 0.0
        bpy.data.materials['hex'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 4.0 * on
