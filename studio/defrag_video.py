#!/usr/bin/env python3
"""nostalgia.hub.vhs, style `defrag`: an old PC's disk defragmenter putting a scrambled drive back in order, to the song.

    python studio/defrag_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/defrag_video.py SONG_DIR SEED SHEET.png --frames 0,150,300

Why (docs/brain/reviews/2026-12-16-page-formats.md): the page's dream rooms are 80% skipped because nothing in them
happens. Watching a defrag is the nostalgia niche's own "oddly satisfying" video: people stream it for hours on Twitch
(TechCrunch 2018), and in 2026 browser recreations of the Windows 98 defragmenter went round the tech press (Hackaday,
PC Gamer, Neowin). It is the page's sand garden: one continuous process you read in the first second (a scrambled
grid, "0% complete"), every block landing in its place on the song's beats, a payoff (the last block lands, the drive is
whole, "Defragmentation is complete") and a seam-free loop (the last 9 frames fade into frame 0).

Everything is drawn here: our own window (no product name, logo or icon), our own grid and type. The drive is made up:
`files` files of random sizes, broken into fragments scattered over the free space. The defragmenter walks the drive
from the first cell, and wherever a cell holds the wrong block it fetches the right one from further on (a swap; both
blocks fly). The swaps are spread over the video by the beat grid: each beat gets an equal share, fast at the beat and
easing off, so the sweep surges on every beat. The progress bar and the percent are counted from the grid itself.

Knobs: look (photo, 2026-12-21: the finished drive is a picture, knob photo; rainbow: each file its own colour, so the finished drive is a spectrum; classic: the old blue/dark-blue/
white scheme, a block turning dark once it is in place), files (few / many), words (line / none).
tests/test_defrag.py checks that the drive really ends sorted, that frame 0 is scrambled and readable, and the loop.
Exits 3 (no video) under 8 s.
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
PITCH, BLOCK = 24, 21                           # a cell every 24 px, the block 21 px: a 3 px seam
COLS, ROWS = 41, 37                             # 37 x 28 until 2026-12-21: the window covered half the phone and the rest was flat teal
WX0, WY0, WX1, WY1 = 16, 306, 1064, 1450        # the window
GX, GY = 48, 384                                # the grid's top-left
FLY = 0.30                                      # seconds a block is in the air
FADE = 9
DESKTOP = (0, 112, 116)
FACE, LIGHT, SHADE, DARK = (198, 196, 190), (250, 250, 246), (128, 126, 122), (36, 36, 36)
LOOKS = ['rainbow', 'rainbow', 'classic', 'photo']      # photo (2026-12-21): the sorted drive is a picture, coming in row by row like a slow download
PHOTOS = {'dock': 'SUMMER.BMP', 'tv': 'SATURDAY.BMP', 'house': 'OURHOUSE.BMP', 'dog': 'BUDDY.BMP', 'cake': 'BDAY_07.BMP'}
PHOTO_LINES = ['there was one photo left on the family computer', 'the last file on the drive', 'somebody never deleted this one', 'found one photo on the old computer']
FILES = {'few': (18, 26), 'many': (44, 60)}
LINES = ['sunday afternoon on the family computer', 'the most satisfying thing an old pc ever did',
         'you watched this for an hour once', 'the family computer, after dinner, 2003',
         'nothing to do but watch it finish', 'every block finding its way home']


def font(size, bold=True):
    for p in (('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
              os.path.join(REPO, 'fonts', 'LiberationSans-Regular.ttf')):
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def bevel(d, x0, y0, x1, y1, sunk=False, fill=None):
    """A 90s raised (or sunken) panel: light on the top-left edges, shade and dark on the bottom-right."""
    if fill is not None: d.rectangle([x0, y0, x1, y1], fill=fill)
    tl, br = (SHADE, LIGHT) if sunk else (LIGHT, DARK)
    for k in range(3):
        d.line([(x0 + k, y1 - k), (x0 + k, y0 + k), (x1 - k, y0 + k)], fill=tl if k < 2 else (SHADE if not sunk else DARK))
        d.line([(x0 + k, y1 - k), (x1 - k, y1 - k), (x1 - k, y0 + k)], fill=br if k < 2 else (SHADE if not sunk else FACE))


def hsv(h, s, v):
    c = cv2.cvtColor(np.uint8([[[int(h * 179) % 180, int(s * 255), int(v * 255)]]]), cv2.COLOR_HSV2RGB)[0, 0]
    return tuple(int(x) for x in c)


def photo(name, k=6):
    """One of our own pictures, drawn big and boiled down to a colour a cell: (ROWS, COLS, 3)."""
    w, h = COLS * k, ROWS * k; im = Image.new('RGB', (w, h)); d = ImageDraw.Draw(im); X = lambda v: v * k
    def sky(stops, y0=0, y1=ROWS):
        for y in range(int(y0 * k), int(y1 * k)):
            u = (y / k - y0) / (y1 - y0) * (len(stops) - 1); i = min(len(stops) - 2, int(u)); f = u - i
            d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * f) for a, b in zip(stops[i], stops[i + 1])))
    def box(x0, y0, x1, y1, c): d.rectangle([X(x0), X(y0), X(x1) - 1, X(y1) - 1], fill=c)
    def disc(x, y, r, c, ry=None): ry = ry or r; d.ellipse([X(x - r), X(y - ry), X(x + r), X(y + ry)], fill=c)
    def poly(pts, c): d.polygon([(X(a), X(b)) for a, b in pts], fill=c)
    if name == 'dock':                                       # two kids on the end of a dock, the sun going down
        sky([(58, 40, 120), (190, 70, 130), (255, 130, 80), (255, 205, 110)], 0, 20); disc(20.5, 18, 6.5, (255, 244, 190)); sky([(240, 140, 90), (90, 60, 130), (40, 36, 90)], 20, 37)
        for q in range(7): box(20.5 - 6 + q * .7, 21 + q * 2, 20.5 + 6 - q * .7, 21.8 + q * 2, (255, 220, 150))
        poly([(9, 27), (32, 27), (39, 37), (2, 37)], (92, 56, 44))
        for q in range(3): box(3, 29 + q * 3, 38, 29.5 + q * 3, (62, 36, 34))
        for x, hat, sh in ((14.5, (226, 40, 44), (150, 30, 40)), (26.5, (50, 140, 240), (30, 80, 170))):
            box(x - 3, 21, x + 3, 28, sh); disc(x, 18.8, 2.7, (62, 34, 34)); poly([(x - 2.9, 17.6), (x + 2.9, 17.6), (x + 1, 11.5)], hat); box(x - 3, 17, x + 3, 18.4, (250, 246, 240)); disc(x + 1, 11.6, 1.2, (250, 246, 240))
    elif name == 'tv':                                       # Saturday, 7 AM
        sky([(232, 150, 160), (214, 120, 140)]);
        for x in range(0, 41, 6): box(x, 0, x + 3, 30, (240, 172, 176))
        box(0, 30, 41, 37, (120, 70, 50)); d.rounded_rectangle([X(4), X(6), X(37), X(31)], X(3), fill=(110, 64, 38)); d.rounded_rectangle([X(6.5), X(8.5), X(29), X(28)], X(3), fill=(30, 26, 30)); d.rounded_rectangle([X(7.5), X(9.5), X(28), X(27)], X(3), fill=(96, 200, 244))
        disc(17.7, 18.2, 6.6, (255, 214, 60)); disc(15.4, 16.6, .95, (40, 30, 30), 1.5); disc(20, 16.6, .95, (40, 30, 30), 1.5); d.arc([X(13.8), X(15), X(21.6), X(22.6)], 25, 155, fill=(40, 30, 30), width=X(1))
        disc(33, 13, 1.9, (240, 220, 180)); disc(33, 19, 1.9, (240, 220, 180)); [box(31, 23 + q * 1.8, 35, 24 + q * 1.8, (60, 36, 26)) for q in range(3)]
        d.line([(X(18), X(6)), (X(10), X(0))], fill=(70, 70, 80), width=X(1)); d.line([(X(22), X(6)), (X(31), X(0))], fill=(70, 70, 80), width=X(1))
    elif name == 'house':                                    # the lights are on
        sky([(24, 26, 74), (70, 60, 130), (180, 100, 140)], 0, 28); disc(33, 6, 3.6, (255, 246, 214)); [box(x, y, x + 1, y + 1, (240, 240, 255)) for x, y in ((4, 4), (11, 7), (18, 3), (25, 8), (7, 12), (37, 14))]
        box(0, 28, 41, 37, (44, 96, 64)); poly([(17, 28), (24, 28), (30, 37), (13, 37)], (190, 170, 150)); box(8, 17, 33, 29, (222, 190, 150)); poly([(5, 17.5), (20.5, 7), (36, 17.5)], (150, 56, 52)); box(27, 8, 30, 14, (120, 60, 56))
        for x in (11, 25): box(x, 19.5, x + 5, 24.5, (255, 214, 90)); box(x + 2.1, 19.5, x + 2.9, 24.5, (150, 100, 60))
        box(18, 20.5, 23, 29, (120, 60, 40)); disc(22, 25, .7, (250, 220, 120)); disc(3, 20, 4.5, (30, 74, 52), 6); box(2.3, 25, 3.7, 30, (80, 50, 40)); disc(38.5, 22, 3.6, (30, 74, 52), 5)
    elif name == 'dog':                                      # he was a very good dog
        sky([(120, 200, 240), (170, 224, 250)]); box(0, 31, 41, 37, (96, 180, 84)); poly([(8, 37), (33, 37), (30, 27), (11, 27)], (214, 140, 72))
        disc(20.5, 17, 12, (224, 152, 80), 12); disc(20.5, 9, 3, (244, 214, 170), 8); poly([(9, 8), (3, 12), (4, 25), (11, 21)], (140, 78, 44)); poly([(32, 8), (38, 12), (37, 25), (30, 21)], (140, 78, 44))
        disc(20.5, 22.5, 7, (248, 226, 190), 5.6); disc(15, 14.5, 1.9, (40, 26, 22), 2.3); disc(26, 14.5, 1.9, (40, 26, 22), 2.3); disc(15.6, 13.6, .8, (255, 255, 255)); disc(26.6, 13.6, .8, (255, 255, 255)); disc(20.5, 19.2, 2.7, (36, 24, 24), 1.9)
        box(20, 21, 21, 23.5, (60, 36, 32)); d.rounded_rectangle([X(18.4), X(23.4), X(22.6), X(29.5)], X(2), fill=(244, 110, 130)); box(11, 28.6, 30, 31, (220, 40, 46)); disc(20.5, 32, 1.8, (255, 214, 70))
    else:                                                    # cake: seven candles
        sky([(70, 40, 96), (110, 56, 120)]); [disc(x, y, 1, c) for x, y, c in ((4, 5, (255, 120, 160)), (36, 4, (110, 220, 255)), (8, 13, (255, 220, 90)), (34, 14, (140, 240, 150)), (3, 21, (110, 220, 255)), (38, 23, (255, 220, 90)))]
        box(0, 31, 41, 37, (190, 120, 80)); disc(20.5, 31.5, 18, (240, 240, 246), 2.4); d.rounded_rectangle([X(5.5), X(17), X(35.5), X(31.5)], X(2), fill=(250, 170, 190)); box(5.5, 24, 35.5, 25.6, (255, 240, 220)); d.rounded_rectangle([X(5.5), X(15.6), X(35.5), X(20)], X(2), fill=(255, 250, 244))
        [disc(8 + q * 4.2, 20, 1.7, (255, 250, 244), 2.4) for q in range(7)]
        for q in range(7):
            x = 8 + q * 4.2; box(x - .7, 9.5, x + .7, 15.8, ((90, 190, 250), (255, 214, 80), (150, 230, 130))[q % 3]); disc(x, 7.4, 1.5, (255, 170, 60), 2.2); disc(x, 7.9, .8, (255, 246, 190), 1.3)
    return np.asarray(im.resize((COLS, ROWS), Image.BOX))


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0 = t0; self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.look = K.pick('look', LOOKS, r); self.files = K.pick('files', sorted(FILES), r)
        self.words = K.pick('words', ['line', 'line', 'none'], r)
        a = audio.load(self.slug, t0, min(t1, t0 + 16.5)); n = a['n']
        spb = a['spb'] * FPS
        while spb < 12: spb *= 2
        while spb > 24: spb /= 2
        self.spb = spb; self.first = float(a['beats'][0][1]) if a['beats'] else 0.0
        bars = int((n - self.first) // (4 * spb))
        if bars < 2 or (self.first + bars * 4 * spb) < 8 * FPS: print('not rendered: %.1f s is too short' % (n / FPS)); sys.exit(3)
        self.n = n = int(round(self.first + bars * 4 * spb)); self.t1 = t0 + n / FPS
        self.kicks = a.get('kicks', np.array([], int))
        self.title = song.get('title', self.slug); self.credit = '♪ %s – Close Quarters' % self.title
        self.photo = K.pick('photo', sorted(PHOTOS), random.Random(seed * 13 + 1)) if self.look == 'photo' else None
        pool = PHOTO_LINES if self.photo else LINES; n = r.randrange(len(LINES))
        self.line = pool[n % len(pool)] if self.words == 'line' or self.photo else ''
        self.build(random.Random(seed * 7 + 3))
        self.static = self.chrome()

    # ---------------------------------------------------------------- the drive
    def build(self, r):
        N = COLS * ROWS; lo, hi = FILES[self.files]; nf = r.randint(lo, hi)
        used = int(N * r.uniform(0.70, 0.80))
        cuts = sorted(r.sample(range(1, used), nf - 1)); sizes = np.diff([0] + cuts + [used])
        target = np.full(N, -1, int); p = 0
        for f, s in enumerate(sizes): target[p:p + s] = f; p += s
        # fragments: each file in runs of 1-5 blocks, the runs shuffled over the whole drive with the free space
        runs = []
        for f, s in enumerate(sizes):
            k = 0
            while k < s:
                m = min(s - k, r.choice((1, 1, 2, 2, 3, 4, 5))); runs.append([f] * m); k += m
        free = N - used
        while free > 0:
            m = min(free, r.choice((1, 2, 3, 6))); runs.append([-1] * m); free -= m
        r.shuffle(runs); start = np.array([x for run in runs for x in run], int)
        self.target, self.start, self.nfiles = target, start, nf
        if self.photo:                                       # every cell a pixel of the picture: a "file" is one of its 40 colours
            pal = Image.fromarray(photo(self.photo)).quantize(40, dither=Image.Dither.NONE); target = np.asarray(pal).reshape(-1).astype(int); nf = int(target.max()) + 1
            self.pcol = np.array(pal.getpalette()[:nf * 3], np.uint8).reshape(nf, 3); runs, p = [], 0
            while p < N: m = r.choice((1, 1, 2, 2, 3, 4)); runs.append(target[p:p + m].tolist()); p += m
            r.shuffle(runs); start = np.array([x for run in runs for x in run], int); self.target, self.start, self.nfiles = target, start, nf
        # the walk: at each cell that holds the wrong block, fetch the right one from further on (the nearest)
        A = start.copy(); moves = []
        where = {}
        for q in range(N): where.setdefault(A[q], []).append(q)
        for v in where: where[v] = sorted(where[v])
        import bisect
        for p in range(N):
            want = target[p]
            if A[p] == want:
                lst = where[want]; lst.remove(p); continue
            lst = where[want]; j = bisect.bisect_left(lst, p); q = lst.pop(j)          # nearest later block of this file
            other = A[p]; lo2 = where[other]; lo2.remove(p); bisect.insort(lo2, q)
            A[p], A[q] = want, other; moves.append((p, q, int(want), int(other)))
        assert (A == target).all()
        self.moves = moves
        # colours
        if self.photo: self.fcol = np.concatenate([self.pcol, np.array([(250, 250, 248)], np.uint8)])
        elif self.look == 'rainbow':
            self.fcol = np.array([hsv(0.98 * f / nf, 0.62, 0.98) for f in range(nf)] + [(250, 250, 248)], np.uint8)
        else:
            self.fcol = np.array([(64, 160, 255)] * nf + [(250, 250, 248)], np.uint8)
        self.done_col = np.array((20, 40, 170), np.uint8)
        # timing: each move's start frame. Beats get equal shares; inside a beat the moves come fast first (ease-out).
        t_a, t_b = self.first + 0.15 * self.spb, self.n - FADE - int(1.6 * FPS)
        beats = max(1, int((t_b - t_a) / self.spb))
        M = len(moves); self.when = np.zeros(M)
        for k in range(M):
            u = k / M * beats; b = int(u); f = u - b
            e = 1 - math.sqrt(1 - f)                                   # inverse of ease-out: many moves early in the beat
            self.when[k] = t_a + (b + e) * (t_b - t_a) / beats
        self.fly = FLY * FPS
        self.t_done = self.when[-1] + self.fly if M else t_a

    def state(self, i):
        """The drive at frame i: what each cell shows, which cells are settled, and the blocks in the air."""
        A = self.start.copy(); placed = np.zeros(len(A), bool); air = []; landed = np.full(len(A), -1e9)
        k_done = int(np.searchsorted(self.when + self.fly, i, side='right'))
        for (p, q, want, other) in self.moves[:k_done]:
            A[p], A[q] = want, other; landed[p] = self.when[0]
        if k_done:
            idx = np.array([m[0] for m in self.moves[:k_done]]); landed[idx] = (self.when[:k_done] + self.fly)
        k_air = int(np.searchsorted(self.when, i, side='right'))
        for k in range(k_done, k_air):
            p, q, want, other = self.moves[k]; u = (i - self.when[k]) / self.fly
            air.append((p, q, want, other, u)); A[p] = -2; A[q] = -2             # both cells empty while their blocks fly
        # settled: the walk has passed them (everything before the first cell still to do)
        nxt = self.moves[k_done][0] if k_done < len(self.moves) else len(A)
        placed[:nxt] = True
        placed &= A != -2
        return A, placed, air, landed, nxt

    # ---------------------------------------------------------------- drawing
    def chrome(self):
        im = Image.new('RGB', (W, H), DESKTOP); d = ImageDraw.Draw(im)
        bevel(d, 0, 1828, W, H, fill=FACE); bevel(d, 12, 1842, 190, 1908, fill=FACE); d.ellipse([28, 1858, 62, 1892], fill=(230, 80, 70)); d.text((74, 1856), 'Menu', font=font(32), fill=DARK)       # a task bar: the bottom of the phone is a desktop, not a wall
        bevel(d, 206, 1842, 640, 1908, sunk=True, fill=(214, 212, 206)); d.text((226, 1858), 'Drive C', font=font(28), fill=DARK); bevel(d, W - 200, 1842, W - 12, 1908, sunk=True, fill=FACE); d.text((W - 176, 1858), '4:07 PM', font=font(28, False), fill=DARK)
        bevel(d, WX0, WY0, WX1, WY1, fill=FACE)
        for x in range(WX0 + 6, WX1 - 5):                                         # title bar: navy into teal-blue
            u = (x - WX0) / (WX1 - WX0); d.line([(x, WY0 + 6), (x, WY0 + 54)], fill=(int(8 + 20 * u), int(24 + 110 * u), int(110 + 100 * u)))
        d.text((WX0 + 22, WY0 + 14), 'Recovering %s' % PHOTOS[self.photo] if self.photo else 'Defragmenting Drive C', font=font(28), fill=(255, 255, 255))
        for k in range(3):                                                          # three title buttons, drawn
            bx = WX1 - 52 - k * 44; bevel(d, bx, WY0 + 13, bx + 36, WY0 + 47, fill=FACE)
        bx = WX1 - 52; d.line([(bx + 10, WY0 + 21), (bx + 26, WY0 + 39)], fill=DARK, width=4); d.line([(bx + 26, WY0 + 21), (bx + 10, WY0 + 39)], fill=DARK, width=4)
        d.rectangle([WX1 - 52 - 44 + 9, WY0 + 20, WX1 - 52 - 44 + 27, WY0 + 39], outline=DARK, width=3)
        d.line([(WX1 - 52 - 88 + 10, WY0 + 38), (WX1 - 52 - 88 + 26, WY0 + 38)], fill=DARK, width=4)
        gx1, gy1 = GX + COLS * PITCH, GY + ROWS * PITCH
        bevel(d, GX - 10, GY - 10, gx1 + 8, gy1 + 8, sunk=True, fill=(250, 250, 248))
        # legend
        ly = gy1 + 22; f = font(24, False)
        items = ([('not yet in place', tuple(self.fcol[0])), ('in place', tuple(self.done_col))] if self.look == 'classic' else []) + ([] if self.photo else [('free space', (250, 250, 248))])
        x = GX
        for name, col in items:
            if col is None: continue
            d.rectangle([x, ly, x + 22, ly + 22], fill=col, outline=DARK); d.text((x + 32, ly - 2), name, font=f, fill=DARK)
            x += 52 + int(d.textlength(name, font=f)) + 24
        if self.look == 'rainbow':
            d.text((x, ly - 2), '(one colour a file)', font=f, fill=(80, 80, 80))
        if self.photo: d.text((GX, ly - 2), '%d x %d pixels, 1 photo' % (COLS, ROWS), font=f, fill=DARK)
        self.bar = (GX, ly + 82, gx1, ly + 124)
        bevel(d, *self.bar, sunk=True, fill=(250, 250, 248))
        return np.asarray(im).copy()

    def cell_xy(self, c):
        return GX + (c % COLS) * PITCH, GY + (c // COLS) * PITCH

    def grid(self, f, A, placed, landed, i):
        cols = self.fcol[np.where(A < 0, self.nfiles, A)]
        if self.look == 'classic':
            cols = np.where((placed & (A >= 0))[:, None], self.done_col[None, :], cols)
        cols = cols.astype(np.float32)
        flash = np.clip(1 - (i - landed) / 6.0, 0, 1)[:, None]                     # a block that just landed flashes white
        cols = cols + (255 - cols) * 0.75 * flash
        cols[A == -2] = (232, 232, 230)
        g = cols.reshape(ROWS, COLS, 3).astype(np.uint8)
        big = np.repeat(np.repeat(g, PITCH, 0), PITCH, 1)
        m = np.zeros((PITCH, PITCH), bool); m[:BLOCK, :BLOCK] = True
        mask = np.tile(m, (ROWS, COLS))
        reg = f[GY:GY + ROWS * PITCH, GX:GX + COLS * PITCH]
        reg[mask] = big[mask]
        # a subtle bevel on every block: light top row, dark bottom row
        top = np.zeros_like(m); top[0, :BLOCK] = True; bot = np.zeros_like(m); bot[BLOCK - 1, :BLOCK] = True
        tt, bb = np.tile(top, (ROWS, COLS)), np.tile(bot, (ROWS, COLS))
        reg[tt] = np.minimum(255, reg[tt].astype(int) + 50).astype(np.uint8); reg[bb] = (reg[bb] * 0.72).astype(np.uint8)

    def block(self, f, x, y, col, lift):
        s = BLOCK + int(round(8 * lift)); x, y = int(round(x - (s - BLOCK) / 2)), int(round(y - (s - BLOCK) / 2))
        sh = int(round(10 * lift))
        cv2.rectangle(f, (x + sh, y + sh), (x + sh + s - 1, y + sh + s - 1), (90, 90, 90), -1)
        cv2.rectangle(f, (x, y), (x + s - 1, y + s - 1), tuple(int(v) for v in col), -1)
        cv2.rectangle(f, (x, y), (x + s - 1, y + s - 1), (30, 30, 30), 1)

    def progress(self, nxt):
        return min(1.0, nxt / (COLS * ROWS))

    def text(self, f, i, prog, done):
        im = Image.fromarray(f); d = ImageDraw.Draw(im)
        if self.line:
            fl = font(52); w = d.textlength(self.line, font=fl)
            while w > 1000: fl = font(fl.size - 2); w = d.textlength(self.line, font=fl)
            d.text(((W - w) / 2 + 3, 235), self.line, font=fl, fill=(0, 50, 52)); d.text(((W - w) / 2, 232), self.line, font=fl, fill=(255, 255, 255))
        x0, y0, x1, y1 = self.bar; fs = font(30)
        status = ('1 photo recovered.' if done else 'Recovering file...') if self.photo else 'Defragmentation is complete.' if done else ('Reading drive information...' if prog == 0 else 'Defragmenting file system...')
        d.text((x0, y0 - 46), status, font=fs, fill=DARK)
        pct = '%d%% complete' % int(prog * 100); d.text((x1 - d.textlength(pct, font=fs), y0 - 46), pct, font=fs, fill=DARK)
        if self.credit:
            fc = font(30, False); w = d.textlength(self.credit, font=fc); d.text(((W - w) / 2, 1466), self.credit, font=fc, fill=(200, 236, 236))
        out = np.asarray(im).copy()
        # the progress bar: segmented blue blocks, as the old ones were
        segs = int((x1 - x0 - 12) // 26); on = int(round(prog * segs))
        for k in range(on):
            sx = x0 + 6 + k * 26; out[y0 + 7:y1 - 6, sx:sx + 22] = (20, 40, 170)
        return out

    def dialog(self, f, u):
        """The end: a small box over the grid, 'Defragmentation is complete.' with an OK button, popping in (u 0..1)."""
        if u <= 0: return f
        s = 0.86 + 0.14 * min(1, u * 1.6)
        bw, bh = int(640 * s), int(240 * s); x0, y0 = (W - bw) // 2, GY + ROWS * PITCH - 260 + (240 - bh) // 2     # over the free space at the bottom: the finished drive stays in view
        im = Image.fromarray(f); d = ImageDraw.Draw(im)
        d.rectangle([x0 + 12, y0 + 12, x0 + bw + 12, y0 + bh + 12], fill=(60, 60, 60))
        bevel(d, x0, y0, x0 + bw, y0 + bh, fill=FACE)
        for x in range(x0 + 5, x0 + bw - 4):
            v = (x - x0) / bw; d.line([(x, y0 + 5), (x, y0 + int(46 * s))], fill=(int(8 + 20 * v), int(24 + 110 * v), int(110 + 100 * v)))
        d.text((x0 + 18, y0 + 11), 'Drive C', font=font(int(26 * s)), fill=(255, 255, 255))
        d.text((x0 + 36, y0 + int(80 * s)), 'Defragmentation is complete.', font=font(int(32 * s)), fill=DARK)
        bx, by = x0 + bw // 2 - int(80 * s), y0 + int(160 * s)
        bevel(d, bx, by, bx + int(160 * s), by + int(56 * s), fill=FACE)
        fo = font(int(28 * s)); d.text((bx + int(80 * s) - d.textlength('OK', font=fo) / 2, by + int(12 * s)), 'OK', font=fo, fill=DARK)
        return np.asarray(im).copy()

    def raw(self, i):
        f = self.static.copy()
        A, placed, air, landed, nxt = self.state(i)
        done = i >= self.t_done
        self.grid(f, A, placed, landed, i)
        for (p, q, want, other, u) in air:
            e = u * u * (3 - 2 * u); lift = math.sin(math.pi * u)
            (px, py), (qx, qy) = self.cell_xy(p), self.cell_xy(q)
            col = self.fcol[want] if not (self.look == 'classic') else self.done_col
            self.block(f, qx + (px - qx) * e, qy + (py - qy) * e - 30 * lift, col, lift)
            if other >= 0: self.block(f, px + (qx - px) * e, py + (qy - py) * e + 12 * lift, self.fcol[other], lift * 0.6)
        if not done and nxt < COLS * ROWS:                                         # the walk's head: a red frame on its cell
            x, y = self.cell_xy(nxt); cv2.rectangle(f, (x - 3, y - 3), (x + BLOCK + 2, y + BLOCK + 2), (220, 30, 30), 3)
        f = self.text(f, i, 1.0 if done else self.progress(nxt), done)
        if done and not self.photo:
            beat_after = self.t_done + 0.25 * FPS
            f = self.dialog(f, (i - beat_after) / 5.0)
        return f

    def frame(self, i):
        f = self.raw(i)
        k = i - (self.n - FADE)
        if k >= 0:                                                                  # fade into frame 0: the loop
            if not hasattr(self, '_f0'): self._f0 = self.raw(0).astype(np.float32)
            u = (k + 1) / (FADE + 1); f = (f * (1 - u) + self._f0 * u).astype(np.uint8)
        return f

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((540, 960), Image.LANCZOS) for f in fs]
            sheet = Image.new('RGB', (540 * len(ims), 960))
            for j, im in enumerate(ims): sheet.paste(im, (540 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames,', len(self.moves), 'moves, done at', int(self.t_done)); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 90 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['plan'] = dict(caption=self.line or 'defragmenting drive C', photo=self.photo or '', moves=len(self.moves), files=self.nfiles,
                                             done_s=round(self.t_done / FPS, 2), seconds=round(self.n / FPS, 2))
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


_credit.attach(Video, 'defrag')      # the `credit` knob (studio/credit.py)

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
