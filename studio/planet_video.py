#!/usr/bin/env python3
"""Four tiny planets: every world visited in turn, to a song (@what.if.town, style `planet`). Since 2026-12-16 (Dylan:
"show all the planets, not just the one") the story visits all four worlds (fly, orbit, ground, home each); the notes below
describe the shots, which now repeat per world.

    python studio/planet_video.py SONG_DIR SEED OUT.mp4          (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/planet_video.py SONG_DIR SEED SHEET.png --frames 0,90,200

After a reel Dylan sent (2026-12-14, @miniworldsim), rebuilt the same day when he said the first cut had too few scenes
and nothing going on, and that the flat preview-engine 3D was nowhere near what goes viral. Now Cycles (real light,
shadows, textures: studio/planet/world.py and kit.py) and six shots, every cut on a beat:
  grid    "choose a planet": four worlds in a 2 x 2, numbered, turning, sprouts hopping round them; a cursor steps
          from world to world on the beat and stops on one                                          ~2.4 s
  fly     the camera goes to it                                                                     0.6 s
  orbit   "planet 0N" up close, its home facing us; a line about the place                          ~2.3 s
  ground  down on the surface, the other worlds in the sky, and that world's own scenario (studio/planet/scenes.py): snow builds
          a snowman while a sled runs past, forest hops round a campfire, desert has the oasis, lava toasts marshmallows over
          a vent, candy bounces on gumdrops, ocean keeps a beach ball in the air                    ~3 s
  home    inside, that world's own room: its bricks, its hearth, its thing on the table (cake, soup, gold, s'mores, a
          cupcake, a goldfish); sprouts nod on the couch and hop on the rug                         ~3 s
  night   back out: night, every world's lanterns on, the camera pulls back to all four; the closing line
Drawn at 270 x 480 (15 pictures a second, each held for two frames), cut to 32 levels a channel with an ordered dither and
scaled up four times with hard pixels: a late-90s console. The sky (a nebula, twinkling stars) and the words are drawn
here, in the same pixels. About 3 s a picture on two cores.
Knobs (studio/knobs.py): world (the planet chosen: snow, forest, desert, lava, candy, ocean; the freshness subject), sky.
Exits 3 (no video) where Blender's Python module is missing or the stretch is under 12.5 s.
"""
import importlib.util, json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
PX = 4; LW, LH = W // PX, H // PX                  # drawn at 270 x 480, scaled up 4x with hard pixels
HOLD = 2                                           # each picture is held for two frames (15 a second)
WORLDS = ['snow', 'forest', 'desert', 'lava', 'candy', 'ocean']
ORDER = [0, 1, 3, 2]                               # the cursor goes round clockwise
SHOTS = ['grid', 'fly', 'orbit', 'ground', 'home', 'night']
SKIES = {'violet': ((30, 20, 62), (96, 60, 150), (34, 60, 130)), 'teal': ((12, 28, 46), (30, 110, 120), (60, 50, 130)),
         'dusk': ((34, 20, 46), (150, 60, 96), (60, 44, 130))}
LINES = {                                          # orbit: one line about the place
    'snow':   ['it snows every night and is gone by lunch.', 'nobody has been cold here in 400 years.', 'the whole planet is one hill. sledding is transport.'],
    'forest': ['every tree here has a name.', 'the mushrooms hum after dark.', 'nobody gets lost. the planet is too small.'],
    'desert': ['it rained once. they still talk about it.', 'the tallest cactus is the mayor.', 'sunset takes all afternoon here.'],
    'lava':   ['the floor is lava. they like it that way.', 'bedtime is when the volcano yawns.', 'everyone is warm, always.'],
    'candy':  ['the hills are gumdrops. nobody asks why.', 'it smells like a bakery, permanently.', 'the lollipops grow back by morning.'],
    'ocean':  ['one island each. everyone is a neighbour.', 'the lighthouse is for the fish.', 'the tide comes in on the downbeat.'],
}
GROUND = {                                         # ground: what they are doing (studio/planet/scenes.py draws exactly this)
    'snow':   ['everybody helps with the snowman.', 'the sled only goes downhill. good.', 'the snowman gets a sprout too.'],
    'forest': ['every night they hop round the fire.', 'the fire has not gone out in years.', 'everybody gets a turn to jump.'],
    'desert': ['the oasis is open all day.', 'pool rules: there are none.', 'the duck was here first.'],
    'lava':   ['marshmallows toast in four seconds here.', 'the vent is the kitchen.', 'nobody has ever burnt one. allegedly.'],
    'candy':  ['the gumdrops are also trampolines.', 'one bounce each. then it is your turn.', 'highest bounce picks dessert.'],
    'ocean':  ['beach ball: no net, no score.', 'the ball has not touched sand since june.', 'low tide is when the game starts.'],
}
HOMELY = {                                         # home: what is on the table
    'snow':   ['inside, there is always cake.', 'the candle is for whoever arrives next.'],
    'forest': ['the soup has been on since tuesday.', 'everyone adds one thing to the pot.'],
    'desert': ['inside the pyramid: a couch, and gold.', 'the gold is decorative. the couch is not.'],
    'lava':   ["dinner is s'mores. again.", 'the crystals are the night light.'],
    'candy':  ['the cupcake is taller than they are.', 'nobody has finished the cupcake yet.'],
    'ocean':  ['the goldfish is a roommate, not dinner.', 'the fish gets the best seat.'],
}
DAY = {'desert': ((120, 178, 230), (236, 222, 190)), 'candy': ((178, 150, 232), (255, 214, 226)), 'ocean': ((96, 168, 236), (214, 236, 248))}   # the ground shot's sky: top, horizon
SPECKS = {'snow': ((255, 255, 255), 1), 'forest': ((255, 236, 120), 0), 'lava': ((255, 150, 40), -1)}     # flakes fall, fireflies drift, embers rise
CLOSING = ['room for one more.', 'they saved you a spot.', 'move-in day is whenever.', 'the door is open.']
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 - 0.5)


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1; self.seed = seed
        r = random.Random(seed)
        self.world = K.pick('world', WORLDS, r)
        self.sky = K.pick('sky', sorted(SKIES), r)
        others = [w for w in WORLDS if w != self.world]; r.shuffle(others)
        self.pick = r.randrange(4); self.worlds = others[:3]; self.worlds.insert(self.pick, self.world)
        a = audio.load(self.slug, t0, t1); self.n = n = min(a['n'], int(25.0 * FPS)) // HOLD * HOLD; self.spb = a['spb']
        if n < 16 * FPS: print('not rendered: %.1f s is too short to visit four worlds' % (n / FPS)); sys.exit(3)
        self.beats = sorted({int(round(f)) for _b, f in a['beats'] if 0 <= f < n}) or list(range(0, n, max(1, int(a['spb'] * FPS))))
        self.step = max(6, int(round(a['spb'] * FPS))); self.kick = audio.hits(a['kicks'], n, 6.0)
        on = lambda f: min((b for b in self.beats if b >= f), default=int(f)) // HOLD * HOLD          # the first beat at or after f
        # Since 2026-12-16 (Dylan: "show all the planets, not just the one"): the grid, then every world in turn (fly, orbit,
        # its ground scenario, its room), the picked one first, then night with all four. Per visit 0.5 + 1.0 + 2.0 + 1.4 s,
        # scaled to the stretch; every cut on a beat.
        self.tour = [self.pick] + [q for q in ORDER[ORDER.index(self.pick) + 1:] + ORDER[:ORDER.index(self.pick)]]
        grid_end = on(2.4 * FPS); night = max(int(2.2 * FPS), int(0.09 * n)); per = (n - night - grid_end) / 4.0; unit = per / (4.9 * FPS)          # per: frames a world; unit: that over the 4.9 s plan
        segs = [('grid', None, 0, grid_end, None)]; f = grid_end; prev = None
        for v, w in enumerate(self.tour):
            a_ = f; b_ = a_ + int(0.5 * unit * FPS) // HOLD * HOLD                  # fly
            c_ = on(b_ + 1.0 * unit * FPS); d_ = on(c_ + 2.0 * unit * FPS); e_ = min(on(grid_end + per * (v + 1) - 0.25 * self.step), n - int(2.0 * FPS) // HOLD * HOLD)      # the next world starts on a beat
            if d_ >= e_ - int(1.0 * FPS): d_ = (c_ + (e_ - c_) * 3 // 5) // HOLD * HOLD
            segs += [('fly', w, a_, b_, prev), ('orbit', w, b_, c_, None), ('ground', w, c_, d_, None), ('home', w, d_, e_, None)]
            f = e_; prev = w
        segs.append(('night', None, f, n, None))
        self.segs = [x for x in segs if x[3] > x[2]]; self.ends = [x[3] for x in self.segs]
        self.cuts = {}
        for shot, w, a_, b_, _p in self.segs: self.cuts.setdefault(shot, a_)
        self.lines = {w: dict(orbit=r.choice(LINES[self.worlds[w]]), ground=r.choice(GROUND[self.worlds[w]]), home=r.choice(HOMELY[self.worlds[w]])) for w in range(4)}
        self.closing = r.choice(CLOSING)
        self.caption = self.lines[self.pick]['orbit']
        song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.credit = '♪ %s — %s' % (song.get('title', self.slug).lower(), song.get('artist', 'Close Quarters').lower())
        mono = os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf')
        if not os.path.exists(mono): mono = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
        self.f_big = ImageFont.truetype(mono, 21); self.f_mid = ImageFont.truetype(mono, 15); self.f_num = ImageFont.truetype(mono, 13)
        self.f_credit = ImageFont.truetype(mono, 30)
        self._sky = self._make_sky(random.Random(seed + 5)); self._tmp = None; self.meta = {}; self._last = (None, None)
        rs = random.Random(seed + 9); self.specks = [(rs.random(), rs.random(), rs.uniform(0.5, 1.5), rs.uniform(0, 6.28)) for _ in range(46)]
        self._days = {}
        for w in set(self.worlds) & set(DAY):                                   # a day sky for the worlds whose scenario is in the sun
            top, hor = (np.array(c, np.float32) for c in DAY[w]); t = (np.linspace(0, 1, LH, dtype=np.float32) / 0.62).clip(0, 1)[:, None, None]
            day = np.broadcast_to(top + (hor - top) * t ** 1.4, (LH, LW, 3)).copy(); rc = np.random.default_rng(seed + 3)
            for _ in range(5):                                                  # a few clouds, in blocks
                cx, cy, ww_ = int(rc.integers(10, LW - 10)), int(rc.integers(20, 200)), int(rc.integers(22, 46))
                for dx, dy, ww in ((0, 0, ww_), (ww_ // 5, -4, ww_ * 3 // 5), (-ww_ // 6, 3, ww_ * 4 // 5)):
                    day[max(0, cy + dy):cy + dy + 5, max(0, cx + dx - ww // 2):cx + dx + ww // 2] = 250
            self._days[w] = day

    def seg(self, i):
        return next((x for x in self.segs if x[2] <= i < x[3]), self.segs[-1])

    def shot(self, i):
        shot, w, a_, b_, _p = self.seg(i)
        return shot, min(0.999, (i - a_) / max(1, b_ - a_))

    def frame_plan(self, i):
        shot, u = self.shot(i)
        j = max([k for k, f in enumerate(self.beats) if f <= i], default=-1)
        hop = (i - self.beats[j]) / (0.62 * self.step) if j >= 0 else -1.0
        _s, w, _a, _b, prev = self.seg(i)
        return dict(i=i, shot=shot, u=u, hop=hop if hop <= 1.15 else -1.0, beat=max(j, 0), kick=float(self.kick[i]), w=self.pick if w is None else w, **({'from': prev} if shot == 'fly' else {}))

    def plan(self, frames):
        return dict(w=LW, h=LH, seed=self.seed, pick=self.pick, worlds=self.worlds, samples=int(os.environ.get('CQ_PLANET_SAMPLES', '8')),
                    f_orbit=self.cuts['orbit'], turn=max(60, self.n - 24 - self.cuts['orbit']), frames=[self.frame_plan(i) for i in frames])

    # ---- the sky: a nebula and stars, in the low picture's own pixels
    def _make_sky(self, r):
        base, c1, c2 = (np.array(c, np.float32) for c in SKIES[self.sky])
        rng = np.random.default_rng(r.randrange(1 << 30))
        def cloud(scale):
            g = rng.random((LH // scale + 2, LW // scale + 2)).astype(np.float32)
            return np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((LW, LH), Image.BICUBIC), np.float32) / 255
        a = np.clip((cloud(110) * 0.6 + cloud(45) * 0.3 + cloud(15) * 0.1 - 0.46) * 2.0, 0, 1); b = np.clip((cloud(130) * 0.6 + cloud(52) * 0.3 + cloud(18) * 0.1 - 0.52) * 2.0, 0, 1)
        sky = base[None, None] * (0.55 + 0.25 * cloud(150)[..., None]) + (c1 - base)[None, None] * a[..., None] * 0.42 + (c2 - base)[None, None] * b[..., None] * 0.36
        self.stars = [(int(rng.integers(0, LW)), int(rng.integers(0, LH)), rng.uniform(0.35, 1.0), rng.uniform(0, 6.28), rng.random() < 0.10) for _ in range(220)]
        return sky

    def sky_at(self, i, night):
        s = self._sky * (0.7 if night else 1.0)
        for x, y, b, ph, big in self.stars:
            v = 255 * b * (0.7 + 0.3 * math.sin(ph + i * 0.21)) * (1.15 if night else 1.0)
            s[y, x] = np.maximum(s[y, x], v)
            if big:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if 0 <= x + dx < LW and 0 <= y + dy < LH: s[y + dy, x + dx] = np.maximum(s[y + dy, x + dx], v * 0.55)
        return s

    # ---- Blender
    def blender(self, frames):
        if importlib.util.find_spec('bpy') is None: print('not rendered: no bpy (Blender as a Python module) on this host'); sys.exit(3)
        self._tmp = tempfile.mkdtemp(prefix='planet_')
        json.dump(self.plan(frames), open(os.path.join(self._tmp, 'plan.json'), 'w'))
        log = open(os.path.join(self._tmp, 'blender.log'), 'w')
        self._proc = subprocess.Popen([sys.executable, os.path.join(HERE, 'planet', 'world.py'), os.path.join(self._tmp, 'plan.json'), self._tmp], stdout=log, stderr=subprocess.STDOUT)

    def wait(self):
        if self._proc.wait(): print(open(os.path.join(self._tmp, 'blender.log')).read()[-1500:]); sys.exit('planet: Blender failed')
        self.meta = json.load(open(os.path.join(self._tmp, 'meta.json')))

    def layer(self, i):
        k = i // HOLD * HOLD if self._sheet is None else i
        if self._last[0] != k:
            p = os.path.join(self._tmp, 'f%05d.png' % k)
            self._last = (k, np.asarray(Image.open(p).convert('RGBA'), np.float32)); os.remove(p)
        return self._last[1], k

    # ---- one frame
    def low(self, i):
        fg, k = self.layer(i); shot, u = self.shot(k); rgb, al = fg[..., :3], fg[..., 3:4] / 255.0
        yy, xx = np.mgrid[0:LH, 0:LW]
        grey = rgb.mean(-1, keepdims=True); rgb = np.clip(grey + (rgb - grey) * 1.12, 0, 255)
        here = self.worlds[self.seg(k)[1]] if self.seg(k)[1] is not None else None
        sky = self._days[here] if (shot == 'ground' and here in self._days) else self.sky_at(k, shot == 'night')
        img = sky * (1 - al) + rgb * al
        if shot == 'ground' and here in SPECKS:                           # flakes, fireflies or embers, in the picture's own pixels
            col, fall = SPECKS[here]
            for x0, y0, sp, ph in self.specks:
                x = int((x0 * LW + 9 * math.sin(ph + k * 0.05 * sp)) % LW); y = int((y0 * LH + fall * k * 0.9 * sp + (0 if fall else 6 * math.sin(ph * 2 + k * 0.07))) % LH)
                if fall or math.sin(ph + k * 0.25) > -0.2: img[y, x] = col
        img = np.clip(np.round(img / 8 + BAYER[yy % 4, xx % 4][..., None]) * 8, 0, 255)                 # 32 levels a channel, ordered dither
        im = Image.fromarray(img.astype(np.uint8)); self.words(im, i, k)
        return im

    def text(self, im, xy, s, font, fill=(255, 255, 255), anchor='mm'):
        """Words in hard pixels: drawn with no smoothing, a dark edge all round."""
        m = Image.new('1', im.size, 0); ImageDraw.Draw(m).multiline_text(xy, s, font=font, fill=1, anchor=anchor, align='center', spacing=3)
        a = np.asarray(m); edge = np.zeros_like(a)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1): edge |= np.roll(np.roll(a, dy, 0), dx, 1)
        arr = np.asarray(im).copy(); arr[edge] = (8, 6, 16); arr[a] = fill; im.paste(Image.fromarray(arr))

    @staticmethod
    def wrap(s, width=24):
        out, cur = [], ''
        for w in s.split():
            if len(cur) + len(w) + 1 > width and cur: out.append(cur); cur = w
            else: cur = (cur + ' ' + w).strip()
        return '\n'.join(out + [cur])

    def words(self, im, i, k):
        shot, u = self.shot(i); _s, w, a_, b_, _p = self.seg(i); d = ImageDraw.Draw(im); top = 74
        if shot in ('grid', 'fly'):
            if shot == 'grid': self.text(im, (LW / 2, top), 'four tiny planets', self.f_big)
            row = self.meta.get(str(k))
            if row:
                j = max([q for q, f in enumerate(self.beats) if f <= i], default=0)
                cur = w if shot == 'fly' else ORDER[j % 4]
                for q, (x, y, rad) in enumerate(row):
                    sx, sy, rr = x * LW, y * LH, rad * LW
                    if shot == 'fly' and q != w: continue
                    hit = q == cur and (shot == 'grid' or (i // 3) % 2 == 0)
                    if shot == 'grid' or u < 0.5: self.text(im, (sx, sy + rr + 15), '%02d' % (q + 1), self.f_num, fill=(255, 226, 92) if hit else (255, 255, 255))
                    if hit and (shot == 'grid' or u < 0.5):                     # the cursor: four corner marks
                        g = int(rr + 8)
                        for ax, ay in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                            x0, y0 = int(sx + ax * g), int(sy + ay * g)
                            d.line((x0, y0, x0 - ax * 7, y0), fill=(255, 226, 92), width=1); d.line((x0, y0, x0, y0 - ay * 7), fill=(255, 226, 92), width=1)
        elif shot == 'orbit':
            if i - a_ < 0.5 * (b_ - a_): self.text(im, (LW / 2, top), 'planet %02d' % (w + 1), self.f_big)
            else: self.text(im, (LW / 2, top + 2), self.wrap(self.lines[w]['orbit']), self.f_mid)
        elif shot == 'night':
            if u > 0.25: self.text(im, (LW / 2, top), self.wrap(self.closing, 20), self.f_big if len(self.closing) <= 19 else self.f_mid, fill=(255, 226, 92))
        else: self.text(im, (LW / 2, top + 2), self.wrap(self.lines[w][shot]), self.f_mid)

    def frame(self, i):
        big = self.low(i).resize((W, H), Image.NEAREST)
        d = ImageDraw.Draw(big); d.text((W / 2, 1472), self.credit, font=self.f_credit, fill=(214, 214, 228), anchor='mm', stroke_width=3, stroke_fill=(8, 6, 16))
        return np.asarray(big)

    def render(self, out):
        self._sheet = None
        if '--frames' in sys.argv:
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; self._sheet = fs
            self.blender(sorted(set(fs))); self.wait()
            ims = [Image.fromarray(self.frame(f)).resize((360, 640), Image.NEAREST) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); shutil.rmtree(self._tmp, ignore_errors=True)
            print('sheet', out, K.record()['knobs'], self.n, 'frames; tour', [self.worlds[w] for w in self.tour], 'segs', [(x[0], x[1], x[2]) for x in self.segs]); return
        self.blender(list(range(0, self.n, HOLD))); self.wait()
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
