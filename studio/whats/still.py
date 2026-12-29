"""Full-size stills for "What's really inside a ___?" (Blender, Cycles). python studio/whats/still.py NAME OUT.png [--scale 40] [--spp 64]
NAME: candy0 candy1 candy2 ice0 ice1 ice2 pearl0 pearl1 pearl2 phone0 phone1 phone2"""
import os, sys
import numpy as np, bpy, mathutils
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
NAME, OUT = sys.argv[1], sys.argv[2]; opt = lambda k, d: int(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d; SCALE, SPP = opt('--scale', 100), opt('--spp', 64)
rng = np.random.default_rng(5); unit = lambda v: np.asarray(v, float) / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def rgb(h): c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.; return (*np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4), 1.)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = SPP; cy.use_denoising = True; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.max_bounces = 12; cy.transmission_bounces = 12; cy.glossy_bounces = 5; cy.diffuse_bounces = 3; cy.sample_clamp_indirect = 6; cy.caustics_reflective = False; cy.caustics_refractive = False; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, SCALE; sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.exposure = 0.

# ---- materials -----------------------------------------------------------------------------------------------------
def mat(name, col='#ffffff', rough=.3, **kw):
    """a Principled material; kw: its sockets by name; bump=(scale, strength, detail) adds a grain, mottle=(colour, scale) a second colour in patches"""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = rgb(col); b.inputs['Roughness'].default_value = rough; bump, mott, film = kw.pop('bump', None), kw.pop('mottle', None), kw.pop('film', None)
    for k, v in kw.items(): b.inputs[k].default_value = v
    co = t.nodes.new('ShaderNodeTexCoord')
    if mott: n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = mott[1]; n.inputs['Detail'].default_value = 5; t.links.new(co.outputs['Object'], n.inputs['Vector']); q = t.nodes.new('ShaderNodeValToRGB'); q.color_ramp.elements[0].position, q.color_ramp.elements[1].position = .42, .62; q.color_ramp.elements[0].color, q.color_ramp.elements[1].color = rgb(col), rgb(mott[0]); t.links.new(n.outputs[0], q.inputs[0]); t.links.new(q.outputs[0], b.inputs['Base Color'])
    if bump:
        last = None
        for s, k, d in (bump if isinstance(bump, list) else [bump]):
            n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = d; t.links.new(co.outputs['Object'], n.inputs['Vector']); u = t.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = k; u.inputs['Distance'].default_value = .05; t.links.new(n.outputs[0], u.inputs['Height'])
            if last: t.links.new(last.outputs[0], u.inputs['Normal'])
            last = u
        t.links.new(last.outputs[0], b.inputs['Normal'])
    if film:                                                    # colours of a thin layer, turning with the angle (a pearl, a chip)
        w = t.nodes.new('ShaderNodeLayerWeight'); w.inputs['Blend'].default_value = .45; n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = film[1]; t.links.new(co.outputs['Object'], n.inputs['Vector']); a = t.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = film[2]; t.links.new(n.outputs[0], a.inputs[0]); t.links.new(w.outputs['Facing'], a.inputs[2]); q = t.nodes.new('ShaderNodeValToRGB'); e = q.color_ramp; cs = film[0]
        while len(e.elements) < len(cs): e.elements.new(.5)
        for i, c in enumerate(cs): e.elements[i].position = i / (len(cs) - 1); e.elements[i].color = rgb(c)
        t.links.new(a.outputs[0], q.inputs[0]); t.links.new(q.outputs[0], b.inputs['Base Color'])
    return m


def mesh(name, V, F, m, smooth=True):
    V, F = np.asarray(V, 'f4'), np.asarray(F, 'i4'); me = bpy.data.meshes.new(name); k = F.shape[1]; me.vertices.add(len(V)); me.loops.add(F.size); me.polygons.add(len(F)); me.vertices.foreach_set('co', V.ravel()); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.foreach_set('loop_start', np.arange(0, F.size, k, dtype='i4')); me.polygons.foreach_set('loop_total', np.full(len(F), k, 'i4')); me.polygons.foreach_set('use_smooth', np.full(len(F), smooth)); me.update(calc_edges=True); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    for q in (m if isinstance(m, list) else [m]): me.materials.append(q)
    return o
_US = {}
def _sphere(seg):
    if seg not in _US:
        import bmesh; b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=6 if seg > 100 else 5 if seg > 40 else 4 if seg > 24 else 3, radius=1.); b.verts.ensure_lookup_table(); _US[seg] = (np.array([v.co[:] for v in b.verts]), np.array([[v.index for v in f.verts] for f in b.faces])); b.free()
    return _US[seg]
def ball(c, rad, m, seg=64): V, F = _sphere(seg); o = mesh('ball', V, F, m); o.location = c; o.scale = np.broadcast_to(rad, 3); return o
def balls(P, m, seg=20):
    """many balls as one thing: P = [(centre, radius)]"""
    V, F = _sphere(seg); n = len(V); return mesh('balls', np.concatenate([V * r_ + np.asarray(c) for c, r_ in P]), np.concatenate([F + i * n for i in range(len(P))]), m) if P else None
def box(c, h, m, bev=.04, rot=(0, 0, 0), seg=3):
    x, y, z = h; me = bpy.data.meshes.new('box'); me.from_pydata([(a * x, b * y, d * z) for d in (-1, 1) for b in (-1, 1) for a in (-1, 1)], [], [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]); o = bpy.data.objects.new('box', me); sc.collection.objects.link(o); o.location = c; o.rotation_euler = rot; b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = seg; me.polygons.foreach_set('use_smooth', [True] * 6); o.modifiers.new('w', 'WEIGHTED_NORMAL'); me.materials.append(m); return o
def rod(a, b, rad, m): a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; bpy.ops.mesh.primitive_cylinder_add(radius=rad, depth=np.linalg.norm(d), vertices=32, location=(a + b) / 2); o = bpy.context.object; o.rotation_euler = mathutils.Vector(d).to_track_quat('Z', 'Y').to_euler(); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); o.data.materials.append(m); return o
def carve(name, f, lo, hi, step, m, pick=None):
    """the surface of a distance function; pick(points) -> material number"""
    from skimage.measure import marching_cubes
    ax = [np.arange(a, b + step, step, 'f4') for a, b in zip(lo, hi)]; p = np.stack(np.meshgrid(*ax, indexing='ij'), -1); V, F, _, _ = marching_cubes(f(p), 0., spacing=(step,) * 3); V = V + np.asarray(lo, 'f4'); o = mesh(name, V, F, m)
    if pick is not None: o.data.polygons.foreach_set('material_index', pick(V[F].mean(1)).astype('i4'))
    return o
rbox = lambda p, h, q: (lambda d: np.linalg.norm(np.maximum(d, 0), axis=-1) + np.minimum(d.max(-1), 0) - q)(np.abs(p) - (np.asarray(h, 'f4') - q))
smax = lambda a, b, k: -(lambda h: (-b) + ((-a) - (-b)) * h - k * h * (1 - h))(np.clip(.5 + .5 * ((-b) - (-a)) / k, 0, 1))
def nz(p, f, s=0.): x, y, z = p[..., 0] * f, p[..., 1] * f, p[..., 2] * f; return (np.sin(1.7 * x + 2.3 * np.sin(1.1 * y + s) + s) + np.sin(2.1 * y + 1.9 * np.sin(1.3 * z + 2 * s) + 1.3) + np.sin(1.9 * z + 2.1 * np.sin(1.2 * x - s) + 2.1)) / 3
def pack(n, lo, hi, box_, grow=1.02, tries=6000):
    """balls of mixed sizes that do not touch, some of them through the cut faces"""
    P = []
    for i in range(tries):
        q = lo + (hi - lo) * (1 - i / tries) ** 2.2; c = rng.uniform(-box_, box_, 3)
        if all(np.linalg.norm(c - a) > (q + b) * grow for a, b in P): P.append((c, q))
        if len(P) >= n: break
    return P


# ---- the kitchen: a board, a wall of one colour, lamps, the knife ----------------------------------------------------
def stage(col, board='#fff4e2', dark=1.):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = tuple(.45 * a + .55 for a in rgb(col)[:3]) + (1,); w.node_tree.nodes['Background'].inputs[1].default_value = .62 * dark
    a = np.linspace(0, np.pi / 2, 24); q = np.concatenate([[[-14., -.42]], np.stack([7 + 5 * np.sin(a), -.42 + 5 * (1 - np.cos(a))], 1), [[12., 22.]]]); V = [(x, y, z) for x in (-30, 30) for y, z in q]; n = len(q); W = mesh('wall', V, [[i, i + 1, n + i + 1, n + i] for i in range(n - 1)], mat('wall', col, .75)); W.rotation_euler = (0, 0, AZ)
    if board: bpy.ops.mesh.primitive_cylinder_add(radius=2.62, depth=.34, vertices=160, location=(0, 0, -.19)); o = bpy.context.object; b = o.modifiers.new('b', 'BEVEL'); b.width = .10; b.segments = 6; b.limit_method = 'ANGLE'; o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); o.modifiers.new('w', 'WEIGHTED_NORMAL'); o.data.materials.append(mat('board', board, .22, **{'Coat Weight': .6, 'Coat Roughness': .08}))
def lamp(p, at, e, s, c=(1, 1, 1), sy=None):
    l = bpy.data.lights.new('l', 'AREA'); l.energy, l.size, l.color = e, s, c
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    o = bpy.data.objects.new('l', l); o.location = p; o.rotation_euler = (mathutils.Vector(at) - mathutils.Vector(p)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); o.visible_camera = False
def lamps(k=1.): lamp((-4.6, -2.2, 6.2), (0, 0, .8), 620 * k, 3., (1., .96, .90)); lamp((5.2, .5, 3.4), (0, 0, 1.), 300 * k, 1.2, (.92, .96, 1.), 4.5); lamp((.5, 5.2, 4.8), (0, 0, 1.), 420 * k, 4., (1., .97, .94), 1.2); lamp((2.5, -7.5, 2.6), (0, 0, 1.), 120 * k, 4.)
AZ = -.66
def camera(z=1.05, d=9.6, fov=31., el=.36, fstop=5.6, focus=None):
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; at = np.array([0, 0, z]); e = at + d * np.array([np.sin(AZ) * np.cos(el), -np.cos(AZ) * np.cos(el), np.sin(el)]); c.location = e; c.rotation_euler = (mathutils.Vector(at) - mathutils.Vector(e)).to_track_quat('-Z', 'Y').to_euler(); c.data.sensor_fit = 'VERTICAL'; c.data.angle = np.radians(fov); c.data.dof.use_dof = True; c.data.dof.focus_distance = focus or d - 1.; c.data.dof.aperture_fstop = fstop
def knife(z=2.25, tilt=-.10):
    os.environ.setdefault('PYOPENGL_PLATFORM', 'egl'); from inside import draw
    K, F = draw.knife_mesh(); o = mesh('knife', K[:, :3], F, [mat('steel', '#dfe3ea', .16, Metallic=1.), mat('handle', '#241712', .28, **{'Coat Weight': .7}), mat('brass', '#e3b25a', .2, Metallic=1.)]); k = K[F].mean(1); o.data.polygons.foreach_set('material_index', np.where(k[:, 9] > .5, np.where(k[:, 8] < .4, 2, 0), 1).astype('i4')); o.location = (0, -.15, z); o.rotation_euler = (tilt, 0, 0); p = np.array([0, 0, z + .5]); q = p + 6.5 * np.array([-.58, .74, -.33]); lamp(tuple(q + [0, 0, 1.5]), tuple(p), 105, 3.4, (1., .98, .96), 1.5); return o          # a white card where the blade looks, so that steel is steel


# ---- the things ----------------------------------------------------------------------------------------------------
def candy_glass(col='#ff3f86', rough=.04, dens=1.1):
    m = mat('candy', '#ffffff', rough, **{'Transmission Weight': 1., 'IOR': 1.45, 'Coat Weight': .3}); t = m.node_tree; v = t.nodes.new('ShaderNodeVolumeAbsorption'); v.inputs['Color'].default_value = rgb(col); v.inputs['Density'].default_value = dens; t.links.new(v.outputs[0], t.nodes['Material Output'].inputs['Volume']); return m
def grain(c, s, m, seed, holes=9):
    """a broken lump of boiled sugar: flat breaks, sharp edges, bubbles inside and cut open"""
    g = np.random.default_rng(seed); N = unit(g.normal(size=(17, 3))); D = g.uniform(.70, 1.0, 17); P = [(unit(g.normal(size=3)) * g.uniform(.2, .86), g.uniform(.07, .19)) for _ in range(holes)]
    def f(p): d = (p @ N.T.astype('f4') - D.astype('f4')); k = .035; d = k * np.log(np.exp(np.clip(d / k, -60, 60)).sum(-1)); d = d + .010 * nz(p, 9., seed); return np.maximum.reduce([d] + [q - np.linalg.norm(p - np.asarray(a, 'f4'), axis=-1) for a, q in P])
    o = carve('grain', f, (-1.2,) * 3, (1.2,) * 3, .022, m); o.scale = np.broadcast_to(s, 3); o.location = c; o.rotation_euler = g.uniform(-3, 3, 3); return o


def candy0():
    stage('#ff9a3c', '#fff2dc'); m = candy_glass('#ff2f7d', .05, .85); grain((0, 0, 1.18), 1.30, m, 4, 16); ms = [m, candy_glass('#8a35ff', .05, 1.6), candy_glass('#19b8ff', .05, 1.6), candy_glass('#a5e000', .05, 1.6)]
    for i, (x, y, s) in enumerate(((-1.75, -.55, .26), (-1.25, -1.45, .20), (1.35, -1.35, .24), (1.95, -.35, .30), (.15, -2.0, .17), (-2.1, .5, .22), (1.2, 1.7, .28), (-.6, -1.75, .13), (.75, -1.8, .12))): grain((x, y, s * .72), s, ms[i % 4], 20 + i, 3)
    lamps(1.1); camera(2.0, d=11.2); knife(2.72)


def candy1():                                                   # 3 cuts: a cube of it, full of bubbles
    stage('#12a594', '#eafff8'); H = 1.2; P = pack(11, .26, .60, 1.08, 1.10); f = lambda p: np.maximum.reduce([rbox(p, (H, H, H), .07)] + [q - np.linalg.norm(p - np.asarray(a, 'f4'), axis=-1) for a, q in P]); o = carve('cube', f, (-1.27,) * 3, (1.27,) * 3, .017, candy_glass('#ff1f74', .03, .85)); o.location = (0, 0, H); lamps(1.25); lamp((1.2, 2.8, 1.6), (0, 0, 1.2), 170, 1.8, (1., .80, .86)); camera(2.2, d=12.8); knife(3.0)


def candy2():                                                   # 4 cuts: one bubble cut open, and the gas that was in it (its molecules drawn far too big, and the picture says so)
    stage('#5b45ff', '#efeaff'); H = 1.2; g = np.random.default_rng(8); C = np.array([-.42, -.52, .30], 'f4'); R = .94; f = lambda p: np.maximum.reduce([rbox(p, (H, H, H), .07), R - np.linalg.norm(p - C, axis=-1)] + [q - np.linalg.norm(p - np.float32(a), axis=-1) for a, q in (((.85, .7, -.75), .22), ((.75, -.95, -.85), .17), ((-.9, .8, -.7), .20), ((.9, .1, .95), .15))]); m = candy_glass('#ff2f7d', .03, .75); o = carve('shell', f, (-1.3,) * 3, (1.3,) * 3, .02, m); o.location = (0, 0, H); red, blk = mat('O', '#ff4030', .14, **{'Coat Weight': .9}), mat('C', '#262b38', .18, **{'Coat Weight': .9}); mid = C + [0, 0, H]; out = unit(np.array([-.50, -.66, .56])); A, B, P = [], [], []
    for i in range(4000):
        far = len(P) > 58; d = unit(out + g.normal(0, .34, 3)) if far else unit(g.normal(size=3)); p = mid + d * (g.uniform(1.0, 2.75) if far else (R - .17) * g.random() ** .35); k = .125
        if len(P) >= 92: break
        if any(np.linalg.norm(p - q) < .29 for q in P) or p[2] < .14: continue
        P.append(p); a = unit(d * .4 + g.normal(0, .7, 3)); B.append((p, k * .86)); A += [(p + a * k * 1.18, k * .80), (p - a * k * 1.18, k * .80)]
    balls(A, red, 32); balls(B, blk, 32)
    for i in range(12): d = unit(out + g.normal(0, .6, 3)); grain(mid + d * g.uniform(1.3, 2.5), g.uniform(.05, .13), m, 60 + i, 1)
    lamps(1.1); lamp(tuple(mid + [.2, 1.2, .9]), tuple(mid), 70, .8, (1., .7, .85)); camera(2.1, d=12.8, fstop=9.)


def ice0():
    from scipy.ndimage import gaussian_filter as gf, map_coordinates
    stage('#ff5f86', '#fffaf0'); st = .0165; g = np.random.default_rng(14); lo, hi = np.array([-1.65, -1.65, -1.06]), np.array([1.65, 1.65, 1.40]); shp = tuple(np.ceil((hi - lo) / st).astype(int) + 1)
    def field(sx, sy, sz): a = gf(g.normal(size=shp).astype('f4'), (sx / st, sy / st, sz / st), mode='wrap'); return a / a.std()
    big, drag, tear, fine = field(.24, .24, .20), field(.20, .20, .032), field(.062, .062, .036), field(.026, .026, .022)
    def f(p):
        k = np.linalg.norm(p * np.float32([1, 1, 1.05]), axis=-1); z = p[..., 2]; rr = np.hypot(p[..., 0], p[..., 1]); side = np.clip(1.25 - np.abs(z) * 1.1, 0, 1); ball_ = k - 1.10 + .028 * big - side * .026 * np.abs(drag) - .017 * np.minimum(np.abs(tear), 1.6) * np.sign(tear) - .0075 * fine
        lump = np.hypot(np.maximum(np.abs(rr - 1.05) - .13, 0), (z + .84) * 1.0) - (.17 + .060 * big + .028 * tear + .010 * fine); h = np.clip(.5 + .5 * (lump - ball_) / .07, 0, 1); d = lump + (ball_ - lump) * h - .07 * h * (1 - h); return np.maximum(d, -(z + .985))          # a scoop: dragged ridges round the side, torn small, a ragged foot where it was pressed
    m = mat('berry', '#ff86a2', .36, **{'Subsurface Weight': .22, 'Subsurface Radius': (.22, .10, .07), 'Subsurface Scale': .35, 'Coat Weight': .35, 'Coat Roughness': .22}, mottle=('#ffb4c4', 2.4), bump=[(120., .30, 5)]); ax = [lo[i] + st * np.arange(shp[i]) for i in range(3)]; from skimage.measure import marching_cubes; p = np.stack(np.meshgrid(*[a.astype('f4') for a in ax], indexing='ij'), -1); V, F, _, _ = marching_cubes(f(p), 0., spacing=(st,) * 3); o = mesh('scoop', V + lo, F, m); o.location = (0, 0, .985); red = mat('fruit', '#b3001f', .12, **{'Subsurface Weight': .35, 'Subsurface Radius': (.15, .02, .02), 'Subsurface Scale': .3, 'Coat Weight': 1., 'Coat Roughness': .04}, bump=(9., .5, 4)); syr = mat('juice', '#d0103a', .06, **{'Coat Weight': 1., 'Subsurface Weight': .3, 'Subsurface Radius': (.2, .03, .03)})
    for i in range(46):                                        # pieces of strawberry, half sunk in
        d = unit(g.normal(size=3) + [-.35, -.55, .35])
        if d[2] < -.5: continue
        q = g.uniform(.05, .15); N = unit(g.normal(size=(9, 3))).astype('f4'); D = g.uniform(.55, 1., 9).astype('f4'); fr = lambda p: (lambda e: .10 * np.log(np.exp(np.clip(e / .10, -50, 50)).sum(-1)))(p @ N.T - D); b = carve('bit', lambda p: np.maximum(fr(p), np.linalg.norm(p, axis=-1) - 1.15), (-1.25,) * 3, (1.25,) * 3, .09, red if i % 4 else syr); b.scale = (q, q * g.uniform(.7, 1.3), q * .8); b.location = np.array([0, 0, .985]) + d * [1.09, 1.09, 1.04]; b.rotation_euler = g.uniform(-3, 3, 3)
    lamps(.9); camera(2.05, d=11.2); knife(2.75)


def cream_cube(holes, H, col='#fff0d8', step=.02, soft=.05):
    m = mat('cream', col, .30, **{'Subsurface Weight': .22, 'Subsurface Radius': (.35, .22, .14), 'Subsurface Scale': .4, 'Coat Weight': .5, 'Coat Roughness': .12}, bump=(16., .10, 5))
    def f(p):
        d = rbox(p, (H, H, H), .09)
        for a, q in holes: d = smax(d, q - np.linalg.norm(p - np.asarray(a, 'f4'), axis=-1), soft)
        return d
    o = carve('cream', f, (-H - .06,) * 3, (H + .06,) * 3, step, m); o.location = (0, 0, H); return o


def ice1():                                                     # 10 cuts: the crystals, cut flat with the cream they sit in
    stage('#2f7bff', '#eef6ff'); H = 1.2; g = np.random.default_rng(3); ice = mat('ice', '#c4ecff', .05, **{'IOR': 1.31, 'Coat Weight': .9, 'Coat Roughness': .03, 'Subsurface Weight': .5, 'Subsurface Radius': (.2, .4, .6), 'Subsurface Scale': .5}, bump=(5., .12, 3)); P = pack(24, .24, .60, 1.2, .93); cr = []
    for a, q in P: cr.append((np.float32(a), q, unit(g.normal(size=(12, 3))).astype('f4'), (g.uniform(.80, 1., 12) * q).astype('f4')))
    def one(p, c): a, q, N, D = c; d = (p - a) @ N.T - D; k = .035; return np.maximum(k * np.log(np.exp(np.clip(d / k, -50, 50)).sum(-1)), np.linalg.norm(p - a, axis=-1) - 1.12 * q)
    def cream(p):
        d = rbox(p, (H, H, H), .09)
        for c in cr: d = smax(d, -(one(p, c) - .004), .015)
        return d
    m = mat('cream', '#ffe9c4', .30, **{'Subsurface Weight': .35, 'Subsurface Radius': (.35, .22, .14), 'Subsurface Scale': .3, 'Coat Weight': .5, 'Coat Roughness': .12}, bump=(16., .10, 5)); o = carve('cream', cream, (-1.26,) * 3, (1.26,) * 3, .02, m); o.location = (0, 0, H)
    for i, c in enumerate(cr):
        a, q = c[0], c[1]; lo, hi = np.maximum(a - q * 1.2, -H - .07), np.minimum(a + q * 1.2, H + .07); o = carve('ice%d' % i, lambda p: smax(one(p, c), rbox(p, (H + .025,) * 3, .09), .03), lo, hi, .024, ice); o.location = (0, 0, H)
    lamps(1.1); camera(2.2, d=12.8); knife(3.0)


def ice2():                                                     # 9 cuts: half of it is air
    stage('#ffb526', '#fff8e6'); H = 1.24; P = pack(60, .17, .66, 1.24, 1.02); o = cream_cube(P, H, '#ff7d9c', .018, .04); fat, ice = mat('fat', '#fff3b8', .2, **{'Subsurface Weight': .4, 'Coat Weight': .6}), mat('ice', '#e2f4ff', .06, **{'Transmission Weight': .9, 'IOR': 1.31}); g = np.random.default_rng(6)
    L_ = []
    for a, q in P:                                             # what the bubbles are lined with: drops of fat
        for _ in range(int(150 * q)):
            d = unit(g.normal(size=3)); c = np.array(a) + d * q * .995
            if (np.abs(c) < H - .03).all() and all(np.linalg.norm(c - np.array(b)) > w * .99 for b, w in P if w != q): L_.append((c + [0, 0, H], g.uniform(.018, .040)))
    balls(L_, fat, 12)
    lamps(1.05); lamp((-2.2, -4.5, 1.6), (0, 0, 1.2), 60, 1.); camera(2.25, d=13.); knife(3.1)


PEARL = (['#fbe7ec', '#fff6ee', '#e9f4ec', '#f7d6e4', '#d9e8f7', '#fbe9d2'], 1.3, .28)
def pearl_mat(): return mat('pearl', '#fff2ee', .16, film=PEARL, **{'Subsurface Weight': .25, 'Subsurface Radius': (.3, .2, .2), 'Coat Weight': 1., 'Coat Roughness': .05, 'Specular IOR Level': .7, 'Metallic': .25})
def pearl0():
    stage('#0f8f8a', '#e9fffb'); ball((0, 0, 1.24), 1.24, pearl_mat(), 128)
    for x, y, s in ((-1.75, -.75, .24), (1.45, -1.35, .30), (.1, -1.95, .18), (2.0, .2, .22), (-1.95, .55, .28)): ball((x, y, s), s, pearl_mat(), 64)
    lamps(.95); camera(2.15, d=11.3); knife(2.8)


def pearl1():                                                   # 1 cut: the half, and the ball of mussel shell in it
    stage('#e2447a', '#fff0f4'); R = 1.42; rb = 1.20; n = unit(np.array([-.60, -.79, .10])); o = carve('half', lambda p: smax(np.linalg.norm(p, axis=-1) - R, p @ n.astype('f4'), .03), (-1.5,) * 3, (1.5,) * 3, .024, pearl_mat()); o.location = (.15, .15, R); u = unit(np.cross([0, 0, 1.], n)); v = np.cross(n, u); a, b = 260, 720; q = np.linspace(0, 1, a) * (R - .035); w = np.linspace(0, 2 * np.pi, b, endpoint=False); X, Y = q[:, None] * np.cos(w), q[:, None] * np.sin(w); rr = np.repeat(q[:, None], b, 1); C = lambda h: np.array(rgb(h)[:3]); y = Y + .10 * np.sin(X * 1.6 + .5) + .05 * X; k = (.5 + .5 * np.sin(y * 15 + 1.2 * np.sin(y * 4.3)))[..., None] ** 1.5; c = C('#c99f63') * k + C('#fff3dc') * (1 - k); s2 = (.5 + .5 * np.sin(y * 62))[..., None]; c = c * (.90 + .10 * s2)
    e = np.clip((rr - rb) / (R - rb), 0, 1); ring = np.array([C(h) for h in ('#ffd3df', '#fff4ea', '#d5efe6', '#ffe9cf', '#e6defc')]); f = (e * 13); i = np.floor(f).astype(int) % 5; t = (f % 1)[..., None]; nac = ring[i] * (1 - t ** 4 * .35); g = ((rr > rb - .012) & (rr < rb + .012))[..., None]; c = np.where(rr[..., None] > rb, nac, c); c = np.where(g, C('#7a4526'), c); P = n * .012 + X[..., None] * u + Y[..., None] * v; z = .012 * np.where(rr > rb, np.sin(f * 2 * np.pi) * .5, .4 * np.sin(y * 15)); P = P + z[..., None] * n
    from afterhours import geo; m = mat('cut', '#ffffff', .20, **{'Coat Weight': .9, 'Coat Roughness': .06, 'Subsurface Weight': .12}); d = mesh('face', P.reshape(-1, 3), geo.grid(a, b), m); at = d.data.attributes.new('col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.concatenate([c, np.ones((a, b, 1))], -1).astype('f4').ravel()); x = m.node_tree.nodes.new('ShaderNodeAttribute'); x.attribute_name = 'col'; m.node_tree.links.new(x.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color']); d.location = o.location; lamps(1.); camera(2.35, d=12.3); knife(3.1)


def pearl2():                                                   # 10 cuts: a brick wall
    stage('#5a2fd0', '#f3ecff'); g = np.random.default_rng(12); H = 1.22; rows = 17; th = 2 * H / rows; cs = [('#ffe3ec', .0), ('#fff3e2', .2), ('#dff3ee', .4), ('#e3e6ff', .6), ('#ffd9e8', .8)]; M = [mat('b%d' % i, c, .12, film=(['#ff9ec2', '#ffd9a0', '#c9f2c0', '#9fdcf5', '#c9b2ff', '#ffc2dd'], .8, .5 + k), **{'Coat Weight': 1., 'Coat Roughness': .04, 'Metallic': .30, 'Subsurface Weight': .2}) for i, (c, k) in enumerate(cs)]; glue = mat('glue', '#6b3a1c', .5); top = (rows - 3) * th; box((0, 0, top / 2), (H - .03, H - .03, top / 2 - .004), glue, .02)
    for j in range(rows):                                      # each floor: its own cells round scattered points, cut at the cube's faces, some at the top not laid yet
        z = (j + .5) * th; pts = g.uniform(-H - .5, H + .5, (30, 2))
        for _ in range(6):
            q = g.uniform(-H - .5, H + .5, (2500, 2)); w = ((q[:, None] - pts[None]) ** 2).sum(-1).argmin(1); pts = np.array([q[w == i].mean(0) if (w == i).any() else pts[i] for i in range(len(pts))])
        for i, c in enumerate(pts):
            poly = np.array([[-H, -H], [H, -H], [H, H], [-H, H]], float)
            for k, d in enumerate(pts):
                if k == i or not len(poly): continue
                nrm = d - c; mid = (c + d) / 2 - nrm / np.linalg.norm(nrm) * .014; s = (poly - mid) @ nrm; new = []
                for a in range(len(poly)):
                    b = (a + 1) % len(poly)
                    if s[a] <= 0: new.append(poly[a])
                    if s[a] * s[b] < 0: new.append(poly[a] + (poly[b] - poly[a]) * s[a] / (s[a] - s[b]))
                poly = np.array(new)
            if len(poly) < 3 or (j > rows - 4 and g.random() < (.18, .42, .70)[j - rows + 3]): continue
            n = len(poly); lift = 0.; V = np.concatenate([np.c_[poly, np.full(n, z - th / 2 + .012 + lift)], np.c_[poly, np.full(n, z + th / 2 - .012 + lift)]]); me = bpy.data.meshes.new('t'); me.from_pydata(V.tolist(), [], [list(range(n))[::-1], list(range(n, 2 * n))] + [[a, (a + 1) % n, n + (a + 1) % n, n + a] for a in range(n)]); o = bpy.data.objects.new('t', me); sc.collection.objects.link(o); me.materials.append(M[g.integers(0, 5)]); b = o.modifiers.new('b', 'BEVEL'); b.width = .02; b.segments = 3; me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o.modifiers.new('w', 'WEIGHTED_NORMAL')
    lamps(1.05); camera(2.2, d=12.8); knife(3.05)


def phone0():
    stage('#7b5cff', '#f1edff'); q = bpy.data.objects.new('g', None); sc.collection.objects.link(q); alu = mat('alu', '#ffb48a', .24, Metallic=1.); glass = mat('front', '#050507', .03, **{'Coat Weight': 1.}); parts = [box((0, 0, 0), (.92, .105, 1.92), alu, .10, seg=8)]
    def plate(y, h, w, m, r_=.26): f = lambda p: rbox(p[..., :2], (w, h), r_); import_ = np.linspace(0, 2 * np.pi, 5); a = np.linspace(0, np.pi / 2, 14); pts = np.concatenate([np.stack([sx * (w - r_) + r_ * np.cos(a + k * np.pi / 2), sz * (h - r_) + r_ * np.sin(a + k * np.pi / 2)], 1) for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))]); me = bpy.data.meshes.new('p'); me.from_pydata([(x, y, z) for x, z in pts], [], [list(range(len(pts)))]); o = bpy.data.objects.new('p', me); sc.collection.objects.link(o); me.materials.append(m); return o
    bpy.data.objects.remove(parts[0]); a = np.linspace(0, np.pi / 2, 16); w, h, r_ = .94, 1.95, .28; pts = np.concatenate([np.stack([sx * (w - r_) + r_ * np.cos(a + k * np.pi / 2), sz * (h - r_) + r_ * np.sin(a + k * np.pi / 2)], 1) for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))]); n = len(pts); me = bpy.data.meshes.new('body'); me.from_pydata([(x, y, z) for y in (-.11, .11) for x, z in pts], [], [list(range(n)), list(range(n, 2 * n))[::-1]] + [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)]); o = bpy.data.objects.new('body', me); sc.collection.objects.link(o); me.materials.append(alu); b = o.modifiers.new('b', 'BEVEL'); b.width = .045; b.segments = 6; b.limit_method = 'ANGLE'; me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o.modifiers.new('w', 'WEIGHTED_NORMAL')
    scr = bpy.data.materials.new('screen'); scr.use_nodes = True; t = scr.node_tree; bs = t.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = (0, 0, 0, 1); bs.inputs['Roughness'].default_value = .03; bs.inputs['Coat Weight'].default_value = 1.; c = t.nodes.new('ShaderNodeTexCoord'); wv = t.nodes.new('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = .42; wv.inputs['Distortion'].default_value = 1.1; wv.inputs['Detail'].default_value = 1.; t.links.new(c.outputs['Object'], wv.inputs['Vector']); q_ = t.nodes.new('ShaderNodeValToRGB'); e = q_.color_ramp; [e.elements.new(.5) for _ in range(3)]
    for i, (p_, k) in enumerate(((.30, '#1b0b5e'), (.42, '#ff3d7f'), (.50, '#ffb12b'), (.58, '#19d3c5'), (.70, '#2b2bff'))): e.elements[i].position = p_; e.elements[i].color = rgb(k)
    t.links.new(wv.outputs[0], q_.inputs[0]); t.links.new(q_.outputs[0], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = .85; P_ = [o, plate(-.1135, 1.885, .875, glass, .24), plate(-.1150, 1.835, .825, scr, .20)]; hole = ball((0, -.117, 1.66), (.045, .004, .045), mat('hole', '#020203', .05), 24); P_.append(hole)
    for z, l in ((.75, .22), (.25, .22), (.95, .10)): P_.append(box(((.955 if l > .15 else -.955), 0, z), (.018, .035, l), alu, .015))
    for x in P_: x.parent = q
    q.rotation_euler = (-.16, 0, -.30); q.location = (0, .10, 1.62); q.scale = (.83,) * 3; lamps(.8); camera(2.78, d=12.4); knife(3.52)


def phone1():                                                   # 4 cuts: the chip
    stage('#ff7a2f', '#fff1e4'); g = np.random.default_rng(9); H = 1.45; box((0, 0, .16), (H, H, .16), mat('pcb', '#0c7a4d', .3, **{'Coat Weight': .6}), .03); gold = mat('gold', '#ffc65a', .16, Metallic=1.); film = (['#ff5fa2', '#ffb347', '#e9ff70', '#4fe3c1', '#4aa8ff', '#a36bff', '#ff5fa2'], .5, .9); box((0, 0, .40), (1.22, 1.22, .09), mat('si', '#30343f', .2, Metallic=.8), .015)
    for i in range(-9, 10):
        for s in (-1, 1): box((i * .148, s * 1.36, .335), (.045, .05, .015), gold, .008); box((s * 1.36, i * .148, .335), (.05, .045, .015), gold, .008)
    todo = [(-1.17, -1.17, 1.17, 1.17)]; done = []             # rooms of the city: halved at random, never drawn from a real chip
    while todo:
        a, b, c, d = todo.pop(); w, h = c - a, d - b
        if max(w, h) < .34 or (max(w, h) < .85 and g.random() < .30): done.append((a, b, c, d)); continue
        k = g.uniform(.34, .66)
        if w > h: todo += [(a, b, a + w * k, d), (a + w * k, b, c, d)]
        else: todo += [(a, b, c, b + h * k), (a, b + h * k, c, d)]
    M = [mat('d%d' % i, '#888888', .16, film=(film[0], .7, .55 + .22 * i), Metallic=.85, **{'Coat Weight': .8}) for i in range(5)]
    for a, b, c, d in done:
        m = M[g.integers(0, 5)]; z = .50 + g.uniform(0, .05); box(((a + c) / 2, (b + d) / 2, z), ((c - a) / 2 - .012, (d - b) / 2 - .012, .035), m, .006); n = g.integers(3, 9); ax = g.random() < .5
        for i in range(n): u = (i + .5) / n; box((a + (c - a) * u, (b + d) / 2, z + .04), ((c - a) / n * .30, (d - b) / 2 - .035, .012), m, .003, seg=2) if ax else box(((a + c) / 2, b + (d - b) * u, z + .04), ((c - a) / 2 - .035, (d - b) / n * .30, .012), m, .003, seg=2)
    lamps(1.25); camera(1.55, el=.55, d=12.4); knife(2.2)


def phone2():                                                   # 20 cuts: a wall of switches
    stage('#0e7fd0', '#e8f5ff'); H = 1.22; cop = mat('copper', '#ff9a5c', .18, Metallic=1.); si = mat('silicon', '#4a63ff', .16, **{'Coat Weight': .9, 'Metallic': .2}); gate = mat('gate', '#ffc93a', .2, Metallic=.75); ox = mat('oxide', '#dff6ff', .06, **{'Transmission Weight': .88, 'IOR': 1.3}); via = mat('via', '#c9ced8', .2, Metallic=1.); epi = mat('epi', '#ff3f7a', .2, **{'Coat Weight': .8}); box((0, 0, .20), (H, H, .20), si, .03)
    F = np.linspace(-H + .22, H - .22, 5); G = np.linspace(-H + .40, H - .40, 3)          # fins 27 nm apart, gates 48 nm apart, in a cube 143 nm wide
    for y in F: box((0, y, .62), (H - .01, .062, .26), si, .02)
    box((0, 0, .46), (H - .02, H - .02, .06), ox, .01)
    for x in G:
        box((x, 0, .74), (.125, H - .01, .24), gate, .03); box((x, 0, 1.0), (.105, H - .02, .03), via, .01)
    for x in (-H + .10, (G[0] + G[1]) / 2, (G[1] + G[2]) / 2, H - .10):
        for y in F: box((x, y, .86), (.10, .125, .10), epi, .05, (np.pi / 4 * 0, 0, 0))
        box((x, 0, 1.06), (.06, H - .16, .09), via, .02)
    for i, y in enumerate(np.linspace(-H + .16, H - .16, 6)): box((0, y, 1.40), (H - .01, .10, .10), cop, .025); [rod((x, y, 1.12), (x, y, 1.34), .055, via) for x in ((-H + .10, (G[1] + G[2]) / 2), ((G[0] + G[1]) / 2, H - .10))[i % 2]]
    for i, x in enumerate(np.linspace(-H + .22, H - .22, 4)): box((x, 0, 1.80), (.15, H - .01, .13), cop, .03); [rod((x, y, 1.48), (x, y, 1.70), .07, via) for y in np.linspace(-H + .16, H - .16, 6)[[i, (i + 3) % 6]]]
    for y in (-.62, .62): box((0, y, 2.26), (H - .01, .30, .17), cop, .04); rod((-.5, y, 1.9), (-.5, y, 2.12), .10, via); rod((.55, y, 1.9), (.55, y, 2.12), .10, via)
    lamps(1.1); camera(2.2, el=.32, d=12.8); knife(3.05)


globals()[NAME](); r.filepath = os.path.abspath(OUT); bpy.ops.render.render(write_still=True); print('@@', NAME, 'drawn')
