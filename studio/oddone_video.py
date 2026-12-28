#!/usr/bin/env python3
"""One of these is wrong: a grid of little things all moving to the song, and one that is not like the rest
(@8bit.tests, style `oddone`).

    python studio/oddone_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/oddone_video.py SONG_DIR SEED SHEET.png --frames 0,100,330

After screenshots Dylan sent (2026-12-15): @looppuzzle ("one arrow is spinning the wrong way", "one clock is running
backwards": a lettered and numbered grid, 8 x 8 to 10 x 10, on paper) and @mglitchlab ("spot the cheater": 8 x 10
figures in neon on navy). Like them, ours never shows the answer (Dylan, 2026-12-15: "don't answer at the end, we want
them to rewatch and comment"): the video is cut to a whole number of four-beat bars so the grid ends exactly as it
began and loops without a seam, and the answer is kept in the recipe's plan (`answer`), never drawn. Unlike them it
carries no "comment the square" line: asking for comments is engagement bait (CLAUDE.md). The puzzle is the invitation.

Every cell moves on the song's beat, so the odd one is odd against the music:
  arrows   every arrow makes a quarter turn a beat; one turns the other way
  clocks   every hand goes round clockwise, a quarter a beat; one runs backwards
  bars     every bar jumps on the beat; one jumps half a beat late
2026-12-22 (Dylan: put the two of us in the puzzles; every post over 20,000 was clocks or arrows, things that turn), four more that turn:
  records  every record makes a quarter turn a beat; one goes backwards
  spin     eighty Dylans turn on the spot, a quarter a beat; one turns the other way
  moonwalk eighty Nicks walk to the beat; one is moonwalking (his standing foot slides forwards)
  nod      everybody nods yes on the beat; one shakes his head no
2026-12-24 (a screenshot Dylan sent: 99 chewing faces, one with its mouth shut), kind `choir`, with its own knob `slip`:
  choir    eighty little monsters sing the song: mouths open on the real syllables (the words' measured starts and the voice's own attacks)
           shut   each sings its own half of them; one never opens its mouth
           late   they all sing together; one is a beat behind
           part   the yellow ones sing the voice, the blue ones the drums; one blue one sings the yellow part
Drawn small (360 x 640) and shown at three times the size, in our 5 x 7 pixel font, like the rest of the page.
  whole video   the claim ("ONE ARROW SPINS THE WRONG WAY") and "FIND IT BEFORE IT LOOPS"
tests/test_oddone.py checks that exactly one cell differs from the rule, that no frame gives it away, and that the last
frame leads back into the first.
2026-12-23 (Dylan: "everyone's saying 8bit tests off the beat is too easy haha"), the knob `level`:
  one      everything above, as it always was
  three    LEVEL 1, 2, 3 in one video, changing on bar lines, an odd one somewhere new in each (class Level):
           1  the page as it was, 80 cells
           2  99 cells (90 people), each moving on its own beats of the bar, so something always moves; the late bar is a quarter beat late
           3  130 cells (100 people), and each kind's own distraction: heights and colours that change, quicker and shorter
              turns, two walking speeds, swaying; the late bar is LATE3 = 3 frames (100 ms) late
How late is still fair: Guttman, Gilroy and Blake (Vision Research 2006, PMC1866300) found people need about 33 ms to tell
that one element among constantly changing ones is out of step, and that is one frame here. Three frames is three times
that, on a jump of 1-3 mm on a phone, five or more times in the level. Lateness is counted in whole frames, so it is the same at
every jump. The others hang at the top for one frame up to two frames longer than the odd one is late, each its own time, so the odd
one's fall looks like theirs and no still frame shows it alone at its height: only the moment it leaps tells.
The grid closes and the next one opens in the half beat before the bar line, level 3 into level 1 too, so the loop has no seam.
Knobs (studio/knobs.py): kind (the subject), level, field (how the starting angles are laid out), palette.
Exits 3 (no video) under 8 s.
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
import reply_facts
from pixel import G

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
LW, LH, UP = 360, 640, 3
COLS, ROWS, CELL = 8, 10, 36
GX, GY = 54, 180                                  # the grid's top-left corner
KINDS = ['arrows', 'clocks', 'bars', 'records', 'spin', 'moonwalk', 'nod']
PEOPLE = ('spin', 'moonwalk', 'nod')
SLIPS = {'shut': ('ONE OF THEM KEEPS', 'ITS MOUTH SHUT'), 'late': ('ONE OF THEM SINGS', 'A BEAT LATE'), 'part': ('ONE BLUE ONE SINGS', 'THE YELLOW PART')}
CHOIR = [(255, 206, 74), (84, 156, 255), (255, 112, 140), (110, 220, 150)]     # yellow and blue first: `part` uses only those
FIELDS = ['wave', 'swirl', 'rows', 'scatter']
PALETTES = {'neon': ((10, 14, 34), [(90, 220, 255), (255, 90, 140), (120, 255, 150), (255, 210, 80), (180, 120, 255)]),
            'paper': ((232, 226, 210), [(34, 30, 28)]),
            'arcade': ((18, 8, 30), [(255, 80, 200), (80, 240, 255), (255, 240, 100)]),
            'forest': ((8, 24, 20), [(150, 240, 170), (240, 230, 150), (120, 200, 255)])}
CLAIM = {'arrows': ('ONE ARROW SPINS', 'THE WRONG WAY'), 'clocks': ('ONE CLOCK RUNS', 'BACKWARDS'), 'bars': ('ONE OF THESE IS', 'OFF THE BEAT'),
         'records': ('ONE RECORD SPINS', 'BACKWARDS'), 'spin': ('ONE GUY TURNS', 'THE WRONG WAY'), 'moonwalk': ('ONE GUY IS', 'MOONWALKING'), 'nod': ('EVERYONE NODS YES', 'ONE SAYS NO')}
LEVELS = ['one', 'three']                         # `three` is off (weight 0) until Dylan has seen it: nightly.yaml `dice:` turns it on
LEVEL_INK = [(110, 235, 130), (255, 212, 70), (255, 92, 96)]
PAPER_INKS = [(34, 30, 28), (176, 52, 44), (36, 84, 150)]     # paper has one ink; level 3 needs colours to change
LATE3 = 3                                         # frames: see the note at the top
CLOSE = 0.25                                      # beats: a level's grid closes in this long, the next opens in as long again
SUB = 'FIND IT BEFORE IT LOOPS'
TURN = 0.6                                        # the part of a beat a quarter turn takes: it lands, then waits


def text(c, s, x, y, sc, col, align='c'):
    """A line in our 5x7 pixel font on canvas c, at sc canvas pixels a font pixel; (x, y) is its top-centre, -left or -right."""
    s = s.upper(); w = (len(s) * 6 - 1) * sc; x0 = int(x - w / 2) if align == 'c' else int(x - w) if align == 'r' else int(x)
    for j, ch in enumerate(s):
        g = G.get(ch, G[' '])
        for k, v in enumerate(g):
            if v == '#':
                px, py = x0 + (j * 6 + k % 5) * sc, y + (k // 5) * sc
                c[py:py + sc, px:px + sc] = col
    return w


SKIN, WHITE, DARK = (244, 200, 164), (248, 246, 240), (40, 26, 30)
COAT = {'red': ((224, 54, 46), (150, 28, 30)), 'blue': ((52, 150, 238), (26, 88, 168))}


def person(c, x, y, who, face=0, step=None, hop=0, nod=0, shake=0, mirror=1):
    """One of the two, about 22 x 33 canvas pixels, his feet at (x, y). face: 0 front, 1 his side (nose to the right), 2 back, 3 the other
    side. step: None standing, else the walk's phase in turns. nod / shake: how far the face has gone down / across (pixels)."""
    A, B = COAT[who]; y -= hop

    def box(x0, y0, w, h, col): c[y + y0:y + y0 + h, x + x0:x + x0 + w] = col
    side = face in (1, 3); d = 1 if face != 3 else -1; d *= mirror

    def bx(x0, y0, w, h, col): box(x0 if d > 0 else -x0 - w, y0, w, h, col)                  # the same, turned round when he looks left
    if step is None:
        for s in (-5, 1): box(s, -6, 4, 6, (52, 62, 104)); box(s, -2, 4, 2, DARK)
    else:
        for k in (0.5, 0.0):                                       # a foot is on the ground for half the turn, sliding back, and in the air for the other half
            p = (step + k) % 1.0; fx, up = (8 - 32 * p, 0) if p < 0.5 else (-8 + 32 * (p - 0.5), int(round(4 * math.sin((p - 0.5) * 2 * math.pi))))
            fx = int(round(fx)); col = (150, 160, 214) if k == 0 else (96, 104, 158)
            for q in range(6): bx(int(round(fx * q / 5)) - 2, -7 + q - (up if q > 3 else 0), 4, 1, col)
            bx(fx - 2, -3 - up, 7, 3, WHITE if k == 0 else (204, 200, 210))
    if side: bx(-4, -15, 8, 9, A); bx(2, -15, 2, 9, WHITE); bx(-2, -13, 3, 6, B)
    else:
        box(-7, -15, 14, 9, A); box(-9, -14, 2, 7, B); box(7, -14, 2, 7, B)
        if face == 0: box(-2, -15, 4, 9, WHITE)
        else: box(-1, -15, 2, 9, B)
    hy = -26 + (nod if face == 0 else 0)
    if side: bx(-6, hy, 12, 11, SKIN); bx(6, hy + 5, 2, 2, SKIN); bx(2, hy + 4, 2, 3, DARK); bx(-6, hy + 2, 4, 7, (96, 60, 40))
    else:
        box(-7, hy, 14, 11, SKIN if face == 0 else (96, 60, 40))
        if face == 0: box(-4 + shake, hy + 4, 2, 3, DARK); box(2 + shake, hy + 4, 2, 3, DARK); box(-1 + shake, hy + 8, 3, 1, (170, 80, 70))
        else: box(-7, hy + 9, 14, 2, SKIN)
    if who == 'red':
        for q in range(6): bx(-6 + q // 2, hy - 1 - q, 13 - q - q // 2, 1, A)
        bx(4, hy - 5, 5, 3, A); bx(7, hy - 3, 3, 3, WHITE); box(-8 if not side else -7, hy - 1, 16 if not side else 14, 3, WHITE)
    else:
        for q in range(9): bx(-6 + q * 6 // 8, hy - 1 - q, max(2, 12 - q * 10 // 8), 1, A)
        box(-6, hy - 3, 12, 2, (150, 214, 255)); bx(-1, hy - 11, 3, 3, WHITE)


def singer(c, x, y, col, look, m):
    """A little monster about 28 canvas pixels across. look: 0 horns, 1 a tuft, 2 round ears. m: 0 its mouth is shut .. 1 wide open."""
    lo = tuple(int(v * .66) for v in col); hi = tuple(int(v + (255 - v) * .45) for v in col)
    def b(x0, y0, w, h, q): c[y + y0:y + y0 + h, x + x0:x + x0 + w] = q
    if look == 0: [b(s, -17, 3, 5, WHITE) for s in (-10, 7)]
    elif look == 1: [b(s, -17 + abs(s + 1) // 2, 2, 5, lo) for s in (-5, -1, 3)]
    else: [b(s, -16, 7, 7, lo) for s in (-13, 6)]
    for k, w in enumerate((8, 11, 13)): b(-w, -13 + k, 2 * w, 28 - 2 * k, col)
    b(-9, -12, 14, 2, hi); b(-11, 13, 22, 2, lo); [b(s, 14, 6, 3, lo) for s in (-9, 3)]
    for s in (-8, 2): b(s, -8, 6, 6, WHITE); b(s + 2, -6 if m < .5 else -8, 3, 4, DARK)
    h = int(round(10 * m))
    if h < 2: b(-6, 4, 12, 2, DARK); return
    b(-7, 1, 14, h + 1, DARK); b(-6, h + 2, 12, 1, DARK); b(-4, 1, 3, 2, WHITE); b(1, 1, 3, 2, WHITE)
    if h > 6: b(-4, h - 1, 8, 3, (240, 90, 110))


def name_of(r, c):
    return 'ABCDEFGHIJ'[c] + str(r + 1)


def split_bars(n):
    """How many bars each level gets out of n: a short easy one, the longest for the hard one."""
    a = 1 if n < 7 else 2; b = max(1, (n - a) * 2 // 5)
    return a, b, n - a - b


class Level:
    """One level's grid: its size, which beats of the bar each cell moves on, its colours, and its odd one (never on the
    rim, never near another level's)."""

    def __init__(self, n, kind, start, end, cols, spb, r, away):
        self.n, self.start, self.end, self.kind = n, start, end, kind; people = kind in PEOPLE
        self.cols, self.rows = reply_facts.grid(kind, n); self.cw, self.ch = [(36, 36), (32, 36) if people else (32, 33), (29, 36) if people else (29, 28)][n - 1]      # the size is shared with the comment replies
        self.gx, self.gy = [(GX, GY), (54, GY), (54, GY)][n - 1]; self.k = min(self.cw, self.ch) / CELL
        inner = [(a, b) for a in range(1, self.rows - 1) for b in range(1, self.cols - 1)]
        far = [q for q in inner if all(math.dist(self.middle(*q), z) > 90 for z in away)]; self.odd = r.choice(far)
        self.late = [int(round(spb / 2)), max(LATE3 + 1, int(round(spb / 4))), LATE3][n - 1]
        self.turn = (TURN, 0.5, 0.35)[n - 1]
        grid = lambda f: [[f() for _c in range(self.cols)] for _r in range(self.rows)]
        moves = 4 if n == 1 or kind == 'moonwalk' else 2 if kind == 'bars' or n == 2 else 3
        self.on = grid(lambda: tuple(sorted(r.sample(range(4), moves)))); self.angle0 = grid(lambda: r.randrange(8) * 45.0)
        self.step = grid(lambda: r.choice([45.0, 90.0]) if n == 3 and kind != 'spin' else 90.0)
        self.phase = grid(lambda: r.randrange(4) / 4); self.way = grid(lambda: r.choice([1, -1]) if n > 1 else 1); self.rate = grid(lambda: r.choice([0.5, 0.25]) if n == 3 else 0.5)
        self.high = [grid(lambda: r.uniform(0.5, 1.0) if n == 3 else 1.0) for _ in range(8)]                 # two bars of heights, round and round
        self.hang = grid(lambda: r.randrange(1, self.late + 3) if n > 1 else 0)                               # frames at the top before a bar falls
        if n > 1:
            a, b = self.odd; self.hang[a][b] = 1
            for h in self.high: h[a][b] = min(h[a][b], 0.9)
        self.hue = [grid(lambda: r.randrange(len(cols)))]; self.inks = cols
        for _ in range(int(end - start) + 1):                                    # level 3: a fifth of the cells change colour on every beat, moving or not
            self.hue.append([[r.randrange(len(cols)) if n == 3 and r.random() < 0.2 else h for h in row] for row in self.hue[-1]])

    def middle(self, r, c): return self.gx + c * self.cw + self.cw // 2, self.gy + r * self.ch + self.ch // 2
    def colour(self, r, c, lb): return self.inks[self.hue[min(len(self.hue) - 1, max(0, math.floor(lb)))][r][c]]

    def since(self, r, c, lb):
        """(beats since this cell's latest beat, that beat). The pattern runs on before the level starts and after it ends."""
        k = math.floor(lb)
        while k % 4 not in self.on[r][c]: k -= 1
        return lb - k, k

    def turns(self, r, c, lb):
        """Turns made by local beat lb: one on each of the cell's beats, done in the first `turn` of the beat, eased."""
        k = math.floor(lb); on = self.on[r][c]; done = (k // 4) * len(on) + sum(q < k % 4 for q in on)
        u = min(1.0, (lb - k) / self.turn) if k % 4 in on else 0.0
        return done + u * u * (3 - 2 * u)


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1; self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.kind = K.pick('kind', KINDS + (['choir'] if K.FORCED.get('kind') == 'choir' or K.DICE.get('kind', {}).get('choir') else []), r)      # off the menu until nightly.yaml's dice ask for it: the other kinds come out as before
        self.field = K.pick('field', FIELDS, r); self.palette = K.pick('palette', sorted(PALETTES), r)
        if self.kind in ('spin', 'moonwalk') and self.field == 'rows': self.field = 'scatter'      # a whole row alike gives him away at a glance
        self.level = K.pick('level', LEVELS, random.Random(seed * 31 + 23), weights=[1, 0])                # its own dice: the other knobs come out as before
        if self.kind == 'choir': self.level = K.CHOSEN['level'] = 'one'; K.drop('field')
        if self.kind == 'bars' and K.WEIGHTS['level']['three'] > 0 and self.level == 'one': self.level = K.CHOSEN['level'] = 'three'      # one bar half a beat late is too easy alone: with levels on, bars always has them
        if self.level == 'three' and self.plan_levels(song, seed, t0, t1): return
        if self.level == 'three': self.level = K.CHOSEN['level'] = 'one'                                 # too short a stretch for three levels
        a = audio.load(self.slug, t0, t1); self.n = n = min(a['n'], int(15.5 * FPS))
        if n < 8 * FPS: print('not rendered: %.1f s is too short' % (n / FPS)); sys.exit(3)
        self.t1 = t0 + n / FPS
        self.spb = a['spb'] * FPS
        while self.spb < 12: self.spb *= 2                                       # a move every 0.4 s at the fastest
        self.first = float(a['beats'][0][1]) if a['beats'] else 0.0
        self.title = song.get('title', self.slug); self.credit = '%s - %s' % (self.title, song.get('artist', 'Close Quarters'))
        bars = int(n // (4 * self.spb)); self.n = n = int(round(bars * 4 * self.spb)); self.t1 = t0 + n / FPS      # whole bars: every arrow is back where it began, so the loop has no seam
        rr = random.Random(seed + 11)
        self.odd = (rr.randrange(1, ROWS - 1), rr.randrange(1, COLS - 1))        # never on the rim, where the eye starts
        self.bg, cols = PALETTES[self.palette]
        self.col = [[cols[rr.randrange(len(cols))] for _c in range(COLS)] for _r in range(ROWS)]
        cy, cx = (ROWS - 1) / 2, (COLS - 1) / 2
        f = {'wave': lambda r_, c_: (r_ + c_) * 22.5, 'rows': lambda r_, c_: r_ * 45.0 + (c_ % 2) * 22.5,
             'swirl': lambda r_, c_: math.degrees(math.atan2(r_ - cy, c_ - cx)) + 90, 'scatter': lambda r_, c_: rr.randrange(8) * 45.0}[self.field]
        self.start = [[f(r_, c_) for c_ in range(COLS)] for r_ in range(ROWS)]
        if self.kind in PEOPLE:
            self.bg = {'spin': (16, 58, 62), 'moonwalk': (38, 22, 58), 'nod': (30, 34, 70)}[self.kind]; rs = random.Random(seed + 5)
            self.who = [[{'spin': 'red', 'moonwalk': 'blue'}.get(self.kind) or rs.choice(['red', 'blue']) for _c in range(COLS)] for _r in range(ROWS)]
        self.ink = (40, 36, 34) if sum(self.bg) > 380 else (236, 236, 244); self.dim = tuple(int(b + (i - b) * 0.45) for b, i in zip(self.bg, self.ink))
        self.claim = CLAIM.get(self.kind)
        if self.kind == 'choir': self.plan_choir(song_dir, song)
        self.caption = '%s %s' % tuple(x.lower() for x in self.claim)

    def plan_levels(self, song, seed, t0, t1):
        """Three levels over whole bars, from a downbeat of the song's measured beat map. False where four bars do not fit."""
        spb = 60 / song['tempo']; m = 1
        while spb * m * FPS < 12: m *= 2
        b0 = math.ceil(audio.beat_of_time(song, t0) / (4 * m) - 1e-6) * 4 * m; at = lambda b: audio.time_of_beat(song, b0 + b * m); last = min(t1, at(0) + 20.0); bars = 0
        while at(4 * bars + 4) <= last + 1e-6: bars += 1
        if bars < 4 or at(4 * bars) - at(0) < 8: return False
        self.map, self.b0, self.m = song, b0, m; self.t0, self.t1 = at(0), at(4 * bars); self.n = n = int(round((self.t1 - self.t0) * FPS)); self.t1 = self.t0 + n / FPS
        self.spb = n / (4.0 * bars); self.first = 0.0; self.title = song.get('title', self.slug); self.credit = '%s - %s' % (self.title, song.get('artist', 'Close Quarters')); K.drop('field')
        rr = random.Random(seed + 11); self.bg, cols = PALETTES[self.palette]; cols = PAPER_INKS if self.palette == 'paper' else cols
        if self.kind in PEOPLE: self.bg = {'spin': (16, 58, 62), 'moonwalk': (38, 22, 58), 'nod': (30, 34, 70)}[self.kind]; self.who = [[{'spin': 'red', 'moonwalk': 'blue'}.get(self.kind) or rr.choice(['red', 'blue']) for _c in range(10)] for _r in range(13)]
        self.ink = (40, 36, 34) if sum(self.bg) > 380 else (236, 236, 244); self.dim = tuple(int(b + (i - b) * 0.45) for b, i in zip(self.bg, self.ink)); self.caption = '%s %s' % tuple(x.lower() for x in CLAIM[self.kind])
        self.lv = []; b = 0; away = []
        for k, q in enumerate(split_bars(bars), 1): L = Level(k, self.kind, b, b + 4 * q, cols, self.spb, rr, away); self.lv.append(L); away.append(L.middle(*L.odd)); b = L.end
        self.beats = b; self.odd = self.lv[0].odd
        return True

    def mbeat(self, i): return (audio.beat_of_time(self.map, self.t0 + i / FPS) - self.b0) / self.m + 1e-4

    def shown(self, i):
        """(the level on screen at frame i, how far its cells are open 0..1, the beat its clock starts from)."""
        lap = self.beats if i >= self.n else 0; b = self.mbeat(i) - lap; k = next((j for j, L in enumerate(self.lv) if b < L.end), 2); L = self.lv[k]; left = L.end - b
        if left >= 2 * CLOSE: return L, 1.0, L.start + lap
        if left >= CLOSE: return L, (left - CLOSE) / CLOSE, L.start + lap
        return self.lv[(k + 1) % 3], 1 - left / CLOSE, L.end + lap

    def bar_up(self, L, r, c, i, start):
        """0..1, how high a bar of a level stands: up on its beats, hanging there for a few frames, then falling."""
        odd = (r, c) == L.odd; u, k = L.since(r, c, self.mbeat(i - (L.late if odd else 0)) - start)
        return L.high[k % 8][r][c] * math.exp((-4.0 if L.n == 1 else -3.0) * max(0.0, u - L.hang[r][c] / self.spb))

    def level_frame(self, i):
        L, wide, start = self.shown(i); lb = self.mbeat(i) - start
        c = np.empty((LH, LW, 3), np.uint8); c[:] = self.bg; l1, l2 = CLAIM[self.kind]
        text(c, l1, LW // 2, 54, 3, self.ink); text(c, l2, LW // 2, 80, 3, self.ink)
        light = sum(self.bg) > 380; hot = tuple(int(v * .62) for v in LEVEL_INK[L.n - 1]) if light else LEVEL_INK[L.n - 1]; name = 'LEVEL %d' % L.n
        if lb < 1: c[106:142, LW // 2 - 88:LW // 2 + 88] = hot; text(c, name, LW // 2, 110, 4, self.bg)     # new level: its name on a plate for the first beat
        else: text(c, name, LW // 2, 110, 4, hot)
        for q in range(L.cols): text(c, 'ABCDEFGHIJ'[q], L.gx + q * L.cw + L.cw // 2, GY - 16, 1, self.dim)
        for r in range(L.rows): text(c, str(r + 1), L.gx - 4, L.gy + r * L.ch + L.ch // 2 - 3, 1, self.dim, 'r')
        for r in range(L.rows):
            for q in range(L.cols): self.level_cell(c, L, r, q, i, lb, start)
        if wide < 1:                                                             # every cell closes and opens alike, whatever is in it
            hw, hh = int(round(L.cw / 2 * wide)), int(round(L.ch / 2 * wide)); keep = np.zeros((LH, LW), bool)
            for r in range(L.rows):
                for q in range(L.cols): x, y = L.middle(r, q); keep[y - hh:y + hh, x - hw:x + hw] = True
            keep[:GY - 1] = True; keep[:, :L.gx] = True; c[~keep] = self.bg
        x = 100
        for V in self.lv:                                                        # how far along, a piece a level
            w = int(160 * (V.end - V.start) / self.beats) - 4; u = min(1.0, max(0.0, ((i + 1) / self.n * self.beats - V.start) / (V.end - V.start))); c[566:568, x:x + w] = self.dim; c[566:568, x:x + int(w * u)] = self.ink; x += w + 4
        if self.credit and 'tag' not in str(getattr(getattr(self, 'song_credit', None), 'mode', '')): text(c, self.credit, LW // 2, 590, 1, self.dim)
        return c

    def level_cell(self, c, L, r, q, i, lb, start):
        x, y = L.middle(r, q); odd = (r, q) == L.odd; colour = L.colour(r, q, lb); s = -1 if odd else 1
        if self.kind == 'bars':
            foot = y + L.ch // 2 - 4; w = int(round(10 * L.k)); h = int(round(4 + (L.ch - 13) * self.bar_up(L, r, q, i, start))) + (1 if L.n == 1 else 0)
            c[foot - h:foot, x - w:x + w] = colour; c[foot + 1:foot + 2, x - w - 3:x + w + 3] = self.dim; return
        if self.kind not in PEOPLE: return self.dial(c, x, y, math.radians(L.angle0[r][q] + s * L.step[r][q] * L.turns(r, q, lb)), colour, L.k)
        who = self.who[r][q]; b = lb; u = b - math.floor(b); here = math.floor(b) % 4 in L.on[r][q]; y += 17
        if self.kind == 'spin':
            k = int(math.floor(L.turns(r, q, lb) + 0.5)); hop = int(round(3 * math.sin(math.pi * min(1.0, u / L.turn)))) if here else 0
            person(c, x, y, who, (int(L.angle0[r][q] // 90) + s * k) % 4, hop=hop)
        elif self.kind == 'moonwalk':                                            # from level 2 half of them walk to the left, the ground under each going his way
            d = L.way[r][q]; ph = b * L.rate[r][q] + L.angle0[r][q] / 360; person(c, x, y, who, 1, step=ph * s, hop=1 if u < .3 else 0, mirror=d)
            for g in range(3): gx = x + d * int(round((g * 10 - b * L.rate[r][q] * 16) % 30 - 14)); c[y:y + 1, min(gx, gx + d * 2):max(gx, gx + d * 2)] = self.dim
        else:                                                                    # level 3: everybody sways and hops as well
            w = math.sin(2 * math.pi * (b / 2 + (L.phase[r][q] if L.n > 1 else .25 * (r % 2)))); sway = int(round(1.4 * math.sin(2 * math.pi * (b / 4 + L.phase[q][r % L.cols])))) if L.n == 3 else 0
            person(c, x + sway, y, who, 0, nod=0 if odd else int(round(1.4 + 1.4 * w)), shake=int(round(2.4 * w)) if odd else 0, hop=int(round(2 * max(0.0, math.sin(math.pi * min(1.0, u / .5))))) if L.n == 3 and here else 0)

    # ---- the choir
    def plan_choir(self, song_dir, song):
        """When mouths open: `tune` is [(first frame, last frame)], one per syllable the voice really sings here, `drum` the same for the kick
        and snare. Where hardly anybody sings, all of them do the drums (and `part` becomes `shut`)."""
        r = random.Random(self.seed + 29); slip = K.pick('slip', list(SLIPS), r); a = audio.load(self.slug, self.t0, self.t1); env = a['vocals']; at = []
        p = os.path.join(song_dir, 'lines.json')
        if os.path.exists(p):
            lines = json.load(open(p)); lines = lines if isinstance(lines, list) else lines.get('lines', []); words = [w[1] - self.t0 for L in lines for w in (L[1] if isinstance(L, list) and len(L) > 1 and isinstance(L[1], list) else L.get('words', []) if isinstance(L, dict) else []) if len(w) > 1]; at = [w for w in words if 0 <= w < self.n / FPS]
        y, sr = audio.stretch(song_dir, 'Vocals', self.t0, self.t1, float(song.get('stems_start_sec') or 0)); hits, _ = audio.onsets(y, sr); loud = lambda t: env[min(len(env) - 1, int(t * FPS) + 1)]
        at = [t for t in at if loud(t) > .12]; at += [float(t) for t in hits if loud(t) > .25 and all(abs(t - q) > .11 for q in at)]
        def spans(ts, sung):
            out = []
            for t in sorted(ts):
                f = int(round(t * FPS))
                if f >= self.n - 3 or f < 1 or (out and f - out[-1][0] < 4): continue
                if out: out[-1][1] = min(out[-1][1], f - 2)
                e = f + 2
                while e < min(self.n - 2, f + (12 if sung else 5)) and (not sung or env[min(e, len(env) - 1)] > .18): e += 1
                out.append([f, e])
            return out
        self.tune, self.drum = spans(at, True), spans([t for t, k, s in a['hit_times'] if k != 'hat' and s > .3], False); self.sung = len(self.tune) >= 1.2 * self.n / FPS
        if not self.sung:
            self.tune = self.drum
            if slip == 'part': slip = K.CHOSEN['slip'] = 'shut'
        if len(self.tune) < 10: print('not rendered: %d notes to sing' % len(self.tune)); sys.exit(3)
        self.slip = slip; self.claim = SLIPS[slip]; self.lag = int(round(self.spb)); inks = CHOIR[:2] if slip == 'part' else CHOIR; self.look = [[r.randrange(3) for _c in range(COLS)] for _r in range(ROWS)]; self.col = [[r.choice(inks) for _c in range(COLS)] for _r in range(ROWS)]; self.halves = [[tuple(sorted(r.sample(range(4), 2))) for _c in range(COLS)] for _r in range(ROWS)]
        if slip == 'part': self.col[self.odd[0]][self.odd[1]] = CHOIR[1]
        if self.palette == 'paper': self.bg = (232, 226, 210)

    def mouth(self, r, c, i):
        """0..1, how far cell (r, c)'s mouth is open on frame i."""
        odd = (r, c) == self.odd; notes = self.tune
        if self.slip == 'shut':
            if odd: return 0.
        elif self.slip == 'part' and self.col[r][c] == CHOIR[1] and not odd: notes = self.drum
        i = (i - (self.lag if self.slip == 'late' and odd else 0)) % self.n
        for k, (a, b) in enumerate(notes):
            if a <= i <= b: return 0. if self.slip == 'shut' and k % 4 not in self.halves[r][c] else .6 if i in (a, b) else 1.
        return 0.

    # the rule every cell follows, and the one that breaks it
    def beat(self, i):
        return (i - self.first) / self.spb

    def turns(self, i):
        """Quarter turns made by frame i: one a beat, done in the first TURN of the beat, eased."""
        b = self.beat(i); k = math.floor(b); u = min(1.0, (b - k) / TURN)
        return k + u * u * (3 - 2 * u)

    def sign(self, r, c):
        return -1 if (r, c) == self.odd else 1

    def angle(self, r, c, i):
        """Degrees, clockwise on screen from pointing right: arrows and clock hands."""
        return self.start[r][c] + 90.0 * self.sign(r, c) * self.turns(i)

    def jump(self, r, c, i):
        """0..1, how high a bar stands: up on its beat, falling after. The odd one's beat is half a beat late."""
        b = self.beat(i) - (0.5 if (r, c) == self.odd else 0.0)
        return math.exp(-4.0 * (b - math.floor(b)))

    def cell(self, c, r, col, i, colour):
        x, y = GX + col * CELL + CELL // 2, GY + r * CELL + CELL // 2
        if self.kind == 'bars':
            h = int(round(5 + 23 * self.jump(r, col, i))); c[y + 14 - h:y + 14, x - 10:x + 10] = colour; c[y + 15:y + 16, x - 13:x + 13] = self.dim
            return
        if self.kind in PEOPLE: return self.somebody(c, x, y + 17, r, col, i)
        if self.kind == 'choir': return singer(c, x, y + 1 - (1 if self.beat(i) % 1 < .3 else 0), colour, self.look[r][col], self.mouth(r, col, i))
        self.dial(c, x, y, math.radians(self.angle(r, col, i)), colour)

    def dial(self, c, x, y, th, colour, k=1.0):
        """An arrow, a clock or a record pointing at th (radians, clockwise from the right), k times its usual size."""
        z = lambda v: int(round(v * k)); dx, dy = math.cos(th), math.sin(th)
        if self.kind == 'records':
            rim = (12, 12, 16) if sum(self.bg) > 60 else (26, 26, 34); d = z(6)
            cv2.circle(c, (x, y), z(15), self.dim, -1, cv2.LINE_8); cv2.circle(c, (x, y), z(14), rim, -1, cv2.LINE_8); cv2.circle(c, (x, y), z(11), tuple(v + 26 for v in rim), 1, cv2.LINE_8)
            yy, xx = np.mgrid[-d:d + 1, -d:d + 1]; disc = xx * xx + yy * yy <= 38 * k * k; half = xx * dx + yy * dy > 0; p = c[y - d:y + d + 1, x - d:x + d + 1]; p[disc] = colour; p[disc & half] = WHITE; p[d, d] = rim
            for q in (9, 10, 12): c[y + int(round(q * k * dy)), x + int(round(q * k * dx))] = WHITE
            return
        if self.kind == 'clocks':
            cv2.circle(c, (x, y), z(13), colour, 1, cv2.LINE_8); c[y - z(12):y - z(9), x:x + 1] = colour
            cv2.line(c, (x, y), (int(round(x + 10 * k * dx)), int(round(y + 10 * k * dy))), colour, 2, cv2.LINE_8); return
        p0 = (int(round(x - 12 * k * dx)), int(round(y - 12 * k * dy))); p1 = (int(round(x + 12 * k * dx)), int(round(y + 12 * k * dy)))
        cv2.line(c, p0, p1, colour, 2, cv2.LINE_8)
        for s in (-1, 1):                                                       # the head: two strokes back from the tip
            a = th + math.pi + s * 0.55; cv2.line(c, p1, (int(round(p1[0] + 8 * k * math.cos(a))), int(round(p1[1] + 8 * k * math.sin(a)))), colour, 2, cv2.LINE_8)

    def somebody(self, c, x, y, r, col, i):
        who = self.who[r][col]; b = self.beat(i); u = b - math.floor(b); odd = (r, col) == self.odd
        if self.kind == 'spin':                                     # a hop on the beat, and he lands facing the next way
            k = math.floor(b) + (1 if u >= TURN / 2 else 0); hop = int(round(3 * math.sin(math.pi * min(1.0, u / TURN))))
            person(c, x, y, who, (int(self.start[r][col] // 90) + self.sign(r, col) * k) % 4, hop=hop)
        elif self.kind == 'moonwalk':
            ph = b / 2 + self.start[r][col] / 360.0; person(c, x, y, who, 1, step=-ph if odd else ph, hop=1 if u < .3 else 0)
            for q in range(3): c[y:y + 1, int(x - 15 + (q * 11 - b * 8.25) % 33)] = self.dim              # the ground goes by the same way for all of them
        else:
            s = math.sin(2 * math.pi * (b / 2 + .25 * (r % 2))) ; person(c, x, y, who, 0, nod=0 if odd else int(round(1.4 + 1.4 * s)), shake=int(round(2.4 * s)) if odd else 0)

    def answer(self):
        return ', '.join(name_of(*L.odd) for L in self.lv) if self.level == 'three' else name_of(*self.odd)

    def small(self, i):
        if self.level == 'three': return self.level_frame(i)
        c = np.empty((LH, LW, 3), np.uint8); c[:] = self.bg
        l1, l2 = self.claim
        text(c, l1, LW // 2, 64, 3, self.ink); text(c, l2, LW // 2, 94, 3, self.ink); text(c, SUB, LW // 2, 126, 2, self.dim)
        big = 2 if self.kind == 'choir' else 1; lab = tuple(int(b + (i - b) * .72) for b, i in zip(self.bg, self.ink)) if big == 2 else self.dim      # the choir's rows and columns are named large enough for a phone
        for q in range(COLS): text(c, 'ABCDEFGHIJ'[q], GX + q * CELL + CELL // 2, GY - (22 if big == 2 else 16), big, lab)
        for r in range(ROWS): text(c, str(r + 1), GX - (8 if big == 2 else 12), GY + r * CELL + CELL // 2 - (6 if big == 2 else 3), big, lab, 'r')
        for r in range(ROWS):
            for q in range(COLS):
                self.cell(c, r, q, i, self.col[r][q])                    # the odd one is drawn exactly like the rest: nothing marks it, ever
        u = (i + 1) / self.n; c[566:568, 100:260] = self.dim; c[566:568, 100:100 + int(160 * u)] = self.ink
        if self.credit and 'tag' not in str(getattr(getattr(self, 'song_credit', None), 'mode', '')): text(c, self.credit, LW // 2, 590, 1, self.dim)
        return c

    def frame(self, i):
        return cv2.resize(self.small(i), (W, H), interpolation=cv2.INTER_NEAREST)

    def render(self, out):
        if '--frames' in sys.argv:
            from PIL import Image
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((540, 960), Image.NEAREST) for f in fs]
            sheet = Image.new('RGB', (540 * len(ims), 960))
            for j, im in enumerate(ims): sheet.paste(im, (540 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames', 'beat %.1f frames; odd one %s (never drawn)' % (self.spb, self.answer())); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 90 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        # no -shortest: copying, it cut up to four frames off the end, and the loop jumped (2026-12-23)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['plan'] = dict(caption=self.caption, answer=self.answer())
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


_credit.attach(Video, 'oddone')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
