"""`terminal` (campaign ascii_art): A crowd typed out: three lines a person, arms up when it jumps (one line up). The side's box at the top prints
its level. Everything is one font; the glow and the scanlines are the tube."""
import math, os, random
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from sideskins import PW, PH, REPO, OFF, height, at, shade, confetti

CAMPAIGN = 'ascii_art'
THEME = dict(font='DejaVuSansMono-Bold.ttf', wt=None, cap='DejaVuSansMono-Bold.ttf', cwt=None, bg=(3, 7, 5), ink=(214, 255, 224), dim=(70, 130, 92), rule=(26, 52, 36), case='lower', px=1,
             palettes={'phosphor': ((255, 190, 60), (80, 255, 150)), 'tube': ((120, 255, 140), (255, 110, 220))})


class Skin:
    """A crowd typed out: three lines a person, arms up when it jumps (one line up). The side's box at the top prints
    its level. Everything is one font; the glow and the scanlines are the tube."""
    BG = (3, 7, 5)
    STAND = (' o ', '/|\\', '/ \\'); UP = ('\\o/', ' | ', '/ \\')

    def __init__(self, seed, cols, egg_side):
        self.cols = cols; self.seed = seed; self.font = ImageFont.truetype(os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf'), 26)
        self.cw = self.font.getlength('M'); self.lh = 30; self.ncol = int(PW // self.cw)
        r = random.Random(seed); self.people = []; mid = self.ncol // 2
        for row in range(4):
            for side in (0, 1):
                for k in range(8):
                    col = (2 + 4 * k + (row % 2) * 1) if side == 0 else (mid + 3 + 4 * k + (row % 2) * 1)
                    self.people.append(dict(side=side, col=col, line=11 + 4 * row, lag=r.choice([0, 0, 1, 1, 2]), egg=False))
        want = 1 if egg_side == 'right' else 0
        e = [p for p in self.people if p['side'] == want and p['line'] == 15][5 if want else 2]; e['egg'] = True; e['lag'] = 0; self.e = e
        self.scan = np.ones((PH, 1, 1), np.float32); self.scan[2::3] = 0.8

    def draw(self, i, st):
        im = Image.new('RGB', (PW, PH), self.BG); d = ImageDraw.Draw(im); f = self.font; cw, lh = self.cw, self.lh
        put = lambda col, line, s, c: d.text((col * cw, 6 + line * lh), s, font=f, fill=c)
        put(1, 0, '$ ./pick_a_side --left %s --right %s' % tuple(st['names']), (60, 110, 80))
        mid = self.ncol // 2
        for side in (0, 1):
            on = st['on'][side]; c = shade(self.cols[side], 0.5 + 0.5 * st['flash'][side]) if on else OFF
            x = 4 if side == 0 else mid + 5; name = st['names'][side].upper(); n = int(round(18 * st['level'][side])) if on else 0
            put(x, 2, '+' + '-' * 24 + '+', c); put(x, 6, '+' + '-' * 24 + '+', c)
            put(x, 3, '|' + ((')))  ' + name) if side == 0 else (name + '  (((')).center(24) + '|', c)
            put(x, 4, '|' + ('[' + '#' * n + '.' * (18 - n) + ']').center(24) + '|', c)
            put(x, 5, '|' + ('LIVE' if on else 'MUTE').center(24) + '|', c)
        for line in range(8, 27): put(mid, line, ':', (40, 70, 52))
        for p in self.people:
            u = at(st, 'E' if p['egg'] else 'LR'[p['side']], i, p['lag']); h = height(u); on = st['on'][p['side']]
            c = (255, 255, 255) if p['egg'] else (shade(self.cols[p['side']], 0.62 + 0.38 * st['flash'][p['side']]) if on else OFF)
            rows = self.UP if h > 0.12 else self.STAND; up = 1 if h > 0.5 else 0
            for k, s in enumerate(rows): put(p['col'], p['line'] - up + k, s, c)
        a = np.asarray(im).astype(np.float32)
        h = PW // 2; glow = np.zeros_like(a)                                    # each half glows on its own: a lit half's light never reaches the dark one
        for x0, x1 in ((0, h), (h, PW)):
            g = cv2.GaussianBlur(cv2.resize(a[:, x0:x1], ((x1 - x0) // 4, PH // 4), interpolation=cv2.INTER_AREA), (0, 0), 5)
            glow[:, x0:x1] = cv2.resize(g, (x1 - x0, PH))
        a = (a + 0.7 * glow) * self.scan
        out = np.clip(a, 0, 255).astype(np.uint8); confetti(out, st, self.cols, self.seed, size=5)
        return out

    def egg(self, i, st):
        return (int((self.e['col'] + 1.5) * self.cw), int(6 + (self.e['line'] - 1) * self.lh))
