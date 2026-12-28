"""The run built and lit in Blender: python scene.py --frames 0-40 --out DIR [--scale 100 --spp 48]   (or --sim POUR.npz to drop the marbles once).
Lengths are centimetres. Needs bpy 5.x."""
import argparse, math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, bpy, bmesh
from mathutils import Matrix, Vector, Euler, Quaternion
import design as D
from design import T, E8, G, R
FPS = 30
run = D.Run(); rng = np.random.default_rng(4)
S = bpy.context.scene


# ---------------------------------------------------------------- materials
def lin(h): return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))) + (1,)


MATS = {}
def mat(name, f):
    if name not in MATS:
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; f(nt, b); MATS[name] = m
    return MATS[name]


def node(nt, kind, **k):
    n = nt.nodes.new(kind)
    for a, v in k.items():
        if a in n.inputs: n.inputs[a].default_value = v
        else: setattr(n, a, v)
    return n


def grain(nt, stretch=(1, 1, .06), scale=1.6):
    """Wood grain along the object's own z (or whichever way `stretch` is small): (fac, bump height)."""
    co = node(nt, 'ShaderNodeTexCoord'); inf = node(nt, 'ShaderNodeObjectInfo'); mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; add = node(nt, 'ShaderNodeVectorMath', operation='ADD'); mul = node(nt, 'ShaderNodeVectorMath', operation='SCALE'); mul.inputs[3].default_value = 37.
    nt.links.new(inf.outputs['Random'], mul.inputs[0]); nt.links.new(co.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], add.inputs[0]); nt.links.new(mul.outputs[0], add.inputs[1])
    big = node(nt, 'ShaderNodeTexNoise', Scale=scale * .5, Detail=3.); w = node(nt, 'ShaderNodeTexWave', Scale=scale, Distortion=5., Detail=3.); w.inputs['Detail Scale'].default_value = 1.2; fine = node(nt, 'ShaderNodeTexNoise', Scale=scale * 14, Detail=4.)
    for n in (big, w, fine): nt.links.new(add.outputs[0], n.inputs['Vector'])
    m1 = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); m1.inputs[1].default_value = .45; nt.links.new(w.outputs['Fac'], m1.inputs[0]); m0 = node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); m0.inputs[1].default_value = .5; nt.links.new(fine.outputs['Fac'], m0.inputs[0]); nt.links.new(big.outputs['Fac'], m0.inputs[2]); nt.links.new(m0.outputs[0], m1.inputs[2]); return m1.outputs[0]


def bump(nt, b, h, k, dist=.02): n = node(nt, 'ShaderNodeBump', Strength=k, Distance=dist); nt.links.new(h, n.inputs['Height']); nt.links.new(n.outputs[0], b.inputs['Normal'])


def wood(tone='beech', along='z'):
    A, B = {'beech': ('#c98f55', '#e9c08a'), 'pine': ('#d9a35c', '#f2cf94'), 'oak': ('#8a5a30', '#b98350'), 'dark': ('#5a341c', '#8a5732')}[tone]; st = {'x': (.06, 1, 1), 'y': (1, .06, 1), 'z': (1, 1, .06)}[along]
    def f(nt, b):
        g = grain(nt, st); r = node(nt, 'ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .45; r.color_ramp.elements[1].position = 1.15 / 1.3; r.color_ramp.elements[0].color = lin(A); r.color_ramp.elements[1].color = lin(B); nt.links.new(g, r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .42; b.inputs['Coat Weight'].default_value = .35; b.inputs['Coat Roughness'].default_value = .18; bump(nt, b, g, .25)
    return mat('wood-%s-%s' % (tone, along), f)


def paint(col, along='x'):
    """Toy paint on wood: thick, glossy, the grain just showing."""
    def f(nt, b):
        g = grain(nt, {'x': (.06, 1, 1), 'y': (1, .06, 1), 'z': (1, 1, .06)}[along]); c = lin(col); mx = node(nt, 'ShaderNodeMix', data_type='RGBA'); mr = node(nt, 'ShaderNodeMapRange'); mr.inputs[1].default_value = .4; mr.inputs[2].default_value = 1.1; nt.links.new(g, mr.inputs[0]); nt.links.new(mr.outputs[0], mx.inputs['Factor']); mx.inputs[6].default_value = tuple(x * .78 for x in c[:3]) + (1,); mx.inputs[7].default_value = c; nt.links.new(mx.outputs[2], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .38; b.inputs['Coat Weight'].default_value = .7; b.inputs['Coat Roughness'].default_value = .08; bump(nt, b, g, .12)
    return mat('paint-%s-%s' % (col, along), f)


def plastic(col, clear=0., rough=.16):
    def f(nt, b): b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = .5; b.inputs['Coat Roughness'].default_value = .05; b.inputs['Subsurface Weight'].default_value = 0 if clear else .15; b.inputs['Subsurface Radius'].default_value = (.6, .4, .3); b.inputs['Transmission Weight'].default_value = clear; b.inputs['IOR'].default_value = 1.45
    return mat('plastic-%s-%.2f-%.2f' % (col, clear, rough), f)


def metal(col, rough=.16):
    def f(nt, b): b.inputs['Base Color'].default_value = lin(col); b.inputs['Metallic'].default_value = 1; b.inputs['Roughness'].default_value = rough
    return mat('metal-' + col, f)


def cloth(col, col2=None, k=1.):
    def f(nt, b):
        b.inputs['Roughness'].default_value = .95; b.inputs['Base Color'].default_value = lin(col); b.inputs['Sheen Weight'].default_value = .3
        if col2:
            co = node(nt, 'ShaderNodeTexCoord'); w = node(nt, 'ShaderNodeTexWave', Scale=k, bands_direction='X'); r = node(nt, 'ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'; r.color_ramp.elements[1].position = .5; r.color_ramp.elements[0].color = lin(col); r.color_ramp.elements[1].color = lin(col2); nt.links.new(co.outputs['Object'], w.inputs[0]); nt.links.new(w.outputs['Fac'], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Base Color'])
    return mat('cloth-%s-%s-%s' % (col, col2, k), f)


def glass(tint='#ffffff', shadow=.9):
    """Real refraction to look at, a tinted clear shadow for the light (so a marble's shadow is bright in the middle, and there is nothing to denoise)."""
    m = bpy.data.materials.get('glass-' + tint)
    if m: return m
    m = bpy.data.materials.new('glass-' + tint); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = node(nt, 'ShaderNodeOutputMaterial'); g = node(nt, 'ShaderNodeBsdfGlass', IOR=1.5, Roughness=0.); g.inputs['Color'].default_value = lin(tint); t = node(nt, 'ShaderNodeBsdfTransparent'); lw = node(nt, 'ShaderNodeLayerWeight', Blend=.35); mp = node(nt, 'ShaderNodeMapRange'); mp.inputs[1].default_value = 0; mp.inputs[2].default_value = .8; mp.inputs[3].default_value = 1.0; mp.inputs[4].default_value = .12; c = node(nt, 'ShaderNodeMix', data_type='RGBA'); c.inputs[6].default_value = (0, 0, 0, 1); c.inputs[7].default_value = tuple(x * shadow for x in lin(tint)[:3]) + (1,); lp = node(nt, 'ShaderNodeLightPath'); mx = node(nt, 'ShaderNodeMixShader')
    nt.links.new(lw.outputs['Facing'], mp.inputs[0]); nt.links.new(mp.outputs[0], c.inputs[0]); nt.links.new(c.outputs[2], t.inputs[0]); nt.links.new(lp.outputs['Is Shadow Ray'], mx.inputs[0]); nt.links.new(g.outputs[0], mx.inputs[1]); nt.links.new(t.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0]); return m


# ---------------------------------------------------------------- shapes
def obj(name, me, m=None, loc=(0, 0, 0), rot=None, parent=None, smooth=True, solid=False):
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o); o.location = loc
    if rot is not None: o.rotation_mode = 'XYZ'; o.rotation_euler = rot
    if m: (me.materials.append(m) if not me.materials else None)
    if parent: o.parent = parent
    if smooth: me.shade_smooth()
    if solid: SOLID.append(o)
    return o


SOLID = []; CACHE = {}
def box(name, w, d, h, m, loc, rot=None, bev=.18, seg=3, **k):
    """A box with soft edges, centred on loc."""
    key = ('b', round(w, 3), round(d, 3), round(h, 3), bev, m.name)
    if key not in CACHE:
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
        if bev: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bev, .45 * min(w, d, h)), segments=seg, profile=.5, affect='EDGES')
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); me.shade_smooth(); at = me.attributes.new('sharp_face', 'BOOLEAN', 'FACE') if 'sharp_face' not in me.attributes else me.attributes['sharp_face']; big = [p.area > .3 * min(w * d, w * h, d * h) for p in me.polygons]; at.data.foreach_set('value', big); CACHE[key] = me
    return obj(name, CACHE[key], None, loc, rot, smooth=False, **k)


def grid(name, V, m, close_v=False, flip=False, **k):
    """A sheet through V[i][j]."""
    n, q = V.shape[:2]; I = np.arange(n * q).reshape(n, q); J = np.c_[I, I[:, :1]] if close_v else I; f = np.stack([J[:-1, :-1], J[1:, :-1], J[1:, 1:], J[:-1, 1:]], -1).reshape(-1, 4); f = f[:, ::-1] if flip else f
    me = bpy.data.meshes.new(name); me.from_pydata(V.reshape(-1, 3).tolist(), [], f.tolist()); me.update(); return obj(name, me, m, **k)


def lathe(name, prof, m, loc=(0, 0, 0), n=48, **k):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); p = np.array(prof, float); V = np.stack([p[:, None, 0] * np.cos(a), p[:, None, 0] * np.sin(a), np.repeat(p[:, None, 1], n, 1)], -1); return grid(name, V, m, close_v=True, loc=loc, **k)


def curve2(prof, k=6):
    """Round the corners of a profile (Chaikin), so nothing has a knife edge."""
    p = np.array(prof, float)
    for _ in range(2): q = np.empty((2 * len(p), 2)); q[0::2] = np.r_[p[:1], .82 * p[1:] + .18 * np.roll(p, 1, 0)[1:]]; q[1::2] = np.r_[.82 * p[:-1] + .18 * p[1:], p[-1:]]; p = q
    return p


def frames(P, bank=True):
    """Along a track: (forward, side, up) with the lean a rolling ball gives it."""
    d = np.gradient(P, axis=0); f = d / np.linalg.norm(d, axis=1)[:, None]; side = np.cross(f, [0, 0, 1.]); side /= np.linalg.norm(side, axis=1)[:, None]; return f, side, np.cross(side, f)


def ksm(x, k): w = np.ones(k) / k; return np.convolve(np.pad(x, (k // 2, k - 1 - k // 2), 'edge'), w, 'valid')


def resample(t, P, step):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; g = np.linspace(0, s[-1], max(8, int(s[-1] / step))); return g, np.stack([np.interp(g, s, P[:, j]) for j in range(3)], 1), np.interp(g, s, t)


def swept(name, t, P, sec, m, step=.6, lean=None, close=True, caps=True, **k):
    """`sec` [(across, up)] carried along the marble's own path (the path is the middle of the marble)."""
    g, Q, tq = resample(t, P, step); f, side, up = frames(Q); v = np.gradient(g, tq); h = np.unwrap(np.arctan2(f[:, 1], f[:, 0])); kap = np.gradient(h, g); la = v * v * kap / G if lean is None else lean * np.ones(len(g)); la = np.clip(ksm(la, 15), -.9, .9); th = np.arctan(la)      # to the left when it turns left
    sd = side * np.cos(th)[:, None] + up * np.sin(th)[:, None] * 1.; u2 = np.cross(sd, f); sec = np.array(sec, float); V = Q[:, None] + sd[:, None] * sec[None, :, :1] + u2[:, None] * sec[None, :, 1:]; o = grid(name, V, m, close_v=close, **k)
    if caps and close:
        me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); q = len(sec); n = len(Q)
        for r_ in (range(q), range((n - 1) * q, n * q)):
            try: bm.faces.new([bm.verts[i] for i in r_])
            except ValueError: pass
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return o, Q, f, sd, u2, tq


def groove(w=2.35, h=1.55, deep=.35, r=1.45):
    """A square wooden rail with a round groove the marble rides in: its middle is (0, 0), so the bottom of the groove is at -R."""
    a = np.linspace(-1.02, 1.02, 13); arc = [(r * math.sin(x), -R + r - r * math.cos(x)) for x in a]; top = arc[0][1]; e = .16
    return [(-w + e, top), *arc, (w - e, top), (w, top - e), (w, -R - h + e), (w - e, -R - h), (-w + e, -R - h), (-w, -R - h + e), (-w, top - e)][::-1]


def chute(r=2.0, th=.16, a=1.62):
    x = np.linspace(-a, a, 23); q = [(r * math.sin(v), -R + r - r * math.cos(v)) for v in x]; o = [((r + th) * math.sin(v), -R + r - (r + th) * math.cos(v)) for v in x]; return (q + o[::-1])[::-1]


# ---------------------------------------------------------------- things that move: f(t) -> matrix
MOVE = []
def moving(o, f, t0=-1, t1=99): MOVE.append((o, f, t0, t1)); return o


def ring_down(t, at, tau=.12, w=60.): u = t - at; return 0. if u < 0 else math.exp(-u / tau) * math.sin(w * u)


C = ['#e23b2e', '#f08a1d', '#f6c81e', '#3fae49', '#1f9fd0', '#2f5fc4', '#7b48b0', '#e85a9a']
SPOT = []                                                       # things on the floor that a leg must not go through: (x, y, r)


def leg(x, y, z, r=.62, m=None, foot=True):
    m = m or wood('pine', 'z')
    if z < 3: return
    o = lathe('leg', [(.001, 0), (r, 0), (r, z), (.001, z)], m, (x, y, 0), n=20, solid=True)
    if foot: lathe('foot', curve2([(.001, 0), (2.5, 0), (2.5, 1.2), (1.1, 1.6), (.9, 2.4), (.001, 2.4)]), paint(C[int(rng.integers(8))], 'z'), (x, y, 0), n=28)
    return o


def crosses(x, y, z, me=None, gap=2.9):
    """Would a leg here stand in the way of the marble lower down?"""
    p = run.pos; m = p[:, 2] < z - 1.2; d = np.hypot(p[m, 0] - x, p[m, 1] - y); return len(d) and d.min() < gap


# ---------------------------------------------------------------- the run
def bars():
    """Seventeen bars of a wooden xylophone going down like stairs."""
    for i, n in enumerate(range(-6, 17)):
        c = run.c1[i]
        if n < -1: continue
        big = n % 2 == 1; w = 15.0 if big else 12.4; col = C[(n + 1) % 8]; b = box('bar', w, 3.7, 1.15, paint(col, 'x'), (0, 0, 0), bev=.32, seg=4, solid=True); z = c[2] - R - .575; x = c[0]
        def f(t, n=n, x=x, y=c[1], z=z, k=.34 if big else .16): return Matrix.Translation((x, y, z - k * ring_down(t, T(n), .10, 46.))) @ Matrix.Rotation(-.035 * ring_down(t, T(n), .12, 40.), 4, 'X')
        moving(b, f, T(n) - .1, T(n) + .8); b.matrix_world = f(-9)
        for s in (-1, 1):
            q = lathe('pin', curve2([(.001, .95), (.42, .9), (.42, .62), (.001, .6)]), metal('#d9b25a'), (s * (w / 2 - 1.5), 0, 0), n=16, parent=b)
            lathe('felt', [(.001, -.95), (.5, -.95), (.5, -.55), (.001, -.55)], cloth('#e9e2d2'), (s * (w / 2 - 1.5), 0, 0), n=16, parent=b)
    # two stringers under them, and their legs
    a, b_ = run.c1[5], run.c1[22]; v = np.array(b_ - a); L = np.linalg.norm(v); e = math.atan2(-v[2], v[1]); mid = (a + b_) / 2
    for s in (-1, 1): box('stringer', 1.3, L + 5, 2.6, wood('beech', 'y'), (mid[0] + s * 4.9, mid[1], mid[2] - R - 1.15 - 1.65), (-e, 0, 0), bev=.2)
    for q in (.06, .5, .95):
        p = a + v * q
        for s in (-1, 1): leg(p[0] + s * 4.9, p[1], p[2] - 5.2, .8)
        z0 = p[2] - 14 - 10 * q; box('brace', 9.8, .9, 1.6, wood('pine', 'x'), (p[0], p[1], z0), bev=.15)
    # the pipe it comes out of
    p = run.c1[5] + np.array([0, -7.5, 0]); pipe([p + [0, y, z] for y, z in ((0, 3.6), (-9, 3.8), (-20, 4.4), (-40, 7))], '#ff7a12'); leg(p[0], p[1] - 12, p[2] + 1.0, .8)


def crate(C_, n, cols, turn=0.):
    """Another lot, over the bars or beside the cups: it opens on hit n. Built facing +y, then turned round its own front edge."""
    x0, x1, y0, y1, z0, z1 = C_; m = wood('beech', 'x'); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; e = bpy.data.objects.new('crate', None); S.collection.objects.link(e); L = PLACE[C_]; e.location = L[:3]; e.rotation_euler = (0, 0, L[3]); k = dict(parent=e)
    box('floor', x1 - x0 + 2, y1 - y0 + 9, 1., m, (cx, cy + 4.2, z0 - .7), (-.10, 0, 0), bev=.2, solid=True, **k); box('back', x1 - x0 + 2, .8, z1 - z0 + 2, m, (cx, y0 - .4, (z0 + z1) / 2), bev=.2, solid=True, **k)
    for s, x in ((-1, x0), (1, x1)):
        box('side', .8, y1 - y0 + 1, z1 - z0 + 2, paint(cols[s > 0], 'x'), (x + s * .4, cy, (z0 + z1) / 2), bev=.2, solid=True, **k); box('lipside', .8, 9, 3, m, (x + s * .4, y1 + 4.2, z0 + .3), (-.1, 0, 0), bev=.2, solid=True, **k)
        for y in (y0 + 1, y1): p = Matrix.Rotation(L[3], 3, 'Z') @ Vector((x + s * 1.4, y, 0)) + Vector(L[:3]); leg(p.x, p.y, z1 + 1, .8)
    M0 = Matrix.Translation(L[:3]) @ Matrix.Rotation(L[3], 4, 'Z'); gate = box('gate', x1 - x0 - .1, .5, z1 - z0, paint(cols[2], 'x'), (0, 0, 0), bev=.12); f = lambda t: M0 @ Matrix.Translation((cx, y1 + .3, (z0 + z1) / 2 + (0 if t < T(n) else 12.5 * min(1, (t - T(n)) / .14)))); moving(gate, f); gate.matrix_world = f(-1)


CRATE = (-7.2, 7.2, -14., 3., 126., 140.); CRATE2 = (-7.2, 7.2, -13., 3., 81., 94.); PLACE = {CRATE: (0, 0, 0, 0.), CRATE2: (56.5, 80., 0, math.pi / 2)}
def pipe(pts, col, r=3.3):
    from scipy.interpolate import CubicSpline
    q = np.array(pts, float); k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; g = np.linspace(0, k[-1], 60); P = np.stack([CubicSpline(k, q[:, j])(g) for j in range(3)], 1); f, sd, up = frames(P); a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    prof = [(g_, r) for g_ in range(60)]; m = plastic(col, .55, .22); pb = m.node_tree.nodes['Principled BSDF']; pb.inputs['Emission Color'].default_value = lin(col); pb.inputs['Emission Strength'].default_value = .35; V = lambda rr: P[:, None] + rr * (sd[:, None] * np.cos(a)[None, :, None] + up[:, None] * np.sin(a)[None, :, None]); A, B = V(r), V(r + .28); full = np.concatenate([A[::-1], B, A[-1:]]); o = grid('pipe', full, m, close_v=True, solid=False); lip = np.linspace(0, 2 * np.pi, 14); W = np.stack([P[0] + (r + .2 + .38 * math.cos(b)) * (sd[0] * np.cos(a)[:, None] + up[0] * np.sin(a)[:, None]) + f[0] * .38 * math.sin(b) for b in lip]); grid('lip', W, m, close_v=True); return o


def hanger(p, f, sd, up, n, kind, side=1):
    """Something that hangs over the track from an arm at the side, its end just in the marble's way."""
    s = sd * side; hgt = {'spoon': 7.4, 'bell': 6.0, 'block': 5.6}[kind]; base = p + s * 4.2; yaw = math.atan2(f[1], f[0]); zt = p[2] + hgt
    lathe('post', [(.001, 0), (.42, 0), (.42, zt - p[2] + 3.0), (.001, zt - p[2] + 3.0)], wood('beech', 'z'), (base[0], base[1], p[2] - 2.6), n=18); lathe('knob', [(.8 * math.sin(a) + .001, -.8 * math.cos(a)) for a in np.linspace(0, math.pi, 14)], paint(C[n % 8], 'z'), (base[0], base[1], zt + 1.0), n=24)
    arm = box('arm', 5.2, .62, .62, wood('beech', 'x'), (base - s * 2.1) * [1, 1, 0] + np.array([0, 0, zt]), (0, 0, math.atan2(s[1], s[0])), bev=.14); piv = np.array([p[0], p[1], zt - .3]); L = hgt - .3; g = bpy.data.objects.new('hang', None); S.collection.objects.link(g); at = T(n)
    ax = Vector((-f[1], f[0], 0)); om = math.sqrt(G / (L * .8)); amp = min(1.15, 34 / L / om * 1.15); tau = .75
    def m(t, piv=piv, at=at): u = t - at; th = -amp * math.exp(-u / tau) * math.sin(om * u) if u > 0 else 0; return Matrix.Translation(piv) @ Matrix.Rotation(th, 4, ax) @ Matrix.Rotation(yaw + math.pi / 2, 4, 'Z')
    moving(g, m, at - .1, at + 4); st = lathe('string', [(.001, 0), (.05, 0), (.05, .5), (.001, .5)], cloth('#e8dcc0'), n=8, parent=g); low = -(L - .55)                # low: the end of it, .45 into the marble's top
    if kind == 'spoon':
        me = metal('#cfd2d6', .1); k = np.linspace(0, 1, 40); wd = np.where(k < .62, .20 + .16 * np.clip((.16 - k) / .16, 0, 1), .20 + .92 * np.sqrt(np.clip(1 - ((k - .82) / .185) ** 2, 0, 1))); z = low * k; q = np.linspace(-1, 1, 11); cup = np.where(k > .62, .42 * np.clip(1 - ((k - .82) / .19) ** 2, 0, 1), 0); V = np.stack([np.stack([wd * a, cup * (1 - a * a) * 1.0 + .0 * a, z], 1) for a in q], 1); o = grid('spoon', V, me, parent=g); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .1
    elif kind == 'bell':
        h = 3.0; st.scale = (1, 1, 1); st2 = lathe('string', [(.001, 0), (.05, 0), (.05, -low - h), (.001, -low - h)], cloth('#e8dcc0'), (0, 0, low + h), n=8, parent=g); lathe('bell', curve2([(.001, h), (.5, h), (.85, h * .86), (1.0, h * .5), (1.2, h * .2), (1.62, .0), (1.5, .0), (1.05, h * .22), (.86, h * .5), (.7, h * .8), (.001, h * .88)]), metal('#e0aa3e', .12), (0, 0, low), n=40, parent=g)
    else: st.scale = (1, 1, 1); lathe('string', [(.001, 0), (.05, 0), (.05, -low - 2.2), (.001, -low - 2.2)], cloth('#e8dcc0'), (0, 0, low + 2.2), n=8, parent=g); box('clack', 3.0, 1.1, 2.4, paint(C[(n // 2 + 3) % 8], 'x'), (0, 0, low + 1.2), bev=.22, parent=g)


def track_two():
    t, P = run.track2['t'], run.track2['P']; P = np.r_[[P[0] - [0, 1.6, 0]], P]; t = np.r_[t[0] - .07, t]; o, Q, f, sd, up, tq = swept('rail', t, P, groove(), wood('pine', 'y'), solid=True)
    kinds = ['bell', 'spoon', 'bell', 'spoon', 'bell', 'spoon', 'bell', 'spoon']
    for i, n in enumerate(range(17, 33, 2)):
        if n == 17: continue
        j = int(np.searchsorted(tq, T(n))); hanger(Q[j], f[j], sd[j] * [1, 1, 0] / np.linalg.norm(sd[j][:2]), up[j], n, kinds[i], side=-1)
    legs(Q, [.05, .36, .64, .95], 3.2)


def legs(Q, ks, low, r=.8):
    for k in ks:
        for q in (0, 6, -6, 12, -12, 18, -18, 25, -25):
            j = int(np.clip(k * len(Q) + q, 0, len(Q) - 1)); p = Q[j]
            if not crosses(p[0], p[1], p[2]): leg(p[0], p[1], p[2] - low, r); break


def cups():
    """Fifteen things out of the kitchen and the toy box, upside down on a staircase of blocks: one for every eighth."""
    kinds = ['tin', 'glass', 'mug', 'glass', 'drum', 'pot', 'glass', 'mug', 'tin', 'glass', 'pot', 'glass', 'mug', 'tin', 'drum']
    for i, n in enumerate(range(33, 48)):
        c = run.c3[i]; top = c[2] - R; k = kinds[i]; h = {'tin': 5.2, 'glass': 5.6, 'mug': 4.6, 'drum': 4.4, 'pot': 3.4}[k]; col = C[(i * 3 + 1) % 8]; g = bpy.data.objects.new('cup', None); S.collection.objects.link(g); base = top - h
        def f(t, c=c, n=n, b=base, k=.12 if n % 2 else .06): return Matrix.Translation((c[0], c[1], b)) @ Matrix.Rotation(k * .55 * ring_down(t, T(n), .13, 44.), 4, 'X') @ Matrix.Rotation(k * .35 * ring_down(t, T(n) + .01, .16, 36.), 4, 'Y')
        moving(g, f, T(n) - .1, T(n) + 1.); w = 2.75
        if k == 'glass': gl = glass('#d8f4f2' if i % 4 else '#ffd9e6'); lathe('tumbler', curve2([(.001, h), (2.05, h), (2.2, h - .3), (2.72, 0), (2.5, 0), (2.0, h - .75), (.001, h - .75)]), gl, n=56, parent=g, solid=True)
        elif k == 'mug':
            m = plastic(col, 0, .12); lathe('mug', curve2([(.001, h), (2.1, h), (2.35, h - .3), (2.65, .25), (2.7, 0), (2.5, 0), (2.2, h - .5), (.001, h - .5)]), m, n=56, parent=g, solid=True); lathe('rim', [(2.72, 0), (2.8, .12), (2.72, .24), (2.62, .12), (2.72, 0)], paint('#20304a', 'z'), n=56, parent=g); a = np.linspace(-1.4, 1.4, 24); b = np.linspace(0, 2 * np.pi, 12, endpoint=False); V = np.stack([np.stack([2.35 + (1.3 + .28 * np.cos(b)) * math.cos(q) - .1, .28 * np.sin(b) * 1.3, h * .5 + (1.35 + .28 * np.cos(b)) * math.sin(q)], 1) for q in a]); grid('handle', V, m, close_v=True, parent=g)
        elif k == 'tin': lathe('tin', [(.001, h - .1), (2.2, h - .1), (2.3, h), (2.45, h), (2.5, h - .15), *[(2.42 + .06 * math.sin(q * 1.9), h - .3 - q * (h - .6) / 40) for q in range(41)], (2.5, .1), (2.4, 0), (2.3, 0), (2.3, h - .3), (.001, h - .3)], metal('#c9ccd0', .2), n=64, parent=g, solid=True); lathe('label', [(2.5, .9), (2.52, .95), (2.52, h - 1.1), (2.5, h - 1.05)], paint(col, 'z'), n=64, parent=g)
        elif k == 'pot': lathe('pot', curve2([(.001, h), (1.75, h), (2.3, h - .25), (2.75, h - 1.2), (2.85, .4), (3.05, .1), (2.9, 0), (2.6, .3), (2.5, h - 1.2), (.001, h - .4)]), metal('#d98a52', .18), n=64, parent=g, solid=True)
        else:
            lathe('shell', [(.001, .1), (2.95, .1), (2.95, h - .2), (.001, h - .02)], paint(col, 'z'), n=64, parent=g, solid=True); lathe('skin', curve2([(.001, h), (2.8, h - .01), (3.0, h - .2), (3.0, h - .5)]), plastic('#f6efdc', 0, .4), n=64, parent=g)
            for zz in (.35, h - .55): lathe('hoop', [(2.95, zz - .3), (3.15, zz - .3), (3.2, zz), (3.15, zz + .3), (2.95, zz + .3)], paint('#f6c81e', 'z'), n=64, parent=g)
            for q in range(10): a0, a1 = 2 * np.pi * q / 10, 2 * np.pi * (q + .5) / 10; [wire((3.12 * math.cos(x), 3.12 * math.sin(x), .5), (3.12 * math.cos(y), 3.12 * math.sin(y), h - .7), .055, cloth('#f3ead4'), g) for x, y in ((a0, a1), (a0, a1 - 2 * np.pi / 10))]
        b = box('step', 7.4, v3w(), 2.2, wood('beech', 'x') if i % 2 else wood('pine', 'x'), (c[0], c[1], base - 1.1), bev=.2, solid=True)
    a, b_ = run.c3[0], run.c3[14]
    for s in (-1, 1):
        v = b_ - a; box('stringer', 1.2, np.linalg.norm(v) + 5, 2.6, wood('beech', 'y'), ((a + b_) / 2) + [s * 2.8, 0, -R - 4.9 - 3.6], (math.atan2(-v[2], abs(v[1])) * -1 * -1, 0, 0), bev=.2)
        for q in (.04, .5, .93): p = a + v * q; leg(p[0] + s * 2.8, p[1], p[2] - 9.6, .8)


def v3w(): return 6.05


def wire(a, b, r, m, parent=None):
    a, b = Vector(a), Vector(b); d = b - a; o = lathe('wire', [(.001, 0), (r, 0), (r, d.length), (.001, d.length)], m, a, n=8, parent=parent); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y'); return o


def track_four():
    q = run.track4; k = q['S'] < q['cut'] + 2.0; t, P = q['t'], q['P']; i = int(np.argmax(~k)); a = np.r_[[P[0] + [0, 1.6, 0]], P[:i]]; ta = np.r_[t[0] - .05, t[:i]]; o, Q, f, sd, up, tq = swept('chute', ta, a, chute(a=1.2), plastic('#1f8fe0', .62, .2), solid=True)
    legs(Q, [.04, .3, .55, .8], 2.3, .7)
    for n in range(49, 62, 2):
        j = int(np.searchsorted(tq, T(n)))
        if j < len(Q) - 2: hanger(Q[j], f[j], sd[j] * [1, 1, 0] / np.linalg.norm(sd[j][:2]), up[j], n, 'block', side=1)
    t5 = np.r_[t[i - 6:], run.jump['t'][1:]]; P5 = np.r_[P[i - 6:], run.jump['P'][1:]]; o, Q, f, sd, up, tq = swept('rail', t5, P5, groove(), wood('pine', 'y'), step=.35, solid=True)
    for n in (61, 63):
        j = int(np.searchsorted(tq, T(n)))
        if 2 < j < len(Q) - 2: hanger(Q[j], f[j], sd[j], up[j], n, 'bell', side=1)
    c = run.crest; leg(c[0], c[1] + 1, c[2] - 3.4, 1.0); leg(c[0], c[1] - 12, c[2] - 3.8, .8)
    k = int(len(Q) * .72); leg(Q[k][0], Q[k][1], Q[k][2] - 3.3, 1.0)
    # a paper flag at the lip, and little stripes of tape on the rail before it
    l = run.lip; e = Q[-6]; box('tape', 4.9, 1.2, .5, paint('#e23b2e', 'x'), e + up[-6] * -1.85 + f[-6] * .3, (math.atan2(f[-6][2], f[-6][1]), 0, 0), bev=.12)
    for s in (1,): wire(l + np.array([s * 3.0, -1.6, -2.6]), l + np.array([s * 3.0, -1.6, 6.0]), .16, wood('beech', 'z')); V = np.array([[[0, 0, 0], [0, 0, -2.6]], [[1.7 * s, .15, -.7], [1.7 * s, .15, -1.9]], [[3.4 * s, -.1, -1.25], [3.4 * s, -.1, -1.35]]], float); grid('flag', V + l + np.array([s * 3.0, -1.6, 5.9]), cloth('#e23b2e'))


def finish():
    """The button, the stairs of bars, and the tank with everybody else in it."""
    b = run.button; box('plinth', 11, 11, b[2] - 3.2, wood('oak', 'x'), (b[0], b[1], (b[2] - 3.2) / 2), bev=.5, solid=True); lathe('collar', curve2([(.001, 0), (5.0, 0), (5.0, .7), (4.6, 1.0), (4.1, 1.0), (.001, 1.0)]), metal('#d9b25a'), (b[0], b[1], b[2] - 3.2), n=64, solid=True)
    g = lathe('button', curve2([(.001, -1.55), (4.0, -1.55), (4.05, .55), (3.7, .95), (3.1, .8), (1.6, .18), (.001, 0)]), plastic('#ffcf14', 0, .1), n=72); SOLID.append(g)
    def f(t): u = t - T(D.LAND); k = 0 if u < 0 else (.55 * D.smooth(u / .05) + .25 * ring_down(t, T(D.LAND), .08, 50.)); tip = .16 * D.smooth((t - run.tip + .12) / .3); return Matrix.Translation((b[0], b[1], b[2] - R - k)) @ Matrix.Rotation(tip, 4, 'X')
    moving(g, f)
    ex = run.exit_path()[1]; p = ex[np.searchsorted(-ex[:, 1], -(b[1] - 7.2))]; pipe([p + [0, 0, .9], p + [0, -4, -.6], p + [0, -10, -2.7], p + [0, -24, -7.6]], '#ff7a12')
    # the stairs: nine wide bars
    for i in range(9):
        y, z = 95 - 2.6 - i * 3.4, 37 - 1.4 - i * 3.15; box('wide', 40 + i * .9, 3.9, 1.3, paint(C[(8 - i) % 8], 'x'), (22, y, z), (.12, 0, 0), bev=.3, seg=4, solid=True)
    v = np.array([0, 8 * 3.4, 8 * 3.15]); L = np.linalg.norm(v); e = math.atan2(3.15, 3.4)
    for s in (-1, 0, 1): box('stringer', 1.6, L + 6, 2.6, wood('beech', 'y'), (22 + s * 16, 92.4 - 4 * 3.4, 35.6 - 4 * 3.15 - 2.6), (e, 0, 0), bev=.2)
    # the tank
    x0, x1, y0, y1, z0, z1 = TANK; m = glass('#eefaff'); w = .5; wd = wood('beech', 'x')
    box('floor', x1 - x0 + 4, y1 - y0 + 3, 1.4, wd, (22, (y0 + y1) / 2 + .3, z0 - .7), (.05, 0, 0), bev=.3, solid=True)
    for s, x in ((-1, x0), (1, x1)): box('side', w, y1 - y0, z1 - z0, m, (x + s * w / 2, (y0 + y1) / 2, (z0 + z1) / 2), bev=.1, solid=True)
    box('back', x1 - x0 + 2, w, z1 - z0, m, (22, y1 + w / 2, (z0 + z1) / 2), bev=.1, solid=True)
    for x in (x0 - .9, x1 + .9):
        for y in (y0 - .4, y1 + .9): box('corner', 1.7, 1.7, z1 + 1.5, wood('beech', 'z'), (x, y, (z1 + 1.5) / 2), bev=.3, solid=True); lathe('knob', [(1.3 * math.sin(a) + .001, 1.1 - 1.3 * math.cos(a)) for a in np.linspace(0, math.pi, 16)], paint('#f6c81e', 'z'), (x, y, z1 + 1.4), n=28)
    box('top', x1 - x0 + 5, 1.5, 1.7, paint('#2f5fc4', 'x'), (22, y0 - .4, z1 + .6), bev=.3)
    gate = box('gate', x1 - x0 + .2, .55, GATE, glass('#f4fbff'), (0, 0, 0), bev=.12); gb = box('handle', x1 - x0 + .6, 1.1, 1.2, paint('#e23b2e', 'x'), (0, 0, GATE / 2 + .3), bev=.25, parent=gate); lathe('grip', curve2([(.001, 0), (.5, 0), (.5, 1.2), (1.2, 1.7), (1.2, 2.5), (.001, 2.9)]), paint('#f6c81e', 'z'), (0, 0, GATE / 2 + .8), n=28, parent=gate)
    f = lambda t: Matrix.Translation((22, y0 - .3, z0 + GATE / 2 + gate_up(t))); moving(gate, f, -1, 99); gate.matrix_world = f(-1); return gate


TANK = (4., 40., 96., 109., 37., 60.); GATE = 17.
def gate_up(t): u = t - T(D.LAND) - .03; return 0. if u < 0 else 15.5 * min(1., (u / .16)) ** 1.6 if u < .16 else 15.5 - .7 * abs(math.exp(-(u - .16) / .1) * math.sin((u - .16) * 40))


# ---------------------------------------------------------------- the marbles
SW = [('#ff1a08', '#ff7a00', '#ff1a08'), ('#1668e8', '#ffffff', '#57c8ff'), ('#18a04a', '#ffe23a', '#ffffff'), ('#ff9a10', '#ffffff', '#ffd040'), ('#8a3fd8', '#ff8ad0', '#ffffff'), ('#10b0b8', '#ffffff', '#104fa0'), ('#ffd21a', '#ff5a1a', '#ffffff'), ('#e8307a', '#ffffff', '#ffc0dc')]
def marble_kinds():
    """A cat's eye: clear glass and three twisted blades of colour inside."""
    K = []; me = bpy.data.meshes.new('ball'); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(glass())
    for k, cols in enumerate(SW):
        V, F, M = [], [], []; ms = [mat('eye' + c, lambda nt, b, c=c, k=k: (setattr(b.inputs['Base Color'], 'default_value', lin(c)), setattr(b.inputs['Roughness'], 'default_value', .35), setattr(b.inputs['Emission Color'], 'default_value', lin(c)), setattr(b.inputs['Emission Strength'], 'default_value', .55 if k == 0 else .22))) for c in cols]
        for bl in range(3):
            n, q = 22, 7
            for i in range(n):
                z = -1 + 2 * i / (n - 1); w = (.90 if k == 0 else .80) * math.sqrt(max(0, 1 - (z * .98) ** 2)) * .95; a = bl * 2 * np.pi / 3 + z * 1.5
                for j in range(q): r = w * j / (q - 1) + .02; aa = a + .5 * (r ** 2); V.append((r * math.cos(aa), r * math.sin(aa), z * .86))
            o = bl * n * q
            for i in range(n - 1):
                for j in range(q - 1): F.append((o + i * q + j, o + i * q + j + 1, o + (i + 1) * q + j + 1, o + (i + 1) * q + j)); M.append(bl)
        e = bpy.data.meshes.new('eye%d' % k); e.from_pydata(V, [], F); e.update(); [e.materials.append(m) for m in ms]; e.polygons.foreach_set('material_index', M); e.shade_smooth(); K.append(e)
    return me, K


def marble(ball, eye, name='m', r=1.):
    o = bpy.data.objects.new(name, ball); S.collection.objects.link(o); e = bpy.data.objects.new(name + 'e', eye); S.collection.objects.link(e); e.parent = o; o.scale = (r, r, r); o.rotation_mode = 'QUATERNION'; return o


def hero_turn():
    """How it has turned by each step of the clock: rolling as it goes; in the air it keeps the turn it had."""
    p = run.pos; v = np.gradient(p, 1 / D.SR, axis=0); w = np.cross([0, 0, 1.], v) / R; w[:, 2] = 0; dt = 1 / D.SR; q = Quaternion((.8, .3, .4, .33)).normalized(); out = np.empty((len(p), 4)); W = np.zeros(3)
    for i in range(len(p)): W += (w[i] - W) * min(1, dt / .03); a = Vector(W); n = a.length; q = (Quaternion(a / n, n * dt) @ q) if n > 1e-6 else q; out[i] = q
    return out


# ---------------------------------------------------------------- the room
def room():
    wall = mat('wall', lambda nt, b: (setattr(b.inputs['Base Color'], 'default_value', lin('#8fc0d6')), setattr(b.inputs['Roughness'], 'default_value', .9))); wt = paint('#f3efe4', 'x'); X0, X1, Y0, Y1, H = -150, 210, -190, 250, 245
    flat = lambda n, w, h, m, loc, rot: box(n, w, .8, h, m, loc, rot, bev=0)
    flat('wallN', X1 - X0, H, wall, ((X0 + X1) / 2, Y1, H / 2), None); flat('wallS', X1 - X0, H, wall, ((X0 + X1) / 2, Y0, H / 2), None); flat('wallE', Y1 - Y0, H, wall, (X1, (Y0 + Y1) / 2, H / 2), (0, 0, math.pi / 2))
    # the west wall has the window the sun comes through
    wy0, wy1, wz0, wz1 = 20, 215, 80, 236
    for a, b, c, d in ((Y0, wy0, 0, H), (wy1, Y1, 0, H), (wy0, wy1, 0, wz0), (wy0, wy1, wz1, H)): flat('wallW', b - a, d - c, wall, (X0, (a + b) / 2, (c + d) / 2), (0, 0, math.pi / 2))
    for y in (wy0, (wy0 + wy1) / 2, wy1): box('frame', 3, 5, wz1 - wz0, wt, (X0, y, (wz0 + wz1) / 2), bev=.4)
    for z in (wz0, (wz0 + wz1) / 2, wz1): box('frame', 3 if z > wz0 else 9, wy1 - wy0 + 6, 5, wt, (X0, (wy0 + wy1) / 2, z), bev=.4)
    for x0, x1, y, r in ((X0, X1, Y1 - 1, 0), (X0, X1, Y0 + 1, 0)): box('skirting', x1 - x0, 2, 11, wt, ((x0 + x1) / 2, y, 5.5), bev=.5)
    box('skirting', 2, Y1 - Y0, 11, wt, (X1 - 1, (Y0 + Y1) / 2, 5.5), bev=.5)
    # curtains
    for y in (wy0 - 16, wy1 + 16): a = np.linspace(0, 1, 90); V = np.stack([np.stack([X0 + 6 + 3 * np.sin(a * 34) * (1 - .3 * k), y + (a - .5) * 40, np.full(90, 228 - 200 * k)], 1) for k in (0, .5, 1)]); grid('curtain', V, cloth('#f2b63a', '#f7d27a', .12))
    # a bed along the north wall, a shelf of books and toys, a rug's worth of things
    box('bed', 150, 78, 28, wood('pine', 'x'), (108, 205, 22), bev=1.5); box('mattress', 146, 74, 16, cloth('#f4f0e6'), (108, 205, 42), bev=5, seg=5); box('blanket', 104, 79, 18, cloth('#d8412f', '#f3e3c0', .1), (128, 204, 44), bev=5, seg=5); box('pillow', 32, 52, 13, cloth('#fbf7ee'), (52, 205, 56), (0, .1, .1), bev=6, seg=6); box('head', 6, 82, 74, wood('pine', 'z'), (32, 205, 37), bev=2)
    lathe('lampfoot', curve2([(.001, 0), (8, 0), (8, 2), (2, 4), (2, 26), (.001, 26)]), paint('#f6c81e', 'z'), (-6, 226, 52)); lathe('shade', [(13, 74), (8, 96)], mat('shade', lambda nt, b: (setattr(b.inputs['Base Color'], 'default_value', lin('#ffe9bd')), setattr(b.inputs['Emission Color'], 'default_value', lin('#ffcf8a')), setattr(b.inputs['Emission Strength'], 'default_value', 1.6))), (-6, 226, 0)); box('stand', 40, 34, 52, wood('oak', 'x'), (-6, 226, 26), bev=1.2)
    # shelves on the east and on the south wall
    def shelf(x, y, rot, seed, w=110):
        g = np.random.default_rng(seed); e = bpy.data.objects.new('shelf', None); S.collection.objects.link(e); e.location = (x, y, 0); e.rotation_euler = (0, 0, rot); m = wood('pine', 'x')
        for z in (3, 42, 81, 120): box('board', w, 26, 2.4, m, (0, 0, z), bev=.4, parent=e)
        for s in (-1, 1): box('up', 2.4, 26, 122, wood('pine', 'z'), (s * w / 2, 0, 61), bev=.4, parent=e)
        for z in (4.2, 43.2, 82.2):
            u = -w / 2 + 3
            while u < w / 2 - 16:
                if g.random() < .72:
                    for _ in range(int(g.integers(3, 9))):
                        th, h = g.uniform(1.6, 4.6), g.uniform(19, 31)
                        if u + th > w / 2 - 2: break
                        box('book', th, 18, h, paint(['#b8322a', '#2a5a9a', '#e0a020', '#2f7f4a', '#ede4cc', '#6a3a7a', '#d86a2a', '#1d7f8a'][int(g.integers(8))], 'z'), (u + th / 2, -2, z + h / 2), (0, g.choice([0, 0, 0, .06]), 0), bev=.25, parent=e); u += th + .15
                else:
                    r = g.uniform(6, 9.5); c = C[int(g.integers(8))]; kind = int(g.integers(3))
                    if kind == 0: lathe('ballT', [(r * math.sin(a) + .001, r - r * math.cos(a)) for a in np.linspace(0, math.pi, 30)], plastic(c, 0, .3), (u + r, -2, z), parent=e)
                    elif kind == 1: [box('blockT', r, r, r, paint(C[int(g.integers(8))], 'x'), (u + r * .8, -2, z + r * (.5 + q)), (0, 0, g.uniform(-.3, .3)), bev=.5, parent=e) for q in range(3)]
                    else: [lathe('ringT', [(3 + .001, 0), (r * (1 - .16 * q), 0), (r * (1.06 - .16 * q), 1.8), (r * (1 - .16 * q), 3.6), (3.001, 3.6)], plastic(C[q * 2 % 8], 0, .2), (u + r, -2, z + 3.6 * q), parent=e) for q in range(5)]
                    u += 2 * r + 3
                u += 1.5
        return e
    shelf(X1 - 15, 60, -math.pi / 2, 5, 130); shelf(20, Y0 + 15, math.pi, 8, 150); shelf(-95, Y0 + 15, math.pi, 12, 70)
    # pictures: planets, a sailing boat, drawn plainly
    def pic(x, y, z, rot, bg, dots, w=46, h=60):
        e = bpy.data.objects.new('pic', None); S.collection.objects.link(e); e.location = (x, y, z); e.rotation_euler = (0, 0, rot); box('sheet', w, .5, h, paint(bg, 'z'), (0, 0, 0), bev=.1, parent=e)
        for (px, pz, r, c) in dots: o = lathe('dot', [(.001, 0), (r, 0), (r, .2), (.001, .2)], paint(c, 'z'), (px, -.35, pz), (n := 40), parent=e, rot=(math.pi / 2, 0, 0))
    pic(-60, Y1 - 1, 128, 0, '#1c2a5a', [(-8, 8, 11, '#f0a020'), (12, -10, 6, '#d8503a'), (13, 18, 3.5, '#dfe6ee'), (-12, -19, 4.5, '#4fb0d8')]); pic(100, Y1 - 1, 140, 0, '#f3ead2', [(0, 2, 15, '#e23b2e'), (0, 2, 10, '#f3ead2'), (0, 2, 5, '#2f5fc4')], 54, 54); pic(X1 - 1, -60, 135, -math.pi / 2, '#f6d24a', [(-6, 0, 12, '#1f9fd0'), (9, 12, 6, '#e23b2e'), (10, -14, 5, '#3fae49')], 60, 48); pic(-40, Y0 + 1, 160, math.pi, '#cfe8c8', [(0, 0, 13, '#f08a1d'), (0, 0, 7, '#f6c81e')], 44, 50)
    # on the carpet
    for x, y, r, c, s in ((-46, 22, .3, 0, 9), (-55, 28, .9, 2, 9), (-49, 25, .5, 4, 9), (92, 38, .2, 1, 9), (99, 47, 1.1, 3, 9), (84, -40, .4, 5, 9), (-32, 150, .2, 6, 9), (74, 128, .7, 0, 9), (66, 140, .1, 2, 9)): box('blockF', s, s, s, paint(C[c], 'x'), (x, y, s / 2 + (9 if (x, y) == (-49, 25) else 0)), (0, 0, r), bev=.7, seg=4, solid=False)
    lathe('ballF', [(13 * math.sin(a) + .001, 13 - 13 * math.cos(a)) for a in np.linspace(0, math.pi, 40)], plastic('#e8402c', 0, .3), (-62, 92, 0)); lathe('ballstripe', [(13.03 * math.sin(a) + .001, 13 - 13.03 * math.cos(a)) for a in np.linspace(1.3, 1.84, 12)], plastic('#fbf3dc', 0, .3), (-62, 92, 0))
    car = bpy.data.objects.new('car', None); S.collection.objects.link(car); car.location = (80, 4, 0); car.rotation_euler = (0, 0, 2.2); box('body', 22, 10, 5, paint('#1f9fd0', 'x'), (0, 0, 5.5), bev=1.6, seg=5, parent=car); box('cab', 11, 9, 5, paint('#1f9fd0', 'x'), (-1.5, 0, 10), bev=1.8, seg=5, parent=car)
    for x in (-6.5, 6.5):
        for y in (-5.4, 5.4): lathe('wheel', curve2([(.001, -1.2), (3, -1.2), (3.3, -.6), (3.3, .6), (3, 1.2), (.001, 1.2)]), paint('#f6c81e', 'z'), (x, y, 3.3), rot=(math.pi / 2, 0, 0), parent=car)
    for i, (x, y, a) in enumerate(((-30, -28, .4), (-26, -36, 1.3), (-36, -34, 2.2), (70, 84, .8), (76, 88, 1.9))): e = lathe('crayon', curve2([(.001, 0), (.7, 0), (.7, 9), (.2, 10.5), (.001, 10.6)]), paint(C[(i * 3) % 8], 'z'), (x, y, .9), n=20, rot=(math.pi / 2, 0, a))
    carpet(X0, X1, Y0, Y1)


def carpet(X0, X1, Y0, Y1):
    col = '#f4e8d0'; m = mat('pile', lambda nt, b: pile(nt, b, col)); fl = box('ground', X1 - X0, Y1 - Y0, 1, mat('under', lambda nt, b: (setattr(b.inputs['Base Color'], 'default_value', lin('#e6d5b4')), setattr(b.inputs['Roughness'], 'default_value', 1.))), ((X0 + X1) / 2, (Y0 + Y1) / 2, -.75), bev=0, solid=True)
    g = np.random.default_rng(2); s = 24; n = 15000; V, F = [], []; c = g.uniform(0, s, (n // 12, 2)); k = 0
    for i in range(n):
        x, y = c[i % len(c)] + g.normal(0, .16, 2); h = g.uniform(.75, 1.25); a, ln = g.uniform(0, 6.283), g.uniform(.1, .55); w = .06; dx, dy = math.cos(a), math.sin(a); px, py = -dy * w, dx * w; tx, ty = x + dx * ln, y + dy * ln; mx, my = x + dx * ln * .3, y + dy * ln * .3; V += [(x - px, y - py, -.3), (x + px, y + py, -.3), (mx - px, my - py, h * .55), (mx + px, my + py, h * .55), (tx, ty, h)]; F += [(k, k + 1, k + 3, k + 2), (k + 2, k + 3, k + 4)]; k += 5
    me = bpy.data.meshes.new('pile'); me.from_pydata(V, [], F); me.update(); me.materials.append(m); nx, ny = int((X1 - X0) / s), int((Y1 - Y0) / s)
    for i in range(nx):
        for j in range(ny): o = bpy.data.objects.new('pile', me); S.collection.objects.link(o); q = int(g.integers(4)); o.location = (X0 + (i + .5) * s, Y0 + (j + .5) * s, 0); o.rotation_euler = (0, 0, q * math.pi / 2); o.location -= Vector(Matrix.Rotation(q * math.pi / 2, 3, 'Z') @ Vector((s / 2, s / 2, 0)))


def pile(nt, b, col):
    ge = node(nt, 'ShaderNodeNewGeometry'); no = node(nt, 'ShaderNodeTexNoise', Scale=.05, Detail=3.); r = node(nt, 'ShaderNodeValToRGB'); c = lin(col); r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .35, .65; r.color_ramp.elements[0].color = tuple(x * .86 for x in c[:3]) + (1,); r.color_ramp.elements[1].color = tuple(min(1, x * 1.12) for x in c[:3]) + (1,); nt.links.new(ge.outputs['Position'], no.inputs['Vector']); nt.links.new(no.outputs['Fac'], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .85; b.inputs['Sheen Weight'].default_value = .4


def lights():
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 11.; sun.angle = math.radians(1.1); sun.color = (1, .87, .68); o = bpy.data.objects.new('sun', sun); S.collection.objects.link(o); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((.86, -.30, -.40)).to_track_quat('-Z', 'Y')
    def area(loc, to, w, h, e, col): l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = w, h; l.energy = e; l.color = col; q = bpy.data.objects.new('a', l); S.collection.objects.link(q); q.location = loc; q.rotation_mode = 'QUATERNION'; q.rotation_quaternion = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y'); return q
    area((-146, 120, 150), (40, 40, 40), 150, 125, 200000, (.80, .90, 1.0)); area((30, 30, 240), (30, 30, 0), 260, 300, 230000, (1, .96, .9))
    w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .87, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .7


# ---------------------------------------------------------------- the camera
def gauss(x, sig): k = int(sig * D.SR * 3); w = np.exp(-.5 * (np.arange(-k, k + 1) / (sig * D.SR)) ** 2); w /= w.sum(); return np.stack([np.convolve(np.pad(x[:, j], k, 'edge'), w, 'valid') for j in range(x.shape[1])], 1)


def camera_path():
    """Close behind the marble all the way; pulled back and up when the gate opens; down again after it at the end."""
    t = run.clock; p = run.pos.copy(); m = t > T(D.LAND); p[m] = np.where(t[m, None] < run.tip, run.button, p[m]); q = gauss(p, .15); slow = gauss(p, .30); d = np.gradient(slow, axis=0); d[:, 2] = 0; sp = np.linalg.norm(d, axis=1) * D.SR
    h = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); i0 = np.searchsorted(t, T(69.5)); i1 = np.searchsorted(t, run.tip + .1); h[i0:i1] = h[i0] ; h[i1:] = np.pi * 1.5 + 2 * np.pi * np.round((h[i0] - np.pi / 2) / 2 / np.pi) if False else h[i1:]; h = gauss(h[:, None], .16)[:, 0]
    K = lambda *k: D.keys(t / E8, k); back = K((-6, 12.5), (3, 14), (10, 16), (17, 19), (24, 21), (33, 21), (46, 19), (51, 13), (58, 12), (62, 9), (66, 11), (69, 18), (71, 24), (103, 24)); up = K((-6, 5.0), (-.6, 5.6), (4, 8.6), (16, 11), (19, 14), (30, 14.5), (34, 12), (46, 12), (50, 8.5), (58, 9), (62, 8), (65, 6.5), (69, 9), (71, 12), (103, 12)); sd = K((-6, 0), (0, 0), (6, -3.2), (14, -2), (20, 7), (31, 6), (38, 5), (45, 0), (49, -13), (56, -15), (60, -14), (64, -11), (67, -9), (69, -6), (71, -6), (103, -6)); ahead = K((-6, 6), (17, 7), (33, 6), (48, 4), (62, 5), (66, 7), (69, 11), (71, 12), (103, 6)); drop = K((-6, 0), (4, -1.2), (62, -1), (69, -4), (71, -6), (103, 0))
    f = np.stack([np.cos(h), np.sin(h), 0 * h], 1); s = np.stack([np.sin(h), -np.cos(h), 0 * h], 1); cam = q - f * back[:, None] + s * sd[:, None] + np.stack([0 * up, 0 * up, up], 1); at = q + f * ahead[:, None] + np.stack([0 * up, 0 * up, drop], 1); foc = np.linalg.norm(p - cam, axis=1)
    # round the blue spiral: not behind it (that spins the room), but in one slow half circle outside it
    n = t / E8; hc = np.stack([D.keys(n, [(a_, v[j]) for a_, v in ((47, (46, 26, 73)), (50, (34, 24, 71)), (53, (19, 18, 67)), (56, (13.5, 6, 62)), (59, (12, -4, 57)), (63, (11, -4, 54)))]) for j in range(3)], 1); mid = np.array([33., run.track4['P'][-1][1] - 14., 0]); mid[1] = run.track4['P'][:, 1].min() + 11; ha = np.stack([.5 * q[:, 0] + .5 * mid[0], .5 * q[:, 1] + .5 * mid[1], q[:, 2] - 1.5], 1); k3 = (D.smooth((n - 46.5) / 3.5) * (1 - D.smooth((n - 59.) / 3.5)))[:, None]; cam = cam * (1 - k3) + hc * k3; at = at * (1 - k3) + ha * k3; foc = np.linalg.norm(p - cam, axis=1)
    # the pour: a crane shot
    n = t / E8; W = lambda *k: np.stack([D.keys(n, [(a, v[j]) for a, v in k]) for j in range(3)], 1); wc = W((71, (12, 34, 40)), (74, (11, 12, 58)), (78, (17, -12, 82)), (81.5, (18, 2, 132)), (86, (18, 8, 126)), (89.5, (24, 22, 112)), (93, (25, 18, 90)), (96, (30, 24, 58)), (98, (36, 46, 40)), (99.8, (34, 64, 30)), (101.3, (25, 74, 24)), (102.5, (22, 75, 22)), (103.6, (22, 74, 20))); wa = W((71, (22, 74, 14)), (74, (22, 80, 26)), (78, (21, 72, 34)), (81.5, (-8, 62, 92)), (86, (-4, 64, 86)), (89.5, (45, 72, 72)), (93, (43, 62, 54)), (96, (24, 62, 20)), (98, (22, 61, 14)), (99.8, (22, 60, 13)), (101.3, (22, 58, 12)), (102.5, (22, 52, 10)), (103.6, (22, 44, 7)))
    k = D.smooth((n - 70.6) / 1.8)[:, None]; cam = cam * (1 - k) + wc * k; at = at * (1 - k) + wa * k; far = np.linalg.norm(wa - wc, axis=1); foc = foc * (1 - k[:, 0]) + far * k[:, 0]; e = D.smooth((n - 97) / 2)
    # in the end it goes round behind the marble and follows it down the pipe
    hp = run.pos; he = gauss(hp, .05); tail = he + np.array([0, 9.5, 3.8]); e2 = D.smooth((n - 100.4) / 2.2)[:, None]; cam = cam * (1 - e2) + tail * e2; at = at * (1 - e2) + (he + [0, -9, -2.6]) * e2; foc = foc * (1 - e2[:, 0]) + np.linalg.norm(hp - cam, axis=1) * e2[:, 0]
    fst = K((-6, .09), (60, .10), (70, .13), (74, .3), (96, .3), (101, .08), (103, .07)); lens = K((-6, 30), (12, 29), (20, 24), (60, 24), (66, 27), (70, 25), (80, 27), (96, 27), (101, 24), (103, 24)); return dict(cam=gauss(cam, .05), at=gauss(at, .05), foc=foc, fst=fst, lens=lens)


# ---------------------------------------------------------------- keys
def fcurves(o, ad=None):
    if not o.animation_data: o.animation_data_create()
    a = bpy.data.actions.new(o.name); o.animation_data.action = a; sl = a.slots.new(id_type=o.id_type, name=o.name); o.animation_data.action_slot = sl; ly = a.layers.new('l'); st = ly.strips.new(type='KEYFRAME'); return st.channelbag(sl, ensure=True).fcurves


def put(o, path, F, X, bag=None):
    bag = bag or fcurves(o); X = np.asarray(X, float); X = X[:, None] if X.ndim == 1 else X
    for j in range(X.shape[1]): c = bag.new(path, index=j); c.keyframe_points.add(len(F)); c.keyframe_points.foreach_set('co', np.stack([F, X[:, j]], 1).ravel()); c.keyframe_points.foreach_set('interpolation', np.ones(len(F), int)); c.update()
    return bag


def animate(f0, f1, hero, sim=False):
    sub = 1 / 8; F = np.arange(f0 - 1.5, f1 + 1.5 + sub, sub); t = F / FPS; q = hero_turn(); idx = np.clip(np.searchsorted(run.clock, t), 0, len(run.clock) - 1); b = put(hero, 'location', F, run.P(t)); Q = q[idx].copy()
    for i in range(1, len(Q)): Q[i] *= 1 if Q[i] @ Q[i - 1] >= 0 else -1
    put(hero, 'rotation_quaternion', F, Q, b); F2 = np.arange(f0 - 1.5, f1 + 2, .25)
    for o, f, a, z in MOVE:
        o.rotation_mode = 'QUATERNION'
        if not sim and (f1 / FPS < a - .1 or f0 / FPS > z + .1): o.matrix_world = f(f0 / FPS); continue
        M = [f(x / FPS) for x in F2]; b = put(o, 'location', F2, [m.to_translation() for m in M]); qq = np.array([m.to_quaternion() for m in M])
        for i in range(1, len(qq)): qq[i] *= 1 if qq[i] @ qq[i - 1] >= 0 else -1
        put(o, 'rotation_quaternion', F2, qq, b)


def pour_place():
    g = np.random.default_rng(7); P = []; a = 2 * PR + .06
    for (x0, x1, y0, y1, z0, z1), top in ((TANK, 21.), (CRATE, 12.), (CRATE2, 11.)):
        pl = PLACE.get((x0, x1, y0, y1, z0, z1), (0, 0, 0, 0)); c_, s_ = math.cos(pl[3]), math.sin(pl[3])
        for k, z in enumerate(np.arange(z0 + PR + .9, z0 + top, a)):
            for y in np.arange(y0 + PR + .1, y1 - PR - .05, a):
                for x in np.arange(x0 + PR + .1, x1 - PR - .05, a): P.append((c_ * x - s_ * y + pl[0] + g.uniform(-.02, .02), s_ * x + c_ * y + pl[1] + g.uniform(-.02, .02), z))
    return np.array(P)


PR = 1.2                                          # their size
def simulate(out):
    """The marbles in the tank settle, the gate goes up, and Bullet does the rest."""
    ball, eyes = marble_kinds(); bpy.ops.rigidbody.world_add(); W = S.rigidbody_world; W.substeps_per_frame = 40; W.solver_iterations = 24; S.gravity = (0, 0, -G); settle = 45; st = int(math.floor(T(D.LAND) * FPS)) - settle; n = int((D.END - D.LAND) * E8 * FPS) + 14; S.frame_start = 1; W.point_cache.frame_start = 1; W.point_cache.frame_end = settle + n + 4; S.frame_end = settle + n + 4
    def rb(o, kind, shape, kin=False): bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.rigidbody.object_add(type=kind); b = o.rigid_body; b.collision_shape = shape; b.friction = .25; b.restitution = .55; b.use_margin = True; b.collision_margin = .02; b.kinematic = kin; return b
    gates = [o for o in S.objects if o.name.startswith('gate')]; hero = marble(ball, eyes[0], 'hero')
    off = st                                                  # sim frame 1 = film frame st
    for o, f, a, z in MOVE:
        if o in gates or o.name.startswith('button'): F = np.arange(0, settle + n + 6, .25); M = [f((x - 1 + off) / FPS) for x in F]; o.rotation_mode = 'QUATERNION'; b = put(o, 'location', F, [m.to_translation() for m in M]); put(o, 'rotation_quaternion', F, [m.to_quaternion() for m in M], b)
    F = np.arange(0, settle + n + 6, .25); put(hero, 'location', F, run.P((F - 1 + off) / FPS)); rb(hero, 'PASSIVE', 'SPHERE', True); [rb(o, 'PASSIVE', 'BOX', True) for o in gates]
    for o in [x for x in SOLID if not x.name.startswith('ground')]: rb(o, 'PASSIVE', 'BOX' if len(o.data.vertices) < 400 and o.name.split('.')[0] in ('floor', 'side', 'back', 'corner', 'wide', 'plinth', 'step', 'bar', 'lipside') else 'MESH', o.name.startswith('button'))
    x0, x1, y0, y1, z0, z1 = TANK; pass
    slab = box('slab', 1500, 1500, 30, wood(), (22, 40, -15), bev=0); rb(slab, 'PASSIVE', 'BOX').friction = 1.
    P = pour_place(); L = []; print('marbles', len(P))
    for i, p in enumerate(P): o = bpy.data.objects.new('p', ball); S.collection.objects.link(o); o.location = p; o.scale = (PR,) * 3; o.rotation_mode = 'QUATERNION'; b = rb(o, 'ACTIVE', 'SPHERE'); b.mass = 1; b.linear_damping = .3; b.angular_damping = .8; b.friction = .2; b.restitution = .62; L.append(o)
    bpy.context.view_layer.update(); A = np.empty((settle + n, len(L), 7), np.float32)
    for f in range(1, settle + n + 1):
        S.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        for i, o in enumerate(L): m = o.evaluated_get(dg).matrix_world; A[f - 1, i, :3] = m.to_translation(); A[f - 1, i, 3:] = m.to_quaternion()
        if f % 20 == 0: print('sim', f, 'lowest %.1f' % A[f - 1, :, 2].min(), 'over the bars', int((A[f - 1, :, 2] > 100).sum()), flush=True)
    np.savez_compressed(out, A=A.astype(np.float16), first=settle, off=off)


def pour(f0, f1, ball, eyes):
    p = os.path.join(HERE, 'pour.npz')
    if not os.path.exists(p): return
    Z = np.load(p); A = Z['A'].astype(float); off = int(Z['off']); g = np.random.default_rng(3); kind = g.integers(1, len(eyes), A.shape[1]); F = np.arange(f0 - 2, f1 + 3); i = np.clip(F - off, int(Z['first']) - 12, len(A) - 1); still = i[-1] <= int(Z['first']) - 12
    for j in range(A.shape[1]):
        o = marble(ball, eyes[kind[j]], 'p', PR); X = A[i, j]
        if still or np.ptp(X[:, :3], 0).max() < .003: o.location = X[0, :3]; o.rotation_quaternion = X[0, 3:]; continue
        q = X[:, 3:].copy()
        for a in range(1, len(q)): q[a] *= 1 if q[a] @ q[a - 1] >= 0 else -1
        b = put(o, 'location', F, X[:, :3]); put(o, 'rotation_quaternion', F, q, b)


def build():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    bars(); crate(CRATE, 80, ('#e23b2e', '#2f5fc4', '#f6c81e')); crate(CRATE2, 87, ('#3fae49', '#f08a1d', '#1f9fd0')); track_two(); cups(); track_four(); finish(); room(); lights()


def setup(scale, spp):
    S.render.engine = 'CYCLES'; c = S.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 14; c.diffuse_bounces = 3; c.glossy_bounces = 5; c.transmission_bounces = 12; c.transparent_max_bounces = 16; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6; c.blur_glossy = .5
    S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 1080, 1920, scale; S.render.fps = FPS; S.render.use_motion_blur = True; S.render.motion_blur_shutter = .5; S.render.motion_blur_position = 'CENTER'; S.render.use_persistent_data = True; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = EXPO; S.render.image_settings.file_format = 'JPEG'; S.render.image_settings.quality = 97


EXPO = -.2
def hidden():
    """Which frames have something between the lens and the marble (no drawing: rays)."""
    CP = camera_path(); out = []
    for o in list(S.objects):
        if o.name.startswith(('pile', 'eye')): bpy.data.objects.remove(o)
    for f in range(0, 660, 3):
        t = f / FPS
        for o, g, a, z in MOVE: o.matrix_world = g(t)
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); i = min(np.searchsorted(run.clock, t), len(run.clock) - 1); c, p = Vector(CP['cam'][i]), Vector(run.pos[i]); up = (0, .7, -.5); bad = []
        for dz in up: q = p + Vector((0, 0, dz)); d = q - c; h, l, n, x, ob, m = S.ray_cast(dg, c, d.normalized(), distance=d.length - 1.0); bad += [ob.name] if h else []
        if len(bad) > 1: out.append('%d(%.1f):%s' % (f, t / E8, bad[0]))
    print('@@ hidden', len(out), ' '.join(out))


def main():
    a = argparse.ArgumentParser(); a.add_argument('--frames', default='0'); a.add_argument('--out', default='/tmp/mf/out'); a.add_argument('--scale', type=int, default=100); a.add_argument('--spp', type=int, default=48); a.add_argument('--sim'); q = a.parse_args(); build()
    if q.sim == 'hidden': hidden(); return
    if q.sim: simulate(q.sim); return
    if '-' in q.frames: x, y = map(int, q.frames.split('-')); fr = list(range(x, y))
    else: fr = [int(x) for x in q.frames.split(',')]
    setup(q.scale, q.spp); os.makedirs(q.out, exist_ok=True); cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); S.collection.objects.link(cam); S.camera = cam; cam.rotation_mode = 'QUATERNION'; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.clip_start = .3; cd.clip_end = 2000; cd.dof.use_dof = True; CP = camera_path(); ball, eyes = marble_kinds(); hero = marble(ball, eyes[0], 'hero')
    groups = [fr] if '-' in q.frames else [[x] for x in fr]; made = []
    for gr in groups:
        for o in made: [bpy.data.objects.remove(x) for x in [*o.children, o]]
        before = set(bpy.data.objects); pour(gr[0], gr[-1], ball, eyes); made = [o for o in set(bpy.data.objects) - before if o.parent is None]
        animate(gr[0], gr[-1], hero); F = np.arange(gr[0] - 1.5, gr[-1] + 2, .25); ix = np.clip(np.searchsorted(run.clock, F / FPS), 0, len(run.clock) - 1); C_, A_ = CP['cam'][ix], CP['at'][ix]; qs = np.array([(Vector(b) - Vector(c)).to_track_quat('-Z', 'Y') for c, b in zip(C_, A_)])
        for i in range(1, len(qs)): qs[i] *= 1 if qs[i] @ qs[i - 1] >= 0 else -1
        b = put(cam, 'location', F, C_); put(cam, 'rotation_quaternion', F, qs, b); b = put(cd, 'lens', F, CP['lens'][ix]); put(cd, 'dof.focus_distance', F, CP['foc'][ix], b); put(cd, 'dof.aperture_fstop', F, CP['fst'][ix], b)
        for f in gr:
            S.frame_set(f); S.render.filepath = os.path.join(q.out, 'f%04d.jpg' % f); bpy.ops.render.render(write_still=True); print('@@', f, flush=True)


if __name__ == '__main__': main()
