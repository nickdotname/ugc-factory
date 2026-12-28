"""Bowling: the ball leaves, rolls, and reaches the pins on a bar line, every other bar. A strike, every time. Our own
picture, painted by the code below (studio/coverviz/scenery.py). The panel shows the code under the rule. (2026-12-23)"""
FILE = 'strike.py'
TITLE, ARTIST, YEAR = 'Strike', '', ''
PALETTE = dict(accent=(255, 90, 200), hud=(236, 230, 250))
CELL = (9, 16); GRID = (60, 120)
# ---
# ten pins, one ball: it gets there on the bar line
import numpy as np
from scenery import sheet, fog, blend, ease, over, light, poly, line
from scenery import near, rgb
from shade import letters

PINK, CYAN = rgb(1.8, .12, .85), rgb(.08, 1.1, 1.6)
WOOD, GOLD = rgb(.62, .27, .08), rgb(1.7, .95, .2)
HALF, PINS, EYE = .95, 5.2, 1.5        # the lane, where they stand
# a pin, from the foot up: how wide at each height
OUTLINE = np.float32([(.07, 0), (.10, .10), (.155, .30), (.165, .42),
                      (.13, .58), (.075, .74), (.065, .82), (.09, .92),
                      (.085, 1.0), (.05, 1.06)]) * (.72, 1)


def setup(s):
    global S, X, Y, spots, luck, plank
    S = s
    X, Y = sheet(s)
    s.spb = s.n / s.fps / (s.beat[-1] - s.beat[0])
    # the first strike: a bar line at least three beats in
    hit = np.ceil(s.beat[0] / 4) * 4
    s.hit = hit + 4 * (hit - s.beat[0] < 3)
    spots = [(c - r / 2, r) for r in range(4) for c in range(r + 1)]
    luck = np.random.default_rng(s.seed).random((64, 10, 5))
    plank = np.random.default_rng(3).random(64)


def at(x, y, z):
    return x / z * 1.35, (y - EYE) / z * 1.35 + .36


def alley(b, kick, won):
    # looking down the lane: boards, arrows, gutters, neon
    y = np.maximum(.36 - Y, .004)
    z = EYE * 1.35 / y
    x = X * z / 1.35
    img = np.zeros(X.shape + (3,), np.float32) + rgb(.012, .008, .03)
    floor = Y < .36 - EYE * 1.35 / 7.2
    board = plank[np.floor(x * 9).astype(int) % 64]
    grain = fog(x * 14, z * 1.5, 2)
    seam = np.abs((x * 9) % 1 - .5) > .46
    tone = WOOD * (.32 + .30 * board + .25 * \
                   grain - .22 * seam)[..., None]
    for k in range(-3, 4):                       # the arrows
        a = np.abs(x - k * .24) < .075 - .20 * (z - 2.6 + .10 * abs(k))
        tone[a & (z > 2.6 - .1 * abs(k)) &
                  (z < 3.1)] = rgb(.12, .03, .02)
    # polish: the lights at the far end lie along it
    sheen = np.exp(-(x / .75) ** 2) * np.exp(-((z - 5.5) / 2.2) ** 2)
    light(tone, blend(CYAN, PINK, np.full(X.shape, won)), sheen * .22)
    side = np.abs(x) - HALF
    lane = np.where((side < 0)[..., None], tone, rgb(.02, .014, .045))
    gutter = (side > .04) & (side < .42)
    lane[gutter] = (rgb(.05, .06, .12) * (.4 + 2 * np.abs(
        side - .23))[..., None])[gutter]
    wide = .025 + .008 * z                       # neon along both edges
    run = .35 + .65 * (np.sin(z * 2.4 + np.pi * b) > 0)
    tube = np.exp(-(side / wide) ** 2) * run
    hue = np.where((X < 0)[..., None], CYAN, PINK)
    lane += hue * (tube * (.7 + .5 * kick)
                   + .10 * np.exp(-np.abs(side) * 5))[..., None]
    other = side > 1.0  # the next lanes, darker
    lane[other] = (tone * .30)[other]
    over(img, lane, floor * 1.)
    # the pit, and the painted board over it
    x0, y0 = at(HALF + .5, 0, 7.2)
    top = at(0, 1.75, 7.2)[1]
    pit = (np.abs(X) < x0) & (Y > y0) & (Y < top)
    over(img, rgb(.02, .012, .05), pit)
    sign = (Y > top) & (Y < top + .30)
    r = np.hypot(X * .9, Y - top - .02)
    ray = np.sin(np.arctan2(Y - top - .02, X * .9) * 18 + .6 * b) > 0
    paint = np.where(ray[..., None], PINK * .30, rgb(.10, .03, .30))
    paint = np.where((r < .16)[..., None],
                     GOLD * (.5 + .4 * kick), paint)
    paint = np.where((np.abs(r - .19) < .015)[..., None], CYAN, paint)
    over(img, paint, sign * 1.)
    for h in (top, top + .30):
        light(img, CYAN, np.exp(-np.abs(Y - h) * 90) * (.6 + .5 * kick))
    n = np.abs((X * 9 + .5 * np.floor(b)) % 1 - .5) < .16
    bulb = n & (np.abs(Y - top - .345) < .014)
    img[bulb] = GOLD * (1.2 + kick)
    return img


def pin(img, x, y, z, lean, dim, flip=1):
    # turned about its middle, drawn as wide as it is lit
    c, s = np.cos(lean), np.sin(lean)
    o = OUTLINE * (1, 1.0) - (0, .5)
    full = np.r_[o * (1, 1), (o * (-1, 1))[::-1]]
    p = np.stack([full[:, 0] * c - full[:, 1] * s,
                  full[:, 0] * s + full[:, 1] * c + .5], -1)
    q = np.stack(at(x + p[:, 0], (y + p[:, 1]) * flip, z), -1)
    m = poly(q)
    mid = q.mean(0)
    u = ((X - mid[0]) * c + (Y - mid[1]) * s) * z / 1.35 / .12
    lit = .25 + .85 * np.clip(1 - np.abs(u + .35) * .75, 0, 1)
    over(img, rgb(.95, .92, 1.0) * (lit * dim)[..., None], m * (
        1 if flip > 0 else .30))
    for h in (.74, .81):
        a, w = h - .5, .062
        e = [(-w * c - a * s, -w * s + a * c + .5),
             (w * c - a * s, w * s + a * c + .5)]
        band = [at(x + i, (y + j) * flip, z) for i, j in e]
        over(img, rgb(1.3, .03, .05) * dim, line(band, 2) * (
            1 if flip > 0 else .30))


def ball(img, x, y, z, roll):
    r = .30 / z * 1.35
    for flip in (-1, 1):
        cx, cy = at(x, (y + .30) * flip, z)
        got = near(img, cx, cy, r)
        if got is None:
            continue
        part, u, v = got
        v = v * flip
        n = np.sqrt(np.clip(1 - u * u - v * v, 0, 1))
        lit = .10 + .9 * np.clip(-.45 * u + .6 * v + .6 * n, 0, 1)
        c, s = np.cos(roll), np.sin(roll)  # the swirl turns with it
        a, d = v * c - n * s, v * s + n * c
        swirl = np.sin(6 * u + 7 * a + 3 * np.sin(4 * d))
        tone = blend(rgb(.03, .10, .75),
                     rgb(.1, .9, 1.4), swirl * .6 + .3)
        tone = tone * lit[..., None]
        for hx, ha in ((-.14, .1), (.14, .1), (0, -.18)):
            hole = np.hypot(u - hx, a - ha) < .10
            tone[hole & (d > 0)] = .004
        shine = np.exp(-((u + .38) ** 2 + (v - .45) ** 2) * 22)
        light(tone, rgb(1.6, 1.5, 1.8), shine)
        over(part, tone, np.clip((1 - np.hypot(u, v)) * 9, 0, 1)
             * (1 if flip > 0 else .35))


def draw(i):
    b, kick = S.beat[i], S.pulse[i]
    beat = (b - S.hit) % 8  # the strike is at 0
    gone = beat * S.spb
    won = np.exp(-.55 * beat) * (beat < 5)
    img = alley(b, kick, won)
    throw = luck[int((b - S.hit) // 8) % 64]
    down = 1 - ease((beat - 4.2) / 1.3)          # new ones are let down
    for k in range(9, -1, -1):
        x, row = spots[k]
        x, z = x * .57, PINS + row * .42
        q = throw[k]
        if beat > 4.2 and b > S.hit:
            y, lean = 1.9 * down, 0
        elif b >= S.hit and beat < 4.2 and gone > row * .05:  # hit
            u = gone - row * .05
            x = x + (x * 2.4 + (q[0] - .5) * 2.6) * u
            y = max((1.2 + 3.4 * q[1]) * u - 4.6 * u * u, -.2)
            z = z + (q[2] * 1.6 - .7) * u
            lean = (q[3] - .5) * 19 * u
            if u > 1.5 + .4 * q[4]:
                continue
        else:
            y, lean = 0, 0
        if y < .5:
            pin(img, x, max(y, 0), z, lean, .8, -1)
        pin(img, x, y, z, lean, 1 - .20 * row)
    if won > .04:                                # it lights the room
        x, y = at(0, .5, PINS)
        d = np.hypot(X - x, Y - y)
        light(img, blend(PINK, GOLD, np.exp(-d * 6)),
              np.exp(-d * 4.5) * won * .9)
        for k in range(18):
            a = k * .349 + .2
            r0, r1 = .10 + 1.3 * (1 - won), .22 + 1.5 * (1 - won)
            ray = [(x + r * np.cos(a), y + r * np.sin(a))
                    for r in (r0, r1)]
            light(img, GOLD if k % 2 else CYAN, line(ray, 2) * won)
    first = 1 - (S.hit - b) / 4.6                # the first is rolling
    if beat > 4.6 or beat < .5 or 0 <= first < 1:
        u = (beat - 4.6) / 3.4 if beat > 4 else 1 + beat / 3.4
        u = first if b < S.hit else u
        z = 1.05 + (PINS - .35 - 1.05) * u
        hook = .42 * np.sin(np.pi * min(u, 1)) * (1 - .4 * u)
        ball(img, hook, 0, z, 16 * u)
    return letters(img)
