#!/usr/bin/env python3
"""One ball, a tower of glass floors, one floor broken on every hit of the song; will it get through the last one?
(@physics.bounce.lab, style `smash`).

    python studio/smash_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/smash_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

The page's winners (rings, the ball that lands on every hit) with the wait made into one thing: a count of floors going down
to one thick gold floor. The physics is solved backwards: the ball leaves each broken floor at the same slow speed and falls
under one gravity, so the time between two hits of the song says how far down the next floor has to be (d = v t + g t^2 / 2).
Every floor is therefore where the song put it. The gold floor takes three hits, a bar's beats, and gives on a bar line.
Knobs: palette (the subject), hits (kick, both)."""
from onewait import *

PALS = {'neon': [(255, 60, 120), (255, 170, 40), (90, 255, 140), (60, 190, 255), (170, 100, 255)], 'ice': [(120, 220, 255), (90, 160, 255), (190, 240, 255), (120, 130, 255), (160, 255, 240)],
        'ember': [(255, 90, 40), (255, 160, 50), (255, 214, 90), (255, 70, 90), (255, 120, 140)], 'lime': [(190, 255, 70), (80, 255, 170), (255, 240, 80), (60, 220, 255), (130, 255, 110)]}
G, V0, BALL = 5200.0, 330.0, 46.0; GOLD = (255, 206, 84); BX = (150, 930)


class Video(Base):
    STYLE, SECS = 'smash', (11, 16)

    def plan(self, r):
        self.pal = K.pick('palette', sorted(PALS), r); self.which = K.pick('hits', ['kick', 'both'], r)
        self.n = min(self.n, self.land + 42); self.t1 = self.t0 + self.n / FPS                          # through, and round again
        beats = [b for b in self.B if b <= self.land]; last3 = beats[-3:]                             # the gold floor: two knocks, then through on the bar line
        H_ = sorted(set(int(k) for k in (self.a['kicks'] if self.which == 'kick' else self.a['onsets']) if 8 < k < last3[0] - 8))
        t = []
        for k in H_:                                                                                  # hits at least 6 frames apart, and never more than a beat without one
            if not t or k - t[-1] >= 6: t.append(k)
        gap = max(10, int(round(self.a['spb'] * FPS))); allb = [b for b in beats if 8 < b < last3[0] - 8]
        for b in allb:
            if min([abs(b - x) for x in t] or [999]) > gap * .45: t.append(b)
        t = sorted(t); self.hits = t; self.gold = last3
        if len(t) < 9: print('not rendered: %d hits' % len(t)); sys.exit(3)
        fall = lambda f: V0 * f / FPS + G * (f / FPS) ** 2 / 2
        self.y = [fall(t[0] + 9)]; pre = [-9] + t                                                      # frame 0: the ball is already dropping
        for a, b in zip(t, t[1:] + [last3[0]]): self.y.append(self.y[-1] + fall(b - a))
        self.t = pre; self.floors = self.y[:-1]; self.gy = self.y[-1]; q = random.Random(self.seed + 3); self.shards = []
        for k, y in enumerate(self.floors + [self.gy]):
            g = k == len(self.floors); n = 40 if g else 22; xs = sorted([BX[0]] + [q.uniform(*BX) for _ in range(n)] + [BX[1]]); S = []
            for x0, x1 in zip(xs, xs[1:]):
                th = 40 if g else 17; cut = q.uniform(.2, .8) * th; c = (x0 + x1) / 2; near = math.exp(-abs(c - 540) / 170)
                for pts in ([(x0, 0), (x1, 0), (x0, cut)], [(x1, 0), (x1, th), (x0, th), (x0, cut)]):
                    m = np.mean(pts, axis=0); S.append((np.array(pts) - m, (m[0], y + m[1]), ((c - 540) * q.uniform(.6, 2.2) + q.gauss(0, 60), -q.uniform(60, 760) * near + q.uniform(0, 160)), q.gauss(0, 7), q.uniform(.5, 1)))
            self.shards.append(S)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); self.vig = (1 - .5 * np.clip(np.hypot((xx - 540) / 760, (yy - 880) / 1250), 0, 1) ** 2)[..., None]
        self.facts = dict(floors=len(self.floors) + 1, gravity_px=G); self.rewind()

    def ball(self, i):
        """The ball's centre in the tower, and how fast it falls."""
        g0, g1, g2 = self.gold; top = self.gy - BALL
        if i <= g0:
            k = max(j for j, f in enumerate(self.t) if f <= i); d = (i - self.t[k]) / FPS; y = (self.y[k - 1] if k else 0) - BALL + V0 * d + G * d * d / 2; return min(y, top), V0 + G * d
        if i < g2:                                                                                     # it bounces off the gold floor, twice
            a, b = (g0, g1) if i < g1 else (g1, g2); T = (b - a) / FPS; d = (i - a) / FPS; v = G * T / 2; return top - (v * d - G * d * d / 2), abs(v - G * d)
        d = (i - g2) / FPS; return top + V0 * d + G * d * d / 2, V0 + G * d

    def rewind(self): self.cam = None; self.j = -1

    def camera(self, i):
        if self.cam is None: self.cam = self.ball(0)[0]; self.j = 0
        while self.j < i:
            self.j += 1; y, v = self.ball(min(self.j, self.gold[2] + 7)); tgt = min(y + .06 * v, self.gy + 60); self.cam += (tgt - self.cam) * .2; self.cam = max(self.cam, y - 560)
        return self.cam

    def picture(self, i):
        i0 = i; by, v = self.ball(i); cam = self.camera(i); C = PALS[self.pal]; g0, g1, g2 = self.gold; left = sum(1 for h in self.hits if h > i) + (1 if i < g2 else 0)
        k0 = sum(1 for h in self.hits if h <= i); col = GOLD if left <= 1 else C[k0 % 5]; o = np.zeros((H, W, 3), np.float32)
        o[:] = np.array(col, np.float32) * .045 + 5; Y = lambda y: y - cam + 860; P = lambda q: np.round(np.asarray(q, np.float64) * 16).astype(np.int32)
        for e in range(-2, 22):                                                                         # the shaft: rungs passing by, so the fall reads
            yy = (-(cam * 1.0) % 120) + 120 * (e - 1)
            for x in BX: cv2.line(o, (x - 14, int(yy)), (x + 14, int(yy)), tuple(c * .28 for c in col), 3)
        for x in BX: cv2.line(o, (x, 0), (x, H), tuple(c * .5 for c in col), 4)
        for k, y in enumerate(self.floors):
            yy = Y(y); c = C[k % 5]
            if k >= k0 and -40 < yy < H + 40:
                f = 1 - .5 * min(1, (k - k0) / 5); cv2.rectangle(o, (BX[0], int(yy)), (BX[1], int(yy + 17)), tuple(q * .5 * f for q in c), -1); cv2.line(o, (BX[0], int(yy)), (BX[1], int(yy)), tuple(q * f for q in c), 5)
        gy = Y(self.gy); hitn = (i >= g0) + (i >= g1)
        if i < g2 and gy < H + 60:
            sh = 5 * math.exp(-(i - (g1 if i >= g1 else g0)) / 4) if i >= g0 else 0; cv2.rectangle(o, (BX[0], int(gy + sh)), (BX[1], int(gy + sh + 40)), tuple(q * .62 for q in GOLD), -1); cv2.line(o, (BX[0], int(gy + sh)), (BX[1], int(gy + sh)), GOLD, 7)
            q = random.Random(self.seed + 8)
            for c in range(9 * hitn):                                                                   # cracks, from where it landed
                x, y, a = 540.0, gy + sh, q.uniform(.15, math.pi - .15); a = q.choice([q.uniform(0, .35), q.uniform(math.pi - .35, math.pi)]) if c % 3 else a
                for _ in range(q.randrange(3, 9)):
                    x1, y1 = x + 34 * math.cos(a), min(gy + sh + 40, max(gy + sh, y + 34 * math.sin(a))); cv2.line(o, (int(x), int(y)), (int(x1), int(y1)), (20, 12, 4), 4, cv2.LINE_AA); x, y = x1, y1; a += q.gauss(0, .5)
        for k, S in enumerate(self.shards):                                                             # what is broken keeps falling, slower than the ball
            h = self.hits[k] if k < len(self.hits) else g2; d = (i - h) / FPS
            if not 0 <= d < 1.3: continue
            c = GOLD if k == len(self.floors) else C[k % 5]; fa = max(0, 1 - d / 1.3)
            for pts, m, vel, w, b in S:
                x, y = m[0] + vel[0] * d, Y(m[1] + vel[1] * d + 1500 * d * d)
                if not -60 < y < H + 60: continue
                a = w * d; R_ = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]); cv2.fillPoly(o, [P(pts @ R_ * 1.05 + (x, y))], tuple(q_ * b * fa for q_ in c), cv2.LINE_AA, 4)
        for j in range(9, 0, -1):                                                                        # its trail
            if i - j * .7 >= -8: yb = Y(self.ball(max(-8, i - j * .7))[0]) if i - j * .7 > -9 else 0; cv2.circle(o, (540, int(yb)), int(BALL * (1 - j * .07)), tuple(c * .1 * (10 - j) * .55 for c in col), -1, cv2.LINE_AA)
        sq = min(.16, v / 16000); hitd = min([i - h for h in self.hits + self.gold if h <= i] or [99]); sq -= .2 * math.exp(-hitd / 2.2) if hitd < 8 else 0
        cv2.ellipse(o, (540 * 16, int(Y(by) * 16)), (int(BALL * (1 - sq) * 16), int(BALL * (1 + sq) * 16)), 0, 0, 360, (255, 255, 255), -1, cv2.LINE_AA, 4)
        if hitd < 9: cv2.circle(o, (540, int(Y(by) + BALL)), int(50 + 34 * hitd), tuple(c * (1 - hitd / 9) for c in col), 5, cv2.LINE_AA)
        s = cv2.resize(o, (W // 4, H // 4), interpolation=cv2.INTER_AREA); s = cv2.GaussianBlur(s, (0, 0), 5) * .55 + cv2.GaussianBlur(s, (0, 0), 16) * .5
        o = np.clip((o + cv2.resize(s, (W, H))) * self.vig, 0, 255).astype(np.uint8)
        big = 'THROUGH' if i >= g2 else str(left); pop = int(30 * math.exp(-hitd / 3)) if i >= self.hits[0] else 0
        o = (o * self.dim()).astype(np.uint8)
        return self.type(o, [('one floor for every hit.\ncan it break the gold one?', BODY, 54, (255, 255, 255), W / 2, 310, 3), (big, HEAD, 150 + pop, GOLD if left <= 1 else (255, 255, 255), W / 2, 1340, 4), ('' if i >= g2 else 'floor left' if left == 1 else 'floors left', BODY, 44, (225, 225, 230), W / 2, 1430, 3)], cy=1500)

    def dim(self):
        if not hasattr(self, '_d'): y = np.arange(H, dtype=np.float32); self._d = (1 - .6 * np.exp(-((y - 310) / 110) ** 4) - .45 * np.exp(-((y - 1385) / 130) ** 4))[:, None, None]
        return self._d


if __name__ == '__main__': main(Video)
