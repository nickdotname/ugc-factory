#!/usr/bin/env python3
"""2048 marbles: marbles land on a board in doubling waves (4 -> 8 -> ... -> 8,192) to a song, and the picture of a
hidden animal resolves coarse-to-fine as the board fills. "Guess the animal before 8,192." For physics.bounce.lab.

    python studio/marble_video.py SONG_DIR SEED OUT.mp4          (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/marble_video.py SONG_DIR SEED SHEET.png --frames 0,120,240

The mechanic is the 2048 doubling, done honestly. The board has exactly 8,192 cells (128 x 64). Marbles land in waves
whose total marble count DOUBLES on the beat: 4, then 8, then 16 ... up to 8,192 -- each wave drops as many new marbles
as are already on the board. The big number up top is the real count of marbles that have landed, so it genuinely
doubles. The cells don't fill bottom-up; they fill in ordered-dither (Bayer) order, so at every count the marbles are an
even spread across the whole board and the animal resolves from a coarse low-density sketch to the full high-density
picture, like an image loading. Each cell takes its colour from a coloured animal silhouette on a deep board, so the
animal appears out of the noise as the density climbs. At 8,192 the board is full and the animal is named. Everything is
drawn in numpy/OpenCV -- no game assets, no footage. The waves land on the song's own beats.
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
C, R, CELL = 128, 64, 8                        # board: 128 x 64 = 8,192 cells, 8 px each
BX, BY = (W - C * CELL) // 2, 700              # top-left of the board (1024 x 512, centred, below the header)
FALL = 9                                       # frames a marble is in the air
DROP = 64                                      # px a falling marble drops into its cell
TARGETS = [2 ** e for e in range(2, 14)]       # 4, 8, 16, ... 8,192 -- the doubling totals (last == C*R)

ANIMALS = {                                    # name: (colour, is it light on the board?)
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
    """A recognisable animal silhouette as an R x C boolean, drawn big and shrunk so the edge is clean. The animal is
    scaled to fill the landscape board (anisotropic), so it is large and readable at 128 x 64."""
    s = 12; Wc, Hc = C * s, R * s; m = np.zeros((Hc, Wc), np.uint8)
    cx, cy = Wc / 2, Hc * 0.52; ux, uy = Wc * 0.42, Hc * 0.46       # fill most of the board in each axis
    def ell(dx, dy, ax, ay):
        cv2.ellipse(m, (int(cx + dx * ux), int(cy + dy * uy)), (int(ax * ux), int(ay * uy)), 0, 0, 360, 255, -1)
    def box(x0, y0, x1, y1):
        cv2.rectangle(m, (int(cx + x0 * ux), int(cy + y0 * uy)), (int(cx + x1 * ux), int(cy + y1 * uy)), 255, -1)
    def poly(pts):
        cv2.fillPoly(m, [np.array([[int(cx + x * ux), int(cy + y * uy)] for x, y in pts], np.int32)], 255)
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


def _bayer(side):
    """A Bayer ordered-dither matrix of the given power-of-two side, values 0 .. side*side-1."""
    m = np.array([[0.0]])
    while m.shape[0] < side:
        m = np.block([[4 * m, 4 * m + 2], [4 * m + 3, 4 * m + 1]])
    return m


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

        # fill order: ordered-dither (Bayer) so at every count the marbles are an even spread over the whole board and
        # the picture resolves coarse -> fine (low density -> high density), like a photo loading. NOT bottom-up.
        bay = _bayer(16)
        rank = np.tile(bay, (R // 16 + 1, C // 16 + 1))[:R, :C]
        key = rank + self.rng.random((R, C))                               # jitter: random order within each dither level
        flat = np.argsort(key, axis=None, kind='stable')                   # cell indices, coarse first
        self.order = [(int(idx // C), int(idx % C)) for idx in flat]       # (row, col) in fill order
        self.total = R * C                                                 # 8,192

        # doubling waves land on the song's beats: wave k brings the board up to TARGETS[k] marbles.
        bf = [int(round(f)) for _, f in a['beats'] if 0.04 * n <= f <= 0.92 * n]
        if len(bf) < len(TARGETS):
            bf = list(np.linspace(0.05 * n, 0.9 * n, len(TARGETS)).astype(int))
        pick = np.linspace(0, len(bf) - 1, len(TARGETS)).round().astype(int)   # spread the waves across the window
        wave_f = [bf[j] for j in pick]
        self.land = {}                                                     # (row, col) -> frame it settles
        self.by_land = {}                                                  # frame -> [cells] (to animate the fall)
        prev = 0
        for k, t in enumerate(TARGETS):
            f = wave_f[k]
            for idx in range(prev, t):
                rc = self.order[idx]; self.land[rc] = f
                self.by_land.setdefault(f, []).append(rc)
            prev = t
        self.ptr = 0; self._canvas = None

        song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.credit = '♪ %s — %s' % (song.get('title', self.slug).lower(), song.get('artist', 'Close Quarters').lower())
        self.f_num = font('Montserrat-ExtraBold.ttf', 150); self.f_hook = font('Montserrat-ExtraBold.ttf', 46)
        sans = next((p for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',) if os.path.exists(p)), None)
        self.f_small = ImageFont.truetype(sans, 32) if sans else self.f_hook

    def _cxy(self, row, cx):
        return BX + cx * CELL + CELL // 2, BY + row * CELL + CELL // 2

    def _marble(self, img, x, y, colr):
        """A glossy marble, drawn once onto the canvas when it lands."""
        rad = max(2, int(CELL * 0.46)); c = np.array(colr, np.float32)
        cv2.circle(img, (x, y + 1), rad, tuple(float(v) for v in c * 0.3), -1, cv2.LINE_AA)   # socket shadow
        cv2.circle(img, (x, y), rad, tuple(float(v) for v in c), -1, cv2.LINE_AA)
        cv2.circle(img, (x + rad // 3, y + rad // 3), max(1, int(rad * 0.7)), tuple(float(v) for v in c * 0.6), -1, cv2.LINE_AA)
        hi = np.clip(c * 0.35 + 235 * 0.65, 0, 255)
        cv2.circle(img, (x - rad // 3, y - rad // 3), max(1, rad // 3), tuple(float(v) for v in hi), -1, cv2.LINE_AA)  # glint

    def _drop(self, img, x, y, colr):
        """A falling marble: a single flat disc (cheap -- thousands may be in the air at once in the big waves)."""
        rad = max(2, int(CELL * 0.46))
        cv2.circle(img, (x, y), rad, tuple(float(v) for v in np.array(colr, np.float32)), -1, cv2.LINE_AA)

    def _base(self):
        img = np.empty((H, W, 3), np.float32)
        img[:] = np.array((16, 18, 30), np.float32)                        # the room
        cv2.rectangle(img, (BX - 22, BY - 22), (BX + C * CELL + 22, BY + R * CELL + 34), tuple(float(v) for v in self.frame_col), -1)
        cv2.rectangle(img, (BX - 10, BY - 10), (BX + C * CELL + 10, BY + R * CELL + 10), tuple(float(v) for v in self.felt), -1)
        return img

    def frame(self, i):
        if self._canvas is None: self._canvas = self._base()
        while self.ptr < self.total and self.land[self.order[self.ptr]] <= i:    # stamp newly-landed marbles for good
            row, cx = self.order[self.ptr]; x, y = self._cxy(row, cx)
            self._marble(self._canvas, x, y, self.target[row, cx]); self.ptr += 1
        img = self._canvas.copy()
        for ff in range(i + 1, i + FALL + 1):                              # marbles still in the air this frame
            for row, cx in self.by_land.get(ff, ()):                       # they land at ff > i
                x, y = self._cxy(row, cx)
                u = (FALL - (ff - i)) / FALL; drop = (1 - u * u)           # ease toward the cell
                self._drop(img, x, int(y - drop * DROP), self.target[row, cx])
        k = float(self.kick[min(i, self.n - 1)])
        if k > 0.2: img = np.clip(img + 22 * k, 0, 255)                     # a flash on the kick

        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        landed = self.ptr; done = landed >= self.total
        if done:
            big, sub = self.animal.upper(), 'drawn in marbles, on the beat'
        elif landed == 0:
            big, sub = '2048', 'guess the animal'                          # title card before the first wave lands
        else:
            big, sub = '{:,}'.format(landed), 'guess the animal before 8,192'
        d.text((W / 2, 360), big, font=self.f_num, fill=(245, 248, 255), anchor='mm', stroke_width=5, stroke_fill=(12, 14, 24))
        d.text((W / 2, 500), sub, font=self.f_hook, fill=(200, 206, 224), anchor='mm', stroke_width=3, stroke_fill=(12, 14, 24))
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
