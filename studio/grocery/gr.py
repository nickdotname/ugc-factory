"""Geeked at the grocery store (@psychedelic.station): he scans his own hand, he gets bought, the fridge has a band.
   gr.py FRAMES|a-b OUTDIR [WIDTH SPP]"""
import json, os, sys
import numpy as np, cv2
from kit import *
import stage
HERE = os.path.dirname(os.path.abspath(__file__)); T = json.load(open(os.path.join(HERE, 'times.json'))); FPS = 24; at, HK, END, B = T['at'], T['hk'], T['end'], np.array(T['beats'])
def w(k, s, j=0): return [a for kk, q, a, b in T['W'] if kk == k and s in q.lower()][j]
def jaw(t, k): i = int(t * FPS); return T['jaw'][min(i, len(T['jaw']) - 1)] if at[k][0] - .05 <= t <= at[k][1] + .1 else 0.
def sung(t): return T['jaw'][min(int(t * FPS), len(T['jaw']) - 1)]
def kick(t): d = t - B[B <= t][-1] if (B <= t).any() else 1.; return float(np.exp(-d / .16))
def nb(t): return int((B <= t).sum())
def key(t, ks):
    if t <= ks[0][0]: return np.asarray(ks[0][1], float)
    for (a, x), (b, y) in zip(ks, ks[1:]):
        if t < b: return mix(np.asarray(x, float), np.asarray(y, float), sm(a, b, t))
    return np.asarray(ks[-1][1], float)
C = {k: rgb(v) for k, v in dict(skin='#e0a07a', skin2='#c98458', pink='#f2a5a0', shirt='#ffb21f', bean='#ff5a36', hair='#2a1c30', jean='#38549c', shoe='#f0ece4', wall='#5a3fa8', wall2='#3c2a80', floor='#2fb3ad', floor2='#1f8f90', cy='#58f0ff', mag='#ff4fa3', org='#ff8a2a', dk='#241a4a', met='#a9a2d6', wh='#f6f2ff', grn='#3ccf6e', red='#e8303c', bag='#c98d54').items()}
def txt(s, W_, H_, fg, bg, sc, th, E=.5, px=110):
    a, b = int(W_ * px), int(H_ * px); im = np.zeros((b, a), 'u1'); L = s.split('\n')
    for i, l in enumerate(L): (x, y), _ = cv2.getTextSize(l, cv2.FONT_HERSHEY_DUPLEX, sc, th); cv2.putText(im, l, ((a - x) // 2, int((i + .5) * b / len(L) + y / 2)), cv2.FONT_HERSHEY_DUPLEX, sc, 255, th, cv2.LINE_AA)
    X, Z = np.meshgrid(np.linspace(-W_ / 2, W_ / 2, a), np.linspace(H_ / 2, -H_ / 2, b)); k = im.reshape(-1, 1) / 255.; return Mesh(np.stack([X, 0 * X, Z], -1).reshape(-1, 3), grid_faces(b, a), mix(np.asarray(bg, float), np.asarray(fg, float), k), E=E * (.25 + .75 * k[:, 0]))
def ik(a, c, l1, l2, pole):
    d = c - a; L = max(np.linalg.norm(d), 1e-6); m = min(L, (l1 + l2) * .995); d = d / L; c = a + d * m; x = (l1 * l1 - l2 * l2 + m * m) / (2 * m); h = np.sqrt(max(l1 * l1 - x * x, 1e-6)); p = np.asarray(pole, float); p = unit(p - d * (p @ d)); return a + d * x + p * h, c
# ---- eyes: the whole joke is in the eyes ------------------------------------------------------------------------------------
def _veins():
    n = 46; b = ball((0, 0, 0), 1, rgb('#ffe2dc'), n); r = np.random.default_rng(3); k = np.zeros(len(b.V))
    for i in range(13):
        a = 2 * np.pi * i / 13 + r.uniform(-.2, .2); q = np.linspace(1.25, .42, 26); g = a + np.cumsum(r.normal(0, .075, 26)); P = np.stack([np.sin(q) * np.cos(g), -np.cos(q), np.sin(q) * np.sin(g)], 1); d = np.linalg.norm(b.V[:, None] - P[None], axis=2).min(1); k = np.maximum(k, d < .050)
    e = np.clip((np.arccos(np.clip(-b.V[:, 1], -1, 1)) - .55) / .75, 0, 1); b.C = mix(mix(b.C, rgb('#ff7a78'), (.75 * e)[:, None]), rgb('#d01828'), k[:, None] * .95); return b
EYE = _veins()
def eye(c, r, lid, low, gaze, skin, red=True, pup=.36):
    o = [(EYE if red else Mesh(EYE.V, EYE.F, C['wh'])).at(None, c, r)]; g = np.array([gaze[0] * .55, -1., gaze[1] * .55]); g = g / np.linalg.norm(g); o.append(ball(c + g * r * .80, (r * pup, r * .30, r * pup), rgb('#120a1c'), 14)); o.append(ball(c + g * r * 1.06 + [-.10 * r, 0, .13 * r], r * .085, (1, 1, 1), 6, 1, 1.)); q = ball((0, 0, 0), 1.10, skin * .86, 16)
    for up, k in ((1, lid), (-1, low)):      # lids cover this much of the eye
        V = q.V; keep = (V[:, 2] * up) > 1.10 * (1 - 2 * k); F = q.F[keep[q.F].all(1)]; len(F) and o.append(Mesh(V * r + c, F, q.C)); z = up * (1 - 2 * k); s = np.sqrt(max(0, 1.21 - z * z)) * r; a = np.linspace(np.pi, 2 * np.pi, 13); s > .2 * r and o.append(tube(np.stack([c[0] + s * np.cos(a), c[1] + s * np.sin(a), c[2] + z * r + 0 * a], 1), .085 * r, rgb('#c8485a') if red else skin * .7, 5))
    return o
def head(kind='you', jw=0., lid=.50, low=.14, gaze=(0, 0), brow=0., tilt=0., smile=0.):
    sk = C['skin'] if kind == 'you' else rgb('#d99a86'); b = ball((0, 0, 0), 1, sk, 13); V = b.V * [.165, .170, .205]; lo = V[:, 2] < -.03; V[lo] *= [.90, .95, 1.]; V[:, 2] -= .035 * jw * (V[:, 2] < -.07); b.C = sk * (1 + .06 * noise(V, 9.))[:, None]; o = [Mesh(V, b.F, b.C)]
    for x in (-1, 1): o.append(ball((x * .168, .012, -.005), (.022, .034, .046), sk * .92, 7)); o += eye(np.array([x * .068, -.128, .030]), .058 if kind == 'you' else .036, lid + .05 * (x > 0) * (kind == 'you'), low, gaze, sk, kind == 'you'); z = .098 + .014 * brow; o.append(tube([(x * .118, -.138, z - .012 + .02 * tilt), (x * .070, -.166, z + .006), (x * .026, -.170, z - .004 - .02 * tilt)], .0105, C['hair'] if kind == 'you' else rgb('#d8d4dc'), 5)); kind == 'you' and o.append(ball((x * .070, -.150, -.040), (.040, .014, .013), rgb('#9a5a78'), 7))
    o.append(ball((0, -.186, -.030), (.026, .034, .034), sk * .90, 7)); m = .004 + .050 * jw; L = np.linspace(-1, 1, 9); W_ = .052 - .012 * jw; zz = -.108 + smile * .022 * L ** 2; X = np.stack([np.r_[L * W_, L * W_], np.zeros(18), np.r_[zz, zz - m * np.sqrt(np.clip(1 - L ** 2, 0, 1))]], 1); X[:, 1] = -.163 * np.sqrt(np.clip(1 - (X[:, 0] / .16) ** 2 - (X[:, 2] / .215) ** 2, .05, 1)) - .012; o.append(Mesh(X, grid_faces(2, 9), rgb('#3a0a18'))); jw < .3 and o.append(tube(np.stack([L * W_, X[:9, 1] - .002, zz], 1), .0055, rgb('#7a3038'), 5))
    if kind == 'you': o.append(tube([(0, .012, z) for z in (.10, .16, .21, .245, .262)], np.array([.170, .163, .128, .075, .02]), C['bean'], 13)); o.append(tube([(0, .010, z) for z in (.082, .088, .138, .144)], np.array([.170, .180, .178, .166]), C['bean'] * .78, 13)); o.append(ball((0, .02, .285), .036, C['bean'] * .78, 7)); [o.append(ball((x * .162, -.010, .045), (.024, .05, .045), C['hair'], 6)) for x in (-1, 1)]
    else: o.append(tube([(-.075, -.176, -.095), (-.036, -.196, -.072), (0, -.200, -.068), (.036, -.196, -.072), (.075, -.176, -.095)], np.array([.012, .024, .026, .024, .012]), rgb('#e6e2ea'), 6)); o.append(tube([(0, .012, z) for z in (.095, .15, .195, .222, .232)], np.array([.170, .164, .130, .075, .02]), rgb('#2f6fb0'), 12)); o.append(box((0, -.205, .104), (.095, .070, .010), rgb('#2f6fb0') * .8))
    return join(o)
def hand(p, d, up, s=1., sk=None, curl=0.):
    sk = C['skin'] if sk is None else sk; d = unit(np.asarray(d, float)); u = np.asarray(up, float); u = unit(u - d * (u @ d)); x = np.cross(d, u); o = [Mesh.at(box((0, 0, 0), (.036, .040, .014), sk), np.stack([x, d, u], 1), p + d * .04)]
    for i in range(4): a = p + d * .078 + x * (.027 - .018 * i); b = a + d * .040; e = b + d * .034 * (1 - curl) - u * .034 * curl; o.append(tube([a, b, e], [.0095, .009, .007], sk, 5))
    a = p + d * .025 - s * x * .034; o.append(tube([a, a - s * x * .026 + d * .022, a - s * x * .030 + d * .052], [.011, .010, .008], sk, 5)); return o
def person(kind='you', at_=(0, 0, 0), yaw=0., rh=(.27, -.05, .80), lh=(-.27, -.05, .80), rd=(0, -.2, -1), ld=(0, -.2, -1), ru=(0, -1, 0), lu=(0, -1, 0), rf=(.10, 0, 0), lf=(-.10, 0, 0), hip=.86, lean=0., hr=None, scale=1., curl=(0, 0), legs=True, **h):
    sk = C['skin'] if kind == 'you' else rgb('#d99a86'); sh = C['shirt'] if kind == 'you' else rgb('#3aa05a'); R = rot('x', lean); P = lambda v: np.array([0, 0, hip]) + R @ (np.asarray(v, float)); o = [Mesh.at(tube([(0, 0, -.04), (0, 0, .10), (0, 0, .34), (0, 0, .47), (0, 0, .515)], np.array([[.150, .105], [.150, .105], [.185, .120], [.150, .100], [.062, .060]]), sh, 9), R, (0, 0, hip)), tube([P((0, 0, .50)), P((0, -.01, .60))], .052, sk, 7)]
    for s, q, d, u, c in ((1, rh, rd, ru, curl[0]), (-1, lh, ld, lu, curl[1])):
        a = P((s * .185, 0, .435)); e, wr = ik(a, np.asarray(q, float), .29, .27, (s * .8, .5, -.6)); o.append(tube([P((s * .13, 0, .45)), a, mix(a, e, .75)], [.070, .072, .064], sh, 7)); o.append(tube([mix(a, e, .6), e, wr], [.044, .040, .032], sk, 6)); o += hand(wr, d, u, s, sk, c)
    if legs:
        for s, f in ((1, rf), (-1, lf)): a = P((s * .085, 0, 0)); an = np.asarray(f, float) + [0, 0, .07]; kn, an = ik(a, an, .42, .40, (0, -1, .15)); o.append(tube([a, kn, an], [.088, .066, .052], C['jean'] if kind == 'you' else rgb('#6a5a4a'), 7)); o.append(box(an + [0, -.055, -.035], (.045, .105, .035), C['shoe'] if kind == 'you' else rgb('#3a2a2a')))
    o.append(head(kind, **h).at(R if hr is None else R @ hr, P((0, -.02, .775)), 1.10)); return join(o).at(rot('z', yaw), at_, scale)
def banana(p, R): a = np.linspace(-1, 1, 8); return tube(np.stack([.10 * a, 0 * a, .045 * a ** 2], 1), np.array([.006, .018, .024, .026, .026, .024, .016, .007]), rgb('#ffd92e'), 6).at(R, p)
def milk(t, jw=0., lid=.35, brow=0., sq=1.):
    o = [box((0, 0, .17), (.095, .095, .17), C['wh']), box((0, -.0965, .10), (.094, .002, .06), rgb('#3aa0f0')), Mesh(np.array([[-.095, -.095, .34], [.095, -.095, .34], [.095, .095, .34], [-.095, .095, .34], [-.095, 0, .43], [.095, 0, .43]], float), np.array([[0, 1, 5], [0, 5, 4], [2, 3, 4], [2, 4, 5], [1, 2, 5], [3, 0, 4]]), rgb('#3aa0f0')), box((0, 0, .445), (.095, .010, .022), C['wh']), txt('MILK', .15, .055, C['wh'], rgb('#3aa0f0'), .42, 1, .1, 260).at(None, (0, -.100, .055))]
    for x in (-1, 1): o += eye(np.array([x * .040, -.092, .245]), .031, lid, .10, (0, 0), rgb('#cfd8f0'), True); o.append(tube([(x * .066, -.115, .292 + .014 * brow), (x * .020, -.115, .286 + .02 * brow)], .006, C['hair'], 5))
    m = .006 + .042 * jw; a = np.linspace(0, 2 * np.pi, 12, endpoint=False); X = np.r_[np.stack([.034 * np.cos(a), 0 * a - .1005, .175 + m * np.sin(a)], 1), [[0, -.1005, .175]]]; o.append(Mesh(X, np.array([[i, (i + 1) % 12, 12] for i in range(12)]), rgb('#3a0a28'))); [o.append(tube([(x * .095, 0, .17), (x * .150, -.03, .14 + .05 * np.sin(5 * t + x)), (x * .165, -.09, .20 + .05 * np.sin(5 * t + x))], .011, C['wh'] * .9, 5)) for x in (-1, 1)]; m = join(o); m.V[:, 2] *= sq; return m
def egg(jw=0., lid=.3, col='#fbe6cf', glad=0.):
    b = ball((0, 0, .075), (.052, .052, .070), rgb(col), 11); o = [b]; [o.extend(eye(np.array([x * .019, -.044, .090]), .0145, lid, .05, (0, 0), rgb(col), False, .5)) for x in (-1, 1)]; L = np.linspace(-1, 1, 7); o.append(tube(np.stack([.016 * L, -.054 + .004 * L ** 2, .062 + .008 * glad * L ** 2 - .004], 1), .0028 + .006 * jw, rgb('#5a1a28'), 5)); [o.append(tube([(x * .022, 0, .012), (x * .024, -.004, -.004)], .006, rgb('#5a3a28'), 4)) for x in (-1, 1)]; return join(o)
def band(t, on=1.):
    """Five eggs: drums, bass, guitar, keys, and one who only does the tambourine."""
    k = kick(t) * on; b = nb(t); s = np.sin(np.pi * b); o = []; hop = lambda i: (.028 * abs(np.sin(np.pi * (t - T['ms']) / .667 + i))) * on; stick = lambda p, q, c, r=.0045: tube([p, q], r, rgb(c), 5)
    x, y = -.02, .13; o.append(egg(0, .3, '#fff4e6', 1).at(rot('y', .10 * np.sin(9.4 * t) * on), (x, y, .075 + hop(0)), 1.12)); o.append(tube([(x, y - .125, .055), (x, y - .065, .055)], .050, C['red'], 12)); o.append(tube([(x, y - .127, .055), (x, y - .1255, .055)], .044, C['wh'], 12, E=.1 + .5 * k)); [o.append(tube([(x + q * .085, y - .05, .085), (x + q * .085, y - .05, .115)], .032, c, 9)) for q, c in ((-1, C['cy']), (1, C['mag']))]
    for q in (-1, 1): z = .150 + .012 * k * (q == (1 if b % 2 else -1)); o.append(tube([(x + q * .150, y - .02, z), (x + q * .150, y - .02, z + .005)], .046, rgb('#ffd23a'), 10)); o.append(stick((x + q * .150, y - .02, 0), (x + q * .150, y - .02, z), '#a9a2d6', .003)); h = max(0, np.sin(2 * np.pi * (t - T['ms']) / .667 + (q > 0) * np.pi)) * on; o.append(stick((x + q * .055, y - .03, .155), (x + q * .100, y - .075, .125 + .085 * h), '#e8c890'))
    for i, (x, c, body) in enumerate(((-.265, '#f6cfa8', C['cy']), (.235, '#ffe0ea', C['org']))):
        o.append(egg(0, (.62, .2)[i], c, 1).at(rot('y', .16 * np.sin(4.7 * t + 2 * i) * on), (x, -.01, .010 + hop(i + 1)), 1.10)); z = .062 + hop(i + 1); g = .008 * np.sin(18 * t) * on; o += [ball((x - .012, -.068, z), (.038, .012, .030), body, 8), ball((x + .024, -.068, z + .008), (.028, .012, .024), body, 8), stick((x + .03, -.070, z + .01), (x + .125 + .02 * (i == 0), -.070, z + .065), '#5a3a28', .006), ball((x + .13 + .02 * (i == 0), -.070, z + .068), .011, body, 6), ball((x + .004, -.086, z + .004 + g), .009, rgb(c), 6)]
    x = .060; 
    o.append(egg(0, .45, '#f0d8b8').at(rot('z', -.3) @ rot('y', .1 * s), (.40, .10, .070 + hop(3)), 1.08)); o.append(box((.385, .025, .085), (.085, .030, .010), C['dk'])); [o.append(box((.385 + .021 * j, .015, .097 - .004 * ((b + j) % 3 == 0)), (.009, .020, .004), C['wh'], E=.15)) for j in range(-3, 4)]; [o.append(stick((.385 + q * .07, .03, 0), (.385 + q * .07, .03, .08), '#a9a2d6', .004)) for q in (-1, 1)]
    a = .5 * np.sin(18.8 * t) * on; o.append(egg(.7 * k, .2, '#e8c49a', 1).at(rot('y', .2 * np.sin(4.7 * t) * on), (-.42, .08, .010 + hop(4)), 1.05)); o.append(tube([(-.36 + .030 * np.cos(q), .03, .165 + .03 * k + .030 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 11)], .007, rgb('#ffd23a'), 5)); return join(o)
# ---- places --------------------------------------------------------------------------------------------------------------
def _shop():
    r = np.random.default_rng(6); o = [box((0, 1.5, -.02), (6, 5, .02), C['floor'], sub=10)]; [o.append(box((x, 1.5, .002), (.012, 5, .003), C['floor2'])) for x in np.arange(-5, 5.1, .8)]; [o.append(box((0, y, .002), (6, .012, .003), C['floor2'])) for y in np.arange(-3, 6, .8)]; o.append(box((0, 5.2, 2), (7, .05, 2.2), C['wall'], sub=4)); pal = [C[k] for k in ('mag', 'org', 'cy', 'grn', 'shirt', 'red')] + [C['wh']]
    for ax in (-3.1, -1.25, .75, 2.7):
        for z in (.35, .85, 1.35, 1.85): o.append(box((ax, 3.3, z - .20), (.82, .22, .02), C['met'] * .7)); x = ax - .74; [None for _ in ()]; 
        o.append(box((ax, 3.52, 1.05), (.84, .03, 1.05), C['wall2'])); 
        for z in (.35, .85, 1.35, 1.85):
            x = ax - .72
            while x < ax + .66: q = r.uniform(.05, .10); h = r.uniform(.10, .19); c = pal[r.integers(len(pal))]; o.append(box((x + q, 3.22, z - .18 + h), (q * .9, .10, h), c * r.uniform(.75, 1.05))) if r.random() < .7 else o.append(tube([(x + q, 3.22, z - .18), (x + q, 3.22, z - .18 + 1.7 * h)], q * .85, c * r.uniform(.75, 1.05), 7)); x += 2 * q + .015
    for x in (-2.2, 0, 2.2): o.append(box((x, 2.2, 3.05), (.75, .05, .03), C['wh'], E=3.)); o.append(box((x, .2, 3.05), (.75, .05, .03), C['wh'], E=3.))
    o.append(txt('SELF CHECKOUT', 2.0, .34, C['dk'], C['org'], .9, 2, .7).at(None, (.15, 3.0, 2.50))); o.append(box((.15, 3.03, 2.5), (1.03, .02, .20), C['dk'])); o.append(txt('AISLE 6\nSTILL', .62, .44, C['wh'], C['mag'], .55, 1, .6).at(None, (-1.45, 2.9, 2.55))); return join(o)
SHOP = _shop()
def till(t, face='idle', beep=0.):
    """The machine, its glass at the front, its screen on the left, the place for the bag on the right."""
    o = [box((0, .10, .42), (.42, .30, .42), C['wall2']), box((0, .06, .855), (.44, .34, .02), C['met']), box((-.05, -.02, .880), (.17, .15, .006), rgb('#1a1030')), box((-.05, -.02, .888), (.12, .004, .002), rgb('#ff2030'), E=2 + 8 * beep), box((-.05, -.02, .888), (.004, .10, .002), rgb('#ff2030'), E=2 + 8 * beep), box((.86, .10, .30), (.36, .30, .30), C['wall2']), box((.86, .08, .615), (.38, .34, .015), C['met']), tube([(-.34, .30, .87), (-.34, .30, 1.30)], .025, C['met'], 6), tube([(.38, .34, .85), (.38, .34, 1.95)], .02, C['met'], 6), ball((.38, .34, 2.0), .055, C['red'] if beep > .3 else C['grn'], 8, 1, 2.)]; o.append(box((-.34, .28, 1.42), (.25, .03, .19), C['dk'])); return o
def screen(kind, W_=.46, H_=.34):
    S = dict(idle=('WELCOME\nBACK\nAGAIN', C['wh'], rgb('#2a4ad0'), .62, 1), one=('BANANA\n$0.29', C['wh'], rgb('#1f8a4a'), .62, 1), two=('BANANA\nBANANA\n$0.58', C['wh'], rgb('#1f8a4a'), .55, 1), hand=('HAND\n$4.99', C['wh'], rgb('#d02a5a'), .85, 2), bag=('PLACE\nTHE ITEM\nIN THE BAG', C['dk'], C['org'], .50, 1))[kind]; return txt(S[0], W_, H_, S[1], S[2], S[3] * W_ / .46, S[4], .9, 200)
def bag(p, k=1., open_=1.):
    a = (.20 * k, .13 * k, .36 * k); o = []
    for x, y, hx, hy in ((0, -a[1], a[0], .004), (0, a[1], a[0], .004), (-a[0], 0, .004, a[1]), (a[0], 0, .004, a[1])): b = box((x, y, a[2] / 2), (hx, hy, a[2] / 2), C['bag'], sub=4); b.V += (.010 * noise(b.V + 3, 9.))[:, None] * [1, 1, 0]; o.append(b)
    o.append(box((0, -a[1] - .006, a[2] * .45), (.085 * k, .002, .05 * k), C['grn'])); o.append(txt('PLANET', .16 * k, .05 * k, C['wh'], C['grn'], .36, 1, .1, 300 / k).at(None, (0, -a[1] - .010, a[2] * .45))); return join(o).at(None, p)
def fridge_in(party, t):
    """Seen from the door: shelves, food, and him."""
    CW = rgb('#e8ecff') ; o = [box((0, .42, .75), (.66, .02, .95), CW, sub=5), box((-.66, .05, .75), (.02, .42, .95), CW, sub=5), box((.66, .05, .75), (.02, .42, .95), CW, sub=5), box((0, .05, 1.68), (.66, .42, .02), CW), box((0, .05, -.17), (.66, .42, .02), CW)]
    for z in (.0, .56, 1.12): o.append(box((0, .06, z - .012), (.64, .36, .010), rgb('#a8d8ff'), E=.05)); o.append(box((0, -.30, z - .010), (.64, .008, .016), C['wh']))
    pr = [('t', -.52, .10, .0, C['red'], .16), ('t', -.40, .16, .0, C['grn'], .22), ('b', -.18, .15, .0, C['org'], .10), ('t', .06, .18, .0, C['mag'], .20), ('b', .30, .12, .0, rgb('#ffe27a'), .08), ('t', .52, .12, .0, rgb('#7a3a20'), .24), ('t', -.50, .15, 1.12, C['cy'], .20), ('b', -.24, .15, 1.12, C['shirt'], .09), ('t', .02, .15, 1.12, C['grn'], .24), ('t', .20, .18, 1.12, C['red'], .18), ('b', .46, .15, 1.12, C['mag'], .12)]
    o += [box((0, -.36, -.55), (1.2, .02, .36), rgb('#1f8f88')), box((-.80, -.36, .75), (.12, .03, 1.1), rgb('#3ad0c0')), box((.80, -.36, .75), (.12, .03, 1.1), rgb('#3ad0c0'))]
    for ty, x, y, z, c, h in pr: h2 = h * (1 + .06 * party * kick(t)); o.append(tube([(x, y, z), (x, y, z + h2 * .75), (x, y, z + h2)], np.array([.055, .055, .025]), c, 8) if ty == 't' else box((x, y, z + h2), (.095, .10, h2), c))
    return join(o)
def small(t, who='you', x=.36, **k):
    """Folded up on the middle shelf, his knees by his ears."""
    s = .50; kw = dict(hip=.10, lean=.12, rf=(.16, -.30, 0), lf=(-.16, -.30, 0), rh=(.20, -.36, .42), lh=(-.20, -.36, .42), rd=(0, -.6, -.6), ld=(0, -.6, -.6), at_=(x, .10, .56), scale=s); kw.update(k); return person(who, **kw)
class Cam:
    def __init__(s, eye, at, fov, roll=0.): e, a = np.asarray(eye, float), np.asarray(at, float); f = unit(a - e); r = unit(np.cross(f, [0, 0, 1])); u = np.cross(r, f); c, q = np.cos(roll), np.sin(roll); s.eye, s.fov, s.R = e, fov, np.stack([r * c + u * q, u * c - r * q, f])
def rig(f=(0, 0, 1.4), key=95, fill=45, rim=70, warm=(1, .90, .80), back=(.65, .45, 1)):
    f = np.asarray(f, float); return [('key', 'AREA', tuple(f + [-1.3, -1.9, 1.3]), key, warm, 1.0, tuple(f)), ('fill', 'AREA', tuple(f + [1.8, -1.7, .2]), fill, (.55, .75, 1), 1.4, tuple(f)), ('rim', 'AREA', tuple(f + [.9, 1.6, 1.2]), rim, back, .9, tuple(f)), ('dj', 'POINT', (0, 0, 9), 0, (1, 1, 1), .1, None), ('dj2', 'POINT', (0, 0, 9), 0, (1, 1, 1), .1, None)]
DJ = [(1, .15, .55), (.15, .8, 1), (1, .75, .1), (.45, .25, 1), (.2, 1, .45)]
def party(t, k=1.):
    n = nb(t); c, d = DJ[n % 5], DJ[(n + 2) % 5]; b = .55 + .45 * kick(t); return [('key', 'AREA', (-.55, -1.0, 1.35), 13 * b * k, mix(np.ones(3), np.array(c), .72), .4, (0, .1, .7)), ('fill', 'AREA', (.60, -1.0, .9), 11 * k, mix(np.ones(3), np.array(d), .8), .5, (.1, .1, .7)), ('rim', 'AREA', (0, .30, 1.60), 2.2, d, .5, (0, .1, .6)), ('dj', 'POINT', (.45 * np.sin(1.6 * t), -.12, 1.02), 4.5 * b * k, d, .05, None), ('dj2', 'POINT', (-.45 * np.sin(1.6 * t), -.12, .48), 3.5 * k, c, .05, None)]
def cold(k=1.): return [('key', 'AREA', (0, -1.6, 1.5), 34 * k, (.92, .97, 1), .9, (0, .1, .7)), ('fill', 'AREA', (0, .1, 1.62), 13 * k, (.85, .95, 1), .7, (0, .1, 0)), ('rim', 'AREA', (0, .1, 1.05), 5 * k, (.8, .95, 1), .6, (0, .1, 0)), ('dj', 'POINT', (0, 0, 9), 0, (1, 1, 1), .1, None), ('dj2', 'POINT', (0, 0, 9), 0, (1, 1, 1), .1, None)]
YOU = np.array([-.02, .72, 0.])        # he stands behind the machine, facing us
# ---- the shots -----------------------------------------------------------------------------------------------------------
def close(t, u, **k):
    k = {**dict(at_=YOU, hr=rot('z', .10 * np.sin(1.1 * t)) @ rot('y', .07 * np.sin(.9 * t))), **k}; d = k.pop('d', 1.05); fv = k.pop('fov', 40); return [person('you', **k), SHOP], ((.16, YOU[1] - d + .10 * u, 1.68), (0, YOU[1], 1.60), fv, .03 * np.sin(t)), rig((0, YOU[1] - .1, 1.65), 62, 30, 60)
def s_open(t, u): return close(t, u, jw=0, lid=.52, gaze=(.15 * np.sin(1.2 * t), -.1))
def s_scan(t, u):
    g = lambda a: sm(a - .75, a - .10, t) * (1 - sm(a + .12, a + .55, t)); b1, b2 = w('a', 'beep'), w('a', 'beep', 1); q = max(g(b1), g(b2)); bp = max(np.exp(-((t - b1) / .12) ** 2), np.exp(-((t - b2) / .12) ** 2)); p = mix(np.array([.34, -.42, 1.06]), np.array([.02, -.62, .99]), q); k = 'one' if b1 <= t < b2 else 'two' if t >= b2 else 'idle'
    return [person('you', at_=YOU, rh=p, rd=(-.4, -.7, -.3), ru=(0, 0, 1), curl=(.7, 0), lh=(-.30, -.45, .92), ld=(0, -1, 0), lu=(0, 0, 1), hr=rot('x', .32), lid=.45, gaze=(.1, -.7)), banana(YOU + p + [-.03, -.10, .02], rot('z', .4)), *till(t, beep=bp), screen(k).at(None, (-.34, .245, 1.42)), SHOP], ((.36 - .1 * u, -2.35, 1.62), (.02, .4, 1.22), 47), rig((0, .4, 1.3), 110, 55, 80)
def s_hand(t, u):
    p = np.array([.10, -.40, 1.36 + .01 * np.sin(2 * t)]); return [person('you', at_=YOU, rh=p, rd=(-.10, 0, 1), ru=(0, 1, .0), hr=rot('z', -.16) @ rot('y', .22 * np.sin(1.3 * t)), lid=.30, low=.08, gaze=(.45, -.05), brow=.7), SHOP], ((-.12, YOU[1] - 1.45 + .15 * u, 1.62), (.03, YOU[1], 1.56), 38, .04), rig((0, YOU[1] - .2, 1.6), 72, 34, 60)
def s_scanhand(t, u):
    b = w('b', 'beep'); q = sm(at['b'][0] + 4.2, b - .15, t); bp = np.exp(-((t - b) / .14) ** 2); p = mix(np.array([.30, -.35, 1.25]), np.array([-.03, -.66, 1.00]), q); return [person('you', at_=YOU, rh=p, rd=(-.1, -1, -.15), ru=(0, 0, 1), lh=(-.30, -.45, .92), ld=(0, -1, 0), lu=(0, 0, 1), hr=rot('x', .34), lid=.36, gaze=(0, -.8), brow=.4), *till(t, beep=bp), screen('two' if t < b else 'hand').at(None, (-.34, .245, 1.42)), SHOP], ((.24, -1.55 - .1 * u, 1.72), (-.05, .35, 1.12), 44), rig((0, .4, 1.3), 100, 50, 80)
def s_price(t, u): return [*till(t, beep=.2), screen('hand').at(None, (-.34, .245, 1.42)), SHOP], ((-.30, -1.05 + .15 * u, 1.46), (-.34, .25, 1.43), 42, -.05), rig((-.3, .2, 1.4), 40, 24, 30)
def s_low(t, u): return close(t, u, jw=0, lid=.30, low=.05, brow=1., tilt=-.9, gaze=(-.4, -.25), d=.95, hr=rot('z', -.12) @ rot('x', -.06))
def s_good(t, u): p = np.array([.17, -.32, 1.40]); return [person('you', at_=YOU, rh=p, rd=(.0, .0, 1), ru=(0, 1, 0), lh=(.02, -.30, 1.22), ld=(.9, -.2, .3), lu=(0, 0, 1), hr=rot('z', .12) @ rot('y', -.14), lid=.60, gaze=(.5, 0), smile=1., brow=.3), SHOP], ((-.05, YOU[1] - 1.25 + .1 * u, 1.55), (.05, YOU[1], 1.52), 42, -.04), rig((0, YOU[1] - .2, 1.6), 70, 34, 60)
def s_mach(t, u): return [person('you', at_=YOU, hr=rot('z', -.3) @ rot('x', .1), lid=.45, gaze=(-.5, -.3)), *till(t, beep=.5 + .5 * np.sin(12 * t)), screen('bag').at(None, (-.34, .245, 1.42)), SHOP], ((-.22, -1.65 + .3 * u, 1.45), (-.26, .3, 1.48), 40, .03), rig((-.2, .3, 1.4), 60, 34, 50)
def s_item(t, u): return close(t, u, lid=mix(.42, .12, sm(.15, .45, u)), low=mix(.12, .02, sm(.15, .45, u)), brow=1.2 * sm(.1, .4, u), gaze=(0, 0), d=1.15 - .42 * sm(0, 1, u), hr=rot('z', 0))
def _bagyou(p, t, k=1., **h): return [bag(p, k), person('you', at_=np.array(p) + [-.035 * k, .02 * k, -.10 * k], scale=.50 * k, legs=False, hip=.36, rh=(.24, -.24, .92), lh=(-.24, -.24, .92), rd=(0, -.7, -.5), ld=(0, -.7, -.5), curl=(.8, .8), **h), box(np.array(p) + [.135 * k, -.07 * k, .33 * k], (.055 * k, .050 * k, .035 * k), rgb('#b8b4a8')), *[egg(0, .42).at(None, np.array(p) + [(.105 + .055 * j) * k, -.07 * k, .335 * k], .72 * k) for j in range(2)]]
def s_bag(t, u): j = at['e'][0]; r = sm(j + .2, j + .75, t); pop = np.array([.86, .08, .63 - .38 * (1 - r)]); o = _bagyou((.86, .08, .63), t, 1., lid=.55, gaze=(.2 * np.sin(t), 0), hr=rot('y', .10 * np.sin(1.4 * t))); o[1].V[:, 2] -= .40 * (1 - r); return [*o, *till(t), screen('bag').at(None, (-.34, .245, 1.42)), SHOP], ((.74, -1.22 + .1 * u, 1.10), (.80, .1, .98), 42, .02), rig((.86, .0, 1.1), 62, 32, 50)
def s_stare(t, u): bl = np.exp(-((t - at['e'][0] - 4.7) / .07) ** 2); return [*_bagyou((.86, .08, .63), t, 1., lid=.50 + .4 * bl, gaze=(.75, -.15), hr=rot('z', .32)), SHOP], ((.93, -.70, 1.12), (.89, .1, 1.10), 34, 0), rig((.86, .0, 1.1), 44, 24, 40)
def s_carry(t, u):
    y = 1.4 * (t - at['f'][0]); b = 5.2 * t; bx = np.array([0, -.34, .84 + .02 * np.sin(2 * b)]); o = [m.at(None, (0, 0, 0)) for m in _bagyou(bx, t, 1., lid=.55, gaze=(0, 0), hr=rot('y', .14 * np.sin(b)))]; g = person('guy', rh=(.21, -.36, .94), lh=(-.21, -.36, .94), rd=(-.6, -.6, 0), ld=(.6, -.6, 0), rf=(.10, -.26 * np.sin(b), .10 * max(0, np.cos(b))), lf=(-.10, .26 * np.sin(b), .10 * max(0, -np.cos(b))), lid=.25, low=0, gaze=(.6, .3), hr=rot('z', -.35)); sh = SHOP.at(None, (.5, y - 1.0, 0)); return [g, *o, sh], ((.18, -2.05, 1.42), (0, 0, 1.24), 45, .02 * np.sin(b)), rig((0, -.2, 1.35), 105, 50, 80)
def s_coupon(t, u): R = rot('z', .10 * np.sin(5 * t)) @ rot('y', -.12); o = [txt('2 FOR 1\nGUY', .62, .40, C['dk'], C['shirt'], 1.05, 2, .4, 200).at(R, (0, -.60, 1.50)), box((0, 0, 0), (.335, .006, .225), C['red']).at(R, (0, -.585, 1.50)), *hand(np.array([.33, -.60, 1.18]), (-.35, 0, 1), (0, -1, 0), 1, rgb('#d99a86'), .5)]; return [*o, SHOP], ((0, -2.35 + .25 * u, 1.46), (0, 0, 1.44), 40, .06), rig((0, -.6, 1.5), 55, 30, 50)
def s_put(t, u):
    q = sm(.0, .45, u); x = mix(np.array([.36, -.55, .62]), np.array([.36, .10, .56]), q); ds = sm(T['shut'] - .42, T['shut'], t); dark = t >= w('g', 'light') + .05; o = [fridge_in(0, t), milk(t, 0, .4).at(None, (-.13, .05, .56)), egg().at(None, (-.36, .02, .56)), egg().at(None, (-.45, .10, .56)), small(t, at_=x, lid=.35, gaze=(-.2, .2), hr=rot('z', .1))]
    if q < 1: o += hand(x + [.20, -.12, .10], (-.6, .6, 0), (0, 0, 1), 1, rgb('#d99a86'), .5)
    o.append(join([box((0, 0, 0), (.70, .05, 1.0), rgb('#3ad0c0')), box((-.55, -.09, .1), (.02, .03, .3), C['wh'])]).at(rot('z', -1.75 * (1 - ds)), np.array([.70, -.62, .74]) + rot('z', -1.75 * (1 - ds)) @ np.array([-.70, 0, 0]))) if ds < .999 and ds > 0 else None
    k = (1 - .75 * ds) if not dark else .035; return o, ((.0, -2.15, .92), (.02, 0, .80), 42), cold(k)
def _scene(t, on, who=1, you=None, mk=None, guy=False):
    o = [fridge_in(on, t), band(t, on).at(None, (-.22 if guy else -.12, -.02, .56 if not guy else 1.12), .92)]
    if not guy: o.append(small(t, x=.46, **(you or {})))
    m = milk(t, **(mk or {})); return o, m
def s_party(t, u):
    e = sm(0, .2, u); k = kick(t); o = [fridge_in(1, t), band(t).at(None, (-.06, -.10, 0.0), 1.05), milk(t, 0, .35, 0, 1 - .06 * k).at(rot('z', .3), (-.16, .02, .56)), small(t, x=.24, lid=.28, low=.05, gaze=(-.3, -.5), brow=.8, hr=rot('z', -.15))]; return o, ((.0, -2.05 + .2 * u, .82), (.02, 0, .60), 42, .04 * np.sin(2 * t)), party(t, sm(T['ms'] - .02, T['ms'] + .04, t) * 1. + .02)
def s_milk(t, u): j = jaw(t, 'm'); return [fridge_in(1, t), milk(t, j, .46, .8).at(rot('z', .42) @ rot('y', .10), (-.10, -.02, .56)), small(t, x=.24, lid=.26, low=.04, gaze=(-.7, -.1), brow=.9, hr=rot('z', -.55))], ((.0, -1.05 + .06 * u, .86), (.05, 0, .80), 40, .05), party(t)
def s_band(t, u): return [fridge_in(1, t), band(t).at(None, (0, -.12, .56), 1.15)], ((-.30 + .6 * u, -1.62, .86), (-.02, 0, .66), 44, .06 * np.sin(3 * t)), party(t)
def s_drum(t, u): return [fridge_in(1, t), band(t).at(None, (0, -.12, .56), 1.15)], ((.10 - .1 * u, -.72, .74), (-.02, 0, .67), 36, -.07), party(t)
def s_high(t, u): j = jaw(t, 'o'); return [fridge_in(1, t), small(t, x=.05, jw=j, lid=.44, low=.12, gaze=(.02, .02), hr=rot('y', .10 * np.sin(4.7 * t))), egg(0, .3).at(None, (.36, -.10, .56 + .02 * kick(t)), 1.1)], ((.02, -.82 + .10 * u, .99), (.05, .0, .98), 36, .04), party(t)
def s_bro(t, u): j = jaw(t, 'n'); return [fridge_in(1, t), milk(t, j, .60, -.4).at(rot('z', .10) @ rot('y', -.08), (0, -.06, .56), 1.15), small(t, x=.42, lid=.4, gaze=(-.6, 0), hr=rot('z', -.4))], ((-.02, -.86 + .06 * u, .84), (.02, 0, .82), 38, -.04), party(t)
def s_look(t, u): return [person('you', at_=(0, .55, 0), lh=(-.40, -.40, 1.35), ld=(-.3, -.8, .3), hr=rot('x', .10), lid=.28, low=.05, gaze=(0, -.12), brow=.8), box((0, 2.4, 1.4), (3, .05, 2), rgb('#2a2060')), box((.8, 2.3, 1.75), (.35, .04, .45), rgb('#6a7ad8'), E=.5)], ((.0, -.62 + .12 * u, 1.42), (0, .5, 1.56), 48, 0), [('key', 'AREA', (0, -.55, 1.25), 26, (.88, .96, 1), .7, (0, .5, 1.5)), ('fill', 'POINT', (.5 * np.sin(3 * t), -.3, 1.0), 6 * (.5 + .5 * kick(t)), DJ[nb(t) % 5], .2, None), ('rim', 'AREA', (1, 1.8, 2), 20, (.4, .4, 1), .8, (0, .5, 1.5)), ('dj', 'POINT', (0, 0, 9), 0, (1, 1, 1), .1, None), ('dj2', 'POINT', (0, 0, 9), 0, (1, 1, 1), .1, None)]
def _kitchen(t, spin):
    o = [box((0, 1.0, -.02), (4, 4, .02), rgb('#c8c0e8')), box((0, 1.55, 2.5), (4, .05, 2.6), rgb('#4a3a9a'), sub=3), box((-1.55, 1.2, .45), (.75, .32, .45), C['org']), box((-1.55, 1.18, .92), (.78, .36, .025), C['wh']), box((-1.55, 1.35, 1.95), (.75, .16, .30), C['org']), tube([(-1.35, 1.1, .945), (-1.35, 1.1, 1.08)], .06, C['mag'], 8), box((1.75, 1.45, 1.55), (.45, .06, .45), rgb('#182058'), E=.1), ball((1.85, 1.36, 1.68), (.10, .02, .10), C['wh'], 9, 1, 1.5)]
    o += [box((x, y, .001), (.24, .24, .003), rgb('#a89ad8')) for x in np.arange(-2, 2.1, 1.) for y in np.arange(-1.5, 1.6, 1.)]; c = np.array([-.62, 1.47, 2.10]); o += [tube([c, c + [0, -.03, 0]], .20, C['wh'], 16, E=.2)]; a = -spin; o += [tube([c + [0, -.045, 0], c + [.14 * np.sin(-a), -.045, .14 * np.cos(a)]], .010, C['dk'], 4), tube([c + [0, -.045, 0], c + [.09 * np.sin(-a / 12 + 1), -.045, .09 * np.cos(a / 12 - 1)]], .012, C['red'], 4)]
    return o
def _box(): return [box((.55, 1.02, .92), (.42, .36, .92), rgb('#3ad0c0')), box((.55, .655, .92), (.36, .006, .86), rgb('#eaf6ff'), E=1.6), join([box((0, 0, .92), (.42, .04, .92), rgb('#3ad0c0')), box((.06, .05, 1.1), (.3, .03, .02), C['wh'])]).at(rot('z', 1.0), (1.16, .32, 0))]
def s_kitchen(t, u):
    q = (t - w('j', 'you\'ve')) if t > w('j', "you've") else 0; o = _kitchen(t, 2 + .3 * t + 14 * max(0, q)); return [*o, *_box(), person('you', at_=(.42, .02, 0), yaw=np.pi + .15, rh=(.30, -.42, 1.25), rd=(.3, -.8, .2), hr=rot('x', .1), lid=.4)], ((-1.35 + .15 * u, -3.05, 1.55), (.02, .5, 1.24), 48, 0), [('key', 'AREA', (.5, .45, 1.2), 30 * (.75 + .25 * kick(t)), (.85, .96, 1), .7, (.4, -.4, 1.2)), ('fill', 'AREA', (-1.5, -2.4, 2.6), 60, (.50, .45, 1), 1.6, (.2, .4, 1)), ('rim', 'AREA', (-1.2, .8, 2.7), 24, (1, .7, .5), .8, (.4, 0, 1.2)), ('dj', 'POINT', (.5, .5, .8), 7 * kick(t), DJ[nb(t) % 5], .2, None), ('dj2', 'POINT', (0, 0, 9), 0, (1, 1, 1), .1, None)]
def _in2(t, j=0., gz=(0, 0), hd=None): return [fridge_in(1, t), band(t).at(None, (-.04, -.06, 0), 1.10), small(t, 'guy', x=.02, jw=j, lid=.30, low=.04, gaze=gz, brow=-.2, tilt=-.6, hr=hd if hd is not None else rot('z', .1)), milk(t, .4 * kick(t), .4, .4, 1 - .06 * kick(t)).at(rot('z', -.3) @ rot('y', .1 * np.sin(4.7 * t)), (.42, .0, .56)), egg(0, .2).at(None, (-.40, -.04, .56 + .02 * kick(t)), 1.1)]
def s_in(t, u): return [*_in2(t, 0, (0, .1), rot('z', .25 * np.sin(1.1 * t))), join(hand(np.array([-.75, -1.05, 1.05]), (.4, .8, .1), (0, 0, 1), -1))], ((0, -2.35 + .55 * u, .95), (0, 0, .66), 42, 0), mixl(party(t, .8), cold(.35))
def mixl(a, b): return [(x[0] + '_', *x[1:]) for x in b if x[3] > 0] + a
def s_guy(t, u): return _in2(t, jaw(t, 'p'), (0, .12), rot('x', -.05)), ((.03, -.98 + .06 * u, .98), (.02, .0, .955), 37, 0), mixl(party(t, .7), cold(.35))
# the band: nothing but the song
def fin(t): return [fridge_in(1, t), band(t).at(None, (0, -.10, 0), 1.12), milk(t, sung(t), .38, .5 * kick(t), 1 - .07 * kick(t)).at(rot('y', .12 * np.sin(np.pi * nb(t) + 4.7 * t)) @ rot('z', .10 * np.sin(2 * t)), (-.05, -.12, .56 + .03 * abs(np.sin(4.7 * t))), 1.05), small(t, x=.40, lid=.5, smile=1., gaze=(-.3, 0), hr=rot('x', .22 * kick(t)) @ rot('z', -.2)), small(t, 'guy', x=-.42, lid=.35, low=0, smile=1., hr=rot('x', .22 * kick(t)) @ rot('z', .2))]
def f_wide(t, u): return fin(t), ((.25 * np.sin(1.3 * t), -2.55 + .3 * u, .86), (0, 0, .62), 44, .07 * np.sin(np.pi * nb(t))), party(t, 1.15)
def f_milk(t, u): return fin(t), ((-.10 + .1 * u, -.92, .82), (-.04, 0, .82), 38, .08 * np.sin(4.7 * t)), party(t, 1.05)
def f_eggs(t, u): return fin(t), ((-.28 + .56 * u, -1.50, .30), (-.02, 0, .13), 43, .06), party(t, 1.05)
def f_you(t, u): return fin(t), ((.34, -.92 + .1 * u, .98), (.36, 0, .93), 36, -.05), party(t, 1.05)
def f_out(t, u): # from the kitchen: him at the open door, nodding
    k = kick(t); m, c, l = s_kitchen(t, u); m[-1] = person('you', at_=(.42, .02, 0), yaw=np.pi + .15, rh=(.30, -.42, 1.25), rd=(.3, -.8, .2), hr=rot('x', .1 + .3 * k), hip=.86 - .04 * k); return m, ((-1.0, -2.3 + .3 * u, 1.45), (.2, .5, 1.15), 42, 0), l
_b = [x for x in B if x >= HK - .02]
_S = [(0, s_open), (w('a', 'self') - .05, s_scan), (at['b'][0] - .05, s_hand), (w('b', 'so') - .15, s_scanhand), (w('b', '$4') - .06, s_price), (at['c'][0] + .95, s_low), (w('c', 'this') - .08, s_good), (at['d'][0] - .05, s_mach), (w('d', 'and') - .05, s_item), (at['e'][0] - .05, s_bag), (w('e', 'with') - .05, s_stare), (at['f'][0] - .10, s_carry), (w('f', "he's") - .05, s_coupon), (at['g'][0] - .05, s_put), (T['ms'] - .04, s_party), (at['h'][0] + 1.05, s_milk), (at['q'][0] - .10, s_band), (w('q', "they're", 1) - .05, s_drum), (at['o'][0] - .10, s_high), (at['n'][0] - .20, s_bro), (at['j'][0] - .05, s_look), (w('j', 'in') - .05, s_kitchen), (at['k'][0] - .05, s_in), (at['p'][0] - .08, s_guy), (HK, f_wide), (_b[2], f_milk), (_b[4], f_eggs), (_b[6], f_you), (_b[7], f_milk), (_b[8], f_out), (_b[9], f_wide)]
q_ = lambda v: round(v * FPS) / FPS
SHOTS = [(q_(a), q_(b), f) for (a, f), b in zip(_S, [x[0] for x in _S[1:]] + [END])]
def shot(t): a, b, f = next((s for s in SHOTS if s[0] <= t + 1e-6 < s[1]), SHOTS[-1]); m, c, l = f(t, (t - a) / (b - a)); return join(m), Cam(*c), l
def main(a):
    fr, out = a[0], a[1]; W_ = int(a[2]) if len(a) > 2 else 720; spp = int(a[3]) if len(a) > 3 else 10; os.makedirs(out, exist_ok=True); F = list(range(*map(int, fr.split('-')))) if '-' in fr else [int(x) for x in fr.split(',')]; S = stage.Stage(W_, W_ * 16 // 9, spp); S.world((.55, .50, 1.), .22)
    for f in F:
        p = os.path.join(out, '%04d.jpg' % f)
        if os.path.exists(p): continue
        m, cam, li = shot(f / FPS); [S.light(*q) for q in li]; S.only({q[0] for q in li}); S.set(m.V, m.F, m.C, m.E); L = np.clip(S.shoot(cam, os.path.join(out, '_%d.png' % os.getpid())), 0, 1); cv2.imwrite(p, (L[..., ::-1] * 255 + .5).astype('u1'), [1, 96]); print('@@', f, len(m.V), flush=True)
if __name__ == '__main__': main(sys.argv[1:])
