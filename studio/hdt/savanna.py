"""A savanna at the end of the day, in metres: earth, grass in the wind, acacias, haze, a low sun. All procedural (no downloads)."""
from kit import *
from hen_set import merge

HAZE = (1.0, .60, .30)
AIR = {}
def air():
    """The colour of the air: what the sky is just above the horizon in that direction. One group for every material; dials level, night."""
    if AIR and AIR['g'].name in bpy.data.node_groups: return AIR['g']
    g = bpy.data.node_groups.new('air', 'ShaderNodeTree'); g.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader'); N, L = g.nodes.new, g.links.new; ge = N('ShaderNodeNewGeometry'); sc_ = N('ShaderNodeVectorMath'); sc_.operation = 'SCALE'; sc_.inputs['Scale'].default_value = -1.; L(ge.outputs['Incoming'], sc_.inputs[0]); sp = N('ShaderNodeSeparateXYZ'); L(sc_.outputs[0], sp.inputs[0]); mx = N('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.inputs[1].default_value = .022; L(sp.outputs[2], mx.inputs[0]); co = N('ShaderNodeCombineXYZ'); L(sp.outputs[0], co.inputs[0]); L(sp.outputs[1], co.inputs[1]); L(mx.outputs[0], co.inputs[2]); sk = N('ShaderNodeTexSky'); sk.name = 'sky'; L(co.outputs[0], sk.inputs[0]); ti = N('ShaderNodeVectorMath'); ti.operation = 'MULTIPLY'; ti.inputs[1].default_value = (1.14, .88, .62); L(sk.outputs[0], ti.inputs[0]); mi = N('ShaderNodeMix'); mi.data_type = 'RGBA'; mi.inputs[0].default_value = 0.; mi.name = 'night'; I = [i for i in mi.inputs if i.type == 'RGBA']; L(ti.outputs[0], I[0]); I[1].default_value = (.55, .85, 2.0, 1); em = N('ShaderNodeEmission'); em.name = 'haze'; L([o for o in mi.outputs if o.type == 'RGBA'][0], em.inputs[0]); go = N('NodeGroupOutput'); L(em.outputs[0], go.inputs[0]); AIR['g'] = g; return g
def fog(m, D=850.):
    """Air between the camera and the thing: far away everything becomes the sky behind it."""
    nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]; src = out.inputs[0].links[0].from_socket; cd = N('ShaderNodeCameraData'); a = N('ShaderNodeMath'); a.operation = 'DIVIDE'; L(cd.outputs['View Distance'], a.inputs[0]); a.inputs[1].default_value = -D; e = N('ShaderNodeMath'); e.operation = 'EXPONENT'; L(a.outputs[0], e.inputs[0]); s = N('ShaderNodeMath'); s.operation = 'SUBTRACT'; s.inputs[0].default_value = 1.; L(e.outputs[0], s.inputs[1]); gr = N('ShaderNodeGroup'); gr.node_tree = air(); lp = N('ShaderNodeLightPath'); mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L(s.outputs[0], mu.inputs[0]); L(lp.outputs['Is Camera Ray'], mu.inputs[1]); mx = N('ShaderNodeMixShader'); L(mu.outputs[0], mx.inputs[0]); L(src, mx.inputs[1]); L(gr.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0]); return m


def leafmat(name, trans=.5, rough=.55):
    """Thin things: the sun comes through them. Colour from the mesh, a little different for every instance."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; b = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']; vc = N('ShaderNodeVertexColor'); vc.layer_name = 'col'; oi = N('ShaderNodeObjectInfo'); hs = N('ShaderNodeHueSaturation'); mr = N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .72; mr.inputs['To Max'].default_value = 1.22; L(oi.outputs['Random'], mr.inputs[0]); L(mr.outputs[0], hs.inputs['Value']); m2 = N('ShaderNodeMapRange'); m2.inputs['To Min'].default_value = .485; m2.inputs['To Max'].default_value = .515; L(oi.outputs['Random'], m2.inputs[0]); L(m2.outputs[0], hs.inputs['Hue']); L(vc.outputs[0], hs.inputs['Color']); L(hs.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = .35; tl = N('ShaderNodeBsdfTranslucent'); L(hs.outputs[0], tl.inputs[0]); mx = N('ShaderNodeMixShader'); mx.inputs[0].default_value = trans; L(b.outputs[0], mx.inputs[1]); L(tl.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0]); return m


def tuft(r, n, h, spread, dry, seeds=.35):
    """One clump: blades that rise and fall over, some with seed heads."""
    V_, F_, C_ = [], [], []; k = 0; base, mid, tip = np.array(dry[0]), np.array(dry[1]), np.array(dry[2])
    for i in range(n):
        p = r.normal(0, spread, 2); a = math.atan2(p[1], p[0]) + r.normal(0, .8); L = h * r.uniform(.45, 1.15); lean = r.uniform(.10, .55); curl = r.uniform(.2, 1.1); w = r.uniform(.0022, .0048); d = V(math.cos(a), math.sin(a), 0); s = V(-d[1], d[0], 0); tw = r.uniform(-.8, .8); st = r.random() < seeds; m = 7; q = V(p[0], p[1], 0.); th = lean * .5; col = r.uniform(.78, 1.18)
        for j in range(m + 1):
            x = j / m; wd = w * (1 - x ** 2.2) * (.8 + .4 * math.sin(x * 3)) + .0003; ss_ = s * math.cos(tw * x) + V(0, 0, 1) * math.sin(tw * x) * .4; V_ += [q - ss_ * wd, q + ss_ * wd]; c = base + (mid - base) * min(1, x * 2.2) if x < .45 else mid + (tip - mid) * (x - .45) / .55; C_ += [np.clip(c * col, 0, 1)] * 2
            th += (curl * .32 * x * (1.6 if not st else .7)); q = q + (d * math.sin(min(th, 2.5)) + V(0, 0, 1) * math.cos(min(th, 2.5))) * (L / m)
            if j < m: F_.append((k + 2 * j, k + 2 * j + 1, k + 2 * j + 3, k + 2 * j + 2))
        k += 2 * (m + 1)
        if st:                                                                  # the ear: little husks round the top of the stem
            for j in range(12):
                t_ = 1 - j / 12 * .22; g = V_[k - 2 - 2 * int(j / 6)] ; g = g + (V_[k - 4 - 2 * int(j / 6)] - g) * ((j % 6) / 6); b = r.uniform(0, 6.28); o = V(math.cos(b) * .6, math.sin(b) * .6, .8); u = r.uniform(.010, .018); sd = V(-math.sin(b), math.cos(b), 0) * .0022; V_ += [g, g + o * u * .5 + sd, g + o * u, g + o * u * .5 - sd]; C_ += [np.array(C('D9B777')) * r.uniform(.8, 1.1)] * 4; n0 = len(V_) - 4; F_.append((n0, n0 + 1, n0 + 2, n0 + 3))
            k = len(V_)
    return np.array(V_), F_, np.array(C_)


def scatter(name, protos, P, rot, scl, pick, wind=0.):
    """Many instances of a few meshes, as one object with geometry nodes; wind leans them in travelling waves."""
    col = bpy.data.collections.new(name + '_c')
    for o in protos:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(P, float).tolist(), [], []); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); n = len(P)
    for k, v, t in (('rz', rot, 'FLOAT'), ('sc', scl, 'FLOAT'), ('pk', pick, 'INT')): a = me.attributes.new(k, t, 'POINT'); a.data.foreach_set('value', np.asarray(v, 'i4' if t == 'INT' else 'f4'))
    ng = bpy.data.node_groups.new(name + '_n', 'GeometryNodeTree'); ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N, L = ng.nodes.new, ng.links.new; gi, go = N('NodeGroupInput'), N('NodeGroupOutput'); io = N('GeometryNodeInstanceOnPoints'); ci = N('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = col; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    mp = N('GeometryNodeMeshToPoints'); L(gi.outputs[0], mp.inputs[0]); L(mp.outputs[0], io.inputs['Points']); L(ci.outputs[0], io.inputs['Instance']); io.inputs['Pick Instance'].default_value = True
    def attr(k, t='FLOAT'): x = N('GeometryNodeInputNamedAttribute'); x.data_type = t; x.inputs[0].default_value = k; return x.outputs[0]
    L(attr('pk', 'INT'), io.inputs['Instance Index']); cs = N('ShaderNodeCombineXYZ')
    if wind:
        ps = N('GeometryNodeInputPosition'); tm = N('GeometryNodeInputSceneTime'); cx = N('ShaderNodeCombineXYZ'); mt = N('ShaderNodeMath'); mt.operation = 'MULTIPLY'; mt.inputs[1].default_value = -1.7; L(tm.outputs['Seconds'], mt.inputs[0]); L(mt.outputs[0], cx.inputs[0]); va = N('ShaderNodeVectorMath'); va.operation = 'ADD'; L(ps.outputs[0], va.inputs[0]); L(cx.outputs[0], va.inputs[1])
        for i, sc_ in ((0, .33), (1, .85)):
            no = N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = sc_; no.inputs['Detail'].default_value = 1.5; L(va.outputs[0], no.inputs['Vector']); m = N('ShaderNodeMapRange'); m.inputs['From Min'].default_value = .3; m.inputs['From Max'].default_value = .7; m.inputs['To Min'].default_value = -.25 * wind if i else .0; m.inputs['To Max'].default_value = wind * (.25 if i else 1.); L(no.outputs[0], m.inputs[0]); L(m.outputs[0], cs.inputs[i])
    e1 = N('FunctionNodeEulerToRotation'); L(cs.outputs[0], e1.inputs[0]); c2 = N('ShaderNodeCombineXYZ'); L(attr('rz'), c2.inputs[2]); e2 = N('FunctionNodeEulerToRotation'); L(c2.outputs[0], e2.inputs[0]); rr = N('FunctionNodeRotateRotation'); L(e2.outputs[0], rr.inputs[0]); L(e1.outputs[0], rr.inputs[1]); L(rr.outputs[0], io.inputs['Rotation']); L(attr('sc'), io.inputs['Scale']); L(io.outputs[0], go.inputs[0]); m = ob.modifiers.new('gn', 'NODES'); m.node_group = ng; return ob


# ---------- the acacia: a trunk that forks, flat floors of fine leaves
def acacia(seed, H=6.5, near=True):
    r = np.random.default_rng(seed); segs = []; tips = []
    def grow(p, d, L, rad, k):
        n = 5; P = [p]; q = p.copy(); dd = d.copy()
        for i in range(n): dd = dd + r.normal(0, .10, 3) + V(0, 0, .02 if k < 2 else -.02); dd /= np.linalg.norm(dd); q = q + dd * L / n; P.append(q.copy())
        segs.append((np.array(P), np.linspace(rad, rad * .66, n + 1)))
        if k >= 5 or rad < .012: tips.append(q); return
        m = 2 if k < 1 else r.integers(2, 4)
        a0 = r.uniform(0, 6.28)
        for i in range(m):
            a = a0 + 6.283 * i / m + r.normal(0, .35); up = max(.10, .75 - .16 * k) if q[2] < H * .80 else -.02; s = V(math.cos(a), math.sin(a), 0); nd = dd * (.40 if k < 2 else .25) + s * (.55 + .13 * k) + V(0, 0, up); nd /= np.linalg.norm(nd); grow(q, nd, L * r.uniform(.66, .86), rad * r.uniform(.60, .74), k + 1)
        if k >= 2: tips.append(q)
    grow(V(0, 0, -.1), V(r.normal(0, .12), r.normal(0, .12), 1.), H * .34, H * .026, 0); L = []
    from giraffe_cast import tube
    for P, w in segs: n = 10 if w[0] > .05 else 6; v, f, c = tube(P, w, n, C('5B4636')); nn = np.sin(np.arctan2(v[:, 1], v[:, 0]) * 9 + v[:, 2] * 6) * .10; L.append((v, f, np.array(C('5E4A3A')) * (1 + nn)[:, None]))
    return merge(L), np.array(tips)
def spray(r, n=90, R_=.42):
    """A twig's worth of feathery leaves, flat."""
    V_, F_, C_ = [], [], []
    for i in range(n):
        a, d = r.uniform(0, 6.283), R_ * math.sqrt(r.uniform(.0, 1)); p = V(d * math.cos(a), d * math.sin(a), r.normal(.02, .05) - .10 * (d / R_) ** 2); b = r.uniform(0, 6.283); u = V(math.cos(b), math.sin(b), r.normal(0, .25)); w = V(-math.sin(b), math.cos(b), r.normal(0, .35)); L, W = r.uniform(.05, .085), r.uniform(.012, .020); k = len(V_); V_ += [p, p + u * L * .5 + w * W, p + u * L, p + u * L * .5 - w * W]; F_.append((k, k + 1, k + 2, k + 3)); C_ += [np.array(C(('5E7434', '74843C', '4C6630')[i % 3])) * r.uniform(.8, 1.2)] * 4
    return np.array(V_), F_, np.array(C_)


GROUND = lambda x, y: .10 * np.sin(x * .23 + 1) * np.sin(y * .19) + .035 * np.sin(x * .9 + y * .5) + .02 * np.sin(y * 1.7 - x * .6)
def flat(x, y, R0=3.2): k = np.clip((np.hypot(x, y) - R0) / 3., 0, 1); return GROUND(x, y) * k
def build(sc, sun_el=8., sun_az=62., near=(-14, 14, -7, 26), dens=1., seed=3, clear=1.0, wet=None):
    """sun_az: degrees from +y towards -x. The animal stands at the origin, the camera looks along +y or thereabouts."""
    r = np.random.default_rng(seed)
    # earth
    def grid(x0, x1, y0, y1, n, m, hole=None):
        x, y = np.linspace(x0, x1, n), np.linspace(y0, y1, m); X, Y = np.meshgrid(x, y, indexing='ij'); Z = flat(X, Y); return np.stack([X, Y, Z], -1).reshape(-1, 3), [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
    gm = bpy.data.materials.new('earth'); gm.use_nodes = True; nt = gm.node_tree; N, L = nt.nodes.new, nt.links.new; b = nt.nodes['Principled BSDF']; tc = N('ShaderNodeTexCoord'); no = N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = .55; no.inputs['Detail'].default_value = 9; no.inputs['Roughness'].default_value = .62; L(tc.outputs['Object'], no.inputs[0]); ra = N('ShaderNodeValToRGB'); e = ra.color_ramp.elements; e[0].position, e[0].color = .30, (*C('6E4027'), 1); e[1].position, e[1].color = .72, (*C('C7985F'), 1); q = ra.color_ramp.elements.new(.52); q.color = (*C('A06A3E'), 1); L(no.outputs[0], ra.inputs[0]); n2 = N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 24; n2.inputs['Detail'].default_value = 8; L(tc.outputs['Object'], n2.inputs[0]); vo = N('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 34; L(tc.outputs['Object'], vo.inputs[0]); mu = N('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = .55; I = [i for i in mu.inputs if i.type == 'RGBA']; L(ra.outputs[0], I[0]); L(n2.outputs[0], I[1]); L([o for o in mu.outputs if o.type == 'RGBA'][0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .95; b.inputs['Specular IOR Level'].default_value = .2
    ad = N('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; L(vo.outputs[0], ad.inputs[0]); ad.inputs[1].default_value = .35; L(n2.outputs[0], ad.inputs[2]); bu = N('ShaderNodeBump'); bu.inputs['Strength'].default_value = .85; bu.inputs['Distance'].default_value = .03; L(ad.outputs[0], bu.inputs['Height']); L(bu.outputs[0], b.inputs['Normal']); fog(gm)
    mesh('earth', *grid(-30, 30, -12, 48, 240, 240), mats=[gm]); far = [(-900, -900, -.35), (900, -900, -.35), (900, 1500, -.35), (-900, 1500, -.35)]; fm = mat('farfield', C('A87A3E'), rough=1., noise=.25, nscale=.05); fog(fm); mesh('far', far, [(0, 1, 2, 3)], mats=[fm])
    # pebbles and litter
    from hen_set import puff
    pm = mat('pebble', C('8A6A50'), rough=.9, bump=.5, bscale=40, noise=.2, nscale=9); peb = [mesh('pb%d' % i, *puff(r, .02, 5, .7), mats=[pm]) for i in range(4)]; n = 5200; x, y = r.uniform(-6, 6, n), r.uniform(-6.5, 9, n); scatter('pebbles', peb, np.c_[x, y, flat(x, y)], r.uniform(0, 6.28, n), r.lognormal(-.75, .55, n), r.integers(0, 4, n))
    # grass: dry gold, greener at the root; a trodden place in the middle
    gmats = fog(leafmat('grass', .55)); DRY = [(C('6E6A2C'), C('C2A04E'), C('E8CB86')), (C('7A6A34'), C('CBA65A'), C('EBD39A')), (C('5E6B2A'), C('A6A048'), C('DCC27A'))]
    pr = [mesh('tuft%d' % i, *tuft(r, 46, h, .055, DRY[i % 3]), [gmats]) for i, h in enumerate((.42, .55, .34, .62, .48, .28))]; sh = [mesh('short%d' % i, *tuft(r, 40, .13, .09, DRY[(i + 1) % 3], .0), [gmats]) for i in range(3)]
    def field_(x0, x1, y0, y1, n, lo, hi, thin=0.):
        x, y = r.uniform(x0, x1, n), r.uniform(y0, y1, n); g = np.sin(x * .55 + 2) * np.sin(y * .47 + 1) + .6 * np.sin(x * 1.3 - y * .9); rr = np.hypot(x * .80, y * 1.15) + .35 * np.sin(np.arctan2(y, x) * 3 + 1) + .18 * np.sin(np.arctan2(y, x) * 7); k = (r.random(n) < np.clip((rr - 1.75 * clear) / 1.7, 0.02, 1) * np.clip(.62 + .35 * g, .12, 1)); return x[k], y[k], r.uniform(lo, hi, k.sum()) * np.clip(.6 + .22 * (rr[k] - 1.6), .55, 1.) 
    P = [field_(near[0], near[1], near[2], near[3], int(30000 * dens), .7, 1.25), field_(-34, 34, 22, 75, int(17000 * dens), 1.0, 1.7)]; x, y, s = (np.concatenate(q) for q in zip(*P)); dry = np.ones(len(x), bool) if wet is None else ((x - wet[0]) / 1.55) ** 2 + ((y - wet[1]) / 2.5) ** 2 + .25 * np.sin(x * 5) * np.sin(y * 4) > 1; x, y, s = x[dry], y[dry], s[dry]; n = len(x); scatter('grass', pr, np.c_[x, y, flat(x, y) - .01], r.uniform(0, 6.28, n), s, r.integers(0, len(pr), n), .30)
    n = int(12000 * dens); x, y = r.uniform(-6, 6, n), r.uniform(-6, 10, n); k = r.random(n) < np.clip((np.hypot(x * .8, y * 1.1) - .9) / 2.4, .05, .8); k = k if wet is None else k & (((x - wet[0]) / 1.5) ** 2 + ((y - wet[1]) / 2.35) ** 2 > 1); x, y = x[k], y[k]; n = len(x); scatter('shortgrass', sh, np.c_[x, y, flat(x, y)], r.uniform(0, 6.28, n), r.uniform(.5, 1.2, n), r.integers(0, 3, n), .15)
    # trees: two worth looking at, many far away
    bk = fog(mat('bark', rough=.95, bump=.8, bscale=18)); lm = fog(leafmat('leaves', .45)); sp = [mesh('spray%d' % i, *spray(r), [lm]) for i in range(4)]; T_ = [acacia(s) for s in (4, 9, 21)]; TB = [mesh('trunk%d' % i, *t[0], [bk]) for i, t in enumerate(T_)]; LP, LR, LS = [], [], []
    spots = [(-7.5, 17., 1.05, 0), (9.5, 24., 1.25, 1), (3.5, 46., 1.2, 2), (-19., 38., 1.3, 1), (20., 60., 1.3, 0)] + [(r.uniform(-110, 110), r.uniform(75, 330), r.uniform(.9, 1.6), int(r.integers(0, 3))) for _ in range(46)]
    for i, (x, y, s, k) in enumerate(spots):
        a = r.uniform(0, 6.28); M = T(x, y, -.1 if y < 48 else -.4) @ R('z', a) @ S(s); o = bpy.data.objects.new('tr', TB[k].data); bpy.context.collection.objects.link(o); o.matrix_world = Matrix(M.tolist()); tp = ap(M, T_[k][1]); m = 7 if y < 30 else 4 if y < 75 else 2
        for q in tp:
            for _ in range(m): LP.append(q + r.normal(0, 1, 3) * [.30 * s, .30 * s, .07 * s]); LR.append(r.uniform(0, 6.28)); LS.append(s * r.uniform(.8, 1.4) * (1. if y < 75 else 1.7))
    for o in TB: o.location = (0, 0, -60)
    n = len(LP); scatter('leaves', sp, LP, LR, LS, r.integers(0, 4, n)); print('grass %d, leaves %d' % (len(P[0][0]) + len(P[1][0]), n), flush=True)
    # sky and sun
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; N, L = nt.nodes.new, nt.links.new; bg = nt.nodes['Background']; sk = N('ShaderNodeTexSky'); print([e.identifier for e in sk.bl_rna.properties['sky_type'].enum_items], flush=True); sk.sky_type = 'MULTIPLE_SCATTERING' if 'MULTIPLE_SCATTERING' in [e.identifier for e in sk.bl_rna.properties['sky_type'].enum_items] else 'NISHITA'
    el, az = math.radians(sun_el), math.radians(sun_az); sk.sun_elevation = el; sk.sun_disc = False; sk.sun_rotation = -az
    for k, v in (('air_density', 1.6), ('dust_density', 3.5), ('aerosol_density', 3.5), ('ozone_density', 1.5)):
        if hasattr(sk, k): setattr(sk, k, v)
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1., 1., 5.5); L(tc.outputs['Generated'], mp.inputs[0]); cn = N('ShaderNodeTexNoise'); cn.inputs['Scale'].default_value = 2.3; cn.inputs['Detail'].default_value = 9; cn.inputs['Roughness'].default_value = .58; cn.inputs['Distortion'].default_value = .5; L(mp.outputs[0], cn.inputs[0]); cr = N('ShaderNodeMapRange'); cr.interpolation_type = 'SMOOTHSTEP'; cr.inputs['From Min'].default_value = .50; cr.inputs['From Max'].default_value = .74; cr.inputs['To Max'].default_value = .85; L(cn.outputs[0], cr.inputs[0]); mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(cr.outputs[0], mx.inputs[0]); I = [i for i in mx.inputs if i.type == 'RGBA']; L(sk.outputs[0], I[0]); ex = N('ShaderNodeVectorMath'); ex.operation = 'MULTIPLY_ADD'; L(sk.outputs[0], ex.inputs[0]); ex.inputs[1].default_value = (1.5, 1.35, 1.3); ex.inputs[2].default_value = (.55, .33, .24); L(ex.outputs[0], I[1]); wa = N('ShaderNodeVectorMath'); wa.operation = 'MULTIPLY'; wa.inputs[1].default_value = (1.14, .88, .62); L([o for o in mx.outputs if o.type == 'RGBA'][0], wa.inputs[0]); L(wa.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .32
    d = V(-math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)); l = bpy.data.lights.new('sun', 'SUN'); l.energy = 7.; l.angle = math.radians(.9); l.color = (1., .66, .36); o = bpy.data.objects.new('sun', l); bpy.context.collection.objects.link(o); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(-d).to_track_quat('-Z', 'Y')
    ak = air().nodes['sky']
    for k in ('sky_type', 'sun_elevation', 'sun_disc', 'sun_rotation', 'air_density', 'dust_density', 'aerosol_density', 'ozone_density'):
        if hasattr(sk, k): setattr(ak, k, getattr(sk, k))
    # the disc itself, in the haze
    X, q = uv_sphere(1, 40, 30); dm = mat('disc', C('000000'), emit=16., emitcol=(1., .56, .20)); so = mesh('disc', X * 13 + d * 900, q, mats=[dm]); so.visible_shadow = so.visible_diffuse = so.visible_glossy = False
    return dict(sun=l, sky=sk, bg=bg, dir=d, haze=[air().nodes['haze']], airnight=air().nodes['night'])
