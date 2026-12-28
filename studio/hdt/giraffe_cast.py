"""The clay giraffe of the giraffe film, faces +x, about 2.2 high: skin (clay, x-ray, heat, paint), what is inside it, and the calf (the same animal, other lengths)."""
from cast import *
from hen_set import merge, cuboid, inst, lamp

CLAY, CLAY2, PATCH, LINE = C('EFD27C'), C('D9B25A'), C('A5541F'), C('F6E3B4')
NB, NH = V(.27, 0, 1.13), V(.50, 0, 2.00)                                       # the neck's ends at rest
FRONT, HIND = V(.23, .105, .98), V(-.25, .10, .93)                              # hips; the hooves stand under them
BONE, BLOOD, VEIN, NERVE = C('FBF3DF'), C('E3182D'), C('3E63D8'), C('FFD91A')


def neck_s(P): d = NH - NB; s = ((P - NB) @ d) / (d @ d); near = np.clip((P[:, 0] - (.10 + .20 * np.clip(s, 0, 1))) / .10, 0, 1); s = np.clip((s - .02) / .98, 0, 1) * near; return s
def leg_w(P):
    """For every point: which leg (0..3), how much it belongs to it."""
    i = (P[:, 0] < 0).astype(int) * 2 + (P[:, 1] > 0); hx = np.where(P[:, 0] > 0, FRONT[0], HIND[0]); hz = np.where(P[:, 0] > 0, FRONT[2], HIND[2]); d = np.hypot(P[:, 0] - hx, np.abs(P[:, 1]) - .105); w = np.clip((hz - .02 - P[:, 2]) / .24, 0, 1) * np.clip((.24 - d) / .08, 0, 1); w = np.where(P[:, 2] < .66, 1, w); return i, w * w * (3 - 2 * w)


class Pose(dict):
    """body: 4x4 over the rest place, head (4x4: the skull's joint), feet [4 x (x, y, z)], leg (length 0..), fat, t0, t1 (how stiff the neck leaves the body and meets the head)."""


def warp(p, P, s=None, li=None, lw=None, swell=None):
    """The skin's own bending, for any points given in the rest pose."""
    B = p.get('body', np.eye(4)); H = p.get('head', T(NH)); s = neck_s(P) if s is None else s; li, lw = (leg_w(P) if li is None else (li, lw)); O = ap(B, P); d = NH - NB
    h0, h1 = ap(B, NB[None])[0], H[:3, 3]; L = np.linalg.norm(h1 - h0); m0, m1 = B[:3, :3] @ d / np.linalg.norm(d) * L * p.get('t0', 1.1), H[:3, :3] @ d / np.linalg.norm(d) * L * p.get('t1', .9)
    k = s > 0
    if k.any():
        u = s[k][:, None]; c = (2 * u ** 3 - 3 * u ** 2 + 1) * h0 + (u ** 3 - 2 * u ** 2 + u) * m0 + (3 * u ** 2 - 2 * u ** 3) * h1 + (u ** 3 - u ** 2) * m1; tg = (6 * u ** 2 - 6 * u) * h0 + (3 * u ** 2 - 4 * u + 1) * m0 + (-6 * u ** 2 + 6 * u) * h1 + (3 * u ** 2 - 2 * u) * m1; tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9
        Rb, Rh = B[:3, :3], H[:3, :3]; n = 16; f = s[k] * n; i0 = np.clip(f.astype(int), 0, n - 1); fr = (f - i0)[:, None, None]; tab = np.stack([slerp_s(Rb, Rh, i / n) for i in range(n + 1)]); M = tab[i0] * (1 - fr) + tab[i0 + 1] * fr
        a = np.einsum('nij,j->ni', M, d / np.linalg.norm(d)); v = np.cross(a, tg); cc = np.einsum('ni,ni->n', a, tg)[:, None]; off = P[k] - (NB + d * u); th = 1 + (p.get('neckfat', 1.) - 1) * np.clip(u * 3, 0, 1) ** 2 * np.clip((1 - u) * 5, 0, 1) ** 2; ax = d / np.linalg.norm(d); al = (off @ ax)[:, None] * ax; off = al + (off - al) * th; w = np.einsum('nij,nj->ni', M, off); bend = np.clip(4 * u * (1 - u) * 1.5, 0, 1); r = w * cc + np.cross(v, w) + v * np.einsum('ni,ni->n', v, w)[:, None] / (1 + cc + 1e-6); O[k] = c + w * (1 - bend) + r * bend
    past = (P - NH) @ d > 0; m = past & (s > .99); O[m] = ap(H @ T(-NH), P[m])
    for i in range(4):
        q = (li == i) & (lw > 0)
        if not q.any(): continue
        y = -1 if i % 2 == 0 else 1; hip = (FRONT if i < 2 else HIND) * V(1, y, 1); hw = ap(B, hip[None])[0]; ft = np.asarray(p['feet'][i] if 'feet' in p else hip * V(1, 1, 0), float); kl = p.get('leg', 1.); l = hip[2] * .5 * kl
        kn = ik(hw, ft, l * 1.001, l * 1.001, B[:3, :3] @ V(1 if i < 2 else -1, 0, 0) + 1e-3); f0, f1 = frame(hw, hw - kn, (0, 1e-3, 1) if abs((hw - kn)[2]) < .2 else (-1, 0, 0)), frame(kn, kn - ft, (0, 1e-3, 1) if abs((kn - ft)[2]) < .2 else (-1, 0, 0))
        def seg(F_, top, ln_, tgt, Q): e = np.c_[(Q[:, 2] - top), Q[:, 1] - hip[1], Q[:, 0] - hip[0]]; return F_[:3, 3] + np.outer(e[:, 0] * tgt / ln_, F_[:3, 0]) + np.outer(e[:, 1], F_[:3, 1] * np.sign(F_[1, 1] or 1)) + np.outer(e[:, 2], np.cross(F_[:3, 1] * np.sign(F_[1, 1] or 1), F_[:3, 0]))
        Q = P[q]; h2 = hip[2] / 2; A_ = seg(f0, hip[2], h2, np.linalg.norm(hw - kn), Q); B_ = seg(f1, h2, h2, np.linalg.norm(kn - ft), Q); w = np.clip((h2 + .05 - Q[:, 2]) / .10, 0, 1)[:, None]; w = w * w * (3 - 2 * w); X = A_ * (1 - w) + B_ * w
        hoof = np.clip((.10 - Q[:, 2]) / .05, 0, 1)[:, None]; X = X * (1 - hoof) + (ft + (Q - hip * V(1, 1, 0))) * hoof; g = lw[q][:, None]; O[q] = O[q] * (1 - g) + X * g
    return O


def patches(P, seed=4, n=170):
    """The coat: big blocks, pale lines between them, smaller down the legs, none on the muzzle. -> colour, the order in which each block is painted."""
    r = np.random.default_rng(seed); c = P[r.choice(len(P), n * 14)]; keep = []
    for q in c:
        g = .175 if q[2] > .75 and q[2] < 1.4 else .125 if q[2] > 1.2 else .085
        if q[2] < .30 or (q[0] > .66 and q[2] > 1.8): continue
        if all(np.linalg.norm(q - z) > g for z in keep): keep.append(q)
    K = np.array(keep); D = np.stack([np.linalg.norm(P - k, axis=1) + .012 * np.sin(P[:, 0] * 40 + i) * np.sin(P[:, 2] * 37 + i * 2) for i, k in enumerate(K)], 1); o = np.sort(D, 1); a = np.argmin(D, 1); line = np.clip((o[:, 1] - o[:, 0] - .016) / .014, 0, 1) * np.clip((P[:, 2] - .24) / .06, 0, 1) * np.clip(1 - (P[:, 0] - .62) / .05, 0, 1) * np.clip((.17 - o[:, 0]) / .02, 0, 1); tint = r.uniform(.8, 1.2, len(K)); return line, r.permutation(len(K))[a] / len(K), tint[a]


class Giraffe(Body):
    EYE = V(.585, .098, 2.125)
    def __init__(s, seed=4):
        super().__init__(); H0 = NH
        P = [(ell((-.02, 0, 1.07), (.36, .205, .235)), CLAY, 0), (ell((.17, 0, 1.12), (.20, .185, .25)), CLAY, .10), (ell((-.25, 0, 1.0), (.17, .175, .20)), CLAY, .08), (cap(NB + V(-.02, 0, -.02), NH, .150, .080), CLAY, .12),
             (ell((.545, 0, 2.085), (.125, .100, .105)), CLAY, .05), (cap((.56, 0, 2.06), (.78, 0, 1.985), .090, .062), CLAY, .05), (ell((.80, 0, 1.985), (.066, .070, .055)), CLAY, .03)]
        for y in (-1, 1):
            P += [(chain([FRONT * V(1, y, 1), (.23, y * .105, .52), (.23, y * .105, .10)], [.105, .058, .046]), CLAY, .07), (chain([HIND * V(1, y, 1), (-.25, y * .10, .50), (-.25, y * .10, .10)], [.120, .056, .046]), CLAY, .07), (ell((.23, y * .105, .50), (.066, .062, .07)), CLAY, .03), (ell((.24, y * .105, .055), (.068, .060, .055)), CLAY, .02), (ell((-.24, y * .10, .055), (.068, .060, .055)), CLAY, .02)]
            P.append((ell((.845, y * .035, 2.015), (.012, .010, .008)), C('6B4326'), None if False else .004))
        v, f, c = sculpt(P, (-.52, -.32, -.01), (.92, .32, 2.30), .0135, soft=.004); s.add('skin', v, f, c); s.line, s.order, s.tint = patches(v, seed)
        s.parts = dict(ear=.0, horn=.0, tail=.0, hoof=.0)
        for y in (-1, 1):
            v, f, c = eyeball(C('2A1A12')); s.add('eye', v, f, c, 1, y=y); v, f = lidshell(1.10); s.add('lid', v, f, CLAY2, 2, y=y); s.add('low', v * [1, 1, -1], [q[::-1] for q in f], CLAY2, 2, y=y)
            v, f, c = sculpt([(ell((0, .10, 0), (.022, .105, .046)), CLAY, 0), (ell((.022, .10, 0), (.014, .075, .028)), C('F3B79A'), .005)], (-.05, -.03, -.07), (.06, .23, .07), .007); s.add('ear', v * [1, y, 1], f if y > 0 else f[:, ::-1], c, 2, y=y)
            v, f, c = sculpt([(cap((0, 0, 0), (-.012, 0, .105), .024, .020), CLAY, 0), (ell((-.014, 0, .125), (.032, .032, .028)), C('4A2A1A'), .008)], (-.06, -.05, -.04), (.05, .05, .17), .006); s.add('horn', v, f, c, 2, y=y)
        v, f, c = sculpt([(chain([(0, 0, 0), (-.05, 0, -.10), (-.06, 0, -.30)], [.030, .020, .014]), CLAY, 0), (ell((-.062, 0, -.38), (.034, .030, .095)), C('4A2A1A'), .01)], (-.14, -.06, -.50), (.06, .06, .05), .008); s.add('tail', v, f, c, 2)
        # a short mane, a row of clay tufts
        for i in range(17): q = NB + (NH - NB) * (.06 + .055 * i); n = V(-.96, 0, .25); r = .150 + (.08 - .150) * (.06 + .055 * i); fr = frame(q + n * (r - .012), n + V(0, 0, .35), (0, 1, 0)); X, q2 = uv_sphere(1, 12, 10); s.add('mane', ap(fr, X * [.055, .016, .034]), q2, C('7A3B17'), 2)
    def pose(s, p, P):
        O = P.copy(); g = lambda k, d=0.: p.get(k, d); a, b = s.tag['skin'][0]; X = P[a:b]
        if not hasattr(s, 'w'): s.w = (neck_s(X), *leg_w(X)); s.n0 = normals(X, np.array([q for q in s.f if max(q) < b])); from scipy.spatial import cKDTree; ix = cKDTree(X).query(X, 6)[1]; s.n0 = s.n0[ix].sum(1); s.n0 /= np.linalg.norm(s.n0, axis=1, keepdims=True) + 1e-9
        Y = X.copy(); fat, hw = g('fat'), g('headfat')
        if fat: k = np.clip((X[:, 2] - .55) / .3, 0, 1) * np.clip((1.75 - X[:, 2]) / .3, 0, 1); Y += s.n0 * (fat * k)[:, None]
        if hw: Y += s.n0 * (hw * np.clip((X[:, 2] - 1.93) / .12, 0, 1))[:, None]
        for z, w, r in g('leak', []): Y += s.n0 * (r * np.exp(-((X[:, 2] - z) / w) ** 2) * (X[:, 2] < .7))[:, None]    # swollen ankles, a tight sock
        O[a:b] = warp(p, Y, *s.w); B, H = g('body', np.eye(4)), g('head', T(NH)); Hr = H @ T(-NH); hs = lambda M: M
        def put(tag, M, i=None):
            for j, (x, y) in enumerate(s.tag[tag]):
                if i is None or i == j: O[x:y] = ap(M, P[x:y])
        ek = g('eyes', 1.); gz = g('gaze', (0, 0)); e_ = g('ear', 1.); h_ = g('horn', 1.); hf = 1 + g('headfat') * 5
        for i, y in enumerate((-1, 1)):
            E = Hr @ T(V(.545, 0, 2.085)) @ S(hf) @ T(V(-.545, 0, -2.085)) @ T(s.EYE * V(1, y, 1)) @ R('z', y * .95) @ S(.046 * ek); put('eye', E @ R('z', gz[0] - y * .45) @ R('y', gz[1]), i); put('lid', E @ R('y', -.95 + 1.5 * g('lids', .45)), i); put('low', E @ R('y', 1.0 - .8 * g('low')), i)
            put('ear', Hr @ T(.47, y * .075, 2.15) @ R('z', y * .35) @ R('x', y * (.10 + g('earup'))) @ S(max(e_, 1e-3)), i); put('horn', Hr @ T(.515, y * .042, 2.175) @ R('x', -y * .12) @ S(max(h_, 1e-3)), i)
        put('tail', B @ T(-.40, 0, 1.12) @ R('x', g('wag')) @ S(max(1e-3, g('tail', 1.)))); mn = g('mane', 1.)
        for x, y in s.tag['mane']: Q = P[x:y]; c = Q.mean(0); O[x:y] = warp(p, c + (Q - c) * max(mn, 1e-3))
        return O
    def finish(s, name, m):
        """The mesh with its extra layers for the coat."""
        ob = s.make(name, m); me = ob.data; n = len(me.vertices); a, b = s.tag['skin'][0]
        for nm, val in (('line', s.line), ('order', s.order), ('tint', s.tint)): q = np.zeros(n, 'f4'); q[a:b] = val; at = me.attributes.new(nm, 'FLOAT', 'POINT'); at.data.foreach_set('value', q)
        return ob


def skin(name='skin'):
    """Clay with fingerprints; three dials to key: xray 0..1, paint 0..1 (block by block), heat 0..1. Returns material and dials."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; b = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']; dial = {}
    def val(k, v=0.): x = N('ShaderNodeValue'); x.name = k; x.outputs[0].default_value = v; dial[k] = x.outputs[0]; return x.outputs[0]
    def attr(k): x = N('ShaderNodeAttribute'); x.attribute_name = k; return x.outputs['Fac']
    def ma(op, *a):
        x = N('ShaderNodeMath'); x.operation = op
        for i, q in enumerate(a): 
            if isinstance(q, (int, float)): x.inputs[i].default_value = q
            else: L(q, x.inputs[i])
        return x.outputs[0]
    def mixc(k, a, c):
        x = N('ShaderNodeMix'); x.data_type = 'RGBA'; L(k, x.inputs[0]); I = [i for i in x.inputs if i.type == 'RGBA']
        for i, q in zip(I, (a, c)): 
            if isinstance(q, tuple): i.default_value = (*q, 1)
            else: L(q, i)
        return [o for o in x.outputs if o.type == 'RGBA'][0]
    X, PA, HE = val('xray'), val('paint'), val('heat'); vc = N('ShaderNodeVertexColor'); vc.layer_name = 'col'; tc = N('ShaderNodeTexCoord')
    on = ma('MINIMUM', ma('MAXIMUM', ma('MULTIPLY', ma('SUBTRACT', ma('MULTIPLY', PA, 1.08), attr('order')), 14.), 0.), 1.); coat = mixc(ma('MULTIPLY', on, attr('line')), mixc(ma('MULTIPLY', PA, .8), vc.outputs[0], LINE), PATCH)
    no = N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 5.; no.inputs['Detail'].default_value = 5; L(tc.outputs['Object'], no.inputs[0]); hs = N('ShaderNodeHueSaturation'); L(ma('ADD', ma('MULTIPLY', no.outputs[0], .5), .75), hs.inputs['Value']); L(coat, hs.inputs['Color']); L(hs.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .62; b.inputs['Subsurface Weight'].default_value = .06; b.inputs['Subsurface Scale'].default_value = .03
    # the maker's hand: fingerprints and a coarse grain
    wv = N('ShaderNodeTexWave'); wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = 16.; wv.inputs['Distortion'].default_value = 14.; wv.inputs['Detail'].default_value = 2.; wv.inputs['Detail Scale'].default_value = .8; L(tc.outputs['Object'], wv.inputs[0]); n2 = N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 2.6; L(tc.outputs['Object'], n2.inputs[0]); n3 = N('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 90.; L(tc.outputs['Object'], n3.inputs[0]); hgt = ma('ADD', ma('MULTIPLY', wv.outputs['Fac'], ma('MAXIMUM', ma('MULTIPLY', ma('SUBTRACT', n2.outputs[0], .50), 3.), 0.)), ma('MULTIPLY', n3.outputs[0], .5)); bu = N('ShaderNodeBump'); bu.inputs['Strength'].default_value = .28; bu.inputs['Distance'].default_value = .008; L(hgt, bu.inputs['Height']); L(bu.outputs[0], b.inputs['Normal'])
    # heat: hot middle, cool ends
    lw = N('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .45; ra = N('ShaderNodeValToRGB'); L(ma('ADD', ma('MULTIPLY', lw.outputs['Facing'], .75), ma('ADD', ma('MULTIPLY', no.outputs[0], .5), ma('MULTIPLY', ma('SUBTRACT', 1., HE), .9))), ra.inputs[0]); cr = ra.color_ramp; cr.elements[0].color = (*C('FFF7C0'), 1); cr.elements[1].color = (*C('34106B'), 1)
    for x, h in ((.30, 'FFC21A'), (.52, 'FF6A00'), (.72, 'D81E5B')): e = cr.elements.new(x); e.color = (*C(h), 1)
    em = N('ShaderNodeEmission'); L(ra.outputs[0], em.inputs[0]); em.inputs[1].default_value = 1.; m1 = N('ShaderNodeMixShader'); L(ma('MINIMUM', ma('MULTIPLY', HE, 3.), 1.), m1.inputs[0]); L(b.outputs[0], m1.inputs[1]); L(em.outputs[0], m1.inputs[2])
    # x-ray: only the rim is left
    fw = N('ShaderNodeLayerWeight'); fw.inputs[0].default_value = .30; tr = N('ShaderNodeBsdfTransparent'); gl = N('ShaderNodeEmission'); gl.inputs[0].default_value = (*C('CFF3FF'), 1); gl.inputs[1].default_value = .75; mx = N('ShaderNodeMixShader'); L(ma('ADD', ma('MULTIPLY', ma('POWER', fw.outputs['Facing'], 2.6), .85), .07), mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(gl.outputs[0], mx.inputs[2]); m2 = N('ShaderNodeMixShader'); L(X, m2.inputs[0]); L(m1.outputs[0], m2.inputs[1]); L(mx.outputs[0], m2.inputs[2]); L(m2.outputs[0], out.inputs[0]); return m, dial


def tube(path, r, n=10, col=BLOOD):
    path = np.asarray(path, float); t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; r = np.broadcast_to(r, len(path)); V_ = []; up = V(0, 1, 0)
    for p, d, q in zip(path, t, r): a = np.cross(d, up); a /= np.linalg.norm(a) + 1e-9; c = np.cross(d, a); an = np.linspace(0, 2 * np.pi, n, endpoint=False); V_.append(p + q * (np.cos(an)[:, None] * a + np.sin(an)[:, None] * c))
    m = len(path); return np.concatenate(V_), [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)] + [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))], col
def curve(K, n=40):
    from scipy.interpolate import CubicSpline
    K = np.asarray(K, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]; return CubicSpline(d, K)(np.linspace(0, d[-1], n))


class Inside(Body):
    """Bones, heart, vessels, brain, nerve, valves: every piece bends with the skin; each can be grown from nothing (dial 0..1)."""
    HEART = V(.17, 0, 1.03)
    def __init__(s):
        super().__init__(); d = NH - NB; ax = d / np.linalg.norm(d); fr = frame((0, 0, 0), ax, (-1, 0, 0))
        for i in range(7):
            c = NB + d * ((i + .5) / 7) + V(-.02, 0, 0); ln_ = np.linalg.norm(d) / 7; v, f, c_ = sculpt([(cap((-ln_ * .33, 0, 0), (ln_ * .33, 0, 0), .026), BONE, 0), (ell((-ln_ * .36, 0, 0), (.020, .038, .038)), BONE, .015), (ell((ln_ * .36, 0, 0), (.020, .034, .034)), BONE, .015), (cap((0, 0, .02), (-.01, 0, .052), .014, .009), BONE, .01)], (-.09, -.06, -.06), (.09, .06, .08), .008); s.add('neck', ap(T(c) @ fr, v), f, c_, 0, c=c)
        for i in range(9): x = .22 - i * .062; X, q = uv_sphere(1, 14, 10); z = 1.235 - .010 * i; s.add('spine', X * [.026, .030, .030] + [x, 0, z], q, BONE); s.add('spine', X * [.010, .008, .030] + [x - .01, 0, z + .035], q, BONE)
        for i in range(6):
            for y in (-1, 1): x = .16 - i * .062; a = np.linspace(.1, 2.5, 14); s.add('spine', *tube(np.c_[x - .02 * a, y * .155 * np.sin(a), 1.10 + .125 * np.cos(a)], .0085, 8, BONE))
        for x, h in ((FRONT[0], FRONT[2]), (HIND[0], HIND[2])):
            for y in (-1, 1): v, f, c_ = sculpt([(cap((x, y * .105, h - .06), (x, y * .105, .56), .024, .020), BONE, 0), (cap((x, y * .105, .46), (x, y * .105, .12), .018, .016), BONE, .0), (ell((x, y * .105, .51), (.032, .034, .035)), BONE, .02), (ell((x, y * .105, .08), (.034, .032, .03)), BONE, .015)], (x - .07, y * .105 - .07, .03), (x + .07, y * .105 + .07, h), .009); s.add('spine', v, f, c_)
        v, f, c_ = sculpt([(ell((.545, 0, 2.085), (.095, .070, .078)), BONE, 0), (cap((.58, 0, 2.05), (.80, 0, 1.99), .050, .034), BONE, .03)], (.42, -.10, 1.92), (.88, .10, 2.20), .009); s.add('skull', v, f, c_, 3)
        r = np.random.default_rng(1); v, f, c_ = sculpt([(ell((.525, 0, 2.10), (.066, .052, .048)), C('F28CB1'), 0)] + [(cap(V(.525, 0, 2.10) + V(*(a * [.05, .04, .036])), V(.525, 0, 2.10) + V(*(b * [.052, .042, .038])), .012), C('F7A6C3'), .004) for a, b in [(q[0] / np.linalg.norm(q[0]), (q[0] + .7 * q[1]) / np.linalg.norm(q[0] + .7 * q[1])) for q in r.normal(size=(26, 2, 3))]], (.42, -.08, 2.02), (.63, .08, 2.18), .006); s.add('brain', v, f, c_, 1)
        h = s.HEART; v, f, c_ = sculpt([(ell(h + V(0, 0, -.01), (.082, .070, .098), R('y', .35)), BLOOD, 0), (ell(h + V(-.045, .02, .062), (.050, .050, .045)), C('C4122F'), .02), (ell(h + V(.045, -.01, .062), (.045, .046, .042)), C('B01030'), .02), (chain([h + V(.0, 0, .08), h + V(.01, 0, .15), h + V(.06, 0, .175)], [.030, .028, .024]), C('FF4A4A'), .01), (chain([h + V(-.04, .02, .08), h + V(-.05, .02, .15)], [.022, .018]), VEIN, .008)], (-.02, -.11, .85), (.36, .11, 1.26), .008); s.add('heart', v, f, c_, 1)
        up = lambda o, y: [h + V(.05, y, .15)] + [NB + d * u + V(o, y, 0) for u in (.08, .3, .55, .8, .97)] + [V(.52, y * .6, 2.06)]
        s.add('art', *tube(curve(up(.045, .018)), .0125, 10, BLOOD), 1); s.add('vein', *tube(curve([V(.52, -.02, 2.05)] + [NB + d * u + V(.050, -.030, 0) for u in (.97, .8, .55, .3, .08)] + [h + V(-.03, -.02, .12)]), .0165, 12, VEIN), 1)
        for x, hz in ((FRONT[0], FRONT[2]), (HIND[0], HIND[2])):
            for y in (-1, 1): s.add('legs', *tube(curve([h + V(0, 0, -.05), V(x * .7, y * .06, 1.0), V(x + .03, y * .105, hz - .15), V(x + .032, y * .105, .5), V(x + .030, y * .105, .16)]), .0095, 8, BLOOD), 1)
        for u in (.25, .5, .75): c = NB + d * u + V(.050, -.030, 0); v, f, c_ = sculpt([(ell((0, y * .010, 0), (.012, .013, .0045), R('x', y * .5)), C('FFFFFF'), .001) for y in (-1, 1)] + [(torus((0, 0, 0), .021, .0055, 2), C('FFFFFF'), .002)], (-.04, -.04, -.02), (.04, .04, .02), .004); s.add('valve', ap(T(c) @ frame((0, 0, 0), V(0, 0, 1), ax) @ R('y', 0), v), f, c_, 0, c=c)
        s.NERVE = curve([V(.53, 0, 2.06)] + [NB + d * u + V(.075, .02, 0) for u in (.95, .7, .4, .12)] + [h + V(.045, .04, .10), h + V(.075, .0, .03), h + V(.095, -.03, .09)] + [NB + d * u + V(.088, -.012, 0) for u in (.10, .4, .7, .88)] + [V(.60, 0, 1.99)], 150); s.add('nerve', *tube(s.NERVE, .0075, 8, NERVE), 2)
        for tag in s.tag: s.x[tag]['w'] = None
    def pose(s, p, P):
        O = P.copy(); g = lambda k, d=0.: p.get(k, d); far_ = V(0, 0, -9)
        for tag, L_ in s.tag.items():
            k = g('i_' + tag, 0.)
            for j, (x, y) in enumerate(L_):
                Q = P[x:y].copy(); kk = k[j] if np.ndim(k) else k
                if kk <= .001 or (tag == 'nerve' and kk < .01): O[x:y] = far_ + Q * 1e-4; continue
                if tag == 'nerve': n = 8; m = len(s.NERVE); e = max(1, int(kk * (m - 1))); Q = Q.reshape(m, n, 3); Q[e:] = Q[e].mean(0); Q = Q.reshape(-1, 3); 
                elif tag == 'heart': c = s.HEART; Q = c + (Q - c) * kk * (1 + .16 * g('pump')) ; Q[:, 0] += 0
                elif tag in ('art', 'vein', 'legs'):
                    n = {'art': 10, 'vein': 12, 'legs': 8}[tag]; M = Q.reshape(-1, n, 3); m = len(M); c = M.mean(1, keepdims=True); th = np.ones(m); u = np.linspace(0, 1, m); th *= 1 + .35 * g('pump') * np.exp(-((u - g('wave')) / .15) ** 2); th *= g('w_' + tag, 1.); vis = np.clip((kk * 1.1 - u) / .08, 0, 1); 
                    if tag == 'vein' and g('pool'): th = th * (1 + g('pool') * np.exp(-((u - .28) / .24) ** 2))
                    M = c + (M - c) * (th * vis)[:, None, None]; Q = M.reshape(-1, 3)
                else: c = Q.mean(0); Q = c + (Q - c) * kk
                if tag in ('brain', 'skull'): O[x:y] = ap(p.get('head', T(NH)) @ T(-NH), Q)
                elif tag == 'heart': O[x:y] = ap(g('body', np.eye(4)), Q)
                else: O[x:y] = warp(p, Q)
        return O
    mats = lambda s: [mat('bone', rough=.45, coat=.2, emit=.12), mat('wet', rough=.18, coat=.7, emit=.18, sss=.1), mat('nervem', rough=.3, emit=.9), mat('skull', rough=.5, alpha=.35, emit=.1)]
