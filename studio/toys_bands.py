"""WHAT SHAPE IS IT, the rubber-band film of `toys` (studio/toys_video.py, knob toy=bands; Dylan's own example): nine plain loops round a cup of crayons.
One a beat they let go and spring into what they always were; the last one climbs, shows a bit of itself, slips back, three times, and goes on the
song's drop. Then they all go home and are plain loops again, so it starts over.

A band is a stretched circle let go: its outline is split into the ways a ring can shake (Fourier), and each of those rings and dies at its own
speed, so the springing is the real sum and not a tween. Shapes: studio/toys/band_shapes.py, ours. The desk is a still (studio/toys/desk.py, with and
without its sun, so the bands throw real shadows); the bands are drawn by studio/toys/bands.c. No name on anything."""
import ctypes, math, random, tempfile
from onewait import *
from ring_video import DROPS
sys.path.insert(0, os.path.join(HERE, 'toys'))
import band_shapes as shapes
import knobs as K

CUP = (0.0, 3.9, 1.3, 3.3); PITCH, DIST, HALF = math.radians(40), 40.0, 7.25; NN, TR = 128, .088; RC = CUP[2] + TR + .012; LEN = 6.9
SUN = np.array([-1.05, .62, 1.15]) / np.linalg.norm([-1.05, .62, 1.15]); G = 25.0
# where they end up: (shape, x, y, turn in degrees, size); the first is the last one off
SETS = {'zoo': [('dino', -.02, -1.62, 2, 1.42), ('star', -2.55, .85, 12, .95), ('duck', .10, 1.0, -6, 1.0), ('rocket', 2.50, .70, -14, .98), ('cat', -2.66, -1.75, -7, .88), ('mushroom', 2.78, -1.80, 9, .88), ('fish', -2.24, -4.0, 6, .88), ('butterfly', .20, -4.05, -5, .94), ('whale', 2.46, -4.05, 6, .90)]}
# what the last one lets slip while it is still on the cup: (which way that part points in the drawing, how much of the line, where on the cup it shows)
SLIPS = {'dino': [((1, 0), 13, -22), ((0, -1), 21, -84), ((-.75, .66), 24, 207)]}
COL = ['#22c41e', '#ff2f6d', '#ffb800', '#1583ff', '#ff6a00', '#8a35e8', '#00b7b0', '#ff4fc0', '#e8231c']
LINES = {'last': 'what is the\nlast one?', 'plain': 'plain until you\nlet them go'}


def lin(c): return np.array([(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))], np.float32)
def rot(ax, a): x, y, z = ax; c, s, k = math.cos(a), math.sin(a), 1 - math.cos(a); return np.array([[c + x * x * k, x * y * k - z * s, x * z * k + y * s], [y * x * k + z * s, c + y * y * k, y * z * k - x * s], [z * x * k - y * s, z * y * k + x * s, c + z * z * k]])


class Band:
    def __init__(self, name, x, y, turn, size, col, r):
        o = shapes.outline(name, NN) * LEN * size; self.rest = np.fft.fft(o[:, 0] + 1j * o[:, 1]) / NN; self.k = np.fft.fftfreq(NN, 1 / NN); th = np.arange(NN) * 2 * math.pi / NN; self.ring = np.fft.fft(RC * np.exp(1j * th)) / NN
        self.to = np.array([x, y, TR]); self.turn = math.radians(turn); self.col = lin(col); self.name = name; m = np.abs(self.k); self.w = 2 * math.pi * 3.1 * np.maximum(m, .8) ** .62; self.z = 4.6 + .55 * m; self.ax = np.array([math.cos(a := r.uniform(-.5, .5)), math.sin(a), 0]); self.spin0 = r.uniform(-.7, .7); self.kick = np.array([r.gauss(0, 1) + 1j * r.gauss(0, 1) for _ in range(NN)]) * (m >= 2) * (m <= 5) * .035; self.flap = r.uniform(0, 6.28)

    def shape(self, u, hit=None):
        """The line u seconds after it is let go (hit: seconds since it met the desk)."""
        c = self.rest + (self.ring - self.rest) * np.exp(-self.z * max(u, 0)) * np.cos(self.w * max(u, 0)) if u > 0 else self.ring
        if hit is not None and hit > 0: c = c + self.kick * np.exp(-6.5 * hit) * np.sin(self.w * hit)
        return np.fft.ifft(c * NN)


class Video(Base):
    STYLE, AFTER = 'toys', 5.0

    def __init__(self, song_dir, seed, t0, t1):
        slug = os.path.basename(os.path.normpath(song_dir)); song = json.load(open(os.path.join(song_dir, 'song.json')))
        if slug not in DROPS: print('not rendered: no drop known for %s' % slug); sys.exit(3)
        first = max([a[1] for a in song.get('not_music') or ()] + [0]); self.drop = min(song['beat_times'], key=lambda b: abs(b - DROPS[slug])); spb = 60 / float(song['tempo']); self.step = spb * min((1, 1.5, 2), key=lambda k: abs(k * spb - .54)); t0 = max(first, self.drop - 23.4 * self.step)
        if self.drop - t0 < 9.5: print('not rendered: %.1f s before the drop' % (self.drop - t0)); sys.exit(3)
        self.SECS = (1, self.drop - t0 + self.AFTER + .5); super().__init__(song_dir, seed, t0, self.drop + self.AFTER + 5)

    def plan(self, r):
        K.pick('toy', ['water', 'bands', 'marble'], r); self.set = K.pick('set', sorted(SETS), r); self.line = K.pick('line', sorted(LINES), r); D = self.land = int(round((self.drop - self.t0) * FPS)); self.n = min(self.a['n'], D + int(self.AFTER * FPS)); B = lambda k: max(0.0, D / FPS - k * self.step)
        S = SETS[self.set]; cols = COL[1:]; r.shuffle(cols); self.bands = [Band(*S[0], COL[0], r)] + [Band(*s, c, r) for s, c in zip(S[1:], cols)]; order = list(range(1, len(S))); r.shuffle(order); self.order = order                 # the top of the cup first
        self.off = {i: B(k) for i, k in zip(order, (23, 21, 19, 17, 15, 13, 12, 11))}; self.off[0] = B(0); self.tries = [B(k) for k in (9, 6, 3)]; self.home = {i: 1.35 + .27 * j for j, i in enumerate(order[::-1])}; self.home[0] = .62; self.home[order[0]] = CUP[3] - .22; T = self.n / FPS
        self.back = {i: T - .86 - .06 * j for j, i in enumerate([*order, 0])}; self.back = {i: v for i, v in self.back.items()}; self.tilt = {i: (r.uniform(-.05, .05), r.uniform(-.04, .04)) for i in range(len(S))}; self.facts = dict(bands=len(S), last=S[0][0], lets=[round(self.off[i], 2) for i in order])

    def one(self, i, t):
        """Where every point of band i is at t."""
        b = self.bands[i]; off = self.off[i]; hz = self.home[i]; rim = CUP[3]; th = np.arange(NN) * 2 * math.pi / NN; T = 1.0 if i else 1.22; up = .13; top = rim + .95; big = 2.1 if not i else 0
        def on(z, slip=None, a=0.0):
            q = b.shape(0); tx, ty = self.tilt[i]; up_ = 0.0
            if slip is not None:
                (dx, dy), m, phi = SLIPS[b.name][slip]; o = np.fft.ifft(b.rest * NN); d = (dx + 1j * dy) / abs(dx + 1j * dy); c = int(np.argmax((o * np.conj(d)).real)) if slip != 1 else int(np.argmin(np.abs(o - (o.real[np.argmin(o.imag)] * .15 + 1j * o.imag.min() * .55)))); phi = math.radians(phi); q = q * np.exp(1j * (phi - th[c])); k = np.arange(-m, m + 1); id_ = (c + k) % NN; w = np.clip((1 - np.abs(k) / m) * 2.6, 0, 1); w = w * w * (3 - 2 * w); seg = o[id_]; foot = (seg[0] + seg[-1]) / 2; q[id_] = q[id_] * (1 - w * a) + (np.exp(1j * phi) * RC * .97 + (seg - foot) * np.conj(d) * np.exp(1j * phi)) * w * a; g = np.abs(q); q = np.where(g < RC, q / np.maximum(g, 1e-6) * RC, q); up_ = .20 * a * np.clip(g - RC, 0, 1.5)
            return np.stack([q.real + CUP[0], q.imag + CUP[1], z + tx * q.real + ty * q.imag + up_], 1)
        if t >= self.back[i]:                                                                 # home: up, over the cup, and down round it, a plain loop again
            u = (t - self.back[i]) / .78; v = ease(min(1, u)); q = b.shape(9.0) * np.exp(1j * b.turn); c = b.shape(0); k = ease(min(1, u * 1.7)); p = q * (1 - k) + c * k; x = b.to[0] + (CUP[0] - b.to[0]) * ease(min(1, u * 1.45)); y = b.to[1] + (CUP[1] - b.to[1]) * ease(min(1, u * 1.45)); z = TR + (rim + 1.3 - TR) * math.sin(min(1, u / .62) * math.pi / 2) if u < .62 else rim + 1.3 + (hz - rim - 1.3) * ease((u - .62) / .38); lean = -.8 * math.sin(math.pi * min(1, u / .7)); m = rot((1, 0, 0), lean); w = np.stack([p.real, p.imag, 0 * p.real], 1) @ m.T; return w + [x, y, z]
        if t < off:
            z = hz; slip = next((j for j, tr in enumerate(self.tries) if i == 0 and tr - .56 * min(1, self.step / .543) <= self.now < tr + .95 * min(1, self.step / .543)), None); out = 0.0          # the frame's own start decides, or the shutter would smear a plain loop
            if i == 0:
                for j, tr in enumerate(self.tries):                                           # it climbs before the beat, a bit of it slips out on the beat, and it goes back
                    hi = hz + (1.05, 1.55, 2.15)[j]; q_ = min(1, self.step / .543); rise = .55 * q_; hold = .84 * q_; u = t - tr
                    if -rise <= u < 0: z = hz + (hi - hz) * ease((u + rise) / rise)
                    elif 0 <= u < 1.4: out = 1 - math.exp(-9 * u) * math.cos(24 * u) if u < hold else max(0.0, 1 - (u - hold) / .09); z = hi if u < hold + .05 else hz + (hi - hz) * max(0, 1 - ((u - hold - .05) / .22) ** 2) if u < hold + .27 else hz + .10 * abs(math.sin((u - hold - .27) * 14)) * math.exp(-7 * (u - hold - .27))
            ready = .34
            if t > off - ready: v = ease((t - off + ready) / ready); z = z + (rim - .10 - z) * v
            return on(z, slip, out)
        u = t - off
        if u < up: z = rim - .10 + (top - rim + .10) * (u / up); return on(z)
        u -= up; p = b.shape(u * 1.0, u - T); x0 = np.array([CUP[0], CUP[1], top]); vz = (TR - top + .5 * G * T * T) / T if i else (TR - top + .5 * 21.0 * T * T) / T; g = G if i else 21.0; k = min(1, u / T); pos = x0 + (b.to - x0) * k; pos[2] = top + vz * u - .5 * g * u * u if u < T else TR
        if u >= T: h = u - T; hop = .19 if h < .19 else 0; pos[2] = TR + (4.2 * h * (.19 - h) / .19 * .9 if hop else 0)
        jolt = 0.0
        if i:                                                                                # the last one lands and the rest jump
            h = t - (self.off[0] + up + 1.22)
            if 0 < h < .30: far = np.hypot(*(b.to[:2] - self.bands[0].to[:2])); h -= far * .012; jolt = max(0, 3.1 * h * (1 - h / .24)) * (1.25 - .12 * far) if h > 0 else 0
        spin = self.bands[i].spin0 * (1 - k) + b.turn; p = p * np.exp(1j * spin); fl = 2 * math.pi * (k if u < T else 1); m = rot(b.ax, -fl); wob = .16 * np.exp(-3.4 * u) * np.cos(2 * th + b.flap) * math.cos(21 * u) + (.05 * math.exp(-8 * (u - T)) * np.maximum(0, np.cos(2 * th + b.flap)) * abs(math.sin(24 * (u - T))) if u > T else 0); w = np.stack([p.real, p.imag, wob], 1) @ m.T + pos; w[:, 2] = np.maximum(w[:, 2] + jolt, TR); return w

    def rewind(self):
        d = os.path.join(HERE, 'toys', 'plates'); rd = lambda k: cv2.imread(os.path.join(d, 'desk_%s.jpg' % k))[..., ::-1].astype(np.float32) / 255; self.A, self.Bk = [np.ascontiguousarray(cv2.resize(rd(k), (W, H)) ** 2.2, np.float32) for k in ('sun', 'shade')]; z = cv2.imread(os.path.join(d, 'desk_depth.png'), -1).astype(np.float32) / 3000 + 30; self.geo = np.ascontiguousarray(cv2.resize(z, (W, H), interpolation=cv2.INTER_NEAREST), np.float32)
        src = os.path.join(HERE, 'toys', 'bands.c'); so = os.path.join(tempfile.gettempdir(), 'cq_bands_%d_%d.so' % (os.getuid(), int(os.path.getmtime(src) * 10)))
        if not os.path.exists(so): t = so + '.%d' % os.getpid(); subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', t, src, '-lm'], check=True); os.replace(t, so)
        self.L = ctypes.CDLL(so); R, U = np.array([1.0, 0, 0]), np.array([0, math.cos(PITCH), math.sin(PITCH)]); E = np.array([0, -DIST * math.sin(PITCH), DIST * math.cos(PITCH)]); self.cam = np.concatenate([E, R, U, -E / DIST, [HALF / DIST]]); sr = np.cross([0, 0, 1.0], SUN); sr /= np.linalg.norm(sr); su = np.cross(SUN, sr); q = 1500 / 19.0; self.sun = np.concatenate([sr, su, SUN, [-9.5, -9.5 + float(np.dot([0, 0, 1.5], su)), q]]); self.col = np.array([[*b.col, TR, 0, 0] for b in self.bands])

    def picture(self, f):
        P = lambda a: np.ascontiguousarray(a, np.float32).ctypes.data_as(ctypes.POINTER(ctypes.c_float)); t = self.now = f / FPS; ids = [i for i in range(len(self.bands))]; p0 = np.array([self.one(i, t) for i in ids]); p1 = np.array([self.one(i, t + .5 / FPS) for i in ids]); out = np.empty((H, W, 3), np.float32)
        self.L.bands(P(self.cam), P(self.sun), P(np.array(CUP)), P(np.array([1.30, 1.08, .80, .50, .56, .66])), W, H, len(ids), NN, P(p0), P(p1), P(self.col), P(self.geo), P(self.A), P(self.Bk), out.ctypes.data_as(ctypes.POINTER(ctypes.c_float))); x = out * 1.12
        x = np.where(x > .7, .7 + .3 * (1 - np.exp(-(x - .7) / .3)), x); z = 1.0 + .035 * ease(f / self.land) * (1 - ease((f - self.n + 24) / 20)); M = np.float32([[z, 0, W / 2 * (1 - z)], [0, z, H * .56 * (1 - z)]]); x = cv2.warpAffine(x, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT); return self.words((np.clip(x, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), f)

    def frame(self, i): return self.picture(i)                                               # it ends as it began: no wipe

    def words(self, o, f):
        im = Image.fromarray(o).convert('RGBA'); la = Image.new('RGBA', im.size); d = ImageDraw.Draw(la); a = max(1 - ease((f - 66) / 12), ease((f - self.n + 9) / 8)); ink = (43, 58, 110)
        if a > 0: d.multiline_text((W / 2, 1120), LINES[self.line], font=font('CoveredByYourGrace.ttf', 158), fill=(*ink, int(235 * a)), anchor='mm', align='center', spacing=6)
        d.text((W / 2, 1585), self.credit, font=fit(self.credit, 'DejaVuSansMono-Bold.ttf', 30, 860), fill=(60, 66, 92, 255), anchor='mm', stroke_width=4, stroke_fill=(240, 236, 226, 200)); return np.asarray(Image.alpha_composite(im, la).convert('RGB'))
