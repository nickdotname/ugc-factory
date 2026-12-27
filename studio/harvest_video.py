#!/usr/bin/env python3
"""Four combine harvesters, four ideas, the same ripe field: which one finishes first? (@algorithm.races, style `harvest`).

    python studio/harvest_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,200,-10        (CQ_WINDOW="t0,t1")

The race, the count and the ending are vacuum_video.py's (really run, cell by cell; what was missed lights up at the end). Here the floor is a
standing crop with the wind going through it, and what a combine leaves is stubble, light or dark by the way it drove, with a line of straw
down the middle of every fresh cut. The wind, the straw and the dust are drawn, not simulated. No real place, make or sign.
Knobs: room (the field and its crop, the subject), winner, lineup, palette."""
from vacuum_video import *
from vacuum_video import Video as Vacuum

# the crop: soil between the stalks, stalks (dark to light), heads, stubble, straw
CROP = {'wheat': ((158, 104, 28), [(218, 148, 34), (240, 174, 48), (250, 196, 74)], [(255, 212, 92), (255, 228, 128)], (190, 164, 122), (244, 226, 176)),
        'barley': ((120, 98, 46), [(170, 146, 74), (204, 182, 104), (222, 204, 132)], [(242, 230, 170), (252, 244, 200)], (186, 160, 108), (244, 232, 178)),
        'corn': ((26, 50, 22), [(36, 88, 34), (56, 122, 44), (92, 158, 58)], [(232, 196, 84), (206, 160, 70)], (164, 132, 88), (222, 204, 140)),
        'lavender': ((74, 58, 104), [(112, 84, 176), (138, 104, 206), (162, 126, 226)], [(172, 136, 226), (198, 166, 240)], (170, 158, 116), (206, 190, 222)),
        'canola': ((128, 136, 30), [(168, 176, 36), (222, 206, 34), (246, 222, 44)], [(255, 232, 52), (255, 242, 110)], (166, 152, 96), (232, 220, 140)),
        'sunflower': ((34, 58, 24), [(44, 92, 36), (66, 122, 46), (90, 148, 58)], [(255, 196, 30), (255, 214, 64)], (160, 134, 90), (222, 200, 134))}
AGO = 26                                                   # how long dust hangs, in frames


class Video(Vacuum):
    STYLE, HOOK, WHICH, LEFT, BG = 'harvest', 'same field. same speed.', 'which combine finishes first?', 'patch', (26, 20, 16)
    sails = bare = None

    def grounds(self, rh, rw, rng):
        soil, stalk, head, stub, self.straw = CROP[self.room]; g = np.random.default_rng(self.seed); yy, xx = np.mgrid[0:rh, 0:rw].astype(np.float32)
        c = tint(rh, rw, stub) * (1 + .05 * noise(rh, rw, 24, 5) + .07 * noise(rh, rw, 1.1, 6))[..., None]
        for x, y in spread(rng, 5200, rh, rw): z = rng.choice([.62, .74, 1.14, 1.22]); bit(c, x, y, rng.gauss(-.9, .3), rng.randrange(3, 7), 1, tuple(v * z for v in stub))       # cut stalks
        self.cleaned = np.clip(c, 0, 255).astype(np.uint8)
        d = tint(rh, rw, soil) * (1 + .12 * noise(rh, rw, 18, 7))[..., None]; big = self.room in ('corn', 'sunflower'); row = 13 if self.room == 'lavender' else 0
        P = spread(rng, 9500 if not big else 2300, rh, rw); P.sort(key=lambda p: p[1])
        for x, y in P:
            if row: y = int(round(y / row) * row + rng.gauss(0, 2.2))
            z = rng.uniform(.82, 1.12)
            if self.room == 'corn':                                                 # a plant from above: long leaves round a tassel
                a0 = rng.uniform(0, 6.3)
                for k in range(5): a = a0 + k * 1.257 + rng.gauss(0, .2); L = rng.uniform(9, 15); q = tuple(v * z for v in rng.choice(stalk)); bit(d, x + 1, y + 3, a, L, 3, soil); bit(d, x, y, a, L, 3, q); bit(d, x, y, a, L * .8, 1, tuple(min(255, v * 1.35) for v in q))
                for k in range(3): bit(d, x, y, rng.uniform(0, 6.3), 5, 1, rng.choice(head))
            elif self.room == 'sunflower':
                for k in range(3): a = rng.uniform(0, 6.3); cv2.ellipse(d, (int(x + 7 * math.cos(a)), int(y + 7 * math.sin(a))), (8, 5), math.degrees(a), 0, 360, tuple(v * z for v in rng.choice(stalk)), -1, cv2.LINE_AA)
                if rng.random() < .62:
                    s = rng.choice([6, 7, 8]); q = rng.choice(head); cv2.circle(d, (x + 2, y + 4), s + 1, soil, -1, cv2.LINE_AA)
                    for k in range(11): a = k * .571 + x; bit(d, x, y, a, s + 1, 3, tuple(v * (.88 if k % 2 else 1) for v in q))
                    cv2.circle(d, (x, y), s // 2 + 1, (84, 48, 24), -1, cv2.LINE_AA); cv2.circle(d, (x - 1, y - 1), max(1, s // 4), (134, 84, 40), -1, cv2.LINE_AA)
            else:                                                                   # stalks leaning with the wind, the head at the end of each
                a = -.75 + rng.gauss(0, .38); L = rng.uniform(7, 13); q = tuple(v * z for v in rng.choice(stalk)); ex, ey = x + L * math.cos(a), y + L * math.sin(a)
                bit(d, x + 2, y + 3, a, L, 2, soil); bit(d, x, y, a, L, 1, q); h = tuple(min(255, v * z) for v in rng.choice(head)); bit(d, ex, ey, a, 4, 2, h)
        self.dirty = np.clip(d, 0, 255).astype(np.uint8)
        # the wind: gusts that join up at the edges, so that they can blow for ever
        G = np.zeros((rh, rw), np.float32)
        for k in range(9): u, v, p = g.integers(1, 4), g.integers(-2, 3), g.uniform(0, 6.3); G += np.sin(2 * math.pi * (u * xx / rw + v * yy / rh) + p) * g.uniform(.5, 1)
        G /= np.abs(G).max(); self.gust = np.clip(G * 1.5, -1, 1); self.gx, self.gy = xx, yy; self.hay = [np.zeros((rh, rw, 4), np.float32) for _ in range(4)]; self.fill = [None] * 4; self.now = 0

    def rewind(self):
        super().rewind(); rw, rh = self.wh; self.hay = [np.zeros((rh, rw, 4), np.float32) for _ in range(4)]; self.cut = [np.zeros((GH, GW), bool) for _ in range(4)]; self.hw = [0] * 4

    def bale(self, j, k):
        """The straw behind machine j up to its step k: only where it cut something, out of the back of it."""
        P = self.runs[j][0]; st = self.straw; H4 = self.hay[j]
        for q in range(self.hw[j], k + 1):
            c = under(*P[q]); new = int((~self.cut[j][c[:, 0], c[:, 1]]).sum()); self.cut[j][c[:, 0], c[:, 1]] = True
            if new < 3 or q < 3: continue
            r = random.Random(q * 7 + j * 1009); b = P[q - 3]; v = P[q] - b; a = math.atan2(v[1], v[0]) if np.hypot(*v) > .1 else 0; x, y = (b[0] + .5) * CELL, (b[1] + .5) * CELL
            for n in range(17):
                o = r.gauss(0, 5.5); f = r.uniform(-7, 7); px, py = x + f * math.cos(a) - o * math.sin(a), y + f * math.sin(a) + o * math.cos(a); t = a + r.gauss(0, .9); L = r.uniform(4, 9); m = r.uniform(.74, 1.06)
                for dx, dy, col in ((1, 2, tuple(w * .45 for w in st)), (0, 0, tuple(min(255, w * m) for w in st))): cv2.line(H4, (int(px + dx), int(py + dy)), (int(px + dx + L * math.cos(t)), int(py + dy + L * math.sin(t))), col + (1.0,), 1, cv2.LINE_AA)
        self.hw[j] = max(self.hw[j], k + 1)

    def picture(self, i):
        self.now = i; s = min(i, self.land) * self.speed; self.ks = [min(int(s), len(P) - 1) for P, _ in self.runs]; rw, rh = self.wh
        g = np.roll(self.gust, (int(i * 1.1), int(i * 2.6)), (0, 1)); b = np.roll(self.gust, (int(-i * .8), int(i * 3.4)), (0, 1))          # the crop leans with the gust and catches the light
        self.stand = cv2.remap(self.dirty, self.gx - 2.6 * g, self.gy + 1.7 * g, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32) * (1 + .17 * g + .07 * b)[..., None]
        if self.sails: self.turn(i)
        for j in range(4): self.bale(j, self.ks[j])
        return super().picture(i)

    def ground(self, j, m):
        rw, rh = self.wh; w = np.clip(cv2.resize(self.way[j], (rw, rh), interpolation=cv2.INTER_LINEAR) * 2.5, -1, 1)[..., None]; h = self.hay[j]; a = h[..., 3:]; low = self.cleaned * (1 + .13 * w); low = low * (1 - a) + h[..., :3]
        up = 1 - m[..., 0]; sh = np.maximum(cv2.warpAffine(up, np.float32([[1, 0, 5], [0, 1, 7]]), (rw, rh), borderMode=cv2.BORDER_REPLICATE), cv2.warpAffine(up, np.float32([[1, 0, 2], [0, 1, 3]]), (rw, rh), borderMode=cv2.BORDER_REPLICATE))[..., None]
        rim = np.clip(up - cv2.warpAffine(up, np.float32([[1, 0, 3], [0, 1, 4]]), (rw, rh), borderMode=cv2.BORDER_REPLICATE), 0, 1)[..., None]       # the edge the sun is on
        return self.stand * (1 + .3 * rim) * (1 - m) + low * m * (1 - .5 * sh)

    def piece(self, x, y, w, h, kind):
        A, O = self.rect, self.blob; mx, my = x + w / 2, y + h / 2; r = random.Random(int(x * 3 + y))
        if kind in ('oak', 'cypress'):
            C1 = ((38, 82, 42), (58, 112, 50), (88, 146, 62), (126, 178, 78)) if kind == 'oak' else ((26, 62, 44), (40, 86, 54), (62, 112, 66), (90, 140, 80))
            O(mx, my, w * .4, h * .4, C1[0])
            for t, c in enumerate(C1):
                for k in range(46 - t * 8): a = r.uniform(0, 6.3); q = math.sqrt(r.random()) * (.4 - t * .07); z = r.uniform(.05, .1) * (1.15 - t * .16); O(mx - t * 3 + w * q * math.cos(a), my - t * 4 + h * q * math.sin(a), w * z, h * z, tuple(v * r.uniform(.9, 1.1) for v in c))
        elif kind in ('barn', 'hut'):
            c = (172, 52, 44) if kind == 'barn' else (198, 112, 74); up = h > w; n = int((h if up else w) // 9)
            for k in range(n + 1):
                for half in (0, 1):
                    q = tuple(v * (1.12 if half == 0 else .82) * (1 if k % 2 else .93) for v in c)
                    if up: A(x + half * w / 2, y + k * h / (n + 1), x + (half + 1) * w / 2, y + (k + 1) * h / (n + 1), q)
                    else: A(x + k * w / (n + 1), y + half * h / 2, x + (k + 1) * w / (n + 1), y + (half + 1) * h / 2, q)
            (A(mx - 3, y, mx + 3, y + h, (238, 226, 210)) if up else A(x, my - 3, x + w, my + 3, (238, 226, 210)))
            for q in ((x, y, x + w, y + 4), (x, y + h - 4, x + w, y + h), (x, y, x + 4, y + h), (x + w - 4, y, x + w, y + h)): A(*q, (236, 226, 214) if kind == 'barn' else (150, 80, 54))
            if kind == 'hut': A(x + 24, y + 18, x + 46, y + 40, (120, 104, 96)); A(x + 29, y + 23, x + 41, y + 35, (44, 38, 40)); A(x + w - 50, y + h - 44, x + w - 24, y + h - 20, (150, 196, 220))
            else: [O(mx, y + h * f, 9, 9, (206, 210, 216)) or O(mx - 2, y + h * f - 2, 5, 5, (244, 246, 248)) for f in (.25, .75)]
        elif kind == 'silo':
            O(mx, my, w / 2, h / 2, (120, 128, 138)); O(mx, my, w / 2 - 3, h / 2 - 3, (186, 194, 202))
            for k in range(20): a = k * .31416; lit = .5 + .5 * math.cos(a + 2.3); cv2.ellipse(self.furn, (int(mx), int(my)), (int(w / 2 - 5), int(h / 2 - 5)), 0, math.degrees(a), math.degrees(a) + 18, tuple(150 + 92 * lit for _ in range(3)) + (1.0,), -1, cv2.LINE_AA); cv2.line(self.furn, (int(mx), int(my)), (int(mx + (w / 2 - 5) * math.cos(a)), int(my + (h / 2 - 5) * math.sin(a))), (138, 146, 156, 1.0), 1, cv2.LINE_AA)
            O(mx, my, 10, 10, (110, 118, 128)); O(mx - 1, my - 1, 7, 7, (222, 228, 234))
        elif kind == 'mill':
            O(mx, my, w * .4, h * .4, (120, 100, 86)); O(mx, my, w * .4 - 5, h * .4 - 5, (238, 230, 216)); O(mx, my, w * .25, h * .25, (152, 76, 54)); O(mx - 4, my - 5, w * .16, h * .16, (190, 104, 74))
            self.sails = mx, my, w / 2 - 2
        elif kind == 'bales':
            for u, v in ((.27, .26), (.74, .27), (.26, .74), (.75, .75), (.5, .5)):
                cx, cy = x + w * u, y + h * v; O(cx, cy, 20, 20, (148, 104, 44))
                for q in range(18, 0, -4): O(cx, cy, q, q, (236, 194, 96) if q // 4 % 2 else (196, 148, 60))
        elif kind == 'pond':
            O(mx + 12, my - 12, w * .5, h * .5, (118, 104, 66)); A(mx, y, x + w, my, (118, 104, 66)); O(mx + 12, my - 14, w * .5 - 9, h * .5 - 7, (44, 104, 128)); A(mx, y, x + w, my - 6, (44, 104, 128)); O(mx + 14, my - 26, w * .36, h * .3, (66, 136, 158)); O(mx + 26, my - 40, w * .2, h * .14, (112, 180, 196))
            for k in range(26): a = math.pi * (.02 + .96 * k / 25) + (.1 if k % 2 else 0); bit(self.furn, mx + 12 + (w * .5 - 8) * math.cos(a), my - 12 + (h * .5 - 7) * math.sin(a), -1.2 + r.gauss(0, .3), 13, 2, (92, 134, 62, 1.0)[:3]); 
            for u, v in ((.3, .3), (.56, .55), (.74, .3)): O(x + w * u, y + h * v, 9, 7, (92, 160, 82)); O(x + w * u + 2, y + h * v - 2, 3, 3, (250, 214, 226))

    def turn(self, i):
        """The mill's sails go round, slowly, in the same wind."""
        mx, my, L = self.sails; F = self.furn; self.bare = F.copy() if self.bare is None else self.bare; F[:] = self.bare; z = 8; line = lambda p, q, c, t: cv2.line(F, p, q, c + (1.0,), t, cv2.LINE_AA, 3)
        for k in range(4):
            a = .5 + i * .035 + k * math.pi / 2; ca, sa = math.cos(a), math.sin(a); at = lambda u, v: (int((mx + u * ca - v * sa) * z), int((my + u * sa + v * ca) * z))
            cv2.fillPoly(F, [np.int32([at(20, 2), at(L, 2), at(L, 17), at(20, 17)])], (246, 240, 226, 1.0), cv2.LINE_AA, 3); line(at(0, 0), at(L, 0), (94, 66, 48), 4); line(at(20, 17), at(L, 17), (166, 140, 112), 1)
            for u in range(24, int(L), 9): line(at(u, 0), at(u, 17), (166, 140, 112), 1)
        cv2.circle(F, (int(mx), int(my)), 8, (70, 50, 40, 1.0), -1, cv2.LINE_AA)

    def machine(self, col):
        """From above, facing up: the header as wide as its cut, the cab, the tank with grain in it, the auger folded back."""
        s = self.canvas(); T = (24, 24, 28); dk = mix(col, (0, 0, 0), .42); hi = mix(col, (255, 255, 255), .35); grain_ = CROP[self.room][4]
        for q in (-1, 1): self.bar(s, q * 19 - 5, -14, q * 19 + 5, 8, T, 3); [self.bar(s, q * 19 - 5, -12 + k * 5, q * 19 + 5, -10.6 + k * 5, (70, 70, 78), 0) for k in range(4)]; self.bar(s, q * 15 - 3, 22, q * 15 + 3, 33, T, 2)
        self.bar(s, -7, -25, 7, -12, (72, 74, 82), 1)                               # the throat
        self.bar(s, -16, -16, 16, 35, dk, 5); self.bar(s, -14, -16, 14, 32, col, 5); self.bar(s, -14, -16, -11, 32, hi, 2)
        self.bar(s, -11, -17, 11, -5, (28, 36, 48), 3); self.bar(s, -9, -15.5, 9, -11, (112, 170, 200), 2); self.bar(s, -8, -8, 8, -5.5, hi, 1)      # the cab
        self.bar(s, -10, -2, 10, 17, dk, 2); self.bar(s, -8.5, -.5, 8.5, 15.5, tuple(v * .86 for v in grain_), 2); self.dot(s, 0, 7.5, 6, grain_); self.dot(s, -1, 6.5, 3, mix(grain_, (255, 255, 255), .5))       # the tank
        for k in range(4): self.bar(s, -9, 20 + k * 2.8, 9, 21.4 + k * 2.8, dk, 0)
        self.bar(s, 10.5, -2, 14.5, 38, (236, 238, 242), 2); self.bar(s, 10.5, 34, 14.5, 39, (40, 40, 46), 1)                                        # the auger
        self.bar(s, -34, -37, 34, -22, (48, 48, 54), 2); self.bar(s, -34, -37, -31, -20, col, 1); self.bar(s, 31, -37, 34, -20, col, 1); self.bar(s, -31, -24, 31, -21, col, 1)      # the header; its reel turns in put()
        return s

    N = 88

    def over_ground(self, R, j, x, y, h):
        """The dust it throws up behind, thinner and wider as it ages, where the machine really was."""
        P = self.runs[j][0]; s = min(self.now, self.land) * self.speed; rw, rh = self.wh; a = np.zeros((rh // 2, rw // 2), np.float32); hit = False
        for k in range(AGO):
            q = s - k * self.speed
            if q < 0 or self.now > self.land + 20: break
            if (self.now - k) % 2: continue
            r = random.Random((self.now - k) * 31 + j); p = P[min(int(q), len(P) - 1)]; b = P[max(0, min(int(q), len(P) - 1) - 3)]; hit = True; f = k / AGO
            cx, cy = (b[0] + .5) * CELL + r.gauss(0, 7) + 26 * f, (b[1] + .5) * CELL + r.gauss(0, 7) - 14 * f; cv2.circle(a, (int(cx / 2), int(cy / 2)), int(5 + 10 * f), float(.62 * (1 - f)), -1)
        if hit: a = cv2.resize(cv2.GaussianBlur(a, (0, 0), 4), (rw, rh))[..., None] * .85; R[:] = R * (1 - a) + np.float32(mix(self.straw, (255, 250, 236), .3)) * a

    def put(self, R, spr, x, y, h):
        super().put(R, spr, x, y, h); c, s = math.cos(h), math.sin(h); at = lambda f, q: (int((x + f * c - q * s) * 8), int((y + f * s + q * c) * 8))
        t = min(self.now, self.land) * .62
        for k in range(4):                                                          # the reel: four bars that go over the top and back
            u = (t + k * 1.5708) % 6.2832; up = math.sin(u) > -.2; f = 30.5 + 6.5 * math.cos(u)
            if up: b = .72 + .28 * math.sin(u); cv2.line(R, at(f, -30), at(f, 30), tuple(v * b for v in (250, 214, 92)), 2, cv2.LINE_AA, 3); [cv2.line(R, at(f, q), at(f + 3, q), (120, 96, 40), 1, cv2.LINE_AA, 3) for q in range(-27, 30, 9)]
        for q in (-30, 0, 30): cv2.line(R, at(24, q), at(36, q), (96, 96, 104), 2, cv2.LINE_AA, 3)


if __name__ == '__main__': main(Video)
