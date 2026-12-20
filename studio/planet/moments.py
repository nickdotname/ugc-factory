"""Postcard moments that move (pass 10, 2026-12-17): each a 2-3 s shot of New York life with motion (a sip, a bite, a
tile slapped down, a train going by, fireworks), people acting with their hands on real things, a slow camera, in
Cycles (studio/planet/postcard.py's look).

    python studio/planet/moments.py MOMENT OUTDIR [--fps 12] [--dur 2.6] [--only 0,15,30] [--cam a]
    python studio/planet/moments.py --list

A moment is a function knobs -> Shot. A Shot holds per-frame updates (`on(fn)`, fn(t) with t in seconds), its
heroes (posed every frame from their built pose), and its cameras (`cams`: a name -> fn(t) placing the one camera).
OUTDIR gets f0000.png ... graded, plus shot.json (moment, knobs, fps, frames, the caption hint).
"""
import json, math, os, random, sys, time
import numpy as np
import bpy
from mathutils import Vector, Matrix, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import postcard as PC
import hero as HR
import act as A
import ps2tex as TX

V = lambda *a: Vector(a)


def ease(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def seg(t, a, b): return ease((t - a) / (b - a)) if b > a else float(t >= a)


def lerp(a, b, u): return a + (b - a) * u


class Shot:
    def __init__(self, dur=2.6, caption=None):
        self.fns, self.heroes, self.cams, self.dur, self.caption, self.meta = [], [], {}, dur, caption, {}

    def on(self, fn): self.fns.append(fn); return fn

    def hero(self, h): A.snapshot(h); self.heroes.append(h); return h

    def update(self, t, cam='a'):
        for h in self.heroes: A.reset(h)
        for fn in self.fns: fn(t)
        (self.cams.get(cam) or next(iter(self.cams.values())))(t)


def camera_rig(lens=40, fstop=2.2):
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam; cd.lens = lens; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24.0
    cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; cam.rotation_mode = 'QUATERNION'; return cam


def move(cam, p0, p1, l0, l1, focus=None, lens=None, dur=2.6, drift=0.004, seed=1):
    """A slow, eased camera move from (p0 looking at l0) to (p1 at l1), with a hand-held breath; focus: a point or a
    fn(t) -> point."""
    p0, p1, l0, l1 = Vector(p0), Vector(p1), Vector(l0), Vector(l1)
    def f(t):
        u = 0.5 - 0.5 * math.cos(math.pi * min(1, max(0, t / dur)))
        p = p0.lerp(p1, u) + Vector((A.noise1(t, seed, 0.5), A.noise1(t, seed + 5, 0.45), A.noise1(t, seed + 9, 0.4))) * drift
        l = l0.lerp(l1, u)
        cam.location = p; cam.rotation_quaternion = (l - p).to_track_quat('-Z', 'Y')
        if lens: cam.data.lens = lens(t) if callable(lens) else lens
        fp = focus(t) if callable(focus) else (Vector(focus) if focus is not None else l)
        cam.data.dof.focus_distance = (fp - p).length
    return f


# ------------------------------------------------------------------------------------------------ props
def slice_obj(name='slice', bitten=0.0, length=0.26):
    """A New York slice folded in the hand: crust at the origin, the tip along +y, the fold's V opening up (+z). Cheese,
    pepperoni, a crust rim with colour; `bitten` cuts the tip back (a ragged edge)."""
    top = PC.mat('slicetop', tex=PC.slice_tex(), rough=0.35); crust = PC.mat('crust', color=(0.6, 0.36, 0.14), rough=0.75)
    under = PC.mat('under', color=(0.78, 0.58, 0.3), rough=0.8)
    n = 10; ang = math.radians(34); v, f, uv, mi = [], [], [], []
    L_ = length * (1 - bitten)
    for i in range(n + 1):
        t = i / n; y = 0.012 + L_ * t
        half = 0.06 * (1 - y / length) + 0.003
        rag = (0.006 * math.sin(i * 7.3) if (bitten and i == n) else 0.0)
        for sx in (-1, -0.5, 0, 0.5, 1):
            x = sx * half * math.cos(ang * abs(sx)); z = abs(sx) * half * math.sin(ang) + 0.004 * (1 - abs(sx)) * 0
            v.append((x, y + rag * (1 - abs(sx)), z)); uv.append((0.5 + sx * 0.5 * (1 - y / length), y / length))
    for i in range(n):
        for j in range(4):
            a = i * 5 + j; f.append((a, a + 1, a + 6, a + 5)); mi.append(0)
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f)
    uvl = me.uv_layers.new(); uvl.data.foreach_set('uv', np.array([uv[i] for p_ in f for i in p_], np.float32).ravel())
    me.materials.append(top)
    for p_ in me.polygons: p_.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    sol = o.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.007; sol.offset = -1; sol.material_offset = 1; me.materials.append(under)
    # the crust: a rolled lip across the back, following the V
    cv, cf = [], []
    for k in range(13):
        sx = -1 + 2 * k / 12; half = 0.063; x = sx * half * math.cos(ang * abs(sx)); z = abs(sx) * half * math.sin(ang)
        for j in range(8):
            a = 2 * math.pi * j / 8; cv.append((x, 0.006 + 0.011 * math.cos(a), z + 0.004 + 0.009 * math.sin(a)))
    for k in range(12):
        for j in range(8): cf.append((k * 8 + j, k * 8 + (j + 1) % 8, (k + 1) * 8 + (j + 1) % 8, (k + 1) * 8 + j))
    mc = bpy.data.meshes.new(name + 'c'); mc.from_pydata(cv, [], cf); mc.materials.append(crust)
    for p_ in mc.polygons: p_.use_smooth = True
    co = bpy.data.objects.new(name + 'c', mc); bpy.context.scene.collection.objects.link(co); co.parent = o
    return o


def pie(at, r=0.23, missing=0, seed=1, tray=True):
    """A whole pie on its tray (some slices gone): wedges with cheese, a crust ring."""
    x, y, z = at; rs = random.Random(seed)
    if tray: PC.cylinder((x, y, z), r + 0.02, 0.006, PC.mat('tray', color=(0.55, 0.55, 0.56), rough=0.35, metal=0.9), n=32, name='tray')
    top = PC.mat('pietop%d' % seed, tex=PC.slice_tex(seed=seed + 3), rough=0.38); crust = PC.mat('crust', color=(0.6, 0.36, 0.14), rough=0.75)
    for k in range(8 - missing):
        a0 = 2 * math.pi * k / 8 + 0.01; a1 = 2 * math.pi * (k + 1) / 8 - 0.01; vs = [(x, y, z + 0.012)]
        for j in range(5):
            a = a0 + (a1 - a0) * j / 4; vs.append((x + r * math.cos(a), y + r * math.sin(a), z + 0.012))
        me = bpy.data.meshes.new('w'); me.from_pydata(vs, [], [(0, j, j + 1) for j in range(1, 5)])
        uvl = me.uv_layers.new(); uvl.data.foreach_set('uv', np.array([(0.5 + 0.5 * (vs[i][0] - x) / r, 0.5 + 0.5 * (vs[i][1] - y) / r) for p_ in me.polygons for i in p_.vertices], np.float32).ravel())
        me.materials.append(top); o = bpy.data.objects.new('w', me); bpy.context.scene.collection.objects.link(o)
        o.modifiers.new('s', 'SOLIDIFY').thickness = 0.008
        PC.cylinder_between(V(x + (r - 0.008) * math.cos(a0), y + (r - 0.008) * math.sin(a0), z + 0.016), V(x + (r - 0.008) * math.cos(a1), y + (r - 0.008) * math.sin(a1), z + 0.016), 0.012, crust, n=8)


def steam_anim(at=(0, 0, 0), n=3, seed=1, k=0.22, w=0.07, hgt=0.16, col=(1.0, 0.97, 0.93)):
    """Steam off a hot cup or a grill: a few soft, broad, see-through sheets crossing at angles; inside each a
    stretched noise scrolls upward and twists, fading at the sides and towards the top (no hard edges)."""
    m = bpy.data.materials.new('steam'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); tc = N('ShaderNodeTexCoord')
    mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (3.0, 0.8, 1.0); L(tc.outputs['UV'], mp.inputs['Vector'])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 3.0; nz.inputs['Distortion'].default_value = 1.6
    try: nz.noise_dimensions = '4D'
    except Exception: pass
    L(mp.outputs['Vector'], nz.inputs['Vector'])
    cr = N('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = 0.5; cr.inputs['From Max'].default_value = 0.75; L(nz.outputs['Fac'], cr.inputs['Value'])
    sep = N('ShaderNodeSeparateXYZ'); L(tc.outputs['UV'], sep.inputs['Vector'])
    sx = N('ShaderNodeMath'); sx.operation = 'SINE'; mx = N('ShaderNodeMath'); mx.operation = 'MULTIPLY'; mx.inputs[1].default_value = math.pi
    L(sep.outputs['X'], mx.inputs[0]); L(mx.outputs[0], sx.inputs[0])                            # soft at the sides
    fy = N('ShaderNodeMapRange'); fy.inputs['From Min'].default_value = 1.0; fy.inputs['From Max'].default_value = 0.0; fy.inputs['To Min'].default_value = 0.0; fy.inputs['To Max'].default_value = 1.0
    L(sep.outputs['Y'], fy.inputs['Value'])
    fy2 = N('ShaderNodeMath'); fy2.operation = 'POWER'; fy2.inputs[1].default_value = 1.5; L(fy.outputs['Result'], fy2.inputs[0])
    by = N('ShaderNodeMath'); by.operation = 'MINIMUM'; L(fy2.outputs[0], by.inputs[0]); st_ = N('ShaderNodeMath'); st_.operation = 'MULTIPLY'; st_.inputs[1].default_value = 8.0
    L(sep.outputs['Y'], st_.inputs[0]); L(st_.outputs[0], by.inputs[1])                          # and at its very foot
    a1 = N('ShaderNodeMath'); a1.operation = 'MULTIPLY'; L(cr.outputs['Result'], a1.inputs[0]); L(sx.outputs[0], a1.inputs[1])
    a2 = N('ShaderNodeMath'); a2.operation = 'MULTIPLY'; L(a1.outputs[0], a2.inputs[0]); L(by.outputs[0], a2.inputs[1])
    a3 = N('ShaderNodeMath'); a3.operation = 'MULTIPLY'; a3.inputs[1].default_value = k; L(a2.outputs[0], a3.inputs[0])
    tr = N('ShaderNodeBsdfTransparent'); dif = N('ShaderNodeBsdfDiffuse'); dif.inputs['Color'].default_value = (*col, 1)
    em = N('ShaderNodeEmission'); em.inputs['Color'].default_value = (*col, 1); em.inputs['Strength'].default_value = 0.25
    ad = N('ShaderNodeAddShader'); L(dif.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
    mix = N('ShaderNodeMixShader'); L(a3.outputs[0], mix.inputs['Fac']); L(tr.outputs[0], mix.inputs[1]); L(ad.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs['Surface'])
    objs = []; rs = random.Random(seed)
    for i in range(n):
        a = math.pi * i / n + rs.uniform(-0.2, 0.2); dx, dy = math.cos(a) * w / 2, math.sin(a) * w / 2
        o = PC.quad((at[0] - dx, at[1] - dy, at[2]), (at[0] + dx, at[1] + dy, at[2]), (at[0] + dx * 1.8, at[1] + dy * 1.8, at[2] + hgt), (at[0] - dx * 1.8, at[1] - dy * 1.8, at[2] + hgt), m, name='steam')
        try: o.visible_shadow = False
        except AttributeError: pass
        objs.append(o)
    def f(t):
        mp.inputs['Location'].default_value = (seed * 1.3, -t * 0.55, 0.0)
        if 'W' in nz.inputs: nz.inputs['W'].default_value = t * 0.35 + seed
    return objs, f


GOODS = None


def goods_shelf(x0, x1, y, z0=0.0, z1=2.0, levels=5, depth=0.4, seed=1, face=1, fridge=False, dark=1.0):
    """A shop's shelving packed with real things (cans, bottles, cereal and soap boxes, chip bags), each a linked copy
    of a few meshes, its colour (and a label band) from the object's own random colour: a lit 3D shelf, not a
    painted card. Shelves run along x at y (fronts facing `face` y), uprights at the ends."""
    global GOODS
    if GOODS is None:
        m = bpy.data.materials.new('goods'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; L = nt.links.new
        oi = N('ShaderNodeObjectInfo'); tc = N('ShaderNodeTexCoord'); sep = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sep.inputs['Vector'])
        band = N('ShaderNodeMath'); band.operation = 'COMPARE'; band.inputs[1].default_value = 0.5; band.inputs[2].default_value = 0.17; L(sep.outputs['Z'], band.inputs[0])
        hue = N('ShaderNodeHueSaturation'); hue.inputs['Hue'].default_value = 0.62; hue.inputs['Value'].default_value = 1.6; L(oi.outputs['Color'], hue.inputs['Color'])
        mix = N('ShaderNodeMix'); mix.data_type = 'RGBA'; L(band.outputs[0], mix.inputs['Factor']); L(oi.outputs['Color'], mix.inputs[6]); L(hue.outputs['Color'], mix.inputs[7])
        L(mix.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.42
        meshes = {}
        for kind, (r_, h_) in dict(can=(0.033, 0.12), bottle=(0.034, 0.24), jar=(0.04, 0.11)).items():
            o = PC.cylinder((0, 0, 0), r_, h_ * (0.8 if kind == 'bottle' else 1.0), m, n=12, name='g_' + kind)
            if kind == 'bottle':
                nk = PC.cylinder((0, 0, h_ * 0.8), r_ * 0.9, h_ * 0.2, m, n=12, r2=r_ * 0.35, name='g_neck')
                import bmesh
                bm = bmesh.new(); bm.from_mesh(o.data); bm.from_mesh(nk.data); bm.to_mesh(o.data); bm.free(); bpy.data.objects.remove(nk)
            meshes[kind] = o.data; bpy.data.objects.remove(o)
        for kind, (w_, d_, h_) in dict(cereal=(0.19, 0.07, 0.28), box=(0.12, 0.08, 0.15), bag=(0.17, 0.06, 0.24), soap=(0.09, 0.06, 0.2)).items():
            o = PC.box((-w_ / 2, -d_ / 2, 0), (w_ / 2, d_ / 2, h_), m, name='g_' + kind); meshes[kind] = o.data; bpy.data.objects.remove(o)
        GOODS = dict(m=m, meshes=meshes)
    rs = random.Random(seed); M_ = GOODS['meshes']
    pal = [(0.75, 0.08, 0.06), (0.06, 0.25, 0.65), (0.9, 0.7, 0.08), (0.08, 0.45, 0.15), (0.9, 0.9, 0.86), (0.85, 0.35, 0.05), (0.35, 0.06, 0.35),
           (0.05, 0.05, 0.05), (0.8, 0.15, 0.4), (0.1, 0.6, 0.7), (0.6, 0.45, 0.25)]
    wood = PC.mat('shelfboard', color=(0.42 * dark, 0.4 * dark, 0.38 * dark), rough=0.5, metal=0.3)
    back = PC.mat('shelfback', color=(0.2, 0.2, 0.21), rough=0.8)
    yb = y - face * depth
    PC.box((x0, min(y, yb) - 0.0, z0), (x1, min(y, yb) + 0.02, z1), back, name='sback') if face > 0 else PC.box((x0, max(y, yb) - 0.02, z0), (x1, max(y, yb), z1), back, name='sback')
    for xu in (x0, x1): PC.box((xu - 0.02, min(y, yb), z0), (xu + 0.02, max(y, yb), z1), wood, name='upright')
    hz = (z1 - z0) / levels
    for lv in range(levels):
        zb = z0 + 0.1 + lv * hz
        PC.box((x0, min(y, yb), zb - 0.025), (x1, max(y, yb), zb), wood, name='board')
        PC.box((x0, y - face * 0.005 - 0.0, zb - 0.06), (x1, y + face * 0.012, zb), PC.mat('pricestrip', color=(0.9, 0.9, 0.85), rough=0.5), name='strip') if face > 0 else None
        x = x0 + 0.03; kind = rs.choice(list(M_))
        while x < x1 - 0.08:
            if rs.random() < 0.35: kind = rs.choice(list(M_)) if not fridge else rs.choice(['can', 'bottle'])
            if kind in ('cereal', 'bag') and hz < 0.32: kind = 'box'
            c = rs.choice(pal); wid = {'can': 0.07, 'bottle': 0.075, 'jar': 0.085, 'cereal': 0.2, 'box': 0.13, 'bag': 0.18, 'soap': 0.1}[kind]
            for row in range(2 if kind in ('can', 'bottle', 'jar') else 1):
                o = bpy.data.objects.new('g', M_[kind]); bpy.context.scene.collection.objects.link(o)
                o.location = (x + wid / 2 + rs.uniform(-0.005, 0.005), y - face * (0.06 + row * 0.09 + (0.12 if kind in ('cereal', 'bag') else 0)), zb)
                o.rotation_euler = (0, 0, rs.uniform(-0.15, 0.15) + (math.pi if face < 0 else 0)); o.color = (*(v * rs.uniform(0.75, 1.1) for v in c), 1)
                if kind == 'bag': o.scale = (1, 1 + rs.uniform(-0.1, 0.2), 1); o.rotation_euler = (rs.uniform(-0.12, 0.05), 0, o.rotation_euler[2])
            x += wid + 0.006
    if fridge:
        PC.area(((x0 + x1) / 2, y + face * 0.05, z1 - 0.05), ((x0 + x1) / 2, y + face * 0.3, z0), 40, (0.85, 0.93, 1.0), x1 - x0, size_y=0.08)


# ------------------------------------------------------------------------------------------------ sets
def tiles(c1=(0.86, 0.84, 0.78), c2=None, n=256, cells=8, seed=1, grout=(0.45, 0.43, 0.4), dirt=0.3):
    n = (n // cells) * cells; rs = np.random.RandomState(seed); a = np.ones((n, n, 3), np.float32) * np.array(c1, np.float32)
    s = n // cells; yy, xx = np.mgrid[0:n, 0:n]
    if c2 is not None:
        chk = ((xx // s + yy // s) % 2 == 1); a[chk] = np.array(c2, np.float32)
    a *= (0.94 + 0.08 * rs.rand(cells, cells).repeat(s, 0).repeat(s, 1))[..., None]
    g = (xx % s < 2) | (yy % s < 2); a[g] = np.array(grout, np.float32)
    return np.clip(PC.grime(a, seed, dirt), 0, 1)


def wood_panel(n=256, seed=2, base=(0.42, 0.27, 0.16)):
    rs = np.random.RandomState(seed); a = np.ones((n, n, 3), np.float32) * np.array(base, np.float32)
    yy, xx = np.mgrid[0:n, 0:n]
    grain = np.sin(xx * 0.9 + 6 * TX.tnoise(rs, n, n, 32)) * 0.5 + 0.5
    a *= (0.82 + 0.18 * grain)[..., None]; a[(xx % 64) < 2] *= 0.5
    return np.clip(PC.grime(a, seed, 0.25), 0, 1)


def sky(time_='dusk', strength=1.0, sun_el=None, sun_az=200):
    """Nishita sky (the sun's own colour at that hour) or, at night, a dark gradient with the city's glow."""
    w = bpy.data.worlds.new('w'); w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']
    el = {'dawn': 3, 'morning': 14, 'day': 45, 'golden': 6, 'sunset': 1.5, 'dusk': -2.5, 'night': -12}.get(time_, 10) if sun_el is None else sun_el
    if time_ != 'night':
        st = nt.nodes.new('ShaderNodeTexSky')
        try: st.sky_type = 'NISHITA'
        except TypeError: pass
        try:
            st.sun_elevation = math.radians(max(el, -4)); st.sun_rotation = math.radians(sun_az); st.air_density = 1.6; st.dust_density = 3.0
            st.altitude = 30
        except AttributeError: pass
        nt.links.new(st.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = strength * (0.35 if el < 0 else 0.25)
    else:
        bg.inputs['Color'].default_value = (0.012, 0.016, 0.035, 1); bg.inputs['Strength'].default_value = strength
    bpy.context.scene.world = w
    if el > -5:
        ld = bpy.data.lights.new('sun', 'SUN'); ld.energy = {True: 3.5, False: 1.2}[el > 8] * strength; ld.angle = math.radians(1.5)
        warm = np.clip((el + 2) / 30, 0, 1)
        ld.color = (1.0, 0.55 + 0.4 * warm, 0.3 + 0.6 * warm)
        o = bpy.data.objects.new('sun', ld); bpy.context.scene.collection.objects.link(o)
        o.rotation_euler = (math.radians(90 - max(el, 0.5)), 0, math.radians(sun_az + 180)); return o
    return None


def fac_mat(kind, seed, lit=0.35, bays=4, floors=4, emit=1.5, rough=0.8):
    a = TX.facade(kind, seed, lit=lit, bays=bays, floors=floors)
    m = PC.mat(('fac', kind, seed, lit), tex=a[..., :3], rough=rough)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; t = [nd for nd in nt.nodes if nd.type == 'TEX_IMAGE'][0]
    t.interpolation = 'Closest' if False else 'Linear'
    im2 = PC.img_of(('facl', kind, seed, lit), np.repeat(a[..., 3:4], 3, -1)); t2 = nt.nodes.new('ShaderNodeTexImage'); t2.image = im2
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    nt.links.new(t.outputs['Color'], mul.inputs[6]); nt.links.new(t2.outputs['Color'], mul.inputs[7])
    nt.links.new(mul.outputs[2], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    return m


FACK = ['redbrick', 'brownbrick', 'tenement', 'prewar', 'brownstone', 'yellowbrick']


def building(x0, x1, y, h, kind, seed, lit=0.35, depth=10.0, face='+y', emit=1.5, shop=None, night=True):
    """A building front from x0 to x1 at y (facing +y or -y), h tall, its facade tiled one cell per ~3 m; a shop
    front on the ground floor."""
    kinds = [k for k in FACK if k in getattr(TX, 'FACADES', {})] or list(getattr(TX, 'FACADES', {}).keys())
    kind = kind if kind in TX.FACADES else kinds[seed % len(kinds)]
    w = x1 - x0; bays = max(1, int(round(w / 3.0))); floors = max(1, int(round((h - 4.0) / 3.1)))
    m = fac_mat(kind, seed, lit, bays=bays, floors=floors, emit=emit)
    sgn = 1 if face == '+y' else -1; yb = y - sgn * depth
    PC.box((x0, min(y, yb), 0), (x1, max(y, yb), h), PC.mat(('side', kind), color=(0.35, 0.28, 0.24), rough=0.9), name='bld')
    PC.quad((x0, y + sgn * 0.02, 4.0), (x1, y + sgn * 0.02, 4.0), (x1, y + sgn * 0.02, h), (x0, y + sgn * 0.02, h), m,
            uv=((0, 0), (1, 0), (1, 1), (0, 1)) if sgn > 0 else ((1, 0), (0, 0), (0, 1), (1, 1)), name='facade')
    PC.box((x0 - 0.1, y - 0.15 * sgn - 0.15, h), (x1 + 0.1, y + 0.3 * sgn + 0.15, h + 0.45), PC.mat('cornice', color=(0.3, 0.26, 0.22), rough=0.8), name='cornice')
    if shop:
        sf = TX.storefront(shop, seed, night=night)
        ms = PC.mat(('shop', shop, seed), tex=sf[..., :3], rough=0.6)
        nt = ms.node_tree; b = nt.nodes['Principled BSDF']; t = [nd for nd in nt.nodes if nd.type == 'TEX_IMAGE'][0]
        im2 = PC.img_of(('shopl', shop, seed), np.repeat(sf[..., 3:4], 3, -1)); t2 = nt.nodes.new('ShaderNodeTexImage'); t2.image = im2
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
        nt.links.new(t.outputs['Color'], mul.inputs[6]); nt.links.new(t2.outputs['Color'], mul.inputs[7]); nt.links.new(mul.outputs[2], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 2.0 if night else 0.3
        PC.quad((x0, y + sgn * 0.03, 0), (x1, y + sgn * 0.03, 0), (x1, y + sgn * 0.03, 4.0), (x0, y + sgn * 0.03, 4.0), ms,
                uv=((0, 0), (1, 0), (1, 1), (0, 1)) if sgn > 0 else ((1, 0), (0, 0), (0, 1), (1, 1)), name='shop')
    else:
        PC.quad((x0, y + sgn * 0.03, 0), (x1, y + sgn * 0.03, 0), (x1, y + sgn * 0.03, 4.0), (x0, y + sgn * 0.03, 4.0), m,
                uv=((0, 0), (1, 0), (1, 0.25), (0, 0.25)) if sgn > 0 else ((1, 0), (0, 0), (0, 0.25), (1, 0.25)), name='ground')


def ground(x0, x1, y0, y1, kind='sidewalk', seed=1, z=0.0, uvs=1.0, wet=False):
    a = TX.sidewalk(seed) if kind == 'sidewalk' else TX.asphalt(seed, wet=wet)
    m = PC.mat(('gr', kind, seed, wet), tex=a[..., :3], rough=0.35 if wet else 0.85)
    PC.box((x0, y0, z - 0.2), (x1, y1, z), m, uv_scale=uvs, name=kind)


def extra(spec, name, loc, heading=0.0, top='tee', topc=None, sub=0, sleeve='short', cap_=None):
    """A background person (subdiv 0): spec as hero.person wants, dressed; returns the Hero, posed at rest."""
    c = dict(male=1, age=35, skin='brown', weight=0.5, hair='short', hairc=(20, 18, 16), top='tank', topc=(60, 60, 60), legs='jeans',
             legc=(40, 48, 70), shoes='sneaker', beard=False); c.update(spec); c['name'] = name; c['dressed'] = True
    h = HR.person(c, name, subdiv=sub)
    if top: HR.garment(h, top, topc or c['topc'], sleeve=sleeve)
    if cap_: PC.cap(h, cap_, sticker=False)
    h.rig.location = loc; h.rig.rotation_euler = (0, 0, heading)
    return h


def mouth_of(h):
    return h.rig.matrix_world @ Vector((0, h.L['eyeL'][1] + 0.028, h.L['mouth']))


def posed(h, p_rest, bone='head'):
    """Where a rest-pose point riding `bone` is now (after the pose; call view_layer.update first)."""
    pb = h.rig.pose.bones[bone]
    return h.rig.matrix_world @ (pb.matrix @ (pb.bone.matrix_local.inverted() @ Vector(p_rest)))


def mouth_now(h): return posed(h, (0, h.L['eyeL'][1] + 0.028, h.L['mouth']))


def head_of(h):
    return h.rig.matrix_world @ h.rig.data.bones['head'].head_local


def face_of(h):
    return h.rig.matrix_world @ ((Vector(h.L['eyeL']) + Vector(h.L['eyeR'])) / 2)


def eye_light(cam_p, target, power=2.0):
    """A small, soft light from just by the lens: the catchlight that makes eyes wet."""
    return PC.area(tuple(Vector(cam_p) + Vector((0.15, 0.0, 0.25))), tuple(target), power, (1, 0.96, 0.9), 0.25)


# ------------------------------------------------------------------------------------------------ variation
# 2026-12-19, Dylan: "content that's different everyday". Every moment draws its picture from a few axes: the camera
# (another side or height), the hour or weather where the place allows, how many people, and what they wear.
# `turn` (how many times the page has shown this moment, counted by studio/postcard_plan.py from recipes.json) walks
# the camera and the hour in order, so two showings in a row never share them; without it the seed rolls them. Clothes
# always come from the seed. A knob named like the axis (`cam`, `time`, ...) forces it. What was drawn goes to
# shot.json (`variant`).
WEAR = [(170, 60, 50), (60, 70, 90), (240, 240, 236), (40, 60, 100), (150, 110, 60), (52, 70, 58), (200, 190, 160), (120, 30, 40), (36, 38, 44),
        (230, 170, 60), (110, 140, 170), (200, 120, 140), (90, 110, 80), (220, 200, 205), (30, 90, 110), (150, 150, 155)]
CAPS = [(20, 22, 28), (140, 30, 30), (24, 30, 60), (230, 228, 220), (30, 70, 50), (90, 60, 30)]


def vary(k, name, opts, step=1):
    """The option of axis `name` for this render: a forced knob, else the page's turn (in order), else the seed."""
    v = k.get(name)
    if v not in opts:
        if k.get('turn') is not None: v = opts[(int(k['turn']) * step) % len(opts)]
        elif k.get('seed') is not None: v = random.Random('%s/%s' % (k['seed'], name)).choice(opts)
        else: v = opts[0]
    k.setdefault('variant', {})[name] = v; return v


def wear(k, slot, base, pal=None):
    """A piece of clothing's colour: the seed's pick from the wardrobe (the built colour without a seed)."""
    if k.get('seed') is None or k.get('wardrobe') == 'base': return base
    return random.Random('%s/wear/%s' % (k['seed'], slot)).choice(pal or WEAR)


def cams_of(S, k, cam, shots, dur=None, focus=None, drift=0.006):
    """Register a moment's cameras (name -> (p0, p1, l0, l1, lens[, focus])) and make the drawn one 'a', the one
    rendered. Every camera stays reachable by its own name (`--cam`), for frame checks."""
    name = vary(k, 'cam', list(shots))
    for n, c in shots.items():
        p0, p1, l0, l1, lens = c[:5]; fo = c[5] if len(c) > 5 else focus
        S.cams[n] = move(cam, p0, p1, l0, l1, focus=fo, lens=lens, dur=dur or S.dur, drift=drift, seed=3 + len(S.cams))
    S.cams['a'] = S.cams[name]; return name


# ------------------------------------------------------------------------------------------------ the moments
MOMENTS = {}


def moment(name, place, time_, caption=None):
    def deco(fn):
        MOMENTS[name] = dict(fn=fn, place=place, time=time_, caption=caption); return fn
    return deco


@moment('pizza', 'a slice shop on Graham Av, Williamsburg', 'night')
def pizza(k):
    """Night at the slice shop: a kid in a fitted folds his slice and takes the first bite; behind him the counterman
    rocks the cutter through a fresh pie under the heat lamps, a customer waits, the deck ovens glow."""
    sc = PC.setup(k.get('samples', 24)); PC.world((0.05, 0.05, 0.07), 0.25); sc.view_settings.exposure = -0.6
    S = Shot(dur=k.get('dur', 2.8))
    c = dict(name='kid', male=1, age=19, skin='brown', weight=0.42, hair='short', hairc=(14, 12, 10), top='tank', topc=(40, 40, 46),
             legs='jeans', legc=(40, 50, 80), shoes='sneaker', beard=False, eyec=(50, 34, 22), dressed=True)
    h = HR.person(c, 'kid'); HR.garment(h, 'hoodie', wear(k, 'kid', (52, 70, 58)), sleeve='long'); PC.cap(h, wear(k, 'kidcap', (20, 22, 28), CAPS))
    h.rig.rotation_euler = (0, 0, math.radians(-14))
    bpy.context.view_layer.update()
    R = A.Hand(h, 'R', grip='fold'); Lh = A.Hand(h, 'L', grip='plate')
    S.hero(h)
    mouth = mouth_of(h); head = head_of(h); fwd = h.rig.matrix_world.to_3x3() @ V(0, 1, 0); side = h.rig.matrix_world.to_3x3() @ V(1, 0, 0)
    sl = slice_obj('slice'); slb = slice_obj('sliceb', bitten=0.28)
    kb = h.mesh.data.shape_keys.key_blocks
    plate = PC.cylinder((0, 0, 0), 0.1, 0.004, PC.mat('plate', color=(0.93, 0.92, 0.88), rough=0.75), n=28, name='plate')
    grease = PC.cylinder((0.01, 0.02, 0.0045), 0.04, 0.0005, PC.mat('grease', color=(0.8, 0.62, 0.35), rough=0.3), n=16, name='grease'); grease.parent = plate
    h.lids = 0.18
    def hands(t):
        A.live(h, t, seed=3, blinks=(0.45, 2.35), look=(0.0, 0.05 - 0.04 * seg(t, 0.3, 1.0) + 0.06 * seg(t, 1.6, 2.3)))
        A.add(h, 'neck01', dx=-0.08 * seg(t, 0.8, 1.2) + 0.08 * seg(t, 1.5, 2.0))
        bpy.context.view_layer.update(); mouth = mouth_now(h)
        up = seg(t, 0.15, 1.05); bite = seg(t, 1.05, 1.3) - seg(t, 1.45, 1.75) * 0.6; away = seg(t, 1.5, 2.1)
        # the slice's tip at the lips at the bite; before it, low and flat at the chest; after, a little down and out
        # the crust in the hand in front of the face, a little higher than the mouth; the tip angled down into it
        tip = (mouth + fwd * 0.12 + side * 0.06 - V(0, 0, 0.12)).lerp(mouth + fwd * 0.02, up).lerp(mouth, bite).lerp(mouth + fwd * 0.06 - V(0, 0, 0.03), away)
        L_ = 0.26 * (1 - 0.28 * (t >= 1.38))
        axis = (-side * 0.8 - fwd * 0.25 - V(0, 0, 0.14 + 0.2 * (1 - up))).normalized()      # crust -> tip: in from his right, down into the mouth
        fing = (V(0, 0, 1) - axis * axis.z).normalized()
        g = A.GRIPS['fold']['at']
        R.set(V(0, 0, 0), fing, axis); Tv, Yv, Zv = R.D.col[0], R.D.col[1], R.D.col[2]
        crust = tip - axis * (L_ + 0.012)
        R.set(crust - Tv * g[0] - Yv * g[1] - Zv * g[2], fing, axis)
        pz = mouth - V(0, 0, 0.55) + fwd * 0.22 - side * 0.06 + V(0, 0, 0.01 * math.sin(t * 2))
        Lh.set(pz, fwd * 0.9 + side * 0.35, V(0, 0, 1))
        bpy.context.view_layer.update()
        R.hold(sl if t < 1.38 else slb); (slb if t < 1.38 else sl).hide_render = True; (sl if t < 1.38 else slb).hide_render = False
        Lh.hold(plate, off=(0.0, 0.03, 0.0))
        chew = (0.12 + 0.1 * math.sin((t - 1.6) * 14)) * seg(t, 1.6, 1.8)
        kb['open'].value = 0.5 * seg(t, 0.85, 1.12) - 0.42 * seg(t, 1.3, 1.45) + chew * 0.5
        kb['smile'].value = 0.12 + 0.15 * seg(t, 1.9, 2.5); kb['browup'].value = 0.25 * seg(t, 1.9, 2.4); kb['browup2'].value = 0.2 * seg(t, 1.9, 2.4)
    S.on(hands)
    # the shop: the counter of pies under the heat lamps, the counterman, a waiting customer, deck ovens, the menu board
    wall = tiles((0.8, 0.78, 0.72), cells=16, seed=4, dirt=0.5); wall[:40] = wall[:40] * np.array((0.75, 0.2, 0.15))
    PC.box((-4, -4.2, 0), (4, -4.1, 3.2), PC.mat('pwall', tex=wall, rough=0.4), uv_scale=3.0, name='pwall')
    PC.box((-4, -4.2, -0.05), (4, 2.5, 0.0), PC.mat('pfloor', tex=tiles((0.55, 0.52, 0.48), (0.22, 0.2, 0.19), cells=8, seed=5, dirt=0.5), rough=0.45), uv_scale=6.0, name='pfloor')
    PC.box((-4, -4.2, 3.1), (4, 2.5, 3.2), PC.mat('pceil', color=(0.5, 0.48, 0.44), rough=0.9), name='pceil')
    PC.box((-4.1, -4.2, 0), (-4.0, 2.5, 3.2), PC.mat('pside', tex=wood_panel(seed=7, base=(0.36, 0.2, 0.12)), rough=0.6), name='pside')
    ctr_y = -1.6
    PC.box((-2.6, ctr_y - 0.45, 0), (1.6, ctr_y + 0.45, 0.95), PC.mat('pctr', tex=tiles((0.62, 0.16, 0.1), (0.85, 0.82, 0.75), cells=12, seed=8, dirt=0.35), rough=0.5), uv_scale=2.0, name='pctr')
    PC.box((-2.62, ctr_y - 0.47, 0.95), (1.62, ctr_y + 0.47, 0.99), PC.mat('pctrtop', color=(0.66, 0.66, 0.66), rough=0.25, metal=0.85), name='pctrtop')
    glass = bpy.data.materials.new('sneeze'); glass.use_nodes = True; gb = glass.node_tree.nodes['Principled BSDF']; gb.inputs['Roughness'].default_value = 0.05; gb.inputs['Alpha'].default_value = 0.12
    PC.box((-2.6, ctr_y + 0.3, 0.99), (1.6, ctr_y + 0.31, 1.45), glass, name='sneeze')
    for i, (px, miss) in enumerate(((-2.0, 3), (-1.35, 0), (-0.7, 5), (0.0, 2), (0.7, 6))):
        pie((px, ctr_y - 0.05, 0.99), missing=miss, seed=i + 1)
    for px in (-1.7, -0.4, 0.9):                                                # heat lamps over the pies
        PC.cylinder((px, ctr_y, 1.55), 0.09, 0.12, PC.mat('lampshade', color=(0.75, 0.2, 0.12), rough=0.4, metal=0.5), r2=0.05, n=16, name='shade')
        PC.point((px, ctr_y, 1.52), 28, (1.0, 0.62, 0.32), 0.06)
    for i, z0 in enumerate((0.55, 1.45)):                                       # stacked deck ovens, their doors glowing at the seams
        PC.box((-3.0, -4.08, z0), (-0.4, -3.1, z0 + 0.75), PC.mat('oven', color=(0.42, 0.42, 0.43), rough=0.3, metal=0.8), name='oven')
        PC.quad((-2.8, -3.09, z0 + 0.3), (-0.6, -3.09, z0 + 0.3), (-0.6, -3.09, z0 + 0.36), (-2.8, -3.09, z0 + 0.36), PC.mat('ovenglow', emit=(1.0, 0.42, 0.12), emit_k=8.0), name='ovenseam')
        PC.cylinder_between(V(-2.6, -3.03, z0 + 0.5), V(-0.8, -3.03, z0 + 0.5), 0.012, PC.mat('handle', color=(0.7, 0.7, 0.7), metal=1.0, rough=0.3))
    PC.point((-1.7, -3.0, 0.95), 25, (1.0, 0.5, 0.2), 0.3)
    for kk, (txt, fg, bg) in enumerate((('PLAIN SLICE   2.75', (250, 248, 236), (24, 22, 22)), ('PEPPERONI   3.50', (250, 248, 236), (24, 22, 22)),
                                         ('SICILIAN   3.75', (250, 248, 236), (24, 22, 22)), ('GARLIC KNOTS   5 FOR 2', (250, 214, 70), (24, 22, 22)))):
        zz = 2.85 - kk * 0.26
        PC.quad((0.0, -4.08, zz - 0.24), (2.6, -4.08, zz - 0.24), (2.6, -4.08, zz), (0.0, -4.08, zz), PC.mat('menu%d' % kk, tex=PC.sign_tex(txt, fg, bg), rough=0.5, emit_k=0.5),
                uv=((1, 0), (0, 0), (0, 1), (1, 1)), name='menu')
    PC.box((2.7, -4.08, 0.0), (3.4, -3.5, 1.9), PC.mat('sodafridge', tex=PC.grime(TX.shelves(8, fridge=True)[..., :3], 2), rough=0.15, emit_k=0.9), uv_scale=1.5, name='fridge')
    for kk in range(4):                                                         # framed photos on the side wall
        PC.box((-3.99, -3.5 + kk * 0.6, 1.6), (-3.97, -3.1 + kk * 0.6, 2.05), PC.mat('frame%d' % kk, tex=PC.grime(TX.newspaper(kk + 9)[..., :3], kk), rough=0.3), name='photo')
    # the counterman rocking the cutter through a pie; a customer at the counter
    cm = extra(dict(age=52, skin='light', weight=0.72, hair='short', hairc=(70, 64, 58), beard=True), 'counterman', (-0.6, ctr_y - 0.85, 0), heading=0.0, top='tee', topc=(236, 236, 230))
    cR = A.Hand(cm, 'R', grip='rod'); cL = A.Hand(cm, 'L', grip='flat')
    knife = PC.box((-0.2, -0.004, -0.03), (0.2, 0.004, 0.03), PC.mat('rocker', color=(0.8, 0.8, 0.82), metal=1.0, rough=0.25), name='rocker')
    S.hero(cm)
    cust = extra(dict(age=30, skin='tan', weight=0.55, hair='short', hairc=(30, 22, 16), male=0), 'cust', (0.95, ctr_y + 0.75, 0), heading=math.radians(170), top='hoodie', topc=(120, 30, 40), sleeve='long')
    S.hero(cust)
    pie((-0.62, ctr_y - 0.05, 0.99), missing=0, seed=9, tray=False)
    def back(t):
        rock = math.sin(t * 5.0); z_ = 1.06 + 0.035 * max(0, rock)
        cR.set(V(-0.45, ctr_y - 0.05 + 0.08 * rock, z_ + 0.03), V(0, 1, -0.2), V(0, 0, -1))
        cL.set(V(-0.85, ctr_y - 0.1, 1.04), V(0.6, 1, 0), V(0, 0, -1))
        bpy.context.view_layer.update(); cR.hold(knife)
        A.live(cm, t, seed=7, look=(0.0, -0.35)); A.live(cust, t, seed=11, look=(0.2 * seg(t, 1.0, 1.8), -0.1))
        A.add(cm, 'spine03', dx=-0.15)
    S.on(back)
    # the street outside the window behind the camera: neon and a red glow on him; the room's own fluorescent; heat lamps rim him
    neon = PC.mat('neon', emit=(1.0, 0.16, 0.2), emit_k=14.0)
    for kk in range(6): PC.box((-1.2 + kk * 0.32, 2.45, 2.0), (-1.14 + kk * 0.32, 2.47, 2.4), neon, name='neon')
    PC.area((-1.5, 2.0, 2.0), head, 40, (1.0, 0.3, 0.3), 1.5)
    PC.area((1.4, 1.4, 2.6), head, 85, (1.0, 0.86, 0.72), 0.8, spread=45)
    PC.area((-0.8, -1.0, 2.3), head + V(0, -0.05, 0.05), 60, (1.0, 0.6, 0.3), 0.6)
    for yy in (-2.8, -0.8, 1.2):
        PC.quad((-0.6, yy - 0.3, 3.08), (0.6, yy - 0.3, 3.08), (0.6, yy + 0.3, 3.08), (-0.6, yy + 0.3, 3.08), PC.mat('flw', emit=(1.0, 0.88, 0.72), emit_k=3.0), name='fluoro')
    cam = camera_rig(lens=42, fstop=4.0)
    face = face_of(h)
    p0 = face + fwd * 1.5 - side * 0.12 - V(0, 0, 0.1); p1 = face + fwd * 1.36 - side * 0.1 - V(0, 0, 0.095)
    look = face - V(0, 0, 0.2) + side * 0.13 + fwd * 0.05                   # chest up: the face, the hand and the slice
    PC.area(tuple(face + fwd * 0.9 - V(0, 0, 0.55)), tuple(face), 38, (1.0, 0.8, 0.6), 0.9)      # bounce off the counter: eyes under the brim
    cams_of(S, k, cam, {'counter': (face + fwd * 2.3 + side * 0.8 - V(0, 0, 0.12), face + fwd * 2.15 + side * 0.75 - V(0, 0, 0.12), face - V(0, 0, 0.22) + side * 0.05, face - V(0, 0, 0.21) + side * 0.05, 34),   # 2026-12-19: back from the bite (the close-up showed the slice edge-on): him, the pies, the counterman
                        'side': (face + fwd * 1.5 - side * 1.25 - V(0, 0, 0.05), face + fwd * 1.4 - side * 1.15 - V(0, 0, 0.05), face - V(0, 0, 0.14) + fwd * 0.1, face - V(0, 0, 0.13) + fwd * 0.1, 38),
                        },                                                      # (the old close-up showed the slice edge-on: out)
            focus=lambda t: face_of(h) + fwd * 0.06)
    def hand_cam(t):                                                            # a check camera: the hand, the slice and the mouth from the side
        p = face_of(h) + side * 0.55 + fwd * 0.35 - V(0, 0, 0.08); l = mouth_of(h) + fwd * 0.12
        cam.location = p; cam.rotation_quaternion = (l - p).to_track_quat('-Z', 'Y'); cam.data.dof.focus_distance = (l - p).length
    S.cams['hand'] = hand_cam
    eye_light(p0, head, 3.0)
    S.caption = 'a dollar slice on Graham Av'
    return S


@moment('coffee', 'a bodega on Myrtle Av, Bed-Stuy', 'morning')
def coffee(k):
    """Early at the corner bodega: a regular in reading glasses lifts the blue-and-white cup and sips, steam off it;
    behind him the clerk under the register lamp hands a bag across to a woman, the cat on the counter flicks its
    tail; the lotto screen, the shelves, the cold fridge glow."""
    sc = PC.setup(k.get('samples', 24)); PC.world((0.32, 0.28, 0.24), 0.12); sc.view_settings.exposure = -0.9
    S = Shot(dur=k.get('dur', 2.8))
    c = dict(name='regular', male=1, age=58, skin='olive', weight=0.62, hair='short', hairc=(52, 48, 46), top='tank', topc=(142, 150, 120),
             legs='slacks', legc=(48, 46, 50), shoes='leather', beard=True, eyec=(70, 48, 30), dressed=True)
    h = HR.person(c, 'regular'); HR.garment(h, 'shirt', wear(k, 'regular', (92, 112, 140)), sleeve='short'); PC.glasses(h)
    h.rig.rotation_euler = (0, 0, math.radians(18)); bpy.context.view_layer.update()
    R = A.Hand(h, 'R', grip='cup'); Lh = A.Hand(h, 'L', grip='flat')
    S.hero(h)
    mouth = mouth_of(h); head = head_of(h); M3 = h.rig.matrix_world.to_3x3(); fwd = M3 @ V(0, 1, 0); side = M3 @ V(1, 0, 0)
    cup = PC.cylinder((0, 0, -0.058), 0.033, 0.112, PC.mat('cup', tex=PC.cup_tex(), rough=0.45), r2=0.042, name='cup')
    lid = PC.cylinder((0, 0, 0.051), 0.04, 0.002, PC.mat('coffee', color=(0.16, 0.08, 0.035), rough=0.1), n=24, name='coffee'); lid.parent = cup
    st, stf = steam_anim((0, 0, 0.052), n=3, seed=2, k=0.3, w=0.06, hgt=0.15)
    for o in st: o.parent = cup
    kb = h.mesh.data.shape_keys.key_blocks
    def act_(t):
        up = seg(t, 0.1, 1.05); tilt = seg(t, 0.95, 1.35) - seg(t, 1.9, 2.3); down = seg(t, 1.95, 2.6)
        kb['purse'].value = 0.4 * seg(t, 0.8, 1.1) * (1 - down); kb['browup'].value = 0.15 + 0.15 * seg(t, 2.1, 2.6); kb['browup2'].value = 0.12
        h.lids = 0.35 * seg(t, 0.7, 1.2) * (1 - seg(t, 2.0, 2.4)) + 0.12
        A.live(h, t, seed=5, blinks=(0.3, 2.45), look=(0.0, -0.12 * up + 0.12 * down))
        A.add(h, 'neck01', dx=-0.05 * up + 0.05 * tilt)
        for e in ('eye.L', 'eye.R'):
            if e in h.base: A.add(h, e, dx=-0.3 * (1 - down * 0.7))
        bpy.context.view_layer.update(); mouth = mouth_now(h)
        rim_at = mouth + fwd * 0.03 - V(0, 0, 0.008)
        low = mouth + fwd * 0.2 + side * 0.06 - V(0, 0, 0.3)
        cen = low.lerp(rim_at + fwd * 0.04 - V(0, 0, 0.065), up).lerp(rim_at + fwd * 0.07 - V(0, 0, 0.17), down)
        # the hand on the cup's side away from the face, the cup tipping towards him as he drinks
        ang = math.radians(28) * tilt
        upv = (V(0, 0, 1) * math.cos(ang) - fwd * math.sin(ang)).normalized()
        palm_dir = (-side * 0.85 + fwd * 0.5).normalized(); palm_dir = (palm_dir - upv * palm_dir.dot(upv)).normalized()
        fingers = upv.cross(palm_dir) * R.hand_s * -1
        g = A.GRIPS['cup']['at']; palm = cen - palm_dir * g[2] - fingers * g[1]
        R.set(palm, fingers, palm_dir)
        Lh.set(mouth + fwd * 0.3 - side * 0.12 - V(0, 0, 0.58), fwd * 0.9 - side * 0.3, V(0, 0, -1))
        bpy.context.view_layer.update(); R.hold(cup)
        stf(t)
        for o in st: o.hide_render = tilt > 0.4
    S.on(act_)
    # the bodega, lived in and darker: wood panel and painted brick, shelves packed, the lotto screen, the register under its lamp
    PC.box((-3.4, -3.9, 0.0), (2.6, -3.8, 3.0), PC.mat('backwall', tex=PC.grime(np.ones((256, 256, 3), np.float32) * np.array((0.62, 0.55, 0.42)), 7, 0.45), rough=0.85), name='backwall')
    PC.box((-3.5, -3.9, 0.0), (-3.4, 1.5, 3.0), PC.mat('sidewall', tex=wood_panel(seed=3, base=(0.33, 0.22, 0.14)), rough=0.6), uv_scale=2.0, name='side')
    PC.box((-3.5, -3.9, -0.05), (2.6, 1.6, 0.0), PC.mat('floor', tex=tiles((0.6, 0.58, 0.54), (0.24, 0.23, 0.22), cells=8, seed=2, dirt=0.55), rough=0.5), uv_scale=7.0, name='floor')
    PC.box((-3.5, -3.9, 2.95), (2.6, 1.6, 3.05), PC.mat('ceil', tex=tiles((0.72, 0.7, 0.64), cells=6, seed=6, grout=(0.5, 0.48, 0.44), dirt=0.6), rough=0.9), uv_scale=3.0, name='ceil')
    ry = -2.2
    PC.box((-2.7, ry - 0.4, 0.0), (0.2, ry + 0.4, 1.0), PC.mat('regctr', tex=wood_panel(seed=4, base=(0.4, 0.26, 0.15)), rough=0.55), uv_scale=1.5, name='regctr')
    PC.box((-2.72, ry - 0.42, 1.0), (0.22, ry + 0.42, 1.04), PC.mat('regtop', color=(0.3, 0.28, 0.26), rough=0.3), name='regtop')
    plex = bpy.data.materials.new('plex'); plex.use_nodes = True; pb_ = plex.node_tree.nodes['Principled BSDF']; pb_.inputs['Roughness'].default_value = 0.15; pb_.inputs['Alpha'].default_value = 0.1
    PC.box((-2.7, ry + 0.38, 1.04), (0.2, ry + 0.39, 2.1), plex, name='plexi')
    PC.box((-1.9, ry - 0.2, 1.04), (-1.5, ry + 0.15, 1.28), PC.mat('register', color=(0.08, 0.08, 0.09), rough=0.4), name='register')
    PC.box((-1.25, ry - 0.3, 1.04), (-0.85, ry - 0.0, 1.34), PC.mat('lotto', color=(0.05, 0.05, 0.06), rough=0.3), name='lotto')
    PC.quad((-1.22, ry + 0.001, 1.08), (-0.88, ry + 0.001, 1.08), (-0.88, ry + 0.001, 1.3), (-1.22, ry + 0.001, 1.3), PC.mat('lottoscr', emit=(0.2, 0.7, 1.0), emit_k=3.0), name='lottoscr')
    for kk in range(10):                                                        # the scratch-off ticket dispenser over the counter
        PC.box((-2.6 + kk * 0.2, ry - 0.3, 2.15), (-2.42 + kk * 0.2, ry - 0.25, 2.55), PC.mat('tix%d' % kk, color=[(0.9, 0.3, 0.2), (0.2, 0.6, 0.9), (0.95, 0.8, 0.2), (0.3, 0.75, 0.35)][kk % 4], rough=0.4, emit=(1, 1, 1), emit_k=0.0), name='tix')
    PC.bodega_cat((-0.25, ry - 0.05, 1.04), heading=0.9)
    tail = [o for o in bpy.data.objects if o.name.startswith('tail')]
    PC.point((-1.3, ry, 2.35), 70, (1.0, 0.8, 0.55), 0.3)                       # the register lamp: the clerk is lit
    PC.cylinder((-1.3, ry, 2.4), 0.16, 0.12, PC.mat('lampsh', color=(0.15, 0.3, 0.2), rough=0.5), r2=0.06, n=16, name='lampshade')
    goods_shelf(-3.3, -0.5, -3.4, 0.95, 2.6, levels=4, depth=0.35, seed=3, face=1)                  # behind the register
    goods_shelf(0.4, 2.1, -3.4, 0.0, 2.0, levels=5, depth=0.4, seed=5, face=1)
    goods_shelf(0.6, 2.1, -0.6, 0.0, 1.5, levels=4, depth=0.35, seed=9, face=1)                     # an aisle end
    goods_shelf(-3.35, -2.9, 1.2, 0.0, 2.0, levels=5, depth=0.4, seed=12, face=-1, fridge=True)
    for kk, (txt, fg, bg) in enumerate((('HOT COFFEE  1.50', (250, 250, 240), (150, 28, 28)), ('BACON EGG & CHEESE', (30, 30, 30), (240, 200, 60)), ('ATM INSIDE', (250, 250, 250), (30, 70, 150)))):
        x0 = -3.3 + kk * 1.05
        PC.quad((x0, -3.79, 2.62), (x0 + 0.98, -3.79, 2.62), (x0 + 0.98, -3.79, 2.9), (x0, -3.79, 2.9), PC.mat('sign%d' % kk, tex=PC.sign_tex(txt, fg, bg), rough=0.5, emit_k=0.9),
                uv=((1, 0), (0, 0), (0, 1), (1, 1)), name='sign')
    clerk = extra(dict(age=33, skin='brown', weight=0.48, hair='short', hairc=(16, 14, 12), beard=True), 'clerk', (-1.3, ry - 0.75, 0.0), heading=math.radians(-8), top='tee', topc=(36, 38, 44))
    custm = extra(dict(male=0, age=40, skin='dark', weight=0.6, hair='bun', hairc=(14, 12, 10)), 'custw', (-1.05, ry + 0.95, 0.0), heading=math.radians(195), top='hoodie', topc=wear(k, 'custw', (150, 110, 70)), sleeve='long')
    bagR = A.Hand(clerk, 'R', grip='pinch'); bagL = A.Hand(clerk, 'L', grip='flat'); wR = A.Hand(custm, 'R', grip='relax')
    bag = PC.box((-0.09, -0.06, -0.2), (0.09, 0.06, 0.02), PC.mat('bag', color=(0.62, 0.48, 0.3), rough=0.9), name='bag')
    S.hero(clerk); S.hero(custm)
    def back(t):
        u = seg(t, 0.4, 1.6)
        p = V(-1.35, ry - 0.25, 1.32).lerp(V(-1.05, ry + 0.3, 1.3), u)
        bagR.set(p, V(0, 1, 0), V(-1, 0, 0)); bagL.set(V(-1.6, ry - 0.2, 1.08), V(0.3, 1, 0), V(0, 0, -1))
        reach = seg(t, 1.3, 1.9)
        wR.set(V(-0.85, ry + 0.75, 1.0).lerp(V(-1.0, ry + 0.38, 1.25), reach), V(-0.3, -1, 0.2), V(-1, 0, 0))
        bpy.context.view_layer.update(); bagR.hold(bag, off=(0, 0, 0))
        A.live(clerk, t, seed=8, look=(0.1, -0.15 + 0.15 * u)); A.live(custm, t, seed=12, look=(-0.1, 0.0))
        for o in tail: o.rotation_euler = (0, 0, 0.9 + 0.25 * math.sin(t * 3.0))
    S.on(back)
    # light: low morning sun through the door (from camera right), the shop's fluorescents, the fridges' cold rim
    PC.area((2.6, 2.6, 2.0), head, 170, (1.0, 0.76, 0.5), 2.2, spread=50)
    PC.area((-1.2, 1.8, 1.7), head, 75, (0.95, 0.93, 0.9), 2.0)
    PC.area((1.4, -1.0, 2.2), head + V(0, -0.06, 0.03), 90, (0.72, 0.86, 1.0), 0.6)
    for yy in (-2.8, -0.9):
        PC.quad((-1.2, yy - 0.15, 2.93), (0.6, yy - 0.15, 2.93), (0.6, yy + 0.15, 2.93), (-1.2, yy + 0.15, 2.93), PC.mat('fl', emit=(0.95, 0.97, 1.0), emit_k=2.4), name='fluoro')
    cam = camera_rig(lens=40, fstop=4.0)
    face = face_of(h)
    p0 = face + fwd * 1.3 - side * 0.5 - V(0, 0, 0.08); p1 = face + fwd * 1.15 - side * 0.45 - V(0, 0, 0.08)
    look = face - V(0, 0, 0.24) - side * 0.05
    cams_of(S, k, cam, {'near': (p0, p1, look, look + V(0, 0, 0.01), 40),
                        'shop': (face + fwd * 1.75 + side * 0.62 - V(0, 0, 0.06), face + fwd * 1.6 + side * 0.58 - V(0, 0, 0.06), face - V(0, 0, 0.1) - side * 0.22, face - V(0, 0, 0.09) - side * 0.22, 34)},   # from his other side, a step back: him, the shelves, the woman at the counter
            focus=lambda t: face_of(h) + fwd * 0.06)
    eye_light(p0, head, 2.5)
    S.caption = 'the first coffee on Myrtle'
    return S


# ------------------------------------------------------------------------------------------------ more set pieces
def relax(h, k=1.0):
    """Arms down by the sides from MakeHuman's A-pose, a little bent; hands relaxed."""
    for s, sx in (('L', -1), ('R', 1)):
        HR.turn(h, 'upperarm01.' + s, (0, 1, 0), sx * 52 * k); HR.turn(h, 'lowerarm01.' + s, (1, 0, 0), 14 * k)
    HR.curl(h, 'L', 0.25, 0.15); HR.curl(h, 'R', 0.25, 0.15)


def lamp_post(x, y, z=0.0, h=5.2, col=(1.0, 0.62, 0.3), power=600, arm=(0, 1)):
    m = PC.mat('post', color=(0.08, 0.09, 0.08), rough=0.5, metal=0.7)
    PC.cylinder((x, y, z), 0.07, h, m, n=10, r2=0.05, name='post')
    hx, hy = x + arm[0] * 1.2, y + arm[1] * 1.2
    PC.cylinder_between(V(x, y, z + h), V(hx, hy, z + h + 0.15), 0.04, m)
    PC.box((hx - 0.25, hy - 0.12, z + h - 0.05), (hx + 0.25, hy + 0.12, z + h + 0.12), m, name='head')
    PC.quad((hx - 0.22, hy - 0.1, z + h - 0.06), (hx + 0.22, hy - 0.1, z + h - 0.06), (hx + 0.22, hy + 0.1, z + h - 0.06), (hx - 0.22, hy + 0.1, z + h - 0.06), PC.mat(('bulb', col), emit=col, emit_k=40.0), name='bulb')
    ld = bpy.data.lights.new('st', 'SPOT'); ld.energy = power; ld.color = col; ld.spot_size = math.radians(120); ld.spot_blend = 0.6; ld.shadow_soft_size = 0.2
    o = bpy.data.objects.new('st', ld); bpy.context.scene.collection.objects.link(o); o.location = (hx, hy, z + h - 0.1); o.rotation_euler = (0, 0, 0)
    return o


def sign_mat(text, fg, bg, emit=0.8, w=512, h=128):
    return PC.mat(('sg', text, fg, bg), tex=PC.sign_tex(text, fg, bg, w, h), rough=0.5, emit_k=emit)


def shopfront(x0, x1, y, text, fg, bg, face=1, night=True, seed=1, awning=None):
    """A ground-floor shop: its lit sign band, a glass window with shelves glowing behind it, a door; optional awning."""
    sgn = face; yy = y + sgn * 0.04
    PC.quad((x0, yy, 3.0), (x1, yy, 3.0), (x1, yy, 3.7), (x0, yy, 3.7), sign_mat(text, fg, bg, 1.6 if night else 0.2), uv=((0, 0), (1, 0), (1, 1), (0, 1)) if sgn < 0 else ((1, 0), (0, 0), (0, 1), (1, 1)), name='shopsign')
    inside = PC.mat(('win', seed, night), tex=PC.grime(TX.shelves(seed + 20)[..., :3], seed, 0.2), rough=0.3, emit_k=1.4 if night else 0.35)
    PC.quad((x0 + 0.2, yy, 0.5), (x1 - 1.4, yy, 0.5), (x1 - 1.4, yy, 2.8), (x0 + 0.2, yy, 2.8), inside, uv=((0, 0), (1.5, 0), (1.5, 1), (0, 1)), name='shopwin')
    PC.quad((x1 - 1.2, yy, 0.0), (x1 - 0.2, yy, 0.0), (x1 - 0.2, yy, 2.5), (x1 - 1.2, yy, 2.5), PC.mat('door', color=(0.08, 0.07, 0.06), rough=0.3, emit=(1.0, 0.85, 0.6), emit_k=0.4 if night else 0.0), name='door')
    PC.box((x0, y, 0), (x1, y + sgn * 0.02, 0.5), PC.mat('kick', color=(0.2, 0.18, 0.16), rough=0.6), name='kick')
    if awning:
        PC.quad((x0, yy, 2.9), (x1, yy, 2.9), (x1, y + sgn * 1.3, 2.45), (x0, y + sgn * 1.3, 2.45), PC.mat(('awn', awning), color=awning, rough=0.8), name='awning')
    if night: PC.area(((x0 + x1) / 2, y + sgn * 0.6, 2.6), ((x0 + x1) / 2, y + sgn * 2.5, 0.0), 60, (1.0, 0.85, 0.65), x1 - x0, size_y=0.4)


def block(y, x0, x1, kinds, seed=1, face=1, night=True, shops=(), lit=0.4, hmin=14, hmax=22, depth=12):
    """A row of buildings across the street from x0 to x1 at y, each its own height and facade, shops under them."""
    rs = random.Random(seed); x = x0; k = 0
    while x < x1:
        w = rs.choice((7.5, 9.0, 10.5)); h = rs.uniform(hmin, hmax); kind = rs.choice(kinds)
        building(x, x + w, y, h, kind, seed * 10 + k, lit=lit, face='+y' if face > 0 else '-y', depth=depth, emit=2.2 if night else 0.2, night=night)
        if k < len(shops) and shops[k]:
            t_, fg, bg = shops[k]; shopfront(x + 0.3, x + w - 0.3, y, t_, fg, bg, face=face, night=night, seed=seed + k, awning=None)
        x += w; k += 1


def street(y0, y1, x0=-30, x1=30, wet=False, kerb=0.15, walk=3.5):
    """The road between two sidewalks (y0 and y1 are the building lines)."""
    ground(x0, x1, y0, y0 - walk if y0 > y1 else y0 + walk, 'sidewalk', 3, z=kerb, uvs=10.0)
    ground(x0, x1, y1, y1 + walk if y1 < y0 else y1 - walk, 'sidewalk', 4, z=kerb, uvs=10.0)
    lo, hi = sorted((y0 - walk if y0 > y1 else y0 + walk, y1 + walk if y1 < y0 else y1 - walk))
    ground(x0, x1, lo, hi, 'asphalt', 5, z=0.0, uvs=8.0, wet=wet)


def sky_city(cx, cy, dist=400, n=40, seed=3, lit=0.5, h=(40, 180), width=600, face=1):
    """A far skyline: towers with lit windows against the sky (for the river, the roofs, the el)."""
    rs = random.Random(seed)
    for i in range(n):
        x = cx - width / 2 + rs.random() * width; hh = rs.uniform(*h) * (1.6 if abs(x - cx) < width * 0.15 else 1.0); w = rs.uniform(18, 45)
        y = cy + face * (dist + rs.uniform(0, 120))
        building(x, x + w, y, hh, rs.choice(['office', 'prewar2', 'darkbrick']), 900 + i + seed * 50, lit=lit, face='-y' if face > 0 else '+y', depth=30, emit=3.0)


def cab(at, heading=0.0, lights=True):
    """A yellow cab of our own (no livery, no marks): body, cabin with glass, the roof light, wheels, head and tail lights."""
    x, y, z = at; parts = []
    yel = PC.mat('cabyel', color=(0.95, 0.68, 0.04), rough=0.25, metal=0.3)
    gl = PC.mat('cabglass', color=(0.03, 0.04, 0.05), rough=0.05, metal=0.6)
    dk = PC.mat('cabdark', color=(0.03, 0.03, 0.03), rough=0.5)
    parts.append(PC.box((-0.9, -2.4, 0.3), (0.9, 2.4, 0.95), yel, name='cabbody'))
    parts.append(PC.box((-0.82, -1.1, 0.95), (0.82, 0.9, 1.45), gl, name='cabin'))
    parts.append(PC.box((-0.8, -1.0, 1.45), (0.8, 0.8, 1.5), yel, name='cabroof'))
    parts.append(PC.box((-0.25, -0.2, 1.5), (0.25, 0.0, 1.66), PC.mat('roofsign', color=(1, 0.95, 0.8), emit=(1.0, 0.92, 0.7), emit_k=4.0 if lights else 0.3), name='roofsign'))
    for sx in (-1, 1):
        for sy in (-1.5, 1.5):
            w_ = PC.cylinder((0, 0, 0), 0.33, 0.22, dk, n=16, name='wheel'); w_.rotation_euler = (0, math.pi / 2, 0); w_.location = (sx * 0.8 - (0.11 if sx > 0 else -0.11) * 0, sy, 0.33); parts.append(w_)
        hl = PC.box((sx * 0.6 - 0.15, 2.39, 0.6), (sx * 0.6 + 0.15, 2.42, 0.75), PC.mat('headl', color=(1, 1, 1), emit=(1.0, 0.95, 0.85), emit_k=20.0 if lights else 0.5), name='headl'); parts.append(hl)
        tl = PC.box((sx * 0.65 - 0.12, -2.42, 0.6), (sx * 0.65 + 0.12, -2.39, 0.78), PC.mat('taill', color=(1, 0.1, 0.05), emit=(1.0, 0.05, 0.02), emit_k=8.0 if lights else 0.5), name='taill'); parts.append(tl)
    root = A.empty('cab'); root.location = at; root.rotation_euler = (0, 0, heading)
    for o in parts: o.parent = root
    if lights:
        for sx in (-1, 1):
            ld = bpy.data.lights.new('hb', 'SPOT'); ld.energy = 900; ld.spot_size = math.radians(50); ld.spot_blend = 0.5; ld.color = (1.0, 0.92, 0.8)
            o = bpy.data.objects.new('hb', ld); bpy.context.scene.collection.objects.link(o); o.parent = root; o.location = (sx * 0.6, 2.5, 0.7); o.rotation_euler = (math.radians(-84), 0, 0)
    return root


def seated(spec, name, loc, heading, seat=0.46, top='tee', topc=None, sleeve='short', cap_=None):
    h = extra(spec, name, (0, 0, 0), 0.0, top=top, topc=topc, sleeve=sleeve, cap_=cap_)
    A.sit(h, seat); h.rig.location.x, h.rig.location.y = loc[0], loc[1]; h.rig.location.z += loc[2] if len(loc) > 2 else 0.0
    h.rig.rotation_euler = (0, 0, heading); bpy.context.view_layer.update(); return h


def facing(frm, to): d = Vector(to) - Vector(frm); return math.atan2(-d.x, d.y)


@moment('dominoes', 'a domino table on St. Nicholas Av, Washington Heights', 'dusk')
def dominoes(k):
    """Dusk on St. Nicholas Av: four men at a card table on the sidewalk under the street lamp; one slaps his tile down
    with a crack, the tiles jump, the man across throws his head back laughing; the bodega and the farmacia lit behind,
    people passing, the sky going from orange to blue."""
    hour = vary(k, 'time', ['dusk', 'golden', 'night'])
    sc = PC.setup(k.get('samples', 24)); sky(hour, 1.0, sun_az=250); sc.view_settings.exposure = {'dusk': 0.4, 'golden': 0.0, 'night': 0.7}[hour]
    S = Shot(dur=k.get('dur', 2.8))
    tz = 0.76 + 0.15
    for lx in (-0.4, 0.4):
        for ly in (-0.4, 0.4): PC.cylinder((lx, ly, 0.15), 0.015, tz - 0.18, PC.mat('tleg', color=(0.12, 0.12, 0.12), rough=0.5, metal=0.6), n=8, name='tleg')
    top = PC.box((-0.48, -0.48, tz - 0.03), (0.48, 0.48, tz), PC.mat('ttop', tex=wood_panel(seed=5, base=(0.5, 0.36, 0.22)), rough=0.4), name='ttop')
    tile_m = PC.mat('tile', tex=_tile_tex(), rough=0.25)
    tiles_ = []
    rs = random.Random(4)
    for i in range(9):                                                          # the line of play across the table
        x = -0.36 + i * 0.075; o = PC.box((-0.035, -0.018, 0), (0.035, 0.018, 0.009), tile_m, name='dtile'); o.location = (x, 0.02 * math.sin(i), tz); o.rotation_euler = (0, 0, rs.uniform(-0.05, 0.05) + (math.pi / 2 if i in (0, 8) else 0)); tiles_.append(o)
    cast = [dict(age=64, skin='tan', weight=0.62, hair='short', hairc=(200, 196, 190), beard=True), dict(age=52, skin='brown', weight=0.7, hair='short', hairc=(22, 20, 18), beard=True),
            dict(age=58, skin='olive', weight=0.5, hair='short', hairc=(120, 116, 110)), dict(age=45, skin='dark', weight=0.55, hair='short', hairc=(14, 12, 10), beard=True)]
    tops = [('shirt', wear(k, 'dom0', (200, 190, 160))), ('tee', wear(k, 'dom1', (190, 40, 40))), ('shirt', wear(k, 'dom2', (110, 140, 170))), ('tee', wear(k, 'dom3', (240, 240, 236)))]
    men = []
    for i, (ang, c) in enumerate(zip((0, 90, 180, 270), cast)):
        a = math.radians(ang); px, py = 0.72 * math.sin(a), -0.72 * math.cos(a)
        hdg = facing((px, py, 0), (0, 0, 0))
        hh = seated(c, 'dom%d' % i, (px, py, 0.15), hdg, seat=0.47, top=tops[i][0], topc=tops[i][1], cap_=(30, 30, 34) if i == 3 else None)
        if i % 2 == 0:                                                         # a milk crate on its end, a cushion on it
            PC.box((px - 0.17, py - 0.17, 0.15), (px + 0.17, py + 0.17, 0.15 + 0.42), PC.mat(('crate', i), tex=_crate_tex([(30, 70, 160), (190, 40, 40)][i // 2]), rough=0.5), name='crate')
            PC.box((px - 0.18, py - 0.18, 0.57), (px + 0.18, py + 0.18, 0.62), PC.mat('cushion', color=(0.25, 0.2, 0.15), rough=0.9), name='cushion')
        else:                                                                  # a folding chair
            PC.box((px - 0.2, py - 0.2, 0.15 + 0.4), (px + 0.2, py + 0.2, 0.15 + 0.45), PC.mat('fchair', color=(0.35, 0.33, 0.3), rough=0.4, metal=0.5), name='chairseat')
            for lx in (-0.17, 0.17):
                for ly in (-0.17, 0.17): PC.cylinder((px + lx, py + ly, 0.15), 0.012, 0.4, PC.mat('chairleg', color=(0.4, 0.4, 0.42), metal=1.0, rough=0.3), n=6, name='chairleg')
        men.append(hh)
    hands = []
    for i, hh in enumerate(men):
        M3 = hh.rig.matrix_world.to_3x3(); fw = M3 @ V(0, 1, 0); sd = M3 @ V(1, 0, 0); base = hh.rig.matrix_world.translation
        R = A.Hand(hh, 'R', grip='pinch'); Lh = A.Hand(hh, 'L', grip='relax')
        hands.append((R, Lh, fw, sd))
        # each man's hand of tiles stood on edge in front of him
        for j in range(5):
            o = PC.box((-0.018, -0.004, 0), (0.018, 0.004, 0.07), tile_m, name='htile'); o.location = V(0, 0, tz) + (-fw) * -0.0 + V(*(0, 0, 0))
            p_ = V(0, 0, tz) - fw * -0.0; pos = V(base.x, base.y, tz) + fw * 0.3 + sd * (j - 2) * 0.04
            o.location = pos; o.rotation_euler = (0, 0, hh.rig.rotation_euler[2])
        S.hero(hh)
    slap = PC.box((-0.035, -0.018, 0), (0.035, 0.018, 0.009), tile_m, name='slaptile')
    def act_(t):
        for i, (hh, (R, Lh, fw, sd)) in enumerate(zip(men, hands)):
            base = hh.rig.matrix_world.translation; tb = V(base.x, base.y, tz)
            if i == 0:                                                         # the slap: up, a beat, then down hard onto the line
                up = seg(t, 0.2, 0.75); dn = seg(t, 0.95, 1.08)
                pa = tb + fw * 0.3 + sd * 0.12 + V(0, 0, 0.06); pb = tb + fw * 0.15 + sd * 0.15 + V(0, 0, 0.42); pc = V(0.3, 0.02, tz + 0.03)
                P_ = pa.lerp(pb, up).lerp(pc, dn) + V(0, 0, -0.01 * seg(t, 1.08, 1.2))
                R.set(P_, (fw + V(0, 0, -0.3 * (1 - dn))).normalized(), V(0, 0, -1) + sd * 0.2)
                A.add(hh, 'spine05', dx=0.12 * up - 0.1 * dn); A.add(hh, 'spine03', dx=0.06 * up)
                bpy.context.view_layer.update(); R.hold(slap)
                if t > 1.08: slap.parent = None; slap.location = (0.3, 0.02, tz); slap.rotation_euler = (0, 0, 0.05)
            else:
                ph = [0, 0.5, 1.2, 2.0][i]
                R.set(tb + fw * 0.25 + sd * 0.12 + V(0, 0, 0.05), (fw + sd * -0.3).normalized(), V(0, 0, -1) + sd * 0.3)
            Lh.set(tb + fw * 0.3 - sd * 0.15 + V(0, 0, 0.03), (fw - sd * 0.4).normalized(), V(0, 0, -1))
        kb = men[2].mesh.data.shape_keys.key_blocks                            # across the table he laughs
        lau = seg(t, 1.1, 1.4) * (1 - 0.3 * seg(t, 2.3, 2.8))
        kb['smile'].value = 0.7 * lau; kb['open'].value = 0.45 * lau * (0.8 + 0.2 * math.sin(t * 20))
        A.add(men[2], 'spine05', dx=-0.2 * lau); A.add(men[2], 'head', dx=-0.25 * lau)
        kb1 = men[1].mesh.data.shape_keys.key_blocks; kb1['browup'].value = 0.5 * seg(t, 1.1, 1.3); kb1['browup2'].value = 0.5 * seg(t, 1.1, 1.3); kb1['open'].value = 0.25 * seg(t, 1.1, 1.3)
        A.add(men[1], 'spine05', dx=-0.08 * seg(t, 1.1, 1.4))
        for i, hh in enumerate(men): A.live(hh, t, seed=20 + i, blinks=(0.6 + i * 0.4,), look=(0.0, -0.35 if i != 2 else -0.2))
        j = math.exp(-((t - 1.1) / 0.06) ** 2) if t > 1.08 else 0.0               # the line jumps at the crack
        for i, o in enumerate(tiles_): o.location.z = tz + 0.012 * j * (0.6 + 0.4 * math.sin(i * 3))
    S.on(act_)
    # the block: prewar walk-ups across St. Nicholas, their shops lit; our side's shop behind the table
    street(9.0, -3.5, wet=False)
    block(9.0, -30, 30, ['prewar', 'tenement', 'prewar2', 'tenement3'], seed=7, face=-1, night=True, hmin=13, hmax=17, shops=[None, ('FARMACIA', (255, 255, 255), (20, 120, 60)), ('SUPERMERCADO', (255, 236, 60), (180, 30, 30)), ('UNISEX BARBERIA', (255, 255, 255), (20, 60, 150)), None])
    building(-12, 12, -3.5, 18, 'prewar', 31, lit=0.4, face='+y', emit=2.0)
    shopfront(-4.0, 3.5, -3.5, 'DELI GROCERY', (255, 236, 60), (30, 30, 34), face=1, night=False, seed=3, awning=None)
    PC.quad((-4.0, -3.45, 2.95), (3.5, -3.45, 2.95), (3.5, -1.2, 2.55), (-4.0, -1.2, 2.55), PC.mat('awn', color=(0.08, 0.28, 0.14), rough=0.8), name='awning')
    PC.area((-0.3, -2.6, 2.4), (0.0, 0.0, 0.8), 120, (1.0, 0.78, 0.5), 2.0)
    PC.box((-30, -3.5, 0.0), (30, 1.0, 0.15), PC.mat('swalk', tex=TX.sidewalk(2)[..., :3], rough=0.8), uv_scale=12.0, name='ourwalk')
    lamp_post(2.2, 1.5, 0.15, arm=(0, 1), power=500)
    PC.point((-0.8, -2.8, 2.6), 60, (1.0, 0.75, 0.45), 0.3)                    # the deli's light spilling out
    PC.box((1.1, -0.6, 0.15), (1.5, -0.25, 0.5), PC.mat('crate', color=(0.1, 0.2, 0.5), rough=0.6), name='crate')
    PC.box((1.15, -0.55, 0.5), (1.45, -0.32, 0.68), PC.mat('radio', color=(0.06, 0.06, 0.07), rough=0.3, metal=0.4), name='radio')
    pas = [extra(dict(age=28, male=0, skin='tan', hair='pony', hairc=(30, 20, 14)), 'pw1', (0, 0, 0), top='hoodie', topc=(200, 200, 205), sleeve='long'),
           extra(dict(age=35, skin='brown'), 'pw2', (0, 0, 0), top='tee', topc=(30, 60, 120))]
    for p_ in pas: S.hero(p_)
    wc = A.clips('walk')
    def walkers(t):
        A.walker(pas[0], (-9, 7.0, 0.15), (9, 7.0, 0.15), t, wc[1], off=6.0)
        A.walker(pas[1], (8, 7.6, 0.15), (-8, 7.6, 0.15), t, wc[3], off=3.0)
    S.on(walkers)
    cam = camera_rig(lens=22, fstop=5.0)
    cams_of(S, k, cam, {'door': (V(-1.7, -2.75, 1.3), V(-1.5, -2.45, 1.27), V(0.5, 2.0, 2.15), V(0.5, 2.0, 2.1), 22),        # from the deli's door, out to the street and the sky
                        'kerb': (V(2.1, 2.3, 1.25), V(1.85, 2.1, 1.25), V(-0.2, -1.2, 1.25), V(-0.2, -1.2, 1.22), 24)},        # from the kerb, back at the table and the deli's window
            focus=V(0.1, 0.1, 1.0))
    S.caption = 'dominoes on St. Nicholas Av'
    return S


def _crate_tex(c, n=64):
    a = np.ones((n, n, 3), np.float32) * np.array(c, np.float32) / 255; yy, xx = np.mgrid[0:n, 0:n]
    a[((xx % 16) > 3) & ((xx % 16) < 13) & ((yy % 16) > 3) & ((yy % 16) < 13)] *= 0.18          # the slots
    return a


def _tile_tex(n=128):
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (n, n), (238, 234, 222)); d = ImageDraw.Draw(im)
    d.line([(n // 2, 4), (n // 2, n - 4)], fill=(60, 60, 60), width=2)
    for cx in (n // 4, 3 * n // 4):
        for dx, dy in ((-12, -12), (12, 12), (0, 0)):
            d.ellipse((cx + dx - 5, n // 2 + dy - 5, cx + dx + 5, n // 2 + dy + 5), fill=(20, 20, 20))
    return np.asarray(im, np.float32) / 255


def subway_car(night=False, seed=1, scroll=None):
    """A subway car's inside (ours: no line's livery): fiberglass benches along both sides, stainless poles and grab
    bars, the windows (glass, with what is outside going by), fluorescent strips, ad cards of our own above the windows."""
    L_, W_, H_ = 18.0, 2.9, 2.35
    wall = PC.mat('carwall', color=(0.78, 0.78, 0.76), rough=0.35, metal=0.5)
    PC.box((-L_ / 2, -W_ / 2 - 0.05, -0.05), (L_ / 2, W_ / 2 + 0.05, 0.0), PC.mat('carfloor', tex=PC.grime(np.ones((64, 64, 3), np.float32) * np.array((0.32, 0.3, 0.29)), 3, 0.5), rough=0.6), uv_scale=4.0, name='carfloor')
    PC.box((-L_ / 2, -W_ / 2 - 0.05, H_), (L_ / 2, W_ / 2 + 0.05, H_ + 0.05), PC.mat('carceil', color=(0.85, 0.85, 0.82), rough=0.5), name='carceil')
    for side in (-1, 1):
        y = side * W_ / 2
        PC.box((-L_ / 2, y - 0.03, 0), (L_ / 2, y + 0.03, 0.95), wall, name='lowerwall')
        PC.box((-L_ / 2, y - 0.03, 1.75), (L_ / 2, y + 0.03, H_), wall, name='upperwall')
        for x in np.arange(-L_ / 2, L_ / 2 + 0.01, 1.6):
            PC.box((x - 0.14, y - 0.03, 0.95), (x + 0.14, y + 0.03, 1.75), wall, name='pillar')
        for x in np.arange(-L_ / 2 + 0.8, L_ / 2, 1.6):                          # ad cards
            c = random.Random(int(x * 10) + side).choice([((250, 250, 240), (30, 90, 170), 'LEARN ENGLISH FAST'), ((30, 30, 30), (250, 200, 40), 'GOT A CASE? CALL US'), ((255, 255, 255), (180, 40, 60), 'COLLEGE STARTS HERE'), ((20, 40, 30), (200, 230, 210), 'SEE SOMETHING NICE')])
            PC.quad((x - 0.65, y - side * 0.035, 1.82), (x + 0.65, y - side * 0.035, 1.82), (x + 0.65, y - side * 0.035, 2.12), (x - 0.65, y - side * 0.035, 2.12), sign_mat(c[2], c[0], c[1], 0.25),
                    uv=((0, 0), (1, 0), (1, 1), (0, 1)) if side > 0 else ((1, 0), (0, 0), (0, 1), (1, 1)), name='ad')
        bench = PC.mat('bench', color=(0.85, 0.45, 0.1) if not night else (0.2, 0.35, 0.6), rough=0.25)
        PC.box((-L_ / 2 + 0.5, y - side * 0.5, 0.0), (L_ / 2 - 0.5, y, 0.45), bench, name='bench')
        PC.box((-L_ / 2 + 0.5, y - side * 0.08, 0.45), (L_ / 2 - 0.5, y, 0.9), bench, name='benchback')
    pm = PC.mat('pole', color=(0.85, 0.85, 0.85), rough=0.15, metal=1.0)
    for x in (-6.0, -2.0, 2.0, 6.0):
        PC.cylinder((x, 0.0, 0), 0.02, H_, pm, n=12, name='pole')
    for side in (-1, 1):
        PC.cylinder_between(V(-L_ / 2, side * 0.85, 1.95), V(L_ / 2, side * 0.85, 1.95), 0.016, pm, n=10)
    for x in np.arange(-L_ / 2 + 1, L_ / 2, 2.2):
        PC.quad((x - 0.9, -0.5, H_ - 0.01), (x + 0.9, -0.5, H_ - 0.01), (x + 0.9, -0.38, H_ - 0.01), (x - 0.9, -0.38, H_ - 0.01), PC.mat('carfl', emit=(0.95, 0.97, 1.0), emit_k=6.0 if night else 2.0), name='fl')
        PC.quad((x - 0.9, 0.38, H_ - 0.01), (x + 0.9, 0.38, H_ - 0.01), (x + 0.9, 0.5, H_ - 0.01), (x - 0.9, 0.5, H_ - 0.01), PC.mat('carfl', emit=(0.95, 0.97, 1.0), emit_k=6.0 if night else 2.0), name='fl')
    PC.area((0, 0, H_ - 0.05), (0, 0, 0), 450 if night else 120, (0.92, 0.96, 1.0), 1.0, size_y=L_ * 0.9)
    return L_, W_, H_


def outside_scroll(y, x0, x1, z0, z1, img, speed, face=-1, emit=1.0, name='outside'):
    """A painted outside (a skyline, a tunnel wall) that slides past the windows; returns f(t)."""
    m = PC.mat(name, tex=img, rough=1.0, emit_k=emit)
    nt = m.node_tree; t_ = [nd for nd in nt.nodes if nd.type == 'TEX_IMAGE'][0]; t_.extension = 'REPEAT'
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); nt.links.new(tc.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], t_.inputs['Vector'])
    PC.quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), m, uv=((0, 0), (3, 0), (3, 1), (0, 1)), name=name)
    def f(t): mp.inputs['Location'].default_value = (t * speed, 0, 0)
    return f


def skyline_img(kind='sunset', w=2048, h=512, seed=3):
    """Queens and the Manhattan skyline from the el at that hour: a sky gradient, a low band of roofs and water
    towers close by, the towers far off with lit windows; or the tunnel's dark wall with its passing lights."""
    from PIL import Image, ImageDraw, ImageFilter
    rs = random.Random(seed)
    if kind == 'tunnel':
        a = np.ones((h, w, 3), np.float32) * 0.03
        for x in range(0, w, 256): a[int(h * 0.45):int(h * 0.5), x:x + 40] = (1.0, 0.85, 0.5)
        a[int(h * 0.7):int(h * 0.72)] = 0.08
        return a
    top = {'sunset': (52, 60, 120), 'dusk': (20, 28, 70), 'day': (110, 160, 220)}[kind]; bot = {'sunset': (255, 150, 70), 'dusk': (230, 110, 80), 'day': (200, 220, 235)}[kind]
    g = np.linspace(0, 1, h)[:, None, None]
    a = (np.array(top, np.float32) * (1 - g) + np.array(bot, np.float32) * g) / 255 * np.ones((h, w, 3), np.float32)
    im = Image.fromarray((a * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    far = tuple(int(v * 0.45) for v in bot); near = (40, 30, 34) if kind != 'day' else (90, 80, 76)
    x = 0
    while x < w:                                                                # the far towers, with a few lit windows
        bw = rs.randint(14, 40); bh = rs.randint(40, 200) * (1.8 if 0.35 * w < x < 0.6 * w else 1.0)
        d.rectangle((x, h * 0.72 - bh, x + bw, h * 0.72), fill=far)
        for _ in range(int(bh * bw / 120)):
            wx, wy = x + rs.randint(2, bw - 3), int(h * 0.72 - rs.randint(4, int(bh)))
            if rs.random() < 0.4: d.rectangle((wx, wy, wx + 1, wy + 1), fill=(255, 220, 150))
        x += bw + rs.randint(0, 10)
    x = 0
    while x < w:                                                                # the near roofs, water towers, the el's own columns
        bw = rs.randint(60, 160); bh = rs.randint(30, 90)
        d.rectangle((x, h - bh, x + bw, h), fill=near)
        if rs.random() < 0.35:
            tx = x + rs.randint(10, bw - 30); d.rectangle((tx, h - bh - 34, tx + 22, h - bh - 8), fill=near); d.polygon([(tx - 2, h - bh - 34), (tx + 24, h - bh - 34), (tx + 11, h - bh - 46)], fill=near)
            d.line([(tx + 3, h - bh - 8), (tx + 3, h - bh)], fill=near, width=2); d.line([(tx + 19, h - bh - 8), (tx + 19, h - bh)], fill=near, width=2)
        for _ in range(int(bw / 14)):
            if rs.random() < 0.5: wx = x + rs.randint(4, bw - 8); wy = h - rs.randint(10, bh - 4); d.rectangle((wx, wy, wx + 5, wy + 6), fill=(255, 200, 120) if kind != 'day' else (60, 70, 80))
        x += bw
    for x in range(0, w, 170): d.rectangle((x, int(h * 0.55), x + 18, h), fill=(18, 16, 18))
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    return np.asarray(im, np.float32) / 255


@moment('train7', 'the 7 on the el over Roosevelt Av, Jackson Heights', 'sunset')
def train7(k):
    """The 7 at sunset, up on the el: low sun pouring through the windows in bars that slide over the riders; a woman
    by the window watching Queens go by, a man asleep with his head on the glass, a kid on the pole; Manhattan's towers
    gold across the rooftops."""
    sc = PC.setup(k.get('samples', 24)); sc.view_settings.exposure = 0.0
    S = Shot(dur=k.get('dur', 2.8))
    hour = vary(k, 'time', ['sunset', 'day', 'dusk'])                         # the hour out of the windows: gold, a white noon, the blue after
    wcol, wk, scol, sk, em = {'sunset': ((0.9, 0.55, 0.3), 0.6, (1.0, 0.62, 0.32), 6.0, 1.6), 'day': ((0.75, 0.85, 1.0), 0.9, (1.0, 0.96, 0.9), 5.0, 2.2),
                              'dusk': ((0.35, 0.3, 0.55), 0.45, (1.0, 0.5, 0.45), 1.6, 1.3)}[hour]
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*wcol, 1); w.node_tree.nodes['Background'].inputs[1].default_value = wk; sc.world = w
    L_, W_, H_ = subway_car(night=hour == 'dusk')
    scroll = outside_scroll(W_ / 2 + 2.5, -30, 30, -1.0, 5.0, skyline_img(hour), speed=0.55, emit=em, name='outR')
    scroll2 = outside_scroll(-W_ / 2 - 2.5, 30, -30, -1.0, 5.0, skyline_img(hour, seed=9), speed=-0.55, emit=em * 0.75, name='outL')
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = sk; sun.color = scol; sun.angle = math.radians(1.0)
    so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(78), 0, math.radians(200))
    S.on(lambda t: (scroll(t), scroll2(t), setattr(so, 'rotation_euler', (math.radians(78), 0, math.radians(200 + 6 * math.sin(t * 0.9))))))
    yR = W_ / 2 - 0.3
    wman = seated(dict(male=0, age=31, skin='tan', hair='long', hairc=(40, 26, 18), weight=0.45), 'rider1', (0.2, yR, 0.0), math.pi, seat=0.45, top='hoodie', topc=wear(k, 'rider1', (170, 60, 50)), sleeve='long')
    sleeper = seated(dict(age=46, skin='brown', hair='short', hairc=(20, 18, 16), weight=0.6, beard=True), 'rider2', (1.15, yR, 0.0), math.pi, seat=0.45, top='shirt', topc=wear(k, 'rider2', (60, 70, 90)))
    kid = extra(dict(age=15, skin='olive', weight=0.4, hair='short', hairc=(16, 14, 12)), 'kid7', (2.25, 0.25, 0.0), heading=math.radians(120), top='tee', topc=wear(k, 'kid7', (240, 240, 236)))
    kid.rig.scale = (0.94,) * 3
    for hh in (wman, sleeper): relax(hh, 0.6)
    kR = A.Hand(kid, 'R', grip='rod'); kL = A.Hand(kid, 'L', grip='relax')
    wR = A.Hand(wman, 'R', grip='phone'); wL = A.Hand(wman, 'L', grip='relax')
    phone = PC.box((-0.035, -0.075, -0.004), (0.035, 0.075, 0.004), PC.mat('phone', color=(0.02, 0.02, 0.025), rough=0.2), name='phone')
    for hh in (wman, sleeper, kid): S.hero(hh)
    def act_(t):
        sway = math.sin(t * 2.6) * 0.03
        A.live(wman, t, seed=31, blinks=(1.4,), look=(math.radians(-70), 0.05))
        A.live(sleeper, t, seed=32, head=0.3, look=(math.radians(10), 0.3)); sleeper.lids = 1.0
        A.add(sleeper, 'neck01', dy=0.3, dx=0.15)
        A.live(kid, t, seed=33, blinks=(0.9, 2.5), look=(0.3, 0.0)); A.add(kid, 'spine05', dy=sway)
        pole = V(2.0, 0.0, 0)
        kR.set(pole + V(0.04, 0.03, 1.62 + sway * 0.2), V(0, 1, 0).cross(V(0, 0, 1)), (V(2.25, 0.25, 0) - pole).normalized().cross(V(0, 0, 1)))
        kR.set(pole + V(0.03, 0.035, 1.6), V(0, 0, 1).cross((V(2.25, 0.25, 0) - pole).normalized()) * -1, (pole - V(2.25, 0.25, 0)).normalized())
        b = wman.rig.matrix_world; fw = b.to_3x3() @ V(0, 1, 0); sd = b.to_3x3() @ V(1, 0, 0); hp = b.translation
        wR.set(V(hp.x, hp.y, 0) + fw * 0.3 + sd * 0.05 + V(0, 0, 0.72), fw + V(0, 0, 0.6), -fw + V(0, 0, 0.5)); wL.set(V(hp.x, hp.y, 0) + fw * 0.28 - sd * 0.12 + V(0, 0, 0.6), fw, V(0, 0, -1))
        bpy.context.view_layer.update(); wR.hold(phone)
        for hh in (wman, sleeper): hh.rig.location.z = hh.rig.location.z  # (seated: they ride the car)
    S.on(act_)
    cam = camera_rig(lens=30, fstop=4.0)
    cams_of(S, k, cam, {'aisle': (V(-1.9, -0.35, 1.3), V(-1.6, -0.3, 1.28), V(1.0, 0.75, 1.05), V(1.0, 0.75, 1.03), 30),
                        'across': (V(0.2, -1.05, 1.0), V(0.45, -1.05, 1.0), V(0.7, 1.4, 1.12), V(0.75, 1.4, 1.12), 22)},      # from the bench opposite: the two riders against the windows
            focus=V(0.4, 1.1, 1.0), drift=0.008)
    S.caption = 'the 7 over Roosevelt Av'
    return S


@moment('busker', 'a downtown A train, between stops', 'night')
def busker(k):
    """The A at night between stops: a busker with a beat-up acoustic strums and sings; a woman across smiles at her
    phone, a man in work boots asleep, the tunnel's lights going by in the black windows."""
    sc = PC.setup(k.get('samples', 24)); PC.world((0.02, 0.02, 0.03), 0.2); sc.view_settings.exposure = -0.6
    S = Shot(dur=k.get('dur', 2.8))
    L_, W_, H_ = subway_car(night=True)
    sc1 = outside_scroll(W_ / 2 + 0.8, -30, 30, -1.0, 4.0, skyline_img('tunnel'), speed=2.8, emit=2.0, name='tunR')
    sc2 = outside_scroll(-W_ / 2 - 0.8, 30, -30, -1.0, 4.0, skyline_img('tunnel'), speed=-2.8, emit=2.0, name='tunL')
    S.on(lambda t: (sc1(t), sc2(t)))
    bus = extra(dict(age=27, skin='dark', hair='short', hairc=(12, 10, 10), weight=0.48, beard=True), 'busk', (0.3, 0.1, 0.0), heading=facing((0.3, 0.1, 0), (-2.6, -0.6, 0)) + 0.35, top='hoodie', topc=wear(k, 'busk', (110, 84, 60)), sleeve='long', cap_=wear(k, 'buskcap', (140, 30, 30), CAPS))
    gR = A.Hand(bus, 'R', grip='relax'); gL = A.Hand(bus, 'L', grip='rod')
    gtr = _guitar()
    yR = W_ / 2 - 0.3
    lis = seated(dict(male=0, age=38, skin='light', hair='bun', hairc=(150, 100, 60)), 'lis', (2.2, -yR, 0.0), 0.0, seat=0.45, top='hoodie', topc=wear(k, 'lis', (40, 60, 100)), sleeve='long')
    slp = seated(dict(age=55, skin='tan', hair='short', hairc=(90, 86, 80), weight=0.72, beard=True), 'slp', (-1.2, yR, 0.0), math.pi, seat=0.45, top='shirt', topc=(150, 110, 60))
    relax(lis, 0.6); relax(slp, 0.6)
    for hh in (bus, lis, slp): S.hero(hh)
    def act_(t):
        b = bus.rig.matrix_world; fw = b.to_3x3() @ V(0, 1, 0); sd = b.to_3x3() @ V(1, 0, 0); hp = b.translation
        body = V(hp.x, hp.y, 1.05) + fw * 0.2
        # the guitar across his body, the neck to his left hand; the right hand strums over the sound hole
        gtr.location = body; gtr.rotation_mode = 'QUATERNION'
        gq = Matrix((sd * -1, V(0, 0, 1).cross(sd * -1).normalized() * -1, V(0, 0, 1))).transposed()
        neckdir = (-sd * 0.9 + V(0, 0, 0.35)).normalized(); front = fw
        M = Matrix((neckdir.cross(front).normalized(), neckdir, front)).transposed()
        gtr.rotation_quaternion = M.to_quaternion()
        gL.set(body + neckdir * 0.52 + fw * 0.03, V(0, 0, 1).cross(neckdir).normalized() * 0 + (fw + V(0, 0, 0.3)).normalized() * -1, -neckdir.cross(fw).normalized())
        st = math.sin(t * 2 * math.pi * 2.2)
        gR.set(body + fw * 0.08 + neckdir * 0.08 + V(0, 0, 0.04 * st), (-neckdir + V(0, 0, -0.6)).normalized(), -fw)
        A.live(bus, t, seed=41, blinks=(0.8, 2.2), look=(0.0, -0.15)); kb = bus.mesh.data.shape_keys.key_blocks; kb['open'].value = 0.25 + 0.2 * math.sin(t * 7) ** 2; kb['browup'].value = 0.3
        A.add(bus, 'spine05', dy=0.04 * math.sin(t * 2 * math.pi * 1.1)); A.add(bus, 'head', dz=0.06 * math.sin(t * 2 * math.pi * 1.1))
        A.live(lis, t, seed=42, blinks=(1.5,), look=(0.35, -0.05)); lis.mesh.data.shape_keys.key_blocks['smile'].value = 0.45 * seg(t, 0.6, 1.4)
        A.live(slp, t, seed=43, head=0.2, look=(0.2, -0.45)); slp.lids = 1.0
    S.on(act_)
    cam = camera_rig(lens=32, fstop=3.5)
    cams_of(S, k, cam, {'aisle': (V(-2.8, -0.8, 1.4), V(-2.5, -0.7, 1.4), V(0.4, 0.2, 1.3), V(0.4, 0.2, 1.28), 32),
                        'low': (V(-1.9, 0.75, 0.82), V(-1.7, 0.7, 0.84), V(0.3, 0.05, 1.3), V(0.3, 0.05, 1.3), 26),             # from a seat, looking up at him
                        'listener': (V(-2.6, 0.55, 1.5), V(-2.35, 0.5, 1.48), V(1.1, -0.45, 1.1), V(1.1, -0.45, 1.1), 38)},     # past his shoulder to the woman smiling
            focus=V(0.3, 0.1, 1.35), drift=0.01)
    S.caption = 'the A train at 1am'
    return S


def _guitar():
    """An acoustic guitar of our own, in its own frame: the neck along +y, the top facing +z; a waisted body (two
    lobes), a sound hole with a rosette, a neck with a fretboard, a headstock with tuners, a strap."""
    root = A.empty('guitar')
    wood = PC.mat('gbody', tex=wood_panel(seed=11, base=(0.66, 0.42, 0.18)), rough=0.3)
    side = PC.mat('gside', color=(0.25, 0.12, 0.05), rough=0.35)
    dark = PC.mat('gdark', color=(0.05, 0.03, 0.02), rough=0.45)
    for (cy, r) in ((-0.13, 0.19), (0.07, 0.15)):
        o = PC.cylinder((0, cy, -0.05), r, 0.1, side, n=32, name='gb'); o.parent = root
        PC.cylinder((0, cy, 0.0501), r - 0.004, 0.001, wood, n=32, name='gtop').parent = root
    PC.cylinder((0, 0.03, 0.0515), 0.047, 0.001, PC.mat('rosette', color=(0.85, 0.8, 0.65), rough=0.3), n=24, name='ros').parent = root
    PC.cylinder((0, 0.03, 0.052), 0.04, 0.001, dark, n=24, name='hole').parent = root
    PC.box((-0.045, -0.26, 0.05), (0.045, -0.235, 0.058), dark, name='bridge').parent = root
    PC.box((-0.024, 0.2, 0.03), (0.024, 0.66, 0.055), dark, name='neck').parent = root
    for k in range(12): PC.box((-0.024, 0.66 - 0.035 * k * (1 - k * 0.025), 0.055), (0.024, 0.662 - 0.035 * k * (1 - k * 0.025), 0.057), PC.mat('fret', color=(0.8, 0.8, 0.8), metal=1.0, rough=0.2), name='fret').parent = root
    PC.box((-0.035, 0.66, 0.028), (0.035, 0.84, 0.048), dark, name='headst').parent = root
    for sy in range(3):
        for sx in (-1, 1): PC.cylinder_between(V(sx * 0.035, 0.7 + sy * 0.045, 0.038), V(sx * 0.055, 0.7 + sy * 0.045, 0.038), 0.006, PC.mat('tuner', color=(0.75, 0.75, 0.75), metal=1.0, rough=0.25)).parent = root
    for k in range(6): PC.cylinder_between(V(-0.015 + k * 0.006, -0.25, 0.06), V(-0.012 + k * 0.005, 0.66, 0.058), 0.0007, PC.mat('string', color=(0.8, 0.78, 0.7), metal=1.0, rough=0.2), n=4).parent = root
    return root


@moment('rooftop', 'a Greenpoint rooftop on the 4th of July', 'night')
def rooftop(k):
    """A Greenpoint rooftop on the Fourth: friends at the parapet, one filming on his phone, the fireworks over the East
    River blooming red, white and gold above Manhattan, every burst lighting their faces."""
    sc = PC.setup(k.get('samples', 24)); sky('night', 1.0); sc.view_settings.exposure = 0.2
    S = Shot(dur=k.get('dur', 2.8))
    PC.box((-8, -8, -0.2), (8, 2.0, 0.0), PC.mat('tar', tex=PC.grime(np.ones((128, 128, 3), np.float32) * np.array((0.18, 0.17, 0.17)), 5, 0.5), rough=0.8), uv_scale=6.0, name='roof')
    PC.box((-8, 2.0, -0.2), (8, 2.35, 1.05), PC.mat('parapet', tex=TX.bricks(np.random.RandomState(3), 64, 128, 16, 8, (130, 60, 44)), rough=0.9), uv_scale=3.0, name='parapet')
    PC.box((-8, 1.95, 1.05), (8, 2.4, 1.12), PC.mat('coping', color=(0.4, 0.38, 0.36), rough=0.7), name='coping')
    for x in np.arange(-6, 6, 0.4) if False else ():                            # (string lights read as moons: off)
        PC.point((x, 0.5 + 0.3 * math.sin(x), 2.4 - 0.15 * math.cos(x * 1.3)), 1.2, (1.0, 0.75, 0.4), 0.03)
        PC.cylinder((x, 0.5 + 0.3 * math.sin(x), 2.4 - 0.15 * math.cos(x * 1.3)), 0.012, 0.025, PC.mat('bulbs', emit=(1.0, 0.7, 0.35), emit_k=12.0), n=8, name='bulb')
    # the river and Manhattan across it
    wm = bpy.data.materials.new('river'); wm.use_nodes = True; wb = wm.node_tree.nodes['Principled BSDF']; wb.inputs['Base Color'].default_value = (0.01, 0.015, 0.025, 1); wb.inputs['Roughness'].default_value = 0.08
    PC.box((-600, 60, -12), (600, 700, -11.9), wm, name='river')
    sky_city(0, 700, dist=40, n=46, seed=5, lit=0.55, h=(50, 200), width=900, face=1)
    for i in range(10): building(-60 + i * 12, -50 + i * 12, 40, -12 + random.Random(i).uniform(8, 14), 'tenement2', 200 + i, lit=0.4, face='+y', emit=1.8)
    bursts = [(V(-40, 520, 170), 0.15, (1.0, 0.25, 0.2)), (V(60, 560, 210), 0.9, (1.0, 0.85, 0.5)), (V(-5, 480, 140), 1.55, (0.85, 0.9, 1.0)), (V(100, 600, 180), 2.1, (1.0, 0.3, 0.6))]
    if k.get('seed') is not None:                                              # each night's show is its own: where, when and what colour
        rb = random.Random('%s/bursts' % k['seed']); cols = [(1.0, 0.25, 0.2), (1.0, 0.85, 0.5), (0.85, 0.9, 1.0), (1.0, 0.3, 0.6), (0.4, 1.0, 0.5), (0.5, 0.6, 1.0), (1.0, 0.55, 0.15)]
        bursts = [(V(rb.uniform(-60, 80), rb.uniform(470, 600), rb.uniform(130, 215)), t_ + rb.uniform(-0.12, 0.12), rb.choice(cols)) for t_ in (0.15, 0.7, 1.25, 1.75, 2.2)[:rb.choice((4, 5))]]
    sparks = _fireworks(bursts)
    S.on(sparks)
    ppl = [extra(dict(age=26, skin='light', hair='short', hairc=(160, 110, 60)), 'r1', (-0.6, 1.55, 0), heading=math.radians(-12), top='tee', topc=wear(k, 'r1', (30, 40, 90))),
           extra(dict(age=25, male=0, skin='brown', hair='bun', hairc=(14, 12, 10)), 'r2', (0.05, 1.6, 0), heading=math.radians(28), top='tee', topc=wear(k, 'r2', (240, 240, 236))),
           extra(dict(age=29, skin='olive', hair='short', hairc=(16, 14, 12), beard=True), 'r3', (0.85, 1.4, 0), heading=math.radians(8), top='hoodie', topc=wear(k, 'r3', (120, 30, 30)), sleeve='long', cap_=wear(k, 'r3cap', (20, 20, 24), CAPS))]
    relax(ppl[0]); relax(ppl[1], 0.8)
    pR = A.Hand(ppl[2], 'R', grip='phone'); pL = A.Hand(ppl[2], 'L', grip='relax')
    phone = PC.box((-0.035, -0.075, -0.004), (0.035, 0.075, 0.004), PC.mat('phone', color=(0.02, 0.02, 0.025), rough=0.2), name='phone')
    scr = PC.quad((-0.03, -0.068, -0.0045), (0.03, -0.068, -0.0045), (0.03, 0.068, -0.0045), (-0.03, 0.068, -0.0045), PC.mat('screen', emit=(0.9, 0.7, 0.6), emit_k=3.0), name='scr'); scr.parent = phone
    for hh in ppl: S.hero(hh)
    def act_(t):
        b = ppl[2].rig.matrix_world; fw = b.to_3x3() @ V(0, 1, 0); hp = b.translation
        pR.set(V(hp.x, hp.y, 1.62) + fw * 0.38, V(0, 0, 1), -fw); pL.set(V(hp.x, hp.y, 1.0) + fw * 0.1, V(0, 0, -1), V(1, 0, 0))
        bpy.context.view_layer.update(); pR.hold(phone)
        for i, hh in enumerate(ppl): A.live(hh, t, seed=50 + i, blinks=(1.0 + i * 0.5,), look=(0.0, 0.35))
        A.add(ppl[1], 'head', dz=0.3 * seg(t, 1.0, 1.6)); ppl[1].mesh.data.shape_keys.key_blocks['smile'].value = 0.5 * seg(t, 0.4, 1.0)
        A.add(ppl[0], 'upperarm01.L', dx=0.0)
    S.on(act_)
    cam = camera_rig(lens=26, fstop=5.6)
    cams_of(S, k, cam, {'left': (V(-1.4, -1.6, 1.05), V(-1.25, -1.2, 1.05), V(0.3, 6, 3.2), V(0.3, 6, 3.4), 26),
                        'close': (V(0.25, -0.35, 1.5), V(0.25, -0.1, 1.5), V(0.2, 6, 3.0), V(0.2, 6, 3.3), 35)},               # right behind their shoulders: heads against the bursts
            focus=V(0.1, 1.5, 1.5))
    S.caption = 'the 4th from a roof in Greenpoint'
    return S


def _fireworks(bursts, n=70):
    """Firework shells: each bursts at its time into sparks flying out on a sphere, slowing, drooping, fading, with a
    flash of light; the sparks are emissive streaks oriented along their motion."""
    objs = []
    for bi, (c, t0, col) in enumerate(bursts):
        rs = random.Random(bi); m = PC.mat(('spark', bi), emit=col, emit_k=60.0)
        dirs = []
        for i in range(n):
            z = rs.uniform(-1, 1); a = rs.uniform(0, 2 * math.pi); r = math.sqrt(1 - z * z); dirs.append(V(r * math.cos(a), r * math.sin(a), z))
        sp = []
        for d in dirs:
            o = PC.cylinder((0, 0, 0), 0.5, 1.0, m, n=5, name='spark'); sp.append((o, d))
        ld = bpy.data.lights.new('flash', 'POINT'); ld.color = col; ld.shadow_soft_size = 5.0
        lo = bpy.data.objects.new('flash', ld); bpy.context.scene.collection.objects.link(lo); lo.location = c
        objs.append((c, t0, sp, ld))
    def f(t):
        for c, t0, sp, ld in objs:
            u = t - t0
            if u < 0 or u > 1.8:
                for o, d in sp: o.hide_render = True
                ld.energy = 0.0; continue
            R_ = 75 * (1 - math.exp(-u * 2.4)); fade = max(0.0, 1 - u / 1.8) ** 1.5
            for o, d in sp:
                p = c + d * R_ - V(0, 0, 9 * u * u); vel = d * 75 * 2.4 * math.exp(-u * 2.4) - V(0, 0, 18 * u)
                L = max(1.5, vel.length * 0.06); o.hide_render = False
                o.location = p - vel.normalized() * L; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = V(0, 0, 1).rotation_difference(vel.normalized())
                o.scale = (0.8 * fade + 0.2, 0.8 * fade + 0.2, L)
            ld.energy = 3.0e6 * math.exp(-u * 3.0)
    return f


def steam_volume(at, r0=0.3, r1=3.0, h=9.0, dens=2.6, col=(1.0, 0.93, 0.86), lean=1.5, seed=1, axis=(0, 0, 1), rise=1.6, scale=0.55):
    """A plume of steam as a real volume: a widening cone leaning downwind, its density a noise that rises and thins
    out towards the top and the rim. Lit by whatever is around (street lamps, headlights). Returns f(t)."""
    o = PC.cylinder((0, 0, 0), r0, h, None, n=20, r2=r1, name='plume')           # built along +z, then turned to `axis` (a jet of spray is the same cloud lying down)
    for v in o.data.vertices: v.co.x += lean * (v.co.z / h) ** 1.5
    o.location = at; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(axis).normalized())
    m = bpy.data.materials.new('plume'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); L(tc.outputs['Object'], mp.inputs['Vector'])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 5.0; nz.inputs['Roughness'].default_value = 0.6; L(mp.outputs['Vector'], nz.inputs['Vector'])
    cr = N('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = 0.42; cr.inputs['From Max'].default_value = 0.7; L(nz.outputs['Fac'], cr.inputs['Value'])
    sep = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sep.inputs['Vector'])
    fz = N('ShaderNodeMapRange'); fz.inputs['From Min'].default_value = 1.0; fz.inputs['From Max'].default_value = 0.25; L(sep.outputs['Z'], fz.inputs['Value'])   # thins out upward
    foot = N('ShaderNodeMapRange'); foot.inputs['From Min'].default_value = 0.0; foot.inputs['From Max'].default_value = 0.12; foot.inputs['To Min'].default_value = 3.0; foot.inputs['To Max'].default_value = 0.0; L(sep.outputs['Z'], foot.inputs['Value'])   # thick and solid right at the pipe
    a1 = N('ShaderNodeMath'); a1.operation = 'MULTIPLY'; L(cr.outputs['Result'], a1.inputs[0]); L(fz.outputs['Result'], a1.inputs[1])
    a2 = N('ShaderNodeMath'); a2.operation = 'ADD'; L(a1.outputs[0], a2.inputs[0]); L(foot.outputs['Result'], a2.inputs[1])
    # 2026-12-19: soft all round. The distance from the plume's (leaning) axis over its radius at that height, faded
    # from half way out to the mesh: without it the cone's surface showed as a hard funnel in the frame check.
    so = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], so.inputs['Vector'])
    zh = N('ShaderNodeMath'); zh.operation = 'DIVIDE'; zh.inputs[1].default_value = h; zh.use_clamp = True; L(so.outputs['Z'], zh.inputs[0])
    lp = N('ShaderNodeMath'); lp.operation = 'POWER'; lp.inputs[1].default_value = 1.5; L(zh.outputs[0], lp.inputs[0])
    lx = N('ShaderNodeMath'); lx.operation = 'MULTIPLY'; lx.inputs[1].default_value = lean; L(lp.outputs[0], lx.inputs[0])
    dx = N('ShaderNodeMath'); dx.operation = 'SUBTRACT'; L(so.outputs['X'], dx.inputs[0]); L(lx.outputs[0], dx.inputs[1])
    cmb = N('ShaderNodeCombineXYZ'); L(dx.outputs[0], cmb.inputs['X']); L(so.outputs['Y'], cmb.inputs['Y'])
    ln = N('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L(cmb.outputs[0], ln.inputs[0])
    rz = N('ShaderNodeMapRange'); rz.inputs['To Min'].default_value = r0; rz.inputs['To Max'].default_value = r1; L(zh.outputs[0], rz.inputs['Value'])
    rr = N('ShaderNodeMath'); rr.operation = 'DIVIDE'; L(ln.outputs['Value'], rr.inputs[0]); L(rz.outputs['Result'], rr.inputs[1])
    rf = N('ShaderNodeMapRange'); rf.interpolation_type = 'SMOOTHSTEP'; rf.inputs['From Min'].default_value = 0.85; rf.inputs['From Max'].default_value = 0.15; L(rr.outputs[0], rf.inputs['Value'])
    a2b = N('ShaderNodeMath'); a2b.operation = 'MULTIPLY'; L(a2.outputs[0], a2b.inputs[0]); L(rf.outputs['Result'], a2b.inputs[1])
    a3 = N('ShaderNodeMath'); a3.operation = 'MULTIPLY'; a3.inputs[1].default_value = dens; L(a2b.outputs[0], a3.inputs[0])
    vs = N('ShaderNodeVolumeScatter'); vs.inputs['Color'].default_value = (*col, 1); vs.inputs['Anisotropy'].default_value = 0.3; L(a3.outputs[0], vs.inputs['Density'])
    L(vs.outputs[0], out.inputs['Volume']); o.data.materials.clear(); o.data.materials.append(m)
    try: o.visible_shadow = False
    except AttributeError: pass
    def f(t): mp.inputs['Location'].default_value = (seed * 3.1 - t * 0.5, 0.0, -t * rise)
    return f


def spray(origin, dirn, n=260, seed=1, speed=7.0, spread=0.12, col=(0.85, 0.92, 1.0), life=0.9, size=1.0):
    """Water from an opened hydrant: droplets as short bright streaks, fired along `dirn` with a spread, falling under
    gravity; each droplet loops on its own life so the arc is always full. Returns f(t)."""
    m = bpy.data.materials.new('water'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.05
    try: b.inputs['Transmission Weight'].default_value = 0.6; b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = 0.6
    except KeyError: pass
    rs = random.Random(seed); drops = []
    base = PC.cylinder((0, 0, 0), 1.0, 1.0, m, n=5, name='drop'); me = base.data; bpy.data.objects.remove(base)
    d0 = Vector(dirn).normalized(); o0 = Vector(origin)
    for i in range(n):
        o = bpy.data.objects.new('drop', me); bpy.context.scene.collection.objects.link(o); o.rotation_mode = 'QUATERNION'
        jit = Vector((rs.gauss(0, spread), rs.gauss(0, spread), rs.gauss(0, spread * 0.6)))
        drops.append((o, (d0 + jit).normalized() * speed * rs.uniform(0.8, 1.1), rs.random() * life, rs.uniform(0.006, 0.014) * size))
    def f(t):
        for o, v, ph, r in drops:
            u = (t + ph) % life; p = o0 + v * u + Vector((0, 0, -4.9 * u * u)); vel = v + Vector((0, 0, -9.8 * u))
            if p.z < 0.02: o.hide_render = True; continue
            o.hide_render = False; L = (0.05 + vel.length * 0.012) * (0.6 + 0.4 * size)
            o.location = p - vel.normalized() * L; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(vel.normalized()); o.scale = (r, r, L)
    return f


@moment('hydrant', 'an open hydrant on Hancock St, Bed-Stuy', 'golden')
def hydrant(k):
    """July on a Bed-Stuy block: somebody opened the hydrant, its spray arcs across the street catching the late sun;
    kids run through it shrieking, the brownstones' stoops full, an abuela with a paper fan watching."""
    hour = vary(k, 'time', ['golden', 'day'])                                  # the sun from behind the camera, down the block: the far stoops and the spray lit
    sc = PC.setup(k.get('samples', 24)); sun = sky(hour, 1.0, sun_el={'golden': 20, 'day': 48}[hour], sun_az=135); sc.view_settings.exposure = {'golden': 0.5, 'day': 0.0}[hour]
    S = Shot(dur=k.get('dur', 2.8))
    street(9.5, -9.5, wet=True, walk=4.0)
    block(9.5, -40, 40, ['brownstone'], seed=12, face=-1, night=False, lit=0.15, hmin=11, hmax=13, depth=14)
    block(-9.5, -40, 40, ['brownstone', 'tenement'], seed=13, face=1, night=False, lit=0.1, hmin=11, hmax=14, depth=14)
    for x in np.arange(-24, 24, 6.0):                                           # stoops on the far side, and trees
        PC.box((x - 0.8, 7.2, 0.15), (x + 0.8, 9.5, 1.6), PC.mat('stoop', color=(0.42, 0.26, 0.18), rough=0.8), name='stoop')
        for st in range(7): PC.box((x - 0.8, 7.2 + st * 0.32, 0.15 + st * 0.2), (x + 0.8, 7.5 + st * 0.32, 0.35 + st * 0.2), PC.mat('step', color=(0.5, 0.32, 0.22), rough=0.8), name='step')
    for x in np.arange(-20, 24, 9.0):
        PC.cylinder((x + 3, 6.3, 0.15), 0.12, 3.2, PC.mat('trunk', color=(0.2, 0.15, 0.1), rough=0.9), n=8, name='trunk')
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=2.2, location=(x + 3, 6.3, 5.0)); c_ = bpy.context.active_object
        c_.scale = (1.0, 1.0, 0.8); c_.data.materials.append(PC.mat('leaves', tex=TX.leaves(3)[..., :3], rough=0.9)); c_.select_set(False)
        for p_ in c_.data.polygons: p_.use_smooth = True
    hx, hy = 1.2, -5.6
    PC.cylinder((hx, hy, 0.15), 0.12, 0.6, PC.mat('hydr', color=(0.8, 0.12, 0.08), rough=0.45, metal=0.2), n=14, name='hydrant')
    PC.cylinder((hx, hy, 0.75), 0.13, 0.08, PC.mat('hydr', color=(0.8, 0.12, 0.08), rough=0.45, metal=0.2), n=14, r2=0.06, name='hydtop')
    PC.cylinder_between(V(hx, hy, 0.5), V(hx, hy + 0.2, 0.5), 0.06, PC.mat('hydr2', color=(0.75, 0.75, 0.72), metal=0.8, rough=0.3))
    sp = spray((hx, hy + 0.22, 0.5), (0.05, 1.0, 0.55), n=240, seed=3, speed=7.5, spread=0.1, size=1.1)
    sp2 = spray((hx, hy + 0.22, 0.5), (0.0, 1.0, 0.75), n=120, seed=4, speed=5.5, spread=0.2, life=1.0, size=1.0)
    jet = steam_volume((hx, hy + 0.2, 0.5), r0=0.07, r1=1.5, h=6.6, dens=1.5, col=(0.95, 0.97, 1.0), lean=0.0, axis=(0.03, 1.0, 0.2), rise=6.0, scale=1.6)   # the fan of water itself: a cloud of spray
    S.on(lambda t: (sp(t), sp2(t), jet(t)))                                    # (the mist sheets read as cloth in the frame check: off)
    kids = [extra(dict(age=11, skin='brown', hair='short', hairc=(14, 12, 10), weight=0.4), 'k1', (0, 0, 0), top='tee', topc=wear(k, 'k1', (250, 210, 40))),
            extra(dict(age=10, male=0, skin='dark', hair='bun', hairc=(14, 12, 10), weight=0.4), 'k2', (0, 0, 0), top='tee', topc=wear(k, 'k2', (230, 80, 150))),
            extra(dict(age=12, skin='tan', hair='short', hairc=(30, 22, 16), weight=0.45), 'k3', (0, 0, 0), top=None)]
    for kk in kids: kk.rig.scale = (0.74,) * 3; S.hero(kk)
    ab = seated(dict(male=0, age=72, skin='tan', hair='bun', hairc=(200, 196, 190), weight=0.7), 'abuela', (-3.2, 7.0, 0.15 + 0.6), math.pi, seat=0.45, top='shirt', topc=(220, 160, 170))
    relax(ab, 0.7); fan = A.Hand(ab, 'R', grip='pinch'); fanm = PC.quad((-0.09, 0, 0), (0.09, 0, 0), (0.12, 0.18, 0), (-0.12, 0.18, 0), PC.mat('fan', color=(0.9, 0.85, 0.7), rough=0.7), name='fan')
    S.hero(ab)
    wc = A.clips('walk')
    def act_(t):
        A.walker(kids[0], (-6, -1.5, 0.0), (6, 0.5, 0.0), t, 'walk_quick', speed=3.4, off=3.0)        # through where the water comes down
        A.walker(kids[1], (6, 0.0, 0.0), (-6, -2.0, 0.0), t, 'walk_quick', speed=3.0, off=0.5)
        A.walker(kids[2], (-5, 1.0, 0.0), (5, -0.5, 0.0), t, 'walk_quick', speed=3.6, off=0.0)
        for i, kk in enumerate(kids):
            for s_, sx in (('L', -1), ('R', 1)): A.add(kk, 'upperarm01.' + s_, dz=0.0)
            kb = kk.mesh.data.shape_keys.key_blocks; kb['smile'].value = 0.8; kb['open'].value = 0.4 + 0.1 * math.sin(t * 9 + i)
        b = ab.rig.matrix_world; fw = b.to_3x3() @ V(0, 1, 0); sd = b.to_3x3() @ V(1, 0, 0); hp = b.translation
        fan.set(V(hp.x, hp.y, 1.5) + fw * 0.3 + sd * 0.12 + sd * 0.05 * math.sin(t * 9), V(0, 0, 1), -fw + sd * 0.4 * math.sin(t * 9))
        bpy.context.view_layer.update(); fan.hold(fanm)
        A.live(ab, t, seed=61, blinks=(1.2,), look=(0.2, 0.15))
    S.on(act_)
    cam = camera_rig(lens=28, fstop=5.6)
    cams_of(S, k, cam, {'kerb': (V(-0.6, -8.8, 1.2), V(-0.5, -8.5, 1.2), V(1.6, -2.5, 0.9), V(1.6, -2.5, 0.95), 28),           # the hydrant in front, its fan out over the street, the kids, the stoops
                        'low': (V(2.9, -8.8, 0.6), V(2.8, -8.5, 0.62), V(0.6, -2.5, 1.0), V(0.6, -2.5, 1.05), 26)},            # from the other side, low on the sidewalk
            focus=V(0.6, -1.0, 1.0), drift=0.008)
    S.caption = 'an open hydrant on Hancock St'
    return S


@moment('dimsum', 'a dim sum hall on Elizabeth St, Chinatown', 'morning')
def dimsum(k):
    """Sunday dim sum in a Chinatown banquet hall: a cart lady lifts the lid on a bamboo steamer and the steam rolls
    out; a family at the round table leans in, a grandpa with chopsticks; red and gold walls, chandeliers, a full room."""
    sc = PC.setup(k.get('samples', 24)); PC.world((0.3, 0.22, 0.18), 0.25); sc.view_settings.exposure = -0.3
    S = Shot(dur=k.get('dur', 2.8))
    PC.box((-9, -9, -0.05), (9, 6, 0.0), PC.mat('carpet', tex=tiles((0.5, 0.08, 0.08), (0.62, 0.42, 0.1), cells=16, seed=3, grout=(0.4, 0.06, 0.06), dirt=0.2), rough=0.95), uv_scale=10.0, name='carpet')
    wallm = PC.mat('hallwall', tex=PC.grime(np.ones((128, 128, 3), np.float32) * np.array((0.72, 0.16, 0.12)), 4, 0.3), rough=0.6)
    PC.box((-9, -9.1, 0), (9, -9.0, 4.2), wallm, name='hallwall'); PC.box((-9.1, -9, 0), (-9.0, 6, 4.2), wallm, name='hallwall2')
    PC.box((-9, 6.0, 0), (9, 6.1, 4.2), wallm, name='hallwall3'); PC.box((9.0, -9, 0), (9.1, 6, 4.2), wallm, name='hallwall4')      # 2026-12-19: the room was open on two sides
    PC.box((-5, 5.9, 1.4), (5, 5.98, 3.8), PC.mat('gold', color=(0.85, 0.6, 0.2), rough=0.3, metal=1.0), name='backpanel2')
    for x in (-3.4, 0, 3.4): PC.cylinder((x, 5.88, 2.6), 0.75, 0.04, PC.mat('roundel', color=(0.75, 0.12, 0.08), rough=0.4), n=32, name='roundel').rotation_euler = (math.pi / 2, 0, 0)
    for y in (-6, -2.5, 1, 4.5):                                               # gold pilasters down the side wall, red lanterns between
        PC.box((8.9, y - 0.25, 0), (9.0, y + 0.25, 4.2), PC.mat('gold', color=(0.85, 0.6, 0.2), rough=0.3, metal=1.0), name='pilaster')
        PC.cylinder((8.6, y + 1.7, 2.6), 0.22, 0.45, PC.mat('lanternr', color=(0.8, 0.1, 0.06), emit=(1.0, 0.25, 0.1), emit_k=1.5), n=14, name='lantern')
    gold = PC.mat('gold', color=(0.85, 0.6, 0.2), rough=0.3, metal=1.0)
    PC.box((-4, -8.98, 1.6), (4, -8.9, 3.8), gold, name='backpanel')
    for x in (-3, 0, 3):                                                       # a dragon-and-phoenix panel stand-in: gold roundels
        PC.cylinder((x, -8.88, 2.7), 0.7, 0.04, PC.mat('roundel', color=(0.75, 0.12, 0.08), rough=0.4), n=32, name='roundel').rotation_euler = (math.pi / 2, 0, 0)
    PC.box((-9, -9, 4.2), (9, 6, 4.3), PC.mat('hallceil', color=(0.85, 0.8, 0.7), rough=0.8), name='hallceil')
    for cx, cy in ((-3.5, -5), (0, -5), (3.5, -5), (-3.5, -1.5), (3.5, -1.5), (0, 2)):
        PC.cylinder((cx, cy, 3.6), 0.5, 0.5, PC.mat('chand', emit=(1.0, 0.82, 0.55), emit_k=6.0), n=16, r2=0.2, name='chand')
        PC.point((cx, cy, 3.4), 120, (1.0, 0.8, 0.55), 0.4)
    cloth = PC.mat('tcloth', color=(0.92, 0.9, 0.86), rough=0.85); chair = PC.mat('hchair', color=(0.6, 0.08, 0.06), rough=0.5)
    for cx, cy in ((0, 0), (-3.4, -3.2), (3.2, -3.5), (-0.2, -6.2), (-4.5, 1.8), (4.2, 1.2)):
        PC.cylinder((cx, cy, 0.0), 0.85, 0.76, cloth, n=36, name='table')
        PC.cylinder((cx, cy, 0.76), 0.45, 0.02, PC.mat('lazy', color=(0.95, 0.95, 0.95), rough=0.2), n=32, name='lazysusan')
        for a in np.linspace(0, 2 * math.pi, 9)[:-1]:
            PC.box((cx + 1.05 * math.cos(a) - 0.2, cy + 1.05 * math.sin(a) - 0.2, 0.0), (cx + 1.05 * math.cos(a) + 0.2, cy + 1.05 * math.sin(a) + 0.2, 0.46), chair, name='hchair')
            cb = PC.box((-0.21, -0.025, 0.0), (0.21, 0.025, 0.52), chair, name='hchairback'); cb.location = (cx + 1.27 * math.cos(a), cy + 1.27 * math.sin(a), 0.46); cb.rotation_euler = (0, 0, a + math.pi / 2)
        for a in np.linspace(0, 2 * math.pi, 5)[:-1]:                         # teacups, plates and baskets on each table
            PC.cylinder((cx + 0.3 * math.cos(a + 0.4), cy + 0.3 * math.sin(a + 0.4), 0.78), 0.075, 0.05, PC.mat('basket', tex=wood_panel(seed=21, base=(0.75, 0.6, 0.35)), rough=0.8), n=20, name='bask')
            PC.cylinder((cx + 0.66 * math.cos(a), cy + 0.66 * math.sin(a), 0.76), 0.1, 0.01, PC.mat('dplate', color=(0.95, 0.95, 0.93), rough=0.25), n=20, name='dplate')
    # the cart and the steamers, one lid lifting
    cx, cy = 1.15, 0.6
    PC.box((cx - 0.35, cy - 0.5, 0.2), (cx + 0.35, cy + 0.5, 0.9), PC.mat('cart', color=(0.75, 0.75, 0.76), rough=0.25, metal=0.9), name='cart')
    for wx in (-0.3, 0.3):
        for wy in (-0.42, 0.42): PC.cylinder((cx + wx, cy + wy, 0.0), 0.06, 0.2, PC.mat('cwheel', color=(0.05, 0.05, 0.05)), n=10, name='cw')
    bam = PC.mat('bamboo', tex=wood_panel(seed=13, base=(0.78, 0.62, 0.36)), rough=0.8)
    for i, (sx, sy) in enumerate(((-0.12, -0.25), (0.12, -0.25), (-0.12, 0.0), (0.12, 0.0), (0.0, 0.25))):
        for lv in range(2 if i != 4 else 1): PC.cylinder((cx + sx, cy + sy, 0.9 + lv * 0.07), 0.11, 0.065, bam, n=20, name='steamer')
    dumpl = PC.mat('dumpling', color=(0.95, 0.9, 0.82), rough=0.5)
    for a in np.linspace(0, 2 * math.pi, 5)[:-1]:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.03, location=(cx + 0.04 * math.cos(a), cy + 0.25 + 0.04 * math.sin(a), 0.93)); d_ = bpy.context.active_object; d_.scale = (1, 1, 0.8); d_.data.materials.append(dumpl); d_.select_set(False)
    lid = PC.cylinder((0, 0, 0), 0.115, 0.03, bam, n=20, r2=0.1, name='lid')
    st, stf = steam_anim((cx, cy + 0.25, 0.97), n=4, seed=7, k=0.35, w=0.18, hgt=0.4); S.on(stf)
    lady = extra(dict(male=0, age=60, skin='olive', hair='bun', hairc=(40, 36, 34), weight=0.6), 'cartlady', (cx + 0.75, cy + 0.15, 0), heading=facing((cx + 0.75, cy + 0.15, 0), (cx, cy, 0)), top='shirt', topc=wear(k, 'cartlady', (230, 226, 214)))
    lR = A.Hand(lady, 'R', grip='pinch'); lL = A.Hand(lady, 'L', grip='flat')
    fam = [seated(dict(age=70, skin='olive', hair='short', hairc=(210, 208, 204), weight=0.5), 'gpa', (0.0 + 1.05 * math.cos(0.3), 1.05 * math.sin(0.3), 0), facing((1.0, 0.3, 0), (0, 0, 0)), seat=0.46, top='shirt', topc=(90, 100, 110)),
           seated(dict(male=0, age=38, skin='olive', hair='long', hairc=(20, 16, 14), weight=0.45), 'mom', (1.05 * math.cos(1.2), 1.05 * math.sin(1.2), 0), facing((0.38, 1.0, 0), (0, 0, 0)), seat=0.46, top='tee', topc=wear(k, 'mom', (240, 200, 60))),
           seated(dict(age=9, skin='olive', hair='short', hairc=(16, 14, 12), weight=0.4), 'boy', (1.05 * math.cos(2.2), 1.05 * math.sin(2.2), 0), facing((-0.6, 0.85, 0), (0, 0, 0)), seat=0.46, top='tee', topc=wear(k, 'boy', (40, 120, 200)))]
    fam[2].rig.scale = (0.8,) * 3
    gR = A.Hand(fam[0], 'R', grip='pinch'); chop = PC.cylinder_between(V(0, 0, -0.02), V(0, 0.24, 0.0), 0.004, PC.mat('chop', color=(0.2, 0.1, 0.05), rough=0.5), n=6)
    chop2 = PC.cylinder_between(V(0.012, 0, -0.02), V(0.008, 0.24, 0.0), 0.004, PC.mat('chop', color=(0.2, 0.1, 0.05), rough=0.5), n=6); chop2.parent = chop
    for hh in [lady] + fam: S.hero(hh)
    for hh in fam[1:]: relax(hh, 0.5)
    def act_(t):
        lift = seg(t, 0.5, 1.1)
        lp = V(cx, cy + 0.25, 0.975 + 0.25 * lift) + V(0.1 * lift, 0, 0); lid.location = lp; lid.rotation_euler = (0, -0.5 * lift, 0)
        lR.set(lp + V(0.02, 0, 0.04), V(-1, 0, 0), V(0, 0, -1)); lL.set(V(cx + 0.35, cy - 0.2, 0.93), V(-0.3, -1, 0), V(0, 0, -1))
        for o in st: o.hide_render = lift < 0.3
        b = fam[0].rig.matrix_world; fw = b.to_3x3() @ V(0, 1, 0); hp = b.translation
        gR.set(V(hp.x, hp.y, 1.0) + fw * 0.35 + V(0, 0, 0.05 * seg(t, 1.2, 1.8)), (fw + V(0, 0, -0.3)).normalized(), V(0, 0, -1))
        bpy.context.view_layer.update(); gR.hold(chop)
        A.live(lady, t, seed=71, blinks=(1.9,), look=(0.0, 0.2))
        for i, hh in enumerate(fam):
            A.live(hh, t, seed=72 + i, blinks=(0.7 + i * 0.6,), look=(0.0, 0.2))
            A.add(hh, 'spine05', dx=0.08 * seg(t, 1.0, 1.8))
            hh.mesh.data.shape_keys.key_blocks['smile'].value = 0.35 * seg(t, 1.2, 1.9)
    S.on(act_)
    extras_ = [seated(dict(age=40 + 7 * i, male=i % 2, skin=['olive', 'light', 'olive', 'tan'][i], hair='short', hairc=(20, 18, 16)), 'd%d' % i, p_, facing(p_, c_), seat=0.46, top='tee', topc=tc_)
               for i, (p_, c_, tc_) in enumerate((((-3.4 + 1.05, -3.2, 0), (-3.4, -3.2, 0), (200, 60, 50)), ((3.2 - 1.05, -3.5, 0), (3.2, -3.5, 0), (60, 60, 70)),
                                                   ((-0.2, -6.2 + 1.05, 0), (-0.2, -6.2, 0), (240, 240, 236)), ((-0.2 + 1.05, -6.2, 0), (-0.2, -6.2, 0), (60, 110, 160))))]
    for hh in extras_: relax(hh, 0.6); S.hero(hh)
    cam = camera_rig(lens=30, fstop=3.5)
    cams_of(S, k, cam, {'table': (V(-1.55, -1.25, 1.42), V(-1.35, -1.1, 1.4), V(0.9, 0.55, 1.02), V(0.9, 0.55, 1.03), 30),      # across the table: the family's faces, the lid lifting behind them
                        'cart': (V(2.9, -1.9, 2.05), V(2.75, -1.75, 2.0), V(0.6, 0.55, 0.95), V(0.6, 0.55, 0.95), 30)},          # from the cart's side, high: the steamers, the lid, the family leaning in
            focus=V(cx, cy + 0.2, 1.0))
    S.caption = 'dim sum on Elizabeth St'
    return S


@moment('steamstack', 'a steam stack on 7th Av, Midtown', 'night')
def steamstack(k):
    """Midnight on 7th Av: the orange-and-white steam stack pouring steam into the street, lit amber by the lamps; a
    yellow cab drives through it, its headlights cutting the cloud; a man in a coat crosses."""
    sc = PC.setup(k.get('samples', 24)); sky('night', 1.0); sc.view_settings.exposure = 0.3
    S = Shot(dur=k.get('dur', 2.8))
    street(11, -11, wet=True, walk=4.5)
    block(11, -60, 60, ['office', 'prewar2', 'darkbrick'], seed=21, face=-1, night=True, lit=0.55, hmin=40, hmax=80, depth=20,
          shops=[('DELI', (255, 255, 255), (180, 30, 30)), None, ('PHARMACY 24 HRS', (255, 255, 255), (30, 90, 170)), None, ('PIZZA', (255, 230, 60), (30, 30, 30)), None])
    block(-11, -60, 60, ['office', 'prewar2'], seed=22, face=1, night=True, lit=0.55, hmin=40, hmax=80, depth=20)
    sx_, sy_ = 0.6, 1.0
    stripes = np.zeros((64, 64, 3), np.float32)
    for y in range(64): stripes[y] = (0.93, 0.42, 0.1) if (y // 10) % 2 else (0.92, 0.9, 0.86)
    PC.cylinder((sx_, sy_, 0.0), 0.32, 2.6, PC.mat('stack', tex=PC.grime(stripes, 3, 0.25), rough=0.6), n=24, r2=0.3, name='stack')
    S.on(steam_volume((sx_, sy_, 2.45), r0=0.3, r1=3.6, h=11.0, lean=2.2, dens=5.0))     # 2026-12-19: a volume (the crossed sheets read as hair in the frame check)
    lp = [lamp_post(x, -6.9, 0.15, arm=(0, 1), power=900) for x in (-9, 6)] + [lamp_post(x, 6.9, 0.15, arm=(0, -1), power=900) for x in (-2,)]
    PC.point((sx_, sy_ + 1.0, 1.0), 300, (1.0, 0.6, 0.3), 1.0)                  # the steam glows amber from the lamps
    taxi = cab((0, 0, 0), heading=-math.pi / 2)
    S.on(lambda t: setattr(taxi, 'location', (-9 + 6.5 * t, 3.0, 0.0)))          # 2026-12-19: in the far lane, through the cloud (in the near lane it filled the frame)
    man = extra(dict(age=44, skin='light', hair='short', hairc=(60, 50, 40), weight=0.55), 'coatman', (0, 0, 0), top='hoodie', topc=(30, 32, 36), sleeve='long'); S.hero(man)
    S.on(lambda t: A.walker(man, (5.5, -8.0, 0.15), (-5.5, -8.5, 0.15), t, 'walk_normal', off=4.0))
    cam = camera_rig(lens=28, fstop=4.5)
    cams_of(S, k, cam, {'across': (V(-2.5, -9.8, 0.9), V(-2.2, -9.2, 0.95), V(0.6, 1.0, 2.6), V(0.6, 1.0, 2.8), 28),
                        'avenue': (V(-9.5, -4.6, 1.5), V(-9.0, -4.5, 1.5), V(0.9, 1.0, 3.6), V(0.9, 1.0, 3.7), 30)},           # down the avenue: the stack in the road, the cab coming through
            focus=V(0.6, 1.0, 1.5))
    S.caption = 'a steam stack on 7th Av'
    return S


@moment('coney', 'the Coney Island boardwalk', 'golden')
def coney(k):
    """Late afternoon on the Coney Island boardwalk: a couple at the rail, he finishes a hot dog, she laughs; the big
    wheel turning slowly against the low sun, the beach and the Atlantic behind, people strolling the planks."""
    hour = vary(k, 'time', ['golden', 'day'])
    sc = PC.setup(k.get('samples', 24)); sky(hour, 1.0, sun_el={'golden': 9, 'day': 40}[hour], sun_az=255); sc.view_settings.exposure = {'golden': 0.3, 'day': -0.6}[hour]
    S = Shot(dur=k.get('dur', 2.8))
    pl = PC.mat('planks', tex=TX.planks(3)[..., :3], rough=0.8)
    PC.box((-60, -6, -0.2), (60, 6, 0.0), pl, uv_scale=30.0, name='boardwalk')
    PC.box((-60, 6, -2.2), (60, 120, -1.9), PC.mat('sand', color=(0.78, 0.66, 0.48), rough=1.0), name='sand')
    wm = bpy.data.materials.new('sea'); wm.use_nodes = True; wb = wm.node_tree.nodes['Principled BSDF']; wb.inputs['Base Color'].default_value = (0.05, 0.12, 0.16, 1); wb.inputs['Roughness'].default_value = 0.12
    nz = wm.node_tree.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40.0; bp = wm.node_tree.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.3
    wm.node_tree.links.new(nz.outputs['Fac'], bp.inputs['Height']); wm.node_tree.links.new(bp.outputs['Normal'], wb.inputs['Normal'])
    PC.box((-900, 60, -2.0), (900, 2000, -1.95), wm, name='sea')
    rail = PC.mat('rail', color=(0.1, 0.22, 0.14), rough=0.5, metal=0.6)
    PC.cylinder_between(V(-60, 5.8, 1.05), V(60, 5.8, 1.05), 0.035, rail, n=8); PC.cylinder_between(V(-60, 5.8, 0.55), V(60, 5.8, 0.55), 0.025, rail, n=8)
    for x in np.arange(-30, 30, 1.8): PC.cylinder((x, 5.8, 0), 0.03, 1.05, rail, n=6, name='baluster')
    # the wheel, turning
    wc_, wr = V(-5, 46, 20), 19.0
    wheel = A.empty('wheel'); wheel.location = wc_; wheel.rotation_mode = 'XYZ'
    wmat = PC.mat('wheelm', color=(0.85, 0.85, 0.82), rough=0.4, metal=0.6)
    for ring in (wr, wr * 0.62):
        for i in range(48):
            a0 = 2 * math.pi * i / 48; a1 = 2 * math.pi * (i + 1) / 48
            o = PC.cylinder_between(V(ring * math.cos(a0), 0, ring * math.sin(a0)), V(ring * math.cos(a1), 0, ring * math.sin(a1)), 0.18, wmat, n=6); o.parent = wheel
    cars = []
    for i in range(16):
        a = 2 * math.pi * i / 16
        o = PC.cylinder_between(V(0, 0, 0), V(wr * math.cos(a), 0, wr * math.sin(a)), 0.12, wmat, n=6); o.parent = wheel
        c_ = PC.box((-1.0, -0.8, -2.2), (1.0, 0.8, 0.0), PC.mat(('gond', i % 3), color=[(0.85, 0.15, 0.12), (0.95, 0.75, 0.1), (0.15, 0.4, 0.8)][i % 3], rough=0.4), name='gond'); cars.append((c_, a))
    for sx in (-1, 1):
        PC.cylinder_between(V(wc_.x + sx * 12, wc_.y, -2.0), wc_, 0.5, wmat, n=8)
    def turn_(t):
        wheel.rotation_euler = (0, 0.03 * t, 0)
        for c_, a in cars:
            aa = a - 0.03 * t; c_.location = wc_ + V(wr * math.cos(aa), -1.0, wr * math.sin(aa))
    S.on(turn_)
    for i in range(6):                                                         # the boardwalk's shops behind, shuttered and open
        x0 = -30 + i * 9
        building(x0, x0 + 8.5, -6.0, 6.5, 'tenement3', 300 + i, lit=0.2, face='+y', emit=0.3)
    shopfront(-12, -3.5, -6.0, 'HOT DOGS  CLAMS  BEER', (255, 255, 255), (30, 110, 60), face=1, night=False, seed=4, awning=(0.85, 0.2, 0.15))
    shopfront(6, 14, -6.0, 'SOUVENIRS  T-SHIRTS', (30, 30, 30), (250, 210, 40), face=1, night=False, seed=5, awning=(0.15, 0.35, 0.75))
    he = extra(dict(age=28, skin='brown', hair='short', hairc=(16, 14, 12), weight=0.55, beard=True), 'hotdog', (0.0, 5.32, 0), heading=math.radians(-14), top='tee', topc=wear(k, 'hotdog', (240, 240, 236)))     # 2026-12-19: both at the rail facing the sea (they stood with their backs to it, arms bent behind them)
    she = extra(dict(male=0, age=26, skin='tan', hair='long', hairc=(40, 26, 18), weight=0.42), 'girl', (0.8, 5.34, 0), heading=math.radians(22), top='tee', topc=wear(k, 'girl', (200, 70, 60)))
    hR = A.Hand(he, 'R', grip='pinch'); hL = A.Hand(he, 'L', grip='relax'); sR = A.Hand(she, 'R', grip='relax'); sL = A.Hand(she, 'L', grip='flat')
    dog = A.empty('dog')
    bun = PC.cylinder((0, 0, 0), 0.025, 0.16, PC.mat('bun', color=(0.85, 0.6, 0.32), rough=0.7), n=12, name='bun'); bun.rotation_euler = (math.pi / 2, 0, 0); bun.location = (0, 0.08, 0); bun.parent = dog
    frank = PC.cylinder((0, 0, 0), 0.013, 0.18, PC.mat('frank', color=(0.6, 0.22, 0.12), rough=0.4), n=10, name='frank'); frank.rotation_euler = (math.pi / 2, 0, 0); frank.location = (0, 0.09, 0.022); frank.parent = dog
    must = PC.cylinder((0, 0, 0), 0.004, 0.16, PC.mat('mustard', color=(0.95, 0.75, 0.05), rough=0.4), n=6, name='mustard'); must.rotation_euler = (math.pi / 2, 0, 0); must.location = (0, 0.09, 0.036); must.parent = dog
    for hh in (he, she): S.hero(hh)
    walkers_ = [extra(dict(age=30 + i * 9, male=i % 2, skin=['light', 'dark', 'olive'][i], hair='short', hairc=(30, 24, 20)), 'bw%d' % i, (0, 0, 0), top='tee', topc=tc_) for i, tc_ in enumerate(((60, 140, 200), (240, 200, 60), (200, 200, 200)))]
    for hh in walkers_: S.hero(hh)
    def act_(t):
        A.live(he, t, seed=81, blinks=(1.6,), look=(0.0, 0.05)); A.live(she, t, seed=82, blinks=(0.6, 2.3), look=(-0.25, 0.0))
        bpy.context.view_layer.update(); m_ = mouth_now(he); b = he.rig.matrix_world; fw = b.to_3x3() @ V(0, 1, 0); sd = b.to_3x3() @ V(1, 0, 0)
        u = seg(t, 0.3, 1.0) - seg(t, 1.5, 2.1)
        tip = (m_ + fw * 0.25 + sd * 0.1 - V(0, 0, 0.25)).lerp(m_ + fw * 0.02, u)
        hR.set(tip - sd * 0.0 + fw * 0.12 + sd * 0.06 - V(0, 0, 0.03), (-fw - sd * 0.6).normalized(), (sd * -0.3 + V(0, 0, 1)).normalized())
        bpy.context.view_layer.update(); hR.hold(dog)
        dog.rotation_mode = 'QUATERNION'
        kb = he.mesh.data.shape_keys.key_blocks; kb['open'].value = 0.4 * seg(t, 0.75, 1.0) - 0.35 * seg(t, 1.1, 1.3)
        hL.set(V(b.translation.x - 0.22, 5.74, 1.09), V(0, 1, 0), V(0, 0, -1))
        bs = she.rig.matrix_world
        sL.set(V(bs.translation.x - 0.2, 5.74, 1.09), V(0, 1, 0), V(0, 0, -1)); sR.set(V(bs.translation.x + 0.2, 5.74, 1.09), V(0, 1, 0), V(0, 0, -1))
        kb2 = she.mesh.data.shape_keys.key_blocks; kb2['smile'].value = 0.3 + 0.4 * seg(t, 1.3, 1.8); kb2['open'].value = 0.2 * seg(t, 1.3, 1.6)
        A.walker(walkers_[0], (-14, -1.0, 0), (14, -0.5, 0), t, 'walk_slow', off=11.0)
        A.walker(walkers_[1], (12, 1.5, 0), (-12, 1.2, 0), t, 'walk_a', off=8.0)
        A.walker(walkers_[2], (-14, 2.6, 0), (14, 3.0, 0), t, 'walk_b', off=4.0)
    S.on(act_)
    cam = camera_rig(lens=30, fstop=4.0)
    cams_of(S, k, cam, {'rail': (V(0.9, 2.5, 1.55), V(0.8, 2.8, 1.55), V(0.2, 8.0, 2.5), V(0.2, 8.0, 2.6), 24),                 # behind them at the rail: the wheel, the beach, the sea
                        'along': (V(3.3, 4.9, 1.5), V(3.1, 4.95, 1.5), V(0.3, 5.6, 1.42), V(0.3, 5.6, 1.42), 40)},             # along the rail: the two in profile, the planks running off
            focus=V(0.3, 5.3, 1.5))
    S.caption = 'the Coney Island boardwalk'
    return S


# ------------------------------------------------------------------------------------------------ 2026-12-19: more moments
def water(x0, x1, y0, y1, z, col=(0.02, 0.04, 0.07), rough=0.1, scale=0.35, bump=0.6, speed=(3.0, 0.4)):
    """Open water: a dark glossy sheet whose swell (a noise bump) drifts by. Returns f(t)."""
    wm = bpy.data.materials.new('water2'); wm.use_nodes = True; nt = wm.node_tree; wb = nt.nodes['Principled BSDF']
    wb.inputs['Base Color'].default_value = (*col, 1); wb.inputs['Roughness'].default_value = rough
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    mp.inputs['Scale'].default_value = (1.0, 0.35, 1.0)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 4.0; nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.6
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], wb.inputs['Normal'])
    PC.box((x0, y0, z - 0.1), (x1, y1, z), wm, name='water')
    def f(t): mp.inputs['Location'].default_value = (t * speed[0], t * speed[1], t * 0.3)
    return f


def gulls(n, box, seed=1, col=(0.9, 0.9, 0.88)):
    """A few gulls gliding through `box` ((x0, y0, z0), (x1, y1, z1)): two wings each, beating slowly. Returns f(t)."""
    rs = random.Random(seed); m = PC.mat('gull', color=col, rough=0.8); birds = []
    for i in range(n):
        root = A.empty('gull%d' % i); wings = []
        for sx in (-1, 1):
            me = bpy.data.meshes.new('wing'); me.from_pydata([(0, 0.12, 0), (0, -0.14, 0), (sx * 0.62, -0.06, 0), (sx * 0.3, 0.1, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m)
            o = bpy.data.objects.new('wing', me); bpy.context.scene.collection.objects.link(o); o.parent = root; wings.append((o, sx))
        b = PC.cylinder((0, -0.2, -0.03), 0.045, 0.06, m, n=6, name='gullbody'); b.parent = root
        p = Vector([rs.uniform(box[0][j], box[1][j]) for j in range(3)]); v = Vector((rs.choice((-1, 1)) * rs.uniform(5, 8), rs.uniform(-1, 1), rs.uniform(-0.3, 0.3)))
        birds.append((root, wings, p, v, rs.uniform(0, 6), rs.uniform(1.5, 3.0)))
    def f(t):
        for root, wings, p, v, ph, sc_ in birds:
            root.location = p + v * t; root.rotation_euler = (0, 0, math.atan2(-v.x, v.y)); root.scale = (sc_,) * 3
            for o, sx in wings: o.rotation_euler = (0, -sx * 0.5 * math.sin(t * 5.0 + ph), 0)
    return f


@moment('ferry', 'the Staten Island ferry, out in the harbor', 'dusk')
def ferry(k):
    """The free boat home at the end of the day: three people at the rail of the lower deck, one filming, the water
    sliding by, gulls keeping up, downtown's towers lit across the harbor."""
    hour = vary(k, 'time', ['dusk', 'sunset', 'night'])
    sc = PC.setup(k.get('samples', 24)); sky(hour, 1.0, sun_az=205); sc.view_settings.exposure = {'dusk': 0.9, 'sunset': 0.3, 'night': 0.5}[hour]
    S = Shot(dur=k.get('dur', 2.8))
    hull = PC.mat('ferrypaint', color=wear(k, 'hull', (0.82, 0.36, 0.06), [(0.82, 0.36, 0.06), (0.12, 0.3, 0.42), (0.75, 0.74, 0.7)]), rough=0.5)   # a boat of our own: plain paint, no marks
    steel = PC.mat('decksteel', tex=PC.grime(np.ones((128, 128, 3), np.float32) * np.array((0.2, 0.26, 0.24)), 6, 0.5), rough=0.55)
    PC.box((-30, -5, -0.2), (30, 1.25, 0.0), steel, uv_scale=10.0, name='deck')
    PC.box((-30, -5, 2.55), (30, -2.2, 2.8), hull, name='upperdeck')            # 2026-12-19: a short overhang (a full one filled the top of the frame)
    PC.box((-30, -3.2, 0.0), (30, -3.0, 2.55), hull, name='cabinwall')
    PC.box((-30, 1.2, -4.5), (30, 1.3, 0.12), hull, name='hullside')
    for x in np.arange(-28, 29, 3.2):                                           # the cabin's windows, lit; the posts that carry the deck above
        PC.quad((x - 1.1, -2.99, 1.0), (x + 1.1, -2.99, 1.0), (x + 1.1, -2.99, 2.0), (x - 1.1, -2.99, 2.0), PC.mat('cabwin', emit=(1.0, 0.82, 0.55), emit_k=2.5), name='cabwin')
        PC.quad((x - 0.3, -2.6, 2.54), (x + 0.3, -2.6, 2.54), (x + 0.3, -2.4, 2.54), (x - 0.3, -2.4, 2.54), PC.mat('decklamp', emit=(1.0, 0.85, 0.6), emit_k=10.0), name='decklamp')
    rail = PC.mat('ferryrail', color=(0.75, 0.74, 0.7), rough=0.4, metal=0.5)
    for z_ in (1.1, 0.75, 0.4): PC.cylinder_between(V(-30, 1.05, z_), V(30, 1.05, z_), 0.03 if z_ > 1 else 0.018, rail, n=8)
    for x in np.arange(-29, 30, 1.6): PC.cylinder((x, 1.05, 0), 0.022, 1.1, rail, n=6, name='stanchion')
    PC.box((-2.6, -2.95, 0.42), (2.6, -2.5, 0.48), PC.mat('ferrybench', tex=wood_panel(seed=15, base=(0.5, 0.34, 0.2)), rough=0.5), name='bench')
    for x in (-2.4, 0, 2.4): PC.box((x - 0.04, -2.9, 0), (x + 0.04, -2.55, 0.42), rail, name='benchleg')
    ring = PC.cylinder((0, 0, 0), 0.32, 0.09, PC.mat('lifering', color=(0.9, 0.3, 0.1), rough=0.6), n=20, name='lifering'); ring.rotation_euler = (math.pi / 2, 0, 0); ring.location = (-3.4, -2.92, 1.5)
    PC.area((0.2, -0.9, 2.45), (0.2, 0.6, 1.2), {'dusk': 90, 'sunset': 60, 'night': 160}[hour], (1.0, 0.82, 0.58), 2.5, size_y=0.5)      # the deck's lamps on their backs
    S.on(water(-20000, 20000, 1.3, 30000, -4.4, col=(0.02, 0.045, 0.07) if hour != 'sunset' else (0.05, 0.06, 0.08)))
    sky_city(0, 620, dist=40, n=34, seed=11, lit=0.6 if hour != 'sunset' else 0.35, h=(60, 230), width=900, face=1)
    S.on(gulls(3, ((-18, 25, 5.0), (18, 60, 12.0)), seed=k.get('seed') or 2))
    ppl = [extra(dict(age=34, male=0, skin='tan', hair='long', hairc=(40, 28, 20), weight=0.45), 'f1', (-0.55, 0.58, 0), heading=math.radians(8), top='hoodie', topc=wear(k, 'f1', (170, 60, 50)), sleeve='long'),
           extra(dict(age=41, skin='dark', hair='short', hairc=(14, 12, 10), weight=0.6, beard=True), 'f2', (0.3, 0.62, 0), heading=math.radians(-6), top='shirt', topc=wear(k, 'f2', (60, 70, 90))),
           extra(dict(age=23, skin='olive', hair='short', hairc=(18, 16, 14), weight=0.45), 'f3', (1.35, 0.5, 0), heading=math.radians(-18), top='hoodie', topc=wear(k, 'f3', (230, 228, 220)), sleeve='long', cap_=wear(k, 'f3cap', (24, 30, 60), CAPS))]
    hands = [(A.Hand(h, 'L', grip='flat'), A.Hand(h, 'R', grip='flat')) for h in ppl[:2]]
    pR = A.Hand(ppl[2], 'R', grip='phone'); pL = A.Hand(ppl[2], 'L', grip='flat')
    phone = PC.box((-0.035, -0.075, -0.004), (0.035, 0.075, 0.004), PC.mat('phone', color=(0.02, 0.02, 0.025), rough=0.2), name='phone')
    scr = PC.quad((-0.03, -0.068, -0.0045), (0.03, -0.068, -0.0045), (0.03, 0.068, -0.0045), (-0.03, 0.068, -0.0045), PC.mat('screen', emit=(0.6, 0.7, 0.9), emit_k=3.0), name='scr'); scr.parent = phone
    for hh in ppl: S.hero(hh)
    def act_(t):
        for hh, (Lh, Rh) in zip(ppl[:2], hands):                                # forearms on the rail
            x = hh.rig.location.x
            Lh.set(V(x - 0.2, 1.02, 1.14), V(0, 1, 0), V(0, 0, -1)); Rh.set(V(x + 0.2, 1.02, 1.14), V(0, 1, 0), V(0, 0, -1))
            A.add(hh, 'spine05', dx=0.14)
        b = ppl[2].rig.matrix_world; fw = b.to_3x3() @ V(0, 1, 0); hp = b.translation
        pR.set(V(hp.x, hp.y, 1.6) + fw * 0.38 + V(0, 0, 0.02 * math.sin(t * 1.3)), V(0, 0, 1), -fw); pL.set(V(hp.x - 0.2, 1.02, 1.14), V(0, 1, 0), V(0, 0, -1))
        bpy.context.view_layer.update(); pR.hold(phone)
        A.live(ppl[0], t, seed=101, blinks=(1.1,), look=(0.25 * seg(t, 0.8, 1.8), 0.1)); A.live(ppl[1], t, seed=102, blinks=(2.0,), look=(-0.15, 0.12)); A.live(ppl[2], t, seed=103, blinks=(0.7,), look=(0.0, 0.2))
        ppl[0].mesh.data.shape_keys.key_blocks['smile'].value = 0.4 * seg(t, 0.9, 1.7)
    S.on(act_)
    cam = camera_rig(lens=28, fstop=5.6)
    roll = lambda f: (lambda t: (f(t), setattr(cam, 'rotation_quaternion', cam.rotation_quaternion @ Quaternion((0, 0, 1), 0.012 * math.sin(t * 1.4)))))   # the boat's slow roll
    cams_of(S, k, cam, {'deck': (V(0.2, -2.6, 1.6), V(0.3, -2.3, 1.6), V(0.4, 6, 1.9), V(0.4, 6, 2.0), 18),                # from the bench: their backs, the harbor, the towers
                        'rail': (V(-2.7, 0.2, 1.55), V(-2.5, 0.2, 1.55), V(0.6, 0.9, 1.45), V(0.6, 0.9, 1.45), 30),           # along the rail: three profiles, the water going by
                        'wide': (V(3.4, -2.4, 1.3), V(3.1, -2.2, 1.3), V(0.0, 5, 1.5), V(0.0, 5, 1.6), 22)},
            focus=V(0.3, 0.6, 1.5))
    for n_ in list(S.cams): S.cams[n_] = roll(S.cams[n_])
    S.caption = 'the ferry home'
    return S


@moment('laundromat', 'a laundromat on Nostrand Av, 1am', 'night')
def laundromat(k):
    """One in the morning at the laundromat: the dryers turning, someone on the bench with a phone waiting them out,
    someone folding at the table, the tube lights humming, the street dark in the window."""
    sc = PC.setup(k.get('samples', 24)); PC.world((0.02, 0.025, 0.04), 0.3); sc.view_settings.exposure = -0.2
    S = Shot(dur=k.get('dur', 2.8))
    wallc = vary(k, 'walls', ['mint', 'butter', 'pink', 'blue']); wc_ = {'mint': (0.55, 0.74, 0.66), 'butter': (0.86, 0.78, 0.5), 'pink': (0.84, 0.6, 0.62), 'blue': (0.5, 0.64, 0.8)}[wallc]
    wallm = PC.mat('lwall', tex=PC.grime(np.ones((128, 128, 3), np.float32) * np.array(wc_), 5, 0.3), rough=0.6)
    PC.box((-4, -3.7, 0), (4, -3.6, 3.0), wallm, name='lback'); PC.box((-4.1, -3.7, 0), (-4.0, 3.0, 3.0), wallm, name='lside')
    PC.box((-4, -3.7, -0.05), (4, 3.0, 0.0), PC.mat('lfloor', tex=tiles((0.82, 0.8, 0.74), (0.3, 0.42, 0.46), cells=8, seed=6, dirt=0.4), rough=0.3), uv_scale=7.0, name='lfloor')
    PC.box((-4, -3.7, 3.0), (4, 3.0, 3.1), PC.mat('lceil', tex=tiles((0.8, 0.79, 0.74), cells=6, seed=8, grout=(0.55, 0.54, 0.5), dirt=0.5), rough=0.9), uv_scale=4.0, name='lceil')
    PC.box((4.0, -3.7, 0), (4.1, 3.0, 0.9), wallm, name='lfront'); PC.box((4.0, -3.7, 2.5), (4.1, 3.0, 3.0), wallm, name='lfront2')       # the street side: a wall under and over the glass
    PC.quad((4.3, -3.7, 0.9), (4.3, 3.0, 0.9), (4.3, 3.0, 2.5), (4.3, -3.7, 2.5), fac_mat('tenement', 44, 0.35, bays=3, floors=2, emit=1.2), name='acrossstreet')
    PC.point((5.5, 0.5, 2.3), 150, (1.0, 0.6, 0.3), 0.3)                         # the street lamp outside
    white = PC.mat('enamel', color=(0.86, 0.86, 0.83), rough=0.3); dark = PC.mat('drumdark', color=(0.02, 0.02, 0.03), rough=0.3)
    chrome = PC.mat('chrome', color=(0.8, 0.8, 0.8), metal=1.0, rough=0.15); glass = bpy.data.materials.new('doorglass'); glass.use_nodes = True
    gb = glass.node_tree.nodes['Principled BSDF']; gb.inputs['Roughness'].default_value = 0.05; gb.inputs['Alpha'].default_value = 0.15
    rs = random.Random(k.get('seed') or 5); drums = []
    for row, (z0, hgt) in enumerate(((0.0, 0.95), (0.98, 0.95))):               # washers below, dryers stacked on them, along the back wall
        for i in range(9):
            x = -3.55 + i * 0.8
            PC.box((x, -3.6, z0), (x + 0.76, -2.95, z0 + hgt), white, name='machine')
            PC.box((x + 0.05, -2.95, z0 + hgt - 0.14), (x + 0.71, -2.94, z0 + hgt - 0.03), PC.mat('panel', color=(0.2, 0.22, 0.25), rough=0.4), name='panel')
            run = rs.random() < (0.55 if row else 0.3)
            PC.box((x + 0.52, -2.94, z0 + hgt - 0.12), (x + 0.66, -2.935, z0 + hgt - 0.06), PC.mat(('led', run), emit=(1.0, 0.25, 0.1) if run else (0.1, 0.5, 0.2), emit_k=4.0 if run else 0.6), name='led')
            cz = z0 + hgt * 0.45
            for r_, m_, y_ in ((0.27, chrome, -2.945), (0.225, dark, -2.94)):
                o = PC.cylinder((0, 0, 0), r_, 0.02, m_, n=28, name='door'); o.rotation_euler = (math.pi / 2, 0, 0); o.location = (x + 0.38, y_, cz)
            if run or rs.random() < 0.4:                                        # a load behind the glass; a running one tumbles
                load = PC.cylinder((0, 0, 0), 0.21, 0.01, PC.mat(('load', row, i), tex=TX.clothes(row * 9 + i, 64)[..., :3], rough=0.9, emit_k=0.5 if row else 0.0), n=24, name='load')
                load.rotation_euler = (math.pi / 2, 0, 0); load.location = (x + 0.38, -2.915, cz)
                if run: drums.append((load, (1.0 if row else -2.2) * rs.uniform(0.8, 1.2), rs.uniform(0, 6)))
            # (no glass over the door: in the frame check it mirrored the room and hid the loads)
    S.on(lambda t: [setattr(o, 'rotation_euler', (math.pi / 2, ph + t * w * 2 * math.pi, 0)) for o, w, ph in drums])
    for kk, (txt, fg, bg) in enumerate((('WASH 3.50   DRY .25 / 6 MIN', (250, 250, 240), (30, 60, 120)), ('LAST WASH 12 AM', (250, 220, 60), (150, 30, 30)), ('NOT RESPONSIBLE FOR LOST SOCKS', (30, 30, 30), (240, 236, 220)))):
        PC.quad((-3.4 + kk * 2.35, -3.59, 2.2), (-1.2 + kk * 2.35, -3.59, 2.2), (-1.2 + kk * 2.35, -3.59, 2.6), (-3.4 + kk * 2.35, -3.59, 2.6), sign_mat(txt, fg, bg, 0.5), uv=((1, 0), (0, 0), (0, 1), (1, 1)), name='lsign')
    PC.box((-3.95, -0.6, 0.86), (-3.1, 1.6, 0.9), PC.mat('foldtop', color=(0.9, 0.88, 0.8), rough=0.4), name='foldtable')        # the folding table on the side wall
    for y in (-0.5, 1.5): PC.box((-3.2, y - 0.03, 0), (-3.14, y + 0.03, 0.86), chrome, name='tableleg')
    for i, c_ in enumerate(((0.8, 0.2, 0.2), (0.9, 0.9, 0.86), (0.2, 0.35, 0.7), (0.9, 0.75, 0.3))):                         # folded stacks
        PC.box((-3.8, -0.35 + i * 0.22, 0.9), (-3.45, -0.17 + i * 0.22, 0.9 + 0.035 * (2 + i % 3)), PC.mat(('fold', i), color=c_, rough=0.9), name='folded')
    PC.box((-0.9, -1.2, 0.4), (1.1, -0.75, 0.46), PC.mat('lbench', tex=wood_panel(seed=17, base=(0.55, 0.4, 0.25)), rough=0.5), name='lbench')
    for x in (-0.8, 1.0): PC.box((x - 0.03, -1.15, 0), (x + 0.03, -0.8, 0.4), chrome, name='benchleg')
    cart = PC.mat('cartwire', color=(0.75, 0.75, 0.76), metal=0.9, rough=0.3)                                                  # a rolling basket, a hamper in it
    for x0, x1, y0, y1 in ((1.9, 2.5, -1.6, -1.57), (1.9, 2.5, -0.83, -0.8), (1.9, 1.93, -1.6, -0.8), (2.47, 2.5, -1.6, -0.8)): PC.box((x0, y0, 0.35), (x1, y1, 0.85), cart, name='basket')
    PC.box((1.93, -1.57, 0.36), (2.47, -0.83, 0.7), PC.mat('hamper', color=wear(k, 'hamper', (0.25, 0.4, 0.7), [(0.25, 0.4, 0.7), (0.8, 0.3, 0.3), (0.9, 0.85, 0.75)]), rough=0.9), name='hamper')
    PC.cylinder((2.2, -1.2, 0.85), 0.012, 0.9, cart, n=6, name='cartpole')
    clock = PC.cylinder((0, 0, 0), 0.22, 0.03, PC.mat('clockface', color=(0.95, 0.94, 0.9), rough=0.4), n=28, name='clock'); clock.rotation_euler = (math.pi / 2, 0, 0); clock.location = (3.2, -3.57, 2.45)
    for ang, ln in ((math.radians(-32), 0.11), (math.radians(-36), 0.17)):       # five past one
        PC.cylinder_between(V(3.2, -3.535, 2.45), V(3.2 + ln * math.sin(-ang), -3.535, 2.45 + ln * math.cos(ang)), 0.008, dark, n=4)
    for yy in (-2.2, 0.2):
        PC.quad((-2.6, yy - 0.12, 2.98), (2.6, yy - 0.12, 2.98), (2.6, yy + 0.12, 2.98), (-2.6, yy + 0.12, 2.98), PC.mat('ltube', emit=(0.9, 1.0, 0.95), emit_k=5.0), name='tube')
    PC.area((0, -1.0, 2.9), (0, -1.0, 0), 330, (0.9, 1.0, 0.94), 3.0, size_y=2.5)
    sit_ = seated(dict(age=27, male=0, skin='brown', hair='bun', hairc=(16, 14, 12), weight=0.48), 'waiter', (0.25, -0.97, 0.0), math.pi, seat=0.46, top='hoodie', topc=wear(k, 'waiter', (200, 120, 140)), sleeve='long')
    wR = A.Hand(sit_, 'R', grip='phone'); wL = A.Hand(sit_, 'L', grip='relax')
    phone = PC.box((-0.035, -0.075, -0.004), (0.035, 0.075, 0.004), PC.mat('phone', color=(0.02, 0.02, 0.025), rough=0.2), name='phone')
    PC.point((0.25, -1.35, 0.95), 1.5, (0.7, 0.8, 1.0), 0.05)                      # the screen on her face
    two = vary(k, 'people', [2, 1, 2]) == 2
    S.hero(sit_); folder = None
    if two:
        folder = extra(dict(age=52, skin='tan', hair='short', hairc=(110, 106, 100), weight=0.66, beard=True), 'folder', (-2.75, 0.5, 0), heading=math.radians(90), top='tee', topc=wear(k, 'folder', (240, 240, 236)))
        fR = A.Hand(folder, 'R', grip='flat'); fL = A.Hand(folder, 'L', grip='flat'); S.hero(folder)
        towel = PC.box((-0.2, -0.14, 0), (0.2, 0.14, 0.03), PC.mat('towel', color=(0.3, 0.6, 0.55), rough=0.95), name='towel'); towel.location = (-3.3, 0.5, 0.9)
    def act_(t):
        b = sit_.rig.matrix_world; fw = b.to_3x3() @ V(0, 1, 0); sd = b.to_3x3() @ V(1, 0, 0); hp = b.translation
        up = seg(t, 1.3, 1.9)                                                    # she looks up from the phone at her dryer
        wR.set(V(hp.x, hp.y, 0) + fw * 0.32 + sd * 0.06 + V(0, 0, 0.74), fw + V(0, 0, 0.6), -fw + V(0, 0, 0.5)); wL.set(V(hp.x, hp.y, 0) + fw * 0.3 - sd * 0.14 + V(0, 0, 0.6), fw, V(0, 0, -1))
        bpy.context.view_layer.update(); wR.hold(phone)
        A.live(sit_, t, seed=111, blinks=(0.6, 2.2), look=(0.0, -0.4 + 0.5 * up))
        if two:
            u = 0.5 + 0.5 * math.sin(t * 2.2)                                    # smoothing a towel flat, over and over
            fR.set(V(-3.3, 0.36 - 0.1 * u, 0.95), V(-1, 0, 0), V(0, 0, -1)); fL.set(V(-3.3, 0.64 + 0.1 * u, 0.95), V(-1, 0, 0), V(0, 0, -1))
            A.live(folder, t, seed=112, blinks=(1.5,), look=(0.0, -0.35)); A.add(folder, 'spine05', dx=0.1)
    S.on(act_)
    cam = camera_rig(lens=26, fstop=4.0)
    cams_of(S, k, cam, {'door': (V(2.9, 2.3, 1.45), V(2.65, 2.05, 1.43), V(-0.9, -1.6, 0.95), V(-0.9, -1.6, 0.95), 24),          # from the door: the whole room, her on the bench, the wall of machines
                        'bench': (V(-1.3, -2.6, 1.15), V(-1.15, -2.55, 1.15), V(1.3, 0.1, 0.95), V(1.3, 0.1, 0.95), 26),          # from the machines' side: her face in the phone's light, the street window behind
                        'row': (V(3.3, -2.2, 1.1), V(3.0, -2.2, 1.1), V(-2.5, -2.75, 1.0), V(-2.5, -2.75, 1.0), 30)},           # down the row of doors, the loads turning
            focus=V(0.25, -1.0, 1.0))
    S.caption = 'the laundromat at 1am'
    return S


@moment('bodegacat', 'a bodega window on Knickerbocker Av, Bushwick', 'night')
def bodegacat(k):
    """Late, the gate still up: the bodega's cat loafed in the window between the plants and the lotto sign, tail
    flicking, watching the sidewalk; somebody walks by; the shop's light on the wet pavement."""
    wet = vary(k, 'weather', ['dry', 'rain']) == 'rain'
    sc = PC.setup(k.get('samples', 24)); sky('night', 1.0); sc.view_settings.exposure = 0.0
    S = Shot(dur=k.get('dur', 2.8))
    building(-12, -2.6, 0.0, 14, 'redbrick', 61, lit=0.3, face='+y', emit=1.8); building(2.6, 12, 0.0, 14, 'redbrick', 62, lit=0.3, face='+y', emit=1.8)
    PC.box((-2.6, -10, 3.55), (2.6, 0.0, 14), PC.mat(('side', 'redbrick'), color=(0.35, 0.28, 0.24), rough=0.9), name='bld')       # over the shop (a whole building's box hid the shop inside it)
    PC.quad((-2.6, 0.02, 3.55), (2.6, 0.02, 3.55), (2.6, 0.02, 14), (-2.6, 0.02, 14), fac_mat('tenement', 63, 0.3, bays=2, floors=3, emit=1.8), name='facade')
    PC.box((-30, 0.0, 0.0), (30, 4.2, 0.15), PC.mat(('bwalk', wet), tex=TX.sidewalk(5)[..., :3], rough=0.22 if wet else 0.85), uv_scale=12.0, name='walk')
    ground(-30, 30, 4.2, 16, 'asphalt', 7, z=0.0, uvs=8.0, wet=wet)
    look_ = vary(k, 'awning', ['red', 'green', 'blue', 'yellow'], step=3)
    fg, bg = {'red': ((255, 236, 60), (170, 28, 28)), 'green': ((250, 250, 240), (20, 100, 55)), 'blue': ((250, 250, 240), (25, 60, 140)), 'yellow': ((30, 30, 30), (240, 200, 50))}[look_]
    frame = PC.mat('shopframe', color=(0.07, 0.07, 0.08), rough=0.4, metal=0.5)
    PC.box((-2.6, 0.0, 0.15), (2.6, 0.1, 0.85), PC.mat('kick', tex=tiles((0.75, 0.2, 0.15), (0.9, 0.88, 0.8), cells=8, seed=3, dirt=0.4), rough=0.5), uv_scale=1.5, name='kickwall')
    PC.box((-2.6, 0.0, 2.75), (2.6, 0.14, 3.55), sign_mat('DELI  GROCERY  ATM  24 HRS', fg, bg, 1.3, w=1024, h=160), name='fascia')
    PC.quad((-2.6, 0.16, 2.75), (2.6, 0.16, 2.75), (2.6, 0.16, 3.55), (-2.6, 0.16, 3.55), sign_mat('DELI  GROCERY  ATM  24 HRS', fg, bg, 1.3, w=1024, h=160), uv=((1, 0), (0, 0), (0, 1), (1, 1)), name='fasciasign')
    for x in (-2.6, 0.9, 1.05, 2.6): PC.box((x - 0.04, 0.0, 0.85), (x + 0.04, 0.12, 2.75), frame, name='mullion')
    # behind the glass: the sill with the cat and the plants, the shop's shelves glowing further in
    room = PC.mat('shopwall', color=(0.62, 0.56, 0.44), rough=0.8)
    PC.box((-2.6, -3.2, 0.15), (2.6, -3.1, 3.6), room, name='shopback'); PC.box((-2.6, -3.2, 0.1), (2.6, 0.0, 0.15), PC.mat('shopfloor', color=(0.4, 0.38, 0.34), rough=0.5), name='shopfloor')
    PC.box((-2.6, -3.2, 2.75), (2.6, 0.0, 2.8), PC.mat('shopceil', color=(0.7, 0.68, 0.62), rough=0.9), name='shopceil')
    for x in (-2.65, 2.6): PC.box((x, -3.2, 0.15), (x + 0.05, 0.0, 2.8), room, name='shopside')
    PC.box((-2.56, -0.5, 0.82), (0.86, 0.0, 0.86), PC.mat('sill', tex=wood_panel(seed=19, base=(0.45, 0.32, 0.2)), rough=0.5), name='sill')
    goods_shelf(-2.5, 0.8, -2.2, 0.15, 2.4, levels=5, depth=0.4, seed=k.get('seed') or 4, face=1)
    goods_shelf(-2.5, 0.8, -1.0, 0.15, 1.5, levels=3, depth=0.35, seed=9, face=1)
    for yy in (-2.2, -0.9): PC.quad((-1.9, yy - 0.12, 2.74), (0.3, yy - 0.12, 2.74), (0.3, yy + 0.12, 2.74), (-1.9, yy + 0.12, 2.74), PC.mat('shoptube', emit=(1.0, 0.95, 0.85), emit_k=1.5), name='tube')
    PC.area((-0.8, -1.2, 2.7), (-0.8, -0.6, 0.5), 45, (1.0, 0.88, 0.7), 2.2, size_y=1.5)           # 2026-12-19: dimmer (at 260 the shop blew out white)
    PC.area((-0.8, -0.3, 2.3), (-0.8, 2.6, 0.0), 90, (1.0, 0.86, 0.62), 2.6, size_y=0.6)                                       # the window's light out on the sidewalk
    catc = vary(k, 'cat', ['orange', 'grey', 'black', 'cream'], step=1); cx_ = -0.75
    parts = PC.bodega_cat((cx_, -0.2, 0.86), heading=math.radians(-62), col={'orange': (0.78, 0.45, 0.18), 'grey': (0.42, 0.42, 0.44), 'black': (0.07, 0.065, 0.06), 'cream': (0.86, 0.78, 0.62)}[catc])
    tail = [o for o in parts if o.name.startswith('tail')]; head = [o for o in parts if o.name.startswith('cathead')]
    for o in parts: o.scale = tuple(v * 1.5 for v in o.scale)
    for ex in (-1, 1):                                                           # its eyes catch the light
        e = PC.cylinder((0, 0, 0), 0.011, 0.004, PC.mat('cateye', emit=(0.75, 1.0, 0.35), emit_k=3.0), n=10, name='cateye'); e.rotation_euler = (math.pi / 2, 0, math.radians(-62))
        hp_ = head[0].location; e.location = (hp_.x + 0.062 * math.sin(math.radians(62)) + ex * 0.028 * math.cos(math.radians(62)), hp_.y + 0.062 * math.cos(math.radians(62)) - ex * 0.028 * math.sin(math.radians(62)) * -1, hp_.z + 0.012)
        e.parent = head[0]; e.matrix_parent_inverse = head[0].matrix_world.inverted()
    pot = PC.mat('pot', color=(0.6, 0.3, 0.18), rough=0.8); leaf = PC.mat('leaves', tex=TX.leaves(3)[..., :3], rough=0.9)
    for px in (-2.2, 0.45):
        PC.cylinder((px, -0.25, 0.86), 0.09, 0.16, pot, n=12, r2=0.12, name='pot')
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.24, location=(px, -0.25, 1.22)); c_ = bpy.context.active_object; c_.scale = (1, 0.8, 1.2); c_.data.materials.append(leaf); c_.select_set(False)
    neon = PC.mat('openneon', emit=(1.0, 0.12, 0.2), emit_k=9.0); neon2 = PC.mat('openneon2', emit=(0.2, 0.5, 1.0), emit_k=9.0)
    PC.box((-0.5, -0.04, 2.25), (0.5, -0.02, 2.29), neon2, name='neonframe'); PC.box((-0.5, -0.04, 1.93), (0.5, -0.02, 1.97), neon2, name='neonframe')
    for x in (-0.5, 0.46): PC.box((x, -0.04, 1.93), (x + 0.04, -0.02, 2.29), neon2, name='neonframe')
    PC.quad((-0.42, -0.03, 1.99), (0.42, -0.03, 1.99), (0.42, -0.03, 2.23), (-0.42, -0.03, 2.23), PC.mat('opentxt', tex=PC.sign_tex('OPEN', (255, 60, 80), (10, 6, 8), 256, 80), rough=0.5, emit_k=5.0), uv=((1, 0), (0, 0), (0, 1), (1, 1)), name='open')
    PC.quad((-2.4, -0.03, 1.9), (-1.5, -0.03, 1.9), (-1.5, -0.03, 2.3), (-2.4, -0.03, 2.3), sign_mat('LOTTO', (250, 240, 60), (20, 90, 50), 1.2, w=256, h=128), uv=((1, 0), (0, 0), (0, 1), (1, 1)), name='lotto')
    wg = bpy.data.materials.new('winglass'); wg.use_nodes = True; wgb = wg.node_tree.nodes['Principled BSDF']; wgb.inputs['Roughness'].default_value = 0.03; wgb.inputs['Alpha'].default_value = 0.1
    PC.box((-2.56, 0.05, 0.85), (0.86, 0.06, 2.75), wg, name='winglass')
    PC.quad((1.1, 0.06, 0.15), (2.56, 0.06, 0.15), (2.56, 0.06, 2.75), (1.1, 0.06, 2.75), PC.mat('shopdoor', color=(0.1, 0.09, 0.08), rough=0.2, emit=(1.0, 0.85, 0.6), emit_k=0.8), name='door')
    PC.cylinder_between(V(1.25, 0.1, 0.9), V(1.25, 0.1, 1.5), 0.02, PC.mat('chrome', color=(0.8, 0.8, 0.8), metal=1.0, rough=0.15), n=8)
    PC.box((-4.6, 0.1, 0.15), (-3.0, 1.0, 1.9), PC.mat('icebox', color=(0.86, 0.87, 0.9), rough=0.35, metal=0.3), name='icebox')                 # the ice chest by the door, our own
    PC.quad((-4.5, 1.01, 1.2), (-3.1, 1.01, 1.2), (-3.1, 1.01, 1.75), (-4.5, 1.01, 1.75), sign_mat('ICE', (40, 90, 200), (235, 240, 248), 0.5, w=256, h=100), uv=((1, 0), (0, 0), (0, 1), (1, 1)), name='icesign')
    for i in range(3): PC.box((3.0, 0.15, 0.15 + i * 0.34), (3.4, 0.55, 0.47 + i * 0.34), PC.mat(('crate', i), tex=_crate_tex([(30, 70, 160), (190, 40, 40), (40, 40, 44)][i]), rough=0.5), name='crate')
    lamp_post(4.6, 3.9, 0.15, arm=(0, -1), power=500)
    walker_ = extra(dict(age=31, male=vary(k, 'passer', [1, 0]), skin='tan', hair='short', hairc=(30, 22, 16), weight=0.5), 'passer', (0, 0, 0), top='hoodie', topc=wear(k, 'passer', (40, 60, 100)), sleeve='long'); S.hero(walker_)
    if wet:
        rain = spray((0, 0, 0), (0, 0, -1), n=1, seed=1)                       # (unused: keeps the material)
        m = PC.mat('rain', color=(0.75, 0.8, 0.9), rough=0.1, emit=(0.6, 0.7, 0.9), emit_k=0.5); rs = random.Random(12); drops = []
        base = PC.cylinder((0, 0, 0), 0.004, 0.32, m, n=4, name='raindrop'); me = base.data; bpy.data.objects.remove(base)
        for i in range(380):
            o = bpy.data.objects.new('raindrop', me); bpy.context.scene.collection.objects.link(o); o.rotation_euler = (0, 0.1, 0)
            drops.append((o, rs.uniform(-4.5, 4.5), rs.uniform(0.4, 5.5), rs.uniform(0, 4.0)))
        S.on(lambda t: [setattr(o, 'location', (x - 0.3 * ((ph + t * 9.0) % 4.0) / 4.0, y, 4.0 - ((ph + t * 9.0) % 4.0))) for o, x, y, ph in drops])
    def act_(t):
        for o in tail: o.rotation_euler = (0, 0, math.radians(-62) + 0.3 * math.sin(t * 3.2))
        for o in head: o.rotation_euler = (0, 0, math.radians(-62) + 0.45 * seg(t, 0.9, 1.5) - 0.2 * seg(t, 2.1, 2.6))      # it follows whoever passes
        A.walker(walker_, (-5.5, 2.35, 0.15), (5.5, 2.5, 0.15), t, 'walk_normal', off=2.6)
    S.on(act_)
    cam = camera_rig(lens=40, fstop=2.8)
    cams_of(S, k, cam, {'front': (V(-0.2, 6.2, 1.35), V(-0.25, 5.8, 1.35), V(-0.4, 0.0, 1.75), V(-0.4, 0.0, 1.73), 30),          # from across the sidewalk: the whole shop front, the sign, the sidewalk
                        'near': (V(-0.3, 3.4, 1.3), V(-0.35, 3.1, 1.3), V(-0.75, -0.2, 1.3), V(-0.75, -0.2, 1.28), 38),       # a step closer: the cat in the window (right up at the glass it blew out)
                        'side': (V(-3.3, 2.9, 1.35), V(-3.0, 2.8, 1.35), V(0.1, 0.0, 1.5), V(0.1, 0.0, 1.5), 28)},             # along the sidewalk
            focus=V(-0.75, -0.1, 1.1))
    S.caption = 'the bodega cat on Knickerbocker'
    return S


@moment('stoop', 'a stoop on Macon St, Bed-Stuy', 'golden')
def stoop(k):
    """A summer evening on a Bed-Stuy stoop: two neighbours on the steps, an iced coffee, a story being told with the
    hands; a kid bouncing a ball on the sidewalk; brownstones in the low sun, the tree's leaves moving."""
    hour = vary(k, 'time', ['golden', 'day', 'dusk'])
    night = hour == 'dusk'
    sc = PC.setup(k.get('samples', 24)); sky(hour, 1.0, sun_el={'golden': 13, 'day': 46, 'dusk': -2.5}[hour], sun_az=28); sc.view_settings.exposure = {'golden': 0.3, 'day': -0.1, 'dusk': 1.2}[hour]
    S = Shot(dur=k.get('dur', 2.8))
    block(0.0, -32, 32, ['brownstone'], seed=k.get('row') or 16, face=1, night=night, lit=0.45 if night else 0.12, hmin=12, hmax=13.5, depth=12)
    PC.box((-32, 0.0, 0.0), (32, 5.0, 0.15), PC.mat('swalk2', tex=TX.sidewalk(6)[..., :3], rough=0.85), uv_scale=12.0, name='walk')
    ground(-32, 32, 5.0, 16, 'asphalt', 8, z=0.0, uvs=8.0, wet=False)
    stone = PC.mat('stoopstone', tex=PC.grime(np.ones((64, 64, 3), np.float32) * np.array((0.42, 0.27, 0.2)), 4, 0.35), rough=0.85)
    iron = PC.mat('iron', color=(0.04, 0.04, 0.045), rough=0.5, metal=0.6)
    def stoop_at(x, n=8, w=1.7, door=(0.2, 0.12, 0.08)):
        for st in range(n):                                                     # step st: top at 0.35 + 0.2 st, its front edge at y = 2.7 - 0.3 st
            PC.box((x - w / 2, 0.0, 0.15), (x + w / 2, 2.7 - 0.3 * st, 0.35 + 0.2 * st), stone, name='step')
        for sx in (-1, 1):                                                      # cheek walls, the newel posts and the iron rail
            PC.box((x + sx * w / 2 - (0.24 if sx < 0 else 0), 0.0, 0.15), (x + sx * w / 2 + (0.24 if sx > 0 else 0), 2.9, 0.75), stone, name='cheek')
            PC.box((x + sx * (w / 2 + 0.12) - 0.16, 2.6, 0.15), (x + sx * (w / 2 + 0.12) + 0.16, 2.92, 1.15), stone, name='newel')
            PC.cylinder_between(V(x + sx * (w / 2 + 0.12), 2.7, 1.5), V(x + sx * (w / 2 + 0.12), 0.3, 0.35 + 0.2 * n + 0.85), 0.025, iron, n=6)
            for st in range(0, n, 2): PC.cylinder((x + sx * (w / 2 + 0.12), 2.6 - 0.3 * st, 0.75), 0.012, 0.75 + 0.2 * st - 0.2, iron, n=5, name='baluster')
        top = 0.35 + 0.2 * (n - 1)
        PC.box((x - 0.62, 0.0, top), (x + 0.62, 0.12, top + 2.5), PC.mat(('sdoor', door), color=door, rough=0.4), name='door')       # in front of the building's ground-floor quad
        PC.box((x - 0.75, -0.02, top), (x + 0.75, 0.09, top + 2.7), stone, name='doorframe') if False else None
        PC.quad((x - 0.42, 0.13, top + 1.3), (x + 0.42, 0.13, top + 1.3), (x + 0.42, 0.13, top + 2.2), (x - 0.42, 0.13, top + 2.2), PC.mat(('doorglass', night), color=(0.05, 0.05, 0.06), rough=0.1, emit=(1.0, 0.8, 0.5), emit_k=2.5 if night else 0.3), name='doorglass')
        return top
    stoop_at(0.0); stoop_at(-7.6, door=(0.35, 0.08, 0.06)); stoop_at(7.6, door=(0.08, 0.16, 0.12))
    for x in (-4.4, 3.4, 11.5, -12.5):                                          # areaway fences, bins, the street trees
        PC.cylinder_between(V(x - 1.3, 2.9, 1.0), V(x + 1.3, 2.9, 1.0), 0.02, iron, n=6)
        for xx in np.arange(x - 1.3, x + 1.31, 0.2): PC.cylinder((xx, 2.9, 0.15), 0.01, 0.9, iron, n=4, name='picket')
        PC.cylinder((x + 0.6, 2.2, 0.15), 0.26, 0.8, PC.mat('bin', color=(0.3, 0.32, 0.34), rough=0.4, metal=0.7), n=14, name='bin')
    for x in (-5.5, 4.6):
        PC.cylinder((x, 4.3, 0.15), 0.13, 3.4, PC.mat('trunk', color=(0.2, 0.15, 0.1), rough=0.9), n=8, name='trunk')
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=2.3, location=(x, 4.3, 5.2)); c_ = bpy.context.active_object
        c_.scale = (1.0, 1.0, 0.8); c_.data.materials.append(PC.mat('leaves', tex=TX.leaves(3)[..., :3], rough=0.9)); c_.select_set(False)
    if night:
        lamp_post(2.6, 4.6, 0.15, arm=(0, -1), power=700); PC.area((0, 0.4, 3.6), (0, 1.6, 0.8), 120, (1.0, 0.8, 0.55), 1.2)    # the light over the door
    # two on the steps (step 2 and step 4), the kid on the sidewalk
    yz = lambda st: (2.7 - 0.3 * st - 0.16, 0.35 + 0.2 * st)
    y2, z2 = yz(2); y4, z4 = yz(4)
    a_ = seated(dict(age=36, male=0, skin='brown', hair='bun', hairc=(16, 14, 12), weight=0.52), 'st1', (-0.38, y2, z2 - 0.4), math.radians(-14), seat=0.4, top='tee', topc=wear(k, 'st1', (230, 170, 60)))
    b_ = seated(dict(age=63, skin='dark', hair='short', hairc=(150, 146, 140), weight=0.62, beard=True), 'st2', (0.36, y4, z4 - 0.4), math.radians(16), seat=0.4, top='shirt', topc=wear(k, 'st2', (200, 190, 160)))
    aR = A.Hand(a_, 'R', grip='cup'); aL = A.Hand(a_, 'L', grip='relax'); bR = A.Hand(b_, 'R', grip='relax'); bL = A.Hand(b_, 'L', grip='relax')
    cup = PC.cylinder((0, 0, -0.06), 0.034, 0.13, PC.mat('icedcup', color=(0.55, 0.36, 0.2), rough=0.15), r2=0.043, name='icedcup')
    straw = PC.cylinder((0.01, 0, 0.05), 0.004, 0.1, PC.mat('straw', color=(0.85, 0.15, 0.15), rough=0.4), n=5, name='straw'); straw.parent = cup
    S.hero(a_); S.hero(b_)
    kids = vary(k, 'people', [3, 2, 3]) == 3
    if kids:
        kid = extra(dict(age=11, skin='brown', hair='short', hairc=(14, 12, 10), weight=0.42), 'ballkid', (2.25, 3.55, 0.15), heading=math.radians(70), top='tee', topc=wear(k, 'ballkid', (40, 120, 200)))
        kid.rig.scale = (0.76,) * 3; kR = A.Hand(kid, 'R', grip='flat'); S.hero(kid)
        ball = PC.cylinder((0, 0, 0), 0.01, 0.01, None, n=4, name='ballroot'); bpy.data.objects.remove(ball)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.115, location=(0, 0, 0)); ball = bpy.context.active_object
        ball.data.materials.append(PC.mat('ball', color=(0.8, 0.32, 0.1), rough=0.6)); ball.select_set(False)
        for p_ in ball.data.polygons: p_.use_smooth = True
    def act_(t):
        for hh, sd_ in ((a_, 121), (b_, 122)): pass
        ba = a_.rig.matrix_world; fa = ba.to_3x3() @ V(0, 1, 0); sa = ba.to_3x3() @ V(1, 0, 0); pa = ba.translation
        bb = b_.rig.matrix_world; fb = bb.to_3x3() @ V(0, 1, 0); sb = bb.to_3x3() @ V(1, 0, 0); pb_ = bb.translation
        A.live(a_, t, seed=121, blinks=(0.8, 2.3), look=(0.4, 0.0)); A.live(b_, t, seed=122, blinks=(1.5,), look=(-0.35, -0.1))
        ka = a_.mesh.data.shape_keys.key_blocks; kb_ = b_.mesh.data.shape_keys.key_blocks
        ka['smile'].value = 0.3 + 0.4 * seg(t, 1.2, 1.8); ka['open'].value = 0.25 * seg(t, 1.4, 1.8)
        kb_['open'].value = 0.14 + 0.14 * math.sin(t * 15) ** 2; kb_['browup'].value = 0.3
        za = pa.z + 0.4; zb = pb_.z + 0.4                                        # their seats' height
        aR.set(V(pa.x, pa.y, za) + fa * 0.42 + sa * 0.1 + V(0, 0, 0.16 + 0.05 * seg(t, 0.6, 1.2)), fa, -sa); aL.set(V(pa.x, pa.y, za) + fa * 0.36 - sa * 0.14 + V(0, 0, 0.14), fa, V(0, 0, -1))
        g = 0.5 + 0.5 * math.sin(t * 4.2)                                        # he tells it with his hands
        bR.set(V(pb_.x, pb_.y, zb) + fb * 0.4 + sb * 0.2 + V(0, 0, 0.3 + 0.12 * g), (fb + V(0, 0, 0.5)).normalized(), (-sb + V(0, 0, -0.4)).normalized())
        bL.set(V(pb_.x, pb_.y, zb) + fb * 0.36 - sb * 0.16 + V(0, 0, 0.14), fb, V(0, 0, -1))
        bpy.context.view_layer.update(); aR.hold(cup)
        if kids:
            ph = (t * 1.7) % 1.0; hgt = 4 * ph * (1 - ph)                         # the ball: down, up into the hand
            bx = V(2.0, 3.7, 0.15 + 0.115 + 0.62 * hgt); ball.location = bx
            kR.set(V(2.0, 3.7, 0.15 + 0.82 + 0.06 * hgt), V(-1, 0.3, 0).normalized(), V(0, 0, -1))
            A.live(kid, t, seed=123, blinks=(1.0,), look=(0.0, -0.3))
    S.on(act_)
    cam = camera_rig(lens=30, fstop=4.5)
    cams_of(S, k, cam, {'walk': (V(-3.6, 7.2, 1.6), V(-3.35, 6.95, 1.6), V(0.0, 1.6, 1.5), V(0.0, 1.6, 1.5), 30),              # from across the sidewalk at an angle: the steps, the row running off
                        'front': (V(0.9, 6.6, 1.05), V(0.8, 6.2, 1.05), V(0.1, 1.2, 1.6), V(0.1, 1.2, 1.62), 35),              # square on from the kerb, looking up the stoop to the door
                        'close': (V(-1.9, 3.7, 1.45), V(-1.75, 3.55, 1.45), V(0.15, 1.6, 1.38), V(0.15, 1.6, 1.38), 42)},      # the two of them
            focus=V(0.0, 1.8, 1.3))
    S.caption = 'a stoop on Macon St'
    return S


@moment('halal', 'a halal cart on 6th Av, Midtown', 'night')
def halal(k):
    """Midnight on 6th Av: the cart's lights the brightest thing on the block, the griddle steaming, the cook working
    the chicken with his spatula, two people waiting in its glow, cabs going by behind."""
    wet = vary(k, 'weather', ['dry', 'rain']) == 'rain'
    sc = PC.setup(k.get('samples', 24)); sky('night', 1.0); sc.view_settings.exposure = 0.0
    S = Shot(dur=k.get('dur', 2.8))
    street(11, -11, wet=wet, walk=4.5)
    block(11, -60, 60, ['office', 'prewar2', 'darkbrick'], seed=27, face=-1, night=True, lit=0.55, hmin=40, hmax=80, depth=20,
          shops=[None, ('DELI', (255, 255, 255), (180, 30, 30)), None, ('PHARMACY 24 HRS', (255, 255, 255), (30, 90, 170)), ('NEWS  CANDY  LOTTO', (255, 230, 60), (30, 30, 30)), None, ('PIZZA', (255, 230, 60), (150, 30, 30))])
    block(-11, -60, 60, ['office', 'prewar2'], seed=28, face=1, night=True, lit=0.5, hmin=40, hmax=70, depth=20)
    steel = PC.mat('cartsteel', color=(0.78, 0.78, 0.8), rough=0.22, metal=0.9)
    cy0, cy1 = -8.1, -7.0                                                       # the cart: its serving side faces the buildings (-y), the cook behind it at the kerb
    PC.box((-1.2, cy0, 0.45), (1.2, cy1, 1.0), steel, name='cartbody')
    PC.box((-1.25, cy0 - 0.28, 0.98), (1.25, cy0, 1.02), steel, name='shelf')
    for sx in (-0.85, 0.85):
        w_ = PC.cylinder((0, 0, 0), 0.24, 0.1, PC.mat('cwheel', color=(0.05, 0.05, 0.05)), n=14, name='cartwheel'); w_.rotation_euler = (math.pi / 2, 0, 0); w_.location = (sx, cy0 + 0.02, 0.39)
    canopy = vary(k, 'canopy', ['yellow', 'red', 'green', 'blue'], step=3)
    c1 = {'yellow': (0.95, 0.75, 0.1), 'red': (0.8, 0.14, 0.1), 'green': (0.1, 0.5, 0.25), 'blue': (0.12, 0.3, 0.7)}[canopy]
    stripes = np.zeros((64, 64, 3), np.float32)
    for x in range(64): stripes[:, x] = c1 if (x // 8) % 2 else (0.95, 0.94, 0.9)
    for sx in (-1.15, 1.15):
        for sy in (cy0 + 0.05, cy1 - 0.05): PC.cylinder((sx, sy, 1.0), 0.02, 1.15, steel, n=6, name='canopypost')
    PC.box((-1.35, cy0 - 0.45, 2.15), (1.35, cy1 + 0.1, 2.22), PC.mat(('canopy', canopy), tex=stripes, rough=0.8), uv_scale=1.0, name='canopy')
    fg = (255, 255, 255) if canopy != 'yellow' else (30, 30, 30); bg = tuple(int(v * 255) for v in c1)
    PC.quad((-1.35, cy0 - 0.46, 1.86), (1.35, cy0 - 0.46, 1.86), (1.35, cy0 - 0.46, 2.15), (-1.35, cy0 - 0.46, 2.15), sign_mat('HALAL FOOD   GYRO   CHICKEN   FALAFEL', fg, bg, 1.6, w=1024, h=110), name='cartsign')
    for kk, txt in enumerate(('CHICKEN OVER RICE  8', 'LAMB GYRO  7', 'FALAFEL  6', 'HOT DOG  3')):                              # the menu down the cart's front
        PC.quad((-1.1 + kk * 0.56, cy0 - 0.005, 0.52), (-0.6 + kk * 0.56, cy0 - 0.005, 0.52), (-0.6 + kk * 0.56, cy0 - 0.005, 0.94), (-1.1 + kk * 0.56, cy0 - 0.005, 0.94),
                PC.mat(('menuc', kk), tex=PC.sign_tex(txt, (250, 240, 200), [(150, 40, 30), (30, 80, 50), (160, 110, 20), (40, 50, 110)][kk], 160, 128), rough=0.5, emit_k=0.9), name='menucard')
    PC.quad((-1.25, cy0 - 0.3, 2.14), (1.25, cy0 - 0.3, 2.14), (1.25, cy0 + 0.9, 2.14), (-1.25, cy0 + 0.9, 2.14), PC.mat('cartled', emit=(1.0, 0.97, 0.9), emit_k=7.0), name='cartled')
    PC.area((0, cy0 - 0.1, 2.1), (0, cy0 - 0.5, 0.9), 240, (1.0, 0.96, 0.88), 2.2, size_y=1.0)                                  # the cart's light on the line
    PC.area((0, cy1 - 0.3, 2.1), (0, cy1 + 0.1, 1.2), 90, (1.0, 0.96, 0.88), 1.6, size_y=0.6)                                   # and on the cook
    PC.box((-0.9, cy0 + 0.15, 1.0), (0.2, cy1 - 0.15, 1.03), PC.mat('griddle', color=(0.06, 0.06, 0.065), rough=0.35, metal=0.6), name='griddle')
    rs = random.Random(8)
    for i in range(26):                                                         # chicken and onions on the flat-top
        x, y = rs.uniform(-0.8, 0.1), rs.uniform(cy0 + 0.25, cy1 - 0.25)
        PC.box((x - 0.03, y - 0.025, 1.03), (x + 0.03, y + 0.025, 1.05 + rs.uniform(0, 0.02)), PC.mat(('meat', i % 3), color=[(0.75, 0.5, 0.22), (0.6, 0.34, 0.14), (0.9, 0.82, 0.6)][i % 3], rough=0.6), name='meat')
    for i, c_ in enumerate(((0.9, 0.9, 0.88), (0.8, 0.12, 0.08), (0.9, 0.9, 0.88), (0.3, 0.6, 0.2))):                            # white sauce, hot sauce
        PC.cylinder((0.45 + i * 0.13, cy0 - 0.14, 1.02), 0.03, 0.17, PC.mat(('sauce', i), color=c_, rough=0.4), n=10, r2=0.022, name='sauce')
    for i in range(5): PC.cylinder((0.75, cy0 + 0.35, 1.0 + i * 0.012), 0.11, 0.01, PC.mat('foil', color=(0.85, 0.85, 0.86), metal=1.0, rough=0.3), n=16, name='foilstack')
    st, stf = steam_anim((-0.35, (cy0 + cy1) / 2, 1.06), n=4, seed=6, k=0.3, w=0.5, hgt=0.75); S.on(stf)
    cook = extra(dict(age=44, skin='olive', hair='short', hairc=(20, 18, 16), weight=0.62, beard=True), 'cook', (-0.3, cy1 + 0.38, 0.15), heading=math.pi, top='hoodie', topc=wear(k, 'cook', (36, 38, 44)), sleeve='long', cap_=wear(k, 'cookcap', (20, 22, 28), CAPS))
    cR = A.Hand(cook, 'R', grip='rod'); cL = A.Hand(cook, 'L', grip='flat')
    spat = PC.box((-0.045, 0.0, -0.004), (0.045, 0.3, 0.004), PC.mat('spatula', color=(0.8, 0.8, 0.82), metal=1.0, rough=0.25), name='spatula')
    line = [extra(dict(age=29, male=0, skin='tan', hair='pony', hairc=(60, 40, 24), weight=0.45), 'ln1', (0.25, cy0 - 0.95, 0.15), heading=math.radians(6), top='hoodie', topc=wear(k, 'ln1', (120, 30, 40)), sleeve='long'),
            extra(dict(age=35, skin='dark', hair='short', hairc=(14, 12, 10), weight=0.58), 'ln2', (1.05, cy0 - 1.25, 0.15), heading=math.radians(28), top='shirt', topc=wear(k, 'ln2', (110, 140, 170)))]
    n_line = vary(k, 'people', [2, 1])
    if n_line == 1: bpy.data.objects.remove(line[1].mesh) if False else None
    for hh in line: relax(hh, 0.8)
    for hh in [cook] + line: S.hero(hh)
    if n_line == 1: line[1].rig.location = (40, -40, 0.15)                      # (out of sight: a short line tonight)
    taxi = cab((0, 0, 0), heading=-math.pi / 2); taxi2 = cab((0, 0, 0), heading=math.pi / 2)
    S.on(lambda t: (setattr(taxi, 'location', (-16 + 10.0 * t, -2.6, 0.0)), setattr(taxi2, 'location', (22 - 8.0 * t, 3.2, 0.0))))
    def act_(t):
        s_ = math.sin(t * 5.5)
        cR.set(V(-0.45 + 0.16 * s_, cy1 - 0.18, 1.2), V(0, -1, -0.55).normalized(), V(0, -0.5, -1).normalized()); cL.set(V(0.25, cy1 - 0.05, 1.06), V(0, -1, 0), V(0, 0, -1))
        bpy.context.view_layer.update(); cR.hold(spat)
        A.live(cook, t, seed=131, blinks=(1.2,), look=(0.0, -0.4)); A.add(cook, 'spine05', dx=0.12)
        A.live(line[0], t, seed=132, blinks=(0.6, 2.4), look=(-0.1, -0.05)); A.live(line[1], t, seed=133, blinks=(1.7,), look=(0.3 * seg(t, 0.6, 1.4), 0.0))
        line[0].mesh.data.shape_keys.key_blocks['smile'].value = 0.3 * seg(t, 1.0, 1.8)
    S.on(act_)
    cam = camera_rig(lens=30, fstop=4.0)
    cams_of(S, k, cam, {'line': (V(2.3, -10.4, 1.5), V(2.05, -10.1, 1.5), V(-0.1, -7.5, 1.4), V(-0.1, -7.5, 1.42), 28),          # from the back of the line: the cart lit, the avenue behind it
                        'corner': (V(-3.6, -9.6, 1.25), V(-3.3, -9.45, 1.25), V(0.2, -7.6, 1.5), V(0.2, -7.6, 1.5), 32),        # from the corner, three-quarters on
                        'low': (V(0.3, -10.7, 0.75), V(0.3, -10.35, 0.78), V(0.0, -7.5, 1.6), V(0.0, -7.5, 1.65), 26)},         # low on the sidewalk: the cart against the towers
            focus=V(0.0, -7.8, 1.3))
    S.caption = 'chicken over rice on 6th Av'
    return S


# ------------------------------------------------------------------------------------------------ the story episode
@moment('fitted', 'a barbershop on Lenox Av, Harlem', 'day')
def fitted(k):
    """EPISODE: "The fitted stays on." Marcus sits down in Dee's chair for a shape-up and will not take his fitted off.
    The guy on the bench has seen this before. Dee lines him up round the cap. Beats (each its own camera, subtitles):
      1 wide     DEE: Aight Marcus, what we doing today?
      2 marcus   MARCUS: Just a lil shape up.
      3 dee      DEE: Bro. Take the fitted off.
      4 marcus   MARCUS: Nah. The fitted stays on.
      5 bench    (lowering the paper) He wore it to his own graduation.
      6 dee      DEE: ...Say less.
      7 wide     (Dee lines him up round the cap; Marcus checks the mirror, nods)  MARCUS: Clean."""
    sc = PC.setup(k.get('samples', 24)); PC.world((0.5, 0.48, 0.45), 0.35); sc.view_settings.exposure = -0.2
    S = Shot(dur=2.4)
    PC.box((-4, -4, -0.05), (4, 4, 0.0), PC.mat('bfloor', tex=tiles((0.9, 0.9, 0.88), (0.08, 0.08, 0.09), cells=8, seed=2, dirt=0.25), rough=0.35), uv_scale=6.0, name='bfloor')
    PC.box((-4, -4.1, 0), (4, -4.0, 3.0), PC.mat('bwall', tex=wood_panel(seed=9, base=(0.45, 0.3, 0.2)), rough=0.5), uv_scale=3.0, name='bwall')
    PC.box((-4.1, -4, 0), (-4.0, 4, 3.0), PC.mat('bwall2', color=(0.75, 0.72, 0.62), rough=0.8), name='bwall2')
    PC.box((-4, -4, 3.0), (4, 4, 3.1), PC.mat('bceil', color=(0.85, 0.84, 0.8), rough=0.9), name='bceil')
    mir = bpy.data.materials.new('mirror'); mir.use_nodes = True; mb = mir.node_tree.nodes['Principled BSDF']; mb.inputs['Metallic'].default_value = 1.0; mb.inputs['Roughness'].default_value = 0.02; mb.inputs['Base Color'].default_value = (0.9, 0.9, 0.9, 1)
    PC.box((-3.0, -3.98, 1.0), (3.0, -3.95, 2.3), mir, name='mirror')
    PC.box((-3.0, -3.95, 0.85), (3.0, -3.55, 0.95), PC.mat('bcounter', color=(0.15, 0.15, 0.16), rough=0.3), name='bcounter')
    for i, x in enumerate(np.arange(-2.6, 2.7, 0.35)):                        # clippers, bottles, combs in the jar
        PC.cylinder((x, -3.75, 0.95), 0.035, 0.18 + 0.05 * (i % 3), PC.mat(('bot', i % 4), color=[(0.1, 0.4, 0.7), (0.8, 0.8, 0.82), (0.7, 0.2, 0.1), (0.1, 0.6, 0.3)][i % 4], rough=0.2), n=10, name='bottle')
    for kk, (txt, fg, bg) in enumerate((('CUTS  15', (250, 250, 240), (30, 30, 30)), ('SHAPE UP  10', (250, 250, 240), (30, 30, 30)), ('KIDS  12', (250, 220, 60), (30, 30, 30)))):
        PC.quad((-3.99, -2.5 + kk * 1.1, 2.4), (-3.99, -1.6 + kk * 1.1, 2.4), (-3.99, -1.6 + kk * 1.1, 2.7), (-3.99, -2.5 + kk * 1.1, 2.7), sign_mat(txt, fg, bg, 0.4), uv=((1, 0), (0, 0), (0, 1), (1, 1)), name='price')
    chairm = PC.mat('bchair', color=(0.55, 0.06, 0.05), rough=0.35); chrome = PC.mat('chrome', color=(0.8, 0.8, 0.8), metal=1.0, rough=0.15)
    PC.cylinder((0, -2.2, 0), 0.3, 0.05, chrome, n=24, name='cbase'); PC.cylinder((0, -2.2, 0.05), 0.06, 0.4, chrome, n=12, name='cpost')
    PC.box((-0.32, -2.45, 0.42), (0.32, -1.95, 0.56), chairm, name='cseat'); PC.box((-0.32, -2.5, 0.56), (0.32, -2.4, 1.3), chairm, name='cback')
    for sx in (-1, 1): PC.box((sx * 0.32 - 0.04, -2.45, 0.68), (sx * 0.32 + 0.04, -2.0, 0.74), chrome, name='carm')
    PC.box((-0.2, -1.95, 0.12), (0.2, -1.7, 0.16), chrome, name='footrest')
    for x in (-3.2, -2.2):
        PC.box((x - 0.3, 2.4, 0.0), (x + 0.3, 3.0, 0.45), PC.mat('bench', color=(0.2, 0.15, 0.1), rough=0.6), name='wbench')
    PC.area((0, 1.5, 2.9), (0, -2.2, 1.2), 260, (1.0, 0.95, 0.88), 2.0, size_y=1.0)
    PC.area((3.8, 0.0, 1.8), (0, -2.2, 1.3), 340, (1.0, 0.82, 0.62), 1.5)        # the window's afternoon sun
    for yy in (-2.5, 0.5):
        PC.quad((-1.0, yy - 0.15, 3.08), (1.0, yy - 0.15, 3.08), (1.0, yy + 0.15, 3.08), (-1.0, yy + 0.15, 3.08), PC.mat('bfl', emit=(1, 1, 1), emit_k=4.0), name='fl')
    marcus = seated(dict(age=24, skin='dark', hair='short', hairc=(12, 10, 10), weight=0.5, beard=True, eyec=(40, 28, 20)), 'marcus', (0, -2.15, 0.0), 0.0, seat=0.5, top='hoodie', topc=(40, 44, 52), sleeve='long', cap_=None)
    PC.cap(marcus, (24, 30, 60))
    relax(marcus, 0.5)
    dee = extra(dict(age=41, skin='brown', hair='fade', hairc=(14, 12, 10), weight=0.62, beard=True), 'dee', (-0.55, -2.65, 0), heading=facing((-0.55, -2.65, 0), (0, -2.15, 0)), top='tee', topc=(236, 236, 230))
    clip_ = PC.box((-0.02, -0.06, -0.015), (0.02, 0.06, 0.015), PC.mat('clipper', color=(0.06, 0.06, 0.07), rough=0.3), name='clipper')
    dR = A.Hand(dee, 'R', grip='phone'); dL = A.Hand(dee, 'L', grip='flat')
    bench = seated(dict(age=63, skin='tan', hair='short', hairc=(190, 186, 180), weight=0.6), 'benchguy', (-2.7, 2.6, 0.0), math.pi + 0.3, seat=0.45, top='shirt', topc=(120, 90, 60))
    pR = A.Hand(bench, 'R', grip='pinch'); pL = A.Hand(bench, 'L', grip='pinch')
    paper = PC.quad((-0.3, 0, -0.2), (0.3, 0, -0.2), (0.3, 0, 0.2), (-0.3, 0, 0.2), PC.mat('paper2', tex=TX.newspaper(5)[..., :3], rough=0.85), uv=((1, 0), (0, 0), (0, 1), (1, 1)), name='paper')
    for hh in (marcus, dee, bench): S.hero(hh)
    B = [('wide', 2.4, 'Aight Marcus, what we doing today?'), ('marcus', 2.0, 'Just a lil shape up.'), ('dee', 2.0, 'Bro. Take the fitted off.'),
         ('marcus', 2.2, 'Nah. The fitted stays on.'), ('bench', 2.6, 'He wore it to his own graduation.'), ('dee', 1.8, '...Say less.'), ('wide2', 2.6, 'Clean.')]
    S.beats = []; t0 = 0.0
    for cam_, d_, sub in B: S.beats.append(dict(cam=cam_, t0=t0, dur=d_, sub=sub)); t0 += d_
    S.dur = t0
    def beat_at(t):
        for i, b_ in enumerate(S.beats):
            if t < b_['t0'] + b_['dur'] or i == len(S.beats) - 1: return i, t - b_['t0']
    def act_(t):
        i, u = beat_at(t)
        mk = marcus.mesh.data.shape_keys.key_blocks; dk = dee.mesh.data.shape_keys.key_blocks; bk = bench.mesh.data.shape_keys.key_blocks
        for kb_ in (mk, dk, bk):
            for n_ in ('open', 'smile', 'browup', 'browup2', 'press'): kb_[n_].value = 0.0
        talk = lambda kb_, a, b: setattr(kb_['open'], 'value', 0.18 + 0.16 * math.sin(u * 17) ** 2 if a <= u <= b else 0.0)
        b = dee.rig.matrix_world; fw = b.to_3x3() @ V(0, 1, 0); sd = b.to_3x3() @ V(1, 0, 0); hp = b.translation
        bpy.context.view_layer.update(); mh = posed(marcus, (0.07, marcus.L['eyeL'][1] - 0.06, marcus.L['eyeL'][2] - 0.01))
        if i == 6:                                                             # lining him up round the cap
            dR.set(mh + V(0.02, 0.0, -0.01 + 0.03 * math.sin(u * 8)) + fw * -0.05, V(0, 0, 1), -sd)
        else:
            dR.set(V(hp.x, hp.y, 1.0) + fw * 0.25 + sd * 0.15, fw, -sd)
        dL.set(V(hp.x, hp.y, 1.25) + fw * 0.4 - sd * 0.1 + (V(0, 0, 0.12) if i in (2,) else V(0, 0, 0)), fw, V(0, 0, -1))
        bpy.context.view_layer.update(); dR.hold(clip_)
        bb = bench.rig.matrix_world; bfw = bb.to_3x3() @ V(0, 1, 0); bsd = bb.to_3x3() @ V(1, 0, 0); bp_ = bb.translation
        low = seg(u, 0.3, 0.8) if i == 4 else (1.0 if i > 4 else 0.0)
        pc = V(bp_.x, bp_.y, 1.25 - 0.3 * low) + bfw * 0.35
        pR.set(pc + bsd * 0.28, V(0, 0, 1), -bfw); pL.set(pc - bsd * 0.28, V(0, 0, 1), -bfw)
        paper.location = pc + bfw * 0.02; paper.rotation_euler = (0, 0, bench.rig.rotation_euler[2])
        A.live(marcus, t, seed=91, blinks=(0.5, 2.9, 6.2, 9.1, 12.8), look=(0.0, 0.05))
        A.live(dee, t, seed=92, blinks=(1.4, 4.4, 8.0, 11.0, 14.6), look=(0.0, 0.08))
        A.live(bench, t, seed=93, blinks=(2.2, 9.6), look=(0.0, 0.1 if low else 0.25))
        if i == 0: talk(dk, 0.2, 2.0); dk['smile'].value = 0.3
        if i == 1: talk(mk, 0.2, 1.4); mk['smile'].value = 0.15
        if i == 2: talk(dk, 0.15, 1.5); dk['browup'].value = 0.5; dk['browup2'].value = 0.5
        if i == 3: talk(mk, 0.3, 1.6); mk['press'].value = 0.3 if u > 1.6 else 0.0; A.add(marcus, 'head', dz=0.08 * math.sin(u * 3))
        if i == 4: talk(bk, 0.9, 2.4); bk['smile'].value = 0.25
        if i == 5: dk['press'].value = 0.5; talk(dk, 0.9, 1.5); A.add(dee, 'head', dx=0.15 * seg(u, 0.1, 0.6))
        if i == 6: mk['smile'].value = 0.5 * seg(u, 1.2, 1.8); talk(mk, 1.9, 2.4); A.add(marcus, 'head', dx=0.1 * math.sin(u * 4) * seg(u, 1.2, 1.6))
    S.on(act_)
    cam = camera_rig(lens=32, fstop=3.5)
    def mk_cam(p, l, fn):
        return lambda t: (setattr(cam, 'location', V(*p) + V(A.noise1(t, 3), A.noise1(t, 4), A.noise1(t, 5)) * 0.004),
                          setattr(cam, 'rotation_quaternion', (V(*l) - cam.location).to_track_quat('-Z', 'Y')),
                          setattr(cam.data.dof, 'focus_distance', (fn() - cam.location).length))
    mface = lambda: face_of(marcus); dface = lambda: face_of(dee); bface = lambda: face_of(bench)
    f_m = face_of(marcus); f_d = face_of(dee); f_b = face_of(bench)
    S.cams['wide'] = mk_cam((1.9, 1.2, 1.55), (-0.2, -2.3, 1.15), mface)
    S.cams['marcus'] = mk_cam(tuple(f_m + V(0.45, 1.05, -0.05)), tuple(f_m - V(0, 0, 0.08)), mface)
    S.cams['dee'] = mk_cam(tuple(f_d + V(0.7, 0.9, -0.05)), tuple(f_d - V(0, 0, 0.08)), dface)
    S.cams['bench'] = mk_cam(tuple(f_b + V(1.0, -0.9, -0.1)), tuple(f_b - V(0, 0, 0.12)), bface)
    S.cams['wide2'] = mk_cam((1.2, 0.2, 1.45), (-0.1, -2.3, 1.25), mface)
    S.caption = None
    return S


# ------------------------------------------------------------------------------------------------ rendering
def render(name, out, fps=12, dur=None, only=None, cam='a', knobs=None, grade=True):
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    k = dict(knobs or {}); M = MOMENTS[name]
    if dur: k['dur'] = dur
    t0 = time.time(); S = M['fn'](k); sc = bpy.context.scene
    sc.render.use_persistent_data = True
    n = int(round(S.dur * fps)); frames = only if only is not None else range(n)
    beats = getattr(S, 'beats', None)
    print('moment %s built in %.0fs, %d frames' % (name, time.time() - t0, n), flush=True)
    for i in frames:
        t = i / fps; c_ = cam
        if beats:
            c_ = [b['cam'] for b in beats if b['t0'] <= t + 1e-6][-1]
        S.update(t, c_); bpy.context.view_layer.update()
        p = os.path.join(out, 'f%04d.png' % i); sc.render.filepath = p
        t1 = time.time(); bpy.ops.render.render(write_still=True)
        if grade: PC.grade(p, seed=i + 1)
        print('frame %d  %.1fs' % (i, time.time() - t1), flush=True)
    json.dump(dict(moment=name, place=M['place'], time=M['time'], fps=fps, frames=n, dur=S.dur, caption=S.caption, cam=cam, knobs={a: b for a, b in k.items() if a != 'variant'},
                   variant=k.get('variant') or {}, beats=beats),
              open(os.path.join(out, 'shot.json'), 'w'), indent=1)


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]      # also under `blender -b -P moments.py -- ...`
    if '--list' in a: print('\n'.join('%-12s %-8s %s' % (k, v['time'], v['place']) for k, v in MOMENTS.items())); return
    def opt(n, d=None):
        return a[a.index(n) + 1] if n in a else d
    only = [int(x) for x in opt('--only').split(',')] if opt('--only') else None
    knobs = json.loads(opt('--knobs', '{}'))
    render(a[0], a[1], fps=int(opt('--fps', '12')), dur=float(opt('--dur')) if opt('--dur') else None, only=only, cam=opt('--cam', 'a'), knobs=knobs)


if __name__ == '__main__':
    main()
