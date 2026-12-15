#!/usr/bin/env python3
"""Nothing in this video is moving: animals that seem to run while every pixel of their outline stays put
(@rotation.illusions, style `still`).

    python studio/still_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/still_video.py SONG_DIR SEED SHEET.png --frames 0,200,330

After a reel Dylan sent (2026-12-15, "The horses are not moving at all"), measured before this was written. In it, on
mid grey (128 of 255), each horse's outline stays inside one pixel for the whole video. What changes is light: the
shape's fill swings between a light and a dark colour about 2.5 times a second (a period of ~12 frames), and a thin rim
on its front and a thin rim on its back swing too, each a quarter of a period away from the fill (fill 132 / 118 / 99 /
90 while one rim reads 102 / 92 / 87 / 97 and the other 78 / 91 / 117 / 109). Back rim, body, front rim, each a step
later than the last: that order in time is all the eye's motion detectors need, and they report travel towards the
later one. Nothing travels. (Four-stroke apparent motion; the "reverse phi" family.)

Here: our own gallop animals (studio/gallop.py), each frozen in one stride, on a carousel like the reel's: a striped
canopy that seems to turn, a pole through each animal, two rows that "run" opposite ways, on grey. Neighbours are half
a cycle apart (one light while the other is dark), as in the reel. The light swings smoothly, one cycle a beat of the song (halved or doubled to stay near the reel's 0.4 s). The
floor tiles under each row cycle the same way, like the reel's.
  0 s      "nothing in this video is moving."
  ~40%     the proof: a fine line at each animal's nose and tail. It never crosses them.
  ~70%     "only the colours change."
tests/test_still.py checks both halves on the frames: the outlines are identical in every frame, and the three
bands' light is a wave travelling the way the animal faces.
Knobs (studio/knobs.py): cast (which animals; the freshness subject), tone (the colour pairs).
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
import gallop

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
Y0, Y1 = 470, 1480                               # the grey panel
GREY = 128
ROWS = (810, 1215)                               # the two rows' centre lines; FLOOR: the tiles under each
FLOOR = (975, 1385)
RIM = 5                                          # px: the rims' width (the reel's are ~3 at 720 wide)
CASTS = {'horses': ['horse', 'horse', 'horse', 'horse'], 'hounds': ['dog', 'dog', 'wolf', 'wolf'], 'woods': ['deer', 'fox', 'deer', 'fox'],
         'mixed': ['horse', 'dog', 'deer', 'cat'], 'cats': ['cat', 'cat', 'fox', 'fox']}
TONES = {'fair': [((250, 226, 160), (92, 52, 20)), ((150, 232, 228), (14, 70, 80))],          # (light, dark) for each row
         'candy': [((255, 176, 196), (112, 16, 44)), ((176, 214, 255), (24, 44, 112))],
         'moss': [((226, 240, 150), (52, 78, 18)), ((255, 208, 150), (112, 52, 14))],
         'mono': [((236, 236, 236), (22, 22, 22)), ((236, 236, 236), (22, 22, 22))]}
CANOPY = {'fair': ((255, 190, 200), (26, 8, 14)), 'candy': ((250, 246, 236), (40, 12, 60)), 'moss': ((250, 240, 214), (30, 34, 12)), 'mono': ((240, 240, 240), (16, 16, 16))}
ASK = ['nothing in this video is moving.', 'look: they never leave the lines.', 'only the colours change.']


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p if os.path.exists(p) else '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', size)


def bands(mask, way):
    """A shape split into its back rim, body and front rim for travel towards `way` (+1 right, -1 left): the front rim is
    what the shape would uncover by sliding RIM px backwards, the back rim what it would uncover sliding forwards."""
    m = np.asarray(mask).astype(bool); sh = lambda k: np.roll(m, k, 1)
    front = m & ~sh(-RIM * way); back = m & ~sh(RIM * way) & ~front
    return back, m & ~front & ~back, front


def wave(theta):
    """The light of (back rim, body, front rim) at an angle of the cycle, each -1..1: one wave, read a quarter of a
    period later at each band on the way to the front. In the reel the back rim's peak comes 2-3 frames before the
    body's and the front rim's 3 after, on a period of 12."""
    return math.sin(theta + math.pi / 2), math.sin(theta), math.sin(theta - math.pi / 2)


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1; self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.cast = K.pick('cast', sorted(CASTS), r); self.tone = K.pick('tone', sorted(TONES), r)
        a = audio.load(self.slug, t0, t1); self.n = n = min(a['n'], int(15.5 * FPS))
        if n < 8 * FPS: print('not rendered: %.1f s is too short' % (n / FPS)); sys.exit(3)
        self.t1 = t0 + n / FPS
        per = a['spb'] * FPS                                                     # one cycle a beat, kept near the reel's 12 frames
        while per > 16.5: per /= 2
        while per < 9: per *= 2
        self.period = per; self.first = float(a['beats'][0][1]) if a['beats'] else 0.0
        self.title = song.get('title', self.slug); self.credit = '♪ %s — %s' % (self.title.lower(), song.get('artist', 'Close Quarters').lower())
        beats = sorted({int(round(f)) for _b, f in a['beats'] if 0 <= f < n}) or list(range(0, n, 15))
        on = lambda f: min((b for b in beats if b >= f), default=int(f))
        self.f_proof = on(0.40 * n); self.f_end = on(0.70 * n)
        # the animals: two rows of two, each frozen in its own stride; the top row faces right, the bottom row left
        names = CASTS[self.cast]; self.shapes = []; rr = random.Random(seed + 3)
        for k, name in enumerate(names):
            row, col = divmod(k, 2); way = 1 if row == 0 else -1
            cx = 290 + 500 * col; cy = ROWS[row] + (28 if (row + col) % 2 else -28)       # staggered, like horses on their poles
            m = gallop.mask(name, rr.choice([0.0, 0.18, 0.42, 0.68]), W, H, cx, cy, scale=0.5, soft=False)
            m = np.asarray(m).astype(bool)
            if way < 0: m = np.roll(m[:, ::-1], 2 * cx - W, 1)                  # the same animal facing left, in its own place
            ys, xs = np.where(m)
            self.shapes.append(dict(name=name, way=way, row=row, cx=cx, ph=math.pi * col, bands=bands(m, way),      # neighbours half a cycle apart: one light while the other is dark
                                    box=(int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max()))))
        # the carousel: a striped canopy over the top, a pole through each animal (never changes), a floor under each row
        self.canopy = []
        for q in range(9):
            x = 62 + q * 107; poly = np.array([[x + 46, Y0 + 28], [x + 138, Y0 + 28], [x + 92, Y0 + 128], [x, Y0 + 128]], np.int32)
            m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [poly], 1); cv2.ellipse(m, (x + 46, Y0 + 128), (46, 16), 0, 0, 180, 1, -1)
            self.canopy.append(dict(k=q, mask=m.astype(bool), bands=bands(m, 1)))
        taken = np.zeros((H, W), bool)
        for c in self.canopy: taken |= c['mask']
        for sh in self.shapes:
            for bnd in sh['bands']: taken |= bnd
        self.poles = np.zeros((H, W), bool)
        for sh in self.shapes: self.poles[Y0 + 128:FLOOR[1], sh['cx'] - 3:sh['cx'] + 3] = True
        self.tiles = []
        for row in range(2):
            y = FLOOR[row]; way = 1 if row == 0 else -1
            for q in range(14):
                x0 = 60 + q * 70; self.tiles.append(dict(way=way, row=row, rect=(x0, y, x0 + 62, y + 34), k=q)); taken[y:y + 34, x0:x0 + 62] = True
        self.poles &= ~taken
        self.f_ask = font('Fraunces.ttf', 58); self.f_credit = font('DejaVuSansMono-Bold.ttf', 26)
        self.caption = 'nothing in this video moves. only the colours change'

    def drawn(self):
        """Every pixel of the panel that is ever anything but grey: the shapes, the canopy, the poles, the tiles."""
        m = self.poles.copy()
        for c in self.canopy: m |= c['mask']
        for sh in self.shapes:
            for bnd in sh['bands']: m |= bnd
        for t in self.tiles: x0, y0, x1, y1 = t['rect']; m[y0:y1, x0:x1] = True
        return m

    def theta(self, i):
        return 2 * math.pi * (i - self.first) / self.period

    def panel(self, i):
        img = np.full((H, W, 3), 8, np.uint8); img[Y0:Y1] = GREY
        th = self.theta(i)
        img[self.poles] = 62
        cl, cd = np.array(CANOPY[self.tone][0], np.float32), np.array(CANOPY[self.tone][1], np.float32)
        for c in self.canopy:                                                   # stripes rimmed like the animals, alternately light and dark: the top seems to turn
            for band, v in zip(c['bands'], wave(th + c['k'] * math.pi)): img[band] = (cd + (cl - cd) * (0.5 + 0.5 * v)).astype(np.uint8)
        for s in self.shapes:
            light, dark = (np.array(c, np.float32) for c in TONES[self.tone][s['row']])
            for band, v in zip(s['bands'], wave(th + s['ph'])):
                img[band] = (dark + (light - dark) * (0.5 + 0.5 * v)).astype(np.uint8)
        for t in self.tiles:                                                    # alternately light and dark, rimmed towards the row's front
            light, dark = (np.array(c, np.float32) for c in TONES[self.tone][t['row']])
            x0, y0, x1, y1 = t['rect']; bk, bd, fr = wave(th + t['k'] * math.pi); col = lambda v: (dark + (light - dark) * (0.5 + 0.5 * v)).astype(np.uint8)
            img[y0:y1, x0:x1] = col(bd)                                         # a tile is a little shape too: body, and a rim at each end
            lo, hi = (x0, x1 - RIM) if t['way'] > 0 else (x1 - RIM, x0)
            img[y0:y1, lo:lo + RIM] = col(bk); img[y0:y1, hi:hi + RIM] = col(fr)
        return img

    def frame(self, i):
        img = self.panel(i)
        if i >= self.f_proof:                                                   # the proof: lines at each nose and tail, drawn in over half a second
            u = min(1.0, (i - self.f_proof) / (0.5 * FPS))
            for s in self.shapes:
                x0, x1, y0, y1 = s['box']; h = int((y1 - y0 + 60) * u)
                for x in (x0 - 2, x1 + 2): img[y0 - 30:y0 - 30 + h, x:x + 2] = (255, 255, 255)
        im = Image.fromarray(img); d = ImageDraw.Draw(im)
        line = ASK[0] if i < self.f_proof else ASK[1] if i < self.f_end else ASK[2]
        d.text((W / 2, 320), line, font=self.f_ask, fill=(240, 238, 232), anchor='mm')
        u = (i + 1) / self.n; d.rounded_rectangle((340, 1556, 740, 1564), 4, fill=(40, 40, 46)); d.rounded_rectangle((340, 1556, 340 + 400 * u, 1564), 4, fill=(200, 200, 206))
        d.text((W / 2, 1650), self.credit, font=self.f_credit, fill=(170, 170, 176), anchor='mm')
        return np.asarray(im)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640)) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames', 'period %.1f frames; proof' % self.period, self.f_proof, 'end', self.f_end); return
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
        rec = K.record(); rec['plan'] = dict(caption=self.caption)
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


_credit.attach(Video, 'still')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
