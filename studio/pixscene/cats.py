"""ONE CAT IS WATCHING YOU: a wall of cats in boxes, a feather on a stick swinging over them on the beat. Every cat's head goes after it,
left, right; one looks straight out of the picture. It nods on the beat like the rest, so it is not the one that keeps still."""
from kit import *

FUR = [((236, 146, 62), (190, 96, 34)), ((66, 60, 78), (40, 34, 52)), ((244, 238, 226), (206, 194, 184)), ((150, 156, 172), (104, 110, 130)), ((198, 158, 116), (142, 100, 70)), ((112, 80, 62), (74, 50, 42))]
WALLS = {'peach': ((255, 196, 150), (214, 132, 98), (178, 98, 72)), 'mint': ((158, 222, 196), (96, 160, 146), (70, 122, 118)), 'sky': ((156, 206, 246), (98, 142, 206), (70, 106, 168))}
COLS, ROWS, CW, CH, X0, Y0 = 6, 7, 52, 51, 26, 176


def cat(fur, mark, look, blink, tail):
    """48 x 44. look -1 left, 0 out at us, 1 right (and between: -.5, .5)."""
    s, d = sheet(48, 46); c, lo = fur
    tx = 38 + (2 if tail else 0); d.line([(34, 40), (tx, 38), (tx + 3, 31), (tx + 1, 26)], fill=c, width=4)                              # its tail
    d.ellipse((12, 23, 36, 47), fill=c); d.rectangle((14, 36, 34, 43), fill=c); s = shade(s, lo, None, lambda m: m.ellipse((28, 22, 42, 48), fill=255)); d = ImageDraw.Draw(s)
    if mark != 'plain': d.ellipse((18, 29, 29, 42), fill=light(c, .55))
    for x in (17, 26): d.rectangle((x, 40, x + 5, 43), fill=light(c, .45) if mark != 'plain' else c)
    h = int(round(look * 3)); x = 24 + h                                                                                                 # the head, over the body
    for e, k in ((-1, 0), (1, 0)): d.polygon([(x + e * 13, 14), (x + e * 11, 1), (x + e * 3, 8)], fill=c); d.polygon([(x + e * 11, 11), (x + e * 10, 5), (x + e * 6, 8)], fill=(238, 140, 146))
    d.ellipse((x - 14, 5, x + 14, 28), fill=c); f = x + int(round(look * 4))
    if mark == 'tabby':
        for q in (-4, 0, 4): d.line([(x + q, 5), (x + q, 9)], fill=lo, width=2)
        for e in (-1, 1): d.line([(x + e * 13, 17), (x + e * 10, 17)], fill=lo); d.line([(x + e * 13, 20), (x + e * 10, 20)], fill=lo)
    if mark == 'patch': d.pieslice((x - 14, 5, x + 14, 28), 270, 350, fill=lo)
    if mark == 'mask': d.ellipse((f - 8, 13, f + 8, 27), fill=lo)
    d.ellipse((f - 6, 18, f + 6, 26), fill=light(c, .6) if mark != 'mask' else light(lo, .2))
    for e in (-1, 1):
        ex = f + e * 6
        if blink: d.line([(ex - 2, 16), (ex + 2, 16)], fill=INK, width=1)
        else: d.ellipse((ex - 4, 11, ex + 4, 19), fill=(248, 236, 140) if c[0] < 160 else (190, 236, 170)); q = ex + int(round(look * 2)); d.rectangle((q - 1, 12, q + 1, 18), fill=INK); s.putpixel((q - 1, 13), (255, 255, 255, 255))
    d.polygon([(f - 2, 20), (f + 2, 20), (f, 22)], fill=(226, 104, 116)); d.point([(f, 23), (f - 1, 24), (f + 1, 24), (f - 2, 24), (f + 2, 24), (f - 3, 23), (f + 3, 23)], fill=INK)
    return outline(s, (46, 28, 40))


class Cats(Scene):
    CLAIM = ('ONE CAT IS', 'WATCHING YOU')

    def plan(self, r, K):
        self.wall = WALLS[K.pick('colour', list(WALLS), r)]; self.odd = (r.randrange(1, ROWS - 1), r.randrange(1, COLS - 1))
        self.who = [[(r.choice(FUR), r.choice(['plain', 'tabby', 'patch', 'bib', 'mask']), r.uniform(0, .16), r.randrange(4), r.randrange(16)) for _ in range(COLS)] for _ in range(ROWS)]; self.memo = {}
        self.box = [[r.choice([(206, 160, 108), (190, 142, 92), (218, 176, 126)]) for _ in range(COLS)] for _ in range(ROWS)]; self.answer = LETTERS[self.odd[1]] + str(self.odd[0] + 1)
        self.bg = self.back()

    def sprite(self, *a):
        if a not in self.memo: self.memo[a] = cat(*a)
        return self.memo[a]

    def back(self):
        im = Image.new('RGB', (LW, LH), self.wall[0]); d = ImageDraw.Draw(im); lo = self.wall[1]
        for y in range(0, LH, 26):                                               # wallpaper: small paws
            for x in range((y // 26 % 2) * 20, LW + 20, 40): c = mix(self.wall[0], lo, .22); d.ellipse((x - 3, y, x + 3, y + 5), fill=c); [d.rectangle((x + q, y - 4, x + q + 1, y - 2), fill=c) for q in (-5, -1, 3)]
        d.rectangle((X0 - 8, Y0 - 6, X0 + COLS * CW + 7, Y0 + ROWS * CH + 7), fill=(120, 70, 52)); d.rectangle((X0 - 6, Y0 - 4, X0 + COLS * CW + 5, Y0 + ROWS * CH + 5), fill=(164, 104, 70))
        for r in range(ROWS):
            for c in range(COLS):
                x, y = X0 + c * CW, Y0 + r * CH; d.rectangle((x + 1, y + 1, x + CW - 3, y + CH - 3), fill=dark(self.wall[2], .45)); d.rectangle((x + 1, y + 1, x + CW - 3, y + 5), fill=dark(self.wall[2], .62)); d.rectangle((x + 1, y + CH - 6, x + CW - 3, y + CH - 3), fill=dark(self.wall[2], .25))
        d.rectangle((0, 560, LW, LH), fill=mix(lo, (90, 50, 50), .5)); d.rectangle((0, 560, LW, 563), fill=light(lo, .4))
        for x in range(0, LW, 45): d.line([(x, 564), (x - 14, LH)], fill=dark(lo, .5))
        for c in range(COLS): text(im, LETTERS[c], X0 + c * CW + CW // 2 - 1, Y0 - 17, 1, INK)
        for r in range(ROWS): text(im, str(r + 1), X0 - 14, Y0 + r * CH + 21, 1, INK)
        return im

    def swing(self, b):
        """-1 .. 1: where the feather is. It crosses in the first half of a beat and waits at the end of its swing."""
        k = math.floor(b); u = ease((b - k) / .45); s = 1 if k % 2 else -1; return s * (2 * u - 1)

    def draw(self, im, d, i):
        b = self.beat(i); im.paste(self.bg, (0, 0)); title(im, self.CLAIM, 44); k = math.floor(b); u = b - k
        for r in range(ROWS):
            for c in range(COLS):
                fur, mark, lag, tail, wink = self.who[r][c]; odd = (r, c) == self.odd; look = 0 if odd else round(self.swing(b - lag) * 2) / 2
                nod = 1 if u < .3 else 0; blink = int(b) % 16 == wink and .5 < u < .75
                put(im, self.sprite(fur, mark, look, blink, (int(b * 2) + tail) % 4 < 2), X0 + c * CW + 1, Y0 + r * CH + 2 + nod)
        s = self.swing(b); x, y = 180 + 128 * s, 140 + 14 * (1 - s * s); d.line([(180 + 40 * s, 104), (x, y - 8)], fill=(92, 60, 48), width=2)                      # the stick, the string and the feather
        for q, col in enumerate([(236, 70, 88), (255, 196, 70), (84, 190, 236)]): a = math.radians(60 + q * 30 - 24 * s); d.line([(x, y - 8), (x + 21 * math.cos(a), y - 8 + 21 * math.sin(a))], fill=INK, width=9); d.line([(x, y - 8), (x + 20 * math.cos(a), y - 8 + 20 * math.sin(a))], fill=col, width=6)
        self.small_credit(im, 580, (255, 244, 226))
