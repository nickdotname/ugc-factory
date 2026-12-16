#!/usr/bin/env python3
"""fourier.reveal, style `morph`: the same 60 spinning circles draw one country, then melt it into the next, and the next,
and back to the first (a seamless loop).

    python studio/morph_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/morph_video.py SONG_DIR SEED SHEET.png --frames 0,150,300

Why (docs/brain/reviews/2026-12-16-page-formats.md): the page's reveal holds viewers best of the quiet pages (46% skip,
5.9 s watched) and its breakouts are shapes people know at a glance (Australia 1,799, Iran 1,346, Finland 1,435), but a
reveal is a quiz you play once. The morph keeps the guess and the circles and adds the continuous, satisfying motion the
network's winners have: one pen that never stops, a shape you name, the shape flowing into another you have to name
again, and a loop with no seam (the last morph lands back on the first country at the frame the video began), so the
video can be watched round more than once. The line on screen is the fact it shows: the circles never change speed,
only their sizes and starting angles do.

How: each outline (Natural Earth 1:110m, public domain; studio/reveal/shapes.json) is resampled to 1,024 points, centred,
scaled to the same size, its start point turned to match the previous country's (the shift that brings the two closest),
and taken to its Fourier series; the 60 terms k = -30..30 (no constant) are the circles. A country is held for two turns of
the pen (a turn is two beats), then over the next two turns its coefficients slide to the next country's (smoothstep),
so the pen draws the shape as it changes. The name lands as the second turn of the hold begins, once the shape has
been drawn; frame 0 is that moment for the first country (its outline whole, its name up), so the opening is readable.
Every kick swells the pen. Knobs: country (the first one; the rest are drawn from EASY, no repeats), palette (reveal's).
Exits 3 (no video) when two countries will not fit (16 beats).
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
from reveal_video import outline, font, PALETTES, EASY, DROP, M

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
CX, CY, SIZE = W / 2, 900.0, 720.0
KMAX = 30                                       # terms -30..30: 60 circles
SHOWN = 24                                      # circles drawn as rings (the rest are too small to see)
FADE = 9
FREQ = np.array([k for k in range(-KMAX, KMAX + 1) if k != 0])


def series(z):
    """The 60 coefficients of a centred, unit-size outline, in FREQ order."""
    c = np.fft.fft(z) / M; k = np.fft.fftfreq(M, 1 / M).astype(int)
    return np.array([c[np.where(k == f)[0][0]] for f in FREQ])


def prepare(name, prev=None):
    z = outline(name); z = z - z.mean(); z = z / max(np.ptp(z.real), np.ptp(z.imag))           # the longer side is 1 (SIZE px on screen)
    if prev is not None:                                   # turn the start point to sit closest to the last country's
        best = min(range(0, M, 4), key=lambda s: float(np.sum(np.abs(np.roll(z, -s) - prev) ** 2)))
        z = np.roll(z, -best)
    return z


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0 = t0; self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json')))
        names = [n for n in json.load(open(os.path.join(HERE, 'reveal', 'shapes.json')))['shapes'] if n not in DROP]
        easy = sorted(n for n in EASY if n in names)
        first = K.pick('country', easy, r)
        pal = PALETTES[K.pick('palette', sorted(PALETTES), r)]
        self.bg, self.ring, self.arm, self.pen, self.ink = [np.array(c, np.float32) for c in pal]
        a = audio.load(self.slug, t0, min(t1, t0 + 16.5)); n = a['n']
        spb = a['spb'] * FPS
        while spb < 12: spb *= 2
        while spb > 22: spb /= 2
        self.spb = spb; self.first = float(a['beats'][0][1]) if a['beats'] else 0.0
        bar = 2 * spb                                        # one turn of the pen: two beats
        count = int((n - self.first) // (4 * bar))           # a country = two turns held + two turns morphing
        if count < 2: print('not rendered: two countries need 16 beats'); sys.exit(3)
        count = min(count, 4)
        self.bar = bar; self.count = count
        # frame 0 is one turn into the first country's hold (so its whole outline is already drawn and named), on a beat
        self.n = int(round(count * 4 * bar)); self.t0 = t0 + self.first / FPS; self.t1 = self.t0 + self.n / FPS
        a2 = audio.load(self.slug, self.t0, self.t1); self.kick = audio.hits(a2['kicks'], self.n, 7.0) if len(a2.get('kicks', [])) else np.zeros(self.n)
        rr = random.Random(seed * 3 + 7); rest = [x for x in easy if x != first]; rr.shuffle(rest)
        self.countries = [first] + rest[:count - 1]
        zs = []; prev = None
        for c in self.countries: z = prepare(c, prev); zs.append(z); prev = z
        self.coef = [series(z) for z in zs]
        self.title = song.get('title', self.slug); self.credit = '♪ %s — %s' % (self.title.lower(), song.get('artist', 'Close Quarters').lower())
        self.f_big = font('Montserrat-ExtraBold.ttf', 60); self.f_name = font('Anton-Regular.ttf', 140)
        self.f_mid = font('Figtree.ttf', 42); self.f_credit = font('DejaVuSansMono-Bold.ttf', 26)

    # --------------------------------------------------------------- the machine
    def coef_at(self, t):
        """Coefficients at frame t (may be fractional): held for a bar, then sliding to the next country over a bar."""
        t = t + self.bar                                     # frame 0 is one turn into the first hold
        seg = 4 * self.bar; j = int(t // seg) % self.count; u = (t % seg) / self.bar
        if u <= 2.0: return self.coef[j], j, None
        w = (u - 2.0) / 2; w = w * w * (3 - 2 * w)
        return self.coef[j] * (1 - w) + self.coef[(j + 1) % self.count] * w, j, w

    def pen_at(self, t):
        c, _, _ = self.coef_at(t); th = 2 * math.pi * (t + self.bar) / self.bar
        return complex(np.sum(c * np.exp(1j * FREQ * th)))

    def P(self, z):
        z = np.asarray(z); return np.c_[CX + SIZE * z.real, CY - SIZE * z.imag]

    def draw(self, i):
        img = np.empty((H, W, 3), np.float32); img[:] = self.bg; glow = np.zeros_like(img)
        k = float(self.kick[min(i, self.n - 1)])
        # the trail: the pen's real path over the last ~0.97 turn, fading toward its tail (the path itself, so a morph shows)
        ts = i - np.linspace(0, 0.97 * self.bar, 240)
        pts = self.P([self.pen_at(t) for t in ts])
        for q in range(0, len(pts) - 1, 6):
            f = 1 - q / len(pts); seg = (pts[q:q + 7] * 16).astype(np.int32)
            col = tuple(float(x) for x in self.bg * (1 - f) + self.pen * f)
            cv2.polylines(img, [seg], False, col, 6, cv2.LINE_AA, 4)
            if f > 0.4: cv2.polylines(glow, [seg], False, tuple(float(x) * f for x in self.pen), 14, cv2.LINE_AA, 4)
        # the circles, biggest first
        c, j, w = self.coef_at(i); th = 2 * math.pi * (i + self.bar) / self.bar
        order = np.argsort(-np.abs(c)); pos = 0j; arms = [0j]
        for q in order:
            pos = pos + c[q] * np.exp(1j * FREQ[q] * th); arms.append(pos)
        xy = self.P(arms)
        for q in range(min(SHOWN, len(order))):
            rad = SIZE * abs(c[order[q]])
            if rad >= 2.0: cv2.circle(img, (int(xy[q][0] * 16), int(xy[q][1] * 16)), int(rad * 16), tuple(float(x) for x in self.ring), 2, cv2.LINE_AA, 4)
        cv2.polylines(img, [(xy * 16).astype(np.int32)], False, tuple(float(x) for x in self.arm), 2, cv2.LINE_AA, 4)
        cv2.circle(glow, (int(xy[-1][0] * 16), int(xy[-1][1] * 16)), int((16 + 10 * k) * 16), tuple(float(x) for x in self.pen), -1, cv2.LINE_AA, 4)
        cv2.circle(img, (int(xy[-1][0] * 16), int(xy[-1][1] * 16)), int((7 + 3 * k) * 16), (255.0, 255.0, 255.0), -1, cv2.LINE_AA, 4)
        img = img + cv2.GaussianBlur(glow, (0, 0), 12) * (0.55 + 0.35 * k)
        # words
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); ink = tuple(int(x) for x in self.ink)
        sub = tuple(int(x) for x in self.ink * 0.62 + self.bg * 0.38)
        d.multiline_text((W / 2, 330), 'the same 60 circles\ndraw every country', font=self.f_big, fill=ink, anchor='mm', align='center', spacing=12)
        d.text((W / 2, 440), 'only their sizes change', font=self.f_mid, fill=sub, anchor='mm')
        seg = 4 * self.bar; u = ((i + self.bar) % seg) / self.bar
        if u <= 2.0:                                                        # the name lands once the first turn has drawn it
            a_ = 1.0 if i < self.bar else float(np.clip((u - 1.0) / 0.15, 0, 1))
        else:
            a_ = float(np.clip(1 - (u - 2.0) / 0.3, 0, 1))
        if a_ > 0:
            name = self.countries[j].split(' (')[0].upper(); f = self.f_name
            while d.textlength(name, font=f) > 860 and f.size > 60: f = font('Anton-Regular.ttf', f.size - 8)
            col = tuple(int(x) for x in self.bg * (1 - a_) + self.ink * a_)
            d.text((W / 2, 1360), name, font=f, fill=col, anchor='mm')
        d.text((W / 2, 1470), self.credit, font=self.f_credit, fill=sub, anchor='mm')
        return np.asarray(im)

    def frame(self, i):
        return self.draw(i)          # the loop is exact: frame n is frame 0 (whole bars, coefficients back on the first country)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((540, 960), Image.LANCZOS) for f in fs]
            sheet = Image.new('RGB', (540 * len(ims), 960))
            for j, im in enumerate(ims): sheet.paste(im, (540 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.countries, self.n, 'frames, bar %.1f' % self.bar); return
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
        rec = K.record(); rec['plan'] = dict(caption='the same 60 circles draw every country', countries=self.countries, window=[round(self.t0, 3), round(self.t1, 3)],
                                             seconds=round(self.n / FPS, 2))
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


_credit.attach(Video, 'morph', method='draw')

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
