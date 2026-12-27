#!/usr/bin/env python3
"""One ball, one drum, and a ring that holds a thousand (@physics.bounce.lab, style `ring`).

    python studio/ring_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,60,200        (CQ_WINDOW="t0,t1")

2026-12-27, after two reels Dylan sent (101K and 104K likes: a machine that multiplies balls in a ring until it bursts). The machine is ours:
a beater comes down on a drum skin at the foot of the ring, on the song's beat, and every ball in there becomes two. The number the ring holds
stands there from the first frame; ten blows make 1,024, it stands there packed for two beats, and the ring goes on the drop. The blows come closer together at the end.
Real: every ball is simulated (studio/ring/balls.c), the count is how many there are. Knobs: palette, size (what the ring holds)."""
import ctypes, tempfile
from onewait import *

R, CX, CY = 448.0, 540, 936
PALS = {'neon': ((8, 10, 20), [(64, 200, 255), (255, 214, 64), (255, 92, 150), (150, 110, 255), (70, 235, 170), (255, 140, 60), (90, 160, 255), (255, 90, 90), (190, 255, 90), (255, 120, 230), (90, 240, 250)]),
        'candy': ((22, 10, 26), [(255, 240, 120), (255, 120, 170), (120, 220, 255), (255, 160, 90), (180, 140, 255), (130, 255, 190), (255, 90, 120), (110, 170, 255), (255, 210, 90), (240, 130, 255), (120, 250, 240)]),
        'ember': ((20, 9, 10), [(255, 236, 170), (255, 176, 60), (255, 96, 60), (255, 70, 110), (255, 140, 190), (210, 120, 255), (120, 150, 255), (90, 220, 240), (170, 250, 150), (250, 230, 90), (255, 130, 70)])}
BLOWS = (30, 26, 22, 18, 14, 11, 8, 6, 4, 2)                                  # beats before the bar line the ring goes on
SKIN, PW = 372.0, 176.0                                                       # the drum skin under the ring's middle, half its width


def lib():
    so = os.path.join(tempfile.gettempdir(), 'cq_ring_%s.so' % os.getuid()); src = os.path.join(HERE, 'ring', 'balls.c')
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): t = so + '.%d' % os.getpid(); subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', t, src, '-lm'], check=True); os.replace(t, so)
    return ctypes.CDLL(so)


P_ = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_float)); F_ = ctypes.c_float


class Video(Base):
    STYLE, SECS, AFTER = 'ring', (11, 15), 3.1

    def plan(self, r):
        self.bg, self.cols = PALS[K.pick('palette', sorted(PALS), r)]; self.L = lib(); at = self.B.index(self.land) if self.land in self.B else int(np.argmin(np.abs(np.array(self.B) - self.land)))
        if at < BLOWS[0] + 1: print('not rendered: %d beats before the bar line, %d needed' % (at, BLOWS[0] + 1)); sys.exit(3)
        self.hits = [self.B[at - b] for b in BLOWS]; self.lit = [0] * 10; self.r = 12.2; self.facts = dict(blows=10, balls=1024); self.simulate(np.random.default_rng(self.seed))

    def head_y(self, f):
        """The foot of the beater at frame f: up at rest, down hard on the beat, back up slowly. `stand`: the pile it stops on."""
        nxt = min([h for h in self.hits if h >= f], default=None); last = max([h for h in self.hits if h <= f], default=None); top = -150.0; low = SKIN - 30
        up = top if last is None else low + (top - low) * ease((f - last - 1.5) / max(6, .62 * ((nxt or self.land + 6) - last)))
        if f > self.land: return top + (-1700 - top) * ease((f - self.land) / 22)
        if nxt is None: return up
        d = nxt - f; return up if d > 5 else up + (low - up) * (1 - d / 5.0) ** 2.2

    def walls(self): return [(-R * .93, 150, -PW - 30, SKIN - 6, 26), (R * .93, 150, PW + 30, SKIN - 6, 26), (-PW - 40, SKIN + 14, PW + 40, SKIN + 14, 14)]

    def simulate(self, g):
        n = 1; X, Y, VX, VY, RR = (np.zeros(2100, np.float32) for _ in range(5)); X[0], Y[0], VX[0] = -150, -300, 260; RR[:] = self.r; gen = np.zeros(2100, int); born = np.full(2100, -99.0); self.S = []; heat = np.zeros(360, np.float32); Q = 4; self.heat = []
        full = self.r
        for f in range(self.n):
            for q in range(Q):
                t = f + q / Q; y0, y1 = self.head_y(t), self.head_y(t + 1 / Q); v = (y1 - y0) * Q * FPS; gone = t > self.land + 1; seg = [w + (0, 0) for w in self.walls()] if not gone else []
                if not gone: seg += [(-62, y0 - 34, 62, y0 - 34, 34, 0, v), (0, y0 - 60, 0, -R, 13, 0, v)]
                s = np.array(seg, np.float32).reshape(-1, 7); slow = 1.0 if not gone else .30 + .70 * ease((t - self.land - 12) / 34); a = np.clip((t - born[:n]) / 5.0, 0, 1); RR[:n] = full * (.45 + .55 * a)
                self.L.step(n, P_(X), P_(Y), P_(VX), P_(VY), P_(RR), F_(R - 5), 0 if gone else 1, F_(1500.0), F_(slow / FPS / Q), 7, len(s), P_(s) if len(s) else None, P_(heat))
                self.S.append((X[:n].copy(), Y[:n].copy(), RR[:n].copy(), n))
                if f + 1 in self.hits and q == Q - 1:                        # the blow: every ball becomes two
                    an = g.uniform(0, 2 * math.pi, n); d = full * .5; m = 2 * n; X[n:m] = X[:n] + d * np.cos(an); Y[n:m] = Y[:n] + d * np.sin(an); X[:n] -= d * np.cos(an); Y[:n] -= d * np.sin(an)
                    k = 330 if n < 200 else 120; VX[n:m] = VX[:n] + k * np.cos(an); VY[n:m] = VY[:n] + k * np.sin(an); VX[:n] -= k * np.cos(an); VY[:n] -= k * np.sin(an); near = np.exp(-np.hypot(X[:m], Y[:m] - SKIN) / 260); VY[:m] -= (900 if n < 200 else 420) * near * g.uniform(.6, 1.2, m)
                    gen[n:m] = self.hits.index(f + 1) + 1; born[:m] = f + 1; n = m
                if f + 1 == self.land and q == Q - 1: a = np.arctan2(Y[:n], X[:n]); q2 = np.hypot(X[:n], Y[:n]) / R; k = (700 + 1500 * q2) * g.uniform(.6, 1.25, n); VX[:n] += k * np.cos(a); VY[:n] += k * np.sin(a) - 420
            self.heat.append(heat.copy()); heat *= .84
        self.gen = gen[:n].copy(); self.arcs = [(a, float(g.uniform(.75, 1.3)), float(g.uniform(-5, 5))) for a in np.arange(0, 360, 20)]; base = np.float32(self.cols)[self.gen % 11]; self.C = np.clip(base * g.uniform(.86, 1.08, (n, 1)), 0, 255).astype(np.float32); self.born = born

    def count(self, i): return self.S[min(len(self.S) - 1, i * 4)][3]

    def picture(self, i):
        w, h = W, H; o = np.zeros((h, w, 3), np.float32); a = np.zeros((h, w), np.float32); last = max([k for k in self.hits if k <= i], default=-99); fl = max(0.0, 1 - (i - last) / 5.0) if last > 0 else 0.0; n = self.count(i); f = np.zeros(2100, np.float32); f[:n] = .5 * fl
        for q in range(12):                                                         # the shutter: twelve moments of the frame, between the four the balls were kept at
            j = i * 4 + q // 3; u = (q % 3) / 3; X, Y, RR, m = self.S[j]; X2, Y2 = self.S[min(j + 1, len(self.S) - 1)][:2]; X, Y = (X + (X2[:m] - X) * u + CX).astype(np.float32), (Y + (Y2[:m] - Y) * u + CY).astype(np.float32)
            self.L.draw(m, P_(X), P_(Y), P_(RR), P_(self.C), P_(f), w, h, P_(o), P_(a), F_(1 / 12))
        a = np.clip(a, 0, 1)[..., None]; hot = {512: .55, 1024: 1.0}.get(n, .18 if n == 256 else 0.0); base = self.back(hot if i < self.land else max(0, 1 - (i - self.land) / 14)); img = base * (1 - a) + o
        s = cv2.resize(o, (w // 6, h // 6), interpolation=cv2.INTER_AREA); s = cv2.GaussianBlur(s, (0, 0), 7) * .34 + cv2.GaussianBlur(s, (0, 0), 2.2) * .26; img += cv2.resize(s, (w, h), interpolation=cv2.INTER_LINEAR); im = np.clip(img, 0, 255).astype(np.uint8)
        im = self.metal(im, i, fl, hot); im = im.astype(np.float32) if 0 else im
        if 0 <= i - self.land < 5: k = (1 - (i - self.land) / 5.0) * .5; im = np.clip(im * (1 - k * .3) + np.float32((255, 226, 180)) * k * .5, 0, 255).astype(np.uint8)
        top = '{:,}'.format(n); burst = i >= self.land; pop = 1 + .16 * fl; c = (255, 255, 255) if n < 256 else (255, 224, 150) if n < 512 else (255, 150, 60) if not burst else (255, 92, 60)
        return self.type(im, [(top, HEAD, int(136 * pop), c, W / 2, 262), ('it held 1,000.' if burst else 'every hit doubles them. this ring holds 1,000', HEAD, 38, (214, 218, 230), W / 2, 366)], credit=(170, 174, 188), cy=1450)

    def back(self, hot):
        k = round(hot * 20)
        if getattr(self, '_bk', None) != k:
            yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32); d = np.hypot(xx * 4 - CX, yy * 4 - CY) / R; g = np.exp(-(d / 1.25) ** 2)[..., None]; b = np.float32(self.bg) * (.55 + 1.5 * g) + np.float32((60, 16, 4)) * hot * np.exp(-((d - 1) / .32) ** 2)[..., None]; self._b = cv2.resize(b, (W, H), interpolation=cv2.INTER_CUBIC); self._bk = k
        return self._b

    def metal(self, im, i, fl, hot):
        """The ring, the drum, the beater: drawn with cairo-like care by OpenCV at four times the precision, over the balls that lie behind the skin's rim."""
        z = 4; S = lambda x, y: (int((CX + x) * 2 ** z), int((CY + y) * 2 ** z)); over = np.zeros((H, W, 4), np.uint8); L = lambda p, q, c, t: cv2.line(over, S(*p), S(*q), (*c, 255), t, cv2.LINE_AA, z); u = (i - self.land) / FPS; n_ = self.count(i); col = mix(mix((176, 226, 255), (255, 214, 130), min(1, hot * 2)), (255, 84, 30), max(0, hot * 2 - 1))
        wob = 1.0 + ((.004 + .012 * (n_ >= 1024)) * hot * math.sin(i * 2.1) if u < 0 else 0)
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
            sk = SKIN + 16 * fl * math.cos((i - max([k for k in self.hits if k <= i], default=0)) * 1.9); wl = self.walls(); D1, D2, D3 = (30, 34, 46), (52, 58, 76), (92, 100, 124)
            for s in (-1, 1):                                                   # the slopes, filled down to the ring
                x0, y0, x1, y1, t = wl[0]; pts = [(s * x0, y0 - 24)] + [(s * (x1 - 4), y1 - 24), (s * (x1 + 6), y1 + 46)] + [(s * -R * .985 * math.sin(math.radians(q)), R * .985 * math.cos(math.radians(q))) for q in np.linspace(28, 71, 12)]
                cv2.fillPoly(over, [np.int32([S(x, y + dn) for x, y in pts])], (*D1, 255), cv2.LINE_AA, z); L((s * (x0 + 6), y0 - 22 + dn), (s * x1, y1 - 24 + dn), D3, 6)
            y = sk + dn; cv2.ellipse(over, S(0, SKIN + 62 + dn), (int((PW + 24) * 16), int(22 * 16)), 0, 0, 360, (*D1, 255), -1, cv2.LINE_AA, z); cv2.fillPoly(over, [np.int32([S(-PW - 24, SKIN + 8 + dn), S(PW + 24, SKIN + 8 + dn), S(PW + 24, SKIN + 62 + dn), S(-PW - 24, SKIN + 62 + dn)])], (150, 34, 44, 255), cv2.LINE_AA, z)
            for x in range(-150, 151, 60): L((x, SKIN + 12 + dn), (x, SKIN + 62 + dn), (214, 176, 96), 7)
            for yy in (SKIN + 60,): L((-PW - 26, yy + dn), (PW + 26, yy + dn), (206, 210, 222), 10)
            P = [S(-PW - 26 + q * (2 * PW + 52) / 16, SKIN + dn + (sk - SKIN) * math.sin(math.pi * q / 16)) for q in range(17)]; cv2.polylines(over, [np.int32(P)], False, (250, 246, 234, 255), 13, cv2.LINE_AA, z); L((-PW - 30, SKIN + 6 + dn), (-PW - 14, SKIN + 6 + dn), (226, 230, 240), 20); L((PW + 14, SKIN + 6 + dn), (PW + 30, SKIN + 6 + dn), (226, 230, 240), 20)
        y = self.head_y(i); q = 1.0
        L((0, y - 60), (0, -R - 900 if u >= 0 else -R - 26), (120, 128, 150), 25); L((-5, y - 60), (-5, -R - 900 if u >= 0 else -R - 26), (206, 214, 232), 7)
        if u < 0: cv2.rectangle(over, (CX - 44, int(CY - R - 34)), (CX + 44, int(CY - R + 10)), (70, 78, 98, 255), -1, cv2.LINE_AA); cv2.rectangle(over, (CX - 44, int(CY - R - 34)), (CX + 44, int(CY - R - 26)), (150, 160, 186, 255), -1, cv2.LINE_AA)
        L((-62, y - 34), (62, y - 34), (214, 206, 190), 68); L((-60, y - 46), (60, y - 46), (246, 240, 226), 26); L((-66, y - 70), (66, y - 70), (150, 34, 44), 18); L((-60, y - 74), (60, y - 74), (214, 70, 76), 5)
        al = over[..., 3:].astype(np.float32) / 255; o = im * (1 - al) + over[..., :3] * al; g = cv2.GaussianBlur(glow, (0, 0), 5).astype(np.float32) * (.55 + .5 * hot) + cv2.GaussianBlur(glow, (0, 0), 16).astype(np.float32) * (.5 + 1.0 * hot); o += cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
        if fl > 0 and u < .2: m = np.zeros((H // 4, W // 4), np.float32); k = (1 - fl) * 5; cv2.circle(m, (CX // 4, int((CY + SKIN) / 4)), int(30 + k * 26), .55 * fl, 5, cv2.LINE_AA); yy, xx = np.ogrid[0:H // 4, 0:W // 4]; m *= ((xx * 4 - CX) ** 2 + (yy * 4 - CY) ** 2 < R * R); o += cv2.resize(cv2.GaussianBlur(m, (0, 0), 3), (W, H))[..., None] * np.float32((190, 220, 255))
        return np.clip(o, 0, 255).astype(np.uint8)


if __name__ == '__main__': main(Video)
