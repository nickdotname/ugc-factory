"""Hero scene: Earthrise (1968, William Anders, Apollo 8; NASA, public domain), redrawn by hand-written code, not
converted from the photograph. The panel shows everything below the `# ---` line."""
FILE = 'earthrise.py'
TITLE, ARTIST, YEAR = 'Earthrise', 'William Anders, Apollo 8', '1968'
PALETTE = dict(accent=(60, 120, 210), hud=(180, 190, 205))
CELL = (9, 16); GRID = (60, 120)
# ---
# Earthrise (1968), Apollo 8, as letters: the Earth comes up
import numpy as np
from ink import grid, blank, ramp, mix, paint, noise

OCEAN, LAND, CLOUD = (40, 100, 230), (170, 150, 100), (245, 248, 255)
ROCK = (150, 148, 140)
SUN = np.array([.75, -.45, .5]) / np.linalg.norm([.75, -.45, .5])


def setup(s):
    global S, X, Y
    S = s; X, Y = grid(s.R, s.C)


def draw(i):
    t = i / S.fps
    kick = S.pulse[i]
    ch, col = blank(S.R, S.C)
    u = i / max(1, S.n - 1)
    ex, ey, er = .5, .44 - .12 * u, .2         # the Earth rises
    dx, dy = (X - ex) / er, (Y - ey) / er
    on = dx * dx + dy * dy < 1
    dz = np.sqrt(np.clip(1 - dx * dx - dy * dy, 0, 1))
    light = np.clip(dx * SUN[0] + dy * SUN[1] + dz * SUN[2], 0, 1)
    lon = np.arctan2(dx, dz) + .25 * t           # it turns
    land = noise(lon, dy * 2, seed=3) > .58
    cloud = noise(lon * 1.4, dy * 3, t * .2, seed=7) > .55
    tint = np.where(land[..., None], LAND, OCEAN)
    tint = np.where(cloud[..., None], CLOUD, tint)
    lit = on & (light > .06)
    letters = ramp(light ** .7, ' .:-=+*#%@')
    paint(ch, col, lit, letters, tint * (.35 + .65 * light[..., None]))
    edge = on & (dx * dx + dy * dy > .8) & (light > .1)
    paint(ch, col, edge, 'o', mix(OCEAN, CLOUD, .3 + .5 * kick))
    stars = (np.sin(91 * X) * np.sin(57 * Y) > .985) & ~on
    paint(ch, col, stars & (Y < .5), '.', (90, 96, 110))
    hz = .58 + .5 * (X - .5) ** 2               # the Moon's horizon
    ground = Y > hz
    rough = noise(X * 6, Y * 14, seed=5) ** 2
    bright = np.clip(.15 + 1.1 * rough - 1.5 * (Y - hz), .08, 1)
    rock = mix((40, 40, 40), ROCK, bright)
    paint(ch, col, ground, ramp(bright, ' .:-=+*#'), rock)
    paint(ch, col, ground & (Y < hz + .02), '_', ROCK)
    return ch, col
