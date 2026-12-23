#!/usr/bin/env python3
"""Every video a trip in another physical medium (@psychedelic.station, style `medium`): no figures in a room, no tunnel, no black and purple.

    python studio/medium_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    CQ_KNOBS='{"medium":"oil"}' python studio/medium_video.py SONG_DIR SEED SHEET.png --frames 0,120,260     (CQ_DRAFT=.5: half size, quick)

Knob `medium` (the subject; studio/media/<medium>.py says what is real in it and what is chosen):
  oil      a 1967 liquid light show, orange, moss and cream; the oils pull together into an eye
  fruit    into an orange's pore, where it is winter; into that apple, where it is spring; and all the way back out
  ink      ink in milk that gathers into a city, and lets go
  kitchen  a pale 1970s kitchen whose wallpaper breathes, until the flowers get down and walk
  dunes    a desert at noon that is a blanket, and somebody under it turns over
  walk     a walk where everything turns into the thing beside it, until it all comes along
One line on frame 0, one after the turn, and the turn is the bar line where the song lifts most (studio/spheres/drop.py)."""
import importlib, os, random, sys
import numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'spheres'))
from drop import *
from onewait import W, H, HEAD, main, fit
from PIL import Image, ImageDraw

MEDIA = {'oil': 'Oil', 'fruit': 'Fruit', 'ink': 'Ink', 'kitchen': 'Kitchen', 'dunes': 'Dunes', 'walk': 'Walk'}


class Video(Drop):
    STYLE, AFTER = 'medium', 5.6

    def lead(self, spb): return max(8, 4 * round(8.6 / spb / 4))

    def knob(self, name, options, weights=None): return K.pick(name, options, self.rng, weights)

    def plan(self, r):
        self.rng = r; self.medium = K.pick('medium', sorted(MEDIA), r); self.make(); self.facts = dict(medium=self.medium); self.plates = {}

    def make(self):
        st = self.rng.getstate(); self.world = getattr(importlib.import_module('media.' + self.medium), MEDIA[self.medium])(self); self.rng.setstate(st)

    def rewind(self):
        if self.world.done >= 0: self.make()

    def plate(self, text, size, y, ink, halo):
        if (text, size) not in self.plates:
            m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m); f = fit(text, HEAD, size, 900) if size > 40 else fit(text, 'DejaVuSansMono-Bold.ttf', size, 780)
            d.multiline_text((W / 2, y), text, font=f, fill=255, anchor='mm', align='center', spacing=14); a = np.asarray(m, np.float32) / 255
            g = cv2.GaussianBlur(cv2.dilate(a, np.ones((9, 9))), (0, 0), 16 if size > 40 else 7); c = lambda h: np.array([int(h[k:k + 2], 16) for k in (1, 3, 5)], np.float32); self.plates[text, size] = (a[..., None], np.clip(g * 1.1, 0, 1)[..., None], c(ink), c(halo))
        return self.plates[text, size]

    def picture(self, i):
        o = np.asarray(self.world.picture(i), np.float32); a, b = self.world.SAY; ink, halo = self.world.INK; L = self.land; it = [(self.credit, 26, 1486, 1.0)]
        if i < L - 12: it.append((a, 100, 345, 1 - ease((i - L + 20) / 8)))
        elif i >= L + 14: it.append((b, 100, 345, ease((i - L - 14) / 5) * (1 - ease((i - self.n + 14) / 6))))
        for t, s, y, k in it:
            if not t or k <= 0: continue
            m, g, c, h = self.plate(t, s, y, ink, halo); y0, y1 = (120, 620) if s > 40 else (1430, 1540); q = o[y0:y1]; q += (h - q) * g[y0:y1] * (.42 * k); q += (c - q) * m[y0:y1] * k
        return np.clip(o + .5, 0, 255).astype(np.uint8)


if __name__ == '__main__': main(Video)
