"""The first errand of the Birdbrain pigeon: a balloon has his bagel. One take round New York (studio/nycmore_video.py, film `pigeon`).

Times are beats of Talk (122 bpm) from the pick-up bar before its drop; the drop is beat 4.
 0 ledge at home, the string has gone through the bagel's hole: snap, miss, snap, miss      4 THE DROP: off the ledge      8 and 11 through the Brooklyn Bridge's towers
14 a parked cab gives him a bounce      16 Washington Square Arch      20 the Flatiron, and his face      22-26 up and round the Empire State
28 at the Chrysler's crown he bites. The balloon.      29 down      32 off the blimp ("he thinks it's his mom")      36 the bagel rings a spike of Liberty's crown
38 tug, tug      40 home over the harbour      45 bagel down, proud      47 another balloon comes by with a string: the first picture again.
The real order and bearings of the places, the distances squeezed (a real round trip is some 25 km). He never flies at a building: every wall is passed at a distance."""
import math
import numpy as np

import bpy
from mathutils import Matrix, Quaternion, Vector
from . import bl, city as C, landmarks as LM, props as PR, sculpt
from .bird import Pigeon, flap

from .move import Curve, bump, ease, facing, key, key_shape, lerp, look, pulse

from .times import FPS, Pigeon as T_; SPB, BEATS, N = T_.SPB, T_.BEATS, T_.N
D = np.array([-.70711, .70711]); L = np.array([-.70711, -.70711]); P0 = np.array([-3.5, -60.0])            # the way the bridge runs, its left, its Brooklyn end
def T(x, y, z): return (*(P0 + D * x + L * y), z)
HOME = np.array([0.0, 0.0, 24.0]); OUT, SIDE = D, L                                      # the ledge looks out along D
def ledge(o, s, z=0.0): return (*(OUT * o + SIDE * s), 24.0 + z)                         # o out over the street, s towards the bridge
FIFTH = -430.0; ARCH = (FIFTH, 520.0); FLAT = (-415.0, 760.0); EMP = (-492.0, 930.0); CHR = (-330.0, 1060.0); LIB = (-640.0, -60.0); FACE = -52.0; BL0 = np.array([-196.0, 962.0, 62.0])
HEELS = Matrix.Translation((LIB[0], LIB[1], 0)) @ Matrix.Rotation(math.radians(FACE), 4, 'Z') @ Matrix.Translation((0, 0, 50)); RAY = sculpt.rays()[2]
def lib(x, y, z): return np.array(HEELS @ Vector((x, y, z)))
PERCH = lib(1.62, .02, 34.12); ONRAY = lib(*(sculpt.ray_foot(RAY[0]) + sculpt.ray_dir(RAY[0]) * 1.30)); RAYD = np.array(HEELS.to_3x3() @ Vector(sculpt.ray_dir(RAY[0])))
STAND = np.array(ledge(-.42, -.42)); DOWN = np.array(ledge(-.42, .62, .10)); BY = np.array([CHR[0] - .62 * 27, CHR[1] - .78 * 27, 157.0])

PATH = Curve([(0, STAND), (3.9, STAND), (4.35, ledge(1.0, -.1, .5)), (5, ledge(12, 2, -3)), (6, T(75, -34, 31)), (7, T(112, -13, 71)), (8, T(150, -9.1, 58)), (9, T(205, -9, 48)), (10, T(278, -9, 47)), (11, T(350, -9.1, 54)), (12, T(425, -14, 50)), (13, (-392, 372, 21)), (13.8, (-430, 437.6, 3.3)), (14.0, (-430.5, 440.6, 2.22)), (14.2, (-430.0, 443.2, 3.3)), (14.5, (-430.2, 450, 5.4)), (15, (-430.5, 484, 8.4)), (16, (FIFTH, 520, 5.6)), (17, (FIFTH, 580, 9)), (18, (FIFTH, 662, 17)), (19, (-429, 752, 23)), (20, (-421, 822, 27)), (21, (-417, 852, 42)), (22, (-428, 880, 74)), (23, (-431, 909, 122)), (24, (-427, 934, 162)), (25, (-412, 978, 184)), (25.8, (-385, 1020, 174)), (26.5, BY + [-10, 1, 6]), (27.2, BY + [-.4, .1, .1]), (28, BY), (29.0, BY + [.3, -.2, .4]), (30, BY + [28, -14, -20]), (31, (-262, 990, 104)), (31.7, BL0 + [-19, 8, 19]), (32.2, BL0 + [1.0, 0, 7.2]), (33, (-250, 800, 190)), (34, (-440, 400, 232)), (34.8, lib(12, 72, 66)), (35.5, lib(4.2, 11, 41)), (36.1, lib(2.0, 2.6, 36.6)), (36.8, PERCH), (39.0, PERCH), (40.0, PERCH + RAYD * 3.3 + [0, 0, .3]), (40.6, lib(2.6, 8.0, 39.5)), (41.2, (-552, -84, 62)), (42.1, (-300, -62, 17)), (42.7, (-100, -40, 20)), (43.1, ledge(8, 20, 5.0)), (43.5, ledge(2.6, 8.2, 2.9)), (43.85, ledge(.5, 3.0, 1.2)), (44.2, STAND), (48, STAND)])
PATH.slope(1, 0).slope(len(PATH.t) - 1, 0).slope(len(PATH.t) - 2, 0)
for _i, _t in enumerate(PATH.t):
    if _t in (36.8, 39.0, 27.2, 28, 44.2): PATH.slope(_i, 0)
    if _t == 32.2: PATH.slope(_i, np.array([8., -30, 6]))
    if _t == 29: PATH.slope(_i, np.array([1.5, -.8, .2]))
HD = {k: v for k, v in ()}


def vel(b, h=.06): return (PATH(b + h) - PATH(b - h)) / (2 * h)


def heading(b):
    """The way he is going, level; on his feet the way he stands."""
    s = SIDE if (b < 4.2 or b > 44.2) else None
    v = vel(b); v = v[:2]
    if b < 4.6 or b > 43.3: w = ease(b, 3.7, 4.5) if b < 10 else 1 - ease(b, 43.4, 44.2); a = .97 * SIDE - .24 * OUT; v = a * (1 - w) + w * v / (np.hypot(*v) + 1e-6)
    f = np.array(HEELS.to_3x3() @ Vector((-.42, .90, 0)))[:2]
    if 35.8 < b < 40.6: w = min(ease(b, 35.9, 36.8), 1 - ease(b, 39.9, 40.5)); v = f * w + (1 - w) * v / (np.hypot(*v) + 1e-6)
    if 27.0 < b < 30: w = min(ease(b, 27.0, 27.8), 1 - ease(b, 29.0, 29.7)); v = np.array([.78, -.62]) * w + (1 - w) * v / (np.hypot(*v) + 1e-6)
    return v / (np.hypot(*v) + 1e-9)


# how the camera sits: beat, how far behind him, to his right, over him (metres, in the frame of his heading then), what it looks at (0 him .. 1 the bagel), lens (degrees across)
CAM = [(4.0, None), (5.0, 3.5, .3, 2.0, .35, 56), (6, 4.0, .5, 1.4, .40, 60), (7, 4.4, 0, 1.3, .4, 62), (8, 4.2, 0, 1.0, .4, 64), (9.5, 3.6, 1.4, 1.0, .4, 62), (11, 4.2, 0, .9, .4, 64), (12, 4.6, -.8, 1.7, .4, 62), (13, 4.6, -1.6, 2.4, .3, 58), (14, 7.4, -3.2, 2.0, .10, 50), (15, 4.4, 0, .8, .3, 58), (16, 4.1, 0, .4, .4, 62), (17, 3.9, -.6, .7, .4, 60), (18, 2.4, -2.9, .6, .12, 58),
       (19, -1.4, -4.1, .1, .0, 62), (20, -3.7, -2.6, -.5, .0, 66), (20.8, -4.6, -.3, -1.0, .0, 66), (21.5, -3.0, 3.4, -1.6, .1, 64), (22.3, .4, 4.5, -1.8, .22, 62), (23.2, 1.2, 4.3, -1.2, .22, 62), (24, 1.6, 4.3, -.5, .20, 60), (25, 4.2, 1.6, .7, .3, 56), (26, 4.0, .2, .7, .4, 54)]
CROWNCAM = lib(5.1, 2.9, 36.0); HOMECAM = np.array(ledge(-3.05, .50, 1.02)); HOMEAT = np.array(ledge(0.3, .24, .98)); POPCAM = BY + np.array([-1.75, -3.75, .40])


def cam_off(b, back, right, up): h = heading(b); r = np.array([h[1], -h[0]]); return np.array([*(-h * back + r * right), up])
_o = [(0, HOMECAM - STAND), (3.2, HOMECAM - STAND), (4.0, np.array(ledge(-3.3, -.1, 1.45)) - STAND)] + [(k[0], cam_off(*k[:4])) for k in CAM[1:]] + [(27.2, POPCAM - BY), (28, POPCAM - BY), (28.9, POPCAM - BY + [.25, .2, .1]), (30, np.array([-3.4, 1.8, 3.0])), (31, np.array([-4.3, 2.6, 3.2])), (32, np.array([-6.0, 3.3, 2.7])), (32.6, np.array([-2.6, 6.6, 2.6])), (33.3, cam_off(33.3, 4.6, 0, 1.2)), (34, cam_off(34, 4.4, .5, 1.3)), (34.8, cam_off(34.8, 5, -.6, 1.3)), (35.5, lib(6.2, 15.5, 41.5) - PATH(35.5)), (36.1, CROWNCAM + np.array(HEELS.to_3x3() @ Vector((.1, .5, .15))) - PATH(36.1)), (36.8, CROWNCAM - PERCH), (39.0, CROWNCAM - PERCH + [-.2, -.2, 0]), (40.0, lib(5.4, 4.4, 37.4) - PATH(40)), (41.2, cam_off(41.2, -4.0, -1.0, .5)), (42.1, cam_off(42.1, -4.2, -.6, .6)), (42.6, cam_off(42.6, -5.6, -.3, .8)), (43.2, HOMECAM + [-.6, .3, .5] - PATH(43.2)), (43.8, HOMECAM - PATH(43.8)), (44.2, HOMECAM - STAND), (48, HOMECAM - STAND)]
OFF = Curve(_o)
for _i, _t in enumerate(OFF.t):
    if _t in (3.2, 44.2, 36.8, 27.2, 28): OFF.slope(_i, 0)
WAY = Curve([(0, 0), (4.0, 0)] + [(k[0], k[4]) for k in CAM[1:]] + [(27.2, .42), (27.9, .34), (28.25, .08), (28.8, .08), (29.4, .10), (30, .40), (31, .3), (31.6, .06), (32.9, .06), (33.6, .35), (35, .3), (36, .5), (36.8, .35), (39.5, .2), (40.2, 0), (48, 0)], True)
LENS = Curve([(0, 50), (3.6, 50)] + [(k[0], k[5]) for k in CAM[1:]] + [(27.2, 54), (28, 54), (29, 50), (30, 62), (31, 64), (32, 58), (33, 66), (35, 64), (35.5, 56), (36, 50), (39, 48), (40, 56), (41, 58), (42.8, 56), (44.0, 50), (48, 50)], True)


def goal(b):
    """The bagel: (place, how its hole lies, the balloon's knot or None)."""
    t = b * SPB; sway = np.array([math.sin(t * 2.3) * .16, math.cos(t * 1.9) * .16, math.sin(t * 2.9) * .10]); up = np.array([0, 0, 1.0])
    def tied(p, l=1.55, lean=(0, 0)): k = p + np.array([lean[0], lean[1], l]); return p, unit(k - p), k
    if b < 4.6:                                                  # lifted off the ledge, just out of reach, twice
        z = Curve([(0, .02), (.5, .16), (1.0, .55), (1.7, .80), (2.4, 1.22), (3.0, 1.75), (4, 2.6), (5, 3.6)], True)(b); o = Curve([(0, 0), (1, .05), (2, .25), (3, .75), (4, 2.1), (5, 5.0)], True)(b); a = DOWN + np.array([*(OUT * o + SIDE * (.10 * b)), z]); A = tied(a + sway * min(1, b / 3) * .6, 1.55, SIDE * .10 * math.sin(t * 2))
        if b < 4: return A
    if 4 <= b < 28.0:
        q = Curve([(4, 3.0), (5, 5.6), (6, 5.4), (8, 5.6), (12, 5.0), (14, 5.4), (16, 5.6), (18, 3.4), (19, 1.8), (20, .7), (21, .9), (22, 3.0), (24, 4.6), (26, 3.4), (27.2, 1.75), (28, .98)], True)(b); u = Curve([(4, 2.0), (5, 2.2), (6, 1.5), (8, 1.3), (12, 1.5), (13.5, 2.0), (14.3, 1.6), (16, 1.0), (18, 1.4), (20, 1.25), (21, 1.4), (22, 2.2), (24, 1.8), (26, 1.0), (27.2, -1.1), (28, -1.58)], True)(b)
        v = PATH(b + .12) - PATH(b - .02); v = v / (np.linalg.norm(v) + 1e-9); h = np.array([*heading(b), 0.0]); w = ease(b, 25.5, 27); v = v * (1 - w) + h * w; p = PATH(b) + v * q + up * u + sway * (1.6 if b < 26 else .7); ln = v[:2] * -.55 * (1 - w); B = tied(p, 1.55, ln)
        if b < 4.6: w = ease(b, 4, 4.6); return tuple(A[i] * (1 - w) + B[i] * w for i in range(3))
        return B
    if b < 32: s = (b - 28) / 4; a = goal(27.999)[0]; e = BL0 + [2.5, 0, 6.0]; x = lerp(a, e, s ** 1.15); x[2] = a[2] + (e[2] - a[2]) * s ** 1.9; return x, unit(np.array([math.sin(b * 5), math.cos(b * 4.1), .5])), None
    if b < 36:
        s = (b - 32) / 4; a = BL0 + [2.5, 0, 6.0]; p = PATH(b) + (PATH(b + .1) - PATH(b)) / (np.linalg.norm(PATH(b + .1) - PATH(b)) + 1e-9) * 4.6 + up * .9; w0, w1 = ease(b, 32, 33.0), ease(b, 34.9, 35.7); tip = ONRAY + RAYD * 2.4 * (1 - max(0, (b - 35.7) / .3) ** 1.5) if b > 35.7 else ONRAY + RAYD * 2.4; q = a * (1 - w0) + p * w0; q = q * (1 - w1) + tip * w1; ax = unit(np.array([math.sin(b * 6), math.cos(b * 5), .4])); return q, unit(ax * (1 - w1) + RAYD * w1), None
    return ONRAY, RAYD, None                                     # after that he has it (state.held)


def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-9)


SOFT = [(3.95, 4.75), (26.3, 27.6), (31.4, 32.75), (34.4, 37.0), (39.8, 41.1), (42.8, 44.45)]      # where he turns hard: his body takes about a third of a second to follow


def bird_state(b):
    """plan() below; inside SOFT his body, wings-open, legs and tail are eased, so nothing about him snaps from one picture to the next."""
    p, q, k = plan(b); w = max(ease(b, a, a + .22) * (1 - ease(b, c - .22, c)) for a, c in SOFT)
    if w <= 0: return p, q, k
    S = [(g, plan(min(max(b + d, 0), BEATS - 1e-6))) for d, g in zip(np.linspace(-.42, .42, 13), np.hanning(15)[1:-1])]; t = sum(g for g, _ in S); a = np.zeros(4)
    for g, (_, r, _) in S: v = np.array(r); a += g * v * (1 if v @ np.array(q) >= 0 else -1)
    r = Quaternion(a / np.linalg.norm(a)); r = r if r.dot(q) >= 0 else -r; k = dict(k)
    for f in ('open', 'tail', 'fly', 'legs', 'yaw', 'pitch', 'tailup'):
        x = lambda d: d['fly'] if f == 'legs' and d.get('legs') is None else d.get(f, 0.0)
        N = [(g, x(d)) for (g, (_, _, d)), e in zip(S, np.linspace(-.42, .42, 13)) if abs(e) < .22]; m = sum(g * v for g, v in N) / sum(g for g, _ in N); k[f] = float(lerp(x(k), m, w))
    return p, q.slerp(r, w), k


def plan(b):
    """Everything about him at a beat: place, rotation, and the pose for Pigeon.pose."""
    p = PATH(b).copy(); h = heading(b); k = dict(fly=1.0, open=1.0, tail=.35, beak=0.0, eyes=((26, 12), (-40, -8)), lid=.20); v = vel(b); sp = np.linalg.norm(v) / SPB; pit = math.atan2(v[2], np.hypot(v[0], v[1]) + 1e-6); a = (heading(b + .25) - heading(b - .25)); turn = float(np.cross(np.append(h, 0), np.append(a, 0))[2]); bank = np.clip(-turn * 1.5, -.95, .95); air = 1.0
    ph = b * 2 - .04; amp = 1.0
    for a0, a1, g in ((8.6, 10.2, .12), (24.6, 25.6, .3), (34.2, 35.2, .15), (41.4, 42.6, .5)): amp -= (1 - g) * min(ease(b, a0, a0 + .4), 1 - ease(b, a1 - .4, a1))
    w, l, o = flap(ph, amp); glide = 1 - amp; k.update(wing=w * (1 if glide < .01 else 1) + glide * .10, lag=l, open=o)
    if b < 4.35 or b >= 44.2:                                   # on his ledge
        g = b if b < 10 else b - 48; air = 0.0; k.update(fly=0.0, wing=0.0, lag=0.0, open=0.0, tail=0.0); fo = 1 - ease(b, 44.2, 44.5) if b > 10 else 0.0; snap = lambda c, w=.30: max(0, 1 - abs(g - c) / w)
        reach = [Curve([(-4, 0), (-1.4, 0), (-.9, -.05), (-.45, -.10), (0, .10), (.45, .30), (.75, .30), (1.3, .02), (2.2, -.02), (2.7, .12), (3.05, .20), (3.5, .0), (4.4, .1)], True)(g), Curve([(-4, 0), (-.9, .02), (-.45, .06), (0, -.22), (.45, -.30), (.75, .06), (1.3, .05), (2.2, -.10), (2.7, .13), (3.05, .20), (3.5, -.16), (4.4, .1)], True)(g)]
        k['neck'] = (reach[0], reach[1], 0); k['pitch'] = Curve([(-4, 0), (-3.4, -4), (-2.6, 6), (-.5, 0), (0, -18), (.45, -12), (.75, 34), (1.3, 22), (1.7, 8), (2.2, 34), (3.05, 52), (3.5, 30), (4.4, 8)], True)(g); k['yaw'] = Curve([(-4, 0), (-3.3, 0), (-2.9, 62), (-1.5, 62), (-1.0, 24), (0, 30), (.5, 22), (1.1, 20), (1.45, 60), (2.0, 60), (2.35, 5), (3.5, 0), (4.4, 0)], True)(g)
        k['beak'] = Curve([(-4, .55), (-3.25, .55), (-3.0, 0), (-.4, 0), (0, .85), (.42, 1.0), (.55, 0), (2.4, 0), (2.8, 1.0), (3.02, 1.0), (3.12, 0), (3.7, 0), (4.0, .5), (4.4, .3)], True)(g); k['lid'] = .10 + .55 * bump(g, -2.5, -1.3) + .9 * bump(g, 1.62, 1.88) + .2 * bump(g, 1.2, 2.2); e = ease(g, 1.05, 1.4) * (1 - ease(g, 2.05, 2.3)); k['eyes'] = ((lerp(20, 6, e), lerp(Curve([(-4, 0), (-.6, -30), (.5, -26), (1.0, 10), (4.4, 26)], True)(g), 0, e)), (lerp(-44, -34, e), lerp(4, 10, e))); k['tailup'] = .25 * snap(0, .6) + .35 * snap(3.0, .5)
        cr = ease(g, 3.35, 3.8) * (1 - ease(g, 3.95, 4.2)); hop = .34 * bump(g, 2.62, 3.36); p[2] += hop - 0 * cr; k['open'] = .75 * bump(g, 2.6, 3.4) + .9 * ease(g, 3.55, 4.05) + .6 * fo; k['wing'] = 1.0 * bump(g, 2.6, 3.0) + 1.05 * ease(g, 3.55, 4.05) + .7 * fo; k['feet'] = None if hop > .01 or cr < .01 else ((.06, .125, .018), (.06, -.125, .018)); k['puff'] = .05 + .10 * bump(g, -3.0, -1.6); air = 0.0; pit = 0.10 * cr; bank = 0.0; k['legs'] = 0.0
        if g > 3.98: x = ease(g, 3.98, 4.35); k.update(fly=x, open=1.0, wing=lerp(1.05, w, x), lag=l * x, legs=x, tail=.5 * x); k['neck'] = tuple(q * (1 - x) for q in k['neck']); pit = x * .2
    elif 43.1 < b < 44.2: x = ease(b, 43.2, 44.1); k.update(fly=1 - x, legs=1 - ease(b, 43.2, 43.8), tail=.9, tailup=-.5 * bump(b, 43.2, 44.4), open=1 - .4 * ease(b, 43.95, 44.2), wing=lerp(w, .7, x)); pit = lerp(pit, .75, bump(b, 43.1, 44.2)); bank *= 1 - x
    elif 35.6 < b < 40.5:                                        # on her crown
        g = b - 36; y = ease(b, 35.9, 36.7); z = ease(b, 39.0, 39.8); on = y * (1 - z); k.update(fly=1 - on, legs=1 - on, tail=.6 * (1 - on), open=max(1 - ease(b, 36.6, 36.95), ease(b, 38.6, 39.0)), wing=lerp(.8, w, max(1 - y, z)), lag=l * max(1 - y, z)); pit = lerp(pit * .4 + .5 * bump(b, 35.7, 36.8), 0, on); bank *= 1 - on
        tug = Curve([(37.1, 0), (37.55, 1), (37.95, 1), (38.08, .72), (38.42, 1), (38.55, .66), (38.95, 1), (39.3, .7), (40.2, .0)], True)(b) if 37.1 < b < 40.2 else 0.0; k['neck'] = (.24 * tug, .02 + .06 * tug - .06 * bump(b, 36.7, 37.2), .04 * tug); k['pitch'] = 6 * tug; k['beak'] = Curve([(35.6, 0), (36.1, .9), (36.6, .8), (37.0, 0), (37.3, 0), (37.5, 1), (37.62, .42), (40.4, .42)], True)(b); k['yaw'] = 4 * tug - 62 * bump(b, 36.72, 37.4); k['eyes'] = ((18, 6 + 18 * tug), (-38, -10)); k['lid'] = .12 + .7 * bump(b, 36.9, 37.2); k['ruffle'] = .5 * bump(b, 36.7, 37.3)
        if k['open'] < .02: k['wing'] = 0
    elif 26.4 < b < 29.9:                                        # at the Chrysler: hovering, and the wrong bite
        pit = lerp(pit, .62, ease(b, 26.6, 27.4) * (1 - ease(b, 29.0, 29.5))); q = ease(b, 26.8, 27.5) * (1 - ease(b, 28.9, 29.4)); k.update(tail=lerp(.35, .95, q), legs=lerp(1, .35, q)); r = Curve([(26.4, 0), (27.3, 0), (27.72, 1), (28.0, 1), (28.12, .85), (28.6, 0), (29.9, 0)], True)(b); k['neck'] = (.10 * r, .16 * r, 0); k['pitch'] = lerp(0, -22, q) + 34 * r; k['beak'] = Curve([(26.4, 0), (27.2, .2), (27.7, 1), (27.93, 1), (28.0, .1), (28.7, .1), (28.95, .9), (29.4, .7), (29.9, .2)], True)(b); k['eyes'] = ((lerp(20, 30, q), 10), (-36, 6)); c = ease(b, 28.08, 28.42) * (1 - ease(b, 28.68, 29.02)); k['yaw'] = -72 * c - 16 * q; k['lid'] = .12 + .85 * bump(b, 28.42, 28.64); k['big'] = 1 + .16 * bump(b, 27.98, 28.5); k['ruffle'] = .8 * bump(b, 27.98, 28.5); bank *= 1 - q; k['pitch'] = lerp(k['pitch'], -58, ease(b, 28.72, 28.95) * (1 - ease(b, 29.3, 29.7)))
        if b > 29.2: x = ease(b, 29.2, 29.8); k['open'] = lerp(k['open'], .34, x); k['wing'] = lerp(k['wing'], .1, x); k['lag'] *= 1 - x; k['tail'] = lerp(k['tail'], .1, x)
    elif 29.9 <= b < 32.6: x = 1 - ease(b, 31.5, 32.1); k.update(open=lerp(1.0, .34, x), wing=lerp(w, .1 + .04 * math.sin(b * 14), x), lag=l * (1 - x), tail=lerp(.9, .08, x), beak=.35 * x, legs=lerp(.25, 1, x)); pit = max(pit, -1.25); 
    if 13.5 < b < 14.5: x = bump(b, 13.55, 14.4); k['legs'] = 1 - .95 * x; k['open'] = lerp(k['open'], .85, x); k['wing'] = lerp(k['wing'], .75, x); pit = lerp(pit, .15, x); k['tail'] = .8 * x + .3; k['puff'] = -.10 * pulse(b - 13.95, .1, 6)
    if 18.2 < b < 21.6: q = ease(b, 18.4, 19) * (1 - ease(b, 21, 21.5)); k['eyes'] = ((lerp(26, 34, q), lerp(12, 22, q)), (-40, lerp(-8, -14, q))); k['beak'] = .55 * bump(b, 19.8, 20.7); k['lid'] = .2 + .3 * q
    if 40.5 <= b < 43.4: k['beak'] = .42; k['lid'] = .30 + .35 * bump(b, 41.2, 42.9); k['pitch'] = 6
    if 43.1 <= b < 44.75: k['beak'] = max(.42, k['beak'])
    pitch = np.clip(pit, -1.3, .75) * (1.0); d = np.array([h[0] * math.cos(pitch), h[1] * math.cos(pitch), math.sin(pitch)]); q = facing(d, bank)
    if air: bob = .10 * math.cos(2 * math.pi * (ph % 1)) * amp; p = p + np.array([0, 0, bob - .55])                # PATH is his middle in the air, his feet on a perch
    if not air and False: pass
    if 35.6 < b < 40.5: on = ease(b, 35.9, 36.75) * (1 - ease(b, 39.0, 39.8)); p = p + np.array([0, 0, (.55 - bob) * on])
    if 3.98 < b < 5: p = p + np.array([0, 0, -.55 * ease(b, 4, 4.9)]) * (0 if air else 1)
    if 4.35 <= b < 5: p = p + np.array([0, 0, .55 * (1 - ease(b, 4, 4.9))])
    if 43.1 < b < 44.2: p = p + np.array([0, 0, .55 * ease(b, 43.4, 44.2) - bob * ease(b, 43.6, 44.2)])
    return p, q, k


def level(b):
    """How much the camera leans into his turns: not where he stands, hovers or is at home."""
    k = ease(b, 4.2, 5.2) * (1 - ease(b, 42.4, 43.4))
    for a, c in ((26.8, 29.4), (35.0, 40.4)): k *= 1 - ease(b, a - .9, a) * (1 - ease(b, c, c + .9))
    return k


def cam_state(b):
    p = PATH(b); c = p + OFF(b); w = ease(b, 42.45, 43.2) if b > 40 else 0.0; c = c * (1 - w) + (HOMECAM + np.array([0, 0, .5]) * (1 - ease(b, 43.3, 44.2))) * w; g = goal(b)[0] if b < 36 else ONRAY; d = g - p; d = d * min(1, 5.5 / (np.linalg.norm(d) + 1e-6)); at = p + d * WAY(b) + np.array([0, 0, .15]); 
    if b < 5 or b > 43: w = 1 - ease(b, 3.7, 4.7) if b < 10 else ease(b, 43.45, 44.3); at = at * (1 - w) + HOMEAT * w
    if 34.75 < b < 40.6: w = min(ease(b, 34.75, 35.95), 1 - ease(b, 39.2, 40.2)); at = at * (1 - w) + (PERCH * .5 + ONRAY * .5 + np.array([0, 0, .35])) * w
    a = heading(b + .3) - heading(b - .3); h = heading(b); turn = float(h[0] * a[1] - h[1] * a[0]); roll = np.clip(turn * .30, -.20, .20) * level(b); sh = .05 * pulse(b - 28, .05, 5) + .10 * pulse(b - 14, .05, 6) + .12 * pulse(b - 32, .05, 6) + .05 * pulse(b - 36, .05, 6) + .06 * pulse(b - 4, .05, 5); s = b * 40; c = c + np.array([math.sin(s), math.cos(s * 1.3), math.sin(s * .8)]) * sh; return c, look(c, at, -roll), LENS(b)


# ---- the set ---------------------------------------------------------------------------------------------------------------
class Set:
    def __init__(self, spp=24, scale=100, near=True):
        self.s, self.S = bl.setup('sunset', spp, scale, exposure=.62); self.s.render.motion_blur_shutter = .38; K = self.K = LM.Kit(lit=.17, glow=1.7); self.water = PR.water(); self.build(K); self.bird = Pigeon(); self.bagel = PR.bagel(); self.bal = PR.Balloon(); self.rags = PR.Shreds(); self.blimp = PR.blimp(K); self.blimp.location = BL0; self.blimp.rotation_euler = (0, 0, math.radians(63)); self.cab = [o for o in bpy.data.objects if o.name.startswith('cab')]; c = bpy.data.cameras.new('cam'); c.clip_end = 12000; c.clip_start = .05; c.sensor_fit = 'HORIZONTAL'; self.cam = bl.link(bpy.data.objects.new('cam', c)); self.s.camera = self.cam

    def build(self, K):
        r = np.random.RandomState(11); PR.home(K, 0, 0, 24, 135); LM.bridge(K, P0, 135); LM.arch(K, *ARCH); LM.fountain(K, FIFTH, 482, self.water); LM.flatiron(K, *FLAT); LM.empire(K, *EMP); LM.chrysler(K, *CHR); LM.liberty(K, *LIB, FACE)
        bl.mesh('river', [(-9000, -9000, -3), (9000, -9000, -3), (9000, 9000, -3), (-9000, 9000, -3)], [(0, 1, 2, 3)], self.water)
        man = [(-545, 118), (-470, 96), (-400, 130), (-330, 190), (-290, 262), (-262, 420), (-262, 2600), (-604, 2600), (-604, 330), (-585, 200)]; bk = [(*(D * 62 + L * k), ) for k in (-900, 700)]; bk = [tuple(D * 58 + L * -1200), tuple(D * 58 + L * 300), tuple(D * -300 + L * 700), tuple(D * -2500 + L * 700), tuple(D * -2500 + L * -1200)]; road = C.road_mat(); G = Heap = bl.Heap(); 
        for o in (man, bk, [(-1700, -400), (-950, -200), (-900, 2600), (-1900, 2600)], [(-120, 500), (1500, 300), (1500, 2600), (-120, 2600)], [(-420, -190), (-330, -240), (-250, -190), (-280, -110), (-380, -100)]): G.prism(o, -5, 0, '#8a6a70')
        G.make('land', road)
        # the way everything flies, to keep the houses out of it
        bs = np.arange(4.2, 44, .1); way = np.array([PATH(b) for b in bs] + [PATH(b) + OFF(b) for b in bs])
        def clear(x, y, w, d, h):
            dx = np.maximum(np.abs(way[:, 0] - x) - w / 2, 0); dy = np.maximum(np.abs(way[:, 1] - y) - d / 2, 0); q = np.hypot(dx, dy); n = q < 9; return h if not n.any() else min(h, way[n, 2].min() - 9)
        H, X, G2, Tr, P = bl.Heap(), bl.Heap(), bl.Heap(), bl.Heap(), bl.Heap()
        def free(x, y, w, d):
            for x0, x1, y0, y1 in ((-486, -374, 425, 537), (-446, -372, 686, 884), (-528, -452, 908, 952), (-352, -308, 1040, 1080)):
                if x + w / 2 > x0 and x - w / 2 < x1 and y + d / 2 > y0 and y - d / 2 < y1: return False
            return True
        def inside(x, y): return -590 < x < -270 and (y > 330 or (y > 150 and -560 < x < -340 and y > 150 + max(0, (x + 400)) * 1.2))
        ax = [FIFTH + 62 * k for k in range(-3, 4)]; yy = 150.0; row = 0
        while yy < 1700:
            d = 17.0 if yy > 330 else 24
            for i in range(-4, 3):
                x0, x1 = FIFTH + 62 * i + (12 if i == 0 else 7), FIFTH + 62 * (i + 1) - (12 if i == -1 else 7); x = x0
                while x < x1 - 8:
                    w = min(r.uniform(13, 22), x1 - x); w = x1 - x if x1 - x - w < 9 else w
                    for s in (0, 1):
                        cx, cy = x + w / 2, yy + d / 2 + s * (d + .4)
                        if not inside(cx, cy) or not free(cx, cy, w, d): r.uniform(size=3); continue
                        mid = math.exp(-((cy - 1060) / 190) ** 2); dn = math.exp(-((cy - 215) / 75) ** 2); h = r.uniform(17, 40) + mid * r.uniform(5, 95) + dn * r.uniform(35, 105) + (r.uniform(0, 26) if cy > 640 else 0); kind = r.choice(3, p=[.22, .48, .30]) if h > 60 else r.choice(3, p=[.62, .34, .04]); near = abs(cx - FIFTH) < 48 and 530 < cy < 900 or math.hypot(cx + 390, cy - 380) < 70
                        if abs(cx - FIFTH) < 48 and 530 < cy < 900: h = min(h, 62)
                        h = clear(cx, cy, w, d, h)
                        q = np.array([cx, cy]) - P0; along, off = q @ D, q @ L
                        if abs(off) < 30 and along < 520: h = min(h, 26)
                        if h < 8: continue
                        C.house(H, X, r, cx, cy, w - .3, d, h, kind, 0, near)
                        if near and kind == 0 and abs(cx - FIFTH) < 30: n = 1 if cx < FIFTH else -1; C.escape(X, cx + n * w / 2, cy, n, h)
                    x += w
            yy += 2 * d + 9; row += 1
        H2, X2 = bl.Heap(), bl.Heap()
        for k in range(150):                                    # Brooklyn's roofs, below the ledge and behind
            a, b = r.uniform(-900, 330), r.uniform(-700, 34); q = D * b + L * a * .55
            if b > -30 and abs(a * .55) < 26 or abs(a * .55 - 45) < 24: continue
            C.house(H, X, r, q[0], q[1], r.uniform(16, 26), r.uniform(16, 26), r.uniform(9, 17) if b > -60 else r.uniform(12, 34), 0, math.radians(135), False)
        for k in range(240):                                    # New Jersey, far and flat in the haze
            C.house(H, X, r, r.uniform(-1300, -960), r.uniform(-150, 1700), r.uniform(18, 40), r.uniform(18, 40), r.uniform(8, 30) + 90 * r.uniform() ** 6, r.choice([0, 1, 2]))
        # Fifth Avenue, the square, the plaza
        for y in np.arange(541, 1700, 9.0):
            for q in (-3.4, 3.4): P.box((FIFTH + q, y, 0), (.16, 3.2, .015), '#f4e6da')
        for y in (438, 542, 600, 652, 700, 846, 900):
            for q in np.arange(-7.5, 7.6, 1.25): P.box((FIFTH + q, y, 0), (.6, 3.4, .02), '#fff1e4')
        for s in (-1, 1): P.box((FIFTH + s * 10.2, 1115, 0), (3.6, 1150, .16), '#c9a6a6')
        P.box((FIFTH, 487, 0), (96, 84, .10), '#c7a09a'); P.box((-398, 806, 0), (40, 82, .12), '#7d7450'); [P.box((-398, 806, .1), a, '#d8b5a8') for a in ((3, 82, .05), (40, 3, .05))]
        cc = ['#ffb91f', '#ffb91f', '#e6d9e0', '#3a2f52', '#8a3a4c', '#5a6a9a', '#ffb91f', '#c9b3cf']
        for y in np.arange(552, 1500, 6.6):
            for s in (-1, 1):
                if r.uniform() < .8 and not any(abs(y - q) < 8 for q in (542, 600, 652, 700, 846, 900)): C.car(X, G2, FIFTH + s * 7.2, y + r.uniform(-.5, .5), 90, cc[r.randint(8)])
            if y % 3 < 1.1: C.car(X, G2, FIFTH + (1.7 if r.uniform() < .5 else -1.7), y, 90, cc[r.randint(8)])
        for x in (-470, -461, -452, -409, -401, -392): C.car(X, G2, x, 434.4, 0, cc[r.randint(8)])
        for k in range(34):
            x, y = r.uniform(-482, -378), r.uniform(448, 532)
            if abs(x - FIFTH) > 17 and math.hypot(x - FIFTH, y - 482) > 21: C.tree(Tr, x, y, r.uniform(9, 14), r)
        for k in range(16): x, y = r.uniform(-413, -381), r.uniform(772, 842); C.tree(Tr, x, y, r.uniform(8, 12), r) if abs(x + 398) > 3 else None
        for y in np.arange(556, 1100, 26):
            for s in (-1, 1): X.tube([(FIFTH + s * 9, y, 0), (FIFTH + s * 9, y, 7.4), (FIFTH + s * 8.4, y, 8.1), (FIFTH + s * 6.8, y, 8.2)], .09, '#3a2f4a', 6); G2.box((FIFTH + s * 6.7, y, 8.0), (.8, .3, .12), '#ffd9a0')
        for k in range(46): x, y = FIFTH + r.uniform(-15, 15), r.uniform(450, 512); X.lathe((x, y, .1), [(.18, 0), (.24, .5), (.27, 1.2), (.12, 1.42)], ['#8a3a4c', '#565080', '#e6bda6', '#2b8f86', '#c9705a'][r.randint(5)], 7); X.lathe((x, y, 1.5), [(.02, 0), (.12, .08), (.12, .2), (.02, .28)], ['#8a5a44', '#d9a27c', '#5b3a30', '#efc3a0'][r.randint(4)], 7)
        PR.cart(K, FIFTH + 13, 453, 20); PR.cab(K, LM.at(FIFTH, 440.6, 0, 0)); H.make('houses', K.wall); X.make('bits', K.paint); G2.make('lamps', K.glow); Tr.make('trees', bl.plain('leaves', '#ffffff', .8, vert=True, noise=.5, scale=.8), True); P.make('street', K.paint)
        for k in range(330):                                    # Queens, across the river
            x, y = r.uniform(-95, 900), r.uniform(560, 2100); C.house(H2, X2, r, x, y, r.uniform(16, 34), r.uniform(16, 34), r.uniform(8, 24) + 80 * r.uniform() ** 9, r.choice([0, 0, 1]))
        H2.make('queens', K.wall); X2.make('queens-roofs', K.paint); f = bpy.data.lights.new('fill', 'SUN'); f.color = bl.lin('#ffc9c4'); f.energy = .85; f.angle = math.radians(50); fo = bl.link(bpy.data.objects.new('fill', f)); fo.rotation_euler = Vector((.45, -.75, .55)).to_track_quat('Z', 'Y').to_euler()

    # ---- one picture ---------------------------------------------------------------------------------------------------------
    def frame(self, i):
        f = i; s = self.s; s.frame_set(f); B = lambda f: (f / FPS) / SPB; b, b0, b1 = B(f), max(0, B(f - .5)), min(BEATS - 1e-6, B(f + .5)); cut = lambda x: b0 < x <= b1 and False
        P_, Q_, k = bird_state(b0); p1, q1, k1 = bird_state(b1); bi = self.bird; bi.pose(blur={x: k1[x] for x in k1}, **k); key(bi.root, f, (P_, Q_), (p1, q1))
        for o in (bi.o, bi.leg_o, bi.claw_o): key_shape(o, f)
        def bag(b, st):
            held = 37.6 <= b < 45.02; g = goal(b % 48) if not held else None
            if held:
                p, q, kk = st; A = bi.axis(kk['fly'], kk.get('neck', (0, 0, 0)), kk.get('yaw', 0), kk.get('pitch', 0), kk.get('puff', 0)); M = Matrix.Translation(Vector(p)) @ Quaternion(q).to_matrix().to_4x4() @ Matrix.Translation(Vector(A['hc'])) @ Matrix(A['H'].tolist()).to_4x4(); at = M @ Vector((.255 + .26, 0, -.05)); n = M.to_3x3() @ Vector((0, .12, 1)); free = ease(b, 39.9, 40.06); w = 1 - free; pp = np.array(at); s_ = max(0, float((pp - ONRAY) @ RAYD)); on = ONRAY + RAYD * min(s_, 2.95); pp = pp * (1 - w) + on * w; ax = unit(np.array(n) * (1 - w) + RAYD * w); x = ease(b, 44.45, 45.02); return pp * (1 - x) + (DOWN + [0, 0, .02]) * x, unit(ax * (1 - x) + np.array([0, 0, 1.0]) * x), None
            if b >= 45.02: a = DOWN + np.array([0, 0, .02]); return a, np.array([0, 0, 1.0]), None
            return g
        g0, g1 = bag(b0, (P_, Q_, k)), bag(b1, (p1, q1, k1)); rot = lambda ax: Vector((0, 0, 1)).rotation_difference(Vector(ax)); key(self.bagel, f, (g0[0], rot(g0[1])), (g1[0], rot(g1[1])))
        def knot(b):                                              # the balloon: with the bagel, or the next one coming in
            if b < 28: return goal(b)[2]
            if b > 44.2: x = b - 48; q = Curve([(-3.8, 3.4), (-2.6, 1.5), (-1.5, .35), (-.7, .04), (0, 0)], True)(x); e = goal(0)[2]; return e + np.array([*(-SIDE * q * .9 + OUT * q * .35), 1.25 * bump(x, -3.4, -.4) * .6 + q * .5])
            return None
        k0, kk1 = knot(b0), knot(b1); on = k0 is not None and kk1 is not None and not (b0 < 28 <= b1); self.bal.show(on)
        if on:
            m = lambda k, b: (np.array(k) - np.array(Quaternion(tilt(b)) @ self.bal.foot), tilt(b)); tilt = lambda b: Quaternion((1, 0, 0), .10 * math.sin(b * 1.1)) @ Quaternion((0, 1, 0), .10 * math.cos(b * .9)); a, c = m(k0, b0), m(kk1, b1); sq = 1 - .10 * bump(b, 27.72, 28.0); key(self.bal.root, f, (*a, (1, 1, sq)), (*c, (1, 1, sq))); km = (np.array(k0) + np.array(kk1)) / 2
            if b < 28: self.bal.ribbon(km, (g0[0] + g1[0]) / 2, wob=.05 * min(1, b), t=b * SPB, tail=.55 if b > .5 else .34)
            else: x = b - 48; e = ease(x, -1.5, -.75); end = km + np.array([0, 0, -1.55]) ; end = end * (1 - e) + np.array(g1[0]) * e; self.bal.ribbon(km, end, wob=.16 * (1 - e) + .01, t=b * SPB, tail=.34)
        self.rags.put(goal(27.999)[2] + np.array([0, 0, .85]), (b - 28) * SPB); self.blimp.rotation_euler = (0, 0, math.radians(63)); [setattr(o, 'location', (0, 0, -.13 * pulse(b - 14, .12, 5))) for o in self.cab]; self.blimp.location = Vector(BL0) + Vector((0, 0, -1.6 * pulse(b - 32, .25, 2.2)))
        c0, r0, l0 = cam_state(b0); c1, r1, l1 = cam_state(b1); key(self.cam, f, (c0, r0), (c1, r1)); c = self.cam.data; c.angle = math.radians((l0 + l1) / 2); c.dof.use_dof = True; c.dof.focus_distance = max(.8, (Vector(c0) - Vector(P_) - Vector((0, 0, .7))).length); c.dof.aperture_fstop = 5.6 if (b < 4 or b > 44) else 11; s.frame_set(f)
