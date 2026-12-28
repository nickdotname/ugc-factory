"""A volcano across a lake at night: every bar it throws, and what it throws falls back down its own side. Our own picture,
painted by the code below (studio/coverviz/scenery.py). The panel shows the code under the rule. (2026-12-23)"""
FILE = 'volcano.py'
TITLE, ARTIST, YEAR = 'Volcano', '', ''
PALETTE = dict(accent=(255, 90, 40), hud=(240, 214, 206))
CELL = (9, 16); GRID = (60, 120)
# ---
# a volcano: it throws on every bar, and the lake sees it
import numpy as np
from scenery import sheet, fog, blend, over, light, dots, rgb
from shade import letters

LAVA, HOT = rgb(1.6, .22, .02), rgb(2, 1.3, .45)
ROCK, ASH = rgb(.035, .028, .045), rgb(.17, .12, .15)
TOP, LAKE = .20, -.50                  # the crater, the water line


def setup(s):
    global S, X, Y, cone, down, vein, born, luck, stars
    S = s
    X, Y = sheet(s)
    r = np.random.default_rng(s.seed)
    # its side: steep at the crater, flat at the foot, ribbed
    w = np.abs(X - .03)
    rib = fog(X * 9, Y * 3, 4)
    cone = TOP - .98 * \
        np.clip(w - .085, 0, 2) ** .70 + .035 * (rib - .5)
    cone = np.where(w < .085, TOP - .035 * np.cos(w * 18), cone)
    down = TOP - Y
    # where the lava runs: thin creases that wander downhill
    wander = X + .10 * (fog(X * 2, Y * 4, 3) - .5) * down * 3
    a = (wander - .03) / (.10 + .62 * down.clip(0))
    vein = np.zeros_like(X)
    for at, thick in ((-.52, .055), (.10, .10),
                      (.62, .05), (-.16, .035)):
        vein = np.maximum(
    vein,
    np.clip(
        1.5 -
        np.abs(
            a -
            at) /
            thick,
            0,
             1))
    s.spb = s.n / s.fps / (s.beat[-1] - s.beat[0])
    stars = r.random(X.shape) > .995
    # rocks: a big throw at the head of every bar, a few on each beat
    b0, b1 = int(s.beat[0]) - 4, int(s.beat[-1]) + 1
    born = np.concatenate([np.full(170 if b % 4 == 0 else 26, float(b))
                           for b in range(b0, b1)])
    luck = r.random((len(born), 5))


def plume(img, t, heat):
    # ash: it boils up out of the crater and leans with the wind
    h = np.clip(Y - TOP + .02, 0, 2)
    mid = .03 + .34 * h ** 1.5
    wide = .07 + .42 * h ** .8
    c = fog(X * 3.4 - .12 * t, Y * 3.4 - .62 * t, 5, .22 * t)
    c2 = fog(X * 3.4 - .12 * t + .22, Y * \
             3.4 - .62 * t - .2, 5, .22 * t)
    edge = 1 - np.abs(X - mid) / wide + (c - .5) * 1.1
    lit = np.clip(.5 + 2.6 * (c - c2), 0, 1.4)
    tone = ASH * (.35 + lit)[..., None]
    under = np.exp(-h * 3.6) * (.6 + .9 * heat)
    light(tone, LAVA * .8, under * (.35 + lit))
    over(img, tone, np.clip(edge * 3, 0, 1) * (Y > TOP - .02) * .96)


def rocks(img, b, spb):
    age = (b - born) * spb
    on = (age > 0) & (age < 2.6)
    a, q = age[on][:, None], luck[on]
    big = (born[on] % 4 == 0)[:, None]
    # three moments of each, so a rock draws a short streak
    for k in range(4):
        u = np.maximum(a - .028 * k, 0)
        vx = (q[:, :1] - .5) * (.42 + .30 * big)
        vy = (.62 + .55 * q[:, 1:2]) * (.62 + .44 * big)
        x = .03 + (q[:, 2:3] - .5) * .09 + vx * u
        y = TOP - .02 + vy * u - .52 * u * u
        ground = TOP - .98 * np.clip(np.abs(x - .03) - .085, 0, 2) ** .7
        y = np.maximum(y, ground)  # it lands and lies there
        cool = np.exp(-.75 * a) * (1 - .22 * k)
        tone = LAVA * cool + HOT * np.clip(cool - .45, 0, 1)
        dots(img, x[:, 0], y[:, 0], tone * 1.3, 2 if k < 2 else 1)


def draw(i):
    t, b, kick = i / S.fps, S.beat[i], S.pulse[i]
    bar = np.exp(-.55 * (b % 4))
    heat = .30 + .75 * bar + .15 * kick
    img = blend(rgb(.10, .035, .10),
                rgb(.008, .010, .04), (Y + .2) * 1.3)
    img[stars & (Y > 0)] = .55
    glow = np.hypot(X - .03, (Y - TOP - .06) * 1.1)
    light(img, LAVA * .6, np.exp(-glow * 3.2) * heat)
    plume(img, t, heat)
    # a far range, then the mountain itself, lit from its own top
    far = -.33 + .13 * fog(X * 3 + 4, 0 * X, 4)
    over(img, rgb(.035, .022, .06), (far - Y) * 70)
    grain = fog(X * 14, Y * 9, 4)
    side = blend(ROCK * .6, ROCK * 2.4, grain * 1.4 - .3)
    light(side, LAVA * .35, np.exp(-down.clip(0) * 4.2) * heat * grain)
    # lava: crust that breaks open as it slides
    slide = fog(X * 24, Y * 11 + 1.1 * t, 3)
    run = vein * np.clip(1.25 - down * .95, 0, 1)
    open_ = np.clip((slide - .36) * 3.2, 0, 1) * run
    light(side, LAVA, run * .28)
    light(side, LAVA, open_ * (1 + .5 * kick))
    light(side, HOT, np.clip(open_ - .62, 0, 1) * 2)
    over(img, side, (cone - Y) * 60)
    # the fountain at the mouth, and the rocks
    h = (Y - TOP + .03) / (.10 + .40 * bar + .05 * kick)
    w = (.030 + .055 * h.clip(0, 1)) * \
         (1 + .4 * fog(X * 20, Y * 9 - 5 * t, 2))
    jet = np.clip(1.2 - np.abs(X - .03) / w, 0, 1) * \
                  np.clip(1 - h, 0, 1)
    jet = jet * (h > 0)
    light(img, LAVA * 1.5, jet)
    light(img, HOT, jet ** 2 * 1.4)
    rocks(img, b, S.spb)
    # the lake: the same picture upside down, broken by ripples
    r0 = np.argmin(np.abs(Y[:, 0] - LAKE))
    rows = np.arange(r0, img.shape[0])
    deep = rows - r0
    wob = np.round(2.6 * np.sin(deep * .9 - 5 * t)
                   * (1 + deep / 14)).astype(int)
    up = np.clip(r0 - (deep * 1.9).astype(int) + wob // 2, 0, r0)
    cols = (np.arange(img.shape[1])[None] + wob[:, None]).clip(
        0, img.shape[1] - 1)
    water = img[up[:, None], cols] * .62 + rgb(.006, .008, .02)
    band = fog(X[rows] * 5, Y[rows] * 46 + 1.1 * t, 2)
    img[rows] = water * (.45 + band)[..., None]
    img[r0 - 1:r0 + 1] = rgb(.01, .008, .015)
    return letters(img)
