"""Hero scene: a subway platform, seen from where you stand waiting. A train comes in, its doors open, riders step off
and on, one on each beat, and it leaves. Our own picture, drawn in 3D by the code below (studio/coverviz/space.py).
The panel shows the code under the rule.
2026-12-27: the train is already in the tunnel mouth at frame 0, braking (it used to be a dark, empty platform for two seconds).

Built 2026-12-09. The subway was the page's best-watched subject (554 views against 214 typical) and it was a pixel
world, not ASCII. This is that subject drawn for the letters: the platform edge, the rails and the row of lamps all
run to one point, and the thing to watch is the train arriving along them.
"""
FILE = 'station.py'
TITLE, ARTIST, YEAR = 'Platform', '', ''
PALETTE = dict(accent=(255, 196, 80), hud=(212, 220, 234))
CELL = (9, 16); GRID = (60, 120)
# ---
# a subway platform: riders step off and on, one a beat
import numpy as np
from ink import blank, mix, paint, lit
from space import camera, lines, post, ball, spot

DARK, TILE, STEEL = (36, 52, 120), (120, 168, 255), (150, 176, 214)
LAMP, HOT, EDGE = (255, 214, 140), (255, 250, 232), (255, 206, 60)
RED, BED, TOP = (255, 92, 80), -1.1, 3.1
WALL, SIDE, ROOF = -3.3, -.3, 2.7      # the far wall, the train's flank
DOORS, STOP, LONG = 4.5, -7.0, 76.0    # between doors, where it stops


def setup(s):
    global S, eye, rays, first, due
    S = s
    first = np.ceil(s.beat[int(.39 * s.n)])   # the doors are open
    due = s.beat[int(.34 * s.n)]              # the train is in
    eye, rays = camera(s.R, s.C, (1.9, 1.62, 0), (-.9, 1.1, 14), 62)


def train(u):
    # where the front is: in, a wait with the doors open, out
    ease = lambda v: v * v * (3 - 2 * v)
    if u < .34:
        return STOP + 24 * (1 - u / .34) ** 1.6, 0
    if u < .72:
        open_ = min(1, (u - .34) / .05, (.72 - u) / .05)
        return STOP, open_
    return STOP - 90 * ease((u - .72) / .28) ** 2, 0


def room(d):
    # the nearest of floor, track bed, platform face, walls, roof
    far = np.full(d.shape[:2], 1e9, np.float32)
    what = np.zeros(d.shape[:2], int)
    for k, (axis, at) in enumerate(((1, 0), (1, BED), (0, 0),
                                    (0, WALL), (0, 4.2), (1, TOP)), 1):
        go = d[..., axis]
        t = (at - eye[axis]) / np.where(go == 0, 1e-9, go)
        p = eye + d * t[..., None]
        ok = (t > 0) & (t < far)
        if k == 1: ok &= p[..., 0] > 0
        if k == 2: ok &= p[..., 0] < 0
        if k == 3: ok &= p[..., 1] < 0
        far = np.where(ok, t, far)
        what = np.where(ok, k, what)
    return far, what


def draw(i):
    kick = S.pulse[i]
    front, open_ = train(i / S.n)
    ch, col = blank(S.R, S.C)
    far, what = room(rays)
    p = eye + rays * far[..., None]
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    # tiles on the walls, boards on the floor, sleepers on the bed
    # every surface is ruled along the track, so it all runs to one
    # point; the joints across are fainter
    side = (what == 4) | (what == 5)
    along, la, crowd = lines(np.where(side, y / .5, x / .7))
    across, lb, _ = lines(z / 1.8)
    grid = np.maximum(along, across * .55)
    letter = np.where(across * .55 > along, lb, la)
    lamp = (np.floor(z / 6) + .5) * 6
    reach = (z - lamp) ** 2 + (x - 1.6) ** 2 + (y - TOP) ** 2
    glow = 1 / (1 + reach / 7)
    fog = np.exp(-far / 26)
    seen = (.3 + .7 * fog) * (.35 + .65 * grid) * (.7 + 1.1 * glow)
    tone = lit(mix(DARK, TILE, grid), np.clip(seen, 0, 1))
    warm = np.clip(1.4 * glow - .5, 0, 1)
    tone = mix(tone, lit(LAMP, .4 + .6 * grid), warm)
    paint(ch, col, what > 0, np.where(crowd > .8, ':', letter), tone)
    tube = (what == 6) & (glow > .93)
    paint(ch, col, tube, '@', lit(HOT, .8 + .2 * kick))
    edge = (what == 1) & (x < .42) & (x > .1)
    paint(ch, col, edge, '=', lit(EDGE, np.clip(.35 + .65 * fog, 0, 1)))
    gauge = np.abs(np.abs(x + 1.6) - .72)
    rail = (what == 2) & (gauge < .07 + .003 * far)
    paint(ch, col, rail, '#', lit(STEEL, np.clip(.4 + .6 * fog, 0, 1)))
    # the train: its flank beside the platform, its face ahead
    t1 = (SIDE - eye[0]) / np.minimum(rays[..., 0], -1e-6)
    q = eye + rays * t1[..., None]
    s, h = q[..., 2] - front, q[..., 1]
    flank = (t1 < far) & (s > 0) & (s < LONG) & (h > -.5) & (h < ROOF)
    nose = front if front > 0 else front + LONG   # or its tail
    t2 = (nose - eye[2]) / np.maximum(rays[..., 2], 1e-6)
    f = eye + rays * t2[..., None]
    fx, fy = f[..., 0], f[..., 1]
    face = (t2 > 0) & (t2 < far) & (fx < SIDE) & (fx > WALL + .2)
    face &= (fy > -.5) & (fy < ROOF)
    mid = np.abs((s - 2.2) % DOORS - DOORS / 2)
    door = mid < .62
    glass = (h > 1.05) & (h < 2.1) & ((s % DOORS) > .5) & ~door
    gap = door & (h < 2.2) & (mid < .62 * open_)
    dim = np.clip(.3 + .7 * np.exp(-t1 / 22), 0, 1)
    body = lit(STEEL, dim * .8)
    stripe = (h > .62) & (h < .86)
    body = np.where(stripe[..., None], lit(RED, dim), body)
    body = np.where(glass[..., None], lit(LAMP, dim), body)
    body = np.where(gap[..., None], lit(HOT, dim), body)
    mark = np.where(glass, '%', np.where(door, '|', '='))
    mark = np.where(gap, '@', mark)
    paint(ch, col, flank, mark, body)
    dim = np.clip(.3 + .7 * np.exp(-t2 / 22), 0, 1)
    paint(ch, col, face, '#', lit(STEEL, dim * .7))
    beam = face & (np.abs(fy - .5) < .22)
    beam &= np.abs(np.abs(fx + 1.8) - .85) < .24
    lamps = HOT if front > 0 else RED       # headlights, tail lights
    paint(ch, col, beam, '@', lit(lamps, .75 + .25 * kick))
    sign = face & (np.abs(fy - 2.25) < .2) & (np.abs(fx + 1.8) < .8)
    paint(ch, col, sign, '=', EDGE)
    # the board counts the bars until the train is in
    b = S.beat[i]
    bars = int(np.ceil((due - b) / 4))
    say = 'NEXT TRAIN  %d BAR%s' % (bars, 'S' * (bars != 1))
    if bars < 1:
        say = 'DOORS OPEN' if open_ else 'STAND CLEAR'
    r, c = spot((2.3, 2.5, 10))
    c -= 11
    ch[r - 1:r + 2, c:c + 23] = ' '
    ch[r - 1, c:c + 23] = '_'
    ch[r + 1, c:c + 23] = '\u00af'
    ch[r, c + 1:c + 22] = list(say.center(21))
    col[r - 1:r + 2, c:c + 23] = lit(EDGE, [[.5], [1], [.5]])
    # riders: while the doors are open, one steps off or on a beat
    for k in range(2, 8):
        go = b - first - (k - 2)
        if go < 0 or go > 3.4 or open_ == 0:
            continue
        zd = front + 2.2 + DOORS * (.5 + k)
        off = k % 2 == 0
        w = np.clip(go / 3.2, 0, 1)
        px = SIDE + .2 + 2.6 * (w if off else 1 - w)
        pz = zd + (.8 if off else -.6)
        hit, n = post(eye, rays, px, pz, .2, 0, 1.4)
        paint(ch, col, hit < far, '#', lit(HOT if off else LAMP, .8))
        hit, n = ball(eye, rays, (px, 1.62, pz), .2)
        paint(ch, col, hit < far, 'o', HOT)
    return ch, col
