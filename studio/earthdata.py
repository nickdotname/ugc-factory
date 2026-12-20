"""Open data about the planet for the earth-data account: satellites, flights, earthquakes.

    python studio/earthdata.py fetch     (GitHub Actions, daily: download the newest data, upload it)
    python studio/earthdata.py pull      (download the newest data into studio/earthdata/cache)

  satellites  every active satellite's orbit (two-line elements) from CelesTrak, propagated with SGP4
  flights     every airliner in the air right now (ADSB.lol, open data under the ODbL), asked for by aircraft type
              (A320s, 737s, 787s, regional jets, turboprops...); if it is down, yesterday's copy stays.
              (Not OpenSky or ADS-B Exchange: their live data is for non-commercial use only.)
  quakes      every earthquake of magnitude 2.5+ in the last 30 days (USGS)
  fires       every active-fire detection of the last 24 hours (NASA FIRMS, MODIS; public domain, NASA open data)
  aurora      the aurora forecast for the next half hour, a chance for every degree of the planet (NOAA SWPC
              OVATION; US government work, public domain), with the planetary Kp index when it answers
  fireballs   every fireball US Government sensors have reported since 1988 (NASA/JPL CNEOS; public domain)
  storms      the track of every tropical cyclone of the last two years (NOAA NCEI IBTrACS v4; US government
              work, free to use; the newest tracks are provisional)
The four above are kept in our own small shape (see fires(), aurora(), fireballs(), storms()): what the videos
draw and nothing else. A real copy of each (taken 2026-12-19) is in studio/earthdata/sample/ so the renderer and
the tests run with no network (CQ_EARTH_SAMPLE=1); the nightly job never draws a sample.
The newest copy of each lives as an asset of the GitHub release "earth-data" (replaced every day) and
studio/earthdata/latest.json says when each was taken and how many records it has. Coastlines and land are
Natural Earth (public domain), kept in this folder.
  maps        NASA's Blue Marble (day, topography and bathymetry) and Black Marble 2016 (night lights), public domain,
              fetched once and kept in the same release as map_day.jpg / map_night.jpg; the renderer's "marble" look
              lays the real sun's day and night over them. Never fetched again once they are there.
"""
import calendar, csv, gzip, io, json, os, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__)); DIR = os.path.join(HERE, 'earthdata'); CACHE = os.path.join(DIR, 'cache')
LATEST = os.path.join(DIR, 'latest.json'); REPO = os.environ.get('GITHUB_REPOSITORY', 'nickdotname/ugc-factory'); RELEASE = 'earth-data'
UA = {'User-Agent': 'CloseQuartersEarthData/1.0 (https://closequarters.vip; contact via the site)'}
SOURCES = {
    'tle.txt': ['https://celestrak.org/NORAD/elements/gp.php?GROUP=active&FORMAT=tle'],
    'quakes.json': ['https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_month.geojson'],
    'flights.json': ['adsb.lol'],
    'fires.json': ['https://firms.modaps.eosdis.nasa.gov/data/active_fire/modis-c6.1/csv/MODIS_C6_1_Global_24h.csv',
                   'https://firms.modaps.eosdis.nasa.gov/data/active_fire/suomi-npp-viirs-c2/csv/SUOMI_VIIRS_C2_Global_24h.csv'],
    'aurora.json': ['https://services.swpc.noaa.gov/json/ovation_aurora_latest.json'],
    'fireballs.json': ['https://ssd-api.jpl.nasa.gov/fireball.api?req-loc=true', 'https://ssd-api.jpl.nasa.gov/fireball.api'],
    'storms.json': ['https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/v04r01/access/csv/ibtracs.last3years.list.v04r01.csv',
                    'https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/v04r00/access/csv/ibtracs.last3years.list.v04r00.csv'],
}
KP = 'https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json'
SAMPLE = os.path.join(DIR, 'sample')
EXTRA = ('fires.json', 'aurora.json', 'fireballs.json', 'storms.json')        # the files with a real copy in SAMPLE
STORM_DAYS = 800                                                              # how far back storms.json keeps tracks
# Aircraft types, grouped as the videos name them. Every type here is asked for once a day.
FAMILIES = [('Airbus A320 family', 'A318 A319 A320 A321 A19N A20N A21N'), ('Boeing 737', 'B732 B733 B734 B735 B736 B737 B738 B739 B37M B38M B39M B3XM'),
            ('Boeing 777', 'B772 B773 B77L B77W B778 B779'), ('Boeing 787', 'B788 B789 B78X'), ('Airbus A350', 'A359 A35K'),
            ('Airbus A330', 'A332 A333 A338 A339'), ('Boeing 747', 'B744 B748 B74S'), ('Airbus A380', 'A388'),
            ('Boeing 757 & 767', 'B752 B753 B762 B763 B764'), ('regional jets', 'E170 E175 E75L E75S E190 E195 E290 E295 CRJ2 CRJ7 CRJ9 CRJX BCS1 BCS3'),
            ('turboprops', 'AT43 AT45 AT72 AT75 AT76 DH8A DH8B DH8C DH8D')]
ADSB = 'https://api.adsb.lol/v2/type/%s'
# Pictures of the planet (NASA Earth Observatory, public domain). First URL that answers with a real JPEG wins.
NASA = 'https://assets.science.nasa.gov/content/dam/science/esd/eo/images/'
MAPS = {
    'map_day.jpg': [NASA + 'bmng/bmng-topography-bathymetry/october/world.topo.bathy.200410.3x5400x2700.jpg',
                    NASA + 'bmng/bmng-topography-bathymetry/july/world.topo.bathy.200407.3x5400x2700.jpg'],
    'map_night.jpg': [NASA + 'imagerecords/144000/144898/BlackMarble_2016_3km.jpg',
                      NASA + 'imagerecords/144000/144898/BlackMarble_2016_01deg.jpg'],
}


def adsb():
    """Every airliner ADSB.lol hears, one aircraft type at a time (its public API has no single worldwide query)."""
    seen = {}
    for fam, types in FAMILIES:
        for t in types.split():
            try: j = json.loads(get(ADSB % t, tries=4))
            except Exception as exc: print('  adsb.lol %s: %s' % (t, exc)); continue
            for a in j.get('ac') or []:
                if a.get('lat') is None or a.get('alt_baro') in (None, 'ground'): continue
                seen[a.get('hex')] = dict(lat=round(a['lat'], 4), lon=round(a['lon'], 4), alt_ft=a.get('alt_geom') or a.get('alt_baro'),
                                          kt=a.get('gs'), track=a.get('track'), type=t, family=fam, reg=a.get('r') or '')
            time.sleep(3)                                                     # it rate-limits at about one request every two seconds
    return json.dumps(dict(time=int(time.time()), source='ADSB.lol (ODbL 1.0)', ac=list(seen.values()))).encode()


def _unix(date, hhmm='0000'):
    """UTC seconds of '2026-12-19' + '0935' (or '2026-12-19 09:35:00' alone)."""
    date = date.strip()
    if ' ' in date: date, clock = date.split(' ', 1); hhmm = clock.replace(':', '')[:4]
    y, m, d = (int(x) for x in date.split('-')); hhmm = str(hhmm).strip().zfill(4)
    return calendar.timegm((y, m, d, int(hhmm[:2]), int(hhmm[2:4]), 0))


def _num(v):
    try: return float(v)
    except (TypeError, ValueError): return None


def fires(raw, url=''):
    """NASA FIRMS's active-fire CSV (one row a detection: latitude, longitude, acq_date, acq_time, frp, confidence,
    daynight) -> {instrument, first, last, fires: [[lat, lon, unix, frp MW, confidence 0-100, day 1/0]]}.
    VIIRS files say confidence as l / n / h: kept as 20 / 60 / 90."""
    rows = []
    for r in csv.DictReader(io.StringIO(raw.decode('utf-8', 'ignore'))):
        try: la, lo, t = float(r['latitude']), float(r['longitude']), _unix(r['acq_date'], r['acq_time'])
        except (KeyError, ValueError, TypeError): continue
        c = (r.get('confidence') or '').strip().lower(); conf = {'l': 20, 'low': 20, 'n': 60, 'nominal': 60, 'h': 90, 'high': 90}.get(c, _num(c))
        rows.append([round(la, 3), round(lo, 3), t, _num(r.get('frp')) or 0, int(conf) if conf is not None else -1, 1 if (r.get('daynight') or 'D').strip().upper().startswith('D') else 0])
    rows.sort(key=lambda x: x[2])
    return dict(time=int(time.time()), source='NASA FIRMS', instrument='VIIRS' if 'viirs' in url.lower() else 'MODIS', url=url,
                first=rows[0][2] if rows else None, last=rows[-1][2] if rows else None, fires=rows)


def aurora(raw, url=''):
    """NOAA SWPC's OVATION forecast ({'Observation Time', 'Forecast Time', 'coordinates': [[lon 0-359, lat -90..90,
    chance 0-100], ...]}) -> {observed, forecast, grid[lat + 90][lon]}, plus the newest planetary Kp when it answers."""
    j = json.loads(raw); grid = [[0] * 360 for _ in range(181)]; n = 0
    for lon, lat, v in j['coordinates']:
        lon, lat = int(round(lon)) % 360, int(round(lat))
        if -90 <= lat <= 90: grid[lat + 90][lon] = int(round(v)); n += 1
    out = dict(time=int(time.time()), source='NOAA SWPC OVATION', url=url, observed=j.get('Observation Time'), forecast=j.get('Forecast Time'), cells=n, grid=grid, kp=None)
    try: out['kp'] = kp(get(KP, tries=1))
    except Exception as exc: print('  Kp: %s' % exc)
    return out


def kp(raw):
    """The newest planetary K index from SWPC's table: {time: 'YYYY-MM-DD HH:MM:SS', kp: 2.67}, or None. The table has
    come both as rows under a header row and as objects; either is read."""
    j = json.loads(raw); rows = []
    for r in j if isinstance(j, list) else []:
        if isinstance(r, dict): t, v = r.get('time_tag'), _num(r.get('Kp', r.get('kp_index', r.get('kp'))))
        elif isinstance(r, list) and len(r) > 1: t, v = r[0], _num(r[1])
        else: continue
        if t and v is not None and 0 <= v <= 9: rows.append((str(t)[:19].replace('T', ' '), v))
    return dict(time=max(rows)[0], kp=max(rows)[1]) if rows else None


def fireballs(raw, url=''):
    """NASA/JPL CNEOS's fireball API ({'fields': [...], 'data': [[...], ...]}) -> {balls: [[unix, lat, lon, impact
    energy kt, radiated energy 1e10 J, height km, speed km/s]]}; only the ones with a reported place."""
    j = json.loads(raw); f = {k: i for i, k in enumerate(j['fields'])}; rows = []
    for r in j.get('data') or []:
        la, lo, kt = _num(r[f['lat']]), _num(r[f['lon']]), _num(r[f['impact-e']])
        if la is None or lo is None or kt is None: continue
        la = -la if r[f['lat-dir']] == 'S' else la; lo = -lo if r[f['lon-dir']] == 'W' else lo
        rows.append([_unix(r[f['date']]), la, lo, kt, _num(r[f['energy']]), _num(r[f['alt']]) if 'alt' in f else None, _num(r[f['vel']]) if 'vel' in f else None])
    rows.sort()
    return dict(time=int(time.time()), source='NASA/JPL CNEOS', url=url, balls=rows)


def storms(raw, url=''):
    """NOAA's IBTrACS list CSV (a row every 3 hours of every storm; the second line is units) -> {storms: [{sid, name,
    season, basin, pts: [[unix, lat, lon, 1-minute wind in knots from the US agencies or None]]}]}, the storms whose
    last point is within STORM_DAYS of the newest one."""
    rd = csv.reader(io.StringIO(raw.decode('utf-8', 'ignore'))); head = [h.strip() for h in next(rd)]; f = {k: i for i, k in enumerate(head)}
    by = {}
    for r in rd:
        try: t, la, lo = _unix(r[f['ISO_TIME']]), float(r[f['LAT']]), float(r[f['LON']])
        except (ValueError, IndexError): continue                               # the units line, a short line
        s = by.setdefault(r[f['SID']], dict(sid=r[f['SID']], name=r[f['NAME']].strip(), season=r[f['SEASON']].strip(), basin=r[f['BASIN']].strip(), pts=[]))
        w = _num(r[f['USA_WIND']]) if 'USA_WIND' in f else None
        s['pts'].append([t, round(la, 2), round(lo, 2), int(w) if w is not None and w >= 0 else None])
    out = [s for s in by.values() if len(s['pts']) >= 2]
    for s in out: s['pts'].sort()
    newest = max([s['pts'][-1][0] for s in out] or [0])
    out = sorted((s for s in out if s['pts'][-1][0] >= newest - STORM_DAYS * 86400), key=lambda s: s['pts'][0][0])
    return dict(time=int(time.time()), source='NOAA NCEI IBTrACS v4', url=url, newest=newest, storms=out)


SHAPE = {'fires.json': fires, 'aurora.json': aurora, 'fireballs.json': fireballs, 'storms.json': storms}


def get(url, tries=3):
    for k in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
        except Exception as exc:
            if k == tries - 1: raise
            print('  retry', url, exc); time.sleep(20 * (k + 1))


def count(name, raw):
    if name == 'tle.txt': return sum(1 for l in raw.decode(errors='ignore').splitlines() if l.startswith('1 '))
    j = json.loads(raw)
    if name == 'quakes.json': return len(j.get('features', []))
    if name == 'fires.json': return len(j.get('fires') or [])
    if name == 'aurora.json': return int(j.get('cells') or 0) if sum(map(max, j.get('grid') or [[0]])) else 0   # an all-zero map is no map
    if name == 'fireballs.json': return len(j.get('balls') or [])
    if name == 'storms.json': return len(j.get('storms') or [])
    return len(j.get('ac') or [])


def fetch():
    latest = json.load(open(LATEST)) if os.path.exists(LATEST) else {}
    os.makedirs(CACHE, exist_ok=True); got = []
    for name, urls in SOURCES.items():
        for url in urls:
            try:
                raw = adsb() if url == 'adsb.lol' else get(url)
                if name in SHAPE: raw = json.dumps(SHAPE[name](raw, url), separators=(',', ':')).encode()
                n = count(name, raw)
            except Exception as exc: print('  %s from %s failed: %s' % (name, url, exc)); continue
            if n < 10: print('  %s from %s: only %d records' % (name, url, n)); continue
            open(os.path.join(CACHE, name), 'wb').write(raw); got.append(name)
            latest[name] = dict(source=url, taken=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), records=n)
            print('%s: %d records from %s' % (name, n, url)); break
    try:
        have = {a['name'] for a in json.loads(subprocess.run(['gh', 'api', 'repos/%s/releases/tags/%s' % (REPO, RELEASE)], capture_output=True, text=True, check=True).stdout).get('assets', [])}
    except (subprocess.CalledProcessError, ValueError): have = set()
    got += maps(have)
    if got:
        if subprocess.run(['gh', 'release', 'view', RELEASE, '-R', REPO], capture_output=True).returncode:
            subprocess.run(['gh', 'release', 'create', RELEASE, '-R', REPO, '--title', 'Earth data (newest)', '--notes',
                            'Satellites (CelesTrak), airliners (ADSB.lol, ODbL 1.0), earthquakes (USGS), fires (NASA FIRMS), aurora (NOAA SWPC), fireballs (NASA/JPL CNEOS), storms (NOAA IBTrACS). Replaced daily; see studio/earthdata/latest.json.'], check=True)
        subprocess.run(['gh', 'release', 'upload', RELEASE, '-R', REPO, '--clobber'] + [os.path.join(CACHE, n) for n in got], check=True)
    json.dump(latest, open(LATEST, 'w'), indent=1)


def maps(have):
    """The two NASA maps, fetched once: only the ones the release does not have yet. Returns the files got."""
    got = []
    for name, urls in MAPS.items():
        if name in have: continue
        for url in urls:
            try: raw = get(url, tries=2)
            except Exception as exc: print('  %s from %s failed: %s' % (name, url, exc)); continue
            if len(raw) < 300000 or raw[:3] != b'\xff\xd8\xff': print('  %s from %s: not a map (%d bytes)' % (name, url, len(raw))); continue
            open(os.path.join(CACHE, name), 'wb').write(raw); got.append(name); print('%s: %d bytes from %s' % (name, len(raw), url)); break
    return got


def sample(name):
    """The real copy of one of EXTRA kept in the repo (gzip), unpacked into the cache as sample-<name>; its path, or
    None. For contact sheets and tests with no network: the nightly job only draws what the release holds."""
    src = os.path.join(SAMPLE, name + '.gz'); out = os.path.join(CACHE, 'sample-' + name)
    if not os.path.exists(src): return None
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(src):
        os.makedirs(CACHE, exist_ok=True)
        with gzip.open(src, 'rb') as fh, open(out, 'wb') as to: to.write(fh.read())
    return out


def pull():
    os.makedirs(CACHE, exist_ok=True)
    rel = json.loads(subprocess.run(['gh', 'api', 'repos/%s/releases/tags/%s' % (REPO, RELEASE)], capture_output=True, text=True, check=True).stdout)
    for a in rel.get('assets', []):
        out = os.path.join(CACHE, a['name'])
        fresh = a['name'] in MAPS or time.time() - os.path.getmtime(out) < 6 * 3600 if os.path.exists(out) else False   # the maps never change
        if os.path.exists(out) and os.path.getsize(out) == a['size'] and fresh: continue
        with open(out, 'wb') as fh:
            fh.write(subprocess.run(['gh', 'api', '-H', 'Accept: application/octet-stream', 'repos/%s/releases/assets/%d' % (REPO, a['id'])], capture_output=True, check=True).stdout)
    return {n: os.path.join(CACHE, n) for n in list(SOURCES) + list(MAPS) if os.path.exists(os.path.join(CACHE, n))}


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'fetch': fetch()
    elif cmd == 'pull': print(pull())
    else: sys.exit(__doc__)
