"""Fireworks as physics: a shell goes up, opens on its frame, and its stars slow in the air, fall and burn out (countdown.py).
A `sign` is a shell whose stars stop where a number's strokes are, hold there, glitter, and then let go."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FPS, RISE, G = 30.0, .62, .30
FONT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'fonts', 'DejaVuSansMono-Bold.ttf')


def hits(kick, snare):
    """The frames where a drum lands (its envelope jumps), at least a fifth of a second apart: [(frame, how big)]."""
    out = []
    for i in range(1, len(kick)):
        k, s = kick[i] - kick[i - 1] > .25, snare[i] - snare[i - 1] > .25
        if (k or s) and (not out or i - out[-1][0] >= 6): out.append((i, .75 if k else .45))
    return out


def strokes(text, n, r):
    """n points along the strokes of `text`, centred, as wide as the picture allows."""
    f = ImageFont.truetype(FONT, 200); im = Image.new('L', (int(f.getlength(text)) + 40, 260)); ImageDraw.Draw(im).text((20, 130), text, font=f, fill=255, anchor='lm')
    a = np.asarray(im) > 128; y, x = np.nonzero(a); w, h = x.max() - x.min(), y.max() - y.min()
    # spread evenly: keep the point furthest from those already kept, from a random handful
    p = np.stack([(x - x.min() - w / 2) / h, (h / 2 - (y - y.min())) / h], 1).astype(np.float32); p = p[r.permutation(len(p))[:3500]]
    keep = [0]; d = ((p - p[0]) ** 2).sum(1)
    for _ in range(n - 1): k = int(d.argmax()); keep.append(k); d = np.minimum(d, ((p - p[k]) ** 2).sum(1))
    return p[keep], w / h


class Shell:
    def rocket(self, t):
        """On the way up: a head and a short tail."""
        u = np.clip((t - self.t0 + RISE - np.arange(7) * .022) / RISE, 0, 1); e = 1 - (1 - u) ** 2
        x = self.x + .05 * (1 - e) * self.lean + .004 * np.sin(u * 40); y = -.45 + (self.y + .45) * e
        return x, y, np.float32([1.3, .85, .4])[None] * (1 - np.arange(7) / 7)[:, None]

    def glow(self, t):
        a = t - self.t0
        return 0.0 if a < 0 or a > 3 else float(self.big * np.exp(-a * self.dim) * min(1, a * 20 + .4))


class ball(Shell):
    def __init__(self, x, y, f, big, tone, r):
        self.x, self.y, self.t0, self.big, self.tone, self.dim, self.size = x, y, f / FPS, big, tone, 2.4, 1
        self.lean = r.uniform(-1, 1); n = int(150 * big + 40); a = r.uniform(0, 2 * np.pi, n); z = r.uniform(-1, 1, n)
        v = .95 * big * np.sqrt(1 - z * z) * r.uniform(.9, 1.06, n); self.vx, self.vy, self.k, self.life = v * np.cos(a), v * np.sin(a), r.random(n), .9 + .9 * big

    def sparks(self, t):
        a = t - self.t0
        if a < -RISE or a > self.life: return np.zeros(0), np.zeros(0), np.zeros((0, 3), np.float32)
        if a < 0: return self.rocket(t)
        X, Y, C = [], [], []; burn = (1 - a / self.life) ** 1.1
        for j in range(8):                      # where each star was a moment ago, fainter: its trail
            q = max(0.0, a - .024 * j * (1 + a)); s = (1 - np.exp(-2.6 * q)) / 2.6
            X.append(self.x + self.vx * s); Y.append(self.y + self.vy * s - G * .5 * q * q)
            on = burn * (1 - j / 8.5) * (np.where(self.k < .5, .5 + .5 * np.sin(t * 60 + self.k * 90), 1) if a > .7 else 1)
            head = np.exp(-5 * a) if j < 3 else 0; C.append((self.tone * 1.35 * (1 - head) + 2 * head) * np.broadcast_to(np.asarray(on, np.float32), self.vx.shape)[:, None])
        o = slice(None, None, -1); return np.concatenate(X[o]), np.concatenate(Y[o]), np.concatenate(C[o])


class sign(Shell):
    def __init__(self, text, f, tone, r, hold):
        self.t0, self.big, self.tone, self.dim, self.size, self.lean = f / FPS, 1.0, tone, .75, 2, 0
        self.year = len(text) > 1; n = 900 if self.year else 420; p, wide = strokes(text, n, r); tall = min(.86, 1.72 / wide)
        self.x, self.y, self.p, self.k = 0.0, .24 if not self.year else .22, p * tall, r.random(n); self.hold = hold
        self.halo = ball(0.0, self.y, f, 1.0, tone, r); self.halo.life = .95; v = np.hypot(self.halo.vx, self.halo.vy); self.halo.vx *= 2.6 / v; self.halo.vy *= 2.3 / v      # a ring that outruns the number

    def sparks(self, t):
        a = t - self.t0
        if a < -RISE: return np.zeros(0), np.zeros(0), np.zeros((0, 3), np.float32)
        if a < 0: return self.rocket(t)
        X, Y, C = [], [], []; go = max(0.0, a - self.hold); fade = np.clip(1 - go / .8, 0, 1)
        for j in range(5):
            q = max(0.0, a - .03 * j); s = 1 - np.exp(-9 * q); fall = np.maximum(0, q - self.hold - .25 * self.k); wob = .004 * np.sin(t * 9 + self.k * 40)
            X.append(self.x + self.p[:, 0] * s + wob); Y.append(self.y + self.p[:, 1] * s - .62 * fall * fall - .01 * q)
            tw = 1.15 + .45 * np.sin(t * 24 + self.k * 80); head = np.exp(-4 * a); C.append((self.tone * (1 - head) + 2 * head) * (fade * tw * (1 - j / 5.5)).astype(np.float32)[:, None])
        x, y, c = self.halo.sparks(t); o = slice(None, None, -1)
        return np.concatenate([x] + X[o]), np.concatenate([y] + Y[o]), np.concatenate([c] + C[o])
