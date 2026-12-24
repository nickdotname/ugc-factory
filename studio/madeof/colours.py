"""What share of a scan is which colour. Every grain is one small square of the scan (all the same size), so a share of
the grains is a share of the picture's area in this scan: not of the paint, and not of the painting under other lamps.

Colours are told apart in OKLab, where equal distances look about equally different. `centres` runs k-means (24 centres,
fixed seed) over the grains; works.json then says which centres belong together under one plain colour name, and keeps
the centres, so the shares are the same on every machine.

    python studio/madeof/colours.py KEY SHEET.png         the centres of a scan, numbered, with their shares: to group them by eye
"""
import json, os, sys
import cv2, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); GRAINS = 360000; K = 24


def scan(key): return cv2.imread(os.path.join(HERE, 'scans', key + '.jpg'), cv2.IMREAD_COLOR)


def oklab(bgr):
    """0..255 sRGB (BGR order) to OKLab (Ottosson 2020)."""
    c = np.asarray(bgr, np.float32)[..., ::-1] / 255; c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    l = c @ np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566], [.0883024619, .2817188376, .6299787005]], np.float32).T
    return np.cbrt(l) @ np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099], [.0259040371, .7827717662, -.8086757660]], np.float32).T


def grid(img, n=GRAINS):
    """The scan cut into about n equal squares: their mean colours (rows, cols, BGR)."""
    h, w = img.shape[:2]; gw = int(round((n * w / h) ** .5)); return cv2.resize(img, (gw, int(round(gw * h / w))), interpolation=cv2.INTER_AREA)


def centres(g):
    x = oklab(g).reshape(-1, 3); x = x * np.array([1, 1.6, 1.6], np.float32)          # hue and chroma count a little more than light
    cv2.setRNGSeed(7); r = np.random.RandomState(7)
    _, at, n = np.unique(np.floor(x / .035).astype(int) @ np.array([1, 1000, 1000000]), return_inverse=True, return_counts=True)
    q = n[at.ravel()] ** -.6; s = x[r.choice(len(x), 60000, p=q / q.sum())]                 # rare colours are drawn more often, or a small orange sun gets no centre
    _, _, c = cv2.kmeans(s, K, None, (3, 60, 1e-5), 3, cv2.KMEANS_PP_CENTERS); c = c[np.argsort(c[:, 0])]
    return c / np.array([1, 1.6, 1.6], np.float32)


def nearest(g, c):
    q = np.array([1, 1.6, 1.6], np.float32); x = oklab(g).reshape(-1, 3) * q; c = np.asarray(c, np.float32) * q
    return np.concatenate([((x[i:i + 40000, None] - c[None]) ** 2).sum(-1).argmin(1) for i in range(0, len(x), 40000)]).reshape(g.shape[:2])


def tidy(lab, n, rounds=2):
    """Single stray squares join what surrounds them, so an area lifts as an area."""
    for _ in range(rounds):
        v = np.stack([cv2.GaussianBlur((lab == k).astype(np.float32), (3, 3), .7) for k in range(n)], -1); lab = v.argmax(-1)
    return lab


def labels(work, g=None):
    """(the grid, each square's colour group)."""
    g = grid(scan(work['key'])) if g is None else g; near = nearest(g, work['centres']); to = np.zeros(len(work['centres']), int)
    for k, c in enumerate(work['colours']): to[c['of']] = k
    return g, tidy(to[near], len(work['colours']))


def shares(lab, n):
    """Tenths of a percent that add up to exactly 100.0 (largest remainders), from whole counts of grains."""
    c = np.bincount(lab.ravel(), minlength=n); x = c * 1000 / c.sum(); f = np.floor(x).astype(int)
    for k in np.argsort(f - x)[:1000 - f.sum()]: f[k] += 1
    return [int(v) / 10 for v in f], c


if __name__ == '__main__':
    key, out = sys.argv[1:3]; im = scan(key); g = grid(im); c = centres(g); near = nearest(g, c); n = np.bincount(near.ravel(), minlength=K) * 100 / near.size
    print(key, im.shape, g.shape, json.dumps([[round(float(v), 4) for v in r] for r in c]))
    tw = 200; th = int(tw * g.shape[0] / g.shape[1]); sh = np.full(((th + 26) * 3, tw * 8, 3), 60, np.uint8)
    for k in range(K):
        y, x = k // 8 * (th + 26), k % 8 * tw; t = np.where((near == k)[..., None], g, np.uint8(255 - 60 * (g.mean() > 150)))
        sh[y:y + th, x:x + tw - 4] = cv2.resize(t, (tw - 4, th), interpolation=cv2.INTER_AREA); m = g[near == k].mean(0)
        cv2.rectangle(sh, (x, y + th), (x + tw - 4, y + th + 24), m.tolist(), -1); cv2.putText(sh, '%d  %.1f' % (k, n[k]), (x + 6, y + th + 18), 0, .55, (255,) * 3 if m.mean() < 130 else (0,) * 3, 1, cv2.LINE_AA)
    cv2.imwrite(out, sh)
