#!/usr/bin/env python3
"""psychedelic.station, style `harmo`: a harmonograph (two damped pendulums driving one pen) drawing its figure to the song.

    python studio/harmo_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/harmo_video.py SONG_DIR SEED SHEET.png --frames 0,150,300

Why (docs/brain/reviews/2026-12-16-page-formats.md): the page's visualisers are ~89% skipped: a field that only pulses
has no reason to be watched to the end. A harmonograph drawing is the niche's own hypnotic process (the Victorian
pendulum machine; sand-pendulum and harmonograph videos are passed round as "hypnotic", Laughing Squid, Make), and it is
the page's sand garden: one pen, readable from the first stroke, a figure that thickens beat by beat, a payoff (the
pendulums run down and the pen comes to rest at the centre of a finished rosette) and a seam-free loop (the last 9
frames fade into frame 0, the first stroke).

The physics is the real one: x and y are each the sum of two damped sines (a lateral harmonograph whose table also swings,
which gives the rosettes), x = A1 sin(f1 t + p1) e^-dt + A2 sin(f2 t + p2) e^-dt, the same for y. The song sets the clock:
the main pendulum makes three swings a beat (SWINGS), and the other runs at `ratio` of it, detuned a little so the figure turns.
The ink changes hue a beat, and every kick flares the pen. Nothing else on screen but the line, the pen, a top line
and the credit.

Knobs: ratio (1:2, 1:3, 1:1: the family of figure), palette (acid, neon, sunset, ice).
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
CX, CY, R, RY = 540, 890, 500, 575              # the figure fills the safe area (a 940 px circle of hairlines until 2026-12-21)
SUB = 64                                        # pen steps a frame
SWINGS = 3                                      # the main pendulum's swings a beat
FADE, HOLD = 9, 1.4                             # the loop's crossfade; seconds the finished figure rests
RATIOS = {'1:2': 2.0, '1:3': 3.0, '1:1': 1.0}     # 2:3, 3:4 and 3:5 came out as tangles in the samples
PALETTES = {'acid': (0.80, 1.36), 'neon': (0.50, 0.95), 'sunset': (0.93, 1.15), 'ice': (0.45, 0.78)}   # the hue range the ink steps through, beat by beat
LINES = ['two pendulums, one pen', 'a harmonograph, three swings a beat', 'pendulums drawing the song',
         'let the pendulums run down', 'one pen, no hands']


def font(size, bold=True):
    for p in (('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
              os.path.join(REPO, 'fonts', 'LiberationSans-Regular.ttf')):
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def hsv(h, s=0.85, v=1.0):
    c = cv2.cvtColor(np.uint8([[[int((h % 1.0) * 180) % 180, int(s * 255), int(v * 255)]]]), cv2.COLOR_HSV2RGB)[0, 0]
    return c.astype(np.float32) / 255.0


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0 = t0; self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.ratio = K.pick('ratio', list(RATIOS), r); self.palette = K.pick('palette', sorted(PALETTES), r)
        
        a = audio.load(self.slug, t0, min(t1, t0 + 16.5)); n = a['n']
        spb = a['spb'] * FPS
        while spb < 14: spb *= 2
        while spb > 28: spb /= 2
        self.spb = spb; self.first = float(a['beats'][0][1]) if a['beats'] else 0.0
        bars = int((n - self.first) // (4 * spb))
        if bars < 2 or self.first + bars * 4 * spb < 8 * FPS: print('not rendered: %.1f s is too short' % (n / FPS)); sys.exit(3)
        self.n = int(round(self.first + bars * 4 * spb)); self.t1 = t0 + self.n / FPS
        self.kick = audio.hits(a.get('kicks', np.array([], int)), self.n, decay=5.0) if len(a.get('kicks', [])) else np.zeros(self.n)
        self.title = song.get('title', self.slug); self.credit = '♪ %s – Close Quarters' % self.title
        self.line = LINES[r.randrange(len(LINES))]          # always a line: frame 0 must say what is drawing
        rr = random.Random(seed * 13 + 5)
        # the pendulums. Time unit: frames. Main swing = one beat; the second at `ratio`, detuned so the figure turns.
        w1 = 2 * math.pi / spb * SWINGS; k = RATIOS[self.ratio]
        # 'rotary' pendulums (on gimbals, so each swings in a circle or ellipse): x and y of one pendulum a quarter turn
        # apart; the y side a little detuned from the x side, so each loop lands a little round from the last and the
        # figure turns about 1-2 times over the video.
        cyc = (self.n - FADE - HOLD * FPS) / spb * SWINGS
        det = rr.uniform(1.4, 2.4) / max(cyc, 1) * rr.choice((-1, 1)) / k
        self.f = np.array([w1, w1 * k, w1 * (1 + det * 0.25), w1 * k * (1 + det)])
        q = rr.uniform(0, 2 * math.pi)
        self.p = np.array([0.0, q, math.pi / 2, q + math.pi / 2 * rr.choice((1, -1))])
        mix = rr.uniform(0.38, 0.5); self.A = np.array([1 - mix, mix, 1 - mix, mix])
        self.t_end = self.n - FADE - HOLD * FPS                                     # the pen is at rest from here
        self.lead = int(0.35 * FPS)                                                 # frame 0 already shows the first stroke
        self.d = math.log(1 / 0.15) / (self.t_end + self.lead)                      # amplitude down to 15% when it stops
        self.hues = PALETTES[self.palette]
        self.draw_all()

    def pen(self, t):
        e = np.exp(-self.d * t)
        x = (self.A[0] * np.sin(self.f[0] * t + self.p[0]) + self.A[1] * np.sin(self.f[1] * t + self.p[1])) * e
        y = (self.A[2] * np.sin(self.f[2] * t + self.p[2]) + self.A[3] * np.sin(self.f[3] * t + self.p[3])) * e
        return CX + R * x, CY + RY * y

    def ink(self, t):
        b = (t - self.lead) / self.spb; (h0, h1) = self.hues
        u = (math.floor(max(b, 0)) * 0.618) % 1.0                                   # a new hue each beat, golden-ratio steps through the range
        return hsv(h0 + (h1 - h0) * u)

    def draw_all(self):
        """The line is drawn once: canvases at every frame would be 400 x 6 MB, so instead each frame's new segments are
        kept (start index per frame) and the canvas is built up as frames are asked for, in order (rebuilt if asked out of order)."""
        T = self.t_end + self.lead; m = int(T * SUB) + 1
        t = np.linspace(0, T, m); x, y = self.pen(t)
        self.pts = np.stack([x, y], 1); self.ts = t
        self.canvas, self.upto = None, -1

    def step_canvas(self, i):
        if self.canvas is None or i < self.upto:
            self.canvas = np.zeros((H, W, 3), np.float32); self.upto = -1
            self._draw(0, self.lead + max(i, 0))
            self.upto = i; return
        if i > self.upto:
            self._draw(self.lead + self.upto, self.lead + i); self.upto = i

    def _draw(self, ta, tb):
        tb = min(tb, self.ts[-1]); ia, ib = int(ta * SUB), int(tb * SUB)
        if ib <= ia: return
        layer = np.zeros((H, W, 3), np.float32)
        P = (self.pts[ia:ib + 1] * 16).astype(np.int32)
        # draw in beat-sized runs so each run has one ink
        k = ia
        while k < ib:
            t = self.ts[k]; nb = (math.floor((t - self.lead) / self.spb) + 1) * self.spb + self.lead
            kend = min(ib, max(k + 1, int(nb * SUB)))
            col = tuple(float(c) * 0.62 for c in self.ink(t + 1e-6))
            cv2.polylines(layer, [P[k - ia:kend - ia + 1].reshape(-1, 1, 2)], False, col, 2, cv2.LINE_AA, 4)
            k = kend
        self.canvas += layer
        np.minimum(self.canvas, 3.0, out=self.canvas)

    def raw(self, i):
        self.step_canvas(i)
        c = self.canvas
        small = cv2.resize(c, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        glow = cv2.resize(cv2.GaussianBlur(small, (0, 0), 6), (W, H), interpolation=cv2.INTER_LINEAR)
        img = 1 - np.exp(-(c * 1.25 + glow * 1.6))                                  # soft tone map: dense crossings go white-hot
        out = np.clip(img * 255, 0, 255).astype(np.uint8)
        # the pen: a bright point with a halo, flaring on the kicks; it fades once the pendulums are still
        t = min(self.lead + i, self.ts[-1]); px, py = self.pen(np.array([t]))
        kick = float(self.kick[min(i, self.n - 1)]); rest = float(np.clip((i - self.t_end) / (0.6 * FPS), 0, 1))
        col = tuple(int(255 * v) for v in self.ink(t)); rad = int(14 + 22 * kick)
        halo = np.zeros((H, W, 3), np.uint8); cv2.circle(halo, (int(px[0]), int(py[0])), rad, col, -1, cv2.LINE_AA)
        halo = cv2.GaussianBlur(halo, (0, 0), 9)
        out = cv2.add(out, (halo * (1 - 0.7 * rest)).astype(np.uint8))
        cv2.circle(out, (int(px[0]), int(py[0])), 6, (255, 255, 255), -1, cv2.LINE_AA)
        return self.text(out)

    def text(self, f):
        if not (self.line or self.credit): return f
        im = Image.fromarray(f); d = ImageDraw.Draw(im)
        if self.line:
            fl = font(54); w = d.textlength(self.line, font=fl)
            while w > 940: fl = font(fl.size - 2); w = d.textlength(self.line, font=fl)
            d.text(((W - w) / 2, 226), self.line, font=fl, fill=(245, 245, 245))
            s = 'ratio %s' % self.ratio; fs = font(30, False); d.text(((W - d.textlength(s, font=fs)) / 2, 292), s, font=fs, fill=(150, 150, 160))
        if self.credit:
            fc = font(30, False); w = d.textlength(self.credit, font=fc); d.text(((W - w) / 2, 1476), self.credit, font=fc, fill=(170, 170, 180))
        return np.asarray(im).copy()

    def frame(self, i):
        f = self.raw(i)
        k = i - (self.n - FADE)
        if k >= 0:
            if not hasattr(self, '_f0'):
                keep = (self.canvas.copy(), self.upto); self._f0 = self.raw(0).astype(np.float32); self.canvas, self.upto = keep
            u = (k + 1) / (FADE + 1); f = (f * (1 - u) + self._f0 * u).astype(np.uint8)
        return f

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((540, 960), Image.LANCZOS) for f in fs]
            sheet = Image.new('RGB', (540 * len(ims), 960))
            for j, im in enumerate(ims): sheet.paste(im, (540 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames, beat %.1f frames' % self.spb); return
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
        rec = K.record(); rec['plan'] = dict(caption=self.line or 'a harmonograph', freqs=[round(float(x), 5) for x in self.f],
                                             phases=[round(float(x), 3) for x in self.p], damping=round(self.d, 6), seconds=round(self.n / FPS, 2))
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


_credit.attach(Video, 'harmo')

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
