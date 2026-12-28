"""More of the painter's own paint: pieces of the scan one to three strokes wide are lifted off, turned and bent to run the way the new place
runs, and laid down with ragged ends in the colour wanted there. The canvas, the ridges and the bristles are the real ones."""
import numpy as np, cv2


def tensor(img, s):
    """Which way the paint runs, as cos and sin of the double angle times how sure we are (0..1)."""
    g = cv2.cvtColor(np.clip(img, 0, 255).astype('u1'), cv2.COLOR_BGR2GRAY).astype('f4'); g = cv2.GaussianBlur(g, (0, 0), 1.2); gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1); b = lambda a: cv2.GaussianBlur(a, (0, 0), s); xx, yy, xy = b(gx * gx), b(gy * gy), b(gx * gy)
    n = xx + yy + 20; return -(xx - yy) / n, -2 * xy / n


def noise(h, w, s, r):
    """Smooth noise, -1..1 or so, s pixels coarse."""
    a = r.normal(0, 1, (int(h / s) + 4, int(w / s) + 4)).astype('f4'); return cv2.resize(a, (w, h), interpolation=cv2.INTER_CUBIC) * .8


def look(a, x, y):
    """a at the places x, y (cells of a, whole numbers = the middle of a cell)."""
    n = len(x); m = -(-n // 4096) * 4096; g = lambda v: np.float32(np.pad(v, (0, m - n))).reshape(-1, 4096); o = cv2.remap(a, g(x), g(y), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); return o.reshape((m,) + a.shape[2:])[:n]


class Lift:
    def __init__(self, img, px):
        self.img, self.px = img.astype('f4'), px; self.c, self.s = tensor(img, 3.2 * px); self.low = cv2.GaussianBlur(self.img, (0, 0), 5 * px); r = np.random.RandomState(3); self.masks = []
        for _ in range(36):                                  # ragged ends, bristle by bristle; a, b run -1..1 along and across
            m, n = 24, 96; a = np.linspace(-1, 1, n)[None]; e = cv2.GaussianBlur(r.normal(0, 1, (m, 2)).astype('f4'), (1, 0), sigmaX=.01, sigmaY=1.1); lo, hi = -.80 + .22 * e[:, :1], .80 + .22 * e[:, 1:]; q = np.clip((a - lo) * 9, 0, 1) * np.clip((hi - a) * 9, 0, 1); b = np.linspace(-1, 1, m)[:, None]; side = .84 + .10 * np.interp(a[0], np.linspace(-1, 1, 7), r.normal(0, 1, 7))[None]; self.masks.append((q * np.clip((side - np.abs(b)) * 7, 0, 1)).astype('f4'))

    def pool(self, ok, l, w, n=5000, seed=1, sure=.42):
        """Places in `ok` where a piece l x w (picture points) can be lifted whole: x, y, angle, colour."""
        r = np.random.RandomState(seed); px = self.px; k = cv2.erode(np.pad(ok, 1).astype('u1'), np.ones((max(3, int(w * px * .8)) | 1,) * 2, 'u1'))[1:-1, 1:-1]; ys, xs = np.nonzero(k); H, W = ok.shape
        if len(xs) < 50: return None
        i = r.randint(0, len(xs), n * 5); x, y = xs[i], ys[i]; c, s = self.c[y, x], self.s[y, x]; t = .5 * np.arctan2(s, c); good = np.hypot(c, s) > sure
        for f in (-.45, .45): u, v = np.int32(x + np.cos(t) * f * l * px), np.int32(y + np.sin(t) * f * l * px); good &= (u >= 0) & (v >= 0) & (u < W) & (v < H); good &= k[np.clip(v, 0, H - 1), np.clip(u, 0, W - 1)] > 0
        x, y, t = [a[good][:n] for a in (x, y, t)]; return None if len(x) < 25 else dict(x=x, y=y, t=t, col=self.low[y, x], used=np.zeros(len(x)), l=l, w=w)

    def lay(self, dst, p, x, y, ang, bend, want, r, keep=.25, scale=1.0, cover=None, grain=1.0, tries=40):
        """One piece per row: at x, y (pixels of dst), running along ang, bend = 1 / radius (per pixel). want: its colour; keep: how much of its own it holds on to."""
        n = len(x); px = self.px; pick = r.randint(0, len(p['x']), (n, tries)); d = ((p['col'][pick] - want[:, None]) ** 2).sum(-1); l0, w0 = p['l'] * px * scale / 2, p['w'] * px * scale / 2; H, W = dst.shape[:2]; h, w = self.img.shape[:2]
        for i in range(n):
            j = pick[i, np.argmin(d[i] * (1 + .5 * p['used'][pick[i]]) + 60 * p['used'][pick[i]])]; p['used'][j] += 1; l, b = l0 * r.uniform(.75, 1.25), w0 * r.uniform(.75, 1.2); R = int(np.hypot(l, b + abs(bend[i]) * l * l / 2)) + 2; cx, cy = int(x[i]), int(y[i]); x0, x1, y0, y1 = max(0, cx - R), min(W, cx + R + 1), max(0, cy - R), min(H, cy + R + 1)
            if x1 - x0 < 3 or y1 - y0 < 3: continue
            X, Y = np.meshgrid(np.arange(x0, x1, dtype='f4') - cx, np.arange(y0, y1, dtype='f4') - cy); ca, sa = np.cos(ang[i]), np.sin(ang[i]); a = ca * X + sa * Y; q = -sa * X + ca * Y - bend[i] * a * a / 2; m = self.masks[r.randint(len(self.masks))]; f = 1 if r.randint(2) else -1; g = 1 if r.randint(2) else -1
            A = cv2.remap(m, np.float32((a / l + 1) * 47.5), np.float32((q / b + 1) * 11.5), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)[..., None]; t = p['t'][j]; ct, st = np.cos(t), np.sin(t); a, q = a * f / scale, q * g / scale
            c = cv2.remap(self.img, np.float32(p['x'][j] + ct * a - st * q), np.float32(p['y'][j] + st * a + ct * q), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); own = p['col'][j]; c = want[i] * (1 - keep) + own * keep + (c - own) * grain
            o = dst[y0:y1, x0:x1]; o += (np.clip(c, 0, 255) - o) * A
            if cover is not None: o = cover[y0:y1, x0:x1]; np.maximum(o, A[..., 0], out=o)

    def fill(self, dst, need, p, way, want, r, dens=2.6, keep=.25, scale=1.0, grain=1.0, order=None):
        """Lays pieces until all of `need` is under paint. way(x, y) -> angle, bend; want(x, y) -> colour; both in pixels of dst."""
        ys, xs = np.nonzero(need)
        if not len(xs): return
        cov = np.zeros(need.shape, 'f4'); one = p['l'] * p['w'] * (self.px * scale) ** 2 * .62
        for k in range(5):
            if k: ys, xs = np.nonzero(need & (cov < .55))
            if not len(xs): break
            n = int(len(xs) / one * (dens if k == 0 else 2.2)) + (6 if k == 0 else 1); i = r.randint(0, len(xs), n); x, y = xs[i], ys[i]
            if order is not None and k == 0: j = np.argsort(order(x, y)); x, y = x[j], y[j]
            a, b = way(x, y); self.lay(dst, p, x, y, a, b, want(x, y), r, keep, scale, cov, grain)
