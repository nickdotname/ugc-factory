"""earclub: where everybody stands, which note each one hears, and when the shots change. Shared by prep.py (sound) and scene.py (Blender).
The inside of the ear as a stadium: a spiral terrace, low notes in the middle, high notes on the top rim (as in the real cochlea, uncoiled a little
and with 1 in 20 of its cells). Four cells across, one row and then three, as in the real one."""
import numpy as np
FPS = 30
TURNS = 2.6


def radius(t): return 2.7 + 3.9 * t - .25 * t * t
def rise(t): return 1.15 * t + .36 * t * t
def width(t): return 3.0 - .52 * t
def angle(t): return np.pi / 2 + (t - .2) * 2 * np.pi      # t = .2 is straight ahead (+y): the bass fellow


def crowd(seed=3):
    """One row per cell: t, u (0 the middle .. 1 the rim, by length), x, y, z, yaw (facing the middle), size, row, note in Hz."""
    tt = np.linspace(0, TURNS, 6000); L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(radius(tt)), radius(tt[:-1]) * 2 * np.pi * np.diff(tt)))]); U = L / L[-1]
    rng = np.random.default_rng(seed); out = []; s = .4
    while s < L[-1] - .2:
        t = np.interp(s, L, tt); u = s / L[-1]; size = .5 * (1 - u) ** 1.0 + .2      # the low ones are the long ones, as in the ear
        for k, off in enumerate((-.36, -.02, .19, .40)):
            tj = t + (.5 * (k % 2)) * size * 1.25 / (2 * np.pi * radius(t)) + rng.normal(0, .0012); r = radius(tj) + off * width(tj) + rng.normal(0, .02); a = angle(tj)
            out.append((tj, u, r * np.cos(a), r * np.sin(a), rise(tj), a - np.pi / 2 + rng.normal(0, .12), size * rng.uniform(.93, 1.09), k, 165.4 * (10 ** (2.1 * (.03 + .9 * u)) - .88)))
        s += size * 1.28
    return np.array(out)


def hero(C):
    """The bass fellow: the first row, straight ahead."""
    m = np.where(C[:, 7] == 0)[0]; return int(m[np.argmin(np.abs(C[m, 0] - .2))])
