"""A snow globe somebody keeps shaking: every other bar the snow goes up, and settles on the little house. Our own picture,
painted by the code below (studio/coverviz/scenery.py). The panel shows the code under the rule. (2026-12-23)"""
FILE = 'snow_globe.py'
TITLE, ARTIST, YEAR = 'Snow Globe', '', ''
PALETTE = dict(accent=(255, 206, 120), hud=(244, 236, 226))
CELL = (9, 16); GRID = (60, 120)
# ---
# a snow globe: shaken every other bar, then it settles
import numpy as np
from scenery import sheet, fog, blend, ease, over, light, poly
from scenery import dots, rgb
from shade import letters

NIGHT, DUSK = rgb(.012, .03, .12), rgb(.10, .22, .48)
SNOW, LAMP = rgb(.72, .82, 1.0), rgb(1.7, .85, .22)
WOOD, PINE = rgb(.30, .085, .03), rgb(.015, .13, .07)
BIG, MID = .70, .03                    # the ball, and its height


def setup(s):
    global S, X, Y, flakes, lamps, d
    S = s
    X, Y = sheet(s)
    r = np.random.default_rng(s.seed)
    flakes, lamps = r.random((900, 6)), r.random((26, 5))
    d = np.hypot(X, Y - MID) / BIG


def room(t):
    # out of focus behind it: the lights of a tree
    img = blend(rgb(.05, .012, .008), rgb(.014, .004, .01), Y + .5)
    for k, (a, b, c, e, f) in enumerate(lamps):
        x, y, r = a * 2.2 - 1.1, b * 1.9 - .75, .05 + .06 * c
        tone = (
    (1, .5, .1), (1, .1, .06), (.1, .7, .3), (.2, .4, 1))[
        k %
         4]
        blink = .5 + .5 * np.sin(1.3 * t + 9 * e)
        q = np.hypot(X - x, Y - y) / r
        ring = np.clip((1 - q) * 6, 0, 1) * (.55 + .45 * q ** 3)
        light(img, tone, ring * (.12 + .4 * blink))
    return img


def pine(img, x, y, h, lit):
    for j in range(4):
        w, a = h * (.42 - .085 * j), y + h * (.12 + .2 * j)
        over(img, PINE * (1 + .4 * j) * lit, poly(
            [(x - w, a), (x + w, a), (x, a + h * .36)]))
        over(img, SNOW * .8 * lit, poly(
            [(x - w * .52, a + h * .15), (x, a + h * .36),
             (x + w * .1, a + h * .2), (x - w * .2, a + h * .19)]))


def draw(i):
    t, b, kick = i / S.fps, S.beat[i], S.pulse[i]
    since = (b % 8) / 2                       # beats since the shake
    jolt = np.exp(-2.4 * since) * np.sin(b * np.pi * 4) * .02
    img = room(t)
    # the world inside: a night sky, hills, a house, trees
    inside = d < 1
    sky = blend(DUSK, NIGHT, (Y + .25) * 1.5)
    moon = np.hypot(X - .30, Y - .42)
    light(sky, (.9, .9, .75), (moon < .075) + .012 / (moon ** 2 + .03))
    hill = -.17 + .07 * np.sin(4 * X + 1) + .03 * np.sin(9 * X)
    over(sky, SNOW * .20, (hill - Y) * 60)
    for x, y, h in ((-.5, -.22, .34), (-.36, -.24, .48),
                    (.40, -.24, .44), (.54, -.22, .30)):
        pine(sky, x, y, h, .8)
    ground = -.27 + .035 * np.sin(5 * X + 2)
    over(sky, blend(SNOW * .75, SNOW * .22, (ground - Y) * 3),
         (ground - Y) * 60)
    house(sky, t, kick)
    # snow: thrown up by the shake, turning, coming down slowly
    up = ease(since / .5) * np.clip(1.25 - since / 3.4, 0, 1)
    a = flakes[:, 0] * 2 * np.pi + (1.5 + 2 * flakes[:, 1]) * (
        1 - np.exp(-since)) * 2 + .3 * t
    r = np.sqrt(flakes[:, 2]) * BIG * .96
    fall = (flakes[:, 3] + .10 * t) % 1
    x = r * np.cos(a) * (.6 + .4 * up)
    y = MID + r * np.sin(a) * up + (1 - up) * (.62 - 1.05 * fall)
    ok = (np.hypot(x, y - MID) < BIG * .97) & (y > -.33)
    size = flakes[:, 4] > .8
    for big in (0, 1):
        k = ok & (size == big)
        dots(sky, x[k], y[k] + jolt, SNOW * (.7 + .9 * big), 1 + big)
    # the glass: darker at the edge, a window shining on it
    n = np.sqrt(np.clip(1 - d * d, 0, 1))
    sky *= (.35 + .65 * np.clip(n * 1.7, 0, 1))[..., None]
    light(sky, (.25, .42, .7), (1 - n) ** 3 * .55)
    u, v = X + .36, Y - MID - .36
    pane = (np.abs(u + v * .4) < .10) & (np.abs(v - u * .5) < .13)
    pane &= (np.abs(u + v * .4) > .012) & (np.abs(v - u * .5) > .012)
    light(sky, (.8, .75, .7), pane * .38)
    light(sky, (1.4, 1.2, 1), np.exp(-((d - .93) / .03) ** 2) *
          np.clip(-X - Y * .2, 0, 1) * .8)
    over(img, np.roll(sky, int(round(jolt * 120)), 1),
         np.clip((1 - d) * 60, 0, 1))
    base(img, kick)
    return letters(img)


def house(sky, t, kick):
    wall = poly([(-.17, -.3), (.19, -.3), (.19, -.06), (-.17, -.06)])
    grain = .75 + .25 * np.sin(Y * 160)
    over(sky, rgb(.34, .10, .05) * grain[..., None], wall)
    over(sky, SNOW, poly([(-.25, -.08), (.27, -.08), (.14, .14),
                          (-.12, .14)]))
    over(sky, SNOW * .35, poly([(-.25, -.08), (.27, -.08), (.25, -.055),
                                (-.23, -.055)]))
    over(sky, rgb(.25, .07, .04), poly(
        [(.07, .09), (.13, .09), (.13, .22), (.07, .22)]))
    glow = 1 + .5 * kick
    for x in (-.10, .10):
        over(sky, LAMP * glow, (np.abs(X - x) < .04)
             & (np.abs(Y + .16) < .04))
    over(sky, rgb(.08, .03, .02), (np.abs(X - .005) < .032) & (Y < -.15)
         & (Y > -.3))
    p = np.hypot(X - .01, (Y + .33) * 2.2)
    light(sky, LAMP, .010 / (p * p + .03) * glow)
    puff = fog(X * 9 - .4 * t, Y * 7 - .8 * t, 3)
    path = np.exp(-((X - .10 - .25 * (Y - .22) ** 2) / .04) ** 2)
    over(sky, (.5, .55, .7), path * puff * (Y > .22) * (Y < .55))


def base(img, kick):
    # turned wood, a brass plate, its shadow on the table
    y = Y + .60
    w = .50 + .07 * np.clip(-y / .2, 0, 1) + .02 * np.sin(y * 60)
    x = X / w
    face = np.sqrt(np.clip(1 - x * x, 0, 1))
    on = (np.abs(x) < 1) & (y < .06 - .05 * x * x) & (y > -.21)
    grain = .7 + .5 * fog(X * 3, Y * 40, 2)
    lit = .12 + 1.1 * np.clip(.7 * face - .5 * x, 0, 1) ** 1.5
    table = Y < -.72
    img[table] = (rgb(.09, .03, .018) * \
                  (.6 + fog(X * 2, Y * 30, 3))[..., None] )[table]
    over(img, WOOD * (lit * grain)[..., None] * 1.5, on * 1.)
    plate = (np.abs(X) < .15) & (np.abs(y + .08) < .042)
    over(img, LAMP * (.35 + .3 * face * (1 + kick))
         [..., None], plate * 1.)
