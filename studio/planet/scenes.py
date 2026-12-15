"""What happens on each world (the planet format's `ground` and `home` shots, studio/planet/world.py). Every world has
its own scenario on the surface and its own room:

  world    on the ground                                                   at home
  snow     a snowman goes up; a sled runs past; dusk                       the igloo: a fireplace, a cake with a candle
  forest   a campfire at night, everyone hops round it in turn             the cabin: a fireplace, soup on since Tuesday
  desert   the oasis in full sun: a pool, a parasol, a duck                 the pyramid: torches, a heap of gold
  lava     marshmallows on sticks round a lava vent, in the dark           the cave: glowing crystals, a tower of s'mores
  candy    gumdrops are trampolines: one big bounce each, in turn          the gingerbread house: a cupcake taller than they are
  ocean    a beach ball goes round a ring of them, one pass a beat          the lighthouse: the goldfish is a roommate

A scenario is a class with pose(i, u, hop, beat, kick) (u: 0..1 through the shot; hop: 0..1 through this beat's hop or
-1; beat: beats so far) and `light` (the sun's energy, colour and direction, and the sky's strength)."""
import math, random
import bpy
from mathutils import Vector, Matrix
import kit
from kit import obj, empty, plain, noisy, bricks, planks, Sprout, TAU

UP = Vector((0, 0, 1))


def face(o, f):
    f = Vector((f[0], f[1], 0)).normalized(); o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Matrix((f.cross(UP), f, UP)).transposed().to_quaternion()


def point(colour, energy, parent, loc, soft=0.08):
    ld = bpy.data.lights.new('p', 'POINT'); ld.color = colour; ld.energy = energy; ld.shadow_soft_size = soft
    lo = bpy.data.objects.new('p', ld); bpy.context.scene.collection.objects.link(lo); lo.parent = parent; lo.location = loc
    return ld


def hopper(c, p, mine, hop, i, height=0.22, look=(0, -0.2)):
    """One sprout's hop on the spot at p: up and down through `hop`, a squash on landing, a nod when it is not its turn."""
    uu = min(hop, 1.0) if mine else 0.0; up = math.sin(math.pi * uu) if mine else 0.0
    land = math.exp(-((hop - 1.0) / 0.12) ** 2) if mine else 0.0
    c.root.location = p + Vector((0, 0, height * up))
    c.pose(i, up=up, land=land, bob=(max(0.0, 1 - 3 * hop) if hop >= 0 and not mine else 0.0), look=look, wave=up)
    return up, land


class Ring:
    """A ring of sprouts round something, hopping in turn (a wave going round)."""
    light = dict(sun=0.9, colour=(1.0, 0.62, 0.42), dir=(78, -62), sky=0.6)
    n, radius, size = 6, 0.66, 0.135

    def __init__(self, base, on, r, biome):
        self.base, self.on, self.r = base, on, r; self.centre(); cols = r.sample(kit.CAST, 7); self.cast = []
        for k in range(self.n):                                                     # the near side is left open for the camera
            a = math.radians(-40 + k * 260 / (self.n - 1)); x, y = self.radius * math.cos(a), self.radius * math.sin(a)
            c = Sprout(cols[k], self.size * r.uniform(0.9, 1.15), base, r.randrange(999)); face(c.root, (-x, -y)); self.cast.append((c, on(x, y)))
            self.give(c, k)

    def centre(self): self.fire = kit.campfire(self.base, 1.5); self.fire.location = self.on(0, 0)
    def give(self, c, k): pass
    def glow(self, i, kick): kit.flicker(self.fire, i, kick)

    def pose(self, i, u, hop, beat, kick):
        self.glow(i, kick)
        for k, (c, p) in enumerate(self.cast): hopper(c, p, hop >= 0 and beat % 3 == k % 3, hop, i)


class Campfire(Ring):                                                               # forest: the fire, at night
    light = dict(sun=0.35, colour=(0.55, 0.62, 1.0), dir=(60, 40), sky=0.35)


class Marshmallows(Ring):                                                           # lava: sticks over a vent, in the dark
    light = dict(sun=0.25, colour=(1.0, 0.5, 0.3), dir=(70, -50), sky=0.25); radius = 0.72

    def centre(self):
        o = self.on(0, 0)
        obj('cyl', plain((1.0, 0.40, 0.04), emit=8.0), self.base, loc=o + Vector((0, 0, 0.012)), scale=(0.30, 0.30, 0.02), verts=24)
        obj('torus', noisy([(0.3, (0.08, 0.07, 0.08)), (0.7, (0.26, 0.22, 0.22))], scale=7, bump=1.2, key='spire'), self.base, loc=o + Vector((0, 0, 0.02)), scale=(0.33, 0.33, 0.5), minor=0.14)
        self.lamp = point((1.0, 0.45, 0.12), 26, self.base, o + Vector((0, 0, 0.22)), 0.2)

    def give(self, c, k):                                                           # a stick with a marshmallow, held out over the vent
        s = c.s; st = empty(c.sq, (s * 0.9, s * 0.2, s * 1.05)); st.rotation_mode = 'XYZ'; st.rotation_euler = (math.radians(-80), 0, math.radians(18))
        obj('cyl', plain((0.36, 0.24, 0.14)), st, loc=(0, 0, s * 1.3), scale=(s * 0.03, s * 0.03, s * 2.6), verts=6)
        obj('cyl', plain((0.98, 0.96, 0.92), rough=0.5), st, loc=(0, 0, s * 2.6), scale=(s * 0.17, s * 0.17, s * 0.26), verts=12)

    def glow(self, i, kick): self.lamp.energy = 26 * (1 + 0.15 * math.sin(i * 1.3) + 0.7 * kick)


class Oasis(Ring):                                                                  # desert: the pool, in full sun
    light = dict(sun=2.5, colour=(1.0, 0.94, 0.82), dir=(52, -40), sky=0.8); radius = 0.92; n = 5

    def centre(self):
        o = self.on(0, 0)
        obj('cyl', plain((0.10, 0.52, 0.80), rough=0.05), self.base, loc=o + Vector((0, 0, 0.01)), scale=(0.58, 0.58, 0.02), verts=40)
        obj('torus', plain((0.96, 0.84, 0.58), rough=0.9), self.base, loc=o + Vector((0, 0, 0.0)), scale=(0.62, 0.62, 0.3), minor=0.09)
        self.duck = empty(self.base, o + Vector((0.12, 0.05, 0.03))); y = plain((0.98, 0.82, 0.16), rough=0.4)
        obj('ball', y, self.duck, loc=(0, 0, 0.05), scale=(0.11, 0.08, 0.07)); obj('ball', y, self.duck, loc=(0, -0.07, 0.13), scale=(0.055,) * 3)
        obj('cone', plain((0.96, 0.50, 0.10)), self.duck, loc=(0, -0.13, 0.125), scale=(0.025, 0.025, 0.05), rot=(math.pi / 2, 0, 0), verts=8)
        obj('ball', plain((0.02, 0.02, 0.02)), self.duck, loc=(0.03, -0.11, 0.15), scale=(0.01,) * 3, seg=6, rings=4)
        par = empty(self.base, self.on(-0.95, 0.75)); obj('cyl', plain((0.95, 0.95, 0.95)), par, loc=(0, 0, 0.45), scale=(0.015, 0.015, 0.9), verts=8)
        obj('cone', plain((0.90, 0.22, 0.20), rough=0.7), par, loc=(0, 0, 0.92), scale=(0.5, 0.5, 0.2), verts=10, smooth=False)
        for sx in (-1, 1):
            pm = empty(self.base, self.on(sx * 1.25, 1.2)); obj('cyl', plain((0.50, 0.36, 0.20)), pm, loc=(0, 0, 0.5), scale=(0.045, 0.045, 1.0), verts=8, rot=(0.1 * sx, 0, 0))
            for j in range(7): obj('ball', plain((0.18, 0.58, 0.24), rough=0.6), pm, loc=(0.2 * math.cos(j * TAU / 7), 0.2 * math.sin(j * TAU / 7) - 0.05 * sx, 0.98), scale=(0.26, 0.08, 0.03), rot=(0, 0.4, j * TAU / 7), seg=8, rings=4)

    def glow(self, i, kick):
        self.duck.rotation_mode = 'XYZ'; self.duck.rotation_euler = (0.08 * math.sin(i * 0.4), 0.06 * math.sin(i * 0.31), i * 0.03)
        self.duck.location.z = self.on(0, 0).z + 0.03 + 0.012 * math.sin(i * 0.5) + 0.03 * kick


class Snowman(Ring):                                                                # snow: building a snowman at dusk; a sled runs past
    light = dict(sun=1.1, colour=(1.0, 0.70, 0.56), dir=(76, -62), sky=0.7); radius = 0.78; n = 5

    def centre(self):
        o = self.on(0, 0.1); m = empty(self.base, o); snow = plain((0.93, 0.95, 0.98), rough=0.7)
        for z, rad in ((0.2, 0.24), (0.52, 0.17), (0.76, 0.12)): obj('ball', snow, m, loc=(0, 0, z), scale=(rad, rad, rad * 0.95))
        obj('cone', plain((0.96, 0.46, 0.08)), m, loc=(0, -0.17, 0.76), scale=(0.028, 0.028, 0.14), rot=(math.pi / 2, 0, 0), verts=8)
        for sx in (-1, 1):
            obj('ball', plain((0.03, 0.03, 0.03)), m, loc=(sx * 0.045, -0.105, 0.80), scale=(0.018,) * 3, seg=8, rings=4)
            obj('cyl', plain((0.30, 0.19, 0.11)), m, loc=(sx * 0.27, 0, 0.56), scale=(0.012, 0.012, 0.28), rot=(0, sx * 1.1, 0), verts=6)
        for k in range(3): obj('ball', plain((0.03, 0.03, 0.03)), m, loc=(0, -0.168 + 0.004 * k, 0.44 + 0.07 * k), scale=(0.016,) * 3, seg=8, rings=4)
        st = empty(m, (0, 0, 0.87)); leaf = plain((0.30, 0.74, 0.26), rough=0.5)                 # it gets a sprout of its own
        obj('cyl', leaf, st, loc=(0, 0, 0.03), scale=(0.006, 0.006, 0.06), verts=6)
        for sx in (-1, 1): obj('ball', leaf, st, loc=(sx * 0.04, 0, 0.065), scale=(0.045, 0.02, 0.012), rot=(0, -sx * 0.5, 0), seg=8, rings=4)
        self.sled = empty(self.base); wood = plain((0.62, 0.30, 0.14), rough=0.6)
        obj('box', wood, self.sled, loc=(0, 0, 0.05), scale=(0.2, 0.42, 0.03), bevel=0.01)
        for sx in (-1, 1): obj('box', plain((0.75, 0.78, 0.82), rough=0.3), self.sled, loc=(sx * 0.08, 0, 0.015), scale=(0.015, 0.46, 0.02), bevel=0.0)
        self.rider = Sprout(kit.CAST[6], 0.125, self.sled, 5); self.rider.root.location = (0, -0.03, 0.065)
        self.fire = None

    def give(self, c, k):
        if k in (1, 3): obj('ball', plain((0.93, 0.95, 0.98), rough=0.7), c.sq, loc=(-c.s * 0.9, c.s * 0.35, c.s * 1.05), scale=(c.s * 0.34,) * 3, seg=10, rings=5)   # a snowball to add

    def glow(self, i, kick): pass

    def pose(self, i, u, hop, beat, kick):
        Ring.pose(self, i, u, hop, beat, kick)
        a, b = Vector((-2.3, -0.1)), Vector((2.1, -1.35)); q = a.lerp(b, min(1.0, u * 1.25)); p = self.on(q.x, q.y)       # the sled crosses in front
        self.sled.location = p + Vector((0, 0, 0.02 * abs(math.sin(i * 0.9)))); face(self.sled, b - a)
        self.rider.pose(i, up=0.15 * abs(math.sin(i * 0.9)), look=(0, 0.2), wave=1.0)


class Trampolines(Ring):                                                            # candy: every gumdrop is a trampoline
    light = dict(sun=2.2, colour=(1.0, 0.92, 0.96), dir=(50, -36), sky=0.8); n = 5

    def __init__(self, base, on, r, biome):
        self.base, self.on, self.r = base, on, r; cols = r.sample(kit.CAST, 6); self.cast = []
        for k in range(5):
            x = -1.0 + 0.5 * k; y = 0.55 - 0.32 * abs(k - 2); p = on(x, y)
            g = obj('ball', plain(cols[(k + 2) % 6], rough=0.18), base, loc=p, scale=(0.27, 0.27, 0.2)); top = p + Vector((0, 0, 0.19))
            c = Sprout(cols[k], 0.125 * r.uniform(0.92, 1.1), base, r.randrange(999)); face(c.root, (0.25 * (2 - k), -1)); self.cast.append((c, top, g))

    def pose(self, i, u, hop, beat, kick):
        for k, (c, p, g) in enumerate(self.cast):
            mine = hop >= 0 and beat % 5 == [0, 3, 1, 4, 2][k]
            up, land = hopper(c, p, mine, hop, i, height=0.62, look=(0, 0.3))
            dip = 0.28 * land + (0.2 * max(0.0, 1 - 6 * hop) if mine else 0.0)       # the gumdrop gives as it launches and lands
            g.scale = (0.27 * (1 + 0.4 * dip), 0.27 * (1 + 0.4 * dip), 0.2 * (1 - dip)); c.root.location.z -= 0.19 * 0.2 / 0.2 * dip * 0.9


class BeachBall(Ring):                                                              # ocean: a ball goes round the ring, one pass a beat
    light = dict(sun=2.4, colour=(1.0, 0.96, 0.88), dir=(48, -30), sky=0.8); radius = 0.84; n = 5

    def centre(self):
        obj('cyl', plain((0.08, 0.42, 0.78), rough=0.06), self.base, loc=(0, 0, -0.30), scale=(5.6, 5.6, 0.02), verts=64)     # the sea, lapping round the island
        self.ball = empty(self.base)
        obj('ball', plain((0.96, 0.96, 0.96), rough=0.3), self.ball, scale=(0.135,) * 3)
        for k, c in enumerate(((0.90, 0.20, 0.18), (0.16, 0.45, 0.90), (0.98, 0.80, 0.16))):
            obj('torus', plain(c, rough=0.3), self.ball, scale=(0.118, 0.118, 0.13), rot=(k * 1.05, k * 2.1, 0), minor=0.3)
        tw = empty(self.base, self.on(-1.15, 0.2)); obj('box', plain((0.90, 0.30, 0.34), rough=0.9), tw, loc=(0, 0, 0.012), scale=(0.5, 0.8, 0.02), bevel=0.0)
        self.fire = None

    def glow(self, i, kick): pass

    def pose(self, i, u, hop, beat, kick):
        order = [0, 2, 4, 1, 3]; a = order[beat % 5]; b = order[(beat + 1) % 5]; t = min(1.0, max(0.0, hop if hop >= 0 else 1.0))
        for k, (c, p) in enumerate(self.cast):                                      # the one it is coming to jumps to meet it
            mine = hop >= 0 and k == b and hop > 0.45
            hh = (hop - 0.45) / 0.55 if mine else -1.0
            hopper(c, p, mine, min(hh, 1.0) if mine else hop, i, height=0.2, look=(0, 0.5))
            if k == a and hop >= 0 and hop < 0.4: c.pose(i, up=0.0, land=0.0, bob=0.0, look=(0, 0.5), wave=1.0)
        pa, pb = self.cast[a][1], self.cast[b][1]
        self.ball.location = pa.lerp(pb, t) + Vector((0, 0, 0.5 + 0.75 * math.sin(math.pi * t)))
        self.ball.rotation_mode = 'XYZ'; self.ball.rotation_euler = (i * 0.2, i * 0.13, 0)


SCENARIO = {'snow': Snowman, 'forest': Campfire, 'desert': Oasis, 'lava': Marshmallows, 'candy': Trampolines, 'ocean': BeachBall}

ROOM = {   # floor planks, rug, couch, what burns, what is on the table
    'snow':   dict(floor=((0.56, 0.38, 0.22), (0.48, 0.31, 0.18)), rug=(0.20, 0.30, 0.62), couch=(0.70, 0.16, 0.16), hearth='fire', dish='cake'),
    'forest': dict(floor=((0.40, 0.26, 0.15), (0.34, 0.22, 0.12)), rug=(0.56, 0.20, 0.14), couch=(0.24, 0.44, 0.24), hearth='fire', dish='soup'),
    'desert': dict(floor=((0.82, 0.66, 0.42), (0.74, 0.58, 0.36)), rug=(0.70, 0.16, 0.20), couch=(0.14, 0.50, 0.52), hearth='torch', dish='gold'),
    'lava':   dict(floor=((0.24, 0.21, 0.21), (0.19, 0.17, 0.17)), rug=(0.52, 0.12, 0.08), couch=(0.32, 0.30, 0.36), hearth='crystal', dish='smores'),
    'candy':  dict(floor=((0.98, 0.86, 0.70), (0.94, 0.78, 0.62)), rug=(0.62, 0.88, 0.80), couch=(0.96, 0.56, 0.72), hearth='fire', dish='cupcake'),
    'ocean':  dict(floor=((0.72, 0.60, 0.44), (0.64, 0.52, 0.38)), rug=(0.16, 0.46, 0.72), couch=(0.95, 0.84, 0.52), hearth='fire', dish='fish'),
}


def dish(kind, tb):
    if kind == 'cake':
        obj('cyl', plain((0.98, 0.94, 0.86), rough=0.5), tb, loc=(0, 0, 0.27), scale=(0.2, 0.2, 0.1), verts=32); obj('cyl', plain((0.96, 0.44, 0.56), rough=0.4), tb, loc=(0, 0, 0.325), scale=(0.205, 0.205, 0.02), verts=32)
        obj('cyl', plain((0.3, 0.6, 0.9)), tb, loc=(0, 0, 0.37), scale=(0.012, 0.012, 0.08), verts=8); obj('cone', plain((1.0, 0.8, 0.3), emit=20.0), tb, loc=(0, 0, 0.43), scale=(0.016, 0.016, 0.05), verts=6)
    elif kind == 'soup':
        obj('cyl', plain((0.10, 0.10, 0.11), rough=0.4), tb, loc=(0, 0, 0.31), scale=(0.2, 0.2, 0.18), verts=24); obj('cyl', plain((0.44, 0.62, 0.20), rough=0.3), tb, loc=(0, 0, 0.395), scale=(0.18, 0.18, 0.012), verts=24)
        obj('cyl', plain((0.6, 0.6, 0.62), rough=0.3), tb, loc=(0.1, 0, 0.5), scale=(0.012, 0.012, 0.28), rot=(0, 0.5, 0), verts=6)
        for k in range(3): obj('ball', plain((0.95, 0.95, 0.95), rough=1.0), tb, loc=(0.04 * math.cos(k * 2.1), 0.04 * math.sin(k * 2.1), 0.5 + 0.09 * k), scale=(0.04 - 0.008 * k,) * 3, seg=8, rings=4)   # steam
    elif kind == 'gold':
        gold = plain((1.0, 0.76, 0.22), rough=0.25, spec=0.9); r = random.Random(3)
        for k in range(26):
            a = r.uniform(0, TAU); d = r.uniform(0, 0.2) * (1 - k / 40); obj('ball', gold, tb, loc=(d * math.cos(a), d * math.sin(a), 0.24 + 0.012 * k * r.uniform(0.4, 1)), scale=(0.045, 0.045, 0.02), seg=10, rings=5, rot=(r.uniform(-0.5, 0.5), r.uniform(-0.5, 0.5), 0))
        obj('cone', plain((0.20, 0.72, 0.60), rough=0.1), tb, loc=(0, 0, 0.55), scale=(0.05, 0.05, 0.1), verts=6, smooth=False); obj('cone', plain((0.20, 0.72, 0.60), rough=0.1), tb, loc=(0, 0, 0.45), scale=(0.05, 0.05, 0.1), verts=6, smooth=False, rot=(math.pi, 0, 0))
    elif kind == 'smores':
        for k in range(4):
            z = 0.24 + 0.085 * k
            obj('box', plain((0.72, 0.50, 0.26), rough=0.8), tb, loc=(0, 0, z), scale=(0.24, 0.24, 0.022), bevel=0.004, rot=(0, 0, 0.2 * k)); obj('box', plain((0.24, 0.12, 0.06), rough=0.4), tb, loc=(0, 0, z + 0.022), scale=(0.21, 0.21, 0.02), bevel=0.004, rot=(0, 0, 0.2 * k))
            obj('cyl', plain((0.98, 0.96, 0.92), rough=0.6), tb, loc=(0, 0, z + 0.05), scale=(0.1, 0.1, 0.04), verts=16)
    elif kind == 'cupcake':
        obj('cone', plain((0.36, 0.62, 0.90), rough=0.6), tb, loc=(0, 0, 0.33), scale=(0.2, 0.2, 0.22), verts=14, top=0.72, rot=(math.pi, 0, 0), smooth=False)
        for k, (z, rad) in enumerate(((0.47, 0.22), (0.56, 0.17), (0.64, 0.12), (0.71, 0.07))): obj('ball', plain((0.99, 0.74, 0.84), rough=0.4), tb, loc=(0, 0, z), scale=(rad, rad, 0.07))
        obj('ball', plain((0.86, 0.10, 0.14), rough=0.15), tb, loc=(0, 0, 0.79), scale=(0.045,) * 3)
        for k in range(14): obj('ball', plain(kit.CAST[k % 8], rough=0.3), tb, loc=(0.16 * math.cos(k * 1.9) * (1 - k / 28), 0.16 * math.sin(k * 1.9) * (1 - k / 28), 0.5 + 0.016 * k), scale=(0.012,) * 3, seg=6, rings=4)
    else:                                                                           # the goldfish
        obj('ball', plain((0.62, 0.84, 0.96), rough=0.02), tb, loc=(0, 0, 0.42), scale=(0.2, 0.2, 0.19)); obj('cyl', plain((0.2, 0.5, 0.85), rough=0.05), tb, loc=(0, 0, 0.47), scale=(0.17, 0.17, 0.006), verts=24)
        f = empty(tb, (0.02, -0.21, 0.42)); o = plain((0.98, 0.50, 0.10), rough=0.3)
        obj('ball', o, f, scale=(0.06, 0.03, 0.035)); obj('cone', o, f, loc=(0.07, 0, 0), scale=(0.035, 0.012, 0.05), rot=(0, math.pi / 2, 0), verts=6)
        obj('ball', plain((0.02, 0.02, 0.02)), f, loc=(-0.035, -0.022, 0.01), scale=(0.008,) * 3, seg=6, rings=4)


def build_home(biome, base, B, r):
    """Inside: a round room under a dome in the world's own bricks, its own hearth, couch, rug and table."""
    R = ROOM[biome]; lights = []; fire = None
    obj('cyl', planks(R['floor'][0], R['floor'][1], scale=3.2), base, loc=(0, 0, -0.05), scale=(3.0, 3.0, 0.1), verts=48)
    obj('ball', bricks(B['wall'][0], B['wall'][1], B['wall'][2], scale=20, coords='UV', bump=0.8), base, loc=(0, 0, 0), scale=(2.9, 2.9, 2.5), seg=64, rings=32)
    obj('cyl', plain(R['rug'], rough=0.95), base, loc=(0, -0.1, 0.012), scale=(1.25, 1.0, 0.02), verts=40)
    obj('torus', plain((0.86, 0.72, 0.36), rough=0.9), base, loc=(0, -0.1, 0.02), scale=(1.12, 0.9, 0.3), minor=0.02)
    fp = empty(base, (-0.95, 1.75, 0)); fp.rotation_mode = 'XYZ'; fp.rotation_euler = (0, 0, -0.38)
    if R['hearth'] == 'fire':
        stone = bricks((0.46, 0.34, 0.30), (0.38, 0.28, 0.25), (0.14, 0.11, 0.10), scale=7, coords='Object')
        obj('box', stone, fp, loc=(0, 0.1, 0.42), scale=(0.95, 0.42, 0.84), bevel=0.02); obj('box', stone, fp, loc=(0, 0.15, 1.3), scale=(0.5, 0.3, 1.2), bevel=0.02)
        obj('box', plain((0.02, 0.02, 0.02), rough=1), fp, loc=(0, -0.105, 0.30), scale=(0.56, 0.03, 0.44), bevel=0.0)
        fire = kit.campfire(fp, 1.5); fire.location = (0, -0.16, 0.06)
    elif R['hearth'] == 'torch':                                                    # the pyramid: two torches and a painted eye
        for sx in (-0.45, 0.45):
            obj('cyl', plain((0.50, 0.36, 0.20)), fp, loc=(sx, 0, 0.55), scale=(0.035, 0.035, 1.1), verts=8); obj('cone', plain((0.84, 0.66, 0.24), rough=0.3), fp, loc=(sx, 0, 1.13), scale=(0.1, 0.1, 0.14), verts=10, rot=(math.pi, 0, 0))
            obj('cone', plain((1.0, 0.55, 0.08), emit=12.0), fp, loc=(sx, 0, 1.3), scale=(0.07, 0.07, 0.24), verts=7); lights.append((point((1.0, 0.6, 0.25), 22, fp, (sx, -0.1, 1.35), 0.1), 22))
        obj('box', bricks(B['wall'][0], B['wall'][1], B['wall'][2], scale=5, coords='Object'), fp, loc=(0, 0.15, 0.5), scale=(0.5, 0.3, 1.0), bevel=0.02)
        obj('ball', plain((1.0, 0.76, 0.22), rough=0.25, spec=0.9), fp, loc=(0, -0.01, 0.78), scale=(0.16, 0.02, 0.09)); obj('ball', plain((0.05, 0.2, 0.5)), fp, loc=(0, -0.03, 0.78), scale=(0.06, 0.02, 0.06))
    else:                                                                           # the cave: crystals that glow
        r2 = random.Random(8)
        for k in range(7):
            a = k * 0.9; d = 0.1 + 0.07 * k; h = r2.uniform(0.5, 1.3)
            obj('cone', plain((1.0, 0.42, 0.08), emit=1.8, rough=0.2), fp, loc=(d * math.cos(a), d * math.sin(a) * 0.6, h / 2), scale=(0.09, 0.09, h), verts=6, smooth=False, rot=(r2.uniform(-0.25, 0.25), r2.uniform(-0.25, 0.25), 0))
        lights.append((point((1.0, 0.45, 0.12), 55, fp, (0, -0.35, 0.7), 0.25), 55))
    couch = empty(base, (0.55, 1.15, 0)); couch.rotation_mode = 'XYZ'; couch.rotation_euler = (0, 0, 0.32); cm = plain(R['couch'], rough=0.9, sheen=0.5)
    obj('box', cm, couch, loc=(0, 0, 0.19), scale=(1.3, 0.62, 0.26), bevel=0.08); obj('box', cm, couch, loc=(0, 0.26, 0.48), scale=(1.3, 0.16, 0.5), bevel=0.08)
    for sx in (-1, 1): obj('box', cm, couch, loc=(sx * 0.66, 0, 0.32), scale=(0.16, 0.62, 0.44), bevel=0.07)
    tb = empty(base, (0, -0.15, 0)); wood = planks((0.34, 0.22, 0.13), (0.28, 0.18, 0.10), scale=8)
    obj('cyl', wood, tb, loc=(0, 0, 0.2), scale=(0.42, 0.42, 0.04), verts=32); obj('cyl', wood, tb, loc=(0, 0, 0.1), scale=(0.06, 0.06, 0.2), verts=12)
    dish(R['dish'], tb)
    sh = empty(base, (-1.35, 0.55, 0)); sh.rotation_mode = 'XYZ'; sh.rotation_euler = (0, 0, -1.15)
    obj('box', wood, sh, loc=(0, 0, 0.6), scale=(0.8, 0.26, 1.2), bevel=0.02)
    for row in range(3):
        x = -0.32
        while x < 0.3:
            wdt = r.uniform(0.05, 0.09); obj('box', plain(r.choice(kit.CAST), rough=0.6), sh, loc=(x + wdt / 2, -0.11, 0.2 + row * 0.36 + 0.12), scale=(wdt, 0.12, r.uniform(0.2, 0.27)), bevel=0.0); x += wdt + 0.008
    lp = empty(base, (1.05, 0.35, 0)); obj('cyl', plain((0.2, 0.18, 0.16)), lp, loc=(0, 0, 0.5), scale=(0.02, 0.02, 1.0), verts=8)
    obj('cone', plain((1.0, 0.84, 0.52), emit=3.0), lp, loc=(0, 0, 1.05), scale=(0.2, 0.2, 0.24), verts=20, top=0.55)
    lights.append((point((1.0, 0.82, 0.6), 110, lp, (0, 0, 0.95), 0.15), 110))
    cols = r.sample(kit.CAST, 8); cast = []
    spots = [((0.28, 0.98, 0.33), 0.0), ((0.82, 1.16, 0.33), 0.0)] + [((0.78 * math.cos(a), -0.15 + 0.62 * math.sin(a), 0.02), None) for a in (math.radians(d) for d in (128, 176, 4, 52))]
    for k, (p, facing) in enumerate(spots):
        c = Sprout(cols[k], (0.19 if k < 2 else 0.16) * r.uniform(0.92, 1.12), base, r.randrange(999)); c.root.location = p
        face(c.root, (0.31, -0.95) if facing is not None else (-p[0], -0.15 - p[1])); cast.append((c, Vector(p), k))
    return dict(base=base, fire=fire, cast=cast, lights=lights)
