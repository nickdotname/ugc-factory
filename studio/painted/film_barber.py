"""The shots of "tripping at the barber. my reflection has questions." """
import numpy as np
import timeline as T
from kit import *
from barber import *
from place import warp
from film import key, Film as One

L, FPS = T.T, 30; LOWR = -.36; BAR = ((.70, -.36), -2.2)
def mouth(t, who):
    for i, w, _g, _x in T.LINES:
        if w == who and i in T.R and L[i][0] - .05 <= t <= L[i][1] + .1:
            r = T.R[i]; k = int(round((t - L[i][0]) * FPS)); return (r['jaw'][k], r['wide'][k]) if 0 <= k < len(r['jaw']) else (0., 0.)
    return 0., 0.
def blink(t, who):
    r = np.random.default_rng(dict(guy=11, me=4, barber=8)[who]); x, o = 0., 1.
    while x < t + 1: x += r.uniform(*((3.4, 6.) if who == 'me' else (1.5, 3.2))); o = min(o, 1 - np.exp(-((t - x) / (.20 if who == 'me' else .11)) ** 4))
    return o


class Film(One):
    def __init__(s):
        s.him, s.bar = cast(); s.gran = family()['gran']; s.shop = Shop(); s.ch = chair(); s.SK = None; c = lambda k: L[k][0]; e = lambda k: L[k][1]; D = T.DROP; b = T.BARS; q = lambda v: round(v * FPS) / FPS; s.inside = somebody(s.gran)
        s.static = join([s.shop.room, s.shop.front, s.shop.desk, s.shop.frame]); s.mir = join([flip(s.shop.room), flip(s.shop.desk)]); s.back_ = join([s.shop.room])
        s.shots = [(0, s.wide), (c('g1') - .20, s.him1), (c('r1') - .22, s.me1), (c('b2') - .30, s.bar1), (c('r2') - .15, s.me2), (c('g2') - .32, s.him2), (c('b3') - .12, s.bar2), (c('r3') - .15, s.me3), (c('g3') - .40, s.him3), (c('b5') - .12, s.bar3), (c('r4') - .70, s.me4), (c('g4') - .48, s.him4), (c('b6') - .14, s.bar4), (e('b6') + .22, s.hush), (c('b7') - .22, s.spin), (c('g5') - .45, s.him5), (c('b8') - .12, s.bar5),
                   (c('r5') - .30, s.me5), (D, s.open), (b[1], s.tunnel), (b[2], s.land), (b[3], s.dawn), (b[4], s.sing), (b[6], s.no), (b[7], s.home)]
        s.shots = [(q(a), q(n), f) for (a, f), n in zip(s.shots, [x[0] for x in s.shots[1:]] + [T.END])]
    def grow(s, t): return .10 + 1.0 * sm(3, 36, t)             # in the mirror the haircut goes the other way
    # -- people ----------------------------------------------------------------------------------------------------------
    def head(s, t, who, at, yaw, h=(0, 0, 0), lid=.62, brow=0., sad=.4, gaze=(0, 0), smile=.1, jaw=0., big=1., hair=None, capeon=True, arms=None, lean=0., low=.3, wind=1.):
        """Him in his cape, on this side (guy) or on the other (me)."""
        j, w = mouth(t, who); j = max(j, jaw); hd = np.asarray(h, float) + ([.02 * np.sin(1.3 * t), .035 * j + .012 * np.sin(1.9 * t), .015 * np.sin(1.1 * t)] if who == 'guy' else [.012 * np.sin(.7 * t), .03 * j, .008 * np.sin(.6 * t)]); hands, grip = arms or (((.20, -.40, .98), (-.20, -.40, .98)), ('rest', 'rest')); m = s.him.pose(at=(0, 0, LOWR), yaw=0., legs=False, head=hd, big=big, lean=lean, breathe=np.sin((1.6 if who == 'guy' else .9) * t), hands=hands, grip=grip, face=dict(jaw=j, wide=w, lid=lid * blink(t, who), low=low, brow=brow + .2 * j, sad=sad, gaze=gaze, smile=smile)); o = [m]
        if capeon: o.append(cape(t))
        if hair is not None:
            nk = np.array([0, 0, 1.46 + LOWR + .008 * np.sin((1.6 if who == 'guy' else .9) * t) + .02]) + np.array([0, -1, 0]) * lean * .5; R = rot('z', hd[0]) @ rot('x', hd[1]) @ rot('y', hd[2]); g = strands(hair, t, wind=wind); o.append(g.at(None, (0, -.12, 1.0)).at(R, nk + [0, .012, .035], s.him.K * big))
        return join(o).at(rot('z', yaw), at)
    def guy(s, t, **k): return s.head(t, 'guy', (0, 0, 0), np.pi, **k)
    def me(s, t, y=2 * YM, x=0., yaw=0., **k): k = {**dict(lid=.60, sad=.25, smile=.35, hair=s.grow(t)), **k}; return s.head(t, 'me', (x, y, 0), yaw, **k)
    def barber(s, t, at=None, yaw=None, work=True, lid=.68, smile=.7, brow=.25, gaze=(0, -.1), h=(0, .06, 0), hands=None, grip=('hold', 'hold'), tool=True, lean=.1, big=1.):
        (x, y), yw = BAR; at = (x, y, 0) if at is None else at; yaw = yw if yaw is None else yaw; j, w = mouth(t, 'barber'); sn = .5 + .5 * np.sin(11 * t); a = hands or ((.10 + .03 * np.sin(1.7 * t), -.44, 1.44 + .02 * np.sin(2.3 * t)), (-.24, -.40, 1.42)); m = s.bar.pose(at=at, yaw=yaw, head=np.asarray(h, float) + [.03 * np.sin(1.1 * t), .04 * j + .015 * np.sin(2.1 * t), .03 * np.sin(.9 * t)], lean=lean, breathe=np.sin(1.5 * t), big=big, hands=a, grip=grip, face=dict(jaw=j, wide=w, lid=lid * blink(t, 'barber'), low=.35, brow=brow + .3 * j, sad=.2, gaze=gaze, smile=smile)); o = [m]; r = rot('z', yaw)
        if tool: o.append(scissors(.08 + .22 * sn * work).at(r @ rot('x', 1.25), np.asarray(at) + r @ (np.asarray(a[0]) + [0, -.09, .02]))); o.append(box((0, 0, 0), (.09, .006, .018), INKT, .35).at(r @ rot('y', .4), np.asarray(at) + r @ (np.asarray(a[1]) + [.02, -.10, .03])))
        return join(o)
    # -- the shop --------------------------------------------------------------------------------------------------------
    @staticmethod
    def rig(key=((-1.1, -1.9, 2.6), 70, (1, .80, .50)), at=(0, .2, 1.3), rim=((1.5, -2.9, 2.5), 40, (.3, .85, .9)), glass=1., world=((.36, .33, .30), .60), top=70, extra=(), cold=(.42, .92, .95)):
        """glass: how bright the room in the mirror is; its lamps are its own."""
        ex = list(extra) + [((0, 0, -9), 0, (1, 1, 1), .1)] * (3 - len(extra)); return [('key', 'AREA', key[0], key[1], key[2], .7, at), ('rim', 'AREA', rim[0], rim[1], rim[2], .6, at), ('top', 'POINT', (0, -1.0, 2.7), top, (1, .76, .42), .25, None), ('bulb', 'POINT', (0, YM - .30, 2.05), 24, (1, .80, .48), .25, None), ('m1', 'AREA', (-.9, YM + .25, 2.35), 60 * glass, cold, .5, (0, 2 * YM - .6, 1.3)), ('m2', 'POINT', (0, 2 * YM + 1.2, 2.7), 62 * glass, (.6, .95, .85), .25, None)] + [('x%d' % i, 'POINT', p, e, c, r, None) for i, (p, e, c, r) in enumerate(ex)], world
    CAM = ((-.80, -2.55, 1.98), (.16, .72, 1.34), 46); OUT = (((.34, -.44, 1.36), (-.34, -.44, 1.36)), ('rest', 'rest'))
    def wide(s, t, u):
        """He sits still. The one in the mirror has already come out to the elbows."""
        q = sm(.1, .9, u); hd = .10 * np.sin(1.5 * t); return [s.guy(t, h=(hd, -.02, 0), big=1.1), s.ch.at(rot('z', np.pi)), s.me(t, y=1.50 - .04 * q, h=(-.10, .06, .10), big=1.15, gaze=(-.10, -.10), smile=.5, lean=.45, capeon=False, arms=s.OUT), s.barber(t, big=1.1), flip(s.barber(t - .5, big=1.1)), s.static, s.mir, s.shop.pole(t)], ((s.CAM[0][0] + .06 * u, s.CAM[0][1] + .28 * u, s.CAM[0][2]), s.CAM[1], s.CAM[2]), s.rig()
    def _him(s, t, u, near=1.12, fov=37, side=-.24, aim=(0, 0, 0), push=.07, bar=True, bk={}, back=None, **k): p = np.array([0, 0, 1.26]); return [s.guy(t, **k), s.ch.at(rot('z', np.pi)), *([s.barber(t, **bk)] if bar else []), *(back or [s.back_])], ((side, near - push * u, 1.36), tuple(p + np.asarray(aim, float)), fov), s.rig(key=((-.8, 1.15, 2.2), 44, (1, .80, .5)), rim=((1.2, -1.6, 2.4), 45, (.3, .85, .9)), at=(0, 0, 1.2), top=60, extra=[((.4, -2.2, 2.0), 40, (1, .76, .42), .25)])
    def turned(s, a, far=1.):
        """The shop behind him, rolled round his head, or much longer than it was."""
        m = s.back_; V = m.V.copy(); V[:, 1] = np.where(V[:, 1] < -.6, -.6 + (V[:, 1] + .6) * far, V[:, 1]); c = np.array([0, 0, 1.3]); Q = rot('y', a); return Mesh((V - c) @ Q.T * (1 + .25 * abs(np.sin(a)), 1, 1 + .25 * abs(np.sin(a))) + c, m.F, m.C, m.D @ Q.T, m.S, m.E)
    def crowd(s, t, n=5, **k): m = join([s.guy(t - .4, **k), s.ch.at(rot('z', np.pi))]); return [m.at(None, (x, y, 0)) for x, y in ((-.62, -1.25), (.60, -1.5), (-.42, -2.7), (.52, -3.3), (-.75, -4.6), (.3, -5.0))[:n]]
    def him1(s, t, u): n = sm(.55, .9, u); return s._him(t, u, brow=.3, lid=.66, gaze=(.05, .05), smile=.25 - .2 * n, bk=dict(gaze=(0, -.15)))
    def _me(s, t, u, y=1.36, near=1.36, fov=43, push=.10, hw=.215, hh=.43, w='up', **k):
        """In a mirror of his own, small enough to have its bulbs in the picture, in a light that is not the shop's. Every time, there is something else behind him (w)."""
        c = 1.325; o = [box((sg * (hw + 1.0), YM + .05, c), (1.0, .03, 1.6), MUST, 1., D=(0, .2, 1), sub=8) for sg in (-1, 1)] + [box((0, YM + .05, c + sg * (hh + .8)), (hw + .1, .03, .8), MUST, 1., sub=8) for sg in (-1, 1)]; lights = bulbs(1., 0, c, hw, hh, .62).at(None, (0, YM, 0)); sky_ = lambda: s.sk().at(rot('y', .5 * t), (0, 2, 0))
        if w == 'up':                                        # the shop has turned over; the barber goes on, on the ceiling
            v = lambda m: Mesh(m.V * (1, 1, -1) + [0, 0, 3.0], m.F[:, ::-1], m.C, m.D * (1, 1, -1), m.S, m.E); o += [v(s.mir), v(flip(s.barber(t - .5, at=(.42, -.75, 0), big=1.1)))]
        elif w == 'halls': m = s.halls(t, 9., 0., 0., n=5, x=.42); m.V = m.V * (1, 1, 1) + [0, 1.35, -.25]; m.V[:, 0] += .10 * (m.V[:, 1] - 2) * np.sin(.8 * t); m.V[:, 2] += .05 * (m.V[:, 1] - 2) ** 1.3 if 0 else .07 * np.maximum(m.V[:, 1] - 2, 0); o += [m, sky_()]
        elif w == 'giant':                                   # or the barber has become very small
            g, f = s.ground(t, .35); o += [g.at(None, (0, 6., -.6)), sky_(), s.barber(t, at=(0, 0, 0), yaw=0., tool=False).at(rot('z', -.9), (.175, y - .04, 1.085), .19), scissors(.1 + .25 * abs(np.sin(6 * t))).at(rot('z', 1.0) @ rot('x', 1.3), (.10, y - .10, 1.36), .6)]
        elif w == 'choir':                                   # the bulbs have faces, and they are singing
            o.append(sky_()); a = bulbs(1., 0, c, hw, hh, .62).at(None, (0, YM, 0)); lights = Mesh(a.V, a.F, a.C, a.D, a.S, a.E * 0); n = 0
            for sg in (-1, 1):
                for q in np.linspace(-1, 1, 6): v = max(0, np.sin(5.2 * t + n * 1.1)); f = s.him.face(jaw=.25 + .6 * v, wide=-.4, lid=.35 + .3 * (1 - v), brow=.6 * v, sad=.9, smile=.3); f.V = f.V[:, :] ; o.append(f.at(rot('y', .15 * np.sin(2 * t + n)), (sg * (hw + .034), YM - .075, c + q * (hh + .02)), .047)); n += 1
        else:                                                # out: nothing holds him in there any more
            o.append(sky_())
        return [s.me(t, y=y, **{**dict(gaze=(0, .02)), **k}), lights, *o], ((0, YM - near + push * u, 1.36), (0, YM, 1.325), fov), s.rig(cold=(.40, .95, 1.), glass=1.15, extra=[((0, 5.5, 2.2), 120 if w != 'up' else 0, (1, .55, .30), .3)])
    def me1(s, t, u): return s._me(t, u, brow=.3, h=(0, 0, .12 * sm(.1, .5, u)))
    def _bar(s, t, u, fov=36, near=1.25, side=-.5, **k): p = np.array([BAR[0][0], BAR[0][1], 1.60]); return [s.guy(t, brow=.2), s.ch.at(rot('z', np.pi)), s.barber(t, **k), s.back_], ((p[0] - 1.05 + side * .2, p[1] + near - .05 * u, 1.58), tuple(p + [-.10, .05, -.02]), fov), s.rig(key=((-.9, 1.0, 2.5), 48, (1, .80, .5)), rim=((1.5, -1.8, 2.4), 45, (.3, .85, .9)), at=(.5, -.2, 1.5), top=60)
    def bar1(s, t, u): return s._bar(t, u, gaze=(.02, -.18 + .16 * sm(.2, .5, u)))
    def me2(s, t, u): return s._me(t, u, w='halls', smile=.5, brow=.1, lid=.52, h=(.10, .04, -.06))
    def him2(s, t, u): n = sm(.30, .5, u); return s._him(t, u, back=[s.turned(.10 * sm(0, 1, u), 1.6)], near=1.0, brow=.3, sad=.9, gaze=(.02 + .30 * n, .02 - .02 * n), h=(.22 * n, 0, .04), smile=0)
    def bar2(s, t, u): n = sm(.38, .5, u); return s._bar(t, u, brow=.5, h=(0, .10 * np.sin(np.pi * 2 * n), 0), lid=.6) if u < .52 else s._bar(t, u, gaze=(.05, -.02), smile=.85)
    def me3(s, t, u): return s._me(t, u, y=1.36, push=.10, w='giant', lid=.62, smile=.12, brow=.25, sad=.6)
    def him3(s, t, u): n = sm(.2, .6, u); return s._him(t, u, near=.98, side=-.18, back=[s.turned(-.16 * sm(0, 1, u), 3.2)], brow=.35, sad=1.0, gaze=(.18 * np.sin(6 * u) * (1 - n), .16 - .1 * n), h=(0, -.03, .05), smile=.05)
    def bar3(s, t, u): return s._bar(t, u, smile=1., brow=.6, near=1.12)
    def me4(s, t, u): return s._me(t, u, y=1.36, push=.12, near=1.42, w='choir', lid=.56, smile=.25, sad=.8, h=(0, .05, .06))
    def him4(s, t, u): return s._him(t, u, near=.86, fov=34, side=-.12, push=.10, bar=False, back=[s.turned(.25 + 1.1 * u, 2.2)], lid=.60, brow=.35, sad=1.25, gaze=(.02, -.10 * sm(.45, .8, u)), h=(0, .03 + .05 * sm(.5, .9, u), .04), smile=0)
    def bar4(s, t, u): return s._bar(t, u, smile=.55, brow=.1, lid=.5, h=(0, .10, .06), gaze=(0, -.25))
    def hush(s, t, u):
        """The scissors have stopped too."""
        return [s.guy(t, h=(0, .05, 0), big=1.1), s.ch.at(rot('z', np.pi)), s.me(t, y=2.3, big=1.1, sad=.6, smile=.2, gaze=(-.12, 0)), s.barber(t, work=False, big=1.1, h=(0, .16, 0), lid=.45), flip(s.barber(t - .5, work=False, big=1.1, h=(0, .16, 0), lid=.45)), s.static, s.mir, s.shop.pole(t)], ((-.36, -2.35 + .10 * u, 1.72), (.12, .75, 1.38), 46), s.rig()
    def spin(s, t, u):
        a = np.pi + 2 * np.pi * (1 - sm(.0, .55, u)) * -.5; return [s.guy(t, big=1.05).at(rot('z', a - np.pi)), s.ch.at(rot('z', a)), s.me(t, y=2.2, big=1.1, brow=.4, smile=.45, lid=.7, gaze=(-.10, .02)), s.barber(t, work=False, tool=False, big=1.05, hands=((.34, -.34, 1.30), (-.36, -.42, 1.42)), grip=('open', 'open'), smile=1., brow=.5, h=(.35, 0, 0)), flip(s.barber(t - .5, work=False, tool=False, big=1.05, hands=((.34, -.34, 1.30), (-.36, -.42, 1.42)), grip=('open', 'open'), smile=1., h=(.35, 0, 0))), s.static, s.mir, s.shop.pole(t)], ((-.50, -2.2, 1.70), (.12, .75, 1.38), 48), s.rig()
    def him5(s, t, u): n = sm(.05, .35, u); return s._him(t, u, near=.92, fov=40, side=-.10, push=.10, bar=False, back=[*s.crowd(t, lid=.75, sad=1.), s.turned(0, 3.)], lid=.66 + .12 * n, low=.15, brow=.5, sad=1.1, gaze=(0, .03), h=(.04, -.02 - .03 * n, .08 * n), smile=0)
    def bar5(s, t, u): n = sm(.45, .75, u); return s._bar(t, u, smile=.95, brow=.4, work=False, tool=False, hands=((.10, -.44, mix(1.30, 1.56, n)), (-.30, -.36, 1.25)), grip=('hold', 'open'))
    def me5(s, t, u): q = sm(.0, .8, u); return s._me(t, u, y=1.36 - .24 * q, push=.04, w='out', lid=.66 + .2 * q, smile=.7, brow=.3, hair=1.0 + .9 * q, lean=.25 * q)
    # -- the song ----------------------------------------------------------------------------------------------------------
    def sk(s):
        if s.SK is None: s.SK = sky(34., (0, 8, 1))
        return s.SK
    def trig(s, y, k, z=2.4, at=None, extra=()): ex = list(extra) + [((0, 0, -9), 0, (1, 1, 1), .1)] * (3 - len(extra)); return [('key', 'AREA', (-1.3, y - 1.0, z), 100, (1, .78, .46), .7, at or (0, y + 2, 1.2)), ('rim', 'AREA', (1.5, y + 5, z), 130, (.3, .9, .9), .6, at or (0, y + 2, 1.2)), ('top', 'POINT', (0, y + 3, 2.6), 60 + 45 * k, (1, .62, .30), .25, None), ('bulb', 'POINT', (0, y + 7.5, 2.6), 90 + 60 * k, (1, .45, .25), .25, None), ('m1', 'AREA', (0, 0, -9), 0, (1, 1, 1), .5, (0, 0, 0)), ('m2', 'POINT', (0, y + 13, 2.7), 170, (1, .7, .3), .3, None)] + [('x%d' % i, 'POINT', p, e, c, r, None) for i, (p, e, c, r) in enumerate(ex)], ((.30, .34, .38), .80)
    def hm(s, p, R=None, k=.16): return hand_mirror([s.inside], k).at(R, p)
    def halls(s, t, y, k, tw, n=7, x=.62):
        """Mirrors in mirrors: every frame has him in it again, with more hair."""
        o = []; w = np.sin(np.pi * (s.nb(t) + (1 - k)))
        for i in range(n):
            yy = 1.0 + 2.1 * i; o.append(bulbs(.7 + .5 * k).at(None, (0, yy, 0)))
            for sg in (-1, 1): o.append(s.head(t + .4 * i, 'me', (sg * x * 1.15, yy + .9, .05 * k * (i % 2)), -sg * .75, lid=.75, brow=.3 + .4 * k, smile=.5, gaze=(-sg * .1, .05), h=(0, -.05, .12 * w * sg), jaw=.45 * k, hair=.3 + .35 * i))
        n2 = 24; ff = np.stack(np.meshgrid(np.linspace(-1.5, 1.5, 13), np.linspace(-2, 34, 140), indexing='ij'), -1).reshape(-1, 2); X = np.concatenate([ff, 0 * ff[:, :1]], 1); C = np.where(((np.floor(X[:, 0] / .36) + np.floor(X[:, 1] / .36)) % 2 == 0)[:, None], CREAM * .9, TEAL); o.append(Mesh(X, grid_faces(13, 140), C, (1, .4, 0), 1.0)); m = join(o); m.V = warp(m.V, 1.3 * t, twist=tw, wave=.7, y0=y + .7); return m
    def open(s, t, u):
        """The hand mirror goes up behind him, and there is no end to it."""
        k = s.kick(t); up = sm(0, .35, u); e = sm(.25, 1., u) ** 1.5; m = s.halls(t, 1.2, k, .10 * e).at(None, (0, YM - 1.0, 0)); return [s.guy(t, big=1.05, h=(0, -.03, 0)), s.ch.at(rot('z', np.pi)), s.shop.front, s.shop.desk, s.shop.frame, s.shop.room, s.sk().at(None, (0, 6, 0)), s.hm((.30, -.55, 1.18 + .30 * up), rot('z', np.pi)), m], ((mix(-.42, 0, e), mix(-2.0, 1.1, e), mix(1.65, 1.78, e)), (0, mix(1.0, 5, e), mix(1.45, 1.60, e)), mix(46, 64, e)), s.trig(mix(-1, 2.0, e), k, extra=[((-.9, -1.6, 2.4), 45 * (1 - e), (1, .8, .5), .3)])
    def tunnel(s, t, u): k = s.kick(t); y = .3 + 6.6 * u; return [s.halls(t, y, k, .20), s.sk()], ((.08 * np.sin(2 * t), y, 1.86), (0, y + 4, 1.75), 70, .55 * u), s.trig(y, k)
    def ground(s, t, amp=1.):
        """His cape, when you are small."""
        x, y = np.meshgrid(np.linspace(-9, 9, 110), np.linspace(-3, 26, 170), indexing='ij'); f = lambda x, y: amp * (.55 * np.sin(.62 * x + .9 * np.sin(.35 * y + .5 * t)) * np.sin(.42 * y - .9 * t) + .9 * sm(1.2, 6, np.abs(x)) + .22 * np.sin(1.5 * x + .8 * y - 1.4 * t)); z = f(x, y); X = np.stack([x, y, z], -1).reshape(-1, 3); st = np.sin(X[:, 0] * 3.4 + .8 * np.sin(.5 * X[:, 1])) > .1; C = np.where(st[:, None], CREAM * .95, rgb('#ff8f1f')); return Mesh(X, grid_faces(110, 170), C, (1, .25, .15), 1.1, .10), f
    def reeds(s, t, f, grow, k, y0=1., n=230, seed=3):
        r = np.random.default_rng(seed); o = []; q = np.linspace(0, 1, 7)
        for i in range(n): x = r.uniform(.9, 6.5) * r.choice([-1, 1]); y = y0 + r.uniform(0, 17); h = grow * r.uniform(.7, 1.6) * (1 + .15 * k); w = .35 * np.sin(1.8 * t + .5 * x + .4 * y); o.append(tube(np.stack([x + w * q ** 2 * h, y + .1 * np.sin(q * 6 + i) * h * q, f(x, y) - .05 + h * q * (1 - .15 * q)], 1), .075 * (1 - .8 * q), mix(rgb('#c4501c'), rgb('#ffa23a'), r.random()), 6, .5))
        return join(o)
    def land(s, t, u):
        k = s.kick(t); g, f = s.ground(t); y = 2.4 * u; bx, by = .55 - .5 * u, 5.8 + 1.5 * u; b = s.bar.pose(at=(bx, by, f(bx, by)), yaw=.35, walk=5.6 * t, bob=.02 * k, hands=((.20, -.46, 1.20), (-.20, -.46, 1.20)), grip=('hold', 'hold'), lean=.25, face=dict(smile=1., lid=.6, brow=.4, jaw=.3 * k)); sc = scissors(.10 + .35 * k).at(rot('z', .35) @ rot('x', 1.75), (bx + .10, by - .75, f(bx, by) + .85), 6.5); return [g, s.reeds(t, f, .25 + .75 * u, k), b, sc, s.sk()], ((.1 * np.sin(2 * t), y - 1.2, f(0, y - 1.2) * .5 + 1.35), (.1, y + 5, 1.25), 60, .05 * np.sin(2 * t)), s.trig(y, k, 3.4)
    def dawn(s, t, u):
        """What comes up is him."""
        k = s.kick(t); g, f = s.ground(t, .8); z = -3.0 + 4.6 * sm(0, .8, u); F = s.him.face(jaw=.15 + .4 * k, wide=.1, lid=.55 + .35 * u, low=.2, brow=.4 + .4 * k, sad=.5, gaze=(0, -.22), smile=.6); hd = join([F, strands(.5 + 1.3 * u, t, 60)]); hd.S = np.maximum(hd.S, .5) * 1.0 + .45;          # a giant gets the walls' brush
        return [g, s.reeds(t, f, 1.1, k, 1.0, 110), hd.at(rot('x', .05) @ rot('y', .05 * np.sin(2 * t)), (0, 14.5, z + 1.2), 2.5), s.sk()], ((0, -1.0 + 1.2 * u, 1.55), (0, 6, 2.0 + .5 * u), 60), s.trig(2, k, 4.0, (0, 9, 3), extra=[((-3.5, 6.5, 6.0), 700, (1, .78, .46), .6), ((3.5, 9, 1.5), 300 + 250 * k, (1, .45, .25), .4)])
    def sing(s, t, u):
        """You used to sing."""
        k = s.kick(t); v = T.R.get('voc', {}).get('jaw', []); i = int((t - T.DROP) * FPS); j = v[i] if 0 <= i < len(v) else .3 * k; w = np.sin(np.pi * (s.nb(t) + (1 - k))); d = .37 - .07 * sm(0, .5, u); hu = 1.0 + .5 * u; A = s.head(t, 'guy', (0, YM - d, 0), np.pi, h=(.0, -.12 * j, .07 * w), jaw=j, lid=.72 - .3 * j, brow=.5 + .3 * j, sad=.8, smile=.55, hair=.25 + .3 * u, gaze=(0, .02)); B = s.head(t, 'me', (0, YM + d, 0), 0., h=(0, -.12 * j, -.07 * w), jaw=j, lid=.72 - .3 * j, brow=.5 + .3 * j, sad=.8, smile=.55, hair=hu, gaze=(0, .02)); g, f = s.ground(t, .5); g = g.at(None, (4.5, -6, -.35)); fr = bulbs(.8 + .5 * k).at(rot('z', 0), (0, YM, 0))
        return [A, B, fr, g, s.sk().at(None, (0, -7, 0))], ((-2.75 + .25 * u, YM + .5 * np.sin(.5 * (u - .5)), 1.42), (0, YM, 1.30), 36, .03 * np.sin(1.5 * t)), s.trig(0, k, 2.6, (0, YM, 1.2), extra=[((-1.4, YM - 1.3, 1.9), 26, (1, .80, .5), .3), ((-1.4, YM + 1.3, 1.7), 22, (.45, .9, .9), .3), ((.7, YM, 2.2), 24 + 24 * k, (1, .5, .25), .2)])
    def no(s, t, u):
        """No. You can't keep looking at that."""
        k = s.kick(t); v = T.R.get('voc', {}).get('jaw', []); i = int((t - T.DROP) * FPS); j = v[i] if 0 <= i < len(v) else .3 * k; o = []; r = np.random.default_rng(6); sh = .34 * np.sin(2 * np.pi * 2.33 * (t - T.DROP))
        for n, (x, z, y, a) in enumerate(((0., 1.5, 3.0, 0.), (-.95, 2.55, 3.8, .10), (.98, 2.45, 3.7, -.12), (-.92, .50, 3.6, -.10), (.95, .52, 3.8, .12), (.05, 3.35, 5.0, .05), (.0, -.45, 4.6, -.05), (-2.0, 1.55, 5.6, .1), (2.0, 1.5, 5.6, -.1))): f = s.him.face(jaw=j, lid=.80, brow=.35, sad=.6, smile=.3, gaze=(-sh * .5, 0)); q = rot('z', sh * (1 if n % 2 else -1) * (1 if n else 1)); o.append(join([bulbs(.6 + .5 * k, 0, 0, .34, .44, .8), box((0, .16, 0), (.34, .02, .44), [TEAL * 1.2, MUST, BLOOD, rgb('#19a09a')][n % 4], .8, .2, sub=3), join([f, strands(.35 + .15 * n, t, 26)]).at(q, (0, -.02, -.04), .20)]).at(rot('y', a + .05 * np.sin(2 * t + n)), (x, y - .8 * u, z + .05 * np.sin(1.7 * t + n))))
        return [*o, s.sk()], ((0, -.2, 1.5), (0, 3, 1.5), 58, .10 * np.sin(1.5 * t)), s.trig(-1, k, 2.6, (0, 3, 1.5), extra=[((-1.0, .6, 2.6), 60, (1, .8, .5), .4), ((1.2, .8, .6), 30 + 25 * k, (1, .45, .25), .3)])
    def home(s, t, u):
        """Somebody's head. Not his."""
        tt = t - T.END; e = sm(.50, .98, u); up = 1 - sm(.55, .9, u); hd = .10 * np.sin(1.5 * tt); p = np.array([.05, -.46, 1.42]); hm = s.hm((mix(.42, p[0], up), mix(-.75, p[1], up), mix(.90, p[2], up)), rot('z', mix(.4, 0, up))); b = s.barber(tt, big=1.1, work=False, tool=True) ; c = s.CAM
        return [s.guy(tt, h=(hd, -.02, 0), big=1.1), s.ch.at(rot('z', np.pi)), s.me(tt, y=1.50, h=(-.10, .06, .10), big=1.15, gaze=(-.10, -.10), smile=.5, lean=.45 * sm(.4, .9, u), capeon=False, arms=s.OUT, hair=.10 + 1.0 * (1 - sm(.2, .9, u))), b, flip(s.barber(tt - .5, big=1.1)), s.static, s.mir, s.shop.pole(tt), hm], ((mix(.05, c[0][0], e), mix(-1.42, c[0][1], e), mix(1.46, c[0][2], e)), (mix(.05, c[1][0], e), mix(-.4, c[1][1], e), mix(1.40, c[1][2], e)), mix(30, c[2], e)), s.rig(extra=[((-.3, -1.25, 1.75), 7 * (1 - e), (1, .82, .5), .15)])
