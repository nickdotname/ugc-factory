#!/usr/bin/env python3
"""Choose a planet: four tiny low-poly worlds and the creatures that live on them, to a song (@what.if.town, style `planet`).

    python studio/planet_video.py SONG_DIR SEED OUT.mp4          (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/planet_video.py SONG_DIR SEED SHEET.png --frames 0,90,200

After a reel Dylan sent (2026-12-14, @miniworldsim): a retro "choose a planet" screen, then one small world up close with
its creatures. Ours, made from nothing but primitives (studio/planet/world.py, Blender Workbench on the CPU):
  0 ..       "choose a planet": four worlds in a 2 x 2, numbered 01-04, turning; their creatures hop on every beat and a
             cursor steps from world to world on the beat;
  the pick   on a beat about 3 s in the cursor stops, the other three shrink away and the camera goes to the one chosen;
  the world  "planet 0N", turning slowly, its landmark facing us as we arrive; two lines about life there come in on bars;
  the end    the last ~2.5 s: one closing line.
The picture is drawn at 360 x 640 with no smoothing, lit as a ball with a day and a night side, cut to 32 levels a
channel with an ordered dither, and scaled up three times with hard pixels: the look of a late-90s console. The sky is a
nebula and stars drawn here. Words are set in the same pixels.
Knobs (studio/knobs.py): world (the planet chosen: snow, forest, desert, lava, candy, ocean; the freshness subject), sky.
Exits 3 (no video) where Blender's Python module is missing.
"""
import importlib.util, json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
PX = 3; LW, LH = W // PX, H // PX                  # the picture is drawn at 360 x 640 and scaled up 3x with hard pixels
WORLDS = ['snow', 'forest', 'desert', 'lava', 'candy', 'ocean']
CENTRES = [(-1.42, 1.42), (1.42, 1.42), (-1.42, -1.42), (1.42, -1.42)]      # 01 02 / 03 04, in world units (planet radius 1)
GRID = (0.0, -0.49, 5.9 * LH / LW)                 # the camera on the grid: centre x, centre z, ortho scale (frame height in units)
HERO_SCALE = 3.05 * LH / LW                        # up close the planet is two thirds of the width
ORDER = [0, 1, 3, 2]                               # the cursor goes round clockwise
SKIES = {'violet': ((38, 24, 72), (96, 60, 150), (34, 60, 130)), 'teal': ((14, 34, 52), (30, 110, 120), (60, 50, 130)),
         'dusk': ((40, 22, 50), (150, 60, 96), (60, 44, 130))}
LIGHT = np.array([-0.52, -0.60, 0.61])
LINES = {                                          # two of these come in on bars, then the closing line
    'snow':   ['the igloo fits everyone.', 'nobody has been cold here in 400 years.', 'they share one blanket. it is very large.', 'it snows every night and is gone by lunch.'],
    'forest': ['every tree here has a name.', 'the mushrooms hum after dark.', 'nobody gets lost. the planet is too small.', 'the cabin has never been locked.'],
    'desert': ['it rained once. they still talk about it.', 'the tallest cactus is the mayor.', 'sunset takes all afternoon here.', 'the pyramid was there when they arrived.'],
    'lava':   ['the floor is lava. they like it that way.', 'bedtime is when the volcano yawns.', 'everyone is warm, always.', 'marshmallows are the main export.'],
    'candy':  ['the hills are gumdrops. nobody asks why.', 'it smells like a bakery, permanently.', 'the lollipops grow back by morning.', 'dentists are not allowed to land.'],
    'ocean':  ['one island each. everyone is a neighbour.', 'the lighthouse is for the fish.', 'the tide comes in on the downbeat.', 'mail arrives by wave.'],
}
CLOSING = ['room for one more.', 'they saved you a spot.', 'move-in day is whenever.', 'the door is open.']
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 - 0.5)


def smooth(u): u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1; self.seed = seed
        r = random.Random(seed)
        self.world = K.pick('world', WORLDS, r)
        self.sky = K.pick('sky', sorted(SKIES), r)
        others = [w for w in WORLDS if w != self.world]; r.shuffle(others)
        self.pick = r.randrange(4); self.worlds = others[:3]; self.worlds.insert(self.pick, self.world)
        a = audio.load(self.slug, t0, t1); self.n = n = min(a['n'], int(15.5 * FPS)); self.spb = a['spb']
        if n < 9 * FPS: print('not rendered: %.1f s is too short for the grid, the pick and three lines' % (n / FPS)); sys.exit(3)
        self.beats = sorted({int(round(f)) for _b, f in a['beats'] if 0 <= f < n}) or list(range(0, n, max(1, int(a['spb'] * FPS))))
        step = max(6, int(round(a['spb'] * FPS)))
        # the pick: the first beat 2.8 s in (the grid is the first three seconds); the fly takes 0.55 s
        self.f_pick = next((f for f in self.beats if f >= 2.8 * FPS), int(3.0 * FPS)); self.f_fly = int(0.55 * FPS); self.f_hero = self.f_pick + self.f_fly
        later = [f for f in self.beats if f > self.f_hero]
        bar = lambda k: next((f for f in later if f >= self.f_hero + k), self.f_hero + int(k))
        self.f_l1 = bar(1.1 * FPS); self.f_end = n - int(2.6 * FPS); self.f_l2 = bar((self.f_end - self.f_hero) * 0.5)
        self.f_end = next((f for f in later if f >= self.f_end), self.f_end)
        lines = r.sample(LINES[self.world], 2); self.lines = lines; self.closing = r.choice(CLOSING)
        self.caption = lines[0]
        # per frame: camera, the other worlds' size, spin, hop
        px, pz = CENTRES[self.pick]; hero = (px, pz + (345 - LH / 2) / LH * HERO_SCALE, HERO_SCALE)
        self.cam, self.others, self.spin, self.hop = [], [], [], []
        om = math.tau / (15.0 * FPS)                                            # one turn in 15 s
        for i in range(n):
            u = smooth((i - self.f_pick) / self.f_fly)
            self.cam.append([GRID[j] + (hero[j] - GRID[j]) * u for j in range(3)])
            self.others.append(1 - smooth((i - self.f_pick) / (0.6 * self.f_fly)))
            self.spin.append(-math.pi / 2 + om * (i - self.f_hero) + 0.25)       # the landmark (longitude 0) faces us just after we arrive
            j = max([k for k, f in enumerate(self.beats) if f <= i], default=-1)
            if j < 0: self.hop.append([-1.0, 0])
            else:
                uu = (i - self.beats[j]) / (0.62 * step); self.hop.append([uu if uu <= 1.15 else -1.0, j])
        song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.credit = '♪ %s — %s' % (song.get('title', self.slug).lower(), song.get('artist', 'Close Quarters').lower())
        mono = os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf')
        if not os.path.exists(mono): mono = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
        self.f_big = ImageFont.truetype(mono, 27); self.f_mid = ImageFont.truetype(mono, 19); self.f_num = ImageFont.truetype(mono, 17)
        self.f_credit = ImageFont.truetype(mono, 30)
        self._sky = self._make_sky(random.Random(seed + 5)); self._frames = {}; self._tmp = None

    # ---- the sky: a nebula and stars, in the low picture's own pixels
    def _make_sky(self, r):
        base, c1, c2 = (np.array(c, np.float32) for c in SKIES[self.sky])
        rng = np.random.default_rng(r.randrange(1 << 30))
        def cloud(scale):
            g = rng.random((LH // scale + 2, LW // scale + 2)).astype(np.float32)
            im = np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((LW, LH), Image.BICUBIC), np.float32) / 255
            return im
        a = np.clip((cloud(150) * 0.6 + cloud(60) * 0.3 + cloud(20) * 0.1 - 0.46) * 2.0, 0, 1); b = np.clip((cloud(180) * 0.6 + cloud(70) * 0.3 + cloud(24) * 0.1 - 0.52) * 2.0, 0, 1)
        sky = base[None, None] * (0.55 + 0.25 * cloud(200)[..., None]) + (c1 - base)[None, None] * a[..., None] * 0.42 + (c2 - base)[None, None] * b[..., None] * 0.36
        self.stars = [(rng.integers(0, LW), rng.integers(0, LH), rng.uniform(0.35, 1.0), rng.uniform(0, 6.28), rng.random() < 0.10) for _ in range(330)]
        return sky

    def sky_at(self, i):
        s = self._sky.copy()
        for x, y, b, ph, big in self.stars:
            v = 255 * b * (0.7 + 0.3 * math.sin(ph + i * 0.21))
            s[y, x] = np.maximum(s[y, x], v)
            if big:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if 0 <= x + dx < LW and 0 <= y + dy < LH: s[y + dy, x + dx] = np.maximum(s[y + dy, x + dx], v * 0.55)
        return s

    # ---- where a world is on the low picture
    def screen(self, k, i):
        cx, cz, sc = self.cam[i]; x, z = CENTRES[k]
        g = 1.0 if k == self.pick else self.others[i]
        return LW / 2 + (x - cx) / sc * LH, LH / 2 - (z - cz) / sc * LH, g * LH / sc     # x, y, radius in low pixels

    # ---- Blender
    def plan(self, frames=None):
        return dict(w=LW, h=LH, n=self.n, seed=self.seed, pick=self.pick, frames=frames, centres=[list(c) for c in CENTRES],
                    planets=[dict(biome=b, seed=self.seed * 13 + 7 * k + WORLDS.index(b), moons=2 if b in ('snow', 'desert') else 1 if b == 'candy' else 0) for k, b in enumerate(self.worlds)],
                    cam=self.cam, others=self.others, spin=self.spin, hop=self.hop)

    def blender(self, frames=None):
        if importlib.util.find_spec('bpy') is None: print('not rendered: no bpy (Blender as a Python module) on this host'); sys.exit(3)
        self._tmp = tempfile.mkdtemp(prefix='planet_')
        json.dump(self.plan(frames), open(os.path.join(self._tmp, 'plan.json'), 'w'))
        log = open(os.path.join(self._tmp, 'blender.log'), 'w')
        rc = subprocess.run([sys.executable, os.path.join(HERE, 'planet', 'world.py'), os.path.join(self._tmp, 'plan.json'), self._tmp], stdout=log, stderr=subprocess.STDOUT).returncode
        if rc: print(open(os.path.join(self._tmp, 'blender.log')).read()[-1500:]); sys.exit('planet: Blender failed')

    def layer(self, i):
        p = os.path.join(self._tmp, 'f%05d.png' % i)
        im = np.asarray(Image.open(p).convert('RGBA'), np.float32); os.remove(p); return im

    # ---- one frame
    def low(self, i):
        fg = self.layer(i); rgb, al = fg[..., :3], fg[..., 3:4] / 255.0
        yy, xx = np.mgrid[0:LH, 0:LW].astype(np.float32)
        shade = np.ones((LH, LW), np.float32)
        for k in range(4):                                                      # lit as a ball: a day side and a night side
            sx, sy, rad = self.screen(k, i)
            if rad < 2: continue
            nx, ny = (xx - sx) / rad, (yy - sy) / rad; d2 = nx * nx + ny * ny; near = d2 < 1.5 * 1.5
            nrm = np.sqrt(np.maximum(d2, 1.0)); nx, ny = nx / nrm, ny / nrm; nz = np.sqrt(np.maximum(0, 1 - np.minimum(d2, 1.0)))
            lit = np.clip(nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2], -1, 1)
            shade = np.where(near, 0.50 + 0.62 * np.clip(lit + 0.25, 0, 1), shade)
        lit = rgb * shade[..., None] * 1.10; grey = lit.mean(-1, keepdims=True); lit = grey + (lit - grey) * 1.32     # Workbench's studio light is pale: richer
        img = self.sky_at(i) * (1 - al) + lit * al
        img = np.clip(np.round(img / 8 + BAYER[yy.astype(int) % 4, xx.astype(int) % 4][..., None]) * 8, 0, 255)   # 32 levels a channel, ordered dither
        im = Image.fromarray(img.astype(np.uint8)); self.words(im, i)
        return im

    def text(self, im, xy, s, font, fill=(255, 255, 255), anchor='mm'):
        """Words in hard pixels: drawn with no smoothing, a black edge all round."""
        m = Image.new('1', im.size, 0); ImageDraw.Draw(m).multiline_text(xy, s, font=font, fill=1, anchor=anchor, align='center', spacing=4)
        a = np.asarray(m); edge = np.zeros_like(a)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1): edge |= np.roll(np.roll(a, dy, 0), dx, 1)
        arr = np.asarray(im).copy(); arr[edge] = (8, 6, 16); arr[a] = fill; im.paste(Image.fromarray(arr))

    def wrap(self, s, width=24):
        out, cur = [], ''
        for w in s.split():
            if len(cur) + len(w) + 1 > width and cur: out.append(cur); cur = w
            else: cur = (cur + ' ' + w).strip()
        return '\n'.join(out + [cur])

    def words(self, im, i):
        d = ImageDraw.Draw(im)
        if i < self.f_pick + self.f_fly // 2:                                   # the grid
            self.text(im, (LW / 2, 98), 'choose a planet', self.f_big)
            j = max([k for k, f in enumerate(self.beats) if f <= i], default=0); jp = max([k for k, f in enumerate(self.beats) if f <= self.f_pick], default=0)
            cur = self.pick if i >= self.f_pick else ORDER[(ORDER.index(self.pick) + (j - jp)) % 4]
            for k in range(4):
                sx, sy, rad = self.screen(k, i)
                if rad < 6: continue
                on = k == cur and (i < self.f_pick or (i // 3) % 2 == 0)
                self.text(im, (sx, sy + rad + 16), '%02d' % (k + 1), self.f_num, fill=(255, 226, 92) if on else (255, 255, 255))
                if on:                                                          # the cursor: four corner marks
                    q = int(rad + 9)
                    for ax, ay in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                        x0, y0 = int(sx + ax * q), int(sy + ay * q)
                        d.line((x0, y0, x0 - ax * 9, y0), fill=(255, 226, 92), width=2); d.line((x0, y0, x0, y0 - ay * 9), fill=(255, 226, 92), width=2)
        else:
            if i < self.f_l1: self.text(im, (LW / 2, 100), 'planet %02d' % (self.pick + 1), self.f_big)
            elif i < self.f_l2: self.text(im, (LW / 2, 104), self.wrap(self.lines[0]), self.f_mid)
            elif i < self.f_end: self.text(im, (LW / 2, 104), self.wrap(self.lines[1]), self.f_mid)
            else: self.text(im, (LW / 2, 104), self.wrap(self.closing), self.f_big if len(self.closing) <= 20 else self.f_mid, fill=(255, 226, 92))

    def frame(self, i):
        big = self.low(i).resize((W, H), Image.NEAREST)
        d = ImageDraw.Draw(big); d.text((W / 2, 1472), self.credit, font=self.f_credit, fill=(214, 214, 228), anchor='mm', stroke_width=3, stroke_fill=(8, 6, 16))
        return np.asarray(big)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            self.blender(sorted(set(fs)))
            ims = [Image.fromarray(self.frame(f)).resize((360, 640), Image.NEAREST) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); shutil.rmtree(self._tmp, ignore_errors=True)
            print('sheet', out, K.record()['knobs'], self.n, 'frames; pick', self.pick + 1, self.worlds, 'pick at', self.f_pick, 'lines', self.f_l1, self.f_l2, self.f_end); return
        self.blender()
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait(); shutil.rmtree(self._tmp, ignore_errors=True)
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t0 + self.n / FPS, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['plan'] = dict(caption=self.caption)
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
