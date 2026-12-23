"""Myth of Sisyphus, 127.18-144.82 s: ten bars, nine materials, one run, the boulder behind them all the way. The stretch is ten whole bars
(136.0 bpm, measured on the drum stem; bar lines at 127.18 + 1.7644 k) and the words of every bar start a sixth of a second after its line.
It stops on "miss my trip and my -", where Dylan trips head over heels into "I start again"."""
import math
import numpy as np
from .rig import clamp, ss, bump, key, rx, ry, rz
T0, BAR, N = 127.18, 1.7644, 10
DUR = BAR * N; T1 = T0 + DUR; BEAT = BAR / 4; SPEED = 56.46 / DUR        # 56.46 = once round the record in one loop
FAST = 1.4                                                               # the other worlds go by faster
ORDER = ['vinyl', 'stitch', 'sushi', 'chalk', 'lava', 'xray', 'balloon', 'circuit', 'felt']
GLOW = dict(lava=1., xray=.5, circuit=1., balloon=0., chalk=0.)
WORDS_AT, WORDS_Y = 3.6, 262
def beat(t): return math.exp(-((t % BEAT) / BEAT) * 4.5)

def seam(t):
    k = int((t + .13) // BAR); q = t - k * BAR
    if 1 <= k <= 8 and -.13 <= q < .27: return dict(kind=k, p=(q + .13) / .40, mats=[ORDER[k - 1], ORDER[k]])
    if t >= 9 * BAR: return dict(kind=9, p=(t - 9 * BAR) / BAR, mats=ORDER)
    return dict(kind=0, p=0., mats=[ORDER[max(0, min(8, int(t // BAR)))]])

def cards(w):
    """Every sung word, in the rows it is hung in. The film checks them against lines.json by position."""
    n = [0]
    def r(h, *ws):
        o = []
        for x in ws: big = (x.isupper() and len(x) > 1) or x[0] in '#6'; o.append((x, n[0], big)); n[0] += 1
        return dict(h=h, w=o)
    C = []
    def card(out, *rows, **k): C.append(dict(rows=list(rows), out=out, **k))
    at = lambda i: w[i][1]
    S = [  # rows of (height, words); the card leaves when the next one starts
        [(150, 'I', 'START'), (190, 'AGAIN,')], [(92, "where", "I'm"), (150, 'STARTING'), (190, 'OFF,')],
        [(122, "It's", 'like'), (230, '6:50')], [(120, 'and', "I'm", 'already'), (190, 'CROSSED,')],
        [(92, 'Need', 'a'), (150, 'TWO', 'PIECER')], [(92, 'and', 'a'), (170, 'MOLOTOV,')],
        [(92, 'Get', 'to'), (230, 'NOON,')], [(84, 'tweaking', "'bout", 'some'), (150, 'GOLLY'), (150, 'GOSH,')],
        [(92, 'And', 'the'), (150, 'ROOM'), (170, 'HEAT')], [(92, 'is', '#$@!ing'), (150, 'HELLISH'), (190, 'HOT,')],
        [(92, 'I', "can't"), (150, 'SEE'), (160, 'THROUGH,')], [(92, 'will', 'I'), (190, 'DIE'), (120, 'or', 'NOT?')],
        [(110, '#$@,', 'I'), (190, 'SEE', 'YOU,')], [(92, 'and', 'your'), (150, 'SMILING'), (170, 'GAWK,')],
        [(92, 'But', "can't"), (180, 'SEE', 'YOU')], [(92, 'for', 'what', 'I'), (140, 'REALLY'), (190, 'WANT,')],
        [(92, 'Just', 'a'), (230, 'HUG,')], [(92, 'and', 'a'), (170, 'HEADS', 'UP,')], [(92, 'Get', 'a'), (170, 'FRIEND')],
        [(92, 'to', 'just'), (190, 'CHECK', 'UP,')], [(92, 'Miss', 'my'), (230, 'TRIP')], [(120, 'and', 'my')]]
    for i, rows in enumerate(S): card(0, *[r(h, *ws) for h, *ws in rows])
    first = [c['rows'][0]['w'][0][1] for c in C]
    for c, f in zip(C, first[1:] + [None]): c['out'] = (at(f) - .10) if f is not None else DUR - .16
    assert n[0] == len(w), (n[0], len(w)); return C

def text_of():
    return [x[0] for c in cards([('', 0.)] * NW) for r in c['rows'] for x in r['w']]
NW = 82

D2 = math.radians
#            t in bars: yaw pitch dist  ty   roll  fl  tz (how far behind the runners it aims)
CAM = [(0.00, (22, 6, 5.2, 1.75, 0, 2.2, 0)), (.50, (4, 1, 4.4, 1.8, -4, 2.2, 0)), (.95, (-16, 12, 5.4, 1.75, 3, 2.2, 0)),
       (1.40, (-34, 32, 6.0, 1.6, 9, 2.2, 0)), (1.95, (12, 22, 5.2, 1.7, -5, 2.2, 0)), (2.35, (44, 2, 4.3, 1.75, 5, 2.1, 0)), (2.9, (12, 14, 5.6, 1.75, -4, 2.2, 0)),
       (3.40, (-24, -5, 6.0, 2.15, -7, 2.1, 0)), (3.9, (6, 0, 4.6, 1.95, 5, 2.1, 0)), (4.25, (18, 5, 3.7, 2.1, -5, 2.2, 0)), (4.6, (-14, 14, 5.6, 1.8, 5, 2.2, 0)), (4.95, (-40, 8, 5.4, 1.75, 2, 2.2, 0)),
       (5.35, (-66, 4, 5.6, 1.85, -3, 2.2, -.35)), (5.85, (-62, 3, 5.3, 1.8, 3, 2.2, -.2)), (6.35, (-8, 8, 5.0, 1.8, -6, 2.2, 0)), (6.9, (30, 20, 6.1, 1.7, 6, 2.2, 0)),
       (7.40, (46, 42, 6.2, 1.5, 14, 2.2, 0)), (7.95, (-10, 20, 5.0, 1.75, -5, 2.2, 0)), (8.3, (-20, 3, 3.9, 1.95, 3, 2.2, 0)), (8.75, (10, 10, 6.0, 2.0, -4, 2.2, 0)),
       (9.2, (20, 4, 4.8, 1.8, 3, 2.2, 0)), (9.6, (-12, 8, 5.3, 1.75, -4, 2.2, 0)), (10.0, (22, 6, 5.2, 1.75, 0, 2.2, 0))]

def camera(t):
    """One unbroken path (a smooth curve through the keys), a nudge in on every beat."""
    b = t / BAR; K = CAM; i = next((i for i in range(len(K) - 1) if b < K[i + 1][0]), len(K) - 2); n = len(K); per = [(K[-2][0] - 10, K[-2][1])] + K + [(K[1][0] + 10, K[1][1])]
    (x0, p0), (x1, p1), (x2, p2), (x3, p3) = [(x, np.array(p, float)) for x, p in per[i:i + 4]]; h = x2 - x1; u = (b - x1) / h; m1 = (p2 - p0) / (x2 - x0) * h; m2 = (p3 - p1) / (x3 - x1) * h
    v = (2 * u ** 3 - 3 * u * u + 1) * p1 + (u ** 3 - 2 * u * u + u) * m1 + (-2 * u ** 3 + 3 * u * u) * p2 + (u ** 3 - u * u) * m2; yaw, pit, dist, ty, roll, fl, tz = v
    return D2(yaw), D2(pit), dist * (1 - .022 * beat(t)), ty, D2(roll), fl, tz

def ball(t):
    b = t / BAR; hop = abs(math.sin(math.pi * t / BEAT / 2)) * .22; near = .55 * math.sin(b * math.pi * 2 / 2.5) ; z = -3.1 + near * .6; y = 1.62 + hop; x = .5 * math.sin(b * math.pi * 2 / 5)
    o = ss(15.0, 15.38, t) * (1 - ss(15.42, 15.85, t)); y += 2.0 * o; z += 1.9 * o                                   # heads up
    look = (.7 * math.sin(t * 1.0683), -.55 + .25 * math.sin(t * 2.1366)); g = bump(t, 6.05 * BAR, 7.0 * BAR); look = tuple(np.array(look) * (1 - g) + np.array((0, -.1)) * g)
    return dict(at=(x, y, z, 1.62), roll=(SPEED * t) / 1.62 - (56.46 / 1.62 - round(56.46 / 1.62 / 2 / math.pi) * 2 * math.pi) * t / DUR, face=ry(.18 * math.sin(t * 1.424)) @ rz(.10 * math.sin(math.pi * t / BEAT)) @ rx(.12), eyes=(*look, 1. - 1.7 * g, .9 * g))

def cast(t):
    ph = t / (2 * BEAT); b = t / BAR; D, Nk = {}, {}
    sw = ss(1.45, 2.0, b) - ss(7.25, 7.75, b); xs = .60 - .17 * bump(b, 8.05, 8.95, .18); cr = 4 * sw * (1 - sw); xd, xn = -xs + 2 * xs * sw, xs - 2 * xs * sw
    dirn = 1 if b < 5 else -1; D.update(run=(ph, xd, .1 + .45 * cr), yaw=.75 * cr * dirn + .1); Nk.update(run=(ph + .5, xn, -.05 - .5 * cr), yaw=-.75 * cr * dirn - .1)
    hr = [0, .9, 0, -.9]; bl = 1.2 * (max(0, math.cos(t * 2.8488 + 1)) ** 60); bn = 1.2 * (max(0, math.cos(t * 2.1366 + 2.4)) ** 60)
    D.update(eyes=(.6 * math.sin(t * 1.7805), .1, .12 + bl, 0), mouth=(.45 + .3 * beat(t), .7, .6, .1)); Nk.update(eyes=(-.7 * math.cos(t * 1.4245), .0, .16 + bn, 0), mouth=(.25 + .45 * beat(t + BEAT / 2), .5, .3, .4))
    def arms(a, w, L, Rr, pl=(-1, -.2, -.3), pr=(1, -.2, -.3)): a['arms'] = ((w, L, pl) if L is not None else None, (w, Rr, pr) if Rr is not None else None)
    wv = math.sin(t * 2 * math.pi / BEAT)
    c = bump(b, 1.72, 2.12)                                                                                          # crossed: the eyes, the heads, the paths
    if c > 0: D.update(eyes=(0, -.1, .1, 1.25 * c), tilt=.28 * c * math.sin(t * 9)); Nk.update(eyes=(0, .1, .1, 1.25 * c), tilt=-.28 * c * math.sin(t * 9 + 1))
    c = bump(b, 2.1, 2.98)                                                                                           # a hand up for the order
    if c > 0: arms(D, c, None, (.36, .62 + .06 * wv, .22)); D['mouth'] = (.9, .9, 1, 0)
    if c > 0: arms(Nk, c, (-.30, .20, .36), (.30, .20, .36)); Nk['mouth'] = (.5 + .4 * beat(t), .9, .5, 0)
    j = lambda a, z: max(0., math.sin(math.pi * clamp((b - a) / (z - a))))
    q = j(3.16, 3.62) ** .8                                                                                          # noon: both in the air
    if q > 0: D.update(jump=.75 * q, split=q); Nk.update(jump=.62 * q, split=q); arms(D, q, (-.52, .55, .1), (.52, .55, .1)); arms(Nk, q, (-.52, .5, .1), (.52, .5, .1)); D['mouth'] = Nk['mouth'] = (1, .9, 1, 0)
    c = bump(b, 4.1, 5.0)                                                                                            # the heat: arms over their heads, tongues out
    if c > 0:
        arms(D, c, (-.42 + .12 * wv, .72, .12), (.42 + .12 * wv, .72, .12)); arms(Nk, c, (-.42 - .12 * wv, .72, .12), (.42 - .12 * wv, .72, .12)); D.update(mouth=(1, -.4, 1.2, -.7), eyes=(0, .5, 0, 0)); Nk.update(mouth=(1, -.4, 1.2, -.7), eyes=(.2, .6, 0, 0))
    c = bump(b, 6.1, 6.95)                                                                                           # a look back at the smile
    if c > 0: D.update(look=1.0 * c * math.sin((b - 6.1) * 3.6), eyes=(1.1 * c, .3, .0, 0), mouth=(.7, -.5, 1.2, -.5)); Nk.update(look=-1.0 * c * math.sin((b - 6.1) * 3.6), eyes=(-1.1 * c, .3, .0, 0), mouth=(.8, -.5, 1.2, -.5))
    c = bump(b, 7.15, 7.98)                                                                                          # reaching for it
    if c > 0: arms(D, c, (-.2, .30 + .08 * wv, .56), (.2, .30 - .08 * wv, .56)); D.update(lean=.2 + .2 * c, eyes=(0, .7, 0, 0), mouth=(.7, .9, 1, .3)); arms(Nk, c, (-.2, .42 - .08 * wv, .5), None); Nk.update(eyes=(0, .7, .1, 0))
    c = bump(b, 8.04, 9.0)                                                                                           # the hug, on the run
    if c > 0:
        yn = 1.32; arms(D, c, None, (xn + .22, yn, .20, 1), pr=(.4, .5, -1)); arms(Nk, c, (xd - .22, yn - .06, .16, 1), None, pl=(-.4, .5, -1)); D.update(tilt=-.17 * c, eyes=(.5, .1, .62 * bump(b, 8.12, 8.5, .08), 0), mouth=(.5, 1.1, .8, 0), bank=-.10 * c); Nk.update(tilt=.17 * c, eyes=(-.5, .1, .62 * bump(b, 8.12, 8.5, .08), 0), mouth=(.45, 1.1, .8, 0), bank=.10 * c)
    c = bump(b, 8.55, 8.93, .1)                                                                                      # heads up
    if c > 0: D.update(nod=.06 + .35 * c, lean=.2 + .35 * c, eyes=(0, 1.1, 0, 0), mouth=(.9, -.5, 1.2, -.6)); Nk.update(nod=.06 + .35 * c, lean=.2 + .35 * c, eyes=(0, 1.1, 0, 0), mouth=(.9, -.5, 1.2, -.6))
    c = bump(b, 9.15, 9.72, .1)                                                                                      # checking up on him
    if c > 0: Nk.update(look=-.7 * c, eyes=(-.8, 0, .05, 0), mouth=(.5, .9, .8, 0)); arms(Nk, c, None, (.40, .52, .22)); D.update(look=.45 * c, eyes=(.7, 0, .05, 0), mouth=(.6, 1., .9, 0))
    f = clamp((t - 17.10) / (DUR - 17.10))                                                                           # the trip
    if f > 0: D.update(flip=ss(0, 1, f) * .55 + f * .45, jump=.95 * math.sin(math.pi * f), tuck=math.sin(math.pi * f) ** .7, eyes=(0, .9, 0, .9 * math.sin(math.pi * f)), mouth=(1, -.3, 1.2, 0)); Nk.update(look=-.8 * math.sin(math.pi * f), eyes=(-1, .4, 0, 0), mouth=(1, -.4, 1.3, -.6))
    return [D, Nk]
