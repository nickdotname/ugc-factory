"""`pixels` (campaign pixel_tests): Rows of pixel people, 180 x 135 scaled six times with hard edges: arms up and four pixels off the ground on a hit."""
import math, os, random
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from sideskins import PW, PH, REPO, OFF, height, at, shade, confetti

CAMPAIGN = 'pixel_tests'
THEME = dict(font='DejaVuSansMono-Bold.ttf', wt=None, cap='DejaVuSansMono-Bold.ttf', cwt=None, bg=(8, 8, 20), ink=(255, 255, 255), dim=(130, 130, 190), rule=(48, 48, 96), case='upper', px=4,
             palettes={'arcade': ((255, 220, 60), (255, 80, 200)), 'cab': ((90, 255, 120), (90, 170, 255))})


class Skin:
    """Rows of pixel people, 180 x 135 scaled six times with hard edges: arms up and four pixels off the ground on a hit."""
    BG = (8, 8, 20)
    A = ('..###..', '..###..', '..###..', '.#####.', '#.###.#', '#.###.#', '..###..', '..#.#..', '..#.#..', '.##.##.')
    B = ('#.###.#', '#.###.#', '#.###.#', '.#####.', '..###..', '..###..', '..###..', '..#.#..', '.#...#.', '.#...#.')

    def __init__(self, seed, cols, egg_side):
        self.cols = cols; self.seed = seed; r = random.Random(seed); self.people = []
        self.spr = [np.array([[ch == '#' for ch in row] for row in p], bool) for p in (self.A, self.B)]
        for row in range(5):
            for side in (0, 1):
                for k in range(6):
                    x = (4 + 14 * k + (row % 2) * 3) if side == 0 else (95 + 14 * k + (row % 2) * 3)
                    self.people.append(dict(side=side, x=x, y=36 + 17 * row, lag=r.choice([0, 0, 1, 1, 2]), egg=False))
        want = 1 if egg_side == 'right' else 0
        e = [p for p in self.people if p['side'] == want and p['y'] == 36 + 17 * 2][4 if want else 1]; e.update(egg=True, lag=0); self.e = e
        self.stars = [(r.randrange(180), r.randrange(26), r.choice([60, 90, 140])) for _ in range(34)]

    def y_of(self, p, i, st):
        return p['y'] - int(round(5 * height(at(st, 'E' if p['egg'] else 'LR'[p['side']], i, p['lag']))))

    def draw(self, i, st):
        a = np.zeros((135, 180, 3), np.uint8); a[:] = self.BG
        for x, y, v in self.stars: a[y, x] = (v, v, int(v * 1.1))
        for side in (0, 1):
            on = st['on'][side]; c = shade(self.cols[side], 0.45 + 0.55 * st['flash'][side]) if on else (38, 40, 56)
            x0 = 30 if side == 0 else 122; g = 1 if (on and st['flash'][side] > 0.5) else 0
            a[8 - g:26 + g, x0 - g:x0 + 28 + g] = shade(c, 0.45); a[10:24, x0 + 2:x0 + 26] = (10, 10, 22)
            cv2.circle(a, (x0 + 14, 17), 5 + g, c, -1); cv2.circle(a, (x0 + 14, 17), 2, (10, 10, 22), -1)
            a[127:129, (2 if side == 0 else 92):(88 if side == 0 else 178)] = c
        a[30:126:4, 90] = (60, 62, 84)
        for p in self.people:
            on = st['on'][p['side']]; u = at(st, 'E' if p['egg'] else 'LR'[p['side']], i, p['lag']); y = self.y_of(p, i, st)
            c = (255, 255, 255) if p['egg'] else (shade(self.cols[p['side']], 0.7 + 0.3 * st['flash'][p['side']]) if on else (58, 60, 80))
            s = self.spr[1 if height(u) > 0.1 else 0]; a[y:y + 10, p['x']:p['x'] + 7][s] = c
        tc = st.get('conf', -1.0)
        if tc >= 0:
            r = random.Random(self.seed + 77)
            for k in range(70):
                x0, delay, speed, c = r.randrange(180), r.uniform(0, 1.6), r.uniform(40, 64), r.choice([self.cols[0], self.cols[1], (255, 255, 255)])
                y = int(-3 + speed * (tc - delay)); x = int(x0 + 3 * math.sin(3 * tc + k))
                if tc >= delay and 0 <= y < 135 and 0 <= x < 180: a[y, x] = c
        return cv2.resize(a, (PW, PH), interpolation=cv2.INTER_NEAREST)

    def egg(self, i, st):
        return (int((self.e['x'] + 3.5) * 6), int(self.y_of(self.e, i, st) * 6))
