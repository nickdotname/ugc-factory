"""Paintings on the dot grid (96 x 108 square marks, page.py BACKING), the paint running along its own brush strokes.

2026-12-21: the pictures were set at 77 x 32 letters on black (picture.py) and read as murk on a phone: 6 of them sat at
weight 0 for that reason, and the ones on air only rippled. Here every mark carries its own colour behind it, so the
painting is solid, and the picture really moves: the direction of every stroke is measured (structure tensor) and the
paint flows that way without end, two copies half a cycle apart faded into each other. The kick pushes it. Same pieces
and settings as picture.py; the band's own pieces stay there, coarse and blurred.
"""
import json, os, sys
import numpy as np, cv2
import picture

CELL, GRID = (10, 10), (96, 108)
BACKING, INK = .46, 1.1
FILE, TITLE, ARTIST, YEAR = 'brush.py', '', '', ''
PALETTE = dict(accent=(255, 176, 60), hud=(196, 200, 212))
# where each stroke field runs: how far the paint travels in a cycle (px of the 1080 wide picture), which way it turns
SPEED = {'starry_night': 70, 'wheat_cypresses': 70, 'scream': 64, 'great_wave': 54, 'awa': 64, 'ryogoku': 40, 'water_lilies': 40, 'irises': 36, 'fuji_red': 40, 'blue_marble': 40, 'water_pitcher': 20}

# what must not run: a face (x, y, radius, in shares of the art's width and height)
STILL = {'scream': (.55, .48, .2), 'water_pitcher': (.5, .3, .16)}


def choose(scene, slug, strength=0):
    global SRC, FILE, TITLE, ARTIST, YEAR, FOCUS, ZOOM, REACH, FIT, FACE
    picture.choose(scene, slug, strength); FILE = {'starry_night': 'starry_rhone'}.get(scene, scene) + '.py'; REACH = SPEED.get(scene, 30); FACE = STILL.get(scene)
    SRC, TITLE, ARTIST, YEAR, FOCUS, ZOOM, FIT = picture.SRC, picture.TITLE, picture.ARTIST, picture.YEAR, picture.FOCUS, picture.ZOOM, picture.FIT


def meta(): return picture.meta()


def calm(x, y):
    """0 over the face, 1 away from it."""
    if not FACE: return 1.0
    h, w = x.shape; d = np.hypot(x - FACE[0] * w, (y - FACE[1] * h) * .8) / (FACE[2] * w)
    return np.clip((d - .75) / .6, 0, 1).astype(np.float32)


def load(s):
    """The picture cropped to the art's shape round its focus, its light spread over the whole range."""
    img = cv2.cvtColor(cv2.imread(SRC[1]), cv2.COLOR_BGR2RGB); w, h = s.C * 10, s.R * 10; H0, W0 = img.shape[:2]; a = w / h
    if FIT:
        t = int(H0 * a)
        if t > W0: img = cv2.copyMakeBorder(img, 0, 0, (t - W0) // 2, t - W0 - (t - W0) // 2, cv2.BORDER_CONSTANT); W0 = img.shape[1]
    cw, ch = ((W0, W0 / a) if W0 / H0 < a else (H0 * a, H0)); cw, ch = cw / ZOOM, ch / ZOOM
    x, y = np.clip(FOCUS[0] * W0 - cw / 2, 0, W0 - cw), np.clip(FOCUS[1] * H0 - ch / 2, 0, H0 - ch)
    f = cv2.resize(img[int(y):int(y + ch), int(x):int(x + cw)], (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    g = f.mean(-1); lo, hi = np.percentile(g, (2, 98)); f = np.clip((f - lo) / (hi - lo + 1e-6), 0, 1) ** .82
    m = f.mean(-1, keepdims=True); return (np.clip(m + (f - m) * 1.35, 0, 1) * 255).astype(np.float32)


# ---
# a painting, and the paint running along its own strokes
import numpy as np, cv2
from ink import blank, slope


def setup(s):
    global S, pic, x, y, vx, vy, angle
    S = s
    pic = load(s)                  # the painting, h x w x 3
    h, w = pic.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    vx, vy, angle = strokes(pic.mean(-1))
    vx, vy = vx * calm(x, y), vy * calm(x, y)    # faces stay


def strokes(grey):
    # which way does the brush go? (structure tensor)
    gx = cv2.Sobel(grey, cv2.CV_32F, 1, 0, ksize=5)
    gy = cv2.Sobel(grey, cv2.CV_32F, 0, 1, ksize=5)
    soft = lambda a: cv2.GaussianBlur(a, (0, 0), 13)
    xx, yy, xy = soft(gx * gx), soft(gy * gy), soft(gx * gy)
    a = .5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2
    sure = np.hypot(xx - yy, 2 * xy) / (xx + yy + 1e-6)
    c, s = np.cos(a), np.sin(a)
    flip = np.where(c + .35 * s < 0, -1, 1)      # all one way
    power = soft(np.sqrt(xx + yy))
    power = np.clip(power / np.percentile(power, 60), .15, 1)
    v = flip * (.35 + .65 * sure) * power
    return soft((c * v).astype(np.float32)), \
        soft((s * v).astype(np.float32)), a


def draw(i):
    k = S.pulse[i]
    go = (S.beat[i] - S.beat[0]) / 4             # one cycle a bar
    view = np.zeros_like(pic)
    for half in (0, .5):                         # two copies, faded
        u = (go + half) % 1
        far = float(REACH * (u - .5) * (1 + .5 * k))
        moved = cv2.remap(pic, x - vx * far, y - vy * far,
                          cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_REFLECT)
        view += moved * (1 - abs(2 * u - 1))
    rgb = cv2.resize(view, (S.C, S.R),
                     interpolation=cv2.INTER_AREA)
    light = rgb.mean(-1) / 255
    ch, col = blank(S.R, S.C)
    a = cv2.resize(np.cos(2 * angle), (S.C, S.R))
    b = cv2.resize(np.sin(2 * angle), (S.C, S.R))
    ch[:] = slope(np.arctan2(b, a) / 2)          # a mark a stroke
    ch[light < .10] = '.'
    ch[light > .86] = '#'
    col[:] = rgb * (1.06 + .12 * k) + 10
    return ch, np.clip(col, 0, 255)
