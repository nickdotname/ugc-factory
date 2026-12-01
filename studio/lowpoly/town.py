"""Render one what.if.town story in Blender (bpy, Workbench: flat CPU rendering, no GPU): a little town on a slab,
its people and cars going about their day, and one rule ("what if...") that changes it a step at a time.

    python studio/lowpoly/town.py PLAN.json OUT_DIR

PLAN.json is written by studio/town_video.py: {"w", "h", "fps", "n", "seed", "rule", "subject", "values", "steps":
[frame, ...], "payoff": frame, "light", "only": [frames] | null}.
Frames are written as OUT_DIR/00000.png ... (RGBA: the sky is painted under them by town_video.py).

Everything visible is a CC0 Kenney kit (studio/lowpoly/kits.json: city kits, cars, blocky characters) or a box we
make here (the slab, water, snow, clouds). People are the blocky characters, animated here by swinging their own
parts (legs and arms hang from their hips and shoulders), so a walk, a run, a cheer or a jump is a few lines.

The rules (`rule`), each one value per step (values[k] after steps[k]; values[0] holds before the first step):
  grow    the subject (car, person, tree, house) is scaled to the value          people run from it
  clone   the subject (person or car) appears value times, spreading outward     roofs too, at the end
  float   gravity is off: things rise (people, then cars, trees, houses)         payoff: everything falls back
  flood   the water stands at the value (metres)                                 people climb onto roofs, cars float
  snow    the snow stands at the value (metres), snow falls                       cars and people buried
  rain    value subjects have fallen from the sky onto a pile in the square
  stack   value houses stand on top of each other in the square                  the tower reaches the clouds
  vanish  the kinds of thing in values[k] are gone (cars, trees, houses, people)  the hero is left alone
"""
import json, math, os, random, sys
import bpy
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, 'cache')
S = 4.0                    # one road tile is S metres

SPAN = 10                  # the town spans tiles -SPAN..SPAN; roads where (i - 2) % 4 == 0, a ring road at the edge
PERSON = 0.72              # a blocky character (2.4 units) at this scale is ~1.75 m
CAR = 1.45
HOUSE = 3.6
OFFICE = 4.4
CHAR_IDS = 'abcdefghijklmnopqr'


def kit(name, model):
    p = os.path.join(CACHE, name, 'Models', 'GLB format', model + '.glb')
    return p if os.path.exists(p) else None


# ---------------------------------------------------------------- library: each model imported once, then copied
LIB, LIBCOL = {}, None
MATS = {}


def load(path):
    global LIBCOL
    if path in LIB: return LIB[path]
    if LIBCOL is None: LIBCOL = bpy.data.collections.new('lib')          # never linked to the scene: not rendered
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in list(o.users_collection): c.objects.unlink(o)
        LIBCOL.objects.link(o)
        if o.animation_data: o.animation_data_clear()
        o.rotation_mode = 'XYZ'
    LIB[path] = [o for o in new if o.parent is None]
    return LIB[path]


def _dup(o, parent):
    c = o.copy(); bpy.context.scene.collection.objects.link(c)
    if parent is not None: c.parent = parent; c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    for ch in o.children: _dup(ch, c)
    return c


def place(path, loc=(0, 0, 0), rot=0.0, scale=1.0, mat=None):
    root = bpy.data.objects.new('i', None); bpy.context.scene.collection.objects.link(root)
    for r in load(path): _dup(r, root)
    root.location = Vector(loc); root.rotation_euler = (0, 0, rot); root.scale = (scale,) * 3
    if mat is not None:
        for o in root.children_recursive:
            if o.type == 'MESH' and o.material_slots:
                o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = mat
    return root


def flat(name, rgb):
    """A plain colour (no texture). Workbench's texture mode shows a material without an image in its own colour."""
    m = MATS.get(name)
    if m is None:
        m = bpy.data.materials.new(name); m.diffuse_color = (*rgb, 1.0); m.use_nodes = True
        b = m.node_tree.nodes.get('Principled BSDF')
        if b: b.inputs['Base Color'].default_value = (*rgb, 1.0)
        MATS[name] = m
    return m


def cube(name, size, loc, rgb, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = size; o.data.materials.append(flat('c_%.2f_%.2f_%.2f' % tuple(rgb), rgb))
    if parent: o.parent = parent
    return o


def ico(name, r, loc, rgb, sub=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc)
    o = bpy.context.object; o.name = name; o.data.materials.append(flat('c_%.2f_%.2f_%.2f' % tuple(rgb), rgb))
    return o


def disc(r, loc, rgb):
    """A contact shadow: a dark flat disc on the ground under a person or a car (Workbench's own shadows cost 2 s a frame)."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=r, depth=0.02, location=loc)
    o = bpy.context.object; o.data.materials.append(flat('shadow_%.2f' % rgb[0], rgb)); return o


ROOF_SHIFTS = [None, (0.98, 0.55, 0.32), (0.95, 0.42, 0.42), (0.40, 0.55, 0.95), (0.62, 0.45, 0.85), (0.96, 0.72, 0.30)]


def roof_variants():
    """The suburban kit paints every roof from one green swatch of its colour map: copies of the material whose map has
    that swatch recoloured give each house its own roof colour (orange, red, blue, purple, yellow)."""
    src = kit('suburban', 'building-type-a'); load(src)
    base = next((m for m in bpy.data.materials if m.node_tree and any(n.type == 'TEX_IMAGE' and n.image and 'colormap' in n.image.name for n in m.node_tree.nodes)), None)
    if base is None: return [None]
    img = next(n.image for n in base.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
    w, h = img.size; px = list(img.pixels[:])
    out = [None]
    for k, rgb in enumerate(ROOF_SHIFTS[1:]):
        p = px[:]
        # the roof swatch: x 0..1/8, y (from the top) 1/4..1/2 of the map; Blender's pixel rows start at the bottom
        for y in range(h // 2, h * 3 // 4):
            for x in range(0, w // 8):
                i = (y * w + x) * 4; lum = 0.5 * p[i] + 0.8 * p[i + 1] * 0.6 + 0.2 * p[i + 2]
                f = 0.55 + 0.9 * lum
                p[i], p[i + 1], p[i + 2] = rgb[0] * f, rgb[1] * f, rgb[2] * f
        im2 = bpy.data.images.new('roof%d' % k, w, h, alpha=True); im2.pixels = p
        m2 = base.copy(); m2.name = 'roof%d' % k
        for n in m2.node_tree.nodes:
            if n.type == 'TEX_IMAGE': n.image = im2
        out.append(m2)
    return out


# ---------------------------------------------------------------- people
class Person:
    """A Kenney blocky character with its parts posed by hand: legs from the hips, arms from the shoulders."""
    def __init__(self, cid, loc=(0, 0, 0), face=0.0, scale=PERSON, shadow=True):
        self.root = place(kit('blocky', 'character-' + cid), loc, face, scale)
        parts = {o.name.split('.')[0]: o for o in self.root.children_recursive}
        self.legs = [parts.get('leg-left'), parts.get('leg-right')]
        self.arms = [parts.get('arm-left'), parts.get('arm-right')]
        self.torso, self.head = parts.get('torso'), parts.get('head')
        self.top = parts.get('root')
        self.scale = scale; self.base = Vector(loc); self.face = face
        self.shadow = disc(0.55 * scale / PERSON, (loc[0], loc[1], 0.03), (0.30, 0.42, 0.30)) if shadow else None
        self.phase = (hash(cid) % 100) / 100 * 6.28

    def at(self, loc, face, scale=None):
        s = self.scale if scale is None else scale
        self.root.location = Vector(loc); self.root.rotation_euler = (0, 0, face); self.root.scale = (max(s, 1e-4),) * 3
        if self.shadow:
            self.shadow.location = (loc[0], loc[1], 0.03)                      # stays on the ground, shrinks as they rise
            k = max(0.0, 1 - loc[2] / 6.0) * s / PERSON
            self.shadow.scale = (max(k, 1e-4),) * 3

    def pose(self, t, mode='idle', amount=1.0):
        """mode: idle, walk, run, cheer (arms up), shock (arms out, leaning back), swim, sit. t in seconds."""
        t = t + self.phase
        L = [0.0, 0.0]; A = [0.0, 0.0]; side = [0.0, 0.0]; bob = 0.0; lean = 0.0; head = 0.0
        if mode in ('walk', 'run'):
            fr = 1.7 if mode == 'walk' else 2.8; amp = 0.55 if mode == 'walk' else 0.95
            w = t * 2 * math.pi * fr
            L = [math.sin(w) * amp, -math.sin(w) * amp]; A = [-math.sin(w) * amp * 0.9, math.sin(w) * amp * 0.9]
            bob = abs(math.sin(w)) * (0.06 if mode == 'walk' else 0.14); lean = 0.0 if mode == 'walk' else 0.22
        elif mode == 'cheer':
            w = t * 2 * math.pi * 2.0
            A = [3.0 + 0.25 * math.sin(w), 3.0 + 0.25 * math.sin(w + 1)]; side = [0.25, -0.25]; bob = abs(math.sin(w)) * 0.25
        elif mode == 'shock':
            A = [2.2, 2.2]; side = [0.6, -0.6]; lean = -0.18; bob = 0.02 * math.sin(t * 30)
        elif mode == 'swim':
            w = t * 2 * math.pi * 1.2; A = [2.6 + 0.6 * math.sin(w), 2.6 - 0.6 * math.sin(w)]; side = [0.4, -0.4]
        else:                                                                       # idle: breathing, a look around
            bob = 0.015 * math.sin(t * 2.2); head = 0.25 * math.sin(t * 0.7)
        A = [a * amount for a in A]; L = [l * amount for l in L]
        for k, l in enumerate(self.legs):
            if l: l.rotation_euler = (L[k], 0, 0)
        for k, a in enumerate(self.arms):
            if a: a.rotation_euler = (A[k], side[k] * (1 if k == 0 else 1), 0)
        if self.top: self.top.location.z = bob * 2.4; self.top.rotation_euler = (lean, 0, 0)
        if self.head: self.head.rotation_euler = (0, 0, head)


# ---------------------------------------------------------------- the town
class Town:
    """Roads every 4 tiles (x or y = +-2, 6, 10 tiles), houses facing them, offices in the middle ring, an open square
    in the middle block for the story, the whole thing standing on a slab of earth."""
    def __init__(self, r, roofs):
        self.r = r; self.roofs = roofs
        self.lots = []        # dict(x, y, face, kind, root, h)
        self.trees = []
        self.build()

    def build(self):
        r = self.r
        sub = ['building-type-%s' % c for c in 'abcdefghijklmnopqrstu']
        com = ['building-%s' % c for c in 'abcdefghijklmn']
        tall = ['building-skyscraper-%s' % c for c in 'abcde']
        for i in range(-SPAN, SPAN + 1):
            for j in range(-SPAN, SPAN + 1):
                x, y = i * S, j * S
                bi, bj = (i - 2) % 4, (j - 2) % 4
                if bi == 0 and bj == 0: place(kit('roads', 'road-crossroad-path'), (x, y, 0), 0, S); continue
                if bi == 0: place(kit('roads', 'road-straight'), (x, y, 0), 0, S); continue
                if bj == 0: place(kit('roads', 'road-straight'), (x, y, 0), math.pi / 2, S); continue
                if abs(i) <= 1 and abs(j) <= 1: continue                       # the square
                if abs(i) == abs(j) and abs(i) <= 5: continue                   # the diagonals stay open for the ground-level cameras
                if bi == 2 and bj == 2:                                         # the middle of a block: a garden
                    if r.random() < 0.85: self.trees.append(place(kit('suburban', 'tree-large' if r.random() < 0.6 else 'tree-small'), (x + r.uniform(-1, 1), y + r.uniform(-1, 1), 0), r.uniform(0, 6), S * r.uniform(1.3, 1.7)))
                    continue
                # Kenney models face -y at rotation 0: turn each one to its nearest road
                face = 0.0 if bj == 1 else math.pi if bj == 3 else (-math.pi / 2 if bi == 1 else math.pi / 2)
                d = max(abs(i), abs(j))
                if d <= 3:                                                      # low offices round the square, a few towers further out
                    m = kit('commercial', r.choice(com)); sc = OFFICE; kind = 'office'
                elif d <= 6 and r.random() < 0.22:
                    m = kit('commercial', r.choice(tall)); sc = OFFICE; kind = 'office'
                else:
                    m = kit('suburban', r.choice(sub)); sc = HOUSE; kind = 'house'
                if m is None: continue
                root = place(m, (x, y, 0), face, sc, mat=r.choice(self.roofs) if kind == 'house' else None)
                self.lots.append(dict(x=x, y=y, face=face, kind=kind, root=root, h=None))
        bpy.context.view_layer.update()
        for lot in self.lots: lot['h'] = self.height_of(lot['root'])
        # the square: paving, four small trees at its corners, open for the story
        cube('square', (3 * S - 0.4, 3 * S - 0.4, 0.06), (0, 0, 0.03), (0.90, 0.87, 0.80))
        for (x, y) in ((-4.6, 0.6), (4.6, -0.6), (0.6, 4.6), (-0.6, -4.6)):
            self.trees.append(place(kit('suburban', 'tree-small'), (x, y, 0.05), r.uniform(0, 6), S * 1.3))
        # the slab the town stands on: grass on top, earth sides
        e = (SPAN + 0.5) * S + 3
        self.edge = e
        cube('grass', (2 * e, 2 * e, 0.4), (0, 0, -0.21), (0.58, 0.80, 0.45))
        cube('earth', (2 * e - 0.01, 2 * e - 0.01, 3.2), (0, 0, -2.0), (0.66, 0.47, 0.34))
        cube('rock', (2 * e - 0.8, 2 * e - 0.8, 2.4), (0, 0, -4.6), (0.52, 0.42, 0.40))
        for k in range(44):                                                     # trees round the edge
            u = k / 44 * 4; side = int(u); f = u - side; rr = e - 1.6
            x, y = [(-rr + 2 * rr * f, -rr), (rr, -rr + 2 * rr * f), (rr - 2 * rr * f, rr), (-rr, rr - 2 * rr * f)][side]
            self.trees.append(place(kit('suburban', 'tree-large'), (x + r.uniform(-0.5, 0.5), y + r.uniform(-0.5, 0.5), 0), r.uniform(0, 6), S * r.uniform(1.3, 2.0)))

    @staticmethod
    def height_of(root):
        zs = [(o.matrix_world @ Vector(c)).z for o in root.children_recursive if o.type == 'MESH' for c in o.bound_box]
        return max(zs) if zs else 4.0


def lanes():
    """Car loops: rectangles along the ring roads (x or y = +-2S, +-6S), driving on the right."""
    out = []
    for a in (2 * S, 6 * S):
        o = 0.9
        out.append([(-a + o, -a + o), (a - o, -a + o), (a - o, a - o), (-a + o, a - o)][::-1])
        out.append([(-a - o, -a - o), (a + o, -a - o), (a + o, a + o), (-a - o, a + o)])
    return out


def along(loop, d):
    """Position and heading at distance d along a closed polyline."""
    segs = list(zip(loop, loop[1:] + loop[:1])); total = sum(math.dist(a, b) for a, b in segs); d %= total
    for a, b in segs:
        L = math.dist(a, b)
        if d <= L:
            u = d / L; return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u), math.atan2(b[1] - a[1], b[0] - a[0])
        d -= L
    return loop[0], 0.0


# ---------------------------------------------------------------- timing helpers
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def smooth(u): u = clamp(u); return u * u * (3 - 2 * u)
def out_cubic(u): u = clamp(u); return 1 - (1 - u) ** 3
def out_back(u, k=1.9):
    u = clamp(u); return 1 + (k + 1) * (u - 1) ** 3 + k * (u - 1) ** 2


def stepped(f, steps, values, dur, ease=out_back, logscale=False):
    """The value at frame f: values[0] before steps[0], easing to values[k+1] over `dur` frames from steps[k]."""
    v = values[0]
    for k, s in enumerate(steps):
        if k + 1 >= len(values) or f < s: break
        a, b = values[k], values[k + 1]; u = ease((f - s) / dur)
        v = math.exp(math.log(a) + (math.log(b) - math.log(a)) * u) if logscale and a > 0 and b > 0 else a + (b - a) * u
    return v


# ---------------------------------------------------------------- look
LIGHTS = {'day': (0.45, -0.35, 0.80), 'golden': (0.75, -0.25, 0.45), 'dusk': (-0.6, -0.3, 0.55)}


def setup(plan):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.render.resolution_x, sc.render.resolution_y = plan['w'], plan['h']
    sc.render.resolution_percentage = 100
    sh = sc.display.shading
    sh.light = 'STUDIO'; sh.studio_light = os.environ.get('CQ_TOWN_STUDIO', 'outdoor.sl'); sh.color_type = 'TEXTURE'
    sh.show_shadows = False                                     # 2 s a frame on two cores; contact discs stand in
    sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.cavity_ridge_factor = 0.6; sh.cavity_valley_factor = 1.4; sh.curvature_ridge_factor = 0.5; sh.curvature_valley_factor = 0.8
    sh.show_object_outline = True; sh.object_outline_color = (0.16, 0.13, 0.22)
    sh.show_specular_highlight = False
    sh.use_dof = True
    sc.display.light_direction = LIGHTS.get(plan.get('light'), LIGHTS['day'])
    sc.display.render_aa = 'FXAA'
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.compression = 15
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24.0; cam.data.clip_end = 2000
    cam.data.dof.use_dof = True
    return sc, cam


def clouds(r, away, n=9):
    """Puffs of cloud on the far side of the town from the camera (`away`: the camera's azimuth), never in front of it."""
    out = []
    for k in range(n):
        a = away + math.pi + r.uniform(-1.1, 1.1); d = r.uniform(45, 95); z = r.uniform(28, 55)
        root = bpy.data.objects.new('cloud', None); bpy.context.scene.collection.objects.link(root)
        for j in range(r.randint(4, 6)):
            o = ico('puff', r.uniform(2.2, 4.2), (r.uniform(-5, 5), r.uniform(-2, 2), r.uniform(-0.8, 1.2)), (0.98, 0.98, 1.0), sub=2); o.parent = root
        root.location = (math.sin(a) * d, -math.cos(a) * d, z); root.scale = (1.2, 1.0, 0.7)
        out.append((root, Vector(root.location), r.uniform(0.3, 0.8)))
    return out


# ---------------------------------------------------------------- the story
def mound(n, size, base=5.5, rng=None):
    """n spots on a pile: each layer a hex grid of `size` spacing inside a circle that shrinks as the layers rise,
    filled from the middle out, so the pile is a mound with a peak (not a ring)."""
    out, layer = [], 0
    while len(out) < n:
        rad = max(size * 0.5, base - layer * size * 0.55)
        pts = []
        for i in range(-12, 13):
            for j in range(-12, 13):
                x = (i + 0.5 * (j % 2)) * size + (layer % 2) * size * 0.5; y = j * size * 0.87
                if math.hypot(x, y) <= rad: pts.append((math.hypot(x, y), x, y))
        pts.sort()
        for _d, x, y in pts:
            jx, jy = (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3)) if rng else (0, 0)
            out.append((x + jx, y + jy, 0.06 + layer * size * 0.55))
        layer += 1
    return out[:n]


class Story:
    def __init__(self, plan):
        self.p = plan; self.fps = plan['fps']; self.n = plan['n']
        self.r = random.Random(plan['seed'])
        self.rule = plan['rule']; self.subject = plan.get('subject') or 'person'
        self.steps = plan['steps']; self.values = plan['values']; self.payoff = plan['payoff']
        self.dur = int(0.4 * self.fps)
        r = self.r
        self.town = Town(r, roof_variants())
        self.clouds = clouds(r, plan.get('az0', 0.0))
        cids = list(CHAR_IDS); r.shuffle(cids)
        self.hero_cid = cids[0]
        self.hero = Person(cids[0], (0, 0.8, 0.06), 0.0)                     # "you": in the square, facing the camera side
        self.people = []                                                      # (Person, path, offset, speed)
        for k in range(18):
            seg = self.walk_path(r); p = Person(cids[1 + k % (len(cids) - 1)], (seg[0][0], seg[0][1], 0), 0)
            self.people.append(dict(p=p, seg=seg, off=r.uniform(0, 1), speed=r.uniform(1.1, 1.5)))
        self.cars = []
        names = ['sedan', 'taxi', 'police', 'van', 'suv', 'hatchback-sports', 'delivery', 'ambulance', 'truck', 'garbage-truck']
        loops = lanes()
        for k in range(12):
            loop = loops[k % len(loops)]
            c = place(kit('cars', r.choice(names)), (0, 0, 0), 0, CAR)
            sh = disc(1.5, (0, 0, 0.03), (0.33, 0.33, 0.37))
            self.cars.append(dict(o=c, sh=sh, loop=loop, d0=r.uniform(0, 200), v=r.uniform(6.5, 9.0)))
        self.extra = []                                                        # the rule's own things
        getattr(self, 'init_' + self.rule)()

    def walk_path(self, r):
        a = r.choice([-2, 2]) * S; off = r.choice([-2.1, 2.1])            # the pavements of the roads round the square
        y0 = r.uniform(-20, 4); L = r.uniform(6, 14)
        if r.random() < 0.5: return [(a + off, y0), (a + off, y0 + L)]
        return [(y0, a + off), (y0 + L, a + off)]

    # ---- shared per-frame life
    def t(self, f): return f / self.fps

    def live(self, f, frozen_cars=None, people_mode=None):
        t = self.t(f)
        for c in self.cars:
            tt = t if frozen_cars is None else min(t, frozen_cars)
            (x, y), h = along(c['loop'], c['d0'] + c['v'] * tt)
            c['o'].location = (x, y, 0.06); c['o'].rotation_euler = (0, 0, h + math.pi / 2)
            c['sh'].location = (x, y, 0.035); c['sh'].scale = (0.9, 1.6, 1); c['sh'].rotation_euler = (0, 0, h)
        for q in self.people:
            (x0, y0), (x1, y1) = q['seg']; L = math.dist((x0, y0), (x1, y1))
            d = (q['off'] * 2 * L + q['speed'] * t) % (2 * L); fwd = d < L; u = d / L if fwd else 2 - d / L
            x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
            ang = math.atan2(y1 - y0, x1 - x0) * 1 + (0 if fwd else math.pi)
            q['pos'] = (x, y); q['p'].at((x, y, 0.06), ang + math.pi / 2); q['p'].pose(t, 'walk')
        for root, base, sp in self.clouds:
            root.location = base + Vector((t * sp, 0, 0))

    def react(self, f, center=(0, 0), radius=30, since=None):
        """People near the centre stop and stare, then run from it."""
        t = self.t(f)
        if since is None or f < since: return
        for q in self.people:
            x, y = q['pos']; dx, dy = x - center[0], y - center[1]; d = math.hypot(dx, dy) or 1
            if d > radius: continue
            dt = (f - since) / self.fps
            look = math.atan2(-dy, -dx) + math.pi / 2
            if dt < 0.5:
                q['p'].at((x, y, 0.06), look); q['p'].pose(t, 'shock')
            else:
                run = (dt - 0.5) * 5.5; nx, ny = x + dx / d * run, y + dy / d * run
                lim = self.town.edge - 2; nx, ny = clamp(nx, -lim, lim), clamp(ny, -lim, lim)
                q['p'].at((nx, ny, 0.06), look + math.pi); q['p'].pose(t, 'run')

    def hero_pose(self, f, mode=None):
        t = self.t(f)
        last = max([s for s in self.steps if s <= f] or [-999])
        m = mode or ('shock' if 0 <= f - last < 0.7 * self.fps else 'idle')
        self.hero.pose(t, m)

    # ---- grow: one thing gets bigger every step
    def init_grow(self):
        s = self.subject
        if s == 'car': o = place(kit('cars', 'sedan'), (0, -1.5, 0.06), 0.4, CAR); self.base_h = 1.9
        elif s == 'tree': o = place(kit('suburban', 'tree-large'), (0, -1.5, 0.06), 0, S * 1.5); self.base_h = 4.6
        elif s == 'house': o = place(kit('suburban', 'building-type-c'), (0, -1.5, 0.06), 0, HOUSE); self.base_h = 4.2
        else:
            self.grower = self.hero; self.base_h = 1.75; self.hero.root.location = (0, -1.5, 0.06); return
        self.grower = None; self.grow_obj = o; self.base_scale = o.scale[0]

    def frame_grow(self, f):
        v = stepped(f, self.steps, self.values, self.dur * 1.4, ease=out_back, logscale=True)
        self.live(f)
        if self.grower is not None:
            self.hero.at((0, -1.5, 0.06), 0.0, PERSON * v); self.hero.pose(self.t(f), 'shock' if v > 1.5 else 'idle', 0.6)
        else:
            self.grow_obj.scale = (self.base_scale * v,) * 3; self.hero_pose(f)
            self.hero.at((3.2, -3.0, 0.06), 0.6 + math.pi)
        self.react(f, since=self.steps[1] if len(self.steps) > 1 else self.steps[0])
        h = self.base_h * v
        return Vector((0, -1.5, h * 0.5)), max(h, 3.0)

    # ---- clone: the subject appears value times
    def init_clone(self):
        r = self.r; spots = []
        for i in range(-60, 61):                                               # the square, then the streets, by distance
            for j in range(-60, 61):
                x, y = i * 1.25, j * 1.25
                if max(abs(x), abs(y)) > SPAN * S: continue
                on_road = min(abs(abs(x) % (4 * S) - 2 * S), abs(abs(y) % (4 * S) - 2 * S)) < 2.6
                in_square = max(abs(x), abs(y)) < 1.5 * S - 0.6
                if in_square or on_road: spots.append((math.hypot(x, y) + r.uniform(0, 1.5), x + r.uniform(-0.3, 0.3), y + r.uniform(-0.3, 0.3), 0.06))
        spots.sort()
        roofs = [(0, l['x'] + r.uniform(-1, 1), l['y'] + r.uniform(-1, 1), l['h']) for l in self.town.lots if l['kind'] == 'house']
        r.shuffle(roofs)
        n = int(max(self.values))
        street = spots[:max(1, n - len(roofs) // 2)]
        self.spots = [(x, y, z) for _d, x, y, z in street] + [(x, y, z) for _d, x, y, z in roofs][:max(0, n - len(street))]
        self.copies = []
        car = self.subject == 'car'
        if car:                                                                # parked in rows: the square first, then the roads
            rows = []
            for i in range(-30, 31):
                for j in range(-30, 31):
                    x, y = i * 2.7, j * 4.6
                    if max(abs(x), abs(y)) > SPAN * S - 2: continue
                    on_x = abs(abs(y) % (4 * S) - 2 * S) < 1.6                 # a road running along x: park across it
                    on_y = abs(abs(x) % (4 * S) - 2 * S) < 1.6
                    sq = max(abs(x), abs(y)) < 1.5 * S - 1.5
                    if sq or on_y: rows.append((math.hypot(x, y), x, y, 0.06, 0.0))
                    elif on_x: rows.append((math.hypot(x, y) + 0.5, y * 0 + x, y, 0.06, math.pi / 2))
            rows.sort(); self.car_rot = [rt for *_x, rt in rows]
            self.spots = [(x, y, z) for _d, x, y, z, _r in rows]
        for k, (x, y, z) in enumerate(self.spots[:n]):
            if car:
                o = place(kit('cars', 'sedan'), (x, y, z), self.car_rot[k] + r.choice([0, math.pi]) + r.uniform(-0.08, 0.08), CAR); o.scale = (1e-4,) * 3
                self.copies.append((o, None, k))
            else:
                p = Person(self.hero_cid, (x, y, z), r.uniform(0, 6.28), shadow=z < 1)
                p.root.scale = (1e-4,) * 3; self.copies.append((p.root, p, k))

    def frame_clone(self, f):
        self.live(f, frozen_cars=None if self.subject != 'car' else None)
        t = self.t(f)
        for o, p, k in self.copies:
            # copy k belongs to the first step whose value exceeds k; it pops in staggered through that step's first 0.6 s
            st = next((j for j, v in enumerate(self.values) if v > k), None)
            if st is None or st == 0: show = 0.0 if st is None else 1.0
            else:
                s = self.steps[st - 1]; lo = self.values[st - 1]; hi = self.values[st]
                at = s + int((k - lo) / max(1, hi - lo) * 0.6 * self.fps)
                show = out_back((f - at) / (0.25 * self.fps), 2.4) if f >= at else 0.0
            sc = (PERSON if p else CAR) * max(show, 1e-4)
            o.scale = (sc,) * 3
            if p: p.pose(t + k * 0.13, 'cheer' if k % 3 == 0 and f > self.payoff else 'idle')
            if p and p.shadow: p.shadow.scale = (max(show, 1e-4),) * 3
        self.hero_pose(f, 'cheer' if f >= self.payoff else None)
        n = stepped(f, self.steps, self.values, self.dur)
        rad = math.sqrt(max(1.0, n)) * (1.4 if self.subject != 'car' else 4.0)
        return Vector((0, 0, 1.0)), clamp(rad * 2, 6, 44)

    # ---- float: gravity off, a kind of thing at a time; at the payoff it comes back
    def init_float(self):
        r = self.r
        groups = {'people': [q['p'].root for q in self.people] + [self.hero.root], 'cars': [c['o'] for c in self.cars],
                  'trees': [t for t in self.town.trees], 'houses': [l['root'] for l in self.town.lots]}
        self.floaters = []
        for k, g in enumerate(self.values[1:]):
            for o in groups.get(g, []):
                self.floaters.append(dict(o=o, step=k, base=None, h=r.uniform(4, 16) if g != 'houses' else r.uniform(3, 10), spin=Vector((r.uniform(-0.4, 0.4), r.uniform(-0.4, 0.4), r.uniform(-0.5, 0.5))), ph=r.uniform(0, 6)))

    def frame_float(self, f):
        self.live(f, frozen_cars=self.t(self.steps[1]) if len(self.steps) > 1 else None)
        self.hero_pose(f)
        t = self.t(f); top = 0.0
        for q in self.floaters:
            o = q['o']
            s = self.steps[q['step']]
            if f < s: continue
            if q['base'] is None or f == s: q['base'] = (Vector(o.location), Euler(o.rotation_euler))
            base, rot = q['base']
            up = q['h'] * out_cubic((f - s) / (1.6 * self.fps)) + 0.4 * math.sin(t * 1.3 + q['ph'])
            if f >= self.payoff:                                                # gravity is back
                fall = (f - self.payoff) / self.fps; z = up - 0.5 * 30 * fall * fall
                if z <= 0:
                    land = math.sqrt(2 * up / 30); since = fall - land
                    z = abs(math.sin(since * 9)) * 0.6 * math.exp(-since * 5)
                    o.rotation_euler = (rot.x, rot.y, rot.z + q['spin'].z * 0.3)
                else:
                    o.rotation_euler = (rot.x + q['spin'].x * up * 0.1, rot.y + q['spin'].y * up * 0.1, rot.z + q['spin'].z * up * 0.1)
                o.location = (o.location.x, o.location.y, base.z + max(0.0, z))
            else:
                o.location = (o.location.x, o.location.y, base.z + up)
                o.rotation_euler = (rot.x + q['spin'].x * up * 0.1, rot.y + q['spin'].y * up * 0.1, rot.z + q['spin'].z * up * 0.1)
            top = max(top, up)
        return Vector((0, 0, 2 + top * 0.45)), 14 + top * 1.2

    def shake(self, f):
        """Camera shake: at the payoff of float (everything lands) and on every landing in rain/stack."""
        if self.rule == 'float' and f >= self.payoff: return 0.6 * math.exp(-(f - self.payoff - 10) / 8.0) if f > self.payoff + 6 else 0.0
        hits = getattr(self, 'hits', [])
        return min(1.0, sum(0.35 * math.exp(-(f - h) / 4.0) for h in hits if 0 <= f - h < 20))

    # ---- flood / snow: a level that rises a step at a time
    def init_flood(self):
        e = self.town.edge - 0.05
        col = (0.42, 0.74, 0.92) if self.rule == 'flood' else (0.97, 0.97, 1.0)
        self.water = cube('level', (2 * e, 2 * e, 1.0), (0, 0, 0), col)
        self.flakes = []
        if self.rule == 'snow':
            for k in range(160):
                o = cube('flake', (0.22, 0.22, 0.22), (0, 0, -50), (1, 1, 1)); self.flakes.append((o, self.r.uniform(-40, 40), self.r.uniform(-40, 40), self.r.uniform(0, 30), self.r.uniform(3, 6)))

    init_snow = init_flood

    def frame_flood(self, f):
        L = stepped(f, self.steps, self.values, self.dur * 2.2, ease=smooth)
        stop = next((self.t(s) for s, v in zip(self.steps, self.values[1:]) if v > 0.3), None)
        self.live(f, frozen_cars=stop)
        t = self.t(f)
        self.water.scale.z = max(L, 0.01); self.water.location.z = max(L, 0.01) / 2 - 0.02
        snow = self.rule == 'snow'
        for c in self.cars:
            if not snow and L > 0.5:
                c['o'].location.z = L - 0.5 + 0.12 * math.sin(t * 2 + c['d0']); c['o'].rotation_euler.z += 0.05 * math.sin(t * 0.7 + c['d0'])
        for q in self.people + [dict(p=self.hero, pos=(self.hero.root.location.x, self.hero.root.location.y))]:
            p = q['p']
            if L > 0.9 and not snow:
                p.root.location.z = L - 1.2 + 0.08 * math.sin(t * 3 + p.phase); p.pose(t, 'swim')
            elif snow and p is self.hero and L > 0.2:
                p.root.location.z = L; p.pose(t, 'shock' if f < self.payoff else 'cheer')
        if not snow and self.hero.root.location.z < 0.06: self.hero_pose(f)
        if snow:
            if f < self.steps[0]: self.hero_pose(f)
            for o, x, y, z0, v in self.flakes:
                z = 30 - ((z0 + v * t) % 30)
                o.location = (x + math.sin(t + z0), y, max(z, L)); o.scale = (0.22,) * 3 if f >= self.steps[0] else (1e-4,) * 3
        return Vector((0, 0, max(L, 1.0))), 22 + L * 1.5

    frame_snow = frame_flood

    # ---- rain: the subject falls from the sky onto a pile in the square
    def init_rain(self):
        r = self.r; n = int(max(self.values)); s = self.subject
        model = {'car': ('cars', ['sedan', 'taxi', 'police', 'van', 'suv']), 'house': ('suburban', ['building-type-%s' % c for c in 'abcdefgh']),
                 'tree': ('suburban', ['tree-large', 'tree-small'])}.get(s)
        size = {'car': 1.8, 'house': 3.2, 'tree': 2.6}.get(s, 1.2)
        self.drops, self.hits = [], []
        spots = mound(n, size, base=5.5, rng=r)
        for k in range(n):
            pos = spots[k]
            if model:
                o = place(kit(model[0], r.choice(model[1])), (0, 0, -100), r.uniform(0, 6.3), {'car': CAR * 0.9, 'house': HOUSE * 0.7, 'tree': S * 1.3}[s])
            else:
                o = Person(r.choice(CHAR_IDS), (0, 0, -100), r.uniform(0, 6.3), shadow=False).root
            st = next(j for j, v in enumerate(self.values) if v > k)
            s0 = self.steps[st - 1] if st > 0 else 0; lo = self.values[st - 1] if st > 0 else 0; hi = self.values[st]
            land = s0 + int((k - lo) / max(1, hi - lo) * 0.9 * self.fps) + 6
            self.drops.append(dict(o=o, pos=pos, land=land, rot=(r.uniform(-0.5, 0.5), r.uniform(-0.5, 0.5), r.uniform(0, 6.3))))
            self.hits.append(land)
        self.top_of = lambda f: max([d['pos'][2] for d in self.drops if d['land'] <= f] or [0.0])

    def frame_rain(self, f):
        self.live(f); self.hero.at((6.5, -6.5, 0.06), 0.8); self.hero_pose(f, 'shock' if f >= self.steps[0] else None)
        self.react(f, radius=14, since=self.steps[0])
        for d in self.drops:
            o, (x, y, z) = d['o'], d['pos']; dt = (d['land'] - f) / self.fps
            if dt > 1.2: o.location = (0, 0, -100); continue
            if dt > 0: o.location = (x, y, z + 0.5 * 40 * dt * dt); o.rotation_euler = (d['rot'][0] + dt * 3, d['rot'][1] + dt * 2, d['rot'][2])
            else:
                since = -dt; o.location = (x, y, z + abs(math.sin(since * 10)) * 0.5 * math.exp(-since * 7)); o.rotation_euler = d['rot']
        h = self.top_of(f)
        return Vector((0, 0, 1 + h * 0.5)), 10 + h * 1.6

    # ---- stack: houses on top of each other in the square
    def init_stack(self):
        r = self.r; n = int(max(self.values)); self.blocks, self.hits = [], []
        z = 0.06
        for k in range(n):
            m = kit('suburban', 'building-type-%s' % r.choice('abcdefghijklmnopqrstu'))
            o = place(m, (0, 0, -100), r.choice([0, math.pi / 2, math.pi, -math.pi / 2]), HOUSE * 0.85, mat=r.choice(self.town.roofs))
            st = next(j for j, v in enumerate(self.values) if v > k)
            s0 = self.steps[st - 1] if st > 0 else 0; lo = self.values[st - 1] if st > 0 else 0; hi = self.values[st]
            land = s0 + int((k - lo) / max(1, hi - lo) * 0.9 * self.fps) + 5 if st > 0 else 0
            self.blocks.append(dict(o=o, z=z, land=land, wob=r.uniform(-0.12, 0.12))); self.hits.append(land)
            z += 3.55
        self.tower = lambda f: max([b['z'] + 3.6 for b in self.blocks if b['land'] <= f] or [0.0])

    def frame_stack(self, f):
        self.live(f); self.hero.at((4.5, -5.0, 0.06), 0.7); self.hero_pose(f, 'cheer' if f >= self.payoff else None)
        t = self.t(f); h = self.tower(f)
        for b in self.blocks:
            o = b['o']; dt = (b['land'] - f) / self.fps
            if dt > 0.8: o.location = (0, 0, -100); continue
            sway = math.sin(t * 1.1) * 0.0025 * b['z']
            if dt > 0: o.location = (sway * 6, 0, b['z'] + 0.5 * 60 * dt * dt)
            else:
                since = -dt; o.location = (sway * 6, 0, b['z']); sq = 1 + 0.12 * math.exp(-since * 9) * math.cos(since * 25)
                o.scale = (HOUSE * 0.85 / sq ** 0.5, HOUSE * 0.85 / sq ** 0.5, HOUSE * 0.85 * sq)
            o.rotation_euler.y = sway * 0.5
        return Vector((0, 0, h * 0.5 + 1)), max(8.0, h * 1.05)

    # ---- vanish: one kind of thing after another is gone
    def init_vanish(self):
        self.groups = {'cars': [c['o'] for c in self.cars] + [c['sh'] for c in self.cars], 'trees': list(self.town.trees),
                       'houses': [l['root'] for l in self.town.lots], 'people': [q['p'].root for q in self.people] + [q['p'].shadow for q in self.people if q['p'].shadow]}
        self.gone = {}
        for k, g in enumerate(self.values[1:]):
            for j, o in enumerate(self.groups.get(g, [])):
                self.gone[o.name] = (o, self.steps[k] + int(self.r.uniform(0, 0.5) * self.fps), Vector(o.scale))

    def frame_vanish(self, f):
        self.live(f); self.hero_pose(f, 'shock' if f >= self.payoff else None)
        for name, (o, at, sc) in self.gone.items():
            if f < at: o.scale = sc; continue
            u = (f - at) / (0.25 * self.fps)
            k = 1 + 0.25 * math.sin(clamp(u) * math.pi) if u < 0.5 else max(0.0, 1.25 * (1 - (u - 0.5) * 2))
            o.scale = sc * max(k, 1e-4)
        return Vector((0, 0, 1.5)), 26


# ---------------------------------------------------------------- the camera
def aim(cam, frm, at, roll=0.0):
    cam.location = Vector(frm); d = Vector(at) - Vector(frm)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.rotation_euler.rotate_axis('Z', roll)


def shot_list(rule, r, n_steps):
    """The camera's plan: a shot for the hook, one per step (cut on the step's beat), one for the payoff."""
    pool = {'grow': ['low', 'hero', 'top', 'low', 'hero'], 'clone': ['street', 'hero', 'top', 'hero', 'street'], 'float': ['low', 'hero', 'top', 'hero'],
            'flood': ['street', 'hero', 'low', 'hero'], 'snow': ['street', 'hero', 'low', 'hero'], 'rain': ['low', 'hero', 'top', 'hero'],
            'stack': ['low', 'hero', 'low', 'hero'], 'vanish': ['hero', 'top', 'hero', 'top']}[rule]
    k = r.randint(0, 1)
    return ['hook'] + [pool[(k + j) % len(pool)] for j in range(n_steps)] + ['wide']


def framing(kind, f, start, end, focus, ext, fps, az0, adj=(0.0, 0.0)):
    """Where the camera stands for shot `kind` at frame f -> (from, at, lens, f-stop). u runs 0..1 through the shot and
    drives its move; adj = (extra elevation in radians, extra azimuth) found by clear() when the first choice is blocked."""
    t = (f - start) / fps; u = (f - start) / max(1, end - start)
    fx, fy, fz = focus; de, da = adj
    if kind in ('low', 'street'):                                       # from the ground (low: looking up at it), down a diagonal:
        # the square's corners open onto crossroads and the corner lots beyond them are left empty, so a camera up to
        # ~14 m out along a diagonal sees the square with nothing in the way
        diag = math.pi / 4 + round((az0 + da - math.pi / 4) / (math.pi / 2)) * math.pi / 2
        low = kind == 'low'
        az = diag + (0.05 + 0.04 * t if low else -0.12 + 0.07 * t)
        hd = min(13.5, (6 + ext * 0.8) if low else (7 + ext * 0.5)) - (0.8 * smooth(u) if not low else 0)
        z = (1.0 + min(5.0, ext * 0.12)) if low else (2.6 + min(8.0, ext * 0.3))
        frm = Vector((fx + math.sin(az) * hd, fy - math.cos(az) * hd, z))
        at = Vector((fx, fy, fz * (1.0 if low else 0.8)))
        return frm, at, (19 if low else 26), (4.0 if low else 2.4)
    if kind == 'hook':                                                  # the opening: close on the square, pushing in
        lens = 45; az = az0 + 0.08 * t; el = math.radians(44); d = 14 + ext * 2.6 - 3 * smooth(u)
    elif kind == 'hero':                                                # three-quarter view from above, a slow orbit and push
        lens = 45; az = az0 + 0.10 * t; el = math.radians(50); d = 24 + ext * 2.3 - 3 * smooth(u)
    elif kind == 'top':                                                 # nearly straight down, turning
        lens = 35; az = az0 + 0.16 * t; el = math.radians(70); d = 26 + ext * 2.2
    else:                                                               # payoff: pull back and rise from the hero framing
        lens = 40; az = az0 + 0.07 * t; el = math.radians(42 + 10 * smooth(u)); d = (30 + ext * 2.3) * (1 + 0.45 * smooth(u))
    az += da; el = min(math.radians(84), el + de)
    frm = Vector((fx + math.sin(az) * math.cos(el) * d, fy - math.cos(az) * math.cos(el) * d, fz + math.sin(el) * d))
    fstop = {'wide': 1.0, 'hero': 1.4, 'hook': 1.6, 'top': 1.4}[kind] * max(1.0, d / 60) ** 0.5
    return frm, Vector((fx, fy, fz)), lens, fstop


def blocked(frm, at, ext):
    """Whether something stands between the camera and what the shot is about (a hit well short of it)."""
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    for up in (0.0, 0.5):
        tgt = Vector(at) + Vector((0, 0, ext * up)); d = tgt - frm; L = d.length
        if L < 1e-3: continue
        hit, loc, _n, _i, _o, _m = sc.ray_cast(dg, frm, d.normalized(), distance=L)
        if hit and (loc - tgt).length > ext * 0.6 + 4: return True
    return False


def clear(kind, f, start, end, focus, ext, fps, az0):
    """The first framing, from a few nearby ones, that sees the subject at the start and the middle of the shot."""
    mid = (start + end) // 2
    tries = [(0.0, 0.0)] + ([(0.0, da) for da in (math.pi / 2, -math.pi / 2, math.pi)] if kind in ('low', 'street') else
                            [(math.radians(de), da) for de in (0, 10, 20, 32) for da in (0.0, 0.45, -0.45, 0.9, -0.9)][1:])
    for adj in tries:
        if not any(blocked(*framing(kind, g, start, end, focus, ext, fps, az0, adj)[:2], ext) for g in (f, mid)): return kind, adj
    return ('hero', (0.0, 0.0)) if kind in ('low', 'street') else (kind, (math.radians(38), 0.0))


def main():
    plan = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc, cam = setup(plan)
    r = random.Random(plan['seed'] + 7)
    plan['az0'] = az0 = r.uniform(-0.7, 0.7)
    st = Story(plan)
    shots = shot_list(plan['rule'], r, len(plan['steps']))
    cuts = [0] + list(plan['steps']) + [plan['payoff']]
    only = set(plan.get('only') or [])
    movers = [c['o'] for c in st.cars] + [c['sh'] for c in st.cars] + [q['p'].root for q in st.people]
    ext_s, chosen = None, {}
    for f in range(plan['n']):
        focus, ext = getattr(st, 'frame_' + plan['rule'])(f)
        ext_s = ext if ext_s is None else ext_s + (ext - ext_s) * 0.18          # the camera follows the size smoothly: a dolly, not a jump
        k = max(j for j, c in enumerate(cuts) if c <= f)
        start = cuts[k]; end = cuts[k + 1] if k + 1 < len(cuts) else plan['n']
        a = az0 + (0.0, 0.6, -0.6, 0.3, -0.3, 0.0)[k % 6]
        if k not in chosen:                                              # a new shot: make sure it sees its subject
            bpy.context.view_layer.update()
            chosen[k] = clear(shots[min(k, len(shots) - 1)], f, start, end, focus, ext_s, st.fps, a)
        kind, adj = chosen[k]
        frm, at, lens, fstop = framing(kind, f, start, end, focus, ext_s, st.fps, a, adj)
        sh = st.shake(f)
        if sh: frm = frm + Vector((math.sin(f * 7.3), math.cos(f * 6.1), math.sin(f * 5.2))) * sh
        cam.data.lens = lens; aim(cam, frm, at)
        cam.data.dof.focus_distance = (at - frm).length; cam.data.dof.aperture_fstop = fstop
        for o in movers:                                                 # a car or a walker passing right in front of the lens
            for c in [o] + list(o.children_recursive): c.hide_render = (o.matrix_world.translation - frm).length < 8.0
        if only and f not in only: continue
        if only: print('cam', f, kind, tuple(round(x, 1) for x in cam.location), round(ext_s, 1), flush=True)
        sc.render.filepath = os.path.join(out, '%05d.png' % f)
        bpy.ops.render.render(write_still=True)
        print('frame', f, flush=True)


if __name__ == '__main__':
    main()
