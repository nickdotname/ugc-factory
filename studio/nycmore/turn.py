"""The pigeon on a turntable, eight ways round: python studio/nycmore/render.py turn OUT --frames 0,1,2,3,4,5,6,7 --scale 60 --spp 48"""
import math
import bpy
from mathutils import Matrix, Vector
from . import bl
from .bird import Pigeon, flap


class Set:
    def __init__(self, spp=48, scale=60):
        self.s, S = bl.setup('sunset', spp, scale, exposure=0.0, clouds=False); s = self.s; s.render.resolution_x, s.render.resolution_y = 1200, 1200; s.render.use_motion_blur = False; self.b = Pigeon(); bl.HAZE['tree'] = None
        n = 48; prof = [(-9, 0), (3, 0)] + [(3 + 2.2 * math.sin(a), 2.2 - 2.2 * math.cos(a)) for a in [k * math.pi / 2 / 14 for k in range(1, 15)]] + [(5.2, 9)]; v = [(x, y, z) for y, z in prof for x in (-14, 14)]; f = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(len(prof) - 1)]; bl.mesh('sweep', v, f, bl.plain('sweep', '#f6b394', .9, noise=.05), smooth=True)
        H = bl.Heap(); H.lathe((0, 0, -.16), [(.98, 0), (1.0, .02), (1.0, .14), (.97, .16), (.001, .16)], '#e6bda6', 72); H.make('plinth', bl.plain('plinth', '#ffffff', .6, vert=True, noise=.1))
        for o in bpy.data.objects:
            if o.name == 'sweep': o.location.z = -.16
        bpy.data.objects['sun'].rotation_euler = Vector((-.55, -.75, .62)).to_track_quat('Z', 'Y').to_euler(); c = bpy.data.cameras.new('c'); o = bl.link(bpy.data.objects.new('c', c)); s.camera = o; c.lens = 62; o.location = (0, -5.0, 1.25); o.rotation_euler = (Vector((0, 0, .60)) - o.location).to_track_quat('-Z', 'Y').to_euler()
        for p, e, sz, col in (((3.2, -2.6, 2.6), 170, 2.4, '#ffe2cf'), ((-3, 1.5, 3.2), 260, 1.6, '#cfc4ff')): l = bpy.data.lights.new('a', 'AREA'); l.energy = e; l.size = sz; l.color = bl.lin(col); q = bl.link(bpy.data.objects.new('a', l)); q.location = p; q.rotation_euler = (Vector(p) - Vector((0, 0, .6))).to_track_quat('Z', 'Y').to_euler()

    def frame(self, i):
        a = -30 + 45 * i
        if i == 7: w, l, o = flap(.19); self.b.pose(fly=1.0, wing=w, lag=l, open=o, tail=.6, beak=.5, legs=.7); self.b.root.location = (0, 0, .12)
        else: self.b.pose(lid=.24); self.b.root.location = (0, 0, 0)
        self.b.root.rotation_euler = (0, 0, math.radians(a))
