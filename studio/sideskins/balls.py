"""`balls` (campaign physics_sims): Two boxes of balls at rest. A box's floor kicks on its part's hits and its balls leave it; the other box lies still."""
import math, os, random
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from sideskins import PW, PH, REPO, OFF, height, at, shade, confetti

CAMPAIGN = 'physics_sims'
THEME = dict(font='Poppins-Bold.ttf', wt=None, cap='Poppins-Bold.ttf', cwt=None, bg=(12, 12, 18), ink=(246, 246, 250), dim=(150, 152, 170), rule=(48, 50, 66), case=None, px=1,
             palettes={'candy': ((255, 96, 150), (90, 230, 150)), 'siren': ((255, 84, 70), (80, 140, 255)), 'royal': ((255, 206, 70), (150, 110, 255))})


class Skin:
    """Two boxes of balls at rest. A box's floor kicks on its part's hits and its balls leave it; the other box lies still."""
    BG = (12, 12, 18)

    def __init__(self, seed, cols, egg_side):
        self.cols = cols; self.seed = seed; r = random.Random(seed); self.floor = 742; self.balls = []
        for side in (0, 1):
            x0, x1 = (52, 508) if side == 0 else (572, 1028); xs = []
            for k in range(26):
                rad = r.choice([24, 28, 32, 36, 42])
                for _try in range(40):
                    x = r.uniform(x0 + rad, x1 - rad)
                    if all(abs(x - xo) > 0.62 * (rad + ro) for xo, ro in xs): break
                xs.append((x, rad)); self.balls.append(dict(side=side, x=x, r=rad, gain=r.uniform(0.45, 1.0) * (44.0 / (rad + 14)), lag=r.choice([0, 0, 1, 1, 2]), tint=r.uniform(0.78, 1.12), egg=False))
        want = 1 if egg_side == 'right' else 0
        e = sorted([b for b in self.balls if b['side'] == want], key=lambda b: abs(b['x'] - (800 if want else 280)))[0]
        e.update(egg=True, r=36, gain=0.95, lag=0); self.e = e
        self.balls.sort(key=lambda b: (b['egg'], -b['r']))
        g = np.linspace(0, 1, PH, dtype=np.float32)[:, None, None]; self.bg = (np.array(self.BG, np.float32) * (0.7 + 0.6 * g) * np.ones((PH, PW, 3), np.float32)).astype(np.uint8)

    def y_of(self, b, i, st):
        return self.floor - b['r'] - 300 * b['gain'] * height(at(st, 'E' if b['egg'] else 'LR'[b['side']], i, b['lag']))

    def draw(self, i, st):
        img = self.bg.copy()
        for side in (0, 1):
            x0, x1 = (40, 520) if side == 0 else (560, 1040); on = st['on'][side]; fl = st['flash'][side]
            c = shade(self.cols[side], 0.35 + 0.65 * fl) if on else (40, 44, 58)
            cv2.rectangle(img, (x0, 56), (x1, self.floor + 8), (34, 38, 52), 2, cv2.LINE_AA)
            cv2.rectangle(img, (x0, self.floor), (x1, self.floor + 8), c, -1, cv2.LINE_AA)
            if on:
                band = img[self.floor - 90:self.floor].astype(np.float32); k = np.linspace(0, 0.22 * fl, 90, dtype=np.float32)[:, None, None]
                band[:, x0:x1] = band[:, x0:x1] * (1 - k) + np.array(self.cols[side], np.float32) * k; img[self.floor - 90:self.floor] = band.astype(np.uint8)
        for b in self.balls:
            y = self.y_of(b, i, st); on = st['on'][b['side']]; x = int(b['x']); r = b['r']
            if b['egg']:
                halo = img.copy(); cv2.circle(halo, (x, int(y)), r + 16, (255, 255, 255), -1, cv2.LINE_AA); img = cv2.addWeighted(halo, 0.22, img, 0.78, 0); c = (250, 250, 250)
            else: c = shade(self.cols[b['side']], b['tint'] * (0.62 + 0.38 * st['flash'][b['side']])) if on else shade(OFF, b['tint'])
            lift = (self.floor - r - y) / 300.0; sw = int(r * (1 - 0.5 * min(1, lift)))
            cv2.ellipse(img, (x, self.floor + 3), (max(2, sw), 5), 0, 0, 360, (4, 4, 8), -1, cv2.LINE_AA)
            cv2.circle(img, (x, int(y)), r, shade(c, 0.62), -1, cv2.LINE_AA); cv2.circle(img, (x - r // 9, int(y) - r // 9), int(r * 0.84), c, -1, cv2.LINE_AA)
            cv2.circle(img, (x - r // 3, int(y) - r // 3), max(2, r // 4), tuple(int(v + (255 - v) * 0.55) for v in c), -1, cv2.LINE_AA)
        confetti(img, st, self.cols, self.seed)
        return img

    def egg(self, i, st):
        return (int(self.e['x']), int(self.y_of(self.e, i, st) - self.e['r']))
