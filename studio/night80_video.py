#!/usr/bin/env python3
"""nostalgia.hub.vhs: one small figure walks home through places people miss, at night, and the song runs the lights.

    python studio/night80_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/night80_video.py SONG_DIR SEED SHEET.png --frames 0,90,180

Two colours: cobalt haze over near-black shapes, and one warm light a picture. The places are modelled and rendered in
Blender once, every group of lamps on its own (studio/night80/); light adds, so this file only sums them, each at the
level its sound is at, and puts in what moves: the walker (one step every other beat), the weather, the bus, the cloths
in the driers. The lift: at the bar where the drums and bass come in, the whole city lights from the far end towards us,
a district a hit; then a block of flats loses its windows, a few a hit, until one is left, and it is theirs. No words
but the song credit. Plates are kept in CQ_NIGHT80_PLATES (a folder), so a second film from the same places is quick."""
import json, math, os, random, subprocess, sys, time
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(HERE, 'mathviz'), os.path.join(HERE, 'night80')]
import beat as audio
import knobs as K
import plates

W, H, FPS = 1080, 1920, 30
PW, PH, SPP = 1134, 2016, 48                    # a plate is 5% larger than the screen: the camera drifts inside it
WALK = ['video', 'laundry', 'stairs', 'drivein', 'motel', 'bus']           # the way home; then the city, then their window
WEATHER = ['rain', 'mist', 'snow', 'clear']
EDITIONS = {'a': 3, 'b': 11, 'c': 29}              # three builds of every place: other skylines, other windows lit. Shared by every film, so the plates are made once
BEST = {'wont-be-the-same-again': (12.21, 32.78)}   # its own long intro: warm chords, no voice, and drums and bass coming in 13.7 s later
STEP = 1.37                                       # metres a stride (two steps) covers, at the figure's leg swing
COOL, HOT = np.array([1, .37, .09], np.float32), np.array([1, .62, .32], np.float32)


def smooth(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def plan(song, t0, t1, drums, bass, places):
    """Which place from which beat to which. Starts on a bar; the lift is the bar, past the middle, where drums and bass
    rise most over the two bars before it; the city gets two bars (one when the bars are long), the flats the rest."""
    spb = 60 / song['tempo']; b0 = max(0, int(round(audio.beat_of_time(song, t0) / 4)) * 4); snap = 2 if spb < .45 else 1; bars = max(6, int((t1 - t0) / (4 * spb) + .05)); long = 4 * spb > 2.4
    lev = [float(np.mean(drums[int(k * 4 * spb * FPS):int((k + 1) * 4 * spb * FPS)] ** 2) + np.mean(bass[int(k * 4 * spb * FPS):int((k + 1) * 4 * spb * FPS)] ** 2)) for k in range(bars)]
    tail = 2 if long else 4; lo, hi = max(2, int(bars * .5)), bars - (2 if long else 3)
    lift = max(range(lo, max(lo + 1, hi)), key=lambda k: math.log((np.mean(lev[k:k + 2]) + 1e-4) / (np.mean(lev[max(0, k - 2):k]) + 1e-4)) - .25 * abs(k - (bars - tail)))
    n = min(len(places), max(3, int(lift * 4 * spb / 2.1))); beats = lift * 4; cuts = [round(beats * k / n / snap) * snap for k in range(n + 1)]
    out = [(places[k], b0 + cuts[k], b0 + cuts[k + 1]) for k in range(n)]; c = min(2, max(1, (bars - lift) // 2)) if not long else 1
    return out + [('city', b0 + beats, b0 + beats + 4 * c), ('home', b0 + beats + 4 * c, b0 + bars * 4)]


class Place:
    """One place's plates, ready to be summed."""
    def __init__(self, name, d, size):
        self.name, self.w, self.h = name, *size; rd = lambda n: plates.read(os.path.join(d, n), size)
        with open(os.path.join(d, 'plan.json')) as fh: self.plan = json.load(fh)
        ns = plates.names(d); self.base = rd('base'); self.lights = {n[2:]: rd(n) for n in ns if n.startswith('l_')}; w = rd('win') if 'win' in ns else np.zeros((self.h, self.w, 3), np.float32); self.mirror = rd('winr') if 'winr' in ns else None
        self.depth = rd('depth')[..., 0] * 1000
        self.mover = [rd('mover_base'), rd('mover_light')] if 'mover_base' in ns else None
        cx, cy, cz, fov, sh = self.plan['cam']; v, u = np.mgrid[0:self.h, 0:self.w].astype(np.float32); u = ((u + .5) / self.w - .5) * fov; v = ((.5 - (v + .5) / self.h) + sh) * fov * 16 / 9
        far = self.depth / np.sqrt(u * u + v * v + 1); self.y = cy + far; self.z = cz + far * v; self.cam = (cx, cy, cz, fov, sh)
        g = (self.z < .35).astype(np.float32); e = max(3, int(self.w / 1080 * 9)) * 2 + 1; self.ripple = cv2.GaussianBlur(cv2.erode(g, np.ones((1, e), np.uint8)), (0, 0), self.w / 400)          # what the rain may push about: never a post or a wheel standing in it
        self.ground = cv2.GaussianBlur((self.z < .35).astype(np.float32), (0, 0), self.w / 540)
        if self.mirror is not None: g = self.ground[..., None] > .5; w = np.where(g, self.mirror, w)
        br = np.minimum(w[..., 0], 3.0); on = br > .004; self.order = np.where(on, np.clip(w[..., 1] / np.maximum(w[..., 0], 1e-4), 0, 1), 0).astype(np.float32); wh = np.where(on, np.clip(w[..., 2] / np.maximum(w[..., 0], 1e-4), 0, 1), 0)[..., None]
        self.win = (br[..., None] * (COOL * (1 - wh) + HOT * wh)).astype(np.float32)

    def at(self, x, y, z):
        """A point of the world on the plate, in pixels, and pixels a metre there."""
        cx, cy, cz, fov, sh = self.cam; d = y - cy; k = self.w / (fov * d); return self.w / 2 + (x - cx) * k, self.h * (.5 + sh) - (z - cz) * k, k


class Video:
    def __init__(self, song_dir, seed, t0, t1, small=False):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.seed = seed; r = random.Random(seed); t0, t1 = BEST.get(self.slug, (t0, t1)); home = os.path.expanduser('~/.cache/night80'); self.edition = K.pick('edition', [e for e in EDITIONS if os.path.isdir(os.path.join(home, e))] or ['a'], r)
        song = json.load(open(os.path.join(song_dir, 'song.json'))); pre = audio.load(self.slug, t0, t1)
        self.weather = K.pick('weather', WEATHER, r, [4, 2, 2, 2]); first = K.pick('first', WALK, r, [4, 2, 1, 2, 2, 1]); rest = [p for p in WALK if p != first]
        self.shots = plan(song, t0, t1, pre['drums'], pre['bass'], [first] + rest)
        self.t0 = max(0.0, audio.time_of_beat(song, self.shots[0][1])); self.t1 = audio.time_of_beat(song, self.shots[-1][2]); a = self.a = audio.load(self.slug, self.t0, self.t1); self.n = a['n']
        self.fr = [(p, int(round((audio.time_of_beat(song, b0) - self.t0) * FPS)), int(round((audio.time_of_beat(song, b1) - self.t0) * FPS))) for p, b0, b1 in self.shots]; self.fr[-1] = (*self.fr[-1][:2], self.n)
        self.spb = 60 / song['tempo']; self.beat = np.array([f for _, f in a['beats']]); self.beats_at = lambda i: i / FPS / self.spb
        self.credit = '%s · %s' % (song.get('title', self.slug).lower(), song.get('artist', 'Close Quarters').lower())
        self.font = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Figtree.ttf'), 27); self.note_font = ImageFont.truetype(os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf'), 27)
        self.hits = sorted((f, k, s) for f, k, s in ((x * FPS, k, s) for x, k, s in a['hit_times'])); self.sounds(a)
        self.size = (540, 960) if os.environ.get('CQ_NIGHT80_SMALL') else (PW, PH); self.cache = {}; self.made = 0.0
        rng = np.random.default_rng(seed); self.grain = [cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .7) for _ in range(5)]
        self.drops = rng.random((900, 5)).astype(np.float32); self.lut()

    # ---- what the song is doing
    def sounds(self, a):
        n = self.n; ease = lambda x, up, dn: self._follow(np.asarray(x, float), up, dn)
        self.pad = ease(a['other'], .20, .05); self.low = ease(a['bass'], .35, .08); self.drum = ease(a['drums'], .6, .16)
        y, sr = audio.stretch(os.path.join(audio.SONGS, self.slug), 'Other', self.t0, self.t1, float(a['song'].get('stems_start_sec') or 0)); t, s = audio.onsets(y, sr, .12, .6); self.notes = [(x * FPS, min(1.0, q)) for x, q in zip(t, s) if x < self.t1 - self.t0 and q > .45]
        self.note = np.zeros(n)
        for f, s in self.notes:
            k = int(round(f)); m = min(n - k, 40)
            if m > 0: self.note[k:k + m] = np.maximum(self.note[k:k + m], s * np.exp(-np.arange(m) / 11.0))
        self.note = ease(self.note, .75, .35)

    @staticmethod
    def _follow(x, up, dn):
        y = np.zeros(len(x)); v = x[0] if len(x) else 0
        for i, q in enumerate(x): v += (q - v) * (up if q > v else dn); y[i] = v
        return y

    def lut(self):
        s = np.linspace(0, 8, 65536); y = 1 - np.exp(-1.15 * s); self.tab = np.where(y <= .0031308, y * 12.92, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - .055).astype(np.float32) * 255

    # ---- places
    def folder(self, name):
        """The plates of a place: from CQ_NIGHT80_PLATES, else from the cache, else rendered now (about a quarter of an
        hour a place on four cores). On a runner they come from night80_plates.yml; a night without them makes no film."""
        root = os.environ.get('CQ_NIGHT80_PLATES') or os.path.join(os.path.expanduser('~/.cache/night80'), self.edition); d = os.path.join(root, name)
        if not os.path.exists(os.path.join(d, 'plan.json')):
            if os.environ.get('GITHUB_ACTIONS') and not os.environ.get('CQ_NIGHT80_BUILD'): print('no plates for %s/%s: run night80_plates.yml' % (self.edition, name)); sys.exit(3)
            t = time.time(); w, h = self.size; r = subprocess.run([sys.executable, os.path.join(HERE, 'night80', 'render.py'), name, str(EDITIONS[self.edition]), d, str(w), str(h), str(SPP if w > 600 else 32)], capture_output=True, text=True)
            if r.returncode or not os.path.exists(os.path.join(d, 'plan.json')): sys.exit('%s did not render: %s' % (name, (r.stderr or r.stdout)[-600:]))
            plates.pack(d); self.made += time.time() - t; print('built %s in %.0f s' % (name, time.time() - t), flush=True)
        return d

    def place(self, name):
        if name not in self.cache: self.cache = {name: Place(name, self.folder(name), self.size)}         # one at a time: a set of plates is ~700 MB
        return self.cache[name]

    # ---- how bright every group is, frame by frame
    def levels(self, p, i, a, b):
        """{group: level}, how far the far windows have come on (0..1), and how bright they are."""
        name = p.name; u = i - a; bt = self.beats_at(u); note, pad, low, drum = (float(x[i]) for x in (self.note, self.pad, self.low, self.drum)); L = {}; far, gain = 1.0, .92 + .16 * pad
        chase = lambda k, every=1.0, since=0.0: 0.0 if bt < since + k * every else 1.0
        came = lambda k, every=1.0, since=0.0: (lambda x: 0.0 if x < 0 else min(1, x / .12) * (1 + .55 * math.exp(-x * 1.6)))((bt - since - k * every))          # a lamp warms up, a touch bright, and settles
        for g in p.lights:
            v = 1.0
            if g == 'shop': v = .90 + .14 * low + .05 * note
            elif g == 'sign': v = .72 + .55 * note
            elif g == 'tv': v = .75 + .35 * pad + .12 * math.sin(i * .55) * math.sin(i * .23)
            elif g.startswith('drum'): k = int(g[4:]); x = (bt - k) % 4; v = .42 + .85 * math.exp(-x * .9) if bt >= k else .42
            elif g == 'booth': v = .92 + .16 * note
            elif g.startswith('lamp') and g != 'lamps': v = came(int(g[4:]), 1.0, .5)
            elif g == 'lamps': v = .90 + .12 * pad
            elif g == 'screen': v = .72 + .42 * note + .10 * pad
            elif g == 'cars': v = .5 + .9 * drum
            elif g.startswith('door') and name == 'motel': v = came([3, 0, 5, 1, 6, 2, 4][int(g[4:]) % 7], .75, 0.0) if bt >= 0 else 0
            elif g == 'pool': v = .85 + .35 * low
            elif g == 'vacancy': v = .35 + .75 * (math.sin(math.pi * bt) > -.2) * (.8 + .2 * note)
            elif g == 'avenue': v = smooth(self.lift(i, a, b) * 1.4 - .3) * (1 + .5 * drum)
            L[g] = v
        if name == 'city': far = self.lift(i, a, b); gain = 1.7 + .9 * drum * smooth((i - a) / max(1, b - a) * 2 - .8)
        return L, far, gain

    def lift(self, i, a, b):
        """How much of the city is lit: every drum hit wakes the next districts, all of it by the last quarter."""
        if not hasattr(self, '_lift'):
            c = next((x, y) for q, x, y in self.fr if q == 'city'); hs = [(f, s) for f, k, s in self.hits if c[0] - 1 <= f < c[0] + .74 * (c[1] - c[0]) and s > .45] or [(c[0], 1)]; tot = sum(s for _, s in hs); y = np.full(self.n, .004)
            for f, s in hs: k = np.arange(self.n) - f; y += (.99 * s / tot) * np.clip((k + 1) / 2.5, 0, 1)
            self._lift = np.minimum(1.02, np.clip(y, 0, None) ** .62)
        return float(self._lift[i])

    def flats(self, p, i, a, b):
        """Which windows of the last block are lit: {cell: level}. Ours is the last, and never goes out."""
        cells = p.plan['cells']; mine = p.plan['mine']; r = random.Random(self.seed + 5); order = [k for k in range(len(cells)) if k != mine]; r.shuffle(order); dark = set(order[:int(len(order) * .34)]); order = order[int(len(order) * .34):]
        hs = [f for f, k, s in self.hits if a - 1 <= f < a + .66 * (b - a) and s > .45] or [a + (b - a) * .1 * k for k in range(1, 7)]; per = len(order) / len(hs); lv = np.zeros(len(cells), np.float32); lv[mine] = 1.0
        for k, c in enumerate(order): f = hs[min(len(hs) - 1, int(k / per))]; lv[c] = 1.0 - smooth((i - f + 1) / 2.5)
        return lv

    # ---- a frame
    def frame(self, i):
        name, a, b = next(((q, x, y) for q, x, y in self.fr if x <= i < y), self.fr[-1]); p = self.place(name); L, far, gain = self.levels(p, i, a, b); u = (i - a) / max(1, b - a); w, h = self.size; px = w / 1080
        s = p.base.copy(); warm = np.zeros_like(s)
        for g, v in L.items():
            if v > .003: cv2.scaleAdd(p.lights[g], float(v), warm, warm)
        if name == 'home': k = self.window_mask(p, i, a, b)
        else: k = np.clip((far - p.order) * 26 + .5, 0, 1) * gain if far < 1 else np.float32(gain)
        warm += p.win * (k[..., None] if np.ndim(k) else k)
        s += warm; glow = cv2.GaussianBlur(cv2.resize(warm, (w // 8, h // 8), interpolation=cv2.INTER_AREA), (0, 0), 5)
        if name == 'city': self.dawn(p, s, far, L.get('avenue', 0))
        if name == 'laundry': self.tumble(p, s, i)
        if name == 'motel': self.pool(p, s, i)
        if p.mover is not None: self.bus(p, s, i, a, b, glow)
        self.walker(p, s, glow, i, a, b, 'double'); self.wet(p, s, i); self.walker(p, s, glow, i, a, b, 'body'); self.air(p, s, glow, i, name)
        hot = np.minimum(np.maximum(cv2.resize(s, (w // 4, h // 4), interpolation=cv2.INTER_AREA) - .45, 0), 5)
        bl = cv2.GaussianBlur(hot, (0, 0), 2.2 * px) * .16 + cv2.resize(cv2.GaussianBlur(cv2.resize(hot, (w // 16, h // 16), interpolation=cv2.INTER_AREA), (0, 0), 3.2 * px), (w // 4, h // 4), interpolation=cv2.INTER_LINEAR) * .12
        s += cv2.resize(bl, (w, h), interpolation=cv2.INTER_LINEAR)
        z = 1.0 + .034 * (u if name != 'home' else 1 - u) ; dx = (.5 - u) * .010 * w * (1 if len(name) % 2 else -1)                              # the camera barely moves
        sc = w / W / z; M = np.array([[sc, 0, w / 2 - W / 2 * sc + dx * .8], [0, sc, h / 2 - H / 2 * sc]], np.float32); s = cv2.warpAffine(s, M, (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        o = self.tab[(np.clip(s, 0, 7.99) * 8191.8).astype(np.int32)]; g = self.grain[i % 5] if i % 2 else self.grain[i % 5][:, ::-1]; o += (g * (2.1 + 1.6 * np.clip(o.mean(-1) / 90, 0, 1)))[..., None]
        im = Image.fromarray(np.clip(o + .5, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im, 'RGBA'); d.text((84, 306), '♪', font=self.note_font, fill=(236, 226, 214, 150), anchor='ls'); d.text((110, 306), self.credit, font=self.font, fill=(236, 226, 214, 150), anchor='ls'); return np.asarray(im)

    def window_mask(self, p, i, a, b):
        """The block's windows, each at its own level; ours turns from a lamp to the slow flicker of a television."""
        lv = self.flats(p, i, a, b); m = np.full((p.h, p.w), .95 - .75 * smooth((i - a) / (b - a) * 1.6), np.float32); x0 = min(q[0][0] for q in p.plan['wins']); x1 = max(q[1][0] for q in p.plan['wins']); y0 = min(q[0][1] for q in p.plan['wins']); y1 = max(q[1][1] for q in p.plan['wins'])
        m[int(y0 * p.h) - 3:int(y1 * p.h) + 3, int(x0 * p.w) - 3:int(x1 * p.w) + 3] = 0
        for (q0, q1), v in zip(p.plan['wins'], lv):
            if v > 0: m[int(q0[1] * p.h) - 2:int(q1[1] * p.h) + 3, int(q0[0] * p.w) - 2:int(q1[0] * p.w) + 3] = v
        col = {}                                                     # each column's streak in the road is as bright as what is left above it
        for (q0, q1), v in zip(p.plan['wins'], lv): col.setdefault(q0[0], [q1[0], []])[1].append(float(v))
        y = int(np.argmax(p.ground.max(1) > .5)); xs, vs = [], []
        for x, (x2, q) in sorted(col.items()): xs.append((x + x2) / 2 * p.w); vs.append(.95 * float(np.mean(q)) ** .7)
        m[y:] = np.interp(np.arange(p.w), xs, vs, left=vs[0], right=vs[-1]).astype(np.float32); return m

    def dawn(self, p, s, far, ave):
        """What all those windows do to the haze over them: a low amber glow that comes up with the lift."""
        if not hasattr(p, 'haze'):
            v, u = np.mgrid[0:p.h, 0:p.w].astype(np.float32); hz = p.plan['horizon'] * p.h; e = np.exp(-((v - hz + .02 * p.h) / (.10 * p.h)) ** 2) * np.exp(-((u / p.w - .5) / .42) ** 2); p.haze = cv2.GaussianBlur(e * (1 - np.exp(-np.maximum(p.depth - 250, 0) / 900)), (0, 0), 1.2)[..., None] * np.array([.050, .019, .006], np.float32)
        if far > .05: s += p.haze * float(smooth(far) * (.8 + .25 * min(1.5, ave)))

    def tumble(self, p, s, i):
        """The wash going round behind the lit doors."""
        r = random.Random(4)
        for k, (cx, cy, m, _) in enumerate(p.plan['drums']):
            cx, cy, R = cx * p.w, cy * p.h, .33 * m * p.h; a0 = i / FPS * 2 * math.pi / (self.spb * 4) + k; x0, x1, y0, y1 = int(cx - R - 2), int(cx + R + 3), int(cy - R - 2), int(cy + R + 3); k_ = np.zeros((y1 - y0, x1 - x0), np.uint8)
            for j in range(4):
                q = a0 + j * 1.35 + .7 * math.sin(a0 * .7 + j * 2 + k); ax, ay = cx + math.cos(q) * R * .52 - x0, cy + abs(math.sin(q * .5)) * R * .3 + math.sin(q) * R * .45 - y0
                cv2.ellipse(k_, (int(ax * 16), int(ay * 16)), (int(R * (.2 + .13 * ((j * 3 + k) % 4)) * 16), int(R * (.14 + .07 * ((j + k) % 3)) * 16)), math.degrees(q), 0, 360, 255, -1, cv2.LINE_AA, 4)
            s[y0:y1, x0:x1] *= (1 - .5 * k_.astype(np.float32) / 255)[..., None]

    def pool(self, p, s, i):
        """Light through moving water: thin bright lines that wander over the pool's floor."""
        if not hasattr(p, 'pl'):
            q = np.array([[a * p.w, b * p.h] for a, b, *_ in p.plan['water']], np.float32); m = np.zeros((p.h, p.w), np.uint8); cv2.fillPoly(m, [(q * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); y0, y1 = max(0, int(q[:, 1].min())), min(p.h, int(q[:, 1].max()) + 1)
            v, u = np.mgrid[y0:y1, 0:p.w].astype(np.float32); cx, cy, cz, fov, sh = p.cam; d = np.maximum((cz - .16) / np.maximum(-((.5 - v / p.h) + sh) * fov * 16 / 9, 1e-3), 1); p.pl = (y0, y1, m[y0:y1].astype(np.float32) / 255, (u / p.w - .5) * fov * d, d)
        y0, y1, m, X, Y = p.pl; t = i / FPS * .9; X = X + .5 * np.sin(Y * 1.1 + t); Y = Y + .5 * np.sin(X * 1.3 - t * .8); c = np.zeros_like(X)
        for k, (a, f) in enumerate(((.3, 1.5), (1.45, 1.8), (2.4, 1.3))): c += np.abs(np.sin((X * math.cos(a) + Y * math.sin(a)) * f + t * (1 if k % 2 else -1) + 1.2 * np.sin(X * .7 * f + k)))
        c = np.clip(1 - c / 1.25, 0, 1) ** 1.5; s[y0:y1] *= (1 + m * (1.9 * c - .18))[..., None]

    def stamp(self, p, s, glow, polys, at, face, dist, height, light=None, part='body', dim=1.0):
        """A flat figure into the picture: near-black, a thin warm edge on the side the light is, its dark double in the wet."""
        lo = min(z for q in polys for _, z in q); polys = [[(a, z - lo) for a, z in q] for q in polys]          # the lower foot is always on the ground
        fx, fy, k = at; k *= height; x0, x1 = int(fx - .42 * k) - 3, int(fx + .42 * k) + 4; y0, y1 = int(fy - 1.06 * k) - 3, int(fy + .05 * k) + 4
        if x0 < 0 or x1 > p.w or y0 < 0 or y1 >= p.h: return
        S = 4; m = np.zeros(((y1 - y0) * S, (x1 - x0) * S), np.uint8)
        for q in polys: cv2.fillPoly(m, [np.array([[((fx + face * a * k) - x0) * S * 16, ((fy - c * k) - y0) * S * 16] for a, c in q], np.int32)], 255, cv2.LINE_AA, 4)
        m = cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; vis = np.clip((p.depth[y0:y1, x0:x1] - dist) * 2 + 1.2, 0, 1) if p.name != 'stairs' else 1.0          # nothing stands in front of the stair, and its steps are too fine for the test
        if part == 'double':                                                    # the double: longer, softer, broken by the ripples
            hh = min(p.h - y1 + 6, int((y1 - y0) * 1.25)); f = cv2.resize(m[::-1], (x1 - x0, int((y1 - y0) * 1.25)))[:hh]; f = cv2.GaussianBlur(f, (0, 0), max(.8, .018 * k)); ya = int(fy) - int(.045 * k); g = p.ground[ya:ya + hh, x0:x1]; f = f[:g.shape[0]] * g * np.linspace(.80, .25, g.shape[0], dtype=np.float32)[:, None]; s[ya:ya + g.shape[0], x0:x1] *= (1 - f)[..., None]; return
        m = m * vis; lx, ly = light or (0, -1); e = max(1.0, .016 * k); sh = cv2.warpAffine(m, np.float32([[1, 0, -lx * e], [0, 1, -ly * e]]), (m.shape[1], m.shape[0])); rim = np.clip(m - sh, 0, 1); lum = glow[min(glow.shape[0] - 1, int((fy - .55 * k) / 8)), min(glow.shape[1] - 1, max(0, int(fx / 8)))]
        body = np.array([.0045, .005, .011], np.float32) + lum * .004; s[y0:y1, x0:x1] = s[y0:y1, x0:x1] * (1 - m)[..., None] + (body * m[..., None] + rim[..., None] * np.minimum(lum * .9 + .008, .30)) * dim

    def walker(self, p, s, glow, i, a, b, part):
        from figure import figure
        t = (i - a) / FPS; phase = self.beats_at(i) / 4 % 1; A = p.plan
        if p.name == 'home': return self.arrive(p, s, i, a, b, glow, figure, part)
        if not A.get('walk_w'): return
        (x0, y0, z0), (x1, y1, z1) = A['walk_w']; L = math.dist((x0, y0, z0), (x1, y1, z1)); v = STEP / (4 * self.spb); d = 0 if A.get('still') else min(L, v * t); q = d / L; x, y, z = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q, z0 + (z1 - z0) * q
        if p.name == 'stairs': z = self.tread(y)
        at = p.at(x, y, z); g = A['glow']; lx, ly = g[0] * p.w - at[0], g[1] * p.h - at[1] + .5 * at[2]; n = math.hypot(lx, ly) or 1; dist = math.dist((x, y, z), p.cam[:3])
        self.stamp(p, s, glow, figure('stand' if A.get('still') and A['pose'] != 'back' else A['pose'], 0 if A.get('still') else phase), at, 1 if x1 >= x0 else -1, dist, 1.76, (lx / n, ly / n), part)

    @staticmethod
    def tread(y):
        """How high the stair is at y: fourteen steps, a landing, fourteen more."""
        f, r = divmod(max(0.0, y - 2), 14 * .31 + 1.6); return .15 + .17 * (14 * f + (min(14, math.floor(r / .31) + 1) if y > 2 else 0))

    def arrive(self, p, s, i, a, b, glow, figure, part):
        """They cross to the front door on the pavement; near the end somebody stands at the last lit window."""
        u = (i - a) / (b - a); (q0, q1) = p.plan['wins'][p.plan['mine']]; x0, x1, y0, y1 = q0[0] * p.w, q1[0] * p.w, q0[1] * p.h, q1[1] * p.h; k = smooth((u - .60) / .12)
        (ax, ay, az), (bx, by, bz) = p.plan['walk_w']; t = (i - a) / FPS; d = min(1, STEP / (4 * self.spb) * t / math.dist((ax, ay), (bx, by))); out = 1 - smooth((u - .44) / .05)
        if out > 0: at = p.at(ax + (bx - ax) * d, ay, az); self.stamp(p, s, glow, figure('side', self.beats_at(i) / 4 % 1), at, 1, math.dist((ax, ay, az), p.cam[:3]), 1.76, (.6, -.7), part)
        if k > 0 and part == 'body':                                                   # head and shoulders, dark against their own light
            sc = (y1 - y0) / .62; fx = x0 + (x1 - x0) * (1.12 - .58 * k); m = np.zeros((p.h, 1), np.uint8); X0, X1, Y0, Y1 = int(x0) + 1, int(x1), int(y0), int(y1); m = np.zeros(((Y1 - Y0) * 4, (X1 - X0) * 4), np.uint8)
            for q in figure('back', 0, False): cv2.fillPoly(m, [np.array([[(fx + c * sc - X0) * 64, (y1 - (e - .47) * sc - Y0) * 64] for c, e in q], np.int32)], 255, cv2.LINE_AA, 4)
            m = cv2.resize(m, (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; s[Y0:Y1, X0:X1] *= (1 - .97 * m)[..., None]

    def bus(self, p, s, i, a, b, glow):
        u = (i - a) / max(1, b - a); base, light = p.mover; k = p.at(0, -5.4, 0)[2]; dx = (-4.6 + 7.4 * u) * k; lv = .95 + .10 * float(self.note[i]); h, w = p.h, p.w; T = np.float32([[1, 0, dx], [0, 1, .35 * math.sin(i * .9) * w / 1080]])
        rows = slice(int(h * .55), int(h * .82)); im = base[..., :3] * .9 + light[..., :3] * lv; al = base[..., 3:4]; q = cv2.warpAffine(np.dstack([im, al]), T, (w, h), flags=cv2.INTER_LINEAR)
        foot = int(p.at(0, -5.4, 0)[1]); q[foot + 1:] = 0; r = np.zeros_like(q); n = min(h - foot - 1, foot); r[foot:foot + n] = q[foot - n:foot][::-1]; r = cv2.GaussianBlur(r, (0, 0), sigmaX=2.0 * w / 1080, sigmaY=9.0 * w / 1080); g = (p.ground * np.clip(1 - (np.arange(h) - foot) / (h * .30), 0, 1)[:, None])[..., None]          # its double in the road
        s *= 1 - .85 * r[..., 3:4] * g; s += r[..., :3] * g * .62; s *= 1 - q[..., 3:4]; s += q[..., :3]
        hx = p.at(0, -5.4, .85)[0] + dx + 5.5 * k; X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32), sparse=True); e = np.exp(-((Y - foot - 6) / (.55 * k)) ** 2) * np.exp(-np.maximum(X - hx, 0) / (3.2 * k)) * (X > hx - .2 * k) * p.ground; s += e[..., None] * np.array([.36, .17, .06], np.float32)

    def wet(self, p, s, i):
        """The road's reflections slide as rain does: rows of ground pushed sideways by slow noise."""
        y0 = int(np.argmax(p.ground.max(1) > .5)) if not hasattr(p, 'gy') else p.gy; p.gy = y0; h, w = p.h, p.w
        if y0 <= 0 or h - y0 < 20: return
        yy, xx = np.mgrid[y0:h, 0:w].astype(np.float32); t = i / FPS; k = (yy - y0) / (h - y0); f = 1080 / w; amp = (.6 + 2.0 * k) / f * p.ripple[y0:] * (1.25 if self.weather == 'rain' else .8)
        mx = xx + amp * (np.sin(yy * f * .16 / (.5 + k) + 3.1 * t + xx * f * .013) + .8 * np.sin(yy * f * .071 - 2.0 * t + xx * f * .009)); my = yy + amp * .5 * np.sin(xx * f * .031 + 1.7 * t); s[y0:] = cv2.remap(s, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def air(self, p, s, glow, i, name):
        """Weather in the air, lit by whatever is near it."""
        h, w = p.h, p.w; f = w / 1080; t = i / FPS; lit = cv2.resize(glow, (w, h), interpolation=cv2.INTER_LINEAR); D = self.drops
        if self.weather == 'mist' or name in ('city',):
            n = cv2.resize(self.cloud(i), (w, h), interpolation=cv2.INTER_LINEAR)[..., None]; s += (lit * .10 + np.array([.004, .007, .035], np.float32)) * n * (1.0 if self.weather == 'mist' else .5)
        if self.weather == 'rain':
            m = np.zeros((h, w), np.uint8)
            for x, y, z, v, q in D[:520]:
                sp = 900 + 900 * z; L = (16 + 46 * z * z) * f; Y = ((y * 2300 + sp * t) % 2300 - 150) * f; X = ((x * 1.2 - .1) * 1080 - .055 * (Y / f)) * f; cv2.line(m, (int(X * 8), int(Y * 8)), (int((X - .055 * L) * 8), int((Y + L) * 8)), int(26 + 90 * z), 1, cv2.LINE_AA, 3)
            s += (m.astype(np.float32) / 255)[..., None] * (lit * .55 + np.array([.010, .016, .060], np.float32))
            m[:] = 0
            for k, (x, y, z, v, q) in enumerate(D[520:820]):                   # drops landing: a small ring each
                ph = (t * 1.6 + v) % 1; r_ = random.Random(int(k * 7919 + math.floor(t * 1.6 + v) * 104729)); X, Y = r_.random() * w, p.gy + (h - p.gy) * r_.random() ** .7
                k_ = (Y - p.gy) / (h - p.gy); R = (3 + 15 * k_) * ph * f; cv2.ellipse(m, (int(X * 8), int(Y * 8)), (int(R * 8), int(R * 2.6)), 0, 0, 360, int(120 * (1 - ph) * (.35 + .65 * k_)), 1, cv2.LINE_AA, 3)
            s += (m.astype(np.float32) / 255 * p.ground)[..., None] * (lit * .8 + np.array([.012, .02, .07], np.float32))
        if self.weather == 'snow':
            m = np.zeros((h, w), np.uint8)
            for x, y, z, v, q in D[:600]:
                sp = 60 + 130 * z; Y = ((y * 2200 + sp * t) % 2200 - 100) * f; X = ((x * 1.1 - .05) * 1080 + 22 * math.sin(t * (.5 + v) + 6.3 * q)) * f; cv2.circle(m, (int(X * 16), int(Y * 16)), int((1.0 + 2.6 * z * z) * f * 16), int(90 + 150 * z), -1, cv2.LINE_AA, 4)
            s += (cv2.GaussianBlur(m, (0, 0), .7 * f).astype(np.float32) / 255)[..., None] * (lit * 1.1 + np.array([.035, .05, .16], np.float32))
        if self.weather == 'clear':
            sky = p.depth[(D[:260, 1] * .55 * h).astype(int), np.minimum(w - 1, (D[:260, 0] * w).astype(int))] > 9000
            for (x, y, z, v, q), ok in zip(D[:260], sky):
                if ok: s[int(y * .55 * h), min(w - 1, int(x * w))] += np.array([.16, .2, .42], np.float32) * (.3 + z) * (.8 + .2 * math.sin(3 * t + 9 * q))

    def cloud(self, i):
        if not hasattr(self, '_cl'):
            r = np.random.default_rng(self.seed + 9); self._cl = sum(cv2.resize(r.random((4 * 2 ** k, 8 * 2 ** k)).astype(np.float32), (540, 270), interpolation=cv2.INTER_CUBIC) / 2 ** k for k in range(4)); self._cl = (self._cl - self._cl.min()) / np.ptp(self._cl)
        o = int(i * .5) % 270; return self._cl[40:200, o:o + 270] * np.linspace(.2, 1, 160, dtype=np.float32)[:, None]

    def sound(self, out):
        """The stretch as it is on the record, brought to -13 LUFS under a -1 dB ceiling; no fades, so it runs into itself."""
        src = ['-ss', '%.4f' % self.t0, '-t', '%.4f' % (self.n / FPS), '-i', os.path.join(audio.SONGS, self.slug, 'master.ogg')]
        def loud(f): r = subprocess.run(['ffmpeg', '-hide_banner', *f, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; return float(r[r.rindex('I:') + 2:].split()[0])
        g = -13.0 - loud(src)
        for _ in range(2):                                               # the ceiling takes a little back: once more with what it took
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *src, '-af', 'volume=%.2fdB,alimiter=limit=0.86:level=false:attack=2:release=60,afade=t=in:d=0.02,afade=t=out:st=%.3f:d=0.02' % (g, self.n / FPS - .02), '-c:a', 'aac', '-b:a', '224k', '-ar', '44100', out], check=True); g += -13.0 - loud(['-i', out])

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [min(int(x) % self.n, self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; ims = [Image.fromarray(self.frame(f)).resize((540, 960), Image.LANCZOS) for f in fs]
            c = min(len(ims), 6); sheet = Image.new('RGB', (540 * c, 960 * math.ceil(len(ims) / c)))
            for j, im in enumerate(ims): sheet.paste(im, (540 * (j % c), 960 * (j // c)))
            sheet.save(out); print('sheet', out, self.fr, K.record()['knobs']); return
        a0 = time.time(); tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'medium'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '14M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '28M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.frame(i).tobytes())
        p.stdin.close(); p.wait(); aud = out[:-4] + '.m4a'; self.sound(aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-movflags', '+faststart', out]); os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['pictures'] = 'modelled and rendered in Blender from primitives (studio/night80/)'; rec['plan'] = dict(shots=self.fr, window=[self.t0, self.t1], weather=self.weather)
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done %s %d frames, plates %.0f s, film %.0f s' % (out, self.n, self.made, time.time() - a0 - self.made), rec['knobs'], self.fr)


if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (12.2, 32.8)
    Video(song_dir, seed, t0, t1, small='--frames' in sys.argv).render(out)
