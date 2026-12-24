"""The living places of `afterglow`, filmed by Blender in their true colours. python afterglow_scene.py JOB.json (written by afterglow_video.py).

Each place is built so that its colours stay where they are while it moves: sky, sea, meadow, canopy are large fields of one colour, and what
moves (boats, waves, sails, a turning ring of horses, a shoal) moves inside its field or round the middle. An afterimage is fixed to the eye,
so it can only sit on a moving picture whose colours keep their places. t = 0 is the frozen picture you stare at; it comes alive from there."""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bl import *
import toys

TAU = 2 * math.pi
QUARTER = 2.4             # seconds the carousel takes for a quarter turn: 72 pictures, then the same ones again


def glow(stops, z0, z1):
    """The far sky: a flat sheet of its own light, `stops` (height 0..1, colour)."""
    m = Mat('sky'); g = m('ShaderNodeSeparateXYZ', Vector=m('ShaderNodeTexCoord').outputs['Object']).outputs[2]; f = m.math('DIVIDE', m.math('SUBTRACT', g, z0), z1 - z0)
    e = m('ShaderNodeEmission', Color=m.ramp(f, *stops), Strength=1.0); m.t.links.new(e.outputs[0], m.out.inputs[0]); return m


def backdrop(y, stops, z0, z1, w=400):
    o = mesh('sky', [(-w, y, -200), (w, y, -200), (w, y, 400), (-w, y, 400)], [(0, 1, 2, 3)], glow(stops, z0, z1)); o.visible_shadow = False; o.visible_diffuse = False; return o


def light(col, k):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = srgb(col); b.inputs[1].default_value = k


def lathe(prof, mat, n=48, loc=(0, 0, 0), flute=0.0, k=0):
    V, F = [], []
    for r, z in prof:
        for j in range(n): a = j / n * TAU; q = r * (1 + flute * math.cos(k * a)); V.append((q * math.cos(a), q * math.sin(a), z))
    for i in range(len(prof) - 1): F += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    F += [tuple(range(n))[::-1], tuple((len(prof) - 1) * n + j for j in range(n))]; o = mesh('lathe', V, F, mat, True, loc); round_edges(o); return o


def round_edges(o, deg=40):
    m = o.modifiers.new('es', 'EDGE_SPLIT'); m.split_angle = math.radians(deg)


_BALL = {}


def ball(mat, loc, r, sub=3, lump=0.0, seed=0):
    if (sub, lump, seed) not in _BALL:
        b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1); V = np.array([v.co[:] for v in b.verts]); F = [[v.index for v in f.verts] for f in b.faces]; b.free()
        if lump: g = np.random.default_rng(seed); w = sum(np.sin(V @ g.normal(0, 3.2, 3) + g.uniform(0, 6)) for _ in range(6)) / 6; V = V * (1 + lump * w[:, None])
        _BALL[sub, lump, seed] = V, F
    V, F = _BALL[sub, lump, seed]; o = mesh('ball', V, F, mat, True, loc); o.scale = r if hasattr(r, '__len__') else (r,) * 3; return o


def tube(pts, rad, mat, n=10):
    P = np.array(pts, float); V, F = [], []
    for i, p in enumerate(P):
        d = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]; d /= np.linalg.norm(d) + 1e-9; u = np.cross(d, (0.31, .9, .2)); u /= np.linalg.norm(u); v = np.cross(d, u); r = rad[i] if hasattr(rad, '__len__') else rad
        V += [p + r * (math.cos(a) * u + math.sin(a) * v) for a in np.linspace(0, TAU, n, False)]
    for i in range(len(P) - 1): F += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    F += [tuple(range(n))[::-1], tuple((len(P) - 1) * n + j for j in range(n))]; return mesh('tube', V, F, mat, True)


def ground(f, x0, x1, y0, y1, nx, ny, mat):
    X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny)); Z = f(X, Y); V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    return mesh('ground', V, [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)], mat, True)


def cloud(mat, x, y, z, s, r):
    k = [ball(mat, (0, 0, 0), 1, 3, .10, 5)]; k[0].scale = (.01,) * 3; k[0].location = (x, y, z)
    for j in range(9): a = (j - 4) / 4; h = (1 - a * a); o = ball(mat, (a * 1.9, r.uniform(-.3, .3), h * r.uniform(.15, .55)), (.42 + .42 * h + r.uniform(0, .1),) * 3, 3, .10, 5 + j % 3); o.parent = k[0]; k.append(o)
    k[0].scale = (s,) * 3; return k[0]


def soft(col, rough=.75, n=.10, scale=2.0):
    m = Mat('soft'); v = m.noise(m.coords(), scale, 5); m.set(Base_Color=m.mix(m.math('MULTIPLY', v, n * 5), srgb(col), tuple(c * .55 for c in srgb(col)[:3]) + (1,)), Roughness=rough, Normal=m.bump(v, .15, .05)); return m


def water(col, scale=1.0, gloss=.03):
    m = Mat('water'); c = m('ShaderNodeTexCoord').outputs['Object']; v = m('ShaderNodeMapping', Vector=c, Scale=(.55, 1.5, 1)).outputs[0]
    a = m('ShaderNodeTexNoise', dict(noise_dimensions='4D'), Vector=v, Scale=1.1 * scale, Detail=4, Roughness=.55, W=0.0); m.clock = a.inputs['W']
    m.set(Base_Color=m.mix(m.ramp(a.outputs['Fac'], (.46, 0.0), (.72, .40)), srgb(col), srgb('#b8fff4')), Roughness=.55, Specular_IOR_Level=gloss, Normal=m.bump(a.outputs['Fac'], .7, .35)); return m


# ------------------------------------------------------------------ the places: each returns step(t) and its camera
def boat(x, y, s, hull, sail, stripe):
    e = bpy.data.objects.new('boat', None); bpy.context.collection.objects.link(e); V, F, n = [], [], 13
    for i in range(n):
        u = i / (n - 1) * 2 - 1; w = .42 * (1 - max(0, u) ** 2.4) * (1 - .35 * max(0, -u) ** 3); h = .42 + .16 * u * u; V += [(u * 1.5, -w, h), (u * 1.4, -w * .75, .1), (u * 1.3, 0, -.12), (u * 1.4, w * .75, .1), (u * 1.5, w, h)]
    F = [(i * 5 + j, (i + 1) * 5 + j, (i + 1) * 5 + j + 1, i * 5 + j + 1) for i in range(n - 1) for j in range(4)] + [(i * 5 + 4, (i + 1) * 5 + 4, (i + 1) * 5, i * 5) for i in range(n - 1)] + [(0, 1, 2, 3, 4)]
    P = [mesh('hull', V, F, plain(hull, .4), True)]; round_edges(P[0], 50); P.append(tube([(.1, 0, .2), (.1, 0, 4.1)], .035, wood('beech')))
    for pts, c in ((((.02, 0, .75), (-1.45, 0, .8), (.04, 0, 4.0)), sail), (((.2, 0, .7), (1.5, 0, .62), (.16, 0, 3.6)), stripe)):
        A, B, C = map(np.array, pts); q = 9; V, F, ix = [], [], {}
        for i in range(q):
            for j in range(q - i): u, v = i / (q - 1), j / (q - 1); p = A * (1 - u - v) + B * u + C * v; p[1] += 1.5 * (u * (1 - u - v) + u * v * .8 + .3 * v * (1 - u - v)); ix[i, j] = len(V); V.append(p)
        for i in range(q - 1):
            for j in range(q - 1 - i):
                F.append((ix[i, j], ix[i + 1, j], ix[i, j + 1]))
                if i + j < q - 2: F.append((ix[i + 1, j], ix[i + 1, j + 1], ix[i, j + 1]))
        P.append(mesh('sail', V, F, plain(c, .8), True))
    for p in P: p.parent = e
    e.location = (x, y, 0); e.scale = (s,) * 3; return e


def lagoon(job, r):
    """A bay in the last light: boats, a lighthouse, clouds, a bank of poppies. The low sun is NOT here: the video paints it only into the colours you stare at."""
    backdrop(150, ((0, '#ffb01f'), (.16, '#ff8a2a'), (.42, '#ff5f55'), (.8, '#d94a9a'), (1, '#9a4fc0')), 2, 95); light('#ffc7a0', .75); sun(toward((-38, 30)), 3.2, '#ffd9a8', 3)
    sea = water('#00a8b4'); mesh('sea', [(-200, -20, 0), (200, -20, 0), (200, 149, 0), (-200, 149, 0)], [(0, 1, 2, 3)], sea)
    hill = lambda c, k, h, y, p: ground(lambda X, Y: h * (.55 + .45 * np.sin(X * k + p) * np.cos(X * k * .43 + 1.7 * p)) * np.exp(-((Y - y) / 7) ** 2) - .4, -60, 60, y - 14, y + 10, 160, 24, soft(c, .9))
    hill('#7a4bb0', .11, 9.5, 118, 1.0); hill('#4f56b4', .15, 5.5, 84, 2.6)
    ground(lambda X, Y: 2.0 * np.exp(-((X + 5.8) / 4.2) ** 2 - ((Y - 21) / 3.2) ** 2) - .25 + .1 * np.sin(X * 3) * np.sin(Y * 2.3), -14, 3, 14, 28, 60, 50, soft('#2f9c46', .9))
    L = (-5.0, 20.5, 1.2)
    for a, b, c in ((0, 2.2, '#fff4e4'), (2.2, 3.8, '#e2342e'), (3.8, 5.4, '#fff4e4'), (5.4, 6.8, '#e2342e')): lathe([(1.0 - a * .07, a), (1.0 - b * .07, b)], plain(c, .5), loc=L)
    lathe([(.85, 6.8), (.85, 7.0)], plain('#30406a'), loc=L); lathe([(.42, 7.0), (.42, 7.9)], plain('#fff0b0'), loc=L); lathe([(.65, 7.9), (.05, 8.7)], plain('#e2342e', .4), loc=L)
    bank = lambda X, Y: .95 + .35 * np.sin(X * .7 + .6) + .16 * np.sin(X * 1.9) - ((Y + 7.5) / 2.6) ** 2 * .7
    ground(bank, -9, 9, -11, -4, 90, 40, soft('#3aa53c', .9)); green = [plain(c, .7) for c in ('#3fb044', '#2a8f3a', '#66bf3c')]; red = [plain(c, .55) for c in ('#f0322c', '#ff5a2e', '#ff3f6a')]; S = []
    for _ in range(460):
        x, y = r.uniform(-5, 5), r.uniform(-9.4, -6.2); z = float(bank(x, y)); h = r.uniform(.35, .95); b = r.uniform(-.2, .2); o = tube([(0, 0, -.1), (b * .3, 0, h * .5), (b, 0, h)], [.022, .018, .004], r.choice(green), 5); o.location = (x, y, z); S.append((o, r.uniform(0, 6)))
        if r.random() < .24: q = ball(r.choice(red), (b, 0, h), (.17, .17, .11), 2, .2, 3); q.parent = o
    B = [(boat(-.4, 34, 1.5, '#fff4e4', '#fffaf0', '#ffd9a0'), .75), (boat(5.2, 24, 1.15, '#274a9a', '#fffaf0', '#fffaf0'), -.6), (boat(1.5, 9, .78, '#e2342e', '#fffaf0', '#ffe2b8'), .55)]; B[1][0].rotation_euler[2] = math.pi
    w = plain('#ffc9b8', .9); C = [cloud(w, x, 140, z, s, r) for x, z, s in ((-22, 62, 6), (17, 74, 7.5), (6, 44, 4.2), (-14, 88, 5), (26, 30, 3.6))]; at = [o.location.copy() for o in C]; pos = [b.location.copy() for b, _ in B]
    def step(t):
        sea.clock.default_value = .55 * t
        for (b, v), p in zip(B, pos): b.location = (p[0] + v * t, p[1], .10 * math.sin(1.9 * t + p[0])); b.rotation_euler[0] = .05 * math.sin(1.7 * t + p[0]); b.rotation_euler[1] = .05 * math.sin(2.1 * t + p[1])
        for o, p in zip(C, at): o.location[0] = p[0] + .9 * t
        for o, a in S: o.rotation_euler[1] = .13 * (math.sin(2.4 * t + a * .25 + o.location[0]) - math.sin(a * .25 + o.location[0]))
    return step, ((0, -17, 3.4), (0, 0, 5.4), 7.6)


def carousel(job, r):
    """A fairground carousel on a lawn. Its colours run in rings round the axle, so they stay where they are when it turns.
    The lawn throws no green light up: green undersides on white clouds would come back as green clouds."""
    backdrop(90, ((0, '#7fe0ff'), (.35, '#35b4ff'), (1, '#1569e6')), 0, 60); light('#d8ecff', .9); sun(toward((-40, 46)), 4.2, '#fff0d0', 2)
    lawn = ground(lambda X, Y: .12 * np.sin(X * .5) * np.sin(Y * .4) - .1 + np.clip(Y - 14, 0, 99) * .05, -50, 50, -16, 88, 120, 120, soft('#39b032', .95, .14, .7)); lawn.visible_diffuse = False; e = bpy.data.objects.new('turn', None); bpy.context.collection.objects.link(e); T = []
    gold, red, cream = brass('#f0b030', .3), plain('#e5231f', .45), plain('#fff1d8', .5)
    lathe([(5.0, .0), (5.0, .55), (4.85, .6)], plain('#c81e4a', .5), 96); T.append(lathe([(4.7, .6), (4.7, .78), (.1, .79)], wood('oak'), 96)); T.append(lathe([(1.35, .78), (1.35, 1.2), (1.15, 1.35), (1.15, 5.6), (1.6, 6.1)], plain('#ff9d1a', .45), 12))
    for k in range(12): a = (k + .5) * TAU / 12; T.append(lathe([(.05, 1.4), (.07, 1.5), (.07, 5.5), (.05, 5.6)], gold, 10, (1.2 * math.cos(a), 1.2 * math.sin(a), 0)))
    T.append(lathe([(4.95, 6.1), (5.05, 6.2), (5.05, 6.95), (4.95, 7.05)], cream, 96)); T.append(lathe([(5.25, 7.0), (3.6, 7.9), (1.9, 9.2), (.55, 10.9), (.2, 11.5)], red, 96, flute=.018, k=16)); T.append(lathe([(.2, 11.4), (.38, 11.7), (.2, 12.0), (.03, 12.8)], gold, 24))
    for k in range(16):
        a = k * TAU / 16; c, s = math.cos(a), math.sin(a); T.append(tube([(5.3 * c, 5.3 * s, 7.02), (3.66 * c, 3.66 * s, 7.95), (1.95 * c, 1.95 * s, 9.25), (.58 * c, .58 * s, 10.95)], .05, gold)); T.append(ball(plain('#ffdf6a', .3), (5.1 * c, 5.1 * s, 6.58), .13, 2))
        o = lathe([(.01, 5.55), (.35, 5.62), (.49, 5.95), (.49, 6.15)], red if k % 2 else gold, 20, (5.0 * c, 5.0 * s, 0)); T.append(o)
    V, F, col, rough, metal = toys.make('horse', .5); H = []; h = Mat('horse'); h.set(Base_Color=h('ShaderNodeVertexColor', dict(layer_name='c')).outputs[0], Roughness=.32); one = mesh('horse', V, F, h, True)
    one.data.color_attributes.new('c', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate([col, np.ones((len(col), 1))], 1).astype(np.float32).ravel())
    for k in range(8):      # one carved horse, eight times; every second one up while the others are down, so a quarter turn is the same picture again
        a = k * TAU / 8 + .16; m = one if k == 0 else one.copy(); k == 0 or bpy.context.collection.objects.link(m); m.scale = (1.42,) * 3; m.location = (3.55 * math.cos(a), 3.55 * math.sin(a), 1.0); m.rotation_euler[2] = a + math.pi / 2; H.append((m, k)); T.append(m)
        T.append(tube([(3.55 * math.cos(a), 3.55 * math.sin(a), .8), (3.55 * math.cos(a), 3.55 * math.sin(a), 6.1)], .06, gold))
    for o in T: o.parent = e
    w = plain('#ffffff', .9); C = [cloud(w, x, 80, z, s, r) for x, z, s in ((-15, 37, 4.4), (15, 44, 5), (-12, 14, 3), (14, 20, 3.4))]
    red_, yel = plain('#ff2e63', .6), plain('#ffc61a', .6)
    for _ in range(260):
        a, d = r.uniform(0, TAU), r.uniform(6, 13); x, y = d * math.cos(a), d * math.sin(a) - 2
        if math.hypot(x, y) > 5.6: ball(r.choice((red_, yel)), (x, y, .16), (.13, .13, .09), 1)
    def step(t):
        u = t / QUARTER; e.rotation_euler[2] = u * TAU / 4
        for m, k in H: m.location[2] = 1.05 + .30 * math.sin(k * math.pi + .5 + TAU * u)
    return step, ((0, -30, 6.2), (0, 0, 6.6), 12.6)


def reef(job, r):
    """A reef in shallow water: a shoal goes round, soft corals sway."""
    backdrop(40, ((0, '#0a7fd0'), (.5, '#12b4e8'), (1, '#8ff2f0')), -4, 34); light('#9fe4ff', .8); sun(toward((-20, 62)), 4.5, '#fff6dc', 4)
    ground(lambda X, Y: .25 * np.sin(X * .9 + .4 * Y) + .10 * np.sin(Y * 2.1) + .02 * Y, -30, 30, -10, 39, 140, 140, soft('#f2c65a', .95, .10, 3)); S = []
    kinds = ('#ff5a1f', '#ff2f7a', '#ffb21a', '#c23ae0', '#ff4638')
    def rock(x, y, s): ball(soft('#8a5aa8', .9), (x, y, s * .25), (s * 1.3, s, s * .95), 4, .22, r.randint(1, 9)); return s
    def branch(x, y, z, h, c):
        m = plain(c, .6); root = bpy.data.objects.new('coral', None); bpy.context.collection.objects.link(root); root.location = (x, y, z)
        def grow(p, d, L, w, k):
            q = [np.array(p)]
            for _ in range(4): d = d + np.array([r.gauss(0, .16), r.gauss(0, .10), .10]); d = d / np.linalg.norm(d); q.append(q[-1] + d * L / 4)
            o = tube(q, np.linspace(w, w * .72, 5), m, 8); o.parent = root; b = ball(m, q[-1], w * .8, 2); b.parent = root
            if k:
                for _ in range(3 if k > 1 else 2): grow(q[-1], d + np.array([r.gauss(0, .6), r.gauss(0, .3), .15]), L * .74, w * .72, k - 1)
        for _ in range(4): grow((0, 0, 0), np.array([r.gauss(0, .5), r.gauss(0, .25), 1.0]), h * .42, h * .075, 2)
        S.append((root, r.uniform(0, 6)))
    for x, y, s in ((-4.6, 3, 2.7), (4.9, 4, 3.1), (-3.4, -2.5, 1.5), (3.6, -3, 1.7), (0.3, 9, 2.4)):
        rock(x, y, s)
        for _ in range(7): a = r.uniform(0, TAU); d = r.uniform(.1, .95) * s; branch(x + d * math.cos(a) * 1.1, y + d * math.sin(a) * .7 - .2, s * (1.1 - .55 * d / s), r.uniform(1.3, 2.4) * (.6 + .16 * s), r.choice(kinds))
        for _ in range(4): a = r.uniform(0, TAU); ball(soft(r.choice(kinds), .7, .15, 6), (x + s * 1.1 * math.cos(a), y - .5 * s, s * .35), r.uniform(.4, .8), 4, .10, r.randint(1, 9))
    fm, stripe, dark = plain('#ff7a12', .35), plain('#fff4e4', .35), plain('#201820', .3); fish = []
    for k in range(38):
        e = bpy.data.objects.new('fish', None); bpy.context.collection.objects.link(e); P = [ball(fm, (0, 0, 0), (.50, .15, .29), 3), ball(stripe, (.13, 0, 0), (.085, .152, .285), 3), mesh('tail', [(-.42, 0, 0), (-.82, .03, .30), (-.70, 0, 0), (-.82, -.03, -.30)], [(0, 1, 2, 3)], fm), mesh('fin', [(.15, 0, .24), (-.05, 0, .50), (-.35, 0, .40), (-.30, 0, .15)], [(0, 1, 2, 3)], fm)] + [ball(dark, (.34, y, .06), .045, 2) for y in (.10, -.10)]
        for p in P: p.parent = e
        fish.append((e, r.uniform(0, TAU), r.uniform(2.6, 4.4), r.gauss(0, 1.5), r.uniform(1.05, 1.7)))
    def step(t):
        for e, a, d, z, s in fish: q = a + .42 * t; e.location = (d * math.cos(q), 2.5 + d * .8 * math.sin(q), 9.0 + z + .15 * math.sin(3 * t + a * 5)); e.rotation_euler = (0, 0, q + math.pi / 2 + .16 * math.sin(9 * t + a * 7)); e.scale = (s,) * 3
        for o, a in S: o.rotation_euler[1] = .06 * (math.sin(1.6 * t + a) - math.sin(a))
    return step, ((0, -22, 5.6), (0, 0, 7.4), 9.4)


TWIN = {'day': dict(sky=((0, '#a8ecff'), (.45, '#3fb8ff'), (1, '#1a72ee')), grass='#3fb22e', far='#1f9a6a', roof='#ef3b2c', wall='#fff3da', wheat='#ffd21f', cloud='#ffffff', tree='#22902c', sail='#fff6e2'),
        'dusk': dict(sky=((0, '#ffb52a'), (.45, '#ff7a30'), (1, '#f0436a')), grass='#8a3fc4', far='#b03fae', roof='#2a66e8', wall='#ffb46a', wheat='#4a62e6', cloud='#ff9a86', tree='#5a37c0', sail='#ffc890')}


def twin(job, r):
    """Half of a picture that is two times over: a mill on a hill. The other half is the same half in the mirror; only the colours you stared at differ."""
    P = TWIN[job['look']]; backdrop(120, P['sky'], 6, 66); light('#ffffff', .85); sun(toward((-35, 44)), 3.6, '#fff6e6', 2)
    f = lambda X, Y: 1.9 * np.exp(-((X - .6) / 4.2) ** 2 - ((Y - 9) / 5) ** 2) + .12 * np.sin(X * 1.1) - .02 * np.clip(-Y, 0, 9); ground(f, -14, 14, -14, 34, 100, 120, soft(P['grass'], .95, .12, 1.2))
    ground(lambda X, Y: 7 * (.6 + .4 * np.sin(X * .16 + 1.2)) * np.exp(-((Y - 60) / 9) ** 2) - .5, -50, 50, 40, 78, 100, 30, soft(P['far'], .95)); M = (.5, 9, 1.7); lathe([(1.5, 0), (1.05, 4.6)], plain(P['wall'], .6), 8, M); lathe([(1.35, 4.55), (1.2, 5.1), (.75, 5.9), (.06, 6.4)], plain(P['roof'], .5), 32, M)
    dk = plain('#3a2c2c'); box((.62, .3, 1.15), (M[0], M[1] - 1.36, M[2] + .55), dk, .05); box((.42, .3, .5), (M[0], M[1] - 1.22, M[2] + 2.5), dk, .05); hub = bpy.data.objects.new('hub', None); bpy.context.collection.objects.link(hub); hub.location = (M[0], M[1] - 1.75, M[2] + 4.75); q = ball(dk, (0, 0, 0), .24); q.parent = hub
    for k in range(4):
        arm = bpy.data.objects.new('arm', None); bpy.context.collection.objects.link(arm); arm.parent = hub; arm.rotation_euler[1] = k * TAU / 4 + .5
        for o in [box((.09, .07, 3.5), (0, 0, 1.8), dk, .01), box((.68, .03, 2.7), (.38, -.02, 2.1), plain(P['sail'], .8), .01)] + [box((.72, .06, .05), (.38, -.04, .8 + .44 * j), dk, .008) for j in range(7)]: o.parent = arm
    hub.scale = (.74,) * 3; T = []
    for x, y, s in ((-2.6, 6, 1.1), (3.0, 12, 1.2), (-3.1, 14, 1.0)):
        z = float(f(x, y)); tube([(x, y, z - .2), (x, y, z + 1.5 * s)], .14 * s, dk); m = soft(P['tree'], .85, .16, 4); e = bpy.data.objects.new('tree', None); bpy.context.collection.objects.link(e); e.location = (x, y, z + 1.2 * s); T.append((e, x))
        for _ in range(9): o = ball(m, (r.gauss(0, .5) * s, r.gauss(0, .4) * s, r.uniform(.2, 2.0) * s), r.uniform(.55, .85) * s, 3, .16, r.randint(1, 4)); o.parent = e
    wm = plain(P['wheat'], .7); W_ = []
    for _ in range(620):
        x, y = r.uniform(-3, 3), r.uniform(-9.5, -3.5); h = r.uniform(.8, 1.35); o = tube([(0, 0, -.1), (.03, 0, h)], [.022, .014], wm, 5); o.location = (x, y, float(f(x, y))); q = ball(wm, (.03, 0, h), (.07, .07, .22), 2); q.parent = o; W_.append((o, x + .4 * y))
    c = plain(P['cloud'], .9); C = [cloud(c, x, 110, z, s, r) for x, z, s in ((-8, 58, 4.6), (9, 45, 3.8), (-5, 33, 2.6))]; at = [o.location[0] for o in C]
    def step(t):
        hub.rotation_euler[1] = 1.15 * t
        for o, a in W_: o.rotation_euler[1] = .20 * (math.sin(2.2 * t + a) - math.sin(a)) + .05
        for e, a in T: e.rotation_euler[1] = .035 * (math.sin(1.7 * t + a) - math.sin(a))
        for o, x in zip(C, at): o.location[0] = x + .5 * t
    return step, ((0, -18, 4.0), (0, 0, 5.6), 3.9)


PLACES = {'lagoon': lagoon, 'carousel': carousel, 'reef': reef, 'twin': twin}

if __name__ == '__main__':
    with open(sys.argv[1]) as fh: job = json.load(fh)
    s = start(tuple(job['res']), 16, job.get('exposure', 0.0), 'None', 'Standard'); s.cycles.max_bounces = 4; s.cycles.diffuse_bounces = 2      # Standard: AgX greys strong colours, and the colours are the point
    step, (eye, at, wide) = PLACES[job['place']](job, random.Random(job['seed'])); Camera().look(eye, at, wide, blur=.004); tot = 0
    for name, t, scale, samples in job['shots']:
        step(t); s.render.resolution_percentage = scale; dt = shoot(os.path.join(job['out'], name + '.png'), samples=samples); tot += dt; print('%s %.1fs' % (name, dt), flush=True)
    print('total %.0f s for %d' % (tot, len(job['shots'])), flush=True)
