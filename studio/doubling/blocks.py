"""100 blocks doubling, or one block tripling: which is bigger after 12 steps? Every block is drawn, and every step is a real copy
thrown over, let down or turned out of what is there, so both sides stay solid: 3 ** 12 = 81 x 81 x 81, 100 x 2 ** 12 = 80 x 80 x 64.

531,441 against 409,600. One step before that the hundred still led, 204,800 to 177,147. A head start is only a number of steps:
(3 / 2) ** 12 = 129.7 is the first power past 100.

The world (2026-12-23, Dylan: "a little too still and not enough happening"): one block is 1 long, both sides stand on ruled ground with
a lane between them that is always 10 blocks wide, so nothing ever slides and the very first block, the gold one, stays at the foot of
its wall. The eye starts beside it, travels the whole time (_keys), and flies back down the lane to it. Two crowds of pegs hop to the song
and run when a copy comes down. Drawn by trace.py."""
import math
import numpy as np, cv2
from PIL import Image, ImageDraw
from race import *
import trace as T3
import dominoes as D

LOOKS = {'peach': dict(sky=[(255, 226, 200), (120, 186, 220), (255, 236, 196), (255, 252, 246), (255, 240, 214)], ground=(246, 208, 176), line=(176, 116, 92), a=(30, 140, 152), b=(248, 78, 52)),
         'night': dict(sky=[(150, 120, 190), (52, 58, 128), (255, 190, 150), (196, 160, 214), (236, 214, 255)], ground=(82, 78, 142), line=(150, 146, 214), a=(90, 220, 232), b=(255, 168, 44)),
         'cream': dict(sky=[(255, 246, 226), (128, 188, 240), (255, 246, 214), (255, 255, 255), (255, 246, 226)], ground=(240, 228, 204), line=(150, 140, 126), a=(58, 96, 224), b=(252, 172, 24)),
         'leaf': dict(sky=[(232, 246, 214), (112, 194, 206), (255, 250, 206), (255, 255, 255), (255, 248, 222)], ground=(178, 214, 146), line=(96, 140, 86), a=(236, 226, 196), b=(236, 58, 82))}
WAY = {'a': 'zzzxyzxyzxyz' + 'xyz', 'b': 'xyz' * 5}; LANE = 5.0; lin = D.lin


def size(side, k):
    """The solid after k steps: blocks across, deep, high."""
    d = [10, 10, 1] if side == 'a' else [1, 1, 1]
    for c in WAY[side][:k]: d['xyz'.index(c)] *= 2 if side == 'a' else 3
    return tuple(d)


def place(side, k):
    """Where the solid stands after k steps: its low corner and its high corner. The lane's edge never moves; the hundred grows back, then front."""
    d = size(side, k)
    if side == 'b': return np.array([LANE, -d[1] / 2, 0]), np.array([LANE + d[0], d[1] / 2, d[2]], float)
    y0, y1, way = -5.0, 5.0, 1
    for c in WAY['a'][:k]:
        if c == 'y':
            if way > 0: y1 += y1 - y0
            else: y0 -= y1 - y0
            way = -way
    return np.array([-LANE - d[0], y0, 0]), np.array([-LANE, y1, d[2]], float)


def turned(lo, hi, ax, sg, th):
    """A copy of the solid lo..hi thrown over its own edge on side sg of axis ax (0 x, 1 y), th of the half turn done: centre and axes."""
    c, h = (lo + hi) / 2, (hi - lo) / 2; edge = c.copy(); edge[ax] += sg * h[ax]; a = math.pi * th; p = c - edge; s, k = math.sin(a), math.cos(a)
    q = p.copy(); q[ax] = p[ax] * k; q[2] = -sg * p[ax] * s; E = np.eye(3); u, w = np.zeros(3), np.zeros(3); u[ax], u[2] = k, -sg * s; w[ax], w[2] = sg * s, k; E[ax], E[2] = u, w; return edge + q, E


class Blocks(D.Dominoes):
    STEPS, AFTER, TAIL_BEATS = 12, 2, 16; LEAD, HALF = .27, .5; JUMP = .45      # the joints between blocks are drawn soft already

    def plan(self, r):
        self.look = L = LOOKS[K.pick('look', sorted(LOOKS), r)]; self.lk = dict(L, dust=mix(L['ground'], (255, 255, 255), .45)); self.turn = K.pick('turn', ['left', 'right'], r); f = self.f = self.step_f; rng = np.random.default_rng(self.seed)
        self.when = {'a': [v - f / 2 if k < self.STEPS else v for k, v in enumerate(self.at)], 'b': list(self.at)}      # the hundred goes first, the one answers; the winning answer is on the bar line. After that, both at once
        self.fly = min(.80 * f / 2, 24.0) if f < 40 else min(.66 * f, 30.0)
        self.SKY = np.array([lin(c) for c in L['sky']]); self.SKY[4] *= 1.1; g = lin(L['ground']); self.G = np.array([g, lin(mix(L['line'], L['ground'], .5))] + [g] * 6); self.city = np.zeros((1, 1)); self.cell = 1.0; self.c0 = (1e6, 1e6); self.rnd = rng.random((4000, 4)); self.beats = f / self.every
        self.pegs = [(side, 2.2 + 2.7 * (j // 2) + rng.uniform(-.5, .5), 2.2 + 2.6 * (j % 2) + rng.uniform(-.5, .5), rng.uniform(.8, 1.25), rng.uniform(0, 1)) for side in 'ab' for j in range(16)]
        self.balloons = [(rng.uniform(-330, 330), rng.uniform(150, 420), rng.uniform(40, 120), rng.uniform(12, 20), rng.uniform(.10, .22), c) for c in ((250, 96, 80), (255, 206, 70), (90, 190, 200), (250, 250, 244), (170, 130, 220))]
        self._keys(); self.facts.update(question='blocks', a=int(np.prod(size('a', self.STEPS))), b=int(np.prod(size('b', self.STEPS))))

    def _keys(self):
        t = lambda k: self.at[k - 1]; b = self.beats; e = self.land; n = self.n; last = self.at[-1]
        key = [(-30, 1.6, 0, 1.5, 16.5, 84, 10), (6, 1.6, 0, 1.5, 17, 86, 10), (t(1), 1.2, 0, 1.8, 22, 104, 15), (t(2), 0, 0, 2.2, 36, 116, 28), (t(3), -2, 0, 3.4, 45, 84, 17), (t(4), -1.5, 0, 3, 54, 62, 26), (t(5), 0, 0, 3, 74, 92, 50), (t(6), -1, 0, 6, 74, 122, 13),
               (t(7), -1, -1, 6, 118, 104, 20), (t(8), 0, 0, 7, 150, 68, 36), (t(9), -4, 0, 13, 150, 58, 10), (t(10), 3, 0, 14, 262, 84, 24), (t(11), 0, 6, 14, 300, 118, 42), (e - 2 * b, 0, 6, 24, 268, 104, 11), (e, 0, 6, 28, 256, 98, 7), (e + 1.6 * b, 0, 4, 27, 300, 80, 14),
               (t(13), 34, 0, 24, 560, 64, 24), (last, 34, 0, 20, 690, 74, 36), (last + 1.0 * b, 14, -40, 16, 470, 87, 24), (n - 2.2 * b, .5, -52, 6, 100, 90, 7), (n - 1.5 * b, 1.0, -5, 2.4, 30, 90, 8), (n - .8 * b, 3.9, 0, 1.0, 11, 50, 9), (n + 30, 4.2, .2, .9, 8.4, 38, 9)]
        q = np.array(key, float); q[3:-4, 4] *= .80; w = 8.0
        if self.turn == 'right': q[1:-4, 5] = 180 - q[1:-4, 5]
        x = np.arange(-40, n + 40, dtype=float); k = np.exp(-.5 * (np.arange(-40, 41) / w) ** 2); k /= k.sum(); self.cam = np.stack([np.convolve(np.interp(x, q[:, 0], np.log(q[:, c]) if c == 4 else q[:, c]), k, 'valid') for c in range(1, 7)], 1); self.cam[:, 3] = np.exp(self.cam[:, 3])

    def eye(self, i):
        x, y, z, dist, az, el = self.cam[i]; look = np.array([x, y, z]); a, e_ = math.radians(az), math.radians(el); e = look + dist * np.array([-math.cos(a) * math.cos(e_), -math.sin(a) * math.cos(e_), math.sin(e_)]); jolt = 0.0
        if i > self.at[-1] and e[1] > -128: e[0] = min(max(e[0], -4.2), 4.2)                  # down the lane, not through a wall
        for s in 'ab':
            for k, v in enumerate(self.when[s]):
                if 0 <= i - v < 16: jolt += (.004 + .006 * (k >= 9) + .012 * (s == 'b' and k >= 11)) * math.exp(-(i - v) / 4.5) * math.sin((i - v) * 2.3 + 1)
        look = look + np.array([0, .3, 1.0]) * jolt * dist * .5; f = look - e; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1.0)); r /= np.linalg.norm(r); u = np.cross(r, f); w = math.radians(2.4 * math.sin(i / 27.0)) * min(1, (self.n - i) / 30, i / 30) + jolt * .5; return e, f, r * math.cos(w) + u * math.sin(w), u * math.cos(w) - r * math.sin(w), dist * .42

    def got(self, side, i): return int(np.searchsorted(self.when[side], i + 1e-6, 'right'))

    def pieces(self, side, i):
        """The solid at frame i: (centre, axes, half sizes, tone) of what stands and of the copies in the air."""
        w = self.when[side]; k = self.got(side, i); out = []; E = np.eye(3); m = 2 if side == 'a' else 3; age = i - w[k - 1] if k else 99
        lo, hi = place(side, k); fresh = max(0.0, 1 - age / (.55 * self.f))
        if k and fresh > 0:                                                       # just landed: the copies are still told apart
            l, h = place(side, k - 1); ax = 'xyz'.index(WAY[side][k - 1]); d = h[ax] - l[ax]
            for j in range(m):
                p, q = lo.copy(), hi.copy(); p[ax] = lo[ax] + j * d; q[ax] = p[ax] + d; old = abs(p[ax] - l[ax]) < 1e-6; out.append(((p + q) / 2, E, (q - p) / 2, 1 + (0 if old else .16 + .55 * math.exp(-age / 3.5)) * fresh))
        else: out.append(((lo + hi) / 2, E, (hi - lo) / 2, 1.0))
        if k < len(w):
            u = 1 - (w[k] - i) / self.fly; ax = 'xyz'.index(WAY[side][k]); h = (hi - lo) / 2; n0, n1 = place(side, k + 1)
            if u > 0:
                if ax == 2:                                                       # let down from above, still turning
                    for j in range(1, m):
                        t = 1.0 if m == 2 else j / 2; v = min(1.0, max(0.0, (u - t + .62) / .62))
                        if v <= 0: continue
                        c = (lo + hi) / 2; c[2] += 2 * h[2] * j + (1.5 * max(h) + 3 * h[2] + 2) * (1 - v) ** 1.5 * (1 if m == 2 else .8); a = .9 * (1 - v) ** 1.4 * (1 if j % 2 else -1); s, q = math.sin(a), math.cos(a); out.append((c, np.array([[q, s, 0], [-s, q, 0], [0, 0, 1.0]]), h, 1.12))
                elif side == 'b' and ax == 1:                                     # one to the back, one to the front
                    for sg in (-1, 1): c, A = turned(lo, hi, 1, sg, u ** 1.7); out.append((c, A, h, 1.12))
                elif side == 'b':                                                 # over, and over again
                    d = np.array([hi[0] - lo[0], 0, 0]); v = min(1.0, 2 * u); c, A = turned(lo, hi, 0, 1, v ** 1.4); out.append((c, A, h, 1.12))
                    if u > .5: c, A = turned(lo + d, hi + d, 0, 1, (2 * u - 1) ** 1.6); out.append((c, A, h, 1.12))
                else: sg = -1 if (n0[ax] < lo[ax] - .5) else 1; c, A = turned(lo, hi, ax, sg, u ** 1.7); out.append((c, A, h, 1.12))
        return out

    def solids(self, i):
        B, Cc, kd, S, Sc, Cn, Ck = [], [], [], [], [], [], []; L = self.look; won = i >= self.land
        for s in 'ab':
            col = lin(L[s])
            for c, A, h, tone in self.pieces(s, i): B.append(np.concatenate([c, *A, h])); Cc.append(np.minimum(col * tone + .03 * (tone - 1), 1.3)); kd.append(T3.CUBES + (s == 'b'))
        B.append(np.concatenate([(LANE + .5, 0, .5), *np.eye(3), (.512, .512, .512) if i <= self.at[-1] else (.58, .58, .58)])); Cc.append(lin((255, 214, 40)) * (1.15 if i <= self.at[-1] else 2.4)); kd.append(0)                       # the first one of all
        def peg(x, y, z, q, c, face): Cn.append((x, y, z, .52 * q, 1.25 * q)); Ck.append(lin(c)); S.append((x, y, z + 1.25 * q, .52 * q)); Sc.append(lin(c)); S.append((x, y, z + 1.95 * q, .60 * q)); Sc.append(lin(face)); return x, y
        b = (i - self.at[0]) / self.beats; dark = {s: mix(L[s], (20, 20, 40), .30) for s in 'ab'}; f = self.f
        def hop(q, big): t = b + .16 * q; t -= math.floor(t); return big * 4 * t * (1 - t)
        for s, dx, dy, q, z in self.pegs:                                         # two crowds in front of the two sides
            w = self.when[s]; k = self.got(s, i); u = 1 - (w[k] - i) / (1.15 * self.fly) if k < len(w) else 0; u = ease(1.6 * u); y0 = place(s, k)[0][1]; y1 = place(s, min(k + 1, len(w)))[0][1]; y = y0 + (y1 - y0) * u - dy; sg = -1 if s == 'a' else 1
            big = (2.4 if s == 'b' else .1) if won else .85; peg(sg * (LANE + dx), y, hop(z, big * q), q, dark[s], (250, 214, 184))
        peg(2.7, 1.7, hop(.1, 1.9 if won else .55), 1.0, dark['b'], (250, 214, 184)); peg(-3.1, 1.2, hop(.6, .1 if won else .7), 1.05, dark['a'], (250, 214, 184))                   # one of each in the lane, from the first frame to the last
        for x, y, z, q, v, c in self.balloons:
            z = z + v * i; S.append((x, y, z, q)); Sc.append(lin(c)); B.append(np.concatenate([(x, y, z - 1.7 * q), *np.eye(3), (.22 * q, .22 * q, .18 * q)])); Cc.append(lin((150, 100, 70))); kd.append(0)
            for g in (-1, 1): Cn.append((x + g * .2 * q, y, z - 1.55 * q, .015 * q, .75 * q)); Ck.append(lin((90, 70, 60)))
        return [np.array(v, float) for v in (B, Cc)] + [np.array(kd, np.int64)] + [np.array(v, float) for v in (S, Sc, Cn, Ck)]

    def dust(self, i, e, f, r, u, foc, cx, cy, h):
        out = []; R = self.rnd; m = 0
        for s in 'ab':
            for k, a in enumerate(self.when[s]):
                life = 14 + .9 * k; t = (i - a) / life; m += 131
                if not 0 <= t < 1: continue
                lo, hi = place(s, k + 1); d = hi - lo; c = (lo + hi) / 2; w0 = min(max(d[0], d[1]), 3 * min(d[0], d[1])); g = 1 - (1 - t) ** 2.4; n = 26 + 3 * k
                for q in range(n):
                    w = R[(m + q) % 4000]; an = 6.2832 * (q + w[0]) / n; c1, s1 = math.cos(an), math.sin(an); rr = .5 / max(abs(c1) / d[0], abs(s1) / d[1]); dd = rr + w0 * (.03 + .42 * g * (.4 + .6 * w[1])); z = w0 * (.04 + .13 * g) * (.6 + .7 * w[3]); out.append((c[0] + dd * c1, c[1] + dd * s1, z * (.5 + .9 * g * w[2]), z, .55 * (1 - t) ** 1.3, 6.28 * w[0]))
        if not out: return np.zeros((0, 7))
        p = np.array(out); d = p[:, :3] - e; z = d @ f; ok = z > .05 * h; d, z, p = d[ok], z[ok], p[ok]; o = np.argsort(-z); P = np.stack([cx + d @ r / z * foc, cy - d @ u / z * foc, z, p[:, 3] / z * foc, p[:, 3], p[:, 4], p[:, 5]], 1)[o]; return P[P[:, 3] < 900]

    def sunlight(self, i):
        """The sun goes round while they grow, and shines straight down the lane at the end."""
        u = ease(i / (self.at[-1] + self.beats)); a = math.radians(152 - 60.5 * u); e = math.radians(33 + 6 * u); return np.array([math.cos(a) * math.cos(e), -math.sin(a) * math.cos(e), math.sin(e)])

    def scene(self, i): self.sun = self.sunlight(i); return super().scene(i)

    def picture(self, i):
        L = self.look; o = self.scene(i); won = i >= self.land; im = Image.fromarray(o); d = ImageDraw.Draw(im); s = self.step(i); dk = mix(L['line'], (0, 0, 0), .66); white = (255, 255, 255)
        for j, q in enumerate('ab'):
            x = (326, 754)[j]; k = self.got(q, i); pop = math.exp(-(i - self.when[q][k - 1]) / 4) if k else 0; c = L[q]; y = -int(9 * pop); lo = mix(c, (0, 0, 0), .38); on = (28, 26, 40) if .3 * c[0] + .59 * c[1] + .11 * c[2] > 140 else white
            d.rounded_rectangle([x - 200, 382, x + 200, 548], 30, fill=lo); d.rounded_rectangle([x - 200, 372 + y, x + 200, 536 + y], 30, fill=c)
            t = commas(int(np.prod(size(q, k)))); d.text((x, 420 + y), ('100 blocks, \u00d72', '1 block, \u00d73')[j], font=font(HEAD, 44), fill=on, anchor='mm'); d.text((x, 488 + y), t, font=fit(t, HEAD, 66, 360), fill=on, anchor='mm')
        t = 'which one is bigger\nafter 12 steps?' if not won else 'the one block wins.\n%s to %s' % (commas(3 ** 12), commas(100 * 2 ** 12)); d.multiline_text((W / 2, 288), t, font=fit(t, HEAD, 52, 900), fill=white, anchor='mm', align='center', spacing=8, stroke_width=5, stroke_fill=dk)
        if not won: d.text((118, 1398), 'step %d of 12' % max(min(s, 12), 1), font=font(HEAD, 34), fill=white, anchor='lm', stroke_width=4, stroke_fill=dk)
        a = ease((i - self.n + 1.6 * self.beats) / 8)
        a0 = 1 - ease((i - self.at[0] + 10) / 8); a = max(a, a0)
        if a > .5:                                                                # its name on the one block, at the start and at the end
            e, f, r, u = self.eye(i)[:4]; p = np.array([LANE + .5, 0, .5]) - e; z = p @ f; x = min(max(W / 2 + p @ r / z * 1500, 200), 880); y = 1010 - p @ u / z * 1500 + 1000 / z + 44; t = 'one block' if a0 > .02 else 'the first block'; fg = font(HEAD, 38); w = fg.getlength(t) / 2; d.rounded_rectangle([x - w - 20, y - 29, x + w + 20, y + 29], 18, fill=(255, 214, 60)); d.text((x, y), t, font=fg, fill=(40, 26, 10), anchor='mm')
        d.text((118, 1444), self.credit, font=fit(self.credit, MONO, 24, 420), fill=white, anchor='lm', stroke_width=3, stroke_fill=dk); return np.asarray(im)
