"""The picture for the `escalate` format (studio/escalate_video.py): one New York street in low-poly 3D, rendered by
Cycles, that reacts more and more to a number climbing on screen. A hero (or the band, set `band`) on the near side by
a speaker, a two-way avenue with a crosswalk, traffic and a yellow cab, shops with awnings and glass fronts, brick and
glass buildings from the CC0 Kenney commercial kit, autumn trees, lamp posts, traffic lights, hydrants, benches, and
pedestrians (kit.Sprout, dressed by gig.outfit) walking both sidewalks.

    python studio/planet/escalate.py PLAN.json OUTDIR

PLAN: {w, h, seed, samples, set: 'whatif'|'band', look: {...},
       stages: [{t0, t1, pieces: [...], shot, crowd: n}],      (seconds; a stage's pieces start at its t0 and stay)
       beats: [seconds], kicks: [seconds], frames: [{i, t, kick}]}
Pieces (what the street does; each is cumulative, once started it stays):
  nod      everyone near nods on the beat            dance   the people on the sidewalks stop and hop on the beat
  spin     they dance twice as fast and turn          ears    hands go up to their heads, they lean away
  still    everyone stops dead and looks round        crowd   people walk in and fill the plaza and the street (stage `crowd`)
  phones   phones go up, screens lit                  cash    banknotes fall from the sky and pile up round the hero
  windows  dusk: every window on the street lights up and pulses on the kick
  confetti confetti                                   stop    the traffic stops; people climb onto the car roofs
  alarm    parked cars jump on each kick, their lights flash
  shatter  the shop windows burst outwards into shards
  blown    people are thrown back from the speaker and land flat, trees lean, leaves fly
  shock    a glowing ring leaves the speaker on every beat, the camera shakes
Writes OUTDIR/f%05d.png (RGB)."""
import json, math, os, random, sys, time
import bpy
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import obj, empty, plain, noisy, bricks, Sprout, TAU
from scenes import face
import gig, concert, scenes
from gig import outfit, BAND
from concert import instrument
import bmesh


# bpy.ops slows down with every object already in the scene, and a street of dressed people is thousands of shapes: every
# primitive here is one mesh made once with bmesh and shared by every object of its kind (bpy.data, no operators)
_MESH = {}


def _prim(kind, kw):
    key = (kind, kw.get('seg', 24), kw.get('rings', 12), kw.get('verts', 16), kw.get('top', 0), kw.get('minor', 0.25))
    if key in _MESH: return _MESH[key]
    bm = bmesh.new()
    if kind == 'ball': bmesh.ops.create_uvsphere(bm, u_segments=key[1], v_segments=key[2], radius=1.0)
    elif kind == 'cone': bmesh.ops.create_cone(bm, cap_ends=True, segments=key[3], radius1=1.0, radius2=key[4], depth=1.0)
    elif kind == 'cyl': bmesh.ops.create_cone(bm, cap_ends=True, segments=key[3], radius1=1.0, radius2=1.0, depth=1.0)
    elif kind == 'torus':
        R, rr, M, N = 1.0, key[5], 24, 8
        vs = [[bm.verts.new(((R + rr * math.cos(b * TAU / N)) * math.cos(a * TAU / M), (R + rr * math.cos(b * TAU / N)) * math.sin(a * TAU / M), rr * math.sin(b * TAU / N))) for b in range(N)] for a in range(M)]
        for a in range(M):
            for b in range(N): bm.faces.new((vs[a][b], vs[(a + 1) % M][b], vs[(a + 1) % M][(b + 1) % N], vs[a][(b + 1) % N]))
    else: bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new(kind); bm.to_mesh(me); bm.free(); _MESH[key] = me; return me


def fast_obj(kind, mat, parent=None, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), smooth=True, **kw):
    """kit.obj without operators: the same shapes, sizes and modifiers."""
    me = _prim(kind, kw); sm = smooth and kind != 'box'
    key = (me.name, sm, mat.name if mat else None)
    if key not in _MESH:                                                       # one mesh per shape, shading and material
        m2 = me.copy(); m2.polygons.foreach_set('use_smooth', [sm] * len(m2.polygons))
        if mat is not None: m2.materials.append(mat)
        _MESH[key] = m2
    o = bpy.data.objects.new(kind, _MESH[key]); bpy.context.scene.collection.objects.link(o)
    if kind == 'box' and kw.get('bevel', 0.08):
        b = o.modifiers.new('b', 'BEVEL'); b.width = kw.get('bevel', 0.08); b.segments = 2
    o.parent = parent; o.location = loc; o.scale = scale; o.rotation_euler = rot
    return o


def fast_shell(mat, parent, lo, hi, loc, scale, seg=24, rings=12):
    key = ('shell', lo, hi, seg, rings, mat.name)
    if key not in _MESH:
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < lo - 1e-4 or v.co.z > hi + 1e-4], context='VERTS')
        me = bpy.data.meshes.new('shell'); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(mat); _MESH[key] = me
    o = bpy.data.objects.new('shell', _MESH[key]); bpy.context.scene.collection.objects.link(o); o.parent = parent; o.location = loc; o.scale = scale
    return o


for _m in (kit, gig, concert, scenes): _m.obj = fast_obj
gig.shell = fast_shell
obj = fast_obj; shell = fast_shell

KITS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'lowpoly', 'cache')
ROAD = 5.0          # the avenue is y -5..5
WALK = 9.0          # the sidewalks run to |y| 9, where the buildings start
CURB = 0.15
HERO = Vector((0.0, -6.9, CURB))      # the hero's bench (or the band's riser) on the near sidewalk, facing the street's far side
SPEAKER = Vector((1.25, -6.7, CURB))
AUTUMN = [(0.93, 0.48, 0.12), (0.86, 0.30, 0.10), (0.96, 0.70, 0.18), (0.70, 0.22, 0.10), (0.55, 0.62, 0.20)]
TEE = [(0.85, 0.18, 0.2), (0.14, 0.32, 0.8), (0.95, 0.74, 0.18), (0.16, 0.55, 0.38), (0.92, 0.92, 0.9), (0.06, 0.06, 0.08), (0.5, 0.3, 0.75)]
SKIN = [(0.98, 0.78, 0.62), (0.86, 0.62, 0.46), (0.66, 0.44, 0.30), (0.45, 0.30, 0.20), (0.96, 0.84, 0.70), (0.78, 0.55, 0.40)]


def ease(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


# ------------------------------------------------------------------ the kit's models, imported once, then copied
LIB = {}


def kitpath(k, m): return os.path.join(KITS, k, 'Models', 'GLB format', m + '.glb')


def load(path):
    if path in LIB: return LIB[path]
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in list(o.users_collection): c.objects.unlink(o)
        if o.animation_data: o.animation_data_clear()
    LIB[path] = [o for o in new if o.parent is None]; return LIB[path]


def place(k, m, loc, rot=0.0, scale=1.0):
    p = kitpath(k, m)
    if not os.path.exists(p): return None
    root = empty(None, loc); root.rotation_mode = 'XYZ'; root.rotation_euler = (0, 0, rot); root.scale = (scale,) * 3
    def dup(o, parent):
        c = o.copy(); bpy.context.scene.collection.objects.link(c); c.parent = parent
        for ch in o.children: dup(ch, c)
    for o in load(p): dup(o, root)
    return root


GLOWS = []          # every window-glow strength socket, set per frame


def kit_windows():
    """The kit's own windows (its pale blue cells of colormap.png) glow when the `windows` piece is on: one emission
    added to each kit material, masked to blue-white texels."""
    for m in bpy.data.materials:
        if not m.use_nodes or m.get('glow_done'): continue
        nt = m.node_tree; tex = [n for n in nt.nodes if n.type == 'TEX_IMAGE']; bs = nt.nodes.get('Principled BSDF')
        if not tex or bs is None: continue
        m['glow_done'] = 1; sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex[0].outputs['Color'], sep.inputs[0])
        d = nt.nodes.new('ShaderNodeMath'); d.operation = 'SUBTRACT'; nt.links.new(sep.outputs[2], d.inputs[0]); nt.links.new(sep.outputs[0], d.inputs[1])
        g = nt.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = 0.3; nt.links.new(d.outputs[0], g.inputs[0])
        b = nt.nodes.new('ShaderNodeMath'); b.operation = 'GREATER_THAN'; b.inputs[1].default_value = 0.5; nt.links.new(sep.outputs[2], b.inputs[0])
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; nt.links.new(g.outputs[0], mm.inputs[0]); nt.links.new(b.outputs[0], mm.inputs[1])
        k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = 0.0; nt.links.new(mm.outputs[0], k.inputs[0])
        nt.links.new(k.outputs[0], bs.inputs['Emission Strength']); bs.inputs['Emission Color'].default_value = (1.0, 0.78, 0.45, 1)
        GLOWS.append(k.inputs[1])
        # each building its own facade colour: the kit's greys tinted towards brick, sandstone, cream or sage by the
        # object's random number, everywhere but the windows
        oi = nt.nodes.new('ShaderNodeObjectInfo'); pal = kit.ramp(nt, [(0.0, (0.40, 0.08, 0.05)), (0.2, (0.64, 0.35, 0.16)), (0.4, (0.83, 0.72, 0.51)), (0.6, (0.30, 0.40, 0.22)), (0.8, (0.26, 0.08, 0.045))])
        nt.links.new(oi.outputs['Random'], pal.inputs['Fac']); pal.color_ramp.interpolation = 'CONSTANT'
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
        inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(mm.outputs[0], inv.inputs[1])
        fac = nt.nodes.new('ShaderNodeMath'); fac.operation = 'MULTIPLY'; fac.inputs[1].default_value = 0.9; nt.links.new(inv.outputs[0], fac.inputs[0])
        nt.links.new(fac.outputs[0], mul.inputs['Factor']); nt.links.new(tex[0].outputs['Color'], mul.inputs[6]); nt.links.new(pal.outputs['Color'], mul.inputs[7])
        bri = nt.nodes.new('ShaderNodeBrightContrast'); bri.inputs['Bright'].default_value = 0.0; bri.inputs['Contrast'].default_value = 0.05
        nt.links.new(mul.outputs[2], bri.inputs['Color']); nt.links.new(bri.outputs['Color'], bs.inputs['Base Color'])


# ------------------------------------------------------------------ props made here
def lamp_post(x, y, face_y):
    e = empty(None, (x, y, CURB)); metal = plain((0.10, 0.12, 0.12), rough=0.45, spec=0.5)
    obj('cyl', metal, e, loc=(0, 0, 2.3), scale=(0.07, 0.07, 4.6), verts=10)
    obj('cyl', metal, e, loc=(0, 0, 0.15), scale=(0.15, 0.15, 0.3), verts=10)
    obj('box', metal, e, loc=(0, face_y * 0.55, 4.6), scale=(0.08, 1.1, 0.08), bevel=0.0)
    obj('cone', metal, e, loc=(0, face_y * 1.05, 4.5), scale=(0.28, 0.28, 0.22), verts=12, top=0.3)
    bulb = obj('ball', plain((1.0, 0.86, 0.6), emit=0.0, key=('bulb', x, y)), e, loc=(0, face_y * 1.05, 4.38), scale=(0.13,) * 3, seg=10, rings=5)
    return bulb


def hydrant(x, y):
    red = plain((0.75, 0.08, 0.06), rough=0.4)
    e = empty(None, (x, y, CURB)); obj('cyl', red, e, loc=(0, 0, 0.3), scale=(0.13, 0.13, 0.6), verts=10); obj('ball', red, e, loc=(0, 0, 0.6), scale=(0.14, 0.14, 0.1), seg=10, rings=5)
    obj('cyl', red, e, loc=(0, 0, 0.42), scale=(0.06, 0.06, 0.4), rot=(0, math.pi / 2, 0), verts=8)


def tree(x, y, r):
    e = empty(None, (x, y, CURB)); bark = plain((0.28, 0.19, 0.12), rough=0.9)
    obj('box', plain((0.22, 0.16, 0.10), rough=1.0), e, loc=(0, 0, 0.02), scale=(1.1, 1.1, 0.06), bevel=0.0)
    obj('cyl', bark, e, loc=(0, 0, 1.3), scale=(0.11, 0.11, 2.6), verts=8)
    crown = empty(e, (0, 0, 2.5)); crown.rotation_mode = 'XYZ'; leaves = []
    for k in range(r.randrange(5, 8)):
        col = r.choice(AUTUMN); m = noisy([(0.35, tuple(c * 0.7 for c in col)), (0.7, col)], scale=6, bump=0.5, rough=0.8, key=('leaf', col))
        a = r.uniform(0, TAU); d = r.uniform(0.2, 0.75)
        leaves.append(obj('ball', m, crown, loc=(d * math.cos(a), d * math.sin(a), r.uniform(0.2, 1.5)), scale=(r.uniform(0.7, 1.1),) * 3, seg=8, rings=5, smooth=False))
    return crown


def hoodie(c, col):
    """The hero's clothes: a hoodie with its hood down round the neck, a beanie, a white cord."""
    s = c.s; sq = c.sq; cloth = plain(col, rough=0.85); dark = plain(tuple(v * 0.55 for v in col), rough=0.85)
    body = (0, 0, s * 1.20)
    shell(cloth, sq, -0.72, 0.02, body, (s * 0.95, s * 0.96, s * 1.29))
    obj('torus', cloth, sq, loc=(0, -s * 0.22, s * 1.22), scale=(s * 0.86, s * 0.8, s * 0.8), rot=(-0.35, 0, 0), minor=0.24)          # the hood, down round the neck
    for sx in (-1, 1): obj('cyl', plain((0.95, 0.95, 0.95), rough=0.6), sq, loc=(sx * s * 0.18, s * 0.93, s * 1.0), scale=(s * 0.025, s * 0.025, s * 0.32), verts=6)   # the cords
    beanie = plain((0.12, 0.13, 0.16), rough=0.9)
    shell(beanie, sq, 0.58, 1.0, body, (s * 0.96, s * 0.9, s * 1.31))
    obj('torus', beanie, sq, loc=(0, 0, s * 1.94), scale=(s * 0.76, s * 0.71, s * 0.76), minor=0.14)
    for h in c.hands: h.material_slots[0].link = 'OBJECT'; h.material_slots[0].material = cloth


def bench(x, y, rot):
    e = empty(None, (x, y, CURB)); e.rotation_mode = 'XYZ'; e.rotation_euler = (0, 0, rot)
    wood = kit.planks((0.55, 0.33, 0.16), (0.48, 0.28, 0.13), scale=3); metal = plain((0.08, 0.09, 0.09), rough=0.4)
    seat = obj('box', wood, e, loc=(0, 0, 0.45), scale=(1.7, 0.5, 0.07), bevel=0.02)
    back = obj('box', wood, e, loc=(0, -0.24, 0.8), scale=(1.7, 0.06, 0.4), bevel=0.02)
    legs = [obj('box', metal, e, loc=(sx * 0.75, 0, 0.22), scale=(0.07, 0.5, 0.44), bevel=0.0) for sx in (-1, 1)]
    return e, [seat, back] + legs


def speaker(loc, scale):
    """A PA cabinet: a box, a big cone and a tweeter; the cones pump on the kick."""
    e = empty(None, loc); e.rotation_mode = 'XYZ'; e.scale = (scale,) * 3
    cab = plain((0.05, 0.05, 0.06), rough=0.55); grey = plain((0.18, 0.18, 0.2), rough=0.35); rim = plain((0.6, 0.6, 0.62), rough=0.3, spec=0.8)
    obj('box', cab, e, loc=(0, 0, 0.55), scale=(0.62, 0.5, 1.1), bevel=0.04)
    cones = []
    for z, rad in ((0.36, 0.24), (0.84, 0.1)):
        obj('torus', rim, e, loc=(0, -0.255, z), scale=(rad, rad, rad), rot=(math.pi / 2, 0, 0), minor=0.08)
        c = obj('cone', grey, e, loc=(0, -0.24, z), scale=(rad * 0.95, rad * 0.95, 0.06), rot=(-math.pi / 2, 0, 0), verts=20, top=0.25); cones.append(c)
    led = obj('ball', plain((0.3, 1.0, 0.5), emit=4.0), e, loc=(0.22, -0.26, 1.02), scale=(0.025,) * 3, seg=6, rings=3)
    return e, cones


def storefront(x, y, width, face_y, r, name_col):
    """A shop's ground floor in front of a kit building: glass (which can burst), an awning, a sign."""
    e = empty(None, (x, y, 0)); glass = plain((0.55, 0.7, 0.8), rough=0.05, spec=0.9, key=('glass', x, y))
    gb = glass.node_tree.nodes['Principled BSDF']
    if 'Transmission Weight' in gb.inputs: gb.inputs['Transmission Weight'].default_value = 0.0
    frame = plain((0.12, 0.12, 0.13), rough=0.4)
    panes = []
    n = max(2, int(width / 1.6))
    for k in range(n):
        px = -width / 2 + (k + 0.5) * width / n
        panes.append(obj('box', glass, e, loc=(px, face_y * 0.02, 1.35), scale=(width / n - 0.12, 0.05, 2.1), bevel=0.0))
        obj('box', frame, e, loc=(px - width / n / 2, face_y * 0.03, 1.35), scale=(0.08, 0.1, 2.2), bevel=0.0)
    interior = plain((0.95, 0.82, 0.55), emit=0.35, key=('shoplight', x, y))
    obj('box', interior, e, loc=(0, -face_y * 0.5, 1.4), scale=(width - 0.2, 0.1, 2.4), bevel=0.0)
    awn = plain(name_col, rough=0.7)
    a = obj('box', awn, e, loc=(0, face_y * 0.65, 2.85), scale=(width + 0.2, 1.3, 0.08), rot=(face_y * 0.32, 0, 0), bevel=0.02)
    obj('box', plain((0.96, 0.94, 0.88), rough=0.7), e, loc=(0, face_y * 0.05, 3.35), scale=(width * 0.7, 0.08, 0.55), bevel=0.02)
    obj('box', plain(tuple(c * 0.4 for c in name_col), rough=0.7), e, loc=(0, face_y * 0.1, 3.35), scale=(width * 0.5, 0.04, 0.18), bevel=0.0)
    return panes


class Shards:
    """Broken glass: small triangles that fly out from where a pane was, fall and lie on the sidewalk."""

    def __init__(self, panes, face_y, r):
        self.items = []; m = plain((0.75, 0.88, 0.95), rough=0.05, spec=1.0, key=('shard',))
        for p in panes:
            c = p.matrix_world.translation.copy(); w = p.scale.x
            for k in range(7):
                o = obj('cone', m, None, loc=(0, 0, -50), scale=(r.uniform(0.1, 0.25),) * 2 + (0.02,), verts=3, smooth=False)
                start = c + Vector((r.uniform(-w / 2, w / 2), 0, r.uniform(-0.9, 0.9)))
                vel = Vector((r.uniform(-1.5, 1.5), face_y * r.uniform(3.0, 7.0), r.uniform(0.5, 3.0)))
                self.items.append((o, p, start, vel, Vector((r.uniform(-9, 9), r.uniform(-9, 9), r.uniform(-9, 9)))))

    def pose(self, t):
        for o, p, start, vel, spin in self.items:
            if t < 0: o.location = (0, 0, -50); p.hide_render = False; continue
            p.hide_render = True
            tt = t; z = start.z + vel.z * tt - 4.9 * tt * tt
            land = CURB + 0.02
            if z <= land:                                                       # on the ground: where it landed, still
                tl = (vel.z + math.sqrt(vel.z ** 2 + 19.6 * (start.z - land))) / 9.8; tt = tl; z = land
                o.rotation_euler = (math.pi / 2, 0, spin.z)
            else: o.rotation_euler = tuple(s * tt for s in spin)
            o.location = (start.x + vel.x * tt, start.y + vel.y * tt, z)


class Walker:
    """A pedestrian: walks along a sidewalk, and does what the pieces say."""

    def __init__(self, r, y, x, speed, k, big=0.0):
        s = r.uniform(0.5, 0.6) + big; col = r.choice(SKIN)
        self.c = Sprout(col, s, None, r.randrange(99999)); outfit(self.c, random.Random(r.randrange(99999)))
        self.c.root.rotation_mode = 'XYZ'; self.y = y; self.x0 = x; self.v = speed; self.ph = r.random(); self.k = k
        self.lag = r.uniform(0, 0.08); self.jump = r.uniform(0.8, 1.2)

    def where(self, t):
        x = self.x0 + self.v * t
        span = 70.0; x = (x + span / 2) % span - span / 2
        return x


class Car:
    def __init__(self, model, lane_y, x, v, r):
        self.root = place('cars', model, (x, lane_y, 0.0), rot=(-math.pi / 2 if v > 0 else math.pi / 2), scale=1.45)
        self.y = lane_y; self.x0 = x; self.v = v; self.lights = []
        tail = plain((1.0, 0.1, 0.05), emit=0.0, key=('tail', x, lane_y)); head = plain((1.0, 0.95, 0.8), emit=0.0, key=('head', x, lane_y))
        if self.root:
            for sx in (-1, 1):
                self.lights.append(obj('box', tail, self.root, loc=(sx * 0.5, -1.36, 0.55), scale=(0.18, 0.02, 0.08), bevel=0.0))
                self.lights.append(obj('box', head, self.root, loc=(sx * 0.5, 1.36, 0.55), scale=(0.18, 0.02, 0.08), bevel=0.0))
        self.mats = (tail, head)

    def x_at(self, t, stop=None):
        """Along the avenue; with `stop` (the time traffic stopped) it slows to a halt over two seconds."""
        if stop is None or t < stop: d = self.v * t
        else: d = self.v * stop + self.v * min(t - stop, 2.0) * (1 - min(t - stop, 2.0) / 4)
        x = self.x0 + d; span = 120.0
        return (x + span / 2) % span - span / 2


def plaza(r):
    """The near side's plaza, behind where the cameras stand: planters with trees, a food cart under an umbrella, a
    kiosk, a bike rack, pigeons; kept to the sides so no shot of the hero looks through them."""
    stone = plain((0.62, 0.6, 0.56), rough=0.85); soil = plain((0.25, 0.18, 0.12), rough=1.0)
    for x, y in ((-8.0, -11.0), (8.5, -11.5), (-9.5, -16.0), (9.0, -17.0)):
        obj('box', stone, None, loc=(x, y, CURB + 0.35), scale=(2.2, 2.2, 0.7), bevel=0.06); obj('box', soil, None, loc=(x, y, CURB + 0.71), scale=(2.0, 2.0, 0.04), bevel=0.0)
        tree(x, y, r).parent.location.z = CURB + 0.7
    cart = empty(None, (-5.4, -12.8, CURB)); cart.rotation_mode = 'XYZ'; cart.rotation_euler = (0, 0, 0.4)
    obj('box', plain((0.82, 0.84, 0.86), rough=0.3, spec=0.7), cart, loc=(0, 0, 0.75), scale=(1.9, 1.0, 1.0), bevel=0.05)
    obj('box', plain((0.8, 0.15, 0.1), rough=0.6), cart, loc=(0, 0, 1.28), scale=(1.95, 1.05, 0.08), bevel=0.02)
    for sx in (-1, 1): obj('cyl', plain((0.1, 0.1, 0.1), rough=0.6), cart, loc=(sx * 0.7, 0.52, 0.22), scale=(0.22, 0.22, 0.08), rot=(math.pi / 2, 0, 0), verts=14)
    obj('cyl', plain((0.5, 0.5, 0.5), rough=0.4), cart, loc=(0, 0, 2.0), scale=(0.03, 0.03, 1.5), verts=6)
    for k in range(8):                                                          # the umbrella, in stripes
        a0 = k * TAU / 8; col = (0.95, 0.75, 0.1) if k % 2 else (0.15, 0.4, 0.85)
        obj('cone', plain(col, rough=0.6), cart, loc=(0.45 * math.cos(a0 + 0.39), 0.45 * math.sin(a0 + 0.39), 2.55), scale=(0.75, 0.75, 0.32), rot=(0, 0, a0), verts=3, smooth=False)
    kiosk = empty(None, (6.8, -14.5, CURB)); kiosk.rotation_mode = 'XYZ'; kiosk.rotation_euler = (0, 0, -0.3)
    obj('box', plain((0.12, 0.35, 0.22), rough=0.6), kiosk, loc=(0, 0, 1.2), scale=(2.4, 1.6, 2.4), bevel=0.05)
    obj('box', plain((0.95, 0.9, 0.7), emit=0.4, key=('kiosk',)), kiosk, loc=(0, 0.81, 1.3), scale=(2.0, 0.04, 1.0), bevel=0.0)
    obj('box', plain((0.12, 0.35, 0.22), rough=0.6), kiosk, loc=(0, 0.3, 2.5), scale=(2.8, 2.4, 0.15), bevel=0.03)
    for k in range(14):                                                         # magazines on the counter
        obj('box', plain(r.choice(TEE), rough=0.6), kiosk, loc=(-0.9 + k * 0.14, 0.86, 1.05 + 0.25 * (k % 2)), scale=(0.12, 0.02, 0.18), bevel=0.0)
    rack = plain((0.15, 0.15, 0.16), rough=0.4, spec=0.6)
    for k in range(5): obj('torus', rack, None, loc=(-7.4 + 0.5 * k, -8.6, CURB + 0.45), scale=(0.35, 0.35, 0.35), rot=(math.pi / 2, 0, 0), minor=0.08)
    grey = plain((0.28, 0.29, 0.33), rough=0.7)
    for k in range(5):                                                          # pigeons, off to the sides
        e = empty(None, (r.choice((-1, 1)) * r.uniform(3.5, 7), r.uniform(-15, -10), CURB)); e.rotation_mode = 'XYZ'; e.rotation_euler = (0, 0, r.uniform(0, TAU))
        obj('ball', grey, e, loc=(0, 0, 0.13), scale=(0.1, 0.16, 0.1), seg=10, rings=6); obj('ball', grey, e, loc=(0, 0.13, 0.24), scale=(0.065,) * 3, seg=8, rings=5)


def build(plan):
    r = random.Random(plan['seed']); look = plan.get('look', {})
    sc = bpy.context.scene
    asphalt = noisy([(0.3, (0.16, 0.16, 0.17)), (0.7, (0.24, 0.24, 0.25))], scale=40, bump=0.15, rough=0.85, key=('asphalt',))
    walk = bricks((0.62, 0.6, 0.57), (0.56, 0.54, 0.52), (0.44, 0.43, 0.42), scale=0.35, rough=0.8, bump=0.25, coords='Object')
    paint = plain((0.94, 0.92, 0.86), rough=0.6); yellow = plain((0.95, 0.75, 0.1), rough=0.6); curb = plain((0.55, 0.54, 0.52), rough=0.8)
    obj('box', asphalt, None, loc=(0, 0, -0.05), scale=(240, 2 * ROAD, 0.1), bevel=0.0)
    for sy in (-1, 1):
        obj('box', walk, None, loc=(0, sy * (ROAD + WALK) / 2, CURB / 2 - 0.05), scale=(240, WALK - ROAD, CURB + 0.1), bevel=0.0)
        obj('box', curb, None, loc=(0, sy * (ROAD + 0.08), CURB / 2 - 0.02), scale=(240, 0.18, CURB + 0.06), bevel=0.0)
        for k in range(-30, 30):                                                 # lane lines
            obj('box', paint, None, loc=(k * 6.0, sy * 2.5, 0.006), scale=(3.0, 0.14, 0.01), bevel=0.0)
    for sy in (-1, 1): obj('box', yellow, None, loc=(0, sy * 0.12, 0.006), scale=(240, 0.1, 0.01), bevel=0.0)
    for ix in (-26.0, 26.0):                                                    # two cross streets, with crosswalks
        obj('box', asphalt, None, loc=(ix, 0, -0.04), scale=(10, 80, 0.1), bevel=0.0)
        for k in range(12): obj('box', paint, None, loc=(ix - 7.0, -4.4 + k * 0.8, 0.008), scale=(2.6, 0.45, 0.01), bevel=0.0)
    obj('box', noisy([(0.3, (0.24, 0.36, 0.16)), (0.7, (0.34, 0.48, 0.2))], scale=6, bump=0.3, key=('grass',)), None, loc=(0, -17, CURB - 0.02), scale=(22, 16, 0.1), bevel=0.0)    # a plaza lawn behind the near sidewalk
    obj('box', walk, None, loc=(0, -11.5, CURB), scale=(22, 5, 0.06), bevel=0.0)

    # buildings: the kit's commercial blocks along the far side and the near side (none behind the plaza), skyscrapers further back
    names = ['building-%s' % c for c in 'abcdefghijklmn']; panes_far = []; shopcols = [(0.12, 0.42, 0.26), (0.62, 0.12, 0.12), (0.1, 0.2, 0.45), (0.85, 0.5, 0.1), (0.35, 0.18, 0.4)]
    x = -60.0
    while x < 60:
        w = 9.0 + r.uniform(-0.3, 0.6)
        if abs(x - 26) > 6 and abs(x + 26) > 6:
            place('commercial', r.choice(names), (x, WALK + 4.6, 0.0), rot=math.pi, scale=10 + r.uniform(-0.4, 2.5))
            if abs(x) < 34 and r.random() < 0.75: panes_far += storefront(x, WALK + 0.05, w - 1.2, -1, r, r.choice(shopcols))
        x += w
    x = -60.0; near_panes = []
    while x < 60:
        w = 9.0 + r.uniform(-0.3, 0.6)
        if abs(x) > 17 and abs(x - 26) > 6 and abs(x + 26) > 6:              # none behind the plaza, where the cameras stand
            place('commercial', r.choice(names), (x, -WALK - 4.6, 0.0), rot=0.0, scale=10 + r.uniform(-0.4, 2.0))
            if abs(x) < 34: near_panes += storefront(x, -WALK - 0.05, w - 1.2, 1, r, r.choice(shopcols))
        x += w
    for k in range(9):                                                          # the skyline behind
        place('commercial', 'building-skyscraper-%s' % 'abcde'[k % 5], (-56 + 14 * k + r.uniform(-3, 3), WALK + 22 + r.uniform(0, 10), 0), rot=math.pi, scale=13 + r.uniform(0, 5))
    for k in range(5): place('commercial', 'building-skyscraper-%s' % 'abcde'[(k + 2) % 5], (-30 + 15 * k, -WALK - 26, 0), rot=0, scale=13 + r.uniform(0, 4))
    kit_windows()

    # street furniture
    bulbs = []; crowns = []
    for x in range(-48, 49, 12):
        for sy in (-1, 1):
            if abs(x - 26) < 4 or abs(x + 26) < 4: continue
            bulbs.append(lamp_post(x + (6 if sy > 0 else 6.5), sy * (ROAD + 0.6), -sy))
            tx = x + (3 if sy > 0 else -3) + r.uniform(-0.5, 0.5)
            if sy < 0 and abs(tx - HERO.x) < 5.5: continue                    # nothing over the hero's bench: the top shot looks straight down on it
            crowns.append((tree(tx, sy * (ROAD + 1.3), r), Vector((tx, sy * (ROAD + 1.3), 0))))
    for ix in (-26.0, 26.0):
        for sy in (-1, 1): place('roads', 'traffic-light', (ix - 5.4 * sy, sy * (ROAD + 0.5), CURB), rot=(0 if sy < 0 else math.pi), scale=8.5)
    hydrant(-4.2, -ROAD - 0.6); hydrant(9.0, ROAD + 0.6)
    for x in (-7.5, 6.0, 18.0): bench(x, ROAD + 2.6, math.pi)
    plaza(r)
    trash = plain((0.15, 0.3, 0.2), rough=0.6)
    for x in (-9.5, 12.0): obj('cyl', trash, None, loc=(x, ROAD + 0.9, CURB + 0.45), scale=(0.32, 0.32, 0.9), verts=12)

    # traffic: a cab first, then sedans, vans, a bus-sized truck, two lanes each way; parked cars by the curb
    models = ['taxi', 'sedan', 'taxi', 'suv', 'van', 'taxi', 'sedan', 'hatchback-sports', 'delivery', 'taxi', 'police', 'suv-luxury']
    cars = []
    lanes = (-3.75, -1.25, 1.25, 3.75)
    for k in range(16):                                                         # four a lane, a lane at one speed: no car runs into another
        lane = lanes[k % 4]; v = (7.0 if lane < 0 else -7.0) * (1.0 + 0.12 * (k % 4))
        cars.append(Car(models[k % len(models)], lane, -60 + (k // 4) * 30 + (k % 4) * 7 + r.uniform(-3, 3), v, r))
    parked = [Car(m, -ROAD + 1.15, x, 0.0, r) for m, x in (('taxi', 5.2), ('sedan', -11.0), ('van', 12.5))]
    parked += [Car(m, ROAD - 1.15, x, 0.0, r) for m, x in (('suv', -3.5), ('taxi', 7.5), ('sedan', -16.0))]
    return dict(bulbs=bulbs, crowns=crowns, cars=cars, parked=parked, panes=(panes_far, near_panes))


def main():
    plan = json.load(open(sys.argv[1])); out = sys.argv[2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    cy = sc.cycles; cy.device = 'CPU'; cy.samples = plan.get('samples', 8); cy.use_adaptive_sampling = False; cy.use_denoising = True
    cy.max_bounces = 3; cy.diffuse_bounces = 2; cy.glossy_bounces = 1; cy.transmission_bounces = 1; cy.transparent_max_bounces = 4
    cy.caustics_reflective = False; cy.caustics_refractive = False
    if hasattr(cy, 'denoiser'): cy.denoiser = 'OPENIMAGEDENOISE'
    sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y = plan['w'], plan['h']; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0.25
    # a sky that is a gradient by height, with the sun
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    sky = kit.ramp(nt, [(0.0, (0.95, 0.80, 0.62)), (0.25, (0.55, 0.72, 0.95)), (0.7, (0.25, 0.45, 0.85))]); nt.links.new(sep.outputs['Z'], sky.inputs['Fac'])
    nt.links.new(sky.outputs['Color'], bg.inputs[0]); bg.inputs[1].default_value = 0.8
    skyel = sky.color_ramp.elements
    sd = bpy.data.lights.new('sun', 'SUN'); sd.energy = 3.6; sd.angle = math.radians(3.0); sd.color = (1.0, 0.9, 0.78)
    so = bpy.data.objects.new('sun', sd); sc.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(-125))

    tb_ = time.time(); S = build(plan); r = random.Random(plan["seed"] + 1); print("built street", round(time.time() - tb_, 1), flush=True)
    cy.use_light_tree = False; cy.diffuse_bounces = 1; cy.max_bounces = 2
    band = plan.get('set') == 'band'
    # the hero (or the band) by the speaker
    cast = []
    spk, cones = speaker(SPEAKER + Vector((0.4 if band else 0, 0, 0)), 1.0 if not band else 1.25)
    spk.rotation_euler = (0, 0, math.radians(-15))
    if band:
        riser = obj('box', plain((0.08, 0.08, 0.09), rough=0.5), None, loc=(HERO.x - 0.4, HERO.y - 0.4, CURB + 0.15), scale=(4.6, 2.2, 0.3), bevel=0.03)
        for k, (stem, dx) in enumerate((('Bass', -1.6), ('Drums', -0.4), ('Vocals', 0.8))):
            e = empty(None, (HERO.x + dx, HERO.y - 0.4 + (0.5 if stem == 'Drums' else 0), CURB + 0.3)); c = Sprout(BAND[k], 0.6, e, 40 + k); face(c.root, (0, 1))
            instrument(stem, e, 0.6, BAND[k]); outfit(c, random.Random(plan['seed'] + 70 + k), {'Bass': ['beanie', 'scarf'], 'Drums': ['phones', 'tee'], 'Vocals': ['bucket', 'tee']}[stem])
            e.rotation_mode = 'XYZ'; e.rotation_euler = (0, 0, math.pi)        # they face the street, like the hero
            cast.append(c)
    else:
        b, _parts = bench(HERO.x, HERO.y, math.pi); look = plan.get('look', {})
        c = Sprout(SKIN[1], 0.6, None, plan['seed'] + 3); hoodie(c, look.get('hoodie', (0.78, 0.1, 0.08)))
        c.root.location = HERO + Vector((0, -0.08, 0.36)); face(c.root, (0, -1)); cast.append(c)
    # pedestrians: both sidewalks, both ways
    walkers = []
    for k in range(34):
        side = 1 if k % 3 else -1                                                # the near side's walk behind the hero's bench, so no one crosses a shot of them
        y = r.uniform(ROAD + 1.6, WALK - 0.6) if side > 0 else -r.uniform(ROAD + 0.75, ROAD + 1.0)
        walkers.append(Walker(r, y, r.uniform(-35, 35), r.choice((-1, 1)) * r.uniform(0.9, 1.4), k))
    # the crowd that comes (piece `crowd`): placed where it will stand, shown one by one
    crowd = []; want = max([s.get('crowd', 0) for s in plan['stages']] + [0])
    if want:
        spots = []
        for j in range(400):
            a = r.uniform(0, TAU); d = 2.2 + 13 * math.sqrt(r.random())
            p = Vector((HERO.x + d * math.cos(a) * 1.6, HERO.y + 0.5 + d * math.sin(a) * 0.8, CURB))
            if abs(p.y) > WALK + 3 or (p - HERO).length < 2.2: continue
            if band and p.y < HERO.y + 1.0 and abs(p.x - HERO.x) < 3.2: continue
            if p.y < HERO.y - 0.3 and abs(p.x - HERO.x) < 1.6 + 0.75 * (HERO.y - p.y): continue      # the cameras' side of the hero stays open
            spots.append(p)
        spots.sort(key=lambda p: (p - HERO).length)
        for k, p in enumerate(spots[:min(want, 140)]):
            c = Sprout(r.choice(SKIN), r.uniform(0.5, 0.6), None, r.randrange(99999)); outfit(c, random.Random(r.randrange(99999)))
            c.root.rotation_mode = 'XYZ'; c.root.location = (0, 0, -60); crowd.append((c, p, k, r.random()))
    cash = []
    if any('cash' in s['pieces'] for s in plan['stages']):
        green = plain((0.62, 0.85, 0.5), rough=0.6, emit=0.25, key=('bill',)); green2 = plain((0.5, 0.75, 0.42), rough=0.6, emit=0.25, key=('bill2',))
        for k in range(160):
            o = obj('box', green if k % 2 else green2, None, loc=(0, 0, -60), scale=(0.5, 0.24, 0.006), bevel=0.0)
            cash.append((o, Vector((HERO.x + r.uniform(-8, 8), HERO.y + r.uniform(-5, 10), 0)), r.uniform(0, 1.6), r.uniform(0.8, 1.4), r.random() * 6))
    conf = []
    if any('confetti' in s['pieces'] for s in plan['stages']):
        neon = [(1.0, 0.25, 0.55), (0.25, 0.9, 1.0), (0.7, 1.0, 0.3), (1.0, 0.8, 0.2), (0.7, 0.45, 1.0)]
        for k in range(120):
            o = obj('box', plain(r.choice(neon), rough=0.4, emit=0.3), None, loc=(0, 0, -60), scale=(0.09, 0.14, 0.004), bevel=0.0)
            conf.append((o, Vector((HERO.x + r.uniform(-7, 7), HERO.y + r.uniform(-3, 9), 0)), r.uniform(0, 2.5), r.uniform(0.7, 1.3), r.random() * 6))
    leaves = []
    if any('blown' in s['pieces'] for s in plan['stages']):
        for k in range(90):
            o = obj('box', plain(r.choice(AUTUMN), rough=0.7), None, loc=(0, 0, -60), scale=(0.16, 0.12, 0.01), bevel=0.0)
            crown, base = r.choice(S['crowns']); leaves.append((o, base + Vector((r.uniform(-1, 1), r.uniform(-1, 1), 3.2 + r.uniform(0, 1.2))), r.uniform(0, 1.0), r.random() * 6))
    ring = None
    if any('shock' in s['pieces'] for s in plan['stages']):
        rm = bpy.data.materials.new('ring'); rm.use_nodes = True; rnt = rm.node_tree; rnt.nodes.clear()
        o_ = rnt.nodes.new('ShaderNodeOutputMaterial'); ad = rnt.nodes.new('ShaderNodeAddShader'); tr = rnt.nodes.new('ShaderNodeBsdfTransparent'); em = rnt.nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = (1.0, 0.85, 0.6, 1); rnt.links.new(tr.outputs[0], ad.inputs[0]); rnt.links.new(em.outputs[0], ad.inputs[1]); rnt.links.new(ad.outputs[0], o_.inputs['Surface'])
        ring = (obj('torus', rm, None, loc=(0, 0, -60), minor=0.06), em)
    shards = [Shards(S['panes'][0], -1, r), Shards(S['panes'][1], 1, r)] if any('shatter' in s['pieces'] for s in plan['stages']) else []
    phones = []
    if any('phones' in s['pieces'] for s in plan['stages']):
        scr = plain((0.75, 0.85, 1.0), emit=2.5, key=('screen',)); body = plain((0.05, 0.05, 0.06), rough=0.3)
        for wk in walkers + [type('X', (), {'c': c})() for c, *_ in crowd]:
            h = wk.c.hands[1]; ph = obj('box', body, h, loc=(0, 0, 1.6), scale=(1.1, 0.25, 2.0), bevel=0.0); obj('box', scr, ph, loc=(0, -0.6, 0), scale=(0.85, 0.2, 0.85), bevel=0.0)
            ph.hide_render = True; phones.append(ph)

    for m in bpy.data.materials:                                                # only the lamps are sampled as lights: the rest just glow
        if m.use_nodes: m.cycles.emission_sampling = 'NONE'
    print("built all", len(bpy.data.objects), flush=True)
    cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'
    cd.dof.use_dof = True; cd.sensor_width = 24
    stages = plan['stages']; beats = plan['beats']
    def started(piece, t):
        for s in stages:
            if piece in s['pieces'] and t >= s['t0']: return t - s['t0']
        return -1.0
    def stage_at(t):
        return max([k for k, s in enumerate(stages) if s['t0'] <= t], default=0)
    rs = random.Random(plan['seed'] + 7)
    shake_seed = [rs.uniform(0, 100) for _ in range(6)]

    t_ = time.time()
    for fr in plan['frames']:
        i, t, kick = fr['i'], fr['t'], fr['kick']
        k = stage_at(t); st = stages[k]; u = (t - st['t0']) / max(1e-3, st['t1'] - st['t0'])
        jb = max([j for j, b in enumerate(beats) if b <= t], default=-1)
        bp = (t - beats[jb]) / max(1e-3, (beats[jb + 1] - beats[jb]) if 0 <= jb < len(beats) - 1 else 0.5) if jb >= 0 else 0.0     # 0..1 through this beat
        T = {p: started(p, t) for p in ('nod', 'dance', 'spin', 'ears', 'still', 'phones', 'cash', 'windows', 'confetti', 'stop', 'alarm', 'shatter', 'blown', 'shock', 'crowd')}
        on = lambda p: T[p] >= 0
        # light: dusk with `windows` or `still`
        dusk = ease(max(T['windows'], T['still']) / 1.5) if (on('windows') or on('still')) else 0.0
        sd.energy = 3.6 * (1 - 0.85 * dusk); sd.color = (1.0, 0.9 - 0.25 * dusk, 0.78 - 0.4 * dusk)
        bg.inputs[1].default_value = 0.8 * (1 - 0.7 * dusk)
        skyel[0].color = (0.95, 0.80 - 0.3 * dusk, 0.62 - 0.35 * dusk, 1); skyel[2].color = (0.25 - 0.18 * dusk, 0.45 - 0.33 * dusk, 0.85 - 0.45 * dusk, 1)
        for g in GLOWS: g.default_value = dusk * (1.2 + 2.2 * kick)
        for b in S['bulbs']: b.active_material.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 6.0 * dusk
        # the speaker
        loud = sum(1 for p in ('ears', 'alarm', 'shatter', 'blown', 'shock') if on(p))
        for c_ in cones: c_.scale.z = 0.06 * (1 + (1.5 + 2 * loud) * kick)
        spk.scale = ((1.0 if not band else 1.25) * (1 + 0.04 * kick * (1 + loud)),) * 3
        # the hero / band
        for n_, c in enumerate(cast):
            if band:
                c.pose(i, bob=max(0.0, 1 - 2.5 * bp), look=(0, 0.2), wave=(0.5 * (1 - bp) if n_ == 2 else 0))
            else:
                look = (0.6 * math.sin(t * 0.7), 0.1) if not on('still') else (math.sin(t * 2.0), 0.3)
                c.pose(i, bob=max(0.0, 1 - 2.5 * bp) if not on('still') else 0.0, look=look, wave=1.0 if on('ears') and not on('still') else 0.0)
                c.hands[1].location.z = c.s * (1.0 + (1.0 if on('ears') and not on('still') else 0.0))
        # traffic
        stop = (stages[[q for q, s in enumerate(stages) if 'stop' in s['pieces']][0]]['t0'] if on('stop') else None)
        if on('crowd') and st.get('crowd', 0) > 60: stop = stop if stop is not None else st['t0']
        for car in S['cars']:
            if car.root: car.root.location.x = car.x_at(t, stop)
        for n_, car in enumerate(S['parked']):
            if not car.root: continue
            al = on('alarm'); hop = al * kick * (0.25 if n_ % 2 else 0.18)
            car.root.location.z = hop; car.root.rotation_euler.x = 0.06 * hop * (1 if n_ % 2 else -1)
            blink = al and (int(t * 4) + n_) % 2 == 0
            for m in car.mats: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 12.0 if blink else 0.0
        # the pedestrians
        src = SPEAKER
        for wk in S.get('_', []): pass
        for n_, wk in enumerate(walkers):
            c = wk.c; x = wk.where(t)
            reacting = on('dance') or on('nod') or on('ears') or on('blown') or on('still') or on('spin') or on('crowd')
            if reacting:                                                          # they stop where they were when it started
                t0 = min(v for v in T.values() if v >= 0); x = wk.where(t - t0)
            p = Vector((x, wk.y, CURB)); heading = (1 if wk.v > 0 else -1, 0)
            to_hero = (HERO - p); to_hero.z = 0
            up = 0.0; land = 0.0; bob = 0.0; wave = 0.0; tilt = 0.0; turn = None
            if not reacting:
                step = (t * 2.2 * abs(wk.v) + wk.ph) % 1.0; up = 0.25 * abs(math.sin(math.pi * step)); face(c.root, heading)
                c.root.location = p + Vector((0, 0, 0.05 * up))
            else:
                turn = (to_hero.x, to_hero.y) if to_hero.length > 0.1 else heading
                if on('dance') and not on('still'):
                    rate = 2.0 if on('spin') else 1.0; ph_ = (bp * rate - wk.lag * 3) % 1.0
                    h = math.sin(math.pi * min(1, ph_ / 0.7)) if ph_ < 0.7 else 0.0; land = math.exp(-((ph_ - 0.7) / 0.08) ** 2)
                    up = h; c.root.location = p + Vector((0, 0, (0.18 + 0.1 * on('spin')) * h * wk.jump))
                    if on('spin'): a = math.atan2(turn[1], turn[0]) + T['spin'] * 9 * wk.jump; turn = (math.cos(a), math.sin(a))
                    wave = 1.0 if (n_ % 3 == 0) else 0.0
                else:
                    c.root.location = p; bob = max(0.0, 1 - 2.5 * bp) if on('nod') and not on('still') else 0.0
                if on('ears') and not on('still'): wave = 1.0; tilt = -0.15
                if on('blown'):                                                   # thrown away from the speaker, landing flat
                    d = p - src; d.z = 0; dist = max(1.0, d.length); push = min(1.0, T['blown'] / 0.9) if dist < 40 else 0.0
                    fly = d.normalized() * (8.0 / math.sqrt(dist / 3)) * ease(push)
                    hgt = 3.0 * math.sin(math.pi * min(1.0, T['blown'] / 0.9)) / math.sqrt(dist / 6)
                    c.root.location = p + fly + Vector((0, 0, max(0.0, hgt))); turn = (-d.x, -d.y); tilt = -1.45 * ease(T['blown'] / 0.5)
                    c.pose(i, look=(0, 0.6), wave=1.0); face(c.root, turn); c.root.rotation_mode = 'XYZ'; c.root.rotation_euler.x = tilt; continue
                face(c.root, turn)
                if tilt: c.root.rotation_mode = 'XYZ'; c.root.rotation_euler.x = tilt
            look = (0.0, 0.2) if not on('still') else (math.sin(t * 3 + n_), 0.4)
            c.pose(i, up=up, land=land, bob=bob, look=look, wave=wave)
            if on('ears') and not on('still'): c.hands[1].location.z = c.s * 2.0
        for ph in phones: ph.hide_render = not on('phones')
        # the crowd fills in
        shown = 0
        if on('crowd'):
            for q, s in enumerate(stages):
                if s['t0'] <= t and s.get('crowd'):
                    prev = max([stages[z].get('crowd', 0) for z in range(q)] + [0]); dur = max(0.5, (s['t1'] - s['t0']) * 0.6)
                    shown = int(prev + (s['crowd'] - prev) * ease((t - s['t0']) / dur))
        for c, p, k_, ph in crowd:
            if k_ >= shown: c.root.location = (0, 0, -60); continue
            pp = p.copy()
            if on('blown'):
                d = p - src; d.z = 0; dist = max(1.0, d.length); push = min(1.0, T['blown'] / 0.9)
                hgt = 3.0 * math.sin(math.pi * push) / math.sqrt(dist / 6)
                pp = p + d.normalized() * (8.0 / math.sqrt(dist / 3)) * ease(push) + Vector((0, 0, max(0.0, hgt))); c.root.location = pp; face(c.root, (-d.x, -d.y)); c.root.rotation_mode = 'XYZ'; c.root.rotation_euler.x = -1.45 * ease(T['blown'] / 0.5)
                c.pose(i, wave=1.0); continue
            ph_ = (bp - ph * 0.15) % 1.0
            dancing = on('dance') or on('confetti') or on('phones') or band
            h = math.sin(math.pi * min(1, ph_ / 0.6)) if (dancing and ph_ < 0.6 and not on('still')) else 0.0
            c.root.location = pp + Vector((0, 0, 0.16 * h)); d = HERO - p; face(c.root, (d.x, d.y))
            c.pose(i, up=h, bob=0.0 if dancing else max(0.0, 1 - 2.5 * bp), look=(0, 0.25), wave=1.0 if (on('ears') or (dancing and ph > 0.6)) and not on('still') else 0.0)
        # cash, confetti and leaves
        tcash = T['cash']
        for o, p, delay, sp, ph in cash:
            tt = tcash - delay
            if tcash < 0 or tt < 0: o.location = (0, 0, -60); continue
            z = 8.5 - 2.6 * sp * tt; o.rotation_euler = (math.sin(tt * 3 + ph), math.cos(tt * 2.2 + ph) * 0.8, ph + tt)
            if z <= CURB + 0.03: z = CURB + 0.01 + 0.004 * (ph * 10 % 7); o.rotation_euler = (0, 0, ph)
            o.location = (p.x + 0.4 * math.sin(tt * 1.7 + ph), p.y + 0.3 * math.cos(tt * 1.3 + ph), z)
        tc = T['confetti']
        for o, p, delay, sp, ph in conf:
            tt = tc - delay
            if tc < 0 or tt < 0: o.location = (0, 0, -60); continue
            z = 9 - 2.4 * sp * tt; o.rotation_euler = (3.1 * tt + ph, 2.3 * tt, ph)
            if z <= CURB + 0.02: z = CURB + 0.01
            o.location = (p.x + 0.3 * math.sin(tt * 2.1 + ph), p.y, z)
        tb = T['blown']
        for o, p, delay, ph in leaves:
            tt = tb - delay * 0.4
            if tb < 0 or tt < 0: o.location = (0, 0, -60); continue
            d = p - src; d.z = 0; d = d.normalized()
            o.location = p + d * (9 * tt) + Vector((0, 0, 1.5 * math.sin(tt * 2 + ph) + 1.0 * tt)); o.rotation_euler = (tt * 7 + ph, tt * 5, ph)
        for crown, base in S['crowns']:
            if tb >= 0:
                d = base - src; d.z = 0; dist = max(2.0, d.length); lean = min(0.5, 6 / dist) * ease(tb / 0.4) * (0.8 + 0.2 * math.sin(t * 9 + base.x))
                ax = d.normalized(); crown.rotation_euler = (ax.y * lean, -ax.x * lean, 0)
            else: crown.rotation_euler = (0.03 * math.sin(t * 1.3 + base.x), 0, 0)
        for sh in shards: sh.pose(T['shatter'])
        if ring:
            o, em = ring
            if on('shock'):
                ph_ = bp; rad = 0.8 + 15 * ph_ ** 0.8; o.location = (SPEAKER.x, SPEAKER.y, CURB + 0.5); o.scale = (rad, rad, 3.0)
                em.inputs['Strength'].default_value = 10.0 * (1 - ph_) + 2.0
            else: o.location = (0, 0, -60)
        # the camera: each stage's own move, never still
        shot = st.get('shot', 'hero'); a = ease(u) * 0.6 + u * 0.4
        target, frm, lens, focus = camera(shot, a, t, HERO, band)
        shake = (0.02 * kick if not (on('shatter') or on('blown') or on('shock')) else 0.06 + 0.12 * kick) + (0.04 * on('alarm') * kick)
        frm = frm + Vector(tuple(shake * math.sin(t * (31 + 7 * q) + shake_seed[q]) for q in range(3)))
        cam.location = frm; cam.rotation_quaternion = (target - frm).to_track_quat('-Z', 'Y'); cd.lens = lens
        if os.environ.get('CQ_ESC_DEBUG'):
            bpy.context.view_layer.update(); hit = sc.ray_cast(bpy.context.view_layer.depsgraph, frm, (target - frm).normalized())
            print('debug', i, shot, tuple(round(x, 2) for x in frm), hit[0], hit[4].name if hit[4] else None, hit[4].parent.name if hit[4] and hit[4].parent else None, tuple(round(x, 2) for x in hit[1]) if hit[0] else None, flush=True)
        cd.dof.focus_distance = (focus - frm).length; cd.dof.aperture_fstop = st.get('fstop', 2.2)
        for tw, th, tsm, tdof, *tx in plan.get('trial', [(plan['w'], plan['h'], plan.get('samples', 8), 1)]):
            sc.render.resolution_x, sc.render.resolution_y = tw, th; cy.samples = tsm; cd.dof.use_dof = bool(tdof); t1_ = time.time()
            for kk, vv in (tx[0] if tx else {}).items(): setattr(cy, kk, vv)
            sc.render.filepath = os.path.join(out, 'f%05d.png' % i if 'trial' not in plan else 'f%05d_%d_%d_%d_%d.png' % (i, tw, tsm, tdof, len(tx and tx[0] or {})))
            bpy.ops.render.render(write_still=True)
            if 'trial' in plan: print('trial', tw, th, tsm, tdof, tx, '%.2f s' % (time.time() - t1_), flush=True)
        print('frame', i, '%.1f s' % (time.time() - t_), flush=True); t_ = time.time()


def lerp(a, b, u): return a + (b - a) * u


def camera(shot, a, t, hero, band):
    """(target, from, lens, focus point) for a shot `a` (0..1) of the way through it. The hero sits at `hero` facing +y."""
    H = hero; up = Vector((0, 0, 1)); B = 1.0 if not band else 1.75                 # the band is three wide: every shot stands further back
    head = H + Vector((0, 0, 1.15 if not band else 1.3))
    if shot == 'hero':            # in front of the hero, low, the street and the far side behind: a slow push and arc
        ang = lerp(-0.35, 0.05, a); d = lerp(6.2, 4.4, a) * B
        frm = head + Vector((d * math.sin(ang), -d * math.cos(ang), 0.45)); return head + Vector((-0.42, 0, 0.42)), frm, 30, head
    if shot == 'open':            # the first shot, under the question: high over the street, coming down to the hero
        frm = H + Vector((lerp(-2.6, -1.2, a) * B, lerp(-7.5, -5.6, a) * B, lerp(2.6, 1.7, a))); tgt = H + Vector((lerp(0.1, -0.2, a), lerp(3, 1.5, a), lerp(1.7, 1.75, a))); return tgt, frm, 26, head
    if shot == 'wide':            # from the plaza, the hero smaller, the whole street behind
        frm = H + Vector((lerp(-7, 4, a), -11.5, lerp(2.2, 3.4, a))); tgt = H + Vector((lerp(1.5, -1, a), 4.0, 2.0)); return tgt, frm, 24, head
    if shot == 'street':          # down the avenue from above the traffic, long lens: depth and the skyline
        frm = Vector((lerp(-22, -16, a), -2.0, lerp(3.5, 5.0, a))); tgt = Vector((10, 2.5, 3.0)); return tgt, frm, 30, H + Vector((4, 4, 2))
    if shot == 'shops':           # from above the near curb, over the traffic, at the far side's shop fronts, tracking along them
        frm = Vector((lerp(-6, 2, a), -ROAD - 0.4, 4.4)); tgt = Vector((lerp(-3, 5, a), WALK, 1.5)); return tgt, frm, 20, Vector((lerp(-3, 5, a), WALK, 1.9))
    if shot == 'crane':           # rising high over the plaza and the street
        frm = H + Vector((lerp(5, 2, a), lerp(-9, -12, a), lerp(4, 13, a))); tgt = H + Vector((0, 4.0, 0.5)); return tgt, frm, 22, H + Vector((0, 3, 0))
    if shot == 'top':             # straight down, turning
        ang = 0.6 * a + 0.3; frm = H + Vector((0.01 + 0.5 * math.sin(ang), 4 + 0.5 * math.cos(ang), lerp(16, 26, a))); tgt = H + Vector((0, 4, 0)); return tgt, frm, 20, H
    if shot == 'low':             # on the ground beside the hero, looking up past them at the sky
        frm = H + Vector((lerp(-3.0, -2.0, a) * B, lerp(-3.0, -2.2, a) * B, 0.35)); tgt = H + Vector((2.6, 6, 3.4)); return tgt, frm, 18, head
    if shot == 'pull':            # the payoff: from close to high and wide
        frm = H + Vector((lerp(1.5, 7, a), lerp(-4.5, -16, a), lerp(1.6, 14, a))); tgt = H + Vector((0, lerp(1.5, 6, a), lerp(1.0, 0.5, a))); return tgt, frm, lerp(26, 20, a), head
    frm = head + Vector((0, -5, 0.5)); return head, frm, 30, head


if __name__ == '__main__':
    main()
