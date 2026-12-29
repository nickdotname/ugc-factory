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
    BUSY = ('seat', 'morph', 'ring', 'photo', 'home')
    def __init__(s):
        s.p, s.hall, s.dk = everyone(), Hall(), desk(); s.cache = {}; c = lambda k: L[k][0]; e = lambda k: L[k][1]; D = T.DROP; b = T.BARS; q = lambda v: round(v * FPS) / FPS
        B = T.BEATS; s.shots = [(0, s.wide), (c('g1') - .15, s.me1), (c('c2') - .20, s.c2), (c('g2') - .25, s.me2), (c('c3') - .20, s.c3), (e('c3') + .12, s.cards), (c('c4') - .15, s.c4), (c('g4') - .40, s.front), (c('c5') - .15, s.c5), (e('c5') + .25, s.stare), (c('g6') - .45, s.me4), (c('c7') - .50, s.c7), (e('c7') + .25, s.me5), (c('c8') - .30, s.look),
                   (D, s.seat), (b[1], s.morph), (B[12], s.ring), (b[4], s.photo), (b[5], s.home)]
        s.words = s.sung()
        s.shots = [(q(a), q(n), f) for (a, f), n in zip(s.shots, [x[0] for x in s.shots[1:]] + [T.END])]
    def keep(s, k, f):
        if k not in s.cache: s.cache[k] = f()
        return s.cache[k]
    # -- the song's words and its hits -------------------------------------------------------------------------------------
    def sung(s):
        """[(from, to, text, row, x, chunk's width)]: three words or so at a time, each one there when it is sung."""
        import json, os
        L_ = json.load(open(os.path.join(T.HERE, '..', 'songs', T.SONG, 'lines.json'))); o = []
        for end, ws in L_:
            ws = [(w.strip(',.'), T.at(t)) for w, t in ws if T.S_IN - .05 <= t < T.S_END - .1 and ws[0][1] > T.S_IN - .05]; ws = [(('s***' if w.lower() == 'shit' else w), t) for w, t in ws]; k = 0
            while k < len(ws): n = 3 if len(ws) - k != 4 else 2; o.append(ws[k:k + n]); k += n
        out = []
        for i, c in enumerate(o):
            stop = o[i + 1][0][1] if i + 1 < len(o) else T.END - .15; wd = [word(w)[1] for w, _t in c]; tot = sum(wd) + .56 * (len(c) - 1); x = -tot / 2
            for (w, t), d in zip(c, wd): out.append((t, stop, w, x + d / 2, max(tot, 3.2))); x += d + .56
        return out
    # how much higher than its shot's row a phrase stands (in half heights), so that no word covers a face: found with a scan of every second frame
    LIFT = {'remain': -.10, "Trippin'": -.05, 'and gives': .60, 'the stained': 1.10}
    def say_(s, t, cam, y=-.40, size=.72):
        """The words stand in the room in front of the camera, and jump when they are sung. Every word of the shot is always there (tiny when it is not its turn), so the strokes on it stay."""
        a, b, _f = s.of(t); eye_, at, fov = [np.asarray(x, float) for x in cam[:3]]; f = unit(at - eye_); r = unit(np.cross(f, [0, 0, 1.])); u = np.cross(r, f); ro = cam[3] if len(cam) > 3 else 0.; r, u = r * np.cos(ro) + u * np.sin(ro), u * np.cos(ro) - r * np.sin(ro); d = .9; h = 2 * d * np.tan(np.radians(float(fov)) / 2); w = h * 9 / 16; o = []
        for t0, t1, txt, x, tot in s.words:
            if t1 < a or t0 > b: continue
            k = w * size / tot; on = float(t0 - .04 <= t < t1 - .04); pop = 1 + .12 * np.exp(-(max(0, t - t0) / .09) ** 1.5); first = [w for w in s.words if w[1] == t1]; y_ = y + next((v for q, v in s.LIFT.items() if ' '.join(w[2] for w in first).startswith(q)), 0.); p = eye_ + f * d + r * x * k + u * (y_ * h / 2 + .012 * h * s.kick(t)); o.append(word(txt)[0].at(np.stack([r, f, u], 1), p, k * (pop if on else 1e-4)))
        return o
    def pulse(s, t):
        """How far the strokes turn, and how often all of them have been laid again."""
        return (1 + 2.6 * s.kick(t, .13), s.nb(t)) if t >= T.DROP - 1e-6 else (1., 0)
    def jaw(s, t): v = T.R.get('voc', {}).get('jaw', []); i = int((t - T.DROP) * FPS); return min(.72, .78 * v[i]) if 0 <= i < len(v) else .3 * s.kick(t)
    def turned(s, t, y):
        """The hall is rings, and every beat they click round, neighbours against each other."""
        if t < T.DROP: return 0 * np.asarray(y)
        n = s.nb(t); e = float(sm(0, .16, t - (T.BEATS[n - 1] if n else t))); z = lambda q: 1. if q % 2 else -1.; return .24 * np.sin(1.1 * np.asarray(y) + .6) * mix(z(n - 1) if n > 1 else 0., z(n), e) + .035 * (n - 1 + e)
    def room(s, t, bend=0., **q):
        """The hall while the song is in: its rings turn on the beat, it breathes in on the hit, its queue is singing."""
        k = s.kick(t); o = []
        for m in s.hall.pose(): V = m.V.copy(); a = s.turned(t, V[:, 1]); x, z = V[:, 0], V[:, 2] - CZ; g = 1 - .045 * k * (V[:, 1] < 14); V[:, 0], V[:, 2] = (x * np.cos(a) - z * np.sin(a)) * g, CZ + (x * np.sin(a) + z * np.cos(a)) * g; o.append(Mesh(V, m.F, m.C, m.D, m.S, m.E * (1 + .15 * k)))
        o += s.choir(t, **q)
        if bend:
            for m in o: e = np.maximum(m.V[:, 1] - 1.5, 0); m.V = m.V + np.stack([bend * .30 * e * np.sin(.55 * e - 2.4 * t), 0 * e, bend * .22 * e * np.cos(.48 * e - 2.0 * t)], 1)
        return o
    def choir(s, t, spin=0., n=13, y0=1.5, dy=.16):
        names = ['gran', 'guy', 'mom', 'kid', 'barber', 'dad']; k, j = s.kick(t), s.jaw(t); w = np.sin(np.pi * s.nb(t)); P = [s.person(nm, t, jaw=min(1, j * (.8 + .06 * i)), wide=.1, lid=.75, brow=.35 + .4 * k, smile=.5, big=1.25, head=(0, -.10 * j, .14 * w * (-1) ** i), hands=((.40, -.34, 1.15 + .18 * k), (-.40, -.34, 1.15 + .18 * k)), grip=('open', 'open'), seed=20 + i) for i, nm in enumerate(names)]; o = []
        for i in range(n): y = y0 + dy * i + .25 * np.sin(2.2 * i); th = .62 + .435 * i + spin; R, p = s.hall.seat(th + float(s.turned(t, y)) * -1, y, .15); o.append(P[(i * 5 + 1) % 6].at(R, p * (1, 1, 1), .92 * (1 + .03 * k)))
        return o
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
    def wide(s, t, u): return [*s.man(t, big=1.4, head=(-.88, .0, 0), gaze=(.25, .04), lid=.78, brow=.3 * sm(.4, .8, t)), s.clerk(t, 'c1', big=1.3, gaze=(-.08, 0)), *s.set(t, spin=.02 * t)], ((s.CAM[0][0], s.CAM[0][1] + .25 * u, s.CAM[0][2]), s.CAM[1], s.CAM[2]), s.rig()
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
    def stare(s, t, u): return [*s.man(t, big=1.35, lid=.85, head=(-.88, -.04, 0), gaze=(.05, .12), brow=.5, sad=.9, smile=0), s.clerk(t, 'c6', big=1.3), *s.set(t, look=1., spin=.02 * t)], ((-.30, -4.2 + .2 * u, 1.70), (.0, .4, 2.35), 70), s.rig()
    def me4(s, t, u): return s._me(t, u, d=1.0, fov=34, push=.10, look=1., brow=.45, sad=1.25, lid=.64, smile=0, head=(.02, .05, .04), gaze=(0, -.06))
    def c7(s, t, u): return s._cl(t, u, 'c7', d=1.15, fov=35, push=.28, brow=.2, sad=1.0, lid=.50, smile=.35, head=(0, .06, .05), look=1.)
    def me5(s, t, u): return s._me(t, u, d=.92, fov=33, push=.10, look=1., brow=.5, sad=1.3, lid=mix(.62, .50, sm(.2, .7, u)), smile=.30 * sm(.4, 1., u), head=(.02, .05 + .06 * sm(.2, .8, u), .05), gaze=(0, -.10))
    def look(s, t, u): q = sm(.80, 1., u); return [camera(q).at(rot('z', .15), (-.52, -.30, 1.42)), s.clerk(t, 'c8', at=CL + [.02, .1, 0], big=1.1, smile=.9, lid=.7, hands=((.30, -.38, 1.12), (-.62, -.30, 1.42)), grip=('rest', 'open'), head=(-.12, 0, .08)), *s.set(t, look=1., spin=.02 * t)], ((-.16, -2.25 + .22 * u, 1.62), (-.03, .3, 1.50), 47), s.rig(face=(.32, .7, 1.6), f=40, extra=[((-.52, -.85, 1.50), 24 * q, (1, .95, .85), .1)])
    # -- the song --------------------------------------------------------------------------------------------------------------
    def srig(s, p, k): p = np.asarray(p, float); return s.rig(face=tuple(p), f=0, key=(tuple(p + [1.6, -2.6, 1.6]), 95, (1, .86, .92)), at=tuple(p), deep=210 + 25 * k, extra=[(tuple(p + [-1.2, -1.2, .3]), 11 + 4 * k, (1, .35, .65), .2)])
    def song(s, t, meshes, cam, li, y=-.40): return [*meshes, *s.say_(t, cam, y)], cam, li
    def seat(s, t, u):
        """Now you're coming back: the seat takes off, and everybody on the walls is singing it to him."""
        k, j = s.kick(t), s.jaw(t); z = .10 + 2.0 * u ** 1.3; Q = rot('z', -.45 + 1.0 * u) @ rot('x', .10 * np.sin(2 * t)); m = s.person('man', t, legs=False, big=1.25, lid=.88, brow=.7, sad=.6, smile=.3 * u, jaw=.8 * j * sm(.45, .7, u), hands=((.42, -.24, 1.0 + .16 * k), (-.42, -.24, 1.0 + .16 * k)), grip=('open', 'open')).at(None, (0, 0, -.36)); cam = ((-.15 + .3 * u, -3.7 + .3 * u, 1.75 + 1.3 * u), (0, .3, 2.0 + 1.1 * u), 64, .22 * u)
        return s.song(t, [join([m, chair4()]).at(Q, (0, -.5 + .5 * u, z)), *s.room(t, spin=.5 * u)], cam, s.srig((0, -.3, 1.6 + z * .6), k))
    def morph(s, t, u):
        """Story repeats itself. The eyes and the voice stay; on every beat it is somebody else's face round them, and the last one is his father's."""
        k, j = s.kick(t), s.jaw(t); a = s.of(t)[0]; n = s.nb(t) - s.nb(a + .01); names = ['man', 'gran', 'mom', 'kid', 'barber', 'dad']; w = np.sin(np.pi * (n + .5)); o = []
        for nm in names: f = s.p[nm].face(jaw=j, wide=.1, lid=.74, brow=.25 + .5 * k, smile=.4, sad=.6, gaze=(0, 0)); f.V = f.V / s.p[nm].L['head']; o.append(f.at(rot('y', .07 * w) @ rot('x', -.06 * j), (0, 0, 1.56), .30 * (1 + .07 * k) * (1. if nm == names[min(n, 5)] else 1e-4)))
        bg = [BUTTER, CYAN, MAG]; m = max(n, 0); o += [box((0, .75, 1.5), (3, .04, 3), INK, 1., sub=8)]
        for q in range(6): r = 1.45 - .22 * q + .05 * k; th = np.linspace(0, 2 * np.pi, 60); o.append(Mesh(np.concatenate([[[0, .70 - .02 * q, 1.56]], np.stack([r * np.cos(th) * .8, 0 * th + .70 - .02 * q, 1.56 + r * np.sin(th)], 1)]), [(0, i + 1, i + 2) for i in range(59)], bg[q % 3], (1, 0, .4), 1.0, .25))
        cam = ((0, -1.74 + .16 * u, 1.46), (0, 0, 1.33), 43, .05 * w); return s.song(t, o, cam, s.rig(face=(0, 0, 1.55), f=34, frm=(-1.0, -1.9, 2.1), key=((1.2, -1.6, 2.4), 38, (1, .88, .88)), at=(0, 0, 1.5), deep=0), -.43)
    def ring(s, t, u):
        """Looking at the wall, and the bends: a queue with no front, and he walks past all of himself."""
        k = s.kick(t); y = -1.6 + 3.6 * u; wk = 6. * t; m = s.person('man', t, walk=wk, big=1.25, smile=.6, brow=.5, lid=.8, jaw=.8 * s.jaw(t), head=(-.35, -.05, .1 * np.sin(wk))); R, p = s.hall.seat(-.42 + .85 * u, y + 3.0, -.45); cam = ((.4 * np.sin(1.4 * t), y, CZ + .2 * np.cos(1.1 * t)), (.2 * np.sin(t), y + 4, CZ - .35), 74, .8 * u - .3); return s.song(t, [m.at(R, p, 1.), *s.room(t, bend=.55, spin=-.8 * u, n=17, y0=4.9, dy=.42)], cam, s.srig((0, y + 1.5, CZ), k))
    def photo(s, t, u):
        """Everybody, at last, in one picture: all of him, singing, straight into the lens. His father has the seat."""
        k, j = s.kick(t), s.jaw(t); w = np.sin(np.pi * s.nb(t)); w = .13 * (1 if s.nb(t) % 2 else -1); o = []
        for i, (nm, x, y, z) in enumerate((('gran', -.68, -.45, 0), ('mom', .68, -.45, 0), ('barber', -.42, .15, .34), ('kid', .44, .15, .34), ('guy', -1.12, .25, .28))): o.append(s.person(nm, t, big=1.35, lid=.78, smile=.8, brow=.5, jaw=j, wide=.1, head=(-x * .15, -.08 * j, w * (-1) ** i), hands=((.34, -.34, 1.10 + .2 * k), (-.34, -.34, 1.10 + .2 * k)), grip=('open', 'open'), seed=60 + i).at(rot('z', -x * .15), (x, y, z)))
        o += [s.person('dad', t, legs=False, big=1.3, lid=.74, smile=.95, sad=.8, brow=.5, jaw=j, head=(.08, -.06 * j, w * .5)).at(None, (-.10, -.75, -.34)), chair4().at(None, (-.10, -.75, 0)), s.person('man', t, big=1.35, lid=.8, smile=.95, sad=.6, brow=.5, jaw=j, head=(.10, .04, -w * .6), hands=((.24, -.24, 1.0), (-.26, -.36, 1.28)), grip=('rest', 'open')).at(rot('z', -.10), (.34, -.25, .05))]
        cam = ((0, -4.0 + .7 * u, 1.62), (0, 0, 1.50), 50 + 4 * k, .03 * w); return s.song(t, [*o, *s.room(t, spin=.4 * u)], cam, s.srig((0, -.8, 1.6), k), -.42)
    def home(s, t, u):
        """An insane lens: back out of it, the clerk going through all of them on the beat, to number one."""
        tt = t - T.END; e = 1 - (1 - sm(0, .92, u)) ** 2; q = 1 - e; names = ['man', 'dad', 'kid', 'gran']; n = min(3, s.nb(t) - s.nb(s.of(t)[0] + .01)); j = s.jaw(t) * float(sm(.98, .85, u)); C = [s.person(nm, tt, jaw=j, seed=5 + 4, big=1.3, gaze=(-.08, 0), legs=False, smile=.3, hands=((.34, -.40, 1.10), (-.34, -.40, 1.10))).at(rot('z', YC), CL, 1. if nm == names[n] else 1e-4) for nm in names]
        for m, nm in zip(C, names): 
            if nm != names[n]: m.V = m.V * 1e-4 + CL
        cam = ((mix(0, s.CAM[0][0], e), mix(-1.2, s.CAM[0][1], e), mix(CZ, s.CAM[0][2], e)), tuple(mix(np.array([0, 3.5, CZ]), np.array(s.CAM[1]), e)), mix(84, s.CAM[2], e), 1.1 * q)
        return s.song(t, [*s.man(tt, big=1.4, lid=.78, head=(-.88 * e, .0, 0), gaze=(.25 * e, .04)), *C, *s.set(tt, spin=.02 * tt + 1.4 * q, look=0.)], cam, s.rig(), -.42)
