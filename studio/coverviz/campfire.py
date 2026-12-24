"""A campfire: the flames breathe with the bass, sparks go up on the kick, two people sit across from you. Our own picture,
painted by the code below (studio/coverviz/scenery.py). The panel shows the code under the rule. (2026-12-23)"""
FILE = 'campfire.py'
TITLE, ARTIST, YEAR = 'Campfire', '', ''
PALETTE = dict(accent=(255, 130, 40), hud=(255, 224, 196))
CELL = (9, 16); GRID = (60, 120)
# ---
# a fire in the woods; the kick throws the sparks
import numpy as np
from scenery import sheet, fog, blend, over, light, poly, line
from scenery import dots, rgb
from shade import letters

EMBER, FIRE = rgb(1.2, .10, .01), rgb(1.6, .55, .05)
HOT, NIGHT = rgb(1.8, 1.5, .8), rgb(.004, .010, .032)
BASE = -.52                            # where the fire stands


def setup(s):
    global S, X, Y, stars, trunks, born, luck
    S = s
    X, Y = sheet(s)
    r = np.random.default_rng(s.seed)
    stars = np.where(r.random(X.shape) > .990, r.random(X.shape), 0)
    trunks = r.random((15, 4))
    # each spark leaves on a kick
    hits = np.where((s.pulse[1:] > .6) & (s.pulse[:-1] <= .6))[0]
    hits = np.r_[-30, -12,
        hits] if len(hits) else np.arange(-30, s.n, 15)
    born = np.repeat(hits, 26)
    luck = r.random((len(born), 5))


def woods(img, t, glow):
    # trunks round the clearing, the near ones lit by the fire
    for k, (a, b, c, e) in enumerate(trunks):
        near = k / 15
        x = (a * 2 - 1) * 1.15
        x += np.sign(x) * .16 * near
        w = .02 + .05 * near
        lean = (b - .5) * .12
        u = (X - x - lean * (Y + .4)) / w
        bark = .5 + .5 * fog(X * 30, Y * 5 + k, 3)
        # only the side that faces the fire has light on it
        side = np.clip(.45 - .75 * u * np.sign(x), 0, 1)
        fall = np.exp(-(Y - BASE) * 1.15) * (.15 + .85 * near)
        tone = EMBER * .3 + FIRE * .32
        tone = tone * (side * bark * fall * glow)[..., None]
        on = (np.abs(u) < 1) & (Y > BASE + .28 - .3 * near)
        over(img, tone + NIGHT * .5, on * 1.)


def sitter(img, x, way, glow):
    # somebody on a log, knees up, holding a stick to the fire
    at = lambda *p: [(x + way * a, BASE + .06 + b) for a, b in p]
    body = poly(at((-.13, .10), (-.10, .33), (0, .39), (.07, .31),
                   (.05, .14), (.19, .23), (.23, .21), (.19, -.04),
                   (.27, -.05), (.27, -.08), (.13, -.08), (.12, .07),
                   (-.02, .03)))
    a = np.linspace(0, 6.3, 14)
    head = poly(np.stack([x + way * .005 + .062 * np.cos(a),
                          BASE + .515 + .072 * np.sin(a)], -1))
    m = np.maximum(body, head)
    over(img, rgb(.012, .008, .014), m)
    rim = np.clip(m - np.roll(m, 3 * way, 1), 0, 1)
    light(img, FIRE, rim * .55 * glow)
    arm = at((-.02, .28), (.12, .19), (.22, .24))
    over(img, rgb(.10, .03, .012), line(arm, 5))
    tip = at((.22, .24), (.50, .20))
    over(img, rgb(.20, .09, .03), line(tip, 1))
    d = np.hypot(X - tip[1][0], Y - tip[1][1])
    over(img, rgb(1, .85, .65) * glow, d < .026)


def draw(i):
    t = i / S.fps
    kick, bass = S.pulse[i], S.bass[i]
    glow = .85 + .25 * bass + .08 * np.sin(5 * t) * np.sin(3.1 * t)
    img = blend(rgb(.02, .035, .09), NIGHT, (Y + .2) * 1.2)
    way = np.exp(-((Y - .55 - .4 * X) / .22) ** 2)
    light(img, (.09, .08, .16), way * fog(X * 6, Y * 6, 4))
    light(img, (.9, .95, 1.1), stars ** 3 * (.7 + .3 * np.sin(
        2 * t + 60 * stars)))
    woods(img, t, glow)
    # the ground, lit in a ring
    d = np.hypot(X, (Y - BASE + .05) * 2.6)
    earth = fog(X * 12, Y * 34, 4)
    soil = FIRE * .55 * (np.exp(-2.1 * d) * earth * glow)[..., None]
    over(img, soil + NIGHT * .4, (BASE + .1 - .06 * X * X - Y) * 40)
    light(img, EMBER * .6, np.exp(-3.4 * np.hypot(X, Y - BASE - .2))
          * glow)
    sitter(img, -.66, 1, glow)
    sitter(img, .68, -1, glow)
    # the logs, burning from inside
    for a, b in (((-.27, -.06), (.17, .09)), ((.28, -.07), (-.16, .10)),
                 ((-.10, -.11), (.13, .13))):
        p = [(a[0], BASE + a[1]), (b[0], BASE + b[1])]
        over(img, rgb(.07, .028, .015), line(p, 11))
        crack = fog(X * 28, Y * 28 - .5 * t, 2) > .56
        light(img, EMBER, line(p, 7) * crack * glow * 1.2)
    # the flames: noise that rises, pinched to a point
    y = (Y - BASE + .02) / (.72 + .26 * bass + .10 * kick)
    pull = fog(X * 3.2, Y * 2.2 - 2.1 * t, 3, .4 * t) - .5
    x = X + pull * .42 * np.clip(y, 0, 1.4)
    wide = .25 * np.sqrt(np.clip(y * 5, 0, 1)) * np.clip(1.08 - y, 0, 1)
    tongue = fog(x * 11, Y * 3.6 - 3.4 * t, 3, .3 * t)
    heat = (1 - np.abs(x) / np.maximum(wide, .004)) * 1.1
    heat = np.clip(heat + (tongue - .62) * 1.7, 0, 1) * (y > 0)
    flame = blend(EMBER, FIRE, heat * 2.2)
    flame = blend(flame, HOT, heat * 2 - .75 - .5 * y)
    over(img, flame, heat * 3)
    # sparks: up, sideways, out
    age = (i - born) / S.fps
    on = (age > 0) & (age < 1 + 1.6 * luck[:, 0])
    a, q = age[on], luck[on]
    sx = (q[:, 1] - .5) * .2 + (q[:, 2] - .5) * .55 * a
    sx = sx + .05 * np.sin(5 * a + 20 * q[:, 3])
    sy = BASE + .25 + (.45 + .5 * q[:, 4]) * a - .06 * a * a
    fade = np.clip(1.2 - a / (1 + 1.6 * q[:, 0]), 0, 1)[:, None]
    dots(img, sx, sy, FIRE * 1.3 * fade, 2)
    return letters(img)
