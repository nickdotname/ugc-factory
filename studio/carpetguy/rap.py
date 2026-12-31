"""The carpet guy: a tall thing with the skin of an arcade carpet and a nightcap raps his way over lava, chased by alarm clocks, to the snooze button.
   rap.py FRAMES|a-b OUTDIR"""
import json, os, sys
import numpy as np, cv2
from kit import *
import stage
FPS, S0, T1 = 24, 96.63, 15.0; W, H = 216, 384
rng = np.random.default_rng(3)
# ---- the voice ------------------------------------------------------------------------------------------------------
def voice():
    import soundfile as sf, re
    v, sr = sf.read('songs/fixation/stems/Vocals.ogg', dtype='float32', always_2d=True); v = v.mean(1); n = int(T1 * FPS) + 2
    e = np.array([np.sqrt(np.mean(v[int((S0 + (i - .4) / FPS) * sr):int((S0 + (i + 1.2) / FPS) * sr)] ** 2) + 1e-12) for i in range(n)]); j = np.clip((e / np.percentile(e, 90)) ** .9, 0, 1.15); wd = np.zeros(n)
    for x in json.load(open('songs/fixation/lines.json')):
        for w, t in x[1]:
            i = int((t - S0) * FPS)
            if 0 <= i < n: q = re.findall('[aeiouy]+', w.lower()) or ['e']; wd[i:i + 9] = -.8 if q[0][0] in 'ou' or w[:1].lower() == 'w' else .7 if q[0][0] in 'ei' else .1; w[:1].lower() in 'mbp' and j.__setitem__(slice(max(0, i - 1), i + 1), j[max(0, i - 1):i + 1] * .15)
    return j, np.convolve(wd, [.25, .5, .25], 'same')
JAW, WIDE = voice()
# ---- where he goes ---------------------------------------------------------------------------------------------------
LEAP, LAND, STOP, GRAB, UP, SLAM = 9.5, 10.75, 11.5, 11.9, 12.4, 13.0
_t = np.linspace(-1, 16, 1701); _v = np.interp(_t, [-1, 4.4, 5, 8.0, 8.6, 9.5, 9.51, 10.75, 10.76, 11.5, 16], [2.3, 2.3, 1.7, 1.7, 2.5, 2.7, 3.9, 3.9, 2.0, 0, 0]); _y = -np.cumsum(_v) * .01; Y = lambda t: np.interp(t, _t, _y)
STEPS = [.5 * k for k in range(-2, 20)] + [LAND, 11.12, STOP]      # when a foot comes down
FOOT = []; r_ = np.random.default_rng(8); hh = 0.
for i, t in enumerate(STEPS):
    sd_ = -1 if i % 2 else 1; hh = 0 if t >= LAND else float(np.clip(hh + r_.uniform(-.16, .18), -.22, .34)); FOOT.append((t, sd_, np.array([sd_ * .13 + (0 if t >= 8.4 else .10 * np.sin(1.3 * i)), Y(t) - .22 if t < STOP else Y(STOP) - .02, hh])))
FOOT[-2] = (FOOT[-2][0], FOOT[-2][1], np.array([FOOT[-2][1] * .20, Y(STOP) + .02, 0])); FOOT[-1] = (STOP, FOOT[-1][1], np.array([FOOT[-1][1] * .22, Y(STOP) - .05, 0]))
def ground(t): ts = [f[0] + .1 for f in FOOT]; return np.interp(t, ts, [f[2][2] for f in FOOT])
def foot(t, side):
    me = [f for f in FOOT if f[1] == side]; i = max([k for k, f in enumerate(me) if f[0] <= t], default=0); a = me[i]; st = a[0] + (.27 if i + 1 < len(me) else 99)
    if t <= st or i + 1 >= len(me): return a[2], 0.
    b = me[i + 1]; u = (t - st) / max(.05, b[0] - st); q = sm(0, 1, u); p = mix(a[2], b[2], q); p = p + [0, 0, .34 * np.sin(np.pi * u) ** .8 + .10 * np.sin(np.pi * u)]; return p, np.sin(np.pi * u)
def ik(a, c, l1, l2, pole):
    d = c - a; L = np.linalg.norm(d); m = min(L, (l1 + l2) * .995); d = d / max(L, 1e-6); c = a + d * m; x = (l1 * l1 - l2 * l2 + m * m) / (2 * m); h = np.sqrt(max(l1 * l1 - x * x, 1e-6)); p = np.asarray(pole, float); p = unit(p - d * (p @ d)); return a + d * x + p * h, c
# ---- the skin ---------------------------------------------------------------------------------------------------------
PAL = [rgb(c) for c in ('#6a62b8', '#c23a86', '#3fb0c0', '#c8a838', '#120a28')]
def carpet(P, s=0.):
    p = np.asarray(P, float); c = np.broadcast_to(PAL[0], p.shape).copy(); a = noise(p + s, 7.5, 1.); b = noise(p + 3 + s, 9., 2.); d = noise(p + 7 + s, 10., 4.)
    c[np.abs(a) < .15] = PAL[4]; c[np.abs(b - .15) < .10] = PAL[2]; c[d > .55] = PAL[1]; c[b < -.62] = PAL[3]; return c
def limb(P, r, s, k=26, n=16):
    P = spline(P, k); r = np.interp(np.linspace(0, 1, k), np.linspace(0, 1, len(r)), r); m = tube(P, r, PAL[0], n); u = np.repeat(np.concatenate([[0], np.linspace(0, 1, k), [1]]), n) * 1.1; a = np.tile(np.linspace(0, 2 * np.pi, n, endpoint=False), k + 2); m.C = carpet(np.stack([.13 * np.cos(a) + s, .13 * np.sin(a), u], 1), s); return m
def hand(w, dir_, up, side, spread=1., fist=0.):
    d = unit(np.asarray(dir_, float)); u = np.asarray(up, float); u = unit(u - d * (u @ d)); x = np.cross(d, u); o = [ball(w + d * .05, (.045, .045, .045), PAL[0], 10)]
    for k, a in enumerate((-.42, -.14, .14, .42)): e = unit(d + x * a * spread); o.append(tube([w + d * .05 + x * a * .08, w + e * .18 - u * .02 * fist, w + e * (.34 - .12 * fist) - u * (.02 + .10 * fist)], [.017, .014, .008], PAL[0] * .9, 6))
    e = unit(d * .5 + x * -side * 1.0); o.append(tube([w + d * .02, w + e * .10, w + e * .17 + d * .03], [.018, .014, .009], PAL[0] * .9, 6)); return o
def head(t, jaw, wide, look):
    n = 44; b = ball((0, 0, 0), 1, PAL[0], n); V = b.V; z = V[:, 2]; k = np.where(z < 0, 1 - .30 * z ** 2 * 1.0, 1.); V = V * np.stack([.150 * k, .165 * k, np.where(z < 0, .205 + .055 * jaw, .175)], 1); b.C = carpet(V * 1.25, 11.); N = b.V
    for x in (-1, 1): q = np.hypot((V[:, 0] - x * .062) / .060, (V[:, 2] - .030) / .074); V[:, 1] += .030 * np.exp(-q ** 2 * 1.4) * (V[:, 1] < 0); b.C[(q < 1) & (V[:, 1] < 0)] = rgb('#0a0418')
    o = [Mesh(V, b.F, b.C)]; surf = lambda x, z: -.165 * np.sqrt(np.clip(1 - (x / .152) ** 2 - (z / np.where(z < 0, .215 + .055 * jaw, .175)) ** 2, .02, 1)) * (1 - .16 * np.where(z < 0, (z / .2) ** 2, 0)) - .010
    U, Q = np.meshgrid(np.linspace(-1, 1, 49), np.linspace(0, 1, 21), indexing='ij'); w = .120 + .012 * wide - .02 * jaw; top = -.062 + .060 * U ** 2; op = (.046 + .125 * jaw) * np.sqrt(np.clip(1 - U ** 2, 0, 1)); X = U * w; Z = top - op * Q; M = np.stack([X, surf(X, Z), Z], -1).reshape(-1, 3); C = np.broadcast_to(rgb('#3a0010'), M.shape).copy(); th = .030 / np.maximum(op, .004); gap = (np.abs(((U * 5.5) % 1) - .5) > .40); up_ = (Q < th) & ~gap; lo = (Q > 1 - th * .8) & ~gap; C[(up_ | lo).ravel()] = rgb('#d8c890'); o.append(Mesh(M, grid_faces(49, 21), C, E=np.where((up_ | lo).ravel(), .22, 0)))
    for x in (-1, 1): e = np.array([x * .062, -.122, .035]); o += [ball(e, (.027, .022, .027), rgb('#fff0b0'), 14, 1, 1.6), ball(e + [.012 * look[0], -.019, .012 * look[1]], (.008, .006, .009), rgb('#100010'), 10)]
    s = np.linspace(0, 1, 16); sw = .10 * np.sin(2 * np.pi * t) ; cp = spline([(0, .01, .10), (0, .03, .25), (.10 + .3 * sw, .09, .33), (.24 + sw, .13, .24), (.27 + 1.6 * sw, .14, .06)], 16); o.append(tube(cp, np.interp(s, [0, .12, .4, 1], [.158, .135, .070, .018]), np.where((np.arange(16) // 2 % 2)[:, None] == 0, rgb('#1a2f8c'), rgb('#e8c23a')), 16)); o += [ball(cp[-1], .050, rgb('#e8c23a'), 12, 1, .2), tube([(.175 * np.cos(a), .172 * np.sin(a) + .008, .098) for a in np.linspace(0, 2 * np.pi, 22)], .022, rgb('#c8b890'), 8)]; return o
# ---- what he does with his hands: (time, right, left) in his chest's own space (right = +x on the picture's left... he faces -y) --------
def key(t, ks):
    if t <= ks[0][0]: return np.asarray(ks[0][1], float)
    for (a, x), (b, y) in zip(ks, ks[1:]):
        if t < b: return mix(np.asarray(x, float), np.asarray(y, float), sm(a, b, t))
    return np.asarray(ks[-1][1], float)
def arms(t):
    b = 2 * t; sw = np.sin(np.pi * b); ch = np.abs(np.cos(np.pi * b)) ** 2      # half-beat swing, a chop on every beat
    run = [np.array([.42, -.12 - .36 * sw, -.62 + .16 * abs(sw)]), np.array([-.42, -.12 + .36 * sw, -.62 + .16 * abs(sw)])]
    chop = lambda s: np.array([s * .20, -.55, -.06 - .26 * ch]); low = lambda s: np.array([s * .46, -.22, -.42 + .06 * ch]); wide_ = lambda s: np.array([s * .72, -.22, -.02 + .16 * ch]); head_ = lambda s: np.array([s * .24, -.20, .30 + .06 * ch]); sh = lambda s: np.array([-s * .02, -.24, .02 - .05 * ch])
    P = [(0, run, None), (1.0, (chop(1), low(-1)), None), (3.0, (low(1), chop(-1)), None), (4.4, (wide_(1), wide_(-1)), None), (5.4, (sh(1), low(-1)), None), (6.9, (chop(1), chop(-1)), None), (8.0, run, None), (9.35, run, None)]; i = max(k for k, p in enumerate(P) if p[0] <= t); w = sm(0, .22, t - P[i][0]) if i else 1; p = P[i][1]; q = P[max(0, i - 1)][1]; return [mix(q[k], p[k], w) for k in (0, 1)]
BTN0 = np.array([0, Y(STOP) - .62, .95])
def _word():
    im = np.zeros((44, 220), 'u1'); cv2.putText(im, 'SNOOZE', (6, 36), cv2.FONT_HERSHEY_DUPLEX, 1.45, 255, 5, cv2.LINE_AA); a = (np.arange(220) / 219 - .5) * 1.9; z = .046 - np.arange(44) / 43 * .108; A, Z = np.meshgrid(a, z); v = im > 110; X = np.stack([.219 * np.sin(A), -.219 * np.cos(A), Z], -1).reshape(-1, 3); return Mesh(X, grid_faces(44, 220), np.where(v.reshape(-1, 1), rgb('#c00010'), rgb('#e8e4d8')), E=.25)
WORD = _word()
def button(at, tilt, press):
    o = [tube([(0, 0, -.07), (0, 0, .05)], np.array([.215, .200]), rgb('#e8e4f4'), 26), tube([(0, 0, .04), (0, 0, .075)], .165, rgb('#5a5a70'), 24)]; d = ball((0, 0, .06 - .06 * press), (.150, .150, .125), rgb('#ff1020'), 24, 1, .55 + 1.6 * press); return join(o + [d, WORD]).at(rot('x', tilt), at)
def body(t):
    air = LEAP < t < LAND; u = (t - LEAP) / (LAND - LEAP); y = Y(t); b2 = np.sin(np.pi * ((t % .5) / .5)); g = ground(t); z = 1.02 + g + .11 * b2 - .10 * np.exp(-((t % .5) - .07) ** 2 / .004)
    if air: z = 1.02 + mix(FOOT[21][2][2], 0, u) + 1.15 * 4 * u * (1 - u)
    cr = 0.
    if t > LAND: z = mix(z, .98, sm(LAND, STOP, t)) - .30 * np.exp(-((t - LAND - .10) / .12) ** 2)
    if t > STOP: cr = sm(STOP, GRAB, t) - sm(GRAB + .05, UP, t); z = .97 - .22 * cr + .02 * np.sin(2 * np.pi * t) - (.07 * np.exp(-((t - SLAM - .05) / .09) ** 2)) + (.06 * abs(np.sin(2 * np.pi * (t - SLAM))) if t > SLAM + .2 else 0)
    pel = np.array([.05 * np.sin(np.pi * 2 * t), y, z]); lean = .16 + .10 * (8 < t < 9.5) + .30 * (air and 1) * (1 - u) + .62 * cr; tw = .20 * np.sin(2 * np.pi * t) * (t < LEAP); back = sm(4.5, 4.75, t) * sm(5.45, 5.2, t); R = rot('z', tw + .5 * back) @ rot('x', lean); ch = pel + R @ [0, 0, .60]; m = []
    J = JAW[min(len(JAW) - 1, int(t * FPS))] * (t < 12.75); Wd = WIDE[min(len(WIDE) - 1, int(t * FPS))]
    if t > SLAM: J = .75
    m.append(limb([pel + R @ [0, 0, -.06], pel + R @ [0, .0, .16], pel + R @ [0, .015, .40], ch + R @ [0, 0, .02], ch + R @ [0, 0, .10]], [.092, .076, .128, .150, .046], 0., 34, 24))
    # head: bobs on the beat, looks at us
    bob = np.exp(-((t % .5) / .12)); H_ = rot('z', .10 * np.sin(np.pi * t) + 2.2 * back) @ rot('x', .10 + .22 * bob + .15 * cr) @ rot('y', .12 * np.sin(np.pi * 2 * t)); nk = ch + R @ [0, -.01, .10]; hc = nk + np.array([0, -.05 - .03 * bob, .30 - .03 * bob]); m.append(limb([nk - [0, 0, .06], nk + (hc - nk) * .5, hc - [0, 0, .10]], [.046, .034, .044], 5., 10, 12)); m.append(join(head(t, J, Wd, (0, 0))).at(H_, hc, 1.12))
    hs = arms(t); right, left = [ch + rot('z', tw * .5) @ h for h in hs]; Bt = 0.
    if air: k = sm(.0, .25, u); f = 1 - sm(.8, 1, u); right = mix(right, ch + [.18, -.75, .32], k * f); left = mix(left, ch + [-.25, .68, .16], k * f)
    btn = None
    if t > LAND + .3:
        hold = key(t, [(STOP + .1, BTN0), (GRAB, BTN0), (UP, ch + [0, -.50, .02]), (99, ch + [0, -.50, .02])]) if t < UP else ch + [0, -.50, .02 - .03 * np.exp(-((t - SLAM - .04) / .08) ** 2)]; tl = .42 * sm(GRAB, UP, t); press = sm(SLAM - .02, SLAM + .04, t) * (.55 + .45 * sm(SLAM + .5, SLAM + .3, t)); btn = button(hold, tl, press); q = sm(LAND + .3, GRAB - .05, t); L_ = hold + [-.215, 0, -.03]; Rr = hold + [.215, 0, -.03]
        up_ = hold + [.46, -.06, .62]; dn = hold + [.02, -.16, .20]; Rr = mix(mix(Rr, up_, sm(UP - .1, SLAM - .16, t)), dn, sm(SLAM - .13, SLAM, t)); Rr = mix(Rr, hold + [.56, -.1, .52 + .12 * np.sin(4 * np.pi * t)], sm(SLAM + .35, SLAM + .6, t)); right, left = mix(right, Rr, q), mix(left, L_, q)
    for s, h in ((1, right), (-1, left)):
        a = ch + R @ [s * .175, 0, .045]; e, w = ik(a, h, .52, .56, (s * .9, .55, -.45)); m.append(limb([a - [s * .05, 0, 0], a, mix(a, e, .5), e, mix(e, w, .5), w], [.042, .052, .034, .036, .028, .020], 3. + s, 30, 12)); d = unit(w - e); m += hand(w, mix(d, np.array([0, -1., .1]), .3 if t < LAND else 0), (0, 0, 1), s, 1.2, .1)
    for s in (1, -1):
        hp = pel + R @ [s * .085, 0, -.03]; f, sw = foot(t, s); f = f + [0, 0, .07]
        if air: k = sm(.02, .25, u) * (1 - sm(.80, 1, u)); f = mix(f, pel + (np.array([.08, -.78, -.42]) if s == FOOT[22][1] else np.array([-.08, .80, -.36])), max(k, 0)) if k > 0 else f
        kn, an = ik(hp, f, .53, .53, (s * .25, -1, .1)); m.append(limb([hp + [0, 0, .04], hp, mix(hp, kn, .5), kn, mix(kn, an, .45), an], [.050, .066, .044, .042, .033, .023], 20. + s, 32, 12)); m.append(tube([an + [0, .06, -.03], an + [0, -.05, -.035], an + [s * .02, -.21, -.05 + .02 * sw]], np.array([[.035, .035], [.045, .035], [.050, .016]]), PAL[0], 10))
    return m, pel, ch, hc, btn
# ---- the clocks -------------------------------------------------------------------------------------------------------
def _clock():
    R1, F1 = rgb('#c88a10'), rgb('#e8dcb0'); o = [tube([(0, .07, 0), (0, -.06, 0)], .15, R1, 20, E=.15), tube([(0, -.055, 0), (0, -.068, 0)], .118, F1, 20, E=.45), ball((.075, 0, .16), (.055, .05, .045), R1, 10, 1, .4), ball((-.075, 0, .16), (.055, .05, .045), R1, 10, 1, .4), box((0, -.074, .04), (.012, .004, .045), (0, 0, 0)), box((.028, -.074, -.004), (.034, .004, .010), (0, 0, 0))]; return join(o)
CLK = _clock(); C_ = [(rng.uniform(-1, 1), rng.uniform(0, 1), rng.uniform(-1, 1), rng.uniform(0, 6.3), rng.uniform(.8, 1.25)) for _ in range(26)]
def clocks(t, pel):
    o = []; c = sm(3.1, 4.3, t)
    if t < 2.9: return o
    for i, (x, d, z, p, k) in enumerate(C_):
        if t > SLAM: 
            g = t - SLAM; q = np.array([x * 1.5, 1.0 + 1.6 * d, 1.75 + .55 * z]) ; pos = np.array([pel[0], Y(STOP), 0]) + q + [0, 0, .9 * g - 5.2 * g * g]; 
            if pos[2] < -1: continue
            o.append(CLK.at(rot('y', 7 * g * x) @ rot('x', 5 * g), pos, k)); continue
        near = mix(5.5 + 3 * d, .75 + 1.9 * d, c * (.9 + .1 * np.sin(t))); spread = mix(.5, 1.15, sm(3.5, 7, t)); pos = np.array([pel[0] + spread * (1.25 * x + .25 * np.sin(2.3 * t + p)), pel[1] + near, 1.85 + spread * .62 * z + .14 * np.sin(5 * t + p) + (.5 * (LEAP < t < LAND)) * .6]); sh = .16 * np.sin(55 * t + p); fl = .9 * np.sin(38 * t + p); o.append(CLK.at(rot('y', sh) @ rot('z', .25 * np.sin(2 * t + p)), pos, k))
        for s in (-1, 1): w = tube([(0, 0, 0), (s * .16, .03, .03), (s * .32, .05, -.02)], np.array([[.02, .02], [.075, .012], [.02, .006]]), rgb('#a8a498'), 6, up=(0, 1, 0), E=.05).at(rot('y', -s * fl), pos + [s * .13 * k, .03, .05], k); o.append(w)
    return o
# ---- the place ----------------------------------------------------------------------------------------------------------
STONE, DK = rgb('#4c4a4c'), rgb('#1c1b20')
def world():
    o = []; r = np.random.default_rng(4)
    def blk(c, h, col=STONE): b = box(c, h, col, sub=9); b.C = b.C * (1 + .30 * noise(b.V, 5.) + .22 * noise(b.V, 17.))[:, None] * np.where(b.V[:, 2] > c[2] + h[2] - .02, 1.25, .55)[:, None]; o.append(b)
    for i, (t, s, p) in enumerate(FOOT):
        if t < LEAP + .01: big = (i % 4 == 1); blk((p[0] * .6, p[1] - .02, p[2] - 1.0), (.46 if big else .30, .50 if big else .27, 1.0))
    yl = Y(LAND); blk((0, yl - 2.2, -1.0), (1.5, 2.65, 1.0)); blk((0, BTN0[1], .40), (.24, .24, .46), rgb('#7a7488'))
    yy = 3.0
    while yy > Y(STOP) - 6:
        for s in (-1, 1):
            if s > 0 and Y(LAND) - 3.5 < yy < Y(LEAP) + 3: r.random(9); continue
            blk((s * r.uniform(2.0, 3.0), yy, r.uniform(-1.2, .5)), (r.uniform(.3, .6), r.uniform(.3, .6), 1.4), DK); blk((s * r.uniform(3.8, 5.0), yy + r.uniform(-.5, .5), 1.5), (.6, .5, r.uniform(2.2, 4.5)), DK * .8)
            if r.random() < .45: o.append(tube([(s * r.uniform(3.4, 5.2), yy + 1, 6), (s * 4.2, yy + 1, -1)], .16, rgb('#ff5a08'), 8, E=2.2))
            if r.random() < .5: q = (s * 3.4, yy, 2.0); o += [tube([(q[0], q[1], .5), q], .05, DK, 6), ball(np.add(q, (0, 0, .16)), (.10, .10, .20), rgb('#ffb03a'), 8, E=4.)]
        yy -= 1.9
    for k in range(9): x = -9 + 2.2 * k; o.append(box((x, 12, r.uniform(1, 3)), (.9, .6, 3.5), DK * .5))
    return join(o)
WORLD = world(); _g = np.meshgrid(np.linspace(-9, 9, 110), np.linspace(-7, 16, 150), indexing='ij')
def lava(t, y0):
    X = np.stack([_g[0], np.round(y0 / .155) * .155 + _g[1], 0 * _g[0] - .55], -1).reshape(-1, 3); a = noise(X * [1, 1, 0] + [0, 0, .25 * t], 1.5) + .5 * noise(X * [1, 1, 0] + [.2 * t, 5, 0], 4.); X[:, 2] += .05 * a; k = np.clip(.5 + .55 * a, 0, 1)[:, None]; C = mix(rgb('#e02800'), rgb('#ff7a10'), k); cr = np.abs(noise(X * [1, 1, 0], 2.2, 3.)) < .07; C[cr] = rgb('#8a1400'); return Mesh(X, grid_faces(110, 150), C, E=np.where(cr, .25, .95))
def sky(t, y0, side):
    g = np.meshgrid(np.linspace(-26, 26, 30), np.linspace(-3, 22, 26), indexing='ij'); z = g[1].ravel(); X = np.stack([g[0].ravel(), 0 * z + 17, z], -1); n = noise(X * [1, 0, 1], .5)
    C = mix(rgb('#3a0c08'), rgb('#07070f'), sm(0, 4 + 2 * n, z)[:, None]) if not side else mix(rgb('#ff5a14'), rgb('#4a0c08'), sm(-1, 7 + 2 * n, z)[:, None]); m = Mesh(X, grid_faces(30, 26), C, E=.9 if not side else 1.1); return m.at(rot('z', np.pi / 2) if side else None, (0 if side else 0, y0, 0))
def fireworks(t, y0):
    o = []; g0 = t - SLAM
    if g0 < 0: return o
    r = np.random.default_rng(9)
    if g0 < .75: k = g0 / .75; o.append(ball((0, y0 + 5.6, 1.7), .4 + 3.6 * k ** .5, rgb('#ffd060'), 20, E=5. * (1 - k) ** 1.5)) if g0 < .32 else None; a = r.normal(size=(70, 3)); a = unit(a); [o.append(tube([(0, y0 + .9, 1.5) + q * (3.2 * k ** .5), (0, y0 + .9, 1.5) + q * (3.2 * k ** .5 + .35)], .03 * (1 - k) + .004, rgb('#ffe9a0'), 4, E=6.)) for q in a]
    for i in range(9):
        t0 = .12 + .21 * i; g = g0 - t0; c = np.array([r.uniform(-2.6, 2.6), y0 + r.uniform(3.5, 6), r.uniform(2.9, 5.0)]); col = [rgb(x) for x in ('#ffffff', '#ff4a6a', '#5ad8ff', '#ffe04a', '#b06aff')][i % 5]; a = unit(r.normal(size=(46, 3)))
        if 0 < g < 1.1:
            R = 1.5 * (1 - np.exp(-3.2 * g)); f = (1 - g / 1.1)
            for q in a: p = c + q * R - [0, 0, .5 * g * g]; o.append(tube([p, p - q * (.30 * f + .03)], .022 * f + .004, col, 4, E=7. * f))
    return o
# ---- the camera, and the whole picture -------------------------------------------------------------------------------------
class Cam:
    def __init__(s, eye, at, fov, roll=0.): e, a = np.asarray(eye, float), np.asarray(at, float); f = unit(a - e); r = unit(np.cross(f, [0, 0, 1])); u = np.cross(r, f); c, q = np.cos(roll), np.sin(roll); s.eye, s.fov, s.R = e, fov, np.stack([r * c + u * q, u * c - r * q, f])
def shot(t):
    m, pel, ch, hc, btn = body(t); hw = lambda f, a: a * np.array([np.sin(f * t) + .5 * np.sin(2.3 * f * t + 1), np.sin(1.3 * f * t + 2), np.sin(1.7 * f * t)]); side = LEAP - .02 <= t < LAND + .10; ys = np.mean([Y(t + d) for d in np.linspace(-.35, .35, 9)])
    if side: cam = Cam((5.6, pel[1] - .5, 1.7), (0, pel[1] - .25, 1.55), 48)
    elif t < LEAP: d = 3.05 - .45 * sm(1.2, 2.2, t) * sm(3.6, 3.0, t) - .55 * sm(5.4, 6.2, t) * sm(8.2, 7.6, t); sx = .9 * sm(.8, 0, t) + .35 * np.sin(.7 * t); cam = Cam(np.array([sx, ys - d, 1.62]) + hw(2.6, .035), np.array([0, ys, 1.22 + .5 * ground(t)]) + hw(3.1, .02), 52, .02 * np.sin(1.7 * t))
    else: q = sm(UP - .3, SLAM, t); sk = .06 * np.exp(-max(0, t - SLAM) / .25) * (t > SLAM); cam = Cam(np.array([0, Y(STOP) - mix(3.5, 2.75, q) + .10 * max(0, t - SLAM), mix(1.35, 1.40, q)]) + hw(2.4, .03) + sk * np.sin([90 * t, 70 * t, 110 * t]), np.array([0, Y(STOP), mix(1.05, 1.42, q)]) + hw(3, .015), 50)
    fb = np.exp(-max(0, t - SLAM) / .22) * (t > SLAM); k = [('key', 'AREA', (pel[0] - 1.1, pel[1] - 3.2, 3.6), 95, (.86, .92, 1), .7, tuple(ch)), ('lav', 'AREA', (pel[0], pel[1] - .8, -.35), 40, (1, .36, .08), 2.4, tuple(ch)), ('rim', 'AREA', (pel[0] + 1.6, pel[1] + 2.0, 3.6), 150, (1, .42, .22), .8, tuple(ch)), ('bang', 'POINT', (0, pel[1] + 1.0, 2.2), 900 * fb + (60 * abs(np.sin(9 * t)) if t > SLAM else 0), (1, .8, .5), .4, None)]
    if side: k[0] = ('key', 'AREA', (3.6, pel[1] - 1.5, 3.4), 170, (1, .82, .75), 1.0, tuple(ch))
    return join([*m, *([btn] if btn is not None else [button(BTN0, 0, 0)]), *clocks(t, pel), WORLD, lava(t, ys), sky(t, ys, side), *fireworks(t, Y(STOP))]), cam, k
def main(fr, out):
    os.makedirs(out, exist_ok=True); F = list(range(*map(int, fr.split('-')))) if '-' in fr else [int(x) for x in fr.split(',')]; S = stage.Stage(W, H, 12); S.world((.10, .10, .20), .7)
    for f in F:
        p = os.path.join(out, '%04d.png' % f)
        if os.path.exists(p): continue
        m, cam, li = shot(f / FPS); [S.light(*q) for q in li]; S.set(m.V, m.F, m.C, m.E); L = S.shoot(cam, os.path.join(out, '_%d.png' % os.getpid())); L = np.clip(L, 0, 1); cv2.imwrite(p, (L[..., ::-1] * 255 + .5).astype('u1'))
if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
