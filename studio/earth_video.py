#!/usr/bin/env python3
"""The earth-data account: the real planet, live, moving to a Close Quarters song.

    python studio/earth_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)

The nightly job's renderer for the "earth" style (studio/nightly.py). Everything drawn is real and recent, taken
that morning by studio/earthdata.py:
  satellites  every active satellite (CelesTrak orbits, propagated with SGP4) from the moment they were taken,
              time running faster on every kick; each snare lights up one constellation and says how many it has
  flights     every airliner in the air at that moment (ADSB.lol open data), flown on along its heading for about
              twenty minutes. The camera dives onto one of the busiest of 30 hubs (earthdata/cities.json; the knob
              `place`, not one dived to in the last 3 nights) and the opening line counts the planes within 200 km of
              it ("70 planes over Miami, tracked 27 Nov, 15:44 UTC"); each snare lights up one kind of plane among them
  quakes      every earthquake of magnitude 2.5+ in the last 30 days (USGS). The month is replayed with its clock
              bent so that the largest quakes land on the kicks; the date on screen is always the real one. A short
              cut (under 10 s) replays only the 24 hours up to the feed's time when they hold 5+ quakes
  iss         the ISS over one of the 30 cities: SGP4 on its CelesTrak elements finds every pass within 500 km of
              one in the 24 hours up to the data (so it is always in the past), the camera dives to the city and the
              ground track is drawn with the pass's UTC time, how far and how high, and whether it could be seen
              (the ISS in sunlight while the city's sun is 6+ degrees down). The city is the knob `place`.
  fires, aurora, fireballs, storms, daylight   studio/earth_scenes.py (2026-12-19): NASA FIRMS fire detections, NOAA's
              aurora forecast, NASA/JPL's fireball reports, NOAA's tropical storm tracks, and the length of the day
              in cities from north to south. Satellites can be about one constellation (knob `group`), quakes about
              the 1,000 km round one city or only M4.5+ (knobs `region`, `floor`).
The globe is drawn from Natural Earth outlines, lit by the real sun at the moment shown (the night side is dark).
Knobs: scene, palette, spin, hook, place, group, region, floor, pole, span, basin (studio/knobs.py learns which get watched).
"""
import datetime as dt, json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
import earthdata
import earth_scenes as X

W, H, FPS = 1080, 1920, 30
CX, CY = W / 2, 862.0                     # the globe sits between the opening line and the numbers
R0 = 455.0                                # its radius: 910 px across of a 1080 px frame
# Instagram covers the top 250 px, the bottom 420 px and the right 150 px: every word stays between these lines
SAFE_TOP, SAFE_BOTTOM = 280, H - 420
TX = 495                                  # text is centred a little left of the middle, clear of the buttons on the right
DATA = earthdata.DIR
TW, TH = 4096, 2048
# ocean, land, coast, grid, atmosphere, then the colours of the things drawn (five)
PALETTES = {
    'night': dict(ocean=(6, 12, 28), land=(28, 40, 56), coast=(90, 150, 190), grid=(16, 26, 46), atmo=(70, 140, 255), bg=(2, 3, 8),
                  ink=[(120, 230, 255), (255, 200, 90), (255, 110, 170), (150, 255, 160), (235, 235, 255)], text=(235, 240, 255)),
    'blueprint': dict(ocean=(18, 52, 110), land=(30, 74, 140), coast=(200, 225, 255), grid=(34, 72, 136), atmo=(150, 200, 255), bg=(10, 28, 64),
                      ink=[(255, 255, 255), (255, 220, 120), (140, 240, 255), (255, 160, 160), (200, 255, 200)], text=(240, 246, 255)),
    'ember': dict(ocean=(8, 5, 4), land=(40, 22, 14), coast=(200, 110, 50), grid=(24, 14, 10), atmo=(255, 120, 40), bg=(4, 2, 2),
                  ink=[(255, 170, 60), (255, 240, 170), (255, 90, 50), (255, 210, 110), (255, 255, 230)], text=(255, 236, 214)),
    'marble': dict(ocean=(6, 12, 28), land=(28, 40, 56), coast=(90, 150, 190), grid=(16, 26, 46), atmo=(90, 160, 255), bg=(1, 2, 6),
                   ink=[(120, 235, 255), (255, 214, 110), (255, 96, 150), (150, 255, 160), (240, 240, 255)], text=(240, 244, 255)),
    'paper': dict(ocean=(236, 230, 216), land=(206, 196, 176), coast=(80, 70, 60), grid=(222, 214, 198), atmo=(200, 180, 150), bg=(244, 239, 228),
                  ink=[(20, 20, 30), (200, 50, 40), (30, 90, 200), (20, 130, 90), (120, 60, 160)], text=(28, 26, 24)),
}
CITY_KM = 200.0                           # "N planes over <city>": every plane within this of the city centre, along the ground
DAY_SECS, SHORT_SECS = 86400, 10.0       # a quakes video this short (a 6-9 s cut) shows the last day of the feed, not the month
REGION_KM = 2000.0                        # ... or, with no busy hub, over a whole region (18 degrees round its middle)
EXTRA = {'fires': 'fires.json', 'aurora': 'aurora.json', 'fireballs': 'fireballs.json', 'storms': 'storms.json'}   # earth_scenes.py: scene -> its file
SCENE_ODDS = {'flights': 0, 'quakes': 3, 'satellites': 3, 'iss': 1, 'fires': 2, 'aurora': 2, 'fireballs': 2, 'storms': 2, 'daylight': 2}   # flights 0: retired 2026-12-20 (nightly.yaml), never drawn by chance; CQ_KNOBS can still force it
FOCUS = {'starlink': (0, 'Starlink'), 'oneweb': (1, 'OneWeb'), 'nav': (2, 'navigation'), 'geo': (3, 'geostationary')}   # satellites about one group: its index in GROUPS, its name
QUAKE_KM = 1000.0                         # a quakes video about one city: every quake within this of it
# Cities a quakes video can be about (Natural Earth positions, studio/earthdata/places.json) and the magnitude counted
# there: 2.5 where the USGS network itself listens, 4.5 elsewhere (its catalogue is complete worldwide only from there).
QUAKE_CITIES = [('Tokyo', 4.5), ('Los Angeles', 2.5), ('Anchorage', 2.5), ('Honolulu', 2.5), ('San Juan', 2.5), ('Jakarta', 4.5), ('Manila', 4.5), ('Taipei', 4.5),
                ('Athens', 4.5), ('Istanbul', 4.5), ('Santiago', 4.5), ('Lima', 4.5), ('Mexico City', 4.5), ('Wellington', 4.5), ('Kathmandu', 4.5), ('Tehran', 4.5), ('Port Moresby', 4.5)]
QUAKE_MIN = 8                             # ... when it has had at least this many
GROUPS = [('STARLINK', 'Starlink'), ('ONEWEB', 'OneWeb'), ('NAV', 'navigation (GPS & co.)'), ('GEO', 'geostationary'), ('OTHER', 'science, weather & the rest')]


def font(size, mono=False):
    for p in ((os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf'),) if mono else ()) + (
            os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'), os.path.join(REPO, 'fonts', 'Poppins-Bold.ttf')):
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def thin(frames, n, gap):
    out = []
    for f, st in sorted(frames, key=lambda h: -h[1]):
        if 0 < f < n and all(abs(f - g) >= gap for g, _ in out): out.append((f, st))
    return sorted(f for f, _ in out)


def unit(lat, lon):
    la, lo = np.radians(lat), np.radians(lon)
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1)


def sun_dir(when):
    """Where the sun is overhead (to a fraction of a degree), as a unit vector in Earth's frame."""
    doy = when.timetuple().tm_yday + (when.hour + when.minute / 60) / 24
    dec = -23.44 * math.cos(2 * math.pi / 365 * (doy + 10))
    lon = -15 * (when.hour + when.minute / 60 + when.second / 3600 - 12)
    return unit(dec, lon)


def gmst(when):
    jd = (when - dt.datetime(2000, 1, 1, 12, tzinfo=dt.timezone.utc)).total_seconds() / 86400
    return math.radians((280.46061837 + 360.98564736629 * jd) % 360)


def texture(pal, TW=TW, TH=TH):
    """The planet flattened (equirectangular): land, ocean, a 30-degree grid and the coastlines, sampled per frame."""
    tex = np.zeros((TH, TW, 3), np.uint8); tex[:] = pal['ocean']
    px = lambda c: np.round(np.stack([(c[:, 0] + 180) / 360 * TW, (90 - c[:, 1]) / 180 * TH], -1) * 4).astype(np.int32)
    for lat in range(-60, 61, 30): cv2.line(tex, (0, int((90 - lat) / 180 * TH)), (TW, int((90 - lat) / 180 * TH)), pal['grid'], 3)
    for lon in range(-180, 180, 30): cv2.line(tex, (int((lon + 180) / 360 * TW), 0), (int((lon + 180) / 360 * TW), TH), pal['grid'], 3)
    for f in json.load(open(os.path.join(DATA, '110m_land.geojson')))['features']:
        g = f['geometry']
        for poly in (g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]):
            cv2.fillPoly(tex, [px(np.array(poly[0]))], pal['land'], cv2.LINE_AA, 2)
            for hole in poly[1:]: cv2.fillPoly(tex, [px(np.array(hole))], pal['ocean'], cv2.LINE_AA, 2)
    for f in json.load(open(os.path.join(DATA, '50m_coastline.geojson')))['features']:
        g = f['geometry']
        for line in (g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]):
            cv2.polylines(tex, [px(np.array(line))], False, pal['coast'], 3, cv2.LINE_AA, 2)
    return tex


def nasa_map(path, tw, th, night=False):
    """One of NASA's equirectangular maps (180 W at the left edge, 90 N at the top, as ours), at the size wanted."""
    im = cv2.imread(path, cv2.IMREAD_REDUCED_COLOR_2 if os.path.getsize(path) > 12e6 else cv2.IMREAD_COLOR)
    if im is None or abs(im.shape[1] / im.shape[0] - 2) > 0.02: return None
    im = cv2.cvtColor(cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
    if night:                                                                 # lights brighter and warmer, the dark parts darker
        f = im.astype(np.float32) / 255; f = np.clip((f - 0.03) / 0.97, 0, 1) ** 1.25
        im = (np.clip(f * np.array([1.25, 1.05, 0.8], np.float32) * 1.15, 0, 1) * 255).astype(np.uint8)
    return im


def cities():
    """The 30 big hubs (studio/earthdata/cities.json): [(name, lat, lon)]."""
    try: return [(c['name'], float(c['lat']), float(c['lon'])) for c in json.load(open(os.path.join(DATA, 'cities.json')))['cities']]
    except (OSError, KeyError, ValueError): return []


def recent_places(days=3, path=None):
    """The places this account's earth videos were about in the last few nights (recipes.json, read only): a city is
    not dived to again until the others have had their turn (nightly's fresh-subject rule keys on `scene`, not `place`)."""
    path = path or os.path.join(REPO, 'campaigns', 'earth_data', 'recipes.json')
    since = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    try: rows = json.load(open(path)).get('nightly') or []
    except (OSError, ValueError): return set()
    return {(e.get('knobs') or {}).get('place') for e in rows if e.get('style') == 'earth' and (e.get('date') or '') >= since} - {None}


def within(lat, lon, la, lo, km):
    """Which of the points (lat, lon arrays) lie within km of (la, lo), along the ground."""
    return unit(np.asarray(lat, float), np.asarray(lon, float)) @ unit(np.array(la), np.array(lo)) > math.cos(km / 6371.0)


def iss_sat(path):
    """The ISS (NORAD 25544) from the CelesTrak file, and its elements' epoch; (None, None) if it is not in it."""
    from sgp4.api import Satrec
    lines = [l.rstrip() for l in open(path, errors='ignore')]
    for k in range(len(lines) - 1):
        if lines[k].startswith('1 25544') and lines[k + 1].startswith('2 25544'):
            s = Satrec.twoline2rv(lines[k], lines[k + 1])
            return s, dt.datetime(2000, 1, 1, 12, tzinfo=dt.timezone.utc) + dt.timedelta(days=s.jdsatepoch + s.jdsatepochF - 2451545.0)
    return None, None


def iss_at(sat, ts):
    """Where the ISS was at each unix time in ts: Earth-fixed position in km, shape (n, 3) (NaN where SGP4 failed)."""
    ts = np.atleast_1d(np.asarray(ts, float)); jd = ts / 86400 + 2440587.5; jd0 = np.floor(jd - 0.5) + 0.5
    e, p, _ = sat.sgp4_array(jd0, jd - jd0); p = np.where((e == 0)[:, None], p, np.nan)
    g = np.radians((280.46061837 + 360.98564736629 * (jd - 2451545.0)) % 360); c, s = np.cos(g), np.sin(g)
    return np.stack([c * p[:, 0] + s * p[:, 1], -s * p[:, 0] + c * p[:, 1], p[:, 2]], -1)


def iss_passes(sat, t_end, places, hours=24, km=500.0):
    """Every pass of the ISS within km (ground distance) of one of places in the `hours` before t_end, all of them in
    the past of the data, so "crossed" is true whenever the video is seen. Each: city, lat, lon, t (unix, to the second,
    at the closest approach), km, alt_km, elev (degrees above the city's horizon), sunlit (the ISS out of Earth's
    shadow), dark (the sun 6+ degrees below the city's horizon) and visible (both, and 10+ degrees up)."""
    end = t_end.timestamp(); ts = np.arange(end - hours * 3600, end + 1, 20.0)
    P = iss_at(sat, ts); U = P / np.linalg.norm(P, axis=1)[:, None]; out = []
    for name, la, lo in places:
        u = unit(np.array(la), np.array(lo)); ang = np.arccos(np.clip(U @ u, -1, 1))
        for k in np.nonzero((ang[1:-1] <= ang[:-2]) & (ang[1:-1] <= ang[2:]) & (ang[1:-1] * 6371 < km + 200))[0] + 1:
            t1 = np.arange(ts[k] - 20, ts[k] + 21, 1.0); p1 = iss_at(sat, t1); u1 = p1 / np.linalg.norm(p1, axis=1)[:, None]
            j = int(np.nanargmax(u1 @ u)); t, p = float(t1[j]), p1[j]; d = math.acos(min(1.0, float(u1[j] @ u))) * 6371
            if d > km or t > end: continue
            sun = sun_dir(dt.datetime.fromtimestamp(t, dt.timezone.utc)); r = float(np.linalg.norm(p))
            along = float(p @ sun); sunlit = along > 0 or float(np.linalg.norm(p - along * sun)) > 6371.0
            v = p - 6371.0 * u; elev = math.degrees(math.asin(float(v @ u) / float(np.linalg.norm(v))))
            dark = float(u @ sun) < math.sin(math.radians(-6))
            out.append(dict(city=name, lat=la, lon=lo, t=t, km=d, alt_km=r - 6371.0, elev=elev, sunlit=sunlit, dark=dark, visible=sunlit and dark and elev >= 10))
    return sorted(out, key=lambda x: x['t'])


def taken_of(name):
    """When studio/earthdata.py took this file (latest.json), or None."""
    try: return dt.datetime.strptime(json.load(open(earthdata.LATEST))[name]['taken'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=dt.timezone.utc)
    except (OSError, KeyError, ValueError, TypeError): return None


def usable(path):
    """Is this day's file there and in the shape this script reads (an older flights file was another source's)?"""
    if not path or not os.path.exists(path) or os.path.getsize(path) < 1000: return False
    if path.endswith('flights.json'):
        try: return len(json.load(open(path)).get('ac') or []) > 500
        except ValueError: return False
    return True


class Video(X.Scenes):
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1
        r = random.Random(seed); self.r = r
        self.files = earthdata.pull()
        scenes = [s for s, f in (('satellites', 'tle.txt'), ('flights', 'flights.json'), ('quakes', 'quakes.json')) if usable(self.files.get(f))]
        if os.environ.get('CQ_EARTH_SAMPLE'):                                       # contact sheets and tests with no network: the repo's real copies
            for name in earthdata.EXTRA:
                if not usable(self.files.get(name)): self.files[name] = earthdata.sample(name)
        scenes += [sc for sc, f in EXTRA.items() if usable(self.files.get(f))] + (['daylight'] if len(X.places()) > 100 else [])
        self.passes = []
        if 'satellites' in scenes:                                                  # the ISS over a city: only when it passed one in the data's last day
            self.sat, epoch = iss_sat(self.files['tle.txt'])
            if self.sat is not None: self.passes = iss_passes(self.sat, max(epoch, taken_of('tle.txt') or epoch), cities())
            if self.passes: scenes.append('iss')
        if not scenes: sys.exit('no earth data (run: python studio/earthdata.py pull)')
        self.scene = K.pick('scene', scenes, r, weights=[SCENE_ODDS[s] for s in scenes])   # 2026-12-18 Muse audit + our stats: quake and satellite counters beat the city flight dives (1,582 / 1,393 vs 86-110); was flights 4
        marble = all(usable(self.files.get(n)) for n in ('map_day.jpg', 'map_night.jpg'))
        # paper has had the most watched posts (4 of 10, small sample); marble only once NASA's maps are in the release
        looks = ['paper', 'paper', 'night', 'ember', 'ember'] + (['marble', 'marble'] if marble else [])   # blueprint dropped, ember x2 (review 2026-11-26)
        if self.scene == 'aurora': looks = ['night', 'night'] + (['marble', 'marble'] if marble else [])   # light on a dark planet
        self.pname = K.pick('palette', looks, r); self.pal = PALETTES[self.pname]
        self.spin = K.pick('spin', ['slow', 'fast'], r)
        self.hook = K.pick('hook', ['fact', 'question'], r, weights=[1, 2])   # the question opener made the 1112-view post
        self.ask = r.randrange(2)                                                   # which of a scene's two questions (earth_scenes.py)
        a = audio.load(self.slug, t0, t1); self.n = n = a['n']
        # the camera's dive onto the city takes 70% of the video, but never more than 4.5 s (2026-11-28): the 1,113-view
        # flights post was a 7.7 s cut, already closing in at 1 s; the same data in a 22 s cut (128 views) and a 12 s cut
        # (146) showed a still globe for the first 3-5 s, past the account's median watch (5.6 s).
        self.dive = max(1.0, min(n * 0.7, 4.5 * FPS))
        ht = a.get('hit_times') or []
        f_of = lambda x: int(round(x * FPS))
        self.kicks = thin([(f_of(x), st) for x, k, st in ht if k == 'kick'], n, 6)
        self.snares = thin([(f_of(x), st) for x, k, st in ht if k == 'snare'], n, 6)
        if len(self.kicks) < 4: self.kicks = thin([(f_of(x), st) for x, k, st in ht if k in ('kick', 'snare')], n, 6)
        self.kick = audio.hits(np.array(self.kicks), n, 7.0); self.snare = audio.hits(np.array(self.snares), n, 8.0)
        song = json.load(open(os.path.join(song_dir, 'song.json'))); self.title = song.get('title', self.slug)
        self.credit = '♪ %s — %s' % (self.title.lower(), song.get('artist', 'Close Quarters').lower())
        self.f_hook, self.f_big, self.f_lab, self.f_mono, self.f_small = font(66), font(46), font(34), font(30, True), font(28)
        self.f_tiny = font(24); self._fits = {}
        sans = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
        if os.path.exists(sans): self.f_small = ImageFont.truetype(sans, 28); self.f_tiny = ImageFont.truetype(sans, 23)
        size = (8192, 4096) if self.scene in ('flights', 'iss') else (TW, TH)              # sharper coasts for the close-up
        self.tex_night = None
        if self.pname == 'marble':
            self.tex = nasa_map(self.files['map_day.jpg'], *size); self.tex_night = nasa_map(self.files['map_night.jpg'], *size, night=True)
            if self.tex is None or self.tex_night is None: self.tex = texture(PALETTES['night'], *size); self.tex_night = None
        else: self.tex = texture(self.pal, *size)
        self.trail = np.zeros((H, W, 3), np.float32); self.keep = {'satellites': 0.22, 'flights': 0.15, 'quakes': 0.2, 'iss': 0.0}.get(self.scene, 0.2)
        yy = np.arange(H, dtype=np.float32)[:, None, None]
        ss = lambda v: v * v * (3 - 2 * v)                                          # smooth edges: no hard bars on the close-ups
        ramp = lambda a, b: ss(np.clip((yy - a) / (b - a), 0, 1))
        self.band = 0.78 * ramp(1240, 1300) * (1 - ramp(1500, 1640))              # behind the numbers
        self.band = self.band + 0.5 * ramp(150, 270) * (1 - ramp(400, 540))       # and, lightly, behind the opening line
        rs = np.random.default_rng(7); self.stars = (rs.uniform(0, W, 260), rs.uniform(0, H, 260), rs.uniform(0.2, 1, 260))
        self.taken = taken_of(dict({'satellites': 'tle.txt', 'flights': 'flights.json', 'quakes': 'quakes.json', 'iss': 'tle.txt'}, **EXTRA).get(self.scene)) or dt.datetime.now(dt.timezone.utc)
        self.diving = self.scene in ('flights', 'iss')                             # the camera comes down on one place
        self.way, self.scale, self.over, self.over_gain, self.src, self.count, self.what = [], 1.0, None, 1.0, None, None, None
        self.place, self.zoom, self.ring, self.ring_top = None, R0 + 735, None, None   # the city named on screen, how close the dive gets, its ring
        getattr(self, 'setup_' + self.scene)()

    # ---------------------------------------------------------------- the clock: faster on every kick
    def warp(self, per_sec, boost=2.5):
        rate = per_sec * (1 + boost * self.kick) / FPS
        return np.concatenate([[0], np.cumsum(rate)[:-1]])

    # ---------------------------------------------------------------- satellites
    def setup_satellites(self):
        from sgp4.api import Satrec, SatrecArray
        lines = [l.rstrip() for l in open(self.files['tle.txt'], errors='ignore')]
        sats, names = [], []
        for k in range(len(lines) - 2):
            if lines[k + 1].startswith('1 ') and lines[k + 2].startswith('2 '):
                try: sats.append(Satrec.twoline2rv(lines[k + 1], lines[k + 2])); names.append(lines[k].strip())
                except Exception: pass
        self.arr = SatrecArray(sats); self.names = names
        mm = np.array([s.no_kozai * 1440 / (2 * math.pi) for s in sats])         # revolutions a day
        grp = np.full(len(sats), 4)
        up = np.array([n.upper() for n in names])
        grp[np.char.startswith(up, 'STARLINK')] = 0; grp[np.char.startswith(up, 'ONEWEB')] = 1
        nav = np.array([any(t in n for t in ('NAVSTAR', 'GPS', 'GLONASS', 'COSMOS 2', 'GSAT0', 'GALILEO', 'BEIDOU', 'QZS')) for n in up]) & (mm < 3)
        grp[nav] = 2; grp[(mm > 0.9) & (mm < 1.1) & (grp == 4)] = 3
        self.grp = grp; self.iss = int(np.argmax(np.char.startswith(up, 'ISS (ZARYA)'))) if (np.char.startswith(up, 'ISS (ZARYA)')).any() else -1
        self.sim = self.warp(90.0)                                                  # one video second = 90 s of orbit (more on kicks)
        sub = sun_dir(self.taken); self.lat0 = self.r.uniform(10, 35)
        self.lon0 = math.degrees(math.atan2(sub[1], sub[0])) + self.r.uniform(-60, 10)   # the day side, mostly
        order = [0, 3, 1, 2, 4]; self.highlight = {f: order[j % 5] for j, f in enumerate(self.snares)}
        self.counts = {g: int((grp == g).sum()) for g in range(5)}
        self.total = len(sats)
        # 2026-12-19: one video in a few is about ONE group (only it is lit and counted), so the page asks a new question
        opts = ['all'] + [g for g, (k, _) in FOCUS.items() if self.counts[k] >= 20]; old = X.recent('group', 2); fresh = [o for o in opts if o == 'all' or o not in old]
        self.group = K.pick('group', fresh, self.r, weights=[3 if o == 'all' else 1 for o in fresh])
        self.focus = FOCUS[self.group][0] if self.group in FOCUS else None
        if self.focus in (2, 3): self.scale = {2: 0.66, 3: 0.58}[self.focus]    # navigation (~20,000 km) and the geostationary belt (35,786 km) fit in the frame
        if self.focus is not None: self.count, self.what = self.counts[self.focus], '%s satellites' % FOCUS[self.group][1]
        else: self.count, self.what = self.total, 'active satellites'

    def sat_positions(self, i):
        when = self.taken + dt.timedelta(seconds=float(self.sim[i]))
        jd = when.timestamp() / 86400 + 2440587.5; jd0 = math.floor(jd - 0.5) + 0.5
        e, rv, _ = self.arr.sgp4(np.array([jd0]), np.array([jd - jd0]))
        p = rv[:, 0, :]; ok = (e[:, 0] == 0) & np.isfinite(p).all(1)
        g = gmst(when); c, s = math.cos(g), math.sin(g)
        x = c * p[:, 0] + s * p[:, 1]; y = -s * p[:, 0] + c * p[:, 1]; z = p[:, 2]
        d = np.sqrt(x * x + y * y + z * z); d[d == 0] = 1
        U = np.stack([x, y, z], -1) / d[:, None]
        alt = np.clip(d - 6371.0, 150, 40000)
        rad = 1 + 0.09 * np.sqrt(alt / 550.0)                                       # heights squeezed so GEO still fits near the frame
        return U, rad, ok, when

    # ---------------------------------------------------------------- flights
    def setup_flights(self):
        j = json.load(open(self.files['flights.json']))
        rows = [a for a in j.get('ac') or [] if isinstance(a.get('alt_ft'), (int, float)) and (a.get('kt') or 0) > 80]
        self.lat = np.array([a['lat'] for a in rows], float); self.lon = np.array([a['lon'] for a in rows], float)
        self.spd = np.array([a['kt'] * 0.514444 for a in rows], float); self.hdg = np.radians(np.array([a.get('track') or 0 for a in rows], float))
        self.alt = np.array([a['alt_ft'] * 0.3048 for a in rows], float); self.family = np.array([a.get('family') or '' for a in rows])
        if j.get('time'): self.taken = dt.datetime.fromtimestamp(j['time'], dt.timezone.utc)
        self.sim = self.warp(60.0, 2.0)                                             # one video second = a minute of flying (about 20 in all)
        self.total = len(rows)
        # the camera comes down over one of the busiest hubs at the moment the data was taken and counts the planes
        # within 200 km of it: one not dived to in the last nights, the busier the likelier (the city is the knob `place`)
        hubs = cities()
        busy = [(name, la, lo, int(within(self.lat, self.lon, la, lo, CITY_KM).sum())) for name, la, lo in hubs]
        top = max([b[3] for b in busy] or [0])
        opts = [b for b in busy if b[3] >= max(20, 0.4 * top)]
        if opts:
            old = recent_places(); opts = [b for b in opts if b[0] not in old] or opts
            name = K.pick('place', [b[0] for b in opts], self.r, weights=[b[3] for b in opts])
            _, self.lat0, self.lon0, _ = next(b for b in opts if b[0] == name); km = CITY_KM
        else:                                                                       # a thin file (no hub busy): the busiest of these skies
            places = [(38, -92, 'North America'), (48, 6, 'Europe'), (32, 115, 'East Asia'), (25, 50, 'the Gulf'), (45, -40, 'the North Atlantic')]
            sky = [int(within(self.lat, self.lon, la, lo, REGION_KM).sum()) for la, lo, _ in places]
            k = sorted(range(len(places)), key=lambda k: -sky[k])[0]
            self.lat0, self.lon0, name = places[k]; km = REGION_KM
            near = [h for h in hubs if within(h[1], h[2], self.lat0, self.lon0, 300.0)]   # named after the nearest hub within 300 km, else the region
            if near:
                name, self.lat0, self.lon0 = max(near, key=lambda h: unit(np.array(h[1]), np.array(h[2])) @ unit(np.array(self.lat0), np.array(self.lon0))); km = CITY_KM
            name = K.pick('place', [name], self.r)
        self.place = name; self.local = within(self.lat, self.lon, self.lat0, self.lon0, km); self.count = int(self.local.sum())
        if km == CITY_KM: self.ring = (self.lat0, self.lon0, km); self.zoom = 3000.0     # in close enough to see the ring
        # each snare lights up one kind of plane among the counted ones, and says how many of them there are
        fams = [c for c, _ in sorted(((c, int((self.family[self.local] == c).sum())) for c in set(self.family[self.local]) if c), key=lambda x: -x[1])[:6] if _ >= 3]   # a kind with 3+ in the ring
        self.highlight = {f: fams[j % len(fams)] for j, f in enumerate(self.snares)} if fams else {}

    def flight_positions(self, tau):
        """Each plane flown on along its great circle for tau seconds at its speed (where it is headed, not where it went)."""
        d = self.spd * tau / 6371000.0
        la, lo = np.radians(self.lat), np.radians(self.lon)
        la2 = np.arcsin(np.sin(la) * np.cos(d) + np.cos(la) * np.sin(d) * np.cos(self.hdg))
        lo2 = lo + np.arctan2(np.sin(self.hdg) * np.sin(d) * np.cos(la), np.cos(d) - np.sin(la) * np.sin(la2))
        return unit(np.degrees(la2), np.degrees(lo2))

    # ---------------------------------------------------------------- the ISS over a city
    def setup_iss(self):
        best = {}
        for p in self.passes:                                                       # each city's best pass in the day: a visible one, else the closest
            b = best.get(p['city'])
            if b is None or (p['visible'], -p['km']) > (b['visible'], -b['km']): best[p['city']] = p
        opts = list(best.values()); old = recent_places(); opts = [p for p in opts if p['city'] not in old] or opts
        name = K.pick('place', [p['city'] for p in opts], self.r, weights=[3 if p['visible'] else 1 for p in opts])
        self.ps = ps = next(p for p in opts if p['city'] == name)
        self.place, self.lat0, self.lon0 = name, ps['lat'], ps['lon']
        self.taken = dt.datetime.fromtimestamp(ps['t'], dt.timezone.utc)
        self.ring = (ps['lat'], ps['lon'], ps['km'])                               # the circle the ISS's track touches: its closest approach
        # a minute of orbit to a second (faster on the kicks), the closest approach on the kick nearest 65% of the way in
        ic = min(self.kicks, key=lambda f: abs(f - 0.65 * self.n)) if self.kicks else int(0.65 * self.n)
        w = self.warp(60.0, 1.5); self.sim = w - w[ic]
        self.track_t = ps['t'] + np.arange(-50 * 60, 50 * 60 + 1, 10.0)          # an orbit's worth of ground track, either side of the pass
        P = iss_at(self.sat, self.track_t); self.track = P / np.linalg.norm(P, axis=1)[:, None]
        if ps['visible']: self.seen = 'a visible pass: the ISS in sunlight, the sky dark'
        elif not ps['sunlit']: self.seen = "not visible: the ISS was in Earth's shadow"
        else: self.seen = 'not visible: the sky over %s was too bright' % name

    # ---------------------------------------------------------------- earthquakes
    def setup_quakes(self):
        j = json.load(open(self.files['quakes.json'])); f = j['features']
        gen = (j.get('metadata') or {}).get('generated')                            # when USGS made the feed: the end of its window
        if gen: self.taken = dt.datetime.fromtimestamp(gen / 1000, dt.timezone.utc)
        q = sorted(((x['properties']['time'] / 1000, x['properties']['mag'] or 0, x['geometry']['coordinates'], x['properties'].get('place') or '') for x in f), key=lambda z: z[0])
        self.days = max(1, round((q[-1][0] - q[0][0]) / 86400))
        # 2026-12-19: a video can be about the 1,000 km round one city (knob `region`: the camera comes down on it, the ring
        # is drawn, the count is that ring's), or about the whole planet's M4.5+ only (knob `floor`)
        P = {p['name']: p for p in reversed(X.places())}; near = {}
        for name, mag in QUAKE_CITIES:
            if name not in P: continue
            m = within([z[2][1] for z in q], [z[2][0] for z in q], P[name]['lat'], P[name]['lon'], QUAKE_KM) & (np.array([z[1] for z in q]) >= mag)
            if int(m.sum()) >= QUAKE_MIN: near[name] = (mag, m)
        old = X.recent('region'); opts = ['world'] + ([c for c in near if c not in old] or list(near))
        self.region = K.pick('region', opts, self.r, weights=[max(3, len(opts) - 1) if o == 'world' else 1 for o in opts])
        self.floor = K.pick('floor', ['2.5', '4.5'], self.r, weights=[2, 1])
        if self.region != 'world':
            mag, m = near[self.region]; K.drop('floor'); self.floor = '%g' % mag; q = [z for z, ok in zip(q, m) if ok]
            c = P[self.region]; self.ring = (c['lat'], c['lon'], QUAKE_KM); self.diving = True; self.zoom = R0 + 900
        elif self.floor == '4.5': q = [z for z in q if z[1] >= 4.5]
        # a short cut replays only the 24 hours up to the feed when they hold 5+ quakes ("live" beat "30 days", review 2026-11-26)
        day = self.taken.timestamp() - DAY_SECS
        self.day = self.region == 'world' and self.n <= SHORT_SECS * FPS and sum(z[0] >= day for z in q) >= 5
        if self.day: q = [z for z in q if z[0] >= day]
        self.qt = np.array([z[0] for z in q]); self.qm = np.array([z[1] for z in q], float)
        self.qU = unit(np.array([z[2][1] for z in q]), np.array([z[2][0] for z in q])); self.qd = np.array([z[2][2] for z in q], float); self.qplace = [z[3] for z in q]
        n = self.n; start, end = (day, self.taken.timestamp()) if self.day else (self.qt.min(), self.qt.max() + 3600)
        # bend the clock: the biggest quakes on the kicks (M5+ of a month, M4+ of a day), in the order they happened
        m = min(len(self.kicks), int((self.qm >= (4.0 if self.day else 4.5 if self.region != 'world' else 5.0)).sum()))
        big = sorted(np.argsort(-self.qm)[:m]) if m else []
        ks = [self.kicks[int(round(j))] for j in np.linspace(0, len(self.kicks) - 1, m)] if m else []
        start = start + 0.08 * (end - start)                                       # the first hours or days already on the globe at the first frame
        big = [b for b in big if self.qt[b] > start]; ks = ks[len(ks) - len(big):] if big else []
        fx = [0] + list(ks) + [n - 1]; tx = [start] + [self.qt[b] for b in big] + [end]
        keep = [0] + [k for k in range(1, len(fx)) if fx[k] > fx[k - 1] and tx[k] > tx[k - 1]]
        self.clock = np.interp(np.arange(n), [fx[k] for k in keep], [tx[k] for k in keep])
        self.big = {ks[j]: big[j] for j in range(len(big))}
        self.qframe = np.interp(self.qt, self.clock, np.arange(n))                  # the frame each quake appears in
        self.total = len(q)
        places = [(10, 140), (38, -125), (-12, -78), (-15, 175), (30, 70), (52, -165)]   # the Ring of Fire, the Himalaya, Alaska
        busy = [int((self.qU @ unit(np.array(la), np.array(lo)) > math.cos(math.radians(45))).sum()) for la, lo in places]
        top = sorted(range(len(places)), key=lambda k: -busy[k])[:2]
        self.lat0, self.lon0 = places[top[0] if self.r.random() < 0.6 else top[1]]   # open on the busiest side of the planet
        self.highlight = {}
        # the globe turns to face the strongest quakes as they strike: a few of them, at least two seconds apart
        way = []
        for f in sorted(self.big, key=lambda f: -self.qm[self.big[f]]):
            if len(way) < 6 and all(abs(f - g) >= 2 * FPS for g, _, _ in way) and f > FPS:
                lat, lon = np.degrees(np.arcsin(self.qU[self.big[f], 2])), np.degrees(np.arctan2(self.qU[self.big[f], 1], self.qU[self.big[f], 0]))
                way.append((f, float(np.clip(lat, -35, 35)), float(lon)))
        self.way = [(0, float(self.lat0), float(self.lon0))] + sorted(way)
        if self.region != 'world': self.way = []; self.lat0, self.lon0 = self.ring[0], self.ring[1]; self.place = self.region

    # ---------------------------------------------------------------- drawing
    def view(self, i):
        if self.diving:                                                             # swing in and settle over the busy sky (or the city)
            p = 0.5 - 0.5 * math.cos(math.pi * min(1, i / self.dive))
            lon0 = math.radians(self.lon0 - (1 - p) * (20 if self.spin == 'slow' else 40)); lat0 = math.radians(self.lat0 - (1 - p) * 10)
        elif len(self.way) > 1:
            k = max(j for j, w in enumerate(self.way) if w[0] <= i)
            (fa, la, oa), (fb, lb, ob) = self.way[k], self.way[min(k + 1, len(self.way) - 1)]
            p = 1.0 if fb <= fa else min(1.0, max(0.0, (i - fa) / max(1, fb - fa - 8)))
            p = p * p * (3 - 2 * p); d = (ob - oa + 180) % 360 - 180               # the short way round
            drift = (2.0 if self.spin == 'slow' else 5.0) * (i - fb) / FPS if k == len(self.way) - 1 else 0
            lon0 = math.radians(oa + d * p + drift); lat0 = math.radians(la + (lb - la) * p)
        else:
            lon0 = math.radians(self.lon0 + (4.0 if self.spin == 'slow' else 11.0) * i / FPS); lat0 = math.radians(self.lat0)
        c = np.array([math.cos(lat0) * math.cos(lon0), math.cos(lat0) * math.sin(lon0), math.sin(lat0)])
        e = np.array([-math.sin(lon0), math.cos(lon0), 0.0])
        nn = np.cross(c, e)
        return e, nn, c

    def radius(self, i):
        R = R0 * self.scale
        if self.diving: R = R0 + (self.zoom - R0) * (0.5 - 0.5 * math.cos(math.pi * min(1, i / self.dive)))   # in close to the busy sky
        return R * (1 + 0.035 * self.snare[i])

    def globe(self, img, i, view, R, sun):
        e, nn, c = view
        m = 90                                                                      # room for the atmosphere's glow
        x0, x1 = max(0, int(CX - R - m)), min(W, int(CX + R + m)); y0, y1 = max(0, int(CY - R - m)), min(H, int(CY + R + m))
        ys, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        x = (xs - CX) / R; y = (ys - CY) / R; rr = x * x + y * y
        z = np.sqrt(np.clip(1 - rr, 0, 1))
        wx = x * e[0] - y * nn[0] + z * c[0]; wy = x * e[1] - y * nn[1] + z * c[1]; wz = x * e[2] - y * nn[2] + z * c[2]
        lat = np.arcsin(np.clip(wz, -1, 1)); lon = np.arctan2(wy, wx)
        tw, th = self.tex.shape[1], self.tex.shape[0]
        mx = ((lon / (2 * np.pi) + 0.5) * tw).astype(np.float32); my = ((0.5 - lat / np.pi) * th).astype(np.float32)
        col = cv2.remap(self.tex, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32)
        day = 0.5 + 0.5 * np.tanh((wx * sun[0] + wy * sun[1] + wz * sun[2]) * 6)   # a soft terminator, where the sun really is
        if self.tex_night is not None:                                          # NASA's day, NASA's city lights on the night side
            lights = cv2.remap(self.tex_night, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32)
            col = col * (0.06 + 0.94 * day[..., None]) + lights * (1 - day[..., None]) * 1.1
        else:
            lo = 0.82 if self.pname == 'paper' else 0.42
            col *= (lo + (1 - lo) * day)[..., None]
        if self.over is not None:                                                  # what a scene painted on the planet (earth_scenes.py): light, or ink on paper
            ov = cv2.remap(self.over, mx * (self.over.shape[1] / tw), my * (self.over.shape[0] / th), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32) * self.over_gain
            col = col - ov if self.pname == 'paper' else col + ov
        col *= (1 - 0.25 * rr[..., None] ** 2)
        a = np.clip((1 - np.sqrt(rr)) * R + 0.5, 0, 1)[..., None]
        rim = np.exp(-np.maximum(np.sqrt(rr) - 1, 0) * R / 22.0)[..., None] * (np.sqrt(rr) > 1)[..., None]
        sub = img[y0:y1, x0:x1]
        glow = rim * np.array(self.pal['atmo'], np.float32) * (0.55 + 0.4 * self.kick[i])
        if self.pname == 'paper': glow = -rim * np.array([46, 50, 58], np.float32) * (0.6 + 0.3 * self.kick[i])   # a soft shadow, not a white ring
        img[y0:y1, x0:x1] = sub * (1 - a) + col * a + glow

    def project(self, U, rad, view, R):
        e, nn, c = view
        px = (U @ e) * rad; py = -(U @ nn) * rad; pz = (U @ c) * rad
        vis = ~((pz < 0) & (px * px + py * py < 1))
        return CX + px * R, CY + py * R, vis

    def ring_mark(self, marks, view, R, col, a):
        """The circle the planes were counted in (CITY_KM round the city, on the ground) and a dot on the city."""
        la, lo, km = self.ring; b = np.radians(np.arange(0, 361, 4.0)); d = km / 6371.0; p, q = math.radians(la), math.radians(lo)
        la2 = np.arcsin(math.sin(p) * math.cos(d) + math.cos(p) * math.sin(d) * np.cos(b))
        lo2 = q + np.arctan2(np.sin(b) * math.sin(d) * math.cos(p), math.cos(d) - math.sin(p) * np.sin(la2))
        sx, sy, vis = self.project(unit(np.degrees(la2), np.degrees(lo2)), np.ones(len(b)), view, R)
        cx, cy, cv = self.project(unit(np.array([la]), np.array([lo])), np.ones(1), view, R)
        c = tuple(float(v) * a for v in col)
        if vis.all(): cv2.polylines(marks, [np.round(np.stack([sx, sy], -1) * 4).astype(np.int32)], True, c, 3, cv2.LINE_AA, 2)
        if cv[0]: cv2.circle(marks, (int(cx[0] * 4), int(cy[0] * 4)), 4 * 5, c, -1, cv2.LINE_AA, 2)
        self.ring_top = (float(cx[0]), float(sy.min()), float(sy.max())) if vis.all() else None

    def splat(self, layer, sx, sy, cols, size=1.0):
        """Points onto a float image, each spread over the four pixels around it (smooth sub-pixel motion)."""
        ok = (sx > 1) & (sx < W - 2) & (sy > 1) & (sy < H - 2)
        sx, sy, cols = sx[ok], sy[ok], cols[ok]
        ix, iy = np.floor(sx).astype(int), np.floor(sy).astype(int); fx, fy = sx - ix, sy - iy
        for dx, dy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            for ch in range(3): np.add.at(layer[..., ch], (iy + dy, ix + dx), cols[:, ch] * w * size)

    def planes(self, layer, sx, sy, tx, ty, ok, cols, size):
        """Each plane as a small arrowhead pointing the way it flies (its own heading, projected), as a flight map draws them."""
        ok = ok & (sx > -10) & (sx < W + 10) & (sy > -10) & (sy < H + 10)
        dx, dy = (sx - tx)[ok], (sy - ty)[ok]; L = np.hypot(dx, dy); L[L == 0] = 1; dx, dy = dx / L, dy / L
        x, y, c = sx[ok], sy[ok], cols[ok]
        nose = np.stack([x + dx * size * 1.3, y + dy * size * 1.3], -1)
        left = np.stack([x - dx * size * 0.8 - dy * size * 0.75, y - dy * size * 0.8 + dx * size * 0.75], -1)
        tail = np.stack([x - dx * size * 0.35, y - dy * size * 0.35], -1)
        right = np.stack([x - dx * size * 0.8 + dy * size * 0.75, y - dy * size * 0.8 - dx * size * 0.75], -1)
        poly = np.round(np.stack([nose, left, tail, right], 1) * 4).astype(np.int32)
        key = np.round(c / 24).astype(int); key = key[:, 0] * 10000 + key[:, 1] * 100 + key[:, 2]    # one fill per colour
        for k in np.unique(key):
            m = key == k
            cv2.fillPoly(layer, list(poly[m]), tuple(float(v) for v in c[m][0]), cv2.LINE_AA, 2)

    def frame(self, i):
        pal = self.pal; paper = self.pname == 'paper'
        ink = np.array(pal['ink'], np.float32); ink = 255 - ink if paper else ink     # on paper the ink is taken away from the page
        view = self.view(i); R = self.radius(i)
        img = np.empty((H, W, 3), np.float32); img[:] = pal['bg']
        if not paper:
            sx, sy, sb = self.stars
            for x, y, b in zip(sx, sy, sb): img[int(y), int(x)] = 255 * b * 0.6
        layer = np.zeros((H, W, 3), np.float32); marks = np.zeros_like(layer); labels = []; info = None   # marks: drawn crisp, never smeared into the trail
        if self.scene == 'satellites':
            U, rad, ok, when = self.sat_positions(i); sun = sun_dir(when)
            sx, sy, vis = self.project(U, rad, view, R); vis &= ok
            last = [f for f in self.highlight if f <= i]; hl = self.highlight[max(last)] if last else None
            fl = self.snare[i]
            cols = ink[self.grp] * (0.85 + 0.6 * self.kick[i])
            if self.focus is not None: hl = None; cols *= 0.16; cols[self.grp == self.focus] = ink[2] * (1.25 + 0.9 * self.kick[i])   # only this group is lit
            if hl is not None: cols *= 0.3; cols[self.grp == hl] = ink[2] * (1.4 + 1.2 * fl) + 70 * fl   # in the label's colour
            self.splat(layer, sx[vis], sy[vis], cols[vis], 2.6)
            if self.focus is not None and self.counts[self.focus] < 3000:          # a small group: each of its satellites a dot you can see on a phone
                m = np.nonzero(vis & (self.grp == self.focus))[0]; rr = 4 * (2.5 if self.counts[self.focus] > 400 else 4.5)
                c = tuple(float(v) for v in ink[2] * (1.0 + 0.5 * self.kick[i]))
                for k in m: cv2.circle(layer, (int(sx[k] * 4), int(sy[k] * 4)), int(rr), c, -1, cv2.LINE_AA, 2)
            if self.iss >= 0 and vis[self.iss]:
                labels.append((sx[self.iss], sy[self.iss], 'ISS'))
            info = ('%s ACTIVE SATELLITES' % format(self.total, ','), when)
            if self.focus is not None:
                n = self.counts[self.focus]; info = ('%s %s SATELLITES' % (format(n, ','), FOCUS[self.group][1].upper()), when)
                labels.append((None, None, '%d%% of the %s active satellites' % (round(100 * n / self.total), format(self.total, ','))))
            if hl is not None: labels.append((None, None, '%s · %s' % (dict(GROUPS)[GROUPS[hl][0]], format(self.counts[hl], ','))))
        elif self.scene == 'flights':
            tau = float(self.sim[i]); when = self.taken + dt.timedelta(seconds=tau); sun = sun_dir(when)
            U = self.flight_positions(tau); sx, sy, vis = self.project(U, np.full(len(U), 1.004), view, R)
            last = [f for f in self.highlight if f <= i]; hl = self.highlight[max(last)] if last else None
            h = np.clip((self.alt - 2000) / 10000, 0, 1)
            cols = (ink[0][None] * h[:, None] + ink[1][None] * (1 - h[:, None])) * (0.85 + 0.4 * self.kick[i])
            if self.ring: cols[~self.local] *= 1 - 0.45 * float(np.clip((R - 800) / 1500, 0, 1))   # close in, the uncounted planes step back
            if hl is not None: cols *= 0.65; cols[(self.family == hl) & self.local] = ink[2] * (1.6 + 1.5 * self.snare[i]) + 60 * self.snare[i]   # only the counted ones
            tail = self.flight_positions(tau - 300); tx, ty, tv = self.project(tail, np.full(len(U), 1.004), view, R)
            for k in np.linspace(0.15, 0.85, 4):                                    # the five minutes behind it, as a fading tail
                self.splat(layer, (sx + (tx - sx) * k)[vis & tv], (sy + (ty - sy) * k)[vis & tv], cols[vis & tv] * (1 - k) * 0.6, 1.0)
            near = float(np.clip((R - 500) / 300, 0, 1))                          # close in, each plane is drawn as a plane
            self.splat(layer, sx[vis], sy[vis], cols[vis], (5.4 if paper else 3.2) * (R / 380) ** 0.5 * (1 - 0.7 * near))   # ink on paper needs more weight than light on black
            if near > 0:                                                            # drawn on their own sheet and added: a fill would wipe the dots under it
                glyph = np.zeros_like(layer); self.planes(glyph, sx, sy, tx, ty, vis & tv, cols, 3.0 + 4.0 * near); layer += glyph * near
            info = ('%s AIRLINERS TRACKED' % format(self.total, ','), when)
            if hl is not None: labels.append((None, None, '%s · %s over %s' % (hl, format(int(((self.family == hl) & self.local).sum()), ','), self.place)))
            if self.ring and near > 0.5: self.ring_mark(marks, view, R, ink[2], near)
        elif self.scene == 'iss':
            t = self.ps['t'] + float(self.sim[i]); when = dt.datetime.fromtimestamp(t, dt.timezone.utc); sun = sun_dir(when)
            sx, sy, vis = self.project(self.track, np.ones(len(self.track)), view, R)
            pts = np.round(np.stack([sx, sy], -1) * 4).astype(np.int32); past = self.track_t <= t
            for seg, a in ((past, 1.0), (~past, 0.35)):                             # where it has been, bright; where it is going, faint
                idx = np.nonzero(seg & vis & (np.abs(sx) < 4 * W) & (np.abs(sy) < 4 * H))[0]
                for run in np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1):
                    if len(run) > 1: cv2.polylines(marks, [pts[run]], False, tuple(float(v) * a for v in ink[0]), 4, cv2.LINE_AA, 2)
            near = float(np.clip((R - 500) / 300, 0, 1))
            if near > 0.5: self.ring_mark(marks, view, R, ink[1], near)
            p = iss_at(self.sat, [t])[0]; u = p / np.linalg.norm(p)
            ix, iy, iv = self.project(u[None], np.ones(1), view, R)
            if iv[0]:
                cv2.circle(marks, (int(ix[0] * 4), int(iy[0] * 4)), int(4 * (9 + 4 * self.kick[i])), tuple(float(v) * 1.3 for v in ink[2]), -1, cv2.LINE_AA, 2)
                cv2.circle(layer, (int(ix[0] * 4), int(iy[0] * 4)), 4 * 16, tuple(float(v) * 0.8 for v in ink[2]), -1, cv2.LINE_AA, 2)   # its glow
                labels.append((ix[0], iy[0], 'ISS'))
            km = math.acos(min(1.0, float(u @ unit(np.array(self.lat0), np.array(self.lon0))))) * 6371
            info = ('ISS %d KM UP · %s KM FROM %s' % (round(np.linalg.norm(p) - 6371), format(int(round(km)), ','), self.place.upper()), when)
            labels.append((None, None, self.seen))
        elif self.scene != 'quakes':                                                # fires, aurora, fireballs, storms, daylight (earth_scenes.py)
            sun, info = getattr(self, 'draw_' + self.scene)(i, view, R, ink, layer, marks, labels)
        else:
            when = dt.datetime.fromtimestamp(float(self.clock[i]), dt.timezone.utc); sun = sun_dir(when)
            shown = self.qframe <= i
            sx, sy, vis = self.project(self.qU, np.full(len(self.qU), 1.0), view, R)
            age = (i - self.qframe) / FPS
            for k in np.nonzero(shown & vis)[0]:
                m, a = self.qm[k], age[k]
                deep = min(1.0, self.qd[k] / 300)
                col = ink[1] * (1 - deep) + ink[0] * deep
                dot = (1.6 + (m - 2.5) * 1.4) * R / 380
                cv2.circle(layer, (int(sx[k] * 4), int(sy[k] * 4)), int(dot * 4), tuple(float(v) * (0.5 + 0.5 * math.exp(-a)) for v in col), -1, cv2.LINE_AA, 2)
                life = 1.6 if m >= 5 else 0.6
                if 0 <= a < life and m >= 4.3:                                      # the ripple: wide for the big ones, a blip for the rest
                    rr = ((4 + 30 * a) * (10 ** (0.3 * (m - 5))) if m >= 5 else 3 + 14 * a) * R / 380
                    cv2.circle(layer, (int(sx[k] * 4), int(sy[k] * 4)), int(rr * 4), tuple(float(v) * (1 - a / life) * (1.3 if m >= 5 else 0.6) for v in col), 2 + int(m >= 6), cv2.LINE_AA, 2)
            k = int(shown.sum()); info = ('%s QUAKE%s OF M%s+' % (format(k, ','), '' if k == 1 else 'S', self.floor), when)
            if self.ring: self.ring_mark(marks, view, R, ink[2], float(np.clip((R - 500) / 300, 0, 1)))
            near = [f for f in self.big if 0 <= i - f < FPS * 1.4]
            if near:
                k = self.big[max(near)]
                if vis[k]:                                                          # named only when it is on our side of the globe
                    labels.append((sx[k], sy[k], 'M%.1f' % self.qm[k])); labels.append((None, None, 'M%.1f · %s' % (self.qm[k], self.qplace[k][:46])))
        self.globe(img, i, view, R, sun)
        moving = self.diving and i < self.dive                     # no streaks smeared across the screen while the camera dives in
        self.trail *= 0.35 if moving else 0.8; self.trail += layer * self.keep                      # crisp points now, a fainter streak behind them
        lit = layer + self.trail; glow = cv2.GaussianBlur(lit, (0, 0), 5); lit = lit + marks
        img = (img - (lit + glow * 0.6)) if paper else (img + lit + glow * (0.6 + 0.5 * self.kick[i]))
        img = img * (1 - self.band) + np.array(pal['bg'], np.float32) * self.band          # a quiet band behind the numbers
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        txt = pal['text']; dim = tuple(int(v * 0.72 + (255 if paper else 0) * 0.28) for v in txt)
        stroke = dict(stroke_width=3, stroke_fill=pal['bg'])
        # every word between SAFE_TOP and SAFE_BOTTOM and left of the right-hand 150 px (Instagram's buttons)
        hk = self.hook_text(); f = self.fit(hk, 64, 840)
        d.multiline_text((TX, SAFE_TOP + 66), hk, font=f, fill=txt, anchor='mm', align='center', spacing=12, **stroke)
        if info:
            when = info[1] if isinstance(info[1], str) else info[1].strftime('%d %b %Y  %H:%M:%S UTC' if self.scene in ('satellites', 'flights', 'iss') else '%d %b %Y  %H:%M UTC')
            d.text((TX, 1325), info[0], font=self.fit(info[0], 58, 840), fill=txt, anchor='mm', **stroke)
            d.text((TX, 1375), when.upper(), font=self.f_mono, fill=dim, anchor='mm', **stroke)
        if self.ring and float(np.clip((R - 500) / 300, 0, 1)) > 0.5 and self.ring_top:   # the city's name over its ring (under it, if the ISS is above)
            x, top, bot = self.ring_top; ys = [y for lx, y, s in labels if s == 'ISS']
            y, anchor = ((bot + 12, 'mt') if ys and ys[0] < bot + 70 else (top - 14, 'ms'))      # its label sits above it
            if SAFE_TOP + 170 < y < SAFE_BOTTOM - 200: d.text((x, y), self.place, font=self.f_lab, fill=txt, anchor=anchor, **stroke)
        for x, y, s in labels:
            if x is None and isinstance(s, list):                                   # a key: [(words, which ink or None)], each part in its own colour
                whole = ''.join(t for t, _ in s); f = self.fit(whole, 34, 840); cx = TX - d.textlength(whole, font=f) / 2
                for t, c in s:
                    d.text((cx, 1418), t, font=f, fill=dim if c is None else tuple(pal['ink'][c]), anchor='lm', **stroke); cx += d.textlength(t, font=f)
            elif x is None: d.text((TX, 1418), s, font=self.fit(s, 36, 840), fill=tuple(pal['ink'][2]), anchor='mm', **stroke)
            else:
                f = self.f_lab; tw = d.textlength(s, font=f); left = x + 46 + tw > W - 160      # flip to the left near the buttons
                if y - 44 < SAFE_TOP + 150 or y > SAFE_BOTTOM - 140: continue                   # never over the words
                if left: d.line([(x - 8, y - 8), (x - 40, y - 40)], fill=txt, width=2); d.text((x - 46, y - 44), s, font=f, fill=txt, anchor='rs', **stroke)
                else: d.line([(x + 8, y - 8), (x + 40, y - 40)], fill=txt, width=2); d.text((x + 46, y - 44), s, font=f, fill=txt, anchor='ls', **stroke)
        src = self.src or {'satellites': 'orbits: CelesTrak', 'flights': 'ADSB.lol (ODbL) at %s UTC, flown on by heading%s' % (self.taken.strftime('%H:%M'), ', ring %d km' % CITY_KM if self.ring else ''),
               'quakes': 'data: USGS%s' % (', ring %s km' % format(int(QUAKE_KM), ',') if self.ring else ''), 'iss': 'orbit: CelesTrak, propagated with SGP4'}[self.scene] + (' · map: NASA' if self.tex_night is not None else ' · map: Natural Earth')
        d.text((TX, 1455), self.credit, font=self.f_small, fill=dim, anchor='mm', **stroke)
        d.text((TX, 1486), src, font=self.fit_small(src), fill=dim, anchor='mm', **stroke)
        return np.asarray(im)

    def sun_at(self, when): return sun_dir(when)

    def fit_small(self, text, maxw=840):
        """The source line's face, a little smaller when the line is long."""
        key = ('small', text)
        if key not in self._fits:
            f = self.f_tiny; size = getattr(f, 'size', 23)
            while size > 17 and ImageDraw.Draw(Image.new('L', (1, 1))).textlength(text, font=f) > maxw: size -= 1; f = f.font_variant(size=size)
            self._fits[key] = f
        return self._fits[key]

    def fit(self, text, size, maxw):
        """The bold face at the largest size up to `size` whose widest line fits in maxw."""
        key = (text, size, maxw)
        if key not in self._fits:
            probe = ImageDraw.Draw(Image.new('L', (1, 1)))
            while size > 26 and max(probe.textlength(l, font=font(size)) for l in text.split('\n')) > maxw: size -= 2
            self._fits[key] = font(size)
        return self._fits[key]

    def hook_text(self):
        """The opening line: on screen from frame 0 to the end, and true of this video's own data."""
        own = getattr(self, 'hook_' + self.scene, None)
        if own: return own()
        at = '%s, %s UTC' % (self.taken.strftime('%-d %b'), self.taken.strftime('%H:%M'))
        if self.scene == 'satellites':
            if self.focus is not None:                                              # one group: its count is the answer
                g = self.group; n = format(self.counts[self.focus], ',')
                q = {'starlink': 'how many Starlink satellites\nare in orbit?', 'oneweb': 'how many OneWeb satellites\nare in orbit?',
                     'nav': 'how many navigation satellites\nare up there?', 'geo': 'how many satellites sit\nin the geostationary belt?'}[g]
                return {'fact': '%s %s satellites\n%s' % (n, FOCUS[g][1], at), 'question': q}[self.hook]
            return {'fact': 'every active satellite\n%s' % at, 'question': ('how crowded is\nlow Earth orbit?', 'how many satellites\nare up there?')[self.ask]}[self.hook]
        if self.scene == 'flights':                                                 # ADSB.lol hears most planes, not all: "tracked"
            return '%s planes over %s,\n%s' % (format(self.count, ','), self.place, {'fact': 'tracked %s' % at,
                    'question': 'tracked at %s UTC. which ones?' % self.taken.strftime('%H:%M')}[self.hook])
        if self.scene == 'iss':
            over = 'crossed over' if self.ps['km'] < 250 else 'crossed the sky over'
            at = '%s UTC on %s' % (self.taken.strftime('%H:%M'), self.taken.strftime('%-d %b'))
            return {'fact': 'the ISS %s %s\nat %s' % (over, self.place, at), 'question': 'what crossed the sky over %s\nat %s?' % (self.place, at)}[self.hook]
        if self.region != 'world':
            n = '%d earthquake%s' % (self.total, '' if self.total == 1 else 's'); km = format(int(QUAKE_KM), ',')
            return {'fact': '%s of M%s+ within\n%s km of %s in %d days' % (n, self.floor, km, self.region, self.days),
                    'question': 'how often did the ground shake\nnear %s in %d days?' % (self.region, self.days)}[self.hook]
        if self.day:
            at = '%s, %s UTC' % (self.taken.strftime('%-d %b'), self.taken.strftime('%H:%M'))
            return {'fact': '%d earthquakes of M%s+\nin the 24 hours to %s' % (self.total, self.floor, at),
                    'question': 'how often did the Earth shake\nin the 24 hours to %s?' % at}[self.hook]
        days = max(1, round((self.qt.max() - self.qt.min()) / 86400))
        if self.floor != '2.5':
            return {'fact': '%s earthquakes of M%s+\nin %d days' % (format(self.total, ','), self.floor, days),
                    'question': 'how many big earthquakes\nin %d days? (M%s+)' % (days, self.floor)}[self.hook]
        return {'fact': '%d days of earthquakes\nin %d seconds' % (days, max(1, round(self.n / FPS))),
                'question': 'how often does\nthe Earth shake?'}[self.hook]

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; want = set(fs); ims = []
            for i in (sorted(want) if os.environ.get('CQ_SHEET_FAST') else range(max(fs) + 1)):   # CQ_SHEET_FAST=1: only the frames asked for (no trails behind the points)
                fr = self.frame(i)
                if i in want: ims.append(Image.fromarray(fr).resize((360, 640)))
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs']); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        json.dump(K.record(), open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'])


import opener as _opener
_opener.attach(Video, 'earth', lambda v: dict(scene=v.scene, count=v.count if v.count is not None and v.what else v.total if v.scene == 'flights' else None, what=v.what or {'flights': 'airliners tracked'}.get(v.scene)))      # the `opener` knob: what moves in the first 1.2 s (studio/opener.py)
_credit.attach(Video, 'earth')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 45.0)
    Video(song_dir, seed, t0, t1).render(out)
