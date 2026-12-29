"""@what.if.town as a real miniature (2026-12-29): "whoever's loudest picks the weather." The weather is made of things on the workbench: the sun is
a desk lamp, the snow is sugar through a kitchen sieve, and what is loudest is a real loudspeaker (Fixation; its cone moves with the record).
    python studio/town2/harbour.py --frames 0,90 --scale 50 --spp 16 --out DIR        frames 0-40: one piece (even frames only: it is shot on twos, as stop motion is)
Times and mouths: harbour.json (sound.py). One unit is ten centimetres. +x is towards us, z up. The people are turned wooden pegs, painted, with felt hats;
they move as such pegs are moved: whole, a drawing at a time, with other mouths put on. Three sets (1 the lamp, 2 the plug, 3 the snow); a piece never crosses two."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'lesson'))
from cast import *
from farm import puff, merge, inst, lamp
A = args(); J = json.load(open(os.path.join(HERE, 'harbour.json'))); F, still = frames(A.frames); F = F if still else [f for f in F if f % 2 == 0]
SAY = J['say']; D0, D1 = J['song_at']; S0 = J['song'][1]; END = J['frames'] / FPS; ST = lambda x: x - S0 + D0; HIT = ST(32.12); BP = .5
CUT = [0, SAY[1]['at'] - .12, SAY[2]['at'] - .08, SAY[3]['at'] - .30, SAY[4]['at'] - .10, D0, HIT, ST(34.12), ST(36.12), ST(38.12), D1]; CF = [2 * int(math.ceil(x * FPS / 2 - 1e-6)) for x in CUT]; SETS = (0, CF[5], CF[6], 10 ** 6)
def shot(t): f = t * FPS + 1e-3; return max(i for i, c in enumerate(CF) if f >= c or i == 0)
N = 1 + sum(F[0] >= x for x in SETS[1:3]); assert all(SETS[N - 1] <= f < SETS[N] for f in F), 'one set a piece'; SNOW = N == 3; CUTS.update(CF[1:])
def beat(t): return (t - HIT) / BP
def pulse(t, d=7.): return math.exp(-d * (beat(t) % 1) * BP) if HIT <= t < D1 else 0.
def hop(t, h, d=0.): x = (beat(t) - d) % 1; return h * 4 * x * (1 - x) if HIT <= t < D1 else 0.
def env(who, t): q = J['mouth'][who]; i = int(round(t * 60)); return q[i] if 0 <= i < len(q) else 0.
CONE = lambda t: (.05 * env('low', t) * math.sin(2 * math.pi * 6.5 * t) + .11 * env('low', t)) * (1. if t >= HIT else .25)
sc = begin(A.scale, A.spp, 0); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = (.0, .45, .1)[N - 1]; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.adaptive_threshold = .05; rng = np.random.default_rng(11)
FACEUS = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]); VIS = []
def put(o, M): o.matrix_world = Matrix(M.tolist()); return o
def shader(name): m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; return m, nt.nodes, nt.links.new, nt.nodes['Principled BSDF']
def grain(name, a, b, along=(1, 1, .08), scale=9., rough=.5, coat=0., bump=.25, wear=None, vc=False):
    """Wood (a to b along the grain); wear: a colour that shows through where paint has rubbed off; vc: tinted by the mesh's own colours."""
    m, N_, L, B = shader(name); n = N_.new; tc = n('ShaderNodeTexCoord'); mp = n('ShaderNodeMapping'); mp.inputs['Scale'].default_value = along; L(tc.outputs['Object'], mp.inputs[0]); no = n('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = scale; no.inputs['Detail'].default_value = 8; no.inputs['Roughness'].default_value = .65; no.inputs['Distortion'].default_value = .6; L(mp.outputs[0], no.inputs['Vector'])
    r = n('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .34; r.color_ramp.elements[1].position = .68; r.color_ramp.elements[0].color = (*C(a), 1); r.color_ramp.elements[1].color = (*C(b), 1); L(no.outputs[0], r.inputs[0]); out = r.outputs[0]
    if vc: v = n('ShaderNodeVertexColor'); v.layer_name = 'col'; mx = n('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; L(out, mx.inputs[1]); L(v.outputs[0], mx.inputs[2]); out = mx.outputs[0]
    if wear:
        w = n('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = 7.; w.inputs['Detail'].default_value = 9; w.inputs['Roughness'].default_value = .72; L(tc.outputs['Object'], w.inputs['Vector']); q = n('ShaderNodeValToRGB'); q.color_ramp.elements[0].position = .60; q.color_ramp.elements[1].position = .66; L(w.outputs[0], q.inputs[0]); mx = n('ShaderNodeMixRGB'); L(q.outputs[0], mx.inputs[0]); L(out, mx.inputs[1]); mx.inputs[2].default_value = (*C(wear), 1); out = mx.outputs[0]
    L(out, B.inputs['Base Color']); B.inputs['Roughness'].default_value = rough; B.inputs['Coat Weight'].default_value = coat; B.inputs['Coat Roughness'].default_value = .18; u = n('ShaderNodeBump'); u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = .012; L(no.outputs[0], u.inputs['Height']); L(u.outputs[0], B.inputs['Normal']); return m
def bx(c, h, M=None):
    """A plain box: eight corners (fast; thousands of them)."""
    v = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * h + c; v = v if M is None else ap(M, v); return v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]

# ---------- materials
siding = grain('siding', 'E8E8E8', 'FFFFFF', (1, .25, 1), 16, .72, 0, .35, vc=True, wear='A89078'); trimm = grain('trim', 'E9E2D2', 'FFFFFF', (1, 1, .3), 14, .6, 0, .2); shingle = grain('shingle', 'B5B5B5', 'FFFFFF', (1, 1, .4), 22, .85, 0, .5, vc=True); brick = mat('brick', None, rough=.9, bump=.6, bscale=60, noise=.2, nscale=20)
glass_ = mat('glass', C('20303C'), rough=.05, coat=1., emit=2.4 if SNOW else .25, emitcol=C('FFB65C')); stone = mat('stone', None, rough=.82, bump=.55, bscale=30, noise=.25, nscale=9); peg = grain('peg', 'D8A874', 'F0CFA2', (1, 1, .12), 12, .42, .25, .10); felt = mat('felt', None, rough=1., sheen=.9, bump=.8, bscale=150); wool = mat('wool', None, rough=1., sheen=.8, bump=1., bscale=70); enamel = mat('enamel', None, rough=.32, coat=.5, bump=.05, bscale=30)
snowm = mat('snowm', C('F4F8FF'), rough=.75, bump=.6, bscale=90, sss=.25, spec=.4)

# ---------- the table, the square
table = grain('table', '6A4526', 'A87A4C', (.10, 1, 1), 5, .45, .3, .25); mesh('table', *bx((-2, 0, -.55), (16, 16, .2)), mats=[table], smooth=False); mesh('base', *bx((-2.2, 0, -.20), (6.6, 3.9, .17)), mats=[grain('ply', 'C9A26C', 'E8CB98', (1, 1, .1), 20, .6)], smooth=False)
v_, f_, c_, k = [], [], [], 0; sv = [sculpt([(box((0, 0, 0), (.085 * rng.uniform(.8, 1.1), .062 * rng.uniform(.85, 1.1), .06), .035), (1, 1, 1), 0)], (-.12, -.1, -.09), (.12, .1, .09), .020)[:2] for _ in range(6)]
for i in range(74):
    for j in range(58):
        x, y = -8.6 + i * .176, -3.75 + j * .131 + (.065 if i % 2 else 0)
        v, f = sv[rng.integers(0, 6)]; M = T(x + rng.normal(0, .008), y + rng.normal(0, .006), -.055 + rng.normal(0, .009)) @ R('z', math.pi / 2 + rng.normal(0, .06)) @ R('x', rng.normal(0, .05)); g = rng.uniform(.62, 1.05); v_.append(ap(M, v)); f_.append(f + k); k += len(v); c_.append(np.broadcast_to(np.array(C(('9C9288', 'B0A598', '8A857E', 'A3937F')[rng.integers(0, 4)])) * g, (len(v), 3)))
co = mesh('cobbles', np.concatenate(v_), np.concatenate(f_), np.concatenate(c_), [stone]); mesh('sand', *bx((-2.2, 0, -.09), (6.6, 3.9, .062)), mats=[mat('sand', C('8F7F68'), rough=1., bump=.8, bscale=120)], smooth=False)

# ---------- houses: boards, shingles one by one, real frames
def house(x, y, yaw, w, d, h, col, roof, bal=False, seed=0):
    r = np.random.default_rng(seed); O = T(x, y, 0) @ R('z', yaw); V1, F1, C1, V2, F2, C2, TR, GL, k1, k2 = [], [], [], [], [], [], [], [], 0, 0; rh = w * .62; col, roof = np.array(C(col)), np.array(C(roof))
    def wall(cx, cy, half, ax, z0, z1, gable=0):
        nonlocal k1
        n = int((z1 - z0) / .105)
        for i in range(n):
            z = z0 + (i + .5) * .105; hw = half if z < h else half * max(.02, 1 - (z - h) / gable)
            c, s = ((cx, cy, z), (.016, hw, .056)) if ax == 0 else ((cx, cy, z), (hw, .016, .056)); sg = 1 if (cx if ax == 0 else cy) > 0 else -1
            v, f = bx((0, 0, 0), s, T(*c) @ (R('y', -.10 * sg) if ax == 0 else R('x', .10 * sg))); V1.append(v); F1.extend(tuple(q + k1 for q in p) for p in f); k1 += 8; C1.append(np.broadcast_to(col * r.uniform(.88, 1.06), (8, 3)))
    wall(d / 2, 0, w / 2, 0, 0, h + rh, rh); wall(-d / 2, 0, w / 2, 0, 0, h + rh, rh); wall(0, w / 2, d / 2, 1, 0, h); wall(0, -w / 2, d / 2, 1, 0, h)
    a = math.atan2(rh, w / 2); L = math.hypot(rh, w / 2) + .16; nr, nc = int(L / .125), int((d + .30) / .115)
    for s in (-1, 1):
        S_ = T(0, 0, h + rh + .035) @ R('x', -s * a) @ S(1, s, 1)
        for i in range(nr):
            for j in range(nc):
                g = r.uniform(.62, 1.10); v, f = bx((0, .082, 0), (.052 * r.uniform(.9, 1.02), .092, .011), S_ @ T(-d / 2 - .10 + (j + .5) * .115 + (.055 if i % 2 else 0) + r.normal(0, .004), i * .125, .010 + r.uniform(0, .012)) @ R('x', .11 + r.normal(0, .02)) @ R('z', r.normal(0, .03))); V2.append(v); F2.extend(tuple(q + k2 for q in p) for p in f); k2 += 8; C2.append(np.broadcast_to(roof * g, (8, 3)))
        TR.append(bx((0, L / 2 - .02, -.045), (d / 2 + .10, L / 2, .02), S_)); [TR.append(bx((e * (d / 2 + .115), L / 2 - .02, -.01), (.018, L / 2, .05), S_)) for e in (-1, 1)]
    TR += [bx((sx * d / 2, sy * w / 2, h / 2), (.045, .045, h / 2)) for sx in (-1, 1) for sy in (-1, 1)]; ridge = bx((0, 0, h + rh + .065), (d / 2 + .13, .035, .025)); V2.append(ridge[0]); F2.extend(tuple(q + k2 for q in p) for p in ridge[1]); C2.append(np.broadcast_to(roof * .7, (8, 3)))
    ws = [(yy * w * .27, zz) for yy in (-1, 1) for zz in ((h * .78,) if h < 1.6 else (h * .44, h * .82))] + [(0, h + rh * .36)]
    for yy, zz in ws:
        ww, wh = (.13, .17) if zz < h else (.09, .10)
        GL.append(bx((d / 2 + .012, yy, zz), (.018, ww, wh))); TR += [bx((d / 2 + .035, yy + s * (ww + .018), zz), (.028, .022, wh + .04)) for s in (-1, 1)] + [bx((d / 2 + .04, yy, zz + s * (wh + .018)), (.035, ww + .05, .022)) for s in (-1, 1)] + [bx((d / 2 + .036, yy, zz), (.012, .008, wh)), bx((d / 2 + .036, yy, zz), (.012, ww, .008))]
    dv = bx((d / 2 + .02, 0, .27), (.025, .15, .27)); TR += [bx((d / 2 + .035, s * .175, .29), (.03, .025, .30)) for s in (-1, 1)] + [bx((d / 2 + .035, 0, .585), (.035, .21, .025)), bx((d / 2 + .10, 0, .02), (.10, .22, .03))]
    if bal: zb = h * .60; TR += [bx((d / 2 + .20, 0, zb), (.20, .44, .022))] + [bx((d / 2 + .38, -.42 + .084 * i, zb + .11), (.010, .010, .11)) for i in range(11)] + [bx((d / 2 + .38, 0, zb + .225), (.016, .44, .014))] + [bx((d / 2 + .19, s * .43, zb + .225), (.20, .012, .014)) for s in (-1, 1)] + [bx((d / 2 + .10, s * .30, zb - .10), (.015, .02, .12), None) for s in (-1, 1)]
    def many(L): V_, F_, k = [], [], 0; [(V_.append(v), F_.extend(tuple(q + k + 0 for q in p) for p in f), k := k + 8) for v, f in L]; return np.concatenate(V_), [tuple(q for q in p) for p in F_]
    put(mesh('wall', np.concatenate(V1), F1, np.concatenate(C1), [siding], smooth=False), O); put(mesh('roof', np.concatenate(V2), F2, np.concatenate(C2), [shingle], smooth=False), O); put(mesh('trim', *many(TR), mats=[trimm], smooth=False), O); put(mesh('glass', *many(GL), mats=[glass_], smooth=False), O); put(mesh('door', *dv, mats=[grain('door%d' % seed, ('2F5F6A', '8A2F28', '3F5A34', 'C08A2E')[seed % 4], ('3F7480', 'A33C32', '55744A', 'D7A444')[seed % 4], (1, 1, .15), 14, .45, .3, .2, wear='8A6A48')], smooth=False), O)
    ch = [bx((-.05 + .02 * (i % 2), w * .24, h + rh * .62 + i * .052), (.085, .075, .022)) for i in range(11)]; V_, F_ = many(ch); put(mesh('chimney', V_, F_, np.repeat(np.array([C(('9A4A36', 'B05A40', '7E3E30')[i % 3]) for i in range(11)]), 8, 0), [brick], smooth=False), O)
    if SNOW:                                                                     # sugar on the roof: thick, uneven, hanging over the edge
        for s in (-1, 1):
            nu, nv = 46, 30; U, W_ = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv), indexing='ij'); lump = sum(np.sin(U * p + q) * np.sin(W_ * o + q * 2) * z for p, q, o, z in ((4, seed, 5, .5), (9, seed * 2., 8, .3), (17, seed + 1., 15, .2))); edge = np.clip((1 - np.abs(U)) / .12, 0, 1) ** .5 * np.clip((1 - W_) / .12, 0, 1) ** .5; th = .05 + (.19 + .045 * lump) * edge; P = np.stack([U * (d / 2 + .15), W_ * (L + .07) - .01, th], -1).reshape(-1, 3); S_ = T(0, 0, h + rh + .03) @ R('x', -s * a) @ S(1, s, 1)
            put(mesh('snowroof', ap(S_, P), [(i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1) for i in range(nu - 1) for j in range(nv - 1)], mats=[snowm]), O)
        X, q = uv_sphere(1, 20, 14); put(mesh('cap', X[:, [1, 2, 0]] * [.13, .12, .11] + [-.04, w * .24, h + rh * .62 + .585], q, mats=[snowm]), O)
HS = [(-1.2, -2.35, .62, 1.35, 1.5, 1.65, 'C2473A', '5A5450'), (-1.35, 2.35, -.62, 1.40, 1.5, 1.75, 'E3B04A', '6A4A3C'), (-3.2, -2.55, .40, 1.45, 1.6, 2.15, 'E9E4D8', '4E5A62'), (-3.35, 2.55, -.40, 1.40, 1.6, 1.95, '6FA3A8', '5A5450'), (-5.3, -2.3, .25, 1.5, 1.6, 1.8, '7E9C6A', '6A4A3C'), (-5.4, 2.35, -.25, 1.5, 1.6, 2.2, 'D98A74', '4E5A62'), (-7.2, -2.0, .15, 1.5, 1.6, 2.4, 'C9B28A', '5A5450'), (-7.3, 2.1, -.15, 1.5, 1.6, 2.1, 'B5533F', '4E5A62')]
if N == 2: HS = [(-2.6, -2.75, .5, 1.45, 1.5, 1.8, 'E9E4D8', '4E5A62'), (-2.5, 2.75, -.5, 1.4, 1.5, 1.7, 'C2473A', '5A5450'), (-4.6, -3.3, .3, 1.5, 1.6, 2.2, 'E3B04A', '6A4A3C'), (-4.6, 3.3, -.3, 1.5, 1.6, 2.1, '6FA3A8', '5A5450')]
for i, q in enumerate(HS): house(*q, bal=False, seed=i + 1)

# ---------- the loudspeaker: walnut, rubber, paper, screws
def speaker(M, s=1.):
    M = M @ S(s); X, q = lathe([(0, -.55), (.90, -.55), (.90, .4), (0, .4)], 96); hole = put(mesh('hole', X, q, smooth=False), M @ T(1.2, 0, 1.32) @ FACEUS); hole.hide_render = True
    def cut(o): b = o.modifiers.new('hole', 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.object = hole; b.solver = 'EXACT'; return o
    w, d, h = 1.22, 1.15, 2.05; wal = grain('walnut', '3A2010', '7C4C28', (1, 1, .06), 5, .35, .5, .15); cut(put(mesh('cab', *cuboid((0, 0, h), (d, w, h), (1, 1, 1), bev=.05), mats=[wal], smooth=False), M)); cut(put(mesh('baffle', *cuboid((d + .02, 0, h), (.03, w - .07, h - .07), (1, 1, 1), bev=.02), mats=[mat('baff', C('17171A'), rough=.55, bump=.3, bscale=150)], smooth=False), M))
    rub, pap, alu, cap_ = mat('rubber', C('0E0E10'), rough=.42, spec=.4), mat('paper', C('6A5A48'), rough=.85, bump=.9, bscale=60), mat('alu', C('B9BCC2'), rough=.28, metal=1., bump=.05, bscale=200), mat('dust', C('1C1A19'), rough=.5, coat=.3)
    def ring_(z, prof, m, mv=0): X, q = lathe(prof, 96); o = mesh('r', X, [p[::-1] for p in q], mats=[m]); O = M @ T(d + .05, 0, z) @ FACEUS; place(o, F, (lambda t: O @ T(0, 0, CONE(t))) if mv == 1 else (lambda t: O @ T(0, 0, .3 * CONE(t)) @ S(1, 1, 1 + 5 * CONE(t)))) if mv else put(o, O)
    push = 0.
    for z, r in ((1.32, .92),):
        ring_(z, [(r * 1.08, 0), (r * 1.08, .05), (r * 1.05, .06), (r * .98, .055), (r * .97, .02)], alu); ring_(z, [(r * .97, .025)] + [(r * (.97 - .15 * q), .025 + push * q + .075 * math.sin(math.pi * q)) for q in np.linspace(0, 1, 12)], rub, 2); ring_(z, [(r * .83, .02 + push), (r * .70, -.10 + push), (r * .50, -.24 + push), (r * .34, -.33 + push)], pap, 1); ring_(z, [(r * .36, -.32 + push)] + [(r * .36 * math.cos(q), -.32 + push + r * .20 * math.sin(q)) for q in np.linspace(.1, math.pi / 2, 9)], cap_, 1)
        for i in range(8): a = 6.283 * (i + .5) / 8; X, q = lathe([(0, .02), (.028, .018), (.034, 0)], 14); put(mesh('screw', X, [p[::-1] for p in q], mats=[alu]), M @ T(d + .11, r * 1.03 * math.cos(a), z + r * 1.03 * math.sin(a)) @ FACEUS)
    z = 3.12; ring_(z, [(.42, 0), (.42, .035), (.40, .045), (.20, .02), (.17, .0)], alu); ring_(z, [(.17, .0)] + [(.16 * math.cos(q), .01 + .13 * math.sin(q)) for q in np.linspace(.1, math.pi / 2, 9)], mat('silk', C('2A2D33'), rough=.35, coat=.4))
if N == 2: speaker(T(-1.55, 0, 0), 1.0)
if N == 3: speaker(T(-5.2, 0, 0), .92)
def cable(pts, r=.05, col='141416'):
    cu = bpy.data.curves.new('cable', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 5; s = cu.splines.new('NURBS'); s.points.add(len(pts) - 1); s.use_endpoint_u = True; s.order_u = 4
    for q, p in zip(s.points, pts): q.co = (*p, 1)
    cu.materials.append(mat('cable', C(col), rough=.5)); o = bpy.data.objects.new('cable', cu); bpy.context.collection.objects.link(o)


# ---------- the people: turned pegs. Feet at the origin, facing +x, .62 tall. Everything about them is a function of the time
SKINS = ('F0CFA2', 'C98F62', '8A5A3A', 'E6B98C')
def person(at, coat, hat=None, skin=0, face=lambda t: 'flat', scarf=None, arms=lambda t: ((-1.15, .2), (-1.15, .2)), hair=None, head=lambda t: (0, 0, 0), s=1., faces=('flat',)):
    """at(t): where the peg stands (4x4); face(t): the mouth it wears, one of `faces`; arms(t): (up, forward) each; head(t): yaw, pitch, roll."""
    B = lambda o, L=np.eye(4), ok=None: (place(o, F, lambda t: at(t) @ S(s) @ L), ok and VIS.append((o, ok)))[0]
    H_ = lambda t: at(t) @ S(s) @ T(0, 0, .435) @ R('z', head(t)[0]) @ R('y', head(t)[1]) @ R('x', head(t)[2])
    def K(o, L=np.eye(4), ok=None): place(o, F, lambda t: H_(t) @ L); ok and VIS.append((o, ok))
    pr = [(0, 0), (.118, 0), (.128, .015), (.130, .05), (.122, .16), (.100, .26), (.070, .315), (.055, .335), (0, .335)]; X, q = lathe(pr, 40); B(mesh('peg', X, q, mats=[mat('coat' + coat, C(coat), rough=.38, coat=.35, bump=.12, bscale=26, noise=.07, nscale=14)]))
    X, q = lathe([(.129, .004), (.133, .012), (.133, .05), (.129, .058)], 40); B(mesh('foot', X, q, mats=[mat('foot', C('2A2F45'), rough=.45, coat=.3)])); X, q = uv_sphere(.128, 40, 28); K(mesh('head', X[:, [1, 2, 0]], q, mats=[peg if skin == 0 else mat('skin%d' % skin, C(SKINS[skin]), rough=.42, coat=.25, bump=.08, bscale=30)]))
    ink = mat('ink', C('1A1412'), rough=.3, coat=.6); rose = mat('rose', C('E0705A'), rough=.6); mk = mat('mink', C('5A1E16'), rough=.4); ph = rng.uniform(0, 3); blink = lambda t: .15 if (t + ph) % 2.6 < .10 else 1.
    for y in (-1, 1): X, q = uv_sphere(1, 14, 10); o = mesh('eye', X * [.006, .013, .017], q, mats=[ink]); E = R('z', y * .34) @ R('y', -.05) @ T(.125, 0, 0); place(o, F, lambda t, E=E: H_(t) @ E @ S(1, 1, blink(t))); K(mesh('chk', X * [.004, .021, .015], q, mats=[rose]), R('z', y * .56) @ R('y', .24) @ T(.1265, 0, 0))
    for fc in faces:
        pts = dict(flat=[(y, -.052) for y in (-.022, 0, .022)], smile=[(y, -.046 - .022 * (1 - (y / .04) ** 2)) for y in np.linspace(-.04, .04, 7)], sad=[(y, -.062 + .016 * (1 - (y / .03) ** 2)) for y in np.linspace(-.03, .03, 7)]).get(fc); ok = lambda t, fc=fc: face(t) == fc
        if pts: L = [(math.sqrt(.1285 ** 2 - y * y - z * z), y, z) for y, z in pts]; K(mesh('mouth', *sculpt([(chain(L, [.0052] * len(L)), C('5A1E16'), 0)], (.08, -.06, -.10), (.15, .06, -.02), .0032), [mk]), ok=ok)
        else: X, q = uv_sphere(1, 18, 12); K(mesh('mouth', X * ([.008, .022, .027] if fc == 'o' else [.007, .014, .013]), q, mats=[mk]), R('y', .44) @ T(.123, 0, 0), ok)
    for i, y in enumerate((-1, 1)):
        v, f, c = sculpt([(cap((0, 0, 0), (.165, 0, 0), .031, .027), C(coat), 0), (ell((.187, 0, 0), (.029,) * 3), C(SKINS[skin]), .003)], (-.05, -.05, -.05), (.23, .05, .05), .0075); o = mesh('arm', v, f, c, [mat('armm', rough=.4, coat=.3)])
        def am(t, i=i, y=y): u, w = arms(t)[i]; return at(t) @ S(s) @ frame(V(0, y * .088, .262), V(math.cos(u) * math.sin(w), y * math.cos(u) * math.cos(w), math.sin(u)))
        place(o, F, am)
    if scarf: v, f, c = sculpt([(torus((0, 0, .330), .078, .027), C(scarf), 0), (cap((.09, .045, .32), (.118, .062, .20), .024, .021), C(scarf), .01)], (-.13, -.13, .15), (.16, .13, .38), .0085); B(mesh('scarf', v, f, c, [wool]))
    if hair: v, f, c = sculpt([(ell((-.012, 0, .02), (.137, .137, .128)), C(hair), 0), (box((.13, 0, -.06), (.13, .2, .115), .03), C(hair), None)], (-.17, -.17, -.14), (.17, .17, .17), .009); K(mesh('hair', v, f, c, [wool]))
    if hat in ('santa', 'elf'):
        h = .27 if hat == 'santa' else .34; pr = [(.128 * (1 - (i / 14) ** 1.15) + .007, h * i / 14) for i in range(15)]; X, q = lathe(pr, 36); k = (X[:, 2:3] / h) ** 2; col = C('B81E22') if hat == 'santa' else np.where((np.floor(X[:, 2] / h * 6) % 2 > .5)[:, None], C('1E55B8'), C('3F86DC')); X = X + k * [-.02, .15 if hat == 'santa' else -.09, -.07 if hat == 'santa' else -.02]; Q_ = T(-.012, 0, .060) @ R('y', -.12); K(mesh('hat', X, q, col, [felt]), Q_); tip = V(-.02, .15 if hat == 'santa' else -.09, h - (.07 if hat == 'santa' else .02))
        v, f, c = sculpt([(torus((0, 0, .004), .122, .027), C('F6F0E4') if hat == 'santa' else C('A9D4F5'), 0), (ell(tip, (.040,) * 3), C('F6F0E4') if hat == 'santa' else C('E9B93A'), 0)], (-.17, -.17, -.05), (.17, .22, h + .06), .0085); K(mesh('brim', v, f, c, [wool]), Q_)
    if hat == 'top': X, q = lathe([(0, .19), (.082, .19), (.086, .18), (.080, .02), (.135, .012), (.138, 0), (.08, -.004), (0, -.004)], 40); K(mesh('top', X, q, mats=[mat('silkhat', C('17161A'), rough=.35, sheen=.6)]), T(-.01, 0, .105) @ R('y', -.08))
    if hat == 'cap': v, f, c = sculpt([(ell((-.005, 0, .055), (.130, .130, .085)), C(hair or '3F5A34'), 0), (ell((.115, 0, .055), (.075, .085, .012)), C(hair or '3F5A34'), .01), (box((0, 0, -.05), (.3, .3, .09)), C('3F5A34'), None)], (-.16, -.16, .02), (.21, .16, .16), .008); K(mesh('cap', v, f, c, [felt]))
    if hat != 'top' and SNOW: o = mesh('hatsnow', *puff(np.random.default_rng(int(ph * 99)), .030, 6, .6), mats=[snowm]); K(o, T(-.02, .03 if hat == 'santa' else -.02, (.20 if hat in ('santa', 'elf') else .13)) @ S(1.1, 1.1, .6), lambda t: t > ST(35.1))
def parasol(M, a, b, h=.95):
    """A cocktail umbrella: a paper disc on a toothpick."""
    n = 16; X = [(0, 0, h)] + [(r * math.cos(6.283 * i / (2 * n)), r * math.sin(6.283 * i / (2 * n)), h - .20 * (r / .42) ** 1.1 - (.014 if i % 2 else 0)) for r in (.14, .28, .42) for i in range(2 * n)]; q = [(0, 1 + i, 1 + (i + 1) % (2 * n)) for i in range(2 * n)] + [(1 + 2 * n * k + i, 1 + 2 * n * (k + 1) + i, 1 + 2 * n * (k + 1) + (i + 1) % (2 * n), 1 + 2 * n * k + (i + 1) % (2 * n)) for k in range(2) for i in range(2 * n)]; col = [C('FFFFFF')] + [C(a) if (i // 4) % 2 else C(b) for r in range(3) for i in range(2 * n)]
    put(mesh('paper', X, q, col, [mat('paperu', rough=.8, trans=.0, sss=.3)], smooth=False), M); X, q = lathe([(.012, 0), (.012, h + .06), (0, h + .08)], 10); put(mesh('stick', X, q, mats=[peg]), M)
def tag(M, w, size=.17):
    put(mesh('card', *bx((0, 0, 0), (.004, .22, .12)), mats=[mat('cardp', C('F3EAD6'), rough=.9, bump=.4, bscale=80)], smooth=False), M); c = bpy.data.curves.new('t', 'FONT'); c.body = w; c.font = bpy.data.fonts.load(os.path.join(HERE, '..', '..', 'fonts', 'CoveredByYourGrace.ttf')); c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .0005; c.materials.append(mat('pen', C('1D3A6E'), rough=.8)); o = bpy.data.objects.new('t', c); bpy.context.collection.objects.link(o); put(o, M @ T(.006, 0, 0) @ FACEUS)
def tag(at, w, size=.17):
    place(mesh('card', *bx((0, 0, 0), (.004, .22, .12)), mats=[mat('cardp', C('F3EAD6'), rough=.9, bump=.4, bscale=80)], smooth=False), F, at); c = bpy.data.curves.new('t', 'FONT'); c.body = w; c.font = bpy.data.fonts.load(os.path.join(HERE, '..', '..', 'fonts', 'CoveredByYourGrace.ttf')); c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .0005; c.materials.append(mat('pen', C('1D3A6E'), rough=.8)); o = bpy.data.objects.new('t', c); bpy.context.collection.objects.link(o); place(o, F, lambda t: at(t) @ T(.006, 0, 0) @ FACEUS)
CROWD = [('6E8F5A', 1, None, '4A2A1C'), ('C9A03A', 0, 'cap', '7A3A2A'), ('8A5FA0', 2, None, '1C1614'), ('D98A9A', 3, None, 'B9B4C4'), ('4F8F96', 1, 'cap', '3F5A34'), ('D9762E', 0, None, '8A5A30'), ('E8E0CC', 2, None, '2A1D18'), ('7A8FB8', 3, 'cap', '8A2F28'), ('A8483A', 0, None, 'D9B36A'), ('5A6A4A', 1, None, '3A2A20')]
def desklamp(M):
    X, q = lathe([(.30, 1.30), (.34, 1.28), (.40, 1.12), (.52, .86), (.86, .34), (1.06, .04), (1.09, 0), (1.05, .02), (.84, .34), (.50, .84), (.38, 1.08), (0, 1.12)], 72); n = 72; col = np.where((np.arange(len(X)) < 7 * n)[:, None], C('E9B22C'), C('FFF6E0')); put(mesh('shade', X, q, col, [enamel]), M); br = mat('brass', C('C99A4A'), rough=.25, metal=1.); X, q = lathe([(.16, 1.28), (.18, 1.30), (.18, 1.58), (.10, 1.66), (0, 1.66)], 40); put(mesh('sock', X, q, mats=[br]), M); X, q = uv_sphere(.34, 40, 28); put(mesh('bulb', X + [0, 0, .42], q, mats=[mat('bulb', C('FFFFFF'), emit=26., emitcol=(1., .80, .48))]), M)
def sieve(M):
    AT, M = M, np.eye(4)
    def put(o, M_): place(o, F, lambda t: AT(t) @ M_); return o
    X, q = lathe([(1.28, .02), (1.33, .0), (1.36, .05), (1.33, .30), (1.28, .32), (1.26, .28), (1.28, .02)], 90); st = mat('steel', C('C9CCD2'), rough=.22, metal=1.); put(mesh('rim', X, q, mats=[st]), M); L = []
    for i in range(-26, 27):
        u = i * .048; h = math.sqrt(max(0, 1.27 ** 2 - u * u)); zs = lambda p: -.30 * (1 - min(1, (p * p + u * u) / 1.62)) + .05
        for ax in (0, 1):
            P = np.linspace(-h, h, 9)
            for a, b in zip(P, P[1:]): p, q_ = ((a, u, zs(a)), (b, u, zs(b))) if ax == 0 else ((u, a, zs(a)), (u, b, zs(b))); p, q_ = V(*p), V(*q_); m_ = (p + q_) / 2; L.append(bx((0, 0, 0), (np.linalg.norm(q_ - p) / 2, .0065, .0065), frame(m_, q_ - p)))
    v = np.concatenate([a for a, _ in L]); f = [tuple(q + 8 * i for q in p) for i, (_, fs) in enumerate(L) for p in fs]; put(mesh('mesh', v, f, mats=[st], smooth=False), M); X, q = lathe([(.07, 1.30), (.085, 1.4), (.10, 3.6), (0, 3.7)], 24); put(mesh('handle', X, q, mats=[grain('handle', '7A4A26', 'B97C48', (1, 1, .08), 8, .45, .3)]), M @ T(0, 0, .16) @ R('x', -1.35) @ R('z', 0)); X, q = uv_sphere(1, 40, 24); put(mesh('sugar', X[:, [1, 2, 0]] * [1.05, 1.05, .22] + [0, 0, .0], q, mats=[snowm]), M)


rx = lambda x, y, yaw=0., z=0.: T(x, y, z) @ R('z', yaw)
wob = lambda t, k, a=.012: a * math.sin(7.3 * round(t * 7.5) + 3.1 * k)                # a peg never stands quite as it stood on the last picture
if N == 1:
    MAY, SUM, SN, LO = SAY[1]['at'], SAY[2]['at'], SAY[3]['at'], SAY[4]['at']; sag = lambda t: bump(t, MAY, MAY + .2, 99, 100)
    desklamp(T(-.9, .10, 3.15) @ R('y', .20) @ R('x', -.05))
    say = lambda who, t, rest: ('o' if env(who, t) > .62 else 'u' if env(who, t) > .22 else rest)
    def red_h(t): n = shot(t); a = bump(t, SN - .2, SN - .05, 99, 100); return (.10 * math.sin(1.3 * t) * (n == 0) + a * (.75 if n == 3 else .05) + .12 * (n == 2), -.10 * env('red', t) - .06 * (n == 4), .05 * env('red', t))
    person(lambda t: rx(2.05, -.46, .16) @ T(0, 0, .02 * env('red', t)) @ R('x', wob(t, 1)), 'B81E22', 'santa', 0, lambda t: say('red', t, 'flat'), None, lambda t: ((-.9, .3), (mix(.55, 1.0, bump(t, .3, .5, 1.6, 1.9)), 1.2 - .3 * (shot(t) == 2))), '4A2A1C', red_h, faces=('flat', 'o', 'u'))
    up = lambda t: ss(SN - .20, SN + .05, t)
    person(lambda t: rx(2.10, .46, -.16) @ T(0, 0, .02 * env('blue', t)) @ R('x', wob(t, 2) - .03 * sag(t)), '1E55B8', 'elf', 0, lambda t: say('blue', t, 'sad'), 'A9D4F5', lambda t: ((-.55 + .30 * up(t), 1.25),) * 2, '2A1D18', lambda t: (-.10 - .5 * bump(t, SUM, SUM + .2, SN - .3, SN - .1), .06 + .05 * sag(t) - .10 * up(t), .05 * math.sin(1.7 * t)), faces=('sad', 'o', 'u'))
    tag(lambda t: rx(2.33, .44, -.16, .155 + .055 * up(t)) @ R('y', -.12) @ R('x', wob(t, 5, .02)) @ S(.86), 'snow?')
    O = T(-.15, 0, 0); X, q = lathe([(0, 0), (.36, 0), (.36, .07), (.20, .12), (.20, .52), (.36, .57), (.36, .64), (0, .64)], 48); put(mesh('spool', X, q, mats=[peg]), O @ T(.8, 0, 0)); X, q = lathe([(.21, .12), (.25, .16)] + [(.25 + .012 * (i % 2), .16 + .32 * i / 20) for i in range(21)] + [(.21, .52)], 48); put(mesh('thread', X, q, mats=[mat('thread', C('C2473A'), rough=.8, sheen=.5)]), O @ T(.8, 0, 0))
    sh = lambda t: env('mayor', t); mm = lambda t: O @ T(.8, 0, .64) @ R('z', .25 * math.sin(1.1 * t) * (shot(t) == 0)) @ R('y', -.10 * sh(t)) @ R('x', .05 * math.sin(40 * t) * sh(t)); person(mm, '24232A', 'top', 3, lambda t: 'o', 'B81E22', lambda t: ((-.8, .3), (.35, 1.3)), 'B9B4C4', faces=('o',))
    X, q = lathe([(.022, 0), (.028, .06), (.05, .16), (.115, .26), (.12, .262), (.11, .255)], 28); place(mesh('horn', X, q, mats=[mat('hornm', C('D9A441'), rough=.22, metal=1.)]), F, lambda t: mm(t) @ T(.15, 0, .375) @ R('y', math.pi / 2 + .05) @ S(1 + .18 * sh(t), 1 + .18 * sh(t), 1 + .10 * sh(t)))
    for i, (x, y) in enumerate(((.85, -1.05), (.55, .95), (-.35, -.62), (-.55, .55), (-1.6, -.75), (-1.9, .62), (-2.9, -.55), (-3.3, .5), (-4.4, -.3))):
        c, sk, ht, hr = CROWD[i]; yw = rng.uniform(-.5, .5); person(lambda t, x=x, y=y, yw=yw, i=i: rx(x, y, yw) @ R('x', wob(t, i) + .10 * sag(t) * (1 if i % 2 else -1)) @ S(1, 1, 1 - .05 * sag(t)), c, ht, sk, lambda t, i=i: 'sad' if t > MAY or i % 3 == 1 else 'flat', hair=hr, head=lambda t, i=i: (.2 * math.sin(.9 * t + i), .12 * sag(t), 0), s=rng.uniform(.88, 1.04), faces=('flat', 'sad'))
        if i in (0, 1, 3, 4, 7): parasol(rx(x - .05, y + (.18 if y > 0 else -.18), 0) @ R('x', .10 if y < 0 else -.10), ('E0483A', '2F8FA8', 'E9A93A', '5A9A5A')[i % 4], 'FFF6E8', .92)
if N == 2:                                                                       # the plug, as long as he is tall, goes into his back
    ON = ST(31.11); d_ = V(-.50, .866, 0); BP_ = V(1.25, .42, 0); k_ = lambda t: float(keys(t, [(D0, 0), (ST(30.61), .55), (ST(30.80), .55), (ON, 1., 'i')])); jolt = lambda t: ring(t - ON, 5, 6); turn = lambda t: ss(ON + .12, ON + .36, t); inh = lambda t: ss(ST(31.65), ST(31.98), t)
    mb = lambda t: T(*BP_) @ T(0, 0, .10 * max(0, jolt(t))) @ R('z', mix(1.55, 2.10, k_(t)) + .55 * turn(t)) @ R('y', -.13 * inh(t)) @ R('x', wob(t, 2)) @ S(1 + .05 * inh(t), 1 + .05 * inh(t), 1 + .05 * inh(t))
    person(mb, '1E55B8', 'elf', 0, lambda t: 'o' if t > ON else 'flat', 'A9D4F5', lambda t: ((mix(-.7, .35, turn(t)), 1.35), (mix(-.7, .35, turn(t)), 1.35)) if t > ON + .05 or t < ON else ((.9, .2), (.9, .2)), '2A1D18', lambda t: (-1.25 * (1 - turn(t)) , -.22 * turn(t) - .10 * inh(t), 0), faces=('flat', 'o'))
    tipf = BP_ - d_ * .115; tail = lambda t: tipf - d_ * (.60 + .42 * (1 - k_(t))) + V(0, 0, .215 + .012 * math.sin(25 * t) * (k_(t) < 1)); rp = lambda t: tail(t) * V(1, 1, 0) - d_ * .24 + V(.02, 0, 0)
    person(lambda t: T(*rp(t)) @ T(0, 0, .02 * abs(math.sin(9 * t)) * (k_(t) < 1)) @ R('z', 2.05) @ R('y', .14 * (t < ON)) @ R('x', wob(t, 1)), 'B81E22', 'santa', 0, lambda t: 'smile' if t > ON - .1 else 'flat', None, lambda t: ((-.15, 1.35), (-.15, 1.35)) if t < ON + .3 else ((.55, -.35), (.55, -.35)), '4A2A1C', lambda t: (-1.15 if t > ON - .35 else -.55, 0, .08 * math.sin(8 * t)), faces=('flat', 'smile'))
    br = mat('gold', C('E0B45A'), rough=.18, metal=1.); JM = lambda t: T(*tail(t)) @ frame((0, 0, 0), d_) @ R('y', math.pi / 2) @ S(.50) @ T(0, 0, .60); X, q = lathe([(.0, .62), (.028, .60), (.045, .56), (.036, .51), (.047, .47), (.047, .36), (.040, .355), (.040, .335), (.047, .33), (.047, .02), (.10, .0), (.10, -.03)], 30); place(mesh('jack', X, q, mats=[br]), F, JM); X, q = lathe([(.105, .0), (.115, -.02), (.115, -.42), (.085, -.52), (.055, -.60), (0, -.60)], 30); place(mesh('jackb', X, q, mats=[mat('jackb', C('E9A93A'), rough=.4, coat=.4)]), F, JM)
    cu = bpy.data.curves.new('cable', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .026; cu.bevel_resolution = 5; spl = cu.splines.new('NURBS'); spl.points.add(6); spl.use_endpoint_u = True; spl.order_u = 4; cu.materials.append(mat('cable', C('2A2A30'), rough=.5)); co_ = bpy.data.objects.new('cable', cu); bpy.context.collection.objects.link(co_)
    def cablep(t): e = tail(t); return [e, e + V(.10, -.10, -.04), e + V(.20, -.35, -.18), (1.2, -1.15, .03), (.4, -1.7, .03), (-1.0, -1.75, .03), (-3.0, -1.5, .03)]
    for i, (x, y) in enumerate(((.25, 1.50), (-.35, 1.8), (.05, -1.30), (-.6, -1.75), (.5, 1.9))): c, sk, ht, hr = CROWD[i + 2]; yw = math.atan2(-y * .4, 1.2); person(lambda t, x=x, y=y, yw=yw, i=i: rx(x, y, yw) @ R('x', wob(t, i)), c, ht, sk, lambda t: 'flat', hair=hr, head=lambda t, y=y: (-.4 * np.sign(y) * ss(D0, ON, t), 0, 0), s=rng.uniform(.9, 1.02))
if N == 3:
    BUR = lambda t: 1. if t >= CF[10] / FPS else 0.; DEP = lambda t: .44 if BUR(t) else float(keys(t, [(HIT, -.07, 'l'), (ST(33.6), -.01, 'l'), (ST(36.1), .03, 'l'), (ST(38.1), .06, 'l'), (D1, .16, 'l')]))
    sieve(lambda t: T(-1.2, .15, 4.25) @ T(0, .16 * math.sin(math.pi * beat(t)) * (t < D1), .10 * pulse(t)) @ R('y', .24) @ R('x', .10 + .05 * math.sin(math.pi * beat(t)) * (t < D1)) @ S(.92))
    n = 170; X, Y = np.meshgrid(np.linspace(-8.7, 4.6, n), np.linspace(-3.85, 3.85, n), indexing='ij'); Z = .035 + .020 * np.sin(2.1 * X + 1) * np.sin(2.6 * Y) + .012 * np.sin(6.1 * X) * np.sin(5.3 * Y + 2) + .10 * np.clip((np.abs(Y) - 1.5) / 1.2, 0, 1) ** 2; Z += .008 * np.sin(17 * X + 2 * np.sin(9 * Y)) * np.sin(15 * Y); Z -= .050 * np.exp(-(Y / .85) ** 6) * (.45 + .55 * np.sin(9 * X + 3 * np.sin(4 * Y)) * np.sin(11 * Y + 2 * np.sin(3 * X))).clip(0)
    g = mesh('snowg', np.stack([X, Y, Z], -1).reshape(-1, 3), [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(n - 1) for j in range(n - 1)], mats=[snowm]); place(g, F, lambda t: T(0, 0, DEP(t)))
    def dance(x, y, yaw, i, h=.17, buried=0., bx_=None):
        """On the beat: up, over to one side, down with a knock. After the song: up to the chin in it."""
        def at(t):
            if BUR(t): X_ = bx_ or (x, y); return rx(X_[0], X_[1], yaw * .4, .10 - buried) @ R('x', wob(t, i, .02))
            s_ = math.sin(math.pi * beat(t) + (math.pi if i % 2 else 0)); k = bump(t, HIT - .1, HIT - .01, HIT + .05, HIT + .35); return rx(x - .10 * k, y, yaw + .25 * s_, max(0, DEP(t)) + .02 + hop(t, h, 0)) @ R('x', .16 * s_) @ R('y', -.30 * k) @ S(1 + .05 * pulse(t, 12), 1 + .05 * pulse(t, 12), 1 - .08 * pulse(t, 12))
        return at
    wave = lambda i: lambda t: ((-1.0, .3), (-1.0, .3)) if BUR(t) else ((.75 + .35 * math.sin(math.pi * beat(t) + i), .3), (.75 - .35 * math.sin(math.pi * beat(t) + i), .3))
    say = lambda who, t, a, b: ('o' if env(who, t) > .55 else 'u' if env(who, t) > .2 else b if BUR(t) else a); E9 = (SAY[5]['at'], SAY[6]['at'])
    nod = lambda i: lambda t: (.0, .0, .02 * math.sin(3 * t + i)) if BUR(t) else (.2 * math.sin(math.pi * beat(t) / 2 + i), -.12 + .14 * pulse(t), .10 * math.sin(math.pi * beat(t) + i))
    person(dance(1.85, .34, -.08, 1, bx_=(1.75, .42)), '1E55B8', 'elf', 0, lambda t: say('blue', t, 'smile', 'flat'), 'A9D4F5', wave(1), '2A1D18', lambda t: nod(1)(t) if not BUR(t) else (-.55 * bump(t, E9[0] - .1, E9[0] + .15, E9[1] - .25, E9[1] - .05), -.18 * ss(E9[1] - .1, E9[1] + .1, t), .03 * math.sin(30 * t)), faces=('smile', 'flat', 'o', 'u'))
    person(dance(1.75, -.44, .12, 0, bx_=(1.75, -.40)), 'B81E22', 'santa', 0, lambda t: 'flat' if BUR(t) else 'smile', None, wave(0), '4A2A1C', lambda t: nod(0)(t) if not BUR(t) else (.55 * bump(t, E9[0] - .05, E9[0] + .2, 99, 100), 0, .03 * math.sin(31 * t)), faces=('smile', 'flat'))
    MH = lambda t: .06 * bump(t, E9[0] - .05, E9[0] + .08, E9[0] + .55, E9[0] + .75); md = dance(.55, .95, -.25, 2, .12, .30, (2.05, -.03)); person(lambda t: T(0, 0, MH(t)) @ md(t), '24232A', 'top', 3, lambda t: 'flat' if t < ST(36.6) else 'smile', 'B81E22', lambda t: ((-1.1, .2), (-1.1, .2)) if t < ST(36.6) else wave(2)(t), 'B9B4C4', lambda t: nod(2)(t) if not BUR(t) else (0, 0, .08 * math.sin(14 * t) * (MH(t) > .01)), faces=('flat', 'smile'))
    for i, (x, y) in enumerate(((.75, -1.05), (-.25, -.35), (-.45, .42), (-1.25, -.95), (-1.35, .95), (-2.0, -.15), (-2.6, .7), (-2.7, -.75), (-3.3, .1))): c, sk, ht, hr = CROWD[i]; person(dance(x, y, rng.uniform(-.4, .4), i, rng.uniform(.13, .24), rng.uniform(-.04, .06)), c, ht, sk, lambda t: 'flat' if BUR(t) else 'smile', hair=hr, arms=wave(i), head=nod(i), s=rng.uniform(.88, 1.04), faces=('smile', 'flat'))
    # what falls: sugar crystals in clumps, and here and there a real flake with six arms
    r3 = np.random.default_rng(5); FL = []
    for k in range(3):
        L = [];
        for _ in range(7): M_ = T(*r3.normal(0, .55, 3)) @ R('x', r3.uniform(0, 6)) @ R('y', r3.uniform(0, 6)); L.append((*bx((0, 0, 0), r3.uniform(.30, .62, 3), M_), (1, 1, 1)))
        FL.append(mesh('sugar%d' % k, *merge(L), mats=[snowm], smooth=False))
    for k in range(2):
        L = []
        for a in range(6):
            Q_ = R('z', a * math.pi / 3); L.append((*bx((.75, 0, 0), (.75, .055, .035), Q_), (1, 1, 1)))
            for u, l in (((.55, .30), (.95, .36), (1.25, .20)) if k else ((.70, .42), (1.15, .26))): L += [(*bx((l / 2, 0, 0), (l / 2, .045, .03), Q_ @ T(u, 0, 0) @ R('z', e * 1.05)), (1, 1, 1)) for e in (-1, 1)]
        FL.append(mesh('flake%d' % k, *merge(L), mats=[mat('ice', C('F4F8FF'), rough=.35, sss=.2, spec=.6)], smooth=False))
    for o in FL: o.location = (0, 0, -30)
    for i in range(900):
        star = i % 5 == 0; o = inst(FL[3 + i // 5 % 2] if star else FL[i % 3], np.eye(4)); x, y, z0 = r3.uniform(-4.5, 4.3), r3.uniform(-1.9, 1.9), r3.uniform(0, 4.4); sz = r3.uniform(.013, .026) if star else r3.uniform(.005, .013); v = r3.uniform(1.0, 1.7); w = r3.uniform(0, 6.28, 3); a_ = r3.uniform(-2, 2, 2)
        def fall(t, x=x, y=y, z0=z0, sz=sz, v=v, w=w, a_=a_):
            q = t - HIT; gust = .9 * (1 - math.exp(-3 * q)) + .10 * (beat(t) // 1 + 1 - math.exp(-8 * (beat(t) % 1) * BP)); z = 4.4 - ((v * q * (.35 if BUR(t) else 1) + z0) % 4.4)
            if z > 4.4 - v * q * .1 and q < .2: return None
            return T((x + gust * .7 + 4.5) % 8.6 - 4.5, y + .08 * math.sin(2 * t + w[0]), z) @ R('z', w[1] + a_[0] * t) @ R('x', w[2] + a_[1] * t) @ R('y', math.pi / 2 * .7) @ S(sz)
        place(o, F, fall)
    for k in range(26):                                                            # thrown up from the ground where a kick lands
        o = inst(FL[k % 3], np.eye(4)); a = r3.uniform(0, 6.28); c0 = (V(1.85, .34, 0), V(1.75, -.44, 0), V(.55, .95, 0))[k % 3]; sp, up_ = r3.uniform(.15, .5), r3.uniform(.5, 1.1)
        def kick(t, a=a, c0=c0, sp=sp, up_=up_):
            q = (beat(t) % 1) * BP; z = up_ * q - 4.5 * q * q
            return None if not HIT + .4 < t < D1 or z < 0 else T(*(c0 + V(math.cos(a) * (.13 + sp * q), math.sin(a) * (.13 + sp * q), max(0, DEP(t)) + .03 + z))) @ R('x', 9 * q + a) @ S(.014)
        place(o, F, kick)

# ---------- the room behind, light, lens
mesh('wallb', *bx((-17, 0, 6), (.2, 22, 12)), mats=[mat('wallb', C('6F8B92') if N == 1 else C('3A332E') if not SNOW else C('26303E'), rough=.9)], smooth=False); mesh('shelf', *bx((-15, 0, 4.2), (1.2, 14, .12)), mats=[table], smooth=False)
for i in range(16): c = ('8A4A36', '4E6A72', 'B08A4A', '6A7A52', 'C9B79A')[i % 5]; h = rng.uniform(.8, 2.); mesh('jar', *bx((-15, -7 + i * .95, 4.3 + h / 2), (.35, rng.uniform(.2, .42), h / 2)), mats=[mat('jar%d' % i, C(c), rough=.5)], smooth=False)
for i in range(9): X, q = uv_sphere(.10, 14, 10); mesh('bok', X + [-13.5, -4.6 + i * 1.15, 2.6 + .5 * math.sin(i * 2.1)], q, mats=[mat('bok', C('FFFFFF'), emit=(5., 3., 16.)[N - 1], emitcol=C('FFB45A'))])
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*C(('B9C4D0', 'AAB4C4', '7F97C4')[N - 1]), 1); w.node_tree.nodes['Background'].inputs[1].default_value = (.28, .45, .34)[N - 1]; LS = []
if N == 1: LS = [lamp('SPOT', 'lampl', (-.85, .10, 3.10), (-.3, 0, 0), (1., .80, .50), 1100, .30, 2.5, .6)]; lamp('AREA', 'back', (-9, 0, 8.), (-15.5, 0, 4.5), (1., .80, .58), 900, 5.); lamp('AREA', 'window', (5.5, -4.6, 5.0), (.5, 0, .4), (.86, .92, 1.), 330, 3.2)
if N == 2: lamp('AREA', 'window', (4.2, -4.4, 5.2), (-.4, 0, 1.2), (1., .93, .84), 620, 2.4); lamp('AREA', 'rim', (-2.8, 4.2, 5.2), (-.6, 0, 1.6), (.55, .72, 1.), 420, 2.0); lamp('AREA', 'low', (4.6, 2.6, 1.4), (.8, 0, .5), (1., .80, .60), 170, 1.8)
if N == 3: lamp('AREA', 'moon', (-3.5, -4.8, 6.0), (-.6, 0, .6), (.62, .76, 1.), 720, 2.6); lamp('AREA', 'warm', (4.6, 3.0, 3.0), (.8, 0, .4), (1., .78, .55), 290, 2.0); LS = [lamp('SPOT', 'spk', (-2.0, 0, 5.2), (-5.0, 0, 1.6), (1., .62, .40), 900, .4, 1.2, .8)]
def cam(t):
    n = shot(t); x = t - CUT[n]; e, a, fov, fo, fs = [((6.3 - .16 * x, 0, 1.18), (0, .0, 1.30), 33, (2.0, 0, .4), .42), ((3.15 - .10 * x, .04, 1.20), (.65, 0, 1.12), 35, (.90, 0, 1.05), .60), ((5.3 - .10 * x, 0, .74), (2.0, 0, .74), 43, (2.12, 0, .42), .60), ((3.55 - .06 * x, .30, .52), (2.1, .45, .45), 34, (2.2, .45, .42), .75), ((3.5 - .10 * x, -.34, .50), (2.05, -.46, .46), 31, (2.15, -.46, .43), .75),
        ((4.25 - .10 * x, .20, .52), (-.35, -.02, 1.36), 53, (1.45, .1, .4), .50), ((6.4 - .10 * x, .10, 1.05), (0, .0, 1.62), 36, (1.8, 0, .6), .40), ((4.9 - .10 * x, -.06, .62), (0, -.05, .98), 41, (1.85, 0, .5), .55), ((3.2 - .08 * x, .60, .66), (.4, .95, .74), 36, (.62, .95, .5), .60), ((6.4 + .1 * x, .10, 1.05 + .16 * x), (0, .0, 1.62 - .05 * x), 36, (1.8, 0, .6), .40), ((5.0 - .12 * x, 0, .98), (1.6, 0, .98), 38, (1.95, 0, .55), .55)][n]
    return V(*e), V(*a), fov, 0., float(np.linalg.norm(V(*e) - V(*fo))), fs
co = camera(F, lambda t: cam(t)[:5], .4); linear(); E0 = [l.data.energy for l in LS]
def before(f):
    t = f / FPS; co.data.dof.aperture_fstop = cam(t)[5]
    for o, ok in VIS: o.hide_render = not ok(t)
    for l, e in zip(LS, E0): l.data.energy = e * ((1 + .55 * env('mayor', t) + .30 * sag(t) * (t > SAY[1]['at'])) if N == 1 else (.55 + .75 * env('low', t)) if t < D1 else .5)
    if N == 2: [setattr(p, 'co', (*q, 1)) for p, q in zip(spl.points, cablep(t))]; cu.update_tag()
co.data.dof.aperture_blades = 9; draw(F, A.out, 'harbour', still, before)
