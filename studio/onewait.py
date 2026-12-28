"""The clock, the type, the sheet and the encoder shared by the 2026-12-22 "one thing to wait for" formats:
wash and rink (digital.petri.dish), turbine (rotation.illusions), vacuum (algorithm.races), smash (physics.bounce.lab),
mystery (fourier.reveal) and blocks (math.explainer).

What those pages' shown posts share (docs/brain/reviews/2026-12-22-winning-pages.md): the picture is already moving on
frame 0, one line says what to wait for, and the thing waited for lands on a bar line near the end. So every renderer here
is a Base with a plan made in whole beats:

    class Video(Base):
        STYLE, SECS = 'wash', (11, 16)
        def plan(self, r): ...           # knobs and the plan; self.n, self.B (beat frames), self.bars (bar-line frames) are ready
        def picture(self, i): ...        # frame i as uint8 RGB, W x H; called in order, or after rewind() for a sheet
    main(Video)
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
for _p in (os.path.join(HERE, 'mathviz'), HERE):
    if _p not in sys.path: sys.path.insert(0, _p)
import beat as audio
import knobs as K
import loopend

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
TAIL = 8                                   # the last frames fade into frame 0: the replay has no seam
HEAD, BODY, MONO = 'Montserrat-ExtraBold.ttf', 'Figtree.ttf', 'DejaVuSansMono-Bold.ttf'
_F = {}


def font(name, size):
    if (name, size) not in _F:
        f = ImageFont.truetype(os.path.join(REPO, 'fonts', name), size)
        if name == BODY:
            try: f.set_variation_by_axes([600])
            except Exception: pass
        _F[name, size] = f
    return _F[name, size]


def fit(text, name, size, width):
    while size > 24 and max(font(name, size).getlength(t) for t in text.split('\n')) > width: size -= 2
    return font(name, size)


def ease(u): u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)
def mix(a, b, t): return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def noise(h, w, sigma, seed):
    """Smooth noise, 0 mean, unit spread, drawn small and scaled up."""
    k = max(1, int(sigma / 2)); g = np.random.default_rng(seed).standard_normal((h // k + 3, w // k + 3)).astype(np.float32)
    g = cv2.GaussianBlur(g, (0, 0), max(0.6, sigma / k)); g = cv2.resize(g, (w + 2 * k, h + 2 * k), interpolation=cv2.INTER_CUBIC)[k:k + h, k:k + w]
    return (g - g.mean()) / (g.std() + 1e-6)


def relief(hm, k=1.0, light=(-0.55, -0.65)):
    """Light on a height map from the upper left: about 1 on the flat."""
    gx = cv2.Sobel(hm, cv2.CV_32F, 1, 0, ksize=3) / 8; gy = cv2.Sobel(hm, cv2.CV_32F, 0, 1, ksize=3) / 8
    return 1 + k * (gx * -light[0] + gy * -light[1]) * -1.0


class Base:
    STYLE, SECS = '', (10, 16)
    NAMED = None                           # the band's page in the credit line ('@close__quarters'), on the formats strangers come for
    AFTER = 2                              # seconds on screen after the bar line the wait ends on

    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.song_dir, self.seed, self.t0 = song_dir, seed, t0
        a = self.a = audio.load(self.slug, t0, min(t1, t0 + self.SECS[1] + 6))
        B = [(b, int(round(f))) for b, f in a['beats'] if 0 <= f < a['n']]
        lo, hi = self.SECS[0] * FPS, self.SECS[1] * FPS
        ends = [f for b, f in B if b % 4 == 0 and lo <= f + self.AFTER * FPS <= hi]   # the bar line the wait ends on; AFTER seconds after it
        if not ends or len(B) < 12: print('not rendered: %.1f s has no bar line to land on (%s)' % (t1 - t0, self.slug)); sys.exit(3)
        self.land = ends[-1]; self.n = min(a['n'], self.land + int(self.AFTER * FPS) + TAIL)
        if self.n - self.land < 30: print('not rendered: nothing after the bar line'); sys.exit(3)
        self.t1 = t0 + self.n / FPS
        self.B = [f for _, f in B if f < self.n]; self.bars = [f for b, f in B if b % 4 == 0 and f < self.n]
        self.kick = audio.hits(a['kicks'], a['n'], 7.0)
        s = a['song']; self.credit = '\u266a %s \u00b7 %s' % (s.get('title', self.slug), self.NAMED or s.get('artist', 'Close Quarters'))
        self.first = None; self.plan(random.Random(seed))

    def rewind(self): pass                                                              # a renderer that keeps a state per frame starts over

    def type(self, img, items, credit=(210, 210, 216), cy=1486, face='DejaVuSansMono-Bold.ttf', size=26):
        """Words over the picture: (text, font, size, colour, x, y[, stroke]) and the song, small, at the foot."""
        im = Image.fromarray(img); d = ImageDraw.Draw(im)
        for it in items:
            t, f, s, col, x, y = it[:6]; ft = fit(t, f, s, 940)
            d.multiline_text((x, y), t, font=ft, fill=tuple(col), anchor='mm', align='center', spacing=10, stroke_width=it[6] if len(it) > 6 else 0, stroke_fill=(0, 0, 0))
        fc = fit(self.credit, face, size, 780)
        d.text((W / 2, cy), self.credit, font=fc, fill=tuple(credit), anchor='mm', stroke_width=2 if sum(credit) > 380 else 0, stroke_fill=(0, 0, 0))
        return np.asarray(im)

    def frame(self, i):
        o = self.picture(i)
        if self.first is None and i == 0: self.first = o.astype(np.float32)
        if i >= self.n - TAIL and self.first is not None:
            a = (i - (self.n - TAIL) + 1) / (TAIL + 1); o = loopend.turn(o, self.first, a)
        return o

    def record(self):
        rec = K.record(); rec['own_credit'] = True
        rec['plan'] = dict(rec.get('plan') or {}, t0=self.t0, land=round(self.land / FPS, 2), **getattr(self, 'facts', {})); return rec

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [min(int(x), self.n - 1) if int(x) >= 0 else self.n + int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = []; self.rewind()
            if fs[0] != 0: self.frame(0)
            for f in fs: ims.append(Image.fromarray(self.frame(f)).resize((360, 640), Image.LANCZOS))
            c = min(6, len(ims)); sheet = Image.new('RGB', (360 * c, 640 * ((len(ims) + c - 1) // c)))
            for j, im in enumerate(ims): sheet.paste(im, (360 * (j % c), 640 * (j // c)))
            sheet.save(out); print('sheet', out, K.record()['knobs'], 'n', self.n, 'land', self.land, getattr(self, 'facts', {})); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        self.rewind()
        for i in range(self.n):
            p.stdin.write(np.ascontiguousarray(self.frame(i)).tobytes())
            if i % 90 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-t', '%.3f' % (self.n / FPS), '-movflags', '+faststart', out])     # not -shortest: it dropped the last frames, and the loop fade with them
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        with open(out[:-4] + '.json', 'w') as fh: json.dump(self.record(), fh, ensure_ascii=False)
        print('done', out, K.record()['knobs'])


def main(cls, default=(30.0, 50.0)):
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else default
    cls(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
