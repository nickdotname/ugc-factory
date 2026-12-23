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
Drawn small (360 x 640) and shown at three times the size, in our 5 x 7 pixel font, like the rest of the page.
  whole video   the claim ("ONE ARROW SPINS THE WRONG WAY") and "FIND IT BEFORE IT LOOPS"
tests/test_oddone.py checks that exactly one cell differs from the rule, that no frame gives it away, and that the last
frame leads back into the first.
Knobs (studio/knobs.py): kind (the subject), field (how the starting angles are laid out), palette.
Exits 3 (no video) under 8 s.
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
from pixel import G

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
LW, LH, UP = 360, 640, 3
COLS, ROWS, CELL = 8, 10, 36
GX, GY = 54, 180                                  # the grid's top-left corner
KINDS = ['arrows', 'clocks', 'bars', 'records', 'spin', 'moonwalk', 'nod']
PEOPLE = ('spin', 'moonwalk', 'nod')
FIELDS = ['wave', 'swirl', 'rows', 'scatter']
PALETTES = {'neon': ((10, 14, 34), [(90, 220, 255), (255, 90, 140), (120, 255, 150), (255, 210, 80), (180, 120, 255)]),
            'paper': ((232, 226, 210), [(34, 30, 28)]),
            'arcade': ((18, 8, 30), [(255, 80, 200), (80, 240, 255), (255, 240, 100)]),
            'forest': ((8, 24, 20), [(150, 240, 170), (240, 230, 150), (120, 200, 255)])}
CLAIM = {'arrows': ('ONE ARROW SPINS', 'THE WRONG WAY'), 'clocks': ('ONE CLOCK RUNS', 'BACKWARDS'), 'bars': ('ONE OF THESE IS', 'OFF THE BEAT'),
         'records': ('ONE RECORD SPINS', 'BACKWARDS'), 'spin': ('ONE DYLAN TURNS', 'THE WRONG WAY'), 'moonwalk': ('ONE NICK IS', 'MOONWALKING'), 'nod': ('EVERYONE NODS YES', 'ONE SAYS NO')}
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


def name_of(r, c):
    return 'ABCDEFGHIJ'[c] + str(r + 1)


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1; self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.kind = K.pick('kind', KINDS, r); self.field = K.pick('field', FIELDS, r); self.palette = K.pick('palette', sorted(PALETTES), r)
        if self.kind in ('spin', 'moonwalk') and self.field == 'rows': self.field = 'scatter'      # a whole row alike gives him away at a glance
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
        self.caption = '%s %s' % tuple(x.lower() for x in CLAIM[self.kind])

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
        if self.kind == 'records':
            th = math.radians(self.angle(r, col, i)); rim = (12, 12, 16) if sum(self.bg) > 60 else (26, 26, 34)
            cv2.circle(c, (x, y), 15, self.dim, -1, cv2.LINE_8); cv2.circle(c, (x, y), 14, rim, -1, cv2.LINE_8); cv2.circle(c, (x, y), 11, tuple(v + 26 for v in rim), 1, cv2.LINE_8)
            yy, xx = np.mgrid[-6:7, -6:7]; disc = xx * xx + yy * yy <= 38; half = xx * math.cos(th) + yy * math.sin(th) > 0; p = c[y - 6:y + 7, x - 6:x + 7]; p[disc] = colour; p[disc & half] = WHITE; p[6, 6] = rim
            for q in (9, 10, 12): c[y + int(round(q * math.sin(th))), x + int(round(q * math.cos(th)))] = WHITE
            return
        th = math.radians(self.angle(r, col, i)); dx, dy = math.cos(th), math.sin(th)
        if self.kind == 'clocks':
            cv2.circle(c, (x, y), 13, colour, 1, cv2.LINE_8); c[y - 12:y - 9, x:x + 1] = colour
            cv2.line(c, (x, y), (int(round(x + 10 * dx)), int(round(y + 10 * dy))), colour, 2, cv2.LINE_8); return
        p0 = (int(round(x - 12 * dx)), int(round(y - 12 * dy))); p1 = (int(round(x + 12 * dx)), int(round(y + 12 * dy)))
        cv2.line(c, p0, p1, colour, 2, cv2.LINE_8)
        for s in (-1, 1):                                                       # the head: two strokes back from the tip
            a = th + math.pi + s * 0.55; cv2.line(c, p1, (int(round(p1[0] + 8 * math.cos(a))), int(round(p1[1] + 8 * math.sin(a)))), colour, 2, cv2.LINE_8)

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

    def small(self, i):
        c = np.empty((LH, LW, 3), np.uint8); c[:] = self.bg
        l1, l2 = CLAIM[self.kind]
        text(c, l1, LW // 2, 64, 3, self.ink); text(c, l2, LW // 2, 94, 3, self.ink); text(c, SUB, LW // 2, 126, 2, self.dim)
        for q in range(COLS): text(c, 'ABCDEFGHIJ'[q], GX + q * CELL + CELL // 2, GY - 16, 1, self.dim)
        for r in range(ROWS): text(c, str(r + 1), GX - 12, GY + r * CELL + CELL // 2 - 3, 1, self.dim, 'r')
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
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames', 'beat %.1f frames; odd one %s (never drawn)' % (self.spb, name_of(*self.odd))); return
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
        rec = K.record(); rec['plan'] = dict(caption=self.caption, answer=name_of(*self.odd))
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


_credit.attach(Video, 'oddone')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
