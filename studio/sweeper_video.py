#!/usr/bin/env python3
"""Four street sweepers, four ideas, the same street in autumn: which one finishes first? (@algorithm.races, style `sweeper`).

    python studio/sweeper_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,200,-10        (CQ_WINDOW="t0,t1")

The race, the count and the ending are vacuum_video.py's (really run, cell by cell; what was missed lights up at the end). Here the floor is a
street under fallen leaves, and what a sweeper leaves is wet stone. No real place, make or sign.
Knobs: room (the street, the subject), winner, lineup, palette."""
from vacuum_video import *
from vacuum_video import Video as Vacuum

LEAF = [(232, 128, 34), (206, 72, 30), (246, 184, 56), (168, 50, 34), (222, 152, 48), (150, 96, 40), (240, 100, 40), (196, 166, 62)]


def leaf(d, x, y, a, s, c):
    """A fallen leaf: a pointed oval, or one with five points, its vein and stalk, its own shadow."""
    ca, sa = math.cos(a), math.sin(a); five = (x * 3 + y) % 3 == 0
    P = [(1.25, 0), (.5, .3), (.7, .95), (.1, .55), (-.55, .8), (-.5, .2), (-.8, 0), (-.5, -.2), (-.55, -.8), (.1, -.55), (.7, -.95), (.5, -.3)] if five else [(1.2, 0), (.6, .42), (0, .55), (-.6, .38), (-1, 0), (-.6, -.38), (0, -.55), (.6, -.42)]
    at = lambda ox, oy: np.int32([[(x + ox + s * (u * ca - v * sa)) * 8, (y + oy + s * (u * sa + v * ca)) * 8] for u, v in P])
    cv2.fillPoly(d, [at(2.5, 3.5)], tuple(v * .34 for v in c), cv2.LINE_AA, 3); cv2.fillPoly(d, [at(0, 0)], c, cv2.LINE_AA, 3); bit(d, x - s * 1.5 * ca, y - s * 1.5 * sa, a, s * 2.4, 1, tuple(v * .66 for v in c))


class Video(Vacuum):
    STYLE, WHICH, LEFT, BG = 'sweeper', 'which sweeper finishes first?', 'patch', (26, 20, 24)

    def plan(self, r): super().plan(r); self.HOOK = 'same park. same speed.' if self.room == 'park' else 'same street. same speed.'

    def grounds(self, rh, rw, rng):
        R0 = self.room; yy, xx = np.mgrid[0:rh, 0:rw].astype(np.float32); L = lambda x0, y0, x1, y1, q: cv2.rectangle(c, (int(x0), int(y0)), (int(x1), int(y1)), q, -1)
        if R0 in ('avenue', 'corner'):
            c = grain(grain(tint(rh, rw, (78, 82, 96)), self.seed, .05, 18), self.seed + 1, .07, .8)
            if R0 == 'avenue': [L(238, q, 242, q + 26, (240, 236, 226)) for q in range(0, rh, 52)]
            else: L(0, 160, 236, 172, (150, 152, 160)); [L(20 + k * 30, 196, 36 + k * 30, 262, (236, 234, 228)) for k in range(6)]
        elif R0 == 'park':
            c = grain(tint(rh, rw, (196, 168, 126)), self.seed, .06, 1.2) * (1 + .05 * noise(rh, rw, 20, 4))[..., None]
        else:                                                                       # setts, each its own grey
            a, b = (30, 20) if R0 != 'plaza' else (40, 40); row = (yy // b).astype(int); u = xx + (row % 2) * a / 2; col = (u // a).astype(int); G = np.random.default_rng(self.seed).uniform(.84, 1.1, 997)
            base = {'market': (128, 118, 120), 'plaza': (170, 160, 150), 'cafe': (150, 112, 98)}[R0]; c = tint(rh, rw, base) * G[(row * 61 + col * 17) % 997][..., None]; g = np.minimum(np.minimum(u % a, a - u % a), np.minimum(yy % b, b - yy % b)); c = grain(c * (.62 + .38 * np.clip(g / 2.6, 0, 1))[..., None], 4)
        wet = np.clip(.5 + .5 * noise(rh, rw, 30, 11), 0, 1)[..., None]; self.cleaned = np.clip(c * (.9 + .1 * wet) + np.float32((16, 20, 30)) * wet, 0, 255).astype(np.uint8)
        d = np.ascontiguousarray(c * .5).astype(np.float32)
        for n, s0, s1, k in ((2300, 6, 9, .62), (1500, 8, 12, .82), (620, 10, 15, 1.0)):
            for x, y in spread(rng, n, rh, rw): q = rng.choice(LEAF); z = k * rng.uniform(.86, 1.08); leaf(d, x, y, rng.uniform(0, 6.3), rng.uniform(s0, s1), tuple(min(255, v * z) for v in q))
        self.dirty = np.clip(d, 0, 255).astype(np.uint8)

    def ground(self, j, m):
        rw, rh = self.wh; sh = cv2.warpAffine(1 - m[..., 0], np.float32([[1, 0, 4], [0, 1, 5]]), (rw, rh), borderMode=cv2.BORDER_REPLICATE)[..., None]; return self.dirty * (1 - m) + self.cleaned * m * (1 - .4 * sh * m)

    def piece(self, x, y, w, h, kind):
        A, O = self.rect, self.blob; mx, my = x + w / 2, y + h / 2; r = random.Random(int(x * 3 + y))
        def fallen(n, x0, y0, x1, y1):
            t = np.ascontiguousarray(self.furn[..., :3]); [leaf(t, r.randrange(int(x0), int(x1)), r.randrange(int(y0), int(y1)), r.uniform(0, 6.3), r.uniform(6, 9), r.choice(LEAF)) for _ in range(n)]; self.furn[..., :3] = t
        if kind == 'car':
            c = ((60, 120, 190), (214, 214, 220), (188, 58, 60), (66, 130, 110))[(int(x) // 100 + int(y) // 100) % 4]; im = Image.new('RGBA', (int(w) * 4, int(h) * 4)); D = ImageDraw.Draw(im); z = 4
            for q in ((0, 18), (w - 5, 18), (0, h - 38), (w - 5, h - 38)): D.rounded_rectangle([q[0] * z, q[1] * z, (q[0] + 5) * z, (q[1] + 20) * z], 6, fill=(22, 24, 30, 255))
            D.rounded_rectangle([3 * z, 0, (w - 3) * z, h * z - 1], 15 * z, fill=tuple(int(v * .8) for v in c) + (255,)); D.rounded_rectangle([5 * z, 2 * z, (w - 6) * z, (h - 3) * z], 14 * z, fill=c + (255,)); D.rounded_rectangle([10 * z, 26 * z, (w - 10) * z, (h - 15) * z], 9 * z, fill=(34, 44, 58, 255)); D.rounded_rectangle([12 * z, 42 * z, (w - 12) * z, (h - 30) * z], 7 * z, fill=tuple(min(255, int(v * 1.08)) for v in c) + (255,))
            for q in (9, w - 17): D.rounded_rectangle([q * z, 2 * z, (q + 8) * z, 7 * z], 8, fill=(255, 250, 220, 255)); D.rounded_rectangle([q * z, (h - 6) * z, (q + 8) * z, (h - 3) * z], 6, fill=(220, 40, 40, 255))
            s = np.asarray(im.resize((int(w), int(h)), Image.LANCZOS)).astype(np.float32); al = s[..., 3:] / 255; q = self.furn[int(y):int(y + h), int(x):int(x + w)]; q[..., :3] = q[..., :3] * (1 - al) + s[..., :3] * al; q[..., 3:] = np.maximum(q[..., 3:], al); fallen(4, x + 16, y + 44, x + w - 14, y + h - 32)
        elif kind == 'tree':
            for k in range(13): a = k * .483; O(mx + w * .33 * math.cos(a), my + h * .33 * math.sin(a), w * .18, h * .18, ((186, 66, 30), (206, 92, 32), (172, 54, 32))[k % 3])
            for k in range(9): a = k * .698; O(mx - 3 + w * .19 * math.cos(a), my - 4 + h * .19 * math.sin(a), w * .17, h * .17, ((232, 128, 40), (220, 108, 36), (240, 148, 48))[k % 3])
            for k in range(5): a = k * 1.257; O(mx - 7 + w * .08 * math.cos(a), my - 9 + h * .08 * math.sin(a), w * .1, h * .1, ((250, 180, 66), (244, 160, 54))[k % 2])
        elif kind == 'stall':
            A(x, y, x + w, y + h, (96, 66, 48)); a = int(x * 7 + y) // 80 % 3; C1 = ((214, 60, 56), (52, 128, 106), (60, 96, 170))[a]
            for k in range(8): A(x + k * w / 8, y, x + (k + 1) * w / 8, y + h * .62, C1 if k % 2 else (250, 244, 232)); O(x + (k + .5) * w / 8, y + h * .62, w / 16, 6, C1 if k % 2 else (250, 244, 232))
            for k in range(14): O(x + 9 + k * 8.6, y + h - 13 + (k % 2) * 5, 5, 5, ((232, 70, 50), (252, 176, 50), (120, 180, 70))[k * 5 % 3])
        elif kind == 'bench': [A(x, y + 5 + k * h / 4, x + w, y + (k + 1) * h / 4 + 1, ((156, 104, 64), (138, 90, 54))[k % 2]) for k in range(4)]; A(x + 12, y, x + 19, y + h, (54, 56, 64)); A(x + w - 19, y, x + w - 12, y + h, (54, 56, 64)); fallen(5, x + 20, y + 10, x + w - 20, y + h - 8)
        elif kind == 'statue':
            O(mx, my, w / 2, h / 2, (138, 132, 128)); O(mx, my, w / 2 - 6, h / 2 - 6, (196, 188, 178)); O(mx, my, w / 2 - 22, h / 2 - 21, (164, 156, 148)); A(mx - 27, my - 27, mx + 27, my + 27, (212, 206, 198)); A(mx - 22, my - 22, mx + 22, my + 22, (180, 174, 166))
            O(mx, my + 4, 17, 11, (74, 128, 112)); O(mx, my - 2, 8, 9, (104, 164, 144)); O(mx + 15, my - 8, 9, 4, (90, 146, 128), -40); fallen(7, x + 30, y + 24, x + w - 30, y + h - 20)
        elif kind == 'kiosk': A(x, y, x + w, y + h, (34, 74, 66)); A(x + 5, y + 5, x + w - 5, y + h - 13, (52, 104, 92)); A(x + 5, y + h - 11, x + w - 5, y + h - 3, (250, 214, 120)); O(mx, my - 5, 17, 17, (74, 134, 118)); O(mx, my - 5, 6, 6, (232, 190, 90))
        elif kind == 'block':
            A(x, y, x + w, y + h, (166, 160, 158)); A(x, y, x + w - 14, y + h - 14, (150, 82, 66)); A(x + 8, y, x + w - 22, y + h - 22, (96, 92, 98)); A(x + 26, y + 20, x + 66, y + 54, (168, 174, 184)); A(x + 32, y + 26, x + 60, y + 48, (70, 76, 88)); A(x + 104, y + 70, x + 150, y + 104, (126, 176, 206)); A(x + 126, y + 70, x + 129, y + 104, (236, 240, 244)); fallen(12, x + 12, y + 6, x + w - 34, y + h - 34)
        elif kind == 'awning':
            A(x, y, x + w, y + h, (118, 74, 60))
            for k in range(24): A(x + k * w / 24, y, x + (k + 1) * w / 24, y + h - 12, (190, 44, 54) if k % 2 else (252, 244, 234)); O(x + (k + .5) * w / 24, y + h - 12, w / 48, 8, (190, 44, 54) if k % 2 else (252, 244, 234))
        elif kind == 'parasol':
            for k in range(8): a = k * 45; cv2.ellipse(self.furn, (int(mx), int(my)), (int(w / 2), int(h / 2)), 0, a, a + 45, ((250, 244, 230) if k % 2 else (226, 96, 60)) + (1.0,), -1, cv2.LINE_AA)
            O(mx, my, 5, 5, (92, 64, 48)); fallen(3, x + 20, y + 20, x + w - 20, y + h - 20)

    def machine(self, col):
        s = self.canvas(); T = (22, 24, 30); dk = mix(col, (0, 0, 0), .42)
        for q in (-1, 1): self.bar(s, q * 17 - 4, -14, q * 17 + 4, 0, T, 2); self.bar(s, q * 17 - 4, 14, q * 17 + 4, 28, T, 2)
        self.bar(s, -16, -20, 16, 32, dk, 6); self.bar(s, -14, -20, 14, 29, col, 6); self.bar(s, -11, -16, 11, -7, (40, 54, 70), 3); self.bar(s, -10, 3, 10, 25, mix(col, (255, 255, 255), .3), 3); [self.bar(s, -8, 7 + k * 5, 8, 9 + k * 5, dk, 1) for k in range(4)]
        self.bar(s, -5, -4, 5, 0, (255, 176, 40), 1); return s

    def put(self, R, spr, x, y, h):
        """The two brushes turn in front of it, under the body."""
        t = self.now * .22; f = (math.cos(h), math.sin(h))
        for q in (-1, 1):
            cx, cy = x + 20 * f[0] - q * 17 * f[1], y + 20 * f[1] + q * 17 * f[0]; cv2.circle(R, (int(cx + 2), int(cy + 3)), 14, (30, 28, 30), -1, cv2.LINE_AA)
            for k in range(14): a = q * t + k * .449; cv2.line(R, (int(cx), int(cy)), (int(cx + 14 * math.cos(a)), int(cy + 14 * math.sin(a))), ((246, 214, 90), (206, 168, 60))[k % 2], 3, cv2.LINE_AA)
            cv2.circle(R, (int(cx), int(cy)), 5, (60, 64, 74), -1, cv2.LINE_AA)
        super().put(R, spr, x, y, h)

    def picture(self, i): self.now = i; return super().picture(i)


if __name__ == '__main__': main(Video)
