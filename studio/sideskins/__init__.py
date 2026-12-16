#!/usr/bin/env python3
"""The pictures of "pick a side" (studio/sides_video.py): one game, drawn in each account's own hand.

Every skin draws the same facts and nothing else: two halves, each lit and moving only while its own part of the song
is the one being heard, and one member who never stops. A skin is a class with
    Skin(seed, cols, egg_side)      cols: (left rgb, right rgb) 0..255; egg_side 'left' | 'right'
    draw(i, st) -> uint8 (PH, PW, 3)
    egg(i, st)  -> (x, y) in the panel: the top of the one who never stops (the arrow points here)
`st` is the frame as the song has it: on (left lit, right lit), flash (0..1 a side), level (0..1 a side), u (dict L, R,
E: arrays of hop phase by frame, -1 = on the ground), conf (seconds of confetti, -1 none), t (seconds).
The 3D crowd (`sprouts`, the band's own page) lives in sides_video.py: it needs Blender.
One file a skin in this folder (`load()` finds them): its `Skin`, its page `THEME`, and the `CAMPAIGN` it belongs to.
"""
import math, os, random
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
PW, PH = 1080, 810
HOP = 0.3                                   # seconds a hop lasts (the phase arrays count in these)
OFF = (58, 62, 78)                          # a side that is not playing


def height(u):
    """0..1: how high a hop is at phase u (-1 or past 1: on the ground)."""
    return math.sin(math.pi * u) if 0.0 <= u <= 1.0 else 0.0


def at(st, key, i, lag=0):
    a = st['u'][key]; j = i - lag
    return float(a[j]) if 0 <= j < len(a) else -1.0


def shade(col, k):
    return tuple(int(max(0, min(255, c * k))) for c in col)


def confetti(img, st, cols, seed, n=90, size=7):
    """Paper falling over the whole panel, the two sides' colours and white, from st['conf'] seconds on."""
    tc = st.get('conf', -1.0)
    if tc < 0: return
    r = random.Random(seed + 77)
    for k in range(n):
        x0, delay, speed, ph, c = r.uniform(0, PW), r.uniform(0, 1.6), r.uniform(230, 380), r.random() * 6.3, r.choice([cols[0], cols[1], (255, 255, 255)])
        t = tc - delay
        if t < 0: continue
        y = -20 + speed * t
        if y > PH + 20: continue
        x = x0 + 26 * math.sin(2.2 * t + ph); w = size * (0.35 + 0.65 * abs(math.sin(5 * t + ph)))
        cv2.ellipse(img, (int(x), int(y)), (int(max(1, w)), size), math.degrees(ph + 2 * t), 0, 360, c, -1, cv2.LINE_AA)


def load():
    """{name: module} of every skin in this folder. A skin is a module with `Skin` (the class above), `THEME` (its page:
    font, wt, cap, cwt, bg, ink, dim, rule, case, px, palettes {name: (left rgb, right rgb)}) and `CAMPAIGN` (whose it is)."""
    import importlib, pkgutil
    out = {}
    for m in pkgutil.iter_modules([os.path.dirname(os.path.abspath(__file__))]):
        if not m.name.startswith('_'): out[m.name] = importlib.import_module('sideskins.' + m.name)
    return out
