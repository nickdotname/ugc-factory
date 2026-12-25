"""New canvas in the painter's own strokes: patches of the scan itself, laid edge to edge along the seam where they agree
(image quilting, Efros and Freeman 2001), and contour lines drawn with a bristle brush. No model, no blur."""
import numpy as np, cv2


def _seam(e):
    """The cheapest way down through an overlap (rows x cols of difference): the column of the cut in every row."""
    c = e.copy(); n = c.shape[1]
    for i in range(1, len(c)):
        p = np.pad(c[i - 1], 1, constant_values=1e18); c[i] += np.minimum(np.minimum(p[:-2], p[1:-1]), p[2:])
    j = int(np.argmin(c[-1])); out = [j]
    for i in range(len(c) - 2, -1, -1):
        a, b = max(0, j - 1), min(n, j + 2); j = a + int(np.argmin(c[i, a:b])); out.append(j)
    return np.array(out[::-1])


def quilt(src, h, w, block=72, over=24, target=None, lam=1.0, seed=1, ok=None):
    """An h x w x 3 picture of src's strokes. target: colours it should follow (same size, may hold nan: free there);
    ok: where in src a patch may lie (bool)."""
    r = np.random.RandomState(seed); block += block % 2; over += over % 2; src = src[:len(src) // 2 * 2, :src.shape[1] // 2 * 2].astype('f4'); half = lambda x: cv2.resize(x, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    step = block - over; H, W = h + block, w + block; out = np.zeros((H, W, 3), 'f4'); b2, o2 = block // 2, over // 2; s2 = half(src); SH, SW = s2.shape[:2]; bad = 0          # patches are chosen at half size, cut at full
    if ok is not None:
        k = half(ok[:src.shape[0], :src.shape[1]].astype('f4')) > .99; bad = 1e12 * (cv2.erode(k.astype('u1'), np.ones((b2, b2), 'u1'), anchor=(0, 0), borderValue=0)[:SH - b2 + 1, :SW - b2 + 1] == 0)
    if target is not None:
        t0 = np.pad(target.astype('f4'), ((0, block), (0, block), (0, 0)), mode='edge'); low = cv2.blur(s2, (b2, b2), anchor=(0, 0), borderType=cv2.BORDER_REFLECT)[:SH - b2 + 1, :SW - b2 + 1]
    used = np.zeros((SH - b2 + 1, SW - b2 + 1), 'f4'); q = max(4, b2 // 3)
    for y in range(0, h, step):
        for x in range(0, w, step):
            m = np.zeros((b2, b2), 'f4'); m[:o2] = 1 if y else 0
            if x: m[:, :o2] = 1
            cur = out[y:y + block, x:x + block]
            cost = cv2.matchTemplate(s2, half(cur), cv2.TM_SQDIFF, mask=np.repeat(m[..., None], 3, 2)) / max(1, m.sum()) if m.any() else np.zeros((SH - b2 + 1, SW - b2 + 1), 'f4')
            if target is not None:
                g = t0[y:y + block, x:x + block].reshape(-1, 3); g = g[~np.isnan(g[:, 0])]
                if len(g) > block * block * .3: cost = cost + lam * ((low - g.mean(0)) ** 2).sum(-1)
            cost = np.nan_to_num(cost, nan=1e12, posinf=1e12) + bad; cost = cost + used * (cost.min() * .5 + 60); lo = cost.min(); pick = np.argwhere(cost <= max(lo * 1.15, lo + 12)); j, i = pick[r.randint(len(pick))]
            used[max(0, j - q):j + q, max(0, i - q):i + q] += 1; j, i = 2 * j, 2 * i; new = src[j:j + block, i:i + block]; a = np.ones((block, block), 'f4'); d = ((new - cur) ** 2).sum(-1); row = np.arange(block)
            if x: s = _seam(d[:, :over].astype('f8')); a *= np.clip(row[None] - s[:, None] + .5, 0, 1)
            if y: s = _seam(d[:over].T.astype('f8')); a *= np.clip(row[:, None] - s[None] + .5, 0, 1)
            out[y:y + block, x:x + block] = cur * (1 - a[..., None]) + new * a[..., None]
    return out[:h, :w]


def recolour(tex, mean, gain=1.0, sat=1.0):
    """The same strokes in another of the painter's colours: Lab mean moved, the contrast kept."""
    l = cv2.cvtColor(np.clip(tex, 0, 255).astype('f4') / 255, cv2.COLOR_BGR2Lab); m = cv2.cvtColor(np.float32([[mean]]) / 255, cv2.COLOR_BGR2Lab)[0, 0]; d = l - l.reshape(-1, 3).mean(0); d[..., 0] *= gain; d[..., 1:] *= sat
    return np.clip(cv2.cvtColor((d + m).astype('f4'), cv2.COLOR_Lab2BGR), 0, 1) * 255


def stroke(img, pts, width, col, seed=0, load=1.0, wob=1.0):
    """One long brush stroke along pts (pixels): bristles that run with it, a loaded edge, a dry end."""
    r = np.random.RandomState(seed); p = np.asarray(pts, 'f4'); seg = np.hypot(*(p[1:] - p[:-1]).T); L = np.concatenate([[0], np.cumsum(seg)]); n = max(4, int(L[-1] / 2)); s = np.linspace(0, L[-1], n)
    x, y = np.interp(s, L, p[:, 0]), np.interp(s, L, p[:, 1]); k = max(3, n // 60)
    w1 = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, k + 2), r.normal(0, wob * width * .16, k + 2)); tx, ty = np.gradient(x), np.gradient(y); q = np.hypot(tx, ty) + 1e-6; nx, ny = -ty / q, tx / q; x, y = x + nx * w1, y + ny * w1
    x0, y0 = int(max(0, x.min() - width * 2)), int(max(0, y.min() - width * 2)); x1, y1 = int(min(img.shape[1], x.max() + width * 2 + 2)), int(min(img.shape[0], y.max() + width * 2 + 2))
    if x1 <= x0 or y1 <= y0: return
    m = max(5, int(width * 1.5)); br = cv2.GaussianBlur(r.normal(0, 1, (m, n)).astype('f4'), (0, 0), sigmaX=max(1, 22), sigmaY=.7); br /= br.std() + 1e-6; body = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, k + 2), r.uniform(.82, 1.12, k + 2))
    A = np.zeros((y1 - y0, x1 - x0), 'f4'); V = np.zeros_like(A)
    for i in range(m):                                          # a bristle at a time
        o = (i / (m - 1) - .5) * width; e = abs(i / (m - 1) - .5) * 2; al = np.clip(1.35 * load - e ** 6 * .7 - .30 * np.maximum(0, -br[i] - .55), 0, 1); q2 = np.stack([(x + nx * o * body - x0) * 16, (y + ny * o * body - y0) * 16], -1).astype('i4')
        for a in range(0, n - 1, 6):
            b = min(n, a + 7); cv2.polylines(A, [q2[a:b]], False, float(al[a:b].mean()), 2, cv2.LINE_AA, 4); cv2.polylines(V, [q2[a:b]], False, float(br[i, a:b].mean() * 9 + 14 * e ** 3), 2, cv2.LINE_AA, 4)
    A = A[..., None]; c = img[y0:y1, x0:x1]; c[:] = c * (1 - A) + np.clip(np.float32(col) + V[..., None], 0, 255) * A
