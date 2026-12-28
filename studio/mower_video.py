#!/usr/bin/env python3
"""Four mowers, four ideas, the same long grass: which one finishes first? (@algorithm.races, style `mower`).

    python studio/mower_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,200,-10        (CQ_WINDOW="t0,t1")

The race, the count and the ending are vacuum_video.py's (really run, cell by cell; what was missed lights up at the end). Here the floor is
a lawn, and what a mower leaves behind is its stripe: grass laid away from you is light, grass laid towards you is dark, so the picture on the
lawn at the end is the plan itself. Knobs: room (the garden, the subject), winner, lineup, palette."""
from vacuum_video import *
from vacuum_video import Video as Vacuum


class Video(Vacuum):
    STYLE, HOOK, WHICH, LEFT, BG = 'mower', 'same lawn. same speed.', 'which mower finishes first?', 'patch', (12, 22, 20)

    def grounds(self, rh, rw, rng):
        g = np.random.default_rng(self.seed); n = noise(rh, rw, 22, 5)[..., None]; fine = noise(rh, rw, 1.0, 6)[..., None]
        short = tint(rh, rw, (112, 176, 74)) * (1 + .03 * n + .055 * fine); self.cleaned = np.clip(short, 0, 255).astype(np.uint8)
        d = tint(rh, rw, (44, 84, 34)) * (1 + .1 * n)
        for x, y in spread(rng, 6500, rh, rw):                                     # blades, the dark ones first underneath
            a = -math.pi / 2 + rng.gauss(0, .75); c = rng.choice([(36, 72, 30), (58, 108, 42), (76, 132, 52), (98, 152, 62), (134, 172, 84)]); bit(d, x, y + 5, a, rng.randrange(8, 17), rng.choice([1, 2, 2]), c)
        for x, y in spread(rng, 170, rh, rw):                                      # dandelions, clocks and daisies
            k = rng.random(); cv2.circle(d, (x + 2, y + 3), 6, (30, 58, 28), -1, cv2.LINE_AA)
            if k < .45: cv2.circle(d, (x, y), 5, (255, 206, 44), -1, cv2.LINE_AA); cv2.circle(d, (x, y), 2, (240, 160, 30), -1, cv2.LINE_AA)
            elif k < .7: cv2.circle(d, (x, y), 6, (222, 230, 222), 1, cv2.LINE_AA); cv2.circle(d, (x, y), 3, (240, 244, 238), -1, cv2.LINE_AA)
            else:
                for q in range(6): cv2.circle(d, (int(x + 4 * math.cos(q * 1.05)), int(y + 4 * math.sin(q * 1.05))), 2, (250, 250, 250), -1, cv2.LINE_AA)
                cv2.circle(d, (x, y), 2, (255, 200, 50), -1, cv2.LINE_AA)
        self.dirty = np.clip(d, 0, 255).astype(np.uint8)

    def ground(self, j, m):
        rw, rh = self.wh; w = np.clip(cv2.resize(self.way[j], (rw, rh), interpolation=cv2.INTER_LINEAR) * 2.5, -1, 1)[..., None]; short = self.cleaned * (1 + .17 * w)
        edge = np.clip(1 - np.abs(m - .5) * 2, 0, 1) * .35; sh = cv2.warpAffine(1 - m[..., 0], np.float32([[1, 0, 4], [0, 1, 5]]), (rw, rh), borderMode=cv2.BORDER_REPLICATE)[..., None]     # long grass stands over the cut
        return self.dirty * (1 - m) + short * m * (1 - .38 * sh * m) * (1 - edge)

    def piece(self, x, y, w, h, kind):
        A, O = self.rect, self.blob; mx, my = x + w / 2, y + h / 2
        if kind == 'tree':
            for k in range(11): a = k * .571; O(mx + w * .27 * math.cos(a), my + h * .27 * math.sin(a), w * .25, h * .25, ((46, 104, 58), (60, 124, 66), (52, 112, 60))[k % 3])
            for k in range(7): a = k * .9; O(mx - 5 + w * .15 * math.cos(a), my - 6 + h * .15 * math.sin(a), w * .15, h * .15, ((84, 152, 80), (72, 138, 72))[k % 2])
            for k in range(5): O(mx + w * .28 * math.cos(k * 1.3 + 1), my + h * .28 * math.sin(k * 1.3 + 1), 4, 4, (228, 62, 48))
        elif kind == 'pond':
            O(mx, my, w / 2, h / 2, (150, 148, 142))
            for k in range(16): a = k * .3927; O(mx + (w / 2 - 6) * math.cos(a), my + (h / 2 - 6) * math.sin(a), 9, 8, ((176, 174, 168), (134, 132, 128))[k % 2])
            O(mx, my, w / 2 - 13, h / 2 - 13, (48, 124, 150)); O(mx - 8, my - 9, w / 2 - 28, h / 2 - 32, (74, 154, 176)); O(mx + 14, my + 14, 9, 7, (92, 168, 92)); O(mx - 14, my + 8, 7, 6, (92, 168, 92)); O(mx + 16, my - 12, 9, 3, (255, 140, 60), 30)
        elif kind == 'pool':
            A(x, y, x + w, y + h, (226, 220, 206)); A(x + 9, y + 9, x + w - 9, y + h - 9, (54, 176, 214))
            for k in range(5): self.blob(x + 30 + k * 30, y + 34 + (k * 37) % (h - 66), 17, 4, (130, 216, 238), -12)
            O(x + w - 38, y + 36, 15, 15, (255, 110, 120)); O(x + w - 38, y + 36, 7, 7, (54, 176, 214))
        elif kind == 'deck':
            for k in range(int(h // 14)): A(x, y + k * 14, x + w, y + k * 14 + 12, ((164, 122, 84), (150, 110, 74))[k % 2])
            A(x + 16, y + 18, x + 40, y + h - 24, (250, 250, 250)); A(x + 50, y + 18, x + 74, y + h - 24, (250, 250, 250)); A(x + 20, y + 24, x + 36, y + 44, (255, 150, 90)); A(x + 54, y + 24, x + 70, y + 44, (90, 190, 220))
        elif kind in ('shed', 'house'):
            c = (150, 82, 62) if kind == 'house' else (120, 104, 96); A(x, y, x + w, y + h, c)
            for k in range(1, int(h // 10)): A(x, y + k * 10, x + w, y + k * 10 + 2, tuple(v * .82 for v in c))
            A(x, my - 3, x + w, my + 3, tuple(min(255, v * 1.3) for v in c))
            if kind == 'house': A(x + 40, y + 18, x + 66, y + 44, (96, 88, 88)); A(x + 45, y + 23, x + 61, y + 39, (40, 38, 42)); A(x + w - 90, y + h - 50, x + w - 50, y + h - 22, (150, 200, 220))
        elif kind == 'sand':
            A(x, y, x + w, y + h, (146, 104, 64)); A(x + 8, y + 8, x + w - 8, y + h - 8, (232, 206, 150)); O(x + 46, y + 48, 15, 15, (220, 60, 60)); O(x + 46, y + 48, 10, 10, (190, 40, 46)); O(x + 108, y + 72, 22, 18, (214, 186, 130)); O(x + 104, y + 66, 13, 10, (240, 216, 164)); A(x + 84, y + 28, x + 118, y + 36, (60, 140, 230))
        elif kind == 'trampoline': O(mx, my, w / 2, h / 2, (60, 120, 210)); O(mx, my, w / 2 - 11, h / 2 - 11, (30, 32, 40)); O(mx, my, 10, 8, (58, 62, 76))
        elif kind == 'flowers':
            A(x, y, x + w, y + h, (92, 64, 48))
            for k in range(int(h // 11) * 6): px, py = x + 8 + (k % 6) * (w - 14) / 5.2, y + 8 + (k // 6) * 11; O(px, py, 7, 6, (62, 116, 58)); O(px + (k * 7) % 5 - 2, py - 2, 4.5, 4.5, ((236, 84, 130), (255, 214, 80), (240, 240, 250), (168, 110, 230))[(k * 5 + k // 6) % 4])
        elif kind == 'tent': A(x, y, x + w, y + h, (236, 140, 52)); A(x, y, x + w, my, (250, 168, 76)); A(x, my - 2, x + w, my + 2, (180, 96, 34)); cv2.fillPoly(self.furn, [np.int32([[x + w, my - 34], [x + w, my + 34], [x + w - 44, my]])], (60, 44, 40, 1.0), cv2.LINE_AA)

    def machine(self, col):
        s = self.canvas(); dk = mix(col, (0, 0, 0), .4); T = (26, 26, 30)
        self.bar(s, -31, -4, 31, 13, (52, 54, 60), 7); self.bar(s, -28, -1, 28, 10, (84, 88, 96), 5)                    # the deck, as wide as what it cuts
        for q in (-1, 1): self.bar(s, q * 20 - 6, 11, q * 20 + 6, 32, T, 4); self.bar(s, q * 17 - 4, -30, q * 17 + 4, -17, T, 3)
        self.bar(s, -14, -33, 14, 2, dk, 7); self.bar(s, -11, -33, 11, 0, col, 6); self.bar(s, -2, -28, 2, -6, mix(col, (255, 255, 255), .55), 2)
        for q in (-1, 1): self.dot(s, q * 7, -30, 2.6, (255, 250, 210))
        self.bar(s, -15, 6, 15, 31, col, 6); self.bar(s, -10, 9, 10, 27, (30, 30, 36), 5); self.bar(s, -10, 21, 10, 27, (62, 62, 72), 3); self.dot(s, 0, 4, 6, (20, 20, 24)); self.dot(s, 0, 4, 3.6, dk); return s

    def over_ground(self, R, j, x, y, h):
        r = random.Random(int(x * 7 + y * 13) + j)                                  # clippings off the side of the deck
        for _ in range(9): a = h + math.pi / 2 + r.gauss(0, .45); q = r.uniform(26, 50); cv2.circle(R, (int(x + q * math.cos(a)), int(y + q * math.sin(a))), r.choice([1, 2, 2]), (150, 204, 92), -1, cv2.LINE_AA)


if __name__ == '__main__': main(Video)
