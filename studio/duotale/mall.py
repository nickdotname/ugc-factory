"""nostalgia.hub.vhs: "we hid in the mall until it closed." Two mannequins who are not mannequins, and then the place wakes up for them. x Suspended"""
import json, os, re
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from kit import *
import duo
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 30; W0, H0, SPP, FLAT, BOUNCES = 432, 768, 10, False, 2
SONG, S_IN = 'suspended', 26.204; BAR = 4 * 60 / 156; DROP = 9.0; NB = 10; END = DROP + NB * BAR; N = round(END * FPS); B = [DROP + k * BAR for k in range(NB + 1)]; PI = np.pi
NEON = [rgb(h) for h in ('#ff3f8f', '#2fe0ff', '#ffd23f', '#7a5aff', '#4dffa0', '#ff7a2f')]; TILE, TILE2, WALL = rgb('#cfc4b2'), rgb('#8f5f66'), rgb('#c9a68a')
STROKES = dict(A=[[(0, 0), (.5, 1), (1, 0)], [(.2, .4), (.8, .4)]], C=[[(1, .85), (.6, 1), (.15, .8), (0, .5), (.15, .2), (.6, 0), (1, .15)]], D=[[(0, 0), (0, 1), (.6, .95), (1, .5), (.6, .05), (0, 0)]], E=[[(1, 1), (0, 1), (0, 0), (1, 0)], [(0, .5), (.8, .5)]], I=[[(.5, 0), (.5, 1)]], K=[[(0, 0), (0, 1)], [(1, 1), (0, .45), (1, 0)]], M=[[(0, 0), (0, 1), (.5, .4), (1, 1), (1, 0)]], N=[[(0, 0), (0, 1), (1, 0), (1, 1)]], O=[[(.5, 0), (.1, .2), (0, .5), (.1, .8), (.5, 1), (.9, .8), (1, .5), (.9, .2), (.5, 0)]], P=[[(0, 0), (0, 1), (.8, .95), (.95, .72), (.8, .5), (0, .45)]], R=[[(0, 0), (0, 1), (.8, .95), (.95, .72), (.8, .5), (0, .45)], [(.4, .45), (1, 0)]], S=[[(.95, .85), (.5, 1), (.08, .78), (.5, .5), (.92, .22), (.5, 0), (.05, .15)]], T=[[(0, 1), (1, 1)], [(.5, 1), (.5, 0)]], U=[[(0, 1), (0, .25), (.5, 0), (1, .25), (1, 1)]], V=[[(0, 1), (.5, 0), (1, 1)]], Y=[[(0, 1), (.5, .5), (1, 1)], [(.5, .5), (.5, 0)]])


def neon(w, c, h, col, on=1., yaw=0., r=None):
    """A word in glass tubes, its middle at c, read from -y."""
    r = .055 * h / .5 if r is None else r; o = []; x = 0
    for ch in w:
        for st in STROKES.get(ch, []): o.append(tube(np.array([(x + a * .62 * h, 0, b * h) for a, b in st]), r, col, 7, .3, up=(0, 1, 0), E=.02 + 2.4 * on))
        x += .86 * h
    m = join(o); m.V = m.V - [(x - .24 * h) / 2, 0, h / 2]; return m.at(rot('z', yaw), c)


def icon(k, c, h, col, on=1., yaw=0.):
    t = np.linspace(0, 2 * PI, 41)
    P = dict(star=[np.stack([(.5 + .28 * np.cos(5 * t)) * np.sin(t), 0 * t, (.5 + .28 * np.cos(5 * t)) * np.cos(t)], 1)], heart=[np.stack([.55 * np.sin(t) ** 3, 0 * t, .42 * np.cos(t) - .17 * np.cos(2 * t) - .07 * np.cos(3 * t)], 1)], cone=[np.array([(-.3, 0, .1), (0, 0, -.6), (.3, 0, .1)]), np.stack([.32 * np.cos(t), 0 * t, .28 + .28 * np.sin(t)], 1)], note=[np.array([(-.2, 0, -.4), (-.2, 0, .5), (.35, 0, .62), (.35, 0, -.28)]), np.stack([-.32 + .13 * np.cos(t), 0 * t, -.42 + .1 * np.sin(t)], 1), np.stack([.23 + .13 * np.cos(t), 0 * t, -.30 + .1 * np.sin(t)], 1)])[k]
    return join([tube(p, .05, col, 7, .3, up=(0, 1, 0), E=.02 + 2.4 * on) for p in P]).at(rot('z', yaw), c, h)


HW = 2.7; SHOPS = [('TOYS', 'star'), ('VIDEO', 'note'), ('SODA', 'cone'), ('ARCADE', 'star'), ('MUSIC', 'note'), ('CANDY', 'heart')]; NAMES = ['TOYS', 'VIDEO', 'SODA', 'ARCADE', 'MUSIC', 'CANDY']
def corridor(on, y0=-4, n=6, open_=0.):
    """The long way: shops on both sides, a floor that shines, planters. on: a list, how lit each pair of shops is."""
    y1 = y0 + 5 * n + 5; x = np.arange(-HW, HW + .01, .15); y = np.arange(y0 - 3, y1, .15); X, Y = np.meshgrid(x, y, indexing='ij'); ch = (np.floor((X + 9) / .6) + np.floor((Y + 90) / .6)) % 2; band = np.abs(np.abs(X) - 1.35) < .15; C = np.where(ch[..., None] > 0, TILE, TILE * .72); C = np.where(band[..., None], TILE2, C); o = [Mesh(np.stack([X, Y, 0 * X], -1).reshape(-1, 3), grid_faces(len(x), len(y)), C.reshape(-1, 3), S=.10)]
    o += [box((0, (y0 + y1) / 2, 4.25), (HW + 1.4, (y1 - y0) / 2 + 3, .08), rgb('#8a7468'), .9), *[box((0, v, 4.14), (.55, 1.0, .04), rgb('#dfe8ff'), .5, .05 + .5 * on[min(n - 1, max(0, int((v - y0) / 5)))]) for v in np.arange(y0 + 2.5, y1, 5)]]
    for i in range(n + 1):
        yy = y0 + 5 * i
        for sg in (-1, 1): o += [box((sg * (HW + .1), yy, 2.1), (.28, .28, 2.1), WALL * .9, .7), box((sg * (HW - .19), yy, 1.2), (.03, .16, .9), rgb('#5fc0b8'), .4)]
    for i in range(n):
        yy = y0 + 5 * i + 2.5; k = on[i]
        for sg in (-1, 1):
            j = (2 * i + (sg > 0)) % 6; col = NEON[j]; yaw = -sg * PI / 2 * -1; o += [box((sg * (HW + .35), yy, 3.55), (.25, 2.25, .62), rgb('#3a2c3c'), .6), box((sg * (HW - .42), yy - 2.42, 3.25), (.44, .05, .42), rgb('#1c1424'), .4), icon(('star', 'heart', 'cone', 'note')[j % 4], (sg * (HW - .42), yy - 2.52, 3.25), .55, col, k), icon(('star', 'heart', 'cone', 'note')[j % 4], (sg * (HW - .42), yy - 2.32, 3.25), .55, col, k), box((sg * (HW + .08), yy, 3.05), (.03, 2.2, .035), col, .3, .02 + 2. * k), box((sg * (HW + .08), yy, 4.0), (.03, 2.2, .035), col, .3, .02 + 2. * k), box((sg * (HW + 1.3), yy, 1.45), (.05, 2.2, 1.45), mix(rgb('#2a2230'), col, .35), .9, .25 * k)]
            sh = max(0, 1 - open_ * 1.3 * k); [o.append(box((sg * (HW + .22), yy, 2.86 - 2.8 * sh * q), (.03, 2.2, .055), rgb('#8f9399'), .35)) for q in np.linspace(0, 1, 22) if sh > .02]
            for q in (-1.3, 0, 1.3): o.append(ball((sg * (HW + .85), yy + q, .55), (.28, .3, .55), NEON[(j + int(q) + 2) % 6] * .8, 12, .5, .10 * k)) if sh < .9 else None
    o += [box((0, y1 - .5, 2), (HW + 1, .1, 2.2), rgb('#3a2c4a'), .7), icon('star', (0, y1 - .7, 2.4), 2.4, NEON[2], on[-1])]
    for j, v in enumerate(np.arange(y0 + 5, y1 - 4, 5)): X0 = 1.95 * (-1) ** j; o += [box((X0, v, .28), (.40, .40, .28), WALL * .7, .6), *[tube(spline([(X0, v, .5), (X0 + .25 * np.cos(a), v + .25 * np.sin(a), 1.15), (X0 + .55 * np.cos(a), v + .55 * np.sin(a), 1.0)], 8), np.linspace(.05, .01, 8) * 1.6, rgb('#2f8a4a'), 6, .7) for a in np.linspace(0, 6.28, 10)[:-1]]]
    return join(o)


def window(lit=.4):
    """The shop window they stand in: glass has no picture of its own here, only its frame and a sign."""
    o = [box((0, 1.25, 1.5), (2.4, .05, 1.6), mix(rgb('#38283f'), NEON[3], .12), .9), box((0, .2, -.02), (2.4, 1.1, .06), rgb('#7a5a48'), .5), box((0, -.98, .02), (2.4, .10, .16), rgb('#a89c8c'), .4), box((0, -.98, 3.02), (2.4, .10, .18), rgb('#a89c8c'), .4)] + [box((sg * 1.55, -.98, 1.5), (.08, .09, 1.6), rgb('#a89c8c'), .4) for sg in (-1, 1)]
    for i, (x, c) in enumerate(((-1.05, 0), (1.08, 2), (0, 4))): o.append(box((x, .85, .20 + .1 * i), (.22, .2, .2 + .1 * i), NEON[c] * .5, .8))
    return join(o)


def dummy(who, **k):
    """One of the real mannequins."""
    m = who.pose(**k); return m
def plain(m, c=(.62, .60, .58)): m.C = np.broadcast_to(np.asarray(c), m.C.shape) * (.75 + .5 * (m.C @ [.3, .6, .1])[:, None]); m.S = np.full(len(m.V), .28); return m


def horse(col, pole=True):
    o = [ball((0, 0, 1.05), (.24, .52, .27), col, 18, .3), tube(spline([(0, -.38, 1.12), (0, -.58, 1.42), (0, -.66, 1.66)], 8), np.linspace(.17, .11, 8), col, 12, .3), ball((0, -.80, 1.66), (.10, .22, .11), col, 12, .3), box((0, .02, 1.30), (.20, .20, .04), rgb('#c0283a'), .5)]
    for sg in (-1, 1): o += [tube(spline([(sg * .12, -.32, .95), (sg * .13, -.62, .72), (sg * .13, -.50, .42)], 7), .055, col, 8, .3), tube(spline([(sg * .12, .32, .95), (sg * .13, .52, .66), (sg * .13, .70, .40)], 7), .06, col, 8, .3), ball((sg * .06, -.70, 1.82), (.03, .03, .07), col, 8, .3)]
    o.append(tube(spline([(0, .48, 1.15), (0, .72, 1.05), (0, .80, .70)], 7), np.linspace(.09, .03, 7), rgb('#ffd98a'), 8, .6)); o += [tube(spline([(0, -.42 - .06 * i, 1.32 + .09 * i), (0, -.34 - .05 * i, 1.36 + .09 * i)], 4), .06, rgb('#ffd98a'), 7, .6) for i in range(5)]
    return join(o + ([tube([(0, 0, 0), (0, 0, 3.2)], .035, rgb('#ffc648'), 8, .15)] if pole else []))


class Film:
    def __init__(s):
        s.r, s.b = duo.two(); s.win = window(); s.hs = [horse(c) for c in (rgb('#f2ece0'), rgb('#ffb0c8'), rgb('#9fd8ff'), rgb('#ffe08a'))]; s.dark = corridor([0] * 6); r = np.random.default_rng(4)
        s.shots = [(0, s.front), (2.6, s.torch), (5.5, s.off), (7.0, s.now), (B[0], s.wake), (B[1], s.runs), (B[2], s.fountain), (B[3], s.ride), (B[4], s.ride2), (B[5], s.cart), (B[6], s.game), (B[7], s.party), (B[8], s.floor), (B[9], s.back)]; s.shots = [(a, n, f) for (a, f), n in zip(s.shots, [q[0] for q in s.shots[1:]] + [END])]
    def of(s, t): return next(x for x in reversed(s.shots) if t >= x[0] - 1e-6)
    # two mannequins
    def still(s, look=0., nerv=0., turn=0., smile=.95, t=0.):
        R = s.r.pose(at=(-.43, 0, .05), yaw=.18, head=(.22 - .3 * turn, -.10, .08 + .0 * nerv), hands=((.32, .10, 1.02), (-.46, -.30, 1.42)), grip=('rest', 'open'), wrist=((0, 0, 0), (0, -.5, 0)), legs=((.15, -.14, .07), (-.12, .10, .07)), face=dict(lid=.92, low=.5, smile=smile, jaw=.02, brow=.5, sad=.3, gaze=(-.55 * look, .02)))
        Q = s.b.pose(at=(.45, .05, .05), yaw=-.18, head=(-.25 + .3 * turn, -.12, -.06), hands=((.44, -.34, 1.34), (-.30, .02, 1.02)), grip=('point', 'rest'), wrist=((0, -.4, 0), (0, 0, 0)), legs=((.13, .08, .07), (-.14, -.16, .07)), face=dict(lid=.95, low=.5, smile=smile * .9, jaw=0, brow=.6, sad=.3, gaze=(.55 * look, .02 - .1 * nerv))); return R, Q
    @staticmethod
    def lamp(pos, at, e, c=(1, .95, .85), a=34, size=.05): return ('torch', 'SPOT', pos, e, c, size, at, a)
    FILL = ('fill', 'POINT', (0, -2.6, 2.7), 26, (.55, .62, 1.), .5, None)
    def front(s, t, u): h = .03 * np.sin(2.1 * t); return [s.win, *s.still()], ((h, -4.6 + .30 * u, 1.45 + .02 * np.sin(3.3 * t)), (h * .6, 0, 1.28), 45), [s.lamp((.35, -4.0, 1.7), (0, 0, 1.2), 420, a=52), s.FILL], ((.20, .24, .42), .25), .010 * np.sin(1.7 * t)
    def torch(s, t, u):
        q = t - 2.6; x = float(np.interp(q, [0, .9, 1.5, 2.1, 2.9], [3.4, .5, -.45, .55, -3.6])); n = float(sm(.95, 1.15, q) * sm(2.35, 2.1, q)); return [s.win, *s.still(look=np.clip(x * .9, -1, 1) if 0 else -n * np.sign(.05 - x) * 0 + n * (1 if x > 0 else -1) * -1, nerv=n)], ((.02 * np.sin(2 * t), -3.7, 1.60), (0, 0, 1.46), 42), [s.lamp((2.2 * np.sign(x) * 0 + 1.6, -5.2, 1.5), (x, 0, 1.45), 900, (.92, .96, 1), 20), ('fill', 'POINT', (0, -2.6, 2.9), 13, (.45, .52, 1.), .5, None)], ((.16, .20, .42), .20)
    def off(s, t, u): q = t - 5.5; k = 1. if q < .45 else (.7 if .52 < q < .60 else 0.); return [s.win, *s.still(look=.6 * sm(.7, .9, q))], ((0, -3.3, 1.5), (0, 0, 1.4), 45), [('fill', 'POINT', (0, -2.6, 2.7), 26 * k + 12, (.5, .6, 1.), .5, None)], ((.12, .15, .36), .22 + .1 * k)
    def now(s, t, u):
        q = t - 7.0; n = float(sm(.1, .35, q)); return [s.win, *s.still(turn=1.4 * n, look=.8 * n, smile=.4)], ((0, -3.1, 1.62), (0, 0, 1.55), 40), [('fill', 'POINT', (.4, -2.4, 2.4), 24, (.5, .6, 1.), .4, None), ('spark', 'POINT', (-1.2, -1.4, 2.6), 30 * (q > 1.55) * (np.sin(60 * q) > 0), NEON[0], .1, None)], ((.12, .15, .36), .30)
    def go(s, who, t, x, y, ph=0., yaw=PI, z=0, **a):
        w = 2 * PI * 2.6 * t + ph; k = np.sin(w); return who.pose(at=(x, y, z + .05 * abs(np.cos(w))), yaw=yaw, **{**dict(walk=w, stride=1.2, lean=.5, hands=((.32, -.30 * k - .1, 1.02 + .1 * k), (-.32, .30 * k - .1, 1.02 - .1 * k)), grip=('open', 'open'), face=dict(lid=.75, smile=1, jaw=.6, brow=.6, sad=.2)), **a})
    def lights(s, on, y0=-4): return [('n%d' % i, 'POINT', ((-1.5 if i % 2 else 1.5), y0 + 5 * i + 2.5, 3.0), 95 * on[i], NEON[(2 * i) % 6] * .6 + .35, .5, None) for i in range(6)]
    def wake(s, t, u): q = t - DROP; on = [float(sm(.16 * i, .16 * i + .08, q)) for i in range(6)]; return [corridor(on, open_=0), s.go(s.r, t, -.5, 1.2 + 4.5 * q), s.go(s.b, t, .55, 1.7 + 4.5 * q, 1.2)], ((.1 * np.sin(2 * t), -3.2 + 1.6 * u, 1.55), (0, 6, 1.75), 56), s.lights(on), ((.20, .18, .40), .25)
    def runs(s, t, u): q = t - B[1]; on = [1.] * 6; y = 19 - 6 * q; L = corridor(on, open_=1.); return [L, s.go(s.r, t, -.48, y, yaw=0), s.go(s.b, t, .50, y + .5, 1.2, yaw=0)], ((.2 * np.sin(3 * t), y - 3.4, 1.0), (0, y, 1.35), 50), s.lights(on), ((.24, .20, .42), .3), .04 * np.sin(4 * t)
    def hall(s, sky=1.):
        th = np.linspace(0, 2 * PI, 60, endpoint=False); r = np.linspace(.01, 8, 30); X = np.stack([r[:, None] * np.cos(th), r[:, None] * np.sin(th), 0 * r[:, None] * th], -1); ch = (np.floor(r / .7)[:, None] + np.floor(th / (PI / 15))[None]) % 2; o = [Mesh(X.reshape(-1, 3), grid_faces(30, 60, True), np.where(ch[..., None] > 0, TILE, TILE2 * .8).reshape(-1, 3), S=.08)]
        for i, a in enumerate(np.linspace(0, 2 * PI, 13)[:-1]):
            x, y = 7 * np.cos(a), 7 * np.sin(a); o += [box((0, 0, 2.6), (.3, .3, 2.6), WALL * .9, .6).at(rot('z', a), (x, y, 0)), box((0, 0, 2.7), (1.9, .12, .2), WALL * .6, .6).at(rot('z', a + PI / 12 + PI / 2), (7.1 * np.cos(a + PI / 12), 7.1 * np.sin(a + PI / 12), 0))]; b = a + PI / 12; o += [icon(('star', 'heart', 'cone', 'note')[i % 4], (6.9 * np.cos(b), 6.9 * np.sin(b), 3.6), .9, NEON[i % 6], 1, yaw=b - PI / 2), box((0, 0, 1.3), (1.6, .05, 1.3), mix(rgb('#2a2230'), NEON[(i + 2) % 6], .4), .8, .22).at(rot('z', b + PI / 2), (7.4 * np.cos(b), 7.4 * np.sin(b), 0))]
        return join(o)
    AT = [('a%d' % i, 'POINT', (4.2 * np.cos(a), 4.2 * np.sin(a), 3.4), 120, NEON[i] * .5 + .45, .5, None) for i, a in enumerate(np.linspace(0, 2 * PI, 5)[:-1])]
    def fountain(s, t, u):
        q = t - B[2]; b = q / BAR * 4; o = [s.hall(), tube([(0, 0, 0), (0, 0, .42)], [1.9, 1.9], WALL, 40, .4), tube([(0, 0, .38), (0, 0, .43)], [1.72, 1.72], rgb('#4ab8e8'), 40, .05, E=.25), tube([(0, 0, .4), (0, 0, 1.2)], [.35, .22], WALL, 16, .4)]; r = np.random.default_rng(1)
        for j in range(8):
            a = j * PI / 4 + .5 * q; h = 1.5 + 1.1 * abs(np.sin(PI * b + (j % 2) * PI / 2)); k = np.linspace(0, 1, 14); P = np.stack([(1.45 - 1.2 * k) * np.cos(a), (1.45 - 1.2 * k) * np.sin(a), .4 + h * 4 * k * (1 - k) * .9 + .7 * k], 1); o.append(tube(P, .035, mix(rgb('#bfeaff'), NEON[j % 6], .45), 6, .1, E=.7))
        k = abs(np.sin(PI * b)); w = PI * b
        for who, x, ph in ((s.r, -.52, 0), (s.b, .52, 1)): kk = np.sin(w + ph); o.append(who.pose(at=(x, -2.35, .22 * abs(kk)), yaw=.2 * kk, head=(.2 * kk, 0, .15 * kk), hands=((.50, -.2, 1.5 + .25 * kk), (-.50, -.2, 1.5 - .25 * kk)), grip=('open', 'open'), legs=((.18, 0, .07 + .08 * max(0, kk)), (-.18, 0, .07 + .08 * max(0, -kk))), face=dict(lid=.6, smile=1, jaw=.8, brow=.6)))
        for _ in range(60): v = (q * r.uniform(1, 2) + r.uniform()) % 1; a = r.uniform(0, 6.28); d = r.uniform(.4, 2.2); o.append(ball((d * np.cos(a), d * np.sin(a), .5 + 2.6 * v - 2.4 * v * v), .022, rgb('#e8fbff'), 5, .1, 1.2))
        return o, ((-.8 + 1.6 * u, -6.6, 1.3), (0, -.8, 1.45), 50), s.AT, ((.22, .18, .42), .3)
    def merry(s, t, ang):
        o = [s.hall()] if 0 else []; o += [tube([(0, 0, 0), (0, 0, .3)], [2.9, 2.9], rgb('#c0283a'), 44, .4), tube([(0, 0, .30), (0, 0, .33)], [2.8, 2.8], rgb('#e8c890'), 44, .3), tube([(0, 0, .3), (0, 0, 3.5)], [.55, .55], rgb('#f2d49a'), 24, .3), tube([(0, 0, 3.45), (0, 0, 3.8), (0, 0, 5.0)], [3.0, 3.0, .1], rgb('#d8344a'), 44, .5)]
        for i in range(36): a = i * 2 * PI / 36 + ang; o.append(ball((3.02 * np.cos(a), 3.02 * np.sin(a), 3.62), .075, rgb('#ffe9a8'), 7, .3, 2.6 * (.35 + .65 * ((i + int(t * 7.8)) % 2))))
        return o
    def seats(s, t, ang, n=8):
        o = []; 
        for i in range(n):
            a = ang + i * 2 * PI / n; z = .12 + .22 * np.sin(2.6 * t + i * 1.7); M = rot('z', a); p = np.array([2.1 * np.cos(a), 2.1 * np.sin(a), z]); h = s.hs[i % 4].at(M, p + [0, 0, 0]); o.append(h)
            if i in (0, 1): who = (s.r, s.b)[i]; m = who.pose(sit=.9, bob=-.18, legs=((.30, -.12, .06), (-.30, -.12, .06)), hands=((.16, -.34, .80), (-.52, -.1, 1.55 + .1 * np.sin(5 * t))) if i == 0 else ((.52, -.1, 1.55 + .1 * np.sin(5 * t)), (-.16, -.34, .80)), grip=('hold', 'open') if i == 0 else ('open', 'hold'), head=(-.3 if i == 0 else .35, -.05, .1 * np.sin(4 * t)), face=dict(lid=.7, smile=1, jaw=.7, brow=.6)); o.append(m.at(M, p + [0, 0, .88]))
        return o
    def ride(s, t, u): q = t - B[3]; ang = -PI / 2 - .55 + 1.1 * q; return [s.hall(), *s.merry(t, ang), *s.seats(t, ang)], ((0, -6.0, 1.5), (0, 0, 2.0), 54), s.AT, ((.22, .18, .42), .3)
    def ride2(s, t, u): q = t - B[4]; ang = 1.3 * q; a = ang + .28; e = (4.15 * np.cos(a - .55), 4.15 * np.sin(a - .55), 2.0); return [s.hall(), *s.merry(t, ang), *s.seats(t, ang)], (e, (2.0 * np.cos(a + .1), 2.0 * np.sin(a + .1), 1.85), 47), s.AT + [('cl', 'POINT', (3.6 * np.cos(a - .3), 3.6 * np.sin(a - .3), 3.0), 60, (1, .85, .7), .4, None)], ((.22, .18, .42), .3), .05 * np.sin(3 * t)
    def cart(s, t, u):
        q = t - B[5]; y = -2 + 8.5 * q; on = [1.] * 6; g = rgb('#c8ccd4'); C = []
        for z in np.linspace(.45, 1.0, 6): C += [tube([(-.36, -.55, z), (.36, -.55, z), (.36, .55, z), (-.36, .55, z), (-.36, -.55, z)], .013, g, 5, .2, caps=False)]
        for x in np.linspace(-.36, .36, 7): C += [tube([(x, -.55, .45), (x, -.55, 1.0)], .011, g, 5, .2), tube([(x, .55, .45), (x, .55, 1.0)], .011, g, 5, .2)]
        C += [tube([(-.36, .68, 1.12), (.36, .68, 1.12)], .025, NEON[0], 8, .3)] + [ball((x, yy, .1), .1, rgb('#30343c'), 10, .5) for x in (-.3, .3) for yy in (-.45, .45)] + [tube([(sg * .3, yy, .15), (sg * .34, yy, .46)], .02, g, 6, .2) for sg in (-1, 1) for yy in (-.45, .45)]
        wob = .10 * np.sin(5 * t); cart = join(C + [s.r.pose(at=(0, .05, .14), sit=.9, bob=-.16, hands=((.52, -.15, 1.55), (-.52, -.15, 1.55)), grip=('open', 'open'), legs=((.14, -.42, .42), (-.14, -.42, .42)), head=(0, -.1, .15 * np.sin(6 * t)), face=dict(lid=.9, smile=1, jaw=.95, brow=1.))]).at(rot('z', wob), (.25 * np.sin(3 * t), 0, 0)); push = s.go(s.b, t, .25 * np.sin(3 * t), 1.12, yaw=0, hands=((.24, -.42, 1.10), (-.24, -.42, 1.10)), grip=('hold', 'hold'), lean=.9)
        m = join([cart, push]); m = m.at(rot('z', PI), (0, 0, 0)); m = join([cart, push]); yy = 24 - 8.5 * q; return [corridor(on, open_=1.), m.at(None, (0, yy, 0))], ((.35 * np.sin(2.4 * t), yy - 2.6, 1.0), (0, yy, 1.15), 58), s.lights(on), ((.24, .20, .42), .3), .07 * np.sin(5 * t)
    def game(s, t, u):
        q = t - B[6]; o = [box((0, 1.9, 2), (5, .1, 2.4), rgb('#241a34'), .8), box((0, 0, -.03), (5, 4, .03), rgb('#3a2a5a'), .25)]; r = np.random.default_rng(2)
        for i, x in enumerate((-2.2, -1.1, 0, 1.1, 2.2)): c = NEON[i % 6]; o += [box((x, 1.3, .9), (.46, .42, .95), c * .35, .4), box((x, .86, 1.45), (.36, .03, .30), mix(rgb('#0a0a18'), NEON[(i + 1 + int(t * 7.8)) % 6], .6), .2, 1.2), box((x, .80, 2.0), (.44, .16, .16), c, .3, 1.5)]
        o += [ball((r.uniform(-2.5, 2.5), r.uniform(-1.5, 1.7), .012), (.05, .05, .006), NEON[r.integers(6)], 7, .4, 1.) for _ in range(50)]; k = np.sin(2 * PI * q / (BAR / 4)); j = abs(k); fl = NEON[int(t * 7.8) % 6]
        o += [box((0, -1.62, .82), (.9, .28, .10), rgb('#20182c'), .3), box((0, -1.88, .60), (.9, .06, .32), NEON[3] * .5, .4, .3)] + [tube([(x, -1.62, .9), (x + .05 * k, -1.62 - .04 * k, 1.08)], .018, rgb('#c8ccd4'), 6, .2) for x in (-.42, .42)] + [ball((x + .05 * k, -1.62 - .04 * k, 1.12), .055, c, 10, .2) for x, c in ((-.42, rgb('#ff4a4a')), (.42, rgb('#3f8dff')))]
        o += [s.r.pose(at=(-.40, -1.05, .02 * j), lean=.55, yaw=.05, hands=((.24, -.55, .98 + .03 * j), (.02 + .05 * k, -.56, 1.08)), grip=('point', 'hold'), head=(-.05, .10, .08 * k), face=dict(lid=.95, smile=.9, jaw=.4 + .4 * j, brow=.9)), s.b.pose(at=(.40, -1.05, .02 * j), lean=.55, yaw=-.05, hands=((.24, -.55, .98 + .03 * j), (.02 + .05 * k, -.56, 1.08)), grip=('point', 'hold'), head=(.05, .10, -.08 * k), face=dict(lid=.7, smile=.3, jaw=.15, brow=-.6, sad=-.3))]
        return o, ((.12 * np.sin(2 * t), -4.5 + .2 * u, 1.75), (0, -.9, 1.38), 42), [('scr', 'POINT', (0, -2.1, 1.35), 26, fl * .7 + .3, .3, None), ('b1', 'POINT', (-2, -1, 3), 60, NEON[0] * .6 + .3, .4, None), ('b2', 'POINT', (2, -1, 3), 60, NEON[1] * .6 + .3, .4, None)], ((.2, .16, .4), .3)
    def party(s, t, u):
        q = t - B[7]; w = 2 * PI * q / (BAR / 2); k = np.sin(w); o = [s.hall()]
        for i, (x, y) in enumerate(((-.55, 0), (.55, 0), (-1.55, .9), (1.55, .9), (-.95, 1.9), (.95, 1.9), (0, 1.5))):
            m = (s.r, s.b)[i % 2].pose(at=(x + .12 * k, y, .10 * abs(np.cos(w))), yaw=.3 * k, head=(.2 * k, 0, .2 * k), hands=((.46, -.25, 1.2 + .55 * max(0, k)), (-.46, -.25, 1.2 + .55 * max(0, -k))), grip=('open', 'open'), legs=((.17, 0, .07 + .1 * max(0, k)), (-.17, 0, .07 + .1 * max(0, -k))), face=dict(lid=.6 if i < 2 else 1., smile=1, jaw=.5 if i < 2 else 0, brow=.4)); o.append(m if i < 2 else plain(m))
        r = np.random.default_rng(8)
        for i in range(16):                                      # fire from the floor, "it's all in flames"
            a = i * PI / 15 ; h = 1.6 + 1.0 * np.sin(9 * t + i * 2.1); x, y = 3.9 * np.cos(a), 1.6 + 2.6 * np.sin(a); o.append(tube(spline([(x, y, 0), (x + .1 * np.sin(8 * t + i), y, h * .5), (x + .2 * np.sin(7 * t + i), y, h)], 7), np.array([.10, .16, .15, .12, .08, .04, .005]) * 1.4, rgb('#ff8a2a'), 7, .5, E=1.8))
        for _ in range(70): v = (r.uniform() + q * r.uniform(.3, .6)) % 1; o.append(ball((r.uniform(-3, 3), r.uniform(-1.5, 3), 4.4 * (1 - v)), .035, NEON[r.integers(6)], 5, .4, 1.4))
        return o, ((0, -5.2 + .3 * u, 1.35), (0, .4, 1.6), 47), s.AT, ((.26, .18, .40), .3)
    def floor(s, t, u):
        q = t - B[8]; R = s.r.pose(at=(0, 0, 0), hands=((-.36 + .72, -.14, .95), (-.44, -.1, 1.55)), grip=('rest', 'open'), head=(.10, -.1, .05), face=dict(lid=.55, smile=.9, jaw=.1, brow=.3)); Q = s.b.pose(at=(0, 0, 0), hands=((.36, -.12, .95), (-.30, -.14, .95)), head=(-.5, -.05, 0), face=dict(lid=.5, smile=.9, jaw=.05, brow=.2)); L = rot('x', -PI / 2) @ rot('z', 0); lie = lambda m, a, p: Mesh(m.V @ rot('x', -PI / 2).T @ rot('z', a).T + p, m.F, m.C, m.D, m.S, m.E)
        return [s.hall(), lie(R, .06, np.array([-.36, -5.3, .18])), lie(Q, -.06, np.array([.40, -5.3, .18]))], ((0, -4.35, 5.0 - .5 * u), (0, -4.34, 0), 40), [('moon', 'AREA', (1.5, -3.4, 5.5), 210, (.6, .72, 1.), 2.2, (0, -4.4, 0)), ('w', 'POINT', (-2.5, -5.4, 1.5), 40, (1, .6, .5), .5, None)], ((.18, .2, .42), .3), .10 * u
    def back(s, t, u):
        q = t - B[9]; n = float(sm(.55, .75, q)); R, Q = s.still(turn=0, look=0); return [s.win, R, Q], ((.02, -3.85, 1.45), (0, 0, 1.28), 45), [('sunup', 'AREA', (-3, -4.5, 3.2), 330, (1, .80, .55), 1.5, (0, 0, 1)), s.FILL], ((.55, .48, .50), .35)
    def at(s, t): a, n, f = s.of(t); x = f(t, (t - a) / (n - a)); return join(x[0]), x[1], x[2], x[3], (x[4] if len(x) > 4 else 0.)

    # ---- what a camcorder writes on its picture
    @staticmethod
    def font(px, k='d'): return ImageFont.truetype({'d': os.path.join(HERE, '..', '..', 'fonts', 'DejaVuSansMono-Bold.ttf')}[k], px)
    def words(s):
        if not hasattr(s, 'W'):
            with open(os.path.join(HERE, '..', 'songs', SONG, 'lines.json')) as f: L = json.load(f)
            w = [(re.sub('(?i)shit', 's***', re.sub('(?i)fuck', 'f***', a)).strip('.,').lower().replace('thats', "that's"), DROP + b - S_IN) for _, l in L for a, b in l]; w = [x for x in w if DROP - .02 < x[1] < END - .1]; s.W = []; c = []
            for x in w:
                if c and (len(c) == 5 or x[1] - c[-1][1] > .7 or sum(len(q[0]) + 1 for q in c) + len(x[0]) > 20): s.W.append(c); c = []
                c.append(x)
            s.W.append(c)
        return s.W
    def over(s, im, t):
        """The words go in under the tape, so they shake and bleed with it."""
        return im
    def write(s, im, t):
        p = Image.fromarray(im); d = ImageDraw.Draw(p); k = W0 / 1080; T = lambda x, y, w, px, c=(240, 240, 232), a='mm': d.text((x * k, y * k), w, font=s.font(max(8, int(px * k))), fill=c, anchor=a, stroke_width=max(1, int(px * k * .10)), stroke_fill=(14, 12, 22))
        if int(t * 1.4) % 2 == 0: d.ellipse((92 * k, 272 * k, 122 * k, 302 * k), fill=(255, 50, 50))
        T(140, 288, 'REC', 40, a='lm'); m = 11 * 60 + 52 + int(t * (0 if t < DROP else 24)); m2 = m % 1440; T(930, 288, 'SP 0:%02d:%02d' % (int(t) // 60, int(t) % 60), 36, a='rm'); mm = 0 if t < DROP else int((t - DROP) * 24); hh = (23 * 60 + 52 + mm) % 1440 if t < B[9] else 6 * 60 + 58; T(92, 1420, '%s %d:%02d' % ('PM' if 720 <= hh else 'AM', (hh // 60 - 1) % 12 + 1, hh % 60), 40, a='lm'); T(92, 1470, 'DEC %d 1999' % (30 if 720 <= hh else 31), 40, a='lm'); T(930, 1470, 'Suspended', 30, a='rm'); T(930, 1432, 'Close Quarters', 24, a='rm')
        for a, b, w, y in ((0, 2.6, 'we hid in the mall', 385), (0, 2.6, 'until it closed', 455), (4.0, 5.4, "(don't move)", 1290), (7.25, 7.9, 'now?', 1290), (7.98, 8.75, '...now', 1290)):
            if a <= t < b: T(510, y, w, 62 if y < 1000 else 56, (255, 240, 120) if y > 1000 else (255, 255, 250))
        if t >= DROP:
            for c in s.words():
                nx = min([w[0][1] for w in s.W if w[0][1] > c[0][1]] + [c[-1][1] + 1.]); e = min(nx - .02, c[-1][1] + 1.)
                if c[0][1] - .02 <= t < e: w = ' '.join(a for a, b in c if b <= t + .03); full = ' '.join(a for a, _ in c); T(510, 400, w, min(76, int(900 / (len(full) * .602))), (255, 236, 90))
        return np.array(p)


def look():
    """The tape: soft, its colours late and bleeding to the right, lines that slip, a band of noise at the bottom, a stronger tear at a cut."""
    F = Film.__new__(Film); cuts = [round(b * FPS) for b in B] + [round(2.6 * FPS), round(5.5 * FPS), round(7 * FPS)]
    def L(im, i, still=False):
        im = F.write(im.copy(), i / FPS); rg = np.random.default_rng(i); a = im.astype('f4'); hot = np.clip(a - 175, 0, 255); a += .55 * cv2.GaussianBlur(hot, (0, 0), 7) + .30 * cv2.GaussianBlur(hot, (0, 0), 20); a = 18 + a * .90; y = cv2.cvtColor(np.clip(a, 0, 255).astype(np.uint8), cv2.COLOR_RGB2YCrCb).astype('f4'); h, w = y.shape[:2]
        l = y[..., 0]; l = l + .7 * (l - cv2.GaussianBlur(l, (0, 0), 1.3)); c = cv2.resize(cv2.resize(y[..., 1:], (w // 7, h // 2), interpolation=cv2.INTER_AREA), (w, h)); c = np.roll(c, 4, 1); c = 128 + (c - 128) * 1.18; n = cv2.GaussianBlur(rg.normal(size=(h, w)).astype('f4'), (5, 1), 1.1) * 7; l = l + n; l *= (1 - .06 * (np.arange(h) % 3 == 0))[:, None]; c += cv2.resize(rg.normal(size=(h // 4, w // 10, 2)).astype('f4'), (w, h)) * 4.5
        near = min([i - q for q in cuts if i >= q] or [99]); sh = .5 * np.sin(np.arange(h) * .05 + i * .7) + rg.normal(size=h) * .22; b0 = h - 16 + int(4 * np.sin(i * .9)); sh[b0:] += np.linspace(0, 16, h - b0)
        if near < 4: q = int(rg.uniform(.1, .8) * h); sh[q:q + 50] += rg.uniform(10, 26) * np.hanning(100)[50:][:len(sh[q:q + 50])]
        o = np.dstack([l, c]); X = (np.arange(w)[None] + sh[:, None]).astype('f4'); Y = np.broadcast_to(np.arange(h, dtype='f4')[:, None], (h, w)); o = cv2.remap(o, X, Y.copy(), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); o[b0:, :, 0] += rg.normal(size=(h - b0, w)) * 26; o = cv2.cvtColor(np.clip(o, 0, 255).astype(np.uint8), cv2.COLOR_YCrCb2RGB); return cv2.resize(o, (1080, 1920), interpolation=cv2.INTER_CUBIC)
    return L


SOUNDS = [(0, 'room', DROP)] + [(2.7 + .42 * i, 'step', 0) for i in range(7)] + [(3.0, 'keys', 0), (4.3, 'keys', 0), (5.95, 'clunk', 0), (7.25, 'whisper', .22), (7.98, 'whisper', .5), (8.55, 'buzz', .4)]
AFTER = [(DROP, 'clunk', 0)]
