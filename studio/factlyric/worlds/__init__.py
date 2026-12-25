"""One file per script of studio/factlyric/scripts.py: `World(R)` with FONT, WIDE (how wide the words may be), BIG (their largest size), LEAD
(line height), GLSL (map, mat, sky, back, after), `sfx` [(kind, seconds, how much)] and `at(t)` -> (uniforms, look). See README of the style in docs/brain/styles.md."""
import numpy as np


def ease(t, a, b): x = np.clip((t - a) / max(b - a, 1e-6), 0, 1); return float(x * x * (3 - 2 * x))


def keys(t, ks):
    """A smooth way through [(time, value or vector)]: monotone in time, never past a key."""
    if t <= ks[0][0]: return np.asarray(ks[0][1], float)
    for (a, u), (b, v) in zip(ks, ks[1:]):
        if t < b: k = ease(t, a, b); return np.asarray(u, float) * (1 - k) + np.asarray(v, float) * k
    return np.asarray(ks[-1][1], float)


def hop(x): return max(0., 4 * x * (1 - x)) if 0 <= x <= 1 else 0.
def spring(a, k=8, f=22): return 0. if a < 0 else float(1 - np.exp(-a * k) * np.cos(a * f))
