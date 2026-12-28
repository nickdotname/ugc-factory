"""+50,000 every step, or x2 starting at one grain: which pile is bigger after 20 steps? Two pours of real grains.

20 x 50,000 = 1,000,000. 2 ** 20 = 1,048,576. One step before that it was 950,000 against 524,288.
Every grain on the table is there: studio/doubling/grains.py gives each of them its place, and the number over a pile is how many
have landed. The first red grain never gets buried: it is the gold one on the very top.

The `still` take: this file as it was before #620 (2026-12-23), kept as it is so that it can be compared with the `flying` one, sand.py."""
import math
import numpy as np, cv2
from PIL import Image, ImageDraw
from race import *
import grains_still as G
from questions import QUESTIONS

LOOKS = {'paper': dict(table=(240, 229, 208), line=(176, 162, 138), a=(38, 108, 255), b=(255, 72, 38), ink=(34, 34, 46)),
         'slate': dict(table=(44, 52, 62), line=(98, 112, 126), a=(236, 228, 206), b=(255, 104, 34), ink=(240, 240, 236)),
         'mint': dict(table=(188, 226, 208), line=(126, 176, 156), a=(38, 44, 74), b=(255, 78, 120), ink=(26, 42, 44)),
         'dusk': dict(table=(58, 44, 84), line=(112, 92, 146), a=(94, 224, 214), b=(255, 170, 40), ink=(246, 240, 250))}
_Q = QUESTIONS['sand']; A = [_Q['a'](k) for k in range(24)]; B = [_Q['b'](k) for k in range(24)]
AT = ((330, 900), (750, 1290)); NOZZLE = 560; SS = 2; ELEV = math.radians(34); CE, SE = math.cos(ELEV), math.sin(ELEV)
DITHER = np.random.default_rng(1).uniform(-.9, 1.4, (H, W, 1)).astype(np.float32)
def lin(c): return ((np.asarray(c, np.float32) / 255) ** 2.2).astype(np.float32)


class Sand(Race):
    STEPS, AFTER = 20, 3

    def plan(self, r):
        self.look = LOOKS[K.pick('look', sorted(LOOKS), r)]; n = self.STEPS + self.AFTER; f = self.step_f
        ra = np.array([float(G.radius(A[max(1, min(n, k))])) for k in range(n + 2)]); rb = np.array([float(G.radius(B[min(n, k)])) for k in range(n + 2)])
        s = np.interp(np.arange(-60, self.n + 60), [-60] + self.at, [0] + list(range(1, n + 1))); big = np.maximum(np.interp(s + .4, range(n + 2), ra), np.interp(s, range(n + 2), rb))
        z = 318.0 / np.maximum(big, 40.0); z = np.maximum(z, 2.8); k = np.exp(-.5 * (np.arange(-30, 31) / 11.0) ** 2); self.zoom = np.convolve(z, k / k.sum(), 'same')[60:60 + self.n]
        at = [int(round(v)) for v in self.at]; self.at_i = at; zk = [self.zoom[min(self.n - 1, a)] for a in at]
        self.heap = [G.Heap(A[n], self.seed + 1), G.Heap(B[n], self.seed + 2)]
        fall = [52.0 / (z * CE) for z in zk]                                                      # 52 px a frame on the screen, whatever the scale
        self.pour = [G.Pour(self.heap[0], A[:n + 1], at, [f * .9] * n, fall, .5), G.Pour(self.heap[1], B[:n + 1], at, [max(1.0, min(f * .62, .8 * k)) for k in range(1, n + 1)], fall, .5)]
        rng = np.random.default_rng(self.seed); self.tone = [(.74 + .46 * rng.random((h.n, 1), dtype=np.float32)) for h in self.heap]
        self.facts.update(question='sand', a=A[self.STEPS], b=B[self.STEPS])

    def scene(self, i):
        L = self.look; zoom = float(self.zoom[i]); hs = 1; w, h = W * SS, H * SS; z2 = zoom * SS; P, C = [], []
        for j in (0, 1):
            x = (AT[j][0] - W / 2) / zoom; y = -(AT[j][1] - 1100) / zoom / SE; sky = (AT[j][1] - NOZZLE) / zoom / CE; p, q = self.pour[j].grains(i, sky, .30 * FPS); p = p.copy()
            c = lin(L['ab'[j]])[None] * self.tone[j][q]
            if j == 1:                                                                            # the first grain rides on the top of all the others
                got = self.pour[1].landed(i); one = q == 0; p[one] = (0, 0, max(.5, self.heap[1].top(self.pour[1].still(i, .30 * FPS)) + .6 if got > 3 else .5)); c[one] = lin((255, 206, 40)) * 1.25
            p[:, 0] += x; p[:, 1] += y; ok = (1100 - (p[:, 2] * CE + p[:, 1] * SE) * zoom) > NOZZLE - 20; P.append(p[ok]); C.append(c[ok].astype(np.float32))
        P = np.concatenate(P); C = np.concatenate(C); half = 900.0 / zoom + 12; n = int(min(2400, half * 4)); k = n / (2 * half); M = np.empty((n, n), np.float32); G.shade_map(P, M, k, half)
        img = np.empty((H, W, 3), np.float32); Z = np.empty((H, W), np.float32); G.floor_(img, Z, lin(L['table']), lin(L['line']), W / 2, 1100.0, zoom, CE, SE, M, k, half, 10.0, min(1.0, zoom / 6))
        for j in (0, 1):                                                                          # under a pile the table is in the dark
            n_ = self.pour[j].still(i, .30 * FPS); R = float(G.radius(n_)) * .84 * zoom
            if n_ > 200: cv2.ellipse(img, (int(AT[j][0]), int(AT[j][1])), (int(R), int(R * SE)), 0, 0, 360, tuple(float(v) for v in lin(L['ab'[j]]) * .3), -1, cv2.LINE_AA)
        img = cv2.resize(img, (w, h), interpolation=cv2.INTER_LINEAR); Z = cv2.resize(Z, (w, h), interpolation=cv2.INTER_LINEAR)
        G.splat(img, Z, P, C, max(1.1, z2 * .6), w / 2, 1100.0 * SS, z2, CE, SE, M, k, half, 0.0)
        o = cv2.resize(np.minimum(img, 1.0), (W, H), interpolation=cv2.INTER_AREA); return np.clip(o ** (1 / 2.2) * 255 + DITHER, 0, 255).astype(np.uint8)

    def picture(self, i):
        L = self.look; o = self.scene(i); s = self.step(i); got = [p.landed(i) for p in self.pour]; won = i >= self.land and got[1] > got[0]; self.won = won
        kick = max([0.0] + [math.exp(-(i - a) / 5.0) for a in self.at_i if i >= a]); im = Image.fromarray(o); d = ImageDraw.Draw(im)
        dark = sum(L['table']) < 380; ink = L['ink']
        for j in (0, 1):
            x = AT[j][0]; force = min(1.0, math.log2(1 + (A[1] if j == 0 else B[min(s, 23)])) / 20) * kick; dx = int(round(5 * force * math.sin(i * 2.4))); y0, y1 = 372, 536 + int(6 * force); c = L['ab'[j]]
            lo = mix(c, (0, 0, 0), .32); hi = mix(c, (255, 255, 255), .28); x0, x1 = x - 200 + dx, x + 200 + dx
            d.polygon([(x - 120 + dx, y1 - 14), (x + 120 + dx, y1 - 14), (x + 74 + dx, y1 + 38), (x - 74 + dx, y1 + 38)], fill=lo)
            d.rounded_rectangle([x0, y0 + 10, x1, y1 + 8], 30, fill=lo); d.rounded_rectangle([x0, y0, x1, y1], 30, fill=c); d.rounded_rectangle([x0 + 14, y0 + 8, x1 - 14, y0 + 13], 3, fill=hi)
            on = (255, 255, 255) if sum(c) < 560 and c[1] < 150 else (28, 26, 40); rule = '+50,000' if j == 0 else '\u00d72'
            d.text((x + dx, y0 + 48), rule, font=font(HEAD, 56), fill=on, anchor='mm'); t = commas(got[j]); d.text((x + dx, y0 + 116), t, font=fit(t, HEAD, 66, 360), fill=on, anchor='mm')
        t = 'which pile is bigger\nafter 20 steps?' if not won else 'doubling wins.\n%s to %s' % (commas(B[20]), commas(A[20]))
        d.multiline_text((W / 2, 288), t, font=fit(t, HEAD, 52, 900), fill=ink, anchor='mm', align='center', spacing=8)
        if s < 4:                                                                                 # a ring round the one grain, so it is found
            a = 1 - ease((s + (i - (self.at[s - 1] if s else 0)) / self.step_f - 2.6) / 1.2) if s else 1; r = 46 + 3 * math.sin(i / 5); c = tuple(mix(L['table'], ink, a)); x, y = AT[1]
            if a > .02: d.ellipse([x - r, y - r * .8 - 6, x + r, y + r * .8 - 6], outline=c, width=5); d.text((x + r + 18, y - 6), 'one grain' if got[1] < 2 else commas(got[1]) + ' grains', font=font(HEAD, 38), fill=c, anchor='lm')
        gone = ease((i - self.land - 6) / 8); k = min(s, 20)
        if gone < 1:                                                                              # twenty steps, filling
            c = mix(ink, L['table'], gone)
            for q in range(20): x = 126 + q * 21; d.rounded_rectangle([x - 8, 1376, x + 8, 1392], 4, fill=c if q < k else mix(L['table'], c, .2))
            d.text((118, 1346), 'step %d of 20' % max(k, 1), font=font(HEAD, 34), fill=c, anchor='lm')
        f = fit(self.credit, MONO, 24, 420); w = f.getlength(self.credit); d.rounded_rectangle([104, 1420, 132 + w, 1460], 14, fill=mix(L['table'], ink, .04)); d.text((118, 1440), self.credit, font=f, fill=mix(L['table'], ink, .75), anchor='lm')
        t_ = self.at[-1] + .62 * self.step_f + 11; end = ease((i - t_) / 9)
        if end > 0:                                                           # the gold one, after all that
            z = float(self.zoom[i]); n = got[1]; y = AT[1][1] - self.heap[1].top(n) * CE * z; x = AT[1][0]; r = 30 + 60 * (1 - end); d.ellipse([x - r, y - r, x + r, y + r], outline=(255, 214, 60), width=5)
            for q in range(4): g = (22 + 6 * math.sin(i / 4)) * end; d.polygon([(x + g * math.cos(q * math.pi / 2), y + g * math.sin(q * math.pi / 2)), (x + 4 * math.cos(q * math.pi / 2 + .785), y + 4 * math.sin(q * math.pi / 2 + .785)), (x, y), (x + 4 * math.cos(q * math.pi / 2 - .785), y + 4 * math.sin(q * math.pi / 2 - .785))], fill=(255, 238, 150))
            t = 'the first grain'; fg = font(HEAD, 38); w = fg.getlength(t); y -= 66
            if end > .5: d.rounded_rectangle([x - w / 2 - 18, y - 28, x + w / 2 + 18, y + 28], 18, fill=(255, 214, 60)); d.text((x, y), t, font=fg, fill=(40, 26, 10), anchor='mm')
        return np.asarray(im)
