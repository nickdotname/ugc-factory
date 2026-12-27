"""ONE WASHER SPINS BACKWARDS: a wall of washing machines, every drum a quarter turn a beat, one the other way. They shake on the snare's beats."""
from kit import *

TILES = {'aqua': ((206, 240, 240), (168, 218, 224), (250, 92, 120)), 'pink': ((255, 214, 220), (244, 184, 198), (54, 132, 214)), 'lemon': ((255, 240, 184), (244, 220, 140), (232, 88, 70))}
CLOTHES = [(236, 70, 84), (250, 186, 60), (66, 160, 232), (112, 200, 122), (172, 108, 222), (255, 140, 178), (250, 248, 240), (44, 62, 120), (255, 122, 58), (84, 206, 200)]
COLS, ROWS, CW, CH, X0, Y0 = 5, 6, 64, 63, 20, 142
R = 20


def body(col):
    s, d = sheet(62, 61); d.rounded_rectangle((0, 0, 61, 60), 4, fill=col); d.rectangle((0, 54, 61, 60), fill=dark(col, .22)); d.rectangle((57, 4, 61, 56), fill=dark(col, .12)); d.rectangle((3, 2, 58, 11), fill=dark(col, .1)); d.rectangle((3, 2, 24, 10), fill=(44, 52, 74))
    d.ellipse((46, 3, 54, 11), fill=dark(col, .45)); d.ellipse((47, 3, 53, 9), fill=light(col, .8)); d.line([(50, 4), (50, 6)], fill=INK)
    d.ellipse((30 - R - 4, 34 - R - 3, 30 + R + 4, 34 + R + 4), fill=dark(col, .34)); d.ellipse((30 - R - 3, 34 - R - 3, 30 + R + 3, 34 + R + 3), fill=(214, 220, 230)); d.ellipse((30 - R - 1, 34 - R - 1, 30 + R + 1, 34 + R + 1), fill=(120, 130, 150))
    return s


class Washers(Scene):
    CLAIM = ('ONE WASHER SPINS', 'BACKWARDS')

    def plan(self, r, K):
        self.tile = TILES[K.pick('colour', list(TILES), r)]; self.odd = (r.randrange(1, ROWS - 1), r.randrange(0, COLS)); self.answer = str(self.odd[0] * COLS + self.odd[1] + 1)
        self.load = {}
        for a in range(ROWS):
            for c in range(COLS):
                cols = r.sample(CLOTHES, 5); g = [(k * 72 + r.uniform(-16, 16), r.uniform(8, 13), r.uniform(6, 9), cols[k], r.choice(['shirt', 'ball', 'ball', 'sock'])) for k in range(5)]; self.load[a, c] = (r.randrange(8) * 45.0, g, r.uniform(0, .12))
        self.bodies = [body(c) for c in ((250, 250, 252), (240, 244, 250))]; self.bg = self.back(); m = Image.new('L', (2 * R + 1, 2 * R + 1), 0); ImageDraw.Draw(m).ellipse((0, 0, 2 * R, 2 * R), fill=255); self.hole = m

    def back(self):
        im = Image.new('RGB', (LW, LH), self.tile[0]); d = ImageDraw.Draw(im)
        for y in range(0, 540, 18): d.line([(0, y), (LW, y)], fill=self.tile[1]); [d.line([(x, y), (x, y + 18)], fill=self.tile[1]) for x in range(0, LW + 1, 18)]
        d.rectangle((0, 520, LW, LH), fill=(92, 98, 124))
        for y in range(6):                                                       # the chequered floor, going away
            for x in range(-1, 13): w = 30 + y * 5; q = 180 + (x - 6) * w; d.polygon([(q, 526 + y * 20), (q + w, 526 + y * 20), (180 + (x - 5) * (w + 5), 546 + y * 20), (180 + (x - 6) * (w + 5), 546 + y * 20)], fill=(236, 238, 244) if (x + y) % 2 else (58, 64, 92))
        d.rectangle((X0 - 6, Y0 - 6, X0 + COLS * CW + 3, Y0 + ROWS * CH + 6), fill=(70, 78, 104)); return im

    def drum(self, c, th, load, b):
        """What is behind the glass: the drum's three fins and the washing, all turned by th; the pieces fall a little towards the bottom."""
        im = Image.new('RGB', (2 * R + 1, 2 * R + 1), (34, 44, 74)); d = ImageDraw.Draw(im)
        for k in range(12): a = math.radians(th + k * 30); d.point((R + 17 * math.cos(a), R + 17 * math.sin(a)), fill=(92, 108, 150))
        for k in range(3): a = math.radians(th + 36 + k * 120); d.line([(R + 11 * math.cos(a), R + 11 * math.sin(a)), (R + 20 * math.cos(a), R + 20 * math.sin(a))], fill=(148, 162, 196), width=3)
        for g, dist, size, col, what in load:
            a = math.radians(th + g); x, y = R + dist * math.cos(a), R + dist * math.sin(a) + 1; ca, sa = math.cos(a), math.sin(a); P = lambda *q: [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in q]
            if what == 'shirt': d.polygon(P((-8, -7), (8, -7), (9, -1), (5, 0), (5, 8), (-5, 8), (-5, 0), (-9, -1)), fill=dark(col, .3)); d.polygon(P((-7, -6), (7, -6), (8, -2), (4, -1), (4, 7), (-4, 7), (-4, -1), (-8, -2)), fill=col)
            elif what == 'sock': d.line(P((-6, -5), (2, -5), (2, 6)), fill=dark(col, .3), width=7); d.line(P((-5, -5), (2, -5), (2, 5)), fill=col, width=5); d.line(P((1, 5), (4, 5)), fill=light(col, .6), width=2)
            else: d.ellipse((x - size, y - size, x + size, y + size), fill=dark(col, .3)); d.ellipse((x - size + 1, y - size + 1, x + size - 1, y + size - 2), fill=col); d.arc((x - size + 2, y - size + 2, x + size - 2, y + size - 2), 180 + th, 260 + th, fill=light(col, .5))
        d.arc((3, 3, 2 * R - 3, 2 * R - 3), 195, 255, fill=(230, 244, 255), width=2); return im

    def draw(self, im, d, i):
        b = self.beat(i); im.paste(self.bg, (0, 0)); k = math.floor(b); u = b - k
        d.rounded_rectangle((20, 36, 340, 122), 8, fill=INK); d.rounded_rectangle((23, 39, 337, 119), 6, fill=self.tile[2]); [d.ellipse((29 + q * 15.7, 42 if e else 113, 32 + q * 15.7, 45 if e else 116), fill=(255, 250, 200) if (q + k + e) % 2 else dark(self.tile[2], .3)) for q in range(20) for e in (0, 1)]
        [text(im, l, LW // 2, 54 + 29 * q, 3, PAPER, edge=dark(self.tile[2], .75)) for q, l in enumerate(self.CLAIM)]
        for r in range(ROWS):
            for c in range(COLS):
                start, load, lag = self.load[r, c]; s = -1 if (r, c) == self.odd else 1; v = b - lag; q = math.floor(v); th = start + s * 90 * (q + ease((v - q) / .7)); x, y = X0 + c * CW, Y0 + r * CH; no = r * COLS + c + 1
                if k % 2 and u < .35: x += (1 if int(u * 24) % 2 else -1)                                     # the shake
                put(im, self.bodies[(r + c) % 2], x, y); text(im, str(no), x + 14, y + 3, 1, (120, 255, 190)); d.rectangle((x + 30, y + 5, x + 32, y + 7), fill=(255, 84, 84) if k % 2 else (96, 220, 130)); im.paste(self.drum(d, th, load, b), (x + 30 - R, y + 34 - R), self.hole)
        self.small_credit(im, 598, PAPER, edge=INK)
