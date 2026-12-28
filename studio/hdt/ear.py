"""Your eardrum is skin. Put a drummer in there and you get an ear drum.   python ear.py --frames 0,40,90 --scale 50 --spp 16 --out DIR
Told straight inside an ear cut open; four clicks of the sticks; then the song. Times: ear.json."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from ear_cast import *
from screen import Screen
HERE = os.path.dirname(os.path.abspath(__file__)); A = args(); J = json.load(open(os.path.join(HERE, 'ear.json'))); D = J['drop']; END = J['frames'] / FPS; at = lambda s: D + s - J['beat0']
F, still = frames(A.frames); sc = begin(A.scale, A.spp, 0 if still and A.blur == .5 else A.blur); rng = np.random.default_rng(3); NF = sorted({g for x in F for g in (x - 1, x, x + 1)})
def w(i, word, n=0): return [a for t, a, b in J['words'][i] if t.lower().strip('.,?!') == word][n]
P0 = [p[0][1] for p in J['words']]
C_ = dict(fly=.60, back=P0[1] - .06, cm=w(1, 'about') - .06, thin=w(1, 'thin') - .06, shed=P0[2] - .06, sound=P0[3] - .06, bones=w(3, 'and') - .05, loud=P0[4] - .06, muscle=w(4, 'the') - .05, walk=P0[5] - .06, count=J['clicks'][0] - .24, in1=D - .03, head1=at(98.08), play=at(100.48), face=at(102.0), out=at(103.48), show=at(105.72), cold=at(107.76))
SH = [('dive', -1.)] + sorted(C_.items(), key=lambda q: q[1]); NM = [a for a, _ in SH]; kit.CUTS |= {int(math.ceil(a * FPS - 1e-6)) for _, a in SH[1:]}; LEN = {a[0]: b[1] - max(0, a[1]) for a, b in zip(SH, SH[1:] + [('', END)])}
def shot(t): k = [s for s in SH if round(t * FPS + .49) >= math.ceil(s[1] * FPS - 1e-6)][-1]; return k[0], t - max(0, k[1])
OUT = ('dive', 'head1', 'out', 'cold'); CUTV = ('thin', 'sound', 'bones', 'loud', 'muscle', 'count', 'in1', 'play')
KICKS = [at(x) for x in J['kicks']]; BEATS = [at(x) for x in J['beats']]; kick = lambda t, d=8.: max([math.exp(-d * (t - k)) * min(1, (t - k) / .025) for k in KICKS if k <= t] or [0])
def bph(t): i = int(np.searchsorted(BEATS, t)) - 1; return (i, (t - BEATS[i]) / (BEATS[i + 1] - BEATS[i])) if t >= D - .02 and 0 <= i < len(BEATS) - 1 else (0, 0.)
def bob(t): return .5 + .5 * math.cos(2 * math.pi * bph(t)[1]) if t >= D - .02 else 0.
FLOOR = lambda x: -.965 + .07 * math.sin(x * .9)

# ---------- hits: both hands on every half beat, in turn
HITS = []
for i, b in enumerate(BEATS[:-1]):
    d_ = BEATS[i + 1] - b; HITS += [(b, 0), (b + d_ / 2, 1)] + ([(b + d_ * .75, 0)] if i % 4 == 3 else [])
HITS = [h for h in HITS if D - .03 <= h[0] < END - 1.0]; SPOT = [V(.0, -.24, -.12), V(.0, .24, -.06)]
QUIET = lambda t: 1 - ss(END - 1.1, END - .5, t)
def loudness(t):
    n, u = shot(t)
    if n == 'sound': return .55 * ss(w(3, 'hits') + .05, w(3, 'shakes') + .1, t)
    if n == 'bones': return .60
    if n == 'loud': return 1.25 * ss(0, .5, u) + .3
    if n == 'muscle': return 1.5 * (1 - .93 * ss(w(4, 'grabs') + .05, w(4, 'grabs') + .30, t))
    return 0.
def apex(t):
    """How far the middle of the drum is pushed in."""
    x = .085 * loudness(t) * math.sin(2 * math.pi * 7.3 * t)
    if shot(t)[0] in ('thin', 'back', 'cm'): x += .03 * math.sin(2 * math.pi * 1.4 * t)
    for k in KICKS:
        if 0 <= t - k < 1: x += .17 * ring(t - k, 5.5, 7) * QUIET(t)
    return x
HELD = lambda t: ss(w(4, 'grabs'), w(4, 'grabs') + .22, t) if shot(t)[0] in ('muscle',) else 0.
dv, df, dc = drumskin(); DR = Body(); DR.add('d', dv, df, dc); DR.make('drumskin', [skinmat()])
def drum_v(t, P):
    r2 = P[:, 1] ** 2 + P[:, 2] ** 2; x = apex(t); P[:, 0] += x * np.clip(1 - r2 / 1.06, 0, 1) ** .8; l = loudness(t); P[:, 0] += .030 * l * np.sin(np.sqrt(r2) * 9 - t * 45) * np.clip(1 - r2, 0, 1)
    for h, i in HITS:
        if 0 <= t - h < .6: d2 = (P[:, 1] - SPOT[i][1]) ** 2 + (P[:, 2] - SPOT[i][2]) ** 2; P[:, 0] += .13 * np.exp(-d2 / .07) * ring(t - h + .02, 7, 9) * np.clip(1 - r2, 0, 1) * QUIET(t)
    return P
DR.cache(lambda t, P: drum_v(t, P) if shot(t)[0] != 'face' else P * 1e-4 - V(0, 0, 20), F, 4)
def surf(y, z): r = min(1., math.hypot(y, z)); return .33 * (1 - r) ** 1.25

# ---------- the block of ear, back and front half
TM = mat('tissue', rough=.26, coat=.55, bump=.16, bscale=24, noise=.06, nscale=5, sss=.05); vb = tissue(False); mesh('back_', vb[0], vb[1], vb[2], [TM]); vf = tissue(True); fr_ = mesh('front_', vf[0], vf[1], vf[2], [TM]); place(fr_, F, lambda t: None if shot(t)[0] in CUTV or shot(t)[0] in OUT else np.eye(4))
mesh('fat', *fats(), [mat('fat', rough=.16, coat=.8, sss=.1)]); mesh('hairs', *hairs(), [mat('hairm', rough=.4)]); mesh('wax', *wax(), [mat('wax', rough=.10, coat=1., sss=.3)])
BO = bones(); bm = mat('bonem', rough=.30, coat=.5, sss=.08, bump=.10, bscale=22); OB = {}
def bone_M(k, t):
    x = apex(t); n = shot(t)[0]; h = HELD(t); j = .0
    if n == 'play' or t > D: b = bob(t); j = .10 * math.sin(math.pi * bph(t)[0] + math.pi * bph(t)[1]) * QUIET(t)
    a = {'hammer': x * 1.0 + j, 'anvil': -x * 1.0 * (1 - .8 * h) - j}.get(k)
    lift = T(0, 0, .10 * abs(math.sin(math.pi * bph(t)[1])) * QUIET(t) if n == 'play' else 0.); p = PIV[k]
    return lift @ T(p) @ R('y', a) @ T(-p) if a is not None else T(x * .62 * (1 - .95 * h) + .10 * j, 0, 0) @ T(p) @ R('z', .25 * x * (1 - h)) @ T(-p)
for k, b in BO.items(): OB[k] = mesh(k, *b, [bm]); place(OB[k], F, lambda t, k=k: bone_M(k, t))
ey = eyeball(); EM = mat('beye', rough=.08, coat=1.); eyo = mesh('beye', ey[0], ey[1], ey[2], [EM]); eyo.location = (0, 0, -30)
for k, p, s_ in (('hammer', V(.70, -.165, 1.27), .062), ('anvil', V(1.08, -.150, 1.23), .056), ('stirrup', V(1.49, -.060, .33), .034)):  # they wake up when the music starts
    for d in (-1, 1): o = inst(eyo, np.eye(4)); place(o, F, lambda t, k=k, p=p, s_=s_, d=d: bone_M(k, t) @ T(p + V(d * s_ * 1.05, 0, 0)) @ R('z', -math.pi / 2 + .5 * math.sin(3.1 * t)) @ S(s_ * back((t - D) / .2, 2.)) if t > D else None)
co_ = mesh('cochlea', *cochlea(), [mat('coch', rough=.14, coat=.9, sss=.1)]); place(co_, F, lambda t: T(3.3, 0, .3) @ S(1 + .05 * kick(t) * QUIET(t)) @ T(-3.3, 0, -.3))
MU = Muscle(); MU.make('muscle', [mat('musclem', rough=.2, coat=.7)]); NECK = V(1.60, .02, .24)
MU.cache(lambda t, P: MU.shape(ap(bone_M('stirrup', t), NECK[None])[0], HELD(t) if shot(t)[0] == 'muscle' else .15 + .35 * kick(t), .02 * math.sin(t * 60) * HELD(t)), F, 4)

# ---------- sound: rings that run down the tunnel
X, q = lathe([(.93, -.035), (1., 0), (.93, .035), (.86, 0)], 64); X = X[:, [2, 0, 1]]; rgm = mat('ringm', C('6FE3F2'), rough=.2, emit=.8, alpha=.55); rgr = mat('ringr', C('FF5A3C'), rough=.2, emit=.9, alpha=.6)
for j in range(9):
    for red, m in ((0, rgm), (1, rgr)):
        o = mesh('ring', X, q, mats=[m])
        def rg(t, j=j, red=red):
            n, u = shot(t)
            if n not in ('sound', 'loud') or (n == 'loud') != bool(red): return None
            v = 4.2 if red else 2.6; x = -4.6 + ((u + .8) * v - j * (.52 if not red else .55)); lim = -.12
            x = -4.6 + ((x + 4.6) % (9 * .55)) if x > -4.6 else None
            if x is None or x > lim: return None
            return T(x, 0, .07 * math.sin(x * .9)) @ S(1, *([(.86 if not red else .93) * (1 - .1 * ss(-.6, lim, x))] * 2))
        place(o, F, rg)

# ---------- the dead bits, in single file
FK = [mesh('flake%d' % i, *flake(3 + i), [mat('flakem%d' % i, rough=.7, bump=.4, bscale=30)]) for i in range(4)]; LG = mesh('fleg', *fleg(), [mat('flegm', rough=.6)])
for o in FK + [LG]: o.location = (0, 0, -30)
for i in range(13):
    o = inst(FK[i % 4], np.eye(4)); L_ = [inst(LG, np.eye(4)) for _ in range(6)]
    def fk(t, i=i):
        n, u = shot(t)
        if n != 'shed': return None
        x = -1.05 - u * .92 - 0 + (i - 6) * .43; y = .10 * math.sin(x * 2.2)
        return T(x, y, FLOOR(x) + .135 + .022 * abs(math.sin(u * 13 + i))) @ R('z', -.20 * math.cos(x * 2.2)) @ R('x', .10 * math.sin(u * 13 + i)) if -4.6 < x < -.12 else None
    place(o, F, fk)
    for k, l in enumerate(L_): sd, r_ = (-1, 1)[k % 2], k // 2; place(l, F, lambda t, fk=fk, sd=sd, r_=r_, i=i: (lambda M: None if M is None else M @ T(-.09 + .09 * r_, sd * .085, .01) @ R('y', .55 * math.sin(shot(t)[1] * 26 + r_ * 2.1 + (sd > 0) * 3.14 + i)) @ S(1, sd, 1.15))(fk(t)))

# ---------- the drummer
DM = Drummer(); DM.make('drummer', DM.mats()); DS = .96; SX = -.56; SEAT = .43
CL = J['clicks']
def hand(t, i):
    """Where a hand is and where its stick points: up, then down on the skin."""
    H = [h for h, k in HITS if k == i]; up, aup = V(.27, (-.21, .21)[i], .84), V(.30, (-.05, .05)[i], 1.); dn, adn = V(.40, (-.15, .15)[i], .74), V(1., (-.10, .10)[i], .06); a = [h for h in H if h <= t]; b = [h for h in H if h > t]; x = t - a[-1] if a else 9.; y = b[0] - t if b else 9.; k = max(1 - ss(0., .16, x), ss(.085, .0, y) if y < .085 else 0.); k = max(k, math.exp(-(y / .035) ** 2)); return mix(up, dn, k), mix(aup, adn, k)
def dr_p(t):
    n, u = shot(t); p = dict(lids=.60)
    if n == 'walk':
        go = clamp(u / (LEN['walk'] - .30)); x = mix(-4.35, -1.75, go); ph = go * 2.6 / .30 * math.pi; mv = 1. if go < 1 else 0.; st = lambda o: V(.02 + .16 * math.sin(ph + o) * mv, 0, .07 * max(0, math.cos(ph + o)) * mv)
        p.update(root=T(x, 0, FLOOR(x) + .012 * abs(math.sin(ph))) @ S(DS), hip=.44, feet=[V(0, y * .085, 0) + st(o) for y, o in ((-1, 0), (1, math.pi))], hands=[V(.05 - .12 * math.sin(ph + o) * mv, y * .20, .47) for y, o in ((-1, 0), (1, math.pi))], aim=[(.9, 0, .15), (.9, 0, .15)], head=(.04 + .05 * math.sin(2 * ph), 0, .05 * math.sin(ph)), hair=(-.05 + .03 * math.sin(2 * ph), .03 * math.sin(ph))); return p
    x0 = SX; root = T(x0, 0, FLOOR(x0)) @ S(DS); ft = [V(.30, -.13, 0), V(.32, .13, .03 + .03 * (1 - kick(t, 14)))]
    p.update(root=root, hip=SEAT, feet=ft)
    if t < D - .03:
        c = max([math.exp(-((t - x) / .045) ** 2) for x in CL]); cr = [V(.24, -.07 + .05 * (c - 1), .80), V(.24, .07 - .05 * (c - 1), .80)]; p.update(hands=cr, aim=[V(.55, .42 * (.35 + .65 * c), .75), V(.55, -.42 * (.35 + .65 * c), .75)], head=(.05 + .10 * c, -1.05, 0), hair=(.02 * c, 0), lids=.62 + .38 * math.exp(-((t - CL[1] - .25) / .04) ** 2)); return p
    b = bob(t) * QUIET(t); i, x = bph(t); sw = math.sin(math.pi * (i + x)); h0, h1 = hand(t, 0), hand(t, 1); tn = -.55 if n in ('in1', 'play') else 0.
    p.update(hands=[h0[0], h1[0]], aim=[h0[1], h1[1]], lean=.10 * b, twist=.10 * sw, head=(-.10 + .42 * b, tn, .10 * sw), hair=(.20 * (bob(t - .06) - bob(t)) * 3 * .5 - .05, .16 * math.sin(math.pi * (i + x) - .6)), hip=SEAT + .02 * b, lids=.62); return p
SEEN = lambda t: shot(t)[0] in ('walk', 'count', 'in1', 'play', 'face', 'show')
DM.cache(lambda t, P: DM.pose(dr_p(t), P) if SEEN(t) else P * 1e-4 - V(0, 0, 20), F, 4)
sv, sf = puff(np.random.default_rng(9), .24, 9, .7); wxm = mat('waxseat', C('E8962A'), rough=.10, coat=1., sss=.3); so = mesh('seat', sv, sf, mats=[wxm]); place(so, F, lambda t: T(SX - .04, 0, FLOOR(SX) + .15) @ S(1, 1, 1 - .06 * bob(t)))
WB = [mesh('wb%d' % i, *puff(np.random.default_rng(20 + i), .05, 5, .9), mats=[wxm]) for i in range(3)]
for o in WB: o.location = (0, 0, -30)
for i in range(70):                                                             # wax flies off the walls at the drop and at every bar after it
    o = inst(WB[i % 3], np.eye(4)); a = rng.uniform(0, 6.283); x0 = rng.uniform(-2.6, -.15); v = V(rng.uniform(-1.3, .4), rng.uniform(-1.4, 1.4), rng.uniform(.2, 2.4)); sp_ = rng.uniform(-9, 9, 2); s_ = rng.uniform(.5, 1.5); t0s = [D + rng.uniform(0, .08), BEATS[min(len(BEATS) - 1, 18 + (i % 2) * 1)] + rng.uniform(0, .1)]
    def wb(t, a=a, x0=x0, v=v, sp_=sp_, s_=s_, t0s=t0s):
        for t0 in t0s:
            x = t - t0
            if 0 <= x < 1.5:
                p = V(x0, .9 * math.cos(a), .9 * math.sin(a)) + v * x + V(0, 0, -2.6 * x * x); r = math.hypot(p[1], p[2])
                if r > .93: p[1:] *= .93 / r
                if p[0] > surf(p[1], p[2]) - .08: p[0] = surf(p[1], p[2]) - .08
                return T(p) @ R('x', sp_[0] * x) @ R('y', sp_[1] * x) @ S(s_ * (1 - ss(1.2, 1.5, x)))
        return None
    place(o, F, wb)

# ---------- the head it all happens in, in a room of its own (40 up)
PO = V(0, 0, 40.); PE = Person(); PE.make('person', PE.mats()); FLY = at(99.55)
def pe_p(t):
    n, u = shot(t); k = kick(t, 6) * QUIET(t); b = bob(t) * QUIET(t); p = dict(root=T(PO), lids=.42, brow=(0, 0), mouth=0., flap=(0., 0.))
    if n == 'dive': p.update(turn=0.)
    if n == 'head1': wk = ss(at(98.45), at(98.62), t); p.update(bang=-.05 + .40 * b * (1 if u > .4 else .5), tilt=.10 * math.sin(math.pi * (bph(t)[0] + bph(t)[1])), lids=mix(.97, .02, wk), eyes=1 + .12 * wk, low=.1, brow=(.8 * wk, .25 * wk), mouth=.25 + .75 * wk * (.6 + .4 * b), flap=(.95 * k, .95 * k), hair=.8 * (bob(t - .06) - bob(t)))
    if n == 'out': p.update(bang=.30 * b - .05, lids=.10 + .2 * b, brow=(.5, .35), mouth=.55 + .3 * b, flap=(.9 * k, .9 * k), gaze=(-.55, .05), hair=.8 * (bob(t - .06) - bob(t)), turn=.05 * math.sin(3 * t))
    if n == 'cold': q_ = ss(END - 1.0, END - .45, t); sh_ = math.sin(t * 75) * .012 * (1 - q_); p.update(bang=.12 * b * (1 - q_), turn=sh_ * 2, tilt=sh_, lids=mix(.25, .42, q_), brow=(.3 * (1 - q_), .4 * (1 - q_)), mouth=.35 * (1 - q_), flap=(.8 * k * (1 - q_), .8 * k * (1 - q_)))
    if FLY <= t < at(105.7) and n in ('head1', 'out'):                          # the glasses leave
        x = t - FLY; h0 = np.eye(4); PE_h = T(PO) @ T(.47, 0, .13); p['free'] = True; p['gl'] = PE_h @ T(1.4 * x, .35 * x, 2.1 * x - 4.0 * x * x) @ R('y', -9 * x) @ R('x', 4 * x) if n == 'head1' and x < 1.2 else T(0, 0, -60)
    return p
PE.cache(lambda t, P: PE.pose(pe_p(t), P) if shot(t)[0] in OUT else P * 1e-4 - V(0, 0, 20), F, 4)
wl = mat('wallp', rough=.9, bump=.1, bscale=60); L = []
for i in range(30): L.append(cuboid((-1.75, -4.5 + i * .31, .3), (.05, .15, 3.2), C('F2B8A0') if i % 2 else C('EFA88D'), None, .01))
L.append(cuboid((-1.66, 0, -.95), (.10, 1.55, .85), C('6B3F86'), None, .06)); L += [cuboid((-1.52, y, -.85), (.05, .34, .55), C('7E4F9C'), None, .05) for y in (-1.0, 0, 1.0)]
v, f, c = merge(L); o = mesh('room', v + PO, f, c, [wl])
X, q = uv_sphere(1, 28, 20); pw = X * [.30, .95, .42]; pw = pw * (1 + .04 * np.sin(pw[:, 1:2] * 9)); o = mesh('pillow', pw + PO + V(-1.05, 0, -.45), q, mats=[mat('pillow', C('FFF6E8'), rough=.95, sheen=.5, bump=.2, bscale=30)])
wx, q = lathe([(.50, 0), (.50, .05), (.60, .05), (.60, 0)], 56); wx = wx[:, [2, 1, 0]]; mesh('winrim', wx + PO + V(-1.70, 1.02, .95), q, mats=[mat('winrim', C('FFF6E8'), rough=.5)]); X, q = lathe([(0, 0), (.52, 0)], 56); mesh('wing', X[:, [2, 1, 0]] + PO + V(-1.68, 1.02, .95), q, mats=[mat('winglass', C('24306B'), rough=.25, emit=.35)])
for d_ in ((0, 1), (1, 0)): mesh('winbar', *cuboid(PO + V(-1.66, 1.02, .95), (.02, .02 if d_[0] else .5, .5 if d_[0] else .02), C('FFF6E8'))[:2], mats=[mat('winbar', C('FFF6E8'), rough=.5)])
sn = mat('snow', C('FFFFFF'), rough=.8, emit=.5); X, q = uv_sphere(1, 10, 8); sb = mesh('snowb', X * .016, q, mats=[sn]); sb.location = (0, 0, -30)
for i in range(150):
    o = inst(sb, np.eye(4)); win = i < 26; x, y, z0 = (-1.64, 1.02 + rng.uniform(-.42, .42), rng.uniform(0, 1.)) if win else (rng.uniform(-1.2, 1.4), rng.uniform(-2.0, 1.4), rng.uniform(0, 1.)); s_ = rng.uniform(.5, 1.6)
    def sw(t, win=win, x=x, y=y, z0=z0, s_=s_, i=i):
        n, u = shot(t)
        if win: z = .95 + .40 - .8 * ((z0 + t * .35) % 1); return T(PO + V(x, y, z)) @ S(s_) if n in OUT and math.hypot(y - 1.02, z - .95) < .45 else None
        if n != 'cold': return None
        fall = 1.9 - 3.0 * ((z0 + u * .55) % 1); return T(PO + V(x + .1 * math.sin(2 * t + i), y, fall)) @ S(s_ * 1.1 * ss(at(108.55), at(108.8), t) * (1 - ss(END - .5, END - .2, t)))
    place(o, F, sw)

# ---------- light
def stepkeys(sock, fn, path='default_value'):
    pv = None
    for f in NF:
        v = fn(f / FPS)
        if f in kit.CUTS and pv is not None: setattr(sock, path, pv); sock.keyframe_insert(path, frame=f - .51); setattr(sock, path, v); sock.keyframe_insert(path, frame=f - .49)
        setattr(sock, path, v); sock.keyframe_insert(path, frame=f); pv = v
wo = bpy.data.worlds.new('w'); sc.world = wo; wo.use_nodes = True; bg = wo.node_tree.nodes['Background']; bg.inputs[0].default_value = (*C('2B1B4A'), 1); stepkeys(bg.inputs[1], lambda t: .8)
def lit(o, fn): stepkeys(o.data, fn, 'energy')
IN = lambda t: shot(t)[0] not in OUT; CV = lambda t: shot(t)[0] in CUTV; SHOW = lambda t: 1. if t >= D - .03 else 0.; sway = lambda t, p=0.: .5 + .5 * math.sin(math.pi * (t - D) + p)
lit(lamp('AREA', 'cutkey', (-2.2, -5.2, 4.2), (.3, 0, .2), (1, .94, .88), 0, 2.2), lambda t: 0 if not CV(t) else 560 if t < D - .03 else 260)
lit(lamp('AREA', 'cutfill', (4.2, -5.0, -.6), (.6, 0, .2), (.72, .84, 1), 0, 2.5), lambda t: 0 if not CV(t) else 190 if t < D - .03 else 60)
lit(lamp('POINT', 'behind', (1.55, 0, .55), (0, 0, 0), (1, .74, .55), 0, .30), lambda t: (0 if not IN(t) else 46 if CV(t) else 110 if t < D - .03 else 40) * (1 + .3 * kick(t, 6) * SHOW(t)))
lit(lamp('AREA', 'mouth', (-5.6, 0, .1), (0, 0, 0), (.86, .95, 1.), 0, 1.4), lambda t: 0 if not IN(t) else 150 if shot(t)[0] in ('fly', 'back', 'cm', 'shed') else 42 if shot(t)[0] == 'walk' else 40)
lit(lamp('POINT', 'inner', (-2.4, 0, .62), (0, 0, 0), (1, .82, .72), 0, .22), lambda t: 0 if not IN(t) or CV(t) else 26 if t < D - .03 else 14)
lit(lamp('AREA', 'magenta', (-2.6, -2.0, 1.6), (-.4, 0, -.2), C('FF2E93'), 0, .8), lambda t: SHOW(t) * IN(t) * (85 + 60 * kick(t, 5)) * mix(.6, 1.2, sway(t)))
lit(lamp('AREA', 'cyan', (1.4, -2.4, 1.9), (0, 0, 0.), C('19D3FF'), 0, .8), lambda t: SHOW(t) * IN(t) * (80 + 55 * kick(t, 5)) * mix(.6, 1.2, sway(t, 3.14)))
lit(lamp('POINT', 'tmag', (-1.9, .35, .55), (0, 0, 0), C('FF2E93'), 0, .15), lambda t: SHOW(t) * IN(t) * (0 if CV(t) else 20 + 14 * kick(t, 5)) * mix(.5, 1.2, sway(t)))
lit(lamp('POINT', 'tcya', (-1.2, -.5, .5), (0, 0, 0), C('19D3FF'), 0, .15), lambda t: SHOW(t) * IN(t) * (0 if CV(t) else 18 + 12 * kick(t, 5)) * mix(.5, 1.2, sway(t, 3.14)))
lit(lamp('AREA', 'facekey', (-.05, -.1, .35), (SX, 0, .0), (1, .92, .84), 0, .5), lambda t: 16 if shot(t)[0] == 'face' else 0)
OUTL = lambda t: 0. if IN(t) else 1.
def night(t): n, u = shot(t); return 0. if n == 'dive' else 1 - ss(END - .8, END - .3, t) if n == 'cold' else 1. if n in OUT else 0.
lit(lamp('AREA', 'pkey', PO + V(2.4, -2.2, 2.0), PO, (1, .92, .82), 0, 1.3), lambda t: OUTL(t) * mix(150, 135, night(t)))
lit(lamp('AREA', 'pfill', PO + V(2.6, 2.4, .4), PO, (.75, .85, 1), 0, 1.8), lambda t: OUTL(t) * mix(45, 12, night(t)))
lit(lamp('AREA', 'pmag', PO + V(-.5, -2.2, 1.2), PO, C('FF2E93'), 0, .8), lambda t: OUTL(t) * night(t) * (70 + 50 * kick(t, 5)) * mix(.6, 1.2, sway(t)))
lit(lamp('AREA', 'pcya', PO + V(-.4, 2.2, 1.3), PO, C('19D3FF'), 0, .8), lambda t: OUTL(t) * night(t) * (80 + 50 * kick(t, 5)) * mix(.6, 1.2, sway(t, 3.14)))
lit(lamp('AREA', 'pwall', PO + V(.2, 0, 2.6), PO + V(-1.75, 0, .2), (1, .9, .8), 0, 1.2), lambda t: OUTL(t) * mix(55, 26, night(t)))
for i, (y, z, cl_) in enumerate(((.55, .55, 'FF2E93'), (-.5, .62, '19D3FF'), (.1, .80, 'FFC23A'))):
    o, g_ = beam('tb%d' % i, C(cl_), 4.2, .30, .22); place(o, F, lambda t, y=y, z=z, i=i: T(-.05, y, z) @ frame((0, 0, 0), V(-1, -.12 * y + .16 * math.sin(2.1 * t + i * 2), -.18 + .14 * math.sin(1.7 * t + i)), (0, 1, 0)) @ R('y', math.pi / 2) if shot(t)[0] == 'show' else None)

go_ = mesh('daylight', [(-6.4, -4, -4), (-6.4, 4, -4), (-6.4, 4, 4), (-6.4, -4, 4)], [(0, 1, 2, 3)], mats=[mat('daylight', C('000000'), emit=1.1, emitcol=C('BFE6F2'))]); go_.visible_diffuse = False

# ---------- the camera
def cam(t):
    n, u = shot(t); k = clamp(u / LEN[n]); e_ = k * k * (3 - 2 * k); m = lambda a, b, q=None: mix(np.array(a, float), np.array(b, float), e_ if q is None else q); sh_ = kick(t, 9) * .020 * SHOW(t)
    if n == 'dive' or (n == 'cold' and t > END - .55): q = clamp(u / LEN['dive']) ** 2.2 if n == 'dive' else 0.; return PO + m((.50, -2.15, .16), (.055, -.60, .045), q), PO + m((.06, -.40, .02), (.045, -.30, .040), q), 32, 0
    if n == 'fly': q = 1 - (1 - k) ** 2.4; return V(mix(-4.9, -1.75, q), .05 * math.sin(3 * u), .05), V(1.5, 0, .0), 62, mix(.55, 0, q)
    if n == 'back': return V(mix(-1.75, -3.9, e_), 0, mix(.05, .16, e_)), V(1.5, 0, -.05), 62, 0
    if n == 'cm': return V(mix(-2.6, -2.3, e_), -.04, .05), V(1.5, 0, 0), 56, 0
    if n == 'thin': return m((-.75, -2.7, .75), (-.50, -2.2, .62)), m((.12, 0, .55), (.12, 0, .55)), 36, 0
    if n == 'shed': return V(mix(-3.05, -3.35, e_), -.22, mix(-.42, -.30, e_)), V(-.6, .05, mix(-.72, -.60, e_)), 58, 0
    if n == 'sound': return m((-2.7, -4.6, .30), (-.55, -4.0, .25)), m((-2.5, 0, .0), (-.35, 0, .05)), 42, 0
    if n == 'bones': return m((.9, -4.1, .55), (1.35, -3.5, .62)), m((.75, 0, .55), (1.12, 0, .62)), 42, 0
    if n == 'loud': j = .012 * loudness(t); return V(-.6 + j * math.sin(71 * t), -4.6, .35 + j * math.sin(83 * t)), V(-.2 + j * math.sin(71 * t), 0, .22), 42, 0
    if n == 'muscle': return m((1.30, -2.3, -.10), (1.45, -1.85, -.08)), m((1.66, 0, .08), (1.70, 0, .04)), 40, 0
    if n == 'walk': return V(-.42, -.22, mix(-.50, -.42, e_)), V(-4.2, .06, mix(-.42, -.40, e_)), 56, 0
    if n == 'count': return m((-.42, -3.0, -.02), (-.50, -2.35, -.05)), m((-.34, 0, -.22), (-.42, 0, -.18)), 38, 0
    if n == 'in1': q = 1 - math.exp(-7 * u); return m((-.30, -3.0, -.05), (-.02, -3.9, .15), q) + V(0, 0, -sh_), m((-.40, 0, -.20), (-.26, 0, .16), q), 44, .02 * math.sin(3.1 * t)
    if n == 'head1': return PO + m((3.5, -.75, .18), (3.0, -.45, .16)) + V(0, 0, sh_), PO + V(0, .0, .12), 42, .02 * math.sin(3.1 * t)
    if n == 'play': return m((1.35, -3.7, .55), (1.05, -3.2, .75)) + V(0, 0, sh_), m((1.35, 0, .95), (1.10, 0, 1.12)), 46, 0
    if n == 'face': return m((.30, -.22, -.06), (.22, -.15, -.08)) + V(0, 0, sh_), V(SX, .05, .13), 72, 0
    if n == 'out': q = ss(0, 1, clamp(u / 1.25)); return PO + m((.10, -.95, .06), (1.95, -2.55, .22), q) + V(0, 0, sh_), PO + m((.04, -.40, .04), (.10, -.05, .20), q), 40, 0
    if n == 'show': return V(mix(-3.6, -2.7, e_), -.05, .10) + V(0, 0, sh_), V(1.2, 0, .10), 66, .10 * math.sin(1.6 * u)
    q = ss(0, 1, clamp(u / (LEN['cold'] - .55))); return PO + m((2.7, -1.7, .30), (.50, -2.15, .16), q), PO + m((.10, -.05, .20), (.06, -.40, .02), q), mix(40, 32, q), 0
def cam2(t): e, a, fv, ro = cam(t); d = np.linalg.norm(np.asarray(a) - e); n = shot(t)[0]; d = {'fly': 2.2, 'back': 3.6, 'cm': 2.4, 'shed': 1.1, 'walk': 1.9, 'show': 2.1, 'face': .75}.get(n, d); return e, a, fv, ro, d
CMO = camera(F, cam2, 18.); SC = Screen(F, cam2, CMO)
dl = lambda y, z: (lambda t: V(.33 * (1 - min(1, math.hypot(y, z))) ** 1.25 - .02, y, z))
SC.label('1 cm', dl(0, .98), (.30, .10), w(1, 'centimetre') - .15, C_['thin'], .060); SC.label('1 cm', dl(0, -.98), (.0, .0), 1e6, 1e6 + 1)
SC.label('eardrum', dl(.0, .55), (.14, .30), w(1, 'paper') - .25, C_['shed'])
SC.label('hammer', lambda t: V(.60, -.10, .85), (-.24, .20), w(3, 'smallest') - .12, C_['loud'], .036); SC.label('anvil', lambda t: V(1.20, -.10, 1.28), (.16, .20), w(3, 'bones') - .10, C_['loud'], .036); SC.label('stirrup', lambda t: V(1.75, -.05, .20), (.10, -.30), w(3, 'you') - .08, C_['loud'], .036)
SC.label('muscle', lambda t: ap(np.eye(4), (MU.A + (NECK - MU.A) * .38 + V(-.10, 0, 0))[None])[0], (-.26, -.16), w(4, 'muscle') - .15, w(4, 'holds') + 9 if False else C_['walk'], .042)
SC.sung(J['lines'], at, bob); linear(); draw(F, A.out, 'ear', still)
