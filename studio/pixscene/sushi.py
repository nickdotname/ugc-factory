"""ONE SUSHI IS STILL ALIVE: plates riding a belt that winds across the counter. On the beat every plate hops; every other beat one piece opens
its eyes for a moment, looks round and shuts them again."""
from kit import *

WOODS = {'maple': ((226, 172, 110), (200, 142, 84)), 'black': ((58, 52, 66), (42, 38, 52)), 'jade': ((96, 170, 146), (74, 142, 124))}
PLATES = [(246, 244, 238), (236, 86, 84), (76, 140, 214), (250, 196, 76), (112, 186, 132), (222, 140, 190)]
KINDS = ['salmon', 'tuna', 'shrimp', 'egg', 'maki', 'cucumber', 'roe', 'onigiri']
RICE, NORI = (252, 250, 242), (34, 44, 46)
ROWS, RH, Y0, X0, X1 = 6, 66, 164, 62, 298


def piece(kind):
    s, d = sheet(34, 30); top = {'salmon': (255, 140, 84), 'tuna': (222, 58, 74), 'shrimp': (255, 170, 130), 'egg': (255, 214, 84)}
    if kind in top:
        c = top[kind]; d.rounded_rectangle((4, 14, 29, 26), 5, fill=RICE); d.rounded_rectangle((4, 21, 29, 26), 4, fill=(222, 218, 206)); d.rounded_rectangle((2, 6, 31, 18), 6, fill=c); d.rounded_rectangle((4, 14, 29, 18), 3, fill=dark(c, .18))
        if kind in ('salmon', 'tuna'): [d.line([(x, 7), (x - 4, 13)], fill=light(c, .55 if kind == 'salmon' else .25), width=2) for x in (10, 17, 24)]
        if kind == 'shrimp': [d.line([(x, 6), (x, 16)], fill=(240, 96, 70), width=2) for x in (8, 14, 20)]; d.polygon([(27, 8), (33, 3), (33, 14)], fill=(240, 96, 70))
        if kind == 'egg': d.rectangle((14, 6, 19, 26), fill=NORI)
    elif kind in ('maki', 'cucumber'):
        c = (255, 120, 80) if kind == 'maki' else (110, 190, 90); d.ellipse((4, 4, 29, 27), fill=NORI); d.ellipse((7, 6, 26, 23), fill=RICE); d.ellipse((11, 16, 22, 22), fill=(222, 218, 206)); d.ellipse((12, 9, 21, 17), fill=c); d.ellipse((13, 10, 17, 13), fill=light(c, .4))
    elif kind == 'roe':
        d.rounded_rectangle((3, 10, 30, 27), 5, fill=NORI); d.ellipse((4, 6, 29, 16), fill=RICE); [d.ellipse((x, y, x + 4, y + 4), fill=(255, 96, 50)) or d.point((x + 1, y + 1), fill=(255, 220, 180)) for x, y in ((6, 7), (11, 5), (16, 4), (21, 6), (9, 10), (14, 9), (19, 9), (24, 9))]
    else: d.polygon([(16, 2), (30, 24), (27, 27), (6, 27), (3, 24)], fill=RICE); d.polygon([(21, 10), (30, 24), (27, 27), (18, 27)], fill=(226, 222, 212)); d.rectangle((10, 18, 23, 27), fill=NORI)
    return outline(s, (56, 30, 34))


FACE = {'salmon': 12, 'tuna': 12, 'shrimp': 12, 'egg': 12, 'maki': 14, 'cucumber': 14, 'roe': 20, 'onigiri': 13}


class Sushi(Scene):
    CLAIM = ('ONE SUSHI IS', 'STILL ALIVE')

    def plan(self, r, K):
        self.wood = WOODS[K.pick('colour', list(WOODS), r)]; self.pics = {k: piece(k) for k in KINDS}; P = []
        for q in range(ROWS):                                                    # the belt's middle line: across, round the end, back
            y = Y0 + q * RH; a, b = (X0, X1) if q % 2 == 0 else (X1, X0); s = 1 if b > a else -1; P += [(a + s * t, y) for t in range(0, X1 - X0 + 1)]
            if q < ROWS - 1: P += [(b + s * RH / 2 * math.cos(math.radians(g)), y + RH / 2 + RH / 2 * math.sin(math.radians(g))) for g in np.linspace(-90, 90, 104)[1:-1]]
        P = [(-60 + t, Y0) for t in range(0, 60 + X0)] + P; e = P[-1]; s = -1; P += [(e[0] + s * t, e[1]) for t in range(1, 110)]; self.path = P
        self.gap = len(P) / round(len(P) / 47); self.count = int(round(len(P) / self.gap)); order = KINDS[:]; r.shuffle(order); cols = [r.choice(PLATES) for _ in range(8)]; self.order, self.cols = order, cols      # the menu comes round every eight plates, so eight steps on the picture is the same again
        self.speed = 8 / self.song.beats
        ok = [k for k in range(self.count) if all(60 < self.at(k + z)[0] < 300 and Y0 + RH * .5 < self.at(k + z)[1] < Y0 + RH * 4.6 for z in (3.5, 4.5))]; self.odd = r.choice(ok); self.kind = order[self.odd % 8]; self.answer = 'the %s that starts in row %d' % (self.kind, round((self.at(self.odd)[1] - Y0) / RH) + 1); self.bg = self.back()

    def at(self, k): return self.path[int(min(len(self.path) - 1, max(0, k * self.gap)))]

    def back(self):
        a, b = self.wood; im = Image.new('RGB', (LW, LH), a); d = ImageDraw.Draw(im)
        for x in range(0, LW, 40): d.rectangle((x, 0, x + 1, LH), fill=b); [d.line([(x + 8 + q * 9, (q * 97 + x * 3) % 500), (x + 8 + q * 9, (q * 97 + x * 3) % 500 + 90)], fill=mix(a, b, .5)) for q in range(3)]
        for w, col in ((52, dark(b, .55)), (48, (196, 202, 214)), (42, (70, 76, 98))):
            for x, y in self.path[::2]: d.ellipse((x - w // 2, y - w // 2 + 4, x + w // 2, y + w // 2 + 4), fill=col)
        return im

    def eyes(self, d, x, y, k, u):
        """Open on every second beat for a third of a beat: wide, a look to one side, shut."""
        if k % 2 or u > .62: return
        w = 1 if u < .07 or u > .54 else 3; g = 0 if u < .2 else (1 if (k // 2) % 2 else -1)
        for e in (-6, 6): d.ellipse((x + e - 3, y - w, x + e + 3, y + w), fill=(255, 255, 255), outline=INK); (d.rectangle((x + e - 1 + g, y - 1, x + e + g, y + 1), fill=INK) if w > 1 else None)

    def draw(self, im, d, i):
        b = self.beat(i); im.paste(self.bg, (0, 0)); k = math.floor(b); u = b - k; go = b * self.speed; hop = int(round(3 * math.sin(math.pi * min(1, u / .4))))
        n = len(self.path)
        for q in range(0, n, 14):                                                # the belt's joints go by
            z = int(q + go * self.gap) % n; x, y = self.path[z]; x2, y2 = self.path[min(n - 1, z + 2)]; dx, dy = x2 - x, y2 - y; L = math.hypot(dx, dy) or 1; d.line([(x - dy / L * 20, y + dx / L * 20 + 4), (x + dy / L * 20, y - dx / L * 20 + 4)], fill=(88, 94, 120))
        order = sorted(range(-8, self.count), key=lambda q: self.at(q + go)[1])
        for q in order:
            if (q + go) * self.gap < 0 or (q + go) * self.gap > n - 1: continue
            x, y = self.at(q + go); y += 3; c = self.cols[q % 8]; d.ellipse((x - 21, y - 9, x + 21, y + 17), fill=(44, 48, 66)); d.ellipse((x - 21, y - 11 - hop // 2, x + 21, y + 14 - hop // 2), fill=dark(c, .28)); d.ellipse((x - 20, y - 11 - hop // 2, x + 20, y + 11 - hop // 2), fill=c); d.ellipse((x - 14, y - 7 - hop // 2, x + 14, y + 7 - hop // 2), fill=light(c, .45) if c[2] < 230 else (226, 226, 224))
            kd = self.order[q % 8]; put(im, self.pics[kd], x - 17, y - 21 - hop)
            if q == self.odd: self.eyes(d, x - 1, y - 21 - hop + FACE[kd], k, u)
        d.rectangle((0, 0, LW, 122), fill=(176, 40, 52)); d.rectangle((0, 119, LW, 125), fill=dark((176, 40, 52), .5)); [d.rectangle((q * 72, 0, q * 72 + 1, 120), fill=dark((176, 40, 52), .3)) for q in range(6)]; [d.polygon([(q * 24, 125), (q * 24 + 23, 125), (q * 24 + 12, 132)], fill=PAPER if q % 2 else (176, 40, 52)) for q in range(16)]
        title(im, self.CLAIM, 52, drop=INK); self.small_credit(im, 580, PAPER, edge=INK)
