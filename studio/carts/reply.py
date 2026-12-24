"""REPLY ALL: an amber war-room screen (540 x 960, one colour, scan lines). A tower of 20 floors by 15 desks; every figure is somebody at work.
One email goes to everybody. Each one that lands can make its reader answer, to everybody. It is a real chain reaction: who answers, and when,
follows from who was hit. The count is arithmetic: every answer is one email for each of the other 299. Then the server gives up, and it is
quiet, until somebody asks if there is still cake."""
import math, random
import numpy as np, cv2
from . import kit
from .kit import clamp, ease, ell, lerp, line, pulse, rect, text

W, H = 540, 960
BG, LOW, MID, HOT, PEAK = (18, 11, 2), (74, 42, 4), (168, 96, 8), (255, 168, 24), (255, 232, 160)
COLS, ROWS, X0, Y0, DX, DY = 15, 20, 54, 258, 29, 29; N = COLS * ROWS
KAREN, LATE = 6 * COLS + 5, 10 * COLS + 10
FACE = 'JetBrainsMono-Bold.ttf'
SAID = [(6, 'PLEASE REMOVE ME FROM THIS'), (8.6, 'ME TOO'), (11, 'STOP REPLYING ALL'), (14, 'WHO IS THIS?'), (16.4, 'UNSUBSCRIBE'), (18.6, 'EVERYONE STOP REPLYING ALL'), (21.4, 'I AM ON VACATION'), (23.6, 'THIS IS THE CEO. STOP.'), (26, 'OK'), (27, 'THANKS'), (28, 'OK THANKS')]
DEAD, WAKE = 29.6, 35.


class Game:
    W, H, TICKS, FADE = W, H, 40, 8
    CAPTION = 'one reply all, 300 desks'
    SFX = [('pick', 1.6, .8), ('win', 0, .4)] + [('ring', b, .35) for b, _ in SAID] + [('key', b / 4, .3) for b in range(24, 118)] + [('crash', DEAD, 1.), ('lose', 31, .7), ('pick', WAKE, .8), ('no', 37, .9)]

    def __init__(self, clock, seed, credit):
        self.credit = credit; r = random.Random(seed + 3); self.at = np.array([(X0 + (k % COLS) * DX + 13, Y0 + (k // COLS) * DY + 9) for k in range(N)], float); self.r = r
        # who answers when: few at first, then everyone who has had enough (more letters in the box, more likely)
        self.sent = [(2., KAREN)]; done = {KAREN}
        for q in range(24, 118):
            b = q / 4; want = 1 if b < 12 and q % 5 == 0 else 0 if b < 12 else int(1 + ((b - 12) / 5.) ** 2.1)
            for _ in range(want):
                k = r.randrange(N)
                if k not in done and len(done) < N - 12: done.add(k); self.sent.append((b + r.random() * .24, k))
        self.when = np.full(N, 99.); [self.when.__setitem__(k, t) for t, k in self.sent]
        self.rays = [(t, k, [r.randrange(N) for _ in range(46 if j == 0 else 14 if j < 9 else 5)], r.uniform(.8, 1.3)) for j, (t, k) in enumerate(self.sent)]
        self.scan = np.ones((H, W, 1), np.float32); self.scan[::3] = .62

    def arcs(self, c, b, t, k, to, life, col):
        """Letters in flight: every one a rising curve with a bright head."""
        u = (b - t) / life
        if not 0 <= u < 1.25: return
        x0, y0 = self.at[k]
        for j in to:
            x1, y1 = self.at[j]; h = 50 + .35 * abs(x1 - x0) + .12 * abs(y1 - y0); f = lambda q: (lerp(x0, x1, q), lerp(y0, y1, q) - 4 * h * q * (1 - q)); a, z = max(0, u - .22), min(1, u)
            if a < z: line(c, [f(lerp(a, z, q / 6)) for q in range(7)], col); p = f(z); u < 1 and rect(c, p[0] - 1, p[1] - 1, 3, 3, PEAK)
            if 1 <= u: ell(c, x1, y1, 3 + 26 * (u - 1), 3 + 26 * (u - 1), BG, MID)

    def draw(self, b, i):
        c = kit.canvas(W, H, BG); dark = b >= DEAD; back = ease((b - 37.6) / 1.6) if b > 37 else 0; hit = min([b - t for t, _ in self.sent if t <= b] or [9])
        # the tower
        rect(c, X0 - 16, Y0 - 18, COLS * DX + 28, 3, MID); [rect(c, x, Y0 - 18, 3, ROWS * DY + 26, MID) for x in (X0 - 16, X0 + COLS * DX + 9)]
        for f in range(ROWS + 1): rect(c, X0 - 13, Y0 + f * DY - 2, COLS * DX + 22, 1, LOW)
        line(c, [(X0 + 200, Y0 - 18), (X0 + 200, Y0 - 58)], MID, 3); ell(c, X0 + 200, Y0 - 60, 4, 4, HOT if int(b) % 2 else MID)
        y = Y0 + ROWS * DY + 8; rect(c, 0, y, W, 4, MID); rect(c, 236, y - 4, 64, 4, HOT); [rect(c, x, y + 12 + 14 * q, 46, 2, LOW) for q in range(6) for x in range(-30 + (q % 2) * 40, W, 80)]
        load = sum(1 for t, _ in self.sent if t <= b)
        for k, (x, y) in enumerate(self.at):
            t = self.when[k]; on = b >= t and not dark; seen = b > 3.4 and not dark; n = b - t
            if dark: q = (1 - clamp((b - DEAD) * 1.2 - (19 - k // COLS) * .036)); lit = q > 0 and t < 90; col = MID if lit else LOW
            else: col = PEAK if on and n < .5 else HOT if on else MID if seen else LOW
            if k == KAREN and (b < DEAD): col = PEAK
            if k == LATE and b > WAKE - 1.6: col = PEAK if int(b * 4) % 2 or b > WAKE else HOT
            up = 2 if on and int(b * 4 + k) % 2 else 0; ell(c, x, y - 1 - up, 5, 5, col); rect(c, x - 7, y + 5 - up, 15, 8, col); rect(c, x - 11, y + 14, 23, 3, col); (on and n < 4 and int(b * 4 + k) % 2 and [line(c, [(x + s * 7, y + 6 - up), (x + s * 12, y - 4 - up)], col, 2) for s in (-1, 1)])
        for t, k, to, life in self.rays:
            if t <= b < t + 1.8 and not (dark and b > DEAD + .5): self.arcs(c, b, t, k, to, life, HOT if load < 30 or k % 2 else MID)
        if b > WAKE: self.arcs(c, b, WAKE + .3, LATE, range(3, N, 6), 1.7, HOT)
        k = KAREN if b < 6 else LATE if b > WAKE - 1.6 else None
        if k is not None: x, y = self.at[k]; r = 20 + 8 * pulse(b); [line(c, [(x + sx * r, y + sy * (r - 8)), (x + sx * r, y + sy * r), (x + sx * (r - 8), y + sy * r)], PEAK, 2) for sx in (-1, 1) for sy in (-1, 1)]
        g = c.astype(np.float32); s = cv2.GaussianBlur(cv2.resize(c, (W // 3, H // 3), interpolation=cv2.INTER_AREA), (0, 0), 3); g += cv2.resize(s, (W, H)).astype(np.float32) * (.75 + .25 * (hit < .2)); c = np.minimum(g * self.scan, 255).astype(np.uint8)
        self.words(c, b, load); return c

    def words(self, c, b, load):
        if DEAD < b < DEAD + .35: c[:] = np.maximum(c, 40)
        rect(c, 0, 0, W, 226, BG); rect(c, 0, 226, W, 3, MID); t = lambda s, x, y, z, col, al='l': text(c, s, x, y, col, z, al, FACE)
        count = 0 if b < 2.6 else sum(min(N - 1, int((b - q) * (N - 1) / 1.1)) for q, _ in self.sent if q <= b) if b < DEAD else 0 if b < WAKE + .5 else int((b - WAKE - .5) * 260) if b < WAKE + 2.6 else N - 1
        if b < 2.8 or b > 38.4: t('REPLY ALL', 248, 134, 78, HOT, 'c')
        elif DEAD <= b < WAKE: t('SERVER DOWN' if b < 32 else 'QUIET', 248, 140, 58, HOT if int(b * 2) % 2 or b > 32 else MID, 'c')
        else: t('NEW EMAILS', 32, 122, 28, MID); t(format(count, ','), 32, 152, 54, PEAK if load > 60 else HOT)
        t(self.credit, 32, 207, 15, MID)
        s, who = None, None
        if b < 6: s, who = 'THERE IS CAKE', 'TO: EVERYONE'
        elif b < DEAD: s = [q for q in SAID if q[0] <= b][-1][1]; who = 'REPLY ALL'
        elif b >= WAKE: s, who = 'IS THERE STILL CAKE?', 'TO: EVERYONE'
        if s and b < 38.4 or b < 6:
            parts = [s] if len(s) < 16 else [s[:s.rfind(' ', 0, 17)], s[s.rfind(' ', 0, 17) + 1:]]; h = 48 + 44 * len(parts); y = 734 - h - 2; rect(c, 30, y, 440, h, HOT); rect(c, 34, y + 4, 432, h - 8, BG); rect(c, 34, y + 4, 432, 28, HOT); t(who, 44, y + 8, 22, BG)
            for j, p in enumerate(parts): t(p, 48, y + 42 + 42 * j, 42 if len(p) < 17 else 38, PEAK)
