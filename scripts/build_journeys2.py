#!/usr/bin/env python3
"""The ground under `rise` and `pangea`, and the drifting buoy of `journeys`' bottle, made on GitHub Actions and committed small.

    python scripts/build_journeys2.py DOWNLOAD_DIR OUT_DIR [rise] [pangea] [bottle]     (numpy, opencv, rasterio, scikit-image, scipy, netCDF4, pygplates)

  rise     Copernicus DEM GLO-30 / GLO-90 (surface model: roofs and trees count), Sentinel-2 cloudless 2016 by EOX (CC BY 4.0), as scripts/build_drops.py
           reads them. <place>_<j>_reach.jp2 is the lowest sea level at which water joined to the open sea stands in a cell (a flood fill from the sea).
  pangea   Scotese & Wright (2018) PALEOMAP PaleoDEMs, 6 arc-minutes, every 5 million years, CC BY 4.0, doi 10.5281/zenodo.5460860; New York's old places
           from the PALEOMAP rotation model that comes with them (pyGPlates)
  bottle   NOAA Global Drifter Program, 6-hourly quality-controlled buoy positions (US government data)"""
import csv, glob, io, json, os, re, subprocess, sys, urllib.parse, urllib.request, zipfile
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_journeys import get
OFF = 11000
RISE = {'newyork': (40.70, -74.02), 'miami': (25.80, -80.25), 'holland': (52.30, 4.75), 'bangladesh': (23.10, 90.35)}; HALF = (32, 300)
ZEN = ('https://zenodo.org/records/5460860/files/%s?download=1', 'https://www.earthbyte.org/webdav/ftp/Data_Collections/Scotese_Wright_2018_PaleoDEM/%s')
ERD = 'https://erddap.aoml.noaa.gov/gdp/erddap/tabledap/drifter_6hour_qc.csv?'
def fetch(name, path):
    for u in ZEN:
        r = subprocess.run(['curl', '-sSfL', '--retry', '2', '-o', path, u % name]); print(u % name, r.returncode, flush=True)      # says it is curl: Zenodo turns away a script that calls itself a browser
        if not r.returncode: return path
    raise SystemExit('no ' + name)


jp2 = lambda p, z, q: cv2.imwrite(p, np.clip(np.round(z), 0, 65535).astype(np.uint16), [cv2.IMWRITE_JPEG2000_COMPRESSION_X1000, q])


def rise(dl, out):
    import build_drops as D
    from skimage.morphology import reconstruction
    for name, (la, lo) in RISE.items():
        for j, half in enumerate(HALF):
            A, B = D.lattice(1200, half, la, lo); z = D.dem(A, B, 30 if j == 0 else 90, 3600 if j == 0 else 400); q = 10                       # decimetres kept
            sea = np.abs(z) < .02; k, lab, st, _ = cv2.connectedComponentsWithStats(sea.astype(np.uint8), connectivity=4); big = np.isin(lab, [i for i in range(1, k) if st[i, 4] > 1500]); cost = np.where(big, 0, np.maximum(z, .1))      # the sea is exactly 0 there, over a wide area
            seed = np.where(big, 0, cost.max()); r = reconstruction(seed, cost, method='erosion'); r = np.where(big, 0, r)
            jp2(os.path.join(out, '%s_%d.jp2' % (name, j)), (z + 100) * q, 200); jp2(os.path.join(out, '%s_%d_reach.jp2' % (name, j)), np.minimum(r, 200) * 100, 120)
            A, B = D.lattice(2048, half, la, lo); cv2.imwrite(os.path.join(out, '%s_%d.webp' % (name, j)), D.picture(A, B), [cv2.IMWRITE_WEBP_QUALITY, 82])
            land = ~big; print(name, half, 'sea now %.1f%%' % (100 * big.mean()), {m: round(100 * float((land & (r <= m)).sum() / land.sum()), 1) for m in (1, 2, 5, 10, 20, 40, 70)}, flush=True)


def pangea(dl, out):
    import netCDF4
    z = zipfile.ZipFile(fetch('Scotese_Wright_2018_Maps_1-88_6minX6min_PaleoDEMS_nc.zip', os.path.join(dl, 'dem.zip'))); names = [n for n in z.namelist() if n.endswith('.nc') and '__MACOSX' not in n]; print(names[:8], len(names)); got = {}
    for n in names:
        m = re.findall(r'(\d+(?:\.\d+)?)\s*Ma', n)
        if not m or float(m[-1]) > 251: continue
        p = z.extract(n, dl); d = netCDF4.Dataset(p); v = next(v for v in d.variables.values() if v.ndim == 2); lat = next(d.variables[k][:] for k in d.variables if k.lower().startswith('lat')); a = np.ma.filled(v[:], 0).astype(np.float32); a = a[::-1] if lat[0] < lat[-1] else a
        a = cv2.resize(a, (1800, 900), interpolation=cv2.INTER_AREA); age = float(m[-1]); jp2(os.path.join(out, 'ma_%05.1f.jp2' % age), a + OFF, 60); got[age] = [float(a.min()), float(a.max())]
    print(json.dumps(got))
    import pygplates
    z = zipfile.ZipFile(fetch('Scotese_PaleoAtlas_v3.zip', os.path.join(dl, 'atlas.zip'))); z.extractall(os.path.join(dl, 'atlas')); f = [p for p in glob.glob(os.path.join(dl, 'atlas', '**', '*'), recursive=True) if '__MACOSX' not in p]; print('\n'.join(p[len(dl):] for p in f if not p.endswith(('.jpg', '.png', '.nc')))[:3500])
    rot = next(p for p in f if p.lower().endswith('.rot')); R = pygplates.RotationModel(rot); pol = [p for p in f if 'olygon' in p and p.lower().endswith(('.gpml', '.gpmlz', '.shp'))]; print(rot, pol); pid = 101; pt = pygplates.PointOnSphere(40.7, -74.0)
    for p in pol:
        try: r = pygplates.PlatePartitioner(p, R).partition_point(pt); pid = r.get_feature().get_reconstruction_plate_id() if r else pid; print('plate', p, pid)
        except Exception as e: print('polygons', p, e)
    where = {str(a): [round(v, 2) for v in (R.get_rotation(float(a), pid) * pt).to_lat_lon()] for a in range(0, 251, 5)}; json.dump(dict(plate=pid, newyork=where), open(os.path.join(out, 'newyork_past.json'), 'w')); print(pid, where)


def bottle(dl, out):
    ask = lambda q: list(csv.DictReader(io.StringIO(urllib.request.urlopen(ERD + urllib.parse.quote(q, safe='=&,()'), timeout=600).read().decode())))[1:]
    rows = ask('ID,start_lon,start_lat,end_lon,end_lat,start_date,end_date&distinct()'); f = lambda v: float(v) if v not in ('', 'NaN') else 999.; print(len(rows), rows[:1]); c = {}
    for r in rows:
        if -76 < f(r['start_lon']) < -62 and 33 < f(r['start_lat']) < 43 and -13 < f(r['end_lon']) < 6 and 48 < f(r['end_lat']) < 66: c[r['ID']] = r
    print(len(c), 'crossed:', list(c.values())[:40]); best = None
    for i, r in list(c.items())[:12]:
        t = ask('ID,time,latitude,longitude&ID="%s"' % i); p = [(x['time'], float(x['latitude']), float(x['longitude'])) for x in t if x['latitude'] not in ('', 'NaN')]
        if p: print(i, len(p), p[0], p[-1]); best = max([best or [], p, ], key=len) if not best or p[-1][2] > best[-1][2] else best; json.dump(dict(id=i, track=[[a[:10], round(b, 2), round(d, 2)] for a, b, d in p[::4]]), open(os.path.join(out, 'buoy_%s.json' % i), 'w'))


if __name__ == '__main__':
    dl, out = sys.argv[1:3]; os.makedirs(dl, exist_ok=True); os.makedirs(out, exist_ok=True); bad = 0
    for w in sys.argv[3:] or ['rise', 'pangea', 'bottle']:
        try: globals()[w](dl, out)
        except BaseException as e: import traceback; traceback.print_exc(); bad += 1; print('FAILED', w, e, flush=True)
    for f in sorted(os.listdir(out)): print(f, os.path.getsize(os.path.join(out, f)))
