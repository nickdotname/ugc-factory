"""The window seat, coming in over a city at night: streets, clouds, the light on the wing on every beat. Our own picture,
painted by the code below (studio/coverviz/scenery.py). The panel shows the code under the rule. (2026-12-23)"""
FILE = 'window_seat.py'
TITLE, ARTIST, YEAR = 'Window Seat', '', ''
PALETTE = dict(accent=(255, 190, 110), hud=(230, 232, 240))
CELL = (9, 16); GRID = (60, 120)
# ---
# the window seat: a city under the wing, clouds in between
import numpy as np
from scenery import sheet, fog, blend, over, light, poly, rgb
from shade import letters

SODIUM, WHITE = rgb(1.7, .72, .16), rgb(1.1, 1.15, 1.3)
LOW, HIGH = rgb(1.2, .30, .10), rgb(.012, .02, .10)
WALL = rgb(.30, .29, .32)
LINE = .23                             # the horizon


def setup(s):
    global S, X, Y, d
    S = s
    X, Y = sheet(s)
    # the window: a tall square with very round corners
    q = np.abs(X / .70) ** 3.6 + np.abs((Y + .06) / .80) ** 3.6
    d = q ** (1 / 3.6)


def grid(u, v, size, wide):
    # streets: how close a place is to the nearest one
    a = np.abs((u / size) % 1 - .5) * size
    b = np.abs((v / size) % 1 - .5) * size
    return np.minimum(a, b) < wide


def city(t, tilt):
    # the ground, far below: a pixel's place on it by perspective
    y = LINE + tilt * X - Y
    far = 1 / np.maximum(y, .012)
    u = X * far * 1.2 + .35 * far * .3
    v = far * 1.6 + 1.1 * t
    u, v = u * 2.4 + 5, v * 2.4
    c, s = np.cos(.5), np.sin(.5)
    u, v = c * u - s * v, s * u + c * v
    town = fog(u * .22, v * .22, 3)  # districts and dark parks
    town = np.clip((town - .36) * 4, 0, 1)
    water = np.abs(u * .5 - 2.2 * np.sin(v * .13) - 1) < .9
    blur = .02 + .012 * far
    big = grid(u, v, 3.0, .05 + blur * 1.1)
    small = grid(u + .4, v, .75, .02 + blur * .7)
    lot = fog(u * 7, v * 7, 1)
    fade = np.exp(-far / 26)
    img = np.zeros(X.shape + (3,), np.float32) + rgb(.006, .008, .02)
    near = np.clip(1.6 - far / 9, .25, 1)
    light(img, SODIUM, small * town * .40 * near)
    light(img, SODIUM * 1.2, big * (.35 + town) * .8)
    light(img, WHITE, (lot > .80) * town * .9)
    light(img, rgb(1, .1, .1), (fog(u * 5 + 9, v * 5, 1) > .93) * town)
    # cars: red one way, white the other, along the avenues
    lane = np.abs((u / 3.0) % 1 - .5) * 3.0
    car = np.sin(v * 9 - 7 * t) > .55
    light(img, rgb(1.6, 1.4, 1.1), (lane < .12) * car * near)
    img[water & (y > 0)] = rgb(.008, .016, .04)
    shine = fog(u * 3, v * 9, 2) * np.exp(-((X - .25) / .3) ** 2)
    light(img, LOW * .5, water * np.clip(shine - .3, 0, 1) * (y > 0))
    img *= fade[..., None]
    light(img, SODIUM * .5, np.exp(-y * 9) * .55)     # its own haze
    return img, y


def draw(i):
    t, b, kick = i / S.fps, S.beat[i], S.pulse[i]
    tilt = .16 + .07 * np.sin(.35 * t)           # a slow bank
    img, y = city(t, tilt)
    # the last of the sunset, first stars
    sky = blend(LOW, rgb(.20, .06, .22), -y * 4.5)
    sky = blend(sky, HIGH, -y * 2.2 - .25)
    over(img, sky, -y * 80)
    # cloud going by under and round us
    for k, (h, sp) in enumerate(((2.2, .35), (1.3, .8))):
        c = fog(X * h - sp * t, (Y + tilt * X)
                * h * 2.4 + 5 * k, 5, .06 * t)
        c = np.clip((c - .58 + .05 * k) * 4, 0, 1) * (Y < LINE + .12)
        tone = blend(rgb(.10, .07, .16),
                     rgb(.75, .30, .22), (Y + .4) * 1.4)
        over(img, tone, c * .8)
    # the wing, flexing, its light on every beat
    flex = .012 * np.sin(2.1 * t) + .010 * kick
    tip = (.34, .10 + flex)
    top = [(-.75, -.66), (-.75, -.24), tip, (.36, .085 + flex)]
    wing = poly(top)
    sheen = np.clip(.8 - np.abs(Y + .30 - .42 * (X + .5)) * 3, .1, 1)
    over(img, rgb(.62, .50, .58) * sheen[..., None], wing)
    over(img, rgb(.10, .09, .13), poly([(-.75, -.66), (-.75, -.52),
                                        (.36, .085 + flex)]))
    up = [tip, (.42, .23 + flex), (.45, .23 + flex), (.37, .085 + flex)]
    over(img, rgb(.8, .22, .13), poly(up))
    e = np.exp(-5 * (b % 1))
    q = np.hypot(X - .37, Y - .09 - flex)
    light(img, rgb(2, .25, .15), (.0018 / (q * q + .0012)) * (.25 + e))
    # the pane: scratches, a cold corner, somebody's breath
    cold = fog(X * 8, Y * 8, 4) * np.exp(-((Y + .78) / .16) ** 2)
    light(img, (.5, .55, .7), cold * .5)
    light(img, (.4, .4, .5), (np.abs(X + .7 * Y - .5) < .05) * .05)
    # the frame round it, lit by the city and one reading lamp
    lip = np.clip((d - 1) / .10, 0, 1)
    slope = np.sqrt(np.clip(1 - (lip - 1) ** 2, 0, 1))
    side = np.clip(.5 + .5 * X + .45 * Y, 0, 1)
    frame = WALL * (.10 + .55 * side * slope)[..., None]
    warm = np.exp(-((lip - .12) / .16) ** 2)
    light(frame, SODIUM, warm * (.30 - .25 * Y) * .5)
    frame = np.where((np.abs(d - 1.105) < .012)
                     [..., None], WALL * .06, frame)
    over(img, frame, (d - 1) * 60)
    shade = np.clip((Y - .60 + .015 * np.cos(3 * X))
                    * 60, 0, 1) * (d < 1)
    over(img, WALL * (.30 + .25 * (Y - .6)[..., None]), shade)
    return letters(img)
