"""What happens when: `at(t)` gives every moving thing at film second t. Pure numbers (numpy), so the tests can read it."""
import math
import numpy as np
if __package__: from . import bedroom as R
else: import bedroom as R

SONG, T0 = 'myth-of-sisyphus', 34.951                      # the song second the film starts on (a bar line), and it ends on one
DUR = 17.70; BEATS = [5.332, 5.770, 6.236, 6.667, 7.099, 7.507, 7.977, 8.416, 8.863, 9.321, 9.742, 10.183, 10.616, 11.065, 11.535, 11.944, 12.369, 12.812, 13.264]      # song.json's, from the drums on
DROP, OUT, BED, HIDE = 5.332, 10.9, 12.32, 13.60             # the drums; back through the door; "bed" is sung; under the blanket again
O = np.array([0, R.EYE, 0.0])


def ss(a, b, t): u = min(1, max(0, (t - a) / (b - a))); return u * u * (3 - 2 * u)
def ease(a, b, t): u = min(1, max(0, (t - a) / (b - a))); return u ** 3 * (u * (6 * u - 15) + 10)


# second, eye, what it looks at, half-width of the lens (tan), 0 = square on to the picture .. 1 = looking at the target
CAM = [(0.0, (0, 1.70, 0), (0, 1.5, 6), .735, 0), (0.50, (0, 1.70, 0.02), (0, 1.5, 6), .67, 0), (1.20, (0, 1.64, 1.55), (-.25, 1.25, 5), .62, .30), (1.80, (-.10, 1.50, 2.14), (-.75, 1.05, 4.3), .60, 1), (2.55, (-.26, 1.42, 2.64), (-1.6, 1.18, 3.08), .60, 1),
       (3.25, (-.60, 1.42, 2.84), (-1.8, 1.22, 2.97), .58, 1), (3.95, (-1.12, 1.42, 2.87), (-2.6, 1.28, 2.92), .60, 1), (4.75, (-1.82, 1.42, 2.90), (-4.4, 1.30, 3.02), .62, 1), (5.60, (-2.02, 1.42, 2.91), (-4.4, 1.32, 3.05), .62, 1), (7.10, (-2.55, 1.40, 3.00), (-4.4, 1.28, 3.7), .60, 1),
       (8.20, (-2.95, 1.42, 3.22), (-3.7, 1.28, 5.0), .60, 1), (9.10, (-3.0, 1.42, 3.22), (-2.3, 1.25, 5.0), .60, 1), (10.0, (-2.55, 1.40, 2.98), (-1.0, 1.15, 3.15), .60, 1), (10.90, (-1.20, 1.36, 2.88), (.7, .70, 3.85), .56, 1), (12.32, (.24, 1.30, 3.16), (.90, .84, 4.05), .47, 1),
       (13.60, (.27, 1.28, 3.20), (.90, .80, 3.98), .47, 1), (14.25, (-.05, 1.44, 2.9), (.62, .95, 4.3), .55, 1), (15.05, (0, 1.62, 1.55), (.1, 1.3, 5), .62, .35), (15.92, (0, 1.70, 0.02), (0, 1.5, 6), .67, 0), (17.70, (0, 1.70, 0), (0, 1.5, 6), .735, 0)]


def curve(ts, ps, t):
    """Through the points, never past them (monotone cubic)."""
    from bisect import bisect_right
    ts = np.array(ts); ps = np.array(ps, float); h = np.diff(ts)[:, None]; d = np.diff(ps, axis=0) / h; m = np.zeros_like(ps)
    a, b = d[:-1], d[1:]; w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]; same = a * b > 0
    m[1:-1] = np.where(same, (w1 + w2) / np.where(same, w1 / np.where(a == 0, 1, a) + w2 / np.where(b == 0, 1, b), 1), 0)
    i = min(len(ts) - 2, max(0, bisect_right(list(ts), t) - 1)); u = min(1, max(0, (t - ts[i]) / h[i, 0])); H = h[i, 0]
    return (2 * u ** 3 - 3 * u * u + 1) * ps[i] + (u ** 3 - 2 * u * u + u) * H * m[i] + (3 * u * u - 2 * u ** 3) * ps[i + 1] + (u ** 3 - u * u) * H * m[i + 1]


def camera(t):
    v = curve([c[0] for c in CAM], [list(c[1]) + list(c[2]) + [c[3], c[4]] for c in CAM], t); return v[:3], v[3:6], v[6], v[7]


def door(t): return 9 + 97 * ease(2.85, 4.30, t) - 97 * ease(14.5, 15.92, t)            # degrees
def inside(t): return ss(.95, 2.1, t) * (1 - ss(14.4, 15.7, t))                       # 0 = the flat picture's own light, 1 = the room's
def exact(t): p = camera(t)[0]; return 1 - ss(.03, .30, float(np.linalg.norm(p - O)))   # 1 = every surface shows the scan itself
def near(t): p = camera(t)[0]; return 1 - ss(.35, 1.3, float(np.linalg.norm(p - O)))    # the same for surfaces the scan shows at a slant


HOPS = [.930, 1.394, 1.781, 2.276]; BACK = [14.146, 14.592, 15.050, 15.476]
def chair(t):
    """The near chair gets out of the way on four beats and comes back on four: (dx, dy, dz, turn)."""
    a = sum(ease(b - .20, b, t) for b in HOPS) / 4 - sum(ease(b - .20, b, t) for b in BACK) / 4; up = sum(math.sin(math.pi * min(1, max(0, (t - b + .20) / .20))) for b in HOPS + BACK) * .10; wob = sum(math.exp(-(t - b) * 14) * math.sin((t - b) * 45) for b in HOPS + BACK if t > b) * .05
    return .10 * a, up, -1.0 * a, -.5 * a + wob


def peek(t):
    """The one behind the door: how far it leans out (0..1), and how much it looks at us."""
    u = t if t < DUR / 2 else t - DUR; out = ss(-1.35, -.65, u) * (1 - ss(.62, .92, u)); look = ss(-.75, -.45, u); return out, look


def sleeper(t):
    """The one in the bed: lifted (0..1), under the blanket (0..1)."""
    return ss(BED - .42, BED + .02, t) * (1 - ss(HIDE - .30, HIDE, t)), 1 - ss(8, 8.1, t) * (1 - ss(HIDE - .12, HIDE + .38, t))


def spring(x): return 0 if x <= 0 else 1 - math.exp(-7.5 * x) * math.cos(12 * x)


def nod(t, kicks): return sum(math.exp(-(t - k) * 9) * min(1, (t - k) / .035) for k in kicks if 0 < t - k < .6)
