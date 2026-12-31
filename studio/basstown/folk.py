"""The elevator line (@situationship.notes): the cable snaps, he does everything right, he still falls for somebody who replies "haha".
   el.py FRAMES|a-b OUTDIR [WIDTH SPP]     times come from times.json (fin.py) when it is there"""
import json, os, sys
import numpy as np, cv2
from kit import *
import stage
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 30
TM = dict(snap=1.0, l2=1.75, hit=2.35, l3=3.3, jump=4.25, boom=4.75, l4=5.35, end=12.6, jaw=[], wide=[])
GLASSES, STACHE, STRINGS = True, True, True
SNAP, HIT, JUMP, BOOM, L4, END = (TM[k] for k in ('snap', 'hit', 'jump', 'boom', 'l4', 'end'))
SKIN, HAIR, HOOD, JEAN, SHOE = rgb('#f0a883'), rgb('#3b2030'), rgb('#8f7bf0'), rgb('#2f4a8a'), rgb('#f6f2ea')
def key(t, ks):
    if t <= ks[0][0]: return np.asarray(ks[0][1], float)
    for (a, x), (b, y) in zip(ks, ks[1:]):
        if t < b: return mix(np.asarray(x, float), np.asarray(y, float), sm(a, b, t))
    return np.asarray(ks[-1][1], float)
def bounce(t, a, d=.18, w=22): return 0. if t < a else np.exp(-(t - a) / d) * np.sin(w * (t - a))
# ---- him ------------------------------------------------------------------------------------------------------------------
_r = np.random.default_rng(5)
def _head():
    n = 72; b = ball((0, 0, 0), 1, SKIN, n); N = b.V.copy(); V = N * [.36, .33, .335]; V[:, 2] += -.02 * (N[:, 2] < 0) * N[:, 2] ** 2; V[:, :2] *= (1 + .07 * np.exp(-((N[:, 2] + .35) / .3) ** 2))[:, None]
    ch = sum(np.exp(-(((N[:, 0] - x * .60) / .20) ** 2 + ((N[:, 2] + .25) / .15) ** 2)) for x in (-1, 1)) * (N[:, 1] < 0); b.C = mix(b.C, rgb('#f07a72'), (.60 * ch)[:, None]); o = [Mesh(V, b.F, b.C)]
    for x in (-1, 1): o += [ball((x * .362, .02, -.03), (.050, .065, .085), SKIN, 20), ball((x * .385, -.01, -.03), (.022, .040, .052), rgb('#d9826a'), 14)]
    for i in range(64):      # curls
        a = _r.uniform(0, 2 * np.pi); z = _r.uniform(.30, 1.); q = np.array([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z])
        if q[1] < -.45 and z < .74: continue
        s = _r.uniform(.080, .118); o.append(ball(q * [.365, .335, .335] * 1.02 + [0, .02, .03], (s, s, s * .95), HAIR * _r.uniform(.85, 1.5), 18))
    for i in range(16): a = np.pi * (i + .5) / 16; o.append(ball((.345 * np.cos(a), .10 + .25 * np.sin(a), .06 - .05 * (i % 2)), .095, HAIR * _r.uniform(.85, 1.4), 16))
    o.append(ball((0, -.355, -.045), (.058, .055, .050), rgb('#e58a6c'), 20))
    return join(o)
HEAD = _head()
def face(jaw=0., wide=0., smile=0., brow=0., sad=0., lid=1., gaze=(0, 0), specs=0.):
    o = []; S = lambda x, z: -.33 * (1 + .07 * np.exp(-((z / .335 + .35) / .3) ** 2)) * np.sqrt(np.clip(1 - (x / .372) ** 2 - ((z + .0) / .345) ** 2, .02, 1))
    for x in (-1, 1):
        c = np.array([x * .132, S(.132, .045) + .015, .045]); o.append(ball(c, (.078, .040, .096), rgb('#fffdf8'), 26, 1, .10)); g = c + [.030 * gaze[0], -.030, .034 * gaze[1]]; o.append(ball(g, (.043, .022, .054), rgb('#1c1226'), 20)); o.append(ball(g + [-.014, -.018, .020], (.014, .010, .017), (1, 1, 1), 10, 1, 1.2)); 
        if lid < .98:      # the lid: a cap that comes down
            q = ball((0, 0, 0), 1, SKIN * .92, 28); k = q.V[:, 2] > (1 - 2 * (1 - lid)) * 1.0; V = q.V * [.084, .050, .102]; F = q.F[k[q.F].all(1)]
            if len(F): o.append(Mesh(V + c, F, q.C))
        bz = .185 + .045 * brow; P = [(x * .205, S(.205, .19) - .012, bz - .012 - .05 * sad), (x * .135, S(.135, .21) - .020, bz + .020), (x * .062, S(.062, .20) - .018, bz - .005 + .055 * sad)]; o.append(tube(spline(P, 10), np.array([.013, .017, .019, .021, .022, .022, .021, .019, .017, .013]), HAIR, 10))
    U, Q = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(0, 1, 15), indexing='ij'); w = .085 + .035 * smile + .015 * wide - .02 * jaw; op = (.004 + .135 * jaw) * np.sqrt(np.clip(1 - U ** 2, 0, 1)); Z = -.150 + .045 * smile * U ** 2 + .022 * smile * U * (jaw < .3) + .035 * jaw - op * Q; X = U * w; M = np.stack([X, S(X, Z) - .012, Z], -1).reshape(-1, 3); C = np.broadcast_to(rgb('#5a1024'), M.shape).copy(); C[((Q * op) < .022).ravel() & (np.abs(U) < .85).ravel() & (op > .030).ravel()] = rgb('#fffaf0'); C[(Q > .62).ravel() & (np.abs(U) < .7).ravel() & (op > .06).ravel()] = rgb('#f0607a'); o.append(Mesh(M, grid_faces(41, 15), C))
    if jaw < .35: k = 1 - jaw / .35; L = np.linspace(-1, 1, 15); zz = -.150 + .045 * smile * L ** 2 + .022 * smile * L + .035 * jaw; o.append(tube(np.stack([L * w, S(L * w, zz) - .010, zz], 1), .0085 * k + .002, rgb('#6a1c28'), 8))
    m = np.linspace(-1, 1, 13); STACHE and o.append(tube(np.stack([m * .088, S(m * .088, -.10) - .022, -.105 - .020 * m ** 2 + .008 * np.abs(m)], 1), .021 * np.sqrt(np.clip(1 - .85 * m ** 2, 0, 1)), HAIR, 10))      # a small moustache
    if not GLASSES: return join([HEAD, *o])
    R = rot('y', .16 * specs); g = []
    for x in (-1, 1): a = np.linspace(0, 2 * np.pi, 34); g.append(tube(np.stack([x * .140 + .118 * np.cos(a), S(.14, .04) * np.ones(34) - .045 + .05 * np.abs(x * .14 + .118 * np.cos(a)) ** 2 * 3, .040 + .118 * np.sin(a)], 1), .0125, rgb('#ffc23a'), 10)); g.append(tube([(x * .256, -.27, .05), (x * .36, -.10, .06), (x * .375, .04, .05)], .010, rgb('#ffc23a'), 8))
    g.append(tube([(-.026, -.385, .055), (0, -.392, .066), (.026, -.385, .055)], .011, rgb('#ffc23a'), 8)); o.append(join(g).at(R, (.02 * specs, 0, -.02 * specs))); return join([HEAD, *o])
def hand(w, d, x, fist=0.):
    d = unit(np.asarray(d, float)); x = np.asarray(x, float); x = unit(x - d * (x @ d)); o = [ball(w + d * .03, .062, SKIN, 18)]
    for k in (-1, 0, 1): b = w + d * .055 + x * k * .040; o.append(tube([b, b + d * (.055 - .02 * fist) + x * k * .012], [.029, .026], SKIN, 12)); o.append(ball(b + d * (.055 - .02 * fist) + x * k * .012, .026, SKIN, 12))
    n = np.cross(d, x); b = w + d * .02 + n * .01; o += [tube([b, b + x * .075 + d * .035], [.028, .024], SKIN, 12), ball(b + x * .075 + d * .035, .024, SKIN, 12)]; return o
def guy(at=(0, 0, 0), R=None, hr=None, lh=(-.36, -.10, .30), rh=(.36, -.10, .30), lf=(-.11, 0, 0), rf=(.11, 0, 0), ld=(0, -.3, -1), rd=(0, -.3, -1), sq=1., fist=(0, 0), toe=0., hx=0., **f):
    """at: between his feet; the hands and feet in his own space."""
    o = []; pz = .30; bo = tube([(0, 0, pz - .06), (0, 0, pz + .02), (0, 0, pz + .16), (0, 0, pz + .29), (0, 0, pz + .35)], np.array([[.13, .11], [.195, .165], [.200, .170], [.150, .130], [.085, .080]]), HOOD, 40); o.append(bo); o.append(tube([(.155 * np.cos(a), .02 + .135 * np.sin(a) * (1.35 if np.sin(a) > 0 else 1), pz + .335 + .02 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 30)], .045, HOOD * .88, 14)); STRINGS and o.append(box((0, -.168, pz + .085), (.090, .020, .052), HOOD * .80, sub=3))
    for x in ((-1, 1) if STRINGS else ()): o.append(tube(spline([(x * .045, -.140, pz + .30), (x * .050, -.182, pz + .22), (x * .046 + .02 * hx, -.195, pz + .15)], 8), .009, (1, 1, 1), 8)); o.append(ball((x * .046 + .02 * hx, -.195, pz + .145), .013, (1, 1, 1), 8))
    for x, h, d, k in ((-1, lh, ld, fist[0]), (1, rh, rd, fist[1])):
        s = np.array([x * .150, 0, pz + .25]); h = np.asarray(h, float); m = (s + h) / 2 + np.array([x * .075, .06, -.05]) * np.clip(1.4 - np.linalg.norm(h - s) / .40, 0, 1); P = spline([s - [x * .05, 0, 0], s, m, h], 18); o.append(tube(P, np.interp(np.linspace(0, 1, 18), [0, .3, .9, 1], [.075, .078, .070, .060]), HOOD, 22)); o.append(tube([mix(P[-1], P[-2], .9), P[-1] + (P[-1] - P[-2]) * .3], .068, HOOD * .80, 20)); o += hand(h + (P[-1] - P[-2]) * .3, d, (-x, 0, .2), k)
    for x, h in ((-1, lf), (1, rf)):
        h = np.asarray(h, float) + [0, 0, .055]; s = np.array([x * .092, 0, pz]); P = spline([s, (s + h) / 2 + [0, -.05 * np.clip(1.2 - np.linalg.norm(h - s) / .25, 0, 1), 0], h], 12); o.append(tube(P, np.linspace(.092, .078, 12), JEAN, 20)); o.append(tube([P[-2], P[-1] + (P[-1] - P[-2]) * .1], .086, rgb('#6f8fd0'), 20)); f_ = Mesh.at(join([ball((0, -.055, -.018), (.080, .130, .050), SHOE, 26), ball((0, -.055, -.045), (.086, .137, .022), rgb('#ff5a6e'), 24)]), rot('x', toe), h); o.append(f_)
    hd = face(**f).at(hr, (0, -.02, pz + .66), 1.); o.append(hd); m = join(o); m.V[:, 2] *= sq; m.V[:, :2] *= sq ** -.5; return m.at(R, at)
# ---- the car -------------------------------------------------------------------------------------------------------------
def txt(s, w, h, fg, bg, scale, th, E=0., font=cv2.FONT_HERSHEY_DUPLEX, px=150):
    W_, H_ = int(w * px), int(h * px); im = np.zeros((H_, W_), 'u1'); L = s.split('\n')
    for i, l in enumerate(L): (a, b), _ = cv2.getTextSize(l, font, scale, th); cv2.putText(im, l, ((W_ - a) // 2, int((i + .5) * H_ / len(L) + b / 2)), font, scale, 255, th, cv2.LINE_AA)
    X, Z = np.meshgrid(np.linspace(-w / 2, w / 2, W_), np.linspace(h / 2, -h / 2, H_)); a = im.reshape(-1, 1) / 255.; return Mesh(np.stack([X, 0 * X, Z], -1).reshape(-1, 3), grid_faces(H_, W_), mix(np.asarray(bg, float), np.asarray(fg, float), a), E=E * a[:, 0] + .02)
CW, CD, CH = 1.12, .95, 2.75
def car():
    WALL, TRIM, MET = rgb('#f6c9a0'), rgb('#e2574c'), rgb('#d8b26a'); o = []
    for x in (-1, 1):
        o.append(box((x * (CW + .05), 0, CH / 2), (.05, CD, CH / 2), WALL, sub=6)); o.append(box((x * (CW - .005), 0, .42), (.02, CD, .42), TRIM, sub=4)); o.append(tube([(x * (CW - .09), -CD * .85, .98), (x * (CW - .09), CD * .9, .98)], .032, MET, 14)); [o.append(box((x * (CW - .012), y, .42), (.018, .30, .30), TRIM * 1.25, sub=2)) for y in (-.48, .42)]
        o.append(box((x * (CW + .09), -CD - .02, CH / 2), (.13, .06, CH / 2 + .1), rgb('#5a4a8a')))
    o.append(box((0, CD + .04, .42), (CW, .04, .42), TRIM, sub=5)); [o.append(box((x, CD - .012, .42), (.30, .018, .30), TRIM * 1.25, sub=2)) for x in (-.70, 0, .70)]
    for x in (-1, 1): o.append(box((x * .98, CD + .04, 1.62), (.14, .04, .80), WALL))
    o.append(box((0, CD + .04, .87), (CW, .06, .05), MET)); o.append(box((0, CD + .04, 2.52), (CW, .05, .24), WALL)); o.append(tube([(-CW + .1, CD - .09, .98), (CW - .1, CD - .09, .98)], .032, MET, 14))
    g = np.meshgrid(np.linspace(-CW, CW, 45), np.linspace(-CD - .1, CD, 41), indexing='ij'); X = np.stack([g[0], g[1], 0 * g[0]], -1).reshape(-1, 3); k = (np.floor((X[:, 0] + 9) / .28) + np.floor((X[:, 1] + 9) / .28)) % 2; o.append(Mesh(X, grid_faces(45, 41), np.where(k[:, None] > 0, rgb('#fff0dc'), rgb('#5fb8b0')))); o.append(box((0, 0, -.12), (CW + .12, CD + .1, .115), rgb('#5a4a8a')))
    o.append(box((0, 0, CH + .04), (CW + .1, CD + .05, .04), rgb('#e8d8c8'))); o.append(box((0, -.05, CH - .015), (.62, .46, .02), (1, .95, .85), E=2.2)); o.append(box((.86, CD - .02, 1.55), (.17, .03, .42), MET, sub=2))
    for i in range(6): o.append(tube([(.80 + .12 * (i % 2), CD - .05, 1.86 - .115 * (i // 2)), (.80 + .12 * (i % 2), CD - .075, 1.86 - .115 * (i // 2))], .040, rgb('#fffbe8'), 18, E=.25))
    o.append(txt('LAST\nINSPECTED:\nNEVER', .40, .32, rgb('#c0202c'), rgb('#fffaf0'), .80, 2, px=400).at(None, (.62, CD - .02, 2.50))); return join(o)
BTN = np.array([.86, CD - .06, 1.32])
def shaft(t, v, q):
    """What goes by behind the glass: q metres fallen."""
    o = [box((0, CD + 1.6, 1.4), (3, .05, 4), rgb('#2c2150'), sub=2)]; n = 1.5
    for i in range(-1, 5): z = ((q * 1. + i * n) % (6 * n)) - 2.; o.append(box((0, CD + 1.3, z), (3, .10, .13), rgb('#7a5ad0'))); [o.append(box((x, CD + 1.2, z + .7), (.10, .05, .10 + .5 * min(1, v / 8)), rgb('#ffe08a'), E=3.)) for x in (-.55, .55)]
    for x in (-.25, .25): o.append(box((x * 5, CD + 1.1, 1.4), (.06, .05, 4), rgb('#4a3a86')))
    return o
def number(t, q): n = max(0, int(round(24 * (1 - q / fall(BOOM))))) if t < BOOM else -1; return txt('%02d' % n if n >= 0 else ':(', .42, .24, rgb('#ff4a3a'), rgb('#1a0c14'), 1.25, 3, 2.).at(None, (0, CD - .03, 2.50))
def heart(k, C):
    a = np.linspace(0, 2 * np.pi, 28, endpoint=False); x = 16 * np.sin(a) ** 3; z = 13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a); R = np.stack([x, z], 1) / 17.; V = []; pr = [(0., -.34), (.55, -.28), (.86, -.14), (.97, 0), (.86, .14), (.55, .28), (0., .34)]
    for r, y in pr: V.append(np.stack([R[:, 0] * max(r, .001), np.full(28, y), R[:, 1] * max(r, .001)], 1))
    return Mesh(np.concatenate(V) * k, grid_faces(7, 28, True), C, E=.25)
def phone(msg): o = [box((0, 0, 0), (.115, .013, .205), rgb('#241a34'), sub=2), box((0, -.0135, 0), (.104, .002, .190), rgb('#fff6fb'), E=.75, sub=2)]; o += [box((.018, -.017, .118), (.074, .002, .026), rgb('#8f7bf0'), E=.6), box((-.004, -.017, .055), (.090, .002, .026), rgb('#8f7bf0'), E=.6)] + ([txt('haha', .168, .078, rgb('#2a2036'), rgb('#dcd6e6'), .62, 2, 0, px=420).at(None, (-.012, -.0185, -.045))] if msg else []); return join(o)
