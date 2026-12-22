#!/usr/bin/env python3
"""A soap film in a wire ring, its colours the real interference of light in a film a few hundred nanometres thick
(digital.petri.dish, style `soapfilm`; an experiment, 2026-12-16).

    python studio/soapfilm_video.py SONG_DIR SEED OUT.mp4               (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/soapfilm_video.py SONG_DIR SEED SHEET.png --frames 0,90,200

The film hangs upright in a steel ring against a black studio. Its thickness (nm) lives on a grid and is carried by a
slow 2D flow (stable fluids: semi-Lagrangian advection and a pressure projection), and it drains: the film thins from
the top, faster where it is already thin, until the top turns into black film (thinner than ~30 nm reflects almost
nothing: the black is real). Thin film is lighter and rises in plumes from the thick bottom, as it does in a real film.
On the beats (knob `puff`: every kick, or every other beat) a breath of air swirls it. The colour of each point is
computed, not painted: the reflectance of a film of that thickness (n = 1.33) at every wavelength 380-730 nm, through
the CIE 1931 colour-matching functions (Wyman's fits) to sRGB. At the end the film pops: a hole opens at its thinnest
point and runs out to the ring in a fraction of a second, a rim of droplets at its edge; the last frames fade into
frame 0 (a fresh film).
Knobs: puff (kick, beat), drain (slow, fast), line (top 2 : none 1), opener (none, punch, sweep).
"""
import math, os, random, sys
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import knobs as K
import credit as _credit
import opener as _opener
import sandart_video as SA
from satisfy_video import S, FPS, dish_rim, noise, ease

STYLE = 'soapfilm'
NG = 270                  # the flow grid
NH = 540                  # the thickness grid
RF = 468.0                # the film's radius (px); the wire's centre line at RF + 7


def _cie(lam):
    """CIE 1931 2-degree colour-matching functions (Wyman, Sloan & Shirley 2013, the multi-lobe fit)."""
    def g(x, mu, s1, s2): return np.exp(-0.5 * ((x - mu) / np.where(x < mu, s1, s2)) ** 2)
    x = 1.056 * g(lam, 599.8, 37.9, 31.0) + 0.362 * g(lam, 442.0, 16.0, 26.7) - 0.065 * g(lam, 501.1, 20.4, 26.2)
    y = 0.821 * g(lam, 568.8, 46.9, 40.5) + 0.286 * g(lam, 530.9, 16.3, 31.1)
    z = 1.217 * g(lam, 437.0, 11.8, 36.0) + 0.681 * g(lam, 459.0, 26.0, 13.8)
    return x, y, z


def film_lut(dmax=1600, n=1.33):
    """RGB (linear sRGB, a white reflector = 1) of a soap film d nm thick, d = 0..dmax, seen in reflection at normal
    incidence: R = F sin^2(2 pi n d / lambda) / (1 - ...) with a thin-film Airy sum, F from the Fresnel coefficient."""
    lam = np.linspace(380, 730, 176)
    xb, yb, zb = _cie(lam)
    r = (n - 1) / (n + 1); F = 4 * r * r / (1 - r * r) ** 2
    d = np.arange(dmax + 1, dtype=np.float64)[:, None]
    s2 = np.sin(2 * np.pi * n * d / lam[None, :]) ** 2
    R = F * s2 / (1 + F * s2)
    X = (R * xb).sum(1); Y = (R * yb).sum(1); Z = (R * zb).sum(1)
    norm = yb.sum()
    X, Y, Z = X / norm, Y / norm, Z / norm
    rgb = np.stack([3.2406 * X - 1.5372 * Y - 0.4986 * Z, -0.9689 * X + 1.8758 * Y + 0.0415 * Z, 0.0557 * X - 0.2040 * Y + 1.0570 * Z], 1)
    return np.clip(rgb, 0, None).astype(np.float32)


class Film:
    def __init__(self, v, r):
        self.v = v; self.r = r; self.light = v.light
        K.drop('scene')                                                 # one scene: nothing to learn
        self.puff = K.pick('puff', ['kick', 'beat'], r, weights=[2, 1])
        self.drain = K.pick('drain', ['slow', 'fast'], r)
        spb = v.spb
        L = min(v.n / FPS, 16.5)
        k = int((L - 0.9) // (4 * spb))
        if k < 3: print('not rendered: too short'); sys.exit(3)
        self.t_pop = k * 4 * spb - 0.15                                 # the pop on a bar line
        self.T = self.t_pop + 0.9
        v.n = int(round(self.T * FPS))
        self.lut = film_lut()
        self.gain = 11.0                                                # the studio light the film reflects (it reflects ~4-15 %)
        g = (np.arange(NG) + 0.5) / NG * 2 - 1
        self.gx, self.gy = np.meshgrid(g, g)
        hh = (np.arange(NH) + 0.5) / NH * 2 - 1
        self.hx, self.hy = np.meshgrid(hh, hh)
        self.u = np.zeros((NG, NG), np.float32); self.w = np.zeros((NG, NG), np.float32)
        rng = np.random.default_rng(v.seed % 2 ** 31 + 9); self.rng = rng
        # the fresh film: thick at the bottom, thinner up the ring, with the swirls a film has from being drawn
        yb = (self.hy + 1) / 2
        self.h = (170 + 620 * yb ** 1.2 + 45 * noise(NH, 14, 61) + 18 * noise(NH, 5, 62)).astype(np.float32)
        self.disc = (np.hypot(self.hx, self.hy) < 1.0)
        self.fine = [noise(NH, 4.5, 70 + k) for k in range(3)]
        self.tau_top = 2.6 if self.drain == 'fast' else 4.5             # e-folding of the thinning at the top (s)
        # puffs: their times and places
        if self.puff == 'kick':
            ts = []; last = -9
            for kf in sorted(v.kicks):
                t = kf / FPS
                if t - last >= max(0.45, 2 * spb - 0.05) and t < self.t_pop - 0.5: ts.append(t); last = t
        else:
            ts = [f / FPS for f in v.beat_frames if f / FPS < self.t_pop - 0.5][::2]
        self.puffs = [(t, rng.uniform(-0.55, 0.55), rng.uniform(-0.45, 0.6), rng.uniform(0, 2 * np.pi), rng.choice([-1, 1])) for t in ts]
        self.sim_t = -1.6                                               # frame 0 already swirls
        self.dt = 1.0 / FPS
        yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
        self.X, self.Y = xx - S / 2 + 0.5, yy - S / 2 + 0.5
        self.rad = np.hypot(self.X, self.Y)
        self.mask = np.clip(RF - self.rad + 0.5, 0, 1).astype(np.float32)
        # the wire: a steel torus, lit like the satisfy tools
        dw = np.abs(self.rad - (RF + 7)); rw = 8.0
        self.wire_m = np.clip(rw - dw + 0.5, 0, 1).astype(np.float32)
        self.wire_h = (40 + np.sqrt(np.clip(rw * rw - dw * dw, 0, None))).astype(np.float32)
        # the studio light the film mirrors: a big softbox up left, falling off across the film
        self.env = (0.55 + 0.45 * np.exp(-(((self.X + 160) / 520) ** 2 + ((self.Y + 220) / 460) ** 2))).astype(np.float32)
        self.pop_at = None

    # --- the flow
    def _advect(self, f, n, dt, scale):
        """f carried by the flow (u, w in film radii a second, on the NG grid) for dt; f is n x n."""
        u = cv2.resize(self.u, (n, n)) if n != NG else self.u
        w = cv2.resize(self.w, (n, n)) if n != NG else self.w
        mx = (np.arange(n, dtype=np.float32)[None, :] - u * dt * n / 2).astype(np.float32)
        my = (np.arange(n, dtype=np.float32)[:, None] - w * dt * n / 2).astype(np.float32)
        return cv2.remap(f, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def _advect_sharp(self, f, n, dt):
        """MacCormack advection (forward, back, correct, clamped to the neighbours): the swirls stay sharp instead of
        blurring away a little every frame."""
        f1 = self._advect(f, n, dt, 1)
        f0 = self._advect(f1, n, -dt, 1)
        fn = f1 + 0.5 * (f - f0)
        k = np.ones((3, 3), np.uint8)
        return np.clip(fn, cv2.erode(f1, k), cv2.dilate(f1, k)).astype(np.float32)

    def _project(self, iters=24):
        hx = 2.0 / NG
        div = ((np.roll(self.u, -1, 1) - np.roll(self.u, 1, 1)) + (np.roll(self.w, -1, 0) - np.roll(self.w, 1, 0))) / (2 * hx)
        p = np.zeros_like(div)
        for _ in range(iters):
            p = (np.roll(p, 1, 0) + np.roll(p, -1, 0) + np.roll(p, 1, 1) + np.roll(p, -1, 1) - div * hx * hx) / 4
        self.u -= (np.roll(p, -1, 1) - np.roll(p, 1, 1)) / (2 * hx)
        self.w -= (np.roll(p, -1, 0) - np.roll(p, 1, 0)) / (2 * hx)

    def _step(self, t, dt):
        # buoyancy: thin film rises, thick sinks (relative to its surroundings)
        hs = cv2.resize(self.h, (NG, NG), interpolation=cv2.INTER_AREA)
        ref = cv2.GaussianBlur(hs, (0, 0), 18)
        self.w += np.clip(hs - ref, -150, 150) * 0.00035 * dt * 30
        for (tp, px, py, ang, sg) in self.puffs:
            a = t - tp
            if 0 <= a < 0.25:                                           # a breath: a swirl and a push, for a quarter second
                d2 = (self.gx - px) ** 2 + (self.gy - py) ** 2
                k = np.exp(-d2 / (2 * 0.2 ** 2)) * (1 - a / 0.25) * 7.0 * dt
                self.u += (-(self.gy - py) * sg * 5.0 + math.cos(ang) * 0.6) * k
                self.w += ((self.gx - px) * sg * 5.0 + math.sin(ang) * 0.6) * k
                if a < dt * 0.999:                                       # the breath ruffles the film: fine marbling where it lands
                    m = np.exp(-((self.hx - px) ** 2 + (self.hy - py) ** 2) / (2 * 0.28 ** 2))
                    self.h = (self.h + 45 * m * self.fine[int(tp * 7) % 3]).astype(np.float32)
        # the air and the film's own warmth keep it gently churning: a slowly turning curl-noise stir
        ph = t * 0.35
        sx = np.sin(2.3 * self.gy + 1.7 * np.sin(1.3 * self.gx + ph) + ph * 0.7)
        sy = np.sin(2.1 * self.gx + 1.9 * np.sin(1.1 * self.gy - ph) - ph * 0.5)
        fx = np.sin(7.1 * self.gy + 2.0 * np.sin(5.3 * self.gx - ph * 1.3) + ph)
        fy = np.sin(6.7 * self.gx + 2.0 * np.sin(5.9 * self.gy + ph * 1.1) - ph)
        self.u += (0.05 * sx + 0.035 * fx) * dt; self.w += (0.05 * sy + 0.035 * fy) * dt
        self.u *= 0.97; self.w *= 0.97
        out = np.hypot(self.gx, self.gy) > 0.985                        # the wire holds the film's edge still
        self.u[out] = 0; self.w[out] = 0
        self._project()
        self.u = self._advect(self.u, NG, dt, 1); self.w = self._advect(self.w, NG, dt, 1)
        self.h = self._advect_sharp(self.h, NH, dt)
        # what the grid's own interpolation smooths away each step, put back (an anti-diffusion clamped to the
        # neighbours): a real film keeps its fine marbling, the grid would melt it into soft bands in a few seconds
        k3 = np.ones((3, 3), np.uint8)
        sharp = self.h + 0.12 * (self.h - cv2.GaussianBlur(self.h, (0, 0), 1.6))
        self.h = np.clip(sharp, cv2.erode(self.h, k3), cv2.dilate(self.h, k3)).astype(np.float32)
        # drainage: faster at the top and where it is thin already; the black film is ~10-25 nm and stops there
        top = np.clip((0.2 - self.hy) / 1.2, 0, 1)
        rate = (top ** 1.5) / self.tau_top + 0.012
        self.h = np.maximum(self.h - (self.h - 12) * rate * dt, 12).astype(np.float32)

    def step_to(self, i):
        t1 = min(i / FPS, self.t_pop)
        while self.sim_t < t1 - 1e-6:
            self._step(self.sim_t, self.dt); self.sim_t += self.dt

    def picture(self, i):
        self.step_to(i)
        t = i / FPS
        h = cv2.resize(self.h, (S, S), interpolation=cv2.INTER_CUBIC)
        # a little fine swirl the grid is too coarse to hold
        hi = np.clip(h, 0, len(self.lut) - 1).astype(np.int32)
        col = self.lut[hi] * self.gain * self.env[..., None]
        film = self.mask.copy()
        rim = None
        if t >= self.t_pop:
            if self.pop_at is None:
                hb = cv2.GaussianBlur(h, (0, 0), 25) + 1e4 * (self.rad > RF - 60)
                y, x = np.unravel_index(np.argmin(hb), hb.shape); self.pop_at = (x - S / 2 + 0.5, y - S / 2 + 0.5)
            a = t - self.t_pop
            R = 2600 * a                                               # a soap film opens at metres a second: ~0.2 s to the ring
            dh = np.hypot(self.X - self.pop_at[0], self.Y - self.pop_at[1])
            film = film * np.clip((dh - R) / 2.0, 0, 1)
            rim = np.exp(-((dh - R - 4) / 5.0) ** 2) * self.mask * (R < 1400)
        out = col * film[..., None]
        if rim is not None:
            sp = (self.rng.random((S, S)) > 0.6).astype(np.float32)
            out += (rim * sp * 0.9)[..., None]
        # the wire, lit
        Hm = self.wire_h * self.wire_m
        alb = np.repeat((0.6 * self.wire_m)[..., None], 3, 2).astype(np.float32)
        wire = self.light.shade(Hm.astype(np.float32), alb, (0.3 * self.wire_m).astype(np.float32), self.wire_m, None)
        out = out * (1 - self.wire_m[..., None]) + wire * self.wire_m[..., None]
        return out.astype(np.float32)

    def plan(self):
        return dict(puff=self.puff, drain=self.drain, puffs=len(self.puffs), pop_at_s=round(self.t_pop, 3))


class Video(SA.Base):
    STYLE = STYLE
    SCENES, SCENE_ODDS = ['film'], [1]
    CLASSES = {'film': Film}

    def pick_palette(self, r): return None


_opener.attach(Video, STYLE, lambda v: dict(scene=v.scene_name))
_credit.attach(Video, STYLE)

if __name__ == '__main__':
    SA.main(Video)
