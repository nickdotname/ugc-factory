"""The man of the pigeon film, and the feet of strangers: studio/planet/hero.py's bodies (MakeHuman, CC0) with cloth trousers, a tucked shirt, real shoes,
a beard, glasses, a tote and a lanyard; poses written as directions of bones, so that he can run, freeze, lie in bed. He faces +y; L is x < 0."""
import math, os, sys
import numpy as np
import bpy
from mathutils import Vector, Quaternion, Euler, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(os.path.dirname(HERE), 'planet'), HERE]
import hero as HR, act as A, postcard as PC, moments as MO, peds_bake as PB, city as C

UP = Vector((0, 0, 1)); L14 = [b for b, _m in A.DIR_MAP]
SK = dict(row=dict(male=1, age=31, skin='light', weight=.42, muscle=.45, hair='short', hairc=(138, 58, 20), legs='slacks', legc=(38, 42, 60), shoes='leather', beard=True))


def _arrays(h): B = HR.base(); _v, VT, F = B['obj']; return h.P, h.L, h.W19.argmax(1), F, B['w']


def _cloth(h, name, V, faces, src, m, sub=1, thick=.003):
    """a garment out of body faces: V new places, src the body vertex each one takes its bones from"""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], faces); me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); at = {}
    for i, v in enumerate(src): at.setdefault(v, []).append(i)
    for bn, lst in HR.base()['w'].items():
        g = None
        for vi, w in lst:
            for i in at.get(vi, ()): g = g or o.vertex_groups.new(name=bn); g.add([i], w, 'REPLACE')
    md = o.modifiers.new('arm', 'ARMATURE'); md.object = h.rig; o.parent = h.rig
    if sub: q = o.modifiers.new('sub', 'SUBSURF'); q.levels = q.render_levels = sub
    if thick: q = o.modifiers.new('sol', 'SOLIDIFY'); q.thickness = thick; q.offset = -1
    return o


def trousers(h, rgb, belt=(28, 18, 12), hem=.075):
    P, L, arg, F, _w = _arrays(h); b = PB.BONES; leg = np.isin(arg, [b.index(x) for x in ('thigh.L', 'thigh.R', 'shin.L', 'shin.R')]); hip = np.isin(arg, [b.index(x) for x in ('hips', 'spine')]); top = L['waist'] + .012; ok = (leg & (P[:, 2] > hem)) | (hip & (P[:, 2] < top)); faces = [vs for vs, _t, g in F if g == 'body' and all(ok[v] for v in vs)]; sel = sorted({v for f in faces for v in f}); N_ = HR._vnormals(P, faces); Q = HR._smooth(P, faces, sel, it=14, k=.5)
    loc = {v: i for i, v in enumerate(sel)}; V = []
    for v in sel:
        p = Q[v].copy(); z = p[2]; k = np.clip((L['waist'] - .16 - z) / .5, 0, 1); n = N_[v] * (1, 1, .2); off = .013 + .016 * k + .012 * np.clip((.3 - z) / .3, 0, 1); p = p + n * off
        if z < .3: p[2] = z + .012 * math.sin(26 * p[0] * 3 + 40 * z) * (1 - z / .3)                                    # it breaks a little over the shoe
        V.append(p)
    m = HR.cloth_mat(h.c['name'] + '_tr', rgb, rough=.8, fold=.7, sag=.8, sag_scale=.9); o = _cloth(h, h.c['name'] + '_trousers', V, [tuple(loc[v] for v in f) for f in faces], sel, m); HR.hide_body(h, {tuple(f) for f in faces if min(P[v][2] for v in f) > hem + .03})
    ring = sorted((v for v in sel if abs(P[v][2] - (L['waist'] - .008)) < .02), key=lambda v: math.atan2(P[v][0], P[v][1] - .0)); pts = [np.array(V[loc[v]]) for v in ring]; cy = np.mean([p[1] for p in pts]); K = 40; R = []
    for i in range(K):                                                                                                   # the belt, a band round the waist, its buckle
        a = 2 * math.pi * i / K; d = max(((p[0] * math.sin(a) + (p[1] - cy) * math.cos(a)) for p in pts)); R.append((math.sin(a) * (d + .004), cy + math.cos(a) * (d + .004)))
    zb = L['waist'] - .012; v = [(x, y, zb + q) for q in (-.017, .017) for x, y in R]; near = [min(ring, key=lambda k: (P[k][0] - x) ** 2 + (P[k][1] - y) ** 2) for _q in (0, 1) for x, y in R]; _cloth(h, 'belt', v, [(i, (i + 1) % K, K + (i + 1) % K, K + i) for i in range(K)], near, C._plain('belt%d' % belt[0], tuple((x / 255) ** 2.2 for x in belt), .4), 0, .004)
    y = R[0][1] + .005; _cloth(h, 'buckle', [(-.024, y, zb - .02), (.024, y, zb - .02), (.024, y, zb + .02), (-.024, y, zb + .02)], [(0, 1, 2, 3)], [near[0]] * 4, C._plain('buckle', (.6, .55, .42), .25, 1.0), 0, .004); return o


def shoes(h, rgb=(52, 26, 13), kind='leather'):
    """Lofted along the foot: a sole, an upper that rises to the ankle, the toe rounded."""
    P, L, arg, F, _w = _arrays(h); up = C._plain('shoe%d%d%d' % rgb, tuple((x / 255) ** 2.2 for x in rgb), .32 if kind == 'leather' else .7); so = C._plain('sole' + kind, (.02, .017, .015) if kind == 'leather' else (.55, .54, .5), .7)
    for s, sx in (('L', -1), ('R', 1)):
        f = P[[i for i in range(len(P)) if arg[i] == PB.BONES.index('foot.' + s) and P[i][2] < .09]]; y0, y1 = f[:, 1].min() - .012, f[:, 1].max() + .02; cx = np.median(f[:, 0]); rows, sole = [], []; K = 16
        for i in range(13):
            u = i / 12; y = y0 + (y1 - y0) * (1 - math.cos(math.pi * u)) / 2; near = f[np.abs(f[:, 1] - y) < .02]; x0, x1 = (near[:, 0].min(), near[:, 0].max()) if len(near) else (cx - .02, cx + .02); e = math.sqrt(max(0, 1 - (2 * u - 1) ** 8)); w = max(.012, (x1 - x0) / 2 + .008) * max(e, .25); c = (x0 + x1) / 2; H = np.interp(u, [0, .12, .3, .45, .62, .85, 1], [.075, .1, .105, .085, .062, .046, .026]); rows.append([(c + w * math.sin(a) * (1 if math.cos(a) < 0.3 else .92), y, .012 + (H - .012) * (.5 - .5 * math.cos(a)) if 0 else .012 + (H - .012) * max(0, math.cos(a / 2)) ** .8) for a in [(-math.pi + 2 * math.pi * k / K) for k in range(K + 1)]]); sole.append((c, w + .006, y))
        near = lambda p: int(np.argmin(((P - np.array(p)) ** 2).sum(1) + 9 * (arg != PB.BONES.index('foot.' + s)))); ft = near((cx, (y0 + y1) / 2, .05)); V = [p for r in rows for p in r]; W = K + 1; fc = [(i * W + k, i * W + k + 1, (i + 1) * W + k + 1, (i + 1) * W + k) for i in range(12) for k in range(K)] + [tuple(range(W)), tuple(12 * W + k for k in range(W))[::-1]]; _cloth(h, 'shoe', V, fc, [ft] * len(V), up, 1, 0)
        V = [(c + w * q, y, z) for c, w, y in sole for q, z in ((-1, .0), (1, .0), (1, .02), (-1, .02))]; fc = [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(12) for k in range(4)] + [(0, 1, 2, 3), (48, 51, 50, 49)]; _cloth(h, 'sole', V, fc, [ft] * len(V), so, 0, 0)
        if kind == 'leather':                                                                                             # the laces
            for j in range(4): y = y0 + (y1 - y0) * (.5 + .055 * j); z = np.interp((y - y0) / (y1 - y0), [.3, .45, .62, .85], [.107, .09, .067, .05]) + .003; V = [(cx - .02, y - .002, z - .003), (cx + .02, y - .002, z - .003), (cx + .02, y + .003, z), (cx - .02, y + .003, z)]; _cloth(h, 'lace', V, [(0, 1, 2, 3)], [ft] * 4, C._plain('lace', (.01, .008, .006), .7), 0, .003)
    HR.hide_body(h, {tuple(vs) for vs, _t, g in F if g == 'body' and all(arg[v] in (PB.BONES.index('foot.L'), PB.BONES.index('foot.R')) and P[v][2] < .085 for v in vs)})


def beard(h, rgb):
    """Cut out of the lower face and thickened: short, denser at the chin."""
    P, L, arg, F, _w = _arrays(h); ey, ez = L['eyeL'][1], L['eyeL'][2]; mz = L['mouth']; r = np.random.default_rng(4); hd = arg == PB.BONES.index('head'); nk = arg == PB.BONES.index('neck')
    def on(p):
        x, y, z = p; side = abs(x); line = mz + .004 + .055 * np.clip((side - .03) / .035, 0, 1); lip = side < .029 and abs(z - mz) < .0085 and y > ey - .02; must = side < .034 and mz + .006 < z < mz + .021
        return (must or (z < line and not (side < .03 and z > mz - .004 and not must))) and not lip and z > mz - .075 and y > ey - .105 and y > .02 + 0 * z
    ok = np.array([(hd[i] or nk[i]) and on(P[i]) for i in range(len(P))]); fs = [vs for vs, _t, g in F if g == 'body' and sum(ok[v] for v in vs) >= 3]; sel = sorted({v for f in fs for v in f}); N_ = HR._vnormals(P, [vs for vs, _t, g in F if g == 'body']); loc = {v: i for i, v in enumerate(sel)}
    V = [P[v] + N_[v] * ((.0045 + .006 * np.clip((mz - .015 - P[v][2]) / .03, 0, 1)) if ok[v] else -.001) for v in sel]; n = C.N('beard'); p = n.new('TexCoord').outputs['Object']; w = n.noise(n.new('Mapping', None, Vector=p, Scale=(420, 420, 90)).outputs[0], 1.0, 3.0, .7); c = tuple((x / 255) ** 2.2 for x in rgb); m = n.done(n.bsdf(n.ramp(w, (.3, tuple(x * .35 for x in c)), (.7, tuple(min(1, x * 1.5) for x in c))), .75, n.bump(w, .004), spec=.2)); return _cloth(h, 'beard', V, [tuple(loc[v] for v in f) for f in fs], sel, m, 2, 0)


def collar(h, rgb):
    """A dress shirt's collar that stays on the shoulders when he bends his neck: a stand, and two leaves folded over it, each with its point on the chest."""
    import bmesh
    P, L, arg, F, _w = _arrays(h); nb = L['neckbase']; ch = int(np.argmin(((P - np.array((0, .1, nb - .1))) ** 2).sum(1))); nm = h.c['name']
    for o in list(bpy.data.objects):                                                                                      # the kit's collar off, the neckline off the neck's bone
        if o.name.startswith(nm + '_detail'): b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.z > nb - .056 and abs(v.co.x) < .2 and not (abs(v.co.x) < .0156 and v.co.z < nb - .03)], context='VERTS'); b.to_mesh(o.data); b.free()
    sh = bpy.data.objects[nm + '_shirt']; hi = [v.index for v in sh.data.vertices if v.co.z > nb - .05 and abs(v.co.x) < .10]; w = {bn: x for bn, l in HR.base()['w'].items() for vi, x in l if vi == ch}
    for g in sh.vertex_groups: g.remove(hi)
    for bn, x in w.items(): (sh.vertex_groups.get(bn) or sh.vertex_groups.new(name=bn)).add(hi, x, 'REPLACE')
    nk = P[(np.abs(P[:, 2] - nb - .015) < .02) & (np.abs(P[:, 0]) < .1) & np.isin(arg, [PB.BONES.index('neck'), PB.BONES.index('chest')])]; cx, cy = 0.0, (nk[:, 1].min() + nk[:, 1].max()) / 2; ra = np.abs(nk[:, 0]).max() + .009; rb = (nk[:, 1].max() - nk[:, 1].min()) / 2 + .010
    pt = lambda a, r, z: np.array((cx + (ra + r) * math.sin(a), cy + (rb + r) * math.cos(a), z)); fy = lambda x, z: max([p[1] for p in P[(np.abs(P[:, 0] - x) < .02) & (np.abs(P[:, 2] - z) < .016) & (arg != PB.BONES.index('head'))]] + [-.2]) + .016
    m = HR.cloth_mat(nm + '_collar', rgb, fold=.12); V, f = [], []; K = 30
    for k in range(K + 1): a = math.radians(14 + 332 * k / K); q = .5 + .5 * math.cos(a); V += [tuple(pt(a, 0, nb - .025)), tuple(pt(a, 0, nb + .036 - .016 * q))]
    _cloth(h, 'stand', V, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(K)], [ch] * len(V), m, 1, .002)
    for sx in (-1, 1):
        V = []; N1, N2 = 16, 5
        for i in range(N1 + 1):
            u = i / N1; a = sx * math.radians(180 - 171 * u); q = .5 + .5 * math.cos(a); t = pt(a, .002, nb + .038 - .016 * q); e = u ** 3; ao = sx * math.radians(180 - 171 * u + 22 * e); b = pt(ao, .020 + .012 * e, nb - .006 - .050 * e); b[1] = max(b[1], fy(b[0], b[2])) if u > .55 else b[1]
            for j in range(N2 + 1): v = j / N2; c = t * (1 - v) + b * v; r = np.array((c[0] - cx, c[1] - cy, 0)); r /= np.linalg.norm(r); V.append(tuple(c + r * .009 * math.sin(math.pi * min(1, v * 1.25)) ** .7))
        _cloth(h, 'leaf', V, [(i * (N2 + 1) + j, i * (N2 + 1) + j + 1, (i + 1) * (N2 + 1) + j + 1, (i + 1) * (N2 + 1) + j) for i in range(N1) for j in range(N2)], [ch] * len(V), m, 1, .003)


def nolegs(h):
    """under a duvet nobody needs any"""
    P, L, arg, F, _w = _arrays(h); b = PB.BONES; leg = np.isin(arg, [b.index(x) for x in b if x.startswith(('thigh', 'shin', 'foot'))]) | (P[:, 2] < L['waist'] - .2); HR.hide_body(h, {tuple(vs) for vs, _t, g in F if g == 'body' and any(leg[v] and abs(P[v][0]) < .3 and P[v][2] < L['waist'] for v in vs)})


def man(shirt=(116, 166, 224), name='him', full=True, sub=1, tuck=True, near=False):
    """near: seen from close in poor light (6, 8): paler, no beard painted under the beard, no lenses, so that skin, beard and eyes stay apart"""
    c = dict(SK['row']); c['name'] = name; c.update(dict(skin='fair', beard=False) if near else {}); h = MO.extra(c, name, (0, 0, 0), top=None, sub=sub); n0 = set(bpy.data.objects); HR.garment(h, 'shirt', shirt, sleeve='long', tuck=tuck)
    for o in set(bpy.data.objects) - n0:                                                                                  # a tucked shirt has no ribbed hem
        if tuck and o.name.startswith(name + '_detail'):
            import bmesh; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.z < h.L['waist'] + .045 and abs(v.co.x) < .23 and not abs(v.co.x) < .0155], context='VERTS'); b.to_mesh(o.data); b.free()
    collar(h, shirt)
    if full: trousers(h, (44, 48, 66)); shoes(h)
    beard(h, (120, 52, 18) if near else (132, 56, 20)); rod = PC.cylinder_between; PC.cylinder_between = (lambda a, b, r, m, n=6: rod(a, b, r * .55, m, n)) if near else rod; PC.glasses(h); PC.cylinder_between = rod
    if near:                                                                                                              # thin rims, no lenses, no lashes: from two metres those are what makes eyes into dark holes
        m = bpy.data.materials[name + '_lash']; t = m.node_tree; t.nodes.clear(); t.links.new(t.nodes.new('ShaderNodeBsdfTransparent').outputs[0], t.nodes.new('ShaderNodeOutputMaterial').inputs[0])
        for o in list(h.rig.children):
            if o.name.startswith('lens'): o.hide_render = True
    h.dress = shirt; return h


def facelight(h, loc, at, power, col=(1.0, .93, .86), size=.5):
    """a light that falls on him and on nothing else"""
    o = PC.area(loc, at, power, col, size); c = bpy.data.collections.new('only him')
    for x in h.rig.children_recursive: c.objects.link(x)
    o.light_linking.receiver_collection = c; return o


def lanyard(h, col=(.62, .16, .04)):
    P, L, arg, F, _w = _arrays(h); nb = L['neckbase']; m = C._plain('lanyard', col, .6); fy = lambda x, z: max([p[1] for p in P[(np.abs(P[:, 0] - x) < .03) & (np.abs(P[:, 2] - z) < .02) & (arg != PB.BONES.index('head'))]] + [.08]) + .026; pts = [(.075, -.0, nb + .012)] + [(.075 * (1 - u) ** .8, fy(.075 * (1 - u), nb - .02 - u * .27) if u > .06 else .07, nb - .005 - u * .28) for u in np.linspace(.05, 1, 9)]
    ch = int(np.argmin(((P - np.array((0, .1, nb - .2))) ** 2).sum(1)))
    for sx in (-1, 1): V = [(sx * x + d, y, z) for x, y, z in pts for d in (-.006, .006)]; _cloth(h, 'lanyard', V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pts) - 1)], [ch] * len(V), m, 0, .002)
    x, y, z = pts[-1]; V = [(-.032, y + .006, z - .1), (.032, y + .006, z - .1), (.032, y + .004, z), (-.032, y + .004, z)]; _cloth(h, 'badge', V, [(0, 1, 2, 3)], [ch] * 4, C._plain('badge', (.8, .8, .78), .25), 0, .002); V = [(-.02, y + .0085, z - .055), (.006, y + .0085, z - .055), (.006, y + .0085, z - .02), (-.02, y + .0085, z - .02)]; _cloth(h, 'photo', V, [(0, 1, 2, 3)], [ch] * 4, C._plain('photo', (.35, .13, .06), .3), 0, 0)


def tote(h, side='R', col=(.09, .30, .17)):
    """A cloth bag hanging from the shoulder, on the chest's own bone: it swings with him."""
    L = h.L; sx = 1 if side == 'R' else -1; P, _l, arg, F, _w = _arrays(h); sh = h.rig.data.bones['upperarm01.' + side].head_local; v = int(np.argmin(((P - np.array((sx * .12, -.02, L['shoulder']))) ** 2).sum(1))); n = C.N('tote'); m = n.done(n.bsdf(col, .9, n.bump(n.noise(n.new('TexCoord').outputs['Object'], 9, 3), .03), spec=.15)); x = abs(sh.x) + .085; z0 = L['waist'] - .2
    V, f = [], []
    for i in range(9):
        u = i / 8; z = z0 + .36 * u; b = .055 * math.sin(math.pi * min(1, u * .9 + .12)) + .008
        for k in range(12): a = 2 * math.pi * k / 12; V.append((sx * (x + b * math.cos(a) * 1.0), -.0 + .19 * math.copysign(abs(math.sin(a)) ** .45, math.sin(a)), z))
    f = [(i * 12 + k, i * 12 + (k + 1) % 12, i * 12 + 12 + (k + 1) % 12, i * 12 + 12 + k) for i in range(8) for k in range(12)] + [tuple(range(12))]; o = _cloth(h, 'tote', V, f, [v] * len(V), m, 1, .003); top = z0 + .36
    for y in (-.09, .09):
        pts = [Vector((sx * (x + .01), y, top)), Vector((sx * (abs(sh.x) + .075), y * .7, top + .17)), Vector((sx * (abs(sh.x) - .015), y * .25, sh.z + .088)), Vector((sx * (abs(sh.x) - .01), y * .1 - .03, sh.z + .092))]; V = [tuple(p + Vector((0, d, 0))) for p in pts for d in (-.013, .013)]; _cloth(h, 'strap', V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(3)], [v] * len(V), m, 0, .003)
    return o


# ---------------------------------------------------------------------------------------------------------------- poses
STAND = {'shoulder.L': (-1, 0, .1), 'upperarm.L': (-.16, 0, -1), 'forearm.L': (-.08, .18, -1), 'hand.L': (0, .16, -1), 'shoulder.R': (1, 0, .1), 'upperarm.R': (.16, 0, -1), 'forearm.R': (.08, .18, -1), 'hand.R': (0, .16, -1), 'thigh.L': (-.03, .02, -1), 'shin.L': (0, -.03, -1), 'foot.L': (-.15, 1, -.3), 'thigh.R': (.03, .02, -1), 'shin.R': (0, -.03, -1), 'foot.R': (.15, 1, -.3)}
def _true(h, D):
    """A direction means joint to joint (hip to knee); the first bone of a limb points a little off that line, so turn it by what it is off."""
    rb = h.rig.data.bones
    for n, a, b in (('thigh', 'upperleg01', 'lowerleg01'), ('shin', 'lowerleg01', 'foot'), ('upperarm', 'upperarm01', 'lowerarm01'), ('forearm', 'lowerarm01', 'wrist')):
        for s in 'LR': A_, B_ = rb['%s.%s' % (a, s)], rb['%s.%s' % (b, s)]; v = (B_.head_local - A_.head_local).normalized(); y = (A_.tail_local - A_.head_local).normalized(); D['%s.%s' % (n, s)] = tuple(v.rotation_difference(Vector(D['%s.%s' % (n, s)]).normalized()) @ y)


def mixp(a, b, k): return {n: tuple(Vector(a[n]).normalized().lerp(Vector(b[n]).normalized(), k)) for n in a}


def pose(h, d=None, hips=(0, 0, 0), spine=(0, 0, 0), chest=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0), at=None, heading=None, lift=0.0, jaw=0.0, hands=.35, eyes=(0, 0), **ex):
    """d: directions over STAND. The trunk in degrees (pitch + forward, roll, yaw + to his left), each on top of the one below. jaw 0..1. ex: hero.EXPR keys."""
    rb = h.rig.data.bones; D = dict(STAND); D.update({n: tuple(rb[b].tail_local - rb[b].head_local) for n, b in (('foot.L', 'foot.L'), ('foot.R', 'foot.R'), ('shoulder.L', 'clavicle.L'), ('shoulder.R', 'clavicle.R'))}); D.update(d or {}); _true(h, D); q = lambda r: Quaternion((0, 0, 1), math.radians(r[2])) @ Quaternion((1, 0, 0), math.radians(-r[0])) @ Quaternion((0, 1, 0), math.radians(r[1])); R = [q(hips)]
    for r in (spine, chest, neck, head): R.append(R[-1] @ q(r))
    A._CL['_p'] = dict(rot=np.array([[list(x) for x in R]]), dir=np.array([[list(Vector(D[b]).normalized()) for b in L14]]), root=np.zeros((1, 3)), fps=30, meta={}); pb = h.rig.pose.bones
    for s in 'LR':
        k = hands[0 if s == 'L' else 1] if isinstance(hands, tuple) else hands; HR.curl(h, s, k, k * .5)
        pb['eye.' + s].rotation_mode = 'XYZ'; pb['eye.' + s].rotation_euler = (math.radians(eyes[1]), 0, math.radians(eyes[0]))
    pb['jaw'].rotation_euler = (math.radians(20 * jaw), 0, 0); A.mocap(h, '_p', 0); hq = h._rest['root'].inverted(); pb['root'].location = hq @ Vector((0, 0, lift))
    kb = h.mesh.data.shape_keys.key_blocks
    for k_, v in ex.items():
        if k_ in kb: kb[k_].value = v
    if at is not None: h.rig.location = at
    if heading is not None: h.rig.rotation_euler = (0, 0, math.radians(heading))


def splat(h, c, r=.1, seed=3, drip=.12, front=(-.1, .8, .62), name='splat'):
    """What landed on him: a wet star on the shirt round the rest-pose point c, with runs; it rides the shirt."""
    from mathutils.bvhtree import BVHTree
    P, L, arg, F, _w = _arrays(h); sh = bpy.data.objects[h.c['name'] + '_shirt']; t = BVHTree.FromPolygons([v.co for v in sh.data.vertices], [tuple(p.vertices) for p in sh.data.polygons]); f = Vector(front).normalized(); a = Vector((1, 0, 0)); b = f.cross(a).normalized(); a = b.cross(f); rs = np.random.default_rng(seed); K, J = 72, 7; ph = rs.random(6) * 7
    arm = [r * (.60 + .16 * math.sin(3 * x + ph[0]) + .12 * math.sin(7 * x + ph[1]) + .26 * max(0, math.sin(9 * x + ph[2])) ** 3) for x in np.linspace(0, 2 * math.pi, K, endpoint=False)]; V, src = [], []
    body = np.array([i for i in range(len(P)) if arg[i] != PB.BONES.index('head')])
    def put(p, lift):
        q, n, _i, _d = t.find_nearest(p); 
        if n.dot(f) < 0: n = -n
        V.append(tuple(q + f * (.010 + lift))); src.append(int(body[np.argmin(((P[body] - np.array(q)) ** 2).sum(1))]))
    c = Vector(c); put(c, .008)
    for j in range(1, J + 1):
        for k in range(K): x = 2 * math.pi * k / K; d = arm[k] * j / J; put(c + (a * math.cos(x) - b * math.sin(x)) * d + Vector((0, 0, 0)), .007 * (1 - (j / J) ** 3) + .001 * math.sin(5 * x + j))
    fc = [(0, 1 + k, 1 + (k + 1) % K) for k in range(K)] + [(1 + (j - 1) * K + k, 1 + j * K + k, 1 + j * K + (k + 1) % K, 1 + (j - 1) * K + (k + 1) % K) for j in range(1, J) for k in range(K)]
    for dx, ln, w in ((.0, drip, .011), (-.045, drip * .55, .007), (.05, drip * .7, .008)):
        n0 = len(V); st = c + a * dx - Vector((0, 0, .02)) + Vector((0, .02, 0))
        for i in range(9):
            for sx in (-1, 0, 1): put(st + Vector((sx * w * (1 if i < 8 else .3) * (1 + .5 * (i > 5)), .0, -ln * i / 8)), .003 + .004 * (sx == 0))
        fc += [(n0 + i * 3 + k, n0 + i * 3 + k + 1, n0 + i * 3 + k + 4, n0 + i * 3 + k + 3) for i in range(8) for k in range(2)]
    rg = {}
    for x in fc:
        for i, j in zip(x, x[1:] + x[:1]): rg.setdefault(i, set()).add(j); rg.setdefault(j, set()).add(i)
    P2 = np.array(V)
    for _ in range(5): P2 = np.array([P2[i] * .4 + .6 * P2[list(rg[i])].mean(0) if i in rg else P2[i] for i in range(len(P2))])
    V = [tuple(p) for p in P2]; n = C.N('splat'); p = n.new('TexCoord').outputs['Object']; w = n.noise(p, 24, 4, .6, 1.2); m = n.done(n.bsdf(n.ramp(w, (.36, (.66, .66, .50)), (.47, (.52, .53, .33)), (.55, (.13, .15, .07)), (.66, (.05, .06, .035))), .20, n.bump(w, .003), spec=.6)); return _cloth(h, name, V, fc, src, m, 1, 0)


def run(h, t, at, heading=0.0, cad=2.75, look=0.0, **k):
    """Running, late: t seconds, cad steps a second."""
    p = math.pi * cad * t; D = {}
    for s, sx, ph in (('L', -1, 0.0), ('R', 1, math.pi)):
        a = p + ph; sw = math.sin(a); th = math.radians(12 + 40 * sw); kn = math.radians(28 + 62 * max(0, math.cos(a + .35)) + 14 * max(0, -sw)); D['thigh.' + s] = (sx * .04, math.sin(th), -math.cos(th)); D['shin.' + s] = (0, math.sin(th - kn), -math.cos(th - kn)); f = th - kn + math.radians(82 - 34 * max(0, -sw)); D['foot.' + s] = (sx * .06, math.sin(f), -math.cos(f)); b = math.radians(-46 * sw - 6); D['upperarm.' + s] = (sx * .24, math.sin(b), -math.cos(b)); g = b + math.radians(88 + 14 * -sw); D['forearm.' + s] = (-sx * .22, math.sin(g), -math.cos(g)); D['hand.' + s] = D['forearm.' + s]
    pose(h, D, hips=(9, 0, 9 * math.sin(p)), spine=(4, 0, -9 * math.sin(p)), chest=(2, 0, -8 * math.sin(p)), neck=(-8, 0, 4 * math.sin(p) + look * .4), head=(-5, 0, look * .6), at=(at[0], at[1], at[2] + .055 * abs(math.cos(p)) - .03), heading=heading, hands=.95, **k)
