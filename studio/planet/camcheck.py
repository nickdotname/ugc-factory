"""Is something standing in front of the camera? (nycfeel, studio/planet/nycgta.py)

A random layout can put a lamp post, a parked car, a sign or a column right in front of the lens. Before a shot is
rendered, its camera is sampled at a few moments; at each one rays go from the camera to the subject (the walker, the
car, or the point it looks at) and over a grid across the middle of the frame. The shot is blocked when:
- the subject's ray hits something solid well before the subject (a pole between the camera and the walker), or
- a large share of the grid hits something solid within a couple of metres of the lens (a sign or a car filling
  the frame).
nycgta then re-rolls the layout (a new random street) and checks again, keeping the clearest it found.

Pure Python (no Blender), so tests/test_nycfeel.py can test it with a fake world: `cast(origin, direction, dist)`
returns the distance to the first solid thing along the ray, or None.
"""
import math

NEAR = 3.0            # metres: something this close to the lens over much of the frame is a blocker
GRID = 5              # rays across and down the middle of the frame
SPAN = 0.8            # how much of the frame the grid covers (most of it: a truck at the edge fills a third)
GROUND = 0.25         # hits this low are the street or the floor, not a blocker
NEAR_SHARE = 0.28     # this share of the grid hitting within NEAR blocks the shot
SUBJECT_K = 0.82      # the subject's ray may hit only past this share of the way to the subject
LOOK_K, LOOK_MAX = 0.5, 6.0   # with no subject, the ray to the look-at point may not hit within half the way or 6 m


def _sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def _add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def _mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def _len(a): return math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)
def _norm(a): n = _len(a) or 1e-9; return (a[0] / n, a[1] / n, a[2] / n)
def _cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def rays(loc, look, fov_y, aspect, n=GRID, span=SPAN):
    """Unit directions over an n x n grid across the middle `span` of the frame (vertical field of view fov_y in
    radians, aspect = width / height)."""
    f = _norm(_sub(look, loc)); up0 = (0.0, 0.0, 1.0)
    rt = _cross(f, up0)
    if _len(rt) < 1e-6: rt = (1.0, 0.0, 0.0)
    rt = _norm(rt); up = _cross(rt, f)
    ty = math.tan(fov_y / 2) * span; tx = ty * aspect
    out = []
    for i in range(n):
        for j in range(n):
            sx = -1 + 2 * i / (n - 1) if n > 1 else 0.0; sy = -1 + 2 * j / (n - 1) if n > 1 else 0.0
            out.append(_norm(_add(f, _add(_mul(rt, sx * tx), _mul(up, sy * ty)))))
    return out


def score(loc, look, subject, cast, fov_y, aspect, near_m=None):
    """How blocked one moment is, 0 (clear) .. 1+: the share of grid rays hitting within NEAR, plus 1 when the
    subject's ray is cut short."""
    loc = tuple(loc); look = tuple(look); NEAR_ = NEAR if near_m is None else near_m
    near = 0
    rs = rays(loc, look, fov_y, aspect)
    for d in rs:
        h = cast(loc, d, NEAR_)
        if h is not None and h < NEAR_ and loc[2] + d[2] * h > GROUND: near += 1
    s = near / len(rs)
    tgt = tuple(subject) if subject is not None else look
    v = _sub(tgt, loc); L = _len(v)
    if L > 0.5:
        # to a subject (a walker, a car) nothing may come before it; to a mere look-at point (a pan across the
        # buildings, up at the el) only something close to the lens counts, since the point may sit in the structure
        lim = SUBJECT_K * L if subject is not None else min(LOOK_K * L, LOOK_MAX)
        h = cast(loc, _norm(v), L)
        if h is not None and h < lim: s += 1.0
    return s


POLE_M = 1.8          # a thin thing (a lamp post, a sign pole) this close across the middle of the frame...
POLE_N = 15           # ...found by a dense row of rays through the middle
POLE_SPAN = 0.6       # over the middle 60% of the width
POLE_TIMES = 2        # ...in this many of the sampled moments (one flashing past is fine) blocks the shot


def pole(loc, look, cast, fov_y, aspect):
    """Does a thin solid thing stand close in front of the lens? A dense row of rays across the middle of the frame
    (the 5 x 5 grid can miss a lamp post)."""
    loc = tuple(loc); f = _norm(_sub(look, loc)); rt = _cross(f, (0.0, 0.0, 1.0))
    if _len(rt) < 1e-6: rt = (1.0, 0.0, 0.0)
    rt = _norm(rt); tx = math.tan(fov_y / 2) * aspect * POLE_SPAN
    for i in range(POLE_N):
        sx = -1 + 2 * i / (POLE_N - 1)
        h = cast(loc, _norm(_add(f, _mul(rt, sx * tx))), POLE_M)
        if h is not None and h < POLE_M: return True
    return False


def judge(samples):
    """samples: [(score, pole)] over the moments of a shot -> (blocked, worst score)."""
    worst = max((s for s, _p in samples), default=0.0)
    poles = sum(1 for _s, p in samples if p)
    return worst >= NEAR_SHARE or poles >= POLE_TIMES, worst + 0.1 * poles


def blocked(cam, times, cast, fov_y, aspect, subject=None):
    """(is blocked, the worst moment's score) over the sampled moments. cam(t) -> (loc, look); subject(t) -> a point
    or None."""
    out = []
    for t in times:
        loc, look = cam(t)
        out.append((score(loc, look, subject(t) if subject else None, cast, fov_y, aspect), pole(loc, look, cast, fov_y, aspect)))
    return judge(out)
