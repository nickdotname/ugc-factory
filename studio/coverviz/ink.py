"""The few helpers every cover-art scene's code calls (studio/coverviz/*.py), kept short so the code panel reads well.

A scene draws on a grid of letter cells (R rows x C columns). It fills two arrays: `ch`, the letter in each cell
(a numpy array of single characters) and `col`, its colour (R x C x 3, 0..255). Space is an empty cell.
"""
import numpy as np

CW, CH = 14, 26          # a letter cell in pixels (set by engine.py)


def grid(R, C):
    """Cell centres in picture units: x from 0 to 1 across, y from 0 down (same unit, so circles are round)."""
    y, x = np.mgrid[0:R, 0:C].astype(np.float32)
    return (x + 0.5) / C, (y + 0.5) * CH / (C * CW)


def blank(R, C):
    return np.full((R, C), ' ', '<U1'), np.zeros((R, C, 3), np.float32)


def slope(angle):
    """The line letter for a direction (radians, 0 = across): - / | \\ ."""
    a = np.mod(np.degrees(angle), 180)
    return np.where((a < 22.5) | (a >= 157.5), '-', np.where(a < 67.5, '\\', np.where(a < 112.5, '|', '/')))


def ramp(v, letters=' .:-=+*#%@'):
    """A letter for each brightness 0..1: few letters, heavy at the top."""
    k = np.clip((np.asarray(v) * (len(letters) - 1) + 0.5).astype(int), 0, len(letters) - 1)
    return np.array(list(letters))[k]


def mix(a, b, t):
    """Colours a -> b by t (arrays or (r, g, b) tuples; t broadcasts)."""
    a = np.asarray(a, np.float32); b = np.asarray(b, np.float32); t = np.asarray(t, np.float32)[..., None]
    return a * (1 - t) + b * t


def lit(colour, k):
    """A colour made dimmer or brighter by k, one number a cell."""
    return np.asarray(colour, np.float32) * np.asarray(k, np.float32)[..., None]


def paint(ch, col, where, letter, colour):
    """Put a letter (one, or an array like `where`) and a colour into the cells where `where` is true."""
    ch[where] = letter if np.ndim(letter) == 0 else np.asarray(letter)[where]
    c = np.asarray(colour, np.float32)
    col[where] = c if c.ndim == 1 else c[where]


def noise(x, y, t=0.0, seed=0, octaves=4):
    """Smooth 0..1 noise from a few rotated sine waves per octave (cheap, no tables, the same on every machine)."""
    r = np.random.default_rng(seed); out = np.zeros_like(x, np.float32); amp, tot = 1.0, 0.0
    for o in range(octaves):
        f = 3.0 * 2 ** o
        for _ in range(3):
            a = r.uniform(0, np.pi); ph = r.uniform(0, 2 * np.pi); sp = r.uniform(-1, 1)
            out += amp * np.sin(f * (x * np.cos(a) + y * np.sin(a)) + ph + sp * t)
        tot += 3 * amp; amp *= 0.5
    return 0.5 + 0.5 * out / tot * 1.6


def ring(d, r, w):
    """1 on a ring of radius r and half-width w around a distance field d, falling off to 0."""
    return np.clip(1 - np.abs(d - r) / w, 0, 1)
