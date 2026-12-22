#!/usr/bin/env python3
"""The data under earth.data.live's 3D formats (studio/earth3d_video.py), made once on GitHub Actions and committed small.

    python scripts/build_earth3d.py DOWNLOAD_DIR [OUT_DIR]        (needs numpy, opencv, rasterio, scipy)

  relief   NOAA NCEI ETOPO 2022, 60 arc-seconds, ice surface (US government work, public domain)
           world.jp2: 7200 x 3600, every pixel the mean of 3 x 3; <place>.jp2: 1400 x 1400 around a point in Lambert's
           equal-area projection, so sizes are true. uint16, metres + 11000.
  quakes   USGS ComCat, every earthquake of magnitude 4.5+ from 2000 to 2025 in a place's square (public domain)
  people   GHS-POP R2023A, epoch 2025, 30 arc-seconds (European Commission JRC, CC BY 4.0), summed into equal squares
           inside a country's border (Natural Earth 1:10m, public domain)
Every number the videos print is worked out here from the full data and kept in facts.json."""
import csv, io, json, math, os, sys, time, urllib.request, zipfile
import cv2, numpy as np

OFF = 11000; ER = 6371.0072; PX = 1400
#            lat, lon, half the side in km
PLACES = {'tonga': (-21.5, -178.0, 950), 'japan_deep': (37.0, 138.0, 950), 'andes': (-21.0, -66.5, 1050), 'banda': (-6.5, 121.0, 1150),
          'northsea': (54.0, 1.0, 750), 'beringia': (64.0, -170.0, 1350), 'sunda': (2.0, 108.5, 1700), 'sahul': (-14.0, 137.0, 2100), 'mariana': (13.5, 144.5, 900)}
LANDS = {'usa': (38.4, -96.3, 2400), 'canada': (61.0, -94.0, 2850), 'australia': (-27.8, 134.0, 2150), 'brazil': (-14.6, -53.5, 2300), 'egypt': (26.9, 30.4, 660),
         'japan': (37.6, 137.2, 1250), 'uk': (55.0, -3.4, 640), 'italy': (41.9, 12.6, 680), 'mexico': (23.8, -102.2, 1650), 'france': (46.5, 2.6, 560)}
ISO = {'usa': 'USA', 'canada': 'CAN', 'australia': 'AUS', 'brazil': 'BRA', 'egypt': 'EGY', 'japan': 'JPN', 'uk': 'GBR', 'italy': 'ITA', 'mexico': 'MEX', 'france': 'FRA'}
QUAKES = ('tonga', 'japan_deep', 'andes', 'banda')
ETOPO = 'https://www.ngdc.noaa.gov/mgg/global/relief/ETOPO2022/data/60s/60s_surface_elev_gtif/ETOPO_2022_v1_60s_N90W180_surface.tif'
GHS = 'https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_POP_GLOBE_R2023A/GHS_POP_E2025_GLOBE_R2023A_4326_30ss/V1-0/GHS_POP_E2025_GLOBE_R2023A_4326_30ss_V1_0.zip'
NE = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_0_countries.geojson'
USGS = 'https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&eventtype=earthquake&orderby=time-asc&minmagnitude=4.5&starttime=%s&endtime=%s&minlatitude=%.3f&maxlatitude=%.3f&minlongitude=%.3f&maxlongitude=%.3f'


def get(url, path=None):
    if path and os.path.exists(path): return path
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'earth-data-builder/1.0'}), timeout=120) as r:
                if not path: return r.read()
                with open(path + '.part', 'wb') as fh:
                    while True:
                        b = r.read(1 << 20)
                        if not b: break
                        fh.write(b)
            os.replace(path + '.part', path); return path
        except Exception as e: print('  try', k + 1, url[:90], e, flush=True); time.sleep(8 * (k + 1))
    raise SystemExit('could not fetch ' + url)


def inverse(x, y, lat0, lon0):
    """Lambert azimuthal equal area, km east and north of the centre -> degrees."""
    a, b = math.radians(lat0), math.radians(lon0); r = np.hypot(x, y); r = np.where(r < 1e-9, 1e-9, r); c = 2 * np.arcsin(np.clip(r / (2 * ER), 0, 1)); s, k = np.sin(c), np.cos(c)
    la = np.arcsin(np.clip(k * math.sin(a) + y * s * math.cos(a) / r, -1, 1)); lo = b + np.arctan2(x * s, r * math.cos(a) * k - y * math.sin(a) * s)
    return np.degrees(la), (np.degrees(lo) + 180) % 360 - 180


def forward(la, lo, lat0, lon0):
    a, b, p, q = math.radians(lat0), math.radians(lon0), np.radians(la), np.radians(lo); k = np.sqrt(2 / (1 + math.sin(a) * np.sin(p) + math.cos(a) * np.cos(p) * np.cos(q - b)))
    return ER * k * np.cos(p) * np.sin(q - b), ER * k * (math.cos(a) * np.sin(p) - math.sin(a) * np.cos(p) * np.cos(q - b))


def save(name, z, out):
    p = os.path.join(out, name + '.jp2'); u = np.clip(np.round(z + OFF), 0, 65535).astype(np.uint16); cv2.imwrite(p, u, [cv2.IMWRITE_JPEG2000_COMPRESSION_X1000, 80 if name != 'world' else 70])
    back = cv2.imread(p, cv2.IMREAD_UNCHANGED).astype(float) - OFF; e = np.abs(back - z); print('%-12s %7.0f KB  error median %.1f m, 99%% %.1f m, max %.0f m' % (name, os.path.getsize(p) / 1024, np.median(e), np.percentile(e, 99), e.max()), flush=True)


def relief(dl, out, facts):
    import rasterio
    from scipy import ndimage as nd
    with rasterio.open(get(ETOPO, os.path.join(dl, 'etopo.tif'))) as d: z = d.read(1).astype(np.float32); print(d.bounds, d.transform, flush=True)
    print('etopo', z.shape, float(z.min()), float(z.max()), flush=True); hh, ww = z.shape
    save('world', z.reshape(hh // 3, 3, ww // 3, 3).mean((1, 3)), out)
    area = np.cos(np.radians(90 - (np.arange(hh) + .5) * 180 / hh)); area = area / area.sum() / ww; lv = list(range(0, -11001, -50)); dry = []
    for L in lv: dry.append(round(float(((z >= L).sum(1) * area).sum()) * 100, 3))
    k = np.unravel_index(np.argmin(z), z.shape); left = {}
    for L in (-6000, -7000, -8000, -9000, -10000, -10500):
        lab, n = nd.label(z < L); ids = np.arange(1, n + 1); mn = nd.minimum(z, lab, ids); pos = nd.minimum_position(z, lab, ids); o = np.argsort(mn)[:14]
        left[str(L)] = dict(pools=n, deepest=[[round(90 - (pos[i][0] + .5) / 60, 2), round((pos[i][1] + .5) / 60 - 180, 2), round(float(mn[i]))] for i in o])
    km3 = float(((-np.minimum(z, 0) / 1000).sum(1) * area).sum() * 4 * math.pi * ER ** 2)
    facts['world'] = dict(levels=lv, dry=dry, lowest=[round(90 - (k[0] + .5) / 60, 3), round((k[1] + .5) / 60 - 180, 3), round(float(z.min()))], highest=round(float(z.max())), left=left, below_sea_km3=round(km3), note='dry: per cent of the globe at or above the level, land below sea level counted as sea')
    for name, (la, lo, half) in {**PLACES, **LANDS}.items():
        s = 4200 if half * 2 / PX < 1.0 else 2800; g = ((np.arange(s) + .5) / s * 2 - 1) * half; X, Y = np.meshgrid(g, -g); A, B = inverse(X, Y, la, lo)
        big = np.pad(z, ((0, 0), (4, 4)), mode='wrap'); mx = ((B + 180) * 60 - .5 + 4).astype(np.float32); my = ((90 - A) * 60 - .5).astype(np.float32)
        q = np.zeros((s, s), np.float32); y0 = max(0, int(my.min()) - 3); sub = big[y0:min(hh, int(my.max()) + 4)]          # remap takes at most 32767 across: do it by hand, bilinear
        ix, iy = np.floor(mx).astype(int), np.floor(my).astype(int) - y0; fx, fy = mx - np.floor(mx), my - np.floor(my); ix = np.clip(ix, 0, sub.shape[1] - 2); iy = np.clip(iy, 0, sub.shape[0] - 2)
        q = (sub[iy, ix] * (1 - fx) + sub[iy, ix + 1] * fx) * (1 - fy) + (sub[iy + 1, ix] * (1 - fx) + sub[iy + 1, ix + 1] * fx) * fy
        q = cv2.resize(q, (PX, PX), interpolation=cv2.INTER_AREA); save(name, q, out); facts[name] = dict(lat=la, lon=lo, half=half, low=round(float(q.min())), high=round(float(q.max())))


def quakes(dl, out, facts):
    for name in QUAKES:
        la, lo, half = PLACES[name]; dla = math.degrees(half * 1.05 / ER); dlo = dla / math.cos(math.radians(min(80, abs(la) + dla))); seen = {}
        for y in range(2000, 2026, 3):
            raw = get(USGS % ('%d-01-01' % y, '%d-01-01' % min(2026, y + 3), max(-90, la - dla), min(90, la + dla), lo - dlo, lo + dlo)); rows = list(csv.DictReader(io.StringIO(raw.decode()))); assert len(rows) < 20000
            for r in rows:
                if r['depth'] and r['mag']: seen[r['id']] = (r['time'][:10], float(r['latitude']), float(r['longitude']), float(r['depth']), float(r['mag']))
        q = sorted(seen.values()); x, y = forward(np.array([a[1] for a in q]), np.array([a[2] for a in q]), la, lo); ok = (np.abs(x) < half) & (np.abs(y) < half)
        rows = [[round(float(x[i])), round(float(y[i])), round(max(0, q[i][3])), round(q[i][4], 1), int(q[i][0][:4])] for i in range(len(q)) if ok[i]]
        with open(os.path.join(out, name + '_quakes.json'), 'w') as fh: json.dump(dict(cols=['km east', 'km north', 'km deep', 'magnitude', 'year'], since='2000-01-01', until='2025-12-31', q=rows), fh, separators=(',', ':'))
        d = np.array([r[2] for r in rows]); facts[name].update(quakes=len(rows), deepest=int(d.max()), below300=int((d >= 300).sum()), below100=int((d >= 100).sum())); print(name, facts[name], flush=True)


def people(dl, out, facts):
    import rasterio
    from rasterio.windows import from_bounds
    zp = get(GHS, os.path.join(dl, 'ghs.zip'))
    with zipfile.ZipFile(zp) as zf: tif = next(n for n in zf.namelist() if n.endswith('.tif')); zf.extract(tif, dl)
    with open(get(NE, os.path.join(dl, 'ne10.json')), encoding='utf-8') as fh: ne = json.load(fh)['features']
    def polys(f): g = f['geometry']; return [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
    with rasterio.open(os.path.join(dl, tif)) as src:
        for name, (la, lo, half) in LANDS.items():
            f = next(f for f in ne if f['properties']['ADM0_A3'] == ISO[name]); own = [p for p in polys(f)]
            def near(p): c = np.asarray(p[0], float); X, Y = forward(c[:, 1], c[:, 0], la, lo); return np.abs(X).max() < half and np.abs(Y).max() < half and np.hypot(c[:, 1].mean() - la, 0) < 60
            own = [p for p in own if near(p)]; C = np.concatenate([np.asarray(p[0], float) for p in own]); b = (C[:, 0].min() - .2, C[:, 1].min() - .2, C[:, 0].max() + .2, C[:, 1].max() + .2)
            w = from_bounds(*b, src.transform).round_offsets().round_lengths(); a = src.read(1, window=w).astype(np.float64); a[a < 0] = 0; T = src.window_transform(w)
            def ras(ps):
                m = np.zeros(a.shape, np.uint8); Q = [np.round(np.stack([(np.asarray(r, float)[:, 0] - T.c) / T.a - .5, (np.asarray(r, float)[:, 1] - T.f) / T.e - .5], 1) * 16).astype(np.int32) for p in ps for r in p]; cv2.fillPoly(m, Q, 1, cv2.LINE_8, 4); return m
            m = ras(own); other = np.zeros_like(m)
            for g in ne:
                if g is f: continue
                for p in polys(g):
                    c = np.asarray(p[0], float)
                    if c[:, 0].max() > b[0] and c[:, 0].min() < b[2] and c[:, 1].max() > b[1] and c[:, 1].min() < b[3]: other |= ras([p])
            keep = (cv2.dilate(m, np.ones((9, 9), np.uint8)) > 0) & ((other == 0) | (m > 0)); a = a * keep; cell = max(2, int(round(half * 2 / 230))); r, c = np.nonzero(a); A = T.f + (r + .5) * T.e; B = T.c + (c + .5) * T.a
            X, Y = forward(A, B, la, lo); I, J = np.floor((X + half) / cell).astype(int), np.floor((half - Y) / cell).astype(int); n = int(math.ceil(half * 2 / cell)); G = np.zeros((n, n)); ok = (I >= 0) & (I < n) & (J >= 0) & (J < n); np.add.at(G, (J[ok], I[ok]), a[r, c][ok])
            rr, cc = np.nonzero(m); km2 = float((np.cos(np.radians(T.f + (rr + .5) * T.e))).sum() * (math.radians(T.a) * ER) ** 2); v = np.sort(G[G > 0])[::-1]; cum = np.cumsum(v); tot = float(cum[-1]); half_n = int(np.searchsorted(cum, tot / 2) + 1)
            jj, ii = np.nonzero(G >= 1); out_line = []
            for p in own:
                q = np.asarray(p[0], float); x, y = forward(q[:, 1], q[:, 0], la, lo); ar = abs(np.sum(x * np.roll(y, 1) - y * np.roll(x, 1))) / 2
                if ar < (half * .012) ** 2: continue
                pts = cv2.approxPolyDP(np.stack([x, y], 1).astype(np.float32)[:, None], half * .0012, True)[:, 0]
                if len(pts) > 3: out_line.append([[round(float(u)), round(float(t))] for u, t in pts] if half > 900 else [[round(float(u), 1), round(float(t), 1)] for u, t in pts])
            with open(os.path.join(out, name + '_people.json'), 'w') as fh: json.dump(dict(cell_km=cell, n=n, cells=[[int(i), int(j), int(round(G[j, i]))] for j, i in zip(jj, ii)], border=out_line), fh, separators=(',', ':'))
            facts[name].update(people=round(tot), land_km2=round(km2), cell_km=cell, cells=int(len(v)), half_cells=half_n, half_km2=half_n * cell * cell, half_share=round(half_n * cell * cell / km2 * 100, 3), empty_share=round(100 - 100 * min(1, (len(v[v >= cell * cell]) * cell * cell) / km2), 1), tallest=round(float(v[0]))); print(name, facts[name], os.path.getsize(os.path.join(out, name + '_people.json')) // 1024, 'KB', flush=True)


if __name__ == '__main__':
    dl = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'studio', 'data', 'earth3d')
    os.makedirs(dl, exist_ok=True); os.makedirs(out, exist_ok=True); facts = dict(sources=dict(relief='NOAA NCEI ETOPO 2022 (public domain)', quakes='USGS ComCat (public domain)', people='GHS-POP R2023A, epoch 2025, European Commission JRC (CC BY 4.0)', borders='Natural Earth 1:10m (public domain)'), built=time.strftime('%Y-%m-%d', time.gmtime()))
    zp = get(GHS, os.path.join(dl, 'ghs.zip')); print('people file', os.path.getsize(zp), flush=True)      # the big one first: a moved file is found out at once
    relief(dl, out, facts); quakes(dl, out, facts); people(dl, out, facts)
    with open(os.path.join(out, 'facts.json'), 'w') as fh: json.dump(facts, fh, indent=1)
