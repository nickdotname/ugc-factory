"""Hero scene: a tennis court at night under four floodlights, seen from behind the baseline; the ball is hit on every
beat of the song. Our own picture: a real 3D world (studio/coverviz/sdf.py) lit by the code below and set in type by
studio/coverviz/shade.py.

Built 2026-12-09; rebuilt 2026-12-16 (Dylan: the hand-built scenes are "not nearly as high quality enough"). The
court, the net, the players and the ball are solids now, lit from the masts with soft shadows (the ball's shadow runs
under it across the court), the court's lines and its blue and green are lit paint, the far end fades into the night.
The one bright yellow thing to follow is still the ball.
"""
FILE = 'rally.py'
TITLE, ARTIST, YEAR = 'Night rally', '', ''
PALETTE = dict(accent=(120, 200, 255), hud=(214, 224, 236))
CELL = (9, 16); GRID = (60, 120)
# ---
# a night rally: the ball is hit on every beat
import numpy as np
from sdf import camera, march, normal, shadow, occlusion, scatter
from sdf import box, capsule, column, sphere, which, unit, lazy
from shade import letters

HARD, GRASS = np.float32([.05, .13, .5]), np.float32([.03, .17, .1])
CHALK, FUZZ = np.float32([1, 1, 1]), np.float32([.9, 1, .1])
RED, CYAN = np.float32([1, .2, .15]), np.float32([.2, .85, 1])
SKIN, LAMP = np.float32([1, .7, .55]), np.float32([1, .92, .75])
LONG, ONE, TWO, BOX = 11.89, 4.11, 5.49, 6.40      # a court, metres
MASTS = [(-7.6, 9), (7.6, 9), (-7.6, -4), (7.6, -4)]
KEY = unit((.12, 1, .22))                 # the masts' light, together


def setup(s):
    global S, eye, rays, aim, step
    S = s
    bpm = 60 * (s.beat[-1] - s.beat[0]) / s.dur
    step = 2 if bpm > 104 else 1        # a fast song: every other beat
    eye, rays = camera(s.R, s.C, (0, 11, -25.5), (0, 0, -1.5), 41)
    aim = np.random.default_rng(s.seed + 1).uniform(-3.2, 3.2, 999)


def flight(b):
    # where the ball is at beat b: out over the net, one bounce
    k = int(np.floor(b))
    u = b - k
    way = 1 if k % 2 == 0 else -1
    x = aim[k] + (aim[k + 1] - aim[k]) * u
    z = way * (LONG - .4) * (2 * u - 1)
    v = u / .68 if u < .68 else (u - .68) / .32
    y = 1 - v + 6.4 * v * (1 - v) if u < .68 else v + 2 * v * (1 - v)
    return np.array([x, max(y, .12), z])


def stand(b, mine):
    # a player runs to where the next ball will come
    k = int(np.floor((b - mine) / 2)) * 2 + mine
    u = np.clip((b - k) / 2 * 1.5, 0, 1)
    u = u * u * (3 - 2 * u)
    return aim[k] + (aim[k + 2] - aim[k]) * u


def player(p, x, z, swing):
    return lazy(p, sphere(p, (x, 1, z), 2.3),
                lambda q: figure(q, x, z, swing))


def figure(p, x, z, swing):
    body = capsule(p, (x, .45, z), (x, 1.35, z), .26)
    head = sphere(p, (x, 1.72, z), .19)
    a = -1.9 + 3.0 * swing
    grip = (x + .35, 1.2, z)
    tip = (x + .35 + .9 * np.cos(a), 1.2 + .9 * np.sin(a), z)
    arm = capsule(p, (x + .2, 1.3, z), grip, .07)
    bat = capsule(p, grip, tip, .09)
    legs = capsule(p, (x, 0, z), (x, .5, z), .2)
    return np.minimum(np.minimum(body, head),
                      np.minimum(np.minimum(arm, bat), legs))


def parts(p):
    ground = p[:, 1]
    net = box(p, (0, .5, 0), (6.4, .5, .02))
    masts = np.minimum.reduce([column(p, m, .14, 0, 5)
                               for m in MASTS])
    near, far_ = S.near, S.far
    people = np.minimum(player(p, *near), player(p, *far_))
    ball = sphere(p, S.ball, .27)
    return ground, np.minimum(net, masts), people, ball


def world(p):
    return np.minimum.reduce(parts(p))


def draw(i):
    b = S.beat[i] / step
    kick = S.pulse[i]
    S.ball = flight(b)
    swing = np.clip((b % 1) / (.16 / step), 0, 1)
    back = int(np.floor(b)) % 2 == 1
    S.near = (stand(b, 0), -LONG - .7, 1 if back else swing)
    S.far = (stand(b, 1), LONG + .7, swing if back else 1)
    far, p, on = march(world, eye, rays, 80)
    n = normal(world, p)
    part = which(*parts(p))
    x, z = p[:, 0], p[:, 2]
    ax, az = np.abs(x), np.abs(z)
    # the paint: blue inside the lines, green outside, white lines
    w = .06 + .004 * far[on]
    chalk = (np.abs(ax - TWO) < w) | (np.abs(ax - ONE) < w)
    chalk |= (np.abs(az - LONG) < 1.6 * w) & (ax < TWO + w)
    chalk |= (np.abs(az - BOX) < 2 * w) & (ax < ONE)
    chalk |= (ax < w) & (az < BOX)
    inside = (ax < TWO) & (az < LONG)
    court = np.where(inside[:, None], HARD, GRASS)
    court = np.where((chalk & (az < LONG + w))[:, None], CHALK, court)
    tape = (part == 1) & (p[:, 1] > .92)
    mesh = (np.sin(40 * x) * np.sin(40 * p[:, 1]) > .3)
    kit = np.where((z > 0)[:, None], CYAN, RED)
    kit = np.where((p[:, 1] > 1.52)[:, None], SKIN, kit)
    is_ = [part[:, None] == k for k in range(3)]
    stuff = np.select(is_, [court, CHALK * .5, kit], FUZZ)
    stuff[(part == 1) & ~tape & ~mesh & (az < .1)] = CHALK * .08
    stuff[tape] = CHALK
    # light from the masts: soft shadows, and a pool round each
    key = np.clip(n @ KEY, 0, 1) * shadow(world, p, n, KEY, 14, 8)
    pool = sum(1 / (1 + ((x - a) ** 2 + (z - c) ** 2) / 60)
               for a, c in MASTS)
    ao = occlusion(world, p, n, .5)
    light = (.55 * key + .2 * ao) * (.5 + .7 * pool) * (.9 + .2 * kick)
    rgb = stuff * LAMP * light[:, None]
    rgb[part == 3] = FUZZ * (1.2 + .6 * kick)   # the ball glows
    fade = np.exp(-np.maximum(far[on] - 20, 0) / 25)[:, None]
    img = scatter(on, rgb * fade, far.shape)
    # the lamps on the masts, burning in the night air
    for a, c in MASTS:
        to = unit(np.float32([a, 5.2, c]) - eye)
        k = np.clip(rays @ to, 0, 1)
        img += LAMP * (k ** 20000 * 3 + k ** 900 * .25)[..., None]
    # the hit: a flash on the racket as the beat lands
    flash = np.clip(1 - (b % 1) / (.12 / step), 0, 1)
    k = np.clip(rays @ unit(S.ball - eye), 0, 1)
    img += CHALK * (flash * k ** 6000 * 1.5)[..., None]
    return letters(img, far, scatter(on, n, far.shape))
