"""Hero scene: The Starry Night (1889), Vincent van Gogh (public domain), redrawn by hand-written code, not converted
from a picture. The panel shows everything below the `# ---` line."""
FILE = 'starry_night.py'
TITLE, ARTIST, YEAR = 'The Starry Night', 'Vincent van Gogh', '1889'
PALETTE = dict(accent=(70, 110, 220), hud=(176, 186, 214))
CELL = (9, 16); GRID = (60, 120)
# ---
# The Starry Night (1889), Vincent van Gogh, redrawn as letters
import numpy as np
from ink import grid, blank, slope, mix, paint, ring

SKY = [(28, 52, 150), (70, 130, 245), (205, 228, 255)]   # sky blues
GOLD, MOON = (255, 214, 80), (255, 170, 50)
STARS = [(.07, .12, .05), (.27, .07, .04), (.47, .15, .04),
         (.65, .07, .04), (.76, .26, .035), (.10, .36, .04)]
WHIRLS = [(.42, .30, 1.8), (.68, .30, -.9), (.20, .17, .7)]


def setup(s):
    global S, X, Y
    S = s; X, Y = grid(s.R, s.C)


def wind(t):
    # stream function: whirls in the sky, a drift to the right
    psi = 0.3 * Y + 0.01 * np.sin(9 * X + t)
    for cx, cy, k in WHIRLS:
        r = np.hypot(X - cx, Y - cy) + .03
        psi = psi + 0.1 * k * np.log(r)
    return psi


def draw(i):
    t = i / S.fps
    kick = S.pulse[i]
    ch, col = blank(S.R, S.C)
    psi = wind(t)
    gy, gx = np.gradient(psi)
    stroke = slope(np.arctan2(-gx, gy))    # along the wind
    band = 0.5 + 0.5 * np.sin(45 * psi - 2.5 * t)
    sky = mix(SKY[0], SKY[1], np.clip(band * 1.6, 0, 1))
    sky = mix(sky, SKY[2], np.clip(band - .75, 0, 1) * 4)
    paint(ch, col, Y < 1, stroke, sky)
    for x, y, r in STARS:                  # a core, a halo
        d = np.hypot(X - x, Y - y)
        halo = ring(d, r * (1 + .3 * kick), r * .6)
        dot = np.where(halo > .7, 'O', np.where(halo > .45, 'o', '.'))
        paint(ch, col, halo > .2, dot, mix(sky, GOLD, halo))
        paint(ch, col, d < r * .45, '@', (255, 248, 210))
    d = np.hypot(X - .88, Y - .12)         # the moon
    glow = ring(d, .1 + .02 * kick, .025) > .3
    paint(ch, col, glow, 'o', MOON)
    cut = np.hypot(X - .91, Y - .10) > .055
    paint(ch, col, (d < .07) & cut, '@', MOON)
    hill = .56 + .04 * np.sin(5 * X) + .02 * np.sin(13 * X)
    paint(ch, col, Y > hill, '~', (40, 64, 140))
    paint(ch, col, Y > hill + .03, '-', (30, 46, 110))
    roof = .65 + .02 * np.round(2 * np.sin(17 * X + 2))
    town = (Y > roof) & (X > .26) & (np.sin(40 * X) > -.5)
    paint(ch, col, town, '#', (84, 100, 150))
    paint(ch, col, town & (Y < roof + .03), '^', (120, 136, 180))
    lamp = np.sin(97 * X + 31 * Y + t) > .75
    paint(ch, col, town & lamp, 'o', GOLD)
    spire = np.abs(X - .56) < .006 + (Y - .44) * .06
    spire = spire & (Y > .44) & (Y < .66)
    paint(ch, col, spire, '^', (110, 126, 180))
    sway = .015 * np.sin(8 * Y + 1.7 * t)  # the cypress
    w = .08 * np.clip(Y / .75, 0, 1)
    w = w * (1 + .2 * np.sin(30 * Y - 3 * t))
    tree = np.abs(X - .16 - sway) < w
    left = np.where(X < .16 + sway, '(', ')')
    paint(ch, col, tree, left, mix((22, 52, 34), (90, 120, 60), band))
    return ch, col
