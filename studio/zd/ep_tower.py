"""Episode `tower` (earth.data.live, cinematic): how your phone reaches a cell tower, at night.

Shots on beats (64 beats): each opens moving. Captions are drawn later by studio/zd_video.py from CAPS.
  0-8    macro on an antenna panel, the red light behind, slow push           "this box is talking to your phone"
  8-16   low wide: the tower against the night, town lights                   "right now"
  16-26  above the platform, three coverage beams sweep out                   "each side covers one slice"
  26-38  rings of signal race from the antenna across the fields              "up to 30 km away"
  38-48  down the cables to the cabinet, light running in the fibre           "then it's fibre"
  48-64  rising high: towers to the horizon, each with its cell of the map    "418,887 towers like this in the US"
The US count is CTIA's 2023 cell-site figure (432,469 sites), rounded to "over 400,000" on screen."""
import math, random
import bpy
from mathutils import Vector
import kit, tower

CAPS = [(0.2, 'this box is talking to', None), (3.5, 'your phone', 'phone'), (8, 'right now', None),
        (16, 'every tower has 3 sides', '3 sides'), (21, 'each covers one slice of the map', 'slice'),
        (26, 'the signal reaches', None), (30, 'up to 30 km away', '30 km'), (38, 'then it drops into', None),
        (41.5, 'fibre-optic cable', 'fibre-optic'), (48, 'the US has', None), (51, 'over 400,000 of them', '400,000')]
BEATS = 64


def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


def lerpv(a, b, t): return Vector(a).lerp(Vector(b), t)


class Episode:
    def __init__(self, seed=1, w=540, h=960, samples=14):
        self.sc, self.cam, self.cd, _ = kit.scene(w, h, samples=samples, night=True)
        tower.build(seed); tower.night_dressing(seed)
        self.rings = []; rm = kit.mat('ring', (0, 0, 0), emit=(0.30, 0.70, 1.0), emit_s=2.5)
        for k in range(6):
            bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.012, location=(0, 0, -50)); o = bpy.context.object
            o.data.materials.append(rm); o.rotation_euler = (math.radians(90), 0, math.radians(-30)); self.rings.append(o)
        # three coverage slices on the ground: 120-degree pies around the tower
        self.beams = []
        for k in range(3):
            a0 = math.radians(90 + 120 * k + 60 - 60); m = kit.glass_glow('beam%d' % k, [(0.3, 0.8, 1.0), (1.0, 0.6, 0.25), (0.5, 1.0, 0.55)][k])
            import bmesh
            me = bpy.data.meshes.new('pie'); bm = bmesh.new(); c0 = bm.verts.new((0, 0, 0))
            ring = [bm.verts.new((45 * math.cos(a0 + math.radians(120) * q / 24), 45 * math.sin(a0 + math.radians(120) * q / 24), 0)) for q in range(25)]
            for q in range(24): bm.faces.new((c0, ring[q], ring[q + 1]))
            bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('pie', me); bpy.context.scene.collection.objects.link(o)
            o.data.materials.append(m); o.location = (0, 0, -100); self.beams.append((o, m))
        # a key light that follows the hero shots (panels, cables)
        self.key = kit.lamp((0, -6, 30), 0, (0.85, 0.9, 1.0), 1.5, 'AREA'); self.key.data.size = 3.0
        # the fibre: a glowing line from the cabinet across the fields to the town, and a bead of light racing along it
        fm = kit.mat('fibre', (0, 0, 0), emit=(1.0, 0.7, 0.3), emit_s=4.0)
        self.fibre = kit.rod(fm, (3.6, 2.0, 0.65), (200, 150, 0.4), 0.05)
        # light running in the fibre: a glowing bead
        self.bead = kit.add('uv_sphere', kit.mat('bead', (0, 0, 0), emit=(1.0, 0.8, 0.4), emit_s=40.0), loc=(0, 0, -50), scale=(0.06, 0.06, 0.06), smooth=True)
        # far towers for the last shot: simple lattice silhouettes with red lights, and glowing hexagon cells on the ground
        rnd = random.Random(seed); steel = bpy.data.materials['steel']; red = bpy.data.materials['aviation']
        self.far = []; self.hexes = []; hm = kit.mat('hex', (0, 0, 0), emit=(0.25, 0.65, 1.0), emit_s=0.0)
        for i in range(-4, 5):
            for j in range(1, 9):
                x = i * 52 + (26 if j % 2 else 0); y = j * 45
                if abs(x) < 10 and y < 50: continue
                self.far.append(kit.rod(steel, (x, y, 0), (x, y, 30), 0.35)); self.far.append(kit.add('uv_sphere', red, loc=(x, y, 31), scale=(0.25, 0.25, 0.25)))
                bpy.ops.mesh.primitive_circle_add(vertices=6, radius=29, location=(x, y, 0.4), fill_type='NGON'); c = bpy.context.object
                c.data.materials.append(hm); mod = c.modifiers.new('w', 'WIREFRAME'); mod.thickness = 0.5
                self.hexes.append(c)

    def frame(self, b):
        cam = self.cam; H = tower.H
        # --- camera, shot by shot
        if b < 8:
            t = ease(b / 8); zt = H - 1.6; kit.look(cam, lerpv((3.4, -5.6, zt - 1.0), (2.6, -4.3, zt - 0.5), t), (1.0, -1.95, zt + 0.1), lens=35, fstop=2.0)
        elif b < 16:
            t = ease((b - 8) / 8); kit.look(cam, lerpv((-10, -26, 1.4), (-8, -21, 1.8), t), (0, 0, 17 + 3 * t), lens=20, fstop=8)
        elif b < 26:
            t = ease((b - 16) / 10); a = math.radians(-60 + 80 * t)
            kit.look(cam, (70 * math.cos(a), 70 * math.sin(a), H + 45 - 6 * t), (0, 0, H - 10), lens=24, fstop=11)
        elif b < 38:
            t = ease((b - 26) / 12); kit.look(cam, lerpv((3, 9, H + 1.5), (4, 14, H + 6), t), (0, -50, H - 12 - 6 * t), lens=lerp(30, 24, t), fstop=11)
        elif b < 48:
            t = ease((b - 38) / 10); kit.look(cam, lerpv((9, -6, 1.6), (14, -14, 3.0), t), lerpv((3.6, 2.0, 1.2), (40, 30, 0.5), t), lens=lerp(32, 26, t), fstop=5.6)
        else:
            t = ease((b - 48) / 16); kit.look(cam, lerpv((-30, -50, 12), (-40, -120, 140), t), lerpv((0, 0, 15), (0, 150, 0), t), lens=lerp(26, 22, t), fstop=11)
        # --- the key light: on for the macro and the cable shots
        zt = H - 1.6
        if b < 8: self.key.location = (-1.5, -5.5, zt + 2.0); self.key.rotation_euler = (math.radians(65), 0, math.radians(-20)); self.key.data.energy = 350
        elif 38 <= b < 48: self.key.location = (6.5, -3.5, 3.0); self.key.rotation_euler = (math.radians(70), 0, math.radians(50)); self.key.data.energy = 250
        else: self.key.data.energy = 0
        # --- signal rings: from the sector facing the fields, racing outward
        for k, o in enumerate(self.rings):
            if 22 <= b < 40:
                ph = ((b - 22) * 0.35 + k / len(self.rings)) % 1.0
                o.rotation_euler = (math.radians(90), 0, 0)
                o.location = (0, -2.2 - ph * 70, H - 1.6 - ph * 18)
                s = 1.0 + ph * 16; o.scale = (s, s, s)
            else:
                o.location = (0, 0, -80)
        # --- coverage beams
        for o, m in self.beams:
            k_ = self.beams.index((o, m)); on = ease((b - 17 - 1.2 * k_) / 1.2) if 16 <= b < 26 else 0.0
            o.location = (0, 0, 1.2) if on > 0 else (0, 0, -200)
            m.node_tree.nodes['Emission'].inputs['Strength'].default_value = 0.6 * on
        # --- the fibre bead
        if 39 <= b < 48:
            t = ((b - 39) * 0.5) % 1.0
            self.bead.location = lerpv((3.6, 2.0, 0.7), (200, 150, 0.45), t ** 2); self.bead.scale = (0.25, 0.25, 0.25)
        else:
            self.bead.location = (0, 0, -60)
        # --- hexagon cells light up in the last shot
        for o in self.far + self.hexes:
            if 'z0' not in o: o['z0'] = o.location.z
            o.location.z = o['z0'] if b >= 47.5 else o['z0'] - 500
        on = ease((b - 50) / 2.0) if b > 49 else 0.0
        bpy.data.materials['hex'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 3.0 * on


def lerp(a, b, t): return a + (b - a) * t
