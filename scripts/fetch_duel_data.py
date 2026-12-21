#!/usr/bin/env python3
"""Counts per US state for earth.data.live's `duel` style (studio/duel_video.py), written to studio/data/duel/<id>.json.

    python scripts/fetch_duel_data.py                 # every matchup below
    python scripts/fetch_duel_data.py coffee pizza    # just these

Runs in GitHub Actions (.github/workflows/duel-data.yml); a cloud session cannot reach these hosts.

Sources (each file records its own source line, the date it was fetched and the run it came from):
  brands      All The Places (alltheplaces.xyz, CC0): its latest weekly run, one GeoJSON per spider (each company's own
              store locator). A store counts in the state its point falls in (studio/data/us_states.json polygons;
              a point just off a coastline falls back to the store's addr:state).
  lighthouses, ski areas, volcanoes
              OpenStreetMap through the Overpass API (ODbL: credited on screen "© OpenStreetMap contributors").
  earthquakes USGS ComCat (public domain): M2.5+ in the ten calendar years before this one, located in a state.
  north_pole  NOAA NCEI: the north magnetic pole a year at a time since 1590 (studio/data/north_pole.json, for `track`).
  tornadoes   NOAA Storm Prediction Center's tornado database (public domain), the ten latest years it has.

Never writes a file it does not trust: a matchup whose total is under its floor, or whose stores sit in fewer
states than expected, is reported and left as it was (the renderer then keeps the older file, or has none).
Hand-checked files (national_parks, pharmacy, dollar) are not touched by this script.
"""
import csv, datetime, io, json, os, re, sys, time, urllib.parse, urllib.request
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, 'studio', 'data', 'duel')
UA = {'User-Agent': 'ugc-factory duel-data (github actions)'}
TODAY = datetime.date.today().isoformat()

ATP = 'All The Places (alltheplaces.xyz, CC0), each company\'s store locator'


def side(key, name, spiders, mapc, bg, fg, text=None, font='Montserrat-ExtraBold', border=None, floor=50, ceiling=10 ** 6, fuel=False):
    b = dict(bg=bg, fg=fg, text=text or name, font=font)
    if border: b['border'] = border
    return dict(key=key, name=name, spiders=spiders, map=mapc, badge=b, floor=floor, ceiling=ceiling, fuel=fuel)


BRANDS = {
    'coffee': ('Does your state have more Starbucks or Dunkin\'?', [
        side('starbucks', 'Starbucks', ['starbucks_us'], '#00704A', '#00704A', '#FFFFFF', 'STARBUCKS', floor=12000),
        side('dunkin', 'Dunkin\'', ['dunkin_us'], '#FF671F', '#FF671F', '#FFFFFF', 'DUNKIN\'', floor=7000)]),
    'warehouse': ('Does your state have more Costco or Sam\'s Club?', [
        side('costco', 'Costco', ['costco_ca_gb_us'], '#E31837', '#005DAA', '#FFFFFF', 'COSTCO', floor=450, ceiling=700),
        side('sams_club', 'Sam\'s Club', ['sams_club'], '#0067A0', '#FFFFFF', '#0067A0', 'Sam\'s Club', 'Poppins-Bold', '#0067A0', floor=450, ceiling=650)]),
    'pizza': ('Does your state have more Domino\'s or Pizza Hut?', [
        side('dominos', 'Domino\'s', ['dominos_pizza_us'], '#006491', '#006491', '#FFFFFF', 'Domino\'s', 'Poppins-Bold', floor=5000),
        side('pizza_hut', 'Pizza Hut', ['pizza_hut_us'], '#C8102E', '#C8102E', '#FFFFFF', 'Pizza Hut', 'Poppins-Bold', floor=5000)]),
    'burgers': ('Does your state have more McDonald\'s or Burger King?', [
        side('mcdonalds', 'McDonald\'s', ['mcdonalds_us', 'mcdonalds'], '#FFC72C', '#DA291C', '#FFC72C', 'McDonald\'s', 'Poppins-Bold', floor=11000),
        side('burger_king', 'Burger King', ['burger_king'], '#502314', '#F5EBDC', '#D62300', 'BURGER KING', border='#D62300', floor=5000)]),
    'burgers2': ('Does your state have more Burger King or Wendy\'s?', [
        side('burger_king', 'Burger King', ['burger_king'], '#D62300', '#F5EBDC', '#D62300', 'BURGER KING', border='#D62300', floor=5000),
        side('wendys', 'Wendy\'s', ['wendys'], '#1F6FB5', '#FFFFFF', '#E2203D', 'Wendy\'s', 'Fraunces', '#E2203D', floor=5000)]),
    'home': ('Does your state have more Home Depot or Lowe\'s?', [
        side('home_depot', 'Home Depot', ['home_depot'], '#F96302', '#F96302', '#FFFFFF', 'THE HOME DEPOT', floor=1800),
        side('lowes', 'Lowe\'s', ['lowes_us'], '#004990', '#004990', '#FFFFFF', 'LOWE\'S', floor=1500)]),
    'big_box': ('Does your state have more Walmart or Target?', [
        side('walmart', 'Walmart', ['walmart_us'], '#0071CE', '#0071CE', '#FFFFFF', 'Walmart', 'Poppins-Bold', floor=4000),
        side('target', 'Target', ['target_us'], '#CC0000', '#FFFFFF', '#CC0000', 'TARGET', border='#CC0000', floor=1700)]),
    # 2026-12-21 review: the page's second-best style (median 1,320, n=7) had nine subjects for two a day. Every spider
    # below was counted in All The Places' own stats of the 2026-12-05 run; the floors sit a little under those counts.
    'chicken': ('Does your state have more Chick-fil-A or Popeyes?', [
        side('chick_fil_a', 'Chick-fil-A', ['chick_fil_a'], '#DD0031', '#FFFFFF', '#DD0031', 'Chick-fil-A', 'Poppins-Bold', '#DD0031', floor=2700),
        side('popeyes', 'Popeyes', ['popeyes'], '#F28C00', '#F28C00', '#FFFFFF', 'POPEYES', floor=2700)]),
    'chicken2': ('Does your state have more KFC or Popeyes?', [
        side('kfc', 'KFC', ['kfc_us'], '#B5121B', '#B5121B', '#FFFFFF', 'KFC', floor=3000),
        side('popeyes', 'Popeyes', ['popeyes'], '#F28C00', '#F28C00', '#FFFFFF', 'POPEYES', floor=2700)]),
    'tacos': ('Does your state have more Taco Bell or Chipotle?', [
        side('taco_bell', 'Taco Bell', ['taco_bell_us'], '#702082', '#702082', '#FFFFFF', 'TACO BELL', floor=6500),
        side('chipotle', 'Chipotle', ['chipotle'], '#A3401B', '#FFFFFF', '#A3401B', 'CHIPOTLE', border='#A3401B', floor=3300)]),
    'diners': ('Does your state have more Waffle House or IHOP?', [
        side('waffle_house', 'Waffle House', ['waffle_house_us'], '#E0B000', '#FFD400', '#111111', 'WAFFLE HOUSE', floor=1700),
        side('ihop', 'IHOP', ['ihop'], '#00558C', '#00558C', '#FFFFFF', 'IHOP', 'Poppins-Bold', floor=1400)]),
    'diners2': ('Does your state have more IHOP or Denny\'s?', [
        side('ihop', 'IHOP', ['ihop'], '#00558C', '#00558C', '#FFFFFF', 'IHOP', 'Poppins-Bold', floor=1400),
        side('dennys', 'Denny\'s', ['dennys_us'], '#E0A800', '#FFC72C', '#C8102E', 'Denny\'s', 'Poppins-Bold', floor=1050)]),
    'corner': ('Does your state have more 7-Eleven or Circle K?', [
        side('seven_eleven', '7-Eleven', ['seven_eleven_ca_us'], '#008061', '#008061', '#FFFFFF', '7-ELEVEN', floor=8000, fuel=True),
        side('circle_k', 'Circle K', ['circle_k'], '#DA291C', '#DA291C', '#FFFFFF', 'CIRCLE K', floor=4500, fuel=True)]),
    'subs': ('Does your state have more Starbucks or Subway?', [
        side('starbucks', 'Starbucks', ['starbucks_us'], '#00704A', '#00704A', '#FFFFFF', 'STARBUCKS', floor=12000),
        side('subway', 'Subway', ['subway_us'], '#E5B300', '#FFC600', '#00703C', 'SUBWAY', floor=15000)]),
    'icecream': ('Does your state have more Dairy Queen or Baskin-Robbins?', [
        side('dairy_queen', 'Dairy Queen', ['dairy_queen'], '#C8102E', '#C8102E', '#FFFFFF', 'DQ', floor=3500),
        side('baskin_robbins', 'Baskin-Robbins', ['baskin_robbins_us'], '#E4458F', '#FFFFFF', '#E4458F', 'baskin robbins', 'Poppins-Bold', '#E4458F', floor=1700)]),
    'dinner': ('Does your state have more Olive Garden or Texas Roadhouse?', [
        side('olive_garden', 'Olive Garden', ['olive_garden'], '#6B7F2A', '#6B7F2A', '#FFFFFF', 'Olive Garden', 'Fraunces', floor=850),
        side('texas_roadhouse', 'Texas Roadhouse', ['texas_roadhouse'], '#A6192E', '#A6192E', '#FFFFFF', 'Texas Roadhouse', 'Poppins-Bold', floor=620)]),
    'dinner2': ('Does your state have more Applebee\'s or Chili\'s?', [
        side('applebees', 'Applebee\'s', ['applebees'], '#4F8A10', '#4F8A10', '#FFFFFF', 'Applebee\'s', 'Poppins-Bold', floor=1200),
        side('chilis', 'Chili\'s', ['chilis'], '#C8102E', '#C8102E', '#FFFFFF', 'chili\'s', 'Poppins-Bold', floor=1000)]),
    'wings': ('Does your state have more Wingstop or Buffalo Wild Wings?', [
        side('wingstop', 'Wingstop', ['wingstop'], '#006938', '#006938', '#FFFFFF', 'WINGSTOP', floor=2000),
        side('buffalo_wild_wings', 'Buffalo Wild Wings', ['buffalo_wild_wings_us'], '#E0A800', '#FFC600', '#111111', 'B-DUBS', floor=1100)]),
    'drivein': ('Does your state have more Sonic or Arby\'s?', [
        side('sonic', 'Sonic', ['sonic_drivein_us'], '#0B5CAB', '#0B5CAB', '#FFFFFF', 'SONIC', floor=2800),
        side('arbys', 'Arby\'s', ['arbys_us'], '#D71920', '#D71920', '#FFFFFF', 'Arby\'s', 'Poppins-Bold', floor=2800)]),
    'bowls': ('Does your state have more Panda Express or Chipotle?', [
        side('panda_express', 'Panda Express', ['panda_express'], '#D02B2E', '#D02B2E', '#FFFFFF', 'PANDA EXPRESS', floor=2000),
        side('chipotle', 'Chipotle', ['chipotle'], '#6B3A1E', '#FFFFFF', '#6B3A1E', 'CHIPOTLE', border='#6B3A1E', floor=3300)]),
    'cheap_groceries': ('Does your state have more Aldi or Trader Joe\'s?', [
        side('aldi', 'Aldi', ['aldi_sud_us'], '#00549F', '#00549F', '#FFFFFF', 'ALDI', floor=2200),
        side('trader_joes', 'Trader Joe\'s', ['trader_joes_us'], '#BA0C2F', '#FFFFFF', '#BA0C2F', 'Trader Joe\'s', 'Fraunces', '#BA0C2F', floor=500, ceiling=750)]),
    'groceries': ('Does your state have more Trader Joe\'s or Whole Foods?', [
        side('trader_joes', 'Trader Joe\'s', ['trader_joes_us'], '#BA0C2F', '#FFFFFF', '#BA0C2F', 'Trader Joe\'s', 'Fraunces', '#BA0C2F', floor=500, ceiling=750),
        side('whole_foods', 'Whole Foods', ['whole_foods'], '#00674B', '#00674B', '#FFFFFF', 'WHOLE FOODS', floor=450, ceiling=620)]),
    'electronics': ('Does your state have more Best Buy or GameStop?', [
        side('best_buy', 'Best Buy', ['best_buy'], '#0046BE', '#FFE000', '#0A0A0A', 'BEST BUY', floor=800),
        side('gamestop', 'GameStop', ['gamestop_us'], '#D0021B', '#111111', '#FFFFFF', 'GameStop', 'Poppins-Bold', floor=1200)]),
    'makeup': ('Does your state have more Ulta or Sephora?', [
        side('ulta', 'Ulta', ['ulta_beauty_us'], '#E8590C', '#E8590C', '#FFFFFF', 'ULTA', floor=1250),
        side('sephora', 'Sephora', ['sephora_us_ca'], '#222222', '#111111', '#FFFFFF', 'SEPHORA', floor=300)]),
    'car_parts': ('Does your state have more AutoZone or O\'Reilly?', [
        side('autozone', 'AutoZone', ['autozone'], '#D52B1E', '#D52B1E', '#FFFFFF', 'AutoZone', 'Poppins-Bold', floor=5800),
        side('oreilly', 'O\'Reilly', ['oreilly_auto'], '#007A3D', '#007A3D', '#FFFFFF', 'O\'Reilly', 'Poppins-Bold', floor=5500)]),
    'truck_stops': ('Does your state have more Love\'s or Pilot Flying J?', [
        side('loves', 'Love\'s', ['loves_us'], '#E0A800', '#FFD100', '#D2232A', 'Love\'s', 'Poppins-Bold', floor=600, fuel=True),
        side('pilot', 'Pilot Flying J', ['pilot_flying_j'], '#C8102E', '#C8102E', '#FFFFFF', 'PILOT', floor=580, fuel=True)]),
    'dollar2': ('Does your state have more Dollar General or Family Dollar?', [
        side('dollar_general', 'Dollar General', ['dollar_general'], '#E0B400', '#FFD400', '#111111', 'DOLLAR GENERAL', floor=18000),
        side('family_dollar', 'Family Dollar', ['family_dollar_us'], '#D8232A', '#D8232A', '#FFFFFF', 'FAMILY DOLLAR', floor=5800)]),
}
# "Which state has the most ...?": one chain, the same source. (question, the thing counted, unit, spiders, colour, floor, fuel)
MOST = {
    'most_waffle_house': ('Which state has the most Waffle Houses?', 'Waffle House', '', ['waffle_house_us'], '#D9A400', 1700, False),
    'most_dairy_queen': ('Which state has the most Dairy Queens?', 'Dairy Queen', '', ['dairy_queen'], '#C8102E', 3500, False),
    'most_costco': ('Which state has the most Costcos?', 'Costco', '', ['costco_ca_gb_us'], '#005DAA', 450, False),
    'most_ihop': ('Which state has the most IHOPs?', 'IHOP', '', ['ihop'], '#00558C', 1400, False),
}

OSM = {   # key: (name, overpass filter, map colour, floor for the US total)
    'lighthouses': ('Lighthouses', 'nwr["man_made"="lighthouse"]', '#1F5FA8', 400),
    'ski_areas': ('Ski areas', 'nwr["landuse"="winter_sports"]', '#7A4FB5', 200),
    'volcanoes': ('Volcanoes', 'node["natural"="volcano"]', '#C0392B', 100),
}
OPEN = {
    'lighthouses_volcanoes': ('Does your state have more lighthouses or volcanoes?', 'lighthouses', 'volcanoes'),
    'lighthouses_ski': ('Does your state have more lighthouses or ski areas?', 'lighthouses', 'ski_areas'),
    'quakes_tornadoes': ('Does your state get more earthquakes or tornadoes?', 'earthquakes', 'tornadoes'),
}


def get(url, data=None, tries=4, timeout=180):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r: return r.read()
        except Exception as e:
            print('  retry', k + 1, url[:90], e, flush=True); time.sleep(5 * (k + 1))
    raise RuntimeError('could not fetch ' + url)


# ------------------------------------------------------------ states
STATES = json.load(open(os.path.join(REPO, 'studio', 'data', 'us_states.json')))['states']
CODES = sorted(STATES)
NEAR = 0.25                                                     # degrees (~25 km): the simplified coast's slack
_POLYS = [(c, np.asarray(p, float)) for c in CODES for p in STATES[c]['polys']]
_BOX = [(c, p, p[:, 0].min(), p[:, 0].max(), p[:, 1].min(), p[:, 1].max()) for c, p in _POLYS]


def state_of(lon, lat, hint=None):
    if lon > 0 and lat > 45: lon -= 360                       # the western Aleutians, as the polygons store them
    for c, p, x0, x1, y0, y1 in _BOX:
        if not (x0 <= lon <= x1 and y0 <= lat <= y1): continue
        x, y = p[:, 0], p[:, 1]; xj, yj = np.roll(x, 1), np.roll(y, 1)
        inside = ((y > lat) != (yj > lat)) & (lon < (xj - x) * (lat - y) / (yj - y + 1e-15) + x)
        if inside.sum() % 2: return c
    h = (hint or '').strip().upper()
    if h in STATES: return h                                    # a pier or an island under the simplification
    best, bd = None, NEAR                                       # else the nearest coastline within NEAR degrees
    for c, p, x0, x1, y0, y1 in _BOX:
        if not (x0 - NEAR <= lon <= x1 + NEAR and y0 - NEAR <= lat <= y1 + NEAR): continue
        a, b = p, np.roll(p, -1, 0); ab = b - a; q = np.array([lon, lat])
        t = np.clip(((q - a) * ab).sum(1) / ((ab * ab).sum(1) + 1e-15), 0, 1)
        dist = np.sqrt((((a + ab * t[:, None]) - q) ** 2).sum(1)).min()
        if dist < bd: best, bd = c, dist
    return best


def count_points(pts):
    c = {s: 0 for s in CODES}; off = 0
    for lon, lat, hint in pts:
        s = state_of(lon, lat, hint)
        if s: c[s] += 1
        else: off += 1
    return c, off


# ------------------------------------------------------------ All The Places
def atp_run():
    d = json.loads(get('https://data.alltheplaces.xyz/runs/latest.json'))
    base = d.get('output_url', '').rsplit('/', 1)[0]
    return d.get('run_id') or base.rsplit('/', 1)[-1], base


SKIP_WORDS = ('gas', 'fuel', 'pharmacy', 'wine', 'liquor', 'optical', 'tire', 'hearing', 'car wash', 'propane')
SKIP_TAGS = {'amenity': ('fuel', 'pharmacy', 'car_wash'), 'shop': ('alcohol', 'wine', 'optician', 'hearing_aids', 'tyres', 'car_repair'),
             'healthcare': ('pharmacy', 'optometrist', 'audiologist')}


def is_store(pr):
    """The store itself, not its gas station, pharmacy, wine shop or tyre centre (warehouse clubs list those apart)."""
    for k, bad in SKIP_TAGS.items():
        if pr.get(k) in bad: return False
    nm = ' '.join(str(pr.get(k) or '') for k in ('name', 'branch', '@spider_category')).lower()
    # whole words: until 2026-12-21 'gas' was looked for inside words, and a branch called Las Vegas was thrown away
    return not any(re.search(r'\b%s\b' % re.escape(w), nm) for w in SKIP_WORDS)


_CACHE = {}


def atp_points(base, spider, fuel=False):
    if spider not in _CACHE: _CACHE[spider] = get('%s/output/%s.geojson' % (base, spider))
    g = json.loads(_CACHE[spider])
    pts = []; seen = set()
    for f in g.get('features', []):
        geo = f.get('geometry') or {}; pr = f.get('properties') or {}
        if geo.get('type') != 'Point': continue
        cc = (pr.get('addr:country') or 'US').upper()
        if cc not in ('US', 'USA'): continue
        if not fuel and not is_store(pr): continue                # a corner shop with pumps is the shop itself
        lon, lat = geo['coordinates'][:2]
        key = (round(float(lon), 4), round(float(lat), 4))
        if key in seen: continue                               # the same store listed twice
        seen.add(key); pts.append((float(lon), float(lat), pr.get('addr:state')))
    return pts


def fetch_brand(mid, run, base):
    q, sides = BRANDS[mid]; counts = {}; meta = {}
    for s in sides:
        pts = None
        for sp in s['spiders']:
            try: pts = atp_points(base, sp, s.get('fuel')); used = sp
            except Exception as e: print('  ', sp, 'failed:', e); pts = None; continue
            if pts: break
            print('  ', sp, 'is empty'); pts = None
        if pts is None: print('SKIP', mid, s['key'], 'no spider output'); return None
        c, off = count_points(pts); tot = sum(c.values()); n_st = sum(1 for v in c.values() if v)
        print('  %s %s: %d stores in %d states (%d outside)' % (mid, s['key'], tot, n_st, off))
        if not s['floor'] <= tot <= s['ceiling']: print('SKIP', mid, s['key'], 'total %d is outside %d-%d' % (tot, s['floor'], s['ceiling'])); return None
        counts[s['key']] = c; meta[s['key']] = dict(spider=used, total=tot, states=n_st)
    return dict(kind='duel', question=q, unit='stores',
                sides=[{k: v for k, v in s.items() if k not in ('spiders', 'floor', 'ceiling', 'fuel')} for s in sides], counts=counts,
                source=ATP + '; All The Places run ' + run + '.', source_short='All The Places (CC0), %s' % run[:10],
                dates={k: '%s (ATP run %s, fetched %s)' % (run[:10], run, TODAY) for k in counts}, atp=meta,
                checked='scripts/fetch_duel_data.py %s: totals over each side\'s floor; counted by the store\'s point in the state polygons.' % TODAY)


def fetch_most(mid, run, base):
    q, name, unit, spiders, col, floor, fuel = MOST[mid]
    pts = next((p for p in (atp_points(base, sp, fuel) for sp in spiders) if p), [])
    c, off = count_points(pts); tot = sum(c.values()); print('  %s: %d in %d states (%d outside)' % (mid, tot, sum(1 for v in c.values() if v), off))
    if tot < floor: print('SKIP', mid, 'total %d under %d' % (tot, floor)); return None
    return dict(kind='most', question=q, subject=name, unit=unit, measure='total', colour=col, counts=c, source=ATP + '; All The Places run ' + run + '.',
                source_short='All The Places (CC0), %s' % run[:10], dates={'all': '%s (ATP run %s, fetched %s)' % (run[:10], run, TODAY)},
                checked='scripts/fetch_duel_data.py %s: total over the floor; counted by the store\'s point in the state polygons.' % TODAY)


def fetch_natural(mid):
    """Which state has the most tornadoes / earthquakes, over the same ten years as the quakes_tornadoes duel."""
    if mid == 'most_tornadoes':
        c, span, u = tornadoes(); q, name, col, src, short = 'Which state gets the most tornadoes?', 'tornadoes', '#4A6FA5', 'NOAA SPC tornado database (%s), %s' % (u.rsplit('/', 1)[-1], span), 'NOAA SPC, tornadoes %s' % span
    else:
        pts, span = quakes(); c, _ = count_points(pts); q, name, col, src, short = 'Which state gets the most earthquakes?', 'earthquakes', '#8E5A2B', 'USGS ComCat, M2.5+, %s' % span, 'USGS, M2.5+ earthquakes %s' % span
    print('  %s: %d' % (mid, sum(c.values())))
    if sum(c.values()) < 3000: print('SKIP', mid); return None
    return dict(kind='most', question=q, subject=name, unit='', measure='total', colour=col, counts=c, source=src + '.', source_short=short,
                dates={'all': '%s, fetched %s' % (span, TODAY)}, checked='scripts/fetch_duel_data.py %s: total over the floor.' % TODAY)


def north_pole():
    """The north magnetic pole, a position a year since 1590 (NOAA NCEI's model track), for the `track` style."""
    rows = []
    for l in get('https://www.ngdc.noaa.gov/geomag/data/poles/NP.xy').decode().splitlines():
        v = l.split()
        if len(v) == 3: rows.append((int(float(v[2])), round(float(v[1]), 3), round((float(v[0]) + 180) % 360 - 180, 3)))
    rows = [r for r in rows if r[0] <= datetime.date.today().year]                  # nothing forecast
    if len(rows) < 400 or rows[0][0] != 1590 or not all(60 < r[1] < 90 for r in rows): print('SKIP north_pole: not the file we know'); return
    with open(os.path.join(REPO, 'studio', 'data', 'north_pole.json'), 'w') as fh:
        json.dump(dict(source='NOAA NCEI, Wandering of the Geomagnetic Poles: modelled north dip pole (gufm1 to 1890, then IGRF), NP.xy',
                       url='https://www.ngdc.noaa.gov/geomag/data/poles/NP.xy', fetched=TODAY, columns=['year', 'lat', 'lon'], rows=rows), fh)
    print('wrote north_pole', len(rows))


# ------------------------------------------------------------ open data
def osm_points(flt):
    q = '[out:json][timeout:600];area["ISO3166-1"="US"][admin_level=2]->.us;(%s(area.us););out center;' % flt
    d = None
    for url in ('https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter', 'https://overpass.private.coffee/api/interpreter'):
        try: d = json.loads(get(url, data=urllib.parse.urlencode({'data': q}).encode(), tries=2, timeout=900)); break
        except Exception as e: print('  overpass', url, e)
    if d is None: raise RuntimeError('every Overpass server failed')
    pts = []
    for e in d.get('elements', []):
        lat = e.get('lat') or (e.get('center') or {}).get('lat'); lon = e.get('lon') or (e.get('center') or {}).get('lon')
        if lat is not None: pts.append((float(lon), float(lat), (e.get('tags') or {}).get('addr:state')))
    return pts


def quakes():
    y1 = datetime.date.today().year - 1; pts = []
    for y in range(y1 - 9, y1 + 1):
        for a, b in (('01-01', '07-01'), ('07-01', '12-31T23:59:59')):
            u = ('https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&minmagnitude=2.5&eventtype=earthquake'
                 '&starttime=%d-%s&endtime=%d-%s&minlatitude=17&maxlatitude=72&minlongitude=-180&maxlongitude=-64' % (y, a, y, b))
            g = json.loads(get(u))
            pts += [(f['geometry']['coordinates'][0], f['geometry']['coordinates'][1], None) for f in g['features']]
    return pts, '%d-%d' % (y1 - 9, y1)


def tornadoes():
    # the SPC file is named by its last year: try this year back
    y = datetime.date.today().year
    for last in range(y, y - 4, -1):
        u = 'https://www.spc.noaa.gov/wcm/data/1950-%d_actual_tornadoes.csv' % last
        try: raw = get(u, tries=1).decode('utf-8', 'replace'); break
        except Exception: continue
    else: raise RuntimeError('no SPC tornado file')
    rows = list(csv.DictReader(io.StringIO(raw)))
    c = {s: 0 for s in CODES}; yrs = range(last - 9, last + 1)
    for r in rows:
        try: yr = int(r['yr'])
        except (KeyError, ValueError): continue
        if yr in yrs and r.get('st') in c and r.get('sg', '1') in ('1', '-9'): c[r['st']] += 1    # one row per tornado
    return c, '%d-%d' % (last - 9, last), u


def fetch_open(mid):
    q, a, b = OPEN[mid]; counts = {}; sides = []; srcs = []; dates = {}
    for key in (a, b):
        if key in OSM:
            name, flt, col, floor = OSM[key]; c, off = count_points(osm_points(flt))
            srcs.append('%s: OpenStreetMap (%s), via Overpass' % (name, flt)); dates[key] = 'OpenStreetMap, fetched %s' % TODAY
            short = '© OpenStreetMap contributors (ODbL), %s' % TODAY
        elif key == 'earthquakes':
            pts, span = quakes(); c, off = count_points(pts); name, col, floor = 'Earthquakes', '#8E5A2B', 3000
            srcs.append('Earthquakes: USGS ComCat, M2.5+, %s' % span); dates[key] = 'USGS, %s, fetched %s' % (span, TODAY)
        else:
            c, span, u = tornadoes(); name, col, floor = 'Tornadoes', '#4A6FA5', 5000
            srcs.append('Tornadoes: NOAA SPC tornado database (%s), %s' % (u.rsplit('/', 1)[-1], span)); dates[key] = 'NOAA SPC, %s, fetched %s' % (span, TODAY)
        tot = sum(c.values()); print('  %s %s: %d' % (mid, key, tot))
        if tot < floor: print('SKIP', mid, key, 'total %d under %d' % (tot, floor)); return None
        counts[key] = c; sides.append(dict(key=key, name=name.lower(), map=col, badge=dict(bg=col, fg='#FFFFFF', text=name.lower(), font='Montserrat-ExtraBold')))
    short = '; '.join(s.split(':')[0] + ': ' + ('OpenStreetMap (ODbL)' if 'OpenStreetMap' in s else 'USGS' if 'USGS' in s else 'NOAA SPC') for s in srcs) + ', ' + TODAY[:4]
    return dict(kind='duel', question=q, unit='', plural=True, sides=sides, counts=counts, source='. '.join(srcs) + '.', source_short=short, dates=dates,
                checked='scripts/fetch_duel_data.py %s: totals over each side\'s floor.' % TODAY)


def main(which):
    os.makedirs(OUT, exist_ok=True); done = []
    run = base = None
    for mid in which:
        try:
            if mid in BRANDS or mid in MOST:
                if run is None: run, base = atp_run(); print('ATP run', run)
                d = (fetch_brand if mid in BRANDS else fetch_most)(mid, run, base)
            elif mid in ('most_tornadoes', 'most_quakes'): d = fetch_natural(mid)
            elif mid == 'north_pole': north_pole(); continue
            elif mid in OPEN: d = fetch_open(mid)
            else: print('unknown matchup', mid); continue
        except Exception as e:
            print('SKIP', mid, 'failed:', e); continue
        if d is None: continue
        d['id'] = mid; d['fetched'] = TODAY
        json.dump(d, open(os.path.join(OUT, mid + '.json'), 'w'), indent=1); done.append(mid); print('wrote', mid)
    print('done:', done)


if __name__ == '__main__':
    main(sys.argv[1:] or list(BRANDS) + list(MOST) + list(OPEN) + ['most_tornadoes', 'most_quakes', 'north_pole'])
