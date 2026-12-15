#!/usr/bin/env python3
"""One of these is wrong: a grid of little things all moving to the song, and one that is not like the rest
(@8bit.tests, style `oddone`).

    python studio/oddone_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/oddone_video.py SONG_DIR SEED SHEET.png --frames 0,100,330

After screenshots Dylan sent (2026-12-15): @looppuzzle ("one arrow is spinning the wrong way", "one clock is running
backwards": a lettered and numbered grid, 8 x 8 to 10 x 10, on paper) and @mglitchlab ("spot the cheater": 8 x 10
figures in neon on navy). Both ask for the square in the comments; we never ask for comments (CLAUDE.md), so ours shows
the answer in the video: the last quarter boxes the odd one and names its square.

Every cell moves on the song's beat, so the odd one is odd against the music:
  arrows   every arrow makes a quarter turn a beat; one turns the other way
  clocks   every hand goes round clockwise, a quarter a beat; one runs backwards
  bars     every bar jumps on the beat; one jumps half a beat late
Drawn small (360 x 640) and shown at three times the size, in our 5 x 7 pixel font, like the rest of the page.
  0 s      the claim ("ONE ARROW SPINS THE WRONG WAY") and "THE ANSWER IS AT THE END"
  ~72%     on a beat: the rest dim, a box around the odd one, "IT WAS D4"
tests/test_oddone.py checks that exactly one cell differs from the rule and that the answer named is that cell.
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
KINDS = ['arrows', 'clocks', 'bars']
FIELDS = ['wave', 'swirl', 'rows', 'scatter']
PALETTES = {'neon': ((10, 14, 34), [(90, 220, 255), (255, 90, 140), (120, 255, 150), (255, 210, 80), (180, 120, 255)]),
            'paper': ((232, 226, 210), [(34, 30, 28)]),
            'arcade': ((18, 8, 30), [(255, 80, 200), (80, 240, 255), (255, 240, 100)]),
            'forest': ((8, 24, 20), [(150, 240, 170), (240, 230, 150), (120, 200, 255)])}
CLAIM = {'arrows': ('ONE ARROW SPINS', 'THE WRONG WAY'), 'clocks': ('ONE CLOCK RUNS', 'BACKWARDS'), 'bars': ('ONE OF THESE IS', 'OFF THE BEAT')}
SUB = 'THE ANSWER IS AT THE END'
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


def name_of(r, c):
    return 'ABCDEFGHIJ'[c] + str(r + 1)


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1; self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.kind = K.pick('kind', KINDS, r); self.field = K.pick('field', FIELDS, r); self.palette = K.pick('palette', sorted(PALETTES), r)
        a = audio.load(self.slug, t0, t1); self.n = n = min(a['n'], int(15.5 * FPS))
        if n < 8 * FPS: print('not rendered: %.1f s is too short' % (n / FPS)); sys.exit(3)
        self.t1 = t0 + n / FPS
        self.spb = a['spb'] * FPS
        while self.spb < 12: self.spb *= 2                                       # a move every 0.4 s at the fastest
        self.first = float(a['beats'][0][1]) if a['beats'] else 0.0
        self.title = song.get('title', self.slug); self.credit = '%s - %s' % (self.title, song.get('artist', 'Close Quarters'))
        k = round((0.72 * n - self.first) / self.spb); self.f_rev = int(round(self.first + k * self.spb))     # the reveal lands on a beat
        rr = random.Random(seed + 11)
        self.odd = (rr.randrange(1, ROWS - 1), rr.randrange(1, COLS - 1))        # never on the rim, where the eye starts
        self.bg, cols = PALETTES[self.palette]
        self.col = [[cols[rr.randrange(len(cols))] for _c in range(COLS)] for _r in range(ROWS)]
        cy, cx = (ROWS - 1) / 2, (COLS - 1) / 2
        f = {'wave': lambda r_, c_: (r_ + c_) * 22.5, 'rows': lambda r_, c_: r_ * 45.0 + (c_ % 2) * 22.5,
             'swirl': lambda r_, c_: math.degrees(math.atan2(r_ - cy, c_ - cx)) + 90, 'scatter': lambda r_, c_: rr.randrange(8) * 45.0}[self.field]
        self.start = [[f(r_, c_) for c_ in range(COLS)] for r_ in range(ROWS)]
        self.ink = (40, 36, 34) if sum(self.bg) > 380 else (236, 236, 244); self.dim = tuple(int(b + (i - b) * 0.45) for b, i in zip(self.bg, self.ink))
        self.caption = '%s %s. the answer is at the end' % tuple(x.lower() for x in CLAIM[self.kind])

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
        th = math.radians(self.angle(r, col, i)); dx, dy = math.cos(th), math.sin(th)
        if self.kind == 'clocks':
            cv2.circle(c, (x, y), 13, colour, 1, cv2.LINE_8); c[y - 12:y - 9, x:x + 1] = colour
            cv2.line(c, (x, y), (int(round(x + 10 * dx)), int(round(y + 10 * dy))), colour, 2, cv2.LINE_8); return
        p0 = (int(round(x - 12 * dx)), int(round(y - 12 * dy))); p1 = (int(round(x + 12 * dx)), int(round(y + 12 * dy)))
        cv2.line(c, p0, p1, colour, 2, cv2.LINE_8)
        for s in (-1, 1):                                                       # the head: two strokes back from the tip
            a = th + math.pi + s * 0.55; cv2.line(c, p1, (int(round(p1[0] + 8 * math.cos(a))), int(round(p1[1] + 8 * math.sin(a)))), colour, 2, cv2.LINE_8)

    def small(self, i):
        c = np.empty((LH, LW, 3), np.uint8); c[:] = self.bg
        shown = i >= self.f_rev; orow, ocol = self.odd
        l1, l2 = CLAIM[self.kind]
        if shown: l1, l2 = 'IT WAS ' + name_of(orow, ocol), 'DID YOU GET IT?'
        text(c, l1, LW // 2, 64, 3, self.ink); text(c, l2, LW // 2, 94, 3, self.ink if not shown else self.dim)
        if not shown: text(c, SUB, LW // 2, 126, 2, self.dim)
        for q in range(COLS): text(c, 'ABCDEFGHIJ'[q], GX + q * CELL + CELL // 2, GY - 16, 1, self.dim)
        for r in range(ROWS): text(c, str(r + 1), GX - 12, GY + r * CELL + CELL // 2 - 3, 1, self.dim, 'r')
        for r in range(ROWS):
            for q in range(COLS):
                colour = self.col[r][q]
                if shown and (r, q) != self.odd: colour = tuple(int(b + (v - b) * 0.3) for b, v in zip(self.bg, colour))
                self.cell(c, r, q, i, colour)
        if shown and ((i - self.f_rev) // 5) % 2 == 0 or i >= self.f_rev + 30:  # the box blinks in for a second, then stays
            if shown:
                x, y = GX + ocol * CELL, GY + orow * CELL; cv2.rectangle(c, (x, y), (x + CELL - 1, y + CELL - 1), self.ink, 1, cv2.LINE_8)
        u = (i + 1) / self.n; c[566:568, 100:260] = self.dim; c[566:568, 100:100 + int(160 * u)] = self.ink
        text(c, self.credit, LW // 2, 590, 1, self.dim)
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
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames', 'beat %.1f frames; odd one %s, shown at' % (self.spb, name_of(*self.odd)), self.f_rev); return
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
