"""The Night Light, part 1.   python film.py --frames 0,300 | 0-24 --scale 100 --spp 8 --out DIR
Always your own eyes. A cut is a blink. Times in seconds of the film; the song starts at SONG (Fixation 96.63). Sung words: only confirmed ones."""
from place import *
import json
F, FPS_ = FR, 30; SONG, S0 = 32.6, 96.63; END = 47.6; at = lambda s: SONG + s - S0
BEATS = [at(x) for x in (96.63, 97.116, 97.614, 98.115, 98.63, 99.112, 99.61, 100.091, 100.627, 101.117, 101.61, 102.114, 102.632, 103.116, 103.634, 104.101, 104.62, 105.113, 105.639, 106.085, 106.623, 107.108, 107.636)]; BP = .4992
DRUM = [at(x) for x in (96.63, 97.11, 97.57, 97.86, 98.37, 98.61, 99.11, 99.6, 99.85, 100.36, 100.6, 101.11, 101.86, 102.37, 102.62, 103.11, 103.86, 104.37, 104.61, 105.11, 105.61, 105.86, 106.37, 106.58, 107.11)]
beat = lambda t: (t - BEATS[1]) / BP
hit = lambda t, d=9.: max([math.exp(-d * (t - k)) * min(1, (t - k) / .03) for k in DRUM if k <= t] or [0])
T_B, T_C, T_D, T_E, T_F = at(98.08), at(100.50), at(103.50), at(105.70), at(107.80)      # the blinks of the song; the freeze
T_L, T_R, T_NB, T_TAG, T_ESC, T_WALK, T_SHUT, T_SLIT = 6.4, 8.4, 10.6, 13.1, 15.0, 19.4, 26.0, 28.6
CUTS.update(int(math.ceil(x * 30 - 1e-6)) for x in (T_L, T_TAG, T_NB, T_ESC, T_WALK, T_SLIT, SONG, T_B, T_C, T_D, T_E, T_F))
FF = sorted({g for x in F for g in (x - 1, x, x + 1)}); sing = json.load(open(os.path.join(HERE, 'sing.json'))) if os.path.exists(os.path.join(HERE, 'sing.json')) else []
def mouth(t): i = int((t - SONG) * 60); return sing[i] if 0 <= i < len(sing) else 0.
froz = lambda t: min(t, T_F)                                                       # the clock of everything but her
seg = lambda t: 'eyes' if t < T_L else 'look' if t < T_NB else 'nb' if t < T_TAG else 'tag' if t < T_ESC else 'esc' if t < T_WALK else 'walk' if t < T_SLIT else 'face' if t < SONG else 'a' if t < T_B else 'b' if t < T_C else 'c' if t < T_D else 'd' if t < T_E else 'e' if t < T_F else 'freeze'
SEG = {seg(f / 30) for f in FF}; show = lambda *n: bool(SEG & set(n))
def new(fn, *a, **k): b = set(bpy.data.objects); r = fn(*a, **k); return [o for o in bpy.data.objects if o not in b], r

# ---------- the building
world('16211F', .09); mall(24)
STEP = mesh('step', *cuboid((0, 0, 0), (.16, .62, .08), C('6E7274'), bev=.006), [M_('mallm', None, rough=.7)], smooth=False); STEP.location = (0, 0, -30); EX = 15.6
for i in range(16):                                                                # it runs up: every step comes to the top and goes flat
    o = inst(STEP, np.eye(4)); run = lambda t: .55 * max(0, t - T_ESC - .5) if t < SONG else 0.
    def sm(t, i=i): u = (i * .30 - run(t)) % 4.8; return T(EX - .3 + u, 0, -.10 - max(0, u - .35) * .63)
    place(o, F, sm)
L = []
for y in (-.74, .74): v, f, c = sculpt([(cap((EX - .7, y, .92), (EX + .2, y, .92), .05), C('1A1A1C'), 0), (cap((EX + .2, y, .92), (EX + 3.6, y, -1.25), .05), C('1A1A1C'), .05), (cap((EX - .75, y, .90), (EX - .75, y, .1), .05), C('1A1A1C'), .05)], (EX - .9, y - .1, -1.4), (EX + 3.8, y + .1, 1.1), .03); L += [(v, f, c), cuboid((EX + .3, y, .42), (1.0, .02, .42), C('6A7470'))]
mesh('rails', *merge(L), [M_('mallm')], smooth=False); SG_ = new(lambda: (sign('EVERYTHING', 9.2, 4.05, .30), sign('MUST STAY', 9.2, 3.35, .30)))[0]; [place(o, F, lambda t, M0=np.array(o.matrix_world): M0 if t < SONG else None) for o in SG_]

# ---------- beds and sleepers
fr, pl = bedframe(), pillow(); QU = []
for i in range(3):
    v, f, c = quilt(.42, 2.02, .50, .565, lambda x, y: sleeper(x, y), i, (60, 60)); o = mesh('quilt%d' % i, v, f, c, [CLOTH]); o.shape_key_add(name='b'); k = o.shape_key_add(name='sit'); w, _, _ = quilt(.42, 2.02, .50, .565, lambda x, y: .10 * (g2(y, .10, .10) + g2(y, -.10, .10)) * ss(.95, 1.15, x) * (1 - ss(1.75, 1.95, x)) - .012 * (1 - ss(.80, .95, x)), i, (60, 60)); k.data.foreach_set('co', w.astype('f4').ravel()); QU.append((o, k))
    for g in FF: k.value = ss(at(96.60) + .05 * i, at(96.95) + .05 * i, g / 30); k.keyframe_insert('value', frame=g)
PP = [person(h, p, 0., i) for i, (h, p) in enumerate((('3A2418', '7A8CA0'), ('1E1A1C', '9A6A5A'), ('8A6A3E', '6E8A72'), ('5A5450', '8A7A9A')))]; X, q = uv_sphere(1, 18, 12); MO = mesh('mo', X * [.012, .024, .030], q, mats=[M_('void', '0A0303', rough=.6)])
for o in [fr, pl, MO] + [a for a, _ in QU] + [b for p in PP for b in p]: o.location = (0, 0, -30)
def bed(i, B, sit=True, r=0.):
    """B(t): the bed's own frame, its pillow at x = 0. The sleeper turns up about the hips and faces the foot, singing."""
    o = inst(fr, np.eye(4)); place(o, F, B); o = inst(pl, np.eye(4)); place(o, F, B); o = inst(QU[i % 3][0], np.eye(4)); place(o, F, B); hip = T(.92, 0, .60)
    def P_(t):
        t = froz(t); up = back(clamp((t - at(96.60) - .04 * (i % 4)) / .34), 1.1) if sit else 0.; b = beat(t) + r; sw = math.sin(math.pi * b) * up; M = B(t)
        return None if M is None else M @ hip @ R('y', -1.52 * (1 - up) - .05 * sw * 0 + .04 * hit(t) * up) @ R('x', .10 * sw) @ R('z', math.pi) @ T(-.02, 0, -.32)
    for o_ in PP[(i * 7 + 1) % 4]: o = inst(o_, np.eye(4)); place(o, F, P_)
    if sit: o = inst(MO, np.eye(4)); place(o, F, lambda t: (lambda M: None if M is None or t < SONG else M @ T(-.094, 0, .862) @ S(1, 1, .12 + 1.0 * mouth(froz(t))))(P_(t)))
k = 0; near = seg
for x in (3.1, 5.9, 8.7, 11.5):                                                    # heads at the far end: when they sit up they look at us
    for y in (-3.9, -2.6, -1.38, 1.38, 2.6, 3.9):
        k += 1; B0 = T(x + 1.3 + rng.uniform(-.06, .06), y, 0) @ R('z', math.pi + rng.uniform(-.04, .04)); hidden = lambda t, y=y: (T_C <= t < T_E and abs(y) < 3.2) or (T_D <= t < T_E and y < 0)
        bed(k, lambda t, B0=B0, hidden=hidden: None if hidden(t) else B0)
if show('a', 'e', 'freeze'):
    for i, y in enumerate((-.80, .80)): bed(3 + i, lambda t, y=y: T(3.70, y, 0) @ R('z', math.pi) if t >= SONG and not T_C <= t < T_E else None)
for i, y in enumerate((-1.55, 1.55)): bed(1 + i, lambda t, y=y: T(-.82, y, 0) if t < T_ESC else None, sit=False)      # the two beside us, heads next to ours
TG = mesh('tag2', *cuboid((0, 0, 0), (.0015, .062, .038), C('D8C492'), bev=.0008), [M_('paper', None, rough=.9)], smooth=False)
for (s, w), y, x in zip(((1, '1998'), (-1, 'TUESDAY')), (1.55, -1.55), (-.10, -.10)):
    M = T(x - .02, y - s * .43, .845) @ R('z', s * 1.15) @ R('y', .55); put(TG if s > 0 else inst(TG, np.eye(4)), M); o = text(w, .046 if s > 0 else .031, M_('ink', '2A1712', rough=.8), .01); put(o, M @ T(-.003, 0, -.016 if s > 0 else -.011) @ TOUS); v, f, c = sculpt([(ell((0, 0, 0), (.052, .038, .018)), C('C89A7C'), 0)] + [(cap((.03, u, .0), (.10, u * 1.2, -.012), .0115, .009), C('C89A7C'), .006) for u in (-.028, -.009, .010, .028)] + [(cap((-.03, 0, 0), (-.20, 0, .0), .028, .034), C('C89A7C'), .03)], (-.25, -.08, -.05), (.14, .08, .05), .006); put(mesh('shand', v, f, c, [SKIN]), T(x + .0, y - s * .30, .800) @ R('z', -s * 1.25))

# ---------- us
OUR, _ = new(ours); HN, _ = new(hands, .55, .775)
right, left = [o for o in HN[:2]], HN[2:]; roll = lambda t: T(0, 0, 0)
for o in OUR + right: place(o, F, lambda t: None if T_D <= t < T_E else T(0, 0, .004 * math.sin(2 * math.pi * t / 3.6) * (t < T_F)))
def lift(t):
    k = ss(T_TAG - .1, T_TAG + .7, t) if t < T_ESC else 0.; c = V(.52, .172, .80); return None if T_D <= t < T_E else T(.07 * k, -.13 * k, .25 * k + .004 * math.sin(2 * math.pi * t / 3.6)) @ T(c) @ R('y', -.22 * k) @ R('z', -.12 * k + .05 * k * math.sin(3 * t)) @ T(-c)
for o in left: put_ = np.array(o.matrix_world); place(o, F, lambda t, M0=put_: (lambda L_: None if L_ is None else L_ @ M0)(lift(t)))

SHO, _ = new(lambda: mesh('shoulder', *(lambda q: (q[0], q[1], q[2] * np.where(np.floor((q[0][:, 0:1] - q[0][:, 1:2]) / .024) % 2 > 0, 1., .62)))(sculpt([(ell((0, 0, 0), (.13, .15, .13)), C('5E7C9A'), 0), (cap((0, 0, -.02), (-.22, -.10, -.10), .12, .12), C('5E7C9A'), .06), (cap((.02, .05, -.05), (.05, .12, -.3), .09, .08), C('5E7C9A'), .06)], (-.4, -.3, -.42), (.2, .3, .2), .009)), [CLOTH])); place(SHO[0], F, lambda t: T(.150, .355, .835 + .004 * math.sin(2 * math.pi * t / 3.6)) if T_B <= t < T_C else None)

# ---------- her: the parts are made once, at nought, and carried
HER, _ = new(goodnight, (0, 0), [(0, 0, 2.02), (0, 0, 2.3), (0, 0, 2.5)], np.eye(4), 1., None, 1.); gown = [o for o in HER if o.name.startswith('gown')][0]; old = [o for o in HER if o.name.startswith('neck')][0]; bpy.data.objects.remove(old); FACE = [o for o in HER if o != old and o != gown] if False else []
FACE = [o for o in bpy.data.objects if o.name.split('.')[0] in ('face', 'lash', 'rim', 'screw', 'slit', 'pin')]
def pose(t):
    """root (x, y, z), face 4x4 (-x is where she looks), hands: [(palm 4x4, curl, tap)] left of her = +y. Hand frames: x to the fingertips, z the back of the hand."""
    s = seg(t); b = beat(t); br = .012 * math.sin(1.7 * t); up = R('y', -.2); H = {}
    down = lambda x, y, z, a=0., c=.8: (T(x, y, z) @ R('z', a) @ R('y', .9), c, 0.)
    if s in ('look', 'tag', 'nb'): return (30, 0, -20), T(30, 0, -20), {}                          # when you look again she is gone
    if s == 'eyes': k = ss(4.3, 5.6, t); return (15.1, .1, 0), T(14.9 - .5 * k, .1 + .05 * math.sin(.8 * t), 2.55 + br + .10 * k) @ R('y', .08 + .10 * k) @ R('x', .55 * k), {}
    if s == 'esc': k = ss(T_ESC + .7, T_WALK + .1, t); x = mix(19.0, 15.1, k); z = -max(0, x - 15.6) * .63; return (x, 0, z), T(x - .15, .03 * math.sin(3 * t), z + 2.55) @ R('y', .10) @ R('x', .10 * math.sin(2.2 * t)), {-1: down(x - .45, -.74, z + 1.02), 1: down(x - .45, .74, z + 1.02)}
    if s == 'walk':
        K = [(T_WALK, (13.4, .1)), (21.6, (10.4, .35), 's'), (23.2, (10.4, .35)), (24.0, (7.3, -.35), 's'), (26.3, (7.3, -.30)), (T_SLIT, (4, 0), 's')]; x, y = keys(t, K); st = .03 * abs(math.sin(5 * t)) * (1 - bump(t, 21.4, 21.6, 23.2, 23.4)) * (1 - ss(23.9, 24.1, t)); g1, g2_ = bump(t, 21.4, 21.9, 23.0, 23.4), bump(t, 23.8, 24.25, 25.0, 25.35); f = V(x - .22, y, 2.5 + st)
        f = mix(f, V(9.9, 1.36, 1.55), g1); f = mix(f, V(7.0, -1.36, 1.55), g2_); lk = ss(25.32, 25.50, t); M = T(f) @ R('z', -.9 * g1 + .9 * g2_) @ R('y', -.55 * max(g1, g2_) + .06) @ R('x', .35 * lk * math.sin(0) + .42 * lk)
        A_ = down(x - .30, y + .55, 1.5); Bq = down(x - .30, y - .55, 1.5); tuck = lambda P, g_, q_: (slerp_p(P[0], T(*q_) @ R('y', 1.1), g_), mix(P[1], 1.0, g_), 0.); return (x, y, st), M, {1: tuck(A_, g1, (9.7, 1.05, .92)), -1: tuck(Bq, g2_, (6.9, -1.05, .92))}
    if s == 'face':
        w = ss(31.2, 31.55, t); f = T(.98 + .02 * math.sin(1.1 * t), -.05, 1.38 + br * .6 - .05 * ss(T_SLIT, 30.2, t)) @ R('z', .10) @ R('y', -.30) @ R('x', .12 + .05 * math.sin(.9 * t)); f = slerp_p(f, T(1.55, -.05, 1.75) @ R('y', -.45), w); tw = sum(ss(x, x + .16, t) for x in (31.60, 31.95, 32.30)) * .7
        return (2.35, -.50, 0), f, {1: (T(1.20, .27, 1.07) @ R('y', .75) @ R('z', .15), .62, 0.), -1: (slerp_p(T(1.7, -.75, 1.2) @ R('y', .4), T(1.25, -.42, 2.05) @ R('y', -1.2) @ R('x', tw), w), .55, 0.)}
    if s in ('a', 'c', 'e'):
        u = froz(t); q = [math.sin(math.pi * (beat(u) + z)) for z in (0, 1)]; k = hit(u); x0 = 5.35; fa = T(5.05, .05 * math.sin(math.pi * beat(u) / 2), 2.62 - .05 * k) @ R('y', .08) @ R('x', .16 * math.sin(math.pi * beat(u) / 2)); Hn = {s_: (T(4.75, s_ * (1.02 + .10 * q[s_ > 0]), 2.62 + .20 * q[s_ > 0]) @ R('y', -1.35) @ R('x', s_ * .2), .12 + .25 * k, 0.) for s_ in (-1, 1)}
        if s == 'c': spin = -.35 * beat(u); fa = T(5.2, 0, 2.62 - .05 * k) @ R('z', .5 * math.sin(spin)) @ R('y', .08)
        if s == 'e': g_ = ss(at(106.55), T_F, t) ** 1.6; fa = slerp_p(fa, T(.80, .0, 1.38) @ R('y', -.12) @ R('x', -.10), g_); Hn = {s_: (slerp_p(h[0], T(4.7, s_ * .7, 1.5) @ R('y', .9), ss(at(106.2), at(106.8), t)), .4, 0.) for s_, h in Hn.items()}; return (mix(5.35, 2.35, g_), .55 * g_, 0), fa, Hn
        return (x0, 0, 0), fa, Hn
    if s == 'b': k = [bump((beat(t) * 1) % 1, 0, .08, .16, .34) if int(beat(t)) % 4 == j else 0. for j in range(4)]; return (.95, 1.95, 0), T(.86, .72, 1.41 + br) @ R('z', .80) @ R('y', -.12) @ R('x', .22 + .10 * math.sin(math.pi * beat(t) / 2)), {-1: (T(.250, .460, 1.03) @ R('z', 3.95) @ R('y', .25), .58, k), 1: down(1.1, 2.3, 1.3)}
    if s == 'd': return (30, 0, -20), T(30, 0, -20), {}
    k = clamp((t - T_F) / 2.6); return (2.35, .55, 0), T(.68 - .035 * k, .0, 1.355) @ R('y', -.12) @ R('x', -.10 + .05 * k), {-1: (T(1.02, -.44, 1.13) @ R('z', 3.05) @ R('y', .55), .55, 0.)}
def slerp_p(A_, B_, k): M = slerp(A_, B_, clamp(k)); M[:3, 3] = mix(A_[:3, 3], B_[:3, 3], clamp(k)); return M
lidk = lambda t: ss(T_F + .35, T_F + 1.15, t)
for o in FACE:
    n = o.name.split('.')[0]; M0 = np.array(o.matrix_world); place(o, F, (lambda t, M0=M0: pose(t)[1] @ M0) if n not in ('slit', 'pin') else (lambda t, M0=M0, n=n: None if lidk(t) < .02 else pose(t)[1] @ T(0, 0, .047) @ S(1, 1, lidk(t)) @ T(0, 0, -.047) @ M0))
place(gown, F, lambda t: (lambda p: T(*p) @ R('z', .05 * math.sin(3 * t) * (t < T_F)))(pose(t)[0]))
X, q = uv_sphere(1, 14, 10); RG = [mesh('ring%d' % i, X * [.015, .040, .040], q, mats=[M_('goose%d' % i, h, rough=.28, metal=.75)]) for i, h in enumerate(('B8A27A', '6A5A40'))]; from_ = __import__('scipy.interpolate', fromlist=['x']).CubicSpline; memo = {}
def neck(t):
    k = round(t, 4)
    if k not in memo:
        r, fm, _ = pose(t); r = V(*r); e = fm[:3, 3] + fm[:3, :3] @ V(.14, 0, 0); a = r + V(0, 0, 2.02); d = np.linalg.norm(e - a); out = fm[:3, :3] @ V(1, 0, 0); far_ = ss(.8, 1.8, d); p1 = a + V(0, 0, .22 + .20 * far_); p3 = e + out * (.10 + .30 * far_) + V(0, 0, .28 * far_); p2 = (p1 + p3) / 2 + V(0, 0, .22 * far_); memo[k] = from_(np.linspace(0, 1, 5), np.array([a, p1, p2, p3, e]))
    return memo[k]
NR = 96
for i in range(NR):
    o = inst(RG[i % 2], np.eye(4)); u = i / (NR - 1)
    def rm(t, u=u): c = neck(t); d = c(min(1, u + .01)) - c(max(0, u - .01)); L_ = np.linalg.norm(c(np.linspace(0, 1, 9))[1:] - c(np.linspace(0, 1, 9))[:-1], axis=1).sum(); return frame(c(u), d) @ S(max(1., L_ / NR / .020), 1, 1)
    place(o, F, rm)
for o in RG: o.location = (0, 0, -30)
cols = [np.array(C(h)) * .8 for h in PAL[0]]; bone = np.array(C('A88A72')); up_ = mesh('upper', *sculpt([(cap((0, 0, 0), (.75, 0, 0), .105, .085), cols[0], 0)], (-.15, -.15, -.15), (.90, .15, .15), .02), [CLOTH]); lo_ = mesh('lower', *sculpt([(cap((0, 0, 0), (.62, 0, 0), .085, .092), cols[2], 0), (cap((.58, 0, 0), (.80, 0, 0), .030, .030), bone, .0)], (-.12, -.15, -.15), (.90, .15, .15), .016), [CLOTH])
pm = mesh('palm', *sculpt([(ell((0, 0, 0), (.066, .056, .026)), bone, 0), (cap((-.10, 0, 0), (-.03, 0, 0), .028, .032), bone, .02)] + [(ell((.045, u, .004), (.02, .014, .016)), bone, .01) for u in (-.042, -.014, .014, .042)], (-.16, -.09, -.06), (.10, .09, .06), .005), [SKIN]); SL = (.115, .100, .085); sg = [mesh('seg%d' % i, *sculpt([(cap((0, 0, 0), (L_, 0, 0), a, b_), bone, 0), (ell((0, 0, 0), (a * 1.15,) * 3), bone, .004)], (-.03, -.03, -.03), (L_ + .03, .03, .03), .0035), [SKIN]) for i, (L_, a, b_) in enumerate(zip(SL, (.0165, .0150, .0135), (.0145, .0130, .0115)))]
X, q = lathe([(.0205, -.024), (.0225, -.022), (.0195, -.018), (.0175, .014), (.012, .024), (0, .027)], 20); thb = mesh('thim', X[:, [2, 0, 1]], q, C('D8D8DC'), [M_('steel', None, rough=.3, metal=.8)])
for o in [up_, lo_, pm, thb] + sg: o.location = (0, 0, -30)
for s_ in (-1, 1):
    def arm(t, s_=s_):
        r, _, H = pose(t)
        if s_ not in H: return None
        M, c, tap = H[s_]; sh = V(*r) + V(0, s_ * .24, 1.70); w = M[:3, 3] - M[:3, 0] * .10; el = ik(sh, w, .75, .80, V(.5, s_ * .8, -.35)); return sh, el, w, M, c, tap
    A1, A2, PM = inst(up_, np.eye(4)), inst(lo_, np.eye(4)), inst(pm, np.eye(4)); place(A1, F, lambda t, a=arm: (lambda q: None if q is None else frame(q[0], q[1] - q[0]) @ S(np.linalg.norm(q[1] - q[0]) / .75, 1, 1))(a(t))); place(A2, F, lambda t, a=arm: (lambda q: None if q is None else frame(q[1], q[2] - q[1]) @ S(np.linalg.norm(q[2] - q[1]) / .80, 1, 1))(a(t))); place(PM, F, lambda t, a=arm: (lambda q: None if q is None else q[3])(a(t)))
    for j in range(4):
        def fing(t, n, a=arm, j=j):
            q = a(t)
            if q is None: return None
            tp = q[5][j] if q[5] else 0.; M = q[3] @ T(.050, (j - 1.5) * .029, .002) @ R('z', (j - 1.5) * .17 * (1.2 - q[4])); cu = q[4] * (1 + .12 * math.sin(j * 2.1)) - .55 * tp
            for i in range(n + 1): M = M @ R('y', (.15 + 1.0 * cu) * (.7, 1., .8)[i]); M = M if i == n else M @ T(SL[i], 0, 0)
            return M
        for n in range(3): o = inst(sg[n], np.eye(4)); place(o, F, lambda t, n=n, f=fing: f(t, n))
        o = inst(thb, np.eye(4)); place(o, F, lambda t, f=fing: (lambda M: None if M is None else M @ T(SL[2] - .004, 0, 0))(f(t, 2)))

# ---------- the mobile and the sung words
wm = M_('plastic', 'FFE2A8', rough=.3, coat=.6, emit=1.5); hoop = mesh('hoop', *sculpt([(torus((0, 0, 0), .60, .014), C('D8D0BC'), 0)], (-.7, -.7, -.05), (.7, .7, .05), .014), [M_('rim', None, rough=.35, coat=.5)]); place(hoop, F, lambda t: T(2.55, 0, 3.42) if t < T_C or t >= T_E else None); STR = mesh('str', *lathe([(.0032, 0), (.0032, 1)], 6), mats=[M_('paper')]); STR.location = (0, 0, -30)
def hung(rows, t0, t1, C_, yaw=0., k=1., m=wm):
    """rows: [(word, when, y, z, size)] hanging in front of us; each drops in on its string when it is sung and swings."""
    for w, ts, y, z, s in rows:
        ts = at(ts); o = text(w, s * k, m, .10); bpy.context.view_layer.update(); hw = o.dimensions.x / 2; ph = rng.uniform(0, 6)
        def wf(t, ts=ts, y=y, z=z, ph=ph):
            if not (max(t0, ts - .05) <= t < t1): return None
            u = froz(t); d = back(clamp((u - ts + .05) / .16), 1.8); return C_ @ R('z', yaw) @ T(0, y * k, (z + .55 * (1 - d) + .012 * hit(u)) * k) @ R('x', .05 * math.sin(2.6 * u + ph) + .14 * ring(u - ts, 2.6, 4)) @ R('z', .10 * math.sin(1.9 * u + ph))
        place(o, F, lambda t, f=wf: (lambda M: None if M is None else M @ TOUS)(f(t)))
        for e in (-1, 1): st = inst(STR, np.eye(4)); place(st, F, lambda t, f=wf, e=e, hw=hw, s=s: (lambda M: None if M is None else T(M[:3, 3] + M[:3, :3] @ V(0, e * hw * .7, s * k * .7)) @ S(1, 1, 1.6))(f(t)))
hung([('THEY', 96.75, .33, 1.02, .19), ('ONLY', 96.85, -.33, 1.04, .19), ('VISIT ME', 96.95, .02, .76, .21), ("WHEN I'M", 97.25, -.02, .53, .175), ('SLEEPING,', 97.61, .02, .27, .21)], SONG, T_B, T(2.45, 0, 2.03))
YB = .735; QB = T(1.40 * math.cos(YB), 1.40 * math.sin(YB), 1.45) @ R('z', YB); hung([('TALKING TO ME', 98.11, .0, .93, .165), ('ON MY SHOULDER', 98.67, .0, .69, .155)], T_B, at(99.27), QB, 0., .76); hung([("LIKE DAMN IT'S", 99.31, .0, .93, .16), ('A DEMON.', 99.97, .0, .66, .22)], at(99.27), T_C, QB, 0., .76)
hung([("STILL THINKIN'", 105.79, .0, 1.02, .18), ('BOUT STRESS', 106.31, .0, .77, .19), ("WHILE I'M", 106.85, .0, .53, .175), ('BREATHING.', 107.11, .0, .27, .21)], T_E, T_F, T(2.45, 0, 2.03))
star = [(0, (.10 if k % 2 == 0 else .042) * math.sin(k * math.pi / 5), (.10 if k % 2 == 0 else .042) * math.cos(k * math.pi / 5)) for k in range(10)]; v = np.array([(-.012, y, z) for _, y, z in star] + [(.012, y, z) for _, y, z in star] + [(-.03, 0, 0), (.03, 0, 0)]); f = [(k, (k + 1) % 10, 20) for k in range(10)] + [((k + 1) % 10 + 10, k + 10, 21) for k in range(10)] + [(k, k + 10, (k + 1) % 10 + 10, (k + 1) % 10) for k in range(10)]; SM = mesh('star', v, f, C('FFE2A8'), [wm], smooth=False); SM.location = (0, 0, -30)
for i in range(6):
    o, s2 = inst(SM, np.eye(4)), inst(STR, np.eye(4)); zz = 2.78 - .16 * (i % 3)
    def sf(t, i=i, zz=zz): a = 6.283 * i / 6 + .1 + .55 * max(0, froz(t) - SONG + .8); y = .98 * math.sin(a); return T(2.75 + .6 * math.cos(a), y * 1.05, zz) @ R('z', a) if abs(y) > .52 and (T_SLIT < t < T_B or t >= T_E) else None
    place(o, F, sf); place(s2, F, lambda t, f=sf: (lambda M: None if M is None else T(M[:3, 3] + V(0, 0, .09)) @ S(1, 1, 1.2))(f(t)))
if show('c'):                                                                      # the beds go round her, a word on each
    WC = [("FILLIN'", 100.53), ('THE VOID', 100.85), ('LIKE A', 101.29), ('HEATHEN,', 101.59), ("DON'T", 102.03), ('EVEN KNOW', 102.25), ("WHAT'S THE", 102.67), ('REASON.', 103.09)]; ph = lambda t: -1.0 + sum(back(clamp((t - at(s_) + .10) / .17), .8) for _, s_ in WC) + .05 * (t - T_C)
    for i, (w, ts) in enumerate(WC):
        an = lambda t, i=i: math.pi + (i - ph(t)) * .7854; B = lambda t, an=an: T(5.7, 0, 0) @ R('z', an(t)) @ T(1.75, 0, 0) if T_C <= t < T_D else None; bed(i, B); o = text(w, .34, wm, .10); bpy.context.view_layer.update(); fit = min(1., 0.92 / o.dimensions.x); pn = mesh('board', *cuboid((0, 0, 0), (.02, .74, .20), C('6A2E22'), bev=.015), [M_('mallm')], smooth=False); Wm = lambda t, B=B, i=i: (lambda M: None if M is None else M @ T(2.12, 0, .80 + .03 * hit(t)) @ R('z', math.pi))(B(t)); place(pn, F, lambda t, W=Wm: (lambda M: None if M is None else M @ T(.03, 0, .10))(W(t))); place(o, F, lambda t, W=Wm, fit=fit: (lambda M: None if M is None else M @ T(0, 0, -.02) @ TOUS @ S(fit))(W(t)))
if show('d'):                                                                      # the shops: you, asleep, in every window
    WY = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]) @ np.diag([1, 1, 1, 1.]); WY = np.array([[-1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]); CX = lambda t: 5.9 + .30 * (t - T_D) + 4.1 * ss(at(104.52), at(104.86), t)
    for i, (x, rows) in enumerate(((6.1, (('STUCK IN', 103.53), ('MY OWN', 103.87), ('HEAD', 104.45))), (10.3, (("LIKE IT'S", 104.73), ('TREASON,', 105.11))))):
        Y0 = -5.05; [mesh('frame2', *cuboid((x + a, Y0, z), (hx, .10, hz), C('3A4442'), bev=.01), [M_('mallm')], smooth=False) for a, z, hx, hz in ((-1.42, 1.3, .10, 1.3), (1.42, 1.3, .10, 1.3), (0, 3.15, 1.52, .72))]; mesh('room', *cuboid((x, Y0 - 1.7, 1.3), (1.5, .04, 1.4), C('7A4A3A')), [M_('mallm')], smooth=False); mesh('fl2', *cuboid((x, Y0 - .8, .02), (1.5, .9, .03), C('5A4636')), [M_('mallm')], smooth=False); BB = T(x + 1.0, Y0 - .75, .10) @ R('z', math.pi); [put(inst(o_, np.eye(4)), BB) for o_ in (fr, pl)]; qo = mesh('q2', *quilt(.42, 2.02, .50, .565, lambda x_, y_: sleeper(x_, y_), 0, (70, 60)), [CLOTH]); put(qo, BB); [put(inst(o_, np.eye(4)), BB @ T(.92, 0, .60) @ R('y', -1.52) @ R('z', math.pi) @ T(-.02, 0, -.32)) for o_ in PP[1]]
        lamp('POINT', 'win', (x - .2, Y0 - .9, 1.9), (0, 0, 0), C('FF8A3A'), 60, .15); slat = mesh('slat', *cuboid((0, 0, 0), (1.34, .03, .062), C('7E8884'), bev=.012), [M_('slat', None, rough=.35, metal=.5)], smooth=False)
        for k in range(20):
            o = inst(slat, np.eye(4))
            def slf(t, k=k, i=i, x=x): op = clamp(sum(.52 * ss(d, d + .10, t) for d in DRUM if d >= T_D + (.0 if i == 0 else .9)) ) if t >= T_D else 0.; op -= .10 * hit(t, 6) * (op > .3); z = .08 + .125 * k + 2.45 * op; return T(x, -5.00, min(z, 2.55 + .0 * k)) if z < 2.60 else None
            place(o, F, slf)
        slat.location = (0, 0, -30)
        for r, (w, ts) in enumerate(rows): n = len(rows); o = text(w, .40, wm, .08); bpy.context.view_layer.update(); fit = min(1., 2.1 / o.dimensions.x); place(o, F, lambda t, x=x, r=r, n=n, ts=ts, fit=fit: T(x, -4.88, 2.62 + (n - 1 - r) * .42) @ WY @ S(fit * back(clamp((t - at(ts) + .05) / .14), 1.8)) if at(ts) - .05 <= t < T_E else None)
if show('freeze'):
    X, q = uv_sphere(1, 6, 5); L = []
    for i in range(1300): k = rng.random(); p = V(.10 + .75 * k, rng.normal(0, .05 + .30 * k), 1.02 + rng.normal(0, .03 + .22 * k)); L.append((X * rng.uniform(.0005, .0017) + p, q, (1, 1, 1)))
    o = mesh('breath', *merge(L), [M_('frost', 'E6F6FF', rough=.2, emit=.8)]); place(o, F, lambda t: T(.004 * max(0, t - T_F), 0, 0) if t >= T_F else None)

# ---------- light. The air is in the materials: everything goes under with distance, and nothing is left to noise
def keyed(o, fn, at_=None):
    for g in FF:
        o.data.energy = fn(g / 30); o.data.keyframe_insert('energy', frame=g)
        if at_: o.location = at_(g / 30); o.keyframe_insert('location', frame=g)
cold = lambda t: ss(at(106.0), T_F, t); DIM = lambda t: 1 - .8 * cold(t); PW = dict(eyes=1500, look=1300, tag=0, nb=900, esc=1500, walk=520, face=3.6, a=330, b=3.6, c=420, d=0, e=330, freeze=1.2)
def glow_at(t): r, m, _ = pose(t); s = seg(t); return tuple(m[:3, 3] + m[:3, :3] @ (V(-.36, .0, -.36) if s in ('face', 'b', 'freeze') else V(-.75, 0, -.08)))
g_ = lamp('POINT', 'g', (0, 0, 0), (0, 0, 0), C('FF7A28'), 1, .22); keyed(g_, lambda t: mix(PW[seg(t)], 1.4, cold(t) if seg(t) == 'e' else 0) * (1 + .03 * math.sin(23 * t) * (t < T_F)), glow_at)
keyed(lamp('AREA', 'up', (17.5, 0, .3), (12, 0, 3), ORANGE_, 1, 1.2), lambda t: 900 * (t < T_L) + (260 + 900 * ss(T_ESC + .2, T_ESC + 3, t)) * (T_L <= t < T_WALK)); keyed(lamp('AREA', 'sky', (5.5, 0, 6.2), (5, 0, 0), C('8FC0BC'), 1, 6.), lambda t: {'face': 70, 'b': 80, 'freeze': 230, 'd': 160}.get(seg(t), 230)); keyed(lamp('AREA', 'me', (-.9, .9, 2.1), (.7, 0, .7), C('9CC4BE'), 1, .8), lambda t: {'face': 3, 'b': 13, 'freeze': 9, 'tag': 60, 'a': 60, 'c': 60, 'e': 60}.get(seg(t), 20)); keyed(lamp('AREA', 'back', (4.2, 1.8, 2.8), (1.4, 0, 1.3), C('9CCCC8'), 1, 1.2), lambda t: {'face': 60, 'b': 45, 'freeze': 130}.get(seg(t), 0)); keyed(lamp('POINT', 'mob', (2.0, 0, 2.3), (0, 0, 0), C('FFB060'), 1, .3), lambda t: 14 * DIM(t) if seg(t) in 'ae' else 0); keyed(lamp('AREA', 'nbl', (.2, 0, 2.2), (.4, 1.5, .8), C('A8CCC4'), 1, .7), lambda t: 60 if seg(t) in ('nb', 'look') else 0); keyed(lamp('AREA', 'shopl', (8.5, -1.6, 3.6), (8.5, -5.2, 1.6), C('9CC4BE'), 1, 2.), lambda t: 240 if seg(t) == 'd' else 0)
FOG = {}; fc = lambda t: mix(np.array(C('4A1A08')) * (.35 if seg(t) == 'tag' else 1.0), np.array(C('20343A')), cold(t)) if seg(t) not in ('face', 'b', 'd', 'nb', 'look') else np.array(C('0E1615'))
for m in bpy.data.materials:                                                       # colour of the air, and how thick
    nt = m.node_tree; out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL']
    if not out or not out[0].inputs['Surface'].links: continue
    src = out[0].inputs['Surface'].links[0].from_socket; N, K_ = nt.nodes.new, nt.links.new; cd, mu, ex, sb, mx, em, lp, m2 = N('ShaderNodeCameraData'), N('ShaderNodeMath'), N('ShaderNodeMath'), N('ShaderNodeMath'), N('ShaderNodeMixShader'), N('ShaderNodeEmission'), N('ShaderNodeLightPath'), N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = -.062; ex.operation = 'EXPONENT'; sb.operation = 'SUBTRACT'; sb.inputs[0].default_value = 1.; m2.operation = 'MULTIPLY'; K_(cd.outputs['View Distance'], mu.inputs[0]); K_(mu.outputs[0], ex.inputs[0]); K_(ex.outputs[0], sb.inputs[1]); K_(sb.outputs[0], m2.inputs[0]); K_(lp.outputs['Is Camera Ray'], m2.inputs[1]); K_(m2.outputs[0], mx.inputs[0]); K_(src, mx.inputs[1]); K_(em.outputs[0], mx.inputs[2]); K_(mx.outputs[0], out[0].inputs['Surface'])
    for g in FF: em.inputs[0].default_value = (*fc(g / 30), 1); em.inputs[0].keyframe_insert('default_value', frame=g)
hm = bpy.data.materials.new('halo'); hm.use_nodes = True; nt = hm.node_tree; nt.nodes.clear(); N, K_ = nt.nodes.new, nt.links.new; tc, vm, rp, em, tr, ad, ot = N('ShaderNodeTexCoord'), N('ShaderNodeVectorMath'), N('ShaderNodeValToRGB'), N('ShaderNodeEmission'), N('ShaderNodeBsdfTransparent'), N('ShaderNodeAddShader'), N('ShaderNodeOutputMaterial'); vm.operation = 'LENGTH'; K_(tc.outputs['Object'], vm.inputs[0]); K_(vm.outputs['Value'], rp.inputs[0]); E_ = rp.color_ramp.elements; E_[0].position = .0; E_[0].color = (.75, .20, .040, 1); E_[1].position = 1.; E_[1].color = (0, 0, 0, 1)
for p_, c_ in ((.16, (.36, .085, .016, 1)), (.42, (.085, .019, .004, 1))): e_ = E_.new(p_); e_.color = c_
K_(rp.outputs[0], em.inputs[0]); K_(em.outputs[0], ad.inputs[0]); K_(tr.outputs[0], ad.inputs[1]); K_(ad.outputs[0], ot.inputs[0]); a = np.linspace(0, 2 * np.pi, 48, endpoint=False); halo = mesh('halo', np.r_[[[0, 0, 0]], np.c_[np.zeros(48), np.cos(a), np.sin(a)]], [(0, i + 1, (i + 1) % 48 + 1) for i in range(48)], mats=[hm], smooth=False); halo.visible_shadow = halo.visible_diffuse = halo.visible_glossy = False
HS = lambda t: {'eyes': 7., 'nb': 0, 'esc': 6., 'walk': 4., 'a': 2.6, 'c': 2.8, 'e': 2.6 * (1 - cold(t))}.get(seg(t), 0)

# ---------- the camera: your head on the pillow
E0 = V(-.18, 0, 1.13)
def cam_(t):
    u = froz(t); s = seg(t); br = V(0, .004 * math.sin(1.3 * u), .007 * math.sin(2 * math.pi * u / 3.6)); e = E0 + br
    if s == 'eyes': k = ss(0, 5, t); return e, V(3.0, -.02, mix(1.10, 1.17, k)), mix(64, 58, k), 1.1 if t < 2.2 else 3.5
    if s == 'look': k = ss(T_L, T_L + .7, t); k2 = ss(T_R - .15, T_R + .55, t); an = mix(mix(.1, 1.66, k), -1.66, k2); return e, e + V(2 * math.cos(an), 2 * math.sin(an), -.40), 54, 1.45
    if s == 'tag': k = ss(T_TAG, T_TAG + .9, t); return e, mix(V(2, .02, .95), V(1.0, .07, 1.02), k), mix(56, 44, k), .62
    if s == 'nb': k = ss(T_NB, T_NB + .35, t); k2 = ss(T_NB + 1.0, T_NB + 1.35, t); a_ = mix(V(-.17, 1.18, .85), V(-.17, -1.18, .85), k2); return e, a_, 26, float(np.linalg.norm(a_ - e))
    if s == 'esc': return e, V(15, 0, mix(1.05, 1.65, ss(T_ESC + .6, T_WALK, t))), mix(30, 20, ss(T_ESC, T_WALK, t)), 14.5
    if s == 'walk': r = pose(t)[0]; return e, V(r[0], r[1] * .6, 1.42), float(keys(t, [(T_WALK, 28), (23.2, 30), (25.2, 40), (26.3, 38)])), r[0]
    if s == 'face': return e, V(1.2, -.01, 1.30 + .28 * ss(31.2, 31.7, t)), 58, 1.02
    if s in ('a', 'e'): k = clamp((t - (SONG if s == 'a' else T_E)) / 2.); kf = ss(at(106.6), T_F, t) if s == 'e' else 0; return e + V(.10 * k, 0, 0), mix(V(3.0, 0, 1.64), V(1.0, .0, 1.22), kf), mix(66, 60, kf), mix(2.7, .85, kf)
    if s == 'b': k = clamp((t - T_B) / 2.4); an = .70 - .06 * k; return e, e + V(math.cos(an), math.sin(an), .13), 64, .85
    if s == 'c': return e + V(.1, 0, .22), V(4.4, 0, 1.52), 62, 1.9
    if s == 'd': x = CX(t); return V(x, -1.15, 1.35), V(x + .06, -5.0, 1.96), 64, 3.9
    k = clamp((t - T_F) / 3.); return E0 + V(.02 * k, 0, 0), V(1.0, .0, 1.22), 60 - 1.5 * k, .72
def cam(t): e, a, fov, foc = cam_(t); q = .010 * math.exp(-8 * (t - SONG)) if t > SONG else 0; return e + V(0, 0, math.sin(70 * t)) * q, a, float(fov), 0., float(foc)
camera(F, cam, 5.0); place(halo, F, lambda t: (lambda m, k: None if k < .05 else frame(m[:3, 3] + (lambda d: d / np.linalg.norm(d) * .22)(m[:3, 3] - cam_(t)[0]), m[:3, 3] - cam_(t)[0]) @ S(k))(pose(t)[1], HS(t)))
linear(); sc.cycles.transparent_max_bounces = 16; draw(F, A.out, 'night', STILL)
for f in glob.glob(os.path.join(tempfile.gettempdir(), 'hdt_*_%d.pc2' % os.getpid())): os.remove(f)
