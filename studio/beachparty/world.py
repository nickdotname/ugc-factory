"""The beach, the stage, the crowd and the two of them, for Blender's Cycles. python world.py JOB.json
JOB: tune (tune.py's json), out (folder), frames, res [w, h], samples. Writes linear half-float EXRs, haze depth in the alpha, for film.py.
Every dancer is an instance: the ~600 share a few dozen meshes (body x dance x offset) that are re-posed for every picture, so all of them are on the beat."""
import json, math, os, sys, time
import bpy
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import beast, people, plan, mats
from beast import smooth, hop, dip, snap
from mats import lin
PI = math.pi; PAL = ['#ff3d9a', '#22d3ff', '#ffb52e', '#8b5cff', '#3dffb0']; FIRE = ['#ff4f8b', '#ffc24a', '#45d6ff', '#b678ff']
CROWD = [('#3566e0', '#59e0ff'), ('#1f9c92', '#b6ff5c'), ('#7a48d8', '#ff6ad5'), ('#2b88c9', '#ffd24a'), ('#5146c9', '#5cffc8'), ('#b0489f', '#7fe3ff'), ('#2c6f9e', '#ff9a5c'), ('#3da06a', '#ffe36a')]


shore, land = plan.shore, plan.land


class World:
    def __init__(self, tune, quick=False):
        self.T = tune; bpy.ops.wm.read_factory_settings(use_empty=True); self.s = bpy.context.scene; self.col = self.s.collection; self.rng = np.random.default_rng(11); self.quick = quick
        self.m = dict(skin=mats.skin(), big=mats.skin(True), eye=mats.eye(), mouth=mats.mouth(), crest=mats.crest(), glow=mats.glow(), lamp=mats.lamp(), beam=mats.beam(), haze=mats.beam('laser', .6), sand=mats.sand(), water=mats.water(), tint=mats.tinted(.55), gloss=mats.tinted(.18, Coat_Weight=.6), dark=mats.plain('#15141c', .45), wood=mats.tinted(.75), leaf=mats.plain('#1f5a38', .55), metal=mats.plain('#8d93a5', .3, Metallic=.9)); self.m['toon'] = t = mats.Mat('toon'); t.set(Base_Color=t.attr('col', out='Color'), Roughness=.5, Sheen_Weight=.25, Coat_Weight=.1)
        self.sky = mats.sky(); self.prims(); self.ground(); self.stage(); self.props(); self.litter(); self.crowd(); self.cast(); self.lights(); self.fire(); self.drops(); self.shot = None
        c = bpy.data.cameras.new('cam'); self.cam = bpy.data.objects.new('cam', c); self.col.objects.link(self.cam); self.s.camera = self.cam; c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 36; c.clip_start = .05; c.clip_end = 1500; self.cam.rotation_mode = 'QUATERNION'; c.dof.use_dof = True

    # ------------------------------------------------------------ making things
    def mesh(self, name, V, F, mat, smoothed=True, attrs=(), idx=None):
        me = bpy.data.meshes.new(name); V = np.asarray(V, np.float32); F = np.asarray(F, np.int32); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); k = F.shape[1]; me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32) * k); me.polygons.foreach_set('loop_total', np.full(len(F), k, np.int32)); me.polygons.foreach_set('use_smooth', np.full(len(F), smoothed))
        for m in (mat if isinstance(mat, (list, tuple)) else [mat]): me.materials.append(self.m[m].m)
        if idx is not None: me.polygons.foreach_set('material_index', idx)
        for n, a in attrs:
            a = np.asarray(a, np.float32); x = me.attributes.new(n, {1: 'FLOAT', 3: 'FLOAT_VECTOR', 4: 'FLOAT_COLOR'}[1 if a.ndim == 1 else a.shape[1]], 'POINT'); x.data.foreach_set({1: 'value', 3: 'vector', 4: 'color'}[1 if a.ndim == 1 else a.shape[1]], a.ravel())
        me.update(calc_edges=True); return me

    def obj(self, me, loc=(0, 0, 0), scale=1.0, rot=(0, 0, 0), color=None, power=1.0, glow=None, lit=1.0):
        o = bpy.data.objects.new(me.name, me); self.col.objects.link(o); o.location = loc; o.scale = (scale,) * 3 if np.isscalar(scale) else scale; o.rotation_euler = rot
        if color is not None: o.color = (*lin(color)[:3], power)
        if glow is not None: o['glow'] = list(lin(glow)[:3]); o['lit'] = float(lit)
        return o

    def move(self, me, V): me.attributes['position'].data.foreach_set('vector', np.asarray(V, np.float32).ravel()); me.update()

    def prims(self):
        V = np.array([(i, j, k) for i in (-.5, .5) for j in (-.5, .5) for k in (-.5, .5)]); self.F6 = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); self.P = {}
        for m in ('lamp', 'dark', 'wood', 'metal', 'tint'): self.P['box', m] = self.mesh('box_' + m, V, self.F6, m, False)
        a = np.linspace(0, 2 * PI, 25)[:-1]; c = np.stack([np.cos(a), np.sin(a)], -1); cyl = np.concatenate([np.c_[c, 0 * a], np.c_[c, 0 * a + 1]]); Fc = beast.grid_faces(2, 24, 0, True); t = np.r_[np.zeros(24), np.ones(24)]
        for m in ('beam', 'haze', 'metal', 'lamp', 'wood', 'dark'): self.P['cyl', m] = self.mesh('cyl_' + m, cyl, Fc, m, attrs=[('m1', t)])
        rows = 12; z = np.linspace(0, 1, rows); cone = np.concatenate([np.c_[c * (.05 + .95 * q), 0 * a + q] for q in z]); self.P['cone', 'beam'] = self.mesh('cone', cone, beast.grid_faces(rows, 24, 0, True), 'beam', attrs=[('m1', np.repeat(z, 24))])
        u, v = np.meshgrid(np.linspace(0, PI, 13), a, indexing='ij'); S = np.stack([np.sin(u) * np.cos(v), np.sin(u) * np.sin(v), np.cos(u)], -1).reshape(-1, 3)
        for m in ('lamp', 'gloss', 'dark', 'tint', 'metal'): self.P['ball', m] = self.mesh('ball_' + m, S, beast.grid_faces(13, 24, 0, True)[:, ::-1], m)
        disc = np.concatenate([[[0, 0, 0]], np.c_[c, 0 * a]]); self.P['disc', 'dark'] = self.mesh('disc', disc, [(0, 1 + i, 1 + (i + 1) % 24) for i in range(24)], 'dark', False); self.P['disc', 'lamp'] = self.mesh('disc_l', disc, [(0, 1 + i, 1 + (i + 1) % 24) for i in range(24)], 'lamp', False)

    def put(self, kind, mat, loc, scale=1.0, rot=(0, 0, 0), color=None, power=1.0): return self.obj(self.P[kind, mat], loc, scale, rot, color, power)

    def rod(self, a, b, r, mat, color=None, power=1.0, kind='cyl', ob=None):
        a, b = Vector(a), Vector(b); d = b - a; o = ob or self.put(kind, mat, a, 1, color=color, power=power); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y'); o.location = a; o.scale = (r, r, d.length); return o

    def tube(self, C, r, mat, seg=10, color=None, power=1.0):
        C = np.asarray(C, float); T = beast.unit(np.gradient(C, axis=0)); ref = np.array([0, 1., 0]) if abs(T[:, 1]).max() < .9 else np.array([0, 0, 1.]); X = beast.unit(np.cross(T, ref)); Y = np.cross(T, X); a = np.linspace(0, 2 * PI, seg, endpoint=False); r = np.broadcast_to(r, len(C)); V = C[:, None] + (np.cos(a)[None, :, None] * X[:, None] + np.sin(a)[None, :, None] * Y[:, None]) * r[:, None, None]; return self.obj(self.mesh('tube', V.reshape(-1, 3), beast.grid_faces(len(C), seg, 0, True), mat), color=color, power=power)

    # ------------------------------------------------------------ the place
    def ground(self):
        g = lambda n, a, b, k: a + (b - a) * (.5 + .5 * np.sinh(np.linspace(-k, k, n)) / np.sinh(k)); x = g(260, -140, 140, 2.6); y = np.concatenate([np.linspace(-150, -46, 40)[:-1], np.linspace(-46, 14, 260)]); X, Y = np.meshgrid(x, y, indexing='ij'); Z = land(X, Y); self.mesh_sand = self.obj(self.mesh('sand', np.stack([X, Y, Z], -1).reshape(-1, 3), beast.grid_faces(len(x), len(y), 0), 'sand', attrs=[('m1', shore(X, Y).ravel())]))
        x = g(230, -420, 420, 3.6); y = np.concatenate([g(230, -60, 110, 1.2), np.geomspace(114, 700, 24)]); X, Y = np.meshgrid(x, y, indexing='ij'); self.wx, self.wy = X, Y; self.wsd = -shore(X, Y); self.water = self.mesh('water', np.stack([X, Y, 0 * X], -1).reshape(-1, 3), beast.grid_faces(len(x), len(y), 0), 'water', attrs=[('m1', np.clip(self.wsd, -30, 90).ravel()), ('m2', np.zeros(X.size))]); self.obj(self.water)

    def sea(self, b, gz, aw):
        w = 2 * PI / 64; X, Y = self.wx, self.wy; amp = .035 + .16 * smooth(self.wsd, 2, 30); r = np.random.default_rng(3); Z = 0 * X
        for k in range(7): a = r.uniform(-.9, .9) - PI / 2; L = r.uniform(3.5, 13); n = round(64 / (L ** .5 * 2.2)); Z += amp * (.42 if L > 7 else .25) * np.sin((X * np.cos(a) + Y * np.sin(a)) * 2 * PI / L - n * w * b + r.uniform(0, 6))
        D = np.hypot(X - plan.GIANT[0], Y - plan.GIANT[1]); ex = lambda b0: max(0., b - b0); R0 = 11.6 if aw > .3 else 8.6; stir = np.exp(-((D - R0) / 1.5) ** 2) * smooth(b, 29.3, 30.4) * (.55 + .45 * dip(b)); near = np.exp(-((D - 3.9) / .9) ** 2) * .5 * (28 <= b < 29.5)
        if b > 29: Z += .35 * np.sin(D * 1.1 - (b - 29) * 1.9) * np.exp(-np.maximum(0, D - R0) / 11) * smooth(b, 29.2, 31) * (D > R0 - 3)
        for q in ((28.2, .35), (32.3, 1.3), (33.4, 1.0)):
            t = ex(q[0])
            if 0 < t < 7: rr = (3.4 if q[1] < .5 else 8.0) + t * 2.6; g = np.exp(-((D - rr) / (1.0 + .25 * t)) ** 2) * np.exp(-t * .42) * q[1]; Z += g * .9; stir = stir + g * 1.0
        churn = np.exp(-np.maximum(0, D - R0) / 4.5) * smooth(b, 32.2, 33.6) * (.75 - .35 * smooth(b, 40, 60)); self.move(self.water, np.stack([X, Y, Z], -1).reshape(-1, 3)); self.water.attributes['m2'].data.foreach_set('value', np.clip(stir + near + churn, 0, 1.5).astype(np.float32).ravel()); m = self.m['water']; m['dx'] = 2.0 * math.cos(w * b * 2); m['dy'] = 2.0 * math.sin(w * b * 2); m['dz'] = 1.2 * math.sin(w * b * 3); m['run'] = -b * 3.4 * 2 / 16

    def stage(self):
        w = lambda *a, **k: self.put('box', 'wood', *a, **k); r = self.rng; self.top = 1.7
        for i in range(24): x = -6 + (i + .5) * .5; w((x, 1.6, self.top - .06 - r.uniform(0, .012)), (.485, 5.6, .12), color=(.36, .19, .09) if r.random() < .5 else (.28, .14, .07))
        for i in range(30): x = -6 + (i + .5) * .4; w((x, -1.22, .82), (.37, .08, 1.62 + r.uniform(-.05, .05)), (0, 0, r.uniform(-.015, .015)), color=(.24, .11, .06))
        self.edge = [self.put('box', 'lamp', (0, -1.30, self.top - .02), (12.1, .05, .06)), self.put('box', 'lamp', (0, -1.28, .30), (12.0, .05, .05))]
        for x in (-5.5, -2, 2, 5.5): self.rod((x, 4.0, -1.5), (x, 4.0, 1.7), .14, 'wood', (.2, .1, .05))
        # decks: a shell-fronted desk with a wall of little lamps, one column for each band of the song
        self.put('box', 'dark', (0, .95, self.top + .52), (3.7, .75, 1.04)); self.put('box', 'metal', (0, .95, self.top + 1.06), (3.8, .85, .04)); self.led = []
        for i in range(16):
            for j in range(6): self.led.append((i, j, self.put('box', 'lamp', (-1.72 + i * .2293, .565, self.top + .12 + j * .158), (.185, .03, .115))))
        self.plat = []
        for z in (-1, 1): self.plat.append(self.put('cyl', 'metal', (z * .95, .98, self.top + 1.08), (.29, .29, .05))); self.put('disc', 'dark', (z * .95, .98, self.top + 1.133), .28); self.plat.append(self.put('box', 'lamp', (z * .95, .98, self.top + 1.137), (.44, .025, .006), color='#ffffff', power=2))
        self.put('box', 'dark', (0, .98, self.top + 1.10), (.55, .55, .06)); self.knobs = [self.put('ball', 'lamp', (-.2 + .13 * (k % 4), .80 + .13 * (k // 4), self.top + 1.14), .022, color=PAL[k % 5], power=4) for k in range(12)]
        # speakers, their cones pushed by the bass
        self.cones = []; self.tw = []
        for z in (-1, 1):
            for j in range(4): x = z * (7.35 - .10 * j); q = .95 + j * 1.42; self.put('box', 'dark', (x, .2 - .08 * j, q), (1.9, 1.35, 1.38)); y = -.49 - .08 * j; self.put('cyl', 'metal', (x, y, q), (.60, .60, .03), (PI / 2, 0, 0)); self.cones.append((self.put('ball', 'dark', (x, y, q), (.52, .14, .52)), y)); self.tw.append(self.put('ball', 'lamp', (x, y, q), (.13, .10, .13), color=PAL[j]))
        # arches of light, each a rib of the shell: over the decks and on out into the sea
        self.arch = []
        for k, (y, R) in enumerate(((3.6, 5.3), (6.3, 6.0), (9.3, 6.9), (12.6, 8.0))):
            a = np.linspace(-.12, PI + .12, 60); C = np.stack([np.cos(a) * R, 0 * a + y, np.sin(a) * R * .98 + 1.1], -1); self.tube(C, .11, 'dark'); l = [self.tube(C[2 + 8 * i:2 + 8 * i + 8] - [0, .11, 0], .052, 'lamp', 8, PAL[k], 5) for i in range(7)]; self.arch.append(l)
            for z in (0, -1): self.rod(C[z] - [0, 0, 3], C[z], .13, 'dark')
        for z in (-1, 1): self.rod((z * 5.6, .2, 1.7), (z * 5.6, .2, 6.5), .09, 'metal')
        self.rod((-5.6, .2, 6.5), (5.6, .2, 6.5), .09, 'metal'); self.head = []
        for i in range(8): x = -4.9 + i * 1.4; self.put('box', 'dark', (x, .2, 6.25), (.34, .34, .42)); self.head.append((x, self.put('cone', 'beam', (x, .2, 6.0), 1, color=PAL[i % 5], power=0), self.put('ball', 'lamp', (x, .05, 5.95), .15, color=PAL[i % 5], power=6)))
        self.high = [(x, self.put('cone', 'beam', (x, 4.4, 1.5), 1, color='#ffffff', power=0)) for x in (-9.5, -8, -6.6, 6.6, 8, 9.5)]
        self.las = [self.put('cyl', 'haze', (0, 0, 0), 1, color=PAL[1], power=0) for _ in range(20)]

    def props(self):
        r = self.rng; self.moon = self.put('ball', 'lamp', (-120, 420, 190), 17, color='#ffe9c4', power=2.6)
        for x, y, h, ln in ((-15.5, -9, 8.5, 2.6), (15.8, -7.5, 9.5, -2.8), (-17.5, -20, 10.5, 1.8), (18.0, -19, 8.2, -1.6), (-14.5, -33, 9.5, 2.2), (15, -34, 10.5, -2.4), (-24, -34, 9, 1), (25, -36, 8, -1), (6, -40, 9, 1.5), (-6, -42, 10, -1.2)):
            t = np.linspace(0, 1, 14); z0 = float(land(np.array(x), np.array(y))); C = np.stack([x + ln * t ** 1.8, y + 0 * t, z0 - .4 + (h + .4) * t], -1); self.tube(C, .24 - .11 * t + .015 * (np.arange(14) % 2), 'wood', 10, (.20, .13, .08)); top = C[-1]
            for k in range(13):
                a = k * 2.4 + r.uniform(-.2, .2); L = r.uniform(2.8, 3.8); u = np.linspace(0, 1, 16); up = r.uniform(.25, .9); mid = np.stack([np.cos(a) * L * u * (1 - .18 * u), np.sin(a) * L * u * (1 - .18 * u), up * L * u * .7 - L * .85 * u ** 2], -1) + top; sd = np.array([-np.sin(a), np.cos(a), 0]); V, F = [], []
                for i in range(1, 16):
                    for s in (-1, 1): l = .75 * math.sin(PI * min(1, u[i] * .92 + .06)) ** .6; q = mid[i]; e = q + sd * s * l + (mid[i] - mid[i - 1]) * 1.1 - [0, 0, l * .45]; n = len(V); V += [mid[i - 1], q, e, (mid[i - 1] + e) / 2 + [0, 0, .02]]; F.append((n, n + 1, n + 2, n + 3))
                self.obj(self.mesh('frond', V, F, 'leaf', False))
        # strings of bulbs along both sides of the floor and over it
        poles = [(s * 13.6, y, float(land(np.array(s * 13.6), np.array(float(y)))) + 4.6) for y in (-6, -14, -22, -29) for s in (-1, 1)]; self.bulb = []
        for p in poles: self.rod((p[0], p[1], 0), p, .07, 'wood', (.25, .15, .09))
        for i, j in [(0, 2), (2, 4), (4, 6), (1, 3), (3, 5), (5, 7), (2, 3), (4, 5), (6, 7)]:
            a, c = np.array(poles[i]), np.array(poles[j]); n = int(np.linalg.norm(a - c) / .85); t = np.linspace(0, 1, n)[:, None]; C = a * (1 - t) + c * t - [0, 0, 1.0] * (4 * t * (1 - t)) * (1.0 if n < 14 else .75) + ([0, 0, 1.6] * (4 * t * (1 - t)) ** .5 if n > 14 else 0); self.tube(C, .012, 'dark', 5)
            for k, q in enumerate(C[1:-1]): self.bulb.append((k, self.put('ball', 'lamp', q - [0, 0, .09], .085, color=['#ffb45a', '#ff7a4a', '#ffd98a'][k % 3], power=7)))
        # huts at the back with warm fronts, parasols, boats, far shore, buoys
        for x, y, c in ((-9.5, -36, '#e2574c'), (-1.5, -38, '#2aa7a0'), (9.5, -37, '#e6a93a')):
            z = float(land(np.array(x), np.array(float(y)))); self.put('box', 'wood', (x, y, z + 1.2), (3.6, 2.4, 2.4), color=(.30, .17, .10)); self.put('box', 'lamp', (x, y + 1.22, z + 1.45), (2.8, .03, .95), color='#ffb35c', power=3.2); self.put('box', 'wood', (x, y + 1.45, z + .9), (3.4, .45, .10), color=(.45, .28, .16))
            for k in range(9): self.put('box', 'tint', (x - 1.76 + k * .44, y + 1.65, z + 2.42), (.43, 1.15, .05), (-.42, 0, 0), color=c if k % 2 else '#f3ead8')
            self.put('box', 'wood', (x, y, z + 2.75), (4.0, 2.9, .14), color=(.42, .30, .15))
        for x, y, c in ((-15, -13.5, '#ff5a7a'), (14.9, -14, '#ffb52e'), (-16.2, -26, '#22b8c8'), (16.5, -27, '#ff7a4d')):
            z = float(land(np.array(x), np.array(y))); self.rod((x, y, z), (x, y, z + 2.5), .035, 'metal')
            for k in range(8): a = np.linspace(k, k + 1, 5) * PI / 4; V = [(x, y, z + 2.55)] + [(x + 1.45 * math.cos(q), y + 1.45 * math.sin(q), z + 1.95) for q in a]; self.obj(self.mesh('parasol', V, [(0, i + 1, i + 2) for i in range(4)], 'tint', False), color=c if k % 2 else '#f6efe2')
        for x, y, c in ((-34, 74, '#ffcf7a'), (46, 95, '#ff8a5c'), (18, 130, '#9fe8ff'), (-70, 120, '#ffcf7a')):
            self.put('ball', 'tint', (x, y, .3), (4.2, 1.5, 1.1), color='#7a2f2a'); self.rod((x, y, 1), (x, y, 8), .10, 'wood', (.3, .2, .1))
            for k in range(11): self.put('ball', 'lamp', (x - 4 + .8 * k, y, 8 - abs(k - 5) * 1.35), .19, color=c, power=9)
        for k in range(90): a = r.uniform(-1.1, 1.1); d = 480; self.put('ball', 'lamp', (math.sin(a) * d, math.cos(a) * d * (1 if a else 1), r.uniform(1.5, 5) + 4 * abs(math.sin(a * 7))), r.uniform(.5, .9), color=['#ffcf8a', '#ff9d5c', '#cfe8ff'][k % 3], power=5)
        self.lantern = [(self.put('ball', 'lamp', (0, 0, 0), (.26, .26, .34), color=['#ff8a3c', '#ff5aa0', '#ffc65a'][k % 3], power=5), r.uniform(-32, 32), r.uniform(9, 46), r.uniform(0, 6)) for k in range(46)]; self.lantern = [q for q in self.lantern if abs(q[1]) > 9 or q[2] < 12 or q[2] > 40 or self.hide(q[0])]
        self.balls = []
        V = np.array([v.co for v in self.P['ball', 'tint'].vertices]); F = beast.grid_faces(13, 24, 0, True)[:, ::-1]; col = ['#ff4b5c', '#fff6e6', '#22b8ff', '#fff6e6', '#ffc02e', '#fff6e6']; cc = np.array([lin(col[int(((math.atan2(v[1], v[0]) / (2 * PI)) % 1) * 6 + .01) % 6]) for v in V]); self.beach = self.mesh('beachball', V, F, 'toon', attrs=[('col', cc)])
        for k in range(4): self.balls.append((self.obj(self.beach, scale=.5), r.uniform(-7, 7), r.uniform(-17, -7), k))
        self.hero_ball = self.obj(self.beach, scale=.56)

    def litter(self):
        r = self.rng      # shells and bits on the sand where the camera gets low
        for k in range(130): x, y = plan.HOME[0] + r.normal(0, 4), plan.HOME[1] + r.normal(-.6, 2.4); s = r.uniform(.03, .09); self.put('ball', 'tint', (x, y, float(land(np.array(x), np.array(y))) + s * .1), (s, s * r.uniform(.6, 1.1), s * .45), (0, 0, r.uniform(0, 6)), color=['#f2e4d0', '#e8a48c', '#c9d6d0', '#a8745a'][k % 4])

    def hide(self, o, h=True): o.hide_render = h; return False

    # ------------------------------------------------------------ everybody
    def body(self, kind, stick=False, big=False):
        b = beast.Beast(kind, 1.0 if not big else 3.0, stick); me = lambda: self.mesh('b_' + kind, b.rest, b.faces, ['big' if big else 'skin', 'eye', 'mouth', 'crest', 'glow'], True, [('m1', b.a1), ('m2', b.a2), ('rest', b.rest)], b.mats); return b, me

    def repose(self, b, me, pose):
        b.build(pose); self.move(me, b.now); a = me.attributes['m1'].data; a.foreach_set('value', b.a_now)

    def crowd(self):
        r = self.rng; self.bodies = {(k, s): self.body(k, s) for k in ('mid', 'stout', 'lean') for s in (False, True)}; self.slots = {}; self.people = []; yy = -4.4; row = 0
        while yy > -25.3:
            for x in np.arange(-13, 13.1, 1.02) + (.51 if row % 2 else 0):
                px, py = x + r.uniform(-.24, .24), yy + r.uniform(-.22, .22)
                if shore(np.array(px), np.array(py)) < 1.6 or r.random() < .06: continue
                k = ('mid', 'stout', 'lean')[r.choice(3, p=[.45, .25, .30])]; c, g = CROWD[(row * 3 + int(round(x)) * 5 + r.integers(2)) % len(CROWD)]; st = r.random() < .16; o = self.obj(self.P['ball', 'tint'], (px, py, float(land(np.array(px), np.array(py))) - .02), 1.22 * (r.uniform(.90, 1.12) if yy > -23.5 else r.uniform(1.12, 1.30)), (0, 0, r.normal(0, .16)), c, 1, g, r.uniform(.5, 1.0)); self.people.append(dict(o=o, x=px, y=py, k=(k, st), r=r.random(4)))
            yy -= .93; row += 1
        self.extra = []      # the ones in the shallows with rings, seen in 'sea', and on the wet sand
        for i in range(34):
            t = r.uniform(3.0, 24) ** 1.0; g = r.uniform(-.42, .42); x = -27 + t * math.sin(.82 + g); y = -3 + t * math.cos(.82 + g); ring = shore(np.array(x), np.array(y)) < .1
            if any(math.hypot(x - p['x'], y - p['y']) < 1.5 for p in self.extra) or (not ring and shore(np.array(x), np.array(y)) > 5): continue
            k = 'tiny' if ring else 'mid'; c, g = CROWD[r.integers(len(CROWD))]; o = self.obj(self.P['ball', 'tint'], (x, y, 0), .62 if ring else 1.2, (0, 0, r.uniform(-1.2, .2)), c, 1, g, .8); q = None
            if ring: a = np.linspace(0, 2 * PI, 41); q = self.tube(np.c_[np.cos(a) * .42, np.sin(a) * .42, 0 * a], .16, 'gloss', 14, ['#ff4f7d', '#ffd23d', '#38d0ff', '#ff8a3c'][i % 4])
            self.extra.append(dict(o=o, ring=q, x=x, y=y, k=(k, False), r=r.random(4)))
        self.bodies['tiny', False] = self.body('tiny')

    def slot(self, k, d, off):
        key = (k, d, off)
        if key not in self.slots: self.slots[key] = [self.bodies[k][1](), -1]
        self.used.add(key); return self.slots[key][0]

    def cast_crowd(self, name, b):
        """Who dances what in this shot."""
        if name == 'best': name, b = 'open', 0.0      # the last shot runs into the first: the same people do the same steps
        self.used = set(); hot = b >= 32; mix = ['jump', 'jump', 'jump', 'pump', 'clap', 'sway', 'kick', 'jump'] if hot else ['sway', 'pump', 'twist', 'clap', 'swim', 'bow', 'kick', 'jump']
        if name == 'rock': mix = ['sway', 'twist', 'clap', 'bow']
        for p in self.people:
            q = p['r']; j = int(((q[0] * 8) + plan.shot(b)[3] * q[1] * 3) % len(mix)); d = mix[j]; off = int(q[2] * 3) - 1
            if name in ('surf', 'face') and abs(p['x'] - (HOME_X(p['y']))) < (2.4 if name == 'surf' else 3.0): d = 'carry'
            if name in ('sea', 'best') or (name == 'surf' and d != 'carry'): d, off = 'wave', int(round((p['y'] + 25) / 21 * 14)) * 4
            if name in ('open',) and q[3] < .55: d = ('jump', 'clap', 'pump')[int(q[3] * 5.4)]
            p['o'].data = self.slot(p['k'], d, off); hid = False
            if name in ('open', 'best'): hid = p['y'] < -20.6 and abs(p['x'] - 2.0) < 1.05 + (0.5 if p['y'] < -23 else 0)
            if name == 'backs': hid = False
            if name == 'ball': hid = p['x'] < plan.HOME[0] - .8 and p['y'] < -23.6
            if name == 'face': hid = abs(p['x'] - HOME_X(p['y']) * .5) < .55 and False
            if name == 'floor': hid = p['y'] > -6.6 and abs(p['x'] - .5) < 5
            if name == 'trio': hid = p['y'] > -5.3 and abs(p['x']) < 3
            if name == 'rise': hid = p['y'] < -14.0 and abs(p['x'] - (3.0 + (p['y'] + 19.5) / 5 * -4.0)) < 1.15
            p['o'].hide_render = bool(hid)
        for p in self.extra: p['o'].data = self.slot(p['k'], ('jump', 'sway', 'clap', 'swim')[int(p['r'][0] * 4)] if p['k'][0] != 'tiny' else ('sway', 'clap')[int(p['r'][0] * 2)], int(p['r'][2] * 3) - 1)

    def cast(self):
        self.gb, me = self.body('giant', big=True); self.gm = me(); self.giant = self.obj(self.gm, (*plan.GIANT, -20), plan.GS, (0, 0, PI), '#1c7f86', 1, '#ffa62e', 1.0); self.tb, me = self.body('tiny'); self.tm = me(); self.tiny = self.obj(self.tm, scale=.56, color='#ff6a3c', glow='#ffc23d', lit=1.6); self.dj = []
        for k, x in (('santa', -.92), ('elf', .92)): d = people.Dj(k); me = self.mesh('dj', d.now, d.faces, 'toon', attrs=[('col', d.cols)]); self.dj.append((d, me, self.obj(me, (x, 1.95, self.top), 1.0, (0, 0, PI))))
        r = self.rng; self.barn = []      # what grew on the big one: barnacles and weed, stuck to its skin
        for i in range(70): self.barn.append((r.uniform(.70, .945), r.uniform(0, 2 * PI), r.uniform(.07, .24), self.put('ball', 'tint', (0, 0, 0), 1, color=['#a89a80', '#6f8a7c', '#a87064'][i % 3])))

    # ------------------------------------------------------------ light
    def lamp(self, kind, energy, size, col, loc=(0, 0, 5), at=(0, 0, 0), angle=60):
        l = bpy.data.lights.new('l', kind); l.energy = energy; l.color = lin(col)[:3]
        if kind == 'AREA': l.size = size
        elif kind == 'SPOT': l.shadow_soft_size = size; l.spot_size = math.radians(angle); l.spot_blend = .6
        elif kind == 'SUN': l.angle = size
        else: l.shadow_soft_size = size
        o = bpy.data.objects.new('l', l); self.col.objects.link(o); o.visible_glossy = kind == 'SUN'; o.rotation_mode = 'QUATERNION'; self.aim(o, loc, at); return o
    def aim(self, o, loc, at): o.location = loc; o.rotation_quaternion = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y')

    def lights(self):
        self.sun = self.lamp('SUN', .55, .05, '#86a4ff', (-120, 420, 260), (0, 0, 0)); self.spots = [self.lamp('SPOT', 0, .35, PAL[k], (x, .0, 6.1), (x, -10, 0), 62) for k, x in enumerate((-4.6, -1.6, 1.6, 4.6))]; self.deck = self.lamp('AREA', 260, 1.6, '#ffd2a0', (0, -2.6, 5.2), (0, 1.9, 2.9)); self.back = self.lamp('AREA', 700, 3.0, '#5b7bff', (0, 6.5, 6.2), (0, 0, 2)); self.key = self.lamp('AREA', 0, 1.0, '#ffd9b0'); self.rim = self.lamp('AREA', 0, 1.0, '#59b8ff')
        self.up = [self.lamp('SPOT', 0, 1.0, c, (x, 14.5, .8), (0, 27, 13.5), 80) for x, c in ((-14, '#ff4fa8'), (14, '#22c8ff'))]; self.gkey = self.lamp('SPOT', 0, 2.0, '#ffd6a0', (0, 3, 9), (0, 27, 14), 70); self.tl = self.lamp('POINT', 0, .25, '#ffb45a'); self.wash = self.lamp('AREA', 0, 14, '#a58cff', (0, -14, 12), (0, -14, 0)); self.huts = self.lamp('AREA', 500, 5, '#ff9c4a', (0, -34.5, 3.8), (0, -26, 0)); self.boom = [self.lamp('POINT', 0, 2.5, FIRE[0]) for _ in range(5)]

    # ------------------------------------------------------------ fireworks and water in the air
    def fire(self):
        n = 150; r = np.random.default_rng(5); i = np.arange(n) + .5; ph = np.arccos(1 - 2 * i / n); th = PI * (1 + 5 ** .5) * i; self.dirs = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], -1) * r.uniform(.86, 1.05, (n, 1)); self.tw_ = r.uniform(0, 6, n); self.bursts = []
        for s in plan.SHELLS: self.bursts.append((s, self.obj(self.spindles(n), color=FIRE[s[4]], power=0)))
        self.shell = self.obj(self.spindles(12), color='#ffd9a0', power=14)

    def spindles(self, n):
        k = np.arange(n)[:, None] * 5; F = np.concatenate([k + f for f in ([0, 1, 2], [0, 2, 3], [0, 3, 1], [4, 2, 1], [4, 3, 2], [4, 1, 3])]); return self.mesh('sparks', np.zeros((n * 5, 3)), F, 'lamp', False)

    def spin(self, me, A, B, w):
        """Thin sparks from tail A to head B."""
        d = beast.unit(B - A); X = beast.unit(np.cross(d, [.3, .5, .8])); Y = np.cross(d, X); w = np.broadcast_to(w, len(A))[:, None]; M = B - (B - A) * .18; V = np.stack([A] + [M + (math.cos(q) * X + math.sin(q) * Y) * w for q in (0, 2.094, 4.189)] + [B + d * w], 1); self.move(me, V.reshape(-1, 3))

    def fireworks(self, b):
        beat = self.T['beat']; lit = []; ups = []
        for (s, o) in self.bursts:
            t = ((b - s[0]) % 64) * beat; live = t < 2.7 and not (b < 32 and s[0] < 57); o.hide_render = bool(not live); tr = ((s[0] - b) % 64) * beat
            if 0 < tr < .85 and not (b < 32 and s[0] > 40): ups.append((s, tr))
            if not live: continue
            R = 14 * s[5]; c = np.array(s[1:4], float); p = lambda q: c + self.dirs * R * (1 - np.exp(-2.6 * max(q, 0))) + np.array([0, 0, -1.9]) * max(q, 0) ** 2; f = (1 - smooth(t, 1.1, 2.7)); self.spin(o.data, p(t - .22 - .10 * t), p(t), (.10 + .05 * s[5]) * (.35 + .65 * f) * np.where(t > 1.2, .4 + .6 * np.abs(np.sin(self.tw_ + t * 14)), 1)); o.color[3] = 26 * f * (.12 + .88 * smooth(t, .05, .4)) + .3; lit.append((math.exp(-2.2 * t) * s[5], s, c))
        lit.sort(key=lambda q: -q[0])
        for l, q in zip(self.boom, lit + [None] * 5): l.data.energy = 26000 * q[0] if q else 0; l.location = q[2] if q else (0, 0, -50); l.data.color = lin(FIRE[q[1][4]])[:3] if q else (1, 1, 1)
        self.shell.hide_render = not ups
        if ups: A, B = [], []; g = lambda s, tr: np.array([s[1] * .9 + s[1] * .1 * (1 - tr / .85), s[2], s[3] * (1 - (tr / .85) ** 1.6)]); [(A.append(g(s, min(.85, tr + .16)) - [0, 0, .5]), B.append(g(s, tr))) for s, tr in ups[:12]]; A += [np.array([0, 0, -90.])] * (12 - len(A)); B += [np.array([0, 0, -89.])] * (12 - len(B)); self.spin(self.shell.data, np.array(A), np.array(B), .13)

    def drops(self):
        self.nd = 5200; self.drop = self.obj(self.spindles(self.nd), color='#a9ecff', power=.55); r = np.random.default_rng(8); self.dr = r.random((self.nd, 6)); self.m['drop'] = d = mats.Mat('drop'); d.set(Base_Color=lin('#d8f4ff'), Roughness=.08, Emission_Color=lin('#58cfff'), Emission_Strength=.5); self.drop.data.materials[0] = d.m

    def splash(self, b):
        """Water in the air: thrown up in a ring when the big one breaks through, running off its arms and fan, a small one where the small one lands."""
        on = 28 <= b < 47; self.drop.hide_render = not on
        if not on: return
        beat = self.T['beat']; q = self.dr; t = (b - 32.0 - q[:, 0] * 3.2) * beat; a = q[:, 1] * 2 * PI; R0 = 8.0 + 3.6 * q[:, 5]; sp = 1.5 + 5 * q[:, 2]; vz = 8 + 16 * q[:, 3] ** 1.5; p = lambda t: np.stack([plan.GIANT[0] + np.cos(a) * (R0 + sp * t), plan.GIANT[1] + np.sin(a) * (R0 + sp * t), vz * t - 7.5 * t * t], -1); P = p(t); Q = p(t - .07); ok = (t > 0) & (P[:, 2] > -.4); w = .035 + .075 * q[:, 4]
        k = np.arange(self.nd) >= 3000; G = np.array(self.giant.matrix_world); I = self.runoff; fall = ((b * beat * .75 + q[:, 0]) % 1.0) * 1.35; S = self.gb.now[I[np.arange(self.nd) % len(I)]]; S = S @ G[:3, :3].T + G[:3, 3]; S = S + (q[:, 1:4] - .5) * [1.0, 1.0, 1.4] + [0, -.15, 0]; z = 4.6 * fall ** 2; g = (b > 30.0) * (1 - smooth(b, 36, 47)); kk = k & (q[:, 5] < g); P[k] = (S - np.c_[0 * z, 0 * z, z])[k]; Q[k] = P[k] + np.c_[0 * z, 0 * z, .10 + .55 * fall][k]; ok = np.where(k, kk & (P[:, 2] > .05), ok); w = np.where(k, w * .8, w)
        m = np.arange(self.nd) < 260; t2 = (b - 28.25) * beat
        if b < 31: v = 2.0 + 3.2 * q[:, 3]; A = np.stack([np.cos(a) * (.7 + (.7 + 1.4 * q[:, 2]) * t2), 24.0 + np.sin(a) * (.7 + (.7 + 1.4 * q[:, 2]) * t2), .3 + v * t2 - 4.9 * t2 ** 2], -1); P[m] = A[m]; Q[m] = (A - [0, 0, .05])[m]; ok = np.where(m, (t2 > 0) & (A[:, 2] > 0), ok & k); w = np.where(m, .02 + .025 * q[:, 4], w)
        P[~ok] = [0, 0, -80]; Q[~ok] = [0, 0, -80.1]; self.spin(self.drop.data, Q, P, w)

    # ------------------------------------------------------------ one picture
    def frame(self, i):
        T = self.T; b = (i / 30 / T['beat']) % 64; n, a, u, k = plan.shot(b); D, B, O = T['drums'][i], T['bass'][i], T['other'][i]; hot = b >= 32; end = smooth(b, 58, 63.5); pow_ = 1.0 - .28 * end if hot else .72      # and the light comes down to the first picture's
        if self.shot != n: self.shot = n; self.cast_crowd(n, b + 1e-6)
        e = 1.12 - .17 * end if hot else (.95 if b < 28 else .7)
        for key in self.used:
            (kd, d, off) = key; bb = b - (off / 4 if d == 'wave' else off * .045); self.repose(self.bodies[kd][0], self.slots[key][0], beast.dance(d, bb, e))
        # the big one, then the small one, who may stand on it
        gz, q, aw = plan.giant(b); self.repose(self.gb, self.gm, q); self.giant.location = (*plan.GIANT, gz); self.giant.hide_render = b < 24; bpy.context.view_layer.update(); self.giant['lit'] = (.10 + .30 * dip(b)) if b < 32 else 1.0
        if not hasattr(self, 'runoff'): Z = self.gb.rest; me = self.gb.mats; self.runoff = np.random.default_rng(2).choice(np.where((Z[:, 2] > .42))[0], 900)
        P, N, U = self.gb.skin([plan.SEAT], [PI / 2], {**beast.REST, **q}, -.004); G = np.array(self.giant.matrix_world); seat = G[:3, :3] @ P[0] + G[:3, 3]
        w, hd, p, on = plan.small(b); w = np.array(w, float); big = 1 + 1.2 * smooth(b, 41, 43.8) if n == 'crown' else {'surf': 1.2, 'face': 1.15, 'decks': 1.7, 'rise': 3.0, 'sea': 3.0, 'trio': 2.6, 'rock': 1.35}.get(n, 1.0)
        if on == 'head': w = seat + w
        elif on == 'ground': w[2] += float(land(np.array(w[0]), np.array(w[1])))
        elif on == 'air' and b < 16: w[2] += float(land(np.array(w[0]), np.array(w[1])))
        self.repose(self.tb, self.tm, p); self.tiny.location = w; self.tiny.rotation_euler = (0, 0, hd); self.tiny.scale = (.56 * big,) * 3; self.tpos = w
        sk = self.gb.skin([x[0] for x in self.barn], [x[1] for x in self.barn], {**beast.REST, **q}); hide = b < 28
        for (s_, t_, r_, o), c, nn in zip(self.barn, sk[0], sk[1]): o.location = G[:3, :3] @ c + G[:3, 3]; o.scale = (r_, r_, r_ * .7); o.hide_render = bool(hide or (abs(((t_ - PI / 2 + PI) % (2 * PI)) - PI) < 1.15 and s_ < .92))
        for d, me, o in self.dj:
            up = {'trio': 1.0, 'best': 1.0, 'open': 1 - smooth(b, 1, 3), 'rise': 1.0, 'floor': 1.0}.get(n, .0); look = smooth(b, 25.0, 25.7) * (1 - smooth(b, 27.2, 28)) if n == 'decks' else 0; up = max(up, smooth(b, 26.2, 26.8) * .9 if n == 'decks' and d.who == 'elf' else 0); self.move(me, d.pose(b, up=up, look=look, amp=1.0)); o.location.z = self.top + (.10 * hop(b) if up > .8 else 0)
        # lamps that follow the parts of the song
        self.m['crest']['level'] = 1.0 + 1.0 * D; self.m['glow']['level'] = 5; hue = lambda k: lin(PAL[int(k) % 5])[:3]; bar = int(b // 4)
        for x, j, o in self.led: v = T['bands'][i][x] * 6.4; on = min(1, max(0, v - j)); o.color = (*lin(PAL[min(4, j)] if j < 5 else '#ffffff')[:3], .10 + 4.6 * on)
        for z, o in enumerate(self.edge): o.color = (*hue(bar), 2.5 + 3.5 * D)
        for (o, y) in self.cones: o.location.y = y - .10 * B + .03; o.scale = (.52, .10 + .13 * B, .52)
        for o in self.tw: o.color[3] = 1.5 + 5 * O
        for z, l in enumerate(self.arch):
            v = (D, B, O, .5 * (D + O))[z]
            for j, o in enumerate(l): h = 1 - abs(j - 3) / 3.0; o.color = (*hue(z + bar), .8 + 6.5 * pow_ * np.clip(v * 1.55 - h * .55, .0, 1))
        s2 = math.sin(PI * b / 4); s4 = math.sin(PI * b / 8); beat = dip(b) ** 2
        for j, (x, o, l) in enumerate(self.head):
            ang = (j - 3.5) * .16 + .42 * s2 * (1 if j % 2 else -1); el = -.42 + .24 * math.sin(PI * b / 4 + j * .8); L = 27; d = Vector((math.sin(ang), -math.cos(ang) * math.cos(el), math.sin(el) + .10 * s4)); self.rod((x, .05, 5.95), Vector((x, .05, 5.95)) + d.normalized() * L, 1.7, 'beam', ob=o); o.color = (*hue(j + bar), (.15 + .24 * (D if j % 2 else O)) * pow_ * (1.0 if n != 'rock' else .5)); l.color = (*hue(j + bar), 5 + 7 * O)
        for j, (x, o) in enumerate(self.high): d = Vector((.10 * x / 3 + .34 * math.sin(PI * b / 8 + j * 1.05), .22 * math.cos(PI * b / 8 + j), 1)); self.rod((x, 4.4, 1.5), Vector((x, 4.4, 1.5)) + d.normalized() * 62, 3.0, 'beam', ob=o); o.color = (*hue(j + bar), (.16 + .16 * (D if j % 2 else B)) * pow_)
        for j, o in enumerate(self.las):
            g = j // 10; k = j % 10 - 4.5; sweep = math.sin(PI * b / 8 + g * PI) * .5; x0 = (-5.6 if g else 5.6); L = 70
            if hot and b < 56: d = Vector((k * .17 + sweep * .5, 1.0 if b < 44 else -1.0, .30 + .16 * s2)); s0 = Vector((x0, 3.0, 5.0))
            else: d = Vector((k * .115 + sweep, -1, .035 + .11 * math.sin(PI * b / 4 + g))); s0 = Vector((x0 * .98, .1, 5.2))
            self.rod(s0, s0 + d.normalized() * L, .013, 'haze', ob=o); o.color = (*hue(g * 3 + 1 + bar), (1.5 + 3.6 * D) * (1 if b >= 4 or n != 'rock' else .6))
        for j, l in enumerate(self.spots): c = hue(j + bar); l.data.color = c; l.data.energy = 5200 * pow_ * (.55 + .45 * (D if j % 2 else O)); self.aim(l, l.location, (l.location.x * 1.4 + 4 * s2, -13 + 4 * math.sin(PI * b / 4 + j), .8))
        self.wash.data.energy = (3900 if n not in ('best',) else 8500 - 4600 * end) * (.8 + .3 * O); self.wash.data.color = [.62 * x + .38 for x in hue(bar)]
        for k, o in self.bulb: o.color[3] = 6 + 4 * (.5 + .5 * math.sin(k * .9 - PI * b))
        for o, x, y, h in self.lantern: o.location = (x + .5 * math.sin(2 * PI * b / 32 + h), y, .25 + .08 * math.sin(2 * PI * b / 8 + h))
        for o, x, y, k in self.balls: t = (b / 4 + k * .27) % 1; o.location = (x + 3.0 * math.sin(2 * PI * (b / 16 + k * .3)), y + 2 * math.sin(2 * PI * b / 32 + k), 2.35 + 2.7 * 4 * t * (1 - t)); o.rotation_euler = (b * .5, b * .3 + k, 0); o.hide_render = n in ('surf', 'face', 'floor', 'decks', 'crown', 'rise', 'trio')
        gx, gy = plan.HOME[0], plan.HOME[1] + 1.15; h0 = float(land(np.array(gx), np.array(gy))); sq = .42 * math.sin(PI * (b - 13)) * .55 if 13 < b < 14 else (.62 * math.sin(PI * min(1, (b - 14))) if 14 < b < 14.6 else 0); sq = min(.55, max(0, sq)); bb = max(0, b - 14.6); jmp = .8 * abs(math.sin(PI * bb * .9)) * math.exp(-.5 * bb) if b > 14.6 else 0; self.hero_ball.location = (gx, gy, h0 + .56 * (1 - sq) + jmp); self.hero_ball.scale = (.56 * (1 + sq * .45), .56 * (1 + sq * .45), .56 * (1 - sq)); self.hero_ball.rotation_euler = (.5, .35, 0); self.hero_ball.hide_render = n not in ('ball', 'backs')
        if n == 'backs': self.hero_ball.location = (gx + 1.55, gy - .35, h0 + .56)
        for p_ in self.extra:
            o = p_['o']; z = .06 * math.sin(2 * PI * b / 8 + p_['x']); o.hide_render = n not in ('sea', 'best'); r = p_['ring']
            if r: r.hide_render = o.hide_render; r.location = (p_['x'], p_['y'], z + .10); r.rotation_euler = (.08 * math.sin(b + p_['y']), .08 * math.cos(b), 0); o.location.z = z - .16
            else: o.location.z = float(land(np.array(p_['x']), np.array(p_['y']))) if p_['k'][0] == 'mid' else 0
        self.fireworks(b); self.sea(b, gz, aw); self.splash(b)
        self.light_shot(n, b, u, w, aw, D, O); eye, at, fov, foc = plan.camera(b, w); eye = Vector(eye); at = Vector(at); c = self.cam.data; self.cam.location = eye; self.cam.rotation_quaternion = (at - eye).to_track_quat('-Z', 'Y'); c.lens = 18 / math.tan(math.radians(fov) / 2); fd = max(.4, (Vector(foc) - eye).dot((at - eye).normalized())); c.dof.focus_distance = fd; c.dof.aperture_fstop = c.lens * 1e-3 / (2 * min(.024, .0020 * fd + .004))

    def light_shot(self, n, b, u, w, aw, D, O):
        """The lamps a cameraman would bring: a key and a rim for whoever the shot is about."""
        w = Vector(w); K, R = self.key, self.rim; K.data.energy = R.data.energy = 0; self.tl.data.energy = 0; r = smooth(b, 32, 33.6) if b >= 28 else 0
        def key(e, off, at, size=1.2, col='#ffd9b0'): K.data.energy = e; K.data.size = size; K.data.color = lin(col)[:3]; self.aim(K, w + Vector(off), w + Vector(at))
        def rim(e, off, at, size=1.2, col='#59b8ff'): R.data.energy = e; R.data.size = size; R.data.color = lin(col)[:3]; self.aim(R, w + Vector(off), w + Vector(at))
        if n == 'open': f = smooth(b, 3, 6); key(120 * f, (-2.4, 3.2, 2.8), (0, 0, .4), 1.6); rim(130 * f, (1.8, -2.4, 2.0), (0, 0, .4), 1, '#ff5ab0')
        elif n == 'best' and b < 59.5: key(70, (-2.5, -2.0, 2.4), (0, 0, .4)); rim(60, (2.5, .8, 2.0), (0, 0, .4), 1, '#ff5ab0')
        elif n == 'backs': key(130, (-3.4, -3.0, 2.9), (0, 1.5, .8), 1.6, '#ffb877'); rim(110, (2.6, 1.0, 1.6), (0, 0, .4), .8, '#54c4ff')
        elif n == 'ball': key(330, (-4.2, -2.5, 4.2), (0, .5, .8), 2.0, '#ffc690'); rim(160, (2.8, -2.0, 2.4), (0, 0, .5), 1, '#54c4ff')
        elif n == 'surf': key(200, (2.6, -3.6, 3.2), (0, 0, .3), 1.8, '#ffc690')
        elif n == 'face': key(240, (-2.2, 3.4, 2.6), (0, 0, .2), 1.8, '#ffdcb8'); rim(190, (1.6, -3.0, 2.2), (0, 0, .3), 1.2, '#ff5ab0')
        elif n == 'rock': key(70, (-3.4, -3.8, 3.6), (0, 0, -.6), 1.4, '#ffc08a'); rim(240, (2.6, 4.8, 3.4), (0, 0, 0), 2.0, '#6fa4ff')
        elif n == 'crown': key(85, (-2.2, -3.2, 1.8), (0, 0, .4), 1.6, '#ffdcb8'); rim(120, (2.8, .4, 1.4), (0, 0, .4), 1, '#ff5ab0'); self.tl.data.energy = 9; self.tl.location = w + Vector((0, 1.6, 1.0))
        elif n == 'floor': K.data.energy = 900; K.data.size = 3; K.data.color = lin('#ffd6b0')[:3]; self.aim(K, (-5, -2, 5.5), (0, -9, 1)); R.data.energy = 1300; R.data.size = 3; R.data.color = lin('#4f8cff')[:3]; self.aim(R, (6, -18, 6), (0, -8, 1))
        elif n == 'sea': K.data.energy = 1200; K.data.size = 3; K.data.color = lin('#ffc690')[:3]; self.aim(K, (-24, -9, 7), (-15, 4, 0))
        if n == 'decks': self.tl.data.energy = 130; self.tl.location = w + Vector((0, -1.3, .6))
        if n in ('rise', 'sea', 'trio'): self.tl.data.energy = 260; self.tl.location = w + Vector((0, -3.0, 3.0))
        self.deck.data.energy = {'decks': 300, 'trio': 330}.get(n, 180); self.back.data.energy = 900 if n in ('best', 'open') else 600; g = r * (1 if n in ('rise', 'crown', 'sea', 'trio', 'best') else .5)
        for l in self.up: l.data.energy = 40000 * g * (.6 if n == 'trio' else 1) * (.7 + .3 * D)
        self.gkey.data.energy = 100000 * g * (.8 + .2 * O) if b >= 32 else (5200 if n == 'rock' else 0); self.aim(self.gkey, (0, 3, 9) if b >= 32 else (-7, 8, 6), (0, 24, 15) if b >= 32 else (0, 24, 3))

    # ------------------------------------------------------------ rendering
    def setup(self, res, samples, engine='CYCLES'):
        s = self.s; s.render.resolution_x, s.render.resolution_y = res; s.render.resolution_percentage = 100; s.render.fps = 30; s.view_settings.view_transform = 'Raw' if False else 'Standard'; s.render.use_persistent_data = True; s.render.threads_mode = 'AUTO'
        if engine == 'CYCLES':
            s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.adaptive_min_samples = max(4, samples // 3); c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'FAST'; c.max_bounces = 4; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.transmission_bounces = 0; c.transparent_max_bounces = 24; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 2.5; c.sample_clamp_direct = 0; c.blur_glossy = .8; c.use_light_tree = True; c.seed = 3
        else: s.render.engine = 'BLENDER_EEVEE_NEXT'; s.eevee.taa_render_samples = samples; s.eevee.use_raytracing = True
        vl = s.view_layers[0]; vl.use_pass_mist = True; ms = s.world.mist_settings; ms.start = 2; ms.depth = 160; ms.falloff = 'LINEAR'; s.use_nodes = True; t = s.node_tree; t.nodes.clear(); rl = t.nodes.new('CompositorNodeRLayers'); sa = t.nodes.new('CompositorNodeSetAlpha'); sa.mode = 'REPLACE_ALPHA'; co = t.nodes.new('CompositorNodeComposite'); t.links.new(rl.outputs['Image'], sa.inputs[0]); t.links.new(rl.outputs['Mist'], sa.inputs[1]); t.links.new(sa.outputs[0], co.inputs[0]); im = s.render.image_settings; im.file_format = 'OPEN_EXR'; im.color_mode = 'RGBA'; im.color_depth = '16'; im.exr_codec = 'DWAA'

    def shoot(self, path):
        self.s.render.filepath = path; so = os.dup(1); null = os.open(os.devnull, os.O_WRONLY); sys.stdout.flush(); os.dup2(null, 1)
        try: bpy.ops.render.render(write_still=True)
        finally: os.dup2(so, 1); os.close(null); os.close(so)


def HOME_X(y): u = (y - (plan.HOME[1] + 3.4)) / 21.5; return plan.HOME[0] - .1 - 1.5 * u


if __name__ == '__main__':
    J = json.load(open(sys.argv[-1])); T = json.load(open(J['tune'])); os.makedirs(J['out'], exist_ok=True); t0 = time.time(); w = World(T); w.setup(J['res'], J['samples'], J.get('engine', 'CYCLES')); print(f'built {time.time() - t0:.1f} s, {len(w.people)} in the crowd, {len(bpy.data.objects)} objects', flush=True)
    for i in J['frames']:
        p = os.path.join(J['out'], f'f{i:04d}.exr')
        if os.path.exists(p) and not J.get('again'): continue
        if J.get('until') and time.time() > J['until']: print('out of time at', i, flush=True); break
        t = time.time(); w.frame(i) if not J.get('hold') or i == J['frames'][0] else None; a = time.time(); w.shoot(p); print(f'frame {i} pose {a - t:.2f} s render {time.time() - a:.2f} s', flush=True)
