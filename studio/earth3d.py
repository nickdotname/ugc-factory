"""The ground, the light and the clock shared by earth.data.live's 3D formats (2026-12-21, Dylan: "let's see if we can make
some higher quality 3D earth data live ones"): people_video.py, under_video.py, drain_video.py.

Python reads the real numbers (studio/data/earth3d, made by scripts/build_earth3d.py: ETOPO 2022, USGS, GHS-POP), lights
the relief and writes a spec; studio/animkit/skills/terra/terra.html draws it with three.js. The light is worked out here
once a video, the way a map maker's Blender render does it: a wide low sun with real cast shadows (a horizon scan over the
height field, several suns averaged so the edges are soft) and an open sky that gets darker down in the valleys. That is
what makes relief look solid, and it costs nothing per frame."""
import json, math, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE); DATA = os.path.join(HERE, 'data', 'earth3d')
for p in (HERE, os.path.join(HERE, 'mathviz'), os.path.join(REPO, 'scripts')): sys.path.insert(0, p)
FPS = 30; OFF = 11000; TEX = 2048; GRID = 720; SIDE = 10.0        # a block is 2 * SIDE units across, whatever its size in km


def load(name):
    with open(os.path.join(DATA, name + '.json'), encoding='utf-8') as fh: return json.load(fh)


def heights(name):
    """Metres above the sea, north up."""
    import cv2, numpy as np
    z = cv2.imread(os.path.join(DATA, name + '.jp2'), cv2.IMREAD_UNCHANGED)
    if z is None: print('not rendered: no relief for %s' % name); raise SystemExit(3)
    return z.astype(np.float32) - OFF


# ------------------------------------------------------------------ light
def seen(h, az, alts):
    """How much of a light at compass bearing az (degrees) and each of the heights `alts` reaches every pixel of the height
    field h (in pixels): 0 in shadow, 1 lit. The field is turned so the light comes from the left, then one pass across it
    carries the shadow line along."""
    import cv2, numpy as np
    n = h.shape[0]; m = int(n * 1.4143) + 4; R = cv2.getRotationMatrix2D((n / 2 - .5, n / 2 - .5), 90 - az + 180, 1); R[:, 2] += (m - n) / 2       # the bearing az ends up on the left
    r = cv2.warpAffine(h, R, (m, m), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).T.copy(); out = []
    for alt in alts:
        t = math.tan(math.radians(alt)); lit = np.empty_like(r); line = r[0].copy(); soft = .6 + .8 * t
        for x in range(m): line -= t; lit[x] = np.clip((r[x] - line) / soft + 1, 0, 1); np.maximum(line, r[x], out=line)
        out.append(cv2.warpAffine(lit.T.copy(), R, (n, n), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP))
    return out


def bake(z, km, exag, az=312, alt=34, sky=10):
    """(sun, sky) light on relief z (metres; km a pixel) at `exag` times its height."""
    import numpy as np
    h = z * exag / 1000 / km; gy, gx = np.gradient(h); k = 1 / np.sqrt(gx * gx + gy * gy + 1); nx, ny, nz = -gx * k, gy * k, k           # east, north, up
    def dot(a, b): a, b = math.radians(a), math.radians(b); return np.maximum(0, nx * math.sin(a) * math.cos(b) + ny * math.cos(a) * math.cos(b) + nz * math.sin(b))
    sun = 0
    for a in (-9, 0, 9): hs = (alt - 5, alt, alt + 5); sun = sun + sum(v * dot(az + a, b) for v, b in zip(seen(h, az + a, hs), hs)) / 9
    amb = 0; hs = (10, 28, 50); w = (.36, .38, .26)
    for j in range(sky): a = 360 * j / sky; amb = amb + sum(v * dot(a, b) * q for v, b, q in zip(seen(h, a, hs), hs, w)) / sky
    return sun / math.sin(math.radians(alt)), amb / sum(q * math.sin(math.radians(b)) for b, q in zip(hs, w))


def ramp(x, stops):
    """Colour stops [(value, '#hex')] -> linear rgb."""
    import numpy as np
    v = [s[0] for s in stops]; c = np.array([[int(s[1][i:i + 2], 16) / 255 for i in (1, 3, 5)] for s in stops]) ** 2.2
    return np.stack([np.interp(x, v, c[:, k]) for k in range(3)], -1).astype(np.float32)


def shade(albedo, sun, amb, warm=(1.0, .93, .82), cool=(.62, .78, 1.0), key=.95, fill=.42):
    import numpy as np
    return np.clip(albedo * (sun[..., None] * np.array(warm, np.float32) * key + amb[..., None] * np.array(cool, np.float32) * fill), 0, 1) ** (1 / 2.2)


def write_rgb(path, rgb, q=92):
    import cv2, numpy as np
    cv2.imwrite(path, (np.clip(rgb, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, q])


def grid(path, z, g=GRID):
    """The height field the mesh stands on, as g x g little-endian uint16 (metres + 11000)."""
    import cv2, numpy as np
    n = z.shape[0]; at = ((np.arange(g) / (g - 1)) * n - .5).astype(np.float32); mx, my = np.meshgrid(at, at)
    b = cv2.remap(cv2.GaussianBlur(z, (0, 0), n / g / 2.2), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); np.clip(np.round(b + OFF), 0, 65535).astype('<u2').tofile(path); return b


# ------------------------------------------------------------------ clock
class Clock:
    """A stretch of song cut into `steps` equal steps, each one or two bars (at least `least` seconds): something new on
    every one. st: the step, with its fraction, of every frame."""
    def __init__(self, song_dir, t0, steps, least=2.3):
        import numpy as np, soundfile as sf, beat as audio
        self.song_dir, self.slug = song_dir, os.path.basename(os.path.normpath(song_dir))
        with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as fh: s = json.load(fh)
        spb = 60.0 / s['tempo']; self.beats = next((b for b in (2, 4, 8) if b * spb >= least), 8); nb = steps * self.beats
        dur = sf.info(os.path.join(song_dir, 'master.ogg')).duration; last = math.floor((audio.beat_of_time(s, dur) - nb - 1) / 4) * 4
        b0 = max(0, min(int(math.ceil(audio.beat_of_time(s, t0) / 4.0 - 1e-6) * 4), last)); self.ts, te = audio.time_of_beat(s, b0), audio.time_of_beat(s, b0 + nb)
        self.n = int(round((te - self.ts) * FPS)); self.st = [round((audio.beat_of_time(s, self.ts + i / FPS) - b0) / self.beats, 4) for i in range(self.n)]
        a = audio.load(self.slug, self.ts, te); self.kick = audio.hits(a['kicks'], self.n, 8.0) if len(a.get('kicks', [])) else np.zeros(self.n)
        self.credit = '\u266a %s \u2014 %s' % (s.get('title', self.slug), s.get('artist', 'Close Quarters'))

    def spec(self, seed): return dict(n=self.n, dur=round(self.n / FPS, 4), st=self.st, beats=self.beats, kick=[round(float(x), 2) for x in self.kick], credit=self.credit, seed=seed % 100000)


# ------------------------------------------------------------------ picture
def render(spec, files, clock, out, frames=None, rec=None):
    """Draw the spec with terra.html and lay the song under it; frames: a contact sheet of those frames instead."""
    tmp = tempfile.mkdtemp(prefix='terra-'); vid = os.path.join(tmp, 'v.mp4'); sj = os.path.join(tmp, 'v.json')
    with open(sj, 'w', encoding='utf-8') as fh: json.dump(dict(spec=spec, files=files, dur=spec['dur'], out=vid), fh)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    cmd = [sys.executable, os.path.join(HERE, 'animkit', 'skills', 'terra', 'build_terra.py'), sj]
    if frames:
        r = subprocess.run(cmd + ['--snap', ','.join('%.4f' % (min(f, spec['n'] - 1) / FPS) for f in frames)], env=env, capture_output=True, text=True)
        import glob; from PIL import Image
        shots = sorted(glob.glob(os.path.join(tmp, '*.snaps', '*.png')))
        if not shots: sys.exit('snap failed:\n' + r.stdout[-2500:] + r.stderr[-2500:])
        size = (1080, 1920) if len(shots) == 1 else (540, 960); sheet = Image.new('RGB', (size[0] * len(shots), size[1]))
        for j, p in enumerate(shots): sheet.paste(Image.open(p).convert('RGB').resize(size, Image.LANCZOS), (size[0] * j, 0))
        sheet.save(out); shutil.rmtree(tmp, ignore_errors=True); print('sheet', out); return
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('3D render failed:\n' + r.stdout[-2500:] + r.stderr[-2500:])
    d = spec['dur']
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-ss', '%.4f' % clock.ts, '-t', '%.4f' % d, '-i', os.path.join(clock.song_dir, 'master.ogg'), '-map', '0:v', '-map', '1:a',
                        '-af', 'afade=t=in:d=0.02,afade=t=out:st=%.3f:d=0.35' % (d - 0.35), '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                        '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
    with open(out[:-4] + '.json', 'w', encoding='utf-8') as fh: json.dump(rec or {}, fh, ensure_ascii=False)
    print('done', out, (rec or {}).get('knobs'))


def cli(plan):
    """plan(song_dir, seed, t0, work folder) -> (spec, files, clock, plan record)."""
    import knobs as K
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; w = os.environ.get('CQ_WINDOW'); work = tempfile.mkdtemp(prefix='terra-data-')
    try:
        spec, files, clock, info = plan(song_dir, seed, float(w.split(',')[0]) if w else 23.0, work)
        fr = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')] if '--frames' in sys.argv else None
        if '--steps' in sys.argv: fr = [next((i for i, x in enumerate(clock.st) if x >= float(v)), clock.n - 1) for v in sys.argv[sys.argv.index('--steps') + 1].split(',')]      # by step, whatever the song's tempo
        if fr: print(json.dumps(info)[:1500], clock.n, 'frames', fr)
        render(spec, files, clock, out, fr, dict(K.record(), plan=dict(info, t0=round(clock.ts, 3), t1=round(clock.ts + spec['dur'], 3))))
    finally: shutil.rmtree(work, ignore_errors=True)
