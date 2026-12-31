"""The shots of "he's only waiting": there is a man in the doorway, and nobody minds. Every time we look he is nearer, and in the hat is this room."""
import numpy as np
import timeline as T
from kit import *
from film_4 import Film as Four, say, blink
from dmv import everyone
from flat import *
L, FPS = T.T, 30; ME, MZ = np.array([-.80, -.45, 0]), -.18; DR = np.array([.88, 2.45, 0])       # his bed; the doorway


class Film(Four):
    BUSY = ('dive', 'doors', 'rain', 'wearing', 'back')
    def __init__(s):
        s.p = everyone(); s.p['man'].L.update(coat=rgb('#2f8fd0'), coat2=rgb('#bfe6f0'), coatd=rgb('#1a4a80')); s.room = Room().m; s.bed = bed(ME, .35); s.lamp = lamp((-1.85, .35, .56)); s.cache = {}; c = lambda k: L[k][0]; e = lambda k: L[k][1]; q = lambda v: round(v * FPS) / FPS; b = T.BEATS; D = T.DROP; n = len(b)
        s.shots = [(0, s.wide), (c('g1') - .10, s.me1), (c('r1') - .55, s.enter), (c('g2') - .10, s.me2), (c('r2') - .55, s.hang), (e('r2') + .20, s.near), (c('g3') - .15, s.me3), (c('r3') - .20, s.mate1), (e('r3') + .15, s.nearer), (c('g4') - .15, s.me4), (c('r4') - .20, s.mate2), (e('r4') + .15, s.lift),
                   (D, s.dive), (b[n * 5 // 30], s.doors), (b[n * 13 // 30], s.rain), (b[n * 20 // 30], s.wearing), (b[n * 26 // 30], s.back)]
        s.shots = [(q(a), q(z), f) for (a, f), z in zip(s.shots, [x[0] for x in s.shots[1:]] + [T.END])]
    def man5(s, t, yaw=1.75, **k): j, w = say(t, 'man'); k = {**dict(hands=((.24, -.36, 1.02), (-.24, -.36, 1.02)), lid=.74, brow=.3, sad=.8, smile=0, big=1.15), **k}; return s.person('man', t, j, w, legs=False, seed=1, **k).at(rot('z', yaw), ME + [0, 0, MZ])
    def mate(s, t, at, yaw=0., **k): j, w = say(t, 'mate'); k = {**dict(hands=((.27, -.18, .95), (-.27, -.18, .95)), lid=.55, brow=.1, sad=.3, smile=.15), **k}; return s.person('kid', t, j, w, seed=7, **k).at(rot('z', yaw), at)
    def set(s): return [s.room, s.bed, s.lamp]
    @staticmethod
    def rig(face=(-1.05, -.55, 1.45), f=60, frm=(-.1, -2.2, 2.1), hall=190, room=48, extra=()):
        ex = list(extra) + [((0, 0, -9), 0, (1, 1, 1), .1)] * (3 - len(extra)); return [('his', 'SPOT', frm, f, (.80, .84, 1), .2, face, 30), ('hall', 'AREA', (.88, Y1 + 2.4, 2.3), hall, (1, .62, .22), .7, (.6, -1.5, .4)), ('lamp', 'POINT', (-1.80, .30, 1.05), room, (1, .74, .36), .12, None), ('fill', 'POINT', (1.2, -2.2, 2.5), 60, (.46, .42, 1), .5, None), ('far', 'POINT', (.88, Y1 + 2., 2.4), 60, (1, .7, .3), .2, None)] + [('x%d' % i, 'POINT', p, w, c, r, None) for i, (p, w, c, r) in enumerate(ex)], ((.16, .13, .42), .9)
    CAM = ((.34, -3.05, 1.50), (-.22, 1.2, 1.34), 70)
    def wide(s, t, u): return [s.man5(t, head=(.75, 0, 0), gaze=(.15, 0)), hatman(DR), *s.set()], ((s.CAM[0][0], s.CAM[0][1] + .30 * u, s.CAM[0][2]), s.CAM[1], s.CAM[2]), s.rig()
    def _me(s, t, u, d=1.25, fov=38, push=.10, side=-.25, **k): y = 1.75; p = ME + [0, 0, 1.50 + MZ + .10]; q = rot('z', y + side) @ np.array([0, -1., 0]); return [s.man5(t, **k), *s.set()], (tuple(p + q * (d - push * u) + [0, 0, .02]), tuple(p + [0, 0, -.05]), fov), s.rig(face=tuple(p), f=26, frm=tuple(p + rot('z', y + side) @ np.array([.7, -1.2, .6])))
    def me1(s, t, u): return s._me(t, u, head=(.10, 0, .03))
    def me2(s, t, u): return s._me(t, u, d=1.1, brow=.45, sad=1.0, lid=.82, head=(.08, .04, 0))
    def me3(s, t, u): return s._me(t, u, d=1.0, brow=.2, sad=1.2, lid=.88, head=(0, .02, .07))
    def me4(s, t, u): return s._me(t, u, d=.88, push=.16, brow=.55, sad=1.3, lid=.95, head=(0, -.02, -.05))
    DOOR = ((.10, -.55, 1.45), (.36, 2.4, 1.32), 58)
    def enter(s, t, u):
        """His flatmate walks round him like a coat stand."""
        w = 7. * t; x = mix(2.0, -.22, sm(0, .75, u)); st = u < .75; return [s.mate(t, (x, 1.35, 0), mix(-1.25, .15, sm(.62, .85, u)), walk=w if st else None, head=(.2 * sm(.5, .8, u), 0, 0), hands=((.26, -.22, .98), (-.30, -.26, 1.02)), grip=('rest', 'hold')), coat((x + .10, 1.10, .98), rot('z', .3), .8), hatman(DR), *s.set()], (tuple(np.array(s.DOOR[0]) + [0, .15 * u, 0]), s.DOOR[1], s.DOOR[2]), s.rig(face=(-.2, 1.4, 1.5), f=60, frm=(-.9, -.9, 2.2))
    def hang(s, t, u):
        """He hangs his coat on him."""
        q = sm(.10, .42, u); P = mix(np.array([.12, 1.42, 1.22]), np.array([.34, 1.93, 1.36]), q); m = np.array([-.12, 1.55, 0]); y = 2.45; h = rot('z', -y) @ (P - m + [0, 0, .03]); out = sm(.45, .62, u); return [s.mate(t, m + [-.55 * sm(.62, 1, u), -.12 * sm(.62, 1, u), 0], mix(y, .35, sm(.52, .75, u)), hands=(tuple(mix(np.array([.26, -.22, .98]), h, 1 - out)), (-.27, -.18, .95)), grip=('hold', 'rest'), head=(0, 0, .05), smile=.35), coat(P + [0, 0, -.02], rot('z', .4)), hatman(DR + [.05, -.12, 0], arm=q), *s.set()], (tuple(np.array(s.DOOR[0]) + [.05, .15 * u, 0]), (.22, 2.3, 1.36), 54), s.rig(face=(.1, 1.6, 1.5), f=60, frm=(-.9, -.6, 2.2))
    def near(s, t, u): return [hatman((.62, 1.30, 0), .12, arm=1.), coat((.10, .92, 1.33), rot('z', .3)), s.man5(t, head=(.75, 0, 0)), *s.set()], ((.05, -2.30 + .15 * u, 1.35), (.25, 1.2, 1.40), 58), s.rig()
    def mate1(s, t, u): p = np.array([-.55, .85, 0]); return [s.mate(t, p, .30, lid=.5, smile=.1, head=(-.1, .03, .06)), hatman((.55, 1.25, 0), .2), *s.set()], (tuple(p + [.38, -1.42 + .10 * u, 1.62]), tuple(p + [.10, 0, 1.58]), 40), s.rig(face=tuple(p + [0, 0, 1.6]), f=36, frm=tuple(p + [-.5, -1.5, 2.2]))
    def nearer(s, t, u):
        """No cut would do this: he is at the end of the bed."""
        return [hatman((-.02, -.02, 0), -.75, lean=.05 + .06 * u), s.man5(t, head=(.45, -.12, 0), gaze=(0, .2), lid=.95, brow=.7, sad=1.2), *s.set()], ((.62, -2.55 + .1 * u, 1.22), (-.42, -.2, 1.42), 60), s.rig(room=30)
    def mate2(s, t, u): p = np.array([.9, .8, 0]); return [s.mate(t, p, -.35, lid=.62, sad=.9, smile=0, brow=.3, head=(.15 * sm(.5, 1, u), .05, 0), gaze=(-.2 * sm(.4, .8, u), 0)), hatman((-.05, -.05, 0), -.75), *s.set()], (tuple(p + [-.40, -1.25 + .10 * u, 1.66]), tuple(p + [-.05, 0, 1.60]), 38), s.rig(face=tuple(p + [0, 0, 1.6]), f=36, frm=tuple(p + [.5, -1.5, 2.2]))
    def lift(s, t, u):
        """He takes it off, for you. Something is on in there."""
        q = sm(.18, .62, u); e = sm(.55, 1., u); m = hatman((0, .55, 0), 0., tip=q); hp = np.array([.10 * q, .55 - .34 * q, 1.98 + .06 * q]); hx = hp + rot('x', -1.45 * q) @ np.array([0, 0, .1]); cam = mix(np.array([.12, -1.45, 1.42]), hx + [0, -.62, -.30], e); mini = s.keep('mini', lambda: hatman((0, 0, 0), 0., .085)); m = join([m, mini.at(None, hp + rot('x', -1.45 * q) @ np.array([0, 0, .19]) + [0, 0, -.095], 1. * q + 1e-4)]); return [m, *s.set()], (tuple(cam), tuple(mix(np.array([.0, .55, 1.62]), hx, e)), mix(46, 40, e)), s.rig(face=(0, .4, 1.8), f=26, frm=(-.9, -1.4, 1.5), extra=[(tuple(hx + [0, -.10, -.08]), 7. * q, (1, .6, .2), .1)])
    # -- the song: Passage (Waiting) ----------------------------------------------------------------------------------------------------------
    def tun(s, n=22, dy=1.35):
        """A passage of doorways, each one papered like his room."""
        def make():
            o = []
            for i in range(n):
                y = dy * i; c = [AMBER, rgb('#c2571a'), rgb('#e23a6e'), rgb('#5a2a8c')][i % 4]; x0, x1, h = -.62, .62, 2.35; o += [box((x, y, h / 2), (.07, .06, h / 2), c, .7, .25) for x in (x0, x1)] + [box((0, y, h), (.69, .06, .07), c, .7, .25, D=(1, 0, 0))]
                for P, U in (((-.70, y, 0), (0, dy, 0)), ((.70, y + dy, 0), (0, -dy, 0))): o.append(wall(P, U, (0, 0, 2.5), hats, [NIGHT, rgb('#3a1650')][i % 2], [PLUM, AMBER * .8][i % 2], step=.05))
            fx, fy = np.meshgrid(np.linspace(-.7, .7, 12), np.linspace(0, dy * n, 120), indexing='ij'); X = np.stack([fx, fy, 0 * fx], -1).reshape(-1, 3); C = mix(rgb('#ffcf6a'), rgb('#7a1c5a'), ((np.floor(X[:, 0] / .28) + np.floor(X[:, 1] / .28)) % 2)[:, None]); return join(o + [Mesh(X, grid_faces(12, 120), C, (0, 1, 0), .9), Mesh(X + [0, 0, 2.5], grid_faces(12, 120)[:, ::-1], NIGHT, (0, 1, 0), 1.)])
        return s.keep('tun', make)
    @staticmethod
    def bent(m, t, a, y0): V = m.V.copy(); e = np.maximum(V[:, 1] - y0 - .6, 0); th = a * .10 * e; x, z = V[:, 0], V[:, 2] - 1.2; V[:, 0], V[:, 2] = x * np.cos(th) - z * np.sin(th) + a * .10 * e * np.sin(.5 * e - 1.6 * t), 1.2 + x * np.sin(th) + z * np.cos(th) + .06 * a * e * np.cos(.45 * e - 1.3 * t); return Mesh(V, m.F, m.C, m.D, m.S, m.E)
    def prig(s, p, k): p = np.asarray(p, float); return [('his', 'SPOT', tuple(p + [0, -.6, .7]), 0, (1, 1, 1), .2, tuple(p + [0, 3, 0]), 60), ('hall', 'POINT', tuple(p + [.2, .5, .5]), 14 + 8 * k, (1, .72, .40), .3, None), ('lamp', 'POINT', tuple(p + [-.2, 4.5, .4]), 60 + 30 * k, (1, .45, .25), .3, None), ('fill', 'POINT', tuple(p + [.2, 9.5, .4]), 90 + 40 * k, (.75, .35, 1), .3, None), ('far', 'POINT', tuple(p + [0, 15, .4]), 120, (1, .7, .3), .3, None)] + [('x%d' % i, 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None) for i in range(3)], ((.12, .08, .32), .6)
    def dive(s, t, u):
        """Into the hat: it is a passage, and he is falling along it."""
        k = s.kick(t); y = -.4 + 7.2 * u; m = s.person('man', t, legs=True, big=1.2, lid=.95, brow=.8, sad=1.2, jaw=.55, smile=0, hands=((.62, -.30, 1.55), (-.62, -.30, 1.5)), grip=('open', 'open'), walk=5 * t).at(rot('x', -1.15) @ rot('z', .5 * np.sin(2.2 * t)), (.05 * np.sin(3 * t), y + 2.9, .62), .62); cam = ((.06 * np.sin(2 * t), y, 1.30), (0, y + 4, 1.12), 82, .9 * np.sin(1.1 * (t - T.DROP))); return [s.bent(join([s.tun()]), t, 1., y), s.bent(m, t, 1., y)], cam, s.prig(cam[0], k)
    def doors(s, t, u):
        """One waits in every doorway. On the beat each of them lifts his hat."""
        k = s.kick(t, .22); y = 1.0 + 9.5 * u; hm = s.keep('hm0', lambda: hatman((0, 0, 0))); o = []
        for i in range(7): yy = 1.35 * (2 * i + 3) + .3; sg = 1 if i % 2 else -1; o.append(hatman((sg * .40, yy, 0), -sg * .35 * float(sm(3.2, .4, yy - y)), tip=.9 * k * (1 if (s.nb(t) + i) % 2 else .25)))
        cam = ((-.05 * np.sin(2 * t), y, 1.42), (0, y + 4, 1.38), 74 + 5 * k, .06 * np.sin(np.pi * s.nb(t))); return [s.bent(join([s.tun(), *o]), t, .55, y + 1.6)], cam, s.prig(cam[0], k)
    def rain(s, t, u):
        """Hats, coming down like weather, and in the lining of every one the light of a room."""
        k = s.kick(t); r = np.random.default_rng(5); o = []
        for i in range(46): x, y = r.uniform(-3.2, 3.2), r.uniform(.6, 9); y = y if abs(x) > 1.1 else max(y, 3.4); z0 = r.uniform(0, 9); z = (z0 - 1.3 * (t - T.DROP) * (.7 + .5 * r.random())) % 9 - 3.2; o.append(hat((x, y, z), rot('x', -1.25 + .5 * np.sin(t + i)) @ rot('z', 1.5 * t + i), (.9 + .5 * r.random()) * (1 + .14 * k), inner=[AMBER, rgb('#ff4a7a'), rgb('#3ad0c0')][i % 3], col=[BLK, rgb('#1d1140'), rgb('#3a0f3c')][i % 3]))
        sk = np.meshgrid(np.linspace(-9, 9, 40), np.linspace(-7, 9, 40), indexing='ij'); X = np.stack([sk[0], 0 * sk[0] + 10.5, sk[1]], -1).reshape(-1, 3); a = np.arctan2(X[:, 2] - 1, X[:, 0]); rr = np.hypot(X[:, 0], X[:, 2] - 1); C = mix(NIGHT, rgb('#8a2a7a'), (.5 + .5 * np.sin(3 * a + 1.4 * rr - 1.5 * t))[:, None]); o.append(Mesh(X, grid_faces(40, 40)[:, ::-1], C, np.stack([-np.sin(a), 0 * a, np.cos(a)], 1), 1.5, .5))
        m = s.person('man', t, big=1.25, lid=.92, brow=.7, sad=1.0, jaw=.25 + .3 * k, smile=.1, hands=((.55, -.25, 1.42 + .1 * k), (-.55, -.25, 1.42 + .1 * k)), grip=('open', 'open')).at(rot('z', .8 * np.sin(1.2 * t)) @ rot('x', -.25), (0, 2.3, .0)); cam = ((0, -1.2 + .5 * u, 1.35), (0, 3, 1.25), 62, .22 * np.sin(1.3 * t)); return [m, *o], cam, ([('his', 'SPOT', (-1.2, -1.2, 2.6), 90, (1, .86, .70), .2, (0, 2.3, 1.4), 40), ('hall', 'AREA', (2.6, 0, 3.), 170, (1, .60, .3), 1.2, (0, 4, 1)), ('lamp', 'POINT', (-2.4, 4, -1.4), 130 + 60 * k, (1, .3, .6), .5, None), ('fill', 'POINT', (0, 6, 4), 120, (.45, .45, 1), .6, None), ('far', 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None)] + [('x%d' % i, 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None) for i in range(3)], ((.16, .10, .38), .7))
    def wearing(s, t, u):
        """On every beat somebody else is under it, and the last one is him."""
        k = s.kick(t); a = s.of(t)[0]; n = s.nb(t) - s.nb(a + .01); names = ['gran', 'kid', 'mom', 'barber', 'dad', 'man']; w = np.sin(np.pi * (n + .5)); o = [box((0, .85, 1.5), (3, .04, 3), rgb('#c2571a'), 1.3, .25, sub=10)]
        for i, nm in enumerate(names): f = s.p[nm].face(jaw=.0, wide=0, lid=.80, brow=.0, smile=.25 if nm == 'man' else 0., sad=.4, gaze=(0, 0)); f.V = f.V / s.p[nm].L['head']; o.append(f.at(rot('y', .05 * w), (0, 0, 1.50), .30 * (1 + .05 * k) * (1. if i == min(n, 5) else 1e-4)))
        z = np.linspace(0, 1, 12); th = np.linspace(0, 2 * np.pi, 40, endpoint=False); X = np.stack([np.stack([np.interp(q, [0, .6, 1], [.30, .62, .75]) * np.cos(th), .30 * np.sin(th) + .05, 1.16 - .95 * q + 0 * th], 1) for q in z]).reshape(-1, 3); o.append(Mesh(X, grid_faces(12, 40, True)[:, ::-1], rgb('#120a2c'), (0, 0, -1), .9)); o.append(hat((0, .02, 1.70), rot('x', -.10) @ rot('y', .05 * w), 1.75 * (1 + .04 * k))); cam = ((0, -1.75 + .30 * u, 1.36), (0, 0, 1.50), 44, .04 * w); return o, cam, ([('his', 'SPOT', (-.7, -1.7, .7), 26, (1, .80, .55), .1, (0, 0, 1.45), 44), ('hall', 'AREA', (1.4, .3, 2.2), 24, (1, .45, .3), .5, (0, 0, 1.5)), ('lamp', 'POINT', (-1.2, .4, 2.2), 14, (.5, .4, 1), .2, None), ('fill', 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None), ('far', 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None)] + [('x%d' % i, 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None) for i in range(3)], ((.12, .08, .30), .5))
    def back(s, t, u):
        """The same room from the doorway. Somebody is in the bed, looking this way. He has the hat now."""
        q = sm(.0, .85, u); m = s.person('man', t, lid=.7, brow=.1, smile=.0, big=1.05, seed=1, hands=((.27, -.12, .92), (-.27, -.12, .92))); h = hat((0, .0, 1.86), None, 1.); him = join([m, h]).at(rot('z', .15), DR + [0, .1, 0]); o = s.person('gran', t, legs=False, lid=.85, brow=.5, sad=1.1, big=1.15, hands=((.24, -.36, 1.02), (-.24, -.36, 1.02)), head=(.75, 0, 0)).at(rot('z', 1.75), ME + [0, 0, MZ]); cam = (tuple(mix(np.array([.55, 3.7, 1.95]), np.array(s.CAM[0]), q)) if False else (mix(.55, s.CAM[0][0], q), mix(.9, s.CAM[0][1] + .1, q), mix(1.7, s.CAM[0][2], q)), tuple(mix(np.array([.88, 2.45, 1.72]), np.array(s.CAM[1]), q)), mix(44, s.CAM[2], q)); return [him, o, *s.set()], cam, s.rig(extra=[((.55, 1.2, 2.0), 7 * (1 - .5 * q), (1, .8, .6), .1)])
