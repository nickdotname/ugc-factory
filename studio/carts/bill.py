"""THE BILL: an eight-bit role-playing battle (135 x 240, so every pixel is eight wide). Dinner for five. The enemy is the receipt, and it
prints itself longer. The amounts on it add up. One by one the party thinks of something, until there is one left."""
import math, random
import numpy as np
from . import kit
from .kit import art, blit, clamp, ease, ell, lerp, line, poly, pulse, rect, text

W, H = 135, 240
K, PAPER, SHADE, SKY, SKY2, RED, GREEN, GOLD, BLUE = (24, 20, 28), (252, 250, 240), (206, 200, 196), (255, 176, 140), (250, 146, 122), (226, 52, 60), (60, 170, 90), (250, 200, 60), (60, 110, 220)
ITEMS = [('NACHOS', 1400), ('STEAK', 4200), ('STEAK', 4200), ('SALAD', 1300), ('OYSTERS', 3800), ('WINE', 5200), ('WATER??', 900), ('BREAD', 400)]; SUM = sum(v for _, v in ITEMS); TIP = SUM * 22 // 100; CAKE = 1100; TOTAL = SUM + TIP + CAKE
# (beat, words in at most two lines of 17 letters)
SAY = [(0, 'THE BILL|APPEARS!'), (4, 'SAM: I ONLY|HAD A SALAD'), (6.4, 'SAM USED|TECHNICALLY'), (8, 'THE BILL USED|SERVICE 22 %'), (11, "KIM: I DIDN'T|DRINK"), (13.2, 'KIM IS AT|THE BAR'), (15, 'TOM FORGOT|HIS WALLET'), (17.4, 'TOM FORGETS|EVERY TIME'), (19, 'THE BILL USED|SPLIT 5 WAYS'), (21.2, 'NOBODY CAN|DIVIDE BY 5'), (23, 'JO: BATHROOM|BRB'), (25, 'AND A SLICE|OF CAKE'), (27, 'ONLY YOU|REMAIN'), (29, "YOU USED|I'LL GET IT"), (32, 'IT IS SUPER|EFFECTIVE'), (34.4, 'THEY WILL PAY|YOU BACK'), (37.4, 'THEY DID NOT|PAY YOU BACK')]
WHO = [('SAM', (70, 160, 90), 6.4, 'h'), ('KIM', (226, 90, 150), 13.2, 'l'), ('YOU', (60, 110, 220), 99, 'c'), ('TOM', (240, 150, 40), 17.4, 'h'), ('JO', (140, 90, 60), 23.6, 'b')]
HERO = '''
...kkkkkk...
..khhhhhhk..
.khhhhhhhhk.
.khsshhsshk.
.khskssksk..
.kssssssssk.
..ksssssk...
.kttttttttk.
kttttttttttk
kstttttttsk.
.kttttttttk.
..kppppppk..
..kppkkppk..
..kpk..kpk..
.kkkk..kkkk.
'''


class Game:
    W, H, TICKS, FADE = W, H, 40, 6
    MIN_BEAT = .42                                                    # it has to be read: not to the three fastest songs
    CAPTION = 'dinner for five, one wallet'
    SFX = [('no', 0, .7)] + [('key', 1 + k * .32, .7) for k in range(8)] + [('hop', b, .6) for b in (6.4, 13.2, 17.4, 23.6)] + [('crash', 8.6, .7), ('crash', 19.6, .7), ('pick', 25.6, .6), ('lose', 27, .5), ('pick', 29, .8), ('crash', 31, 1.), ('win', 32, 1.), ('win', 34.4, .5), ('lose', 37.4, .8)]

    def __init__(self, clock, seed, credit): self.credit = credit; self.kids = [art(HERO, dict(k=K, h=h, s=s, t=t, p=(60, 60, 90))) for (_, t, _, _), h, s in zip(WHO, ((110, 60, 40), (40, 30, 40), (90, 56, 40), (236, 190, 90), (30, 26, 30)), ((250, 200, 160), (240, 180, 140), (250, 206, 170), (250, 210, 180), (150, 96, 66)))]

    def cost(self, b): return sum(v for k, (_, v) in enumerate(ITEMS) if b >= 1 + k * .32) + (int(TIP * clamp((b - 8.6) / 1.4))) + CAKE * (b >= 25.6) if b < 31.4 else int(TOTAL * (1 - ease((b - 31.4) / 1.6)))

    def draw(self, b, i):
        c = kit.canvas(W, H, SKY); shook = [t for t in (0, 8.6, 19.6, 31) if 0 <= b - t < .7]; sh = int(round(3 * math.exp(-5 * (b - shook[-1])) * math.sin(b * 50))) if shook else 0
        for k in range(12): y = 6 + k * 9; rect(c, 0, y, W, 2 + k // 3, SKY2)                                  # a restaurant at six in the evening, as far as the machine can tell
        for x in (14, 121): rect(c, x, 0, 1, 40 + 4 * (x > 99), K); y = 40 + 4 * (x > 99) + 0; poly(c, [(x - 8, y + 7), (x + 8, y + 7), (x + 4, y), (x - 4, y)], RED, K); rect(c, x - 2, y + 8, 5, 2, GOLD)
        rect(c, 0, 128, W, 24, (180, 84, 74)); rect(c, 0, 128, W, 1, K); [rect(c, x + (y % 2) * 4, 130 + y * 4, 4, 4, (206, 106, 86)) for y in range(6) for x in range(0, W, 8)]
        self.foe(c, b, sh); self.party(c, b); self.box(c, b); return np.roll(c, sh, 1) if sh and b < 30 else c

    def foe(self, c, b, sh):
        """The receipt: a face, then everything you ate."""
        gone = clamp((b - 31.6) / 1.6); n = sum(b >= 1 + k * .32 for k in range(8)) + 2 * (b >= 8.6) + (b >= 25.6); h = 40 + 7 * n if n else 36; h = int(lerp(h, 0, ease(gone))); w = 62; x = 67 - w // 2 + int(2 * math.sin(b * math.pi)); y = 30 + int(2 * abs(math.sin(b * math.pi / 2))); atk = 0
        for t in (8, 19): atk = max(atk, math.sin(clamp((b - t) / 1.) * math.pi))
        y += int(10 * atk)
        if h < 6: return
        top = 126 - h if 30 + h > 126 else y; top = min(top, y) if h < 96 else y - (h - 92); rect(c, x + 3, top + 3, w, h, (190, 100, 90)); rect(c, x - 1, top, w + 2, h, K); rect(c, x, top, w, h, PAPER)
        for q in range(0, w, 6): poly(c, [(x + q, top + h - 1), (x + q + 6, top + h - 1), (x + q + 3, top + h + 4)], PAPER); line(c, [(x + q, top + h), (x + q + 3, top + h + 4), (x + q + 6, top + h)], K)
        if 29.8 < b < 31.4 and int(b * 6) % 2: rect(c, x, top, w, h, GOLD)
        fy = max(top + 4, 28); mad = b < 29; blink = b % 5 < .2
        rows = [(a, '%d' % (v // 100)) for a, v in ITEMS][:sum(b >= 1 + k * .32 for k in range(8))] + ([('SERVICE', '%d' % (TIP // 100))] if b >= 8.6 else []) + ([('CAKE', '11')] if b >= 25.6 else [])
        for k, (a, v) in enumerate(rows):
            yy = top + 32 + k * 8
            if fy + 25 < yy < top + h - 6: hot = a in ('SERVICE', 'CAKE'); text(c, a, x + 3, yy, RED if hot else K); text(c, v, x + w - 2, yy, RED if hot else K, align='r')
        rect(c, x, fy - 4, w, 28, PAPER)
        for s in (-1, 1): ex = x + w // 2 + s * 13; rect(c, ex - 5, fy + 4, 11, 9 if not blink else 2, K); (not blink) and rect(c, ex - 2 + (2 if int(b) % 2 else -1), fy + 7, 4, 5, RED); poly(c, [(ex - 7, fy + 2 - s * (-3 if mad else 3)), (ex + 7, fy + 2 + s * (-3 if mad else 3)), (ex + 7, fy + 4 + s * (-3 if mad else 3)), (ex - 7, fy + 4 - s * (-3 if mad else 3))], K)
        o = 3 + int(3 * atk) + (int(b * 4) % 2 if b < 4 else 0); rect(c, x + 18, fy + 16, w - 36, o + 2, K); [rect(c, x + 19 + q * 5, fy + 16, 3, 2, PAPER) for q in range(5)]

    def party(self, c, b):
        for k, ((name, col, out, how), spr) in enumerate(zip(WHO, self.kids)):
            x, y = 9 + k * 24, 133; t = b - out; me = name == 'YOU'
            if 32 <= b < 34.4 or (b >= 34.4 and not me and b < 37.2): t = -1; y -= int(5 * abs(math.sin(b * math.pi)))      # everybody is back for the victory
            elif b >= 37.2 and not me: t = (b - 37.2) * 1.4; how = 'h'
            elif me and 29 <= b < 31.6: y -= int(34 * math.sin(clamp((b - 29.6) / 1.6) * math.pi))
            else: y -= int(b + k * .2) % 2
            if t > 1.6: continue
            if t > 0: x += int((-40 if k < 2 else 40) * t * (1.4 if how == 'h' else 1)); y -= int(3 * abs(math.sin(t * 9)))
            blit(c, spr, x, y)
            if 0 <= b - 27 < 2 and me: text(c, '!', x + 4, y - 11, RED, 1, bold=1, out=PAPER)
        for t in (8.6, 19.6):                                         # what it throws
            if 0 <= b - t < 1:
                for q in range(9): u = b - t; X, Y = 67 + (q - 4) * 14 * u, 90 + 50 * u; rect(c, X, Y, 9, 6, K); rect(c, X + 1, Y + 1, 7, 4, GREEN); rect(c, X + 4, Y + 2, 1, 2, PAPER)

    def box(self, c, b):
        rect(c, 0, 152, W, 88, K); rect(c, 3, 155, W - 14, 32, PAPER); rect(c, 4, 156, W - 16, 30, K); rect(c, 6, 158, W - 20, 26, PAPER)
        s = [q for q in SAY if q[0] <= b][-1]; m = int((b - s[0]) * 26) if s[0] else 99
        for j, l in enumerate(s[1].split('|')): text(c, l[:max(0, m)], 9, 162 + 11 * j, K); m -= len(l)
        if int(b * 2) % 2: poly(c, [(111, 178), (117, 178), (114, 182)], RED)
        v = self.cost(b); t = '$%d.%02d' % (v // 100, v % 100)
        rect(c, 3, 190, W - 14, 26, PAPER); rect(c, 4, 191, W - 16, 24, K); text(c, 'TOTAL', 9, 194, GOLD); text(c, t, 117, 194, RED if v > SUM and b < 31 else PAPER, align='r', bold=1)
        n = sum(1 for _, _, o, _ in WHO if b < o) if b < 32 else 5 if b < 37.2 else 1; text(c, 'PARTY', 9, 204, GOLD); [rect(c, 48 + k * 9, 204, 7, 7, (GREEN if k < n else (70, 64, 76))) for k in range(5)]
        for y in range(218, 240, 4): rect(c, (y // 4 % 2) * 4, y, W, 2, (50, 42, 54))
        cr = kit.credit(self.credit, 19, b); rect(c, 0, 217, W, 11, K); text(c, cr, 62, 219, SHADE, align='c')
