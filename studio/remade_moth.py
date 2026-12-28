"""IT EATS THE LIGHT, the maze film of `remade` (studio/remade_video.py, knob game=moth): a white moth, a maze of small lamps, three bats that will not
go where it is lit. Our own animals, maze, colours and rule (studio/remade/moth.py): eating is what opens the dark behind it. The big lamp is
reached on the song's drop, one swell of light, and the bats have nowhere to be."""
import math, random
from onewait import *
import moth as Q, real
import knobs as K
from remade_video import Video as Board, pixfont, DROPS

OX, OY = 48, 322; LOOK = dict(wall='#d8c8b8', wall2='#c2ae9f', sunlight='#a9bfe6', sun=.17, sky='#4a5a86', skyk=.085, room='#1a1424', roomk=.3, exposure=.95, panes=(-6.9, 6.9, -11.5, 12.5, [.95], [-6.2, 4.75], .14), plant=(4.3, -8.0))
BRICK, BRICK2 = '#a5627c', '#bd7d88'; AMBER = np.array([1.0, .50, .15])
F = dict(bg=(12, 8, 17), lit=(38, 24, 30), wall=(96, 58, 78), wall2=(80, 47, 66), bulb=(255, 196, 96), off=(116, 92, 74), moth=(250, 240, 220), bat=(158, 122, 210), eye=(190, 255, 110), text=(255, 214, 150))
MOTH = [['..a.......a..', '...a.....a...', '....a.o.a....', 'www..ooo..www', 'wwwwwooowwwww', 'wwwwwooowwwww', '.wwwwooowwww.', '..www.o.www..', '.....ooo.....', '.....ooo.....', '......o......'],
        ['..a.......a..', '...a.....a...', '....a.o.a....', '.....ooo.....', '...wwooowww..', '..wwwooowww..', '..wwwooowww..', '..ww..o..ww..', '..w..ooo..w..', '.....ooo.....', '......o......']]
BAT = [['....b...b....', '....bb.bb....', '....bebeb....', 'bb...bbb...bb', 'bbbbbbbbbbbbb', '.bbbbbbbbbbb.', '.b.bbbbbbb.b.', '.....bbb.....', '......b......'], ['....b...b....', '....bb.bb....', '....bebeb....', '.....bbb.....', '...bbbbbbb...', '..bbbbbbbbb..', '..bb.bbb.bb..', '..b..bbb..b..', '......b......']]
ONE = lambda M, a, M2=None: a @ M


class Video(Board):
    AFTER = 4.6; EDGE = (190, 130, 60)

    def __init__(self, song_dir, seed, t0, t1):
        slug = os.path.basename(os.path.normpath(song_dir)); song = json.load(open(os.path.join(song_dir, 'song.json')))
        if slug not in DROPS: print('not rendered: no drop known for %s' % slug); sys.exit(3)
        first = max([a[1] for a in song.get('not_music') or ()] + [0]); self.drop = min(song['beat_times'], key=lambda b: abs(b - DROPS[slug])); h = 30 / float(song['tempo']); h = h if h > .195 else h * 1.5; self.steps = min(int(14.6 / h), int((self.drop - first) / h)); self.half = h
        if self.steps * h < 9: print('not rendered: %.1f s before the drop' % (self.drop - first)); sys.exit(3)
        t0 = self.drop - self.steps * h; self.SECS = (1, self.drop - t0 + self.AFTER + .5); Base.__init__(self, song_dir, seed, t0, self.drop + self.AFTER + 5)

    def plan(self, r):
        D = self.land = int(round((self.drop - self.t0) * FPS)); n = self.n = min(self.a['n'], D + int(self.AFTER * FPS)); K.pick('game', ['moth'], r); self.look = 'night'
        link, lamp, m, bats, eaten, facts = Q.find(self.seed, self.steps); self.link, self.lamp = link, lamp; g = np.random.default_rng(self.seed); more = 9; m2, b2 = Q.flee(link, lamp, m, bats, more, random.Random(self.seed)); D_ = Q.far(link, lamp)
        while len(m2) < self.steps + 30: m2.append(min(link[m2[-1]], key=lambda o: D_[o]) if D_[m2[-1]] > 1 else m2[-1])
        self.facts = dict(facts, places=len(link)); self.m, self.b = m2, b2; self.up = self.steps + more
        P = lambda p: np.array([OX + (p[0] * 4 + 2.5) * Q.C, OY + (p[1] * 4 + 2.5) * Q.C]); fine = 12                      # the path in px, corners rounded
        def path(ps):
            a = np.array([P(p) for p in ps]); t = np.arange(0, (len(ps) - 1) * fine + 1) / fine; i = np.minimum(t.astype(int), len(ps) - 2); u = (t - i)[:, None]; q = a[i] * (1 - u) + a[i + 1] * u; k = np.hanning(9)[1:-1]; k /= k.sum(); return np.stack([np.convolve(np.pad(q[:, c], 3, mode='edge'), k, 'valid') for c in (0, 1)], 1)
        at = lambda q, f: q[min(len(q) - 1, int(f / FPS / self.half * fine))] * (1 - (f / FPS / self.half * fine) % 1) + q[min(len(q) - 1, int(f / FPS / self.half * fine) + 1)] * ((f / FPS / self.half * fine) % 1); mp = path(m2); bp = [path(b) for b in b2]
        self.mx = np.array([at(mp, f) for f in range(n + 3)]); self.bx = [np.array([at(q, f) for f in range(n + 3)]) for q in bp]
        def heading(x):
            d = np.gradient(x, axis=0); a = np.zeros(len(x)); c = math.atan2(d[0, 1], d[0, 0]) if np.hypot(*d[0]) > .5 else -math.pi / 2
            for i in range(len(x)):
                j = min(i + 3, len(x) - 1)
                if np.hypot(*d[j]) > 1.0: w = math.atan2(d[j, 1], d[j, 0]); c += ((w - c + math.pi) % (2 * math.pi) - math.pi) * .30
                a[i] = c
            return a
        self.mh = heading(self.mx); self.bh = [heading(b) for b in self.bx]; self.wake = [next((k for k in range(1, len(b)) if b[k] != b[0]), 999) - 2 for b in self.b]
        # the lamps: one in every place and one between; each goes when the moth is on it, and comes back when the light reaches it
        L = [tuple(P(p)) for p in link if p != lamp] + [tuple((P(p) + P(q)) / 2) for p in link for q in link[p] if p < q]; self.lampx = P(lamp); L = np.array(sorted(L)); self.L = L; d = np.hypot(L[:, None, 0] - self.mx[None, :D + 1, 0], L[:, None, 1] - self.mx[None, :D + 1, 1]) < 20; self.go = np.where(d.any(1), d.argmax(1), 10 ** 6); self.back = D + 4 + (np.hypot(*(L - self.lampx).T) / 26).astype(int)
        lit = np.array([[(self.go > f) | (f >= self.back)] for f in range(n)])[:, 0]; self.lit = lit; self.count = lit.sum(1); self.facts['lamps'] = len(L); self.grid = Q.cells(link); self.first_ = int(2.2 * self.half * FPS * 2); self.real = self.turn(D, n); self.cam = self.camera(D, n)

    def turn(self, D, n):
        c = Q.C; gw, gh = int(math.ceil(W / c)) + 1, int(math.ceil(H / c)) + 1; self.cx0, self.cy0 = OX % c - c, OY % c - c; yy, xx = np.mgrid[0:gh + 1, 0:gw + 1]; px, py = self.cx0 + (xx + .5) * c, self.cy0 + (yy + .5) * c; at = np.full(px.shape, 1e9); j = np.random.default_rng(self.seed).random(px.shape); f0, f1 = 50, 165
        for f in range(f0, D): u = (f - f0) / (f1 - f0); rad = 80 + 150 * min(1, u) if f < f1 else 230 + 2400 * ((f - f1) / 50.0) ** 1.7; hit = np.hypot(px - self.mx[f, 0], py - self.mx[f, 1]) + 26 * j < rad; at[hit & (at > 1e8)] = f
        return at

    def camera(self, D, n):
        o = np.zeros((n, 7)); q = self.mx.copy()
        for i in range(1, len(q)): q[i] = q[i - 1] + (q[i] - q[i - 1]) * .035
        for f in range(n):
            u = ease((f - 215) / (D - 60.0 - 215)); v = 1 - (1 - min(1, max(0, (f - D + 2) / 30.0))) ** 3; w = max(0, f - D) / (n - D); x = 540 + (q[f, 0] - 540) * .45 * u; y = 960 + (q[f, 1] - 960) * .45 * u - 30 * u; h = 1920 - 470 * u; d = 60 - 32 * u; yaw, pit = .10 * u, .17 * u
            x += (540 - x) * v; y += (905 - y) * v; h += (1900 - h) * v; d += (24 - d) * v; yaw += (-.20 - yaw) * v + .10 * w; pit += (.27 - pit) * v - .05 * w; o[f] = x, y, d, h, yaw, pit, 0
        return o

    # ---- the real one
    def rewind(self):
        self.R = real.Real(LOOK); c = Q.C / 100; q = np.random.default_rng(self.seed + 1); g = self.grid; self.org = (c, (OX - 540) / 100 - self.PADX * c, (OY - 960) / 100 - self.PADT * c); A = np.zeros((self.ROWS, Q.GW + 2 * self.PADX, 8), np.float32); B = A[self.PADT:self.PADT + Q.GH, self.PADX:self.PADX + Q.GW]; num = q.random(g.shape).astype(np.float32); w = g == 1
        B[w, 0] = c * 1.15; B[w, 1:4] = (real.lin(BRICK) * (1 - num[w][:, None]) + real.lin(BRICK2) * num[w][:, None]); B[w, 4] = real.BLOCK; B[w, 5] = .03; B[w, 7] = 1.0; B[..., 6] = num; self.cells = A

    def body(self, x, y, z, a, tilt=0.0, size=1.0):
        """A thing's own axes: ahead, right, up; and a way to put a part on it."""
        X = np.array([math.cos(a), math.sin(a), 0]); Y = np.array([-math.sin(a), math.cos(a), 0]); Z = np.array([0, 0, 1.0]); M = np.array([X, Y, Z]); o = np.array([x, y, z])
        def put(p, abc, col, mat, turn=0.0, roll=0.0, num=0.0):
            t = np.array([[math.cos(turn), math.sin(turn), 0], [-math.sin(turn), math.cos(turn), 0], [0, 0, 1]]); r = np.array([[1, 0, 0], [0, math.cos(roll), math.sin(roll)], [0, -math.sin(roll), math.cos(roll)]]); N = t @ r; return real.egg(o + size * (np.array(p) @ M), self.v, *(size * np.array(abc)), N @ M, col, mat, num)
        return put

    def moth(self, f):
        x, y = self.mx[f]; full = min(1, (1 - self.count[min(f, self.land)] / len(self.L)) / .55); t = f / 30; a = self.mh[f]; z = .30 + .05 * math.sin(t * 9); after = max(0, f - self.land) / 30; s = 1.32 + .16 * full + .1 * ease(after * 2); d = self.mx[f + 1] - self.mx[f]; self.v = (d[0] / 100, d[1] / 100, 0); put = self.body((x - 540) / 100, (y - 960) / 100, z, a, size=s); wh = np.array([1.2, 1.13, 1.03]) * (1 - .38 * ease(after * 2)); O = []
        O += [put((-.13, 0, 0), (.17, .105 + .02 * full, .10), AMBER * (.10 + 1.5 * full) + .25 * wh, real.GLOW if full > .12 else real.FUR), put((-.04, 0, .03), (.10, .112, .10), wh, real.FUR, num=.3), put((.05, 0, .035), (.10, .125, .11), wh, real.FUR, num=.6), put((.165, 0, .03), (.072, .078, .07), wh * .96, real.FUR, num=.9)]
        O += [put((.205, k * .052, .045), (.030, .026, .032), (.012, .01, .014), real.LACQUER) for k in (-1, 1)]; fl = math.sin(t * 2 * math.pi * 6.4) * .62 + .12
        for k in (-1, 1):
            c, s_ = math.cos(fl), math.sin(fl); O.append(put((.045, k * (.07 + .165 * c), .05 + .165 * s_), (.125, .185, .014), wh * [.97, .93, .85], real.FUR, turn=k * .30, roll=k * fl, num=.2 + k * .1)); O.append(put((-.11, k * (.06 + .125 * c), .035 + .12 * s_), (.10, .14, .012), wh * [.93, .87, .80], real.FUR, turn=-k * .42, roll=k * fl, num=.5 + k * .1))
            O.append(put((.045, k * (.07 + .19 * c), .066 + .19 * s_), (.030, .034, .006), (.42, .26, .20), real.FUR, turn=k * .3, roll=k * fl))                                        # a spot on each wing
            for j in range(6): u = .03 + .034 * j; O.append(put((.215 + u * .80, k * (.03 + u * .72), .06), (.018, .034 * (1 - abs(j - 2.2) / 5), .006), (.62, .47, .32), real.FUR, turn=k * .72))
        glow = .05 + .75 * full + .6 * ease(after * 2); return O, real.light(((x - 540) / 100, (y - 960) / 100, z + .42), AMBER * [1, 1.3, 2.4] * (.18 + glow) * .25, 2.0, .10)

    def bat(self, i, f):
        x, y = self.bx[i][f]; k = f / FPS / self.half; up = max(0, k - self.up - i * .8) * self.half; awake = k >= self.wake[i] or f > self.land; a = self.bh[i][f]; z = .32; t = f / 30 + i * .37; d = self.bx[i][f + 1] - self.bx[i][f]
        if up: x += (x - 540 + 60 * (i - 1)) * .7 * up; y -= 520 * up * up + 160 * up; z += 1.5 * up; a = a + ((-math.pi / 2 - a + math.pi) % (2 * math.pi) - math.pi) * min(1, up * 3); d = d + [0, -(1040 * up + 160) / 30]
        if y < -260: return []
        self.v = (d[0] / 100, d[1] / 100, 0); put = self.body((x - 540) / 100, (y - 960) / 100, z + .04 * math.sin(t * 8), a, size=1.32); C = np.array([.30, .20, .42]); O = [put((-.05, 0, 0), (.15, .095, .09), C, real.FUR, num=.1), put((.09, 0, .02), (.085, .085, .08), C * 1.15, real.FUR, num=.4)] + [put((.135, s * .062, .06), (.062, .026, .03), C * 1.5, real.FUR, turn=s * .55) for s in (-1, 1)]
        fl = (math.sin(t * 2 * math.pi * 4.6) * .55 + .1) if awake else 1.25
        Mx = np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]]); o3 = np.array([(x - 540) / 100, (y - 960) / 100, z + .04 * math.sin(t * 8)])
        for s in (-1, 1):                                                                 # skin between long fingers: a shoulder, a wrist, a tip, and a scalloped edge
            g = fl * .55 - .2; E = lambda p: o3 + 1.32 * (np.array(p, float) @ Mx); wr = np.array([.13, s * (.05 + .22 * math.cos(fl)), .03 + .22 * math.sin(fl)]); tp = wr + [-.06, s * .26 * math.cos(g), .26 * math.sin(g)]; sh = np.array([.05, s * .05, .03]); hip = np.array([-.17, s * .04, .01]); f1 = wr + [-.27, s * .10 * math.cos(g), .10 * math.sin(g)]; f2 = wr + [-.22, s * .21 * math.cos(g), .2 * math.sin(g)]; n1 = (hip + f1) / 2 + [.07, 0, 0]; n2 = (f1 + f2) / 2 + [.07, 0, 0]; n3 = (f2 + tp) / 2 + [.05, 0, 0]
            for A3, B3, C3, kk in ((sh, wr, n1, 1), (sh, n1, hip, .9), (wr, n1, f1, .92), (wr, f1, n2, 1.05), (wr, n2, f2, .92), (wr, f2, n3, 1.05), (wr, n3, tp, .92)): O.append(real.flap(E(A3), E(B3), E(C3), self.v, C * 1.1 * kk, real.FUR, .3))
            for A3, B3 in ((sh, wr), (wr, tp)): m3 = (A3 + B3) / 2; dv = B3 - A3; O.append(put(m3 + [0, 0, .006], (np.linalg.norm(dv[:2]) / 2 + .012, .015, .015), C * 1.5, real.FUR, turn=math.atan2(dv[1], dv[0])))
            if awake: O.append(put((.158, s * .036, .055), (.030, .030, .030), (2.0, 3.4, .5), real.GLOW))
        return O

    def solid(self, f):
        mv, lt = [], []; X = lambda x: (x - 540) / 100; Y = lambda y: (y - 960) / 100
        for (x, y), on, bk in zip(self.L, self.lit[f], self.back):
            k = 1.0 if f < self.land else min(1, max(0, (f - bk) / 6)) if f >= bk else 1.0
            if on: mv.append(real.ball((X(x), Y(y), .12), (0, 0, 0), .050, AMBER * [1, 1.15, 1.2] * 3.2 * k, real.GLOW)); lt.append(real.light((X(x), Y(y), .16), AMBER * .062 * k, 1.05, .05))
            mv.append(real.egg((X(x), Y(y), .03), (0, 0, 0), .05, .05, .035, np.eye(3), (.20, .15, .10), real.LACQUER))
        u = max(0, f - self.land) / 30; big = ease(u / .75) * (1 - .10 * ease((u - .75) / .8)); x, y = X(self.lampx[0]), Y(self.lampx[1]); mv.append(real.egg((x, y, .07), (0, 0, 0), .20, .20, .08, np.eye(3), (.55, .36, .12), real.METAL)); mv.append(real.ball((x, y, .34), (0, 0, 0), .235, AMBER * [1, 1.35, 2.2] * (.22 + 5.2 * big), real.GLOW)); lt.append(real.light((x, y, .5), AMBER * .10, 1.2, .24))
        if big > 0: lt.append(real.light((x, y, 1.25), np.array([1, .64, .32]) * 4.6 * big, 0, .13))
        m, l = self.moth(f); mv += m; lt.append(l)
        for i in range(len(self.bx)):
            b = self.bat(i, f); mv += b
            if len(b) > 12: x, y = self.bx[i][f]; a = self.bh[i][f]; lt.append(real.light((X(x) + .30 * math.cos(a), Y(y) + .30 * math.sin(a), .42), np.array([.55, 1.0, .25]) * .016, .8, .05))      # eye-shine
        ax, ay, d, h, yaw, pit, _ = self.cam[f]; s = float(os.environ.get('CQ_RS', 1)); im = self.R.draw(self.cells, self.org, mv, (X(ax), Y(ay), d, h / 100, yaw, pit), f / 30, int(W * s) // 2 * 2, int(H * s) // 2 * 2, int(os.environ.get('CQ_AA', 3)), int(os.environ.get('CQ_GI', 7)), .36, lights=lt); return im if s == 1 else cv2.resize(im, (W, H), interpolation=cv2.INTER_LANCZOS4)

    # ---- the flat one
    def sprite(self, im, rows, x, y, a, cols, s=6):
        q = int(round((a + math.pi / 2) / (math.pi / 2))) % 4; g = np.rot90(np.array([list(r) for r in rows]), -q); h, w = g.shape; x0, y0 = int(round((x - w * s / 2) / s)) * s, int(round((y - h * s / 2) / s)) * s
        for j in range(h):
            for i in range(w):
                if g[j, i] != '.': im[max(0, y0 + j * s):y0 + j * s + s, max(0, x0 + i * s):x0 + i * s + s] = cols[g[j, i]]

    def flat(self, f):
        c = int(Q.C); im = np.empty((H, W, 3), np.uint8); im[:] = F['bg']
        for (x, y), on in zip(self.L, self.lit[f]):
            if on: im[int(y) - 36:int(y) + 36, int(x) - 36:int(x) + 36] = F['lit']
        for j, i in zip(*np.nonzero(self.grid)): x, y = OX + i * c, OY + j * c; im[y:y + c, x:x + c] = F['bg']; im[y + 1:y + c - 1, x + 1:x + c - 1] = F['wall'] if (i + j) % 2 else F['wall2']
        for (x, y), on in zip(self.L, self.lit[f]):
            if on: im[int(y) - 6:int(y) + 6, int(x) - 6:int(x) + 6] = F['bulb']
        x, y = map(int, self.lampx)
        for r, col in ((26, F['off']), (18, F['bg']), (10, F['bulb'] if f // 8 % 2 else F['off'])): im[y - r:y + r, x - r // 1:x + r] = col
        k = f // 4 % 2; [self.sprite(im, BAT[k if f / FPS / self.half >= w else 1], *b[f], h[f], dict(b=F['bat'], e=F['eye'] if f / FPS / self.half >= w else F['bat'])) for b, h, w in zip(self.bx, self.bh, self.wake)]; self.sprite(im, MOTH[k], *self.mx[f], self.mh[f], dict(o=F['moth'], w=(226, 200, 176), a=F['bulb'])); return im

    def words(self, o, f):
        im = Image.fromarray(o); d = ImageDraw.Draw(im, 'RGBA'); a = 1 - ease((f - 84) / 12); T = F['text']
        if a > 0: d.text((W / 2, 232), 'it eats the light', font=pixfont(92), fill=(*T, int(255 * a)), anchor='mm'); d.text((W / 2, 1482), 'they need the dark', font=pixfont(66), fill=(*F['bat'], int(255 * a)), anchor='mm', stroke_width=0)
        b = ease((f - 100) / 12) * (ease((f - self.land - 11) / 9) if f >= self.land else ease((self.cam[f][3] - 1700) / 180))
        if b > .02: d.text((W / 2, 232), '%d' % self.count[f], font=pixfont(120), fill=(*T, int(255 * b)), anchor='mm', stroke_width=4, stroke_fill=(14, 8, 18, int(150 * b)))
        d.text((W / 2, 1560), self.credit, font=fit(self.credit, 'DejaVuSansMono-Bold.ttf', 30, 860), fill=(236, 206, 170), anchor='mm', stroke_width=4, stroke_fill=(18, 12, 22)); return np.asarray(im)
