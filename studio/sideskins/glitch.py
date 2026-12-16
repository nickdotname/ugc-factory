"""`glitch` (campaign glitch_archive): two walls of big blocks, each a broken frame drawn here in code (no footage: colour noise, a few
plain shapes, pixel-sorted drips), put together the way a datamosh is: every block shows the picture dragged along its own
motion vector. A wall's vectors only advance on its part's hits, and each hit tears a new set of rows sideways and
pulls the colour channels apart; the other wall is the same wreck in grey, held. One white block twitches on every
beat, in the freeze too."""
import colorsys, math, os, random
import numpy as np
import cv2
from sideskins import PW, PH, REPO, OFF, height, at, shade

CAMPAIGN = 'glitch_archive'
# glitch.archive.exe: a black page, the name line in Montserrat, everything else in the recorder's capitals (DejaVu
# Sans Mono: "REC", "KEYFRAMES DROPPED"). The pairs are its own: the two channels of its rgb drift, its night tone
# against the other channel, its thermal tone's two ends.
THEME = dict(font='Montserrat-ExtraBold.ttf', wt=None, cap='DejaVuSansMono-Bold.ttf', cwt=None, bg=(4, 4, 7), ink=(245, 245, 245), dim=(138, 140, 152), rule=(44, 46, 56), case='upper', px=1,
             palettes={'drift': ((255, 62, 84), (50, 216, 255)), 'night': ((92, 255, 122), (255, 84, 222)), 'thermal': ((255, 150, 40), (136, 96, 255))})
SAYS = dict(open=('Pick a wall.', 'It breaks when yours plays.'), left1=('Left wall, break.', 'The {L} are yours.'), left2=('Right wall, hold.', 'Not one block.'),
            right1=('Left, hold the frame.', 'Right, take the {R}.'), right2=('Still with it?', 'It speeds up now.'), swap2='Trade every two beats.', swap1='Now every beat.',
            count='Both walls, hold.', all='Both walls. Break.', egg=('One block on the {side}', 'never held still.'), ask=('Did you catch it', 'in the freeze?'))
HW = PW // 2; B = 54; NC, NR = HW // B, PH // B        # a wall is 10 x 15 blocks of 54 px
DRAG = 15.0                                # px a hit drags a block's picture along its vector
INK = (4, 4, 7)


def turns(u):
    """Hits so far by each frame, each one eased over its hop; nothing is added while the phase is -1 (resting or dark)."""
    u = np.asarray(u, np.float32); c = np.clip(u, 0, 1); s = c * c * (3 - 2 * c)
    fresh = np.r_[True, (u[1:] < u[:-1]) | (u[:-1] < 0)]
    return np.cumsum(np.where(u >= 0, np.maximum(0, s - np.where(fresh, 0, np.r_[0, s[:-1]])), 0))


def frame(rng, col):
    """A wall's picture, PH x HW: what a frame looks like after its key frames are gone. Smooth noise with a few plain
    shapes in it, dragged sideways, part of it in 18 px macroblocks, coloured along a ramp through the wall's colour,
    then runs of columns sorted by brightness (the drips)."""
    def noise(n):
        return cv2.resize(rng.random((n * 3 // 2 + 2, n + 2)).astype(np.float32), (HW, PH), interpolation=cv2.INTER_CUBIC)
    v = 0.5 * noise(3) + 0.3 * noise(7) + 0.2 * noise(17)
    shapes = np.zeros((PH, HW), np.float32)
    for _ in range(6):
        x, y, s, g = int(rng.integers(0, HW)), int(rng.integers(0, PH)), int(rng.integers(50, 170)), float(rng.choice([-0.3, 0.3, 0.42]))
        if rng.random() < 0.5: cv2.circle(shapes, (x, y), s, g, -1, cv2.LINE_AA)
        else: cv2.rectangle(shapes, (x - s, y - s // 3), (x + s, y + s // 3), g, -1)
    v = cv2.blur(v + shapes, (41, 3)) * 0.7 + (v + shapes) * 0.3
    small = cv2.resize(cv2.resize(v, (HW // 18, PH // 18), interpolation=cv2.INTER_AREA), (HW, PH), interpolation=cv2.INTER_NEAREST)
    v = np.where(noise(5) > 0.52, small, v); lo, hi = np.percentile(v, [2, 98]); v = np.clip((v - lo) / (hi - lo), 0, 1)
    h, s, _ = colorsys.rgb_to_hsv(*[c / 255.0 for c in col])
    stops = [(0.0, (h - 0.24, 0.9, 0.08)), (0.28, (h - 0.10, 0.95, 0.42)), (0.56, (h, max(s, 0.75), 0.97)), (0.8, (h + 0.07, 0.62, 1.0)), (1.0, (h + 0.15, 0.5, 0.95))]
    rgb = np.array([colorsys.hsv_to_rgb(a % 1.0, b, c) for _x, (a, b, c) in stops]); f = np.linspace(0, 1, 256)
    ramp = (np.stack([np.interp(f, [x for x, _ in stops], rgb[:, k]) for k in range(3)], 1) * 255).astype(np.uint8)
    img = ramp[(v * 255).astype(np.uint8)]
    for _ in range(16):
        x0, w, y0, hh = int(rng.integers(0, HW - 48)), int(rng.integers(6, 46)), int(rng.integers(0, PH - 140)), int(rng.integers(120, 430))
        seg = img[y0:y0 + hh, x0:x0 + w]; order = np.argsort(seg.astype(np.int32).sum(2), axis=0)
        img[y0:y0 + hh, x0:x0 + w] = np.take_along_axis(seg, order[..., None], 0)
    return img


class Skin:
    """Two walls of blocks; see the module note."""

    def __init__(self, seed, cols, egg_side):
        self.cols = cols; self.seed = seed; r = random.Random(seed); rng = np.random.default_rng(seed)
        self.tex = []; self.grey = []; self.vec = []; self.tear = []
        for side in (0, 1):
            img = frame(rng, cols[side]); lum = (img @ np.array([0.3, 0.59, 0.11]))[..., None]
            self.tex.append(np.tile(img, (2, 2, 1))); self.grey.append(np.tile(np.clip(lum * [0.34, 0.36, 0.45] + [10, 10, 14], 0, 255).astype(np.uint8), (2, 2, 1)))
            a = rng.uniform(0, 6.283) + 1.6 * cv2.resize(rng.random((4, 3)).astype(np.float32), (NC, NR), interpolation=cv2.INTER_CUBIC)      # neighbours move alike, as things in a shot do
            m = 0.35 + 0.65 * rng.random((NR, NC)); self.vec.append((np.cos(a) * m, np.sin(a) * m))
            t = rng.integers(-3, 4, (600, NR)) * (B // 2) * (rng.random((600, NR)) < 0.3); t[0] = 0; self.tear.append(t.astype(np.float32))      # which rows are torn after each hit, and how far
        want = 1 if egg_side == 'right' else 0
        self.e = dict(side=want, c=r.randrange(2, NC - 2), r=r.randrange(3, NR - 3)); self.home = np.mgrid[0:NR, 0:NC] * B
        self._u = None; self._wall = {}

    def clocks(self, i, st):
        if self._u is not st['u']: self._u = st['u']; self._T = {k: turns(st['u'][k]) for k in 'LRE'}
        return [float(self._T[k][min(max(i, 0), len(self._T[k]) - 1)]) for k in 'LRE']

    def wall(self, side, T, on, fl):
        """A wall after T hits (PH x HW x 3): lit, with its channels pulled apart by the hit, or the same thing in grey."""
        key = (round(T, 5), on, round(fl, 3) if on else 0)
        if self._wall.get(side, (None, None))[0] == key: return self._wall[side][1]
        src = (self.tex if on else self.grey)[side]; vx, vy = self.vec[side]; out = np.empty((PH, HW, 3), np.uint8)
        oy = np.mod(self.home[0] + vy * T * DRAG, PH).astype(np.int32); ox = np.mod(self.home[1] + vx * T * DRAG, HW).astype(np.int32)
        n = int(T); tear = self.tear[side]; k = T - n; sh = np.rint(tear[n % 600] * (1 - k) + tear[(n + 1) % 600] * k).astype(np.int32)
        for row in range(NR):
            y = row * B
            for c in range(NC): out[y:y + B, c * B:(c + 1) * B] = src[oy[row, c]:oy[row, c] + B, ox[row, c]:ox[row, c] + B]
            if sh[row]: out[y:y + B] = np.roll(out[y:y + B], int(sh[row]), axis=1)                 # a torn row
        if on:
            d = int(round(12 * fl))
            if d: out[..., 0] = np.roll(out[..., 0], d, axis=1); out[..., 2] = np.roll(out[..., 2], -d, axis=1)
            out = cv2.convertScaleAbs(out, alpha=0.80 + 0.28 * fl)
        self._wall[side] = (key, out)
        return out

    def where(self, i, st):
        """(left, top, drift) of the white block: it slips sideways and back on every beat, one way then the other."""
        TE = self.clocks(i, st)[2]; h = height(at(st, 'E', i)); way = 1 if int(TE + 1e-4) % 2 else -1; e = self.e
        return e['side'] * HW + e['c'] * B + int(round(way * 30 * h)), e['r'] * B - int(round(8 * h)), int(round(7 * h))

    def draw(self, i, st):
        img = np.empty((PH, PW, 3), np.uint8); T = self.clocks(i, st)
        for side in (0, 1): img[:, side * HW:(side + 1) * HW] = self.wall(side, T[side], bool(st['on'][side]), float(st['flash'][side]))
        cv2.line(img, (HW, 0), (HW, PH), INK, 5)
        x, y, d = self.where(i, st)
        if d: cv2.rectangle(img, (x - d, y), (x + B - 1 - d, y + B - 1), (255, 40, 70), -1); cv2.rectangle(img, (x + d, y), (x + B - 1 + d, y + B - 1), (40, 230, 255), -1)
        cv2.rectangle(img, (x, y), (x + B - 1, y + B - 1), (255, 255, 255), -1)
        tc = st.get('conf', -1.0)
        if tc >= 0:                                                             # the paper is blocks too
            r = random.Random(self.seed + 77)
            for k in range(70):
                x0, delay, speed, c = r.randrange(PW), r.uniform(0, 1.6), r.uniform(240, 400), r.choice([self.cols[0], self.cols[1], (255, 255, 255)])
                yy = int(-20 + speed * (tc - delay)) // 6 * 6; xx = (x0 + int(18 * math.sin(3 * tc + k))) // 6 * 6
                if tc >= delay and yy < PH: cv2.rectangle(img, (xx, yy), (xx + 11, yy + 11), c, -1)
        return img

    def egg(self, i, st):
        x, y, _d = self.where(i, st)
        return (x + B // 2, y)
