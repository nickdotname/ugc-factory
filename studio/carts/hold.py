"""PLEASE HOLD: a pinball table from above, cream and red like the electric ones of the 1960s (540 x 960, the table is taller and scrolls).
You are the ball and you are on the phone. Three telephones for bumpers, a cup that holds you, a queue that counts down on score reels, and at
the top of the table a human being. Between two hits the ball really falls: its throw is worked out so that it lands on the beat."""
import math, random
import numpy as np, cv2
from . import kit
from .kit import bayer, clamp, ease, ell, lerp, line, person, poly, pulse, rect, text

W, H, TH = 540, 960, 1500
CREAM, CREAM2, RED, DARK, INK, GOLD, LIT, TEAL, STEEL = (250, 238, 208), (238, 220, 180), (212, 46, 40), (148, 26, 30), (42, 26, 28), (232, 168, 56), (255, 226, 96), (36, 128, 124), (196, 204, 210)
A, B, C = (150, 600), (380, 566), (262, 760); R = 50; HUMAN = (268, 356); CUP = (72, 905); LF, RF = (160, 1290), (362, 1290); G = 300.       # px a beat, a beat
LANE = 507
NAMES = {A: 'BILLING', B: 'SALES', C: 'OTHER'}
# where the ball is on which beat, and what it hits there
PATH = [(0, A, 'a'), (1, B, 'b'), (2, C, 'c'), (3, A, 'a'), (4, B, 'b'), (5, (452, 905), 'wall'), (6, (218, 1304), 'lf'), (7, (452, 850), 'wall'), (8, C, 'c'), (8.5, A, 'a'), (9, B, 'b'), (9.5, C, 'c'), (10, B, 'b'), (10.5, A, 'a'), (11, C, 'c'), (12, (306, 1304), 'rf'),
        (13.5, CUP, 'cup'), (17.5, CUP, 'out'), (18.5, C, 'c'), (19, A, 'a'), (19.5, B, 'b'), (20, C, 'c'), (21.2, (216, 1304), 'lf'), (22, B, 'b'), (22.5, A, 'a'), (24, HUMAN, 'human'), (29, HUMAN, 'drop'), (31.5, (262, 1460), 'gone')]
HITS = [t for t, p, k in PATH if k in 'abc']
SAY = [(0, 'PRESS 1'), (1, 'PRESS 2'), (2, 'PRESS 3'), (3, 'PRESS 1'), (4, 'SORRY, PRESS 2'), (6, 'TRANSFERRING...'), (8, 'PRESS 3'), (9, 'PRESS EVERYTHING'), (11.4, 'YOUR CALL MATTERS'), (13.6, 'PLEASE HOLD'), (17.5, 'STILL THERE?'), (20.6, 'YOU ARE NEXT'), (24.2, 'HI, THIS IS BRIAN'), (26.8, 'CAN YOU HOLD?'), (29, 'NO NO NO NO'), (31.5, 'CALL ENDED'), (34, 'PLEASE HOLD')]
CALLER = [(0, 19), (1, 18), (2, 17), (3, 16), (4, 14), (7, 13), (8, 11), (8.5, 10), (9, 9), (9.5, 8), (10, 7), (10.5, 6), (11, 5), (18.5, 4), (19, 3), (19.5, 2), (20, 1), (31.5, 99), (33, 40), (33.4, 30), (34, 19)]
FAT, TALL = 'BagelFatOne-Regular.ttf', 'Anton-Regular.ttf'


class Game:
    W, H, TICKS, FADE = W, H, 40, 0
    CAPTION = 'on hold, as a pinball table'
    SFX = [(('chime' if k in 'abc' else 'clack' if k in ('wall', 'lf', 'rf') else 'pop'), t, .8) for t, p, k in PATH if k in ('a', 'b', 'c', 'wall', 'lf', 'rf', 'cup', 'out')] + [('win', 24, 1.), ('ring', 23.2, .5), ('no', 27, .7), ('clack', 29, 1.), ('click', 31.5, 1.2), ('lose', 32, .7), ('clack', 36.6, 1.)]

    def __init__(self, clock, seed, credit):
        self.credit = credit; self.bed = self.paint(); self.cams = [self.look(k / 8) for k in range(-16, 340)]

    # ------------------------------------------------------------ the ball
    def ball(self, b):
        """Its place on the table, or None. A throw from one hit to the next under the table's slope."""
        if b < 0: b += 40
        if b >= 31.5:
            if b < 34: return None
            if b < 36.6: return (LANE, 1330 + 26 * ease((b - 35.4) / 1.) - 40 * (1 - ease((b - 34) / .5)))
            u = (b - 36.6) / 3.4                                    # shot up the lane, round the arch, down on the first telephone
            if u < .34: q = u / .34; return (LANE, lerp(1356, 330, q * (2 - q) * .5 + q * .5))
            if u < .68: a = (u - .34) / .34 * math.pi * .93; return (270 + 237 * math.cos(a), 330 - 208 * math.sin(a))
            q = (u - .68) / .32; x0, y0 = 270 + 237 * math.cos(math.pi * .93), 330 - 208 * math.sin(math.pi * .93); return (lerp(x0, self.touch(39, A)[0], q), lerp(y0, self.touch(39, A)[1], q * q * .6 + q * .4))
        k = max(j for j, p in enumerate(PATH) if p[0] <= b); t0, p0, k0 = PATH[k]; t1, p1, k1 = PATH[min(k + 1, len(PATH) - 1)]
        if p0 == p1: return p0 if k0 != 'cup' else (p0[0] + 1.5 * math.sin(b * 25) * math.exp(-3 * (b - t0)), p0[1])
        x0, y0 = self.touch(t0, p0, p1) if k0 in 'abc' else p0; x1, y1 = self.touch(t1, p1, p0) if k1 in 'abc' else p1; T = t1 - t0; t = b - t0
        if k0 == 'drop': u = t / T; return (lerp(x0, x1, u) + 60 * math.sin(u * 9) * (1 - u) * u * 2.4, lerp(y0, y1, u * u * .75 + u * .25))
        g = G if T <= 1 else G * 1.15; return (lerp(x0, x1, t / T), y0 + (y1 - y0 - .5 * g * T * T) * t / T + .5 * g * t * t)

    def touch(self, t, p, other=None):
        """Which side of a telephone the ball meets."""
        if p not in NAMES: return p
        q = next((k for k, s in enumerate(PATH) if s[0] == t), 0); prev = PATH[q - 1][1] if q else (60, 400); nxt = PATH[min(q + 1, len(PATH) - 1)][1]; d = np.array([(prev[0] + nxt[0]) / 2 - p[0], (prev[1] + nxt[1]) / 2 - p[1] - 30.]); d /= np.linalg.norm(d) + 1e-6; return (p[0] + d[0] * (R + 13), p[1] + d[1] * (R + 13))

    def look(self, b):
        b %= 40; q = self.ball(b) or (270, lerp(1400, 1330, clamp((b - 31.5) / 2))); y = q[1] - 520
        if 23 < b < 30.: y = lerp(y, 356 - 500, ease((b - 23) / 1.) * (1 - ease((b - 28.9) / 1.4)))
        y = lerp(0, y, ease(min(b, 40 - b) / 1.6))                    # the table stands still where the end meets the start
        return clamp(y, -20 if not 22 < b < 31 else -150, TH - H)

    def cam(self, b):
        f = (b * 8 + 16); ks = range(int(f) - 7, int(f) + 9); w = [math.exp(-((k - f) / 3.6) ** 2) for k in ks]; n = len(self.cams); return sum(self.cams[(k - 16) % 320 + 16] * v for k, v in zip(ks, w)) / sum(w)

    # ------------------------------------------------------------ the table, painted once
    def paint(self):
        c = kit.canvas(W, TH, CREAM); yy, xx = np.mgrid[:TH, :W]; d = np.hypot(xx - 262, (yy - 640)); ring = lambda lo, hi, col: c.__setitem__((d > lo) & (d < hi), col)
        a = np.arctan2(yy - 640, xx - 262); ray = ((a / (2 * math.pi) * 28) % 1 < .5) & (d > 236); c[ray] = CREAM2; c[ray & (d > 520)] = (240, 196, 160)
        ring(214, 238, RED); ring(206, 210, INK); ring(243, 246, RED)
        for k in range(10):                                           # a telephone's dial, as big as the table is wide
            q = math.radians(-150 + k * 33); x, y = 262 + 173 * math.cos(q), 640 + 173 * math.sin(q); ell(c, x, y, 28, 28, (244, 208, 170), RED, 3); text(c, str((k + 1) % 10), x, y - 14, RED, 34, 'c', FAT)
        poly(c, [(24, 960), (262, 1060), (500, 960), (500, 1012), (262, 1112), (24, 1012)], RED); poly(c, [(24, 1024), (262, 1124), (500, 1024), (500, 1038), (262, 1138), (24, 1038)], GOLD)
        text(c, 'PLEASE', 262, 1142, RED, 60, 'c', FAT, out=CREAM, outw=4, shadow=(4, 5, DARK)); text(c, 'HOLD', 262, 1198, RED, 72, 'c', FAT, out=CREAM, outw=4, shadow=(4, 5, DARK))
        # the arch at the top, the walls, the shooting lane
        out = np.ones((TH, W), bool); inside = ((xx > 24) & (xx < 526) & (yy > 330)) | (((xx - 275) / 251.) ** 2 + ((yy - 330) / 226.) ** 2 < 1); out &= ~inside; wood = np.uint8((186, 110, 66)), np.uint8((164, 90, 54)); c[out] = np.where((((yy + 6 * np.sin(xx * .05)) // 5) % 3 == 0)[..., None], wood[1], wood[0])[out]
        e = cv2.dilate(out.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool) & ~out; c[e] = STEEL; e2 = cv2.dilate(out.astype(np.uint8), np.ones((13, 13), np.uint8)).astype(bool) & ~out & ~e; c[e2] = (120, 84, 66)
        rect(c, 484, 420, 7, 980, INK); rect(c, 486, 420, 3, 980, STEEL); rect(c, 491, 330, 31, 1170, (228, 206, 168)); rect(c, 491, 330, 4, 1170, (190, 164, 128))
        for k in range(7): poly(c, [(500, 1250 - k * 110), (514, 1250 - k * 110), (507, 1232 - k * 110)], RED)
        # the way to the flippers, the drain, the apron
        for s in (-1, 1):
            X = lambda q: 261 + s * q; poly(c, [(X(237), 1060), (X(237), 1240), (X(104), 1306), (X(104), 1292), (X(222), 1230), (X(222), 1060)], INK); poly(c, [(X(234), 1064), (X(234), 1236), (X(108), 1300), (X(108), 1294), (X(226), 1232), (X(226), 1064)], STEEL)
        poly(c, [(24, 1262), (150, 1322), (150, 1500), (24, 1500)], RED, INK, 3); poly(c, [(484, 1262), (372, 1322), (372, 1500), (484, 1500)], RED, INK, 3); rect(c, 152, 1400, 219, 100, INK); poly(c, [(152, 1420), (371, 1420), (371, 1500), (152, 1500)], (70, 34, 34)); text(c, 'GOODBYE', 262, 1436, CREAM, 38, 'c', FAT); text(c, 'NO', 87, 1370, CREAM, 40, 'c', FAT); text(c, 'REFUND', 87, 1410, CREAM, 24, 'c', FAT); text(c, 'NO', 428, 1370, CREAM, 40, 'c', FAT); text(c, 'REASON', 428, 1410, CREAM, 24, 'c', FAT)
        # the office at the top, with a hole where somebody should be
        poly(c, [(120, 300), (416, 300), (440, 452), (96, 452)], TEAL, INK, 3); poly(c, [(132, 310), (404, 310), (424, 442), (112, 442)], (58, 160, 150)); ell(c, *HUMAN, 58, 46, INK); ell(c, HUMAN[0], HUMAN[1] + 3, 50, 38, (70, 34, 34)); text(c, 'A HUMAN', 268, 408, CREAM, 30, 'c', FAT, out=INK, outw=2)
        ell(c, *CUP, 34, 34, INK); ell(c, *CUP, 30, 30, RED); ell(c, *CUP, 21, 21, (70, 34, 34)); text(c, 'HOLD', 76, 946, RED, 28, 'c', FAT)
        for y in (850, 905): rect(c, 462, y - 26, 14, 52, INK); rect(c, 464, y - 24, 10, 48, GOLD)
        return c

    def phone(self, c, p, hit, b):
        """A telephone from above; the receiver jumps when it is hit."""
        x, y = p; k = math.exp(-4 * hit) if hit is not None else 0; r = R + 4 * k; ell(c, x + 5, y + 9, r, r, (206, 176, 136)); ell(c, x, y, r, r, INK); ell(c, x, y, r - 3, r - 3, LIT if k > .35 else CREAM); ell(c, x, y, r - 11, r - 11, INK); ell(c, x, y, r - 13, r - 13, RED); ell(c, x - 6, y - 8, r - 22, r - 24, (232, 78, 66)); ell(c, x, y + 4, 22, 22, INK); ell(c, x, y + 4, 20, 20, CREAM); a0 = k * 5
        for q in range(9): a = q * .62 + 1. + a0; ell(c, x + 14 * math.cos(a), y + 4 + 14 * math.sin(a), 3, 3, INK)
        ell(c, x, y + 4, 6, 6, GOLD); j = 30 * k * abs(math.cos(hit * 9)) if hit is not None else 0; t = .5 * k * math.sin((hit or 0) * 30); ca, sa = math.cos(t), math.sin(t); m = lambda u, v: (x + u * ca - v * sa, y - 24 - j + u * sa + v * ca)
        if j > 2: line(c, [(x + 20, y - 6), (x + 26, y - 20 - j * .5), (x + 34, y - 18 - j)], INK, 2)
        for col, g in ((INK, 0), (DARK, 3)): line(c, [m(-34, 0), m(34, 0)], col, 15 - 2 * g); [ell(c, *m(s * 36, 4), 13 - g, 12 - g, col) for s in (-1, 1)]
        line(c, [m(-28, -3), m(26, -3)], (214, 70, 62), 2); text(c, NAMES[p], x, y + R + 5, INK, 26, 'c', FAT, out=CREAM, outw=3)

    # ------------------------------------------------------------ one picture
    def draw(self, b, i):
        top = int(round(self.cam(b))); t = self.bed.copy(); last = lambda ks: next((b - s for s, p, k in PATH[::-1] if k in ks and s <= b), None); glad = 24 <= b < 26.8; beat = pulse(b, 4)
        # lamps under the playfield: they run up towards the human
        for k in range(9):
            y = 1090 - k * 0; x = 262 + (k - 4) * 34; on = glad and (k + int(b * 6)) % 2 == 0 or (k + int(b * 2)) % 9 in (0, 1); ell(t, x, 1000 + 100 - abs(k - 4) * 14 - 8, 10, 10, INK); ell(t, x, 1000 + 100 - abs(k - 4) * 14 - 8, 8, 8, LIT if on else (196, 120, 60))
        for k in range(5): y = 556 - k * 24; on = glad or (int(b * 4) % 5 == k); poly(t, [(262 - 13, y + 8), (262 + 13, y + 8), (262, y - 9)], LIT if on else (240, 196, 160), RED, 2)
        for k in range(14): a = math.pi * (k + .5) / 14; on = (k + int(b * 4)) % 3 == 0 or glad; ell(t, 275 - 200 * math.cos(a), 330 - 172 * math.sin(a), 7, 7, LIT if on else RED, INK, 2)
        for p, k in ((A, 'a'), (B, 'b'), (C, 'c')): h = last(k); h = h if h is not None else None; self.phone(t, p, h if h is None or h < 2 else None, b)
        # the flippers: up on a hit, all over the place when it is falling between them
        flail = 30.2 < b < 32.2
        for p, s, k in ((LF, 1, 'lf'), (RF, -1, 'rf')):
            h = last(k); u = clamp(1 - (h - .12) * 4) if h is not None and h < .5 else 0; pre = next((1 for q, _, z in PATH if z == k and 0 < q - b < .06), 0); u = max(u, pre); u = (math.sin(b * 26 + (s > 0)) > 0) * 1. if flail else u; a = lerp(.46, -.52, u); q = (p[0] + s * 82 * math.cos(a), p[1] + 82 * math.sin(a)); line(t, [(p[0] + 4, p[1] + 9), (q[0] + 4, q[1] + 9)], (190, 160, 122), 20); line(t, [p, q], INK, 27); line(t, [p, q], RED, 21); line(t, [p, q], (236, 96, 80), 6); ell(t, *p, 9, 9, CREAM, INK, 2)
        for s, y in ((452, 850), (452, 905)):
            h = next((b - w for w, p, k in PATH[::-1] if k == 'wall' and p == (s, y) and w <= b), None)
            if h is not None and h < .5: rect(t, 458, y - 24, 10, 48, LIT)
        if 24 <= b < 31: self.brian(t, b)
        q = self.ball(b)
        if q and not 24.15 < b < 29: self.steel(t, q, b)
        c = np.empty((H, W, 3), np.uint8); c[:] = INK; lo = max(0, top); c[:lo - top] = self.bed[:max(0, lo - top)]; c[lo - top:] = t[lo:top + H]; hit = min([b - s for s in HITS if s <= b] or [9]); g = int(3 * math.exp(-9 * hit) * math.cos(hit * 40)) if hit < .5 else 0
        if g: c = np.roll(c, g, 1)
        line(c, [(330, 0), (40, 960)], (255, 248, 230), 3); line(c, [(352, 0), (62, 960)], (255, 246, 224), 1)          # the glass over it all
        if 13.7 < b < 17.4:                                             # hold music
            for k in range(6): u = (b * .55 + k / 6) % 1; x, y = CUP[0] + 16 + 30 * math.sin(k * 2 + u * 4) + 120 * u, CUP[1] - top - 20 - 170 * u; ell(c, x, y, 7, 6, INK); rect(c, x + 5, y - 22, 3, 22, INK); rect(c, x + 5, y - 22, 11, 5, INK)
        self.glass(c, b); return c

    def steel(self, t, q, b):
        for d in (.10, .05):
            p = self.ball(b - d)
            if p and b - d > 0 and abs(p[0] - q[0]) + abs(p[1] - q[1]) < 160: ell(t, *p, 14, 14, (226, 208, 184))
        x, y = q; ell(t, x + 5, y + 8, 18, 17, (186, 156, 120)); ell(t, x, y, 19, 19, INK); ell(t, x, y, 16, 16, (112, 124, 138)); ell(t, x - 1, y - 2, 14, 13, STEEL); ell(t, x - 1, y + 6, 10, 5, (226, 120, 100)); ell(t, x - 6, y - 7, 5, 4, (255, 255, 255))

    def brian(self, t, b):
        up = ease((b - 24.1) / .5) * (1 - ease((b - 28.3) / .5)); y = HUMAN[1] + 230 - 160 * up; hold = b >= 26.8; talk = (24.4 < b < 26.2 or 26.9 < b < 28.) and int(b * 6) % 2; clip = t[HUMAN[1] + 24:HUMAN[1] + 330].copy()
        person(t, HUMAN[0], y + 26, 20, dict(al=(140, 165 + 18 * math.sin(b * 9)) if not hold else (50, 170), ar=(-20, -20), head=6 * math.sin(b * 3.14)), face=0, skin=(238, 190, 152), hair=(88, 54, 36), top=CREAM, pants=INK, line=INK, sleeve=CREAM, mouth='o' if talk else 'smile'); t[HUMAN[1] + 24:HUMAN[1] + 330] = clip

    def glass(self, c, b):
        """The score glass: what the voice says, and the reels that count the queue."""
        rect(c, 0, 0, W, 252, INK); rect(c, 0, 0, W, 246, DARK); [poly(c, [(270, 246), (270 + 700 * math.cos(q), 246 - 700 * math.sin(q)), (270 + 700 * math.cos(q + .11), 246 - 700 * math.sin(q + .11))], (170, 34, 34)) for q in np.arange(0.02, 3.1, .22)]; rect(c, 0, 238, W, 5, GOLD); s = [q for q in SAY if q[0] <= b][-1]; age = b - s[0]
        for k in range(27): ell(c, 10 + k * 20, 226, 5, 5, LIT if (k + int(b * 4)) % 3 == 0 else (120, 60, 40))
        msg = s[1]; z = 50 if len(msg) < 13 else 42 if len(msg) < 17 else 38; rect(c, 24, 122, 446, 60, INK); rect(c, 27, 125, 440, 54, CREAM if int(age * 8) != 1 else LIT); text(c, msg, 247, 152 - z * .44 + (3 if age < .1 else 0), RED if msg not in ('CALL ENDED',) else INK, z, 'c', TALL)
        k = max(j for j, q in enumerate(CALLER) if q[0] <= b); t0, n = CALLER[k]; old = CALLER[k - 1][1] if k else 19; u = ease((b - t0) / .4); text(c, 'YOU ARE CALLER', 30, 193, CREAM, 26, 'l', TALL)
        for d in range(2):                                              # two drums, turning
            x = 204 + d * 42; rect(c, x - 2, 186, 40, 42, INK); w = kit.canvas(36, 38, CREAM); a, z2 = (('%02d' % v)[d] for v in (old, n)); off = int(38 * u) if a != z2 else 38; text(w, a, 18, 3 - off, INK, 34, 'c', TALL); text(w, z2, 18, 41 - off, RED if n == 1 else INK, 34, 'c', TALL); w[:4] = (w[:4] * .7).astype(np.uint8); w[-4:] = (w[-4:] * .7).astype(np.uint8); c[188:226, x:x + 36] = w
        text(c, self.credit, 247, 96, (240, 200, 160), 17, 'c', 'BarlowCondensed-Bold.ttf', sp=1)
