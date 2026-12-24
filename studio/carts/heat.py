"""62 DEGREES: a stealth game seen from above (360 x 640), on a house whose floor is its own thermometer: the heat is a real diffusion, let in
at the vents, lost at the windows, stopped by the walls. A son in a blanket, a father who can hear a thermostat, his field of view, and a dog."""
import math, random
import numpy as np, cv2
from . import kit
from .kit import clamp, ease, ell, lerp, line, person, poly, pulse, rect, text

W, H, Q = 360, 640, 5
INK, WALL, WALL2, WHITE = (36, 44, 66), (246, 243, 232), (196, 194, 190), (255, 253, 244)
RAMP = np.array([(150, 206, 240), (184, 224, 240), (222, 236, 226), (250, 228, 170), (252, 186, 104), (242, 124, 66), (222, 70, 52)], float)
WALLS = [(0, 172, 360, 8), (0, 172, 8, 330), (352, 172, 8, 330), (0, 494, 360, 8), (0, 300, 130, 8), (196, 300, 164, 8), (232, 300, 8, 74), (232, 440, 8, 62)]
VENTS = [(70, 474), (300, 474), (60, 194), (296, 330)]; STAT = (214, 316); COLD = [(20, 172, 70, 8), (270, 172, 60, 8), (0, 390, 8, 70), (352, 380, 8, 50)]
SOFA, BED = (70, 440), (270, 232); PLANT = (150, 330)
# the number on the wall: (beat, degrees)
SET = [(0, 62)] + [(13 + k, 63 + k) for k in range(8)] + [(26, 62), (33, 63), (33.5, 65), (34, 67), (34.5, 69), (35, 71), (35.5, 74)]
KID = [(0, SOFA), (4, SOFA), (6, (100, 412)), (8, (122, 390)), (8.01, (122, 390)), (10.4, (122, 390)), (12.4, (196, 340)), (21.2, (196, 340)), (22.2, (150, 352)), (28.4, (150, 352)), (31, (96, 424)), (40, SOFA)]
DAD = [(0, BED), (21, BED), (22.4, (170, 270)), (23.6, (166, 316)), (25, (200, 336)), (27, (200, 336)), (28.2, (166, 300)), (30, BED), (36.4, BED), (37.8, (166, 300)), (40, (184, 330))]
DOG = [(0, (300, 460)), (31, (300, 460)), (32.8, (228, 344)), (35.8, (228, 344)), (38, (296, 456)), (40, (300, 460))]


def go(path, b):
    k = max(j for j, p in enumerate(path) if p[0] <= b); (t0, a), (t1, z) = path[k], path[min(k + 1, len(path) - 1)]; u = ease((b - t0) / (t1 - t0)) if t1 > t0 else 1; return (lerp(a[0], z[0], u), lerp(a[1], z[1], u), a != z and 0 < u < 1, 1 if z[0] >= a[0] else -1)


class Game:
    W, H, TICKS, FADE = W, H, 40, 8
    CAPTION = 'the war over the thermostat'
    SFX = [('clack', 6, .4), ('no', 8.2, .5)] + [('key', b, 1.) for b, _ in SET[1:9]] + [('horn', 20.8, .8), ('hop', 21.6, .5), ('lose', 24, .5), ('click', 26, 1.)] + [('clack', 32 + k * .3, .4) for k in range(3)] + [('key', b, 1.) for b, _ in SET[10:]] + [('win', 36, .8), ('horn', 38, .5)]

    def __init__(self, clock, seed, credit):
        self.credit = credit; n = clock.n + 1; w, h = W // Q, H // Q; solid = np.zeros((h, w), bool); self.temp = np.zeros((n, h, w), np.float32)
        for x, y, a, d in WALLS: solid[y // Q:(y + d + Q - 1) // Q, x // Q:(x + a + Q - 1) // Q] = True
        inside = np.zeros((h, w), bool); inside[180 // Q:494 // Q, 8 // Q:352 // Q] = True; T = np.full((h, w), 62.); cond = (inside & ~solid).astype(float); win = np.zeros((h, w), bool)
        for x, y, a, d in COLD: win[max(0, y // Q - 1):(y + d) // Q + 2, max(0, x // Q - 1):(x + a) // Q + 2] = True
        win &= cond > 0; face = [(cond * np.roll(cond, s, ax), s, ax) for s, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1))]
        for i in range(n):
            b = clock.beat(min(i, clock.n)); goal = [d for t, d in SET if t <= b][-1]
            for _ in range(9):
                T = T + .23 * sum(f * (np.roll(T, s, ax) - T) for f, s, ax in face); T[win] += (58 - T[win]) * .02
                for x, y in VENTS: v = T[y // Q - 2:y // Q + 3, x // Q - 3:x // Q + 4]; v += (goal + (goal - 62) * 1.6 - v) * .30
                T += (62 - T) * (.004 if goal < 63 else .0004)
            self.temp[i] = T
        self.mask = cv2.resize(cond.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST) > 0

    def draw(self, b, i):
        c = kit.canvas(W, H, (226, 238, 246)); T = self.temp[min(i, len(self.temp) - 1)]; k = np.clip((T - 59) / 17 * 6, 0, 5.999); big = cv2.resize(k, (W, H), interpolation=cv2.INTER_LINEAR); q = np.clip(np.floor(big * 2 + kit.bayer(W, H) * 1.) / 2, 0, 6); lo = np.floor(q).astype(int); u = (q - lo)[..., None]; col = (RAMP[lo] * (1 - u) + RAMP[np.minimum(lo + 1, 6)] * u).astype(np.uint8)
        self.garden(c, b)
        c[self.mask] = col[self.mask]
        for y in range(180, 494, 20): m = self.mask[y]; c[y][m] = (c[y][m] * .93).astype(np.uint8)
        self.rooms(c, b)
        for x, y, w, h in WALLS: rect(c, x - 1, y - 1, w + 2, h + 2, INK)
        for x, y, w, h in WALLS: rect(c, x, y, w, h, WALL); rect(c, x, y + h - 3, w, 3, WALL2)
        for x, y, w, h in COLD: rect(c, x, y, w, h, (130, 196, 232)); rect(c, x + 2, y + 2, max(1, w - 4), 2, WHITE)
        for n, (x, y) in enumerate(VENTS): self.vent(c, x, y, b, [d for t, d in SET if t <= b][-1])
        rect(c, STAT[0] - 8, STAT[1] - 9, 17, 15, INK); rect(c, STAT[0] - 7, STAT[1] - 8, 15, 13, WHITE); ell(c, STAT[0], STAT[1] - 2, 4, 4, (222, 70, 52) if [d for t, d in SET if t <= b][-1] > 62 else (90, 160, 220), INK)
        D, S, G = go(DAD, b), go(KID, b), go(DOG, b); awake = 21 <= b < 30 or b > 36.4
        if awake: self.eyes(c, D, b)
        for y, f in sorted(((D[1], lambda: self.dad(c, D, b, awake)), (S[1], lambda: self.kid(c, S, b)), (G[1], lambda: self.dog(c, G, b)), (PLANT[1] + 24, lambda: self.plant(c, b))), key=lambda v: v[0]): f()
        self.words(c, b); return c

    def garden(self, c, b):
        """Outside it is a good deal colder."""
        poly(c, [(0, 540), (90, 522), (210, 536), (360, 518), (360, 640), (0, 640)], (206, 224, 238)); x, y = 74, 604
        for r, dy in ((25, 0), (18, -34), (13, -60)): ell(c, x, y + dy, r, r * .94, WHITE, INK); ell(c, x + r * .3, y + dy + r * .3, r * .5, r * .5, (226, 236, 244))
        rect(c, x - 13, y - 76, 27, 4, INK); rect(c, x - 9, y - 90, 19, 15, INK); [rect(c, x + q, y - 64, 3, 3, INK) for q in (-6, 4)]; poly(c, [(x, y - 60), (x + 14, y - 57), (x, y - 55)], (240, 140, 60), INK); line(c, [(x - 16, y - 34), (x - 36, y - 48 - 4 * pulse(b))], INK, 2); line(c, [(x + 16, y - 34), (x + 36, y - 48 - 4 * pulse(b + .5))], INK, 2)
        poly(c, [(196, 600), (200, 580), (226, 576), (240, 558), (300, 558), (318, 578), (340, 582), (342, 604)], (214, 82, 70), INK); poly(c, [(232, 577), (243, 562), (266, 562), (266, 577)], (150, 200, 226), INK); poly(c, [(272, 577), (272, 562), (297, 562), (311, 577)], (150, 200, 226), INK); poly(c, [(236, 560), (244, 548), (296, 547), (306, 560)], WHITE, INK); poly(c, [(198, 582), (204, 574), (230, 573), (228, 579)], WHITE, INK); [ell(c, q, 604, 10, 10, INK) or ell(c, q, 604, 4, 4, WALL2) for q in (222, 316)]
        for k in range(46): x, y = (k * 83 + b * (4 + k % 3) * 3) % W, (k * 57 + b * (16 + 6 * (k % 4))) % 660; rect(c, x, y, 3 if k % 3 else 2, 3 if k % 3 else 2, WHITE if y < 172 or y > 530 else WHITE)

    def rooms(self, c, b):
        x, y = SOFA; rect(c, x - 46, y - 2, 92, 34, INK); rect(c, x - 45, y - 1, 90, 32, (74, 120, 160)); rect(c, x - 45, y + 19, 90, 12, (52, 92, 130)); [rect(c, x + q, y + 1, 1, 17, (52, 92, 130)) for q in (-15, 15)]
        x, y = BED; rect(c, x - 36, y - 38, 82, 62, INK); rect(c, x - 35, y - 37, 80, 60, WHITE); rect(c, x - 35, y - 12, 80, 35, (206, 96, 84)); [rect(c, x + q, y - 12, 5, 35, (236, 150, 120)) for q in range(-29, 42, 16)]; rect(c, x - 28, y - 33, 30, 16, (226, 226, 220)); rect(c, x + 8, y - 33, 30, 16, (226, 226, 220))
        rect(c, 268, 396, 56, 40, INK); rect(c, 269, 397, 54, 38, (190, 134, 84)); ell(c, 296, 416, 10, 8, WHITE, INK); ell(c, 296, 416, 6, 4, (230, 130, 70)); rect(c, 26, 330, 10, 44, INK); rect(c, 27, 331, 8, 42, (60, 64, 80)); rect(c, 28, 333, 5, 38, (120, 196, 220) if int(b) % 2 else (150, 214, 226))

    def vent(self, c, x, y, b, d):
        rect(c, x - 14, y - 5, 29, 11, INK); rect(c, x - 13, y - 4, 27, 9, (180, 184, 188)); [rect(c, x - 11 + q, y - 3, 2, 7, INK) for q in range(0, 25, 5)]
        if d > 62:
            for k in range(5): u = (b * .8 + k / 5) % 1; X = x - 10 + k * 5 + 3 * math.sin(b * 4 + k); line(c, [(X, y - 8 - 34 * u), (X + 2, y - 12 - 34 * u), (X - 1, y - 17 - 34 * u)], (255, 246, 220), 2 if u < .5 else 1)

    def eyes(self, c, D, b):
        """What he can see: rays that stop at the walls."""
        x, y = D[0], D[1] - 16; a = .55 * math.sin(b * 1.7) + (2.3 if b < 22.6 else 1.2 if b < 28 else 2.6 if b < 36 else 1.3); pts = [(x, y)]; cy = 26
        for q in range(27):
            s = a + (q - 13) * .036; r = 6
            while r < 150:
                X, Y = int(x + math.cos(s) * r), int(y + 14 + math.sin(s) * r)
                if not (0 <= X < W and 0 <= Y < H) or (r > cy and not self.mask[Y, X]): break
                r += 5
            pts.append((x + math.cos(s) * r, y + 14 + math.sin(s) * r))
        o = c.copy(); poly(o, pts, (255, 250, 140)); cv2.addWeighted(o, .55, c, .45, 0, c)

    def kid(self, c, S, b):
        x, y, mv, f = S; hid = 21.9 < b < 29.4; froze = 8 < b < 10.4; f = -f if froze else f; shiver = math.sin(b * 60) * (1 if b < 12 or b > 38 else 0); hot = 16 < b < 21
        if hid: x, y = PLANT[0] + 2, PLANT[1] + 20
        pose = kit.walk(b * 2.4, .9) if mv else dict(al=(30, 110), ar=(-30, -110)); pose['al'] = (150, 160) if 12.6 < b < 21 and b % 1 < .4 else pose['al']
        person(c, x + shiver, y + 16, 4.3, pose, face=f, skin=(246, 200, 164), hair=(90, 56, 40), top=(64, 150, 120), pants=(64, 74, 110), line=INK, mouth='o' if froze or 21 < b < 22 else 'smile' if hot else 'flat')
        if not hot and not hid: poly(c, [(x + shiver - 13, y - 7), (x + shiver - 6, y - 16), (x + shiver + 6, y - 16), (x + shiver + 13, y - 7), (x + shiver + 15, y + 10), (x + shiver - 15, y + 10)], (232, 170, 70), INK); line(c, [(x + shiver - 13, y + 3), (x + shiver + 13, y + 3)], WHITE, 2)

    def dad(self, c, D, b, awake):
        x, y, mv, f = D
        if not awake:
            u = math.sin(b * math.pi / 2); ell(c, x - 13, y - 25, 9, 9, (90, 70, 60), INK); ell(c, x - 13, y - 23, 7, 6, (240, 190, 150)); alert = 8 <= b < 10.4
            [rect(c, x - 13 + q, y - 25, 3, 3 if alert else 1, INK) for q in (-5, 2)]; ell(c, x - 6, y + 2, 22, 13 + 2 * u, (206, 96, 84), INK)
            if alert: self.shout(c, 'HM?', x - 20, y - 70)
            else: [text(c, 'Z', x + 8 + 16 * q, y - 34 - 24 * q, INK, 1 + (q > .3), out=WHITE) for q in ((b * .5) % 1, (b * .5 + .5) % 1)]
            return
        pose = kit.walk(b * 2.6, 1.) if mv else dict(al=(70, 120), ar=(-60, -120)) if 25 < b < 27 else dict(al=(20, 100), ar=(-20, -100)); person(c, x, y + 18, 5.6, pose, face=f, skin=(240, 190, 150), hair=(90, 70, 60), top=WHITE, pants=(110, 150, 190), shoe=(150, 90, 70), line=INK, mouth='o' if int(b * 3) % 2 else 'flat')
        if b < 22: text(c, '!', x + 2, y - 76 - 8 * pulse(b), (222, 50, 40), 4, 'c', bold=1, out=WHITE, outw=2)

    def dog(self, c, G, b):
        x, y, mv, f = G; up = 32.8 <= b < 35.8; col, d = (236, 206, 160), (190, 140, 96); t = math.sin(b * (12 if up or b > 36 else 3)) * 5
        if up:
            tap = 5 * (b % .5 < .2); rect(c, x - 4, y - 12, 15, 26, INK); rect(c, x - 3, y - 11, 13, 24, col); line(c, [(x - 2, y - 8), (x - 10, y - 20 - tap)], INK, 5); line(c, [(x - 2, y - 8), (x - 10, y - 20 - tap)], col, 3); hx, hy = x - 1, y - 19; line(c, [(x + 10, y + 10), (x + 18, y + 6 + t)], INK, 3)
        elif mv: s = math.sin(b * 12) * 5; [line(c, [(x + q, y + 4), (x + q + s * g, y + 13)], INK, 4) for q, g in ((-9, 1), (-5, -1), (7, -1), (11, 1))]; ell(c, x, y, 15, 8, col, INK); hx, hy = x + f * 17, y - 7; line(c, [(x - f * 14, y - 3), (x - f * 22, y - 10 + t)], INK, 3)
        else: ell(c, x, y, 17, 10, col, INK); ell(c, x + 4, y + 2, 6, 5, d); hx, hy = x - 13, y - 2; line(c, [(x + 15, y + 2), (x + 20, y + 6 + t * .6)], INK, 3)
        ell(c, hx, hy, 9, 8, col, INK); ell(c, hx + 6, hy - 2, 3, 6, d, INK); ell(c, hx - 6, hy + 2, 4, 3, WHITE, INK); rect(c, hx - 9, hy, 3, 3, INK); rect(c, hx - 2, hy - 3, 2, 3 if mv or up or 26 < b < 31 else 1, INK)

    def plant(self, c, b):
        x, y = PLANT; poly(c, [(x - 9, y + 10), (x + 9, y + 10), (x + 6, y + 26), (x - 6, y + 26)], (214, 110, 76), INK); w = 3 * math.sin(b * 30) * (22 < b < 23)
        for q, a in enumerate((-2.7, -2.2, -1.75, -1.3, -.9, -.4)): e = (x + 26 * math.cos(a) + w, y + 10 + 34 * math.sin(a)); poly(c, [(x, y + 11), ((x + e[0]) / 2 - 6, (y + 11 + e[1]) / 2 - 2), e, ((x + e[0]) / 2 + 6, (y + 11 + e[1]) / 2 + 3)], (46, 142, 92) if q % 2 else (80, 176, 104), INK)

    def shout(self, c, s, x, y, z=2):
        w = len(s) * 6 * z + 10; x = clamp(x, 24 + w / 2, 306 - w / 2); rect(c, x - w / 2 - 1, y - 6, w + 2, 7 * z + 12, INK); rect(c, x - w / 2, y - 5, w, 7 * z + 10, WHITE); poly(c, [(x - 5, y + 7 * z + 5), (x + 5, y + 7 * z + 5), (x, y + 7 * z + 12)], WHITE); text(c, s, x + z / 2, y, INK, z, 'c')

    def words(self, c, b):
        d = [v for t, v in SET if t <= b][-1]; t0 = [t for t, v in SET if t <= b][-1]; hot = d > 62; k = 6 * math.exp(-6 * (b - t0)) if b > 1 else 4 * pulse(b); col = (222, 70, 52) if hot else (54, 128, 196)
        rect(c, 0, 0, W, 158, INK); rect(c, 0, 0, W, 155, WALL); F = 'Anton-Regular.ttf'; text(c, '%d' % d, 118, 76 - k, col, 76, 'c', F, out=INK, outw=2); ell(c, 172, 84 - k, 8, 8, INK); ell(c, 172, 84 - k, 6, 6, col); ell(c, 172, 84 - k, 3, 3, WALL)
        s, h = ('IT IS', 'COLD') if b < 4.5 else ('DO NOT', 'WAKE DAD') if b < 8 else ('FREEZE', '') if b < 10.4 else ('DO NOT', 'WAKE DAD') if b < 13 else ('ONE', 'MORE') if b < 20.6 else ('WHO', 'TOUCHED IT') if b < 26 else ('IT STAYS', 'AT 62') if b < 31 else ('THE DOG', 'IS COLD') if b < 36 else ('DOG', 'WINS')
        z = 30 if max(len(s), len(h)) > 8 else 34; text(c, s, 200, 84 if h else 100, INK, z, 'l', F); text(c, h, 200, 84 + z + 2, INK, z, 'l', F); text(c, kit.credit(self.credit, 46, b), 163, 485, INK, 1, 'c')
        # how much of this he will hear about on the bill
        [rect(c, 26 + q * 9, 88 + 40 - 5 * q, 6, 6 + 5 * q, (222, 70, 52) if d - 62 > q * 1.7 else WALL2) for q in range(5)]
        if b < 4: self.shout(c, 'BRRR', 96, 384)
        elif 21.4 <= b < 24.6: self.shout(c, 'WHO DID THIS', 230, 200)
        elif 36.6 <= b < 39: self.shout(c, 'WHO DID THIS', 230, 214)
