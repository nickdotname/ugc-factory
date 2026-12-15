#!/usr/bin/env python3
"""Words you can only read while the video plays: letters hidden in moving noise (@rotation.illusions, style `ghost`).

    python studio/ghost_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/ghost_video.py SONG_DIR SEED SHEET.png --frames 0,200,330

After a reel Dylan sent (2026-12-15, "a font that AI can't read"), measured before this was written (the lesson of the
motion illusion: a still holds nothing, so measure the motion). In that reel, at 720 wide and ~22 pictures a second:
the grain is about 2 px; the whole field slides DOWN at 2.4 px a picture and right at 0.5; inside the letters the
same kind of grain slides UP at about 1.3 px a picture; the letters themselves never move; any one frame is uniform
noise (its text patches differ from the rest by nothing but direction). So the eye groups what moves together, and a
paused frame has no letters in it.

Here, at 1080 wide and 30 frames a second: grain cells of 3 px (a 360-wide grid, so every step is a whole cell and the
grain is never blurred by a part-pixel move); the field goes down one cell a frame (3 px; the reel's 2.4 at 720 and
22 a second is 2.6), the letters' grain goes up one cell every second frame (1.5 px; the reel's is 1.4), both go right
one cell every fifth frame. Two textures of the same statistics, one mask. tests/test_ghost.py checks both halves of the
trick on the frames themselves: a still's letters cannot be told from its ground, and the flow inside them is opposite.

The words change on bar lines: a question, then the dare to pause, then that it is gone, then the song's title, which
is the one thing a viewer can only get by watching. Scripts (knob `script`) vary the words.
Knobs (studio/knobs.py): script (the freshness subject), tone (the two greys' tint: paper, bone, mint, rose).
Exits 3 (no video) under 9 s.
"""
import json, math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
CELL = 3; GW = W // CELL                         # the grain: 3 px cells on a 360-wide grid
Y0 = 500; GH = 296; Y1 = Y0 + GH * CELL          # the field: 888 px tall
DOWN, UP_EVERY, RIGHT_EVERY = 1, 2, 5            # cells a frame down for the ground; a cell up every 2nd frame for the letters; a cell right every 5th for both
TONES = {'paper': ((24, 24, 28), (236, 236, 238)), 'bone': ((30, 26, 22), (238, 232, 220)), 'mint': ((16, 30, 28), (214, 240, 230)), 'rose': ((34, 20, 28), (244, 222, 232))}
SCRIPTS = {                                      # what is written in the noise, a screen a time (one or two rows); {title} is the song's
    'read':   [('CAN YOU', 'READ THIS'), ('NOW', 'PAUSE'), ('IT IS', 'GONE'), '{title}'],
    'moves':  [('ONLY WHEN', 'IT MOVES'), ('PAUSE', 'ME'), ('NOTHING', 'HERE'), '{title}'],
    'secret': [('THERE IS', 'A WORD'), ('IN THE', 'NOISE'), ('PAUSE', 'IT'), '{title}'],
    'ghost':  [('THIS IS', 'NOT HERE'), ('PAUSE', 'AND SEE'), ('TOLD', 'YOU'), '{title}'],
}
ASK = ['there are words in this noise.', 'pause the video. they are gone.', 'it only exists while it moves.', 'the last one is the song.']


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p if os.path.exists(p) else '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', size)


def grain(rng, h, w):
    """A tile of grain: each cell dark or light by a coin, nothing more. No clumps on purpose: with clumped grain a
    cell agrees with its neighbour more often than not, except across a letter's outline, where the two textures meet
    as strangers, and that seam is in every still for anything that looks for it (measured: neighbours differed 51% of
    the time on the outline against 37% elsewhere). Coin-flip cells differ 50% everywhere. The reel's grain is the same:
    its 2 px at 720 wide is one of these cells. It wraps on both sides (it is rolled, never resampled)."""
    return rng.random((h, w)) < 0.5


def rows_for(title):
    """A song's title in one or two rows of capitals that fit the field."""
    t = title.upper().replace('(', '').replace(')', '').replace(':', ''); ws = t.split()
    if len(t) <= 9 or len(ws) == 1: return (t,)
    best = min(range(1, len(ws)), key=lambda k: abs(len(' '.join(ws[:k])) - len(' '.join(ws[k:]))))
    return (' '.join(ws[:best]), ' '.join(ws[best:]))


def mask_of(rows):
    """The letters as a mask on the grain's grid: heavy capitals, each row as wide as the field allows (up to 120 cells tall)."""
    im = Image.new('L', (GW, GH), 0); d = ImageDraw.Draw(im); n = len(rows); slot = GH / n
    for k, row in enumerate(rows):
        size = 150 if n == 1 else 124
        while size > 30:
            f = font('Anton-Regular.ttf', size); x0, y0, x1, y1 = d.textbbox((0, 0), row, font=f)
            if x1 - x0 <= GW - 28 and y1 - y0 <= slot - 22: break
            size -= 4
        d.text((GW / 2 - (x0 + x1) / 2, slot * (k + 0.5) - (y0 + y1) / 2), row, font=f, fill=255)
    return np.asarray(im) > 127


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1; self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.script = K.pick('script', sorted(SCRIPTS), r); self.tone = K.pick('tone', sorted(TONES), r)
        a = audio.load(self.slug, t0, t1); self.n = n = min(a['n'], int(15.5 * FPS))
        if n < 9 * FPS: print('not rendered: %.1f s is too short for four screens of words' % (n / FPS)); sys.exit(3)
        self.t1 = t0 + n / FPS
        self.title = song.get('title', self.slug); self.credit = '♪ %s — %s' % (self.title.lower(), song.get('artist', 'Close Quarters').lower())
        screens = [rows_for(self.title) if s == '{title}' else s for s in SCRIPTS[self.script]]; self.screens = screens
        # the screens change on beats: the first holds longest (it has to be found), the title gets the end
        beats = sorted({int(round(f)) for _b, f in a['beats'] if 0 <= f < n}) or list(range(0, n, 15))
        on = lambda f: min((b for b in beats if b >= f), default=int(f))
        c1 = on(0.30 * n); c2 = on(0.52 * n); c3 = on(0.74 * n); self.cuts = [0, c1, c2, c3, n]
        self.masks = [mask_of(s) for s in screens]
        rng = np.random.default_rng(seed); self.ground = grain(rng, GH + 64, GW); self.letters = grain(rng, GH + 64, GW)
        self.dark, self.light = (np.array(c, np.uint8) for c in TONES[self.tone])
        self.kick = audio.hits(a['kicks'], n, 6.0)
        self.f_ask = font('Fraunces.ttf', 58); self.f_credit = font('DejaVuSansMono-Bold.ttf', 26)
        self.caption = 'words you can only read while it plays. pause and they are gone'

    def screen_at(self, i):
        return max(k for k in range(4) if self.cuts[k] <= i)

    def field(self, i):
        """The grain of frame i as a boolean grid (GH x GW): the ground rolled down, the letters' grain rolled up, the mask choosing."""
        x = i // RIGHT_EVERY
        g = np.roll(np.roll(self.ground, i * DOWN, 0), x, 1)[:GH]
        l = np.roll(np.roll(self.letters, -(i // UP_EVERY), 0), x, 1)[:GH]
        return np.where(self.masks[self.screen_at(i)], l, g)

    def frame(self, i):
        img = np.zeros((H, W, 3), np.uint8); img[:] = (8, 8, 10)
        f = self.field(i); cells = np.where(f[..., None], self.light, self.dark)
        img[Y0:Y1] = np.repeat(np.repeat(cells, CELL, 0), CELL, 1)
        im = Image.fromarray(img); d = ImageDraw.Draw(im)
        d.text((W / 2, 330), ASK[self.screen_at(i)], font=self.f_ask, fill=(240, 238, 232), anchor='mm')
        u = (i + 1) / self.n; d.rounded_rectangle((340, 1486, 740, 1494), 4, fill=(40, 40, 46)); d.rounded_rectangle((340, 1486, 340 + 400 * u, 1494), 4, fill=(200, 200, 206))
        d.text((W / 2, 1650), self.credit, font=self.f_credit, fill=(170, 170, 176), anchor='mm')
        return np.asarray(im)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640)) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames', 'cuts', self.cuts, self.screens); return
        tmp = out[:-4] + '.part.mp4'
        # grain is the hardest picture there is for an encoder, and a starved one smears it into the letters' shapes or
        # into nothing: more bits than the other styles get
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '20'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '14M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '28M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 90 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['plan'] = dict(caption=self.caption, words=[' / '.join(s) for s in self.screens])
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'], rec['plan']['words'])


_credit.attach(Video, 'ghost')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
