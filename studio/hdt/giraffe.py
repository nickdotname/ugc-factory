"""You build an animal so tall, its brain runs out of blood: a blank clay animal on a potter's wheel; every repair makes the next problem; it ends as a giraffe.
python giraffe.py --frames 0,40,90 --scale 50 --spp 16 --out DIR      times: giraffe.json (the voice's words, the song's words)"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from giraffe_cast import *
from hen_set import puff, grass, field
HERE = os.path.dirname(os.path.abspath(__file__)); A = args(); J = json.load(open(os.path.join(HERE, 'giraffe.json'))); D = J['drop']; END = J['frames'] / FPS; at = lambda s: D + s - J['at']
F, still = frames(A.frames); sc = begin(A.scale, A.spp, 0 if still and A.blur == .5 else A.blur); rng = np.random.default_rng(3); NF = sorted({g for x in F for g in (x - 1, x, x + 1)})
def w(i, word, n=0):
    """When the voice says a word: paragraph i, the nth time it comes."""
    c = [a for t, a, b in J['words'][i] if t.lower().strip('.,?!') == word]; return c[n]
P0 = [p[0][1] for p in J['words']]                                             # where the paragraphs start
C_ = dict(heart=w(0, 'so', 1) - .06, twice=w(0, 'twice') - .05, ankle=P0[1] - .06, sock=w(1, 'so') - .04, thirst=P0[2] - .06, split=w(2, 'so') - .04, flood=P0[3] - .06, valve=w(3, 'so') - .04, bones=P0[4] - .06, nerve=P0[5] - .06, tongue=P0[6] - .06, hot=P0[7] - .06, patch=w(7, 'so') - .04, night=P0[8] - .06, birth=w(8, 'it', 1) - .06, drop=P0[9] - .06, up=P0[10] - .06, song=D - .02, plate=at(57.00), show=at(59.52))
SH = sorted(C_.items(), key=lambda q: q[1]); SH = [('tall', -1.)] + SH; kit.CUTS |= {int(math.ceil(a * FPS - 1e-6)) for _, a in SH[1:]}
def shot(t):
    """The shot that is on at t, and how long it has been."""
    k = [s for s in SH if round(t * FPS + .49) >= math.ceil(s[1] * FPS - 1e-6)][-1]; return k[0], t - max(0, k[1])
LEN = {a[0]: b[1] - max(0, a[1]) for a, b in zip(SH, SH[1:] + [('', END)])}
BEATS = [at(x) for x in J['beats']]
def beat(t): i = int(np.searchsorted(BEATS, t)) - 1; return 0. if t < D or i < 0 or i + 1 >= len(BEATS) else (t - BEATS[i]) / (BEATS[i + 1] - BEATS[i])
def bob(t): return .5 + .5 * math.cos(2 * math.pi * beat(t)) if t >= D else 0.
REST = [FRONT * V(1, -1, 0), FRONT * V(1, 1, 0), HIND * V(1, -1, 0), HIND * V(1, 1, 0)]
UP = lambda a=0., dx=0, dz=0: T(NH + V(dx, 0, dz)) @ R('y', a)

# ---------- the grown animal, shot by shot
def big(t):
    n, u = shot(t); L = LEN[n]; p = dict(horn=1., ear=1., mane=1., tail=1., lids=.42, wag=.2 * math.sin(t * 5)); br = .008 * math.sin(t * 3)
    early = n in ('tall', 'heart', 'twice', 'ankle', 'sock', 'thirst', 'split', 'flood', 'valve', 'bones', 'nerve')
    if early: p.update(horn=0., ear=0., mane=0., tail=0.)
    if n == 'tall':                                                             # a loaf of clay shoots up; the head goes empty
        g = float(keys(u, [(0, .10), (.12, .02), (.75, 1.06, 'o'), (1.0, 1.0)])); wob = ring(u - .62, 2.6, 2.6) * .16; e = ss(w(0, 'brain') + .10, w(0, 'blood') + .25, t); leg = mix(.40, 1, g); hz = mix(.62, 1, g); body = T(0, 0, (leg - 1) * .93)
        h0 = NB + V(0, 0, (leg - 1) * .93); hd = h0 + (NH - NB) * mix(.36, 1., g) + V(wob, 0, 0); p.update(body=body, leg=leg, fat=.05 * (1 - g), neckfat=mix(1.45, 1, g), head=T(hd + V(.24 * e, 0, -.34 * e * e)) @ R('y', wob * 1.2 + .95 * e) , t0=1.1, t1=.9, i_brain=ss(w(0, 'its') - .1, w(0, 'its') + .1, t), lids=mix(.25, .97, e), gaze=(0, -.7 * e), eyes=1.12 - .1 * e)
        p['pale'] = e
    if n in ('heart', 'twice'):
        k = back((t - w(0, 'heart') + .30) / .28, 2.6); pu = max(0, math.sin(2 * math.pi * t * 1.9)) ** 3 * min(1, k); r = ss(0, .75, u) if n == 'twice' else 0; low = 1 - r
        p.update(i_heart=k, pump=pu, wave=(t * 1.9 % 1) * 1.2, i_brain=1, i_art=1 if n == 'twice' else min(1, .25 * k), i_vein=.9 * r, i_legs=.3 * k * (n == 'heart') + r, head=T(NH + V(.24 * low, 0, -.34 * low * low) + V(0, 0, .02 * ring(u - .7, 4, 5) * r)) @ R('y', .95 * low), lids=mix(.97, .10, r), eyes=1 + .18 * r, gaze=(0, -.4 * low), pale=low)
        if n == 'heart': p.update(i_skull=0)
    if n in ('ankle', 'sock'):
        s = ss(0, .9, u) if n == 'ankle' else 1 - ss(.05, LEN['sock'] * .55, u); pu = .5 + .5 * math.sin(t * 13); p.update(i_legs=1, i_heart=1, pump=max(0, math.sin(t * 12)) ** 3, w_legs=1 + 1.1 * s, leak=[(.15, .075, .050 * s * (1 + .12 * pu))] + ([(mix(-.05, .62, ss(.05, LEN['sock'] * .6, u)), .035, -.014)] if n == 'sock' else []), i_spine=.0)
    if n in ('thirst', 'split', 'flood', 'valve'):                              # down to the water
        q = ss(.15, .95, u) if n == 'thirst' else 1.; s = back((u - .15) / .32, 1.4) if n == 'split' else float(n in ('flood', 'valve')); st = .03 * ring(u - .95, 5, 5) if n == 'thirst' else 0
        reach = .035 * max(0, math.sin((u - 1.0) * 14)) * (n == 'thirst') * (u > 1.0); dz = -.24 * s; body = T(0, 0, dz) @ T(-.25, 0, .9) @ R('y', .10 * q + .16 * s) @ T(.25, 0, -.9)
        hd = mix(NH, V(1.02, 0, .60), q) + V(0, 0, st - reach); hd = mix(hd, V(1.06, 0, .335), s); hd += V(.30, 0, .25) * math.sin(math.pi * q) * (n == 'thirst'); ft = [V(.23 + .26 * s, y * (.105 + .36 * s), 0) for y in (-1, 1)] + REST[2:]
        p.update(body=body, head=T(hd) @ R('y', 1.18 * q + .12 * s), feet=ft, t0=1.15, t1=.7, lids=.35 if n != 'flood' else .35 * (1 - ss(.2, .8, u)), gaze=(0, .2))
        if n in ('flood', 'valve'):
            fl = ss(.10, 1.0, u) if n == 'flood' else 1 - ss(LEN['valve'] * .25, LEN['valve'] * .60, u); v0 = w(3, 'valves') - .12; pk = ss(w(3, 'park') - .05, w(3, 'litre') + .25, t); p.update(headfat=.050 * fl * (1 + .1 * math.sin(t * 16)), eyes=1 + .35 * fl, lids=mix(.40, 0, fl), i_art=1, i_vein=1, i_brain=1 + .30 * fl, i_neck=.0, w_vein=1 + .9 * fl, i_valve=[back((t - v0 - .10 * j) / .16, 2.4) if n == 'valve' else 0 for j in range(3)], pool=1.7 * pk * (n == 'valve'), red=fl, i_heart=1, pump=max(0, math.sin(t * 12)) ** 3, wave=1 - (t * 1.6 % 1))
    if n == 'bones': p.update(i_neck=[back((t - w(4, 'seven') + .02 - .085 * j) / .14, 2.2) for j in range(7)], i_skull=1, lids=.40, gaze=(-.5 * ss(w(4, 'same') - .1, w(4, 'same') + .1, t), 0), head=UP(.0) @ R('z', 0), i_spine=0.)
    if n == 'nerve': a, b = w(5, 'one'), w(5, 'metres'); p.update(i_nerve=float(keys(t, [(a, .02), (w(5, 'throat') + .15, .05, 'l'), (w(5, 'by') + .05, .08), (w(5, 'heart') + .25, .56, 's'), (b + .1, 1., 's')])), i_heart=1, i_brain=1, pump=max(0, math.sin(t * 12)) ** 3, i_art=0, lids=.45, gaze=(-.3, .3))
    if n == 'tongue': y = ss(w(6, 'half') - .2, w(6, 'half') + .15, t) * (1 - ss(w(6, 'purple') - .1, w(6, 'purple') + .3, t)); p.update(head=UP(-.10 * y, .02 * y, 0), lids=.5 - .25 * y, gaze=(0, .1), earup=.2 * y)
    if n in ('hot', 'patch'): p.update(lids=.62 if n == 'hot' else mix(.62, .30, ss(.2, 1., u)), head=UP(.10 * (n == 'hot') + br, 0, -.03 * (n == 'hot')), earup=-.3 if n == 'hot' else .25 * ring(u - .2, 3, 3))
    if n == 'night': p.update(lids=mix(.35, .97, ss(w(8, 'naps') - .2, w(8, 'standing'), t)), head=UP(.22 * ss(w(8, 'naps'), w(8, 'up') + .2, t) + .03 * math.sin(t * 3)), gaze=(.5 * bump(t, P0[8] - .1, P0[8], w(8, 'so'), w(8, 'naps')), 0), wag=0)
    if n == 'birth': e = ss(w(8, 'birth') - .1, w(8, 'birth') + .1, t); p.update(lids=mix(.9, .05, e), eyes=1 + .15 * e, low=.35 * e, head=UP(-.06 * e + .01 * math.sin(t * 50) * e), earup=.6 * e, gaze=(0, .0))
    if n in ('drop', 'up'): p.update(head=UP(.35 * ss(.5, 1.1, u) if n == 'drop' else .55), lids=.42, gaze=(0, .4))
    if t >= D:                                                                  # the song: she nods along, eats, stands in the light
        b = bob(t); p.update(body=T(0, 0, -.045 * b) @ R('y', .015 * b), head=UP(.18 * b - .06, .02 * b, -.05 * b), lids=.45, earup=.25 * b, wag=.7 * math.sin(math.pi * (t - D) / .667))
        if n == 'plate': m = math.sin(2 * math.pi * (t - D) / .333); p.update(head=UP(.22 + .10 * m, .10, -.02 + .02 * m), lids=.55, gaze=(0, .3))
        if n == 'show': p.update(gaze=(0, .35 * ss(.8, 1.1, u)))
    if n == 'hot' or n == 'patch': p['body'] = T(0, 0, .006 * math.sin(t * 9))
    return p


# ---------- the calf: the same clay, half the size, long legs
def calfp(t):
    n, u = shot(t); L = LEN[n]; p = dict(lids=.20, eyes=1.35, horn=.75, mane=.7, wag=.4 * math.sin(t * 9), leg=1., neckfat=1.05)
    if n == 'up':
        g = float(keys(u, [(0, 0), (.25, .12), (.55, .60, 'b'), (.70, .35), (L * .55, .55), (L * .80, 1., 'b')])); wo = (1 - ss(L * .7, L, u)) * .05 * math.sin(u * 17); sp = 1 - g; p.update(body=T(0, wo, -.62 * sp) @ R('x', wo * 2) @ R('y', .22 * sp * math.sin(u * 5)), feet=[V(.23 + .26 * sp + (.04 * math.sin(u * 23) * sp), y * (.105 + .30 * sp), 0) for y in (-1, 1)] + [V(-.25 - .22 * sp, y * (.10 + .30 * sp), 0) for y in (-1, 1)], head=T(NH + V(.10 * sp, wo, -.62 * sp - .15 * sp)) @ R('y', .5 * sp + .1 * math.sin(u * 9) * sp), lids=.10, eyes=1.4)
    elif n == 'drop':
        k = clamp((t - w(9, 'two') + .02) / .42); lie = ss(.98, 1.0, k); sq = ring(t - w(9, 'two') - .40, 4, 7) * .10; p.update(body=T(0, 0, -.62 * 1) @ R('x', .0), feet=[V(.23 + .26 + .10 * (1 - lie), y * (.105 + .30 * lie), 0. if lie else -.10) for y in (-1, 1)] + [V(-.25 - .22 - .1 * (1 - lie), y * (.10 + .30 * lie), 0. if lie else -.10) for y in (-1, 1)], head=T(NH + V(.16, 0, -.80 - sq * 2)) @ R('y', .55 * (1 - lie) + .12 * lie), lids=mix(.0, .35, ss(.5, .8, t - w(9, 'two'))) + .6 * math.exp(-((t - w(9, 'two') - 1.1) / .05) ** 2), eyes=1.45, fat=sq)
    elif t >= D:
        ph = math.pi * (t - D) / .3333; b = bob(t); st = lambda o: V(.16 * math.sin(ph + o), 0, .10 * max(0, math.cos(ph + o))); go = 1. if n == 'song' else 0.; late = n == 'show' and u > .9
        p.update(body=T(0, 0, .02 * math.cos(2 * ph) * go - .05 * b * (1 - go)), feet=[r + st(o) * go for r, o in zip(REST, (0, math.pi, math.pi, 0))], head=T(NH + V(.03 * math.sin(2 * ph), 0, .02 * math.cos(2 * ph))) @ R('y', .10 * math.sin(2 * ph) - .05), lids=.12, earup=.3 * b)
        if n == 'show': p.update(feet=REST, lids=.15, head=UP(.12 * b - .1))
    return p
G = Giraffe(); SM, DI = skin('skin'); BM = [mat('eye', rough=.08, coat=1.), mat('bits', rough=.6, bump=.2, bscale=40)]; g_ob = G.finish('gir', [SM] + BM); INS = Inside(); i_ob = INS.make('ins', INS.mats()); CA = Giraffe(9); CM_, CD = skin('calfskin'); c_ob = CA.finish('calf', [CM_] + BM)
kit_sub = 4
G.cache(lambda t, P: G.pose(big(t), P), F, kit_sub); INS.cache(lambda t, P: INS.pose(big(t), P), F, kit_sub)
CS = .47
def calf_at(t):
    n, u = shot(t)
    if n == 'drop': k = clamp((t - w(9, 'two') + .02) / .42); return None if t < w(9, 'two') - .25 else T(-.80, -.02, mix(1.02, 0, k * k)) @ R('z', .0) @ R('y', .25 * (1 - k)) @ S(CS)
    if n == 'up': return T(-.80, -.02, 0) @ S(CS)
    if n == 'song': return T(mix(-.95, .85, u / LEN['song']), -.62, 0) @ S(CS)
    if n == 'show': k = back((t - at(61.10)) / .34, 1.3); return T(mix(-2.2, .10, k), -.70, 0) @ R('y', -.18 * (1 - clamp(k)) + .16 * ring(t - at(61.44), 3, 6)) @ S(CS) if t > at(61.0) else None
    return None
CA.cache(lambda t, P: CA.pose(calfp(t), P) if calf_at(t) is not None else P * 1e-4, F, kit_sub); place(c_ob, F, calf_at)
CD['paint'].default_value = 1.
XR = lambda t: 1. if shot(t)[0] in ('heart', 'twice', 'ankle', 'flood', 'valve', 'bones', 'nerve') else ss(w(0, 'its') - .12, w(0, 'its') + .12, t) if shot(t)[0] == 'tall' else 1 - ss(LEN['sock'] * .35, LEN['sock'] * .7, shot(t)[1]) if shot(t)[0] == 'sock' else 0.
def PAINT(t): n, u = shot(t); return ss(0, LEN['patch'] * .72, u) if n == 'patch' else 1. if [a for a, _ in SH].index(n) > [a for a, _ in SH].index('patch') else 0.
def HEAT(t): n, u = shot(t); return ss(.0, .35, u) if n == 'hot' else 1 - ss(.05, LEN['patch'] * .70, u) if n == 'patch' else 0.
def stepkeys(sock, fn, path='default_value'):
    pv = None
    for f in NF:
        v = fn(f / FPS)
        if f in kit.CUTS and pv is not None: setattr(sock, path, pv); sock.keyframe_insert(path, frame=f - .51); setattr(sock, path, v); sock.keyframe_insert(path, frame=f - .49)
        setattr(sock, path, v); sock.keyframe_insert(path, frame=f); pv = v
for k, fn in (('xray', XR), ('paint', PAINT), ('heat', HEAT)): stepkeys(DI[k], fn)
wet = i_ob.data.materials[1].node_tree.nodes['Principled BSDF']

# ---------- the potter's table: a wheel of fired clay, paper sky, a ruler, small trees
DARK = lambda t: 1. if shot(t)[0] in ('night', 'birth') else 0.
X, q = lathe([(0, 0), (2.02, 0), (2.10, -.02), (2.13, -.08), (2.10, -.14), (1.9, -.17), (0, -.17)], 160); o = mesh('wheel', X, q, mats=[mat('wheel', C('CF7B52'), rough=.72, bump=.35, bscale=30, noise=.10, nscale=4)])
nt = o.data.materials[0].node_tree; wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.rings_direction = 'Z'; wv.inputs['Scale'].default_value = 5.; wv.inputs['Distortion'].default_value = .4; tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], wv.inputs[0]); bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = .5; bu.inputs['Distance'].default_value = .012; nt.links.new(wv.outputs['Fac'], bu.inputs['Height']); nt.links.new([n_ for n_ in nt.nodes if n_.type == 'BUMP' and n_ != bu][0].outputs[0], bu.inputs['Normal']); nt.links.new(bu.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal'])
wd = mat('table', C('8C5A3C'), rough=.55, bump=.3, bscale=9, noise=.18, nscale=3); mesh('table', *cuboid((0, 1.0, -.30), (9, 5.2, .13), C('8C5A3C'))[:2], mats=[wd], smooth=False)
# the paper sky: one sheet that curves up from the table
SKY = mat('sky', C('3FA79C'), rough=.95, bump=.12, bscale=120); a = np.linspace(0, math.pi / 2, 14); pr = [(3.4 + 2.2 * math.sin(x), -.16 + 2.2 * (1 - math.cos(x))) for x in a] + [(5.6, 12.)]; X = np.array([(sx, y, z) for y, z in pr for sx in (-14, 14)]); mesh('paper', X, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pr) - 1)], mats=[SKY]); skc = [n_ for n_ in SKY.node_tree.nodes if n_.type == 'RGB'][0].outputs[0]
for i_ in range(3):
    pv = None
stepc = lambda t: C('3FA79C') if not DARK(t) else C('1D2150')
pv = None
for f in NF:
    v = (*stepc(f / FPS), 1)
    if f in kit.CUTS and pv: skc.default_value = pv; skc.keyframe_insert('default_value', frame=f - .51); skc.default_value = v; skc.keyframe_insert('default_value', frame=f - .49)
    skc.default_value = v; skc.keyframe_insert('default_value', frame=f); pv = v
sunm = mat('papersun', C('FFC53D'), rough=.9, bump=.1, bscale=120, emit=.12); X, q = lathe([(0, 0), (.62, 0), (.63, -.02), (0, -.02)], 64); sun_ = mesh('papersun', X, q, mats=[sunm]); place(sun_, F, lambda t: T(1.35, 4.6, 3.75) @ R('x', 1.57) @ R('z', t * .1) if not DARK(t) else None); moon = mesh('papermoon', X, q, mats=[mat('papermoon', C('F6EBC8'), rough=.9, emit=.6)]); place(moon, F, lambda t: T(-.95, 4.6, 3.6) @ R('x', 1.57) @ S(.75) if DARK(t) else None)
cl = mat('papercloud', C('F8F2E4'), rough=.95, bump=.1, bscale=120); strg = mat('string', C('E9DDC4'), rough=.9)
for i, (x, z, s, y) in enumerate(((-1.5, 3.3, .8, 3.9), (.55, 2.75, .6, 4.1), (2.3, 2.6, .9, 4.0), (-3.2, 2.5, .9, 4.1))):
    pts = [(ell((dx, 0, dz), (r, .5, r)), (1, 1, 1), .03) for dx, dz, r in ((-.42, 0, .22), (-.12, .13, .30), (.24, .07, .26), (.48, -.03, .17), (0, -.06, .25))] + [(box((0, 0, 0), (2, .035, 2), .01), (1, 1, 1), None)]
    fs = pts[:-1]; v, f_, _ = sculpt([(lambda P, fs=fs: np.maximum(np.min([g_[0](P) for g_ in fs], 0), np.abs(P[..., 1]) - .018), (1, 1, 1), 0)], (-.75, -.05, -.4), (.75, .05, .5), .02); o = mesh('pcloud', v, f_, mats=[cl], smooth=False); place(o, F, lambda t, x=x, y=y, z=z, s=s, i=i: T(x + .05 * math.sin(t * .8 + i), y, z) @ S(s)); X, q = lathe([(.006, 0), (.006, 8)], 6); st_ = mesh('string', X, q, mats=[strg]); st_.location = (x, y, z + .3 * s)
# stars for the night: holes in the paper
X, q = uv_sphere(.018, 8, 6); sm_ = mat('star', C('FFF1C4'), emit=2.5); V_ = []; Q_ = []; k = 0
for i in range(70): V_.append(X * rng.uniform(.4, 1.2) + V(rng.uniform(-4, 4), 5.45, rng.uniform(1.6, 6.))); Q_ += [tuple(a + k for a in f_) for f_ in q]; k += len(X)
stars = mesh('stars', np.concatenate(V_), Q_, mats=[sm_]); place(stars, F, lambda t: np.eye(4) if DARK(t) else None)
# the ruler: 5 metres on its scale; the grown animal is 2.2 high here and 5 in life
M_ = 2.2 / 5.; RL = [cuboid((0, 0, 2.6 * M_), (.115, .016, 2.62 * M_), C('F1C777'), None, .008)] + [cuboid((-.115 + (.05 if j % 5 else .085) / 2, -.018, j * .1 * M_), ((.05 if j % 5 else .085) / 2, .003, .0035), C('3A2413')) for j in range(1, 52)]; ru = mesh('ruler', *merge(RL), [mat('rule', rough=.5, coat=.25, bump=.15, bscale=25)], smooth=False)
FT = bpy.data.fonts.load(os.path.join(HERE, '..', '..', 'fonts', 'TitanOne-Regular.ttf')); INKM = mat('ink', C('3A2413'), rough=.6)
def text(s, size, m, ex=.0, off=0., al='CENTER'): c = bpy.data.curves.new(s, 'FONT'); c.body = s; c.font = FT; c.size = size; c.extrude = ex; c.offset = off; c.align_x = al; c.align_y = 'CENTER'; c.materials.append(m); o = bpy.data.objects.new(s, c); bpy.context.collection.objects.link(o); return o
for j in range(1, 6): o = text(str(j), .115, INKM); o.parent = ru; o.location = (.04, -.021, j * M_ - .0); o.rotation_euler[0] = math.pi / 2
RX = -.78; ru.location = (RX, .42, 0)
# trees with flat tops, paper grass, pebbles
trm = mat('leafclay', rough=.6, bump=.2, bscale=60); LF = leaf(.13, .085, 5, .3)
def tree(s, seed):
    r = np.random.default_rng(seed); L = [tube(curve([(0, 0, 0), (.04, .02, .45), (-.02, 0, .85), (.10, .03, 1.15)]), np.linspace(.070, .035, 40), 10, C('7A4A2C')), tube(curve([(-.01, 0, .75), (-.18, .03, 1.0), (-.36, 0, 1.15)]), np.linspace(.035, .02, 40), 8, C('7A4A2C'))]; v, f, c = sculpt([(ell((x, y, z), (a, a * .8, .085)), C('5E9447'), .05) for x, y, z, a in ((.10, 0, 1.22, .42), (-.34, .04, 1.20, .27), (.42, .0, 1.15, .22))], (-.8, -.5, 1.0), (.8, .5, 1.4), .02); L.append((v, f, np.array(C('4E7F3B')))); lv_ = plume(v, f, np.tile(C('7DB454'), (len(v), 1)), .055, .12, .08, lambda p: V(p[0], p[1], .2), lambda p: True, seed, .14, .4); return merge(L + [lv_])
TR = [mesh('acacia%d' % i, *tree(1, 5 + i), [trm]) for i in range(2)]; TR[0].location, TR[1].location = (1.55, 1.05, 0), (-1.45, 1.15, 0); TR[1].rotation_euler[2] = 2.4
for i, (x, y, s) in enumerate(((-.55, 1.75, .75), (.75, 1.8, .85), (2.6, 2.6, .9), (-2.7, 2.4, .95))): o = inst(TR[i % 2], T(x, y, 0 if math.hypot(x, y) < 2.1 else -.17) @ R('z', i * 1.7) @ S(s))
gr = [mesh('pgrass%d' % i, *grass(rng, 16, .13, .10, ('8C9A3C', 'E3CF6B')), [mat('pg', rough=.85)]) for i in range(3)]
for o in gr: o.location = (0, 0, -9)
for i in range(120):
    a, r = rng.uniform(0, 6.283), 2.0 * math.sqrt(rng.uniform(.12, 1)); x, y = r * math.cos(a), r * math.sin(a)
    if (abs(x) < .62 and abs(y) < .45) or (x > .55 and abs(y) < .75) or (y < -.35 and abs(x) < 1.3): continue
    inst(gr[i % 3], T(x, y, 0) @ R('z', a * 3) @ S(rng.uniform(.6, 1.25)))
pbm = [mesh('peb%d' % i, *puff(rng, .035, 5, .7), mats=[mat('peb%d' % i, C(h), rough=.8)]) for i, h in enumerate(('E7B28C', 'A85C3A', 'F0D9B5'))]
for o in pbm: o.location = (0, 0, -9)
for i in range(110): a, r = rng.uniform(0, 6.283), 2.0 * math.sqrt(rng.uniform(.03, 1)); inst(pbm[i % 3], T(r * math.cos(a), r * math.sin(a), 0) @ S(rng.uniform(.25, .8)))
# potter's things at the edge
tool = [tube(curve([(0, 0, 0), (.5, .02, .02), (1.0, 0, 0)]), .035, 12, C('C98B52')), tube(np.array([(1.0, 0, 0), (1.12, 0, 0), (1.2, 0, 0)]), np.array([.03, .025, .012]), 12, C('BFC4C9'))]; o = mesh('tool', *merge(tool), [mat('toolm', rough=.45)]); o.location = (-2.9, .2, -.13); o.rotation_euler[2] = .8

# ---------- water, and what falls
wm = mat('water', C('1FA6C9'), rough=.04, coat=1., spec=.8); a = np.linspace(0, 6.283, 72, endpoint=False); rad = 1 + .10 * np.sin(3 * a + 1) + .05 * np.sin(5 * a); W_ = V(1.28, 0, 0); rings = [(0., .010), (.5, .010), (.9, .011), (1.0, .003)]; X = np.concatenate([np.c_[k_ * rad * np.cos(a) * .46, k_ * rad * np.sin(a) * .56, np.full(72, z)] for k_, z in rings]); pool = mesh('pool', X, [(i * 72 + j, i * 72 + (j + 1) % 72, (i + 1) * 72 + (j + 1) % 72, (i + 1) * 72 + j) for i in range(3) for j in range(72)], mats=[wm]); WAT = ('thirst', 'split', 'flood', 'valve'); place(pool, F, lambda t: T(W_) if shot(t)[0] in WAT else None)
rim_, q = lathe([(.96, .002), (.99, .022), (1.04, .022), (1.07, .002)], 72); rr = 1 + .10 * np.sin(3 * np.arctan2(rim_[:, 1], rim_[:, 0]) + 1) + .05 * np.sin(5 * np.arctan2(rim_[:, 1], rim_[:, 0])); rim_[:, 0] *= rr * .46; rim_[:, 1] *= rr * .56; rm = mesh('poolrim', rim_, q, mats=[mat('rimclay', C('A85C3A'), rough=.8)]); place(rm, F, lambda t: T(W_) if shot(t)[0] in WAT else None)
RG, q = lathe([(.96, 0), (1., .006), (1.04, 0)], 48); rgm = mat('ripple', C('BFF1FA'), rough=.1, emit=.25)
for j in range(4): o = mesh('ripple', RG, q, mats=[rgm]); place(o, F, lambda t, j=j: (lambda n, u: T(1.18, 0, .012) @ S(*([.03 + .20 * ((u * 1.1 + j / 4) % 1)] * 2), 1 - ((u * 1.1 + j / 4) % 1)) if n in ('flood', 'valve') or (n == 'split' and u > .45) else None)(*shot(t)))
bd = mat('blood', BLOOD, rough=.08, coat=1.); X, q = uv_sphere(1, 14, 10)
for i in range(46):
    o = mesh('drop', X * [.013, .013, .017], q, mats=[bd]); r = rng.uniform(0, 6.283); lg = REST[i % 4]; t0 = C_['ankle'] + .55 + i * .030; v = V(math.cos(r) * .35, math.sin(r) * .35, rng.uniform(.3, .9)); z0 = rng.uniform(.10, .2)
    def dr(t, r=r, lg=lg, t0=t0, v=v, z0=z0):
        n, u = shot(t); x = t - t0
        if n not in ('ankle', 'sock') or x < 0 or (n == 'sock' and u > .5): return None
        p = lg + V(math.cos(r) * .085, math.sin(r) * .085, z0) + v * x + V(0, 0, -4.9 * x * x)
        if p[2] < .006: x1 = (v[2] + math.sqrt(v[2] ** 2 + 19.6 * z0)) / 9.8; p = lg + V(math.cos(r) * .085, math.sin(r) * .085, 0) + v * x1; p[2] = .004; return T(p) @ S(1.9, 1.9, .25)
        return T(p)
    place(o, F, dr)
# somebody of clay with the same seven bones
HU = [(ell((0, 0, 1.42), (.13, .115, .15)), C('B7D3E8'), 0), (cap((0, 0, 1.10), (0, 0, 1.32), .062), C('B7D3E8'), .05), (cap((0, -.20, .98), (0, .20, .98), .10), C('B7D3E8'), .10), (ell((0, 0, .72), (.15, .22, .30)), C('B7D3E8'), .08), (ell((.13, 0, 1.40), (.035, .03, .035)), C('B7D3E8'), .02)]; v, f_, c = sculpt(HU, (-.35, -.42, .45), (.35, .42, 1.70), .015); hum, hd_ = skin('manskin'); hd_['xray'].default_value = 1.; hu = mesh('man', v, f_, c, [hum]); hb = []
for i in range(7): X2, q2 = uv_sphere(1, 16, 12); hb.append((X2 * [.036, .044, .0125] + [-.01, 0, 1.115 + i * .034], q2, BONE)); hb.append((X2 * [.020, .010, .008] + [-.05, 0, 1.108 + i * .034], q2, BONE))
for s_ in (-1, 1): X2, q2 = uv_sphere(1, 16, 16); an = np.arccos(np.clip(X2[:, 0], -1, 1)); hb.append((X2 * .026 + [.112, s_ * .045, 1.45], q2, np.where((an < .55)[:, None], C('2A1A12'), C('FFFFFF'))))
hbo = mesh('manbones', *merge(hb), [mat('manbone', rough=.4, emit=.15)]); HM = lambda t: (lambda u: T(.86 , -.05, 1.02 - .9 * (1 - back((t - w(4, 'same') + .12) / .24, 1.5))) @ R('z', -2.6) if shot(t)[0] == 'bones' and t > w(4, 'same') - .13 else None)(0); place(hu, F, HM); place(hbo, F, HM)
# lunch: a branch with thorns, a tongue
br_ = [tube(curve([(.9, .1, -.25), (.35, .03, -.03), (0, 0, .05), (-.16, 0, .16)]), np.linspace(.030, .012, 40), 10, C('7A4A2C'))]; r = np.random.default_rng(6); pth = curve([(.9, .1, -.25), (.35, .03, -.03), (0, 0, .05), (-.16, 0, .16)], 40)
for i in range(26): p = pth[4 + i % 34 if i < 34 else 5] + 0; p = pth[4 + int(i * 1.35)]; a = i * 2.4; dr_ = V(-.25, math.cos(a), math.sin(a)); fr_ = frame(p, dr_, (1, 0, 0)); br_.append((ap(fr_, lathe([(.009, 0), (.005, .06), (.0008, .115)], 8)[0][:, [2, 0, 1]]), lathe([(.009, 0), (.005, .06), (.0008, .115)], 8)[1], C('FBF3DF')))
lv2, lf2 = leaf(.10, .055, 6, .25)
for i in range(44): p = pth[r.integers(2, 40)]; a = r.uniform(0, 6.283); br_.append((ap(frame(p, V(-.5, math.cos(a), math.sin(a)) + r.normal(0, .3, 3), V(0, 0, 1) + r.normal(0, .3, 3)), lv2 * r.uniform(.8, 1.3)), lf2, np.array(C('7DB454')) * r.uniform(.8, 1.15)))
bro = mesh('branch', *merge(br_), [mat('branchm', rough=.5, sss=.05)]); BP = V(1.13, 0, 1.92); TG0 = V(.80, 0, 1.955)
def pull(t): return ss(w(6, 'purple') - .05, w(6, 'purple') + .3, t)
place(bro, F, lambda t: T(BP + V(.02 * math.sin(t * 2), 0, 0) - V(.13, 0, 0) * pull(t)) @ R('y', .03 * math.sin(t * 3) + .25 * pull(t)) if shot(t)[0] == 'tongue' else None)
TNG = Body(); TN = 46; vv, ff, cc = tube(np.c_[np.linspace(0, 1, TN), np.zeros(TN), np.zeros(TN)], .02, 14, C('5B3B86')); TNG.add('t', vv, ff, np.array(C('B9557F')) * (1 - np.clip(vv[:, :1] * 1.6, 0, 1)) + np.array(C('4A2F7A')) * np.clip(vv[:, :1] * 1.6, 0, 1)); TNG.make('tongue', [mat('tonguem', rough=.12, coat=1., sss=.1, bump=.25, bscale=130)])
def tng(t, P):
    if shot(t)[0] != 'tongue': return P * 1e-4 + V(0, 0, -5)
    a = w(6, 'half') - .28; k = float(keys(t, [(a - .1, .02), (a, .02), (a + .42, 1., 'o'), (w(6, 'purple') + .0, 1.), (w(6, 'purple') + .35, .45, 'i')])); wrap_ = ss(a + .30, a + .60, t); H = big(t)['head'] @ T(-NH); e = ap(H, TG0[None])[0]; tip = BP + V(-.05, 0, .10) - V(.13, 0, 0) * pull(t); K = [e + V(-.10, 0, .01), e, mix(e, tip, .5) + V(0, 0, .07 * math.sin(t * 9) * (1 - wrap_) - .05), tip]
    sp_ = [tip + V(.05 + .055 * math.sin(x) * wrap_ + .03 * (1 - wrap_) * x, .055 * (1 - math.cos(x)) * wrap_ - .02 * x * wrap_, .02 * x / 3) for x in np.linspace(.6, 6.5, 7)]; c = curve(np.array(K + sp_), 200); m = max(3, int(200 * k)); c = c[np.linspace(0, m - 1, TN).astype(int)] if k < 1 else c[np.linspace(0, 199, TN).astype(int)]; x = np.linspace(0, 1, TN); wi = .034 * (1 - .45 * x) * np.clip((1 - x) / .06, .15, 1) ** .5
    tv, _, _ = tube(c, wi, 14); tv = tv.reshape(TN, 14, 3); m0 = tv.mean(1, keepdims=True); tv[..., 2] = m0[..., 2] + (tv[..., 2] - m0[..., 2]) * .55; return tv.reshape(-1, 3)
TNG.cache(tng, F, kit_sub)
# lions: two heads with eyes that shine behind the trees
def lionhead():
    M = C('9A5A22'); v, f, c = sculpt([(ell((0, 0, 0), (.15, .15, .15)), C('D9A657'), 0), (ell((.13, 0, -.045), (.07, .075, .055)), C('E9C684'), .04), (ell((.19, 0, -.015), (.022, .032, .018)), C('3A2413'), .004)] + [(ell((-.05, y * .10, .135), (.03, .045, .045)), C('C78F45'), .01) for y in (-1, 1)], (-.25, -.25, -.25), (.3, .25, .25), .012); L = [(v, f, c)]; lv, lf = leaf(.20, .10, 5, .1)
    for j in range(54): a = 6.283 * j / 27 + (j // 27) * .11; d = V(-.35 - .35 * (j // 27), math.cos(a), math.sin(a)); L.append((ap(frame(V(-.03 - .06 * (j // 27), math.cos(a) * .10, math.sin(a) * .10), d, (1, 0, 0)), lv), lf, np.array(M) * (1.15 if j % 2 else .85)))
    return merge(L)
lh = mesh('lion', *lionhead(), [mat('lionm', rough=.6, bump=.15, bscale=50)]); X2, q2 = uv_sphere(.030, 16, 12); le = mesh('lioneyes', np.concatenate([X2 + V(.128, y * .062, .035) for y in (-1, 1)]), q2 + [tuple(a + len(X2) for a in f_) for f_ in q2], mats=[mat('lioneye', C('FFE36B'), emit=3.)])
LI = [(1.02, -.35, .16, 2.5), (.78, .95, .20, -2.3)]
for i, (x, y, z, a) in enumerate(LI):
    H_, E_ = inst(lh, np.eye(4)), inst(le, np.eye(4)); fn = lambda t, x=x, y=y, z=z, a=a, i=i: (lambda k: T(x + .35 * (1 - k), y, z) @ R('z', a) @ R('y', .15) @ S(1.0) if shot(t)[0] == 'night' else None)(ss(-.05 + .12 * i, .25 + .12 * i, shot(t)[1])); place(H_, F, fn); place(E_, F, fn)
lh.location = le.location = (0, 0, -9)

# ---------- the song: a clay car, the best plate, a spotlight
CARY = mat('car', rough=.32, coat=.6, bump=.06, bscale=30); v, f_, c = sculpt([(box((0, 0, .17), (.50, .22, .10), .07), C('F2B21E'), 0), (box((-.03, 0, .32), (.27, .19, .11), .08), C('F2B21E'), .03), (box((.0, 0, .335), (.40, .15, .065), .03), C('9ADDEB'), .002), (box((-.03, 0, .335), (.20, .30, .065), .03), C('9ADDEB'), .002), (box((.06, 0, .44), (.10, .12, .12), .04), C('5A2E12'), None)] + [(cap((x, -.21, .10), (x, .21, .10), .115), C('5A2E12'), None) for x in (-.29, .29)], (-.6, -.32, .02), (.6, .32, .5), .012); car = [(v, f_, c)]
for x in (-.29, .29):
    for y in (-.19, .19): Xw, qw = lathe([(0, -.045), (.075, -.045), (.095, -.03), (.095, .03), (.075, .045), (0, .045)], 28); car.append((ap(T(x, y, .097) @ R('x', 1.5708), Xw), qw, np.where((np.hypot(Xw[:, 0], Xw[:, 1]) > .08)[:, None], C('2C2430'), C('F6E9CC'))))
for y in (-.13, .13): Xl, ql = uv_sphere(.035, 14, 10); car.append((Xl * [.6, 1, 1] + [.49, y, .19], ql, C('FFF6D0')))
cr_ = mesh('car', *merge(car), [CARY]); CARAT = lambda t: (lambda n, u: T(mix(2.6, -2.4, u / LEN['song']) , -.0 - 1.02, .015 * abs(math.sin(t * 19))) @ R('z', math.pi) @ R('y', .02 * math.sin(t * 19)) @ S(1.0) if n == 'song' else None)(*shot(t)); place(cr_, F, CARAT)
PLT, q = lathe([(0, 0), (.20, 0), (.30, .022), (.46, .055), (.47, .070), (.45, .066), (.30, .036), (.19, .015), (0, .015)], 72); pl_ = mesh('plate', PLT, q, np.where((np.abs(np.hypot(PLT[:, 0], PLT[:, 1]) - .455) < .02)[:, None], C('2F6FB5'), C('FBF5E6')), [mat('china', rough=.12, coat=1.)]); PA = V(.98, 0, 1.52); place(pl_, F, lambda t: T(PA + V(0, 0, .02 * bob(t))) if shot(t)[0] == 'plate' else None); pole, q = lathe([(.10, 0), (.10, .02), (.022, .05), (.022, 1.52), (.05, 1.52)], 24); po = mesh('pole', pole, q, mats=[mat('brass', C('D9A441'), rough=.25, metal=.9)]); place(po, F, lambda t: T(PA[0], 0, 0) if shot(t)[0] == 'plate' else None); t2 = inst(TR[0], np.eye(4)); place(t2, F, lambda t: T(PA + V(-.02, 0, .02 + .02 * bob(t))) @ R('z', .5 + .02 * math.sin(20 * t)) @ S(.42 * (1 - .10 * ss(0, LEN['plate'], shot(t)[1]))) if shot(t)[0] == 'plate' else None)
from hen_set import beam
bms = []
for i, (x, cl_) in enumerate(((-1.6, C('FFE9B0')), (1.7, C('FFE9B0')))):
    o, g_ = beam('spot%d' % i, cl_, 5.5, .75, .5); place(o, F, lambda t, x=x, i=i: T(x, 1.2, 4.7) @ frame((0, 0, 0), V(.1, -.2, 1.) - V(x, 1.2, 4.7), (0, 1, 0)) @ R('y', math.pi / 2) if shot(t)[0] == 'show' else None)
CONF = [C(h) for h in ('E8483F', 'FFC53D', '3FA79C', 'F6EBC8', '5B3B86')]; cv = [mesh('conf%d' % i, [(-.03, -.018, 0), (.03, -.018, 0), (.03, .018, .006), (-.03, .018, 0)], [(0, 1, 2, 3)], mats=[mat('conf%d' % i, c_, rough=.7)]) for i, c_ in enumerate(CONF)]
for o in cv: o.location = (0, 0, -9)
for i in range(90):
    o = inst(cv[i % 5], np.eye(4)); x, y, z = rng.uniform(-1.3, 1.5), rng.uniform(-1.6, 1.2), rng.uniform(2.6, 4.6); r = rng.uniform(-6, 6, 3)
    place(o, F, lambda t, x=x, y=y, z=z, r=r, i=i: (lambda n, u: T(x + .1 * math.sin(3 * u + i), y, max(.01, z - 1.15 * u)) @ R('x', r[0] * u) @ R('y', r[1] * u) @ R('z', r[2] * u) if n == 'show' else None)(*shot(t)))
# dust where the calf lands
smk = mat('dust', C('F3CFA8'), rough=1., sss=.3)
for i in range(14):
    o = mesh('dust', *puff(rng, .055, 6, .9), mats=[smk]); a = 6.283 * i / 14
    place(o, F, lambda t, a=a, i=i: (lambda x: T(-.80 + math.cos(a) * (.16 + .40 * (1 - (1 - x) ** 3)), -.02 + math.sin(a) * (.10 + .30 * (1 - (1 - x) ** 3)), .03 + .08 * x) @ S(max(1e-3, math.sin(math.pi * min(1, .15 + .85 * x)))) if shot(t)[0] in ('drop', 'up') and 0 < x < 1 else None)((t - w(9, 'two') - .40) / .6))
# snores
zz = mat('zed', C('FFF1C4'), emit=1.)
for j in range(3): o = text('z', .16, zz, .015); place(o, F, lambda t, j=j: (lambda x: T(.62 + .12 * math.sin(3 * x + j) + .10 * x, -.25, 2.30 + .40 * x) @ R('x', 1.57) @ S(.4 + x) if shot(t)[0] == 'night' and 0 < x < 1 else None)(((t - w(8, 'naps') - .25 * j) / .9)))

# ---------- light
wo = bpy.data.worlds.new('w'); sc.world = wo; wo.use_nodes = True; bg = wo.node_tree.nodes['Background']; bg.inputs[0].default_value = (*C('E9F1F0'), 1)
stepkeys(bg.inputs[1], lambda t: .16 if DARK(t) else .22 if shot(t)[0] == 'show' else .62)
def lit(o, fn): stepkeys(o.data, fn, 'energy')
XS = ('heart', 'twice', 'ankle', 'flood', 'valve', 'bones', 'nerve')
lit(lamp('AREA', 'key', (-2.6, -4.2, 5.0), (.2, 0, 1.0), (1, .93, .82), 0, 1.6), lambda t: 0 if DARK(t) else 260 if shot(t)[0] == 'show' else 640)
lit(lamp('AREA', 'fill', (4.5, -3.0, 2.0), (0, 0, 1.), (.78, .92, 1), 0, 3.), lambda t: 0 if DARK(t) else 110)
lit(lamp('AREA', 'rim', (1.8, 2.8, 4.2), (0, 0, 1.2), (1., .85, .62), 0, 1.), lambda t: 40 if DARK(t) else 190)
lit(lamp('AREA', 'moonl', (-2.6, -2.2, 4.6), (0, 0, 1.), (.52, .64, 1.), 0, 1.2), lambda t: 230 if DARK(t) else 0)
lit(lamp('AREA', 'skyl', (0, 1.5, 5.5), (0, 5.4, 2.6), (1, 1, 1), 0, 3.), lambda t: 60 if DARK(t) else 120 if shot(t)[0] == 'show' else 330)
lit(lamp('SPOT', 'spotl', (-1.4, -2.6, 5.2), (.1, -.2, 1.), (1, .92, .72), 0, .15, .62, .25), lambda t: 900 if shot(t)[0] == 'show' else 0)

# ---------- the camera, shot by shot
def cam(t):
    n, u = shot(t); L = LEN[n]; k = clamp(u / L); e_ = k * k * (3 - 2 * k)
    m = lambda a, b, q=None: mix(np.array(a, float), np.array(b, float), e_ if q is None else q); H = big(t).get('head', T(NH))[:3, 3]
    if n == 'tall': g = float(keys(u, [(0, 0), (.12, 0), (.85, 1, 'o')])); e = ss(w(0, 'brain') - .1, w(0, 'blood') + .3, t); return m((1.55, -2.25, .95), (1.35, -4.3, 1.45), g) * (1 - e) + V(1.75, -2.65, 2.0) * e, m((.30, 0, .74), (.18, 0, 1.16), g) * (1 - e) + V(.50, 0, 1.78) * e, 34, 0, 0
    if n == 'heart': return m((1.05, -2.25, 1.28), (.85, -1.85, 1.18)), m((.20, 0, 1.12), (.19, 0, 1.06)), 34, 0, 0
    if n == 'twice': return m((1.0, -2.3, 1.25), (1.45, -3.2, 1.75), ss(0, .7, u)), m((.22, 0, 1.2), (.38, 0, 1.62), ss(0, .7, u)), 34, 0, 0
    if n in ('ankle', 'sock'): return (m((.95, -1.75, .38), (.80, -1.55, .30)), m((.05, 0, .30), (.07, 0, .26)), 38, 0, 0) if n == 'ankle' else (m((.80, -1.55, .30), (1.15, -2.7, .75)), m((.07, 0, .26), (.02, 0, .55)), 38, 0, 0)
    if n == 'thirst': return m((1.65, -4.4, 1.35), (1.75, -3.6, .85), ss(.1, 1., u)), m((.35, 0, 1.12), (.62, 0, .72), ss(.1, 1., u)), 34, 0, 0
    if n == 'split': return m((2.2, -3.5, .85), (2.6, -3.1, .75)), m((.55, 0, .62), (.55, 0, .52)), 36, 0, 0
    if n == 'flood': return m((1.75, -2.35, .80), (1.55, -1.75, .62)), m((.92, 0, .52), (1.0, 0, .36)), 34, 0, 0
    if n == 'valve': return m((1.30, -2.45, .95), (1.20, -2.05, .90)), m((.76, 0, .66), (.72, 0, .66)), 36, 0, 0
    if n == 'bones': q = ss(w(4, 'same') - .2, w(4, 'same') + .1, t); return m((1.30, -2.75, 1.70), (1.45, -3.0, 1.70), q), m((.40, 0, 1.64), (.56, 0, 1.62), q), 32, 0, 0
    if n == 'nerve': return m((1.35, -3.3, 1.75), (1.25, -3.6, 1.62)), m((.42, 0, 1.62), (.34, 0, 1.56)), 33, 0, 0
    if n == 'tongue': return m((1.55, -1.75, 2.10), (1.42, -1.50, 2.05)), m((.86, 0, 2.02), (.88, 0, 2.02)), 36, 0, 0
    if n == 'hot': return m((1.7, -4.2, 1.35), (1.55, -3.9, 1.35)), V(.15, 0, 1.18), 36, 0, 0
    if n == 'patch': a = -1.20 + .62 * e_; return V(.1 + 4.2 * math.cos(a), 4.2 * math.sin(a), 1.35 - .25 * e_), V(.10, 0, 1.18), 36, 0, 0
    if n == 'night': return m((1.9, -4.4, 1.05), (1.7, -4.0, 1.15)), m((.25, 0, 1.22), (.25, 0, 1.25)), 38, 0, 0
    if n == 'birth': return m((1.75, -1.35, 2.20), (1.50, -1.05, 2.18)), V(.56, 0, 2.07), 36, 0, 0
    if n == 'drop': q = ss(w(9, 'two') - .02, w(9, 'two') + .40, t); sh_ = .02 * ring(t - w(9, 'two') - .40, 9, 7); return m((-.35, -3.9, 1.35), (-.45, -2.9, .62), q) + V(0, 0, sh_), m((-.30, 0, 1.12), (-.66, 0, .46), q) + V(0, 0, sh_), 36, 0, 0
    if n == 'up': return m((.35, -1.9, .34), (.25, -2.0, .46)), m((-.62, 0, .32), (-.66, 0, .50)), 36, 0, 0
    if n == 'song': return m((.8, -4.9, 1.05), (.5, -4.7, 1.15)), m((.10, 0, 1.22), (.10, 0, 1.26)), 38, 0, 0
    if n == 'plate': return m((2.0, -2.6, 2.05), (1.8, -2.25, 1.98)), m((.80, 0, 1.92), (.82, 0, 1.92)), 40, 0, 0
    return m((.7, -5.0, 1.0), (.4, -4.3, .95)), m((.08, 0, 1.30), (.05, 0, 1.15)), 38, 0, 0
def cam2(t): e, a, fv, ro, _ = cam(t); return e, a, fv, ro + .01 * math.sin(t * 1.3), float(np.linalg.norm(e - a))
CMO = camera(F, cam2, 7.)

# ---------- labels: an arrow and a word, held in front of the camera; the sung words
DEP = 1.; LM = mat('label', C('111111'), rough=1., emit=1., emitcol=C('FFFFFF')); LO = mat('labelo', C('1A1210'), rough=1.)
def toscreen(t, p):
    e, a, fv, ro, _ = cam2(t); z = (np.asarray(a) - e) / np.linalg.norm(np.asarray(a) - e); x = np.cross(z, (0, 0, 1)); x /= np.linalg.norm(x); y = np.cross(x, z); d = np.asarray(p) - e; u_, v_ = d @ x / (d @ z), d @ y / (d @ z); c, s = math.cos(ro), math.sin(ro); return V(u_ * c + v_ * s, -u_ * s + v_ * c)
def label(s, anchor, off, t0, t1, size=.040):
    """off: where the word stands from the thing, in halves of the picture's height."""
    o = text(s, size, LM, .0005); o2 = text(s, size, LO, .0004, size * .075); o2.parent = o; o2.location = (0, 0, -.002); X, q = lathe([(.0022, 0), (.0022, .84), (.0075, .84), (.0001, 1.)], 12); ar = mesh('arrow', X, q, mats=[LM]); X, q = lathe([(.0042, -.01), (.0042, .82), (.0110, .815), (.0002, 1.03)], 12); ab = mesh('arrowb', X * [1, .3, 1], q, mats=[LO])
    for z in (o, ar, ab): z.parent = CMO; z.visible_shadow = z.visible_diffuse = z.visible_glossy = False
    o2.visible_shadow = False
    def pts(t):
        if not t0 <= t < t1: return None
        p = toscreen(t, anchor(t)); h = math.tan(math.radians(cam2(t)[2]) / 2); return p, p + V(*off) * h, back((t - t0) / .13, 2.) * h / .306
    def ft(t): q = pts(t); return None if q is None else T(q[1][0], q[1][1], -DEP) @ S(q[2])
    def fa(t, dz):
        q = pts(t)
        if q is None: return None
        p, b, k = q; d = p - b; L_ = np.linalg.norm(d); d = d / L_; s0 = b + d * (.034 + .018 * abs(d[0]) * len(s) * .55); L_ = max(.02, np.linalg.norm(p - s0) - .012); M = np.eye(4); M[:3, 2] = [d[0], d[1], 0]; M[:3, 0] = [d[1], -d[0], 0]; M[:3, 1] = [0, 0, 1]; M[:3, 3] = [s0[0], s0[1], -DEP - dz]; M[:3, 1] = np.cross(M[:3, 2], M[:3, 0]); return M @ S(1, 1, L_ * min(1, k * .306 / math.tan(math.radians(cam2(t)[2]) / 2)))
    place(o, F, ft); place(ar, F, lambda t: fa(t, .0)); place(ab, F, lambda t: fa(t, .004))
def on(p, kind='w'):
    """A point of the rest pose, carried by the skin."""
    P = np.array([p], float)
    def f(t):
        q = big(t); return ap(q.get('head', T(NH)) @ T(-NH), P)[0] if kind == 'h' else ap(q.get('body', np.eye(4)), P)[0] if kind == 'b' else warp(q, P)[0]
    return f
e0 = lambda n: C_[n]
label('brain', on((.525, -.05, 2.12), 'h'), (-.30, .16), w(0, 'its') + .05, C_['heart'])
label('heart', on((.17, -.07, 1.03), 'b'), (.30, -.22), w(0, 'heart') - .1, C_['twice'])
label('2x', on((.42, -.06, 1.75)), (.26, -.10), w(0, 'twice') + .12, C_['ankle'], .060)
label('tight skin', on((.23, -.16, .22)), (.26, .22), w(1, 'compression') - .1, C_['thirst'])
gap = lambda t: V(1.16, 0, .20)
label('gap', gap, (.22, .20), w(2, 'reach') - .15, C_['split'])
label('valves', on((.41, -.05, 1.60)), (.28, .22), w(3, 'valves') - .05, w(3, 'park') - .08)
label('1 litre', on((.45, -.06, 1.72)), (.28, .20), w(3, 'park') - .05, C_['bones'], .046)
for j in range(7): label(str(j + 1), on(NB + (NH - NB) * ((j + .5) / 7) + V(-.05, -.02, 0)), (-.20, .0), w(4, 'seven') + .085 * j, C_['nerve'], .034)
label('throat', on((.60, 0, 1.99), 'h'), (.24, -.14), w(5, 'throat') - .1, w(5, 'by') + .0)
label('heart', on((.17, -.07, 1.03), 'b'), (.32, -.06), w(5, 'heart') - .1, w(5, 'four') - .05)
label('4.5 m', on(NB + (NH - NB) * .5 + V(.09, -.02, 0)), (.28, .04), w(5, 'four') - .02, C_['tongue'], .055)
label('2 m', lambda t: V(RX, .40, 2 * M_), (-.0 + .30, .20), w(9, 'two') - .05, C_['up'], .055)

WM = mat('sung', C('7A2A10'), rough=.35, coat=.3, emit=.95, emitcol=C(J.get('sungcol', 'FFD23B'))); WE = mat('sunge', C('6A1B2E'), rough=.5, emit=.2)
for g in J['lines']:
    big_ = g.get('big', [1] * 9); y0 = g.get('y', .335); h = g.get('h', .135); off = at(g['off'])
    for r_, row in enumerate(g['rows']):
        obs = []
        for s, ts in row:
            z = h * big_[r_]; o = text(s, z, WM, z * .10); o.data.align_y = 'BOTTOM_BASELINE'; o.data.bevel_depth = z * .02; o2 = text(s, z, WE, z * .15, z * .045); o2.data.align_y = 'BOTTOM_BASELINE'; o2.parent = o; o2.location = (0, 0, -z * .12); obs.append((o, at(ts), z)); o.visible_shadow = o2.visible_shadow = False
        bpy.context.view_layer.update(); wi = [o.dimensions.x for o, _, _ in obs]; gp = obs[0][2] * .24; tot = sum(wi) + gp * (len(wi) - 1); fit = min(1., .49 / tot); x = -tot * fit / 2; yy = y0 - sum(h * .98 * big_[j] for j in range(1, r_ + 1))
        for (o, ts, z), b in zip(obs, wi):
            cx = x + b * fit / 2; x += (b + gp) * fit; o.parent = CMO
            place(o, F, lambda t, ts=ts, cx=cx, yy=yy, fit=fit, z=z: None if t < ts - .05 or t > off else T(cx, yy + .008 * bob(t), -DEP * 1.25 * .4245 / 1.25 / math.tan(math.radians(cam2(t)[2]) / 2) * 1.0) @ R('x', -.10) @ T(0, z * .35, 0) @ S(fit * back((t - ts + .05) / .13, 1.6) * (1 - ss(off - .05, off, t)) * (1 + .035 * bob(t))) @ T(0, -z * .35, 0))
linear(); draw(F, A.out, 'giraffe', still)
