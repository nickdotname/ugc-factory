#!/usr/bin/env python3
"""Turns the raw downloads (NYC Open Data 311, neighbourhood outlines, the MTA's subway timetable) into studio/data/nyc/*.npz|json.
    python studio/nycdata_prep.py RAW_DIR        (RAW_DIR: rats.json nye.json icecream.json nta.geojson gtfs.zip)
Only a time and a place rounded to about 10 m are kept; no address, no caller."""
import csv, datetime as D, io, json, os, sys, zipfile
import numpy as np, cv2
RAW = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'nyc'); LAT0, LON0 = 40.705, -73.935
xy = lambda lon, lat: np.stack([(np.asarray(lon, float) - LON0) * 111.32 * np.cos(np.radians(LAT0)), (np.asarray(lat, float) - LAT0) * 110.57], -1)
for n in ('rats', 'nye', 'icecream'):
    R = json.load(open(os.path.join(RAW, n + '.json'))); t0 = D.datetime.fromisoformat(R[0][0][:10] + 'T00:00'); m = np.array([(D.datetime.fromisoformat(r[0]) - t0).total_seconds() / 60 for r in R], np.int32)
    np.savez_compressed(os.path.join(OUT, n), t=m, xy=xy([r[2] for r in R], [r[1] for r in R]).astype(np.float32), start=str(t0.date()), last=R[-1][0]); print(n, len(R))
G = json.load(open(os.path.join(RAW, 'nta.geojson')))['features']; out = []
for f in G:
    g = f['geometry']; P = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]; rings = []
    for p in P:
        q = xy([a[0] for a in p[0]], [a[1] for a in p[0]]).astype(np.float32)
        if cv2.contourArea(q.reshape(-1, 1, 2)) < .03: continue
        rings.append(np.round(cv2.approxPolyDP(q.reshape(-1, 1, 2), .03, True)[:, 0], 3).tolist())
    if rings: out.append(dict(name=f['properties']['ntaname'], boro=f['properties']['boroname'], type=f['properties']['ntatype'], rings=rings))
json.dump(out, open(os.path.join(OUT, 'nta.json'), 'w'), separators=(',', ':')); print('nta', len(out))
Z = zipfile.ZipFile(os.path.join(RAW, 'gtfs.zip')); rd = lambda n: csv.DictReader(io.TextIOWrapper(Z.open(n), 'utf-8-sig'))
col = {r['route_id']: (r.get('route_color') or '888888') for r in rd('routes.txt')}; stop = {r['stop_id']: (float(r['stop_lon']), float(r['stop_lat'])) for r in rd('stops.txt')}; cal = [r['service_id'] for r in rd('calendar.txt') if r['wednesday'] == '1']; print('weekday services', cal)
sh = {}
for r in rd('shapes.txt'): sh.setdefault(r['shape_id'], []).append((int(r['shape_pt_sequence']), float(r['shape_pt_lon']), float(r['shape_pt_lat'])))
sh = {k: xy(*zip(*[(b, c) for _a, b, c in sorted(v)])) for k, v in sh.items()}; trips = {r['trip_id']: r for r in rd('trips.txt') if r['service_id'] in cal}; st = {}
for r in rd('stop_times.txt'):
    if r['trip_id'] in trips: h, m, s = r['departure_time'].split(':'); st.setdefault(r['trip_id'], []).append((int(r['stop_sequence']), int(h) * 60 + int(m) + int(s) / 60, r['stop_id']))
sid = {k: i for i, k in enumerate(sorted(sh))}; near = {}; rows = []
for k, v in st.items():
    tr = trips[k]; v.sort(); s = sh.get(tr.get('shape_id')) if tr.get('shape_id') in sh else None
    if s is None: continue
    key = (tr['shape_id'], tuple(x[2] for x in v))
    if key not in near:
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(s, axis=0).T))]; i = 0; q = []
        for x in v: p = xy(*stop[x[2]]); i += int(np.argmin(np.hypot(*(s[i:] - p).T))); q.append(d[i])
        near[key] = q
    rows.append((sid[tr['shape_id']], tr['route_id'], [x[1] for x in v], near[key]))
kn = sorted(sh); idx = np.cumsum([0] + [len(r[2]) for r in rows]); print('trips', len(rows), 'no shape', len(st) - len(rows))
np.savez_compressed(os.path.join(OUT, 'subway'), shape=np.array([r[0] for r in rows], np.int16), color=np.array([int(col[r[1]], 16) for r in rows], np.int32), idx=idx, tm=np.concatenate([np.array(r[2], np.float32) for r in rows]).astype(np.float16 if False else np.float32), dist=np.concatenate([np.array(r[3], np.float32) for r in rows]), pts=np.concatenate([sh[k] for k in kn]).astype(np.float32), pidx=np.cumsum([0] + [len(sh[k]) for k in kn]), feed='MTA GTFS 2026-07-31')
