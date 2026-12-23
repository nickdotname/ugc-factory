"""Two ponds, each with room for exactly 65,536 lily pads. One gets 4,096 more on every step; in the other a single pad doubles. Which is full
first? Neither: 16 x 4,096 = 2 ** 16, both close on the same step. One step before it the first is 15/16 covered and the second half
empty; at step 10 it is 1/64.

The two sides are the same water, the mirror image of each other, so they can be told apart only by what grows. Every pad is there, and the
number is how many have opened. The eye starts at the first pad, climbs with the count, and when both close it drops back
between them while the lilies open and the sun comes up. Drawn by water.c."""
import math
import numpy as np, cv2
from PIL import Image, ImageDraw
from race import *
from questions import QUESTIONS
import water as WT

Q_ = QUESTIONS['pond']; FULL = Q_['a'](16); ROW = WT.ROW; FIRST = (8.2, 70.0)
def lin(c): return ((np.asarray(c, np.float32) / 255) ** 2.2).astype(np.float32)
# horizon, overhead, glow, clouds, hills, grass, grass, stone, light on things, shallow water, deep water, koi, koi, three wild flowers, pad, pad, pad's light edge
SKIES = {'rose': ([(255, 190, 176), (112, 128, 206), (255, 150, 96), (255, 214, 214), (86, 98, 150), (74, 128, 74), (116, 158, 78), (190, 170, 176), (244, 226, 226), (58, 128, 142), (18, 58, 96), (255, 96, 40), (255, 246, 236), (255, 120, 150), (255, 226, 110), (240, 240, 255), (30, 118, 70), (92, 164, 66), (196, 222, 120)],
                  [(255, 222, 160), (86, 164, 230), (255, 196, 110), (255, 246, 232), (110, 140, 150), (92, 158, 66), (156, 190, 78), (222, 206, 186), (255, 250, 236), (70, 160, 160), (18, 84, 116), (255, 96, 40), (255, 246, 236), (255, 120, 150), (255, 226, 110), (255, 255, 255), (34, 136, 66), (120, 188, 62), (226, 240, 130)]),
         'jade': ([(176, 226, 214), (36, 104, 142), (190, 255, 220), (214, 246, 240), (40, 100, 110), (42, 112, 82), (88, 146, 84), (160, 176, 176), (220, 238, 236), (36, 124, 122), (8, 50, 74), (255, 118, 30), (255, 250, 240), (255, 180, 90), (255, 240, 150), (220, 240, 255), (18, 104, 74), (72, 156, 80), (176, 226, 140)],
                  [(255, 240, 200), (62, 170, 206), (255, 232, 150), (255, 255, 250), (90, 150, 140), (70, 156, 78), (140, 192, 84), (216, 214, 196), (255, 254, 240), (44, 160, 150), (10, 78, 100), (255, 118, 30), (255, 250, 240), (255, 160, 90), (255, 240, 150), (255, 255, 255), (22, 130, 74), (104, 186, 72), (214, 242, 146)])}
LILY = {'pink': [(1.0, .26, .46), (1.0, .64, .76)], 'white': [(1.0, .96, .92), (1.0, .88, .62)], 'violet': [(.52, .30, 1.0), (.94, .84, 1.0)]}


def inside(x, y):
    """How far inside a pond (0 on its rim): a long rounded shape, the same on both sides of the path."""
    u = np.abs(x) - 90.0; w = (y - 178.0) / 2.08; a = np.arctan2(w, u); r = np.hypot(u, w) * (1 + .03 * np.sin(3 * a + 1.1) + .018 * np.sin(5 * a)); q = (np.abs(u) ** 4.2 + np.abs(w) ** 4.2) ** (1 / 4.2); return 86 - (.80 * q + .20 * r)


class Pond(Race):
    STEPS, AFTER, TAIL_BEATS = 16, 0, 18; LEAD, HALF = .30, 0

    def plan(self, r):
        self.sky = SKIES[K.pick('sky', sorted(SKIES), r)]; self.petal = K.pick('lily', sorted(LILY), r); rng = np.random.default_rng(self.seed); f = self.step_f; n = self.n
        R, C = 460, 382; self.x0, self.y0 = -191.0, -20.0; j, i = np.mgrid[0:R, 0:C]; X = self.x0 + i + .5 * (j & 1); Y = self.y0 + j * ROW; E = inside(X, Y); E = np.where(np.abs(X) < 4.6, -99, E); self.born = np.full((R, C), 1e9, np.float32); self.facts.update(question='pond', a=FULL, b=2 ** 16); self.order = {}
        for s in (-1, 1):                                                                        # the 65,536 places nearest the middle of each side are the pond
            k = np.flatnonzero((np.sign(X) == s).ravel()); k = k[np.argsort(-E.ravel()[k], kind='stable')[:FULL]]; assert len(k) == FULL; x, y = X.ravel()[k], Y.ravel()[k]
            if s < 0: o = np.argsort(np.abs(y - FIRST[1] + 2.2 * np.sin(x * .21) + 1.6 * np.sin(x * .07 + 1)) + rng.uniform(-2.2, 2.2, FULL)); cnt = [Q_['a'](q) for q in range(17)]
            else: o = np.argsort(np.hypot(x - FIRST[0], (y - FIRST[1])) * (1 + .07 * np.sin(3 * np.arctan2(y - FIRST[1], x - FIRST[0]) + .6) + .05 * np.sin(7 * np.arctan2(y - FIRST[1], x - FIRST[0]))) + rng.uniform(0, 1.0, FULL) * np.minimum(6, .12 * np.hypot(x - FIRST[0], y - FIRST[1]))); cnt = [Q_['b'](q) for q in range(17)]
            k = k[o]; b = np.empty(FULL, np.float32); b[:cnt[0]] = -99
            for q in range(16): m = cnt[q + 1] - cnt[q]; b[cnt[q]:cnt[q + 1]] = self.at[q] + (.62 if s < 0 else .5) * f * ((np.arange(m) + .5) / m) ** .8
            self.born.ravel()[k] = b; self.order[s] = (np.sort(b), X.ravel()[k], Y.ravel()[k])
        self.limit = {s: float(np.sort(E.ravel()[np.isfinite(self.born).ravel() & (np.sign(X) == s).ravel() & (self.born < 1e8).ravel()])[0]) for s in (-1, 1)}
        y, x = np.mgrid[0:404, 0:384].astype(np.float32); self.edge = (inside(x + self.x0, y + self.y0) - min(self.limit.values()) + .55).astype(np.float32); self.edge = np.where(np.abs(x + self.x0) < 4.0, np.minimum(self.edge, np.abs(x + self.x0) - 4.05), self.edge).astype(np.float32)
        self.tex = WT.props(LILY[self.petal]); w = rng.random((26, 6)); self.koi = w
        far = 140; self.trees = []
        for q in range(120): s = -1 if q % 2 else 1; self.trees.append((s * rng.uniform(188, 340), rng.uniform(-60, 420), rng.uniform(26, 52), 18, rng.uniform(.75, 1.1), q % 3 == 0))
        for q in range(46): self.trees.append((rng.uniform(-250, 250), rng.uniform(376, 480), rng.uniform(28, 58), 18, rng.uniform(.75, 1.1), q % 2 == 0))
        for q in range(150):                                                                     # reeds, on the outer banks and along the path in clumps
            y = rng.uniform(-10, 366); s = -1 if rng.random() < .5 else 1; x = 3.2 + rng.uniform(-.2, .5) if q % 3 else 177 + rng.uniform(0, 5); self.trees.append((s * x, y if q % 3 else rng.uniform(0, 360), rng.uniform(2.6, 4.6), 17, rng.uniform(.8, 1.1), q % 2 == 0))
        self.lily = []                                                                            # the lilies: a pad in thirty has one; they open from the front and the path outward
        for s in (-1, 1):
            _, x, y = self.order[s]; k = rng.choice(FULL, 2100, replace=False)
            for q in k: self.lily.append((x[q], y[q], self.land + (3 + 5.0 * rng.random() + .16 * abs(x[q]) + .13 * y[q]) * f / self.every / 13.6, rng.uniform(1.5, 2.6), rng.random() < .5))
        self.lily.append((FIRST[0], FIRST[1], self.land, 2.6, False)); self.lily = np.array(self.lily, np.float64)
        b = f / self.every; key = [(-20, 2.6, 50, 13, 3.4, 68.5), (self.at[1], 1.4, 45, 17.5, 2.6, 69.5), (self.at[3], -5, 30, 30, 1, 71), (self.at[6], 13, 12, 50, 3, 84), (self.at[8], -24, -8, 88, 0, 108), (self.at[10], 36, -30, 140, 2, 130), (self.at[12], -34, -50, 225, 0, 158), (self.at[14], 12, -46, 345, 0, 188), (self.land + 1.6 * b, 0, 2, 480, 0, 196),
               (self.land + 4.2 * b, 4, 0, 130, 2, 116), (self.land + 6 * b, 9, 40, 11, 9, 88), (self.land + 10 * b, 22, 104, 6.0, 13, 165), (n + 5, 7, 236, 8.0, 4, 330)]
        t = np.arange(-40, n + 40, dtype=float); k = np.exp(-.5 * (np.arange(-40, 41) / 9.0) ** 2); k /= k.sum(); q = np.array(key); v = [np.interp(t, q[:, 0], np.log(q[:, c]) if c == 3 else q[:, c]) for c in range(1, 6)]; self.cam = np.stack([np.convolve(a, k, 'valid') for a in v], 1); self.cam[:, 2] = np.exp(self.cam[:, 2])

    def eye(self, i):
        x, y, z, lx, ly = self.cam[i]; e = np.array([x, y, z]); look = np.array([lx, ly, 0]); f = look - e; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1.0)); r /= np.linalg.norm(r); u = np.cross(r, f); a = math.radians(3.0 * math.sin(i / 37.0) + 9 * math.sin(math.pi * np.clip((i - self.at[8]) / (self.land - self.at[8]), 0, 1)) * math.sin(i / 44.0)); return e, f, r * math.cos(a) + u * math.sin(a), u * math.cos(a) - r * math.sin(a)

    def scene(self, i):
        t = i / FPS; f = self.step_f; e, w, r, u = self.eye(i); foc = 1500.0; cx, cy = W / 2, 1010.0; g = ease((i - self.at[11]) / (self.land + .5 * f - self.at[11])); P = np.stack([lin(a) * (1 - g) + lin(b) * g for a, b in zip(*self.sky)]); P[8] *= 1.25; up = -.05 + .20 * ease((i - self.at[12]) / (self.land + 2 * f - self.at[12])); sun = np.array([-.13, 1, up + .02]); sun /= np.linalg.norm(sun)
        fish = []
        for k, q in enumerate(self.koi):                                                          # koi: slow rounds near the front, one under the first pad
            s = 1 if k % 2 == 0 else -1; a = t * (.34 + .25 * q[0]) * (1 if q[1] > .5 else -1) + 6.28 * q[2]; X, Y = (11 + 4 * q[3], 68 + 6 * q[4]) if k < 6 else (16 + 24 * q[3], 20 + 200 * q[4]); rr = 4.2 + 5 * q[5]; d = 1 if q[1] > .5 else -1; x, y = X + rr * math.cos(a) * .8, Y + rr * math.sin(a) * 1.3; h = math.atan2(1.3 * math.cos(a) * d, -.8 * math.sin(a) * d)
            fish.append((s * max(7.0, x), max(9.5, y), h if s > 0 else math.pi - h, 3.0 + 1.8 * q[0], -t * 9 + 6 * q[2], k * 1.0))
        rings = [(FIRST[0], FIRST[1], (i - a) / FPS, .9) for a in self.at[:9] if 0 <= i - a < 54]; S = []; frogs = self.frogs(i, rings); el = lambda z, dist: math.degrees(math.atan2(max(z, .1), dist))
        def put(x, y, z, size, tex, a, flip, li, foot=1.0):
            d = np.stack([x - e[0], y - e[1], z - e[2]], -1); D = d @ w; ok = D > 1.2; D = np.where(ok, D, 1); X = cx + d @ r / D * foc; Y = cy - d @ u / D * foc; s = size * foc / D; m = ok & (X > -s) & (X < W + s) & (Y > -s) & (Y < H + s) & (s < 1500) & (s > .8) & (a > .01); S.append(np.stack([X, Y + s * (1 - foot), D, s, tex, a, flip, li], -1)[m])
        T = np.array(self.trees, float); put(T[:, 0], T[:, 1], np.zeros(len(T)), T[:, 2], T[:, 3], np.ones(len(T)), T[:, 5], T[:, 4] * (.62 + .30 * g))
        L = self.lily; o = np.clip((i - L[:, 2]) / 15.0, 0, 1); m = o > 0
        if m.any(): L, o = L[m], o[m]; d = np.degrees(np.arctan2(e[2], np.hypot(L[:, 0] - e[0], L[:, 1] - e[1]))); k = np.abs(np.array(WT.ELEV)[None] - d[:, None]).argmin(1) * 3 + (o > .35).astype(int) + (o > .72); grow = 1 - np.exp(-4.5 * o) * np.cos(5 * o); put(L[:, 0], L[:, 1], np.zeros(len(L)), L[:, 3] * grow, k.astype(float), np.ones(len(L)), L[:, 4], np.full(len(L), 1.25), .90)
        for x, y, z, leap, fl in frogs: put(np.array([x]), np.array([y]), np.array([z]), np.array([1.9]), np.array([15.0 + leap]), np.ones(1), np.array([fl]), np.array([.75 + .15 * g]), .97)
        for a, x0, y0, z0, vx, vy, m in ((self.at[8], -150, 40, 62, 74, 34, 9), (self.at[13] - 10, 210, 60, 210, -92, 40, 11), (self.land + 5 * f / self.every, -46, 130, 20, 16, 34, 7)):          # herons, three times across
            ag = (i - a) / FPS
            if not -.2 < ag < 4.5: continue
            k = np.arange(m); wg = (k + 1) // 2 * np.where(k % 2, 1, -1); h = math.hypot(vx, vy); sc = 1.0 + z0 / 60; X = x0 + vx * ag - vx / h * abs(wg) * 5 * sc - vy / h * wg * 4 * sc; Y = y0 + vy * ag - vy / h * abs(wg) * 5 * sc + vx / h * wg * 4 * sc; q = np.array([19, 20, 21, 20])[((i / 3.2 + k * .8).astype(int)) % 4]; put(X, Y, z0 + 1.2 * np.sin(i / 9 + k), np.full(m, 5.5 * sc), q.astype(float), np.ones(m), np.full(m, float(vx < 0)), np.full(m, .95), .5)
        img = np.empty((H, W, 3), np.float32); Z = np.empty((H, W), np.float32); WT.look(img, Z, e, w, r, u, foc, cx, cy, self.born, i + .5, self.x0, self.y0, self.edge, P, sun, np.array(fish), np.array(rings or [(0, 0, 9, 0)]), t)
        S = np.concatenate(S); S = S[np.argsort(-S[:, 2])]; WT.stand(img, Z, S.astype(np.float64), self.tex, P[0].astype(np.float64), P[8].astype(np.float64))
        o = img * 1.18; o = o * (1 + o / 5) / (1 + o * .55); q = cv2.resize(np.maximum(o - .66, 0), (W // 4, H // 4), interpolation=cv2.INTER_AREA); o = o + .6 * cv2.resize(cv2.GaussianBlur(q, (0, 0), 16), (W, H)); return np.clip(np.clip(o, 0, 1) ** (1 / 2.2) * 255 + DITHER, 0, 255).astype(np.uint8)

    def frogs(self, i, rings):
        """Two frogs, a leap a step, on the beat: one along the front, one ahead of the eye when it comes back down."""
        out = []; f = self.step_f; T = [self.at[0] - f] + list(self.at) + [self.at[-1] + f * q for q in range(1, 12)]
        def path(spots, off):
            k = max(0, int(np.searchsorted(T, i - off, 'right')) - 1); a = T[k] + off; u = np.clip((i - a) / (.55 * f), 0, 1); p, q = spots[k % len(spots)], spots[(k + 1) % len(spots)]
            x, y = p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u; out.append((x, y, 3.0 * 4 * u * (1 - u) * .8, 1.0 if 0 < u < 1 else 0.0, 1.0 if q[0] < p[0] else 0.0)); hit = a + .55 * f
            if 0 <= i - hit < 50 and abs(q[0]) > 5: rings.append((q[0], q[1], (i - hit) / FPS, .8))
        path([(-7.6, 64.5), (-10.4, 66.0), (-8.0, 69.5), (-11.6, 72.0), (-8.2, 74.5), (-11.0, 69.0)], 0); path([(12 + 7 * (q % 2) + 3 * (q % 3), 76 + 9.5 * ((q - 2) % 16)) for q in range(16)], .5 * f); return out

    def picture(self, i):
        o = self.scene(i); s = self.step(i); got = [int(np.searchsorted(self.order[q][0], i + .5, 'right')) for q in (-1, 1)]; self.got = got; won = got[0] == got[1] == FULL; im = Image.fromarray(o); d = ImageDraw.Draw(im); pop = math.exp(-(i - self.at[s - 1]) / 4) if s else 0; ink = (22, 54, 52); cols = ((250, 246, 230), (255, 214, 120))
        for j, (rule, g) in enumerate((('+4,096 pads', got[0]), ('1 pad, \u00d72', got[1]))):
            x = (326, 754)[j]; up = int(7 * pop); c = cols[j]; d.rounded_rectangle([x - 200, 372, x + 200, 578], 34, fill=mix(c, (60, 60, 40), .45)); d.rounded_rectangle([x - 200, 362 - up, x + 200, 566 - up], 34, fill=c); d.text((x, 404 - up), rule, font=font(HEAD, 42), fill=ink, anchor='mm'); t = commas(g); d.text((x, 470 - up), t, font=fit(t, HEAD, 66, 360), fill=ink, anchor='mm')
            p = g / FULL; d.rounded_rectangle([x - 168, 518 - up, x + 168, 546 - up], 14, fill=mix(c, ink, .20)); w = 336 * p
            if w >= 3: d.rounded_rectangle([x - 168, 518 - up, x - 168 + max(w, 6), 546 - up], min(14, w / 2), fill=(38, 140, 84))
        t = 'which pond is full first?' if not won else 'neither. same step.' if i < self.land + 5 * self.step_f / self.every else 'half full is\none step from full.'
        d.multiline_text((W / 2, 286), t, font=fit(t, HEAD, 58, 900), fill=(255, 255, 255), anchor='mm', align='center', spacing=8, stroke_width=5, stroke_fill=(24, 48, 60)); k = min(s, 16); gone = ease((i - self.land - 6) / 8); st = dict(stroke_width=4, stroke_fill=(24, 48, 60))
        if s < 3:                                                                                # a ring round the one pad, so it is found
            e, w, r, u = self.eye(i); v = np.array([FIRST[0], FIRST[1], 0]) - e; D = v @ w; x, y = W / 2 + v @ r / D * 1500, 1010 - v @ u / D * 1500; a = 1 - ease((i - self.at[1]) / 14); q = 1500 / D * (.85 + .06 * math.sin(i / 4)); c = (255, 226, 130)
            if a > .3: d.ellipse([x - q, y - q * .62, x + q, y + q * .62], outline=c, width=5); d.text((x, y - q * .62 - 34), 'one pad' if s == 0 else commas(got[1]) + ' pads', font=font(HEAD, 38), fill=c, anchor='mm', stroke_width=4, stroke_fill=(24, 48, 60))
        if gone < 1: d.text((118, 1398), 'step %d of 16' % max(1, k), font=font(HEAD, 34), fill=(255, 255, 255), anchor='lm', **st)
        d.text((118, 1444), self.credit, font=fit(self.credit, MONO, 24, 420), fill=(255, 255, 255), anchor='lm', stroke_width=3, stroke_fill=(24, 48, 60)); return np.asarray(im)


DITHER = np.random.default_rng(1).uniform(-.9, 1.4, (H, W, 1)).astype(np.float32)
