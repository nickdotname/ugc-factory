"""An escalator going up into the light: one step a beat. Our own picture, painted by the code below
(studio/coverviz/scenery.py). The panel shows the code under the rule. (2026-12-23)"""
FILE = 'escalator.py'
TITLE, ARTIST, YEAR = 'Going Up', '', ''
PALETTE = dict(accent=(255, 140, 190), hud=(240, 236, 246))
CELL = (9, 16); GRID = (60, 120)
# ---
# an escalator: one step a beat, up into the light
import numpy as np
from scenery import sheet, blend, ease, over, light, person, rgb
from shade import letters

MINT, PINK = rgb(.10, .62, .50), rgb(1.1, .24, .46)
STEEL, SUN = rgb(.42, .46, .54), rgb(1.7, 1.45, 1.1)
END = .36                              # the height where it all meets
WIDE = .62                             # half a step, in metres


def setup(s):
    global S, X, Y, R, far, side
    S = s
    X, Y = sheet(s)
    # looking up the slope: everything runs to one point, so how far
    # away a place is follows from how far it is from that point
    R = np.maximum(np.abs(X), 1e-4)
    down = np.maximum(END - Y, 1e-4)
    far = .95 / down                             # on the steps
    side = WIDE * .98 / R                        # on the panels


def draw(i):
    t, kick = i / S.fps, S.pulse[i]
    b = S.beat[i]
    go = np.floor(b) + ease(np.clip((b % 1) * 1.7, 0, 1))
    go = .55 * go + .45 * b                      # it never quite stops
    steps = np.abs(X) * far < WIDE
    img = np.zeros(X.shape + (3,), np.float32)
    # the steps: a bright nosing, a dark riser, a grooved tread
    s = far * 1.5 - go
    f = s % 1
    fade = np.exp(-far / 9)
    groove = .72 + .28 * np.cos(X * far * 2 * np.pi * 14 / WIDE)
    groove = np.where(far > 5, .8, groove)
    tread = STEEL * (.25 + .55 * f[..., None]) * groove[..., None]
    riser = f < .36
    tread[riser] = (STEEL * .16 * groove[..., None])[riser]
    nose = (f > .36) & (f < .36 + .05 + .018 * far)
    tread[nose] = rgb(1.3, 1.0, .12) * .9        # the yellow line
    over(img, tread * (.35 + .65 * fade[..., None]), steps & (Y < END))
    # the walls each side: lit panels that go by with the steps
    p = side * .75 - go * .5
    wall = blend(MINT * .35, MINT * 1.1, (Y - END) / R * .25 + .45)
    seam = np.abs(p % 1 - .5) > .5 - .02 * side
    wall[seam] = MINT * .12
    poster = (
    p %
    1 > .2) & (
        p %
        1 < .8) & (
            np.abs(
                (Y - END) / R - .15) < .5)
    hue = (np.floor(p) % 3)[..., None]
    ad = np.where(
    hue == 0,
    PINK,
    np.where(
        hue == 1,
        SUN * .7,
         STEEL * 1.4))
    v = (Y - END) / R - .15
    spin = np.hypot((p % 1 - .5) * 2, v * 1.6)
    art = np.where((spin < .45) ^ (v > .1), 1., .35)
    wall = np.where(poster[..., None], ad * art[..., None], wall)
    dim = (.25 + .75 * np.exp(-side / 7))[..., None]
    walls = ~steps & (np.abs(Y - END) < R * 1.25)
    img[walls] = (wall * dim)[walls]
    # the ceiling: a row of tubes, one goes over a beat
    over_ = (Y - END) > R * 1.25
    high = 1.05 / np.maximum(Y - END, 1e-4)
    q = high * .8 - go * .5
    roof = STEEL * .13 + PINK * .05
    tube = (np.abs(q % 1 - .5) < .13) & (np.abs(X) * high < .5)
    img[over_] = roof
    img[over_ & tube] = SUN * (1 + .4 * kick)
    # the rubber rails and the metal under them
    d = (END - Y) / R
    skirt = ~steps & (d > 1.02) & (d < 1.6)
    img[skirt] = (STEEL * (.2 + .25 * (d < 1.12))
                  [..., None] * dim)[skirt]
    rail = ~steps & (d > .82) & (d < 1.02)
    mark = (side * 1.5 - go) % 1 < .12
    img[rail] = rgb(.03, .025, .04)
    img[rail & mark] = PINK * .8
    # the way out, white, brighter on the kick
    r = np.hypot(X, (Y - END) * 1.1)
    light(img, SUN, .022 / (r * r + .02) * (.8 + .5 * kick))
    over(img, SUN * 1.6,
         (.10 - np.maximum(np.abs(X), np.abs(Y - END - .02))) * 40)
    # people riding: each stands still while the steps carry them
    for k, (x, z0) in enumerate(((-.26, 10.4), (.25, 7.1), (-.24, 4.6),
                                 (.27, 1.9))):
        z = (z0 + (b - S.beat[0]) * .16) % 11.5 + .75
        foot = END - .95 / z
        x = x / z
        tall = 1.05 / z
        m = person(x, foot, tall, .7)
        cloth = (rgb(.05, .05, .09), rgb(.22, .03, .09),
                 rgb(.02, .11, .10), rgb(.12, .09, .02))[k]
        over(img, blend(cloth, SUN * .55, np.full(X.shape, z / 26)), m)
        edge = m * (1 - np.roll(m, -1 if x < 0 else 1, 1))
        light(img, SUN * .6, edge)
    return letters(img)
