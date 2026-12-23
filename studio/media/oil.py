"""A 1967 liquid light show: two dyed oils squeezed between clock glasses over a projector lamp, in orange, moss and cream.

Real: each oil is a phase field (Cahn and Hilliard's equation) carried by Darcy flow, which is what a thin layer between two plates does; the
surface tension that rounds the drops is the one that moves them. The hand on the glass presses on the beat. The idea: on the drop the oils pull
together into an eye, and it looks at you, looks round and blinks. The eye is a gentle force towards a shape, on top of the same equations."""
import math
import numpy as np, cv2
from scipy import fft as F
from .base import *

GW, GH = 252, 448


class Oil(World):
    SHADER = 'oil.glsl'; SAY = ('it\'s only\noil and water', 'it saw you\nfirst'); INK = ('#fff6df', '#3a1c06')
    PALS = {'sunday': ('#f5800f', '#8c9630', '#fff0cf', '#f9cf87'), 'marmalade': ('#f4781a', '#7d8a2c', '#fff3d9', '#f7c66f'), 'pea': ('#fb9a1c', '#9aa33a', '#fdf3d4', '#f6d9a0')}
    def plan(self, r):
        self.pal = self.v.knob('dye', sorted(self.PALS)); g = np.random.default_rng(self.v.seed); self.g = g
        kx = 2 * np.pi * F.rfftfreq(GW); ky = 2 * np.pi * F.fftfreq(GH); self.kx, self.ky = np.meshgrid(kx, ky); self.k2 = self.kx ** 2 + self.ky ** 2; self.ik2 = np.where(self.k2 > 0, 1 / np.maximum(self.k2, 1e-9), 0)
        self.yy, self.xx = np.mgrid[0:GH, 0:GW].astype(np.float32); self.px = (self.xx + .5) / GW * 2 - 1; self.py = -((self.yy + .5) / GH * 2 - 1) * H / W
        def blobs(n, a, b):
            f = np.zeros((GH, GW), np.float32)
            for _ in range(n): x, y, s = g.uniform(-1.1, 1.1), g.uniform(-1.9, 1.9), g.uniform(a, b); f = np.maximum(f, 1 / (1 + np.exp(np.clip((np.hypot(self.px - x, (self.py - y) * g.uniform(.8, 1.2)) - s) * 40, -40, 40))))
            return f
        self.a, self.c = blobs(13, .10, .42), blobs(11, .12, .48); self.c *= 1 - .8 * self.a; self.h = cv2.GaussianBlur(g.random((GH, GW)).astype(np.float32), (0, 0), 14); self.h = (self.h - self.h.mean()) / self.h.std() * .22 + .5
        self.eye = 0.; self.open = 1.; self.lookat = np.zeros(2); self.blinks = [self.v.land + int(x * (self.v.B[1] - self.v.B[0])) for x in (3, 5.0, 8)]
    def ch(self, c, other, u, v, force, dt):
        """One step: advected, unmixing, repelled by the other oil, pulled towards the eye if there is one."""
        mu = 4 * c * (c - .5) * (c - 1) * 2.2 + 1.3 * other * c; x = F.rfft2(c, workers=2); m = F.rfft2(mu, workers=2); M, eps = 1.6, 1.9
        x = (x - dt * M * self.k2 * (m - 3 * x)) / (1 + dt * M * (eps * self.k2 ** 2 + 3 * self.k2))
        c = F.irfft2(x, (GH, GW), workers=2).astype(np.float32); c = cv2.remap(c, self.xx - u * dt, self.yy - v * dt, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        return np.clip(c + force * dt, -.05, 1.05), mu
    def step(self, i):
        if i == 0: self.tex(); return
        t = i / FPS; d = t - self.v.land / FPS; k = float(self.v.kick[min(i, len(self.v.kick) - 1)]); p = self.pulse(t, 4.); b = self.beat(t)
        self.eye = ease((d + .45) / .7) * (1 - ease((i - (self.v.n - 34)) / 26)); hold = ease((d + .75) / .6) * (1 - ease((i - (self.v.n - 40)) / 14))
        q = max(0., b - self.beat(self.v.land / FPS)); looks = [(0, .0), (.24, .04), (.24, .04), (-.25, -.03), (-.25, -.03), (0, .10), (0, 0), (.0, .0), (.16, -.08), (0, 0), (0, 0), (0, 0)]; j = min(int(q), len(looks) - 1)
        self.lookat += (np.array(looks[j]) - self.lookat) * .34; lid = 1.0
        for z in self.blinks: lid = min(lid, 1 - ease(1 - abs(i - z) / 5.)); 
        self.open = ease((lid - .35) / .5)
        X, Y = self.px - self.lookat[0], self.py - self.lookat[1]; R = np.hypot(X, Y); S = lambda e, w=.03: 1 / (1 + np.exp(np.clip(e / w, -40, 40)))
        # the eye, y up: the lids are two arcs, the moss is everything outside them
        w = np.clip(1 - (self.px / .93) ** 2, 0, 1); up, dn = .60 * w ** .75 * lid - .05 * (1 - lid), -.46 * w ** .85 * lid - .05 * (1 - lid); inside = np.minimum(S(self.py - up), S(dn - self.py)); pup = .15 + .055 * p + .03 * math.sin(t)
        ta = S(R - .43) * inside; tc = np.maximum(1 - inside, S(R - pup) * inside)
        brow = S(np.abs(self.py - (.98 - .55 * self.px ** 2)) - .075) * S(np.abs(self.px) - .8, .03); ring = S(np.abs(np.hypot(self.px, self.py * .9) - 1.18) - .06); ta = np.maximum(ta, np.maximum(brow, ring * .95)); tc = tc * (1 - np.maximum(brow, ring))
        for z in range(3):
            dt = 1 / 3.; G = 0
            # the hand: the glass rocks and is pressed on the beat. A stream function, so nothing is made or lost
            sq = (1 - .8 * hold) * (.8 + 3.6 * p); psi = sq * (26 * np.sin(self.px * 2.1 + .8 * math.sin(t * .9) + 1) * np.sin(self.py * 1.6 + t * .55) + 11 * np.sin(self.px * 4.3 - t * .8) * np.sin(self.py * 3.7 + 1.3 * math.cos(t * .7)))
            u = np.gradient(psi, axis=0); v = -np.gradient(psi, axis=1)
            fx = self.last[0] if hasattr(self, 'last') else None
            if fx is not None: u, v = u + fx, v + self.last[1]
            self.a, m1 = self.ch(self.a, self.c, u, v, hold * (.20 + .5 * (lid < .98)) * (ta - self.a), dt); self.c, m2 = self.ch(self.c, self.a, u, v, hold * (.20 + .5 * (lid < .98)) * (tc - self.c), dt)
            # Darcy: velocity = the divergence-free part of the surface tension's pull
            gx = m1 * np.gradient(self.a, axis=1) + m2 * np.gradient(self.c, axis=1); gy = m1 * np.gradient(self.a, axis=0) + m2 * np.gradient(self.c, axis=0); a, b_ = F.rfft2(gx), F.rfft2(gy); dv = (self.kx * a + self.ky * b_) * self.ik2
            s = np.exp(-self.k2 * 3); self.last = [np.clip(F.irfft2((q_ - k_ * dv) * s, (GH, GW)).astype(np.float32) * 46, -3, 3) for q_, k_ in ((a, self.kx), (b_, self.ky))]
            us, vs = (cv2.GaussianBlur(q_, (0, 0), 3) for q_ in (np.float32(u), np.float32(v))); self.h = cv2.remap(self.h, self.xx - us * dt, self.yy - vs * dt, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        self.tex()
    def tex(self): self.up = dict(uA=self.a.astype(np.float32), uC=self.c.astype(np.float32), uH=self.h)
    def look(self, t):
        P = self.PALS[self.pal]; return dict(self.up, uCell=(1 / GW, 1 / GH), uP1=lin(P[0]), uP2=lin(P[1]), uP3=lin(P[2]), uP4=lin(P[3]), uEye=float(self.eye * self.open), uLook=tuple(self.lookat), uRo=(0, 0, 0), uAt=(0, 0, 1), uF=1.)
