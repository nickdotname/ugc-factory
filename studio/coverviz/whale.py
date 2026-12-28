"""Under a small boat, something the size of a street goes by. Our own picture, painted by the code below
(studio/coverviz/scenery.py). The panel shows the code under the rule. (2026-12-23)"""
FILE = 'whale.py'
TITLE, ARTIST, YEAR = 'Whale', '', ''
PALETTE = dict(accent=(110, 210, 255), hud=(206, 232, 246))
CELL = (9, 16); GRID = (60, 120)
# ---
# a boat, and what is under it
import numpy as np
from scenery import sheet, fog, blend, ease, over, light, poly
from scenery import dots, rgb
from shade import letters

TOP, DEEP = rgb(.10, .55, .68), rgb(.002, .02, .075)
BACK, BELLY = rgb(.022, .06, .11), rgb(.36, .52, .56)
SKIN = .5                             # the height of the surface
LONG = 1.25                           # half the whale


def setup(s):
    global S, X, Y, dust
    S = s
    X, Y = sheet(s)
    dust = np.random.default_rng(s.seed).random((260, 4))


def body(u):
    # half its thickness from nose (u = -1) to tail (u = 1)
    u = np.clip(u, -1, 1)
    head = np.sqrt(np.clip(1 - ((u + .35) / .65) ** 2, 0, 1))
    tail = np.clip((1 - u) / 1.35, 0, 1) ** 1.35
    return .31 * np.where(u < -.35, head, tail) + .016 * (np.abs(u) < 1)


def spine(u, b):
    # one slow stroke of the tail every two bars
    return .10 * (u + 1) ** 2 * np.sin(np.pi * b / 4 - 1.6 * u) * .55


def whale(img, cx, cy, b, t):
    u = (X - cx) / LONG
    mid = cy + spine(u, b) + .05 * u
    h = body(u)
    n = (Y - mid) / np.maximum(h, .004)           # -1 belly .. 1 back
    on = np.clip((1 - np.abs(n)) * h * 90, 0, 1) * (np.abs(u) < 1)
    # the flukes, seen a little from above, then the body
    x, y = cx + LONG * .93, cy + spine(.93, b) + .046
    lift = np.cos(np.pi * b / 4 - 1.5)
    for s in (-1, 1):
        fin = [(x - .06, y), (x + .10, y + s * .10 + .05 * lift),
               (x + .27, y + s * .19 + .09 * lift), (x + .17, y + .01)]
        over(img, BACK * (1.7 if s > 0 else 1), poly(fin))
    # light from above in moving nets, folds along the throat
    net = np.abs(fog(X * 6 + .5 * t, Y * 6, 2, .5 * t) - .5)
    net = np.clip(1 - net * 9, 0, 1) * np.clip(n * 1.3, 0, 1)
    throat = (u < -.12) & (n < -.12)
    fold = .62 + .38 * np.sin((n + .15 * u) * 34)
    pale = ease((-.05 - n) * 3) * np.clip(1.15 - .5 * (u + 1), 0, 1)
    tone = blend(BACK, BELLY * .55, pale)
    tone = np.where(throat[..., None], tone * fold[..., None], tone)
    light(tone, (.05, .15, .2), np.clip(n, 0, 1) ** 1.5 * 1.1)
    light(tone, (.3, .75, .8), net * .8)
    spots = fog(X * 22 - cx * 22, Y * 22, 2)
    light(tone, (.1, .2, .24), (spots > .72) * (n > -.2) * .8)
    over(img, tone, on)
    mouth = np.abs(n + .12 - .5 * (u + .62) ** 2) < .035
    over(img, (.004, .012, .03), mouth * on * (u < -.5))
    e = np.hypot(X - cx + .60 * LONG, (Y - cy - spine(-.6, b) + .062))
    over(img, (.6, .8, .85), (e < .022) * on)
    over(img, (0, .005, .02), (e < .013) * on)
    # the near flipper, sculling
    a = -1.0 + .3 * np.sin(np.pi * b / 4)
    x, y = cx - .33 * LONG, cy - .13
    r = lambda p, q: (x + p * np.cos(a) - q * np.sin(a),
                      y + p * np.sin(a) + q * np.cos(a))
    f = poly([r(0, .07), r(.24, .06), r(.46, -.01),
             r(.22, -.06), r(0, -.05)])
    over(img, blend(BACK * 1.5, BELLY * .6, (y - Y) * 2), f)


def boat(img, t, lift):
    x, y = .05, SKIN + .012 * np.sin(1.3 * t) + lift
    lean = .05 * np.sin(t) + lift * 1.6
    at = lambda *p: [(x + a, y + b + a * lean) for a, b in p]
    over(img, (.32, .12, .05), poly(
        at((-.15, .06), (.15, .06), (.1, -.05), (-.1, -.05))))
    over(img, (.02, .015, .02), poly(
        at((-.04, .06), (.03, .06), (.02, .15), (-.03, .15))))
    d = np.hypot(X - x + .005, Y - y - .175)
    over(img, (.02, .015, .02), d < .024)
    lamp = np.hypot(X - x - .11, Y - y - .1)
    light(img, (1.5, .8, .25), .004 / (lamp ** 2 + .003))


def draw(i):
    t, b, u = i / S.fps, S.beat[i], i / S.n
    img = blend(TOP, DEEP, (np.maximum(SKIN - Y, 0) / 1.25) ** .62)
    # shafts of light, leaning, sliding
    ray = fog((X + .35 * (Y - SKIN)) * 7 + .15 * t, .1 * t, 3)
    light(img, (.12, .42, .46), np.clip(ray - .45, 0, 1) * 2
          * np.exp((Y - SKIN) * 1.7) * (.8 + .3 * S.pulse[i]))
    dim = ease(1 - abs(u - .5) * 2.2)            # it takes the light
    cx = 1.3 - 2.85 * u                          # half in already
    cy = -.2 + .1 * np.sin(np.pi * u)
    whale(img, cx, cy, b, t)
    # the air over the water, and the line where they meet
    wave = SKIN + .010 * np.sin(9 * X + 1.7 * t) + .006 * np.sin(
        23 * X - 2.6 * t) + np.exp(
            -((X - cx * .4) / .5) ** 2) * .02 * dim
    air = blend(rgb(.62, .30, .26),
                rgb(.13, .10, .27), (Y - SKIN) * 2.6)
    over(img, air, (Y - wave) * 90)
    over(img, (.85, .95, .9), 1 - np.abs(Y - wave) * 95)
    boat(img, t, .03 * dim)
    # specks in the water, pushed aside as it passes
    x = (dust[:, 0] * 2.2 - .02 * t - .06 * u) % 2.2 - 1.1
    y = dust[:, 1] * 1.35 - .88 + .02 * np.sin(t + 9 * dust[:, 2])
    dots(img, x, y, rgb(.2, .42, .46) * (.4 + dust[:, 3:]))
    return letters(img)
