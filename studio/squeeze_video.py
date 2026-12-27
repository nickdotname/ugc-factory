#!/usr/bin/env python3
"""Something squeezes, and whatever it catches becomes two (@physics.bounce.lab, style `squeeze`).

    python studio/squeeze_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,60,200        (the stretch is the song's own drop: ring_video.DROPS)

2026-12-27, Dylan on ring_video.py: "the machine shouldn't just push down it should also squeeze between two. Some are octopuses doing it". What the ones people
watch have in common (17.3M and 15.6M views on a page with 401 followers; seen frame by frame): two surfaces MEET, and only what is between
them splits; one ball is alone for the first seconds and slips out before it is caught; the ring turns from white to red as it fills; a limit.
Ours, by `who`: `octopus` (sits at the foot of the ring, two arms close over its head, its eyes follow them), `crab` (two claws), `accordion`
(a wall of bellows from each side). They close on the song's beat; the ring goes on the drop. Every ball is simulated (studio/ring/balls.c);
how wide a squeeze counts is chosen so that the ring is full on the drop, nothing else is. Knobs: who (the subject), thing, palette."""
import ring_video as G
from ring_video import *

WHO = ['octopus', 'crab', 'accordion']
LINE_ = {'octopus': 'everything he squeezes becomes two', 'crab': 'everything he pinches becomes two', 'accordion': 'everything it squeezes becomes two'}
LEAD = 19.0                                                   # seconds before the drop


def poly(over, S, P, c, z=4): cv2.fillPoly(over, [np.int32([S(*p) for p in P])], (*c, 255), cv2.LINE_AA, z)


class Video(G.Video):
    STYLE, AFTER = 'squeeze', 3.1

    def __init__(self, song_dir, seed, t0, t1):
        slug = os.path.basename(os.path.normpath(song_dir)); song = json.load(open(os.path.join(song_dir, 'song.json')))
        if slug not in DROPS: print('not rendered: no drop known for %s' % slug); sys.exit(3)
        r = random.Random(seed); self.who = K.pick('who', WHO, r); self.thing = K.pick('thing', ['marbles', 'donuts', 'fruit', 'popcorn', 'ducks'], r, [6, 1, 1, 1, 1]); self.kind = 'squeeze'; self.total = 1024 if self.thing == 'marbles' else 512
        self.drop = min(song['beat_times'], key=lambda b: abs(b - DROPS[slug])); first = max([a[1] for a in song.get('not_music') or ()] + [0]); t0 = max(first, self.drop - LEAD); self.spb = 60 / float(song['tempo'])
        self.SECS = (1, self.drop - t0 + self.AFTER + .5); Base.__init__(self, song_dir, seed, t0, self.drop + self.AFTER + 5)

    def plan(self, r):
        self.bg, self.cols = PALS[K.pick('palette', sorted(PALS), r)]; self.L = lib(); self.land = min(self.B, key=lambda b: abs(b - (self.drop - self.t0) * FPS)); at = self.B.index(self.land); self.n = min(self.a['n'], self.land + int(self.AFTER * FPS) + TAIL); every = 2 if self.spb < .56 else 1
        self.hits = [self.B[k] for k in range(at - 1, 0, -1) if ((at - k) % every == 0 or (self.who != 'octopus' and at - k < 10)) and self.B[k] > 20][::-1]; self.r = {'octopus': 12.0, 'crab': 11.9, 'accordion': 11.6}[self.who] * math.sqrt(1024 / self.total); self.spr = None if self.thing == 'marbles' else things.make(self.thing)
        self.start(); lo, hi = .0, 1.0; best = None
        for _ in range(9):                                                      # how generous a squeeze is: full on the last one before the drop, not sooner
            self.reach = (lo + hi) / 2; self.simulate(np.random.default_rng(self.seed)); full = next((k for k, c in enumerate(self.tally) if c >= self.total), None)
            if full is None: lo = self.reach
            else: best = self.reach; hi = self.reach
            if full is not None and full >= len(self.hits) - 1: break
        if best is None: print('not rendered: it never fills (%d of %d)' % (max(self.tally), self.total)); sys.exit(3)
        if self.tally[-1] < self.total or self.reach != best: self.reach = best; self.simulate(np.random.default_rng(self.seed))
        self.facts = dict(who=self.who, squeezes=len(self.hits), things=self.total, reach=round(self.reach, 3), tally=self.tally[::3])

    def start(self):
        """Where the one ball comes in, tried on the real thing: it slips out of the first two squeezes and is caught by the third."""
        self.reach = .5; self.first = None
        for k in range(400):
            g = np.random.default_rng(self.seed * 1000 + k); self.first = (float(g.uniform(-190, 190)), -320.0, float(g.uniform(-330, 330))); self.simulate(np.random.default_rng(self.seed), upto=self.hits[4] + 2)
            if self.tally[:3] == [1, 1, 2]: return
        self.first = (60.0, -320.0, 90.0)

    # ---- how closed it is
    def blow(self, f):
        nxt = min([h for h in self.hits if h >= f], default=None); last = max([h for h in self.hits if h <= f], default=None); up = 0.0 if last is None else 1 - ease((f - last - 2) / max(7, .52 * ((nxt or self.land + 6) - last)))
        if nxt is None: return up
        if nxt == f: return 1.0
        w = min(11.0, .5 * (nxt - (last if last is not None else nxt - 30))); return up if nxt - f > w else max(up, ease(1 - (nxt - f) / w) ** 1.5)

    def shut(self, f): return self.blow(f) * self.room(f) * (1 - self.away(f))
    def room(self, f): n = self.now_n if hasattr(self, 'now_n') else 1; return 1 - (.50 * (n / self.total) ** .7 if self.who == 'octopus' else .70 * (n / self.total) ** .42)          # a full ring cannot be squeezed flat

    # ---- the squeezers: a pair of lines (right one, the left is its mirror), foot to tip, with thickness
    def arm(self, c):
        """Points and radii of the right-hand jaw when it is closed by c (0..1)."""
        if self.who == 'octopus':
            n = 15; L = 31.0; th = -.16; x, y = 74.0, 232.0; P = [(x, y)]                 # up and out, then the tip folds in over the head
            for k in range(n):
                u = k / (n - 1); open_ = -.34 - 1.55 * u + .35 * u * u; shut_ = -.55 - 2.55 * u ** .62 if u < .3 else -.55 - 1.21 - 1.00 * (u - .3) - .55 * (u - .3) ** 2; a = open_ + (shut_ - open_) * c; x += L * math.cos(a); y += L * math.sin(a); P.append((max(x, 9.0 + 14 * (1 - u)), y))
            return P, [31 - 21 * (k / n) for k in range(n + 1)]
        if self.who == 'crab':
            px, py = 300 - 168 * c, 150; a = .62 * (1 - c) + .02; P = []            # the claw's inner edge: a curve that meets its mirror
            for k in range(9): u = k / 8 * 2 - 1; bx = -30 * (1 - u * u) + 8; by = u * 150; P.append((px + bx * math.cos(a) - by * math.sin(a) * .25 - 78 * c, py + by))
            return P, [17] * 9
        x = 300 - 273 * c; return [(x, -110 + k * 55.0) for k in range(8)], [13] * 8

    def jaws(self, t, dt):
        P0, R0 = self.arm(self.shut(t)); P1, _ = self.arm(self.shut(t + dt)); o = []; k = FPS / dt
        for s in (1, -1):
            for i in range(len(P0) - 1):
                (ax, ay), (bx, by) = P0[i], P0[i + 1]; (cx, cy), (dx, dy) = P1[i], P1[i + 1]; o.append((s * ax, ay, s * bx, by, (R0[i] + R0[i + 1]) / 2, s * ((cx + dx) - (ax + bx)) / 2 * k, ((cy + dy) - (ay + by)) / 2 * k))
            if self.who == 'accordion': x0, x1 = P0[0][0], 460; o += [(s * x0, -110, s * x1, -110, 13, 0, 0)]
            if self.who == 'crab': (x, y) = P0[4]; o += [(s * (x + 46), y - 130, s * (x + 46), y + 130, 40, s * (P1[4][0] - x) * k, 0), (s * (x + 150), y + 80, s * 340, 330, 24, 0, 0)]
        return o

    def walls(self): return {'octopus': [(-52, 268, 52, 268, 78), (-250, 432, 250, 432, 62)], 'crab': [(-120, 430, 120, 430, 112), (-330, 400, -120, 400, 60), (330, 400, 120, 400, 60)], 'accordion': [(-420, 350, 420, 350, 44)]}[self.who]

    def caught(self, X, Y, f):
        """What is between the two when they meet: nearer to the middle than the jaw is, at its height."""
        P, Rr = self.arm(self.shut(f)); P = np.array(P); i = np.argsort(P[:, 1]); top, foot = P[:, 1].min(), P[:, 1].max(); edge = np.interp(Y, P[i, 1], P[i, 0]) + (-6 if self.who == 'octopus' else 2)
        if self.who == 'octopus': foot = 196
        if self.who != 'octopus': top -= 40 + 60 * self.reach; edge = edge + 30 * self.reach
        g = 20 + 300 * self.reach; mid = (foot + top) / 2; h = (foot - top) / 2; return (np.abs(X) < edge) & (np.abs(Y - mid) < h * min(1.0, .35 + self.reach * 1.1)) & (np.abs(X) < g)

    def simulate(self, g, upto=None):
        n = 1; M = 2100; X, Y, VX, VY, RR, A = (np.zeros(M, np.float32) for _ in range(6)); X[0], Y[0], VX[0] = self.first; RR[:] = self.r; gen = np.zeros(M, int); born = np.full(M, -99.0); self.S = []; heat = np.zeros(360, np.float32); Q = 4; self.heat = []; self.tally = []; self.now_n = 1; self.counts = []; lit = np.zeros(M, np.float32); self.lit = []
        for f in range(upto or self.n):
            self.now_n += (n - self.now_n) * .12
            for q in range(Q):
                t = f + q / Q; gone = t > self.land + 1; seg = [w + (0, 0) for w in self.walls()] + self.jaws(t, 1 / Q) if not gone else []; s = np.array(seg, np.float32).reshape(-1, 7); slow = 1.0 if not gone else .30 + .70 * ease((t - self.land - 12) / 34); a = np.clip((t - born[:n]) / 5.0, 0, 1); RR[:n] = self.r * (.45 + .55 * a)
                self.L.step(n, P_(X), P_(Y), P_(VX), P_(VY), P_(RR), F_(R - 5), 0 if gone else 1, F_(1500.0 if gone else 820.0), F_(slow / FPS / Q), 7, len(s), P_(s) if len(s) else None, P_(heat))
                A[:n] += np.clip(VX[:n], -900, 900) * slow / FPS / Q / RR[:n] * .8; self.S.append((X[:n].copy(), Y[:n].copy(), RR[:n].copy(), n, A[:n].copy()))
                if f + 1 in self.hits and q == Q - 1:
                    w = np.nonzero(self.caught(X[:n], Y[:n], f + 1))[0]; w = w[:max(0, self.total - n)]; k = len(w); m = n + k
                    if k:
                        an = g.uniform(0, 2 * math.pi, k); d = self.r * .5; v = 300 if n < 200 else 130; X[n:m] = X[w] + d * np.cos(an); Y[n:m] = Y[w] + d * np.sin(an); A[n:m] = A[w] + g.uniform(-1, 1, k); X[w] -= d * np.cos(an); Y[w] -= d * np.sin(an); VX[n:m] = VX[w] + v * np.cos(an); VY[n:m] = VY[w] + v * np.sin(an) - v; VX[w] -= v * np.cos(an); VY[w] -= v * np.sin(an) + v
                        gen[n:m] = gen[w] + 1; born[n:m] = f + 1; born[w] = f + 1; lit[w] = 1; lit[n:m] = 1; n = m
                    self.tally.append(n)
                if f + 1 == self.land and q == Q - 1: a = np.arctan2(Y[:n], X[:n]); q2 = np.hypot(X[:n], Y[:n]) / R; k = (700 + 1500 * q2) * g.uniform(.6, 1.25, n); VX[:n] += k * np.cos(a); VY[:n] += k * np.sin(a) - 420
            self.heat.append(heat.copy()); heat *= .84; self.lit.append(lit[:n].copy()); lit *= .72
        self.gen = gen[:n].copy(); self.arcs = [(a, float(g.uniform(.75, 1.3)), float(g.uniform(-5, 5))) for a in np.arange(0, 360, 20)]; base = np.float32(self.cols)[(self.gen + (np.arange(n) % 3 == 0)) % 11]; self.C = np.clip(base * g.uniform(.86, 1.08, (n, 1)), 0, 255).astype(np.float32); self.pic = g.integers(0, 1 if self.spr is None else len(self.spr), M).astype(np.int32)

    # ---- the picture
    def picture(self, i):
        w, h = W, H; o = np.zeros((h, w, 3), np.float32); a = np.zeros((h, w), np.float32); n = self.count(i); f = np.zeros(2100, np.float32); L1 = self.lit[min(i, len(self.lit) - 1)]; f[:len(L1)] = .7 * L1
        for q in range(12):
            j = i * 4 + q // 3; u = (q % 3) / 3; X, Y, RR, m, A0 = self.S[j]; X2, Y2 = self.S[min(j + 1, len(self.S) - 1)][:2]; X, Y = (X + (X2[:m] - X) * u + CX).astype(np.float32), (Y + (Y2[:m] - Y) * u + CY).astype(np.float32)
            if self.spr is None: self.L.draw(m, P_(X), P_(Y), P_(RR), P_(self.C), P_(f), w, h, P_(o), P_(a), F_(1 / 12))
            else: self.L.stamp(m, P_(X), P_(Y), P_(RR), P_(A0.astype(np.float32)), self.pic.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), P_(f), P_(self.spr), things.S, w, h, P_(o), P_(a), F_(1 / 12), F_(1.03))
        o /= np.maximum(a, 1)[..., None]; a = np.clip(a, 0, 1)[..., None]; full = n / self.total; hot = ease((full - .28) / .72); self.warm = hot; back = self.back(hot if i < self.land else max(0, 1 - (i - self.land) / 14)); img = back.copy(); img = self.behind(img, i); img = img * (1 - a) + o
        s = cv2.resize(o, (w // 6, h // 6), interpolation=cv2.INTER_AREA); s = (cv2.GaussianBlur(s, (0, 0), 7) * .34 + cv2.GaussianBlur(s, (0, 0), 2.2) * .26) * (1 if self.spr is None else .3); img += cv2.resize(s, (w, h), interpolation=cv2.INTER_LINEAR); im = self.metal(np.clip(img, 0, 255).astype(np.uint8), i, 0.0, hot)
        if 0 <= i - self.land < 5: k = (1 - (i - self.land) / 5.0) * .5; im = np.clip(im * (1 - k * .3) + np.float32((255, 226, 180)) * k * .5, 0, 255).astype(np.uint8)
        burst = i >= self.land; last = max([k for k in self.hits if k <= i], default=-99); pop = 1 + .10 * max(0, 1 - (i - last) / 5.0) * (n > 1); c = mix(mix((255, 255, 255), (255, 214, 120), min(1, hot * 2)), (255, 92, 48), max(0, hot * 2 - 1)); lim = HOLDS[self.total]
        return self.type(im, [('{:,}'.format(n), HEAD, int(136 * pop), c, W / 2, 262), ('the ring held %s.' % lim if burst else '%s. this ring holds %s' % (LINE_[self.who], lim), HEAD, 37, (214, 218, 230), W / 2, 366)], credit=(170, 174, 188), cy=1450)

    def paint(self, img, i, front):
        z = 4; over = np.zeros((H, W, 4), np.uint8); S = lambda x, y: (int((CX + x) * 16), int((CY + y) * 16)); self.now_n = self.count(i); getattr(self, self.who)(over, S, i, front); al = over[..., 3:].astype(np.float32) / 255; return img * (1 - al) + over[..., :3] * al

    def behind(self, img, i): return self.paint(img, i, False)

    def metal(self, im, i, fl, hot):
        o = self.paint(im.astype(np.float32), i, True); z = 4; S = lambda x, y: (int((CX + x) * 16), int((CY + y) * 16)); over = np.zeros((H, W, 4), np.uint8); glow = np.zeros((H // 4, W // 4, 3), np.uint8); u = (i - self.land) / FPS; col = mix(mix((176, 226, 255), (255, 214, 130), min(1, hot * 2)), (255, 84, 30), max(0, hot * 2 - 1)); near = max(0, 1 - (self.land - i) / 28.0) if u < 0 else 0; wob = 1 + (.003 * hot + .012 * near) * math.sin(i * 2.1)
        if u < 0:
            cv2.circle(over, S(0, 0), int(R * wob * 16), (*col, 255), 7, cv2.LINE_AA, z); cv2.circle(over, S(0, 0), int((R * wob - 1) * 16), (255, 255, 255, 255), 2, cv2.LINE_AA, z); cv2.circle(glow, (CX // 4, CY // 4), int(R / 4), col, 4, cv2.LINE_AA); H1 = self.heat[i]
            for k in np.argwhere(H1 > 3)[:, 0]: b = min(1.0, H1[k] / 60); cv2.ellipse(glow, (CX // 4, CY // 4), (int(R / 4), int(R / 4)), 0, float(k) - 2, float(k) + 3, tuple(int(v * b) for v in (255, 255, 255)), 5, cv2.LINE_AA)
            r = random.Random(3)
            for k in range(int(9 * ease((hot - .75) / .25))):                  # it cracks before it goes
                a = r.uniform(0, 6.28); P = [(R * math.cos(a), R * math.sin(a))]
                for _ in range(4): a += r.uniform(-.05, .05); q = R + r.uniform(8, 16) * len(P) * r.choice((-1, 1)); P.append((q * math.cos(a), q * math.sin(a)))
                cv2.polylines(over, [np.int32([S(*p) for p in P])], False, (255, 240, 220, 255), 3, cv2.LINE_AA, z)
        elif u < 2.4:
            sl = .30 * min(u, .4) + max(0, u - .4) * .95
            for a, k, w in self.arcs:
                m = math.radians(a + 10); x = 1250 * k * sl * math.cos(m); y = 1250 * k * sl * math.sin(m) - 300 * sl + 900 * sl * sl; th = math.radians(w * 66 * sl); P = []
                for q in np.linspace(a + 1, a + 19, 9): px, py = R * math.cos(math.radians(q)) - R * math.cos(m), R * math.sin(math.radians(q)) - R * math.sin(m); P.append(S(R * math.cos(m) + x + px * math.cos(th) - py * math.sin(th), R * math.sin(m) + y + px * math.sin(th) + py * math.cos(th)))
                cv2.polylines(over, [np.int32(P)], False, (255, 184, 136, 255), 7, cv2.LINE_AA, z); cv2.polylines(glow, [np.int32(P) // 4], False, (255, 110, 40), 4, cv2.LINE_AA, z)
        al = over[..., 3:].astype(np.float32) / 255; o = o * (1 - al) + over[..., :3] * al; g = cv2.GaussianBlur(glow, (0, 0), 5).astype(np.float32) * (.55 + .5 * hot) + cv2.GaussianBlur(glow, (0, 0), 16).astype(np.float32) * (.5 + 1.0 * hot); return np.clip(o + cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR), 0, 255).astype(np.uint8)

    # ---- the characters
    def limb(self, over, S, P, Rr, c, dk, lt, suck=None, side=1):
        """A soft arm: a run of discs under a spline, lit along its upper edge, suckers on the inside."""
        t = np.linspace(0, len(P) - 1, 90); P = np.array(P); X = np.interp(t, range(len(P)), P[:, 0]); Y = np.interp(t, range(len(P)), P[:, 1]); q = np.interp(t, range(len(P)), Rr); X = cv2.GaussianBlur(X[None].astype(np.float32), (9, 1), 0, borderType=cv2.BORDER_REPLICATE)[0]; Y = cv2.GaussianBlur(Y[None].astype(np.float32), (9, 1), 0, borderType=cv2.BORDER_REPLICATE)[0]
        for x, y, r in zip(X, Y, q): cv2.circle(over, S(x, y), int((r + 3) * 16), (*dk, 255), -1, cv2.LINE_AA, 4)
        for x, y, r in zip(X, Y, q): cv2.circle(over, S(x, y), int(r * 16), (*c, 255), -1, cv2.LINE_AA, 4)
        dx, dy = np.gradient(X), np.gradient(Y); l = np.hypot(dx, dy) + 1e-6; nx, ny = dy / l * side, -dx / l * side
        for k in range(4, 86): cv2.circle(over, S(X[k] + nx[k] * q[k] * .42, Y[k] + ny[k] * q[k] * .42), int(q[k] * .30 * 16), (*lt, 255), -1, cv2.LINE_AA, 4)
        if suck:
            k = 12.0
            while k < 88: j = int(k); e = q[j]; cv2.circle(over, S(X[j] - nx[j] * e * .52, Y[j] - ny[j] * e * .52), int(e * .33 * 16), (*suck, 255), -1, cv2.LINE_AA, 4); cv2.circle(over, S(X[j] - nx[j] * e * .52, Y[j] - ny[j] * e * .52), int(e * .15 * 16), (*dk, 255), -1, cv2.LINE_AA, 4); k += 90 * e * .95 / (l.sum())

    def look(self, i):
        """Where the eyes go: the thing nearest to being caught."""
        X, Y = self.S[min(len(self.S) - 1, i * 4)][:2]; d = np.hypot(X, Y - 40); k = np.argsort(d)[:12]; return float(X[k].mean()), float(Y[k].mean())

    def octopus(self, over, S, i, front):
        h = getattr(self, 'warm', 0); u = (i - self.land) / FPS; dn = 0 if u < 0 else 1500 * max(0, u - .15) ** 2; T = lambda x, y: S(x, y + dn); c = mix((176, 92, 214), (238, 62, 74), h); dk = mix((92, 40, 128), (126, 20, 38), h); lt = mix((214, 146, 240), (255, 138, 130), h); su = mix((250, 206, 236), (255, 214, 190), h); t = i / FPS
        if not front:                                                           # the six arms that only hold on to the ring
            for s in (-1, 1):
                for k, (x1, y1, x2, y2) in enumerate(((300, 250, 432, 90), (240, 330, 392, 214), (190, 380, 318, 318))):
                    wv = 9 * math.sin(t * 2.2 + k * 1.4 + s); P = [(s * 60, 300 + k * 18), (s * (x1 * .55), 330 + k * 20 + wv), (s * x1, y1 + 46 + wv), (s * x2 * .97, y2 + wv * .3), (s * (x2 * .93), y2 - 52 + wv * .5)]; self.limb(over, T, P, [30, 27, 21, 14, 7], mix(c, (0, 0, 0), .30), mix(dk, (0, 0, 0), .3), mix(lt, (0, 0, 0), .35), mix(su, (0, 0, 0), .3), -s)
            return
        P, Rr = self.arm(self.shut(i) if u < 0 else -.25 * ease(u / .3)); b = .5 + .5 * math.sin(t * 3.1); sq = 5 * self.blow(i) if u < 0 else -6
        for s in (1, -1): self.limb(over, T, [(s * x, y) for x, y in P], Rr, c, dk, lt, su, s)
        cv2.ellipse(over, T(0, 326), (int(122 * 16), int(74 * 16)), 0, 0, 360, (*dk, 255), -1, cv2.LINE_AA, 4); cv2.ellipse(over, T(0, 322), (int(118 * 16), int(70 * 16)), 0, 0, 360, (*c, 255), -1, cv2.LINE_AA, 4)
        cv2.ellipse(over, T(0, 268 + sq), (int((112 + sq) * 16), int((90 - sq + b) * 16)), 0, 0, 360, (*dk, 255), -1, cv2.LINE_AA, 4); cv2.ellipse(over, T(0, 266 + sq), (int((108 + sq) * 16), int((86 - sq + b) * 16)), 0, 0, 360, (*c, 255), -1, cv2.LINE_AA, 4); cv2.ellipse(over, T(-34, 214 + sq), (int(40 * 16), int(17 * 16)), -18, 0, 360, (*lt, 255), -1, cv2.LINE_AA, 4)
        for x, y, r in ((60, 226, 8), (76, 250, 5), (-84, 262, 6), (44, 206, 5)): cv2.circle(over, T(x, y + sq), int(r * 16), (*mix(c, dk, .45), 255), -1, cv2.LINE_AA, 4)
        lx, ly = self.look(i); big = 1 + .30 * h + (.35 if u >= 0 else 0); n1 = self.S[min(len(self.S) - 1, i * 4)][3]
        for s in (-1, 1):
            ex, ey = s * 40, 268 + sq; a = math.atan2(ly - ey, lx - ex); cv2.ellipse(over, T(ex, ey), (int(27 * big * 16), int(30 * big * 16)), 0, 0, 360, (*dk, 255), -1, cv2.LINE_AA, 4); cv2.ellipse(over, T(ex, ey), (int(24 * big * 16), int(27 * big * 16)), 0, 0, 360, (255, 252, 244, 255), -1, cv2.LINE_AA, 4)
            p = 13 if u < 0 else 7; q = T(ex + 9 * math.cos(a), ey + 11 * math.sin(a)); cv2.circle(over, q, int(p * 16), (26, 18, 34, 255), -1, cv2.LINE_AA, 4); cv2.circle(over, (q[0] - 70, q[1] - 80), int(4 * 16), (255, 255, 255, 255), -1, cv2.LINE_AA, 4)
            lid = self.blow(i) * .55 if u < 0 and h < .8 else 0
            if lid > .05: cv2.ellipse(over, T(ex, ey), (int(28 * big * 16), int(31 * big * 16)), 0, 180 + 12, 360 - 12, (*c, 255), -1, cv2.LINE_AA, 4) if lid > .5 else None
        my = 318 + sq
        if u >= 0 or h > .85: cv2.ellipse(over, T(0, my + 4), (int(15 * 16), int(19 * 16)), 0, 0, 360, (*mix(dk, (0, 0, 0), .5), 255), -1, cv2.LINE_AA, 4)
        else: cv2.ellipse(over, T(0, my - 8), (int(20 * 16), int(13 * 16)), 0, 20, 160, (*mix(dk, (0, 0, 0), .3), 255), 6, cv2.LINE_AA, 4)

    def crab(self, over, S, i, front):
        h = getattr(self, 'warm', 0); u = (i - self.land) / FPS; out = 0 if u < 0 else 900 * ease(u / .7); c = mix((255, 122, 52), (232, 40, 44), h); dk = mix((168, 58, 22), (110, 12, 26), h); lt = mix((255, 190, 120), (255, 140, 120), h)
        dn = 0 if u < 0 else 1500 * max(0, u - .12) ** 2; T = lambda x, y: S(x, y + dn)
        if not front:
            for s in (-1, 1):
                for k in range(3): x = 170 + k * 62; self.limb(over, T, [(s * 130, 400), (s * (x + 10), 352 + k * 12), (s * (x + 66 - k * 14), 398 + k * 4 - k * 26)], [17, 13, 6], mix(c, (0, 0, 0), .3), mix(dk, (0, 0, 0), .3), mix(lt, (0, 0, 0), .35), None, -s)
            return
        P, _ = self.arm(self.shut(i))
        for s in (-1, 1):
            x4, y4 = P[4]; Q = [(x, y) for x, y in P]; V = lambda x, y: T(s * (x + out * .35), y); sp = lambda pts: np.array([V(*p) for p in pts], np.int32)[None]
            self.limb(over, T, [(s * 150, 392), (s * (250 + out * .2), 378), (s * (max(x4 + 150, 330) + out * .35), 316), (s * (x4 + 158 + out * .35), 226), (s * (x4 + 96 + out * .35), y4 + 6)], [30, 28, 26, 27, 34], c, dk, lt, None, -s)
            A = np.linspace(-math.pi / 2, math.pi / 2, 40); outer = [(x4 + 6 + 128 * math.cos(a) ** .72 + 10 * math.sin(a) ** 2, y4 + 172 * math.sin(a)) for a in A]; inner = [(np.interp(y, [q[1] for q in Q], [q[0] for q in Q]) - 4, y) for y in np.linspace(y4 + 150, y4 - 150, 30)]
            for grow, col in ((1.045, dk), (1.0, c)): sh = np.array(outer + inner); m = np.array([x4 + 60, y4]); cv2.fillPoly(over, [sp(m + (sh - m) * grow)[0]], (*col, 255), cv2.LINE_AA, 4)
            hi = [(x4 + 6 + 104 * math.cos(a) ** .72, y4 + 146 * math.sin(a)) for a in A[7:20]]; cv2.polylines(over, sp(hi), False, (*lt, 255), 15, cv2.LINE_AA, 4)
            sm = [(x4 - 26, y4 + 10), (x4 + 14, y4 + 2), (x4 + 44, y4 + 12), (x4 + 62, y4 + 4)]; cv2.polylines(over, sp(sm), False, (*dk, 255), 8, cv2.LINE_AA, 4)          # where the two fingers part
            for y in np.linspace(y4 - 118, y4 + 118, 9): x = np.interp(y, [q[1] for q in Q], [q[0] for q in Q]) - 5; cv2.circle(over, V(x, y), 9 * 16, (*mix(lt, (255, 255, 255), .45), 255), -1, cv2.LINE_AA, 4)
            for x, y, q in ((78, -52, 9), (96, -18, 6), (84, 60, 8), (58, 92, 5)): cv2.circle(over, V(x4 + x, y4 + y), q * 16, (*mix(c, dk, .4), 255), -1, cv2.LINE_AA, 4)
        lx, ly = self.look(i); sq = 4 * self.blow(i) if u < 0 else -4; cv2.ellipse(over, T(0, 418), (196 * 16, 108 * 16), 0, 180, 360, (*dk, 255), -1, cv2.LINE_AA, 4); cv2.ellipse(over, T(0, 420), (190 * 16, 104 * 16), 0, 180, 360, (*c, 255), -1, cv2.LINE_AA, 4); cv2.ellipse(over, T(0, 418), (190 * 16, 20 * 16), 0, 0, 180, (*c, 255), -1, cv2.LINE_AA, 4); cv2.ellipse(over, T(-70, 346), (50 * 16, 13 * 16), -16, 0, 360, (*lt, 255), -1, cv2.LINE_AA, 4)
        for x, y, q in ((96, 352, 8), (124, 372, 6), (-128, 378, 7), (66, 338, 5)): cv2.circle(over, T(x, y), q * 16, (*mix(c, dk, .45), 255), -1, cv2.LINE_AA, 4)
        big = 1 + .3 * h + (.3 if u >= 0 else 0)
        for s in (-1, 1): ex, ey = s * 34, 352 + sq; a = math.atan2(ly - ey, lx - ex); cv2.circle(over, T(ex, ey), int(25 * big * 16), (*dk, 255), -1, cv2.LINE_AA, 4); cv2.circle(over, T(ex, ey), int(22 * big * 16), (255, 252, 244, 255), -1, cv2.LINE_AA, 4); cv2.circle(over, T(ex + 8 * math.cos(a), ey + 8 * math.sin(a)), int((11 if u < 0 else 6) * 16), (24, 18, 28, 255), -1, cv2.LINE_AA, 4)
        if u >= 0 or h > .85: cv2.ellipse(over, T(0, 398 + sq), (14 * 16, 14 * 16), 0, 0, 360, (*mix(dk, (0, 0, 0), .5), 255), -1, cv2.LINE_AA, 4)
        else: cv2.ellipse(over, T(0, 384 + sq), (22 * 16, 14 * 16), 0, 20, 160, (*mix(dk, (0, 0, 0), .3), 255), 6, cv2.LINE_AA, 4)

    def accordion(self, over, S, i, front):
        u = (i - self.land) / FPS; out = 0 if u < 0 else 900 * ease(u / .7); dn = 0 if u < 0 else 1500 * max(0, u - .12) ** 2
        if not front:                                                           # the floor: a keyboard, cut to the ring
            q = [(R * .99 * math.cos(math.radians(a)), R * .99 * math.sin(math.radians(a)) + dn) for a in np.linspace(43, 137, 30)]; poly(over, S, q, (28, 30, 42)); w = 48
            for k in range(-7, 7):
                x0 = k * w; e = lambda x: math.sqrt(max(0, (R * .985) ** 2 - x * x)); poly(over, S, [(x0 + 2, 308 + dn), (x0 + w - 2, 308 + dn), (x0 + w - 2, min(396, max(308, e(x0 + w))) + dn), (x0 + 2, min(396, max(308, e(x0))) + dn)], (246, 242, 230))
                if k % 7 not in (2, 6): poly(over, S, [(x0 + w - 14, 308 + dn), (x0 + w + 14, 308 + dn), (x0 + w + 14, 352 + dn), (x0 + w - 14, 352 + dn)], (22, 22, 30))
            return
        h = getattr(self, 'warm', 0); x = self.arm(self.shut(i))[0][0][0] + out; red, dk = mix((196, 34, 48), (240, 60, 40), h), (92, 12, 26)
        for s in (-1, 1):
            n = 7; X = np.linspace(x + 24, 474 + out, n + 1)
            for k in range(n):
                a, b = X[k], X[k + 1]; m = (a + b) / 2; poly(over, S, [(s * a, -105), (s * m, -122), (s * m, 292), (s * a, 276)], mix(red, (0, 0, 0), .10)); poly(over, S, [(s * m, -122), (s * b, -105), (s * b, 276), (s * m, 292)], mix(red, (0, 0, 0), .46)); cv2.line(over, S(s * m, -122), S(s * m, 292), (250, 214, 130, 255), 4, cv2.LINE_AA, 4)
            poly(over, S, [(s * (x - 13), -124), (s * (x + 26), -124), (s * (x + 26), 298), (s * (x - 13), 298)], (34, 32, 42)); poly(over, S, [(s * (x - 13), -124), (s * (x - 5), -124), (s * (x - 5), 298), (s * (x - 13), 298)], (244, 236, 214))
            for k in range(8): cv2.circle(over, S(s * (x + 11), -96 + k * 51.5), 8 * 16, (250, 246, 236, 255), -1, cv2.LINE_AA, 4)
            poly(over, S, [(s * (468 + out), -150), (s * (560 + out), -150), (s * (560 + out), 322), (s * (468 + out), 322)], (30, 28, 38))
            for k in range(9): poly(over, S, [(s * (482 + out), -132 + k * 49), (s * (560 + out), -132 + k * 49), (s * (560 + out), -90 + k * 49), (s * (482 + out), -90 + k * 49)], (250, 246, 236))


if __name__ == '__main__': main(Video)
