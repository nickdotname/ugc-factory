"""`psy` (campaign psy_station): one full-frame kaleidoscope cut down the middle. Each half is the page's own kaleido field with its
own clock, and the clock only runs on its part's hits: the bands bloom outwards a step a hit, in that half's colours,
and its rings of beads swell out with them; the other half is the same pattern in grey, stopped. One white bead swells
on every beat, in the freeze too."""
import colorsys, math, os, random
import numpy as np
import cv2
from sideskins import PW, PH, REPO, OFF, height, at, shade, confetti

CAMPAIGN = 'psy_station'
# psychedelic.station: saturated fields edge to edge on a near-black violet page, Poppins for every word. The pairs are
# the colours its fields show most: neon's pink against green, acid's yellow against blue, sunset's orange against violet.
THEME = dict(font='Poppins-Bold.ttf', wt=None, cap='Poppins-Bold.ttf', cwt=None, bg=(9, 5, 16), ink=(250, 244, 255), dim=(150, 132, 178), rule=(52, 38, 76), case=None, px=1,
             palettes={'neon': ((255, 50, 130), (60, 225, 135)), 'acid': ((250, 212, 60), (70, 140, 255)), 'sunset': ((255, 128, 50), (176, 96, 255))})
SAYS = dict(open=('Pick a half.', 'It only blooms when yours plays.'), left1=('Left half, bloom.', 'The {L} are yours.'), left2=('Right half, stay grey.', 'Do not move.'),
            right1=('Left, go still.', 'Right, here is your {R}.'), right2=('That was slow.', 'Now it speeds up.'), swap2='Trade every two beats.', swap1='Now every beat.',
            count='Both halves, freeze.', all='BOTH HALVES. BLOOM.', egg=('One bead on the {side}', 'never stopped.'), ask=('Did you spot it', 'in the freeze?'))
LW, LH = PW // 2, PH // 2 + 1              # the field is drawn at half size and scaled up: soft edges suit it (as psy_video.py does)
STEP = 1.5                                 # how far a hit moves a half's clock
INK = (9, 5, 16)


def turns(u):
    """Hits so far by each frame, each one eased over its hop; nothing is added while the phase is -1 (resting or dark)."""
    u = np.asarray(u, np.float32); c = np.clip(u, 0, 1); s = c * c * (3 - 2 * c)
    fresh = np.r_[True, (u[1:] < u[:-1]) | (u[:-1] < 0)]
    return np.cumsum(np.where(u >= 0, np.maximum(0, s - np.where(fresh, 0, np.r_[0, s[:-1]])), 0))


def ramp(col):
    """A half's colours along the field's value (-1..1), 1024 steps: its colour in the middle, a deep neighbour below, a
    pale one above, with the fine contour bands psy_video rides on the pattern. Returns (lit, grey) uint8 tables."""
    h, s, v = colorsys.rgb_to_hsv(*[c / 255.0 for c in col]); f = np.linspace(-1, 1, 1024)
    stops = [(-1.0, (h - 0.10, 0.90, 0.20)), (-0.55, (h - 0.05, 0.92, 0.52)), (-0.1, (h, max(s, 0.8), 0.96)), (0.35, (h + 0.045, 0.42, 1.0)), (0.7, (h + 0.10, 0.85, 0.62)), (1.0, (h + 0.16, 0.9, 0.24))]
    rgb = np.array([colorsys.hsv_to_rgb(a % 1.0, b, c) for _f, (a, b, c) in stops]); xs = [x for x, _ in stops]
    lit = np.stack([np.interp(f, xs, rgb[:, k]) for k in range(3)], 1) * (0.76 + 0.24 * np.cos(f * 16))[:, None]
    lum = (lit @ [0.3, 0.59, 0.11])[:, None]; grey = lum * np.array([0.36, 0.38, 0.47]) + [0.035, 0.037, 0.05]
    return (np.clip(lit, 0, 1) * 255).astype(np.uint8), (np.clip(grey, 0, 1) * 255).astype(np.uint8)


class Skin:
    """One kaleidoscope, two clocks; see the module note."""

    def __init__(self, seed, cols, egg_side):
        self.cols = cols; self.seed = seed; r = random.Random(seed)
        self.sym = r.choice([5, 6, 6, 12]); self.sc = r.uniform(2.3, 3.1); self.warp = r.uniform(0.8, 1.4); self.t0 = r.uniform(0, 6.283)      # 5-, 6- and 12-fold are the ones the page's posts were watched on
        ys, xs = np.mgrid[0:LH, 0:LW].astype(np.float32); X = (xs + 0.5 - LW / 2) / (LH / 2); Y = (ys + 0.5 - LH / 2) / (LH / 2)
        R = np.sqrt(X * X + Y * Y) + 1e-6; ang = np.arctan2(X, -Y)                # measured from straight up, so the two halves mirror each other
        a = np.abs(((ang / (6.28318 / self.sym)) % 1) - 0.5) * 2                  # psy_video's kaleido fold
        self.k1 = (R * self.sc * 3 + a * 4 * self.warp).astype(np.float32); self.k2 = (a * 9 + R * self.sc * 1.9).astype(np.float32)
        self.vig = np.clip(1.08 - 0.16 * R * R, 0.6, 1.0).astype(np.float32)[..., None]
        self.ramps = [ramp(c) for c in cols]
        self.beads = []
        for ring, (rad, n, size) in enumerate(((138, 8, 19), (243, 12, 24), (345, 16, 28), (452, 20, 30))):
            for k in range(n):
                th = (k + 0.5) * 2 * math.pi / n; x = PW / 2 + rad * math.sin(th); y = PH / 2 - rad * math.cos(th)
                if not (52 < y < PH - 52 and 44 < x < PW - 44): continue
                self.beads.append(dict(side=0 if x < PW / 2 else 1, x=x, y=y, dx=math.sin(th), dy=-math.cos(th), r=size, lag=ring if ring < 3 else 2, ring=ring, egg=False))
        want = 1 if egg_side == 'right' else 0
        e = r.choice([b for b in self.beads if b['side'] == want and b['ring'] in (1, 2) and 170 < b['y'] < 690 and abs(b['x'] - PW / 2) > 110]); e.update(egg=True, lag=0); self.e = e
        self.light = [tuple(int(c + (255 - c) * 0.34) for c in col) for col in cols]; self.deep = [shade(col, 0.34) for col in cols]
        g = np.random.default_rng(seed + 5).integers(108, 149, (PH // 2, PW // 2, 1), dtype=np.uint8)
        self.grain = np.repeat(cv2.resize(g, (PW, PH), interpolation=cv2.INTER_NEAREST)[..., None], 3, 2)      # film grain, the same every frame
        self._u = None; self._half = {}

    def clock(self, side, i, st):
        if self._u is not st['u']: self._u = st['u']; self._T = [turns(st['u'][k]) for k in 'LR']
        T = self._T[side]; return self.t0 + STEP * float(T[min(max(i, 0), len(T) - 1)])

    def half(self, side, T, on, fl):
        """A half of the field at clock T (LH x LW/2 x 3 uint8): lit in its colours, or the same picture in grey."""
        key = (round(T, 5), on, round(fl, 3) if on else 0)
        if self._half.get(side, (None, None))[0] != key:
            sl = slice(0, LW // 2) if side == 0 else slice(LW // 2, LW)
            b = np.sin(self.k2[:, sl] + T * 0.7); f = np.sin(self.k1[:, sl] - T * 1.3 + 0.9 * b) * 0.55 + b * 0.45      # psy_video's kaleido, the second wave bending the first into cells
            idx = np.clip((f + 1) * 511.5, 0, 1023).astype(np.int32); img = self.ramps[side][0 if on else 1][idx]
            if on: img = np.clip(img * (self.vig[:, sl] * (0.84 + 0.30 * fl)), 0, 255).astype(np.uint8)   # a hit lifts the whole half
            self._half[side] = (key, img)
        return self._half[side][1]

    def pos(self, b, i, st):
        """(x, y, radius) of a bead: out along its radius and bigger on a hop; at rest whenever its half is dark."""
        if b['egg']: h = height(at(st, 'E', i))
        else: h = height(at(st, 'LR'[b['side']], i, b['lag'])) if st['on'][b['side']] else 0.0
        return b['x'] + 20 * h * b['dx'], b['y'] + 20 * h * b['dy'], b['r'] * (1 + 0.30 * h)

    def draw(self, i, st):
        small = np.empty((LH, LW, 3), np.uint8)
        for side in (0, 1):
            small[:, (slice(0, LW // 2), slice(LW // 2, LW))[side]] = self.half(side, self.clock(side, i, st), bool(st['on'][side]), float(st['flash'][side]))
        img = cv2.resize(small, (PW, PH), interpolation=cv2.INTER_CUBIC)
        img = cv2.addWeighted(img, 1.0, self.grain, 0.5, -64)
        cv2.line(img, (PW // 2, 0), (PW // 2, PH), INK, 5, cv2.LINE_AA)           # the cut
        for b in sorted(self.beads, key=lambda b: b['egg']):
            x, y, rad = self.pos(b, i, st); on = st['on'][b['side']]; c = (int(x * 8), int(y * 8))
            body = (255, 255, 255) if b['egg'] else (self.light[b['side']] if on else (84, 88, 106))
            cv2.circle(img, c, int((rad + 5) * 8), INK, -1, cv2.LINE_AA, 3); cv2.circle(img, c, int(rad * 8), body, -1, cv2.LINE_AA, 3)
            cv2.circle(img, c, int(rad * 0.58 * 8), INK if (b['egg'] or not on) else self.deep[b['side']], -1, cv2.LINE_AA, 3)
            cv2.circle(img, c, int(rad * 0.28 * 8), body if (on or b['egg']) else (60, 63, 78), -1, cv2.LINE_AA, 3)
        confetti(img, st, self.cols, self.seed)
        return img

    def egg(self, i, st):
        x, y, rad = self.pos(self.e, i, st)
        return (int(x), int(y - rad - 5))
