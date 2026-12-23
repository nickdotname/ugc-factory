"""A black hole eats the page: the page is this file's own code, and every letter of it is pulled loose, swung round the
hole and stretched into its glowing disc, until the page is bare. On the last bar the hole lets go and the letters fly
home, so the end is the beginning. Our own picture, drawn by the code below. The panel shows the code under the rule.

Built 2026-12-21 (Dylan: "especially ascii ... they could do even better") on what the page's best scene does (spill.py,
1,810 to 2,309 views): the letters are a material, and one body changes the whole page while you watch.
"""
FILE = 'event_horizon.py'
TITLE, ARTIST, YEAR = 'Event horizon', '', ''
PALETTE = dict(accent=(255, 170, 70), hud=(226, 224, 240))
CELL = (9, 16); GRID = (60, 120)
WASH = 0
INK = 1.0
# ---
# a black hole eats this page of code, one letter at a time
import numpy as np
from ink import blank, mix

TYPE = (150, 172, 226)
HOT, WARM, COOL = (255, 250, 232), (255, 146, 40), (196, 52, 150)
HOLE = 112.                       # its shadow, in pixels
TILT = .25                        # how flat we see the disc


def setup(s):
    global S, X, Y, letter, r0, a0, leave, lane, cx, cy
    S = s
    text = ' '.join(open(__file__).read().split('# ---\n')[-1].split())
    wide = s.C - 6
    row, at = np.mgrid[8:s.R - 1, 3:3 + wide]
    letter = np.array(list(text * 9))[:row.size]
    keep = letter != ' '
    letter = letter[keep]
    X, Y = at.ravel()[keep] * 9. + 4, row.ravel()[keep] * 16. + 8
    cx, cy = s.C * 4.5, 34 * 16.
    r0, a0 = np.hypot(X - cx, Y - cy), np.arctan2(Y - cy, X - cx)
    # the nearest letters go first; the corners hold on longest
    luck = np.random.default_rng(s.seed).random((2, len(letter)))
    leave = .01 + .70 * (r0 / r0.max()) ** 1.25 + .05 * luck[0]
    lane = 1.45 + 2.9 * luck[1] ** 1.5      # its orbit, in holes


def draw(i):
    u = i / S.n                   # how far through the clip we are
    home = np.clip((u - .87) / .12, 0, 1)      # the way back
    home = home * home * (3 - 2 * home)
    gone = np.clip((u - leave) / .13, 0, 1)
    fall = gone * gone * (3 - 2 * gone) * (1 - home)
    beat = 1 + .10 * S.pulse[i]
    # fall in: from its place on the page to its own orbit
    r = r0 + (HOLE * lane * beat - r0) * fall
    spin = 26 * np.maximum(u - leave, 0) * (2.1 / lane) ** 1.5
    a = a0 + (spin + .6 * gone) * (1 - home)
    flat = 1 + (TILT - 1) * fall
    x, y = cx + r * np.cos(a), cy + r * np.sin(a) * flat
    # light from behind the hole bends up and over the top of it
    back = (np.sin(a) < 0) & (fall > .6) & (lane < 2.6)
    over = HOLE * (.62 + .36 * lane)
    y = np.where(back, cy - over * np.abs(np.sin(a)) ** .55, y)
    x = np.where(back, cx + over * np.cos(a) * 1.02, x)
    # the hole bends the page round it before the page lets go
    near = (1 - fall) * (HOLE * min(1, .7 + 6 * u) * (1 - home)) ** 2
    pull = near * .55 / np.maximum(r0, 60)
    x, y = x - pull * np.cos(a0), y - pull * np.sin(a0)
    # near the hole is white hot; the side that comes at us glows
    heat = np.clip((lane - 1.45) / 2.3, 0, 1)
    fire = mix(mix(HOT, WARM, np.clip(heat * 2.2, 0, 1)), COOL,
               np.clip(heat * 2 - .8, 0, 1))
    side = 1 - .42 * np.cos(a) * fall
    cold = np.tile(TYPE, (len(x), 1))
    tint = mix(cold, fire, np.clip(fall * 1.6, 0, 1))
    side = side * (.92 + .4 * S.pulse[i] * fall)
    tint = np.clip(tint * side[:, None], 0, 255)
    # nothing gets out of the shadow, except what passes in front
    size = HOLE * np.clip(.7 + u * 9, 0, 1) * (1 - home) * beat
    front = (np.sin(a) > 0) & (fall > .6)
    dark = (np.hypot(x - cx, y - cy) < size) & ~front
    ch, col = blank(S.R, S.C)
    rr, cc = (y / 16).astype(int), (x / 9).astype(int)
    ok = ~dark & (rr >= 0) & (rr < S.R) & (cc >= 0) & (cc < S.C)
    k = np.nonzero(ok)[0]
    k = k[np.argsort(tint[k].sum(1))]          # the brightest on top
    ch[rr[k], cc[k]] = letter[k]
    col[rr[k], cc[k]] = tint[k]
    # the last light round the edge
    gy, gx = np.mgrid[0:S.R, 0:S.C]
    d = np.hypot(gx * 9 + 4 - cx, gy * 16 + 8 - cy)
    rim = (np.abs(d - size * 1.05) < 8.5) & (size > 30) & (ch == ' ')
    ch[rim], col[rim] = '@', np.array(HOT) * (.75 + .25 * S.pulse[i])
    return ch, col
