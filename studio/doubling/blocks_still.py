"""100 blocks doubling, or one block tripling: which is bigger after 12 steps? Every block is drawn, and every step is a real copy
set down next to, behind or on top of what is there, so both sides stay solid: 3 ** 12 = 81 x 81 x 81, 100 x 2 ** 12 = 80 x 80 x 64.

531,441 against 409,600. One step before that the hundred still led, 204,800 to 177,147. A head start is only a number of steps:
(3 / 2) ** 12 = 129.7 is the first power past 100.

The `still` take: this file as it was before #620 (2026-12-23), kept as it is so that it can be compared with the `flying` one, blocks.py."""
import math
import numpy as np, cv2, numba as nb
from PIL import Image, ImageDraw
from race import *

LOOKS = {'peach': dict(table=(250, 214, 188), a=(48, 146, 152), b=(246, 92, 66), ink=(48, 34, 46)), 'night': dict(table=(40, 42, 78), a=(120, 214, 226), b=(255, 176, 60), ink=(246, 244, 255)),
         'cream': dict(table=(244, 236, 220), a=(70, 108, 220), b=(250, 176, 32), ink=(36, 36, 52)), 'leaf': dict(table=(196, 222, 176), a=(250, 246, 232), b=(232, 70, 88), ink=(30, 52, 40))}
AT = ((350, 985), (725, 1335)); SS = 2; ELEV = math.radians(35); WAY = {'a': 'zzzxyzxyzxyz' + 'xyz', 'b': 'xyz' * 5}
DITHER = np.random.default_rng(1).uniform(-.9, 1.4, (H, W, 1)).astype(np.float32)          # no bands in the soft light
def lin(c): return ((np.asarray(c, np.float32) / 255) ** 2.2).astype(np.float32)


def size(side, k):
    """The solid after k steps: blocks across, deep, high."""
    d = [10, 10, 1] if side == 'a' else [1, 1, 1]
    for c in WAY[side][:k]: d['xyz'.index(c)] *= 2 if side == 'a' else 3
    return tuple(d)


@nb.njit(cache=False, fastmath=True)
def hit(ox, oy, oz, dx, dy, dz, B):
    """The first box a ray meets: how far, which box, which face (0 x, 1 y, 2 z)."""
    best, box, face = 1e9, -1, 0
    for i in range(B.shape[0]):
        lo, hi, f = -1e9, 1e9, 0
        for c in range(3):
            o, d = (ox, dx) if c == 0 else (oy, dy) if c == 1 else (oz, dz)
            if abs(d) < 1e-9: d = 1e-9
            u, v = (B[i, c] - o) / d, (B[i, c + 3] - o) / d
            if u > v: u, v = v, u
            if u > lo: lo = u; f = c
            hi = min(hi, v)
        if lo < hi and hi > 1e-3 and lo > -1e-3 and lo < best: best, box, face = lo, i, f
    return best, box, face


@nb.njit(cache=False, fastmath=True, parallel=False)
def trace(img, B, C, base, cx, cy, zoom, az, ce, se, sun, reach):
    """An orthographic picture of solids made of unit blocks, on a table, in one low sun."""
    H, W = img.shape[:2]; ca, sa = math.cos(az), math.sin(az); fx, fy, fz = sa * ce, ca * ce, -se; rx, ry = ca, -sa; ux, uy, uz = sa * se, ca * se, ce; sx, sy, sz = sun
    for b in range(H):
        v = (cy - b) / zoom
        for a in range(W):
            u = (a - cx) / zoom; px, py, pz = rx * u + ux * v, ry * u + uy * v, uz * v; t0 = -4000.0; ox, oy, oz = px + fx * t0, py + fy * t0, pz + fz * t0
            t, k, f = hit(ox, oy, oz, fx, fy, fz, B)
            if k < 0:
                t = -oz / fz; x, y = ox + fx * t, oy + fy * t; _, s, _ = hit(x, y, .001, sx, sy, sz, B); g = 1.0 if s < 0 else .52; near = 1e9
                for i in range(B.shape[0]):                                       # the dark where a solid stands on the table
                    if B[i, 2] > .4 * reach: continue
                    ex = max(B[i, 0] - x, x - B[i, 3], 0.0); ey = max(B[i, 1] - y, y - B[i, 4], 0.0); near = min(near, math.sqrt(ex * ex + ey * ey) + 2 * B[i, 2])
                g *= 1 - .34 * math.exp(-near / (.10 * reach + .4)); vig = 1 - .5 * (((a - W / 2) / W) ** 2 + ((b - H * .55) / H) ** 2)
                for c in range(3): img[b, a, c] = base[c] * g * vig
                continue
            x, y, z = ox + fx * t, oy + fy * t, oz + fz * t
            n = -1.0 if f == 0 and fx > 0 else 1.0; nx, ny, nz = (n if f == 0 else 0.0), (-1.0 if f == 1 and fy > 0 else 1.0 if f == 1 else 0.0), (1.0 if f == 2 else 0.0)
            dif = max(0.0, nx * sx + ny * sy + nz * sz); lit = 0.0
            if dif > 0: _, s, _ = hit(x + nx * .01, y + ny * .01, z + nz * .01, sx, sy, sz, B); lit = 1.0 if s < 0 else 0.0
            p, q = (y, z) if f == 0 else (x, z) if f == 1 else (x, y); p -= B[k, 1 if f == 0 else 0]; q -= B[k, 1 if f == 2 else 2]
            i, j = math.floor(p), math.floor(q); e = min(p - i, q - j, 1 - p + i, 1 - q + j) * zoom      # px to the nearest joint
            fw = min(1.0, zoom / 6.0); joint = .62 * fw * max(0.0, 1 - e / (1.25 + .045 * zoom)); hsh = math.sin((i * 12.9898 + j * 78.233 + (f * 7.1 + math.floor(x + y + z) * .0) + k * 3.3)) * 43758.5453; tone = 1 + .20 * (hsh - math.floor(hsh) - .5)
            low = 1 - .30 * math.exp(-z / (.10 * reach + .4)) * (f != 2); sky = (.62 if f == 2 else .34) * low; edge = .12 * max(0.0, 1 - abs(e - .07 * zoom) / (.03 * zoom + .5)) * min(1.0, zoom / 14)
            g = (sky + .95 * dif * lit) * tone * (1 - joint) + edge
            for c in range(3): img[b, a, c] = C[k, c] * g


class Blocks(Race):
    STEPS, AFTER, TAIL_BEATS = 12, 2, 12; LEAD, HALF = .27, .5

    def plan(self, r):
        self.look = LOOKS[K.pick('look', sorted(LOOKS), r)]; n = self.STEPS + self.AFTER; f = self.step_f; self.turn = K.pick('turn', ['left', 'right'], r)
        self.when = {'a': [v - f / 2 if k < self.STEPS else v for k, v in enumerate(self.at)], 'b': list(self.at)}      # the hundred goes first, the one answers; the winning answer is on the bar line. After that, both at once
        q = np.arange(-60, self.n + 60); z = []
        for i in q:
            w = 0
            for s in 'ab': d = size(s, min(n, int(np.searchsorted(self.when[s], i + 3)))); w = max(w, .72 * (d[0] + d[1]), 1.05 * (d[2] + .55 * d[0]))
            for q_ in (int(np.searchsorted(self.when['a'], i)), int(np.searchsorted(self.when['a'], i + 14))):            # the far solid, and the copy going over it, stay under the score cards
                d = size('a', min(n, q_)); up = WAY['a'][min(n, q_)] if q_ < n else 'z'; w = max(w, 570.0 / (AT[0][1] - 575) * (math.cos(ELEV) * (d[2] + (.22 * (d[0] + d[1]) + .3 * d[2] if up != 'z' else 0)) + math.sin(ELEV) * .36 * (d[0] + d[1])))
            z.append(math.log(570.0 / w))
        k = np.exp(-.5 * (np.arange(-30, 31) / 12.0) ** 2); self.zoom = np.maximum(np.exp(np.convolve(z, k / k.sum(), 'same')[60:60 + self.n]), 2.7)
        self.facts.update(question='blocks', a=int(np.prod(size('a', self.STEPS))), b=int(np.prod(size('b', self.STEPS))))

    def boxes(self, side, i):
        """The solid now, and the copies still in the air. The solid makes room before they land, so it stays centred."""
        w = self.when[side]; k = int(np.searchsorted(w, i + 1e-6, 'right')); d = np.array(size(side, k), float); out = []; got = int(np.prod(d)); m = 2 if side == 'a' else 3
        c = d / 2; c[2] = 0; land = i - w[k - 1] if k else 99
        nxt = w[k] - i if k < len(w) else 99; new = np.array(size(side, min(k + 1, len(WAY[side]))), float); mid = new / 2; mid[2] = 0; e = ease(1 - nxt / 11) if nxt < 11 else 0; c = c + (mid - c) * e
        sq = 1.0
        out.append(np.r_[-c, d * (1, 1, sq) - c])
        if nxt < 11 and k < len(w):
            ax = 'xyz'.index(WAY[side][k])
            for j in range(1, m):                                                 # a copy comes out of the solid, over, and down
                u = np.clip(1 - (nxt - 1) / 10, 0, 1); u = u * u * (3 - 2 * u); o = -c.copy(); o[ax] += d[ax] * j * u; o[2] += (4 * u * (1 - u)) * (.22 * (d[0] + d[1]) + .3 * d[2]) * (ax != 2); out.append(np.r_[o, o + d])
        return out, got

    def scene(self, i):
        L = self.look; zoom = float(self.zoom[i]); az = math.radians(45 + (1 if self.turn == 'left' else -1) * (-16 + 32 * i / self.n)); ce, se = math.cos(ELEV), math.sin(ELEV); B, C = [], []; self.got = []; self.mid = []
        for j, s in enumerate('ab'):
            u = (AT[j][0] - W / 2) / zoom; v = -(AT[j][1] - 1100) / zoom / se; ox, oy = math.cos(az) * u + math.sin(az) * v, -math.sin(az) * u + math.cos(az) * v
            bx, g = self.boxes(s, i); self.got.append(g); hop = 0
            for q in bx: q[0] += ox; q[3] += ox; q[1] += oy; q[4] += oy; B.append(q); C.append(lin(L[s]))
        h, w = H, W; img = np.empty((h, w, 3), np.float32); sun = np.array([-.62, -.18, .60]); sun /= np.linalg.norm(sun); a = az - math.pi / 4; s = (sun[0] * math.cos(a) + sun[1] * math.sin(a), -sun[0] * math.sin(a) + sun[1] * math.cos(a), sun[2])
        img = np.empty((h * SS, w * SS, 3), np.float32)
        trace(img, np.array(B, np.float64), np.array(C, np.float32), lin(L['table']), w * SS / 2, 1100.0 * SS, zoom * SS, az, ce, se, s, 300.0 / zoom)
        o = cv2.resize(np.minimum(img, 1), (W, H), interpolation=cv2.INTER_AREA); return np.clip(o ** (1 / 2.2) * 255 + DITHER, 0, 255).astype(np.uint8)

    def picture(self, i):
        L = self.look; o = self.scene(i); got = self.got; won = i >= self.land; ink = L['ink']; im = Image.fromarray(o); d = ImageDraw.Draw(im); s = self.step(i)
        for j, q in enumerate('ab'):
            x = (326, 754)[j]; w = self.when[q]; k = int(np.searchsorted(w, i + 1e-6, 'right')); pop = math.exp(-(i - w[k - 1]) / 4) if k else 0; c = L[q]; y0, y1 = 372 - int(6 * pop), 536 - int(6 * pop); lo = mix(c, (0, 0, 0), .32)
            d.rounded_rectangle([x - 200, 382, x + 200, 548], 30, fill=lo); d.rounded_rectangle([x - 200, y0, x + 200, y1], 30, fill=c)
            on = (28, 26, 40) if sum(c) > 440 else (255, 255, 255); d.text((x, y0 + 48), ('100 blocks, \u00d72', '1 block, \u00d73')[j], font=font(HEAD, 44), fill=on, anchor='mm'); t = commas(got[j]); d.text((x, y0 + 116), t, font=fit(t, HEAD, 66, 360), fill=on, anchor='mm')
        t = 'which one is bigger\nafter 12 steps?' if not won else 'the one block wins.\n%s to %s' % (commas(3 ** 12), commas(100 * 2 ** 12)); d.multiline_text((W / 2, 288), t, font=fit(t, HEAD, 52, 900), fill=ink, anchor='mm', align='center', spacing=8)
        gone = ease((i - self.land - 6) / 8); k = min(s, 12)
        if gone < 1:
            c = mix(ink, L['table'], gone)
            for q in range(12): x = 126 + q * 30; d.rounded_rectangle([x - 8, 1412, x + 12, 1428], 5, fill=c if q < k else mix(L['table'], c, .2))
            d.text((118, 1382), 'step %d of 12' % max(k, 1), font=font(HEAD, 34), fill=c, anchor='lm')
        f = fit(self.credit, MONO, 24, 420); w = f.getlength(self.credit); d.rounded_rectangle([104, 1448, 132 + w, 1488], 14, fill=mix(L['table'], ink, .04)); d.text((118, 1468), self.credit, font=f, fill=mix(L['table'], ink, .75), anchor='lm')
        return np.asarray(im)
