#!/usr/bin/env python3
"""Four pool robots, four ideas, the same green pool: which one finishes first? (@algorithm.races, style `poolbot`).

    python studio/poolbot_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,200,-10        (CQ_WINDOW="t0,t1")

The race, the count and the ending are vacuum_video.py's (really run, cell by cell; what was missed lights up at the end). Here the floor is
the bottom of a pool, seen through the water: algae over tile, and the light on the bottom moves the whole time, slowly.
Knobs: room (the pool, the subject), winner, lineup, palette."""
from vacuum_video import *
from vacuum_video import Video as Vacuum

TILE = {'lap': ((70, 178, 214), (62, 168, 206)), 'hotel': ((66, 196, 206), (84, 208, 214)), 'spa': ((74, 160, 210), (60, 146, 198)), 'slide': ((92, 204, 226), (74, 190, 216)), 'baths': ((52, 150, 176), (72, 170, 190)), 'bench': ((96, 190, 200), (80, 176, 190))}
LINE = (24, 70, 132)


class Video(Vacuum):
    STYLE, HOOK, WHICH, LEFT, BG = 'poolbot', 'same pool. same speed.', 'which robot finishes first?', 'patch', (8, 22, 32)

    def grounds(self, rh, rw, rng):
        a, b = TILE[self.room]; c = tiles(rh, rw, a, b, 20, self.seed, .86)
        if self.room == 'lap': [cv2.rectangle(c, p, q, LINE, -1) for x in (111, 351) for p, q in (((x, 60), (x + 18, rh - 60)), ((x - 22, 60), (x + 40, 74)), ((x - 22, rh - 74), (x + 40, rh - 60)))]
        elif self.room == 'slide': [cv2.circle(c, (330, 150), r, q, 9, cv2.LINE_AA) for r, q in ((74, (255, 214, 90)), (54, (255, 128, 110)), (34, (250, 250, 250)))]
        elif self.room == 'baths':
            for k in range(0, rw, 40): cv2.rectangle(c, (k, 212), (k + 19, 231), (238, 196, 96), -1); cv2.rectangle(c, (k + 20, 232), (k + 39, 251), (238, 196, 96), -1)
        else: cv2.rectangle(c, (30, 30), (rw - 30, rh - 30), LINE, 7); cv2.rectangle(c, (46, 46), (rw - 46, rh - 46), (240, 246, 248), 3)
        self.cleaned = np.clip(c * 1.06 + 6, 0, 255).astype(np.uint8); yy, xx = np.mgrid[0:rh, 0:rw].astype(np.float32)
        n = noise(rh, rw, 26, 5); f = noise(rh, rw, 5, 6); m = np.clip(.8 + .1 * n + .1 * f, .6, .96)[..., None]; g = np.float32((58, 104, 42)) * (1 + .16 * n + .16 * f + .1 * noise(rh, rw, 1.2, 8))[..., None]
        d = c * .6 * (1 - m) + g * m
        for x, y in spread(rng, 1700, rh, rw): bit(d, x, y, rng.uniform(0, 6.3), rng.randrange(5, 13), rng.choice([1, 2]), rng.choice([(38, 78, 30), (86, 136, 52), (112, 158, 60), (52, 92, 40)]))
        for x, y in spread(rng, 46, rh, rw):                                        # leaves that sank
            a = rng.uniform(0, 360); q = rng.choice([(176, 112, 44), (142, 78, 36), (196, 150, 58), (110, 66, 34)]); e = lambda u, v, w, t: cv2.ellipse(d, (int(x + u), int(y + v)), (11 + t, 6 + t // 2), a, 0, 360, w, -1, cv2.LINE_AA)
            e(3, 4, (30, 56, 26), 0); e(0, 0, q, 0); bit(d, x - 9 * math.cos(math.radians(a)), y - 9 * math.sin(math.radians(a)), math.radians(a), 20, 1, tuple(v * .6 for v in q))
        self.dirty = np.clip(d, 0, 255).astype(np.uint8); G = np.random.default_rng(9); self.net = []
        for k in range(2):                                                          # the light on the bottom: the seams between two drifting sets of ripples
            z = np.zeros((rh, rw), np.float32); z[G.integers(0, rh, 70), G.integers(0, rw, 70)] = 1; D = cv2.distanceTransform((np.tile(z, (3, 3)) == 0).astype(np.uint8), cv2.DIST_L2, 5)[rh:2 * rh, rw:2 * rw]; o = np.sort(self.near2(z, rh, rw), 2)
            self.net.append(cv2.GaussianBlur(np.clip(1 - (o[..., 1] - o[..., 0]) / 13, 0, 1) ** 2, (0, 0), 1.6))

    @staticmethod
    def near2(z, rh, rw):
        """How far each px is from the two nearest ripple middles; the pattern joins up at its edges, so that it can drift forever."""
        p = np.argwhere(z > 0).astype(np.float32); s = 3; yy, xx = np.mgrid[0:rh:s, 0:rw:s].astype(np.float32); d = []
        for y, x in p: a = np.abs(yy - y); b = np.abs(xx - x); d.append(np.hypot(np.minimum(a, rh - a), np.minimum(b, rw - b)))
        d = np.partition(np.stack(d, 2), 1, 2)[..., :2]; return np.dstack([cv2.resize(d[..., k], (rw, rh)) for k in (0, 1)])

    def picture(self, i): self.now = i; return super().picture(i)

    def ground(self, j, m):
        t = self.now; q = np.roll(self.net[0], (int(t * .5), int(t * .8)), (0, 1)) + np.roll(self.net[1], (int(-t * .7), int(t * .3)), (0, 1)); b = np.clip(q, 0, 1.4)[..., None]
        edge = np.clip(1 - np.abs(m - .5) * 2, 0, 1); return (self.dirty * (1 + .1 * b)) * (1 - m) + (self.cleaned * .9 + np.float32((58, 52, 46)) * b) * m - 40 * edge

    def piece(self, x, y, w, h, kind):
        A, O = self.rect, self.blob; mx, my = x + w / 2, y + h / 2; ST, SH = (226, 220, 208), (188, 182, 170)
        if kind == 'steps':
            for k in range(4): A(x, y + k * h / 4, x + w, y + (k + 1) * h / 4 - 3, tuple(v * (1 - .1 * k) for v in ST)); A(x, y + (k + 1) * h / 4 - 3, x + w, y + (k + 1) * h / 4, (60, 130, 170))
            A(mx - 3, y, mx + 3, y + h - 14, (244, 248, 250))
        elif kind == 'pillar': O(mx, my, w / 2, h / 2, SH); O(mx, my, w / 2 - 6, h / 2 - 6, ST); O(mx, my, w / 2 - 15, h / 2 - 15, (242, 238, 230)); O(mx - 5, my - 6, w / 5, h / 5, (252, 250, 246))
        elif kind == 'palm':
            O(mx, my, w / 2, h / 2, ST); O(mx, my, w / 2 - 9, h / 2 - 9, (118, 84, 58)); O(mx, my, w / 2 - 14, h / 2 - 14, (232, 206, 150))
            for k in range(9):
                a = k * .698 + .2
                for t in range(9): r = 8 + t * 7; O(mx + r * math.cos(a + t * .03), my + r * math.sin(a + t * .03), 11, 13 - t, ((46, 128, 72), (72, 160, 84))[k % 2], math.degrees(a))
                cv2.line(self.furn, (int(mx), int(my)), (int(mx + 62 * math.cos(a + .2)), int(my + 62 * math.sin(a + .2))), (150, 206, 120, 1.0), 2, cv2.LINE_AA)
            for k in range(3): O(mx + 9 * math.cos(k * 2.1), my + 9 * math.sin(k * 2.1), 7, 7, (120, 76, 44))
        elif kind == 'spa':
            A(x, y, x + w, y + h, SH); A(x + 7, y, x + w, y + h - 7, ST); O(mx + 6, my - 6, w / 2 - 24, h / 2 - 22, (52, 140, 190)); O(mx + 6, my - 6, w / 2 - 36, h / 2 - 34, (104, 196, 226)); r = random.Random(3)
            for _ in range(70): a = r.uniform(0, 6.3); q = math.sqrt(r.random()); O(mx + 6 + q * (w / 2 - 44) * math.cos(a), my - 6 + q * (h / 2 - 42) * math.sin(a), *[r.choice([3, 4, 6])] * 2, (236, 250, 254))
        elif kind == 'slide':
            A(x, y, x + w * .62, y + h, (246, 92, 104)); A(x + 12, y, x + w * .62 - 12, y + h - 10, (255, 140, 140)); O(x + w * .31, y + h - 10, w * .31, 14, (246, 92, 104))
            for k in range(6): A(x + 18, y + 14 + k * 30, x + w * .62 - 18, y + 20 + k * 30, (255, 178, 172))
            A(x + w * .62, y, x + w, y + h * .5, ST); [A(x + w * .66, y + 8 + k * 17, x + w - 6, y + 17 + k * 17, (120, 170, 196)) for k in range(5)]
        elif kind == 'ladder': A(x, y, x + w, y + h, ST); A(x + 14, y + 8, x + 20, y + h, (150, 162, 174)); A(x + w - 20, y + 8, x + w - 14, y + h, (150, 162, 174)); [A(x + 14, y + 20 + k * 20, x + w - 14, y + 27 + k * 20, (206, 214, 222)) for k in range(4)]
        elif kind == 'ledge':
            A(x, y, x + w, y + h, SH); A(x + 5, y + 5, x + w - 5, y + h - 7, ST)
            for k in range(int(w // 60)): O(x + 32 + k * 60, my, 6, 6, (120, 170, 196)); O(x + 32 + k * 60, my, 3, 3, (250, 252, 255))

    def machine(self, col):
        s = self.canvas(); T = (24, 28, 36); dk = mix(col, (0, 0, 0), .4)
        for q in (-1, 1): self.bar(s, q * 25 - 6, -26, q * 25 + 6, 27, T, 6); [self.bar(s, q * 25 - 5, -22 + k * 10, q * 25 + 5, -19 + k * 10, (70, 76, 90), 1) for k in range(5)]
        self.bar(s, -27, -33, 27, -24, (240, 244, 248), 4); self.bar(s, -19, -25, 19, 27, dk, 9); self.bar(s, -17, -25, 17, 23, col, 9); self.bar(s, -10, -6, 10, 16, (28, 40, 54), 6); self.bar(s, -7, -3, 7, 6, (110, 206, 236), 4)
        for q in (-1, 1): self.dot(s, q * 9, -17, 3.4, (255, 252, 220))
        return s

    def over_ground(self, R, j, x, y, h):
        """What it stirs up, and bubbles behind it."""
        t = self.now
        for k in range(9):
            q = ((t * .9 + k * 7) % 40); a = h + math.pi + .7 * math.sin(k * 2.4); r = 22 + q; cv2.circle(R, (int(x + r * math.cos(a)), int(y + r * math.sin(a))), int(2 + (k % 3) + q / 14), (208, 240, 246), 1, cv2.LINE_AA)


if __name__ == '__main__': main(Video)
