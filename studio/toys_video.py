#!/usr/bin/env python3
"""A toy everybody had, close up, doing the one thing it did (@nostalgia.hub.vhs, style `toys`). First: the water ring toy, one ring left.

    python studio/toys_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,60,200        (the stretch is the song's own drop, DROPS)

2026-12-27, Dylan: "nostalgia should make it all abt different toys that people remember". What the watched ones do (docs/brain/reviews/
2026-12-27-remade.md): the toy fills the frame and is already going at frame 0, one short line, nothing explained; the same toy at 2M views in six
seconds is the ring that will not go on. Every ring is on a peg but one. It comes down on the tip and slides off, press after press; it goes on as
the song drops; then somebody presses once more. The rings are simulated (studio/toys/water.py, rings.c), the toy is a still made once in Blender
(studio/toys/plate.py, kept in studio/toys/plates), the rings, bubbles and moving light are drawn over it by studio/toys/glow.c: no Blender here.
No name, logo or character on it. Knobs: toy (the episode), colour, line."""
import ctypes, tempfile
from onewait import *
from ring_video import DROPS
sys.path.insert(0, os.path.join(HERE, 'toys'))
import water as T

COLOURS = {'sun': ('#ff3d2e', ['#19b7c9', '#ffd21f', '#ff7a1c', '#ffffff', '#2f7bff', '#ffd21f', '#ff5fa8']), 'pink': ('#ffd21f', ['#2fd3b2', '#ffffff', '#ff7a1c', '#2f7bff', '#ff5fa8', '#ffffff', '#2fd3b2'])}      # the last ring; the others, left peg then right
LINES = {'never': 'the last one\nnever goes on', 'left': 'one ring left'}
TOYS = ['water', 'bands', 'marble']
CAM = (0.0, 4.35, 48.0, 9.9); LEAD_BEATS = 23


def lin(c): return np.array([(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))], np.float32)


class Video(Base):
    STYLE, AFTER = 'toys', 5.6

    def __init__(self, song_dir, seed, t0, t1):
        slug = os.path.basename(os.path.normpath(song_dir)); song = json.load(open(os.path.join(song_dir, 'song.json')))
        if slug not in DROPS: print('not rendered: no drop known for %s' % slug); sys.exit(3)
        first = max([a[1] for a in song.get('not_music') or ()] + [0]); self.drop = min(song['beat_times'], key=lambda b: abs(b - DROPS[slug])); t0 = max(first, self.drop - 12.6)
        if self.drop - t0 < 11: print('not rendered: %.1f s before the drop' % (self.drop - t0)); sys.exit(3)
        self.SECS = (1, self.drop - t0 + self.AFTER + .5); super().__init__(song_dir, seed, t0, self.drop + self.AFTER + 5)

    def plan(self, r):
        D = self.land = int(round((self.drop - self.t0) * FPS)); n = self.n = min(self.a['n'], D + int(self.AFTER * FPS)); near = lambda f: min(self.B, key=lambda b: abs(b - f)); self.toy = K.pick('toy', TOYS, r); self.colour = K.pick('colour', ['sun'], r); self.line = K.pick('line', sorted(LINES), r)
        press = [-18, near(82), near(180), near(D - 98)]; last = near(D + 98); s = None
        for k in range(8):
            s = T.story(self.seed + 100 * k, press, D, last, n + 30, tries=150)
            if s: break
        if not s: print('not rendered: the ring never went on'); sys.exit(3)
        o, jets, f = s; sh = f['land'] - D; o = o[max(0, sh):] if sh > 0 else np.concatenate([np.repeat(o[:1], -sh, 0), o]) if sh < 0 else o; self.o = o[:n + 2]; self.jets = [[j[0] - sh / 30] + list(j[1:]) for j in jets]; self.facts = dict(touch=f['touch'], moved=sh, off=f['off'], presses=[round(j[0], 2) for j in self.jets])
        self.press = [j[0] * 30 for j in self.jets[:-3]] + [self.jets[-3][0] * 30, self.jets[-1][0] * 30]; g = np.random.default_rng(self.seed); self.bub = []
        for j in self.jets:                                                                 # the air a press lets go: from the hole, up the jet, and out at the top
            for _ in range(int(16 + j[3] * .7)): self.bub.append((j[0] + g.exponential(.16), j[1] * .3 + g.normal(0, .10), j[2], g.normal(0, .28), g.uniform(-.7, .9), float(np.clip(g.lognormal(-2.75, .5), .025, .19)), g.uniform(3.4, 6.2), g.uniform(0, 6.3), min(3.2, j[3] * .09)))

    def rewind(self):
        d = os.path.join(HERE, 'toys', 'plates'); rd = lambda k: cv2.imread(os.path.join(d, '%s_%s.jpg' % (self.colour, k)))[..., ::-1].astype(np.float32) / 255; self.up, self.dn = rd('up') ** 2.2, rd('down') ** 2.2; src = os.path.join(HERE, 'toys', 'glow.c'); so = os.path.join(tempfile.gettempdir(), 'cq_glow_%d_%d.so' % (os.getuid(), int(os.path.getmtime(src) * 10)))
        if not os.path.exists(so): t = so + '.%d' % os.getpid(); subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', t, src, '-lm'], check=True); os.replace(t, so)
        la = Image.new('L', (W, H)); ImageDraw.Draw(la).text((W / 2, 1436), self.credit, font=fit(self.credit, 'DejaVuSansMono-Bold.ttf', 31, 830), fill=255, anchor='mm'); la = np.asarray(la, np.float32)[..., None] / 255 * .86; self.up, self.dn = [q * (1 - la) + np.float32((.13, .05, .0)) * la for q in (self.up, self.dn)]      # printed on the toy
        self.G = ctypes.CDLL(so); k = H / 2 / CAM[3]; X = lambda x: W / 2 + x * k; Y = lambda y: H / 2 - (y - CAM[1]) * k; self.box = (int(X(-T.W) - 6), int(Y(T.HT + .1) - 4), int(X(T.W) + 6), int(Y(0) + 8)); a, b = COLOURS[self.colour]; self.col = np.array([lin(c) for c in b + [a]]); x0, y0, x1, y1 = self.box; self.px = k
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); self.wx, self.wy = (xx - W / 2) / k, CAM[1] - (yy - H / 2) / k; self.xx, self.yy = xx, yy; e = np.minimum(np.minimum(xx - x0, x1 - xx), yy - y0) / 26.0; self.edge = np.clip(e, 0, 1); fx, fy = np.mgrid[0:H, 0:W][::-1].astype(np.float32); s = np.exp(-(((fx - 250) * .82 + (fy - 520) * .57) / 60) ** 2) * .5 + np.exp(-(((fx - 250) * .82 + (fy - 520) * .57 - 150) / 26) ** 2) * .35; self.shine = (s * np.clip((fx - x0 - 20) / 60, 0, 1) * np.clip((x1 - 20 - fx) / 60, 0, 1) * np.clip((fy - y0 - 30) / 60, 0, 1) * np.clip((y1 - 200 - fy) / 420, 0, 1))[..., None] * .10

    def down(self, f):
        """How far the button is in."""
        return max([0.0] + [min(1, (f - p + 2) / 2.0) if f < p + 3 else max(0, 1 - (f - p - 3) / 6.0) for p in self.press if f >= p - 2 and f < p + 12])

    def picture(self, f):
        t = f / 30; P_ = lambda a: np.ascontiguousarray(a, np.float32).ctypes.data_as(ctypes.POINTER(ctypes.c_float)); F_ = ctypes.c_float; x0, y0, x1, y1 = self.box; w, h = x1 - x0, y1 - y0; b = self.down(f); im = self.up.copy(); bx = (slice(1480, 1885), slice(600, 1010))
        if b: im[bx] = self.up[bx] * (1 - b) + self.dn[bx] * b
        # the jet bends what is behind it, the light swims
        sx = np.zeros((h, w), np.float32); sy = np.zeros_like(sx)
        for j in self.jets:
            u = t - j[0]
            if 0 < u < 1.6: a = min(1, u / .06) * math.exp(-u / .5) * j[3] * .075; sg = .7 + .16 * self.wy; m = np.exp(-.5 * ((self.wx - j[1] - j[2] * self.wy) / sg) ** 2) * a; sx += m * np.sin(self.wy * 5.1 - u * 30 + self.wx * 2); sy += m * np.cos(self.wy * 4.3 - u * 26 + self.wx * 3.1)
        sx += .9 * np.sin(self.wy * 1.7 + t * 1.6); sub = cv2.remap(im, self.xx + sx * self.edge, self.yy + sy * self.edge, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        a, c = self.o[f], self.o[min(f + 1, len(self.o) - 1)]; R = np.ascontiguousarray(np.concatenate([a, c - a, self.col], 1), np.float32); lt = np.array([3.1, 2.75, 2.15, .62, .82, .98, .16, .50, .56], np.float32); out = np.zeros((h, w, 4), np.float32); cau = np.zeros((h, w), np.float32); cam = np.array(CAM, np.float32)
        self.G.rings(P_(cam), W, H, x0, y0, x1, y1, 3, len(R), P_(R), len(T.PEGS), P_(T.PEGS), F_(T.RM), F_(T.RP), F_(t), F_(.5), P_(lt), out.ctypes.data_as(ctypes.POINTER(ctypes.c_float)), cau.ctypes.data_as(ctypes.POINTER(ctypes.c_float)))
        sub *= 1 + (.16 * (cau - .3) * self.edge)[..., None]; A = out[..., 3:]; s = cv2.GaussianBlur(np.roll(A[..., 0], 16, 0), (0, 0), 16); sub *= (1 - .22 * s)[..., None]; ring = out[..., :3] * .52; lum = ring / np.maximum(A, 1e-3); lum = 1 - np.exp(-1.25 * lum); sub = sub * (1 - A) + lum * A
        B = []
        for tb, x, ln, v, z, r, up, ph, kick in self.bub:
            u = t - tb
            if u <= 0: continue
            y = .1 + up * u + kick * (1 - math.exp(-u * 3)) / 1.0
            if y > T.HT - .05: continue
            B.append((x + v * min(u, 1.2) + ln * y + .10 * math.sin(ph + u * 9) * min(1, u * 3), y, z, r * min(1, .4 + u * 3), (up + 3 * kick * math.exp(-u * 3)) / 60))
        if B: q = np.array(B, np.float32); ad = np.zeros((h, w), np.float32); dk = np.ones((h, w), np.float32); self.G.bubbles(P_(cam), W, H, x0, y0, x1, y1, len(q), P_(q), ad.ctypes.data_as(ctypes.POINTER(ctypes.c_float)), dk.ctypes.data_as(ctypes.POINTER(ctypes.c_float))); sub = sub * dk[..., None] + ad[..., None] * np.float32((.80, .95, .98)) * .8
        im[y0:y1, x0:x1] = sub; im += self.shine * np.float32((1, .97, .9)); g = cv2.resize(np.maximum(0, im - .72), (W // 4, H // 4), interpolation=cv2.INTER_AREA); im += cv2.resize(cv2.GaussianBlur(g, (0, 0), 7), (W, H)) * .35
        # the hand that holds it: it breathes, and gives a little when the button goes in
        z = 1.012 + .03 * ease(f / self.land) + .012 * b * 0; dx = 2.2 * math.sin(t * .9) + 1.2 * math.sin(t * 2.3); dy = 2.0 * math.sin(t * .7 + 1) + 5.0 * b; M = np.float32([[z, 0, W / 2 * (1 - z) + dx], [0, z, H * .55 * (1 - z) + dy]]); im = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT); return self.words((np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), f)

    def words(self, o, f):
        im = Image.fromarray(o).convert('RGBA'); la = Image.new('RGBA', im.size); d = ImageDraw.Draw(la); a = 1 - ease((f - 80) / 14)
        if a > 0: d.multiline_text((W / 2, 520), LINES[self.line], font=font(HEAD, 82), fill=(255, 255, 255, int(255 * a)), anchor='mm', align='center', spacing=12, stroke_width=5, stroke_fill=(6, 60, 60, int(150 * a)))
        return np.asarray(Image.alpha_composite(im, la).convert('RGB'))


if __name__ == '__main__':
    import importlib; toy = K.pick('toy', TOYS, random.Random(int(sys.argv[2]))); K.FORCED['toy'] = toy          # each film asks again, with the whole menu: the nightly reads the last one asked
    if toy != 'water': Video = importlib.import_module('toys_' + toy).Video
    main(Video)
