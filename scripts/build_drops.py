#!/usr/bin/env python3
"""The ground under earth.data.live's `drops` (studio/drops_video.py): made once on GitHub Actions, committed small.

    python scripts/build_drops.py DOWNLOAD_DIR OUT_DIR place [place ...]     (numpy opencv-python-headless rasterio pyogrio shapely)

A place is a triple divide: a summit where three rivers' catchments meet, so three drops of rain that land a few steps apart
end in three different waters. Nothing about the routes is typed in by hand:
  * the ground around the summit is Copernicus GLO-30 (30 m); water is let run down it (priority flood) from every cell to the
    first real river, the spot where the three catchments meet is found, and one start is taken in each;
  * from there each route follows HydroRIVERS (NEXT_DOWN) reach by reach to where the water ends.
Written for each place: four squares of ground, each about five times as wide as the last (relief .jp2, uint16 metres + 11000; picture .webp),
the rivers of the three catchments as pictures (light .webp; when.png / which.png: how far the drop has gone when a river lights up, whose it is),
and <place>.json with the routes, their lengths, heights and the towns they pass.

Sources: Copernicus DEM GLO-30 / GLO-90 (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the
European Union and ESA; NOAA NCEI ETOPO 2022 (public domain); HydroRIVERS v1.0 (HydroSHEDS, (c) WWF, free also for commercial use with
attribution); Sentinel-2 cloudless 2016 by EOX IT Services GmbH, CC BY 4.0 (contains modified Copernicus Sentinel data 2016 & 2017);
Natural Earth towns (public domain)."""
import concurrent.futures as cf, heapq, json, math, os, sys, time, urllib.parse, urllib.request, zipfile
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_earth3d import ETOPO, OFF, forward, get, inverse

#         lat, lon of the known divide, HydroRIVERS regions
PLACES = {'alps': (46.4135, 9.6635, ['eu']), 'montana': (48.5731, -113.5167, ['na', 'ar']),
          'bohemia': (50.1575, 16.7908, ['eu']), 'africa': (9.14, 23.46861, ['af']), 'pennsylvania': (41.8467, -77.8372, ['na', 'ar'])}
HALF = (20, 100, 500); HN, PN, RN, WN = 1200, 2048, 2048, 768
GLO = 'https://copernicus-dem-%dm.s3.amazonaws.com/%s/%s.tif'
S2 = 'https://tiles.maps.eox.at/wms?service=WMS&version=1.1.1&request=GetMap&layers=s2cloudless&styles=&srs=EPSG:4326&format=image/jpeg&width=%d&height=%d&bbox=%.6f,%.6f,%.6f,%.6f'
HR = 'https://data.hydrosheds.org/file/HydroRIVERS/HydroRIVERS_v10_%s_shp.zip'
TOWNS = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_populated_places_simple.geojson'


def lattice(n, half, lat, lon):
    g = ((np.arange(n) + .5) / n * 2 - 1) * half; X, Y = np.meshgrid(g, -g); return inverse(X, Y, lat, lon)


def etopo(dl):
    import rasterio
    with rasterio.open(get(ETOPO, os.path.join(dl, 'etopo.tif'))) as d: return d.read(1).astype(np.float32)


def sample(z, my, mx):
    """Bilinear by hand (cv2.remap stops at 32767 across)."""
    h, w = z.shape; my = np.clip(my, 0, h - 1.001); iy, ix = np.floor(my).astype(int), np.floor(mx).astype(int); fy, fx = (my - iy).astype(np.float32), (mx - ix).astype(np.float32); a, b = ix % w, (ix + 1) % w; c = np.minimum(iy + 1, h - 1)
    return (z[iy, a] * (1 - fx) + z[iy, b] * fx) * (1 - fy) + (z[c, a] * (1 - fx) + z[c, b] * fx) * fy


def dem(A, B, res, px):
    """Copernicus DEM at the points A, B (degrees): tiles read at `px` cells a degree. No tile = sea = 0."""
    import rasterio
    code = 10 if res == 30 else 30; keys = sorted({(int(a), int(b)) for a, b in zip(np.floor(A[::8, ::8]).ravel(), np.floor(B[::8, ::8]).ravel())} | {(int(math.floor(a)), int(math.floor(b))) for a, b in zip(A[[0, 0, -1, -1], [0, -1, 0, -1]], B[[0, 0, -1, -1], [0, -1, 0, -1]])})
    def one(k):
        la, lo = k; n = 'Copernicus_DSM_COG_%d_%s%02d_00_%s%03d_00_DEM' % (code, 'N' if la >= 0 else 'S', abs(la), 'E' if lo >= 0 else 'W', abs(lo))
        for t in range(4):
            try:
                with rasterio.open('/vsicurl/' + GLO % (res, n, n)) as d: return k, d.read(1, out_shape=(px, px), resampling=rasterio.enums.Resampling.average).astype(np.float32)
            except rasterio.errors.RasterioIOError as e:
                if '404' in str(e) or 'does not exist' in str(e): return k, None
                time.sleep(3 * (t + 1))
        raise SystemExit('no tile ' + n)
    out = np.zeros(A.shape, np.float32); got = 0
    with cf.ThreadPoolExecutor(12) as ex:
        for (la, lo), t in ex.map(one, keys):
            if t is None: continue
            got += 1; m = (np.floor(A) == la) & (np.floor(B) == lo)
            if m.any(): out[m] = cv2.remap(cv2.copyMakeBorder(t, 1, 1, 1, 1, cv2.BORDER_REPLICATE), ((B[m] - lo) * px + .5).astype(np.float32)[None], ((la + 1 - A[m]) * px + .5).astype(np.float32)[None], cv2.INTER_LINEAR)[0] if m.sum() < 32000 else sample(t, (la + 1 - A[m]) * px - .5, np.clip((B[m] - lo) * px - .5, 0, px - 1.001))
    print('  dem', res, len(keys), 'tiles,', got, 'found, max', out.max(), flush=True); return out


def picture(A, B, n=4096):
    a0, a1, b0, b1 = A.min(), A.max(), B.min(), B.max(); pad = (a1 - a0) * .01; a0, a1, b0, b1 = max(-90, a0 - pad), min(90, a1 + pad), b0 - pad, b1 + pad
    t = time.time(); raw = get(S2 % (n, n, b0, a0, b1, a1)); print('  picture', round(time.time() - t), 's', flush=True); im = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if im is None: raise SystemExit('no picture: %r' % raw[:300])
    return cv2.remap(im, ((B - b0) / (b1 - b0) * n - .5).astype(np.float32), ((a1 - A) / (a1 - a0) * n - .5).astype(np.float32), cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)


KEPT = {}


def rivers(dl, regions):
    if tuple(regions) in KEPT: return KEPT[tuple(regions)]
    KEPT.clear(); KEPT[tuple(regions)] = r = read_rivers(dl, regions); return r


def read_rivers(dl, regions):
    import pyogrio, shapely
    out = []
    for r in regions:
        z = get(HR % r, os.path.join(dl, 'hr_%s.zip' % r)); d = os.path.join(dl, 'hr_' + r)
        if not os.path.isdir(d):
            with zipfile.ZipFile(z) as f: f.extractall(d)
        shp = next(os.path.join(p, f) for p, _, fs in os.walk(d) for f in fs if f.endswith('.shp')); meta, _, geo, cols = pyogrio.raw.read(shp, columns=['HYRIV_ID', 'NEXT_DOWN', 'MAIN_RIV', 'LENGTH_KM', 'DIST_DN_KM', 'UPLAND_SKM', 'ENDORHEIC', 'DIS_AV_CMS'])
        g = shapely.from_wkb(geo); xy, idx = shapely.get_coordinates(g, return_index=True); out.append(({str(k): c for k, c in zip(meta['fields'], cols)}, xy, np.searchsorted(idx, np.arange(len(g) + 1)))); print('  rivers', r, len(g), flush=True)
    c = {k: np.concatenate([o[0][k] for o in out]) for k in out[0][0]}; at = [0]; [at.append(at[-1] + len(o[1])) for o in out]
    return c, np.concatenate([o[1] for o in out]), np.concatenate([o[2][:-1] + a for o, a in zip(out, at)] + [[at[-1]]])


def runoff(z, seeds):
    """Priority flood: every cell's way down to a seed (cell -> label). Returns (label, parent)."""
    h, w = z.shape; lab = np.full(h * w, -1, np.int32); par = np.full(h * w, -1, np.int64); f = z.ravel(); q = []
    for c, l in seeds.items(): lab[c] = l; heapq.heappush(q, (float(f[c]), 0, c))
    k = 0; nb = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
    F = f.tolist(); L = lab.tolist(); P = par.tolist()
    while q:
        e, _, c = heapq.heappop(q); y, x = divmod(c, w)
        for dy, dx in nb:
            v, u = y + dy, x + dx
            if 0 <= v < h and 0 <= u < w:
                n = v * w + u
                if L[n] < 0: L[n] = L[c]; P[n] = c; k += 1; heapq.heappush(q, (max(e, F[n]), k, n))
    return np.array(L).reshape(h, w), np.array(P)


def smooth(p, sg):
    if len(p) < 5: return p
    r = int(sg * 3) + 1; k = np.exp(-np.arange(-r, r + 1) ** 2 / 2 / sg ** 2); k /= k.sum(); q = np.concatenate([2 * p[0] - p[r:0:-1], p, 2 * p[-1] - p[-2:-r - 2:-1]]) if len(p) > r + 1 else p
    if len(p) <= r + 1: return p
    o = np.stack([np.convolve(q[:, j], k, 'valid') for j in range(p.shape[1])], 1); o[0], o[-1] = p[0], p[-1]; return o


def build(name, dl, out, Z, towns):
    lat, lon, regions = PLACES[name]; t_ = time.time(); print('==', name, time.strftime('%H:%M:%S'), flush=True); C, XY, AT = rivers(dl, regions); row = {int(i): k for k, i in enumerate(C['HYRIV_ID'])}; main = C['MAIN_RIV']
    # ---- the summit: which way does the water go
    n = 1600; half = 24.0; A, B = lattice(n, half, lat, lon); z = dem(A, B, 30, 3600); px = 2 * half / n
    near = np.nonzero((np.abs(XY[:, 1] - lat) < .4) & (np.abs(XY[:, 0] - lon) < .4 / math.cos(math.radians(lat))))[0]; near = np.unique(np.searchsorted(AT, near, 'right') - 1); seeds = {}; reach_at = {}
    for k in near[np.argsort(C['UPLAND_SKM'][near])]:
        if C['UPLAND_SKM'][k] < 25: continue
        x, y = forward(XY[AT[k]:AT[k + 1], 1], XY[AT[k]:AT[k + 1], 0], lat, lon); m = max(2, int(C['LENGTH_KM'][k] / px)); t = np.linspace(0, len(x) - 1, m); x, y = np.interp(t, np.arange(len(x)), x), np.interp(t, np.arange(len(y)), y)
        i, j = ((x + half) / px).astype(int), ((half - y) / px).astype(int); r = 9
        for u, v in zip(i, j):
            if r <= u < n - r and r <= v < n - r: q = z[v - r:v + r + 1, u - r:u + r + 1]; a, b = divmod(int(q.argmin()), 2 * r + 1); c = (v - r + a) * n + u - r + b; seeds[c] = int(main[k]); reach_at[c] = int(k)
    names = sorted(set(seeds.values())); code = {m: i for i, m in enumerate(names)}; t0 = time.time(); lab, par = runoff(cv2.GaussianBlur(z, (0, 0), .8), {c: code[m] for c, m in seeds.items()}); print('  flood', round(time.time() - t0), 's, catchments', [(m, int((lab == i).sum())) for m, i in code.items()], flush=True)
    r = int(6 / px); mid = n // 2; best = None; win = lab[mid - r:mid + r, mid - r:mid + r]; ids = [i for i in range(len(names)) if (win == i).sum() > 200]; D = {i: cv2.distanceTransform((win != i).astype(np.uint8), cv2.DIST_L2, 5) for i in ids}
    import itertools
    for tr in itertools.combinations(ids, 3):
        m = np.max([D[i] for i in tr], 0); c = divmod(int(m.argmin()), 2 * r); d = float(m[c])
        if best is None or d < best[0] - .5: best = (d, tr, c)
    if not best: print('  NO triple point here:', ids); return
    d, tr, c = best; cy, cx = c[0] + mid - r, c[1] + mid - r; print('  meet at', float(A[cy, cx]), float(B[cy, cx]), 'height', float(z[cy, cx]), 'gap', d * px * 1000, 'm;', math.hypot(cx - mid, cy - mid) * px, 'km from the known point', flush=True)
    yy, xx = np.mgrid[0:n, 0:n]; dist = np.hypot(yy - cy, xx - cx); starts = []
    for i in tr: m = (lab == i) & (dist >= 3.5); k = np.argmin(np.where(m, dist, 1e9)); starts.append(int(k))
    apart = max(math.hypot(a % n - b % n, a // n - b // n) for a in starts for b in starts) * px * 1000
    # ---- the way down
    lines = []
    for i, c in zip(tr, starts):
        way = [c]
        while way[-1] not in reach_at: way.append(int(par[way[-1]]))
        w = np.array(way); X, Y = ((w % n) + .5) * px - half, half - ((w // n) + .5) * px; P = smooth(np.stack([X, Y], 1), 2.2); a, b = inverse(P[:, 0], P[:, 1], lat, lon); k = reach_at[way[-1]]; lead = float(np.hypot(*np.diff(P, axis=0).T).sum())
        pts = [np.stack([a, b], 1)]; ks = [k]; g = XY[AT[k]:AT[k + 1]]; s = int(np.argmin((g[:, 1] - a[-1]) ** 2 + (g[:, 0] - b[-1]) ** 2 * math.cos(math.radians(lat)) ** 2)); pts.append(g[s:, ::-1])
        while C['NEXT_DOWN'][k]: k = row[int(C['NEXT_DOWN'][k])]; ks.append(k); pts.append(XY[AT[k]:AT[k + 1]][:, ::-1])
        q = np.concatenate(pts); la = np.radians(q[:, 0]); lo = np.radians(q[:, 1]); q = q[np.r_[True, np.hypot(np.diff(la), np.diff(lo) * np.cos(la[1:])) > 1e-7]]
        head, tail = q[:len(a)], smooth(q[len(a) - 1:], 1.6); q = np.concatenate([head, tail[1:]]); u = np.radians(q); V = np.stack([np.cos(u[:, 0]) * np.cos(u[:, 1]), np.cos(u[:, 0]) * np.sin(u[:, 1]), np.sin(u[:, 0])], 1); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(V, axis=0), axis=1))] * 6371.0072
        total = lead + float(C['LENGTH_KM'][ks[0]]) * (1 - s / max(1, len(g) - 1)) + float(C['DIST_DN_KM'][ks[0]])
        lines.append(dict(q=q, L=L, ks=ks, main=int(main[ks[0]]), inland=int(C['ENDORHEIC'][ks[-1]]), km_table=round(total, 1), km_line=round(float(L[-1]), 1), end=[round(float(q[-1, 0]), 3), round(float(q[-1, 1]), 3)], discharge=round(float(C['DIS_AV_CMS'][ks[-1]])))); print('  route', {k: v for k, v in lines[-1].items() if k not in ('q', 'L', 'ks')}, 'lead', round(lead, 1), flush=True)
    order = sorted(range(3), key=lambda i: lines[i]['km_line']); lines = [lines[i] for i in order]; starts = [starts[i] for i in order]; Lmax = max(l['km_line'] for l in lines)
    # ---- when each river lights up: the drop reaches its mouth, the light runs up it from there
    N = len(main); who = np.zeros(N, np.uint8); when = np.full(N, 1e9)
    for b, l in enumerate(lines):
        ks = l['ks']; near_L = [l['L'][int(np.argmin((l['q'][:, 0] - XY[AT[k + 1] - 1, 1]) ** 2 + (l['q'][:, 1] - XY[AT[k + 1] - 1, 0]) ** 2))] for k in ks]
        mine = np.nonzero(main == l['main'])[0]; who[mine] = b + 1; J = {}; X = {}
        for k, v in zip(ks, near_L): J[k] = v; X[k] = 0.
        first = ks[0]
        for k in mine[np.argsort(C['DIST_DN_KM'][mine], kind='stable')]:
            k = int(k)
            if k in J: continue
            nx = int(C['NEXT_DOWN'][k]); d = row.get(nx)
            if d is None or d not in J: J[k] = l['km_line']; X[k] = 0.; continue
            J[k] = J[d]; X[k] = X[d] + float(C['LENGTH_KM'][k])
        for k in mine: when[k] = J[int(k)] + X[int(k)] * .45
    enc = lambda s: np.clip(np.sqrt(np.clip(s, 0, None) / (1.6 * Lmax)) * 255, 0, 255)
    # ---- squares of ground
    allq = np.concatenate([l['q'][::20] for l in lines] + [l['q'][-1:] for l in lines]); u = np.radians(allq); v = np.stack([np.cos(u[:, 0]) * np.cos(u[:, 1]), np.cos(u[:, 0]) * np.sin(u[:, 1]), np.sin(u[:, 0])], 1); c = (v.max(0) + v.min(0)) / 2; c /= np.linalg.norm(c); wc = (math.degrees(math.asin(c[2])), math.degrees(math.atan2(c[1], c[0]))); x, y = forward(allq[:, 0], allq[:, 1], *wc)
    wide = float(max(np.abs(x).max(), np.abs(y).max()) * 1.35); wide = max(wide, 700.); half2 = min(HALF[2], wide * .45); levels = [(lat, lon, HALF[0]), (lat, lon, HALF[1]), (lat, lon, half2), (wc[0], wc[1], wide)]
    mids = np.stack([np.interp((AT[:-1] + AT[1:]) / 2, np.arange(len(XY)), XY[:, j]) for j in (1, 0)], 1)
    for j, (la, lo, h) in enumerate(levels):
        A, B = lattice(HN, h, la, lo); sea = sample(Z, (90 - A) * 60 - .5, (B + 180) * 60 - .5)
        if j < 3:
            g = dem(A, B, 30 if j == 0 else 90, {0: 3600, 1: 1200, 2: 300}[j]); wet = (sea < 0) & (g <= .5); g = np.where(wet, sea, np.maximum(g, .6) if j == 2 else g)
        else: g = sample(cv2.GaussianBlur(Z, (0, 0), max(.3, 2 * h / HN / 1.85 / 2.4)), (90 - A) * 60 - .5, (B + 180) * 60 - .5)
        p = os.path.join(out, '%s_%d' % (name, j)); cv2.imwrite(p + '.jp2', np.clip(np.round(g + OFF), 0, 65535).astype(np.uint16), [cv2.IMWRITE_JPEG2000_COMPRESSION_X1000, 90]); A, B = lattice(PN, h, la, lo); cv2.imwrite(p + '.webp', picture(A, B), [cv2.IMWRITE_WEBP_QUALITY, 78])
        if j:
            deg = h / 111 * 1.5; ok = np.nonzero((np.abs(mids[:, 0] - la) < deg) & (np.abs((mids[:, 1] - lo + 180) % 360 - 180) < deg / max(.2, math.cos(math.radians(min(80, abs(la) + deg))))))[0]
            q = C['DIS_AV_CMS'][ok]; least = {1: 0, 2: .5, 3: 4.}[j] * (1 if j < 3 else min(1.5, h / 1500)); ok = ok[(q >= least) | (who[ok] > 0) & (q >= least * .35)]; ok = ok[np.argsort(C['DIS_AV_CMS'][ok])]; light = np.zeros((RN, RN), np.uint8); ss = 2; big = np.zeros((RN * ss, RN * ss), np.uint8); wn = np.zeros((WN, WN), np.float32); wh = np.zeros((WN, WN), np.uint8); hit = np.zeros((WN, WN), np.uint8)
            X, Y = forward(XY[:, 1], XY[:, 0], la, lo) if len(ok) > 1e5 else (None, None); sc = RN * ss / 2 / h; per = 0
            for k in ok:
                s, e = AT[k], AT[k + 1]; xx, yy = (X[s:e], Y[s:e]) if X is not None else forward(XY[s:e, 1], XY[s:e, 0], la, lo)
                if np.abs(xx).min() > h or np.abs(yy).min() > h: continue
                d = float(C['DIS_AV_CMS'][k]); rel = math.log10(max(d, .02) / max(least, .05)); w = max(1, int(round(ss * (.6 + .62 * max(0, rel))))); val = int(np.clip(70 + 62 * rel, 45, 255)); pt = np.stack([(xx + h) * sc, (h - yy) * sc], 1); cv2.polylines(big, [np.round(pt * 8).astype(np.int32)], False, val, w, cv2.LINE_AA, 3)
                pw = np.round(pt / (RN * ss) * WN * 8).astype(np.int32); cv2.polylines(wn, [pw], False, float(enc(when[k])) if who[k] else 255., 1, cv2.LINE_8, 3); cv2.polylines(wh, [pw], False, int(who[k]) + 1, 1, cv2.LINE_8, 3); per += 1
            light = cv2.resize(big, (RN, RN), interpolation=cv2.INTER_AREA); _, near_i = cv2.distanceTransformWithLabels((wh == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ly, lx = np.nonzero(wh); lut = np.zeros(near_i.max() + 1, np.int64); lut[near_i[ly, lx]] = ly * WN + lx; src = lut[near_i]
            cv2.imwrite(p + '_light.webp', light, [cv2.IMWRITE_WEBP_QUALITY, 75]); cv2.imwrite(p + '_when.png', np.round(wn.ravel()[src]).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9]); cv2.imwrite(p + '_which.png', (wh.ravel()[src] - 1).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print('  level', j, round(h), 'km,', per, 'rivers drawn', flush=True)
    # ---- the record
    tz = np.array([[t['geometry']['coordinates'][1], t['geometry']['coordinates'][0], t['properties']['pop_max']] for t in towns]); rec = []
    for b, l in enumerate(lines):
        q, L = l['q'], l['L']; keep = [0]
        for k in range(1, len(q)):
            if L[k] - L[keep[-1]] > max(.03, min(2.5, L[k] * .004)): keep.append(k)
        if keep[-1] != len(q) - 1: keep.append(len(q) - 1)
        e = sample(Z, (90 - q[keep, 0]) * 60 - .5, (q[keep, 1] + 180) * 60 - .5); x, y = forward(q[keep, 0], q[keep, 1], lat, lon); inn = (np.abs(x) < 23.9) & (np.abs(y) < 23.9); e[inn] = z[np.clip(((half - y[inn]) / px).astype(int), 0, n - 1), np.clip(((x[inn] + half) / px).astype(int), 0, n - 1)]
        ts = []
        for i in np.nonzero(tz[:, 2] > 90000)[0]:
            dd = np.hypot(q[keep, 0] - tz[i, 0], (q[keep, 1] - tz[i, 1]) * math.cos(math.radians(tz[i, 0]))) * 111.2; m = int(dd.argmin())
            if dd[m] < 14: ts.append([towns[i]['properties']['name'], round(float(tz[i, 0]), 3), round(float(tz[i, 1]), 3), round(float(L[keep[m]]), 1), int(tz[i, 2]), round(float(dd[m]), 1)])
        a, bb = divmod(starts[b], n); rec.append(dict(km=l['km_table'], line_km=l['km_line'], inland=l['inland'], end=l['end'], discharge=l['discharge'], main=l['main'], path=[[round(float(q[k, 0]), 5), round(float(q[k, 1]), 5), round(float(L[k]), 3), round(float(np.minimum.accumulate(e)[t]), 1)] for t, k in enumerate(keep)], towns=sorted(ts, key=lambda t: t[3])))
        print('  towns', b, [(t[0], t[3]) for t in rec[-1]['towns']], flush=True)
    with open(os.path.join(out, name + '.json'), 'w', encoding='utf-8') as fh: json.dump(dict(place=name, meet=[round(float(A0), 5) for A0 in inverse(np.array([(cx + .5) * px - half]), np.array([half - (cy + .5) * px]), lat, lon) for A0 in np.atleast_1d(A0)], top=round(float(z[cy, cx])), apart_m=round(apart), when_max=round(1.6 * Lmax, 1), levels=[[round(a, 5), round(b, 5), round(h, 2)] for a, b, h in levels], drops=rec, built=time.strftime('%Y-%m-%d', time.gmtime())), fh, ensure_ascii=False, separators=(',', ':'))
    # a look at it
    sh = np.hstack([cv2.resize(cv2.imread(os.path.join(out, '%s_%d.webp' % (name, j))), (700, 700)) for j in range(4)])
    for j, (la, lo, h) in enumerate(levels):
        for b, l in enumerate(lines): x, y = forward(l['q'][:, 0], l['q'][:, 1], la, lo); p = np.round(np.stack([(x / h + 1) * 350 + 700 * j, (1 - y / h) * 350], 1)); p = p[(p[:, 0] >= 700 * j) & (p[:, 0] < 700 * (j + 1)) & (p[:, 1] >= 0) & (p[:, 1] < 700)]; cv2.polylines(sh, [p.astype(np.int32)], False, [(80, 200, 255), (255, 200, 60), (180, 90, 255)][b], 2, cv2.LINE_AA)
    os.makedirs(os.path.join(out, 'look'), exist_ok=True); cv2.imwrite(os.path.join(out, 'look', name + '.jpg'), sh, [cv2.IMWRITE_JPEG_QUALITY, 82])


if __name__ == '__main__':
    dl, out, want = sys.argv[1], sys.argv[2], sys.argv[3:] or list(PLACES); os.makedirs(dl, exist_ok=True); os.makedirs(out, exist_ok=True)
    with open(get(TOWNS, os.path.join(dl, 'towns.json')), encoding='utf-8') as fh: T = json.load(fh)['features']
    Z = etopo(dl); bad = 0
    if not os.path.exists(os.path.join(out, 'globe.webp')): raw = get(S2 % (4096, 2048, -180, -90, 180, 90)); cv2.imwrite(os.path.join(out, 'globe.webp'), cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR), [cv2.IMWRITE_WEBP_QUALITY, 80])
    for w in want:
        try: build(w, dl, out, Z, T)
        except (Exception, SystemExit) as e: import traceback; traceback.print_exc(); bad += 1
    sys.exit(1 if bad == len(want) else 0)
