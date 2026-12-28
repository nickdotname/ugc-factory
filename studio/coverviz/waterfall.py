"""A waterfall in the jungle, by day: the water never stops, a rainbow stands in the spray, birds cross. Our own picture,
painted by the code below (studio/coverviz/scenery.py). The panel shows the code under the rule. (2026-12-23)"""
FILE = 'waterfall.py'
TITLE, ARTIST, YEAR = 'Waterfall', '', ''
PALETTE = dict(accent=(130, 255, 170), hud=(240, 248, 240))
CELL = (9, 16); GRID = (60, 120)
# ---
# ten thousand letters going over a cliff
import numpy as np
from scenery import sheet, fog, blend, over, light, line, poly, rgb
from shade import letters

SKY, HAZE = rgb(.16, .42, .75), rgb(.75, .85, .8)
ROCK, MOSS = rgb(.10, .085, .07), rgb(.05, .24, .035)
WATER, WHITE = rgb(.12, .5, .62), rgb(.95, 1.05, 1.1)
LIP, POOL = .46, -.5  # where it goes over, where it lands


def setup(s):
    global S, X, Y, wall, leaf, lit, ledge
    S = s
    X, Y = sheet(s)
    # the cliff: ledges of rock, moss on whatever faces up
    ledge = fog(X * 4, Y * 9, 5)
    lit = np.clip(.5 + 9 * (ledge - np.roll(ledge, 2, 0)), 0, 1.6)
    grow = fog(X * 9 + 5, Y * 9, 4)
    wall = blend(ROCK, MOSS, (grow - .42) * 6) * (.35 + lit)[..., None]
    leaf = fog(X * 14, Y * 14 + 9, 3)


def rim(x):
    return LIP + .16 * np.abs(x) ** 1.4 + .05 * fog(x * 5, 3.3, 3)


def birds(img, t):
    for j in range(5):
        x = (t * .16 + j * .11 + .1 * (j % 2)) % 2.6 - 1.3
        y = .74 - .035 * j + .02 * np.sin(t + j)
        f = .035 * np.sin(9 * t + 2 * j)
        over(img, (.02, .03, .04), line(
            [(x - .045, y + f), (x, y), (x + .045, y + f)], 2))


def draw(i):
    t, kick = i / S.fps, S.pulse[i]
    img = blend(HAZE, SKY, (Y - .3) * 1.6)
    puff = fog(X * 2 + .06 * t, Y * 5, 4)
    over(img, (1, 1, 1), (puff - .55) * 3)
    birds(img, t)
    far = .56 + .1 * fog(X * 4 + 7, .5, 3)       # a hill behind
    over(img, (.10, .30, .22), (far - Y) * 60)
    over(img, wall, (rim(X) - Y) * 60)
    # trees along the top edge
    top = rim(X) + .11 * leaf + .03 * np.sin(30 * X + np.sin(2 * t))
    tree = (Y < top) & (Y > rim(X) - .05) & (np.abs(X) > .27)
    img[tree] = (MOSS * (.5 + 2.4 * leaf[..., None] ** 2))[tree]
    # the fall: noise pulled long and dropped, faster the lower it is
    drop = np.clip(LIP - Y, 0, 2)
    wide = .23 + .07 * drop + .02 * np.sin(5 * Y + 2 * t)
    side = X - .03 * np.sin(3 * Y)
    speed = np.sqrt(drop + .02)
    strand = fog(side * 26, speed * 7 - 5.5 * t, 3)
    sheen = fog(side * 9 + 4, speed * 4 - 4 * t, 2)
    fall = blend(WATER, WHITE, strand * 1.5 - .35 + .35 * sheen)
    fall *= (1.05 - .35 * (side / wide) ** 2)[..., None]
    on = np.clip((wide - np.abs(side)) * 40, 0, 1) * (Y < LIP + .02)
    split = np.hypot((X + .06) * 1.1, (Y - .02)
                     * .8) < .075 * (1 + lit * .2)
    on = on * (1 - split * (Y < .1))  # a rock it parts around
    over(img, fall, on)
    # the pool: rings going out from where it lands
    d = np.hypot(X * .6, (Y - POOL) * 2.4)
    ring = np.sin(38 * d - 7 * t) * np.exp(-1.4 * d)
    glitter = fog(X * 12, (Y - POOL) * 40 + 1.2 * t, 3)
    pool = blend(rgb(.01, .13, .14), WATER, .5 + .5 * ring)
    light(pool, WHITE, np.clip(glitter - .62, 0, 1) * 3)
    shore = POOL + .05 * np.sin(4 * X) * np.abs(X)
    over(img, pool, (shore - Y) * 50)
    # spray, thicker on the kick; the rainbow lives in it
    mist = fog(X * 3, Y * 4 - .9 * t, 4, .3 * t)
    near = np.exp(-(X / .5) ** 2 - ((Y - POOL - .05) / .2) ** 2)
    over(img, (.95, 1, 1), near * mist * (1.5 + .5 * kick))
    r = np.hypot(X - .25, (Y - POOL) * 1.05)
    for j, c in enumerate(((1, .1, .08), (1, .6, .05), (.2, 1, .2),
                           (.1, .5, 1), (.5, .15, 1))):
        band = np.exp(-((r - .66 + .024 * j) / .014) ** 2)
        over(img, np.float32(c) * .9, band * (Y > POOL) * .5)
    # leaves close to us, in shade
    for s in (-1, 1):
        for k in range(5):
            a = 1.2 + .3 * k + .05 * np.sin(1.3 * t + k)
            x, y = s * 1.04, -.98 + .06 * k
            p = np.array([(np.cos(a) * u * -s, np.sin(a) * u)
                          for u in (0, .3, .62)])
            n = np.array([-np.sin(a) * -s, np.cos(a)]) * .07
            leaf_ = [p[0], p[1] + n, p[2], p[1] - n] + np.array((x, y))
            over(img, (.008, .06 + .02 * k, .02), poly(leaf_))
    return letters(img)
