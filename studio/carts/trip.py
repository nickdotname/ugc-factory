"""ONE TRIP: a pocket game with a printed background and black shapes that are either there or not (270 x 480). Nothing on it can move: a thing
goes from place to place by one shape going out and the next coming on, on the beat. Between them you see the ghosts of all the others.
Fourteen bags, three floors, one trip. The car keys have been showing in the car since frame 0."""
import math
import numpy as np, cv2
from . import kit
from .kit import clamp, ell, line, person, poly, rect, text

W, H = 270, 480
LCD, GHOST, ON = (206, 214, 196), .07, (34, 38, 46)
MINT, PEACH, SKYP, ROSE, WARM, WHITE = (176, 214, 196), (246, 206, 176), (196, 222, 230), (232, 164, 156), (240, 226, 184), (246, 246, 234)
FLOOR = [386, 308, 230, 152]                                          # where his feet are on each landing
SPOT = [(66, 0), (118, 0), (166, 0), (206, 1), (150, 1), (98, 1), (62, 2), (112, 2), (162, 2), (206, 3), (152, 3), (104, 3)]      # up the zigzag
# his place on each beat: he loads, he climbs, he stands at the door
AT = [(0, 0), (15, 1), (16.5, 2), (18, 3), (19.5, 4), (21, 5), (22, 6), (23, 7), (24, 8), (25, 9), (26, 10), (27, 11)]
BAGS = [1, 2, 3, 4, 5, 5.5, 6, 6.5, 7, 7.5, 8, 8.5, 9, 10]; DROP = 34.


class Game:
    W, H, TICKS, FADE = W, H, 40, 0
    CAPTION = 'every bag, one trip'
    SFX = [('key', b, .9) for b in BAGS] + [('no', 11, .7), ('pick', 12.5, .6)] + [('clack', b, .9) for b, _ in AT[1:]] + [('hop', b + .75, .4) for b, _ in AT[3:]] + [('no', 28.5, .8), ('no', 30, .8), ('ring', 31.5, .7)] + [('bump', DROP + k * .25, .8) for k in range(8)] + [('lose', 36.6, .8)]

    def __init__(self, clock, seed, credit): self.credit = credit; self.card = self.print_(); self.ghosts = self.every()

    # ------------------------------------------------------------ what is printed on the glass
    def print_(self):
        c = kit.canvas(W, H, LCD); rect(c, 0, 0, W, 120, SKYP); [ell(c, x, y, r, r * .5, WHITE) for x, y, r in ((40, 24, 26), (64, 28, 20), (204, 16, 30), (236, 22, 22))]
        rect(c, 30, 88, 214, 314, PEACH); poly(c, [(18, 90), (60, 40), (214, 40), (256, 90)], ROSE); rect(c, 236, 90, 8, 312, (226, 180, 150))
        for f, y in enumerate(FLOOR):
            if f: rect(c, 40, y - 62, 196, 62, (WHITE, MINT, WARM, WHITE)[f]); rect(c, 30, y + 1, 214, 6, (198, 142, 120))
            else: rect(c, 40, y - 71, 196, 71, SKYP); rect(c, 96, y - 71, 140, 71, WARM); rect(c, 0, y + 1, W, 100, MINT); rect(c, 0, y + 1, W, 5, (140, 190, 168))
        for f in range(3):                                               # the stairs, turn by turn
            y0, y1 = FLOOR[f], FLOOR[f + 1]; right = f % 2 == 0
            for k in range(8): x = (178 + k * 7) if right else (92 - k * 7); rect(c, x, y0 - 10 * (k + 1) + 1, 58 - k * 7 if right else 0, 10, (214, 170, 140)); right or rect(c, 40, y0 - 10 * (k + 1) + 1, x - 40 + 7, 10, (214, 170, 140))
        for x, f, col in ((128, 1, ROSE), (128, 2, SKYP), (56, 3, (120, 170, 190))): rect(c, x - 2, FLOOR[f] - 54, 34, 55, (150, 104, 90)); rect(c, x, FLOOR[f] - 52, 30, 53, col); ell(c, x + 25, FLOOR[f] - 24, 2, 2, WARM)
        return c

    # ------------------------------------------------------------ the shapes. Every one is drawn on `m` in ink; lines of glass keep the parts apart
    def him(self, m, k, bags, tilt=0, mouth='flat', pat=False):
        x, f = SPOT[k]; y = FLOOR[f]; face = 1 if f % 2 == 0 else -1; ink = (1, 1, 1); c = kit.canvas(W, H, (9, 9, 9)); s = 5.
        pose = dict(al=(24, 20), ar=(-24, -20), ll=(24 if k % 2 else -14, 4), lr=(-22 if k % 2 else 14, -20), lean=tilt) if not pat else dict(al=(24, 20), ar=(-60 - 30 * (pat == 2), 60), ll=(8, 0), lr=(-8, 0), lean=tilt)
        person(c, x, y, s, pose, face=face, skin=(6, 6, 6), hair=ink, top=ink, pants=ink, shoe=ink, line=(8, 8, 8), sleeve=ink, eyes=False, mouth=None); v = c[..., 0]; m[v == 1] = 1; m[(v == 8) | (v == 6)] = 0; h = np.argwhere(v == 6)
        top = y - 47
        for q in (-1, 2): rect(m, x + face * 2 + q * 3, top + 3, 2, 3, 1)
        line(m, [(x + face * 2 - 3, top + (10 if mouth == 'flat' else 11)), (x + face * 2 + 1, top + (10 if mouth == 'flat' else 8)), (x + face * 2 + 5, top + (10 if mouth == 'flat' else 11))], 1)
        for q in range(bags):                                            # hung on both arms first, then on everything else
            side = -1 if q % 2 else 1; r = q // 2; bx, by = x + side * (15 + 6 * (r % 3)) + tilt * .3, y - 24 + 9 * (r % 3) - 13 * (r // 3); self.sack(m, bx, by, q)

    def sack(self, m, x, y, q=0):
        w = 7; poly(m, [(x - w - 1, y - 3), (x + w + 1, y - 3), (x + w + 2, y + 12), (x - w - 2, y + 12)], 0); poly(m, [(x - w, y - 2), (x + w, y - 2), (x + w, y + 10), (x - w, y + 10)], 1); line(m, [(x - 4, y - 2), (x - 3, y - 7), (x + 3, y - 7), (x + 4, y - 2)], 1, 1); q % 3 == 0 and rect(m, x - 3, y + 1, 6, 5, 0); q % 3 == 1 and line(m, [(x - 4, y + 4), (x + 4, y + 4)], 0, 2)

    def car(self, m, n):
        y = FLOOR[0]; poly(m, [(0, y - 8), (0, y - 27), (14, y - 44), (36, y - 44), (42, y - 27), (46, y - 24), (46, y - 8)], 1); poly(m, [(3, y - 28), (15, y - 41), (33, y - 41), (38, y - 28)], 0); [ell(m, x, y - 6, 8, 8, 0) or ell(m, x, y - 6, 6, 6, 1) or ell(m, x, y - 6, 2, 2, 0) for x in (10, 36)]
        for q in range(n): self.sack(m, 5 + (q % 5) * 8, y - 56 - (q // 5) * 13, q)

    def keys(self, m): x, y = 16, FLOOR[0] - 36; ell(m, x, y, 5, 5, 1); ell(m, x, y, 2, 2, 0); line(m, [(x + 5, y), (x + 17, y)], 1, 2); line(m, [(x + 13, y), (x + 13, y + 4)], 1, 2); line(m, [(x + 17, y), (x + 17, y + 4)], 1, 2)
    def friend(self, m, up): y = FLOOR[0]; c = kit.canvas(W, H, (9, 9, 9)); person(c, 232, y, 4.4, dict(al=(150 if up else 20, 160 if up else 30), ar=(-10, 0)), face=-1, skin=(6, 6, 6), hair=(1, 1, 1), top=(1, 1, 1), pants=(1, 1, 1), shoe=(1, 1, 1), line=(8, 8, 8), sleeve=(1, 1, 1), eyes=False); m[c[..., 0] == 1] = 1; rect(m, 224, y - 39, 2, 3, 1); rect(m, 229, y - 39, 2, 3, 1)
    def cat(self, m, k): x, f = ((186, 1), (90, 2))[k]; y = FLOOR[f]; ell(m, x, y - 7, 9, 6, 1); ell(m, x - 9, y - 14, 5, 5, 1); poly(m, [(x - 13, y - 17), (x - 12, y - 23), (x - 8, y - 19)], 1); poly(m, [(x - 8, y - 19), (x - 5, y - 23), (x - 5, y - 16)], 1); line(m, [(x + 8, y - 8), (x + 15, y - 18)], 1, 2); rect(m, x - 11, y - 15, 1, 2, 0); rect(m, x - 8, y - 15, 1, 2, 0)
    def fall(self, m, k): x = (92, 116, 138, 166, 190, 206, 172, 128)[k]; y = (150, 178, 200, 232, 262, 300, 344, 372)[k]; self.sack(m, x, y, k); self.sack(m, x - 18 + k * 3, y - 14, k + 1)
    def digit(self, m, x, y, d, z=1.):
        w, h = 17 * z, 15 * z; S = [((0, 0), (w, 0)), ((w, 0), (w, h)), ((w, h), (w, 2 * h)), ((0, 2 * h), (w, 2 * h)), ((0, h), (0, 2 * h)), ((0, 0), (0, h)), ((0, h), (w, h))]
        for q in {0: '012345', 1: '12', 2: '01643', 3: '01623', 4: '5612', 5: '05623', 6: '056234', 7: '012', 8: '0123456', 9: '012356'}[d]: (a, b), (e, f) = S[int(q)]; g = 3 * z; line(m, [(x + a + (g if b == f else 0), y + b + (g if a == e else 0)), (x + e - (g if b == f else 0), y + f - (g if a == e else 0))], 1, int(5 * z))
    def sweat(self, m, k): x, f = SPOT[k]; y = FLOOR[f] - 56; [line(m, [(x + a * 13, y + d), (x + a * 19, y + d - 5)], 1, 2) for a in (-1, 1) for d in (0, 9)]

    def every(self):
        g = np.zeros((H, W), np.uint8)
        for k in range(len(SPOT)):
            if k % 2 == 0 or k == 11: m = np.zeros((H, W), np.uint8); self.him(m, k, 14); g |= m
        m = np.zeros((H, W), np.uint8); self.car(m, 14); self.keys(m); self.friend(m, 1); [self.cat(m, k) for k in (0, 1)]; [self.fall(m, k) for k in range(0, 8, 2)]; [self.digit(m, x, 58, 8, .85) for x in (186, 210)]; return g | m

    # ------------------------------------------------------------ one picture: which shapes are on
    def draw(self, b, i):
        m = np.zeros((H, W), np.uint8); n = sum(1 for t in BAGS if t <= b); k = [p for t, p in AT if t <= b][-1]; step = b % 1; blink = int(b * 2) % 2 == 0; again = b >= 38.6; left = 14 - n
        if again: n, k, left = 0, 0, 14
        dropped = DROP <= b and not again; self.car(m, left if b < 30 or again else 0)
        if b < 26 or again or blink: self.keys(m)
        if 10.6 <= b < 14.6: self.friend(m, b % 1 < .5)
        if b < 10 or 14.6 <= b < 17 or again: self.friend(m, False)
        self.him(m, k, 0 if dropped else n, tilt=0 if k == 0 else 7 * (1 if int(b * 2) % 2 else -1) if b < 27.6 else 0, mouth='sad' if b > 31 and not again else 'flat', pat=0 if b < 28.4 or again else 1 + int(b * 2) % 2 if b < 31.4 else 1)
        if (15 < b < 28 and step < .5) or 28.4 < b < 33.8: self.sweat(m, k)
        if 18 < b < 21: self.cat(m, 0)
        if 21 <= b < 25: self.cat(m, 1)
        if dropped:
            q = (b - DROP) / .25
            for j in range(3):
                if 0 <= q - j * 1.5 < 8: self.fall(m, int(q - j * 1.5))
            if q > 7:
                for j in range(min(14, int((q - 7) * 3))): self.sack(m, 60 + (j % 8) * 20, FLOOR[0] - 11 - 13 * (j // 8), j)
        v = 0 if dropped else n; self.digit(m, 210, 58, v % 10, .85); v > 9 and self.digit(m, 186, 58, 1, .85)
        c = self.card.astype(np.float32); g = (self.ghosts > 0)[..., None]; c = np.where(g, c * (1 - GHOST) + np.array(ON) * GHOST, c); sh = np.roll(np.roll(m, 2, 0), 2, 1)[..., None] > 0; c = np.where(sh, c * .86, c); c[m > 0] = ON; c = c.astype(np.uint8)
        self.words(c, b, again); return c

    def words(self, c, b, again):
        """Printed letters light up one lot at a time."""
        z = lambda s, col=ON, size=38: (rect(c, 14, 404, 220, 52, ON), rect(c, 16, 406, 216, 48, WHITE), text(c, s, 124, 430 - size * .34, col, size, 'c', 'Anton-Regular.ttf'))
        s = ('ONE TRIP' if b < 4 or again else '%d BAGS' % sum(1 for t in BAGS if t <= b) if b < 10.6 else 'TWO TRIPS?' if b < 12.4 else 'NO.' if b < 14.8 else ('3RD FLOOR' if int(b) % 4 < 2 else 'ONE TRIP') if b < 27 else 'WE DID IT' if b < 28.4 else 'KEYS?' if b < 31.4 else 'IN THE CAR' if b < DROP + 2.6 else 'TWO TRIPS')
        z(s, (196, 60, 52) if s in ('KEYS?', 'IN THE CAR', 'NO.', 'TWO TRIPS') else ON); text(c, kit.credit(self.credit, 36, b), 124, 460, (90, 120, 110), 1, 'c')
        text(c, 'ONE TRIP', 62, 58, WHITE, 25, 'l', 'TitanOne-Regular.ttf', out=(176, 84, 84), outw=2)
