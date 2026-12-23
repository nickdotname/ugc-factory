"""Oil paint that moves: strokes with bristles, two colours on one brush, a height for every pixel, and a light across it.

A picture is a list of strokes (centre, direction, half length, half width, bend, colours ...) laid down in order. Each one leaves its colour
AND its relief: ridges between the bristles, a lip along the sides, a lump where the brush lifted. light() then lights the relief."""
import numpy as np, cv2
from numba import njit

W, H = 1080, 1920
NT, TV, TU = 40, 48, 192            # brush marks in the box, their height and length in texels
F = 17                              # numbers a stroke has in raster(): cx cy ux uy a b bend alpha height r g b r2 g2 b2 tex flip


def _box(seed=7):
    """The box of brush marks: alpha, relief, and how much of the second colour each bristle carries."""
    r = np.random.default_rng(seed); A = np.zeros((NT, TV, TU), np.float32); Z = A.copy(); M = A.copy()
    v = np.linspace(-1, 1, TV, dtype=np.float32)[:, None]; u = np.linspace(-1, 1, TU, dtype=np.float32)[None]
    for k in range(NT):
        lines = cv2.GaussianBlur(r.normal(size=(TV, 1)).astype(np.float32), (1, 9), 1.45); lines = (lines - lines.mean()) / (lines.std() + 1e-6)
        slow = cv2.GaussianBlur(r.normal(size=(TV, TU)).astype(np.float32), (0, 0), sigmaX=34, sigmaY=1.7); slow /= slow.std() + 1e-6
        bris = .75 * lines + .55 * slow                                                     # bristles run the length, and change slowly along it
        tip0 = cv2.GaussianBlur(r.normal(size=(TV, 1)).astype(np.float32), (1, 9), 1.8); tip0 = tip0 / (np.abs(tip0).max() + 1e-6) * .10
        tip1 = cv2.GaussianBlur(r.normal(size=(TV, 1)).astype(np.float32), (1, 5), 1.1); tip1 = tip1 / (np.abs(tip1).max() + 1e-6) * .20
        round_ = .16 * (1 - np.sqrt(np.clip(1 - v * v, 0, 1)))
        s0 = np.clip((u - (-.97 + round_ + .06 + tip0)) / .07, 0, 1); s1 = np.clip(((.90 - round_ * 1.5 + tip1) - u) / .10, 0, 1)
        side = np.clip((1 - np.abs(v)) / .13, 0, 1)
        dry = np.clip(1.75 + .55 * bris - np.clip((u - .30) / .70, 0, 1) * 1.25, 0, 1)           # the paint runs out toward the end
        A[k] = s0 * s1 * side * dry
        lip = np.exp(-((np.abs(v) - .80) / .13) ** 2) * .55; lump = np.exp(-((u - .62 + tip1) / .16) ** 2) * .45 + np.exp(-((u + .84 - round_) / .10) ** 2) * .35
        Z[k] = np.clip(.55 + .15 * bris + lip + lump, 0, 2.2)
        M[k] = np.clip(.38 + .30 * bris[::-1] + .22 * v * (1 if k % 2 else -1), 0, 1)
    return A, Z, M


A, Z, M = _box()


@njit(cache=True, fastmath=True)
def raster(col, hgt, S, A, Z, M):
    """Lay the strokes S (N x F) on the canvas col (H, W, 3) and its relief hgt (H, W), in order."""
    Hh, Ww = hgt.shape; nt, tv, tu = A.shape
    for i in range(S.shape[0]):
        cx, cy, ux, uy, a, b, k, al, hh, r, g, bl, r2, g2, b2, tx, fl = S[i]
        if a < .6 or b < .4 or al < .02: continue
        bow = abs(k) * .7; ex = abs(ux) * a + abs(uy) * (b + bow); ey = abs(uy) * a + abs(ux) * (b + bow)
        y0 = max(0, int(cy - ey)); y1 = min(Hh - 1, int(cy + ey) + 1); t = int(tx) % nt; ia = 1 / a; ib = 1 / b
        if cx + ex < 0 or cx - ex > Ww: continue
        for y in range(y0, y1 + 1):
            dy = y + .5 - cy; lo = cx - ex; hi = cx + ex                       # the span of this row that the stroke's box covers
            if abs(ux) > 1e-4:
                p = (-a - dy * uy) / ux; q = (a - dy * uy) / ux
                if p > q: p, q = q, p
                lo = max(lo, cx + p); hi = min(hi, cx + q)
            if abs(uy) > 1e-4:
                p = (dy * ux - b - bow) / uy; q = (dy * ux + b + bow) / uy
                if p > q: p, q = q, p
                lo = max(lo, cx + p); hi = min(hi, cx + q)
            for x in range(max(0, int(lo)), min(Ww - 1, int(hi) + 1) + 1):
                dx = x + .5 - cx; u = (dx * ux + dy * uy) * ia
                if u <= -1 or u >= 1: continue
                v = (-dx * uy + dy * ux - k * (u * u - .33)) * ib
                if v <= -1 or v >= 1: continue
                if fl > 0: v = -v
                fu = (u + 1) * .5 * (tu - 1); fv = (v + 1) * .5 * (tv - 1); iu = int(fu); iv = int(fv); fv -= iv
                iv2 = min(iv + 1, tv - 1)
                aa = (A[t, iv, iu] * (1 - fv) + A[t, iv2, iu] * fv) * al
                if aa < .01: continue
                aa = min(aa, 1.); m = M[t, iv, iu] * (1 - fv) + M[t, iv2, iu] * fv; z = Z[t, iv, iu] * (1 - fv) + Z[t, iv2, iu] * fv
                col[y, x, 0] += (r + (r2 - r) * m - col[y, x, 0]) * aa; col[y, x, 1] += (g + (g2 - g) * m - col[y, x, 1]) * aa; col[y, x, 2] += (bl + (b2 - bl) * m - col[y, x, 2]) * aa
                hgt[y, x] += (hgt[y, x] * .30 + z * hh - hgt[y, x]) * aa


def canvas(top, low):
    """A primed canvas in two colours, its weave the first relief."""
    f = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]; c = np.asarray(top, np.float32) * (1 - f) + np.asarray(low, np.float32) * f
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    return np.broadcast_to(c, (H, W, 3)).copy(), (.5 * np.sin(x * 1.3) * np.sin(y * 1.3)).astype(np.float32)


def light(col, hgt, L=(-.55, -.62), warm=(1.05, 1., .93), relief=.30, gloss=.42):
    """The lamp: from L (screen, y down), raking. Lit flanks go warm, far flanks go cool, ridges catch a wet highlight. Colour in 0..1, RGB in, BGR bytes out."""
    h = cv2.GaussianBlur(hgt, (0, 0), .8); gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) * .125; gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) * .125
    body = h - cv2.GaussianBlur(h, (0, 0), 7)                                                 # ridges stand in light, grooves hold a little shade
    n = 1 / np.sqrt(1 + (gx * gx + gy * gy) * relief * relief * 9); s = -(gx * L[0] + gy * L[1]) * relief * 3 * n        # + on the flank toward the lamp
    lit = np.clip(1 + np.clip(s, -.62, .70) * .62 + np.clip(body * .012, -.10, .08), .42, 1.55)
    hx, hy = L[0] * .52, L[1] * .52; hz = .80                                                 # half vector for the wet highlight
    sp = np.clip((-gx * relief * 3 * hx - gy * relief * 3 * hy + hz) * n / np.sqrt(hx * hx + hy * hy + hz * hz), 0, 1); base = (hz / np.sqrt(hx * hx + hy * hy + hz * hz)) ** 34
    sp = np.clip(sp ** 34 - base, 0, 1) * gloss
    out = col * lit[..., None]; k = np.clip(1 - lit, 0, 1)[..., None]; out = out + k * np.array([-.015, .0, .06], np.float32)
    lum = col.mean(-1, keepdims=True); out = out + sp[..., None] * np.asarray(warm, np.float32) * (.35 + .65 * lum)
    return np.clip(out[..., ::-1] * 255, 0, 255).astype(np.uint8)
