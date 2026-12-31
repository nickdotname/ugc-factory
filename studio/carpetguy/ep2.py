"""The carpet guy: a tall thing with the skin of an arcade carpet and a nightcap raps his way over lava, chased by alarm clocks, to the snooze button.
   rap.py FRAMES|a-b OUTDIR"""
import json, os, sys
import numpy as np, cv2
from kit import *
import stage
FPS, S0, T1 = 24, 54.72, 15.3; W, H = 216, 384
rng = np.random.default_rng(3)
# ---- the voice ------------------------------------------------------------------------------------------------------
def voice():
    import soundfile as sf, re
    v, sr = sf.read('songs/subway-maintenance/stems/Vocals.ogg', dtype='float32', always_2d=True); v = v.mean(1); n = int(T1 * FPS) + 2
    e = np.array([np.sqrt(np.mean(v[int((S0 + (i - .4) / FPS) * sr):int((S0 + (i + 1.2) / FPS) * sr)] ** 2) + 1e-12) for i in range(n)]); j = np.clip((e / np.percentile(e, 90)) ** .9, 0, 1.15); wd = np.zeros(n)
    for x in json.load(open('songs/subway-maintenance/lines.json')):
        for w, t in x[1]:
            i = int((t - S0) * FPS)
            if 0 <= i < n: q = re.findall('[aeiouy]+', w.lower()) or ['e']; wd[i:i + 9] = -.8 if q[0][0] in 'ou' or w[:1].lower() == 'w' else .7 if q[0][0] in 'ei' else .1; w[:1].lower() in 'mbp' and j.__setitem__(slice(max(0, i - 1), i + 1), j[max(0, i - 1):i + 1] * .15)
    return j, np.convolve(wd, [.25, .5, .25], 'same')
JAW, WIDE = voice()
# ---- where he goes ---------------------------------------------------------------------------------------------------
P_, T0 = 1 / 3, .06; ph = lambda t: ((t - T0) % P_) / P_
LEAP, LAND, STOP, GRAB, UP, SLAM = 10.73, 12.06, 12.70, 12.86, 13.22, 13.40
_t = np.linspace(-1, 17, 1801); _v = np.interp(_t, [-1, 4.6, 5.0, 9.2, 9.6, 10.7, 10.74, 12.05, 12.07, 12.7, 17], [2.3, 2.3, 2.9, 2.9, 2.3, 2.6, 3.3, 3.3, 1.6, 0, 0]); _y = np.cumsum(_v) * .01; Y = lambda t: np.interp(t, _t, _y)
YAW = lambda t: np.pi * sm(4.55, 4.95, t) * (1 - sm(9.25, 9.65, t))            # his body turns away from us; his face does not
SPIN = lambda t: 2 * np.pi * (sm(3.25, 3.95, t) - sm(7.55, 8.05, t) + 4 * (1 - (1 - np.clip((t - 13.55) / 1.25, 0, 1)) ** 2.2))
STEPS = [T0 + P_ * k for k in range(-2, 33)] + [LAND, LAND + P_, STOP]
FOOT = []; r_ = np.random.default_rng(8); hh = 0.
for i, t in enumerate(STEPS):
    sd_ = -1 if i % 2 else 1; hh = 0 if t >= LAND else float(np.clip(hh + r_.uniform(-.10, .11), -.16, .20)); FOOT.append((t, sd_, np.array([sd_ * .13 * np.cos(YAW(t)), Y(t) + .17, hh])))
FOOT[-2] = (FOOT[-2][0], FOOT[-2][1], np.array([FOOT[-2][1] * .20, Y(STOP) - .03, 0])); FOOT[-1] = (STOP, FOOT[-1][1], np.array([FOOT[-1][1] * .22, Y(STOP) - .05, 0])); IL = 35
def ground(t): ts = [f[0] + .1 for f in FOOT]; return np.interp(t, ts, [f[2][2] for f in FOOT])
def foot(t, side):
    me = [f for f in FOOT if f[1] == side]; i = max([k for k, f in enumerate(me) if f[0] <= t], default=0); a = me[i]; st = a[0] + (.17 if i + 1 < len(me) else 99)
    if t <= st or i + 1 >= len(me): return a[2], 0.
    b = me[i + 1]; u = (t - st) / max(.05, b[0] - st); q = sm(0, 1, u); p = mix(a[2], b[2], q); p = p + [0, 0, (.30 if t < LEAP else .15) * np.sin(np.pi * u) ** .8 + .04 * np.sin(np.pi * u)]; return p, np.sin(np.pi * u)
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
    b = (t - T0) / (2 * P_); sw = np.sin(np.pi * b); ch = np.abs(np.cos(np.pi * b)) ** 2      # half-beat swing, a chop on every beat
    run = [np.array([.42, -.12 - .36 * sw, -.62 + .16 * abs(sw)]), np.array([-.42, -.12 + .36 * sw, -.62 + .16 * abs(sw)])]
    chop = lambda s: np.array([s * .20, -.55, -.06 - .26 * ch]); low = lambda s: np.array([s * .46, -.22, -.42 + .06 * ch]); wide_ = lambda s: np.array([s * .72, -.22, -.02 + .16 * ch]); head_ = lambda s: np.array([s * .24, -.20, .30 + .06 * ch]); sh = lambda s: np.array([-s * .02, -.24, .02 - .05 * ch])
    P = [(0, (wide_(1), wide_(-1)), None), (1.35, (chop(1), low(-1)), None), (2.7, (low(1), chop(-1)), None), (3.2, (wide_(1), wide_(-1)), None), (4.1, (chop(1), chop(-1)), None), (4.6, run, None), (6.0, (wide_(1), wide_(-1)), None), (7.4, run, None), (9.35, (chop(1), sh(-1)), None), (10.3, (wide_(1), wide_(-1)), None)]; i = max(k for k, p in enumerate(P) if p[0] <= t); w = sm(0, .22, t - P[i][0]) if i else 1; p = P[i][1]; q = P[max(0, i - 1)][1]; return [mix(q[k], p[k], w) for k in (0, 1)]
BTN0 = np.array([0, Y(STOP) - .62, .95])
def _sign():
    im = np.zeros((150, 150, 3), 'u1'); c = 75; poly = lambda R: np.array([[c + R * np.cos(np.pi / 8 + k * np.pi / 4), c + R * np.sin(np.pi / 8 + k * np.pi / 4)] for k in range(8)], np.int32); cv2.fillPoly(im, [poly(74)], (235, 230, 220)); cv2.fillPoly(im, [poly(67)], (205, 12, 14)); cv2.putText(im, 'STOP', (14, 92), cv2.FONT_HERSHEY_DUPLEX, 1.62, (245, 240, 230), 7, cv2.LINE_AA); g = np.linspace(-.33, .33, 150); X, Z = np.meshgrid(g, -g); V = np.stack([X, 0 * X - .02, Z], -1).reshape(-1, 3); F = grid_faces(150, 150); on = (im.reshape(-1, 3).sum(1) > 0); F = F[on[F].all(1)]; C = (im.reshape(-1, 3) / 255.) ** 2.2; return join([Mesh(V, F, C, E=.35), Mesh(V + [0, .03, 0], F, (.2, .2, .22)), tube([(0, .01, -.30), (0, .01, -.75)], .02, (.4, .4, .42), 8)])
SIGN = _sign()
BTN0 = np.zeros(3)
def button(at, tilt, press, k=1.): return SIGN.at(rot('x', tilt), at, k)
def body(t):
    air = LEAP < t < LAND; u = (t - LEAP) / (LAND - LEAP); y = Y(t); b2 = np.sin(np.pi * ph(t)); YW = YAW(t); g = ground(t); z = 1.02 + g + .07 * b2 - .05 * np.exp(-(ph(t) - .2) ** 2 / .03)
    if air: z = 1.02 + mix(FOOT[IL - 1][2][2], 0, u) + 1.0 * 4 * u * (1 - u)
    cr = 0.
    if t > LAND: z = mix(z, .98, sm(LAND, STOP, t)) - .30 * np.exp(-((t - LAND - .10) / .12) ** 2)
    if t > STOP: cr = .35 * (sm(STOP, GRAB, t) - sm(GRAB + .05, UP, t)); z = .97 - .22 * cr + .02 * np.sin(2 * np.pi * t) - (.07 * np.exp(-((t - SLAM - .05) / .09) ** 2)) + (.06 * abs(np.sin(2 * np.pi * (t - SLAM))) if t > SLAM + .2 else 0)
    pel = np.array([.05 * np.sin(np.pi * 2 * t), y, z]); lean = mix(-.13, .20, YW / np.pi) * (t < STOP) - .20 * (air and 1) * (1 - u) + .4 * cr; tw = .18 * np.sin(np.pi * (t - T0) / P_) * (t < LEAP); back = 0.; R = rot('z', tw + .5 * back) @ rot('x', lean); ch = pel + R @ [0, 0, .60]; m = []
    J = JAW[min(len(JAW) - 1, int(t * FPS))]; Wd = WIDE[min(len(WIDE) - 1, int(t * FPS))]
    m.append(limb([pel + R @ [0, 0, -.06], pel + R @ [0, .0, .16], pel + R @ [0, .015, .40], ch + R @ [0, 0, .02], ch + R @ [0, 0, .10]], [.092, .076, .128, .150, .046], 0., 34, 24))
    for i in range(9): z_ = .02 + .072 * i; m.append(ball(pel + R @ [0, .085 + .055 * np.sin(np.pi * min(1, i / 7)), z_], (.030, .034, .024), rgb('#cfc6a4'), 8))      # his spine
    for x in (-1, 1): m += [ball(pel + R @ [x * .085, .115, .47], (.055, .035, .085), PAL[0] * .75, 10), ball(pel + R @ [x * .062, .055, -.05], (.066, .062, .070), PAL[0] * .8, 12)]
    for i in range(4): m.append(tube(spline([pel + R @ [x * (.105 - .006 * i), -.075 - .05 * (1 - x * x), .30 + .062 * i - .02 * (1 - x * x)] for x in (-1, -.5, 0, .5, 1)], 12), .009, rgb('#cfc6a4') * .8, 5))      # and his ribs
    # head: bobs on the beat, looks at us
    bob = np.exp(-(((t - T0) % (2 * P_)) / .14)); H_ = rot('z', .10 * np.sin(np.pi * t) - YW + SPIN(t)) @ rot('x', .10 + .22 * bob + .15 * cr) @ rot('y', .12 * np.sin(np.pi * 2 * t)); nk = ch + R @ [0, -.01, .10]; hc = nk + np.array([0, -.03 * np.cos(YW) - .03 * bob, .30 - .03 * bob + .10 * sm(13.5, 13.8, t) * sm(14.9, 14.7, t)]); m.append(limb([nk - [0, 0, .06], nk + (hc - nk) * .5, hc - [0, 0, .10]], [.046, .034, .044], 5., 10, 12)); m.append(join(head(t, J, Wd, (0, 0))).at(H_, hc, 1.12))
    hs = arms(t); right, left = [ch + rot('z', tw * .5) @ h for h in hs]; Bt = 0.
    if air: k = sm(.0, .25, u); f = 1 - sm(.8, 1, u); right = mix(right, ch + [.18, -.75, .32], k * f); left = mix(left, ch + [-.25, .68, .16], k * f)
    btn = None
    if t > LAND + .3:
        fr = ch + [0, -.40, -.22 + .05 * abs(np.sin(np.pi * (t - SLAM) / P_)) * (t > SLAM)]; hold = key(t, [(STOP, ch + [.18, .34, -.30]), (GRAB, ch + [.18, .34, -.30]), (GRAB + .16, ch + [.52, -.10, .05]), (UP, fr)]) if t < UP else fr; btn = button(hold, .05, 0, .02 + .98 * sm(GRAB, GRAB + .12, t)) if t > GRAB else None; q = sm(LAND + .35, GRAB - .02, t); right, left = mix(right, hold + [.10, .03, -.40], q), mix(left, hold + [-.10, .03, -.52], sm(GRAB + .1, UP, t))
    for s, h in ((1, right), (-1, left)):
        a = ch + R @ [s * .175, 0, .045]; e, w = ik(a, h, .52, .56, (s * .9, .55, -.45)); m.append(limb([a - [s * .05, 0, 0], a, mix(a, e, .5), e, mix(e, w, .5), w], [.042, .052, .034, .036, .028, .020], 3. + s, 30, 12)); d = unit(w - e); m += hand(w, mix(d, np.array([0, -1., .1]), .3 if t < LAND else 0), (0, 0, 1), s, 1.2, .1)
    for s in (1, -1):
        hp = pel + R @ [s * .085, 0, -.03]; f, sw = foot(t, s); f = pel * [1, 1, 0] + rot('z', -YW) @ (f - pel * [1, 1, 0]) + [0, 0, .07]
        if air: k = sm(.02, .25, u) * (1 - sm(.80, 1, u)); f = mix(f, pel + (np.array([.08, -.78, -.42]) if s == FOOT[IL][1] else np.array([-.08, .80, -.36])), max(k, 0)) if k > 0 else f
        kn, an = ik(hp, f, .53, .53, (s * .25, -1, .1)); m.append(limb([hp + [0, 0, .04], hp, mix(hp, kn, .5), kn, mix(kn, an, .45), an], [.050, .066, .044, .042, .033, .023], 20. + s, 32, 12)); m.append(tube([an + [0, .06, -.03], an + [0, -.05, -.035], an + [s * .02, -.21, -.05 + .02 * sw]], np.array([[.035, .035], [.045, .035], [.050, .016]]), PAL[0], 10))
    c0 = pel * [1, 1, 0]; m = [join(m).at(rot('z', YW), c0 - rot('z', YW) @ c0)]; return m, pel, ch, hc, btn
# ---- the clocks -------------------------------------------------------------------------------------------------------
def _rat():
    G, K = rgb('#3c3632'), rgb('#8a5c58'); o = [ball((0, 0, .13), (.12, .24, .12), G, 16), ball((0, .24, .15), (.075, .13, .075), G, 14), ball((0, .37, .14), (.02, .02, .02), K, 8)] + [ball((x * .06, .19, .24), (.045, .015, .05), K, 8) for x in (-1, 1)] + [ball((x * .045, .30, .185), (.020, .02, .020), rgb('#ff2a10'), 8, 1, 3.) for x in (-1, 1)] + [tube(spline([(0, -.22, .10), (.06, -.42, .08), (-.05, -.62, .14), (.03, -.80, .20)], 14), np.linspace(.022, .006, 14), K, 6)]; o += [tube([(x * .08, y, .08), (x * .10, y + .02, .0)], .018, K, 6) for x in (-1, 1) for y in (-.13, .15)]; return join(o)
RAT = _rat(); C_ = [((-1 if i % 2 else 1) * rng.uniform(1.42, 2.1), rng.uniform(-1.2, 4.5), rng.uniform(0, 6.3), rng.uniform(1.0, 1.7)) for i in range(26)]
def clocks(t, pel):
    o = []
    for i, (x, d, p, k) in enumerate(C_):
        yy = Y(min(t, STOP)) + d - 9 * sm(3.0 + .05 * i, 1.6, t) + .3 * np.sin(1.7 * t + p); hop = abs(np.sin(11 * t + p))
        if t > SLAM: g = max(0, t - SLAM - .02 * i); z = max(0, 2.6 * g - 5 * g * g) if g < .52 else 0; o.append(RAT.at(rot('y', np.pi * sm(0, .45, g)) @ rot('z', 5 * min(g, .5)), (x, yy, .16 + z + .22 * sm(0, .4, g)), k)); continue
        o.append(RAT.at(rot('x', .25 * np.cos(11 * t + p)) @ rot('z', .12 * np.sin(3 * t + p)), (x, yy, .15 + .13 * hop), k))
    return o
# ---- the place ----------------------------------------------------------------------------------------------------------
STONE, DK = rgb('#57544c'), rgb('#26251f'); YA, YB = -8., 56.
def world(side):
    o = []; r = np.random.default_rng(4)
    def blk(c, h, col=STONE, hz=False):
        b = box(c, h, col, sub=8); b.C = b.C * (1 + .30 * noise(b.V, 5.) + .2 * noise(b.V, 17.))[:, None]
        if hz: e = (np.abs(b.V[:, 1] - c[1]) > h[1] - .11); k = ((b.V[:, 0] * 5 + b.V[:, 1] * 5) % 1) < .5; b.C[e] = np.where(k[e][:, None], rgb('#d8a818'), rgb('#15130f'))
        b.C *= np.where(b.V[:, 2] > c[2] + h[2] - .02, 1.2, .5)[:, None]; o.append(b)
    for i, (t, s, p) in enumerate(FOOT):
        if t < LEAP + .01: blk((p[0] * .3, p[1] - .02, p[2] - 1.0), (.36, .25, 1.0), STONE, i % 3 == 0)
    blk((0, Y(LAND) + 2.1, -1.0), (1.25, 2.5, 1.0), STONE, True)
    a = np.linspace(0, 1, 52); prof = np.array([(-2.6, -1 + 2.4 * q / .3) if q < .3 else (2.6, -1 + 2.4 * (1 - q) / .3) if q > .7 else (-2.6 * np.cos(np.pi * (q - .3) / .4), 1.4 + 1.9 * np.sin(np.pi * (q - .3) / .4)) for q in a])
    if side: prof = prof[:30]
    ys = np.arange(YA, YB, .16); G = np.array([[(x, y, z) for x, z in prof] for y in ys]); rib = (np.abs((ys % 3.2) - 1.6) < .16); G[rib, :, 0] *= .955; V = G.reshape(-1, 3); C = np.broadcast_to(rgb('#5c584a'), V.shape).copy() * (1 + .35 * noise(V, 1.6) + .22 * noise(V, 7.))[:, None]; tile = ((V[:, 1] / .32) % 1 < .12) | ((V[:, 2] / .3) % 1 < .12); C[tile] *= .55; st = (np.abs(V[:, 2] - 1.15) < .13); C[st] = rgb('#b8441c') * .9; C[np.repeat(rib, len(prof))] = rgb('#33302a'); o.append(Mesh(V, grid_faces(len(ys), len(prof)), np.clip(C, 0, 1)))
    for s in ((-1,) if side else (-1, 1)):
        blk((s * 2.0, (YA + YB) / 2, -.40), (.66, (YB - YA) / 2, .54), rgb('#48453c')); o.append(tube([(s * .82, YA, -.30), (s * .82, YB, -.30)], .045, rgb('#a8a49c'), 8))
        y = YA
        while y < YB: o.append(box((s * 1.25 * (not side) - side * 1.6, y, 3.02 if not side else 2.75), (.09, .62, .03), rgb('#e8ffe0'), E=3. if r.random() > .4 else .1)); o.append(ball((s * 2.45, y + 1.4, 1.75), (.09, .09, .09), rgb('#ff2010') if r.random() < .5 else rgb('#20ff50'), 8, 1, 6.)); y += 3.2
    return join(o)
WORLD, WSIDE = world(False), world(True); _g = np.meshgrid(np.linspace(-1.5, 1.5, 34), np.linspace(-7, 26, 190), indexing='ij')
def lava(t, y0):
    st = 33 / 189; X = np.stack([_g[0], np.round(y0 / st) * st + _g[1], 0 * _g[0] - .62], -1).reshape(-1, 3); a = noise(X * [1, 1, 0] + [0, 0, .5 * t], 2.2) + .5 * noise(X * [1, 1, 0] + [.3 * t, 5, 0], 5.); X[:, 2] += .05 * a; C = mix(rgb('#0c4a0c'), rgb('#69c81c'), np.clip(.5 + .5 * a, 0, 1)[:, None]); cr = np.abs(noise(X * [1, 1, 0], 3., 3.)) < .08; C[cr] = rgb('#0a3a10'); return Mesh(X, grid_faces(34, 190), C, E=np.where(cr, .2, .8))
def sky(t, y0, side): return box((0, y0 + 25.5, 1.), (3.2, .05, 2.8), rgb('#050604'), sub=2) if not side else join([box((-3.2, y0, 1.), (.05, 12, 7), rgb('#050604'), sub=2), box((-.9, y0, 3.25), (1.8, 12, .10), rgb('#1c1b16'), sub=6), box((1.6, y0, -1.6), (.3, 12, .75), rgb('#1c1b16'), sub=6)])
def train(y): # its nose, for the shot from the side
    o = [box((0, y - 3., 1.25), (1.25, 3., 1.35), rgb('#9aa0a4'), sub=10), box((0, y - 3., .65), (1.27, 3.02, .12), rgb('#c02818')), box((0, y + .01, 1.75), (.95, .02, .45), rgb('#101820'))] + [box((1.262, y - .8 - 1.3 * k, 1.75), (.01, .45, .38), rgb('#ffe9a0'), E=1.6) for k in range(4)] + [ball((x * .85, y + .02, .60), (.16, .06, .16), rgb('#fff6d0'), 14, 1, 9.) for x in (-1, 1)]; o[0].C *= (1 + .25 * noise(o[0].V, 3.))[:, None]; return join(o)
def fireworks(t, y0):
    g = t - SLAM; o = []; r = np.random.default_rng(int(t * FPS))
    if 0 < g < 1.3:                                    # the brakes: sparks off both rails
        f = 1 - g / 1.3
        for i in range(int(90 * f)): s = 1 if i % 2 else -1; d = unit(np.array([s * r.uniform(-.2, .8), r.uniform(.4, 2.2), r.uniform(.2, 1.6)])); q = r.uniform(.1, 2.4); p = np.array([s * .82, y0 - 1.9, -.2]) + d * q - [0, 0, .25 * q * q]; o.append(tube([p, p + d * r.uniform(.08, .35)], .012, rgb('#ffd070'), 4, E=9.))
    return o
# ---- the camera, and the whole picture -------------------------------------------------------------------------------------
class Cam:
    def __init__(s, eye, at, fov, roll=0.): e, a = np.asarray(eye, float), np.asarray(at, float); f = unit(a - e); r = unit(np.cross(f, [0, 0, 1])); u = np.cross(r, f); c, q = np.cos(roll), np.sin(roll); s.eye, s.fov, s.R = e, fov, np.stack([r * c + u * q, u * c - r * q, f])
def shot(t):
    m, pel, ch, hc, btn = body(t); hw = lambda f, a: a * np.array([np.sin(f * t) + .5 * np.sin(2.3 * f * t + 1), np.sin(1.3 * f * t + 2), np.sin(1.7 * f * t)]); side = LEAP - .02 <= t < LAND + .12; ys = np.mean([Y(t + d) for d in np.linspace(-.35, .35, 9)]); tr = .012 * np.array([np.sin(47 * t), 0, np.sin(61 * t)]) * (t < SLAM)
    q = sm(LAND, SLAM, t); dist = 3.0 - .35 * sm(1.2, 2.2, t) * sm(3.4, 3.0, t) - .25 * sm(5.2, 6., t) * sm(9., 8.4, t); yf = Y(STOP) - mix(4.2, 2.55, q) if t > LAND else ys - dist
    if side: cam = Cam((7.2, pel[1] - .42, 1.45), (0, pel[1] - .42, 1.40), 42)
    elif t < LEAP: cam = Cam(np.array([.55 * sm(.8, 0, t) + .22 * np.sin(.7 * t), yf, 1.60]) + hw(2.6, .03) + tr, np.array([0, ys, 1.22 + .4 * ground(t)]) + hw(3.1, .02) + tr, 52, .02 * np.sin(1.7 * t))
    else: sk = .10 * np.exp(-max(0, t - SLAM) / .22) * (t > SLAM); cam = Cam(np.array([0, yf - .05 * max(0, t - SLAM), 1.45]) + hw(2.4, .02) + tr + sk * np.sin([90 * t, 70 * t, 110 * t]), np.array([0, Y(STOP), 1.28]) + hw(3, .012), 52)
    kx = 1.6 if side else 0; k = [('key', 'AREA', (pel[0] + .7, yf - .1 if not side else pel[1] - 2.6, .9), 62 if not side else 150, (1, .93, .74), .5, tuple(ch)), ('lav', 'AREA', (pel[0], pel[1] - .4, -.4), 26, (.35, 1, .15), 1.4, tuple(ch)), ('rim', 'AREA', (pel[0] - 1.2, pel[1] + 2.2, 2.8), 95, (.55, 1, .75), .6, tuple(ch)), ('top', 'AREA', (pel[0] + 2.4 * kx, pel[1] - .9, 3.0), 14 if not side else 230, (.95, 1, .85), 1.0, tuple(ch)), ('red', 'POINT', (0, pel[1] - 1.2, 2.6), 60 * abs(np.sin(5 * t)) if t > SLAM else 0, (1, .1, .05), .3, None)]
    return join([*m, *([btn] if btn is not None else []), *([] if side else clocks(t, pel)), WSIDE if side else WORLD, lava(t, ys), sky(t, ys, side), *([train(pel[1] - 1.75)] if side else []), *fireworks(t, Y(STOP))]), cam, k
def main(fr, out):
    os.makedirs(out, exist_ok=True); F = list(range(*map(int, fr.split('-')))) if '-' in fr else [int(x) for x in fr.split(',')]; S = stage.Stage(W, H, 12); S.world((.08, .11, .09), .35)
    for f in F:
        p = os.path.join(out, '%04d.png' % f)
        if os.path.exists(p): continue
        m, cam, li = shot(f / FPS); [S.light(*q) for q in li]; S.set(m.V, m.F, m.C, m.E); L = S.shoot(cam, os.path.join(out, '_%d.png' % os.getpid())); L = np.clip(L, 0, 1); cv2.imwrite(p, (L[..., ::-1] * 255 + .5).astype('u1'))
if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
