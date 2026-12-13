"""Cozy scene: a window seat on a night train. A cold winter night slides past a window up top; below, the warm lamp-lit
car fills the frame — a cat dozing on the sill, a cup of tea steaming. Our own scene (after @terrydjo.arts and
@shanef3d), drawn by the code in the panel. The whole picture is letters on the fine grid."""
FILE = 'night_train.py'
TITLE, ARTIST, YEAR = 'Night Train', 'Close Quarters', ''
PALETTE = dict(accent=(255, 170, 74), hud=(220, 194, 166))
CELL = (9, 16); GRID = (60, 120)
# ---
# night train: a cold town slides past the glass; the warm car below
import numpy as np
from ink import grid, blank, mix, paint, lit, noise, ramp

SKY = [(18, 28, 70), (54, 82, 160)]        # night blue, high then low
MOON, SNOW = (240, 236, 206), (218, 230, 255)
TOWN, PANE = (16, 24, 58), (255, 216, 120)  # far roofs, lit windows
WOOD, SILL = (158, 110, 66), (128, 90, 56)  # the warm frame, the sill
ROOM, LAMP = (74, 48, 30), (255, 176, 84)  # the car, toward the lamp
CAT, CUP = (14, 9, 6), (190, 142, 100)     # a dark cat, a warm cup
STEAM = (214, 204, 192)
WY = .40                                    # the sill line


def setup(s):
    global S, X, Y
    S = s; X, Y = grid(s.R, s.C)


def draw(i):
    t = i / S.fps; k = S.pulse[i]
    ch, col = blank(S.R, S.C)
    gl = (X > .07) & (X < .93) & (Y > .07) & (Y < WY)   # the glass
    sky = mix(SKY[0], SKY[1], np.clip(Y / WY, 0, 1))
    paint(ch, col, gl, ':', sky)
    star = gl & (Y < .22) & (noise(X * 9, Y * 9, 0, 2) > .82)
    paint(ch, col, star, '.', (186, 204, 255))
    dm = np.hypot((X - .80) * 1.6, Y - .15)             # a low moon
    halo = (dm < .09) & (dm > .05)
    paint(ch, col, gl & halo, 'o', mix(sky, MOON, .5))
    paint(ch, col, gl & (dm < .05), '@', MOON)
    u = (X * 3 + .07 * t) % 1.0                        # town drifts by
    roof = .22 + .09 * (np.sin(19 * u) > 0)
    town = gl & (Y > roof)
    paint(ch, col, town, '#', TOWN)
    lw = (np.modf(u * 16)[0] < .45) & (np.modf(Y * 26)[0] < .5)
    paint(ch, col, town & lw, 'o', lit(PANE, .4 + .6 * k))   # windows
    # snow streaking with the motion
    sx, sy = X * 22 - .6 * t, Y * 18 + 1.3 * t
    snow = gl & (noise(sx, sy, 0, 1) > .9)
    paint(ch, col, snow, '*', mix(SNOW, (255, 255, 255), k))
    # the warm car: a reading lamp, low-left, over a warm floor
    warm = (Y >= WY)
    dl = np.hypot((X - .18) * 1.15, (Y - .74) * 1.25)
    amb = np.clip(1 - dl / 1.0, 0, 1) ** 1.2
    base = (.34 + .66 * amb) * (.9 + .1 * k)
    paint(ch, col, warm, ramp(base), mix(ROOM, LAMP, amb))
    bar = ((X < .095) | (X > .905) | (Y < .09)) & (Y < WY + .02)
    cross = gl & ((np.abs(X - .5) < .012) | (np.abs(Y - .24) < .012))
    paint(ch, col, cross, '+', WOOD)                    # the cross
    paint(ch, col, bar, '#', WOOD)                      # the frame
    paint(ch, col, (Y >= WY) & (Y < WY + .05), '=', SILL)
    # a cat dozing on the sill, dark against a lit patch
    cx, cy = .34, WY + .06
    halo = np.hypot((X - cx) * 1.1, (Y - cy) * 1.7) < .14
    paint(ch, col, halo & warm, ramp(.7), lit(LAMP, .8))
    body = np.hypot((X - cx) * 1.05, (Y - cy) * 1.8) < .095
    ex = (np.abs(X - cx + .05) < .022) | (np.abs(X - cx - .05) < .022)
    ears = ex & (Y > WY - .055) & (Y < WY + .02)
    wag = cy + .05 - .05 * np.cos(7 * (X - cx))
    tail = (np.abs(Y - wag) < .02) & (X > cx + .05) & (X < cx + .17)
    paint(ch, col, (body | ears | tail) & (Y < WY + .14), '@', CAT)
    # a cup of tea, steaming
    cup = (np.abs(X - .70) < .045) & (Y > WY + .01) & (Y < WY + .06)
    paint(ch, col, cup, 'U', lit(CUP, .8 + .4 * amb))
    sm = np.abs(X - .70 - .022 * np.sin(9 * Y + 3 * t)) < .013
    paint(ch, col, sm & (Y > WY - .06) & (Y < WY + .005), ')', STEAM)
    return ch, col
