"""HOT SAND: a sixteen-bit side-scroller in full sun (270 x 480, three depths of scenery, a heat shimmer).
Barefoot, two hundred feet to the sea. Everything that is not sand is a stepping stone, and everything belongs to somebody. A hop on every
beat, shade that closes, a sprint, the splash. Then he remembers the sandals, and the camera goes all the way back past everyone to frame 0."""
import math, random
import numpy as np, cv2
from . import kit
from .kit import bands, clamp, ease, ell, lerp, line, person, poly, pulse, rect, text, walk

W, H, GY = 270, 480, 330
INK, WHITE, CORAL, SUNNY, TEAL, NAVY, SAND, SHADE = (58, 34, 40), (255, 250, 236), (244, 92, 74), (255, 202, 58), (28, 170, 168), (32, 74, 120), (250, 214, 146), (226, 172, 104)
SKINS = [(244, 190, 146), (172, 112, 74), (222, 160, 112), (120, 76, 52), (250, 206, 170)]
GAP = 66
# what he lands on, one a beat from beat 5: (kind, how high, what its owner says)
STOPS = [('towel', 2, 'SORRY'), ('cooler', 24, ''), ('belly', 17, 'OOF'), ('castle', 14, 'HEY!'), ('melon', 8, 'NO!'), ('ball', 26, ''), ('brolly', 92, ''), ('paper', 13, 'WHA'), ('cooler', 24, 'MY ICE'), ('shade', 0, 'AHH')]
X0 = 60; XS = [X0 + GAP * (k + 1) for k in range(len(STOPS))]; SHADE_X = XS[-1]; RUN0, RUN1 = 18.6, 26.; SEA = SHADE_X + 760


class Game:
    W, H, TICKS, FADE = W, H, 40, 6
    CAPTION = 'hot sand, no shoes'
    SFX = [('no', 2, .5)] + [('hop', 4 + k, .55) for k in range(10)] + [('bump', 7, .7), ('crash', 8, .6), ('splash', 9, .3), ('pop', 11, .6), ('clack', 17.6, 1), ('no', 18, .7), ('hop', 26, .8), ('splash', 28, 1.2), ('pick', 32.6, .7), ('win', 28.3, .6), ('bell', 38, .7)]

    def __init__(self, clock, seed, credit):
        self.credit = credit; r = random.Random(seed + 5); self.dots = [(r.uniform(0, 420), r.uniform(248, 480), r.choice((SHADE, SHADE, (255, 234, 180), (206, 148, 90)))) for _ in range(330)]
        self.clouds = [(r.uniform(0, 420), r.uniform(20, 120), r.uniform(.7, 1.4)) for _ in range(6)]; self.extra = [(k * 118 + r.uniform(-20, 20), r.choice(('brolly2', 'towel2', 'fins', 'bucket')), r.randrange(4)) for k in range(26)]; self.who = [(r.choice(SKINS), r.choice((CORAL, SUNNY, TEAL, NAVY, (240, 130, 160)))) for _ in range(30)]
        self.huts = [(k * 46, r.choice((CORAL, SUNNY, TEAL, (240, 236, 220), (120, 196, 220))), r.randrange(2)) for k in range(30)]; self.r = r

    # ------------------------------------------------------------ where he is: x, height, what he does
    def him(self, b):
        if b < 4: return X0, 6 * abs(math.sin(clamp(b - 2) * math.pi)) , 'stand' if b < 1.6 or b > 3 else 'ouch'
        if b < 14:
            k = int(b - 4); u = b - 4 - k; a = (X0, 2) if k == 0 else (XS[k - 1], STOPS[k - 1][1]); z = (XS[k], STOPS[k][1]); top = 34 + abs(a[1] - z[1]) * .25
            return lerp(a[0], z[0], u), lerp(a[1], z[1], u) + 4 * top * u * (1 - u), 'hop'
        if b < 18: return SHADE_X, 0, 'rest' if b < 17.6 else 'ouch'
        if b < 26: u = (b - 18) / 8; return lerp(SHADE_X, SEA - 60, .75 * u + .25 * u * u), 0, 'run'
        if b < 28: u = (b - 26) / 2; return lerp(SEA - 60, SEA + 92, u), 4 * 74 * u * (1 - u) - 26 * u, 'leap'
        return SEA + 92, -26, 'sea'

    def cam(self, b):
        f = lambda q: self.him(q)[0] - 92 - (28 * ease((q - 18) / 2) * (1 - ease((q - 25) / 2)))
        x = sum(f(b + d * .12) for d in range(-3, 4)) / 7 if b < 33.4 else f(33.4)
        return lerp(x, f(0), ease((b - 33.4) / 4.4)) if b > 33.4 else x

    def temp(self, b):
        if b < 4: return 98 + 6 * clamp(b - 2)
        if b < 14: return 104 + 2 * (b - 4) + 3 * math.sin((b % 1) * math.pi)
        if b < 18: return lerp(124, 101, ease((b - 14) / 3))
        if b < 28: return 101 + 62 * ease((b - 18) / 8.5)
        return lerp(163, 68, ease((b - 28) / 2)) if b < 38 else 68

    # ------------------------------------------------------------ one picture
    def draw(self, b, i):
        c = kit.canvas(W, H, SAND); cx = self.cam(b); hot = clamp((self.temp(b) - 98) / 65); bands(c, 0, 236, [(38, 158, 214), (84, 190, 226), (150, 220, 228), (236, 240, 206), (255, 232, 176)])
        ell(c, 214 - cx * .02, 60, 24, 24, (255, 246, 190)); r = 30 + 3 * pulse(b)
        for k in range(12): a = k * math.pi / 6 + b * .1; line(c, [(214 - cx * .02 + math.cos(a) * r, 60 + math.sin(a) * r), (214 - cx * .02 + math.cos(a) * (r + 8), 60 + math.sin(a) * (r + 8))], (255, 246, 190), 2)
        for x, y, s in self.clouds:
            x = (x - cx * .06 + b * .6) % 420 - 70
            for dx, dy, q in ((0, 0, 13), (14, -6, 16), (30, 0, 13), (15, 3, 14)): ell(c, x + dx * s, y + 2 + dy * s, q * s, q * s * .55, (206, 236, 236))
            for dx, dy, q in ((0, 0, 13), (14, -6, 16), (30, 0, 13)): ell(c, x + dx * s, y + dy * s, q * s, q * s * .5, WHITE)
        self.town(c, cx, b); g = c[150:250].copy()                                                        # the air over the sand shakes
        for y in range(100): c[150 + y] = np.roll(g[y], int(round((.55 + hot * 1.7) * (y / 100.) * math.sin(y * .28 + b * 5))), 0)
        bands(c, 244, H, [(255, 226, 164), SAND, SAND, (244, 200, 128), (232, 180, 110)])
        for x, y, col in self.dots: p = .86 + (y - 248) / 232. * .55; X = (x - cx * p) % 420 - 40; rect(c, X, y, 2 + (y > 380), 1 + (y > 400), col)
        sx = SEA - cx
        if sx < W + 60: self.sea(c, sx, b)
        self.said = None; self.people(c, cx, b); self.hero(c, cx, b, hot); self.said and self.say(c, *self.said, 2); self.front(c, cx, b); self.words(c, cx, b, hot); return c

    def town(self, c, cx, b):
        shore = SEA - cx + 18                                          # past it there is only water, to the horizon
        if shore < W: rect(c, max(0, shore), 238, W, 8, (30, 140, 184))
        for k in range(8): x = (k * 90 - cx * .16) % 720 - 120; poly(c, [(x, 246), (x + 60, 196 - (k * 13) % 20), (x + 150, 246)], (146, 200, 190))
        if shore < W: [poly(c, [(q - 7, 240), (q + 7, 240), (q + 4, 244), (q - 4, 244)], INK) or poly(c, [(q, 238), (q, 222), (q + 9, 238)], WHITE, INK) for q in (shore + 84 - 3 * b, shore + 190 - 2 * b)]
        for k, (x, col, kind) in enumerate(self.huts):
            x = (x - cx * .38) % 1380 - 60
            if x > min(W, shore - 40): continue
            d = tuple(int(v * .82) for v in col); h = 26 + (k * 7) % 9; rect(c, x, 246 - h, 34, h, col); [rect(c, x + q, 246 - h, 3, h, d) for q in range(3, 34, 7)]; poly(c, [(x - 3, 246 - h), (x + 37, 246 - h), (x + 17, 246 - h - 15)], WHITE if kind else CORAL, INK); rect(c, x + 11, 246 - h + 9, 12, h - 9, INK); rect(c, x + 12, 246 - h + 10, 10, h - 10, (110, 70, 66))
        for k in range(9):
            x = (k * 151 - cx * .55) % 1359 - 60
            if x > min(W + 40, shore - 30): continue
            sw = 3 * math.sin(b * math.pi / 2 + k); y = 158 - (k * 17) % 26
            for q in range(10): u = q / 9; X = x + 9 * u * u + sw * u * u; rect(c, X - 3 + u, 252 - (252 - y) * u - 10, 7 - 2 * u, 11, INK); rect(c, X - 2 + u, 252 - (252 - y) * u - 10, 5 - 2 * u, 11, (176, 116, 74) if q % 2 else (150, 94, 62))
            for a in (-2.9, -2.3, -1.57, -.8, -.2, .35, 2.8):
                pts = [(x + 9 + sw + math.cos(a) * r, y + math.sin(a) * r * .75 + r * r * .017) for r in range(0, 38, 5)]; low = [(px, py + 7 * math.sin(math.pi * min(1, (n + .6) / 8))) for n, (px, py) in enumerate(pts)]; poly(c, pts + low[::-1], (40, 150, 96) if a < -1 else (28, 122, 90), (18, 70, 66))
            ell(c, x + 8 + sw, y + 4, 3, 3, (120, 70, 50))

    def sea(self, c, sx, b):
        w = 5 * math.sin(b * math.pi / 2)
        for y in range(246, H):
            x = sx + w + 5 * math.sin(y * .09 + b) - (y - 330) * .22; x0 = int(max(0, x))
            if x0 >= W: continue
            c[y, max(0, x0 - 12):x0] = (226, 178, 116); c[y, x0:min(W, x0 + 7)] = WHITE; d = (y + int(b * 4)) % 14 < 2; c[y, min(W, x0 + 7):] = (120, 220, 212) if d else (58, 190, 200)
            q = min(W, x0 + 7 + 46); c[y, q:] = (74, 190, 214) if d else (30, 150, 190)
        for k in range(16): X = sx + 40 + (k * 53) % 260 + 6 * math.sin(b + k); Y = 262 + (k * 41) % 210; rect(c, X, Y, 12, 1, WHITE); rect(c, X + 3, Y + 1, 6, 1, (170, 236, 230))

    # ------------------------------------------------------------ the beach and its owners
    def towel(self, c, x, y, w, a, z):
        poly(c, [(x - w, y + 5), (x + w - 8, y + 5), (x + w, y - 6), (x - w + 8, y - 6)], a, INK)
        for k in range(1, 6, 2): u = lerp(-w, w - 8, k / 6); poly(c, [(x + u, y + 4), (x + u + w / 3.4, y + 4), (x + u + w / 3.4 + 7, y - 5), (x + u + 7, y - 5)], z)

    def brolly(self, c, x, y, h, a, z, open_=1., r=40):
        rect(c, x - 2, y - h, 4, h, INK); rect(c, x - 1, y - h, 2, h, WHITE); R = r * max(.12, open_); T = y - h - 20 + (1 - open_) * -10; n = 6
        for k in range(n):
            u0, u1 = -1 + 2 * k / n, -1 + 2 * (k + 1) / n; f = lambda u: (x + R * u, y - h + 4 + (1 - open_) * 34 * abs(u)); poly(c, [(x, T), (x + R * u0 * .72, T + 7), f(u0), f(u1), (x + R * u1 * .72, T + 7)], a if k % 2 else z, INK)
        rect(c, x - 1, T - 5, 3, 5, INK)

    def lying(self, c, x, y, skin, suit, b, hit=None, paper=False):
        """Somebody on their back, head to the left. hit: beats since he was used as a step."""
        q = 5 * math.exp(-5 * hit) * math.cos(hit * 14) if hit is not None else math.sin(b * 1.5) * .8; belly = 11 - q
        def f(im):
            line(im, [(40, 38), (62, 37), (72, 38)], skin, 6); line(im, [(40, 34), (58, 29), (70, 38)], skin, 6); ell(im, 72, 35, 3, 5, skin); ell(im, 30, 36, 15, belly, skin); rect(im, 37, 30, 12, 11, suit); ell(im, 11, 36, 7, 7, skin); ell(im, 7, 33, 6, 5, INK); line(im, [(20, 38), (34, 42)], skin, 5)
            if paper: poly(im, [(2, 34), (12, 22), (23, 33), (14, 36)], WHITE); line(im, [(8, 31), (14, 27)], (150, 150, 150)); line(im, [(11, 33), (18, 29)], (150, 150, 150))
            else: rect(im, 9, 33, 8, 3, INK)
        kit.blit(c, kit.outlined((84, 48), f, INK), x - 34, y - 42)

    def owner(self, c, x, y, s, k, b, mad, **kw):
        """Someone who stands about, dancing a little, until it is their thing he stepped on."""
        skin, suit = self.who[k]; j = pulse(b, 4)
        pose = dict(al=(150 + 25 * math.sin(b * 12), 165), ar=(-150, -165 - 20 * math.sin(b * 12)), ll=(10, 0), lr=(-10, 0), up=5 * j) if mad else dict(al=(20 + 30 * j, 60 + 40 * j), ar=(-20 - 30 * j, -30), ll=(6, 0), lr=(-6, 0), up=2 * j)
        person(c, x, y, s, pose, skin=skin, hair=self.who[k + 1][1] if k % 3 == 0 else INK, top=suit, pants=suit, bare=True, line=INK, mouth='o' if mad else 'smile', **kw)

    def people(self, c, cx, b):
        for k in range(14):                                          # those further up the beach, only looking
            x = 40 + k * 112 - cx * .9
            if -40 < x < W + 40 and 40 + k * 112 < SEA * .9 - 60:
                if k % 3 == 0: self.brolly(c, x, 286, 34, *((CORAL, WHITE) if k % 2 else (TEAL, WHITE)), r=26); self.towel(c, x + 4, 288, 18, SUNNY, WHITE)
                elif k % 3 == 1: self.owner(c, x, 284, 3, k, b + k * .5, False, face=1 if b < 28 else -1)
        x = X0 - cx
        if x > -80:                                                  # where it starts: his towel and, beside it, the whole problem
            self.towel(c, x, GY, 34, TEAL, WHITE)
            for q in (0, 9): ell(c, x - 47 + q, GY + 3 + q * .35, 7, 3, CORAL, INK); line(c, [(x - 50 + q, GY + 3 + q * .35), (x - 44 + q, GY + q * .35), (x - 44 + q, GY + 5 + q * .35)], WHITE)
        for k, (kind, h, say) in enumerate(STOPS):
            x, t = XS[k] - cx, 5 + k
            if not -90 < x < W + 90: continue
            hit = b - t if b >= t else None; mad = hit is not None and hit > .3; q = 3 * math.exp(-6 * hit) if hit is not None else 0; skin, suit = self.who[k + 8]
            if kind == 'towel': self.towel(c, x, GY, 34, CORAL, WHITE); self.owner(c, x + 26, GY - 8, 4.4, k, b, mad, face=-1)
            elif kind == 'cooler':
                y = GY + 4; self.owner(c, x + 32, GY - 6, 4.4, k, b, mad, face=-1); rect(c, x - 17, y - 27, 34, 28, INK); rect(c, x - 16, y - 20, 32, 20, CORAL if k < 5 else TEAL); rect(c, x - 16, y - 6, 32, 6, tuple(int(v * .8) for v in (CORAL if k < 5 else TEAL))); rect(c, x - 18, y - 28 + q, 36, 8, INK); rect(c, x - 17, y - 27 + q, 34, 6, WHITE); rect(c, x - 6, y - 15, 12, 5, WHITE)
            elif kind in ('belly', 'paper'): self.towel(c, x + 4, GY + 3, 44, SUNNY if kind == 'belly' else NAVY, WHITE); self.lying(c, x, GY + 3, skin, suit, b, hit, kind == 'paper' and not (hit and hit > .2)); kind == 'paper' and hit and poly(c, [(x - 30 + 14 * hit, GY - 30 - 60 * hit + 30 * hit * hit), (x - 14 + 14 * hit, GY - 36 - 60 * hit + 30 * hit * hit), (x - 10 + 14 * hit, GY - 24 - 60 * hit + 30 * hit * hit)], WHITE, INK) if hit is not None and hit < 3 else None
            elif kind == 'castle': self.owner(c, x + 34, GY + 2, 3.2, k, b, mad, face=-1); self.castle(c, x, GY + 6, hit)
            elif kind == 'melon':
                self.towel(c, x, GY + 2, 40, WHITE, CORAL); self.owner(c, x + 34, GY - 6, 4.4, k, b, mad, face=-1); ell(c, x, GY - 3, 15, 8 if not hit else 5, (34, 128, 74), INK); ell(c, x, GY - 7, 13, 5, (250, 92, 86)); [rect(c, x - 8 + 5 * j, GY - 8 + (j % 2) * 2, 1, 2, INK) for j in range(4)]
                if hit is not None and hit < 1.5: [rect(c, x + (j - 5) * 9 * hit, GY - 8 - 46 * hit * (1 + .3 * (j % 3)) + 52 * hit * hit, 3, 3, (250, 92, 86)) for j in range(11)]
            elif kind == 'ball':
                u = 0 if hit is None else hit; X, Y = x + 55 * u, GY - 9 - 60 * abs(math.sin(min(u, 4) * 1.6)) * math.exp(-.35 * u) * (u > 0); ell(c, X, Y, 13, 13 - q, WHITE, INK)
                for j in range(3): a = b * 2 * (u > 0) + j * 2.09; poly(c, [(X, Y), (X + 11 * math.cos(a), Y + 11 * math.sin(a)), (X + 11 * math.cos(a + .9), Y + 11 * math.sin(a + .9))], (CORAL, SUNNY, TEAL)[j])
            elif kind == 'brolly': self.towel(c, x, GY + 2, 30, SUNNY, WHITE); self.brolly(c, x, GY, 72 - 2 * q, CORAL, WHITE); self.owner(c, x - 4, GY - 4, 4.2, k, b, mad, face=-1)
            elif kind == 'shade':
                op = 1 - ease((b - 17.4) / .5); X = x + 30
                if op > .1: ell(c, x, GY + 1, 34 * op, 7 * op, (196, 142, 96))
                self.brolly(c, X, GY + 2, 78, TEAL, WHITE, open_=op, r=46); self.owner(c, X + 14, GY + 4, 4.6, k, b, False, face=-1)
            if say and hit is not None and hit < 1.05 and kind != 'shade': self.said = (say, x - 24, GY - 142 - 5 * hit)
        s = SHADE_X + 330 - cx
        if -80 < s < W + 80: rect(c, s - 2, GY - 52, 5, 54, INK); rect(c, s - 1, GY - 52, 3, 54, (176, 116, 74)); rect(c, s - 34, GY - 82, 68, 32, INK); rect(c, s - 32, GY - 80, 64, 28, WHITE); text(c, 'SEA', s - 26, GY - 73, NAVY, 2); poly(c, [(s + 14, GY - 73), (s + 26, GY - 66), (s + 14, GY - 59)], CORAL)

    def castle(self, c, x, y, hit):
        a, z = (236, 180, 104), (206, 146, 82)
        if hit is None or hit < 0:
            for dx, w, h in ((-13, 11, 19), (13, 11, 19), (0, 20, 15)): rect(c, x + dx - w / 2 - 1, y - h - 1, w + 2, h + 2, INK); rect(c, x + dx - w / 2, y - h, w, h, a); rect(c, x + dx + w / 2 - 3, y - h, 3, h, z); [rect(c, x + dx - w / 2 + q, y - h - 4, 3, 4, a) for q in range(0, w - 1, 4)]
            rect(c, x - 3, y - 7, 6, 7, INK); rect(c, x, y - 28, 1, 12, INK); poly(c, [(x + 1, y - 28), (x + 9, y - 25), (x + 1, y - 22)], CORAL)
        else:
            poly(c, [(x - 22, y), (x - 10, y - 7), (x + 2, y - 4), (x + 12, y - 8), (x + 23, y)], a, INK)
            for j in range(12):
                if hit < 1.2: rect(c, x + (j - 6) * 14 * hit, y - 12 - 50 * hit * (1 + .2 * (j % 4)) + 60 * hit * hit, 4, 4, z)

    def say(self, c, s, x, y, big=1):
        w = len(s) * 7 * big + 8; x = clamp(x, 14 + w / 2, 236 - w / 2); rect(c, x - w / 2 - 1, y - 5, w + 2, 9 * big + 8, INK); rect(c, x - w / 2, y - 4, w, 9 * big + 6, WHITE); poly(c, [(x - 5, y + 9 * big + 1), (x + 3, y + 9 * big + 1), (x - 6, y + 9 * big + 9)], WHITE); text(c, s, x, y, INK, big, 'c', bold=1)

    def hero(self, c, cx, b, hot):
        x, h, act = self.him(b); x -= cx; y = GY - h; red = (238, 70, 50) if hot > .12 else None; f = int(b * 12) / 12; kw = dict(skin=(246, 196, 156), hair=(84, 50, 36), top=(246, 196, 156), pants=NAVY, bare=True, line=INK, hat='santa', feet=red)
        if b >= 38.6 and x < -40: return
        if act == 'sea':
            if b > 33.2 and x < -60: return
            rel = clamp((b - 28.6) * 2); yy = GY + 26 + 2 * math.sin(b * math.pi / 2); up = 26 * math.exp(-3 * (b - 28)); look = b > 32
            t = b - 28
            for k in range(9):
                q = (t * .5 + k / 9) % 1
                if t < 5: ell(c, x + (24 + 16 * q) * (1 if k % 2 else -1) + 6 * math.sin(k * 2.2 + q * 3), GY + 14 - 120 * q, 8 * (1 - q) + 3, 6 * (1 - q) + 2, WHITE)
            person(c, x, yy + 6 - up, 5, dict(al=(110 if not look else 20, 120 if not look else 60), ar=(-110 if not look else -10, -120 if not look else -30), head=-10 if not look else 0), face=1 if not look else -1, mouth='smile' if not look else 'flat', eyes=True if look or b < 29 else 'shut', **kw)
            Y = int(yy - 10); y0 = max(0, Y); c[y0:y0 + 44, max(0, int(x) - 34):max(0, int(x) + 34)] = (30, 150, 190); rect(c, x - 30, Y - 1, 60, 2, WHITE); rect(c, x - 20 + 3 * math.sin(b * 3), Y + 8, 40, 1, (170, 236, 230)); rect(c, x - 26, Y + 20, 30, 1, (74, 190, 214)); rect(c, x, Y + 32, 26, 1, (74, 190, 214))
            t = b - 28
            for k in range(34):                                      # the splash, and the steam of his feet
                a = -math.pi * (k + .5) / 34; v = 150 * (.6 + .4 * ((k * 7) % 5) / 4); X, Yy = x + math.cos(a) * v * t * .8, GY + 14 + math.sin(a) * v * t + 95 * t * t
                if t < 2.2 and Yy < GY + 20: s = 5 - int(t * 1.5); rect(c, X, Yy, s, s, WHITE if k % 3 else (150, 230, 236))
            return
        if act == 'hop':
            u = b % 1; up = u < .5; pose = dict(lean=8, al=(130 if up else 70, 150 if up else 100), ar=(-100 if up else -60, -130 if up else -90), ll=(70 - 50 * u, -30 + 60 * u), lr=(-30 + 40 * u, -80 + 80 * u)); mouth = 'o'
        elif act == 'ouch': k = int(b * 8) % 2; pose = dict(al=(120, 160), ar=(-120, -160), ll=(60 if k else 0, -30 if k else 0), lr=(0 if k else 50, 0 if k else -40), up=0); mouth = 'o'
        elif act == 'run': pose = walk(f * 3.1, 1.9); pose['lean'] = 14; pose['up'] = 3 * abs(math.sin(f * 3.1 * math.pi)); mouth = 'o'
        elif act == 'leap': pose = dict(lean=30, al=(150, 160), ar=(170, 175), ll=(-40, -60), lr=(-60, -80)); mouth = 'smile'
        elif act == 'rest': pose = dict(al=(20, 30), ar=(-20, -10), head=-12, up=0); mouth = 'smile'
        else: pose = dict(al=(12 + 6 * math.sin(b * 6.28), 50), ar=(-14, 10), head=4 * math.sin(b * 3.14)); mouth = 'smile'
        if act not in ('leap',): ell(c, x, GY + 3, 13 - min(8, h * .08), 3, (206, 150, 96)) if h < 60 else None
        person(c, x, y, 5, pose, face=1, mouth=mouth, eyes=True if act != 'rest' else 'shut', **kw)
        if act == 'run':
            for k in range(8): q = (b * 2.2 + k / 8) % 1; X, Y = x - 8 - 46 * q, GY - 2 - 14 * q * (k % 3); (ell(c, X, Y, 5 * (1 - q) + 1, 5 * (1 - q) + 1, WHITE) if hot < .6 or k % 2 else poly(c, [(X - 6, Y + 3), (X, Y - 14 * (1 - q) - 3), (X + 6, Y + 3)], SUNNY if k % 4 else CORAL, CORAL))
        elif act == 'ouch': [rect(c, x - 14 + 9 * k, GY - 6 - ((b * 3 + k * .3) % 1) * 18, 2, 5, WHITE) for k in range(4)]

    def front(self, c, cx, b):
        """What stands nearest to us, going by faster than the rest."""
        for x, kind, k in self.extra:
            X = (x - cx * 1.5) % 3068 - 90
            if X > min(W + 60, SEA - cx - 110): continue
            a = (CORAL, TEAL, SUNNY, NAVY)[k]; y = 446 + k * 6
            if kind == 'brolly2': self.towel(c, X, y + 10, 56, a, WHITE); self.lying(c, X, y + 8, SKINS[k], a, b + k)
            elif kind == 'towel2': self.towel(c, X, y, 50, a, WHITE); rect(c, X + 10, y - 16, 15, 15, INK); rect(c, X + 11, y - 15, 13, 13, SUNNY); rect(c, X + 13, y - 20, 9, 6, INK)
            elif kind == 'fins': [poly(c, [(X + q, y + 6), (X + q + 5, y - 16), (X + q + 14, y - 18), (X + q + 15, y + 6)], a, INK) for q in (0, 20)]
            else: poly(c, [(X, y - 18), (X + 26, y - 18), (X + 22, y + 6), (X + 4, y + 6)], a, INK); rect(c, X, y - 20, 27, 4, INK); rect(c, X + 1, y - 19, 25, 2, WHITE); line(c, [(X + 2, y - 20), (X + 13, y - 34), (X + 24, y - 20)], INK)

    def words(self, c, cx, b, hot):
        T = 'TitanOne-Regular.ttf'; mid = 123
        if b < 3.4 or b > 38.6: text(c, 'HOT', mid, 66, 0, 58, 'c', T, out=INK, outw=3, shadow=(3, 4, (196, 60, 50)), grad=[(255, 244, 150), (255, 190, 50), (244, 92, 60)], sp=1); text(c, 'SAND', mid, 112, 0, 58, 'c', T, out=INK, outw=3, shadow=(3, 4, (196, 60, 50)), grad=[(255, 244, 150), (255, 190, 50), (244, 92, 60)], sp=1)
        elif b < 33.4 or b < 38:
            back = b > 33.4
            if not back:
                t = self.temp(b); col = WHITE if t < 112 else SUNNY if t < 135 else CORAL; j = math.sin(b * 50) * (hot > .7); n = '%d' % round(t); text(c, 'FEET', 18, 74, WHITE, 2, bold=1, out=INK, outw=2); w = text(c, n, 74 + j, 65, col, 36, 'l', T, out=INK, outw=3); ell(c, 74 + w + 8 + j, 70, 5, 5, INK); ell(c, 74 + w + 8 + j, 70, 3, 3, col)
                rect(c, 16, 97, 214, 12, INK); rect(c, 18, 99, 210, 8, (120, 82, 80)); rect(c, 18, 99, 210 * clamp((t - 60) / 104), 8, col)
        big = lambda s, y, z=44, col=None: text(c, s, mid, y, 0, z, 'c', T, out=INK, outw=3, shadow=(2, 3, INK), grad=col or [WHITE, (255, 226, 120)])
        if 18.4 <= b < 26: k = int(b - 18); big('HOT' if k % 2 == 0 else 'HOT HOT', 128 + (3 if b % 1 < .2 else 0), 46 + 3 * k if k % 2 == 0 else 42, [(255, 236, 130), CORAL])
        elif 28.2 <= b < 32: big('AHHHH'[:3 + int((b - 28.2) * 3)], 128, 50, [WHITE, (120, 220, 230)])
        elif 32.4 <= b < 33.8: big('SANDALS?', 128, 42)
        elif 36.8 <= b < 38.6: big('SANDALS', 80, 44)
        if b >= 37 or b < -1:
            x = X0 - cx - 42; y = GY - 30 - 6 * abs(math.sin(b * math.pi)); poly(c, [(x - 9, y), (x - 4, y), (x - 4, y - 16), (x + 4, y - 16), (x + 4, y), (x + 9, y), (x, y + 12)], CORAL, INK)
        text(c, kit.credit(self.credit, 36, b), mid, 362, INK, 1, 'c', out=(255, 232, 176), outw=1)
