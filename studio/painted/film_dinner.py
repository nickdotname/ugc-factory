"""The shots of "tripping at family dinner. the roast has questions." (film.py is the first of the series)."""
import numpy as np
import timeline as T
from kit import *
from dinner import *
from place import warp
from film import key, talk, Film as One

L, FPS = T.T, 30
SEAT = dict(son=((-.88, -.48), 1.15), mom=((.95, .62), -1.1), gran=((-.92, .95), .95), dad=((0., 2.55), 0.)); LOWR = -.36; PL = np.array([.10, -.42, TZ]); RO = dict(at=tuple(PL + [0, 0, .25]), yaw=-.55)
def mouth(t, who):
    for i, w, _g, _x in T.LINES:
        if w == who and i in T.R and L[i][0] - .05 <= t <= L[i][1] + .1:
            r = T.R[i]; k = int(round((t - L[i][0]) * FPS)); return (r['jaw'][k], r['wide'][k]) if 0 <= k < len(r['jaw']) else (0., 0.)
    return 0., 0.
def blink(t, who):
    r = np.random.default_rng(dict(son=11, mom=3, dad=8, gran=21, roast=6)[who]); x, o = 0., 1.
    while x < t + 1: x += r.uniform(1.6, 3.8); o = min(o, 1 - np.exp(-((t - x) / (.18 if who == 'roast' else .11)) ** 4))
    return o


class Film(One):
    def __init__(s):
        s.f, s.r, s.room = family(), Roast(), Room(); s.SK = s.LT = None; c = lambda k: L[k][0]; e = lambda k: L[k][1]; D = T.DROP; b = T.BARS; q = lambda v: round(v * FPS) / FPS
        s.set = join([table(), platter(PL), plate((-.38, -.50, TZ), False), plate((.40, .60, TZ), seed=2), plate((-.38, .95, TZ), seed=3), plate((0, 1.88, TZ), seed=4), glass((-.27, -.12, TZ), rgb('#8a1420')), glass((.28, 1.05, TZ), rgb('#8a1420')), glass((-.16, 1.6, TZ), rgb('#8a1420')), s.room.m]); s.bow = bowl((.02, 1.2, TZ))
        s.shots = [(0, s.dish), (c('s1') - .25, s.son1), (c('m1') - .14, s.mom1), (c('r2') - .15, s.roast1), (c('s2') - .30, s.son2), (e('s2') + .16, s.spoon), (c('d1') - .14, s.dad1), (c('r3') - .14, s.roast2), (c('s3') - .30, s.son3), (c('d2') - .14, s.dad2), (e('d2') + .20, s.table_), (c('r4') - .15, s.roast3), (c('s4') - .35, s.son4), (c('m3') - .14, s.mom2),
                   (e('m3') + .18, s.hush), (c('s5') - .25, s.son5), (c('r5') - .14, s.roast4), (c('d3') - .20, s.dad3), (c('r6') - .25, s.grace), (D, s.open), (b[1], s.road), (b[2], s.coil), (b[3], s.moon), (b[4], s.ask), (b[6], s.home)]
        s.shots = [(q(a), q(n), f) for (a, f), n in zip(s.shots, [x[0] for x in s.shots[1:]] + [T.END])]
    # -- the people ------------------------------------------------------------------------------------------------------
    def p(s, who, t, lid=.62, brow=0., sad=.3, gaze=(0, 0), head=(0, 0, 0), smile=.2, hands=((.26, -.38, 1.20), (-.26, -.38, 1.20)), grip=('rest', 'rest'), at=None, yaw=None, jaw=0., dz=0., **k):
        (x, y), yw = SEAT[who]; j, w = mouth(t, who); j = max(j, jaw); i = 'son mom dad gran'.split().index(who); head = np.asarray(head, float) + [.02 * np.sin(1.2 * t + i), .035 * j + .012 * np.sin(1.8 * t + 2 * i), .015 * np.sin(1.05 * t + i)]
        return s.f[who].pose(at=(x, y, LOWR + dz) if at is None else at, yaw=yw if yaw is None else yaw, legs=False, breathe=np.sin(1.6 * t + i), head=head, hands=hands, grip=grip, face=dict(jaw=j, wide=w, lid=lid * blink(t, who), low=.3, brow=brow + .2 * j, sad=sad, gaze=gaze, smile=smile), **k)
    def ro(s, t, lid=.72, gaze=(-.5, .2), smile=.35, more=0., jaw=0., **k): j, w = mouth(t, 'roast'); return s.r.pose(jaw=max(j, jaw), wide=w, lid=lid * blink(t, 'roast'), gaze=(gaze[0] + .04 * np.sin(1.3 * t), gaze[1] + .03 * np.sin(1.7 * t)), smile=smile, breathe=np.sin(1.7 * t), more=more, nod=.02 * np.sin(1.1 * t) - .03 * j, **{**RO, **k})
    def fork(s, who, h, col=rgb('#d8e8e0')):
        (x, y), yw = SEAT[who]; r = rot('z', yw); a = np.array([x, y, LOWR]) + r @ (np.asarray(h, float) + [0, -.05, .06]); d = r @ np.array([0, -.10, -.09]); o = [tube([a - d * .5, a + d], .0065, col, 6, .3)]; sd = r @ np.array([.011, 0, 0]); return join(o + [tube([a + d + sd * k, a + d * 1.38 + sd * k * 1.2], .0035, col, 5, .3) for k in (-1, 0, 1)])
    def fam(s, t, skip=(), **kw):
        eat = lambda i: .10 * np.clip(np.sin(1.9 * t + 2.1 * i), 0, 1); base = dict(mom=dict(smile=.5, gaze=(.1, -.2), hands=((.26, -.38, 1.20), (-.24, -.36, 1.20 + eat(0)))), gran=dict(smile=.4, gaze=(0, -.35), head=(0, .12, 0), hands=((.26, -.36, 1.20), (-.24, -.34, 1.20 + eat(1)))), dad=dict(gaze=(0, -.35), head=(0, .10, 0), hands=((.26, -.38, 1.20 + eat(2)), (-.26, -.38, 1.20)))); return [s.p(w, t, **{**base[w], **kw.get(w, {})}) for w in base if w not in skip]
    def flames(s, t): return [candle((-.10, .22, TZ), t, 0), candle((.06, 1.45, TZ), t, 1), s.room.lamp.at(rot('x', .02 * np.sin(1.1 * t)), (0, .75, 2.38))]
    @staticmethod
    def rig(key=((-1.0, -2.7, 2.7), 105, (1, .80, .50)), rim=((1.1, 3.6, 2.6), 60, (.3, .85, .9)), at=(0, .2, 1.05), lamp=120, world=((.42, .30, .30), .62), extra=(), lz=2.28):
        ex = list(extra) + [((0, 0, -9), 0, (1, 1, 1), .1)] * (4 - len(extra)); return [('key', 'AREA', key[0], key[1], key[2], .7, at), ('rim', 'AREA', rim[0], rim[1], rim[2], .6, at), ('lamp', 'POINT', (0, .75, lz), lamp, (1, .74, .40), .2, None)] + [('x%d' % i, 'POINT', p, e, c, r, None) for i, (p, e, c, r) in enumerate(ex)], world
    # -- dinner ----------------------------------------------------------------------------------------------------------
    CAM = ((-.05, -3.25, 1.66), (-.02, .2, 1.10), 56)
    def dish(s, t, u):
        stare = sm(.1, .5, t); h = (-.24, -.34, 1.27); return [s.p('son', t, big=1.12, lid=.62 + .25 * stare, brow=.5 * stare, gaze=(.05, -.22), head=(-.12, .08, 0), smile=0, hands=((.26, -.38, 1.18), h), grip=('rest', 'hold')), s.fork('son', h), *s.fam(t, dad=dict(big=1.1), mom=dict(big=1.1, hands=((.26, -.40, 1.24), (-.24, -.42, 1.24)), grip=('hold', 'hold')), gran=dict(big=1.1)), s.ro(t, lid=.80, gaze=(-.42, .22)), s.set, s.bow.at(None, (.22, -.42, .06)), *s.flames(t)], ((s.CAM[0][0], s.CAM[0][1] + .35 * u, s.CAM[0][2] - .04 * u), s.CAM[1], s.CAM[2]), s.rig()
    def _cu(s, who, t, u, near=1.2, fov=36, side=.45, up=.06, push=.08, aim=(0, 0, 0)):
        (x, y), yw = SEAT[who]; p = np.array([x, y, 1.46 + LOWR + .13]); d = rot('z', yw * side) @ np.array([0, -1., 0]); return tuple(p + d * (near - push * u) + [0, 0, up]), tuple(p + np.asarray(aim, float) + [0, 0, -.02]), fov
    def crig(s, who, **k):
        (x, y), yw = SEAT[who]; d = rot('z', yw * .45); a = np.array([x, y, 1.1]); f = lambda v: tuple(np.clip(a + d @ np.array(v), [-1.8, -3.4, 0], [1.8, 4.2, 3])); return s.rig(key=(f((-.9, -1.9, 1.3)), 62, (1, .80, .52)), rim=(f((1.0, 1.2, 1.4)), 45, (.3, .85, .9)), at=tuple(a), **k)
    def _son(s, t, u, cam=None, extra=(), **k): h = (-.24, -.34, 1.24); return [s.p('son', t, hands=((.26, -.38, 1.18), h), grip=('rest', 'hold'), **k), s.fork('son', h), *s.fam(t, skip=('son',)), s.ro(t), s.set, s.bow, *s.flames(t)], cam or s._cu('son', t, u), s.crig('son', extra=extra)
    def son1(s, t, u): n = sm(.35, .7, u); return s._son(t, u, lid=.72, brow=.4, sad=.7, gaze=(.10 + .15 * n, -.32 + .30 * n), head=(-.05 + .10 * n, .10 - .08 * n, 0), smile=0)
    def mom1(s, t, u):
        off = sm(.45, .65, u); h = ((.17, -.42, 1.17 + .08 * off), (-.17, -.42, 1.17 + .08 * off)); (x, y), yw = SEAT['mom']; b = np.array([x, y, LOWR]) + rot('z', yw) @ np.array([0, -.52, 1.13 + .08 * off]); return [s.p('mom', t, lid=.66, smile=.75, brow=.3, gaze=(-.12, -.02), head=(-.08, .02, .08 - .12 * off), hands=h, grip=('hold', 'hold')), s.p('dad', t, head=(0, .1, 0), gaze=(0, -.3)), s.p('gran', t), s.ro(t), s.set, s.bow.at(None, b - np.array([.02, 1.2, TZ])), *s.flames(t)], s._cu('mom', t, u, 1.35, 37, aim=(0, 0, -.07)), s.crig('mom')
    def _roast(s, t, u, near=1.18, fov=33, up=.10, push=.12, aim=(0, 0, .0), rk={}, more=(), side=-.75, extra=()): p = np.array(RO['at']); d = rot('z', side) @ np.array([0, -1., 0]); return [s.ro(t, **{**dict(gaze=(-.08, .10), lid=.74), **rk}), *s.fam(t), s.set, s.bow, *s.flames(t), *more], (tuple(p + d * (near - push * u) + [0, 0, up]), tuple(p + np.asarray(aim, float)), fov), s.rig(key=((-1.1, -2.0, 2.2), 62, (1, .80, .5)), rim=((1.2, 1.2, 2.3), 55, (.3, .85, .9)), at=tuple(p), extra=extra)
    def roast1(s, t, u): return s._roast(t, u, rk=dict(tilt=.06 * sm(0, .6, u), smile=.2))
    def son2(s, t, u): n = sm(.40, .55, u); return s._son(t, u, lid=.60, brow=.25, sad=.95, gaze=(.08 + .12 * n, -.30 + .26 * n), head=(-.04, .10 - .06 * n, .05), smile=.1)
    def spoon(s, t, u):
        """Just a little, then."""
        f = np.clip((u - .22) / .16, 0, 1); z = .034 + .20 * (1 - f * f) + .02 * np.exp(-((u - .46) / .05) ** 2) ; c = np.array([-.38, -.50, TZ]); return [spud(c + [.0, .0, z], .021, 3), tube([c + [.16 + .22 * f, .10, .30], c + [.03 + .22 * f, .02, .25]], .007, rgb('#d8e8e0'), 6, .3), ball(c + [.0 + .22 * f, 0, .245], (.034, .026, .010), rgb('#d8e8e0'), 14, .35), s.ro(t, gaze=(-.55, -.25), lid=.62), s.p('son', t, head=(0, .2, 0), gaze=(0, -.4)), *s.fam(t), s.set, *s.flames(t)], ((-.52, -1.12, 1.20), (-.30, -.46, .86), 40 - 2 * u), s.rig(key=((-1.1, -2.0, 2.2), 60, (1, .80, .5)), at=(-.3, -.5, .8))
    def _dad(s, t, u, **k): return [s.p('dad', t, **{**dict(lid=.55, smile=.25), **k}), s.p('gran', t, gaze=(0, -.3)), s.p('mom', t, gaze=(0, -.3), smile=.5), s.set, s.bow, *s.flames(t)], s._cu('dad', t, u, 1.45, 36, aim=(0, 0, -.06)), s.crig('dad')
    def dad1(s, t, u): return s._dad(t, u, brow=.25, gaze=(-.14, -.05), head=(-.10, .03, 0), hands=((.22, -.42, 1.26), (-.26, -.38, 1.20)), grip=('point', 'rest'))
    def roast2(s, t, u): return s._roast(t, u, near=1.02, fov=32, push=.16, rk=dict(lid=.64, tilt=-.07, smile=.05))
    def son3(s, t, u): n = sm(.52, .66, u); return s._son(t, u, s._cu('son', t, u, 1.08, 35), lid=.56, brow=.2, sad=1.05, gaze=(.06 + .06 * n, -.34 + .06 * n), head=(-.05, .12, .04), smile=0)
    def dad2(s, t, u): n = .10 * np.sin(np.pi * 3 * sm(.35, 1., u)); return s._dad(t, u, brow=-.35, lid=.48, gaze=(-.10, -.02), head=(-.06, .04 + n, 0), hands=((.26, -.38, 1.20), (-.26, -.38, 1.20)))
    def table_(s, t, u): return [s.p('son', t, big=1.1, lid=.5, gaze=(0, -.4), head=(0, .22, 0), smile=0, sad=.8), *s.fam(t, dad=dict(big=1.1), mom=dict(big=1.1), gran=dict(big=1.1)), s.ro(t, lid=.7, gaze=(-.55, .15)), s.set, s.bow, *s.flames(t)], ((1.15, -2.1, 1.75), (-.25, .35, 1.0), 54), s.rig()
    def roast3(s, t, u): return s._roast(t, u, near=.92, fov=31, up=.05, push=.14, rk=dict(lid=.60, smile=.0, gaze=(-.08, .14)))
    def son4(s, t, u): return s._son(t, u, s._cu('son', t, u, .92, 33, push=.12), lid=.60, brow=.35, sad=1.2, gaze=(.06, -.22 + .10 * sm(.3, .6, u)), head=(-.04, .08, .06), smile=.1)
    def mom2(s, t, u): return [s.p('mom', t, lid=.70, smile=.65, brow=.45, gaze=(-.12, -.02), head=(-.08, 0, .12)), s.p('dad', t, gaze=(-.1, 0), head=(-.1, 0, 0)), s.p('gran', t), s.ro(t), s.set, s.bow, *s.flames(t)], s._cu('mom', t, u, 1.10, 36), s.crig('mom')
    def hush(s, t, u):
        """Nobody chews."""
        return [s.p('son', t, big=1.12, lid=.62, brow=.3, sad=1., gaze=(.2, -.05), head=(-.15, 0, 0), smile=.05), s.p('mom', t, big=1.1, smile=.45, gaze=(-.05, 0)), s.p('gran', t, big=1.1, gaze=(.05, 0), head=(-.25, 0, 0)), s.p('dad', t, big=1.1, gaze=(-.1, -.05), head=(-.2, 0, 0)), s.ro(t, lid=.80, gaze=(-.42, .22)), s.set, s.bow, *s.flames(t)], ((-.05, -3.05 + .12 * u, 1.72), (-.02, .2, 1.10), 54), s.rig()
    def son5(s, t, u): n = sm(.30, .5, u); return s._son(t, u, s._cu('son', t, u, 1.12, 36), lid=.60, brow=.35, sad=.9, gaze=(.16 - .10 * n, -.05 - .22 * n), head=(.02 - .06 * n, .02 + .06 * n, .03), smile=.15 + .45 * n)
    def roast4(s, t, u): q = sm(.35, .8, u); return s._roast(t, u, rk=dict(lid=.70 - .42 * q, smile=.9, tilt=.09 * q, gaze=(-.08 - .2 * q, .10 - .3 * q)))
    def dad3(s, t, u): q = sm(.35, .9, u); return s._dad(t, u, brow=.35, lid=.62, gaze=(.18 * np.sin(2.5 * t), 0), head=(.16 * np.sin(2.5 * t), -.02, 0), hands=((.26 + .22 * q, -.36, 1.20 + .14 * q), (-.26 - .22 * q, -.36, 1.20 + .14 * q)), grip=('open', 'open'))
    def grace(s, t, u):
        m = sm(.45, 1.0, u); fam = s.fam(t, mom=dict(lid=.0, head=(0, .22, 0)), gran=dict(lid=0., head=(0, .24, 0)), dad=dict(lid=0., head=(0, .24, 0))); return [s.ro(t, lid=.74 + .22 * m, more=m, smile=.6, gaze=(-.08, .1), jaw=.9 * sm(.8, 1., u)), *fam, s.set, s.bow, *s.flames(t)], ((-.62 - .02 * u, -1.72 + .20 * u, 1.22), (.12, -.32, 1.12), 38), s.rig(key=((-1.1, -2.0, 2.2), 62 - 22 * m, (1, .80, .5)), rim=((1.2, 1.2, 2.3), 55, (.3, .85, .9)), at=(.1, -.4, 1.), extra=[((-.10, -.95, 1.02), 5 * m, (1, .45, .2), .1)])
    # -- the song ----------------------------------------------------------------------------------------------------------
    def sk(s):
        if s.SK is None: s.SK = sky()
        return s.SK
    def long(s):
        if s.LT is None: s.LT = join([table(-1.15, 34, drop=.30), feast(-.5, 33)])
        return s.LT
    def open(s, t, u):
        """It says grace."""
        up = sm(.0, .9, u); r = np.random.default_rng(5); fl = []
        for i in range(26): a = r.uniform(0, 6.28); R = r.uniform(.35, 1.0); z = r.uniform(.1, 1.0) * up; fl.append(spud((.1 + R * np.cos(a + .6 * u), -.1 + R * np.sin(a + .6 * u), TZ + .05 + z), .030 + .012 * (i % 3), i, [rgb('#f0b844'), rgb('#5fbf3a'), rgb('#ff7a1e')][i % 3]))
        return [s.ro(t, lid=.98, more=1., jaw=.35 + .75 * up + .1 * np.sin(20 * t), smile=.8, gaze=(-.05, .1), at=tuple(np.array(RO['at']) + [0, 0, .30 * up]), k=1 + .55 * up), s.p('son', t, lid=.95, brow=1., gaze=(.05, 0), dz=.10 * up, jaw=.35 * up), *s.fam(t, mom=dict(lid=0, dz=.12 * up), gran=dict(lid=0, dz=.18 * up), dad=dict(lid=0, dz=.10 * up)), *fl, s.set, *s.flames(t)], ((-.55 + .42 * u, -1.75 + .78 * u ** 2, 1.30 + .02 * u), (.10, -.42, 1.06 + .16 * u), 42 + 14 * u, .12 * u), s.rig(key=((-1.1, -2.0, 2.2), 45, (1, .80, .5)), rim=((1.2, 1.2, 2.3), 70, (.3, .85, .9)), at=(.1, -.4, 1.1), extra=[((.0, -.75, 1.10), 7 + 12 * up, (1, .42, .15), .12), ((-.6, .8, 1.0), 14 * up, (.2, .9, .9), .2)])
    def rows(s, t, y0, n, k, lean=0.):
        """The family, all the way down."""
        o = []; w = np.sin(np.pi * (s.nb(t) + (1 - k))); c = {x: s.p(x, t, at=(0, 0, 0), yaw=0., lid=.85, brow=.4 + .4 * k, smile=.9, gaze=(0, .05), jaw=.55 * k, head=(0, -.05, .14 * w), lean=.4 * lean, hands=((.42, -.34, 1.30 + .16 * k), (-.42, -.34, 1.30 + .16 * k)), grip=('open', 'open')) for x in ('mom', 'dad', 'gran')}; q = ['mom', 'dad', 'gran']
        for i in range(n):
            for sg in (-1, 1): m = c[q[(i + (sg > 0)) % 3]]; o.append(m.at(rot('z', -sg * 1.25), (sg * .98, y0 + 1.5 * i, LOWR + .10 * k * ((i + (sg > 0)) % 2))))
        return o
    def trig(s, y, k, z=2.6): return s.rig(key=((-1.2, y - 1.0, z), 95, (1, .78, .46)), rim=((1.4, y + 5, z), 120, (.3, .9, .9)), at=(0, y + 2, 1.1), lamp=0, world=((.30, .34, .40), .80), extra=[((0, y + 3.2, 2.3), 60 + 50 * k, (1, .60, .28), .2), ((0, y + 7.5, 2.4), 90 + 60 * k, (1, .45, .25), .2), ((0, y + 13, 2.6), 170, (1, .7, .3), .3)])
    def _run(s, t, y, k, tw, wv, n=7, head=True):
        m = join([s.long(), *s.rows(t, .4, n, k)]); m.V = warp(m.V, 1.4 * t, twist=tw, wave=wv, y0=y + .8); return m
    def road(s, t, u): k = s.kick(t); y = -2.4 + 5.6 * u; return [s._run(t, y, k, 0., .9), s.ro(t, at=(0, y + 13 - 2 * u, 3.6 + .2 * k), yaw=0, k=9., lid=.9, more=1., jaw=.2 + .5 * k, smile=.9, gaze=(0, -.2)), s.sk()], ((.10 * np.sin(2 * t), y, 1.75), (0, y + 4, 1.45), 66, .06 * np.sin(3 * t)), s.trig(y, k)
    def coil(s, t, u): k = s.kick(t); y = 3.2 + 5.2 * u; return [s._run(t, y, k, .22, .5, 9), s.sk()], ((.15 * np.sin(2 * t), y, 1.9), (0, y + 4, 1.9), 70, .5 * u), s.trig(y, k)
    def moon(s, t, u):
        """It is the moon now. It is still interested."""
        k = s.kick(t); r = np.random.default_rng(2); o = []
        for i in range(22): a = i * .62 + 1.1 * t; R = 3.9 + .8 * (i % 3); o.append(spud((R * np.cos(a) * 1.0, 7.5 + R * np.sin(a) * .8, 4.0 + .55 * R * np.sin(a) * .5 + .35 * np.cos(a)), .16 + .10 * r.random(), i, [rgb('#f0b844'), rgb('#ff7a1e'), rgb('#6fd04a'), rgb('#f0b844')][i % 4]))
        fl = 1.1 + .12 * np.sin(2 * t) + .5 * u; ch = [box((0, .24, .10), (.25, .03, .52), rgb('#7a3a12'), .7), box((0, -.02, -.02), (.25, .26, .03), rgb('#7a3a12'), .7)] + [box((x, y_, -.24), (.025, .025, .22), rgb('#7a3a12'), .6) for x in (-.21, .21) for y_ in (-.24, .24)]; Q = rot('z', 2.75 + .15 * np.sin(1.5 * t)); at = np.array([-.10, 1.0, fl]); return [s.ro(t, at=(.1, 8., 4.35 + .12 * k), yaw=0., k=10.5, lid=.86, more=1., jaw=.45 * k, smile=.8, gaze=(-.05, -.32), tilt=.06 * np.sin(2 * t)), *o, s.p('son', t, at=tuple(at + [0, 0, -.62]), yaw=2.75 + .15 * np.sin(1.5 * t), head=(.2, -.2, 0), smile=.6, hands=((.44, -.20, 1.15 + .10 * k), (-.44, -.20, 1.15 + .10 * k)), grip=('open', 'open')), join(ch).at(Q, at), s.sk()], ((-.05, -3.6 + .4 * u, 1.55 + .3 * u), (.05, 4., 2.9), 60, .05 * np.sin(2 * t)), s.rig(key=((-2.4, -1.5, 4.5), 420, (1, .78, .46)), rim=((3.0, 3.0, 5.0), 300, (.3, .9, .9)), at=(0, 5, 3), lamp=0, world=((.30, .34, .40), .85), extra=[((0, 3.8, 1.6), 160 + 120 * k, (1, .5, .25), .3)])
    def ask(s, t, u):
        """All of them, at last, looking at him, and asking."""
        k = s.kick(t); v = T.R.get('voc', {}).get('jaw', []); i = int((t - T.DROP) * FPS); j = v[i] if 0 <= i < len(v) else .3 * k; q = sm(0, .5, u); w = np.sin(np.pi * (s.nb(t) + (1 - k))); o = []
        for n, (who, a, R, z, sc) in enumerate((('mom', -.52, 1.75, .50, 1.), ('gran', .62, 1.70, .55, 1.), ('dad', .06, 1.95, .98, 1.), ('mom', .55, 2.5, 1.62, 1.), ('dad', -.60, 2.6, 1.70, 1.), ('gran', .0, 2.9, 2.05, 1.), ('son', .05, 1.55, .06, 1.))):
            P = np.array([R * np.sin(a), R * np.cos(a) * (1.35 - .35 * q), z - 1.15]); o.append(s.p(who, t + .3 * n, at=tuple(P), yaw=-a * .9, lid=.86, brow=.5 + .3 * k, sad=.7, gaze=(-a * .1, (1.3 - z) * .28), smile=.8, jaw=j * (.75 + .25 * (n % 2)), head=(0, (1.3 - z) * -.25 * -1, .12 * w * (-1) ** n), big=1.45, hands=((.30, -.50, 1.05), (-.30, -.50, 1.05)), grip=('open', 'open')))
        return [*o, s.sk()], ((.04 * np.sin(2 * t), -1.15 + .45 * u, 1.28), (0, 1.2, 1.30), 62, .05 * np.sin(1.6 * t)), s.rig(key=((-.8, -1.2, 2.4), 62, (1, .80, .5)), rim=((1.6, 3.4, 3.2), 130, (.3, .9, .9)), at=(0, 1.4, 1.3), lamp=0, world=((.30, .34, .40), .85), extra=[((.3, -.5, .5), 6 + 9 * k, (1, .5, .25), .2)])
    def home(s, t, u):
        """Back down the table, and it opens its eye."""
        e = 1 - (1 - sm(0, .92, u)) ** 2; k = s.kick(t); tt = t - T.END; lid = .80 * sm(.80, .97, u); h = (-.24, -.34, 1.27); m = join([s.p('son', tt, big=1.12, lid=.62, brow=0., gaze=(.05, -.22), head=(-.12, .08, 0), smile=0, hands=((.26, -.38, 1.18), h), grip=('rest', 'hold')), s.fork('son', h), *s.fam(tt, dad=dict(big=1.1), mom=dict(big=1.1, hands=((.26, -.40, 1.24), (-.24, -.42, 1.24)), grip=('hold', 'hold')), gran=dict(big=1.1)), s.r.pose(lid=lid, gaze=(-.42, .22), smile=.35, breathe=np.sin(1.7 * tt), more=.9 * (1 - sm(.0, .5, u)), **RO), s.set, s.bow.at(None, (.22, -.42, .06)), *s.flames(tt)]); q = 1 - sm(.0, .8, u); m.V = warp(m.V, 1.4 * t, twist=.5 * q, wave=1.6 * q, y0=-1.8); return [m], ((mix(0, s.CAM[0][0], e), mix(-.9, s.CAM[0][1], e), mix(1.9, s.CAM[0][2], e)), (mix(0, s.CAM[1][0], e), mix(2.5, s.CAM[1][1], e), mix(1.7, s.CAM[1][2], e)), mix(74, s.CAM[2], e), .5 * q ** 2), s.rig()
