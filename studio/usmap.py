"""The 50 states and DC as screen polygons, for the map formats (duel_video.py).

    import usmap
    m = usmap.layout(x0, y0, x1, y1)        # {'TX': State(...), ...} fitted into that box
    m['TX'].polys                            # list of float (k, 2) arrays in screen pixels
    m['TX'].c                                # the label point (screen pixels)

Geometry: studio/data/us_states.json, Natural Earth 1:50m admin-1 (public domain), simplified (see its _source).
Projection: Albers equal-area conic (29.5 N / 45.5 N, centred on 96 W, the US Census / USGS map of the lower 48),
with Alaska (its own Albers, 0.35 of the scale) and Hawaii (its own, at scale) as insets under the south-west, the
way every US map since the Census atlas draws them. DC is a dot (its polygon is a few pixels).
"""
import json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data', 'us_states.json')

NAMES = None



def _read(p):
    with open(p) as fh: return fh.read()


def _write(p, t):
    with open(p, 'w') as fh: fh.write(t)

def albers(lon, lat, lon0, lat0, p1, p2):
    lon, lat = np.radians(lon), np.radians(lat)
    lon0, lat0, p1, p2 = (math.radians(v) for v in (lon0, lat0, p1, p2))
    n = (math.sin(p1) + math.sin(p2)) / 2; C = math.cos(p1) ** 2 + 2 * n * math.sin(p1)
    r0 = math.sqrt(C - 2 * n * math.sin(lat0)) / n
    r = np.sqrt(C - 2 * n * np.sin(lat)) / n; th = n * (lon - lon0)
    return np.stack([r * np.sin(th), -(r0 - r * np.cos(th))], -1)      # y down


PROJ = {'AK': (-154, 50, 55, 65), 'HI': (-157, 20, 8, 18)}
MAIN = (-96, 37.5, 29.5, 45.5)


class State:
    def __init__(self, code, name, polys):
        self.code, self.name, self.polys = code, name, polys
        allp = np.concatenate(polys)
        self.box = (allp[:, 0].min(), allp[:, 1].min(), allp[:, 0].max(), allp[:, 1].max())
        big = max(polys, key=lambda p: _area(p))                       # the label sits in the biggest piece
        self.c = _centroid(big)
        self.area = sum(_area(p) for p in polys)


def _area(p):
    x, y = p[:, 0], p[:, 1]
    return abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))) / 2


def _centroid(p):
    x, y = p[:, 0], p[:, 1]; x1, y1 = np.roll(x, -1), np.roll(y, -1)
    a = x * y1 - x1 * y; A = a.sum() / 2
    if abs(A) < 1e-9: return p.mean(0)
    return np.array([((x + x1) * a).sum() / (6 * A), ((y + y1) * a).sum() / (6 * A)])


def load():
    global NAMES
    d = json.loads(_read(DATA))['states']
    NAMES = {k: v['name'] for k, v in d.items()}
    return d


def layout(x0, y0, x1, y1):
    """Fit the lower 48 into the box (x0, y0)-(x1, y1); Alaska and Hawaii go into its bottom-left corner."""
    d = load(); raw = {}
    for code, s in d.items():
        prm = PROJ.get(code, MAIN)
        raw[code] = [albers(np.asarray(p)[:, 0], np.asarray(p)[:, 1], *prm) for p in s['polys']]
    low = np.concatenate([p for c, ps in raw.items() if c not in ('AK', 'HI') for p in ps])
    lx0, ly0 = low.min(0); lx1, ly1 = low.max(0)
    k = min((x1 - x0) / (lx1 - lx0), (y1 - y0) / (ly1 - ly0))
    ox = x0 + ((x1 - x0) - (lx1 - lx0) * k) / 2 - lx0 * k; oy = y0 + ((y1 - y0) - (ly1 - ly0) * k) / 2 - ly0 * k
    out = {}
    for code, ps in raw.items():
        if code in ('AK', 'HI'): continue
        out[code] = State(code, d[code]['name'], [p * k + (ox, oy) for p in ps])
    bottom = max(s.box[3] for s in out.values()); left = min(s.box[0] for s in out.values())
    # Alaska at 0.35 of the scale, its bottom on the map's bottom line, its left edge on the map's left
    ak = raw['AK']; a = np.concatenate(ak); ks = k * 0.35
    ax = left - a[:, 0].min() * ks; ay = bottom - a[:, 1].max() * ks + 0.02 * (y1 - y0)
    out['AK'] = State('AK', d['AK']['name'], [p * ks + (ax, ay) for p in ak])
    hi = raw['HI']; h = np.concatenate(hi); kh = k * 1.0
    hx = out['AK'].box[2] + 0.03 * (x1 - x0) - h[:, 0].min() * kh; hy = bottom - h[:, 1].max() * kh + 0.01 * (y1 - y0)
    out['HI'] = State('HI', d['HI']['name'], [p * kh + (hx, hy) for p in hi])
    return out
