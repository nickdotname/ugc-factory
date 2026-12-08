"""Hero scene: The Great Wave off Kanagawa (c. 1831), Katsushika Hokusai (public domain), redrawn by hand-written code,
not converted from a picture. The panel shows everything below the `# ---` line."""
FILE = 'great_wave.py'
TITLE, ARTIST, YEAR = 'The Great Wave off Kanagawa', 'Katsushika Hokusai', 'c. 1831'
PALETTE = dict(accent=(46, 96, 190), hud=(214, 204, 178))
CELL = (9, 16); GRID = (60, 120)
# ---
# The Great Wave off Kanagawa (c. 1831), Hokusai, in letters
import numpy as np
from ink import grid, blank, slope, mix, paint

DEEP, BLUE, PALE = (28, 70, 165), (64, 132, 225), (175, 215, 250)
FOAM, SKY, FUJI = (250, 248, 236), (200, 180, 136), (96, 110, 150)
CX, CY, RO, TH = .45, .31, .16, .08   # the curl: centre, size, lip


def setup(s):
    global S, X, Y, rng
    S = s; X, Y = grid(s.R, s.C)
    rng = np.random.default_rng(s.seed)


def ease(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


def crest(t):
    # the wave's top edge: up the left face, over, down the back
    rise = .62 - .32 * np.clip(X / .30, 0, 1) ** 1.3
    back = .30 + .32 * ease((X - .45) / .2)
    h = np.where(X < .30, rise, np.where(X < .45, .30, back))
    small = .12 * np.exp(-((X - .9) / .05) ** 2)
    return np.minimum(h, .62 - small) + .01 * np.sin(14 * X - 2 * t)


def draw(i):
    t = i / S.fps
    kick = S.pulse[i]
    ch, col = blank(S.R, S.C)
    dots = (np.arange(S.C)[None] + np.arange(S.R)[:, None]) % 2
    paint(ch, col, dots == 0, '.', SKY)     # the paper sky
    paint(ch, col, Y < .05, '=', (90, 96, 110))
    fuji = Y > .47 + 1.3 * np.abs(X - .73)
    paint(ch, col, fuji, np.where(X < .73, '/', '\\'), FUJI)
    paint(ch, col, fuji & (Y < .52), '^', FOAM)
    r = RO * (1 + .06 * np.sin(1.6 * t) + .05 * kick)  # it breathes
    cx = CX + .02 * np.sin(.8 * t)            # and rolls
    d = np.hypot(X - cx, Y - CY)
    a = np.arctan2(Y - CY, X - cx)            # up is -pi/2
    hollow = d < r - TH
    body = (Y > crest(t)) & ~hollow
    thin = TH * (1 - .8 * np.clip(a + 1.6, 0, 2.4) / 2.4)  # to a tip
    arc = (a < .8) & (d < r) & (d > r - thin)
    water = body | arc
    near = X < .7                             # lines follow the curl
    ring_ = .5 + .5 * np.sin(70 * d - 3 * t)
    flat = .5 + .5 * np.sin(80 * (Y - .62) - 3 * t + 5 * X)
    stripe = np.where(near, ring_, flat)
    tone = mix(DEEP, BLUE, stripe)
    tone = mix(tone, PALE, np.clip(stripe - .75, 0, 1) * 4)
    line = slope(np.where(near, a + np.pi / 2, 0))
    paint(ch, col, water, np.where(stripe > .55, line, '='), tone)
    paint(ch, col, water & (stripe > .9), '~', PALE)
    rim = water & ~(np.roll(water, 1, 0) | (Y < .02))
    paint(ch, col, rim, '~', FOAM)            # foam on every top edge
    paint(ch, col, arc & (d > r - .025), 'm', FOAM)
    out = (a < .8) & (a > -2.2) & (d >= r) & (d < r + .055)
    claw = out & (np.sin(26 * a + 3 * t) > -.2 + 12 * (d - r))
    paint(ch, col, claw, np.where(a < -1, 'm', 'w'), FOAM)
    n = int(6 + 30 * kick)                    # spray off the claws
    sx = .56 + .07 * rng.standard_normal(n)
    sy = .2 + .12 * rng.random(n)
    for x, y in zip(sx, sy):
        r_, c_ = int(y / Y[-1, 0] * (S.R - 1)), int(x * S.C)
        if 0 <= r_ < S.R and 0 <= c_ < S.C and not water[r_, c_]:
            ch[r_, c_] = '*' if kick > .5 else '.'
            col[r_, c_] = FOAM
    return ch, col
