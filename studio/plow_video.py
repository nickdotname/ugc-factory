#!/usr/bin/env python3
"""Four snow plows, four ideas, the same buried lot: which one finishes first? (@algorithm.races, style `plow`).

    python studio/plow_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,200,-10        (CQ_WINDOW="t0,t1")

The race, the count and the ending are vacuum_video.py's (really run, cell by cell; what was missed lights up at the end). Here the floor is
asphalt with its painted lines under fresh snow. What is counted is ground cleared; the ridge along the cut is drawn, not simulated, and no
plow has to push the same snow twice. No real place, make or sign. Knobs: room (the lot or the streets, the subject), winner, lineup, palette."""
from vacuum_video import *
from vacuum_video import Video as Vacuum

LINE, YELLOW = (226, 228, 230), (240, 188, 52)


class Video(Vacuum):
    STYLE, WHICH, LEFT, BG = 'plow', 'which plow finishes first?', 'patch', (14, 20, 34)

    def plan(self, r):
        super().plan(r); self.HOOK = 'same streets. same speed.' if self.room == 'streets' else 'same lot. same speed.'

    def grounds(self, rh, rw, rng):
        c = grain(grain(tint(rh, rw, (70, 76, 90)), self.seed, .05, 18), self.seed + 1, .06, .8); L = lambda x0, y0, x1, y1, q=LINE: cv2.rectangle(c, (int(x0), int(y0)), (int(x1), int(y1)), q, -1); z = CELL
        bays = lambda y0, y1, x0, x1: [L(x, y0, x + 4, y1) for x in range(int(x0), int(x1), 70)]
        if self.room == 'streets':
            for v in (4, 24, 44):
                for q in range(0, 480, 40): L(v * z - 2, q, v * z + 2, q + 20, YELLOW); L(q, (v - .8) * z - 2, q + 20, (v - .8) * z + 2, YELLOW)
            for v in (4, 24, 44):
                for u_ in (3.2, 23.2, 43.2): c[int(u_ * z) - 34:int(u_ * z) + 34, v * z - 34:v * z + 34] = c[2:3, 60:61]; [L(v * z - 30 + k * 12, u_ * z + 24, v * z - 24 + k * 12, u_ * z + 38) for k in range(6)]     # crossings
        elif self.room == 'fuel': L(0, 118, rw, 122, YELLOW); L(0, 300, rw, 304, YELLOW); [L(170 + k * 70, 376, 174 + k * 70, rh) for k in range(5)]
        elif self.room == 'square':
            for k in (90, 150, 210): cv2.circle(c, (240, 225), k + 60, (96, 100, 112), 5, cv2.LINE_AA)
            for k in range(12): a = k * math.pi / 6; cv2.line(c, (int(240 + 90 * math.cos(a)), int(225 + 90 * math.sin(a))), (int(240 + 270 * math.cos(a)), int(225 + 270 * math.sin(a))), (96, 100, 112), 4, cv2.LINE_AA)
        else:
            top = 86 if self.room == 'shop' else 146 if self.room == 'school' else 0
            if self.room == 'parking': bays(0, 90, 30, rw)
            else: bays(top, top + 74, 0 if self.room == 'shop' else 0, rw if self.room == 'shop' else 212)
            bays(rh - 90, rh, 30, rw); L(0, rh / 2 - 2 + (30 if self.room != 'parking' else 0), 110, rh / 2 + 2 + (30 if self.room != 'parking' else 0), YELLOW)
            for x, y in ((130, 330), (400, 330)): L(x - 3, y - 26, x + 3, y + 14); cv2.fillPoly(c, [np.int32([[x - 14, y - 22], [x + 14, y - 22], [x, y - 46]])], LINE, cv2.LINE_AA)
        self.cleaned = np.clip(c, 0, 255).astype(np.uint8)
        hm = noise(rh, rw, 20, 5) * 9 + noise(rh, rw, 5, 6) * 2.2 + noise(rh, rw, 1.2, 7) * .5; d = np.float32((226, 234, 248)) * np.clip(relief(hm, .055), .74, 1.13)[..., None]
        for _ in range(3):                                                          # somebody already walked across it
            x, y, a = rng.uniform(0, rw), rng.uniform(0, rh), rng.uniform(0, 6.3)
            for k in range(26): q = a + math.pi / 2; s = 6 if k % 2 else -6; cv2.ellipse(d, (int(x + s * math.cos(q)), int(y + s * math.sin(q))), (6, 3), math.degrees(a), 0, 360, (172, 188, 216), -1, cv2.LINE_AA); x += 15 * math.cos(a); y += 15 * math.sin(a); a += rng.gauss(0, .08)
        self.dirty = np.clip(d, 0, 255).astype(np.uint8)

    def ground(self, j, m):
        rw, rh = self.wh; s = 1 - m[..., 0]; b = cv2.GaussianBlur(s, (0, 0), 5); ridge = np.clip(1 - np.abs(b - .62) * 3.4, 0, 1)[..., None] * (1 - m); sh = cv2.warpAffine(b, np.float32([[1, 0, 6], [0, 1, 8]]), (rw, rh), borderMode=cv2.BORDER_REPLICATE)[..., None]
        lit = np.clip(relief(b * 26, .16), .72, 1.2)[..., None]; return (self.dirty * lit + 16 * ridge) * (1 - m) + (self.cleaned * (1 - .45 * sh)) * m

    def piece(self, x, y, w, h, kind):
        A, O = self.rect, self.blob; mx, my = x + w / 2, y + h / 2; SNOW, SH = (240, 245, 252), (204, 216, 236)
        if kind == 'car':
            c = ((206, 62, 58), (58, 118, 196), (226, 170, 58))[int(x) // 100 % 3]; cv2.rectangle(self.furn, (int(x) + 4, int(y) + 2), (int(x + w) - 5, int(y + h) - 3), tuple(map(float, c)) + (1.0,), -1)
            A(x, y + 16, x + 5, y + 34, (24, 26, 32)); A(x + w - 5, y + 16, x + w, y + 34, (24, 26, 32)); A(x, y + h - 34, x + 5, y + h - 16, (24, 26, 32)); A(x + w - 5, y + h - 34, x + w, y + h - 16, (24, 26, 32))
            A(x + 11, y + 28, x + w - 11, y + h - 16, (40, 50, 66)); O(mx, my + 7, 19, 24, SH); O(mx - 1, my + 5, 18, 22, SNOW); O(mx, y + 14, 20, 8, SNOW)
        elif kind == 'bus':
            A(x + 3, y, x + w - 3, y + h, (244, 184, 44)); A(x + 9, y + 5, x + w - 9, y + 16, (40, 50, 66)); O(mx, my + 10, 24, h / 2 - 22, SH); O(mx - 1, my + 8, 22, h / 2 - 24, SNOW)
            for k in range(6): A(x + 3, y + 26 + k * 18, x + 8, y + 38 + k * 18, (40, 50, 66)); A(x + w - 8, y + 26 + k * 18, x + w - 3, y + 38 + k * 18, (40, 50, 66))
        elif kind in ('roof', 'store'):
            c = (128, 74, 66) if kind == 'roof' else (92, 98, 116); A(x, y, x + w, y + h, c); A(x + 6, y + 6, x + w - 6, y + h - 6, SNOW); A(x + 6, y + h - 14, x + w - 6, y + h - 6, SH); A(x + w - 12, y + 6, x + w - 6, y + h - 6, SH)
            A(x + 18, y + 18, x + 38, y + 36, SH); A(x + 20, y + 16, x + 38, y + 32, (110, 118, 134)); O(x + 29, y + 24, 6, 6, (60, 66, 80))
            if kind == 'store': [A(x + k, y + h - 8, x + k + 12, y + h, (226, 70, 70)) for k in range(0, int(w), 24)]
        elif kind == 'island':
            A(x, y, x + w, y + h, (156, 160, 168)); A(x + 5, y + 5, x + w - 5, y + h - 5, SNOW)
            for k in (.25, .75): O(x + w * k, my, 24, 24, (38, 84, 66)); O(x + w * k, my, 16, 16, (62, 116, 86)); O(x + w * k - 3, my - 3, 10, 9, SNOW)
        elif kind == 'canopy':
            A(x, y, x + w, y + h, (214, 66, 58)); A(x + 7, y + 7, x + w - 7, y + h - 7, SNOW); A(x + 7, y + h - 18, x + w - 7, y + h - 7, SH)
            for k in range(4): A(x + 34 + k * 48, y + 26, x + 56 + k * 48, y + 50, (188, 200, 222))
        elif kind == 'fountain': O(mx, my, w / 2, h / 2, (146, 150, 160)); O(mx, my, w / 2 - 9, h / 2 - 9, (150, 196, 222)); O(mx - 6, my - 6, w / 2 - 28, h / 2 - 26, (196, 224, 240)); O(mx, my, 21, 21, (128, 132, 142)); O(mx - 1, my - 2, 15, 15, SNOW)

    def machine(self, col):
        s = self.canvas(); T = (24, 26, 32); dk = mix(col, (0, 0, 0), .45)
        for q in (-1, 1): self.bar(s, q * 16 - 4, -16, q * 16 + 4, -4, T, 2); self.bar(s, q * 16 - 5, 14, q * 16 + 5, 28, T, 2)
        self.bar(s, -5, -26, 5, -14, (60, 64, 74), 1); self.bar(s, -15, -20, 15, 33, dk, 5); self.bar(s, -13, -20, 13, 3, col, 5); self.bar(s, -11, -15, 11, -8, (34, 42, 58), 2); self.bar(s, -11, 7, 11, 30, (92, 72, 56), 2); self.bar(s, -8, 10, 8, 27, (130, 104, 80), 2)
        self.bar(s, -7, -3, 7, 1, (255, 176, 40), 1); self.bar(s, -32, -33, 32, -24, (40, 42, 50), 3); self.bar(s, -31, -33, 31, -27, (255, 206, 60), 2); return s

    def over_ground(self, R, j, x, y, h):
        """The snow in front of the blade."""
        r = random.Random(int(x * 3 + y * 5) + j); c, s = math.cos(h), math.sin(h)
        for k in range(15):
            q = -33 + k * 4.7; f = 33 + 6 * math.cos(q / 22) + r.uniform(-2, 2); p = (int(x + f * c - q * s), int(y + f * s + q * c)); cv2.circle(R, (p[0] + 2, p[1] + 3), 7, (178, 192, 216), -1, cv2.LINE_AA); cv2.circle(R, p, r.choice([5, 6, 7]), (246, 249, 254), -1, cv2.LINE_AA)


if __name__ == '__main__': main(Video)
