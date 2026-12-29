"""Blender side of `corners` (bpy 5.x): python scene.py JOB.json. The marimba, the wheel, what breaks off it, the balls; every frame from plan.py.
Everything is keyed frame by frame before the first picture, so Cycles gives real motion blur and any stretch of frames can be drawn on its own."""
import json, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'realkit')]
import bl, tex, plan as P
import bpy, bmesh
from mathutils import Vector
J = json.load(open(sys.argv[1])); BF = J['beats']; N = len(BF); SPB = J['spb']; RG = np.random.default_rng(11)      # BF[f]: the beat frame f is on; frame f of the film is Blender's f + 1
C = J['look']; R = P.Roll(); H = R.hits()


def keys(ob, path, k, frames, vals, const=False):
    """One channel, all its keys at once."""
    if not ob.animation_data: ob.animation_data_create()
    ad = ob.animation_data
    if not ad.action:
        a = bpy.data.actions.new(ob.name); ad.action = a; s = a.slots.new('OBJECT' if isinstance(ob, bpy.types.Object) else 'CAMERA', ob.name); ad.action_slot = s; a.layers.new('l').strips.new(type='KEYFRAME')
    f = ad.action.layers[0].strips[0].channelbag(ad.action_slot, ensure=True).fcurves.new(path, index=k); n = len(frames); f.keyframe_points.add(n); co = np.empty(2 * n, np.float32); co[::2] = np.asarray(frames) + 1; co[1::2] = vals; f.keyframe_points.foreach_set('co', co); f.keyframe_points.foreach_set('interpolation', [0 if const else 1] * n); f.update()


def thin(v, eps=1e-4):
    """The frames a slow channel needs."""
    v = np.asarray(v); m = np.ones(len(v), bool); m[1:-1] = (np.abs(v[1:-1] - v[:-2]) > eps) | (np.abs(v[1:-1] - v[2:]) > eps); return np.nonzero(m)[0], v[m]


def move(ob, xyz=None, rot=None, a=0):
    for path, V in (('location', xyz), ('rotation_euler', rot)):
        if V is not None:
            for k in range(3): i, v = thin(V[:, k]); keys(ob, path, k, i + a, v)


def seen(ob, a, b):
    """In the picture from frame a up to (not with) frame b."""
    fr, v = ([-1, a, b], [1, 0, 1]) if a > 0 else ([a, b], [0, 1]); keys(ob, 'hide_render', 0, fr, v, True)


def copy(ob, name): o = bpy.data.objects.new(name, ob.data); bpy.context.collection.objects.link(o); [setattr(o.modifiers.new(m.name, m.type), 'show_render', True) for m in ()]; return o


def solid(ob):
    """Modifiers made real, so that copies share the finished shape."""
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); ob.modifiers.clear(); ob.data = me; return ob


def lathe(name, prof, mat, seg=48, axis='Y'):
    """A turned thing: (radius, along) points about an axis."""
    V, F, m = [], [], len(prof)
    for s in range(seg):
        a = 2 * math.pi * s / seg
        for r, y in prof: V.append((r * math.cos(a), y, r * math.sin(a)) if axis == 'Y' else (r * math.cos(a), r * math.sin(a), y))
    for s in range(seg):
        for q in range(m - 1): i, j = s * m + q, ((s + 1) % seg) * m + q; F.append((i, i + 1, j + 1, j) if axis == 'Y' else (i, j, j + 1, i + 1))
    o = bl.mesh(name, V, F, mat, smooth=True); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); e = o.modifiers.new('e', 'EDGE_SPLIT'); e.split_angle = math.radians(40); return o


def glow(base, col, top):
    """Glass that lights up with the object's own colour (its red channel, 0 to 1)."""
    m = bl.Mat('glow'); c = m('ShaderNodeObjectInfo').outputs['Color']; r = m('ShaderNodeSeparateColor', Color=c).outputs[0]; m.set(Base_Color=bl.srgb(base), Roughness=.25, Emission_Color=bl.srgb(col), Emission_Strength=m.math('MULTIPLY', r, top)); return m


# ------------------------------------------------------------------ the place
S = bl.start(tuple(J['res']), J['samples'], J.get('exposure', 0.0)); S.render.fps = 30; S.frame_start, S.frame_end = 1, N; S.render.use_motion_blur = True; S.render.motion_blur_shutter = .5
bl.RNG[0] = np.random.default_rng(4); T0 = time.time()
bar_w = bl.wood(C['bar'], .30, 5.0); raw = bl.wood(C['raw'], .55, 3.2); dark = bl.wood(C['rail'], .38, 8.0); brass = bl.brass(C['brass'], .22); red = bl.paint(C['shell'], .30, .45); navy = bl.paint(C['disc'], .34, .5); steel = bl.metal('#23252b', .35); felt = bl.plain(C['felt'], .95)
W = bpy.data.worlds.new('w'); S.world = W; W.use_nodes = True; W.node_tree.nodes['Background'].inputs[0].default_value = bl.srgb(C['air']); W.node_tree.nodes['Background'].inputs[1].default_value = .35
fr = np.arange(N); b_ = np.array(BF); CX = np.array([R.camera(b) for b in b_]); X0, X1 = R.x0 - 11, R.fix + 12; i0, i1 = int(X0 / P.PITCH), int(X1 / P.PITCH); NB = int(round(R.length / P.PITCH))
one = np.array([R.one(b) for b in b_]); two = np.array([R.two(b) for b in b_])


def ring(x):
    """How far the bar at x is pushed down, each frame, and how brightly its tube answers."""
    z, g = np.zeros(N), np.zeros(N)
    for hb, hx, st, wd in H:
        d = max(0, abs(x - hx) - wd)
        if d > 2.2: continue
        t = (b_ - hb) * SPB; on = t >= 0; k = st ** .7 * math.exp(-(d / .5) ** 2) if d else st ** .7; tt = np.where(on, t, 0)
        z -= on * .085 * k * np.exp(-tt / .13) * np.cos(2 * math.pi * 5.2 * tt) * np.clip(tt / .02 + .35, 0, 1); g += on * st ** .75 * math.exp(-(d / .28) ** 2) * np.exp(-tt / .30) * np.clip(tt / .035 + .3, 0, 1)
    f = np.searchsorted(one[:, 0], x)
    if f < N and P.DROP + 1 < b_[f] < P.LOOP - 1:                                             # the round wheel goes over it: down, and then it swings
        t = (b_ - b_[f]) * SPB; z -= .06 * np.exp(-(t / .035) ** 2); tt = np.maximum(t, 0); z += (t > 0) * .20 * np.exp(-tt / .34) * np.sin(2 * math.pi * 3.1 * tt); g += (t > -.02) * 1.15 * np.exp(-tt / .55) * np.clip(tt / .05 + .4, 0, 1)
    return np.clip(z, -.16, .2), np.clip(g, 0, 1.5)


proto = [solid(bl.box((P.PITCH - .045, 2 * P.HALF, .17), (0, 0, -.085), bar_w, .028, along='Y', name='bar%d' % k)) for k in range(14)]; [setattr(o, 'hide_render', True) for o in proto]
me_pin = solid(lathe('pin', [(0, .03), (.035, .028), (.05, .012), (.052, -.01)], brass, 20, 'Z')); me_pin.hide_render = True
tubes = {}; arch = lambda i: 1.25 + 1.75 * (.5 + .5 * math.cos(2 * math.pi * i / P.ARCH)) ** 1.15; lamp = glow('#8a6a48', C['glow'], J.get('tube', 3.2))
for k in range(P.ARCH):
    L = arch(k); r = .122; tubes[k] = solid(lathe('tube%d' % k, [(r - .02, -.40), (r + .014, -.40), (r + .014, -.44), (r, -.45), (r, -.46), (r - .012, -.46), (r - .012, -.74), (r, -.74), (r, -.75), (r + .014, -.76), (r + .014, -.80), (r, -.81), (r, -L), (r + .016, -L - .01), (r + .016, -L - .05), (r - .02, -L - .05), (r - .02, -L)], brass, 32, 'Z')); tubes[k].hide_render = True
col = solid(lathe('collar', [(.113, -.455), (.113, -.745)], lamp, 28, 'Z')); col.hide_render = True
for i in range(i0, i1):
    x = i * P.PITCH; m = i % NB; z, g = ring(x); o = copy(proto[m % 14] if (m // 14) % 2 else proto[13 - m % 14], 'b%d' % i); o.location = (x, 0, 0); o.rotation_euler[2] = math.pi * ((m * 7) % 5 > 2); j, v = thin(z, 3e-4)
    if len(j) > 2: keys(o, 'location', 2, j, v)
    for y in (-P.HALF + .2, P.HALF - .2):
        q = copy(me_pin, 'p%d' % i); q.location = (x, y, 0); nr = np.nonzero(np.abs(x - CX) < 8.5)[0]; seen(q, nr[0], nr[-1] + 1) if len(nr) else setattr(q, 'hide_render', True)
        if len(j) > 2: keys(q, 'location', 2, j, v)
    t = copy(tubes[i % P.ARCH], 't%d' % i); t.location = (x, -1.02, 0); c = copy(col, 'c%d' % i); c.location = (x, -1.02, 0); c.color = (0, 0, 0, 1); j, v = thin(g + .004, 2e-3)
    keys(c, 'color', 0, j, v); near = np.nonzero(np.abs(x - CX) < 8.5)[0]
    for e in [o, t, c]: seen(e, near[0], near[-1] + 1) if len(near) else setattr(e, 'hide_render', True)
for y in (-1.27, 1.2): bl.box((X1 - X0 + 8, .16, .15), ((X0 + X1) / 2, y, -.29), dark, .02); bl.box((X1 - X0 + 8, .10, .03), ((X0 + X1) / 2, y, -.198), felt, .008)
bl.box((X1 - X0 + 8, .05, .035), ((X0 + X1) / 2, -1.02 - .15, -.92), steel, .01)
# far off: a wall in shade and lamps out of focus
wall = bl.mesh('wall', [(X0 - 30, 11, -60), (X1 + 30, 11, -60), (X1 + 30, 11, 16), (X0 - 30, 11, 16)], [(0, 1, 2, 3)], bl.plain(C['wall'], .95)); bulb = solid(lathe('bulb', [(.27 * math.sin(math.pi * q / 16), -.27 * math.cos(math.pi * q / 16)) for q in range(17)], glow('#2c2620', C['lamp'], J.get('lamp', 9.0)), 24, 'Z')); bulb.hide_render = True
up = np.clip((b_ - P.DROP) / .6, 0, 1); up = up * up * (3 - 2 * up); dn = np.clip((P.LOOP - .3 - b_) / 3.0, 0, 1); dn = dn * dn * (3 - 2 * dn); level = np.where(b_ < P.DROP, 0, np.minimum(up, dn)); g2 = np.random.default_rng(8); spots = [(g2.random(), g2.uniform(3.6, 8.5), g2.uniform(-3.4, 2.3), g2.uniform(.6, 1.25)) for _ in range(13)]; AP = P.PITCH * P.ARCH
for a in range(int(X0 // AP) - 2, int(X1 // AP) + 3):
    for q, (u, y, z, s) in enumerate(spots):
        o = copy(bulb, 'l'); o.location = ((a + u) * AP, y, z); nr = np.nonzero(np.abs(o.location[0] - CX) < 16)[0]; seen(o, nr[0], nr[-1] + 1) if len(nr) else setattr(o, 'hide_render', True); o.scale = (s, s, s); o.color = (.1, 0, 0, 1); j, v = thin(.022 + .978 * level, 2e-3); keys(o, 'color', 0, j, v)
rig = bpy.data.objects.new('rig', None); bpy.context.collection.objects.link(rig); keys(rig, 'location', 0, fr, CX)
for o in (bl.area((-3.6, -4.6, 6.2), (0, 0, .8), (3.4, 3.4), J.get('key', 620), C['key']), bl.area((5.0, 3.4, 4.2), (0, 0, .9), (1.6, 4.0), J.get('rim', 330), C['rim']), bl.area((1.5, -7.5, -1.4), (0, -1, -1.2), (7.0, 2.2), J.get('low', 330), C['low'])): o.parent = rig
if J.get('wash', 1): w = bl.area((0, 8.0, -4.5), (0, 11, 2.5), (9, .6), 420, C['wash']); w.parent = rig

# ------------------------------------------------------------------ the wheel
T2 = P.THICK / 2


def block(name, ang, cutset):
    """The wood that is left: one side per angle; what the cuts opened is bare."""
    ang = sorted(ang); n = len(ang); q = []
    for k in range(n): a, b = math.radians(ang[k] - 90), math.radians(ang[(k + 1) % n] - 90 + (360 if k == n - 1 else 0)); d = 1 / math.cos((b - a) / 2); m = (a + b) / 2; q.append((d * math.cos(m), d * math.sin(m)))
    V = [(x, y, z) for y in (-T2, T2) for x, z in q]; F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [((k - 1) % n, (k - 1) % n + n, k + n, k) for k in range(n)]; o = bl.mesh(name, V, F, red); o.data.materials.append(raw.m); o.data.polygons.foreach_set('material_index', [0, 0] + [int(ang[k] in cutset) for k in range(n)]); bl.lay(o, raw, 'X' if n < 12 else 'Y'); short = min(2 * math.tan(math.radians(((ang[(k + 1) % n] - ang[k]) % 360) / 2)) for k in range(n)); bl.round_off(o, min(.035, short * .09), 3, 4); return o


def core(parent):
    """What was inside it all along: a brass tyre, a lacquered disc, spokes, a hub."""
    y = T2 + .012; I = P.IN; out = [lathe('tyre', [(I - .075, -y), (I - .014, -y), (I, -y + .014), (I, y - .014), (I - .014, y), (I - .075, y)], brass, 128), lathe('disc', [(0, -T2 - .006), (I - .073, -T2 - .006), (I - .073, T2 + .006), (0, T2 + .006)], navy, 96), lathe('hub', [(0, -y - .05), (.10, -y - .05), (.13, -y - .03), (.135, -y + .02), (.135, y - .02), (.13, y + .03), (.10, y + .05), (0, y + .05)], brass, 48)]
    for k in range(6):
        for s in (-1, 1): a = math.pi / 3 * k + math.pi / 2; o = bl.box((.56, .016, .05), (.40 * math.cos(a), s * (T2 + .010), .40 * math.sin(a)), brass, .006); o.rotation_euler = (0, -a, 0); out.append(o)
        a = math.pi / 3 * (k + .5) + math.pi / 2; o = lathe('stud', [(0, -y - .012), (.045, -y - .01), (.055, -y + .01)], brass, 24); o.location = (.48 * math.cos(a), 0, .48 * math.sin(a)); out.append(o)
    for o in out: o.parent = parent
    return out


dip = np.array([ring(x)[0][f] if b_[f] < P.DROP else 0 for f, x in enumerate(one[:, 0])]) * .6; E1 = bpy.data.objects.new('one', None); E2 = bpy.data.objects.new('two', None)
for E, tr, dz in ((E1, one, dip), (E2, two, np.zeros(N))):
    bpy.context.collection.objects.link(E); fl = tr[:, 2] % 360; tr[:, 2] = np.unwrap(np.radians(tr[:, 2])); move(E, np.stack([tr[:, 0], tr[:, 0] * 0, tr[:, 1] + dz], 1), np.stack([tr[:, 0] * 0, tr[:, 2], tr[:, 0] * 0], 1)); core(E)
CUTS = P.cuts(); f_of = lambda b: int(np.searchsorted(b_, b - 1e-6)); times = sorted({t for t, _, _ in CUTS}); ed = [-1e9] + times + [float(P.DROP)]
for k in range(len(ed) - 1):
    a, b = (0 if k == 0 else f_of(ed[k])), f_of(ed[k + 1])
    if b <= a: continue
    A = P.faces(ed[k]) if k else [0.0, 120.0, 240.0]; o = block('w%d' % k, A, {c for _, c, _ in CUTS}); o.parent = E1; seen(o, a, b)
o = block('tri', [0.0, 120.0, 240.0], set()); o.parent = E2; k0 = f_of(P.LOOP - 6.3); [seen(c, k0, N + 9) for c in E2.children]


# ------------------------------------------------------------------ what comes off
def fly(o, f0, p, v, w, rad, life=2.2, G=19.0, rot0=(0, 0, 0)):
    """Thrown, bounces on the bars, goes over the edge. Only its own frames are keyed."""
    n = min(N - f0, int(life * 30)); p, v, w, r = np.array(p, float), np.array(v, float), np.array(w, float), np.array(rot0, float); P_, R_ = [], []
    for _ in range(n):
        P_.append(p.copy()); R_.append(r.copy())
        for _ in range(8):
            h = 1 / 240; v[2] -= G * h; p += v * h; r += w * h
            if p[2] < rad and p[2] > -.12 and abs(p[1]) < P.HALF and v[2] < 0: p[2] = rad; v[2] *= -.38; v[:2] *= .80; w *= .62
    if n > 1: move(o, np.array(P_), np.array(R_), f0); seen(o, f0, f0 + n)


chipm = [solid(bl.box(s, (0, 0, 0), m, .003, name='fleck')) for s, m in (((.07, .03, .012), raw), ((.045, .045, .010), raw), ((.10, .02, .014), raw), ((.05, .035, .02), red), ((.035, .03, .03), raw))]; [setattr(o, 'hide_render', True) for o in chipm]


def curl(rnd):
    """A plane's shaving: a thin strip rolled up."""
    n, r, w, tu = 40, rnd.uniform(.05, .11), rnd.uniform(.05, .10), rnd.uniform(1.1, 2.4); V, F = [], []
    for k in range(n): a = 2 * math.pi * tu * k / n; q = r * (1 - .35 * k / n); V += [(q * math.cos(a), -w + .10 * k / n, q * math.sin(a)), (q * math.cos(a), w + .10 * k / n, q * math.sin(a))]
    for k in range(n - 1): F.append((2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2))
    o = bl.mesh('curl', V, F, raw, smooth=True); bl.lay(o, raw, 'Y'); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .006; return solid(o)


curls = [curl(RG) for _ in range(9)]; [setattr(o, 'hide_render', True) for o in curls]
for b, a, n in CUTS:
    f0 = f_of(b); x, z, ph = R.one(b); d = 180.0 / n; h = math.radians(d / 2); tip = 1 / math.cos(2 * h); q = [(tip * math.cos(2 * h) * 0 + 0, 0)]
    # the corner between the side that has just landed and the one ahead of it: its point and the two ends of the cut, about the wheel's middle
    wa = lambda deg: math.radians(-90 + deg); pt = (tip * math.cos(wa(d)), tip * math.sin(wa(d))); e = 1 / math.cos(h); c1, c2 = (e * math.cos(wa(d / 2)), e * math.sin(wa(d / 2))), (e * math.cos(wa(3 * d / 2)), e * math.sin(wa(3 * d / 2))); cx, cz = (pt[0] + c1[0] + c2[0]) / 3, (pt[1] + c1[1] + c2[1]) / 3
    if n <= 12:
        tri = [(u - cx, w - cz) for u, w in (c1, pt, c2)]; V = [(u, y, w) for y in (-T2, T2) for u, w in tri]; o = bl.mesh('corner', V, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], red); o.data.materials.append(raw.m); o.data.polygons.foreach_set('material_index', [0, 0, int(n > 3), int(n > 3), 1]); bl.lay(o, raw, 'Y'); bl.round_off(o, .02 if n == 3 else .008, 2, 20); s = {3: 1.0, 6: .8, 12: .7}[n]
        fly(o, f0, (x + cx, 0, z + cz + .02), (R.v1 * .9 + RG.uniform(1.5, 3.0), -RG.uniform(1.6, 2.8), RG.uniform(4.6, 6.4) * s), (RG.uniform(-3, 3), RG.uniform(4, 9), RG.uniform(-4, 4)), {3: .3, 6: .10, 12: .05}[n])
    for _ in range({3: 46, 6: 26, 12: 15, 24: 9}[n]):
        o = copy(chipm[RG.integers(0, 5)], 'f'); y = RG.uniform(-T2, T2); s = RG.uniform(.7, 1.5); o.scale = (s, s, s); u = RG.uniform(1.6, 5.4); th = RG.uniform(.5, 2.0)
        fly(o, f0, (x + cx, y, max(.03, z + cz)), (5.0 + u * math.cos(th), y * 5 - RG.uniform(-.8, 1.6), u * math.sin(th)), RG.uniform(-22, 22, 3), .02, 1.1, rot0=RG.uniform(0, 6, 3))
    if n >= 12 and RG.random() < .8: o = copy(curls[RG.integers(0, 9)], 'cu'); fly(o, f0, (x + cx, RG.uniform(-T2, T2), .1), (4.5 + RG.uniform(0, 3), RG.uniform(-2.4, .6), RG.uniform(2.6, 5.2)), RG.uniform(-14, 14, 3), .06, 1.5)
f0 = f_of(P.DROP); x, z, ph = R.one(P.DROP)                                                                 # the drop: the last of the wood leaves all round it at once
for k in range(12):
    a0, a1 = 2 * math.pi * k / 12 + .02, 2 * math.pi * (k + 1) / 12 - .02; am = (a0 + a1) / 2; ro, ri = 1.0, P.IN + .012; q = [(ro * math.cos(a0 + (a1 - a0) * j / 4), ro * math.sin(a0 + (a1 - a0) * j / 4)) for j in range(5)] + [(ri * math.cos(a1 - (a1 - a0) * j / 4), ri * math.sin(a1 - (a1 - a0) * j / 4)) for j in range(5)]; gx, gz = .88 * math.cos(am), .88 * math.sin(am)
    V = [(u - gx, y, w - gz) for y in (-T2, T2) for u, w in q]; o = bl.mesh('rim', V, [tuple(range(10)), tuple(range(19, 9, -1))] + [((j - 1) % 10, (j - 1) % 10 + 10, j + 10, j) for j in range(10)], red); o.data.materials.append(raw.m); o.data.polygons.foreach_set('material_index', [0, 0] + [1] * 10); bl.lay(o, raw, 'Y'); bl.round_off(o, .012, 2, 25)
    u = RG.uniform(3.6, 6.0); fly(o, f0, (x + gx, 0, z + gz), (2.6 + u * math.cos(am), -RG.uniform(.4, 3.4), 1.6 + u * math.sin(am) + (2.5 if math.sin(am) < 0 else 0)), RG.uniform(-9, 9, 3), .12, 2.4)
for k in range(48):                                                                              # the 48 slivers
    a = 2 * math.pi * (k + .5) / 48; o = copy(chipm[k % 3], 'sl'); o.scale = (1.5, 6.0, 1.6); u = RG.uniform(4.0, 7.5); fly(o, f0, (x + 1.03 * math.cos(a), 0, z + 1.03 * math.sin(a)), (2.6 + u * math.cos(a), RG.uniform(-3.2, 1.0), u * math.sin(a) + 2.6), RG.uniform(-12, 12, 3), .04, 2.2, rot0=(0, -a - math.pi / 2, 0))
for k in range(230):
    a = RG.uniform(0, 2 * math.pi); o = copy(curls[RG.integers(0, 9)] if k % 3 == 0 else chipm[RG.integers(0, 5)], 'bu'); s = RG.uniform(.7, 1.7); o.scale = (s, s, s); u = RG.gamma(4, 1.5); y = RG.uniform(-T2, T2); fly(o, f0, (x + 1.04 * math.cos(a), y, max(.05, z + 1.04 * math.sin(a))), (2.4 + u * math.cos(a), y * 7 - RG.uniform(-1, 3), u * math.sin(a) + 2.0), RG.uniform(-20, 20, 3), .03, 2.4, rot0=RG.uniform(0, 6, 3))
TR, BR, BC, t0 = P.balls(R, SPB); ti = np.clip((b_ * SPB - t0) * 60, 0, len(TR) - 1.001); q = ti.astype(int); u = (ti - q)[:, None, None]; TR = TR[q] * (1 - u) + TR[q + 1] * u; bm_ = []
for c in C['balls']:
    m = bl.paint(c, .26, .5) if c != 'raw' else raw; o = lathe('ball', [(math.sin(math.pi * k / 24), -math.cos(math.pi * k / 24)) for k in range(25)], m, 40, 'Z')
    if c == 'raw': bl.lay(o, raw, 'X')
    bm_.append(solid(o)); bm_[-1].hide_render = True
for k in range(TR.shape[1]):
    v = TR[:, k]; m = (np.abs(v[:, 0] - CX) < 8) & (v[:, 2] > -7)
    if not m.any(): continue
    a, b = np.nonzero(m)[0][[0, -1]]; o = copy(bm_[BC[k]], 'k'); s = BR[k]; o.scale = (s, s, s); o.rotation_euler = RG.uniform(0, 6, 3); o.location = v[a]; b = min(N, b + 2)
    if b - a > 1: move(o, v[a:b], None, a); seen(o, a, b)

# ------------------------------------------------------------------ the camera
cam = bl.Camera(); K_ = np.array(J['cam']); LX = np.stack([np.interp(b_, K_[:, 0], K_[:, k]) for k in range(1, K_.shape[1])], 1); fr_per = 30 * SPB; s = 0.55 * fr_per; g = np.exp(-.5 * (np.arange(-60, 61) / s) ** 2); g /= g.sum()
PAD = np.concatenate([LX[-60:], LX, LX[:60]]); LX = np.stack([np.convolve(PAD[:, k], g, 'valid') for k in range(LX.shape[1])], 1); loc, quat, lens = [], [], []; last = None
for f in range(N):
    wide, az, el, ax, az_, dist = LX[f]; at = Vector((CX[f] + ax, 0, az_)); a, e = math.radians(az), math.radians(el); d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist; q = (-d).to_track_quat('-Z', 'Y')
    if last and last.dot(q) < 0: q.negate()
    last = q.copy(); loc.append(at + d); quat.append(q); lens.append(36 * dist / wide)
loc, quat = np.array(loc), np.array([list(q) for q in quat]); cam.o.rotation_mode = 'QUATERNION'
for k in range(3): keys(cam.o, 'location', k, fr, loc[:, k])
for k in range(4): keys(cam.o, 'rotation_quaternion', k, fr, quat[:, k])
keys(cam.c, 'lens', 0, fr, lens); cam.c.dof.focus_distance = float(LX[0, 5]) - .3; keys(cam.c, 'dof.focus_distance', 0, fr, LX[:, 5] - .3); keys(cam.c, 'dof.aperture_fstop', 0, fr, np.array(lens) * 1e-3 / (2 * J.get('blur', .035)))
print('built %.1f s, %d objects' % (time.time() - T0, len(bpy.data.objects)), flush=True)
S.render.image_settings.file_format = 'JPEG'; S.render.image_settings.quality = 96
for f in J['frames']:
    p = os.path.join(J['out'], 'f%04d.jpg' % f)
    if os.path.exists(p): continue
    S.frame_set(f + 1); S.cycles.seed = f % 97; dt = bl.shoot(p[:-4] + '.part.jpg'); os.replace(p[:-4] + '.part.jpg', p); print('frame %d %.1f s' % (f, dt), flush=True)
