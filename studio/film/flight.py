"""One unbroken flight along a line that was never finished: the subway to Staten Island (@nyc.daily.aesthetic; Dylan, 2026-12-26: "Staten Island").

No Blender in here: city.py draws the city from it, finish.py draws the map from the very same camera, so the one melts into the other.
Lengths in units of ten metres, x east, y north, from the middle of citydata/harbor. The camera is always: where it looks on the line (s along
it, o to its side, z up), how far away it is, which way it faces (az, 0 = north, clockwise), how steeply down (el), how wide (fov)."""
import gzip, json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 24; SONG0 = 26.116
LINE = ((40.6345, -74.0216), (40.6395, -74.0300), (40.6462, -74.0420), (40.6470, -74.0580), (40.6441, -74.0722)); Z = 2.6; SHORE, FAR = 150, 469      # on the water from here to there: 3.2 km, the 10,400 feet of the plan
smooth = lambda u: (lambda v: v * v * (3 - 2 * v))(min(1.0, max(0.0, u)))


class Real:
    """The region's data and where its latitudes and longitudes lie."""
    def __init__(s, n='harbor'):
        with gzip.open(os.path.join(HERE, 'citydata', n + '.json.gz'), 'rt') as f: s.d = json.load(f)
        s.la, s.lo = s.d['origin']; s.kx = 111320 * math.cos(math.radians(s.la))
    def at(s, la, lo): return ((lo - s.lo) * s.kx / 10, (la - s.la) * 11113.2)


class Path:
    """The line, corners rounded; the same rounding as city.Way."""
    def __init__(s, P, R=60.0):
        P = [np.array(p, float) for p in P]; o = [P[0]]; n = np.linalg.norm
        for a, b, c in zip(P, P[1:], P[2:]): r = min(R, n(a - b) * .48, n(c - b) * .48); u, v = b + (a - b) / n(a - b) * r, b + (c - b) / n(c - b) * r; o += [u * (1 - k) ** 2 + b * 2 * k * (1 - k) + v * k * k for k in np.linspace(0, 1, 25)]
        s.o = np.array(o + [P[-1]]); s.d = np.r_[0, np.cumsum(n(np.diff(s.o, axis=0), axis=1))]; s.len = s.d[-1]
    def at(s, q): return np.array([np.interp(q, s.d, s.o[:, 0]), np.interp(q, s.d, s.o[:, 1])])
    def head(s, q): v = s.at(min(s.len, q + .3)) - s.at(max(0, q - .3)); return v / np.linalg.norm(v)


def times():
    """When each line is said, from what was recorded; the picture hangs on these."""
    d = json.load(open(os.path.join(HERE, 'voicestaten', 'read.json'))); w = [x['heard'][-1][2] for x in d]; t, st = .10, []
    for a, g in zip(w, (.60, .50, 1.20, .80, .95, .65, .50)): st.append(t); t += a + g             # the longest breath is the climb to the map: the song sings there
    return st, t, w


HERO = (282.6, .30, 3.39, 4.6, 32.3, 7, 45)          # the first picture and the last
ST, END, SEC = times(); DUR = round(END * FPS) / FPS


STUB = (110.0, 114.6); BOATS = (((243, 62, 0), 262), ((432, -16, 0), 60), ((150, 95, 0), 250))
a_, b_, c_, d_, e_, f_, g_ = ST
UP, DOWN = d_ + .10, f_ - .25                                                                        # leaves the island for the map; leaves the map for the park


def built(t, s):
    """How far the stretch at s has come up out of the water, 0 to 1: always a little ahead of whoever flies along it."""
    if t < b_ - .12: return 1
    t0 = c_ - .60 if t < f_ else g_ + 1.02
    return min(1, max(0, (min(camera(t)[0] + 95, 52 + 330 * (t - t0)) - s) / 45)) if t > t0 else 0


def keys():
    """(second, s, o, z, distance, az, el, fov)"""
    a, b, c, d, e, f, g = ST; h = DUR
    return [(0, *HERO), (b - .55, HERO[0] + 2, HERO[1], HERO[2], 4.9, 30, 7.5, 45),
            (b + .35, 33, 0, 3.3, 7.6, 313, 17, 52), (c - .55, 38, 0, 3.4, 7.0, 310, 14, 52),
            (c + SEC[2] - .35, 452, 0, 2.4, 13, 268, 13, 56), (UP, 462, 0, 2.0, 26, 285, 22, 50),
            (UP + 1.5, 290, -30, 0, 2300, 352, 54.5, 29.5), (DOWN - .25, 262, -30, 0, 2050, 366, 54.5, 29.5),
            (f + .75, 112.3, 0, .9, 13.5, 338, 33, 46), (g + 1.22, 112.3, 0, 1.0, 9.5, 322, 26, 46),
            (h - .40, HERO[0] - .5, *HERO[1:4], HERO[4] + 360.5, *HERO[5:]), (h, *HERO[:4], HERO[4] + 360, *HERO[5:])]


def camera(t, K=None):
    """Smooth through every key: slow where two keys sit close, fast between."""
    K = np.array(K or keys(), float); T = K[:, 0]; V = K[:, 1:].copy(); V[:, 3] = np.log(V[:, 3]); m = np.zeros_like(V); d = np.diff(V, axis=0) / np.diff(T)[:, None]
    for i in range(1, len(T) - 1):                                                                # (Fritsch-Carlson: no overshoot)
        h0, h1 = T[i] - T[i - 1], T[i + 1] - T[i]; w1, w2 = 2 * h1 + h0, h1 + 2 * h0; ok = d[i - 1] * d[i] > 0; m[i] = np.where(ok, (w1 + w2) / (w1 / np.where(ok, d[i - 1], 1) + w2 / np.where(ok, d[i], 1)), 0)
    m[0] = m[-1] = d[0] * .8; t = min(max(t, 0), T[-1]); i = min(len(T) - 2, max(0, int(np.searchsorted(T, t, 'right')) - 1)); h = T[i + 1] - T[i]; u = (t - T[i]) / h
    return V[i] * (2 * u ** 3 - 3 * u ** 2 + 1) + m[i] * h * (u ** 3 - 2 * u ** 2 + u) + V[i + 1] * (3 * u ** 2 - 2 * u ** 3) + m[i + 1] * h * (u ** 3 - u ** 2)


def view(way, t):
    """(place, looks at, degrees tall)"""
    s, o, z, D, az, el, fov = camera(t); D = math.exp(D); p = way.at(s); f = way.head(s); a, e = math.radians(az), math.radians(el); v = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)]); q = np.array([p[0] + f[1] * o, p[1] - f[0] * o, z]); return q - v * D, q, fov


def train(t):
    """Where its nose is: over the water, then waiting in Bay Ridge, then over the water again just where it began."""
    a, b, c, d, e, f, g = ST
    if t < b - .1: return 283 + 1.3 * t
    if t < g + 1.25: return 34 + .8 * (t - b) + 9 * max(0, t - (c - .5)) ** 2 * (t < d + 1)
    u = DUR - t; return 283 - 1.3 * u - 9 * max(0, u - .3) ** 2


def charted(t):
    """How much of the picture is the map: it melts in as the camera climbs."""
    return smooth((camera(t)[3] - math.log(45)) / math.log(300 / 45))


_m = [k / FPS for k in range(int(DUR * FPS)) if charted(k / FPS) >= .999]; MAP = (_m[0], _m[-1])           # nothing of the city is seen in between: those pictures are not drawn
def hole(t): return t > MAP[0]
