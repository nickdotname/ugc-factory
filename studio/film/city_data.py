"""The real New York for studio/film/city.py: building footprints with their heights (NYC Open Data, Building Footprints 5zhs-2jue), and
coast, parks, roads, rails, piers and runways (OpenStreetMap contributors, ODbL, through Overpass; New Jersey's towers come from there too).
Runs on GitHub's runners (city-data.yml).      python studio/film/city_data.py OUTDIR [region ...]
Out: REGION.json.gz, metres x 10 east and north of its origin, and REGION.png to look at. A film that shows it says "Map data © OpenStreetMap contributors, NYC Open Data"."""
import gzip, json, math, os, sys, time, urllib.parse, urllib.request
from shapely.geometry import LineString, Polygon, MultiPolygon, box, Point
from shapely.ops import polygonize, unary_union
from shapely.strtree import STRtree
UA = {'User-Agent': 'ugc-factory (map data for a drawn film)'}
# box: south, west, north, east; near: all houses in these boxes; tall: elsewhere only what is taller (feet); nj: OpenStreetMap's towers west of the Hudson
R = dict(
    harbor=dict(box=(40.622, -74.095, 40.735, -73.970), near=[(40.630, -74.090, 40.650, -74.068), (40.630, -74.045, 40.645, -74.015)], tall=90, nj=True),
    queens=dict(box=(40.752, -73.945, 40.796, -73.852), near=[(40.758, -73.935, 40.792, -73.858)], tall=60, nj=False),
    midtown=dict(box=(40.698, -74.045, 40.800, -73.925), near=[(40.706, -74.018, 40.788, -73.950)], tall=80, nj=True))


def get(url, data=None, tries=3, wait=240):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=UA), timeout=wait) as r: return json.loads(r.read())
        except Exception as e: print('  again', k + 1, url[:110], e, flush=True); time.sleep(6 * (k + 1))
    raise RuntimeError(url[:140])


def houses(b, over=0):
    out = []; q = {'$select': 'the_geom,height_roof,ground_elevation', '$where': 'within_box(the_geom, %f, %f, %f, %f) AND height_roof > %d' % (b[2], b[1], b[0], b[3], over), '$limit': '50000', '$order': ':id'}
    while True:
        d = get('https://data.cityofnewyork.us/resource/5zhs-2jue.json?' + urllib.parse.urlencode({**q, '$offset': len(out)})); out += d
        if len(d) < 50000: break
    print('  houses', b, len(out), out[:1] and list(out[0]), flush=True); return out


def osm(b, parts):
    q = '[out:json][timeout:200];(%s);out geom;' % ''.join('%s(%f,%f,%f,%f);' % (p, *b) for p in parts)
    for u in ('https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter', 'https://overpass.private.coffee/api/interpreter'):
        try: return get(u, urllib.parse.urlencode({'data': q}).encode(), 2)['elements']
        except Exception as e: print('  overpass', e, flush=True)
    raise RuntimeError('no Overpass server answered')


def make(name, out):
    r = R[name]; b = r['box']; la0, lo0 = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; kx, ky = 111320 * math.cos(math.radians(la0)), 111132.0; xy = lambda lo, la: ((lo - lo0) * kx, (la - la0) * ky); I = lambda ps: [int(round(v * 10)) for p in ps for v in p[:2]]
    frame = box(*xy(b[1], b[0]), *xy(b[3], b[2])); clean = lambda p: p if p.is_valid else p.buffer(0); polys = lambda g: [g] if isinstance(g, Polygon) else [x for x in getattr(g, 'geoms', []) if isinstance(x, Polygon)]
    seen, B = set(), []
    for rows in [houses(n) for n in r['near']] + [houses(b, r['tall'])]:
        for d in rows:
            g = d.get('the_geom') or {}; cs = g.get('coordinates') or []; cs = cs if g.get('type') == 'MultiPolygon' else [cs]
            for c in cs:
                p = clean(Polygon([xy(*q[:2]) for q in c[0]])).simplify(.6)
                for q in polys(p):
                    key = (round(q.centroid.x), round(q.centroid.y))
                    if key in seen or q.area < 18: continue
                    seen.add(key); B.append([round(float(d.get('height_roof') or 0) * .3048, 1), round(float(d.get('ground_elevation') or 0) * .3048, 1), I(list(q.exterior.coords)[:-1])])
    E = osm(b, ['way["natural"="coastline"]', 'way["highway"~"^(motorway|trunk|primary|secondary|tertiary|motorway_link|residential)$"]', 'way["railway"~"^(subway|light_rail)$"]', 'way["leisure"="park"]', 'relation["leisure"="park"]', 'way["natural"="water"]', 'relation["natural"="water"]', 'way["man_made"="pier"]', 'way["aeroway"~"^(runway|taxiway|apron|terminal)$"]', 'way["man_made"="bridge"]'])
    if r['nj']:
        n = 0
        for e in osm((b[0], b[1], b[2], -74.012), ['way["building"]["height"]', 'way["building"]["building:levels"]']):
            t = e.get('tags', {}); h = 0
            try: h = float(str(t.get('height', '0')).split()[0].replace('m', '')) or 0
            except ValueError: pass
            try: h = h or 3.4 * float(t.get('building:levels', 0))
            except ValueError: pass
            g = e.get('geometry') or []; ps = [xy(p['lon'], p['lat']) for p in g]
            if h < 24 or len(ps) < 4 or not any(p['lon'] < -74.022 for p in g): continue
            for q in polys(clean(Polygon(ps)).simplify(.6)):
                key = (round(q.centroid.x), round(q.centroid.y))
                if key not in seen: seen.add(key); n += 1; B.append([round(h, 1), 2.0, I(list(q.exterior.coords)[:-1])])
        print('  towers across the river', n)
    way = lambda e: [xy(p['lon'], p['lat']) for p in e.get('geometry') or [] if p]; coast = [way(e) for e in E if e.get('tags', {}).get('natural') == 'coastline']; coast = [c for c in coast if len(c) > 1]
    cells = list(polygonize(unary_union([LineString(c).intersection(frame.buffer(5)) for c in coast] + [frame.exterior]))); tree = STRtree(cells); vote = [0] * len(cells)
    for c in coast:                                                                                   # OpenStreetMap draws a coast with the land on its left
        for p, q in zip(c, c[1:]):
            dx, dy = q[0] - p[0], q[1] - p[1]; n = math.hypot(dx, dy)
            if n < 1: continue
            for s in (1, -1):
                pt = Point((p[0] + q[0]) / 2 - s * dy / n * .7, (p[1] + q[1]) / 2 + s * dx / n * .7)
                for i in tree.query(pt):
                    if cells[i].contains(pt): vote[i] += s
    land = unary_union([c for c, v in zip(cells, vote) if v > 0]); kinds = lambda k, v=None: [e for e in E if k in e.get('tags', {}) and (v is None or e['tags'][k] == v)]
    def areas(es):
        o = []
        for e in es:
            rings = [way(e)] if e['type'] == 'way' else [[xy(p['lon'], p['lat']) for p in m.get('geometry') or [] if p] for m in e.get('members', []) if m.get('role') != 'inner']
            if e['type'] == 'relation': o += list(polygonize(unary_union([LineString(x) for x in rings if len(x) > 1]))) if rings else []
            else: o += [clean(Polygon(x)) for x in rings if len(x) > 3]
        return unary_union(o).intersection(frame) if o else Polygon()
    water = areas(kinds('natural', 'water')); land = land.difference(water); shape = lambda g, s=1.0, a=60: [[I(list(p.exterior.coords)[:-1])] + [I(list(h.coords)[:-1]) for h in p.interiors if Polygon(h).area > a] for p in polys(g.simplify(s)) if p.area > a]
    roads = [[e['tags']['highway'].split('_')[0], e['tags'].get('bridge', '') not in ('', 'no'), I(LineString(way(e)).simplify(1).coords)] for e in kinds('highway') if len(way(e)) > 1]
    rails = [[e['tags'].get('name', '') or e['tags'].get('ref', ''), e['tags'].get('tunnel', '') not in ('', 'no'), I(way(e))] for e in kinds('railway') if len(way(e)) > 1]
    aero = [[e['tags']['aeroway'], float(str(e['tags'].get('width', '0')).split()[0] or 0) if str(e['tags'].get('width', '0')).split()[0].replace('.', '').isdigit() else 0, I(way(e))] for e in kinds('aeroway') if len(way(e)) > 1]
    D = dict(origin=[la0, lo0], box=[int(v * 10) for v in frame.bounds], day=time.strftime('%Y-%m-%d'), houses=B, land=shape(land, 1.5), parks=shape(areas(kinds('leisure', 'park')).intersection(land), 1.5, 400), piers=shape(areas([e for e in kinds('man_made') if e['type'] == 'way']), .5), roads=roads, rails=rails, aero=aero)
    os.makedirs(out, exist_ok=True); p = os.path.join(out, name + '.json.gz')
    with gzip.open(p, 'wt', compresslevel=9) as f: json.dump(D, f, separators=(',', ':'))
    print(name, {k: len(v) for k, v in D.items() if isinstance(v, list)}, os.path.getsize(p) // 1000, 'KB', 'tallest', sorted((h for h, _, _ in B), reverse=True)[:5], flush=True)
    from PIL import Image, ImageDraw
    x0, y0, x1, y1 = frame.bounds; k = 1600 / max(x1 - x0, y1 - y0); im = Image.new('RGB', (int((x1 - x0) * k), int((y1 - y0) * k)), '#1f3f6a'); d = ImageDraw.Draw(im); T = lambda f: [((f[i] / 10 - x0) * k, (y1 - f[i + 1] / 10) * k) for i in range(0, len(f), 2)]
    for g, c, h in ((D['land'], '#3a3f52', '#1f3f6a'), (D['parks'], '#2f6a48', '#3a3f52'), (D['piers'], '#50566a', '#50566a')): [(d.polygon(T(p[0]), fill=c), [d.polygon(T(q), fill=h) for q in p[1:]]) for p in g]
    for c, br, l in roads: c != 'residential' and d.line(T(l), fill='#8a90a8', width=2)
    for h, g, l in B: d.polygon(T(l), fill=(255, max(60, 230 - int(h)), 120) if h > 40 else '#a89a8a')
    for n, t, l in rails: d.line(T(l), fill='#ff50e0' if not t else '#a03090', width=2)
    for a, w, l in aero: d.line(T(l), fill='#ffffff', width=4 if a == 'runway' else 1)
    im.save(os.path.join(out, name + '.png'))


if __name__ == '__main__':
    bad = 0
    for n in sys.argv[2:] or list(R):
        try: make(n, sys.argv[1])
        except Exception:
            import traceback; traceback.print_exc(); bad = 1
    sys.exit(bad)
