"""What happens in The Eater, by the second: a broken picture is a floor of loose blocks; a small red thing eats the bad ones and the painting is under them.
Every bite of the wild part is a real hit of the record's drums (HITS, measured on the drums stem). scene(t) -> what draw.py draws. Lengths: the picture is 4.5 x 8."""
import os
import numpy as np, cv2
from afterhours import geo
from afterhours.geo import rot, unit
HERE = os.path.dirname(os.path.abspath(__file__)); FPS, N = 30, 649; DUR = N / FPS
REC = 8.728                                                  # film second + REC = the record's second (Talk)
DROP, DONE, BURST = 16.597 - REC, 26.433 - REC, 29.384 - REC
HITS = np.array([16.60, 16.84, 17.09, 17.58, 18.07, 18.57, 18.81, 19.06, 19.55, 20.04, 20.54, 20.78, 21.03, 21.52, 21.76, 22.00, 22.50, 22.99, 23.49, 23.73, 23.98, 24.47, 24.71, 24.96, 25.45, 25.95]) - REC
BT = 8.728 - REC + .4918 * np.arange(45)                     # the beats
MX, MY = 20, 40; PX, PY = 63, 112; NX, NY = PX + 2 * MX, PY + 2 * MY; B = 4.5 / PX          # blocks of the picture, and of the world round it
sm = lambda a, b, t: (lambda k: k * k * (3 - 2 * k))(np.clip((t - a) / (b - a), 0., 1.))
mix = lambda a, b, k: a + (b - a) * k
bump = lambda a, b, c, d, t: sm(a, b, t) * (1 - sm(c, d, t))
def keys(t, *kv):
    for (a, x), (b, y) in zip(kv, kv[1:]):
        if t < b: return mix(np.asarray(x, float), np.asarray(y, float), sm(a, b, t))
    return np.asarray(kv[-1][1], float)
rng = np.random.default_rng(11); lin = lambda c: np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)

# ---- the picture and how it is broken ------------------------------------------------------------------------------
_im = cv2.imread(os.path.join(HERE, '..', 'coverart', 'pictures', 'irises.jpg'))[..., ::-1].astype('f4') / 255; _h = len(_im); _m = int(.012 * _h); _im = _im[_m:-_m, _m:-_m]; _h, _w = _im.shape[:2]; _c = int(_h * PX / PY); _x = int((_w - _c) * .46); PICTURE = _im[:, _x:_x + _c]
_p = cv2.resize(PICTURE, (PX, PY), interpolation=cv2.INTER_AREA)[::-1]; _g = _p.mean(2, keepdims=True); _p = np.clip(_g + (_p - _g) * 1.28, 0, 1) ** 1.18; GOOD = np.pad(_p, ((MY, MY), (MX, MX), (0, 0)), 'reflect')          # round the picture, its own mirror: no edge and no ground
row = np.arange(NY); _s = rng.integers(-14, 15, NY // 4 + 1)[row // 4] * (rng.random(NY // 4 + 1)[row // 4] < .7); BAD = np.stack([np.roll(GOOD[j], _s[j], 0) for j in range(NY)])          # rows slip,
for _ in range(330): j, i, a, b = rng.integers(0, NY - 5), rng.integers(0, NX - 8), rng.integers(1, 5), rng.integers(5, 24); c = [(.95, .05, .55), (.02, .85, .80), (.35, .95, .10), (.98, .80, .05), (.45, .10, .95)][rng.integers(0, 5)]; BAD[j:j + a, i:i + b] = .30 * BAD[j:j + a, i:i + b] + .70 * np.float32(c)          # stretches repeat,
_k = rng.integers(0, 3, (NY // 5 + 1, NX // 9 + 1))[row // 5][:, np.arange(NX) // 9]; BAD = np.where((_k == 1)[..., None], BAD[..., [1, 2, 0]], np.where((_k == 2)[..., None], BAD[..., [2, 0, 1]], BAD)); BAD = np.clip(BAD * 1.1 + .02, 0, 1)          # and one colour goes its own way
yy, xx = np.mgrid[0:NY, 0:NX] + .5; X, Y = (xx - NX / 2) * B, (yy - NY / 2) * B; INP = (np.abs(X) < 2.25) & (np.abs(Y) < 4.)
LIFT = .03 + .12 * rng.random((NY // 2 + 1, NX // 3 + 1))[(yy // 2).astype(int), (xx // 3).astype(int)] + .07 * rng.random((NY, NX)) ** 3 + .30 * (rng.random((NY, NX)) < .022) * ~((np.abs(X) < 1.0) & (Y > -4.8) & (Y < -1.2)); TILT = rng.normal(0, .045, (NY, NX, 3)); R1, R2, R3 = rng.random((3, NY, NX))

# ---- where he goes --------------------------------------------------------------------------------------------------
HOME = np.array([-1.02, -1.75]); LASTB = (int(28 + MX), int(50 + MY)); LAST = np.array([(LASTB[0] + .5 - NX / 2) * B, (LASTB[1] + .5 - NY / 2) * B]); SEAT = np.array([.78, .62])
_hook = [(-.06, HOME), (BT[1], HOME + [.16, .26]), (BT[2], HOME + [.42, .40]), (BT[3], HOME + [.70, .30]), (BT[4], HOME + [.92, .08]), (BT[5], HOME + [1.02, -.24]), (BT[6], HOME + [1.02, -.52]), (BT[7], HOME + [1.02, -.74])]          # small honest bites, then down towards us
_rows = np.linspace(-2.5, 1.12, 7); _wild = []
for q in range(7): xs = np.linspace(-1.12, 1.12, 4); _wild += [(x + .22 * np.sin(5 * x + q * 2.2), _rows[q] + .30 * np.sin(3 * x + q)) for x in (xs if q % 2 == 0 else xs[::-1])]
_wild = np.array(_wild)[np.linspace(0, 27, 26).round().astype(int)]; _wild[0] = [.0, -2.5]; _wild[1] = [-.55, -2.35]
WILD = [(h, p) for h, p in zip(HITS, _wild)]
START = 1.35                                                 # what is clean when it begins: a small trail behind him
def _near(P, pts): return np.min([np.hypot(P[0] - a[0], P[1] - a[1]) for a in pts], 0)
_ax = np.stack([X, Y]); _wob = .05 * np.sin(X * 9 + 2 * np.sin(Y * 7)); _trail = [HOME + [-.02, 0], HOME + [-.14, -.22], HOME + [-.33, -.42], HOME + [-.60, -.56], HOME + [-.92, -.66], HOME + [-1.3, -.74]]; CLEAN0 = _near(_ax, _trail) + _wob < .30
T1 = np.full((NY, NX), 1e9); T1[CLEAN0] = -9.
for h, p in _hook: d = np.hypot(X - p[0], Y - p[1]) + _wob; T1 = np.minimum(T1, np.where(d < .40, h + .10 * d, 1e9))
T1 = np.where((T1 > -5) & (T1 < .03), .03, T1)          # nothing is eaten before the first frame
FRONT = BT[8] + .10                                          # and it all grows back: a wave from the far side
ROLL = FRONT + .28 * (3. - Y) + .10 * np.sin(X * 1.7); TR = ROLL + .10 * R1; _keep = np.hypot(X - _hook[-1][1][0], Y - _hook[-1][1][1]) + _wob < .33          # it stops round his feet
TR = np.where((T1 < 1e8) & ~_keep, TR, 1e9)
_t, _pp = np.array([w[0] for w in WILD]), np.array([w[1] for w in WILD]); _d = np.hypot(X[..., None] - _pp[:, 0], Y[..., None] - _pp[:, 1]) + _wob[..., None]; _n = _d.argmin(-1); T2 = _t[_n] + .02 + .11 * np.clip(_d.min(-1), 0, 2.2)          # every block belongs to one bite
_l = (np.abs(xx - .5 - LASTB[0]) < .6) & (np.abs(yy - .5 - LASTB[1]) < .6); T2[_l] = 1e9; T2[_keep] = T1[_keep]
TB = BURST + .05 + .30 * R2 + .055 * np.hypot(X - SEAT[0], Y - SEAT[1]); FLY = .34          # the burst: when each block is back in its place; how long a block is in the air
TB[CLEAN0] = 1e9
BAD[_l] = [.98, .06, .62]; BADCOL, GOODCOL = lin(BAD), lin(GOOD)


def broken(t):
    """which cells are broken now, and how many of the picture's own"""
    b = ((t < T1) & (T1 > -5)) | ((t >= TR) & (t < T2)) | ((T1 > 1e8) & (t < T2)) | ((TB < 1e8) & (t >= TB)); b &= ~((t >= T2) & (t < TB)); b &= ~((t >= T1) & (t < TR) & (t < T2)); return b
def left(t): return int((broken(t) & INP).sum())


def eater(t):
    """-> place (3), size, which way he looks (0: up the picture), lean back, open, wide smile/frown, stretch, gaze (x, z), lids, puff, arms"""
    w = DROP - .02 < t < DONE + .05; lean = .30; lids = .0; puff = .0; arms = .0; curve = .25; gaze = (0., .0); wide = .5
    seq = _hook if t < DROP - .5 else WILD; ts = np.array([a for a, _ in seq]); i = int(np.searchsorted(ts, t, 'right') - 1)
    if t < BT[8]:
        i = min(i, len(_hook) - 1); a, p = _hook[i]; b, q = _hook[min(i + 1, len(_hook) - 1)]; u = np.clip((t - a) / max(b - a, .01), 0, 1); k = sm(.35, 1, u); pos = mix(p, q, k); z = .10 * np.sin(np.pi * k); size = .36; o = float(np.exp(-((u - .86) / .16) ** 2) * (i < 7) + np.exp(-u / .07) * .6); chew = np.sin(u * 28) * np.exp(-u * 4) * .06; face = keys(t, (0, -2.35), (BT[2], -2.0), (BT[4], -2.2), (BT[5], -2.75), (BT[6], -2.85)); st = 1 + .16 * np.sin(np.pi * k) - .16 * np.exp(-u / .10) * (t > .05) + chew; lean = keys(t, (0, .55), (BT[3], .45), (BT[5], .12))
        if t > BT[7]: lids = .28 * bump(BT[7] + .05, BT[7] + .2, BT[8] - .1, BT[8] + .1, t); curve = .55; gaze = (-.05, .16)          # pleased with himself
    elif t < DROP:
        pos = _hook[-1][1].copy(); z = .0; u = t - BT[8]; look = bump(BT[8] + .15, BT[8] + .45, BT[12] - .1, BT[12] + .25, t); face = -2.85 - 1.35 * look; gaze = (0., .12 * look); st = 1 + .10 * np.exp(-((t - BT[8] - .30) / .10) ** 2); z = .16 * np.exp(-((t - BT[8] - .30) / .09) ** 2) + .42 * np.exp(-((t - FRONT - 1.54) / .15) ** 2); size = .36; o = .22 * look + .0; curve = -.5 * look + .1; wide = .25; shake = bump(BT[10], BT[10] + .2, BT[12], BT[12] + .2, t); pos = pos + [.012 * np.sin(t * 60) * shake, 0]; arms = .7 * look; lean = .12
        g = sm(BT[12] + .1, DROP - .12, t); lids = .52 * sm(BT[12] + .1, BT[13], t); size = .36 + .13 * g; o = max(o, .98 * sm(BT[13], DROP - .25, t)); wide = mix(wide, 1., g); curve = mix(curve, .1, g); st = st + .12 * g; pos = pos + [.010 * np.sin(t * 71) * g, .008 * np.sin(t * 83) * g]; arms = max(arms, g); lean = .12 + .16 * g          # right.
    elif t < DONE:
        i = int(np.clip(np.searchsorted(ts, t, 'right') - 1, 0, 25)); a, p = seq[i]; p = np.array(p); q = np.array(seq[i + 1][1]) if i < 25 else SEAT; b = seq[i + 1][0] if i < 25 else DONE; u = np.clip((t - a) / (b - a), 0, 1); k = sm(.16, 1., u); pos = mix(p, q, k); gap = b - a; z = (.24 + .42 * gap) * 4 * k * (1 - k); size = mix(.47, .76, ((t - DROP) / (DONE - DROP)) ** .8); o = float(np.clip(max(np.exp(-(u * gap) / .05) * .35, sm(.10, .34, u) * (1 - sm(.86, .99, u))), 0, 1)); st = 1 - .24 * np.exp(-(t - a) / .06) + .16 * np.sin(np.pi * k); wide = .95; curve = .35; lids = .36; arms = .9 * np.sin(np.pi * k); vx = q - p; face = np.pi - .50 * np.clip(vx[0], -1, 1) * np.sin(np.pi * k); face = -face; lean = .62; puff = .25 * ((t - DROP) / (DONE - DROP))
        if t < DROP + .06: st = 1.
    elif t < BURST + .08:
        pos = SEAT.copy(); u = t - DONE; z = 0.; size = .80; d = LAST - SEAT; to = np.arctan2(-d[0], d[1]) - 2 * np.pi; front = -np.pi - .14; face = mix(front, to, keys(t, (DONE + .55, 0), (DONE + .95, .88), (BURST - .85, .88), (BURST - .45, 0.))); lean = .62; puff = .55 + .12 * np.sin(t * 5); st = 1 - .20 * np.exp(-u / .12) * np.cos(u * 22) + .02 * np.sin(t * 5); curve = keys(t, (DONE, .5), (DONE + .5, .2), (DONE + 1.0, -.45)); o = keys(t, (DONE + 1.15, 0), (DONE + 1.42, .34), (DONE + 1.62, .30), (DONE + 1.86, 0.)); wide = .3; lids = keys(t, (DONE, .30), (DONE + .5, .34), (DONE + .8, .12), (DONE + 1.7, .12), (DONE + 1.95, .55), (BURST - .3, .10)); gaze = (0, keys(t, (DONE + .6, .0), (DONE + .9, -.16), (BURST - .8, -.16), (BURST - .5, .08)))
        g = sm(BURST - .62, BURST - .05, t); size += .16 * g; puff += .6 * g; st += .05 * np.sin(t * 55) * g; pos = pos + [.02 * np.sin(t * 66) * g, 0]; curve = mix(curve, 0, g); arms = g          # oh no
        if t > BURST: o = 1.; wide = 1.
    else:                                                    # out it all comes, and he shrinks and flies back to where he began
        u = np.clip((t - BURST - .08) / (DUR - BURST - .10), 0, 1); k = u ** 1.05; pos = mix(SEAT, HOME, k); z = 1.5 * 4 * k * (1 - k) * .55; size = mix(.94, .36, sm(0, .62, u)); o = float(1 - sm(.45, .85, u)); wide = 1 - .5 * u; face = mix(-np.pi - .14, -2.35, sm(.35, .95, u)); lean = mix(.9, .55, u); st = 1 + .18 * np.sin(np.pi * u) ; puff = .3 * (1 - u); lids = 0.; arms = 1 - u; curve = .25
    return dict(p=np.array([*pos, z]), size=float(size), face=float(face), lean=float(lean), open=float(np.clip(o, 0, 1)), wide=float(wide), st=float(st), curve=float(curve), lids=float(lids), gaze=(float(gaze[0]), float(gaze[1])), puff=float(puff), arms=float(arms))


def frame_of(e): return rot('z', e['face']) @ rot('x', e['lean'])
def mouth(e): return e['p'] + [0, 0, e['size'] * .95 * e['st']] + frame_of(e) @ np.array([0, .80, -.12]) * e['size']


def quat(ax, a): ax = ax / np.maximum(np.linalg.norm(ax, axis=-1, keepdims=True), 1e-9); return np.concatenate([ax * np.sin(a / 2)[..., None], np.cos(a / 2)[..., None]], -1)


def blocks(t, e):
    """instances: centre 3, half sizes 3, turn (quaternion) 4, colour 3, broken 1; and the height and colour of the floor as pictures (for soft shade)"""
    b = broken(t); m = mouth(e); out = []; H = np.zeros((NY, NX), 'f4'); C = GOODCOL.astype('f4').copy(); trem = bump(BT[12], DROP - .1, DROP, DROP + .02, t) + bump(BURST - .5, BURST - .1, BURST, BURST + .1, t) * 0
    # good tiles: under the bad ones they lie low; freed, they pop up and settle
    since = np.where(~b, t - np.where(t >= T2, T2, np.where(T1 > -5, T1, -9)), 9.); pop = .10 * np.exp(-np.clip(since, 0, 9) / .10) * np.sin(np.clip(since, 0, 9) * 24) * (since < .8); g = ~b; n = int(g.sum()); H[g] = pop[g]; c = np.stack([X[g], Y[g], pop[g] - .06], 1); out.append(np.concatenate([c, np.tile([B * .5, B * .5, .06], (n, 1)), np.tile([0, 0, 0, 1.], (n, 1)), GOODCOL[g] * (1 + .5 * np.exp(-np.clip(since[g], 0, 9) / .12))[:, None], np.zeros((n, 1))], 1))
    # bad ones at rest: jumpy, more so near him just before the drop; growing back they come up from below
    born = np.where((t >= TB), t - TB, np.where(t >= TR, t - TR, 9.)); up = 1 + .55 * np.exp(-born / .10) * np.cos(born * 24); up = np.where(born < .06, born / .06 * 1.4, up); far = np.hypot(X - e['p'][0], Y - e['p'][1]); L = LIFT * up * (1 + .10 * np.sin(t * 3 + R1 * 40)) + .05 * trem * np.sin(t * 60 + R2 * 60) ** 2 * np.exp(-far / 1.4) * 2
    roll = np.exp(-((t - ROLL) / .13) ** 2) * (t < DROP) * .95; L = L + roll * (.4 + .6 * R1); L[_l] = .15 + (.03 * np.abs(np.sin(t * 9)) if t < BURST else 0); n = int(b.sum()); half = (.05 + L) / 2; H[b] = L[b]; C[b] = BADCOL[b]
    w_ = np.where(_l, 1.25, .475) * B if t > DONE - .3 and t < BURST else np.full((NY, NX), B * .475); r3 = TILT[b] * 1.; out.append(np.concatenate([np.stack([X[b], Y[b], L[b] - half[b]], 1), np.stack([w_[b], w_[b], half[b]], 1), r3 / 2, np.ones((n, 1)), BADCOL[b], np.ones((n, 1))], 1))
    # in the air: into his mouth, or out of it
    for T0, sign in ((T1, 1), (T2, 1), (TB, -1)):
        s = (t >= T0) & (t < T0 + FLY) & (T0 > -5) if sign > 0 else (t < T0) & (t > np.maximum(T0 - .55, BURST + .02 * R3))
        if sign > 0 and T0 is T2: s &= (t < BURST) & (T2 != T1)
        if not s.any(): continue
        far = np.hypot(X[s] - m[0], Y[s] - m[1]); u = np.clip((t - T0[s]) / FLY, 0, 1) if sign > 0 else np.clip((T0[s] - t) / .55, 0, 1); k = u ** 1.7 if sign > 0 else u ** 1.0; P0 = np.stack([X[s], Y[s], LIFT[s] * .6], 1); a = np.sin(np.pi * k); sw = 6.28 * R3[s]; P = P0 + (m - P0) * k[:, None] + np.stack([.16 * np.cos(sw) * a, .16 * np.sin(sw) * a, a * (.25 + .5 * R1[s]) * (1. if sign > 0 else 1.7)], 1); z = B * .46 * (1 - .55 * k ** 3) * (1 + .6 * a * (sign < 0)); q = quat(np.stack([R1[s] - .5, R2[s] - .5, R3[s] - .5], 1), k * (5 + 6 * R2[s])); long = mix(np.minimum(LIFT[s] / 2 + .025, .10), z, np.minimum(1, k * 3)); out.append(np.concatenate([P, np.stack([z, z, long], 1), q, BADCOL[s], np.ones((int(s.sum()), 1))], 1))
    return np.concatenate(out).astype('f4'), H, C


# ---- his body -------------------------------------------------------------------------------------------------------
_a = np.linspace(1e-3, np.pi - 1e-3, 240)[:, None]; _b = np.linspace(0, 2 * np.pi, 380, endpoint=False)[None]; UN = np.stack([np.sin(_a) * np.sin(_b), np.sin(_a) * np.cos(_b), np.cos(_a) * np.ones_like(_b)], -1).reshape(-1, 3); UF = geo.grid(240, 380)
RED, DARK, WHITE, TONGUE, FOOT = [lin(np.array(c)) for c in ((.96, .11, .14), (.24, .02, .07), (.99, .97, .92), (.96, .36, .42), (.60, .03, .10))]


def body(e):
    """meshes with colours (linear), a gloss each. The mouth is always a round hole in his front, seen from the front or above; never a cut into his outline"""
    s, o, w = e['size'], e['open'], e['wide']; x, y, z = UN.T; mw, mh = .30 + .30 * w - .06 * (1 - o) * w, .050 + .42 * o * (.75 + .25 * w); zc = -.10 - .12 * o; zz = z - zc - e['curve'] * (x ** 2 - .05) * (1 - .6 * o); d = np.sqrt((x / mw) ** 2 + (zz / mh) ** 2); d = np.where(y > 0, d, 9.); ins = np.clip(1 - d, 0, 1); hole = sm(0, .30, ins)
    V = UN * [1.0, .97, .93]; V[:, 1] -= hole * (.03 + .87 * o) * np.sqrt(np.clip(1 - np.minimum(d, 1) ** 2 * .6, 0, 1)); V *= 1 + .035 * np.exp(-((d - 1.10) / .10) ** 2)[:, None] * (.4 + .6 * o); V *= (1 + e['puff'] * .20 * np.exp(-((np.abs(x) - .62) / .28) ** 2 - ((z + .05) / .35) ** 2) * (y > -.2))[:, None]; V[:, 2] -= .06 * e['puff'] * (z < 0) * -z; deep = sm(.02, .16, ins)[:, None]; blush = np.exp(-((np.abs(x) - .66) / .13) ** 2 - ((z - .10) / .085) ** 2) * (y > 0); col = RED * (1 - deep) + DARK * (1 - .55 * sm(.2, .8, ins)[:, None]) * deep; col = col * (1 - .55 * blush[:, None]) + lin(np.array([1., .45, .40])) * .55 * blush[:, None]
    ms = [(V, UF, col, .30, None)]
    def ball(c, r, col, gloss=.2, eye=None): b = geo.ball(c, r, 40); ms.append((b.V, b.F, np.broadcast_to(col, (len(b.V), 3)), gloss, eye if eye is None else (b.loc, eye)))
    lip = lambda q: zc + e['curve'] * (q * q - .05) * (1 - .6 * o) + mh * np.sqrt(max(0, 1 - (q / mw) ** 2)); front = lambda q, zq: .955 * np.sqrt(max(.05, 1 - q * q - zq * zq))
    if o > .10:
        k = float(sm(.10, .4, o))
        for sx in (-1, 1): q = sx * .125; ball((q, front(q, lip(q)) - .05, lip(q) - .06 * k), (.10, .055, .13 * k), WHITE, .15)          # two teeth
        ball((0, .52 - .12 * o, zc - mh * .72), (mw * .62, .36, .10 + .06 * o), TONGUE, .3)
    for sx in (-1, 1):
        ball((sx * .33, .44, .66), (.27, .25, .30), WHITE, .08, (sx, e['gaze'], e['lids'])); ball((sx * .42, .16, -.93 / max(e['st'], .7) * .98), (.27, .37, .15), FOOT, .25)
        ar = e['arms']; ball((sx * (.98 + .10 * ar), .30, -.22 + .75 * ar), (.19, .17, .17), FOOT * 1.5 + RED * .2, .3)
    R = frame_of(e); Q = np.array([1 / np.sqrt(e['st']), 1 / np.sqrt(e['st']), e['st']]); out = []; up = rot('x', -e['lean'])
    for i, (V, F, c, g, eye) in enumerate(ms):
        foot = eye is None and i > 0 and V[:, 2].max() < -.70; V = V @ (rot('z', e['face']) if foot else R).T * Q * s + e['p'] + [0, 0, s * .95 * e['st']]; out.append((V, F, geo.normals(V, F), c, g, eye))
    return out


# ---- the camera -----------------------------------------------------------------------------------------------------
_P = [(t, eater(t)['p'][:2]) for t in np.arange(0, DUR, 1 / 15)]; _T = np.array([a for a, _ in _P]); _C = np.array([b for _, b in _P])
def follow(t, w=.45): k = np.exp(-((_T - t) / w) ** 2); return (k[:, None] * _C).sum(0) / k.sum()
def camera(t):
    """eye, what it looks at, the angle (upright)"""
    p = follow(t, .30) if t < DROP - .4 else follow(t, .42); wide = np.array([-.05, -3.0, 8.75, -.05, -.10, 0, 44.]); top = np.array([0, -1.15, 9.50, 0, -.02, 0, 45.2]); near = lambda x, y, d, h, at=.55, f=56.: np.array([p[0] + x, p[1] + y * d, h, p[0], p[1] + at, .25, f])
    k = keys(t, (0, wide), (BT[2], mix(wide, near(-.1, -1., 2.6, 3.6), .45)), (BT[4] + .2, near(-.30, -1., 2.15, 1.75, .35)), (BT[8], near(-.22, -1., 1.95, 1.45, .30)), (BT[10] + .3, near(.25, -1., 2.35, 2.15, .75, 60.)), (BT[12], near(.20, -1., 2.25, 1.75, .55, 58.)), (DROP - .05, near(.05, -1., 2.05, 1.25, .62, 58.)), (DROP + .42, wide + [0, -.1, .3, 0, .05, 0, 0]), (BT[22] + .2, wide + [.25, .1, 0, .1, .15, 0, 0]), (BT[24], np.array([p[0] * .8 + .1, p[1] - 3.1, 2.7, p[0] * .85, p[1] + .85, .35, 60.])), (BT[29], np.array([p[0] * .8 - .2, p[1] - 3.3, 3.1, p[0] * .85, p[1] + .80, .35, 60.])), (BT[32] + .2, top), (DONE + .35, top), (DONE + 1.0, np.array([.22, -3.30, 3.70, .42, .72, .30, 48.])), (BURST - .5, np.array([.24, -3.15, 3.45, .46, .74, .36, 48.])), (BURST + .02, np.array([.26, -3.2, 3.6, .46, .74, .45, 49.])), (DUR - .22, wide), (DUR, wide))
    last = [h for h in HITS if h <= t]; hit = np.exp(-(t - last[-1]) / .07) if last and t < DONE + .3 else 0.; k[2] -= .055 * hit; k[6] += .35 * np.sin(np.pi * np.clip((t - BURST) / .5, 0, 1)) * 6
    return k[:3], k[3:6], float(k[6])


def scene(t):
    e = eater(t); I, H, C = blocks(t, e); eye, at, fov = camera(t); f = unit(at - eye); r = unit(np.cross(f, [0, 0, 1.])); u = np.cross(r, f); done = 1 - broken(t)[INP].mean(); return dict(eye=eye, cam=(r, u, f), fov=fov, done=float(done), at=at, blob=(*e['p'][:2], e['size'], e['p'][2])), I, H, C, body(e)
