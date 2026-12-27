"""WHO GETS THE DRUMS? Four speakers at the top, one part of the song each (each cone moves with its own stem), four pairs of headphones at the
bottom, and the cables between them in a tangle. Three levels: every cable its own colour, then two colours, then one."""
from kit import *
from neighbors import person, SKIN, HAIR
from cats import cat, FUR

ROOMS = {'mustard': ((246, 196, 84), (226, 168, 58), (92, 58, 74)), 'coral': ((250, 140, 118), (232, 112, 96), (74, 48, 92)), 'mint': ((150, 220, 190), (118, 196, 166), (48, 72, 104))}
PARTS = [('Drums', 'DRUMS'), ('Vocals', 'VOICE'), ('Bass', 'BASS'), ('Other', 'MELODY')]
WIRE = [(232, 62, 84), (52, 128, 226), (60, 172, 106), (250, 246, 236)]
LANES = [50, 137, 223, 310]
TOP, LOW, WIDE = 222, 448, 12


def listener(who):
    if who == 'cat':                                                             # turned a little, so its tail stays out of the next one's way
        s, d = sheet(42, 52); s.paste(cat(FUR[0], 'tabby', 0, False, True).crop((8, 0, 42, 46)), (3, 5)); d = ImageDraw.Draw(s); d.arc((4, 2, 34, 32), 180, 360, fill=INK, width=2); d.rectangle((2, 15, 6, 25), fill=(60, 64, 92)); d.rectangle((32, 15, 36, 25), fill=(60, 64, 92)); return outline(s).resize((84, 104), Image.NEAREST)
    s, d = sheet(34, 52)
    look = {'red': (SKIN[0], (224, 54, 46), HAIR[0], 'santa'), 'blue': (SKIN[0], (52, 150, 238), HAIR[0], 'elf'), 'girl': (SKIN[1], (250, 184, 52), HAIR[1], 'afro')}[who]
    person(d, 16, 47, look, (3, 10), (-3, 10)); d.arc((7, 14, 25, 30), 180, 360, fill=INK, width=2)
    for x in (6, 23): d.rectangle((x, 21, x + 3, 28), fill=(60, 64, 92))
    return outline(s).resize((68, 104), Image.NEAREST)


def longest(wires):
    """The longest stretch, in pixels of cable, where two cables are closer than a cable's width. A clean crossing is 25 to 60; lying along each other is more."""
    P = [np.array(w)[::5] for w in wires]; worst = 0
    for a in range(4):
        for b in range(a + 1, 4):
            near = (((P[a][:, None] - P[b][None]) ** 2).sum(-1)).min(1) < WIDE ** 2; step = np.r_[0, np.sqrt((np.diff(P[a], axis=0) ** 2).sum(1))]; run = 0
            for z, on in enumerate(near):
                run = run + step[z] if on else 0
                worst = max(worst, run)
    return worst


class Cables(Scene):
    CLAIM = ('WHO GETS', 'THE DRUMS?')

    def plan(self, r, K):
        self.col = ROOMS[K.pick('colour', list(ROOMS), r)]; self.stem = {p: loudness(self.song, p, self.n) for p, _ in PARTS}; bars = self.song.bars; a = max(1, bars // 4); b = max(1, bars // 3); self.cut = [0, 4 * a, 4 * (a + b), 4 * bars]
        heard = [k for k, (p, _) in enumerate(PARTS) if self.stem[p].mean() > .12] or [0, 1, 2]; order = heard[:]; r.shuffle(order); order = ([0] if 0 in heard else []) + [k for k in order if k != 0]
        self.who = ['red', 'cat', 'blue', 'girl']; r.shuffle(self.who); self.pics = [listener(w) for w in self.who]; self.lv = []; last = None
        for n in range(3):
            ask = order[n % len(order)]
            while True:
                rows = [list(range(4))]
                for q in range((2, 3, 4)[n]):
                    p = rows[-1]; w = p[:]
                    while sum(x != y for x, y in zip(p, w)) < (3 if n else 2) or max(abs(p.index(z) - w.index(z)) for z in range(4)) > 2: r.shuffle(w)      # never the whole way across: too flat to follow
                    rows.append(w)
                end = rows[-1].index(ask); wires = [self.wire(rows, k, r) for k in range(4)]
                if end != last and end != ask and longest(wires) < (32, 42, 46)[n]: break
            last = end; hue = [WIRE[:], [WIRE[0], WIRE[1], WIRE[0], WIRE[1]], [WIRE[0]] * 4][n]; r.shuffle(hue)
            self.lv.append(dict(ask=ask, end=end + 1, wires=wires, hue=hue, pic=self.tangle(wires, hue, r.sample(range(4), 4))))
        self.answer = ', '.join('%s %d' % (PARTS[L['ask']][1].lower(), L['end']) for L in self.lv); self.CLAIM = ('WHO GETS', 'THE %s?' % PARTS[self.lv[0]['ask']][1]); self.bg = self.back()

    def wire(self, rows, k, r):
        """Cable k's way down. rows[q]: which cable is in which lane at height q."""
        xs = [LANES[z.index(k)] + (r.uniform(-10, 10) if 0 < q < len(rows) - 1 else 0) for q, z in enumerate(rows)]; n = len(rows) - 1; pts = []
        for q in range(n): pts += [(xs[q] + (xs[q + 1] - xs[q]) * ease(t), TOP + (LOW - TOP) * (q + t) / n) for t in np.linspace(0, 1, 90, endpoint=False)]
        return pts + [(xs[-1], LOW)]

    def back(self):
        a, b, floor = self.col; im = Image.new('RGB', (LW, LH), a); d = ImageDraw.Draw(im)
        for y in range(8, 560, 18): [d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=b) for x in range(9 + (y // 18 % 2) * 9, LW, 18)]
        d.rectangle((0, 540, LW, LH), fill=floor); d.rectangle((0, 540, LW, 544), fill=light(floor, .3)); [d.line([(x, 545), (x + (x - 180) // 3, LH)], fill=dark(floor, .3)) for x in range(-40, 420, 40)]; return im

    def tangle(self, wires, hue, layer):
        im = Image.new('RGBA', (LW, LH), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for k in layer:
            for w, c in ((WIDE, INK), (WIDE - 4, hue[k]), (2, light(hue[k], .5))):
                o = -2 if w == 2 else 0
                for x, y in wires[k]: d.ellipse((x - w / 2 + o, y - w / 2, x + w / 2 + o - 1, y + w / 2 - 1), fill=(*c, 255))
        return im

    def speaker(self, im, d, k, x, y, i, hot, b):
        p, name = PARTS[k]; v = float(self.stem[p][i]); c = (62, 54, 84) if not hot else (250, 246, 236); e = 2 if hot and b % 1 < .3 else 0; d.rounded_rectangle((x - 36 - e, y - 34 - e, x + 36 + e, y + 34 + e), 5, fill=INK); d.rounded_rectangle((x - 34 - e, y - 32 - e, x + 34 + e, y + 32 + e), 4, fill=c)
        R = 17 + int(round(4 * v)); d.ellipse((x - 23, y - 29, x + 23, y + 17), fill=dark(c, .55)); d.ellipse((x - R, y - 6 - R, x + R, y - 6 + R), fill=(112, 104, 138)); q = 7 + int(round(3 * v)); d.ellipse((x - q, y - 6 - q, x + q, y - 6 + q), fill=INK); d.ellipse((x - q + 2, y - 4 - q, x - q + 5, y - 1 - q), fill=(200, 196, 220)); text(im, name, x, y + 21, 1, INK if hot else PAPER)

    def draw(self, im, d, i):
        b = self.beat(i); n = next(k for k in range(3) if b < self.cut[k + 1]); L = self.lv[n]; lb = b - self.cut[n]; im.paste(self.bg, (0, 0)); name = PARTS[L['ask']][1]
        text(im, 'LEVEL %d' % (n + 1), LW // 2, 32, 2, [(60, 172, 106), (52, 104, 210), (222, 52, 74)][n], edge=PAPER); title(im, ('WHO GETS', 'THE %s?' % name), 58)
        im.paste(L['pic'], (0, 0), L['pic'])
        for k in range(4):                                                       # a spark leaves every speaker on every beat and dies before the first crossing
            u = b % 1; pts = L['wires'][k]; z = int(u * 60)
            if u < .5: x, y = pts[z]; d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(255, 250, 200), outline=INK)
            self.speaker(im, d, k, LANES[k], 180, i, k == L['ask'], b)
        for k in range(4):
            nod = 4 if b % 1 < .25 else 0; x = LANES[k]; d.ellipse((x - 30, 546, x + 30, 560), fill=dark(self.col[2], .35)); put(im, self.pics[k], x - (40 if self.who[k] == 'cat' else 34), 450 + nod); d.rounded_rectangle((x - 13, 562, x + 13, 588), 4, fill=PAPER, outline=INK, width=2); text(im, str(k + 1), x + 1, 565, 3, INK)
        w = min(1, lb / (self.cut[n + 1] - self.cut[n])); d.rectangle((60, 598, 300, 601), fill=dark(self.col[2], .4)); d.rectangle((60, 598, 60 + int(240 * w), 601), fill=PAPER); self.small_credit(im, 610, PAPER)
