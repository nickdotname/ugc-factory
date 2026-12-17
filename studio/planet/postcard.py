"""Postcard moments for nycfeel (2026-12-17, after the reference reels Dylan sent: "how hong kong must feel like...",
"how California must feel like...", the "3ddamien" story): each shot a slice of New York life in a medium or close
shot, people filling the frame, lit like a late-PS2 / early-PS3 remaster (Cycles: soft warm key, bounce light, depth of
field, haze), no HUD.

    python studio/planet/postcard.py MOMENT OUT.png [frame]      (one still, for checking)

People are studio/planet/hero.py; props here are simple solids with our textures (studio/planet/ps2tex.py), all lit
with Principled materials.
"""
import math, os, random, sys
import numpy as np
import bpy
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import hero as HR
import ps2tex as TX

W, H = int(os.environ.get('CQ_PC_W', '720')), int(os.environ.get('CQ_PC_H', '1280'))


# ------------------------------------------------------------------------------------------------ render setup
def setup(samples=40):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles
    cy.device = 'CPU'; cy.samples = samples; cy.use_denoising = True; cy.use_adaptive_sampling = True
    if os.environ.get('CQ_GPU'):                                                 # Kaggle's T4s: OptiX (or CUDA), every GPU found
        pr = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('OPTIX', 'CUDA'):
            try:
                pr.compute_device_type = kind; pr.get_devices()
                if any(d.type == kind for d in pr.devices):
                    for d in pr.devices: d.use = d.type == kind
                    cy.device = 'GPU'; cy.denoiser = 'OPTIX' if kind == 'OPTIX' else 'OPENIMAGEDENOISE'; break
            except TypeError: continue
        print('postcard: rendering on', cy.device, pr.compute_device_type, flush=True)
    cy.max_bounces = 4; cy.diffuse_bounces = 3; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.volume_bounces = 0
    cy.caustics_reflective = False; cy.caustics_refractive = False; cy.blur_glossy = 1.0
    sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX' if 'AgX' in [v.identifier for v in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
    try: sc.view_settings.look = 'AgX - Medium High Contrast' if sc.view_settings.view_transform == 'AgX' else 'Medium High Contrast'
    except TypeError: pass
    sc.render.image_settings.file_format = 'PNG'
    return sc


def world(top=(0.35, 0.3, 0.26), strength=0.5):
    w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']
    bg.inputs[0].default_value = (*top, 1); bg.inputs[1].default_value = strength; bpy.context.scene.world = w


def area(loc, look, power, col=(1, 1, 1), size=1.0, shape='SQUARE', size_y=None, spread=None):
    ld = bpy.data.lights.new('a', 'AREA'); ld.energy = power; ld.color = col; ld.size = size; ld.shape = shape
    if spread: ld.spread = math.radians(spread)                                 # a key that falls on the subject, not the whole shop
    if size_y: ld.shape = 'RECTANGLE'; ld.size_y = size_y
    o = bpy.data.objects.new('a', ld); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y'); return o


def point(loc, power, col=(1, 0.9, 0.7), radius=0.05):
    ld = bpy.data.lights.new('p', 'POINT'); ld.energy = power; ld.color = col; ld.shadow_soft_size = radius
    o = bpy.data.objects.new('p', ld); bpy.context.scene.collection.objects.link(o); o.location = loc; return o


def camera(loc, look, lens=50, focus=None, fstop=2.8):
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); bpy.context.scene.collection.objects.link(cam); bpy.context.scene.camera = cam
    cd.lens = lens; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24.0
    cam.location = loc; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y')
    if focus is not None:
        cd.dof.use_dof = True; cd.dof.focus_distance = (Vector(focus) - Vector(loc)).length; cd.dof.aperture_fstop = fstop
    return cam


# ------------------------------------------------------------------------------------------------ materials and solids
_M = {}


def img_of(key, arr):
    if key in _M: return _M[key]
    a = np.asarray(arr, np.float32)
    h, w = a.shape[:2]; im = bpy.data.images.new(str(key), w, h, alpha=True)
    rgba = np.ones((h, w, 4), np.float32); rgba[..., :min(4, a.shape[2])] = a[..., :min(4, a.shape[2])]
    rgba[..., :3] = np.clip(rgba[..., :3], 0, 1) ** 2.2                     # sRGB paint into a linear float image
    im.pixels.foreach_set(rgba[::-1].ravel()); im.pack(); _M[key] = im; return im


def mat(key, color=None, tex=None, rough=0.6, metal=0.0, emit=None, emit_k=0.0, tile=None):
    """A Principled material: a colour or one of ps2tex's textures (sampled smooth), optionally glowing."""
    m = bpy.data.materials.new(str(key)); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if color is not None: b.inputs['Base Color'].default_value = (*color, 1)
    if tex is not None:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img_of(key, tex); t.interpolation = 'Cubic'
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if emit_k:
            nt.links.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit_k
    elif emit is not None:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = emit_k
    return m


def box(lo, hi, m, uv_scale=1.0, name='box'):
    """An axis-aligned box with each face UV-mapped 0..1 (scaled)."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f)
    uvl = me.uv_layers.new(); uvl.data.foreach_set('uv', np.array([(0, 0), (1, 0), (1, 1), (0, 1)] * 6, np.float32).ravel() * uv_scale)
    me.materials.append(m); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def quad(p0, p1, p2, p3, m, uv=((0, 0), (1, 0), (1, 1), (0, 1)), name='q'):
    me = bpy.data.meshes.new(name); me.from_pydata([p0, p1, p2, p3], [], [(0, 1, 2, 3)])
    uvl = me.uv_layers.new(); uvl.data.foreach_set('uv', np.array(uv, np.float32).ravel())
    me.materials.append(m); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def cylinder(c, r, h, m, n=24, r2=None, name='cyl'):
    bm_v, bm_f = [], []
    r2 = r if r2 is None else r2
    for k in range(n):
        a = 2 * math.pi * k / n
        bm_v.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2])); bm_v.append((c[0] + r2 * math.cos(a), c[1] + r2 * math.sin(a), c[2] + h))
    for k in range(n):
        a, b, cc, d = 2 * k, 2 * ((k + 1) % n), 2 * ((k + 1) % n) + 1, 2 * k + 1; bm_f.append((a, b, cc, d))
    bm_f.append(tuple(2 * k for k in range(n))[::-1]); bm_f.append(tuple(2 * k + 1 for k in range(n)))
    me = bpy.data.meshes.new(name); me.from_pydata(bm_v, [], bm_f)
    uv = []
    for f in bm_f:
        for i in f:
            k = i // 2; uv.append((k / n, i % 2))
    uvl = me.uv_layers.new(); uvl.data.foreach_set('uv', np.array(uv, np.float32).ravel())
    for p in me.polygons: p.use_smooth = len(p.vertices) == 4
    me.materials.append(m); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def cup_tex(n=256):
    """A deli coffee cup of our own: white paper, two blue bands and a running Greek key between them (no words)."""
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (n, n), (237, 237, 230)); d = ImageDraw.Draw(im); blue = (26, 64, 158)
    d.rectangle((0, int(n * 0.12), n, int(n * 0.18)), fill=blue); d.rectangle((0, int(n * 0.8), n, int(n * 0.86)), fill=blue)
    u = 40; s_ = u / 8; w = max(2, int(s_)); y0 = int(n * 0.36)
    for k in range(n // u + 1):
        x = k * u
        d.line([(x + px * s_, y0 + py * s_) for px, py in ((0, 0), (6, 0), (6, 6), (2, 6), (2, 3), (4, 3))], fill=blue, width=w)
        d.line([(x, y0 + 6 * s_), (x, y0)], fill=blue, width=w); d.line([(x, y0 + 8 * s_), (x + 8 * s_, y0 + 8 * s_)], fill=blue, width=w)
    return np.asarray(im, np.float32) / 255


def sign_tex(text, fg, bg, w=512, h=128):
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (w, h), bg); d = ImageDraw.Draw(im); TX.text_fit(d, (8, 6, w - 8, h - 6), text, fg, maxpx=int(h * 0.8))
    return np.asarray(im, np.float32) / 255


def steam(at, away=(0.0, 1.0, 0.0), n=5, seed=1):
    """Steam off a hot cup: a few thin, bright, curling wisps rising above the rim and drifting away from the face
    (`away`), lit from behind; planes with a soft streaky alpha (a volume would cost minutes a frame)."""
    rs = random.Random(seed); out = []
    m = bpy.data.materials.new('steam'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (1, 1, 1, 1); b.inputs['Roughness'].default_value = 1.0
    b.inputs['Emission Color'].default_value = (1, 0.97, 0.92, 1); b.inputs['Emission Strength'].default_value = 0.6
    tc = nt.nodes.new('ShaderNodeTexCoord')
    w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'X'; w.inputs['Scale'].default_value = 2.5; w.inputs['Distortion'].default_value = 7.0
    nt.links.new(tc.outputs['UV'], w.inputs['Vector'])
    g = nt.nodes.new('ShaderNodeTexGradient'); g.gradient_type = 'QUADRATIC_SPHERE'
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (-0.5, -0.5, 0); nt.links.new(tc.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], g.inputs['Vector'])
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 12.0; nt.links.new(w.outputs['Fac'], pw.inputs[0])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; nt.links.new(g.outputs['Fac'], mul.inputs[0]); nt.links.new(pw.outputs[0], mul.inputs[1])
    k_ = nt.nodes.new('ShaderNodeMath'); k_.operation = 'MULTIPLY'; k_.inputs[1].default_value = 0.3; nt.links.new(mul.outputs[0], k_.inputs[0])
    nt.links.new(k_.outputs[0], b.inputs['Alpha'])
    aw = Vector(away).normalized()
    for i in range(n):
        base = Vector(at) + Vector((rs.uniform(-0.01, 0.01), rs.uniform(-0.01, 0.01), 0.006))
        top = base + aw * (0.02 + 0.015 * i) + Vector((0, 0, 0.06 + 0.012 * i)); wd = 0.012 + 0.003 * i
        side = aw.cross(Vector((0, 0, 1))).normalized() * wd
        out.append(quad(tuple(base - side), tuple(base + side), tuple(top + side * 1.6), tuple(top - side * 1.6), m, name='steam'))
    return out


def glasses(h, rim=(0.06, 0.05, 0.045)):
    """Reading glasses: two rounded-square rims, a bridge, arms to the ears, clear lenses; on the head bone."""
    from mathutils import Matrix
    L = h.L; eL, eR = Vector(L['eyeL']), Vector(L['eyeR'])
    fm = mat('frame', color=rim, rough=0.35, metal=0.2)
    lm = bpy.data.materials.new('lens'); lm.use_nodes = True; lb = lm.node_tree.nodes['Principled BSDF']
    lb.inputs['Roughness'].default_value = 0.0; lb.inputs['Alpha'].default_value = 0.05
    objs = []
    for e in (eL, eR):
        cen = e + Vector((0, 0.022, -0.002))
        v, f = [], []
        for k in range(24):
            a = 2 * math.pi * k / 24; r = 0.0205 * (1 + 0.06 * math.cos(2 * a))
            v.append((cen.x + r * math.cos(a), cen.y, cen.z + 0.82 * r * math.sin(a)))
        me = bpy.data.meshes.new('lens'); me.from_pydata([tuple(cen)] + v, [], [(0, 1 + k, 1 + (k + 1) % 24) for k in range(24)]); me.materials.append(lm)
        o = bpy.data.objects.new('lens', me); bpy.context.scene.collection.objects.link(o); objs.append(o)
        for k in range(24):
            a, b_ = Vector(v[k]), Vector(v[(k + 1) % 24]); objs.append(cylinder_between(a, b_, 0.0018, fm))
    objs.append(cylinder_between(eL + Vector((-0.02 * 0 + 0.024, 0.03, 0.006)), eR + Vector((-0.024, 0.03, 0.006)), 0.0018, fm))
    for e, sx in ((eL, -1), (eR, 1)):
        a = e + Vector((sx * 0.026, 0.028, 0.006)); objs.append(cylinder_between(a, a + Vector((sx * 0.01, -0.095, 0.004)), 0.0016, fm))
    for o in objs:                                                             # they ride the head (built before any posing)
        if o.rotation_mode == 'QUATERNION':                                    # bake each rod's own transform into its vertices
            o.data.transform(o.matrix_basis); o.matrix_basis.identity()
        vg = o.vertex_groups.new(name='head'); vg.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')
        md = o.modifiers.new('arm', 'ARMATURE'); md.object = h.rig; o.parent = h.rig; o.matrix_parent_inverse.identity()
    return objs


def cylinder_between(a, b, r, m, n=6):
    d = b - a; L_ = d.length; o = cylinder((0, 0, 0), r, L_, m, n=n, name='rod')
    o.location = a; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized()); return o


def grime(a, seed=1, k=0.18):
    """Dirt over a texture: soft blotches darker, a little streaking down, so nothing looks new."""
    rs = np.random.RandomState(seed); h, w = a.shape[:2]
    n = TX.tnoise(rs, h, w, max(4, w // 8)) if hasattr(TX, 'tnoise') else rs.rand(h, w)
    streak = np.cumsum(rs.rand(h, w) * 0.02, axis=0); streak = (streak / streak.max()) * 0.3
    return np.clip(a * (1 - k * (0.6 * n + 0.4 * streak))[..., None], 0, 1)


def bodega_cat(at, heading=0.0, col=(0.78, 0.45, 0.18)):
    """The bodega cat, loafed on the counter: a body, a head with ears, a tail wrapped round, tabby stripes."""
    m = bpy.data.materials.new('cat'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 9.0; w.inputs['Distortion'].default_value = 4.0
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs[6].default_value = (*col, 1); mix.inputs[7].default_value = (*(v * 0.45 for v in col), 1)
    nt.links.new(w.outputs['Fac'], mix.inputs['Factor']); nt.links.new(mix.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.9
    try: b.inputs['Sheen Weight'].default_value = 0.6
    except KeyError: pass
    parts = []
    def blob(c, sc_, name):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=c); o = bpy.context.active_object
        o.scale = sc_; o.data.materials.append(m); o.name = name
        for p in o.data.polygons: p.use_smooth = True
        parts.append(o); return o
    x, y, z = at
    blob((x, y, z + 0.075), (0.09, 0.16, 0.08), 'catbody')
    blob((x, y + 0.15, z + 0.13), (0.065, 0.06, 0.058), 'cathead')
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.022, depth=0.04, location=(x + sx * 0.035, y + 0.15, z + 0.19)); e = bpy.context.active_object
        e.data.materials.append(m); parts.append(e)
    blob((x - 0.07, y - 0.02, z + 0.02), (0.02, 0.15, 0.02), 'tail')
    piv = Vector(at)
    for o in parts:
        o.location = piv + Matrix.Rotation(heading, 3, 'Z') @ (o.location - piv); o.rotation_euler = (0, 0, heading)
    return parts


def chip_rack(at):
    """A wire rack of chip bags by the counter: four rows of bright bags on hooks."""
    x, y, z = at; rs = random.Random(5)
    box((x - 0.02, y - 0.02, z), (x + 0.02, y + 0.02, z + 1.7), mat('rackpole', color=(0.3, 0.3, 0.32), rough=0.4, metal=0.8), name='rack')
    cols = [(0.9, 0.15, 0.1), (0.95, 0.75, 0.1), (0.1, 0.35, 0.8), (0.15, 0.6, 0.2), (0.85, 0.4, 0.1), (0.6, 0.1, 0.5)]
    for r_ in range(4):
        for k in range(5):
            c = rs.choice(cols); bx = x - 0.32 + k * 0.16; bz = z + 0.45 + r_ * 0.3
            box((bx - 0.065, y - 0.03, bz - 0.12), (bx + 0.065, y + 0.03, bz + 0.1), mat('bag%d%d' % (r_, k), color=c, rough=0.3), name='chips')
            quad((bx - 0.04, y + 0.031, bz - 0.04), (bx + 0.04, y + 0.031, bz - 0.04), (bx + 0.04, y + 0.031, bz + 0.03), (bx - 0.04, y + 0.031, bz + 0.03), mat('logo%d%d' % (r_, k), color=(0.95, 0.93, 0.85), rough=0.3), name='logo')


def deli_case(at):
    """The deli case: a glass-fronted cooler, lit warm inside, trays of cold cuts and cheese."""
    x, y, z = at
    box((x - 0.7, y - 0.4, z), (x + 0.7, y + 0.4, z + 0.85), mat('dcbase', color=(0.85, 0.85, 0.82), rough=0.4), name='dcbase')
    glass = bpy.data.materials.new('glass'); glass.use_nodes = True; gb = glass.node_tree.nodes['Principled BSDF']
    gb.inputs['Roughness'].default_value = 0.02; gb.inputs['Alpha'].default_value = 0.1
    box((x - 0.7, y - 0.4, z + 0.85), (x + 0.7, y + 0.4, z + 1.3), glass, name='dcglass')
    for k, c in enumerate(((0.85, 0.45, 0.42), (0.95, 0.82, 0.5), (0.8, 0.35, 0.3), (0.95, 0.9, 0.75))):
        box((x - 0.62 + k * 0.32, y - 0.3, z + 0.86), (x - 0.36 + k * 0.32, y + 0.25, z + 0.95), mat('cut%d' % k, color=c, rough=0.5), name='tray')
    point((x, y, z + 1.2), 6, (1.0, 0.85, 0.65), 0.2)


def grade(path, warm=(1.05, 1.0, 0.92), sat=0.86, lift=0.035, grain=0.018, seed=1):
    """The early-PS3 matte: warmer, a little desaturated, the blacks lifted, the contrast softened, a faint grain."""
    from PIL import Image
    a = np.asarray(Image.open(path).convert('RGB'), np.float32) / 255
    g = a.mean(-1, keepdims=True); a = g + (a - g) * sat
    a = a * np.array(warm, np.float32)
    a = lift + a * (1 - lift * 1.4)
    a = 0.5 + (a - 0.5) * 0.94
    h_, w_ = a.shape[:2]
    yy, xx = np.mgrid[0:h_, 0:w_]; r2 = ((xx - w_ / 2) / (w_ / 2)) ** 2 + ((yy - h_ / 2) / (h_ / 2)) ** 2
    a *= (1 - 0.2 * np.clip(r2 - 0.3, 0, 1.5) / 1.5)[..., None]            # a gentle vignette
    sh = max(1, w_ // 540)                                                     # a touch of colour fringing towards the edges
    a[..., 0] = a[..., 0] * 0.6 + 0.4 * np.roll(a[..., 0], sh, 1); a[..., 2] = a[..., 2] * 0.6 + 0.4 * np.roll(a[..., 2], -sh, 1)
    a += np.random.RandomState(seed).normal(0, grain, a.shape[:2])[..., None]
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path)


# ------------------------------------------------------------------------------------------------ the moments
def coffee(fr=0):
    """The corner bodega, early. A regular in reading glasses and a short-sleeved shirt mid-sip from the blue-and-white
    deli cup, eyes down at it, steam coming off; behind him the clerk at the register bagging an order, the cat on the
    counter, the signs over the grill, the shelves and the fridges; morning sun in through the door."""
    sc = setup(); world((0.42, 0.36, 0.3), 0.09); sc.view_settings.exposure = -2.4
    c = dict(name='regular', male=1, age=56, skin='olive', weight=0.64, hair='short', hairc=(70, 66, 62), top='tank', topc=(142, 150, 120),
             legs='slacks', legc=(48, 46, 50), shoes='leather', beard=True, eyec=(70, 48, 30))
    h = HR.person(c, 'regular'); HR.garment(h, 'shirt', (142, 150, 120), sleeve='short', pattern=None)
    glasses(h)
    rb = h.rig.data.bones; head = rb['head'].head_local.copy()
    # the sip: the right hand brings the cup up to the mouth, the left arm on the counter's edge, the head a little
    # down to meet it, the eyes on the coffee
    HR.turn(h, 'upperarm01.R', (0, 1, 0), 45); HR.turn(h, 'upperarm01.R', (1, 0, 0), 18)
    HR.turn(h, 'lowerarm01.R', (1, 0, 0), 76); HR.turn(h, 'lowerarm01.R', (0, 0, 1), 64)
    HR.turn(h, 'upperarm01.L', (0, 1, 0), -34); HR.turn(h, 'upperarm01.L', (1, 0, 0), 22); HR.turn(h, 'lowerarm01.L', (1, 0, 0), 38)
    HR.curl(h, 'R', 0.8, 0.45); HR.curl(h, 'L', 0.35, 0.25)
    HR.turn(h, 'neck01', (1, 0, 0), -6); HR.turn(h, 'head', (1, 0, 0), -10); HR.turn(h, 'head', (0, 0, 1), 7)
    for e in ('eye.L', 'eye.R'):
        if e in h.rig.pose.bones: HR.turn(h, e, (1, 0, 0), -22)
    kb = h.mesh.data.shape_keys.key_blocks
    for k, v in (('purse', 0.35), ('browup', 0.18), ('browup2', 0.1), ('smile', 0.08), ('blinkL', 0.25), ('blinkR', 0.3)): kb[k].value = v
    bpy.context.view_layer.update()
    pbs = h.rig.pose.bones
    grip = sum((pbs['finger%d-2.R' % f].head for f in (2, 3, 4)), Vector()) / 3; thumb = pbs['finger1-3.R'].head
    cup_at = (grip + thumb) / 2 + Vector((-0.014, 0.012, -0.015))
    cylinder((cup_at.x, cup_at.y, cup_at.z - 0.065), 0.033, 0.115, mat('cup', tex=cup_tex(), rough=0.45), r2=0.043, name='cup')
    cylinder((cup_at.x, cup_at.y, cup_at.z + 0.038), 0.04, 0.003, mat('coffee', color=(0.14, 0.07, 0.03), rough=0.12), name='coffee')
    mouth = Vector((0, h.L['eyeL'][1] + 0.01, h.L['mouth']))
    if (cup_at - mouth).length > 0.16: steam((cup_at.x, cup_at.y, cup_at.z + 0.05), away=(1.0, 0.2, 0.0), n=3)   # not into his face
    rs = random.Random(3)
    # the counter he leans on, the bodega round him
    box((-1.6, 0.4, 0.0), (1.4, 1.05, 0.96), mat('ctrfront', color=(0.3, 0.22, 0.15), rough=0.6), name='counterbody')
    box((-1.65, 0.38, 0.96), (1.45, 1.08, 1.0), mat('ctrtop', color=(0.22, 0.2, 0.18), rough=0.3), name='countertop')
    quad((-0.55, 0.52, 1.001), (-0.18, 0.5, 1.001), (-0.17, 0.78, 1.001), (-0.54, 0.8, 1.001), mat('paper', tex=TX.newspaper(4)[..., :3], rough=0.85), name='paper')
    # the register counter off to the side behind, the clerk bagging, the cat, the signs over the grill
    box((-1.5, -2.2, 0.0), (0.1, -1.4, 1.0), mat('regctr', color=(0.36, 0.25, 0.16), rough=0.55), name='regctr')
    box((-1.52, -2.22, 1.0), (0.12, -1.38, 1.03), mat('regtop', color=(0.5, 0.48, 0.44), rough=0.3), name='regtop')
    box((-1.2, -1.9, 1.03), (-0.85, -1.6, 1.3), mat('register', color=(0.1, 0.1, 0.11), rough=0.4), name='register')
    box((-0.5, -1.85, 1.03), (-0.25, -1.6, 1.3), mat('bag', color=(0.62, 0.48, 0.3), rough=0.9), name='bag')
    bodega_cat((-0.05, -1.78, 1.03), heading=0.6)
    point((-0.6, -1.8, 2.1), 35, (1.0, 0.86, 0.66), 0.25)                       # the lamp over the register
    chip_rack((0.55, -0.9, 0.0))
    deli_case((-1.45, -1.0, 0.0))
    c2 = dict(name='clerk', male=1, age=34, skin='brown', weight=0.45, hair='short', hairc=(16, 14, 12), top='tee', topc=(30, 30, 34), legs='jeans', legc=(40, 50, 80), shoes='sneaker', beard=True)
    h2 = HR.person(c2, 'clerk', subdiv=0); HR.garment(h2, 'tee', (36, 36, 40), sleeve='short')
    h2.rig.location = (-0.6, -2.6, 0.0); h2.rig.rotation_euler = (0, 0, 0.25)
    HR.turn(h2, 'upperarm01.R', (0, 1, 0), 40); HR.turn(h2, 'upperarm01.R', (1, 0, 0), 30); HR.turn(h2, 'lowerarm01.R', (1, 0, 0), 60)
    HR.turn(h2, 'upperarm01.L', (0, 1, 0), -40); HR.turn(h2, 'upperarm01.L', (1, 0, 0), 35); HR.turn(h2, 'lowerarm01.L', (1, 0, 0), 55)
    HR.turn(h2, 'head', (1, 0, 0), -12)
    for k, (txt, fg, bg) in enumerate((('HERO SANDWICHES', (250, 250, 240), (160, 30, 30)), ('BREAKFAST ALL DAY', (30, 30, 30), (240, 200, 60)), ('COLD BEER  ICE  SODA', (250, 250, 250), (30, 70, 150)))):
        x0 = -2.8 + k * 1.25
        quad((x0, -3.4, 2.15), (x0 + 1.15, -3.4, 2.15), (x0 + 1.15, -3.4, 2.45), (x0, -3.4, 2.45), mat('sign%d' % k, tex=sign_tex(txt, fg, bg), rough=0.5, emit_k=0.6), uv=((1, 0), (0, 0), (0, 1), (1, 1)), name="sign")
    box((-3.0, -3.5, 0.0), (1.9, -3.4, 2.9), mat('backwall', tex=grime(np.ones((256, 256, 3), np.float32) * np.array((0.78, 0.72, 0.58)), 7, 0.25), rough=0.85), name='backwall')
    box((-2.9, -3.38, 0.9), (-0.2, -3.0, 1.9), mat('grillwall', tex=TX.shelves(12)[..., :3], rough=0.7), name='backshelf')
    for x0, x1, sd in ((0.8, 1.3, 5), (1.45, 1.95, 9)):
        box((x0, -3.3, 0.0), (x1, -0.3, 2.0), mat('shelf%d' % sd, tex=grime(TX.shelves(sd)[..., :3], sd), rough=0.7), uv_scale=2.0, name='shelf')
    box((1.95, -3.3, 0.0), (2.4, 0.3, 2.3), mat('fridge', tex=grime(TX.shelves(8, fridge=True)[..., :3], 2), rough=0.15, emit_k=0.7), uv_scale=2.0, name='fridge')
    area((2.1, -1.5, 1.2), (2.6, -1.5, 1.2), 25, (0.75, 0.9, 1.0), 1.5, size_y=2.0)    # the beer fridge's cold glow
    box((-3.0, -3.5, 2.9), (2.5, 1.5, 3.0), mat('ceil', color=(0.78, 0.76, 0.7), rough=0.9), name='ceiling')
    box((-3.0, -3.5, -0.05), (2.5, 1.5, 0.0), mat('floor', tex=_checker(), rough=0.35), uv_scale=8.0, name='floor')
    for y in (-0.6, -2.4):
        quad((-0.5, y - 0.5, 2.88), (0.5, y - 0.5, 2.88), (0.5, y + 0.5, 2.88), (-0.5, y + 0.5, 2.88), mat('fl%d' % int(y * 10), color=(1, 1, 1), emit=(1.0, 0.93, 0.8), emit_k=1.4), name='fluoro')
    point((-1.6, -2.9, 2.0), 40, (1.0, 0.7, 0.4), 0.2)                         # the warm glow over the grill
    # light: low morning sun through the door (camera side), a soft fill, a cool rim from the fridges
    area((2.2, 2.4, 1.9), head, 420, (1.0, 0.78, 0.52), 1.2, spread=38)
    area((-1.6, 1.4, 2.4), head, 14, (0.9, 0.92, 1.0), 1.2)
    area((1.2, -1.6, 2.0), head + Vector((0, -0.05, 0.02)), 120, (0.75, 0.88, 1.0), 0.6)
    camera(Vector((0.62, 1.32, 1.74)), head + Vector((0.0, 0.05, -0.15)), lens=44, focus=head + Vector((0, 0.08, -0.03)), fstop=2.0)
    return h


def cap_tex(rgb, n=256):
    """The fitted's crown: six panels with stitched seams running up to the button, a band of stitching round the
    bottom, the cloth's twill; u runs round the head, v up the crown."""
    from PIL import Image, ImageDraw
    c = tuple(int(v) for v in rgb); im = Image.new('RGB', (n, n), c); d = ImageDraw.Draw(im)
    dk = tuple(int(v * 0.62) for v in c); lt = tuple(min(255, int(v * 1.12 + 6)) for v in c)
    for k in range(6):
        x = int((k + 0.5) * n / 6); d.line([(x, 0), (x, n)], fill=dk, width=3)
        for yy in range(0, n, 6): d.point([(x - 4, yy), (x + 4, yy + 3)], fill=lt)
    for yy in (int(n * 0.06), int(n * 0.1)): d.line([(0, n - yy), (n, n - yy)], fill=dk, width=1)
    a = np.asarray(im, np.float32) / 255
    a *= (0.94 + 0.06 * np.sin(np.add.outer(np.arange(n), np.arange(n)) * 1.7))[..., None]       # twill
    return np.clip(a, 0, 1)


def cap(h, rgb=(24, 40, 90), brim_turn=0.0, sticker=True):
    """A fitted cap: a six-panel crown on the head (seams, a button, stitching), a curved brim with the grey-green
    undervisor and the round gold sticker left on (no words, no logo); rides the head bone. The hair stays under it
    at the sides and the back."""
    L = h.L; e = (Vector(L['eyeL']) + Vector(L['eyeR'])) / 2
    cen = e + Vector((0, -0.045, 0.058)); lin = tuple((v / 255) ** 2.2 for v in rgb)
    m = mat('cap', tex=cap_tex(rgb), rough=0.92)
    try: m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.15
    except KeyError: pass
    v, f, uv = [], [], []
    R = 0.094; n, rings = 30, 9
    for j in range(rings + 1):
        t = j / rings * math.pi / 2
        for k in range(n + 1):
            a = 2 * math.pi * k / n
            v.append((cen.x + R * math.cos(t) * math.cos(a) * 0.9, cen.y + R * math.cos(t) * math.sin(a) * 1.08 + 0.008 * math.sin(t), cen.z + R * 0.72 * math.sin(t) - (0.012 + 0.04 * max(0.0, -math.sin(a))) * (1 - math.sin(t)) ** 2))
            uv.append((k / n, j / rings))
    for j in range(rings):
        for k in range(n): f.append((j * (n + 1) + k, j * (n + 1) + k + 1, (j + 1) * (n + 1) + k + 1, (j + 1) * (n + 1) + k))
    me = bpy.data.meshes.new('cap'); me.from_pydata(v, [], f); me.materials.append(m)
    uvl = me.uv_layers.new(); uvl.data.foreach_set('uv', np.array([uv[i_] for p_ in f for i_ in p_], np.float32).ravel())
    for p_ in me.polygons: p_.use_smooth = True
    dome = bpy.data.objects.new('cap', me); bpy.context.scene.collection.objects.link(dome)
    dome.modifiers.new('s', 'SOLIDIFY').thickness = 0.003
    top = Vector((cen.x, cen.y + 0.008, cen.z + R * 0.72))
    btn = cylinder((top.x, top.y, top.z - 0.004), 0.007, 0.007, mat('capbtn', color=lin, rough=0.9), r2=0.004, n=12, name='capbtn')
    bv, bf = [], []
    for k in range(17):                                                        # the brim: a curved half-moon out front, its edge bent down
        a = math.radians(50 + 80 * k / 16) + brim_turn; s_ = math.sin(math.radians(50 + 80 * k / 16))
        for rr, zz in ((R * 0.98, -0.012), (R + 0.035, -0.019 - 0.004 * s_), (R + 0.066, -0.03 - 0.008 * s_ - 0.016 * (1 - s_))):
            bv.append((cen.x + rr * math.cos(a) * 0.93, cen.y + rr * math.sin(a) * 1.1, cen.z + zz))
    for k in range(16):
        for r_ in range(2): bf.append((3 * k + r_, 3 * k + 3 + r_, 3 * k + 4 + r_, 3 * k + 1 + r_))
    me2 = bpy.data.meshes.new('brim'); me2.from_pydata(bv, [], bf); me2.materials.append(mat('capbrim', color=lin, rough=0.9))
    for p_ in me2.polygons: p_.use_smooth = True
    brim = bpy.data.objects.new('brim', me2); bpy.context.scene.collection.objects.link(brim)
    s_ = brim.modifiers.new('s', 'SOLIDIFY'); s_.thickness = 0.005; s_.offset = 1.0
    under = [(x_, y_, z_ - 0.0004) for x_, y_, z_ in bv]
    me3 = bpy.data.meshes.new('undervisor'); me3.from_pydata(under, [], [tuple(reversed(f_)) for f_ in bf]); me3.materials.append(mat('undervisor', color=(0.12, 0.17, 0.12), rough=0.95))
    uvz = bpy.data.objects.new('undervisor', me3); bpy.context.scene.collection.objects.link(uvz)
    out = [dome, brim, btn, uvz]
    if sticker:                                                                # the sticker, left on, on the brim's top right
        a = math.radians(70) + brim_turn; rr = R + 0.045; sc_ = Vector((cen.x + rr * math.cos(a) * 0.93, cen.y + rr * math.sin(a) * 1.1, cen.z - 0.006))
        st = cylinder((0, 0, 0), 0.011, 0.0012, mat('sticker', color=(0.72, 0.52, 0.16), rough=0.25, metal=0.85), n=20, name='sticker')
        st.rotation_euler = (math.radians(-14), 0, 0); st.location = sc_; out.append(st)
    tip_back = Matrix.Translation(cen) @ Matrix.Rotation(math.radians(-9), 4, 'X') @ Matrix.Translation(-cen)   # worn a little back: the face shows
    for o in out:
        o.data.transform(tip_back @ o.matrix_basis); o.matrix_basis.identity()
        vg = o.vertex_groups.new(name='head'); vg.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')
        md = o.modifiers.new('arm', 'ARMATURE'); md.object = h.rig; o.parent = h.rig; o.matrix_parent_inverse.identity()
    # the hair: cut away under the crown (it would poke through), kept below the band at the sides and the back
    inside = lambda p_: (((p_.x - cen.x) / (R * 0.93 + 0.004)) ** 2 + ((p_.y - cen.y) / (R * 1.1 + 0.004)) ** 2 + ((p_.z - cen.z) / (R * 0.9 + 0.004)) ** 2 < 1.0 and p_.z > cen.z - 0.004)
    for o in list(bpy.data.objects):
        if o.name.startswith(h.c['name'] + '_cards') or (h.hair is not None and o == h.hair):
            import bmesh
            bm = bmesh.new(); bm.from_mesh(o.data)
            if o.name.startswith(h.c['name'] + '_cards'):
                kill = [f_ for f_ in bm.faces if any(inside(v_.co) or v_.co.z > cen.z + 0.002 for v_ in f_.verts)]
            else:
                kill = [f_ for f_ in bm.faces if all(v_.co.z > cen.z + 0.006 for v_ in f_.verts)]
            bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free()
    return out


def slice_mesh(at, fold_axis=(1, 0, 0), size=0.2):
    """A New York slice folded down the middle: two halves of a long triangle tilted up into a V, cheese and
    pepperoni on top, the crust's lip at the back."""
    top = mat('slicetop', tex=slice_tex(), rough=0.35); crust = mat('crust', color=(0.62, 0.38, 0.16), rough=0.7)
    v, f, uv = [], [], []
    n = 8; ang = math.radians(38)
    for i in range(n + 1):
        t = i / n; half = 0.055 * (1 - t) + 0.004
        y = -size * t                                                          # the tip towards -y (the mouth end)
        for sx in (-1, 0, 1):
            x = sx * half * math.cos(ang); z = abs(sx) * half * math.sin(ang)
            v.append((x, y, z)); uv.append((0.5 + sx * 0.5 * (1 - t), t))
    for i in range(n):
        for j in range(2):
            a = i * 3 + j; f.append((a, a + 1, a + 4, a + 3))
    me = bpy.data.meshes.new('slice'); me.from_pydata(v, [], f)
    uvl = me.uv_layers.new(); uvl.data.foreach_set('uv', np.array([uv[i] for p_ in f for i in p_], np.float32).ravel())
    me.materials.append(top)
    for p_ in me.polygons: p_.use_smooth = True
    o = bpy.data.objects.new('slice', me); bpy.context.scene.collection.objects.link(o)
    sol = o.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.008; sol.offset = -1
    o.location = at; return o


def slice_tex(n=256, seed=2):
    rs = np.random.RandomState(seed); a = np.ones((n, n, 3), np.float32) * np.array((0.96, 0.78, 0.36))
    a *= (0.85 + 0.2 * TX.tnoise(rs, n, n, 16))[..., None]
    yy, xx = np.mgrid[0:n, 0:n]
    for _ in range(9):
        x, y = rs.randint(30, n - 30), rs.randint(20, n - 40); r = rs.randint(14, 20)
        d = (xx - x) ** 2 + (yy - y) ** 2
        a[d < r * r] = np.array((0.66, 0.16, 0.1)) * (0.85 + 0.15 * rs.rand()); a[(d < r * r) & (d > (r - 3) ** 2)] *= 0.7
    a[(rs.rand(n, n) > 0.995)] = np.array((0.95, 0.9, 0.7))
    return np.clip(a, 0, 1)


def pizza(fr=0):
    """The slice shop at night: a kid in a fitted cap at the window counter folding his slice, about to bite; the
    oven's glow and the menu board behind, the neon in the window, a guy at the register."""
    sc = setup(); world((0.2, 0.17, 0.2), 0.06)
    c = dict(name='kid', male=1, age=19, skin='brown', weight=0.42, hair='short', hairc=(14, 12, 10), top='tank', topc=(40, 40, 46),
             legs='jeans', legc=(40, 50, 80), shoes='sneaker', beard=False, eyec=(50, 34, 22))
    h = HR.person(c, 'kid'); HR.garment(h, 'hoodie', (48, 52, 60), sleeve='long')
    cap(h, (20, 30, 70))
    rb = h.rig.data.bones; head = rb['head'].head_local.copy()
    # the right hand brings the folded slice to his mouth, the left holds the paper plate low
    HR.turn(h, 'upperarm01.R', (0, 1, 0), 46); HR.turn(h, 'upperarm01.R', (1, 0, 0), 26)
    HR.turn(h, 'lowerarm01.R', (1, 0, 0), 82); HR.turn(h, 'lowerarm01.R', (0, 0, 1), 70)
    HR.turn(h, 'upperarm01.L', (0, 1, 0), -46); HR.turn(h, 'upperarm01.L', (1, 0, 0), 8); HR.turn(h, 'lowerarm01.L', (1, 0, 0), 55); HR.turn(h, 'lowerarm01.L', (0, 0, 1), -20)
    HR.curl(h, 'R', 0.55, 0.4); HR.curl(h, 'L', 0.2, 0.2)
    HR.turn(h, 'head', (1, 0, 0), -6); HR.turn(h, 'head', (0, 0, 1), -8)
    kb = h.mesh.data.shape_keys.key_blocks
    for k, v in (('open', 0.45), ('browup', 0.2), ('browup2', 0.25), ('smile', 0.1)): kb[k].value = v
    bpy.context.view_layer.update()
    pbs = h.rig.pose.bones
    hand = (pbs['finger2-1.R'].head + pbs['finger1-2.R'].head) / 2
    mouth = Vector((0, h.L['eyeL'][1] + 0.03, h.L['mouth']))
    # the slice: held at its crust by the hand, its folded tip up at his open mouth
    tipdir = (mouth - hand).normalized(); base = mouth - tipdir * 0.19 + Vector((0, 0.0, -0.01))
    sl = slice_mesh(base, size=0.19)
    sl.rotation_mode = 'QUATERNION'; sl.rotation_quaternion = Vector((0, -1, 0)).rotation_difference(tipdir)
    plate_at = (pbs['finger3-1.L'].head + pbs['wrist.L'].head) / 2
    cylinder((plate_at.x, plate_at.y + 0.03, plate_at.z - 0.01), 0.085, 0.004, mat('plate', color=(0.95, 0.94, 0.9), rough=0.7), n=24, name='plate')
    # the counter by the window, the shop behind: the oven, the menu board, the register guy, the neon
    box((-1.4, 0.35, 0.0), (1.4, 0.9, 1.05), mat('pctr', color=(0.55, 0.12, 0.08), rough=0.5), name='pctr')
    box((-1.42, 0.33, 1.05), (1.42, 0.92, 1.09), mat('pctrtop', color=(0.82, 0.8, 0.74), rough=0.35), name='pctrtop')
    box((-3.0, -3.6, 0.0), (3.0, -3.5, 3.0), mat('pwall', tex=grime(np.ones((256, 256, 3), np.float32) * np.array((0.85, 0.82, 0.74)), 4, 0.3), rough=0.85), name='pwall')
    box((-2.2, -3.45, 0.8), (-0.4, -2.6, 1.9), mat('oven', color=(0.35, 0.36, 0.38), rough=0.3, metal=0.6), name='oven')
    quad((-1.9, -2.59, 1.05), (-0.7, -2.59, 1.05), (-0.7, -2.59, 1.35), (-1.9, -2.59, 1.35), mat('ovenmouth', color=(1, 0.5, 0.2), emit=(1.0, 0.45, 0.15), emit_k=6.0), name='ovenmouth')
    for k, (txt, fg, bg) in enumerate((('PLAIN SLICE  2.75', (250, 250, 240), (30, 30, 30)), ('PEPPERONI  3.50', (250, 250, 240), (30, 30, 30)), ('GARLIC KNOTS', (250, 220, 80), (30, 30, 30)))):
        quad((0.3, -3.44, 2.3 - k * 0.32), (2.2, -3.44, 2.3 - k * 0.32), (2.2, -3.44, 2.58 - k * 0.32), (0.3, -3.44, 2.58 - k * 0.32), mat('menu%d' % k, tex=sign_tex(txt, fg, bg), rough=0.5, emit_k=0.8), uv=((1, 0), (0, 0), (0, 1), (1, 1)), name="menu")
    c2 = dict(name='counterman', male=1, age=48, skin='light', weight=0.7, hair='short', hairc=(40, 34, 30), top='tank', topc=(240, 240, 236), legs='slacks', legc=(40, 40, 46), shoes='leather', beard=True)
    h2 = HR.person(c2, 'counterman', subdiv=0); HR.garment(h2, 'tee', (238, 238, 232), sleeve='short')
    h2.rig.location = (0.9, -2.3, 0.0); h2.rig.rotation_euler = (0, 0, -0.4)
    HR.turn(h2, 'upperarm01.R', (0, 1, 0), 40); HR.turn(h2, 'upperarm01.L', (0, 1, 0), -40); HR.turn(h2, 'upperarm01.L', (1, 0, 0), 40); HR.turn(h2, 'lowerarm01.L', (1, 0, 0), 60)
    neon = mat('neon', color=(1, 0.1, 0.1), emit=(1.0, 0.12, 0.1), emit_k=12.0)
    for k in range(5):                                                         # a neon tube sign in the window (letters as bars, our own design)
        box((-0.6 + k * 0.28, 1.4, 1.9), (-0.52 + k * 0.28, 1.42, 2.25), neon, name='neon')
    area((-1.2, -2.0, 1.4), head, 30, (1.0, 0.55, 0.25), 1.0, spread=60)        # the oven's glow on his face
    area((1.4, 1.6, 2.4), head, 70, (1.0, 0.86, 0.7), 0.9, spread=40)          # the shop's warm key
    area((0.0, 1.6, 1.9), head, 12, (1.0, 0.25, 0.25), 1.2)                     # the neon behind the camera
    camera(Vector((-0.55, 1.6, 1.62)), head + Vector((0.03, 0.05, -0.16)), lens=46, focus=head + Vector((0, 0.08, -0.03)), fstop=2.0)
    return h


def _checker(n=64):
    a = np.zeros((n, n, 3), np.float32); yy, xx = np.mgrid[0:n, 0:n]
    a[:] = np.where((((xx // (n // 2)) + (yy // (n // 2))) % 2 == 0)[..., None], np.array((0.82, 0.8, 0.76)), np.array((0.12, 0.12, 0.13)))
    return a


MOMENTS = {'coffee': coffee, 'pizza': pizza}


def main():
    moment, out = sys.argv[1], sys.argv[2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MOMENTS[moment](int(sys.argv[3]) if len(sys.argv) > 3 else 0)
    bpy.context.view_layer.update()
    bpy.context.scene.render.filepath = out; bpy.ops.render.render(write_still=True)
    grade(out)


if __name__ == '__main__':
    main()
