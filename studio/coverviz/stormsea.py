"""A fishing boat in a storm: walls of water, rain, and one lightning strike a bar. Our own picture, painted by the code
below (studio/coverviz/scenery.py). The panel shows the code under the rule. (2026-12-23)"""
FILE = 'storm.py'
TITLE, ARTIST, YEAR = 'Storm at Sea', '', ''
PALETTE = dict(accent=(120, 230, 220), hud=(206, 224, 232))
CELL = (9, 16); GRID = (60, 120)
# ---
# a small boat, a big sea, one strike a bar
import numpy as np
from scenery import sheet, fog, blend, over, light, poly, line
from scenery import dots, rgb
from shade import letters

DEEP, GREEN = rgb(.002, .02, .035), rgb(.03, .34, .32)
FOAM, LAMP = rgb(.75, .95, .95), rgb(1.6, .8, .25)


def setup(s):
    global S, X, Y, drops
    S = s
    X, Y = sheet(s)
    drops = np.random.default_rng(s.seed).random((420, 3))


def crest(x, k, t):
    # the top edge of wave k: far ones small, near ones tall
    big = .02 + .021 * k
    w = 7.5 - .55 * k
    y = np.sin(w * x + k * 2.4 + (.9 + .05 * k) * t)
    y = y + .45 * np.sin(1.9 * w * x - k - 1.3 * t)
    return .16 - .085 * k + big * S.swell * (y - .25 * y * y)


def bolt(img, bar, age):
    r = np.random.default_rng(int(bar) + 40)
    x, y, pts = r.uniform(-.7, .7), .9, []
    while y > .05:
        pts.append((x, y))
        x, y = x + r.uniform(-.09, .09), y - r.uniform(.03, .1)
    m = line(pts, 2) * np.exp(-2.2 * age)
    light(img, (2.2, 2.4, 3), m)
    fork = pts[len(pts) // 3:len(pts) // 3 + 5]
    fork = [(a + .05 * j, b - .02 * j) for j, (a, b) in enumerate(fork)]
    light(img, (1, 1.2, 1.7), line(fork, 1) * np.exp(-3 * age))
    return pts[0][0]


def boat(img, t):
    # it sits on wave 5 and leans with the water under it
    x = -.12 + .1 * np.sin(.5 * t)
    y = crest(x, 5, t) + .065
    lean = np.arctan2(crest(x + .2, 5, t) - crest(x - .2, 5, t), .4)
    c, s = np.cos(lean * .7) * 1.35, np.sin(lean * .7) * 1.35
    at = lambda *p: [(x + a * c - b * s, y + a * s + b * c)
                      for a, b in p]
    hull = poly(at((-.27, .1), (.31, .14), (.2, -.07), (-.2, -.07)))
    over(img, (.42, .05, .035), hull)
    over(img, (.8, .78, .7), line(at((-.27, .1), (.31, .14)), 3))
    house = poly(at((-.16, .1), (.03, .1), (.0, .27), (-.14, .27)))
    over(img, (.62, .66, .66), house)
    over(img, LAMP, poly(at((-.12, .17), (-.02, .17), (-.03, .24),
                            (-.12, .24))))
    over(img, (.3, .26, .22), line(at((.1, .1), (.08, .47)), 2))
    top = at((.08, .47))[0]
    d = np.hypot(X - top[0], Y - top[1])
    light(img, LAMP, .0028 / (d * d + .0022) * (.6 + .4 * S.k))


def draw(i):
    t = i / S.fps
    S.k = S.pulse[i]
    S.swell = 1.1 + .35 * S.bass[i]
    bar, age = S.beat[i] // 4, S.beat[i] % 4
    # clouds, lit from inside when it strikes, then dark again
    c = fog(X * 3 + .25 * t, Y * 5 - .1 * t, 5, .15 * t)
    img = blend(rgb(.012, .02, .035), rgb(.13, .17, .21), c * c * 1.5)
    x0 = bolt(img, bar, age)
    flash = np.exp(-1.5 * age) * np.exp(-2.2 * (X - x0) ** 2)
    light(img, (.35, .42, .6), flash * c * c)
    # the sea, one wave behind another; the boat between two of them
    for k in range(10):
        y = crest(X, k, t)
        under = y - Y
        thin = np.exp(-under / (.035 + .012 * k))
        streak = fog(X * (9 - .4 * k) + .6 * t, under * 22 + k, 3)
        body = blend(DEEP, GREEN * (.5 + .08 * k),
                     thin * .9 + .25 * streak)
        light(body, (.12, .18, .24), flash * .7 * (.3 + thin))
        lace = (streak > .52 + under * (5 - .3 * k)) & (under < .16)
        body[lace] = FOAM * (.35 + .06 * k)
        over(img, body, under * 90)
        if k == 5:
            boat(img, t)
    # rain on the wind
    x = (drops[:, 0] * 2.6 - 1.3 - t * .9 * \
         (.7 + drops[:, 2])) % 2.6 - 1.3
    y = (drops[:, 1] - t * 1.9 * (.7 + drops[:, 2])) % 1 * 1.8 - .9
    for j in range(3):
        dots(img, x + .008 * j, y + .02 * j, (.22, .3, .34))
    return letters(img)
