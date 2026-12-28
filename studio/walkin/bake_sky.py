"""The sky of The Starry Night carried on past the edges of the picture and behind what stands in front of it. The wind that crosses the old edge
keeps its colour and its way (the colour is found by walking along the paint until his canvas is reached), then goes over into bands of his own
night; stars the edge cuts are finished with their other half; every new stroke is one of his, lifted and laid again (lift.py)."""
import math
import numpy as np, cv2
import village as R
from lift import Lift, noise, look as at_

MORE = [(300, -560, 250, 1), (1210, -700, 300, 1), (-260, -1080, 240, 1), (760, -1260, 230, 1), (1900, -260, 210, 1), (-330, 120, 190, 1), (240, -1660, 250, 1), (1240, -1780, 260, 1)]                 # swirls of the sky outside the picture: ours, his strokes
NEW = [(700, -170, 0, 1.0, 1.9), (1035, -330, 1, 1.05, .8), (40, -235, 3, 1.15, 2.6), (1390, -215, 2, .95, 4.0), (520, -880, 1, 1.1, 5.2), (760, -640, 0, 1.12, 3.1), (1560, -520, 0, .9, .4), (-170, -350, 1, 1.2, 1.1), (100, -900, 2, 1.0, 2.0),
       (1000, -1060, 3, 1.2, 4.4), (1690, -60, 1, 1.0, 2.9), (1420, -1130, 0, 1.0, 5.6), (1800, 260, 3, 1.1, 1.4), (-330, 430, 0, .8, 2.2), (690, -1600, 0, 1.0, 1.0), (1560, -1480, 1, 1.1, 2.0), (-80, -1430, 3, 1.1, 3.0), (820, -1950, 1, 1.0, 4.0)]                                # x, y, which of GIVE, how big, turned
GIVE = [(913, 105, 78), (1060, 277, 66), (489, 387, 42), (617, 80, 40)]                    # his stars that are whole


def stars(): return R.STARS + [(x, y, GIVE[g][2] * k) for x, y, g, k, _ in NEW]


def field(x, y):
    """The way the paint runs at picture point(s) x, y (unit vectors): round every star, the moon and the swirls, and along the wind elsewhere."""
    u = np.ones_like(x) * 1.0; v = .28 * np.sin(x / 190 + .6) + .10 * np.sin(y / 90) + .20 * np.sin(x / 330 - y / 210) * np.clip(-y / 300, 0, 1); whirl = R.SWIRLS + MORE
    for a, b, r, k in [(*s, 1) for s in stars()] + [(*R.MOON, 1)] + whirl:
        dx, dy = x - a, y - b; d = np.hypot(dx, dy) + 1e-3; w = np.exp(-(d / (r * 1.05)) ** 4) * 6; inw = .35 if (a, b, r, k) in whirl else 0; u = u + w * k * (dy / d - inw * dx / d); v = v + w * k * (-dx / d - inw * dy / d)
    n = np.hypot(u, v) + 1e-6; return u / n, v / n


def paint_sky(img, px, see0, r):
    """see0: where the scan is sky (h x w). Returns the canvas."""
    L = Lift(img, px); x0, y0, x1, y1 = R.CANVAS; H, W = round((y1 - y0) * px), round((x1 - x0) * px); M = np.float32([[1, 0, -x0 * px], [0, 1, -y0 * px]]); see = cv2.warpAffine(see0.astype('u1'), M, (W, H)) > 0; im = cv2.warpAffine(img, M, (W, H)); c = im.copy(); got = see.copy(); hs, ws = see0.shape
    # ---- the other half of every star the edge or the cypress cuts, and of the moon
    def ring(x, y, rr, sx, sy, sr, turn, soft):
        """The disc of radius rr at x, y from the one at sx, sy (radius sr), turned; only where nothing is yet."""
        b = int(rr * 1.32 * px); X, Y = np.meshgrid(np.arange(-b, b + 1, dtype='f4'), np.arange(-b, b + 1, dtype='f4')); k = sr / rr; ca, sa = math.cos(turn) * k, math.sin(turn) * k; U, V = np.float32(sx * px + ca * X - sa * Y), np.float32(sy * px + sa * X + ca * Y); q = cv2.remap(img, U, V, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT); ok = cv2.remap(cv2.erode(see0.astype('u1'), np.ones((3, 3), 'u1')), U, V, cv2.INTER_NEAREST) > 0
        th = np.arctan2(Y, X); d = np.hypot(X, Y) / (rr * px); w = 1.10 + .10 * np.sin(3 * th + sx) + .06 * np.sin(7 * th + sy) + .10 * noise(2 * b + 1, 2 * b + 1, 7 * px, r); a = np.clip((w - d) / soft, 0, 1) * ok; i, j = int(round((y - y0) * px)) - b, int(round((x - x0) * px)) - b; i0, j0, i1, j1 = max(0, i), max(0, j), min(H, i + 2 * b + 1), min(W, j + 2 * b + 1)
        if i1 <= i0 or j1 <= j0: return
        s = np.s_[i0:i1, j0:j1]; t = np.s_[i0 - i:i1 - i, j0 - j:j1 - j]; free = ~got[s]; e = (a[t] * np.maximum(free, np.clip(.9 - cv2.distanceTransform(got[s].astype('u1'), cv2.DIST_L2, 5) / (16 * px) + .35 * noise(*free.shape, 8 * px, r), 0, 1) * (rr > 100)))[..., None]; c[s] = c[s] * (1 - e) + q[t] * e; got[s] |= (a[t] > .6) & free
    for x, y, rr in R.STARS + [R.MOON]:
        if (x, y, rr) != R.STAR: [ring(x, y, rr, x, y, rr, a, .04) for a in (math.pi, math.pi / 2, -math.pi / 2, 2.4, -2.4)]
    for x, y, g, k, a in NEW: s = GIVE[g]; ring(x, y, s[2] * k, *s, a, .08)
    # ---- colour and way, on a coarse net
    q = 8; h, w = int((y1 - y0) / q), int((x1 - x0) / q); X, Y = np.meshgrid(x0 + (np.arange(w) + .5) * q, y0 + (np.arange(h) + .5) * q); down = lambda a: cv2.resize(a.astype('f4'), (w, h), interpolation=cv2.INTER_AREA); k = down(see); col = down(np.where(see[..., None], im, 0)); g = lambda a, s: cv2.GaussianBlur(a, (0, 0), s); kn = k > .6; soft = g(col, 1.1) / (g(k, 1.1)[..., None] + 1e-4)
    fu, fv = field(X, Y); far = cv2.distanceTransform((~kn).astype('u1'), cv2.DIST_L2, 5) * q
    tc, ts = tensor_down(L, see0, M, W, H, down); m = down(see) + 1e-3; tc, ts = tc / m, ts / m; a = b = d = 0
    for j, s in enumerate((1.5, 4, 12, 40)): e = 1e-2 ** j; a, b, d = a + e * g(np.where(kn, tc, 0), s), b + e * g(np.where(kn, ts, 0), s), d + e * g(kn.astype('f4'), s)
    e = np.exp(-(far / 95) ** 2) * (1 - round_(X, Y)); cc, ss = (1 - e) * (fu * fu - fv * fv) + e * 1.6 * a / (d + 1e-12), (1 - e) * 2 * fu * fv + e * 1.6 * b / (d + 1e-12); an = .5 * np.arctan2(g(ss, .8), g(cc, .8)); vx, vy = np.cos(an), np.sin(an); sg = np.sign(vx * fu + vy * fv); sg[sg == 0] = 1; vx, vy = vx * sg, vy * sg
    # walk along the paint, both ways, until his canvas is reached
    tint = np.zeros((h, w, 3), 'f4'); tw = np.zeros((h, w), 'f4'); lic = np.zeros((h, w), 'f4'); n0 = g(r.normal(0, 1, (h, w)).astype('f4'), 1.5); n0 /= n0.std()
    for sgn in (1, -1):
        px_, py_ = np.meshgrid(np.arange(w, dtype='f4'), np.arange(h, dtype='f4')); on = np.ones((h, w), bool)
        for t in range(90):
            u, v = cv2.remap(vx, px_, py_, 1, borderMode=1), cv2.remap(vy, px_, py_, 1, borderMode=1); px_, py_ = np.float32(px_ + sgn * u * .8), np.float32(py_ + sgn * v * .8); at = cv2.remap(k, px_, py_, 1) > .8; hit = on & at & ~kn
            if hit.any(): z = math.exp(-(t * .8 * q) / 170); cl = cv2.remap(soft, px_, py_, 1, borderMode=1); tint[hit] += z * cl[hit]; tw[hit] += z
            on &= ~at
            if t < 34: lic += cv2.remap(n0, px_, py_, 1, borderMode=4) * (1 - t / 34)
    lic = g(lic, .8); lic = (lic - lic.mean()) / lic.std(); sp = np.zeros_like(lic)
    for a, b, rr, _ in MORE: d = np.hypot(X - a, Y - b) / rr; sp += np.exp(-(d / .95) ** 4) * (.75 + .9 * np.cos(d * 8.5 - 1.6 * np.arctan2(Y - b, X - a)))
    lic = .85 * lic + sp + .55 * np.sin(Y / 105 + 1.3 * np.sin(X / 270) + .5) - .25; rank = np.argsort(np.argsort(lic.ravel())).reshape(h, w) / lic.size; sky = kn & (Y < 520) & (round_(X, Y) < .1); pal = soft[sky]; pal = pal[np.argsort(pal @ [.114, .587, .299])]; pal = cv2.blur(pal.reshape(-1, 1, 3), (1, 301)).reshape(-1, 3); night = pal[np.int32((.03 + .90 * rank ** 1.12) * (len(pal) - 1))]
    near = np.zeros((h, w, 3), 'f4'); nw = np.zeros((h, w), 'f4')
    for j, s in enumerate((2, 6, 18, 60)): e = 1e-3 ** j; near += e * g(np.where(kn[..., None], soft, 0), s); nw += e * g(kn.astype('f4'), s)
    near /= nw[..., None] + 1e-20; ta = tint / (tw[..., None] + 1e-6); z = np.clip(tw * 1.3, 0, 1)[..., None]; e = np.exp(-(far / 45) ** 2)[..., None]; T = night * (1 - z) + ta * z; T = T * (1 - .45 * e) + near * .45 * e; T[kn] = soft[kn]; low = (np.clip((Y - 470 - 60 * lic) / 220, 0, 1) * ~kn)[..., None]; T = T * (1 - low) + low * (.72 * (ta * z + near * (1 - z)) + .28 * T); T = np.float32(T); an2 = np.stack([vx, vy], -1).astype('f4')
    du, dv = np.gradient(vx), np.gradient(vy); ux, uy, wx, wy = du[1], du[0], dv[1], dv[0]; ku, kv = vx * ux + vy * uy, vx * wx + vy * wy; bend = np.clip((vx * kv - vy * ku) / (q * px), -1 / (22 * px), 1 / (22 * px)).astype('f4')
    look = lambda a, x, y: at_(a, x / px / q - .5, y / px / q - .5)
    def way(x, y): v = look(an2, x, y); return np.arctan2(v[:, 1], v[:, 0]) + r.normal(0, .07, len(x)), look(bend, x, y)
    shade = lambda s: lambda x, y: look(T, x, y) * (1 + r.normal(0, s, len(x)))[:, None]
    sure = see0 & (np.fromfunction(lambda i, j: round_(j / px, i / px), see0.shape) < .1); p = L.pool(sure, 60, 15, 9000); p2 = L.pool(sure, 46, 10.5, 9000)
    miss = ~got; base = cv2.resize(T, (W, H), interpolation=cv2.INTER_LINEAR); c[miss] = base[miss]; edge = cv2.dilate(miss.astype('u1'), np.ones((3, 3), 'u1')) > 0; L.fill(c, edge, p, way, shade(.07), r, 2.8, .30); L.fill(c, miss, p2, way, shade(.12), r, .9, .5)
    # ---- over the old edge, an uneven band of the same strokes, in the colours they cover
    d = cv2.distanceTransform(see.astype('u1'), cv2.DIST_L2, 5) / px; wide = 26 + 26 * noise(H, W, 60 * px, r); band = see & (d < wide); free = 1 - cv2.resize(np.float32(round_(X, Y)), (W, H)); band &= free > .75
    ys, xs = np.nonzero(band); n = int(len(xs) / (46 * 10.5 * px * px * .62) * 1.0); i = r.randint(0, len(xs), n); x, y = xs[i], ys[i]; a, b = way(x, y); L.lay(c, p2, x, y, a, b, c[y, x] * .35 + look(T, x, y) * .65, r, .15)
    return c


def round_(X, Y):
    """1 on a star or the moon, 0 away from them."""
    o = np.zeros(np.shape(X), 'f4')
    for a, b, rr in stars() + [R.MOON]:
        if (a, b, rr) != R.STAR: o = np.maximum(o, np.exp(-(np.hypot(X - a, Y - b) / (rr * 1.12)) ** 10))
    return o


def tensor_down(L, see0, M, W, H, down): f = lambda a: down(cv2.warpAffine(np.where(see0, a, 0).astype('f4'), M, (W, H))); return f(L.c), f(L.s)
