#!/usr/bin/env python3
"""An old kind of game that turns into a real thing while it is being played (@retro.vibes.arcade, style `remade`).

    python studio/remade_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,60,200        (the stretch is the song's own drop, DROPS)

2026-12-27, Dylan: "retro arcade could be making videos of old games in a modern restyling". What the watched ones do (docs/brain/reviews/
2026-12-27-remade.md): a field of blocks behind walls with one small gap, one ball, nothing said; 63.6M and 21.7M views, and every one of them is
flat squares. Here the flat squares turn real cell by cell wherever the ball has been; on the drop it is in, one ball becomes hundreds, and
everything it was after falls off the wall. The path is the ball's own (studio/remade/wayin.py); the real wall is a small ray tracer
of our own (studio/remade/light.c): sun, shadows, one bounce, no Blender. CQ_RS=.5 draws it at half size for a look.
The second game, moth: studio/remade_moth.py.
No name, look, sound or character of any existing game. Knobs: game (the episode), level (where the gaps are), look (the materials and the light)."""
import tempfile
from onewait import *
from ring_video import DROPS
sys.path.insert(0, os.path.join(HERE, 'remade'))
import wayin as G, real

LOOKS = {'morning': dict(wall='#ece4d6', wall2='#dfd3c0', blocks=['#0b5a36', '#148046', '#3da345', '#84c23c'], stone='#43291b', ball='#ff4f1a', pad='#d8432f'),
         'evening': dict(wall='#cfd3dc', wall2='#bcc3d0', blocks=['#243b8f', '#2f62c4', '#39a0d8', '#8fd3e6'], stone='#e6dccb', ball='#ffb21e', pad='#e2a52b', sunlight='#ffb27a')}
FLAT = dict(bg=(9, 20, 14), cell=(12, 27, 18), wall=(88, 112, 96), blocks=[(24, 118, 58), (38, 158, 76), (78, 196, 92), (150, 224, 110)], ball=(240, 255, 226), pad=(240, 255, 226), text=(178, 240, 170))
LEAD = 14.4


def pixfont(size):
    """Pixelify Sans, from the kit's own file."""
    k = ('pix', size)
    if k not in _F:
        p = os.path.join(tempfile.gettempdir(), 'cq_pixelify.ttf')
        if not os.path.exists(p):
            from fontTools.ttLib import TTFont
            f = TTFont(os.path.join(HERE, 'animkit', 'kit', 'fonts', 'PixelifySans-700-normal.woff2')); f.flavor = None; f.save(p + '.%d' % os.getpid()); os.replace(p + '.%d' % os.getpid(), p)
        _F[k] = ImageFont.truetype(p, size)
    return _F[k]


from onewait import _F


class Video(Base):
    STYLE, AFTER = 'remade', 4.9; EDGE = (120, 150, 80)

    def __init__(self, song_dir, seed, t0, t1):
        slug = os.path.basename(os.path.normpath(song_dir)); song = json.load(open(os.path.join(song_dir, 'song.json')))
        if slug not in DROPS: print('not rendered: no drop known for %s' % slug); sys.exit(3)
        first = max([a[1] for a in song.get('not_music') or ()] + [0]); self.drop = min(song['beat_times'], key=lambda b: abs(b - DROPS[slug])); t0 = max(first, self.drop - LEAD)
        if self.drop - t0 < 9: print('not rendered: %.1f s before the drop' % (self.drop - t0)); sys.exit(3)
        self.SECS = (1, self.drop - t0 + self.AFTER + .5); super().__init__(song_dir, seed, t0, self.drop + self.AFTER + 5)

    def plan(self, r):
        self.game = K.pick('game', ['wayin'], r); self.level = K.pick('level', sorted(G.LEVELS), r); self.look = K.pick('look', sorted(LOOKS), r); self.land = int(round((self.drop - self.t0) * FPS)); self.n = min(self.a['n'], self.land + int(self.AFTER * FPS)); D, n = self.land, self.n; lv = self.level
        self.path, last, f1 = G.find(lv, D, self.seed); fr, when, self._way, left, f2 = G.crowd(lv, last, D, n, self.seed); self.grid, self.room, self.gaps = G.board(lv); self.when = when; self.facts = dict(blocks=int((self.grid == 2).sum()), **f1, **f2)
        g = np.random.default_rng(self.seed); jj = np.arange(G.GH)[:, None]; self.shade = np.clip(3.6 - (jj - 7) / 26 * 3.6 + g.normal(0, .33, self.grid.shape), 0, 3.99).astype(int)
        self.balls = [self.path[f * G.Q][None] for f in range(D)] + [b[:, :2] for b in fr]; self.left = [int((self.grid == 2).sum())] * D + left
        # the paddle goes where the ball will come down
        y, x = self.path[::G.Q, 1], self.path[::G.Q, 0]; t = np.where(np.arange(len(y)) < f1['first'] * FPS + 4, x, G.GW * G.C / 2); t = np.concatenate([t, np.full(n + 9, G.GW * G.C / 2)])[:n]; p = [t[0]]
        for v in t[1:]: p.append(p[-1] + (v - p[-1]) * .34)
        self.pad = np.clip(np.array(p), G.PADW / 2, G.GW * G.C - G.PADW / 2)
        self.real = self.turn(D, n); self.cam = self.camera(D, n)

    def turn(self, D, n):
        """When each cell of the picture turns real: round the ball from the first gap on, wider and wider; the whole picture before the drop."""
        c = G.C; gw, gh = int(math.ceil(W / c)) + 1, int(math.ceil(H / c)) + 1; self.cx0, self.cy0 = G.OX % c - c, G.OY % c - c; yy, xx = np.mgrid[0:gh + 1, 0:gw + 1]; px, py = self.cx0 + (xx + .5) * c - G.OX, self.cy0 + (yy + .5) * c - G.OY
        at = np.full(px.shape, 1e9); f0 = int(self.facts['first'] * FPS); f1 = int(self.facts['second'] * FPS); j = np.random.default_rng(self.seed).random(px.shape)
        for f in range(f0, D):
            u = (f - f0) / max(1, f1 - f0); rad = 84 + 96 * min(1, u) if f < f1 else 180 + 2400 * ((f - f1) / 46.0) ** 1.7; x, y = self.path[f * G.Q]; hit = np.hypot(px - x, py - y) + 26 * j < rad; at[hit & (at > 1e8)] = f
        return at

    def camera(self, D, n):
        """Straight on through a long lens until everything is real; then in towards the last gap; back and round on the drop."""
        o = np.zeros((n, 7)); f1 = int(self.facts['second'] * FPS) + 40; gx = G.OX + (self.gaps[2][0][1] + 1) * G.C; gy = G.OY + (self.gaps[2][0][0] + .5) * G.C
        for f in range(n):
            u = ease((f - f1) / max(1, D - 6 - f1)); v = 1 - (1 - min(1, max(0, (f - D) / 26.0))) ** 3; w = max(0, f - D) / (n - D); x, y = 540 + (gx - 540) * .62 * u, 960 + (gy - 960) * .5 * u; h = 1920 - 470 * u; dist = 60 - 34 * u; yaw, pitch = .16 * u, .20 * u
            x += (540 - x) * v; y += (930 - y) * v; h += (1880 - h) * v; dist += (24 - dist) * v; yaw += (-.22 - yaw) * v + .10 * w; pitch += (.30 - pitch) * v - .05 * w; o[f] = x, y, dist, h, yaw, pitch, 0
        return o

    # ---- the real one
    PADX, PADT, ROWS = 8, 20, 104                                                          # the tracer's grid goes on past the board, for what flies

    def rewind(self):
        self.R = real.Real(LOOKS[self.look]); c = G.C / 100; g = self.grid; k = LOOKS[self.look]; q = np.random.default_rng(self.seed + 1); self.org = (c, (G.OX - 540) / 100 - self.PADX * c, (G.OY - 960) / 100 - self.PADT * c)
        A = np.zeros((self.ROWS, G.GW + 2 * self.PADX, 8), np.float32); B = A[self.PADT:self.PADT + G.GH, self.PADX:self.PADX + G.GW]; num = q.random(g.shape).astype(np.float32); cols = np.array([real.lin(x) for x in k['blocks']]); w = g == 1; B[w, 0] = c * 1.3; B[w, 1:4] = real.lin(k['stone']) * (.82 + .36 * num[w])[:, None]; B[w, 4] = real.WOOD; B[w, 5] = .018; B[w, 7] = .985; B[..., 6] = num
        b = g == 2; B[b, 0] = c * .92; self.tint = cols[self.shade] * (.88 + .24 * num)[..., None]; B[b, 1:4] = self.tint[b]; B[b, 4] = real.BLOCK; B[b, 5] = .034; self.cells = A; self.part = B; self.num = num; n = G.GW * G.GH
        ax = q.normal(0, 1, (n, 3)); self.ax = ax / np.linalg.norm(ax, axis=1)[:, None]; self.fly = np.stack([q.uniform(4, 13, n), q.uniform(1.6, 5.2, n), q.uniform(-1.2, 1.2, n), q.uniform(.6, 1.2, n)], 1)

    def off(self, k, t):
        """Where a block that was hit t seconds ago is: off the wall towards us, then down."""
        sp, up, side, lift = self.fly[k]; j, i = divmod(k, G.GW); c = G.C / 100; dx, dy = self._way[k]; z = c * .46 + max(0, up * t - 2.5 * t * t) + min(t * 6, 1) * .35; return np.array([(G.OX - 540) / 100 + (i + .5) * c + dx * 1.6 * t + side * t, (G.OY - 960) / 100 + (j + .5) * c + dy * 1.5 * t - 1.1 * t + 7.5 * t * t, z]), sp * t

    def solid(self, f):
        c = G.C / 100; k = LOOKS[self.look]; mv = []; col = real.lin(k['ball']) * 1.7; u0 = lambda b: ((G.OX + b[0] - 540) / 100, (G.OY + b[1] - 960) / 100, G.BR / 100 + .008); now, nxt = self.balls[f], self.balls[min(f + 1, self.n - 1)]
        for a, b in zip(now, nxt): p = u0(a); q = u0(b); mv.append(real.ball(p, (q[0] - p[0], q[1] - p[1], 0), G.BR / 100 + .006, col, real.LACQUER))
        w = self.when; gone = np.nonzero((w >= 0) & (w <= f))[0]; self.part[..., 0] = np.where((self.grid == 2) & (w.reshape(self.grid.shape) >= 0) & (w.reshape(self.grid.shape) <= f), 0, self.part[..., 0])
        for q in gone:
            t = (f - w[q]) / 30 + .01; p, a = self.off(q, t); p2, _ = self.off(q, t + 1 / 30)
            if p[1] < 11.5: mv.append(real.block(p, p2 - p, c * .475, c * .46, real.spin(self.ax[q], a), self.tint.reshape(-1, 3)[q], num=self.num.reshape(-1)[q], bev=.034))
        x = (G.OX + self.pad[f] - 540) / 100; mv.append(real.block((x, (G.OY + G.PADY + 11 - 960) / 100, .15), (0, 0, 0), .10, G.PADW / 200, [[0, 1, 0], [0, 0, 1], [1, 0, 0]], real.lin(k['pad']), real.LACQUER, bev=.05))
        ax, ay, d, h, yaw, pit, _ = self.cam[f]; s = float(os.environ.get('CQ_RS', 1)); im = self.R.draw(self.cells, self.org, mv, ((ax - 540) / 100, (ay - 960) / 100, d, h / 100, yaw, pit), f / 30, int(W * s) // 2 * 2, int(H * s) // 2 * 2, int(os.environ.get('CQ_AA', 3)), int(os.environ.get('CQ_GI', 8)), .36); return im if s == 1 else cv2.resize(im, (W, H), interpolation=cv2.INTER_LANCZOS4)

    # ---- the flat one
    def flat(self, f):
        c = G.C; im = np.empty((H, W, 3), np.uint8); im[:] = FLAT['bg']; g = self.grid
        def cell(i, j, col, m=1): x, y = int(G.OX + i * c), int(G.OY + j * c); im[y + m:y + int(c) - m, x + m:x + int(c) - m] = col
        for j in range(G.GH):
            for i in range(G.GW):
                if g[j, i] == 1: cell(i, j, FLAT['wall'])
                elif g[j, i] == 2 and not (0 <= self.when[j * G.GW + i] <= f): cell(i, j, FLAT['blocks'][self.shade[j, i]])
        s = 7; q = lambda v: int(round(v / s)) * s
        px = q(G.OX + self.pad[f] - G.PADW / 2); py = int(G.OY + G.PADY); im[py:py + 24, px:px + int(G.PADW)] = FLAT['pad']; x, y = self.balls[f][0]; x, y = q(G.OX + x), q(G.OY + y); 
        for k in range(5, 0, -1):                                                          # the last few places it was, fainter and fainter
            if f - k >= 0: a, b = self.balls[f - k][0]; a, b = q(G.OX + a), q(G.OY + b); im[b - 7:b + 7, a - 7:a + 7] = mix(FLAT['bg'], (120, 200, 120), .62 - .11 * k)
        im[y - 11:y + 11, x - 11:x + 11] = FLAT['ball']; return im

    def picture(self, f):
        if f < self.real.min(): o = self.flat(f)
        else:
            o = self.solid(f)
            if f < self.real.max() + 6:
                a = np.clip((f - self.real) / 5.0, 0, 1).astype(np.float32); c = int(G.C); m = np.repeat(np.repeat(a, c, 0), c, 1)[-int(self.cy0):, -int(self.cx0):][:H, :W, None]; e = 4 * m * (1 - m); o = self.flat(f) * (1 - m) + o * m + e * np.float32(self.EDGE) * .5
            o = np.clip(o, 0, 255).astype(np.uint8)
        return self.words(np.ascontiguousarray(o), f)

    def words(self, o, f):
        im = Image.fromarray(o); d = ImageDraw.Draw(im, 'RGBA'); u = ease((f - self.real.max() + 24) / 24.0); col = mix(FLAT['text'], (70, 44, 28), u); n = '{:,}'.format(self.left[f]); z = self.cam[f][3]; a = ease((f - self.land - 9) / 9) if f >= self.land else ease((z - 1700) / 180)
        if a > .02: d.text((W / 2, 236), n, font=pixfont(120), fill=(*col, int(255 * a)), anchor='mm')
        if f < 75: d.text((W / 2, 1478), 'one way in', font=pixfont(66), fill=mix(FLAT['bg'], FLAT['text'], 1 - ease((f - 62) / 12)), anchor='mm')
        d.text((W / 2, 1560), self.credit, font=fit(self.credit, 'DejaVuSansMono-Bold.ttf', 30, 860), fill=mix((150, 200, 150), (72, 46, 30), u), anchor='mm', stroke_width=int(round(5 * u)), stroke_fill=mix(FLAT['bg'], (238, 228, 210), u)); return np.asarray(im)

    def frame(self, i):
        o = self.picture(i)
        if i >= self.n - 7:                                                                # the flat board comes back, cell by cell: the replay starts on it
            if self.first is None: self.first = self.picture(0).astype(np.float32)
            a = (i - (self.n - 7) + 1) / 8.0; m = (np.random.default_rng(3).random(self.real.shape) < a).astype(np.float32); c = int(G.C); m = np.repeat(np.repeat(m, c, 0), c, 1)[-int(self.cy0):, -int(self.cx0):][:H, :W, None]; o = (o * (1 - m) + self.first * m).astype(np.uint8)
        return o


if __name__ == '__main__':
    if K.pick('game', ['wayin', 'moth'], random.Random(int(sys.argv[2]))) == 'moth': sys.modules['remade_video'] = sys.modules['__main__']; from remade_moth import Video
    main(Video)
