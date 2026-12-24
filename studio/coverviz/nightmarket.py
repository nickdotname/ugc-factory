"""Walking through a night market: lanterns overhead, stalls both sides, steam, people. Our own picture, painted by the code
below (studio/coverviz/scenery.py). The panel shows the code under the rule. (2026-12-23)"""
FILE = 'night_market.py'
TITLE, ARTIST, YEAR = 'Night Market', '', ''
PALETTE = dict(accent=(255, 120, 60), hud=(255, 226, 200))
CELL = (9, 16); GRID = (60, 120)
# ---
# a street of stalls: one lantern a beat goes over your head
import numpy as np
from scenery import sheet, fog, over, light, poly, line, person
from scenery import near, rgb
from shade import letters

RED, GOLD = rgb(1.5, .12, .04), rgb(1.5, .75, .2)
CLOTH = [rgb(.75, .05, .05), rgb(.03, .38, .36), rgb(.8, .38, .03),
         rgb(.1, .14, .55), rgb(.5, .05, .3)]
CREAM = rgb(.85, .75, .55)
GAP, EYE = 2.0, 1.55  # metres: stall to stall, your eyes


def setup(s):
    global S, X, Y, luck
    S = s
    X, Y = sheet(s)
    luck = np.random.default_rng(s.seed).random((400, 6))


def at(x, y, z):
    # a point in the street -> the picture
    return x / z * 1.15 + S.sway, (y - EYE) / z * 1.15 + .02


def stall(img, k, z, side, fade):
    a, b = max(z, .35), z + GAP * .86
    q = luck[int(k) * 2 % 400 + (side > 0)]
    edge, far = side * 1.55, side * 3.2
    quad = lambda x, y0, y1: [at(x, y0, a), at(x, y1, a),
                              at(x, y1, b), at(x, y0, b)]
    # the lit inside, then the counter and what is on it
    over(img, GOLD * (.22 + .3 * q[0]) * \
         fade, poly(quad(far * .8, .6, 2.5)))
    over(img, GOLD * .10 * fade, poly(quad(edge, 0, .95)))
    c = CLOTH[int(q[1] * 5)]
    over(img, c * .5 * fade, poly(quad(edge, .25, .95)))
    for j in range(6):
        u = a + (b - a) * (j + .5) / 6
        x, y = at(edge * 1.08, 1.02, u)
        r = .11 / u
        got = near(img, x, y, r)
        if got is None or r < .012:
            continue
        part, v, w = got
        shade = np.clip(1 - .6 * np.hypot(v + .3, w - .4), .15, 1)
        tone = CLOTH[(j + int(q[2] * 9)) % 5] * 2 * fade
        over(part, tone * shade[..., None], (1.15 - np.hypot(v, w)) * 4)
    # the awning, striped, sloping out over the street
    for j in range(8):
        u, v = a + (b - a) * j / 8, a + (b - a) * (j + 1) / 8
        roof = [at(edge * .86, 2.15, u), at(far, 2.9, u),
                at(far, 2.9, v), at(edge * .86, 2.15, v)]
        over(img, (c if j % 2 else CREAM) * .8 * fade, poly(roof))


def lantern(img, z, x, k, swing):
    x, y = at(x + .08 * swing, 2.75, z)
    r = .24 / z * 1.15
    got = near(img, x, y, r, 6)
    if got is None:
        return
    part, u, v = got
    d = np.hypot(u, v / .85)
    hot = 1 + .5 * S.k
    rib = .75 + .25 * np.cos(9 * np.arcsin(np.clip(u, -1, 1)))
    tone = (GOLD if k % 3 == 0 else RED) * hot
    over(part, tone * (rib * (1.25 - .7 * d))[..., None],
         (1 - d) * 5)
    light(part, tone, .10 / (d * d + .7) * np.clip(6 - d, 0, 1))


def draw(i):
    t, b = i / S.fps, S.beat[i] - S.beat[0]
    S.k = S.pulse[i]
    S.sway = .02 * np.sin(b * np.pi / 2)
    here = b * GAP / 2 + .3
    img = np.zeros(X.shape + (3,), np.float32) + rgb(.012, .008, .03)
    glow = np.exp(-((X - S.sway) ** 2 + (Y - .05) ** 2) * 7)
    light(img, (.9, .32, .1), glow * .8)
    # wet ground, with the lights lying in it
    depth = EYE * 1.15 / np.maximum(.02 - Y, .01)
    wet = fog((X - S.sway) * depth * 1.5, (depth + here) * 1.2, 3)
    fade = np.exp(-depth / 11)
    lamp = np.cos((depth + here) * np.pi / GAP * 2) * .5 + .5
    side = np.exp(-(np.abs((X - S.sway) * depth / 1.15) - .75) ** 2 * 3)
    floor = rgb(.05, .03, .05) * (.4 + wet)[..., None]
    light(floor, RED * .5, wet ** 2 * lamp * side)
    light(floor, GOLD * .18, wet ** 3)
    over(img, floor, (Y < .02) * (.25 + fade))
    first = int(here // GAP)
    for k in range(first + 8, first - 1, -1):    # far to near
        z = k * GAP - here
        fade = np.exp(-max(z, 0) / 9)
        if z > -GAP * .7:
            stall(img, k, z + .02, -1, fade)
            stall(img, k + 50, z + .02, 1, fade)
        for j in (0, 1):                         # people, both ways
            q = luck[(k * 2 + j) % 400]
            u = z + q[3] * GAP + (q[4] - .5) * 1.2 * np.sin(.5 * t + k)
            if u > 1.5:
                x, foot = at((q[5] - .5) * 2.1, 0, u)
                p = person(x, foot, 1.75 / u * 1.15, 5 * t + 9 * q[0])
                over(img, CLOTH[int(q[1] * 5)] * .10 + .008, p)
                rim = p * (1 - np.roll(p, 1 if x > 0 else -1, 1))
                light(img, GOLD, rim * .5 * np.exp(-u / 7))
        for j in (1, 0):
            u = z + j * GAP / 2 + .5
            if u > .6:
                over(img, (.1, .06, .05), line(
                    [at(-1.7, 3.1, u), at(0, 2.95, u),
                     at(1.7, 3.1, u)], 1))
                for x in (-.95, 0, .95):
                    lantern(img, u, x, k + j, np.sin(1.4 * t + k + x))
    # steam from the left, drifting across
    s = fog(X * 3 - .3 * t, Y * 3 - .6 * t, 4, .2 * t)
    warm = np.exp(-((X + .55) / .4) ** 2 - ((Y - .05) / .5) ** 2)
    over(img, (.6, .36, .22), np.clip(s - .45, 0, 1) * warm * 1.3)
    return letters(img)
