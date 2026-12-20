"""The one-take music video in other pages' own styles (style `onetake`, knob `look`, 2026-12-20).

Dylan, on the first one-take sample: "we can occasionally post this type of content for all the different accounts
that make sense for this and keep their own style." The flight is the same (studio/onetake_video.py plans it,
studio/animkit/skills/blox/onetake.html draws it); the look makes it read as the page's own post:

  blox    what.if.town's own (the page as it was built): full colour, bloom, motion blur, a lens.
  ps2     @retro.vibes.arcade: the 3D drawn at 432 x 768 with no anti-aliasing, vertices snapped to a coarse grid, thick
          fog, then the page's PS2 pass (studio/ps2look.py with listen/familiar's settings and San Andreas' warm grade:
          bloom, 35% trails, 6-bit ordered dither) and a soft scale to the screen, like a PS2 on a TV. Liminal worlds.
  vhs     @nostalgia.hub.vhs: the same PS2 render at 360 x 640 finished the way the page's `memory` videos are
          (studio/animkit/skills/sims/nostalgia.html: 15-bit colour through a 4x4 ordered dither, hard pixels, a soft
          vignette, the camcorder stamp "7:31 PM / AUG 31 2003" with a blinking PLAY), then a light tape pass: colour
          bleeding right of edges, a head-switching tear along the bottom, a tracking band rolling through at landings.
  trip    @psychedelic.station: the trip page's perception pass inside onetake.html (breathing, tracers, colour turning a
          step on every beat, form constants on the edges, a kaleidoscope while the camera is thrown).
  ascii   @ascii.terminal.dreams: the flight drawn at 9:8 and set in 120 x 60 letters by the page's own shader
          (studio/coverviz/shade.py through page.py: the HUD with the song's bar and beat, the code that sets the letters
          running underneath, one line a beat; studio/coverviz/flight.py is that code).
  glitch  @glitch.archive.exe: the holds play clean; every stunt is a datamosh (the last clean frame dragged by the
          flight's own motion, macroblock by macroblock: glitch_video's melt), the bright part pixel-sorted at its peak,
          and the key frame comes back ON the downbeat with a burst of moved blocks and split colour.

PAGE is what the HTML page draws per look; POST the looks finished here, frame by frame, after HyperFrames (they draw
their own credit, the page's own is turned off so the pass cannot smear it); WORLDS the worlds a look may route through.
"""
import os, random, subprocess, sys
from types import SimpleNamespace
try:                                   # the frame passes need these; the page settings (PAGE, WORLDS, ...) do not, so the
    import numpy as np, cv2            # planner and CI's light test job can import this file without them
    from PIL import Image, ImageDraw, ImageFont
except ImportError:                    # pragma: no cover
    np = cv2 = Image = ImageDraw = ImageFont = None

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
W, H, FPS = 1080, 1920, 30
LIMINAL = ['arcade', 'hallway', 'mall', 'pool', 'suburb']

PAGE = {
    'blox': {},
    'ps2': dict(scale=0.4, mb=1, msaa=0, bloom=0, lens=False, fogk=0.55, snap=2),
    'vhs': dict(scale=1 / 3, mb=1, msaa=0, bloom=0, lens=False, fogk=0.55, snap=2),
    'trip': dict(scale=0.5, mb=6),
    'ascii': dict(scale=0.4, mb=4, msaa=0, lens=False, aspect=1080 / 960),
    'glitch': dict(scale=0.5, mb=3),
}
POST = {'ps2', 'vhs', 'ascii', 'glitch'}
WORLDS = {'ps2': LIMINAL + ['rooftop', 'street', 'subway'], 'vhs': LIMINAL + ['clouds', 'rooftop', 'subway']}
SMALL = {'ps2': (432, 768), 'vhs': (360, 640)}
# the page each look is for (docs/brain/accounts.md) and its campaign in studio/nightly.yaml
FOR = {'ps2': ('retro.vibes.arcade', 'retro_arcade'), 'vhs': ('nostalgia.hub.vhs', 'nostalgia'), 'trip': ('psychedelic.station', 'psy_station'),
       'ascii': ('ascii.terminal.dreams', 'ascii_art'), 'glitch': ('glitch.archive.exe', 'glitch_archive')}
DATES = ['AUG 31 2003', 'JUN 14 2002', 'JUL 22 2004', 'SEP 9 2003', 'MAY 28 2002', 'AUG 2 2004']


def _font(name, size):
    return ImageFont.truetype(os.path.join(REPO, 'fonts', name), size)


def sample(big, w, h):
    """The small picture back out of a frame the browser blew up with hard pixels: one sample from each block's middle."""
    ys = ((np.arange(h) + .5) * big.shape[0] / h).astype(int); xs = ((np.arange(w) + .5) * big.shape[1] / w).astype(int)
    return big[ys][:, xs]


def heat(plan, t):
    """0..1: how hard a stunt is running at t (the page's camAt().heat)."""
    for s in plan['scenes'][1:]:
        a = s['t0'] - s['sd']
        if a <= t < s['t0']: return float(np.sin(np.pi * (t - a) / s['sd']))
    return 0.0


def landing(plan, t, within=0.1):
    """Seconds since the camera last landed, when that is under `within`; else None."""
    for s in plan['scenes'][1:]:
        if 0 <= t - s['t0'] < within: return t - s['t0']
    return None


def credit(img, text, y=1452, size=30):
    """The page's small credit line (Poppins, white, a dark shadow), drawn on the finished frame."""
    if not text: return img
    im = Image.fromarray(img); d = ImageDraw.Draw(im); f = _font('Poppins-Bold.ttf', size); fn = _font('DejaVuSansMono-Bold.ttf', size)
    note = text[:1] == '\u266a'; body = text[1:].lstrip() if note else text                # Poppins has no note: DejaVu draws it
    wn = fn.getlength('\u266a ') if note else 0; x = (W - wn - f.getlength(body)) / 2
    for dx, dy, c in ((0, 3, (0, 0, 0)), (2, 2, (0, 0, 0)), (0, 0, (245, 245, 245))):
        if note: d.text((x + dx, y + dy), '\u266a', font=fn, fill=c)
        d.text((x + wn + dx, y + dy), body, font=f, fill=c)
    return np.asarray(im)


class Ps2:
    """retro.vibes.arcade: ps2look.Post with listen/familiar's settings (bloom .75, thr .6, trails .35, 6 bits) and
    their `sa` grade (listen_video.GRADES['sa']: San Andreas' warm haze, the page's one look since 2026-12-17)."""
    def __init__(self, plan, sp, seed, song_dir=None):
        sys.path.insert(0, HERE); import ps2look
        self.pl, self.L = plan, ps2look; self.text = sp.get('credit_text', '')
        self.post = ps2look.Post(bloom=0.75, thr=0.6, trails=0.35, bits=6, sat=1.1, contrast=1.05, haze=((255, 190, 120), 0.10))

    def __call__(self, big, i):
        small = self.post(sample(big, *SMALL['ps2']))
        return credit(self.L.to_screen(small, W, H), self.text)


BAYER4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32)) / 16.0 if np is not None else None


class Vhs:
    """nostalgia.hub.vhs: the `memory` videos' PS2 finish (nostalgia.html's ps2 shader, in numpy) and camcorder stamp,
    then a light tape pass."""
    def __init__(self, plan, sp, seed, song_dir=None):
        self.pl = plan; self.text = sp.get('credit_text', ''); r = random.Random(seed * 31 + 7)
        self.date = r.choice(DATES); m = r.randrange(18 * 60 + 40, 20 * 60 + 5); self.clock = []   # dusk: 6:40 to 8:05 PM, a few minutes on at every world
        for _ in plan['scenes']: self.clock.append(m); m += r.randrange(3, 19)
        w, h = SMALL['vhs']; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        self.th = BAYER4[yy.astype(int) % 4, xx.astype(int) % 4][..., None]
        d2 = ((xx + .5) / w - .5) ** 2 + ((yy + .5) / h - .5) ** 2; self.vig = (1 - .35 * d2 * 2)[..., None]
        self.r = np.random.default_rng(seed); self.fs = _font('DejaVuSansMono-Bold.ttf', 54); self.fp = _font('DejaVuSansMono-Bold.ttf', 46)
        self.bands = [s['t0'] for s in plan['scenes'][1:]]                     # the tracking rolls through as the camera lands

    def stamp(self, t):
        k = max(i for i, s in enumerate(self.pl['scenes']) if s['t0'] <= t + 1e-6); m = self.clock[k]
        return '%d:%02d PM' % ((m // 60 - 1) % 12 + 1, m % 60)

    def tape(self, a, t, i):
        ycc = cv2.cvtColor(a, cv2.COLOR_RGB2YCrCb).astype(np.float32)
        for c in (1, 2):                                                       # colour smears to the right of every edge
            ch = cv2.blur(ycc[..., c], (13, 1)); ycc[..., c] = np.roll(ch, 4, axis=1) * .92 + 128 * .08
        out = cv2.cvtColor(np.clip(ycc, 0, 255).astype(np.uint8), cv2.COLOR_YCrCb2RGB)
        jit = (self.r.random(H) < .04) * self.r.integers(-2, 3, H)            # a few lines a frame slip a pixel or two
        for y in np.nonzero(jit)[0]: out[y] = np.roll(out[y], int(jit[y]), axis=0)
        n = 26 + int(6 * self.r.random())                                     # the head-switching tear along the bottom
        for y in range(H - n, H): out[y] = np.roll(out[y], int((y - H + n) * .9 + self.r.integers(-3, 4)), axis=0)
        for b in self.bands:                                                  # a tracking band rolling down for 0.4 s
            u = (t - b + .12) / .4
            if 0 <= u < 1:
                yc = int(-120 + u * (H + 240)); y0, y1 = max(0, yc - 60), min(H, yc + 60)
                if y1 > y0:
                    seg = out[y0:y1].astype(np.int16)
                    for y in range(y1 - y0): seg[y] = np.roll(seg[y], int(18 * np.sin(y * .31 + i)), axis=0)
                    seg += (self.r.random((y1 - y0, W, 1)) < .05) * 150
                    out[y0:y1] = np.clip(seg, 0, 255).astype(np.uint8)
        noise = self.r.normal(0, 4, (H // 2, W // 2, 1)).astype(np.float32)
        return np.clip(out + cv2.resize(noise, (W, H))[..., None], 0, 255).astype(np.uint8)

    def __call__(self, big, i):
        t = i / FPS; c = sample(big, *SMALL['vhs']).astype(np.float32) / 255
        c = np.floor((c + (self.th - .5) / 31) * 31 + .5) / 31 * self.vig         # nostalgia.html: 5 bits a channel through the 4x4 dither
        a = np.repeat(np.repeat(np.clip(c * 255, 0, 255).astype(np.uint8), 3, 0), 3, 1)
        a = self.tape(a, t, i)
        im = Image.fromarray(a); d = ImageDraw.Draw(im)
        for dx, dy, col in ((3, 3, (0, 0, 0)), (0, 0, (244, 240, 224))):      # the camcorder stamp, as the memory videos set it
            d.multiline_text((84 + dx, 1468 + dy), self.stamp(t) + '\n' + self.date, font=self.fs, fill=col, spacing=6)
            if (t % 1.2) < .8: d.text((W - 84 + dx, 1530 + dy), '\u25b6 PLAY', font=self.fp, fill=col, anchor='ra')
        return credit(np.asarray(im), self.text, y=1384)


class Glitch:
    """glitch.archive.exe: clean holds, a datamosh through every stunt, the key frame back on the downbeat."""
    def __init__(self, plan, sp, seed, song_dir=None):
        sys.path.insert(0, HERE); import glitch_video as GV
        self.G, self.pl, self.text = GV, plan, sp.get('credit_text', ''); self.acc = self.prev_g = self.clean = None
        self.fx = SimpleNamespace(snare=np.ones(10 ** 5), bass=np.ones(10 ** 5), kick=np.ones(10 ** 5), accent='blocks')

    def __call__(self, big, i, still=False):
        G = self.G; t = i / FPS; h = heat(self.pl, t); land = landing(self.pl, t, .1)
        cur = big[..., ::-1].astype(np.uint8)                                  # glitch_video works in BGR
        g = G.qgray(cur); half = cv2.resize(cur, (G.HW, G.HH), interpolation=cv2.INTER_AREA).astype(np.float32)
        if h > 0 and not still:
            if self.acc is None: self.acc = self.clean if self.clean is not None else half.copy()   # the key frame is lost: the last clean picture stays
            fl = G.block_flow(self.prev_g, g) if self.prev_g is not None else np.zeros((G.HH, G.HW, 2), np.float32)
            m = float(np.median(np.hypot(fl[..., 0], fl[..., 1])))
            fl *= min(6.0, max(1.8, 1.8 / max(m, 1e-3)))                       # a slow stretch of the flight still drags
            seep = np.clip(np.hypot(fl[..., 0], fl[..., 1]) / 12.0, 0.0, 0.08)[..., None] + 0.006
            self.acc = G.push(self.acc, fl) * (1 - seep) + half * seep
            f = cv2.resize(self.acc, (W, H))
        else:
            self.acc = None; self.clean = half; f = cur.astype(np.float32)
            if still and h > 0:                                                # a snapshot has no frames before it: blocks stand in for the mosh
                f = G.Video.accent_fx(self.fx, f, i + 7)
        if h > .55:                                                            # the peak of the throw: the bright part melts down the frame
            s = G.Video.sort(SimpleNamespace(snare=np.full(i + 1, h), bass=np.full(i + 1, .6)), f, i)
            f = f * .45 + s * .55
        if land is not None:                                                   # the key frame lands on the beat, broken for three frames
            f = G.Video.accent_fx(self.fx, f, i); sh = int(16 * (1 - land / .1)) + 4
            f[..., 2] = np.roll(f[..., 2], sh, axis=1); f[..., 0] = np.roll(f[..., 0], -sh, axis=1)
        self.prev_g = g
        return credit(np.clip(f[..., ::-1], 0, 255).astype(np.uint8), self.text)


class _Take:
    def __init__(self): self.cur = None
    def frame(self, i):
        return cv2.resize(self.cur, (240, 180), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


class Ascii:
    """ascii.terminal.dreams: page.py's layout around the flight in letters (flight.py), the credit on the status line."""
    def __init__(self, plan, sp, seed, song_dir):
        sys.path.insert(0, os.path.join(HERE, 'coverviz')); sys.path.insert(0, HERE)
        import page, flight
        self.take = _Take(); flight.take = self.take; self.text = sp.get('credit_text', '')
        self.v = page.Video(flight, song_dir, seed, plan['start'], plan['start'] + plan['dur'], handle='@ascii.terminal.dreams')
        self.f = _font('DejaVuSansMono-Bold.ttf', 26)

    def __call__(self, big, i):
        self.take.cur = big[:960]
        a = self.v.frame(min(i, self.v.n - 1))
        im = Image.fromarray(a); d = ImageDraw.Draw(im); y = 1110
        d.rectangle([520, y - 4, W - 30, y + 34], fill=(0, 0, 0))
        d.text((W - 40, y), self.text, font=self.f, fill=(150, 200, 240), anchor='ra')
        return np.asarray(im)


MAKERS = {'ps2': Ps2, 'vhs': Vhs, 'glitch': Glitch, 'ascii': Ascii}


def finisher(look, plan, sp, seed, song_dir):
    return MAKERS[look](plan, sp, seed, song_dir)


def finish(look, src, out, plan, sp, seed, song_dir):
    """src (the page's silent render) -> out (silent), every frame through the look."""
    fin = finisher(look, plan, sp, seed, song_dir)
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    i, n = 0, W * H * 3
    while True:
        buf = dec.stdout.read(n)
        if len(buf) < n: break
        enc.stdin.write(np.ascontiguousarray(fin(np.frombuffer(buf, np.uint8).reshape(H, W, 3), i)).tobytes()); i += 1
        if i % 90 == 0: print('look', look, i, flush=True)
    dec.stdout.close(); dec.wait(); enc.stdin.close(); enc.wait()
    if enc.returncode or not i: sys.exit('the %s pass failed after %d frames' % (look, i))
    return i


def finish_stills(look, files, times, plan, sp, seed, song_dir):
    """The look on snapshots (in place). Trails and the mosh need the frames before, which a snapshot has not: the PS2
    trails are left out and a stunt's mosh is stood in for by moved blocks; the CI samples show the real thing."""
    fin = finisher(look, plan, sp, seed, song_dir)
    for f, t in zip(files, times):
        with Image.open(f) as im: big = np.asarray(im.convert('RGB'))
        i = int(round(t * FPS))
        if look == 'ps2': fin.post.reset()
        a = fin(big, i, still=True) if look == 'glitch' else fin(big, i)
        Image.fromarray(a).save(f)
