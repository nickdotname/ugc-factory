"""Stills for a format idea (@glitch.archive.exe, 2026-12-28): a broken picture is a floor of loose blocks, and something small and hungry eats the bad ones.
    python studio/eater/still.py K OUT.png [--spp 96]        K = 1 (it starts), 2 (at work), 3 (the last block)
The picture is NASA's Blue Marble (public domain)."""
import os, sys
import numpy as np, bpy, cv2, mathutils
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..')); from afterhours import geo
K, OUT = int(sys.argv[1]), sys.argv[2]; SPP = int(sys.argv[sys.argv.index('--spp') + 1]) if '--spp' in sys.argv else 96
NX, NY = 45, 80; B = .10                                       # blocks across and down; the size of one
rng = np.random.default_rng(11); lin = lambda c: np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
im = cv2.imread(os.path.join(HERE, '..', 'coverart', 'pictures', 'blue_marble.jpg'))[..., ::-1].astype('f4') / 255; h, w = im.shape[:2]; pic = np.zeros((NY * 24, NX * 24, 3), 'f4') + np.float32([.012, .016, .035]); s = NX * 24 * .98 / w; q = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA); y0 = (pic.shape[0] - q.shape[0]) // 2; x0 = (pic.shape[1] - q.shape[1]) // 2; pic[y0:y0 + q.shape[0], x0:x0 + q.shape[1]] = np.maximum(q, pic[0, 0])
for _ in range(260): cv2.circle(pic, (int(rng.integers(0, pic.shape[1])), int(rng.integers(0, pic.shape[0]))), int(rng.integers(1, 3)), (.75, .8, .95), -1) if (lambda: True)() else None
pic[y0:y0 + q.shape[0], x0:x0 + q.shape[1]] = np.where(q.max(2, keepdims=True) > .06, q, pic[y0:y0 + q.shape[0], x0:x0 + q.shape[1]])
good = pic.reshape(NY, 24, NX, 24, 3).mean((1, 3))[::-1]          # row 0 is the near end
pos = {1: (4.2, 7.2), 2: (24., 27.), 3: (33., 60.)}[K]; yy, xx = np.mgrid[0:NY, 0:NX] + .5; wob = 3.2 * np.sin(xx * .35) + 2. * np.sin(xx * .9 + 1)
bad = {1: np.hypot(xx - pos[0], yy - pos[1]) > 4.2, 2: (yy + wob * .6 > 27 + 5 * np.sign(xx - 24) * (np.abs(xx - 24) > 3.2)) & (np.hypot(xx - 24, yy - 27) > 3.6), 3: (np.abs(xx - 35.5) < .6) & (np.abs(yy - 63.5) < .6)}[K]
# how a file breaks: rows slip sideways, stretches repeat, one colour channel goes its own way
row = np.arange(NY); slip = (rng.integers(-14, 15, NY // 4 + 1)[row // 4]) * (rng.random(NY // 4 + 1)[row // 4] < .7); brk = np.stack([np.roll(good[j], slip[j], 0) for j in range(NY)])
for _ in range(70): j, i, a, b = rng.integers(0, NY - 3), rng.integers(0, NX - 8), rng.integers(1, 4), rng.integers(4, 16); c = [(.95, .05, .55), (.02, .85, .80), (.35, .95, .10), (.98, .80, .05), (.45, .10, .95)][rng.integers(0, 5)]; brk[j:j + a, i:i + b] = .30 * brk[j:j + a, i:i + b] + .70 * np.float32(c)
ch = rng.integers(0, 3, (NY // 5 + 1, NX // 9 + 1)); m = ch[row // 5][:, np.arange(NX) // 9]; brk = np.where((m == 1)[..., None], brk[..., [1, 2, 0]], np.where((m == 2)[..., None], brk[..., [2, 0, 1]], brk)); brk = np.clip(brk * 1.15 + .03, 0, 1)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'; sc.view_settings.exposure = .35


def mat(name, col=None, rough=.35, coat=.5, attr=False, glow=0., sss=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .12
    if attr: a = m.node_tree.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'col'; m.node_tree.links.new(a.outputs['Color'], b.inputs['Base Color']); m.node_tree.links.new(a.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = glow
    else: b.inputs['Base Color'].default_value = (*lin(np.array(col)), 1); b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (.12, .05, .03)
    return m
def mesh(name, V, F, m, col=None, smooth=True, quads=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(int(k) for k in f) for f in F]); me.materials.append(m); me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons)); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    if col is not None: a = me.attributes.new('col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([col, np.ones((len(col), 1))], 1).astype('f4').ravel())
    return o
CV = np.array([(x, y, z) for z in (0, 1) for y in (-.5, .5) for x in (-.5, .5)], float); CF = np.array([(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])
def blocks(name, C, S, R, col, m):
    n = len(C); V = (np.einsum('nij,vj->nvi', R, CV) * 1.) if S is None else np.einsum('nij,nvj->nvi', R, CV[None] * S[:, None]); V = (V + C[:, None]).reshape(-1, 3); F = (CF[None] + 8 * np.arange(n)[:, None, None]).reshape(-1, 4); o = mesh(name, V, F, m, np.repeat(lin(col), 8, 0), False); b = o.modifiers.new('b', 'BEVEL'); b.width = .011; b.segments = 2; o.modifiers.new('n', 'WEIGHTED_NORMAL'); return o
X, Y = (xx - NX / 2) * B, (yy - NY / 2) * B; I = np.repeat(np.eye(3)[None], NX * NY, 0).reshape(NY, NX, 3, 3); M_ = mat('blocks', rough=.32, coat=.35, attr=True, glow=.10)
g = ~bad; n = g.sum(); blocks('good', np.stack([X[g], Y[g], np.full(n, -.10)], 1), np.tile([B * .985, B * .985, .10], (n, 1)), I[g], good[g], M_)
n = bad.sum(); lift = .02 + .16 * rng.random((NY // 2 + 1, NX // 3 + 1))[(yy // 2).astype(int), (xx // 3).astype(int)] + .10 * rng.random((NY, NX)) ** 3; lift = lift + .30 * (rng.random((NY, NX)) < .035); lift = np.where(K == 3, .16, lift); ang = rng.normal(0, .05, (NY, NX, 3)) * (1 if K < 3 else 3); Rm = np.stack([np.array(mathutils.Euler(tuple(a)).to_matrix()) for a in ang[bad]]); blocks('bad', np.stack([X[bad], Y[bad], np.full(n, -.06)], 1), np.stack([np.full(n, B * .96), np.full(n, B * .96), .06 + lift[bad]], 1), Rm, brk[bad], M_)
# ---- the eater -----------------------------------------------------------------------------------------------------
P = np.array([(pos[0] - NX / 2) * B, (pos[1] - NY / 2) * B, 0.]); size = {1: .30, 2: .42, 3: .52}[K]; face = {1: -.15, 2: 2.75, 3: 2.35}[K]          # radius, and which way it looks (0 = up the picture)
wide = {1: .30, 2: .62, 3: .10}[K]                             # how open the mouth is
def body(p):
    e = np.linalg.norm(p / np.array([1.0, .96, .92], 'f4'), axis=-1) - 1.0; y, z = p[..., 1], p[..., 2] + .12; a = np.arctan2(np.abs(z), y); r = np.hypot(y, z); sm = np.float32(p[..., 0] / .86); wd = wide * np.sqrt(np.clip(1 - sm ** 2, 0, 1)); cut = (a - wd) * np.maximum(r, .15); hole = np.linalg.norm((p - np.array([0, .42, -.12], 'f4')) / np.array([.80, .75, .30 + wide * .75], 'f4'), axis=-1) - 1; hole = hole * .4
    mouth = np.maximum(geo.su(cut, hole, .04) if wide > .2 else cut, -(y - .05)); return -geo.su(-e, mouth, .05)
V, F = geo.carve('eater%d' % K, body, (-1.15, -1.15, -1.1), (1.15, 1.15, 1.1), .022); sk, dark = mat('skin', (1., .42, .06), .28, .8, sss=.25), mat('inside', (.42, .03, .10), .4, .3)
Rz = np.array(mathutils.Euler((0, 0, face)).to_matrix()); put = lambda v: (np.asarray(v, float) * size) @ Rz.T + P + [0, 0, size * .98]; N = geo.normals(V, F); ins = (np.linalg.norm(V / [1.0, .96, .92], axis=1) < .955)
fi = ins[F].all(1); mesh('eater', put(V), F[~fi], sk); mesh('mouth', put(V), F[fi], dark)
W_, INK_, T_ = mat('white', (.98, .97, .94), .15, 1.), mat('ink', (.02, .02, .04), .08, 1.), mat('tongue', (.95, .30, .38), .3, .6, sss=.2)
def ball(c, r, m): b = geo.ball(c, r, 40); return mesh('b', put(b.V), b.F, m)
for sx in (-1, 1):
    up = .66 + .10 * (K == 2); ball((sx * .34, .42, up), (.27, .25, .30), W_); gz = {1: (0, .10), 2: (.0, .16), 3: (.05, .02)}[K]; ball((sx * .34 + gz[0] - sx * .03, .42 + .20, up - .02), (.135, .10, .16), INK_); ball((sx * .34 + .05, .72, up + .07), (.045, .03, .045), W_)
    ball((sx * .42, .10, -.98), (.26, .36, .14), mat('foot%d' % sx, (.86, .20, .04), .3, .7))
    if wide > .2: ball((sx * .17, .80 - .10 * wide, .12 + wide * .62), (.13, .07, .15), W_)
    ball((sx * .72, .60, .12), (.13, .06, .09), mat('cheek%d' % sx, (1., .25, .20), .5, .2))
if wide > .2: ball((0, .42, -.38 - wide * .22), (.40, .42, .13), T_)
if K == 2:                                                      # blocks on their way in
    n = 34; u = rng.random(n); a = rng.normal(0, .42, n); d = 1.0 + 2.4 * u; q = np.stack([np.sin(a) * d * (.35 + .6 * u), np.cos(a) * d, -.05 + .75 * np.sin(np.pi * u) + .25 * rng.random(n)], 1); C = put(q); R = np.stack([np.array(mathutils.Euler(tuple(rng.uniform(-3, 3, 3))).to_matrix()) for _ in range(n)]); cs = brk[bad]; cs = cs[np.argsort(-np.ptp(cs, 1))[:400]]; blocks('fly', C, np.tile([.092, .092, .092], (n, 1)), R, cs[rng.integers(0, 400, n)], M_)
if K == 3: ball((.0, .93, -.05), (.05, .03, .05), INK_)
# ---- light and camera ----------------------------------------------------------------------------------------------
w_ = bpy.data.worlds.new('w'); sc.world = w_; w_.use_nodes = True; w_.node_tree.nodes['Background'].inputs[0].default_value = (.10, .13, .22, 1); w_.node_tree.nodes['Background'].inputs[1].default_value = .8
def area(p, at, e, size_, c): l = bpy.data.lights.new('l', 'AREA'); l.energy, l.size, l.color = e, size_, c; o = bpy.data.objects.new('l', l); o.location = p; o.rotation_euler = (mathutils.Vector(at) - mathutils.Vector(p)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
area((-4.5, 3.5, 5.5), (0, 0, 0), 620, 2.2, (1., .93, .82)); area((5, -3, 4), P, 240, 3., (.55, .72, 1.)); area(tuple(P + [1.2, 2.2, 1.8]), P, 60, .8, (1., .85, .7))
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; e, at, fov = {1: ((.0, -4.9, 6.6), (0, -.30, 0), 47), 2: (tuple(P + [-.35, -2.55, 1.75]), tuple(P + [0, .55, .18]), 62), 3: ((.35, -3.6, 8.0), (.05, .25, 0), 47)}[K]; cam.location = e; cam.rotation_euler = (mathutils.Vector(at) - mathutils.Vector(e)).to_track_quat('-Z', 'Y').to_euler(); cam.data.sensor_fit = 'VERTICAL'; cam.data.angle = np.radians(fov); cam.data.dof.use_dof = K == 2; cam.data.dof.focus_distance = float(np.linalg.norm(np.array(e) - P)); cam.data.dof.aperture_fstop = 9.
sc.render.filepath = os.path.abspath(OUT); bpy.ops.render.render(write_still=True); print('still', K, 'broken %.1f%%' % (100 * bad.mean()))
