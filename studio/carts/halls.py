"""THE HALLWAY: a one-on-one fighting game (360 x 640, big figures, a crowd that bobs) about two people who meet in a corridor and both step
the same way. Red is Dylan, blue is Nick. Health is patience. Every beat is a dodge; both always pick the same side. Nobody can win, so they
both take the stairs."""
import math, random
import numpy as np
from . import kit
from .kit import clamp, ease, ell, lerp, line, person, poly, pulse, rect, text

W, H = 360, 640
INK, MINT, MINT2, CARPET, CARPET2, CREAM, RED, BLUE, GOLD, WOOD = (34, 30, 52), (178, 226, 200), (150, 206, 180), (238, 128, 62), (214, 104, 46), (252, 246, 228), (222, 52, 44), (44, 120, 226), (255, 206, 60), (176, 112, 70)
FAT, TALL = 'TitanOne-Regular.ttf', 'Anton-Regular.ttf'
DODGE = [5 + k for k in range(8)] + [20 + k * .5 for k in range(12)]    # each time, both of them step to the same side
CALLS = [(13, 'SORRY', 'SORRY'), (15.4, 'YOU GO', 'YOU GO'), (17.8, 'NO, YOU', 'NO, YOU')]


class Game:
    W, H, TICKS, FADE = W, H, 40, 8
    CAPTION = 'two people, one hallway'
    SFX = [('bell', 2, .8)] + [('hop', b, .55) for b in DODGE] + [('pick', b, .6) for b, _, _ in CALLS] + [('crash', b + 1.2, .7) for b, _, _ in CALLS] + [('no', 26, .8), ('bell', 28, .8), ('lose', 28.4, .5), ('clack', 34, .7), ('bell', 37, .9)]

    def __init__(self, clock, seed, credit): self.credit = credit; r = random.Random(seed + 1); self.crowd = [(18 + k * 30 + r.uniform(-5, 5), r.choice(((246, 200, 160), (170, 112, 76), (224, 164, 118), (118, 76, 54))), r.choice((GOLD, (240, 240, 236), (120, 190, 210), (230, 150, 160), (150, 170, 90))), r.choice(((60, 40, 40), (160, 96, 50), (30, 28, 36), (226, 190, 110))), r.random()) for k in range(12)]

    def lane(self, b):
        """Which side both are on: -1 the wall, 1 the window. They always agree."""
        n = sum(1 for t in DODGE if t <= b); s = -1 if n % 2 else 1; t = max([q for q in DODGE if q <= b] or [-9]); gap = .5 if b > 19.5 else 1.; u = ease((b - t) / (.42 * gap)); return lerp(-s, s, u) if n else 0., (b - t) / gap if n else 9

    def draw(self, b, i):
        stairs = 33 <= b; c = kit.canvas(W, H, MINT); cx = 8 * math.sin(b * .4); (self.steps if stairs else self.hall)(c, b, cx); y, t = self.lane(b)
        if stairs: self.meet(c, b)
        else: self.fight(c, b, y, t)
        self.hud(c, b, t); s = [q for q in [a + 1.2 for a, _, _ in CALLS] + [26.] if 0 <= b - q < .5]; return np.roll(c, int(5 * math.exp(-6 * (b - s[0])) * math.sin(b * 60)), 1) if s else c

    # ------------------------------------------------------------ where
    def hall(self, c, b, cx):
        rect(c, 0, 0, W, 352, MINT); [rect(c, x + cx * .5, 130, 1, 222, MINT2) for x in range(-20, 400, 24)]; rect(c, 0, 130, W, 2, INK); rect(c, 0, 300, W, 52, MINT2); rect(c, 0, 298, W, 4, CREAM)
        for k, x in enumerate((20, 254)):
            x += cx * .5; rect(c, x - 3, 178, 82, 175, INK); rect(c, x, 181, 76, 172, WOOD); rect(c, x + 8, 190, 60, 70, (150, 92, 56)); rect(c, x + 14, 196, 48, 40, INK); rect(c, x + 16, 198, 44, 36, (196, 226, 236)); ell(c, x + 66, 278, 4, 4, GOLD, INK); text(c, ('4B', '4C')[k], x + 38, 244, CREAM, 2, 'c')
        x = 134 + cx * .5; rect(c, x, 184, 92, 60, INK); rect(c, x + 3, 187, 86, 54, CREAM); text(c, 'PLEASE', x + 46, 194, INK, 2, 'c'); text(c, 'WALK', x + 46, 214, RED, 2, 'c'); rect(c, x + 18, 150, 56, 24, INK); rect(c, x + 20, 152, 52, 20, (40, 150, 90)); text(c, 'EXIT', x + 46, 155, CREAM, 2, 'c')
        for k, (x, skin, top, hair, ph) in enumerate(self.crowd):          # they have come out to see
            come = 3 + k * 1.1
            if b < come: continue
            u = ease((b - come) / 1.); j = 6 * abs(math.sin((b + ph * .3) * math.pi)); up = b > 13 and (k + int(b)) % 3 == 0; person(c, x + cx * .6, 372 + 70 * (1 - u) - j + 4 * (k % 2), 7., dict(al=(150, 170) if up else (30, 110), ar=(-20, -100)), face=1 if x < 180 else -1, skin=skin, hair=hair, top=top, pants=(70, 74, 110), line=INK, mouth='o' if up else 'smile')
        rect(c, 0, 352 + 24, W, 300, CARPET); rect(c, 0, 376, W, 3, INK); [rect(c, (x * 46 + (y % 2) * 23 + cx) % 414 - 40, 388 + y * 26 + y * y, 24 + y * 2, 9 + y, CARPET2) for y in range(9) for x in range(9)]

    def steps(self, c, b, cx):
        """The stairs. Cream, a red rail, and the same problem."""
        rect(c, 0, 0, W, H, (240, 220, 186)); [rect(c, 0, y, W, 1, (226, 202, 164)) for y in range(130, 400, 16)]; rect(c, 128, 150, 104, 90, INK); rect(c, 131, 153, 98, 84, (150, 206, 236)); rect(c, 178, 153, 4, 84, INK); ell(c, 160, 190, 16, 8, CREAM); text(c, 'STAIRS', 180, 258, (150, 96, 70), 3, 'c')
        for k in range(12):
            y = 384 + k * 22; w = 100 + k * 17; rect(c, 180 - w, y, 2 * w, 23, INK); rect(c, 180 - w + 2, y + 2, 2 * w - 4, 7, (250, 240, 214)); rect(c, 180 - w + 2, y + 9, 2 * w - 4, 13, (206, 170, 128))
        for s in (-1, 1): line(c, [(180 + s * 96, 330), (180 + s * 250, 560)], INK, 13); line(c, [(180 + s * 96, 330), (180 + s * 250, 560)], RED, 9); [line(c, [(180 + s * (96 + 38 * q), 334 + 57 * q), (180 + s * (96 + 38 * q), 384 + 62 * q)], INK, 4) for q in range(4)]

    # ------------------------------------------------------------ who
    def man(self, c, who, x, y, s, pose, face, mouth='flat', back=False):
        ell(c, x, y + 3, s * 3.6, s * 1.1, (150, 70, 40)); person(c, x, y, s, pose, face=face, skin=(246, 204, 168), hair=(84, 56, 44), top=RED if who else BLUE, pants=(54, 60, 96), shoe=CREAM, line=INK, hat='santa' if who else 'elf', mouth=mouth, back=back)

    def fight(self, c, b, lane, t):
        gap = 62.; y = 478 + 34 * lane; bump = 0; far = 0.
        if b < 4: far = 1 - ease(b / 3.8)
        for k, who in ((-1, 1), (1, 0)):
            x = 180 + k * (gap + 74 * far); f = -k; pose = dict(al=(40, 95), ar=(-30, 70), ll=(16, -6), lr=(-22, -30), lean=5, up=3 * pulse(b)); mouth = 'flat'; s = 14.5 + 1.1 * lane
            if b < 3.8: pose = kit.walk(b * 2, 1.); mouth = 'smile'
            elif t < .5: pose = dict(al=(120, 100), ar=(-90, -60), ll=(40, -30), lr=(-34, -60), lean=-10, up=14 * math.sin(t * 2 * math.pi)); mouth = 'o'
            for a, l, r in CALLS:
                u = b - a
                if 0 <= u < .5: pose = dict(al=(-40, 40), ar=(-60, 20), ll=(26, -10), lr=(-30, -40), lean=-14); mouth = 'flat'
                elif .5 <= u < 1.4: pose = dict(al=(92, 90), ar=(84, 92), ll=(40, 0), lr=(-36, -20), lean=16); mouth = 'o'
                elif 1.4 <= u < 2: pose = dict(al=(30, 20), ar=(-30, -10), ll=(16, 0), lr=(-20, -20), lean=-22); x += k * 10 * math.sin((u - 1.4) * 5)
            if 26 <= b < 28: pose = dict(al=(6, 4), ar=(-6, -4), ll=(6, 0), lr=(-6, 0), head=12, lean=6); mouth = 'flat'; x -= k * 8 * ease(b - 26)
            if b >= 28: u = b - 28; pose = kit.walk(u * 2.2, 1.2) if u > .7 else dict(al=(10, 10), ar=(-10, -10)); f = k if u > .7 else f; x += k * max(0, u - .7) ** 1.3 * 46
            self.man(c, who, x, y, s, pose, f, mouth)
        for a, l, r in CALLS:                                            # manners, thrown
            u = (b - a - .5) / .7
            if 0 <= u < 1:
                for k, w in ((-1, l), (1, r)):
                    X, Y = 180 + k * lerp(100, 66, ease(u)), y - 206; col = RED if k < 0 else BLUE; [ell(c, X + k * (52 + 13 * q), Y + 5 * math.sin(b * 20 + q), 11 - 3 * q, 10 - 3 * q, col, INK) for q in range(3)]; ell(c, X, Y, 60, 25, INK); ell(c, X, Y, 57, 22, CREAM); text(c, w, X, Y - 13, col, 30 if len(w) < 7 else 27, 'c', TALL)
            elif 1 <= u < 1.7: n = 12; r2 = 28 + 60 * (u - 1); poly(c, [(180 + math.cos(q * math.pi / n) * r2 * (1 if q % 2 else .55), y - 206 + math.sin(q * math.pi / n) * r2 * (1 if q % 2 else .55)) for q in range(2 * n)], GOLD, INK, 2)

    def meet(self, c, b):
        u = ease((b - 33.4) / 3.2)
        for k, who in ((-1, 1), (1, 0)): x = 180 + k * lerp(250, 60, u); y = 470 - 6 * abs(math.sin(b * math.pi)) * (u < 1); self.man(c, who, x, y, 14.5, kit.walk(b * 2, 1.) if u < 1 else dict(al=(40, 95), ar=(-30, 70), ll=(16, -6), lr=(-22, -30), lean=5, up=3 * pulse(b)), -k, 'smile' if u < .9 else 'o')

    # ------------------------------------------------------------ the score
    def hud(self, c, b, t):
        n = sum(1 for q in DODGE if q <= b) if b < 33 else 0; p = 1. - .035 * min(n, 8) - .045 * max(0, n - 8) - .05 * sum(1 for a, _, _ in CALLS if b > a + 1.2) if b < 33 else 1.
        rect(c, 0, 0, W, 72, INK); [rect(c, x, 66, 10, 6, GOLD) for x in range(0, W, 20)]
        for k, name, col in ((0, 'DYLAN', RED), (1, 'NICK', BLUE)):
            x0, w = (20, 116) if k == 0 else (190, 116); rect(c, x0 - 2, 86, w + 4, 18, INK); rect(c, x0, 88, w, 14, (120, 40, 50)); z = max(2, int(w * p)); rect(c, x0 if k else x0 + w - z, 88, z, 14, GOLD if p > .3 or int(b * 4) % 2 else CREAM); rect(c, x0 if k else x0 + w - z, 88, z, 4, (255, 236, 150)); text(c, name, x0 if k == 0 else x0 + w, 108, col, 20, 'l' if k == 0 else 'r', TALL, out=CREAM, outw=2)
        rect(c, 143, 82, 40, 34, INK); rect(c, 145, 84, 36, 30, CREAM); text(c, '%02d' % max(0, 99 - int(b * 2) if b < 33 else 99), 163, 87, INK, 27, 'c', TALL)
        rect(c, 0, 131, W, 13, CREAM); text(c, kit.credit(self.credit, 46, b), 163, 134, INK, 1, 'c')
        big = lambda s, y, z, col: text(c, s, 163, y, 0, z, 'c', FAT, out=INK, outw=4, shadow=(3, 4, INK), grad=[CREAM, col])
        if b < 2 or b >= 39.4: big('ROUND 1', 152, 58, GOLD)
        elif b < 3.6: big('WALK!', 152, 74 - int(8 * clamp(b - 2)), RED)
        elif 5 <= b < 13 or 20 <= b < 26: k = int(5 * math.exp(-5 * t)); big('SAME WAY', 152 - k, 46, CREAM); big('X %d' % n, 198 - k, 46 + k, GOLD)
        elif 26 <= b < 28: big('...', 146, 70, CREAM)
        elif 28 <= b < 30.4: big('DRAW', 154, 76, GOLD)
        elif 30.4 <= b < 33: big('BOTH TAKE', 154, 42, CREAM); big('THE STAIRS', 198, 42, CREAM)
        elif 36.4 <= b < 39.4: big('ROUND 2', 150, 58, RED)
        rect(c, 0, 590, W, 50, INK); [rect(c, x, 590, 10, 6, GOLD) for x in range(0, W, 20)]
