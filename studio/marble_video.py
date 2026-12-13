#!/usr/bin/env python3
"""Marbles rain onto a board to a song and settle into a hidden animal, while a 2048-style number doubles to 8,192.
"Guess the animal before 8,192." For physics.bounce.lab.

    python studio/marble_video.py SONG_DIR SEED OUT.mp4          (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/marble_video.py SONG_DIR SEED SHEET.png --frames 0,120,240

Each cell of the board has a target colour — a coloured animal silhouette on deep blue. Marbles drop in waves on the
beat and stack bottom-up, each taking its cell's colour, so the animal slowly resolves out of the noise. A big number
up top doubles 2 -> 4 -> ... -> 8,192 as the board fills; the hook asks you to guess before it finishes, and the animal
is named at the end. Everything is drawn in numpy/OpenCV — no game assets, no footage. The level (which cells, when they
land) is built from the song's own beats, so the waves land on the music.
Knobs (studio/knobs.py): animal (the hidden shape), board (the colour scheme).
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import polish as _polish

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
C, R, CELL = 36, 26, 25                       # board: columns, rows, cell px
BX, BY = (W - C * CELL) // 2, 600             # top-left of the board
FALL = 11                                     # frames a marble is in the air

ANIMALS = {                                   # name: (colour, is it light on the board?)
    'fox': (232, 118, 48), 'cat': (150, 152, 164), 'rabbit': (228, 216, 206), 'owl': (158, 116, 72),
    'duck': (244, 200, 70), 'fish': (72, 192, 202), 'elephant': (150, 156, 168), 'bear': (124, 86, 54),
    'penguin': (14, 16, 24), 'frog': (112, 200, 92),   # penguin reads as a dark silhouette against any board
}
BOARDS = {                                     # board bg marble, frame, felt
    'navy': ((28, 42, 92), (10, 14, 28), (16, 22, 44)),
    'slate': ((54, 60, 78), (12, 14, 20), (22, 26, 36)),
    'forest': ((26, 60, 56), (8, 16, 14), (14, 28, 26)),
}


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def silhouette(name):
    """A recognisable animal silhouette as an R x C boolean, drawn on a fine canvas and shrunk so the edge is clean."""
    s = 16; Wc, Hc = C * s, R * s; m = np.zeros((Hc, Wc), np.uint8)
    cx, cy = Wc / 2, Hc * 0.52; u = min(Wc, Hc) * 0.46
    def ell(dx, dy, ax, ay):
        cv2.ellipse(m, (int(cx + dx * u), int(cy + dy * u)), (int(ax * u), int(ay * u)), 0, 0, 360, 255, -1)
    def box(x0, y0, x1, y1):
        cv2.rectangle(m, (int(cx + x0 * u), int(cy + y0 * u)), (int(cx + x1 * u), int(cy + y1 * u)), 255, -1)
    def poly(pts):
        cv2.fillPoly(m, [np.array([[int(cx + x * u), int(cy + y * u)] for x, y in pts], np.int32)], 255)
    if name == 'fox':
        ell(0, .2, .5, .42); ell(-.55, -.05, .26, .24)                                  # body, head
        poly([(-.78, -.02), (-.58, .08), (-.58, -.12)])                                 # snout
        poly([(-.66, -.26), (-.5, -.26), (-.56, .04)]); poly([(-.4, -.3), (-.26, -.3), (-.4, 0)])  # ears
        poly([(.5, .1), (.92, -.3), (.6, .4)])                                          # bushy tail
        for lx in (-.42, -.16, .22, .42): box(lx - .05, .45, lx + .06, .78)
    elif name == 'cat':
        ell(0, .28, .4, .46); ell(0, -.34, .3, .28)                                     # body, head
        poly([(-.28, -.5), (-.04, -.5), (-.18, -.86)]); poly([(.28, -.5), (.04, -.5), (.18, -.86)])  # ears
        poly([(.34, .34), (.8, 0), (.5, .56)])                                          # tail
    elif name == 'rabbit':
        ell(0, .36, .34, .42); ell(0, -.18, .28, .3)                                    # body, head
        ell(-.14, -.66, .09, .3); ell(.14, -.66, .09, .3)                               # ears
        poly([(.3, .5), (.6, .36), (.42, .66)])                                         # tail-ish foot
    elif name == 'owl':
        ell(0, .05, .44, .5); poly([(-.42, -.46), (-.16, -.3), (-.3, -.1)])             # body, ear tuft
        poly([(.42, -.46), (.16, -.3), (.3, -.1)])                                      # ear tuft
        poly([(-.06, 0), (.06, 0), (0, .18)])                                           # beak notch (stays filled)
    elif name == 'duck':
        ell(.05, .22, .5, .34); ell(-.42, -.18, .26, .26)                               # body, head
        poly([(-.66, -.18), (-.46, -.12), (-.46, -.26)])                                # bill
        poly([(.42, .12), (.82, -.1), (.56, .36)])                                      # tail up
    elif name == 'fish':
        ell(-.05, .05, .58, .36); poly([(.46, .05), (.92, -.3), (.92, .4)])             # body, tail
        poly([(-.1, -.3), (.2, -.3), (.05, -.05)])                                      # dorsal fin
    elif name == 'elephant':
        ell(.05, 0, .54, .44); ell(-.5, -.1, .3, .3)                                    # body, head
        poly([(-.72, -.14), (-.58, -.1), (-.5, .5), (-.64, .5)])                        # trunk
        ell(-.66, -.2, .16, .22)                                                        # ear
        for lx in (-.3, 0, .28, .5): box(lx - .07, .4, lx + .07, .82)
    elif name == 'bear':
        ell(0, .18, .46, .46); ell(0, -.42, .32, .3)                                    # body, head
        ell(-.26, -.68, .14, .14); ell(.26, -.68, .14, .14)                             # round ears
    elif name == 'penguin':
        ell(0, .1, .36, .52); ell(0, -.44, .24, .24)                                    # body, head
        poly([(-.34, -.1), (-.5, .3), (-.3, .36)]); poly([(.34, -.1), (.5, .3), (.3, .36)])  # flippers
    else:  # frog
        ell(0, .12, .54, .38); ell(-.28, -.3, .16, .18); ell(.28, -.3, .16, .18)        # body, eye bumps
        poly([(-.56, .3), (-.78, .5), (-.5, .5)]); poly([(.56, .3), (.78, .5), (.5, .5)])  # back legs
    small = cv2.resize(m, (C, R), interpolation=cv2.INTER_AREA)
    return small > 110


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1
        r = random.Random(seed); self.rng = np.random.default_rng(seed)
        self.animal = K.pick('animal', sorted(ANIMALS), r)
        self.board = K.pick('board', sorted(BOARDS), r, weights=[3, 2, 2])
        self.bg, self.frame_col, self.felt = BOARDS[self.board]
        a = audio.load(self.slug, t0, t1); self.n = n = a['n']
        self.kick = audio.hits(a['kicks'], n, 7.0)
        fig = silhouette(self.animal)                                      # R x C: the hidden animal
        acol = np.array(ANIMALS[self.animal], np.float32)
        self.target = np.where(fig[..., None], acol, np.array(self.bg, np.float32))     # each cell's final colour

        # the fill order: bottom-up (marbles pile), a little jitter, split into beat-waves so they land on the music
        cells = [(row, cx) for cx in range(C) for row in range(R)]
        jit = {(row, cx): self.rng.uniform(0, .9) for row, cx in cells}
        cells.sort(key=lambda rc: ((R - 1 - rc[0]) + jit[rc], rc[1]))      # lower rows first
        bf = [int(round(f)) for _, f in a['beats'] if 0.08 * n <= f <= 0.84 * n]
        if len(bf) < 6: bf = list(np.linspace(0.1 * n, 0.84 * n, 24).astype(int))
        self.land = {}                                                     # (row, col) -> frame it settles
        per = max(1, math.ceil(len(cells) / len(bf)))
        for j, rc in enumerate(cells):
            self.land[rc] = bf[min(j // per, len(bf) - 1)]
        self.total = len(cells)
        self.order = sorted(self.land, key=lambda rc: self.land[rc])       # for incremental stamping
        self.ptr = 0
        self._canvas = None
        song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.credit = '♪ %s — %s' % (song.get('title', self.slug).lower(), song.get('artist', 'Close Quarters').lower())
        self.f_num = font('Montserrat-ExtraBold.ttf', 150); self.f_hook = font('Montserrat-ExtraBold.ttf', 46)
        sans = next((p for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',) if os.path.exists(p)), None)
        self.f_small = ImageFont.truetype(sans, 32) if sans else self.f_hook

    def _cxy(self, row, cx):
        return BX + cx * CELL + CELL // 2, BY + row * CELL + CELL // 2

    def _marble(self, img, x, y, colr, rad=None):
        rad = rad or int(CELL * 0.46); c = np.array(colr, np.float32)
        cv2.circle(img, (x, y + 2), rad, tuple(float(v) for v in c * 0.3), -1, cv2.LINE_AA)   # socket shadow
        cv2.circle(img, (x, y), rad, tuple(float(v) for v in c), -1, cv2.LINE_AA)
        cv2.circle(img, (x + rad // 3, y + rad // 3), int(rad * 0.7), tuple(float(v) for v in c * 0.6), -1, cv2.LINE_AA)  # shaded side
        hi = c * 0.35 + 235 * 0.65
        cv2.circle(img, (x - rad // 3, y - rad // 3), max(2, rad // 4), tuple(float(v) for v in np.clip(hi, 0, 255)), -1, cv2.LINE_AA)  # glint

    def _base(self):
        img = np.empty((H, W, 3), np.float32)
        img[:] = np.array((16, 18, 30), np.float32)                        # the room
        cv2.rectangle(img, (BX - 26, BY - 26), (BX + C * CELL + 26, BY + R * CELL + 40), tuple(float(v) for v in self.frame_col), -1)
        cv2.rectangle(img, (BX - 12, BY - 12), (BX + C * CELL + 12, BY + R * CELL + 12), tuple(float(v) for v in self.felt), -1)
        for row in range(R):                                               # empty sockets
            for cx in range(C):
                x, y = self._cxy(row, cx)
                cv2.circle(img, (x, y), int(CELL * 0.42), tuple(float(v) for v in np.array(self.felt) * 0.6), -1, cv2.LINE_AA)
        return img

    def frame(self, i):
        if self._canvas is None: self._canvas = self._base()
        while self.ptr < self.total and self.land[self.order[self.ptr]] <= i:   # stamp newly-landed marbles for good
            row, cx = self.order[self.ptr]; x, y = self._cxy(row, cx)
            self._marble(self._canvas, x, y, self.target[row, cx]); self.ptr += 1
        img = self._canvas.copy()
        for rc, lf in self.land.items():                                   # the marbles still in the air this frame
            if lf - FALL <= i < lf:
                row, cx = rc; x, y = self._cxy(row, cx)
                u = (i - (lf - FALL)) / FALL; drop = (1 - u * u)            # ease toward the cell
                yy = int(y - drop * (y - (BY - 90)))
                self._marble(img, x, yy, self.target[row, cx])
        k = float(self.kick[min(i, self.n - 1)])
        if k > 0.2: img = np.clip(img + 24 * k, 0, 255)                     # a flash on the kick
        landed = self.ptr; frac = landed / self.total
        step = min(12, int(frac * 13)); value = 2 ** (step + 1)
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        done = frac >= 0.999
        big = self.animal.upper() if done else '{:,}'.format(value)
        d.text((W / 2, 330), big, font=self.f_num, fill=(245, 248, 255), anchor='mm', stroke_width=5, stroke_fill=(12, 14, 24))
        sub = 'drawn in marbles, on the beat' if done else 'guess the animal before 8,192'
        d.text((W / 2, 470), sub, font=self.f_hook, fill=(200, 206, 224), anchor='mm', stroke_width=3, stroke_fill=(12, 14, 24))
        d.text((W / 2, 1480), self.credit, font=self.f_small, fill=(170, 176, 196), anchor='mm', stroke_width=3, stroke_fill=(10, 10, 20))
        return np.asarray(im)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640)) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames; animal', self.animal, 'cells', self.total); return
        self._canvas = None; self.ptr = 0
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        json.dump(K.record(), open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'])


Video.frame = _polish.wrap(Video.frame, 'marble')

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
