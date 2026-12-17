"""The pictures for the `nycfeel` format (studio/nycfeel_video.py): New York postcards in stylised low-poly 3D, rendered
by Cycles. Each scene is a small set built from primitives (shared bmesh meshes, studio/planet/escalate.py's fast
patterns) and the CC0 Kenney cars: one moment of the city (the bridge promenade at sunset, a brownstone stoop, a
rooftop with a water tower over the river, the boardwalk and the wheel, the bow bridge in the park, the lit square,
a slice counter, a bodega and its cat, the elevated train, the ferry past the statue, a subway car at 2 am, a
platform with a train coming in, a block party), full of people walking, cars, trains and boats moving, warm key
light and night practicals, water and wet streets that reflect, depth of field and a slow camera drift. Two recurring
characters (the couple, `Person` with fixed looks) are in every scene, seen from behind or in profile.

    python studio/planet/nyc.py PLAN.json OUTDIR

PLAN: {w, h, seed, samples, time: sunset|night|snow|fall,
       segments: [{scene, shot, t0, t1}],     (seconds; one built scene per segment, cleared after)
       beats: [seconds], frames: [{i, t, kick}]}
Writes OUTDIR/f%05d.png (RGB)."""
import json, math, os, random, sys, time
import bpy, bmesh
from mathutils import Vector, Matrix, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import plain, noisy, bricks, planks, empty, TAU
import escalate as E                     # fast_obj / fast_shell / place (and it points kit.obj at fast_obj)

obj = E.fast_obj; shell = E.fast_shell; place = E.place
UP = Vector((0, 0, 1))


def ease(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, u): return a + (b - a) * u
def V(*a): return Vector(a)


def face(o, d):
    """Turn o (forward +Y) to look along d (x, y)."""
    o.rotation_mode = 'XYZ'; o.rotation_euler = (0, 0, math.atan2(-d[0], d[1]))


# ================================================================================================== materials
GLOW = []          # (socket, weight): window and practical emission strengths, scaled per time of day
LAMPS = []         # (socket, weight): lamp bulbs
LIGHTS = []        # (light data, energy): real point/area lights, scaled per time of day
_K = {}


def mat_key(key):
    return _K.get(key)


def glow_mat(rgb, strength=1.0, key=None, lamp=False):
    """An emissive surface whose strength follows the time of day (windows) or the lamps."""
    key = key or ('glow', tuple(round(c, 3) for c in rgb), strength, lamp)
    if key in _K: return _K[key]
    m = bpy.data.materials.new('glow'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*rgb, 1); em.inputs['Strength'].default_value = strength
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    (LAMPS if lamp else GLOW).append((em.inputs['Strength'], strength)); _K[key] = m; return m


def windows(palette, sp=1.7, fl=3.3, lit=0.55, key=None, brick=False, glass=(0.06, 0.08, 0.11)):
    """A facade with a grid of windows in world metres (so every tower's windows are the same size), a random share of
    them lit warm (a few cool), none on roofs. `palette`: facade colours, one per object at random."""
    key = key or ('win', str(palette), sp, fl, lit, brick)
    if key in _K: return _K[key]
    m = bpy.data.materials.new('win'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    L = nt.links.new; N = nt.nodes.new
    geo = N('ShaderNodeNewGeometry'); p = N('ShaderNodeSeparateXYZ'); L(geo.outputs['Position'], p.inputs[0])
    n = N('ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], n.inputs[0])
    def op(o, a, b=None, v=None):
        x = N('ShaderNodeMath'); x.operation = o
        for k, s in enumerate((a, b)):
            if s is None: continue
            if isinstance(s, (int, float)): x.inputs[k].default_value = s
            else: L(s, x.inputs[k])
        return x.outputs[0]
    u = op('ADD', p.outputs['X'], p.outputs['Y'])
    us = op('DIVIDE', u, sp); zs = op('DIVIDE', p.outputs['Z'], fl)
    fu = op('FRACT', us); fz = op('FRACT', zs)
    mu = op('MULTIPLY', op('GREATER_THAN', fu, 0.2), op('LESS_THAN', fu, 0.8))
    mz = op('MULTIPLY', op('GREATER_THAN', fz, 0.28), op('LESS_THAN', fz, 0.86))
    side = op('LESS_THAN', op('ABSOLUTE', n.outputs['Z']), 0.5)
    low = op('GREATER_THAN', p.outputs['Z'], 3.4)
    mask = op('MULTIPLY', op('MULTIPLY', mu, mz), op('MULTIPLY', side, low))
    oi = N('ShaderNodeObjectInfo'); cxyz = N('ShaderNodeCombineXYZ')
    L(op('FLOOR', us), cxyz.inputs[0]); L(op('FLOOR', zs), cxyz.inputs[1]); L(op('MULTIPLY', oi.outputs['Random'], 97.0), cxyz.inputs[2])
    wn = N('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'; L(cxyz.outputs[0], wn.inputs['Vector'])
    litm = op('LESS_THAN', wn.outputs['Value'], lit)
    sep = N('ShaderNodeSeparateColor'); L(wn.outputs['Color'], sep.inputs[0])
    warm = kit.ramp(nt, [(0.0, (1.0, 0.62, 0.28)), (0.55, (1.0, 0.78, 0.45)), (0.88, (1.0, 0.86, 0.62)), (0.95, (0.75, 0.85, 1.0))]); L(sep.outputs[0], warm.inputs['Fac'])
    strength = N('ShaderNodeMath'); strength.operation = 'MULTIPLY'; strength.inputs[1].default_value = 1.0
    L(op('MULTIPLY', op('MULTIPLY', mask, litm), op('ADD', op('MULTIPLY', sep.outputs[1], 0.8), 0.4)), strength.inputs[0])
    L(strength.outputs[0], bs.inputs['Emission Strength']); L(warm.outputs['Color'], bs.inputs['Emission Color'])
    GLOW.append((strength.inputs[1], 0.28))                      # lit, not blown out: the PS2 pass reads the rooms as warm, not white
    pal = kit.ramp(nt, [(k / len(palette), c) for k, c in enumerate(palette)]); pal.color_ramp.interpolation = 'CONSTANT'
    L(oi.outputs['Random'], pal.inputs['Fac']); fac = pal.outputs['Color']
    if brick:                                             # pixel brick (pix's 64 px picture, ~1.6 m), tinted by the facade's colour
        import numpy as np
        a_ = _pix_image('brick') ** 2.2; a_ = a_ / a_.mean((0, 1), keepdims=True)          # linear, mean 1: keeps the facade's own colour
        bi = bpy.data.images.new('pixbrick', 64, 64, float_buffer=True); rgba = np.concatenate([a_, np.ones((64, 64, 1), np.float32)], -1)[::-1]
        bi.pixels.foreach_set(rgba.astype(np.float32).ravel()); bi.pack()
        cx = N('ShaderNodeCombineXYZ'); L(op('DIVIDE', u, 1.6), cx.inputs[0]); L(op('DIVIDE', p.outputs['Z'], 1.6), cx.inputs[1])
        bt = N('ShaderNodeTexImage'); bt.image = bi; bt.interpolation = 'Closest'; L(cx.outputs[0], bt.inputs['Vector'])
        dk = N('ShaderNodeMix'); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'; dk.inputs['Factor'].default_value = 1.0
        L(fac, dk.inputs[6]); L(bt.outputs['Color'], dk.inputs[7]); fac = dk.outputs[2]
    mix = N('ShaderNodeMix'); mix.data_type = 'RGBA'; L(mask, mix.inputs['Factor']); L(fac, mix.inputs[6]); mix.inputs[7].default_value = (*glass, 1)
    L(mix.outputs[2], bs.inputs['Base Color'])
    rr = N('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.85; rr.inputs['To Max'].default_value = 0.12; L(mask, rr.inputs['Value']); L(rr.outputs['Result'], bs.inputs['Roughness'])
    _K[key] = m; return m


WATER = []         # mapping nodes of the water surfaces, moved every frame


def water(rgb=(0.02, 0.05, 0.09), rough=0.03, key='water', stretch=7.0, bump=0.35):
    """Water: dark and glossy, its ripples long across the view so lights reflect as vertical streaks."""
    if ('water', key) in _K: return _K[('water', key)]
    m = bpy.data.materials.new('water'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*rgb, 1); bs.inputs['Roughness'].default_value = rough
    if 'Specular IOR Level' in bs.inputs: bs.inputs['Specular IOR Level'].default_value = 0.9
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.35, stretch * 0.35, 1)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bs.inputs['Normal'])
    WATER.append(mp); _K[('water', key)] = m; return m


def wet(rgb, key, rough=0.18):
    """A wet street at night: pixel asphalt with glossy puddles."""
    return pix('asphalt', tint=tuple(min(2.0, c / 0.17) for c in rgb), size=4.0, rough=rough, wet=True)


def screen_mat(seed, key):
    """A big lit screen on a building: soft moving colour fields, no words, no logos."""
    if ('screen', key) in _K: return _K[('screen', key)]
    r = random.Random(seed)
    m = bpy.data.materials.new('screen'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(em.outputs[0], out.inputs['Surface'])
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    kind = r.choice(('wave', 'noise', 'noise'))
    if kind == 'wave':
        tx = nt.nodes.new('ShaderNodeTexWave'); tx.inputs['Scale'].default_value = r.uniform(1.0, 3.0); tx.inputs['Distortion'].default_value = r.uniform(2, 6)
    else:
        tx = nt.nodes.new('ShaderNodeTexNoise'); tx.inputs['Scale'].default_value = r.uniform(1.2, 2.5); tx.inputs['Detail'].default_value = 1
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], tx.inputs['Vector'])
    pals = [[(1.0, 0.2, 0.5), (1.0, 0.75, 0.2), (0.3, 0.2, 1.0)], [(0.1, 0.8, 1.0), (0.2, 0.3, 1.0), (1.0, 1.0, 1.0)], [(1.0, 0.35, 0.1), (1.0, 0.9, 0.4), (0.9, 0.1, 0.2)],
            [(0.4, 1.0, 0.5), (0.1, 0.5, 1.0), (1.0, 0.95, 0.8)], [(0.95, 0.3, 1.0), (0.2, 0.9, 0.9), (1.0, 0.85, 0.3)]]
    pal = r.choice(pals); cr = kit.ramp(nt, [(0.25, pal[0]), (0.5, pal[1]), (0.75, pal[2])])
    nt.links.new(tx.outputs['Fac' if kind != 'wave' else 'Color'] if kind == 'wave' else tx.outputs['Fac'], cr.inputs['Fac'])
    nt.links.new(cr.outputs['Color'], em.inputs['Color']); em.inputs['Strength'].default_value = 3.0
    GLOW.append((em.inputs['Strength'], 0.55)); WATER.append(mp)
    _K[('screen', key)] = m; return m


# ================================================================================================== people
SKIN = [(0.93, 0.72, 0.56), (0.80, 0.56, 0.40), (0.62, 0.40, 0.27), (0.42, 0.27, 0.18), (0.96, 0.80, 0.66), (0.72, 0.50, 0.34)]
HAIR = [(0.06, 0.04, 0.03), (0.20, 0.12, 0.06), (0.35, 0.22, 0.12), (0.55, 0.38, 0.20), (0.75, 0.6, 0.38), (0.12, 0.10, 0.10)]
TOPS = [(0.85, 0.82, 0.74), (0.12, 0.12, 0.14), (0.62, 0.20, 0.15), (0.25, 0.35, 0.55), (0.80, 0.58, 0.20), (0.35, 0.42, 0.28), (0.55, 0.5, 0.45),
        (0.92, 0.92, 0.9), (0.45, 0.22, 0.35), (0.20, 0.30, 0.42), (0.75, 0.40, 0.25), (0.60, 0.62, 0.70)]
PANTS = [(0.18, 0.25, 0.40), (0.30, 0.40, 0.58), (0.08, 0.08, 0.09), (0.55, 0.48, 0.36), (0.25, 0.25, 0.27), (0.38, 0.32, 0.25)]
COATS = [(0.30, 0.24, 0.20), (0.12, 0.13, 0.16), (0.55, 0.40, 0.28), (0.40, 0.12, 0.12), (0.22, 0.28, 0.22), (0.62, 0.58, 0.52)]
SHOES = [(0.95, 0.94, 0.9), (0.08, 0.08, 0.08), (0.45, 0.3, 0.2), (0.9, 0.9, 0.88)]
# the couple: the same two people in every video
HER = dict(skin=(0.86, 0.62, 0.46), hair=(0.22, 0.13, 0.07), style='braid', top=(0.93, 0.92, 0.88), coat=(0.80, 0.56, 0.18), pants=(0.40, 0.52, 0.70),
           wide=True, shoes=(0.96, 0.95, 0.92), bag='cross', bagc=(0.62, 0.38, 0.18), she=True)
HIM = dict(skin=(0.78, 0.55, 0.40), hair=(0.12, 0.08, 0.05), style='short', top=(0.92, 0.92, 0.9), coat=(0.33, 0.45, 0.62), pants=(0.09, 0.09, 0.1),
           wide=True, shoes=(0.96, 0.95, 0.92), bag='back', bagc=(0.07, 0.07, 0.08), she=False)


def random_look(r, winter=False):
    she = r.random() < 0.5
    lk = dict(skin=r.choice(SKIN), hair=r.choice(HAIR), she=she, top=r.choice(TOPS), pants=r.choice(PANTS), shoes=r.choice(SHOES),
              wide=r.random() < 0.4, coat=r.choice(COATS) if (winter or r.random() < 0.35) else None,
              style=r.choice(('long', 'bun', 'braid', 'long', 'short')) if she else r.choice(('short', 'short', 'cap', 'beanie', 'bald')),
              bag=r.choice((None, None, 'back', 'cross')), bagc=r.choice(((0.1, 0.1, 0.1), (0.5, 0.32, 0.18), (0.3, 0.3, 0.32))), skirt=she and r.random() < 0.2,
              hat=r.choice(COATS))
    if winter and lk['style'] in ('short', 'bald') and r.random() < 0.6: lk['style'] = 'beanie'
    if not lk['coat'] and r.random() < 0.3: lk['hood'] = True                       # a hoodie: the hood down behind the neck
    if lk['bag'] is None and r.random() < 0.08: lk['bag'] = 'case'                  # a guitar case on the back
    return lk


class Person:
    """A stylised person, about 1.75 m, feet at z = 0 facing +Y, jointed (hips, knees, shoulders, elbows, spine,
    neck) so it can walk, sit, lean on a rail, dance. No face: they are seen from behind or in profile."""

    def __init__(self, look, s=1.0, parent=None):
        lk = self.lk = look; self.s = s
        sk = plain(lk['skin'], rough=0.6, key=('skin', lk['skin'])); top = plain(lk['top'], rough=0.8, sheen=0.3)
        coat = plain(lk['coat'], rough=0.8, sheen=0.3) if lk.get('coat') else None
        pants = noisy([(0.3, tuple(c * 0.82 for c in lk['pants'])), (0.7, lk['pants'])], scale=40, bump=0.15, rough=0.85, key=('denim', lk['pants']))
        shoe = plain(lk['shoes'], rough=0.5); hair = noisy([(0.3, tuple(c * 0.7 for c in lk['hair'])), (0.7, lk['hair'])], scale=30, bump=0.3, rough=0.55, key=('hair', lk['hair']))
        self.root = empty(parent); self.root.scale = (s, s, s); self.root.rotation_mode = 'XYZ'
        self.pelvis = empty(self.root, (0, 0, 0.92)); self.pelvis.rotation_mode = 'XYZ'
        wide = lk.get('wide'); lw = 0.088 if wide else 0.068
        obj('ball', pants, self.pelvis, loc=(0, 0, 0.0), scale=(0.165, 0.11, 0.13), seg=12, rings=6)
        self.hip, self.knee = [], []
        for sx in (-1, 1):
            h = empty(self.pelvis, (sx * 0.092, 0, -0.04)); h.rotation_mode = 'XYZ'
            obj('cone', pants, h, loc=(0, 0, -0.21), scale=(lw, lw * 1.05, 0.44), rot=(math.pi, 0, 0), verts=10, top=0.78)
            k = empty(h, (0, 0, -0.43)); k.rotation_mode = 'XYZ'
            if lk.get('skirt') and False: pass
            obj('cone', pants, k, loc=(0, 0, -0.2), scale=(lw * (1.12 if wide else 0.85), lw * (1.12 if wide else 0.85), 0.42), rot=(0 if wide else math.pi, 0, 0), verts=10, top=0.78 if not wide else 0.8)
            obj('box', shoe, k, loc=(0, 0.045, -0.44), scale=(0.105, 0.27, 0.09), bevel=0.035)
            self.hip.append(h); self.knee.append(k)
        if lk.get('skirt'):
            obj('cone', plain(lk['coat'] or lk['top'], rough=0.8), self.pelvis, loc=(0, 0, -0.18), scale=(0.2, 0.17, 0.42), verts=12, top=0.75)
        self.spine = empty(self.pelvis, (0, 0, 0.04)); self.spine.rotation_mode = 'XYZ'
        she = lk.get('she')
        body = coat or top
        obj('cone', top, self.spine, loc=(0, 0, 0.25), scale=(0.15 if she else 0.16, 0.10, 0.52), verts=12, top=1.18 if she else 1.3)
        if coat:                                              # an open jacket over the shirt: the shirt shows down the front
            for sx in (-1, 1):
                obj('cone', coat, self.spine, loc=(sx * 0.07, -0.005, 0.25), scale=(0.105 if she else 0.115, 0.113, 0.53), verts=12, top=1.2 if she else 1.3)
            obj('ball', coat, self.spine, loc=(0, -0.03, 0.47), scale=(0.21 if she else 0.23, 0.11, 0.06), seg=12, rings=6)
        for sx in (-1, 1): obj('ball', body, self.spine, loc=(sx * (0.17 if she else 0.19), 0, 0.47), scale=(0.07, 0.07, 0.065), seg=10, rings=6)
        obj('cyl', sk, self.spine, loc=(0, 0, 0.56), scale=(0.045, 0.045, 0.1), verts=8)
        self.head = empty(self.spine, (0, 0, 0.6)); self.head.rotation_mode = 'XYZ'
        obj('ball', sk, self.head, loc=(0, 0.005, 0.12), scale=(0.093, 0.105, 0.12), seg=14, rings=8)
        obj('cone', sk, self.head, loc=(0, 0.105, 0.1), scale=(0.018, 0.02, 0.05), verts=6)                     # a nose, for the profile
        for sx in (-1, 1): obj('ball', sk, self.head, loc=(sx * 0.09, -0.005, 0.11), scale=(0.018, 0.028, 0.032), seg=8, rings=4)
        quad(face_mat(lk['skin'], lk['hair']), (0, 0.1, 0.115), 0.15, 0.17, (0, 1), parent=self.head)     # a PS2 face: 8 x 10 texels
        st = lk.get('style')
        if st != 'bald':
            shell(hair, self.head, -0.05, 1.0, (0, -0.012, 0.125), (0.101, 0.116, 0.13))
            shell(hair, self.head, -0.55, 0.2, (0, -0.03, 0.125), (0.098, 0.095, 0.13))                      # the back of the head
        if st == 'long':
            obj('box', hair, self.head, loc=(0, -0.06, -0.02), scale=(0.2, 0.07, 0.34), bevel=0.04)
        elif st == 'braid':
            for k in range(9): obj('ball', hair, self.head, loc=(0.01 * math.sin(k * 1.7), -0.1 - 0.012 * k, 0.04 - 0.052 * k), scale=(0.034 - 0.0015 * k, 0.03, 0.036), seg=8, rings=5)
        elif st == 'bun':
            obj('ball', hair, self.head, loc=(0, -0.06, 0.24), scale=(0.06, 0.06, 0.055), seg=10, rings=5)
        elif st in ('cap', 'beanie'):
            hm = plain(lk.get('hat', (0.1, 0.1, 0.12)), rough=0.85)
            shell(hm, self.head, 0.1 if st == 'cap' else -0.05, 1.0, (0, -0.005, 0.13), (0.105, 0.118, 0.135))
            if st == 'cap': obj('box', hm, self.head, loc=(0, 0.13, 0.15), scale=(0.15, 0.1, 0.015), rot=(-0.15, 0, 0), bevel=0.0)
            else: obj('torus', hm, self.head, loc=(0, -0.005, 0.135), scale=(0.1, 0.113, 0.1), minor=0.15)
        self.sh, self.el, self.hands = [], [], []
        sleeve = coat or top
        for sx in (-1, 1):
            a = empty(self.spine, (sx * (0.19 if she else 0.21), 0, 0.46)); a.rotation_mode = 'XYZ'
            obj('cone', sleeve, a, loc=(0, 0, -0.14), scale=(0.055, 0.055, 0.3), rot=(math.pi, 0, 0), verts=8, top=0.8)
            e = empty(a, (0, 0, -0.29)); e.rotation_mode = 'XYZ'
            obj('cone', sleeve if (coat or lk.get('long_sleeve')) else sk, e, loc=(0, 0, -0.12), scale=(0.044, 0.044, 0.25), rot=(math.pi, 0, 0), verts=8, top=0.8)
            hd = obj('ball', sk, e, loc=(0, 0.0, -0.27), scale=(0.042, 0.03, 0.058), seg=8, rings=5)
            self.sh.append(a); self.el.append(e); self.hands.append(hd)
        if lk.get('hood'):
            obj('ball', top, self.spine, loc=(0, -0.09, 0.56), scale=(0.15, 0.1, 0.1), seg=8, rings=5)
            obj('box', plain((0.9, 0.9, 0.88), rough=0.8), self.spine, loc=(0.05, 0.1, 0.4), scale=(0.01, 0.01, 0.16), bevel=0.0)
        if lk.get('bag') == 'case':
            cm = plain((0.06, 0.06, 0.07), rough=0.5)
            obj('ball', cm, self.spine, loc=(0, -0.19, 0.12), scale=(0.2, 0.08, 0.24), rot=(0, 0.25, 0), seg=10, rings=6)
            obj('box', cm, self.spine, loc=(0.08, -0.19, 0.62), scale=(0.09, 0.07, 0.6), rot=(0, 0.25, 0), bevel=0.0)
        if lk.get('bag') == 'back':
            bm = plain(lk['bagc'], rough=0.7)
            obj('box', bm, self.spine, loc=(0, -0.17, 0.3), scale=(0.28, 0.14, 0.36), bevel=0.05)
            for sx in (-1, 1): obj('box', bm, self.spine, loc=(sx * 0.1, 0.0, 0.42), scale=(0.035, 0.22, 0.02), rot=(0.3, 0, 0), bevel=0.0)
        elif lk.get('bag') == 'cross':
            bm = plain(lk['bagc'], rough=0.55)
            obj('box', bm, self.pelvis, loc=(-0.2, 0.03, 0.06), scale=(0.07, 0.2, 0.17), rot=(0, 0, 0.1), bevel=0.03)
            obj('box', bm, self.spine, loc=(0, 0, 0.27), scale=(0.02, 0.23, 0.62), rot=(0, -0.65, 0), bevel=0.0)
        self.ph = 0.0

    def set(self, pel=0.92, lean=0.0, hips=(0, 0), knees=(0, 0), sh=((0, 0), (0, 0)), el=(0.15, 0.15), head=(0, 0), twist=0.0, side=0.0):
        self.pelvis.location.z = pel; self.spine.rotation_euler = (lean, side, twist)
        for k in range(2):
            self.hip[k].rotation_euler = (hips[k], 0, 0); self.knee[k].rotation_euler = (knees[k], 0, 0)
            sx = (-1, 1)[k]; self.sh[k].rotation_euler = (sh[k][0], -sx * sh[k][1], 0); self.el[k].rotation_euler = (el[k], 0, 0)
        self.head.rotation_euler = (head[1], 0, head[0])

    def walk(self, ph, swing=1.0, arms=True):
        a = TAU * ph; hl = 0.42 * math.sin(a) * swing; hr = -hl
        kl = -0.08 - 0.65 * max(0.0, math.sin(a - 1.3)) * swing; kr = -0.08 - 0.65 * max(0.0, math.sin(a - 1.3 + math.pi)) * swing
        s_ = 0.32 * swing if arms else 0.0
        self.set(pel=0.92 + 0.018 * math.cos(2 * a), lean=0.04, hips=(hl, hr), knees=(kl, kr), sh=((-s_ * math.sin(a), 0.08), (s_ * math.sin(a), 0.08)), el=(0.25, 0.25), twist=0.06 * math.sin(a))

    def stand(self, t, ph=0.0, arms=None, head=(0, 0)):
        sw = 0.015 * math.sin(t * 1.3 + ph * 6)
        self.set(pel=0.92, lean=0.0, side=sw, hips=(0.02, -0.02), knees=(-0.04, -0.02), sh=arms or ((0.05, 0.1), (0.05, 0.1)), el=(0.2, 0.2), head=head)

    def sit(self, seat, t=0.0, ph=0.0, hands='knees', head=(0, 0)):
        """On a step, bench or ledge whose top is `seat` above the feet's level (the feet stay on the ground)."""
        k = max(0.15, min(0.9, seat + 0.02)); hip_ang = 1.45; knee = -(math.pi / 2 - math.acos(max(-1, min(1, (0.92 - 0.45 - 0.0) / 0.92))) * 0)
        # the shin hangs from the knee down to the ground: its angle from straight down
        drop = seat + 0.08                                         # pelvis height over the feet's level
        ang = math.acos(max(-1.0, min(1.0, (drop - 0.47 * 0.0) / 0.88))) if drop < 0.88 else 0.0
        arms = {'knees': ((0.75, 0.15), (0.75, 0.15)), 'back': ((-0.55, 0.15), (-0.55, 0.15)), 'lap': ((0.35, 0.05), (0.35, 0.05))}[hands]
        el = {'knees': (0.75, 0.75), 'back': (0.0, 0.0), 'lap': (1.2, 1.2)}[hands]
        self.set(pel=drop, lean=0.08 if hands != 'back' else -0.2, hips=(hip_ang, hip_ang), knees=(-hip_ang + 0.15, -hip_ang + 0.1), sh=arms, el=el, head=head,
                 side=0.01 * math.sin(t * 1.1 + ph * 5))

    def ground(self, t=0.0, ph=0.0, head=(0, 0)):
        """Sitting on the ground, legs out, leaning back on the hands."""
        self.set(pel=0.12, lean=-0.3, hips=(1.35, 1.2), knees=(-0.35, -0.7), sh=((-0.75, 0.25), (-0.75, 0.25)), el=(0.0, 0.0), head=head,
                 side=0.01 * math.sin(t * 1.1 + ph * 5))

    def rail(self, t, ph=0.0, head=(0, 0)):
        self.set(pel=0.92, lean=0.22, hips=(-0.06, 0.06), knees=(-0.05, -0.12), sh=((1.0, 0.25), (1.0, 0.25)), el=(1.2, 1.2), head=head, side=0.01 * math.sin(t + ph * 4))

    def dance(self, bp, ph=0.0, amt=1.0):
        h = math.sin(math.pi * min(1.0, ((bp + ph) % 1.0) / 0.5)) if ((bp + ph) % 1.0) < 0.5 else 0.0
        arm = 2.5 if ph > 0.5 else 1.2
        self.set(pel=0.86 + 0.06 * h * amt, lean=0.05, hips=(0.25, 0.1), knees=(-0.4 + 0.25 * h, -0.25 + 0.2 * h), sh=((arm + 0.2 * h, 0.35), (arm * 0.8 + 0.3 * h, 0.4)),
                 el=(0.5 - 0.3 * h, 0.7), head=(0.15 * math.sin(TAU * bp), 0.12 * h), side=0.12 * math.sin(math.pi * (bp + ph)))


def seat_people(r, spots, winter=False, s=(0.95, 1.05)):
    out = []
    for p, d in spots:
        c = Person(random_look(r, winter), r.uniform(*s)); c.root.location = p; face(c.root, d); out.append(c)
    return out


class Walker:
    """A person walking a straight line, wrapping round inside a span; phase follows the distance walked."""

    def __init__(self, person, a, b, speed, off=0.0):
        self.p = person; self.a = Vector(a); self.b = Vector(b); self.v = speed; self.off = off
        d = self.b - self.a; self.L = d.length; self.d = d.normalized()

    def tick(self, t):
        s = (self.off + self.v * t) % self.L
        pos = self.a + self.d * s; self.p.root.location = pos; face(self.p.root, self.d)
        self.p.walk(s / (1.35 * self.p.s))


def crowd_line(r, a, b, n, speed=(1.0, 1.5), lanes=(0.0,), winter=False, both=True):
    """n walkers along a..b (both ways), spread out."""
    out = []; a = Vector(a); b = Vector(b); side = (b - a).normalized().cross(UP)
    for k in range(n):
        ln = r.choice(lanes); fwd = (not both) or (k % 2 == 0)
        o = side * (ln + r.uniform(-0.3, 0.3))
        p = Person(random_look(r, winter), r.uniform(0.92, 1.06))
        out.append(Walker(p, (a + o) if fwd else (b + o), (b + o) if fwd else (a + o), r.uniform(*speed), r.uniform(0, (b - a).length)))
    return out


# ================================================================================================== props
def lamp(x, y, z=0.0, h=4.2, style='old', parent=None):
    e = empty(parent, (x, y, z)); iron = plain((0.06, 0.07, 0.07), rough=0.45, spec=0.5)
    obj('cyl', iron, e, loc=(0, 0, h / 2), scale=(0.06, 0.06, h), verts=8); obj('cyl', iron, e, loc=(0, 0, 0.2), scale=(0.13, 0.13, 0.4), verts=8)
    bulb = glow_mat((1.0, 0.72, 0.38), 9.0, key='bulb', lamp=True)
    if style == 'old':
        obj('cone', iron, e, loc=(0, 0, h + 0.1), scale=(0.22, 0.22, 0.25), verts=8, top=0.6); obj('ball', bulb, e, loc=(0, 0, h + 0.35), scale=(0.17, 0.17, 0.22), seg=10, rings=6)
        obj('cone', iron, e, loc=(0, 0, h + 0.6), scale=(0.22, 0.22, 0.18), verts=8, top=0.1)
    else:
        obj('box', iron, e, loc=(0, 0.6, h), scale=(0.08, 1.2, 0.08), bevel=0.0); obj('box', bulb, e, loc=(0, 1.15, h - 0.08), scale=(0.25, 0.5, 0.06), bevel=0.0)
    return e


def point(rgb, energy, loc, soft=0.3, parent=None):
    ld = bpy.data.lights.new('p', 'POINT'); ld.color = rgb; ld.energy = energy; ld.shadow_soft_size = soft
    o = bpy.data.objects.new('p', ld); bpy.context.scene.collection.objects.link(o); o.parent = parent; o.location = loc
    LIGHTS.append((ld, energy)); return o


def area(rgb, energy, loc, size, rot=(0, 0, 0)):
    ld = bpy.data.lights.new('a', 'AREA'); ld.color = rgb; ld.energy = energy; ld.size = size
    o = bpy.data.objects.new('a', ld); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    LIGHTS.append((ld, energy)); return o


AUTUMN = [(0.93, 0.48, 0.12), (0.86, 0.30, 0.10), (0.96, 0.70, 0.18), (0.70, 0.22, 0.10), (0.75, 0.55, 0.15)]
SUMMER = [(0.22, 0.42, 0.14), (0.30, 0.50, 0.16), (0.18, 0.35, 0.12), (0.38, 0.52, 0.18)]


def tree(r, x, y, z=0.0, s=1.0, cols=None, snow=False, bare=False):
    e = empty(None, (x, y, z)); bark = plain((0.22, 0.15, 0.10), rough=0.9)
    obj('cone', bark, e, loc=(0, 0, 1.6 * s), scale=(0.16 * s, 0.16 * s, 3.2 * s), verts=8, top=0.5)
    for k in range(3):
        a = k * TAU / 3 + r.uniform(-0.3, 0.3)
        obj('cone', bark, e, loc=(0.45 * s * math.cos(a), 0.45 * s * math.sin(a), 3.4 * s), scale=(0.07 * s, 0.07 * s, 1.4 * s), rot=(0.5 * math.sin(a), -0.5 * math.cos(a), 0), verts=6, top=0.4)
    crown = empty(e, (0, 0, 3.6 * s)); crown.rotation_mode = 'XYZ'
    if bare and not snow: return crown
    cols = cols or AUTUMN
    for k in range(r.randrange(6, 10)):
        col = r.choice(cols) if not snow else (0.93, 0.95, 1.0)
        m = noisy([(0.35, tuple(c * 0.62 for c in col)), (0.7, col)], scale=5, bump=0.6, rough=0.85, key=('leaf', col))
        a = r.uniform(0, TAU); d = r.uniform(0.2, 1.1) * s
        obj('ball', m, crown, loc=(d * math.cos(a), d * math.sin(a), r.uniform(-0.2, 1.6) * s), scale=(r.uniform(0.9, 1.35) * s,) * 3, seg=7, rings=5, smooth=False)
    return crown


def skyline(r, x0, x1, y0, depth, hmin=25, hmax=110, n=None, spire=True, palette=None):
    """A wall of towers with lit windows, a few with crowns or spires: the far side of the river."""
    pal = palette or [(0.55, 0.52, 0.5), (0.42, 0.44, 0.48), (0.6, 0.5, 0.42), (0.35, 0.36, 0.4), (0.68, 0.62, 0.55)]
    m = windows(pal, sp=2.6, fl=4.0, lit=0.45, key='sky')
    crown = plain((0.75, 0.72, 0.65), rough=0.4, spec=0.7)
    x = x0; out = []
    while x < x1:
        w = r.uniform(7, 16); h = r.uniform(hmin, hmax) * (1.0 - 0.45 * abs((x - (x0 + x1) / 2) / (x1 - x0)))
        y = y0 + r.uniform(0, depth)
        o = obj('box', m, None, loc=(x + w / 2, y, h / 2), scale=(w, r.uniform(8, 16), h), bevel=0.0); out.append(o)
        if r.random() < 0.3:                                     # set-backs
            h2 = h * r.uniform(0.15, 0.35); obj('box', m, None, loc=(x + w / 2, y, h + h2 / 2), scale=(w * 0.7, 8, h2), bevel=0.0)
            if spire and r.random() < 0.5: obj('cone', crown, None, loc=(x + w / 2, y, h + h2 + 5), scale=(w * 0.22, w * 0.22, 10), verts=8)
        x += w + r.uniform(0.5, 4)
    return out


def tall_one(x, y, h=180):
    """One very tall tower with a spire: the skyline's anchor (generic)."""
    m = windows([(0.5, 0.55, 0.62)], sp=2.6, fl=4.0, lit=0.4, key='tall', glass=(0.12, 0.16, 0.22))
    obj('box', m, None, loc=(x, y, h / 2), scale=(16, 16, h), bevel=0.0); obj('box', m, None, loc=(x, y, h + 6), scale=(11, 11, 12), bevel=0.0)
    obj('cyl', plain((0.8, 0.8, 0.82), rough=0.3, spec=0.8), None, loc=(x, y, h + 30), scale=(0.6, 0.6, 40), verts=8)
    obj('ball', glow_mat((1.0, 0.2, 0.15), 8.0, key='beacon', lamp=True), None, loc=(x, y, h + 50.5), scale=(0.8,) * 3, seg=8, rings=4)


def car(model, loc, heading, scale=1.45):
    rot = math.atan2(-heading[0], heading[1]) + math.pi
    return place('cars', model, loc, rot=rot, scale=scale)


class Traffic:
    """Cars along a lane (x), wrapping round; tail lights and head lights glow."""

    def __init__(self, r, y, v, n, span=(-60, 60), models=('taxi', 'sedan', 'taxi', 'suv', 'van', 'taxi', 'hatchback-sports', 'delivery', 'suv-luxury'), z=0.0):
        self.items = []; self.v = v; self.span = span
        tail = glow_mat((1.0, 0.08, 0.04), 6.0, key='tail', lamp=True); head = glow_mat((1.0, 0.92, 0.75), 12.0, key='head', lamp=True)
        L = span[1] - span[0]
        for k in range(n):
            x = span[0] + (k + r.uniform(0.1, 0.6)) * L / n
            root = car(r.choice(models), (x, y, z), (1 if v > 0 else -1, 0))
            if root is None: continue
            for sx in (-1, 1):
                obj('box', tail, root, loc=(sx * 0.5, -1.36, 0.55), scale=(0.18, 0.02, 0.08), bevel=0.0)
                obj('box', head, root, loc=(sx * 0.5, 1.36, 0.55), scale=(0.18, 0.02, 0.08), bevel=0.0)
                obj('cone', beam_mat(), root, loc=(sx * 0.5, 1.36 + 2.6, 0.45), scale=(0.9, 0.9, 5.2), rot=(math.pi / 2, 0, 0), verts=8, top=0.08)   # the beam, as PS2 games faked it
            self.items.append((root, x))

    def tick(self, t):
        L = self.span[1] - self.span[0]
        for root, x in self.items:
            root.location.x = self.span[0] + ((x + self.v * t) - self.span[0]) % L


def beam_mat():
    """A headlight beam: a cone of faint additive light (transparent + emission), brighter at night."""
    if ('beam',) in _K: return _K[('beam',)]
    m = bpy.data.materials.new('beam'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nt.nodes.new('ShaderNodeOutputMaterial'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (1.0, 0.9, 0.7, 1); em.inputs['Strength'].default_value = 0.1
    ad = nt.nodes.new('ShaderNodeAddShader'); L(tr.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); L(ad.outputs[0], out.inputs['Surface'])
    if hasattr(m, 'blend_method'): m.blend_method = 'BLEND'
    m['ps2'] = 1; LAMPS.append((em.inputs['Strength'], 0.1)); _K[('beam',)] = m; return m


class Rain:
    """Rain streaks in a box ahead of the camera, falling fast and slanting a little."""

    def __init__(self, r, lo, hi, n=500):
        m = plain((0.75, 0.8, 0.9), rough=0.4, emit=0.3, key=('rain',)); self.lo = Vector(lo); self.hi = Vector(hi); self.items = []
        for k in range(n): self.items.append((obj('box', m, None, scale=(0.012, 0.012, 0.55), rot=(0.12, 0, 0), bevel=0.0), Vector((r.random(), r.random(), r.random())), r.uniform(0.85, 1.15)))

    def tick(self, t):
        d = self.hi - self.lo
        for o, u, sp in self.items:
            z = (u.z - t * sp * 9.0 / max(1.0, d.z)) % 1.0
            o.location = (self.lo.x + d.x * u.x, self.lo.y + d.y * ((u.y + 0.1 * (1 - z)) % 1.0), self.lo.z + d.z * z)


class Birds:
    """Pigeons (or gulls) that sit, then take off and wheel round."""

    def __init__(self, r, centre, n, spread=3.0, gull=False, fly_at=0.0, height=6.0):
        self.items = []; col = (0.92, 0.92, 0.9) if gull else (0.36, 0.37, 0.42)
        m = plain(col, rough=0.7); wing = plain(tuple(c * 0.85 for c in col), rough=0.7)
        for k in range(n):
            e = empty(None); e.rotation_mode = 'XYZ'
            obj('ball', m, e, loc=(0, 0, 0.12), scale=(0.08, 0.15, 0.08), seg=8, rings=5); obj('ball', m, e, loc=(0, 0.12, 0.2), scale=(0.055,) * 3, seg=8, rings=4)
            ws = []
            for sx in (-1, 1):
                w = empty(e, (sx * 0.05, 0, 0.16)); w.rotation_mode = 'XYZ'; obj('box', wing, w, loc=(sx * 0.16, 0, 0), scale=(0.32, 0.12, 0.01), bevel=0.0); ws.append(w)
            p = Vector(centre) + Vector((r.uniform(-spread, spread), r.uniform(-spread, spread), 0))
            self.items.append((e, ws, p, r.uniform(0, TAU), r.uniform(0.8, 1.3), r.uniform(0, 0.6)))
        self.fly_at = fly_at; self.h = height; self.gull = gull

    def tick(self, t):
        for e, ws, p, ph, sp, dl in self.items:
            u = t - self.fly_at - dl
            if u < 0 and not self.gull:
                e.location = p; e.rotation_euler = (0, 0, ph + 0.3 * math.sin(t * 2 + ph))
                for w in ws: w.rotation_euler = (0, 0, 0)
                continue
            u = max(0.0, u) + (5.0 if self.gull else 0.0)
            a = ph + 0.35 * sp * u; R = 3 + 1.8 * u if not self.gull else 9
            e.location = p + Vector((R * math.cos(a) - 3 * math.cos(ph), R * math.sin(a) - 3 * math.sin(ph), min(self.h, 1.8 * u) + (0.0 if not self.gull else self.h)))
            e.rotation_euler = (0, 0, a + math.pi)
            f = 0.9 * math.sin(t * 22 * sp + ph)
            for k, w in enumerate(ws): w.rotation_euler = (0, (-1, 1)[k] * f, 0)


class Flakes:
    """Snow falling through a box in front of the camera (or leaves, in the fall)."""

    def __init__(self, r, lo, hi, n, leaves=False):
        self.items = []; self.lo = Vector(lo); self.hi = Vector(hi); self.leaves = leaves
        if leaves: ms = [plain(c, rough=0.7) for c in AUTUMN]
        else: ms = [plain((0.95, 0.96, 1.0), rough=0.5, emit=0.25, key=('flake',))]
        for k in range(n):
            o = obj('box' if leaves else 'ball', r.choice(ms), None, scale=((0.09, 0.07, 0.006) if leaves else (0.035,) * 3), seg=6, rings=3, bevel=0.0)
            self.items.append((o, Vector((r.random(), r.random(), r.random())), r.uniform(0.6, 1.4), r.uniform(0, TAU)))

    def tick(self, t):
        d = self.hi - self.lo
        for o, u, sp, ph in self.items:
            z = (u.z - t * sp * (0.12 if self.leaves else 0.16)) % 1.0
            o.location = (self.lo.x + d.x * ((u.x + 0.03 * math.sin(t * 1.3 + ph)) % 1.0), self.lo.y + d.y * u.y, self.lo.z + d.z * z)
            if self.leaves: o.rotation_euler = (t * 3 * sp + ph, t * 2 + ph, ph)


# ================================================================================================== times of day
TIMES = {
    #           sun elev, azimuth, energy, colour                sky horizon, mid, top                                    world, windows, lamps, lights, exposure
    'sunset': dict(elev=7, az=-60, sun=4.5, sc=(1.0, 0.52, 0.24), sky=((1.0, 0.50, 0.22), (0.92, 0.42, 0.40), (0.20, 0.22, 0.52)), bg=1.0, win=1.4, lamp=0.7, light=0.6, exp=0.1),
    'night':  dict(elev=30, az=40, sun=0.18, sc=(0.55, 0.65, 1.0), sky=((0.10, 0.12, 0.32), (0.035, 0.05, 0.17), (0.008, 0.012, 0.06)), bg=1.0, win=3.2, lamp=1.0, light=1.0, exp=0.45, moon=True),
    'snow':   dict(elev=25, az=30, sun=0.35, sc=(0.7, 0.8, 1.0), sky=((0.30, 0.30, 0.42), (0.12, 0.13, 0.24), (0.04, 0.05, 0.12)), bg=1.2, win=2.6, lamp=1.0, light=1.0, exp=0.45, snow=True),
    'fall':   dict(elev=16, az=-50, sun=4.8, sc=(1.0, 0.72, 0.42), sky=((1.0, 0.78, 0.52), (0.62, 0.70, 0.88), (0.28, 0.42, 0.78)), bg=1.0, win=0.25, lamp=0.15, light=0.25, exp=0.0, leaves=True),
}


def set_time(sc, name, face_az=None):
    T = TIMES[name]
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    h, m_, t_ = T['sky']
    sky = kit.ramp(nt, [(0.0, h), (0.12, m_), (0.45, t_)]); nt.links.new(sep.outputs['Z'], sky.inputs['Fac'])
    nt.links.new(sky.outputs['Color'], bg.inputs[0]); bg.inputs[1].default_value = T['bg']
    sd = bpy.data.lights.new('sun', 'SUN'); sd.energy = T['sun']; sd.angle = math.radians(2.0); sd.color = T['sc']
    so = bpy.data.objects.new('sun', sd); sc.collection.objects.link(so)
    az = math.radians(T['az'] if face_az is None else face_az)
    so.rotation_euler = (math.radians(90 - T['elev']), 0, az)
    for s_, w_ in GLOW: s_.default_value = T['win'] * w_
    for s_, w_ in LAMPS: s_.default_value = T['lamp'] * w_
    for ld, e in LIGHTS: ld.energy = e * T['light']
    return T


def moon(cam_dir, dist=400):
    pass


# ================================================================================================== the scenes
# Each scene: build(r, T) -> dict(shots={name: shot}, tick=fn(t, kick, bp), sun_az=deg, couple=(her, him))
# A shot: frm0, frm1, tgt0, tgt1 (Vectors), lens (mm), focus (a Vector, or 'her'/'him'), fstop.
SCENES = {}


def scene(name, boroughs, times=('sunset', 'night', 'snow', 'fall'), shots=('a',)):
    def deco(fn):
        SCENES[name] = dict(build=fn, boroughs=boroughs, times=times, shots=shots); return fn
    return deco


CAST = [random.Random(0)]   # the scene's own RNG for its lead pair (main sets it): a different cast in every scene


def couple(her_at, him_at, d):
    r = CAST[0]; a = random_look(r); a.update(she=True, style=r.choice(('braid', 'long', 'bun')), bag=r.choice(('cross', 'back', None)))
    b = random_look(r); b.update(she=False, style=r.choice(('short', 'cap', 'beanie')))
    her = Person(a, 0.96); him = Person(b, 1.03)
    her.root.location = her_at; him.root.location = him_at; face(her.root, d); face(him.root, d)
    return her, him


def ground(m, loc, size):
    return obj('box', m, None, loc=loc, scale=size, bevel=0.0)


def snowcap(T, loc, size):
    if T.get('snow'): obj('box', plain((0.9, 0.92, 0.98), rough=0.7, key=('snowcap',)), None, loc=loc, scale=size, bevel=0.0)


def busy(ws):
    def f(t):
        for w in ws: w.tick(t)
    return f


def rail_line(m, a, b, h=1.1, posts=2.0, parent=None, r_=0.03):
    a = Vector(a); b = Vector(b); d = b - a; L = d.length; n = max(1, int(L / posts))
    mid = (a + b) / 2; ang = math.atan2(d.y, d.x)
    obj('box', m, parent, loc=mid + Vector((0, 0, h)), scale=(L, 0.07, 0.07), rot=(0, 0, ang), bevel=0.0)
    obj('box', m, parent, loc=mid + Vector((0, 0, h * 0.5)), scale=(L, 0.04, 0.04), rot=(0, 0, ang), bevel=0.0)
    for k in range(n + 1):
        p = a + d * (k / n); obj('cyl', m, parent, loc=p + Vector((0, 0, h / 2)), scale=(r_, r_, h), verts=6)


def stick(m, a, b, rad):
    """A thin cylinder from a to b (cables, ladders, girders)."""
    a = Vector(a); b = Vector(b); d = b - a
    o = obj('cyl', m, None, loc=(a + b) / 2, scale=(rad, rad, d.length), verts=6)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y'); return o


# ---------------------------------------------------------------------------------------------- the bridge promenade
@scene('bridge', ('brooklyn', 'manhattan', 'mixed'), shots=('walk',))
def build_bridge(r, T):
    """The bridge's raised wooden walkway toward a stone tower with two pointed arches, the cables fanning down,
    the river below and the skyline beyond. The couple walks away from us hand in hand; joggers and walkers both ways."""
    wood = planks((0.52, 0.36, 0.22), (0.44, 0.30, 0.18), scale=1.2); stone = noisy([(0.3, (0.48, 0.40, 0.32)), (0.7, (0.62, 0.54, 0.44))], scale=3, bump=0.5, rough=0.9, key=('bstone',))
    iron = plain((0.18, 0.2, 0.2), rough=0.5, spec=0.4); cable = plain((0.32, 0.3, 0.28), rough=0.5)
    ground(wood, (0, 30, -0.05), (5.0, 120, 0.1))
    obj('box', plain((0.2, 0.18, 0.17), rough=0.8), None, loc=(0, 30, -0.6), scale=(5.4, 120, 1.0), bevel=0.0)
    for sx in (-1, 1): rail_line(iron, (sx * 2.5, -30, 0), (sx * 2.5, 90, 0), h=1.15, posts=2.4)
    for sx in (-1, 1): obj('box', plain((0.25, 0.24, 0.24), rough=0.8), None, loc=(sx * 7.0, 30, -1.4), scale=(7, 120, 0.4), bevel=0.0)     # the road decks either side, below
    snowcap(T, (0, 30, 0.0), (4.6, 120, 0.04))
    # the tower
    ty = 46.0; tw = 22.0; th = 52.0
    for x, w in ((-tw / 2 + 2.5, 5.0), (0, 4.0), (tw / 2 - 2.5, 5.0)):
        obj('box', stone, None, loc=(x, ty, th / 2 - 12), scale=(w, 7, th), bevel=0.15)
    obj('box', stone, None, loc=(0, ty, th - 12 - 5), scale=(tw, 7, 12), bevel=0.15)
    for sx in (-1, 1):                                          # the pointed arches: the openings close to a point under the top block
        cx = sx * (tw / 4 + 0.25)
        for s2 in (-1, 1): obj('box', stone, None, loc=(cx + s2 * 1.6, ty, th - 12 - 12.5), scale=(3.6, 6.8, 7.5), rot=(0, s2 * 0.62, 0), bevel=0.1)
    obj('box', stone, None, loc=(0, ty, th - 12 + 1.6), scale=(tw + 1.2, 7.6, 1.2), bevel=0.1)
    for k in range(4): obj('box', plain((0.06, 0.06, 0.07), rough=0.8), None, loc=(-7.5 + 5 * k, ty - 3.55, th - 15), scale=(1.2, 0.1, 3.5), bevel=0.0)  # little top windows
    # cables: the main cables sag to the deck from the tower tops; vertical suspenders; the diagonal stays fanning down
    top = th - 12
    for sx in (-1, 1):
        x = sx * 3.0; pts = []
        for k in range(26):
            u = k / 25.0; y = ty - u * 70; z = 1.4 + (top - 1.4) * (1 - u) ** 2.2; pts.append(Vector((x * (1 + 0.6 * u), y, z)))
        for a, b in zip(pts, pts[1:]): stick(cable, a, b, 0.16)
        for p in pts[1:]: stick(cable, (p.x, p.y, 1.15), p, 0.03)
        for k in range(14):
            y = ty - 4 - k * 4.4; stick(cable, (x * 0.85, ty - 2, top - 2), (sx * 2.6, y, 1.15), 0.035)
        for k in range(6):
            y = ty + 4 + k * 5; stick(cable, (x * 0.85, ty + 2, top - 2), (sx * 2.6, y, 1.15), 0.035)
    for k in range(10):
        x_ = (-1, 1)[k % 2] * 2.35; lamp(x_, -10 + k * 7.0, 0.0, h=3.6)
        if k < 7: point((1.0, 0.72, 0.42), 90, (x_ * 0.8, -10 + k * 7.0, 3.7), soft=0.4)
    # the river below and the skyline beyond
    ground(water(), (0, 150, -30), (900, 500, 0.1))
    skyline(r, -160, 160, 190, 80, hmin=25, hmax=120); tall_one(-35, 230, 170)
    skyline(r, -220, -40, 60, 40, hmin=8, hmax=30); skyline(r, 40, 220, 60, 40, hmin=8, hmax=30)
    her, him = couple(V(-0.32, 4.0, 0), V(0.32, 4.0, 0), (0, 1))
    ws = crowd_line(r, (-1.2, -20, 0), (-1.2, 80, 0), 14, lanes=(0.0, 0.7)) + crowd_line(r, (1.3, 80, 0), (1.3, -20, 0), 12, lanes=(0.0, -0.6))
    birds = Birds(r, (6, 30, 10), 8, spread=8, gull=True, height=8)
    snow = Flakes(r, (-6, 0, 0), (6, 30, 9), 260) if T.get('snow') else (Flakes(r, (-5, 0, 0), (5, 26, 7), 60, leaves=True) if T.get('leaves') else None)
    def tick(t, kick, bp):
        for w in ws: w.tick(t)
        birds.tick(t)
        if snow: snow.tick(t)
        sp = 1.15; d = 0.9 * t
        for k, c in enumerate((her, him)):
            c.root.location.y = 4.0 + d; c.walk((d / 1.35) + 0.5 * k, swing=0.8)
        her.sh[1].rotation_euler = (0.1, -0.35, 0); him.sh[0].rotation_euler = (0.1, 0.35, 0)            # hand in hand
        her.head.rotation_euler = (0, 0, -0.35 + 0.15 * math.sin(t * 0.8))
    def follow(a):
        y = 4.0 + 0.9 * a
        return y
    shots = {
        'walk': dict(frm0=V(0.5, -1.8, 1.3), frm1=V(0.35, -0.9, 1.4), tgt0=V(0, 30, 6), tgt1=V(0, 34, 9), lens=26, focus='him', fstop=2.0, follow=0.9),
        'rail': dict(frm0=V(-1.9, 5.0, 1.4), frm1=V(-1.7, 7.0, 1.5), tgt0=V(4, 30, 10), tgt1=V(3, 34, 12), lens=24, focus='him', fstop=2.4, follow=0.9),
    }
    return dict(shots=shots, tick=tick, couple=(her, him), sun_az=170)


# ---------------------------------------------------------------------------------------------- the brownstone stoop
def brownstone(r, x, w, h, lit, T, stoop=True, col=None):
    """A brownstone house front (facade at y = 6, facing -y) with tall windows, a cornice, and a stoop."""
    col = col or r.choice([(0.42, 0.25, 0.17), (0.48, 0.30, 0.20), (0.36, 0.22, 0.16), (0.55, 0.36, 0.24), (0.40, 0.20, 0.16)])
    st = noisy([(0.3, tuple(c * 0.8 for c in col)), (0.7, col)], scale=4, bump=0.4, rough=0.9, key=('brown', col))
    trim = plain((0.88, 0.84, 0.76), rough=0.6); dark = plain((0.08, 0.06, 0.05), rough=0.6)
    obj('box', st, None, loc=(x, 6 + 6, h / 2), scale=(w, 12, h), bevel=0.0)
    obj('box', plain((0.16, 0.10, 0.07), rough=0.6), None, loc=(x, 5.8, h + 0.3), scale=(w + 0.3, 0.9, 0.6), bevel=0.05)        # the cornice
    for k in range(int(w / 1.3)): obj('box', plain((0.16, 0.10, 0.07), rough=0.6), None, loc=(x - w / 2 + 0.65 + k * 1.3, 5.75, h - 0.15), scale=(0.18, 0.5, 0.4), bevel=0.0)
    door_x = x - w / 2 + 1.3
    inside = glow_mat((1.0, 0.70, 0.40), 2.6, key=('room', 0)); inside2 = glow_mat((1.0, 0.80, 0.55), 2.0, key=('room', 1))
    floors = [2.6 + 3.4 * k for k in range(int((h - 2) / 3.4))]
    for fz in floors:
        for k in range(3):
            wx = x - w / 2 + 2.6 + k * (w - 3.2) / 2.6
            if fz < 3 and abs(wx - door_x) < 1.2: continue
            m = room_mat(r.randrange(12)) if r.random() < lit else plain((0.05, 0.06, 0.08), rough=0.15, spec=0.8, key=('pane',))
            obj('box', trim, None, loc=(wx, 5.96, fz + 1.2), scale=(1.15, 0.12, 2.2), bevel=0.02)
            obj('box', m, None, loc=(wx, 5.92, fz + 1.2), scale=(0.95, 0.1, 2.0), bevel=0.0)
            obj('box', trim, None, loc=(wx, 5.88, fz + 1.2), scale=(0.95, 0.1, 0.06), bevel=0.0)
            obj('box', st, None, loc=(wx, 5.82, fz + 2.45), scale=(1.4, 0.3, 0.25), bevel=0.03)                       # the lintel
            obj('box', st, None, loc=(wx, 5.82, fz + 0.05), scale=(1.3, 0.3, 0.12), bevel=0.02)
    # the ground floor under the stoop, and the stoop: steps from the sidewalk up to the parlour door
    obj('box', dark, None, loc=(door_x + 2.2, 5.9, 0.8), scale=(1.0, 0.1, 1.2), bevel=0.0)
    if stoop:
        n = 9; top = 2.6
        for k in range(n):
            z = (k + 1) * top / n; y = 5.9 - (n - k) * 0.36
            obj('box', st, None, loc=(door_x, y, z / 2), scale=(1.9, 0.38, z), bevel=0.02)
            obj('box', st, None, loc=(door_x, y - 0.03, z - 0.03), scale=(1.96, 0.42, 0.06), bevel=0.01)
        iron = plain((0.05, 0.05, 0.05), rough=0.4, spec=0.5)
        for sx in (-1, 1):
            a = V(door_x + sx * 1.0, 5.9 - 0.36 * n, 0.0); b = V(door_x + sx * 1.0, 5.9, top)
            stick(iron, a + V(0, 0, 0.9), b + V(0, 0, 0.9), 0.03)
            for k in range(0, n + 1, 2):
                p = a.lerp(b, k / n); stick(iron, p, p + V(0, 0, 0.9), 0.015)
            obj('ball', iron, None, loc=a + V(0, 0, 0.95), scale=(0.07,) * 3, seg=8, rings=4)
        obj('box', plain((0.22, 0.12, 0.07), rough=0.5), None, loc=(door_x, 5.95, top + 1.35), scale=(1.3, 0.12, 2.5), bevel=0.02)       # the door
        obj('box', inside, None, loc=(door_x, 5.9, top + 2.85), scale=(1.3, 0.1, 0.45), bevel=0.0)                                  # its lit transom
        snowcap(T, (door_x, 5.9 - 0.36 * n / 2, top + 0.02), (1.9, 0.36 * n, 0.05))
    return door_x


@scene('stoop', ('brooklyn', 'bronx', 'staten', 'mixed'), shots=('stoop',))
def build_stoop(r, T):
    """A row of brownstones, the couple sitting on a stoop sharing something, neighbours walking past under the street
    trees, parked and passing cars, the windows lit."""
    walk = pix('sidewalk', size=1.6)
    ground(walk if not T.get('snow') else plain((0.88, 0.9, 0.96), rough=0.7), (0, 2.5, -0.05), (120, 7, 0.1))
    asph = wet((0.12, 0.12, 0.13), 'stoopst', 0.12) if T['win'] > 1 else pix('asphalt', size=4.0, rough=0.8)
    ground(asph, (0, -5.0, -0.2), (120, 8, 0.1)); obj('box', plain((0.55, 0.54, 0.52), rough=0.8), None, loc=(0, -1.0, -0.1), scale=(120, 0.2, 0.22), bevel=0.0)
    ground(walk, (0, -13, -0.05), (120, 8, 0.1))
    x = -30.0; doors = []
    while x < 30:
        w = r.uniform(6.0, 7.0); doors.append(brownstone(r, x + w / 2, w, r.uniform(13, 15), 0.55, T)); x += w
    for k in range(6):                                                                   # across the street: more houses, the camera's back
        pass
    crowns = []
    for k in range(-4, 5):
        tx = k * 7.5 + 2.0
        crowns.append(tree(r, tx, -0.2, 0, s=1.25, cols=AUTUMN if T['win'] < 2 or T.get('leaves') else SUMMER + AUTUMN[:2], snow=T.get('snow')))
        lamp(tx + 3.7, -0.5, 0, h=4.4, style='old')
    parked = [car(m, (x_, -2.2, -0.15), (1, 0)) for m, x_ in (('sedan', -14), ('taxi', -6.5), ('suv', 9), ('van', 16))]
    traffic = Traffic(r, -6.2, -8.0, 3, span=(-60, 60))
    d0 = min(doors, key=lambda d: abs(d - 1.0))
    # the couple on the stoop's fifth step, side by side, facing the street
    step = 5; top = 2.6; n = 9; sz = step * top / n; sy = 5.9 - (n - step + 0.5) * 0.36
    her, him = couple(V(d0 - 0.38, sy - 0.55, sz - 0.62), V(d0 + 0.38, sy - 0.55, sz - 0.62), (0, -1))
    feet_her = sz - 0.62
    ws = crowd_line(r, (-40, 1.6, 0), (40, 1.6, 0), 12, lanes=(0, 0.9)) + crowd_line(r, (-40, -13, 0), (40, -13, 0), 8, lanes=(0, 1))
    ppl_win = []
    snow = Flakes(r, (d0 - 8, -10, 0), (d0 + 8, 6, 10), 300) if T.get('snow') else (Flakes(r, (d0 - 7, -8, 0), (d0 + 7, 4, 7), 70, leaves=True) if T.get('leaves') else None)
    point((1.0, 0.7, 0.4), 120, (d0, 5.2, top + 3.2), soft=0.4); point((1.0, 0.6, 0.3), 260, (d0 - 3.0, -1.5, 4.5), soft=1.0)
    # street life (PS2 pass): the shed, bags at the curb, a hydrant, steam out of the street, the corner signs, more people
    shed(d0 - 22, d0 - 9, 2.6, lit=True); trash(r, d0 - 3.2, d0 - 0.8, -0.45, 6); trash(r, d0 + 4.5, d0 + 6.5, -0.45, 4); hydrant(d0 - 1.8, -0.55)
    a_, b_ = r.choice(STREETS); sign_post(d0 - 8.5, -0.6, a_, b_)
    EXTRA.append(Steam(r, (d0 - 4.0, -6.5, -0.15), 14, stack=True)); EXTRA.append(Traffic(r, -3.6, 9.0, 3, span=(-60, 60), models=('taxi', 'taxi', 'sedan', 'taxi')))
    EXTRA.extend(crowd_line(r, (d0 - 30, 0.9, 0), (d0 + 30, 0.9, 0), 8, lanes=(0, 0.5), winter=T.get('snow')))
    EXTRA.append(Birds(r, (d0 - 2.5, 0.6, 0), 6, spread=1.5, fly_at=2.0, height=5))
    def tick(t, kick, bp):
        for w in ws: w.tick(t)
        traffic.tick(t)
        if snow: snow.tick(t)
        for k, c in enumerate((her, him)):
            c.sit(0.62, t, k, hands='knees' if k == 0 else 'lap', head=((0.5 if k == 0 else -0.35) + 0.12 * math.sin(t * 0.6 + k), 0.05))
        her.spine.rotation_euler.y = -0.12
        for crown in crowns: crown.rotation_euler = (0.02 * math.sin(t * 1.1 + crown.location.x), 0, 0)
    shots = {'stoop': dict(frm0=V(d0 - 9.5, -4.8, 1.5), frm1=V(d0 - 5.5, -3.9, 1.7), tgt0=V(d0 + 0.6, 3.6, 2.4), tgt1=V(d0 + 0.5, 3.7, 2.5), lens=27, focus='her', fstop=2.4)}
    return dict(shots=shots, tick=tick, couple=(her, him), sun_az=-120)


# ---------------------------------------------------------------------------------------------- the rooftop
@scene('rooftop', ('brooklyn', 'queens', 'staten', 'mixed'), shots=('roof',))
def build_rooftop(r, T):
    """A tar roof with a water tower and string lights, friends standing round, the couple sitting on the parapet
    with their backs to us, the river and the whole skyline lit across it."""
    tar = noisy([(0.3, (0.16, 0.15, 0.15)), (0.7, (0.24, 0.22, 0.21))], scale=12, bump=0.2, rough=0.9, key=('tar',))
    brick = bricks((0.5, 0.24, 0.16), (0.42, 0.2, 0.13), (0.55, 0.5, 0.45), scale=1.8, rough=0.85, bump=0.4, coords='Object')
    ground(tar, (0, 0, 0.0), (24, 18, 0.04)); snowcap(T, (0, 0, 0.0), (24, 18, 0.04))
    obj('box', brick, None, loc=(0, 0, -6), scale=(24, 18, 12), bevel=0.0)
    for x, y, sx, sy in ((0, 9, 24, 0.4), (0, -9, 24, 0.4), (12, 0, 0.4, 18), (-12, 0, 0.4, 18)): obj('box', brick, None, loc=(x, y, 0.45), scale=(sx, sy, 0.9), bevel=0.0)
    obj('box', plain((0.55, 0.52, 0.48), rough=0.8), None, loc=(0, 9, 0.93), scale=(24.3, 0.55, 0.08), bevel=0.0)
    # the water tower: wooden staves, a conical roof, on steel legs
    wt = V(-7.5, 2.5, 0); woodt = planks((0.42, 0.30, 0.20), (0.36, 0.25, 0.17), scale=2.0); steel = plain((0.12, 0.12, 0.12), rough=0.5)
    for k in range(4):
        a = k * TAU / 4 + 0.4; stick(steel, wt + V(2.0 * math.cos(a), 2.0 * math.sin(a), 0), wt + V(1.7 * math.cos(a), 1.7 * math.sin(a), 4.2), 0.1)
    obj('cyl', woodt, None, loc=wt + V(0, 0, 6.8), scale=(2.3, 2.3, 5.2), verts=20)
    for z in (4.9, 6.2, 7.6, 8.9): obj('torus', steel, None, loc=wt + V(0, 0, z), scale=(2.33, 2.33, 2.0), minor=0.02)
    obj('cone', plain((0.2, 0.17, 0.15), rough=0.7), None, loc=wt + V(0, 0, 10.2), scale=(2.6, 2.6, 1.8), verts=20)
    # string lights from the water tower's legs to a pole by the parapet
    bulbs = glow_mat((1.0, 0.75, 0.42), 14.0, key='string', lamp=True); wire = plain((0.05, 0.05, 0.05), rough=0.5)
    for a, b in ((wt + V(1.5, 1.5, 3.8), V(-11, 7.5, 3.2)), (V(8, -2, 3.0), V(6, 7.5, 3.2))):   # none over the camera: a bulb 2 m from the lens is a white hexagon
        a = Vector(a); b = Vector(b)
        for k in range(18):
            u = k / 17; p = a.lerp(b, u) - V(0, 0, 0.9 * math.sin(math.pi * u)); obj('ball', bulbs, None, loc=p, scale=(0.07,) * 3, seg=6, rings=3)
    for p in (V(6, 7.5, 0), V(8, -2, 0), V(-11, 7.5, 0)): obj('cyl', wire, None, loc=p + V(0, 0, 1.6), scale=(0.05, 0.05, 3.2), verts=6)
    point((1.0, 0.72, 0.42), 220, (2, 3, 3.5), soft=1.5)
    # furniture: a bench, crates, plants, a cooler
    wood2 = planks((0.6, 0.42, 0.25), (0.52, 0.36, 0.2), scale=3)
    for x in (-3.5, 3.0):
        obj('box', wood2, None, loc=(x, 4.6, 0.45), scale=(2.2, 0.6, 0.08), bevel=0.02); obj('box', wood2, None, loc=(x, 4.6, 0.22), scale=(2.0, 0.5, 0.42), bevel=0.02)
    for k in range(6):
        p = V(r.choice((-1, 1)) * r.uniform(5, 10), r.choice((-7.5, 7.8)), 0); obj('cyl', plain((0.6, 0.32, 0.2), rough=0.8), None, loc=p + V(0, 0, 0.3), scale=(0.35, 0.35, 0.6), verts=10)
        obj('ball', noisy([(0.3, (0.12, 0.3, 0.1)), (0.7, (0.25, 0.45, 0.15))], scale=6, bump=0.5, key=('plant',)), None, loc=p + V(0, 0, 0.9), scale=(0.5, 0.5, 0.55), seg=8, rings=5, smooth=False)
    # the neighbourhood around: lower roofs with their own water towers, then the river and the skyline
    nb = windows([(0.5, 0.26, 0.18), (0.6, 0.45, 0.35), (0.42, 0.38, 0.35), (0.55, 0.3, 0.2)], sp=1.8, fl=3.2, lit=0.5, key='nb', brick=True)
    for k in range(26):
        x = r.uniform(-60, 60); y = r.uniform(12, 45)
        if abs(x) < 14 and y < 16: continue
        h = r.uniform(-10, 2); w = r.uniform(8, 14); obj('box', nb, None, loc=(x, y, h - 10), scale=(w, r.uniform(8, 14), 20), bevel=0.0)
        if r.random() < 0.35:
            obj('cyl', woodt, None, loc=(x, y, h + 3.2), scale=(1.5, 1.5, 3), verts=14); obj('cone', plain((0.2, 0.17, 0.15)), None, loc=(x, y, h + 5.4), scale=(1.7, 1.7, 1.3), verts=14)
            for q in range(4): stick(steel, (x + 1.2 * math.cos(q * 1.57), y + 1.2 * math.sin(q * 1.57), h), (x + 1.1 * math.cos(q * 1.57), y + 1.1 * math.sin(q * 1.57), 1.8 + h), 0.07)
    ground(water(), (0, 140, -14), (900, 180, 0.1))
    skyline(r, -220, 220, 300, 90, hmin=25, hmax=110); tall_one(25, 340, 170)
    her, him = couple(V(0.3, 8.75, 0.9), V(1.15, 8.75, 0.9), (0, 1))
    friends = seat_people(r, [(V(-4.5, 2.0, 0), (0.6, 1)), (V(-3.4, 1.6, 0), (-0.8, 0.5)), (V(4.8, 0.5, 0), (-1, 0.4)), (V(-1.2, -3.5, 0), (0.2, 1))])
    birds = Birds(r, (0, 90, 8), 6, spread=14, gull=True, height=14)   # far out over the river: close gulls blur into white blobs
    snow = Flakes(r, (-8, -6, 0), (8, 14, 9), 280) if T.get('snow') else None
    boat = empty(None, (0, 90, -13.9)); hull = plain((0.92, 0.9, 0.86), rough=0.4)
    obj('box', hull, boat, loc=(0, 0, 0.6), scale=(16, 4, 1.4), bevel=0.3); obj('box', glow_mat((1.0, 0.8, 0.5), 4.0, key='boatwin'), boat, loc=(0, 0, 1.8), scale=(12, 3.2, 1.2), bevel=0.0)
    obj('box', hull, boat, loc=(0, 0, 2.6), scale=(12.4, 3.4, 0.3), bevel=0.0)
    def tick(t, kick, bp):
        birds.tick(t)
        if snow: snow.tick(t)
        boat.location.x = -40 + 3.2 * t
        for k, c in enumerate((her, him)):
            c.sit(0.9, t, k, hands='back' if k == 0 else 'knees', head=((-0.25 if k == 0 else 0.3) + 0.1 * math.sin(t * 0.5 + k), -0.1))
        her.spine.rotation_euler.y = 0.18; her.head.rotation_euler.y = 0.25
        for k, f in enumerate(friends): f.stand(t, k, arms=((0.6, 0.1), (0.1, 0.1)), head=(0.4 * math.sin(t * 0.7 + k), 0))
        for f in friends: f.el[0].rotation_euler.x = 1.7
    shots = {'roof': dict(frm0=V(0.5, 3.6, 1.8), frm1=V(0.8, 5.2, 1.7), tgt0=V(0.0, 60, 3), tgt1=V(1.0, 60, 2.5), lens=26, focus='him', fstop=2.4)}
    return dict(shots=shots, tick=tick, couple=(her, him), sun_az=150)


# ---------------------------------------------------------------------------------------------- the boardwalk and the wheel
@scene('coney', ('brooklyn', 'mixed'), times=('sunset', 'night', 'fall'), shots=('wheel',))
def build_coney(r, T):
    """The boardwalk at the beach: a big lit wheel turning, a wooden coaster's lattice, a snack stand under a striped
    awning, people walking the boards, the sea behind; the couple on a bench facing the wheel."""
    wood = planks((0.55, 0.42, 0.30), (0.48, 0.36, 0.25), scale=1.0)
    ground(wood, (0, 0, -0.05), (140, 12, 0.1))
    sand = noisy([(0.3, (0.78, 0.64, 0.45)), (0.7, (0.88, 0.76, 0.56))], scale=2, bump=0.3, rough=0.95, key=('sand',))
    ground(sand, (0, -30, -1.2), (300, 50, 0.1)); ground(water((0.03, 0.08, 0.12), 0.06, 'sea', 4.0, 0.5), (0, -110, -1.3), (600, 120, 0.1))
    ground(plain((0.3, 0.28, 0.26), rough=0.85), (0, 40, -0.1), (300, 70, 0.1))
    iron = plain((0.85, 0.85, 0.82), rough=0.4, spec=0.5)
    for sx in (-1,): rail_line(iron, (-70, -6, 0), (70, -6, 0), h=1.0, posts=3.0)
    # the wheel (generic): two rims, spokes, cars hanging, lit bulbs round the rim; on an A-frame
    wc = V(-8, 26, 23); R = 20.0
    whe = empty(None, wc); whe.rotation_mode = 'XYZ'
    rim = plain((0.92, 0.9, 0.85), rough=0.35, spec=0.6)
    for dy in (-1.2, 1.2): obj('torus', rim, whe, loc=(0, dy, 0), scale=(R, R, R), rot=(math.pi / 2, 0, 0), minor=0.012)
    for dy in (-1.2, 1.2): obj('torus', rim, whe, loc=(0, dy, 0), scale=(R * 0.62, R * 0.62, R * 0.62), rot=(math.pi / 2, 0, 0), minor=0.015)
    bulbs = [glow_mat(c, 10.0, key=('wb', c), lamp=True) for c in ((1.0, 0.85, 0.5), (1.0, 0.3, 0.25), (0.4, 0.75, 1.0))]
    for k in range(16):
        a = k * TAU / 16
        for dy in (-1.2, 1.2):
            o = obj('box', rim, whe, loc=(0.5 * R * math.cos(a), dy, 0.5 * R * math.sin(a)), scale=(R, 0.12, 0.12), rot=(0, -a, 0), bevel=0.0)
    for k in range(64):
        a = k * TAU / 64
        for dy in (-1.25, 1.25): obj('ball', bulbs[(k // 4) % 3], whe, loc=(R * math.cos(a), dy, R * math.sin(a)), scale=(0.22,) * 3, seg=6, rings=3)
    cars = []; cm = [plain(c, rough=0.4) for c in ((0.85, 0.2, 0.2), (0.2, 0.45, 0.85), (0.95, 0.75, 0.15), (0.2, 0.65, 0.4))]
    for k in range(16):
        g = empty(None); g.rotation_mode = 'XYZ'; obj('box', cm[k % 4], g, loc=(0, 0, -1.5), scale=(1.8, 1.6, 1.4), bevel=0.2)
        obj('box', plain((0.9, 0.9, 0.9), rough=0.4), g, loc=(0, 0, -0.65), scale=(2.0, 1.8, 0.15), bevel=0.05); cars.append((g, k * TAU / 16))
    for sx in (-1, 1):
        for sy in (-1, 1): stick(rim, wc + V(0, sy * 1.2, 0), V(wc.x + sx * 11, wc.y + sy * 5, 0), 0.4)
    obj('cyl', rim, None, loc=wc, scale=(0.9, 0.9, 4.0), rot=(math.pi / 2, 0, 0), verts=12)
    # a wooden coaster's lattice to the right
    lat = plain((0.92, 0.9, 0.85), rough=0.6)
    for k in range(14):
        x = 18 + k * 3.0; h = 8 + 10 * math.sin(k * 0.45) ** 2
        for y in (24, 28): stick(lat, (x, y, 0), (x, y, h), 0.12)
        stick(lat, (x, 24, 0), (x + 3, 24, h), 0.08); stick(lat, (x, 28, h), (x + 3, 28, 0), 0.08)
        stick(plain((0.7, 0.15, 0.12), rough=0.5), (x, 26, h), (x + 3, 26, 8 + 10 * math.sin((k + 1) * 0.45) ** 2), 0.5)
    # the snack stand and stalls along the boardwalk's land side
    for k, x in enumerate((-30, -18, 8, 20, 34)):
        st = empty(None, (x, 8.0, 0)); col = [(0.85, 0.15, 0.12), (0.12, 0.35, 0.75), (0.95, 0.7, 0.1)][k % 3]
        obj('box', plain((0.9, 0.86, 0.78), rough=0.6), st, loc=(0, 1.2, 1.6), scale=(7, 3, 3.2), bevel=0.05)
        obj('box', glow_mat((1.0, 0.8, 0.5), 2.5, key=('stand', k)), st, loc=(0, -0.32, 1.5), scale=(6.0, 0.1, 1.4), bevel=0.0)
        for j in range(9): obj('box', plain(col if j % 2 else (0.95, 0.95, 0.92), rough=0.6), st, loc=(-3.1 + j * 0.78, -0.8, 3.0), scale=(0.78, 1.8, 0.08), rot=(0.35, 0, 0), bevel=0.0)
        point((1.0, 0.75, 0.45), 90, (x, 6.4, 2.6), soft=1.0)
    for k in range(8): lamp(-35 + k * 10, -5.6, 0, h=4.2)
    for k in range(3):
        obj('box', wood, None, loc=(-12 + 14 * k, -4.6, 0.45), scale=(2.2, 0.6, 0.08), bevel=0.02); obj('box', wood, None, loc=(-12 + 14 * k, -4.9, 0.85), scale=(2.2, 0.08, 0.5), bevel=0.02)
    her, him = couple(V(1.6, -4.55, 0), V(2.4, -4.55, 0), (0, 1))
    obj('box', wood, None, loc=(2.0, -4.6, 0.45), scale=(2.2, 0.6, 0.08), bevel=0.02); obj('box', wood, None, loc=(2.0, -4.95, 0.85), scale=(2.2, 0.08, 0.5), bevel=0.02)
    ws = crowd_line(r, (-50, -2.5, 0), (50, -2.5, 0), 14, lanes=(0, 1.2, 2.4)) + crowd_line(r, (-50, 3.5, 0), (50, 3.5, 0), 10, lanes=(0, 1))
    birds = Birds(r, (0, -12, 6), 7, spread=10, gull=True, height=9)
    def tick(t, kick, bp):
        for w in ws: w.tick(t)
        birds.tick(t)
        a = 0.06 * t; whe.rotation_euler = (0, a, 0)
        for g, a0 in cars:
            ang = a0 - a; g.location = wc + V(R * math.cos(ang), 0, R * math.sin(ang))
        for k, c in enumerate((her, him)): c.sit(0.45, t, k, hands='knees', head=((0.3 if k == 0 else -0.2) + 0.1 * math.sin(t * 0.5), 0.15))
        her.spine.rotation_euler.y = -0.15
    shots = {'wheel': dict(frm0=V(3.8, -10.5, 2.9), frm1=V(3.2, -9.6, 2.8), tgt0=V(-1, 26, 5.5), tgt1=V(-3, 26, 6.5), lens=22, focus='him', fstop=2.4)}
    return dict(shots=shots, tick=tick, couple=(her, him), sun_az=-150)


# ---------------------------------------------------------------------------------------------- the park, the bow bridge
@scene('park', ('manhattan', 'mixed'), shots=('pond',))
def build_park(r, T):
    """A pond in the park with a low cast-iron bridge curving over it, the trees on fire with autumn, rowboats, the
    towers rising over the treeline; the couple at the bridge's railing."""
    grass = noisy([(0.3, (0.22, 0.32, 0.12)), (0.7, (0.36, 0.44, 0.16))], scale=3, bump=0.3, rough=0.9, key=('grass',)) if not T.get('snow') else plain((0.88, 0.9, 0.96), rough=0.7)
    ground(water((0.05, 0.08, 0.06), 0.04, 'pond', 5.0, 0.25), (0, 30, -0.6), (200, 80, 0.1))
    ground(grass, (0, -14, -0.1), (200, 14, 0.4)); ground(grass, (0, 70, -0.1), (200, 20, 0.4))
    for k in range(40):                                                                # the far shore's rocks
        obj('ball', noisy([(0.3, (0.4, 0.38, 0.36)), (0.7, (0.55, 0.52, 0.5))], scale=2, bump=0.6, key=('rock',)), None, loc=(r.uniform(-60, 60), r.uniform(58, 61), -0.4), scale=(r.uniform(1, 2.5), 1.4, r.uniform(0.6, 1.2)), seg=7, rings=4, smooth=False)
    # the bridge: a shallow arch from shore to shore across x, cast-iron sides with a pattern of rings, a plank deck
    cream = plain((0.88, 0.85, 0.76), rough=0.45, spec=0.5); deck = planks((0.45, 0.32, 0.22), (0.4, 0.28, 0.2), scale=1.5)
    by = 30.0; span = 40.0; rise = 3.2; N = 40
    pts = [V(-span / 2 + span * k / N, by, rise * math.sin(math.pi * k / N)) for k in range(N + 1)]
    for a, b in zip(pts, pts[1:]):
        m = (a + b) / 2; d = b - a; ang = math.atan2(d.z, d.x)
        obj('box', deck, None, loc=m, scale=(d.length + 0.02, 4.2, 0.2), rot=(0, -ang, 0), bevel=0.0)
        for sy in (-1, 1):
            obj('box', cream, None, loc=m + V(0, sy * 2.15, -0.45), scale=(d.length + 0.02, 0.2, 0.75), rot=(0, -ang, 0), bevel=0.0)       # the iron girder face
            obj('box', cream, None, loc=m + V(0, sy * 2.15, 1.05), scale=(d.length + 0.02, 0.12, 0.1), rot=(0, -ang, 0), bevel=0.0)          # the top rail
    for k in range(0, N + 1):
        p = pts[k]
        for sy in (-1, 1):
            obj('torus', cream, None, loc=p + V(0, sy * 2.15, 0.55), scale=(0.38, 0.38, 0.38), rot=(math.pi / 2, 0, 0), minor=0.12)
    for k in range(0, N + 1, 8):
        for sy in (-1, 1):
            obj('cyl', cream, None, loc=pts[k] + V(0, sy * 2.2, 1.4), scale=(0.08, 0.08, 1.0), verts=8); obj('cone', plain((0.3, 0.42, 0.25), rough=0.6), None, loc=pts[k] + V(0, sy * 2.3, 1.2), scale=(0.35, 0.35, 0.5), verts=8, top=1.4)
    for sx in (-1, 1): obj('box', noisy([(0.3, (0.42, 0.38, 0.34)), (0.7, (0.55, 0.5, 0.45))], scale=3, bump=0.5, key=('abut',)), None, loc=(sx * (span / 2 + 2), by, -0.2), scale=(5, 6, 1.5), bevel=0.1)
    # trees, autumn, both shores, and the towers over them
    snow = T.get('snow')
    for k in range(60):
        x = r.uniform(-80, 80); y = r.choice((r.uniform(62, 90), r.uniform(62, 90), r.uniform(-20, -9)))
        if y < 0 and abs(x + 11) < 6: continue
        tree(r, x, y, 0, s=r.uniform(2.6, 3.8), cols=AUTUMN if not T.get('leaves') or True else AUTUMN, snow=snow)
    skyline(r, -200, 200, 230, 60, hmin=40, hmax=110, palette=[(0.62, 0.58, 0.52), (0.5, 0.5, 0.52), (0.7, 0.62, 0.5)])
    for k in range(6): lamp(-4 + k * 7, -7, 0, h=3.8)
    # rowboats on the pond
    boats = []; hull = plain((0.25, 0.45, 0.35), rough=0.5); inner = plain((0.6, 0.45, 0.3), rough=0.6)
    for k in range(4):
        b = empty(None); obj('ball', hull, b, loc=(0, 0, 0), scale=(0.9, 2.2, 0.45), seg=12, rings=6); obj('box', inner, b, loc=(0, 0, 0.25), scale=(1.4, 2.6, 0.05), bevel=0.0)
        p = Person(random_look(r), 0.95, b); p.root.location = (0, 0.3, 0.05); p.sit(0.25)
        oar = [stick(plain((0.5, 0.35, 0.2), rough=0.6), (0, 0, 0), (0, 0, 1), 0.04) for _ in range(2)]
        for o in oar: o.parent = b
        boats.append((b, p, oar, V(r.uniform(-25, 25), r.uniform(18, 50), -0.45), r.uniform(0, TAU), r.choice((-1, 1))))
    her, him = couple(V(-1.0, by - 1.3, rise), V(-0.2, by - 1.3, rise), (0, -1))
    on_bridge = [Walker(Person(random_look(r), r.uniform(0.92, 1.05)), (-span / 2 - 4, by + o, 0), (span / 2 + 4, by + o, 0), r.uniform(0.9, 1.3), r.uniform(0, 40)) for o in (-1.0, 0.8, 0.2)]
    ws = crowd_line(r, (-50, -6, 0), (50, -6, 0), 10, lanes=(0, 1.0))
    birds = Birds(r, (5, 20, 0), 6, spread=6, gull=False, fly_at=2.0, height=5)
    fl = Flakes(r, (-10, 10, 0), (10, 30, 9), 90 if not snow else 300, leaves=not snow)
    def tick(t, kick, bp):
        for w in ws + on_bridge:
            w.tick(t)
            x = w.p.root.location.x
            if abs(x) < span / 2 and w in on_bridge: w.p.root.location.z = rise * math.sin(math.pi * (x + span / 2) / span) + 0.1
        birds.tick(t); fl.tick(t)
        for b, p, oar, c0, ph, dr in boats:
            a = ph + dr * 0.03 * t; b.location = c0 + V(6 * math.cos(a), 3 * math.sin(a), 0); face(b, (-math.sin(a) * dr, math.cos(a) * dr * 0.5))
            st = math.sin(t * 2.2 + ph)
            for k, o in enumerate(oar):
                sx = (-1, 1)[k]; o.location = (sx * 0.9, 0.2 + 0.4 * st, 0.3); o.rotation_mode = 'XYZ'; o.rotation_euler = (0.3 * st, sx * 1.2, 0); o.scale.z = 2.6
            p.set(pel=0.3, lean=0.15 * st, hips=(1.45, 1.45), knees=(-1.2, -1.2), sh=((1.0 + 0.4 * st, 0.4), (1.0 + 0.4 * st, 0.4)), el=(0.4, 0.4))
        for k, c in enumerate((her, him)): c.rail(t, k, head=((0.25 if k == 0 else -0.15) + 0.1 * math.sin(t * 0.6), 0))
        her.spine.rotation_euler.y = -0.1
    shots = {'pond': dict(frm0=V(-12, 8.0, 1.6), frm1=V(-10, 10.0, 2.0), tgt0=V(-1, by, 3.0), tgt1=V(-0.5, by, 3.4), lens=40, focus='her', fstop=2.8)}
    return dict(shots=shots, tick=tick, couple=(her, him), sun_az=-160)


# ---------------------------------------------------------------------------------------------- the lit square
@scene('times', ('manhattan', 'mixed'), times=('night', 'snow', 'sunset'), shots=('square',))
def build_times(r, T):
    """The bright square at night: towers wrapped in huge glowing screens (colour only, no words, no logos), red glass
    steps, a dense crowd, cabs crawling through; the couple walking into it."""
    pave = wet((0.2, 0.19, 0.2), 'sq', 0.1)
    ground(pave, (0, 30, -0.05), (60, 140, 0.1))
    asph = wet((0.1, 0.1, 0.11), 'sqst', 0.08)
    for x in (-10, 10): ground(asph, (x, 30, -0.04), (8, 140, 0.1))
    fac = windows([(0.3, 0.3, 0.32), (0.4, 0.36, 0.34), (0.25, 0.26, 0.3)], sp=2.4, fl=3.6, lit=0.5, key='mid')
    k = 0
    for sx in (-1, 1):
        y = -5.0
        while y < 120:
            w = r.uniform(12, 20); h = r.uniform(50, 120); x = sx * (22 + w / 2 * 0)
            obj('box', fac, None, loc=(sx * 26, y + w / 2, h / 2), scale=(16, w, h), bevel=0.0)
            for j in range(r.randrange(1, 4)):                       # screens on the face toward the square
                sh = r.uniform(6, 16); sz = r.uniform(4, 30)
                obj('box', screen_mat(r.randrange(999), ('sc', k)), None, loc=(sx * 17.9, y + w / 2, sz + sh / 2), scale=(0.3, w * r.uniform(0.6, 0.95), sh), bevel=0.0); k += 1
            y += w + 0.5
    for k2 in range(4):                                                  # the far end: a tower with a tall screen, the square's head
        obj('box', fac, None, loc=(-12 + k2 * 8, 128, 50), scale=(8, 10, 100), bevel=0.0)
        obj('box', screen_mat(r.randrange(999), ('end', k2)), None, loc=(-12 + k2 * 8, 122.8, 20 + 6 * k2), scale=(7, 0.3, 18), bevel=0.0); k += 1
    # the red steps
    red = plain((0.85, 0.08, 0.06), rough=0.15, emit=1.2, key=('redsteps',))
    for k2 in range(10): obj('box', red, None, loc=(0, 52 + k2 * 0.6, 0.15 + k2 * 0.3), scale=(10, 0.6, 0.3), bevel=0.0)
    obj('box', red, None, loc=(0, 55, 1.5), scale=(10, 6, 3), bevel=0.0) if False else None
    for k2 in range(16): Person(random_look(r), r.uniform(0.95, 1.03)).sit(0.3) if False else None
    sitters = seat_people(r, [(V(r.uniform(-4.5, 4.5), 52 + j * 0.6 + 0.3, 0.3 + j * 0.3), (0, -1)) for j in range(1, 9) for _ in range(2)])
    ws = []
    for k2 in range(70):
        x = r.uniform(-5.5, 5.5); a = V(x, -10, 0); b = V(x, 50, 0)
        p = Person(random_look(r, T.get('snow')), r.uniform(0.92, 1.06)); fwd = k2 % 2
        ws.append(Walker(p, a if fwd else b, b if fwd else a, r.uniform(0.6, 1.3), r.uniform(0, 60)))
    standers = seat_people(r, [(V(r.uniform(-6, 6), r.uniform(10, 48), 0), (r.uniform(-1, 1), r.uniform(-1, 1))) for _ in range(20)], winter=T.get('snow'))
    traffic = [Traffic(r, 0, 3.0, 4, span=(-10, 130)), Traffic(r, 0, -2.5, 4, span=(-10, 130))]
    for tr, x in zip(traffic, (-10.5, 9.5)):
        for root, _ in tr.items: root.location.x = x; root.rotation_euler.z = 0 if tr.v > 0 else math.pi
    her, him = couple(V(-0.4, 2.0, 0), V(0.4, 2.0, 0), (0, 1))
    snow = Flakes(r, (-8, 0, 0), (8, 25, 10), 300) if T.get('snow') else None
    point((1.0, 0.5, 0.7), 900, (-12, 25, 12), soft=4); point((0.5, 0.7, 1.0), 900, (12, 40, 12), soft=4); point((1.0, 0.75, 0.4), 700, (0, 10, 10), soft=4)
    def tick(t, kick, bp):
        for w in ws: w.tick(t)
        for tr in traffic:
            for root, y0 in tr.items: root.location.y = -10 + ((y0 + 10 + tr.v * t) % 140)
        for k2, s in enumerate(standers): s.stand(t, k2, arms=((0.9, 0.1), (0.1, 0.1)) if k2 % 3 == 0 else None, head=(0.3 * math.sin(t + k2), 0.35 if k2 % 3 == 0 else 0.1))
        for s in sitters: s.sit(0.3, t, 0)
        if snow: snow.tick(t)
        d = 0.8 * t
        for k2, c in enumerate((her, him)): c.root.location.y = 2.0 + d; c.walk(d / 1.35 + 0.5 * k2, swing=0.8)
        her.sh[1].rotation_euler = (0.1, -0.35, 0); him.sh[0].rotation_euler = (0.1, 0.35, 0)
        her.head.rotation_euler = (0.35, 0, 0.3 * math.sin(t * 0.5))
    shots = {'square': dict(frm0=V(1.0, -3.2, 1.2), frm1=V(0.8, -2.2, 1.3), tgt0=V(-2, 40, 14), tgt1=V(-1, 44, 16), lens=22, focus='him', fstop=2.0, follow=0.8)}
    return dict(shots=shots, tick=tick, couple=(her, him), sun_az=0)


# ---------------------------------------------------------------------------------------------- a slice counter
def slice_(parent, loc, rot=(0, 0, 0)):
    e = empty(parent, loc); e.rotation_mode = 'XYZ'; e.rotation_euler = rot
    obj('cone', plain((0.98, 0.78, 0.35), rough=0.6), e, loc=(0, 0.12, 0), scale=(0.18, 0.18, 0.015), rot=(0, 0, 0), verts=3, smooth=False)
    obj('box', plain((0.78, 0.5, 0.25), rough=0.7), e, loc=(0, -0.03, 0.005), scale=(0.2, 0.04, 0.035), bevel=0.0)
    for k in range(3): obj('cyl', plain((0.7, 0.15, 0.1), rough=0.5), e, loc=(-0.05 + 0.05 * k, 0.07 + 0.04 * (k % 2), 0.012), scale=(0.025, 0.025, 0.006), verts=8)
    return e


@scene('pizza', ('manhattan', 'brooklyn', 'bronx', 'queens', 'staten', 'mixed'), shots=('counter',))
def build_pizza(r, T):
    """Inside a slice shop late: the counter with whole pies under glass, the oven glowing, the guy at the counter,
    people at the standing ledge by the window, the street outside; the couple at the ledge with slices."""
    tile = pix('tile', size=1.2, rough=0.3)
    floor = bricks((0.55, 0.15, 0.12), (0.85, 0.82, 0.78), (0.4, 0.4, 0.4), scale=1.2, rough=0.5, bump=0.1, coords='Object')
    ground(floor, (0, 4, -0.05), (10, 12, 0.1)); obj('box', tile, None, loc=(0, 10, 1.6), scale=(10, 0.2, 3.2), bevel=0.0)
    obj('box', plain((0.92, 0.9, 0.85), rough=0.8), None, loc=(0, 4, 3.2), scale=(10, 12, 0.1), bevel=0.0)
    for sx in (-1, 1): obj('box', tile, None, loc=(sx * 5, 4, 1.6), scale=(0.2, 12, 3.2), bevel=0.0)
    for k in range(3): obj('box', glow_mat((1.0, 0.86, 0.65), 6.0, key='tube'), None, loc=(0, 1 + 3 * k, 3.12), scale=(3, 0.25, 0.05), bevel=0.0)
    area((1.0, 0.82, 0.6), 280, (0, 4, 3.0), 5.0)
    # the counter: steel base, glass, pies on trays
    steel = plain((0.6, 0.6, 0.62), rough=0.3, spec=0.8)
    obj('box', steel, None, loc=(0, 7.2, 0.55), scale=(7, 1.0, 1.1), bevel=0.02); obj('box', plain((0.85, 0.9, 0.92), rough=0.05, spec=1.0, key=('glass2',)), None, loc=(0, 7.0, 1.35), scale=(7, 0.06, 0.5), rot=(0.5, 0, 0), bevel=0.0)
    for k in range(4):
        p = V(-2.4 + k * 1.6, 7.3, 1.13); obj('cyl', steel, None, loc=p, scale=(0.62, 0.62, 0.02), verts=20)
        obj('cyl', plain((0.95, 0.78, 0.38), rough=0.6), None, loc=p + V(0, 0, 0.03), scale=(0.55, 0.55, 0.03), verts=20)
        obj('torus', plain((0.78, 0.5, 0.25), rough=0.7), None, loc=p + V(0, 0, 0.04), scale=(0.56, 0.56, 0.4), minor=0.08)
        for j in range(8): obj('cyl', plain((0.7, 0.15, 0.1), rough=0.5), None, loc=p + V(0.32 * math.cos(j * 0.8 + k), 0.32 * math.sin(j * 0.8 + k), 0.05), scale=(0.07, 0.07, 0.01), verts=8)
    oven = empty(None, (2.6, 9.4, 0)); obj('box', steel, oven, loc=(0, 0, 1.1), scale=(2.6, 1.0, 1.4), bevel=0.03)
    for z in (0.8, 1.45): obj('box', glow_mat((1.0, 0.45, 0.12), 6.0, key='oven', lamp=True), oven, loc=(0, -0.51, z), scale=(2.0, 0.02, 0.18), bevel=0.0)
    point((1.0, 0.5, 0.2), 60, (2.6, 8.6, 1.2), soft=0.5)
    for k in range(6): obj('box', plain(r.choice([(0.85, 0.2, 0.15), (0.15, 0.5, 0.3), (0.95, 0.85, 0.3), (0.95, 0.95, 0.9)]), rough=0.6), None, loc=(-3.6 + k * 0.9, 9.85, 2.5), scale=(0.75, 0.05, 0.55), bevel=0.0)   # menu boards, no words
    for k in range(8): obj('cyl', plain(r.choice([(0.8, 0.1, 0.1), (0.1, 0.3, 0.7), (0.9, 0.6, 0.1)]), rough=0.3), None, loc=(-4.4 + 0.25 * (k % 4), 9.6 - 0.25 * (k // 4), 1.15), scale=(0.08, 0.08, 0.3), verts=8)
    obj('box', steel, None, loc=(-4.0, 9.6, 0.5), scale=(1.4, 0.6, 1.0), bevel=0.02)
    cook = Person(dict(skin=(0.72, 0.5, 0.36), hair=(0.1, 0.08, 0.06), style='cap', hat=(0.95, 0.95, 0.95), top=(0.95, 0.95, 0.95), pants=(0.1, 0.1, 0.1), shoes=(0.1, 0.1, 0.1), she=False, wide=False, coat=None, bag=None, bagc=(0, 0, 0)), 1.0)
    cook.root.location = (-0.8, 8.2, 0); face(cook.root, (0, -1)); obj('box', plain((0.97, 0.97, 0.97), rough=0.8), cook.spine, loc=(0, 0.11, 0.0), scale=(0.3, 0.02, 0.6), bevel=0.0)
    paddle = slice_(cook.hands[0], (0, 0.0, -0.05), (math.pi / 2, 0, 0))
    # the window ledge at the front, the street outside
    obj('box', plain((0.5, 0.32, 0.2), rough=0.4), None, loc=(0, -1.6, 1.1), scale=(9, 0.5, 0.06), bevel=0.01)
    obj('box', plain((0.08, 0.08, 0.09), rough=0.4), None, loc=(0, -1.95, 2.95), scale=(10, 0.15, 0.5), bevel=0.0)
    for x in (-5, -1.7, 1.7, 5): obj('box', plain((0.08, 0.08, 0.09), rough=0.4), None, loc=(x, -1.95, 1.6), scale=(0.15, 0.15, 3.2), bevel=0.0)
    obj('box', plain((0.08, 0.08, 0.09), rough=0.4), None, loc=(0, -1.95, 0.5), scale=(10, 0.15, 1.0), bevel=0.0)
    ground(wet((0.16, 0.16, 0.17), 'pzst', 0.12), (0, -9, -0.15), (80, 10, 0.1))
    shops = windows([(0.5, 0.26, 0.18), (0.6, 0.45, 0.35), (0.42, 0.38, 0.35)], sp=1.8, fl=3.2, lit=0.6, key='nb2', brick=True)
    for k in range(8): obj('box', shops, None, loc=(-28 + k * 8, -18, 9), scale=(7.8, 6, 18), bevel=0.0)
    for k in range(6): lamp(-20 + 8 * k, -12.5, 0, h=4.0, style='modern')
    traffic = Traffic(r, -8.0, 6.0, 3, span=(-40, 40)); traffic2 = Traffic(r, -10.5, -5.0, 3, span=(-40, 40))
    out = crowd_line(r, (-30, -3.2, 0), (30, -3.2, 0), 8, lanes=(0, 0.5), winter=T.get('snow'))
    her, him = couple(V(-0.42, -1.05, 0), V(0.42, -1.05, 0), (1, -0.15)); face(him.root, (-1, -0.15))
    sl = [slice_(her.hands[1], (0, 0.08, -0.06), (math.pi / 2 - 0.4, 0, 0)), slice_(him.hands[1], (0, 0.08, -0.06), (math.pi / 2 - 0.4, 0, 0))]
    eaters = seat_people(r, [(V(-3.2, -1.1, 0), (0, -1)), (V(3.4, -1.1, 0), (0.3, -1)), (V(1.8, 5.8, 0), (0, 1)), (V(-2.2, 6.0, 0), (0.2, 1))])
    snow = Flakes(r, (-10, -12, 0), (10, -3, 8), 220) if T.get('snow') else None
    def tick(t, kick, bp):
        for w in out: w.tick(t)
        traffic.tick(t); traffic2.tick(t)
        if snow: snow.tick(t)
        cook.stand(t, 0, arms=((0.9, 0.1), (0.3, 0.1)), head=(0.2 * math.sin(t * 0.8), 0.1))
        for k, c in enumerate((her, him)):
            bite = 0.5 + 0.5 * math.sin(t * 1.4 + 2 * k)
            c.stand(t, k, arms=((0.3, 0.12), (0.9 + 0.5 * bite, 0.1)), head=(0.1 * math.sin(t * 0.7 + k), 0.05 + 0.1 * bite))
            c.el[1].rotation_euler.x = 1.4 + 0.6 * bite
        for k, e in enumerate(eaters): e.stand(t, k + 2, arms=((0.2, 0.1), (1.6, 0.1)), head=(0.2 * math.sin(t + k), 0.1)); e.el[1].rotation_euler.x = 1.8
    shots = {'counter': dict(frm0=V(-2.0, -4.8, 1.65), frm1=V(-1.3, -4.3, 1.6), tgt0=V(0.4, 2.0, 1.5), tgt1=V(0.2, 2.0, 1.5), lens=28, focus='her', fstop=2.0)}
    return dict(shots=shots, tick=tick, couple=(her, him), sun_az=60)


# ---------------------------------------------------------------------------------------------- the bodega and its cat
def cat(loc, d, col=(0.85, 0.55, 0.25)):
    e = empty(None, loc); face(e, d); fur = noisy([(0.3, tuple(c * 0.7 for c in col)), (0.7, col)], scale=20, bump=0.3, rough=0.9, key=('fur', col))
    obj('ball', fur, e, loc=(0, -0.05, 0.16), scale=(0.13, 0.2, 0.15), seg=12, rings=6)
    obj('ball', fur, e, loc=(0, 0.12, 0.33), scale=(0.1, 0.09, 0.09), seg=12, rings=6)
    for sx in (-1, 1): obj('cone', fur, e, loc=(sx * 0.055, 0.12, 0.42), scale=(0.035, 0.025, 0.06), verts=4)
    for sx in (-1, 1): obj('ball', plain((0.35, 0.6, 0.15), rough=0.2, emit=0.5), e, loc=(sx * 0.035, 0.2, 0.34), scale=(0.015, 0.008, 0.012), seg=6, rings=3)
    tail = [obj('ball', fur, e, loc=(0.06 * math.sin(k * 0.6), -0.22 - 0.05 * k, 0.05 + 0.02 * k), scale=(0.03,) * 3, seg=6, rings=3) for k in range(7)]
    return e, tail


@scene('bodega', ('brooklyn', 'bronx', 'queens', 'manhattan', 'staten', 'mixed'), shots=('corner',))
def build_bodega(r, T):
    """A corner store at night: the awning, the lit window stacked with goods, buckets of flowers and crates of fruit
    on the sidewalk, the store's cat sitting on a stack of crates in the doorway; the couple stopping for flowers."""
    walk = pix('sidewalk', size=1.6)
    ground(walk if not T.get('snow') else plain((0.86, 0.88, 0.95), rough=0.6), (0, 2.5, -0.05), (60, 7, 0.1))
    ground(wet((0.1, 0.1, 0.11), 'bdst', 0.06), (0, -5.0, -0.2), (60, 8, 0.1)); obj('box', plain((0.5, 0.5, 0.48), rough=0.8), None, loc=(0, -1.0, -0.1), scale=(60, 0.2, 0.22), bevel=0.0)
    brick = windows([(0.45, 0.2, 0.14), (0.52, 0.26, 0.18), (0.38, 0.2, 0.16)], sp=1.8, fl=3.2, lit=0.55, key='bod', brick=True)
    for k in range(-3, 4):
        if k == 0: continue
        obj('box', brick, None, loc=(k * 9, 12, 9), scale=(9, 12, 18), bevel=0.0)
    obj('box', brick, None, loc=(0, 12, 12), scale=(9, 12, 18), bevel=0.0)
    # the store front: glass, goods, a door, the awning
    inside = glow_mat((1.0, 0.82, 0.55), 3.0, key='store')
    obj('box', inside, None, loc=(0, 7.5, 1.6), scale=(8, 0.1, 3.0), bevel=0.0)
    cols = [(0.9, 0.2, 0.15), (0.95, 0.8, 0.2), (0.2, 0.5, 0.9), (0.2, 0.7, 0.3), (0.95, 0.95, 0.9), (0.9, 0.5, 0.1)]
    for k in range(160):                                         # shelves of goods behind the glass
        x = r.uniform(-3.8, 3.8)
        if abs(x - 1.8) < 0.7: continue
        obj('box', plain(r.choice(cols), rough=0.5), None, loc=(x, 7.2, 0.4 + 0.5 * r.randrange(0, 5)), scale=(0.16, 0.15, r.uniform(0.2, 0.35)), bevel=0.0)
    for z in range(5): obj('box', plain((0.6, 0.6, 0.6), rough=0.4), None, loc=(0, 7.1, 0.25 + 0.5 * z), scale=(7.8, 0.5, 0.03), bevel=0.0)
    obj('box', plain((0.6, 0.85, 0.9), rough=0.05, spec=0.9, key=('glass3',)), None, loc=(0, 6.05, 1.6), scale=(8, 0.04, 3.0), bevel=0.0)
    for x in (-4, -1.0, 1.0, 2.6, 4): obj('box', plain((0.1, 0.1, 0.1), rough=0.4), None, loc=(x, 6.0, 1.6), scale=(0.12, 0.12, 3.2), bevel=0.0)
    aw = plain((0.12, 0.42, 0.25), rough=0.6)
    obj('box', aw, None, loc=(0, 5.3, 3.4), scale=(8.4, 1.8, 0.08), rot=(-0.35, 0, 0), bevel=0.02); obj('box', aw, None, loc=(0, 4.45, 3.0), scale=(8.4, 0.08, 0.6), bevel=0.0)
    for k in range(5): obj('box', glow_mat(r.choice([(1.0, 0.2, 0.3), (0.3, 0.8, 1.0), (1.0, 0.7, 0.2)]), 8.0, key=('neon', k), lamp=True), None, loc=(-3 + k * 1.2 if k < 2 else 3.2, 6.0, 2.2 + 0.25 * (k % 2)), scale=(0.5, 0.04, 0.05), rot=(0, 0.4 * (k % 3 - 1), 0), bevel=0.0) if k < 3 else None
    point((1.0, 0.75, 0.45), 260, (0, 4.6, 2.6), soft=1.5)
    # flowers in buckets on tiered stands, fruit crates
    flw = [(0.95, 0.3, 0.45), (0.98, 0.85, 0.25), (0.95, 0.5, 0.2), (0.85, 0.15, 0.2), (0.95, 0.95, 0.95), (0.6, 0.35, 0.8)]
    for k in range(10):
        p = V(-3.8 + 0.8 * (k % 5), 4.6 - 0.5 * (k // 5), 0.35 + 0.35 * (k // 5 == 0))
        obj('cyl', plain((0.2, 0.2, 0.22), rough=0.4, spec=0.6), None, loc=p, scale=(0.22, 0.22, 0.45), verts=10)
        c = r.choice(flw); fm = plain(c, rough=0.6)
        for j in range(9): obj('ball', fm, None, loc=p + V(r.uniform(-0.18, 0.18), r.uniform(-0.18, 0.18), 0.35 + r.uniform(0, 0.2)), scale=(0.09,) * 3, seg=6, rings=4)
        obj('ball', plain((0.2, 0.45, 0.15), rough=0.7), None, loc=p + V(0, 0, 0.3), scale=(0.24, 0.24, 0.12), seg=8, rings=4)
    for k in range(2): obj('box', plain((0.4, 0.28, 0.16), rough=0.8), None, loc=(-2.2 + 1.2 * k, 4.4, 0.15), scale=(2.6, 1.0, 0.3), bevel=0.02) if False else None
    crate = plain((0.55, 0.4, 0.25), rough=0.8)
    for k in range(4):
        p = V(2.2 + 0.85 * (k % 2), 4.8 - 0.9 * (k // 2), 0); obj('box', crate, None, loc=p + V(0, 0, 0.35), scale=(0.8, 0.6, 0.7), bevel=0.02)
        fc = [(0.85, 0.15, 0.1), (0.95, 0.65, 0.1), (0.95, 0.85, 0.2), (0.4, 0.65, 0.15)][k]
        for j in range(12): obj('ball', plain(fc, rough=0.4), None, loc=p + V(r.uniform(-0.3, 0.3), r.uniform(-0.22, 0.22), 0.74), scale=(0.08,) * 3, seg=8, rings=4)
    # the cat on a stack of drink crates by the door
    for z in range(3): obj('box', plain((0.15, 0.3, 0.7), rough=0.5), None, loc=(1.8, 5.5, 0.18 + 0.36 * z), scale=(0.55, 0.45, 0.34), bevel=0.02)
    kitty, tail = cat((1.8, 5.45, 1.06), (-0.4, -1))
    lamp(-6.5, -0.5, 0, h=4.4, style='modern'); lamp(7.5, -0.5, 0, h=4.4, style='modern')
    parked = [car(m, (x, -2.2, -0.15), (1, 0)) for m, x in (('sedan', -9), ('van', 11))]
    traffic = Traffic(r, -6.2, -7.0, 3, span=(-40, 40))
    her, him = couple(V(-1.6, 3.0, 0), V(-0.8, 2.85, 0), (0.25, 1))
    bouquet = empty(her.hands[1], (0, 0.03, -0.05)); [obj('ball', plain(r.choice(flw), rough=0.6), bouquet, loc=(r.uniform(-0.06, 0.06), r.uniform(-0.06, 0.06), -0.18 - r.uniform(0, 0.08)), scale=(0.05,) * 3, seg=6, rings=3) for _ in range(9)]
    obj('cone', plain((0.95, 0.9, 0.8), rough=0.7), bouquet, loc=(0, 0, -0.06), scale=(0.08, 0.08, 0.22), verts=8)
    ws = crowd_line(r, (-30, 1.0, 0), (30, 1.0, 0), 6, lanes=(0, 0.4), winter=T.get('snow'))
    clerk = Person(random_look(r), 1.0); clerk.root.location = (-1.2, 6.8, 0); face(clerk.root, (0.3, -1))
    snow = Flakes(r, (-6, -4, 0), (6, 4, 8), 300) if T.get('snow') else None
    # PS2 pass: the awning's words, the window's signs, the street around it
    quad(text_sign('DELI  GROCERY', (255, 255, 255), (20, 100, 55), (240, 28)), (0, 4.38, 3.0), 8.2, 0.55, (0, -1))
    quad(text_sign('24 HRS', (255, 60, 60), (10, 10, 12), (64, 24), glow=6.0), (-2.6, 5.98, 2.5), 1.0, 0.38, (0, -1))
    quad(text_sign('OPEN', (60, 220, 255), (10, 10, 12), (48, 24), glow=6.0), (3.4, 5.98, 2.4), 0.8, 0.4, (0, -1))
    quad(text_sign('ATM', (255, 255, 255), (30, 80, 170), (48, 24)), (-3.4, 5.98, 1.2), 0.6, 0.3, (0, -1))
    quad(text_sign('CANDY - SODA - COFFEE', (30, 30, 30), (250, 220, 60), (192, 20)), (0, 5.98, 0.15), 6.0, 0.3, (0, -1))
    trash(r, 4.5, 7.0, -0.45, 6); hydrant(-4.2, -0.55); a_, b_ = r.choice(STREETS); sign_post(-5.2, -0.6, a_, b_)
    EXTRA.append(Steam(r, (2.0, -5.5, -0.15), 12, stack=False)); EXTRA.append(Traffic(r, -3.6, 8.0, 3, span=(-40, 40), models=('taxi', 'taxi', 'sedan')))
    EXTRA.append(cart(-8.5, 2.6, r) and Birds(r, (-2.5, 1.5, 0), 5, spread=1.2, fly_at=3.0, height=4))
    def tick(t, kick, bp):
        for w in ws: w.tick(t)
        traffic.tick(t)
        if snow: snow.tick(t)
        for k, o in enumerate(tail): o.location.x = 0.06 * math.sin(k * 0.6 + t * 2.5) * (k / 6 + 0.3)
        kitty.rotation_euler.z += 0.0
        clerk.stand(t, 1, head=(0.3 * math.sin(t * 0.4), 0))
        her.stand(t, 0, arms=((0.2, 0.1), (1.0, 0.1)), head=(0.6, -0.1)); her.el[1].rotation_euler.x = 1.0
        him.stand(t, 1, arms=((0.15, 0.1), (0.15, 0.1)), head=(-0.5 + 0.2 * math.sin(t * 0.5), 0.0)); him.spine.rotation_euler.z = -0.3
    shots = {'corner': dict(frm0=V(-7.5, -4.6, 1.6), frm1=V(-4.6, -3.6, 1.55), tgt0=V(0.4, 4.6, 1.4), tgt1=V(0.6, 4.8, 1.4), lens=30, focus='her', fstop=2.2, back=1.2)}
    return dict(shots=shots, tick=tick, couple=(her, him), sun_az=-40)


# ---------------------------------------------------------------------------------------------- the elevated train
@scene('seven', ('queens', 'bronx', 'subway', 'mixed'), shots=('under',))
def build_seven(r, T):
    """An avenue under the elevated line: steel columns and girders, the light coming through the tracks in stripes,
    shops with awnings both sides, a train rumbling over; the couple walking under it."""
    asph = wet((0.14, 0.14, 0.15), 'elst', 0.15) if T['win'] > 1 else pix('asphalt', size=4.0, rough=0.8)
    ground(asph, (0, 40, -0.05), (16, 160, 0.1))
    walk = pix('sidewalk', size=1.6)
    for sx in (-1, 1): ground(walk, (sx * 11, 40, 0.05), (6, 160, 0.1))
    green = plain((0.18, 0.28, 0.22), rough=0.55, spec=0.4)
    # the structure: two rows of columns, cross beams, girders, the deck with gaps
    for k in range(18):
        y = -6 + k * 9.0
        for sx in (-1, 1): obj('box', green, None, loc=(sx * 4.2, y, 4.6), scale=(0.45, 0.45, 9.2), bevel=0.0)
        obj('box', green, None, loc=(0, y, 9.0), scale=(9.2, 0.6, 0.8), bevel=0.0)
        for sx in (-1, 1): stick(green, (sx * 4.2, y - 0.2, 7.0), (sx * 2.5, y, 8.7), 0.12)
    for x in (-3.4, -1.1, 1.1, 3.4): obj('box', green, None, loc=(x, 70, 9.6), scale=(0.4, 160, 1.0), bevel=0.0)
    for k in range(320): obj('box', plain((0.25, 0.2, 0.16), rough=0.9), None, loc=(0, -10 + k * 0.5, 10.15), scale=(8.6, 0.22, 0.12), bevel=0.0)
    for sx in (-1, 1): obj('box', green, None, loc=(sx * 4.4, 70, 10.6), scale=(0.15, 160, 0.9), bevel=0.0)
    # the train: silver cars with a lit window band
    tr = empty(None, (0, 0, 10.2)); silver = plain((0.72, 0.73, 0.75), rough=0.25, spec=0.8); band = glow_mat((1.0, 0.92, 0.78), 3.5, key='trainwin')
    for c in range(6):
        y = c * 16.0; obj('box', silver, tr, loc=(-1.6, y, 1.8), scale=(3.0, 15.4, 3.2), bevel=0.15); obj('box', band, tr, loc=(-1.6, y, 2.3), scale=(3.05, 13.5, 0.9), bevel=0.0)
        obj('box', plain((0.5, 0.2, 0.45), rough=0.4), tr, loc=(-1.6, y, 1.2), scale=(3.06, 15.0, 0.2), bevel=0.0)
    # the shops, both sides
    fac = windows([(0.6, 0.45, 0.35), (0.55, 0.3, 0.22), (0.7, 0.62, 0.5), (0.45, 0.42, 0.4)], sp=1.8, fl=3.2, lit=0.5, key='qbld', brick=True)
    shopcols = [(0.75, 0.15, 0.12), (0.12, 0.4, 0.25), (0.15, 0.25, 0.55), (0.9, 0.6, 0.1), (0.5, 0.2, 0.45), (0.1, 0.55, 0.6)]
    for sx in (-1, 1):
        y = -10.0
        while y < 140:
            w = r.uniform(6, 9); h = r.uniform(8, 16)
            obj('box', fac, None, loc=(sx * (14 + 4), y + w / 2, h / 2), scale=(8, w, h), bevel=0.0)
            obj('box', glow_mat((1.0, 0.82, 0.55), 0.12, key=('qshop', sx)), None, loc=(sx * 13.95, y + w / 2, 1.5), scale=(0.1, w - 1.0, 2.6), bevel=0.0)
            obj('box', plain(r.choice(shopcols), rough=0.6), None, loc=(sx * 13.3, y + w / 2, 3.1), scale=(1.4, w - 0.6, 0.08), rot=(0, sx * 0.35, 0), bevel=0.0)
            obj('box', plain(r.choice(shopcols), rough=0.5, emit=0.8 if T['win'] > 1 else 0.0), None, loc=(sx * 13.92, y + w / 2, 3.7), scale=(0.1, w - 1.4, 0.7), bevel=0.0)
            y += w
    tf = [Traffic(r, 0, 5.0, 4, span=(-10, 140)), Traffic(r, 0, -4.0, 4, span=(-10, 140))]
    for t_, x in zip(tf, (-6.2, 6.2)):
        for root, _ in t_.items: root.location.x = x; root.rotation_euler.z = 0 if t_.v > 0 else math.pi
    ws = crowd_line(r, (-11, -10, 0), (-11, 120, 0), 14, lanes=(0, 1.2)) + crowd_line(r, (11, -10, 0), (11, 120, 0), 14, lanes=(0, -1.2))
    for k in range(10):
        x_ = (-8.6, 8.6)[k % 2]; lamp(x_, k * 12.0, 0.1, h=4.5, style='modern')
        if k < 6: point((1.0, 0.72, 0.42), 260, (x_ * 0.85, k * 12.0 + 1.1, 4.2), soft=0.6)
    her, him = couple(V(10.6, 2.0, 0.1), V(11.4, 2.0, 0.1), (0, 1))
    pig = Birds(r, (9.5, 9, 0.1), 7, spread=1.2, fly_at=1.2, height=7)
    snow = Flakes(r, (5, 0, 0), (15, 25, 10), 260) if T.get('snow') else None
    # PS2 pass: the station on the el, shop signs, steam and bags, a cart
    stn = station_sign(r.choice(['46 ST - BLISS ST', '52 ST', '61 ST - WOODSIDE', '74 ST - BROADWAY', '82 ST - JACKSON HTS']), ['7'])
    for k in range(3): quad(stn, (4.75, 12 + 7 * k, 11.3), 4.0, 0.75, (1, 0)) ; quad(stn, (-4.75, 12 + 7 * k, 11.3), 4.0, 0.75, (-1, 0))
    for sx in (-1, 1):
        y = 2.0
        while y < 80:
            fg, bg = r.choice(SIGNCOL); quad(text_sign(r.choice(SHOPS), fg, bg, (160, 26)), (sx * 13.84, y, 3.75), 5.0, 0.62, (-sx, 0)); y += r.uniform(6.5, 9)
    trash(r, 7.8, 9.0, 4.0, 5); trash(r, -9.0, -7.8, 20.0, 5)
    EXTRA.append(Steam(r, (3.2, 14.0, -0.05), 14, stack=True)); hydrant(8.3, 9.0)
    v_ = cart(9.6, 22.0, r); EXTRA.extend(crowd_line(r, (-10.5, -10, 0), (-10.5, 120, 0), 8, lanes=(0, 1.2), winter=T.get('snow')))
    def tick(t, kick, bp):
        for w in ws: w.tick(t)
        for t_ in tf:
            for root, y0 in t_.items: root.location.y = -10 + ((y0 + 10 + t_.v * t) % 150)
        pig.tick(t)
        if snow: snow.tick(t)
        tr.location.y = 110 - 14.0 * t
        d = 0.85 * t
        for k, c in enumerate((her, him)): c.root.location.y = 2.0 + d; c.walk(d / 1.35 + 0.5 * k, swing=0.8)
        her.sh[1].rotation_euler = (0.1, -0.35, 0); him.sh[0].rotation_euler = (0.1, 0.35, 0); her.head.rotation_euler = (0.1, 0, -0.4)
    shots = {'under': dict(frm0=V(11.6, -3.0, 1.6), frm1=V(11.0, -1.0, 1.75), tgt0=V(9.5, 30, 5), tgt1=V(9.2, 32, 5.5), lens=24, focus='him', fstop=2.4, follow=0.85)}
    return dict(shots=shots, tick=tick, couple=(her, him), sun_az=110)


# ---------------------------------------------------------------------------------------------- the ferry
@scene('ferry', ('staten', 'manhattan', 'mixed'), shots=('deck',))
def build_ferry(r, T):
    """The outer deck of the big orange ferry: the rail, the deck above, the harbour, the statue on its island going
    by, the skyline across the water, gulls; the couple at the rail, her head on his shoulder."""
    orange = plain((0.42, 0.15, 0.04), rough=0.9); white = plain((0.92, 0.9, 0.86), rough=0.5); deckm = planks((0.42, 0.40, 0.38), (0.38, 0.36, 0.34), scale=1.5)
    ship = empty(None, (0, 0, 0)); ship.rotation_mode = 'XYZ'
    obj('box', deckm, ship, loc=(0, 0, -0.05), scale=(40, 8, 0.1), bevel=0.0)
    obj('box', orange, ship, loc=(0, -0.2, -3.0), scale=(42, 9, 6), bevel=0.3)
    obj('box', white, ship, loc=(0, 4.5, 2.0), scale=(40, 1.0, 4.0), bevel=0.0)                 # the cabin wall behind
    obj('box', glow_mat((1.0, 0.85, 0.6), 2.0, key='ferrywin'), ship, loc=(0, 3.98, 1.9), scale=(38, 0.05, 1.3), bevel=0.0)
    for k in range(20): obj('box', white, ship, loc=(-19 + 2 * k, 3.95, 1.9), scale=(0.25, 0.1, 1.4), bevel=0.0)
    obj('box', orange, ship, loc=(0, 1.0, 3.5), scale=(40, 8, 0.25), bevel=0.0)                 # the deck above
    for k in range(10): obj('box', white, ship, loc=(-18 + 4 * k, -2.6, 1.75), scale=(0.25, 0.25, 3.5), bevel=0.0)
    rail = plain((0.95, 0.95, 0.92), rough=0.4)
    obj('box', orange, ship, loc=(0, -3.0, 0.55), scale=(40, 0.15, 1.1), bevel=0.0)
    obj('box', rail, ship, loc=(0, -3.0, 1.15), scale=(40, 0.22, 0.1), bevel=0.02)
    for k in range(8): obj('box', white, ship, loc=(-14 + 4 * k, 3.6, 0.45), scale=(2.8, 0.6, 0.08), bevel=0.02)
    for k in range(6): obj('box', glow_mat((1.0, 0.85, 0.6), 6.0, key='ferrylamp', lamp=True), ship, loc=(-15 + 6 * k, 1.0, 3.35), scale=(0.8, 0.3, 0.05), bevel=0.0)
    point((1.0, 0.8, 0.5), 18, (0, -1.0, 2.6), soft=1.5)
    ground(water((0.03, 0.07, 0.1), 0.05, 'harbour', 4.0, 0.45), (0, -300, -1.0), (1200, 600, 0.1))
    # the statue on its island (a robed figure holding a torch up, on a star-shaped fort and a pedestal)
    sx, sy = -60, -170; gr = plain((0.38, 0.62, 0.52), rough=0.55); stone = plain((0.62, 0.58, 0.5), rough=0.8)
    obj('cyl', noisy([(0.3, (0.25, 0.35, 0.18)), (0.7, (0.35, 0.45, 0.2))], scale=3, key=('isl',)), None, loc=(sx, sy, -0.6), scale=(30, 22, 1.2), verts=16)
    obj('cyl', stone, None, loc=(sx, sy, 1.5), scale=(10, 10, 3), verts=11)
    obj('box', stone, None, loc=(sx, sy, 9), scale=(6, 6, 13), bevel=0.2); obj('box', stone, None, loc=(sx, sy, 16), scale=(4.5, 4.5, 2), bevel=0.1)
    obj('cone', gr, None, loc=(sx, sy, 23), scale=(2.6, 2.4, 14), verts=12, top=0.45)
    obj('ball', gr, None, loc=(sx, sy, 31.2), scale=(1.1, 1.1, 1.3), seg=10, rings=6)
    for k in range(7): obj('cone', gr, None, loc=(sx + 1.1 * math.cos(k * 0.5 - 1.5), sy - 0.6 + 1.1 * math.sin(k * 0.5 - 1.5) * 0.4, 32.3), scale=(0.25, 0.25, 1.4), rot=(0, 0.6 * math.cos(k * 0.5 - 1.5), 0), verts=4)
    stick(gr, (sx + 1.6, sy, 28.0), (sx + 2.4, sy, 37.0), 0.55)
    obj('cone', gr, None, loc=(sx + 2.45, sy, 37.6), scale=(0.7, 0.7, 1.0), verts=10, top=1.4)
    obj('ball', glow_mat((1.0, 0.78, 0.3), 14.0, key='torch', lamp=True), None, loc=(sx + 2.45, sy, 38.5), scale=(0.6, 0.6, 0.8), seg=8, rings=4)
    stick(gr, (sx - 1.6, sy, 26), (sx - 1.2, sy - 1.6, 24), 0.5)
    skyline(r, -100, 220, -420, 100, hmin=30, hmax=150); tall_one(40, -400, 220)
    boats = []
    for k in range(4):
        b = empty(None, (r.uniform(-200, 200), r.uniform(-260, -60), -0.95)); obj('box', white, b, loc=(0, 0, 0.5), scale=(10, 3, 1.4), bevel=0.3)
        obj('box', glow_mat((1.0, 0.8, 0.5), 3.0, key='bwin'), b, loc=(0, 0, 1.5), scale=(6, 2.4, 1.0), bevel=0.0); boats.append((b, r.uniform(-4, 4)))
    her, him = couple(V(-0.45, -2.45, 0), V(0.35, -2.45, 0), (0, -1))
    ws = [Walker(Person(random_look(r), r.uniform(0.92, 1.05), ship), (-18, y_, 0), (18, y_, 0), r.uniform(0.6, 1.0), r.uniform(0, 36)) for y_ in (0.5, 1.5, -1.0, 2.2)]
    railers = seat_people(r, [(V(x, -2.45, 0), (0, -1)) for x in (-7, -5.2, 4.5, 8.0, 12.0)])
    for p in railers: p.root.parent = ship
    her.root.parent = ship; him.root.parent = ship
    birds = Birds(r, (0, -12, 3), 5, spread=6, gull=True, height=4)
    snow = Flakes(r, (-6, -8, 0), (6, 2, 8), 260) if T.get('snow') else None
    def tick(t, kick, bp):
        for w in ws: w.tick(t)
        birds.tick(t)
        if snow: snow.tick(t)
        ship.rotation_euler = (0.012 * math.sin(t * 0.7), 0.008 * math.sin(t * 0.5 + 1), 0)
        for b, v in boats: b.location.x += 0.0; b.location.x = b.location.x
        for k, c in enumerate((her, him)): c.rail(t, k, head=((0.15 if k == 0 else -0.1), 0.0))
        her.spine.rotation_euler.y = 0.2; her.head.rotation_euler = (0, -0.35, 0.2)
        for k, p in enumerate(railers): p.rail(t, k + 3, head=(0.4 * math.sin(t * 0.4 + k), 0))
        for m in WATER: pass
    shots = {'deck': dict(frm0=V(0.7, 2.8, 1.75), frm1=V(0.2, 1.6, 1.65), tgt0=V(-10, -60, 4), tgt1=V(-13, -60, 4.5), lens=24, focus='him', fstop=2.2, ship=True, back=0.9)}
    return dict(shots=shots, tick=tick, couple=(her, him), sun_az=200, ship=ship)


# ---------------------------------------------------------------------------------------------- the subway car at 2 am
@scene('subway', ('subway', 'manhattan', 'brooklyn', 'queens', 'bronx', 'mixed'), times=('night', 'snow', 'sunset', 'fall'), shots=('car',))
def build_subway(r, T):
    """Inside a subway car late at night: the long benches, poles and grab bars, the light strips, the tunnel lights
    streaking past the dark windows; a few riders asleep or on their phones; the couple sitting, her head on his shoulder."""
    wall = plain((0.82, 0.8, 0.74), rough=0.5, spec=0.4); floor = noisy([(0.3, (0.3, 0.3, 0.3)), (0.7, (0.4, 0.4, 0.4))], scale=30, bump=0.1, rough=0.7, key=('sfloor',))
    steel = plain((0.78, 0.78, 0.8), rough=0.15, spec=1.0)
    L = 22.0
    ground(floor, (0, 0, -0.05), (L, 3.0, 0.1))
    obj('box', wall, None, loc=(0, 0, 2.35), scale=(L, 3.0, 0.1), bevel=0.0)
    for sy in (-1, 1):
        obj('box', wall, None, loc=(0, sy * 1.5, 0.45), scale=(L, 0.08, 0.9), bevel=0.0); obj('box', wall, None, loc=(0, sy * 1.5, 2.05), scale=(L, 0.08, 0.6), bevel=0.0)
        obj('box', plain((0.02, 0.025, 0.03), rough=0.05, spec=0.9, key=('darkwin',)), None, loc=(0, sy * 1.52, 1.35), scale=(L, 0.04, 0.8), bevel=0.0)
        for k in range(12): obj('box', wall, None, loc=(-L / 2 + k * 2.0, sy * 1.48, 1.35), scale=(0.18, 0.1, 0.82), bevel=0.0)
        for k in range(7): obj('box', plain(r.choice([(0.95, 0.75, 0.2), (0.2, 0.5, 0.8), (0.85, 0.3, 0.25), (0.3, 0.65, 0.4), (0.95, 0.95, 0.92)]), rough=0.5), None, loc=(-9 + 3 * k, sy * 1.42, 2.05), scale=(2.4, 0.03, 0.42), bevel=0.0)   # the ad cards: colour, no words
        obj('box', plain((0.95, 0.62, 0.15), rough=0.35), None, loc=(0, sy * 1.25, 0.45), scale=(L - 6, 0.45, 0.08), bevel=0.04)            # the benches
        obj('box', plain((0.95, 0.62, 0.15), rough=0.35), None, loc=(0, sy * 1.43, 0.75), scale=(L - 6, 0.08, 0.55), bevel=0.03)
        obj('box', steel, None, loc=(0, sy * 0.95, 2.1), scale=(L, 0.05, 0.05), bevel=0.0)
    for k in range(4): obj('box', glow_mat((0.95, 0.95, 1.0), 4.0, key='strip', lamp=True), None, loc=(-8 + 5.3 * k, 0, 2.29), scale=(4.4, 0.35, 0.03), bevel=0.0)
    area((1.0, 0.92, 0.82), 140, (0, 0, 2.2), 6.0)
    for x in (-8.5, -4.0, 0.0, 4.0, 8.5): obj('cyl', steel, None, loc=(x, 0, 1.15), scale=(0.03, 0.03, 2.3), verts=10)
    for sx in (-1, 1): obj('box', plain((0.35, 0.36, 0.4), rough=0.3, spec=0.6), None, loc=(sx * L / 2, 0, 1.2), scale=(0.1, 3.0, 2.4), bevel=0.0)
    # the tunnel outside: lights that streak by
    outside = []; tl = glow_mat((1.0, 0.85, 0.55), 12.0, key='tunnel', lamp=True)
    for sy in (-1, 1):
        for k in range(14):
            o = obj('box', tl, None, loc=(0, sy * 2.6, 1.3 + 0.4 * (k % 2)), scale=(0.6, 0.1, 0.12), bevel=0.0); outside.append((o, k * 4.0, sy))
    obj('box', plain((0.05, 0.05, 0.05), rough=0.8), None, loc=(0, 0, 1.2), scale=(80, 7, 4), bevel=0.0) if False else None
    for sy in (-1, 1): obj('box', plain((0.08, 0.07, 0.06), rough=0.9), None, loc=(0, sy * 3.4, 1.2), scale=(90, 0.2, 5), bevel=0.0)
    her, him = couple(V(-1.0, 1.25, 0), V(-0.25, 1.25, 0), (0, -1))
    riders = seat_people(r, [(V(x, sy * 1.25, 0), (0, -sy)) for x, sy in ((-6.5, 1), (-4.6, 1), (2.6, 1), (5.5, 1), (-5.5, -1), (-2.2, -1), (1.8, -1), (6.4, -1))])
    standers = seat_people(r, [(V(3.8, 0.25, 0), (1, 0.3)), (V(-8.2, -0.25, 0), (-0.4, 1))])
    # PS2 pass: the ads have words now, a line map strip, the door bullets, riders on their phones
    ads = [('NIGHT SCHOOL', (255, 255, 255), (30, 60, 140)), ('LOST CAT', (20, 20, 20), (250, 220, 60)), ('COURTESY COUNTS', (255, 255, 255), (200, 40, 40)),
           ('HOLD ON', (20, 20, 20), (245, 245, 240)), ('LEARN TO SWIM', (255, 255, 255), (20, 140, 120)), ('STAND CLEAR', (255, 230, 40), (20, 20, 20)),
           ('FRESH BAGELS', (120, 60, 20), (250, 230, 190)), ('INJURED? CALL NOW', (255, 255, 255), (40, 40, 160))]
    line = r.choice(['L', 'G', 'A', '2', 'F', 'Q', '7'])
    for sy in (-1, 1):
        for k in range(7):
            tx_, fg, bg = ads[(k * 3 + (sy > 0) * 5) % len(ads)]
            quad(text_sign(tx_, fg, bg, (128, 40)), (-9 + 3 * k, sy * 1.40, 2.05), 2.3, 0.4, (0, -sy))
    for sx in (-1, 1): quad(bullet(line), (sx * 10.94, 0, 1.95), 0.4, 0.4, (-sx, 0))
    for k, p in enumerate(riders):
        if k % 2 == 0: phone(p, 1)
    def tick(t, kick, bp):
        for o, x0, sy in outside: o.location.x = 40 - ((x0 + 60 * t) % 56)
        sway = 0.012 * math.sin(t * 2.3)
        for k, c in enumerate((her, him)): c.sit(0.45, t, k, hands='lap', head=((0.0 if k == 0 else -0.2), -0.05))
        her.spine.rotation_euler.y = 0.22; her.head.rotation_euler = (0.1, 0.35, 0.15)
        for k, p in enumerate(riders):
            p.sit(0.45, t, k, hands='lap' if k % 2 else 'knees', head=(0.2 * math.sin(k), 0.4 if k % 3 == 0 else 0.1)); p.spine.rotation_euler.y += sway
            if k % 2 == 0: p.sh[1].rotation_euler = (0.9, -0.3, 0); p.el[1].rotation_euler = (1.6, 0, 0); p.head.rotation_euler.x = 0.45
        for k, p in enumerate(standers): p.stand(t, k, arms=((2.9, 0.1), (0.2, 0.1)), head=(0, 0.2)); p.root.rotation_euler.y = sway
    shots = {'car': dict(frm0=V(-7.5, -1.0, 1.5), frm1=V(-4.5, -0.8, 1.4), tgt0=V(1.5, 1.0, 1.0), tgt1=V(1.0, 1.0, 1.0), lens=22, focus='her', fstop=2.0, rattle=True)}
    return dict(shots=shots, tick=tick, couple=(her, him), sun_az=0, inside=True)


# ---------------------------------------------------------------------------------------------- the platform
@scene('platform', ('subway', 'manhattan', 'brooklyn', 'queens', 'bronx', 'mixed'), times=('night', 'snow', 'sunset', 'fall'), shots=('arrive',))
def build_platform(r, T):
    """A station platform: white tile walls with a coloured mosaic band, steel columns, the yellow edge, people
    waiting, a musician playing; a train coming in out of the dark, headlights first; the couple near the edge."""
    tile = pix('tile', size=1.2, rough=0.25)
    floor = noisy([(0.3, (0.38, 0.37, 0.36)), (0.7, (0.48, 0.47, 0.45))], scale=8, bump=0.1, rough=0.6, key=('pfloor',))
    L = 70.0
    ground(floor, (0, 2.5, -0.05), (L, 5, 0.1)); obj('box', plain((0.95, 0.8, 0.1), rough=0.6), None, loc=(0, 0.2, 0.003), scale=(L, 0.4, 0.01), bevel=0.0)
    ground(plain((0.1, 0.09, 0.08), rough=0.9), (0, -2.0, -1.2), (L, 4, 0.1))
    for y in (-2.6, -1.4): obj('box', plain((0.5, 0.48, 0.46), rough=0.3, spec=0.8), None, loc=(0, y, -1.05), scale=(L, 0.1, 0.12), bevel=0.0)
    obj('box', tile, None, loc=(0, 5.1, 2.0), scale=(L, 0.2, 4.0), bevel=0.0); obj('box', tile, None, loc=(0, -4.4, 1.2), scale=(L, 0.2, 5.0), bevel=0.0)
    for k in range(35): obj('box', plain([(0.75, 0.3, 0.15), (0.2, 0.4, 0.55), (0.85, 0.7, 0.3)][k % 3], rough=0.4), None, loc=(-L / 2 + k * 2.0 + 1, 4.98, 2.8), scale=(2.0, 0.05, 0.35), bevel=0.0)
    obj('box', plain((0.25, 0.24, 0.23), rough=0.7), None, loc=(0, 0, 4.0), scale=(L, 10, 0.2), bevel=0.0)
    col = plain((0.12, 0.2, 0.15), rough=0.5, spec=0.4)
    for k in range(12):
        x = -L / 2 + 3 + k * 6.0
        obj('box', col, None, loc=(x, 2.2, 2.0), scale=(0.3, 0.3, 4.0), bevel=0.0); obj('box', col, None, loc=(x, -4.0, 1.4), scale=(0.3, 0.3, 5.0), bevel=0.0)
    for k in range(10): obj('box', glow_mat((1.0, 0.88, 0.7), 4.0, key='flu', lamp=True), None, loc=(-L / 2 + 4 + 7 * k, 2.2, 3.85), scale=(2.4, 0.2, 0.05), bevel=0.0)
    area((1.0, 0.88, 0.7), 500, (0, 2.5, 3.8), 12.0)
    for x in (-12, 6): obj('box', planks((0.45, 0.3, 0.2), (0.4, 0.27, 0.18), scale=3), None, loc=(x, 4.6, 0.45), scale=(2.4, 0.5, 0.08), bevel=0.02)
    # the train, coming in from the far end, braking
    tr = empty(None, (0, -2.0, -1.0)); silver = plain((0.42, 0.43, 0.46), rough=0.55, spec=0.4); band = glow_mat((1.0, 0.93, 0.8), 1.2, key='trainwin2')
    for c in range(5):
        x = c * 16.0; obj('box', silver, tr, loc=(x, 0, 2.0), scale=(15.4, 2.9, 3.6), bevel=0.15); obj('box', band, tr, loc=(x, 0, 2.5), scale=(13.5, 2.95, 0.9), bevel=0.0)
    head = glow_mat((1.0, 0.95, 0.85), 4.0, key='headl', lamp=True)
    for sy in (-0.9, 0.9): obj('ball', head, tr, loc=(-7.75, sy, 1.2), scale=(0.15,) * 3, seg=8, rings=4)
    hl = point((1.0, 0.9, 0.75), 120, (-8.5, 0, 1.4), soft=0.3, parent=tr)
    her, him = couple(V(-2.4, 1.3, 0), V(-1.65, 1.3, 0), (0.3, -1))
    waiting = seat_people(r, [(V(r.uniform(-25, 25), r.uniform(1.2, 4.2), 0), (r.uniform(-1, 1), -1)) for _ in range(18)], winter=T.get('snow'))
    ws = crowd_line(r, (-34, 3.4, 0), (34, 3.4, 0), 8, lanes=(0, 0.6))
    busker = Person(dict(random_look(r), style='beanie'), 1.0); busker.root.location = (4.5, 4.2, 0); face(busker.root, (-0.3, -1))
    gtr = empty(busker.spine, (0.0, 0.16, 0.2)); gtr.rotation_mode = 'XYZ'; gtr.rotation_euler = (0, 0.9, 0)
    obj('ball', plain((0.6, 0.35, 0.15), rough=0.4), gtr, loc=(0, 0, 0), scale=(0.2, 0.06, 0.24), seg=12, rings=6); obj('box', plain((0.25, 0.15, 0.08), rough=0.5), gtr, loc=(0, 0, 0.4), scale=(0.05, 0.03, 0.55), bevel=0.0)
    obj('box', plain((0.3, 0.2, 0.12), rough=0.7), None, loc=(4.0, 3.6, 0.12), scale=(0.6, 0.35, 0.24), bevel=0.03)
    # PS2 pass: the station's name on every column and in the tile, line bullets, people on their phones
    nm = r.choice(['BEDFORD AV', 'LORIMER ST', 'GRAHAM AV', 'MONTROSE AV', 'MORGAN AV', 'DEKALB AV', 'BROADWAY JCT'])
    stn = station_sign(nm, ['L']); mos = text_sign(nm, (40, 40, 40), (225, 222, 210), (160, 28), border=(140, 60, 40))
    for k in range(12):
        x = -L / 2 + 3 + k * 6.0
        if k % 2 == 1: quad(stn, (x + 3.0, 1.3, 3.3), 2.6, 0.5, (-1, 0)); stick(plain((0.1, 0.1, 0.1)), (x + 3.0, 1.3, 3.55), (x + 3.0, 1.3, 3.95), 0.02)
        if k % 2 == 0: quad(mos, (x + 3, 4.99, 1.9), 3.0, 0.45, (0, -1))
    for k in range(6): quad(bullet('L'), (-L / 2 + 6 + k * 12.0, 4.99, 2.45), 0.35, 0.35, (0, -1))
    for k, p in enumerate(waiting):
        if k % 3 == 0: phone(p, 1)
    trash(r, -20, -19, 4.6, 2)
    def tick(t, kick, bp):
        for w in ws: w.tick(t)
        u = min(1.0, t / 4.5); tr.location.x = -6 + 75 * (1 - u) ** 2                     # coming in fast, braking to a stop
        for k, p in enumerate(waiting):
            p.stand(t, k, head=(0.6 * math.sin(k) + 0.2 * math.sin(t * 0.5 + k), 0.05) if k % 3 else (0.1, 0.45))
            if k % 3 == 0: p.sh[1].rotation_euler = (1.1, -0.3, 0); p.el[1].rotation_euler = (1.9, 0, 0)
        for k, c in enumerate((her, him)): c.stand(t, k, arms=((0.2, 0.1), (0.2, 0.1)), head=((0.5 if k == 0 else 0.3), 0))
        her.sh[1].rotation_euler = (0.1, -0.35, 0); him.sh[0].rotation_euler = (0.1, 0.35, 0)
        busker.stand(t, 3, arms=((0.6, 0.3), (0.9, 0.1)), head=(0, 0.15 + 0.1 * math.sin(TAU * bp)))
        busker.el[1].rotation_euler.x = 1.3 + 0.25 * math.sin(t * 12)
    shots = {'arrive': dict(frm0=V(-8.5, 1.0, 1.75), frm1=V(-5.8, 1.1, 1.6), tgt0=V(20, -0.6, 1.3), tgt1=V(20, -0.4, 1.3), lens=24, focus='her', fstop=2.2)}
    return dict(shots=shots, tick=tick, couple=(her, him), sun_az=0, inside=True)


# ---------------------------------------------------------------------------------------------- the block party
@scene('block', ('bronx', 'brooklyn', 'staten', 'mixed'), times=('sunset', 'night', 'fall'), shots=('party',))
def build_block(r, T):
    """A block party between brick walk-ups with fire escapes: the hydrant open and spraying, a DJ table with
    speakers, string lights across the street, everyone dancing on the beat, the couple dancing in the middle."""
    asph = pix('asphalt', size=4.0, rough=0.8)
    ground(asph, (0, 20, -0.05), (10, 100, 0.1))
    walk = pix('sidewalk', size=1.6)
    for sx in (-1, 1): ground(walk, (sx * 7.5, 20, 0.08), (5, 100, 0.1))
    fac = windows([(0.5, 0.22, 0.15), (0.58, 0.3, 0.2), (0.45, 0.25, 0.2), (0.62, 0.42, 0.3)], sp=1.8, fl=3.2, lit=0.5, key='bx', brick=True)
    iron = plain((0.05, 0.05, 0.06), rough=0.45, spec=0.5)
    for sx in (-1, 1):
        y = -20.0
        while y < 80:
            w = r.uniform(9, 13); h = r.uniform(14, 20)
            obj('box', fac, None, loc=(sx * 15, y + w / 2, h / 2), scale=(10, w, h), bevel=0.0)
            obj('box', plain((0.3, 0.2, 0.15), rough=0.7), None, loc=(sx * 9.8, y + w / 2, h + 0.2), scale=(0.6, w, 0.4), bevel=0.0)
            fy = y + w / 2
            for f in range(1, int(h / 3.2)):                     # fire escapes: a platform at every floor and a ladder between
                z = f * 3.2 + 0.2; obj('box', iron, None, loc=(sx * 9.4, fy, z), scale=(1.2, 3.2, 0.06), bevel=0.0)
                obj('box', iron, None, loc=(sx * 8.85, fy, z + 0.5), scale=(0.04, 3.2, 0.04), bevel=0.0)
                for q in range(9): obj('box', iron, None, loc=(sx * 8.85, fy - 1.6 + q * 0.4, z + 0.25), scale=(0.025, 0.025, 0.5), bevel=0.0)
                stick(iron, (sx * 9.4, fy - 1.3, z), (sx * 9.4, fy + 1.3, z + 3.2), 0.05) if f < int(h / 3.2) - 1 else None
            for q in range(3): obj('box', plain((0.12, 0.1, 0.08), rough=0.5), None, loc=(sx * 9.95, y + 1.5 + q * 3.2, 1.4), scale=(0.1, 1.2, 2.4), bevel=0.0)
            y += w
    # string lights zigzag across the street
    bulbs = [glow_mat(c, 12.0, key=('bp', c), lamp=True) for c in ((1.0, 0.75, 0.4), (1.0, 0.35, 0.3), (0.4, 0.8, 1.0), (0.6, 1.0, 0.4))]
    for k in range(8):
        a = V(-9.5, k * 5.0, 6.5); b = V(9.5, k * 5.0 + 2.5, 6.5)
        for q in range(22):
            u = q / 21; p = a.lerp(b, u) - V(0, 0, 1.2 * math.sin(math.pi * u)); obj('ball', bulbs[q % 4], None, loc=p, scale=(0.08,) * 3, seg=6, rings=3)
    point((1.0, 0.7, 0.45), 300, (0, 10, 5.5), soft=2.0); point((1.0, 0.5, 0.6), 250, (0, 24, 5.5), soft=2.0)
    # the hydrant, open, and its spray
    red = plain((0.8, 0.1, 0.06), rough=0.4); hp = V(5.3, 19.0, 0.1)
    obj('cyl', red, None, loc=hp + V(0, 0, 0.35), scale=(0.15, 0.15, 0.7), verts=10); obj('ball', red, None, loc=hp + V(0, 0, 0.7), scale=(0.16, 0.16, 0.12), seg=10, rings=5)
    spray = []; wm = plain((0.75, 0.88, 1.0), rough=0.05, spec=1.0, emit=0.3, key=('spray',))
    for k in range(140):
        o = obj('ball', wm, None, scale=(0.06,) * 3, seg=6, rings=3); spray.append((o, r.random(), r.uniform(-0.25, 0.25), r.uniform(0.85, 1.15)))
    ground(plain((0.08, 0.08, 0.1), rough=0.05, spec=1.0, key=('puddle',)), (2.5, 19.0, -0.0), (5, 3, 0.02))
    # the DJ table and speakers by the curb
    obj('box', plain((0.9, 0.9, 0.88), rough=0.6), None, loc=(-5.0, 14, 0.9), scale=(2.2, 0.8, 0.06), bevel=0.0)
    for sx in (-1, 1): obj('box', plain((0.2, 0.2, 0.2), rough=0.6), None, loc=(-5.0 + sx * 1.0, 14, 0.45), scale=(0.06, 0.7, 0.9), bevel=0.0)
    for sx in (-1, 1): obj('box', plain((0.05, 0.05, 0.06), rough=0.5), None, loc=(-5.0 + sx * 1.9, 14.2, 0.75), scale=(0.8, 0.7, 1.5), bevel=0.04)
    dj = Person(random_look(r), 1.0); dj.root.location = (-5.0, 14.6, 0.08); face(dj.root, (0.3, -1))
    for k in range(3): obj('cyl', plain((0.08, 0.08, 0.08), rough=0.3), None, loc=(-5.6 + 0.6 * k, 14, 0.95), scale=(0.22, 0.22, 0.03), verts=16)
    her, him = couple(V(-0.6, 9.5, 0), V(0.4, 10.0, 0), (0.6, 0.3))
    face(her.root, (0.8, 0.4)); face(him.root, (-0.8, -0.3))
    dancers = seat_people(r, [(V(r.uniform(-4.5, 4.5), r.uniform(8, 30), 0), (r.uniform(-1, 1), r.uniform(-1, 1))) for _ in range(34)])
    kids = []
    for k in range(4):
        p = Person(random_look(r), 0.6); kids.append((p, r.uniform(0, TAU)))
    stoopers = seat_people(r, [(V(sx * 8.6, r.uniform(0, 40), 0.12), (-sx, 0)) for sx in (-1, 1) for _ in range(5)])
    # PS2 pass: corner signs, bags, a cart
    a_, b_ = r.choice(STREETS); sign_post(-9.6, 4.0, a_, b_); trash(r, 9.0, 9.6, 2, 6); EXTRA.append(Birds(r, (-3, 26, 0), 6, spread=2, fly_at=1.0, height=8))
    cart(7.6, 24.0, r)
    def tick(t, kick, bp):
        for k, (o, u, dx, sp) in enumerate(spray):
            tt = (u + t * 0.9 * sp) % 1.0; v = V(-4.5 * sp, dx * 3, 3.2 * sp)
            o.location = hp + V(-0.15, 0, 0.45) + v * tt * 1.2 + V(0, 0, -4.9 * (tt * 1.2) ** 2)
            if o.location.z < 0: o.location.z = 0.02
        dj.set(pel=0.92, lean=0.25 + 0.06 * kick, sh=((0.9, 0.1), (0.7 + 0.2 * kick, 0.1)), el=(1.0, 1.0), head=(0.2, 0.2 + 0.15 * kick))
        for k, p in enumerate(dancers): p.dance(bp, (k * 0.37) % 1.0, 0.8)
        for k, (p, ph) in enumerate(kids):
            a = ph + 0.8 * t; p.root.location = hp + V(-2.5 + 1.8 * math.cos(a), 1.5 * math.sin(a), 0); face(p.root, (-math.sin(a), math.cos(a))); p.walk(t * 2.2 + ph, swing=1.2)
        for k, p in enumerate(stoopers): p.sit(0.45, t, k, head=(0.3 * math.sin(t * 0.3 + k), 0))
        her.dance(bp, 0.1, 1.0); him.dance(bp, 0.6, 1.0)
    shots = {'party': dict(frm0=V(1.6, 2.0, 1.5), frm1=V(1.0, 4.0, 1.7), tgt0=V(-0.5, 14, 2.4), tgt1=V(-0.3, 16, 3.2), lens=24, focus='her', fstop=2.2)}
    return dict(shots=shots, tick=tick, couple=(her, him), sun_az=-100)


# ================================================================================================== the PS2 look
# Dylan (2026-12-16, rejecting the first sample): "low poly PS2 style graphics ... more going on, more high quality".
# docs/brain/reviews/2026-12-16-nycfeel.md is the checklist. What this pass does to any built scene: hard edges (no bevels,
# flat shading), textures snapped to texels (procedural noise and bricks read as 16-texel-a-metre pixel art), no bump maps,
# distance fog in the time of day's haze colour, and sodium street light at night. The picture is drawn at 270 x 480 and
# blown up 4x with nearest-neighbour by nycfeel_video.py, with a 15-bit colour dither.
FOG = {'sunset': ((0.95, 0.55, 0.38), 0.010, 0.80), 'night': ((0.035, 0.05, 0.10), 0.03, 0.93), 'snow': ((0.45, 0.47, 0.56), 0.020, 0.9),
       'fall': ((0.78, 0.74, 0.70), 0.008, 0.75)}
SNAP = 14.0          # texels a unit
FOGD = []            # the fog density inputs of every material
EXTRA = []           # things with tick(t) a scene adds besides its own tick (steam, more walkers, pigeons)


def ps2(sc, tname, inside=False):
    for o in sc.collection.objects:
        for md in list(getattr(o, 'modifiers', [])):
            if md.type == 'BEVEL': o.modifiers.remove(md)
    for me in bpy.data.meshes:
        if len(me.polygons) and me.polygons[0].use_smooth: me.polygons.foreach_set('use_smooth', [False] * len(me.polygons))
    col, dens, mx = FOG[tname]
    if inside: dens *= 0.25
    for m in bpy.data.materials:
        if not m.use_nodes or m.get('ps2'): continue
        m['ps2'] = 1; nt = m.node_tree; L = nt.links.new; N = nt.nodes.new
        for n in list(nt.nodes):
            if n.type in ('TEX_NOISE', 'TEX_BRICK', 'TEX_WAVE') and n.inputs['Vector'].is_linked:
                src = n.inputs['Vector'].links[0].from_socket
                a = N('ShaderNodeVectorMath'); a.operation = 'SCALE'; a.inputs['Scale'].default_value = SNAP
                f = N('ShaderNodeVectorMath'); f.operation = 'FLOOR'
                b = N('ShaderNodeVectorMath'); b.operation = 'SCALE'; b.inputs['Scale'].default_value = 1.0 / SNAP
                L(src, a.inputs[0]); L(a.outputs['Vector'], f.inputs[0]); L(f.outputs['Vector'], b.inputs[0]); L(b.outputs['Vector'], n.inputs['Vector'])
            if n.type == 'BSDF_PRINCIPLED' and n.inputs['Normal'].is_linked:
                nt.links.remove(n.inputs['Normal'].links[0])
        out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if out is None or not out.inputs['Surface'].is_linked: continue
        surf = out.inputs['Surface'].links[0].from_socket
        cd = N('ShaderNodeCameraData'); dist = cd.outputs['View Distance'] if 'View Distance' in cd.outputs else cd.outputs['View Z Depth']
        def op(o_, a_, b_=None):
            x = N('ShaderNodeMath'); x.operation = o_
            for k, v in enumerate((a_, b_)):
                if v is None: continue
                if isinstance(v, (int, float)): x.inputs[k].default_value = v
                else: L(v, x.inputs[k])
            return x.outputs[0]
        dn = N('ShaderNodeMath'); dn.operation = 'MULTIPLY'; L(op('MAXIMUM', op('SUBTRACT', dist, 6.0), 0.0), dn.inputs[0]); FOGD.append(dn.inputs[1])
        fac = op('MULTIPLY', op('SUBTRACT', 1.0, op('EXPONENT', dn.outputs[0])), mx)
        em = N('ShaderNodeEmission'); em.inputs['Color'].default_value = (*col, 1); em.inputs['Strength'].default_value = 1.0
        mix = N('ShaderNodeMixShader'); L(fac, mix.inputs['Fac']); L(surf, mix.inputs[1]); L(em.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs['Surface'])
    for d_ in FOGD: d_.default_value = -dens                          # materials are shared between scenes: indoors, thinner haze
    if tname in ('night', 'snow'):                                    # sodium street light: lamps and their pools go orange
        for ld, e in LIGHTS:
            c = ld.color
            if c[0] > 0.9 and c[2] < 0.6: ld.color = (1.0, 0.52, 0.18); ld.energy *= 1.4
        for s_, w_ in LAMPS:
            nd = s_.node
            if nd.type == 'EMISSION':
                c = nd.inputs['Color'].default_value
                if c[0] > 0.9 and 0.6 < c[1] < 0.8 and c[2] < 0.5: nd.inputs['Color'].default_value = (1.0, 0.55, 0.2, 1)


# ---- pixel textures: small pictures sampled with nearest filtering, mapped by world position (box projection)
def _pix_image(kind, seed=7):
    import numpy as np
    rs = np.random.RandomState(seed)
    if kind == 'brick':                                   # 64 x 64 = 8 courses of 4 bricks; ~1.6 m
        a = np.zeros((64, 64, 3), np.float32)
        for row in range(8):
            off = 4 if row % 2 else 0
            for b in range(5):
                c = np.array([0.55, 0.26, 0.18]) * rs.uniform(0.75, 1.15) + rs.uniform(-0.04, 0.04, 3)
                x0 = b * 16 - off; a[row * 8:row * 8 + 8, max(0, x0):max(0, x0 + 16)] = c
            a[row * 8 + 7, :] = (0.62, 0.58, 0.52)
            for b in range(5): a[row * 8:row * 8 + 8, (b * 16 - off) % 64] = (0.62, 0.58, 0.52)
        a *= rs.uniform(0.9, 1.08, (64, 64, 1)); return a
    if kind == 'sidewalk':                                # 64 x 64 ~ 1.6 m: two slabs, joints, gum, stains
        a = np.full((64, 64, 3), 0.56, np.float32) + rs.uniform(-0.035, 0.035, (64, 64, 1))
        a[:, 0] = a[0, :] = a[:, 32] = a[32, :] = 0.36
        for _ in range(14):
            y, x = rs.randint(0, 64, 2); a[y, x] = 0.25
        for _ in range(3):
            y, x = rs.randint(4, 60, 2); a[y - 2:y + 3, x - 3:x + 3] *= 0.82
        x, y = rs.randint(8, 56, 2)
        for k in range(18): y = (y + rs.randint(-1, 2)) % 64; x = (x + 1) % 64; a[y, x] = 0.33
        return a
    if kind == 'asphalt':                                 # 64 x 64 ~ 4 m: grain, a crack, a patch
        a = np.full((64, 64, 3), 0.17, np.float32) + rs.uniform(-0.03, 0.03, (64, 64, 1))
        a[20:34, 30:50] = 0.12 + rs.uniform(-0.015, 0.015, (14, 20, 1))
        for c in range(2):
            x, y = rs.randint(0, 64, 2)
            for k in range(40): y = (y + rs.randint(-1, 2)) % 64; x = (x + rs.choice([0, 1, 1])) % 64; a[y, x] = 0.07
        return a
    if kind == 'tile':                                    # 64 x 64 ~ 1.2 m of white subway tile
        a = np.full((64, 64, 3), 0.86, np.float32) * np.array([1.0, 0.99, 0.94]) + rs.uniform(-0.03, 0.02, (64, 64, 1))
        for row in range(16):
            a[row * 4, :] = 0.55
            off = 4 if row % 2 else 0
            for b in range(9): a[row * 4:row * 4 + 4, (b * 8 + off) % 64] = 0.55
        for _ in range(30):
            y, x = rs.randint(0, 64, 2); a[y, x] *= 0.8
        return a
    raise KeyError(kind)


def pix(kind, tint=(1, 1, 1), size=1.6, rough=0.85, wet=False, key=None):
    key = key or ('pix', kind, tuple(tint), size, rough, wet)
    if key in _K: return _K[key]
    import numpy as np
    a = _pix_image(kind); h, w = a.shape[:2]
    bi = bpy.data.images.new('pix_' + kind, w, h)
    rgba = np.concatenate([np.clip(a, 0, 1) ** 2.2, np.ones((h, w, 1), np.float32)], -1)[::-1]
    bi.pixels.foreach_set(rgba.astype(np.float32).ravel()); bi.pack()
    m = bpy.data.materials.new('pix'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']; L = nt.links.new
    geo = nt.nodes.new('ShaderNodeNewGeometry'); sc_ = nt.nodes.new('ShaderNodeVectorMath'); sc_.operation = 'SCALE'; sc_.inputs['Scale'].default_value = 1.0 / size
    L(geo.outputs['Position'], sc_.inputs[0])
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bi; tx.interpolation = 'Closest'; tx.projection = 'BOX'; tx.projection_blend = 0.0
    L(sc_.outputs['Vector'], tx.inputs['Vector'])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    L(tx.outputs['Color'], mul.inputs[6]); mul.inputs[7].default_value = (*tint, 1); L(mul.outputs[2], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = rough
    if wet:                                               # puddles: big blotches of mirror
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.25; L(geo.outputs['Position'], nz.inputs['Vector'])
        cr = kit.ramp(nt, [(0.46, (0.7, 0.7, 0.7)), (0.54, (0.05, 0.05, 0.05))]); L(nz.outputs['Fac'], cr.inputs['Fac']); L(cr.outputs['Color'], bs.inputs['Roughness'])
    _K[key] = m; return m


# ================================================================================================== signs and street life
SHOPS = ['PHARMACY', 'NAILS', 'LAUNDROMAT', '99\u00a2 STORE', 'DELI', 'PIZZA', 'CHECK CASHING', 'BAKERY', 'MEAT MARKET', 'TAQUERIA', 'CELL PHONES', 'BARBER', 'LIQUORS', 'HARDWARE', 'DUMPLINGS', 'FRUIT & VEG']
STREETS = [('DEKALB AV', 'CARLTON AV'), ('BEDFORD AV', 'N 7 ST'), ('NOSTRAND AV', 'FULTON ST'), ('ATLANTIC AV', 'BOND ST'), ('GRAND ST', 'ROEBLING ST')]
SIGNCOL = [((255, 255, 255), (190, 30, 30)), ((255, 240, 60), (20, 60, 140)), ((20, 20, 20), (250, 210, 40)), ((255, 255, 255), (20, 120, 70)), ((255, 255, 255), (30, 30, 30)), ((255, 90, 60), (250, 245, 230))]
_IMG = {}
FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'fonts')


def img_mat(key, draw, size, glow=0.0, alpha=False, interp='Linear'):
    """A material from a small picture drawn with PIL (`draw(ImageDraw, w, h)`), sampled with nearest filtering:
    signs read as pixel art, like a PS2 texture."""
    if ('img', key) in _K: return _K[('img', key)]
    from PIL import Image, ImageDraw
    import numpy as np
    w, h = size; im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); draw(ImageDraw.Draw(im), w, h)
    bi = bpy.data.images.new('sign', w, h, alpha=True)
    a = np.asarray(im.transpose(Image.FLIP_TOP_BOTTOM), np.float32) / 255.0; a[..., :3] = a[..., :3] ** 2.2
    bi.pixels.foreach_set(a.astype(np.float32).ravel()); bi.pack()
    m = bpy.data.materials.new('sign'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bi; tx.interpolation = interp      # signs bilinear, as the PS2 filtered them
    uv = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(uv.outputs['UV'], tx.inputs['Vector'])
    nt.links.new(tx.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.6
    if glow:
        nt.links.new(tx.outputs['Color'], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = glow; GLOW.append((bs.inputs['Emission Strength'], glow))
    if alpha:
        nt.links.new(tx.outputs['Alpha'], bs.inputs['Alpha'])
        if hasattr(m, 'blend_method'): m.blend_method = 'CLIP'
    _K[('img', key)] = m; return m


def quad(mat, loc, w, h, face_dir=(0, -1), parent=None):
    """A flat picture w x h (metres) standing at loc, its front looking along face_dir (x, y); or lying flat when
    face_dir is 'up'."""
    me = bpy.data.meshes.new('q')
    if face_dir == 'up': vs = [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)]
    else: vs = [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)]
    me.from_pydata(vs, [], [(0, 1, 2, 3)]); uvl = me.uv_layers.new()
    for k, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uvl.data[k].uv = c
    me.materials.append(mat)
    o = bpy.data.objects.new('q', me); bpy.context.scene.collection.objects.link(o); o.parent = parent; o.location = loc
    if face_dir != 'up': o.rotation_euler = (0, 0, math.atan2(face_dir[0], -face_dir[1]))
    return o


def _font(px, name='Anton-Regular.ttf'):
    from PIL import ImageFont
    return ImageFont.truetype(os.path.join(FONTS, name), px)


def room_mat(k):
    """A lit window: a warm room behind blinds or curtains, a lamp, sometimes someone's shape. Mapped across the
    window box by its generated coordinates (no UVs needed)."""
    key = ('room_img', k)
    if key in _K: return _K[key]
    from PIL import Image, ImageDraw
    import numpy as np
    rr = random.Random(k); w, h = 24, 40
    base = rr.choice([(255, 190, 110), (255, 160, 90), (250, 215, 150), (170, 200, 255), (255, 140, 120)])
    im = Image.new('RGB', (w, h), base); d = ImageDraw.Draw(im)
    for y in range(h): d.line((0, y, w, y), fill=tuple(int(c * (0.65 + 0.35 * y / h)) for c in base))
    kind = rr.choice(['blinds', 'curtain', 'person', 'plant', 'plain'])
    if kind == 'blinds':
        for y in range(0, int(h * rr.uniform(0.4, 0.9)), 3): d.line((0, y, w, y), fill=tuple(int(c * 0.6) for c in base))
    elif kind == 'curtain':
        cc = rr.choice([(150, 40, 40), (60, 80, 140), (200, 180, 140)]); d.rectangle((0, 0, 6, h), fill=cc); d.rectangle((w - 6, 0, w, h), fill=cc)
    elif kind == 'person':
        x = rr.randint(6, 16); d.ellipse((x, 12, x + 6, 18), fill=(40, 25, 20)); d.rectangle((x - 2, 18, x + 8, h), fill=(40, 25, 20))
    elif kind == 'plant':
        d.ellipse((2, h - 14, 12, h - 4), fill=(40, 90, 40)); d.rectangle((5, h - 5, 9, h), fill=(120, 60, 30))
    d.rectangle((0, h - 2, w, h), fill=(230, 225, 215))
    a = np.asarray(im.transpose(Image.FLIP_TOP_BOTTOM), np.float32) / 255.0
    bi = bpy.data.images.new('room', w, h); rgba = np.concatenate([a ** 2.2, np.ones((h, w, 1), np.float32)], -1)
    bi.pixels.foreach_set(rgba.astype(np.float32).ravel()); bi.pack()
    m = bpy.data.materials.new('room'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); cb = nt.nodes.new('ShaderNodeCombineXYZ')
    L(tc.outputs['Generated'], sp.inputs[0]); L(sp.outputs['X'], cb.inputs[0]); L(sp.outputs['Z'], cb.inputs[1])
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bi; tx.interpolation = 'Closest'; L(cb.outputs[0], tx.inputs['Vector'])
    L(tx.outputs['Color'], em.inputs['Color']); em.inputs['Strength'].default_value = 1.0; L(em.outputs[0], out.inputs['Surface'])
    GLOW.append((em.inputs['Strength'], 0.55)); _K[key] = m; return m


def text_sign(text, fg, bg, size=(128, 32), font='Anton-Regular.ttf', glow=0.0, border=None):
    def draw(d, w, h):
        d.rectangle((0, 0, w, h), fill=bg)
        if border: d.rectangle((1, 1, w - 2, h - 2), outline=border, width=2)
        px = int(h * 0.78); f = _font(px, font)
        while f.getlength(text) > w - 8 and px > 6: px -= 1; f = _font(px, font)
        bb = d.textbbox((0, 0), text, font=f)
        d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1]), text, font=f, fill=fg)
    return img_mat(('txt', text, fg, bg, size, glow), draw, size, glow)


LINES_ = {'L': (167, 169, 172), 'G': (108, 190, 69), '7': (185, 51, 173), 'A': (0, 57, 166), 'Q': (252, 204, 10), 'F': (255, 99, 25),
          '4': (0, 147, 60), '2': (238, 53, 46), 'J': (153, 102, 51), 'C': (0, 57, 166), 'N': (252, 204, 10), '1': (238, 53, 46)}


def station_sign(name, bullets, size=(192, 36)):
    """The black station sign: the stop's name in white and the lines' coloured bullets."""
    def draw(d, w, h):
        d.rectangle((0, 0, w, h), fill=(16, 16, 18)); d.line((0, 5, w, 5), fill=(235, 235, 235), width=2)
        f = _font(int(h * 0.62), 'Anton-Regular.ttf')                         # heavy: thin strokes vanish at 270 px
        d.text((5, h * 0.08), name, font=f, fill=(245, 245, 245))
        x = w - 6 - len(bullets) * (h * 0.62)
        for b in bullets:
            r_ = h * 0.27; cx = x + r_; cy = h * 0.55; c = LINES_.get(b, (200, 200, 200))
            d.ellipse((cx - r_, cy - r_, cx + r_, cy + r_), fill=c)
            fb = _font(int(h * 0.42), 'Figtree.ttf' if False else 'BarlowCondensed-Medium.ttf'); bb = d.textbbox((0, 0), b, font=fb)
            d.text((cx - (bb[2] - bb[0]) / 2 - bb[0], cy - (bb[3] - bb[1]) / 2 - bb[1]), b, font=fb, fill=(20, 20, 20) if c[0] > 240 and c[1] > 180 else (255, 255, 255))
            x += h * 0.62
    return img_mat(('stn', name, tuple(bullets), size), draw, size, 0.6)


def bullet(b, size=32):
    def draw(d, w, h):
        c = LINES_.get(b, (200, 200, 200)); d.ellipse((1, 1, w - 2, h - 2), fill=c)
        f = _font(int(h * 0.7), 'BarlowCondensed-Medium.ttf'); bb = d.textbbox((0, 0), b, font=f)
        d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1]), b, font=f, fill=(20, 20, 20) if c[0] > 240 and c[1] > 180 else (255, 255, 255))
    return img_mat(('bul', b, size), draw, (size, size), 1.2, alpha=True)


def street_sign(name):
    return text_sign(name, (255, 255, 255), (20, 110, 60), (128, 26), border=(255, 255, 255))


def sign_post(x, y, a, b):
    """The corner pole with the two green street-name blades."""
    iron = plain((0.15, 0.25, 0.18), rough=0.5); obj('cyl', iron, None, loc=(x, y, 1.9), scale=(0.05, 0.05, 3.8), verts=6)
    quad(street_sign(a), (x, y - 0.03, 3.55), 1.4, 0.26, (0, -1)); quad(street_sign(a), (x, y + 0.03, 3.55), 1.4, 0.26, (0, 1))
    quad(street_sign(b), (x - 0.03, y, 3.85), 1.4, 0.26, (-1, 0)); quad(street_sign(b), (x + 0.03, y, 3.85), 1.4, 0.26, (1, 0))


class Steam:
    """White steam out of a manhole or an orange-and-white stack: puffs that rise, swell and thin out."""

    def __init__(self, r, at, n=14, stack=True):
        m = plain((0.62, 0.64, 0.68), rough=1.0, emit=0.02, key=('steam',))
        self.at = Vector(at); self.items = []
        if stack:
            for k in range(4):
                obj('cyl', plain((0.95, 0.45, 0.1) if k % 2 == 0 else (0.95, 0.95, 0.95), rough=0.6), None, loc=self.at + V(0, 0, 0.25 + 0.5 * k), scale=(0.32, 0.32, 0.5), verts=8)
            self.at = self.at + V(0, 0, 2.0)
        else: obj('cyl', plain((0.12, 0.12, 0.12), rough=0.5), None, loc=self.at + V(0, 0, 0.01), scale=(0.45, 0.45, 0.02), verts=10)
        for k in range(n): self.items.append((obj('ball', m, None, seg=7, rings=5), k / n, r.uniform(-0.3, 0.3), r.uniform(0, TAU)))

    def tick(self, t):
        for o, u0, dx, ph in self.items:
            u = (u0 + t * 0.22) % 1.0
            o.location = self.at + V(dx + 0.6 * u * math.sin(ph + t * 0.4), 0.4 * u * math.cos(ph), 4.5 * u)
            sz = 0.25 + 1.1 * u * (1 - 0.5 * u); o.scale = (sz, sz, sz * 0.8)
            o.hide_render = u > 0.92


def trash(r, x0, x1, y, n=8):
    bag = plain((0.03, 0.03, 0.035), rough=0.25, spec=0.9, key=('bag',)); bag2 = plain((0.35, 0.33, 0.3), rough=0.6, key=('bag2',))
    for k in range(n):
        x = r.uniform(x0, x1); s_ = r.uniform(0.35, 0.55)
        obj('ball', bag if r.random() < 0.8 else bag2, None, loc=(x, y + r.uniform(-0.3, 0.3), s_ * 0.7), scale=(s_, s_ * 0.9, s_ * 0.75), rot=(0, 0, r.uniform(0, 3)), seg=7, rings=5)


def hydrant(x, y):
    red = plain((0.8, 0.12, 0.06), rough=0.4); obj('cyl', red, None, loc=(x, y, 0.35), scale=(0.15, 0.15, 0.7), verts=8)
    obj('ball', red, None, loc=(x, y, 0.72), scale=(0.16, 0.16, 0.12), seg=8, rings=4); obj('cyl', red, None, loc=(x, y, 0.45), scale=(0.07, 0.07, 0.42), rot=(math.pi / 2, 0, 0), verts=6)


def shed(x0, x1, y, h=3.2, depth=2.4, lit=True):
    """A sidewalk shed (the scaffolding over half of every block): dark green plywood on posts, lights underneath."""
    g = plain((0.12, 0.22, 0.16), rough=0.7, key=('shed',)); post = plain((0.1, 0.12, 0.1), rough=0.5)
    obj('box', g, None, loc=((x0 + x1) / 2, y, h), scale=(x1 - x0, depth, 0.15), bevel=0.0)
    obj('box', g, None, loc=((x0 + x1) / 2, y - depth / 2, h + 0.5), scale=(x1 - x0, 0.06, 1.0), bevel=0.0)
    x = x0
    while x <= x1 + 0.01:
        for dy in (-depth / 2 + 0.1, depth / 2 - 0.1): obj('box', post, None, loc=(x, y + dy, h / 2), scale=(0.1, 0.1, h), bevel=0.0)
        x += 2.4
    if lit:
        for k in range(int((x1 - x0) / 3)): obj('box', glow_mat((1.0, 0.95, 0.85), 6.0, key='shedl', lamp=True), None, loc=(x0 + 1.5 + 3 * k, y, h - 0.09), scale=(0.6, 0.12, 0.03), bevel=0.0)


def cart(x, y, r):
    """A hot dog cart under a striped umbrella, its vendor."""
    steel = plain((0.75, 0.76, 0.78), rough=0.25, spec=0.8)
    obj('box', steel, None, loc=(x, y, 0.75), scale=(1.8, 0.9, 0.9), bevel=0.0)
    for sx in (-1, 1): obj('cyl', plain((0.08, 0.08, 0.08)), None, loc=(x + sx * 0.6, y - 0.46, 0.25), scale=(0.25, 0.25, 0.08), rot=(math.pi / 2, 0, 0), verts=10)
    quad(text_sign('HOT DOGS', (255, 230, 40), (200, 25, 20), (128, 32)), (x, y - 0.46, 0.85), 1.6, 0.4, (0, -1))
    obj('cyl', steel, None, loc=(x, y, 1.9), scale=(0.03, 0.03, 2.2), verts=6)
    for k in range(8):
        a = k * TAU / 8
        obj('cone', plain((0.95, 0.75, 0.1) if k % 2 else (0.15, 0.35, 0.75), rough=0.6), None, loc=(x + 0.55 * math.cos(a), y + 0.55 * math.sin(a), 2.9),
            scale=(0.7, 0.45, 0.35), rot=(0, 0, a + math.pi / 2), verts=3)
    v = Person(random_look(r), 1.0); v.root.location = (x + 0.3, y + 0.75, 0); face(v.root, (0, -1)); return v


def face_mat(skin, hair):
    sk = tuple(int(255 * c) for c in skin); hr = tuple(int(255 * c * 0.9) for c in hair)
    def draw(d, w, h):
        d.rectangle((0, 0, w, h), fill=sk); d.rectangle((0, 0, w, 1), fill=hr)
        for x in (2, 5): d.point((x, 3), fill=hr); d.point((x, 4), fill=(25, 20, 20)); d.point((x + (1 if x == 2 else 0), 4), fill=(245, 245, 240) if False else (25, 20, 20))
        d.point((4, 6), fill=tuple(int(c * 0.8) for c in sk)); d.line((3, 8, 5, 8), fill=tuple(int(c * 0.6) for c in sk))
    return img_mat(('face', sk, hr), draw, (8, 10), interp='Closest')


def phone(p, k=1):
    """The arm up, a lit phone in the hand at the face (or at the chest)."""
    obj('box', glow_mat((0.7, 0.85, 1.0), 3.0, key='phone'), p.hands[k], loc=(0, 0.02, -0.05), scale=(0.07, 0.02, 0.13), bevel=0.0)


# ================================================================================================== render
def clear(sc):
    """Take the last scene's objects away (materials and meshes stay cached for the next one)."""
    for o in list(sc.collection.objects): bpy.data.objects.remove(o, do_unlink=True)
    LIGHTS.clear(); EXTRA.clear()


def main():
    plan = json.load(open(sys.argv[1])); out = sys.argv[2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    cy = sc.cycles; cy.device = 'CPU'; cy.samples = plan.get('samples', 6); cy.use_adaptive_sampling = False; cy.use_denoising = True
    cy.max_bounces = 3; cy.diffuse_bounces = 1; cy.glossy_bounces = 1; cy.transmission_bounces = 1; cy.transparent_max_bounces = 2
    cy.filter_width = 0.01; cy.caustics_reflective = False; cy.caustics_refractive = False; cy.use_light_tree = False
    if hasattr(cy, 'denoiser'): cy.denoiser = 'OPENIMAGEDENOISE'
    cy.sample_clamp_indirect = 6.0
    sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y = plan['w'], plan['h']; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
    try: sc.view_settings.view_transform = 'AgX'
    except Exception: sc.view_settings.view_transform = 'Standard'
    for look in ('AgX - Punchy', 'Punchy'):                           # the look's name differs between bpy 4.x (Actions) and 5.x
        try: sc.view_settings.look = look; break
        except Exception: pass
    tname = plan.get('time', 'sunset'); beats = plan['beats']
    frames = plan['frames']
    seen = {}
    for seg in plan['segments']:
        take = seen.get(seg['scene'], 0); seen[seg['scene']] = take + 1      # a scene shown twice: other people, a later moment
        fs = [f for f in frames if seg['t0'] - 1e-6 <= f['t'] < seg['t1'] - 1e-6]
        if not fs: continue
        clear(sc); tb = time.time()
        r = random.Random('%s-%s-%s-%d' % (plan['seed'], seg['scene'], seg.get('shot'), take))
        T = TIMES[tname]
        CAST[0] = random.Random('cast-%s-%s-%d' % (plan['seed'], seg['scene'], take))
        S = SCENES[seg['scene']]['build'](r, T)
        set_time(sc, tname, S.get('sun_az'))
        if S.get('inside'): sc.world.node_tree.nodes['Background'].inputs[1].default_value *= 0.3
        if T.get('moon') or T.get('snow'):
            pass
        ps2(sc, tname, S.get('inside', False))
        for m in bpy.data.materials:
            if m.use_nodes: m.cycles.emission_sampling = 'NONE'
        cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'
        cd.dof.use_dof = True; cd.sensor_width = 24; cd.clip_end = 3000
        shot = S['shots'][seg['shot']]; her, him = S['couple']
        if tname == 'night' and not S.get('inside') and not shot.get('ship') and (r.random() < 0.7 or os.environ.get('NYC_RAIN')):   # rain, most nights
            c0 = shot['frm0']; dv = (shot['tgt0'] - c0).normalized(); mid = c0 + dv * 9
            EXTRA.append(Rain(r, (mid.x - 9, mid.y - 9, 0), (mid.x + 9, mid.y + 9, 9), 650))
        print('built', seg['scene'], seg['shot'], len(bpy.data.objects), 'objects', round(time.time() - tb, 1), 's', flush=True)
        t_ = time.time()
        for fr in fs:
            i, t, kick = fr['i'], fr['t'], fr['kick']; lt = t - seg['t0'] + 5.0 * take
            jb = max([j for j, b in enumerate(beats) if b <= t], default=-1)
            bp = (t - beats[jb]) / max(1e-3, (beats[jb + 1] - beats[jb]) if 0 <= jb < len(beats) - 1 else 0.5) if jb >= 0 else 0.0
            S['tick'](lt, kick, bp)
            for x_ in EXTRA: x_.tick(lt)
            for mp in WATER: mp.inputs['Location'].default_value = (0.05 * lt, 0.25 * lt, 0.15 * lt)
            u = (t - seg['t0']) / max(1e-3, seg['t1'] - seg['t0']); a = ease(u) * 0.5 + u * 0.5
            frm = shot['frm0'].lerp(shot['frm1'], a); tgt = shot['tgt0'].lerp(shot['tgt1'], a)
            if shot.get('follow'):                                           # a walking shot keeps pace with the couple
                frm = frm + V(0, shot['follow'] * lt, 0); tgt = tgt + V(0, shot['follow'] * lt, 0)
            if shot.get('ship') and S.get('ship'):
                sh = S['ship']; bpy.context.view_layer.update(); frm = sh.matrix_world @ frm
            if shot.get('rattle'): frm = frm + V(0.0, 0.006 * math.sin(lt * 23), 0.008 * math.sin(lt * 17 + 1))
            if os.environ.get('NYC_CAM'):
                c_ = [float(x) for x in os.environ['NYC_CAM'].split(',')]; frm = V(*c_[:3]); tgt = V(*c_[3:6])
            back = shot.get('back', 0.6 if S.get('inside') else 3.2)           # pulled back: the people smaller, the street fuller
            dv = (tgt - frm).normalized(); frm = frm - dv * back + V(0, 0, 0.3 * back)
            push = 0.02 * kick
            frm = frm + (tgt - frm).normalized() * push * 2.0
            cam.location = frm; cam.rotation_quaternion = (tgt - frm).to_track_quat('-Z', 'Y')
            q = Euler((0, 0, 0)).to_quaternion()
            cd.lens = shot['lens'] * (1 + 0.015 * kick)
            bpy.context.view_layer.update()
            fp = shot['focus']
            fpt = (her if fp == 'her' else him).head.matrix_world.translation if isinstance(fp, str) else fp
            cd.dof.focus_distance = max(0.5, (fpt - frm).length); cd.dof.aperture_fstop = shot.get('fstop', 2.4)
            sc.render.filepath = os.path.join(out, 'f%05d.png' % i)
            bpy.ops.render.render(write_still=True)
            print('frame', i, seg['scene'], '%.2f s' % (time.time() - t_), flush=True); t_ = time.time()


if __name__ == '__main__':
    main()
