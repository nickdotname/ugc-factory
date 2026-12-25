"""A cat's paw pushes a glass of water off the table, a nudge at a time. It breaks on the switch and what flies up is glass and water.
Lengths in decimetres: the table's top is z = 0 and its edge x = 0, the floor is z = -7.4."""
import math, random
import numpy as np
from set3d import *
import toys
PRE, TAIL, DEBRIS, SHUTTER = 75, 6, 16, .55
FLOOR, R0, HT = -7.4, .40, 1.12
G = 98.1; OFF = -math.sqrt(2 * (abs(FLOOR) + .1) / G)          # it leaves the edge this long before the switch
r = random.Random(4); O = {}


def fur(o, n, long, comb, col, bald=None):
    """Orange tabby, white where `col` (a function of the material and the place) says so. `bald`: spots without hair (eyes, nose)."""
    m = Mat('fur'); P = m('ShaderNodeTexCoord').outputs['Object']; w = m.noise(P, 2.0, 2); x, y, z = (m('ShaderNodeSeparateXYZ', Vector=P).outputs[k] for k in range(3)); add, mul = (lambda a, b: m.math('ADD', a, b)), (lambda a, b: m.math('MULTIPLY', a, b))
    along, white = col(m, x, y, z, add, mul, w); band_ = m.math('SINE', add(mul(along, 9.5), mul(w, 5.0))); c = m.mix(m.ramp(band_, (.35, 0.0), (.8, 1.0)), srgb('#e8903a'), srgb('#a4501a')); c = m.mix(white, c, srgb('#fdf6ea'))
    m.set(Base_Color=c, Roughness=.7, Sheen_Weight=.3); o.data.materials.append(m.m); g = o.vertex_groups.new(name='den'); n_v = len(o.data.vertices); V = np.empty(n_v * 3, np.float32); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); W = np.ones(n_v)
    for c_, r_ in bald or (): W = np.minimum(W, np.clip((np.linalg.norm(V - np.array(c_), axis=1) - r_) / .05, 0, 1))
    if bald:
        for lv in (0.0, .5): idx = np.nonzero((W > lv - .25) & (W < lv + .25))[0]; g.add([int(i) for i in idx], lv, 'REPLACE')
        g.add([int(i) for i in np.nonzero(W >= .75)[0]], 1.0, 'REPLACE')
    else: g.add(list(range(n_v)), 1.0, 'REPLACE')
    ps = o.modifiers.new('fur', 'PARTICLE_SYSTEM').particle_system; q = ps.settings; q.type = 'HAIR'; q.count = n; q.hair_length = long; q.hair_step = 3; q.child_type = 'INTERPOLATED'; q.rendered_child_count = 16; q.child_percent = 1; q.child_length = 1.0
    q.render_step = 3; q.root_radius = .5; q.tip_radius = .04; q.radius_scale = .016; q.normal_factor = .010; q.object_align_factor = comb; q.roughness_2 = .015; q.clump_factor = .3; q.child_radius = .07; q.material = 1; ps.seed = 3; ps.vertex_group_density = 'den'; ps.vertex_group_length = 'den'; return o


def paw():
    """The foreleg that does it: from the shoulder down to the paw, turned so that its toes are seen."""
    f = toys.blend([toys.rod((.42, 0, 0), (1.5, .06, .18), .25, .29), toys.rod((1.5, .06, .18), (2.7, .35, .95), .29, .46), toys.egg((.24, 0, 0), (.33, .24, .30))], .16)
    toes = [toys.egg((-.04 + .06 * abs(k - 1.5), -.03, (k - 1.5) * .165), (.19, .17, .092)) for k in range(4)]; V, F = toys.skin(toys.blend([f] + toes, .018), (-.4, -.8, -.7), (3.3, 1.0, 1.6), .032); o = mesh('paw', V, F, None, True)
    return fur(o, 11000, .14, (.050, 0, .008), lambda m, x, y, z, add, mul, w: (x, m.ramp(add(x, mul(w, .35)), (.72, 1.0), (.92, 0.0))))


HEAD = Matrix.Translation((2.38, -.02, 2.02)) @ Matrix.Rotation(math.radians(-44), 4, 'Z') @ Matrix.Rotation(math.radians(13), 4, 'X')


def cat():
    """The rest of it, sitting on the table and looking at the glass. The head is made facing -y."""
    H = [toys.egg((0, 0, 0), (.60, .54, .50)), toys.egg((-.30, -.20, -.14), (.27, .26, .24)), toys.egg((.30, -.20, -.14), (.27, .26, .24)), toys.egg((0, -.36, -.12), (.24, .26, .22))]
    head = toys.blend(H, .10); muz = toys.blend([toys.egg((-.105, -.53, -.20), (.145, .13, .115)), toys.egg((.105, -.53, -.20), (.145, .13, .115)), toys.egg((0, -.46, -.32), (.13, .12, .09))], .02)
    ears = [toys.cut(toys.rod((sx * .33, .04, .28), (sx * .47, .06, .84), .25, .035), lambda P, sx=sx: -(np.linalg.norm((P - np.array([sx * .40, -.30, .60])) / np.array([.15, .30, .32]), axis=1) - 1) * .15) for sx in (-1, 1)]
    V, F = toys.skin(toys.blend([head, muz] + ears, .05), (-.95, -.85, -.75), (.95, .75, 1.05), .026); h = mesh('head', V, F, None, True)
    eye = [(-.235, -.50, .05), (.235, -.50, .05)]; fur(h, 10000, .13, (0, .035, 0), lambda m, x, y, z, add, mul, w: (add(mul(z, 1.1), mul(m.math('ABSOLUTE', x), 1.4)), m.ramp(add(add(mul(z, -1.0), mul(y, -.8)), mul(w, .12)), (.52, 0.0), (.62, 1.0))), [(e, .165) for e in eye] + [((0, -.66, -.12), .055)])
    ob = [h]; iris = Mat('iris'); P = iris('ShaderNodeSeparateXYZ', Vector=iris('ShaderNodeTexCoord').outputs['Object']); ax = iris.math('ABSOLUTE', P.outputs[0]); r2 = iris.math('SQRT', iris.math('ADD', iris.math('POWER', P.outputs[0], 2.0), iris.math('POWER', P.outputs[2], 2.0)))
    c = iris.ramp(iris.math('MULTIPLY', r2, 7.0), (.15, '#f4e04a'), (.62, '#9fbf2f'), (.80, '#3c5416'), (.86, '#120d08')); c = iris.mix(iris.ramp(iris.math('ADD', iris.math('MULTIPLY', ax, 14.0), iris.math('MULTIPLY', iris.math('POWER', P.outputs[2], 2.0), 26.0)), (.50, 1.0), (.58, 0.0)), c, srgb('#050403')); iris.set(Base_Color=c, Roughness=.05, Coat_Weight=1.0, Coat_Roughness=.0, IOR=1.4)
    for e in eye: V, F = toys.skin(toys.egg((0, 0, 0), (.150, .13, .145)), (-.17, -.17, -.17), (.17, .17, .17), .014); o = mesh('eye', V, F, iris, True); o.location = e; o.rotation_euler = (0, 0, math.radians(14 if e[0] > 0 else -14)); ob.append(o)
    V, F = toys.skin(toys.egg((0, -.655, -.125), (.062, .04, .042)), (-.1, -.75, -.2), (.1, -.58, -.05), .008); ob.append(mesh('nose', V, F, plain('#e58a86', .35), True)); wh = plain('#fffaf0', .3); q = random.Random(2)
    for sx in (-1, 1):
        for k in range(6):
            a = Vector((sx * .13, -.60, -.19 + .02 * k - .05)); d = Vector((sx * 1.0, -.10 - .1 * q.random(), -.18 + .085 * k)); c_ = bpy.data.curves.new('whisker', 'CURVE'); c_.dimensions = '3D'; c_.bevel_depth = .0045; sp = c_.splines.new('NURBS'); sp.points.add(2); sp.use_endpoint_u = True
            for pt, u in zip(sp.points, (0, .5, 1)): v = a + d * .72 * u - Vector((0, 0, .10 * u * u)); pt.co = (*v, 1); pt.radius = 1.0 - .85 * u
            o = bpy.data.objects.new('whisker', c_); bpy.context.collection.objects.link(o); c_.materials.append(wh.m); ob.append(o)
    piv = bpy.data.objects.new('head', None); bpy.context.collection.objects.link(piv); piv.matrix_world = HEAD; piv.rotation_mode = 'XYZ'; piv.location, piv.rotation_euler = HEAD.to_translation(), HEAD.to_euler()
    for o in ob: o.parent = piv
    f = toys.blend([toys.egg((3.35, .55, .95), (.85, .72, 1.0)), toys.egg((2.75, .28, 1.25), (.52, .50, .72)), toys.rod((2.60, .45, 1.1), (2.42, .30, .22), .27, .19), toys.egg((2.30, .26, .15), (.29, .21, .155)), toys.egg((4.2, .8, .6), (1.0, .8, .75))], .16)
    V, F = toys.skin(f, (1.8, -.6, -.05), (5.4, 1.8, 2.3), .05); b = mesh('body', V, F, None, True); fur(b, 18000, .22, (.012, 0, -.045), lambda m, x, y, z, add, mul, w: (add(x, mul(z, -.5)), m.ramp(add(add(mul(x, 1.0), mul(z, .15)), mul(w, .35)), (2.72 / 4, 1.0), (2.95 / 4, 0.0)) if False else m.ramp(m.math('SUBTRACT', add(x, mul(w, .4)), 2.0), (.62, 1.0), (.82, 0.0)))); O['head'] = piv; return piv


def tumbler():
    w, b = .032, .17
    prof = [(0, 0), (.30, 0), (.335, .012), (.345, .04), (R0, HT - .015), (R0 - w / 2, HT), (R0 - w, HT - .015), (.345 - w, b + .05), (.27, b), (0, b)]
    o = turned(prof, clear('#f4fbfa', 1.5), 96); g = Vector((0, 0, 0)); return o


def water_mesh(tilt):
    """The water stays level while the glass leans: the inside of the glass cut by a plane that leans the other way."""
    bm = bmesh.new(); n = 72; ri = lambda z: .345 - .034 + (R0 - .345) * (z - .04) / (HT - .055); zs = [.172, .22] + list(np.linspace(.3, HT - .02, 14)); ring = []
    for z in zs: rr = (.27 if z < .2 else ri(z)) - .002; ring.append([bm.verts.new((rr * math.cos(k / n * math.tau), rr * math.sin(k / n * math.tau), z)) for k in range(n)])
    bm.faces.new(ring[0][::-1]); bm.faces.new(ring[-1])
    for a, b in zip(ring, ring[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    a = max(-1.25, min(1.25, tilt)); nrm = Vector((math.sin(-a), 0, math.cos(a))); lvl = .74 - .10 * abs(math.sin(a))
    geo = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, lvl), plane_no=nrm, clear_outer=True); e = [x for x in geo['geom_cut'] if isinstance(x, bmesh.types.BMEdge)]
    if e: bmesh.ops.contextual_create(bm, geom=e)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm


def shards():
    """The glass in pieces: patches of its wall with a thickness, and the drops of the water."""
    m = clear('#e4f6f4', 1.5); out = []; rnd = np.random.default_rng(11)
    for k in range(120):
        big = k < 34; s = rnd.uniform(.20, .42) if big else rnd.uniform(.04, .15); n = int(rnd.integers(3, 6)); a = np.sort(rnd.uniform(0, math.tau, n)) if n > 3 else np.array([0, 2.0, 4.1]) + rnd.uniform(-.4, .4, 3)
        P = np.stack([np.cos(a) * s * rnd.uniform(.5, 1, n), np.sin(a) * s * rnd.uniform(.6, 1.2, n)], -1); th = .035; V = [(x, y, z + .35 * x * x) for z in (0, th) for x, y in P]; F = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)]
        o = mesh('shard', V, F, m); an = rnd.uniform(0, math.tau); up = rnd.uniform(.25, 1.0); sp = rnd.uniform(9, 34) * (1.0 if big else 1.25); o['v'] = (math.cos(an) * sp * .62, -abs(math.sin(an)) * sp * .75 - (9 if big else 4), up * sp); o['w'] = tuple(rnd.normal(0, 9, 3)); o['p'] = (math.cos(an) * .3, math.sin(an) * .3, rnd.uniform(.05, .8)); out.append(o)
    wm = clear('#f2fbff', 1.33)
    for k in range(150):
        s = float(np.clip(rnd.lognormal(-2.9, .55), .02, .17)); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=s); me = bpy.data.meshes.new('drop'); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(wm.m); o = bpy.data.objects.new('drop', me); bpy.context.collection.objects.link(o)
        an = rnd.uniform(0, math.tau); sp = rnd.uniform(6, 30); up = rnd.uniform(.3, 1.1); o['v'] = (math.cos(an) * sp * .6, -abs(math.sin(an)) * sp * .7 - 3, up * sp); o['w'] = (0, 0, 0); o['p'] = (math.cos(an) * .25, math.sin(an) * .25, .1); o['st'] = float(rnd.uniform(1, 2.2)); out.append(o)
    return out


def kitchen():
    boards(14, 9, 5, wood('walnut', .3), z=0, y0=.6, thick=.42, rnd=r)
    for o in list(bpy.context.collection.objects): o.location.x += 7.0 - o.location.x + 0.0
    leg = wood('walnut', .4); box((.5, .5, 7.2), (.7, 4.2, -4.0), leg, .04, along='Z'); box((.5, .5, 7.2), (.7, -3.2, -4.0), leg, .04, along='Z'); box((13, .3, .7), (7.2, -3.2, -.78), leg, .03)
    # the floor: old terracotta tiles with thin joints
    t = tile('#a9583a'); g = 2.0
    box((60, 60, .2), (0, 8, FLOOR - .16), plaster('#8f8072'), 0)
    for i in range(-7, 9):
        for j in range(-5, 12): box((g - .07, g - .07, .2), (i * g, j * g, FLOOR - .1 - r.uniform(0, .008)), t, .035, rnd=r)
    W = 21.0; wl = plaster('#3f6b66', 14); box((80, .5, 34), (0, W, 8), wl, 0)
    # cupboard doors, a worktop with things on it, a window with the late sun behind it, all well out of focus
    cab = paint('#e9dcc3', .4)
    for k in range(-6, 8): box((3.9, .5, 7.0), (k * 4.05, W - 3.4, FLOOR + 3.9), cab, .12); box((3.0, .1, 5.8), (k * 4.05, W - 3.7, FLOOR + 3.9), cab, .1)
    box((60, 4.4, .45), (0, W - 2.2, .35), wood('oak'), .05, rnd=r)
    for x, h, w, c in ((-7.6, 2.6, .9, '#c9502f'), (-5.4, 1.6, 1.1, '#e7e0cf'), (-3.6, 3.3, .7, '#3a4a6b'), (4.3, 2.2, 1.0, '#d9a441'), (6.4, 3.0, .8, '#7a9a5a')): turned([(0, 0), (w, 0), (w * 1.1, h * .5), (w * .55, h * .85), (w * .6, h), (0, h)], paint(c, .25), 32, (x, W - 2.2, .58))
    e = emit('#ffd9a0', 5.0); mesh('day', [(-4.8, W - .3, 3.6), (3.2, W - .3, 3.6), (3.2, W - .3, 12), (-4.8, W - .3, 12)], [(0, 1, 2, 3)], e); f = paint('#f3ead8', .4)
    for x in (-4.8, -.8, 3.2): box((.4, .5, 8.8), (x, W - .5, 7.8), f, .03)
    for z in (3.6, 7.8, 12): box((8.4, .5, .4), (-.8, W - .5, z), f, .03)
    for k in range(9): x = -14 + k * 3.6; bm = turned([(0, -.34), (.24, -.24), (.34, 0), (.24, .24), (0, .34)], emit('#ffb45a', 16.0), 16, (x, W - 3.5 - (k % 3) * .3, 13.2 - 1.1 * math.sin((k + .5) / 9 * math.pi * 3) ** 2))


def build():
    kitchen(); sky('interior', .55, 1.2)
    w = toward((118, 30)); sun(w, 5.5, '#ffcf95', 2.0); area((-6, -7, 6), (0, 0, -1), (5, 6), 420, '#fff0dc'); area((-7, 5, 2), (0, 0, 0), (3, 7), 520, '#ffe2b8'); area((0, -5, 1), (0, 0, FLOOR), (6, 4), 260, '#ffe9cf')
    O['g'] = tumbler(); O['w'] = mesh('water', [(0, 0, 0), (.1, 0, 0), (0, .1, 0)], [(0, 1, 2)], clear('#eaf8ff', 1.33), True); O['paw'] = paw(); cat(); O['sh'] = shards()
    for o in (O['g'], O['w'], O['paw']): o.rotation_mode = 'XYZ'
    O['cam'] = Camera(); return dict(cam=O['cam'], move=[O['g'], O['w'], O['paw'], O['head']] + O['sh'], debris=O['sh'], hit=(-1.05, 0, FLOOR))


def glass_at(t):
    """Where the foot of the glass is, how far it leans."""
    x = ramp(t, (-2.5, .30), (-2.18, .15), (-1.78, .15), (-1.52, .02), (-1.12, .02), (-.86, -.12)); lean = .03 * math.exp(-max(0, t + 2.2) * 7) * math.sin((t + 2.2) * 40) * (t > -2.2) + .05 * math.exp(-max(0, t + 1.52) * 5) * math.sin((t + 1.52) * 30) * (t > -1.52)
    a0 = -.93
    if t > a0:                                                     # over the edge: it turns about the edge of the wood, then lets go of it
        u = min(t, OFF) - a0; lean -= .5 * 11.5 * u * u + .25 * u
    if t <= OFF: return x * math.cos(lean), -x * math.sin(lean), lean        # the foot turns round the edge at x = 0
    x0, z0, l0 = glass_at(OFF); u = t - OFF; v0 = -1.9; vz = 0.0
    return x0 + v0 * u, z0 + vz * u - .5 * G * u * u, l0 - 5.0 * u


def pose(t):
    x, z, l = glass_at(min(t, 0)); b = max(z, FLOOR + (.42 if l < -.9 else 0) * min(1, abs(l)))
    for o in (O['g'], O['w']): o.location = (x, 0, b); o.rotation_euler = (0, l, 0)
    # the paw: two pushes with a rest after each (it draws back a little and thinks), then the last
    c = lambda q: glass_at(q)[0] + R0 - .10
    p = ramp(t, (-2.6, .72), (-2.50, .60), (-2.18, .45), (-2.0, .47), (-1.86, .66), (-1.76, .46), (-1.52, .33), (-1.36, .34), (-1.20, .62), (-1.10, .34), (-.86, .10), (-.62, .02), (-.30, .5), (0, .9))
    h = ramp(t, (-2.2, .62), (-1.95, .74), (-1.76, .62), (-1.45, .62), (-1.24, .86), (-1.08, .70), (-.7, .60), (-.3, .8)); O['paw'].location = (p + .16, 0, h); O['paw'].rotation_euler = (0, ramp(t, (-2.0, 0), (-1.86, .12), (-1.76, 0), (-1.4, 0), (-1.22, .2), (-1.08, 0), (-.6, -.12)), 0)
    # the head follows the glass, and leans over to see it land
    e = HEAD.to_euler(); O['head'].rotation_euler = (e.x + ramp(t, (-2.0, 0), (-1.85, -.10), (-1.7, 0), (-1.35, 0), (-1.2, -.13), (-1.05, 0), (-.8, .04), (-.35, .30)), e.y + ramp(t, (-1.4, 0), (-1.2, .10), (-1.0, 0)), e.z); O['head'].location = HEAD.to_translation() + Vector((ramp(t, (-.9, 0), (-.35, -.25)), 0, ramp(t, (-.9, 0), (-.35, -.08))))
    for o in O['sh']:
        u = max(0.0, t + .028) if t > -.001 else 0.0; v, w, p0 = o['v'], o['w'], o['p']; k = (1 - math.exp(-1.6 * u)) / 1.6
        o.location = (x + p0[0] + v[0] * k, p0[1] + v[1] * k, FLOOR + max(.03, p0[2] + v[2] * k - 30 * u * u)); o.rotation_euler = (w[0] * u, w[1] * u, w[2] * u)
        if 'st' in o: o.scale = (1, 1, o['st'])
    # the camera is at the height of the table, then drops with the glass, a little behind it
    zc = .85 if t < OFF - .10 else ramp(t, (OFF - .10, .85), (-.03, FLOOR + 1.0)) ; at = (lerp(1.02, -.95, ease((t + 1.05) / .9)), 0, zc - .25); O['cam'].look((-1.2, -11.5, zc + lerp(1.4, 3.4, ease((t + .45) / .45))), at, ramp(t, (-2.5, 4.05), (-1.2, 3.8), (0, 3.7)), None, .075)


def deform(t):
    if t >= 0: return
    x, z, l = glass_at(t); bm = water_mesh(l if t < OFF else glass_at(OFF)[2]); bm.to_mesh(O['w'].data); bm.free(); O['w'].data.polygons.foreach_set('use_smooth', [False] * len(O['w'].data.polygons))
    for p in O['w'].data.polygons: p.use_smooth = abs(p.normal.z) < .6 and len(p.vertices) < 9


def seen(t):
    for o in (O['g'], O['w']): o['off'] = t >= 0
