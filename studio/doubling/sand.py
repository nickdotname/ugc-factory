"""+50,000 every step, or x2 starting at one grain: which pile is bigger after 20 steps? Two pours of real grains.

20 x 50,000 = 1,000,000. 2 ** 20 = 1,048,576. One step before that it was 950,000 against 524,288.
Every grain on the table is there: studio/doubling/grains.py gives each of them its place, and the number over a pile is how many
have landed. The first red grain never gets buried: it is the gold one on the very top.

The world (2026-12-23, Dylan: "a little too still and not enough happening"): both piles stand on one table, 250 grains apart, and the
eye is a real one that flies the whole time (_keys): nose to nose with the first grain, along the foot of the big pile, over the top, low
between them, and at the end up the mountain to that same grain. Every step comes down in its own shade, so it is seen running down
the slope. A grain is half a millimetre (medium sand is 0.25 to 0.5 mm: Wentworth, 1922) and the ants are ants, 4 mm long: they
walk about, and run from the sand."""
import math
import numpy as np, cv2
from PIL import Image, ImageDraw
from race import *
import grains as G
from questions import QUESTIONS

LOOKS = {'paper': dict(table=(240, 226, 200), wall=(250, 214, 178), line=(186, 164, 130), a=(30, 98, 255), a2=(40, 150, 255), b=(255, 62, 30), b2=(255, 132, 40), ant=(60, 26, 16)),
         'slate': dict(table=(54, 66, 82), wall=(96, 122, 150), line=(104, 122, 140), a=(238, 228, 200), a2=(214, 206, 190), b=(255, 92, 26), b2=(255, 164, 44), ant=(176, 70, 26)),
         'mint': dict(table=(176, 222, 200), wall=(214, 244, 226), line=(116, 172, 150), a=(46, 56, 104), a2=(70, 88, 150), b=(255, 50, 100), b2=(255, 120, 96), ant=(70, 26, 24)),
         'dusk': dict(table=(74, 56, 104), wall=(214, 112, 122), line=(124, 104, 160), a=(70, 214, 206), a2=(120, 236, 214), b=(255, 158, 28), b2=(255, 204, 70), ant=(210, 96, 60))}
_Q = QUESTIONS['sand']; A = [_Q['a'](k) for k in range(24)]; B = [_Q['b'](k) for k in range(24)]
X = (-125.0, 125.0); SS = 2; FOC, CY = 1500.0, 1010.0
DITHER = np.random.default_rng(1).uniform(-.9, 1.4, (H, W, 1)).astype(np.float32)
def lin(c): return ((np.asarray(c, np.float32) / 255) ** 2.2).astype(np.float32)


def ant(go, wave):
    """An ant at the origin, looking along x: balls (x, y, z, radius). go: how far it has walked; wave: its feelers' clock."""
    b = [(-4.6, 0, 2.2, .8), (-3.9, 0, 2.35, 1.25), (-3.1, 0, 2.35, 1.35), (-2.3, 0, 2.1, .95), (-1.5, 0, 1.75, .42), (-1.0, 0, 1.75, .5), (-.4, 0, 1.95, .8), (.4, 0, 2.05, .88), (1.1, 0, 2.05, .62), (2.1, 0, 2.25, 1.1), (2.75, 0, 2.15, .92), (3.45, .28, 1.8, .34), (3.45, -.28, 1.8, .34)]
    def rod(p, q, r, m): b.extend((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, p[2] + (q[2] - p[2]) * t, r) for t in np.linspace(0, 1, m))
    for s in (-1, 1):
        w = .5 * math.sin(wave + s * .9); e = (4.4, s * (1.5 + .3 * w), 3.7 + .3 * w); rod((3.0, s * .5, 2.8), e, .15, 8); rod(e, (6.0, s * (1.1 + .5 * w), 2.7 + 1.0 * w), .16, 9)
        for j in range(3):
            t = (go / 5.0 + .5 * ((j + (s > 0)) % 2)) % 1.0; x0 = .7 - .7 * j; f = x0 + (1.7, 0, -1.9)[j]; f, z = (f + 1.25 - 2.5 * t / .6, .12) if t < .6 else (f - 1.25 + 2.5 * (t - .6) / .4, .12 + 1.0 * math.sin(math.pi * (t - .6) / .4)); k = ((x0 + f) / 2, s * 2.3, 3.3 + .2 * z); rod((x0, s * .55, 1.7), k, .24, 8); rod(k, (f, s * 4.1, z), .17, 12)
    return np.array(b, np.float32)


class Sand(Race):
    STEPS, AFTER = 20, 3

    def plan(self, r):
        self.look = L = LOOKS[K.pick('look', sorted(LOOKS), r)]; n = self.STEPS + self.AFTER; f = self.step_f; at = self.at_i = [int(round(v)) for v in self.at]; self.beats = f / self.every
        self.R = [G.radius(np.array(v[:n + 1])) * 1.05 for v in (A, B)]; rng = np.random.default_rng(self.seed); self.heap = [G.Heap(A[n], self.seed + 1), G.Heap(B[n], self.seed + 2)]; self._keys()
        far = [[np.linalg.norm(self._pose(a)[0] - (x, 0, 0)) for a in at] for x in X]                      # about 48 px a frame on the screen, however far the eye is
        v = [[max(1.4, 48 * d / FOC) for d in q] for q in far]
        self.pour = [G.Pour(self.heap[0], A[:n + 1], at, [f * .9] * n, v[0], .5), G.Pour(self.heap[1], B[:n + 1], at, [max(1.0, min(f * .62, .8 * k)) for k in range(1, n + 1)], v[1], .5)]
        self.tone = [(.74 + .46 * rng.random((h.n, 1), dtype=np.float32)) for h in self.heap]; self.band = [np.zeros(h.n, np.uint8) for h in self.heap]
        for j, c in enumerate((A, B)):
            for k in range(n): self.band[j][c[k]:c[k + 1]] = k % 2
        self.shade = [np.stack([lin(L[s]), lin(L[s + '2'])]) for s in 'ab']
        self.walk = [(rng.uniform(-250, 260), rng.uniform(-190, 90), rng.uniform(22, 80), rng.uniform(1.0, 2.0) * rng.choice([-1, 1]), rng.uniform(0, 6.28), rng.uniform(.85, 1.15)) for _ in range(26)]
        self.walk += [(X[1] + 4, -8, 34, 1.1, 2.6 + .42 * q, .95) for q in range(5)]                       # a file of them round the first grain
        self.facts.update(question='sand', a=A[self.STEPS], b=B[self.STEPS])

    def _keys(self):
        t = lambda k: self.at[k - 1]; b = self.beats; e = self.land; n = self.n; top = self.heap[1].top(B[23]); self.peak = top; x = X[1]
        key = [(-30, x, 0, 1.6, 33, 169, 11), (t(1), x, 0, 1.6, 30, 165, 12), (t(2), x - 1, 0, 2, 38, 160, 15), (t(3), x - 14, 0, 5, 76, 164, 11), (t(4), -10, 0, 16, 170, 146, 9), (t(5), X[0] + 14, 0, 24, 180, 98, 8), (t(6), -80, 0, 22, 330, 84, 36), ((t(6) + t(7)) / 2, -16, 0, 18, 370, 116, 32), (t(7), 84, 0, 8, 130, 150, 24), (t(8), x - 2, 0, 4, 50, 166, 13), (t(9), x - 2, 0, 5, 56, 171, 9),
               (t(10), 70, 0, 14, 210, 140, 30), (t(11), -10, 0, 16, 620, 100, 50), (t(12), 72, 0, 16, 300, 80, 22), (t(13), x - 4, 0, 11, 115, 140, 11), (t(14), x - 8, 0, 16, 140, 166, 18), (t(15), 96, 0, 20, 225, 124, 40), (t(16), 60, 0, 26, 300, 76, 14), (t(17), 84, 0, 30, 290, 136, 9), (t(18), 24, 0, 32, 420, 108, 30),
               (e - 1.5 * b, 0, 0, 38, 590, 92, 9), (e + .8 * b, 6, 0, 42, 570, 86, 8), (t(21), 40, 0, 48, 640, 112, 20), (t(22), 60, 0, 60, 740, 76, 28), (t(23), 66, 0, 70, 760, 68, 14), (t(23) + 1.6 * b, x, 0, top * .75, 460, 108, 20), (n - 2.2 * b, x, 0, top, 110, 158, 17), (n - 1.0 * b, x, 0, top + 1.1, 36, 168, 12), (n + 30, x, 0, top + 1.1, 33, 169, 11)]
        q = np.array(key, float); g = np.arange(-40, n + 40, dtype=float); k = np.exp(-.5 * (np.arange(-40, 41) / 6.5) ** 2); k /= k.sum()
        self.cam = np.stack([np.convolve(np.interp(g, q[:, 0], np.log(q[:, c]) if c == 4 else q[:, c]), k, 'valid') for c in range(1, 7)], 1); self.cam[:, 3] = np.exp(self.cam[:, 3])

    def _pose(self, i):
        x, y, z, dist, az, el = self.cam[min(i, self.n - 1)]; look = np.array([x, y, z]); a, e_ = math.radians(az), math.radians(el); return look + dist * np.array([-math.cos(a) * math.cos(e_), -math.sin(a) * math.cos(e_), math.sin(e_)]), look, dist

    def eye(self, i):
        e, look, dist = self._pose(i); jolt = sum((.002 + .016 * (k / 22) ** 2) * math.exp(-(i - v) / 4.5) * math.sin((i - v) * 2.3 + 1) for k, v in enumerate(self.at_i) if 0 <= i - v < 16)
        look = look + np.array([0, .3, 1.0]) * jolt * dist * .5; f = look - e; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1.0)); r /= np.linalg.norm(r); u = np.cross(r, f); w = math.radians(2.6 * math.sin(i / 27.0)) * min(1, (self.n - i) / 30, i / 30) + jolt * .5; return e, f, r * math.cos(w) + u * math.sin(w), u * math.cos(w) - r * math.sin(w), dist, look

    def foot(self, j, i): return float(np.interp(i, [0] + [v + (6 if j else 9) for v in self.at_i], self.R[j]))      # how far out pile j reaches at frame i

    def ants(self, i):
        out = []
        for x, y, q, v, a, z in self.walk:                                        # they go round in circles, and never where the sand is
            p = []
            for d in (-2, 2):
                t = a + (i + d) * v / q; c = np.array([x + q * math.cos(t), y + q * math.sin(t) * .8])
                for j in (0, 1): w = c - (X[j], 0); l = math.hypot(*w) + 1e-6; m = self.foot(j, i + d) + 9; c = np.array([X[j], 0]) + w / l * (l ** 6 + m ** 6) ** (1 / 6)
                p.append(c)
            g = p[1] - p[0]; l = math.hypot(*g) + 1e-6; g = g / l; b = ant(abs(v) * i * 1.2 + a * 9, i * .5 + a) * z; c = (p[0] + p[1]) / 2; out.append(np.stack([c[0] + b[:, 0] * g[0] - b[:, 1] * g[1], c[1] + b[:, 0] * g[1] + b[:, 1] * g[0], b[:, 2], b[:, 3]], 1))
        th = math.radians(143); d = np.array([math.cos(th), math.sin(th)]); climb = ease((i - self.at[21]) / (self.n - .9 * self.beats - self.at[21])); R = self.foot(1, i); rr = (max(6.6, R + 7) if i > self.at_i[0] - 4 else 6.6) * (1 - climb) + 6.6 * climb      # the one that found the first grain, and goes up after it
        top = self.heap[1].top(max(1, self.pour[1].still(i, .30 * FPS))); z = max(0.0, top - G.SLOPE * rr) if climb > 0 else 0.0; sl = math.atan(G.SLOPE) * min(1, z / 4); fw = np.array([-d[0] * math.cos(sl), -d[1] * math.cos(sl), math.sin(sl)]); lf = np.array([d[1], -d[0], 0.0]); up = np.cross(fw, lf); b = ant(rr * 1.3, i * .42); out.append(np.concatenate([np.array([X[1] + d[0] * rr, d[1] * rr, z + .2 * (z > 0)]) + b[:, :1] * fw + b[:, 1:2] * lf + b[:, 2:3] * up, b[:, 3:]], 1))
        return np.concatenate(out).astype(np.float32)

    def gold(self, i): return np.array([X[1], 0, max(.5, self.heap[1].top(self.pour[1].still(i, .30 * FPS)) + .6 if self.pour[1].landed(i) > 3 else .5)])

    def scene(self, i, q_=1):
        L = self.look; e, f, r, u, dist, look = self.eye(i); foc, cx, cy = FOC / q_, W / 2 / q_, CY / q_; h, w = H // q_, W // q_; P, C, S = [], [], []; el = math.asin(-f[2]); self.pin = (e, f, r, u)
        for j in (0, 1):
            d = math.hypot(e[0] - X[j], e[1]); sky = max(60.0, e[2] + d * math.tan(max(0.0, .62 - el)) - (self.peak if j and i > self.at_i[21] else 0) * .4); p, g = self.pour[j].grains(i, min(sky, 1200.0), .30 * FPS, 4.5 if dist > 160 else 9.0); p = p.copy(); c = self.shade[j][self.band[j][g]] * self.tone[j][g]; s = np.ones(len(p), np.float32)
            if j == 1: k = g != 0; p = np.concatenate([p[k], (self.gold(i) - (X[1], 0, 0))[None]]); c = np.concatenate([c[k], lin((255, 206, 40))[None] * 1.35]); s = np.ones(len(p), np.float32); s[-1] = 1.5 if i > self.land else 1.1      # the first grain rides on top of all the others
            p[:, 0] += X[j]; P.append(p.astype(np.float32)); C.append(c.astype(np.float32)); S.append(s)
        a = self.ants(i); P.append(a[:, :3]); S.append(a[:, 3] / .58); C.append(np.repeat(lin(L['ant'])[None], len(a), 0)); P = np.concatenate(P); C = np.concatenate(C); S = np.concatenate(S)
        n = 1800; half = np.array([min(430.0, 14 + dist * .62), 430.0]); k = n / (2 * half); o = np.array([[look[0], look[1]], [20.0, 0.0]]); M = np.empty((2, n, n), np.float32)
        if look[2] > 60: o[0] = look[:2] - np.array([G.SX, G.SY]) / math.hypot(G.SX, G.SY) * look[2] * G.SZ / math.hypot(G.SX, G.SY)          # high up, the near view looks at the mountain top
        G.shade_map(P, S, M, k, half, o); g = [float(G.radius(p.still(i, .30 * FPS))) for p in self.pour]; feet = np.array([(X[j], 0, g[j] * .90) for j in (0, 1) if g[j] > 8] or [(0, 0, -99)], float); wall = lin(L['wall'])
        img = np.empty((h, w, 3), np.float32); Z = np.empty((h, w), np.float32); G.floor_(img, Z, lin(L['table']), lin(L['line']), wall, e, f, r, u, foc, cx, cy, M, k, half, o, 700 + 2.4 * dist, feet)
        if q_ == 1: img = cv2.resize(img, (w * SS, h * SS), interpolation=cv2.INTER_LINEAR); Z = cv2.resize(Z, (w * SS, h * SS), interpolation=cv2.INTER_NEAREST)
        m = SS if q_ == 1 else 1; G.splat(img, Z, P, C, S, e, f, r, u, foc * m, cx * m, cy * m, M, k, half, o, 1.05)
        if m > 1: img = cv2.resize(np.minimum(img, 1.3), (w, h), interpolation=cv2.INTER_AREA)
        img = img * 1.3; img = img * (1 + img / 6) / (1 + img * .42); return np.clip(np.clip(img, 0, 1) ** (1 / 2.2) * 255 + DITHER[:h, :w], 0, 255).astype(np.uint8)

    def seen(self, p):
        """Where a point of the table is on the screen, and how many px a grain is there."""
        e, f, r, u = self.pin; d = np.asarray(p) - e; z = d @ f; return W / 2 + d @ r / z * FOC, CY - d @ u / z * FOC, FOC / z

    def picture(self, i):
        L = self.look; o = self.scene(i); s = self.step(i); got = [p.landed(i) for p in self.pour]; won = i >= self.land and got[1] > got[0]
        kick = max([0.0] + [math.exp(-(i - a) / 5.0) for a in self.at_i if i >= a]); im = Image.fromarray(o); d = ImageDraw.Draw(im); white = (255, 255, 255); dk = mix(L['line'], (0, 0, 0), .72)
        for j in (0, 1):
            x = (326, 754)[j]; force = min(1.0, math.log2(1 + (A[1] if j == 0 else B[min(s, 23)])) / 20) * kick; x += int(round(5 * force * math.sin(i * 2.4))); y = int(6 * force); c = L['ab'[j]]; on = white if .3 * c[0] + .59 * c[1] + .11 * c[2] < 140 else (28, 26, 40)
            d.rounded_rectangle([x - 200, 382, x + 200, 548], 30, fill=mix(c, (0, 0, 0), .38)); d.rounded_rectangle([x - 200, 372 + y, x + 200, 536 + y], 30, fill=c); d.text((x, 420 + y), '+50,000' if j == 0 else '1 grain, \u00d72', font=font(HEAD, 46), fill=on, anchor='mm'); t = commas(got[j]); d.text((x, 488 + y), t, font=fit(t, HEAD, 66, 360), fill=on, anchor='mm')
        t = 'which pile is bigger\nafter 20 steps?' if not won else 'doubling wins.\n%s to %s' % (commas(B[20]), commas(A[20])); d.multiline_text((W / 2, 288), t, font=fit(t, HEAD, 52, 900), fill=white, anchor='mm', align='center', spacing=8, stroke_width=5, stroke_fill=dk)
        if not won: d.text((118, 1398), 'step %d of 20' % max(min(s, 20), 1), font=font(HEAD, 34), fill=white, anchor='lm', stroke_width=4, stroke_fill=dk)
        a = 1 - ease((i - self.at[1]) / 8); z = ease((i - self.n + 1.7 * self.beats) / 8)
        if max(a, z) > .02:                                                       # a ring round the one grain, so it is found; and again at the end
            x, y, q = self.seen(self.gold(i)); q = q * .95 + 12 + 3 * math.sin(i / 5) + 60 * (1 - max(a, z)); c = (255, 214, 60); d.ellipse([x - q, y - q, x + q, y + q], outline=c, width=6); t = 'one grain' if z < .5 else 'the first grain'; fg = font(HEAD, 38); w = fg.getlength(t) / 2
            if max(a, z) > .5: d.rounded_rectangle([x - w - 18, y + q + 16, x + w + 18, y + q + 72], 18, fill=c); d.text((x, y + q + 44), t, font=fg, fill=(40, 26, 10), anchor='mm')
        d.text((118, 1444), self.credit, font=fit(self.credit, MONO, 24, 420), fill=white, anchor='lm', stroke_width=3, stroke_fill=dk); return np.asarray(im)
