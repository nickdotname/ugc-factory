#!/usr/bin/env python3
"""Two sides close all the way, whatever was between them is crushed, and twice as many come out (@physics.bounce.lab, style `crush`).

    python studio/crush_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,60,200        (the stretch is the song's own drop: ring_video.DROPS)

2026-12-27. The first try (squeeze_video.py, gone) split whatever was near and never touched; Dylan: "They don't seem to actually be touching
together to smash the ball and they look cheap and wrong". Taken from the watched ones frame by frame (101K likes and 17.3M views): (1) the sides
trap first, then close FLUSH every single time, 80 balls inside or one; (2) what was inside is pressed flat and is gone in a white flash on the
frame they touch; (3) twice as many shoot out of the crack, small, and grow; (4) the thing doing it is solid and lit, not clip art.
`who`: octopus (two arms: the tips meet, then the arms press together from tip to foot). Every ball is simulated (studio/ring/balls.c); the
things are lit from one height map (studio/ring/relief.c). They touch on the song's beat; the ring goes on the drop. Knobs: who, palette."""
import ctypes, tempfile
from onewait import *
from ring_video import DROPS, PALS, P_, F_

R, CX, CY = 452.0, 540, 930; Q = 4; SS = 1.5; X0, Y0, BW, BH = -540, -560, 1080, 1130
I_ = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_int))
LEAD = 19.4


def lib(name):
    src = os.path.join(HERE, 'ring', name + '.c'); so = os.path.join(tempfile.gettempdir(), 'cq_%s_%d_%d.so' % (name, os.getuid(), int(os.path.getmtime(src) * 10)))
    if not os.path.exists(so): t = so + '.%d' % os.getpid(); subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', t, src, '-lm'], check=True); os.replace(t, so)
    return ctypes.CDLL(so)


def spline(P, n):
    from scipy.interpolate import CubicSpline
    P = np.array(P, float); return CubicSpline(np.linspace(0, 1, len(P)), P)(np.linspace(0, 1, n))


class Octopus:
    """Right arm in three poses, foot to tip; the left one is its mirror. `flush`: its inner edge is the middle line, exactly."""
    N = 44; TOTAL, SIZE = 1024, 12.0; FIRST = (60.0, -330.0, 90.0, 0.0)

    def __init__(self):
        s = np.linspace(0, 1, self.N); self.r = 41 - 28 * s ** .85; self.open = spline([(84, 250), (228, 196), (356, 86), (404, -60), (372, -196), (286, -286)], self.N); self.cage = spline([(80, 262), (172, 200), (206, 68), (176, -70), (92, -162), (12, -186)], self.N); self.cage[-1, 0] = self.r[-1]
        y = 262 - 452 * s; k = np.clip(1 - s / .22, 0, 1) ** 2; self.flush = np.stack([self.r + 42 * k, y], 1); self.floor = [(66, 268), (190, 254), (310, 188), (418, 74)]; self.walls = [(-46, 262, 46, 262, 84)] + [(s * a[0], a[1], s * b[0], b[1], 27) for s in (1, -1) for a, b in zip(self.floor, self.floor[1:])]; self.seam = (-190, 176)

    def arm(self, c): return self.open + (self.cage - self.open) * min(1, c / .5) if c <= .5 else self.cage + (self.flush - self.cage) * ((c - .5) / .5)

    def edge(self, c, Y):
        """How far the inside of the arm is from the middle at height Y."""
        P = self.arm(c); x, y = P[:, 0] - self.r, P[:, 1]; i = np.argsort(y); return np.maximum(0, np.interp(Y, y[i], x[i]))

    def caps(self, c0, c1, dt):
        A, B = self.arm(c0), self.arm(c1); o = []; k = FPS / dt
        for s in (1, -1):
            for i in range(0, self.N - 2, 2): a, b, e, f = A[i], A[i + 2], B[i], B[i + 2]; o.append((s * a[0], a[1], s * b[0], b[1], self.r[i + 1], s * (e[0] + f[0] - a[0] - b[0]) / 2 * k, (e[1] + f[1] - a[1] - b[1]) / 2 * k))
        return o

    # ---- drawn
    def mats(self, h):
        c = lambda a, b: [v / 255 for v in mix(a, b, h)]; top, un = c((150, 62, 196), (222, 40, 48)), c((236, 138, 150), (255, 150, 110)); dk = c((112, 40, 160), (170, 22, 40))
        return np.float32([top + un + [.42, 26, .9, .8, 1.5, 0], c((250, 196, 196), (255, 214, 184)) + c((250, 196, 196), (255, 214, 184)) + [.35, 22, .6, 0, .3, 0], c((150, 60, 96), (150, 30, 40)) * 2 + [.2, 12, .2, 0, 0, 0], [.97, .95, .90] * 2 + [.9, 90, .1, 0, 0, .05], [.03, .025, .05] * 2 + [1.0, 120, 0, 0, 0, 0],
                           dk + dk + [.40, 24, .8, .6, 1.4, 0], [v * .50 for v in top] + [v * .46 for v in un] + [.25, 18, .4, .8, 1.5, 0], [1, 1, 1] * 2 + [0, 9, 0, 0, 0, .9], c((224, 150, 40), (255, 190, 40)) + c((190, 90, 20), (240, 120, 20)) + [.7, 60, .3, 0, 0, .12]])

    def tube(self, D, P, r, side, z, mat, cup=True, zt=0.0):
        n = 170; t = np.linspace(0, len(P) - 1, n); x = np.interp(t, range(len(P)), P[:, 0]); y = np.interp(t, range(len(P)), P[:, 1]); q = np.interp(t, range(len(P)), r); s = np.linspace(0, 1, n); dx, dy = np.gradient(x), np.gradient(y); l = np.hypot(dx, dy) + 1e-6; nx, ny = dy / l * side, -dx / l * side       # n: towards the inside
        zz = z + zt * s; D.discs(x, y, q, zz, s, s * 0 - .55, mat)
        D.discs(x - nx * q * .30, y - ny * q * .30, q * .66, zz + q * .10, s, s * 0 + .75, mat, .9)
        if cup:
            k, L = 9.0, l.sum(); L = L / n
            while k < n - 5:
                j = int(k); e = q[j]
                for off, f in ((-.56, .30), (-.08, .24)): D.discs([x[j] + nx[j] * 0 - nx[j] * e * off * -1 if 0 else x[j] - nx[j] * e * off * -1], [y[j] - ny[j] * e * off * -1], [e * f], [zz[j] + e * (.74 if off < -.3 else .92)], [0], [0], 1, .5); D.discs([x[j] + nx[j] * e * off], [y[j] + ny[j] * e * off], [e * f * .50], [zz[j] + e * (.92 if off < -.3 else 1.09)], [0], [0], 2, .3)
                k += e * .72 / L

    def back(self, D, t, dn):
        for s in (-1, 1):
            for k, (a, b, c) in enumerate((((170, 408), (292, 408), (352, 318)), ((206, 366), (334, 330), (398, 212)), ((196, 262), (316, 194), (428, 66)))):
                w = (8 if k < 2 else 1.5) * math.sin(t * 1.7 + k * 1.3 + s); P = spline([(s * 60, (332, 316, 278)[k] + dn), (s * a[0], a[1] + w + dn), (s * b[0], b[1] + w * .5 + dn), (s * c[0] * .985, c[1] + dn), (s * (c[0] - (26 if k < 2 else 4)), c[1] - 58 + w * .6 + dn)], 40); self.tube(D, P, np.linspace(34, 8, 40) if k < 2 else np.linspace(36, 15, 40), -s, 12 * k, 6, True)

    def arms(self, D, c, dn):
        P = self.arm(c) + [0, dn]
        for s in (1, -1): self.tube(D, P * [s, 1], self.r, -s, 26, 0, True, -8)

    def head(self, D, t, look, sq, mood, dn):
        br = 2.5 * math.sin(t * 2.4); y0 = 262 + 5 * sq + dn; D.ell(0, y0 + 92, 150, 70, 60, 0, 6, 0); D.ell(0, y0 + 6, 118 + 5 * sq + br, 104 - 8 * sq + br, 104, 0, 26, 0); D.ell(-6, y0 - 34, 96 + 4 * sq, 74, 96, 0, 40, 0); D.ell(0, y0 + 74, 92, 40, 74, 0, 40, 0)
        for s in (-1, 1): D.ell(s * 98, y0 + 70, 34, 26, 40, s * .5, 46, 0); D.ell(s * 100, y0 + 71, 15, 11, 22, s * .5, 78, 2)          # the breathing holes
        big = 1 + .16 * mood
        for s in (-1, 1):
            ex, ey = s * 47, y0 + 16; D.ell(ex, ey, 42 * big, 43 * big, 44, 0, 100, 5); D.ell(ex, ey, 33 * big, 34 * big, 40, 0, 116, 3); a = math.atan2(look[1] - ey, look[0] - ex); m = min(1, math.hypot(look[0] - ex, look[1] - ey) / 160); px, py = ex + 12 * m * math.cos(a), ey + 13 * m * math.sin(a)
            D.ell(px, py, 20, 20, 12, 0, 146, 8); D.ell(px, py, (15 if mood < .9 else 8), (6.5 if mood < .9 else 8) + 4 * mood, 10, 0, 156, 4); D.ell(px - 8, py - 9, 5, 5, 6, 0, 170, 7)
            lid = -.42 + .75 * sq - .5 * mood; D.ell(ex, ey, 40 * big, 41 * big, 60, 0, 116, 5, -1, lid)


class Canvas:
    """The height map of one layer, in the scene's own px (the middle of the ring is 0, 0)."""
    def __init__(self, L): self.L = L; self.w, self.h = int(BW * SS), int(BH * SS); n = self.w * self.h; self.H = np.empty((self.h, self.w), np.float32); self.M = np.empty((self.h, self.w), np.int32); self.U = np.zeros_like(self.H); self.V = np.zeros_like(self.H); self.nz = (noise(self.h, self.w, 5, 3) * .55 + noise(self.h, self.w, 14, 4) * .75).astype(np.float32); self.out = np.zeros((self.h, self.w, 4), np.float32); self.clear()
    def clear(self): self.H[:] = -1e4; self.M[:] = -1
    def discs(self, x, y, r, z, s, side, mat, flat=1.0):
        d = np.stack([(np.asarray(x, float) - X0) * SS, (np.asarray(y, float) - Y0) * SS, np.asarray(r, float) * SS, np.asarray(z, float) * SS, np.broadcast_to(np.asarray(s, float), np.shape(x)), np.broadcast_to(np.asarray(side, float), np.shape(x))], 1).astype(np.float32); d = np.ascontiguousarray(d); self.L.discs(len(d), P_(d), mat, F_(flat), self.w, self.h, P_(self.H), I_(self.M), P_(self.U), P_(self.V))
    def ell(self, x, y, a, b, c, t, z, mat, lo=-2.0, hi=2.0): self.L.ell(F_((x - X0) * SS), F_((y - Y0) * SS), F_(a * SS), F_(b * SS), F_(c * SS), F_(t), F_(z * SS), F_(lo), F_(hi), mat, self.w, self.h, P_(self.H), I_(self.M), P_(self.U), P_(self.V))
    def lit(self, mats, hot, seam, fl):
        """This layer as premultiplied rgba 0..255 at scene size."""
        f = np.where(self.M >= 0, self.H, -20 * SS).astype(np.float32); s = cv2.resize(f, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA); s = cv2.resize(cv2.GaussianBlur(s, (0, 0), 4.5 * SS), (self.w, self.h)); ao = np.ascontiguousarray((f - s) / SS * .62); m = np.ascontiguousarray(mats); hot = np.float32(hot)
        self.L.shade(self.w, self.h, P_(self.H), P_(ao), I_(self.M), P_(self.U), P_(self.V), P_(self.nz), P_(m), P_(hot), F_(-X0 * SS), F_((seam[0] - Y0) * SS), F_((seam[1] - Y0) * SS), F_(fl), F_(-X0 * SS), F_(-Y0 * SS), F_(R * SS), P_(self.out))
        o = cv2.resize(self.out, (BW, BH), interpolation=cv2.INTER_AREA); o[..., :3] = 255 * (1 - np.exp(-1.55 * np.maximum(0, o[..., :3]))) / (1 - math.exp(-1.55)); return o


class Video(Base):
    STYLE, AFTER = 'crush', 2.2

    def __init__(self, song_dir, seed, t0, t1):
        slug = os.path.basename(os.path.normpath(song_dir)); song = json.load(open(os.path.join(song_dir, 'song.json')))
        if slug not in DROPS: print('not rendered: no drop known for %s' % slug); sys.exit(3)
        r = random.Random(seed); self.who = K.pick('who', ['octopus'], r); self.J = {'octopus': Octopus}[self.who](); self.drop = min(song['beat_times'], key=lambda b: abs(b - DROPS[slug])); first = max([a[1] for a in song.get('not_music') or ()] + [0]); self.spb = 60 / float(song['tempo'])
        t0 = max(first, self.drop - LEAD); self.SECS = (1, self.drop - t0 + self.AFTER + .5); super().__init__(song_dir, seed, t0, self.drop + self.AFTER + 5)

    def plan(self, r):
        self.bg, self.cols = PALS[K.pick('palette', sorted(PALS), r)]; self.bg = tuple(int(v * .62) for v in self.bg); self.LB, self.LR = lib('balls'), lib('relief'); self.land = min(self.B, key=lambda b: abs(b - (self.drop - self.t0) * FPS)); at = self.B.index(self.land); self.n = min(self.a['n'], self.land + int(self.AFTER * FPS) + TAIL)
        two = 2 if self.spb < .56 else 1; slow = [two * k for k in range(1, 99) if two * k < at]; b = [k for k in slow if k <= 28 or (k - 28) % (2 * two) == 0]; self.hits = [self.B[at - k] for k in b if self.B[at - k] > 34][::-1]
        if len(self.hits) > 22: self.hits = self.hits[::-1][::2][::-1]              # a quick song would fill the ring long before its drop
        self.total = self.J.TOTAL; self.r = self.J.SIZE; best = None
        self.start()
        for g, self.split in [(g, sp) for sp in (2, 2.25, 2.5, 2.75, 3) for g in (1000, 1600, 2400)]:                     # how heavy the balls are: the one that fills the ring on the last blow before the drop
            self.g = g; self.simulate(np.random.default_rng(self.seed)); full = next((k for k, c in enumerate(self.tally) if c >= self.total), len(self.tally) + (self.total - self.tally[-1]) / 100.0); d = abs(full - (len(self.hits) - 1))
            if best is None or d < best[0]: best = (d, g, self.tally, self.split)
            if d == 0: break
        self.g, self.split = best[1], best[3]; self.simulate(np.random.default_rng(self.seed)); self.facts = dict(who=self.who, blows=len(self.hits), gravity=self.g, split=self.split, tally=self.tally)
        if self.tally[-1] < .9 * self.total: print('not rendered: %d of %d on the drop %s' % (self.tally[-1], self.total, self.tally)); sys.exit(3)

    def start(self):
        """Where the one ball comes in, tried on the real thing: it gets away twice, the third time it does not."""
        self.g = 1000; self.split = 2; near = None
        for k in range(700):
            q = np.random.default_rng(self.seed * 1000 + k); self.ball0 = (float(q.uniform(-300, 300)), float(q.uniform(-340, 60)), float(q.uniform(-520, 520)), float(q.uniform(-900, 200))); self.simulate(np.random.default_rng(self.seed), upto=self.hits[2] + 2)
            if math.hypot(*self.ball0[:2]) > R - 30: continue
            if self.tally[:3] == [1, 1, 2]: self.g0 = self.g; return
            if self.tally[:2] == [1, 2] and near is None: near = self.ball0
        self.ball0 = near or self.J.FIRST

    def closed(self, f):
        """0 open, .5 the trap is shut, 1 flush. Slow, then all at once; shut for three frames; open again."""
        if f > self.land: return .5 * 0 * f
        nxt = min([h for h in self.hits if h >= f], default=None); last = max([h for h in self.hits if h < f], default=None); up = 0.0
        if last is not None: I = (nxt or last + 26) - last; up = 1.0 if f - last <= 3 else 1 - ease((f - last - 3) / max(5.0, min(16.0, .36 * I)))
        if nxt is None: return up
        I = min(34.0, nxt - last if last is not None else 34.0); a, b = .60 * I, max(8.0, .32 * I); d = nxt - f
        if d >= a: return up
        return max(up, .5 * ease(1 - (d - b) / (a - b)) if d > b else .5 + .5 * float(np.interp(d, [0, 1, 2, 3, 4, 5, max(6, b)], [1, .965, .925, .88, .82, .70, 0])))

    def simulate(self, g, upto=None):
        J = self.J; M = 2200; X, Y, VX, VY, RR, A = (np.zeros(M, np.float32) for _ in range(6)); G = np.zeros(M, int); born = np.full(M, -99.0); X[0], Y[0], VX[0], VY[0] = self.ball0; RR[:] = self.r; n = 1; self.S = []; self.T = []; heat = np.zeros(360, np.float32); self.heat = []; self.tally = []; self.count_ = []; trap = None; size = self.r * 2.25; c0 = self.closed(0)
        for f in range(upto or self.n):
            gone = f > self.land; h = next((h for h in self.hits if h >= f), None); shown = n + (len(trap['g']) if trap else 0)
            for q in range(Q):
                t = f + q / Q; c1 = self.closed(t + 1 / Q); seg = [] if gone else [w + (0, 0) for w in J.walls] + (J.caps(c0, c1, 1 / Q) if c1 > c0 + 1e-6 or c1 >= .999 else []); s = np.array(seg, np.float32).reshape(-1, 7); slow = 1.0 if not gone else .28 + .72 * ease((t - self.land - 10) / 32); a = np.clip((t - born[:n]) / 7.0, 0, 1); size += (self.r * (1 + 1.25 * math.exp(-(shown - 1) / 34)) - size) * .02; RR[:n] = size * (.34 + .66 * a)
                if not gone and trap is None and c0 < .5 <= c1:                       # the trap is shut: what is inside stays inside
                    e = J.edge(c1, Y[:n]); w = (np.abs(X[:n]) < e) & (Y[:n] > J.seam[0]) & (Y[:n] < J.seam[1] + 60); k = np.nonzero(w)[0]; room = self.total - n if self.split == 2 else int((self.total - n) / (self.split - 1)); k = k if len(k) <= room else k[np.argsort(-Y[k])[:max(0, room)]]; keep = np.setdiff1d(np.arange(n), k)
                    trap = dict(r=size, x=X[k] / np.maximum(1, e[k]), y=Y[k].copy(), g=G[k].copy(), a=A[k].copy()); trap['rank'] = np.argsort(np.argsort(trap['y'])) / max(1, len(k) - 1) if len(k) > 1 else np.full(len(k), .5); m = len(keep)
                    if len(k): 
                        for V in (X, Y, VX, VY, RR, A, G, born): V[:m] = V[keep]
                        n = m
                self.LB.step(n, P_(X), P_(Y), P_(VX), P_(VY), P_(RR), F_(R - 5), 0 if gone else 1, F_(1500.0 if gone else 1000.0 if f < self.hits[2] else float(self.g)), F_(slow / FPS / Q), 7, len(s), P_(s) if len(s) else None, P_(heat)); A[:n] += np.clip(VX[:n], -900, 900) * slow / FPS / Q / RR[:n] * .8; c0 = c1
                if not upto: self.S.append((X[:n].copy(), Y[:n].copy(), RR[:n].copy(), VX[:n] * slow / FPS / Q, VY[:n] * slow / FPS / Q, G[:n].copy())); self.T.append(trap)
            self.count_.append(shown)
            if f + 1 in self.hits:                                                    # they touch: gone, and twice as many are out
                k = len(trap['g']) if trap else 0
                if k:
                    m = min(M, n + int(round((2 if len(self.tally) < 5 else self.split) * k))); j = m - n; an = g.uniform(-math.pi, 0, j); rad = np.sqrt(g.random(j)) * (8 + 4.6 * math.sqrt(j)); X[n:m] = rad * np.cos(an); Y[n:m] = J.seam[0] - 12 + rad * np.sin(an) * .9; sp = g.uniform(420, 900, j) if j < 60 else g.uniform(250, 640, j); th = -math.pi / 2 + g.uniform(-1.05, 1.05, j); VX[n:m] = sp * np.cos(th); VY[n:m] = sp * np.sin(th); G[n:m] = len(self.tally) + 1; born[n:m] = f + 1; A[n:m] = 0; n = m
                trap = None; self.tally.append(n)
            if f == self.land: a = np.arctan2(Y[:n], X[:n]); q2 = np.hypot(X[:n], Y[:n]) / R; v = (700 + 1500 * q2) * g.uniform(.6, 1.25, n); VX[:n] += v * np.cos(a); VY[:n] += v * np.sin(a) - 420
            self.heat.append(heat.copy()); heat *= .84
        self.arcs = [(a, float(g.uniform(.75, 1.3)), float(g.uniform(-5, 5))) for a in np.arange(0, 360, 20)]

    def flat(self, T, c):
        """The trapped ones now: x y a b gen. The less room, the closer and smaller; at the end pressed between the two."""
        J = self.J; u = max(0.0, (c - .5) / .5); k = len(T['g'])
        if not k: return None
        lo, hi = J.seam[0] + 26, J.seam[1] - 8; y = T['y'] * (1 - u ** 1.5) + (lo + (hi - lo) * T['rank']) * u ** 1.5 if k > 3 else T['y'] + (np.minimum(T['y'], 92 - 78 * T['rank'] * (k > 1)) - T['y']) * min(1, u / .7) ** .8; e = J.edge(c, y); ys = np.linspace(*J.seam, 40); area = getattr(np, 'trapezoid', getattr(np, 'trapz', None))(2 * J.edge(c, ys), ys) + 1; s = min(1.0, math.sqrt(area * .86 / (k * math.pi * T['r'] ** 2))); r = T['r'] * max(.34, s); w = np.minimum(r, np.maximum(1.2, e)); b = np.minimum(r * np.sqrt(r / w), r * 1.75); return np.stack([T['x'] * np.maximum(0, e - w), y, w, b, T['g']], 1)

    # ---- the picture
    def rewind(self): self.back_, self.front_ = Canvas(self.LR), Canvas(self.LR)
    def colour(self, G): return np.float32(self.cols)[np.asarray(G, int) % len(self.cols)]

    def picture(self, i):
        o = np.zeros((H, W, 3), np.float32); a = np.zeros((H, W), np.float32); J = self.J; n = self.count_[i]; full = n / self.total; hot = ease((full - .25) / .75); burst = i > self.land; u = (i - self.land) / FPS; t = i / FPS; last = max([k for k in self.hits if k <= i], default=-99); since = i - last; c = self.closed(i); heatc = mix(mix((176, 226, 255), (255, 206, 120), min(1, hot * 2)), (255, 74, 24), max(0, hot * 2 - 1)); hl = np.array(heatc) / 255 * (.42 + .95 * hot) if not burst else np.array((1.0, .5, .25)) * max(0, 1 - u * 2)
        none = np.zeros(4200, np.float32)
        for q in range(12):
            X, Y, RR, VX, VY, G = self.S[i * Q + q // 3]; v = (q % 3) / 3; m = len(X); C = self.colour(G); X, Y = (X + VX * v + CX).astype(np.float32), (Y + VY * v + CY).astype(np.float32); self.LB.draw(m, P_(X), P_(Y), P_(RR), P_(C), P_(none), W, H, P_(o), P_(a), F_(1 / 12))
        o /= np.maximum(a, 1)[..., None]; a = np.clip(a, 0, 1)
        T = self.T[i * Q + 3] or (self.T[i * Q - 1] if i and i in self.hits else None); T = self.flat(T, min(.985, c)) if T and not burst else None
        if T is not None and len(T): D = np.concatenate([T[:, :1] + CX, T[:, 1:2] + CY, T[:, 2:4], self.colour(T[:, 4]) * .92], 1).astype(np.float32); D = np.ascontiguousarray(D); self.LR.press(len(D), P_(D), W, H, P_(o), P_(a))
        opening = not burst and c < .999 and self.closed(i + 1) < c + 1e-6 and c > 0 or c == 0; img = self.ground(hot if not burst else max(0, 1 - u * 2)); dn = 0 if u < .1 else 1500 * (u - .1) ** 2; fl = 0.0 if last < 0 or since > 4 or burst else (1 - since / 4.0) ** 1.4 * (1 if self.tally[self.hits.index(last)] > (self.tally[self.hits.index(last) - 1] if last != self.hits[0] else 1) else .12); mats = J.mats(hot)
        if dn < 900:
            B = self.back_; B.clear(); J.back(B, t, 0); self.lay(img, B.lit(mats, hl, J.seam, 0), dn)
        self.look(i, burst); sq = max(0, c - .5) * 2 if not burst else -.5; mood = 1.0 if burst else ease((full - .8) / .2); ca = c if not burst else -.10 * ease(u * 4)
        if dn < 900 and opening: D = self.front_; D.clear(); J.arms(D, ca, 0); self.lay(img, D.lit(mats, hl, J.seam, fl * .22), dn)
        s = cv2.resize(o, (W // 6, H // 6), interpolation=cv2.INTER_AREA); s = cv2.GaussianBlur(s, (0, 0), 7) * .30 + cv2.GaussianBlur(s, (0, 0), 2.2) * .22; img *= (1 - a)[..., None]; img += o
        if dn < 900:
            D = self.front_; D.clear(); opening or J.arms(D, ca, 0); J.head(D, t, self.eye, sq, mood, 0); self.lay(img, D.lit(mats, hl, J.seam, fl * .22), dn)
        img += cv2.resize(s, (W, H), interpolation=cv2.INTER_LINEAR)
        if fl > .02: self.flash(img, since, fl)
        self.ring(img, i, hot, heatc, u); im = np.clip(img, 0, 255).astype(np.uint8)
        if 0 < i - self.land < 6: k = (1 - (i - self.land) / 6.0) * .45; im = np.clip(im * (1 - k * .3) + np.float32((255, 226, 180)) * k * .5, 0, 255).astype(np.uint8)
        nc = mix(mix((255, 255, 255), (255, 214, 120), min(1, hot * 2)), (255, 84, 40), max(0, hot * 2 - 1)); pop = 1 + .10 * max(0, 1 - since / 5.0) * (n > 1 and not burst); return self.type(im, [('{:,}'.format(n), HEAD, int(150 * pop), nc, W / 2, 262), ('MAX 1,000', HEAD, 34, mix((128, 134, 150), (255, 110, 70), hot), W / 2, 366)], credit=(150, 154, 168), cy=1450)

    def look(self, i, burst):
        X, Y = self.S[i * Q][:2]; k = np.argsort(np.hypot(X, Y - 20))[:10]; to = (float(X[k].mean()), float(Y[k].mean())) if len(X) else (0.0, -60.0); self.eye = tuple(np.array(getattr(self, 'eye', to)) * .72 + np.array(to) * .28)

    def ground(self, hot):
        yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32); d = np.hypot(xx * 4 - CX, yy * 4 - CY) / R; g = np.exp(-(d / 1.2) ** 2)[..., None]; b = np.float32(self.bg) * (.45 + 1.9 * g) + np.float32((70, 18, 4)) * hot * np.exp(-((d - 1) / .34) ** 2)[..., None]; return cv2.resize(b, (W, H), interpolation=cv2.INTER_CUBIC)

    def lay(self, img, L, dn=0):
        y, x = CY + Y0 + int(dn), CX + X0
        if y >= H - 2: return
        q = img[y:y + BH, x:x + BW]; a = L[:q.shape[0], :, 3:]; q *= 1 - a; q += L[:q.shape[0], :, :3]          # rgb was shaded where it is solid, so its edge is already times alpha

    def flash(self, img, since, fl):
        m = np.zeros((H // 4, W // 4), np.float32); s0, s1 = self.J.seam; S = lambda x, y: (int((CX + x) * 4), int((CY + y) * 4)); cv2.line(m, S(0, s0), S(0, s1 - 6), 1.0, 1, cv2.LINE_AA, 4); g = cv2.GaussianBlur(m, (0, 0), .8) * .8 + cv2.GaussianBlur(m, (0, 0), 4) * .42 + cv2.GaussianBlur(m, (0, 0), 18) * 1.1; img += cv2.resize(g, (W, H))[..., None] * np.float32((255, 246, 232)) * fl
        r = 40 + since * 46; q = np.zeros((H // 2, W // 2), np.float32); cv2.circle(q, (CX // 2, int((CY + (s0 + s1) / 2) / 2)), int(r / 2), .5 * fl, 2, cv2.LINE_AA); img += cv2.resize(cv2.GaussianBlur(q, (0, 0), 1.0), (W, H))[..., None] * np.float32((200, 226, 255))

    def ring(self, img, i, hot, col, u):
        S = lambda x, y: (int((CX + x) * 16), int((CY + y) * 16)); line = np.zeros((H, W, 3), np.uint8); glow = np.zeros((H // 4, W // 4, 3), np.uint8)
        if u <= 0:
            near = max(0, 1 - (self.land - i) / 26.0); wob = 1 + (.002 * hot + .011 * near) * math.sin(i * 2.1); cv2.circle(line, S(0, 0), int(R * wob * 16), mix(col, (255, 255, 255), .55), 5, cv2.LINE_AA, 4); cv2.circle(glow, (CX // 4, CY // 4), int(R / 4), col, 3, cv2.LINE_AA); H1 = self.heat[i]
            for k in np.argwhere(H1 > 3)[:, 0]: b = min(1.0, H1[k] / 60); cv2.ellipse(glow, (CX // 4, CY // 4), (int(R / 4), int(R / 4)), 0, float(k) - 2, float(k) + 3, tuple(int(v * b) for v in (255, 255, 255)), 4, cv2.LINE_AA)
        elif u < 2.4:
            sl = .30 * min(u, .4) + max(0, u - .4) * .95
            for a, k, w in self.arcs:
                m = math.radians(a + 10); x = 1250 * k * sl * math.cos(m); y = 1250 * k * sl * math.sin(m) - 300 * sl + 900 * sl * sl; th = math.radians(w * 66 * sl); P = []
                for q in np.linspace(a + 1, a + 19, 9): px, py = R * math.cos(math.radians(q)) - R * math.cos(m), R * math.sin(math.radians(q)) - R * math.sin(m); P.append(S(R * math.cos(m) + x + px * math.cos(th) - py * math.sin(th), R * math.sin(m) + y + px * math.sin(th) + py * math.cos(th)))
                cv2.polylines(line, [np.int32(P)], False, (255, 196, 150), 6, cv2.LINE_AA, 4); cv2.polylines(glow, [np.int32(P) // 4], False, (255, 110, 40), 4, cv2.LINE_AA, 4)
        g = cv2.GaussianBlur(glow, (0, 0), 3.5).astype(np.float32) * (.45 + .6 * hot) + cv2.GaussianBlur(glow, (0, 0), 15).astype(np.float32) * (.40 + 1.2 * hot); np.maximum(img, line, out=img); img += cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)


if __name__ == '__main__': main(Video)
