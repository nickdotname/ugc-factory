#!/usr/bin/env python3
"""earth.data.live, style `drops` (2026-12-22, Dylan: "higher quality 3D earth data live ones"): three raindrops land a few steps
apart on one summit. The camera flies down the valley behind one of them, climbs until it is over a continent, and each drop
ends somewhere else, one on each of the last bars. The river each one meets lights up from its mouth to its springs as the drop goes by.

    python studio/drops_video.py SONG_DIR SEED OUT.mp4 [--steps 0,2,5,7 | --frames a,b]    (CQ_WINDOW="t0,t1")

Nothing is drawn by hand: studio/data/drops is made by scripts/build_drops.py (Copernicus DEM: which way the water runs from the
summit; HydroRIVERS: the way to the end, reach by reach; NOAA ETOPO 2022; Sentinel-2 cloudless 2016; Natural Earth towns). The three
drops travel at one speed, so the shortest way is there first. Height is drawn 1.3 times as tall close up and more from far away
(EX), and that is said on screen. Knobs: place (SUBJECT)."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import earth3d as E

DATA = os.path.join(E.HERE, 'data', 'drops'); ER = 6371.0072; GRID = (640, 448, 448, 448)
RED, GOLD, BLUE = '#ff4660', '#ffbe26', '#2aaeff'
# the title, then for each drop from the shortest way to the longest: the river that carries it, where it ends, its colour
PLACES = {
    'alps': ('3 raindrops.<br>1 mountain.', 'Switzerland', [('Po', 'ADRIATIC', RED), ('Rhine', 'NORTH SEA', GOLD), ('Danube', 'BLACK SEA', BLUE)], ''),
    'montana': ('3 raindrops.<br>1 mountain.', 'Montana', [('Columbia', 'PACIFIC', RED), ('Nelson', 'HUDSON BAY', GOLD), ('Missouri', 'GULF OF MEXICO', BLUE)], ''),
    'bohemia': ('3 raindrops.<br>1 mountain.', 'the Czech border', [('Oder', 'BALTIC SEA', RED), ('Elbe', 'NORTH SEA', GOLD), ('Danube', 'BLACK SEA', BLUE)], ''),
    'africa': ('3 raindrops.<br>1 hill.', 'Central Africa', [('Chari', 'LAKE CHAD', RED), ('Congo', 'ATLANTIC', GOLD), ('Nile', 'MEDITERRANEAN', BLUE)], 'one never reaches the sea'),
    'pennsylvania': ('3 raindrops.<br>1 hill.', 'Pennsylvania', [('Susquehanna', 'CHESAPEAKE', RED), ('Genesee', 'ST. LAWRENCE', GOLD), ('Allegheny', 'GULF OF MEXICO', BLUE)], '')}
# HydroRIVERS stops where the tide takes over; the last stretch of these three, down the middle of the estuary to open water
TIDE = {('montana', 0): [(46.21, -123.75), (46.25, -124.06)], ('bohemia', 0): [(53.72, 14.52), (53.84, 14.30), (53.93, 14.28)],
        ('bohemia', 1): [(53.60, 9.57), (53.72, 9.47), (53.83, 9.33), (53.88, 9.10), (53.87, 8.75), (53.97, 8.60)]}
EX = [(2, 1.3), (30, 1.6), (200, 2.3), (1500, 5.5), (9000, 13)]                       # camera distance in km -> how many times too tall
BAKE = (1.5, 2.2, 4.0, 10.0)


def record(name):
    with open(os.path.join(DATA, name + '.json'), encoding='utf-8') as fh: R = json.load(fh)
    for b, d in enumerate(R['drops']):
        for la, lo in TIDE.get((name, b), []):
            p = d['path'][-1]; km = 111.2 * math.hypot(la - p[0], (lo - p[1]) * math.cos(math.radians(la)))
            for k in range(1, 9): d['path'].append([p[0] + (la - p[0]) * k / 8, p[1] + (lo - p[1]) * k / 8, p[2] + km * k / 8, 0.])
            d['km'] += km; d['line_km'] += km; d['end'] = [la, lo]
    return R


def rgb(c): return [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]


class Frame:
    """Kilometres east, up and south of the summit's place on the sea-level sphere (three.js axes)."""
    def __init__(self, lat, lon):
        import numpy as np
        a, o = math.radians(lat), math.radians(lon); self.U = np.array([math.cos(a) * math.cos(o), math.cos(a) * math.sin(o), math.sin(a)]); self.X = np.array([-math.sin(o), math.cos(o), 0.]); self.N = np.cross(self.U, self.X)

    def at(self, lat, lon):
        import numpy as np
        a, o = np.radians(lat), np.radians(lon); v = np.stack([np.cos(a) * np.cos(o), np.cos(a) * np.sin(o), np.sin(a)], -1); return np.stack([v @ self.X * ER, (v @ self.U - 1) * ER, -(v @ self.N) * ER], -1)


def forward(la, lo, lat0, lon0):
    """Degrees -> km east and north of a centre, Lambert equal area (as scripts/build_drops.py wrote the squares)."""
    import numpy as np
    a, b, p, q = math.radians(lat0), math.radians(lon0), np.radians(la), np.radians(lo); k = np.sqrt(2 / np.maximum(1e-6, 1 + math.sin(a) * np.sin(p) + math.cos(a) * np.cos(p) * np.cos(q - b))); return ER * k * np.cos(p) * np.sin(q - b), ER * k * (math.cos(a) * np.sin(p) - math.sin(a) * np.cos(p) * np.cos(q - b))


def inverse(x, y, lat0, lon0):
    import numpy as np
    a, b = math.radians(lat0), math.radians(lon0); r = np.maximum(1e-9, np.hypot(x, y)); c = 2 * np.arcsin(np.clip(r / (2 * ER), 0, 1)); s, k = np.sin(c), np.cos(c); return np.degrees(np.arcsin(np.clip(k * math.sin(a) + y * s * math.cos(a) / r, -1, 1))), np.degrees(b + np.arctan2(x * s, r * math.cos(a) * k - y * math.sin(a) * s))


def bil(z, u, v):
    """z at u (east) and v (south), 0 to 1 across the square."""
    import cv2, numpy as np
    n = z.shape[0]; u, v = np.atleast_1d(u), np.atleast_1d(v); return cv2.remap(z, (u * n - .5).astype(np.float32).reshape(1, -1), (v * n - .5).astype(np.float32).reshape(1, -1), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(u.shape + z.shape[2:]) if u.size < 32000 else cv2.remap(z, (u * n - .5).astype(np.float32), (v * n - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def shoulder(c, a=.30, top=.50):
    import numpy as np
    return np.where(c > a, a + (top - a) * (1 - np.exp(-(np.maximum(c, a) - a) / (top - a))), c)


WATER = [(-7000, '#04122e'), (-4000, '#08214a'), (-1500, '#0f3a6b'), (-200, '#1d6391'), (0, '#2b7ba3')]


def lakes(to_px, n):
    """Natural Earth's big lakes on an n[0] x n[1] picture, 0 to 1. to_px(lat, lon) -> x, y in pixels."""
    import cv2, numpy as np
    m = np.zeros((n[1], n[0]), np.uint8)
    with open(os.path.join(DATA, 'lakes.json'), encoding='utf-8') as fh: L = json.load(fh)
    for l in L:
        q = [np.stack(to_px(*np.array(r).T), 1) for r in l['rings']]
        if max(abs(r).max() for r in q) < 4 * n[0]: cv2.fillPoly(m, [np.round(r * 16).astype(np.int32) for r in q], 255, cv2.LINE_AA, 4)
    return m.astype(np.float32) / 255


def planet():
    """The whole Earth in the squares' own light and water, linear rgb, 3072 x 1536."""
    import cv2, numpy as np
    im = cv2.imread(os.path.join(DATA, 'globe.webp'))[..., ::-1].astype(np.float32) / 255; im = im ** 2.2; h, w = im.shape[:2]; z = cv2.resize(E.heights('world'), (w, h), interpolation=cv2.INTER_AREA)
    lake = lakes(lambda la, lo: ((lo + 180) / 360 * w - .5, (90 - la) / 180 * h - .5), (w, h)); z = np.where(lake > .5, np.minimum(z, -200), z); land = (np.clip((z + 3) / 6, 0, 1) * (1 - lake))[..., None]; g = im @ np.float32([.3, .59, .11]); im = np.clip(g[..., None] + (im - g[..., None]) * 1.18, 0, 1); im = .62 * (1 - np.exp(-im * 2.7)) + .010; b = np.pad(cv2.GaussianBlur(z, (0, 0), .8), 1, mode='edge'); sl = np.clip(1 + (b[2:, 2:] - b[:-2, :-2]) / 2600., .55, 1.35)[..., None]
    return shoulder((im * land * np.float32([1.12, .99, .85]) + E.ramp(z, WATER) * (1 - land) * np.float32([.95, .95, .95])) * sl).astype(np.float32)


def ground(name, R, cols, work):
    """The four squares: lit pictures, meshes, and the rivers that light up. Returns (files, levels for the page, height at a point)."""
    import cv2, numpy as np
    F = Frame(*R['meet']); L = R['levels']; Z = []; files = {}; out = []; P = lambda s: os.path.join(DATA, '%s_%s' % (name, s)); W = lambda s: os.path.join(work, s)
    for j in range(4):
        z = cv2.imread(P('%d.jp2' % j), cv2.IMREAD_UNCHANGED)
        if z is None: print('not rendered: no ground for', name); raise SystemExit(3)
        Z.append(z.astype(np.float32) - E.OFF)
    world = planet(); pics = [None] * 4; lakes_ = [None] * 4; dry = [None] * 4; edge = lambda n: np.clip((1 - np.abs(np.linspace(-1, 1, n))) / .10, 0, 1)
    def outer(j, n):
        g = ((np.arange(n) + .5) / n * 2 - 1) * L[j][2]; X, Y = np.meshgrid(g, -g); la, lo = inverse(X, Y, L[j][0], L[j][1]); x, y = forward(la, lo, *L[j + 1][:2]); h = L[j + 1][2]; return (x / h + 1) / 2, (1 - y / h) / 2
    for j in (3, 2, 1, 0):                                                          # from the outside in: the edge of a square runs into the one round it
        n = Z[j].shape[0]
        if j < 3: u, v = outer(j, n); e = np.minimum.outer(edge(n), edge(n)); e = e * e * (3 - 2 * e); Z[j] = Z[j] * e + bil(Z[j + 1], u, v) * (1 - e)
        k = 900 if j else n; s = cv2.resize(Z[j], (k, k), interpolation=cv2.INTER_AREA); sun, amb = E.bake(np.maximum(s, 0) + np.minimum(s, 0) * .35, 2 * L[j][2] / k, BAKE[j], az=318, alt=30, sky=8); T = 2048
        p = cv2.imread(P('%d.webp' % j))[..., ::-1].astype(np.float32) / 255; p = cv2.resize(p, (T, T), interpolation=cv2.INTER_AREA) ** 2.2; g = p @ np.float32([.3, .59, .11]); p = np.clip(g[..., None] + (p - g[..., None]) * 1.18, 0, 1); p = .62 * (1 - np.exp(-p * 2.7)) + .010      # lifted, with the snow held back
        z = cv2.resize(Z[j], (T, T), interpolation=cv2.INTER_CUBIC); land = np.clip((z - (-6 if j > 1 else -400)) / 6, 0, 1)[..., None]; land = cv2.GaussianBlur(land, (0, 0), .8)
        px = lambda la, lo: tuple((v / L[j][2] * s_ + 1) / 2 * T - .5 for v, s_ in zip(forward(la, lo, *L[j][:2]), (1, -1))); lake = lakes(px, (T, T)); lakes_[j] = lake; land = (land * (1 - lake))[..., None]; dry[j] = land[..., 0]
        water = E.ramp(np.where(lake > 0, np.minimum(z, -600), z), WATER); p = p * land + water * (1 - land); sun, amb = (cv2.resize(q.astype(np.float32), (T, T), interpolation=cv2.INTER_CUBIC) for q in (sun, amb))
        c = p * (np.clip(sun, 0, 1.6)[..., None] * np.float32([1.16, .96, .72]) + np.clip(amb, 0, 1)[..., None] * np.float32([.22, .33, .55])); c = shoulder(c)
        if j < 3: u, v = outer(j, T); e = np.minimum.outer(edge(T), edge(T)); e = (e * e * (3 - 2 * e))[..., None]; c = c * e + bil(pics[j + 1], u, v) * (1 - e)
        else: g = ((np.arange(T) + .5) / T * 2 - 1) * L[3][2]; X, Y = np.meshgrid(g, -g); la, lo = inverse(X, Y, *L[3][:2]); lo = (lo + 180) % 360 - 180; q = cv2.remap(world, ((lo + 180) / 360 * world.shape[1] - .5).astype(np.float32), ((90 - la) / 180 * world.shape[0] - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); e = np.minimum.outer(edge(T), edge(T)); e = (e * e * (3 - 2 * e))[..., None]; c = c * e + q * (1 - e)
        pics[j] = c.astype(np.float32); files['g%d.jpg' % j] = W('g%d.jpg' % j); E.write_rgb(files['g%d.jpg' % j], c ** (1 / 2.2), 93)
    meshes = []
    for j in range(4):
        la0, lo0, h = L[j]; z = Z[j]; n = z.shape[0]; gn = GRID[j]; t = np.linspace(-1, 1, gn); X, Y = np.meshgrid(t * h, -t * h); la, lo = inverse(X, Y, la0, lo0); m = bil(cv2.GaussianBlur(z, (0, 0), n / gn / 2.6), (X / h + 1) / 2, (1 - Y / h) / 2).astype(np.float32); meshes.append(m); b = F.at(la, lo)
        x, y = forward(la, lo, *L[j - 1][:2]) if j else (X * 0 + 9, Y * 0 + 9); q = L[j - 1][2] if j else 1; np.concatenate([b, (np.maximum(m, 0) / 1000)[..., None], (x / q)[..., None], (y / q)[..., None]], -1).astype('<f4').tofile(W('m%d.bin' % j)); files['m%d.bin' % j] = W('m%d.bin' % j)
        if j:
            li = cv2.imread(P('%d_light.webp' % j), 0).astype(np.float32) / 255; who = cv2.imread(P('%d_which.png' % j), 0); wn = cv2.imread(P('%d_when.png' % j), 0); T = li.shape[0]; col = np.float32([[.10, .20, .30]] + [[v ** 2.2 for v in rgb(c)] for c in cols]); li = np.clip(li - .05, 0, 1) ** 1.25 * (1 - cv2.resize(lakes_[j], (T, T), interpolation=cv2.INTER_AREA))      # HydroRIVERS runs its lines on through the lakes
            up = lambda a, k: cv2.resize(a, (T, T), interpolation=k); glow = np.clip(col[up(who, cv2.INTER_NEAREST)] * li[..., None] * 1.25, 0, 1); files['r%d.jpg' % j] = W('r%d.jpg' % j); E.write_rgb(files['r%d.jpg' % j], glow ** (1 / 2.2), 92)
            tint = np.stack([(who == k).astype(np.float32) for k in (1, 2, 3)], -1); tint = cv2.GaussianBlur(cv2.resize(tint, (1024, 1024), interpolation=cv2.INTER_LINEAR), (0, 0), 1.6) * cv2.resize(dry[j], (1024, 1024), interpolation=cv2.INTER_AREA)[..., None]; files['t%d.png' % j] = W('t%d.png' % j); cv2.imwrite(files['t%d.png' % j], (tint[..., ::-1] * 255).astype(np.uint8))
            files['w%d.png' % j] = W('w%d.png' % j); cv2.imwrite(files['w%d.png' % j], cv2.GaussianBlur(cv2.resize(wn, (1024, 1024), interpolation=cv2.INTER_LINEAR), (0, 0), 1.2))
        out.append(dict(half=h, cut=j > 0))
    files['globe.jpg'] = W('globe.jpg'); E.write_rgb(files['globe.jpg'], world ** (1 / 2.2), 90)
    def height(la, lo):
        """Kilometres above the sea of the mesh that is drawn there."""
        la, lo = np.atleast_1d(la).astype(float), np.atleast_1d(lo).astype(float); r = np.zeros(la.shape, np.float32); done = np.zeros(la.shape, bool)
        for j in range(4):
            x, y = forward(la, lo, *L[j][:2]); h = L[j][2]; ok = ~done & (np.abs(x) < h * .985) & (np.abs(y) < h * .985)
            if ok.any(): m = meshes[j]; u, v = (x[ok] / h + 1) / 2 * (len(m) - 1), (1 - y[ok] / h) / 2 * (len(m) - 1); r[ok] = cv2.remap(m, u.astype(np.float32)[None], v.astype(np.float32)[None], cv2.INTER_LINEAR)[0]; done |= ok
        return np.maximum(r, 0) / 1000
    return files, out, height, F


def gauss(a, sg):
    import numpy as np
    r = int(sg * 3) + 1; k = np.exp(-np.arange(-r, r + 1) ** 2 / 2. / sg / sg); k /= k.sum(); a = np.asarray(a, float); b = a.reshape(len(a), -1); p = np.pad(b, ((r, r), (0, 0)), mode='edge'); return np.stack([np.convolve(p[:, i], k, 'valid') for i in range(b.shape[1])], 1).reshape(a.shape)


def pchip(xs, ys, x):
    """Smooth, never overshooting, through every key."""
    import numpy as np
    xs, ys = np.asarray(xs, float), np.asarray(ys, float); h = np.diff(xs); d = np.diff(ys) / h; m = np.zeros(len(xs)); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(xs) - 1): m[i] = 0 if d[i - 1] * d[i] <= 0 else 3 * (h[i - 1] + h[i]) / ((2 * h[i] + h[i - 1]) / d[i - 1] + (h[i] + 2 * h[i - 1]) / d[i])
    x = np.clip(x, xs[0], xs[-1]); i = np.clip(np.searchsorted(xs, x, 'right') - 1, 0, len(h) - 1); t = (x - xs[i]) / h[i]; return ys[i] * (1 + 2 * t) * (1 - t) ** 2 + m[i] * h[i] * t * (1 - t) ** 2 + ys[i + 1] * t * t * (3 - 2 * t) + m[i + 1] * h[i] * t * t * (t - 1)


def aim(az, el):
    """Unit vectors of a camera at bearing az (degrees, where it stands) and height el: back, right, up."""
    import numpy as np
    a, e = math.radians(az), math.radians(el); b = np.array([math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)]); r = np.array([-math.cos(a), 0, -math.sin(a)]); r = np.cross([0, 1, 0], b); r /= np.linalg.norm(r); return b, r, np.cross(b, r)


def plan(song_dir, seed, t0, work):
    import numpy as np, knobs as K, random
    r = random.Random(seed * 7919 + 89); place = K.pick('place', list(PLACES), r); R = record(place); title, where, who, last = PLACES[place]; D = R['drops']; cols = [w[2] for w in who]; clock = E.Clock(song_dir, t0, 8, least=1.9); n = clock.n; st = np.array(clock.st)
    files, levels, height, F = ground(place, R, cols, work); ex = lambda d: np.interp(np.log(np.maximum(d, .5)), [math.log(a) for a, _ in EX], [b for _, b in EX])
    # the routes, standing on the ground that is drawn
    lines = []
    for d in D: p = np.array(d['path']); lines.append(dict(s=p[:, 2], base=F.at(p[:, 0], p[:, 1]), h=height(p[:, 0], p[:, 1]), fall=p[:, 3], L=float(p[-1, 2])))
    Ls = [l['L'] for l in lines]; A = [5.0, 6.0, 7.0]                                # the steps the three arrive on
    keys = [(0, 0), (1, 0), (1.45, .45), (2.2, 6), (3, 34), (4, max(120, min(Ls[0] * .55, 230)))]; top = 7.0
    keys += [(a, L) for a, L in zip(A, Ls)]; S = np.exp(pchip([k[0] for k in keys], [math.log(k[1] + .06) for k in keys], np.minimum(st, top))) - .06; S = np.maximum(S, 0)
    def at(l, s, e): i = np.clip(np.searchsorted(l['s'], s, 'right') - 1, 0, len(l['s']) - 2); t = np.clip((s - l['s'][i]) / max(1e-9, l['s'][i + 1] - l['s'][i]), 0, 1); b = l['base'][i] * (1 - t) + l['base'][i + 1] * t; h = l['h'][i] * (1 - t) + l['h'][i + 1] * t; u = b + [0, ER, 0]; return b + u / np.linalg.norm(u) * h * e
    # ---- the camera: behind the longest drop down its valley, then up until all three are in the picture, then back down to the summit
    hero = lines[2]; T, dist, az, el, fov = [], [], [], [], []; e0 = 1.35; q = gauss(np.array([at(hero, s, e0) for s in S]), 9); ahead = np.array([at(hero, max(.25, s * 1.32), e0) for s in S]) - np.array([at(hero, max(.0, s * .55 - .2), e0) for s in S]); ahead = gauss(ahead / (np.linalg.norm(ahead, axis=1)[:, None] + 1e-6), 22); head = np.unwrap(np.arctan2(ahead[:, 0], -ahead[:, 2])); head = np.degrees(gauss(head, 20)) + 180
    j0 = int(np.argmin(np.abs(st - 2.9))); a_wide = head[j0] % 360; turn = ((a_wide - 180 + 180) % 360) - 180; a_wide = 180 + turn                  # from the south at the end, north up
    smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); head = head - 360 * round((head[j0] - a_wide) / 360)
    pts = [np.concatenate([l['base'][::max(1, len(l['s']) // 160)], l['base'][-1:]]) for l in lines]; ss = [np.concatenate([l['s'][::max(1, len(l['s']) // 160)], l['s'][-1:]]) for l in lines]; tanv = math.tan(math.radians(20)); tanh = tanv * 1080 / 1920; fit_T, fit_d = [], []
    for i in range(n):
        k = min(n - 1, i + 10); s = S[k]; a = 180 + turn * (1 - smooth(2.9, 6.2, st[i])) + 14 * (st[i] - 6.5) / 2; e = 42 + 30 * smooth(3, 5.6, st[i]); b, rt, up = aim(a, e); P = np.concatenate([[[0, 0, 0]]] + [p[z <= s + 1e-6] for p, z in zip(pts, ss)] + [[at(l, min(s, l['L']), 1.)] for l in lines]); az.append(a); el.append(e)
        x, y, d = P @ rt, P @ up, P @ b; c = np.array([(x.min() + x.max()) / 2, (y.min() + y.max()) / 2]); lo, hi = 1., 40000.
        for _ in range(28):                                                       # the nearest distance that keeps them all inside, the middle of the box a little over the middle of the screen
            m = math.sqrt(lo * hi); z = m - (d - d.mean()); ok = z.min() > .05 * m and (np.abs(x - c[0]) / z).max() < tanh * .74 and ((y - c[1]) / z).max() < tanv * .34 and (-(y - c[1]) / z).max() < tanv * .34
            if ok: hi = m
            else: lo = m
        fit_d.append(hi); fit_T.append(rt * c[0] + up * (c[1] - hi * tanv * .13) + b * d.mean())
    fit_d, fit_T = np.exp(gauss(np.log(fit_d), 12)), gauss(np.array(fit_T), 12); w = smooth(2.35, 3.55, st); near_d = 5.6 - 1.2 * smooth(.7, 1.6, st) + S * .75; summit = at(hero, 0, e0); g = smooth(1.0, 1.8, st)[:, None]
    T = (summit * (1 - g) + q * g) * (1 - w[:, None]) + fit_T * w[:, None]; dist = np.exp(np.log(near_d) * (1 - w) + np.log(fit_d) * w); start_az = head[j0 // 2] - 60; az_n = start_az + (head - start_az) * smooth(.5, 2.0, st); AZ = az_n * (1 - w) + np.array(az) * w; EL = (31 - 4 * smooth(1, 2.0, st)) * (1 - w) + np.array(el) * w; FOV = 48 * (1 - w) + 40 * w
    z = 1 - smooth(-.08, .86, st); far_d, home = dist[-1], int(np.argmin(np.abs(st - .86))); d0 = dist.copy(); dist = np.exp(np.log(dist) * (1 - z) + math.log(far_d) * z)      # it opens where it ends: over the continent, and falls to the summit
    pull = np.where(st < .86, np.clip((dist - d0) / np.maximum(1e-6, far_d - d0), 0, 1), 0)[:, None]; T = T * (1 - pull) + T[-1] * pull; back = AZ[-1] - 360 * round((AZ[-1] - AZ[home]) / 360); AZ = AZ * (1 - z) + back * z; EL = EL * (1 - z) + EL[-1] * z; FOV = FOV * (1 - z) + FOV[-1] * z; EXA = ex(dist)
    cam = []; right = []
    for i in range(n):
        b, rt, up = aim(AZ[i], EL[i]); p = T[i] + b * dist[i]
        if dist[i] < 120:                                                        # never inside a mountain
            v = p + [0, ER, 0]; v = v / np.linalg.norm(v); world = v[0] * F.X + v[1] * F.U - v[2] * F.N; la, lo = math.degrees(math.asin(world[2])), math.degrees(math.atan2(world[1], world[0])); need = float(height([la], [lo])[0]) * EXA[i] + .18 * dist[i]; have = np.linalg.norm(p + [0, ER, 0]) - ER; cam.append(max(0, need - have))
        else: cam.append(0)
        right.append(p)
    lift = gauss(np.maximum.reduce([np.roll(cam, k) for k in range(-12, 13)]), 8); right = np.array(right); right[:, 1] += lift
    proj = lambda i, P: _proj(P, right[i], T[i], FOV[i])
    # ---- words: where it is, which town it passes, who has arrived
    names = []; boxes = []; stepf = lambda x: int(np.argmin(np.abs(st - x)))
    cand = sorted(((pop, b, t) for b, d in enumerate(D) for t in d['towns'] for pop in [t[4]] if t[3] > 25), reverse=True)
    for pop, b, (nm, la, lo, s, _, off) in cand:
        i0 = int(np.searchsorted(S, s)); i1 = min(n - 1, i0 + int(1.15 * n / 8)); mid = (i0 + i1) // 2; p = F.at(la, lo) + [0, 0, 0]
        if i0 >= stepf(7.2) or s > Ls[b] * .97: continue
        h = float(height([la], [lo])[0]); wd = len(nm) * 23 + 30; good = True; bx = []
        for i in (i0 + 4, mid, i1): x, y = proj(i, p); bx.append((i, x, y)); good &= 50 < x and x + wd < 1040 and 420 < y < 1160
        for l, q_, a_ in zip(lines, who, A):                                      # clear of the names of the seas
            if i1 + 6 >= stepf(a_):
                for i in (max(i0, stepf(a_)), i1): x, y = proj(i, p); hx, hy = proj(i, l['base'][-1]); good &= not (abs(hy + 30 - y) < 110 and x < hx + 210 and hx - 210 < x + wd)
        for (j, x2, y2, w2, j0_, j1_) in boxes:
            for i, x, y in bx:
                if j0_ - 4 <= i <= j1_ + 4: xx, yy = proj(i, np.array(j)); good &= not (abs(yy - y) < 52 and x < xx + w2 + 16 and xx < x + wd + 16)
        for l in lines:
            for i, x, y in bx[1:] if l is lines[b] else bx: hx, hy = proj(i, at(l, min(S[i], l['L']), EXA[i])); good &= not (abs(hy - y) < 34 and x < hx + 30 and hx - 30 < x + wd)
        if good: boxes.append((tuple(p), 0, 0, wd, i0, i1)); names.append(dict(t=nm, p=[round(float(v), 3) for v in p], h=round(h, 3), a=i0, b=i1, c=cols[b]))
    km = lambda v: format(int(round(v / 10.) * 10) if v >= 100 else int(v), ',')
    fr = [dict(p=[round(float(v), 4) for v in right[i]], t=[round(float(v), 4) for v in T[i]], f=round(float(FOV[i]), 2), e=round(float(EXA[i]), 3), s=round(float(S[i]), 4), d=round(float(dist[i]), 3)) for i in range(n)]
    for j, l in enumerate(lines): p = l['base']; u = p + [0, ER, 0]; u = u / np.linalg.norm(u, axis=1)[:, None]; files['p%d.bin' % j] = os.path.join(work, 'p%d.bin' % j); np.concatenate([p, l['h'][:, None], l['s'][:, None], l['fall'][:, None]], 1).astype('<f4').tofile(files['p%d.bin' % j])
    hits = [stepf(a) for a in A]; ups = []
    for b, (l, h) in enumerate(zip(lines, hits)):                                  # a sea's name over or under its dot, whichever side the routes leave free
        hx, hy = proj(n - 1, l['base'][-1]); wide = 17 * len(who[b][1]) + 14; hx = min(max(hx, 40 + wide), 1040 - wide); free = []
        for y0 in (hy + 40, hy - 108): free.append(sum(1 for m in lines for q_ in m['base'][::4] for X, Y in [proj(n - 1, q_)] if abs(X - hx) < wide + 8 and y0 - 6 < Y < y0 + 66) + (99 if y0 + 60 > 1200 else 0))
        ups.append(free[1] < free[0])
    u = [F.at(*d['end']) + [0, ER, 0] for d in D]; far = max(ER * math.acos(min(1, float(a @ b) / ER / ER)) for a in u for b in u)      # as the crow flies between the two ends that lie farthest apart
    shown = int(round(float(EXA.max())))
    spec = dict(clock.spec(seed), mode='drops', page='drops.html', grid=GRID, levels=levels, fr=fr, when=R['when_max'], cols=cols, title=title, rows=[dict(river=w_[0], end=w_[1], km=round(d['km'] / 10.) * 10, scale=d['km'] / d['line_km'], L=d['line_km'], hit=h, up=bool(u)) for w_, d, h, u in zip(who, D, hits, ups)], land=stepf(1), rain=stepf(.62), out=n + 60, names=names, R=ER, basis=[[round(float(v), 9) for v in a] for a in (F.X, F.U, F.N)],
                says=[[0, .95, 'falling on ' + where], [.95, 2.1, 'they land %d m apart' % (round(R['apart_m'] / 10.) * 10)], [2.1, 4.9, 'where does each one end up?'], [7.02, 8.01, last or '%d m apart became %s km' % (round(R['apart_m'] / 10.) * 10, format(int(round(far / 10.) * 10), ','))]], src='Copernicus DEM, HydroRIVERS (WWF), NOAA ETOPO 2022, Sentinel-2 cloudless by EOX. Heights x1.3 close up, x%d from space' % shown)
    return spec, files, clock, dict(place=place, apart=R['apart_m'], km=[d['km'] for d in D], ends=[d['end'] for d in D])


def _proj(P, eye, tgt, fov):
    import numpy as np
    b = eye - tgt; b = b / np.linalg.norm(b); r = np.cross([0, 1, 0], b); r /= np.linalg.norm(r); u = np.cross(b, r); v = np.asarray(P) - eye; z = -(v @ b); f = 960 / math.tan(math.radians(fov / 2)); z = max(z, 1e-6); return 540 + (v @ r) / z * f, 960 - (v @ u) / z * f


if __name__ == '__main__': E.cli(plan)
