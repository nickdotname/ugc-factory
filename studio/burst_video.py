#!/usr/bin/env python3
"""Twice the balls, every time, into one tank of glass, until it bursts (@physics.bounce.lab, style `burst`).

    python studio/burst_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/burst_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

One thing to wait for: the glass. A load of balls lands on the song's beat, each as big as everything before it, the camera backs away and
climbs because it has to, the front pane bows, cracks, and on the drop the last load brings it down: a flood of thousands of balls runs down at you.

Real: every ball is simulated (studio/spheres/spheres.c: contact forces, friction, spin), nothing is keyed. The number is how many
have been dropped. The bar is the push of the balls on the front pane, summed from their contacts, against the most it takes; the pane
bows by that push. Chosen: how strong the glass is (it gives at the load it carries on the bar line), and time runs slower for a beat after.
Knobs: balls (the subject: gumballs, beach balls, pool balls, baubles), palette, run (what stands in the flood's way), count, side."""
import math, os, random, sys
import numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'spheres'))
from drop import *
from onewait import W, H, BODY, HEAD, main, fit
import stage as S

# sky low, middle, high; steps (three, taking turns); balls, bottom to top; sun
PALS = {'candy': (('#ff8fb0', '#ffc2cf', '#7fc8ff'), ('#ff5f8f', '#ffd23f', '#3fc1c9'), ('#ff2e63', '#ff9a1f', '#ffe135', '#19d3a2', '#2d7bff', '#a64dff'), (3.0, 2.75, 2.4)),
        'sunset': (('#ff7a4d', '#ffb15e', '#6a4bd8'), ('#7a3ff2', '#ff5e5b', '#ffb52e'), ('#ff2f5e', '#ff7b1a', '#ffd21a', '#ff5fc8', '#8d4dff', '#19c8ff'), (3.3, 2.5, 1.9)),
        'lagoon': (('#19b8c8', '#8be8dc', '#2f7df0'), ('#ff7a59', '#0fa3b1', '#f7f1d0'), ('#ff4d3d', '#ffc31a', '#fff2c8', '#16d6b0', '#1a8cff', '#ff6fb1'), (3.1, 2.9, 2.4)),
        'violet': (('#5b2fd6', '#c06bff', '#241a86'), ('#24c8ff', '#ff4fa3', '#5a32e0'), ('#ff3fa0', '#ffd02e', '#2ef2c0', '#28a8ff', '#ff6a2e', '#c9ff3a'), (2.9, 2.6, 2.7)),
        'mint': (('#7fe0b0', '#d9f7c9', '#4fb4ff'), ('#ffce3a', '#22b573', '#ff6b6b'), ('#ff4a4a', '#ff9d2a', '#ffe85a', '#2ecf6d', '#1f9bff', '#8f5bff'), (3.0, 2.9, 2.4))}
KIND = {'gumballs': 0, 'beachballs': 1, 'poolballs': 2, 'baubles': 3}
SLOW = .24                                              # how slow time runs just after the glass goes
LINES = ['twice as many, every time.\nwhen does the glass break?', 'it doubles every time.\nhow many can the glass hold?', 'same glass. double the balls.\nwatch the front']


def spectrum(pal, t):
    c = np.array([S.srgb(x) for x in pal], np.float32); t = np.mod(np.asarray(t, np.float32), 1) * len(c); a = t.astype(int) % len(c); f = (t - np.floor(t))[:, None]; f = f * f * (3 - 2 * f); return c[a] * (1 - f) + c[(a + 1) % len(c)] * f


class Video(Drop):
    STYLE, AFTER = 'burst', 4.7

    def lead(self, spb):
        o = [(k * b * spb, k, b) for b in (1, 2, 4) for k in (6, 7) if k * b % 4 == 0 or b == 4 or k * b % 2 == 0]; o = [x for x in o if x[2] * spb >= .7]; s, self.steps, self.every = min(o, key=lambda x: abs(x[0] - 7.8)); return self.steps * self.every

    def plan(self, r):
        self.kind = K.pick('balls', sorted(KIND), r); self.pal = K.pick('palette', sorted(PALS), r); self.run = K.pick('run', ['steps', 'pillars', 'towers'], r); self.total = K.pick('count', [4096, 8192], r, [1, 2]); self.side = K.pick('side', [-1, 1], r); self.line = K.pick('line', LINES, r)
        self.r = .13 if self.total == 8192 else .164; self.A, self.T = 2.0, 9.6; self.scene(r); self.simulate(r)
        self.facts = dict(balls=self.total, first=self.total >> self.steps, load=round(self.hold, 1)); self.shot = None

    def scene(self, r):
        P = PALS[self.pal]; st = [S.srgb(x) for x in P[1]]; B, C = [], []; q = random.Random(self.seed + 5); A = self.A
        def box(x0, y0, z0, x1, y1, z1, c, g=.05): B.append((x0, y0, z0, x1, y1, z1)); C.append((*c, g))
        white = (.60, .58, .62); D, U = 2.7, 1.35; self.D, self.U = D, U
        box(-3.1, -.5, -3.1, 3.1, 0, 3.0, white); box(-60, -30, -60, 60, -9 * U - .5, 90, tuple(.6 * a + .3 for a in st[1]))
        for k in range(8): box(-9.5 - k * .9, -30, -14 if k == 0 else 3.0 + D * (k - 1), 9.5 + k * .9, -.5 - U * k, 3.0 + D * k, st[k % 3])
        e = .055
        for sx in (-1, 1):
            for sz in (-1, 1): box(sx * (A + e) - e, 0, sz * (A + e) - e, sx * (A + e) + e, self.T, sz * (A + e) + e, white, .2)
        if self.run == 'pillars':
            for k in range(1, 8):
                n = 3 + k % 2; z = 3.0 + D * (k - .5)
                for j in range(n): x = (j - (n - 1) / 2) * 3.1; h = 1.5 + .25 * k; box(x - .33, -.5 - U * k - .1, z - .33, x + .33, -.5 - U * k + h, z + .33, st[(k + 1) % 3], .12)
        if self.run == 'towers':
            for k in range(1, 8):
                z = 3.0 + D * (k - .5)
                for x in np.arange(-8, 8.1, 1.9):
                    x = x + q.uniform(-.3, .3)
                    if abs(x) < 1.0 + .22 * k or q.random() < .25: continue
                    w = q.uniform(.4, .7); h = q.uniform(1.0, 2.2) + .28 * abs(x); box(x - w, -.5 - U * k - .1, z - w, x + w, -.5 - U * k + h, z + w, st[(k + 1 + q.randrange(2)) % 3], .1)
        self.boxes, self.cols = np.array(B[:64], np.float32), np.array(C[:64], np.float32)

    def simulate(self, r):
        """The whole run, frame by frame, kept: places and turns. The last load is timed so that the pane's worst moment is the drop."""
        rng = np.random.default_rng(self.seed); w = self.w = S.World(self.r, g=25.0, k=1.5e5, sub=84, boxes=self.boxes, tank=(self.A, self.T, 0, 0)); R = self.r; sp = 2 * R * 1.03; m = int((2 * self.A - 2 * R) / sp) + 1
        first = self.total >> self.steps; N = [first] + [first << k for k in range(self.steps)]; hit = [-9.0] + [self.beatf(k * self.every) for k in range(1, self.steps + 1)]; hit[-1] -= 3.0            # the load needs a moment to be felt
        vol = 4 / 3 * math.pi * R ** 3 / (.62 * 4 * self.A ** 2); load = []; done = 0; full = self.total * w.g * 4
        for k, c in enumerate(N):
            top = done * vol; y = self.T + (1.6 if k < self.steps else 2.6); fall = math.sqrt(2 * (y - top) / w.g) if k else .55; load.append([hit[k] / FPS - fall, y if k else top + w.g * fall ** 2 / 2, c, k]); done += c
        t = min(l[0] for l in load); dt = 1 / FPS; self.P, self.Q, self.F, self.time = [], [], [], []; i = int(math.floor(t * FPS)); todo = sorted(load); now = 0.0; kind = KIND[self.kind]; self.hold = 1.0; peak = 0; press = 0.0; self.nb = []
        while i < self.n + 1:
            for l in [l for l in todo if l[0] * FPS <= i]:
                todo.remove(l); c = l[2]; j = np.arange(c); L = m if c >= m * m else max(2, int(math.ceil(math.sqrt(c)))); x, z, y = j % L, j // L % L, j // (L * L); s2 = min(sp * 1.0, (2 * self.A - 2.2 * R) / (L - 1)) if c >= m * m else (2 * self.A - 3 * R) / max(1, L - 1) * .82
                p = np.stack([(x - (L - 1) / 2) * s2, l[1] + R + y * sp * 1.02, (z - (L - 1) / 2) * s2], 1) + rng.normal(0, .012 * R / .13, (c, 3)); p[:, [0, 2]] = np.clip(p[:, [0, 2]], -self.A + R * 1.01, self.A - R * 1.01); v = np.zeros((c, 3)); v[:, 1] = -(i / FPS - l[0]) * w.g; v += rng.normal(0, .12, (c, 3))
                if c < 200: v[:, [0, 2]] += rng.normal(0, 1.3, (c, 2))
                col = spectrum(PALS[self.pal][2], y * 1.0 / max(1, y.max() + 1) * .55 + l[3] * .23 + (rng.normal(0, .02, c) if c > 100 else rng.random(c))) * rng.uniform(.88, 1.08, (c, 1)).astype(np.float32); w.add(p, v, np.clip(col, 0, 1), kind, rng)
            sp_ = 1.0
            if i >= self.land: u = (i - self.land) / FPS; b = self.beatf(self.leadn + 1) / FPS - self.land / FPS; sp_ = 1 if u < .05 else SLOW + (1 - SLOW) * ease((u - max(.5, b * 1.2)) / .45)
            if i == self.land: w.front = 0; now = 0.0
            if i >= 0: self.P.append(w.p.copy()); self.Q.append(w.q.copy()); self.F.append(press); self.nb.append(len(w.p)); self.time.append(now)
            w.step(dt * sp_); now += dt * sp_; press += (w.load - press) * .22; peak = max(peak, press if i < self.land else 0); w.tank[2] = .34 * min(1.2, press / full); i += 1
        self.hold = max(self.F[:self.land + 1]); self.bend = [.34 * min(1.2, f / full) for f in self.F]; self.C = w.c; self.pat = w.pat; self.hits = [round(h) for h in hit[1:-1]] + [self.land]; self.N = np.cumsum(N)
        self.crack(random.Random(self.seed + 9))

    def crack(self, q):
        """One pattern of breaks for the pane: drawn on it as it cracks, and cut along when it goes."""
        A, T = self.A, self.T; cx, cy = q.uniform(.4, .6), .2; rays = 15; an = sorted((k + q.uniform(-.32, .32)) / rays * 2 * math.pi for k in range(rays)); rr = [0, .55, 1.15, 1.95, 3.0, 4.4, 6.2, 8.4, 12]
        V = [[(cx * 2 * A + max(0, a) * q.uniform(.86, 1.14) * math.cos(t + q.gauss(0, .11)), cy * T + a * q.uniform(.86, 1.14) * math.sin(t + q.gauss(0, .11))) for t in an] for a in rr]
        cw, ch = 640, 1536; m = np.zeros((ch, cw), np.float32); X = lambda p: (int(p[0] / (2 * A) * cw * 8), int((1 - p[1] / T) * ch * 8)); L = []
        for a in range(1, len(rr)):
            for k in range(rays):
                L.append((rr[a] / 10, V[a - 1][k], V[a][k]))
                if q.random() < .8 and a < len(rr) - 1: L.append((rr[a] / 10 + .06, V[a][k], V[a][(k + 1) % rays]))
        for v, a, b in sorted(L, reverse=True): cv2.line(m, X(a), X(b), float(min(1, v)), 2, cv2.LINE_8, 3)
        self.map = np.ascontiguousarray(m); tri = []
        for a in range(1, len(rr)):
            for k in range(rays):
                k2 = (k + 1) % rays; quad = [V[a - 1][k], V[a][k], V[a][k2], V[a - 1][k2]]
                for t in ((quad[0], quad[1], quad[2]), (quad[0], quad[2], quad[3])):
                    c = np.mean(t, 0)
                    if not (-.2 < c[0] < 2 * A + .2 and -.2 < c[1] < T + .2): continue
                    t = np.clip(np.array(t), (0, 0), (2 * A, T))
                    e, g = t[1] - t[0], t[2] - t[0]
                    if abs(e[0] * g[1] - e[1] * g[0]) < .02: continue
                    c = t.mean(0); d = math.hypot(c[0] - cx * 2 * A, c[1] - cy * T); f = math.exp(-d / 4.5); tri.append((np.c_[t - c, np.zeros(3)], (c[0] - A, c[1], A), (q.gauss(0, 1.6) + (c[0] - A) * 1.6, q.uniform(-1, 4) * f, (7 + 9 * f) * q.uniform(.7, 1.25)), np.array([q.gauss(0, 1) for _ in range(3)]), q.uniform(2, 9)))
        self.tri = tri

    def shards(self, t):
        o = []
        for v, c, u, ax, w in self.tri:
            p = np.array([c[0] + u[0] * t, c[1] + u[1] * t - 12.5 * t * t, c[2] + u[2] * t]); fa = 1 - ease((t - .9) / .6)
            if fa <= 0: continue
            a = ax / np.linalg.norm(ax); th = w * t; K_ = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); M = np.eye(3) + math.sin(th) * K_ + (1 - math.cos(th)) * K_ @ K_; e = v @ M.T * .97 + p; o.append(np.concatenate([e.ravel(), M @ (0, 0, 1), [fa, 0, 0, 0]]))
        return S.a32(o).reshape(-1, 16) if o else np.zeros((0, 16), np.float32)

    def cam(self, i):
        """Close to the first few, then away and up as it fills; low in front for the break, then over the flood."""
        L = self.land; h = self.top(i); s = self.side; u = i / L; hitd = [i - x for x in self.hits if 0 <= i - x < 12]; sh = sum(math.exp(-d / 3.2) * (.05 + .05 * (x / len(self.hits)) * 2) for x, d in enumerate(hitd)) if hitd else 0
        d0 = 4.5 + 1.25 * h; e = ease((i - L * .62) / (L * .38)); d = d0 + (19.5 - d0) * e * (h / max(h, 6)) ; az = s * (math.radians(38) * (1 - ease(u)) + math.radians(-13) * ease(u) + .10 * math.sin(u * 9)); el = .30 - .20 * ease(u * 1.4); aim = np.array([0, .62 + .50 * h + 1.1 * e, 0])
        if i >= L:                                                                                      # in front of it, low, backing down the steps; then up, to see how much there is
            v = (i - L) / FPS; a = ease(v / 1.9); b = ease((v - 1.7) / 2.6); d = d + 2.0 * a + 6.5 * b + 1.1 * max(0, v - 2.4); el += -.02 * a + .66 * b; az += -s * (.05 * a) + s * .62 * b + s * .15 * max(0, v - 1.7); aim = aim + np.array([0, -4.2 * a - 5.0 * b, 4.0 * a + 8.5 * b])
        at = aim + d * np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)]); fov = 40 + 6 * ease((i - L) / 12) * (i >= L)
        if i >= L: sh = .30 * math.exp(-(i - L) / 7)
        at = at + sh * np.array([math.sin(i * 2.1), math.cos(i * 2.7), 0]); return S.look(at, aim, fov, W, H, .012 * math.sin(i * .05) + sh * .03 * math.sin(i * 1.9), .54)

    def top(self, i):
        """How high the balls stand, smoothed over the loads (the camera must not jump)."""
        if not hasattr(self, '_h'):
            v = 4 / 3 * math.pi * self.r ** 3 / (.62 * 4 * self.A ** 2); h = np.array([self.count(j) * v for j in range(self.n + 2)]); k = 34; ker = np.hanning(2 * k + 1); ker /= ker.sum(); self._h = np.convolve(np.pad(h, k, 'edge'), ker, 'valid')
        return float(self._h[max(0, min(len(self._h) - 1, int(i)))]) * (1 - i % 1) + float(self._h[max(0, min(len(self._h) - 1, int(i) + 1))]) * (i % 1)

    def count(self, i): return int(self.N[min(len(self.N) - 1, sum(1 for h in self.hits if i >= h))])

    def balls(self, i, u):
        a = self.P[i]; n = len(a); b = self.P[min(i + 1, len(self.P) - 1)][:n]; q0, q1 = self.Q[i], self.Q[min(i + 1, len(self.Q) - 1)][:n]; q1 = np.where((q0 * q1).sum(1, keepdims=True) < 0, -q1, q1); q = q0 + (q1 - q0) * u; q /= np.linalg.norm(q, axis=1, keepdims=True)
        return S.a32(a + (b - a) * u), np.full(n, self.r, np.float32), np.ascontiguousarray(self.C[:n]), S.a32(q), np.ascontiguousarray(self.pat[:n])

    def picture(self, i):
        P = PALS[self.pal]
        if self.shot is None: self.shot = S.Shot(W, H, 6); s = [S.srgb(x) for x in P[0]]; self.shot.set(((-.45 * self.side, .95, .62), P[3], s[0], s[1], s[2], 1, 0, .0045), self.boxes, self.cols, (0, -1, 8), 19, (-20, -10.5, -7), .42)
        self.shot.sub = 6 if i < self.land + 20 else 4; A, T = self.A, self.T; g = [(-A, 0, -A, 0, 0, 2 * A, 0, T, 0, 1, 0, 0, 0, 0, 0, 0), (A, 0, -A, 0, 0, 2 * A, 0, T, 0, 1, 0, 0, 0, 0, 0, 0), (-A, 0, -A, 2 * A, 0, 0, 0, T, 0, 0, 0, 1, 0, 0, 0, 0)]; sh = np.zeros((0, 16), np.float32)
        if i < self.land: b = self.bend[i]; g.append((-A, 0, A, 2 * A, 0, 0, 0, T, 0, 0, 0, 1, b * .9, self.cracked(i), 0, 0))
        else: sh = self.shards(self.time[i])
        sh = sh if len(sh) else np.zeros((1, 16), np.float32); o = self.shot.draw(lambda u: self.cam(i + u * .22), lambda u: self.balls(i, u * .22), (S.a32(g), len(g), self.map, self.map.shape[1], self.map.shape[0], sh, len(sh) if i >= self.land else 0), i)
        o = S.develop(o, .66); o = self.shade(o); d = min([i - h for h in self.hits if h <= i] or [99]); n = self.count(i); s = 168 + int(34 * math.exp(-d / 3.5)); f = self.F[i] / self.hold if i < self.land else 1.0
        o = self.type(o, [(self.line, BODY, 52, (255, 255, 255), W / 2, 300, 3), ('{:,}'.format(n), HEAD, s, (255, 255, 255), W / 2, 462, 5)], credit=(255, 255, 255), cy=1490)
        return self.gauge(o, i, f)

    def cracked(self, i):
        k = len(self.hits); v = 0
        for h, a in ((self.hits[k - 3], .14), (self.hits[k - 2], .45)): v = max(v, a * ease((i - h) / 5 + .3) if i >= h else 0)
        if i >= self.land - 4: v = .5 + .5 * ease((i - self.land + 5) / 4)
        return v

    def shade(self, o):
        if not hasattr(self, '_s'): y = np.arange(H, dtype=np.float32); self._s = (1 - .20 / (1 + np.exp((y - 640) / 90)))[:, None, None]
        return (o * self._s).astype(np.uint8)

    def gauge(self, o, i, f):
        """The push on the front pane, as a part of the most it takes."""
        o = o.copy(); x0, x1, y, h = 270, 810, 590, 26; f = max(0, min(1, f)); c = (255, 255, 255) if f < .45 else (255, 214, 60) if f < .8 else (255, 72, 60); v = i - self.land
        if v < 0:
            cv2.line(o, (x0, y), (x1, y), (30, 24, 40), h + 10, cv2.LINE_AA); cv2.line(o, (x0, y), (x1, y), (120, 110, 130), h, cv2.LINE_AA)
            if f > .01: cv2.line(o, (x0, y), (int(x0 + (x1 - x0) * f), y), c, h, cv2.LINE_AA)
        from PIL import Image, ImageDraw; im = Image.fromarray(o); d = ImageDraw.Draw(im); t = 'load on the glass' if v < 0 else 'was too many'
        d.text((W / 2, y + 46 if v < 0 else y - 4), t, font=fit(t, BODY, 36 if v < 0 else 54, 800), fill=(255, 255, 255), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0)); return np.asarray(im)


if __name__ == '__main__': main(Video)
