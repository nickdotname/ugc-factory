"""The farm of the hen film: by day a field with sunflowers and a coop, on the drop a barn that opens into a rave."""
from cast import *
import random


def grass(rng, n=46, h=.17, spread=.17, cols=('4E9A2C', 'B9DE58')):
    a, b = np.array(C(cols[0])), np.array(C(cols[1])); V_, F_, C_ = [], [], []; k = 0
    for _ in range(n):
        p = rng.normal(0, spread * .5, 2); L = h * rng.uniform(.5, 1.25); d = rng.uniform(0, 6.28); bend = rng.uniform(.15, .6) * L; w = rng.uniform(.006, .011); dx, dy = math.cos(d), math.sin(d); px, py = -dy * w, dx * w; tint = rng.uniform(.82, 1.12)
        for i, x in enumerate((0, .4, .75, 1.)):
            c = (p[0] + dx * bend * x * x, p[1] + dy * bend * x * x, L * x * (1 - .12 * x)); q = 1 - x ** 1.6; V_ += [(c[0] - px * q, c[1] - py * q, c[2]), (c[0] + px * q, c[1] + py * q, c[2])]; C_ += [np.clip((a + (b - a) * x) * tint, 0, 1)] * 2
            if i < 3: F_.append((k + 2 * i, k + 2 * i + 1, k + 2 * i + 3, k + 2 * i + 2))
        k += 8
    return np.array(V_), F_, np.array(C_)


def merge(L):
    V_, F_, C_, k = [], [], [], 0
    for v, f, c in L: v = np.asarray(v, float); V_.append(v); F_ += [tuple(int(a) + k for a in q) for q in f]; C_.append(np.broadcast_to(np.asarray(c, float), (len(v), 3))); k += len(v)
    return np.concatenate(V_), F_, np.concatenate(C_)
def cuboid(c, h, col, M=None, bev=.015):
    """A box with broken edges."""
    c, h = np.asarray(c, float), np.asarray(h, float); b = min(bev, *(h * .45)); P, F = [], []
    for ax in range(3):
        for s in (-1, 1):
            o = [i for i in range(3) if i != ax]; k = len(P)
            for a, d in ((-1, -1), (1, -1), (1, 1), (-1, 1)): p = np.zeros(3); p[ax] = s * h[ax]; p[o[0]] = a * (h[o[0]] - b); p[o[1]] = d * (h[o[1]] - b); P.append(p)
            F.append((k, k + 1, k + 2, k + 3) if (s > 0) == (ax != 1) else (k + 3, k + 2, k + 1, k))
    P = np.array(P); from scipy.spatial import ConvexHull
    H = ConvexHull(P); F = [tuple(q) if np.dot(np.cross(P[q[1]] - P[q[0]], P[q[2]] - P[q[0]]), e[:3]) > 0 else tuple(q[::-1]) for q, e in zip(H.simplices, H.equations)]; v = P if M is None else ap(M, P); return v + c, F, col
def puff(rng, r, n, flat=.7):
    fs = [(ell((rng.uniform(-r, r), rng.uniform(-r * .45, r * .45), rng.uniform(-.1, .55) * r * flat), [r * rng.uniform(.35, .62)] * 3), (1, 1, 1), .22 * r) for _ in range(n)]; v, f, _ = sculpt(fs, (-1.8 * r, -1.3 * r, -.9 * r), (1.8 * r, 1.3 * r, 1.5 * r), r / 11); return v, f
def inst(ob, M):
    o = bpy.data.objects.new(ob.name, ob.data); bpy.context.collection.objects.link(o); o.matrix_world = Matrix(M.tolist()); return o


def field(day):
    """Everything that stands still. day(f) is keyed by the caller."""
    rng = np.random.default_rng(5); matt = mat('matt', rough=.8); wood = mat('wood', rough=.75, bump=.35, bscale=26, noise=.10, nscale=9)
    # ground: grass colour, a clay yard with a soft edge
    n = 150; x = np.linspace(-16, 16, n); X, Y = np.meshgrid(x, x, indexing='ij'); r = np.hypot(X * .82 + .1, Y * 1.05) + .16 * np.sin(3 * np.arctan2(Y, X) + 1) + .10 * np.sin(7 * np.arctan2(Y, X)); yard = np.clip((1.75 - r) / .35, 0, 1); lane = np.clip((.75 + .1 * np.sin(X * 2) - np.abs(Y - .25)) / .3, 0, 1) * (X < 0); k = np.maximum(yard, lane)[..., None]; Z = .02 * np.sin(X * 1.7) * np.sin(Y * 1.3) * (1 - k[..., 0]); col = np.array(C('7DBB3C')) * (1 - k) + np.array(C('D9986A')) * k
    mesh('ground', np.stack([X, Y, Z], -1).reshape(-1, 3), [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(n - 1) for j in range(n - 1)], col.reshape(-1, 3), [mat('ground', rough=.95, bump=.5, bscale=30, noise=.10, nscale=5)])
    gm = mat('grass', rough=.6, spec=.3); G = [mesh('g%d' % i, *grass(rng), [gm]) for i in range(4)]; G += [mesh('t%d' % i, *grass(rng, 30, .30, .13), [gm]) for i in range(2)]
    for o in G: o.location = (0, 0, -9)
    def on(x, y): a = math.atan2(y, x); return math.hypot(x * .82 + .1, y * 1.05) + .16 * math.sin(3 * a + 1) + .10 * math.sin(7 * a) > 1.62 and not (x < 0 and abs(y - .25) < .72)
    for (x0, x1, y0, y1, dens) in ((-2.6, 4.2, -1.9, 5.2, 34), (-7, -2.6, -3.5, 4, 12)):
        for _ in range(int((x1 - x0) * (y1 - y0) * dens)):
            x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
            if on(x, y): inst(G[rng.integers(0, 4) if rng.random() < .93 else rng.integers(4, 6)], T(x, y, 0) @ R('z', rng.uniform(0, 6.28)) @ S(rng.uniform(.75, 1.25)))
    pb = [mesh('stone%d' % i, *puff(rng, .035, 5, .7), mats=[mat('stone%d' % i, C(h), rough=.9, bump=.4, bscale=40)]) for i, h in enumerate(('B98A66', 'E2B78C', '9C8A84'))]; X, q = lathe([(.0035, 0), (.0035, .13)], 5); st_ = mesh('strawbit', X, q, mats=[mat('strawbit', C('F2CF6A'), rough=.7)])
    for o in pb + [st_]: o.location = (0, 0, -9)
    for i in range(420):
        x, y = rng.uniform(-2.2, 2.6), rng.uniform(-1.9, 1.9)
        if not on(x, y): inst(pb[i % 3], T(x, y, 0) @ R('z', rng.uniform(0, 6)) @ S(rng.uniform(.2, .8))) if i % 2 else inst(st_, T(x, y, .006) @ R('z', rng.uniform(0, 6.28)) @ R('y', 1.52) @ S(1, 1, rng.uniform(.4, 1.2)))
    # a fence, sunflowers, a coop on legs, round trees, hills
    W = C('F6E3BF'); L = []
    for i in range(16): L.append(cuboid((-3.2 + i * .62, 1.95, .34), (.045, .03, .36), W))
    for z in (.26, .52): L.append(cuboid((1.4, 1.98, z), (4.8, .018, .045), W))
    v, f, c = merge(L); mesh('fence', v, f, c, [wood], smooth=False)
    st = []; v, f, c = sculpt([(ell((0, 0, 0), (.055, .125, .125)), C('5B3417'), 0)], (-.1, -.16, -.16), (.1, .16, .16), .014); st.append((v, f, c)); lv, lf = leaf(.17, .085, 5, .15)
    for k, m in ((17, 1.), (17, .82)):
        for i in range(k): a = 6.283 * (i + .5 * (m < 1)) / k; fr = frame(V(.012 * m, math.cos(a) * .10, math.sin(a) * .10), V(.18, math.cos(a), math.sin(a)), (1, 0, 0)); st.append((ap(fr, lv * m * 1.15), lf, C('FFC61A') if m == 1 else C('F59B12')))
    hd = merge(st); stem = [(ap(np.eye(4), uvc) , q, C('4C8A2B')) for uvc, q in [lathe([(.022, 0), (.018, 1.0)], 10)]]; l2, l3 = leaf(.34, .20, 5, -.35); stem += [(ap(T(0, 0, z) @ R('z', a), l2), l3, C('5FA534')) for z, a in ((.35, .4), (.5, 3.4), (.68, 1.8), (.26, 5.))]; stem.append((ap(T(.03, 0, 1.02) @ R('y', .15), hd[0]), hd[1], hd[2])); SF = mesh('sunflower', *merge(stem), [mat('petal', rough=.6, sss=.05)]); SF.location = (0, 0, -9)
    SFS, TR, HL = [], [], []
    for i in range(26): x = -3.1 + i * .30 + rng.normal(0, .06); inst(SF, T(x, 2.35 + rng.uniform(0, .5), 0) @ R('z', -1.25 + rng.normal(0, .25)) @ S(rng.uniform(1.0, 1.35))); SFS.append(bpy.context.collection.objects[-1])
    L = [cuboid((0, 0, 1.0), (.62, .42, .36), C('F2A7A0'))] + [cuboid((x, y, .32), (.04, .04, .34), W) for x in (-.5, .5) for y in (-.32, .32)] + [cuboid((x, 0, 1.55), (.42, .55, .03), C('4F7FA8'), R('y', a)) for x, a in ((-.34, -.62), (.34, .62))] + [cuboid((0, -.43, .95), (.15, .02, .20), C('47202B')), cuboid((0, -.62, .45), (.12, .34, .015), W, R('x', .9))] + [cuboid((0, -.44, 1.2), (.22, .02, .03), W)]
    v, f, c = merge(L); o = mesh('coop', v, f, c, [wood], smooth=False); o.location = (1.35, 3.6, 0); o.rotation_euler[2] = -.25
    for i, (x, y, s) in enumerate([(-2.6, 5.4, 1.), (-.4, 6.6, 1.15), (3.4, 5.6, .95), (5.2, 7.2, 1.2), (-5.0, 7.5, 1.2), (-8.5, 4.6, 1.3), (-8.0, -3.8, 1.2), (-9.5, -6, 1.5), (-5.4, 4.6, 1.25), (-7.0, 6.4, 1.4), (-5.6, -3.4, 1.15)]):
        v, f = puff(rng, .95 * s, 9, 1.); g = np.array(C(('4FA63A', '6BBB3F', '3F9A4B')[i % 3])); lf_ = plume(v, f, np.tile(g * 1.1, (len(v), 1)), .10 * s, .30 * s, .20 * s, lambda p: V(.2, -.2, -1), lambda p: True, i, .13, .35); o = mesh('tree', *merge([(v, f, g * .75), lf_]), [mat('leaves%d' % i, rough=.6, sss=.05)]); o.location = (x, y, 1.95 * s); X, q = lathe([(.16 * s, 0), (.11 * s, .6), (.10 * s, 1.6 * s)], 14); t = mesh('trunk', X, q, mats=[mat('bark', C('8A5A3A'), rough=.9)]); t.location = (x, y, 0); TR += [o, t]
    for i, (x, y, rx, rz, h) in enumerate([(-6, 15, 11, 3.2, '86C748'), (7, 17, 12, 4.2, 'A2D65A'), (0, 24, 16, 6.2, '6FB85B'), (-17, 4, 9, 3.4, '86C748'), (-19, -6, 9, 4.2, 'A2D65A'), (-26, 0, 14, 6.5, '6FB85B'), (-13, 9.5, 5.5, 3.0, 'A2D65A'), (-13, -9, 5.5, 3.0, '86C748'), (-22, 14, 9, 5.6, '86C748')]):
        X, q = uv_sphere(1, 48, 28); HL.append(mesh('hill', X[:, [1, 0, 2]] * [rx, rx * .6 if i < 3 else rx, rz] + [x, y, -.4], q, mats=[mat('hill%d' % i, C(h), rough=.9, noise=.12, nscale=1.2)]))
    cm = mat('cloud', C('8A8A8A'), rough=1., emit=.62, emitcol=(.93, .97, 1))
    CL = []
    for x, y, z, s in ((-3.5, 20, 9.2, 1.7), (3.6, 22, 11.5, 2.2), (-.5, 24, 14.5, 1.4), (-20, 6, 9, 2.), (-22, -5, 12, 2.2)):
        v, f = puff(rng, s, 8, .7); o = mesh('cloud', v, f, mats=[cm]); o.location = (x, y, z); o.rotation_euler[2] = 0 if y > 15 else 1.57; CL.append(o)
    return dict(cloudmat=cm, clouds=CL, sun=SFS, trees=TR, hills=HL, coop=[bpy.data.objects['coop']], fence=[bpy.data.objects['fence']])


def barn():
    """The front wall stands at x = 0 facing +x; two doors that slide apart; the light inside."""
    B, B2, W, wood = C('2F8C95'), C('287C86'), C('FBE9C8'), mat('barnwood', rough=.6, bump=.35, bscale=18, noise=.08, nscale=5); L = []; hw, he, hr = 2.25, 2.35, 3.95; dw, dh = 1.02, 1.95
    n = 26
    for i in range(n):
        y = -hw + (i + .5) * 2 * hw / n; top = he + (hr - he) * (1 - abs(y) / hw) ** .8; z0 = dh if abs(y) < dw else 0.; L.append(cuboid((0, y, (z0 + top) / 2), (.04, hw / n - .006, (top - z0) / 2), B if i % 2 else B2))
    for y in (-dw - .06, dw + .06): L.append(cuboid((.07, y, dh / 2), (.04, .07, dh / 2 + .06), W))
    L.append(cuboid((.07, 0, dh + .06), (.04, dw + .16, .07), W))
    for s in (-1, 1): p, q = V(0, s * (hw + .1), he - .06), V(0, 0, hr + .06); d = q - p; L.append(cuboid((.10, (p[1] + q[1]) / 2, (p[2] + q[2]) / 2), (np.linalg.norm(d) / 2 + .08, .06, .09), W, frame((0, 0, 0), d, (1, 0, 0)))); L.append(cuboid((-1.6, (p[1] + q[1]) / 2, (p[2] + q[2]) / 2 + .08), (np.linalg.norm(d) / 2 + .16, 1.8, .06), C('5A3350'), frame((0, 0, 0), d, (1, 0, 0)))); L.append(cuboid((-1.6, s * hw, he / 2), (1.6, .04, he / 2), B2)); L.append(cuboid((.07, s * (hw - .05), he / 2), (.04, .07, he / 2), W))
    L += [cuboid((.07, 0, 2.85), (.04, .34, .34), W), cuboid((.10, 0, 2.85), (.03, .26, .26), C('47202B'))]
    v, f, c = merge(L); mesh('barn', v, f, c, [wood], smooth=False); D = []
    for s in (-1, 1):
        P = [cuboid((0, -dw / 2 + (i + .5) * dw / 6, dh / 2), (.03, dw / 12 - .004, dh / 2), C('F0B23A') if i % 2 else C('E6A42C')) for i in range(6)]; Z = [(z, .055) for z in (.08, dh - .08)]; P += [cuboid((.045, 0, z), (.02, dw / 2 - .01, .055), W) for z, _ in Z] + [cuboid((.045, 0, dh / 2), (math.hypot(dw, dh - .2) / 2 - .06, .02, .05), W, frame((0, 0, 0), V(0, dw - .1, s * (dh - .2)), (1, 0, 0)))]
        v, f, c = merge(P); o = mesh('door', v, f, c, [wood], smooth=False); D.append(o)
    return D


def world(sc):
    """Day and night in one sky; returns the value to key (0 day, 1 night)."""
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; N, L = nt.nodes.new, nt.links.new; bg = nt.nodes['Background']; tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sp.inputs[0]); k = N('ShaderNodeValue'); k.name = 'night'; mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(k.outputs[0], mx.inputs[0])
    for j, st in enumerate((((.0, 'CFF1FF'), (.10, 'A6E3FF'), (.45, '3FA9F5'), (1., '2A7FE0')), ((.0, '6A2A8C'), (.12, '43207E'), (.45, '1B1450'), (1., '0E0A33')))):
        r = N('ShaderNodeValToRGB'); r.color_ramp.elements.remove(r.color_ramp.elements[0]); r.color_ramp.elements[0].position = st[0][0]; r.color_ramp.elements[0].color = (*C(st[0][1]), 1)
        for x, h in st[1:]: e = r.color_ramp.elements.new(x); e.color = (*C(h), 1)
        L(sp.outputs[2], r.inputs[0]); L(r.outputs[0], [i for i in mx.inputs if i.type == 'RGBA'][j])
    L([o for o in mx.outputs if o.type == 'RGBA'][0], bg.inputs[0]); bg.inputs[1].default_value = .95; return k, bg


def lamp(kind, name, at, to, col, e, size=.3, spot=.9, blend=.6):
    l = bpy.data.lights.new(name, kind); l.color = col; l.energy = e; o = bpy.data.objects.new(name, l); bpy.context.collection.objects.link(o); o.location = at; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y')
    if kind == 'SUN': l.angle = size
    elif kind == 'AREA': l.size = size
    else: l.shadow_soft_size = size
    if kind == 'SPOT': l.spot_size, l.spot_blend = spot, blend
    return o


def beam(name, col, L=7., r=.62, e=1.):
    """A shaft of light: along +z, bright at the root, clear at the end and at its edges."""
    X, q = lathe([(.03 + (r - .03) * i / 8, L * i / 8) for i in range(9)], 28); m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, K = nt.nodes.new, nt.links.new; nt.nodes.clear(); out = N('ShaderNodeOutputMaterial'); ad = N('ShaderNodeAddShader'); tr = N('ShaderNodeBsdfTransparent'); em = N('ShaderNodeEmission'); em.inputs[0].default_value = (*col, 1); tc = N('ShaderNodeTexCoord'); sp = N('ShaderNodeSeparateXYZ'); K(tc.outputs['Object'], sp.inputs[0]); mr = N('ShaderNodeMapRange'); mr.inputs['From Max'].default_value = L; mr.inputs['To Min'].default_value = 1.; mr.inputs['To Max'].default_value = 0.; K(sp.outputs[2], mr.inputs[0]); lw = N('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .35; iv = N('ShaderNodeMath'); iv.operation = 'SUBTRACT'; iv.inputs[0].default_value = 1.; K(lw.outputs['Facing'], iv.inputs[1]); p2 = N('ShaderNodeMath'); p2.operation = 'POWER'; p2.inputs[1].default_value = 2.2; K(iv.outputs[0], p2.inputs[0]); mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; K(mr.outputs[0], mu.inputs[0]); K(p2.outputs[0], mu.inputs[1]); g = N('ShaderNodeMath'); g.operation = 'MULTIPLY'; g.name = 'gain'; g.inputs[1].default_value = e; K(mu.outputs[0], g.inputs[0]); K(g.outputs[0], em.inputs[1]); K(em.outputs[0], ad.inputs[0]); K(tr.outputs[0], ad.inputs[1]); K(ad.outputs[0], out.inputs[0])
    o = mesh(name, X, q, mats=[m]); o.visible_shadow = False; o.visible_diffuse = o.visible_glossy = False; return o, g


def speaker(s=.30):
    """A loudspeaker box, its cone towards -x... the front is +x after turning; returns the object."""
    K, O = C('2B2530'), C('FF7A3C'); L = []; v, f, c = sculpt([(box((0, 0, 0), (s * .42, s * .5, s * .62), s * .07), C('E8483F'), 0)], (-.3 * s * 2, -.34 * s * 2, -.40 * s * 2), (.6 * s, .68 * s, .8 * s), s * .035); L.append((v, f, c))
    for z, r in ((-.14, .36), (.36, .17)):
        X, q = lathe([(r * s * 1.12, 0), (r * s * 1.1, .05 * s), (r * s * .95, .06 * s), (r * s * .82, .03 * s), (r * s * .35, -.06 * s)], 36); cc = np.where((np.arange(len(X)) < 36 * 3)[:, None], C('FBE9C8'), K); q = [p[::-1] for p in q]; M = T(s * .42, 0, z * s) @ np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]); L.append((ap(M, X), q, cc)); X, q = uv_sphere(r * s * .38, 20, 14); L.append((X * [.55, 1, 1] + [s * .42 - .03 * s, 0, z * s], q, O))
    for y in (-.5, .5): L.append((cuboid((0, y * s * .6, s * .68), (.02 * s, .02 * s, .08 * s), C('C9C9D2'))))
    L.append(cuboid((0, 0, s * .76), (.03 * s, s * .33, .03 * s), C('C9C9D2'))); return mesh('speaker', *merge(L), [mat('plastic', rough=.3, coat=.6)])


def cone(r=.215):
    """The loudspeaker in the hen's chest: a frame, and the moving part apart. Facing +x."""
    M = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]); X, q = lathe([(r * 1.10, -.05), (r * 1.13, .0), (r * 1.08, .03), (r * .97, .035), (r * .93, .012)], 56); a = [(ap(M, X), [p[::-1] for p in q], C('FBE9C8'))]
    for i in range(8): an = 6.283 * i / 8; Y, q2 = uv_sphere(.011, 10, 8); a.append((Y * [.6, 1, 1] + [.035, r * 1.03 * math.cos(an), r * 1.03 * math.sin(an)], q2, C('8A6A4A')))
    fr = mesh('coneframe', *merge(a), [mat('rim', rough=.25, coat=.8)]); X, q = lathe([(r * .95, .010), (r * .90, .032), (r * .82, .034), (r * .76, .008), (r * .40, -.045), (r * .36, -.05)], 56); b = [(ap(M, X), [p[::-1] for p in q], np.where((np.arange(len(X)) < 56 * 4)[:, None], C('2B2530'), C('4B3F55')))]; Y, q = uv_sphere(r * .39, 32, 20); b.append((Y * [.55, 1, 1] + [-.045, 0, 0], q, C('FF5A36'))); return fr, mesh('cone', *merge(b), [mat('conem', rough=.35, coat=.4)])


def cob():
    L = [(uv_sphere(1, 24, 20)[0] * [.17, .052, .052], uv_sphere(1, 24, 20)[1], C('F2B01E'))]; r = np.random.default_rng(2)
    for i in range(17):
        x = -.145 + i * .018; R_ = .055 * math.sqrt(max(.05, 1 - (x / .175) ** 2))
        for j in range(12): a = 6.283 * (j + .0 * (i % 2)) / 12; Y, q = uv_sphere(1, 8, 6); L.append((Y * [.0105, .0135, .0115] + [x, R_ * math.cos(a), R_ * math.sin(a)], q, np.array(C('FFD43A')) * r.uniform(.9, 1.05)))
    lv, lf = leaf(.30, .11, 6, -.30, .5)
    for i in range(5): a = 6.283 * i / 5 + .3; M = T(-.17, 0, 0) @ R('x', a) @ T(0, 0, .02) @ R('y', -.55 if i % 2 else -.32); L.append((ap(M, lv), lf, C('7CBF3F') if i % 2 else C('9BD455')))
    L.append((cuboid((-.21, 0, 0), (.05, .014, .014), C('8DB94A')))); return mesh('cob', *merge(L), [mat('cob', rough=.35, coat=.3, sss=.1)])


def shades():
    v, f, c = sculpt([(box((.02, y * .098, 0), (.014, .078, .055), .03, R('z', y * .30)), INK, 0) for y in (-1, 1)] + [(cap((.045, -.03, .025), (.045, .03, .025), .012), INK, .012)] + [(cap((.0, y * .165, .03), (-.20, y * .175, .02), .011), INK, .008) for y in (-1, 1)], (-.24, -.22, -.09), (.09, .22, .09), .006); return mesh('shades', v, f, c, [mat('shades', rough=.06, coat=1., spec=.8)])


def splat():
    r = np.random.default_rng(3); P = [(ell((0, 0, 0), (.030, .12, .11)), C('FFFDF5'), 0)] + [(cap((.0, math.cos(a) * .08, math.sin(a) * .08), (-.03, math.cos(a) * l, math.sin(a) * l), .028, .020), C('FFFDF5'), .03) for a, l in ((.3, .17), (1.3, .15), (2.4, .17), (3.4, .15), (4.3, .20), (4.95, .24), (5.6, .17))] + [(ell((.03, .01, .01), (.042, .058, .055)), C('FFB114'), .006)]; v, f, c = sculpt(P, (-.12, -.26, -.32), (.12, .26, .26), .008); return mesh('splat', v, f, c, [mat('eggwhite', rough=.1, coat=.9, sss=.2)])
