#!/usr/bin/env python3
"""Four window robots, four ideas, the same filthy glass: which one finishes first? (@algorithm.races, style `windows`).

    python studio/windows_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,200,-10        (CQ_WINDOW="t0,t1")

The race, the count and the ending are vacuum_video.py's (really run, cell by cell; what was missed lights up at the end). Here the floor is the
front of a glass tower: the dirt hides the view it reflects, so every lane uncovers a piece of the picture. The view is made up: no real city.
Knobs: room (the view, the subject), winner, lineup, palette."""
from vacuum_video import *
from vacuum_video import Video as Vacuum

SKY = {'sunset': [(58, 40, 104), (190, 74, 122), (255, 140, 92), (255, 206, 128)], 'night': [(10, 14, 40), (18, 28, 72), (36, 48, 108), (74, 74, 140)], 'harbour': [(56, 128, 206), (116, 184, 232), (190, 224, 240), (236, 240, 232)],
       'storm': [(34, 40, 62), (60, 72, 100), (96, 110, 136), (150, 156, 166)], 'winter': [(120, 158, 206), (170, 196, 226), (214, 222, 238), (250, 232, 226)], 'dawn': [(60, 84, 156), (142, 132, 194), (240, 170, 178), (255, 222, 176)]}
TOWN = {'sunset': (52, 32, 74), 'night': (12, 14, 34), 'harbour': (74, 104, 140), 'storm': (30, 36, 52), 'winter': (112, 128, 158), 'dawn': (70, 66, 116)}


class Video(Vacuum):
    STYLE, HOOK, WHICH, LEFT, BG = 'windows', 'same glass. same speed.', 'which robot finishes first?', 'smudge', (16, 18, 28)

    def grounds(self, rh, rw, rng):
        R0 = self.room; t = np.linspace(0, 1, rh)[:, None] * 3 * 1.25; S = np.float32(SKY[R0]); k = np.clip(t.astype(int), 0, 2); u = np.clip(t - k, 0, 1); sky = S[k[:, 0]] * (1 - u) + S[k[:, 0] + 1] * u; c = np.repeat(sky[:, None], rw, 1).astype(np.float32); q = random.Random(self.seed * 3 + len(R0))
        if R0 in ('sunset', 'dawn'): x, y = q.randrange(130, 350), 210; yy, xx = np.mgrid[0:rh, 0:rw]; g = np.exp(-(((xx - x) ** 2 + (yy - y) ** 2) / 9000.0))[..., None]; c += np.float32((120, 90, 50)) * g; cv2.circle(c, (x, y), 34, (255, 244, 206), -1, cv2.LINE_AA)
        if R0 == 'night':
            for _ in range(150): cv2.circle(c, (q.randrange(rw), q.randrange(300)), q.choice([1, 1, 2]), (220, 226, 255), -1, cv2.LINE_AA)
            cv2.circle(c, (374, 78), 30, (250, 244, 222), -1, cv2.LINE_AA); cv2.circle(c, (364, 72), 7, (228, 220, 196), -1, cv2.LINE_AA)
        if R0 != 'night':                                                          # clouds
            n = np.clip(noise(rh, rw // 3, 13, 7) * .8 + noise(rh, rw // 3, 5, 9) * .35, 0, 1); n = cv2.resize(n.astype(np.float32), (rw, rh))[..., None] * np.linspace(1, .1, rh)[:, None, None]; c = c * (1 - .75 * n) + np.float32((255, 236, 226) if R0 != 'storm' else (178, 184, 196)) * .75 * n
        for d, (lo, hi, a) in enumerate(((210, 330, .45), (150, 270, .72), (80, 190, 1.0))):           # three rows of towers
            x = -q.randrange(30); T = np.float32(TOWN[R0]); col = tuple(map(float, T * a + sky[int(rh * .6)] * (1 - a)))
            while x < rw:
                w, h = q.randrange(34, 74), q.randrange(lo, hi); y = rh - h; cv2.rectangle(c, (x, y), (x + w, rh), col, -1); top = q.random()
                if top < .3: cv2.line(c, (x + w // 2, y), (x + w // 2, y - q.randrange(18, 46)), col, 3, cv2.LINE_AA)
                elif top < .5: cv2.fillPoly(c, [np.int32([[x, y], [x + w, y], [x + w // 2, y - 24]])], col, cv2.LINE_AA)
                for wy in range(y + 10, rh, 14):
                    for wx in range(x + 7, x + w - 7, 11):
                        if q.random() < {'night': .55, 'storm': .4, 'sunset': .34, 'dawn': .24}.get(R0, .12): cv2.rectangle(c, (wx, wy), (wx + 5, wy + 7), tuple(v * (.45 + .55 * a) for v in q.choice([(255, 220, 130), (255, 190, 100), (255, 240, 196)])), -1)
                x += w + q.randrange(2, 12)
        if R0 == 'harbour':                                                         # water in front of the town, and two boats
            cv2.rectangle(c, (0, 390), (rw, rh), (58, 118, 160), -1)
            for _ in range(60): x0, y0 = q.randrange(rw), q.randrange(396, rh); cv2.line(c, (x0, y0), (x0 + q.randrange(20, 60), y0), (150, 202, 224), 2, cv2.LINE_AA)
            for x in (70, 330): cv2.fillPoly(c, [np.int32([[x, 404], [x + 34, 404], [x + 17, 350]])], (252, 250, 244), cv2.LINE_AA); cv2.rectangle(c, (x - 6, 406), (x + 40, 414), (196, 66, 58), -1)
        if R0 == 'winter': [cv2.circle(c, (q.randrange(rw), q.randrange(rh)), q.choice([1, 2, 3]), (255, 255, 255), -1, cv2.LINE_AA) for _ in range(260)]
        for x in range(0, rw + 1, 96): cv2.rectangle(c, (x - 3, 0), (x + 3, rh), (44, 50, 64), -1); cv2.line(c, (x - 3, 0), (x - 3, rh), (120, 130, 148), 1)
        for y in range(0, rh + 1, 115): cv2.rectangle(c, (0, y - 3), (rw, y + 3), (44, 50, 64), -1); cv2.line(c, (0, y - 3), (rw, y - 3), (120, 130, 148), 1)
        yy, xx = np.mgrid[0:rh, 0:rw]; b = (((xx + yy * .55) % 330) < 46) | (((xx + yy * .55) % 330 > 60) & ((xx + yy * .55) % 330 < 72)); self.cleaned = np.clip(c + 15 * b[..., None], 0, 255).astype(np.uint8)
        g = noise(rh, rw, 24, 5); f = noise(rh, rw, 3, 6); m = np.clip(.86 + .06 * g + .05 * f, .72, .96)[..., None]; blur = cv2.GaussianBlur(c, (0, 0), 14); d = blur * .55 * (1 - m) + np.float32((134, 124, 102)) * (1 + .1 * g + .1 * f)[..., None] * m; d = np.ascontiguousarray(d).astype(np.float32)
        for x, y in spread(rng, 150, rh, rw):                                       # where the rain ran down
            l = rng.randrange(30, 120); v = rng.choice([(108, 98, 80), (158, 150, 130), (96, 88, 74)]); cv2.line(d, (x, y), (x + rng.randrange(-2, 3), y + l), v, rng.choice([1, 2, 3]), cv2.LINE_AA)
        for x, y in spread(rng, 1300, rh, rw): cv2.circle(d, (x, y), rng.choice([1, 1, 2, 3]), rng.choice([(100, 90, 72), (166, 158, 138), (84, 78, 64), (150, 140, 118)]), -1, cv2.LINE_AA)
        for x, y in spread(rng, 26, rh, rw):                                        # pigeons
            s = rng.randrange(6, 11); cv2.circle(d, (x, y), s, (238, 238, 230), -1, cv2.LINE_AA); cv2.circle(d, (x + 1, y - 1), s // 2, (120, 122, 112), -1, cv2.LINE_AA)
            for _ in range(3): o = rng.randrange(-s, s); cv2.line(d, (x + o, y), (x + o, y + rng.randrange(16, 44)), (232, 232, 224), rng.choice([2, 3]), cv2.LINE_AA)
        for x, y in spread(rng, 12, rh, rw):                                        # a hand was here
            v = (92, 84, 68); cv2.ellipse(d, (x, y), (9, 11), 0, 0, 360, v, -1, cv2.LINE_AA); [cv2.line(d, (int(x + 5 * math.sin(t)), int(y - 7)), (int(x + 21 * math.sin(t)), int(y - 24 * math.cos(t))), v, 5, cv2.LINE_AA) for t in (-.9, -.35, 0, .35, .8)]
        self.dirty = np.clip(d, 0, 255).astype(np.uint8)

    def ground(self, j, m):
        """A bead of water along the edge of what is clean."""
        e = np.clip(1 - np.abs(m - .5) * 2, 0, 1); return self.dirty * (1 - m) + self.cleaned * m + np.float32((60, 72, 84)) * e

    def piece(self, x, y, w, h, kind):
        A, O = self.rect, self.blob; mx, my = x + w / 2, y + h / 2; r = random.Random(int(x + y * 3))
        if kind == 'balcony':
            A(x, y, x + w, y + h, (206, 204, 200)); A(x + 6, y + 4, x + w - 6, y + h * .55, (60, 70, 88)); A(x + 14, y + 8, x + w * .46, y + h * .55, (255, 214, 140)); A(x + w * .52, y + 8, x + w - 14, y + h * .55, (240, 186, 112)); A(x, y + h * .5, x + w, y + h * .58, (240, 240, 238))
            for k in range(int(w // 11)): A(x + 5 + k * 11, y + h * .58, x + 9 + k * 11, y + h - 6, (70, 76, 90))
            for k in range(5): O(x + 18 + k * 9, y + h * .5 - 5, 8, 9, ((56, 128, 72), (84, 164, 88))[k % 2])
        elif kind == 'flowers':
            A(x, y + h * .52, x + w, y + h, (176, 92, 62)); A(x + 4, y + h * .58, x + w - 4, y + h * .7, (206, 118, 82))
            for k in range(int(w // 7)): O(x + 5 + k * 7, y + h * .42 + (k * 5 % 9), 10, 13, ((52, 122, 66), (78, 156, 80))[k % 2])
            for k in range(int(w // 9)): O(x + 8 + k * 9, y + h * .26 + (k * 11 % 17), 6.5, 6.5, ((240, 82, 112), (255, 206, 74), (250, 248, 250), (172, 112, 236))[(k * 3) % 4]); O(x + 8 + k * 9, y + h * .26 + (k * 11 % 17), 2.4, 2.4, (120, 60, 40))
        elif kind == 'unit':
            A(x, y, x + w, y + h, (170, 176, 184)); A(x + 5, y + 5, x + w - 5, y + h - 5, (214, 218, 224)); O(mx, my, w * .36, h * .36, (60, 66, 78))
            for k in range(6): a = k * 60; cv2.ellipse(self.furn, (int(mx), int(my)), (int(w * .32), int(h * .32)), 0, a, a + 30, (120, 128, 142, 1.0), -1, cv2.LINE_AA)
            O(mx, my, 7, 7, (232, 236, 240))
        elif kind == 'clock':
            O(mx, my, w / 2, h / 2, (92, 74, 52)); O(mx, my, w / 2 - 6, h / 2 - 6, (226, 188, 104)); O(mx, my, w / 2 - 12, h / 2 - 12, (252, 246, 228))
            for k in range(12): a = k * math.pi / 6; O(mx + (w / 2 - 21) * math.cos(a), my + (h / 2 - 21) * math.sin(a), 4 if k % 3 == 0 else 2, 4 if k % 3 == 0 else 2, (40, 36, 40))
            cv2.line(self.furn, (int(mx), int(my)), (int(mx + 22), int(my - 16)), (30, 28, 34, 1.0), 6, cv2.LINE_AA); cv2.line(self.furn, (int(mx), int(my)), (int(mx - 8), int(my - 42)), (30, 28, 34, 1.0), 4, cv2.LINE_AA); O(mx, my, 5, 5, (190, 50, 50))
        elif kind == 'ledge': A(x, y, x + w, y + h, (190, 184, 176)); A(x, y + h - 14, x + w, y + h, (150, 144, 138)); [A(x + 10 + k * 40, y + 8, x + 30 + k * 40, y + h - 20, (168, 162, 154)) for k in range(12)]; [O(x + 52 + k * 150, y + h - 24, 12, 9, (120, 126, 142)) or O(x + 62 + k * 150, y + h - 33, 6, 6, (92, 112, 122)) or O(x + 40 + k * 150, y + h - 24, 9, 4, (96, 100, 116)) for k in range(3)]
        elif kind == 'pipe': A(x + 14, y, x + w - 14, y + h, (150, 100, 72)); A(x + 20, y, x + 30, y + h, (198, 142, 104)); [A(x + 8, y + 18 + k * 60, x + w - 8, y + 30 + k * 60, (110, 72, 54)) for k in range(4)]; A(x, y, x + 14, y + h, (96, 100, 112)); A(x + w - 14, y, x + w, y + h, (96, 100, 112))

    def machine(self, col):
        s = self.canvas(); dk = mix(col, (0, 0, 0), .42)
        self.bar(s, -31, -33, 31, -27, (30, 32, 40), 2); self.bar(s, -29, -28, 29, -23, (226, 232, 240), 2); self.bar(s, -23, -23, 23, 24, dk, 9); self.bar(s, -21, -23, 21, 21, col, 9)
        for q in (-1, 1): self.dot(s, q * 11, -2, 8.5, (34, 38, 48)); self.dot(s, q * 11, -2, 5.5, (92, 100, 116))
        self.bar(s, -9, 11, 9, 16, (250, 252, 255), 2); self.dot(s, 0, -15, 3.2, (150, 255, 190)); return s

    def over_ground(self, R, j, x, y, h):
        """Suds in front of the blade."""
        r = random.Random(int(x * 3 + y * 5) + j); c, s = math.cos(h), math.sin(h)
        for k in range(16): q = -31 + k * 4.2; f = 33 + r.uniform(-3, 5); p = (int(x + f * c - q * s), int(y + f * s + q * c)); cv2.circle(R, p, r.choice([4, 5, 6]), (238, 246, 252), -1, cv2.LINE_AA); cv2.circle(R, p, r.choice([4, 5, 6]), (196, 214, 230), 1, cv2.LINE_AA)


if __name__ == '__main__': main(Video)
