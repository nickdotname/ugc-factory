"""Lyrics in paint: every letter is filled with strokes that run along its stems and round its bowls, over a dark bed that keeps it readable."""
import functools, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from forms import Heap, RNG, heap, mix, out, back, ramp, rgb

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fonts', 'BagelFatOne-Regular.ttf')
EM = 200


@functools.lru_cache(None)
def glyph(ch):
    """Strokes of one letter at EM px, its left edge at 0, its baseline at 0 (y down): bed and fill."""
    f = ImageFont.truetype(FONT, EM); pad = 40; adv = f.getlength(ch); im = Image.new('L', (int(adv) + 2 * pad, EM + 2 * pad), 0); ImageDraw.Draw(im).text((pad, pad + EM * .8), ch, 255, font=f, anchor='ls'); m = (np.asarray(im) > 127).astype(np.uint8)
    d = cv2.distanceTransform(m, cv2.DIST_L2, 5); do = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5); sd = cv2.GaussianBlur(d - do, (0, 0), 3.0); gy, gx = np.gradient(sd)
    xx, yy, xy = (cv2.GaussianBlur(a, (0, 0), 6) for a in (gx * gx, gy * gy, gx * gy)); th = .5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2; r = RNG(ord(ch)); H, W = m.shape

    def sow(mask, step, jit):
        y, x = np.mgrid[step / 2:H:step, step / 2:W:step]; x = (x + r.uniform(-jit, jit, x.shape) * step).ravel(); y = (y + r.uniform(-jit, jit, y.shape) * step).ravel(); i, j = np.clip(y.astype(int), 0, H - 1), np.clip(x.astype(int), 0, W - 1); k = mask[i, j]; return x[k], y[k], i[k], j[k]

    def strokes(x, y, i, j, L, B, q):
        a = th[i, j]; n = len(x); T = np.stack([np.cos(a), np.sin(a), 0 * a], 1); T *= np.where(T[:, 1] * .9 + T[:, 0] * .5 < 0, -1, 1)[:, None]
        return Heap(n, P=np.stack([x - pad, y - pad - EM * .8, 0 * x], 1), T=T, L=L * r.uniform(.8, 1.2, n), B=B * r.uniform(.85, 1.15, n), q=q + r.random(n) * .5, h=r.random(n))
    bed = strokes(*sow(do < 13, 9, .3), 40, 20, 0); s = sow((d > 4.5), 7.0, .35); dd = d[s[2], s[3]]; fill = strokes(*s, np.clip(dd * 3.4, 17, 52), np.clip(dd * 1.75, 8, 19), 2)
    e = sow((d > 3.2) & (d < 6.5), 4.6, .3); edge = strokes(*e, 25, 8.5, 3); top = sow((d > 9), 21, .4); shine = strokes(*top, 26, 6.5, 4); return bed, fill, edge, shine, adv, ch


def word(text, size, pal, bed='#170d34', t=0., t0=0., seed=0, spread=.16, each=None, gap=0., lamp=None, slip=1.):
    """A word round the origin (px, y down), brushed on from t0, letter after letter. each(i, u, n) -> dx, dy, turn, sx, sy moves letter i of n (u: seconds since its own start)."""
    G = [glyph(c) for c in text]; x = 0; k = size / EM; hs = []; tot = sum(g[4] for g in G) + gap * (len(G) - 1) * EM; n = len(G); B = rgb(bed)
    for i, g in enumerate(G):
        ts = t0 + spread * i / max(1, n - 1) if n > 1 else t0; u = t - ts; cx = x + g[4] / 2 - tot / 2; x += g[4] + gap * EM
        if u <= -.02 or text[i] == ' ': continue
        e = out((u + .06) / .20); dx, dy, a, sx, sy = each(i, u, n) if each else (0, 0, 0, 1, 1); a += (1 - back(np.clip(u / .30, 0, 1))) * .22 * (-1 if i % 2 else 1); c, s = np.cos(a), np.sin(a)
        for lay_, h in enumerate(g[:4]):
            r = RNG(seed * 131 + i * 17 + lay_); m = (h.P[:, 1] + EM * .8) / (EM * .85) * .7 + .3 * r.random(h.n) < e * 1.35
            if not m.any(): continue
            h = h.take(m); r = RNG(seed * 131 + i * 17 + lay_ + 5); y = -h.P[:, 1] / (EM * .72); w = np.sin(h.h * 61 + int(t * 10) * 2.3) * .07
            if lay_ == 0: C = np.repeat(B[None], h.n, 0) * r.uniform(.8, 1.35, (h.n, 1)); D = C * 1.35 + .02; z = .55
            elif lay_ == 3: C = ramp(pal, np.full(h.n, .98)); D = np.ones_like(C); z = 1.35
            else: v = np.clip(.16 + .74 * y, 0, 1); C = ramp(pal, v + r.normal(size=h.n) * .11); D = ramp(pal, v + .10 + r.normal(size=h.n) * .2); z = 1.05
            if lay_ and slip: q = (h.h + t * .55) % 1; P = h.P + h.T * ((q - .5) * h.L * .5 * slip * (lay_ != 2))[:, None]; al = np.clip(np.sin(np.pi * q) * 3, .0, 1) if lay_ == 3 else 1.
            else: P, al = h.P, 1.
            px, py = (P[:, 0] - g[4] / 2) * sx, (P[:, 1] + EM * .34) * sy; tx, ty = h.T[:, 0] * sx, h.T[:, 1] * sy; st = np.hypot(tx, ty); tx, ty = tx * np.cos(w) - ty * np.sin(w), tx * np.sin(w) + ty * np.cos(w)
            hs.append(h.but(P=np.stack([(px * c - py * s + cx) * k + dx, (px * s + py * c) * k + dy, 0 * px], 1), T=np.stack([tx * c - ty * s, tx * s + ty * c, 0 * tx], 1) / np.maximum(st, 1e-3)[:, None], L=h.L * k * st, B=h.B * k * np.clip(sx * sy / np.maximum(st, .2), .6, 1.7), C=C, D=D, Z=z, al=al, q=h.q * 10))
    return heap(hs) if hs else None


def put(h, at, turn=0., k=1., stretch=(1, 1)):
    if h is None: return None
    c, s = np.cos(turn), np.sin(turn); x, y = h.P[:, 0] * k * stretch[0], h.P[:, 1] * k * stretch[1]; return h.but(P=np.stack([x * c - y * s + at[0], x * s + y * c + at[1], 0 * x], 1), T=np.stack([h.T[:, 0] * c - h.T[:, 1] * s, h.T[:, 0] * s + h.T[:, 1] * c, 0 * x], 1), L=h.L * k * max(stretch), B=h.B * k)


def width(text, size, gap=0.): return sum(glyph(c)[4] for c in text) * size / EM + gap * (len(text) - 1) * size
