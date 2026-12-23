"""A countdown and a launch: a rocket on its pad at dusk, one number a beat, and the engines light on the bar line where the
count runs out. The smoke rolls over the pad, the tower drops away, the sky goes from dusk to black. Our own rocket (no real
vehicle, no agency's marks), drawn by the code below. The panel shows the code under the rule.

Built 2026-12-22: the oldest way there is to make somebody wait for one moment.
"""
FILE = 'launch.py'
TITLE, ARTIST, YEAR = 'Liftoff', '', ''
PALETTE = dict(accent=(255, 140, 50), hud=(236, 232, 240))
CELL = (9, 16); GRID = (60, 120)
INK = 1.0
# ---
# ten thousand letters, one countdown, one rocket
import cv2
import numpy as np
from ink import mix, noise
from shade import letters

WHITE, RED = np.float32([.86, .88, .95]), np.float32([1.5, .05, .03])
FIRE, HOT = np.float32([1, .30, .02]), np.float32([1, .92, .62])
GROUND = 8.                       # the pad, below the middle


def setup(s):
    global S, X, Y, go, puffs, stars
    S = s
    # one unit is a metre; six samples a letter, all square again
    y, x = np.mgrid[0:s.R * 3, 0:s.C * 2].astype(np.float32)
    X, Y = (x - s.C) * .1, (y - s.R * 1.5) * .1 * 16 / 13.5
    # the count runs out on a bar line, about half way through
    first, last = np.ceil(s.beat[0]), s.beat[-1]
    go = np.round((first + .47 * (last - first)) / 4) * 4
    r = np.random.default_rng(s.seed)
    puffs = r.random((230, 6))
    stars = r.random(X.shape) > .994


def rocket(img, cy, heat):
    # a tank, a nose, two boosters, fins: round, so lit like pipes
    y = Y - cy
    def pipe(cx, r, top, foot, paint):
        nose = np.clip((y - top) / (r * 3.2), 0, 1)
        wide = r * np.sqrt(np.clip(1 - (1 - nose) ** 2, 0, 1))
        n = (X - cx) / np.maximum(wide, .01)
        on = (np.abs(n) < 1) & (y > top) & (y < foot)
        face = np.sqrt(np.clip(1 - n * n, 0, 1))
        lit = .10 + 1.1 * np.clip(.75 * face - .62 * n, 0, 1) ** 1.3
        warm = heat * np.clip((y - foot + 5) / 5, 0, 1) ** 2
        img[on] = (paint * lit[..., None] + FIRE * warm[..., None])[on]
    fin = (y > 3.2) & (y < 6.6) & (np.abs(X) < 1.2 + (y - 3.2) * .95)
    img[fin] = RED * (.25 + .5 * (X[fin] < 0))[:, None]
    band = (np.abs(y - 1.6) < .5) | (np.abs(y + 3.6) < .28)
    body = np.where((band | (y < -6.1))[..., None], RED, WHITE)
    pipe(0, 1.35, -9.2, 5.6, body)
    for side in (-1, 1):
        cap = np.where((y < -.6)[..., None], RED, WHITE)
        pipe(side * 2.05, .74, -2.6, 6.2, cap)
    port = np.hypot(X, y + 5) < .5
    img[port] = (.25, .9, 1.)


def tower(img, base):
    # the gantry beside it: posts, floors, braces, one red lamp
    y = Y - base
    w = np.abs(X - 6.2)
    near = (w < 1.5) & (y < 0) & (y > -17)
    f = np.abs(y) % 2.4
    brace = np.abs(f - (X - 4.7) * .8) < .16
    steel = near & ((w > 1.25) | (f < .28) | brace)
    img[steel] = np.float32([.50, .30, .34])
    for level in (-13.4, -7.5):                 # arms, until it goes
        reach = 4.7 - 3.4 * np.clip((go - S.b + .1) * 2, 0, 1)
        arm = (X > reach) & (X < 5) & (np.abs(y - level) < .22)
        img[arm] = (.6, .38, .36)
    lamp = np.hypot(X - 6.2, y + 17.3) < .4
    img[lamp] = RED * (2 if S.b % 1 < .4 else .3)


def smoke(img, t, base, cy, rise):
    # it rolls out along the ground, and the rest is the trail
    for k, (a, b, c, d, e, f) in enumerate(puffs):
        born = 3.6 * a ** 1.2
        age = t - born
        if age <= 0:
            continue
        side = 1 if b > .5 else -1
        x = side * (1 + (3 + 9 * c) * (1 - np.exp(-age * .9)))
        y = base - .4 - 3.4 * d * min(age, 1.6)
        r = .8 + (1.6 + 1.5 * e) * (1 - np.exp(-age * 1.1))
        if k % 3 == 0:                          # left behind on the way
            x = (b - .5) * 2.2 * (1 + age)
            y = base - min(rise, 6 * born ** 2) * f
            r = .7 + .8 * min(age, 2)
        n0, n1 = (X - x) / r, (Y - y) / r
        z = 1 - n0 * n0 - n1 * n1
        on = z > 0
        if not on.any():
            continue
        z = np.sqrt(z[on])
        top = np.clip(-.45 * n0[on] - .6 * n1[on] + .5 * z, 0, 1)
        glow = np.exp(-np.hypot(x, y - cy - 7) / 4.5)
        tone = np.float32([.50, .42, .62]) * (.18 + top)[:, None]
        tone += FIRE * (glow * (.4 + n1[on] * .3 + z))[:, None] * 1.5
        thick = np.clip(z * 2.2, 0, 1)[:, None] * min(1, age * 4)
        img[on] = img[on] * (1 - thick) + tone * thick


def draw(i):
    S.b = b = S.beat[i]
    t = i / S.fps - np.searchsorted(S.beat, go) / S.fps
    up = max(0., t)
    rise = 1.15 * up ** 2.35                    # metres off the pad
    # the camera lets it climb, then goes with it
    cam = max(0., rise - 2 * (1 - np.exp(-rise / 6)))
    leave = np.clip((i - S.n + 40) / 40, 0, 1)   # and lets it go
    cy = 1.4 - rise + cam - 26 * leave ** 2
    base = GROUND + cam
    # dusk at the ground, black at the top of the climb
    high = np.clip((cam - Y * 1.2 + 9) / 70, 0, 1)[..., None]
    high = high[..., 0]
    img = mix((.85, .22, .10), (.16, .05, .30), np.clip(high * 5, 0, 1))
    img = mix(img, (.004, .004, .02), np.clip(high * 1.7, 0, 1))
    seen = stars & (high > .3)
    img[seen] = .7
    haze = noise(X / 30, (Y - cam * .8) / 9, 0, S.seed, 3)
    haze = np.clip(haze - .62, 0, 1) * (1 - high) ** 6
    img += haze[..., None] * np.float32([1.6, .5, .5])
    img[Y > base] = (.05, .035, .07)
    fire = np.clip(up * 6, 0, 1) * (1 + .25 * S.pulse[i])
    shake = .12 * np.sin(i * 2.1) * np.exp(-up) * (up > 0)
    tower(img, base)
    if up > 0:                              # the flame, and its light
        y = Y - cy - 6
        size = min(1, up) * (7 + 5 * min(1, up / 3))
        curl = noise(X / 3, (Y - 26 * up) / 5, 0, 3, 3) - .5
        wide = 1.9 * (1 - y / size) + .8 + curl * 1.6
        core = np.clip(1 - np.abs(X) / np.maximum(wide, .05), 0, 1)
        tail = np.clip(1 - y / size, 0, 1) ** .4
        core = core * (y > 0) * tail * fire
        d = np.hypot(X, y - 2)
        img += FIRE * (np.exp(-d / 3.5) * fire * 1.1)[..., None]
        smoke(img, up, base, cy, rise)
        img += (FIRE * 3 * core[..., None]
                + HOT * 4 * (core[..., None] ** 2.5))
    img = np.roll(img, int(round(shake * 10)), 1)
    rocket(img, cy, .9 * fire)
    left = int(np.ceil(go - b - 1e-6))
    if left > 0:                                # the count, one a beat
        size = 1 + .16 * np.exp(-6 * ((b - go) % 1))
        tone = FIRE if left <= 4 else np.float32([1, .5, .08])
        tone = tone * (1 + np.exp(-5 * ((b - go) % 1)))
        mark = np.zeros(X.shape, np.uint8)
        cv2.putText(mark, str(left), (6, 112),
                    cv2.FONT_HERSHEY_DUPLEX,
                    size * (1.75 if left > 9 else 3.3), 255, 9)
        mark = (mark / 255.)[..., None]
        img = img * (1 - mark) + tone * mark
    return letters(np.float32(img), None)


def count(i):
    left = int(np.ceil(go - S.beat[i] - 1e-6))
    return 'T - %d' % left if left > 0 else 'LIFTOFF'
