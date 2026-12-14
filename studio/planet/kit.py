"""The 3D kit for the planet format (studio/planet/world.py): Cycles materials made from procedural textures, a designed
creature (a "sprout": a soft egg of a body, big eyes that blink and look, feet, hands, a two-leaf sprout on its head),
and props with real shapes. Nothing is loaded: every surface is a shader built here, every shape a primitive that is
smoothed, bevelled or bent. Blender only (import bpy)."""
import math, random
import bpy
from mathutils import Vector, Matrix

TAU = math.tau
_M = {}


def _mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; return m, nt, nt.nodes['Principled BSDF']


def plain(rgb, rough=0.6, emit=0.0, key=None, sheen=0.0, spec=0.3):
    key = key or ('plain', tuple(round(c, 3) for c in rgb), rough, emit, sheen)
    if key in _M: return _M[key]
    m, nt, bs = _mat('plain'); bs.inputs['Base Color'].default_value = (*rgb, 1); bs.inputs['Roughness'].default_value = rough
    if 'Specular IOR Level' in bs.inputs: bs.inputs['Specular IOR Level'].default_value = spec
    if sheen and 'Sheen Weight' in bs.inputs: bs.inputs['Sheen Weight'].default_value = sheen
    if emit:
        bs.inputs['Emission Color'].default_value = (*rgb, 1); bs.inputs['Emission Strength'].default_value = emit
    _M[key] = m; return m


def ramp(nt, stops):
    r = nt.nodes.new('ShaderNodeValToRGB'); el = r.color_ramp.elements
    while len(el) < len(stops): el.new(0.5)
    for e, (pos, rgb) in zip(el, stops): e.position = pos; e.color = (*rgb, 1)
    return r


def noisy(stops, scale=3.0, detail=6.0, bump=0.4, rough=0.75, distortion=0.4, key=None, coords='Object', second=None):
    """A surface coloured by a noise through a colour ramp, with the same noise as relief. `second`: (stops, mask scale)
    mixes in another ramp where a second, larger noise is high (lakes, patches)."""
    key = key or ('noisy', str(stops), scale, detail, bump, rough, str(second))
    if key in _M: return _M[key]
    m, nt, bs = _mat('noisy'); tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = detail; nz.inputs['Distortion'].default_value = distortion
    nt.links.new(tc.outputs[coords], nz.inputs['Vector'])
    cr = ramp(nt, stops); nt.links.new(nz.outputs['Fac'], cr.inputs['Fac']); col = cr.outputs['Color']
    if second:
        nz2 = nt.nodes.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = second[1]; nz2.inputs['Detail'].default_value = 3
        nt.links.new(tc.outputs[coords], nz2.inputs['Vector'])
        mask = ramp(nt, [(second[2] - 0.02, (0, 0, 0)), (second[2] + 0.02, (1, 1, 1))]); nt.links.new(nz2.outputs['Fac'], mask.inputs['Fac'])
        c2 = ramp(nt, second[0]); nt.links.new(nz.outputs['Fac'], c2.inputs['Fac'])
        mx = nt.nodes.new('ShaderNodeMixRGB'); nt.links.new(mask.outputs['Color'], mx.inputs['Fac']); nt.links.new(col, mx.inputs['Color1']); nt.links.new(c2.outputs['Color'], mx.inputs['Color2']); col = mx.outputs['Color']
        rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = rough; rr.inputs['To Max'].default_value = second[3]
        nt.links.new(mask.outputs['Color'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], bs.inputs['Roughness'])
        if len(second) > 4:                                                         # it glows where the mask is (lava)
            em = nt.nodes.new('ShaderNodeMath'); em.operation = 'MULTIPLY'; em.inputs[1].default_value = second[4]
            nt.links.new(mask.outputs['Color'], em.inputs[0]); nt.links.new(em.outputs[0], bs.inputs['Emission Strength']); nt.links.new(c2.outputs['Color'], bs.inputs['Emission Color'])
    else: bs.inputs['Roughness'].default_value = rough
    nt.links.new(col, bs.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bs.inputs['Normal'])
    _M[key] = m; return m


def capped(land, water, lat, rough_w=0.18):
    """A planet's skin: `land` (stops, scale) above a wobbling latitude, glossy `water` below it."""
    key = ('capped', str(land), str(water), lat)
    if key in _M: return _M[key]
    m, nt, bs = _mat('capped'); tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = land[1]; nz.inputs['Detail'].default_value = 7; nz.inputs['Distortion'].default_value = 0.5
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    cr = ramp(nt, land[0]); nt.links.new(nz.outputs['Fac'], cr.inputs['Fac'])
    wz = nt.nodes.new('ShaderNodeTexNoise'); wz.inputs['Scale'].default_value = 2.2; wz.inputs['Detail'].default_value = 4; nt.links.new(tc.outputs['Object'], wz.inputs['Vector'])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; add.inputs[1].default_value = 0.55; nt.links.new(wz.outputs['Fac'], add.inputs[0]); nt.links.new(sep.outputs['Z'], add.inputs[2])
    mask = ramp(nt, [(lat + 0.275 - 0.012, (1, 1, 1)), (lat + 0.275 + 0.012, (0, 0, 0))]); nt.links.new(add.outputs[0], mask.inputs['Fac'])      # 1 = water
    wc = ramp(nt, water); nt.links.new(nz.outputs['Fac'], wc.inputs['Fac'])
    mx = nt.nodes.new('ShaderNodeMixRGB'); nt.links.new(mask.outputs['Color'], mx.inputs['Fac']); nt.links.new(cr.outputs['Color'], mx.inputs['Color1']); nt.links.new(wc.outputs['Color'], mx.inputs['Color2'])
    nt.links.new(mx.outputs['Color'], bs.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.8; rr.inputs['To Max'].default_value = rough_w
    nt.links.new(mask.outputs['Color'], rr.inputs['Value']); nt.links.new(rr.outputs['Result'], bs.inputs['Roughness'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5; nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bs.inputs['Normal'])
    _M[key] = m; return m


def bricks(c1, c2, mortar, scale=6.0, rough=0.8, bump=0.6, coords='Generated'):
    key = ('bricks', c1, c2, mortar, scale, coords)
    if key in _M: return _M[key]
    m, nt, bs = _mat('bricks'); tc = nt.nodes.new('ShaderNodeTexCoord'); b = nt.nodes.new('ShaderNodeTexBrick')
    b.inputs['Color1'].default_value = (*c1, 1); b.inputs['Color2'].default_value = (*c2, 1); b.inputs['Mortar'].default_value = (*mortar, 1)
    b.inputs['Scale'].default_value = scale; b.inputs['Mortar Size'].default_value = 0.02; b.inputs['Brick Width'].default_value = 0.5; b.inputs['Row Height'].default_value = 0.25
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (math.pi / 2, 0, 0) if coords == 'Generated' else (0, 0, 0)
    if coords == 'UV': mp.inputs['Scale'].default_value = (2, 1, 1)                # round a ball: twice as far round as up, so the blocks stay oblong
    nt.links.new(tc.outputs[coords], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], b.inputs['Vector']); nt.links.new(b.outputs['Color'], bs.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; nt.links.new(b.outputs['Fac'], bp.inputs['Height']); bp.invert = True; nt.links.new(bp.outputs['Normal'], bs.inputs['Normal'])
    bs.inputs['Roughness'].default_value = rough; _M[key] = m; return m


def planks(c1, c2, scale=5.0, rough=0.55):
    key = ('planks', c1, c2, scale)
    if key in _M: return _M[key]
    m, nt, bs = _mat('planks'); tc = nt.nodes.new('ShaderNodeTexCoord'); b = nt.nodes.new('ShaderNodeTexBrick')
    b.inputs['Color1'].default_value = (*c1, 1); b.inputs['Color2'].default_value = (*c2, 1); b.inputs['Mortar'].default_value = (c1[0] * 0.45, c1[1] * 0.45, c1[2] * 0.45, 1)
    b.inputs['Scale'].default_value = scale; b.inputs['Mortar Size'].default_value = 0.012; b.inputs['Brick Width'].default_value = 2.4; b.inputs['Row Height'].default_value = 0.34
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 30; mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 12, 1)
    nt.links.new(tc.outputs['Object'], b.inputs['Vector']); nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = 0.35; nt.links.new(b.outputs['Color'], mx.inputs['Color1']); nt.links.new(nz.outputs['Color'], mx.inputs['Color2'])
    nt.links.new(mx.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = rough
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.3; bp.invert = True; nt.links.new(b.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bs.inputs['Normal'])
    _M[key] = m; return m


# ---- shapes
def obj(kind, mat, parent=None, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), smooth=True, **kw):
    if kind == 'ball': bpy.ops.mesh.primitive_uv_sphere_add(segments=kw.get('seg', 24), ring_count=kw.get('rings', 12), radius=1)
    elif kind == 'cone': bpy.ops.mesh.primitive_cone_add(vertices=kw.get('verts', 16), radius1=1, radius2=kw.get('top', 0), depth=1)
    elif kind == 'cyl': bpy.ops.mesh.primitive_cylinder_add(vertices=kw.get('verts', 16), radius=1, depth=1)
    elif kind == 'torus': bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=kw.get('minor', 0.25), major_segments=24, minor_segments=8)
    else: bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    if kind == 'box' and kw.get('bevel', 0.08):
        b = o.modifiers.new('b', 'BEVEL'); b.width = kw.get('bevel', 0.08); b.segments = 2
    for p in o.data.polygons: p.use_smooth = smooth and kind != 'box'
    if mat is not None: o.data.materials.append(mat)
    o.parent = parent; o.location = loc; o.scale = scale; o.rotation_euler = rot
    return o


def empty(parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new('e', None); bpy.context.scene.collection.objects.link(e); e.parent = parent; e.location = loc; e.rotation_mode = 'QUATERNION'; return e


CAST = [(0.90, 0.26, 0.20), (0.22, 0.44, 0.92), (0.98, 0.62, 0.12), (0.56, 0.32, 0.86), (0.30, 0.72, 0.30), (0.14, 0.70, 0.74), (0.98, 0.82, 0.24), (0.86, 0.40, 0.14)]


class Sprout:
    """The creature. Local frame: +Y forward (the face), +Z up, feet at z = 0. Size s is the body's radius."""

    def __init__(self, col, s=0.14, parent=None, seed=0):
        r = random.Random(seed); self.s = s; self.r = r
        self.root = empty(parent); self.sq = empty(self.root)                       # sq squashes and stretches about the feet
        body = plain(col, rough=0.72, sheen=0.6); dark = plain(tuple(c * 0.55 for c in col), rough=0.7); belly = plain(tuple(min(1, c * 0.5 + 0.55) for c in col), rough=0.8)
        white = plain((0.97, 0.97, 0.97), rough=0.25); black = plain((0.01, 0.01, 0.015), rough=0.15); leaf = plain((0.30, 0.74, 0.26), rough=0.5)
        obj('ball', body, self.sq, loc=(0, 0, s * 1.20), scale=(s * 0.90, s * 0.84, s * 1.24))             # a bean, taller than wide
        obj('ball', belly, self.sq, loc=(0, s * 0.36, s * 0.86), scale=(s * 0.56, s * 0.52, s * 0.66))
        self.eyes = []
        for sx in (-1, 1):
            e = empty(self.sq, loc=(sx * s * 0.34, s * 0.66, s * 1.62)); self.eyes.append(e)
            obj('ball', white, e, scale=(s * 0.30, s * 0.27, s * 0.31))
            p = obj('ball', black, e, loc=(0, s * 0.19, 0), scale=(s * 0.15, s * 0.11, s * 0.15), seg=12, rings=6); e['pupil'] = p.name
            obj('ball', white, p, loc=(0.25, 0.75, 0.35), scale=(0.3, 0.3, 0.3), seg=8, rings=4)
            obj('ball', dark, self.root, loc=(sx * s * 0.36, s * 0.18, s * 0.09), scale=(s * 0.26, s * 0.38, s * 0.14), seg=12, rings=6)
        obj('ball', black, self.sq, loc=(0, s * 0.80, s * 1.30), scale=(s * 0.10, s * 0.05, s * 0.05), seg=10, rings=5)         # a small mouth
        self.hands = [obj('ball', dark, self.sq, loc=(sx * s * 0.90, s * 0.10, s * 1.0), scale=(s * 0.16,) * 3, seg=10, rings=5) for sx in (-1, 1)]
        st = empty(self.sq, loc=(0, 0, s * 2.40)); self.sprout = st                 # the sprout: a stem and two leaves
        obj('cyl', leaf, st, loc=(0, 0, s * 0.16), scale=(s * 0.035, s * 0.035, s * 0.34), verts=6)
        for sx in (-1, 1): obj('ball', leaf, st, loc=(sx * s * 0.22, 0, s * 0.36), scale=(s * 0.24, s * 0.10, s * 0.06), rot=(0, -sx * 0.5, 0), seg=10, rings=5)
        self.blink_at = r.randrange(40, 110); self.phase = r.random()

    def pose(self, i, up=0.0, land=0.0, bob=0.0, look=(0.0, 0.0), wave=0.0):
        """i frame (for blinks); up 0..1 height of a hop; land 0..1 squash on landing; bob 0..1 a nod on the beat;
        look (x, z) where the pupils point, -1..1; wave 0..1 a hand up."""
        s = self.s; sq = 1 + 0.22 * up - 0.24 * land - 0.10 * bob
        self.sq.scale = (1 / math.sqrt(sq), 1 / math.sqrt(sq), sq)
        blink = ((i + self.blink_at) % 97) < 3
        for e in self.eyes:
            e.scale = (1, 1, 0.12 if blink else 1.0)
            bpy.data.objects[e['pupil']].location = (look[0] * s * 0.09, s * 0.20, look[1] * s * 0.08)
        self.sprout.rotation_mode = 'XYZ'; self.sprout.rotation_euler = (0.5 * land - 0.35 * up + 0.25 * bob, 0.15 * math.sin(i * 0.3 + self.phase * 6), 0)
        self.hands[0].location = (-s * 0.90, s * 0.10, s * (1.0 + 1.0 * wave + 0.3 * up)); self.hands[1].location = (s * 0.90, s * 0.10, s * (1.0 + 0.3 * up))


def tree(parent, s=1.0, tone=1.0, snow=False):
    e = empty(parent)
    obj('cyl', plain((0.36, 0.24, 0.14), rough=0.9), e, loc=(0, 0, 0.11 * s), scale=(0.035 * s, 0.035 * s, 0.22 * s), verts=8)
    g = noisy([(0.3, (0.10 * tone, 0.40 * tone, 0.16 * tone)), (0.7, (0.22 * tone, 0.60 * tone, 0.22 * tone))], scale=9, bump=0.8, rough=0.85, key=('tree', round(tone, 2)))
    for k, (z, rad) in enumerate(((0.30, 0.20), (0.44, 0.15), (0.56, 0.10))):
        obj('cone', g, e, loc=(0, 0, z * s), scale=(rad * s, rad * s, 0.26 * s), verts=10, smooth=False)
        if snow: obj('cone', plain((0.96, 0.97, 1.0), rough=0.6), e, loc=(0, 0, (z + 0.075) * s), scale=(rad * 0.62 * s, rad * 0.62 * s, 0.12 * s), verts=10, smooth=False)
    return e


def campfire(parent, s=1.0):
    e = empty(parent); wood = plain((0.30, 0.19, 0.11), rough=0.9)
    for k in range(5): obj('cyl', wood, e, loc=(0.05 * s * math.cos(k * TAU / 5), 0.05 * s * math.sin(k * TAU / 5), 0.035 * s), scale=(0.018 * s, 0.018 * s, 0.16 * s), rot=(1.15, 0, k * TAU / 5 + math.pi / 2), verts=6)
    for k in range(8): obj('ball', plain((0.45, 0.45, 0.48), rough=0.9), e, loc=(0.13 * s * math.cos(k * TAU / 8), 0.13 * s * math.sin(k * TAU / 8), 0.02 * s), scale=(0.035 * s, 0.035 * s, 0.025 * s), seg=8, rings=4)
    flames = [obj('cone', plain((1.0, 0.45, 0.05), emit=7.0), e, loc=(0, 0, 0.10 * s), scale=(0.06 * s, 0.06 * s, 0.2 * s), verts=7),
              obj('cone', plain((1.0, 0.85, 0.25), emit=11.0), e, loc=(0.01 * s, 0, 0.08 * s), scale=(0.035 * s, 0.035 * s, 0.13 * s), verts=6)]
    ld = bpy.data.lights.new('fire', 'POINT'); ld.color = (1.0, 0.55, 0.2); ld.energy = 8 * s * s; ld.shadow_soft_size = 0.06 * s
    lo = bpy.data.objects.new('fire', ld); bpy.context.scene.collection.objects.link(lo); lo.parent = e; lo.location = (0, 0, 0.16 * s)
    e['light'] = lo.name; e['f0'] = flames[0].name; e['f1'] = flames[1].name; e['energy'] = ld.energy
    return e


def flicker(fire, i, kick=0.0):
    k = 1 + 0.18 * math.sin(i * 1.7) + 0.12 * math.sin(i * 2.9 + 1) + 0.6 * kick
    bpy.data.objects[fire['light']].data.energy = fire['energy'] * k
    for nm, a in ((fire['f0'], 1.0), (fire['f1'], 0.7)):
        o = bpy.data.objects[nm]; o.scale.z = abs(o.scale.x) * (3.3 + 0.9 * math.sin(i * 2.3 + a * 5) + 1.2 * kick)
