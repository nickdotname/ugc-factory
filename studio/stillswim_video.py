#!/usr/bin/env python3
"""Fish that swim for ever and never leave their place (@eye.trick.lab, style `stillswim`).

    python studio/stillswim_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/stillswim_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

The illusion is perpetual motion (O. Flynn and A. G. Shapiro, "The Perpetual Diamond", i-Perception 9, 2018): a shape that only gets
lighter and darker, with a thin rim whose lightness runs a quarter turn ahead on one side and a quarter turn behind on the other, seems to
drift, without end, though not one edge moves. Which side is ahead sets the way it goes, so the song can turn the whole shoal round.

Order, on the song's bars: they swim; they swim backwards; they swell and shrink; on the drop the rims stop and a line stands at every nose,
and nothing has moved; for the last bar it all starts again behind the same lines.
Honest: the fish are drawn once (`self.M`), and nothing after that shifts them: tests/test_stillswim.py holds every outline to its pixel.
Lightness goes round once a beat, 1.2 to 2.8 times a second, under the three flashes a second a screen should not pass.
Knobs: shoal (how many and where, seven of them, so a week never shows the same one twice), palette, line."""
import math, os, random, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from onewait import W, H, FPS, HEAD, Base, K, ease, main

RIM = 7                           # px, the rim that does it
SS = 3
PALS = {'reef': ((74, 142, 158), [((150, 38, 10), (255, 214, 120)), ((112, 20, 84), (255, 190, 226)), ((20, 44, 120), (190, 232, 255)), ((104, 60, 0), (255, 244, 140))]),
        'dusk': ((140, 112, 158), [((60, 14, 110), (236, 206, 255)), ((140, 26, 40), (255, 206, 190)), ((10, 62, 110), (182, 240, 255)), ((110, 54, 0), (255, 232, 150))]),
        'lagoon': ((92, 150, 122), [((150, 44, 0), (255, 220, 150)), ((14, 60, 96), (196, 240, 255)), ((116, 14, 60), (255, 196, 214)), ((52, 70, 0), (240, 250, 150))])}
LINES = ['none of these fish\nare moving', 'nothing here\nis moving', 'not one fish here\nis moving']
# where they are: x, y, half length, which way they face
SHOAL = [(300, 590, 205, 1), (795, 640, 170, -1), (500, 880, 225, 1), (150, 1010, 112, -1), (900, 905, 125, 1), (320, 1185, 185, -1), (775, 1165, 215, 1), (560, 1375, 160, -1), (180, 1375, 110, 1), (905, 1400, 118, -1)]

def rows(*rs): return [q for r in rs for q in r]
SHOALS = {'ten': SHOAL,
          'pair': [(500, 720, 330, 1), (580, 1200, 330, -1)],
          'one': [(540, 950, 440, 1)],
          'lanes': rows(*[[(x, 580 + 205 * k, 128, 1 if k % 2 else -1) for x in (205, 540, 875)] for k in range(5)]),
          'ring': [(540 + 330 * math.cos(a), 950 + 350 * math.sin(a), 135, 1 if math.sin(a) < -.1 or (abs(math.sin(a)) <= .1 and math.cos(a) < 0) else -1) for a in [k * math.pi / 4 for k in range(8)]] + [(540, 950, 150, 1)],
          'chase': [(640, 690, 290, 1), (250, 1000, 160, 1), (700, 1025, 150, 1), (250, 1270, 130, 1), (620, 1285, 120, 1), (920, 1265, 105, 1)],
          'meet': [(270, 620, 180, 1), (810, 620, 180, -1), (270, 860, 180, 1), (810, 860, 180, -1), (270, 1100, 180, 1), (810, 1100, 180, -1), (270, 1340, 180, 1), (810, 1340, 180, -1)]}


def fish(L, face):
    """One fish, half length L, as (body, holes): polygons round 0,0, nose at +L."""
    t = np.linspace(0, math.pi, 60); x = np.cos(t); top = np.sin(t) ** 1.05 * (.42 + .05 * x); low = np.sin(t) ** 1.05 * (.36 + .03 * x); bx = .16 + .84 * x
    body = np.r_[np.c_[bx, -top], np.c_[bx[::-1], low[::-1]]]
    tail = np.array([(-.56, -.03), (-.80, -.24), (-1.0, -.40), (-.93, -.17), (-.90, 0), (-.93, .17), (-1.0, .38), (-.80, .22), (-.56, .03)])
    fin = np.array([(-.34, -.30), (-.22, -.56), (.02, -.66), (.18, -.60), (.10, -.52), (.34, -.40), (.10, -.30)]); under = np.array([(-.10, .28), (-.24, .52), (-.02, .50), (.16, .32)])
    s = []
    for c, w in ((.28, .070), (-.10, .062)):             # two bands across it, water showing through
        y = np.linspace(-.27, .22, 14); b = .05 * np.cos(y * 5); s.append(np.r_[np.c_[c + b + w, y], np.c_[c + b - w, y][::-1]])
    m = np.array([face * L, L]); return [p * m for p in (body, tail, fin, under)], [p * m for p in s], np.array([.66 * face * L, -.09 * L]), .075 * L


class Video(Base):
    STYLE, SECS, AFTER = 'stillswim', (12, 17), 4.2

    def plan(self, r):
        self.pal = K.pick('palette', sorted(PALS), r); self.line = K.pick('line', LINES, r); shoal = K.pick('shoal', sorted(SHOALS), r); self.shoal = SHOALS[shoal]
        if shoal == 'one': self.line = 'this fish is\nnot moving'; K.drop('line')
        bg, cols = PALS[self.pal]; g = random.Random(self.seed)
        y, x = np.mgrid[0:H, 0:W].astype(np.float32); u = y / H; rays = .5 + .5 * np.sin((x + .55 * y) / 95 + 1.2 * np.sin((x + .5 * y) / 230))
        self.bg = np.float32(bg) * (1.10 - .22 * u + .05 * rays * (1 - u))[..., None]
        self.M = np.zeros((H, W), np.float32); self.eye = np.zeros((H, W, 2), np.float32); lo, hi = np.zeros((H, W, 3), np.float32), np.zeros((H, W, 3), np.float32); self.face = np.zeros((H, W), np.float32)
        self.rad = np.zeros((H, W, 2), np.float32); self.lag = np.zeros((H, W), np.float32); self.nose = []
        for k, (cx, cy, L, f) in enumerate(self.shoal):
            body, bands, e, er = fish(L, f); x0, y0, x1, y1 = [int(v) for v in (cx - L - 30, cy - L * .8, cx + L + 30, cy + L * .8)]; x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
            m = np.zeros(((y1 - y0) * SS, (x1 - x0) * SS), np.uint8); P = lambda p: np.round((p + [cx - x0, cy - y0]) * SS).astype(np.int32)
            for p in body: cv2.fillPoly(m, [P(p)], 255)
            m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
            q = max(5, int(L * SS * .045)) | 1; m = ((cv2.GaussianBlur(m, (0, 0), q) > 127) * 255).astype(np.uint8)      # soft corners
            for p in bands: cv2.fillPoly(m, [P(p)], 0)
            m = cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; at = slice(y0, y1), slice(x0, x1); near = cv2.dilate((m > 0).astype(np.uint8), np.ones((31, 31), np.uint8)) > 0
            self.M[at] = np.maximum(self.M[at], m); d, h = cols[(k + g.randrange(4)) % 4 if k == 0 else (k + self.seed) % 4]; lo[at][near] = d; hi[at][near] = h; self.face[at][near] = f
            yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); q = np.stack([xx - cx, (yy - cy) * 1.4], -1); q /= np.linalg.norm(q, axis=-1, keepdims=True) + 1e-3; self.rad[at][near] = q[near]
            c = (cx + e[0], cy + e[1])
            for j, z in ((0, er), (1, er * .55)): self.eye[at][..., j] = np.maximum(self.eye[at][..., j], np.clip(z - np.hypot(xx - c[0] - (.0 if j == 0 else f * er * .2), yy - c[1]) + .5, 0, 1))
            self.nose.append((cx + f * L, cy, L, f))
        s = cv2.GaussianBlur(self.M, (0, 0), 4); gx = cv2.Sobel(s, cv2.CV_32F, 1, 0); gy = cv2.Sobel(s, cv2.CV_32F, 0, 1); nn = np.sqrt(gx * gx + gy * gy) + 1e-4; self.nx, self.ny = -gx / nn, -gy / nn      # out of the fish
        # the rim: a band RIM px wide just inside the outline
        self.dist = cv2.distanceTransform((self.M > .5).astype(np.uint8), cv2.DIST_L2, 5); self.rim = np.clip(RIM - self.dist + .5, 0, 1) * (self.M > 0)
        self.mid, self.amp = (lo + hi) / 2, (hi - lo) / 2
        b = [f for f in self.bars if f < self.land]; k = len(b); self.cut = [b[max(1, k // 2 - 1)], b[max(2, k // 2 + (k > 4))] if k > 3 else self.land]; nx = [f for f in self.bars if f > self.land + 50]; self.again = nx[0] if nx else self.n - 40
        spb = float(np.median(np.diff(self.B))) / FPS; self.per = spb * 2 if 1 / spb > 2.8 else spb / 2 if 1 / spb < 1.2 else spb
        self.facts = dict(hz=round(1 / self.per, 2), rim=RIM)

    def drive(self, i):
        """What the rims do at frame i: (way along the fish's nose, out from its middle, clock running 0..1)."""
        if i < self.cut[0]: return 1, 0, 1
        if i < self.cut[1]: return -1, 0, 1
        if i < self.land: return 0, (1 if int((i - self.cut[1]) / (2 * self.per * FPS)) % 2 == 0 else -1), 1
        return (0, 0, 0) if i < self.again else (1, 0, 1)

    def light(self, i):
        """Lightness -1..1 of every pixel of fish: the body on the clock, the rim a quarter turn ahead or behind by the way it faces."""
        way, out, on = self.drive(i); ph = 2 * math.pi * i / FPS / self.per if on else math.pi / 2
        lead = way * self.face * self.nx + out * (self.rad[..., 0] * self.nx + self.rad[..., 1] * self.ny)
        return np.sin(ph), np.sin(ph + math.pi / 2 * -np.clip(lead * 1.6, -1, 1)) if on else np.full((H, W), np.sin(ph), np.float32)

    def picture(self, i):
        body, rim = self.light(i); v = body * (1 - self.rim) + rim * self.rim; c = self.mid + self.amp * .95 * v[..., None]; m = self.M[..., None]; o = self.bg * (1 - m) + c * m
        o = o * (1 - self.eye[..., :1]) + 250 * self.eye[..., :1]; o = o * (1 - self.eye[..., 1:]) + 18 * self.eye[..., 1:]; o = np.clip(o, 0, 255).astype(np.uint8)
        if i >= self.land:                                 # a line at every nose and tail
            a = ease((i - self.land) / 6)
            for x, y, L, f in self.nose:
                for q in (x + f * 3, x - f * (2 * L + 3)): cv2.line(o, (int(q), int(y - .62 * L * a)), (int(q), int(y + .62 * L * a)), (255, 255, 255), 4, cv2.LINE_AA)
        T = self.line if i < self.cut[0] else 'still not moving' if i < self.cut[1] else 'or growing' if i < self.land else 'see? check the lines' if i < self.again else 'now watch it again'
        return self.type(o, [(T, HEAD, 78, (255, 255, 255), W / 2, 330, 5)], credit=(255, 255, 255), cy=1530)


if __name__ == '__main__': main(Video)
