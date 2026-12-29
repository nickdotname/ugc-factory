"""The shots of "what if AI was never invented?": a man looking for one bar, and what has been under him the whole time."""
import numpy as np
import timeline as T
from kit import *
from network import *
from dinner import MUST
from film import key, Film as One

L, FPS = T.T, 30; G0 = ((-.55, -.70), .95); E0 = dict(at=(1.15, 1.5, lay(1.15, 1.5) - .15), yaw=-.45)
def mouth(t, who):
    for i, w, _g, _x in T.LINES:
        if w == who and i in T.R and L[i][0] - .05 <= t <= L[i][1] + .1:
            r = T.R[i]; k = int(round((t - L[i][0]) * FPS)); return (r['jaw'][k], r['wide'][k]) if 0 <= k < len(r['jaw']) else (0., 0.)
    return 0., 0.
def blink(t, who):
    r = np.random.default_rng(dict(sam=17, old=5)[who]); x, o = 0., 1.
    while x < t + 1: x += r.uniform(*((2.8, 5.) if who == 'old' else (1.8, 3.6))); o = min(o, 1 - np.exp(-((t - x) / (.26 if who == 'old' else .10)) ** 4))
    return o


class Film(One):
    def __init__(s):
        s.fo, s.old, s.sam = Forest(), Elder(), sam(); s.cache = {}; c = lambda k: L[k][0]; e = lambda k: L[k][1]; D = T.DROP; b = T.BARS; q = lambda v: round(v * FPS) / FPS
        s.shots = [(0, s.wide), (c('m1') - .25, s.old1), (c('g2') - .20, s.sam1), (c('m2') - .15, s.old2), (e('m2') + .20, s.bar), (c('g3') - .22, s.sam2), (c('m3') - .15, s.old3), (c('m4') - .25, s.grow), (c('g4') - .30, s.sam3), (c('m5') - .15, s.old4), (c('g5') - .30, s.sam4), (c('m6') - .15, s.old5), (c('g6') - .30, s.sam5), (c('m7') - .35, s.old6), (e('m7') + .25, s.hush), (c('g7') - .35, s.sam6), (c('m8') - .40, s.old7), (e('m8') + .25, s.sam7), (c('m9') - .25, s.old8),
                   (D, s.light), (b[1], s.under), (b[2], s.city), (b[3], s.sea), (b[4], s.stars), (b[5], s.all_), (b[7], s.home)]
        s.shots = [(q(a), q(n), f) for (a, f), n in zip(s.shots, [x[0] for x in s.shots[1:]] + [T.END])]
    def keep(s, k, f):
        if k not in s.cache: s.cache[k] = f()
        return s.cache[k]
    # -- the two of them -------------------------------------------------------------------------------------------------
    UP = (.20, -.34, 1.92)
    def man(s, t, hand=UP, head=(0, 0, 0), lid=.68, brow=.2, sad=.5, gaze=(0, 0), smile=0., at=None, yaw=None, big=1., bars=1, walk=None, other=(-.27, -.12, .92), jaw=0., legs=True, z=None):
        (x, y), yw = G0 if at is None else (at, yaw); yw = yw if yaw is None else yaw; P = np.array([x, y, lay(x, y) if z is None else z]); j, w = mouth(t, 'sam'); j = max(j, jaw); r = rot('z', yw); up = sm(1.2, 1.8, hand[2]); hd = np.asarray(head, float) + [.02 * np.sin(1.3 * t), .035 * j + .012 * np.sin(1.9 * t), .015 * np.sin(1.1 * t)]
        g = s.sam.pose(at=P, yaw=yw, hands=(hand, other), grip=('hold', 'rest'), head=hd, big=big, breathe=np.sin(1.6 * t), walk=walk, legs=legs, face=dict(jaw=j, wide=w, lid=lid * blink(t, 'sam'), low=.3, brow=brow + .2 * j, sad=sad, gaze=gaze, smile=smile, far=big >= 1.3)); a = -.35 * up - 1.0 * (1 - up); return [g, phone(1., bars).at(r @ rot('x', a), P + r @ (np.asarray(hand) + [0, -.09, .09 + .03 * up]), 1.2)]
    def o(s, t, **k): j, w = mouth(t, 'old'); k = {**E0, **k}; k['lid'] = k.get('lid', .52) * blink(t, 'old'); k['jaw'] = max(j, k.get('jaw', 0)); return s.old.pose(t, wide=w, nod=.02 * j + .012 * np.sin(.9 * t), **k)
    @staticmethod
    def rig(key=((-2.0, -3.4, 3.6), 120, (1, .84, .92)), rim=((3.4, 3.6, 3.2), 150, (.65, 1, .25)), at=(0, .4, 1.4), cap=15, ph=((-.35, -1.0, 1.95), 3.), deep=260, world=((.28, .18, .62), .55), extra=(), face=1.):
        ex = list(extra) + [((0, 0, -9), 0, (1, 1, 1), .1)] * (4 - len(extra)); return [('his', 'SPOT', (-.75, -2.7, 2.15), 120 * face, (1, .90, .78), .12, (G0[0][0], G0[0][1], 1.72), 24), ('key', 'AREA', key[0], key[1], key[2], .8, at), ('rim', 'AREA', rim[0], rim[1], rim[2], .8, at), ('cap', 'POINT', (.75, .1, 1.9), cap, (.72, 1, .30), .4, None), ('ph', 'POINT', ph[0], ph[1], (.92, .86, 1), .08, None), ('deep', 'POINT', (0, 8, 3), deep, (.55, .3, 1), .5, None)] + [('x%d' % i, 'POINT', p, e, c, r, None) for i, (p, e, c, r) in enumerate(ex)], world
    CAM = ((-.42, -4.55, 1.02), (.20, .3, 1.92), 63)
    def wide(s, t, u): sw = .10 * np.sin(1.3 * t); return [*s.man(t, hand=(.20 + sw, -.34, 1.92), big=1.42, head=(sw - .55, -.12, 0), gaze=(.14, .12), lid=.8, brow=.3), s.o(t, lid=.35 + .30 * sm(.2, .8, u), gaze=(-.28, -.35), smile=.6), *s.fo.pose(t)], ((s.CAM[0][0] + .05 * u, s.CAM[0][1] + .35 * u, s.CAM[0][2]), s.CAM[1], s.CAM[2]), s.rig()
    def _old(s, t, u, d=2.9, fov=42, side=-.28, up=-.10, push=.18, aim=(0, 0, 0), extra=(), sky=True, more=(), **k): p = np.array(E0['at']) + [-.15, -.45, 1.72]; q = rot('z', E0['yaw'] + side) @ np.array([0, -1., 0]); return [s.o(t, **{**dict(gaze=(-.08, -.14)), **k}), *s.fo.pose(t, sky=sky), *more], (tuple(p + q * (d - push * u) + [0, 0, up]), tuple(p + np.asarray(aim, float)), fov), s.rig(key=(tuple(p + q * 2.4 + [-1.6, -.3, 1.4]), 95, (1, .84, .92)), at=tuple(p), extra=extra, face=0.)
    def _man(s, t, u, d=1.25, fov=36, side=-.40, push=.08, aim=(0, 0, 0), bg=(), **k): p = np.array([G0[0][0], G0[0][1], lay(*G0[0]) + 1.60]); q = rot('z', G0[1] + side) @ np.array([0, -1., 0]); q = unit(q + np.array([.0, -.35, 0])); return [*s.man(t, **{**dict(hand=(.20, -.36, 1.30)), **k}), *(bg or [s.o(t, lid=.5, gaze=(-.3, -.3)), *s.fo.pose(t)])], (tuple(p + q * (d - push * u) + [0, 0, .02]), tuple(p + np.asarray(aim, float)), fov), s.rig(key=(tuple(p + q * 1.7 + [.9, 0, .9]), 34, (1, .84, .90)), rim=(tuple(p + [-1.4, 1.5, 1.2]), 60, (.65, 1, .25)), at=tuple(p), ph=(tuple(p + q * .42 + [.1, 0, -.18]), 1.6), face=0.)
    def old1(s, t, u): return s._old(t, u, lid=.50, brow=.2, smile=.5)
    def sam1(s, t, u): return s._man(t, u, hand=(.16, -.38, 1.40), gaze=(.02, -.12), brow=.3, head=(0, .04, 0))
    def old2(s, t, u): return s._old(t, u, d=2.4, fov=38, lid=.42, smile=.95, tilt=.05 * sm(0, .6, u), brow=.5)
    def bar(s, t, u):
        """The one bar has a hat."""
        p = np.array([-.42, -1.02, 1.52]); g = sm(.15, .6, u); return [phone(1., 0).at(None, p, 2.2), toadstool((0, 0, 0), .045 + .075 * g, 1.6).at(None, p + [-.050, -.045, -.068]), *s.man(t, hand=(.20, -.30, 1.0), gaze=(0, -.3), head=(0, .1, 0)), s.o(t, lid=.5, gaze=(-.3, -.3), smile=.8), *s.fo.pose(t)], ((-.36, -1.62 + .08 * u, 1.60), (-.42, -1.0, 1.53), 38), s.rig(ph=((-.42, -1.35, 1.62), 1.2))
    def sam2(s, t, u): n = sm(.25, .5, u); return s._man(t, u, hand=(.20, -.34, mix(1.40, 1.15, n)), gaze=(.10 * n, -.10 + .22 * n), brow=.35, sad=.4, head=(.05, .05 - .14 * n, 0))
    def old3(s, t, u):
        """While it says so, the threads come up out of the ground and join behind it."""
        r = s.keep('air', lambda: Web(np.random.default_rng(5).uniform([-3.5, 1.2, .3], [5.5, 6.5, 5.2], (150, 3)), 3, .012, 6, .2, far=2.6)); w = r.pose(t, .2 + .9 * u); g = np.clip((3.0 * u * 1.4 - w.V[:, 2] / 2.0) * 2, 0, 1); w.V = w.V * (1, 1, 1); w.V[:, 2] = np.minimum(w.V[:, 2], .2 + 6.5 * u + .05 * np.sin(w.V[:, 0] * 9)); return s._old(t, u, d=3.0, fov=44, push=.3, lid=.50, smile=.4, more=[w])
    # -- cells, roots, cities, this ---------------------------------------------------------------------------------------
    def grow(s, t, u):
        """One set of points the whole time. What joins them changes its name."""
        W = T.R.get('m4', {}).get('words', []); a = L['m4'][0]; at = [a + W[k][1] for k in (1, 3, 5, 7)] if len(W) > 8 else [a + .5 + 1.1 * k for k in range(4)]; on = lambda i: float(sm(at[i] - .30, at[i] + .12, t) * (1 - (sm(at[i + 1] - .30, at[i + 1] + .12, t) if i < 3 else 0)))
        def make():
            r = np.random.default_rng(21); P = []
            while len(P) < 95:
                p = np.array([r.uniform(-2.6, 2.6), r.uniform(-4.4, 4.4)])
                if all(np.linalg.norm(p - q) > .46 for q in P): P.append(p)
            P = np.array(P); P3 = np.concatenate([P, 0 * P[:, :1]], 1); return P3, Web(P3, 3, .035, 3, .10, far=1.5), Web(P3, 3, .060, 7, .30, col=rgb('#c9a0ff'), far=1.5), Web(P3, 3, .050, 9, 0, col=rgb('#ffd98a'), far=1.5, square=True), Web(P3 * 1., 3, .022, 11, 0, col=ACID, far=1.5, square=True), r.uniform(.5, 1.5, (len(P3), 3))
        P, a0, a1, a2, a3, k = s.keep('grow', make); z = [on(i) for i in range(4)]; o = []
        for w, q in ((a0, z[0]), (a1, z[1]), (a2, z[2]), (a3, z[3])): m = w.pose(t, .4 + q, speed=3.); m.V = m.V * (1, 1, 1) + [0, 0, -.6 * (1 - q)]; o.append(m)
        for i, p in enumerate(P):
            b = 1 + .08 * np.sin(3 * t + i); g = z[0]; o.append(ball(p, np.array([.20, .20, .13]) * k[i, 0] ** .4 * b * g + 1e-4, LILA, 16, .6, .25)); o.append(ball(p + [.03, .02, .09 * g], .075 * g + 1e-4, ACID, 10, .4, 1.2))
            g = z[1]; o.append(ball(p, np.array([.13, .13, .09]) * k[i, 1] * g + 1e-4, rgb('#8a5af0'), 10, .5, .12))
            g = z[2]; h = (.18 + .75 * k[i, 2] ** 2 * .6) * g; o.append(box(p + [0, 0, h / 2], (.13 * g + 1e-4, .13 * g + 1e-4, h / 2 + 1e-4), rgb('#3a1ab0'), .6, D=(0, 0, 1)))
            for q in range(3): o.append(box(p + [.0, -.131 * g, h * (.25 + .25 * q)], (.08 * g + 1e-4, .004, .035 * g + 1e-4), rgb('#ffd98a'), .35, 1.8, D=(1, 0, 0)))
            o.append(box(p + [0, 0, h], (.09 * g + 1e-4, .09 * g + 1e-4, .006), rgb('#ffd98a') if i % 3 == 0 else rgb('#6a3cf0'), .4, 1.2 if i % 3 == 0 else .1)); g = z[3]; o.append(box(p + [0, 0, .03], (.15 * g * k[i, 0] ** .3 + 1e-4, .10 * g + 1e-4, .035 * g + 1e-4), DARK, .5, D=(1, 0, 0))); o.append(box(p + [0, 0, .07 * g], (.07 * g + 1e-4, .045 * g + 1e-4, .006), ACID, .35, 1.5 * (.6 + .4 * np.sin(7 * t + i))))
        o.append(box((0, 0, -.34), (9, 9, .05), rgb('#1a0a56'), 1.1, .15, D=(1, .3, 0), sub=30)); v = u; return o, ((.5 * np.sin(.6 * v), -2.3 + .8 * v, 3.1 - .5 * np.sin(np.pi * v)), (0, .25 + .5 * v, 0), 58, .30 - .55 * v), s.rig(key=((-2, -2.5, 3.2), 130, (1, .84, .95)), rim=((3, 3, 2.4), 120, (.6, 1, .3)), at=(0, 0, 0), cap=0, ph=((0, 0, 2.2), 30), face=0.)
    def lean(s, t, a, eyes=0.):
        """The trees have come closer to hear."""
        f = s.fo.pose(t); m = f[1]; V = m.V.copy(); h = np.maximum(V[:, 2], 0); d = V[:, :2] - np.array(G0[0]); n = np.linalg.norm(d, axis=1, keepdims=True); V[:, :2] -= d / np.maximum(n, .5) * np.minimum(h ** 1.5 * .16 * a, np.maximum(n[:, 0] - 1.6, 0) * .75)[:, None]; f[1] = Mesh(V, m.F, m.C, m.D, m.S, m.E); o = []
        if eyes > 0:
            r = np.random.default_rng(4)
            for x, y, R in s.fo.T[:22]:
                z = r.uniform(1.3, 2.4); c = np.array([x, y, z]); q = unit(np.array([*G0[0], 1.6]) + [.3, -1.2, 0] - c); a_ = np.arctan2(q[0], -q[1]); h = z ** 1.5 * .16 * a; c[:2] -= (c[:2] - G0[0]) / max(np.hypot(*(c[:2] - G0[0])), .5) * min(h, max(np.hypot(*(c[:2] - G0[0])) - 1.6, 0) * .75)
                for sg in (-1, 1): e = c + rot('z', a_) @ np.array([sg * R * .42, -R * .86, 0]); o += eye(e, R * .30, a_ + .1 * np.sin(t + x), 0., rgb('#9adf3a'), .55, .4, BONE); u = mix(-.25, .7, eyes * blink(t + x, 'old')); o += lids(e, R * .30, max(u, -.28), -.32, a_, 15, 7, 1.5, rgb('#5a22cc'), DARK)
        return [*f, *o]
    def sam3(s, t, u): return s._man(t, u, d=1.40, fov=40, bg=[*s.lean(t, .8 * sm(0, .8, u), sm(.2, .7, u))], hand=(.20, -.34, 1.10), gaze=(.10, .10), brow=.45, sad=.6, head=(.05, -.08, 0))
    def old4(s, t, u): return s._old(t, u, d=2.5, fov=40, lid=.48, smile=.55, brow=.3, side=-.10, tilt=-.03)
    def sam4(s, t, u): return s._man(t, u, d=1.05, fov=36, hand=(.20, -.34, 1.10), gaze=(.10, .10), brow=.6, sad=1.1, lid=.78, head=(.05, -.06, .05), bg=[s.o(t, lid=.5), *s.lean(t, .8, 1.)])
    def old5(s, t, u): return s._old(t, u, d=2.2, fov=36, lid=.62, smile=.25, brow=.7, tilt=.06 * sm(0, .5, u))
    def mail(s, t, n, grow, c=(-.55, .6, 1.9), sp=(2.2, 1.6, 1.4)):
        """Emails. They have wings, and they are about each other."""
        r = np.random.default_rng(8); o = []
        for i in range(n):
            p = np.asarray(c) + r.uniform(-1, 1, 3) * sp + .12 * np.array([np.sin(1.3 * t + i), np.cos(1.1 * t + 2 * i), np.sin(1.7 * t + 3 * i)]); g = float(sm(i / n, i / n + .25, grow)) * r.uniform(.7, 1.3); f = .5 * np.sin(12 * t + i); Q = rot('z', r.uniform(-.6, .6)) @ rot('x', r.uniform(-.3, .3)); w = np.array([[-.10, 0, .065], [.10, 0, .065], [0, 0, -.01]]); V = [box((0, .004, 0), (.10, .003, .065), BONE, .45, .25, D=(1, 0, 0)), Mesh(np.concatenate([w - [0, .006, 0], w - [0, .005, 0]]), [(0, 2, 1), (3, 4, 5)], LILA, (1, 0, -.6), .35, .2)]
            for sg in (-1, 1): y = np.array([sg * .10, 0, 0]); d = np.array([sg * np.cos(f), -.3 + np.sin(f), .35]); V.append(Mesh(np.array([y + [0, 0, .06], y + [0, 0, -.05], y + d * .20, y + d * .17 + [0, 0, -.12]]), [(0, 1, 2), (1, 3, 2), (0, 2, 1), (1, 2, 3)], mix(LILA, ACID, .5), d, .4, .35))
            o.append(join(V).at(Q, p, g + 1e-3))
        return o
    def sam5(s, t, u): return s._man(t, u, d=1.30, fov=40, hand=(.20, -.34, 1.10), gaze=(.08, .06), brow=.35, sad=1.0, head=(.03, -.02, .05), bg=[*s.mail(t, 26, 1.25 * u), *s.lean(t, .8, 1.)])
    def old6(s, t, u): return s._old(t, u, d=2.3, fov=38, lid=.40, smile=.55, brow=.1, gaze=(-.08 + .1 * sm(0, .3, u), -.14), more=s.mail(t, 10, 1., c=(.6, .2, 2.2), sp=(1.4, .5, .9)))
    def hush(s, t, u): return [*s.man(t, hand=(.20, -.32, 1.0), big=1.42, gaze=(.18, .08), head=(-.52, -.02, 0), lid=.8, brow=.3, sad=1.), s.o(t, lid=.5, gaze=(-.28, -.30), smile=.4), *s.lean(t, .55, 1.), *s.mail(t, 26, 1.2, c=(-.3, 1.0, 3.0 + 1.5 * u), sp=(2.6, 2., 1.2))], ((-.60, -4.45 + .15 * u, 1.10), (.18, .3, 1.88), 62), s.rig()
    def sam6(s, t, u): return s._man(t, u, d=.98, fov=34, push=.10, hand=(.20, -.34, 1.05), gaze=(.08, .08), brow=.5, sad=1.3, head=(.03, -.03, .04), bg=[s.o(t, lid=.5), *s.fo.pose(t, .6)])
    def old7(s, t, u): return s._old(t, u, d=2.35, fov=38, push=.75, lid=.55, smile=.45, brow=.25, low=.2)
    def sam7(s, t, u): return s._man(t, u, d=.92, fov=34, push=.08, hand=(.20, -.34, 1.05), gaze=(.06, .08 - .06 * u), brow=.6, sad=1.2, lid=.72, smile=.25 * u, head=(.03, -.03, .06))
    def old8(s, t, u): q = sm(.35, .75, u); return s._old(t, u, d=2.2, fov=38, lid=.55 - .1 * q, smile=.8, brow=.4, gaze=(-.12 * q, -.14 - .30 * q))
    # -- the song: it is all connected --------------------------------------------------------------------------------------
    def srig(s, p, k, a=(1, .84, .95), c=(.6, 1, .3), e=110): p = np.asarray(p, float); return s.rig(key=(tuple(p + [-2.2, -2.6, 3.0]), e, a), rim=(tuple(p + [3, 4, 3]), e * 1.2, c), at=tuple(p), cap=0, ph=((0, 0, -9), 0), deep=0, face=0., extra=[(tuple(p + [0, 3.2, 1.4]), 40 + 60 * k, (.62, .30, 1), .3), (tuple(p + [0, 8, 2.]), 120 + 100 * k, (.70, 1, .3), .4)], world=((.30, .20, .66), .70))
    def light(s, t, u):
        """From above: it starts at his shoes."""
        k = s.kick(t); w = s.fo.web; R = np.hypot(w.m.V[:, 0] - G0[0][0], w.m.V[:, 1] - G0[0][1]); on = 2.0 * sm(0, -1.2, R - 9.5 * u ** .8) * (1 + .5 * k); f = s.fo.pose(t, on, speed=5, base=.6, peak=2.6); a = 1.1 * u; h = 3.4 + 4.6 * u ** 1.3; return [*s.man(t, hand=(.20, -.32, 1.0), head=(0, .35 - .5 * u, 0), gaze=(0, -.3), brow=.7, big=1.15), s.o(t, lid=.6, gaze=(-.2, .1), smile=1., glow=.8 + .8 * k, puff=k), *f], ((-1.7 - 1.5 * u, -2.2 - 2.0 * u, 3.0 + 3.0 * u), (mix(-.50, .1, u), mix(-.55, .3, u), .5), 54, -.35 * u), s.rig(cap=15 + 18 * k)
    def under(s, t, u):
        """Below the floor: everybody's roots are in everybody's threads."""
        def make():
            r = np.random.default_rng(31); P = np.stack([r.uniform(-3, 3, 420), r.uniform(-2, 24, 420), r.uniform(-2.6, 2.2, 420)], 1); P = P[np.hypot(P[:, 0], P[:, 2]) > .75]; W = Web(P, 3, .020, 3, .22, far=2.6); o = []
            for i in range(46): x, y = r.uniform(-3.4, 3.4), r.uniform(0, 23); q = np.linspace(0, 1, 12); L_ = r.uniform(1.0, 2.9); X = np.stack([x + .5 * np.sin(3 * q + i) * q, y + .5 * np.cos(2.5 * q + i) * q, 2.5 - L_ * q], 1); X[:, 0] += np.sign(x) * .5 * (abs(x) < 1); o.append(tube(X, .15 * (1 - .88 * q), mix(rgb('#6a2ce0'), LILA, r.random() * .6), 8, .7))
            for i in range(40): p = np.array([r.uniform(-3, 3), r.uniform(0, 23), r.uniform(-2.4, 1.8)]); o.append(ball(p + [np.sign(p[0]) * .6, 0, 0], r.uniform(.05, .16) * np.array([1.3, 1, .9]), mix(BONE, rgb('#8a6ad8'), r.random()), 10, .6))
            return W, join(o)
        W, R = s.keep('under', make); k = s.kick(t); y = -1. + 9.5 * u; return [W.pose(t, .8 + .8 * k, speed=8, gap=4.), R, s.fo.dome.at(None, (0, 6, 0), .8)], ((.25 * np.sin(2.1 * t), y, .15 * np.cos(1.7 * t)), (.3 * np.sin(1.3 * t + .5), y + 4, 0), 74, .5 * u - .2), s.srig((0, y + 1, 0), k)
    def city(s, t, u):
        """The same thing with rent."""
        def make():
            r = np.random.default_rng(41); P, o = [], []
            for x in np.arange(-7, 8, 1.4):
                for y in np.arange(-2, 30, 1.4):
                    if abs(x) < .5: P.append((0, y, .03)); continue
                    P.append((x + .7, y + .7, .03)); h = r.uniform(.6, 2.2) + 1.6 * (r.random() < .25) + .15 * abs(x); w = r.uniform(.32, .46); c = [rgb('#3a18b4'), rgb('#5a28d8'), rgb('#2a4ab8'), rgb('#7a3ce8')][r.integers(4)]; o.append(box((x, y, h / 2), (w, w, h / 2), c, .8, .06, sub=2))
                    for zz in np.arange(.3, h - .1, .28):
                        for q in (-.5, 0, .5):
                            if r.random() < .55: o.append(box((x + q * w, y - w - .006, zz), (.055, .005, .075), [rgb('#ffe2a0'), ACID, BONE][r.integers(3)], .35, 1.5, D=(0, 0, 1))); 
                            if r.random() < .4: o.append(box((x - np.sign(x) * (w + .006), y + q * w, zz), (.005, .055, .075), rgb('#ffe2a0'), .35, 1.5, D=(0, 0, 1)))
            o.append(box((0, 14, -.05), (12, 20, .05), rgb('#22107a'), 1., .1, D=(1, .3, 0), sub=36)); return Web(P, 4, .030, 5, 0, far=2.1, square=True), join(o), Web(np.array([(r.uniform(-6, 6), r.uniform(0, 28), r.uniform(2.6, 4.6)) for _ in range(130)]), 3, .014, 6, .12, far=4)
        W, B, A = s.keep('city', make); k = s.kick(t); y = -2.4 + 8.0 * u; b = B; h = b.V[:, 2]; V = b.V.copy(); V[:, 2] = h * (1 + .12 * k * np.sin(b.V[:, 0] * 2 + b.V[:, 1])); V[:, 0] += .10 * np.sin(.8 * b.V[:, 1] + 2 * t) * h; return [W.pose(t, .9 + .8 * k, speed=9, gap=5.), Mesh(V, b.F, b.C, b.D, b.S, b.E * (.8 + .5 * k)), A.pose(t, .5 + .5 * k, speed=6), s.fo.dome, s.fo.stars], ((.3 * np.sin(1.2 * t), y, 2.5 + .3 * np.sin(np.pi * u)), (0, y + 4.2, 1.45), 70, .18 * np.sin(1.7 * t)), s.srig((0, y + 1, 1), k)
    def sea(s, t, u):
        """And under the water, the slow ones."""
        def make(): r = np.random.default_rng(51); return Web(np.stack([r.uniform(-7, 7, 260), r.uniform(-1, 24, 260), r.uniform(-3.2, -.9, 260)], 1), 3, .018, 6, .25, far=3), [(r.uniform(-3.6, 3.6), 2.0 + 1.5 * i, r.uniform(-1.2, 1.6), r.uniform(.5, 1.05), r.uniform(0, 6)) for i in range(11)]
        W, J = s.keep('sea', make); k = s.kick(t); y = -1.5 + 4.6 * u; n = 70; X, Y = np.meshgrid(np.linspace(-9, 9, n), np.linspace(-3, 26, n + 20), indexing='ij'); wv = lambda a, b: .22 * np.sin(.9 * a + 1.7 * t) + .20 * np.sin(1.2 * b - 2.1 * t + .6 * a) + .08 * np.sin(2.9 * a + 2.3 * b + 3 * t); P = np.stack([X, Y, 2.9 + wv(X, Y)], -1).reshape(-1, 3); q = wv(P[:, 0], P[:, 1]); C = mix(rgb('#2a3ad0'), rgb('#8a4cff'), sm(-.3, .3, q)[:, None]); C = mix(C, ACID, (.8 * sm(.26, .42, q))[:, None]); o = [Mesh(P, grid_faces(n, n + 20)[:, ::-1], C, unit(np.stack([1 + 0 * q, .6 * np.cos(1.2 * P[:, 1]), 0 * q], 1)), 1.1, .45)]
        for i, (x, yy, z, R, ph) in enumerate(J):
            pu = .5 + .5 * np.sin(2 * np.pi * (t - T.DROP) / (4 * 60 / 136.77) * 2 + ph); a = np.linspace(0, np.pi / 2, 8)[:, None]; b = np.linspace(0, 2 * np.pi, 24, endpoint=False)[None]; rr = R * (1 - .18 * pu); V = np.stack([rr * np.cos(a) * np.cos(b), rr * np.cos(a) * np.sin(b), R * (.62 + .22 * pu) * np.sin(a) + .05 * np.sin(6 * b) * np.cos(a)], -1).reshape(-1, 3); cc = [LILA, rgb('#7a2cf0'), rgb('#c9ff5a'), BONE][i % 4]; p = np.array([x, yy, z + .5 * u + .12 * pu]); o.append(Mesh(V + p, grid_faces(8, 24, True), cc, unit(V * (1, 1, -.6) + 1e-6), .7, .35 + .3 * k)); tt = np.linspace(0, 1, 9)
            for h in range(9): an = h * .7 + ph; o.append(tube(np.stack([p[0] + rr * .75 * np.cos(an) + .16 * np.sin(5 * tt + 2 * t + h) * tt, p[1] + rr * .75 * np.sin(an) + .1 * np.cos(4 * tt + t) * tt, p[2] - 2.2 * R * tt], 1), .030 * R * (1 - .7 * tt) + .004, mix(cc, ACID, .5), 5, .4, E=.7))
        return [*o, W.pose(t, .9 + .7 * k, speed=6), s.fo.dome.at(rot('x', np.pi), (0, 6, 6))], ((.2 * np.sin(1.3 * t), y, -.1 + .4 * u), (.2 * np.sin(.9 * t), y + 4, .75), 68, .12 * np.sin(1.4 * t)), s.srig((0, y + 1, 0), k, (.7, .8, 1))
    def stars(s, t, u):
        """And over it."""
        def make(): r = np.random.default_rng(61); P = np.stack([r.uniform(-9, 9, 230), r.uniform(3, 26, 230), r.uniform(-9, 10, 230)], 1); return Web(P, 3, .022, 6, .02, far=6), join([ball(p, r.uniform(.05, .16), BONE, 8, .5, 2.5) for p in P]), [(-2.0, 9, 2.6, 1.25, ACID, UV), (2.2, 13, -1.2, 1.9, LILA, rgb('#ff8ad8')), (.6, 18, 5.2, 1.5, BONE, UV2), (-3.4, 16, -3.4, 1.3, rgb('#3fb8d8'), DARK)]
        W, S_, B = s.keep('stars', make); k = s.kick(t); o = []
        for i, (x, y, z, R, c1, c2) in enumerate(B): m = ball((0, 0, 0), R, c1, 34, .9, .30, D=(1, 0, 0)); m.C = mix(np.broadcast_to(c1, m.V.shape), c2, (.5 + .5 * np.sin(m.V[:, 2] * 7 / R + 1.5 * np.sin(m.V[:, 0] * 3 / R + t)))[:, None]); o.append(m.at(rot('x', .3 * i) @ rot('z', .8 * t), (x, y, z))); th = np.linspace(0, 2 * np.pi, 50); i % 2 or o.append(tube(np.stack([x + R * 1.7 * np.cos(th), y + R * .9 * np.sin(th), z + R * .55 * np.cos(th + .4)], 1), .05, BONE, 6, .5, E=1., caps=False))
        G = s.man(t, at=(.0, 0.), yaw=.5, z=0., hand=(.52, -.18, 1.55 + .1 * k), other=(-.52, -.18, 1.50 + .1 * k), head=(0, -.25, .1), brow=.8, smile=.8, walk=1.9 + .4 * np.sin(2 * t)); G = join(G).at(rot('x', .25 * np.sin(1.1 * t)) @ rot('y', .2 * np.sin(1.4 * t)), (.1, 3.4, -.9 + .5 * u)); return [W.pose(t, .8 + .8 * k, speed=8, gap=5), S_, *o, G, s.fo.dome.at(None, (0, 5, 0), 1.0)], ((.2 * np.sin(t), -1.2 + 1.2 * u, .1), (0, 6, .6), 62, .5 * u - .25), s.srig((0, 2.4, .2), k)
    def all_(s, t, u):
        """All of it, at once, and in the middle two of them."""
        k = s.kick(t); v = T.R.get('voc', {}).get('jaw', []); i = int((t - T.DROP) * FPS); j = v[i] if 0 <= i < len(v) else .3 * k; w = np.sin(np.pi * (s.nb(t) + (1 - k))); r = s.keep('air2', lambda: Web(np.concatenate([np.random.default_rng(5).uniform([-7, 1, .3], [7, 14, 11], (260, 3)), [[-.55, -.6, 1.95], [1.1, 1.2, 3.4], [1.15, 1.2, 3.6]]]), 4, .015, 6, .2, far=4.2)); on = 1.6 * (1 + .5 * k); f = s.lean(t, .35 * (1 + .25 * w), 1.); f[2] = s.fo.web.pose(t, on, speed=6, base=.6, peak=2.4); return [*s.man(t, hand=(.22 + .1 * w, -.30, 1.95), big=1.42, head=(-.35, -.14, .10 * w), brow=.7, smile=.9, lid=.8, gaze=(0, .15), other=(-.50, -.2, 1.45 + .12 * w)), s.o(t, lid=.62, smile=1., gaze=(-.1, 0), jaw=j, tilt=.05 * w, puff=k, glow=.9 + .8 * k, brow=.5), *f, r.pose(t, .7 + .8 * k, speed=7)], ((-.55 + 1.0 * np.sin(.5 * u), -3.9 - .9 * u, .85 + .8 * u), (.30, .4, 1.95 + .1 * u), 62, .06 * w), s.rig(cap=18 + 20 * k, extra=[((-1.5, 3, 2.2), 60 * (1 + k), (.62, .3, 1), .3)])
    def home(s, t, u):
        """It was one bar. He holds it up again."""
        tt = t - T.END; q = 1 - sm(.1, .85, u); e = sm(0, .9, u); sw = .10 * np.sin(1.3 * tt); f = s.lean(tt, .35 * q, 0) if 0 else s.fo.pose(tt, 1 + .9 * q); hz = mix(1.92, 1.05, sm(1, .5, u) * sm(0, .25, u)); return [*s.man(tt, hand=(.20 + sw * e, -.34, hz), big=1.42, head=(sw * e - .55, mix(-.12, .02, sm(1, .5, u)), 0), gaze=(.14, .12 * e), lid=.8, brow=.3), s.o(tt, lid=.55 - .20 * e, gaze=(-.28, -.35), smile=.6, glow=1 + .7 * q), *f], ((mix(-.07, s.CAM[0][0], e), mix(-4.8, s.CAM[0][1], e), mix(1.65, s.CAM[0][2], e)), tuple(mix(np.array([.40, .6, 2.15]), np.array(s.CAM[1]), e)), mix(60, s.CAM[2], e)), s.rig(cap=15 + 10 * q)
