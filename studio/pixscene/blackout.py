"""SOMETHING CHANGES EVERY BLACKOUT: one room, the light goes out for a moment on every bar line, and when it is back one thing is different.
A change nobody sees happen (the picture is gone for eight frames) is hard to find even when it is big: O'Regan, Rensink and Clark, 1999. The
last blackout puts everything back, so it loops."""
from kit import *
from neighbors import SKIN, HAIR
from cats import cat, FUR

WALLS = {'teal': ((58, 132, 138), (46, 110, 120), (176, 112, 78)), 'plum': ((128, 82, 134), (108, 66, 118), (190, 136, 96)), 'olive': ((132, 146, 84), (112, 126, 70), (150, 92, 70))}
THINGS = ['sky', 'poster', 'plant', 'clock', 'cat', 'guitar', 'rug', 'mug', 'hats', 'lamp', 'books', 'shoes', 'board', 'record', 'pillow']
RED, BLUE = (224, 54, 46), (52, 150, 238)


def guy(d, x, y, top, hat, nod):
    """One of the two, sitting, 40 pixels wide, his seat at y."""
    d.rectangle((x - 13, y - 34, x + 13, y), fill=top); d.rectangle((x + 7, y - 34, x + 13, y), fill=dark(top, .22)); d.rectangle((x - 13, y - 2, x + 13, y + 5), fill=(52, 62, 104)); d.rectangle((x - 13, y + 3, x - 4, y + 24), fill=(52, 62, 104)); d.rectangle((x + 4, y + 3, x + 13, y + 24), fill=(44, 52, 92)); d.rectangle((x - 16, y + 22, x - 3, y + 27), fill=PAPER); d.rectangle((x + 4, y + 22, x + 17, y + 27), fill=PAPER)
    h = y - 60 + nod; d.rounded_rectangle((x - 13, h, x + 13, h + 27), 5, fill=SKIN[0]); d.rectangle((x - 13, h + 1, x - 11, h + 12), fill=HAIR[0]); d.rectangle((x + 11, h + 1, x + 13, h + 12), fill=HAIR[0]); [d.rectangle((x + q, h + 12, x + q + 2, h + 16), fill=INK) for q in (-6, 4)]; d.rectangle((x - 2, h + 21, x + 3, h + 22), fill=(180, 80, 76))
    if hat == 'santa': d.polygon([(x - 13, h + 2), (x + 13, h + 2), (x + 17, h - 16)], fill=RED); d.rectangle((x - 15, h, x + 15, h + 5), fill=PAPER); d.ellipse((x + 13, h - 21, x + 21, h - 13), fill=PAPER)
    else: d.polygon([(x - 13, h + 2), (x + 13, h + 2), (x, h - 24)], fill=(44, 118, 206)); d.rectangle((x - 15, h, x + 15, h + 5), fill=(150, 214, 255)); d.ellipse((x - 4, h - 28, x + 4, h - 20), fill=PAPER)
    for q in (-1, 1): d.line([(x + q * 13, y - 28), (x + q * 17, y - 14), (x + q * 9, y - 4)], fill=dark(top, .12), width=5); d.rectangle((x + q * 9 - 2, y - 6, x + q * 9 + 3, y - 1), fill=SKIN[0])


class Blackout(Scene):
    CLAIM = ('ONE THING CHANGES', 'EVERY BLACKOUT')

    def plan(self, r, K):
        self.wall = WALLS[K.pick('colour', list(WALLS), r)]; n = min(self.song.bars - 1, len(THINGS)); self.order = r.sample(THINGS, n); self.answer = ', '.join(self.order); self.changes = n; self.kit = [cat(FUR[q], m, .5, False, True).resize((96, 92), Image.NEAREST) for q, m in ((0, 'tabby'), (3, 'bib'))]

    def draw(self, im, d, i):
        b = self.beat(i); bar = int(b // 4); left = (4 * (bar + 1) - b); on = set(self.order[:bar]); s = self.song; fr = lambda q: s.at[min(s.beats, 4 * q)]; off = fr(bar + 1) - i <= 5 or (i - fr(bar) < 3)
        if off: d.rectangle((0, 0, LW, LH), fill=(6, 5, 12)); self.words(im, d, bar, True); return
        self.room(im, d, b, lambda t: t in on); self.words(im, d, bar, False)

    def words(self, im, d, bar, off):
        c = (110, 104, 134) if off else PAPER; title(im, self.CLAIM, 40, col=c)
        for q in range(self.changes): x = 180 + int((q - (self.changes - 1) / 2) * 15); d.rectangle((x - 5, 106, x + 5, 112), fill=INK); d.rectangle((x - 4, 107, x + 4, 111), fill=(255, 212, 70) if q < bar else (84, 78, 110))

    def room(self, im, d, b, on):
        wall, lo, wood = self.wall; u = b % 1; hit = 1 if u < .25 else 0; d.rectangle((0, 0, LW, 440), fill=wall); [d.rectangle((x, 0, x + 12, 440), fill=lo) for x in range(0, LW, 24)]; d.rectangle((0, 430, LW, 440), fill=dark(wood, .2)); d.rectangle((0, 440, LW, LH), fill=wood)
        for q, y in enumerate(range(440, LH, 22)): d.line([(0, y), (LW, y)], fill=dark(wood, .2)); [d.line([(x, y), (x, y + 22)], fill=dark(wood, .2)) for x in range((q % 2) * 45, LW, 90)]
        # the window
        d.rectangle((26, 134, 146, 250), fill=(244, 236, 220)); d.rectangle((32, 140, 140, 244), fill=(26, 28, 72)); [d.point((32 + (k * 37) % 108, 140 + (k * 23) % 60), fill=(230, 230, 255)) for k in range(26)]
        for k, (x, h) in enumerate(((32, 34), (50, 52), (72, 28), (88, 44), (110, 60), (128, 30))): d.rectangle((x, 244 - h, x + 17, 244), fill=(52, 46, 98) if k % 2 else (40, 36, 82)); [d.rectangle((x + 3 + 5 * (z % 3), 248 - h + 7 * (z // 3), x + 4 + 5 * (z % 3), 250 - h + 7 * (z // 3)), fill=(255, 214, 120)) for z in range(12) if (z * 5 + k) % 3 and 250 - h + 7 * (z // 3) < 242]
        if on('sky'): d.ellipse((94, 156, 128, 168), fill=(150, 160, 190)); d.ellipse((102, 149, 120, 162), fill=(150, 240, 220)); [d.rectangle((99 + 8 * z, 163, 101 + 8 * z, 165), fill=(255, 230, 110)) for z in range(4)]
        else: d.ellipse((100, 148, 124, 172), fill=(255, 242, 206)); d.ellipse((108, 154, 113, 159), fill=(232, 214, 174)); d.ellipse((114, 163, 118, 167), fill=(232, 214, 174))
        d.rectangle((84, 140, 87, 244), fill=(244, 236, 220)); d.rectangle((20, 250, 152, 256), fill=(255, 250, 238))
        # poster, clock, shelf
        d.rectangle((166, 134, 228, 220), fill=PAPER); d.rectangle((169, 137, 225, 217), fill=(250, 196, 76) if not on('poster') else (240, 110, 130))
        if on('poster'): d.polygon([(197, 152), (217, 196), (177, 196)], fill=INK)
        else: d.ellipse((177, 156, 217, 196), fill=INK)
        d.rectangle((176, 204, 218, 207), fill=INK)
        d.ellipse((252, 134, 292, 174), fill=INK); d.ellipse((255, 137, 289, 171), fill=PAPER); [d.point((272 + 14 * math.cos(z * math.pi / 6), 154 + 14 * math.sin(z * math.pi / 6)), fill=INK) for z in range(12)]; d.line([(272, 154), (272, 141) if not on('clock') else (272, 167)], fill=INK, width=3); d.line([(272, 154), (282, 154) if not on('clock') else (262, 154)], fill=RED, width=3)
        d.rectangle((240, 232, 350, 237), fill=dark(wood, .35)); x = 246
        for k, (w, h, c) in enumerate(((8, 30, RED), (7, 26, (250, 184, 52)), (10, 34, (60, 130, 226)), (7, 28, (88, 186, 110)), (9, 32, (158, 92, 214)))):
            if not (k == 2 and on('books')): d.rectangle((x, 231 - h, x + w - 1, 231), fill=c); d.rectangle((x + 1, 231 - h + 5, x + w - 2, 231 - h + 7), fill=light(c, .5))
            x += w + 1
        d.rectangle((318, 218, 338, 231), fill=(204, 104, 72)); d.rectangle((316, 215, 340, 219), fill=(222, 124, 88))
        if on('plant'): d.rounded_rectangle((323, 186, 333, 216), 5, fill=(76, 160, 92)); d.rounded_rectangle((313, 194, 318, 206), 2, fill=(76, 160, 92)); d.rectangle((316, 203, 324, 206), fill=(76, 160, 92)); d.rounded_rectangle((338, 190, 343, 202), 2, fill=(76, 160, 92)); d.rectangle((332, 199, 341, 202), fill=(76, 160, 92)); [d.point((326 + z % 2 * 4, 190 + 4 * z), fill=PAPER) for z in range(6)]
        else: [d.line([(328, 216), (328 + a, 200 - h // 2), (328 + 2 * a, 200 - h // 3)], fill=c, width=4) for a, h, c in ((-8, 20, (58, 140, 80)), (8, 24, (76, 164, 92)), (-3, 40, (76, 164, 92)), (4, 34, (58, 140, 80)))]
        # the lamp, the guitar
        c = (255, 226, 130) if not on('lamp') else (255, 142, 170); d.rectangle((20, 316, 23, 442), fill=INK); d.rectangle((10, 440, 33, 445), fill=INK); d.polygon([(4, 318), (40, 318), (32, 288), (12, 288)], fill=c); d.polygon([(4, 318), (40, 318), (39, 312), (5, 312)], fill=dark(c, .15))
        g = (214, 66, 54) if not on('guitar') else (64, 150, 216); d.rectangle((327, 290, 332, 380), fill=(110, 70, 50)); d.rectangle((324, 278, 335, 292), fill=(70, 44, 40)); d.ellipse((313, 366, 347, 398), fill=g); d.ellipse((309, 388, 351, 430), fill=g); d.ellipse((323, 384, 337, 398), fill=INK); d.rectangle((322, 414, 338, 417), fill=INK); [d.line([(328 + z, 292), (328 + z, 414)], fill=(240, 226, 200)) for z in (0, 3)]
        # the sofa and the two of them
        d.rounded_rectangle((52, 330, 300, 430), 12, fill=(226, 120, 74)); d.rounded_rectangle((60, 338, 176, 396), 8, fill=(240, 142, 92)); d.rounded_rectangle((180, 338, 292, 396), 8, fill=(240, 142, 92)); d.rectangle((52, 396, 300, 440), fill=(206, 100, 62)); d.rounded_rectangle((44, 366, 70, 444), 8, fill=(216, 108, 66)); d.rounded_rectangle((284, 366, 310, 444), 8, fill=(216, 108, 66))
        p = (90, 196, 186) if not on('pillow') else (246, 208, 80); d.rounded_rectangle((74, 364, 104, 396), 5, fill=p); d.rectangle((82, 372, 96, 388), fill=light(p, .4))
        n = 3 * hit; h = ('santa', 'elf') if not on('hats') else ('elf', 'santa'); guy(d, 128, 408, RED, h[0], n); guy(d, 184, 408, BLUE, h[1], n); im.paste(self.kit[on('cat')], (208, 322 + (1 if u < .3 else 0)), self.kit[on('cat')])
        # the rug, the table with the record player, the floor
        r1, r2 = ((236, 220, 190), (196, 74, 84)) if not on('rug') else ((236, 220, 190), (70, 120, 190)); d.ellipse((30, 470, 330, 580), fill=r2); d.ellipse((44, 477, 316, 573), fill=r1); d.ellipse((62, 485, 298, 565), fill=r2)
        d.rectangle((106, 478, 254, 488), fill=(120, 76, 56)); d.rectangle((106, 488, 254, 530), fill=(150, 98, 70)); d.rectangle((114, 494, 178, 524), fill=dark((150, 98, 70), .25)); d.rectangle((182, 494, 246, 524), fill=dark((150, 98, 70), .25)); d.rectangle((112, 530, 118, 546), fill=(90, 56, 44)); d.rectangle((242, 530, 248, 546), fill=(90, 56, 44))
        d.rectangle((122, 466, 200, 479), fill=(58, 60, 84)); d.ellipse((128, 452, 186, 472), fill=INK); d.ellipse((134, 455, 180, 469), fill=(50, 46, 62)); q = RED if not on('record') else (120, 220, 130); d.ellipse((147, 458, 167, 466), fill=q); a = b * math.pi / 2; d.line([(157, 462), (157 + 25 * math.cos(a), 462 + 8 * math.sin(a))], fill=(150, 146, 170)); d.line([(194, 456), (178, 463)], fill=(220, 220, 232), width=2)
        if not on('mug'): d.rectangle((220, 464, 234, 478), fill=PAPER); d.arc((230, 466, 241, 476), 270, 90, fill=PAPER, width=2); d.rectangle((222, 468, 232, 471), fill=RED); [d.point((224 + z * 3, 458 - (int(b * 6) + z * 3) % 6), fill=PAPER) for z in range(3)]
        if on('board'): d.rounded_rectangle((28, 592, 108, 600), 4, fill=(120, 210, 90)); [d.ellipse((x, 599, x + 9, 608), fill=INK) for x in (38, 88)]
        else: d.ellipse((50, 580, 76, 606), fill=PAPER); d.polygon([(63, 587), (69, 592), (66, 599), (60, 599), (57, 592)], fill=INK)
        if on('shoes'): d.ellipse((262, 590, 300, 608), fill=(255, 150, 70)); d.polygon([(298, 599), (310, 590), (310, 608)], fill=(255, 150, 70)); d.ellipse((268, 595, 272, 599), fill=INK)
        else: [(d.rounded_rectangle((x, 592, x + 24, 606), 5, fill=(80, 96, 200)), d.rectangle((x, 603, x + 24, 606), fill=PAPER), d.rectangle((x + 8, 594, x + 14, 596), fill=PAPER)) for x in (258, 286)]
