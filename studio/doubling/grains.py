"""Heaps of real grains, counted one by one (studio/doubling_video.py): a stream pours, the heap stands at the slope sand
stands at, and every grain that has landed has its own place in it.

A heap of n grains is a cone of n grains' volume, whatever n is, so a Heap gives each grain a place once and sorts the
places from the inside out: the first n of them ARE the heap of n. Only the outer layers are drawn (the rest are there,
under them). The eye is a real one and flies round them (sand.py): both heaps stand on one table, at one scale.
Lengths are in grains (one grain is 1 across)."""
import math
import numpy as np, numba as nb

SLOPE = 0.74                     # tan of the angle dry sand stands at (36 degrees)
ROOM = (math.pi / 6) / 0.6       # the room one grain takes: a ball, shaken down until the heap is 60 % full
SX, SY, SZ = (v / math.sqrt(.80 ** 2 + .10 ** 2 + .56 ** 2) for v in (-.80, -.10, .56))      # a low sun from the left: a lit slope and a dark one, like a dune


def radius(n):
    """The foot of a heap of n grains."""
    return (3 * ROOM * np.maximum(n, 0) / (math.pi * SLOPE)) ** (1 / 3)


class Heap:
    def __init__(self, n, seed):
        r = np.random.default_rng(seed); R = float(radius(n)) * 1.06 + 2; a = ROOM ** (1 / 3); parts = []
        for k in range(int(R * SLOPE / a) + 1):                                  # a loose grid, every grain shaken off its spot
            z = (k + .5) * a; lim = R - z / SLOPE + 1; m = int(lim / a) + 1; g = np.arange(-m, m + 1, dtype=np.float32) * a
            x, y = np.meshgrid(g + (k % 2) * a / 2, g + (k % 3) * a / 3); keep = x * x + y * y < lim * lim; x, y = x[keep], y[keep]
            j = r.uniform(-.42, .42, (3, len(x))).astype(np.float32); parts.append(np.stack([x + j[0], y + j[1], np.maximum(.5, z + j[2])]))
        p = np.concatenate(parts, 1); rad = np.hypot(p[0], p[1]); th = np.arctan2(p[1], p[0])
        s = (rad ** 1.1 + (p[2] / SLOPE) ** 1.1) ** (1 / 1.1)                      # which heap this place lies on the skin of (a slightly blunt top)
        f = r.uniform(0, 6.28, 5); s = s * (1 + rad / (rad + 60) * (.014 * np.sin(3 * th + f[0]) + .009 * np.sin(5 * th + f[1]) + .005 * np.sin(9 * th + f[2] + rad / 30)))
        k = np.argsort(s)[:n]; assert len(k) == n, (n, len(k))
        self.p = p[:, k].T.astype(np.float32).copy(); self.s = s[k].astype(np.float32).copy(); self.n = n
        self.rnd = r.random((n, 3), dtype=np.float32)

    def skin(self, n, deep=4.5):
        """The outer layers of the heap when n grains lie in it: their numbers."""
        return np.arange(int(np.searchsorted(self.s[:n], self.s[n - 1] - deep)), n) if n > 0 else np.zeros(0, np.int64)

    def top(self, n): return float(self.s[max(0, n - 1)]) * SLOPE


class Pour:
    """The steps of one heap: counts[k] grains lie there after step k; step k's grains start to land at frame at[k] and
    keep landing for last[k] frames, falling speed[k] a frame."""
    def __init__(self, heap, counts, at, last, speed, thick=.34):
        self.h, self.c, self.at, self.last = heap, counts, at, last; self.v = speed; self.thick = thick

    RUSH = 1.5                   # most of a step comes down at once, then it thins out

    def landed(self, i):
        """How many grains have touched the heap at frame i: the number on the screen."""
        k = int(np.searchsorted(self.at, i, 'right')) - 1
        if k < 0: return self.c[0]
        a, b = self.c[k], self.c[k + 1]; return int(a + math.ceil((b - a) * min(1.0, (i - self.at[k] + 1) / self.last[k]) ** (1 / self.RUSH)))

    def still(self, i, drift):
        """How many have stopped sliding."""
        n = self.c[0]
        for k in range(len(self.at)):
            if i >= self.at[k] + self.last[k] + drift: n = self.c[k + 1]
            elif i >= self.at[k] + drift: n = max(n, self.c[k] + int((self.c[k + 1] - self.c[k]) * ((i - drift - self.at[k]) / self.last[k]) ** (1 / self.RUSH)))
        return n

    def grains(self, i, sky, drift, deep=4.5):
        """(positions, numbers) of every grain to draw at frame i; sky: how high the picture reaches; drift: a grain's slide, in frames."""
        h = self.h; still = self.still(i, drift)
        out = [h.p[(s := h.skin(still, deep))]]; ids = [s]
        for k in range(len(self.at)):
            a, b = max(self.c[k], still), self.c[k + 1]
            if a >= b or i < self.at[k] - sky / self.v[k] - 1: continue
            m = b - self.c[k]; q = np.arange(a, b); tc = self.at[k] + ((q - self.c[k] + .5) / m) ** self.RUSH * self.last[k]; dt = (i - tc).astype(np.float32)
            v = self.v[k]; ok = -dt * v < sky; q, dt = q[ok], dt[ok]
            if not len(q): continue
            fat = max(.0, math.sqrt(m / (self.thick * v * self.last[k]) / math.pi)); fat = 0 if m == 1 else max(fat, .8)
            p = h.p[q]; s = h.s[q]; w = h.rnd[q]; r0 = fat * np.sqrt(-np.log(1 - .97 * w[:, 0])) * .8 * (1 + .25 * np.minimum(1, np.maximum(0, -dt) * v / sky)); a0 = 6.2832 * w[:, 1]; x0, y0 = r0 * np.cos(a0), r0 * np.sin(a0)
            hit = np.maximum(.5, SLOPE * (s - r0)); u = np.clip(dt / (drift * (.35 + .65 * w[:, 2])), 0, 1); e = 1 - (1 - u) ** 2
            x = x0 + (p[:, 0] - x0) * e; y = y0 + (p[:, 1] - y0) * e; hop = np.where(w[:, 1] * 7 % 1 < .14, 1.0, 0.0) * (.8 + .12 * np.hypot(p[:, 0] - x0, p[:, 1] - y0) * (.3 + w[:, 0])) * 4 * u * (1 - u)      # one in seven bounces down
            z = np.where(dt < 0, hit - dt * v, np.maximum(p[:, 2], SLOPE * (s - np.hypot(x, y)) + .3) + hop)
            z = np.where(u >= 1, p[:, 2], z); out.append(np.stack([x, y, z], 1)); ids.append(q)
        return np.concatenate(out).astype(np.float32), np.concatenate(ids)


@nb.njit(cache=False, fastmath=True)
def shade_map(P, S, M, k, half, o):
    """The sun's own view, twice: M[0] close round the point o[0], M[1] of the whole table. For each cell, how near the nearest grain is."""
    n = M.shape[1]; M[:] = -1e9; sx, sy, sz = SX, SY, SZ
    h = math.hypot(sx, sy); ax, ay = -sy / h, sx / h; bx, by, bz = -sz * sx / h, -sz * sy / h, h
    for j in range(2):
        for i in range(P.shape[0]):
            x, y, z = P[i, 0] - o[j, 0], P[i, 1] - o[j, 1], P[i, 2]; u = (x * ax + y * ay + half[j]) * k[j]; v = (x * bx + y * by + z * bz + half[j]) * k[j]
            r = .5 * S[i] * k[j]
            if u < -r or v < -r or u > n + r or v > n + r: continue
            d = x * sx + y * sy + z * sz; a0 = max(0, int(u - r)); a1 = min(n - 1, int(u + r)); b0 = max(0, int(v - r)); b1 = min(n - 1, int(v + r))
            for b in range(b0, b1 + 1):
                for a in range(a0, a1 + 1):
                    if r > 2 and (a - u) ** 2 + (b - v) ** 2 > r * r: continue
                    if d > M[j, b, a]: M[j, b, a] = d


@nb.njit(cache=False, fastmath=True)
def in_sun(x, y, z, M, k, half, o, bias):
    n = M.shape[1]; sx, sy, sz = SX, SY, SZ
    h = math.hypot(sx, sy); ax, ay = -sy / h, sx / h; bx, by, bz = -sz * sx / h, -sz * sy / h, h
    for m in range(2):
        p, q = x - o[m, 0], y - o[m, 1]; u = (p * ax + q * ay + half[m]) * k[m]; v = (p * bx + q * by + z * bz + half[m]) * k[m]
        if m == 0 and (u < 3 or v < 3 or u > n - 4 or v > n - 4): continue
        d = p * sx + q * sy + z * sz + bias + .6 / k[m]; s = 0.0
        for b in (-1, 0, 1):
            for a in (-1, 0, 1):
                i, j = int(v + b * .8), int(u + a * .8)
                if i < 0 or j < 0 or i >= n or j >= n or M[m, i, j] < d: s += 1
        return s / 9
    return 1.0


@nb.njit(cache=False, fastmath=True)
def splat(img, Z, P, C, S, e, f, r, u, foc, cx, cy, M, k, half, o, small):
    """Every grain a lit ball. P: places, C: its colour, S: its size (a grain is 1); e, f, r, u: the eye, and its ahead, right and up;
    small: no ball is drawn with a smaller radius than this many px; Z: the depth so far."""
    H, W = Z.shape; lx = SX * r[0] + SY * r[1] + SZ * r[2]; ly = SX * u[0] + SY * u[1] + SZ * u[2]; lz = -(SX * f[0] + SY * f[1] + SZ * f[2])
    hx, hy, hz = lx, ly, lz + 1; q = math.sqrt(hx * hx + hy * hy + hz * hz); hx /= q; hy /= q; hz /= q
    for i in range(P.shape[0]):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]; dx, dy, dz = x - e[0], y - e[1], z - e[2]; D = dx * f[0] + dy * f[1] + dz * f[2]
        if D < 3: continue
        X = cx + (dx * r[0] + dy * r[1] + dz * r[2]) / D * foc; Y = cy - (dx * u[0] + dy * u[1] + dz * u[2]) / D * foc; R = max(small, .58 * S[i] * foc / D)
        if X < -R or Y < -R or X > W + R or Y > H + R: continue
        a0, a1 = max(0, int(X - R)), min(W - 1, int(X + R) + 1); b0, b1 = max(0, int(Y - R)), min(H - 1, int(Y + R) + 1); sun = -1.0
        for b in range(b0, b1 + 1):
            ny = (Y - b) / R
            for a in range(a0, a1 + 1):
                nx = (a - X) / R; w = 1 - nx * nx - ny * ny
                if w <= 0: continue
                nz = math.sqrt(w); d = D - .5 * S[i] * nz
                if d >= Z[b, a]: continue
                if sun < 0: sun = in_sun(x, y, z, M, k, half, o, .5 * S[i] + .3)
                Z[b, a] = d; dif = max(0.0, nx * lx + ny * ly + nz * lz); up = .5 + .5 * (nx * r[2] + ny * u[2] - nz * f[2]); sp = max(0.0, nx * hx + ny * hy + nz * hz) ** 28
                g = .16 + .30 * up * (.5 + .5 * nz) + (1.25 * dif) * sun; s = .5 * sp * (.15 + .85 * sun)
                img[b, a, 0] = C[i, 0] * g + s; img[b, a, 1] = C[i, 1] * g + s; img[b, a, 2] = C[i, 2] * g + s


@nb.njit(cache=False, fastmath=True)
def floor_(img, Z, base, line, wall, e, f, r, u, foc, cx, cy, M, k, half, o, far, feet):
    """The table, ruled in squares of 10 and 100 grains, the heaps' shadows on it, the dark under each heap (feet: x, y, radius), and the
    room it runs away into (wall), `far` grains off."""
    H, W = Z.shape
    for b in range(H):
        for a in range(W):
            p, q = (a + .5 - cx) / foc, (cy - b - .5) / foc; dx, dy, dz = f[0] + p * r[0] + q * u[0], f[1] + p * r[1] + q * u[1], f[2] + p * r[2] + q * u[2]; h = min(1.0, max(0.0, dz * 1.1)); Z[b, a] = 1e9
            if dz > -1e-4:
                for c in range(3): img[b, a, c] = wall[c] * (1 - .30 * h)
                continue
            D = -e[2] / dz; x, y = e[0] + D * dx, e[1] + D * dy; foot = D / foc; ft = foot * math.sqrt(1 + (dx * dx + dy * dy) / (dz * dz)); s = in_sun(x, y, 0.0, M, k, half, o, .4); g = .55 + .45 * s; t = 0.0
            for big in range(2):
                c = 100.0 if big else 10.0; w = min(1.0, max(0.0, c / ft / 5 - 1))
                if w <= 0: continue
                v1, v2 = abs(x / c - math.floor(x / c + .5)) * c, abs(y / c - math.floor(y / c + .5)) * c; hw = .010 * c; t = max(t, w * max(0.0, 1 - max(0.0, min(v1, v2) - hw) / ft) * min(1.0, hw / ft + .5))
            t *= .5
            for i in range(feet.shape[0]):
                d = math.hypot(x - feet[i, 0], y - feet[i, 1]) - feet[i, 2]
                if d < 0: g *= .3
                elif d < 12: g *= 1 - .35 * math.exp(-d / 3)
            m = 1 - math.exp(-(D / far) ** 2)
            for c in range(3): v = (base[c] * (1 - t) + line[c] * t) * g; img[b, a, c] = v + (wall[c] - v) * m
            Z[b, a] = D
