"""Ink in milk. Drops fall in on the beat and bloom; the cloud draws itself together into a city; on the drop it stands, its windows lit; then it lets go.

Real: an incompressible fluid (velocity on a 270 x 480 grid, made divergence-free with a Fourier solve each step), the ink heavier than the milk,
carried at full picture size. The gathering is honest film trickery: the same fluid is run on a finished city until it is a cloud, and that is
played backwards, the way ink is unmixed on film. Nothing is painted in between."""
import math
import numpy as np, cv2
from PIL import Image, ImageDraw
from scipy import fft as F
from .base import *

GW, GH = 270, 480


class Fluid:
    """Velocity in cells a frame. Milk with ink in it: gravity on the ink, whirls from a seeded stir, and the solve that keeps it incompressible."""
    def __init__(self, seed, w, h):
        self.u = np.zeros((GH, GW), np.float32); self.v = self.u.copy(); self.g = np.random.default_rng(seed); self.yy, self.xx = np.mgrid[0:GH, 0:GW].astype(np.float32); self.w, self.h = w, h; self.Y, self.X = np.mgrid[0:h, 0:w].astype(np.float32)
        kx, ky = np.meshgrid(2 * np.pi * F.rfftfreq(GW), 2 * np.pi * F.fftfreq(2 * GH)); self.kx, self.ky = kx, ky; k2 = kx ** 2 + ky ** 2; self.ik2 = np.where(k2 > 0, 1 / np.maximum(k2, 1e-9), 0)
        self.stir = []
        for s in (34, 15, 7):
            for _ in range(2): n = cv2.GaussianBlur(self.g.standard_normal((GH + 120, GW + 120)).astype(np.float32), (0, 0), s); self.stir.append((n / n.std() * s, s))
    def force(self, d, grav, stir, t):
        r = cv2.resize(d, (GW, GH), interpolation=cv2.INTER_AREA); self.v += grav * r
        if stir:
            psi = 0
            for j, (n, s) in enumerate(self.stir): a = .5 + .5 * math.sin(t * (1.1 + .23 * j) + j * 2.1); ox, oy = int(60 + 50 * math.sin(t * .31 + j)), int(60 + 50 * math.cos(t * .27 + j * 1.7)); psi = psi + a * n[oy:oy + GH, ox:ox + GW] * (1.0 if s > 10 else 1.5)
            self.u += stir * np.gradient(psi, axis=0); self.v -= stir * np.gradient(psi, axis=1)
    def move(self, inks, visc=.35):
        bx, by = self.xx - self.u, self.yy - self.v; m = lambda a: cv2.remap(a, bx, by, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT); self.u, self.v = m(self.u) * .992, m(self.v) * .992
        a, b = np.concatenate([self.u, self.u[::-1]]), np.concatenate([self.v, -self.v[::-1]]); a, b = F.rfft2(a, workers=2), F.rfft2(b, workers=2); d = (self.kx * a + self.ky * b) * self.ik2; e = np.exp(-(self.kx ** 2 + self.ky ** 2) * visc * .5)
        self.u, self.v = [F.irfft2((x - k * d) * e, (2 * GH, GW), workers=2)[:GH].astype(np.float32) for x, k in ((a, self.kx), (b, self.ky))]
        s = self.w / GW; U, V = (cv2.resize(q, (self.w, self.h), interpolation=cv2.INTER_CUBIC) * s for q in (self.u, self.v)); hx, hy = self.X - U * .5, self.Y - V * .5
        U2, V2 = (cv2.remap(q, hx, hy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for q in (U, V)); return [np.clip(cv2.remap(k, self.X - U2, self.Y - V2, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0), 0, 3) for k in inks]


def city(w, h, r):
    """The skyline, drawn as one flat ink stencil: towers in three rows, a bridge, water tanks, aerials. Returns the body and the windows."""
    S = 2; im = Image.new('L', (W * S, H * S), 0); d = ImageDraw.Draw(im); wi = Image.new('L', (W * S, H * S), 0); e = ImageDraw.Draw(wi); base = 1400
    def rect(dr, x0, y0, x1, y1, c): dr.rectangle((x0 * S, y0 * S, x1 * S, y1 * S), fill=c)
    for row, (tone, lo, hi) in enumerate(((95, 330, 760), (165, 250, 640), (255, 130, 470))):
        x = -30 + r.randint(-20, 20)
        while x < W + 20:
            bw = r.randint(74, 150); mid = 1 - abs((x + bw / 2) / W - .5) * 1.1; bh = lo + (hi - lo) * r.random() * (.35 + .9 * mid); y = base - bh; k = r.randrange(5); rect(d, x, y, x + bw, base, tone)
            if k == 0: rect(d, x + bw * .2, y - 40, x + bw * .8, y, tone); rect(d, x + bw * .36, y - 84, x + bw * .64, y - 40, tone); rect(d, x + bw / 2 - 3, y - 190, x + bw / 2 + 3, y - 84, tone)
            elif k == 1: d.polygon([(x * S, y * S), ((x + bw / 2) * S, (y - 95) * S), ((x + bw) * S, y * S)], fill=tone)
            elif k == 2:
                cx = x + bw * .55; rect(d, cx - 20, y - 26, cx - 15, y, tone); rect(d, cx + 15, y - 26, cx + 20, y, tone); rect(d, cx - 24, y - 70, cx + 24, y - 24, tone); d.polygon([((cx - 28) * S, (y - 70) * S), (cx * S, (y - 96) * S), ((cx + 28) * S, (y - 70) * S)], fill=tone)
            elif k == 3: d.pieslice((x * S, (y - bw / 2) * S, (x + bw) * S, (y + bw / 2) * S), 180, 360, fill=tone)
            if row:
                for yy in np.arange(y + 18, base - 22, 30):
                    for xx in np.arange(x + 12, x + bw - 20, 24):
                        if r.random() < (.62 if row == 2 else .45): rect(d, xx, yy, xx + 12, yy + 16, 20); rect(e, xx, yy, xx + 12, yy + 16, r.randint(60, 255))
            x += bw + r.choice((0, 0, 4, 14))
    rect(d, 0, base - 6, W, base + 26, 255)
    f = lambda q: np.asarray(q.resize((w, h), Image.BOX), np.float32) / 255; return f(im), f(wi)


class Ink(World):
    SAY = ('a few drops of ink\nin a glass of milk', 'it was all\nin there'); INK = ('#1b1512', '#fffaf0')
    PALS = {'vermilion': ('#17130f', '#e2340f', '#f6efe0'), 'leaf': ('#0f2a20', '#ef7d12', '#f4f1df'), 'tea': ('#33180a', '#c9280f', '#f5ead6')}
    def plan(self, r):
        import random
        self.pal = self.v.knob('ink', sorted(self.PALS)); w, h = self.size; self.w, self.h = w, h; q = random.Random(self.v.seed); self.body, self.win = city(w, h, q); L = self.v.land; self.sun = (q.choice((.30, .70)), .335)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); self.disc = 1 / (1 + np.exp(np.clip((np.hypot(xx - self.sun[0] * w, yy - self.sun[1] * h) - .115 * w) / (.0035 * w), -40, 40))); self.disc *= 1 - np.clip(self.body, 0, 1)
        self.f = Fluid(self.v.seed + 1, w, h); self.a, self.b = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32); self.meet = int(L * .52); self.stand = L - 3; self.back = self.tape(self.stand - self.meet + 26); self.g2 = None
        B = self.v.B; self.drops = [(max(0, B[k * 2]), x, z) for k, (x, z) in enumerate(((.44, 0), (.66, 1), (.27, 0), (.55, 0), (.78, 0), (.18, 1))) if B[k * 2] < self.meet - 6]; self.off = B[min(len(B) - 1, next((k for k, x in enumerate(B) if x >= L), 0) + 6)]
    def tape(self, n):
        """The city, let go: the frames that will be shown backwards. Kept as JPEG, ink up to 3 thick."""
        f = Fluid(self.v.seed + 9, self.w, self.h); a, b = self.body * 1.0, self.disc * 1.0; out = []
        for k in range(n):
            out.append([cv2.imencode('.jpg', np.clip(x * 85, 0, 255).astype(np.uint8), [1, 96])[1] for x in (a, b)]); u = k / n; f.force(a + b * .8, -.10 * ease(u * 3), .010 * ease(u * 2.4), k / FPS); a, b = f.move([a, b])
        return out
    def dab(self, d, x, y, r, amt):
        yy, xx = np.ogrid[0:self.h, 0:self.w]; g = 1 / (1 + np.exp(np.clip((np.hypot(xx - x * self.w, (yy - y * self.h) * .9) - r * self.w) / (.006 * self.w), -40, 40))); np.maximum(d, (g * amt).astype(np.float32), out=d)
    def step(self, i):
        t = i / FPS; k = float(self.v.kick[min(i, len(self.v.kick) - 1)])
        if i < self.meet + 26:
            for n, (z, x, kind) in enumerate(self.drops):
                if z <= i < z + 5:
                    d = (self.a, self.b)[kind]; self.dab(d, x + .01 * math.sin(i), .02 + .028 * (i - z), .050 if n else .085, 1.7); cx, cy = int(x * GW), int((.03 + .03 * (i - z)) * GH); self.f.v[max(0, cy - 12):cy + 8, max(0, cx - 11):cx + 11] += 1.9
            if i == 0:                                              # the first drop is already in the milk, mushrooming, on frame 0
                self.dab(self.a, .44, .30, .16, 1.5); self.f.v[int(.2 * GH):int(.36 * GH), int(.30 * GW):int(.58 * GW)] += 3.4
                for _ in range(16): self.f.force(self.a + self.b, .09, .004, _ / FPS); self.dab(self.a, .44, .10, .035, 1.3); self.f.v[int(.05 * GH):int(.14 * GH), int(.40 * GW):int(.48 * GW)] += .6; self.a, self.b = self.f.move([self.a, self.b])
            self.f.force(self.a + self.b, .075, .0045 + .004 * k, t); self.a, self.b = self.f.move([self.a, self.b])
        if i >= self.off:
            if self.g2 is None: self.g2 = Fluid(self.v.seed + 33, self.w, self.h); self.p, self.r, self.p2 = (x * 1.0 for x in getattr(self, 'kept', (self.body, self.disc, self.win)))
            u = (i - self.off) / 30; self.g2.force(self.p + self.r, .11 * ease(u), .008 * ease(u) + .004 * k, t); self.p, self.r, self.p2 = self.g2.move([self.p, self.r, self.p2])
    def play(self, k): return [cv2.imdecode(x, 0).astype(np.float32) / 85 for x in self.back[min(max(k, 0), len(self.back) - 1)]]
    def picture(self, i):
        while self.done < i: self.done += 1; self.step(self.done)
        t = i / FPS; lit = 0.
        if i >= self.off: a, b, l = self.p, self.r, self.p2; lit = 1.
        elif i >= self.stand: a, b, l = self.body, self.disc, self.win; lit = 1.
        else:
            a, b = self.a, self.b; l = 0.
            if i >= self.meet: m = ease((i - self.meet) / 26); x, y = self.play(self.stand - i); a = a * (1 - ease((i - self.meet - 4) / 22)) + x * m; b = b * (1 - ease((i - self.meet - 4) / 22)) + y * m
        if self.v.land - 2 <= i < self.off:                       # liquid still: it sways on the beat, tallest most, and lies mirrored in the milk under it
            y0 = 1412 / H * self.h; d = (i - self.v.land) / FPS; bt = self.beat(t); am = 15 * self.w / W * ease((d + .07) / .5); yy = np.arange(self.h, dtype=np.float32)[:, None]; xx = np.arange(self.w, dtype=np.float32)[None]; tall = np.clip((y0 - yy) / (.45 * self.h), 0, 1.3)
            sway = am * tall ** 1.3 * (np.sin(bt * math.pi + xx / self.w * 5) + .5 * np.sin(bt * math.pi / 2 + xx / self.w * 11)); hop = am * .9 * self.pulse(t, 4) * tall * np.sin(xx / self.w * 19 + bt * math.pi); below = yy > y0; z = yy - y0; rp = am * (.35 + z / (.10 * self.h)) * np.sin(z / (.012 * self.h) - t * 7) * .9
            MX = np.where(below, xx + rp, xx + sway).astype(np.float32); MY = np.where(below, y0 - z * 1.35, yy + hop).astype(np.float32); f = np.where(below, .52 * ease((d + .07) / .8) * np.clip(1 - z / (.27 * self.h), 0, 1), 1.).astype(np.float32)
            a, b, l = (cv2.remap(np.asarray(k, np.float32), MX, MY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT) * f for k in (a, b, l)); self.kept = (a, b, l)
        w = self.w; q = w / 540; sm = cv2.resize(a + b, (w // 4, self.h // 4), interpolation=cv2.INTER_AREA); up = lambda x: cv2.resize(x, (w, self.h), interpolation=cv2.INTER_CUBIC)
        # milk: light goes in and comes out a little way off, so ink shades the milk around it, and shows its thickness as light and dark sides
        soft = up(cv2.GaussianBlur(sm, (0, 0), 4 * q)); wide = up(cv2.GaussianBlur(np.roll(sm, (int(5 * q), int(3 * q)), (0, 1)), (0, 0), 11 * q)); d = cv2.GaussianBlur(a + b, (0, 0), 1.6 * q); gx = cv2.Sobel(d, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(d, cv2.CV_32F, 0, 1, ksize=3); side = np.clip(-(gx * -.5 + gy * -.8) * .30 * q, -.35, .35)
        c = [np.array(lin(x), np.float32) for x in self.PALS[self.pal]]; A = lambda x, col, s: np.exp(-x[..., None] * s * (1 - col) ** 1.0 * np.maximum(-np.log(np.maximum(col, .004)), .02)); yy = np.linspace(0, 1, self.h, dtype=np.float32)[:, None, None]
        milk = c[2] * (1.06 - .16 * np.abs(yy - .42)); o = milk * A(a * .86 + soft * .10, c[0], .95) * A(b * .95, c[1], 1.05); o *= (1 - .16 * np.clip(wide, 0, 1.4))[..., None]; o += (side * np.clip(d * 1.4, 0, 1))[..., None] * np.array([.50, .42, .36], np.float32)
        if lit:
            p = self.pulse(t, 3.2); on = np.clip(l * 1.5 - .35 * (1 - p), 0, 1) * ease((i - self.stand + 1) / 6); o = o * (1 - on[..., None]) + on[..., None] * np.array([1.0, .50, .08], np.float32) * (.95 + .4 * p)
            g = up(cv2.GaussianBlur(cv2.resize(on, (w // 4, self.h // 4), interpolation=cv2.INTER_AREA), (0, 0), 4 * q)); o += g[..., None] * np.array([.42, .16, .02], np.float32) * p
        o = np.clip(o, 0, 1.2); o = np.clip(o, 0, 1) ** (1 / 2.2) * 255; z = 1 + .05 * math.sin(math.pi * i / self.v.n) + .025 * self.pulse(t, 6) * (i >= self.v.land)
        M = cv2.getRotationMatrix2D((self.w / 2, self.h * .5), 0, z * W / self.w); M[0, 2] += W / 2 - self.w / 2; M[1, 2] += H / 2 - self.h / 2; return cv2.warpAffine(o.astype(np.float32), M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
