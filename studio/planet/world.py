"""The planet format's pictures, drawn by Blender's Cycles on the CPU for studio/planet_video.py. Run as its own process:

    python studio/planet/world.py PLAN.json OUTDIR

PLAN: {w, h, seed, pick, worlds: [biome x4], frames: [{i, shot, u, hop, beat, kick}]}   (shot: grid, fly, orbit, ground, home, night;
u: 0..1 through the shot; hop: 0..1 through this beat's hop or -1; beat: beats so far; kick: 0..1)
Writes OUTDIR/f%05d.png (RGBA; where there is sky it is left transparent) and OUTDIR/meta.json ({i: [[x, y, r] x4]}: where each
world is on the picture in the grid and fly shots, for the host's numbers and cursor).

Three sets, built once:
  space   four small worlds in a 2 x 2 (textured, with their landmark, trees or rocks, and sprouts walking great circles);
  ground  down on the picked world: the landmark close, a campfire, sprouts dancing round it in turn, the other worlds in the sky;
  home    inside: a round room, a fireplace, a couch, a rug, a cake on the table, sprouts nodding on the beat.
Lights: a sun and a cool rim light in space, the fire and a low sun on the ground, the fire and a lamp at home; at night the
sun goes round the back and lanterns come on. All materials are procedural (studio/planet/kit.py).
"""
import json, math, os, random, sys
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import obj, empty, plain, noisy, capped, bricks, planks, Sprout, TAU

GROUND = Vector((200.0, 0.0, 0.0)); GR = 6.0          # the ground set: the top of a ball of radius 6
HOME = Vector((400.0, 0.0, 0.0))
SKIN = {                                                # each world: its skin, its ground (stops, scale), its walls, its lantern colour
    'snow':   dict(skin=lambda: capped(([(0.30, (0.56, 0.68, 0.84)), (0.52, (0.80, 0.86, 0.92)), (0.74, (0.90, 0.92, 0.95))], 3.2), [(0.3, (0.03, 0.08, 0.30)), (0.7, (0.06, 0.16, 0.46))], -0.30),
                   ground=([(0.30, (0.62, 0.72, 0.86)), (0.55, (0.82, 0.87, 0.93)), (0.78, (0.90, 0.92, 0.95))], 0.9), wall=((0.72, 0.82, 0.93), (0.62, 0.74, 0.90), (0.42, 0.52, 0.70)), glow=(1.0, 0.72, 0.30)),
    'forest': dict(skin=lambda: noisy([(0.30, (0.16, 0.38, 0.12)), (0.50, (0.30, 0.56, 0.18)), (0.72, (0.52, 0.46, 0.22))], scale=3.4, bump=0.7, second=([(0.3, (0.06, 0.26, 0.60)), (0.7, (0.12, 0.42, 0.80))], 1.7, 0.60, 0.15)),
                   ground=([(0.30, (0.16, 0.38, 0.12)), (0.52, (0.30, 0.56, 0.18)), (0.76, (0.46, 0.44, 0.20))], 1.0), wall=((0.52, 0.34, 0.20), (0.44, 0.28, 0.16), (0.20, 0.12, 0.07)), glow=(1.0, 0.76, 0.34)),
    'desert': dict(skin=lambda: noisy([(0.28, (0.72, 0.44, 0.22)), (0.50, (0.90, 0.68, 0.38)), (0.74, (0.96, 0.82, 0.54))], scale=2.6, bump=0.9, distortion=1.2),
                   ground=([(0.28, (0.74, 0.46, 0.24)), (0.52, (0.90, 0.68, 0.38)), (0.76, (0.96, 0.82, 0.54))], 0.8), wall=((0.88, 0.70, 0.44), (0.80, 0.60, 0.36), (0.52, 0.36, 0.20)), glow=(1.0, 0.70, 0.30)),
    'lava':   dict(skin=lambda: noisy([(0.30, (0.10, 0.09, 0.10)), (0.55, (0.20, 0.17, 0.18)), (0.78, (0.34, 0.28, 0.27))], scale=3.0, bump=1.0, second=([(0.3, (1.0, 0.30, 0.02)), (0.7, (1.0, 0.62, 0.10))], 1.9, 0.60, 0.4, 6.0)),
                   ground=([(0.30, (0.11, 0.10, 0.11)), (0.55, (0.20, 0.17, 0.18)), (0.80, (0.32, 0.27, 0.26))], 1.0), wall=((0.30, 0.25, 0.25), (0.24, 0.20, 0.21), (0.10, 0.08, 0.09)), glow=(1.0, 0.50, 0.14)),
    'candy':  dict(skin=lambda: noisy([(0.30, (0.96, 0.52, 0.70)), (0.50, (0.98, 0.84, 0.60)), (0.70, (0.60, 0.88, 0.78))], scale=4.2, bump=0.25, rough=0.45, distortion=2.0),
                   ground=([(0.30, (0.96, 0.54, 0.72)), (0.52, (0.98, 0.84, 0.60)), (0.74, (0.62, 0.88, 0.80))], 1.3), wall=((0.98, 0.70, 0.80), (0.96, 0.60, 0.74), (0.99, 0.95, 0.90)), glow=(1.0, 0.80, 0.50)),
    'ocean':  dict(skin=lambda: noisy([(0.34, (0.90, 0.80, 0.52)), (0.52, (0.34, 0.62, 0.24)), (0.74, (0.24, 0.50, 0.20))], scale=3.0, bump=0.7, second=([(0.3, (0.04, 0.26, 0.62)), (0.7, (0.10, 0.44, 0.80))], 1.5, 0.44, 0.12)),
                   ground=([(0.30, (0.94, 0.84, 0.56)), (0.60, (0.88, 0.76, 0.48)), (0.82, (0.40, 0.62, 0.26))], 1.0), wall=((0.95, 0.95, 0.93), (0.88, 0.90, 0.92), (0.60, 0.64, 0.70)), glow=(1.0, 0.86, 0.50)),
}


def at_dir(holder, p, rise=1.0, turn=0.0):
    holder.location = p * rise; holder.rotation_quaternion = p.to_track_quat('Z', 'Y') @ Matrix.Rotation(turn, 4, 'Z').to_quaternion()


def ll(lat, lon): return Vector((math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)))


def landmark(biome, parent, s=1.0):
    """Each world's home, standing on z = 0 of `parent`, its door toward -Y. Returns the lanterns (they glow at night)."""
    B = SKIN[biome]; e = empty(parent); glow = []
    def lantern(x, y, z, r=0.035):
        g = obj('ball', plain(B['glow'], emit=0.0, key=('lantern', biome, len(glow), id(parent))), e, loc=(x * s, y * s, z * s), scale=(r * s,) * 3, seg=10, rings=5); glow.append(g)
    if biome == 'snow':
        obj('ball', bricks(B['wall'][0], B['wall'][1], B['wall'][2], scale=9, coords='UV'), e, loc=(0, 0, 0), scale=(0.36 * s, 0.36 * s, 0.30 * s))
        obj('cyl', bricks(B['wall'][0], B['wall'][1], B['wall'][2], scale=9), e, loc=(0, -0.33 * s, 0.07 * s), scale=(0.13 * s, 0.13 * s, 0.22 * s), rot=(math.pi / 2, 0, 0))
        obj('cyl', plain((0.05, 0.04, 0.05), rough=0.9), e, loc=(0, -0.445 * s, 0.065 * s), scale=(0.09 * s, 0.09 * s, 0.01 * s), rot=(math.pi / 2, 0, 0))
        lantern(-0.2, -0.42, 0.05); lantern(0.2, -0.42, 0.05)
    elif biome == 'forest':
        obj('box', planks((0.52, 0.34, 0.20), (0.44, 0.28, 0.16), scale=9), e, loc=(0, 0, 0.13 * s), scale=(0.44 * s, 0.34 * s, 0.26 * s), bevel=0.02)
        obj('cone', plain((0.70, 0.20, 0.16), rough=0.7), e, loc=(0, 0, 0.36 * s), scale=(0.36 * s, 0.30 * s, 0.22 * s), verts=4, rot=(0, 0, math.pi / 4), smooth=False)
        obj('box', plain((0.24, 0.14, 0.08)), e, loc=(0, -0.172 * s, 0.085 * s), scale=(0.09 * s, 0.01 * s, 0.17 * s), bevel=0.0)
        obj('box', plain((1.0, 0.80, 0.40), emit=1.5), e, loc=(0.13 * s, -0.172 * s, 0.15 * s), scale=(0.07 * s, 0.01 * s, 0.07 * s), bevel=0.0)
        obj('box', bricks((0.5, 0.3, 0.26), (0.44, 0.26, 0.22), (0.2, 0.15, 0.14), scale=10), e, loc=(0.12 * s, 0.06 * s, 0.44 * s), scale=(0.07 * s, 0.07 * s, 0.2 * s), bevel=0.0)
        lantern(-0.12, -0.2, 0.2); lantern(0.26, -0.2, 0.05)
    elif biome == 'desert':
        obj('cone', bricks(B['wall'][0], B['wall'][1], B['wall'][2], scale=9, coords='Object'), e, loc=(0, 0, 0.21 * s), scale=(0.40 * s, 0.40 * s, 0.42 * s), verts=4, rot=(0, 0, math.pi / 4), smooth=False)
        obj('box', plain((0.08, 0.06, 0.05)), e, loc=(0, -0.27 * s, 0.06 * s), scale=(0.08 * s, 0.04 * s, 0.12 * s), bevel=0.0)
        lantern(-0.14, -0.33, 0.04); lantern(0.14, -0.33, 0.04)
    elif biome == 'lava':
        rock = noisy([(0.3, (0.10, 0.09, 0.10)), (0.7, (0.30, 0.25, 0.24))], scale=6, bump=1.2, key='volcano')
        obj('cone', rock, e, loc=(0, 0, 0.19 * s), scale=(0.46 * s, 0.46 * s, 0.38 * s), verts=20, top=0.34)
        obj('cyl', plain((1.0, 0.42, 0.04), emit=9.0), e, loc=(0, 0, 0.372 * s), scale=(0.15 * s, 0.15 * s, 0.02 * s))
        obj('cyl', plain((0.05, 0.04, 0.05)), e, loc=(0, -0.40 * s, 0.07 * s), scale=(0.08 * s, 0.08 * s, 0.02 * s), rot=(math.pi / 2 - 0.5, 0, 0))
        lantern(-0.2, -0.46, 0.04); lantern(0.2, -0.46, 0.04)
    elif biome == 'candy':
        obj('box', plain((0.62, 0.36, 0.18), rough=0.8), e, loc=(0, 0, 0.13 * s), scale=(0.40 * s, 0.32 * s, 0.26 * s), bevel=0.03)
        obj('cone', plain((0.99, 0.97, 0.95), rough=0.4), e, loc=(0, 0, 0.36 * s), scale=(0.34 * s, 0.29 * s, 0.22 * s), verts=4, rot=(0, 0, math.pi / 4), smooth=False)
        for k, c in enumerate(kit.CAST[:5]): obj('ball', plain(c, rough=0.3), e, loc=((-0.16 + 0.08 * k) * s, -0.165 * s, 0.25 * s), scale=(0.025 * s,) * 3, seg=8, rings=4)
        obj('box', plain((0.90, 0.30, 0.40)), e, loc=(0, -0.162 * s, 0.085 * s), scale=(0.09 * s, 0.01 * s, 0.17 * s), bevel=0.0)
        lantern(-0.24, -0.2, 0.05); lantern(0.24, -0.2, 0.05)
    else:
        obj('cone', bricks(B['wall'][0], B['wall'][1], B['wall'][2], scale=8, coords='Object'), e, loc=(0, 0, 0.30 * s), scale=(0.13 * s, 0.13 * s, 0.60 * s), verts=16, top=0.7)
        obj('cyl', plain((0.80, 0.16, 0.14)), e, loc=(0, 0, 0.30 * s), scale=(0.118 * s, 0.118 * s, 0.10 * s))
        obj('cyl', plain((0.2, 0.2, 0.22)), e, loc=(0, 0, 0.61 * s), scale=(0.12 * s, 0.12 * s, 0.02 * s))
        obj('cone', plain((0.80, 0.16, 0.14)), e, loc=(0, 0, 0.76 * s), scale=(0.11 * s, 0.11 * s, 0.10 * s))
        lantern(0, 0, 0.67, 0.07); lantern(-0.12, -0.14, 0.04)
    return e, glow


def scatter(biome, put, r, n):
    """The world's smaller things; put(make) stands one somewhere on dry ground."""
    for k in range(n):
        if biome == 'snow':
            if k % 3: put(lambda e: kit.tree(e, r.uniform(0.6, 0.9), r.uniform(0.8, 1.0), True))
            else: put(lambda e: obj('ball', plain((0.93, 0.95, 0.98), rough=0.7), e, loc=(0, 0, 0.02), scale=(r.uniform(0.07, 0.12),) * 2 + (0.06,)))
        elif biome == 'forest':
            if k % 4: put(lambda e: kit.tree(e, r.uniform(0.6, 1.0), r.uniform(0.75, 1.05)))
            else: put(lambda e: (obj('cyl', plain((0.94, 0.90, 0.82)), e, loc=(0, 0, 0.035), scale=(0.02, 0.02, 0.07), verts=8), obj('ball', plain((0.86, 0.16, 0.14), rough=0.4), e, loc=(0, 0, 0.075), scale=(0.06, 0.06, 0.035))))
        elif biome == 'desert':
            if k % 2:
                def cactus(e):
                    g = plain((0.20, 0.52, 0.24), rough=0.7); h = r.uniform(0.16, 0.26)
                    obj('cyl', g, e, loc=(0, 0, h / 2), scale=(0.035, 0.035, h), verts=10); obj('ball', g, e, loc=(0, 0, h), scale=(0.035,) * 3)
                    obj('cyl', g, e, loc=(0.075, 0, h * 0.62), scale=(0.024, 0.024, h * 0.4), verts=8); obj('cyl', g, e, loc=(0.045, 0, h * 0.44), scale=(0.024, 0.024, 0.07), rot=(0, math.pi / 2, 0), verts=8)
                put(cactus)
            else: put(lambda e: obj('ball', noisy([(0.3, (0.5, 0.32, 0.2)), (0.7, (0.7, 0.5, 0.34))], scale=8, bump=1, key='rockd'), e, loc=(0, 0, 0.02), scale=(r.uniform(0.05, 0.1), r.uniform(0.05, 0.09), 0.05), seg=10, rings=5, smooth=False))
        elif biome == 'lava':
            if k % 3: put(lambda e: obj('cone', noisy([(0.3, (0.08, 0.07, 0.08)), (0.7, (0.26, 0.22, 0.22))], scale=7, bump=1.2, key='spire'), e, loc=(0, 0, 0.1), scale=(r.uniform(0.04, 0.07),) * 2 + (r.uniform(0.2, 0.36),), verts=6, smooth=False))
            else: put(lambda e: obj('cone', plain((1.0, 0.55, 0.10), emit=5.0), e, loc=(0, 0, 0.05), scale=(0.03, 0.03, 0.12), verts=5, smooth=False))
        elif biome == 'candy':
            c = kit.CAST[k % len(kit.CAST)]
            if k % 2: put(lambda e: (obj('cyl', plain((0.98, 0.98, 0.98)), e, loc=(0, 0, 0.11), scale=(0.012, 0.012, 0.22), verts=8), obj('cyl', plain(c, rough=0.25), e, loc=(0, 0, 0.26), scale=(0.085, 0.085, 0.03), rot=(math.pi / 2, 0, r.uniform(0, 3)))))
            else: put(lambda e: obj('ball', plain(c, rough=0.2), e, loc=(0, 0, 0.03), scale=(r.uniform(0.06, 0.1),) * 2 + (0.075,)))
        else:
            def palm(e):
                h = r.uniform(0.2, 0.3); obj('cyl', plain((0.50, 0.36, 0.20)), e, loc=(0, 0, h / 2), scale=(0.02, 0.02, h), verts=8, rot=(0.12, 0, 0))
                for j in range(6): obj('ball', plain((0.18, 0.58, 0.24), rough=0.6), e, loc=(0.09 * math.cos(j * TAU / 6), 0.09 * math.sin(j * TAU / 6) - 0.03, h - 0.01), scale=(0.11, 0.035, 0.015), rot=(0, 0.35, j * TAU / 6), seg=8, rings=4)
            put(palm)


def dry(biome, p):
    if biome == 'snow': return p.z > -0.12
    return True


class Walker:
    """A sprout walking its own great circle on a small world, one hop every other beat."""

    def __init__(self, root, r, col, biome, k):
        self.axis = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1) * 0.5)).normalized()
        if biome == 'snow': self.axis = Vector((r.gauss(0, 0.3), r.gauss(0, 0.3), 1)).normalized()      # keep to the snow, off the sea
        p = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))); self.p0 = (p - self.axis * p.dot(self.axis)).normalized()
        if biome == 'snow': self.p0 = (self.p0 * 0.75 + self.axis * 0.66).normalized()
        self.th0 = r.uniform(0, TAU); self.step = r.uniform(0.20, 0.30) * r.choice([-1, 1]); self.even = k % 2 == 0
        self.c = Sprout(col, 0.105 * r.uniform(0.92, 1.12), root, r.randrange(999))

    def pose(self, i, hop, beat):
        moving = hop >= 0 and (beat % 2 == 0) == self.even
        done = (beat + (1 if (beat % 2 == 0) != self.even else 0)) // 2
        u = min(hop, 1.0) if moving else 0.0; e = u * u * (3 - 2 * u)
        p = Matrix.Rotation(self.th0 + self.step * (done + e), 3, self.axis) @ self.p0
        proj = self.axis - p * self.axis.dot(p)
        fwd = (self.axis.cross(p) if proj.length < 1e-4 else self.axis.cross(p)).normalized() * (1 if self.step > 0 else -1); right = fwd.cross(p).normalized()
        up = math.sin(math.pi * u) if moving else 0.0; land = math.exp(-((hop - 1.0) / 0.12) ** 2) if moving else 0.0
        self.c.root.location = p * (1.0 + 0.11 * up); self.c.root.rotation_quaternion = Matrix((right, fwd, p)).transposed().to_quaternion()
        self.c.pose(i, up=up, land=land, look=(0.3, 0.2))


def build_world(biome, seed, centre, hero):
    r = random.Random(seed); B = SKIN[biome]
    tilt = empty(None, centre); tilt.rotation_mode = 'XYZ'; tilt.rotation_euler = (math.radians(-30), math.radians(r.uniform(-8, 8)), 0)
    root = empty(tilt); root.rotation_mode = 'XYZ'
    obj('ball', B['skin'](), root, seg=64, rings=32)
    h = empty(root); at_dir(h, ll(0.95, 0.0), 0.995, math.pi / 2 + math.pi)       # the landmark near the pole, its door toward longitude 0... facing down the slope
    lm, glow = landmark(biome, h, 1.0)
    def put(make):
        for _ in range(40):
            p = ll(math.asin(r.uniform(-0.55, 0.97)), r.uniform(0, TAU))
            if dry(biome, p) and (p - ll(0.95, 0.0)).length > 0.55: break
        e = empty(root); at_dir(e, p, 0.995, r.uniform(0, TAU)); make(e)
    scatter(biome, put, r, 16 if hero else 9)
    cols = r.sample(kit.CAST, 6)
    cast = [Walker(root, r, cols[k], biome, k) for k in range(6 if hero else 4)]
    lamp = bpy.data.lights.new('home', 'POINT'); lamp.color = B['glow']; lamp.energy = 0.0; lamp.shadow_soft_size = 0.05
    lo = bpy.data.objects.new('home', lamp); bpy.context.scene.collection.objects.link(lo); lo.parent = h; lo.location = (0, -0.5, 0.25)
    return dict(tilt=tilt, root=root, cast=cast, glow=glow, lamp=lamp, centre=Vector(centre), biome=biome)


def build_ground(biome, others, seed):
    """Down on the world: the top of a big ball, the landmark behind a campfire, sprouts in a ring round the fire."""
    r = random.Random(seed + 77); B = SKIN[biome]
    base = empty(None, GROUND)
    g = obj('ball', noisy(B['ground'][0], scale=B['ground'][1], bump=0.6, rough=0.85, key=('ground', biome)), base, loc=(0, 0, -GR), scale=(GR,) * 3, seg=96, rings=48)
    def on(x, y): return Vector((x, y, math.sqrt(GR * GR - x * x - y * y) - GR))
    def stand(e, x, y, turn=0.0):
        p = on(x, y); n = (p + Vector((0, 0, GR))).normalized(); e.location = p; e.rotation_quaternion = n.to_track_quat('Z', 'Y') @ Matrix.Rotation(turn, 4, 'Z').to_quaternion()
    h = empty(base); stand(h, 0.55, 2.3, 0.0); lm, glow = landmark(biome, h, 2.6)
    fire = kit.campfire(base, 1.5); fire.location = on(0, 0)
    def put(make):
        for _ in range(60):
            a = r.uniform(0, TAU); d = r.uniform(1.5, 4.6); x, y = d * math.cos(a), d * math.sin(a) + 1.0
            if (Vector((x, y)) - Vector((0.55, 2.3))).length > 1.6 and not (abs(x) < 1.2 and -3.2 < y < 0.8): break
        e = empty(base); stand(e, x, y, r.uniform(0, TAU)); e.scale = (2.4,) * 3; make(e)
    scatter(biome, put, r, 22)
    cols = r.sample(kit.CAST, 7); ring = []
    for k in range(6):                                                              # round the fire, all facing it (the near side left open for the camera)
        a = math.radians(-40 + k * 52); x, y = 0.66 * math.cos(a), 0.66 * math.sin(a)
        c = Sprout(cols[k], 0.135 * r.uniform(0.9, 1.15), base, r.randrange(999)); p = on(x, y)
        f = Vector((-x, -y, 0)).normalized(); c.root.rotation_quaternion = Matrix((f.cross(Vector((0, 0, 1))), f, Vector((0, 0, 1)))).transposed().to_quaternion()
        ring.append((c, p))
    sky = []
    for k, (b, (dx, dz, rad)) in enumerate(zip(others, ((-13, 13, 3.2), (11, 16, 2.4), (2, 21, 1.8)))):   # the other worlds, up in the sky
        s = obj('ball', SKIN[b]['skin'](), base, loc=(dx, 46, dz), scale=(rad,) * 3, seg=48, rings=24); sky.append(s)
    return dict(base=base, fire=fire, ring=ring, glow=glow, sky=sky)


def build_home(biome, seed):
    """Inside: a round room under a dome, a fireplace, a couch, a rug, a cake; sprouts on the couch and the rug."""
    r = random.Random(seed + 99); B = SKIN[biome]; base = empty(None, HOME)
    obj('cyl', planks((0.56, 0.38, 0.22), (0.48, 0.31, 0.18), scale=3.2), base, loc=(0, 0, -0.05), scale=(3.0, 3.0, 0.1), verts=48)
    dome = obj('ball', bricks(B['wall'][0], B['wall'][1], B['wall'][2], scale=20, coords='UV', bump=0.8), base, loc=(0, 0, 0), scale=(2.9, 2.9, 2.5), seg=64, rings=32)
    rug = obj('cyl', plain((0.20, 0.30, 0.62), rough=0.95), base, loc=(0, -0.1, 0.012), scale=(1.25, 1.0, 0.02), verts=40)
    obj('torus', plain((0.86, 0.72, 0.36), rough=0.9), base, loc=(0, -0.1, 0.02), scale=(1.12, 0.9, 0.3), minor=0.02)
    fp = empty(base, (-0.95, 1.75, 0)); fp.rotation_mode = 'XYZ'; fp.rotation_euler = (0, 0, -0.38)          # the fireplace, back left
    stone = bricks((0.46, 0.34, 0.30), (0.38, 0.28, 0.25), (0.14, 0.11, 0.10), scale=7, coords='Object')
    obj('box', stone, fp, loc=(0, 0.1, 0.42), scale=(0.95, 0.42, 0.84), bevel=0.02); obj('box', stone, fp, loc=(0, 0.15, 1.3), scale=(0.5, 0.3, 1.2), bevel=0.02)
    obj('box', plain((0.02, 0.02, 0.02), rough=1), fp, loc=(0, -0.105, 0.30), scale=(0.56, 0.03, 0.44), bevel=0.0)
    fire = kit.campfire(fp, 1.5); fire.location = (0, -0.16, 0.06)
    couch = empty(base, (0.55, 1.15, 0)); couch.rotation_mode = 'XYZ'; couch.rotation_euler = (0, 0, 0.32); red = plain((0.70, 0.16, 0.16), rough=0.9, sheen=0.5)
    obj('box', red, couch, loc=(0, 0, 0.19), scale=(1.3, 0.62, 0.26), bevel=0.08); obj('box', red, couch, loc=(0, 0.26, 0.48), scale=(1.3, 0.16, 0.5), bevel=0.08)
    for sx in (-1, 1): obj('box', red, couch, loc=(sx * 0.66, 0, 0.32), scale=(0.16, 0.62, 0.44), bevel=0.07)
    tb = empty(base, (0, -0.15, 0)); wood = planks((0.34, 0.22, 0.13), (0.28, 0.18, 0.10), scale=8)
    obj('cyl', wood, tb, loc=(0, 0, 0.2), scale=(0.42, 0.42, 0.04), verts=32); obj('cyl', wood, tb, loc=(0, 0, 0.1), scale=(0.06, 0.06, 0.2), verts=12)
    obj('cyl', plain((0.98, 0.94, 0.86), rough=0.5), tb, loc=(0, 0, 0.27), scale=(0.2, 0.2, 0.1), verts=32); obj('cyl', plain((0.96, 0.44, 0.56), rough=0.4), tb, loc=(0, 0, 0.325), scale=(0.205, 0.205, 0.02), verts=32)
    obj('cyl', plain((0.3, 0.6, 0.9)), tb, loc=(0, 0, 0.37), scale=(0.012, 0.012, 0.08), verts=8); obj('cone', plain((1.0, 0.8, 0.3), emit=20.0), tb, loc=(0, 0, 0.43), scale=(0.016, 0.016, 0.05), verts=6)
    sh = empty(base, (-1.35, 0.55, 0)); sh.rotation_mode = 'XYZ'; sh.rotation_euler = (0, 0, -1.15)               # a bookshelf, right
    obj('box', wood, sh, loc=(0, 0, 0.6), scale=(0.8, 0.26, 1.2), bevel=0.02)
    for row in range(3):
        x = -0.32
        while x < 0.3:
            wdt = r.uniform(0.05, 0.09); obj('box', plain(r.choice(kit.CAST), rough=0.6), sh, loc=(x + wdt / 2, -0.11, 0.2 + row * 0.36 + 0.12), scale=(wdt, 0.12, r.uniform(0.2, 0.27)), bevel=0.0); x += wdt + 0.008
    lp = empty(base, (1.05, 0.35, 0)); obj('cyl', plain((0.2, 0.18, 0.16)), lp, loc=(0, 0, 0.5), scale=(0.02, 0.02, 1.0), verts=8)
    obj('cone', plain((1.0, 0.84, 0.52), emit=3.0), lp, loc=(0, 0, 1.05), scale=(0.2, 0.2, 0.24), verts=20, top=0.55)
    ld = bpy.data.lights.new('lamp', 'POINT'); ld.color = (1.0, 0.82, 0.6); ld.energy = 110; ld.shadow_soft_size = 0.15
    lo = bpy.data.objects.new('lamp', ld); bpy.context.scene.collection.objects.link(lo); lo.parent = lp; lo.location = (0, 0, 0.95)
    cols = r.sample(kit.CAST, 8); cast = []
    spots = [((0.28, 0.98, 0.33), 0.0), ((0.82, 1.16, 0.33), 0.0)] + [((0.78 * math.cos(a), -0.15 + 0.62 * math.sin(a), 0.02), None) for a in (math.radians(d) for d in (128, 176, 4, 52))]
    for k, (p, face) in enumerate(spots):
        c = Sprout(cols[k], (0.19 if k < 2 else 0.16) * r.uniform(0.92, 1.12), base, r.randrange(999)); c.root.location = p
        f = Vector((0.31, -0.95, 0)) if face is not None else Vector((-p[0], -0.15 - p[1], 0)).normalized()
        c.root.rotation_quaternion = Matrix((f.cross(Vector((0, 0, 1))), f, Vector((0, 0, 1)))).transposed().to_quaternion(); cast.append((c, Vector(p), k))
    return dict(base=base, fire=fire, cast=cast, lamp=ld)


def main():
    plan = json.load(open(sys.argv[1])); out = sys.argv[2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    cy = sc.cycles; cy.device = 'CPU'; cy.samples = plan.get('samples', 10); cy.use_adaptive_sampling = False; cy.use_denoising = True; cy.max_bounces = 2; cy.caustics_reflective = False; cy.caustics_refractive = False
    sc.render.threads_mode = 'AUTO'; sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = plan['w'], plan['h']; sc.render.resolution_percentage = 100
    sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
    sun = bpy.data.lights.new('sun', 'SUN'); sun.angle = 0.12; so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so)
    rim = bpy.data.lights.new('rim', 'SUN'); rim.color = (0.62, 0.52, 1.0); ro = bpy.data.objects.new('rim', rim); sc.collection.objects.link(ro); ro.rotation_euler = (math.radians(-60), 0, math.radians(150))
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'; cd.clip_end = 500
    def aim(loc, target, lens):
        cam.location = loc; cam.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y'); cd.lens = lens

    pick = plan['pick']; worlds = plan['worlds']; seed = plan['seed']
    centres = [(-1.42, 0, 1.5), (1.42, 0, 1.5), (-1.42, 0, -1.5), (1.42, 0, -1.5)]
    W = [build_world(b, seed * 13 + 7 * k, centres[k], k == pick) for k, b in enumerate(worlds)]
    G = build_ground(worlds[pick], [b for k, b in enumerate(worlds) if k != pick], seed)
    Hm = build_home(worlds[pick], seed)
    hero = W[pick]; hc = hero['centre']
    grid_cam = (Vector((0, -47, -0.33)), Vector((0, 0, -0.33)), 150.0)
    orbit_cam = (hc + Vector((0, -11.5, 1.6)), hc + Vector((0, 0, -0.02)), 76.0)
    sm = lambda u: u * u * (3 - 2 * u)
    meta = {}
    for fr in plan['frames']:
        i, shot, u, hop, beat, kick = fr['i'], fr['shot'], fr['u'], fr['hop'], fr['beat'], fr['kick']
        space = shot in ('grid', 'fly', 'orbit', 'night')
        for wd in W:
            wd['tilt'].hide_render = not space or (shot == 'orbit' and wd is not hero)
            for ch in wd['tilt'].children_recursive: ch.hide_render = wd['tilt'].hide_render
        for st, on in ((G['base'], shot == 'ground'), (Hm['base'], shot == 'home')):
            st.hide_render = not on
            for ch in st.children_recursive: ch.hide_render = not on
        if space:
            night = shot == 'night'
            sun.energy = 0.55 if night else 3.2; sun.color = (0.45, 0.58, 1.0) if night else (1.0, 0.97, 0.92); rim.energy = 1.0 if night else 1.1
            so.rotation_euler = (math.radians(58), 0, math.radians(40 if night else -38)); so.hide_render = False; ro.hide_render = False
            bg.inputs[0].default_value = (0.20, 0.22, 0.42, 1); bg.inputs[1].default_value = 0.12 if night else 0.45
            spin = -math.pi / 2 + 0.2 + TAU * (i - plan['f_orbit']) / plan['turn']        # the landmark faces us as we arrive, and again at the end
            for wd in W:
                wd['root'].rotation_euler = (0, 0, spin)
                for c in wd['cast']: c.pose(i, hop, beat)
                for g in wd['glow']: g.active_material.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 30.0 if night else 0.0
                wd['lamp'].energy = 60.0 if night else 0.0
            if shot == 'grid': aim(*grid_cam)
            elif shot == 'fly':
                e = sm(u); aim(grid_cam[0].lerp(orbit_cam[0], e), grid_cam[1].lerp(orbit_cam[1], e), grid_cam[2] + (orbit_cam[2] - grid_cam[2]) * e)
            elif shot == 'orbit': aim(orbit_cam[0] + Vector((0.5 * (u - 0.5), 1.0 * u, 0)), orbit_cam[1], orbit_cam[2] + 8 * u)
            else:
                e = sm(min(1.0, u / 0.7)); aim(orbit_cam[0].lerp(grid_cam[0], e), orbit_cam[1].lerp(grid_cam[1], e), orbit_cam[2] + (grid_cam[2] - orbit_cam[2]) * e)
            if shot in ('grid', 'fly', 'night'):
                bpy.context.view_layer.update(); row = []                 # the camera has just moved: its matrix is stale until this
                for wd in W:
                    c = world_to_camera_view(sc, cam, wd['centre']); e2 = world_to_camera_view(sc, cam, wd['centre'] + Vector((1, 0, 0)))
                    row.append([c.x, 1 - c.y, abs(e2.x - c.x)])
                meta[str(i)] = row
        elif shot == 'ground':
            sun.energy = 0.9; sun.color = (1.0, 0.62, 0.42); so.rotation_euler = (math.radians(78), 0, math.radians(-62)); so.hide_render = False; rim.energy = 0.7; ro.hide_render = False
            bg.inputs[0].default_value = (0.16, 0.14, 0.34, 1); bg.inputs[1].default_value = 0.6
            kit.flicker(G['fire'], i, kick)
            for k, (c, p) in enumerate(G['ring']):                                  # they hop round the fire in turn: a wave going round the ring
                mine = hop >= 0 and beat % 3 == k % 3
                uu = min(hop, 1.0) if mine else 0.0; upv = math.sin(math.pi * uu) if mine else 0.0
                land = math.exp(-((hop - 1.0) / 0.12) ** 2) if mine else 0.0
                c.root.location = p + Vector((0, 0, 0.22 * upv))
                c.pose(i, up=upv, land=land, bob=(max(0.0, 1 - 3 * hop) if hop >= 0 and not mine else 0.0), look=(0, -0.2), wave=upv)
            for g in G['glow']: g.active_material.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 20.0
            aim(GROUND + Vector((-0.5 + 0.9 * u, -2.7 + 0.3 * u, 0.72 + 0.06 * u)), GROUND + Vector((0.1, 0.45, 0.42)), 31 + 2 * u)
        else:
            so.hide_render = True; ro.hide_render = True; bg.inputs[0].default_value = (0.30, 0.22, 0.18, 1); bg.inputs[1].default_value = 0.55
            kit.flicker(Hm['fire'], i, kick); Hm['lamp'].energy = 110 * (1 + 0.1 * kick)
            for c, p, k in Hm['cast']:
                mine = hop >= 0 and k >= 2 and beat % 3 == k % 3                    # the ones on the rug hop in turn; the couch nods
                uu = min(hop, 1.0) if mine else 0.0; upv = math.sin(math.pi * uu) if mine else 0.0
                c.root.location = p + Vector((0, 0, 0.16 * upv))
                c.pose(i, up=upv, land=(math.exp(-((hop - 1.0) / 0.12) ** 2) if mine else 0.0), bob=(max(0.0, 1 - 2.5 * hop) if hop >= 0 and not mine else 0.0), look=(0.0, -0.5 if k >= 2 else -0.3), wave=upv * (k % 2))
            aim(HOME + Vector((0.15 - 0.25 * u, -2.05 + 0.2 * u, 1.62 - 0.08 * u)), HOME + Vector((0.05, 0.55, 0.32)), 18.5 + 1.5 * u)
        sc.render.filepath = os.path.join(out, 'f%05d.png' % i)
        bpy.ops.render.render(write_still=True)
        print('frame', i, shot, flush=True)
    json.dump(meta, open(os.path.join(out, 'meta.json'), 'w'))


if __name__ == '__main__':
    main()
