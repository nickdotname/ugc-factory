"""The shots of "what if everything you ever lost is in one place?": who stands where, what they do, where the camera is, what is lit."""
import numpy as np
import timeline as T
from kit import *
from cast import Guy, Clerk, COAT
from place import *

L, FPS = T.T, 30
def key(t, ks):
    """Eased between (time, value) marks."""
    if t <= ks[0][0]: return np.asarray(ks[0][1], float)
    for (a, x), (b, y) in zip(ks, ks[1:]):
        if t < b: return mix(np.asarray(x, float), np.asarray(y, float), sm(a, b, t))
    return np.asarray(ks[-1][1], float)
def blink(t, who, k): # a multiplier for how open the lids are
    r = np.random.default_rng(11 if who == 'guy' else 5 + 0 * k); x = 0.; o = 1.
    while x < t + 1: x += r.uniform(1.5, 3.4) if who == 'guy' else r.uniform(2.6, 5.0); d = .11 if who == 'guy' else .24; q = x + (.12 * k if who == 'clerk' else 0); o = min(o, 1 - np.exp(-((t - q) / d) ** 4))
    return o
def mouth(t, who):
    for i, w, _g, _x in T.LINES:
        if w == who and i in T.R and L[i][0] - .05 <= t <= L[i][1] + .1:
            r = T.R[i]; k = int(round((t - L[i][0]) * FPS)); return (r['jaw'][k], r['wide'][k]) if 0 <= k < len(r['jaw']) else (0., 0.)
    return 0., 0.
def talk(t, i): return sm(L[i][0] - .15, L[i][0] + .1, t) * sm(L[i][1] + .25, L[i][1], t)


class Film:
    def __init__(s):
        s.guy, s.clerk, s.H, s.H2, s.W = Guy(), Clerk(), Hall(), None, None; s.C0 = dict(at=(1.0, .75, 0), yaw=-.72); s.G0 = dict(at=(-.62, -.72, 0), yaw=1.0); s.desk = [counter(), ledger((.42, -.40, 1.005), .5)]; c = lambda k: L[k][0]; e = lambda k: L[k][1]; D = T.DROP; b = T.BARS; q = lambda v: round(v * FPS) / FPS
        s.shots = [(0, s.wide), (c('c1') - .12, s.clerk1), (c('g2') - .22, s.guy1), (c('c2') - .16, s.pile), (c('c3') - .30, s.clerk2), (c('c4') - .12, s.summer), (c('g3') - .42, s.lit), (c('c5') - .15, s.clerk3), (e('c5') + .22, s.walk), (c('l1') + .85, s.grandpa), (c('c7') - .12, s.shift),
                   (c('g5') - .30, s.fee), (e('g5') + .16, s.stare), (c('g6') - .20, s.fee2), (c('c8') - .14, s.paying), (e('c8') + .28, s.beat), (c('g7') - .42, s.lastone), (c('c9') - .10, s.door), (c('g8') - .55, s.mad), (c('c10') - .16, s.pencil), (e('c10') + .30, s.opens), (D, s.dive), (b[1], s.faces), (b[2], s.fly), (b[3], s.rise), (b[4], s.kid), (b[5] + .001, s.kid2), (b[6], s.back)]
        s.shots = [(q(a), q(n), f) for (a, f), n in zip(s.shots, [x[0] for x in s.shots[1:]] + [T.END])]
    def of(s, t): return next(x for x in reversed(s.shots) if t >= x[0] - 1e-6)
    def hall2(s):
        if s.H2 is None: s.H2 = Hall(seed=12, pal=1)
        return s.H2
    def well(s):
        if s.W is None: s.W = Well()
        return s.W
    # -- the two of them, alive ------------------------------------------------------------------------------------------
    def g(s, t, lid=.58, brow=0., sad=.45, gaze=(0, 0), head=(0, 0, 0), smile=0., low=.35, **k):
        j, w = mouth(t, 'guy'); br = np.sin(t * 1.7); head = np.asarray(head, float) + [.02 * np.sin(1.3 * t), .035 * j + .012 * np.sin(1.9 * t + 1), .015 * np.sin(1.1 * t)]; return s.guy.pose(head=head, breathe=br, face=dict(jaw=j, wide=w, lid=lid * blink(t, 'guy', 0), low=low, brow=brow + .25 * j, sad=sad, gaze=gaze, smile=smile, far=k.get('big', 1) >= 1.2), **k)
    def c(s, t, lid=(.42, .42), eyes=((0, 0), (0, 0)), stalk=((0, 0), (0, 0)), head=(0, 0, 0), reach=(0, 0), **k):
        j, w = mouth(t, 'clerk'); br = np.sin(t * 1.1); head = np.asarray(head, float) + [.03 * np.sin(.9 * t), .05 * j + .015 * np.sin(1.2 * t), .02 * np.sin(.7 * t)]; sw = [(x + .05 * np.sin(1.0 * t + i), y + .05 * np.sin(1.25 * t + 2 * i) + .10 * j) for i, (x, y) in enumerate(stalk)]; return s.clerk.pose(head=head, breathe=br, jaw=j, wide=w, lid=[l * blink(t, 'clerk', i) for i, l in enumerate(lid)], eyes=eyes, stalk=sw, reach=(reach[0] + .03 * np.sin(.8 * t), reach[1]), **k)
    def hall(s, t, h=None, open_=None, lit=None, **w):
        h = h or s.H; m = h.pose(open_, lit); m.V = warp(m.V, .5 * t, **dict(dict(bend=.10, wave=.6, y0=2.5), **w)); return m
    @staticmethod
    def rig(key=((-1.5, -3.4, 3.0), 120, (1, .76, .48)), rim=((.7, 3.0, 3.3), 75, (.35, .72, 1)), at=(.2, 0, 1.3), lamps=95, ly=(1., 4.4, 7.8, 11.2, 16., 22.), world=((.30, .22, .78), .42), extra=(), lx=0.):
        o = [('key', 'AREA', key[0], key[1], key[2], .8, at), ('rim', 'AREA', rim[0], rim[1], rim[2], .6, at)] + [('l%d' % i, 'POINT', (lx, y, 4.1), lamps * (1 + .25 * max(0, i - 2)), (1, .66, .34), .15, None) for i, y in enumerate(ly)]; ex = list(extra) + [((0, 0, -9), 0, (1, 1, 1), .1)] * (3 - len(extra)); return o + [('x%d' % i, 'POINT', p, e, c, r, None) for i, (p, e, c, r) in enumerate(ex)], world
    # -- at the desk -----------------------------------------------------------------------------------------------------
    def wide(s, t, u, close=0.):
        look = sm(.55, 1.0, t); a = t < 5; g = s.g(t, big=1.2, lid=.66, gaze=(.20, .12 * look), brow=.25 * look, head=(-.38, -.08 * look, 0), hands=((.30, key(t, [(0, -.30), (.12, -.34), (.3, -.30)]), key(t, [(0, 1.10), (.10, 1.075), (.35, 1.12), (.9, 1.02)])), (-.27, -.12, .92)), grip=('point', 'rest'), **s.G0)
        c = s.c(t, lid=(.42, .30 + .32 * look), eyes=((.25, -.75), (-.25 * look, -.6 + .55 * look)), stalk=((.05, .30), (-.05, .28 - .22 * look)), hands=((.45, -.75, 1.10), (-.40, -.85, 1.10)), **s.C0); p = [g, c, *s.desk, bell((-.10, -.52, 1.01), np.exp(-((t - .12) / .06) ** 2)), s.hall(t)]
        return p, ((-.16 + .05 * u, -5.75 + .45 * u, 1.62), (.04, 0, 1.70), 50), s.rig()
    def clerk1(s, t, u): return [s.g(t, **s.G0), s.c(t, lid=(.50, .55), eyes=((-.28, -.12), (-.30, -.15)), stalk=((.05, .10 * u), (-.08, .12)), head=(-.10, .04, .05), hands=((.45, -.75, 1.10), (-.40, -.85, 1.10)), **s.C0), *s.desk, bell((-.10, -.52, 1.01)), s.hall(t)], ((-.55 + .06 * u, -1.75 + .08 * u, 1.72), (.60, .42, 1.93), 38), s.rig()
    def guy1(s, t, u):
        n = sm(.3, 1.1, u * 1.6); return [s.g(t, lid=.62, gaze=(.18, .12), brow=.35 * n, sad=.7, head=(.12, -.06, .06 * n), hands=((.16, -.36, 1.30), (-.27, -.12, .92)), grip=('point', 'rest'), **s.G0), s.c(t, **s.C0), *s.desk, bell((-.10, -.52, 1.01)), s.hall(t)], ((.36, -2.15 + .06 * u, 1.62), (-.60, -.66, 1.55), 30), s.rig(key=((.9, -3.0, 2.7), 95, (1, .76, .48)), rim=((-1.6, 1.8, 3.0), 110, (.35, .72, 1)), at=(-.6, -.7, 1.5))
    def pile(s, t, u):
        """Eleven black umbrellas land on the desk."""
        t0 = L['c2'][0] - .10; r = np.random.default_rng(4); um = []
        for i in range(11):
            ta = t0 + .05 + .045 * i; f = np.clip((t - ta) / .22, 0, 1); z = 1.06 + .075 * (i // 4) + (1 - f * f) * .95 + .03 * np.exp(-((t - ta - .27) / .05) ** 2); um.append(umbrella(0, i).at(rot('z', r.uniform(-.55, .55) + np.pi * (i % 2) + (1 - f) * .5) @ rot('y', np.pi / 2 + r.uniform(-.26, .10) + (1 - f) * r.uniform(-.5, .5)), (.22 + r.uniform(-.10, .10), -.66 + .105 * (i % 4) + .03 * (i // 4), z)))
        up = key(t, [(t0 - .1, 1.85), (t0 + .12, 1.85), (t0 + .35, 1.38), (t0 + 1.2, 1.12)]); fl = np.exp(-((t - t0 - .35) / .22) ** 2)
        return [s.g(t, big=1.15, lid=.66 - .4 * fl, brow=.5 * sm(t0 + .3, t0 + .7, t), gaze=(.18, -.22), head=(-.30, .12 - .1 * fl, 0), lean=-.25 * fl, **s.G0), s.c(t, lid=(.42, .42), eyes=((-.30, -.10), (-.35, -.12)), stalk=((.0, .1), (0, .1)), hands=((.42, -1.0, up), (-.42, -1.0, up)), grip=('open', 'open'), **s.C0), s.desk[0], *um, s.hall(t)], ((-.10 - .05 * u, -4.1, 1.95), (.02, -.1, 1.45), 50), s.rig()
    def clerk2(s, t, u):
        d = sm(.05, .75, u); y = mix(.35, -.50, d); a = [tray().at(None, (.10, y, 1.012)), s.summ(t).at(None, (.10, y, 1.03), .47)]; um = [umbrella(0, i).at(rot('z', .1 * i - .2) @ rot('y', np.pi / 2), (-.42 + .05 * i, -.42 + .06 * i, 1.05)) for i in range(0)]
        return [s.g(t, gaze=(.2, -.2), **s.G0), s.c(t, lid=(.40, .55), eyes=((-.1, -.65), (-.32, -.10)), stalk=((.05, .35), (-.12, -.02)), head=(-.12, .02, -.05), hands=((.50, -1.05 - .25 * d, 1.18), (.02, -1.05 - .25 * d, 1.18)), grip=('hold', 'hold'), **s.C0), s.desk[0], *a, *um, s.hall(t)], ((-.60, -2.55, 1.98), (.45, .05, 1.62), 42), s.rig(extra=[((.10, y, 1.55), 7, (1, .85, .45), .10)])
    def summ(s, t, fine=False): return summer(t, fine=fine)
    def summer(s, t, u):
        """Inside the drawer: a whole summer, 1 m wide here, with its wooden walls for a horizon."""
        a = [tray(1.10, 1.10, .30, front=False), s.summ(t, True)]; ha = s.H.pose(); ha.V = warp(ha.V * 1.0, .5 * t, bend=.1, wave=.6, y0=2.5) + [0, 2.2, -1.1]
        return [*a, ha], ((-.10 + .06 * u, -1.02 + .20 * u, .36 - .02 * u), (-.09, .10, .30), 46), ([('key', 'AREA', (-.7, -.9, 1.5), 16, (1, .80, .5), .4, (0, 0, 0)), ('rim', 'AREA', (.9, .7, 1.2), 9, (.4, .8, 1), .4, (0, 0, .1))] + [('l%d' % i, 'POINT', (0, y, 3.1), 90, (1, .66, .34), .15, None) for i, y in enumerate((3., 6., 9., 13., 18., 24.))] + [('x0', 'POINT', (.10, .36, .47), 2.2, (1, .8, .35), .08, None), ('x1', 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None), ('x2', 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None)], ((.35, .32, .85), .55))
    def lit(s, t, u):
        a = [tray().at(None, (.02, -.66, 1.05)), s.summ(t).at(None, (.02, -.66, 1.068), .47)]; w = .5 + .5 * np.sin(3 * t)
        return [s.g(t, lid=.60 + .12 * sm(0, .5, u), low=.30, gaze=(.02, -.30), brow=.45, sad=.95, head=(-.05, .16, .05), smile=.15 * u, **s.G0), s.c(t, **s.C0), s.desk[0], *a, s.hall(t)], ((.42 - .05 * u, -2.30 + .1 * u, 1.68), (-.42, -.68, 1.42), 37), s.rig(key=((.9, -3.0, 2.7), 80, (1, .72, .5)), rim=((-1.6, 1.8, 3.0), 110, (.35, .62, 1)), at=(-.6, -.7, 1.5), extra=[((-.10, -.72, 1.36), 9 + 1.2 * w, (1, .78, .32), .12)])
    def clerk3(s, t, u):
        z = sm(.45, .75, u); return [s.g(t, **s.G0), s.c(t, lid=(.40, .42), eyes=((-.30, -.12), (-.32, -.14)), stalk=((.10 * z, .1), (-.10 * z, .1)), head=(-.12, .02, .07 * z), hands=((.42, -.95, 1.16), (-.30, -.98, 1.16 + .16 * z)), grip=('rest', 'open'), **s.C0), s.desk[0], s.hall(t)], ((-.50, -1.95 + .22 * u, 1.75), (.56, .40, 1.86), 40), s.rig()
    # -- down the hall -----------------------------------------------------------------------------------------------------
    def load(s, G, dz=0.):
        """What he is given to carry: a summer under one arm, the umbrellas under the other."""
        r = rot('z', G['yaw']); p = np.asarray(G['at'], float); o = [tray(.46, .34, .15).at(r, p + r @ [.06, -.42, 1.02 + dz]), summer(0).at(r, p + r @ [.06, -.42, 1.035 + dz], .40)]; q = np.random.default_rng(2)
        for i in range(7): o.append(umbrella(0, i).at(r @ rot('x', .95 + q.uniform(-.12, .12)) @ rot('y', q.uniform(-.2, .2)), p + r @ [-.30 - .035 * (i % 3), -.06 + .03 * i, 1.20 + .035 * (i // 2)]))
        return o
    HOLD = dict(hands=((.27, -.40, 1.10), (-.19, -.40, 1.10)), grip=('hold', 'hold'))
    def walk(s, t, u):
        y = 9.5 - .85 * (t - s.of(t)[0]); w = 5.4 * t; G = dict(at=(-.52, y, 0), yaw=.12); hr = sm(.45, .8, u)
        return [s.g(t, big=1.15, lid=.66, gaze=(.35 * hr, .1), brow=.4 * hr, head=(.35 * hr, 0, 0), walk=w, bob=.018 * np.abs(np.sin(w)), **G, **s.HOLD), *s.load(G), s.c(t, at=(.62, y + .25, 0), yaw=-.14, bounce=.02 * np.sin(2.6 * t), eyes=((0, 0), (-.2, 0)), hands=((.40, -.62, 1.22), (-.40, -.62, 1.22))), s.hall(t, s.hall2(), y0=y + 1.5, wave=.9, bend=-.12)], ((.02, y - 4.6, 1.25), (.05, y, 1.55), 46), s.rig(key=((-1.2, y - 3.2, 3.0), 125, (1, .8, .55)), rim=((.8, y + 3, 3.4), 130, (.3, .9, .9)), at=(0, y, 1.3), ly=(y - 1, y + 2.4, y + 5.8, y + 9.2, y + 14, y + 20), world=((.55, .2, .55), .45))
    LAUGH = (-1.78, 9.6, 1.52)
    def grandpa(s, t, u):
        """One drawer cannot keep it in."""
        r = T.R.get('l1', {}).get('jaw', [0]); k = int((t - L['l1'][0]) * FPS); e = r[k] if 0 <= k < len(r) else 0.; e = max(e, .55 * .5 * (1 + np.sin(t * 9)) * sm(L['l1'][1] + .4, L['l1'][1], t)); px, py, pz = .40, 9.0, 1.50; G = dict(at=(-.42, 9.0, 0), yaw=1.0); d = tray(.44, .50, .24, rgb('#19c0b0')).at(rot('z', -.75 + .02 * np.sin(40 * t) * e) @ rot('x', .015 * np.sin(33 * t) * e), (px, py + .06, pz - .22 + .012 * e)); gl = ball((px + .02, py + .12, pz - .06), (.13, .13, .08 + .04 * e), rgb('#ffd45a'), 16, .5, 1.4 + 1.4 * e)
        rays = [tube([(px, py + .1, pz), (px + .36 * np.sin(a) * (1 + .5 * e), py + .15, pz + .40 * np.cos(a) * (1 + .7 * e))], (.022, .003), rgb('#ffd060'), 6, .5, E=.9) for a in np.linspace(-1.1, 1.1, 7) + .06 * np.sin(t * 5)]; see = sm(L['g4'][0] - .1, L['g4'][0] + .5, t)
        return [s.g(t, lid=.62 + .22 * see, low=.2, gaze=(.05, -.12), brow=.35 + .45 * see, sad=.9, smile=.55 * sm(.55, .95, u), head=(-.02, .03, .07 * see), hands=((.27, -.40, .86), (-.19, -.40, .86)), grip=('hold', 'hold'), **G), *s.load(G, -.24), d, gl, *rays, s.hall(t, s.hall2(), y0=10.5, wave=.9, bend=-.12)], ((.10 - .04 * u, 6.75 + .1 * u, 1.62), (-.03, 9.0, 1.50), 45), s.rig(key=((.6, 6.6, 2.9), 48, (1, .7, .55)), rim=((-1.4, 11.2, 3.2), 120, (.3, .9, .9)), at=(-.2, 9, 1.4), ly=(9, 12.4, 15.8, 19, 24, 30), world=((.55, .2, .55), .42), extra=[((px - .12, py - .02, pz + .16), 9 + 12 * e, (1, .8, .35), .10)])
    def shift(s, t, u):
        w = np.sin(2 * np.pi * 1.1 * (t - L['c7'][0])); return [s.c(t, at=(.35, 9.4, 0), yaw=-.35, lid=(.36, .36), eyes=((-.1, .1), (-.1, .1)), stalk=((.16 * w, .05), (.16 * w, .05)), smile=.75, head=(0, -.03, .06 * w), hands=((.36, -.75, 1.30), (-.36, -.75, 1.30)), grip=('open', 'open')), s.hall(t, s.hall2(), y0=11, wave=.9, bend=-.12)], ((-.22, 7.0 + .08 * u, 1.66), (.17, 9.0, 1.90), 36), s.rig(key=((-1.2, 6.4, 3.0), 105, (1, .8, .55)), rim=((1.4, 11.8, 3.3), 120, (.3, .9, .9)), at=(.3, 9.2, 1.5), ly=(9, 12.4, 15.8, 19, 24, 30), world=((.55, .2, .55), .45), extra=[((-.9, 8.2, 1.5), 7, (1, .8, .35), .12)])
    def fee(s, t, u):
        y = 7.0; G = dict(at=(-.18, y, 0), yaw=.42); q = sm(.55, .7, u); return [s.g(t, lid=.56, gaze=(.30 - .25 * sm(.05, .2, u) * (1 - q), .16 - .4 * sm(.05, .2, u) * (1 - q)), brow=.15, sad=.8, head=(.16, -.05, .09 * q), **G, **s.HOLD), *s.load(G), s.hall(t, s.hall2(), y0=9, wave=.9, bend=-.12)], ((.10, y - 2.6 + .1 * u, 1.55), (-.18, y, 1.42), 42), s.rig(key=((1.1, y - 2.6, 2.9), 90, (1, .8, .55)), rim=((-1.4, y + 2.4, 3.2), 120, (.3, .9, .9)), at=(-.2, y, 1.4), ly=(y, y + 3.4, y + 6.8, y + 10, y + 15, y + 21), world=((.55, .2, .55), .45))
    def stare(s, t, u):
        """He took the bus. The clerk considers this, one eye after the other."""
        b = lambda q: 1 - .95 * np.exp(-((u - q) / .10) ** 4); return [s.c(t, at=(.45, 7.6, 0), yaw=-.40, lid=(.44 * b(.34), .44 * b(.62)), eyes=((-.08, -.05), (-.02, -.05)), stalk=((-.04, .06), (.10, .06)), hands=((.34, -.70, 1.20), (-.34, -.70, 1.20))), s.hall(t, s.hall2(), y0=9, wave=.9, bend=-.12)], ((-.08, 5.75, 1.95), (.20, 7.0, 2.02), 32), s.rig(key=((-1.2, 4.8, 3.0), 95, (1, .8, .55)), rim=((1.4, 10, 3.3), 120, (.3, .9, .9)), at=(.3, 7.4, 1.5), ly=(7, 10.4, 13.8, 17, 22, 28), world=((.55, .2, .55), .45))
    def fee2(s, t, u):
        y = 7.0; G = dict(at=(-.18, y, 0), yaw=.42); return [s.g(t, lid=.60, gaze=(.30, .16), brow=.35, sad=.95, head=(.14, -.05, .10), **G, **s.HOLD), *s.load(G), s.hall(t, s.hall2(), y0=9, wave=.9, bend=-.12)], ((.06, y - 1.95 + .08 * u, 1.56), (-.19, y, 1.50), 36), s.rig(key=((1.1, y - 2.6, 2.9), 90, (1, .8, .55)), rim=((-1.4, y + 2.4, 3.2), 120, (.3, .9, .9)), at=(-.2, y, 1.4), ly=(y, y + 3.4, y + 6.8, y + 10, y + 15, y + 21), world=((.55, .2, .55), .45))
    def paying(s, t, u):
        lean = sm(.1, .9, u); return [s.c(t, at=(.45, 7.6, 0), yaw=-.40, lid=(.46, .46), eyes=((-.08, -.05), (-.02, -.05)), stalk=((-.06, .25 * lean), (.06, .25 * lean)), reach=(0, -.10 * lean), head=(-.02, .05, 0), hands=((.34, -.70, 1.20), (-.34, -.70, 1.20))), s.hall(t, s.hall2(), y0=9, wave=.9, bend=-.12)], ((-.10, 5.15, 1.82), (.22, 7.0, 1.76), 40), s.rig(key=((-1.2, 4.8, 3.0), 95, (1, .8, .55)), rim=((1.4, 10, 3.3), 120, (.3, .9, .9)), at=(.3, 7.4, 1.5), ly=(7, 10.4, 13.8, 17, 22, 28), world=((.55, .2, .55), .45))
    def beat(s, t, u):
        y = 7.0; G = dict(at=(-.18, y, 0), yaw=.42); q = sm(.25, .6, u); return [s.g(t, lid=.50 + .12 * q, gaze=(.30 - .32 * q, .14 - .40 * q), brow=.05 + .3 * q, sad=.9, head=(.16 - .16 * q, -.05 + .16 * q, 0), **G, **s.HOLD), *s.load(G), s.hall(t, s.hall2(), y0=9, wave=.9, bend=-.12)], ((.06, y - 1.85 + .12 * u, 1.56), (-.19, y, 1.50), 35), s.rig(key=((1.1, y - 2.6, 2.9), 85, (1, .8, .55)), rim=((-1.4, y + 2.4, 3.2), 120, (.3, .9, .9)), at=(-.2, y, 1.4), ly=(y, y + 3.4, y + 6.8, y + 10, y + 15, y + 21), world=((.55, .2, .55), .45), extra=[((-.12, y - .5, 1.32), 3.5, (1, .8, .35), .1)])
    # -- where the hall ends -------------------------------------------------------------------------------------------------
    CW = dict(at=(.38, -.10, 0), yaw=-1.10)
    def core(s):                                                 # where the round door is, and which way it looks
        r = rot('z', s.CW['yaw']); return np.array(s.CW['at']) + r @ np.array([.44, 1.02, 1.30]), r @ np.array([1., 0, 0])
    NIGHT = ((.22, .24, .75), .65)
    def wrig(s, key=((-1.0, -3.4, 3.2), 110, (1, .78, .5)), rim=((.4, 3.0, 3.6), 120, (.5, .7, 1)), at=(.2, 0, 1.4), extra=()): return s.rig(key, rim, at, 0, world=s.NIGHT, extra=extra)
    def lastone(s, t, u):
        p, n = s.core(); G = dict(at=(-1.02, -.45, 0), yaw=1.45); return [s.g(t, big=1.2, lid=.66, gaze=(.20, .02), brow=.3, sad=.7, head=(-.55, .02, 0), hands=((.24, -.20 - .22 * sm(.15, .5, u), .92 + .40 * sm(.15, .5, u)), (-.27, -.12, .92)), grip=('point', 'rest'), **G), s.c(t, core=.35 + .15 * np.sin(5 * t), lid=(.45, .45), eyes=((.9, 0), (-.1, .0)), stalk=((.30, -.25), (0, 0)), head=(.25, 0, 0), smile=.2, **s.CW), s.well().pose(t)], ((.05 + .1 * u, -6.1 + .3 * u, 1.75), (.12, 0, 1.75), 53), s.wrig(extra=[(tuple(p + n * .28), 3.5, (1, .75, .35), .1)])
    def door(s, t, u):
        p, n = s.core(); sd = np.cross([0, 0, 1.], n); return [s.c(t, core=.5 + .2 * np.sin(5 * t), lid=(.45, .45), eyes=((.75, -.05), (.75, -.05)), stalk=((.3, -.35), (.25, -.35)), head=(.62, 0, 0), smile=.35, hands=((.78, .10 + .1 * u, 1.38), (-.45, -.75, 1.12)), grip=('point', 'rest'), **s.CW), s.well().pose(t)], (p + n * (3.6 - .9 * u) - sd * (.62 - .3 * u) + [0, 0, .45], p - sd * (.60 - .35 * u) + [0, 0, .30 - .12 * u], 50), s.wrig(key=((1.6, -3.6, 3.2), 110, (1, .78, .5)), extra=[(tuple(p + n * .28), 4.5, (1, .75, .35), .1)])
    def mad(s, t, u):
        G = dict(at=(-.62, -.55, 0), yaw=1.15); q = sm(.1, .5, u); return [s.g(t, lid=.60, low=.18, gaze=(.10 - .1 * q, -.25 + .42 * q), brow=.45, sad=1.15, head=(-.05, .12 - .14 * q, .05), **G), s.well().pose(t)], ((.42, -1.85 + .08 * u, 1.60), (-.60, -.52, 1.55), 29), s.wrig(key=((.9, -2.6, 2.7), 75, (1, .74, .5)), rim=((-1.8, 1.8, 3.0), 110, (.5, .7, 1)), at=(-.6, -.5, 1.5), extra=[((.35, -.35, 1.5), 4, (1, .78, .35), .12)])
    def pencil(s, t, u):
        q = sm(.02, .25, u); return [s.c(t, lid=(.46 - .06 * q, .46 - .06 * q), eyes=((-.15, -.08), (-.12, -.08)), stalk=((.0, .10 + .12 * u), (0, .10 + .12 * u)), head=(-.05, .03, .08 * np.sin(2.2 * t) * (u < .25)), smile=.45, hands=((.36, -.70, 1.16), (-.36, -.70, 1.16)), at=(.45, .60, 0), yaw=-.45), s.well().pose(t)], ((-.28, -1.95 + .18 * u, 1.80), (.22, .10, 1.90), 36), s.wrig()
    def opens(s, t, u):
        q = sm(.45, 1.0, u); G = dict(at=(-.62, -.55, 0), yaw=1.15); return [s.g(t, lid=.60 + .30 * q, low=.12, gaze=(.05, .05), brow=.45 + .3 * q, sad=1.1, smile=.25 * q, head=(0, -.02, .03), **G), s.well().pose(t)], ((.30, -1.72 + .10 * u, 1.60), (-.58, -.52, 1.56), 27), s.wrig(key=((.9, -2.6, 2.7), 70 - 25 * q, (1, .74, .5)), rim=((-1.8, 1.8, 3.0), 110, (.5, .7, 1)), at=(-.6, -.5, 1.5), extra=[((.42, -.40, 1.52), 4 + 40 * q ** 2, (1, .80, .36), .14)])
    # -- the song --------------------------------------------------------------------------------------------------------------
    def kick(s, t, d=.16):
        b = [x for x in T.BEATS if x <= t + 1e-3]; return float(np.exp(-(t - b[-1]) / d)) if b else 0.
    def nb(s, t): return sum(x <= t + 1e-3 for x in T.BEATS)
    def dive(s, t, u):
        """Through the round door."""
        p, n = s.core(); k = s.kick(t); d = 2.6 * (1 - u) ** 1.6 + .10; op = np.abs(np.sin(np.arange(len(s.clerk.drawers)) * 1.7 + 3 * s.nb(t))) * (.25 + .75 * k); return [s.c(t, core=1.0, open_=op, lid=(.7, .7), eyes=((.9, 0), (.9, 0)), stalk=((.3 + .2 * k, -.35), (.25 + .2 * k, -.35)), head=(.7, -.05, 0), smile=.7, bounce=-.05 * k, **s.CW), s.well().pose(t + 2 * u, out=k)], (p + n * d + np.array([0, 0, .25]) * (1 - u), p, 44 + 18 * u, 1.9 * u * u), s.wrig(key=((1.6, -3.6, 3.2), 100, (1, .78, .5)), extra=[(tuple(p + n * .30), 16 + 10 * k, (1, .75, .35), .1)])
    def screw(s, t, y, h=None, tw=.16, wave=.8, lit=None, out=.34):
        """The hall as a screw round the camera, its drawers going in and out on the drums."""
        h = h or s.H; k = s.kick(t); i = np.arange(h.k); n = s.nb(t); o = out * (.15 + .85 * k) * (np.sin(i * 2.399 + 1.9 * n) > .1) * (.4 + .6 * np.abs(np.sin(i * 1.3 + n))); li = (.9 * k * (np.sin(i * 3.7 + 2.3 * n) > .55)) if lit is None else lit; m = h.pose(o, li, lamps=False); m.V = warp(m.V, 1.6 * t, twist=tw, wave=wave, y0=y - 1.0, bend=0); return m
    def srig(s, y, k, world=((.35, .22, .85), .55)): return s.rig(key=((0, y - .3, 2.9), 42, (1, .8, .55)), rim=((0, y + 3.0, 2.6), 60, (.4, .8, 1)), at=(0, y + 4, 2.5), lamps=130, ly=(y + 2.6, y + 5.6, y + 9, y + 13, y + 18, y + 24), world=world, extra=[((0, y + 7, 2.5), 60 + 60 * k, (1, .45, .55), .2)])
    def fly(s, t, u):
        y = -4 + 14 * u; k = s.kick(t); r = np.random.default_rng(6); um = []; n = s.nb(t) - s.nb(s.shots[23][0])
        for i in range(11):
            a = i * 2.399; R = 1.05 + .55 * (i % 3) / 2; yy = -1.2 + 1.55 * i + 3.0 * u; op = sm(0, 1, (t - T.BEATS[min(8 + (i % 4), len(T.BEATS) - 1)]) / .30) if len(T.BEATS) > 8 else 1; um.append(umbrella(float(op) * (.86 + .14 * k), .8 * t + i).at(rot('y', .5 * np.sin(2 * t + i)) @ rot('x', -.7 + .4 * np.sin(1.7 * t + 2 * i)), (R * np.sin(a + .7 * u), yy, 2.5 + R * np.cos(a + .7 * u)), 1.1))
        return [*um, s.screw(t, y)], ((.12 * np.sin(2 * t), y, 2.5), (.2 * np.sin(1.4 * t), y + 4, 2.5 + .15 * np.cos(1.7 * t)), 72, .55 * u), s.srig(y, k)
    def faces(s, t, u):
        """All these faces: his own, in the drawers, singing."""
        y = 9.0 + 2.6 * u; k = s.kick(t); j = T.R.get('voc', {}).get('jaw', []); q = int((t - T.DROP) * FPS); jw = j[q] if 0 <= q < len(j) else .3 * k; o = []; r = np.random.default_rng(3)
        for i, (a, R, yy, sc) in enumerate(((-.80, .92, 13.6, 3.0), (1.05, .90, 14.1, 3.0), (2.75, .98, 13.9, 3.0), (-2.25, 1.0, 14.6, 3.0), (.1, 1.12, 15.6, 3.2), (2.0, 1.45, 16.6, 3.2), (-1.55, 1.55, 16.4, 3.2), (3.2, 1.6, 17.6, 3.2))):
            pop = sm(0, 1, (t - s.shots[22][0] + .30 - .11 * i) / .22); c = np.array([R * np.sin(a), yy - .5 * pop, 2.5 + R * np.cos(a)]); f = s.guy.face(jaw=min(1, jw * (.8 + .5 * (i % 2))), wide=.2 - .6 * (i % 2), lid=.6 + .25 * (i % 3 == 0), low=.3, brow=.4 * k + .2 * np.sin(i), sad=.5 + .4 * np.sin(i * 2), gaze=(.3 * np.sin(3 * t + i), .2 * np.cos(2 * t + i)), smile=.3 * np.sin(i * 3)); w = [rgb('#ff4f86'), rgb('#19c0b0'), rgb('#ffb02e'), rgb('#6a4fe0')][i % 4]; keep = s.keep = getattr(s, 'keep', None) if getattr(s, 'keep', None) is not None else f.V[:, 2] > -1.32; f.F = f.F[keep[f.F].all(1)]; f.V[:, 2] += .2; Q = rot('y', .22 * np.sin(2.2 * t + i)) @ rot('z', -.25 * np.sin(a))
            o += [f.at(Q, c + [0, -.18, 0], .118 * sc * .88 * (.3 + .7 * pop)), join([box((0, .30, 0), (.40, .30, .46), w * .8, .95, D=(1, 0, 0), sub=2)]).at(Q, c)]
        return [*o, s.screw(t, y, out=.2)], ((0, y, 2.5), (0, y + 4, 2.5), 62, -.35 + .5 * u), s.srig(y, k)
    def rise(s, t, u):
        """He goes up on one of the eleven; the clerk takes the wall."""
        k = s.kick(t); z = 2.2 + 5.2 * u; w = np.sin(np.pi * (T.BEATS and s.nb(t) + (1 - k)) * 1.0); gx = -.35 + .12 * np.sin(2.4 * t); G = dict(at=(gx, 0, z), yaw=.35 + .25 * np.sin(1.3 * t)); hu = (.10, -.16, 1.98); g = s.g(t, lid=.80, low=.15, brow=.7, sad=.4, smile=.95, gaze=(0, .15), head=(0, -.18, .08 * w), hands=(hu, (-.55, -.12, 1.35 + .10 * w)), grip=('hold', 'open'), legs=True, walk=2.2 + .5 * np.sin(3 * t), **G); r = rot('z', G['yaw']); um = umbrella(1, .6 * t).at(r @ rot('y', .10 * w), np.array(G['at']) + r @ np.array([hu[0], hu[1], hu[2] + .50]), 1.45)
        ca = s.clerk.pose(at=(0, 0, 0), open_=np.abs(np.sin(np.arange(len(s.clerk.drawers)) * 1.7 + 3 * s.nb(t))) * k, core=.8, jaw=.35 * k, smile=.9, lid=(.6, .6), eyes=((.1, .1), (-.1, .1)), stalk=((.25 * w, .1), (.25 * w, .1)), hands=((.55, -.70, 1.35 + .16 * w), (-.55, -.70, 1.35 - .16 * w)), grip=('open', 'open'), head=(0, 0, .12 * w), bounce=.05 * k).at(rot('z', -.5) @ rot('y', -.28), (1.12, 1.7, z - 1.25), .92)
        ot = [umbrella(1, t + i).at(rot('y', .3 * np.sin(2 * t + i)), (R * np.sin(a), 1.5 + R * np.cos(a), 1 + q * 1.3 + 2.2 * u), 1.2) for i, (a, R, q) in enumerate(((-1.0, 2.2, 3), (.3, 2.8, 5), (-.5, 3.0, 1), (1.1, 2.6, 6.2), (-1.5, 2.4, 5.4)))]
        W = s.well().pose(t * 1.5 + 6 * u, out=k, lit=.25 * k, clear=True); return [g, um, ca, *ot, W], ((.10 + .3 * np.sin(.8 * t), -4.8, z + .25), (.12, .2, z + 1.42), 50, .10 * np.sin(1.5 * t)), s.wrig(key=((-1.4, -3.4, z + 2.4), 150, (1, .80, .52)), rim=((1.2, 3.2, z + 3), 170, (.6, .6, 1)), at=(0, 0, z + 1.2), extra=[((.4, -1.2, z + .3), 10 + 16 * k, (1, .4, .6), .3)])
    def scribble(s, t, grow, k):
        """What the boy has drawn on the floor, getting up."""
        o = []; cols = [rgb(h) for h in ('#ffe04a', '#3fd8ff', '#ff5a8a', '#8dff6a', '#ff9a3a', '#c08aff')]; r = np.random.default_rng(9)
        for i in range(13):
            a = i * 2.399 + .4; R = .75 + .125 * i; h = grow * (.35 + .75 * ((i * 7) % 5) / 4) * (1 + .22 * k); th = np.linspace(0, 1, 26); c = np.array([R * np.sin(a), .95 + .8 * abs(R * np.cos(a)), .03]); kind = i % 4
            if kind == 0: x = np.stack([.10 * np.sin(th * 14 + t * 2), 0 * th, h * th], 1)                                                      # a spring
            elif kind == 1: q = th * 2 * np.pi; rr = .16 * (1 + .35 * np.cos(5 * q)); x = np.stack([rr * np.cos(q + t), .0 * q, h * .8 + rr * np.sin(q + t)], 1)                                      # a flower / star
            elif kind == 2: q = th * 2 * np.pi; x = np.stack([.24 * np.cos(q) * (1 - .3 * np.sin(q) ** 2), 0 * q, h * .7 + .12 * np.sin(q) + .05 * np.sin(3 * t + i)], 1)                             # a fish
            else: x = np.stack([.18 * np.sin(th * 2 * np.pi), 0 * th, h * th * .9 + .05 * np.sin(th * 20)], 1)
            o.append(tube(c + x * (1, 1, 1), .027, cols[i % 6], 7, .5, E=1.3))
            if kind != 0 and kind != 3: o.append(tube([c, c + [0, 0, max(.02, h * .55)]], .014, cols[(i + 3) % 6], 6, .5, E=1.0))
        return o
    def pen(s, p, R=None, L=.30, k=1.):
        return join([tube([(0, 0, -L / 2), (0, 0, L / 2 - .04)], .015 * k, rgb('#ffc53a'), 8, .4), tube([(0, 0, L / 2 - .04), (0, 0, L / 2)], (.015 * k, .002), rgb('#e8c49a'), 8, .3), tube([(0, 0, -L / 2 - .03), (0, 0, -L / 2)], .016 * k, rgb('#ff4f86'), 8, .3)]).at(R, p)
    def boy(s, t, look, reach, **k):
        """Him, at about nine, on the floor with his drawing."""
        return s.guy.pose(at=(.34, .10, -.30), yaw=-.75, child=1., legs=False, head=(-.15 * look, .30 * (1 - look) - .12 * look, .05), hands=(mix(np.array([.20, -.42, .95]), np.array([.22, -.30, .86]), look), mix(np.array([-.18, -.40, .74]), np.array([-.20, -.50, 1.22]), reach)), grip=('rest', 'open' if reach > .5 else 'hold'), face=dict(lid=.75 * blink(t, 'guy', 0), low=.1, brow=.2 + .6 * look, sad=.45, gaze=(-.2 * look, -.3 + .5 * look), smile=.5 + .5 * look, jaw=.12 * look))
    def kneel(s, t, give, u, smile=.5): G = dict(at=(-.52, -.20, -.42), yaw=1.0); r = rot('z', G['yaw']); h = np.array([.12, -.30 - .12 * give, .98 + .22 * give]); g = s.g(t, lid=.66, low=.12, gaze=(.02, -.30), brow=.5, sad=.95, smile=smile, head=(0, .22, .05), lean=.35, hands=(h, (-.25, -.26, .95)), grip=('hold', 'rest'), legs=False, **G); return g, np.array(G['at']) + r @ (h + [0, -.075, .09])
    def kid(s, t, u):
        k = s.kick(t); look = sm(.45, .75, u); gv = sm(.12, .5, u); g, p = s.kneel(t, gv, u, .35 + .4 * look); return [g, s.boy(t, look, 0.), s.pen(p, rot('y', .5) @ rot('x', .3)), *s.scribble(t, .10 + .25 * u, k), s.well().pose(t + 3, out=.6 * k, lit=.12 * k)], ((.06 - .10 * u, -3.1 + .35 * u, 1.25), (.0, 0, .95), 37), s.wrig(key=((.2, -3.4, 2.2), 95, (1, .80, .52)), extra=[((.05, -.45, .55), 5 + 4 * k, (1, .8, .4), .15)])
    def kid2(s, t, u):
        k = s.kick(t); g, p = s.kneel(t, 1., u, .85); up = sm(.05, 1., u); return [g, s.boy(t, 1., 1.), s.pen(p + [.06 * sm(0, .3, u), .02, .02], rot('y', .5) @ rot('x', .3)), *s.scribble(t, .35 + 1.5 * sm(.05, .75, u), k), s.well().pose(t + 3 + 2 * u, out=k, lit=.3 * k)], ((-.10 + .5 * u, -2.9 - 1.6 * up, 1.25 + .75 * up), (-.05, .15, .95 + .45 * up), 40 + 6 * up), s.wrig(key=((.2, -3.4, 2.2), 95, (1, .80, .52)), extra=[((.05, -.45, .55), 7 + 8 * k, (1, .8, .4), .15), ((-1.2, 1.4, 1.2), 14 * up * (1 + k), (1, .4, .6), .3), ((1.4, 1.6, 1.4), 14 * up * (1 + k), (.3, .8, 1), .3)])
    def back(s, t, u):
        """Echoes in the hallway: every drawer goes home, and he is at the desk about an umbrella."""
        H = s.H; y = H.info[:, 1]; k = s.kick(t); f = sm(-2, 14, y); go = sm(0, .16, u - .05 - .55 * (1 - f)); o = .42 * (1 - go) * np.abs(np.sin(np.arange(H.k) * 2.4)); li = .9 * (1 - go) * (np.sin(np.arange(H.k) * 3.7) > .3); q = sm(.0, .85, u); m = H.pose(o, li); m.V = warp(m.V, .5 * (t - T.END), bend=.10, wave=.6 + 1.0 * (1 - q), twist=.13 * (1 - q), y0=2.5); tt = t - T.END
        gx = sm(.35, .92, u); G = dict(at=(mix(-1.55, -.62, gx), mix(-1.25, -.72, gx), 0), yaw=1.0); wk = 5.4 * t if gx < .98 and u > .33 else None; g = s.g(tt, big=1.2, lid=.66, gaze=(.20, 0), head=(-.38, 0, 0), hands=((.30, -.30, key(u, [(.75, .95), (.96, 1.10)])), (-.27, -.12, .92)), grip=('point', 'rest'), walk=5.4 * t * (1 - sm(.80, .95, u)) if 1 else 0, **G); c = s.c(tt, lid=(.42, .30), eyes=((.25, -.75), (0, -.6)), stalk=((.05, .30), (-.05, .28)), hands=((.45, -.75, 1.10), (-.40, -.85, 1.10)), **s.C0); e = 1 - (1 - u) ** 3
        return [g, c, *s.desk, bell((-.10, -.52, 1.01)), m], ((-.16, mix(-1.9, -5.75, e), mix(2.6, 1.62, e)), (mix(0, .04, e), mix(4, 0, e), mix(2.6, 1.70, e)), mix(66, 50, e), mix(.35, 0, e)), s.rig()

    def at(s, t):
        """-> meshes joined, camera, lights and the world of a moment (people on twos, the camera on ones)."""
        a, b, f = s.of(t); tp = max(a, np.floor(t * 15 + 1e-6) / 15); p, _c, _l = f(tp, (tp - a) / (b - a)); _p, cam, li = f(t, (t - a) / (b - a)) if tp != t else (p, _c, _l); return join(p), cam, li
