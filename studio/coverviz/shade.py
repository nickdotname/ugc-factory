"""A lit picture -> letters, the way the best ASCII pages do it (2026-12-16, docs/brain/research/ascii.md, sixth pass).

    from shade import letters
    ch, col = letters(rgb, depth)          # rgb: (R*3, C*2, 3) 0..1, six samples a letter; depth: same size, inf = sky

What it does that the hand-painted scenes did not:
  - the letters are the whole printable set, measured in the font the page draws them in: each letter's ink in six
    parts of its cell (two across, three down), so a cell picks the letter whose SHAPE matches its six samples
    (Alex Harri, "ASCII characters are not pixels"): a lit top edge becomes ' " ^, a bottom edge _ , ., a slope / \\;
    two contrast steps (a lighter neighbour darkens a part; the cell leans toward its lightest part) keep edges sharp;
  - outlines where the geometry really breaks (a jump in depth or a fold in the surface), voted per cell and drawn as
    | / - \\ _ (Acerola's ASCII shader: Sobel direction, a tile votes);
  - a small ordered dither before the match, so a smooth ramp of light crosses letter weights without bands;
  - every letter's colour is its own cell's lit colour, brightened to stay readable on black, white-hot at the peaks;
  - a letter keeps its place frame to frame unless another clearly fits better (no shimmer on still surfaces).
Glyph images are drawn and measured once per cell size, the match is one vectorised nearest-neighbour step: about
10 ms for 120 x 60 letters.
"""
import os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

GX, GY = 2, 3
# the fill: symbols ordered by the ink they really put down in this font (measured, not assumed); letters that read as
# words (a run of B l t 8) are left out, and $ (money). The shapes: what an edge through a cell can be drawn with.
FILL = " .'-:;!*+=#%&@"
SHAPES = " .,'`\"^-~=:;!|/\\*+"
BOLD = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'fonts', 'DejaVuSansMono-Bold.ttf')
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + .5) / 16 - .5
_SETS = {}


class Glyphs:
    """The letter set at one cell size: each letter drawn as page.py's Atlas draws it, its ink measured in six parts."""
    def __init__(self, cw, ch, ink=0.86, chars=None):
        chars = chars or ''.join(dict.fromkeys(FILL + SHAPES))
        f = ImageFont.truetype(BOLD, int(round(ch * ink)))
        ims = []
        for c in chars:
            im = Image.new('L', (cw, ch))
            ImageDraw.Draw(im).text((cw / 2, ch / 2 + (1 if ch > cw else 0)), c, font=f, fill=255, anchor='mm')
            ims.append(np.asarray(im, np.float32) / 255)
        a = np.stack(ims)
        # the ink in each of the six parts (two across, three down), per letter
        part = np.stack([cv2.resize(g, (GX, GY), interpolation=cv2.INTER_AREA).reshape(-1) for g in a])
        self.chars = np.array(list(chars)); self.cover = a.mean((1, 2))
        self.top = part.max(0) + 1e-6
        self.vec = (part / self.top).astype(np.float32)                 # 0..1 a part, the heaviest letter = 1
        # the ramp: fill letters sorted by measured ink, a step only if it is clearly heavier than the one before
        order = sorted((self.cover[k], k) for k, c in enumerate(chars) if c in FILL)
        ramp = [order[0]]
        for cv, k in order[1:]:
            if cv - ramp[-1][0] >= .01: ramp.append((cv, k))
        self.ramp = np.array([k for _, k in ramp]); self.ink = np.array([cv for cv, _ in ramp]) / ramp[-1][0]
        self.shape = np.array([k for k, c in enumerate(chars) if c in SHAPES or c in FILL])
        self.prev = None


def glyphs(cw, ch, ink=0.86):
    k = (cw, ch, ink)
    if k not in _SETS: _SETS[k] = Glyphs(cw, ch, ink)
    return _SETS[k]


def _sample(L, R, C, push=(1.8, 1.5)):
    """Luminance -> six parts a cell (R, C, 6), with Harri's two contrast steps."""
    S = cv2.resize(L.astype(np.float32), (C * GX, R * GY), interpolation=cv2.INTER_AREA)
    d, g = push
    m = cv2.dilate(S, np.ones((3, 3), np.uint8)) + 1e-4                 # a lighter neighbour darkens a part
    S = (S / m) ** d * m
    v = S.reshape(R, GY, C, GX).transpose(0, 2, 1, 3).reshape(R, C, GX * GY)
    M = v.max(-1, keepdims=True) + 1e-4                                 # the cell leans toward its lightest part
    return (v / M) ** g * M


def _edges(depth, normal, R, C, jump=0.08, fold=0.7, votes=3):
    """Acerola's outline: where depth jumps or the surface folds, the direction voted per cell. -> (edge, letter)."""
    h, w = depth.shape
    z = np.log1p(np.where(np.isfinite(depth), depth, 1e3).astype(np.float32))
    gx = cv2.Sobel(z, cv2.CV_32F, 1, 0, ksize=3) / 8; gy = cv2.Sobel(z, cv2.CV_32F, 0, 1, ksize=3) / 8
    e = np.hypot(gx, gy) > jump
    if normal is not None:
        n = normal.astype(np.float32)
        nx = sum(np.abs(cv2.Sobel(n[..., k], cv2.CV_32F, 1, 0, ksize=3)) for k in range(3)) / 8
        ny = sum(np.abs(cv2.Sobel(n[..., k], cv2.CV_32F, 0, 1, ksize=3)) for k in range(3)) / 8
        f = np.hypot(nx, ny) > fold
        e |= f
        gx = np.where(np.abs(gx) + np.abs(gy) > 1e-3, gx, nx); gy = np.where(np.abs(gx) + np.abs(gy) > 1e-3, gy, ny)
    # the line runs across the gradient; screen y is down, a cell is taller than a sample
    a = (np.degrees(np.arctan2(gy * (h / R) / GY, gx * (w / C) / GX)) + 90) % 180
    b = np.where((a < 22.5) | (a >= 157.5), 2, np.where(a < 67.5, 3, np.where(a < 112.5, 0, 1)))
    sy, sx = h // R, w // C
    cnt = np.stack([((b == j) & e).reshape(R, sy, C, sx).sum((1, 3)) for j in range(4)], -1)
    return cnt.max(-1) >= votes, cnt.argmax(-1)


def letters(rgb, depth=None, normal=None, cell=(9, 16), exposure=0.8, outline=True, hold=0.04, floor=0.32, white=0.86,
            black=0.12, split=0.62, marks=None):
    """A lit picture (R*3, C*2, 3, 0..1 linear) -> (letters R x C, colours R x C x 3 0..255) for page.py.
    marks: the dot grid (page.py BACKING): a mark in every cell from this ramp, light to heavy, each in its cell's
    true colour (the colour lies behind the mark too), strokes where the geometry has an edge."""
    if marks is not None:
        return _dots(rgb, depth, normal, marks, exposure)
    g = glyphs(*cell)
    h, w = rgb.shape[:2]; R, C = h // GY, w // GX
    rgb = np.maximum(rgb.astype(np.float32), 0)
    rgb = (1 - np.exp(-rgb * exposure * 1.6)) ** (1 / 2.2)              # soft shoulder, then to display light
    # how much ink a sample asks for: its light, with saturated colours counted near their full strength
    L = .5 * (rgb @ np.float32([.2126, .7152, .0722])) + .5 * rgb.max(-1)
    L = np.clip((L - black) / (1 - black), 0, 1)                         # a real black: haze stays empty
    v = _sample(L, R, C)                                                # six parts a cell, edges sharpened
    mean = v.mean(-1)
    # the fill: the ramp letter for the cell's light, ordered-dithered between two neighbouring steps
    n = len(g.ramp)
    k = np.searchsorted(g.ink, mean)                                   # first step at least this heavy
    lo, hi = g.ink[np.clip(k - 1, 0, n - 1)], g.ink[np.clip(k, 0, n - 1)]
    u = np.where(hi > lo, (mean - lo) / np.maximum(hi - lo, 1e-6), 0)
    dith = .5 + .6 * BAYER[np.arange(R)[:, None] % 4, np.arange(C)[None, :] % 4]   # a light dither
    dith = np.where(k <= 1, .5, dith)                                  # no screen of dots in the near-black
    best = g.ramp[np.clip(np.where(u > dith, k, k - 1), 0, n - 1)]
    # cells an edge runs through (light on one side, dark on the other): the letter whose six-part shape fits
    top = v.max(-1)
    cut = (top > .16) & ((top - v.min(-1)) > split * top)
    if cut.any():
        q = v[cut]; vec = g.vec[g.shape]
        d = (q * q).sum(1)[:, None] - 2 * q @ vec.T + (vec * vec).sum(1)[None]
        best = best.copy(); best[cut] = g.shape[d.argmin(1)]
    best = best.reshape(-1)
    if g.prev is not None and g.prev.size == best.size and hold:        # a still cell keeps its letter
        same = np.abs(g.cover[g.prev] - g.cover[best]) < hold * g.cover.max()
        best = np.where(same, g.prev, best)
    g.prev = best
    ch = g.chars[best].reshape(R, C)
    if outline and depth is not None:                                  # silhouettes and folds as strokes
        edge, kk = _edges(depth, normal, R, C)
        ch = np.where(edge & (top > .06), np.array(['|', '/', '-', '\\'])[kk], ch)
    # colour: the cell's own lit colour, weighted to its bright samples, brightened to read on black
    wgt = L ** 2 + 1e-4
    cc = cv2.resize(rgb * wgt[..., None], (C, R), interpolation=cv2.INTER_AREA)
    cc = cc / cv2.resize(wgt, (C, R), interpolation=cv2.INTER_AREA)[..., None]
    peak = top
    bright = (floor + (1 - floor) * np.sqrt(np.clip(peak, 0, 1)))[..., None]
    col = cc / (cc.max(-1, keepdims=True) + 1e-5) * bright
    hot = np.clip((peak - white) / (1 - white), 0, 1)[..., None]       # the brightest cells burn toward white
    col = col * (1 - .7 * hot) + .7 * hot
    ch = np.where(top < .02, ' ', ch)
    return ch, np.clip(col * 255, 0, 255)


def _dots(rgb, depth, normal, marks, exposure):
    h, w = rgb.shape[:2]; R, C = h // GY, w // GX
    rgb = (1 - np.exp(-np.maximum(rgb, 0) * exposure * 1.6)) ** (1 / 2.2)
    cc = cv2.resize(rgb.astype(np.float32), (C, R), interpolation=cv2.INTER_AREA)
    grey = cc.mean(-1, keepdims=True)
    cc = np.clip(grey + (cc - grey) * 1.3, 0, 1)                       # gamma greys colour; give it back
    v = cc.max(-1)
    ch = np.array(list(marks))[np.minimum(len(marks) - 1, (v ** .8 * len(marks)).astype(int))]
    if depth is not None:
        edge, k = _edges(depth, normal, R, C)
        ch = np.where(edge, np.array(['|', '/', '-', '\\'])[k], ch)
    return ch, np.clip(np.maximum(cc * 255 * 1.1, 12), 0, 255)
