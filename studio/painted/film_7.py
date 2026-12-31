"""The shots of "who were you talking to?": a friend at the kitchen table at 3 am. Then the same friend comes home."""
import copy
import numpy as np
import timeline as T
from kit import *
from film_4 import Film as Four, say
from dmv import everyone
from flat import *
L, FPS = T.T, 30; HIM, PAL = np.array([-.66, .36, 0]), np.array([.66, .36, 0]); SZ = -.40; DR = np.array([.88, 2.35, 0]); TAB = (0, -.10, 0)
TEAL, INK = rgb('#0f8f8a'), rgb('#0a4a5c')


class Film(Four):
    BUSY = ('seats', 'line', 'faces', 'long', 'swap')
    def __init__(s):
        s.p = everyone(); s.p['man'].L.update(coat=rgb('#e2452e'), coat2=rgb('#ffd0a0'), coatd=rgb('#8a1c1c')); w = copy.copy(s.p['kid']); w.L = dict(w.L); w.L.update(coat=rgb('#f4c020'), coat2=rgb('#fff0a0'), coatd=rgb('#a87010')); s.p['wet'] = w; s.cache = {}; c = lambda k: L[k][0]; e = lambda k: L[k][1]; q = lambda v: round(v * FPS) / FPS; b = T.BEATS; D = T.DROP; n = len(b)
        s.room = join([Room(tiles, TEAL, INK, floor=(rgb('#e8a24a'), rgb('#8a3a2a')), hall=rgb('#3a2a9a'), frame=rgb('#f2ead0')).m, kitchen()]); s.t3 = table3(TAB)
        s.shots = [(0, s.wide), (c('p1') - .05, s.pal1), (c('g1') - .12, s.him1), (c('p2') - .10, s.pal2), (e('p2') + .25, s.door), (c('q1') - .25, s.wet1), (c('g2') - .30, s.him2), (c('q2') - .20, s.wet2), (e('q2') + .15, s.empty), (c('g3') - .30, s.him3), (c('q3') - .20, s.wet3), (e('q3') + .30, s.dogsit), (e('q3') + 1.75, s.gone), (c('w1') - .35, s.him4), (e('w1') + .15, s.alone),
                   (D, s.seats), (b[n * 7 // 30], s.line), (b[n * 13 // 30], s.faces), (b[n * 19 // 30], s.long), (b[n * 25 // 30], s.swap)]
        s.shots = [(q(a), q(z), f) for (a, f), z in zip(s.shots, [x[0] for x in s.shots[1:]] + [T.END])]
    def he(s, t, at=HIM, yaw=.62, **k): j, w = say(t, 'man'); k = {**dict(hands=((.22, -.42, 1.24), (-.22, -.42, 1.24)), lid=.62, brow=.15, sad=.3, smile=.45, big=1.12), **k}; return s.person('man', t, max(j, k.pop('jaw', 0.)), w, legs=False, seed=1, **k).at(rot('z', yaw), at + [0, 0, SZ])
    def pal(s, t, at=PAL, yaw=-.62, who='pal', **k): j, w = say(t, who); k = {**dict(hands=((.22, -.42, 1.24), (-.22, -.42, 1.24)), lid=.62, brow=.25, sad=.2, smile=.55, big=1.12), **k}; return s.person('kid', t, max(j, k.pop('jaw', 0.)), w, legs=False, seed=7, **k).at(rot('z', yaw), at + [0, 0, SZ])
    def wet(s, t, at=DR, yaw=-.35, **k): j, w = say(t, 'pal2'); k = {**dict(hands=((.27, -.18, .95), (-.27, -.18, .95)), lid=.72, brow=.35, sad=.5, smile=.05), **k}; return s.person('wet', t, max(j, k.pop('jaw', 0.)), w, seed=7, **k).at(rot('z', yaw), at)
    def ch(s, a, y): return chair3(np.asarray(a, float) + rot('z', y) @ np.array([0, .10, 0]), y)
    def set(s, t, two=1., one=1.): return [s.room, s.t3, s.ch(HIM, .62), s.ch(PAL, -.62), cup((-.26, -.22, .79), rgb('#ffd84a'), t, one), cup((.28, -.22, .79), rgb('#3ad0c0'), t + 1, two)]
    @staticmethod
    def rig(face=(0, .3, 1.2), f=48, frm=(-.4, -2.3, 2.5), over=60, hall=34, key=40): return [('his', 'SPOT', frm, f, (1, .92, .80), .2, face, 34), ('over', 'POINT', (0, -.05, 2.45), over, (1, .84, .55), .22, None), ('hall', 'POINT', (.88, Y1 + 1.6, 2.3), hall, (.50, .45, 1), .2, None), ('key', 'AREA', (1.8, -2.2, 2.6), key, (.85, .90, 1), .9, (0, .6, 1.1)), ('win', 'POINT', (-.55, 2.1, 1.9), 8, (.5, .6, 1), .3, None)] + [('x%d' % i, 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None) for i in range(3)], ((.20, .22, .40), .8)
    CAM = ((-.12, -3.0, 1.52), (.06, 1., 1.20), 60)
    def wide(s, t, u): return [s.he(t, smile=.7, head=(.15, 0, 0)), s.pal(t, smile=.7, jaw=.15, head=(-.15, 0, 0)), *s.set(t)], ((s.CAM[0][0], s.CAM[0][1] + .2 * u, s.CAM[0][2]), s.CAM[1], s.CAM[2]), s.rig()
    def close(s, t, u, P, y, o, d=1.12, side=.35, fov=38, z=0.): p = np.asarray(P, float) + [0, -.02, 1.57 + z]; q = rot('z', y + side) @ np.array([0, -1., 0]); return [*o, *s.set(t, 0, 0)], (tuple(p + q * (d - .08 * u) + [0, 0, .02]), tuple(p + [0, 0, -.04]), fov), s.rig(face=tuple(p), f=20, frm=tuple(p + rot('z', y + side) @ np.array([-.7, -1.2, .7])))
    def pal1(s, t, u): return s.close(t, u, PAL, -.62, [s.he(t), s.pal(t, smile=.6, brow=.5, head=(-.12, .05 * np.sin(7 * t), .03), hands=((.40, -.16, 1.42 + .05 * np.sin(9 * t)), (-.22, -.42, 1.24)), grip=('open', 'rest'))], side=.30, z=SZ)
    def him1(s, t, u): return s.close(t, u, HIM, .62, [s.pal(t), s.he(t, smile=.9, brow=.5, lid=.45, head=(.10, -.08, -.04))], side=-.30, z=SZ)
    def pal2(s, t, u): return s.close(t, u, PAL, -.62, [s.he(t), s.pal(t, smile=.8, brow=.6, lid=.7, head=(-.10, .04, -.04))], side=.30, d=1.02, z=SZ)
    def door(s, t, u):
        """Keys. The hall light. Somebody is home."""
        k = sm(.30, .75, u); return [s.he(t, smile=mix(.6, 0, k), brow=.4 * k, lid=.75, head=(1.0 * k, 0, 0), gaze=(.2 * k, 0)), s.pal(t, smile=.7, head=(-.1, .02, 0)), s.wet(t, DR + [1.35 * (1 - k), .75 * (1 - k), 0], walk=7 * t if k < 1 else None), *s.set(t)], ((-.30, -2.75, 1.52), (.30, 1.4, 1.30), 56), s.rig(hall=34 + 60 * k)
    def _wet(s, t, u, d, **k): p = DR + [0, -.03, 1.60]; return [s.wet(t, **k), s.he(t), *s.set(t)], (tuple(p + [-.42, -d + .08 * u, .0]), tuple(p + [.02, 0, -.06]), 40), s.rig(face=tuple(p), f=26, frm=tuple(p + [-.8, -1.4, .7]), hall=60)
    def wet1(s, t, u): return s._wet(t, u, 1.50)
    def wet2(s, t, u): return s._wet(t, u, 1.25, brow=.5, head=(.05, .04, .05))
    def wet3(s, t, u): return s._wet(t, u, 1.08, brow=.2, lid=.85, sad=.9, head=(-.05, .06, -.06))
    def him2(s, t, u): return s.close(t, u, HIM, .62, [s.wet(t), s.he(t, smile=.25, brow=.5, lid=.85, head=(.55, 0, 0))], side=.10, d=1.05, z=SZ)
    def empty(s, t, u):
        """The chair. His cup is still hot."""
        return [s.he(t, smile=0, brow=.6, lid=.95, head=(.05, .1, 0)), *s.set(t, 1.6)], ((-.42, -1.25 + .15 * u, 1.45), (.52, .35, .92), 50), s.rig(face=(.6, .3, .9), f=40)
    def him3(s, t, u): return s.close(t, u, HIM, .62, [s.he(t, smile=0, brow=.6, sad=1.1, lid=.9, head=(.30 * np.sin(3 * t), .02, 0))], side=0, d=1.02, z=SZ)
    def dogsit(s, t, u):
        """In the friend's chair, very straight, a dog."""
        return [dog(PAL + [-.02, -.10, .49], -.45, .20 * sm(.35, .75, u), .5 + .5 * np.sin(14 * t), t), s.he(t, smile=0, brow=.7, lid=1., head=(.25, .05, 0)), *s.set(t, 1.6)], ((-.30, -1.75 + .1 * u, 1.38), (.42, .4, 1.12), 46), s.rig(face=(.6, .2, 1.1), f=44)
    def gone(s, t, u): return [s.he(t, smile=0, brow=.6, lid=.95, head=(1.0, 0, 0)), dog(PAL + [-.02, -.10, .49], -.45, .2, .2, t), *s.set(t, 1.6)], ((-.30, -2.75 + .25 * u, 1.52), (.42, 1.6, 1.34), 52), s.rig(hall=10)
    def him4(s, t, u): return s.close(t, u, HIM, .62, [s.he(t, smile=0, brow=.75, sad=1.3, lid=1., head=(-.35 * sm(.1, .4, u), -.10 * sm(.1, .4, u), 0), gaze=(-.3 * sm(.1, .4, u), .2))], side=-.15, d=.95, z=SZ)
    def alone(s, t, u):
        """Three cups. Nobody. He is the only one who ever sat here."""
        return [s.he(t, smile=0, brow=.6, sad=1.3, lid=1., head=(-.45, -.05, 0)), *s.set(t, 2.)], ((-.12, -2.6 - .5 * u, 1.52 + .4 * u), (0, .8, 1.15), 60), s.rig(over=60 * (1 - .55 * sm(.2, .9, u)), key=16)
    # -- the song: Talk ---------------------------------------------------------------------------------------------------------------------------------
    def friend(s, t, i, jaw, **k): k = {**dict(hands=((.24, -.42, 1.24 + .12 * jaw), (-.24, -.42, 1.24)), lid=.7, brow=.4, smile=.6, big=1.15, head=(.1 * np.sin(5 * t + i), .05 * np.sin(6 * t + 2 * i), .06 * np.sin(4 * t + i))), **k}; return s.person('kid' if i % 2 else 'wet', t, jaw * (1 if (i + s.nb(t)) % 2 else .4), .2, legs=False, seed=i, **k)
    def seats(s, t, u):
        """On every beat there is one more of him at the table."""
        k = s.kick(t); a0 = s.of(t)[0]; n = 1 + s.nb(t) - s.nb(a0 + .01); o = [s.he(t, np.array([0, .72, 0]), 0., lid=1., brow=.8, sad=1.2, smile=0, jaw=.2 * k, head=(.5 * np.sin(4 * t), 0, 0))]
        for i in range(6): a = [1.05, -1.05, 1.85, -1.85, 2.6, -2.6][i]; P = np.array([.98 * np.sin(a), -.10 + .86 * np.cos(a), SZ]); o.append(s.friend(t, i, .5 * k + .25).at(rot('z', -a), P, 1. if i < n else 1e-4))
        w = .55 * (u - .5); return [*o, s.room, s.t3, cup((-.26, -.22, .79), rgb('#ffd84a'), t), cup((.28, -.22, .79), rgb('#3ad0c0'), t)], ((2.3 * np.sin(w), -2.55 * np.cos(w), 2.45), (0, .25, 1.05), 62 + 4 * k, .10 * np.sin(2 * t)), s.rig(over=70 + 60 * k)
    def line(s, t, u):
        """He keeps coming home."""
        k = s.kick(t); o = []
        for i in range(7): y = 5.6 - ((i * .95 + 1.9 * (t - T.DROP)) % 6.65); x = .88 - .80 * sm(2.4, -.5, y); o.append(s.person('wet' if i % 2 else 'kid', t, .5 * k, .2, legs=True, seed=i, walk=8 * t + i, big=1.12, lid=.7, brow=.4, smile=.3, head=(.12 * np.sin(5 * t + i), 0, .05 * np.sin(4 * t + i)), hands=((.27, -.20, .97), (-.27, -.20, .97))).at(rot('z', -.25 * sm(2.4, .5, y)), (x, y, .03 * k)))
        return [*o, s.room], ((-.15, -2.6, 1.50), (.42, 1.5, 1.26), 60, .05 * np.sin(np.pi * s.nb(t))), s.rig(hall=90 + 60 * k, over=50 + 40 * k)
    def faces(s, t, u):
        """All of them talking at once, round and round, and him in the middle."""
        k = s.kick(t); o = [box((0, 1.6, 1.5), (4, .04, 4), rgb('#e2452e') if s.nb(t) % 2 else TEAL, 1.5, .3, sub=12)]
        for i in range(14): r = .74 if i < 6 else 1.36; a = 2 * np.pi * i / (6 if i < 6 else 8) + (.7 if i < 6 else -.5) * t; f = s.p['kid'].face(jaw=.75 * k * (1 if (i + s.nb(t)) % 2 else .5) + .1, wide=.2, lid=.7, brow=.4, smile=.6, sad=0, gaze=(0, 0)); f.V = f.V / s.p['kid'].L['head']; o.append(f.at(rot('y', -a + np.pi / 2), (r * np.cos(a), .5 + .2 * (i >= 6), 1.5 + r * np.sin(a)), .24 * (1 + .10 * k)))
        f = s.p['man'].face(jaw=.1, wide=0, lid=1., brow=.8, smile=0, sad=1.3, gaze=(.3 * np.sin(5 * t), 0)); f.V = f.V / s.p['man'].L['head']; o.append(f.at(rot('y', .08 * np.sin(np.pi * s.nb(t))), (0, .30, 1.5), .27)); return o, ((0, -2.35 + .35 * u, 1.5), (0, 0, 1.5), 50, .25 * np.sin(1.2 * t)), ([('his', 'SPOT', (-1.0, -2.2, 2.9), 90, (1, .92, .8), .3, (0, .4, 1.5), 60), ('key', 'AREA', (2.0, -1.5, 2.0), 80, (1, .7, .5), .9, (0, .4, 1.5)), ('hall', 'POINT', (-1.8, .2, .3), 40, (.4, .7, 1), .4, None)] + [('x%d' % i, 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None) for i in range(5)], ((.24, .22, .40), .8))
    def long(s, t, u):
        """One table, as long as the night. Nobody is saying it to him."""
        k = s.kick(t); o = [box((0, 7, .74), (.52, 9., .04), rgb('#ff6a9c'), .8, sub=26), box((0, 7, .40), (.44, 9., .32), rgb('#c23a7a'), .9, sub=22)]; g = np.meshgrid(np.linspace(-3, 3, 24), np.linspace(-3, 18, 80), indexing='ij'); X = np.stack([g[0], g[1], 0 * g[0]], -1).reshape(-1, 3); o.append(Mesh(X, grid_faces(24, 80), mix(rgb('#0f8f8a'), rgb('#0a2a4c'), ((np.floor(X[:, 0] / .4) + np.floor(X[:, 1] / .4)) % 2)[:, None]), (0, 1, 0), 1.))
        o += [box((0, 17.6, 2.), (3.1, .04, 2.4), rgb('#2a1a7a'), 1.4, .15, sub=20), box((0, 7.5, 4.15), (3.1, 10.6, .04), rgb('#0a4a5c'), 1.4, sub=20), box((0, 17.4, 1.2), (.55, .04, 1.2), rgb('#ffe08a'), 1.2, 1.2, sub=8)]
        for x, d in ((-3, 1), (3, -1)): o.append(wall((x, -3 if d > 0 else 18, 0), (0, 21 * d, 0), (0, 0, 4.2), tiles, TEAL, INK, step=.09))
        for i in range(14): y = .4 + 1.05 * (i // 2); sg = 1 if i % 2 else -1; o.append(s.friend(t, i, .6 * k + .2, head=(.25 * sg, .05 * np.sin(6 * t + i), 0)).at(rot('z', -sg * 1.15), (sg * .86, y, SZ + .05 * k * (i % 3 == 0))))
        for i in range(7): o.append(cup((.22 * (-1) ** i, .2 + 1.05 * i, .79), [rgb('#ffd84a'), rgb('#3ad0c0')][i % 2], t + i))
        o.append(dog((.05, 1.9 + 3.2 * u, .78 + .06 * abs(np.sin(9 * t))), np.pi, 0, .8 * k, t)); return o, ((.10 * np.sin(2 * t), -1.5 + 2.2 * u, 1.72), (0, 6, .95), 66 + 4 * k, .06 * np.sin(np.pi * s.nb(t))), ([('his', 'SPOT', (-.5, -2.2, 3.2), 120, (1, .9, .75), .3, (0, 2.5, 1.1), 60)] + [('l%d' % i, 'POINT', (0, 1.2 + 3.1 * i, 2.7), 70 + 50 * k * (i % 2 == s.nb(t) % 2), (1, .80, .5), .25, None) for i in range(4)] + [('x%d' % i, 'POINT', (0, 0, -9), 0, (1, 1, 1), .1, None) for i in range(3)], ((.18, .18, .42), .8))
    def swap(s, t, u):
        """The same kitchen. The friend is laughing with an empty chair; there is steam over the cup in front of it."""
        return [s.pal(t, smile=.85, jaw=.25 * max(0, np.sin(9 * t)), brow=.5, lid=.5, head=(-.15, .06 * np.sin(8 * t), 0)), *s.set(t, 1.4), dog((-.05, 1.25, 0), -.3, 0, .2, t)], ((s.CAM[0][0], s.CAM[0][1] - .1 + .25 * u, s.CAM[0][2]), s.CAM[1], s.CAM[2]), s.rig()
