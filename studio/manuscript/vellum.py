"""The manuscript's surface: what the drawing (kit.py, a cairo picture with an empty ground) looks like as pigment and gold leaf on vellum.

Gold is painted in one key colour no pigment uses (pure magenta), so whatever is painted over the leaf hides it and its edges mix with the ink
honestly; light() finds it again, raises it, gives it a burnish, punch marks and worn spots of red bole, and lights it from a candle that moves.
Everything on the page (mottling, wear, worn edges) is a function of the page's own coordinates: it stays put when the camera moves."""
import math
import numpy as np, cv2
from numba import njit

W, H = 1080, 1920
BW, BH = 1188, 2112                       # drawn a little larger than the frame: the tilt needs room
N = 1024


def _noise(rng, cells, oct=4, gain=.5):
    """Tiling noise, 0 mean, about unit spread."""
    o = np.zeros((N, N), np.float32); a = 1.
    for k in range(oct):
        c = min(N, cells * 2 ** k); g = rng.standard_normal((c, c)).astype(np.float32); g = np.pad(g, 4, mode='wrap'); p = int(4 * N / c); z = cv2.resize(g, (N + 2 * p, N + 2 * p), interpolation=cv2.INTER_CUBIC); o += a * z[p:p + N, p:p + N]; a *= gain
    return (o - o.mean()) / o.std()


def textures():
    r = np.random.default_rng(1450); t = np.zeros((N, N, 4), np.float32)
    t[..., 0] = _noise(r, 5, 5, .62)                                              # vellum's mottling
    s = _noise(r, 256, 2); t[..., 1] = s                                          # grain
    b = _noise(r, 24, 4, .7); b2 = cv2.resize(np.pad(_noise(r, 64, 3), 0), (N, N)); t[..., 2] = .7 * b + .5 * cv2.blur(b2, (31, 3))      # how thickly the pigment lies
    w = _noise(r, 40, 5, .8); t[..., 3] = w                                       # wear
    return t


@njit(cache=True, fastmath=True)
def _paint(buf, gh, nx, ny, tex, inv, page, lx, ly, sweep, flash, warm, out):
    h, w = buf.shape[:2]; n = tex.shape[0]; x0, y0, x1, y1 = page
    for y in range(h):
        for x in range(w):
            u = inv[0] * x + inv[1] * y + inv[2]; v = inv[3] * x + inv[4] * y + inv[5]
            fu = u * .9 + 7000.; fv = v * .9 + 7000.; iu = int(fu); iv = int(fv); a = fu - iu; b = fv - iv; iu %= n; iv %= n; ju = (iu + 1) % n; jv = (iv + 1) % n
            k0 = (1 - a) * (1 - b); k1 = a * (1 - b); k2 = (1 - a) * b; k3 = a * b
            mo = k0 * tex[iv, iu, 0] + k1 * tex[iv, ju, 0] + k2 * tex[jv, iu, 0] + k3 * tex[jv, ju, 0]
            gr = k0 * tex[iv, iu, 1] + k1 * tex[iv, ju, 1] + k2 * tex[jv, iu, 1] + k3 * tex[jv, ju, 1]
            pg = k0 * tex[iv, iu, 2] + k1 * tex[iv, ju, 2] + k2 * tex[jv, iu, 2] + k3 * tex[jv, ju, 2]
            we = k0 * tex[iv, iu, 3] + k1 * tex[iv, ju, 3] + k2 * tex[jv, iu, 3] + k3 * tex[jv, ju, 3]
            d = min(min(u - x0, x1 - u), min(v - y0, y1 - v)) + 7. * mo + 3. * we                    # inside the sheet, ragged
            # the sheet
            m = 1. + .040 * mo + .020 * gr; e = math.exp(-max(d, 0.) / 46.) * .42 + math.exp(-max(d, 0.) / 9.) * .3
            r = 236. * m * (1 - .62 * e); g = 214. * m * (1 - .86 * e); bl = 170. * m * (1 - 1.05 * e)
            if we > 2.3: k = min(1., (we - 2.3) * .5) * .35; r *= 1 - k * .6; g *= 1 - k; bl *= 1 - k * 1.2          # foxing
            A = buf[y, x, 3] / 255.
            if A > 0:
                pb = buf[y, x, 0] / 255.; pgn = buf[y, x, 1] / 255.; pr = buf[y, x, 2] / 255.        # premultiplied
                G = gh[y, x]
                if G > 0:
                    pr = max(0., pr - G); pb = max(0., pb - G)
                P = A - G                                                                            # pigment's share
                th = 1. + .052 * pg + .025 * gr
                op = 1. - .55 * min(1., max(0., (we - 2.05) * 1.2))                                  # rubbed thin here and there
                q = P * (1 - op)
                r = r * (1 - A) + pr * 255. * th * op + q * r; g = g * (1 - A) + pgn * 255. * th * op + q * g; bl = bl * (1 - A) + pb * 255. * th * op + q * bl
                if G > .004:
                    s = (nx[y, x] * lx + ny[y, x] * ly); bu = .06 * pg + .03 * gr
                    band = math.sin(u * .0052 + v * .0031 + sweep + .35 * mo); band = band * band; band = band * band * band
                    band2 = math.sin(u * .013 - v * .007 - sweep * 1.7 + .5 * mo); band2 = max(0., band2) ** 6
                    z = .47 + s * 1.05 + bu + .42 * band + .10 * band2 + flash * (.30 + .30 * band2)
                    z = min(1.25, max(0., z))
                    if z < .45: k = z / .45; cr = 104. + 96. * k; cg = 60. + 78. * k; cb = 14. + 24. * k
                    elif z < .8: k = (z - .45) / .35; cr = 200. + 50. * k; cg = 138. + 66. * k; cb = 38. + 52. * k
                    else: k = min(1., (z - .8) / .45); cr = 250. + 5. * k; cg = 204. + 44. * k; cb = 90. + 132. * k
                    if we > 1.75: k = min(1., (we - 1.75) * 1.3) * .75; cr = cr * (1 - k) + 150. * k; cg = cg * (1 - k) + 70. * k; cb = cb * (1 - k) + 44. * k      # bole
                    r += G * cr; g += G * cg; bl += G * cb
            if d < 0:                                                                                # off the sheet: the pages under it, then the desk
                q = -d
                if q < 26: k = .80 - .10 * math.sin(q * 1.25) - q * .012; r = 196. * k; g = 168. * k; bl = 122. * k
                else:
                    wd = math.sin(v * .021 + 1.4 * mo + .9 * math.sin(u * .004)); k = (.72 + .10 * wd + .05 * gr) * (1 - .72 * math.exp(-(q - 26) / 60.)); r = 74. * k; g = 42. * k; bl = 24. * k
            # candle
            cx = (x - w * .46) / w; cy = (y - h * .40) / h; f = 1.07 - .62 * (cx * cx * 1.05 + cy * cy * 1.0) - .55 * max(0., cx * cx + cy * cy - .22) + warm
            out[y, x, 0] = min(255., bl * f * .985); out[y, x, 1] = min(255., g * f); out[y, x, 2] = min(255., r * f * 1.01)


@njit(cache=True, fastmath=True)
def _goldness(buf, o, lo):
    for y in range(buf.shape[0]):
        for x in range(buf.shape[1]):
            k = (min(float(buf[y, x, 0]), float(buf[y, x, 2])) - float(buf[y, x, 1])) / 255.; o[y, x] = 0. if k < lo else min(1., (k - lo) / (.98 - lo))


_T = None
def light(buf, inv, page, t, flash=0., warm=0.):
    """buf: BGRA premultiplied (BH, BW, 4). inv: buffer pixel -> page, 6 numbers. Returns BGR uint8."""
    global _T
    if _T is None: _T = textures()
    g = np.zeros(buf.shape[:2], np.float32); _goldness(buf, g, .12)
    if g.max() > 0:
        z = max(.5, 1 / math.hypot(inv[0], inv[1])); f = cv2.GaussianBlur(g, (0, 0), 2.6 * z) * .75 + cv2.GaussianBlur(g, (0, 0), 7 * z) * .75
        nx = cv2.Sobel(f, cv2.CV_32F, 1, 0, ksize=3, scale=.9 * z); ny = cv2.Sobel(f, cv2.CV_32F, 0, 1, ksize=3, scale=.9 * z)
    else: nx = ny = g
    out = np.empty(buf.shape[:2] + (3,), np.uint8); a = -.9 + .5 * math.sin(t * 1.1)
    _paint(buf, g, nx, ny, _T, np.asarray(inv, np.float64), np.asarray(page, np.float64), math.cos(a), math.sin(a), t * 1.35, flash, warm, out); return out


def tilt(im, ax, ay):
    """The sheet leaning: ax, ay about -1..1. From the drawn size to the frame's."""
    mx, my = (BW - W) / 2, (BH - H) / 2; dx, dy = 26 * ax, 30 * ay
    src = np.float32([[mx + dx, my + dy], [mx + W + dx, my - dy], [mx + W - dx, my + H + dy], [mx - dx, my + H - dy]])
    return cv2.warpPerspective(im, cv2.getPerspectiveTransform(src, np.float32([[0, 0], [W, 0], [W, H], [0, H]])), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


@njit(cache=True, fastmath=True)
def _curl(A, B, p, slant, R, out):
    """Sheet A rolling off to the left over B. p: where the roll is, 1 (right edge) .. below 0 (gone)."""
    h, w = A.shape[:2]
    for y in range(h):
        f = p * w + slant * (y - h * .5)                       # the roll's right-hand tangent line is at f; the sheet lies flat left of it
        for x in range(w):
            d = x - f; r0 = 0.; g0 = 0.; b0 = 0.; hit = 0
            if d <= 0:
                # flat part, unless the turned-over part covers it
                s = f + math.pi * R - d                        # the turned-over layer, lying back to the left
                if s < w and s >= 0 and p < 1:
                    hit = 2; sx = s; sh = .93 - .20 * math.exp(d / (R * .7))
                else: hit = 1; sx = float(x); q = (f + math.pi * R - w); e = q - d if q > 0 else -d; sh = 1 - .42 * math.exp(-max(0., (-d - max(0., -(w - f - math.pi * R)))) / (R * .55)) if p < 1 else 1.
                if hit == 1 and p < 1:
                    edge = f - (w - f - math.pi * R)           # where the turned-over edge ends
                    k = edge - x if w - f - math.pi * R > 0 else f - x + 0.
                    sh = 1 - .45 * math.exp(-max(0., k) / (R * .5))
            elif d < R:
                th = math.asin(d / R); s1 = f + (math.pi - th) * R; s2 = f + th * R
                if s1 < w: hit = 2; sx = s1; sh = .55 + .42 * math.cos(th) + .16 * math.sin(th * 2)
                elif s2 < w: hit = 1; sx = s2; sh = 1 - .5 * (d / R) ** 2
            if hit == 0:
                k = max(0., d - (R if f + math.pi * R * .5 < w else 0)); sh = 1 - .55 * math.exp(-k / (R * .8))
                for c in range(3): out[y, x, c] = int(B[y, x, c] * sh)
                continue
            i = min(w - 1, max(0, int(sx)))
            if hit == 1:
                for c in range(3): out[y, x, c] = int(A[y, i, c] * sh)
            else:                                              # the sheet's back: vellum with the picture showing through
                lum = (A[y, i, 0] + A[y, i, 1] * 2. + A[y, i, 2]) / 4.; k = .80 + .20 * lum / 200.
                out[y, x, 0] = min(255, int(160 * k * sh)); out[y, x, 1] = min(255, int(204 * k * sh)); out[y, x, 2] = min(255, int(228 * k * sh))


def turn(A, B, u):
    out = np.empty_like(A); e = u * u * (3 - 2 * u); _curl(A, B, 1.08 - 1.55 * e, .22 * (1 - .4 * e), 120., out); return out
