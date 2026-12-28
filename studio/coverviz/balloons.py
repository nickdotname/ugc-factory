"""Hot-air balloons going up at sunrise: each burner fires on its own beat and lights its balloon from inside. Our own
picture, painted by the code below (studio/coverviz/scenery.py). The panel shows the code under the rule. (2026-12-23)"""
FILE = 'balloons.py'
TITLE, ARTIST, YEAR = 'Balloons', '', ''
PALETTE = dict(accent=(255, 150, 110), hud=(255, 236, 224))
CELL = (9, 16); GRID = (60, 120)
# ---
# a morning of balloons: one burner fires on every beat
import numpy as np
from scenery import sheet, fog, blend, over, light, poly, line, rgb
from shade import letters

ROSE, BLUE, SUN = rgb(
    1.1, .50, .40), rgb(.22, .42, .78), rgb(1.6, 1.0, .5)
SILK = [(rgb(.95, .07, .05), rgb(1, .78, .30)),
        (rgb(.02, .33, .60), rgb(.95, .95, .9)),
        (rgb(1, .42, .02), rgb(.45, .03, .20)),
        (rgb(.02, .42, .30), rgb(1, .80, .15)),
        (rgb(.40, .08, .55), rgb(1, .42, .50)),
        (rgb(1, .75, .10), rgb(.90, .16, .08))]


def setup(s):
    global S, X, Y, fleet
    S = s
    X, Y = sheet(s)
    r = np.random.default_rng(s.seed)
    # x, start height, size, how fast it climbs, turn, colours
    fleet = [(-.62, .30, .055, .010, 0, 1), (.10, .42, .05, .008, 1, 5),
             (.80, .12, .065, .014, 2, 4), (-.18, .02, .085, .02, 3, 2),
             (.52, .3, .115, .024, 1, 3), (-.66, -.36, .17, .046, 2, 0),
             (.16, -.78, .30, .078, 0, 5)]
    fleet = [f + (r.random(),) for f in fleet]


def ridge(img, h, rough, seed, tone, mist):
    # a line of hills, with the valley fog lying at its foot
    top = h + rough * (fog(X * 2.2 + seed, 0 * X + seed, 4) - .5)
    down = top - Y
    face = blend(
    tone, blend(
        tone, ROSE, np.full(
            X.shape, .8)), down * mist)
    over(img, face, down * 70)


def balloon(img, x, y, r, colours, turn, fire):
    # the envelope: a ball that narrows to its mouth
    u, v = (X - x) / r, (Y - y) / r
    wide = np.where(v > -.25, np.sqrt(np.clip(1 - v * v, 0, 1)),
                    np.clip(.968 - (-.25 - v) * .80, 0, 1))
    on = (np.abs(u) < wide) & (v > -1.22) & (v < 1)
    if not on.any():
        return
    n = np.clip(u / np.maximum(wide, .01), -1, 1)
    a = np.arcsin(n) + turn
    gore = np.sin(a * 6)
    one, two = colours
    tone = np.where((gore > 0)[..., None], one, two)
    zig = np.abs(v + .05 - .12 * np.abs((a * 6 / np.pi) % 1 - .5)) < .13
    tone = np.where(zig[..., None], two * .5 + one * .5, tone)
    # the sun is low on the right; the burner glows through the silk
    z = np.sqrt(np.clip(1 - n * n, 0, 1))
    lit = .22 + .95 * np.clip(.62 * n + .45 * z + .22 * v, 0, 1)
    seam = 1 - .35 * (np.abs(gore) < .16)
    tone = tone * (lit * seam)[..., None]
    inner = np.exp(-((v + .9) / .75) ** 2) * z
    light(tone, SUN * one * 1.4 + SUN * .15, inner * fire)
    over(img, tone, np.clip((wide - np.abs(u)) * r * 120, 0, 1) * on)
    # ropes, basket, flame
    foot = y - 1.62 * r
    for s in (-1, 1):
        over(img, (.12, .06, .04), line(
            [(x + s * .13 * r, y - 1.2 * r),
             (x + s * .11 * r, foot)], 1))
    basket = [(x - .15 * r, foot), (x + .15 * r, foot),
              (x + .12 * r, foot - .22 * r),
              (x - .12 * r, foot - .22 * r)]
    over(img, rgb(.20, .085, .03), poly(basket))
    if fire > .1:
        w = .07 * r
        over(img,
    SUN * 1.8,
    poly([(x - w,
    foot + .10 * r),
    (x,
    foot + .10 * r + .30 * r * fire),
    (x + w,
     foot + .10 * r)]))


def draw(i):
    t, b = i / S.fps, S.beat[i]
    img = blend(ROSE, BLUE, (Y + .12) * 1.15)
    sun = np.hypot(X - .72, (Y + .06))
    light(img, SUN, .020 / (sun ** 2 + .02) * (.8 + .15 * S.pulse[i]))
    wisp = fog(X * 1.6 - .03 * t, Y * 7, 5)
    over(img, rgb(1.4, .85, .75), (wisp - .55) * 2.6 * (Y > -.1))
    ridge(img, -.12, .22, 3, rgb(.34, .22, .42), 5)
    ridge(img, -.27, .26, 9, rgb(.17, .12, .28), 4)
    q = len(fleet)
    for k, (x, y, r, climb, turn, c, luck) in enumerate(fleet):
        if k == 3:  # hills, then nearer ones
            ridge(img, -.45, .30, 17, rgb(.055, .07, .13), 3)
        if k == 6:
            ridge(img, -.78, .24, 25, rgb(.018, .045, .04), .8)
        rise = climb * t + .010 * r * np.sin(1.1 * t + 6 * luck)
        x = x + .02 * np.sin(.3 * t + 6 * luck) + .10 * r * t * .12
        # its own beat: seven balloons, one after another
        age = (b - k * 3) % q
        fire = np.exp(-1.7 * age) * min(1, age * 9 + .2)
        balloon(
    img,
    x,
    y + rise * 1.1,
    r,
    SILK[c],
    turn + .12 * t,
     fire)
    # birds, far off
    for j in range(7):
        x = -.9 + .055 * t + .045 * j
        y = .53 - .02 * abs(j - 3) + .01 * np.sin(t + j)
        f = .012 * np.sin(8 * t + j)
        over(img, (.10, .06, .12), line(
            [(x - .016, y + f), (x, y), (x + .016, y + f)], 1))
    return letters(img, exposure=.72)
