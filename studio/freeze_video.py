#!/usr/bin/env python3
"""Hundreds of balls that never stop changing colour, and seem to stop the moment they turn (@rotation.illusions, style `freeze`).

    python studio/freeze_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/freeze_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

The illusion is motion silencing (J. W. Suchow and G. A. Alvarez, "Motion silences awareness of visual change", Current Biology 21, 2011):
things that change colour or size seem to stop changing when they move over the eye fast enough. Turi and Burr put the threshold near 0.2 turns a
second; this turns at SPIN = 0.34. It works best seen from the middle, so the white ball holds the eye.

Order, on the song's bars: still (they plainly change), turning, still, turning, and on the drop the proof: the thing goes on turning at the very
same speed, but the camera turns with it, so it stands still on the screen, the town whirls round it, and every ball is seen changing. For the last
bar the camera lets go, and it works again though you know.
Honest: one clock drives every ball's change from the first frame to the last (`tone`); it knows nothing of the turning. tests/test_spheres.py holds it to that.
The balls lie at random, never evenly: an even ring at 30 pictures a second would seem to stand or run backwards.
Knobs: form (globe, doughnut, rings), change (colour, size), palette (the town), way, line."""
import math, os, random, sys
import numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'spheres'))
from drop import *
from onewait import W, H, BODY, HEAD, main
import stage as S

SPIN = .34                        # turns a second
CYCLE = 1.9                       # seconds for a ball to go once round the colours (or once big, small, big)
# sky low, middle, high; the town's three; the body under the balls; sun
PALS = {'plum': (('#5b2fd6', '#c06bff', '#241a86'), ('#3a1f9c', '#5a32e0', '#ff4fa3'), '#1a1036', (2.9, 2.7, 2.7)),
        'coral': (('#ff7a6a', '#ffc2a8', '#ff9fb4'), ('#ff5a5f', '#ffb84d', '#ff8f70'), '#2a1030', (3.0, 2.7, 2.4)),
        'sea': (('#12a5b8', '#8be8dc', '#2f7df0'), ('#0f8fa8', '#13c2b0', '#1c5fd0'), '#071f38', (3.0, 2.9, 2.6)),
        'sand': (('#ffb648', '#ffe3a0', '#ff8f5a'), ('#ffc14a', '#f28a3c', '#fff0cf'), '#2b1a2e', (3.1, 2.8, 2.3)),
        'leaf': (('#1fa56a', '#c9f28a', '#1f86c8'), ('#159a60', '#8fd645', '#0f6f78'), '#0a2430', (3.0, 2.9, 2.4))}
SAY = {'colour': dict(still='watch the balls\nchange colour', go='now look at the white ball.\ndid the colours stop?', again='and again.\nwhite ball', proof='they never stopped.\nsame spin, you turn with it', end='now you know.\ndid they stop again?'),
       'size': dict(still='watch the balls\ngrow and shrink', go='now look at the white ball.\ndid they stop?', again='and again.\nwhite ball', proof='they never stopped.\nsame spin, you turn with it', end='now you know.\ndid they stop again?')}


def tone(phase, sec):
    """Where each ball is in its change, 0..1. The one clock: seconds, and nothing else."""
    return np.mod(phase + sec / CYCLE, 1.0)


def rainbow(u):
    """Hue all the way round, linear light, about as bright everywhere (blue lifted, yellow held back): the change is of colour."""
    K_ = np.array([S.srgb(x) for x in ('#ff2b3d', '#ff8a14', '#f2d512', '#2fd04a', '#12c8d8', '#3a62ff', '#b43cff', '#ff3fa8')], np.float32); t = np.asarray(u) * len(K_); a = t.astype(int) % len(K_); f = (t - np.floor(t))[:, None]
    return (K_[a] * (1 - f) + K_[(a + 1) % len(K_)] * f).astype(np.float32)


def scatter(surface, n, gap, rng):
    """Random places on a surface, none nearer than `gap`."""
    P = np.zeros((n, 3)); m = 0
    for _ in range(n * 60):
        p = surface(rng)
        if p is None or (m and ((P[:m] - p) ** 2).sum(1).min() < gap * gap): continue
        P[m] = p; m += 1
        if m == n: break
    return P[:m]


class Video(Drop):
    STYLE, AFTER = 'freeze', 6.6

    def lead(self, spb): self.bar = 4 if spb * 4 >= 1.5 else 8; return self.bar * max(4, round(9.6 / (spb * self.bar)))

    def plan(self, r):
        self.form = K.pick('form', ['globe', 'doughnut', 'rings'], r); self.change = K.pick('change', ['colour', 'size'], r, [3, 1]); self.pal = K.pick('palette', sorted(PALS), r); self.way = K.pick('way', [-1, 1], r); self.say = SAY[self.change]
        b = self.bar; n = self.leadn; m = n // b; f = lambda k: int(round(self.beatf(k * b)))                    # still, turning, still, turning, proof
        a = 1 if self.beatf(b) / FPS >= 1.9 or m < 5 else 2; mid = a + max(1, (m - a - 1) // 2); self.cut = [f(a), f(mid), f(mid) + int(round(self.beatf(b) * (1 if self.beatf(b) < 60 else .5))), self.land]
        k = self.leadn; T = [k + 4 * j for j in range(1, 40) if self.beatf(k + 4 * j) - self.land >= 3.4 * FPS]; self.free = int(round(self.beatf(T[0]))) if T and self.beatf(T[0]) < self.n - 45 else self.n - 60
        sp = np.zeros(self.n + 2); e = 7
        for i in range(self.n + 2): sp[i] = ease((i - self.cut[0]) / e) * (1 - ease((i - self.cut[1]) / e)) + ease((i - self.cut[2]) / e)
        self.turned = np.concatenate([[0], np.cumsum(sp) * SPIN * 2 * math.pi / FPS]) * self.way                 # the thing's own angle
        hold = np.array([ease((i - self.land) / 4) * (1 - ease((i - self.free) / 5)) for i in range(self.n + 2)]); self.cama = np.concatenate([[0], np.cumsum(sp * hold) * SPIN * 2 * math.pi / FPS]) * self.way      # the camera's
        self.shot = None; self.build(np.random.default_rng(self.seed), random.Random(self.seed)); self.facts = dict(balls=len(self.P), spin=SPIN, cycle=CYCLE, free=round(self.free / FPS, 2))

    def build(self, rng, q):
        def globe(g):
            u = g.uniform(math.cos(1.62), math.cos(.17)); a = g.uniform(0, 2 * math.pi); s = math.sqrt(1 - u * u); return np.array([s * math.cos(a), u, s * math.sin(a)]) * 4.0
        def tube(R, t, y):
            def f(g):
                a, b = g.uniform(0, 2 * math.pi), g.uniform(-.5, math.pi + .5)
                if g.random() > (R + t * math.cos(b)) / (R + t): return None
                return np.array([(R + t * math.cos(b)) * math.cos(a), y + t * math.sin(b), (R + t * math.cos(b)) * math.sin(a)])
            return f
        self.R = .19; body = []
        def under(R, t, y, k): a = np.arange(k) / k * 2 * math.pi; body.extend((R * math.cos(x), y, R * math.sin(x), t) for x in a)
        if self.form == 'globe': P = scatter(globe, 640, .388, rng); body = [(0, 0, 0, 3.94)]; self.top = 4.25
        elif self.form == 'doughnut': P = scatter(tube(2.72, 1.32, 2.2), 760, .39, rng); under(2.72, 1.29, 2.2, 150); self.top = 3.1
        else:
            Q = [(1.25, .42, 3.3), (2.45, .5, 2.7), (3.75, .56, 2.1)]; P = np.concatenate([scatter(tube(*k), n, .37, rng) for k, n in zip(Q, (120, 280, 480))]); [under(k[0], k[1] - .03, k[2], int(90 * k[0])) for k in Q]; self.top = 3.9
        self.P, self.body = P, np.array(body); self.phase = rng.random(len(P)); self.shade = rng.uniform(.9, 1.06, (len(P), 1)).astype(np.float32); c = [S.srgb(x) for x in PALS[self.pal][1]]; B, C, self.roof = [], [], []
        B.append((-60, -9, -60, 60, -5, 60)); C.append((*c[0], 0)); G = [(x * 2.5, z * 2.5) for x in range(-5, 6) for z in range(-6, 7) if 5.4 < math.hypot(x * 2.5, z * 2.5) < 15.5]; q.shuffle(G)
        for x, z in G[:60]:
            d = math.hypot(x, z); h = -5 + q.uniform(.8, 3.6) + .28 * (d - 5); w, l = q.uniform(.75, 1.1), q.uniform(.75, 1.1); B.append((x - w, -5.1, z - l, x + w, h, z + l)); C.append((*c[q.choice((0, 1, 1, 2))], .02)); self.roof.append((x, h, z, q.randrange(2), q.random()))
        if self.form != 'globe': B.append((-.45, -5, -.45, .45, self.top - .38, .45)); C.append((*c[2], .1))
        self.boxes, self.cols = np.array(B, np.float32), np.array(C, np.float32)

    def at(self, tab, i): k = int(min(max(i, 0), len(tab) - 2)); return tab[k] + (tab[k + 1] - tab[k]) * (i - k)

    def beat(self, i):
        """0..1 through the beat at frame i, and which beat it is."""
        k = max(0, sum(1 for b in self.B if b <= i) - 1); a = self.B[k]; b = self.B[k + 1] if k + 1 < len(self.B) else a + (self.B[1] - self.B[0]); return min(1, (i - a) / max(1, b - a)), k

    def balls(self, i):
        a = self.at(self.turned, i); c, s = math.cos(a), math.sin(a); t = tone(self.phase, i / FPS); n = len(self.P); R = np.full(n, self.R, np.float32); M = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
        if self.change == 'size': R = self.R * (.80 + .30 * np.sin(t * 2 * math.pi)); C = rainbow(self.phase)
        else: C = rainbow(t)
        u, k = self.beat(i); lv = math.exp(-u * 4); hop = [(x, h + .30 + (2.3 if o == k % 2 else .0) * 4 * u * (1 - u) * (.6 + .5 * v), z) for x, h, z, o, v in self.roof]; m = len(hop); nb = len(self.body); dark = S.srgb(PALS[self.pal][2]); bd = (self.body[:, :3] @ M.T)
        p = np.concatenate([self.P @ M.T, bd, [[0, self.top, 0]], hop]); r = np.concatenate([R, self.body[:, 3], [.34 + .05 * lv], np.full(m, .30)]); col = np.concatenate([C * self.shade, np.tile(dark, (nb, 1)), [[1.0, 1.0, 1.0]], np.tile(S.srgb(PALS[self.pal][0][1]), (m, 1))])
        pat = np.zeros(len(p), np.int32); pat[n:n + nb] = 5; pat[n + nb] = 4; q = np.zeros((len(p), 4), np.float32); q[:, 0] = 1
        return S.a32(p), S.a32(r), S.a32(col), q, np.ascontiguousarray(pat)

    def cam(self, i):
        """Always on the white ball. Up and down and nearer, never round, except when it turns with the thing."""
        L = self.land; u = i / L; p = ease((i - L) / 26) * (1 - ease((i - self.free) / 22)); el = 1.16 + .16 * ease(u * 1.5) + .05 * math.sin(i * .03) - .46 * p; d = 15.6 - 1.6 * ease(i / self.cut[0]) + 1.4 * ease((i - self.cut[0]) / 30) - 1.5 * ease((i - self.cut[1]) / 26) + 1.5 * ease((i - self.cut[2]) / 26) + 3.0 * p; k = math.exp(-self.beat(i)[0] * 5) * .10
        a = self.at(self.cama, i) + math.pi / 2; d -= k; aim = np.array([0, self.top, 0]); at = aim + d * np.array([math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el)]); return S.look(at, aim, 48, W, H, 0, .53)

    def picture(self, i):
        P = PALS[self.pal]
        if self.shot is None: s = [S.srgb(x) for x in P[0]]; self.shot = S.Shot(W, H, 4); self.shot.set(((-.35, 1.25, .45), P[3], s[0], s[1], s[2], 0, 0, .006), self.boxes, self.cols, (0, -1, 0), 20, (-20, -8, -20), .42)
        o = S.develop(self.shot.draw(lambda u: self.cam(i + u * .4), lambda u: self.balls(i + u * .4), None, i), .62); c = self.cut; k = 'still' if i < c[0] else 'go' if i < c[1] else 'still2' if i < c[2] else 'again' if i < c[3] else 'proof' if i < self.free else 'end'; T = self.say.get(k)
        if not hasattr(self, '_s'): y = np.arange(H, dtype=np.float32); self._s = (1 - .30 / (1 + np.exp((y - 430) / 60)))[:, None, None]
        it = [(T, HEAD, 66, (255, 255, 255), W / 2, 330, 5)] if T else [('see?', HEAD, 100, (255, 255, 255), W / 2, 330, 5)]
        return self.type((o * self._s).astype(np.uint8), it, credit=(255, 255, 255), cy=1530)


if __name__ == '__main__': main(Video)
