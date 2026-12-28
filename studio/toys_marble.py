"""ONE MARBLE LEFT, the marble film of `toys` (studio/toys_video.py, knob toy=marble): a carved board, seventy marbles over a floor that will not open,
nine in a bucket on a spring, and the tenth still up at the top with three hills to get over. It drops in as the song does; the bucket goes
down on the button; the floor opens.

Every marble is simulated in the carved shape (studio/toys/marble_run.py, marble_run.c): the hills are cut so high that about one start in three does not make it,
and of those that do the one that comes nearest to stopping is kept. The film starts as long before the drop as that run takes. The board is
a still (studio/toys/board.py, with and without its sun); glass, brass, shadows and the light through the glass are drawn by studio/toys/glass.c.

    python studio/toys_marble.py --height H.npy        (the cut board, for board.py)"""
import ctypes, math, random, sys, tempfile
from onewait import *
from ring_video import DROPS
sys.path.insert(0, os.path.join(HERE, 'toys'))
import marble_run as T
import knobs as K

GLASS = [('#3f8fe8', '#ffffff', '#0b2f9a'), ('#49c07a', '#ffe25a', '#0c6a34'), ('#e8a030', '#ffffff', '#b04a08'), ('#2fb9c4', '#ffffff', '#0a6f8a'), ('#8a5fe0', '#ffffff', '#4a1fa0'), ('#9fd4e8', '#ffc81f', '#1560c0'), ('#c4e4cc', '#2f9a3c', '#0f5aa8'), ('#5fb4ee', '#ff8a2c', '#0b3f9a')]
LAST = ('#f0180c', '#ff7a5a', '#c00808'); BRASS = (.60, .36, .11)
LINES = {'ten': 'it takes ten', 'one': 'one marble left'}


def lin(c): return np.array([(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))], np.float32)


class Video(Base):
    STYLE, AFTER = 'toys', 4.7

    def __init__(self, song_dir, seed, t0, t1):
        slug = os.path.basename(os.path.normpath(song_dir)); song = json.load(open(os.path.join(song_dir, 'song.json')))
        if slug not in DROPS: print('not rendered: no drop known for %s' % slug); sys.exit(3)
        first = max([a[1] for a in song.get('not_music') or ()] + [0]); self.drop = min(song['beat_times'], key=lambda b: abs(b - DROPS[slug])); self.o, self.fall, self.slat, self.hit, self.facts = T.film(seed, int(self.AFTER * FPS) + 4); t0 = self.drop - self.hit / FPS
        if t0 < first: print('not rendered: %.1f s before the drop, %.1f needed' % (self.drop - first, self.hit / FPS)); sys.exit(3)
        self.SECS = (1, self.drop - t0 + self.AFTER + .5); super().__init__(song_dir, seed, t0, self.drop + self.AFTER + 5)

    def plan(self, r):
        K.pick('toy', ['water', 'bands', 'marble'], r); self.line = K.pick('line', sorted(LINES), r); self.land = self.hit; self.n = min(self.a['n'], self.hit + int(self.AFTER * FPS), len(self.o) - 2); g = np.random.default_rng(self.seed); m = self.o.shape[1]; k = g.integers(0, len(GLASS), m); self.look = np.array([np.concatenate([lin(c) for c in (LAST if i == m - 1 else GLASS[k[i]])] + [[1.0 if i == m - 1 else g.choice([0, .8, 1, 1])]]) for i in range(m)], np.float32)
        # how each has turned: rolling along the wood under it, and spinning against the wall beside it
        q = np.linalg.qr(g.normal(size=(m, 3, 3)))[0]; self.turn = np.empty((self.n, m, 9), np.float32)
        for f in range(self.n):
            self.turn[f] = q.reshape(m, 9); d = self.o[f + 1] - self.o[f]; w = np.stack([-d[:, 1] / T.R * .7, d[:, 0] / T.R * .7, d[:, 2] * .8], 1); a = np.linalg.norm(w, axis=1) + 1e-9; u = w / a[:, None]; c, s = np.cos(a), np.sin(a); O = np.zeros(m); X = np.array([[O, -u[:, 2], u[:, 1]], [u[:, 2], O, -u[:, 0]], [-u[:, 1], u[:, 0], O]]).transpose(2, 0, 1); q = q @ (np.eye(3) + s[:, None, None] * X + (1 - c)[:, None, None] * (X @ X)).transpose(0, 2, 1)
        x = self.o[:, -1, 0].copy(); y = self.o[:, -1, 1].copy()
        for i in range(1, len(x)): x[i] = x[i - 1] + (x[i] - x[i - 1]) * .045; y[i] = y[i - 1] + (y[i] - y[i - 1]) * .045
        self.cam = []
        for f in range(self.n): u = ease((f - 36) / 70) * (1 - ease((f - self.hit + 34) / 40)); v = ease((f - self.hit - 6) / 34); z = 1 + .10 * u + .06 * v; hx, hy = 5.4 / z, 9.6 / z; self.cam.append((float(np.clip(5.4 + (x[f] - 5.4) * .04 * u, hx, 10.8 - hx)), float(np.clip(9.6 + (y[f] + 2.2 - 9.6) * .8 * u + .5 * v, hy, 1.05 + hy)), 100 * z))

    def rewind(self):
        d = os.path.join(HERE, 'toys', 'plates'); rd = lambda k: cv2.imread(os.path.join(d, 'board_%s.jpg' % k))[..., ::-1].astype(np.float32) / 255; A, B = rd('sun') ** 2.2, rd('shade') ** 2.2; h, w = A.shape[:2]; q = self.q = w / 10.8; la = Image.new('L', (w, h)); D = ImageDraw.Draw(la)      # burnt into the wood
        D.text((5.4 * q, 1.72 * q), LINES[self.line], font=font(HEAD, int(.98 * q)), fill=255, anchor='mm'); D.text((3.95 * q, 8.98 * q), self.credit, font=fit(self.credit, 'DejaVuSansMono-Bold.ttf', int(.30 * q), 5.7 * q), fill=255, anchor='mm'); la = np.asarray(la, np.float32) / 255; ed = np.roll(la, (2, 2), (0, 1)) - la; k = (la * .88)[..., None]; burn = np.float32((.055, .022, .008)); self.A, self.B = [np.ascontiguousarray(a * (1 - k) + burn * k + np.clip(ed, 0, 1)[..., None] * a * .35, np.float32) for a in (A, B)]
        self.cut = np.ascontiguousarray(cv2.GaussianBlur(cv2.resize(T.carve(100, pegs=False), (w, h)).astype(np.float32) / 255, (0, 0), 1.5), np.float32)
        src = os.path.join(HERE, 'toys', 'glass.c'); so = os.path.join(tempfile.gettempdir(), 'cq_glass_%d_%d.so' % (os.getuid(), int(os.path.getmtime(src) * 10)))
        if not os.path.exists(so): t = so + '.%d' % os.getpid(); subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', t, src, '-lm'], check=True); os.replace(t, so)
        self.L = ctypes.CDLL(so)

    def rods(self, f):
        """The bucket on its spring, and the six slats of the floor: x0 y0 x1 y1 r, colour, how high, how far down in a frame."""
        x, y, w, h = T.BUCKET; dy = float(self.fall[f + 1] - self.fall[f]); y += float(self.fall[f]); a, b, c = x - w / 2, x + w / 2, y + h; K_ = []; foot = 12.52; n = 9; P = [(x + (.42 if k % 2 else -.42), c + .06 + (foot - c - .06) * k / n) for k in range(n + 1)]
        K_ += [[*p, *q, .035, .46, .46, .50, .05, 0] for p, q in zip(P, P[1:])]; K_ += [[a, y, a, c, .065, *BRASS, .14, dy], [b, y, b, c, .065, *BRASS, .14, dy], [a, c, b, c, .075, *BRASS, .14, dy], [x, c + .05, x, c + .16, .16, *BRASS, .1, dy]]
        L = (T.BIN[2] - T.BIN[0]) / 6; t = float(self.slat[f]); K_ += [[T.BIN[0] + e * L + .03, T.BIN[3] + .05, T.BIN[0] + e * L + .03 + L * .93 * math.cos(t), T.BIN[3] + .05 + L * .93 * math.sin(t), .065, *BRASS, .14, 0] for e in range(6)]; return np.array(K_, np.float32)

    def picture(self, f):
        P = lambda a: np.ascontiguousarray(a, np.float32).ctypes.data_as(ctypes.POINTER(ctypes.c_float)); F = ctypes.c_float; p = self.o[f]; d = self.o[f + 1] - p; m = np.concatenate([p[:, :2], d[:, :2], np.full((len(p), 1), T.R), self.turn[f], self.look], 1).astype(np.float32); r = self.rods(f); out = np.empty((H, W, 3), np.float32); h, w = self.A.shape[:2]
        self.L.glass(P(self.cam[f]), W, H, P(self.A), P(self.B), P(self.cut), w, h, F(self.q), len(m), P(m), len(r), P(r), F(.5), out.ctypes.data_as(ctypes.POINTER(ctypes.c_float))); x = out * 1.08; g = cv2.resize(np.maximum(0, x - .85), (W // 4, H // 4), interpolation=cv2.INTER_AREA); x += cv2.resize(cv2.GaussianBlur(g, (0, 0), 5), (W, H)) * .4; x = np.where(x > .7, .7 + .3 * (1 - np.exp(-(x - .7) / .3)), x); return (np.clip(x, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)


if __name__ == '__main__' and '--height' in sys.argv: T.height(sys.argv[sys.argv.index('--height') + 1])
