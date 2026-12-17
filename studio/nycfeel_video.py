#!/usr/bin/env python3
"""How New York must feel: a montage of warm low-poly 3D postcards of the city, cut on bars (style `nycfeel`).

    python studio/nycfeel_video.py SONG_DIR SEED OUT.mp4          (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/nycfeel_video.py SONG_DIR SEED SHEET.png --frames 0,90,200

After a reel Dylan sent on 2026-12-16 for @nyc.daily.aesthetic (@alex_animate, "How Kraków must feel like...", 22.5K
likes, 10.4K sends, 2,978 saves): six stylised 3D scenes of one city, each a postcard moment of a young couple seen from
behind or in profile (the riverbank at sunset, the castle lit at night, the market square, street food, a cellar club,
the dragon statue), every scene full of people and life, golden-hour and night light, the city's real landmarks, one
yellow pixel-font line in the upper third over every scene, a slow camera drift, music. Ours is New York, its boroughs
and its subway, all our own 3D (studio/planet/nyc.py, Cycles): no AI video, no stock footage, no brands or signs, no
real people; landmarks only as architecture. The same couple (two fixed looks) is in every scene.

Knobs (studio/knobs.py): borough (the subject: brooklyn, manhattan, queens, bronx, staten, subway, mixed), time (sunset,
night, snow, fall), line (the overlay, one of the lines for that borough and time).
Exits 3 (no video) where Blender's Python module is missing.
"""
import importlib.util, json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
LW, LH = int(os.environ.get('CQ_NYC_W', '270')), int(os.environ.get('CQ_NYC_H', '480'))   # PS2-sized: drawn at 270 x 480, blown up 4x with hard pixels
HOLD = 2                           # each picture is held for two frames (15 a second)
SHOT_SEC = 2.6                     # each scene holds at least this long (whole bars)
MAX_SEC = 20.0
FONT = os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf')   # fonts/LICENSE-DejaVu.txt; drawn at 12 px without smoothing and blown up: a pixel font

# The scenes studio/planet/nyc.py builds: (boroughs, times it works in, shot). tests/test_nycfeel.py checks this table
# against the @scene lines in nyc.py.
SCENES = {
    'bridge':   (('brooklyn', 'manhattan', 'mixed'), ('sunset', 'night', 'snow', 'fall'), 'walk'),
    'stoop':    (('brooklyn', 'bronx', 'staten', 'mixed'), ('sunset', 'night', 'snow', 'fall'), 'stoop'),
    'rooftop':  (('brooklyn', 'queens', 'staten', 'mixed'), ('sunset', 'night', 'snow', 'fall'), 'roof'),
    'coney':    (('brooklyn', 'mixed'), ('sunset', 'night', 'fall'), 'wheel'),
    'park':     (('manhattan', 'mixed'), ('sunset', 'night', 'snow', 'fall'), 'pond'),
    'times':    (('manhattan', 'mixed'), ('night', 'snow', 'sunset'), 'square'),
    'pizza':    (('manhattan', 'brooklyn', 'bronx', 'queens', 'staten', 'mixed'), ('sunset', 'night', 'snow', 'fall'), 'counter'),
    'bodega':   (('brooklyn', 'bronx', 'queens', 'manhattan', 'staten', 'mixed'), ('sunset', 'night', 'snow', 'fall'), 'corner'),
    'seven':    (('queens', 'bronx', 'subway', 'mixed'), ('sunset', 'night', 'snow', 'fall'), 'under'),
    'ferry':    (('staten', 'manhattan', 'mixed'), ('sunset', 'night', 'snow', 'fall'), 'deck'),
    'subway':   (('subway', 'manhattan', 'brooklyn', 'queens', 'bronx', 'mixed'), ('night', 'snow', 'sunset', 'fall'), 'car'),
    'platform': (('subway', 'manhattan', 'brooklyn', 'queens', 'bronx', 'mixed'), ('night', 'snow', 'sunset', 'fall'), 'arrive'),
    'block':    (('bronx', 'brooklyn', 'staten', 'mixed'), ('sunset', 'night', 'fall'), 'party'),
}
# the order a montage goes in: the big establishing views first, the close and the indoor ones in the middle
ORDER = ['bridge', 'ferry', 'rooftop', 'park', 'times', 'coney', 'stoop', 'seven', 'block', 'bodega', 'pizza', 'platform', 'subway']
BOROUGHS = ('brooklyn', 'manhattan', 'queens', 'bronx', 'staten', 'subway', 'mixed')
TIMES = ('sunset', 'night', 'snow', 'fall')
# the line over every scene (our own; the trend's wording, "must feel like", kept as people write it)
LINES = {
    'brooklyn': ['how brooklyn must feel like...', 'how brooklyn feels at golden hour...'],
    'manhattan': ['how manhattan must feel like...', 'how new york must feel like...'],
    'queens': ['how queens must feel like...'],
    'bronx': ['how the bronx must feel like...'],
    'staten': ['how staten island must feel like...'],
    'subway': ['how the subway must feel at 2am...', 'how the subway must feel like...'],
    'mixed': ['how new york must feel like...', 'how nyc must feel like...'],
}
TIME_LINES = {'fall': ['how new york feels in the fall...'], 'snow': ['how new york must feel in the snow...'],
              'night': ['how new york must feel at night...'], 'sunset': []}
GRADES = {'sunset': dict(warm=1.10, sat=1.22, gain=1.10, bloom=0.45), 'night': dict(warm=1.04, sat=1.25, gain=1.3, bloom=1.1),
          'snow': dict(warm=1.0, sat=1.08, gain=1.3, bloom=0.5), 'fall': dict(warm=1.08, sat=1.2, gain=1.08, bloom=0.25)}


def lines_for(borough, time):
    out = list(LINES[borough])
    if borough in ('mixed', 'manhattan'): out += TIME_LINES[time]
    if borough == 'subway' and time != 'night': out = [l for l in out if '2am' not in l]
    return out


# 2026-12-16 review (docs/brain/reviews/2026-12-16-nycfeel.md): built, but not up to the bar yet: kept out of the picker
OFF = {'stoop', 'park', 'coney', 'pizza'}


def scenes_for(borough, time):
    return [s for s in ORDER if s not in OFF and borough in SCENES[s][0] and time in SCENES[s][1]]


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.seed = seed
        r = random.Random(seed)
        self.borough = K.pick('borough', list(BOROUGHS), r)
        self.time = K.pick('time', list(TIMES), r, weights=[3, 3, 1, 2])
        if self.borough == 'subway' and self.time == 'sunset' and 'time' not in K.FORCED: self.time = 'night'
        self.line = K.pick('line', lines_for(self.borough, self.time), r)
        if self.line not in lines_for(self.borough, self.time): self.line = lines_for(self.borough, self.time)[0]
        self.song = json.load(open(os.path.join(song_dir, 'song.json')))
        spb = 60.0 / self.song['tempo']; bar = 4 * spb; self.bar = bar
        b0 = math.ceil(audio.beat_of_time(self.song, t0) / 4 - 1e-6) * 4; t0 = audio.time_of_beat(self.song, b0)
        per = max(1, math.ceil(SHOT_SEC / bar - 1e-6))                            # bars a scene
        pool = scenes_for(self.borough, self.time)
        n = max(4, min(6, len(pool), int(MAX_SEC // (per * bar))))
        # keep the first (establishing) scene, the rest drawn from the pool in the montage's order
        pick = [pool[0]] + sorted(r.sample(pool[1:], min(n - 1, len(pool) - 1)), key=ORDER.index)
        if os.environ.get('CQ_NYC_SCENES'): pick = os.environ['CQ_NYC_SCENES'].split(','); n = len(pick)     # a sample with chosen scenes
        while len(pick) < n: pick.append(pick[len(pick) % len(pool)])          # a short pool shows a scene twice (another moment of it)
        self.shots = []
        tb = lambda b: audio.time_of_beat(self.song, b0 + 4 * b) - t0
        for k, sc in enumerate(pick):
            self.shots.append(dict(scene=sc, shot=SCENES[sc][2], t0=tb(k * per), t1=tb((k + 1) * per), bars=per))
        end_t = t0 + tb(n * per)
        self.t0, self.t1 = t0, end_t
        dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', os.path.join(song_dir, 'master.ogg')], capture_output=True, text=True).stdout.strip() or 0)
        if dur and end_t > dur - 0.2: print('not rendered: the song ends before the montage does'); sys.exit(3)
        a = audio.load(self.slug, t0, end_t); self.a = a
        self.n = a['n'] // HOLD * HOLD
        self.shots[-1]['t1'] = max(self.shots[-1]['t1'], self.n / FPS + 0.1)
        self.beats_t = [(f / FPS) for _b, f in a['beats']]
        self.kick = audio.hits(a['kicks'], self.n, 7.0)
        self.caption = self.line
        self._tmp = None; self._sheet = None
        self.overlay = self._overlay()

    # ---- the line, in a pixel font
    def _overlay(self):
        """The line, big, as a pixel font: DejaVu Sans Mono Bold rasterised at 12 px with no smoothing, thickened by
        one pixel, blown up with hard edges; broken into two lines where one would not fit big; yellow with a dark
        drop shadow and outline. RGBA, full size."""
        f = ImageFont.truetype(FONT, 12)
        words = self.line.split(); rows = [self.line]
        if len(self.line) > 20:                                    # two balanced rows
            best = None
            for k in range(1, len(words)):
                a_, b_ = ' '.join(words[:k]), ' '.join(words[k:]); m = max(len(a_), len(b_))
                if best is None or m < best[0]: best = (m, [a_, b_])
            rows = best[1]
        smalls = []
        for row in rows:
            adv = [int(round(f.getlength(c))) for c in row]
            sm = Image.new('L', (sum(adv) + 6, 18), 0); d = ImageDraw.Draw(sm); d.fontmode = '1'; x = 1
            for c, a in zip(row, adv): d.text((x, 1), c, font=f, fill=255); x += a
            box = sm.getbbox(); smalls.append(sm.crop((box[0], 0, box[2], 18)) if box else sm)
        wmax = max(s_.width for s_ in smalls)
        scale = max(3, min(8, int(960 // wmax))); self.px = scale
        L = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        lh = 15 * scale; y0 = int(0.205 * H) - (lh * len(rows)) // 2; boxes = []
        for k, sm in enumerate(smalls):
            big = sm.resize((sm.width * scale, sm.height * scale), Image.NEAREST)
            x0 = (W - big.width) // 2; y = y0 + k * lh
            edge = big.filter(ImageFilter.MaxFilter(2 * (scale // 2) + 1))
            L.paste(Image.new('RGBA', big.size, (30, 18, 4, 255)), (x0 + scale, y + scale), edge)    # shadow
            L.paste(Image.new('RGBA', big.size, (30, 18, 4, 255)), (x0, y), edge)                    # outline
            L.paste(Image.new('RGBA', big.size, (255, 236, 70, 255)), (x0, y), big)
            boxes.append((x0, y, x0 + big.width + scale, y + big.height + scale))
        self.text_box = (min(b[0] for b in boxes), boxes[0][1], max(b[2] for b in boxes), boxes[-1][3])
        return L

    # ---- Blender
    def plan(self, frames):
        return dict(w=LW, h=LH, seed=self.seed, samples=int(os.environ.get('CQ_NYC_SAMPLES', '6')), time=self.time,
                    segments=[dict(scene=s['scene'], shot=s['shot'], t0=s['t0'], t1=s['t1']) for s in self.shots],
                    beats=self.beats_t, frames=[dict(i=i, t=i / FPS, kick=float(self.kick[min(i, self.n - 1)])) for i in frames])

    def blender(self, frames):
        if importlib.util.find_spec('bpy') is None: print('not rendered: no bpy (Blender as a Python module) on this host'); sys.exit(3)
        self._tmp = tempfile.mkdtemp(prefix='nycfeel_')
        json.dump(self.plan(frames), open(os.path.join(self._tmp, 'plan.json'), 'w'))
        log = open(os.path.join(self._tmp, 'blender.log'), 'w')
        p = subprocess.run([sys.executable, os.path.join(HERE, 'planet', 'nyc.py'), os.path.join(self._tmp, 'plan.json'), self._tmp], stdout=log, stderr=subprocess.STDOUT)
        if p.returncode: print(open(os.path.join(self._tmp, 'blender.log')).read()[-2000:]); sys.exit('nycfeel: Blender failed')

    def picture(self, i):
        k = i // HOLD * HOLD if not self._sheet else i
        if getattr(self, '_last', (None,))[0] != k:
            p = os.path.join(self._tmp, 'f%05d.png' % k); im = Image.open(p).convert('RGB')
            if not self._sheet: os.remove(p)
            g = GRADES[self.time]
            a = np.asarray(im, np.float32) / 255.0
            hi = np.clip(a - 0.45, 0, 1) * 1.6                                   # bloom: additive halos round every lamp, sign and window
            u8 = Image.fromarray((np.clip(hi, 0, 1) * 255).astype(np.uint8))
            glow = np.asarray(u8.filter(ImageFilter.GaussianBlur(LW / 60)), np.float32) / 255.0
            glow2 = np.asarray(u8.filter(ImageFilter.GaussianBlur(LW / 18)), np.float32) / 255.0
            a = a * g['gain'] + g['bloom'] * (0.7 * glow + 0.9 * glow2)
            grey = a.mean(-1, keepdims=True); a = grey + (a - grey) * g['sat']
            a[..., 0] *= g['warm']; a[..., 2] /= g['warm']
            a = a / (1 + 0.25 * a)
            a = np.clip(a * 1.25, 0, 1)
            # the PS2's 15-bit colour: 32 levels a channel, with its 4x4 ordered dither
            if not hasattr(self, '_bayer'):
                b4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16.0 - 0.5
                self._bayer = np.tile(b4, (a.shape[0] // 4 + 1, a.shape[1] // 4 + 1))[:a.shape[0], :a.shape[1], None]
            a = np.floor(a * 31 + 0.5 + self._bayer * 0.9) / 31
            im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
            big = im.resize((W, H), Image.NEAREST)
            self._last = (k, big)
        return self._last[1]

    def frame(self, i):
        img = self.picture(i).copy()
        arr = np.asarray(img, np.float32)
        if not hasattr(self, '_vig'):
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            r2 = ((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H / 2) / (H * 0.72)) ** 2; self._vig = (1 - 0.32 * np.clip(r2, 0, 1) ** 1.4)[..., None]
        k = self.shot_at(i / FPS); s = self.shots[k]; u = i / FPS - s['t0']
        dip = max(0.0, 1 - u / 0.12) * 0.35 if k > 0 else 0.0                 # a quick dip on each cut
        img = Image.fromarray(np.clip(arr * self._vig * (1 - dip), 0, 255).astype(np.uint8))
        img.paste(self.overlay, (0, 0), self.overlay)
        return np.asarray(img)

    def shot_at(self, t):
        return max([k for k, s in enumerate(self.shots) if s['t0'] <= t + 1e-6], default=0)

    # ---- out
    def render(self, out):
        if '--frames' in sys.argv:
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; self._sheet = fs
            self.blender(sorted(set(fs)))
            ims = [Image.fromarray(self.frame(f)).resize((360, 640), Image.LANCZOS) for f in fs]
            if os.environ.get('CQ_FULL'):
                for f in fs: Image.fromarray(self.frame(f)).save(out[:-4] + '_f%d.png' % f)
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); shutil.rmtree(self._tmp, ignore_errors=True)
            print('sheet', out, K.record()['knobs'], self.n, 'frames; cuts', [(s['scene'], round(s['t0'], 2)) for s in self.shots]); return
        self.blender(list(range(0, self.n, HOLD)))
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-tune', 'grain', '-crf', os.environ.get('CQ_CRF', '15'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '18M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '36M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait(); shutil.rmtree(self._tmp, ignore_errors=True)
        aud = out[:-4] + '.m4a'
        audio.audio_clip(self.slug, self.t0, self.t0 + self.n / FPS, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['plan'] = dict(caption=self.caption, scenes=[dict(scene=s['scene'], t=round(s['t0'], 3)) for s in self.shots])
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 50.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
