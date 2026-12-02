"""Letters chosen by their SHAPE, not only by how much ink they have (the 'shape' glyph mode).

The old way (a brightness ramp) turns a cell into one number and picks the letter with about that much ink, so an
edge that crosses a cell becomes a blur of 0 and o. Here each cell is read as six numbers: how light its six parts
are (two across, three down), and each letter is measured the same way from the font. The letter whose six parts
best match is drawn, so the top edge of an arm becomes ```` ' " ^ ```` and its bottom edge ``_ , .``, a slope is
``/`` or ``\\``, and a lit side keeps its heavy letters (after Alex Harri, "ASCII characters are not pixels", 2026).

Two contrast steps make the edges sharp: each of the six parts is pushed darker when a part next to it (inside or
outside the cell) is lighter, and the whole cell is pushed toward its lightest part. Then, as in Acerola's ASCII
shader, a difference-of-Gaussians outline is voted on per cell (the direction most of its outline pixels agree on)
and a cell whose outline is clear becomes | / - \\ (optional).

A cell keeps the letter it had unless another letter fits clearly better, so a still part of the picture does not
shimmer from frame to frame.
"""
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

GX, GY = 2, 3                                   # the six parts of a cell: two across, three down
CHARS = (" .,:;'`\"^-_~=+*<>!|/\\()[]{}?ilIjtfrxnuvczsXYUJCLQ0OZmwqpdbkhaoe#MW&8%B@")       # no $: in a crowd it reads as money, not light
STROKES = "|/-\\"


class Shapes:
    def __init__(self, font_path, cw, ch, size=None, chars=CHARS, enhance=(2.2, 1.6), hold=0.035):
        self.cw, self.ch = cw, ch; self.enhance = enhance; self.hold = hold
        f = ImageFont.truetype(font_path, size or int(round(cw * 1.62)))
        atl = []
        for c in chars:
            im = Image.new('L', (cw, ch)); ImageDraw.Draw(im).text((cw / 2, ch / 2), c, font=f, fill=255, anchor='mm')
            atl.append(np.asarray(im, np.float32) / 255)
        self.chars = chars; self.atlas = np.stack(atl); self.idx = {c: k for k, c in enumerate(chars)}
        vec = np.stack([cv2.resize(a, (GX, GY), interpolation=cv2.INTER_AREA).reshape(-1) for a in atl])
        self.scale = vec.max(0) + 1e-6
        self.vec = (vec / self.scale).astype(np.float32)            # every letter's six parts, 0..1 per part
        self.ink = self.atlas.mean((1, 2))
        self.prev = None

    def sample(self, grey, rows, cols):
        """A greyscale picture (0..1, any size) -> its six-part reading per cell (rows, cols, 6), contrast-enhanced."""
        S = cv2.resize(grey.astype(np.float32), (cols * GX, rows * GY), interpolation=cv2.INTER_AREA)
        p_dir, p_glob = self.enhance
        if p_dir > 1:                                              # a lighter neighbour (in or out of the cell) darkens a part
            m = cv2.dilate(S, np.ones((3, 3), np.uint8)) + 1e-4
            S = (S / m) ** p_dir * m
        v = S.reshape(rows, GY, cols, GX).transpose(0, 2, 1, 3).reshape(rows, cols, GX * GY)
        if p_glob > 1:                                             # and the whole cell leans toward its lightest part
            M = v.max(-1, keepdims=True) + 1e-4
            v = (v / M) ** p_glob * M
        return v

    def pick(self, v, keep=True):
        """(rows, cols, 6) readings -> letter indices (rows, cols); a cell holds its letter unless another clearly fits better."""
        R, C, _ = v.shape; flat = v.reshape(-1, GX * GY)
        d = ((flat[:, None, :] - self.vec[None, :, :]) ** 2).sum(-1)              # cells x letters
        best = d.argmin(1)
        if keep and self.prev is not None and self.prev.size == best.size:
            prev = self.prev.reshape(-1)
            ok = d[np.arange(len(best)), prev] <= d[np.arange(len(best)), best] + self.hold
            best = np.where(ok, prev, best)
        self.prev = best.reshape(R, C)
        return self.prev

    def strokes(self, grey, rows, cols, sigma=1.0, k=1.6, tau=1.0, thr=0.012, vote=0.18):
        """Acerola's outline: difference of Gaussians, its direction from Sobel, voted per cell. Returns (edge, stroke index)."""
        g = cv2.resize(grey.astype(np.float32), (cols * 8, rows * 8), interpolation=cv2.INTER_AREA)
        dog = cv2.GaussianBlur(g, (0, 0), sigma) - tau * cv2.GaussianBlur(g, (0, 0), sigma * k)
        e = np.abs(dog) >= thr
        gx = cv2.Sobel(dog, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(dog, cv2.CV_32F, 0, 1, ksize=3)
        a = (np.degrees(np.arctan2(gy, gx)) + 180) % 180                         # gradient direction
        line = (a + 90) % 180                                                    # the outline runs across it
        b = np.where((line < 22.5) | (line >= 157.5), 2, np.where(line < 67.5, 3, np.where(line < 112.5, 0, 1)))  # - \ | /
        counts = np.stack([((b == j) & e).reshape(rows, 8, cols, 8).sum((1, 3)) for j in range(4)], -1)
        win = counts.argmax(-1); n = counts.max(-1)
        edge = n >= vote * 64
        return edge, np.array([self.idx[c] for c in STROKES])[win]

    def draw(self, chars, colour):
        """Letter indices and per-cell colour (rows, cols, 3) -> the picture of the type (rows*ch, cols*cw, 3) and its mask."""
        R, C = chars.shape
        mask = self.atlas[chars].transpose(0, 2, 1, 3).reshape(R * self.ch, C * self.cw)[..., None]
        return mask * np.repeat(np.repeat(colour.astype(np.float32), self.ch, 0), self.cw, 1), mask
