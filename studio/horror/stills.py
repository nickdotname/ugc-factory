"""Stills of a story for @nostalgia.hub.vhs: the mattress floor of a dead mall, and the night light that walks. We look along +x, our right is -y.
    python stills.py --scene eyes|face|song|freeze --scale 35 --spp 16 --out DIR"""
import argparse, os, sys, glob, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'lesson'))
from cast import *
from farm import merge, cuboid, inst, lamp
a_ = argparse.ArgumentParser(); a_.add_argument('--scene'); a_.add_argument('--scale', type=int, default=35); a_.add_argument('--spp', type=int, default=16); a_.add_argument('--out', default='out'); A = a_.parse_args(); SC = A.scene
sc = begin(A.scale, A.spp, 0); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; rng = np.random.default_rng(4)
FONT = bpy.data.fonts.load(os.path.join(HERE, '..', '..', 'fonts', 'TitanOne-Regular.ttf')); TOUS = np.array([[0, 0, -1, 0], [-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]])
ORANGE_, COLD = C('FF6A1E'), C('5E8C86'); MS = {}
def M_(n, col=None, **k):
    if n not in MS: MS[n] = mat(n, None if col is None else C(col), **k)
    return MS[n]
def put(o, M=np.eye(4)): o.matrix_world = Matrix(np.asarray(M).tolist()); return o
def text(w, size, m, ext=.04):
    c = bpy.data.curves.new(w, 'FONT'); c.body = w; c.font = FONT; c.size = size; c.extrude = size * ext; c.bevel_depth = size * .012; c.align_x = 'CENTER'; c.align_y = 'BOTTOM_BASELINE'; c.materials.append(m); o = bpy.data.objects.new(w, c); bpy.context.collection.objects.link(o); return o
CLOTH = M_('cloth', None, rough=.92, sheen=.5, bump=.35, bscale=230); SKIN = M_('skin', None, rough=.5, sss=.12, bump=.12, bscale=160)

# ---------- beds
PAL = [('8E4A4A', 'C9A27A', '4F6A62', 'D8C9A8', '6A4A6A'), ('4A5E7A', 'C7B79A', '8A5A4A', 'A9B49A', '3E4A5A'), ('7A6A3E', 'D0BFA0', '5A3E4A', '6E8478', 'A8705A')]
def quilt(x0, x1, w, top, hump, pal, n=(110, 96), drop=.42, q=.19):
    """A patchwork quilt over whatever lies under it: hump(x, y) -> height."""
    X = np.linspace(x0, x1, n[0]); S_ = np.linspace(-w - drop, w + drop, n[1]); V_, C_ = [], []; cols = [np.array(C(h)) for h in PAL[pal]]
    for x in X:
        for s in S_:
            over = max(0., abs(s) - w); y = math.copysign(min(abs(s), w) + .035 * (1 - math.exp(-over * 18)), s); z = top + (hump(x, y) if over <= 0 else hump(x, y) * math.exp(-over * 9)) - max(0, over - .02) + .012 * math.sin(9 * x + 5 * s) * min(1, over * 6)
            u, v = x / q, (s + 9) / q; fu, fv = abs(u - round(u)), abs(v - round(v)); puff_ = .020 * (1 - math.exp(-(min(fu, fv) / .10) ** 1.2)); z += puff_ if over <= 0 else 0; y += math.copysign(puff_ if over > 0 else 0, s)
            k = (int(math.floor(u)) * 3 + int(math.floor(v)) * 7 + int(math.floor(u)) * int(math.floor(v))) % 5; c = cols[k] * (.80 + .20 * min(1, min(fu, fv) / .06)); 
            if k in (1, 3): r = math.hypot((u % 1) - .5, (v % 1) - .5); c = c * (.72 if .16 < r < .26 else 1.)
            V_.append((x, y, z)); C_.append(c)
    F = [(i * n[1] + j, (i + 1) * n[1] + j, (i + 1) * n[1] + j + 1, i * n[1] + j + 1) for i in range(n[0] - 1) for j in range(n[1] - 1)]; return np.array(V_), F, np.array(C_)
g2 = lambda x, a, s: math.exp(-((x - a) / s) ** 2)
def sleeper(x, y, sit=False): return 0. if sit and x < 1.0 else (.17 * g2(y, .02, .17) * ss(.30, .55, x) * (1 - .35 * ss(1.0, 1.7, x)) + .05 * g2(y, .10, .10) * g2(x, 1.25, .2)) * (1 - ss(1.75, 1.95, x))
def bedframe(iron='3A3F44'):
    L = [cuboid((1.0, 0, .30), (1.0, .50, .06), C('2A2422')), cuboid((1.0, 0, .45), (1.0, .49, .11), C('B9B2A2'), bev=.05)]
    for x, h in ((-.02, 1.02), (2.03, .74)):
        for y in (-.47, .47): X, q = lathe([(.022, 0), (.022, h), (.034, h + .01), (.034, h + .05), (.0, h + .07)], 14); L.append((X + V(x, y, 0), q, C(iron)))
        for z in (h, h - .30): L.append((sculpt([(cap((x, -.47, z), (x, .47, z), .017), (1, 1, 1), 0)], (x - .05, -.55, z - .05), (x + .05, .55, z + .05), .012)[:2] + (C(iron),)))
        for i in range(6): y = -.47 + .94 * (i + .5) / 6; X, q = lathe([(.009, h - .30), (.009, h)], 8); L.append((X + V(x, y, 0), q, C(iron)))
    return mesh('frame', *merge(L), [M_('iron', None, rough=.35, coat=.3)])
def pillow(col='CFC7B4'): v, f, c = sculpt([(ell((.24, 0, .62), (.22, .36, .085)), C(col), 0), (box((.24, 0, .615), (.19, .33, .04), .04), C(col), .05)], (-.05, -.45, .48), (.52, .45, .76), .014); return mesh('pillow', v, f, c, [CLOTH])

# ---------- people: soft, plain, asleep
def person(hair, pyj, mouth=0., seed=0):
    r = np.random.default_rng(seed); sk = np.array(C('C89A7C')) * r.uniform(.8, 1.1); P = [(ell((0, 0, .93), (.092, .078, .108)), sk, 0), (ell((-.040, 0, .865), (.062, .058, .062)), sk, .04), (cap((-.092, 0, .935), (-.112, 0, .905), .012, .017), sk, .02), (cap((.01, 0, .74), (.0, 0, .86), .048), sk, .03), (ell((.0, .078, .92), (.016, .010, .028)), sk, .008), (ell((.0, -.078, .92), (.016, .010, .028)), sk, .008)]
    P += [(ell((-.074, y * .034, .945), (.018, .020, .014)), sk * .93, .008) for y in (-1, 1)] + [(cap((-.083, y * .018, .975), (-.070, y * .055, .972), .006), np.array(C(hair)), .004) for y in (-1, 1)] + [(cap((-.0915, y * .018, .940), (-.080, y * .050, .938), .0032), np.array(C('2A1712')), .002) for y in (-1, 1)]
    if mouth: P += [(ell((-.098, 0, .862), (.022, .020, .012 + .020 * mouth)), sk, None), (ell((-.080, 0, .862), (.016, .022, .014 + .022 * mouth)), np.array(C('2A0A0A')), .001)]
    else: P += [(cap((-.098, -.018, .868), (-.098, .018, .868), .005), sk * .7, .004)]
    P += [(ell((.018, 0, .965), (.100, .088, .098)), np.array(C(hair)), .004)] + [(cap((.05, y, .95), (.055, y * 1.1, .80), .04, .025), np.array(C(hair)), .02) for y in ((-.05, 0, .05) if seed % 2 else (0,))]
    v, f, c = sculpt(P, (-.16, -.13, .70), (.17, .13, 1.09), .0055); a = mesh('head', v, f, c, [SKIN]); py = np.array(C(pyj)); B = [(ell((.02, 0, .56), (.105, .165, .18)), py, 0), (ell((.02, 0, .34), (.12, .16, .16)), py, .08), (cap((.02, -.13, .67), (.02, .13, .67), .058), py, .05)] + [(chain([(.02, y * .17, .66), (-.05, y * .215, .44), (-.26, y * .14, .33)], [.052, .045, .036]), py, .02) for y in (-1, 1)]
    v, f, c = sculpt(B, (-.36, -.30, .16), (.20, .30, .78), .011); w = np.floor(v[:, 1:2] / .028) % 2; c = c * np.where(w > 0, 1., .74); b = mesh('torso', v, f, c, [CLOTH]); H = [(ell((-.30, y * .13, .325), (.045, .035, .022)), sk, 0) for y in (-1, 1)]; v, f, c = sculpt(H, (-.38, -.2, .27), (-.22, .2, .38), .008); h = mesh('hands', v, f, c, [SKIN]); return a, b, h

# ---------- our own hands on the quilt
def hands(x=.55, z=.80, tag=True):
    for y in (-1, 1):
        o = V(x, y * .172, z); sk = np.array(C('D6A07E')); P = [(ell(o + V(-.045, 0, .012), (.055, .043, .021)), sk, 0), (cap(o + V(-.09, 0, .004), o + V(-.22, y * .035, -.03), .031, .036), sk, .03)]
        for i in range(4): u = (i - 1.5) * .0215 * -y; L_ = (.050, .058, .054, .042)[i]; P.append((chain([o + V(-.005, u, .018), o + V(L_ * .75, u * 1.10, .030), o + V(L_ + .022, u * 1.12, .006), o + V(L_ + .010, u * 1.12, -.030)], [.0125, .0118, .0108, .0095]), sk, .006)); P.append((ell(o + V(L_ + .030, u * 1.12, .006), (.0055, .0072, .009)), np.array(C('EBC3AA')), .002))
        P.append((chain([o + V(-.05, -y * .035, .004), o + V(-.005, -y * .062, .008), o + V(.028, -y * .060, -.004)], [.018, .0145, .012]), sk, .010)); v, f, c = sculpt(P, o - V(.27, .12, .10), o + V(.13, .12, .08), .0042); mesh('hand', v, f, c, [SKIN])
        cu = np.array(C('5E7C9A')); v, f, c = sculpt([(cap(o + V(-.155, y * .02, -.012), o + V(-.42, y * .09, -.09), .050, .070), cu, 0), (torus((0, 0, 0), .0, .0), cu, .0)] [:1], o - V(.52, .25, .22), o + V(-.06, .25, .08), .009); w = np.floor((v[:, 0:1] + .3 * v[:, 2:3]) / .026) % 2; mesh('sleeve', v, f, c * np.where(w > 0, 1., .62), [CLOTH])
    if tag:
        T_ = T(x - .075, .185, z + .072) @ R('z', .12) @ R('y', .42); v, f, c = cuboid((0, 0, 0), (.0015, .050, .031), C('E6D3A4'), bev=.0008); put(mesh('tag', v, f, c, [M_('paper', None, rough=.9)], smooth=False), T_); v, f, c = sculpt([(torus((0, 0, 0), .040, .0022, 0), C('B8A070'), 0)], (-.01, -.05, -.05), (.01, .05, .05), .0028); put(mesh('string', v, f, c, [CLOTH]), T(x - .125, .178, z + .004) @ S(1, 1.05, .85)); return T_

# ---------- the night light: a moulded lamp face on a bending lamp neck, a quilted dressing gown, thimbles on every finger
def goodnight(root, neck, facing, open_=0., arms=None, glow=1.):
    """neck: points from the collar to the back of the face (world, relative to root); facing: 4x4 whose -x is where she looks."""
    cr = np.array(C('DDBE78')); ro = np.array(C('9C3A1E')); dk = np.array(C('3A160A'))
    P = [(ell((0, 0, 0), (.150, .335, .345)), cr, 0)] + [(ell((-.105, y * .185, -.085), (.070, .085, .078)), cr, .05) for y in (-1, 1)] + [(ell((-.152, 0, -.030), (.052, .046, .050)), cr, .03), (ell((-.105, 0, -.225), (.055, .10, .05)), cr, .05)] + [(ell((-.118, y * .128, .070), (.062, .088, .062)), cr, .02) for y in (-1, 1)]
    v, f, c = sculpt(P, (-.26, -.40, -.40), (.20, .40, .40), .0060); c = np.tile(cr, (len(v), 1)); v0 = v
    for y in (-1, 1): k = np.exp(-(((v[:, 1:2] - y * .195) / .062) ** 2 + ((v[:, 2:3] + .095) / .055) ** 2) ** 2) * (v[:, :1] < -.05); c = c * (1 - .55 * k) + ro * .55 * k
    rr = np.hypot(v[:, 1:2] / .335, v[:, 2:3] / .345); c = c * (1 - .78 * np.clip((rr - .45) / .55, 0, 1) ** 1.5) * np.array([1., .86, .62]) ** (1 + 1.6 * rr); r3 = np.random.default_rng(3); c = c * (1 - .50 * np.clip((v[:, 2:3] + .02) / .33, 0, 1)); so = sum(np.exp(-(((v[:, 1:2] - y * .128) / .098) ** 2 + ((v[:, 2:3] - .085) / .080) ** 2) ** 1.5) for y in (-1, 1)); c = c * (1 - .50 * so)
    for y0, z0, a0, n0 in ((-.30, .16, .35, 9), (.10, .335, -1.75, 8), (.31, -.10, 2.9, 6)):
        r5 = np.random.default_rng(int(abs(y0) * 100)); p = np.array([y0, z0]); a = a0
        for q_ in range(n0): a += r5.uniform(-.7, .7); e = p + .030 * np.array([math.cos(a), math.sin(a)]); d = v[:, 1:3] - p; h = np.clip(d @ (e - p) / .0009, 0, 1); dd = np.linalg.norm(d - h[:, None] * (e - p), axis=1); c = c * (1 - .85 * np.exp(-(dd / (.0062 * (1 - .6 * q_ / n0))) ** 2)[:, None] * (v[:, :1] < 0)); p = e
    for i in range(9): a, k = r3.uniform(3.4, 6.1), r3.uniform(.18, .30); y0, z0 = k * math.cos(a), k * math.sin(a); th = r3.uniform(0, 3); u, w = (v[:, 1] - y0) * math.cos(th) + (v[:, 2] - z0) * math.sin(th), -(v[:, 1] - y0) * math.sin(th) + (v[:, 2] - z0) * math.cos(th); k_ = (np.exp(-((np.abs(u) - .011) / .009) ** 2 - (w / .008) ** 2) + np.exp(-(u / .003) ** 2 - (w / .013) ** 2)).clip(0, 1)[:, None] * (v[:, :1] < 0); c = c * (1 - .72 * k_)
    fm = M_('lampface', None, rough=.30, coat=.6, emit=.40 * glow, bump=.10, bscale=22); put(mesh('face', v, f, c, [fm]), facing)
    L = []
    for y in (-1, 1):                                                          # painted lashes on the shut lids; a slit when they start to open
        A_ = [V(-.181 + .30 * (u ** 2) * .16, y * .128 + .080 * u, .060 - .026 * (1 - u * u)) for u in np.linspace(-1, 1, 9)]; L.append(sculpt([(chain(A_, [.0058] * 9), dk, 0)] + [(cap(A_[i] + V(-.002, 0, 0), A_[i] + V(-.018, .012 * (i - 4) / 4, -.030), .0040, .0018), dk, .002) for i in range(1, 8)], (-.25, y * .128 - .12, -.02), (-.08, y * .128 + .12, .11), .0040)); L.append(sculpt([(chain([V(-.150 + .05 * abs(u) ** 2, y * .128 + .085 * u, .172 + .022 * (1 - u * u)) for u in np.linspace(-1, 1, 7)], [.007] * 7), np.array(C('7A3A1A')), 0)], (-.2, y * .128 - .12, .12), (-.05, y * .128 + .12, .23), .005))
        if open_: v, f, c = sculpt([(ell((-.158, y * .128, .047), (.030, .070, .003 + .020 * open_)), np.array(C('050203')), 0)], (-.22, y * .128 - .1, .0), (-.10, y * .128 + .1, .1), .0035); put(mesh('slit', v, f, c, [M_('void', '020102', rough=.05, coat=1.)]), facing); X, q = uv_sphere(.0075, 12, 8); put(mesh('pin', X + V(-.190, y * .120, .046), q, mats=[M_('pin', 'FFFFFF', emit=6.)]), facing)
    front = lambda y, z: float(v0[(np.hypot(v0[:, 1] - y, v0[:, 2] - z) < .014) & (v0[:, 0] < 0)][:, 0].min()); MO = [(front(.150 * math.sin(a), -.085 - .080 * math.cos(a)) - .001, .150 * math.sin(a), -.085 - .080 * math.cos(a)) for a in np.linspace(-1.2, 1.2, 17)]; L.append(sculpt([(chain(MO, [.004 + .0065 * math.sin(math.pi * i / 16) for i in range(17)]), np.array(C('4A0C08')), 0)], (-.24, -.2, -.22), (-.05, .2, -.02), .0032))
    for y in (-1, 1): L.append(sculpt([(ell((front(y * .152, -.108) - .001, y * .152, -.110), (.004, .012, .012)), np.array(C('4A0C08')), 0)], (-.24, y * .15 - .04, -.16), (-.02, y * .15 + .04, -.06), .003))
    put(mesh('lash', *merge(L), [M_('paint', None, rough=.5)]), facing)
    X, q = lathe([(.352, -.05), (.375, -.03), (.375, .03), (.352, .05), (.335, .03)], 72); X = X[:, [2, 0, 1]]; put(mesh('rim', X + V(.045, 0, 0), q, C('8A7A66'), [M_('rim', None, rough=.35, coat=.5)]), facing)
    for y, z in ((-.25, -.27), (.25, -.27), (-.25, .27), (.25, .27)): X, q = lathe([(0, 0), (.017, 0), (.017, .010), (0, .012)], 16); put(mesh('screw', X[:, [2, 0, 1]] * [-1, 1, 1] + V(-.012, y * 1.02, z * 1.02), [w[::-1] for w in q], C('9A9A9A'), [M_('steel', None, rough=.3, metal=.8)]), facing)
    B = facing[:3, 3] + facing[:3, :3] @ V(.14, 0, 0); pts = [np.asarray(p, float) for p in neck] + [B]; n = 120; t = np.linspace(0, 1, n); K = np.array(pts); u = np.linspace(0, 1, len(K)); from_ = __import__('scipy.interpolate', fromlist=['x']).CubicSpline(u, K); Q = from_(t); L = []
    X, q = uv_sphere(1, 14, 10)
    for i in range(n): d = Q[min(i + 1, n - 1)] - Q[max(i - 1, 0)]; L.append((ap(frame(Q[i], d), X * [.013, .040, .040]), q, C('B8A27A') if i % 2 else C('6A5A40')))
    mesh('neck', *merge(L), [M_('goose', None, rough=.28, metal=.75)])
    # the gown
    rx, ry = root; n = (90, 80); V_, C_ = [], []; cols = [np.array(C(h)) * .8 for h in PAL[0]]; top = pts[0][2]
    for i in range(n[0]):
        z = top * i / (n[0] - 1); k = z / top; rad = mix(.62, .27, ss(0, .75, k)) * (1 - .60 * ss(.90, 1., k)) + .05 * bump(k, .78, .86, .90, .97)
        for j in range(n[1]): a = 2 * math.pi * j / n[1]; fold = 1 + .10 * math.sin(9 * a + 2 * k) * (1 - k) ** .7; u, v = z / .17, a * 2.2; fu, fv = abs(u - round(u)), abs(v - round(v)); pf = .018 * (1 - math.exp(-(min(fu, fv) / .1) ** 1.2)); V_.append((rx + (rad * fold + pf) * math.cos(a) * .85, ry + (rad * fold + pf) * math.sin(a) * 1.15, z)); C_.append(cols[(int(u) * 3 + int(v) * 7) % 5] * (.75 + .25 * min(1, min(fu, fv) / .06)))
    mesh('gown', V_, [(i * n[1] + j, i * n[1] + (j + 1) % n[1], (i + 1) * n[1] + (j + 1) % n[1], (i + 1) * n[1] + j) for i in range(n[0] - 1) for j in range(n[1])], np.array(C_), [CLOTH])
    for s, (elb, hand, fingers) in (arms or {}).items():
        sh = V(rx, ry + s * .26, top * .84); elb, hand = V(*elb), V(*hand); v, f, c = sculpt([(chain([sh, elb], [.10, .085]), cols[0], 0), (cap(elb, elb + (hand - elb) * .80, .085, .115), cols[2], .03)], np.min([sh, elb, hand], 0) - .2, np.max([sh, elb, hand], 0) + .2, .016); mesh('arm', v, f, c, [CLOTH]); bone = np.array(C('B89A86')); P = [(cap(elb + (hand - elb) * .74, hand, .030, .030), bone, 0), (ell(hand + (hand - elb) / np.linalg.norm(hand - elb) * .04, (.052, .052, .030)), bone, .02)]; TH = []
        for g in fingers: g = [V(*p) for p in g]; P.append((chain([hand] + g, [.018, .0165, .0145, .0125][:len(g) + 1]), bone, .008)); TH.append((g[-1], g[-1] - g[-2]))
        al = np.array([p for g in fingers for p in g] + [hand, elb]); v, f, c = sculpt(P, al.min(0) - .1, al.max(0) + .1, .0062); mesh('longhand', v, f, c, [SKIN])
        for p, d in TH: d = d / np.linalg.norm(d); X, q = lathe([(.0205, -.024), (.0225, -.022), (.0195, -.018), (.0175, .014), (.012, .024), (0, .027)], 20); put(mesh('thimble', X[:, [2, 0, 1]], q, C('D8D8DC'), [M_('steel', None, rough=.3, metal=.8)]), frame(p, d, (.3, .2, 1)))
    return facing

# ---------- the mall
def mall(depth=24, dim=1.):
    n = []; 
    for i in range(int(depth / .8) + 3):
        for j in range(-9, 9): n.append(cuboid((-1.5 + .8 * i, .4 + .8 * j, -.02), (.396, .396, .02), np.array(C('4E5652' if (i + j) % 2 else '66706A')) * rng.uniform(.88, 1.05), bev=.004))
    mesh('floor', *merge(n), [M_('terr', None, rough=.16, coat=.6)], smooth=False); L = []
    for x in np.arange(3.0, depth, 5.2):
        for y in (-5.6, 5.6): L += [cuboid((x, y, 2.4), (.34, .34, 2.4), C('8E948C')), cuboid((x, y, .25), (.38, .38, .25), C('5A3E30'))]
    for y in (-6.9, 6.9): L += [cuboid((depth / 2, y, 1.5), (depth / 2 + 2, .05, 1.5), C('4A524E')), cuboid((depth / 2, y * .93, 3.25), (depth / 2 + 2, .55, .22), C('9A9C90')), cuboid((depth / 2, y * .855, 4.25), (depth / 2 + 2, .03, .04), C('B09A60'))] + [cuboid((x, y * .855, 3.85), (.012, .012, .40), C('8A7A50')) for x in np.arange(-1, depth, .30)]
    for x in np.arange(1, depth, 3.4):                                          # shops with their shutters down
        for y in (-6.84, 6.84): L += [cuboid((x, y, .10 + .13 * k), (1.35, .05 + .015 * (k % 2), .06), C('727A76') if k % 2 else C('5E6662')) for k in range(18)] + [cuboid((x, y * .985, 2.72), (1.4, .06, .20), C(('6A3A3A', '3A4E6A', '5A6A3A', '6A5A2E')[int(x) % 4]))]
    for x in np.arange(-2, depth + 3, 2.4): L.append(cuboid((x, 0, 6.4), (.10, 7.2, .14), C('5E6460')))
    L.append(cuboid((depth / 2, 0, 6.7), (depth / 2 + 4, 7.4, .05), C('262C2C'))); L.append(cuboid((depth + 3, 0, 3.3), (.1, 7.4, 3.4), C('2E3634'))); mesh('mall', *merge(L), [M_('mallm', None, rough=.7)], smooth=False)
def escalator(x):
    L = []
    for i in range(14): L.append(cuboid((x + .30 * i, 0, -.10 - .19 * i), (.16, .62, .08), C('5A5E60') if i % 2 else C('6E7274'), bev=.006))
    for y in (-.74, .74): v, f, c = sculpt([(cap((x - .7, y, .92), (x + .2, y, .92), .05), C('1A1A1C'), 0), (cap((x + .2, y, .92), (x + 3.6, y, -1.25), .05), C('1A1A1C'), .05), (cap((x - .75, y, .90), (x - .75, y, .1), .05), C('1A1A1C'), .05)], (x - .9, y - .1, -1.4), (x + 3.8, y + .1, 1.1), .03); L.append((v, f, c)); L.append(cuboid((x + .3, y, .42), (1.0, .02, .42), C('6A7470')))
    mesh('escal', *merge(L), [M_('mallm')], smooth=False)
def sign(w, x, z, on=.0, y=0., size=.55): o = text(w, size, M_('sign' + w, 'D8CDB0', rough=.6, emit=on)); put(o, T(x, y, z) @ TOUS); [mesh('wire', *(lambda q: (q[0] + V(x, y + s, z + size * .6), q[1]))(lathe([(.006, 0), (.006, 6.4 - z - size * .6)], 6)), mats=[M_('iron')]) for s in (-1.1, 1.1)]
def beds(sit=False, skip=(), near=(), rows=(-4.6, -2.95, -1.55, 1.55, 2.95, 4.6), xs=(-.3, 2.9, 6.1, 9.3, 12.5)):
    fr, pl = bedframe(), pillow(); fr.location = pl.location = (0, 0, -30); Q = [mesh('quilt%d' % i, *quilt(.42 if not sit else .62, 2.02, .50, .565, lambda x, y: sleeper(x, y, sit), i, (60, 60)), mats=[CLOTH]) for i in range(3)]; PP = [person(h, p, m, i) for i, (h, p, m) in enumerate((('3A2418', '7A8CA0', 1.), ('1E1A1C', '9A6A5A', .7), ('8A6A3E', '6E8A72', 1.2), ('5A5450', '8A7A9A', .85)))] if sit else [person(h, '7A8CA0', 0., i) for i, h in enumerate(('3A2418', '1E1A1C', '8A6A3E'))]
    for o in Q + [q for p in PP for q in p]: o.location = (0, 0, -30)
    k = 0
    for x, y in [(x, y) for x in xs for y in rows] + list(near):
        for _ in (0,):
            k += 1
            if (round(x, 1), y) in skip: continue
            B = T(x + rng.uniform(-.06, .06), y, 0) @ R('z', rng.uniform(-.04, .04)); inst(fr, B); inst(pl, B); inst(Q[k % 3], B); P = PP[k % len(PP)]
            if sit:
                M = B @ T(.62, 0, .30) @ R('z', math.pi) @ T(0, 0, -.02) @ R('y', rng.uniform(-.06, .10)); M = B @ T(.62, 0, .30) @ R('z', rng.uniform(-.2, .2)); [inst(q, M) for q in P]
            else: inst(P[0], B @ T(.24, 0, .75) @ R('y', -math.pi / 2) @ T(0, 0, -.93) @ R('z', 0))
def world(col, e):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*C(col), 1); w.node_tree.nodes['Background'].inputs[1].default_value = e
def haze(d=.03, x1=26):
    m = bpy.data.materials.new('haze'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); s = nt.nodes.new('ShaderNodeVolumeScatter'); s.inputs['Density'].default_value = d; s.inputs['Anisotropy'].default_value = .3; o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(s.outputs[0], o.inputs['Volume']); v, f, c = cuboid((x1 / 2 - 2, 0, 3), (x1 / 2 + 3, 7.6, 3.6), (1, 1, 1)); mesh('haze', v, f, c, [m], smooth=False); sc.cycles.volume_bounces = 0; sc.cycles.volume_step_rate = 4 if hasattr(sc.cycles, 'volume_step_rate') else None
def cam(e, a, fov, f=4., foc=None): camera([0], lambda t: (V(*e), V(*a), fov, 0., foc or float(np.linalg.norm(V(*e) - V(*a)))), f)
def ours(knees=True):
    inst_ = bedframe(); put(inst_, T(-.62, 0, 0)); h = lambda x, y: .165 * min(1.25, g2(y, .17, .15) + g2(y, -.17, .15)) * g2(x, 1.02 if knees else 1.35, .30) + .07 * (g2(y, .15, .10) + g2(y, -.15, .10)) * ss(.45, .7, x) * (1 - ss(1.45, 1.6, x)) + .05 * g2(x, .50, .10) + .04 * (g2(y, .13, .09) + g2(y, -.13, .09)) * g2(x, 1.34, .09); mesh('ourquilt', *quilt(.46, 1.42, .50, .60, h, 0, (230, 230), q=.135), [CLOTH]); mesh('sheet', *merge([cuboid((.44, 0, .665), (.05, .50, .022), C('D8D2C0'), bev=.02)]), [CLOTH])

if SC == 'eyes':
    world('1E2E30', .10); mall(24); escalator(15.6); ours(); T_ = hands(.55, .775); beds(skip=()); sign('EVERYTHING', 9.2, 4.05, .22); sign('MUST STAY', 9.2, 3.35, .22)
    F_ = T(14.9, .10, 2.55) @ R('y', .10); goodnight((15.1, .10), [(15.1, .10, 1.95), (15.25, .10, 2.25), (15.22, .10, 2.55)], F_, glow=6.)
    lamp('POINT', 'g', (14.3, .1, 2.5), (0, 0, 0), ORANGE_, 1500, .3); lamp('AREA', 'up', (17.5, 0, .3), (12, 0, 3), ORANGE_, 900, 1.2); lamp('AREA', 'sky', (5.5, 0, 6.2), (5, 0, 0), C('7FB0AC'), 230, 6.); lamp('AREA', 'me', (-.9, .9, 2.1), (.7, 0, .7), C('9CC4BE'), 26, .8); haze(.030); cam((-.18, 0, 1.13), (3.0, -.02, 1.16), 62, 5.6, 1.1)
if SC == 'face':
    world('16201F', .08); mall(14); beds(xs=(2.9, 6.1, 9.3)); ours(False)
    F_ = T(.98, -.05, 1.38) @ R('z', .10) @ R('y', -.30) @ R('x', .12); goodnight((2.35, -.50), [(2.35, -.50, 2.02), (2.30, -.46, 2.40), (1.95, -.30, 2.48), (1.48, -.12, 2.05)], F_, .0, {1: ((1.95, .28, 1.42), (1.22, .27, 1.06), [[(1.10, .30, 1.08), (1.02, .30, 1.00), (.99, .295, .90)], [(1.09, .255, 1.09), (1.00, .25, 1.01), (.97, .245, .90)], [(1.11, .21, 1.08), (1.02, .20, 1.00), (.99, .195, .90)], [(1.17, .165, 1.05), (1.09, .13, .98), (1.05, .135, .90)]])}, 1.)
    lamp('POINT', 'g', (.62, -.02, 1.02), (0, 0, 0), C('FF9A3A'), 3.6, .10); lamp('AREA', 'sky', (3.5, 1.5, 6.0), (2, 0, 0), C('7FB0AC'), 60, 4.); lamp('AREA', 'back', (4.2, 1.8, 2.8), (1.4, 0, 1.3), C('8FC0BA'), 60, 1.2); haze(.035, 14); cam((-.18, 0, 1.13), (1.2, -.01, 1.30), 58, 5.6, 1.02)
if SC == 'song':
    world('1A2A2C', .10); mall(20); ours(); beds(sit=True, near=((1.64, .76), (1.64, -.76)), xs=(4.3, 6.7, 9.1, 11.5), rows=(-3.7, -2.45, -1.22, 1.22, 2.45, 3.7)); F_ = T(5.05, .0, 2.62) @ R('y', .08); goodnight((5.35, 0), [(5.35, 0, 1.98), (5.55, 0, 2.30), (5.45, 0, 2.60)], F_, .0, {-1: ((5.0, -.80, 2.05), (4.75, -1.02, 2.72), [[(4.72, -1.10, 2.86), (4.70, -1.16, 2.97), (4.68, -1.18, 3.06)], [(4.72, -1.04, 2.88), (4.70, -1.05, 3.01), (4.68, -1.05, 3.12)], [(4.72, -.98, 2.87), (4.70, -.94, 2.99), (4.68, -.91, 3.08)], [(4.72, -.93, 2.80), (4.70, -.84, 2.86), (4.68, -.78, 2.92)]]), 1: ((5.0, .80, 2.05), (4.75, 1.02, 2.72), [[(4.72, 1.10, 2.86), (4.70, 1.16, 2.97), (4.68, 1.18, 3.06)], [(4.72, 1.04, 2.88), (4.70, 1.05, 3.01), (4.68, 1.05, 3.12)], [(4.72, .98, 2.87), (4.70, .94, 2.99), (4.68, .91, 3.08)], [(4.72, .93, 2.80), (4.70, .84, 2.86), (4.68, .78, 2.92)]])}, 2.6)
    wm = M_('plastic', 'FFE2A8', rough=.3, coat=.6, emit=1.5); L = []; L.append(sculpt([(torus((0, 0, 0), .60, .014), (1, 1, 1), 0)], (-.7, -.7, -.05), (.7, .7, .05), .014)[:2] + (C('D8D0BC'),)); put(mesh('hoop', *merge(L), [M_('rim', None, rough=.35, coat=.5)]), T(2.55, 0, 3.42)); 
    for w, y, z, s, x in (('THEY', .30, 3.07, .17, 2.45), ('ONLY', -.30, 3.09, .17, 2.45), ('VISIT ME', .02, 2.82, .19, 2.45), ("WHEN I'M", -.02, 2.57, .165, 2.45), ('SLEEPING,', .02, 2.30, .21, 2.45)):
        o = text(w, s, wm, .10); bpy.context.view_layer.update(); hw = o.dimensions.x / 2; tl = rng.uniform(-.05, .05); put(o, T(x, y, z) @ TOUS @ R('z', tl) @ R('y', rng.uniform(-.12, .12))); [mesh('str', *(lambda q: (q[0] + V(x, y + e * hw * .7, z + s * .7), q[1]))(lathe([(.0032, 0), (.0032, 3.42 - z - s * .7)], 6)), mats=[M_('paper', None, rough=.9)]) for e in (-1, 1)]
    for i in range(6):
        a = 6.28 * i / 6 + .1
        if abs(math.sin(a)) < .5: continue
        pts = [(0, (.10 if k % 2 == 0 else .042) * math.sin(k * math.pi / 5), (.10 if k % 2 == 0 else .042) * math.cos(k * math.pi / 5)) for k in range(10)]; v = np.array([(-.012, y, z) for _, y, z in pts] + [(.012, y, z) for _, y, z in pts] + [(-.03, 0, 0), (.03, 0, 0)]); f = [(k, (k + 1) % 10, 20) for k in range(10)] + [((k + 1) % 10 + 10, k + 10, 21) for k in range(10)] + [(k, k + 10, (k + 1) % 10 + 10, (k + 1) % 10) for k in range(10)]; zz = 2.78 - .16 * (i % 3); put(mesh('star', v, f, C('FFE2A8'), [M_('plastic')], smooth=False), T(2.55 + .6 * math.cos(a), .98 * math.sin(a), zz)); mesh('str', *(lambda q: (q[0] + V(2.55 + .6 * math.cos(a), .98 * math.sin(a), zz + .09), q[1]))(lathe([(.0032, 0), (.0032, 3.33 - zz)], 6)), mats=[M_('paper')])
    lamp('POINT', 'g', (4.3, 0, 2.5), (0, 0, 0), ORANGE_, 330, .3); lamp('AREA', 'sky', (5.5, 0, 6.2), (5, 0, 0), C('7FB0AC'), 260, 6.); lamp('AREA', 'me', (-.4, 1.6, 2.4), (2.2, 0, 1.0), C('9CC4BE'), 26, 1.); lamp('POINT', 'mob', (2.0, 0, 2.3), (0, 0, 0), C('FFB060'), 14, .3); haze(.028, 20); cam((-.18, 0, 1.13), (3.0, .0, 1.62), 66, 5.6, 2.7)
if SC == 'freeze':
    world('9FC4D0', .07); mall(14); beds(sit=True, xs=(2.9, 6.1, 9.3)); ours(False); F_ = T(.68, .0, 1.355) @ R('y', -.12) @ R('x', -.10); goodnight((2.35, .55), [(2.35, .55, 2.02), (2.30, .50, 2.42), (1.90, .30, 2.46), (1.30, .10, 1.95)], F_, 1., {-1: ((1.85, -.55, 1.45), (1.05, -.42, 1.10), [[(.95, -.40, 1.13), (.86, -.36, 1.08), (.82, -.335, .99)], [(.95, -.45, 1.13), (.85, -.43, 1.08), (.80, -.415, .98)], [(.96, -.49, 1.12), (.87, -.50, 1.07), (.82, -.49, .98)], [(1.0, -.37, 1.10), (.93, -.31, 1.05), (.90, -.28, .97)]])}, .62)
    X, q = uv_sphere(1, 6, 5); L = []
    for i in range(1500): k = rng.random(); p = V(.10 + .75 * k, rng.normal(0, .05 + .30 * k), 1.02 + rng.normal(0, .03 + .22 * k)); L.append((X * rng.uniform(.0005, .0017) + p, q, (1, 1, 1)))
    mesh('breath', *merge(L), [M_('frost', 'E6F6FF', rough=.2, emit=.8)]); lamp('POINT', 'g', (.36, 0, 1.08), (0, 0, 0), C('FFA050'), 1.2, .10); lamp('AREA', 'sky', (3.5, 1.5, 6.0), (2, 0, 0), C('A8D8E8'), 190, 4.); lamp('AREA', 'back', (4.2, -1.8, 2.8), (1.0, 0, 1.3), C('B8E4F4'), 130, 1.2); lamp('AREA', 'l', (-.2, 1.2, 1.9), (.6, 0, 1.25), C('A8D4E4'), 9, .6); haze(.045, 14); cam((-.18, 0, 1.13), (1.0, .0, 1.22), 60, 5.6, .72)
draw([0], A.out, SC, True)
for f in glob.glob(os.path.join(tempfile.gettempdir(), 'hdt_*_%d.pc2' % os.getpid())): os.remove(f)
