"""The tools the materials share, on the processor: a brush that lays strokes or threads, a cutter that finds the nearest pin of
the same kind, and a lamp. Pictures are RGB 0-1, y down."""
import math
import numpy as np, cv2
from numba import njit, prange


@njit(cache=True, fastmath=True)
def _h(a, b):
    v = math.sin(a * 12.9898 + b * 78.233) * 43758.5453; return v - math.floor(v)


@njit(cache=True, fastmath=True)
def strokes(rgb, hgt, cov, S, C, reg, kind, mode):
    """S: x, y, angle, half length, half width, a number of its own, bend; C: a colour each. mode 0 paint (bristles), 1 thread (twisted, round), 2 flat.
    kind[i] >= 0 keeps the stroke inside pixels of that kind (reg), -1 lets it run."""
    H, W = hgt.shape
    for i in range(len(S)):
        x, y, a, hl, hw, r, bend = S[i]; c, s = math.cos(a), math.sin(a); R = hl + hw + 2; x0, x1, y0, y1 = max(0, int(x - R)), min(W - 1, int(x + R)), max(0, int(y - R)), min(H - 1, int(y + R)); k = kind[i]
        ex, ey = abs(c) * hl + abs(s) * hw + 2 + abs(bend) * hl, abs(s) * hl + abs(c) * hw + 2 + abs(bend) * hl
        x0, x1, y0, y1 = max(x0, int(x - ex)), min(x1, int(x + ex)), max(y0, int(y - ey)), min(y1, int(y + ey))
        for yy in range(y0, y1 + 1):
            for xx in range(x0, x1 + 1):
                if k >= 0 and reg[yy, xx] != k: continue
                dx, dy = xx - x, yy - y; u = (dx * c + dy * s) / hl; v = (-dx * s + dy * c) / hw
                if u < -1 or u > 1: continue
                v = v - bend * (u * u - .4) * hl / hw
                if v < -1 or v > 1: continue
                if mode == 0:
                    b = (v + 1) * 6; j = math.floor(b); f = b - j; f = f * f * (3 - 2 * f); n = _h(j + r * 91, r * 7) * (1 - f) + _h(j + 1 + r * 91, r * 7) * f
                    e = min(1., (1 - abs(v)) * hw * .6) * min(1., (u + 1) * hl * .35); end = 1 - (u + 1) * .5; al = e * min(1., max(0., (end * 1.5 + .25 - n * .62) * 4)); 
                    if al <= 0: continue
                    g = 1 + (n - .5) * .20; z = (.35 + .65 * n) * (1 - v * v * .5) * (.5 + .5 * end) + .5 * max(0., abs(v) - .7) + .4 * max(0., .16 - (u + 1)) * 6
                    hgt[yy, xx] = hgt[yy, xx] * (1 - al) + (hgt[yy, xx] * .35 + z * hw * .16) * al
                elif mode == 1:
                    e = min(1., (1 - abs(v)) * hw * .9); q = 1 - u * u * u * u; al = e
                    if al <= 0: continue
                    tw = .5 + .5 * math.sin((u * hl + v * hw * 1.1) * 1.05 + r * 6); g = 1.; z = math.sqrt(max(0., 1 - v * v)) * (.55 + .45 * q) + .13 * tw; hgt[yy, xx] = hgt[yy, xx] * (1 - al) + z * hw * al
                else:
                    e = min(1., (1 - abs(v)) * hw) * min(1., (1 - abs(u)) * hl); al = e; g = 1.; z = 1.; hgt[yy, xx] = hgt[yy, xx] * (1 - al) + z * al
                for q_ in range(3): rgb[yy, xx, q_] = rgb[yy, xx, q_] * (1 - al) + C[i, q_] * g * al
                if al > cov[yy, xx]: cov[yy, xx] = al


@njit(cache=True, fastmath=True, parallel=False)
def cells(X, Y, Z, PX, PY, PR, PK, reg, a, G):
    """For every pixel the nearest pin of its own kind: its number, and how far it is to the line between two pins."""
    H, W = reg.shape; gw, gh = W // G + 3, H // G + 3; cnt = np.zeros(gw * gh + 1, np.int32); N = len(PX); gi = np.zeros(N, np.int32)
    for i in range(N): gi[i] = (int(PY[i]) // G + 1) * gw + int(PX[i]) // G + 1; cnt[gi[i] + 1] += 1
    for i in range(gw * gh): cnt[i + 1] += cnt[i]
    pos = cnt[:-1].copy(); order = np.zeros(N, np.int32)
    for i in range(N): order[pos[gi[i]]] = i; pos[gi[i]] += 1
    idx = np.full((H, W), -1, np.int32); edge = np.zeros((H, W), np.float32)
    for y in range(H):
        for x in range(W):
            if a[y, x] < .02: continue
            r = reg[y, x]; d1 = 1e9; d2 = 1e9; b1 = -1; b2 = -1; gx, gy = x // G + 1, y // G + 1
            for ring in range(1, 4):
                for j in range(max(0, gy - ring), min(gh, gy + ring + 1)):
                    for i in range(max(0, gx - ring), min(gw, gx + ring + 1)):
                        if ring > 1 and abs(j - gy) < ring and abs(i - gx) < ring: continue
                        for q in range(cnt[j * gw + i], cnt[j * gw + i + 1]):
                            p = order[q]
                            if PK[p] != r: continue
                            d = ((PX[p] - x) ** 2 + (PY[p] - y) ** 2) * PR[p]
                            if d < d1: d2 = d1; b2 = b1; d1 = d; b1 = p
                            elif d < d2: d2 = d; b2 = p
                if b2 >= 0: break
            idx[y, x] = b1
            if b2 >= 0: edge[y, x] = (d2 - d1) / (2 * math.sqrt(((PX[b1] - PX[b2]) ** 2 + (PY[b1] - PY[b2]) ** 2) * max(PR[b1], 1e-6)) + 1e-3)
            else: edge[y, x] = 99
    return idx, edge


def blur(z, s): return cv2.GaussianBlur(np.asarray(z, np.float32), (0, 0), s)
def ss(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


_N = {}
def noise(h, w, s, seed=0, wide=1.):
    """Soft noise 0-1, grains about s pixels across (wide: stretched sideways)."""
    k = (h, w, s, seed, wide)
    if k not in _N:
        z = np.random.default_rng(seed).random((max(2, int(h / s) + 2), max(2, int(w / s / wide) + 2))).astype(np.float32); _N[k] = cv2.resize(z, (w, h), interpolation=cv2.INTER_CUBIC)
    return _N[k]


def lamp(hgt, light=(-.5, -.7, .6), k=1.):
    """Light over a surface: (how much each pixel faces the lamp, how much it shines towards us)."""
    hgt = np.asarray(hgt, np.float32)
    nx, ny = -cv2.Sobel(hgt, cv2.CV_32F, 1, 0, scale=.125) * k, -cv2.Sobel(hgt, cv2.CV_32F, 0, 1, scale=.125) * k; q = 1 / np.sqrt(nx * nx + ny * ny + 1); L = np.array(light, np.float32); L = L / np.linalg.norm(L); d = (nx * L[0] + ny * L[1] + L[2]) * q; Hv = L + [0, 0, 1]; Hv = Hv / np.linalg.norm(Hv); s = np.clip((nx * Hv[0] + ny * Hv[1] + Hv[2]) * q, 0, 1)
    return np.clip(d, 0, None), s


def pillow(m, r):
    """A mask puffed up like a cushion r pixels thick at the edge."""
    d = cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5); return np.sqrt(np.clip(1 - (1 - np.minimum(d / r, 1)) ** 2, 0, 1)) * r
