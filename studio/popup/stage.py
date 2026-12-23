"""How a pop-up book moves. A spread is two pages with an angle th between them; everything standing on it is glued to both, so the angle alone decides
where each panel is. No panel is ever stretched, and all of them lie flat inside the covers at th = 0.

V-fold      two panels glued along lines that leave the gutter at the angle AL, meeting in a crease. The crease must stay square to both glue lines, which
            leaves one direction for it at each th: that is `crease`. Every wall of a spread shares AL, so they fold down in one move and never cross.
ganged      a figure glued to one page beside a wall, held to it by a strut of equal length: it always has the wall's own direction (`at`).
box         a parallelogram across the gutter: its sides follow the bisector of the pages (`box`)."""
import math
import numpy as np

W, H, AL = 1.75, 1.75, math.radians(80)                               # half width and half depth of the open book, the glue angle
Y = np.array([0., 1., 0.])


def mat(x, y, z, o): m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, o; return m
def T(x=0, y=0, z=0): m = np.eye(4); m[:3, 3] = x, y, z; return m
def S(s): return np.diag([s, s, s, 1.])


def R(ax, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); m = np.eye(4); i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[ax]; m[i, i] = m[j, j] = c; m[i, j] = -s; m[j, i] = s; return m


class Spread:
    """left, right: how far each page is turned, in degrees from lying on the right (0) to lying on the left (180)."""
    def __init__(self, left=180., right=0.):
        l, r = math.radians(left), math.radians(right); self.uL = np.array([math.cos(l), 0, math.sin(l)]); self.uR = np.array([math.cos(r), 0, math.sin(r)]); self.th = left - right
        b = math.radians((left + right) / 2); self.b = np.array([math.cos(b), 0, math.sin(b)]); h = math.radians(self.th / 2)
        c = math.cos(AL) * self.b - math.sin(AL) * math.cos(h) * Y; self.c = c / np.linalg.norm(c)                     # square to both glue lines
        aR = math.sin(AL) * self.uR + math.cos(AL) * Y; aL = math.sin(AL) * self.uL + math.cos(AL) * Y; self.xR, self.xL = aR, -aL
        self.FR = mat(self.xR, self.c, np.cross(self.xR, self.c), (0, 0, 0)); self.FL = mat(self.xL, self.c, np.cross(self.xL, self.c), (0, 0, 0))
        self.PR = mat(self.uR, Y, np.cross(self.uR, Y), (0, 0, 0)); self.PL = mat(-self.uL, Y, np.cross(-self.uL, Y), (0, 0, 0))

    def wall(self, y0): return T(0, y0, 0) @ self.FL, T(0, y0, 0) @ self.FR
    def at(self, x, y, side=None):
        """A figure standing at page point (x, y), parallel to that side's panels."""
        r = x >= 0 if side is None else side == 'R'; P = (self.PR if r else self.PL)[:3, :3] @ np.array([x, y, 0.]); F = (self.FR if r else self.FL).copy(); F[:3, 3] = P; return F
    def page(self, x, y, side=None): r = x >= 0 if side is None else side == 'R'; return (self.PR if r else self.PL) @ T(x, y, 0)
    def box(self, a, h, y): return [mat(self.uR if s > 0 else -self.uL, self.b, np.cross(self.uR if s > 0 else -self.uL, self.b), s * a * (self.uR if s > 0 else -self.uL) * 1. + y * Y) for s in (-1, 1)], self.b * h


# ---------------------------------------------------------------- time
def cl(x, a=0., b=1.): return a if x < a else b if x > b else x
def ease(t, a, b): u = cl((t - a) / (b - a)); return u * u * (3 - 2 * u)
def io(t, a, b): u = cl((t - a) / (b - a)); return u * u * u * (u * (6 * u - 15) + 10)


def spring(t, a, f=3.4, z=.24):
    """0 to 1 from the time a, past it, and back: a card on a paper spring."""
    if t <= a: return 0.
    u = (t - a) * f * 2 * math.pi; k = math.sqrt(1 - z * z); return 1 - math.exp(-z * u) * (math.cos(k * u) + z / k * math.sin(k * u))


def path(keys, t):
    """Monotone-free cubic through keys [(t, vector)], with the slope at each key from its neighbours: a hand that never stops dead."""
    ts = [k[0] for k in keys]; v = [np.asarray(k[1], float) for k in keys]; n = len(ts)
    if t <= ts[0]: return v[0] + (v[1] - v[0]) / (ts[1] - ts[0]) * (t - ts[0])
    if t >= ts[-1]: return v[-1]
    i = max(j for j in range(n - 1) if ts[j] <= t); d = lambda j: (v[j + 1] - v[j]) / (ts[j + 1] - ts[j])
    def m(j):
        if j == 0: return d(0)
        if j == n - 1: return d(n - 2) * 0
        a, b = d(j - 1), d(j); ha, hb = ts[j] - ts[j - 1], ts[j + 1] - ts[j]; g = (a * hb + b * ha) / (ha + hb); lim = 1.6 * np.minimum(abs(a), abs(b)) + .15 * np.maximum(abs(a), abs(b)); return np.clip(g, -lim, lim)
    h = ts[i + 1] - ts[i]; u = (t - ts[i]) / h; return (2 * u ** 3 - 3 * u * u + 1) * v[i] + (u ** 3 - 2 * u * u + u) * h * m(i) + (-2 * u ** 3 + 3 * u * u) * v[i + 1] + (u ** 3 - u * u) * h * m(i + 1)
