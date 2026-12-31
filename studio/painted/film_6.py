"""The shots of "don't pull it": there is a thread in the air. It is holding everything up, and somebody has the other end."""
import numpy as np
import timeline as T
from kit import *
from film_4 import Film as Four, say
from dmv import everyone
from flat import *
L, FPS = T.T, 30; HE, SHE = np.array([-.48, .10, 0]), np.array([.46, .10, 0]); SZ = -.42; GRIP = np.array([-.14, -.42, 1.12])      # the two on the sofa; where he holds the thread
VOID = rgb('#0b0a2a')


class Film(Four):
    BUSY = ('pull', 'goes', 'her', 'dark', 'off', 'tunnel', 'balls', 'other', 'again')
    def __init__(s):
        s.p = everyone(); s.p['man'].L.update(coat=rgb('#e8a81c'), coat2=rgb('#ffe9a8'), coatd=rgb('#9a5a0a')); s.yarn = YarnRoom(); s.cache = {}; c = lambda k: L[k][0]; e = lambda k: L[k][1]; q = lambda v: round(v * FPS) / FPS; b = T.BEATS; D = T.DROP; n = len(b)
        fx, fy = np.meshgrid(np.linspace(-W, W, 34), np.linspace(Y0, Y1, 46), indexing='ij'); X = np.stack([fx, fy, 0 * fx], -1).reshape(-1, 3); s.floor = Mesh(X, grid_faces(34, 46), mix(rgb('#7a2a5a'), rgb('#4a1650'), ((np.floor(X[:, 0] / .3) + np.floor(X[:, 1] / .3)) % 2)[:, None]), (1, .3, 0), 1.); s.lamp = lamp((-1.62, .75, .56)); s.sofa, s.quilt = sofa((0, .22, 0)), quilt((0, .06, 0))
        g = np.linspace(-14, 14, 44); A, Z = np.meshgrid(g, g, indexing='ij'); s.void = Mesh(np.stack([A, 0 * A + 9.5, Z + 1], -1).reshape(-1, 3), grid_faces(44, 44)[:, ::-1], mix(VOID, rgb('#2a1466'), (.5 + .5 * noise(np.stack([A, 0 * A, Z], -1), .35)).reshape(-1, 1)), (1, 0, .4), 1.6, .35)
        s.shots = [(0, s.wide), (c('g1') - .10, s.him1), (c('s1') - .10, s.her1), (c('g2') - .10, s.thr), (c('s2') - .15, s.her2), (c('g3') - .10, s.him2), (e('g3') + .10, s.pull), (c('s3') - .20, s.her3), (c('g4') - .10, s.goes), (c('s4') - 1.15, s.her), (e('s4') + .15, s.dark), (c('g5') - .60, s.hello), (e('g5') + .35, s.tug),
                   (D, s.off), (b[n * 6 // 30], s.tunnel), (b[n * 13 // 30], s.balls), (b[n * 20 // 30], s.other), (b[n * 26 // 30], s.again)]
        s.shots = [(q(a), q(z), f) for (a, f), z in zip(s.shots, [x[0] for x in s.shots[1:]] + [T.END])]
    def he(s, t, **k): j, w = say(t, 'man'); k = {**dict(hands=((.30, -.50, 1.52), (-.24, -.40, 1.12)), grip=('hold', 'rest'), lid=.74, brow=.25, sad=.6, smile=.1, big=1.12), **k}; return s.person('man', t, max(j, k.pop('jaw', 0.)), w, legs=False, seed=1, **k).at(rot('z', .10), HE + [0, 0, SZ])
    def she(s, t, **k): j, w = say(t, 'sis'); k = {**dict(hands=((.24, -.40, 1.10), (-.24, -.40, 1.10)), lid=.66, brow=.1, sad=.3, smile=.1, big=1.12), **k}; return s.person('mom', t, j, w, legs=False, seed=6, **k).at(rot('z', -.10), SHE + [0, 0, SZ])
    def walls(s, u): return s.yarn.undo(u)
    def line(s, t, tip, a=GRIP, slack=.02): a = np.asarray(a, float); m = mix(a, np.asarray(tip, float), .5) + [.1, -.15, .25]; return thread([a, m, tip], t=t, slack=slack)
    @staticmethod
    def rig(face=(0, 0, 1.2), f=70, frm=(-.6, -2.4, 2.5), key=80, room=40, lamp_=26, col=(1, .90, .74)):
        return [('his', 'SPOT', frm, f, (1, .92, .82), .2, face, 38), ('key', 'AREA', (1.7, -2.3, 2.7), key, col, .9, (0, .6, 1.1)), ('lamp', 'POINT', (-1.62, .62, 1.10), lamp_, (1, .74, .36), .12, None), ('fill', 'POINT', (0, -2.6, 2.4), room, (.62, .62, 1), .6, None), ('far', 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None)] + [('x%d' % i, 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None) for i in range(3)], ((.26, .22, .46), .8)
    def base(s, t, u=0., lampz=None, sofa=True, slack=.03, a=GRIP):
        rows, tip = s.walls(u); la = s.lamp if lampz is None else ravel(s.lamp, lampz); o = [*rows, s.line(t, tip, a, slack), s.floor, la, s.void]; return o + ([s.sofa, s.quilt] if sofa else [])
    CAM = ((0, -3.0, 1.42), (0, 1., 1.30), 60)
    def wide(s, t, u): return [s.he(t, head=(-.1, -.22, 0), gaze=(.0, .3)), s.she(t, head=(.05, .10, 0), lid=.45), *s.base(t, .004)], ((s.CAM[0][0], s.CAM[0][1] + .2 * u, s.CAM[0][2]), s.CAM[1], s.CAM[2]), s.rig()
    def close(s, t, u, P, meshes, d=1.18, fov=38, side=0., un=.004, lampz=None, dz=0., slack=.03): p = P + [0, -.02, 1.56 + SZ + dz]; q = rot('z', side) @ np.array([0, -1., 0]); return [*meshes, *s.base(t, un, lampz, slack=slack)], (tuple(p + q * (d - .08 * u) + [0, 0, .02]), tuple(p + [0, 0, -.03]), fov), s.rig(face=tuple(p), f=28, frm=tuple(p + [-.7, -1.3, .7]))
    def him1(s, t, u): return s.close(t, u, HE, [s.he(t, head=(.35, -.10, .03), gaze=(.1, .1)), s.she(t)])
    def her1(s, t, u): return s.close(t, u, SHE, [s.he(t), s.she(t, head=(-.35 + .5 * u, -.05, 0), gaze=(.2 * np.sin(4 * t), .1), brow=.35)])
    def thr(s, t, u):
        """His hand, and a thread standing in the air."""
        k = sm(.15, .5, u); h = GRIP + [0, 0, .06]; p = h + [.0, .0, .02]; loc = (.30 + .02 * k, -.50, 1.52); return [s.he(t, hands=(loc, (-.24, -.40, 1.12)), grip=('hold', 'rest'), head=(.1, .05, 0)), s.she(t), *s.base(t, .004)], (tuple(p + [.18, -1.15 + .1 * u, .05]), tuple(p + [.02, .1, .06]), 40), s.rig(face=tuple(p), f=24, frm=tuple(p + [-.7, -1.0, .8]))
    def her2(s, t, u): return s.close(t, u, SHE, [s.he(t), s.she(t, head=(-.30, .03, 0), gaze=(-.1, 0), lid=.85, brow=.1, sad=.9, smile=0)], d=1.05)
    def him2(s, t, u): return s.close(t, u, HE, [s.he(t, head=(.30, .0, .06), brow=.5, smile=.45, lid=.62), s.she(t)], d=1.05)
    def pull(s, t, u):
        """He pulls. The room comes undone from the top, row by row."""
        k = .004 + .46 * sm(0, 1, u) ** 1.2; j = .06 * np.sin(20 * t); return [s.he(t, hands=((.30 + j, -.44, 1.44 + 1.4 * j), (-.02 - j, -.46, 1.36 - 1.4 * j)), grip=('hold', 'hold'), head=(0, -.25 * u, 0), gaze=(0, .25), brow=.6, lid=.9, jaw=.25 * u), s.she(t, head=(.0, -.30 * u, 0), gaze=(0, .3), lid=.9, brow=.6, sad=1.), *s.base(t, k, slack=.09)], ((0, -3.05, 1.42), (0, 1., 1.42 + .1 * u), 63), s.rig()
    def her3(s, t, u): return s.close(t, u, SHE, [s.he(t, gaze=(0, .2)), s.she(t, head=(-.25 * sm(.3, .7, u), -.12 + .12 * u, 0), lid=.95, brow=.75, sad=1.1, smile=0)], un=.47 + .05 * u, slack=.06)
    def goes(s, t, u):
        k = .52 + .478 * sm(0, .9, u); j = .06 * np.sin(22 * t); return [s.he(t, hands=((.30 + j, -.44, 1.44 + 1.4 * j), (-.02 - j, -.46, 1.36 - 1.4 * j)), grip=('hold', 'hold'), head=(.1, .02, .05), brow=.7, smile=.3, lid=.95), s.she(t, head=(-.3, .05, 0), lid=.9, brow=.4, sad=1.2, smile=0), *s.base(t, k, lampz=mix(.2, 1.16, sm(.45, 1., u)), slack=.09)], ((.10, -3.0 + .3 * u, 1.40), (0, 1., 1.22), 60), s.rig(lamp_=26 * (1 - sm(.6, 1, u)))
    def her(s, t, u):
        """The yarn runs out of walls, and then it is her cardigan, and then it is her."""
        z = mix(.35, 1.10, sm(.05, .85, u)); return [s.he(t, hands=((.30, -.44, 1.44), (-.02, -.46, 1.36)), grip=('hold', 'hold'), lid=1., brow=.8, sad=1.2, head=(.45, .02, 0)), ravel(s.she(t, head=(-.25, .05, 0), lid=.7, brow=.1, sad=1., smile=0, hands=((.24, -.30, 1.0), (-.24, -.30, 1.0))), z), s.floor, s.void, thread([GRIP, (.15, -.45, .75), (.46, .05, z - .28)], t=t, slack=.05)], ((.12, -2.05 + .35 * u, 1.30), (.12, .3, 1.02), 52), s.rig(lamp_=0, room=30)
    def dark(s, t, u):
        """Nothing left but him, and the end of it going off into the dark."""
        return [s.alone(t, u), s.void, s.long(t)], ((.5, -2.6 - .8 * u, 1.35), (.1, 1., 1.25), 58), s.rig(lamp_=0, room=14, key=60)
    def alone(s, t, u, legs=True, **k): j, w = say(t, 'man'); k = {**dict(hands=((.30, -.44, 1.30), (-.02, -.40, 1.10)), grip=('hold', 'rest'), lid=.9, brow=.5, sad=1.2, smile=0, big=1.2, head=(-.5 * np.sin(1.4 * t), 0, 0)), **k}; return s.person('man', t, max(j, k.pop('jaw', 0.)), w, legs=legs, seed=1, **k).at(rot('z', .3), (0, 0, 0))
    HOLD = np.array([.417, -.332, 1.35])
    def long(s, t, tight=0., far=(1.6, 8.5, 2.2)): a = s.HOLD; return thread([a, a + np.array([.35, .3, mix(-.55, .05, tight)]), a + np.array([.9, 2.6, mix(-.1, .35, tight)]), far], r=.017, n=90, t=t, slack=.03 * (1 - tight))
    def hello(s, t, u): p = np.array([.02, -.05, 1.60]); return [s.alone(t, u, head=(.35, -.05, .04), lid=.95, brow=.6, gaze=(.15, .05)), s.void, s.long(t)], (tuple(p + [.35, -1.20 + .1 * u, .02]), tuple(p + [.05, 0, 0]), 38), s.rig(face=tuple(p), f=30, frm=tuple(p + [-.8, -1.2, .7]), lamp_=0, room=8, key=22)
    def tug(s, t, u):
        """Somebody pulls back."""
        k = sm(.30, .42, u); q = .35 * np.exp(-((u - .46) / .05) ** 2) + .6 * np.exp(-((u - .72) / .04) ** 2); return [s.alone(t, u, hands=((.30 + .10 * q, -.44, 1.30 + .12 * q), (-.02, -.40, 1.10)), head=(.35, .02 - .2 * q, 0), lid=1., brow=.8, jaw=.35 * q), s.void, s.long(t, k)], ((-.45, -2.15, 1.55), (.35, 1.2, 1.42), 54), s.rig(lamp_=0, room=12, key=55)
    # -- the song: Suspended, no words on screen ----------------------------------------------------------------------------------------
    def dr(s, p, k, col=(1, .6, .8), big=1.): p = np.asarray(p, float); return [('his', 'SPOT', tuple(p + ([-.6, -1.4, 1.2] if big == 1 else [0, -.3, .5])), 60 * big, (1, .92, .82), .2, tuple(p + [0, 1.8, 0]), 50), ('key', 'AREA', tuple(p + [2.2, -.5, 2.4]), 120 + 40 * k, col, 1., tuple(p + [0, 3, 0])), ('lamp', 'POINT', tuple(p + [-2., 3.5, -.6]), 90 + 50 * k, (.35, .6, 1), .5, None), ('fill', 'POINT', tuple(p + [0, 5.5, 1.5]), 120, (1, .8, .5), .5, None), ('far', 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None)] + [('x%d' % i, 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None) for i in range(3)], ((.20, .16, .44), .8)
    def fly(s, t, k, at, R=None, sc=1.): return s.person('man', t, big=1.2, lid=1., brow=.8, sad=.9, jaw=.4 + .3 * k, smile=.1, walk=6 * t, hands=((.12, -.62, 1.62), (-.10, -.60, 1.55)), grip=('hold', 'hold')).at(rot('x', -.95) if R is None else R, at, sc)
    def off(s, t, u):
        """It takes him."""
        k = s.kick(t); y = 9. * u ** 1.4; m = s.fly(t, k, (.10 * np.sin(5 * t), y - .4, .55 + .5 * u), rot('z', 3.1 + .3 * np.sin(4 * t)) @ rot('x', -.95 * sm(0, .25, u))); a = np.array([.1 * np.sin(5 * t), y + 1.0, 1.45 + .8 * u]); v = s.void.at(None, (0, 4, -8), 1.5); return [m, v, thread([a, a + [.3, 2, .1], a + [-.4, 5, .5], a + [.5, 9, .4]], r=.022, n=90, t=t, slack=.10), *s.knots(t)], ((.55, y - 3.7 - .4 * u, 2.05), (.05, y + 1.2, 1.35), 66, .12 * np.sin(2 * t)), s.dr((0, y, 1.4), k)
    def knots(s, t): return s.keep('knots', lambda: [ball_of(YARN[i % 6], .34, (1.9 * np.sin(2.4 * i) * (1 + .1 * (i % 3)), 1.6 + 1.05 * i, 1.4 + 1.6 * np.cos(2.4 * i)), i, 14, .045) for i in range(13)])
    def tunnel(s, t, u):
        """Inside the yarn: the walls of the room, wound up round him."""
        k = s.kick(t); y = 8. * u; rg = []; th = np.linspace(0, 2 * np.pi * 34, 1500); yy = np.linspace(-1., 15., 1500)
        for j in range(3): a = th + j * 2.094 + .5 * t; r = 1.35 + .10 * k * np.sin(yy * 3) + .12 * np.sin(yy * .9 + 2 * t); rg.append(tube(np.stack([r * np.cos(a) + .5 * np.sin(.45 * yy + t), yy, 1.4 + r * np.sin(a) + .35 * np.cos(.5 * yy)], 1), .085, [YARN[0], RED, YARN[2]][j], 6, .8, caps=False))
        c = lambda q: np.array([.5 * np.sin(.45 * q + t), q, 1.4 + .35 * np.cos(.5 * q)]); m = s.fly(t, k, c(y + 2.4) + [0, .5, -.75], rot('y', 1.2 * np.sin(1.6 * t)) @ rot('z', 3.1) @ rot('x', -1.15), .72); cam = (tuple(c(y)), tuple(c(y + 2.6)), 80, .5 * np.sin(1.2 * t)); return [m, *rg, s.void.at(None, (0, 8, 0)), thread([c(y + 3.3), c(y + 5), c(y + 7), c(y + 9.)], r=.030, n=70, t=t, slack=.12, col=rgb('#fff0c0'), E=2.2)], cam, s.dr(c(y), k, big=5.)
    def balls(s, t, u):
        """What it all was: wound up again, everything he owned, and her, keeping time."""
        k = s.kick(t); w = np.sin(np.pi * s.nb(t)); sg = 1 if s.nb(t) % 2 else -1; o = []
        for i in range(9): a = 2 * np.pi * i / 9 + .7 * t; o.append(ball_of(YARN[i % 6] if i % 3 else RED, .42, (2.0 * np.cos(a), 3.5 + .7 * np.sin(a), 1.45 + 1.0 * np.sin(1.7 * a)), .9 * t + i, 16, .055))
        hd = s.p['mom'].face(jaw=.45 * k, wide=.2, lid=.7, brow=.3, smile=.5, sad=.5, gaze=(0, 0)); hd.V = hd.V / s.p['mom'].L['head']; o += [hd.at(rot('y', .10 * sg), (0, 2.0, 1.62), .40 * (1 + .05 * k)), ball_of(rgb('#d3321f'), .62, (0, 2.2, .85), .5 * t, 30, .065)]
        o.append(s.fly(t, k, (-.60 + .15 * np.sin(2 * t), .9, .30), rot('z', .5) @ rot('x', -.3), .62)); return [*o, s.void, thread([(-.42, .62, 1.24), (0, 1.3, .5), (.6, 1.8, .7), (.3, 2.1, 1.2)], n=60, t=t, slack=.06)], ((.1 * np.sin(t), -1.45 + .4 * u, 1.45), (0, 2, 1.30), 58, .05 * sg), s.dr((0, 0, 1.4), k, (1, .75, .5))
    def other(s, t, u):
        """The other end: himself, on a sofa, pulling."""
        k = s.kick(t); j = .06 * np.sin(20 * t); m = s.he(t, hands=((.30 + j, -.44, 1.44 + 1.4 * j), (-.02 - j, -.46, 1.36 - 1.4 * j)), grip=('hold', 'hold'), head=(0, -.04, .05 * np.sin(np.pi * s.nb(t))), smile=.45, brow=.5, lid=.65); rows, _ = s.walls(.004); p = HE + [0, 0, 1.10]; e = sm(0, .9, u); a = np.array([-.14, -.55, 1.10]); cam = (tuple(mix(np.array([.5, -3.05, 2.1]), p + [.25, -1.35, .10], e)), tuple(mix(np.array([0, .4, 1.1]), p + [.05, 0, .02], e)), mix(66, 44, e), .5 * (1 - e)); return [m, *rows, s.void, s.floor, s.lamp, s.sofa, s.quilt, thread([a, a + [.2, -.7, .25], a + [.5, -2.2, .8]], n=50, t=t, slack=.03)], cam, s.rig()
    def again(s, t, u):
        """And she is back beside him, looking at his sleeve."""
        rows, _ = s.walls(.004); h = GRIP + [-.62, .02, -.10]; e = sm(.25, .8, u); return [s.he(t, hands=((.30, -.50, 1.52), (-.24, -.40, 1.12)), head=(.05, .20 * e, 0), gaze=(-.1, -.2 * e), lid=mix(.6, .95, e), brow=.6 * e, sad=1.2), s.she(t, head=(-.40, .16, 0), gaze=(-.2, -.1), lid=.6, smile=.35, brow=.3), *rows, s.void, s.floor, s.lamp, s.sofa, s.quilt, thread([h, h + [-.25, -.2, .35], h + [-.35, .3, .9], (-1.4, 1.2, 2.4)], t=t, slack=.03)], ((0, -2.55 - .35 * u, 1.42), (0, 1., 1.24), 58), s.rig()
