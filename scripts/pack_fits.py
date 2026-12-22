#!/usr/bin/env python3
"""Works out studio/data/fits.json for studio/fits_video.py: which countries fit inside a bigger one at their true size.

    python scripts/pack_fits.py [subject ...]

A country is moved as a rigid shape over the sphere (a rotation), so its size never changes. Shapes: Natural Earth 1:50m
(studio/earthdata/countries.json.gz). The places are found by search on a 16 km grid in the host's own equal-area map:
largest first, any turn, the spot that hugs what is already there; checked again on the moved shape itself. A piece may
stick out of the host or over a neighbour by at most MAX_OUT of its own area (coast wiggles), else it is left out."""
import gzip, json, math, os, sys
import cv2, numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(REPO, 'studio', 'data', 'fits.json')
sys.path.insert(0, os.path.join(REPO, 'studio'))
TRIALS = int(os.environ.get('TRIALS', 24))
MAX_OUT, KM, ER = 0.03, 16.0, 6371.0
AFRICA = ['Algeria', 'Angola', 'Benin', 'Botswana', 'Burkina Faso', 'Burundi', 'Cameroon', 'Central African Republic', 'Chad', 'Congo', "Côte d'Ivoire", 'DR Congo', 'Djibouti', 'Egypt', 'Equatorial Guinea', 'Eritrea', 'Ethiopia', 'Gabon', 'Gambia', 'Ghana', 'Guinea', 'Guinea-Bissau', 'Kenya', 'Liberia', 'Libya', 'Madagascar', 'Malawi', 'Mali', 'Mauritania', 'Morocco', 'Mozambique', 'Namibia', 'Niger', 'Nigeria', 'Rwanda', 'Senegal', 'Sierra Leone', 'Somalia', 'Somaliland', 'South Africa', 'South Sudan', 'Sudan', 'Tanzania', 'Togo', 'Tunisia', 'Uganda', 'Western Sahara', 'Zambia', 'Zimbabwe', 'eSwatini']
SUBJECTS = {
    'africa': dict(host=AFRICA, name='AFRICA', pieces=['China', 'United States', 'India', 'Argentina', 'Mexico', 'Peru', 'France', 'Spain', 'Japan', 'Germany', 'Italy', 'United Kingdom', 'New Zealand']),
    'australia': dict(host=['Australia'], name='AUSTRALIA', pieces=['Turkey', 'France', 'Spain', 'Sweden', 'Germany', 'Norway', 'Japan', 'Italy', 'Poland', 'United Kingdom', 'Romania', 'Greece', 'Iceland', 'Portugal']),
    'brazil': dict(host=['Brazil'], name='BRAZIL', pieces=['India', 'Mexico', 'Egypt', 'Turkey', 'France', 'Spain', 'Sweden', 'Germany', 'Japan', 'Italy', 'United Kingdom', 'New Zealand']),
    'usa': dict(host=['United States'], name='THE LOWER 48', pieces=['Mexico', 'Egypt', 'Turkey', 'France', 'Spain', 'Sweden', 'Germany', 'Japan', 'Italy', 'Poland', 'United Kingdom', 'New Zealand', 'Greece']),
}


def world():
    with gzip.open(os.path.join(REPO, 'studio', 'earthdata', 'countries.json.gz'), 'rt', encoding='utf-8') as fh: return {c['name']: c['polys'] for c in json.load(fh)['countries']}


def vec(lon, lat):
    lo, la = np.radians(lon), np.radians(lat); return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1)


def ring_area(r):
    """km2 inside a ring on the sphere (l'Huilier by strips, sin latitude), good to well under 1 % at this scale."""
    r = np.asarray(r, float); lo, s = np.radians(r[:, 0]), np.sin(np.radians(r[:, 1])); return abs(float(np.sum((np.roll(lo, -1) - lo) * (s + np.roll(s, -1)) / 2))) * ER ** 2


def parts(name, W, union=False):
    """The rings drawn for a country: its mainland, and the islands near it that are at least 2 % of it. One ring for the
    lower 48; for a host made of many countries, every outer ring."""
    rings = [p[0] for p in W[name]]; a = [ring_area(r) for r in rings]; k = int(np.argmax(a)); mid = vec(*np.mean(rings[k], 0))
    if name == 'United States' and not union: return [rings[k]]
    return [r for r, v in zip(rings, a) if v >= (0.004 if union else 0.02) * a[k] and math.degrees(math.acos(np.clip(vec(*np.mean(r, 0)) @ mid / np.linalg.norm(mid), -1, 1))) < (14 if name != 'France' else 9)]


def basis(v):
    """Rotation taking lon 0, lat 0 to v with north up: columns out, east, north."""
    v = v / np.linalg.norm(v); e = np.cross([0, 0, 1.0], v); e /= np.linalg.norm(e); return np.stack([v, e, np.cross(v, e)], 1)


def turn(a):
    c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def centre(rings):
    """The middle of area, as a unit vector."""
    m = np.zeros(3)
    for r in rings:
        v = vec(*np.asarray(r, float).T); o = v.mean(0); o /= np.linalg.norm(o); w = np.roll(v, -1, 0); m += ((np.cross(v - o, w - o) @ o)[:, None] * (v + w + o) / 3).sum(0)
    return m / np.linalg.norm(m) * (1 if m @ vec(*np.asarray(rings[0], float).T).mean(0) > 0 else -1)


def flat(v, B, n):
    """Unit vectors -> pixels of the host's Lambert equal-area map (B its basis)."""
    q = v @ B; k = np.sqrt(2 / np.maximum(1 + q[:, 0], 1e-6)) * ER / KM; return np.stack([n / 2 + q[:, 1] * k, n / 2 - q[:, 2] * k], 1)


def draw(rings, R, B, n):
    m = np.zeros((n, n), np.uint8); cv2.fillPoly(m, [np.round(flat(vec(*np.asarray(r, float).T) @ R.T, B, n) * 16).astype(np.int32) for r in rings], 1, cv2.LINE_8, 4); return m


def solve(key, trial=0):
    """One packing; trial > 0 shuffles the first few and jitters the choice of spot, so main() can keep the fullest."""
    rg = np.random.default_rng(trial); W = world(); S = SUBJECTS[key]; host = [r for c in S['host'] for r in (parts(c, W, True) if key == 'africa' else parts(c, W))]; big = max(host, key=ring_area)
    C = centre([big]) if key != 'africa' else vec(17.0, 3.0); B = basis(C); n = {'africa': 620, 'brazil': 360, 'usa': 360, 'australia': 330}[key]
    H = cv2.morphologyEx(draw(host, np.eye(3), B, n), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); total = sum(ring_area(r) for r in host); used = np.zeros_like(H); got = []
    todo = list(S['pieces']); k = 3 if key == 'africa' else 5; todo[:k] = [todo[i] for i in rg.permutation(k)] if trial else todo[:k]
    for name in todo:
        rings = parts(name, W); c = centre(rings); P0 = basis(c); area = sum(ring_area(r) for r in rings); best = None
        blocked = ((H == 0) | (used > 0)).astype(np.float32); rim = cv2.dilate(blocked, np.ones((7, 7))) - blocked; Fb, Fr = np.fft.rfft2(blocked), np.fft.rfft2(rim)
        for deg in range(0, 360, 12):
            m = draw(rings, B @ turn(math.radians(deg)) @ P0.T, B, n).astype(np.float32); s = m.sum(); Fm = np.conj(np.fft.rfft2(m)); over = np.fft.irfft2(Fb * Fm, s=m.shape) / s; hug = np.fft.irfft2(Fr * Fm, s=m.shape) / s
            sc = np.where(over < MAX_OUT * 0.9, hug - 4 * over - 0.0012 * min(deg, 360 - deg) + (0.12 * rg.random() if trial else 0), -9); iy, ix = np.unravel_index(np.argmax(sc), sc.shape)
            if sc[iy, ix] > -9 and (best is None or sc[iy, ix] > best[0]): best = (sc[iy, ix], deg, (ix + n // 2) % n - n // 2, (iy + n // 2) % n - n // 2)
        if best is None: continue
        _, deg, dx, dy = best; fin = None
        for ddeg in (-6, -3, 0, 3, 6):                                            # the moved shape itself: nudged until it lies clear
            for oy in range(-4, 5, 2):
                for ox in range(-4, 5, 2):
                    x, y = (dx + ox) * KM / ER, -(dy + oy) * KM / ER; rho = math.hypot(x, y); a = 2 * math.asin(min(1, rho / 2)); t = np.array([math.cos(a), math.sin(a) * x / (rho or 1), math.sin(a) * y / (rho or 1)]); v = B @ t
                    R = basis(v) @ turn(math.radians(deg + ddeg)) @ P0.T; m = draw(rings, R, B, n); out = float(((m > 0) & (blocked > 0)).sum()) / max(1, m.sum())
                    if fin is None or out < fin[0]: fin = (out, R, m)
        if fin[0] > MAX_OUT: continue
        used |= fin[2]; got.append(dict(name={'United States': 'USA, lower 48'}.get(name, name), key=name, km2=int(round(area, -3)), out=round(fin[0], 4), R=[[round(float(z), 6) for z in row] for row in fin[1]]))
    print(key, trial, [p['key'] for p in got], 'host %.2fM km2, filled %.0f %%' % (total / 1e6, 100 * sum(p['km2'] for p in got) / total))
    if os.environ.get('SHOW'): cv2.imwrite(os.path.join(os.environ['SHOW'], 'fits_%s_%d.png' % (key, trial)), (H * 90 + used * 150).astype(np.uint8))
    return dict(name=S['name'], host=S['host'], km2=int(round(total, -3)), centre=[round(float(x), 6) for x in C], pieces=got)


if __name__ == '__main__':
    doc = {}
    if os.path.exists(OUT):
        with open(OUT, encoding='utf-8') as fh: doc = json.load(fh)
    doc['source'] = 'Natural Earth 1:50m Admin 0 (public domain), areas on a 6,371 km sphere; scripts/pack_fits.py'
    for k in sys.argv[1:] or list(SUBJECTS): doc.setdefault('subjects', {})[k] = max((solve(k, t) for t in range(TRIALS)), key=lambda d: sum(p['km2'] for p in d['pieces']))
    with open(OUT, 'w', encoding='utf-8') as fh: json.dump(doc, fh, ensure_ascii=False)
