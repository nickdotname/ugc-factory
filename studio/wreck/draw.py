"""One room of `wreck` in Blender's Cycles: python studio/wreck/draw.py RUN.npz steel OUT.mp4 --frames 0,120 | OUT_PREFIX --stills 0,90,200
Real size (538 x 956 of the 1080 x 1920 film), nothing is scaled up. Every place comes from the simulation; the jelly's wobble is a spring on its own speed."""
import math, os, subprocess, sys
import numpy as np, bpy
from mathutils import Vector, Quaternion, Matrix

TW, TH = 538, 956; SPP = int(os.environ.get('CQ_SPP', 12)); W2, TOPZ = 1.2, 2.64
GOLD = (1.0, .56, .10)


def hexc(h): c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; return tuple(((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c) + (1.,)


class G:
    """A small shader builder: n = g('ShaderNodeX', inputs by name; _0, _1 by place)."""
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new('ShaderNodeOutputMaterial')
    def __call__(s, kind, attrs=None, **k):
        n = s.t.nodes.new('ShaderNode' + kind)
        for a, v in (attrs or {}).items(): setattr(n, a, v)
        for a, v in k.items():
            i = n.inputs[int(a[1:])] if a[0] == '_' else n.inputs[a.replace('_', ' ')]
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
            else: i.default_value = v
        return n
    def ramp(s, f, stops):
        n = s('ValToRGB', _0=f); e = n.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for k, (p, c) in enumerate(stops): e[k].position = p; e[k].color = c if len(c) == 4 else (*c, 1)
        return n.outputs[0]
    def mix(s, f, a, b): n = s('MixRGB', _0=f, _1=a, _2=b); return n.outputs[0]
    def math(s, op, a, b=0.): return s('Math', dict(operation=op), _0=a, _1=b).outputs[0]
    def bump(s, h, k, d=.01): return s('Bump', Height=h, Strength=k, Distance=d).outputs[0]
    def end(s, sh): s.t.links.new(sh.outputs[0], s.out.inputs[0]); return s.m


def brick_mat():
    g = G('brick'); oi = g('ObjectInfo'); tc = g('TexCoord'); off = g('VectorMath', dict(operation='ADD'), _0=tc.outputs['Object'], _1=g('CombineXYZ', X=g.math('MULTIPLY', oi.outputs['Random'], 90.), Y=g.math('MULTIPLY', oi.outputs['Random'], 37.)).outputs[0]).outputs[0]
    n1 = g('TexNoise', Vector=off, Scale=5., Detail=6., Roughness=.62).outputs[0]; n2 = g('TexNoise', Vector=off, Scale=38., Detail=5., Roughness=.7).outputs[0]
    tone = g.ramp(oi.outputs['Random'], [(0, hexc('#8f3a22')), (.35, hexc('#b4502c')), (.7, hexc('#c4693f')), (1, hexc('#7a3324'))]); c = g.mix(g.math('MULTIPLY', n1, .55), tone, hexc('#d98f63')); c = g.mix(g.ramp(n2, [(.52, (0, 0, 0)), (.72, (.5, .5, .5))]), c, hexc('#4a2118'))
    # juice: how much of it has been splashed is the object's own colour (red channel), where is the noise
    wet = g('SeparateColor', _0=oi.outputs['Color']).outputs[0]; ws = g('TexNoise', Vector=g('NewGeometry').outputs['Position'], Scale=6.5, Detail=4., Roughness=.6).outputs[0]
    k = g.ramp(g.math('ADD', ws, g.math('SUBTRACT', wet, .62)), [(.49, (0, 0, 0)), (.53, (1, 1, 1))]); c = g.mix(k, c, hexc('#d81f33'))
    h = g.math('ADD', g.math('MULTIPLY', n2, .5), g.math('MULTIPLY', n1, .8))
    return g.end(g('BsdfPrincipled', Base_Color=c, Roughness=g.math('SUBTRACT', .86, g.math('MULTIPLY', k, .66)), Normal=g.bump(h, .75, .012)))


def concrete(name, col, rough=.75, wet=False):
    g = G(name); p = g('NewGeometry').outputs['Position']; n1 = g('TexNoise', Vector=p, Scale=.9, Detail=8., Roughness=.6).outputs[0]; n2 = g('TexNoise', Vector=p, Scale=14., Detail=6., Roughness=.7).outputs[0]
    a = hexc(col); c = g.mix(n1, tuple(x * .55 for x in a[:3]) + (1,), tuple(min(1, x * 1.45) for x in a[:3]) + (1,)); c = g.mix(g.ramp(n2, [(.55, (0, 0, 0)), (.75, (.6, .6, .6))]), c, tuple(x * .4 for x in a[:3]) + (1,))
    r = g.ramp(n1, [(.4, (.16,) * 3), (.62, (.5,) * 3)]) if wet else rough
    return g.end(g('BsdfPrincipled', Base_Color=c, Roughness=r, Normal=g.bump(n2, .25, .01)))


def simple(name, **k): g = G(name); return g.end(g('BsdfPrincipled', **k))


def glow(name, col, power): g = G(name); return g.end(g('Emission', Color=(*col, 1), Strength=power))


def obj(name, mesh, mat, smooth=True, bevel=0, seg=3):
    o = bpy.data.objects.new(name, mesh); bpy.context.scene.collection.objects.link(o)
    if mat and not mesh.materials: mesh.materials.append(mat)
    if bevel: m = o.modifiers.new('b', 'BEVEL'); m.width = bevel; m.segments = seg
    if smooth: mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    return o


def prim(fn, **k): getattr(bpy.ops.mesh, 'primitive_' + fn + '_add')(**k); o = bpy.context.object; me = o.data; bpy.data.objects.remove(o); return me


def box(sx, sy, sz): me = prim('cube', size=1); me.transform(Matrix.Diagonal((sx, sy, sz, 1))); return me


def joined(name, parts):
    """[(mesh, matrix, material)] as one object's mesh"""
    import bmesh
    bm = bmesh.new(); mats = []
    for me, M, mt in parts:
        if mt not in mats: mats.append(mt)
        a = len(bm.faces); t = me.copy(); t.transform(M); bm.from_mesh(t); bm.faces.ensure_lookup_table(); bpy.data.meshes.remove(t)
        for f in bm.faces[a:]: f.material_index = mats.index(mt); f.smooth = True
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); [me.materials.append(m) for m in mats]; return me


def steel(r):
    g = G('steel'); p = g('TexCoord').outputs['Object']; n = g('TexNoise', Vector=p, Scale=7., Detail=9., Roughness=.7).outputs[0]
    m = g.end(g('BsdfPrincipled', Base_Color=(.72, .74, .78, 1), Metallic=1., Roughness=g.ramp(n, [(.38, (.07,) * 3), (.66, (.32,) * 3)]), Normal=g.bump(n, .08, .01)))
    ring = simple('ring', Base_Color=(.2, .2, .22, 1), Metallic=1., Roughness=.35)
    return joined('steel', [(prim('uv_sphere', segments=96, ring_count=48, radius=r), Matrix(), m), (prim('cylinder', radius=.07, depth=.09, vertices=40), Matrix.Translation((0, 0, r + .02)), ring)]), None


def rubber(r):
    q = np.random.default_rng(4); cols = ['#ff2d55', '#ff8a00', '#ffd400', '#19c37d', '#1fa2ff', '#7b4dff', '#ff5fb0', '#f4f1e8']; ms = [simple('band' + c, Base_Color=hexc(c), Roughness=.42) for c in cols]; parts = [(prim('uv_sphere', segments=64, ring_count=32, radius=r * .95), Matrix(), ms[0])]
    for k in range(120):
        t = prim('torus', major_radius=r * q.uniform(.955, .985), minor_radius=r * .034, major_segments=96, minor_segments=8); t.transform(Matrix.Diagonal((1, 1, q.uniform(1.0, 1.9), 1)))
        v = q.normal(size=4); v /= np.linalg.norm(v); parts.append((t, Quaternion(v).to_matrix().to_4x4(), ms[int(q.integers(len(ms)))]))
    return joined('rubber', parts), None


def jelly(r):
    g = G('jelly'); b = g('BsdfPrincipled', Base_Color=(.62, 1.0, .30, 1), Roughness=.06, IOR=1.36, Transmission_Weight=1.0, Coat_Weight=.4, Coat_Roughness=.03); g.t.links.new(b.outputs[0], g.out.inputs[0])
    v = g('VolumeAbsorption', Color=(.18, .95, .16, 1), Density=2.6); g.t.links.new(v.outputs[0], g.out.inputs[1])
    o = obj('jelly', box(2 * r, 2 * r, 2 * r), g.m); m = o.modifiers.new('b', 'BEVEL'); m.width = r * .3; m.segments = 8; return None, o


def melon(r):
    g = G('rind'); p = g('TexCoord').outputs['Object']; s = g('SeparateXYZ', _0=p); a = g('Math', dict(operation='ARCTAN2'), _0=s.outputs[1], _1=s.outputs[0]).outputs[0]
    n = g('TexNoise', Vector=p, Scale=7., Detail=5., Roughness=.6).outputs[0]; w = g('Math', dict(operation='SINE'), _0=g.math('ADD', g.math('MULTIPLY', a, 9.), g.math('MULTIPLY', n, 7.))).outputs[0]
    c = g.ramp(g.math('ADD', g.math('MULTIPLY', w, .5), .5), [(.30, hexc('#9fd06a')), (.46, hexc('#2f7a34')), (.62, hexc('#0f4a22')), (1., hexc('#0a3a1b'))])
    m = g.end(g('BsdfPrincipled', Base_Color=c, Roughness=.22, Coat_Weight=.3)); me = prim('uv_sphere', segments=96, ring_count=48, radius=r); me.transform(Matrix.Diagonal((.96, .96, 1.06, 1)))
    net = simple('hook', Base_Color=(.2, .2, .22, 1), Metallic=1., Roughness=.35); return joined('melon', [(me, Matrix(), m), (prim('cylinder', radius=.05, depth=.12, vertices=32), Matrix.Translation((0, 0, r * 1.06)), net)]), None


def flesh():
    g = G('flesh'); p = g('TexCoord').outputs['Object']; z = g('SeparateXYZ', _0=p).outputs[2]; n = g('TexNoise', Vector=p, Scale=30., Detail=3.).outputs[0]; v = g('TexVoronoi', Vector=p, Scale=13.); seed = g.ramp(v.outputs['Distance'], [(.10, (1, 1, 1)), (.16, (0, 0, 0))])
    c = g.mix(n, hexc('#e01832'), hexc('#ff4a55')); c = g.mix(seed, c, hexc('#160806')); h = g.math('ADD', g.math('MULTIPLY', z, 9.), .5)
    c = g.mix(g.ramp(h, [(.70, (0, 0, 0)), (.76, (1, 1, 1))]), c, hexc('#e9f3c8')); c = g.mix(g.ramp(h, [(.84, (0, 0, 0)), (.86, (1, 1, 1))]), c, hexc('#17602a'))
    return g.end(g('BsdfPrincipled', Base_Color=c, Roughness=.18, Subsurface_Weight=.15, Subsurface_Radius=(.05, .01, .01)))


def keys(o, path, vals, fr, interp='LINEAR'):
    if not o.animation_data: o.animation_data_create(); o.animation_data.action = bpy.data.actions.new(o.name)
    vals = np.asarray(vals, np.float64); vals = vals[:, None] if vals.ndim == 1 else vals; f = np.asarray(fr, np.float64)
    if interp == 'LINEAR' and len(f) > 2:                                              # a key only where it moves
        d = np.abs(np.diff(vals, axis=0)).max(1) > 1e-5; keep = np.ones(len(f), bool); keep[1:-1] = d[:-1] | d[1:]; f, vals = f[keep], vals[keep]
    for i in range(vals.shape[1]):
        c = o.animation_data.action.fcurves.new(path, index=i); c.keyframe_points.add(len(f)); c.keyframe_points.foreach_set('co', np.stack([f, vals[:, i]], 1).ravel()); c.keyframe_points.foreach_set('interpolation', [1 if interp == 'LINEAR' else 0] * len(f)); c.update()
    ad = o.animation_data
    if hasattr(ad, 'action_slot') and ad.action_slot is None and ad.action.slots: ad.action_slot = ad.action.slots[0]      # Blender 4.4 on: without its slot nothing moves


def build(Z, name):
    from sim import THINGS, NCH
    sc = bpy.context.scene; P = Z[f'{name}_pose']; N = len(P); fr = np.arange(N); rows = Z[f'{name}_rows']; vis = Z[f'{name}_vis']; hits = Z[f'{name}_hits']; ch = Z[f'{name}_chunk']; n = len(rows); ph = float(Z['phase_' + name])
    at = lambda t: int(math.ceil(t * 30 - ph - .02))                                   # the first frame at or after a moment of the run
    # the room
    obj('floor', prim('plane', size=60), concrete('floor', '#3d5a63', wet=True)); w = obj('back', prim('plane', size=30), concrete('backwall', '#2b4a55')); w.rotation_euler = (math.pi / 2, 0, 0); w.location = (0, 3.6, 0)
    for s in (-1, 1):
        o = obj('post', box(.4, .5, 3.5), concrete('post', '#c9ccc4', .7), bevel=.025); o.location = (s * (W2 + .21), 0, 1.75)
        o = obj('side', box(6, .4, 9), concrete('side', '#35626d')); o.location = (s * (W2 + .41 + 3), .05, 4.5)
    o = obj('over', box(20, .4, 6), concrete('overw', '#35626d')); o.location = (0, .16, 3.5 + 3)
    # what is behind the wall: a gold room
    o = obj('gold', box(2 * W2 + 2.2, .05, 3.6), glow('gold', (1., .40, .035), 3.4)); o.location = (0, 3.3, 1.85)
    L = bpy.data.lights.new('through', 'AREA'); L.shape = 'RECTANGLE'; L.size, L.size_y = 3.2, 3.2; L.energy = 1100; L.color = (1, .52, .10); o = bpy.data.objects.new('through', L); o.location = (0, 3.0, 2.1); o.rotation_euler = (math.radians(-84), 0, 0); sc.collection.objects.link(o)
    # light on this side
    for loc, e, sz, col in (((-3.6, -4.2, 5.2), 520, 2.6, (1, .95, .88)), ((3.8, -3.4, 3.4), 170, 2.2, (.45, .75, 1.)), ((0, -6.5, 1.2), 60, 4., (.8, .9, 1.))):
        L = bpy.data.lights.new('l', 'AREA'); L.size = sz; L.energy = e; L.color = col; o = bpy.data.objects.new('l', L); o.location = loc; o.rotation_euler = (Vector((0, 0, 1.3)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.10, .22, .30, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .35
    # the wall
    bm = brick_mat(); me = {}
    for i, (x, z, wd_) in enumerate(rows):
        k = round(float(wd_), 3)
        if k not in me: me[k] = box(wd_ - .012, .22, .212)
        o = obj(f'b{i}', me[k], bm, smooth=False, bevel=.012, seg=2); o.rotation_mode = 'QUATERNION'; q = P[:, 1 + i]; keys(o, 'location', q[:, :3], fr); keys(o, 'rotation_quaternion', q[:, 3:], fr); o.color = (0, 0, 0, 1)
        if name == 'melon':
            c = np.zeros((N, 4)); c[:, 3] = 1; a = 0.
            for t, _, hx, hy, hz in hits: d = math.hypot(x - hx, z - hz); a = min(.62, a + .62 * math.exp(-(d / .42) ** 2) + (.12 if d < 1.1 else 0)); c[at(t):, 0] = a
            keys(o, 'color', c, fr, 'CONST')
    # the thing and its chain
    r = THINGS[name]['r']; mesh, o = dict(steel=steel, rubber=rubber, jelly=jelly, melon=melon)[name](r); o = o or obj(name, mesh, None); o.rotation_mode = 'QUATERNION'; B = P[:, 0].copy(); on = vis[:, 0] > .5
    for i in range(1, N):
        if (B[i, 3:] * B[i - 1, 3:]).sum() < 0: B[i, 3:] *= -1
    keys(o, 'location', B[:, :3], fr); keys(o, 'rotation_quaternion', B[:, 3:], fr)
    if name == 'melon': keys(o, 'hide_render', (~on).astype(float), fr, 'CONST')
    if name == 'jelly':                                                                # a soft thing: its own spring, pushed by its change of speed
        v = np.gradient(B[:, 1]) * 30; a = np.gradient(v) * 30; s = u = 0.; S = []
        for f in range(N):
            for _ in range(10): u += ((-a[f] * .9 if abs(a[f]) > 14 else 0) - 420 * s - 6.5 * u) / 300; s = max(-.30, min(.30, s + u / 300))
            S.append(s)
        S = np.array(S); print('jelly wobble', S.min().round(2), S.max().round(2)); keys(o, 'scale', np.stack([1 + S * .5, 1 - S, 1 + S * .5], 1), fr)
    cm = simple('chain', Base_Color=(.30, .31, .34, 1), Metallic=1., Roughness=.3); li = prim('torus', major_radius=.052, minor_radius=.0155, major_segments=20, minor_segments=8); li.transform(Matrix.Diagonal((.72, 1.25, 1, 1)))
    links = [(li, Matrix.Translation((0, 0, .06 + .098 * k)) @ Matrix.Rotation(math.pi / 2 * (k % 2), 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X'), cm) for k in range(46)]
    c = obj('chain', joined('chain', links), None); c.rotation_mode = 'QUATERNION'; pos, rot = [], []
    for f in range(N): d = Vector((vis[f, 1:4] - B[f, :3]).tolist()).normalized(); pos.append(Vector(B[f, :3].tolist()) + d * (r if name != 'jelly' else r * .96)); rot.append(Vector((0, 0, 1)).rotation_difference(d))
    keys(c, 'location', pos, fr); keys(c, 'rotation_quaternion', rot, fr)
    if name == 'melon':
        fm = flesh(); q = np.random.default_rng(5); jm = simple('juice', Base_Color=hexc('#e01530'), Roughness=.05, Transmission_Weight=.35, IOR=1.33); ds = prim('ico_sphere', subdivisions=2, radius=1)
        for k, s in enumerate(ch):
            h = k // NCH
            if h >= len(hits) or at(hits[h][0]) >= N: continue
            f0 = max(0, at(hits[h][0])); o = obj(f'c{k}', box(s[0] * 2, s[1] * 2, s[2] * 2), fm, bevel=.022, seg=3); o.rotation_mode = 'QUATERNION'; Q = P[:, 1 + n + k].copy(); Q[:f0] = Q[f0]; keys(o, 'location', Q[:, :3], fr); keys(o, 'rotation_quaternion', Q[:, 3:], fr); keys(o, 'hide_render', (fr < f0).astype(float), fr, 'CONST')
        for h, (t, _, x, y, z) in enumerate(hits):
            f0 = at(t); m_ = min(45, N - f0)
            if m_ < 3: continue
            for k in range(70):
                a = q.normal(size=3); a /= np.linalg.norm(a); v = a * q.uniform(1.5, 5.5) * [1, .7, 1] + [0, -1.6, 1.2]
                tt = np.arange(m_) / 30.; p = np.array([x, y - .05, z]) + a * .2 + v * tt[:, None] + np.array([0, 0, -4.9]) * tt[:, None] ** 2; low = p[:, 2] < .015
                if low.any(): j = low.argmax(); p[j:] = p[j]; p[j:, 2] = .008
                o = obj('j', ds, jm); o.scale = (q.uniform(.010, .034),) * 3; keys(o, 'location', p, f0 + np.arange(m_)); keys(o, 'hide_render', ((fr < f0) | (fr > f0 + 40)).astype(float), fr, 'CONST')
    # the camera: on the left of the swing, a little above the middle
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; co.location = (-3.55, -6.7, 2.05); tgt = Vector((-.22, -.35, 1.42)); co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler(); cam.sensor_fit = 'HORIZONTAL'; cam.angle = math.radians(29.5); cam.shift_y = .366 if name in ('steel', 'rubber') else -.024      # the upper two leave room for the title
    return N


def setup():
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = SPP; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 5; c.volume_bounces = 0; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = TW, TH, 100; r.fps = 30; r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .45; r.motion_blur_position = 'START'; r.image_settings.file_format = 'PNG'; r.image_settings.compression = 5
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'; sc.view_settings.exposure = float(os.environ.get('CQ_EXPO', .35))


if __name__ == '__main__':
    import time
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); a = sys.argv; Z = np.load(a[1]); bpy.ops.wm.read_factory_settings(use_empty=True); setup(); N = build(Z, a[2]); sc = bpy.context.scene; tmp = os.path.join(os.environ.get('RUNNER_TEMP', '/tmp'), f'wreck_{a[2]}_{os.getpid()}.png'); sc.render.filepath = tmp
    if '--stills' in a:
        for f in a[a.index('--stills') + 1].split(','): t = time.time(); sc.frame_set(int(f)); sc.render.filepath = f'{a[3]}_{a[2]}_{int(f):04d}.png'; bpy.ops.render.render(write_still=True); print(a[2], f, '%.1f s' % (time.time() - t), flush=True)
    else:
        lo, hi = map(int, a[a.index('--frames') + 1].split(',')); hi = min(hi, N)
        ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'png', '-i', '-', '-c:v', 'libx264', '-crf', '8', '-preset', 'medium', '-pix_fmt', 'yuv444p', a[3]], stdin=subprocess.PIPE); t = time.time()
        for f in range(lo, hi):
            sc.frame_set(f); bpy.ops.render.render(write_still=True); ff.stdin.write(open(tmp, 'rb').read())
            if f % 10 == 0: print(a[2], f, '%.1f s a frame' % ((time.time() - t) / (f - lo + 1)), flush=True)
        ff.stdin.close(); ff.wait(); os.remove(tmp)
