#!/usr/bin/env python3
"""A pressure washer takes a filthy tiled floor back to its pattern, row by row, the last row on a bar line
(@digital.petri.dish, style `wash`).

    python studio/wash_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/wash_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

The groove garden's mechanism (something out of order is put right by one slow tool, and the last gap closes) with a new
material and tool, and the whole phone instead of a dish on black. The floor is drawn in code: a tile pattern with grout and
a bevel, under a layer of dirt (three sizes of noise, moss in the joints). The nozzle walks rows, a whole number of beats
each; what it passes stays clean. "N% clean" is measured off the mask, not timed.
Knobs: floor (the subject: star, fans, hexes, waves, cross), colours, line (what the top line says)."""
from onewait import *

COLOURS = {   # ground, first, second, third, grout
    'lisbon': ((236, 238, 240), (28, 82, 170), (246, 196, 60), (120, 170, 226), (206, 208, 206)),
    'terracotta': ((244, 226, 200), (204, 84, 48), (34, 104, 110), (240, 176, 84), (214, 196, 172)),
    'mint': ((240, 246, 240), (22, 130, 112), (244, 112, 96), (142, 208, 188), (206, 214, 206)),
    'plum': ((248, 236, 238), (120, 40, 104), (244, 164, 60), (222, 120, 160), (214, 200, 204))}
FLOORS = ['cross', 'fans', 'hexes', 'star', 'waves']
LINES = ['the last row is the best one', 'it was under there the whole time', 'nobody has seen this floor in years', 'one row at a time']
T = 216                                     # a tile, px; the frame holds 5 x 8.9
ROWS, RH = 10, 192                           # rows of the wash


def tile(kind, C):
    """One tile (T x T, RGB float), drawn at 4x: every edge meets its neighbour's."""
    S = 4; n = T * S; im = np.zeros((n, n, 3), np.uint8); im[:] = C[0]; c = n // 2; P = lambda pts: np.array(pts, np.int32)
    if kind == 'star':
        for k in range(8):
            a, b, d = (math.pi * (k + q) / 4 for q in (0, -.5, .5)); R, r = n * .47, n * .2
            q = P([(c, c), (c + r * math.cos(b), c + r * math.sin(b)), (c + R * math.cos(a), c + R * math.sin(a)), (c + r * math.cos(d), c + r * math.sin(d))])
            cv2.fillPoly(im, [q], C[1] if k % 2 else C[3], cv2.LINE_AA)
        cv2.circle(im, (c, c), int(n * .09), C[2], -1, cv2.LINE_AA)
        for x in (0, n):
            for y in (0, n): cv2.circle(im, (x, y), int(n * .2), C[1], -1, cv2.LINE_AA); cv2.circle(im, (x, y), int(n * .11), C[2], -1, cv2.LINE_AA)
    elif kind == 'fans':
        for x, y in ((0, 0), (n, 0), (0, n), (n, n), (c, c)):
            for q, col in ((.5, C[1]), (.41, C[0]), (.33, C[3]), (.22, C[0]), (.14, C[2])): cv2.circle(im, (x, y), int(n * q), col, -1, cv2.LINE_AA)
    elif kind == 'cross':
        for x, y, q in ((c, c, .36), (0, 0, .36), (n, 0, .36), (0, n, .36), (n, n, .36)):
            col = C[1] if x == c else C[3]; w = int(n * .15); L = int(n * q)
            cv2.rectangle(im, (x - L, y - w), (x + L, y + w), col, -1); cv2.rectangle(im, (x - w, y - L), (x + w, y + L), col, -1)
            for dx, dy in ((L, 0), (-L, 0), (0, L), (0, -L)): cv2.circle(im, (x + dx, y + dy), w, col, -1, cv2.LINE_AA)
            cv2.circle(im, (x, y), int(n * .1), C[2], -1, cv2.LINE_AA)
    elif kind == 'hexes':
        for x, y, col in ((c, c, C[1]), (0, 0, C[2]), (n, 0, C[2]), (0, n, C[2]), (n, n, C[2])):
            for q, cc in ((.47, col), (.36, C[0]), (.27, col if col != C[2] else C[3])):
                cv2.fillPoly(im, [P([(x + n * q * math.cos(math.pi * (k + .5) / 4) * 1.08, y + n * q * math.sin(math.pi * (k + .5) / 4) * 1.08) for k in range(8)])], cc, cv2.LINE_AA)
    else:                                                                   # waves: three bands that run from tile to tile
        x = np.arange(n); y = np.arange(n)[:, None]
        for q, col in ((.0, C[1]), (.36, C[3]), (.66, C[2])):
            m = np.abs(((y / n - q + .13 * np.sin(2 * np.pi * x / n)) + .5) % 1 - .5) < (.1 if col != C[2] else .04); im[m] = col
    return cv2.resize(im, (T, T), interpolation=cv2.INTER_AREA).astype(np.float32)


class Video(Base):
    STYLE, SECS = 'wash', (12, 17)

    def plan(self, r):
        self.floor = K.pick('floor', FLOORS, r); self.cname = K.pick('colours', sorted(COLOURS), r); self.lineno = int(K.pick('line', ['0', '1', '2', '3'], r))
        C = COLOURS[self.cname]; seed = self.seed
        t = tile(self.floor, C); nx, ny = W // T + 1, H // T + 2; floor = np.tile(t, (ny, nx, 1))[:H, :W]
        ys, xs = np.mgrid[0:H, 0:W].astype(np.float32); ex = np.minimum(xs % T, T - xs % T); ey = np.minimum(ys % T, T - ys % T); e = np.minimum(ex, ey)
        grout = np.clip(3.6 - e, 0, 1)[..., None]; rng = np.random.default_rng(seed); tone = 1 + .05 * rng.standard_normal((ny, nx)).astype(np.float32)
        tone = np.kron(tone, np.ones((T, T), np.float32))[:H, :W, None]
        bev = relief(np.clip(e, 0, 9) * 1.6, .5)[..., None]; grain = noise(H, W, 1.2, seed + 1)[..., None]
        clean = (floor * tone * (1 - grout) + np.array(C[4], np.float32) * .72 * grout) * bev + 2.2 * grain
        sheen = np.exp(-((xs + ys * .62 - 900) / 260) ** 2)[..., None] + .6 * np.exp(-((xs + ys * .62 - 1700) / 150) ** 2)[..., None]
        self.clean = np.clip(clean * .97 + 24 * sheen, 0, 255).astype(np.uint8)
        # the dirt: mud in three sizes, thicker in the joints, with a little of the pattern ghosting through so there is something to guess
        d1, d2, d3 = noise(H, W, 90, seed + 2), noise(H, W, 22, seed + 3), noise(H, W, 3.2, seed + 4)
        hm = d2 * 5 + d3 * 2.6 + np.clip(7 - e, 0, 7) * -.8; mud = np.array((74, 60, 44), np.float32) * (1 + .13 * d1 + .1 * d2)[..., None]
        moss = np.clip(d1 * .7 + d2 * .5 + np.clip(20 - e, 0, 20) / 20 - .7, 0, 1)[..., None] * .6
        mud = mud * (1 - moss) + np.array((66, 74, 44), np.float32) * moss
        ghost = np.clip(.1 - .05 * d2 - .05 * d1, 0, .22)[..., None]
        self.dirty = np.clip((mud * (1 - ghost) + clean * .55 * ghost) * relief(hm, .16)[..., None], 0, 255).astype(np.uint8)
        # the walk: ROWS rows, each the same whole number of half beats, the last one done on the bar line; already moving on frame 0
        self.start = -int(.35 * self.land / ROWS); self.per = (self.land - self.start) / ROWS
        self.edge = noise(H, W, 7, seed + 5) * 7
        self.facts = dict(rows=ROWS, row_s=round(self.per / FPS, 2)); self.rewind()

    def rewind(self): self.img = self.dirty.copy(); self.mask = np.zeros((H, W), np.uint8); self.at = None; self.drops = []; self.rnd = random.Random(self.seed + 9)

    def head(self, i):
        """Where the nozzle points: rows from the top down, there and back, quick to turn."""
        u = min(max((i - self.start) / self.per, 0), ROWS - 1e-6); k = int(u); x = u - k; x = -10 + (W + 20) * x
        return ((x if k % 2 == 0 else W - x), (k + .5) * RH, 1 if k % 2 == 0 else -1)

    def wash(self, i):
        x1, y1, way = self.head(i); self.way = way if not self.at else self.at[2]
        x0 = self.at[0] if self.at and abs(self.at[1] - y1) < 1 else (-60 if way > 0 else W + 60)
        if self.at and abs(self.at[1] - y1) >= 1:                                     # the end of the row before
            self._swath(self.at[0], W + 80 if self.at[2] > 0 else -80, self.at[1])
        self.way = way; self._swath(x0, x1, y1); self.at = (x1, y1, way)

    def _swath(self, x0, x1, y):
        a, b = sorted((x0, x1)); a, b = max(0, int(a) - 70), min(W, int(b) + 70)
        if b <= a: return
        y0, y1 = max(0, int(y - RH / 2 - 22)), min(H, int(y + RH / 2 + 22)); ys, xs = np.mgrid[y0:y1, a:b].astype(np.float32)
        e = np.clip(self.edge[y0:y1, a:b], -20, 14); lo, hi = sorted((x0, x1))
        front = (hi + 20 - xs) if self.way > 0 else (xs - lo + 20)                          # only the leading edge is ragged; behind it nothing is missed
        m = np.minimum(RH / 2 + 16 - np.abs(ys - y) + np.maximum(e, -11), front + e * 1.6)
        m = (np.clip(m / 9 + .5, 0, 1) * 255).astype(np.uint8); M = self.mask[y0:y1, a:b]; np.maximum(M, m, out=M)
        w = M[..., None].astype(np.uint16); self.img[y0:y1, a:b] = ((self.clean[y0:y1, a:b] * w + self.dirty[y0:y1, a:b] * (255 - w)) // 255).astype(np.uint8)

    def picture(self, i):
        if self.at is None:
            for j in range(self.start, 0): self.wash(j)
            self.done = -1
        for j in range(self.done + 1, i + 1): self.wash(j)
        self.done = i
        if i >= self.land: self.img = self.clean.copy(); self.mask[:] = 255                 # the last few specks go with the last pass
        o = self.img.copy(); pct = 100 * float(self.mask.mean()) / 255
        going = i < self.land
        if going:
            x, y, way = self.head(i); k = float(self.kick[i]); q = random.Random(i * 7 + self.seed)
            hx, hy = x - way * 40 + 180, y + 560                                    # the lance comes up from the lower right
            tip = (x + 26, y + 96)
            # dirty water thrown ahead of the fan, and mist
            lay = np.zeros((H // 2, W // 2), np.uint8)
            for _ in range(70):
                a = q.gauss(0, 1); L = q.random() ** .6 * (120 + 90 * k)
                cx, cy = x + way * (20 + L * abs(math.cos(a * .7))), y + a * RH * .42; cv2.circle(lay, (int(cx / 2), int(cy / 2)), q.choice([1, 1, 2, 2, 3, 5]), q.randrange(90, 235), -1, cv2.LINE_AA)
            fan = np.array([(tip[0] - 8, tip[1]), (tip[0] + 8, tip[1]), (x + way * 26 + 6, y + RH / 2 - 4), (x + way * 26, y - RH / 2 + 4), (x - 20, y - RH / 2 + 4), (x - 26, y + RH / 2 - 4)])
            f2 = np.zeros_like(lay); cv2.fillPoly(f2, [cv2.convexHull((fan / 2).astype(np.int32))], 120, cv2.LINE_AA)
            for _ in range(26):
                t = q.uniform(-1, 1); cv2.line(f2, (int(tip[0] / 2), int(tip[1] / 2)), (int((x + q.uniform(-16, 22) * 1.0) / 2), int((y + t * RH / 2) / 2)), q.randrange(130, 230), 1, cv2.LINE_AA)
            f2 = cv2.GaussianBlur(f2, (0, 0), 2.2); cv2.ellipse(lay, (int(x / 2), int(y / 2)), (12, int(RH / 4)), 0, 0, 360, 215, -1, cv2.LINE_AA)
            lay = cv2.max(cv2.GaussianBlur(lay, (0, 0), 1.6), f2); a = cv2.resize(lay, (W, H))[..., None].astype(np.float32) / 255 * .82
            y0, y1 = max(0, int(y - 330)), min(H, int(y + 330)); o[y0:y1] = (o[y0:y1] * (1 - a[y0:y1]) + np.array((236, 244, 248), np.float32) * a[y0:y1]).astype(np.uint8)
            # the lance, with its shadow
            sh = np.full((H // 4, W // 4), 0, np.uint8); cv2.line(sh, (int((tip[0] + 46) / 4), int((tip[1] + 60) / 4)), (int((hx + 90) / 4), int((hy + 90) / 4)), 150, 11, cv2.LINE_AA)
            a = cv2.resize(cv2.GaussianBlur(sh, (0, 0), 4), (W, H))[..., None].astype(np.float32) / 255
            o = (o * (1 - a * .75)).astype(np.uint8); P = lambda p: (int(p[0]), int(p[1]))
            for w, c in ((34, (40, 42, 48)), (22, (92, 96, 106)), (7, (196, 202, 212))): cv2.line(o, P(tip), P((hx, hy)), c, w, cv2.LINE_AA)
            g = (tip[0] + (hx - tip[0]) * .62, tip[1] + (hy - tip[1]) * .62)
            cv2.line(o, P(g), P((hx, hy)), (24, 26, 30), 62, cv2.LINE_AA); cv2.line(o, P(g), P((hx, hy)), (248, 196, 24), 48, cv2.LINE_AA)
            cv2.line(o, P(tip), P((tip[0] + (hx - tip[0]) * .1, tip[1] + (hy - tip[1]) * .1)), (248, 196, 24), 30, cv2.LINE_AA)
        else:
            u = (i - self.land) / 34.0                                              # clean: one glint runs across the wet floor
            if u < 1:
                g = np.exp(-((np.arange(W, dtype=np.float32)[None, :] + np.arange(H, dtype=np.float32)[:, None] * .62 - 2400 * u) / 110) ** 2)[..., None]
                o = np.clip(o + 95 * g, 0, 255).astype(np.uint8)
        # words on a soft dark band so they read over mud and over tile
        o = o.copy(); b = self.band(); o = (o * b).astype(np.uint8)
        col = (150, 255, 170) if not going else (255, 255, 255)
        return self.type(o, [(LINES[self.lineno], BODY, 60, (255, 255, 255), W / 2, 300, 3), ('%d%%' % (100 if not going else min(99, int(pct))), HEAD, 120, col, W / 2, 1352, 4), ('clean', BODY, 40, (240, 240, 240), W / 2, 1432, 3)], credit=(236, 236, 240), cy=1500)

    def band(self):
        if not hasattr(self, '_b'):
            y = np.arange(H, dtype=np.float32); self._b = (1 - .52 * np.exp(-((y - 300) / 74) ** 2) - .5 * np.exp(-((y - 1405) / 120) ** 2))[:, None, None]
        return self._b


if __name__ == '__main__': main(Video)
