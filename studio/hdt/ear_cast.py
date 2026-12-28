"""The eardrum film: the inside of an ear cut open, its bones, a drummer of our own, and the head it all happens in."""
from cast import *
from hen_set import merge, cuboid, inst, lamp, puff, beam
from giraffe_cast import tube, curve

SK, SK2, FAT, BON, RAW, MUC = C('EE9C86'), C('D9705F'), C('F6C64A'), C('F3E3C3'), C('C8384A'), C('B5324A')
DRUMC = V(0, 0, 0)


# ---------- the ear, inside
def wob(X): return .05 * np.sin(X[..., 0] * 1.9) + .03 * np.sin(X[..., 0] * 4.3 + 1)
def tunnel(P):                                                                  # the canal: along x, open at the left, one wide
    r = np.hypot(P[..., 1] + .06 * np.sin(P[..., 0] * 1.1), P[..., 2] - .07 * np.sin(P[..., 0] * .9)); return np.maximum(r - (1. + wob(P) + .22 * np.clip((-P[..., 0] - 3.6) / 1.4, 0, 1) ** 2), P[..., 0] - .02)
CAV = ell((1.75, 0, .55), (1.72, 1.25, 1.35))
def tissue(front):
    """One half of the block; the other is taken away when we look from the side."""
    r = np.random.default_rng(4); s = -1 if front else 1
    pores = [(V(*p), q) for p, q in zip(np.c_[r.uniform(-4.8, 4.4, 260), r.uniform(-.02, .05, 260), r.uniform(-2.5, 2.8, 260)], r.uniform(.03, .10, 260)) if np.hypot(p[2], 0) > 1.78 or p[0] > 3.4]
    def f(P):
        d = box((-.4, s * (1.0 if not front else .9), .1), (5.0, 1.0, 2.7), .12)(P); d = np.maximum(d, -tunnel(P)); d = np.maximum(d, -np.maximum(np.hypot(P[..., 1], P[..., 2]) - 1.03, np.abs(P[..., 0] - .45) - .55)); d = np.maximum(d, -CAV(P)); d = np.maximum(d, -(np.linalg.norm((P - [3.35, 0, .25]) / [.95, .9, .95], axis=-1) - 1) * .9)
        for c, q in pores if not front else []: d = np.maximum(d, q - ln(P - c.astype('f4')))
        return d
    v, fc, c = sculpt([(f, BON, 0)], (-5.5, -2.1 if front else -.08, -2.75), (4.75, .14 if front else 2.1, 2.95), .036); rr = np.hypot(v[:, 1], v[:, 2]); can = tunnel(v); cav = CAV(v); n = normals(v, fc); cut = np.abs(v[:, 1]) < .03
    c = np.tile(np.array(BON), (len(v), 1)); L = np.clip((.09 - v[:, 0]) / .05, 0, 1)
    def over(c, k, h): k = np.clip(k, 0, 1)[:, None]; return c * (1 - k) + np.array(h) * k
    e = lambda d, x: (x - d) / .035 + .5
    c = over(c, L * e(can, .62), np.array(FAT) * .92); c = over(c, L * e(can, .20), SK2); c = over(c, L * e(can, .13), SK); c = over(c, L * e(can, .035), np.array(SK) * 1.04); out_ = 1 - L * np.clip(e(can, .62), 0, 1); c = over(c, out_ * e(cav, .16), RAW); c = over(c, (1 - L * np.clip(e(can, .2), 0, 1)) * e(cav, .035), MUC); c = over(c, L * (-v[:, 0] - 4.9) / .05, SK)
    return v, fc, c, cut
def fats():
    r = np.random.default_rng(7); L = []; X, q = uv_sphere(1, 18, 12); pts = []
    for _ in range(9000):
        x, s, k = r.uniform(-4.75, -.02), r.choice([-1, 1]), r.uniform(.25, .60); a = r.uniform(.07, .155); z = s * (1. + wob(V(x, 0, 0)) + k) + .07 * math.sin(x * .9)
        if k - a < .19 or k + a > .72: continue
        if all((x - p[0]) ** 2 + (z - p[1]) ** 2 > (.90 * (a + p[2])) ** 2 for p in pts): pts.append((x, z, a))
    for x, z, a in pts: L.append((X * [a, a * .8, a] + [x, .0, z], q, np.array(FAT) * r.uniform(.82, 1.12)))
    for s, col, o in ((1, C('D3202F'), .77), (-1, C('D3202F'), .77), (1, C('4B5FD0'), .86), (-1, C('4B5FD0'), .86)): xs = np.linspace(-4.8, .3, 60); L.append(tube(np.c_[xs, np.full(60, -.01), s * (1. + o + .03 * np.sin(xs * 5 + o * 9)) + .07 * np.sin(xs * .9)], .034, 10, col))
    return merge(L)
def hairs():
    r = np.random.default_rng(3); L = []
    for _ in range(90): x = r.uniform(-4.9, -3.2); a = r.uniform(0, 6.283); p = V(x, 1.02 * math.cos(a) * 1.05, 1.02 * math.sin(a) * 1.05); d = V(-.55, -math.cos(a), -math.sin(a)); l = r.uniform(.25, .55); k = np.linspace(0, 1, 7)[:, None]; L.append(tube(p + d * l * k + V(-.35, 0, .05) * l * k ** 2, np.linspace(.012, .002, 7), 5, C('5A3226')))
    return merge(L)
def wax(n=34, seed=5):
    r = np.random.default_rng(seed); L = []
    for _ in range(n): x = r.uniform(-4.4, -.8); a = r.uniform(math.pi * .95, math.pi * 2.05); s = r.uniform(.05, .13); v, f = puff(r, s, 5, .9); L.append((v + [x, .97 * math.cos(a) * (1 + wob(V(x, 0, 0))), .97 * math.sin(a) + .07 * math.sin(x * .9)], f, np.array(C('E8962A')) * r.uniform(.8, 1.1)))
    return merge(L)


def drumskin(nr=60, na=300):
    """A shallow cone of skin: rest points, faces, and the rays and little vessels drawn on it."""
    r = np.linspace(0, 1, nr); a = np.linspace(0, 6.283185, na, endpoint=False); R_, A_ = np.meshgrid(r, a, indexing='ij'); x = .33 * (1 - R_) ** 1.25; v = np.stack([x, R_ * np.cos(A_) * 1.03, R_ * np.sin(A_) * 1.03], -1).reshape(-1, 3); f = [(i * na + j, i * na + (j + 1) % na, (i + 1) * na + (j + 1) % na, (i + 1) * na + j) for i in range(nr - 1) for j in range(na)]
    ray = .5 + .5 * np.sin(A_ * 48); c = np.array(C('F2C3B4'))[None, None] * (1 - .10 * ray[..., None] * R_[..., None]); ves = np.zeros_like(R_)
    for k in range(9): ves = np.maximum(ves, np.exp(-((np.angle(np.exp(1j * (A_ - .4 - k * .698 - .25 * np.sin(R_ * 7 + k))))) * R_ / .022) ** 2) * (R_ > .25 + .1 * (k % 3)))
    c = c * (1 - .55 * ves[..., None]) + np.array(C('C22B3A')) * .55 * ves[..., None]; return v, f, c.reshape(-1, 3)
def skinmat(name='drumskin'):
    m = mat(name, rough=.28, coat=.5, bump=.05, bscale=40); nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; b = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']; tl = N('ShaderNodeBsdfTranslucent'); vc = N('ShaderNodeVertexColor'); vc.layer_name = 'col'; L(vc.outputs[0], tl.inputs[0]); mx = N('ShaderNodeMixShader'); mx.inputs[0].default_value = .42; L(b.outputs[0], mx.inputs[1]); L(tl.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0]); return m


def bones():
    """Hammer, anvil, stirrup, each about its own joint."""
    W = BON; o = {}
    v, f, c = sculpt([(cap((.36, 0, -.02), (.52, 0, .72), .045, .075), W, 0), (cap((.52, 0, .72), (.66, 0, 1.05), .080, .11), W, .06), (ell((.70, 0, 1.22), (.21, .19, .22)), W, .09), (cap((.60, .0, .92), (.45, .12, .98), .04, .02), W, .04)], (.2, -.3, -.15), (1.0, .3, 1.55), .02); o['hammer'] = (v, f, c)
    v, f, c = sculpt([(ell((1.05, 0, 1.18), (.21, .18, .19)), W, 0), (cap((1.12, 0, 1.18), (1.42, 0, 1.26), .10, .045), W, .08), (cap((1.10, 0, 1.08), (1.20, 0, .50), .085, .050), W, .08), (cap((1.20, 0, .50), (1.36, 0, .32), .050, .055), W, .04), (ell((.86, 0, 1.20), (.10, .15, .16)), W, None)], (.75, -.3, .15), (1.6, .3, 1.5), .02); o['anvil'] = (v, f, c)
    arch = [V(1.52, 0, .30), V(1.66, 0, .47), V(1.90, 0, .54), V(2.06, 0, .52)]; low = [V(1.52, 0, .30), V(1.66, 0, .13), V(1.90, 0, .06), V(2.06, 0, .08)]
    v, f, c = sculpt([(ell((1.49, 0, .30), (.075, .075, .075)), W, 0), (chain(list(curve(arch, 7)), [.050, .046, .043, .042, .042, .045, .050]), W, .03), (chain(list(curve(low, 7)), [.050, .046, .043, .042, .042, .045, .050]), W, .03), (ell((2.09, 0, .30), (.045, .16, .29)), W, .03)], (1.3, -.25, -.1), (2.25, .25, .72), .018); o['stirrup'] = (v, f, c); return o
PIV = dict(hammer=V(.68, 0, 1.12), anvil=V(1.08, 0, 1.18), stirrup=V(2.08, 0, .30))
def cochlea():
    a = np.linspace(0, 2.6 * 2 * math.pi, 150); r = .66 * np.exp(-.085 * a); y = -.05 * a / 2.2; c = np.c_[3.30 + r * np.cos(math.pi - a), y - .15, .30 + r * np.sin(math.pi - a)]; v, f, col = tube(c, .235 * np.exp(-.075 * a), 20, C('9C6BD6')); t = np.repeat(np.linspace(0, 1, 150), 20)[:, None]; st = np.repeat(.5 + .5 * np.sin(a * 9), 20)[:, None]; return v, f, np.array(C('8B5BD0')) * (1 - t) + np.array(C('E58AD0')) * t + .05 * st


class Muscle(Body):
    """The smallest one: a red strand from the wall to the neck of the stirrup."""
    A = V(1.58, .55, -.62)
    def __init__(s): super().__init__(); s.seg_ = 40; v, f, c = tube(np.c_[np.linspace(0, 1, s.seg_), np.zeros(s.seg_), np.zeros(s.seg_)], .1, 20, C('D22F3E')); st = np.tile(.5 + .5 * np.cos(np.linspace(0, 6.283, 20, endpoint=False) * 7), s.seg_)[:, None]; e = np.clip((v[:, :1] - .80) / .1, 0, 1); s.add('m', v, f, (np.array(C('D22F3E')) * (.78 + .3 * st)) * (1 - e) + np.array(C('F7E9DC')) * e)
    def shape(s, b, pull, shake=0.):
        a = s.A + V(.05, 0, 0); t = np.linspace(0, 1, s.seg_)[:, None]; p = a + (b - a) * t + V(.10, 0, -.06) * np.sin(math.pi * t) * (1 - pull) + V(0, 0, shake) * np.sin(math.pi * t * 2); belly = np.exp(-((t[:, 0] - .38) / .26) ** 2); r = .035 + (.085 + .085 * pull) * belly; r = np.where(t[:, 0] > .8, .030, r); return tube(p, r, 20)[0]


# ---------- one flake of dead skin that walks
def flake(seed):
    r = np.random.default_rng(seed); n = 22; a = np.linspace(0, 6.283, n, endpoint=False); rad = .17 * (1 + .22 * np.sin(2 * a + seed) + .12 * np.sin(5 * a + seed * 2) + r.normal(0, .04, n)); v = [V(0, 0, .02)] + [V(x * math.cos(b) * 1.15, x * math.sin(b), .035 * math.sin(2 * b + seed) + .02) for x, b in zip(rad * .6, a)] + [V(x * math.cos(b) * 1.15, x * math.sin(b), .06 * math.sin(2 * b + seed) + .03 * math.sin(5 * b)) for x, b in zip(rad, a)]; f = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + i, 1 + n + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n) for i in range(n)]; v = np.array(v); top = len(v); v = np.concatenate([v + [0, 0, .008], v - [0, 0, .008]]); f = f + [tuple(q + top for q in g[::-1]) for g in f] + [(1 + n + i, top + 1 + n + i, top + 1 + n + (i + 1) % n, 1 + n + (i + 1) % n) for i in range(n)]
    L = [(v, f, np.array(C('EFDDB4')) * r.uniform(.9, 1.08))]; X, q = uv_sphere(1, 16, 14); an = np.arccos(np.clip(X[:, 0], -1, 1))
    for y in (-1, 1): L.append((X * .036 + [-.14, y * .042, .085], q, np.where((np.arccos(np.clip(-X[:, 0], -1, 1)) < .6)[:, None], INK, C('FFFFFF'))))
    return merge(L)
def fleg(): return tube(np.array([(0, 0, 0), (0, .01, -.05), (-.02, .012, -.10), (-.05, .012, -.105)]), np.array([.014, .012, .012, .012]), 8, C('C9A46A'))


# ---------- the drummer: 1 high before scaling, faces +x
HAIR, TANK, SHORT, DSK = C('23182C'), C('18A999'), C('F2662E'), C('F0B48F')
def bend(Q, a, b, l1, l2, pole):
    """A limb modelled along x (l1 then l2), carried between a and b."""
    e = ik(a, b, l1, l2, pole); A, B = frame(a, e - a, (0, 1e-3, 1.)), frame(e, b - e, (0, 1e-3, 1.)); k1, k2 = np.linalg.norm(e - a) / l1, np.linalg.norm(b - e) / l2; w = np.clip((Q[:, :1] - l1 + .05) / .10, 0, 1); w = w * w * (3 - 2 * w); return ap(A @ S(k1, 1, 1), Q) * (1 - w) + ap(B @ S(k2, 1, 1) @ T(-l1, 0, 0), Q) * w
class Drummer(Body):
    HIPZ = .40
    def __init__(s):
        super().__init__(); v, f, c = sculpt([(ell((0, 0, .47), (.125, .15, .10)), SHORT, 0), (ell((0, 0, .60), (.120, .145, .15)), TANK, .03), (ell((.01, 0, .72), (.115, .155, .09)), TANK, .05), (cap((0, -.10, .775), (0, .10, .775), .05), DSK, .03), (cap((0, 0, .77), (.01, 0, .86), .045), DSK, .03)], (-.2, -.25, .32), (.2, .25, .92), .010, soft=.006); s.add('body', v, f, c)
        v, f, c = sculpt([(box((.112, 0, .62), (.02, .030, .055), .01), C('FFF3D6'), 0)], (.05, -.06, .5), (.2, .06, .7), .006); s.add('body', v, f, c)
        # head: a long face, a big nose, one flat line for a mouth, hair down to the chest
        v, f, c = sculpt([(ell((.0, 0, 1.03), (.135, .125, .155)), DSK, 0), (ell((.02, 0, .94), (.115, .10, .085)), DSK, .05), (cap((.13, 0, 1.03), (.205, 0, .975), .030, .050), C('F09A78'), .02)], (-.2, -.2, .8), (.32, .2, 1.25), .009, soft=.02); s.add('head', v, f, c, 1); s.add('head', *tube(curve([(.122, -.040, .902), (.140, 0, .904), (.122, .040, .902)], 12), .0085, 8, C('7A2B2B')), 1)
        for y in (-1, 1): X, q = uv_sphere(.034, 18, 16); an = np.arccos(np.clip(X[:, 0] / .034, -1, 1)); s.add('head', X + [.112, y * .050, 1.055], q, np.where((an < .6)[:, None], INK, C('FFFFFF')), 3); s.add('lid', *[a_ if i_ else a_ * .037 for i_, a_ in enumerate(lidshell(1.06))], C('D99874'), 1, y=y)
        v, f, c = sculpt([(torus((0, 0, 1.105), .132, .020), C('FFD23B'), 0)], (-.2, -.2, 1.04), (.2, .2, 1.17), .008); v[:, 1] *= .95; s.add('head', v, f, c, 2)
        r = np.random.default_rng(2); L = []
        for i in range(150):
            a = r.uniform(.62, 2 * math.pi - .62) if i > 24 else r.uniform(-.62, .62); fr_ = abs((a + math.pi) % (2 * math.pi) - math.pi) < .62; z = r.uniform(1.03, 1.17); k = math.sqrt(max(0, 1 - ((z - 1.03) / .165) ** 2)); p = V(.139 * k * math.cos(a), .131 * k * math.sin(a), z); out = V(math.cos(a), math.sin(a), 0); l = r.uniform(.05, .10) if fr_ else r.uniform(.28, .46); P = np.array([p * V(.7, .7, 1) + V(0, 0, .05), p + out * .025 + V(0, 0, .02), p + out * .045 + V(0, 0, -l * .4), p + out * .035 + V(0, 0, -l)]); t = curve(P, 12); w = np.linspace(.026, .010, 12); L.append(tube(t, w, 7, np.array(HAIR) * r.uniform(.8, 1.7)))
        v, f, c = sculpt([(ell((-.01, 0, 1.10), (.146, .138, .125)), HAIR, 0), (box((.16, 0, 1.0), (.06, .3, .13), .02), HAIR, None)], (-.2, -.2, .9), (.2, .2, 1.27), .010); L.append((v, f, c)); s.add('hair', *merge(L), 2)
        for y in (-1, 1):
            v, f, c = sculpt([(cap((0, 0, 0), (.17, 0, 0), .043, .034), DSK, 0), (cap((.17, 0, 0), (.34, 0, 0), .034, .030), DSK, .01)], (-.06, -.06, -.06), (.4, .06, .06), .008); s.add('arm', v, f, c, 1, y=y); v, f, c = sculpt([(ell((.02, 0, 0), (.042, .034, .040)), DSK, 0), (cap((.03, .0, .025), (.055, y * -.03, .03), .014), DSK, .01)], (-.05, -.08, -.06), (.1, .08, .07), .006); s.add('hand', v, f, c, 1, y=y); X, q = lathe([(.0, -.10), (.011, -.095), (.012, 0), (.010, .22), (.006, .29), (.013, .31), (.012, .335), (0, .345)], 12); s.add('stick', X[:, [2, 0, 1]] + [.03, 0, 0], q, C('E9C48A'), 4, y=y)
            v, f, c = sculpt([(cap((0, 0, 0), (.13, 0, 0), .070, .066), SHORT, 0), (cap((.14, 0, 0), (.20, 0, 0), .040), DSK, .005), (cap((.20, 0, 0), (.38, 0, 0), .040, .031), DSK, .01)], (-.09, -.09, -.09), (.44, .09, .09), .009); s.add('leg', v, f, c, 0, y=y); v, f, c = sculpt([(ell((.045, 0, .032), (.095, .048, .040)), C('FFF3D6'), 0), (box((.045, 0, .0), (.105, .056, .012), .01), C('E8483F'), .004)], (-.08, -.08, -.02), (.18, .08, .1), .008); s.add('shoe', v, f, c, 2, y=y)
    mats = lambda s: [mat('dcloth', rough=.8, sheen=.3, bump=.2, bscale=120), mat('dskin', rough=.42, sss=.15), mat('dhair', rough=.35, coat=.3), mat('deye', rough=.08, coat=1.), mat('stick', rough=.4, coat=.3)]
    def pose(s, p, P):
        """root, hip (z of the seat), lean, head (nod, turn, tilt), hands [(x, y, z)], stick aims [(x, y, z)], feet [(x, y, z)], hair (swing), lids"""
        g = lambda k, d=0.: p.get(k, d); O = P.copy(); r = g('root', np.eye(4)); hz = g('hip', s.HIPZ); B = r @ T(0, 0, hz - .47 + .02) @ T(0, 0, .45) @ R('y', g('lean')) @ R('z', g('twist')) @ T(0, 0, -.45); nd, tn, ti = g('head', (0, 0, 0)); H = B @ T(0, 0, .84) @ R('z', tn) @ R('y', nd) @ R('x', ti) @ T(0, 0, -.84)
        def put(tag, M, i=None):
            for j, (x, y) in enumerate(s.tag[tag]):
                if i is None or i == j: O[x:y] = ap(M, P[x:y])
        put('body', B); put('head', H)
        for x, y in s.tag['hair']: Q = P[x:y].copy(); w = np.clip((1.05 - Q[:, 2]) / .4, 0, 1.2) ** 1.5; sx, sy = g('hair', (0, 0)); Q[:, 0] += w * sx; Q[:, 1] += w * sy; Q[:, 2] += w * (abs(sx) + abs(sy)) * .35; O[x:y] = ap(H, Q)
        for i, y in enumerate((-1, 1)):
            put('lid', H @ T(.112, y * .050, 1.055) @ R('y', -.95 + 1.5 * g('lids', .55)), i); sh = ap(B, V(0, y * .165, .755)[None])[0]; h = ap(r, np.asarray(g('hands', [(.18, -.12, .62), (.18, .12, .62)])[i], float)[None])[0]; x0, x1 = s.tag['arm'][i]; O[x0:x1] = bend(P[x0:x1], sh, h, .17, .17, r[:3, :3] @ V(-.5, y * .8, -.5)); aim = r[:3, :3] @ np.asarray(g('aim', [(1, .2, .3), (1, -.2, .3)])[i], float); F_ = frame(h, aim, (0, 0, 1)); put('hand', F_, i); put('stick', F_, i)
            hp = ap(B, V(0, y * .075, .46)[None])[0]; ft = ap(r, np.asarray(g('feet', [(.02, -.09, 0), (.02, .09, 0)])[i], float)[None])[0]; x0, x1 = s.tag['leg'][i]; O[x0:x1] = bend(P[x0:x1], hp, ft + r[:3, :3] @ V(0, 0, .055), .20, .19, r[:3, :3] @ V(1, y * .15, .3)); put('shoe', T(ft) @ r0_rot(r), i)
        return O


# ---------- the head outside: faces +x, about 1.3 high; ears that can flap
PSK, PHAIR, HOOD = C('A9643F'), C('3A1B3E'), C('8F7BE8')
class Person(Body):
    EYE = V(.40, .155, .14); EAR = V(.02, .435, .04)
    def __init__(s):
        super().__init__(); SO = np.array(PSK)
        v, f, c = sculpt([(ell((0, 0, .16), (.43, .40, .44)), PSK, 0), (ell((.08, 0, -.18), (.34, .32, .28)), PSK, .16), (ell((.45, 0, .02), (.105, .085, .080)), C('C4704A'), .05), (ell((.34, .19, -.06), (.10, .10, .09)), PSK, .06), (ell((.34, -.19, -.06), (.10, .10, .09)), PSK, .06), (cap((-.04, 0, -.35), (-.06, 0, -.75), .17), PSK, .06)] + [(ell((.02, y * .45, .035), (.075, .075, .065)), C('2A0F12'), None) for y in (-1, 1)], (-.55, -.55, -.85), (.65, .55, .70), .016, soft=.03); s.add('head', v, f, c)
        for y in (-1, 1):
            v, f, c = sculpt([(ell((0, 0, .02), (.150, .060, .215)), PSK, 0), (ell((.0, 0, -.17), (.075, .05, .085)), PSK, .05), (ell((.030, .055, .01), (.088, .062, .115)), PSK, None), (torus((0, 0, 0), 1., .1), PSK, 0) if False else (chain(list(curve([V(.105, .040, -.02), V(.135, .050, .08), V(.10, .058, .19), V(.0, .062, .235), V(-.11, .062, .18), V(-.145, .058, .05), V(-.115, .052, -.08), V(-.045, .045, -.17)], 22)), list(np.interp(np.linspace(0, 7, 22), range(8), [.026, .030, .034, .036, .036, .034, .030, .026]))), PSK, .02), (chain([V(-.085, .050, .12), V(-.078, .056, .02), V(-.045, .052, -.075), V(.03, .048, -.105)], [.018, .026, .026, .022]), PSK, .02), (ell((.085, .050, .0), (.028, .026, .045)), PSK, .02)], (-.24, -.09, -.31), (.22, .16, .32), .0095); v[:, 1] *= y; f = f if y > 0 else f[:, ::-1]; d = np.clip((v[:, 1] * y - .0) / .05, 0, 1)[:, None]; k = np.exp(-(((v[:, 0] - .03) / .075) ** 2 + ((v[:, 2] - .0) / .10) ** 2))[:, None]; c = SO * (1 - .35 * k) + np.array(C('B5523E')) * .30 * k; s.add('ear', v, f, c, 0, y=y)
            X, q = uv_sphere(1, 24, 16); s.add('hole', X * [.050, .02, .060], q, C('14060A'), 4, y=y)
            v, f, c = eyeball(C('2A1713'), C('6B4327'), .36, .62); s.add('eye', v, f, c, 1, y=y); v, f = lidshell(1.08); s.add('lid', v, f, C('8E4F31'), 0, y=y); s.add('low', v * [1, 1, -1], [q_[::-1] for q_ in f], C('8E4F31'), 0, y=y); v, f, c = sculpt([(cap((0, -.075, 0), (0, .08, -.012), .026, .018), PHAIR, 0)], (-.06, -.13, -.07), (.06, .13, .06), .009); s.add('brow', v, f, c, 2, y=y)
        # the mouth: a slot of dark with teeth and tongue, opened by its height
        v, f, c = sculpt([(ell((0, 0, 0), (.05, .115, .070)), C('4A0E1A'), 0), (box((.030, 0, .050), (.022, .080, .018), .01), C('FFFDF6'), .002), (ell((.028, 0, -.045), (.035, .065, .025)), C('E05A6B'), .004)], (-.08, -.15, -.10), (.1, .15, .10), .008); s.add('mouth', v, f, c, 3)
        r = np.random.default_rng(5); L = []; X, q = uv_sphere(1, 14, 10)
        for i in range(520):
            d = r.normal(size=3); d /= np.linalg.norm(d); p = V(-.05, 0, .30) + d * V(.50, .47, .46) * r.uniform(.92, 1.06)
            if (p[0] > .22 and p[2] < .40) or (abs(p[1]) > .30 and p[0] > -.12 and p[2] < .34) or p[2] < -.12: continue
            Q = X * (.050 + .022 * r.random()) ; Q = Q * (1 + .22 * np.sin(Q[:, :1] * 150 + Q[:, 2:3] * 110 + i)); L.append((Q + p, q, np.array(PHAIR) * r.uniform(.75, 1.7)))
        v, f, c = sculpt([(ell((-.05, 0, .30), (.47, .44, .43)), PHAIR, 0), (box((.42, 0, .0), (.24, .6, .38), .05), PHAIR, None), (box((.12, 0, -.05), (.25, .7, .36), .05), PHAIR, None)], (-.6, -.55, -.2), (.55, .55, .8), .02); L.append((v, f, c)); s.add('hair', *merge(L), 2)
        G_ = []
        for y in (-1, 1): rr = [V(0, y * .165 + .135 * math.cos(a), .135 * math.sin(a)) for a in np.linspace(0, 6.283, 40)]; G_.append(tube(np.array(rr), .020, 10, C('F5C518'))); G_.append(tube(np.array([V(-.0, y * .30, .03), V(-.18, y * .385, .05), V(-.46, y * .43, .05)]), .014, 8, C('F5C518')))
        G_.append(tube(np.array([V(.0, -.035, .02), V(.02, 0, .035), V(.0, .035, .02)]), .016, 8, C('F5C518'))); s.add('glass', *merge(G_), 5)
        v, f, c = sculpt([(ell((-.10, 0, -1.25), (.46, .82, .52)), HOOD, 0), (torus((-.05, 0, -.72), .27, .115), C('A595F2'), .06), (cap((.24, -.12, -.76), (.35, -.13, -1.02), .020), C('FFFFFF'), .004), (cap((.24, .12, -.76), (.35, .13, -.98), .020), C('FFFFFF'), .004)], (-.7, -.95, -1.7), (.6, .95, -.5), .022); s.add('torso', v, f, c, 6)
    mats = lambda s: [mat('pskin', rough=.40, sss=.18, bump=.12, bscale=70), mat('peye', rough=.06, coat=1.), mat('phair', rough=.5, sheen=.4, bump=.5, bscale=80), mat('pmouth', rough=.25, coat=.4), mat('phole', rough=1.), mat('pglass', rough=.18, coat=1.), mat('phood', rough=.9, sheen=.6, bump=.5, bscale=140)]
    def pose(s, p, P):
        """root, bang (nod), turn, tilt, lids, low, gaze, brow (height, slant), mouth 0..1, flap (l, r), gl: a 4x4 over the glasses' place or None"""
        g = lambda k, d=0.: p.get(k, d); O = P.copy(); r = g('root', np.eye(4)); H = r @ T(-.06, 0, -.60) @ R('z', g('turn')) @ R('y', g('bang')) @ R('x', g('tilt')) @ T(.06, 0, .60)
        def put(tag, M, i=None):
            for j, (x, y) in enumerate(s.tag[tag]):
                if i is None or i == j: O[x:y] = ap(M, P[x:y])
        put('torso', r); put('head', H); hh = g('hair')
        for x, y in s.tag['hair']: Q = P[x:y].copy(); w = np.clip((Q[:, 2] - .1) / .6, 0, 1.2); Q[:, 0] += w * hh * .12; Q[:, 2] += w * abs(hh) * .05; O[x:y] = ap(H, Q)
        for i, y in enumerate((-1, 1)):
            f = g('flap', (0, 0))[i]; put('ear', H @ T(s.EAR * V(1, y, 1)) @ R('z', y * (-.32 - f) * -1 * -1) @ T(0, y * .02, 0), i); put('hole', H @ T(s.EAR * V(1, y, 1)) @ R('z', y * (-.32 - f)) @ T(.028, y * .036, .005), i); E = H @ T(s.EYE * V(1, y, 1)) @ R('z', y * .16) @ S(.105 * g('eyes', 1.)); gy, gp = g('gaze', (0, 0)); put('eye', E @ R('z', gy - y * .12) @ R('y', gp), i); put('lid', E @ R('y', -.95 + 1.5 * g('lids', .45)), i); put('low', E @ R('y', 1.05 - .9 * g('low', .1)), i); bh, bs = g('brow', (0, 0)); put('brow', H @ T(s.EYE * V(1, y, 1) + V(.05, y * .01, .165 + bh * .05)) @ R('z', y * .2) @ R('x', y * bs), i)
        m = g('mouth'); put('mouth', H @ T(.375 - .02 * m, 0, -.20 - .03 * m) @ R('y', .10) @ S(1, 1.05 - .25 * m, .13 + 1.1 * m)); gl = g('gl', np.eye(4)); put('glass', H @ T(.505, 0, .13) @ gl if not p.get('free') else gl); s.H = H; return O
