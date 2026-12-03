"""Two satisfying fields for psy_video.py (psychedelic.station), 2026-12-02 (docs/brain/research/satisfying-artsy.md).

Both are a process with a finished end state, moving on the song's beat grid, drawn at half size (540 x 960) and
scaled up by psy_video.finish like its other numpy fields:

  mandala  ~24,000 points scattered over the frame on frame 0; on each beat one ring of a sym-fold rosette flies in
           and snaps into place (petal curves, dot rings, spokes), innermost first, until the mandala is whole; then it
           breathes on the kick and its rings turn against each other; in the last 0.45 s every point flies back to where
           it was on frame 0, so the reel loops with no seam.
  pour     paint drops land in the middle on the beats and push the older paint out into rings (the exact area-keeping
           map of mathematical marbling, C + (P-C) sqrt(1 + r^2/|P-C|^2), as studio/ebru_video.py), three already down
           on frame 0; then two strokes of sym tines, out from the middle and back in between them, pull the bullseye
           into a sym-petal flower. Each frame is traced back exactly through every finished move (per pixel), and the
           move under way warps the last exact picture.

Each class takes (sym, colour(t) -> rgb 0..1, beat frames, n frames, seed) and gives frame(i, kick) -> float32 (960,
540, 3) in 0..1.
"""
import math
import numpy as np, cv2

W2, H2 = 540, 960
CX, CY = W2 / 2, H2 / 2


def ease(u): u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)


def ease_out(u): u = min(max(u, 0.0), 1.0); return 1 - (1 - u) ** 3


def snap(u):
    """Ease out with a small overshoot (a piece seating itself)."""
    u = min(max(u, 0.0), 1.0); return 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2


def beat_marks(beats, n, first=6, gap_min=8):
    """Frames to put events on: the song's beats from `first` on, at least gap_min frames apart (else 8ths would crowd)."""
    out = []
    for f in sorted(int(round(f)) for f in beats):
        if f >= first and f < n and (not out or f - out[-1] >= gap_min): out.append(f)
    return out


class Mandala:
    N = 24000
    FLY = 9                                       # frames a ring takes to fly in

    def __init__(self, sym, colour, beats, n, seed):
        self.n = n; self.colour = colour; sym = int(sym)
        rng = np.random.default_rng(seed * 5 + 11)
        marks = beat_marks(beats, n)
        rings = max(6, min(11, len([m for m in marks if m < n * 0.62]) or 8))
        while len(marks) < rings: marks.append((marks[-1] + 12) if marks else 12)
        self.lands = marks[:rings]
        # each ring: a kind (petals, dots, spokes, lace), a radius and its share of the points
        kinds = ['dots', 'petal', 'lace', 'petal', 'dots', 'spokes', 'petal', 'lace', 'dots', 'petal', 'lace']
        radii = np.linspace(26, 252, rings)
        pts, ring_of = [], []
        weights = np.array([0.5 + r / 252 for r in radii]); share = (weights / weights.sum() * self.N).astype(int)
        for k in range(rings):
            m = share[k]; r0 = radii[k]; kind = kinds[k % len(kinds)]; s = np.linspace(0, 2 * np.pi, m, endpoint=False)
            ph = (k % 2) * np.pi / sym
            if kind == 'petal':                   # sym petals: a rose curve band
                rr = r0 + 16 * np.abs(np.cos(sym / 2 * s + ph)) ** 0.7
                x, y = rr * np.cos(s), rr * np.sin(s)
            elif kind == 'lace':                  # small loops strung round the ring, 2 sym of them
                q = s * 2 * sym; rr = r0 + 9 * np.cos(q); x, y = rr * np.cos(s) + 6 * np.cos(q), rr * np.sin(s) + 6 * np.sin(q)
            elif kind == 'spokes':                # sym * 2 short spokes
                j = rng.integers(0, 2 * sym, m); t = rng.random(m); a = j * np.pi / sym + ph
                rr = r0 - 14 + 28 * t; x, y = rr * np.cos(a), rr * np.sin(a)
            else:                                 # dots: 4 sym filled discs
                j = rng.integers(0, 4 * sym, m); a = j * 2 * np.pi / (4 * sym) + ph
                d = 5.5 * np.sqrt(rng.random(m)); b = rng.random(m) * 2 * np.pi
                x, y = r0 * np.cos(a) + d * np.cos(b), r0 * np.sin(a) + d * np.sin(b)
            pts.append(np.c_[x, y]); ring_of.append(np.full(m, k))
        self.home = np.concatenate(pts).astype(np.float32); self.ring = np.concatenate(ring_of)
        self.spin = np.where(self.ring % 2 == 0, 1.0, -1.0).astype(np.float32) * 0.35   # rad/s once whole, rings alternating
        self.start = np.c_[rng.uniform(-CX - 40, CX + 40, len(self.home)), rng.uniform(-CY - 40, CY + 40, len(self.home))].astype(np.float32)
        self.phase = rng.random(len(self.home)).astype(np.float32) * 6.283
        self.hue = (self.ring / rings).astype(np.float32)
        self.whole = self.lands[-1]
        self.back = n - int(0.45 * 30)            # from here every point flies back to its frame-0 place
        self.rings = rings

    def drift(self, i):
        """Where the scattered points are at frame i (0 at frame 0, so the loop closes)."""
        t = i / 30.0
        return np.c_[14 * np.sin(t * 1.3 + self.phase), 14 * np.cos(t * 1.1 + self.phase * 1.7)] - np.c_[14 * np.sin(self.phase), 14 * np.cos(self.phase * 1.7)]

    def frame(self, i, kick, hue):
        t = i / 30.0
        land = np.array(self.lands, np.float32)[self.ring]
        u = np.clip((i - (land - self.FLY)) / self.FLY, 0, 1)
        e = np.where(u >= 1, 1.0, 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2).astype(np.float32)
        ang = np.maximum(0.0, t - self.whole / 30.0) * self.spin                      # turning once whole
        hx, hy = self.home[:, 0], self.home[:, 1]
        c, s = np.cos(ang), np.sin(ang); breathe = 1 + 0.045 * kick
        px, py = (hx * c - hy * s) * breathe, (hx * s + hy * c) * breathe
        sx, sy = (self.start + self.drift(i)).T
        x = sx + (px - sx) * e; y = sy + (py - sy) * e
        if i >= self.back:                                                            # back to frame 0: the loop
            v = ease((i - self.back + 1) / (self.n - self.back)); s0x, s0y = self.start.T
            x = x + (s0x - x) * v; y = y + (s0y - y) * v; e = e * (1 - v)              # loose again, as bright as on frame 0
        # splat (each point over its four pixels)
        fx, fy = x + CX - .5, y + CY - .5; ix, iy = np.floor(fx).astype(np.int32), np.floor(fy).astype(np.int32); ax, ay = fx - ix, fy - iy
        ok = (ix >= 0) & (ix < W2 - 1) & (iy >= 0) & (iy < H2 - 1)
        col = self.colour(self.hue[ok] * 0.8 + hue) * (2.0 - 1.0 * np.clip(e[ok, None], 0, 1))     # loose points brighter: they are sparse
        ix, iy, ax, ay = ix[ok], iy[ok], ax[ok], ay[ok]
        img = np.zeros((H2 * W2, 3), np.float32)
        for dx, dy, wgt in ((0, 0, (1 - ax) * (1 - ay)), (1, 0, ax * (1 - ay)), (0, 1, (1 - ax) * ay), (1, 1, ax * ay)):
            idx = (iy + dy) * W2 + ix + dx
            for ch in range(3): img[:, ch] += np.bincount(idx, col[:, ch] * wgt, H2 * W2)
        img = cv2.GaussianBlur(img.reshape(H2, W2, 3), (0, 0), 0.8) * 2.4                  # lines with some weight on a phone
        glow = cv2.GaussianBlur(cv2.resize(img, (W2 // 4, H2 // 4), interpolation=cv2.INTER_AREA), (0, 0), 5)
        img = img + cv2.resize(glow, (W2, H2)) * (1.4 + 1.2 * kick)
        if 0 <= i - self.whole < 12:                                                  # whole: one ring of light runs out
            v = (i - self.whole) / 12; m = np.zeros((H2, W2), np.float32)
            cv2.circle(m, (int(CX), int(CY)), int(20 + 280 * ease_out(v)), 1.0, 3, cv2.LINE_AA)
            img += cv2.GaussianBlur(m, (0, 0), 3)[..., None] * (1 - v) * 1.5
        bg = self.colour(np.array([hue + 0.5], np.float32))[0] * 0.07
        return np.clip(1 - np.exp(-img * 1.1) + bg, 0, 1).astype(np.float32)


class Pour:
    def __init__(self, sym, colour, beats, n, seed):
        self.n = n; sym = int(sym); self.sym = sym
        marks = beat_marks(beats, n, first=4, gap_min=9)
        stroke_beats = 2
        n_drop = max(6, min(18, int(len([m for m in marks if m < n * 0.58]))))
        R = 255.0; self.rd = R / math.sqrt(n_drop + 3)
        self.inks = [colour(np.array([q / 5.0], np.float32))[0] for q in range(5)]
        self.bath = colour(np.array([0.5], np.float32))[0] * 0.12 + 0.02
        ops = [dict(k='drop', f=-1, d=1, ink=q % 5) for q in range(3)]                # three already down on frame 0
        for q in range(n_drop):
            f = marks[q] if q < len(marks) else (ops[-1]['f'] + 10); ops.append(dict(k='drop', f=f, d=7, ink=(q + 3) % 5))
        last = ops[-1]['f'] + 10
        rest = [m for m in marks if m > last]
        spb = (marks[1] - marks[0]) if len(marks) > 1 else 15
        for s in range(2):                                                            # out along sym spokes; back in between them
            f = rest[s * stroke_beats] if len(rest) > s * stroke_beats else last + s * stroke_beats * spb
            ops.append(dict(k='tine', f=f, d=max(12, int(stroke_beats * spb * 0.9)), off=s * math.pi / sym, sign=1 if s == 0 else -1,
                            a=78.0 if s == 0 else 62.0, l=14.0))
        self.ops = ops
        self.done = ops[-1]['f'] + ops[-1]['d']
        ss = 1.5; self.ss = ss
        gy, gx = np.mgrid[0:int(H2 * ss), 0:int(W2 * ss)].astype(np.float32)
        self.gx, self.gy = (gx + .5) / ss - CX, (gy + .5) / ss - CY                       # exact pictures at 1.5x
        fy, fx = np.mgrid[0:H2, 0:W2].astype(np.float32)
        self.fx, self.fy = fx + .5 - CX, fy + .5 - CY
        self.exact = {}

    def inv(self, op, x, y, s):
        """Where the points (x, y) were before op (at amount s); for a drop also which landed inside it."""
        if op['k'] == 'drop':
            r = self.rd * math.sqrt(ease_out(s)); d2 = x * x + y * y; inside = d2 < r * r
            k = np.sqrt(np.maximum(1 - r * r / np.maximum(d2, 1e-6), 0)); return x * k, y * k, inside
        th = np.arctan2(y, x); rr = np.hypot(x, y)
        q = (th - op['off']) * self.sym / (2 * np.pi); dq = np.abs(q - np.round(q)) * 2 * np.pi / self.sym * 150.0   # px from the nearest tine
        z = op['sign'] * op['a'] * ease(s) * op['l'] / (dq + op['l']) * np.clip(rr / 40.0, 0, 1) * np.clip((330.0 - rr) / 90.0, 0, 1)   # the tine stops short of the rim
        r0 = np.maximum(rr - z, 0.0)
        return r0 * np.cos(th), r0 * np.sin(th), None

    def trace(self, k, x, y):
        lab = np.full(x.shape, -1, np.int16); idx = np.arange(x.size); x = x.ravel().copy(); y = y.ravel().copy()
        for j in range(k - 1, -1, -1):
            nx, ny, inside = self.inv(self.ops[j], x, y, 1.0)
            if inside is not None and inside.any():
                lab.ravel()[idx[inside]] = self.ops[j]['ink']; keep = ~inside; idx, nx, ny = idx[keep], nx[keep], ny[keep]
            x, y = nx, ny
            if not idx.size: break
        return lab

    def exact_at(self, k):
        if k not in self.exact:
            lab = self.trace(k, self.gx, self.gy); pal = np.array(self.inks, np.float32)
            img = np.where(lab[..., None] >= 0, pal[np.maximum(lab, 0)], self.bath).astype(np.float32)
            e = np.zeros(lab.shape, np.float32); e[:, 1:] += lab[:, 1:] != lab[:, :-1]; e[1:, :] += lab[1:, :] != lab[:-1, :]
            e = cv2.GaussianBlur(np.minimum(e, 1), (0, 0), 1.6)
            img = img * (1 - 0.3 * np.minimum(e * 1.6, 1)[..., None])
            self.exact[k] = cv2.resize(img, (W2, H2), interpolation=cv2.INTER_AREA)
        return self.exact[k]

    def frame(self, i, kick, hue):
        k = sum(1 for o in self.ops if o['f'] <= i)
        op = self.ops[k - 1]; s = (i - op['f'] + 1) / (op['d'] + 1)
        if s >= 1: img = self.exact_at(k)
        else:
            base = self.exact_at(k - 1); x, y, _ = self.inv(op, self.fx, self.fy, s)
            img = cv2.remap(base, (x + CX - .5).astype(np.float32), (y + CY - .5).astype(np.float32), cv2.INTER_LINEAR,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=tuple(float(v) for v in self.bath))
            if op['k'] == 'drop':                                                     # the new drop, landing
                rr = self.rd * math.sqrt(ease_out(s)); m = np.zeros((H2, W2), np.float32)
                cv2.circle(m, (int(CX * 16), int(CY * 16)), int(rr * 16), 1.0, -1, cv2.LINE_AA, 4)
                img = img * (1 - m[..., None]) + np.array(self.inks[op['ink']], np.float32) * m[..., None]
        # a wet sheen: light from the top left on the paint's own edges, brighter on the kick
        g = cv2.GaussianBlur(img.mean(-1), (0, 0), 2.0); sh = np.clip((np.roll(g, 2, 1) - g + np.roll(g, 2, 0) - g) * 3, 0, 1)
        img = img * (0.92 + 0.12 * kick) + sh[..., None] * 0.35
        return np.clip(img, 0, 1).astype(np.float32)
