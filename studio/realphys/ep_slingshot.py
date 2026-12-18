"""A slingshot vs a fort of rubber ducks, with real physics. The band is pulled back (its force and stored energy
counted), the stone is let go with the speed that energy gives it, and Bullet does the rest: planks, slabs and ducks
fall as they fall. The video's clock runs at 1x, drops to 1/8 for the hit, and rewinds at the end.

Numbers: two latex bands, stiffness k ~ 900 N/m together, pulled 0.62 m: U = 1/2 k x^2 ~ 173 J; a 0.35 kg stone,
efficiency ~ 70 %: v = sqrt(2 * 0.7 * U / m) ~ 26 m/s. Gravity 9.81. All shown numbers come from these and the run."""
import math, random
import bpy
from mathutils import Vector
import look as L

SIM_FPS = 120
K, X, M, ETA = 900.0, 0.62, 0.35, 0.70
U = 0.5 * K * X * X
V0 = math.sqrt(2 * ETA * U / M)


class Episode:
    def __init__(self, sc, cam, seed, n, fps):
        self.sc, self.cam, self.n, self.fps = sc, cam, n, fps; r = random.Random(seed)
        sc.render.fps = SIM_FPS
        L.box('ground', (0.93, 0.95, 0.86), (0, 0, -0.25), (300, 300, 0.5))
        for k in range(260):                                                 # tufts of grass: little green blades
            x, y = r.uniform(-20, 40), r.uniform(-6, 30)
            if abs(y) < 1.2 and -8 < x < 12: continue
            L.cyl('g%d' % k, (0.55, 0.68, 0.40), (x, y, 0), (x + r.uniform(-0.15, 0.15), y, r.uniform(0.15, 0.4)), 0.02, n=4)
        for k in range(9):                                                   # clouds far behind
            x, z = r.uniform(-30, 50), r.uniform(10, 22)
            for q in range(4): L.ball('c%d_%d' % (k, q), (1, 1, 1), (x + q * 1.6, 80, z + (q % 2) * 0.6), 1.6 + (q % 2) * 0.7, seg=12)
        # the slingshot: a wooden Y, two bands, a pouch
        wood = (0.58, 0.40, 0.24)
        self.sx = -6.0
        L.cyl('trunk', wood, (self.sx, 0, 0), (self.sx, 0, 1.3), 0.09); L.cyl('armA', wood, (self.sx, 0, 1.25), (self.sx, 0.38, 1.95), 0.075); L.cyl('armB', wood, (self.sx, 0, 1.25), (self.sx, -0.38, 1.95), 0.075)
        self.bands = [L.cyl('bandA', (0.55, 0.15, 0.12), (self.sx, 0.38, 1.95), (self.sx - 0.6, 0.05, 1.8), 0.025), L.cyl('bandB', (0.55, 0.15, 0.12), (self.sx, -0.38, 1.95), (self.sx - 0.6, -0.05, 1.8), 0.025)]
        # the fort: three storeys of planks, slabs and glass, ducks inside
        self.fort = []; fx = 9.0
        mats = [(0.86, 0.70, 0.46), (0.74, 0.75, 0.78), (0.72, 0.88, 0.96)]
        z = 0.0
        for lvl in range(3):
            m_ = mats[r.randrange(3)]
            for dx in (-1.0, 1.0):
                self.fort.append(L.box('post%d%d' % (lvl, dx > 0), m_, (fx + dx, 0, z + 0.6), (0.22, 0.7, 1.2)))
            self.fort.append(L.box('slab%d' % lvl, mats[(lvl + 1) % 3], (fx, 0, z + 1.27), (2.6, 0.7, 0.14)))
            self.fort.append(self.duck('duck%d' % lvl, (fx + r.uniform(-0.3, 0.3), 0, z + 0.32)))
            z += 1.34
        self.fort.append(self.duck('duck_top', (fx, 0, z + 0.32)))
        self.stone = L.ball('stone', (0.42, 0.42, 0.46), (self.sx - 0.6, 0, 1.8), 0.11, seg=16)
        # physics
        bpy.ops.rigidbody.world_add(); rw = sc.rigidbody_world
        rw.substeps_per_frame = 10; rw.solver_iterations = 20
        bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
        self.frames_sim = int(__import__('os').environ.get('CQ_RP_SIM', 600)); rw.point_cache.frame_start = 1; rw.point_cache.frame_end = self.frames_sim
        sc.frame_start, sc.frame_end = 1, self.frames_sim
        bpy.context.view_layer.objects.active = bpy.data.objects['ground']; bpy.ops.rigidbody.object_add(); bpy.data.objects['ground'].rigid_body.type = 'PASSIVE'
        for o in self.fort:
            parts = o if isinstance(o, list) else [o]
            for p in parts:
                bpy.context.view_layer.objects.active = p; p.select_set(True); bpy.ops.rigidbody.object_add()
                rb = p.rigid_body; rb.mass = 0.6 if 'duck' in p.name else (2.0 if 'slab' in p.name else 1.2); rb.friction = 0.6; rb.restitution = 0.15
                if 'duck' in p.name: rb.collision_shape = 'SPHERE'
        bpy.context.view_layer.objects.active = self.stone; bpy.ops.rigidbody.object_add(); rb = self.stone.rigid_body
        rb.mass = M; rb.collision_shape = 'SPHERE'; rb.restitution = 0.3; rb.friction = 0.5
        # the pull and the release: the stone is animated (kinematic) back and then forward, and let go at RELEASE
        self.pull0, self.release = 1, 140                                   # sim frames: pull from 1..110, launch 110..140
        aim = Vector((math.cos(math.radians(21)), 0, math.sin(math.radians(21))))
        p0 = Vector((self.sx - 0.05, 0, 1.85)); pb = p0 - aim * X
        rb.kinematic = True
        for f, p in ((1, p0), (60, p0 - aim * X * 0.6), (110, pb)):
            self.stone.location = p; self.stone.keyframe_insert('location', frame=f)
        # launch: accelerate to V0 over the last frames (distance X at mean speed V0/2 takes 2X/V0 seconds)
        nf = max(2, int(round(2 * X / V0 * SIM_FPS)))
        for q in range(1, nf + 1):
            s = (q / nf) ** 2; self.stone.location = pb + aim * (X * s)
            self.stone.keyframe_insert('location', frame=110 + q)
        f_out = 110 + nf; self.stone.location = pb + aim * (X + V0 / SIM_FPS); self.stone.keyframe_insert('location', frame=f_out + 1)
        rb.kinematic = True; rb.keyframe_insert('kinematic', frame=f_out); rb.kinematic = False; rb.keyframe_insert('kinematic', frame=f_out + 1)
        self.launch = f_out
        # run the simulation once, recording everything
        self.track = {}
        objs = [self.stone] + [p for o in self.fort for p in (o if isinstance(o, list) else [o])]
        for f in range(1, self.frames_sim + 1):
            sc.frame_set(f)
            self.track[f] = {o.name: (o.matrix_world.translation.copy()) for o in objs}
        self.impact = next((f for f in range(self.launch, self.frames_sim) if (self.track[f]['stone'] - Vector((9.0, 0, 2))).length < 2.0), self.launch + 60)
        self.timeline = self.make_timeline()

    def duck(self, name, loc):
        o = L.ball(name, (1.0, 0.82, 0.18), loc, 0.3, seg=24)
        return o

    def make_timeline(self):
        """Sim frame for each video frame: 1x (4 sim frames a video frame) for the pull and the flight, 1/8 around the hit
        (half a sim frame a video frame), 1x after, then a fast rewind for the last ~1.5 s."""
        tl = []; s = 1.0
        while len(tl) < self.n:
            near = self.impact - 30 <= s <= self.impact + 80
            tl.append(s); s += 0.5 if near else (1.0 if s < self.launch - 2 else 4.0)
            if s >= self.frames_sim - 1: break
        rew = int(1.5 * self.fps)
        body = tl[:max(0, self.n - rew)]
        back = list(reversed(body[::max(1, len(body) // rew)]))[:rew]
        tl = (body + back)[:self.n]
        while len(tl) < self.n: tl.append(tl[-1])
        self.rewind_from = len(body)
        return tl

    def frame(self, i):
        sf = self.timeline[i]; f = max(1, min(self.frames_sim, int(round(sf))))
        self.sc.frame_set(f)
        st = self.track[f]['stone']; prev = self.track[max(1, f - 1)]['stone']
        v = (st - prev).length * SIM_FPS if f > self.launch else 0.0
        slow = 0.125 if self.impact - 30 <= sf <= self.impact + 80 and i < self.rewind_from else 1.0
        # camera: wide on the slingshot, track the stone, hold on the fort
        if f < self.launch:
            L.look(self.cam, (self.sx + 1.5, -7.5, 2.2), (self.sx + 1.0, 0, 1.6), 30)
        else:
            x = min(st.x, 9.0)
            L.look(self.cam, (x - 1.0, -11.0, 2.6), (x + 1.0, 0, 1.7), 26)
        # the bands follow the pouch while pulling
        if f <= self.launch + 2:
            for b_, y in zip(self.bands, (0.38, -0.38)):
                a = Vector((self.sx, y, 1.95)); d = st - a
                b_.location = (a + st) / 2; b_.rotation_quaternion = d.to_track_quat('Z', 'Y'); b_.scale = (1, 1, max(0.05, d.length / 0.62))
        else:
            for b_, y in zip(self.bands, (0.38, -0.38)): b_.scale = (1, 1, 0.3); b_.location = (self.sx, y * 0.6, 1.88)
        pull = 0.0 if f >= self.launch else min(X, (Vector((self.sx - 0.05, 0, 1.85)) - st).length)
        fallen = sum(1 for o in self.track[f] if 'duck' in o and self.track[f][o].z < self.track[1][o].z - 0.4)
        return dict(t=round((f - 1) / SIM_FPS, 3), x=round(pull, 3), F=round(K * pull, 1), U=round(0.5 * K * pull * pull, 1), v=round(v, 2),
                    KE=round(0.5 * M * v * v, 1), slow=slow, rew=i >= self.rewind_from, launched=f >= self.launch, hit=f >= self.impact, ducks=fallen, total=4)
