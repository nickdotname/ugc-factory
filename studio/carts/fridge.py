"""OPEN FRIDGE: a text adventure for a four-colour home computer (black, green, red, yellow and nothing else; 180 x 320).
He is not hungry. The parser counts how often he looks, the lemon notices, the fridge has had enough and asks the question. So he tries the freezer."""
import math
import numpy as np
from . import kit
from .kit import bayer, clamp, ell, line, person, poly, rect, text

K, G, R, Y = (0, 0, 0), (60, 214, 78), (238, 66, 50), (255, 236, 84)
W, H = 180, 320
# (beat it starts, who, words, beats it takes)
SAY = [(-2, 'g', 'YOU ARE IN THE KITCHEN.', .1), (-1, 'g', 'YOU ARE NOT HUNGRY.', .1), (.4, 'p', 'OPEN FRIDGE', 1.4), (2, 'g', 'YOU SEE MUSTARD', .7), (2.8, 'g', 'AND ONE LEMON.', .7), (4.6, 'p', 'CLOSE FRIDGE', 1.1), (6.4, 'p', 'OPEN FRIDGE', 1.3), (8, 'g', 'SAME LEMON.', .7),
       (10.4, 'p', 'CLOSE FRIDGE', 1), (12, 'p', 'OPEN FRIDGE', 1.2), (14, 'g', 'IT HAS BEEN 9 SECONDS.', 1.2), (16.5, 'p', 'CLOSE FRIDGE', .9), (17.8, 'p', 'OPEN FRIDGE', .9), (19, 'g', 'THE LEMON IS LOOKING', .9), (20, 'g', 'AT YOU.', .5),
       (22, 'p', 'CLOSE CLOSE CLOSE', .8), (23.8, 'p', 'OPEN FRIDGE', 1), (25, 'g', 'NO.', .1), (26.8, 'p', 'OPEN FRIDGE PLEASE', 1.6), (29, 'g', 'WHAT ARE YOU EVEN', .8), (30, 'g', 'LOOKING FOR?', .7), (32.6, 'p', "I DON'T KNOW", 2.2), (36, 'g', 'IT IS NOT IN HERE.', 1.2), (39, 'p', 'OPEN FREEZER', 1.4), (41, 'g', 'ANOTHER LEMON.', .8)]
SHOT = [(0, 'room'), (2, 'in'), (5.8, 'room'), (8, 'in'), (11.5, 'room'), (14, 'in'), (17.4, 'room'), (19, 'close'), (22.8, 'room'), (25, 'face'), (32.4, 'him'), (36, 'face'), (39, 'room'), (41, 'ice')]


def mix(c, x, y, w, h, a, b, k):
    """A tone between two of the four colours."""
    x, y, x1, y1 = int(x), max(0, int(y)), min(W, int(x + w)), min(H, int(y + h)); m = bayer(W, H)[y:y1, x:x1] < k; c[y:y1, x:x1] = np.where(m[..., None], np.uint8(b), np.uint8(a))


def tone(c, m, a, b, k): t = bayer(W, H) < k; c[m & t] = b; c[m & ~t] = a


class Game:
    W, H, TICKS, FADE = W, H, 44, 0
    MIN_BEAT = .42                                                    # it has to be read: not to the three fastest songs
    CAPTION = 'opening the fridge again'
    SFX = [('key', s + d * k / len(t), .5) for s, w, t, d in SAY if w == 'p' and s > 0 for k in range(len(t))] + [('pick', b, .7) for b in (2, 8, 14)] + [('bump', b, .7) for b in (5.8, 11.5, 17.4, 22.8)] + [('no', 25, 1.), ('no', 19, .5), ('lose', 36.4, .7), ('win', 41, .8)]

    def __init__(self, clock, seed, credit):
        self.credit = credit; n = max(2, round(clock.sec(14) - clock.sec(8))); self.say = [(s, w, t.replace('9 SEC', '%d SEC' % n), d) for s, w, t, d in SAY]      # it counts right

    def draw(self, b, i):
        c = kit.canvas(W, H, Y); k = [s for s, _ in SHOT if s <= b][-1]; name = dict(SHOT)[k]; getattr(self, name)(c, b, b - k)
        if b - k < .5 and b > .5: h = int(148 * clamp((b - k) * 2.6)); rect(c, 0, h, W, 148 - h, K)                    # the machine paints a new picture from the top
        # the words
        rect(c, 0, 146, W, 174, Y); rect(c, 0, 146, W, 13, K); n = sum(1 for s, w, *_ in SAY if w == 'p' and s <= b); text(c, 'SCORE 0 OF 500', 12, 149, Y); text(c, 'TURN %d' % (n + 41), 155, 149, G, align='r')
        log = [v for v in self.say if v[0] <= b][-7:]
        for j, (s, who, t, d) in enumerate(log):
            y = 164 + j * 11; m = int(clamp((b - s) / d) * len(t) + .001); red = t in ('NO.',)
            if who == 'p': rect(c, 0, y - 2, W, 11, R); text(c, '>', 12, y, Y); text(c, t[:m], 22, y, Y)
            else: text(c, t[:m], 12, y, R if red else K, 1)
            if j == len(log) - 1 and int(b * 4) % 2 == 0: rect(c, (22 if who == 'p' else 12) + m * 6, y - (1 if who == 'p' else 0), 5, 8, Y if who == 'p' else K)
        text(c, kit.credit(self.credit, 27, b), 83, 243, K, align='c'); self.keys(c, b)
        return c

    def keys(self, c, b):
        """The keyboard under the screen: the key he hits goes down."""
        rect(c, 0, 254, W, 66, K); hit = None
        for s, w, t, d in self.say:
            if w == 'p' and s <= b < s + d: q = (b - s) / d * len(t); hit = t[min(int(q), len(t) - 1)] if q % 1 < .7 else None
        for r, row in enumerate(('QWERTYUIOP', "ASDFGHJKL'", 'ZXCVBNM,.?')):
            for j, ch in enumerate(row): x, y = 5 + j * 17 + r * 3, 258 + r * 16; dn = ch == hit; mix(c, x, y + 2, 15, 13, G, K, .5); rect(c, x, y + 2 * dn, 15, 12, R if dn else G); text(c, ch, x + 5, y + 2 + 2 * dn, Y if dn else K)
        dn = hit == ' '; rect(c, 38, 307 + dn, 104, 9, R if dn else G)

    # ------------------------------------------------------------ the pictures (180 x 146)
    def room(self, c, b, t):
        for x in range(0, W, 12): mix(c, x, 0, 6, 104, Y, G, .5)
        rect(c, 0, 102, W, 3, K); mix(c, 0, 105, W, 41, Y, R, .5)
        for x in range(-60, W + 60, 24): line(c, [(90 + (x - 90) * .8, 105), (90 + (x - 90) * 1.5, 146)], K)
        for y in (113, 126): line(c, [(0, y), (W, y)], K)
        # a window with the night in it, a clock that says how long this has gone on
        rect(c, 10, 8, 42, 44, K); ell(c, 38, 22, 6, 6, Y); ell(c, 35, 20, 6, 6, K); rect(c, 30, 8, 2, 44, Y); rect(c, 10, 29, 42, 2, Y); kit.line(c, [(9, 7), (52, 7), (52, 52), (9, 52), (9, 7)], K)
        for q, (x, y) in enumerate(((18, 17), (25, 40), (42, 42), (17, 36))):
            if (int(b) + q) % 3: rect(c, x, y, 1, 1, Y)
        ell(c, 75, 50, 11, 11, Y, K); a = b * .9
        line(c, [(75, 50), (75 + 8 * math.sin(a), 50 - 8 * math.cos(a))], K); line(c, [(75, 50), (75 + 5 * math.sin(a / 12 + 5), 50 - 5 * math.cos(a / 12 + 5))], R, 2)
        # the counter and the cat, which has seen this before
        rect(c, 0, 84, 62, 4, K); mix(c, 0, 88, 60, 24, R, K, .25); line(c, [(60, 88), (60, 112)], K); line(c, [(30, 88), (30, 112)], K); rect(c, 24, 96, 2, 6, Y); rect(c, 35, 96, 2, 6, Y); self.cat(c, 26, 84, b)
        # the fridge
        x = 118; rect(c, x - 2, 30, 50, 88, K); mix(c, x, 32, 46, 84, R, R, 0); mix(c, x + 38, 32, 8, 84, R, K, .5); rect(c, x, 58, 46, 2, K); rect(c, x + 4, 42, 3, 12, Y); rect(c, x + 4, 64, 3, 22, Y); rect(c, x + 2, 116, 8, 3, K); rect(c, x + 36, 116, 8, 3, K)
        rect(c, x + 18, 66, 9, 11, Y); line(c, [(x + 20, 70), (x + 24, 70)], K); line(c, [(x + 20, 73), (x + 23, 73)], K); rect(c, x + 21, 65, 3, 2, G); rect(c, x + 14, 40, 3, 3, G); rect(c, x + 22, 46, 3, 3, Y)
        # him, reaching
        go = b % 100; want = any(w == 'p' and s <= b < s + d and 'OPEN' in s2 for s, w, s2, d in SAY); shut = t < 1; r = 80 + 8 * math.sin(int(b * 6)) if want else 55 if shut else 10
        bob = 1 if int(b * 2) % 2 else 0; person(c, 94, 140, 5.6, dict(al=(r, r + 12), ar=(-12, 6), ll=(5, 0), lr=(-7, 0), lean=2 + bob * 2, head=6 if want else 0), face=1, skin=Y, hair=K, top=G, pants=K, shoe=R, line=K, sleeve=G)

    def cat(self, c, x, y, b):
        w = 3 if int(b) % 2 else -3; line(c, [(x - 8, y - 2), (x - 14, y - 6), (x - 14 + w, y - 14)], K, 2); ell(c, x, y - 7, 8, 8, K); ell(c, x + 2, y - 18, 7, 6, K); poly(c, [(x - 4, y - 21), (x - 3, y - 28), (x + 1, y - 23)], K); poly(c, [(x + 8, y - 21), (x + 8, y - 28), (x + 3, y - 23)], K)
        if b % 6 > .3: rect(c, x + 2, y - 19, 2, 2, Y); rect(c, x + 6, y - 19, 2, 2, Y)

    def lemon(self, c, x, y, s, b, eyes=0., ice=False):
        hop = abs(math.sin(b * math.pi)) * s * .10 if not ice else 0; y -= hop; m = np.zeros((H, W), np.uint8); kit.cv2.ellipse(m, (int(x), int(y)), (int(s), int(s * .72)), -12, 0, 360, 1, -1)
        for sg in (-1, 1): poly(m, [(x + sg * s * .8, y - s * .35 - sg * s * .2), (x + sg * s * 1.28, y - sg * s * .25), (x + sg * s * .8, y + s * .4 - sg * s * .2)], 1)
        big = kit.cv2.dilate(m, np.ones((3, 3), np.uint8)); c[(big > 0)] = K; c[m > 0] = Y; sh = m.astype(bool) & ~np.roll(np.roll(m, -int(s * .3), 0), -int(s * .22), 1).astype(bool); tone(c, sh, Y, G if ice else R, .35)
        if eyes > 0:
            for sg in (-1, 1): ell(c, x + sg * s * .30, y - s * .08, s * .20, s * .26 * eyes, Y, K); rect(c, x + sg * s * .30 - s * .07, y - s * .12 + s * .05, max(2, s * .16), max(2, s * .2 * eyes), K)
            line(c, [(x - s * .16, y + s * .36), (x + s * .16, y + s * .36)], K, max(1, int(s * .06)))

    def shelves(self, c, ice=False):
        a, z = (Y, G); mix(c, 0, 0, W, 146, a, z, .28 if not ice else .62); mix(c, 0, 0, 14, 146, a, z, .75); mix(c, W - 14, 0, 14, 146, a, z, .75); rect(c, 13, 0, 1, 146, K); rect(c, W - 14, 0, 1, 146, K)

    def jar(self, c, x, y, s):
        rect(c, x - s * .5 - 1, y - s * 1.6 - 1, s + 2, s * 1.6 + 2, K); rect(c, x - s * .5, y - s * 1.6, s, s * 1.6, Y); rect(c, x - s * .5, y - s * 1.1, s, s * .7, R); rect(c, x - s * .3, y - s * .85, s * .6, max(1, s * .15), Y); poly(c, [(x - s * .35, y - s * 1.6), (x + s * .35, y - s * 1.6), (x + s * .1, y - s * 2.3), (x - s * .1, y - s * 2.3)], R, K)

    def inside(self, c, b, eyes=0., near=1.):
        self.shelves(c)
        ell(c, 90, 30, 13, 7, Y, K); line(c, [(74, 40), (68, 46)], K); line(c, [(106, 40), (112, 46)], K); line(c, [(90, 41), (90, 47)], K)
        for y in (64, 124):
            rect(c, 14, y, W - 28, 3, K)
            for x in range(20, W - 16, 10): rect(c, x, y + 3, 1, 5, G)

    def in_(self, c, b, t): self.inside(c, b); self.jar(c, 56, 124, 17); self.lemon(c, 112, 107, 22, b, eyes=0 if b < 14 or t < 1.6 else .5); self.dust(c, b)

    def dust(self, c, b):
        for k in range(5): a = b * .4 + k * 1.3; rect(c, 90 + 60 * math.sin(a * .7 + k), 48 + (k * 23 + b * 3) % 70, 1, 1, K)      # one fly's worth of life

    def close(self, c, b, t):
        self.shelves(c); rect(c, 0, 128, W, 4, K); s = 46 + 10 * kit.ease(t / 3); self.lemon(c, 90 + 2 * math.sin(b * 6), 94, s, 0, eyes=clamp((t - .8) * 2, 0, 1) if int(b * 3) % 11 else .15)

    def face(self, c, b, t):
        """The fridge, from his height."""
        mix(c, 0, 0, W, 146, Y, G, .4); talk = any(w == 'g' and s <= b < s + d + .1 for s, w, x, d in SAY); sh = 2 * math.sin(b * 40) * math.exp(-5 * t) if b < 27 else 0; rect(c, 18 + sh, 0, 144, 146, K); rect(c, 21 + sh, 0, 138, 146, R); mix(c, 140, 0, 19, 146, R, K, .5); rect(c, 21 + sh, 44, 138, 4, K); rect(c, 29 + sh, 20, 6, 20, Y); rect(c, 29 + sh, 54, 6, 60, Y); soft = b >= 36
        for sg in (-1, 1):
            x = 92 + sg * 24 + sh; ell(c, x, 74, 11, 12 if b % 5 > .25 else 2, Y, K, 2); ell(c, x + (3 if b < 30 and not soft else 0), 77 if not soft else 79, 4, 5 if b % 5 > .25 else 1, K); d = 5 if soft else -6; poly(c, [(x - 13, 58 - sg * d - 2), (x + 13, 58 + sg * -d * -1 - 2), (x + 13, 62 + sg * d - 2), (x - 13, 62 - sg * d - 2)], K)
        o = (3 + 5 * abs(math.sin(b * 9))) if talk else 1.5; ell(c, 92 + sh, 110, 17 if talk else 15, o, K); talk and ell(c, 92 + sh, 111 + o * .4, 9, o * .4, Y)
        rect(c, 128 + sh, 18, 12, 14, Y); line(c, [(131, 22), (136, 22)], K); line(c, [(131, 26), (135, 26)], K); rect(c, 60 + sh, 20, 5, 5, G); rect(c, 74 + sh, 28, 5, 5, Y)

    def him(self, c, b, t):
        """What it sees."""
        for x in range(0, W, 24): mix(c, x, 0, 12, 146, Y, G, .5)
        y = 80 + (1 if int(b * 2) % 2 else 0); poly(c, [(30, 146), (44, 122), (74, 114), (106, 114), (136, 122), (150, 146)], G, K, 2); rect(c, 78, 104, 24, 16, Y); mix(c, 78, 106, 24, 8, Y, R, .4); ell(c, 90, y, 34, 38, Y, K, 2); tone_m = np.zeros((H, W), np.uint8); ell(tone_m, 112, y + 12, 12, 26, 1); tone(c, (tone_m > 0) & (c == np.uint8(Y)).all(2), Y, R, .3)
        poly(c, [(54, y - 4), (54, y - 30), (70, y - 44), (96, y - 48), (118, y - 40), (127, y - 24), (126, y - 4), (118, y - 20), (100, y - 26), (84, y - 20), (70, y - 26), (60, y - 18)], K)
        look = 0 if t < 1.2 else 4 * (1 if int(b * .8) % 2 else -1)
        for sg in (-1, 1): ell(c, 90 + sg * 14, y + 2, 8, 6, (255, 236, 84), K); ell(c, 90 + sg * 14 + look, y + 3, 3, 4, K); line(c, [(90 + sg * 6, y - 11), (90 + sg * 21, y - 6)], K, 2)
        line(c, [(88, y + 8), (86, y + 14), (92, y + 14)], K); line(c, [(80, y + 26), (86, y + 23), (94, y + 23), (100, y + 26)], K, 2)
        if b > 34.6: q = ((b - 34.6) * .8) % 1; ell(c, 104 + 2, y + 10 + q * 40, 2, 3, G, K)

    def ice(self, c, b, t):
        self.shelves(c, True); rect(c, 0, 126, W, 4, K)
        for k in range(12): x = 8 + k * 15; h = 14 + (k * 37) % 23; poly(c, [(x - 7, 0), (x + 7, 0), (x, 34 + h)], Y, K)
        s = 34 + 3 * kit.ease(t); self.lemon(c, 90, 100, s, 0, eyes=clamp((t - .9) * 2), ice=True)
        for k in range(7): x = 90 + (k - 3) * 8; poly(c, [(x - 4, 113), (x + 4, 113), (x, 122 + (k * 5) % 9)], Y, K)                     # it has been here for some time
        for k in range(14): x = (k * 47 + b * 6 * (1 + k % 3)) % W; rect(c, x, (k * 29 + b * 14) % 126, 2, 2, Y if k % 2 else K)
        if t < 1.4: m = math.sin(t * 2.2); [ell(c, 40 + k * 25, 118 - t * 34 + (k % 2) * 10, 13 * m, 9 * m, Y, K) for k in range(5)]


setattr(Game, 'in', Game.in_)
