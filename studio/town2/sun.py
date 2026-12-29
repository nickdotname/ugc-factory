"""what.if.town in soft clay (2026-12-29, stills for Dylan): "the sun isn't automatic." Somebody has to pull it up, and Blue is late (Subway Maintenance).
    python studio/town2/sun.py --still 1 --scale 100 --spp 32 --out DIR          (1 the wait, 2 "the best plate", 3 the sunrise on the drums)
The people, the rooster and the farmer are the kit of the hen and The Lesson (studio/lesson). +x is towards us."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'lesson'))
import argparse
from cast import *
from farm import grass
a_ = argparse.ArgumentParser(); a_.add_argument('--still', type=int, default=1); a_.add_argument('--scale', type=int, default=30); a_.add_argument('--spp', type=int, default=12); a_.add_argument('--out', default='out'); A = a_.parse_args(); N = A.still
sc = begin(A.scale, A.spp, 0); rng = np.random.default_rng(4); DAY = N == 3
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
def rope(pts, r=.028, col='F0D7A0'):
    cu = bpy.data.curves.new('rope', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; s = cu.splines.new('NURBS'); s.points.add(len(pts) - 1); s.use_endpoint_u = True; s.order_u = 3
    for q, p in zip(s.points, pts): q.co = (*p, 1)
    cu.materials.append(mat('rope', C(col), rough=.8, bump=.8, bscale=70)); o = bpy.data.objects.new('rope', cu); bpy.context.collection.objects.link(o); return o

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
win = mat('win', C('4A5C8A'), rough=.2, coat=.8, emit=0. if DAY else 3.2, emitcol=C('FFC25A')); hm = mat('house', rough=.75, bump=.15, bscale=30)
for i in range(46):                                                              # the town, down in the valley
    x, y = rng.uniform(-19, -8.5), rng.uniform(-8, 8); s = rng.uniform(.45, .8); z = -5.15; c = ('F7E3C2', 'F3A9A0', 'BFE0D8', 'FFD48A', 'C9B7E8')[i % 5]; ro = ('B5532A', '51699C', 'A6506A')[i % 3]; M = T(x, y, z) @ R('z', rng.uniform(-.4, .4)) @ S(s)
    a = np.array([(-.75, -.62, 1.4), (.75, -.62, 1.4), (.75, .62, 1.4), (-.75, .62, 1.4), (-.75, 0, 2.15), (.75, 0, 2.15)]); L = [cuboid((0, 0, .7), (.62, .52, .7), C(c), bev=.05), (a, [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)], C(ro))]
    put(mesh('h', *merge(L), [hm], smooth=False), M); put(mesh('w', *merge([cuboid((.63, yy, zz), (.02, .11, .14), C('4A5C8A')) for yy in (-.24, .24) for zz in (.5, 1.02)]), [win], smooth=False), M)

for i, (x, y, z, s, a) in enumerate([(-8.4, -3.3, -1.9, 1.05, .25), (-9.6, -2.0, -2.0, .95, -.1), (-9.2, 3.2, -1.9, 1.05, -.2), (-10.6, 1.9, -1.8, 1.0, .1), (-8.0, 4.6, -1.9, 1.0, -.3), (-10.8, -4.3, -1.6, 1.2, .2), (-11.6, 4.0, -1.4, 1.2, -.1), (-12.2, -2.6, -1.3, 1.2, 0.)]):   # and the ones whose roofs look over the edge
    c = ('F7E3C2', 'F3A9A0', 'BFE0D8', 'FFD48A', 'C9B7E8')[i % 5]; ro = ('B5532A', '51699C', 'A6506A')[i % 3]; M = T(x, y, z) @ R('z', a) @ S(s)
    q = np.array([(-.75, -.72, 2.1), (.75, -.72, 2.1), (.75, .72, 2.1), (-.75, .72, 2.1), (-.75, 0, 3.0), (.75, 0, 3.0)]); L = [cuboid((0, 0, 1.0), (.62, .60, 1.1), C(c), bev=.05), (q, [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)], C(ro)), cuboid((-.2, .38, 2.75), (.11, .11, .34), C('A8623E'), bev=.02)]
    put(mesh('H', *merge(L), [hm], smooth=False), M); put(mesh('W', *merge([cuboid((.63, yy, zz), (.02, .13, .17), C('4A5C8A')) for yy in (-.28, .28) for zz in (.9, 1.6)]), [win], smooth=False), M)

# ---------- the sun: a clay ball with a face, and the frame that hoists it
SX, SR = -4.7, 1.30; SZ = 3.55 if DAY else .52 if N == 1 else .40
rays = [(cap((-.12, math.cos(a) * SR * .95, math.sin(a) * SR * .95), (-.12, math.cos(a) * SR * (1.34 if i % 2 else 1.24), math.sin(a) * SR * (1.34 if i % 2 else 1.24)), .17, .055), C('FF9A1A'), .05) for i, a in enumerate(np.arange(16) * 6.283 / 16)]
v, f, c = sculpt([(ell((0, 0, 0), (SR * .92, SR, SR)), C('FFC52A'), 0)] + rays + [(ell((SR * .93, 0, -.10), (.13, .14, .12)), C('FFB01E'), .05)], (-1.6, -2.1, -2.1), (1.6, 2.1, 2.1), .034)
for s in (-1, 1): k = np.exp(-((v[:, 1:2] - s * .66) / .20) ** 2 - ((v[:, 2:3] + .22) / .16) ** 2) * (v[:, :1] > .4); c = c * (1 - .65 * k) + np.array(C('FF6A4A')) * .65 * k
SM = T(SX, 0, SZ) @ R('x', .0 if DAY else .10); put(mesh('sun', v, f, c, [mat('sunclay', rough=.6, bump=.5, bscale=9, sss=.1, emit=.55 if DAY else .42)]), SM); L = []
em = mat('suneye', rough=.06, coat=1.); lm = mat('sunlid', C('F7A21C'), rough=.6, bump=.3, bscale=20)
for s in (-1, 1):
    E = SM @ T(SR * .80, s * .40, .20) @ R('z', s * .30) @ S(.20, .23, .27); v, f, c = eyeball(a=.62, b=.62); put(mesh('se', v, f, c, [em]), E @ R('z', -s * .30 - (.25 if DAY else 0)) @ R('y', .30 if DAY else 0)); v, f = lidshell(1.09); put(mesh('sl', v, f, mats=[lm]), E @ R('y', -.95 if DAY else .52))
    if not DAY: put(mesh('sl2', v * [1, 1, -1], [q[::-1] for q in f], mats=[lm]), E @ R('y', .46))
    if not DAY: put(mesh('lash', *sculpt([(chain([(0, y_, -.10 + .9 * y_ * y_) for y_ in np.linspace(-.22, .22, 7)], [.022] * 7), C('8A3A10'), 0)], (-.1, -.3, -.2), (.1, .3, .1), .013), [lm]), SM @ T(SR * .80 + .215, s * .46, .17) @ R('z', s * .42))
    b = sculpt([(cap((0, -.17, 0), (0, .17, 0), .045, .035), C('E07F12'), 0)], (-.1, -.3, -.1), (.1, .3, .1), .018); put(mesh('sb', *b, [lm]), SM @ T(SR * .92, s * .42, .58 if DAY else .52) @ R('z', s * .4) @ R('x', s * (-.18 if DAY else -.14)))
if DAY: mo = [(ell((0, 0, 0), (.16, .42, .25)), C('6A1420'), 0), (box((0, 0, .24), (.4, .6, .16), .04), C('6A1420'), None), (ell((.06, 0, -.13), (.12, .22, .10)), C('FF6F7E'), .01)]; put(mesh('sm', *sculpt(mo, (-.3, -.6, -.4), (.3, .6, .3), .02), [em]), SM @ T(SR * .84, 0, -.36))
else: put(mesh('sm', *sculpt([(ell((0, 0, 0), (.08, .10, .08)), C('6A1420'), 0)], (-.2, -.2, -.2), (.2, .2, .2), .015), [em]), SM @ T(SR * .90, .04, -.42))
wd = mat('beam', rough=.7, bump=.4, bscale=14, noise=.12, nscale=5); W1, W2 = C('B4703A'), C('8E5429'); PZ = 5.55
L = [cuboid((SX + .1, y, PZ / 2 - .6), (.13, .13, PZ / 2 + .7), W1, bev=.04) for y in (-1.98, 1.98)] + [cuboid((SX + .1, 0, PZ), (.15, 2.25, .14), W1, bev=.04)] + [cuboid((SX + .1, s * 1.55, PZ - .48), (.09, .07, .62), W2, R('x', -s * .75), bev=.02) for s in (-1, 1)]
mesh('gantry', *merge(L), [wd], smooth=False); X_, q = lathe([(0, -.07), (.30, -.08), (.33, -.05), (.25, 0), (.33, .05), (.30, .08), (0, .07)], 36); put(mesh('pulley', X_, q, C('D9201F'), [mat('pul', rough=.3, coat=.7)]), T(SX + .42, 1.30, PZ - .05) @ R('x', math.pi / 2))

# ---------- who is there
RED, BLU = Brother('santa'), Brother('elf')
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
if N == 1:
    p = dict(root=body(.55, -.50, .02), lids=(.46, .46), brow=(-.1, .30), mouth=(.9, .06), gaze=(.10, -.05), hp=.02, hy=.06, bend=(-.12, -.16), hands=[V(.80, -.72, .56), V(.86, -.42, .60)], feet=feet(.55, -.50)); stand(RED, p, 'red')
    # an alarm clock in his hands
    X_, q = lathe([(0, -.05), (.12, -.05), (.135, -.03), (.135, .03), (.12, .05), (.105, .038), (0, .038)], 40); cm_ = [(X_, q, np.where((np.hypot(X_[:, 0], X_[:, 1]) < .108)[:, None] & (X_[:, 2:3] > 0), C('FFF8EA'), C('2C9FD0')))] + [(uv_sphere(.048, 16, 12)[0] * [1, 1, .8] + [.09 * s, .125, 0], uv_sphere(.048, 16, 12)[1], C('FFD23B')) for s in (-1, 1)] + [cuboid((.0, .034, .046), (.008, .036, .004), C('241A1C')), cuboid((-.022, -.012, .046), (.032, .008, .004), C('D9201F'), R('z', .5))]
    put(mesh('clock', *merge(cm_), [mat('clockm', rough=.25, coat=.8)]), T(.93, -.57, .62) @ R('z', .05) @ R('y', -.15) @ FACEUS @ S(1.12))
    stand(ROO, dict(root=T(.05, .72, .0) @ R('z', -.28) @ S(1.02), lids=(.52, .52), brow=(.1, .45), hp=.12, hy=.10, gape=.02, beak=1.1, feet=[ROO.FOOT * V(1, s, 1) for s in (-1, 1)], gaze=(.05, .1)), 'rooster')
    FA = Farmer(); stand(FA, dict(root=T(-1.25, -1.02, .0) @ R('z', .16) @ S(.98), hands=[(.36, -.16, .92), (.36, .14, .96)], lids=(.85, .85), hp=.25, brow=(0, 0)), 'farmer')
if N == 2:
    stand(BLU, dict(root=body(1.05, .30, -.10, .43), lids=(.50, .50), brow=(.9, -.10), mouth=(1.45, 1.5), gaze=(-.10, -.05), hp=-.10, hy=-.05, hr=.07, lean=(-.03, .03), bend=(-.18, .20), hands=[V(1.36, .08, .72), V(1.24, .55, .66)], feet=[V(1.24, .20, .05), V(.84, .42, .09)]), 'blue')
    put(cake(), T(1.42, .06, .765) @ R('z', 2.2) @ S(1.25)); L = [cuboid((0, 0, .07), (.008, .010, .07), C('D9DCE4')), cuboid((0, 0, .15), (.006, .022, .018), C('D9DCE4'))] + [cuboid((0, y, .185), (.005, .004, .022), C('D9DCE4')) for y in (-.016, 0, .016)]; put(mesh('fork', *merge(L), [mat('fork', rough=.2, metal=1.)], smooth=False), T(1.29, .57, .64) @ R('x', -.35) @ S(1.05))
    stand(RED, dict(root=body(-.55, -.62, .32), lids=(.10, .10), brow=(.4, .35), mouth=(.8, .75), gaze=(.45, 0), hy=.35, bend=(-.10, -.20), hands=[V(-.34, -.86, .52), V(-.30, -.30, .98)], feet=feet(-.55, -.62, .10, .3)), 'red')
    stand(ROO, dict(root=T(-1.15, .98, .0) @ R('z', -.35) @ S(1.0), lids=(.30, .30), brow=(.3, .5), hp=.0, hy=-.05, gape=.35, beak=1.1, feet=[ROO.FOOT * V(1, s, 1) for s in (-1, 1)], gaze=(-.2, .1)), 'rooster')
if N == 3:
    J = .42; stand(BLU, dict(root=body(.55, .30, -.05, .43 + J), lids=(.05, .05), brow=(.9, -.15), mouth=(1.45, 1.7), gaze=(-.05, -.1), hp=-.15, hr=.12, bend=(-.10, -.25), hands=[V(.66, .56, 1.60), V(.64, .66, 1.46)], feet=[V(.42, .02, J + .02), V(.70, .52, J + .14)]), 'blue')
    J = .30; stand(RED, dict(root=body(.75, -.62, .10, .43 + J), lids=(.0, .0), brow=(1., -.2), mouth=(1.45, 1.7), gaze=(.05, -.1), hp=-.22, hr=-.10, bend=(-.05, -.32), hands=[V(.80, -.98, 1.30 + J), V(.86, -.26, 1.32 + J)], feet=[V(.70, -.82, J + .02), V(.92, -.42, J + .12)]), 'red')
    stand(ROO, dict(root=T(-.75, 1.02, .0) @ R('z', -.35) @ S(1.12), lids=(.0, .0), brow=(.9, -.2), hp=-.65, hy=.0, gape=1.1, beak=1.25, flap=.9, wing=1.0, feet=[ROO.FOOT * V(1, s, 1) for s in (-1, 1)]), 'rooster')
    FA = Farmer(); stand(FA, dict(root=T(-1.15, -1.02, .10) @ R('z', .16) @ S(.98), hands=[(.10, -.52, 1.62), (.10, .52, 1.66)], lids=(.1, .1), hp=-.25, brow=(.6, .6), hat=T(0, 0, .30) @ R('x', .3)), 'farmer')
top = V(SX + .1, 0, SZ + SR + .05); pw = V(SX + .42, 1.30, PZ + .10)
if N == 3: rope([top, (SX + .12, 0, (top[2] + PZ) / 2), (SX + .30, 0, PZ + .12), (SX + .40, .5, PZ + .18), pw + [0, 0, .20], pw + [.2, .06, 0], (-2.6, 1.02, 3.9), (.50, .66, 2.1), (.62, .62, 1.66), (.64, .62, 1.0), (.66, .66, .5), (.8, .75, .03), (1.1, .85, .02)])
else: rope([top, (SX + .12, 0, (top[2] + PZ) / 2), (SX + .30, 0, PZ + .12), (SX + .40, .5, PZ + .18), pw + [0, 0, .20], pw + [.2, .06, 0], (-3.2, 1.25, 4.0), (-1.7, 1.05, 1.6), (-.7, .75, .35), (-.2, .42, .03), (.35, .25, .025), (.75, .38, .025), (.65, .10, .03), (1.1, .05, .03)])

# ---------- light, sky, camera
kv, bg = world(sc); kv.outputs[0].default_value = (1., .74, 0.)[N - 1]; bg.inputs[1].default_value = (.62, .85, 1.05)[N - 1]
cm = mat('cloud', C('FFFFFF' if DAY else '8A7AC0'), rough=1., emit=.35 if DAY else .10, emitcol=(1., .95, .88) if DAY else (.6, .5, 1.))
for y, z, s in ((-3.4, 7.6, 1.0), (3.6, 9.4, 1.3), (-2.2, 11.6, .8)): v, f = puff(rng, s, 8, .7); put(mesh('cloud', v[:, [1, 0, 2]], [q[::-1] for q in f], mats=[cm]), T(-13, y * 1.25, z - (0 if DAY else 1.)))
if DAY:
    lamp('SUN', 'sun', (0, 0, 9), (-3.4, 2.6, 4.2), (1., .90, .72), 4.6, .05); l = lamp('AREA', 'glow', (SX + 1.9, 0, SZ), (2, 0, .8), C('FFB23A'), 520, 1.6); lamp('AREA', 'fill', (4.4, -2.6, 3.2), (0, 0, 1.0), (1., .93, .86), 170, 2.4)
else:
    lamp('SUN', 'moon', (0, 0, 9), (3.8, 3.4, 5.2), C('8FA2FF'), (.95, .9)[N - 1], .15); lamp('POINT', 'sunglow', (SX + 2.35, 0, SZ + .55), (0, 0, 0), C('FF9A2E'), (95, 130)[N - 1], .5); lamp('AREA', 'horizon', (-3.0, 0, .5), (3, 0, 1.0), C('FF8A3A'), (120, 260)[N - 1], 2.2)
    lamp('AREA', 'key', (3.6, -2.2, 3.2), (.3, 0, .8), C('FFD9A8'), (95, 150)[N - 1], 1.2); lamp('AREA', 'rim', (-1.4, 2.8, 2.6), (.3, 0, .9), C('5FA0FF'), (110, 150)[N - 1], 1.2)
if N == 2: words(["I'M EATING", 'FROM THE', 'BEST PLATE'], -.55, .06, 2.40, .325, 'FFD23B', '7A2A0E')
if N == 3: words(['UP TO THE', 'SET LATE'], -1.2, .0, 5.02, .60, 'FFD93B', 'C0301A')
eye, aim, fov = [((5.0, -.06, 1.42), (-.8, .02, 1.72), 45), ((4.15, -.05, 1.12), (0, .06, 1.38), 44), ((5.3, -.10, .95), (-1.0, .0, 2.30), 54)][N - 1]
cd = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', cd); bpy.context.collection.objects.link(o); sc.camera = o; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.lens = 12 / math.tan(math.radians(fov) / 2); cd.clip_start = .02; cd.dof.use_dof = True; cd.dof.aperture_fstop = 5.6; cd.dof.focus_distance = float(np.linalg.norm(V(*eye) - V(*[(.6, -.3, .9), (1.1, .2, .9), (.5, 0, 1.2)][N - 1])))
o.location = eye; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector(aim) - Vector(eye)).to_track_quat('-Z', 'Y')
os.makedirs(A.out, exist_ok=True); sc.render.filepath = os.path.abspath(os.path.join(A.out, 'sun_%d.png' % N)); import time; t0 = time.time(); bpy.ops.render.render(write_still=True); print('@@ sun %d %.0f s' % (N, time.time() - t0))
