"""The shots of "what if everyone you meet is you, later?": a man, his number, and a clerk who is somebody else every time we look."""
import numpy as np
import timeline as T
from kit import *
from dmv import *
from film import key, Film as One

L, FPS = T.T, 30; ME, CL = np.array([-.72, -.85, 0]), np.array([.30, .62, 0]); YM, YC = 1.80, -.35      # where he and the clerk stand, and the way they look
AS = dict(c1='gran', c2='barber', c3='mom', c4='kid', c5='mom', c6='barber', c7='dad', c8='gran')
def say(t, who=None, line=None):
    for i, w, _g, _x in T.LINES:
        if (w == who if line is None else i == line) and i in T.R and L[i][0] - .05 <= t <= L[i][1] + .1:
            r = T.R[i]; k = int(round((t - L[i][0]) * FPS)); return (r['jaw'][k], r['wide'][k]) if 0 <= k < len(r['jaw']) else (0., 0.)
    return 0., 0.
def blink(t, seed):
    r = np.random.default_rng(seed); x, o = 0., 1.
    while x < t + 1: x += r.uniform(1.9, 4.2); o = min(o, 1 - np.exp(-((t - x) / .11) ** 4))
    return o


class Film(One):
    def __init__(s):
        s.p, s.hall, s.dk = everyone(), Hall(), desk(); s.cache = {}; c = lambda k: L[k][0]; e = lambda k: L[k][1]; D = T.DROP; b = T.BARS; q = lambda v: round(v * FPS) / FPS
        s.shots = [(0, s.wide), (c('g1') - .15, s.me1), (c('c2') - .20, s.c2), (c('g2') - .25, s.me2), (c('c3') - .20, s.c3), (e('c3') + .12, s.cards), (c('c4') - .15, s.c4), (c('g4') - .40, s.front), (c('c5') - .15, s.c5), (e('c5') + .22, s.turn), (c('g5') - .30, s.me3), (c('c6') - .18, s.c6), (e('c6') + .25, s.stare), (c('g6') - .45, s.me4), (c('c7') - .50, s.c7), (e('c7') + .25, s.me5), (c('c8') - .30, s.look),
                   (D, s.seat), (b[2], s.ring), (b[4], s.morph), (b[7], s.give), (b[8], s.photo), (b[9], s.home)]
        s.shots = [(q(a), q(n), f) for (a, f), n in zip(s.shots, [x[0] for x in s.shots[1:]] + [T.END])]
    def keep(s, k, f):
        if k not in s.cache: s.cache[k] = f()
        return s.cache[k]
    # -- people ----------------------------------------------------------------------------------------------------------
    def person(s, who, t, jaw=0., wide=0., lid=.68, brow=.15, sad=.35, gaze=(0, 0), head=(0, 0, 0), smile=.2, big=1., hands=((.27, -.20, .95), (-.27, -.20, .95)), grip=('rest', 'rest'), seed=1, legs=True, walk=None, child=0., lean=0.):
        """At 0, looking along -y."""
        hd = np.asarray(head, float) + [.02 * np.sin(1.3 * t + seed), .035 * jaw + .012 * np.sin(1.9 * t + seed), .015 * np.sin(1.1 * t + 2 * seed)]; return s.p[who].pose(hands=hands, grip=grip, head=hd, big=big, legs=legs, walk=walk, child=child, lean=lean, breathe=np.sin(1.6 * t + seed), face=dict(jaw=jaw, wide=wide, lid=lid * blink(t, 40 + seed), low=.3, brow=brow + .2 * jaw, sad=sad, gaze=gaze, smile=smile, far=big >= 1.2))
    def man(s, t, at=ME, yaw=YM, num=True, **k):
        j, w = say(t, 'man'); h = k.pop('hands', ((.18, -.34, 1.12), (-.27, -.18, .93))); r = rot('z', yaw); o = [s.person('man', t, max(j, k.pop('jaw', 0)), w, seed=1, hands=h, grip=k.pop('grip', ('hold', 'rest')), **k).at(r, at)]
        if num: o.append(ticket().at(r @ rot('x', -.3), np.asarray(at) + r @ (np.asarray(h[0]) + [0, -.10, .08]), 1.25))
        return o
    def clerk(s, t, line, who=None, at=CL, yaw=YC, **k): j, w = say(t, line=line); k = {**dict(hands=((.34, -.40, 1.10), (-.34, -.40, 1.10)), smile=.3, legs=False), **k}; return s.person(who or AS[line], t, j, w, seed=5 + len(who or AS[line]), **k).at(rot('z', yaw), at)
    def queue(s, t, spin=0., look=0., skip=0):
        """Everybody who is waiting, up the wall and across the ceiling. look: they have all turned to him."""
        names = ['gran', 'guy', 'mom', 'kid', 'barber', 'dad']
        def make(l): return [s.person(n, 1. + i, lid=.75, brow=.3 * l, smile=.1, big=1.2, gaze=(0, .05), hands=((.18, -.32, 1.10), (-.26, -.18, .93)), grip=('hold', 'rest'), seed=20 + i) for i, n in enumerate(names)]
        P = s.keep('queue%d' % (look > .5), lambda: make(look > .5)); o = []
        for i in range(13): th = .62 + .435 * i + spin; y = 1.5 + .16 * i + .25 * np.sin(2.2 * i); R, p = s.hall.seat(th, y, mix(1.45, .15, look) + .10 * np.sin(.9 * t + 1.7 * i)); o.append(P[(i * 5 + 1) % 6].at(R @ rot('y', .03 * np.sin(1.2 * t + i)), p, .92))
        return o
    @staticmethod
    def rig(face=(-.72, -.85, 1.62), f=95, frm=(-.9, -2.9, 2.2), key=((1.6, -2.6, 3.3), 95, (1, .86, .92)), at=(.2, .4, 1.5), deep=150, world=((.42, .50, .72), .62), extra=()):
        ex = list(extra) + [((0, 0, -9), 0, (1, 1, 1), .1)] * (3 - len(extra)); return [('his', 'SPOT', frm, f, (1, .92, .80), .12, face, 26), ('key', 'AREA', key[0], key[1], key[2], .8, at), ('rim', 'AREA', (-1.9, 2.0, 3.4), 90, (1, .45, .75), .7, at), ('mid', 'POINT', (0, 3.4, CZ + .2), deep, (1, .88, .60), .5, None), ('far', 'POINT', (0, 9.5, CZ), deep * 1.3, (1, .50, .75), .5, None)] + [('x%d' % i, 'POINT', p, e, c, r, None) for i, (p, e, c, r) in enumerate(ex)], world
    CAM = ((-.32, -4.30, 1.62), (-.08, .4, 1.98), 60)
    def set(s, t, **k): return [*s.hall.pose(), s.dk, *s.queue(t, **k)]
    def wide(s, t, u): return [*s.man(t, big=1.35, head=(-.42, .0, 0), gaze=(.16, .05), lid=.78, brow=.3 * sm(.4, .8, t)), s.clerk(t, 'c1', big=1.3, gaze=(-.08, 0)), *s.set(t, spin=.02 * t)], ((s.CAM[0][0], s.CAM[0][1] + .25 * u, s.CAM[0][2]), s.CAM[1], s.CAM[2]), s.rig()
    def _me(s, t, u, d=1.30, fov=36, push=.08, side=-.50, look=0., spin=0., **k): p = ME + [0, 0, 1.62]; q = rot('z', YM + side) @ np.array([0, -1., 0]); r = lambda v: tuple(p + rot('z', YM + side) @ np.array(v, float)); return [*s.man(t, **k), *s.set(t, look=look, spin=spin + .02 * t)], (tuple(p + q * (d - push * u) + [0, 0, .02]), tuple(p), fov), s.rig(face=tuple(p), f=34, frm=r((.7, -1.7, .7)), key=(r((-1.3, -1.5, 1.0)), 32, (1, .86, .92)), at=tuple(p))
    def _cl(s, t, u, line, d=1.45, fov=37, push=.10, side=-.10, more=(), look=0., **k): p = CL + [0, 0, 1.58]; q = rot('z', YC + side) @ np.array([0, -1., 0]); r = lambda v: tuple(p + rot('z', YC + side) @ np.array(v, float)); return [s.clerk(t, line, **k), *s.set(t, look=look, spin=.02 * t), *more], (tuple(p + q * (d - push * u) + [0, 0, .04]), tuple(p + [0, 0, -.04]), fov), s.rig(face=tuple(p), f=36, frm=r((-.8, -1.8, .7)), key=(r((1.3, -1.6, 1.0)), 34, (1, .86, .92)), at=tuple(p))
    def me1(s, t, u): return s._me(t, u, brow=.2, lid=.6, smile=.1)
    def c2(s, t, u): return s._cl(t, u, 'c2', lid=.62, smile=.7, brow=.3)
    def me2(s, t, u): return s._me(t, u, spin=.5 * u, brow=.35, sad=.6, lid=.62, smile=0, head=(0, .02, .04))
    def c3(s, t, u): return s._cl(t, u, 'c3', lid=.6, brow=.5, smile=.4, head=(0, .02, .08 * u))
    def faces(s, t): return s.keep('faces', lambda: [licence(s.p[n].face(lid=.75, smile=.1, brow=.1, gaze=(0, 0))) for n in ('gran', 'man', 'barber', 'mom', 'kid', 'dad', 'guy')])
    def cards(s, t, u):
        """The drawer has no bottom, and it is all licences."""
        P = s.faces(t); o = []; r = np.random.default_rng(4)
        for i in range(46): row, col = i // 5, i % 5; z = 1.5 - .47 * row + .9 * u; o.append(P[(i * 3 + row) % 7].at(rot('y', .05 * np.sin(i * 2.1 + t)), ((col - 2) * .68 + .12 * np.sin(row * 1.7), .8 + .035 * np.sin(3 * i) + .06 * row, z), .98))
        return [*o, box((0, 1.6, 0), (5, .05, 6), MAG * .55, 1.1, sub=20)], ((0, -1.55 + .25 * u, .15), (0, .8, .05), 50), s.rig(face=(0, .8, 0), f=0, key=((-1.0, -1.6, 1.8), 48, (1, .90, .86)), at=(0, .8, 0), deep=0)
    def c4(s, t, u): return s._cl(t, u, 'c4', smile=.55, brow=.35, lid=.72, head=(0, 0, -.08))
    FR = np.array([.72, -1.35, 0])
    def lady(s, t, back=1., **k): return s.person('mom', t, seed=9, hands=((.16, -.36, 1.12), (-.16, -.36, 1.08)), grip=('hold', 'rest'), **k).at(rot('z', mix(.25, 2.9, back)), s.FR)
    def front(s, t, u): return [*s.man(t, big=1.3, head=(-.25, .02, 0), gaze=(.10, 0), brow=-.2, sad=0, smile=0), s.lady(t, big=1.2, head=(0, .25, 0)), s.clerk(t, 'c4', 'mom', big=1.2), *s.set(t, spin=.02 * t)], ((-.02, -4.3 + .1 * u, 1.66), (.02, .2, 1.72), 55), s.rig()
    def c5(s, t, u): return s._cl(t, u, 'c5', brow=.55, smile=.6, lid=.6, d=1.25)
    def turn(s, t, u):
        """The one in front turns round, and it is him in there."""
        q = sm(.10, .6, u); p = s.FR + [0, 0, 1.60]; return [s.lady(t, 1 - q, lid=.8, brow=.35 * q, smile=.35 * q, sad=.6), *s.set(t, spin=.02 * t)], (tuple(p + [-.28, -1.18 + .22 * u, .03]), tuple(p), 35), s.rig(face=tuple(p), f=34, frm=tuple(p + [-.9, -1.6, .7]), key=(tuple(p + [1.2, -1.5, 1.]), 32, (1, .86, .92)), at=tuple(p))
    def me3(s, t, u): return s._me(t, u, d=1.15, brow=.55, sad=.7, lid=.8, smile=0, head=(.06, .0, .06), spin=-.6 * u)
    def c6(s, t, u): return s._cl(t, u, 'c6', brow=.1, smile=.45, lid=.52, d=1.3)
    def stare(s, t, u): return [*s.man(t, big=1.35, lid=.85, head=(-.50, -.04, 0), gaze=(.05, .12), brow=.5, sad=.9, smile=0), s.clerk(t, 'c6', big=1.3), *s.set(t, look=1., spin=.02 * t)], ((-.30, -4.2 + .2 * u, 1.70), (.0, .4, 2.35), 70), s.rig()
    def me4(s, t, u): return s._me(t, u, d=1.0, fov=34, push=.10, look=1., brow=.45, sad=1.25, lid=.64, smile=0, head=(.02, .05, .04), gaze=(0, -.06))
    def c7(s, t, u): return s._cl(t, u, 'c7', d=1.15, fov=35, push=.28, brow=.2, sad=1.0, lid=.50, smile=.35, head=(0, .06, .05), look=1.)
    def me5(s, t, u): return s._me(t, u, d=.92, fov=33, push=.10, look=1., brow=.5, sad=1.3, lid=mix(.62, .50, sm(.2, .7, u)), smile=.30 * sm(.4, 1., u), head=(.02, .05 + .06 * sm(.2, .8, u), .05), gaze=(0, -.10))
    def look(s, t, u): q = sm(.80, 1., u); return [camera(q).at(rot('z', .15), (-.52, -.30, 1.42)), s.clerk(t, 'c8', at=CL + [.02, .1, 0], big=1.1, smile=.9, lid=.7, hands=((.30, -.38, 1.12), (-.62, -.30, 1.42)), grip=('rest', 'open'), head=(-.12, 0, .08)), *s.set(t, look=1., spin=.02 * t)], ((-.16, -2.25 + .22 * u, 1.62), (-.03, .3, 1.50), 47), s.rig(face=(.32, .7, 1.6), f=40, extra=[((-.52, -.85, 1.50), 24 * q, (1, .95, .85), .1)])
    # -- the song --------------------------------------------------------------------------------------------------------------
    def srig(s, p, k): p = np.asarray(p, float); return s.rig(face=tuple(p), f=0, key=(tuple(p + [1.6, -2.6, 1.6]), 95, (1, .86, .92)), at=tuple(p), deep=190 + 120 * k, extra=[(tuple(p + [-1.2, -1.2, .3]), 9 + 10 * k, (1, .35, .65), .2)])
    def seat(s, t, u):
        """Please have a seat."""
        k = s.kick(t); z = .15 + 2.2 * u ** 1.4; Q = rot('z', 2.75 + 1.2 * u) @ rot('x', .10 * np.sin(2 * t)); at = np.array([-.25, -.6 + .8 * u, z]); m = s.person('man', t, legs=False, big=1.15, lid=.85, brow=.7, sad=.5, smile=.3 * u, jaw=.25 * k, hands=((.40, -.22, 1.0 + .1 * k), (-.40, -.22, 1.0 + .1 * k)), grip=('open', 'open')).at(None, (0, 0, -.36)); return [join([m, chair4()]).at(Q, at), s.clerk(t, 'c8', big=1.15, smile=1., head=(0, -.25 * u, 0)), *s.set(t, look=1., spin=.9 * u + .1 * k)], ((-.30 + .4 * u, -4.35 + .5 * u, 1.62 + 1.1 * u), (-.1, .3, 2.0 + 1.0 * u), 64, .25 * u), s.srig((0, -.3, 1.6 + z * .6), k)
    def ring(s, t, u):
        """A queue with no front."""
        k = s.kick(t); y = -2.6 + 5.2 * u; q = s.queue(t, spin=1.5 * u, look=.0); b = [m.at(None, (0, 3.2 * n, 0)) for n in (0, 1, 2, 3) for m in q[n % 2::2]]; return [*s.hall.pose(), *b], ((.5 * np.sin(1.4 * t), y, CZ + .3 * np.cos(1.1 * t)), (.2 * np.sin(t), y + 4, CZ), 76, .9 * u), s.srig((0, y + 1.5, CZ), k)
    def morph(s, t, u):
        """The photo. The eyes stay where they are; everybody else goes through them."""
        k = s.kick(t); n = s.nb(t); names = ['man', 'gran', 'barber', 'mom', 'kid', 'dad', 'guy']; o = []; v = T.R.get('voc', {}).get('jaw', []); i = int((t - T.DROP) * FPS); j = v[i] if 0 <= i < len(v) else .2 * k
        for h, nm in enumerate(names):
            on = 1. if names[n % 7] == nm else 1e-4; f = s.p[nm].face(jaw=j, lid=.72, brow=.2 + .4 * k, smile=.35, sad=.4, gaze=(0, 0)); f.V = f.V / s.p[nm].L['head']; o.append(f.at(rot('y', .05 * np.sin(np.pi * n)), (0, 0, 1.5), .30 * on * (1 + .04 * k)))
        bg = [BUTTER, CYAN, MAG]; o += [box((0, .75, 1.5), (3, .04, 3), INK, 1., sub=8)] + [box((0, .70 - .015 * q, 1.5), (.98 - .16 * q, .012, 1.5 - .22 * q), bg[(n + q) % 3], 1., .25 + .15 * k, sub=8) for q in range(4)]; return o, ((0, -1.62 + .18 * u, 1.5), (0, 0, 1.48), 40, .04 * np.sin(1.3 * t)), s.rig(face=(0, 0, 1.5), f=30, frm=(-1.0, -1.9, 2.1), key=((1.2, -1.6, 2.4), 36, (1, .88, .88)), at=(0, 0, 1.5), deep=0)
    def give(s, t, u):
        """He gets up, and gives his seat to an old man with his eyes."""
        k = s.kick(t); q = sm(.15, .75, u); a = s.person('man', t, big=1.15, smile=.9, brow=.4, lid=.7, head=(-.2, .10, 0), hands=((.30, -.40, 1.05), (-.34, -.46, 1.15)), grip=('rest', 'open')).at(rot('z', .95), (-.52, -.75, 0)); d = s.person('dad', t, big=1.15, legs=False, smile=.8, sad=.8, brow=.4, lid=.62, head=(.25, -.08, 0)).at(rot('z', -.35), (.42, -.55, mix(-.12, -.36, q))); return [a, d, chair4().at(rot('z', -.35), (.42, -.55, 0)), *s.hall.pose(), *s.queue(t, look=1., spin=.3 * u)], ((-.05, -3.7 + .2 * u, 1.45), (-.05, .2, 1.45), 52), s.srig((-.1, -.8, 1.4), k)
    def photo(s, t, u):
        """Everybody, at last, in one picture."""
        k = s.kick(t); o = []; w = .10 * np.sin(np.pi * s.nb(t))
        for i, (nm, x, y, z) in enumerate((('man', 0, -.7, 0), ('gran', -.66, -.5, 0), ('mom', .66, -.5, 0), ('dad', -.40, .1, .34), ('barber', .42, .1, .34), ('kid', -1.10, .2, .30), ('guy', 1.12, .2, .30))): o.append(s.person(nm, t, big=1.3, legs=True, lid=.75, smile=1., brow=.4, jaw=.15 * k, head=(-x * .15, 0, w * (-1) ** i), seed=60 + i).at(rot('z', -x * .15), (x, y, z)))
        return [*o, *s.hall.pose(), *s.queue(t, look=1., spin=.4 * u)], ((0, -3.7 + .35 * u, 1.70), (0, 0, 1.62), 50), s.srig((0, -.6, 1.6), k)
    def home(s, t, u):
        """Number one."""
        tt = t - T.END; e = 1 - (1 - sm(0, .92, u)) ** 2; q = 1 - e; return [*s.man(tt, big=1.35, lid=.78, head=(-.42 * e, .0, 0), gaze=(.16 * e, .05)), s.clerk(tt, 'c1', big=1.3, gaze=(-.08, 0)), *s.set(tt, spin=.02 * tt + 1.4 * q, look=0.)], ((mix(0, s.CAM[0][0], e), mix(-1.2, s.CAM[0][1], e), mix(CZ, s.CAM[0][2], e)), tuple(mix(np.array([0, 3.5, CZ]), np.array(s.CAM[1]), e)), mix(78, s.CAM[2], e), 1.2 * q), s.rig()
