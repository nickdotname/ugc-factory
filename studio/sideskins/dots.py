"""`dots` (campaign illusions): two crowds of the page's own dot shapes, each on its ring of dots, drawn flat (every dot one size, no
perspective, so which way they turn is up to your eyes). A crowd turns a step on each of its part's hits and its dots
swell; the other crowd stands still in grey. One shape in bone white turns a step on every beat, in the freeze too."""
import math, os, random
import numpy as np
import cv2
from sideskins import PW, PH, REPO, OFF, height, at, shade, confetti
import illusion_video as IV                # the account's renderer: its shapes (points on a surface) are the crowd here

CAMPAIGN = 'illusions'
# the page as rotation.illusions draws it: black, a tall condensed title ("REVERSE THE SPIN"), lower-case lines in
# Montserrat, and the renderer's own palettes (ember, ice, acid, candy), one a side; bone is the one who never stops
THEME = dict(font='Anton-Regular.ttf', wt=None, cap='Montserrat-ExtraBold.ttf', cwt=None, bg=(0, 0, 0), ink=(255, 255, 255), dim=(150, 150, 158), rule=(48, 48, 54), case='lower', px=1,
             palettes={'ember': ((255, 150, 70), (130, 215, 255)), 'acid': ((190, 255, 90), (255, 110, 200)), 'candy': ((255, 110, 200), (120, 220, 255))})
SAYS = dict(open=('Pick a side.', 'Turn only when yours is lit.'), left1=('Left side, turn.', 'You get the {L}.'), left2=('Right side, hold still.', 'Not one step.'),
            right1=('Left, stop turning.', 'Right, the {R} is yours.'), right2=('Easy so far?', 'Now it speeds up.'), swap2='Two beats, then swap.', swap1='Now every beat.',
            count='Everybody hold still.', all='Both sides. Turn.', egg=('One shape on the {side}', 'never stopped turning.'), ask=('Did you catch it', 'in the freeze?'))
SECOND = {(255, 150, 70): (255, 80, 120), (130, 215, 255): (200, 170, 255), (190, 255, 90): (90, 255, 200), (255, 110, 200): (255, 225, 90), (120, 220, 255): (200, 170, 255)}   # each colour's partner in illusion_video.PALETTES
BONE = (250, 247, 236)
CAST = ['dancer', 'dancer', 'dancer', 'note', 'note', 'key', 'umbrella', 'guitar']     # the shapes that stand up and still read at this size (rocket, hourglass, chair: a blur of dots)
EL = 0.2                                   # the camera's height, radians (the renderer's own): no perspective, so no depth sign
STEP = math.pi / 3                         # a hit turns a shape this far


def turns(u, lag=0):
    """Steps turned by each frame, from a hop-phase array: each hop is one eased step; nothing is added while the phase
    is -1 (on the ground or dark), so a shape that has stopped stays exactly where it is. `lag` frames late."""
    u = np.asarray(u, np.float32); c = np.clip(u, 0, 1); s = c * c * (3 - 2 * c)
    fresh = np.r_[True, (u[1:] < u[:-1]) | (u[:-1] < 0)]; inc = np.where(u >= 0, np.maximum(0, s - np.where(fresh, 0, np.r_[0, s[:-1]])), 0)
    if lag: inc = np.r_[np.zeros(lag), inc[:-lag]] * (u >= 0)
    return np.cumsum(inc)


class Skin:
    """Two crowds of one dot shape on rings of dots; see the module note."""
    N, RING, S, R = 190, (14, 18), 92.0, 2.7

    def __init__(self, seed, cols, egg_side):
        self.cols = cols; self.seed = seed; r = random.Random(seed); self.cast = r.choice(CAST)
        self.tones = [(tuple(c), SECOND.get(tuple(c), shade(c, 0.7))) for c in cols]
        ring = np.vstack([np.c_[q * np.cos(a), np.full(k, -0.96), q * np.sin(a)] for q, k in zip((0.50, 0.68), self.RING) for a in [np.arange(k) * 2 * np.pi / k]])
        self.m = []; P = []
        for side in (0, 1):
            for row in range(3):
                for col in range(3):
                    k = len(self.m); p = IV.shape(self.cast, self.N, seed * 100 + k)[:self.N]
                    p = p - [float(np.median(p[p[:, 1] < p[:, 1].min() + 0.12, 0])) if self.cast == 'dancer' else 0.0, 0, 0]      # the dancer turns on her standing foot
                    if r.random() < 0.5: p = p * [-1, 1, 1]
                    self.m.append(dict(side=side, x=95 + 175 * col + (540 if side else 0), y=168 + 250 * row, a0=r.uniform(0, 2 * math.pi), way=r.choice([1, -1]), lag=r.choice([0, 0, 1, 1, 2]), egg=False))
                    P.append(np.r_[p, ring])
        want = 1 if egg_side == 'right' else 0
        e = r.choice([m for m in self.m if m['side'] == want and m['y'] > 200]); e.update(egg=True, lag=0); self.e = e
        self.P = np.array(P, np.float32); self.per = self.P.shape[1]; self.nb = self.per - len(ring)          # (members, points, 3); the last points are the ring
        self.top = float(self.P[:, :self.nb, 1].max()) * math.cos(EL) * self.S
        self._u = None; self._dark = {}
        self.bg = np.zeros((PH, PW, 3), np.uint8)
        for y in range(40, PH - 30, 22): cv2.circle(self.bg, (PW // 2, y), 2, (44, 44, 50), -1, cv2.LINE_AA)   # the line between the halves, in dots

    def angles(self, i, st):
        """Every member's angle at frame i."""
        if self._u is not st['u']:
            self._u = st['u']; self._T = {(k, lag): turns(st['u'][k], lag) for k in 'LR' for lag in (0, 1, 2)}; self._T[('E', 0)] = turns(st['u']['E'])
        out = np.empty(len(self.m), np.float32)
        for j, m in enumerate(self.m):
            T = self._T[('E' if m['egg'] else 'LR'[m['side']], m['lag'])]; out[j] = m['a0'] + m['way'] * STEP * float(T[min(max(i, 0), len(T) - 1)])
        return out

    def points(self, j, a):
        """Member j's dots on the panel at angle a, in 1/16 px (cv2 shift 4)."""
        p = self.P[j]; ca, sa = math.cos(a), math.sin(a); X = p[:, 0] * ca + p[:, 2] * sa; Z = p[:, 2] * ca - p[:, 0] * sa; m = self.m[j]
        return np.c_[(m['x'] + self.S * X) * 16, (m['y'] - self.S * (p[:, 1] * math.cos(EL) + Z * math.sin(EL))) * 16].astype(np.int32)

    def put(self, img, j, a, body, ring, rad, lit=None):
        q = self.points(j, a); r16 = int(rad * 16); nb = self.nb
        for k in range(nb): cv2.circle(img, (int(q[k, 0]), int(q[k, 1])), r16, body[k & 1], -1, cv2.LINE_AA, 4)
        for k in range(nb, len(q)): cv2.circle(img, (int(q[k, 0]), int(q[k, 1])), int(self.R * 16), ring, -1, cv2.LINE_AA, 4)
        if lit is not None:                                                     # the glow, at quarter size
            x = np.clip(q[:nb, 0] >> 6, 0, PW // 4 - 1); y = np.clip(q[:nb, 1] >> 6, 0, PH // 4 - 1); lit[y, x] = body[0]

    def draw(self, i, st):
        img = self.bg.copy(); ang = self.angles(i, st); lit = np.zeros((PH // 4, PW // 4, 3), np.uint8)
        for side in (0, 1):
            mem = [j for j, m in enumerate(self.m) if m['side'] == side and not m['egg']]; x0 = side * (PW // 2)
            if not st['on'][side]:                                              # a dark half is drawn once for where it stopped, and kept
                key = (side, ang[mem].tobytes())
                if self._dark.get(side, (None, None))[0] != key:
                    half = self.bg.copy()
                    for j in mem: self.put(half, j, ang[j], (shade(OFF, 1.25), OFF), shade(OFF, 0.7), self.R)
                    self._dark[side] = (key, half[:, x0:x0 + PW // 2].copy())
                img[:, x0:x0 + PW // 2] = self._dark[side][1]
            else:
                fl = st['flash'][side]; a, b = self.tones[side]; k = 0.66 + 0.34 * fl
                for j in mem: self.put(img, j, ang[j], (shade(a, k), shade(b, k)), shade(a, 0.42 + 0.2 * fl), self.R * (1 + 0.4 * fl), lit)
        j = self.m.index(self.e); h = height(at(st, 'E', i))
        self.put(img, j, ang[j], (BONE, shade(BONE, 0.86)), shade(BONE, 0.5), self.R * (1 + 0.35 * h), lit)
        glow = cv2.resize(cv2.GaussianBlur(lit, (0, 0), 2.6), (PW, PH), interpolation=cv2.INTER_LINEAR)
        img = cv2.addWeighted(img, 1.0, glow, 0.9, 0)
        confetti(img, st, self.cols, self.seed, n=80, size=5)
        return img

    def egg(self, i, st):
        return (int(self.e['x']), int(self.e['y'] - self.top))
