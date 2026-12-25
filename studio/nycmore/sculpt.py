"""Smooth sculpture from distance fields, and the Statue of Liberty made of it. Metres, her heels at z 0, facing +x; about 46 m to the tip of the flame, as the real one."""
import math
import numpy as np


def nets(f, lo, hi, h):
    """Surface nets: a quad mesh of f(x, y, z) = 0 in a box, step h."""
    ax = [np.arange(a, b + h, h) for a, b in zip(lo, hi)]; X = np.stack(np.meshgrid(*ax, indexing='ij'), -1); s = X.shape[:3]; D = np.concatenate([f(X[i:i + 16].reshape(-1, 3)).reshape(-1, *s[1:]) for i in range(0, s[0], 16)]).astype('f4'); I = D < 0
    c = np.zeros(tuple(n - 1 for n in s) + (3,), 'f4'); w = np.zeros(tuple(n - 1 for n in s), 'f4')
    for a in range(3):
        for i in (0, 1):
            for j in (0, 1):
                b = [k for k in range(3) if k != a]; sl0, sl1 = [None] * 3, [None] * 3; sl0[a] = slice(0, -1); sl1[a] = slice(1, None)
                for q, o in zip(b, (i, j)): sl0[q] = sl1[q] = slice(o, (s[q] - 1 + o))
                d0, d1 = D[tuple(sl0)], D[tuple(sl1)]; x = (d0 < 0) != (d1 < 0); t = np.where(x, d0 / np.where(x, d0 - d1, 1), 0); p = np.zeros(c.shape, 'f4'); p[..., a] = t; p[..., b[0]] = i; p[..., b[1]] = j; c += p * x[..., None]; w += x
    on = w > 0; idx = -np.ones(on.shape, int); idx[on] = np.arange(on.sum()); V = (np.argwhere(on) + c[on] / w[on][:, None]) * h + np.array(lo); F = []
    for a in range(3):
        b, e = [(1, 2), (2, 0), (0, 1)][a]; sl0 = [slice(1, -1)] * 3; sl0[a] = slice(0, -1); sl1 = list(sl0); sl1[a] = slice(1, None); A, B = I[tuple(sl0)], I[tuple(sl1)]; k = np.argwhere(A != B); off = np.ones(3, int); off[a] = 0; k0 = k + off; fl = A[A != B]; q = []
        for db, de in ((1, 1), (0, 1), (0, 0), (1, 0)): z = k0.copy(); z[:, b] -= db; z[:, e] -= de; q.append(idx[z[:, 0], z[:, 1], z[:, 2]])
        q = np.stack(q, 1); q[~fl] = q[~fl][:, ::-1]; F.append(q)
    return V, np.concatenate(F)


L2 = lambda p: np.sqrt((p * p).sum(-1))
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def ell(p, c, r): q = (p - np.array(c, 'f4')) / np.array(r, 'f4'); k = L2(q); return (k - 1) * min(r) * .9
def cap(p, a, b, ra, rb): a, b = np.array(a, 'f4'), np.array(b, 'f4'); d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1); return L2(p - a - t[:, None] * d) - (ra + (rb - ra) * t)
def box(p, c, s, r=.1, M=None): q = p - np.array(c, 'f4'); q = q if M is None else q @ np.array(M, 'f4'); d = np.abs(q) - (np.array(s, 'f4') - r); return L2(np.maximum(d, 0)) + np.minimum(d.max(-1), 0) - r


def rays(): return [(math.radians(a), 3.6) for a in (14, 39, 64.5, 90, 115.5, 141, 166)]
CROWN = np.array([.15, 0, 32.95])                    # the middle of the diadem
def ray_dir(a): t = math.radians(24); return np.array([math.sin(a) * math.sin(t), math.cos(a), math.sin(a) * math.cos(t)])
def ray_foot(a): return CROWN + ray_dir(a) * np.array([1, 1.62, 1.55])


def body(p):
    x, y, z = p.T; th = np.arctan2(y, x); d = np.full(len(p), 1e3, 'f4'); prof = np.interp(z, [0, 1, 6, 12, 18, 22, 26, 28], [4.9, 4.75, 4.2, 3.9, 3.55, 3.2, 2.9, 1.6]); sway = .35 * np.sin(z * .16); fold = (.30 * np.sin(13 * th + 1.3 * np.sin(z * .22) + .10 * z) + .14 * np.sin(23 * th - .16 * z)) * np.clip((21 - z) / 9, 0, 1)
    r = np.sqrt((x / .86) ** 2 + ((y - sway) / 1.0) ** 2); d = np.maximum((r - prof - fold) * .72, np.maximum(-z, z - 27.6)); d = smin(d, ell(p, (.1, 0, 24.6), (2.6, 3.7, 3.6)), 1.2); d = smin(d, ell(p, (1.35, -1.35, 24.5), (1.25, 1.25, 1.35)), .7); d = smin(d, ell(p, (1.35, 1.35, 24.5), (1.25, 1.25, 1.35)), .7)
    # the stola thrown over her left shoulder, falling in slanted folds
    s = np.sin((z * .95 + y * 1.15 - .4 * x) * 1.75); d = d - np.clip(1 - np.abs(z - 19.5) / 8.5, 0, 1) * .16 * s * (z < 28)
    d = smin(d, cap(p, (0, 0, 27), (.12, 0, 30.4), 1.35, 1.05), .7); d = smin(d, cap(p, (0, -3.0, 26.6), (.35, -4.6, 31.6), 1.5, 1.12), .9); d = smin(d, cap(p, (.35, -4.6, 31.6), (.75, -4.95, 37.6), 1.05, .62), .5); arm = p - np.array([.35, -4.3, 29.4]); d = smin(d, ell(p, (.2, -4.0, 28.6), (1.7, 1.45, 2.7)) - .13 * np.sin(5.5 * np.arctan2(arm[:, 1], arm[:, 0]) + z), .5)
    d = smin(d, cap(p, (0, 3.0, 26.4), (.5, 4.5, 21.4), 1.55, 1.25), .8); d = smin(d, cap(p, (.5, 4.5, 21.4), (3.1, 3.7, 20.4), 1.05, .62), .5); d = smin(d, ell(p, (3.35, 3.6, 20.5), (.75, .55, .8)), .3); d = smin(d, ell(p, (.2, 4.8, 19.2), (1.5, 1.0, 3.6)) - .14 * np.sin(6 * np.arctan2(y - 4.8, x) + .4 * z), .6)
    a = math.radians(-14); M = [[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]; b = math.radians(28); Mz = np.array([[math.cos(b), -math.sin(b), 0], [math.sin(b), math.cos(b), 0], [0, 0, 1]]); d = np.minimum(d, box(p, (2.35, 4.6, 23.2), (.36, 2.05, 3.5), .12, (Mz @ np.array(M)).tolist()))
    d = smin(d, ell(p, (.85, -5.0, 38.4), (.75, .72, .95)), .25); d = np.minimum(d, cap(p, (.8, -5.0, 36.9), (.9, -5.0, 40.5), .28, .62)); d = np.minimum(d, box(p, (0, 0, -.5), (5.4, 5.4, .5), .1)); q = p - np.array([.9, -5.0, 0]); rr = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2); d = np.minimum(d, np.maximum(rr - 1.95, np.abs(z - 40.75) - .26)); d = np.minimum(d, np.maximum(np.abs(rr - 1.8) - .10, np.abs(z - 41.4) - .45)); return np.minimum(d, np.maximum(rr - .95, np.abs(z - 41.9) - 1.0))


def flame(p):
    q = p - np.array([.9, -5.0, 43.6]); z = q[:, 2]; r = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2); t = np.arctan2(q[:, 1], q[:, 0]); return (r - np.interp(z, [-1.1, -.6, .4, 1.4, 2.5], [.7, 1.1, 1.0, .55, .02]) * (1 + .20 * np.sin(5 * t + 2.4 * z))) * .6


def head(p):
    """Head, hair and diadem, fine enough to stand on."""
    x, y, z = p.T; ay = np.abs(y); q = np.stack([x, ay, z], 1); d = ell(p, (-.10, 0, 32.0), (1.62, 1.40, 1.78)); d = smin(d, ell(p, (.42, 0, 30.75), (1.02, .92, 1.10)), .55); d = smin(d, ell(p, (1.02, 0, 30.05), (.42, .50, .36)), .30)          # skull, jaw, chin
    d = smin(d, cap(p, (0, 0, 28), (.02, 0, 30.4), 1.10, .98), .5); d = smin(d, ell(q, (.92, .62, 30.95), (.46, .42, .50)), .30); brow = cap(q, (1.44, .10, 31.98), (1.02, .92, 31.92), .17, .12); d = smin(d, brow, .16)
    d = smax(d, -ell(q, (1.66, .50, 31.62), (.34, .34, .22)), .16); d = smin(d, ell(q, (1.16, .48, 31.60), (.26, .30, .20)), .05); d = smin(d, cap(q, (1.38, .22, 31.68), (1.30, .80, 31.62), .045, .035), .04)                       # sockets, eyes, lids
    d = smin(d, cap(p, (1.46, 0, 31.9), (1.86, 0, 31.02), .13, .20), .12); d = smin(d, ell(q, (1.60, .15, 30.98), (.20, .14, .12)), .06); d = smin(d, cap(q, (1.50, 0, 30.60), (1.30, .36, 30.55), .105, .04), .05); d = smin(d, cap(q, (1.47, 0, 30.42), (1.28, .32, 30.47), .12, .04), .05)
    h = ell(p, (-.42, 0, 32.15), (1.62, 1.62, 1.75)); an = np.arctan2(z - 31.7, ay + .01); w = .085 * np.sin(17 * (an + .30 * x) + 1.4 * np.sin(2.3 * x)); h = smin(h, ell(p, (-1.75, 0, 31.2), (.85, .85, .75)), .4) + w; h = smax(h, x - (.62 + .10 * np.sin(9 * z)), .2); h = smax(h, -(z - 30.5 + .35 * x), .3); d = smin(d, h, .07)
    c = p - CROWN; t = math.radians(-16); u = c[:, 0] * math.cos(t) - c[:, 2] * math.sin(t); v = c[:, 0] * math.sin(t) + c[:, 2] * math.cos(t); r = np.sqrt((u / 1.03) ** 2 + (y / 1.0) ** 2); rim = 1.70 + .16 * np.clip(v + .1, 0, 1); hi = .30 + .30 * np.clip(u / 1.7, -.6, 1)
    band = np.maximum(np.abs(r - rim) - .15, np.abs(v - .10) - hi); a = np.arctan2(y, u); k = np.cos(a * 25); win = np.maximum(np.maximum(-(k - .35) * .12, np.abs(v - .16) - .20 * np.clip(.4 + u, 0, 1)), 1.62 - r); band = smax(band, -win, .03); band = np.minimum(band, np.sqrt((r - rim - .02) ** 2 + (v - .10 - hi) ** 2) - .11); band = np.minimum(band, np.sqrt((r - rim - .02) ** 2 + (v - .10 + hi) ** 2) - .10); d = np.minimum(d, band)
    return np.minimum(d, ell(p, (-.1, 0, 33.05), (1.62, 1.62, .72)))
