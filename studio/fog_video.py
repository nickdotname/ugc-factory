#!/usr/bin/env python3
"""The notes pages, styles fog_date / fog_college / fog_him: a line written on fogged glass, the sting written while you watch.

    python studio/fog_date_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c]        (CQ_WINDOW="t0,t1")

2026-12-21. A line on a gradient does 120-216 views on these pages whatever it says. The text posts that travel put
their words on a thing, in one locked shot, and finish them in front of you (/scout notes; the staging is the lesson,
nobody's sentence or prop is). This is ours: a window at night, fogged, the street's lights soft behind it. The setup is
on the glass at frame 0. A finger we never see writes the sting under it, done on a beat by about 2.6 s; it runs, the
way wet glass does; then a breath fogs the sting over again and the video is back at its first frame.

Everything is drawn in code: lights, fog, droplets, strokes, drips. No footage, no person, no song name on screen, no end
card. Bank: studio/notes/fog.json. Knobs: fog (which pair, `date3`), glass (street / rain / dusk), hand (brush / pen).
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K

PAGE = 'date'; PAGES = ('date', 'college', 'him')
W, H, FPS = 1080, 1920, 30
X0, X1, Y0, Y1 = 110, 970, 330, 1440                 # where the finger may write
START, DONE, LENGTH, BREATH = 0.7, 2.6, 6.5, 0.8     # s: the sting starts; about when it is finished; about how long; the closing breath
HANDS = {'brush': ('CaveatBrush-Regular.ttf', 1.0, 60), 'pen': ('NanumPen-Regular.ttf', 1.18, 24)}     # file, size, how thin the added stroke is
GLASS = {   # sky top, sky bottom, the lights' colours (RGB 0-1), rain on the glass
    'street': ((.05, .06, .12), (.16, .10, .10), [(1, .62, .25), (1, .78, .45), (1, .25, .18), (.95, .93, .85), (1, .5, .3)], 0.25),
    'rain': ((.04, .10, .17), (.05, .15, .20), [(.35, .75, 1), (.6, .9, 1), (1, .3, .3), (1, .8, .5), (.4, 1, .85)], 1.0),
    'dusk': ((.30, .16, .38), (.95, .45, .30), [(1, .8, .5), (1, .6, .4), (1, .95, .8), (.9, .35, .45)], 0.1),
}


def bank(page):
    with open(os.path.join(HERE, 'notes', 'fog.json'), encoding='utf-8') as f: rows = json.load(f)[page]
    return {'%s%d' % (page, k + 1): r for k, r in enumerate(rows)}


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); r = random.Random(seed); self.rng = np.random.default_rng(seed)
        song = json.load(open(os.path.join(song_dir, 'song.json')))
        b0 = int(math.ceil(audio.beat_of_time(song, t0) / 4 - 1e-6)) * 4; at = lambda b: float(audio.time_of_beat(song, b))
        self.t0 = at(b0)
        self.done = min((at(b0 + k) - self.t0 for k in range(1, 40)), key=lambda t: abs(t - DONE))                  # the last letter lands on a beat
        self.t1 = at(min((b0 + 4 * k for k in range(1, 12)), key=lambda b: abs(at(b) - self.t0 - LENGTH)))          # whole bars
        if self.t1 - self.t0 < 5.0: self.t1 = at(b0 + 8 * math.ceil(5.0 / max(.1, at(b0 + 8) - at(b0))))
        self.n = int(round((self.t1 - self.t0) * FPS)); a = audio.load(self.slug, self.t0, self.t1); self.n = min(self.n, a['n'])
        self.kick = audio.hits([k for k in a['kicks'] if 0 <= k < self.n], self.n, 5.0)
        rows = bank(PAGE); self.id = K.pick('fog', list(rows), r); self.setup, self.sting = rows[self.id]
        self.glass = K.pick('glass', sorted(GLASS), r, weights=[{'street': 3, 'rain': 2, 'dusk': 2}[g] for g in sorted(GLASS)])
        self.hand = K.pick('hand', sorted(HANDS), r)
        self.write(); self.scene()

    # ------------------------------------------------------------ the writing
    def rows_of(self, text, f, wide):
        out, cur = [], ''
        for w in text.split():
            t = (cur + ' ' + w).strip()
            if cur and f.getlength(t) > wide: out.append(cur); cur = w
            else: cur = t
        return out + [cur]

    def write(self):
        """Each glyph as its own little mask, a touch crooked: [(mask, x, y, w, sting?)] in writing order."""
        size = 236
        while True:
            f = ImageFont.truetype(os.path.join(REPO, 'fonts', HANDS[self.hand][0]), int(size * HANDS[self.hand][1]))
            A, B = self.rows_of(self.setup, f, X1 - X0), self.rows_of(self.sting, f, X1 - X0)
            if (len(A) + len(B)) * size * .98 + size * .4 <= Y1 - Y0 and max(f.getlength(w) for w in (self.setup + ' ' + self.sting).split()) <= X1 - X0: break
            size -= 6
        self.size = size; tall = (len(A) + len(B)) * size * .98 + size * .4; y = (Y0 + Y1) / 2 - tall / 2; self.glyphs = []
        for k, row in enumerate(A + B):
            sting = k >= len(A)
            if k == len(A): y += size * .4
            x = W / 2 - f.getlength(row) / 2; tilt = self.rng.normal(0, .8)
            for j, ch in enumerate(row):
                adv = f.getlength(row[:j + 1]) - f.getlength(row[:j])
                if ch != ' ':
                    g = Image.new('L', (int(size * 1.5), int(size * 1.7)), 0)
                    ImageDraw.Draw(g).text((size * .3, size * .2), ch, font=f, fill=255, stroke_width=max(2, size // HANDS[self.hand][2]), stroke_fill=255)
                    g = np.asarray(g.rotate(tilt + self.rng.normal(0, 1.6), resample=Image.BICUBIC), np.float32) / 255
                    self.glyphs.append([g, int(x - size * .3), int(y - size * .2 + self.rng.normal(0, size * .012)), adv, sting])
                x += adv
            y += size * .98
        st = [g for g in self.glyphs if g[4]]; span = self.done - START
        for q, g in enumerate(st): g.append((START + span * q / len(st), START + span * (q + 1) / len(st)))      # when each letter is written
        self.first = np.zeros((H, W), np.float32)
        for g in self.glyphs:
            if not g[4]: self.stamp(self.first, g[0], g[1], g[2])
        self.first = self.wet(self.first)
        # drips: from the feet of a few letters of the sting, after they are written
        self.drips = []
        for g in self.rng.permutation(len(st))[:max(3, len(st) // 3)]:
            g = st[int(g)]; ys, xs = np.where(g[0] > .5)
            if not len(ys): continue
            j = int(np.argmax(ys + self.rng.normal(0, 3, len(ys)))); self.drips.append((g[1] + int(xs[j]), g[2] + int(ys[j]) - 6, g[5][1] + self.rng.uniform(.1, 1.2), self.rng.uniform(70, 330), self.rng.uniform(5, 9)))

    @staticmethod
    def stamp(M, g, x, y):
        a, b = max(0, y), max(0, x); c, d = min(H, y + g.shape[0]), min(W, x + g.shape[1])
        if c > a and d > b: M[a:c, b:d] = np.maximum(M[a:c, b:d], g[a - y:c - y, b - x:d - x])

    def wet(self, M):
        """A finger's edge: a little uneven, soft for a pixel or two."""
        if not hasattr(self, 'wob'):
            n = cv2.resize(self.rng.normal(0, 1, (H // 14, W // 14)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC); self.wob = n
        s = cv2.GaussianBlur(M, (0, 0), 3.2); return np.clip((s - .5 + .09 * self.wob) * 3.2 + .5, 0, 1)

    def mask(self, t):
        """What is wiped clear at t: the setup, the sting so far, its drips; then the breath takes the sting back."""
        end = self.n / FPS; S = np.zeros((H, W), np.float32)
        for g in self.glyphs:
            if not g[4] or t < g[5][0]: continue
            u = min(1.0, (t - g[5][0]) / max(.03, g[5][1] - g[5][0])); m = g[0]
            if u < 1:                                                   # the letter goes on left to right, on a slant
                h, w = m.shape; yy, xx = np.mgrid[0:h, 0:w]; m = m * np.clip((u * 1.35 * w - xx - .25 * (yy - h / 2) + 20) / 22, 0, 1)
            self.stamp(S, m, g[1], g[2])
        for x, y, s, L, w in self.drips:
            if t <= s: continue
            u = 1 - math.exp(-(t - s) * .75); y2 = y + L * u
            cv2.line(S, (x, int(y)), (int(x + 3 * math.sin(y2 / 40)), int(y2)), 1.0, int(w), cv2.LINE_AA); cv2.circle(S, (int(x + 3 * math.sin(y2 / 40)), int(y2)), int(w * 1.05), 1.0, -1, cv2.LINE_AA)
        S = self.wet(S) if S.any() else S
        b = (t - (end - BREATH)) / BREATH
        if b > 0:
            if not hasattr(self, 'rad'):
                yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); ys = [g[2] + self.size for g in self.glyphs if g[4]]
                self.rad = np.hypot(xx - W / 2, (yy - np.mean(ys)) * .9) / 900 + .05 * self.wob
            S = S * (1 - np.clip((b * 1.5 - self.rad) * 4, 0, 1))
        return np.maximum(self.first, S)

    # ------------------------------------------------------------ the window
    def scene(self):
        top, bot, cols, rain = GLASS[self.glass]; r = self.rng; v = np.linspace(0, 1, H // 4, dtype=np.float32)[:, None, None]
        self.sky = np.repeat(np.array(top, np.float32) * (1 - v) + np.array(bot, np.float32) * v, W // 4, 1)
        self.lights = [(r.uniform(0, W / 4), H / 4 * (r.normal(.62, .17)), r.uniform(4, 13), np.array(cols[r.integers(len(cols))], np.float32) * r.uniform(.5, 1.3), r.uniform(0, 6.28), int(r.integers(1, 4))) for _ in range(110)]
        # condensation: fine beads, each a dark side and a light side
        big = np.zeros((H, W), np.float32)
        for _ in range(int(2600 + 1800 * rain)):
            cv2.circle(big, (int(r.integers(0, W)), int(r.integers(0, H))), int(1 + abs(r.normal(0, 1.5 + 1.6 * rain))), float(r.uniform(.3, 1)), -1, cv2.LINE_AA)
        big = cv2.GaussianBlur(big, (0, 0), 1.1); self.bead = big - np.roll(big, (3, 2), (0, 1)); self.beads = big
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); self.vig = (1 - .38 * (((xx - W / 2) / (W * .62)) ** 2 + ((yy - H * .48) / (H * .62)) ** 2)).clip(.4, 1)[..., None]
        self.uneven = (cv2.resize(r.normal(0, 1, (12, 7)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * .05)[..., None]

    def behind(self, i):
        """The street, out of focus: soft discs, drifting a little and breathing on whole loops; the kick lifts them."""
        im = self.sky.copy(); ph = 2 * math.pi * i / self.n
        for x, y, rad, col, p, m in self.lights:
            d = np.zeros(im.shape[:2], np.float32); cv2.circle(d, (int((x + 5 * math.sin(ph + p)) * 8), int(y * 8)), int(rad * 8), 1.0, -1, cv2.LINE_AA, 3)
            a = max(0, int(y - rad - 2)); b = int(y + rad + 3)
            im[a:b] += d[a:b, :, None] * col * (.50 + .13 * math.sin(m * ph + p) + .16 * self.kick[i])
        return im

    def frame(self, i):
        t = i / FPS; bg = self.behind(i); M = self.mask(t)[..., None]
        clear = cv2.resize(cv2.GaussianBlur(bg, (0, 0), .8), (W, H), interpolation=cv2.INTER_CUBIC) * .82
        fog = cv2.resize(cv2.GaussianBlur(cv2.resize(bg, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 10), (W, H), interpolation=cv2.INTER_CUBIC)
        fog = fog * .50 + np.array([.40, .42, .45], np.float32) + self.uneven + self.bead[..., None] * .20
        m = M[..., 0]; edge = np.roll(m, 4, 0) - np.roll(m, -4, 0)                       # wet rims: lit from above, dark below
        img = fog * (1 - M) + clear * M * (1 - .08 * np.clip(m - np.roll(m, 14, 0), 0, 1))[..., None]
        img = img + (np.clip(edge, 0, 1) * .05 - np.clip(-edge, 0, 1) * .07)[..., None]
        img = img * self.vig + np.random.default_rng(i % 9).normal(0, .012, (H // 2, W // 2, 1)).astype(np.float32).repeat(2, 0).repeat(2, 1)
        return np.clip(img * 255, 0, 255).astype(np.uint8)

    def record(self):
        return dict(K.record(), plan=dict(caption=self.setup, t0=self.t0, t1=self.t1, done=self.done, sting=self.sting, page=PAGE))

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; sheet = Image.new('RGB', (360 * len(fs), 640))
            for j, f in enumerate(fs): sheet.paste(Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640)), (360 * j, 0))
            sheet.save(out); print('sheet', out, self.record()['knobs'], self.record()['plan'], 'frames', self.n); return
        tmp, aud = out[:-4] + '.part.mp4', out[:-4] + '.m4a'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264',
                              '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'), '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.frame(i).tobytes())
        p.stdin.close()
        if p.wait(): sys.exit('encode failed')
        audio.audio_clip(self.slug, self.t0, self.t0 + self.n / FPS, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        with open(out[:-4] + '.json', 'w') as fh: json.dump(self.record(), fh)
        print('done', out, K.record()['knobs'])


def run():
    w = os.environ.get('CQ_WINDOW'); a, b = (float(x) for x in w.split(',')) if w else (20.0, 32.0)
    Video(sys.argv[1], int(sys.argv[2]), a, b).render(sys.argv[3])
