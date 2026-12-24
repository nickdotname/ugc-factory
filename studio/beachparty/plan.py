"""The film: shots on the beat, where the small one is at every moment, what the big one does, and the camera. b = beats from the start, 64 in the loop."""
import numpy as np
from beast import smooth, hop, dip, dance, snap
N = 64
SHOTS = [('open', 0, 8), ('backs', 8, 12), ('ball', 12, 16), ('surf', 16, 20), ('face', 20, 24), ('decks', 24, 28), ('rock', 28, 32), ('rise', 32, 38), ('crown', 38, 44), ('floor', 44, 48), ('sea', 48, 52), ('trio', 52, 56), ('best', 56, 64)]
HOME = np.array([2.0, -27.2]); GIANT = np.array([0.0, 27.0]); GS = 26.0; SEAT = .972; TOP = np.array([0, 24.2, 21.8])      # the big one's place and size
SHELLS = [(33, -9, 52, 27, 0, 1.), (46, 14, 60, 30, 1, 1.), (48, -11, 58, 26, 2, 1.1), (49, 10, 62, 33, 3, 1.), (50, -20, 66, 30, 0, 1.), (51, 2, 70, 38, 1, 1.2), (52, -13, 60, 29, 3, 1.), (53, 13, 60, 27, 2, 1.), (54, -3, 70, 38, 0, 1.2), (55, 18, 62, 33, 1, 1.),
          (55, -8, -50, 22, 3, 1.), (56, 9, -48, 24, 0, 1.1), (57, -3, -56, 29, 1, 1.2), (58, -13, -46, 21, 2, 1.), (58.5, 13, -52, 27, 3, 1.), (59.5, 2, -46, 23, 0, 1.2), (60, -9, -54, 29, 1, 1.1), (61, 10, -46, 22, 2, 1.1), (62, -2, -52, 25, 3, 1.35), (63, -12, -48, 21, 0, 1.0), (63, 13, -50, 24, 1, 1.0)]      # beat, x, y, z, colour, size


def shore(x, y):
    """Metres inland of the water's edge: a broad cape with the stage at its tip."""
    ax = np.abs(x); e = 4.2 - .5 * (ax / 6.2) ** 2.6 + .8 * np.sin(x * .55 + 1.1) + .35 * np.sin(x * 1.3); sl = .21 * (ax / 6.2) ** 1.6; return (e - y) / np.sqrt(1 + sl ** 2)


def land(x, y):
    s = shore(x, y); z = np.where(s > 0, .85 * (1 - np.exp(-np.maximum(s, 0) / 8)), -1.4 * (1 - np.exp(np.minimum(s, 0) / 7))); d = smooth(-y, 31, 46); return z + d * (2.2 + 1.1 * np.sin(x * .21 + 1) + .7 * np.sin(x * .5 + y * .33)) + (s > 1) * .035 * np.sin(x * 2.1 + np.sin(y * 1.7)) * np.sin(y * 1.9)


def alt(x, y): return float(land(np.array(float(x)), np.array(float(y))))


def shot(b):
    b = b % N
    for k, (n, a, e) in enumerate(SHOTS):
        if a <= b < e: return n, b - a, (b - a) / (e - a), k


def lerp(a, b, t): return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def keys(b, K):
    """Through the keyed values in a smooth curve (Catmull-Rom with the keys' own times)."""
    t = np.array([k[0] for k in K], float); V = np.array([np.concatenate([np.atleast_1d(np.asarray(x, float)) for x in k[1:]]) for k in K]); m = np.gradient(V, t, axis=0) if len(K) > 2 else np.repeat((V[1:] - V[:-1]) / (t[1] - t[0]), 2, 0); b = np.clip(b, t[0], t[-1]); i = min(np.searchsorted(t, b, 'right') - 1, len(t) - 2); h = t[i + 1] - t[i]; u = (b - t[i]) / h
    return (2 * u ** 3 - 3 * u ** 2 + 1) * V[i] + (u ** 3 - 2 * u ** 2 + u) * h * m[i] + (-2 * u ** 3 + 3 * u ** 2) * V[i + 1] + (u ** 3 - u ** 2) * h * m[i + 1]


# ------------------------------------------------------------------ the big one
def giant(b):
    """Height of its feet, its pose, how wet and how awake."""
    b = b % N; t = np.clip((b - 31.8) / 2.7, 0, 1); up = 7.0 * smooth(b, 29.3, 30.6) + (14.25 + 1.1 * np.exp(-1.1 * max(0, b - 34.5)) * np.sin(2.2 * max(0, b - 34.5))) * (1 - (1 - t) ** 2.3)
    z = -28.6 + 1.35 + up; aw = smooth(b, 31.95, 34.6); e = smooth(b, 36, 40) * (1 - .55 * smooth(b, 55, 56)); s = np.cos(np.pi * b / 2); s1 = np.cos(np.pi * b); d = dip(b)
    q = dict(fold=1 - smooth(b, 33.4, 36.2), lid=.98 - .80 * smooth(b, 30.9, 31.5) - .10 * aw + (.75 * np.exp(-((b % 8 - 6.5) / .16) ** 2) if b > 36 else 0), open=.10 + .75 * aw * (.6 + .4 * hop(b)), smile=.05 * aw, gaze=(0, .05 + .45 * smooth(b, 37, 39) * (1 - smooth(b, 43, 44))), side=.10 * s * e, squash=.035 * d * e, sway=0, lean=.06 + .10 * np.sin(np.pi * b - .8) * e)
    r = 1.45 * smooth(b, 33.2, 35.6); k = .22 * s * e; pump = .16 * snap(b) * e; q.update(armL=(.25 + r + k + pump, .12, .22 - .1 * s1 * e), armR=(.25 + r - k + pump, .12, .22 + .1 * s1 * e)); return z, q, aw


# ------------------------------------------------------------------ the small one: place, heading (0 looks to the stage), pose, on whom
def hand_height(b): return 2.16 + .10 * hop(b)


def small(b):
    b = b % N; home = np.array([*HOME, 0.0]); h = hop(b); p = dance('jump', b, 1.0); p.update(gaze=(0, .5))
    if b < 12:      # behind everybody: hopping, higher and higher, sees backs
        e = .8 + .5 * smooth(b, 4, 11); p = dance('jump', b, 1.0); p['armL'] = p['armR'] = (1.75, .2, .1); p.update(z=0, open=.25 + .2 * h, smile=.02 if b < 8 else -.045, gaze=(.35 * np.sin(b * np.pi / 4), .55), lean=.1 + .5 * np.cos(2 * np.pi * b - .6) * .5); return home + [0, 0, .34 * h * e], (np.pi if b < 0 else 0.0) , p, 'ground'
    if b < 16:      # onto the ball at 13, it gives at 14, and off
        x = home + np.array([0, 0, 0]); ball = np.array([HOME[0] + 0.0, HOME[1] + 1.15, 0]); top = 1.12
        if b < 13: t = b - 12; q = lerp(x, ball + [0, 0, top], t); q[2] += .75 * hop(t)
        elif b < 14: t = b - 13; q = ball + [0, 0, top - .42 * np.sin(np.pi * t) + .30 * max(0, hop(t)) * 0]
        elif b < 14.5: t = (b - 14) * 2; q = ball + [0, 0, top - .62 * np.sin(np.pi * t * .5) ** 1.0]
        else: t = (b - 14.5) / 1.5; q = lerp(ball + [0, 0, top - .62], [HOME[0] - .1, HOME[1] + 3.4, hand_height(16)], t); q[2] += 3.1 * hop(t * .999)
        air = b > 14.5; p.update(armL=(1.7, .1, .1) if air or b < 13 else (1.0, .1, .1), armR=(1.7, .1, .1) if air or b < 13 else (1.0, .1, .1), squash=.22 * np.sin(np.pi * np.clip((b - 14) / .5, 0, 1)) if not air else -.08, open=.9 if air else .4, z=0, fwd=.0, gaze=(0, .3), smile=.05); return q, 0.0, p, 'air'
    if b < 24:      # handed forward, a little throw on every beat
        u = (b - 16) / 8; y = HOME[1] + 3.4 + (21.5) * u; x = HOME[0] - .1 - 1.5 * u + .5 * np.sin(b * np.pi / 4); f = b < 20; p = dance('clap', b, 1.0); p.update(armL=(1.55 + .2 * h, .1, .1), armR=(1.55 + .2 * h, .1, .1), z=0, open=.6 + .4 * h, smile=.06, side=.25 * np.sin(np.pi * b / 2), footL=(0, .10 * np.sin(np.pi * b), .06 * h), footR=(0, -.10 * np.sin(np.pi * b), .06 * h), lid=.05, gaze=(0, .15)); return np.array([x, y, alt(x, y) + hand_height(b) + .05 + .32 * h]), .22 * np.sin(b * np.pi / 2), p, 'hands'
    if b < 28:      # thrown too far: over the decks and out to sea
        t = np.clip((b - 24.6) / 3.4, 0, 1); q = lerp([.3, -3.0, 2.9], [0.0, 24.2, .7], t); q[2] += 5.2 * hop(t * .999); p.update(z=0, armL=(1.3, .1 + .4 * np.sin(b * 9), .0), armR=(1.3, .1 - .4 * np.sin(b * 9), .0), open=.95, smile=-.01, lid=0, side=.3 * np.sin(b * 4), gaze=(0, -.2)); return q, 0.6 * (b - 24), p, 'air'
    if b < 32:      # alone on a rock behind the stage
        w = b > 31.0; sad = smooth(b, 28.9, 29.4) * (1 - smooth(b, 30.1, 30.4)); drop = np.clip((b - 28) / .35, 0, 1); p = dict(armL=(.30 + (1 - sad) * .5, .15, .2), armR=(.30 + (1 - sad) * .5, .15, .2), fwd=.30 * sad - .05, lean=.15 + .75 * sad, open=.12 + (.8 if w else .25 * (1 - sad)), smile=-.045 * sad, lid=.38 * sad, gaze=(0, -.35) if sad > .4 or w else (0, .1), squash=.10 * sad + .2 * np.sin(np.pi * drop), side=.06 * np.sin(b * 18) * (30 < b < 31.4)); return np.array([0, 0, 2.2 * (1 - drop) ** 1.5]), np.pi, p, 'head'
    aw = smooth(b, 32, 32.6) * (1 - smooth(b, 39.6, 40)); p = dance('jump' if b < 56 else 'sway', b, .9); J = smooth(b, 39.6, 40.2)
    if J < 1: p = dict(armL=(1.25 if b < 36 else .75, .1, .15), armR=(1.25 if b < 36 else .75, .1, .15), open=.95 if b < 36 else .55, smile=.0, lid=0., gaze=(0, .0), fwd=.0, lean=.1 + .4 * (b < 36), squash=.10 * (b < 35))
    else: p.update(lid=.0 if b < 41 else .10, open=.8, smile=.06)
    return np.array([0, 0, 0.]), np.pi, p, 'head'


# ------------------------------------------------------------------ the camera: eye, aim, width of view in degrees, what is sharp
def camera(b, T):
    """T: where the small one is (its feet, in the world)."""
    n, a, u, _ = shot(b); b = b % N; T = np.asarray(T, float); o = lambda *v: np.array(v, float); up = lambda v: np.asarray(v, float) + [0, 0, alt(v[0], v[1])]
    if n in ('best', 'open'):      # one flight across the cut of the loop: off the big one's head, through the arches, over the decks and the crowd, to the back
        c = b if b >= 56 else b + N; G = lerp(T, TOP, smooth(c, 57.5, 59.3)) if c < 59.3 else TOP; H = o(*HOME, 1.40)
        K = [(56, G + [.70, 2.1, 1.75], G + [-.25, -8, -3.4], 54), (57.6, G + [.45, 1.9, 1.95], G + [-.15, -8, -3.7], 54), (59.2, G + [.15, -.4, 2.3], (0, 0, 5.0), 60), (61, (0, 16.2, 14.2), (0, -8, 3.2), 64), (62.6, (.0, 10.0, 6.9), (0, -14, 2.2), 64), (64, (.0, 5.6, 4.35), (0, -18, 1.6), 64), (65.5, (.0, .3, 3.95), (.2, -22, 1.4), 64), (67.3, (.5, -9.5, 3.9), (1.2, -26, 1.2), 62), (69.3, (1.7, -20.8, 3.2), H + [0, 0, .1], 56), (70.7, (2.15, -24.4, 1.86), H + [0, 0, .10], 42), (72, (2.05, -24.75, 1.72), H + [0, 0, .12], 35)]
        v = keys(c, K); return v[:3], v[3:6], v[6], (T if c < 59 or c > 68.5 else v[3:6])
    if n == 'backs': return up((HOME[0] + .75 - .35 * u, HOME[1] - 2.5 + .35 * u, .34 + .05 * u)), up((HOME[0] - .1, HOME[1] + 3, 1.42)), 50, T + [0, 0, .5]
    if n == 'ball': e = lerp((HOME[0] - 4.3, HOME[1] - 2.4, .85), (HOME[0] - 3.3, HOME[1] - 3.3, 1.0), u); f = smooth(b, 14.5, 15.6); return up(e), lerp(up((HOME[0] + .1, HOME[1] + .8, .95)), T + [0, .6, .1], f), 50, T + [0, 0, .4]
    if n == 'surf': e = T * [.35, 1, 0] + lerp((2.0, -3.6, 3.95), (-.5, -2.7, 3.45), u); return up(e), lerp(T + [0, 3.0, .5], (0, 0, 3.0), .30), 58, T + [0, 0, .4]
    if n == 'face': e = T * [.5, 1, 0] + lerp((-1.6, 2.9, 2.5), (1.5, 2.5, 2.75), u); return up(e), up(T * [1, 1, 0] + [0, -.6, 2.42]), 56, T + [0, 0, .4]
    if n == 'decks': e = lerp((-1.5, -2.3, 3.1), (1.3, -2.0, 2.95), u); return e, lerp((0, 2, 3.15), (0, 2.6, 3.95), smooth(b, 25.0, 26.6)), 56, o(0, 1.9, 3.2)
    if n == 'rock': q = smooth(b, 29.2, 30.7); e = lerp(lerp((-1.7, 20.6, 1.75), (-1.0, 20.2, 1.6), u), (.8, 7.4, 3.6), q); return e, lerp(T + [0, 0, .42], (0, 22, 4.7), q), 46 + 16 * q, lerp(T + [0, 0, .3], (0, 20, 4), q)
    if n == 'rise': s = np.exp(-max(0, b - 32.2) * .9) * .07; e = up(lerp((3.0, -19.5, 2.1), (-1.0, -14.5, 2.5), smooth(u, 0, 1))); return e + s * np.array([np.sin(b * 41), 0, np.cos(b * 37)]), lerp((0, 12, 6.0), (0, 20, 10.2), smooth(b, 32.0, 34.4)), 54, o(0, 14, 9)
    if n == 'crown': q = smooth(b, 40.6, 43.8); an = lerp(lerp(-.75, .30, smooth(b, 38, 41.5)), .30, q); r = lerp(lerp(2.3, 3.2, min(1, a / 3)), 19.0, q); return T + [np.sin(an) * r, -np.cos(an) * r, lerp(.55 + .1 * a, -3.6, q)], T + [0, .3 + 1.5 * q, lerp(.85, -3.9, q)], 52 + 10 * q, T + [0, 0, .4]      # close, then back until you see what it stands on
    if n == 'floor': e = lerp((3.0, -5.2, 1.25), (-1.6, -4.2, 2.3), smooth(u, 0, 1)); return up(e), up((.2, -13, 1.55)), 56, o(.2, -8.4, 1.4)
    if n == 'sea': e = lerp((-27, -3.0, .85), (-23.0, 2.5, 2.2), u); return e, lerp((-3, 19, 8.6), (-1, 20, 9.8), u), 64, o(-14, 6, 1.5)
    if n == 'trio': e = lerp((1.5, -3.8, 3.3), (-1.3, -4.0, 3.1), u); return e, o(0, 12, 7.6), 58, o(0, 2, 3.2)
