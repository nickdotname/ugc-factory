#!/usr/bin/env python3
"""Sliced clay: a rolled cane cut on the beat, and the picture inside it moves (digital.petri.dish, style `cane`).

    python studio/cane_video.py SONG_DIR SEED OUT.mp4               (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/cane_video.py SONG_DIR SEED SHEET.png --frames 0,20,60

Clay canes (millefiori, rock candy) are built so the same picture runs through the whole roll, and people watch them being
sliced for exactly that. Here the picture changes a little along the roll, so every slice is a frame: cut fast enough,
the roll plays a film. A thin steel blade lands on every beat (a full cleaver until its flat hid the scene and flashed it grey eight times a second), the slice tips off the edge of the board, and the new face
is the next frame. One cut a beat for the first bars, then two a beat, then the blade
stops on a bar line on the picture it began with (so the reel loops).

Everything is drawn here: the pictures are vector shapes pressed into clay (seams, a hand-rolled wobble), the roll, the board,
the blade and the falling slices are ray traced (numba, analytic shapes, area light, motion blur on the blade).
Knobs: roll (the picture in the clay), clay (its colours), line (the top line, or none).
"""
import json, math, os, random, subprocess, sys, time
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from numba import njit, prange

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
RW, RH = 810, 1440                       # traced at 3/4 size, then enlarged: the words stay full size
SPP = int(os.environ.get('CQ_CANE_SPP', '8'))
TEX = 640                                # one slice's picture, px
TH = 0.17                                # a slice's thickness (the roll's radius is 1)
CUT = 0.05                               # the blade's plane, just clear of the board's edge (z = 0)

ROLLS = ['moon', 'eye', 'bloom', 'koi', 'sprout']
# ground, ring, ring 2, ink, then four picture colours
CLAYS = {'candy':  [(250, 236, 214), (236, 72, 106), (255, 250, 242), (58, 34, 66), (255, 176, 46), (64, 190, 190), (240, 96, 72), (96, 176, 84)],
         'night':  [(30, 40, 92), (246, 196, 74), (18, 24, 58), (12, 14, 34), (252, 238, 196), (98, 134, 232), (232, 92, 140), (88, 190, 150)],
         'garden': [(196, 226, 206), (226, 92, 66), (250, 244, 226), (40, 62, 54), (250, 190, 60), (72, 142, 196), (232, 116, 150), (62, 136, 74)],
         'lilac':  [(222, 206, 244), (104, 70, 176), (252, 246, 255), (48, 30, 84), (255, 196, 84), (84, 170, 220), (236, 100, 150), (92, 178, 132)]}
BACK = {'candy': ((0.98, 0.74, 0.62), (0.80, 0.36, 0.36)), 'night': ((0.30, 0.36, 0.66), (0.06, 0.07, 0.18)),
        'garden': ((0.66, 0.84, 0.74), (0.18, 0.40, 0.36)), 'lilac': ((0.80, 0.70, 0.96), (0.34, 0.24, 0.56))}
LINES = ['every slice is a frame', 'the picture inside it moves', 'cut it fast enough and it plays', 'one roll of clay, one short film',
         'there is a film inside this roll']


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


# ------------------------------------------------------------------------------------------------- the pictures
class Pen:
    """Clay shapes on one slice, in units of the roll's radius (x right, y up), drawn at twice the size."""

    def __init__(self, ground):
        self.n = TEX * 2; self.im = np.empty((self.n, self.n, 3), np.uint8); self.im[:] = ground

    def P(self, pts): return np.round((np.stack([np.asarray(pts, float)[:, 0], -np.asarray(pts, float)[:, 1]], 1) * 0.5 + 0.5) * self.n * 16).astype(np.int32)

    def poly(self, pts, col, seam=0):
        p = [self.P(pts)]
        if seam: cv2.polylines(self.im, p, True, tuple(int(c * 0.55) for c in col), int(self.n * seam), cv2.LINE_AA, 4)
        cv2.fillPoly(self.im, p, tuple(int(c) for c in col), cv2.LINE_AA, 4)

    def disc(self, x, y, r, col, seam=0, ry=None, rot=0.0):
        t = np.linspace(0, 2 * np.pi, 90)[:-1]; a, b = r * np.cos(t), (ry or r) * np.sin(t)
        self.poly(np.stack([x + a * math.cos(rot) - b * math.sin(rot), y + a * math.sin(rot) + b * math.cos(rot)], 1), col, seam)

    def line(self, pts, w, col): cv2.polylines(self.im, [self.P(pts)], False, tuple(int(c) for c in col), max(1, int(self.n * w / 2)), cv2.LINE_AA, 4)


def petal(cx, cy, a, L, w):
    t = np.linspace(0, np.pi, 24); x = L * (1 - np.cos(t)) / 2; y = w * np.sin(t) ** 0.8 * (0.6 + 0.4 * x / max(L, 1e-6))
    q = np.r_[np.stack([x, y], 1), np.stack([x, -y], 1)[::-1]]; c, s = math.cos(a), math.sin(a)
    return np.stack([cx + q[:, 0] * c - q[:, 1] * s, cy + q[:, 0] * s + q[:, 1] * c], 1)


def mix(a, b, u): return tuple(a[k] + (b[k] - a[k]) * u for k in range(3))
def smooth(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def picture(roll, C, u):
    """The face of the slice at u (0..1, once round the film)."""
    ground, _, _, ink, c1, c2, c3, c4 = C; p = Pen(ground); T = 2 * math.pi
    if roll in ('moon', 'bloom', 'sprout'): u = (u + 0.5) % 1.0    # frame 0 is the cover: the full moon, the open flower
    if roll == 'moon':                                             # the moon through its month, over a sea with a boat
        sky = mix(C[5], ink, 0.35 + 0.35 * math.cos(T * u)); p.disc(0, 0, 1.2, sky)
        for k in range(9):
            a = 2.399 * k + 1; r = 0.3 + 0.07 * k; tw = 0.022 + 0.014 * math.sin(T * (3 * u + k * 0.37))
            if r * math.sin(a) > -0.1: p.disc(r * math.cos(a), r * math.sin(a), max(0.012, tw), C[4])
        x, y, R = 0, 0.22, 0.36; ph = T * u; p.disc(x, y, R + 0.035, mix(sky, C[4], 0.35)); p.disc(x, y, R, mix(ink, sky, 0.35))
        t = np.linspace(-np.pi / 2, np.pi / 2, 40); side = 1 if math.sin(ph) >= 0 else -1       # lit limb, then the terminator
        lit = np.r_[np.stack([side * R * np.cos(t), R * np.sin(t)], 1), np.stack([side * math.cos(ph) * R * np.cos(t), R * np.sin(t)], 1)[::-1]]
        p.poly(lit + (x, y), C[4])
        for j, (yy, col) in enumerate(((-0.34, C[5]), (-0.5, mix(C[5], ink, 0.35)), (-0.68, mix(C[5], ink, 0.6)))):
            xs = np.linspace(-1.1, 1.1, 80); p.poly(np.r_[np.stack([xs, yy + 0.045 * np.sin(7 * xs + T * (u * (2 + j)) * (1 if j % 2 else -1) + j)], 1), [(1.1, -1.2), (-1.1, -1.2)]], col, 0.004)
            if j == 0:
                bx = -0.34 + 0.68 * u; by = -0.36 + 0.03 * math.sin(T * 3 * u); r = 0.12 * math.sin(T * 3 * u)
                q = lambda pts: [(bx + a * math.cos(r) - b * math.sin(r), by + a * math.sin(r) + b * math.cos(r)) for a, b in pts]
                p.poly(q([(-.15, .03), (.17, .03), (.1, -.09), (-.09, -.09)]), C[1]); p.poly(q([(.0, .06), (.0, .33), (.15, .06)]), C[4]); p.poly(q([(-.03, .06), (-.03, .27), (-.13, .06)]), C[6])
    elif roll == 'eye':                                            # it looks left, right, blinks, and the iris breathes
        gaze = 0.17 * (smooth((u - .08) / .08) * -1 + 2 * smooth((u - .28) / .1) - smooth((u - .5) / .08))
        lid = 1 - 0.97 * max(max(0, 1 - abs(u - k) / 0.045) for k in (0.62, 0.74, 0.92)); up = 0.03 * math.sin(T * 2 * u)
        for k in range(14):                                        # lashes, as rays
            a = T * k / 14 + 0.1 * math.sin(T * u); p.poly(petal(0.62 * math.cos(a), 0.5 * math.sin(a), a, 0.3, 0.05), C[1 if k % 2 else 5], 0.004)
        t = np.linspace(0, np.pi, 50); open_ = 0.44 * max(0.03, lid); shp = np.r_[np.stack([-0.72 * np.cos(t), open_ * np.sin(t) ** 0.9], 1), np.stack([0.72 * np.cos(t), -open_ * 0.92 * np.sin(t) ** 0.9], 1)]
        full = np.r_[np.stack([-0.78 * np.cos(t), 0.52 * np.sin(t) ** .9], 1), np.stack([0.78 * np.cos(t), -0.5 * np.sin(t) ** .9], 1)]
        p.poly(full, C[3]); base = p.im.copy(); p.poly(full * 0.95, mix(C[6], ground, 0.35)); lidim = p.im.copy(); p.im = lidim.copy(); p.poly(shp, C[2])
        r = 0.33; pr = 0.13 + 0.05 * math.sin(T * 2 * u); p.disc(gaze, up, r + 0.02, C[3]); p.disc(gaze, up, r, C[5])
        for k in range(18): a = T * (k / 18 + u / 3); p.poly(petal(gaze + pr * math.cos(a), up + pr * math.sin(a), a, r - pr, 0.024), C[4] if k % 2 else C[7])
        p.disc(gaze, up, pr, C[3]); p.disc(gaze - 0.09, up + 0.11, 0.055, (255, 255, 255))
        m = np.zeros((p.n, p.n), np.uint8); cv2.fillPoly(m, [p.P(shp)], 255, cv2.LINE_AA, 4); m = m[..., None] / 255.0
        p.im = (p.im * m + lidim * (1 - m)).astype(np.uint8); p.line(np.r_[shp, shp[:1]], 0.03, C[3])
    elif roll == 'bloom':                                          # a bud opens into a dahlia, ring by ring, and closes
        o = 0.5 - 0.5 * math.cos(T * u)
        for j, (rad, n, col) in enumerate(((0.86, 14, C[7]), (0.74, 12, C[1]), (0.58, 11, C[6]), (0.42, 9, C[4]), (0.27, 7, C[2]))):
            g = smooth(o * 1.9 - 0.18 * (4 - j)); L = rad * (0.22 + 0.78 * g)
            for k in range(n): p.poly(petal(0, 0, T * (k / n) + 0.35 * j + 0.5 * T * u / n * (1 if j % 2 else -1) * 2, L, L * 1.9 / n + 0.01), col if k % 2 else mix(col, C[3], 0.13), 0.005)
        p.disc(0, 0, 0.1 + 0.04 * o, C[3]); p.disc(0, 0, 0.06 + 0.03 * o, C[4])
    elif roll == 'koi':                                            # two fish chasing each other round a lily pad
        p.disc(0, 0, 1.2, mix(C[5], ground, 0.25))
        for k in range(3): r = (u * 2 + k / 3) % 1.0; q = p.n; cv2.circle(p.im, (q // 2, q // 2), int(q * 0.5 * r), tuple(int(c) for c in mix(mix(C[5], ground, .25), (255, 255, 255), 0.5 * (1 - r))), max(1, int(q * 0.006)), cv2.LINE_AA)
        t = np.linspace(0.3, T - 0.3, 60) + T * u / 4; p.poly(np.r_[np.stack([0.2 * np.cos(t), 0.2 * np.sin(t)], 1), [(0, 0)]], C[7], 0.004)
        for f in range(2):
            s = np.linspace(0, 1, 26); a0 = -T * 2 * u + math.pi * f; a = a0 + 1.5 * s; wob = 0.045 * np.sin(9 * s - T * 10 * u) * (0.3 + s)
            R = 0.57 + wob; cx = np.stack([R * np.cos(a), R * np.sin(a)], 1); d = np.gradient(cx, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); nn = np.stack([-d[:, 1], d[:, 0]], 1)
            wd = 0.155 * np.sin(np.pi * np.clip(s * 0.86 + 0.12, 0, 1)) ** 0.7 * (1 - 0.75 * s); col, spot = ((C[2], C[1]) if f == 0 else (C[4], C[2]))
            for sd in (1, -1): b = 7; e = cx[b] + nn[b] * sd * 0.10; p.poly([tuple(e), tuple(e + nn[b] * sd * 0.17 + d[b] * 0.17), tuple(cx[b + 5] + nn[b + 5] * sd * 0.08)], mix(col, C[3], 0.12), 0.003)
            tl = cx[-1]; fl = 0.09 * math.sin(T * 10 * u + 1); p.poly([tuple(tl - d[-1] * 0.05), tuple(tl + d[-1] * 0.24 + nn[-1] * (0.15 + fl)), tuple(tl + d[-1] * 0.12 + nn[-1] * fl), tuple(tl + d[-1] * 0.24 - nn[-1] * (0.15 - fl))], mix(col, C[3], 0.1), 0.003)
            p.poly(np.r_[cx + nn * wd[:, None], (cx - nn * wd[:, None])[::-1]], col, 0.005)
            for m_, r in ((6, .085), (12, .07), (17, .045)): p.disc(cx[m_][0], cx[m_][1], r, spot, 0, r * 0.75, float(a[m_]))
            for sd in (1, -1): e = cx[2] + nn[2] * sd * 0.06; p.disc(e[0], e[1], 0.022, C[3])
    else:                                                          # sprout: the sun goes over, a plant grows, flowers, and goes back into its seed
        day = 0.5 - 0.5 * math.cos(T * u); p.disc(0, 0, 1.2, mix(mix(C[5], C[3], 0.55), mix(C[5], (255, 255, 255), 0.45), day))
        a = math.pi * (1.4 - 1.8 * u); sx, sy = 0.68 * math.cos(a), -0.1 + 0.72 * math.sin(a)
        for k in range(10): p.poly(petal(sx, sy, T * k / 10 + T * u, 0.26, 0.03), C[4])
        p.disc(sx, sy, 0.16, C[4], 0.004)
        g = smooth(min(u / 0.55, (1.0 - u) / 0.22)); xs = np.linspace(-1.1, 1.1, 60)
        p.poly(np.r_[np.stack([xs, -0.5 + 0.05 * np.cos(3 * xs)], 1), [(1.1, -1.2), (-1.1, -1.2)]], mix(C[3], C[1], 0.32), 0.005)
        for k in range(8): p.disc(-0.7 + 0.2 * k, -0.68 - 0.07 * (k % 3), 0.035, mix(C[3], C[4], 0.45))
        top = -0.47 + 0.86 * g; sw = 0.09 * math.sin(T * 2 * u); ys = np.linspace(-0.47, top, 20); q = (ys + 0.47) / 0.86; st = np.stack([sw * q ** 2 + 0.05 * np.sin(4 * q), ys], 1)
        if g > 0.03: p.line(st, 0.055, C[7])
        for k, h in enumerate((0.24, 0.42, 0.62)):
            gg = smooth((g - h) / 0.25)
            if gg > 0.02:
                y = -0.47 + 0.86 * h; x = float(np.interp(y, st[:, 1], st[:, 0]))
                for sd in ((1, -1) if k != 1 else (-1, 1)): p.poly(petal(x, y, math.pi / 2 - sd * (1.05 - 0.2 * k), 0.36 * gg, 0.09 * gg), C[7] if sd > 0 else mix(C[7], C[3], 0.2), 0.004)
        fl = smooth((g - 0.78) / 0.2); hx, hy = st[-1]
        if fl > 0.02:
            for k in range(9): p.poly(petal(hx, hy, T * k / 9 + 0.3 * math.sin(T * u), 0.3 * fl, 0.075 * fl), C[1] if k % 2 else C[6], 0.004)
            p.disc(hx, hy, 0.1 * fl, C[4], 0.004)
        elif g > 0.05: p.disc(hx, hy, 0.05, C[7])
    return p.im


def textures(roll, clay, steps, seed):
    """Every slice's picture, pressed into the roll: rings round it, a hand-rolled wobble that runs through the whole
    roll, a little of its own on each slice, faint knife marks and grain. (steps, TEX, TEX, 3) linear 0..1."""
    C = CLAYS[clay]; g = np.random.default_rng(seed); n = TEX * 2
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); X, Y = (xx - n / 2) / (n / 2), (yy - n / 2) / (n / 2)
    nz = lambda s, z: cv2.GaussianBlur(cv2.resize(z.standard_normal((n // 8, n // 8)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC), (0, 0), s)
    unit = lambda a: a / (a.std() + 1e-6)
    wx, wy = unit(nz(60, g)), unit(nz(60, g)); wx2, wy2 = unit(nz(60, g)), unit(nz(60, g)); ang = np.arctan2(Y, X); out = np.empty((steps, TEX, TEX, 3), np.float32)
    grain = unit(cv2.GaussianBlur(g.standard_normal((TEX, TEX)).astype(np.float32), (0, 0), 0.9))
    for s in range(steps):
        th = 2 * np.pi * s / steps; ax = 7.0 * wx + 2.6 * (wx2 * math.cos(th) + wy2 * math.sin(th)); ay = 7.0 * wy + 2.6 * (wy2 * math.cos(th) - wx2 * math.sin(th))
        k = 1 / 0.80; mx = (xx - n / 2) * k + n / 2 + ax; my = (yy - n / 2) * k + n / 2 + ay
        im = cv2.remap(picture(roll, C, s / steps), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        r = np.hypot(X + ax / n * 0.8, Y + ay / n * 0.8)
        def ring(a, b, col): m = (np.clip((r - a) * n / 3, 0, 1) * np.clip((b - r) * n / 3, 0, 1))[..., None]; im[:] = im * (1 - m) + np.array(col, np.float32) * m
        ring(0.795, 0.815, C[3]); ring(0.815, 0.865, C[2])
        stripe = (np.floor((ang / (2 * np.pi) + 0.5) * 24) % 2 == 0)[..., None]
        m = np.clip((r - 0.865) * n / 3, 0, 1)[..., None]; im = im * (1 - m) + np.where(stripe, np.array(C[1], np.float32), np.array(C[2], np.float32)) * m
        ring(0.858, 0.872, C[3])
        im = cv2.resize(im, (TEX, TEX), interpolation=cv2.INTER_AREA) / 255.0
        out[s] = np.clip(im, 0, 1) ** 2.2 * (1 + 0.035 * grain[..., None])
    return out


# ------------------------------------------------------------------------------------------------- the tracer
@njit(cache=True, fastmath=True)
def _cyl(ox, oy, oz, dx, dy, dz, z0, z1):
    """Ray against a cylinder of radius 1 along z between z0 and z1. (t, part): 0 none, 1 front cap (z1), 2 back cap, 3 side."""
    best = 1e9; part = 0
    if abs(dz) > 1e-9:
        for k in range(2):
            t = ((z1 if k == 0 else z0) - oz) / dz
            if 1e-4 < t < best:
                x = ox + t * dx; y = oy + t * dy
                if x * x + y * y < 1.0: best = t; part = 1 + k
    a = dx * dx + dy * dy
    if a > 1e-12:
        b = ox * dx + oy * dy; c = ox * ox + oy * oy - 1.0; q = b * b - a * c
        if q > 0:
            t = (-b - math.sqrt(q)) / a
            if 1e-4 < t < best:
                z = oz + t * dz
                if z0 <= z <= z1: best = t; part = 3
    return best, part


@njit(cache=True, fastmath=True)
def _box(ox, oy, oz, dx, dy, dz, b):
    """Ray against a box b = (x0, x1, y0, y1, z0, z1): (t, face axis, sign), t 1e9 when missed."""
    t0, t1, ax, sg = -1e9, 1e9, 0, 1.0
    for k in range(3):
        o = ox if k == 0 else oy if k == 1 else oz; d = dx if k == 0 else dy if k == 1 else dz
        lo, hi = b[2 * k], b[2 * k + 1]
        if abs(d) < 1e-9:
            if o < lo or o > hi: return 1e9, 0, 1.0
            continue
        a, c = (lo - o) / d, (hi - o) / d; s = -1.0
        if a > c: a, c = c, a; s = 1.0
        if a > t0: t0 = a; ax = k; sg = s
        if c < t1: t1 = c
    if t0 > t1 or t0 < 1e-4: return 1e9, 0, 1.0
    return t0, ax, sg


@njit(cache=True, fastmath=True)
def _hit(ox, oy, oz, dx, dy, dz, front, board, blade, spine, sl, nsl):
    """What the ray meets first: (t, what, sub, slice). what 1 roll, 2 slice, 3 board, 4 blade, 5 spine."""
    best, what, sub, idx = 1e9, 0, 0, 0
    t, p = _cyl(ox, oy, oz, dx, dy, dz, -9.0, front)
    if p: best, what, sub = t, 1, p
    t, ax, sg = _box(ox, oy, oz, dx, dy, dz, board)
    if t < best: best, what, sub = t, 3, ax
    t, ax, sg = _box(ox, oy, oz, dx, dy, dz, blade)
    if t < best: best, what, sub = t, 4, ax
    t, ax, sg = _box(ox, oy, oz, dx, dy, dz, spine)
    if t < best: best, what, sub = t, 5, ax
    for j in range(nsl):                                                      # a slice: a short cylinder, moved and turned about x
        cy, cz, c, s, _k = sl[j, 0], sl[j, 1], sl[j, 2], sl[j, 3], sl[j, 4]
        py, pz = oy - cy, oz - cz
        t, p = _cyl(ox, py * c + pz * s, -py * s + pz * c, dx, dy * c + dz * s, -dy * s + dz * c, -TH / 2, TH / 2)
        if p and t < best: best, what, sub, idx = t, 2, p, j
    return best, what, sub, idx


@njit(cache=True, fastmath=True)
def _tex(T, k, x, y, out):
    n = T.shape[1]; u = min(max((x * 0.5 + 0.5) * n - 0.5, 0.0), n - 1.001); v = min(max((0.5 - y * 0.5) * n - 0.5, 0.0), n - 1.001)
    i, j = int(v), int(u); f, g = v - i, u - j
    for c in range(3): out[c] = (T[k, i, j, c] * (1 - g) + T[k, i, j + 1, c] * g) * (1 - f) + (T[k, i + 1, j, c] * (1 - g) + T[k, i + 1, j + 1, c] * g) * f


@njit(cache=True, parallel=True, fastmath=True)
def trace(rw, rh, spp, T, wood, state, sl, nsl, board, back0, back1, cam, foc, jit):
    """state[s] = (front of the roll, first slice's number, blade's edge height) at sub-time s; sl[s, j] the falling slices."""
    img = np.zeros((rh, rw, 3), np.float32); K_ = T.shape[0]
    cy, cz, ca, sa = cam
    for py in prange(rh):
        alb = np.zeros(3, np.float32)
        for px in range(rw):
            for s in range(spp):
                h = (px * 73856093) ^ (py * 19349663) ^ (s * 83492791); h = (h ^ (h >> 13)) * 1274126177 & 0x7fffffff
                r1 = (h & 1023) / 1023.0; r2 = ((h >> 10) & 1023) / 1023.0
                u = (px + jit[s, 0] - rw / 2) / (rw / 2) / foc; v = (rh / 2 - py - jit[s, 1]) / (rw / 2) / foc
                dx, dy, dz = u, v, -1.0; dy, dz = dy * ca + dz * sa, -dy * sa + dz * ca; q = 1 / math.sqrt(dx * dx + dy * dy + dz * dz); dx *= q; dy *= q; dz *= q
                front = state[s, 0]; first = int(state[s, 1]); eb = state[s, 2]
                blade = (-1.62, 1.62, eb, eb + 0.26, CUT - 0.016, CUT + 0.016); spine = (-1.66, 1.66, eb + 0.22, eb + 0.34, CUT - 0.07, CUT + 0.07)
                t, what, sub, j = _hit(0.0, cy, cz, dx, dy, dz, front, board, blade, spine, sl[s], nsl)
                if what == 0:                                                 # the backdrop: a lit paper sweep
                    g = min(1.0, max(0.0, 0.5 + 0.5 * v * foc / 1.78)); w = math.exp(-((u * foc + 0.35) ** 2 + (v * foc - 0.5) ** 2) * 0.55)
                    for c in range(3): img[py, px, c] += back1[c] + (back0[c] - back1[c]) * (0.25 * g + 0.75 * w)
                    continue
                x = t * dx; y = cy + t * dy; z = cz + t * dz; nx, ny, nz = 0.0, 0.0, 1.0; spec = 0.10; metal = 0.0
                if what == 1 or what == 2:
                    if what == 1: lx, ly, lz = x, y, z; k = first; zz = front - z
                    else:
                        c_, s_ = sl[s, j, 2], sl[s, j, 3]; qy, qz = y - sl[s, j, 0], z - sl[s, j, 1]; lx, ly, lz = x, qy * c_ + qz * s_, -qy * s_ + qz * c_
                        k = int(sl[s, j, 4]); zz = TH / 2 - lz
                    rr = math.sqrt(lx * lx + ly * ly)
                    if sub == 3:
                        kk = (k + int(max(0.0, zz) / TH)) % K_; _tex(T, kk, lx * 0.955, ly * 0.955, alb); a, b, c2 = lx, ly, 0.0
                        f = (max(0.0, zz) / TH) % 1.0
                        if what == 1 and zz > 0.01: pass
                    else:
                        kk = (k if sub == 1 else k + 1) % K_; _tex(T, kk, lx, ly, alb); a, b, c2 = 0.0, 0.0, (1.0 if sub == 1 else -1.0)
                        if rr > 0.965:                                        # a soft rounded edge
                            e = (rr - 0.965) / 0.035; a, b, c2 = lx * e, ly * e, c2 * math.sqrt(max(0.05, 1 - e * e))
                        w = 0.02 * math.sin(38 * (lx * 0.94 + ly * 0.34) + 7 * math.sin(3 * ly)); a += w * 0.94; b += w * 0.34      # the blade's drag marks
                        spec = 0.16
                    if what == 1: nx, ny, nz = a, b, c2
                    else: nx, ny, nz = a, b * c_ - c2 * s_, b * s_ + c2 * c_
                elif what == 3:
                    if sub == 1: iu = int((x + 4) * 128) % wood.shape[1]; iv = int((z + 20) * 128) % wood.shape[0]; nx, ny, nz = 0.0, 1.0, 0.0
                    else: iu = int((x + 4) * 128) % wood.shape[1]; iv = int((y * 0.35 + 20) * 128) % wood.shape[0]; nx, ny, nz = (0.0, 0.0, 1.0) if sub == 2 else ((1.0 if x > 0 else -1.0), 0.0, 0.0)
                    for c in range(3): alb[c] = wood[iv, iu, c]
                    spec = 0.05
                else:
                    metal = 1.0; nx, ny, nz = 0.0, 0.0, 1.0
                    if sub == 1: nx, ny, nz = 0.0, (1.0 if dy < 0 else -1.0), 0.0
                    if what == 4 and y - eb < 0.16: ny, nz = -0.42, 0.907     # the ground bevel
                    alb[0] = 0.62; alb[1] = 0.64; alb[2] = 0.68
                q = 1 / math.sqrt(nx * nx + ny * ny + nz * nz + 1e-12); nx *= q; ny *= q; nz *= q
                if nx * dx + ny * dy + nz * dz > 0 and what != 1 and what != 2: nx, ny, nz = -nx, -ny, -nz
                ex, ey, ez = x + nx * 0.004, y + ny * 0.004, z + nz * 0.004
                a = 6.2832 * r1; rad = 0.20 * math.sqrt((s + r2) / spp)       # the key: a big soft box up on the left, in front
                Lx, Ly, Lz = -0.50 + rad * math.cos(a), 0.66 + rad * math.sin(a), 0.60; q = 1 / math.sqrt(Lx * Lx + Ly * Ly + Lz * Lz); Lx *= q; Ly *= q; Lz *= q
                nl = nx * Lx + ny * Ly + nz * Lz; sh = 0.0
                if nl > 0:
                    t2, w2, _a, _b = _hit(ex, ey, ez, Lx, Ly, Lz, front, board, blade, spine, sl[s], nsl); sh = nl if w2 == 0 else 0.0
                # open sky, or something close overhead: one ray about the normal
                a = 6.2832 * r2; c3 = math.sqrt(1 - (s + r1) / spp); s3 = math.sqrt(max(0.0, 1 - c3 * c3))
                if abs(nz) < 0.9: q = 1 / math.sqrt(nx * nx + ny * ny); tx, ty, tz = -ny * q, nx * q, 0.0
                else: q = 1 / math.sqrt(ny * ny + nz * nz); tx, ty, tz = 0.0, nz * q, -ny * q
                bx, by, bz = ny * tz - nz * ty, nz * tx - nx * tz, nx * ty - ny * tx
                rx = nx * c3 + s3 * (tx * math.cos(a) + bx * math.sin(a)); ry = ny * c3 + s3 * (ty * math.cos(a) + by * math.sin(a)); rz = nz * c3 + s3 * (tz * math.cos(a) + bz * math.sin(a))
                t2, w2, _a, _b = _hit(ex, ey, ez, rx, ry, rz, front, board, blade, spine, sl[s], nsl); ao = 1.0 if t2 > 1.6 else 0.25 + 0.75 * t2 / 1.6
                sky = (0.30 + 0.12 * ry) * ao
                hx, hy, hz = Lx - dx, Ly - dy, Lz - dz; q = 1 / math.sqrt(hx * hx + hy * hy + hz * hz); hh = max(0.0, (nx * hx + ny * hy + nz * hz) * q)
                if metal:                                                     # brushed steel: a soft box, a dark floor, streaks along the blade
                    kx, ky, kz = dx - 2 * (dx * nx + dy * ny + dz * nz) * nx, dy - 2 * (dx * nx + dy * ny + dz * nz) * ny, dz - 2 * (dx * nx + dy * ny + dz * nz) * nz
                    st = 0.04 * math.sin(y * 410 + 3 * math.sin(y * 37)) + 0.03 * math.sin(y * 173)
                    e = 0.20 + 0.55 * math.exp(-((kx + 0.32 + st) ** 2 * 7 + (ky - 0.05) ** 2 * 5)) + 0.30 * max(0.0, ky) + st + 0.25 * math.exp(-((kx - 0.42) ** 2) * 60)
                    for c in range(3): img[py, px, c] += e * (0.55 + 0.45 * (sh > 0)) * (0.94 + 0.03 * c)
                else:
                    sp = spec * hh ** 42 * (sh > 0) + 0.35 * spec * hh ** 8 * (sh > 0)
                    for c in range(3): img[py, px, c] += alb[c] * (1.02 * sh + sky + 0.05 * (1 - ao) * alb[c]) + sp
            for c in range(3): img[py, px, c] /= spp
    return img


def wood_tex(seed):
    g = np.random.default_rng(seed); n = 1024; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    a = cv2.resize(g.standard_normal((16, 64)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC); b = cv2.GaussianBlur(g.standard_normal((n, n)).astype(np.float32), (0, 0), sigmaX=0.8, sigmaY=14); b /= b.std()
    r = 0.5 + 0.5 * np.sin((xx + 26 * a) / 11.0); base = np.array((0.50, 0.29, 0.15), np.float32); dark = np.array((0.26, 0.13, 0.06), np.float32)
    return np.clip(dark + (base - dark) * (0.35 + 0.65 * r)[..., None] * (1 + 0.10 * b[..., None]), 0.01, 1)


# ------------------------------------------------------------------------------------------------- the video
class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.seed = seed; r = random.Random(seed)
        self.roll = K.pick('roll', ROLLS, r); self.clay = K.pick('clay', sorted(CLAYS), r); self.line = K.pick('line', ['top', 'none'], r, weights=[3, 1])
        self.says = r.choice(LINES) if self.line == 'top' else ''
        a = audio.load(self.slug, t0, t1); self.spb = a['spb']; n = a['n']
        beats = [(b, float(f)) for b, f in a['beats'] if f >= 0]
        # whole bars from the first bar line; one cut a beat, then two, then four, and a held bar to end on
        bars = [f for b, f in beats if b % 4 == 0 and f <= 4 * self.spb * FPS + 1]; f0 = bars[0] if bars else 0.0
        nb = int((n - f0) / FPS / self.spb // 4) * 4; most = int(15.0 / self.spb // 4) * 4; nb = min(nb, most)
        if nb < 12: print('not rendered: %.1f s holds under three bars' % (n / FPS)); sys.exit(3)
        self.t0 = t0 + f0 / FPS; self.t1 = self.t0 + nb * self.spb; self.n = int(round(nb * self.spb * FPS)); self.kick = audio.hits([k - f0 for k in a['kicks']], self.n + 8, 7.0)
        hold = 2; slow = 4 if nb < 20 else 8; cuts = [b + 1.0 for b in range(slow - 1)]
        cuts += [slow + j / 2 for j in range(2 * (nb - hold - slow) + 1)]
        self.cuts = [c * self.spb for c in cuts if c <= nb - hold + 1e-6]       # seconds from the start; the first a beat in
        self.steps = len(self.cuts); T = time.time()
        self.tex = textures(self.roll, self.clay, self.steps, seed)
        self.wood = wood_tex(seed); song = json.load(open(os.path.join(song_dir, 'song.json'))); self.title = song.get('title', self.slug)
        self.credit = '♪ %s — %s' % (self.title.lower(), song.get('artist', 'Close Quarters').lower())
        self.f_line = font('Montserrat-ExtraBold.ttf', 58); self.f_credit = font('DejaVuSansMono-Bold.ttf', 28)
        g = np.random.default_rng(5); self.jit = np.stack([(np.arange(SPP) + 0.5) / SPP, np.array([int('{:08b}'.format(i)[::-1], 2) / 256 for i in range(SPP)]) + 0.5 / SPP], 1).astype(np.float64)
        self.bg = [np.array(c, np.float64) ** 1.6 * 0.9 for c in BACK[self.clay]]; self.board = (-2.4, 2.4, -1.34, -1.0, -9.0, 0.0)
        self.tilt = [random.Random(seed * 31 + k).uniform(-1, 1) for k in range(self.steps)]; print('pictures %.1f s, %d slices' % (time.time() - T, self.steps), flush=True)

    def blade_at(self, t):
        """The blade's edge height at time t: it comes down onto each cut and lifts clear before the next."""
        k = int(np.searchsorted(self.cuts, t, side='right')); up, down = 1.75, -1.12
        pre = self.cuts[k] - t if k < self.steps else 1e9; post = t - self.cuts[k - 1] if k else 1e9
        gap = (self.cuts[k] - self.cuts[k - 1]) if 0 < k < self.steps else 0.6; dn = min(0.10, 0.32 * gap); lift = min(0.24, 0.5 * gap); y = up
        if pre < dn: y = up + (down - up) * (1 - pre / dn) ** 1.6
        if post < 0.03: y = min(y, down)
        elif post < 0.03 + lift: q = smooth((post - 0.03) / lift); y = min(y, down + (up - down) * q)
        if k >= self.steps and post > 0.4: y = up + 0.0 * post
        return y

    def state(self, t):
        """(front of the roll, number of the picture on it, blade), and the slices in the air."""
        k = int(np.searchsorted(self.cuts, t, side='right')); front = CUT + TH; post = t - self.cuts[k - 1] if k else 1e9
        if k:
            gap = (self.cuts[k] - self.cuts[k - 1]) if k < self.steps else 0.6                          # the roll is pushed on once the blade is clear
            front = CUT + TH * smooth((post - 0.45 * gap) / (0.35 * gap))
        sl = []
        for j in range(max(0, k - 6), k):
            a = t - self.cuts[j]
            if a > 1.1: continue
            phi = min(2.6, 5.2 * a + 7 * a * a); cy = -9.0 * a * a - 0.10 * a; cz = CUT + TH / 2 + 0.03 + 0.8 * a
            sl.append((cy, cz, math.cos(phi), math.sin(phi), j % self.steps))
        return (front, k % self.steps, self.blade_at(t)), sl

    def picture(self, i):
        S = np.zeros((SPP, 3)); L = np.zeros((SPP, 7, 5)); n = 0
        for s in range(SPP):
            st, sl = self.state((i + 0.5 * (s / SPP)) / FPS); S[s] = st
            for j, q in enumerate(sl): L[s, j] = q
            n = max(n, len(sl))
            for j in range(len(sl), 7): L[s, j] = (-99, 0, 1, 0, 0)
        k = 1 + 0.012 * float(self.kick[min(i, len(self.kick) - 1)]); el = 0.185; cy = 2.02; d = 11.2
        im = trace(RW, RH, SPP, self.tex, self.wood, S, L, n, self.board, self.bg[0], self.bg[1], (cy, d, math.cos(el), math.sin(el)), 7.9 * k, self.jit)
        return cv2.resize(im, (W, H), interpolation=cv2.INTER_LANCZOS4)

    def draw(self, i):
        x = np.maximum(self.picture(i), 0) * 1.06; x = np.where(x < 0.7, x, 0.7 + 0.3 * (1 - np.exp(-(x - 0.7) / 0.3))); x = np.clip(x, 0, 1) ** (1 / 2.2)
        x = x + np.random.default_rng(self.seed + i).standard_normal((H, W, 1)).astype(np.float32) * 0.007
        im = Image.fromarray((np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)); d = ImageDraw.Draw(im)
        if self.says: d.text((W / 2, 300), self.says, font=self.f_line, fill=(255, 255, 255), anchor='mm', stroke_width=5, stroke_fill=(30, 22, 30))
        d.text((W / 2, 1476), self.credit, font=self.f_credit, fill=(245, 242, 236), anchor='mm', stroke_width=2, stroke_fill=(30, 22, 30))
        return np.asarray(im)

    def frame(self, i): return self.draw(i)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; T = time.time()
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((540, 960), Image.LANCZOS) for f in fs]
            sheet = Image.new('RGB', (540 * len(ims), 960))
            for j, im in enumerate(ims): sheet.paste(im, (540 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames', 'cuts at', [round(c * FPS) for c in self.cuts], '%.2f s/frame' % ((time.time() - T) / len(fs))); return
        T = time.time(); tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '9M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '18M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['pictures'] = 'drawn and ray traced in code'; rec['plan'] = dict(t0=round(self.t0, 3), t1=round(self.t1, 3), slices=self.steps, line=self.says, s_per_frame=round((time.time() - T) / max(1, self.n), 2))
        with open(out[:-4] + '.json', 'w') as fh: json.dump(rec, fh)
        print('done', out, rec['knobs'], rec['plan'])


_credit.attach(Video, 'cane')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 46.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
