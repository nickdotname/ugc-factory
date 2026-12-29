"""@what.if.town in soft clay (2026-12-29): "the sun isn't automatic." Somebody has to pull it up, and Blue is late (Subway Maintenance).
    python studio/town2/sun.py --frames 0,90 --scale 50 --spp 12 --out DIR        frames 0-24: one piece of film
Times, words and mouths: sun.json (sound.py writes it). The people, rooster and farmer are the kit of the hen and The Lesson (studio/lesson).
+x is towards us. The last frame runs into the first."""
import atexit, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'lesson'))
from cast import *
from farm import grass, puff
A = args(); J = json.load(open(os.path.join(HERE, 'sun.json'))); F, still = frames(A.frames); sc = begin(A.scale, A.spp, A.blur * .8); sc.cycles.adaptive_threshold = .05; rng = np.random.default_rng(4)
SAY = J['say']; D0, S0 = J['song_at'][0], J['song'][1]; END = J['frames'] / FPS; ST = lambda x: x - S0 + D0; DROP = J['drop']; HIT = ST(61.45); BP = 60 / 90.
CUT = [0, SAY[1]['at'] - .10, SAY[2]['at'] - .10, D0, ST(59.45), ST(60.88), ST(62.783), ST(64.117), J['song_at'][1], DROP + .30]; CF = [int(math.ceil(x * FPS - 1e-6)) for x in CUT]; CUTS.update(CF[1:])
def Q(t):
    """A moment just before a cut belongs to the new shot (nothing is blurred across it)."""
    f = t * FPS
    for c in CF[1:]:
        if c - .6 < f < c: return c / FPS
    return t
def shot(t): f = Q(t) * FPS + 1e-6; return max(i for i, c in enumerate(CF) if f >= c or i == 0)
def beat(t): return (t - HIT) / BP
def hop(t, h, d=0.): x = (beat(t) - d) % 1; return h * 4 * x * (1 - x)
def pulse(t, d=6.): return math.exp(-d * (beat(t) % 1) * BP) if t >= HIT else 0.
def env(who, t): q = J['mouth'][who]; i = int(round(t * 60)); return q[i] if 0 <= i < len(q) else 0.
def P_(m): return m.node_tree.nodes['Principled BSDF'].inputs
VIS = []                                                                       # (object, when it is there): switched before every frame, so nothing smears
def seen(o, F, fn, ok): place(o, F, fn); VIS.append((o, ok)); return o
HIDE = lambda O: O + V(0, 0, -60)
FONT = bpy.data.fonts.load(os.path.join(HERE, '..', '..', 'fonts', 'TitanOne-Regular.ttf')); FACEUS = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]])
def put(o, M): o.matrix_world = Matrix(M.tolist()); return o
def text(w, size, m, ext=.10, bev=.022, off=0.):
    c = bpy.data.curves.new(w, 'FONT'); c.body = w; c.font = FONT; c.size = size; c.extrude = size * ext; c.bevel_depth = size * bev; c.bevel_resolution = 2; c.offset = off; c.space_character = 1.07; c.align_x = 'CENTER'; c.align_y = 'BOTTOM_BASELINE'; c.materials.append(m); o = bpy.data.objects.new(w, c); bpy.context.collection.objects.link(o); return o
def stand(B, p, name):
    B.make(name, B.mats()); O = B.pose(p, B.P.copy()); B.ob.data.vertices.foreach_set('co', np.asarray(O, 'f4').ravel()); B.ob.data.update(); return B
def words(rows, x, y, z, size, face, edge, gap=.88, tilt=0.):
    fm = mat('wf', C(face), rough=.28, coat=.6, emit=.35); em = mat('we', C(edge), rough=.45, emit=.10)
    for i, w in enumerate(rows):
        for m, dx, off, ext in ((fm, .07, 0., .13), (em, -.03, .045, .11)): put(text(w, size, m, ext, .018, size * off * .75), T(x + dx, y, z - i * size * gap) @ R('x', tilt) @ FACEUS)

# ---------- the hill, and what lies below it
n = 170; X, Y = np.meshgrid(np.linspace(-26, 8, n), np.linspace(-15, 15, n), indexing='ij'); r = np.hypot(np.clip(-X - 1.9, 0, 99) * 1.0, np.clip(np.abs(Y) - 2.6, 0, 99) * .8); Z = -.55 * r ** 1.12 + .05 * np.sin(1.7 * X) * np.sin(1.3 * Y + 1); Z = np.maximum(Z, -5.2 + .3 * np.sin(X * .5) * np.sin(Y * .4))
path = np.exp(-((Y - (.55 + .42 * np.sin(X * .9 + .6))) / .33) ** 4) * (X > -6); g0, g1, cl = (np.array(C(h)) for h in ('6DB53A', '8FCB4C', 'E0A56C')); k = (.5 + .5 * np.sin(X * 1.1 + np.sin(Y * 1.7) * 1.3))[..., None]; col = (g0 * (1 - k) + g1 * k) * (1 - path[..., None]) + cl * path[..., None]
mesh('ground', np.stack([X, Y, Z], -1).reshape(-1, 3), [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(n - 1) for j in range(n - 1)], col.reshape(-1, 3), [mat('ground', rough=.95, bump=.5, bscale=26, noise=.10, nscale=4)])
gm = mat('grass', rough=.6, spec=.3); G = [mesh('g%d' % i, *grass(rng), [gm]) for i in range(5)]
for o in G: o.location = (0, 0, -30)
hz = lambda x, y: float(-.55 * math.hypot(max(0, -x - 1.9), max(0, abs(y) - 2.6) * .8) ** 1.12 + .05 * math.sin(1.7 * x) * math.sin(1.3 * y + 1))
for _ in range(1500):
    x, y = rng.uniform(-3.6, 4.6), rng.uniform(-3.2, 3.2)
    if abs(y - (.55 + .42 * math.sin(x * .9 + .6))) > .36: inst(G[rng.integers(0, 5)], T(x, y, hz(x, y) - .01) @ R('z', rng.uniform(0, 6.28)) @ S(rng.uniform(.5, 1.0)))
fl = [mesh('fl%d' % i, *merge([(uv_sphere(.026, 12, 8)[0] * [1, 1, .7] + [0, 0, .17], uv_sphere(.026, 12, 8)[1], C('FFD23B')), (lathe([(.006, 0), (.006, .17)], 6)[0], lathe([(.006, 0), (.006, .17)], 6)[1], C('4C8A2B'))] + [(uv_sphere(1, 10, 7)[0] * [.030, .024, .011] + [.045 * math.cos(a), .045 * math.sin(a), .17], uv_sphere(1, 10, 7)[1], C(h)) for a in np.arange(7) * 6.283 / 7]), [mat('petal', rough=.6)]) for i, h in enumerate(('FFFFFF', 'FF8FB4', 'B79BFF'))]
for o in fl: o.location = (0, 0, -30)
for _ in range(120):
    x, y = rng.uniform(-3., 4.2), rng.uniform(-2.8, 2.8)
    if abs(y - (.55 + .42 * math.sin(x * .9 + .6))) > .42: inst(fl[rng.integers(0, 3)], T(x, y, hz(x, y)) @ R('x', rng.uniform(-.2, .2)) @ R('y', rng.uniform(-.1, .4)) @ S(rng.uniform(.8, 1.5)))
for i, (x, y, rx, rz, h) in enumerate([(-24, -8, 8, 4.4, '5FA84B'), (-27, 5, 10, 5.4, '4E9A52'), (-20, 11, 7, 3.6, '78BD4C'), (-19, -14, 7, 3.8, '78BD4C')]): X_, q = uv_sphere(1, 48, 28); mesh('hill', X_[:, [1, 0, 2]] * [rx, rx, rz] + [x, y, -5.2], q, mats=[mat('hill%d' % i, C(h), rough=.9, noise=.12, nscale=1.2)])
win = mat('win', C('4A5C8A'), rough=.2, coat=.8, emit=3.2, emitcol=C('FFC25A')); hm = mat('house', rough=.75, bump=.15, bscale=30)
for i in range(46):                                                              # the town, down in the valley
    x, y = rng.uniform(-19, -8.5), rng.uniform(-8, 8); s = rng.uniform(.45, .8); z = -5.15; c = ('F7E3C2', 'F3A9A0', 'BFE0D8', 'FFD48A', 'C9B7E8')[i % 5]; ro = ('B5532A', '51699C', 'A6506A')[i % 3]; M = T(x, y, z) @ R('z', rng.uniform(-.4, .4)) @ S(s)
    a = np.array([(-.75, -.62, 1.4), (.75, -.62, 1.4), (.75, .62, 1.4), (-.75, .62, 1.4), (-.75, 0, 2.15), (.75, 0, 2.15)]); L = [cuboid((0, 0, .7), (.62, .52, .7), C(c), bev=.05), (a, [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)], C(ro))]
    put(mesh('h', *merge(L), [hm], smooth=False), M); put(mesh('w', *merge([cuboid((.63, yy, zz), (.02, .11, .14), C('4A5C8A')) for yy in (-.24, .24) for zz in (.5, 1.02)]), [win], smooth=False), M)

for i, (x, y, z, s, a) in enumerate([(-8.4, -3.3, -1.9, 1.05, .25), (-9.6, -2.0, -2.0, .95, -.1), (-9.2, 3.2, -1.9, 1.05, -.2), (-10.6, 1.9, -1.8, 1.0, .1), (-8.0, 4.6, -1.9, 1.0, -.3), (-10.8, -4.3, -1.6, 1.2, .2), (-11.6, 4.0, -1.4, 1.2, -.1), (-12.2, -2.6, -1.3, 1.2, 0.)]):   # and the ones whose roofs look over the edge
    c = ('F7E3C2', 'F3A9A0', 'BFE0D8', 'FFD48A', 'C9B7E8')[i % 5]; ro = ('B5532A', '51699C', 'A6506A')[i % 3]; M = T(x, y, z) @ R('z', a) @ S(s)
    q = np.array([(-.75, -.72, 2.1), (.75, -.72, 2.1), (.75, .72, 2.1), (-.75, .72, 2.1), (-.75, 0, 3.0), (.75, 0, 3.0)]); L = [cuboid((0, 0, 1.0), (.62, .60, 1.1), C(c), bev=.05), (q, [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)], C(ro)), cuboid((-.2, .38, 2.75), (.11, .11, .34), C('A8623E'), bev=.02)]
    put(mesh('H', *merge(L), [hm], smooth=False), M); put(mesh('W', *merge([cuboid((.63, yy, zz), (.02, .13, .17), C('4A5C8A')) for yy in (-.28, .28) for zz in (.9, 1.6)]), [win], smooth=False), M)


# ---------- the sun: a clay ball with a face, and the frame that hoists it
SX, SR, PZ, LOW, UP = -4.7, 1.30, 5.55, .52, 3.55
UPK = lambda t: 0. if t < HIT - .03 else back((t - HIT + .03) / .50, 1.6) if t < DROP + .06 else 1 - ss(0, 1, ((t - DROP - .06) / .40)) ** 1.6      # 0 asleep behind the hill, 1 up
LIGHT = lambda t: ss(HIT - .02, HIT + .20, t) * (1 - ss(DROP + .08, DROP + .44, t))
THUD = DROP + .46
def sunz(t): return mix((LOW, LOW, LOW, .40, .40, .40)[min(shot(t), 5)] if t < HIT else LOW, UP, UPK(t)) + (.13 * pulse(t, 5) - .05 if HIT + .5 < t < CUT[8] else 0) + .10 * ring(t - THUD, 4, 7) + .012 * math.sin(2.1 * t) * (t < HIT)
def sunm(t): u = LIGHT(t); q = -.10 * bump(t, THUD - .04, THUD + .03, THUD + .05, THUD + .3); return T(SX, 0, sunz(t)) @ R('x', .10 * (1 - u) + .07 * math.sin(math.pi * beat(t)) * u * (t < CUT[8])) @ S(1, 1 - q * .6, 1 + q)
rays = [(cap((-.12, math.cos(a) * SR * .95, math.sin(a) * SR * .95), (-.12, math.cos(a) * SR * (1.34 if i % 2 else 1.24), math.sin(a) * SR * (1.34 if i % 2 else 1.24)), .17, .055), C('FF9A1A'), .05) for i, a in enumerate(np.arange(16) * 6.283 / 16)]
v, f, c = sculpt([(ell((0, 0, 0), (SR * .92, SR, SR)), C('FFC52A'), 0)] + rays + [(ell((SR * .93, 0, -.10), (.13, .14, .12)), C('FFB01E'), .05)], (-1.6, -2.1, -2.1), (1.6, 2.1, 2.1), .034)
for s in (-1, 1): k = np.exp(-((v[:, 1:2] - s * .66) / .20) ** 2 - ((v[:, 2:3] + .22) / .16) ** 2) * (v[:, :1] > .4); c = c * (1 - .65 * k) + np.array(C('FF6A4A')) * .65 * k
sclay = mat('sunclay', rough=.6, bump=.5, bscale=9, sss=.1, emit=.5); place(mesh('sun', v, f, c, [sclay]), F, sunm)
em = mat('suneye', rough=.06, coat=1.); lm = mat('sunlid', C('F7A21C'), rough=.6, bump=.3, bscale=20); OPEN = lambda t: ss(HIT + .05, HIT + .25, t) * (1 - ss(DROP + .10, DROP + .36, t)) * (1 - .9 * bump(t, HIT + 1.9, HIT + 1.95, HIT + 1.98, HIT + 2.05))
for s in (-1, 1):
    E = T(SR * .80, s * .40, .20) @ R('z', s * .30) @ S(.20, .23, .27); v, f, c = eyeball(a=.62, b=.62); place(mesh('se', v, f, c, [em]), F, lambda t, E=E, s=s: sunm(t) @ E @ R('z', -s * .30 - .25 * math.cos(math.pi * beat(t) / 2)) @ R('y', .30)); v, f = lidshell(1.09)
    place(mesh('sl', v, f, mats=[lm]), F, lambda t, E=E: sunm(t) @ E @ R('y', mix(.52, -.95, OPEN(t)))); seen(mesh('sl2', v * [1, 1, -1], [q[::-1] for q in f], mats=[lm]), F, lambda t, E=E: sunm(t) @ E @ R('y', mix(.46, 1.75, OPEN(t))), lambda t: OPEN(t) < .95)
    seen(mesh('lash', *sculpt([(chain([(0, y_, -.10 + .9 * y_ * y_) for y_ in np.linspace(-.22, .22, 7)], [.022] * 7), C('8A3A10'), 0)], (-.1, -.3, -.2), (.1, .3, .1), .013), [lm]), F, lambda t, s=s: sunm(t) @ T(SR * .80 + .215, s * .46, .17) @ R('z', s * .42), lambda t: OPEN(t) < .10)
    b = sculpt([(cap((0, -.17, 0), (0, .17, 0), .045, .035), C('E07F12'), 0)], (-.1, -.3, -.1), (.1, .3, .1), .018); place(mesh('sb', *b, [lm]), F, lambda t, s=s: sunm(t) @ T(SR * .92, s * .42, .52 + (.06 + .07 * pulse(t)) * LIGHT(t)) @ R('z', s * .4) @ R('x', s * mix(-.15, .10, LIGHT(t))))
mo = [(ell((0, 0, 0), (.16, .42, .25)), C('6A1420'), 0), (box((0, 0, .24), (.4, .6, .16), .04), C('6A1420'), None), (ell((.06, 0, -.13), (.12, .22, .10)), C('FF6F7E'), .01)]
seen(mesh('smile', *sculpt(mo, (-.3, -.6, -.4), (.3, .6, .3), .02), [em]), F, lambda t: sunm(t) @ T(SR * .84, 0, -.36) @ S(1, .92 + .10 * env('sing', t), .72 + .55 * env('sing', t)), lambda t: LIGHT(t) > .3)
seen(mesh('snore', *sculpt([(ell((0, 0, 0), (.08, .10, .08)), C('6A1420'), 0)], (-.2, -.2, -.2), (.2, .2, .2), .015), [em]), F, lambda t: sunm(t) @ T(SR * .90, .04, -.42) @ S(1, 1 + .25 * math.sin(2.1 * t), 1 + .35 * math.sin(2.1 * t)), lambda t: LIGHT(t) <= .3)
wd = mat('beam', rough=.7, bump=.4, bscale=14, noise=.12, nscale=5); W1, W2 = C('B4703A'), C('8E5429'); PZ = 5.55
L = [cuboid((SX + .1, y, PZ / 2 - .6), (.13, .13, PZ / 2 + .7), W1, bev=.04) for y in (-1.98, 1.98)] + [cuboid((SX + .1, 0, PZ), (.15, 2.25, .14), W1, bev=.04)] + [cuboid((SX + .1, s * 1.55, PZ - .48), (.09, .07, .62), W2, R('x', -s * .75), bev=.02) for s in (-1, 1)]
mesh('gantry', *merge(L), [wd], smooth=False); X_, q = lathe([(0, -.07), (.30, -.08), (.33, -.05), (.25, 0), (.33, .05), (.30, .08), (0, .07)], 36); put(mesh('pulley', X_, q, C('D9201F'), [mat('pul', rough=.3, coat=.7)]), T(SX + .42, 1.30, PZ - .05) @ R('x', math.pi / 2))


# ---------- who is there
class Rooster(Hen):
    def make(s, name, mats):                                                       # the hen's rig in a rooster's colours
        i = 0; tags = {t: s.tag[t] for t in ('skin', 'down', 'wing', 'wing2', 'tail') if t in s.tag}; pal = dict(skin='C8532A', down='D9682E', wing='7A2A1E', wing2='7A2A1E', tail='1E5E58')
        for v, c in zip(s.v, s.c):
            for t, sp in tags.items():
                for a, b in sp:
                    if i <= a < i + len(v): z = np.clip((v[a - i:b - i, 2:3] - .62) / .5, 0, 1) if t in ('skin', 'down') else 0.; c[a - i:b - i] = (np.array(C(pal[t])) * (1 - z) + np.array(C('F2B23A')) * z) * (.75 + .3 * c[a - i:b - i].mean(1, keepdims=True))
            i += len(v)
        return super().make(name, mats)
ROO = Rooster(); ROO.mats = lambda: [mat('down', rough=.75, sheen=.35), mat('horn', rough=.5), mat('bill', rough=.28, coat=.4), mat('reye', rough=.08, coat=1., spec=.6)]
def feet(x, y, w=.09, yaw=0.): c, s = math.cos(yaw), math.sin(yaw); return [V(x + .03 * c - k * w * s, y + .03 * s + k * w * c, .05) for k in (-1, 1)]
def body(x, y, yaw, h=.40): return T(x, y, h) @ R('z', yaw)
def cake():
    X_, q = lathe([(0, .0), (.10, .0), (.17, .03), (.18, .04), (.10, .018), (0, .015)], 40); L = [(X_, q, C('FFFFFF'))]; t = np.array([(-.10, -.062), (-.10, .062), (.11, 0)])
    for z0, z1, h in ((.02, .06, 'F6C77A'), (.06, .078, 'FF7FA6'), (.078, .118, 'F6C77A'), (.118, .15, 'FFF3F6')): L.append((np.array([(*p, z) for z in (z0, z1) for p in t]), [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], C(h)))
    X_, q = uv_sphere(.030, 16, 12); L.append((X_ + [-.04, 0, .175], q, C('E0161B'))); return mesh('cake', *merge(L), [mat('cake', rough=.45, coat=.3)], smooth=False)
def talk(p, who, t, k=1.5): e = env(who, t); w, o = p['mouth']; p['mouth'] = (w - .15 * e, o + k * e); p['hp'] = p.get('hp', 0) - .05 * e; return p
RED, BLU, ROO, FA = Brother('santa'), Brother('elf'), Rooster(), Farmer(); ROO.mats = lambda: [mat('down', rough=.75, sheen=.35), mat('horn', rough=.5), mat('bill', rough=.28, coat=.4), mat('reye', rough=.08, coat=1., spec=.6)]
CATCH, TOSS, LAND = ST(60.05), HIT - .02, ST(62.783)
def red_p(t):
    n = shot(t); b = beat(t)
    if n in (0, 1, 2, 8, 9):                                                      # he has the clock, and he has had it for a while
        x, y = .55, -.50; e = env('red', t); look = bump(t, SAY[1]['at'], SAY[1]['at'] + .2, 99, 100) if n < 3 else 0; tap = .05 * bump(t, .55, .72, 1.1, 1.3) + .02 * e
        if n == 8: gz, hy = (.55, .50) if t < SAY[4]['at'] + .55 else (.10, .12); hy = float(keys(t, [(CUT[8], .55), (SAY[4]['at'] - .1, .50), (SAY[4]['at'] + .5, .12), (SAY[5]['at'] - .05, .10), (SAY[5]['at'] + .25, .5)])); gz = hy * .8
        else: gz, hy = .10, .06
        L = .46 if n != 2 else .50; p = dict(root=body(x, y, .02 + (.15 if n == 8 else 0)), lids=(L, L) if n != 8 else (.42, .42), brow=(-.1 + .3 * e, .30), mouth=(.9, .06), gaze=(gz, -.05), hp=.02, hy=hy, bend=(-.12 + .02 * math.sin(2 * t), -.16), hands=[V(.80, -.72, .56 + tap), V(.86, -.42, .60 + tap)], feet=feet(x, y)); q = .02 * math.sin(1.7 * t) + .06 * ring(t - THUD, 5, 6); p['sq'] = q; return talk(p, 'red', t)
    if n == 3:
        w = math.sin(2 * math.pi * b); up = .5 + .5 * math.sin(math.pi * b); s = ST(58.9); q = ss(s, s + .3, t); return dict(root=body(-.55, -.62, .32), lids=(.10, .10), brow=(.4, .35), mouth=(.8, mix(.75, .10, q)), gaze=(.45, 0), hy=.35 + .05 * w, hp=-.04 * up, bend=(-.10, -.20 + .04 * w), sq=.02 * w, hands=[V(-.34, -.86, .52 + .10 * up), V(-.30, -.30 + .05 * w, mix(.98, .72, q))], feet=feet(-.55, -.62, .10, .3))
    if n == 4:
        k = ss(CATCH - .30, CATCH - .02, t); d = .05 * ring(t - CATCH, 3.5, 7); hs = [mix(V(.02, -.90, .50), V(.42, -.76, .60 - d), k), mix(V(.02, -.34, .52), V(.44, -.46, .62 - d), k)]; return dict(root=body(.12, -.62, .06), lids=(.05, .05), brow=(.9, .05), mouth=(.8, .5 - .3 * k), gaze=(mix(.5, .05, ss(CATCH, CATCH + .2, t)) + .5 * ss(CATCH + .4, CATCH + .5, t), mix(0, .35, bump(t, CATCH - .1, CATCH + .1, CATCH + .35, CATCH + .5))), hy=mix(.35, .02, k) + .35 * ss(CATCH + .4, CATCH + .6, t), hp=.10 * k, bend=(-.10, -.20), sq=d, hands=hs, feet=feet(.12, -.62))
    d = .0; go = t >= HIT - .02; J_ = hop(t, .34) if go else 0.; sw = math.sin(math.pi * b) if go else 0; a = ss(HIT - .06, HIT + .10, t); q = .10 * pulse(t, 9) if go else .07 * ss(HIT - .30, HIT - .06, t)
    y0 = [V(.42, -.76, .62), V(.44, -.46, .64)]; y1 = [V(.80, -.98 + .06 * sw, 1.30 + J_), V(.86, -.26 + .06 * sw, 1.32 + J_)]; X = mix(.35, .75, a)
    if n == 5: y0 = [h + V(.23, 0, 0) for h in y0]
    return dict(root=body(X, -.62, .10 + .12 * sw, .43 + J_), lids=(.0, .0), brow=(1., -.2), mouth=(1.45 - .2 * env('sing', t), .25 + 1.0 * a + .7 * env('sing', t) * a), gaze=(.05, -.1), hp=-.20 * a, hr=-.10 * sw, bend=(-.05 - .10 * J_, -.30 + .12 * sw), sq=q, lean=(0, .05 * sw), hands=[mix(u, w, a) for u, w in zip(y0, y1)], feet=[V(X - .05, -.82, .04 + J_), V(X + .15 * a, -.42, .04 + J_ * 1.25)])
def ropehand(t):
    """Where Blue holds it: he jumps for it, hangs from it, comes down as the sun goes up."""
    if shot(t) == 8: return V(.66, .34 + .012 * math.sin(23 * t), 1.52 + .012 * math.sin(31 * t))
    return V(.66, .56 + .05 * math.sin(math.pi * beat(t)), float(keys(t, [(HIT - .30, 1.02), (HIT - .08, 1.98, 'o'), (HIT + .30, 1.50, 's')])) + (.10 * hop(t, 1.) if t > HIT + .3 else 0))
def blue_p(t):
    n = shot(t); b = beat(t)
    if n == 3:                                                                   # he strolls in with cake
        k = np.clip((t - D0 + .10) / 1.15, 0, 1); a = 1 - ss(.80, 1., k); pos = mix(V(1.35, 1.42, 0), V(1.05, .30, 0), k if k < .8 else .8 + .2 * (1 - (1 - (k - .8) / .2) ** 2)); v = mix(V(1.35, 1.42, 0), V(1.05, .30, 0), 1.) - V(1.35, 1.42, 0); dr = v / np.linalg.norm(v); yaw = mix(-.10, -.95, a); ph = 2 * math.pi * (t - D0) / .60
        bite = bump(t, ST(58.15), ST(58.42), ST(58.62), ST(58.85)); show = ss(ST(58.9), ST(59.15), t); fe = []
        for i, y in enumerate((-1, 1)): c_, s_ = math.cos(ph + math.pi * i), math.sin(ph + math.pi * i); rest = V(1.24, .20, .05) if i == 0 else V(.84, .42, .09); side = V(-dr[1], dr[0], 0) * .09 * y; fe.append(mix(rest, pos + dr * .15 * c_ + side * -1 + V(0, 0, .05 + .07 * max(0, -s_)), a))
        r = body(pos[0], pos[1], yaw, .43 + .02 * abs(math.sin(ph)) * a); M = r[:3, :3] @ body(0, 0, -.10, 0)[:3, :3].T; g = lambda h: pos + M @ (h - V(1.05, .30, 0)); m = V(1.27, .335, .905); hr_ = g(V(1.24, .55, .66)); w = math.sin(math.pi * b)
        return dict(root=r, lids=(.50, .50), brow=(.9, -.10), mouth=(1.45 - .3 * bite, .35 + 1.1 * env('sing', t) * (1 - bite) + .7 * bite), gaze=(-.10, -.05), hp=-.10 + .03 * w, hy=-.05 + .06 * w, hr=.07 * w, lean=(-.03, .03 * w), bend=(-.18, .20 + .05 * w), hands=[g(V(1.36, .08, .72 + .02 * w + .08 * show)), mix(hr_, m + V(.10, .09, -.14), bite)], feet=fe)
    if n == 4:                                                                   # "I'm the main show": here, hold this
        k = ss(CATCH - .42, CATCH, t); ho = V(.66, .58, 1.02); g_ = ss(ST(60.30), ST(60.55), t); b2 = ss(ST(60.55), ST(60.80), t); L = mix(mix(V(.92, .06, .76), V(.56, -.40, .66), k), ho + V(.10, -.02, -.20), b2); return dict(root=body(.52, .24, mix(-.10, .10, g_) - .35 * k * (1 - g_)), lids=(.48, .48), brow=(.8, -.08), mouth=(1.4, .30 + 1.2 * env('sing', t)), gaze=(-.10 - .4 * bump(t, CATCH - .3, CATCH - .2, CATCH, CATCH + .1), -.05), hp=-.08, hy=-.45 * k * (1 - g_) + .0, hr=.05, lean=(0, -.06 * k * (1 - g_)), bend=(-.18, .20), hands=[L, mix(V(.74, .56, .62), ho, g_)], feet=[V(.60, .14, .05), V(.50, .40, .05)])
    h = ropehand(t)
    if n in (5, 6, 7):
        J_ = h[2] - 1.08; J_ = J_ if t > HIT - .22 else 0.; air = ss(HIT - .25, HIT - .10, t); cr = .16 * bump(t, HIT - .55, HIT - .30, HIT - .27, HIT - .18); w = math.sin(math.pi * b) if t > HIT else 0; z = max(.43, .43 + J_) - cr * .7; root = V(.55, .30 + .10 * w * air, z)
        return dict(root=body(root[0], root[1], -.05 + .10 * w, z), lids=(.05, .05) if air > .5 else (.35, .35), brow=(.9, -.15), mouth=(1.45, .35 + .85 * air + .8 * env('sing', t)), gaze=(-.05, -.1), hp=-.15 * air, hr=.12 * w, sq=cr, bend=(-.10, -.25 * air + .12 * w + .2 * (1 - air)), hands=[mix(h + V(.12, -.03, -.24), root + V(.10, -.46, .60 + .10 * abs(w)), ss(HIT + .02, HIT + .20, t)), h], feet=[mix(V(.62, .16, .05), root + V(-.13, -.28 - .06 * w, -.42), air), mix(V(.50, .42, .05), root + V(.15, .22 - .06 * w, -.30 + .08 * abs(w)), air)])
    if n == 8:                                                                   # still holding it
        x = t - DROP; fall = 0 if x < .05 else min(.32, 5 * (x - .05) ** 2 * 1.4); kick = math.sin(9 * t); z = .43 + .32 - fall + .012 * math.sin(31 * t); op = ss(-.02, .06, x); up = [h + V(.14, -.10, -.42), h]; hs = [mix(u, V(.72, .08 + .5 * i, 1.24 - fall), op) for i, u in enumerate(up)]; look = bump(t, SAY[5]['at'] - .30, SAY[5]['at'] - .1, SAY[5]['at'] + .0, SAY[5]['at'] + .15); down = bump(t, SAY[3]['at'] - .1, SAY[3]['at'] + .1, SAY[5]['at'] - .3, SAY[5]['at'] - .1)
        p = dict(root=body(.55, .26, -.10, z), lids=(.22, .22), brow=(.7, .25), mouth=(.85, .20), gaze=(-.45 * down, .1 - .5 * look), hy=-.42 * down, hp=-.05 - .22 * look, hr=.03 * kick, bend=(-.10, .22), hands=hs, feet=[V(.50, .16 + .02 * kick, z - .36 + .05 * kick), V(.66, .38, z - .37 - .05 * kick)]); return talk(p, 'blue', t)
    return None
def roo_p(t):
    n = shot(t); w = math.sin(1.9 * t); ft = [ROO.FOOT * V(1, s, 1) for s in (-1, 1)]; b = beat(t)
    if n in (0, 1, 2, 8, 9): return dict(root=T(.05, .72, .0) @ R('z', -.28) @ S(1.02) if n != 8 else T(-1.0, 1.1, 0) @ R('z', -.3), lids=(.52, .52) if n != 8 else (.3, .3), brow=(.1, .45), hp=.12 + .02 * w, hy=.10, bob=.008 * w, gape=.02, beak=1.1, feet=ft, gaze=(.05, .1), sq=.05 * ring(t - THUD, 5, 6), comby=.3 * ring(t - THUD, 5, 4))
    if n in (3, 4): return dict(root=T(-1.15, .98, .0) @ R('z', -.35) @ S(1.0), lids=(.30, .30), brow=(.3, .5), hp=.02 * w, hy=-.05, gape=.35 * (1 - ss(ST(58.3), ST(58.6), t)) + .03, beak=1.1, feet=ft, gaze=(-.2, .1), combsway=.3 * w)
    a = ss(HIT - .03, HIT + .12, t); J_ = hop(t, .22) * a; crow = a * (.55 + .45 * max(bump(t, HIT, HIT + .1, HIT + .7, HIT + .9), env('sing', t))); s = math.sin(math.pi * b); return dict(root=T(-.75, 1.02, J_) @ R('z', -.35 + .1 * s * a) @ S(1.12), lids=[mix(.4, 0, a)] * 2, brow=(.9 * a, -.2 * a), hp=-.65 * a, hy=.15 * s * a, gape=1.1 * crow, beak=1.25, flap=(.45 + .5 * math.sin(2 * math.pi * b * 2)) * a, wing=1.0 * a + .05, feet=ft, sq=.08 * pulse(t, 9) * a, comby=.6 * s * a)
def farm_p(t):
    n = shot(t); w = math.sin(1.5 * t); e = env('farmer', t)
    if n in (3, 4, 8): return None
    if n in (0, 1, 2, 9): g = n == 1; return dict(root=T(-1.25, -1.02, .0) @ R('z', .16 + .1 * g) @ S(.98), hands=[(.36, -.16, .92 + .01 * w), (.36, .14, .96 + .01 * w)], lids=(.85, .85) if not g else (mix(.85, .35, ss(CUT[1], CUT[1] + .15, t)),) * 2, hp=.25 - .22 * g - .06 * e, hy=.25 * g, brow=(.2 * e + .5 * g,) * 2, mous=.10 * e, head=(0, 0, .035 * e), gaze=(.3 * g, 0), sq=.05 * ring(t - THUD, 5, 6), sway=.01 * w)
    a = ss(HIT - .03, HIT + .12, t); J_ = hop(t, .20, .0) * a; s = math.sin(math.pi * beat(t)) * a; k = LANDK(t); return dict(root=T(*((-1.15, -1.02) if n == 5 else (-1.25, -.12)), J_) @ R('z', .16 - .1 * s) @ S(.98), hands=[mix(V(.36, -.16, .92), V(.10, -.52 + .08 * s, 1.62), a), mix(V(.36, .14, .96), V(.10, .52 + .08 * s, 1.66), a)], lids=[mix(.8, .1, a)] * 2, hp=.25 - .5 * a, brow=(.6, .6), sway=.06 * s, sq=.07 * pulse(t, 9) * a + .08 * k, hat=T(0, 0, .04 * J_) @ R('x', .06 * s), mous=.06 * s)
LANDK = lambda t: ring(t - LAND, 4, 7)
FC = [x for x in F]
for B, fn, nm in ((RED, red_p, 'red'), (BLU, blue_p, 'blue'), (ROO, roo_p, 'rooster'), (FA, farm_p, 'farmer')):
    B.make(nm, B.mats())
    def pose(t, P, B=B, fn=fn): p = fn(Q(t)); return HIDE(P) if p is None else B.pose(p, P)
    B.cache(pose, FC, 4)                                                         # quarter frames: the last picture before a cut stays in its own shot
    atexit.register(lambda f=B.file: os.path.exists(f) and os.remove(f))         # hundreds of MB each

# ---------- what they hold: the clock, the cake (Blue's, then Red's, then the farmer's), the fork
X_, q = lathe([(0, -.05), (.12, -.05), (.135, -.03), (.135, .03), (.12, .05), (.105, .038), (0, .038)], 40); cm_ = [(X_, q, np.where((np.hypot(X_[:, 0], X_[:, 1]) < .108)[:, None] & (X_[:, 2:3] > 0), C('FFF8EA'), C('2C9FD0')))] + [(uv_sphere(.048, 16, 12)[0] * [1, 1, .8] + [.09 * s, .125, 0], uv_sphere(.048, 16, 12)[1], C('FFD23B')) for s in (-1, 1)] + [cuboid((.0, .034, .046), (.008, .036, .004), C('241A1C')), cuboid((-.022, -.012, .046), (.032, .008, .004), C('D9201F'), R('z', .5))]
clk = mesh('clock', *merge(cm_), [mat('clockm', rough=.25, coat=.8)])
def clockm(t):
    p = red_p(Q(t)) if shot(t) in (0, 1, 2, 8, 9) else None
    if p is None: return None
    h = (p['hands'][0] + p['hands'][1]) / 2; return T(h + V(.10, 0, .04)) @ R('z', .05) @ R('y', -.15) @ R('x', .015 * math.sin(40 * t) * (t > END - .30) ) @ FACEUS @ S(1.12)
place(clk, F, clockm); cak = cake(); farmhat = {}
def cakem(t):
    t = Q(t); n = shot(t)
    if n == 3: p = blue_p(t); return T(p['hands'][0] + V(.06, -.02, .045)) @ R('z', 2.2) @ S(1.25)
    if n == 4:
        a = T(blue_p(t)['hands'][0] + V(.06, -.02, .045)); r = red_p(t)['hands']; b = T((r[0] + r[1]) / 2 + V(.07, 0, .045)); return (a if t < CATCH else b) @ R('z', 2.2) @ S(1.25)
    if n in (5, 6, 7):
        if t < TOSS: r = red_p(t)['hands']; return T((r[0] + r[1]) / 2 + V(.07, 0, .045)) @ R('z', 2.2) @ S(1.25)
        FA.pose(farm_p(max(t, LAND)), FA.P.copy()); top = ap(FA.H, V(-.01, 0, 1.455 + .20)[None])[0]
        if t >= LAND: return T(top + V(.04, 0, .0)) @ R('z', 2.2) @ S(2.3, 2.3, 2.3 * (1 - .5 * LANDK(t)))
        x = (t - TOSS) / (LAND - TOSS); p = mix(V(.75, -.62, .70), top, x) + V(0, -3.6 * x * (1 - x), 4 * 2.9 * x * (1 - x)); return T(p) @ R('z', 2.2 + 9 * x) @ R('y', .5 * math.sin(6.28 * x)) @ S(1.25 + .25 * x)
    return None
place(cak, F, cakem); L = [cuboid((0, 0, .07), (.008, .010, .07), C('D9DCE4')), cuboid((0, 0, .15), (.006, .022, .018), C('D9DCE4'))] + [cuboid((0, y, .185), (.005, .004, .022), C('D9DCE4')) for y in (-.016, 0, .016)]; frk = mesh('fork', *merge(L), [mat('fork', rough=.2, metal=1.)], smooth=False)
def forkm(t):
    if shot(t) != 3: return None
    p = blue_p(Q(t)); h = p['hands'][1]; k = bump(t, ST(58.15), ST(58.42), ST(58.62), ST(58.85)); return T(h + V(.05, .02, -.02)) @ R('x', mix(-.35, .75, k)) @ R('y', -.5 * k) @ S(1.05)
place(frk, F, forkm)

# ---------- the rope: a curve whose points are set for every frame
cu = bpy.data.curves.new('rope', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .028; sp_ = cu.splines.new('NURBS'); sp_.points.add(12); sp_.use_endpoint_u = True; sp_.order_u = 3; cu.materials.append(mat('rope', C('F0D7A0'), rough=.8, bump=.8, bscale=70)); ro = bpy.data.objects.new('rope', cu); bpy.context.collection.objects.link(ro)
def ropes(t):
    t = Q(t); n = shot(t); top = V(SX + .1, 0, sunz(t) + SR + .05); pw = V(SX + .42, 1.30, PZ + .10); L = [top, V(SX + .12, 0, max((top[2] + PZ) / 2, top[2])), V(SX + .30, 0, PZ + .12), V(SX + .40, .5, PZ + .18), pw + [0, 0, .20], pw + [.2, .06, 0]]
    if n in (0, 1, 2, 3, 9):
        w = .25 * ring(t - THUD, 3, 4) + (1.2 * (1 - ss(THUD - .2, THUD + .15, t)) if n == 9 and t < THUD + .2 else 0); return L + [V(*q) for q in ((-3.2, 1.25 + w, 4.0), (-1.7, 1.05 + w, 1.6), (-.7, .75, .35), (-.2, .42, .03), (.35, .25, .025), (.65, .10, .03), (1.1, .05, .03))]
    h = V(.66, .60, 1.02) if n == 4 else ropehand(t); x = max(0., t - DROP); w = 0 if n != 8 else ss(0, .2, x)
    a = [mix(V(-2.6, 1.02, 3.9), V(-2.6, 1.3, 4.4), w), h + V(-.12, .06, .55), h + V(0, 0, .12), h + V(0, .0, -.12), h + V(.01, .03, -.55), V(.8, .72, .03), V(1.1, .85, .02)]
    if w: a = [a[0]] + [q + V(-.6, .4, 2.2) * w * (1 - .12 * i) for i, q in enumerate(a[1:])]
    return L + a

# ---------- the sung words, solid
def word(w, x, y, z, size, face, edge, t0, t1):
    for m, dx, off, ext in ((face, .07, 0., .13), (edge, -.03, .045, .11)): o = text(w, size, m, ext, .018, size * off * .75); seen(o, F, lambda t, dx=dx: T(x + dx, y, z + size * .3) @ S(max(1e-3, back((Q(t) - t0 + .03) / .16, 2.2) * (1 + .05 * pulse(t)))) @ T(0, 0, -size * .3) @ FACEUS, lambda t: t0 - .02 <= Q(t) < t1 - 1e-3)
def pair(a, b): return mat('wf' + a, C(a), rough=.28, coat=.6, emit=.35), mat('we' + b, C(b), rough=.45, emit=.10)
W1, W2 = pair('FFD23B', '7A2A0E'), pair('FFD93B', 'C0301A')
for w, x, y, z, s, m, a, b in [("GOT A FULL", -.55, .06, 2.40, .325, W1, 57.03, 57.95), ("PLATTER", -.55, .06, 2.40 - .30, .36, W1, 57.52, 57.95), ("I'M EATING", -.55, .06, 2.40, .325, W1, 58.10, 59.45), ("FROM THE", -.55, .06, 2.114, .325, W1, 58.47, 59.45), ("BEST PLATE", -.55, .06, 1.828, .325, W1, 58.79, 59.45), ("I'M THE", -.55, -.09, 2.385, .285, W1, 59.56, 60.88), ("MAIN SHOW", -.55, -.09, 2.10, .285, W1, 59.86, 60.88),
        ("UP TO THE", -1.2, 0, 5.02, .60, W2, 60.93, 61.90), ("SET LATE", -1.2, 0, 4.49, .60, W2, 61.31, 61.90), ("TAKE YOUR", -1.2, 0, 5.02, .60, W2, 61.90, 62.783), ("GIRL HOME", -1.2, 0, 4.49, .60, W2, 62.25, 62.783), ("I'M TALKING", -1.2, 0, 5.02, .50, W2, 64.60, 66.5), ("OUT OF NOTHING", -1.2, 0, 4.56, .44, W2, 65.22, 66.5)]: word(w, x, y, z, s, m[0], m[1], ST(a), min(ST(b), CUT[8]))

# ---------- dust when it lands, clouds, light, camera; what changes is set before every frame
kv, bg = world(sc); cm = mat('cloud', C('FFFFFF'), rough=1., emit=.35, emitcol=(1, 1, 1)); mix3 = lambda a, b, k: tuple(float(p + (q - p) * k) for p, q in zip(a, b)); r2 = np.random.default_rng(9)
for y, z, s in ((-5.6, 7.2, 1.0), (3.6, 9.4, 1.3), (-6.6, 11.0, .8)): v, f = puff(rng, s, 8, .7); place(mesh('cloud', v[:, [1, 0, 2]], [q[::-1] for q in f], mats=[cm]), F, lambda t, y=y, z=z: T(-13, y * 1.25 + .02 * t, z - 1. + LIGHT(t)))
dm = mat('dust', C('F3D9B0'), rough=1.); PF = [mesh('puff%d' % i, *puff(r2, .16, 7, 1.), mats=[dm]) for i in range(3)]
for o in PF: o.location = (0, 0, -30)
for i in range(16):
    o = inst(PF[i % 3], np.eye(4)); a = -1.35 + 2.7 * i / 15 + r2.uniform(-.1, .1); s_ = r2.uniform(1.6, 2.6)
    def pf(t, a=a, s_=s_):
        x = (t - THUD + .02) / .42
        if not 0 < x < 1: return None
        e = 1 - (1 - x) ** 3; return T(SX + math.cos(a) * (1.2 + 1.3 * e), math.sin(a) * (1.3 + 1.0 * e), .0 + .35 * e) @ S(s_ * math.sin(math.pi * min(1, .15 + .85 * x)))
    place(o, F, pf)
NL = [(lamp('SUN', 'moon', (0, 0, 9), (3.8, 3.4, 5.2), C('8FA2FF'), 1, .15), .95, .9), (lamp('POINT', 'sunglow', (SX + 2.35, 0, LOW + .55), (0, 0, 0), C('FF9A2E'), 1, .5), 95, 130), (lamp('AREA', 'horizon', (-3.0, 0, .5), (3, 0, 1.0), C('FF8A3A'), 1, 2.2), 120, 260), (lamp('AREA', 'key', (3.6, -2.2, 3.2), (.3, 0, .8), C('FFD9A8'), 1, 1.2), 95, 150), (lamp('AREA', 'rim', (-1.4, 2.8, 2.6), (.3, 0, .9), C('5FA0FF'), 1, 1.2), 110, 150)]
DL = [(lamp('SUN', 'sunl', (0, 0, 9), (-3.4, 2.6, 4.2), (1., .90, .72), 1, .05), 4.6), (lamp('AREA', 'glow', (SX + 1.9, 0, UP), (2, 0, .8), C('FFB23A'), 1, 1.6), 520), (lamp('AREA', 'fill', (4.4, -2.6, 3.2), (0, 0, 1.0), (1., .93, .86), 1, 2.4), 170)]
def before(f):
    t = f / FPS; u = LIGHT(t); m2 = 1. if 3 <= shot(t) <= 5 and t < HIT else 0.; n_ = 1 - u
    for l, a, b in NL: l.data.energy = mix(a, b, m2) * n_; l.hide_render = n_ < .01
    for l, a in DL: l.data.energy = a * u; l.hide_render = u < .01
    for q, p in zip(sp_.points, ropes(t)): q.co = (*p, 1)
    for o, ok in VIS: o.hide_render = not ok(t)
    cu.update_tag(); kv.outputs[0].default_value = mix(mix(1., .74, m2), 0., u); bg.inputs[1].default_value = mix(mix(.62, .85, m2), 1.05, u); P_(sclay)['Emission Strength'].default_value = mix(.42, .55, u); P_(win)['Emission Strength'].default_value = 3.2 * n_
    P_(cm)['Base Color'].default_value; k = cm.node_tree.nodes['RGB'].outputs[0]; k.default_value = (*mix3(C('8A7AC0'), C('FFFFFF'), u), 1); P_(cm)['Emission Strength'].default_value = mix(.10, .35, u); P_(cm)['Emission Color'].default_value = (*mix3((.6, .5, 1.), (1., .95, .88), u), 1)
def cam(t):
    n = shot(t); x = Q(t) - CUT[n]; dz = .05 * ring(t - THUD, 7, 7) + (.05 * ring(t - HIT, 6, 6) if t > HIT else 0)
    e, a, fov, fo = [((5.0 - .10 * x, -.06, 1.42), (-.8, .02, 1.72), 45, (.6, -.3, .9)), ((.62 - .05 * x, -1.20, 1.22), (-1.25, -.93, 1.28), 40, (-1.05, -1.0, 1.35)), ((2.35 - .12 * x, -.46, 1.00), (.5, -.42, .98), 43, (.72, -.45, .95)), ((4.15 - .04 * x, -.05, 1.12), (0, .06, 1.38), 44, (1.1, .2, .9)), ((4.2 - .05 * x, -.05, 1.12), (0, -.03, 1.40), 44, (.6, 0, .9)), ((5.3 - .05 * x, -.10, .95), (-1.0, .0, 2.30), 54, (.5, 0, 1.2)), ((3.7 - .10 * x, -.15, .85), (0, -.05, 1.35), 50, (.65, 0, 1.2)), ((5.3 + .12 * x, -.10, .95), (-1.0, .0, 2.30), 54, (.5, 0, 1.2)), ((3.55, -.10, 1.00), (.1, -.13, 1.14), 47, (.65, -.1, 1.0)), ((5.0, -.06, 1.42), (-.8, .02, 1.72), 45, (.6, -.3, .9))][n]
    return e, V(*a) + V(0, 0, dz), fov, 0., float(np.linalg.norm(V(*e) - V(*fo)))
camera(F, cam, 5.6); linear(); draw(F, A.out, 'sun', still, before)
