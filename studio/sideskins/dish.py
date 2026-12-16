"""`dish` (campaign petri_dish): One dish, two colonies. A colony's cells swell and brighten on its part's hits; the other colony holds still."""
import math, os, random
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from sideskins import PW, PH, REPO, OFF, height, at, shade, confetti

CAMPAIGN = 'petri_dish'
THEME = dict(font='Fraunces.ttf', wt=800, cap='Figtree.ttf', cwt=600, bg=(5, 9, 10), ink=(232, 244, 238), dim=(120, 150, 146), rule=(34, 54, 56), case=None, px=1,
             palettes={'agar': ((150, 235, 110), (255, 130, 170)), 'lab': ((90, 220, 230), (255, 190, 90))})


class Skin:
    """One dish, two colonies. A colony's cells swell and brighten on its part's hits; the other colony holds still."""
    BG = (5, 9, 10)

    def __init__(self, seed, cols, egg_side):
        self.cols = cols; self.seed = seed; r = random.Random(seed); self.c = (540, 405); self.R = 380; self.cells = []
        for side in (0, 1):
            got = []
            for _try in range(4000):
                if len(got) >= 40: break
                rad = r.choice([16, 20, 24, 28, 34]); a = r.uniform(0, 2 * math.pi); q = (self.R - rad - 14) * math.sqrt(r.random())
                x, y = self.c[0] + q * math.cos(a), self.c[1] + q * math.sin(a)
                if (x < self.c[0] - rad - 12) != (side == 0) or abs(x - self.c[0]) < rad + 12: continue
                if any((x - xo) ** 2 + (y - yo) ** 2 < (rad + ro + 8) ** 2 for xo, yo, ro in got): continue
                got.append((x, y, rad)); self.cells.append(dict(side=side, x=x, y=y, r=rad, gain=r.uniform(0.6, 1.0), lag=r.choice([0, 1, 1, 2, 3]), ph=r.random() * 6.3, egg=False))
        want = 1 if egg_side == 'right' else 0
        e = sorted([c for c in self.cells if c['side'] == want], key=lambda c: (c['x'] - (760 if want else 320)) ** 2 + (c['y'] - 300) ** 2)[0]; e.update(egg=True, r=28, gain=1.0, lag=0); self.e = e

    def draw(self, i, st):
        img = np.zeros((PH, PW, 3), np.uint8); img[:] = self.BG
        cv2.circle(img, self.c, self.R + 10, (16, 26, 28), -1, cv2.LINE_AA); cv2.circle(img, self.c, self.R, (9, 15, 17), -1, cv2.LINE_AA)
        for side in (0, 1):
            if st['on'][side]:
                wash = img.copy(); cv2.ellipse(wash, self.c, (self.R, self.R), 0, 90 if side == 0 else -90, 270 if side == 0 else 90, shade(self.cols[side], 0.5), -1, cv2.LINE_AA)
                img = cv2.addWeighted(wash, 0.10 + 0.16 * st['flash'][side], img, 0.90 - 0.16 * st['flash'][side], 0)
        cv2.circle(img, self.c, self.R + 10, (70, 96, 100), 2, cv2.LINE_AA); cv2.circle(img, self.c, self.R, (40, 60, 64), 1, cv2.LINE_AA)
        for y in range(self.c[1] - self.R + 8, self.c[1] + self.R - 8, 22): cv2.line(img, (self.c[0], y), (self.c[0], y + 10), (60, 84, 88), 2, cv2.LINE_AA)
        lit = np.zeros((PH // 4, PW // 4, 3), np.uint8)
        for c in self.cells:
            h = height(at(st, 'E' if c['egg'] else 'LR'[c['side']], i, c['lag'])); on = st['on'][c['side']] or c['egg']
            col = (250, 250, 250) if c['egg'] else (shade(self.cols[c['side']], 0.7 + 0.3 * st['flash'][c['side']]) if on else (52, 60, 66))
            wob = (2.5 * math.sin(st['t'] * 2.1 + c['ph']), 2.5 * math.cos(st['t'] * 1.7 + c['ph'])) if on else (0, 0)
            x, y = int(c['x'] + wob[0]), int(c['y'] + wob[1]); r = int(c['r'] * (1 + 0.38 * c['gain'] * h))
            cv2.circle(img, (x, y), r, shade(col, 0.24 + 0.2 * h), -1, cv2.LINE_AA); cv2.circle(img, (x, y), r, col, 3, cv2.LINE_AA)
            cv2.circle(img, (x + r // 4, y - r // 5), max(3, r // 3), shade(col, 0.6 + 0.4 * h), -1, cv2.LINE_AA)
            if on: cv2.circle(lit, (x // 4, y // 4), max(2, r // 4 + 1), shade(col, 0.3 + 0.7 * h), -1)
        img = cv2.add(img, cv2.resize(cv2.GaussianBlur(lit, (0, 0), 5), (PW, PH)))
        confetti(img, st, self.cols, self.seed)
        return img

    def egg(self, i, st):
        return (int(self.e['x']), int(self.e['y'] - self.e['r'] * 1.4))
