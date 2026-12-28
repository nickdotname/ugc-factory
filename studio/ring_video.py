#!/usr/bin/env python3
"""One of a thing, one machine, and a ring that holds only so many (@physics.bounce.lab, style `ring`).

    python studio/ring_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,60,200        (the stretch is the song's own drop, DROPS; CQ_WINDOW is not used)

2026-12-27, after two reels Dylan sent (101K and 104K likes: a machine that multiplies balls in a ring until it bursts), then "make some more
w different types of objects". The machines are ours and strike on the song's beat: `drum` (a beater on a drum skin), `cymbals` (two crash
together), `pan` (a frying pan tosses them). Every blow doubles what is in there; the number the ring holds stands there from the first frame;
the last blow passes it, everything stands packed for two beats, and the ring goes on the drop. The blows come closer together at the end.
Real: every thing is simulated as a disc (studio/ring/balls.c), the count is how many there are. Knobs: thing (the subject), machine, palette."""
import ctypes, tempfile
from onewait import *
import importlib.util as _iu
_s = _iu.spec_from_file_location('ring_things', os.path.join(HERE, 'ring', 'things.py')); things = _iu.module_from_spec(_s); _s.loader.exec_module(things)

R, CX, CY = 448.0, 540, 936
PALS = {'neon': ((8, 10, 20), [(64, 200, 255), (255, 214, 64), (255, 92, 150), (150, 110, 255), (70, 235, 170), (255, 140, 60), (90, 160, 255), (255, 90, 90), (190, 255, 90), (255, 120, 230), (90, 240, 250)]),
        'candy': ((22, 10, 26), [(255, 240, 120), (255, 120, 170), (120, 220, 255), (255, 160, 90), (180, 140, 255), (130, 255, 190), (255, 90, 120), (110, 170, 255), (255, 210, 90), (240, 130, 255), (120, 250, 240)]),
        'ember': ((20, 9, 10), [(255, 236, 170), (255, 176, 60), (255, 96, 60), (255, 70, 110), (255, 140, 190), (210, 120, 255), (120, 150, 255), (90, 220, 240), (170, 250, 150), (250, 230, 90), (255, 130, 70)])}
FAST, SLOW = (30, 26, 22, 18, 14, 11, 8, 6, 4, 2), (20, 18, 16, 14, 12, 10, 8, 6, 4, 2)      # beats before the bar line the ring goes on; SLOW under 118 a minute
# where each song really comes in (the lows and the level jump on a bar line, measured off the masters 2026-12-27), with music before it, not an effect
DROPS = {'myth-of-sisyphus': 40.28, 'prologue': 34.37, 'fixation': 32.12, 'wont-be-the-same-again': 25.92, 'talk': 15.12, 'passage-waiting': 94.33, 'suspended': 150.82, 'evil-close-quarters': 82.83, 'subway-maintenance': 61.45,
         'epilogue-dismissal': 85.10, 'silver-and-gold': 53.52, 'notta-problem': 51.09, 'recess-rewind': 95.16, 'full-ride': 93.68, 'hair-of-the-dog': 106.41}
THINGS = {'marbles': (1024, 'drum'), 'donuts': (512, 'cymbals'), 'popcorn': (512, 'pan'), 'ducks': (256, 'drum'), 'fruit': (512, 'cymbals'), 'eggs': (256, 'pan')}          # how many it ends with, and its machine
HOLDS = {1024: '1,000', 512: '500', 256: '250'}; SIZE = {'drum': 12.2, 'pan': 12.2, 'cymbals': 12.95}          # a thing's radius when 1,024 of them fill the ring to the brim
VERB = {'drum': 'hit', 'cymbals': 'crash', 'pan': 'flip'}
SKIN, PW = 372.0, 176.0                                                       # the drum skin under the ring's middle, half its width


def lib():
    so = os.path.join(tempfile.gettempdir(), 'cq_ring_%s.so' % os.getuid()); src = os.path.join(HERE, 'ring', 'balls.c')
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): t = so + '.%d' % os.getpid(); subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', t, src, '-lm'], check=True); os.replace(t, so)
    return ctypes.CDLL(so)


P_ = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_float)); F_ = ctypes.c_float


class Video(Base):
    STYLE, SECS, AFTER = 'ring', (1, 60), 3.1

    def __init__(self, song_dir, seed, t0, t1):
        slug = os.path.basename(os.path.normpath(song_dir)); song = json.load(open(os.path.join(song_dir, 'song.json')))
        if slug not in DROPS: print('not rendered: no drop known for %s' % slug); sys.exit(3)
        spb = 60 / float(song['tempo']); self.blows = FAST if song['tempo'] >= 118 else SLOW; d = min(song['beat_times'], key=lambda b: abs(b - DROPS[slug])); self.thing = K.pick('thing', sorted(THINGS), random.Random(seed)); self.total, self.kind = THINGS[self.thing]; N = int(round(math.log2(self.total))); self.blows = self.blows[10 - N:]; t0 = max(0.0, d - (self.blows[0] + max(1.6, 1.1 / spb)) * spb); self.drop = d
        self.SECS = (1, d - t0 + self.AFTER + .5); super().__init__(song_dir, seed, t0, d + self.AFTER + 5)

    def plan(self, r):
        self.bg, self.cols = PALS[K.pick('palette', sorted(PALS), r)]; self.L = lib(); self.land = min(self.B, key=lambda b: abs(b - (self.drop - self.t0) * FPS)); at = self.B.index(self.land); self.n = min(self.a['n'], self.land + int(self.AFTER * FPS) + TAIL); N = int(round(math.log2(self.total)))
        bl = self.blows
        if at < bl[0]: print('not rendered: %d beats before the drop, %d needed' % (at, bl[0])); sys.exit(3)
        self.hits = [self.B[at - b] for b in bl]; self.r = SIZE[self.kind] * math.sqrt(1024 / self.total); self.spr = None if self.thing == 'marbles' else things.make(self.thing); self.facts = dict(blows=N, things=self.total, drop=round(self.drop, 2)); self.simulate(np.random.default_rng(self.seed))

    def blow(self, f):
        """How far the machine is into its blow at frame f: 0 at rest, 1 struck. Down hard on the beat, back slowly."""
        nxt = min([h for h in self.hits if h >= f], default=None); last = max([h for h in self.hits if h <= f], default=None); up = 0.0 if last is None else 1 - ease((f - last - 1.5) / max(6, .62 * ((nxt or self.land + 6) - last)))
        if nxt is None or nxt - f > 5: return up
        return up + (1 - up) * (1 - (nxt - f) / 5.0) ** 2.2

    def away(self, f): return ease((f - self.land) / 22.0) if f > self.land else 0.0
    def head_y(self, f): lo = SKIN - 6 - 2 * self.r; return -150 + (lo + 150) * self.blow(f) - 1700 * self.away(f)
    def gap(self, f): w = 300 + 900 * self.away(f); return w + (self.r + 4 - w) * self.blow(f)            # half the way between the two cymbals
    def pan_y(self, f): return SKIN + 14 - 150 * self.blow(f) + 1500 * self.away(f)

    def walls(self): return [] if self.kind == 'cymbals' else [(-R * .93, 150, -PW - 30, SKIN - 6, 26), (R * .93, 150, PW + 30, SKIN - 6, 26)] + ([(-PW - 40, SKIN + 14, PW + 40, SKIN + 14, 14)] if self.kind == 'drum' else [(-PW - 40, SKIN + 44, PW + 40, SKIN + 44, 14)])

    def moving(self, t, dt):
        """The machine's own capsules now, with how fast they go (px/s)."""
        V = lambda g: (g(t + dt) - g(t)) / dt * FPS
        if self.kind == 'drum': y = self.head_y(t); v = V(self.head_y); return [(-62, y - 34, 62, y - 34, 34, 0, v), (0, y - 60, 0, -R, 13, 0, v)]
        if self.kind == 'pan': y = self.pan_y(t); v = V(self.pan_y); return [(-PW, y, PW, y, 14, 0, v), (-PW, y, -PW - 22, y - 46, 9, 0, v), (PW, y, PW + 22, y - 46, 9, 0, v)] + [(s * PW, y, s * PW, SKIN + 60, 12, 0, 0) for s in (-1, 1)]
        g = self.gap(t); v = V(self.gap); o = []
        for s in (-1, 1): x = s * (g + 11); o += [(x + s * 34, -20, x, 90, 10, s * v, 0), (x, 90, x, 250, 10, s * v, 0), (x, 250, x + s * 34, 360, 10, s * v, 0)]
        return o

    def simulate(self, g):
        n = 1; X, Y, VX, VY, RR = (np.zeros(2100, np.float32) for _ in range(5)); X[0], Y[0], VX[0] = (-150, -300, 260) if self.kind == 'drum' else (-40, -330, 60); RR[:] = self.r; gen = np.zeros(2100, int); born = np.full(2100, -99.0); self.S = []; A = np.zeros(2100, np.float32); heat = np.zeros(360, np.float32); Q = 4; self.heat = []
        full = self.r
        for f in range(self.n):
            for q in range(Q):
                t = f + q / Q; gone = t > self.land + 1; seg = [w + (0, 0) for w in self.walls()] if not gone else []
                if not gone: seg += self.moving(t, 1 / Q)
                s = np.array(seg, np.float32).reshape(-1, 7); slow = 1.0 if not gone else .30 + .70 * ease((t - self.land - 12) / 34); a = np.clip((t - born[:n]) / 5.0, 0, 1); RR[:n] = full * (.45 + .55 * a)
                self.L.step(n, P_(X), P_(Y), P_(VX), P_(VY), P_(RR), F_(R - 5), 0 if gone else 1, F_(1500.0), F_(slow / FPS / Q), 7, len(s), P_(s) if len(s) else None, P_(heat))
                A[:n] += np.clip(VX[:n], -900, 900) * slow / FPS / Q / RR[:n] * .8; self.S.append((X[:n].copy(), Y[:n].copy(), RR[:n].copy(), n, A[:n].copy()))
                if f + 1 in self.hits and q == Q - 1:                        # the blow: every ball becomes two
                    an = g.uniform(0, 2 * math.pi, n); d = full * .5; m = 2 * n; X[n:m] = X[:n] + d * np.cos(an); Y[n:m] = Y[:n] + d * np.sin(an); A[n:m] = A[:n] + g.uniform(-1.2, 1.2, n); X[:n] -= d * np.cos(an); Y[:n] -= d * np.sin(an)
                    k = 330 if n < 200 else 120; VX[n:m] = VX[:n] + k * np.cos(an); VY[n:m] = VY[:n] + k * np.sin(an); VX[:n] -= k * np.cos(an); VY[:n] -= k * np.sin(an); near = np.exp(-np.hypot(X[:m], Y[:m] - SKIN) / 260) * (self.kind == 'drum'); VY[:m] -= (900 if n < 200 else 420) * near * g.uniform(.6, 1.2, m)
                    gen[n:m] = self.hits.index(f + 1) + 1; born[:m] = f + 1; n = m
                if f + 1 == self.land and q == Q - 1: a = np.arctan2(Y[:n], X[:n]); q2 = np.hypot(X[:n], Y[:n]) / R; k = (700 + 1500 * q2) * g.uniform(.6, 1.25, n); VX[:n] += k * np.cos(a); VY[:n] += k * np.sin(a) - 420
            self.heat.append(heat.copy()); heat *= .84
        self.gen = gen[:n].copy(); self.arcs = [(a, float(g.uniform(.75, 1.3)), float(g.uniform(-5, 5))) for a in np.arange(0, 360, 20)]; base = np.float32(self.cols)[self.gen % 11]; self.C = np.clip(base * g.uniform(.86, 1.08, (n, 1)), 0, 255).astype(np.float32); self.born = born; self.pic = g.integers(0, 1 if self.spr is None else len(self.spr), 2100).astype(np.int32)

    def count(self, i): return self.S[min(len(self.S) - 1, i * 4)][3]

    def picture(self, i):
        w, h = W, H; o = np.zeros((h, w, 3), np.float32); a = np.zeros((h, w), np.float32); last = max([k for k in self.hits if k <= i], default=-99); fl = max(0.0, 1 - (i - last) / 5.0) if last > 0 else 0.0; n = self.count(i); f = np.zeros(2100, np.float32); f[:n] = .5 * fl
        for q in range(12):                                                         # the shutter: twelve moments of the frame, between the four the balls were kept at
            j = i * 4 + q // 3; u = (q % 3) / 3; X, Y, RR, m = self.S[j][:4]; X2, Y2 = self.S[min(j + 1, len(self.S) - 1)][:2]; X, Y = (X + (X2[:m] - X) * u + CX).astype(np.float32), (Y + (Y2[:m] - Y) * u + CY).astype(np.float32)
            if self.spr is None: self.L.draw(m, P_(X), P_(Y), P_(RR), P_(self.C), P_(f), w, h, P_(o), P_(a), F_(1 / 12))
            else: N1 = self.S[min(j + 1, len(self.S) - 1)][4][:m]; an = (self.S[j][4] + (N1 - self.S[j][4]) * u).astype(np.float32); self.L.stamp(m, P_(X), P_(Y), P_(RR), P_(an), self.pic.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), P_(f), P_(self.spr), things.S, w, h, P_(o), P_(a), F_(1 / 12), F_(1.03))
        a = np.clip(a, 0, 1)[..., None]; hot = {self.total // 2: .55, self.total: 1.0}.get(n, .18 if n == self.total // 4 else 0.0); base = self.back(hot if i < self.land else max(0, 1 - (i - self.land) / 14)); img = base * (1 - a) + o
        s = cv2.resize(o, (w // 6, h // 6), interpolation=cv2.INTER_AREA); s = (cv2.GaussianBlur(s, (0, 0), 7) * .34 + cv2.GaussianBlur(s, (0, 0), 2.2) * .26) * (1 if self.spr is None else .32); img += cv2.resize(s, (w, h), interpolation=cv2.INTER_LINEAR); im = np.clip(img, 0, 255).astype(np.uint8)
        im = self.metal(im, i, fl, hot); im = im.astype(np.float32) if 0 else im
        if 0 <= i - self.land < 5: k = (1 - (i - self.land) / 5.0) * .5; im = np.clip(im * (1 - k * .3) + np.float32((255, 226, 180)) * k * .5, 0, 255).astype(np.uint8)
        top = '{:,}'.format(n); burst = i >= self.land; pop = 1 + .16 * fl; c = (255, 255, 255) if n < self.total // 4 else (255, 224, 150) if n < self.total // 2 else (255, 150, 60) if not burst else (255, 92, 60)
        return self.type(im, [(top, HEAD, int(136 * pop), c, W / 2, 262), ('it held %s.' % HOLDS[self.total] if burst else 'every %s doubles them. this ring holds %s' % (VERB[self.kind], HOLDS[self.total]), HEAD, 38, (214, 218, 230), W / 2, 366)], credit=(170, 174, 188), cy=1450)

    def back(self, hot):
        k = round(hot * 20)
        if getattr(self, '_bk', None) != k:
            yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32); d = np.hypot(xx * 4 - CX, yy * 4 - CY) / R; g = np.exp(-(d / 1.25) ** 2)[..., None]; b = np.float32(self.bg) * (.55 + 1.5 * g) + np.float32((60, 16, 4)) * hot * np.exp(-((d - 1) / .32) ** 2)[..., None]; self._b = cv2.resize(b, (W, H), interpolation=cv2.INTER_CUBIC); self._bk = k
        return self._b

    def metal(self, im, i, fl, hot):
        """The ring, the drum, the beater: drawn with cairo-like care by OpenCV at four times the precision, over the balls that lie behind the skin's rim."""
        z = 4; S = lambda x, y: (int((CX + x) * 2 ** z), int((CY + y) * 2 ** z)); over = np.zeros((H, W, 4), np.uint8); L = lambda p, q, c, t: cv2.line(over, S(*p), S(*q), (*c, 255), t, cv2.LINE_AA, z); u = (i - self.land) / FPS; n_ = self.count(i); col = mix(mix((176, 226, 255), (255, 214, 130), min(1, hot * 2)), (255, 84, 30), max(0, hot * 2 - 1))
        wob = 1.0 + ((.004 + .012 * (n_ >= self.total)) * hot * math.sin(i * 2.1) if u < 0 else 0)
        glow = np.zeros((H // 4, W // 4, 3), np.uint8)
        if u < 0:
            cv2.circle(over, S(0, 0), int(R * wob * 16), (*col, 255), 7, cv2.LINE_AA, z); cv2.circle(over, S(0, 0), int((R * wob - 1) * 16), (255, 255, 255, 255), 2, cv2.LINE_AA, z); cv2.circle(glow, (CX // 4, CY // 4), int(R / 4), col, 4, cv2.LINE_AA)
            H1 = self.heat[i]
            for k in np.argwhere(H1 > 3)[:, 0]: b = min(1.0, H1[k] / 60); cv2.ellipse(glow, (CX // 4, CY // 4), (int(R / 4), int(R / 4)), 0, float(k) - 2, float(k) + 3, tuple(int(v * b) for v in (255, 255, 255)), 5, cv2.LINE_AA)
        elif u < 2.4:                                                           # it goes: arcs of it, turning, falling
            sl = .30 * min(u, .4) + max(0, u - .4) * .95
            for a, k, w in self.arcs:
                m = math.radians(a + 10); x = 1250 * k * sl * math.cos(m); y = 1250 * k * sl * math.sin(m) - 300 * sl + 900 * sl * sl; th = math.radians(w * 22 * sl * 3); P = []
                for q in np.linspace(a + 1, a + 19, 9): px, py = R * math.cos(math.radians(q)) - R * math.cos(m), R * math.sin(math.radians(q)) - R * math.sin(m); P.append(S(R * math.cos(m) + x + px * math.cos(th) - py * math.sin(th), R * math.sin(m) + y + px * math.sin(th) + py * math.cos(th)))
                cv2.polylines(over, [np.int32(P)], False, (*mix((255, 150, 70), (255, 236, 210), .4), 255), 7, cv2.LINE_AA, z); cv2.polylines(glow, [np.int32(P) // 4], False, (255, 110, 40), 4, cv2.LINE_AA, z)
        dn = 0 if u < 0 else 1500 * max(0, u - .12) ** 2                         # the drum drops out of the picture with the rest
        if dn < 1300:
            sk = SKIN + 16 * fl * math.cos((i - max([k for k in self.hits if k <= i], default=0)) * 1.9); D1, D2, D3 = (30, 34, 46), (52, 58, 76), (92, 100, 124)
            for s in (-1, 1):                                                   # the slopes, filled down to the ring
                x0, y0, x1, y1, t = -R * .93, 150, -PW - 30, SKIN - 6, 26; x0, x1 = x0, x1
                if self.kind == 'cymbals': break
                pts = [(s * x0, y0 - 24)] + [(s * (x1 - 4), y1 - 24), (s * (x1 + 6), y1 + 46)] + [(s * -R * .985 * math.sin(math.radians(q)), R * .985 * math.cos(math.radians(q))) for q in np.linspace(28, 71, 12)]
                cv2.fillPoly(over, [np.int32([S(x, y + dn) for x, y in pts])], (*D1, 255), cv2.LINE_AA, z); L((s * (x0 + 6), y0 - 22 + dn), (s * x1, y1 - 24 + dn), D3, 6)
            if self.kind == 'drum': self.drum(over, S, L, sk, dn, z)
        if self.kind == 'pan': self.pan(over, S, L, self.pan_y(i), z)
        elif self.kind == 'cymbals': self.cymbals(over, S, L, i, u, z)
        else: self.beater(over, L, i, u)
        al = over[..., 3:].astype(np.float32) / 255; o = im * (1 - al) + over[..., :3] * al; g = cv2.GaussianBlur(glow, (0, 0), 5).astype(np.float32) * (.55 + .5 * hot) + cv2.GaussianBlur(glow, (0, 0), 16).astype(np.float32) * (.5 + 1.0 * hot); o += cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
        if fl > 0 and u < .2: m = np.zeros((H // 4, W // 4), np.float32); k = (1 - fl) * 5; cv2.circle(m, (CX // 4, int((CY + (170 if self.kind == 'cymbals' else SKIN)) / 4)), int(30 + k * 26), .55 * fl, 5, cv2.LINE_AA); yy, xx = np.ogrid[0:H // 4, 0:W // 4]; m *= ((xx * 4 - CX) ** 2 + (yy * 4 - CY) ** 2 < R * R); o += cv2.resize(cv2.GaussianBlur(m, (0, 0), 3), (W, H))[..., None] * np.float32((190, 220, 255))
        return np.clip(o, 0, 255).astype(np.uint8)


    def drum(self, over, S, L, sk, dn, z):
        D1 = (30, 34, 46)
        y = sk + dn; cv2.ellipse(over, S(0, SKIN + 62 + dn), (int((PW + 24) * 16), int(22 * 16)), 0, 0, 360, (*D1, 255), -1, cv2.LINE_AA, z); cv2.fillPoly(over, [np.int32([S(-PW - 24, SKIN + 8 + dn), S(PW + 24, SKIN + 8 + dn), S(PW + 24, SKIN + 62 + dn), S(-PW - 24, SKIN + 62 + dn)])], (150, 34, 44, 255), cv2.LINE_AA, z)
        for x in range(-150, 151, 60): L((x, SKIN + 12 + dn), (x, SKIN + 62 + dn), (214, 176, 96), 7)
        for yy in (SKIN + 60,): L((-PW - 26, yy + dn), (PW + 26, yy + dn), (206, 210, 222), 10)
        P = [S(-PW - 26 + q * (2 * PW + 52) / 16, SKIN + dn + (sk - SKIN) * math.sin(math.pi * q / 16)) for q in range(17)]; cv2.polylines(over, [np.int32(P)], False, (250, 246, 234, 255), 13, cv2.LINE_AA, z); L((-PW - 30, SKIN + 6 + dn), (-PW - 14, SKIN + 6 + dn), (226, 230, 240), 20); L((PW + 14, SKIN + 6 + dn), (PW + 30, SKIN + 6 + dn), (226, 230, 240), 20)

    def beater(self, over, L, i, u):
        y = self.head_y(i); q = 1.0
        L((0, y - 60), (0, -R - 900 if u >= 0 else -R - 26), (120, 128, 150), 25); L((-5, y - 60), (-5, -R - 900 if u >= 0 else -R - 26), (206, 214, 232), 7)
        if u < 0: cv2.rectangle(over, (CX - 44, int(CY - R - 34)), (CX + 44, int(CY - R + 10)), (70, 78, 98, 255), -1, cv2.LINE_AA); cv2.rectangle(over, (CX - 44, int(CY - R - 34)), (CX + 44, int(CY - R - 26)), (150, 160, 186, 255), -1, cv2.LINE_AA)
        L((-62, y - 34), (62, y - 34), (214, 206, 190), 68); L((-60, y - 46), (60, y - 46), (246, 240, 226), 26); L((-66, y - 70), (66, y - 70), (150, 34, 44), 18); L((-60, y - 74), (60, y - 74), (214, 70, 76), 5)

    def pan(self, over, S, L, y, z):
        """A cast-iron pan from the side, its handle out through the ring."""
        L((PW + 16, y - 20), (R + 210, y - 74), (66, 44, 34), 34); L((PW + 60, y - 38), (R + 200, y - 80), (150, 96, 62), 15)
        if y < SKIN + 200: cv2.fillPoly(over, [np.int32([S(-PW - 6, y), S(PW + 6, y), S(PW + 6, SKIN + 58), S(-PW - 6, SKIN + 58)])], (30, 34, 46, 255), cv2.LINE_AA, z); [L((-PW + 20 + k * 52, y + 30), (-PW + 20 + k * 52, SKIN + 50), (52, 58, 76), 9) for k in range(7) if y + 34 < SKIN + 50]
        P = [(-PW - 34, y - 54), (-PW - 8, y + 22), (PW + 8, y + 22), (PW + 34, y - 54), (PW + 16, y - 54), (PW - 6, y - 2), (-PW + 6, y - 2), (-PW - 16, y - 54)]; cv2.fillPoly(over, [np.int32([S(*p) for p in P])], (46, 50, 62, 255), cv2.LINE_AA, z)
        L((-PW + 2, y + 12), (PW - 2, y + 12), (28, 30, 40), 14); L((-PW - 30, y - 53), (-PW - 16, y - 53), (168, 176, 196), 7); L((PW + 18, y - 53), (PW + 30, y - 53), (168, 176, 196), 7); L((-PW + 8, y - 3), (PW - 8, y - 3), (104, 112, 134), 5)

    def cymbals(self, over, S, L, i, u, z):
        """Two crash cymbals seen from the side, each on its own arm through the ring."""
        g = self.gap(i)
        for s in (-1, 1):
            x = s * (g + 11); L((x + s * 20, 170), (s * (R + 40) if u < 0 else x + s * 900, 170), (120, 128, 150), 24); L((x + s * 20, 164), (s * (R + 40) if u < 0 else x + s * 900, 164), (206, 214, 232), 7)
            if u < 0: cv2.rectangle(over, (int(CX + s * (R + 6) - 24), CY + 170 - 40), (int(CX + s * (R + 6) + 24), CY + 170 + 40), (78, 86, 108, 255), -1, cv2.LINE_AA)
            P = [(x + s * 44, -28), (x + s * 8, 84), (x + s * 6, 256), (x + s * 44, 368), (x + s * 30, 372), (x - s * 11, 254), (x - s * 11, 86), (x + s * 30, -32)]; cv2.fillPoly(over, [np.int32([S(*p) for p in P])], (232, 178, 66, 255), cv2.LINE_AA, z); L((x + s * 34, -26), (x - s * 7, 90), (255, 232, 150), 6); L((x - s * 7, 90), (x - s * 7, 250), (255, 232, 150), 6)
            cv2.ellipse(over, S(x + s * 14, 170), (int(30 * 16), int(48 * 16)), 0, 0, 360, (206, 148, 44, 255), -1, cv2.LINE_AA, z); cv2.ellipse(over, S(x + s * 10, 160), (int(18 * 16), int(26 * 16)), 0, 0, 360, (250, 208, 104, 255), -1, cv2.LINE_AA, z); L((x + s * 40, 170), (x + s * 58, 170), (180, 40, 52), 40)


if __name__ == '__main__': main(Video)
