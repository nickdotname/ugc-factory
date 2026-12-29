#!/usr/bin/env python3
"""The ground under earth.data.live's `made` films ("invented in new york"): a state's outline and three squares of satellite land.

    python scripts/build_made.py outline STATE_FIPS us-atlas/states-10m.json studio/data/made/new-york     (any machine; US Census shapes, public domain)
    python scripts/build_made.py ground studio/data/made/new-york.json OUT_DIR                               (GitHub Actions; numpy opencv-python-headless rasterio)

Ground, each square in km around its own centre: `near` (where the film opens), `state`, `far` (up to the horizon). Picture .webp, heights .png (uint16, m + 1000).
Sources: Sentinel-2 cloudless 2016 by EOX IT Services GmbH, CC BY 4.0 (contains modified Copernicus Sentinel data 2016 & 2017); Copernicus DEM
GLO-90 (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA."""
import concurrent.futures as cf, json, os, sys, time
import numpy as np


def outline(fips, atlas, out):
    d = json.load(open(atlas)); T = d['transform']; s, t = np.array(T['scale']), np.array(T['translate']); arcs = [np.cumsum(np.array(a), 0) * s + t for a in d['arcs']]
    g = next(x for x in d['objects']['states']['geometries'] if x['id'] == fips); polys = g['arcs'] if g['type'] == 'MultiPolygon' else [g['arcs']]; R = []
    for p in polys:
        r = []
        for i in p[0]: a = arcs[i] if i >= 0 else arcs[~i][::-1]; r += [tuple(np.round(q, 4)) for q in (a if not r else a[1:])]
        R.append([[float(y), float(x)] for x, y in r])
    R.sort(key=len, reverse=True)
    with open(out + '-outline.json', 'w') as f: json.dump(R, f, separators=(',', ':'))
    print(g['properties'], len(R), 'rings', [len(r) for r in R][:8])


def ground(spec, out):
    import cv2
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from build_drops import S2, dem, lattice
    from build_earth3d import get
    os.makedirs(out, exist_ok=True); S = json.load(open(spec)); name = os.path.splitext(os.path.basename(spec))[0]
    for sq in S['ground']:
        n, h, (la, lo) = sq['px'], sq['half'], sq['at']; t0 = time.time(); A, B = lattice(n, h, la, lo); a0, a1, b0, b1 = A.min(), A.max(), B.min(), B.max(); k = sq.get('cuts', 4); m = 2560
        def one(ij):
            i, j = ij; y1, y0 = a1 - (a1 - a0) * i / k, a1 - (a1 - a0) * (i + 1) / k; x0, x1 = b0 + (b1 - b0) * j / k, b0 + (b1 - b0) * (j + 1) / k
            im = cv2.imdecode(np.frombuffer(get(S2 % (m, m, x0, y0, x1, y1)), np.uint8), cv2.IMREAD_COLOR)
            if im is None: raise SystemExit('no picture')
            return ij, im
        big = np.zeros((k * m, k * m, 3), np.uint8)
        with cf.ThreadPoolExecutor(3) as ex:
            for (i, j), im in ex.map(one, [(i, j) for i in range(k) for j in range(k)]): big[i * m:(i + 1) * m, j * m:(j + 1) * m] = im
        N = k * m; mx = ((B - b0) / (b1 - b0) * N - .5).astype(np.float32); my = ((a1 - A) / (a1 - a0) * N - .5).astype(np.float32); pic = np.zeros((n, n, 3), np.uint8)
        for y in range(0, n, 1024): pic[y:y + 1024] = cv2.remap(big, mx[y:y + 1024], my[y:y + 1024], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        cv2.imwrite(os.path.join(out, '%s-%s.webp' % (name, sq['name'])), pic, [cv2.IMWRITE_WEBP_QUALITY, 93]); del big, mx, my
        q = sq['cells']; A, B = lattice(q, h, la, lo); z = dem(A, B, 90, sq['dem']); cv2.imwrite(os.path.join(out, '%s-%s.png' % (name, sq['name'])), np.clip(z + 1000, 0, 65535).astype(np.uint16)); print(sq['name'], n, '%.0f m a pixel' % (2000 * h / n), round(time.time() - t0), 's', flush=True)


if __name__ == '__main__': outline(*sys.argv[2:5]) if sys.argv[1] == 'outline' else ground(*sys.argv[2:4])
