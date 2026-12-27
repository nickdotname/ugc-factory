"""What the pixel scenes of @8bit.tests share (studio/oddscene_video.py, studio/roomtest_video.py): the canvas, the page's own
5 x 7 letters, outlined sprites, the song's beats, and the render. numpy and Pillow only, so a scene can be looked at anywhere.

A scene is drawn at 360 x 640 and shown at three times the size, like `oddone`. Its class has draw(im, d, i) for the picture of
frame i; everything it moves goes by self.beat(i), beats since the first downbeat, and a video is whole four-beat bars, so the
last frame runs into the first."""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); STUDIO = os.path.dirname(HERE)
sys.path[:0] = [p for p in (os.path.join(STUDIO, 'mathviz'), STUDIO) if p not in sys.path]
from pixel import G

W, H, FPS, UP = 1080, 1920, 30, 3
LW, LH = W // UP, H // UP
INK, PAPER = (24, 18, 32), (250, 246, 236)
LETTERS = 'ABCDEFGHIJ'


# ---- colour
def mix(a, b, t): return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))
def dark(c, t=.3): return mix(c, (20, 10, 40), t)
def light(c, t=.35): return mix(c, (255, 250, 235), t)


# ---- letters
def width(s, sc): return (len(s) * 6 - 1) * sc


def text(im, s, x, y, sc, col, align='c', edge=None, drop=None):
    """One line in the page's letters, (x, y) its top centre / left / right. edge: an outline in that colour; drop: the outline's own shadow under it."""
    s = s.upper(); w = width(s, sc); e = 0 if not edge else max(1, sc - 1); p = e + 1; a = np.zeros((7 * sc + 2 * p, w + 2 * p), bool); x0 = int(x - w / 2) if align == 'c' else int(x - w) if align == 'r' else int(x)
    for j, ch in enumerate(s):
        for k, v in enumerate(G.get(ch, G[' '])):
            if v == '#': u, q = p + (k // 5) * sc, p + (j * 6 + k % 5) * sc; a[u:u + sc, q:q + sc] = True
    at = (x0 - p, int(y) - p); m = lambda q: Image.fromarray((q * 255).astype(np.uint8))
    if edge:
        o = a.copy()
        for _ in range(e): q = np.pad(o, 1); o = q[1:-1, 1:-1] | q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:] | q[:-2, :-2] | q[2:, 2:] | q[:-2, 2:] | q[2:, :-2]
        if drop: im.paste(drop, (at[0], at[1] + sc), m(o))
        im.paste(edge, at, m(o))
    im.paste(col, at, m(a)); return w


def title(im, claim, y, col=PAPER, edge=INK, sc=3, sub=None, subcol=None, drop=None):
    for q, l in enumerate(claim): text(im, l, LW // 2, y + (9 * sc + 2) * q, sc, col, edge=edge, drop=drop or edge)
    if sub: text(im, sub, LW // 2, y + (9 * sc + 2) * len(claim) + 1, 1, subcol or col, edge=edge)


# ---- sprites: drawn once, blitted often
def sheet(w, h):
    s = Image.new('RGBA', (w, h), (0, 0, 0, 0)); return s, ImageDraw.Draw(s)


def outline(s, col=INK):
    """The sprite with a one-pixel line round everything drawn in it."""
    a = np.array(s); on = a[..., 3] > 0; p = np.pad(on, 1); near = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    a[near & ~on] = (*col, 255); return Image.fromarray(a)


def put(im, s, x, y): im.paste(s, (int(round(x)), int(round(y))), s)


def shade(s, col, box, fn):
    """fn(draw) painted in col, but only where the sprite already has paint: light and shadow that stay inside a shape."""
    m = Image.new('L', s.size, 0); fn(ImageDraw.Draw(m)); a = np.array(s); k = (np.array(m) > 0) & (a[..., 3] > 0)
    a[k, :3] = col; return Image.fromarray(a)


def ease(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


# ---- the song
class Song:
    """A stretch of whole bars, from a downbeat of the song's measured beats (song.json beat_times, else tempo and offset)."""

    def __init__(self, song_dir, t0, t1, longest=16.0, least=9.0):
        self.dir = song_dir; self.slug = os.path.basename(os.path.normpath(song_dir)); s = self.song = json.load(open(os.path.join(song_dir, 'song.json')))
        g = s.get('beat_times'); spb = 60 / s['tempo']; self.g = np.asarray(g, float) if g and len(g) > 2 else s['offset_sec'] + spb * np.arange(0, 4000)
        self.m = 1
        while spb * self.m < .4: self.m *= 2                                    # a move every 0.4 s at the fastest: a quick song goes by twos
        b0 = int(math.ceil(self._beat(t0) / (4 * self.m) - 1e-6)) * 4 * self.m; bars = 0; last = min(t1, self._time(b0) + longest)
        while self._time(b0 + 4 * self.m * (bars + 1)) <= last + 1e-6: bars += 1
        if bars < 2 or self._time(b0 + 4 * self.m * bars) - self._time(b0) < least: print('not rendered: %d bars are too short' % bars); sys.exit(3)
        self.b0, self.bars, self.beats = b0, bars, 4 * bars; self.t0 = self._time(b0); self.n = int(round((self._time(b0 + 4 * self.m * bars) - self.t0) * FPS)); self.t1 = self.t0 + self.n / FPS
        self.title = s.get('title', self.slug); self.at = [((self._time(b0 + k * self.m) - self.t0) * FPS) for k in range(self.beats + 1)]

    def _time(self, b):
        g = self.g; k = int(b)
        return float(g[k]) if k < len(g) else float(g[-1] + (b - len(g) + 1) * 60 / self.song['tempo'])

    def _beat(self, t): return float(np.interp(t, self.g, np.arange(len(self.g))))

    def beat(self, i):
        """Beats since the first downbeat at frame i (a frame past the end is the start again)."""
        return float(np.interp(i % self.n, self.at, np.arange(self.beats + 1))) + 1e-6


def loudness(song, stem, n):
    """0..1 a frame: how loud a stem is (Drums, Bass, Vocals, Other)."""
    p = os.path.join(song.dir, 'stems', stem + '.ogg'); off = float(song.song.get('stems_start_sec') or 0)
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-ss', '%.3f' % max(0, song.t0 - off), '-t', '%.3f' % (n / FPS + .1), '-i', p, '-ac', '1', '-ar', '12000', '-f', 'f32le', '-'], capture_output=True).stdout
    y = np.frombuffer(raw, np.float32); h = 12000 // FPS; y = np.pad(y, (0, max(0, n * h - len(y))))[:n * h].reshape(n, h); r = np.sqrt((y ** 2).mean(1))
    return np.clip(r / (np.percentile(r, 97) + 1e-6), 0, 1.1) if r.max() > 1e-3 else np.zeros(n)


# ---- the video
class Scene:
    credit = ''

    def beat(self, i): return self.song.beat(i)

    def small(self, i):
        im = Image.new('RGB', (LW, LH)); self.draw(im, ImageDraw.Draw(im), i); return im

    def frame(self, i): return np.array(self.small(i % self.n).resize((W, H), Image.NEAREST))

    def small_credit(self, im, y, col, edge=None):
        """The page's small credit (studio/credit.py empties self.credit where it should not show)."""
        if self.credit: text(im, self.credit, LW // 2, y, 1, col, edge=edge)


def write(self, song, out, record, plan):
    """The finished video, or with --frames a sheet of stills: self has n and frame(i)."""
    if '--frames' in sys.argv:
        fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; s = Image.new('RGB', (540 * len(fs), 960))
        for j, f in enumerate(fs): s.paste(Image.fromarray(self.frame(min(f, self.n - 1))).resize((540, 960), Image.LANCZOS), (540 * j, 0))
        s.save(out); print('sheet', out, record()['knobs'], self.n, 'frames', plan); return
    tmp = out[:-4] + '.part.mp4'
    p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'),
                          '-crf', os.environ.get('CQ_CRF', '18'), '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    for i in range(self.n):
        p.stdin.write(self.frame(i).tobytes())
        if i % 90 == 0: print(i, '/', self.n, flush=True)
    p.stdin.close(); p.wait(); L = self.n / FPS; aud = out[:-4] + '.m4a'
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', '%.3f' % song.t0, '-t', '%.3f' % L, '-i', os.path.join(song.dir, 'master.ogg'), '-af', 'afade=t=in:d=0.05,afade=t=out:st=%.3f:d=0.25' % (L - .25), '-c:a', 'aac', '-b:a', '192k', aud], check=True)
    r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-movflags', '+faststart', out]); os.remove(tmp); os.remove(aud)
    if r.returncode: sys.exit('mux failed')
    rec = record(); rec['plan'] = plan; json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'], plan)
