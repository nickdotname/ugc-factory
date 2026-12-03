"""Paint poured into a shape until it is full to the brim: the `pour` scene of studio/fluid_video.py (physics.bounce.lab),
2026-12-02 (docs/brain/research/satisfying-artsy.md).

A falling-liquid cellular automaton on a 270 x 480 grid (4 px cells): every step each cell of paint falls if the cell
under it is free, else slides down the way it is going, else runs sideways that way until something stops it and
turns round, so it pours, pools and levels like a runny liquid. It is a cellular automaton, not Navier-Stokes, and the screen says so. The vessel (a lab flask, a
bottle, a guitar standing on its end, a light bulb upside down) is open only at its mouth; paint can be nowhere but inside it
or in the stream above the mouth, so nothing is ever spilled. Exactly as many cells of paint are poured as the vessel
holds: the stream follows the kick (more paint on a hit), thins to a trickle for the last 6%, and the last cell lands in
the top of the neck, then the vessel flashes full. The colour changes on every bar line, so the paint stacks in layers.
The fill % on screen is counted from the grid every frame.
"""
import math
import numpy as np, cv2
from PIL import Image, ImageDraw

W, H = 1080, 1920
C = 4                                  # px per cell
GW, GH = W // C, H // C
MOUTH_Y = 600                          # px: where every vessel's mouth is (under the words at the top)
NOZZLE_Y = 545                        # px: where the stream comes out

PAINTS = {   # five colours a set, poured in this order and round again
    'sunset': [(255, 94, 77), (255, 166, 48), (255, 214, 102), (232, 72, 138), (130, 52, 140)],
    'candy': [(255, 133, 192), (120, 210, 255), (255, 236, 120), (176, 132, 255), (110, 230, 190)],
    'ocean': [(20, 92, 160), (40, 170, 200), (236, 230, 210), (110, 214, 220), (12, 52, 100)],
    'neon': [(255, 60, 172), (60, 230, 255), (190, 255, 70), (255, 150, 40), (140, 90, 255)],
}
VESSELS = ['flask', 'bottle', 'guitar', 'bulb']
NAMES = {'flask': 'a lab flask', 'bottle': 'a bottle', 'guitar': 'a guitar', 'bulb': 'a light bulb'}


def ellipse(cx, cy, rx, ry, n=64):
    return [(cx + rx * math.cos(2 * math.pi * k / n), cy + ry * math.sin(2 * math.pi * k / n)) for k in range(n)]


def vessel_parts(kind, cx=W / 2, top=MOUTH_Y, bottom=1230):
    """Polygons (in px) whose union is the inside of the vessel; its mouth is at y = top."""
    if kind == 'flask':
        return [[(cx - 46, top), (cx + 46, top), (cx + 46, top + 190), (cx + 230, bottom - 30), (cx + 200, bottom), (cx - 200, bottom),
                 (cx - 230, bottom - 30), (cx - 46, top + 190)]]
    if kind == 'bottle':
        sh = [(cx + 46 + 150 * (1 - math.cos(a)) , top + 170 + 110 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 12)]
        right = [(cx + 46, top)] + sh + [(cx + 196, bottom - 40), (cx + 156, bottom)]
        left = [(2 * cx - x, y) for x, y in right][::-1]
        return [right + left]
    if kind == 'guitar':
        return [[(cx - 38, top), (cx + 38, top), (cx + 38, top + 60), (cx - 38, top + 60)],
                [(cx - 24, top + 50), (cx + 24, top + 50), (cx + 24, top + 330), (cx - 24, top + 330)],
                ellipse(cx, top + 400, 150, 112), ellipse(cx, bottom - 145, 196, 146),
                [(cx - 120, top + 420), (cx + 120, top + 420), (cx + 150, bottom - 220), (cx - 150, bottom - 220)]]
    # a light bulb upside down: the screw base is the neck
    return [[(cx - 64, top), (cx + 64, top), (cx + 64, top + 150), (cx - 64, top + 150)],
            [(cx - 64, top + 140), (cx + 64, top + 140), (cx + 130, top + 300), (cx - 130, top + 300)],
            ellipse(cx, bottom - 215, 215, 215)]


class Pour:
    STEPS = 16                         # automaton steps a video frame

    def __init__(self, kind, paint, kicks_env, bars, n, seed, fps=30):
        self.kind, self.n, self.fps = kind, n, fps
        self.rng = np.random.default_rng(seed * 3 + 1)
        mk = Image.new('L', (W, H), 0); d = ImageDraw.Draw(mk)
        for p in vessel_parts(kind): d.polygon(p, fill=255)
        full = np.asarray(mk, np.float32) / 255
        self.mask_px = full
        inside = cv2.resize(full, (GW, GH), interpolation=cv2.INTER_AREA) > 0.6
        top = int(np.nonzero(inside.any(1))[0].min()); self.top = top
        cols = np.nonzero(inside[top])[0]; self.mx0, self.mx1 = int(cols.min()), int(cols.max())
        mid = (self.mx0 + self.mx1) // 2; self.nz = (mid - 3, mid + 4)        # the stream: 7 cells wide, over the mouth
        stream = np.zeros_like(inside); stream[NOZZLE_Y // C:top, self.nz[0] - 1:self.nz[1] + 1] = True
        # only what paint can reach (moving down or sideways from the mouth) counts: a pocket above its own way in would
        # never fill, and "full" would never come
        reach = np.zeros_like(inside); reach[top] = inside[top]
        while True:
            nxt = reach.copy(); nxt[1:] |= reach[:-1]; nxt[:, 1:] |= reach[:, :-1]; nxt[:, :-1] |= reach[:, 1:]; nxt &= inside
            if (nxt == reach).all(): break
            reach = nxt
        inside = reach
        self.inside, self.allowed = inside, inside | stream
        self.cap = int(inside.sum())
        self.L = np.zeros((GH, GW), np.int8); self.D = np.ones((GH, GW), np.int8)
        self.paint = np.array(PAINTS[paint], np.float32)
        self.tone = (0.9 + 0.1 * self.rng.random((GH, GW))).astype(np.float32)   # grain in the paint, fixed per cell
        # how much to pour each frame: kick-shaped, the last 6% a trickle, all of it by 2 s before the end
        t0, t1 = int(0.1 * fps), max(int(0.1 * fps) + 30, n - int(2.0 * fps))
        w = np.zeros(n); w[t0:t1] = 0.55 + np.asarray(kicks_env[t0:t1], float)
        c = np.cumsum(w) / max(w.sum(), 1e-9)
        tr = np.searchsorted(c, 0.94); w[tr:t1] *= 0.35; c = np.cumsum(w) / max(w.sum(), 1e-9)
        self.target = np.round(c * self.cap).astype(int)                     # paint poured by the end of each frame
        self.poured = 0
        self.colour_at = np.zeros(n, np.int8)                                # the colour on each frame: a new one every bar
        k = 1
        for f in range(n):
            if f in bars and f > 0: k += 1
            self.colour_at[f] = (k - 1) % len(PAINTS[paint]) + 1
        self.full_at = None; self.done = 0

    def step(self, emit, colour):
        """One automaton step. Every cell of paint carries a direction (left or right) it keeps until something stops it,
        so a pool spreads out at a cell a step and levels like a liquid instead of piling like sand."""
        L, D, A = self.L, self.D, self.allowed
        if emit:                                                             # out of the nozzle
            row = NOZZLE_Y // C; free = np.nonzero(L[row, self.nz[0]:self.nz[1]] == 0)[0][:emit]
            L[row, self.nz[0] + free] = colour; D[row, self.nz[0] + free] = self.rng.choice(np.array([-1, 1], np.int8), len(free)); self.poured += len(free)

        def move(src, dst, mv):                                              # src/dst: slices of L and D the same shape
            L[dst][mv] = L[src][mv]; D[dst][mv] = D[src][mv]; L[src][mv] = 0
        for _ in range(2):                                                   # fall (two cells a step: a solid stream)
            empty = (L == 0) & A
            move((slice(0, -1), slice(None)), (slice(1, None), slice(None)), (L[:-1] > 0) & empty[1:])
        # slide down its own way, only off paint that is settled (two deep or on the glass): the falling stream stays a stream
        empty = (L == 0) & A; held = np.ones((GH, GW), bool); held[:-2] = ~empty[1:-1] & ~empty[2:]
        move((slice(0, -1), slice(1, None)), (slice(1, None), slice(0, -1)), (L[:-1, 1:] > 0) & (D[:-1, 1:] < 0) & held[:-1, 1:] & empty[1:, :-1])
        empty = (L == 0) & A; held = np.ones((GH, GW), bool); held[:-2] = ~empty[1:-1] & ~empty[2:]
        move((slice(0, -1), slice(0, -1)), (slice(1, None), slice(1, None)), (L[:-1, :-1] > 0) & (D[:-1, :-1] > 0) & held[:-1, :-1] & empty[1:, 1:])
        for _ in range(2):                                                   # flow sideways (twice a step: runny paint)
            empty = (L == 0) & A; rest = np.ones((GH, GW), bool); rest[:-1] = ~empty[1:]
            go = (L[:, 1:] > 0) & rest[:, 1:] & (D[:, 1:] < 0)
            mv = go & empty[:, :-1]; D[:, 1:][go & ~mv] = 1                   # blocked: turn round
            D[:, 0][(L[:, 0] > 0) & (D[:, 0] < 0)] = 1
            move((slice(None), slice(1, None)), (slice(None), slice(0, -1)), mv)
            empty = (L == 0) & A; rest = np.ones((GH, GW), bool); rest[:-1] = ~empty[1:]
            go = (L[:, :-1] > 0) & rest[:, :-1] & (D[:, :-1] > 0)
            mv = go & empty[:, 1:]; D[:, :-1][go & ~mv] = -1
            D[:, -1][(L[:, -1] > 0) & (D[:, -1] > 0)] = -1
            move((slice(None), slice(0, -1)), (slice(None), slice(1, None)), mv)

    def advance(self, i):
        want = int(self.target[min(i, self.n - 1)]) if i < self.n else self.cap
        for s in range(self.STEPS):
            left = max(0, min(want, self.cap) - self.poured)
            self.step(min(left, int(math.ceil(left / (self.STEPS - s)))), int(self.colour_at[min(i, self.n - 1)]))
        self.done = int(((self.L > 0) & self.inside).sum())
        if self.full_at is None and self.done >= self.cap: self.full_at = i

    def fill(self):
        return self.done / self.cap

    def draw(self, bg, i, kick):
        """The vessel and its paint over bg (H x W x 3 float), at frame i."""
        L = self.L; occ = (L > 0).astype(np.float32)
        col = self.paint[np.maximum(L, 1) - 1] * self.tone[..., None]
        # the top surface of the paint catches the light
        surf = (occ > 0) & np.r_[np.ones((1, GW), bool), L[:-1] == 0]
        col = np.where(surf[..., None], np.minimum(col * 1.25 + 30, 255), col)
        big = cv2.resize(col, (W, H), interpolation=cv2.INTER_NEAREST)
        a = cv2.resize(occ, (W, H), interpolation=cv2.INTER_NEAREST)
        a = cv2.GaussianBlur(a, (0, 0), 1.2)[..., None]; big = cv2.GaussianBlur(big, (0, 0), 1.2)
        glass = self.mask_px[..., None]
        img = bg * (1 - 0.35 * glass) + np.array([40, 44, 60], np.float32) * 0.35 * glass   # the glass, a shade lighter
        img = img * (1 - a) + big * a
        # sheen: a soft vertical highlight down the left of the glass
        if not hasattr(self, '_sheen'):
            e = cv2.Canny((self.mask_px * 255).astype(np.uint8), 50, 150).astype(np.float32) / 255
            self._edge = cv2.GaussianBlur(cv2.dilate(e, np.ones((5, 5), np.uint8)), (0, 0), 1.0)[..., None]
            xs = np.nonzero(self.mask_px.any(0))[0]; x0, x1 = xs.min(), xs.max()
            sh = np.zeros((H, W), np.float32); sh[:, x0 + int(0.12 * (x1 - x0)):x0 + int(0.17 * (x1 - x0))] = 1
            self._sheen = cv2.GaussianBlur(sh * self.mask_px, (0, 0), 6)[..., None]
        img = img + self._sheen * 40
        if self.kind == 'guitar':                                            # read as a guitar: pegs, sound hole, bridge, strings
            if not hasattr(self, '_gtr'):
                cx = W / 2; top = MOUTH_Y; bot = 1230; g = Image.new('L', (W, H), 0); d = ImageDraw.Draw(g)
                for k in range(3):
                    for sx in (-1, 1): d.ellipse((cx + sx * 50 - 9, top + 10 + 17 * k - 6, cx + sx * 50 + 9, top + 10 + 17 * k + 6), fill=255)
                d.ellipse((cx - 52, top + 470 - 52, cx + 52, top + 470 + 52), outline=255, width=7)
                d.rectangle((cx - 70, bot - 120, cx + 70, bot - 104), fill=255)
                for k in range(6): d.line((cx - 15 + 6 * k, top + 6, cx - 50 + 20 * k, bot - 112), fill=150, width=2)
                self._gtr = cv2.GaussianBlur(np.asarray(g, np.float32) / 255, (0, 0), 0.8)[..., None]
            img = img * (1 - 0.8 * self._gtr) + np.array([235, 228, 210], np.float32) * 0.8 * self._gtr
        if self.kind == 'bulb':                                              # the screw threads and the contact
            if not hasattr(self, '_blb'):
                cx = W / 2; top = MOUTH_Y; g = Image.new('L', (W, H), 0); d = ImageDraw.Draw(g)
                for k in range(5): d.line((cx - 64, top + 22 + 26 * k, cx + 64, top + 34 + 26 * k), fill=200, width=4)
                d.line((cx - 40, top + 300, cx - 20, top + 420), fill=120, width=3); d.line((cx + 40, top + 300, cx + 20, top + 420), fill=120, width=3)
                d.arc((cx - 22, top + 400, cx + 22, top + 440), 0, 180, fill=160, width=3)
                self._blb = cv2.GaussianBlur(np.asarray(g, np.float32) / 255, (0, 0), 0.8)[..., None]
            img = img * (1 - 0.8 * self._blb) + np.array([235, 228, 210], np.float32) * 0.8 * self._blb
        flash = 0.0
        if self.full_at is not None: flash = max(0.0, 1 - (i - self.full_at) / 12)
        img = img * (1 - self._edge) + np.array([235, 240, 250], np.float32) * self._edge * (1 + 0.5 * flash)
        if flash > 0: img = img + glass * flash * 60
        # the nozzle
        x0, x1 = (self.nz[0] - 3) * C, (self.nz[1] + 3) * C
        img[NOZZLE_Y - 70:NOZZLE_Y, x0:x1] = (150, 156, 170); img[NOZZLE_Y - 70:NOZZLE_Y - 60, x0 - 16:x1 + 16] = (190, 196, 210)
        return img
