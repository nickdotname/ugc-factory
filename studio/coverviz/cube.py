"""A scrambled cube solves itself: one turn a beat, MOVES LEFT counting down under the picture, and the last turn lands on
a bar line. Every turn is worked out by undoing a real scramble, so the colours always come home. Our own code, colours
and picture (a plain 3 x 3 x 3 turning cube). The panel shows the code under the rule.

Built 2026-12-22: one event to wait for, with a number that says how far off it is.
"""
FILE = 'cube.py'
TITLE, ARTIST, YEAR = 'Solve', '', ''
PALETTE = dict(accent=(90, 240, 200), hud=(226, 230, 240))
CELL = (9, 16); GRID = (60, 120)
INK = 1.0
# ---
# a scrambled cube solves itself, one turn a beat
import numpy as np
from ink import noise
from sdf import camera, march, normal, box, unit
from shade import letters

HUE = np.float32([[1, .01, .04], [1, .32, 0], [1, 1, 1],
                  [1, .72, 0], [0, .55, .10], [.01, .13, 1]])
BODY = np.float32([.03, .03, .045])
SUN = unit((-.55, .85, -.75))


def setup(s):
    global S, looks, moves, first, end, back
    S = s
    # the last turn lands on a bar line, two bars or so from the end
    first = np.ceil(s.beat[0] + .3)
    end = np.floor((s.beat[-1] - 5) / 4) * 4
    r = np.random.default_rng(s.seed)
    moves = []
    while len(moves) < end - first + 1:
        m = (r.integers(3), r.choice([-1, 1]), r.choice([-1, 1]))
        if not moves or m[0] != moves[-1][0]:      # axis, side, way
            moves.append(m)
    # start solved and run the moves backwards: that is the scramble
    now = np.zeros((3, 3, 3, 6), int) + np.arange(6)
    looks = [now]
    for axis, side, way in moves[::-1]:
        now = turned(now, axis, side, -way)
        looks.insert(0, now)
    y, x = np.mgrid[0:s.R * 3, 0:s.C * 2].astype(np.float32)
    back = noise(x / 90, y / 60, 0, s.seed, 3)


def spin(p, axis, a):
    # turn points about one axis by the angle a
    q, (j, k) = p.copy(), [n for n in range(3) if n != axis]
    q[:, j] = np.cos(a) * p[:, j] - np.sin(a) * p[:, k]
    q[:, k] = np.sin(a) * p[:, j] + np.cos(a) * p[:, k]
    return q


def turned(now, axis, side, way):
    # move the 54 stickers: where each one sits, where it looks
    out = now.copy()
    at = np.argwhere(np.ones((3, 3, 3))) - 1
    at = at[at[:, axis] == side].astype(float)
    to = np.rint(spin(at, axis, way * np.pi / 2)).astype(int)
    for f in range(6):
        look = np.zeros((1, 3))
        look[0, f // 2] = 1 - 2 * (f % 2)
        n = np.rint(spin(look, axis, way * np.pi / 2))[0]
        g = 2 * np.abs(n).argmax() + (n.sum() < 0)
        a, b = (at + 1).astype(int), to + 1
        out[b[:, 0], b[:, 1], b[:, 2], g] = \
            now[a[:, 0], a[:, 1], a[:, 2], f]
    return out


def cubies(p, axis, side, moving):
    # the nearest little cube of the turning side, or of the rest
    k = np.clip(np.rint(p), -1, 1)
    if moving:
        k[:, axis] = side
    else:
        lo, hi = (-1, 0) if side > 0 else (0, 1)
        k[:, axis] = np.clip(k[:, axis], lo, hi)
    return box(p - k, (0, 0, 0), (.485, .485, .485), .07), k


def draw(i):
    b, t = S.beat[i], i / S.fps
    done = int(np.clip(np.floor(b - first + 1), 0, len(moves)))
    axis, side, way = moves[min(done, len(moves) - 1)]
    # each turn starts late and lands on the beat
    u = np.clip((b - (first + done) + .55) / .55, 0, 1)
    u = u * u * (3 - 2 * u) if done < len(moves) else 0
    turn = way * u * np.pi / 2
    won = max(0, b - end)                       # beats since solved

    def world(p):
        a = cubies(p, axis, side, False)[0]
        q = spin(p, axis, -turn)
        return np.minimum(a, cubies(q, axis, side, True)[0])

    # walk round it; once it is solved, spin it and step back
    party = 1 - np.exp(-won / 2)
    a = .72 + .28 * np.sin(.45 * t) + 3.1416 * party
    far = 6.7 - .22 * S.pulse[i] + .5 * party
    eye = np.array([-np.sin(a) * far, 3.9, -np.cos(a) * far])
    eye, rays = camera(S.R, S.C, eye, (0, .16, 0), 48)
    # a room of soft colour behind, brighter where the cube is
    gy, gx = np.mgrid[-1:1:180j, -1:1:240j]
    halo = np.exp(-1.7 * (gx ** 2 + .8 * gy ** 2))
    room = halo * (.5 + back) * 1.5
    img = np.float32([.10, .05, .30]) * room[..., None]
    if won > 0:                                 # rings of light
        d = np.hypot(gx * 1.1, gy * .85)
        for k in range(3):
            ring = np.exp(-((d - .5 * won + .35 * k) / .05) ** 2)
            ring *= np.exp(-won / 3)
            img += HUE[(k * 2 + 1) % 6] * ring[..., None]
    z, p, on = march(world, eye, rays, 14, 60)
    n = normal(world, p)
    d0, k0 = cubies(p, axis, side, False)
    q = spin(p, axis, -turn)
    d1, k1 = cubies(q, axis, side, True)
    use = (d1 < d0)[:, None]
    k = np.where(use, k1, k0)
    q = np.where(use, q, p) - k
    # which face of the little cube is this, and is it a sticker
    f = np.abs(q).argmax(1)
    row = np.arange(len(q))
    face = 2 * f + (q[row, f] < 0)
    flat = np.sort(np.abs(q), 1)[:, 1] < .41
    outer = k[row, f] == np.sign(q[row, f])
    c = (k + 1).astype(int)
    paint = HUE[looks[done][c[:, 0], c[:, 1], c[:, 2], face]]
    tint = np.where((flat & outer)[:, None], paint, BODY)
    # sun, sky, and a hard shine that slides as we move
    see = unit(eye - p)
    sun = np.clip(n @ SUN, 0, 1)
    shine = np.clip((n * unit(SUN + see)).sum(1), 0, 1) ** 40
    glow = .34 + .30 * np.clip(n[:, 1], 0, 1) + 1.25 * sun
    glow = glow * (1 + .8 * np.exp(-won * 1.5) * (won > 0))
    img[on] = tint * glow[:, None] + .35 * shine[:, None]
    return letters(img, z)


def count(i):
    left = len(moves) - int(max(0, np.floor(S.beat[i] - first + 1)))
    return 'SOLVED' if left <= 0 else 'MOVES LEFT = %d' % left
