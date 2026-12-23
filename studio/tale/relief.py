"""Pieces you could pick up: a flat shape is given a material, a round light and a shadow on what lies behind it. Wool (socks), clay (bus),
enamel and rubber (weather), card (theatre)."""
import math, cv2, numpy as np
from . import kit as k
from .kit import Pen, W, H


class Set:
    """A picture built from soft pieces, back to front. tex: the material (a big square multiplier: wool, clay), or None."""
    def __init__(self, bg, tex=None): self.img, self.tex = bg, tex

    def flat(self, p):
        """A pen's drawing laid on as it is: paint, print."""
        raw = p.raw(); ys = np.flatnonzero(raw[::4, ::4, 3].max(1)); xs = np.flatnonzero(raw[::4, ::4, 3].max(0))
        if len(ys): s = (slice(max(0, ys[0] * 4 - 4), ys[-1] * 4 + 8), slice(max(0, xs[0] * 4 - 4), xs[-1] * 4 + 8)); r = raw[s].astype('f4') / 255; self.img[s] = self.img[s] * (1 - r[..., 3:]) + r[..., :3]

    def piece(self, draw, color=None, knit=1., at=(0, 0), turn=0., size=1., round_=26, drop=.42, dist=16, shine=0.):
        """draw(pen) makes the shape (any colours; color=None keeps them). knit: how much of the stitch shows; at/turn/size: where the wool's own grid is."""
        p = Pen(); draw(p); raw = p.raw(); q8 = raw[::8, ::8, 3]; ys = np.flatnonzero(q8.max(1)); xs = np.flatnonzero(q8.max(0))
        if not len(ys): return
        m = 72; y0, y1, x0, x1 = max(0, ys[0] * 8 - m), min(H, ys[-1] * 8 + 8 + m), max(0, xs[0] * 8 - m), min(W, xs[-1] * 8 + 8 + m); s = (slice(y0, y1), slice(x0, x1)); r = raw[s].astype('f4') / 255; c, a = r[..., :3], r[..., 3:]; A = a[..., 0]
        if color is not None: c = np.array(k.rgb(color)[::-1], 'f4') * a
        if knit and self.tex is not None:
            q = math.radians(turn); n = self.tex.shape[0]; ct, st = math.cos(q) / size, math.sin(q) / size; M = np.float32([[ct, st, n / 2 + (x0 - at[0]) * ct + (y0 - at[1]) * st], [-st, ct, n / 2 + (x0 - at[0]) * -st + (y0 - at[1]) * ct]])
            w = cv2.warpAffine(self.tex, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_WRAP); c = c * (1 + knit * (w - 1))[..., None]
            e = cv2.GaussianBlur(A, (0, 0), 1.6); fz = np.clip((e - .5 + .30 * np.maximum(np.roll(k.noise(12, 2), (y0, x0), (0, 1))[:y1 - y0, :x1 - x0], -.7)) * 2.2 + .5, 0, 1); c = c / np.maximum(a, 1e-3) * np.minimum(fz, np.maximum(A, .0) * 1.0)[..., None]; a = np.minimum(fz, A)[..., None]; A = a[..., 0]
        if round_:                                         # round: the light is up and to the left
            d = 2; hh = cv2.GaussianBlur(cv2.resize(A, None, fx=1 / d, fy=1 / d, interpolation=cv2.INTER_AREA), (0, 0), round_ / d); gx = cv2.Sobel(hh, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(hh, cv2.CV_32F, 0, 1, ksize=3); L = (gx * .55 + gy * .85) * round_ / d * .42; L = cv2.resize(np.clip(L, -.55, .40) + .16 * (hh - .75), (x1 - x0, y1 - y0)); c = c * (1 + L)[..., None] + shine * np.maximum(L, 0)[..., None] * a
        if drop: sh = cv2.warpAffine(A, np.float32([[1, 0, dist * .5], [0, 1, dist]]), (x1 - x0, y1 - y0)); sh = cv2.resize(cv2.GaussianBlur(sh[::4, ::4], (0, 0), max(.6, abs(dist) * .22)), (x1 - x0, y1 - y0))[..., None]; self.img[s] *= 1 - drop * sh
        self.img[s] = self.img[s] * (1 - a) + c


def clay(n=2600, seed=5):
    """Plasticine: fingerprints, dents, a few specks."""
    a = 1 + .030 * k.noise(seed, 90, n, n, 3) + .018 * k.noise(seed + 1, 9, n, n); r = np.random.RandomState(seed)
    y, x = np.mgrid[-60:60, -44:44].astype('f4'); d = np.sqrt((x / 44) ** 2 + (y / 60) ** 2); w = np.clip(1.15 - d, 0, 1) ** .8
    for _ in range(420):                                   # a print: loops round a middle that is a little off
        u, v = r.uniform(-14, 14, 2); q = np.sqrt(((x - u) * 1.35) ** 2 + (y - v) ** 2); p = (.055 * np.sin(q * 1.05 + r.uniform(0, 6)) * w * (d < 1)).astype('f4'); X, Y = r.randint(50, n - 50), r.randint(64, n - 64); q = r.randint(4)
        p = np.rot90(p, q) if q % 2 == 0 else p[::-1]; a[Y - 60:Y + 60, X - 44:X + 44] += p
    return a.astype('f4')
