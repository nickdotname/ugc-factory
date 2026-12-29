"""The Starry Night, what happens when (film seconds): a star has fallen out of the picture and sits behind the church; we go in over the
roofs to look; on the drums it goes back up, the whole sky turns with it, it takes its place; out again; and it falls. Numbers only."""
import math
import numpy as np
if __package__:
    from . import village as R
    from .film import ss, ease, curve
else:
    import village as R
    from film import ss, ease, curve

SONG, T0 = 'suspended', 3.1245                             # a bar line; twelve bars, so it ends on one
DUR = 18.4612; BAR = DUR / 12; DROP = 5 * BAR; UP = DROP - .22; HOME = 9 * BAR; FALL = DUR - .78
HOLD = 1.5                                                 # how far from the eye the picture hangs in the gallery

# second, eye, what it looks at, half-width of the lens, 0 = square on to the picture .. 1 = looking at the target
CAM = [(0, (0, 10.9, 0), (0, 12, 95), .605, 0), (.50, (0, 10.9, .06), (0, 12, 95), .585, 0), (1.25, (0, 10.9, 3.2), (.6, 11.5, 95), .58, .15), (2.2, (.6, 9.6, 17), (3, 8.5, 95), .58, 1), (3.3, (3.2, 6.6, 34), (4.4, 7.4, 95), .58, 1), (4.5, (5.4, 4.7, 53), (4.4, 6.6, 95), .58, 1),
       (5.7, (5.0, 3.6, 69), (4.2, 6.4, 97), .58, 1), (6.9, (4.3, 3.2, 74.5), (4.2, 6.8, 97), .58, 1), (7.45, (4.2, 3.3, 74), (4.0, 9.0, 97), .59, 1), (8.3, (3.4, 7, 67), (2, 30, 118), .60, 1), (9.6, (1.5, 20, 61), (1, 50, 140), .57, 1), (11.2, (-2, 31, 64), (0, 57, 150), .56, 1),
       (12.8, (-6, 31, 58), (-14, 44, 150), .57, 1), (13.9, (-6, 27, 47), (-12, 36, 150), .57, 1), (15.2, (-1.2, 14.5, 19), (-2, 18, 130), .58, .9), (16.2, (0, 10.95, 2.2), (0, 13, 95), .58, .12), (16.9, (0, 10.9, .06), (0, 12, 95), .585, 0), (DUR, (0, 10.9, 0), (0, 12, 95), .605, 0)]


def camera(t): v = curve([c[0] for c in CAM], [list(c[1]) + list(c[2]) + [c[3], c[4]] for c in CAM], t); return v[:3], v[3:6], v[6], v[7]
def out_there(t): return float(np.linalg.norm(camera(t)[0] - np.array([0, R.EYE, 0])))
def exact(t): return 1 - ss(.4, 2.4, out_there(t))           # 1 = the ground shows the scan itself
def inside(t): return ss(2, 20, out_there(t))


NEST = np.array([4.2, 3.9, 99.5]); SEAT = np.array(R.ray(R.STAR[0], R.STAR[1], 150.0)); SIZE = R.STAR[2] / R.F * 150.0          # behind the church; its own place in the sky
MID = np.array(R.ray(R.SWIRLS[0][0], R.SWIRLS[0][1], 142.0))
PATH = [(UP, (4.2, 3.2, 99.5)), (DROP, (4.1, 12, 101)), (8.5, (3.6, 40, 112)), (9.3, (16, 62, 130))] + [(9.3 + k * .33, tuple(MID + np.array([math.cos(a) * r, math.sin(a) * r, 0]))) for k, a, r in ((1, .9, 17), (2, 1.75, 16), (3, 2.6, 15), (4, 3.45, 14), (5, 4.3, 13.5), (6, 5.1, 15), (7, 5.7, 21))] + [(12.45, (22, 40, 143)), (13.1, (0, 31, 147)), (HOME, tuple(SEAT))]
# after the loop round the swirl it comes in low from the right, under the swirl, and stops where it belongs


def glide(ts, ps, t):
    """Through the points without slowing at the turns (Catmull-Rom on uneven times)."""
    ts, ps = np.array(ts), np.array(ps, float); m = np.gradient(ps, ts, axis=0); m[-1] = 0; i = min(len(ts) - 2, max(0, int(np.searchsorted(ts, t, 'right')) - 1)); h = ts[i + 1] - ts[i]; u = min(1, max(0, (t - ts[i]) / h))
    return (2 * u ** 3 - 3 * u * u + 1) * ps[i] + (u ** 3 - 2 * u * u + u) * h * m[i] + (3 * u * u - 2 * u ** 3) * ps[i + 1] + (u ** 3 - u * u) * h * m[i + 1]


def star(t):
    """Where it is, how big (metres), how bright (1 = as painted)."""
    if t < UP: d = ss(4.6, 6.7, t); p = NEST + np.array([0, -1.6 * d, 0]); return p, 8.4 * (1 - .22 * d) * (1 + .03 * math.sin(t * 5.1)), 1.0
    if t < HOME: p = glide([q[0] for q in PATH], [q[1] for q in PATH], t); s = 6.5 + (SIZE - 6.5) * ss(8.2, HOME, t); return p, s, 1 + .5 * math.exp(-(t - UP) * 1.5)
    if t < FALL: return SEAT, SIZE * (1 + .22 * math.exp(-(t - HOME) * 5) * math.cos((t - HOME) * 9)), 1 + .35 * math.exp(-(t - HOME) * 3)
    u = ((t - FALL) / (DUR - FALL)); u = min(1, max(0, u)); w = u * u * (2.2 - 1.2 * u); a = math.sin(math.pi * u) * 9
    return SEAT + (NEST - SEAT) * w + np.array([a * .6, 0, -a]), SIZE + (8.4 - SIZE) * ss(0, .9, u), 1.0


def church(t):
    """How lit the church is from inside (0 dark, as painted)."""
    if t < UP: return .85 + .15 * math.sin(t * 5.1) + .9 * ss(5.2, 7.2, t)
    return 1.75 * (1 - ss(UP, DROP + .15, t)) + .85 * ss(DUR - .10, DUR, t)


def turn(t):
    """How far the sky has flowed (seconds at full speed): asleep, awake on the drums, slowing as the star comes home, still at both ends."""
    n = 60; a = np.linspace(0, t, n) if t else np.zeros(n); f = [.10 + .9 * ss(UP, DROP + .3, x) * (1 - ss(HOME - .3, 16.4, x)) - .10 * ss(16, 17.2, x) for x in a]; return float(getattr(np, 'trapezoid', getattr(np, 'trapz', None))(f, a) if hasattr(np, 'trapezoid') else np.trapz(f, a))
