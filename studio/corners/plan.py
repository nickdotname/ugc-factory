"""The wooden wheel of `corners`, worked out in beats (no Blender here): where it is, how it is turned, how many sides it has, what breaks off it.

A regular shape rolls without slipping at one turn every three beats, whatever its number of sides, so three sides land once a beat, six twice, twelve
four times and so on: the landings are the song's own subdivisions by geometry, not by keyframing. Every cut is a tangent to the same circle, which is how Archimedes went from a hexagon to 96 sides. Units: that circle's radius is 1; the brass wheel inside is IN. Beat 0 is the first landing in view."""
import math
import numpy as np

STAGES = ((4, 3), (10, 6), (16, 12), (22, 24))      # (beat the cutting starts, sides before it): one turn of cutting, one turn of rolling on the result
DROP, LOOP, PRE = 28, 40, -4                        # it is round; frame 0 comes round again; the wheel has been rolling since before frame 0
PITCH, ARCH, HALF = .32, 24, 1.45                   # one bar of the marimba, how many before its tubes repeat, half a bar's length
THICK, HOP, IN = .72, 1.05, .76                     # the wheel's width; how high it jumps when it is free; the radius of the brass wheel inside the wood


def cuts():
    """[(beat, the angle of the new side, sides before)]"""
    o = []
    for b0, n in STAGES:
        for j in range(n): b = b0 + 3.0 * j / n; o.append((b, (120 * b + 180.0 / n) % 360, n))
    return o


def faces(b):
    """The sides there are at beat b, as angles: side `a` lies on the ground when the wheel has turned by a."""
    return sorted([0.0, 120.0, 240.0] + [a for t, a, _ in cuts() if t <= b + 1e-6])


class Roll:
    """The first wheel from PRE to the drop as steps between landings, then a round wheel that is let go; the next triangle comes in behind it."""
    def __init__(self):
        L, phi, x, b = [], 120.0 * PRE, 0.0, float(PRE); self.land = L
        while b < DROP - 1e-6:
            f = np.array(faces(b)); d = (f - phi) % 360; d[d < 1e-6] += 360; d = float(d.min()); L.append((b, phi, x, d)); x += 2 * math.tan(math.radians(d / 2)); phi += d; b += d / 120
        self.x_drop, self.phi_drop = x, phi; k = [i for i, l in enumerate(L) if abs(l[0]) < 1e-6][0]; self.x0 = L[k][2]; self.t = np.array([l[0] for l in L])
        self.v1 = 5.0; P = PITCH * ARCH; raw = lambda: self._free(LOOP - 5.0) + 8.6 - self.x0; self.length = round(raw() / P) * P; self.v1 += (self.length - raw()) / (raw() - self._free(DROP) - 8.6 + self.x0) * 5.0
        for _ in range(40): self.v1 += (self.length - raw()) / 6.0
        self.fix = self.length + self.x0      # where triangle two stands at beat LOOP: a whole number of arches on

    def _free(self, b):
        """Along the ground after the drop: from the speed it had to three times that in two beats."""
        u = b - DROP; v0, v1 = 2 * math.pi / 3, self.v1
        return self.x_drop + (v0 * u + (v1 - v0) * u * u / 4 if u < 2 else 2 * v0 + (v1 - v0) + v1 * (u - 2))

    def step(self, b, i):
        b0, phi, x, d = self.land[i]; u = min(1, max(0, (b - b0) / (d / 120))); a = .62 * d / 120; g = u + a * math.sin(2 * math.pi * u) / (2 * math.pi); h = math.radians(d) / 2; psi = -h + 2 * h * g; r = 1 / math.cos(h)
        return x + math.tan(h) + r * math.sin(psi), r * math.cos(psi), phi + d * g

    def one(self, b):
        """(x, height of the middle, degrees turned) of the wheel that is cut round."""
        if b < DROP: return self.step(b, max(0, int(np.searchsorted(self.t, b + 1e-9)) - 1))
        x = self._free(b); u = b - DROP; z = (1 + (IN - 1) * min(1, u) + 4 * HOP * u * (1 - u) if u < 1 else IN + (4 * .16 * (u - 1) / .5 * (1 - (u - 1) / .5) if u < 1.5 else 0))
        return x, z, self.phi_drop + math.degrees(x - self.x_drop) / IN

    def two(self, b):
        """The next triangle: on beat LOOP it is exactly where the first one was on beat 0."""
        x, z, p = self.one(b - LOOP) if b - LOOP >= PRE else self._back(b - LOOP); return x + self.length, z, p

    def _back(self, b):
        k = math.ceil((PRE - b) / 1.0 - 1e-9); x, z, p = self.one(b + k); s = 2 * math.tan(math.radians(60)); return x - k * s, z, p - 120 * k

    def hits(self):
        """Every landing in the film: (beat, x of the middle, how hard 0..1, half the width of the side that lands)."""
        o = []
        for i, (b, _, x, d) in enumerate(self.land): o.append((b, x, (self.land[i - 1][3] if i else 120) / 120, math.tan(math.radians(d / 2))))
        o.append((DROP + 1, self._free(DROP + 1), 1.5, .2)); o.append((DROP + 1.5, self._free(DROP + 1.5), .5, .2)); s = 2 * math.tan(math.radians(60))
        for b in range(DROP + 4, LOOP + 1): o.append((float(b), self.fix - (LOOP - b) * s, 1.0, math.tan(math.radians(60))))
        return sorted(o)

    def camera(self, b):
        """What the camera follows: the wheel, smoothed; after the drop the wheel, then it lets it go and waits for the next."""
        g = np.linspace(-1.5, 1.5, 61); w = np.exp(-.5 * (g / .55) ** 2); w /= w.sum(); return float(sum(k * self._aim(b + q) for q, k in zip(g, w)))

    def _aim(self, b):
        if b < 0 and b < PRE: return self._back(b)[0]
        u = min(1, max(0, (b - (LOOP - 6.2)) / 5.2)); u = u * u * (3 - 2 * u); a = self.one(min(b, LOOP + 2))[0]; return a if u <= 0 else a * (1 - u) + self.two(b)[0] * u


def balls(R, spb, seed=3, per=5.2, hz=240):
    """Wooden balls lying on the bars. They hop when something lands near them, bounce, and some go over the edge. Periodic along the bars with the
    film's own length, so the last frame has them where the first did (nearly: the last frames cross over). -> (start x, y, z tracks at 60 Hz, radius, colour)"""
    g = np.random.default_rng(seed); L = R.length; lo = R.x0 - 9; n = int(per * (L + 26)); x = lo + g.random(n) * (L + 26); r = g.choice([.075, .095, .12, .15], n, p=[.3, .35, .25, .1]); side = g.choice([-1, 1], n, p=[.55, .45]); inner = THICK / 2 + r + .06
    y = side * (inner + g.random(n) * (HALF - .12 - inner)); col = g.integers(0, 5, n)
    order = np.argsort(x); x, y, r, col = x[order], y[order], r[order], col[order]
    for _ in range(60):                                                                       # nobody stands in anybody
        for k in range(1, 9):
            d = np.hypot(x[k:] - x[:-k], y[k:] - y[:-k]); m = d < r[k:] + r[:-k] + .015; ov = np.where(m, (r[k:] + r[:-k] + .02 - d) / 2, 0) / np.maximum(d, 1e-4); dx, dy = (x[k:] - x[:-k]) * ov, (y[k:] - y[:-k]) * ov; x[k:] += dx; x[:-k] -= dx; y[k:] += dy; y[:-k] -= dy
        s = np.sign(y); y = s * np.clip(np.abs(y), THICK / 2 + r + .05, HALF - .08)
    z = r.copy(); vx, vy, vz = np.zeros(n), np.zeros(n), np.zeros(n); G = 21.0; t0, t1 = PRE * spb, (LOOP + .5) * spb; N = int((t1 - t0) * hz); H = R.hits(); hi = 0; T = []; dt = 1 / hz
    for s in range(N):
        b = (t0 + s * dt) / spb
        if s % (hz // 60) == 0: T.append(np.stack([x, y, z], 1).astype(np.float32))
        while hi < len(H) and H[hi][0] <= b:
            _, hx, st, wd = H[hi]; hi += 1; d = np.maximum(0, np.abs(x - hx) - wd); on = z < r + .06; k = st ** .8 * np.exp(-d / .95) * (d < 4.2) * on * g.uniform(.55, 1.25, n); vz += 4.6 * k; vx += np.sign(x - hx) * .55 * k * g.uniform(.2, 1.6, n); vy += g.normal(0, .45, n) * k
        if DROP + 1 <= b < LOOP - 3.5:                                                        # the free wheel ploughs a wake
            X = R._free(b); d = np.abs(x - X); m = (d < .16) & (z < r + .05); vz[m] += g.uniform(3.4, 7.4, m.sum()); vy[m] += np.sign(y[m]) * g.uniform(.0, 1.5, m.sum()); vx[m] += g.uniform(.6, 3.0, m.sum())
        vz -= G * dt; x += vx * dt; y += vy * dt; z += vz * dt; on = np.abs(y) < HALF; hit = on & (z < r) & (z > -.1); z[hit] = r[hit]; q = hit & (vz < -.55); vz[q] *= -.42; vz[hit & ~q] = 0; vx[hit] *= .985; vy[hit] *= .985
        w = (np.abs(y) < THICK / 2 + r + .02) & (z < 2.2); vy[w] = np.sign(y[w]) * np.abs(vy[w]) * .6
    T = np.array(T); home = np.stack([T[0][:, 0], T[0][:, 1], r], 1); A = (home[:, 0] > R.x0 - 7) & (home[:, 0] < R.x0 + 12); keep = home[:, 0] < R.fix - 7; k = int((LOOP + PRE - PRE) * spb * 60)      # the end of the film has the balls of its beginning, a loop further on
    N2 = T[:, A].copy(); N2[k:] = T[:len(T) - k, A]; N2[:k] = T[0][None, A]; N2[..., 0] += L; return np.concatenate([T[:, keep], N2], 1), np.r_[r[keep], r[A]], np.r_[col[keep], col[A]], t0
