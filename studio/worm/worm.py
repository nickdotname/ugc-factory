"""There is a worm in his ear (@retro.vibes.arcade).   worm.py FRAMES|a-b OUTDIR [WIDTH SPP]"""
import json, os, sys
import numpy as np, cv2
from kit import *
import stage
HERE = os.path.dirname(os.path.abspath(__file__)); T = json.load(open(os.path.join(HERE, 'times.json'))); FPS = 24; at, SONG, BACK, END, B = T['at'], T['song'], T['back'], T['end'], np.array(T['beats'])
gv = lambda k, t: T[k][min(len(T[k]) - 1, max(0, int(t * FPS)))]
def jaw(t, *ks): return gv('jaw', t) if any(at[k][0] - .04 <= t <= at[k][1] + .04 for k in ks) else 0.
def sing(t): return gv('sing', t) if SONG <= t < BACK else 0.
def kick(t): b = B[B <= t]; return float(np.exp(-(t - b[-1]) / .14)) if len(b) and t < BACK else 0.
nb = lambda t: int((B <= t).sum())
F1, F2, F3, PINK, LIP, TOOTH = rgb('#a98c78'), rgb('#735a4c'), rgb('#cfa48e'), rgb('#f08aa0'), rgb('#c8505a'), rgb('#f2e6c0')
def flesh(m, s=0., k=1., a=F1, b=F2, c=F3, am=.018):
    V = m.V; n1, n2, n3 = noise(V * k + s, 4.), noise(V * k + 5 + s, 13.), noise(V * k + 9 + s, 34.); N = unit(V - V.mean(0)); m = Mesh(V + N * (am * (n1 + .55 * n2))[:, None], m.F, m.C); C = mix(np.broadcast_to(a, V.shape), b, np.clip(.45 + .7 * n1 + .35 * n2, 0, 1)[:, None]); C = mix(C, c, np.clip(n2 - .15, 0, 1)[:, None]); C[(np.abs(noise(V * k + 21 + s, 3.2)) < .035)] = rgb('#8a4a5a') ; m.C = C * (1 + .22 * n3)[:, None]; return m
def _eye():
    n = 60; b = ball((0, 0, 0), 1, rgb('#fbf3ea'), n); d = np.arccos(np.clip(-b.V[:, 1], -1, 1)); a = np.arctan2(b.V[:, 2], b.V[:, 0]); C = b.C.copy(); e = np.clip((d - .7) / .9, 0, 1); C = mix(C, rgb('#e89a90'), (.7 * e)[:, None]); C[(d > .62) & (np.abs(np.sin(a * 7 + 3 * np.sin(3 * d))) < .10)] = rgb('#d04a4a'); i = d < .60; C[i] = mix(rgb('#8fc23a'), rgb('#2f5a1c'), (.5 + .5 * np.sin(a[i] * 23))[:, None]); C[(d < .64) & (d > .53)] = rgb('#1c2a14'); C[d < .30] = (0.004, .003, .003); b.C = C; return b
EYE = _eye()
def eye(c, r, look=(0, -1, 0), lid=.12, sk=F1):
    l = unit(np.asarray(look, float)); z = np.arctan2(-l[0], -l[1]) * -1; R = rot('z', np.arctan2(l[0], -l[1])) @ rot('x', -np.arcsin(np.clip(l[2], -1, 1))); c = np.asarray(c, float); o = [EYE.at(R, c, r), ball(c + R @ np.array([-.24 * r, -.93 * r, .30 * r]), .13 * r, (1, 1, 1), 6, 1, 2.)]; q = ball((0, 0, 0), 1.10, sk * .95, 18); V = q.V
    for up, k in ((1, lid), (-1, .10)):
        keep = V[:, 2] * up > 1.10 * (1 - 2 * k); F = q.F[keep[q.F].all(1)]; len(F) and o.append(Mesh(V * r + c, F, q.C))
    a = np.linspace(0, 2 * np.pi, 15); o.append(tube(np.stack([c[0] + 1.02 * r * np.cos(a), c[1] + .22 * r + 0 * a, c[2] + 1.02 * r * np.sin(a)], 1), .17 * r, sk * .82, 6)); return o
def mouth(c, w, op, R=None, n=9, smile=.25, lip=LIP):
    """A person's mouth, on somebody who is not one."""
    o = []; u = np.linspace(-1, 1, 15); h = w * (.10 + .75 * op); e = np.sqrt(np.clip(1 - u ** 2, 0, 1)); up = np.stack([u * w, -.10 * w * e, h * .42 * e + smile * w * u ** 2 * .5], 1); lo = np.stack([u * w, -.08 * w * e, -h * .58 * e + smile * w * u ** 2 * .5], 1); G = np.concatenate([up + [0, .05 * w, 0], lo + [0, .05 * w, 0]]); o.append(Mesh(G, grid_faces(2, 15), rgb('#3a0812'))); o.append(ball((0, .06 * w, -h * .34), (w * .52, w * .12, h * .24 + .01 * w), rgb('#d8606c'), 14))
    for P, s in ((up, -1), (lo, 1)):
        o.append(tube(P, .085 * w * (.55 + .45 * e), lip, 8))
        for i in range(n): q = -1 + 2 * (i + .5) / n; q *= .90; z = np.interp(q, u, P[:, 2]); ew = w * .92 / n; hh = w * (.125 - .03 * abs(q)) * (1 + .12 * np.sin(5 * i)); o.append(ball((q * w, -.055 * w * np.sqrt(1 - q * q), z + s * (hh * .72)), (ew, .045 * w, hh), TOOTH * (.86 + .14 * np.sin(3 * i + s)), 8))
    m = join(o); return m.at(R, c)
def ear(r, sk=F3, s=0.):
    """A left ear, facing -y, hole at the origin."""
    a = np.linspace(-.6, 1.62 * np.pi, 26); o = [flesh(tube(np.stack([r * (.62 + .10 * np.sin(a)) * np.cos(a) * -1, -.10 * r + 0 * a, r * (1.0 * np.sin(a) + .10)], 1), r * np.interp(np.linspace(0, 1, 26), [0, .15, .8, 1], [.09, .17, .15, .08]), sk, 10), s, 1.5, sk, sk * .8, sk * 1.1, .004 * r)]; a = np.linspace(.1, 1.35 * np.pi, 16); o.append(tube(np.stack([-r * .36 * np.cos(a), -.07 * r + 0 * a, r * (.62 * np.sin(a) + .10)], 1), r * .10, sk * 1.02, 8)); o += [ball((0, .10 * r, .02 * r), (.62 * r, .14 * r, .98 * r), mix(sk, rgb('#d06a6a'), .35), 18), ball((.10 * r, -.02 * r, -.05 * r), (.22 * r, .08 * r, .28 * r), rgb('#2a0a10'), 14), ball((.02 * r, -.09 * r, -.92 * r), (.27 * r, .13 * r, .28 * r), sk * 1.05, 12), ball((.36 * r, -.10 * r, -.08 * r), (.11 * r, .10 * r, .20 * r), sk, 10)]; return join(o)
EAR = ear(1.)
def worm(t, j, P, r=.05, lid=.2, up=(0, -1, 0)):
    """Along P; his face is at the end."""
    P = spline(P, 34); u = np.linspace(0, 1, 34); R_ = r * (1 + .13 * np.sin(u * 60)) * np.interp(u, [0, .1, .85, 1], [.55, 1, 1.12, .8]); o = [tube(P, R_, mix(rgb('#f29aa6'), rgb('#c85a72'), (.5 + .5 * np.sin(u * 60))[:, None]), 14)]; h = P[-1]; hd = ball(h, r * 1.42, rgb('#f6a4ae'), 18); o.append(hd); [o.extend(eye(h + r * np.array([x * .62, -1.02, .62]), r * .46, (0, -1, .1), lid, rgb('#f29aa6'))) for x in (-1, 1)]; o.append(mouth(h + r * np.array([0, -1.30, -.30]), r * .82, j, None, 7)); return join(o)
def hair(c, n, L, s, col=rgb('#3a2620')):
    r = np.random.default_rng(s); return [tube([np.asarray(c) + q, np.asarray(c) + q * 1 + d * L * .6 + [0, 0, .1 * L], np.asarray(c) + q + d * L], [.006, .005, .002], col, 4) for q, d in [(r.normal(size=3) * [.05, .02, .01], unit(r.normal(size=3) + [0, -.3, .9])) for _ in range(n)]]
_r = np.random.default_rng(11)
DB = flesh(ball((0, 0, 0), (.78, .62, .60), F1, 80), 1., 1.4, am=.035); DH = flesh(ball((0, 0, 0), (.43, .36, .36), F1, 64), 4., 2., am=.018); DEY = [(-.62, .12, .055), (-.42, .40, .075), (.05, .47, .060), (.40, .34, .085), (.62, .05, .060), (-.18, .25, .045), (.25, .18, .050), (-.66, -.18, .05)]; DER = [(-.70, .32, .10, .7), (.70, .26, .12, -.7), (-.30, .52, .08, .2)]
def dad(t, j=0., belly=0., look=(0, -1, .05), p=(0, 0, 0), up=1., worm_=0., blink=0., tilt=0.):
    """A great wide thing, sat like a hill. His nose is an ear. His stomach has something to say too."""
    o = [DB.at(None, (0, 0, .52))]; S_ = lambda x, z: -.62 * np.sqrt(max(.03, 1 - (x / .78) ** 2 - (z / .60) ** 2)); 
    for i, (x, z, r) in enumerate(DEY): o += eye((x, S_(x, z) - .25 * r, .52 + z), r, (.4 * np.sin(1.3 * t + i), -1, .4 * np.sin(1.7 * t + 2 * i)) if not kick(t) else (look[0], -1, .5 * kick(t)), .10 + .8 * (np.sin(2.1 * t + 1.9 * i) > .985), F1)
    for x, z, r, a in DER: o.append(EAR.at(rot('z', a) @ rot('y', .3 * a), (x, S_(x, z) - .02, .52 + z), r))
    o.append(mouth((.02, S_(.02, -.16) - .05, .52 - .16), .50, belly, None, 13, .20)); H = np.array([0, -.20, 1.32 + .02 * np.sin(2 * t) - .05 * kick(t)]); R = rot('z', .10 * np.sin(.8 * t) + look[0] * .5) @ rot('y', tilt + .10 * np.sin(np.pi * nb(t)) * (kick(t) > 0)); h = [DH, *eye((-.20, -.27, .15), .125, look, .16 + blink, F1), *eye((.20, -.27, .15), .125, look, .22 + blink, F1), *eye((0, -.24, .33), .065, look, .1, F1), *eye((-.37, -.14, .10), .06, look, .2, F1), *eye((.38, -.14, .02), .05, look, .2, F1), EAR.at(rot('x', -.1), (0, -.385, -.005), .115), mouth((0, -.30 - .03 * j, -.19 - .05 * j), .27, j, None, 11, .30), *hair((0, 0, .36), 26, .16, 2)]; [h.append(EAR.at(rot('z', x * .55) @ np.diag([x, 1., 1]), (x * .47, -.02, -.05), .19)) for x in (-1, 1)]
    if worm_ > 0: e = np.array([.45, -.10, -.06]); h.append(worm(t, max(sing(t), .6 * worm_ * abs(np.sin(9 * t))), [e, e + [.06 * worm_, -.10 * worm_, 0], e + [.14 * worm_, -.16 * worm_, .06 * worm_], e + [.17 * worm_, -.24 * worm_, .15 * worm_ + .02 * np.sin(9 * t)]], .034))
    o.append(flesh(tube([(0, -.05, .85), (0, -.12, 1.10)], [.38, .27], F1, 30), 2., 2.)); o.append(join(h).at(R, H)); [o.append(join([flesh(tube(spline([(x * .66, -.12, .60), (x * .92, -.35, .42), (x * .70, -.62, .16)], 12), np.linspace(.10, .055, 12), F1, 12), 3., 2., am=.006), ball((x * .68, -.66, .12), (.075, .08, .05), F3, 12), *[tube([(x * .68 + .035 * (i - 1.5), -.70, .11), (x * .68 + .045 * (i - 1.5), -.80, .09), (x * .68 + .048 * (i - 1.5), -.85, .05)], [.020, .017, .010], F3, 7) for i in range(4)]])) for x in (-1, 1)]; return join(o).at(None, p, up)
SBODY = flesh(ball((0, 0, 0), (.27, .24, .33), F1, 56), 7., 2.6, am=.016); SHEAD = flesh(ball((0, 0, 0), (.150, .150, .19), F1, 46), 8., 3., am=.008)
def son(t, j=0., p=(0, 0, 0), look=(0, -1, 0), wm=1., yaw=0., big=1., hands=0., blink=0.):
    """All neck, and two very good ears. The worm lives in the one on the right."""
    k = kick(t); o = [SBODY.at(None, (0, 0, .95 + .02 * k))]
    for x in (-1, 1):
        o.append(flesh(tube(spline([(x * .12, 0, .72), (x * .15, -.04, .40), (x * .13, 0, .05)], 14), np.interp(np.linspace(0, 1, 14), [0, .5, .6, 1], [.085, .058, .062, .042]), F3, 12), 6., 3., F3, F1, F3 * 1.1, .005)); o.append(join([ball((x * .13, -.05, .04), (.055, .11, .04), F3, 12), *[ball((x * .13 + .024 * (i - 1.5), -.155, .03), (.014, .024, .018), F3 * 1.05, 7) for i in range(4)]])); a = np.array([x * .24, -.02, 1.10]); q = a + [x * .13, -.06, -.34 + .30 * hands]; e = a + [x * (.10 + .06 * hands), -.12, -.62 + 1.0 * hands]; o.append(flesh(tube(spline([a, q, e], 14), np.linspace(.050, .030, 14), F3, 10), 4., 3., F3, F1, F3 * 1.1, .003)); [o.append(tube([e + [.018 * (i - 1.5), 0, 0], e + [.026 * (i - 1.5), -.03, (-.07 if hands < .5 else .07)], e + [.030 * (i - 1.5), -.04, (-.12 if hands < .5 else .13)]], [.014, .012, .008], F3, 6)) for i in range(4)]
    for i, (x, z, r) in enumerate(((-.12, .10, .045), (.11, .16, .038), (.02, -.02, .055), (-.16, -.10, .035), (.15, -.06, .042))): o += eye((x, -.24 * np.sqrt(1 - (x / .27) ** 2 - (z / .33) ** 2) - .3 * r, .95 + z), r, (.4 * np.sin(1.1 * t + i), -1, .3 * np.sin(1.6 * t + i)), .1, F1)
    o.append(mouth((0, -.235, .80), .10, sing(t) * .9, None, 7)); N = spline([(0, 0, 1.22), (.05 * np.sin(1.2 * t), -.03, 1.48), (0, -.05, 1.74)], 14); o.append(flesh(tube(N, np.interp(np.linspace(0, 1, 14), [0, .4, 1], [.13, .072, .080]), F1, 16), 5., 3., am=.007)); H = np.array([0, -.07, 1.86 - .03 * k]); R = rot('z', yaw + .08 * np.sin(1.1 * t)) @ rot('y', .10 * np.sin(1.4 * t) + .16 * np.sin(np.pi * nb(t)) * (k > 0)); h = [SHEAD]
    for i, (x, z, r) in enumerate(((-.062, .045, .060), (.066, .055, .068), (0, .150, .045))): h += eye((x, -.128, z), r, look, .16 + blink, F1)
    h.append(mouth((0, -.150, -.085 - .02 * j), .088, j, None, 6, .05)); h += hair((0, 0, .18), 9, .12, 6)
    h.append(EAR.at(rot('z', -.45) @ np.diag([-1., 1, 1]), (-.235, .02, .02), .22)); E = np.array([.245, .01, .02]); h.append(EAR.at(rot('z', .35), E, .27 + .012 * k))
    if wm > 0: s = np.sin(5.5 * t); h.append(worm(t, max(sing(t), .55 * abs(np.sin(8 * t)) * (t > at['b'][1])), [E + [.02, .04, 0], E + [.05 * wm, -.07 * wm, -.02], E + [.13 * wm, -.13 * wm, .02 + .02 * s], E + [.17 * wm, -.19 * wm, .11 * wm + .02 * s]], .030))
    o.append(join(h).at(R, H, big)); return join(o).at(None, p)
# ---- a nice day in a park that is not right -----------------------------------------------------------------------------------
def _tree(x, y, s, c, face=False):
    r = np.random.default_rng(int(97 * (x + 9) + 31 * (y + 9))); o = [tube(spline([(0, 0, 0), (.08, 0, .8), (0, 0, 1.6)], 8), np.linspace(.20, .11, 8), rgb('#8a4a2c'), 10)]; [o.append(ball((r.uniform(-.55, .55), r.uniform(-.4, .4), 1.75 + r.uniform(-.25, .6)), r.uniform(.28, .46), c * r.uniform(.85, 1.15), 14)) for _ in range(9)]; return join(o).at(None, (x, y, 0), s)
def _park():
    o = []; g = np.meshgrid(np.linspace(-9, 9, 73), np.linspace(-4, 13, 69), indexing='ij'); X = np.stack([g[0], g[1], 0 * g[0]], -1).reshape(-1, 3); k = (np.floor(X[:, 0] / .75 + 50) + np.floor(X[:, 1] / .75 + 50)) % 2; C = np.where(k[:, None] > 0, rgb('#ff9ad2'), rgb('#ffe6f2')); C[X[:, 1] > 4.4] = rgb('#5fd83a'); o.append(Mesh(X, grid_faces(73, 69), C)); r = np.random.default_rng(5); cs = [rgb('#ff8a2a'), rgb('#ff4fb4'), rgb('#36c83e'), rgb('#ff74c8'), rgb('#ffb82a')]
    for i, (x, y) in enumerate(((-3.6, 4.2), (-1.9, 5.4), (0.2, 6.2), (2.1, 5.1), (3.9, 4.4), (-5.4, 6.4), (5.6, 6.2), (1.1, 8.4), (-3.4, 8.2))): o.append(_tree(x, y, r.uniform(1.0, 1.5), cs[i % 5]))
    for i, a in enumerate(np.linspace(0, 1, 30)): o.append(ball((-5 + 10 * a, 3.6, 3.05 - 1.1 * abs(np.sin(3 * np.pi * a))), .075, [rgb('#ffe63a'), rgb('#40e8ff'), rgb('#ff5ab8'), rgb('#7aff5a')][i % 4], 8, 1, 2.2))
    for x in np.linspace(-5, 5, 4): o.append(tube([(x, 3.6, 0), (x, 3.6, 3.05)], .05, rgb('#fff0f8'), 8))
    for i in range(12): o.append(box((3.0 + .18 * i, 3.0 + .10 * i, .10 + .17 * i), (.62, .11, .09), [rgb('#58d8ff'), rgb('#ff9ae0')][i % 2]))
    for i in range(26): x, y, q = r.uniform(-5, 5), r.uniform(1.6, 4.2), r.uniform(.3, .75); o += [tube([(x, y, 0), (x, y, q)], .02, rgb('#2f9a3a'), 5), ball((x, y, q), .10, cs[i % 5], 9), ball((x, y - .09, q), .045, rgb('#fff06a'), 7)]
    for i, (x, y) in enumerate(((-1.4, 2.6), (1.5, 2.9), (-2.7, 3.0), (2.5, 2.4))): h = .55 + .25 * (i % 2); o += [tube([(x, y, 0), (x, y, h)], [.14, .10], rgb('#fff2dc'), 12), tube([(x, y, h - .04), (x, y, h + .10), (x, y, h + .30), (x, y, h + .36)], np.array([.42, .40, .22, .04]), [rgb('#ff3a5a'), rgb('#a04aff')][i % 2], 18), *[ball((x + .27 * np.cos(a), y - .22 * abs(np.sin(a)) - .06, h + .16), .055, rgb('#ffffff'), 7) for a in np.linspace(.3, 2.8, 4)]]
    for x in (-1, 1): [o.append(tube([(x * 2.3, y, 0), (x * 2.3, y, .72)], .035, rgb('#fff'if False else '#f4f4ff'), 6)) for y in np.arange(-1.5, 3.5, .5)]; o.append(tube([(x * 2.3, -1.7, .72), (x * 2.3, 3.2, .72)], .045, rgb('#e8f0ff'), 8))
    A, Z = np.meshgrid(np.linspace(-1.5, 1.5, 90), np.linspace(-.08, .9, 56), indexing='ij'); V = np.stack([40 * np.sin(A), 40 * np.cos(A) - 6, 34 * Z], -1).reshape(-1, 3); n = noise(V * [.055, .055, .12], 2.) + .5 * noise(V * [.055, .055, .12], 5.) + .25 * noise(V * [.05, .05, .1], 11.); C = mix(rgb('#9fe0ff'), rgb('#1f7cf0'), sm(0, 26, V[:, 2])[:, None]); C = mix(C, np.ones(3), sm(.05, .42, n)[:, None]); o.append(Mesh(V, grid_faces(90, 56), C, E=.95)); return join(o)
PARK = _park()
def singers(t): # the balloons have mouths now
    o = []; s = sing(t); [o.append(mouth((x, y, 1.75 * q), .46, s * (.7 + .3 * (i % 2)), rot('y', .12 * np.sin(np.pi * nb(t) + i)), 9)) for i, (x, y, q) in enumerate(((-3.6, 3.45, 1.25), (-1.9, 4.62, 1.3), (2.1, 4.3, 1.25), (3.9, 3.6, 1.3), (.2, 5.4, 1.35)))]; [o.extend(eye((x + e * .3, y + .02, 1.75 * q + .42), .15, (0, -1, 0), .15, rgb('#ff8ac8'))) for x, y, q in ((-3.6, 3.45, 1.25), (-1.9, 4.62, 1.3), (2.1, 4.3, 1.25), (3.9, 3.6, 1.3)) for e in (-1, 1)]; return o
# ---- in the ear ------------------------------------------------------------------------------------------------------------
def _canal():
    a = np.linspace(0, 2 * np.pi, 64, endpoint=False); Y = np.linspace(-2.6, 1.5, 90); V = []
    for y in Y: R = .95 + .10 * np.sin(5 * y) + .28 * sm(.2, -2.6, y); V.append(np.stack([R * np.cos(a), np.full(64, y), .95 + R * np.sin(a) * 1.05], 1))
    V = np.concatenate(V); n = noise(V, 2.2) + .6 * noise(V, 6.); c = V - [0, 0, .95]; c[:, 1] = 0; V = V + unit(c) * (.055 * n)[:, None]; C = mix(rgb('#e8788a'), rgb('#8a2438'), np.clip(.5 + .55 * n, 0, 1)[:, None]); C = mix(C, rgb('#e0a83a'), np.clip(noise(V, 3.1, 7.) - .25, 0, 1)[:, None]); o = [Mesh(V, grid_faces(90, 64, True)[:, ::-1], C)]; r = np.random.default_rng(3)
    for i in range(46): q = r.uniform(0, 2 * np.pi); y = r.uniform(-2., 1.2); p = np.array([1.0 * np.cos(q), y, .95 + 1.03 * np.sin(q)]); d = np.array([-np.cos(q), -.5, -np.sin(q)]); L = r.uniform(.15, .34); o.append(tube([p, p + d * L * .6, p + d * L + [0, 0, -.05]], [.012, .009, .002], rgb('#3a1c14'), 4))
    for x, y, h in ((-.62, .10, .30), (.62, .05, .34), (-.74, -.55, .22), (.74, -.60, .24), (-.45, .62, .20), (.47, .60, .24)): z = .95 - np.sqrt(max(0, 1 - x * x)) * 1.0 + .05; o += [tube([(x, y, z - .05), (x, y, z + h * .7), (x + .01, y, z + h)], [.085, .070, .045], rgb('#e8b030'), 10, E=.10), ball((x, y, z + h + .07), (.032, .032, .065), rgb('#ffd860'), 8, 1, 9.)]
    o.append(tube([(0, .05, -.16), (0, .05, .02)], [.50, .44], rgb('#d89a28'), 26)); return join(o)
CANAL = _canal()
def drumskin(t): # the ear drum: it is a drum
    k = max(kick(t), gv('drum', t)); r = np.linspace(0, 1, 16); a = np.linspace(0, 2 * np.pi, 48, endpoint=False); V = np.concatenate([np.stack([q * .92 * np.cos(a), np.full(48, 1.12 - .20 * k * np.cos(q * np.pi / 2) + .03 * np.sin(14 * q - 40 * t) * k), .95 + q * .95 * np.sin(a)], 1) for q in r]); C = mix(rgb('#ffe6d8'), rgb('#e88a92'), np.repeat(r ** 2, 48)[:, None]); C[np.abs(noise(V, 4.5)) < .05] = rgb('#c8404e'); return [Mesh(V, grid_faces(16, 48, True), C, E=.05 + .03 * k), tube([(.95 * np.cos(q), 1.10, .95 + .98 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 40)], .055, rgb('#ffc83a'), 10)]
class Cam:
    def __init__(s, eye, at, fov, roll=0.): e, a = np.asarray(eye, float), np.asarray(at, float); f = unit(a - e); r = unit(np.cross(f, [0, 0, 1])); u = np.cross(r, f); c, q = np.cos(roll), np.sin(roll); s.eye, s.fov, s.R = e, fov, np.stack([r * c + u * q, u * c - r * q, f])
def sun(f): f = np.asarray(f, float); return [('key', 'AREA', tuple(f + [-1.6, -2.6, 2.2]), 96, (1, .97, .90), 1.0, tuple(f)), ('fill', 'AREA', tuple(f + [2.4, -2.0, .4]), 26, (.75, .88, 1), 1.6, tuple(f)), ('rim', 'AREA', tuple(f + [1.2, 2.0, 1.6]), 70, (1, .72, .9), 1.2, tuple(f)), ('far', 'AREA', (0, 1.5, 5.5), 250, (1, 1, 1), 5., (0, 4.5, 0)), ('w1', 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None)]
def gig(t): k = kick(t); c = [(1, .3, .5), (1, .75, .25), (.5, .4, 1), (.3, .9, .8)][nb(t) // 6 % 4]; k *= .22; return [('key', 'AREA', (-.4, -1.7, 1.5), 20, (1, .85, .7), .4, (0, 0, .7)), ('fill', 'AREA', (.6, -1.2, .4), 7 + 9 * k, c, .4, (0, 0, .7)), ('rim', 'POINT', (0, .7, 1.5), 8 + 15 * k, c, .15, None), ('far', 'POINT', (0, -2.2, 1.0), 14, (1, .5, .5), .3, None), ('w1', 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None)]
DP, SP = (-.36, 0, 0), (.60, .35, 0); hw = lambda t: np.array([.02 * np.sin(1.7 * t), 0, .015 * np.sin(2.3 * t)])
# ---- the shots ---------------------------------------------------------------------------------------------------------------
def a_(t, u): return [PARK, dad(t, jaw(t, 'a'), 0, (.05, -1, -.02), DP), son(t, 0, SP, (0, -1, -.05), 0)], ((.02, -3.65 + .2 * u, 1.42), (.08, 0, 1.14), 44), sun((0, 0, 1.2))
def b_(t, u): return [PARK, dad(t, jaw(t, 'b'), 0, (.7, -1, .25), DP), son(t, 0, SP, (-.4, -1, -.1), sm(.35, .75, u), -.25)], ((.42, -2.1 + .15 * u, 1.72), (.36, 0, 1.62), 42, .04), sun((.3, 0, 1.6))
def c_(t, u): return [PARK, son(t, jaw(t, 'c'), SP, (0, -1, 0), 1, .05)], ((SP[0] + .10, -.98 + .06 * u, 1.90), (SP[0] + .07, .3, 1.90), 38, -.04), sun((SP[0], .3, 1.9))
def d_(t, u): return [PARK, dad(t, jaw(t, 'd'), 0, (.25, -1, .0), DP)], ((DP[0] + .12, -2.05 + .1 * u, 1.28), (DP[0], 0, 1.24), 42, .05), sun((DP[0], 0, 1.3))
def e_(t, u): return [PARK, son(t, jaw(t, 'e'), SP, (0, -1, .25), 1, 0, 1, 0), dad(t, 0, 0, (.8, -1, .3), DP)], ((SP[0] - .05, -2.7 + .25 * u, .95), (SP[0] - .08, .2, 1.30), 46, 0), sun((SP[0], .2, 1.5))
def f_(t, u): return [PARK, dad(t, jaw(t, 'f'), 0, (1.2, -.6, .1), (-.30 + .16 * sm(.2, .8, u), .10, .10), 1.08, tilt=.22 * sm(.1, .7, u)), son(t, 0, SP, (-.3, -1, 0), 1, -.35)], ((.36, -2.5 + .3 * sm(.3, 1, u), 1.72), (.30, .1, 1.62), 42, .06), sun((.4, .1, 1.7))
def z_(t, u): e = sm(0, 1, u) ** 1.6; Q = np.array([SP[0] + .235, .20, 1.885]); return [PARK, son(t, 0, SP, (0, -1, 0), 0, -.35)], (tuple(mix(Q + [.10, -1.0, .03], Q + [.03, -.10, .0], e)), tuple(Q), 40), sun(tuple(Q))
def gigset(t): s = np.sin(np.pi * nb(t)); h = np.array([.10 * np.sin(4.2 * t), -.12, .86 + .05 * np.sin(8.4 * t)]); w = worm(t, sing(t), [(.05, .12, -.02), (.16 * np.sin(4.2 * t + 1), .16, .28), (-.12 * np.sin(4.2 * t), .06, .58), h], .115, .22); return [CANAL, *drumskin(t), w, tube([h + [.10, -.40, -.40], h + [.06, -.34, -.12]], .016, rgb('#c8c0c8'), 8), ball(h + [.055, -.32, -.09], .042, rgb('#4a4650'), 10)]
def g1(t, u): return gigset(t), ((.10 * np.sin(t), -2.35 + .35 * u, .92), (0, 0, .78), 46, .05 * np.sin(3 * t)), gig(t)
def g2(t, u): return gigset(t), ((.10 * np.sin(4.2 * t) - .12, -1.30 + .1 * u, .84), (.10 * np.sin(4.2 * t), 0, .86), 40, -.10), gig(t)
def g3(t, u): return [CANAL, *drumskin(t)], ((.25, -.55 + .2 * u, .70), (0, 1.1, .95), 60, .12), gig(t)
def p1(t, u): return [PARK, *singers(t), dad(t, sing(t), sing(t), (.1, -1, .2), DP), son(t, sing(t), SP, (0, -1, .1), 1, 0, 1, sm(0, .3, u))], ((.05, -3.8 + .3 * u, 1.38), (.08, 0, 1.20), 46, .06 * np.sin(np.pi * nb(t))), sun((0, 0, 1.2))
def p2(t, u): return [PARK, dad(t, .1, .55 + .25 * np.sin(5 * t), (0, -1, .0), DP)], ((DP[0], -1.75 + .1 * u, .52), (DP[0], 0, .50), 44, .05), sun((DP[0], 0, .7))
def p3(t, u): return [PARK, *singers(t)], ((-1.6 + 2.6 * u, -2.6, 1.6), (-1.1 + 2.0 * u, 4.4, 2.35), 44, .05), sun((0, 2.5, 2.2))
def h_(t, u): return [PARK, dad(t, jaw(t, 'g'), 0, (.05, -1, -.02), DP, blink=.35 * (u < .5)), son(t, 0, SP, (0, -1, 0), 1)], ((-.20, -2.35 + .1 * u, 1.36), (-.18, 0, 1.30), 42, 0), sun((-.2, 0, 1.3))
def i_(t, u): return [PARK, dad(t, jaw(t, 'h'), 0, (1.4, -.5, .1), (-.18, .10, .10), 1.08, tilt=.22), son(t, 0, SP, (-.5, -1, 0), 1, -.35)], ((.40, -2.1, 1.76), (.34, .1, 1.66), 42, .05), sun((.4, .1, 1.7))
def w_(t, u): j = jaw(t, 'i'); m = son(t, 0, SP, (.6, -1, 0), 0, -.3); E = np.array([SP[0] + .235, .22, 1.89]); return [PARK, m, worm(t, j, [E + [0, .03, 0], E + [.02, -.10, -.01], E + [.03, -.18, .02], E + [.02, -.26, .06]], .034, .30)], ((E[0] + .05, -.72 + .05 * u, 1.96), (E[0] + .01, .1, 1.94), 34, .03), sun(tuple(E))
def k_(t, u): e = at['j'][1]; return [PARK, dad(t, .25 * (t > e), 0, (.0 + .8 * (t > at['j'][0] + .5), -1, .0), DP, worm_=sm(at['j'][0] + .75, at['j'][0] + 1.35, t)), son(t, jaw(t, 'j'), SP, (-.9, -1, -.25), 1, -.2)], ((.05, -3.3 + .3 * u, 1.50), (.04, 0, 1.36), 43, 0), sun((0, 0, 1.4))
q_ = lambda v: round(v * FPS) / FPS; bt = lambda i: B[min(i, len(B) - 1)]
_S = [(0, a_), (at['b'][0] - .10, b_), (at['c'][0] - .15, c_), (at['d'][0] - .12, d_), (at['e'][0] - .15, e_), (at['f'][0] - .15, f_), (SONG - .50, z_), (SONG, g1), (bt(3), g2), (bt(5), p2), (bt(7), p1), (bt(9), g3), (bt(10), p3), (bt(12), g2), (bt(14), p1), (BACK, h_), (at['h'][0] - .15, i_), (at['i'][0] - .15, w_), (at['j'][0] - .30, k_)]
SHOTS = [(q_(a), q_(b), f) for (a, f), b in zip(_S, [x[0] for x in _S[1:]] + [END])]
def shot(t): a, b, f = next((s for s in SHOTS if s[0] <= t + 1e-6 < s[1]), SHOTS[-1]); m, c, l = f(t, (t - a) / (b - a)); c = Cam(np.array(c[0]) + hw(t), *c[1:]); return join(m), c, l
def main(a):
    fr, out = a[0], a[1]; W_ = int(a[2]) if len(a) > 2 else 324; spp = int(a[3]) if len(a) > 3 else 10; os.makedirs(out, exist_ok=True); F = list(range(*map(int, fr.split('-')))) if '-' in fr else [int(x) for x in fr.split(',')]; S = stage.Stage(W_, W_ * 16 // 9, spp); S.world((.55, .72, 1.), .55)
    for f in F:
        p = os.path.join(out, '%04d.jpg' % f)
        if os.path.exists(p): continue
        t = f / FPS; m, cam, li = shot(t); [S.light(*q) for q in li]; S.only({q[0] for q in li}); g = any(s[2] in (g1, g2, g3) for s in SHOTS if s[0] <= t + 1e-6 < s[1]); S.world((.55, .72, 1.) if not g else (.4, .08, .1), .34 if not g else .12); S.set(m.V, m.F, m.C, m.E); L = np.clip(S.shoot(cam, os.path.join(out, '_%d.png' % os.getpid())), 0, 1); cv2.imwrite(p, (L[..., ::-1] * 255 + .5).astype('u1'), [1, 95]); print('@@', f, len(m.V), flush=True)
if __name__ == '__main__': main(sys.argv[1:])
