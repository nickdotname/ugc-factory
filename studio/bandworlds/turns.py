"""How one stuff becomes the next: the change starts at a hand and spreads the way the new stuff is worked (panes set one by
one, threads run, paper torn, a tube lit), and on the drop the painted world breaks and the real footage is behind it."""
import math
import numpy as np, cv2
from .hand import strokes, cells, noise, blur, ss
from .stage import over, W, H
LONG = .50                                                    # seconds from the first touch to the last corner


def order(kind, at, seed=0):
    """When each pixel turns, 0-1, spreading from `at`."""
    Y, X = np.mgrid[0:H, 0:W].astype(np.float32); d = np.hypot(X - at[0], (Y - at[1]) * .8); far = float(d.max()); d = d / far; r = np.random.default_rng(seed)
    if kind == 'glass':
        n = 420; px, py = r.random(n) * W, r.random(n) * H; idx, _ = cells(None, None, None, px.astype(np.float32), py.astype(np.float32), np.ones(n, np.float32), np.ones(n, np.int32), np.ones((H, W), np.int32), np.ones((H, W), np.float32), 90); v = np.hypot(px - at[0], (py - at[1]) * .8) / far + .10 * r.random(n); o = v[np.maximum(idx, 0)]
    elif kind in ('thread', 'oil'):
        gx, gy, hl, hw, m = (26, 7, 44, 4.4, 2) if kind == 'thread' else (54, 34, 105, 25, 0); n = (W // gx + 4) * (H // gy + 4); j, i = np.divmod(np.arange(n), W // gx + 4); x, y = (i + r.random(n) - 1) * gx, (j + r.random(n) - 1) * gy; v = np.hypot(x - at[0], (y - at[1]) * .8) / far + .07 * r.random(n); a = np.full(n, -.45) + .1 * r.random(n) if kind == 'thread' else np.arctan2(y - at[1], x - at[0]) + .9
        rgb = np.repeat(d[..., None], 3, 2).copy(); q = np.argsort(-v); S = np.column_stack([x, y, a, np.full(n, hl), np.full(n, hw), r.random(n), np.zeros(n)]).astype(np.float32)[q]; strokes(rgb, np.zeros((H, W), np.float32), np.zeros((H, W), np.float32), S, np.repeat(v[q, None], 3, 1).astype(np.float32), np.zeros((H, W), np.int32), np.full(n, -1, np.int32), 2); o = rgb[..., 0]
    elif kind == 'paper': o = d + .09 * noise(H, W, 70, 51) + .03 * noise(H, W, 14, 52) + .012 * noise(H, W, 4, 53)
    elif kind == 'clay': o = d + .20 * noise(H, W, 190, 54)
    elif kind == 'wood': bw, bh = 216, 240; i, j = (X // bw).astype(int), (Y // bh).astype(int); q = r.random((9, 6)); o = np.hypot((i + .5) * bw - at[0], ((j + .5) * bh - at[1]) * .8) / far + .16 * q[j, i]
    else: o = d
    o = np.asarray(o, np.float32); return (o - o.min()) / (o.max() - o.min())


def turn(kind, old, new, o, u, who):
    """old and new: RGB bytes; o: the order; u 0-1 how far; who: where the two are in the new picture (they turn first)."""
    u = 1 - (1 - u) ** 1.7; o = o * (1 - .42 * who); f = u * 1.12 - o; w = {'glass': .002, 'wood': .002, 'thread': .004, 'oil': .004, 'paper': .004, 'clay': .008, 'neon': .006}.get(kind, .01); k = np.clip(f / w, 0, 1)[..., None]; a, b = old.astype(np.float32), new.astype(np.float32)
    if kind == 'glass': b = b * (1 + 1.1 * np.exp(-np.maximum(f, 0) / .05))[..., None]; a = a * (1 - .35 * ss(-.12, 0, f))[..., None]
    elif kind == 'neon': a = a * (1 - .88 * ss(-.35, 0, f))[..., None]; e = np.exp(-np.abs(f) / .010); g = np.exp(-np.abs(f) / .06); b = b + e[..., None] * 255; a = a + (g[..., None] * np.array([255, 60, 190]) * .7)
    elif kind == 'paper': s = cv2.warpAffine((f > 0).astype(np.float32), np.float32([[1, 0, 10], [0, 1, 18]]), (W, H)); a = a * (1 - .5 * blur(s, 12))[..., None]; e = ss(.045, .032, f + .012 * noise(H, W, 9, 55))[..., None]; b = b * (1 - e) + np.array([252, 247, 236]) * e
    elif kind == 'clay': a = a * (1 - .55 * np.exp(np.minimum(f, 0) / .03))[..., None]; e = np.exp(-((f - .022) / .014) ** 2)[..., None]; b = b * (1 - .30 * np.exp(-np.maximum(f, 0) / .012))[..., None] + 70 * e
    elif kind == 'oil': a = a * (1 - .30 * np.exp(np.minimum(f, 0) / .02))[..., None]; b = b * (1 + .22 * np.exp(-np.maximum(f, 0) / .03))[..., None]
    elif kind == 'thread': a = a * (1 - .35 * np.exp(np.minimum(f, 0) / .02))[..., None]
    elif kind == 'wood': e = np.exp(-np.maximum(f, 0) / .07)[..., None] * .75; b = b * (1 - e) + (b * .35 + np.array([29, 35, 56]) * .65) * e
    return np.clip(a * (1 - k) + b * k, 0, 255).astype(np.uint8)


class Break:
    """The picture as it was at the drop, in pieces, flying off."""
    def __init__(s, img, at, seed=0, n=110):
        r = np.random.default_rng(seed); q = r.random(n) ** .75; a = r.random(n) * 6.283; px, py = np.clip(at[0] + 1300 * q * np.cos(a), 0, W - 1), np.clip(at[1] + 1500 * q * np.sin(a), 0, H - 1); idx, e = cells(None, None, None, px.astype(np.float32), py.astype(np.float32), np.ones(n, np.float32), np.ones(n, np.int32), np.ones((H, W), np.int32), np.ones((H, W), np.float32), 260); s.p = []
        for i in range(n):
            t = idx == i
            if t.sum() < 200: continue
            ys, xs = np.nonzero(t.any(1))[0], np.nonzero(t.any(0))[0]; y0, y1, x0, x1 = ys[0], ys[-1] + 1, xs[0], xs[-1] + 1; m = t[y0:y1, x0:x1]; im = img[y0:y1, x0:x1].astype(np.float32); ed = np.clip((9 - e[y0:y1, x0:x1]) / 9, 0, 1)[..., None]; im = np.clip(im + 110 * ed, 0, 255); c = np.array([(x0 + x1) / 2, (y0 + y1) / 2]); v = c - at; l = np.linalg.norm(v) + 40; s.p.append((np.dstack([im, m * 255.]).astype(np.uint8), c, v / l * (900 + 900 * r.random()) , (r.random() - .5) * 7, .9 + 1.7 * r.random(), l))
        s.p.sort(key=lambda z: z[4])
    def draw(s, f, t):
        for im, c, v, w, z, l in s.p:
            q = max(0., t - .00004 * l); k = 1 + z * q * 1.5; a = w * q; x, y = c + v * q * z + [0, 1500 * q * q]; h_, w_ = im.shape[:2]; co, si = math.cos(a) * k, math.sin(a) * k; over(f, im, np.array([[co, -si, x - co * w_ / 2 + si * h_ / 2], [si, co, y - si * w_ / 2 - co * h_ / 2]]))
        return f
