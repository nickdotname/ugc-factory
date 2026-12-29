"""The kitchen for "What's really inside a ___?": materials, shapes, the room, the lamps, the knife (Blender, Cycles). setup(scale, spp) first."""
import os, sys
import numpy as np, bpy, mathutils
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
rng = np.random.default_rng(5); unit = lambda v: np.asarray(v, float) / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def rgb(h): c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.; return (*np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4), 1.)
sc = None
def setup(SCALE=100, SPP=32):
    global sc
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = SPP; cy.use_denoising = True; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.max_bounces = 12; cy.transmission_bounces = 12; cy.glossy_bounces = 5; cy.diffuse_bounces = 3; cy.sample_clamp_indirect = 6; cy.caustics_reflective = False; cy.caustics_refractive = False; r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, SCALE; sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.exposure = 0.
    return sc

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



def candy_glass(col='#ff3f86', rough=.04, dens=1.1):
    m = mat('candy', '#ffffff', rough, **{'Transmission Weight': 1., 'IOR': 1.45, 'Coat Weight': .3}); t = m.node_tree; v = t.nodes.new('ShaderNodeVolumeAbsorption'); v.inputs['Color'].default_value = rgb(col); v.inputs['Density'].default_value = dens; t.links.new(v.outputs[0], t.nodes['Material Output'].inputs['Volume']); return m
def grain(c, s, m, seed, holes=9):
    """a broken lump of boiled sugar: flat breaks, sharp edges, bubbles inside and cut open"""
    g = np.random.default_rng(seed); N = unit(g.normal(size=(17, 3))); D = g.uniform(.70, 1.0, 17); P = [(unit(g.normal(size=3)) * g.uniform(.2, .86), g.uniform(.07, .19)) for _ in range(holes)]
    def f(p): d = (p @ N.T.astype('f4') - D.astype('f4')); k = .035; d = k * np.log(np.exp(np.clip(d / k, -60, 60)).sum(-1)); d = d + .010 * nz(p, 9., seed); return np.maximum.reduce([d] + [q - np.linalg.norm(p - np.asarray(a, 'f4'), axis=-1) for a, q in P])
    o = carve('grain', f, (-1.2,) * 3, (1.2,) * 3, .022, m); o.scale = np.broadcast_to(s, 3); o.location = c; o.rotation_euler = g.uniform(-3, 3, 3); return o
