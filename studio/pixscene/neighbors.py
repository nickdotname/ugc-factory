"""ONE NEIGHBOR IS OFF THE BEAT: a block of flats at night, somebody busy behind every window, everybody landing on the song's beat. One is
half a beat late. Ten things to be busy with, so the late one cannot be found by what he is doing, only by when."""
from kit import *

ROOMS = [(250, 196, 104), (244, 150, 110), (150, 206, 170), (170, 178, 240), (246, 214, 150), (232, 150, 180), (130, 196, 222)]
SKIN = [(244, 200, 164), (206, 146, 104), (140, 92, 66), (250, 218, 190)]
TOPS = [(224, 54, 70), (60, 130, 226), (250, 184, 52), (88, 186, 110), (158, 92, 214), (250, 246, 236), (255, 122, 60)]
HAIR = [(60, 38, 36), (30, 26, 40), (196, 120, 52), (232, 196, 110), (150, 60, 50)]
JOBS = ['dance', 'drum', 'hammer', 'lift', 'ball', 'pan', 'broom', 'jump', 'guitar', 'knead']
SKIES = {'night': ((22, 24, 62), (66, 48, 110), (122, 60, 74)), 'dusk': ((74, 44, 112), (226, 108, 110), (112, 74, 92)), 'teal': ((10, 42, 66), (28, 110, 122), (74, 84, 110))}
COLS, ROWS, CW, CH, X0, Y0 = 5, 6, 62, 62, 26, 152
WW, WH = 46, 46


def person(d, x, y, look, arm=(0, 0), arm2=(0, 0), squat=0, face=0):
    """Somebody's upper half, feet out of sight behind the sill at y. arm / arm2: where the hands are, from the shoulders."""
    skin, top, hair, hat = look; y += squat
    d.rectangle((x - 6, y - 16, x + 6, y + 4), fill=top); d.rectangle((x + 3, y - 16, x + 6, y + 4), fill=dark(top, .25))
    d.rectangle((x - 2, y - 19, x + 2, y - 16), fill=dark(skin, .2)); d.rounded_rectangle((x - 6 + face, y - 30, x + 6 + face, y - 18), 3, fill=skin); d.rectangle((x - 6 + face, y - 32, x + 6 + face, y - 27), fill=hair)
    d.point([(x - 3 + face, y - 24), (x + 3 + face, y - 24), (x - 3 + face, y - 23), (x + 3 + face, y - 23)], fill=INK); d.line([(x - 1 + face, y - 20), (x + 2 + face, y - 20)], fill=(190, 84, 80))
    if hat == 'long': d.rectangle((x - 8 + face, y - 31, x - 6 + face, y - 14), fill=hair); d.rectangle((x + 6 + face, y - 31, x + 8 + face, y - 14), fill=hair)
    if hat == 'bun': d.ellipse((x - 4 + face, y - 38, x + 4 + face, y - 31), fill=hair)
    if hat == 'afro': d.ellipse((x - 10 + face, y - 40, x + 10 + face, y - 27), fill=hair); d.ellipse((x - 10 + face, y - 32, x - 5 + face, y - 20), fill=hair); d.ellipse((x + 5 + face, y - 32, x + 10 + face, y - 20), fill=hair)
    if hat == 'cap': d.rectangle((x - 7 + face, y - 32, x + 6 + face, y - 28), fill=dark(top, .15)); d.rectangle((x + 4 + face, y - 28, x + 11 + face, y - 27), fill=dark(top, .4))
    if hat == 'santa': d.rectangle((x - 7 + face, y - 29, x + 7 + face, y - 27), fill=PAPER); d.polygon([(x - 6 + face, y - 30), (x + 6 + face, y - 30), (x + 8 + face, y - 38)], fill=(224, 54, 46)); d.rectangle((x + 7 + face, y - 39, x + 9 + face, y - 36), fill=PAPER)
    if hat == 'elf': d.rectangle((x - 7 + face, y - 29, x + 7 + face, y - 27), fill=(150, 214, 255)); d.polygon([(x - 6 + face, y - 30), (x + 6 + face, y - 30), (x + face, y - 40)], fill=(52, 150, 238)); d.rectangle((x - 1 + face, y - 42, x + 1 + face, y - 40), fill=PAPER)
    for s, (ax, ay) in ((-1, arm2), (1, arm)):
        sx, sy = x + s * 6, y - 13; d.line([(sx, sy), (sx + s * 3 + ax * .4, sy + ay * .4 + 2), (sx + ax, sy + ay)], fill=dark(top, .12), width=3); d.rectangle((sx + ax - 1, sy + ay - 1, sx + ax + 1, sy + ay + 1), fill=skin)


class Neighbors(Scene):
    CLAIM = ('ONE NEIGHBOR IS', 'OFF THE BEAT')

    def plan(self, r, K):
        self.sky = SKIES[K.pick('colour', list(SKIES), r)]; self.odd = (r.randrange(1, ROWS - 1), r.randrange(0, COLS)); self.answer = LETTERS[self.odd[1]] + str(self.odd[0] + 1); jobs = []
        while len(jobs) < ROWS * COLS: q = JOBS[:]; r.shuffle(q); jobs += q
        cuts = ['flat', 'long', 'bun', 'afro', 'cap']
        hats = r.sample([z for z in range(ROWS * COLS) if z != self.odd[0] * COLS + self.odd[1]], 2)
        self.who = [[dict(job=jobs[a * COLS + c], room=r.choice(ROOMS), look=((SKIN[0], (224, 54, 46), HAIR[0], 'santa') if a * COLS + c == hats[0] else (SKIN[0], (52, 150, 238), HAIR[0], 'elf') if a * COLS + c == hats[1] else (r.choice(SKIN), r.choice(TOPS), r.choice(HAIR), r.choice(cuts))), thing=r.choice(['lamp', 'picture', 'plant', 'shelf', 'none']), curtain=r.choice([None, (214, 70, 84), (80, 120, 200), (240, 226, 200)])) for c in range(COLS)] for a in range(ROWS)]
        self.stars = [(r.randrange(LW), r.randrange(130), r.random()) for _ in range(60)]; self.bg = self.back(r); self.rooms = [[self.room(self.who[a][c]) for c in range(COLS)] for a in range(ROWS)]

    def back(self, r):
        im = Image.new('RGB', (LW, LH)); d = ImageDraw.Draw(im); a, b, wall = self.sky
        for y in range(LH): d.line([(0, y), (LW, y)], fill=mix(a, b, min(1, (y // 8) * 8 / 260)))
        for x, y, z in self.stars: d.point((x, y), fill=mix(b, (255, 255, 240), .5 + z / 2))
        d.ellipse((294, 14, 326, 46), fill=(255, 240, 200)); d.ellipse((286, 10, 316, 40), fill=mix(a, b, .1))
        for x, w, h in ((-6, 30, 170), (330, 40, 210), (18, 22, 120), (312, 24, 130)): d.rectangle((x, LH - 380 - h, x + w, LH), fill=dark(b, .55)); [d.rectangle((x + 4 + q % 3 * 7, LH - 372 - h + q // 3 * 12, x + 6 + q % 3 * 7, LH - 369 - h + q // 3 * 12), fill=(236, 190, 110)) for q in range(39) if (q * 7 + w) % 5 < 2]
        d.rectangle((10, 142, 349, 542), fill=dark(wall, .35)); d.rectangle((12, 142, 347, 542), fill=wall)
        for y in range(144, 542, 5):                                             # bricks
            d.line([(12, y), (347, y)], fill=dark(wall, .16)); [d.line([(x, y), (x, y + 5)], fill=dark(wall, .16)) for x in range(12 + (y // 5 % 2) * 6, 347, 12)]
        d.rectangle((6, 134, 353, 143), fill=light(wall, .3)); d.rectangle((6, 141, 353, 143), fill=dark(wall, .4)); [d.rectangle((x, 129, x + 10, 134), fill=light(wall, .18)) for x in range(8, 350, 16)]
        d.rectangle((0, 542, LW, LH), fill=(40, 38, 62)); d.rectangle((0, 542, LW, 556), fill=(112, 108, 132)); d.rectangle((0, 555, LW, 558), fill=(70, 66, 92)); [d.rectangle((x, 612, x + 26, 615), fill=(226, 196, 96)) for x in range(6, LW, 52)]
        for x in (6, 340): d.rectangle((x + 4, 470, x + 7, 545), fill=(24, 24, 40)); d.rectangle((x, 460, x + 11, 472), fill=(255, 232, 160)); d.rectangle((x - 1, 457, x + 12, 460), fill=(24, 24, 40))
        for c in range(COLS): text(im, LETTERS[c], X0 + c * CW + CW // 2, 146, 1, PAPER)
        for q in range(ROWS): text(im, str(q + 1), 20, Y0 + q * CH + 28, 1, PAPER)
        return im

    def room(self, w):
        im = Image.new('RGB', (WW, WH), w['room']); d = ImageDraw.Draw(im); lo = dark(w['room'], .22); d.rectangle((0, 0, WW, 5), fill=lo); d.rectangle((0, WH - 9, WW, WH), fill=lo)
        if w['thing'] == 'lamp': d.line([(38, 0), (38, 8)], fill=INK); d.polygon([(33, 13), (43, 13), (40, 8), (36, 8)], fill=(255, 250, 210))
        if w['thing'] == 'picture': d.rectangle((3, 8, 13, 19), fill=dark(w['room'], .5)); d.rectangle((5, 10, 11, 17), fill=(130, 190, 220)); d.polygon([(5, 17), (8, 12), (11, 17)], fill=(80, 140, 90))
        if w['thing'] == 'plant': d.rectangle((37, 36, 43, 43), fill=(190, 96, 66)); [d.line([(40, 36), (40 + q, 26 - abs(q))], fill=(64, 140, 84), width=2) for q in (-5, 0, 5)]
        if w['thing'] == 'shelf': d.rectangle((32, 16, 45, 17), fill=dark(w['room'], .5)); [d.rectangle((33 + 3 * q, 9 + q % 2, 34 + 3 * q, 15), fill=TOPS[q]) for q in range(4)]
        return im

    def act(self, w, b):
        """One window at beat b: hit is 1 at the landing and dies away, up is 1 halfway between two landings."""
        im = w['pic'].copy(); d = ImageDraw.Draw(im); k = math.floor(b); u = b - k; hit = max(0., 1 - u / .3); up = math.sin(math.pi * u) ** .7; x, y = 22, 45; job, L = w['job'], w['look']; s = 1 if k % 2 else -1
        if job == 'dance': person(d, x + int(4 * s * (1 - hit) * up), y, L, (6, -10 + int(8 * hit)), (-6, -10 + int(8 * hit)), int(3 * hit), s)
        elif job == 'jump': person(d, x, y - int(11 * up), L, (5, -4 - int(6 * up)), (-5, -4 - int(6 * up)), int(3 * hit))
        elif job == 'drum': person(d, x, y - 2, L, (4, 10 - int(13 * up)), (-4, 10 - int(13 * up)), int(hit)); d.line([(32, 41 - int(13 * up)), (24, 38 - int(8 * up))], fill=(240, 220, 170)); d.line([(12, 41 - int(13 * up)), (20, 38 - int(8 * up))], fill=(240, 220, 170)); d.rectangle((9, 38, 35, 46), fill=(220, 60, 70)); d.rectangle((9, 37 + (hit > .3), 35, 39), fill=PAPER)
        elif job == 'hammer': a = -10 + int(16 * (1 - up)); person(d, x - 5, y, L, (9, a), (4, 8)); d.line([(32, y - 13 + a), (36, y - 16 + a)], fill=(150, 96, 60), width=2); d.rectangle((34, y - 20 + a, 40, y - 15 + a), fill=(120, 130, 150)); d.rectangle((30, 40, 45, 46), fill=(150, 100, 66)); d.rectangle((36, 36 + int(2 * hit), 37, 40), fill=(210, 214, 226))
        elif job == 'lift': h = int(17 * (1 - up)); person(d, x, y, L, (7, 3 - h), (-7, 3 - h), int(2 * hit)); q = y - 10 - h + int(2 * hit); d.line([(5, q), (39, q)], fill=(90, 96, 120), width=2); [d.rectangle((e, q - 5, e + 4, q + 5), fill=(50, 54, 80)) for e in (4, 36)]
        elif job == 'ball': person(d, x - 5, y, L, (7, 6 - int(4 * hit)), (-3, 8)); q = int(12 * up); c = 40 - q; d.ellipse((30, c - 5, 40, c + 5), fill=(240, 130, 50)); d.line([(30, c), (40, c)], fill=(120, 60, 40)); d.line([(35, c - 5), (35, c + 5)], fill=(120, 60, 40))
        elif job == 'pan': person(d, x - 5, y, L, (9, 7 - int(5 * hit)), (-3, 8)); q = 35 - int(4 * hit); d.rectangle((29, q, 43, q + 3), fill=(52, 54, 74)); p = q - 3 - int(19 * up); f = u * 2 % 1; d.ellipse((30, p - (1 if .25 < f < .75 else 3), 42, p + 2), fill=(250, 208, 120), outline=(196, 130, 60))
        elif job == 'broom': h = int(9 * (1 - up)); person(d, x - 3, y, L, (6, -2 - h // 2), (4, 6), int(hit)); d.line([(29, 44), (29, 11 - h)], fill=(170, 116, 70), width=2); d.rectangle((25, 3 + (9 - h), 33, 9 + (9 - h)), fill=(236, 200, 96)); [d.point((20 + 4 * q, 7 + (q * 5) % 6), fill=PAPER) for q in range(5) if hit > .1]
        elif job == 'guitar': person(d, x, y, L, (-3, 7 + int(6 * hit)), (-8, 2), int(2 * hit), -1); d.line([(6, y - 13), (24, y - 4)], fill=(120, 76, 50), width=3); d.ellipse((18, y - 10, 32, y + 3), fill=(206, 76, 60)); d.ellipse((23, y - 6, 27, y - 2), fill=INK)
        else: h = int(9 * up); person(d, x, y - 3, L, (2, 9 - h), (-2, 9 - h), int(3 * hit)); d.ellipse((13, 38 + int(2 * hit), 31, 47), fill=(250, 234, 200)); d.rectangle((0, 42, 46, 46), fill=(170, 112, 74))
        return im

    def draw(self, im, d, i):
        b = self.beat(i); im.paste(self.bg, (0, 0)); title(im, self.CLAIM, 52, drop=INK); k = math.floor(b)
        for r in range(ROWS):
            for c in range(COLS):
                w = self.who[r][c]; w['pic'] = self.rooms[r][c]; x, y = X0 + c * CW + 8, Y0 + r * CH + 6; odd = (r, c) == self.odd; p = self.act(w, b - (.5 if odd else 0))
                d.rectangle((x - 3, y - 3, x + WW + 2, y + WH + 2), fill=(232, 226, 214)); d.rectangle((x - 1, y - 1, x + WW, y + WH), fill=(60, 48, 60)); im.paste(p, (x, y))
                if w['curtain']: q = w['curtain']; [d.rectangle((x + z, y, x + z + 5, y + WH - 1), fill=q) or d.line([(x + z + 3, y), (x + z + 3, y + WH - 1)], fill=dark(q, .25)) for z in (0, WW - 6)]
                d.rectangle((x - 5, y + WH + 2, x + WW + 4, y + WH + 5), fill=(244, 240, 230)); d.rectangle((x - 5, y + WH + 5, x + WW + 4, y + WH + 6), fill=dark(self.sky[2], .5))
        self.small_credit(im, 584, (214, 210, 232))
