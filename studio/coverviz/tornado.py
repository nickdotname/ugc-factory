"""A tornado crossing the plains: it comes nearer every bar, and it takes the barn. Our own picture, painted by the code
below (studio/coverviz/scenery.py). The panel shows the code under the rule. (2026-12-23)"""
FILE = 'tornado.py'
TITLE, ARTIST, YEAR = 'Tornado', '', ''
PALETTE = dict(accent=(200, 255, 130), hud=(232, 238, 214))
CELL = (9, 16); GRID = (60, 120)
# ---
# a tornado, a wheat field, a barn; the barn goes on a bar line
import numpy as np
from scenery import sheet, fog, blend, ease, over, light, poly, line
from scenery import dots, rgb
from shade import letters

SICK, DARK = rgb(.62, .66, .22), rgb(.022, .040, .045)
DUST, WHEAT = rgb(.30, .24, .15), rgb(.85, .55, .12)
LAND, CLOUD = -.36, .42                # the horizon, the cloud's floor


def setup(s):
    global S, X, Y, bits, take, planks
    S = s
    X, Y = sheet(s)
    r = np.random.default_rng(s.seed)
    bits, planks = r.random((420, 5)), r.random((46, 6))
    s.spb = s.n / s.fps / (s.beat[-1] - s.beat[0])
    # the bar line where it reaches the barn
    take = np.round(
        (s.beat[0] + .58 * (s.beat[-1] - s.beat[0])) / 4) * 4


def funnel(y, t, u):
    # where its middle is at height y, and how wide: a leaning rope
    h = np.clip((y - LAND) / (CLOUD - LAND), 0, 1.3)
    foot = -.62 + 1.02 * u
    mid = foot + (.10 - .30 * u) * h + .045 * \
                  np.sin(4 * h + 1.7 * t) * h
    mid = mid + .022 * np.sin(9 * h - 3.1 * t)
    wide = .055 + .21 * h ** 1.5 + .55 * np.clip(h - .72, 0, 1) ** 1.2
    return mid, wide * (.85 + .65 * u), h


def barn(img, x, y, r, turn):
    # red boards, a grey roof; `turn` tips it as it lifts
    c, s = np.cos(turn), np.sin(turn)
    at = lambda *p: [(x + (a * c - b * s) * r, y + (a * s + b * c) * r)
                     for a, b in p]
    over(img, rgb(.50, .045, .025), poly(at((-.5, 0), (.5, 0),
         (.5, .55), (.3, .85), (0, 1), (-.3, .85), (-.5, .55))))
    over(img, rgb(.30, .02, .015), poly(
        at((.5, 0), (.95, .1), (.95, .6), (.5, .55))))
    over(img, rgb(.24, .25, .26), poly(at((0, 1), (.3, .85), (.5, .55),
         (.95, .6), (.78, .9), (.48, 1.04))))
    over(img, rgb(.75, .72, .62), line(
        at((-.5, .55), (-.3, .85), (0, 1), (.3, .85), (.5, .55)), 2))
    door = [(-.2, 0), (.2, 0), (.2, .4), (-.2, .4)]
    over(img, rgb(.75, .72, .62), line(at(*door, door[0]), 1))
    over(img, rgb(.75, .72, .62), line(at(door[0], door[2]), 1))
    over(img, rgb(.75, .72, .62), line(at(door[1], door[3]), 1))


def draw(i):
    t, b, u = i / S.fps, S.beat[i], i / S.n
    kick = S.pulse[i]
    # a green sky with a lid of cloud that turns
    img = blend(SICK, rgb(.10, .17, .13), (Y - LAND) * 1.6)
    mid, wide, h = funnel(Y, t, u)
    lid = fog(X * 1.5 - .20 * t, Y * 4.5, 5, .2 * t)
    lid2 = fog(X * 1.5 - .20 * t + .12, Y * 4.5 + .3, 5, .2 * t)
    low = CLOUD - .16 * \
        np.exp(-((X - mid) / .42) ** 2) + .16 * (lid - .5)
    roll = np.clip(.45 + 3.2 * (lid - lid2), 0, 1.5)
    over(img, blend(DARK, rgb(.17, .22, .18), roll), (Y - low) * 9)
    bolt = np.exp(-1.6 * (b % 8)) * np.exp(-((X - .65) / .35) ** 2)
    light(img, rgb(.7, .8, .75), bolt * lid * (Y > low - .1))
    # rain far off, slanting
    veil = fog(X * 16 + 5 * Y, Y * 1.2 + 2 * t, 2)
    over(img, rgb(.20, .26, .20), (veil - .35)
         * .8 * (X > .3) * (Y > LAND))
    # the field: rows of wheat lying over in the wind
    y = np.maximum(LAND - Y, .002)
    z = .22 / y
    wind = fog(X * z * 1.4 - 2.2 * t, z * 1.2, 3)
    row = np.sin(X * z * 24 + 2.5 * wind)
    ear = fog(X * z * 30, z * 34, 2)
    field = WHEAT * (.10 + .26 * wind + .10 * \
                     row + .34 * ear)[..., None]
    field = blend(field, SICK * .5, (z - 4) / 16)
    over(img, field, (LAND - Y) * 80)
    # the funnel: turning bands of dust, lit from the left
    n = np.clip((X - mid) / wide, -1, 1)
    a = np.arcsin(n)
    spin = fog(a * 1.6 - 3.4 * t * (1.3 - .5 * h.clip(0, 1)),
               Y * 7 + .8 * a - 1.1 * t, 4)
    band = .5 + .5 * np.sin(Y * 46 + 3 * a - 9 * t)
    lit = .20 + .75 * np.clip(-.65 * n + .55 * np.sqrt(1 - n * n), 0, 1)
    tone = blend(DARK * .7, rgb(.34, .33, .25), lit * (.2 + 1.1 * spin))
    tone = tone * (.80 + .25 * band)[..., None]
    edge = np.clip(
        (1 - np.abs(X - mid) / wide + .5 * (spin - .5)) * 7, 0, 1)
    over(img, tone, edge * (Y > LAND - .02) * (Y < low + .05))
    gone = (b - take) * S.spb
    size = .30
    if gone < 0:  # still standing; it creaks
        creak = .02 * np.sin(17 * t) * np.exp(gone)
        barn(img, .40, LAND - .13, size, creak)
    # the skirt of dust where it touches down
    foot = funnel(np.float32(LAND), t, u)[0]
    d = np.hypot((X - foot) / (.26 + .22 * u), (Y - LAND - .02) / .15)
    puff = fog(X * 6 - 1.5 * t, Y * 7 - .8 * t, 4, .8 * t)
    over(img, blend(DUST * .5, DUST * 2, puff),
         (1.15 - d + (puff - .5) * 1.3) * (1.5 + .5 * kick))
    if gone >= 0:  # up it goes, in a spiral
        k = ease(gone / 4.5)
        a = 2.6 * gone + .3
        at, w, _ = funnel(np.float32(LAND + .05 + .75 * k), t, u)
        go = min(1, gone * 1.4)
        x = .40 * (1 - go) + go * (at + (w + .10) * np.cos(a))
        barn(img, x, LAND - .10 + .72 * k,
             size * (1 - .45 * k), 2.3 * gone)
        q = planks[:, 0] * 6.3 + (3 + 3 * planks[:, 1]) * gone
        y = LAND + (.1 + planks[:, 2]) * np.minimum(gone * .4, .8)
        at, w, _ = funnel(y, t, u)
        r = (w + .05 + .22 * planks[:, 3]) * min(1, gone)
        for x0, y0, q0 in zip(
            at + r * np.cos(q) + .4 * max(0, 1 - gone), y, q):
            c, s = .035 * np.cos(q0 * 2), .035 * np.sin(q0 * 2)
            over(img, rgb(.42, .06, .03), line(
                [(x0 - c, y0 - s), (x0 + c, y0 + s)], 2))
    # leaves and dirt going round it all the time
    y = LAND + bits[:, 0] ** 1.5 * .75
    a = bits[:, 1] * 6.3 + (4.5 - 2 * bits[:, 0]) * t
    at, w, _ = funnel(y, t, u)
    x = at + (w + .02 + .20 * bits[:, 2] ** 2) * np.cos(a)
    dots(img, x, y + .03 * np.sin(a), rgb(.03, .03, .02) + DUST
         * (np.sin(a) < 0)[:, None] * 1.5, 1)
    dark = np.sin(a) > .2
    for k in np.where(dark & (bits[:, 3] > .90))[0]:
        over(img, (.02, .02, .015), line(
            [(x[k] - .008, y[k]), (x[k] + .008, y[k] + .006)], 1))
    return letters(img)
