"""A dragon curve folding itself: every two beats the whole curve is copied, and the copy swings a quarter turn round
the far end, so the length doubles. The colour runs along it like a rainbow, and the count under the picture reads
FOLD = n. Our own picture, drawn by the code below on the dot grid. The panel shows the code under the rule.

Built 2026-12-10 after a reference Dylan sent (docs/brain/research/ascii.md, fifth pass): a mathematical object that
grows by a rule you can watch, and one number counting up.
"""
FILE = 'dragon.py'
TITLE, ARTIST, YEAR = 'Dragon curve', '', ''
PALETTE = dict(accent=(255, 120, 170), hud=(226, 226, 240))
CELL = (10, 10); GRID = (96, 108)
BACKING, INK = .30, 1.1
# ---
# a dragon curve: every two beats it folds once more
import colorsys
import numpy as np
from ink import slope

FIRST, LAST = 3, 12               # folds at the start, and at most
PAPER = (26, 30, 58)


def setup(s):
    global S, start, turn
    S = s
    start = np.ceil(s.beat[0] / 2) * 2    # fold on the even beats
    turn = np.exp(1j * np.pi / 4)


def curve(folds, u):
    # the points after `folds` folds, the last copy swung by u
    arm = np.array([0, 1], complex)
    for k in range(folds + 1):
        swing = 1 if k < folds else u
        end = arm[-1]
        copy = end + (arm[::-1] - end) * np.exp(-.5j * np.pi * swing)
        arm = np.concatenate([arm, copy[1:]])
    return arm


def where(b):
    done = FIRST + int(max(0, b - start) // 2)
    u = (max(0, b - start) % 2) / 2
    u = u * u * (3 - 2 * u)               # ease in and out
    return (LAST, 1.0) if done >= LAST else (done, u)


def count(i):
    folds, u = where(S.beat[i])
    n = folds + 1
    return 'FOLD = %d   segments %s' % (n, format(2 ** n, ','))


def draw(i):
    folds, u = where(S.beat[i])
    arm = curve(folds, u)
    arm = arm * turn ** -(folds + u)      # keep it level as it grows
    # fit the whole curve in the frame, with a margin
    x, y = arm.real, arm.imag
    wide, high = x.max() - x.min(), y.max() - y.min()
    size = min((S.C - 10) / wide, (S.R - 16) / high)
    x = (x - (x.max() + x.min()) / 2) * size + S.C / 2
    y = (y - (y.max() + y.min()) / 2) * size + S.R / 2 + 3
    ch = np.full((S.R, S.C), '·', '<U1')
    col = np.zeros((S.R, S.C, 3), np.float32) + PAPER
    n = len(arm) - 1
    steps = max(2, int(np.ceil(size)) + 1)
    kick = S.pulse[i]
    for j in range(steps):                # walk along every segment
        f = j / (steps - 1)
        c = (x[:-1] + (x[1:] - x[:-1]) * f).astype(int)
        r = (y[:-1] + (y[1:] - y[:-1]) * f).astype(int)
        c, r = np.clip(c, 0, S.C - 1), np.clip(r, 0, S.R - 1)
        lean = np.arctan2(y[1:] - y[:-1], x[1:] - x[:-1])
        ch[r, c] = slope(lean) if size > 2.2 else '●'
        along = np.arange(n) / n
        hue = np.array([colorsys.hsv_to_rgb(.62 - .9 * a, .78, 1)
                        for a in along[::max(1, n // 256)]])
        pick = np.minimum((along * len(hue)).astype(int), len(hue) - 1)
        new = (np.arange(n) >= n // 2) & (u < 1)   # the swinging half
        glow = np.where(new, 1, .8 + .2 * kick)
        col[r, c] = 255 * hue[pick] * glow[:, None]
    return ch, col
