"""In this town, nobody has ever noticed the bass player (@what.if.town).   film.py FRAMES|a-b OUTDIR [WIDTH SPP]"""
import json, os, sys
import numpy as np, cv2
import folk
from folk import *
T = json.load(open(os.path.join(HERE, 'times.json'))); FPS = 24; at, END, B = T['at'], T['end'], np.array(T['beats']); STOP, FALL, NOTE, FULL, TF = (T[k] for k in ('stop', 'fall', 'note', 'full', 'tf'))
def w(k, s, j=0): return [a for kk, q, a, b in T['W'] if kk == k and s in q.lower()][j]
def kick(t): d = t - B[B <= t][-1] if (B <= t).any() else 1.; return float(np.exp(-d / .14))
def nb(t): return int((B <= t).sum())
def ph(t): i = max(0, min(len(B) - 2, nb(t) - 1)); return i + (t - B[i]) / (B[i + 1] - B[i])
def lev(k, t): a = T[k]; return min(1.3, a[min(len(a) - 1, max(0, int(t * FPS)))] / (np.percentile(a, 90) + 1e-6))
rg = np.random.default_rng(7)
# ---- the people --------------------------------------------------------------------------------------------------------------
def _hd(skin, hair, kind):
    folk.SKIN, folk.HAIR = skin, hair; n = 64; b = ball((0, 0, 0), 1, skin, n); N = b.V.copy(); V = N * [.36, .33, .335]; V[:, 2] += -.02 * (N[:, 2] < 0) * N[:, 2] ** 2; V[:, :2] *= (1 + .07 * np.exp(-((N[:, 2] + .35) / .3) ** 2))[:, None]; ch = sum(np.exp(-(((N[:, 0] - x * .60) / .20) ** 2 + ((N[:, 2] + .25) / .15) ** 2)) for x in (-1, 1)) * (N[:, 1] < 0); b.C = mix(b.C, mix(skin, rgb('#f0504a'), .5), (.6 * ch)[:, None]); o = [Mesh(V, b.F, b.C), ball((0, -.355, -.045), (.058, .055, .050), skin * .88, 18)]; r = np.random.default_rng(3)
    for x in (-1, 1): o.append(ball((x * .362, .02, -.03), (.050, .065, .085), skin, 16))
    if kind == 'big':       # the drummer: a great deal of hair
        for i in range(75):
            a = r.uniform(0, 2 * np.pi); z = r.uniform(-.35, 1.); q = np.array([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z])
            if q[1] < -.30 and z < .62: continue
            s = r.uniform(.12, .17); o.append(ball(q * [.44, .40, .43] + [0, .05, .06], s, hair * r.uniform(.8, 1.4), 13))
    elif kind == 'up':      # the singer: piled high, with a flower
        q = ball((0, .06, .07), (.385, .345, .345), hair, 26); k = (q.V[:, 1] > -.12) | (q.V[:, 2] > .235); o.append(Mesh(q.V, q.F[k[q.F].all(1)], q.C)); [o.append(ball((.05 * np.sin(2.2 * i), .05, .40 + .115 * i), (.22 - .035 * i, .21 - .035 * i, .095), hair * (1.1 + .12 * (i % 2)), 20)) for i in range(4)]; [o.append(ball(np.array([.27, -.16, .30]) + .062 * np.array([np.cos(a), -.2, np.sin(a)]), (.045, .025, .045), rgb('#ff3a5a'), 9)) for a in np.linspace(0, 2 * np.pi, 6)[:-1]]; o.append(ball((.27, -.19, .30), .030, rgb('#ffd23a'), 9)); [o.append(ball((x * .372, -.02, -.155), .032, rgb('#ffd97a'), 10, 1, .3)) for x in (-1, 1)]
    elif kind == 'flat':    # him: a bowl of beige hair
        q = ball((0, .04, .06), (.392, .365, .325), hair, 30); k = (q.V[:, 2] > .165 + .02 * np.sin(18 * q.V[:, 0])) | ((q.V[:, 1] > .06) & (q.V[:, 2] > -.10)); o.append(Mesh(q.V, q.F[k[q.F].all(1)], q.C))
    elif kind == 'bald': [o.append(ball((x * .335, .06, -.01), (.05, .13, .09), hair, 12)) for x in (-1, 1)]
    elif kind == 'hat': o += [tube([(0, .02, z) for z in (.16, .20, .42, .45)], np.array([.36, .355, .32, .27]), hair, 24), tube([(0, .02, .165), (0, .02, .185)], .50, hair * .9, 26), tube([(0, .02, .20), (0, .02, .255)], .361, rgb('#c03a2a'), 24)]
    return join(o)
CAST = {k: (rgb(s), rgb(h), rgb(c), _hd(rgb(s), rgb(h), kd), sp, st) for k, (s, h, c, kd, sp, st) in dict(bass=('#eec2a0', '#b89a72', '#b9a888', 'flat', True, False), drum=('#8a5236', '#1c1018', '#c8283a', 'big', False, True), sing=('#c98a62', '#2a1220', '#ffc23a', 'up', False, False), bar=('#f0b494', '#8a8490', '#3a5a8a', 'bald', False, True), c1=('#7a4630', '#241418', '#2f8a7a', 'big', True, False), c2=('#f2bc9a', '#a04a24', '#7a4ab0', 'up', False, False), c3=('#e0a07a', '#3a3040', '#d87a2a', 'hat', False, True), c4=('#f4c8ac', '#c8a040', '#c04a7a', 'flat', False, False)).items()}
def folkof(k, **p):
    s, h, c, hd, sp, st = CAST[k]; folk.SKIN, folk.HAIR, folk.HOOD, folk.HEAD, folk.GLASSES, folk.STACHE, folk.STRINGS = s, h, c, hd, sp, st, k in ('c1', 'c4'); folk.JEAN = rgb('#3a3244'); folk.SHOE = rgb('#2a1a18'); return guy(**p)
def ubass(pl=0., buzz=0., t=0.):
    """An upright bass, facing us, its foot at the origin."""
    W1, W2 = rgb('#a8501c'), rgb('#7a3010'); o = []; z = np.linspace(0, 1, 40); prof = np.interp(z, [0, .06, .20, .32, .46, .58, .72, .84, .92, 1], [.02, .20, .275, .27, .185, .165, .205, .195, .12, .035]); V = []; n = 28
    for i, q in enumerate(z): a = np.linspace(0, 2 * np.pi, n, endpoint=False); s = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .35; c = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .6; V.append(np.stack([prof[i] * c, .085 * s * min(1, prof[i] / .08), np.full(n, .14 + .86 * q)], 1))
    V = np.concatenate(V); m = Mesh(V, grid_faces(40, n, True), W1 * (1 + .20 * noise(V * [6, 1, .6], 2.5))[:, None]); e = (np.abs(V[:, 0]) > np.repeat(prof, n) * .90); m.C[e] = W2; o.append(m); o += [tube([(0, 0, .0), (0, 0, .16)], .012, rgb('#c8c0b0'), 8), tube([(0, -.075, .72), (0, -.085, 1.20), (0, -.06, 1.62)], np.array([.030, .026, .022]), rgb('#1c1012'), 10), tube([(0, -.02, .98), (0, -.02, 1.62)], .030, W2, 10), box((0, -.03, 1.68), (.026, .030, .085), W2, sub=2), ball((0, -.075, 1.77), .042, W2, 12), box((0, -.105, .52), (.070, .012, .040), rgb('#e8c890'))]
    for x in (-1, 1): o += [tube(spline([(x * .105, -.090, .66), (x * .085, -.092, .60), (x * .120, -.092, .52), (x * .098, -.090, .45)], 10), .0075, rgb('#160808'), 6)]; [o.append(tube([(x * .02, -.03, 1.64 + .05 * j), (x * .07, -.03, 1.645 + .05 * j)], .008, rgb('#c8b070'), 6)) for j in range(2)]
    for j, x in enumerate((-.030, -.010, .010, .030)): s = np.linspace(0, 1, 14); am = buzz * (.024 if j == 1 else .006) * np.sin(np.pi * s) * np.sin(70 * t); o.append(tube(np.stack([x * mix(1.2, .55, s) + am, mix(-.122, -.095, s), mix(.30, 1.63, s)], 1), .0032, rgb('#f0e4c0'), 5, E=.10))
    return join(o)
UB = ubass()
def bassman(t, p=(0, 0, 0), play=1., yaw=0., look=0., b=None, **k):
    s = np.sin(np.pi * ph(t)); q = dict(at=(0, 0, 0), lh=(-.24, -.36, .84), ld=(.2, -.2, .9), rh=(.20, -.42, .47 + .03 * play * s), rd=(-.8, -.3, -.1), fist=(0, 0), hr=rot('z', look) @ rot('x', .06 + .07 * play * kick(t)) @ rot('y', .05 * play * s), smile=.15, lid=.62, brow=.5, sad=.9, gaze=(.0, -.15)); q.update(k); return [folkof('bass', **q).at(rot('z', yaw), p, .98), (UB if b is None else b).at(rot('z', yaw) @ rot('y', -.24), np.array(p) + rot('z', yaw) @ np.array([.02, -.34, 0]), .70)]
def kit_(t, on=1., brk=0.):
    """The drums; brk: how far they have come apart."""
    o = []; k = kick(t) * on; R, G, WH = rgb('#b01828'), rgb('#f0c050'), rgb('#fff0dc'); f = lambda i: np.array([(i % 3 - 1) * .5, -.25 * (i % 2), 0]) * brk; tl = lambda i: rot('x', brk * (1.2 + .3 * i)) @ rot('y', brk * (i - 2) * .5)
    def drum(i, c, r, h, ax): d = np.asarray(ax, float); m = join([tube([-d * h, d * h], r, R, 26), tube([-d * h * 1.06, -d * h * .9], r * 1.05, G, 26), tube([d * h * .9, d * h * 1.06], r * 1.05, G, 26), tube([d * h * 1.0, d * h * 1.02], r * .96, WH, 26, E=.03 + .15 * k), tube([-d * h * 1.09, -d * h * 1.0], r * .96, WH, 26, E=.03 + .15 * k)]); c = np.array(c) * [1, 1, 1 - brk] + [0, 0, r * brk * .9] + f(i); o.append(m.at(tl(i) if brk else None, c))
    drum(0, (0, -.42, .30), .30, .16, (0, 1, 0)); drum(1, (-.24, -.36, .70), .145, .085, (0, .35, .94)); drum(2, (.24, -.36, .70), .145, .085, (0, .35, .94)); drum(3, (.58, -.18, .42), .20, .15, (0, .1, 1)); drum(4, (-.56, -.20, .50), .17, .065, (0, .15, 1))
    for i, (x, y, z) in enumerate(((-.50, .02, 1.16), (.56, .02, 1.20))): c = np.array([x, y, z * (1 - brk) + .03 * brk]) + [np.sign(x) * .5 * brk, -.6 * brk, 0]; h = rot('x', .25 + .18 * k * np.sin(30 * t)); o += [tube([(x, y, .02), (x, y, z * (1 - .97 * brk))], .012, rgb('#b8b0a8'), 8), Mesh.at(tube([(0, 0, -.006), (0, 0, .004), (0, 0, .022)], np.array([.22, .21, .04]), G, 28), h, c)]
    return join(o)
def drummer(t, p, on=1., **k):
    h = lambda q: max(0, np.sin(np.pi * (ph(t) * 2 + q))) * on; q = dict(at=(0, 0, .12), rh=(.32, -.36, .62 + .30 * h(0)), lh=(-.30, -.36, .62 + .30 * h(1)), rd=(0, -.9, .1), ld=(0, -.9, .1), fist=(1, 1), hr=rot('z', .15 * np.sin(np.pi * ph(t) / 2)) @ rot('x', .12 * kick(t) * on), smile=.9, jaw=.25 * kick(t) * on, brow=.5, lid=.85); q.update(k); m = [folkof('drum', **q)]
    for s, a in ((1, q['rh']), (-1, q['lh'])): a = np.array(a) + [0, 0, .12]; m.append(tube([a + [0, .02, 0], a + [-s * .06, -.30, .06]], .012, rgb('#f0d8a0'), 8))
    m.append(tube([(0, .02, .05), (0, .02, .30)], .17, rgb('#241820'), 18)); return join(m).at(None, np.array(p) + [0, .22, 0])
def singer(t, p, on=1., mic=True, **k):
    j = min(1, lev('sing', t)) * on; q = dict(at=(0, 0, 0), rh=(.13, -.34, .74), rd=(-.5, -.3, .6), lh=(-.42 - .08 * np.sin(np.pi * ph(t) / 2), -.18, .62 + .22 * j), ld=(-.6, -.3, .6), fist=(0, 1), hr=rot('y', .10 * np.sin(np.pi * ph(t) / 2)) @ rot('x', -.10 - .1 * j), jaw=j, wide=.2, smile=.5, brow=.6 + .5 * j, lid=.62 - .4 * j); q.update(k); m = [folkof('sing', **q), tube([(0, 0, .02), (0, 0, .16), (0, 0, .36), (0, 0, .58)], np.array([.34, .27, .185, .17]), rgb('#ffb81f'), 30)]; m += [] if not mic else [tube([(.10, -.50, 0), (.10, -.50, .80)], .012, rgb('#c8c0c8'), 8), tube([(.10, -.50, .80), (.07, -.46, .86)], .016, rgb('#403840'), 8), ball((.05, -.44, .90), (.046, .046, .052), rgb('#d8d4dc'), 16), tube([(.10, -.50, 0), (.10, -.50, .02)], .15, rgb('#403840'), 18)]; return join(m).at(None, p)
def crowd(t, on, y0=-2.2, n=9, clap=0., up=0.):
    """The backs of the town, in front of the stage."""
    o = []; ks = ['c1', 'c2', 'c3', 'c4', 'bar']
    for i in range(n):
        x = (i - (n - 1) / 2) * .50 + .12 * np.sin(5 * i); y = y0 - .42 * (i % 2); h = .06 * abs(np.sin(np.pi * ph(t) + .4 * i)) * on + up; c = .10 + .09 * abs(np.sin(15 * t + i)); hs = dict(rh=(c, -.32, .95), lh=(-c, -.32, .95), rd=(-.4, -.3, 1), ld=(.4, -.3, 1)) if clap else dict(rh=(.34, -.10, .40), lh=(-.34, -.10, .40)); o.append(folkof(ks[i % 5], at=(0, 0, h), hr=rot('x', .10 * kick(t) * on), **hs).at(rot('z', np.pi + .1 * np.sin(i)), (x * .84, y - .75, -.62), .80))
    return join(o)
# ---- places -----------------------------------------------------------------------------------------------------------------
RED, WOOD, GOLD = rgb('#a01420'), rgb('#7a3c18'), rgb('#f2b84a')
def sign(s, W_, H_, col, sc, th, E=2.4, bg='#2a0a0c', px=260): return txt(s, W_, H_, col, rgb(bg), sc, th, E, px=px)
def _club():
    o = []; X = np.linspace(-3.4, 3.4, 300); Z = np.linspace(0, 3.4, 14); A, Q = np.meshgrid(X, Z, indexing='ij'); Y = 1.55 + .10 * np.sin(A * 15) + .05 * np.sin(A * 6.1 + 1) + .02 * np.sin(A * 31); V = np.stack([A, Y, Q], -1).reshape(-1, 3); o.append(Mesh(V, grid_faces(300, 14)[:, ::-1], RED * (1 + .35 * np.sin(A * 15 + np.pi)).reshape(-1, 1)))
    for i in range(22): x = -3.3 + .30 * i; b = box((x, .1, -.03), (.146, 1.6, .03), WOOD * rg.uniform(.75, 1.2), sub=10); b.C = b.C * (1 + .25 * noise(b.V * [8, .7, 1], 1.8))[:, None]; o.append(b)
    o += [box((0, -1.52, -.24), (3.4, .05, .20), WOOD * .7), box((0, -1.56, -.045), (3.4, .035, .03), GOLD), box((0, -5, -.45), (6, 3.5, .02), rgb('#3a1a14'))]; [o.append(ball((-3.0 + .43 * i, -1.60, -.10), .040, rgb('#ffe2a0'), 12, 1, 4.)) for i in range(15)]
    for x in (-1, 1): Zc = np.linspace(-.05, 3.4, 16); o.append(tube([(x * (2.55 + .30 * np.sin(2.2 * z)), .9, z) for z in Zc], .30 + .05 * np.cos(4 * Zc), RED * 1.15, 26)); o.append(tube([(x * 2.78, .85, 1.25), (x * 2.80, .85, 1.38)], .33, GOLD, 24))
    o.append(box((0, 1.0, 3.25), (3.4, .12, .32), RED * .8, sub=4)); return join(o)
CLUB = _club()
def club(on=1., s=1.): return [CLUB, sign('THE LOW END', 1.75, .36, rgb('#ffcf6a'), 2.0, 5, 3.2 * on + .06).at(None, (0, 1.34, 2.38))]
def plant(p, k=1.):
    o = [tube([(0, 0, 0), (0, 0, .30)], np.array([.15, .20]), rgb('#c86a3a'), 22), tube([(0, 0, .28), (0, 0, .31)], .21, rgb('#d87a48'), 22)]
    for i in range(13): a = 2.4 * i; L = .55 + .22 * np.sin(3 * i); P = spline([(0, 0, .28), (.12 * np.cos(a), .12 * np.sin(a), .28 + L * .75), (.36 * np.cos(a), .36 * np.sin(a), .30 + L * .95), (.52 * np.cos(a), .52 * np.sin(a), .22 + L * .70)], 12); r = np.interp(np.linspace(0, 1, 12), [0, .4, .8, 1], [.012, .060, .050, .004]); o.append(tube(P, np.stack([r, r * .15 + .003], 1), rgb('#2f8a48') * (.8 + .4 * (i % 3) / 2), 8))
    return join(o).at(None, p, k)
PLANT = plant((0, 0, 0))
def note3(k, C_, up=1): # a music note
    return join([ball((0, 0, 0), (.085, .045, .065), C_, 18, 1, .15), tube([(.075, 0, .01), (.075, 0, .36)], .014, C_, 8, E=.15), tube(spline([(.075, 0, .36), (.15, 0, .28), (.19, 0, .20), (.165, 0, .13)], 8), np.linspace(.026, .008, 8), C_, 8, E=.15)]).at(None, None if False else (0, 0, 0), k)
def notes(t, drop=None, n=13, k=1.):
    o = []; r = np.random.default_rng(12); cs = [GOLD, rgb('#ff6a4a'), rgb('#fff0d0'), rgb('#ff9ac0')]
    for i in range(n):
        x, y, z = r.uniform(-1.05, 1.05), r.uniform(-.7, .6), r.uniform(1.30, 2.15); s = r.uniform(.8, 1.25) * k; a = .25 * np.sin(2.2 * t + i); zz = z + .10 * np.sin(1.7 * t + 2 * i) + .05 * kick(t); R = rot('y', a)
        if drop is not None: e = max(0, t - drop - .03 * i); f = z - 6.5 * e * e; b = max(0, .30 * np.sin(np.clip((e - np.sqrt(z / 6.5)) / .30, 0, 1) * np.pi)) if f < .07 else 0; zz = max(.07, f) + b; R = rot('y', a + min(3 * e, 1.5) * (1 if i % 2 else -1)) @ rot('x', min(2.2 * e, 1.3))
        o.append(note3(1, cs[i % 4]).at(R, (x, y, zz), s))
    return join(o)
class Cam:
    def __init__(s, eye, at, fov, roll=0.): e, a = np.asarray(eye, float), np.asarray(at, float); f = unit(a - e); r = unit(np.cross(f, [0, 0, 1])); u = np.cross(r, f); c, q = np.cos(roll), np.sin(roll); s.eye, s.fov, s.R = e, fov, np.stack([r * c + u * q, u * c - r * q, f])
def lights(k=1., spot=None, f=(0, 0, .8), base=1.):
    f = np.asarray(f, float); sp = spot if spot is not None else f; return [('key', 'SPOT', tuple(np.array(sp) * [1, 1, 0] + [-.6, -3.4, 3.3]), 420 * k, (1, .84, .62), .25, tuple(sp), 40), ('wash', 'AREA', (0, -2.8, 2.9), 62 * k * base, (1, .62, .36), 1.8, (0, .2, .6)), ('back', 'AREA', (0, 1.0, 3.0), 60 * k * base, (1, .34, .30), 1.6, (0, -.2, .5)), ('rim', 'AREA', (2.2, .7, 1.7), 40 * k * base, (1, .72, .40), .8, (0, 0, .8)), ('fill', 'AREA', (-2.4, -2.2, 1.0), 16 * base, (.55, .60, 1), 1.6, (0, 0, .8))]
DP, SP, BP = np.array([.02, .55, 0]), np.array([.62, -.50, 0]), np.array([-.80, .15, 0])
def stage_(t, on=1., brk=0., glow=1., plant_=True, dk={}, sk={}, bk={}): return [*club(glow), drummer(t, DP, on, **dk), kit_(t, on, brk).at(None, DP), singer(t, SP, on, **sk), *bassman(t, BP, on, .12, **bk), *([PLANT.at(None, BP + [-.10, -.85, 0], .80)] if plant_ else [])]
# ---- the shots -----------------------------------------------------------------------------------------------------------------
def s_open(t, u): e = sm(.45, 1, u); return [*stage_(t), notes(t)], (mix(np.array([.10, -6.0, 1.30]), np.array([-.55, -4.1, 1.15]), e), mix(np.array([.0, 0, 1.22]), np.array([-.60, 0, .95]), e), 42, 0), lights(1, (.2, .0, .7), base=.55)
def s_mail(t, u):
    p = DP; r = np.random.default_rng(5); o = [*club(), drummer(t, p, .2, rh=(.40, -.30, 1.02), lh=(-.40, -.30, 1.02), rd=(.3, -.2, 1), ld=(-.3, -.2, 1), jaw=.55, smile=1.), kit_(t, .2).at(None, p)]
    for i in range(80):
        x, y = r.uniform(-.95, .85), r.uniform(-.85, .75); h = .05 + .75 * np.exp(-((x - p[0]) / .55) ** 2) * r.uniform(.2, 1) * (i < 48); a = t - at['b'][0] + .6 - .022 * i; z = max(h, h + 2.6 - 3.2 * max(0, a)) if a > 0 else 9; R = rot('z', r.uniform(-1.5, 1.5)) @ rot('x', r.uniform(-.7, .7) + 1.2 * (z > h) * np.sin(6 * a + i)); o.append(join([box((0, 0, 0), (.115, .006, .075), rgb('#fff4e4')), tube([(-.112, -.008, .072), (0, -.010, -.008), (.112, -.008, .072)], .004, rgb('#d8b8a0'), 4), heart(.024, rgb('#ff2a4a')).at(None, (0, -.012, .0))]).at(R, (x, y - .30, z)))
    return o, ((-.0, -3.5 + .2 * u, 1.15), (.0, 0, .98), 42, .03), lights(1, tuple(p + [0, 0, .8]))
def _street(lit=1.):
    o = [box((0, -1, -.05), (5, 4, .05), rgb('#4a4458'), sub=6), box((0, 1.0, .02), (5, .9, .06), rgb('#8a7f88'), sub=6)]; r = np.random.default_rng(1); Zs = np.arange(.10, 4.2, .13)
    for i, z in enumerate(Zs): xs = np.arange(-3.2 + .15 * (i % 2), 3.3, .30); [o.append(box((x, 1.9, z), (.142, .05, .058), rgb('#a8482e') * r.uniform(.65, 1.15))) for x in xs]
    o.append(box((0, 1.95, 2), (4, .05, 2.2), rgb('#5a3a34'))); return join(o)
STREET = _street()
def s_street(t, u):
    p = np.array([.38, .35, .08]); o = [STREET, singer(t, p, .0, mic=False, rh=(.42, -.12, .60), rd=(.8, -.2, .2), lh=(-.46, -.20, .98), ld=(-.6, -.1, .8), smile=1., lid=.5, brow=.6, jaw=.0, hr=rot('y', .18) @ rot('x', -.12), gaze=(-.5, .4))]; q = np.array([-.50, .30, 0]); o += [tube([q, q + [0, 0, 2.02]], .030, rgb('#3a4a48'), 12), ball(q + [0, 0, 2.06], .05, GOLD, 12), box(q + [.10, -.04, 1.82], (.50, .014, .125), rgb('#0f6a4a')), sign('SINGER ST', .96, .20, rgb('#fffaf0'), 1.20, 4, .35, '#0f6a4a', 300).at(None, q + [.10, -.058, 1.82]), tube([(1.05, .8, 0), (1.05, .8, 2.7)], .035, rgb('#2a2a34'), 10), ball((1.05, .7, 2.72), .13, rgb('#ffe2a0'), 16, 1, 5.)]; return o, ((-.05, -3.75 + .2 * u, 1.35), (.0, .3, 1.20), 44, -.03), [('key', 'AREA', (1.0, -1.4, 3.0), 90, (1, .80, .52), .8, (.2, .3, .8)), ('fill', 'AREA', (-2.4, -2.2, 1.8), 50, (.40, .50, 1), 1.6, (0, .3, .9)), ('rim', 'AREA', (-1.4, 1.5, 2.6), 30, (.6, .5, 1), .8, (.2, .3, 1)), ('lamp', 'POINT', (1.05, .55, 2.5), 60, (1, .8, .45), .15, None), ('key2', 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None)]
def _table(p, up=True): o = [tube([(0, 0, 0), (0, 0, .56)], .03, rgb('#2a1a18'), 10), tube([(0, 0, .56), (0, 0, .60)], .36, WOOD, 26)]; return join(o).at(None, p)
def s_locked(t, u, wk=False):
    o = [*club(.0), _table((-1.05, -1.0, 0)), _table((1.05, -.9, 0))]; [o.append(join([tube([(0, 0, .28), (0, 0, .32)], .17, rgb('#8a2a22'), 18), *[tube([(.12 * np.cos(a), .12 * np.sin(a), .30), (.15 * np.cos(a), .15 * np.sin(a), 0)], .012, rgb('#c8a060'), 6) for a in np.linspace(.4, 6.7, 5)[:-1]]]).at(rot('x', np.pi), (x, y, .92))) for x, y in ((-1.18, -1.0), (-.90, -.95), (1.05, -.9))]
    if not wk: o += bassman(t, (0, .1, 0), 0, 0, lid=.9, sad=1.2, brow=.8, gaze=(.6 * np.sin(1.3 * t), .1))
    else:
        o += [folkof('bass', at=(-.25, .05, -.16), lf=(-.20, -.52, .10), rf=(.12, -.55, .10), toe=-.9, lh=(-.38, -.22, .20), rh=(.36, -.30, .44), rd=(-.2, -.2, 1), lid=.45, sad=1.3, brow=.4, hr=rot('y', -.16) @ rot('x', .12), gaze=(0, -.2)), *[ball(np.array([-.25 + .10 * x, -.255 + .03 * abs(x), .235 - .02 * (i % 2)]), (.05, .05, .055), rgb('#a08660'), 9) for i, x in enumerate(np.linspace(-1.7, 1.7, 7))], UB.at(rot('y', -1.42), (.72, -.15, .16), .66), *[join([box((0, 0, 0), (.20, .20, .018), rgb('#e8d0a8')), box((0, 0, .019), (.14, .14, .002), RED)]).at(rot('z', .3 * i), (.48, -.75, .02 + .038 * i)) for i in range(5)], tube([(.48, -.75, .20), (.48, -.75, .30)], .05, rgb('#fff0dc'), 14)]
        o += [box((-.52, .45, 1.72), (.24, .012, .20), rgb('#fff8ec')), sign('SUNDAY', .46, .13, rgb('#fffaf0'), .95, 3, .25, '#c0202c', 300).at(None, (-.52, .43, 1.85)), *[box((-.66 + .14 * j, .432, 1.70 - .085 * i), (.045, .003, .008), rgb('#c0202c')) for i in range(3) for j in range(3)]]
    return o, ((.05, -3.9 + .15 * u, 1.10), (0, 0, .92), 42, 0), [('key', 'SPOT', (1.9, -2.2, 3.2), 230, (.45, .60, 1), .4, (0, 0, .4), 34), ('fill', 'AREA', (-2.4, -2.4, 1.6), 20, (.35, .42, 1), 1.8, (0, 0, .7)), ('rim', 'AREA', (-1.4, 1.1, 2.4), 24, (.5, .6, 1), .8, (0, 0, .8)), ('exit', 'POINT', (1.6, -.4, 1.9), 9, (1, .2, .15), .2, None), ('key2', 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None)]
def s_week(t, u): return s_locked(t, u, True)
def s_stop(t, u):
    q = sm(STOP - .10, STOP + .25, t); on = 1 - q; o = [*club(), *bassman(t, BP, on, .12, 0, rh=mix(np.array([.20, -.42, .47 + .03 * np.sin(np.pi * ph(t))]), np.array([.40, -.30, .60]), q), rd=mix(np.array([-.8, -.3, -.1]), np.array([.5, -.3, .7]), q), sad=mix(.9, .1, q), brow=mix(.5, .2, q), lid=mix(.55, .85, q), gaze=(.3 * q, -.1 + .1 * q)), drummer(t, DP, 1), kit_(t, 1).at(None, DP), PLANT.at(None, BP + [-.52, -.42, 0], .85)]; return o, ((-.74 + .1 * u, -2.35 + .25 * u, 1.05), (-.76, .1, .86), 42, .02), lights(1, tuple(BP + [0, 0, .8]), base=.7)
def s_fell(t, u): f = w('d', 'fell'); b = sm(f + .15, f + .50, t); sh = dict(lid=1.05, brow=1.1, sad=.8, smile=0, jaw=.5, gaze=(0, -.4)); return [*stage_(t, 1 - b, b * .9, dk=dict(rh=(.42, -.25, .92), lh=(-.42, -.25, .92), **sh) if b > .3 else {}, sk=sh if b > .3 else {}, bk=dict(rh=(.40, -.30, .60), rd=(.5, -.3, .7), lid=.85)), notes(t, f - .05)], ((.0, -5.3 + .1 * u, 1.30 + .05 * bounce(t, f + .5, .15, 40)), (-.05, 0, 1.08), 43, .05 * bounce(t, f + .45, .2, 30)), lights(1, (.2, .0, .7))
def s_dark(t, u):
    g = t - w('d', 'went') + .02; k = 1. if g < 0 else .55 * (np.sin(60 * g) > 0) * (g < .16); m = [*stage_(t, 0, .9, max(k, .0), dk=dict(lid=1.05, brow=1., sad=.8, smile=0, rh=(.42, -.2, .5), lh=(-.42, -.2, .5)), sk=dict(lid=1.05, brow=1., sad=.8, smile=0), bk=dict(lid=1.)), notes(t, FALL - .05)]
    if k < .5: CL = m[0]; m[0] = Mesh(CL.V, CL.F, CL.C, E=np.where(np.asarray(CL.E).ravel() > 1, .02, 0)) if hasattr(CL, 'E') else CL
    return m, ((.0, -5.2, 1.30), (-.05, 0, 1.08), 43, 0), lights(k, (.2, .0, .7), base=1.) if k > .1 else [('key', 'AREA', (0, -3, 3), 7, (.35, .45, 1), 1.6, (0, 0, .7)), ('wash', 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None), ('back', 'AREA', (1.5, 1, 2.6), 9, (.35, .45, 1), 1., (0, 0, .7))]
def _house():
    o = {}; BR, TR = rgb('#b4553a'), rgb('#f0d8b0'); r = np.random.default_rng(2)
    def floor(z, kind):
        q = [box((0, 0, z + .5), (1.15, .6, .5), BR * .8, sub=3)]
        for i, zz in enumerate(np.arange(z + .06, z + .98, .105)): [q.append(box((x, -.61, zz), (.098, .018, .044), BR * r.uniform(.7, 1.2))) for x in np.arange(-1.05 + .105 * (i % 2), 1.10, .21)]
        q.append(box((0, -.62, z + .985), (1.22, .06, .035), TR))
        if kind == 'club': q += [box((0, -.65, z + .42), (.26, .03, .42), rgb('#4a1a12')), box((-.70, -.65, z + .45), (.26, .02, .26), rgb('#ffcf7a'), E=1.6), box((.70, -.65, z + .45), (.26, .02, .26), rgb('#ffcf7a'), E=1.6), box((0, -.78, z + .92), (1.05, .20, .025), RED), sign('THE LOW END', 1.7, .24, rgb('#ffcf6a'), 1.75, 5, 3.).at(None, (0, -1.0, z + .80))]
        else: [q.append(join([box((x, -.64, z + .52), (.19, .02, .28), TR), box((x, -.665, z + .52), (.15, .01, .24), rgb('#ffd98a') if (kind + j) % 2 else rgb('#3a3a5a'), E=1.4 * ((kind + j) % 2)), box((x, -.68, z + .52), (.15, .01, .012), TR), box((x, -.68, z + .52), (.012, .01, .24), TR)])) for j, x in enumerate((-.70, 0, .70))]
        return join(q)
    return floor(0, 'club'), floor(1., 1), floor(2., 2), join([box((0, 0, 3.06), (1.24, .68, .06), TR), box((.55, .1, 3.32), (.13, .13, .22), BR * .7), tube([(-.55, .1, 3.1), (-.55, .1, 3.45)], .20, rgb('#7a5a3a'), 16), tube([(-.55, .1, 3.45), (-.55, .1, 3.62)], np.array([.24, .02]), rgb('#5a3a2a'), 16)])
HOUSE = _house(); GROUND = join([box((0, -2, -.05), (7, 5, .05), rgb('#4a4458'), sub=6), box((0, -.4, .0), (7, 1.0, .03), rgb('#8a7f88')), *[box((s * (2.35 + 2.1 * k), .35, 1.1 + .3 * ((k + s) % 2)), (1.0, .6, 1.1 + .3 * ((k + s) % 2)), rgb('#5a3a5a') * (.8 + .15 * k)) for s in (-1, 1) for k in (0, 1)], *[ball((s * 1.7, -1.35, 1.95), .11, rgb('#ffe2a0'), 14, 1, 5.) for s in (-1, 1)], *[tube([(s * 1.7, -1.35, 0), (s * 1.7, -1.35, 1.9)], .03, rgb('#2a2a34'), 8) for s in (-1, 1)]])
def house(t, gone, jig=0.): # gone: the second floor, 0..1
    f0, f1, f2, rf = HOUSE; s = np.array([1 + .03 * jig, 1, 1 - .05 * jig]); d = gone; o = [f0]; m = f1.at(None, (0, 0, 0)); V = m.V.copy(); V[:, 2] = 1 + (V[:, 2] - 1) * max(.03, 1 - d); V[:, :2] *= 1 + .10 * np.sin(np.pi * min(1, d)); o.append(Mesh(V, m.F, m.C, E=m.E)); [o.append(q.at(None, (0, 0, -.97 * d))) for q in (f2, rf)]; m = join(o); m.V = m.V * s; return m
def night(k=1.): return [('key', 'AREA', (-2.6, -4.2, 4.2), 330 * k, (.50, .58, 1), 2., (0, 0, 1.4)), ('wash', 'AREA', (2.6, -3.6, 1.6), 130 * k, (1, .66, .40), 1.4, (0, 0, 1.2)), ('back', 'AREA', (0, 2.6, 4.2), 90, (.6, .4, 1), 1.6, (0, 0, 2)), ('l1', 'POINT', (-1.7, -1.55, 1.9), 60, (1, .8, .45), .1, None), ('l2', 'POINT', (1.7, -1.55, 1.9), 60, (1, .8, .45), .1, None)]
SKY = join([box((0, 6, 3), (14, .05, 7), rgb('#241c4c'), sub=3), ball((-1.55, 5.6, 4.9), (.42, .05, .42), rgb('#fff0c8'), 26, 1, 1.6), *[ball((rg.uniform(-4, 4), 5.8, rg.uniform(2.8, 7)), .028, (1, 1, 1), 5, 1, 3.) for _ in range(46)]])
def dust(t, t0, c, n=26, R=1.5): e = t - t0; r = np.random.default_rng(3); return [ball(np.array(c) + [np.cos(a) * q, -abs(np.sin(a)) * q * .6 - .3, .10 + .4 * e * r.uniform(.2, 1)], s, rgb('#d8c8c0'), 12) for a, q, s in [(r.uniform(0, 6.3), r.uniform(.6, 1.2) * R * (1 - np.exp(-4 * e)), r.uniform(.08, .20) * sm(0, .1, e) * max(0, 1 - e / 1.1)) for _ in range(n)] if s > .006] if e > 0 else []
def s_floor(t, u): f = w('d', 'floor') + .02; g = np.clip((t - f) / .24, 0, 1) ** 2; return [SKY, GROUND, house(t, g), *dust(t, f + .20, (0, -.6, 1.0))], ((.35, -6.9, 1.55 + .10 * bounce(t, f + .24, .15, 40)), (0, 0, 1.62), 42, .03), night()
def _bar(t):
    o = [box((0, .10, .30), (1.8, .26, .36), WOOD * .8, sub=5), box((0, .06, .68), (1.9, .34, .035), WOOD * 1.3, sub=6), box((0, 1.5, 1.2), (2.2, .05, 1.6), rgb('#5a1a1a'))]; r = np.random.default_rng(8)
    for z in (.95, 1.45): o.append(box((0, 1.35, z), (1.7, .12, .02), WOOD)); [o.append(tube([(x, 1.33, z + .02), (x, 1.33, z + .22), (x, 1.33, z + .27), (x, 1.33, z + .37)], np.array([.055, .055, .02, .02]), [rgb('#3a9a5a'), GOLD, rgb('#c8502a'), rgb('#5a8ad0')][r.integers(4)] * r.uniform(.7, 1.1), 12, E=.12)) for x in np.arange(-1.5, 1.55, .19)]
    o += [tube([(.42, -.10, .715), (.42, -.10, .88)], np.array([.055, .065]), rgb('#ffcf6a'), 18, E=.25), tube([(-.75, .05, .71), (-.75, .05, .95)], .02, GOLD, 8), tube([(-.75, .05, .92), (-.75, .05, 1.10)], np.array([.15, .08]), rgb('#ffd98a'), 18, E=2.2)]; return o
BAR_ = join(_bar(0))
def warm(p=(0, .4, 1.1), k=1.): return [('key', 'AREA', (-1.2, -1.9, 2.1), 70 * k, (1, .78, .52), .9, p), ('wash', 'AREA', (1.6, -1.6, 1.3), 26 * k, (.6, .6, 1), 1.2, p), ('back', 'AREA', (.8, 1.2, 2.3), 34 * k, (1, .4, .3), .8, p), ('l1', 'POINT', (-.75, -.12, 1.0), 9, (1, .8, .45), .1, None), ('l2', 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None)]
def s_nod(t, u):
    a = w('d', 'forgot') if False else w('d', 'man'); g = t - a; h = rot('z', .7 * np.sin(5.2 * g) * sm(.5, .8, g)) @ rot('y', .55 * np.sin(4.1 * g + 1) * sm(.9, 1.2, g)); return [BAR_, folkof('bar', at=(0, .52, .16), hr=h, lh=(-.30, -.34, .56), rh=(.30, -.34, .56), ld=(.4, -.6, 0), rd=(-.4, -.6, 0), brow=.9, sad=1., lid=.95, gaze=(.5 * np.sin(3 * g), .3), smile=0, jaw=.1)], ((.05, -1.85 + .1 * u, 1.22), (0, .4, 1.06), 42, 0), warm(k=.6)
def s_nodok(t, u): k = kick(t); return [BAR_, folkof('bar', at=(0, .52, .16 + .02 * k), hr=rot('x', .42 * k - .05), lh=(-.30, -.34, .56), rh=(.42, -.45, .78 + .05 * k), ld=(.4, -.6, 0), rd=(-.2, -.4, .6), brow=.3, lid=.35, smile=1., jaw=.0)], ((.05, -1.85 + .1 * u, 1.22), (0, .4, 1.06), 42, .04 * np.sin(np.pi * ph(t))), warm(k=1.1)
def s_pluck(t, u):
    bz = np.exp(-max(0, t - NOTE) / .5) * (t >= NOTE) if t < NOTE + .5 else .5; bz = max(bz, min(1, lev('bass', t)) * (t > NOTE)); h = np.array([-.10, -.34, .55]); b = ubass(0, bz, t).at(rot('y', -.03), (0, 0, 0), 1.)
    fg = sm(NOTE - .55, NOTE - .10, t) - sm(NOTE - .03, NOTE + .06, t); x = mix(.26, .085, fg) + (.03 * np.sin(np.pi * ph(t)) if t > NOTE + .2 else 0); folk.SKIN = CAST['bass'][0]; p = np.array([x, -.20, .60]); return [b, *hand(p, (-1, .10, .05), (0, 0, 1), .2), tube([p + [.02, 0, 0], p + [.40, -.05, -.12]], .085, CAST['bass'][2], 20), box((0, 1.6, .8), (3, .05, 2), rgb('#4a0c14'))], ((-.06, -.92 + .12 * u, .72), (.02, 0, .66), 34, -.10), [('key', 'SPOT', (-.9, -1.6, 2.1), 70 * (.45 + .55 * min(1, bz)), (1, .82, .56), .2, (0, 0, .7), 50), ('rim', 'AREA', (.9, .5, 1.3), 10 + 16 * bz, (1, .45, .25), .5, (0, 0, .7)), ('fill', 'AREA', (-1.2, -1.2, .4), 2.5, (.4, .5, 1), .8, (0, 0, .7))]
def s_alone(t, u): # bass alone: everything answers it
    l = min(1.2, lev('bass', t)); g = sm(NOTE + .9, FULL - .1, t); return [*stage_(t, 0, .9 * (1 - g), .9 * l, dk=dict(lid=.95, brow=.9, smile=.3, rh=(.42, -.2, .5), lh=(-.42, -.2, .5), hr=rot('z', -.6)), sk=dict(lid=.95, brow=.9, smile=.3, hr=rot('z', -.8)), bk=dict(rh=(.20, -.42, .47 + .03 * np.sin(np.pi * ph(t))), rd=(-.8, -.3, -.1), sad=.5, smile=.3)), *[note3(1, GOLD).at(rot('y', .3 * np.sin(3 * t + i)), (-1.0 + .24 * i, -.2, .10 + 1.5 * sm(.12 * i, .12 * i + 1.1, t - NOTE - .6)), 1.) for i in range(9)]], (mix(np.array([-.8, -2.9, 1.05]), np.array([-.10, -5.0, 1.25]), u), mix(np.array([-.8, 0, .9]), np.array([-.08, 0, 1.05]), u), 42, 0), [('key', 'SPOT', tuple(BP + [-.4, -3.0, 3.2]), 260 * (.35 + .65 * l), (1, .84, .60), .25, tuple(BP + [0, 0, .7]), 26), ('wash', 'AREA', (0, -2.8, 2.9), 4 + 40 * g * l, (1, .62, .36), 1.8, (0, .2, .6)), ('back', 'AREA', (0, 1.0, 3.0), 6 + 34 * l, (1, .34, .30), 1.6, (0, -.2, .5))]
def s_rise(t, u): e = sm(0, .28, u); return [SKY, GROUND, house(t, (1 - e) + .10 * bounce(t, FULL + .9, .2, 18), .5 * kick(t)), *[note3(1, [GOLD, rgb('#ff6a4a'), rgb('#ff9ac0')][i % 3]).at(rot('y', .3 * np.sin(4 * t + i)), (-1.2 + .30 * i, -1.1, 1.2 + .28 * (i % 3) + .8 * u + .06 * kick(t)), 1.5) for i in range(9)]], ((.25, -7.0 + .4 * u, 1.50), (0, 0, 1.66), 42, .02 * np.sin(np.pi * ph(t))), night(1.1)
def s_full(t, u): return [*stage_(t, 1), notes(t, n=16), crowd(t, 1., up=.05)], ((.30 * np.sin(1.2 * t), -6.7 + .5 * u, 1.62), (-.05, 0, .98), 40, .04 * np.sin(np.pi * ph(t))), lights(.85 + .35 * kick(t), (.2, .0, .7))
def s_singc(t, u): return [*club(), singer(t, SP, 1), drummer(t, DP, 1), kit_(t).at(None, DP), notes(t)], ((SP[0] - .15 + .2 * u, -2.9, 1.18), (SP[0] - .06, 0, 1.05), 42, .06), lights(1, tuple(SP + [0, 0, .9]))
def s_town(t, u):
    o = [SKY, GROUND, house(t, 0, .6 * kick(t))]; ks = ['c1', 'c2', 'c3', 'c4', 'bar']
    for i in range(8): h = .22 * abs(np.sin(np.pi * ph(t) * .5 + .9 * i)); o.append(folkof(ks[i % 5], at=(0, 0, h), rh=(.38, -.10, .98), lh=(-.38, -.10, .98), rd=(.2, 0, 1), ld=(-.2, 0, 1), jaw=.6, smile=1., brow=.7, hr=rot('z', .2 * np.sin(3 * t + i))).at(None, (-1.02 + .29 * i, -2.0 - .42 * (i % 2), 0), .72))
    return o, ((0, -6.4 + .2 * u, 1.25), (0, 0, 1.40), 43, 0), night(1.25)
def s_ovation(t, u): return [*stage_(t, .3, dk=dict(rh=(.36, -.22, .55), lh=(-.36, -.22, .55)), sk=dict(jaw=0, smile=1.)), crowd(t, .4, clap=1)], ((-.05, -6.4 + .2 * u, 1.60), (-.05, 0, .92), 40, 0), lights(1, (.2, 0, .7))
def _roses(t, t0, c): r = np.random.default_rng(4); o = []; [o.append(join([tube([(0, 0, -.16), (0, 0, 0)], .007, rgb('#2f8a48'), 5), ball((0, 0, .025), (.034, .034, .034), rgb('#ff1f3a'), 9, 1, .1)]).at(rot('y', 4 * (e := np.clip(t - t0 - .10 * i, 0, .75)) + i) @ rot('x', 2 * e), np.array(c) + mix(np.array([r.uniform(-.9, .9), -.9, .5]), np.array([r.uniform(-.75, .75), -.55 + r.uniform(-.3, .2), .03 if e >= .75 else 0]), e / .75) + [0, 0, 1.0 * np.sin(np.pi * e / .75)], .85)) for i in range(16)]; return join(o)
def s_bow(t, u):
    a = at['f'][1] - .55; q = np.sin(np.pi * np.clip((t - a - .1) / 1.2, 0, 1)); p = DP + [.10, -1.15, 0]; return [*club(), kit_(t, 0).at(None, DP), folkof('drum', at=(0, 0, 0), lh=(-.44, -.10, .60 + .3 * (1 - q)), rh=(.10 * q + .40 * (1 - q), -.30, .42 + .5 * (1 - q)), ld=(-.8, 0, .4), rd=(-.3, -.5, .5), hr=rot('x', .75 * q), smile=1., jaw=.45 * (1 - q), lid=.35 + .4 * (1 - q), brow=.5).at(rot('x', .30 * q), p), *bassman(t, BP + [.10, .1, 0], 0, .3, .5, rh=(.10, -.44, .62 + .02 * np.sin(20 * t)), lh=(-.06 - .03 * np.sin(20 * t), -.44, .62), rd=(-.6, -.2, .5), ld=(.6, -.2, .5), lid=.7, smile=.4), PLANT.at(None, BP + [-.06, -.72, 0], .75), _roses(t, a - .1, p)], ((-.22, -4.1 + .1 * u, 1.12), (-.24, 0, .90), 42, 0), lights(1, tuple(p + [0, 0, .7]), base=.40)
def s_end(t, u):
    g = t - TF; sp = mix(np.array(BP + [0, 0, .8]), np.array(DP + [0, 0, .8]), sm(2.35, 2.9, g)); sm_ = sm(.5, .9, g) * sm(3.4, 2.9, g); return [*club(), *bassman(t, BP, 1, .12, .0, smile=.15 + .9 * sm_, brow=.4 + .4 * sm_, sad=.8 * (1 - sm_), lid=.6, gaze=(0, 0)), drummer(t, DP, 1), kit_(t).at(None, DP), PLANT.at(None, BP + [-.50, -.45, 0], .85), notes(t, n=8)], ((-.72, -2.45 + .25 * u, 1.05), (-.74, .1, .88), 43, .02 * np.sin(np.pi * ph(t))), lights(1, tuple(sp), base=.42)
_f = [b for b in B if b >= FULL - .03]
_S = [(0, s_open), (at['b'][0] - .08, s_mail), (w('b', 'the', 1) - .05, s_street), (w('b', 'the', 2) - .05, s_locked), (w('b', 'once') - .06, s_week), (at['c'][0] - .06, s_stop), (at['d'][0] - .10, s_fell), (w('d', 'lights') - .10, s_dark), (w('d', 'second') - .20, s_floor), (w('d', 'man') - .10, s_nod), (at['e'][0] - .10, s_pluck), (NOTE + .55, s_alone), (FULL, s_rise), (_f[3], s_nodok), (_f[4], s_full), (_f[6], s_singc), (at['f'][0] - .06, s_town), (w('f', 'they') - .06, s_ovation), (at['f'][1] - .95, s_bow), (TF + .12, s_end)]
q_ = lambda v: round(v * FPS) / FPS
SHOTS = [(q_(a), q_(b), f) for (a, f), b in zip(_S, [x[0] for x in _S[1:]] + [END])]
def shot(t): a, b, f = next((s for s in SHOTS if s[0] <= t + 1e-6 < s[1]), SHOTS[-1]); m, c, l = f(t, (t - a) / (b - a)); return join(m), Cam(*c), l
def main(a):
    fr, out = a[0], a[1]; W_ = int(a[2]) if len(a) > 2 else 720; spp = int(a[3]) if len(a) > 3 else 12; os.makedirs(out, exist_ok=True); F = list(range(*map(int, fr.split('-')))) if '-' in fr else [int(x) for x in fr.split(',')]; S = stage.Stage(W_, W_ * 16 // 9, spp); S.world((.30, .22, .40), .10)
    for f in F:
        p = os.path.join(out, '%04d.jpg' % f)
        if os.path.exists(p): continue
        m, cam, li = shot(f / FPS); [S.light(*q) for q in li]; S.only({q[0] for q in li}); S.set(m.V, m.F, m.C, m.E); L = np.clip(S.shoot(cam, os.path.join(out, '_%d.png' % os.getpid())), 0, 1); cv2.imwrite(p, (L[..., ::-1] * 255 + .5).astype('u1'), [1, 96]); print('@@', f, len(m.V), flush=True)
if __name__ == '__main__': main(sys.argv[1:])
