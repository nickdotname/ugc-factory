#!/usr/bin/env python3
"""A thing made of fifty thousand points of light, turning, and your eyes decide which way (@rotation.illusions, style `finespin`).

    python studio/finespin_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/finespin_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

The silhouette-illusion rule (Kayahara's dancer, 2003): drawn with no perspective, a point in front and the same point behind land on the
same pixel, so one turning and the opposite one are the same picture. The page's `cloud` kind does this with 5,000 coarse coloured dots;
the reels that travel (2026-12: a mask, a duck, a glass, a sphere) do it with a dense, fine, white cloud of something you know at once.

Order, on the song's bars: the question; the half nearest you lit, so it plainly turns one way; the other half lit, so it plainly turns the
other; then all of it again. Honest: `angle` is one clock, never touched by the lighting; tests/test_finespin.py holds it to that.
Knobs: thing (a head wearing one of WORN: seven, so a week never shows the same one twice; duck, goblet), tint (white, ice, amber), line, way."""
import math, os, random, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from onewait import W, H, FPS, HEAD, Base, K, ease, main

N = 60000
TINT = {'white': (1.0, .97, .93), 'ice': (.72, .90, 1.0), 'amber': (1.0, .80, .52)}
LINES = ['can you reverse\nthis spin?', 'which way\nis it turning?', 'try to make it\nturn the other way']
CX, CY, SCALE = 540, 960, 455


def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def ell(p, c, r):  # an ellipsoid, near enough a distance
    q = (p - np.float32(c)) / np.float32(r); k0 = np.linalg.norm(q, axis=1); k1 = np.linalg.norm(q / np.float32(r), axis=1); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def cap(p, a, b, ra, rb):
    a, b = np.float32(a), np.float32(b); d = b - a; t = np.clip((p - a) @ d / (d @ d), 0, 1); return np.linalg.norm(p - a - t[:, None] * d, axis=1) - (ra + (rb - ra) * t)
def torus(p, c, R, r, ax):
    q = p - np.float32(c); u = np.delete(q, ax, 1); return np.hypot(np.linalg.norm(u, axis=1) - R, q[:, ax]) - r
def both(p): q = p.copy(); q[:, 0] = np.abs(q[:, 0]); return q


def headphones(p, m):
    h = np.minimum(ell(m, (.335, .30, -.02), (.085, .165, .150)), torus(m, (.345, .30, -.02), .125, .045, 0))
    return np.minimum(h, np.maximum(torus(p * np.float32([1, 1, .55]), (0, .36, -.011), .385, .030, 2), .34 - p[:, 1]))
def disc(p, y, r, h):  # a flat round of radius r, half height h, about the head's axis
    return np.maximum(np.hypot(p[:, 0], p[:, 2] + .04) - r, np.abs(p[:, 1] - y) - h)
def tophat(p, m): return np.minimum(disc(p, .60, .47, .014), disc(p, .80, .285 + .04 * np.clip((p[:, 1] - .6) / .4, 0, 1), .20))
def crown(p, m):
    a = np.arctan2(p[:, 2] + .04, p[:, 0]); top = .70 + .13 * (1 - np.abs(((a * 7 / (2 * np.pi)) % 1) * 2 - 1) * 2)
    return np.maximum(np.abs(np.hypot(p[:, 0], p[:, 2] + .04) - .315) - .014, np.maximum(.56 - p[:, 1], (p[:, 1] - top) * .5))
def mohawk(p, m):
    a = np.arctan2(p[:, 1] - .40, -(p[:, 2] + .04)); r = np.hypot(p[:, 1] - .40, p[:, 2] + .04); spike = .47 + .13 * np.abs(((a * 11 / np.pi) % 1) * 2 - 1)
    return np.maximum(np.maximum(np.abs(p[:, 0]) - .035, (r - spike) * .5), np.maximum(.30 - r, np.maximum(-(a - .15), a - 2.55) * .3))
def cat(p, m): return smin(cap(m, (.17, .62, -.02), (.255, .86, -.02), .115, .012), cap(m, (.17, .62, -.02), (.10, .66, -.02), .10, .09), .05)
def helmet(p, m):
    """A diver's or a spaceman's: a clear ball over the whole head, a ring at the collar, a light on each side."""
    return np.minimum(np.minimum(np.abs(np.linalg.norm(p - np.float32([0, .36, .0]), axis=1) - .50) - .003, torus(p, (0, -.10, .0), .30, .045, 1)), ell(m, (.51, .40, 0), (.05, .09, .09)))
def bun(p, m): return np.minimum(ell(p, (0, .86, -.10), (.165, .145, .165)), torus(p, (0, .735, -.09), .085, .028, 1))
WORN = dict(headphones=headphones, tophat=tophat, crown=crown, mohawk=mohawk, cat=cat, helmet=helmet, bun=bun)


def bust(p, wears='headphones'):
    """Somebody: a head, a neck, shoulders, and what they wear. Nobody in particular. Looks along +z."""
    m = both(p)
    d = ell(p, (0, .40, -.04), (.285, .345, .335)); d = smin(d, ell(p, (0, .17, .075), (.195, .215, .215)), .12)      # skull, face
    d = smin(d, ell(p, (0, .035, .165), (.085, .065, .085)), .07)                                                      # chin
    d = smin(d, cap(p, (0, .345, .275), (0, .215, .355), .026, .046), .05)                                             # nose
    d = smin(d, ell(m, (.09, .355, .245), (.11, .034, .075)), .035)                                                      # brow
    d = -smin(-d, ell(m, (.105, .285, .315), (.062, .044, .055)), .05)                                                  # eye sockets
    d = smin(d, ell(p, (0, .130, .272), (.074, .024, .050)), .012); d = smin(d, ell(p, (0, .100, .262), (.062, .026, .052)), .012)   # lips
    d = smin(d, cap(p, (0, .10, -.10), (0, -.30, -.09), .125, .145), .08)                                              # neck
    d = smin(d, cap(m, (.05, -.35, -.09), (.50, -.50, -.10), .14, .16), .14); d = smin(d, ell(p, (0, -.62, -.04), (.46, .34, .235)), .16)
    d = np.maximum(d, -.80 - p[:, 1])
    return np.minimum(d, WORN[wears](p, m))


def duck(p):
    b = ell(p, (0, -.27, -.05), (.42, .33, .56)); m = both(p)
    b = smin(b, ell(p, (0, -.02, -.60), (.15, .13, .20)), .22)                                                          # tail
    b = smin(b, ell(p, (0, .36, .27), (.295, .285, .295)), .13)                                                         # head
    b = np.minimum(b, smin(ell(p, (0, .315, .60), (.145, .038, .165)), ell(p, (0, .26, .57), (.115, .032, .125)), .02))  # bill
    b = smin(b, ell(m, (.40, -.20, -.10), (.085, .185, .33)), .04); b = np.minimum(b, ell(m, (.135, .43, .515), (.040, .052, .040)))   # wings, eyes
    return b


def lathe(p, prof, wall):
    """A shell turned from a profile [(radius, height)...], `wall` thick."""
    q = np.stack([np.hypot(p[:, 0], p[:, 2]), p[:, 1]], 1); d = np.full(len(p), 9.0, np.float32)
    for a, b in zip(prof, prof[1:]): d = np.minimum(d, cap(np.c_[q, 0 * d], (*a, 0), (*b, 0), wall, wall))
    return d


def goblet(p):
    """A wine glass, half full and tipped, so the wine's level tells the turn."""
    t = np.linspace(0, 1, 14); bowl = [(.05 + .37 * math.sin(math.pi * .5 * min(1, u * 1.75)) - .13 * max(0, u - .5) ** 1.3 * 2, .02 + .82 * u) for u in t]
    g = lathe(p, [(.36, -.86), (.10, -.82), (.035, -.72), (.030, -.10)] + bowl, .008)
    r = np.hypot(p[:, 0], p[:, 2]); lev = p[:, 1] - .40 - .30 * p[:, 0]; rad = np.interp(p[:, 1], [b[1] for b in bowl], [b[0] for b in bowl]) - .02
    return np.minimum(g, np.maximum(np.abs(lev) * .95 - .004, r - rad))


THINGS = {**{k: (lambda p, k=k: bust(p, k), .03 - .11 * (k in ('tophat', 'bun', 'mohawk', 'helmet', 'cat')), 1.12 - .08 * (k in ('tophat', 'bun', 'mohawk', 'helmet'))) for k in WORN}, 'duck': (duck, .10, 1.12), 'goblet': (goblet, 0, 1.0)}


def cloud(thing, n, rng):
    """n points spread evenly on the thing's surface: thrown in a box, slid onto the surface, thinned where they crowd."""
    f, up, k = THINGS[thing]; out = []; m = 0
    while m < n * 4:
        p = rng.uniform(-1, 1, (300000, 3)).astype(np.float32); p = p[np.abs(f(p)) < .05]
        for _ in range(4):
            d = f(p); e = .002; g = np.stack([(f(p + np.float32(v) * e) - d) / e for v in np.eye(3)], 1); p = p - (d / np.maximum((g * g).sum(1), .2))[:, None] * g
        p = p[np.abs(f(p)) < .0015]; out.append(p); m += len(p)
    p = np.concatenate(out); g = .010                                       # one point to a small cube, so the cloud is even
    while True:
        q = p[np.unique(np.floor(p / g).astype(int) @ np.array([1, 4096, 4096 ** 2]), return_index=True)[1]]
        if len(q) <= n: break
        g *= 1.04
    return (q + [0, up, 0]) * k


class Video(Base):
    STYLE, SECS, AFTER = 'finespin', (11, 17), 4.2

    def plan(self, r):
        self.thing = K.pick('thing', sorted(THINGS), r); self.tint = np.float32(TINT[K.pick('tint', ['white', 'ice', 'amber'], r, [3, 1, 1])])
        self.line = K.pick('line', LINES, r); self.way = K.pick('way', [1, -1], r)
        self.P = cloud(self.thing, N, np.random.default_rng(self.seed)); self.turns = max(2, round(self.n / FPS / 5.2))      # whole turns: the replay has no seam
        self.lum = np.random.default_rng(self.seed + 1).uniform(.55, 1.25, len(self.P)).astype(np.float32)
        b = [f for f in self.bars if f < self.land]; self.c1 = b[-1]; self.c2 = self.land; nx = [f for f in self.bars if f > self.land]; self.c3 = nx[0] if nx else self.n - 50
        if self.c2 - self.c1 < 45 and len(b) > 1: self.c1 = b[-2]
        self.facts = dict(points=len(self.P), turns=self.turns)

    def angle(self, i): return .6 + self.way * 2 * math.pi * self.turns * i / self.n

    def cue(self, i):
        """+1: the half nearest you is lit, -1: the other half is, 0: all of it (nothing to go by)."""
        s = lambda c: ease((i - c) / 7); return s(self.c1) - 2 * s(self.c2) + s(self.c3)

    def picture(self, i):
        a = self.angle(i); c, s = math.cos(a), math.sin(a); P = self.P; x = c * P[:, 0] + s * P[:, 2]; z = -s * P[:, 0] + c * P[:, 2]; q = self.cue(i)
        lit = self.lum * np.clip(1 + abs(q) * (np.sign(q) * z * 9 - .15), .06, 1.55 if q else 1)
        kick = float(self.kick[min(i, len(self.kick) - 1)]); wave = np.exp(-((P[:, 1] - 1.0 + 2.0 * (1 - kick)) / .16) ** 2) * (kick > .04); lit = lit * (1 + .9 * wave)
        u = CX + SCALE * x - .5; v = CY - SCALE * P[:, 1] - .5; iu, iv = np.floor(u).astype(int), np.floor(v).astype(int); fu, fv = u - iu, v - iv; o = np.zeros(W * H, np.float64)
        for dx, dy, w in ((0, 0, (1 - fu) * (1 - fv)), (1, 0, fu * (1 - fv)), (0, 1, (1 - fu) * fv), (1, 1, fu * fv)): o += np.bincount(np.clip(iv + dy, 0, H - 1) * W + np.clip(iu + dx, 0, W - 1), w * lit, W * H)
        o = o.reshape(H, W).astype(np.float32); o = o + .9 * cv2.GaussianBlur(o, (0, 0), .8); glow = cv2.resize(cv2.GaussianBlur(cv2.resize(o, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 5), (W, H))
        o = 1 - np.exp(-(1.9 * o + .5 * glow)); img = (255 * o[..., None] * (self.tint + (1 - self.tint) * o[..., None] ** 3)).astype(np.uint8)
        # which way the lit half goes: x' = z, so the near half moves right when way is 1, the far half left (tests/test_finespin.py)
        g = 'now the front\nmoves ' + ('right' if (q > 0) == (self.way > 0) else 'left')
        T = self.line if i < self.c1 else (g if abs(q) > .5 else '') if i < self.c3 else 'same video.\nit never changed'
        return self.type(img, [(T, HEAD, 74, (255, 255, 255), W / 2, 330)] if T else [], credit=(170, 170, 178))


if __name__ == '__main__': main(Video)
