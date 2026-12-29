"""What's really inside popping candy? What happens, by the second, drawn with Blender (Cycles). python studio/whats/candy_film.py A-B DIR [--scale 100] [--spp 12]   (or --frames 0,40,90 DIR)
Every cut is a cut: the knife goes through on a beat, the half in front falls away, the camera goes into the fresh face and comes out one size down.
Film second 0 is 54.70 s of Subway Maintenance; 90 beats a minute; the drop is 61.45 on the record."""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
REC, FPS, N = 54.70, 30, 396; DUR = N / FPS; bt = lambda s: s - REC
CUTS = [bt(55.45), bt(56.783), bt(58.116), bt(60.116), bt(61.45)]; DROP = CUTS[4]          # cuts 1 to 5
SWAP = .47                                                   # after a cut: so long until we are one size down
WILD, SUGAR, GAS, ATOM, CORE, PROTON, DARK, HOME = bt(63.45), bt(64.116), bt(64.783), bt(65.45), bt(66.116), bt(66.45), bt(66.783), bt(67.48)
HITS = [bt(61.45), bt(61.95), bt(62.45), bt(62.95)]
sm = lambda a, b, t: (lambda k: k * k * (3 - 2 * k))(min(1., max(0., (t - a) / (b - a)))); mix = lambda a, b, k: a + (b - a) * k
out3 = lambda a, b, t: 1 - (1 - min(1., max(0., (t - a) / (b - a)))) ** 3


def count(t):
    """how many cuts have been made"""
    n = sum(t >= c for c in CUTS)
    if t < WILD: return n
    if t < SUGAR: return int(mix(5, 22, (t - WILD) / (SUGAR - WILD)))
    if t < GAS: return 22
    if t < ATOM: return 24
    if t < CORE: return int(mix(25, 40, sm(ATOM + .12, CORE - .02, t)))
    if t < PROTON: return 40
    if t < DARK: return 41
    return int(mix(41, 56, min(1, (t - DARK) / .2)))
def says(t):
    """the plain label"""
    if t < CUTS[1]: return 'one grain' if t < CUTS[0] else 'half a grain'
    for a, w in ((DARK, 'what is in here'), (PROTON, 'a proton'), (CORE, "a carbon atom's core"), (ATOM + .14, 'then 15 cuts of almost nothing'), (ATOM, 'a carbon atom, and then...'), (GAS, 'the gas: one CO2 molecule'), (SUGAR, 'a sugar molecule'), (WILD, 'just sugar, all the way down'), (DROP, "that's the pop"), (CUTS[3], 'gas, pushed in at 50x air pressure'), (CUTS[2], 'full of bubbles')):
        if t >= a: return w
    return 'sugar, but it is a glass'


def main():
    import bpy, mathutils
    from whats import kit as K
    a = sys.argv[1:]; opt = lambda k, d: int(a[a.index(k) + 1]) if k in a else d; scale, spp = opt('--scale', 100), opt('--spp', 12)
    if a[0] == '--frames': F, D = [int(x) for x in a[1].split(',')], a[2]
    else: x, y = a[0].split('-'); F, D = list(range(int(x), min(int(y), N))), a[1]
    if '--skip' in a: F = [f for f in F if not (os.path.exists(os.path.join(D, '%05d.png' % f)) and os.path.getsize(os.path.join(D, '%05d.png' % f)) > 1000)]          # start again where it stopped
    os.makedirs(D, exist_ok=True); bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'; V = mathutils.Vector; Q = mathutils.Quaternion; unit, rgb = K.unit, K.rgb; AZ = K.AZ; H = 1.2; shot = [None]; made = {}

    class Shot:
        """a room, its things, and pose(t)"""
        def __init__(s, col, board, prev, t0, k=1.1, extra=None, dark=1., rest=3.0):
            s.sc = K.setup(scale, spp); r = s.sc.render; r.use_motion_blur = True; r.motion_blur_shutter = .5; r.motion_blur_position = 'START'; r.use_persistent_data = True; r.image_settings.file_format = 'PNG'; c = s.sc.cycles; c.use_adaptive_sampling = False; c.max_bounces = 10; c.transmission_bounces = 10; c.seed = 7
            try: c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'
            except Exception: pass
            K.rng = np.random.default_rng(5); K.stage(col, board, dark); K.lamps(k)
            if extra: K.lamp(*extra)
            s.mv = []; s.t0 = t0; s.col, s.prev = rgb(col), rgb(prev) if prev else rgb(col); wall = [m for m in bpy.data.materials if m.name.startswith('wall')][0]; s.wall = wall.node_tree.nodes['Principled BSDF'].inputs['Base Color']; s.sky = s.sc.world.node_tree.nodes['Background'].inputs[0]
            K.camera(2.); s.cam = s.sc.camera; s.cam.rotation_mode = 'QUATERNION'; s.mv.append(s.cam); s.knife = K.knife(rest); [setattr(q.data, 'energy', q.data.energy * .6) for q in bpy.data.objects if q.type == 'LIGHT' and abs(q.data.size - 3.2) < 1e-4 and rest > 2.8]; s.knife.rotation_mode = 'QUATERNION'; s.mv.append(s.knife)
        def add(s, *o):
            for q in o: q.rotation_mode = 'QUATERNION'; s.mv.append(q)
            return o[0] if len(o) == 1 else o
        def look(s, at, d, az=AZ, el=.36, fov=31., roll=0.):
            at = np.asarray(at, float); e = at + d * np.array([np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)]); e[2] = max(e[2], .12); q = (V(at) - V(e)).to_track_quat('-Z', 'Y'); s.cam.location = e; s.cam.rotation_quaternion = q @ Q((0, 0, 1), roll); s.cam.data.angle = np.radians(fov); s.cam.data.dof.focus_distance = max(.6, d - 1.); s.cam.data.dof.aperture_fstop = 6.5
        def paint(s, t):
            k = sm(0, .22, t - s.t0); c = [mix(p, q, k) for p, q in zip(s.prev, s.col)]; s.wall.default_value = (*c[:3], 1); s.sky.default_value = (*[.45 * x + .55 for x in c[:3]], 1)
        def chop(s, t, cuts, hr, yaw=0., leave=True):
            """the knife: waits, lifts, falls on the cut, is pulled out and up"""
            z = hr + .04 * np.sin(t * 5.); y = -7. * (1 - out3(s.t0 + .06, s.t0 + .46, t)) * (s.t0 > 0); til = -.10          # it comes from the side its handle is on, and goes back that way: never across the words
            for tc in cuts:
                u = t - tc
                if -.30 < u <= 0: z = mix(hr + .16 * sm(-.30, -.12, u), .03, max(0, (u + .10) / .10) ** 1.6)
                elif u > 0: z = mix(.03, .5, sm(.10, .4, u)); y = -8. * sm(.09, .42, u) ** 1.3
                if -.30 < u < .4: til = -.10 * min(1., z / hr)
            s.knife.location = (0, -.15 + y, z); s.knife.rotation_quaternion = Q((0, 0, 1), yaw) @ Q((1, 0, 0), til)

    def tip(u, h):
        """the half in front loses its hold: tips over its lower edge, slides, drops off the board -> turn, shift (about a middle at height h)"""
        th = min(1.9, .5 * u + 5.2 * u * u); q = Q((0, 1, 0), -th); p = V((-h, 0, -h)); m = V((0, 0, h)) + p - q @ p + V((-.05 - .7 * u - 3.4 * u * u, -.35 * u, -7. * max(0, u - .42) ** 2)); return q, m
    def dive(s, t, tc, base, face):
        """in and out: comes out of the last face, stands (never still), goes into the next one"""
        at, d, az, el = base; at = np.asarray(at, float); near = (np.asarray(face, float), 2.75, -1.38, .20); u = t - s.t0; at = at + [0, 0, 0]; d = d - .30 * u; az = az + .11 * u
        if s.t0 > 0: k = 1 - out3(0, .42, u); at, d, az, el = [mix(x, y, k) for x, y in zip((at, d, az, el), near)]
        if tc is not None: k = max(0., min(1., (t - tc - .12) / (SWAP - .12))) ** 2.3; at, d, az, el = [mix(x, y, k) for x, y in zip((at, d, az, el), near)]; b = np.exp(-max(0, t - tc) / .07) * (t >= tc); d -= .20 * b; at = at + [0, 0, .035 * b * np.sin((t - tc) * 90)]
        s.look(at, d, az, el)

    def grain_f(seed, holes):
        g = np.random.default_rng(seed); N_ = unit(g.normal(size=(17, 3))); D_ = g.uniform(.70, 1.0, 17); P = [(unit(g.normal(size=3)) * g.uniform(.2, .86), g.uniform(.07, .19)) for _ in range(holes)]; e = g.uniform(-3, 3, 3)
        def f(p): d = (p @ N_.T.astype('f4') - D_.astype('f4')); k = .035; d = k * np.log(np.exp(np.clip(d / k, -60, 60)).sum(-1)); d = d + .010 * K.nz(p, 9., seed); return np.maximum.reduce([d] + [q - np.linalg.norm(p - np.asarray(a_, 'f4'), axis=-1) for a_, q in P])
        return f, mathutils.Euler(tuple(e)).to_quaternion()
    def small(s, ms):
        for i, (x, y, z) in enumerate(((-1.75, -.55, .26), (-1.25, -1.45, .20), (1.35, -1.35, .24), (1.95, -.35, .30), (.15, -2.0, .17), (-2.1, .5, .22), (1.2, 1.7, .28), (-.6, -1.75, .13), (.75, -1.8, .12))): K.grain((x, y, z * .72), z, ms[i % 4], 20 + i, 3)

    # ---- the shots -------------------------------------------------------------------------------------------------
    def grain_shot(home=False):
        s = Shot('#ff9a3c', '#fff2dc', '#141031' if home else None, HOME if home else 0., 1.1, rest=2.72); m = K.candy_glass('#ff2f7d', .05, .85); f, q0 = grain_f(4, 16); R = np.array(q0.to_matrix()); nl = (R.T @ np.array([1., 0, 0])).astype('f4'); box_ = ((-1.2,) * 3, (1.2,) * 3, .022); W = s.add(K.carve('whole', f, *box_, m)); W.scale = (1.3,) * 3
        if not home: L_ = s.add(K.carve('left', lambda p: np.maximum(f(p), p @ nl + .012), *box_, m)); R_ = s.add(K.carve('right', lambda p: np.maximum(f(p), .012 - p @ nl), *box_, m)); L_.scale = R_.scale = (1.3,) * 3
        small(s, [m, K.candy_glass('#8a35ff', .05, 1.6), K.candy_glass('#19b8ff', .05, 1.6), K.candy_glass('#a5e000', .05, 1.6)]); c = V((0, 0, 1.18)); tc = CUTS[0]
        def pose(t):
            if home:                                           # out of the dark: it is the grain again
                k = min(1., (t - HOME) / (DUR - HOME - .02)); e = 1 - (1 - k) ** 3 * np.cos(k * 5.); W.scale = (1.3 * max(.004, e),) * 3; W.location = c * 1.; W.rotation_quaternion = Q((0, 0, 1), -5. * (1 - k) ** 2) @ q0; s.look((0, 0, 2.0), 11.2 + 4. * (1 - out3(HOME, DUR - .02, t)), AZ); s.knife.location = (0, -.15, 2.72); s.knife.rotation_quaternion = Q((1, 0, 0), -.10); s.paint(t); return
            u = t - tc; W.location = c; W.rotation_quaternion = q0; W.hide_render = u >= 0; L_.hide_render = R_.hide_render = u < 0; q, mv = tip(max(0, u), 1.05); L_.rotation_quaternion = q @ q0; L_.location = mv - V((0, 0, 1.05)) + c; R_.rotation_quaternion = q0; R_.location = c + V((.05 * sm(0, .1, u), 0, 0)); dive(s, t, tc, ((0, 0, 2.0), 11.2, AZ, .36), (0, 0, 1.25)); s.chop(t, [tc], 2.72); s.paint(t)
        s.pose = pose; return s

    def cube_shot(col, board, prev, i, P, dens, base, k=1.25):
        """a cube of the candy: whole, then two halves"""
        t0 = CUTS[i - 1] + SWAP; tc = CUTS[i]; s = Shot(col, board, prev, t0, k, ((1.2, 2.8, 1.6), (0, 0, 1.2), 170, 1.8, (1., .80, .86))); m = K.candy_glass('#ff1f74', .03, dens); f = lambda p: np.maximum.reduce([K.rbox(p, (H, H, H), .07)] + [q - np.linalg.norm(p - np.asarray(a_, 'f4'), axis=-1) for a_, q in P]); b = ((-1.27,) * 3, (1.27,) * 3, .018); W = s.add(K.carve('whole', f, *b, m)); L_ = s.add(K.carve('left', lambda p: K.smax(f(p), p[..., 0] + .012, .02), *b, m)); R_ = s.add(K.carve('right', lambda p: K.smax(f(p), .012 - p[..., 0], .02), *b, m)); c = V((0, 0, H))
        def pose(t):
            u = t - tc; W.location = c; W.hide_render = u >= 0; L_.hide_render = R_.hide_render = u < 0; q, mv = tip(max(0, u), H); L_.rotation_quaternion = q; L_.location = mv; R_.location = c + V((.06 * sm(0, .1, u), 0, 0)); dive(s, t, tc, base, (0, 0, H)); s.chop(t, [tc], 3.0); s.paint(t)
        s.pose = pose; return s

    def co2(name, k, red, blk, seg=32):
        VV, FF = K._sphere(seg); n = len(VV); X = np.concatenate([VV * k * .86, VV * k * .80 + [k * 1.18, 0, 0], VV * k * .80 - [k * 1.18, 0, 0]]); o = K.mesh(name, X, np.concatenate([FF + i * n for i in range(3)]), [blk, red]); o.data.polygons.foreach_set('material_index', np.repeat([0, 1, 1], len(FF)).astype('i4')); return o
    def paints(): return K.mat('O', '#ff4030', .14, **{'Coat Weight': .9}), K.mat('C', '#262b38', .18, **{'Coat Weight': .9}), K.mat('H', '#fff6ea', .16, **{'Coat Weight': .9})

    def burst():
        """one bubble. The knife opens it on the drop, and what was pushed in comes out, on every hit"""
        t0 = CUTS[3] + SWAP; s = Shot('#5b45ff', '#efeaff', '#12a594', t0, 1.1, ((1.3, 2.4, 2.6), (0, 0, 1.2), 90, 1., (1., .7, .85))); g = np.random.default_rng(8); C = np.array([.0, -.08, .06], 'f4'); R = .93; m = K.candy_glass('#ff2f7d', .03, .75); tiny = [((.90, .80, -.85), .17), ((.86, -.92, -.88), .14), ((-.92, .86, -.80), .16), ((-.95, -.90, .92), .13), ((.92, .9, .92), .13)]
        f = lambda p: np.maximum.reduce([K.rbox(p, (H, H, H), .07), R - np.linalg.norm(p - C, axis=-1)] + [q - np.linalg.norm(p - np.float32(a_), axis=-1) for a_, q in tiny]); b = ((-1.27,) * 3, (1.27,) * 3, .02); W = s.add(K.carve('whole', f, *b, m)); R_ = s.add(K.carve('right', lambda p: K.smax(f(p), .012 - p[..., 0], .02), *b, m)); c = V((0, 0, H))
        S = np.concatenate([g.uniform((-H, -H, -H), (-.05, H, H), (9, 3))]).astype('f4'); parts = []
        for i in range(9):                                     # the half in front breaks into nine
            other = np.delete(S, i, 0); fs = lambda p, a_=S[i], o_=other: np.maximum.reduce([f(p), p[..., 0] + .012] + [((p - (a_ + x) / 2) @ unit(x - a_).astype('f4')) + .008 for x in o_])
            try: o = s.add(K.carve('shard%d' % i, fs, (-1.27,) * 3, (.05, 1.27, 1.27), .028, m)); parts.append((o, S[i].copy(), g.normal(size=3), g.uniform(2., 5.)))
            except ValueError: pass
        red, blk, _ = paints(); proto = co2('co2', .125, red, blk); proto.hide_render = True; mol = []; tries = 0
        while len(mol) < 96 and tries < 60000:
            tries += 1; p = unit(g.normal(size=3)) * (R - .19) * g.random() ** .34
            if any(np.linalg.norm(p - q[1]) < .245 for q in mol): 
                continue
            o = proto.copy(); s.sc.collection.objects.link(o); o.hide_render = False; s.add(o); mol.append((o, p, unit(g.normal(size=3)), g.uniform(0, 6.28, 3), g.uniform(.6, 1.) , g.normal(size=3)))
        order = sorted(range(len(mol)), key=lambda i: mol[i][1][0] + .3 * g.random()); when = {j: HITS[min(3, i * 4 // len(mol))] + .10 * g.random() * (i * 4 // len(mol) > 0) for i, j in enumerate(order)}; out = unit(np.array([-.80, -.22, .56])); print('molecules', len(mol), 'pieces', len(parts), flush=True)
        def pose(t):
            u = t - DROP; W.location = c; W.hide_render = u >= 0; R_.hide_render = u < 0; hit = max([np.exp(-(t - h) / .09) for h in HITS if t >= h] or [0.]); R_.location = c + V((.06 * sm(0, .08, u) + .05 * hit, 0, .03 * hit)); shake = .012 + .05 * sm(DROP - .55, DROP, t)
            for o, a_, ax, w in parts: o.hide_render = u < 0; v = unit(a_ * [1.3, 1., 1.] + [-.5, -.1, .35]); k = (1 - np.exp(-1.5 * max(0, u))) / 1.5; o.location = c + V(v * (7.5 * k)) + V((-1.2 * k, 0, -4.2 * max(0, u) ** 2 + 1.0 * k)); q = Q(V(ax).normalized(), w * 1.6 * max(0, u)); o.rotation_quaternion = q; o.location += V(a_) - q @ V(a_)
            for j, (o, p, ax, ph, sp, tw) in enumerate(mol):
                w = t - when[j]; b_ = p + shake * np.array([np.sin(t * 31 + ph[0]), np.sin(t * 27 + ph[1]), np.sin(t * 35 + ph[2])])
                if w > 0: v = unit(out + .42 * unit(p) + .20 * tw); k = (1 - np.exp(-2.6 * w)) / 2.6; b_ = b_ + v * k * (7.2 + 3. * sp) + np.array([-.25 * w, 0, -.35 * w * w]); 
                o.location = V(C + b_) + c; o.rotation_quaternion = Q(V(ax), ph[0] + t * (2.2 + 3 * sp * (w > 0))); o.hide_render = bool(b_[2] + H + C[2] < .05)
            s.chop(t, [DROP], 3.05, leave=False); s.knife.location.x -= 0; base = ((0, 0, 2.1), 12.8, AZ, .36); dive(s, t, None, base, (0, 0, H)); near = out3(DROP - .1, DROP + .3, t); s.look(np.array([-.12 * near, 0, 2.1 - .22 * near]) + [0, 0, .03 * hit * np.sin(t * 80)], mix(12.8, 2.75, (1 - out3(0, .42, t - t0))) - 1.5 * near - .28 * hit + .25 * u * near - 3.6 * max(0, (t - WILD + .16) / .16) ** 2, mix(AZ - .10 * near + .05 * u * near, -1.38, 1 - out3(0, .42, t - t0)), mix(.36, .20, 1 - out3(0, .42, t - t0))); s.paint(t)
        s.pose = pose; return s

    def wild():
        """the cuts from 6 on, in one beat: clear sugar, a slice off at every stroke"""
        s = Shot('#ff5fa0', '#ffeaf2', '#5b45ff', WILD, .95); m = K.candy_glass('#ff1f74', .03, .34); n = 2; dt = (SUGAR - WILD) / n; A = s.add(K.box((0, 0, H), (H, H, H), m, .07)); X = s.add(*[K.box((0, 0, H), (H * .5, H, H), m, .07) for _ in range(3)])
        def pose(t):
            i = int((t - WILD) / dt); u = (t - WILD) - i * dt; e = out3(.02, dt, u); a_ = mix(0., -H, e); w = (H - a_) / 2; A.location = ((a_ + H) / 2, 0, H); A.scale = (w / H, 1, 1)
            for j, o in enumerate(X):
                k = i - (i - j) % 3; v = (t - WILD) - k * dt; o.hide_render = k < 0 or v < .015; q, mv = tip(min(max(0, v) * 1.3, .9), H); o.rotation_quaternion = q; o.location = mv + q @ V((-H / 2, 0, 0)) - V((1.5 * max(v, 0), 0, 0))
            z = 2.75 * abs(np.sin(np.pi * u / dt)) ** .7 + .04; s.knife.location = (0, -.15, z); s.knife.rotation_quaternion = Q((1, 0, 0), -.10 * z / 2.75); k = 1 - out3(0, .2, t - WILD); e2 = max(0, (t - SUGAR + .14) / .14) ** 2; s.look((0, 0, mix(2.05, 1.7, max(k, e2))), mix(mix(12.2, 9.0, k), 8.4, e2), mix(AZ, -.9, max(k * .4, e2))); s.paint(t)
        s.pose = pose; return s

    def sugar():
        """sucrose, its true shape (sucrose.json); the knife goes through the bridge between its two halves"""
        s = Shot('#ffa01f', '#fff4e0', '#ff5fa0', SUGAR, 1.); d = json.load(open(os.path.join(HERE, 'sucrose.json'))); X = np.array(d['xyz']) * .27; side = np.array(d['side']); red, blk, wht = paints(); stick = K.mat('stick', '#cfc6b4', .3, **{'Coat Weight': .5}); G = [bpy.data.objects.new('g%d' % i, None) for i in range(3)]; [s.sc.collection.objects.link(o) for o in G]; s.add(*G); rad = dict(C=.215, O=.225, H=.145); M_ = dict(C=blk, O=red, H=wht)
        for e, p, i in zip(d['el'], X, side): K.ball(p, rad[e], M_[e], 48).parent = G[i]
        for a_, b in d['bonds']:
            i = side[a_] if side[a_] == side[b] else max(side[a_], side[b]); K.rod(X[a_], X[b], .062, stick).parent = G[i]
        first = 1 if X[side == 1, 0].mean() < 0 else 2; tc = GAS - .20
        def pose(t):
            u = t - tc; k = out3(SUGAR, SUGAR + .30, t); q = Q((0, 0, 1), .30 + .5 * (t - SUGAR)) @ Q((1, 0, 0), .35); c = V((0, 0, 1.45 + .05 * np.sin(t * 7)))
            for i, o in enumerate(G):
                o.rotation_quaternion = q; o.location = c; o.scale = (mix(.35, 1., k),) * 3
                if u > 0: v = -1. if i == first else 1. if i else 0.; o.location = c + V((v * (1.1 * u + 9 * u * u), 0, .8 * u * (i > 0) - 5 * u * u * (i > 0))); o.rotation_quaternion = Q((0, 1, 0), v * 5 * u) @ q
            s.chop(t, [tc], 2.95, leave=False); s.look((0, 0, 1.95 - .3 * max(0, u)), 11.6 - .5 * (t - SUGAR) - 25 * max(0, u) ** 2, AZ); s.paint(t)
        s.pose = pose; return s

    def gas():
        s = Shot('#18b59c', '#eafff8', '#ffb21f', GAS, 1.); red, blk, _ = paints(); P = [s.add(K.ball((0, 0, 0), r_, m_, 128)) for r_, m_ in ((.80, blk), (.74, red), (.74, red))]; tc = ATOM - .18
        def pose(t):
            u = max(0, t - tc); k = out3(GAS, GAS + .28, t); st = .10 * np.sin((t - GAS) * 19) * (1 - .3 * k); ax = np.array([np.cos(.25 + .5 * (t - GAS)), np.sin(.25 + .5 * (t - GAS)), .10]); c = np.array([0, 0, 1.42])          # it rings: both ends in and out
            for o, v, r_ in zip(P, (0, -1, 1), (.80, .74, .74)): o.location = V(c + ax * v * (1.09 + st) * mix(.5, 1, k) + (np.array([v * 14 * u * u + v * 1.2 * u, 0, -3 * u * u]) if u else 0)); o.scale = np.array([r_] * 3) * mix(.4, 1., k) * (1.0 if v else 1 + 26 * u * u)
            s.chop(t, [tc], 2.95, leave=False); s.look((0, 0, mix(1.95, 1.42, min(1, u / .18))), 11.8 - .6 * (t - GAS) - 40 * u * u, AZ); s.paint(t)
        s.pose = pose; return s

    def atom():
        """down through the cloud: every speck is as far in as it is small, so the fall never ends, until the core is there"""
        s = Shot('#1a1446', None, '#262b38', ATOM, .5, dark=.35); s.knife.hide_render = True; g = np.random.default_rng(3); n = 2600; r_ = np.exp(g.uniform(np.log(2e-5), np.log(3.2), n)); P = unit(g.normal(size=(n, 3))) * r_[:, None]; import bmesh; b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=2, radius=1.); b.verts.ensure_lookup_table(); VV = np.array([v.co[:] for v in b.verts]); FF = np.array([[v.index for v in f.verts] for f in b.faces]); b.free(); m = K.mat('speck', '#8fb4ff', .4, **{'Emission Color': rgb('#7fa8ff'), 'Emission Strength': 1.6}); X = (VV[None] * (r_ * g.uniform(.008, .022, n))[:, None, None] + P[:, None]).reshape(-1, 3); cloud = s.add(K.mesh('cloud', X, (FF[None] + len(VV) * np.arange(n)[:, None, None]).reshape(-1, 3), m)); core = nucleons(s, 12); S1 = 3.3e4
        def pose(t):
            k = sm(ATOM + .04, CORE, t); z = np.exp(np.log(S1) * k); cloud.scale = (z,) * 3; cloud.location = (0, 0, 1.4); cloud.rotation_quaternion = Q((0, 0, 1), .5 * (t - ATOM)); stir(core, t, (0, 0, 1.4), z / S1 * 1.0); s.look((0, 0, 1.75), 11., AZ); s.paint(t)
        s.pose = pose; return s
    def nucleons(s, n):
        g = np.random.default_rng(2); a_, b = K.mat('p', '#ff4a36', .14, **{'Coat Weight': 1.}), K.mat('n', '#dfe6f5', .14, **{'Coat Weight': 1.}); X = g.normal(size=(n, 3)) * .5
        for _ in range(900):
            d = X[:, None] - X[None]; q = np.linalg.norm(d, axis=-1) + np.eye(n) * 9; push = np.clip(.80 - q, 0, 1); X = X + .35 * (d / q[..., None] * push[..., None]).sum(1) - .02 * X
        return [(s.add(K.ball((0, 0, 0), .46, a_ if i % 2 else b, 64)), x, g.uniform(0, 6, 3)) for i, x in enumerate(X - X.mean(0))]
    def stir(L_, t, c, k): 
        for o, x, ph in L_: o.location = V(c) + V((x + .035 * np.sin(t * 38 + ph)) * k); o.scale = (.46 * max(k, 1e-5),) * 3
    def core():
        s = Shot('#e8412f', '#fff0ec', '#1a1446', CORE, 1.); L_ = nucleons(s, 12); tc = PROTON - .10
        def pose(t):
            u = max(0, t - tc); stir(L_, t, (0, 0, 1.4), 1.)
            for o, x, _ in L_:
                if u: v = unit(x + [-.2, 0, .1]); keep = o is L_[3][0]; o.location = V(np.array(o.location) * (1. if not keep else 0) + (v * (14 * u) if not keep else mix(np.array([0, 0, 1.4]) + x, np.array([0, 0, 1.4]), u / .10)))
            s.chop(t, [tc], 2.95, leave=False); k = out3(CORE, CORE + .16, t); s.look((0, 0, mix(1.4, 1.95, k)), mix(9.5, 11.4, k) - 30 * u * u, AZ); s.paint(t)
        s.pose = pose; return s
    def proton():
        s = Shot('#8b2ff0', '#f5ecff', '#e8412f', PROTON, 1.); o = s.add(K.ball((0, 0, 0), 1., K.mat('p', '#ff4a36', .12, **{'Coat Weight': 1.}), 128)); tc = DARK - .02
        def pose(t): w = t - PROTON; k = 1.05 * (1 + .10 * np.exp(-w * 9) * np.sin(w * 40)); o.scale = (k, k, k * (1 - .08 * np.exp(-w * 9) * np.sin(w * 40))); o.location = (0, 0, 1.35); s.chop(t, [tc], 2.8, leave=False); s.look((0, 0, 1.95), 11.2 - .8 * w, AZ); s.paint(t)
        s.pose = pose; return s
    def dark():
        """nobody has seen further: a light, and a knife with nothing left to cut"""
        s = Shot('#141031', '#2b2458', '#8b2ff0', DARK, .42, dark=.5); o = s.add(K.ball((0, 0, 0), 1., K.mat('light', '#ffffff', .4, **{'Emission Color': rgb('#fff0c0'), 'Emission Strength': 14.}), 48)); l = bpy.data.lights.new('l', 'POINT'); l.energy = 60; l.shadow_soft_size = .1; l.color = (1., .85, .6); q = bpy.data.objects.new('l', l); s.sc.collection.objects.link(q); s.add(q)
        def pose(t):
            w = t - DARK; p = V((0, 0, 1.25 + .05 * np.sin(w * 9))); r_ = .075 * (1 + .25 * np.sin(w * 16)) * (1 + 3 * np.exp(-w * 16)); o.scale = (r_,) * 3; o.location = p; q.location = p; j = .22 * sm(.12, .3, w) - .22 * sm(.42, .6, w); s.knife.location = (.25 * j, -.15, mix(.6, 2.55, out3(0, .22, w)) - .25 * j); s.knife.rotation_quaternion = Q((0, 1, 0), .5 * j) @ Q((1, 0, 0), -.10 + .2 * j); s.look((0, 0, 1.95), 11.2 - .7 * w, AZ); s.paint(t)
        s.pose = pose; return s

    def small_bubbles(n, lo, hi, seed): K.rng = np.random.default_rng(seed); return K.pack(n, lo, hi, 1.2, 1.08)
    B2 = ((0, 0, 2.15), 12.8, AZ, .36)
    plan = [(0., lambda: grain_shot()), (CUTS[0] + SWAP, lambda: cube_shot('#ff5f86', '#fff0f4', '#ff9a3c', 1, small_bubbles(34, .10, .17, 21), .95, B2)), (CUTS[1] + SWAP, lambda: cube_shot('#2f8dff', '#eaf4ff', '#ff5f86', 2, small_bubbles(20, .16, .33, 22), .9, B2)), (CUTS[2] + SWAP, lambda: cube_shot('#12a594', '#eafff8', '#2f8dff', 3, small_bubbles(11, .26, .60, 5), .85, B2)), (CUTS[3] + SWAP, burst), (WILD, wild), (SUGAR, sugar), (GAS, gas), (ATOM, atom), (CORE, core), (PROTON, proton), (DARK, dark), (HOME, lambda: grain_shot(True))]
    def key(s, f):
        for o in s.mv: o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f); o.keyframe_insert('scale', frame=f)
    for f in F:
        t = f / FPS; i = max(j for j, (a_, _) in enumerate(plan) if a_ <= t + 1e-6); w0 = time.time()
        if shot[0] != i: s = plan[i][1](); shot[0] = i; print('@@ shot %d built in %.0f s' % (i, time.time() - w0), flush=True); w0 = time.time()
        end = plan[i + 1][0] if i + 1 < len(plan) else DUR; s.pose(min(t + 1 / FPS, end - 1e-4)); key(s, 2); s.pose(t); key(s, 1); s.sc.frame_set(1); s.pose(t); s.sc.render.filepath = os.path.abspath(os.path.join(D, '%05d.png' % f)); bpy.ops.render.render(write_still=True); print('@@ %d shot %d %.1f s' % (f, i, time.time() - w0), flush=True)


if __name__ == '__main__': main()
