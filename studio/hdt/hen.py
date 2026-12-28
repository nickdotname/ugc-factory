"""If a chicken eats corn, it drops an egg. If a chicken eats a speaker, it drops a beat.   python hen.py --frames 0,40,90 --scale 50 --spp 16 --out DIR
One camera, no cut, the last frame runs into the first. Times: hen.json (the voice), the song's own words and kicks."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hen_set import *
A = args(); J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hen.json'))); W = J['say']; D = J['drop']; END = J['frames'] / FPS
at = lambda s: D + s - J['at']                                                  # a second of the song -> a second of the film
KICKS = [at(x) for x in J['kicks']]; kick = lambda t, d=8.: max([math.exp(-d * (t - k)) * min(1, (t - k) / .03) for k in KICKS if k <= t] or [0])
BEATS = [at(x) for x in J['beats']]
def hop(t, h=1., n=1, off=0):
    """One jump a beat (or every nth), as a height 0..h and a squash."""
    B = BEATS[off::n]; i = int(np.searchsorted(B, t)) - 1
    if i < 0 or i + 1 >= len(B): return 0., 0.
    x = (t - B[i]) / (B[i + 1] - B[i]); y = clamp((x - .12) / .76); return h * 4 * y * (1 - y), .30 * (math.exp(-((x) / .09) ** 2) + math.exp(-((x - 1) / .09) ** 2)) - .12 * math.sin(math.pi * y) ** 2
def bob(t): i = int(np.searchsorted(BEATS, t)) - 1; return 0. if i < 0 or i + 1 >= len(BEATS) else .5 + .5 * math.cos(2 * math.pi * (t - BEATS[i]) / (BEATS[i + 1] - BEATS[i]))
F, still = frames(A.frames); sc = begin(A.scale, A.spp, 0 if still and A.blur == .5 else A.blur); rng = np.random.default_rng(8)
E0, C2, GULP = W['drops1'], W['eats2'], W['speaker'] + .12                       # the egg; she sees the speaker; it goes down
CRY, MORE, THREW, LIFE, CARE, SIT, BEER = (at(x) for x in (86.71, 88.21, 90.13, 91.03, 92.80, 95.30, 98.10)); BARN, LAND = at(88.21), at(91.07); STEP2 = lambda t: ss(BARN - .02, BARN + .10, t) * (1 - ss(END - .75, END - .35, t)); STEP3 = lambda t: ss(LAND, LAND + .15, t) * (1 - ss(END - .8, END - .45, t)); NIGHT = lambda t: ss(D - .03, D + .10, t) * (1 - ss(END - .75, END - .25, t))

# ---------- the hen
hen = Hen(); hen.make('hen', hen.mats())
R0 = V(.30, 0, 1.13); PECK = V(.665, 0, .285)
def tw(t): return t - END if t > END - .001 else t                              # the last frames are the first ones
def hen_p(t):
    n = ss(D - .02, D + .06, t) * (1 - ss(END - .6, END - .2, t)); k = kick(t) * n; b = bob(t) * n; p = {}
    strain = bump(t, W['it2'] - .1, W['beat'] - .05, D - .02, D + .05); shake = strain ** 2 * math.sin(t * 95) * .016
    chew = bump(t, .62, .70, 1.05, 1.2) * math.sin(t * 34)
    H = [(0, PECK + V(0, 0, .02)), (.13, PECK + V(.015, 0, -.045), 'i'), (.27, PECK + V(-.03, 0, .06), 'o'), (.40, PECK + V(.02, 0, -.045), 'i'), (.52, PECK + V(.0, 0, .02)), (.78, V(.36, 0, 1.22), 'b'), (1.2, R0), (E0 - .12, R0 + V(-.02, 0, -.10)), (E0 + .12, R0 + V(.04, 0, .10), 'o'), (E0 + .5, R0),
         (C2 - .15, R0 + V(.04, .02, .03)), (GULP - .30, V(.42, .02, 1.05)), (GULP - .02, V(.72, .055, .50), 'i'), (GULP + .20, V(.32, 0, 1.33), 'b'), (GULP + .52, V(.33, 0, 1.20)), (W['it2'] + .1, R0), (W['beat'] - .1, R0 + V(-.05, 0, -.17), 's'), (W['beat'] + .08, R0 + V(-.04, 0, -.20)), (D + .08, R0 + V(.06, 0, .20), 'o'), (D + .32, R0 + V(.02, 0, .06))]
    HP = [(0, .55), (.13, .95, 'i'), (.27, .30), (.40, .95, 'i'), (.52, .6), (.78, -.75, 'o'), (1.0, -.1), (1.2, .02), (GULP - .30, .15), (GULP - .02, .95), (GULP + .20, -1.05, 'o'), (GULP + .52, -.35), (W['it2'] + .1, 0), (W['beat'] - .1, .28), (D + .08, -.45, 'o'), (D + .32, -.1)]
    hd, hp, hy, hr = keys(t, H).copy(), float(keys(t, HP)), 0., 0.
    hy += float(keys(t, [(0, .25), (.5, .25), (.8, 0), (E0 + .1, 0), (E0 + .35, -.5), (C2 - .35, -.3), (C2 - .1, .15), (GULP - .1, 0), (W['it2'], 0), (W['it2'] + .3, -.30), (D, -.25)]))
    if t > D:                                                                   # the show
        g = lambda a, b, e=.18: ss(a, a + e, t) * (1 - ss(b, b + e, t)); cry = g(CRY - .05, MORE - .1); proud = g(MORE - .1, THREW - .25); wind = g(THREW - .25, LIFE - .1); care = g(CARE, SIT - .1); sit = g(SIT, END - .55, .3)
        hd = hd * 1 + V(.03 * b, 0, -.05 * b + .02); sw = math.sin(math.pi * (t - BEATS[0]) / (2 * .42857)); hd += cry * V(-.05, 0, .06) + care * V(.05 * b, .10 * sw, -.05) + sit * V(-.02, 0, -.27); hp += -cry * .12 + care * (.16 * b - .04) + sit * .06; hr += care * .22 * sw + proud * .12 * sw; hy += -.28 * n + proud * .35 * math.sin(3 * (t - MORE)) + sit * (.55 * bump(t, at(96.2), at(96.6), at(97.4), at(97.7)) - .1)
        q = clamp((t - THREW) / .5); hd += wind * V(-.10 * math.sin(math.pi * min(1, q * 1.6)), 0, .02); hy += wind * -.25
        p.update(gape=cry * (.75 + .25 * b) + .55 * bump(t, D - .01, D + .03, D + .15, D + .3) + .25 * wind + care * .28 * b + bump(t, BEER, BEER + .1, BEER + .32, BEER + .45) * 1.3, lids=[(.30 + .60 * cry * 0 + .1 * b) * (1 - n) + n * mix(.42, .60, b) * (1 - cry) + cry * .92 + sit * .06] * 2, brow=(.2 + .5 * cry + .3 * b, .45 * cry - .25 * wind - .1 * care), low=.35 * cry + .1, gaze=(sit * .5 * bump(t, at(96.1), at(96.3), at(97.5), at(97.7)), .0))
        burp = bump(t, BEER - .05, BEER + .08, BEER + .3, BEER + .5); hd += burp * V(.22, 0, .02); hp += burp * .15; p['beak'] = 1 + 1.2 * burp; p['bulge'] = [(1.1 - 1.2 * clamp((t - BEER + .25) / .33), .19)] if BEER - .25 < t < BEER + .10 else []
        fin = ss(END - .52, END, t); hd = mix(hd, PECK + V(0, 0, .02), fin); hp = mix(hp, .55, fin); hy = mix(hy, .25, fin)
        p['bob'] = -.05 * b * n - .20 * sit; p['sq'] = .07 * b * n - .10 * math.exp(-9 * (t - D)) + sit * .05; p['pitch'] = -.10 * n - .06 * cry + .05 * sit; p['yaw'] = -.30 * n * (1 - .0) ; p['roll'] = care * .05 * sw; p['wing'] = .16 * n + .75 * math.exp(-3 * (t - D)) + proud * (.75 + .25 * b) + care * (.30 + .25 * b) + cry * .35; p['wingy'] = -.25 * proud; p['tail'] = .12 * b * n; p['puff'] = .05 * n + .02 * k
        for i in (0, 1): pass
        p['feet'] = [hen.FOOT * V(1, z, 1) + V(sit * .10, z * .05 * n, .07 * care * max(0, z * sw)) for z in (-1, 1)]
        p['feet'] = [ap(T(0, 0, 0) @ R('z', p['yaw']), f[None])[0] for f in p['feet']]
    else:
        OUT = W['out']; lay = max(bump(t, x - .28, x - .02, x + .02, x + .14) for x in (E0, OUT)); g2 = clamp((t - GULP - .10) / .62); inb = bump(t, GULP + .55, GULP + .72, W['it2'] + .25, W['beat']); cal = 1 - bump(t, .55, .62, .95, 1.1)
        p.update(gape=max([.95 * math.exp(-((t - x) / .07) ** 2) for x in (0., .27)] + [.30 * abs(chew), 1.35 * bump(t, GULP - .30, GULP - .10, GULP + .02, GULP + .12), .10 * strain]), beak=1 + 1.35 * bump(t, GULP - .28, GULP - .06, GULP + .06, GULP + .24), lids=[float(keys(t, [(0, .50), (.5, .55), (.8, .75), (1.2, .52), (E0 - .15, .55), (E0, .95, 'o'), (E0 + .3, .45), (C2 - .4, .50), (C2 - .2, .12), (GULP, .2), (GULP + .2, .95), (GULP + .6, .42), (W['it2'], .40), (W['it2'] + .25, .05), (W['beat'], .02), (D, .0)]))] * 2,
                 low=.55 * strain, brow=(.15 + .5 * bump(t, C2 - .3, C2 - .1, GULP, GULP + .3) + .5 * strain, .10 * (1 - strain) + .5 * strain - .25 * bump(t, C2 - .3, C2 - .1, GULP, GULP + .3)), gaze=(float(keys(t, [(0, .1), (.6, 0), (C2 - .35, 0), (C2 - .2, .35), (GULP, .1), (W['it2'], 0), (W['it2'] + .3, 0)])), float(keys(t, [(0, .2), (.6, 0), (C2 - .3, 0), (C2 - .15, .35), (GULP, .2), (W['it2'], 0)]))),
                 sq=.16 * lay - .16 * bump(t, E0, E0 + .06, E0 + .12, E0 + .30) + .10 * strain + .10 * bump(t, GULP + .62, GULP + .70, GULP + .75, GULP + .95), pitch=float(keys(t, [(0, .30), (.5, .28), (.8, -.10), (1.2, 0), (E0 - .1, -.10), (E0 + .1, .12), (E0 + .5, 0), (GULP - .3, .05), (GULP - .02, .24), (GULP + .2, -.12), (GULP + .6, 0), (D, -.02)])), bulge=[(1.15 - 1.35 * g2, .185 * (1 - .15 * g2))] if 0 < g2 < 1 else [], boxy=.62 * inb, puff=.13 * strain + .05 * inb, tail=.35 * lay - .3 * bump(t, E0, E0 + .05, E0 + .12, E0 + .3) + .1 * strain, wing=.12 * strain + .5 * bump(t, E0, E0 + .06, E0 + .15, E0 + .4) + .35 * bump(t, GULP, GULP + .1, GULP + .3, GULP + .6), bob=-.02 * strain)
        p['yaw'] = -.30 * ss(W['it2'], W['beat'], t); p['feet'] = [ap(R('z', p['yaw']), (hen.FOOT * V(1, z, 1) + V(0, z * .05 * ss(W['it2'], W['it2'] + .3, t), 0))[None])[0] for z in (-1, 1)]; hd[1] += shake; hd[0] += shake * .5; p['roll'] = shake * 1.2; hp += 0; hy += 0
    if n or p['yaw']: hd = np.r_[(R('z', p['yaw'])[:3, :3] @ hd)]; hy += p['yaw'] * .75
    h = lambda u: float(keys(u, HP)); v = (h(t) - h(t - .07)); p['combsway'] = -1.6 * v + (.5 * (bob(t) - bob(t - .08)) * n) + shake * 14; p['comby'] = .8 * shake * 20 + .25 * n * math.sin(7.33 * t); p.update(head=hd, hp=hp, hy=hy, hr=hr); return p
hen.cache(lambda t, P: hen.pose(hen_p(t), P), F)
def hen_at(t): hen.pose(hen_p(t), hen.P.copy()); return hen.B, hen.H
memo = {}
def HB(t):
    q = round(t, 4)
    if q not in memo: memo[q] = hen_at(t)
    return memo[q]

# ---------- the loudspeaker in her chest
fr, co = cone(); CHEST = T(.535, 0, .56) @ R('y', -.20)
def chest(t, pump=0.):
    k = back((t - D + .02) / .16, 2.2) * (1 - ss(BEER - .1, BEER + .12, t))
    return HB(t)[0] @ CHEST @ T(pump, 0, 0) @ S(k) if k > .01 else None
place(fr, F, lambda t: chest(t, .012 * kick(t))); place(co, F, lambda t: chest(t, .075 * kick(t, 11) - .02))

# ---------- the farmer
far = Farmer(); far.make('farmer', far.mats()); FR = T(-1.13, .06, 0)
SPL = at(90.86)                                                                 # the egg meets his face
def far_p(t):
    n = NIGHT(t); b = bob(t) * n; blast = math.exp(-4 * (t - D)) if t > D else 0.; hit = ring(t - SPL, 4.5, 6) ; land = ring(t - E0 - .42, 4, 7); lift = ss(E0 - .3, E0 + .1, t) * (1 - ss(E0 + 1., E0 + 1.5, t)); p = {}
    look = float(keys(t, [(0, .1), (E0 + .35, .15), (E0 + .5, .55), (E0 + .95, .5), (E0 + 1.1, .1), (W['out'] + .35, .1), (W['out'] + .5, .55), (W['out'] + .8, 0), (W['it2'], .05), (W['it2'] + .3, .25), (D, .2), (D + .4, .0)])); cam = ss(D + .6, D + 1.0, t) * (1 - ss(END - .8, END - .3, t))
    p.update(root=FR, sq=.02 * math.sin(t * 2.2) + .035 * b + .05 * land, lean=.05 * lift + .16 * bump(t, W['it2'], W['it2'] + .5, D - .02, D + .05) - .30 * blast * min(1, (t - D) / .08) - .06 * hit * 2, hands=[V(.50 + .04 * lift - .10 * n, y * .19, .60 + .07 * lift - .05 * abs(land) + .03 * b + .06 * n) for y in (-1, 1)], hrot=[R('z', y * -.35) @ R('x', y * -1.1) for y in (-1, 1)], hp=look * .5 - .35 * blast * min(1, (t - D) / .08) - .4 * hit, hy=-.32 * cam, hr=.05 * math.sin(math.pi * (t - D) / .857) * n, lids=[mix(.50, .42, b) + .5 * math.exp(-((t - 1.2) / .05) ** 2) + .45 * math.exp(-((t - at(92.0)) / .06) ** 2) - .5 * blast] * 2, gaze=(0, look * .3 - .0), brow=(.35 * blast + .15 * b, .35 * blast + .5 * bump(t, at(91.3), at(91.5), at(92.3), at(92.5))), mous=.25 * b - .9 * blast + .15 * math.sin(t * 3))
    up = clamp((t - D - .02) / 1.55)
    p['hat'] = T(-.25 * math.sin(math.pi * up), .1 * math.sin(math.pi * up), 2.9 * up * (1 - up) * 1.35 + .02 * b) @ R('y', 6.283 * up * 1.) @ R('x', .5 * math.sin(math.pi * up)) if 0 < up < 1 else T(0, 0, .035 * hop(t, 1.)[0] * n + (.05 * max(0, ring(t - D - 1.57, 4, 8))))
    return p
far.cache(lambda t, P: far.pose(far_p(t), P), F)
def FH(t):
    q = -round(t, 4) - 1000
    if q not in memo: far.pose(far_p(t), far.P.copy()); memo[q] = far.H
    return memo[q]
sp = splat(); place(sp, F, lambda t: None if t < SPL or t > END - .45 else FH(t) @ T(.345 - .0 * ss(SPL + .3, SPL + 2, t), 0, 1.285 - .035 * ss(SPL + .1, SPL + 2.2, t)) @ S(.8, *([back((t - SPL) / .10 + .3) * .60] * 2)))

# a basket on his arms, eggs in it
wk = mat('wicker', rough=.75, bump=.7, bscale=70); L = [(lathe([(.02, .0), (.17, .0), (.205, .10), (.235, .19), (.215, .19), (.18, .10), (.15, .02), (.02, .02)], 48)[0], lathe([(.02, .0), (.17, .0), (.205, .10), (.235, .19), (.215, .19), (.18, .10), (.15, .02), (.02, .02)], 48)[1], C('B97C3E'))]
for z, r in ((.015, .175), (.05, .19), (.085, .203), (.12, .213), (.155, .225), (.19, .232)):
    for i in range(20): a = 6.283 * (i + .5 * (round(z * 100) % 2)) / 20; X, q = uv_sphere(1, 10, 8); L.append((ap(T(r * math.cos(a), r * math.sin(a), z) @ R('z', a), X * [.016, .045, .017]), q, C('D79A54') if i % 2 else C('E5B26C')))
bk = mesh('basket', *merge(L), [wk]); em = mat('egg', C('F7DFC0'), rough=.32, coat=.3, sss=.15); eg = egg(em); eg.location = (0, 0, -5)
def BK(t): p = far_p(t); a, b = p['hands']; return FR @ T(*((a + b) / 2 + V(.13, 0, -.13)))
place(bk, F, BK)
for i, (x, y, a) in enumerate(((-.07, .06, .5), (.06, -.07, 2.), (.0, -.0, 1.1))): o = inst(eg, np.eye(4)); place(o, F, lambda t, x=x, y=y, a=a, i=i: BK(t) @ T(x, y, .12 + .03 * i) @ R('z', a) @ R('x', 1.2))

# ---------- the first egg; the one she throws
e1 = inst(eg, np.eye(4)); P0, TF = V(-.50, 0, .60), .42
def egg1(t):
    x = t - E0
    if x < -.05 or t > D: return None
    c = BK(t)[:3, 3] + V(.05, .03, .155)
    if x < TF: k = clamp(x / TF); p = mix(P0, c, k) + V(0, 0, 1.15 * k * (1 - k)); s = back((x + .05) / .1); st = 1 + .25 * math.sin(math.pi * k); return T(p) @ R('y', -1.2 - 3.0 * k) @ S(1.1 * s / st ** .5, 1.1 * s / st ** .5, 1.1 * s * st)
    return T(c + V(0, 0, .03 * max(0, ring(x - TF, 3, 8)))) @ R('y', -4.2) @ S(1.1)
place(e1, F, egg1)
e3 = inst(eg, np.eye(4)); place(e3, F, lambda t: None if t < W['out'] - .05 else (lambda M: None if M is None else (M if t - W['out'] < TF else BK(t) @ T(-.03, .07, .20) @ R('y', .9) @ S(1.1)))(egg1(E0 + min(t - W['out'], 9)) if t < D else None)); e2 = inst(eg, np.eye(4))
def egg2(t):                                                                    # out of her wing, over her head, into his face
    a = THREW + .02
    if not a - .3 < t < SPL: return None
    p0 = ap(HB(t)[0], V(.12, -.52, .62)[None])[0]; p1 = ap(FH(SPL), V(.38, 0, 1.30)[None])[0]
    if t < a: return T(p0) @ S(1.15 * back((t - a + .3) / .15))
    k = (t - a) / (SPL - a); return T(mix(p0, p1, k) + V(0, 0, 2.2 * k * (1 - k))) @ R('x', 9 * k) @ S(1.15)
place(e2, F, egg2)

# ---------- corn, the speaker
cb = cob(); gm = mat('kernel', C('FFCB2E'), rough=.3, coat=.3); X, q = uv_sphere(1, 10, 8); kn = mesh('kernel', X * [.013, .017, .011], q, mats=[gm]); kn.location = (0, 0, -5)
def cobm(t):
    if t > END - .9: x = clamp((t - END + .9) / .5); return T(mix(1.6, .90, back(x, .6)), -.02, .065 + .10 * math.sin(math.pi * x)) @ R('z', .35) @ R('x', -3 * (1 - x) )
    j = max([math.exp(-14 * (t - x)) * math.sin(38 * (t - x)) for x in (0.13, .40) if x <= t] or [0])
    if t < .46: return T(.90, -.02, .065 + .02 * abs(j)) @ R('z', .35) @ R('y', .3 * j)
    if t < .80: M = HB(t)[1] @ T(.60, 0, 1.05) @ R('y', -1.2 * ss(.5, .75, t)) @ T(-.10 * ss(.6, .8, t), 0, 0); return M @ S(1 - .55 * ss(.62, .80, t))
    return None
place(cb, F, cobm)
for i in range(46):                                                             # kernels fly at every bite
    o = inst(kn, np.eye(4)); t0 = (.0, .13, .40, .76)[i % 4]; v = V(rng.uniform(-.9, 1.3), rng.uniform(-1.5, .9), rng.uniform(1.1, 2.7)); o0 = V(.90, -.02, .10) if t0 < .7 else V(.62, 0, 1.25); sp_ = rng.uniform(-12, 12, 2); lie = V(rng.uniform(.55, 1.45), rng.uniform(-.5, .35), .012)
    def kern(t, t0=t0, v=v, o0=o0, sp_=sp_, i=i, lie=lie):
        x = t - t0 + (.10 if t0 == 0 else 0)
        if x < 0 and t < 3: return None
        if t > D + .5: return T(lie) @ R('z', i) if t > 3 else None
        z = o0[2] + v[2] * x - 4.9 * x * x; g = (v[2] + math.sqrt(v[2] ** 2 + 19.6 * (o0[2] - .012))) / 9.8; x2 = min(x, g + .0); return T(o0[0] + v[0] * x2, o0[1] + v[1] * x2, max(.012, z if x < g else .012)) @ R('x', sp_[0] * x2) @ R('y', sp_[1] * x2)
    place(o, F, kern)
spk = speaker(); SP = T(1.10, .30, .188) @ R('z', -.95)
def speak(t):
    th = 1 + .05 * max(0, math.sin(2 * math.pi * t * 2.33)) ** 6
    if t < GULP - .02: hopz = .05 * max(0, math.sin(2 * math.pi * t * 2.33)) if C2 - .5 < t else 0; return SP @ T(0, 0, hopz) @ S(th)
    if t < GULP + .22: M = HB(t)[1] @ T(.66, 0, 1.07) @ R('y', .5); k = ss(GULP - .02, GULP + .05, t); G_ = mix(SP[:3, 3], M[:3, 3], k); z = 1 - .55 * ss(GULP + .02, GULP + .2, t); N = M.copy(); N[:3, 3] = G_ + (M[:3, :3] @ V(-.20, 0, 0)) * ss(GULP + .02, GULP + .2, t); return N @ S(z)
    if t > BEER + .04: x = clamp((t - BEER - .04) / .36); s0 = HB(BEER + .04)[1] @ V(.62, 0, 1.06, 1); return T(mix(s0[:3], SP[:3, 3], x) + V(0, 0, .75 * x * (1 - x) + (.02 * max(0, ring(t - BEER - .4, 4, 7))))) @ R('z', -.95) @ R('y', 6.283 * (1 - x)) @ S(mix(.45, 1, min(1, x * 2.)))
    return None
place(spk, F, speak)

# ---------- tears
tm = mat('tear', C('49B9FF'), rough=.05, coat=1., emit=.35); X, q = uv_sphere(1, 14, 10); td = mesh('tear', X * [.030, .030, .036], q, mats=[tm]); td.location = (0, 0, -5)
for i in range(84):
    o = inst(td, np.eye(4)); y = 1 if i % 2 else -1; t0 = CRY - .08 + (i // 2) * (MORE - CRY + .35) / 42; v = V(rng.uniform(.5, 1.1), y * rng.uniform(1.0, 1.7), rng.uniform(2.0, 2.7)); s_ = rng.uniform(.8, 1.5)
    def tear(t, t0=t0, v=v, y=y, s_=s_):
        x = t - t0
        if x < 0 or x > .95: return None
        a = HB(t0)[1] @ V(.44, y * .13, 1.19, 1); p = a[:3] + v * x + V(0, 0, -4.9 * x * x); return T(p) @ S(s_) if p[2] > 0 else None
    place(o, F, tear)

# ---------- eggs on the ground that hop to the beat and open into chicks
cm = mat('chick', rough=.75, sheen=.4, sss=.1); ck = chick(cm); ck.location = (0, 0, -5); X, q = lathe([(max(1e-4, .062 * math.sqrt(max(0, 1 - x * x))), .062 * 1.0 * x) for x in np.linspace(.0, 1, 9)] , 24); X[:, 2] += .012 * np.sin(np.arctan2(X[:, 1], X[:, 0]) * 7) * (X[:, 2] < .01); sh = mesh('shell', X, q, mats=[em]); sh.location = (0, 0, -5)
SPOT = [(.95, -.62), (.95, .55), (.55, -.95), (.45, .95), (1.35, -.15), (1.45, .42), (1.40, -.78), (.05, -1.15), (.0, 1.20), (1.75, .10), (-.45, -1.05), (1.80, -.50), (.85, 1.12), (-.35, 1.15)]
for i, (x, y) in enumerate(SPOT):
    t0 = MORE - .25 + i * (at(89.5) - MORE + .1) / len(SPOT); a, b, c = inst(eg, np.eye(4)), inst(ck, np.eye(4)), inst(sh, np.eye(4)); d0 = D + .03 + .02 * (i % 5); n_, o_ = (1, 0) if i % 3 else (2, i % 2)
    P_ = V(x, y, 0); face = math.atan2(-1.3 - y, 4.0 - x)
    def eggm(t, P_=P_, t0=t0, d0=d0, i=i):
        if t < d0 or t > t0 + .03: return None
        x = clamp((t - d0) / .34); st = V(.25, 0, .5); p = mix(st, P_, x) + V(0, 0, 1.3 * x * (1 - x)); h, sq = hop(t, .16) if x >= 1 else (0, 0); w = .25 * math.sin(t * 40) * ss(t0 - .25, t0, t); return T(p + V(0, 0, .098 + h)) @ R('y', w + 6.28 * (1 - x)) @ S(1.05 * (1 + sq * .5), 1.05 * (1 + sq * .5), 1.05 * (1 - sq))
    def ckm(t, P_=P_, t0=t0, i=i, face=face, n_=n_, o_=o_):
        if t < t0 or t > END - .28: return None
        s = back((t - t0) / .16, 2.5) * (1 - ss(END - .5, END - .3, t)); sit = ss(SIT, SIT + .4, t) * (1 - ss(at(97.9), at(98.2), t)); h, sq = hop(t, .26 * (1 - .75 * sit), n_, o_); q_ = P_ * V(1, 1, 1); return T(q_ + V(0, 0, h + 1.1 * max(0, clamp((t - t0) / .4) * (1 - clamp((t - t0) / .4))))) @ R('z', face + .35 * math.sin(3.665 * (t - D) + i)) @ S(1.25 * s * (1 + sq * .6), 1.25 * s * (1 + sq * .6), 1.25 * s * (1 - sq))
    place(a, F, eggm); place(b, F, ckm); place(c, F, (lambda t, f=ckm, i=i: (lambda M: None if M is None or i % 3 == 2 else M @ T(.03, 0, .185) @ R('x', .2 * (i % 3 - .5)))(f(t))))

# ---------- the drop: feathers, straw, smoke
lv, lf = leaf(.15, .055, 7, .25); fm = mesh('feather', lv, lf, mats=[mat('feather', C('FFF6E2'), rough=.7, sheen=.3)]); fm.location = (0, 0, -5)
for i in range(44):
    o = inst(fm, np.eye(4)); a = rng.uniform(0, 6.283); v = V(math.cos(a) * rng.uniform(.8, 2.6), math.sin(a) * rng.uniform(.8, 2.4), rng.uniform(1.2, 3.6)); r = rng.uniform(-7, 7, 3); s_ = rng.uniform(.8, 1.5)
    def fea(t, v=v, r=r, s_=s_, i=i):
        x = t - D
        if x < 0 or x > 3.2: return None
        q_ = (1 - math.exp(-2.6 * x)) / 2.6; p = V(.05, 0, .7) + v * q_ * 1.7 + V(.07 * math.sin(4 * x + i), .07 * math.cos(3.4 * x + i), -.42 * x); return T(p) @ R('x', r[0] * q_ * 2 + .5 * math.sin(3 * x)) @ R('y', r[1] * q_) @ R('z', r[2] * q_) @ S(s_) if p[2] > .02 else None
    place(o, F, fea)
sm = mat('smoke', C('FFF4EA'), rough=1., sss=.3); PF = [mesh('puff%d' % i, *puff(rng, .16, 7, 1.), mats=[sm]) for i in range(3)]
for o in PF: o.location = (0, 0, -5)
def puffs(t0, at0, n, R_, size, up=.25, life=.75):
    for i in range(n):
        o = inst(PF[i % 3], np.eye(4)); a = 6.283 * i / n + rng.uniform(-.2, .2); r = R_ * rng.uniform(.8, 1.15); s_ = size * rng.uniform(.75, 1.25); w = rng.uniform(0, 6)
        def pf(t, a=a, r=r, s_=s_, w=w):
            x = (t - t0) / life
            if x < 0 or x > 1: return None
            e = 1 - (1 - x) ** 3; return T(V(*at0) + V(math.cos(a) * r * e, math.sin(a) * r * e, .10 + up * e)) @ R('z', w) @ S(s_ * max(1e-3, math.sin(math.pi * min(1, .15 + x * .85)) ** .8))
        place(o, F, pf)
puffs(D, (0, 0, 0), 18, 1.55, 1.7); puffs(E0, (-.52, 0, .5), 7, .20, .55, .05, .35); puffs(W['out'], (-.52, 0, .5), 7, .20, .55, .05, .35); puffs(GULP + .02, (.98, .2, .02), 7, .25, .45, .1, .35); puffs(BEER + .40, (1.1, .3, 0), 7, .3, .5, .05, .4)

# shades fall on her for "I don't care"
sd = shades(); SD0 = CARE + .02
def shd(t):
    if t < SD0 - .30 or t > BEER + .1: return None
    k = clamp((t - SD0 + .30) / .30); slip = ss(at(96.2), at(96.5), t) * .035; return HB(t)[1] @ T(.50 + slip * .4, 0, 1.175 - slip + .9 * (1 - k ** 2) + .012 * max(0, ring(t - SD0, 6, 9))) @ R('y', .25 * slip * 20 * .5) @ R('x', 3.1 * (1 - k)) @ S(1.18)
place(sd, F, shd)

# ---------- the place
ST = field(None); DR = barn(); BX = V(-4.6, .75, 0); root = bpy.data.objects.new('barnroot', None); bpy.context.collection.objects.link(root); root.location = BX; root.rotation_euler[2] = -.12
for o in list(bpy.data.objects):
    if o.name.startswith(('barn', 'door')) and o != root and o.parent is None: o.parent = root
for o, s in zip(DR, (-1, 1)): place(o, F, lambda t, s=s: T(.12, s * (.51 + 1.04 * (back((t - BARN) / .22, 1.2) if t > BARN else 0) * (1 - ss(END - .75, END - .3, t))), 0) @ R('x', s * .05 * ring(t - BARN - .2, 3, 6)))
o = mesh('glow', [(-.75, -1.5, 0), (-.75, 1.5, 0), (-.75, 1.5, 2.3), (-.75, -1.5, 2.3)], [(0, 1, 2, 3)], mats=[mat('glow', C('3A0F4F'), rough=.5)]); o.parent = root
BULB = [(mat('bulb%d' % i, C('1A0A20'), emit=1., emitcol=C(h)), h) for i, h in enumerate(('FF3D9A', 'FFC23A', '35D6FF', 'FF7A3C'))]; X, q = uv_sphere(.062, 14, 10); BM = [mesh('bulb%d' % i, X, q, mats=[m]) for i, (m, _) in enumerate(BULB)]; bm0 = bpy.data.objects.new
for o in BM: o.location = (0, 0, -5)
for i in range(9):
    for j in range(8): o = inst(BM[int(math.hypot(i - 4, j - 3.2) + .3) % 4], np.eye(4)); o.parent = root; o.matrix_parent_inverse = Matrix(); o.matrix_basis = Matrix(T(-.68, (i - 4) * .235, .22 + j * .235).tolist())
for i, (m, _) in enumerate(BULB):
    b_ = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for f in sorted({g for x in F for g in (x - 1, x, x + 1)}): t = f / FPS; b_.default_value = STEP2(t) * (.5 + 1.3 * (.5 + .5 * math.sin(3.665 * (t - D) - i * 1.57))); b_.keyframe_insert('default_value', frame=f)
de = egg(mat('mirror', C('E9ECFF'), rough=.12, metal=1.), .40, 'disco'); de.data.polygons.foreach_set('use_smooth', np.zeros(len(de.data.polygons), bool)); place(de, F, lambda t: T(*(BX + V(.10, 0, 1.28))) @ R('z', 1.4 * t) @ S(back((t - BARN - .1) / .3) * (1 - ss(END - .75, END - .4, t))) if t > BARN + .1 else None)
def dance(o, h, n=1, off=0, amt=STEP3, piv=0., lean=0., ph=0.):
    M0 = np.array(o.matrix_world) if o.matrix_world.translation.length else T(*o.location) @ R('z', o.rotation_euler[2]); M0 = T(*o.location) @ R('z', o.rotation_euler[2]) @ S(*o.scale)
    def f(t): a = amt(t); y, q = hop(t, h, n, off); return T(0, 0, y * a) @ M0 @ T(0, 0, piv) @ R('y', lean * a * math.sin(3.665 * (t - D) + ph)) @ S(1 + q * a * .6, 1 + q * a * .6, 1 - q * a) @ T(0, 0, -piv)
    place(o, F, f)
bpy.context.view_layer.update()
for i, o in enumerate(ST['sun']): dance(o, .16, 1, 0, lambda t: max(.8 * STEP2(t), STEP3(t)), 0, .16, i * .5)
for i, o in enumerate(ST['trees']): dance(o, .85, 2, (i // 2) % 2)
for i, o in enumerate(ST['hills']): dance(o, 1.5, 2, i % 2)
for i, o in enumerate(ST['clouds']): dance(o, .9, 2, i % 2)
for o in ST['coop'] + ST['fence']: dance(o, .30, 1)
dance(root, .42, 1, 0, lambda t: .45 * STEP2(t) + .55 * STEP3(t))
kv, bg = world(sc)
for f in sorted({g for x in F for g in (x - 1, x, x + 1)}): kv.outputs[0].default_value = NIGHT(f / FPS); kv.outputs[0].keyframe_insert('default_value', frame=f); bg.inputs[1].default_value = mix(.95, 1.15, NIGHT(f / FPS)); bg.inputs[1].keyframe_insert('default_value', frame=f)
def keyed(o, fn):
    for f in sorted({g for x in F for g in (x - 1, x, x + 1)}): o.data.energy = fn(f / FPS); o.data.keyframe_insert('energy', frame=f)
keyed(lamp('SUN', 'sun', (0, 0, 9), (-4.2, 5.0, 2.2), (1., .93, .80), 4.6, .05), lambda t: mix(4.6, .12, NIGHT(t)))
keyed(lamp('AREA', 'key', (3.4, -2.6, 3.0), (0, 0, .9), (1., .90, .80), 0, 1.6), lambda t: 330 * NIGHT(t))
keyed(lamp('SUN', 'moon', (0, 0, 9), (-5, 3, 3), C('8E7BFF'), 0, .2), lambda t: 3.6 * STEP3(t) * (.85 + .15 * kick(t, 5)))
ce = ST['cloudmat'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
for f in sorted({g for x in F for g in (x - 1, x, x + 1)}): ce.default_value = mix(.62, .10, NIGHT(f / FPS)); ce.keyframe_insert('default_value', frame=f)
MAG, CYA, YEL = C('FF2E93'), C('19D3FF'), C('FFC23A'); sway = lambda t, p=0: .5 + .5 * math.sin(2 * math.pi * (t - D) / 3.43 + p)
keyed(lamp('AREA', 'magenta', (-1.8, -3.0, 2.2), (0, 0, .8), MAG, 0, 1.2), lambda t: NIGHT(t) * (190 + 130 * kick(t, 5)) * mix(.55, 1.2, sway(t)))
keyed(lamp('AREA', 'cyan', (-1.6, 3.2, 2.3), (0, 0, .8), CYA, 0, 1.2), lambda t: NIGHT(t) * (190 + 130 * kick(t, 5)) * mix(.55, 1.2, sway(t, 3.14)))
keyed(lamp('AREA', 'barnlight', (-3.6, .75, 1.3), (0, 0, .6), MAG, 0, 1.6), lambda t: STEP2(t) * (260 + 130 * kick(t, 5)))
keyed(lamp('AREA', 'wall', (.2, -1.6, 4.4), (-4.6, .7, 2.4), C('8A5BFF'), 0, 1.5), lambda t: NIGHT(t) * 90 + STEP2(t) * 380)
for i, (y, z, cl) in enumerate([(-1.6, 2.7, MAG), (-.9, 3.4, CYA), (.0, 3.95, YEL), (.9, 3.4, MAG), (1.6, 2.7, CYA), (-2.2, .2, YEL), (2.2, .2, MAG)]):
    o, g = beam('beam%d' % i, cl, 9., .55, .55); base = BX + V(.35, y, z); place(o, F, lambda t, i=i, base=base, y=y: T(base) @ R('x', -(y * .30 + .28 * math.sin(1.83 * (t - D) + i * 1.9))) @ R('y', .22 + .15 * math.sin(1.3 * (t - D) + i)) if STEP2(t) > .02 else None)
    for f in sorted({h for x in F for h in (x - 1, x, x + 1)}): g.inputs[1].default_value = STEP2(f / FPS) * (.55 + .30 * kick(f / FPS, 5)); g.inputs[1].keyframe_insert('default_value', frame=f)

# ---------- the camera: one move
O_ = BEATS[0]
KE = [(0, (1.02, -1.62, .44)), (.45, (1.05, -1.72, .47)), (.70, (.98, -2.05, .82)), (.95, (.78, -2.0, .85)), (E0 - .22, (-.42, -2.85, .86), 'e'), (E0 + .55, (-.50, -2.75, .88)), (W['but'] + .15, (-.35, -2.75, .88)), (C2 - .02, (1.18, -2.25, .82), 'e'), (GULP - .05, (1.22, -2.15, .80)), (GULP + .18, (1.25, -2.55, 1.0), 'o'), (GULP + .55, (1.35, -2.1, .95)), (W['it2'] + .05, (1.75, -1.75, .95)), (W['beat'] - .02, (2.10, -1.08, .98), 'e'), (D, (2.02, -1.02, .98)),
      (D + .16, (3.75, -1.52, .92), 'o'), (at(88.05), (3.35, -1.60, .78)), (at(88.45), (4.3, -1.3, 1.05), 'o'), (at(89.5), (4.1, -1.05, 1.05)), (THREW + .1, (3.45, -1.25, 1.05)), (at(90.75), (2.55, -1.10, 1.42)), (at(92.3), (2.10, -1.05, 1.48)), (CARE + .12, (5.9, -4.0, 2.0), 'e'), (at(95.0), (5.5, -3.4, 1.8)), (at(95.8), (3.1, -1.35, .80), 'e'), (BEER - .2, (3.1, -1.55, .85)), (END - .10, (1.02, -1.62, .44), 'e'), (END, (1.02, -1.62, .44))]
KA = [(0, (.80, 0, .40)), (.45, (.76, 0, .42)), (.68, (.60, 0, .95)), (.95, (.50, 0, .88)), (E0 - .22, (-.42, 0, .84), 'e'), (E0 + .55, (-.55, 0, .86)), (W['but'] + .15, (-.50, 0, .86)), (C2 - .02, (.72, .05, .72), 'e'), (GULP - .05, (.72, .05, .62)), (GULP + .16, (.50, 0, 1.16), 'o'), (GULP + .42, (.42, 0, 1.0)), (W['it2'] + .05, (.28, 0, .92)), (W['beat'] - .02, (.12, 0, .93), 'e'), (D, (.12, 0, .93)),
      (D + .16, (-.10, .02, 1.26), 'o'), (at(88.05), (-.05, .02, 1.16)), (at(88.45), (-.3, .05, 1.42), 'o'), (at(89.5), (-.3, .05, 1.38)), (THREW + .1, (-.15, .02, 1.22)), (at(90.75), (-.95, .06, 1.62)), (at(92.3), (-1.0, .06, 1.62)), (CARE + .12, (-1.5, 1.25, 1.75), 'e'), (at(95.0), (-1.5, 1.15, 1.72)), (at(95.8), (-.05, .0, 1.02), 'e'), (BEER - .2, (.0, 0, 1.05)), (END - .10, (.80, 0, .40), 'e'), (END, (.80, 0, .40))]
FO = [(0, 37), (.95, 40), (W['it2'], 40), (W['beat'], 38), (D, 37), (D + .16, 46, 'o'), (at(90.2), 45), (at(90.75), 42), (at(92.3), 38), (CARE + .1, 45, 'e'), (BEER - .2, 45), (END - .10, 37, 'e'), (END, 37)]
def cam(t):
    e, a = keys(t, KE), keys(t, KA); n = NIGHT(t); q = .030 * math.exp(-5 * (t - D)) if t > D else .006 * bump(t, W['it2'], W['beat'], D - .02, D); e = e + V(0, math.sin(t * 61), math.sin(t * 53 + 1)) * q + V(0, 0, -.018) * kick(t, 9) * n; return e, a, float(keys(t, FO)), .02 * math.sin(1.83 * (t - D)) * n, float(np.linalg.norm(e - a))
cm_ = camera(F, cam, 5.6)

# ---------- the sung words, standing in front of everything, lit by the same lamps
font = bpy.data.fonts.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fonts', 'TitanOne-Regular.ttf')); tmat = mat('words', C('7A4E00'), rough=.35, coat=.4, emit=.92, emitcol=C('FFCF1A')); tw_ = mat('words2', C('FFFFFF'), rough=.35, coat=.5, emit=.55); edge = mat('edge', C('4A1260'), rough=.4, emit=.12); DEP = 1.35
for g in J['lines']:
    rows = g['rows']; h = g.get('h', .135); y0 = g.get('y', .33); off = at(g['off'])
    for r, row in enumerate(rows):
        obs = []
        for w, ts in row:
            c = bpy.data.curves.new(w, 'FONT'); c.body = w; c.font = font; c.size = h * g.get('big', [1] * 9)[r]; c.extrude = c.size * .10; c.bevel_depth = c.size * .022; c.bevel_resolution = 2; c.align_x = 'CENTER'; c.align_y = 'BOTTOM_BASELINE'; c.materials.append(tmat); o = bpy.data.objects.new(w, c); bpy.context.collection.objects.link(o); c2 = c.copy(); c2.offset = c.size * .045; c2.extrude = c.size * .16; c2.bevel_depth = c.size * .012; c2.materials.clear(); c2.materials.append(edge); o2 = bpy.data.objects.new(w + '_', c2); bpy.context.collection.objects.link(o2); o2.parent = o; o2.location = (0, 0, -c.size * .13); o2.visible_shadow = False; obs.append((o, at(ts), c.size))
        bpy.context.view_layer.update(); wd = [o.dimensions.x for o, _, _ in obs]; sp_ = obs[0][2] * g.get('gap', [.24] * 9)[r]; tot = sum(wd) + sp_ * (len(wd) - 1); fit = min(1., .49 / tot); x = -tot * fit / 2; yy = y0 - sum(h * .98 * g.get('big', [1] * 9)[j] for j in range(1, r + 1))
        for i, ((o, ts, sz), w_) in enumerate(zip(obs, wd)):
            cx = x + w_ * fit / 2; x += (w_ + sp_) * fit; o.parent = cm_; o.visible_shadow = False
            nxt = min([q for rw in rows for _, q in rw if at(q) > ts + .01] or [g['off']]); nxt = at(nxt) if nxt != g['off'] else off
            def wd_(t, ts=ts, cx=cx, yy=yy, i=i, fit=fit, sz=sz):
                if t < ts - .05 or t > off: return None
                s = fit * back((t - ts + .05) / .13, 1.6) * (1 - ss(off - .05, off, t)) * (1 + .055 * kick(t, 8)); hot = 1 + .05 * bump(t, ts - .03, ts + .03, ts + .12, ts + .25); return S(1, 1, 1) @ T(cx, yy + .012 * hop(t, 1.)[0], -DEP * .4245 / math.tan(math.radians(float(keys(t, FO))) / 2)) @ R('y', .05 * math.sin(2 * t + i)) @ R('x', -.10) @ R('z', .03 * math.sin(5 * t + i * 2) * 0) @ T(0, sz * .35, 0) @ S(s * hot) @ T(0, -sz * .35, 0)
            place(o, F, wd_)
            me = o.data
            for f in sorted({h_ for x_ in F for h_ in (x_ - 1, x_, x_ + 1)}): pass
linear(); draw(F, A.out, 'hen', still)
