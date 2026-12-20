"""More pictures of the real planet for earth_video.py (2026-12-19): the scenes added so a day's posts are different
things, each drawn from an open source named on screen with its own date.

  fires      every active-fire detection of 24 hours (NASA FIRMS, MODIS, confidence 30+), appearing in the order the
             satellites saw them; the counter climbs, the line under it says which country leads (Natural Earth
             borders), and the last seconds list the top three
  aurora     NOAA SWPC's OVATION forecast: the chance of aurora overhead for every degree of the planet, as a
             glowing oval over one pole (knob `pole`); each snare names a city under it and its own chance
  fireballs  every fireball US Government sensors reported (NASA/JPL CNEOS, since 1988; knob `span`: all / the last
             ten years), replayed with the biggest on the kicks: its energy in kilotons, its date, the country under it
  storms     the track of every tropical storm of the 12 months up to the newest one in NOAA's IBTrACS (the ones that
             reached 34 knots), coloured by 1-minute wind; the whole planet or one basin (knob `basin`)
  daylight   the same date in a handful of cities from the far north to the far south: hours and minutes from sunrise
             to sunset, computed from the sun's position (NOAA's solar equations), shortest first

Every number drawn is counted from the file or computed from the date. `Scenes` is mixed into earth_video.Video:
setup_<scene>() prepares, draw_<scene>() draws one frame's data and returns (sun, info), hook_<scene>() is the line
at the top. Things that stay (fire dots, storm tracks) are painted once onto `self.over`, a flat map the globe wears.
"""
import datetime as dt, gzip, json, math, os
import numpy as np, cv2
import knobs as K

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, 'earthdata')
FPS = 30
OW, OH = 4096, 2048                       # the painted map: 0.088 degrees a pixel
UTC = dt.timezone.utc
BASINS = {'NA': 'North Atlantic', 'EP': 'eastern Pacific', 'WP': 'western Pacific', 'NI': 'north Indian Ocean',
          'SI': 'south Indian Ocean', 'SP': 'South Pacific', 'SA': 'South Atlantic'}
FIRE_CONF = 30                            # FIRMS calls a MODIS detection under 30% "low confidence": not drawn, not counted
STORM_KT = 34                             # a tropical storm: 34 knots of 1-minute wind
YEAR = 365 * 86400


def unit(lat, lon):
    la, lo = np.radians(lat), np.radians(lon)
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1)


def load(path):
    with (gzip.open(path, 'rt', encoding='utf-8') if path.endswith('.gz') else open(path, encoding='utf-8')) as fh: return json.load(fh)


def when_of(t): return dt.datetime.fromtimestamp(float(t), UTC)


def day_of(when): return '%d %s' % (when.day, when.strftime('%b'))


def num(n): return format(int(n), ',')


class Countries:
    """Which country a point is in: Natural Earth's 1:50m countries drawn onto a 0.05-degree grid (small countries
    over big ones, so Lesotho is not South Africa), a point just off a coast given to the land within 0.15 degrees."""
    _one = None

    def __init__(self, path=None, w=7200):
        doc = load(path or os.path.join(DATA, 'countries.json.gz')); self.names = [c['name'] for c in doc['countries']]
        self.w, self.h = w, w // 2; grid = np.zeros((self.h, self.w), np.uint8); s = self.w / 360.0
        rings = []
        for k, c in enumerate(doc['countries']):
            for poly in c['polys']:
                a = np.array(poly[0], float); rings.append((float(np.ptp(a[:, 0]) * np.ptp(a[:, 1])), k, a))
        for _, k, a in sorted(rings, key=lambda r: -r[0]):
            cv2.fillPoly(grid, [np.round(np.stack([(a[:, 0] + 180) * s, (90 - a[:, 1]) * s], -1)).astype(np.int32)], k + 1)
        near = cv2.dilate(grid, np.ones((7, 7), np.uint8)); self.grid = np.where(grid == 0, near, grid)

    @classmethod
    def get(cls):
        if cls._one is None: cls._one = cls()
        return cls._one

    def at(self, lat, lon):
        """The index into names of each point's country, -1 at sea."""
        x = np.clip(((np.asarray(lon, float) + 180) % 360 * self.w / 360).astype(int), 0, self.w - 1)
        y = np.clip(((90 - np.asarray(lat, float)) * self.w / 360).astype(int), 0, self.h - 1)
        return self.grid[y, x].astype(int) - 1

    def name(self, lat, lon):
        k = int(self.at(np.array([lat]), np.array([lon]))[0]); return self.names[k] if k >= 0 else None


def places(path=None):
    """Cities from Natural Earth (studio/earthdata/places.json): [{name, country, lat, lon, pop}], biggest first."""
    try: return load(path or os.path.join(DATA, 'places.json'))['places']
    except (OSError, KeyError, ValueError): return []


def daylight(lat, lon, date):
    """Sunrise to sunset at a place on a UTC date, by NOAA's solar-calculator equations (the sun's upper edge on the
    horizon with standard refraction: its centre 0.833 degrees down). Returns (minutes of daylight, sunrise, sunset)
    with the two times in minutes after 00:00 UTC of that date (they may fall outside 0-1440 far from Greenwich);
    (0, None, None) when the sun does not rise, (1440, None, None) when it does not set."""
    doy = date.timetuple().tm_yday; g = 2 * math.pi / (366 if date.year % 4 == 0 and (date.year % 100 or date.year % 400 == 0) else 365) * (doy - 1)
    eq = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    dec = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g)
           - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    p = math.radians(lat); c = math.cos(math.radians(90.833)) / (math.cos(p) * math.cos(dec)) - math.tan(p) * math.tan(dec)
    if c >= 1: return 0, None, None
    if c <= -1: return 1440, None, None
    ha = math.degrees(math.acos(c)); noon = 720 - 4 * lon - eq
    return int(round(8 * ha)), noon - 4 * ha, noon + 4 * ha


def hm(minutes): return '%d h %02d min' % (minutes // 60, minutes % 60)


def clock_of(minutes): m = int(round(minutes)) % 1440; return '%02d:%02d' % (m // 60, m % 60)


def bend(n, kicks, t, size, start, end, floor, last=None, most=None):
    """A clock for replaying events (times t, sizes size) in n frames from start to end, bent so that the biggest
    (size >= floor, as many as there are kicks) land on kicks in the order they happened. Returns (the time shown in
    each frame, {kick frame: event index}). `last`: the frame the clock reaches `end` on (then it holds)."""
    last = n - 1 if last is None else last; kicks = [k for k in kicks if k < last]
    m = min(len(kicks), int((size >= floor).sum()), most if most is not None else len(kicks))
    big = sorted(int(b) for b in np.argsort(-size, kind='stable')[:m]) if m else []
    big = sorted(big, key=lambda b: t[b])
    ks = [kicks[int(round(j))] for j in np.linspace(0, len(kicks) - 1, m)] if m else []
    big = [b for b in big if start < t[b] < end]; ks = ks[len(ks) - len(big):] if big else []
    fx = [0] + list(ks) + [last]; tx = [start] + [t[b] for b in big] + [end]
    keep = [0] + [k for k in range(1, len(fx)) if fx[k] > fx[k - 1] and tx[k] > tx[k - 1]]
    clock = np.interp(np.arange(n), [fx[k] for k in keep], [tx[k] for k in keep])
    on = {fx[k]: big[k - 1] for k in keep if 0 < k <= len(big)}
    return clock, on


def mean_place(lat, lon):
    """The middle of a cloud of points on the sphere (lat, lon in degrees)."""
    v = unit(np.asarray(lat, float), np.asarray(lon, float)).mean(0); v = v / (np.linalg.norm(v) or 1)
    return math.degrees(math.asin(v[2])), math.degrees(math.atan2(v[1], v[0]))


def recent(knob, days=3, path=None):
    """What this account's earth videos took for `knob` in the last few nights (recipes.json, read only)."""
    path = path or os.path.join(os.path.dirname(HERE), 'campaigns', 'earth_data', 'recipes.json')
    since = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    try:
        with open(path) as fh: rows = json.load(fh).get('nightly') or []
    except (OSError, ValueError): return set()
    return {(e.get('knobs') or {}).get(knob) for e in rows if e.get('style') == 'earth' and (e.get('date') or '') >= since} - {None}


class Scenes:
    """The new scenes' setup, drawing and opening lines; earth_video.Video inherits them."""

    # ---------------------------------------------------------------- the painted map
    def paint_map(self):
        self.over = np.zeros((OH, OW, 3), np.uint8)

    @staticmethod
    def map_xy(lat, lon, shift=4):
        """Pixel of the painted map (fixed point, 4 fractional bits) for points in degrees."""
        f = 1 << shift
        return (np.round((np.asarray(lon, float) + 180) % 360 / 360 * OW * f).astype(np.int64), np.round((90 - np.asarray(lat, float)) / 180 * OH * f).astype(np.int64))

    def ink_of(self, ink, k, gain=1.0):
        return tuple(int(min(255, v * gain)) for v in ink[k])

    def camera_sun(self, view):
        """Light from over the camera's right shoulder: for replays of months or years, where no one moment's sun is true."""
        e, nn, c = view; v = 0.75 * c + 0.5 * e + 0.42 * nn
        return v / np.linalg.norm(v)

    # ---------------------------------------------------------------- fires (NASA FIRMS)
    def setup_fires(self):
        j = load(self.files['fires.json']); rows = [f for f in j['fires'] if f[4] < 0 or f[4] >= FIRE_CONF]
        a = np.array(rows, float); a = a[np.argsort(a[:, 2], kind='stable')]
        a = a[a[:, 2] >= a[-1, 2] - 86400]                                        # FIRMS's "24h" file holds today and yesterday: the 24 hours up to its newest detection
        self.f_lat, self.f_lon, self.f_t, self.f_frp = a[:, 0], a[:, 1], a[:, 2], a[:, 3]
        self.total = len(a); self.inst = j.get('instrument') or 'MODIS'
        C = Countries.get(); self.f_c = C.at(self.f_lat, self.f_lon); self.c_names = C.names
        counts = np.bincount(self.f_c[self.f_c >= 0], minlength=len(C.names)); order = np.argsort(-counts, kind='stable')[:3]
        self.top = [(C.names[k], int(counts[k])) for k in order if counts[k] > 0]
        t0, t1 = float(self.f_t[0]), float(self.f_t[-1]); self.first, self.taken = when_of(t0), when_of(t1)
        n = self.n; self.f_end = end = max(2, int(n * 0.84))                     # the count stands still for the last sixth: the top three
        w = self.warp(1.0, 1.5)[:end + 1]; w = w / (w[-1] or 1)
        start = t0 + 0.05 * (t1 - t0)                                             # the first hour already on the globe
        self.clock = np.full(n, t1); self.clock[:end + 1] = start + (t1 - start) * w
        self.f_frame = np.searchsorted(self.clock[:end + 1], self.f_t, 'left'); self.done = 0; self.paint_map()
        lead = self.f_c == order[0] if self.top else np.ones(len(a), bool)
        la, lo = mean_place(self.f_lat[lead], self.f_lon[lead]); la = float(np.clip(la, -35, 35))
        self.lat0, self.lon0 = la * 0.4, lo - 70.0                                # the camera turns to the leading country as the count ends
        self.way = [(0, self.lat0, self.lon0), (end, la, lo)]
        self.src = 'NASA FIRMS (%s), confidence %d+ · borders: Natural Earth' % (self.inst, FIRE_CONF)
        self.count, self.what = self.total, 'fire detections'

    def draw_fires(self, i, view, R, ink, layer, marks, labels):
        when = when_of(self.clock[i]); sun = self.sun_at(when)
        k = int(np.searchsorted(self.f_frame, i, 'right'))
        if k > self.done:
            x, y = self.map_xy(self.f_lat[self.done:k], self.f_lon[self.done:k]); rad = np.round((1.7 + np.minimum(2.6, np.sqrt(self.f_frp[self.done:k]) / 7)) * 16).astype(int)
            col = self.ink_of(ink, 1)
            for px, py, r in zip(x, y, rad): cv2.circle(self.over, (int(px), int(py)), int(r), col, -1, cv2.LINE_AA, 4)
            if i > 0:                                                               # the new ones flash as they arrive
                sx, sy, vis = self.project(unit(self.f_lat[self.done:k], self.f_lon[self.done:k]), np.ones(k - self.done), view, R)
                self.splat(layer, sx[vis], sy[vis], np.tile(ink[1] * 1.2, (int(vis.sum()), 1)), 2.4)
            self.done = k
        c = self.f_c[:k]; cnt = np.bincount(c[c >= 0], minlength=1)
        if i >= self.f_end + 6 and self.top:
            labels.append((None, None, ' · '.join('%d %s %s' % (j + 1, nm, num(v)) for j, (nm, v) in enumerate(self.top))))
        elif cnt.any():
            b = int(np.argmax(cnt)); labels.append((None, None, 'most so far: %s · %s' % (self.c_names[b], num(cnt[b]))))
        return sun, ('%s FIRE DETECTION%s' % (num(k), '' if k == 1 else 'S'), when)

    def hook_fires(self):
        to = '%s UTC, %s' % (self.taken.strftime('%H:%M'), day_of(self.taken))
        return {'fact': 'every fire NASA satellites saw\nin the 24 hours to %s' % to,
                'question': ('which country had the most\nfires seen from space?', 'where was the planet burning?\n24 hours to %s' % to)[self.ask]}[self.hook]

    # ---------------------------------------------------------------- aurora (NOAA SWPC OVATION)
    def setup_aurora(self):
        j = load(self.files['aurora.json']); g = np.array(j['grid'], np.float32)   # [lat + 90][lon 0..359], percent
        self.a_grid = g; self.a_kp = j.get('kp') or None
        t = j.get('forecast') or j.get('observed')
        try: self.taken = dt.datetime.strptime(t[:19].replace(' ', 'T'), '%Y-%m-%dT%H:%M:%S').replace(tzinfo=UTC)
        except (TypeError, ValueError): pass
        north, south = float(g[91:].max()), float(g[:90].max())
        # the pole in its dark half of the year (the oval over a sunlit ice cap does not read); both near the equinoxes
        dec = math.degrees(math.asin(float(self.sun_at(self.taken)[2]))); poles = [p for p, ok in (('north', dec < 8), ('south', dec > -8)) if ok]
        self.pole = K.pick('pole', poles, self.r, weights=[3 if p == 'north' else 1 for p in poles])
        up = self.pole == 'north'; half = g[91:] if up else g[:90]
        self.peak = int(round(float(half.max()))); py, px = np.unravel_index(int(np.argmax(half)), half.shape)
        plat = float(py + (1 if up else -90)); plon = float((px + 180) % 360 - 180)
        # the forecast as light on the globe: brighter where the chance is higher, white-green at the top of the scale
        v = np.roll(g[::-1], 180, axis=1) / 100.0                                  # row 0 = 90 N, column 0 = 180 W
        v = cv2.GaussianBlur(cv2.resize(np.pad(v, ((0, 0), (2, 2)), mode='wrap'), (1456, 724), interpolation=cv2.INTER_CUBIC), (0, 0), 2.0)[:, 8:-8]
        v = np.clip(v, 0, 1); b = v ** 0.55
        rgb = b[..., None] * np.array([70, 255, 140], np.float32) + (np.clip(v - 0.45, 0, 1) * 1.6)[..., None] * np.array([185, 0, 115], np.float32)
        self.over = np.clip(rgb, 0, 255).astype(np.uint8)
        # the cities under it: the biggest ones where the forecast gives 5% or more (else the three with the most)
        P = [dict(p, chance=int(round(float(g[int(round(p['lat'])) + 90, int(round(p['lon'])) % 360])))) for p in places() if (p['lat'] > 40) == up and abs(p['lat']) > 40]
        hot = sorted([p for p in P if p['chance'] >= 5], key=lambda p: -p['pop'])[:6] or sorted(P, key=lambda p: (-p['chance'], -p['pop']))[:3]
        self.a_cities = sorted(hot, key=lambda p: p['chance'])                      # the highest chance last
        marks = self.snares[:] if len(self.snares) >= len(self.a_cities) else list(np.linspace(self.n * 0.12, self.n * 0.85, len(self.a_cities)).astype(int))
        pick = [marks[int(round(q))] for q in np.linspace(0, len(marks) - 1, len(self.a_cities))] if self.a_cities else []
        self.a_at = sorted(set(int(f) for f in pick)); self.a_cities = self.a_cities[len(self.a_cities) - len(self.a_at):]
        self.lat0 = (62.0 if up else -62.0) + self.r.uniform(-4, 4); self.lon0 = plon - (14 if self.spin == 'slow' else 30)
        self.scale = 1.12
        self.src = 'NOAA SWPC OVATION forecast for %s UTC · cities: Natural Earth' % self.taken.strftime('%H:%M')
        self.a_ask = self.a_cities[-1]['name'] if self.a_cities else None

    def draw_aurora(self, i, view, R, ink, layer, marks, labels):
        sun = self.sun_at(self.taken); self.over_gain = 0.85 + 0.35 * float(self.kick[i])
        last = [k for k, f in enumerate(self.a_at) if f <= i]
        if last:
            p = self.a_cities[last[-1]]; fl = float(self.snare[i])
            sx, sy, vis = self.project(unit(np.array([p['lat']]), np.array([p['lon']])), np.ones(1), view, R)
            if vis[0]:
                cv2.circle(marks, (int(sx[0] * 4), int(sy[0] * 4)), int(4 * (9 + 5 * fl)), (255.0, 255.0, 255.0), 3, cv2.LINE_AA, 2)
                labels.append((sx[0], sy[0], p['name']))
            labels.append((None, None, '%s · %d%% chance overhead' % (p['name'], p['chance'])))
        kp = ' · KP %s' % ('%.2f' % self.a_kp['kp']).rstrip('0').rstrip('.') if self.a_kp else ''
        return sun, ('AURORA CHANCE UP TO %d%%%s' % (self.peak, kp), 'FORECAST FOR %s' % self.taken.strftime('%d %b %Y  %H:%M UTC').upper())

    def hook_aurora(self):
        at = '%s UTC, %s' % (self.taken.strftime('%H:%M'), day_of(self.taken)); light = 'northern' if self.pole == 'north' else 'southern'
        q = ('where were the %s lights\nat %s?' % (light, at), 'was the aurora over %s\nat %s?' % (self.a_ask, at) if self.a_ask else None)
        return {'fact': 'the %s lights forecast\nfor %s' % (light, at), 'question': q[self.ask] or q[0]}[self.hook]

    # ---------------------------------------------------------------- fireballs (NASA/JPL CNEOS)
    def setup_fireballs(self):
        j = load(self.files['fireballs.json']); a = np.array([[b[0], b[1], b[2], b[3]] for b in j['balls']], float); a = a[np.argsort(a[:, 0], kind='stable')]
        self.span = K.pick('span', ['all', 'decade'], self.r, weights=[2, 1])
        newest = float(a[-1, 0]); self.taken = when_of(newest)
        if self.span == 'decade':
            cut = when_of(newest); cut = cut.replace(year=cut.year - 10, day=min(cut.day, 28)).timestamp(); a = a[a[:, 0] >= cut]
        self.b_t, self.b_lat, self.b_lon, self.b_kt = a[:, 0], a[:, 1], a[:, 2], a[:, 3]
        self.total = len(a); self.first = when_of(a[0, 0])
        n = self.n; self.b_end = end = max(2, int(n * 0.9)); t0 = float(a[0, 0])
        start = t0 + 0.04 * (newest - t0)
        self.clock, self.big = bend(n, self.kicks, self.b_t, self.b_kt, start, newest, 1.0, last=end, most=max(3, int(n / FPS / 1.5)))   # the biggest (a kiloton and up) on kicks, one every second and a half at most
        self.b_frame = np.searchsorted(self.clock[:end + 1], self.b_t, 'left'); self.b_frame[self.b_t >= self.clock[end]] = end
        for f, b in self.big.items(): self.b_frame[b] = f
        self.b_order = np.argsort(self.b_frame, kind='stable'); self.b_sorted = self.b_frame[self.b_order]; self.done = 0; self.paint_map()
        C = Countries.get(); self.b_where = {b: C.name(self.b_lat[b], self.b_lon[b]) for b in self.big.values()}
        self.b_U = unit(self.b_lat, self.b_lon)
        self.lat0, self.lon0 = 15.0, self.r.uniform(-180, 180)
        way = []
        for f in sorted(self.big, key=lambda f: -self.b_kt[self.big[f]]):         # the globe turns to face the biggest, at least two seconds apart
            if len(way) < 6 and all(abs(f - g) >= 2 * FPS for g, _, _ in way) and f > FPS:
                way.append((f, float(np.clip(self.b_lat[self.big[f]], -35, 35)), float(self.b_lon[self.big[f]])))
        if way: self.lon0 = min(way)[2] - 60
        self.way = [(0, self.lat0, self.lon0)] + sorted(way)
        self.src = 'fireballs reported by US Government sensors · NASA/JPL CNEOS'
        self.count, self.what = self.total, 'fireballs reported'

    def draw_fireballs(self, i, view, R, ink, layer, marks, labels):
        when = when_of(self.clock[i]); sun = self.camera_sun(view)
        k = int(np.searchsorted(self.b_sorted, i, 'right'))
        if k > self.done:
            for b in self.b_order[self.done:k]:
                x, y = self.map_xy(self.b_lat[b], self.b_lon[b]); r = 3.6 + 2.4 * max(0.0, math.log10(max(self.b_kt[b], 0.05)) + 1.3)
                cv2.circle(self.over, (int(x), int(y)), int(r * 16), self.ink_of(ink, 1, 1.0), -1, cv2.LINE_AA, 4)
            self.done = k
        shown = self.b_order[:k]; age = (i - self.b_frame[shown]) / FPS; live = shown[age < 1.3]
        if len(live):
            sx, sy, vis = self.project(self.b_U[live], np.ones(len(live)), view, R)
            for j, b in enumerate(live):
                if not vis[j]: continue
                a = (i - self.b_frame[b]) / FPS; kt = self.b_kt[b]; life = 1.3 if kt >= 1 else 0.5
                if a >= life: continue
                rr = (5 + 46 * a) * (0.8 + 0.45 * max(0.0, math.log10(max(kt, 0.1)) + 1)) * R / 455 if kt >= 1 else (4 + 18 * a) * R / 455
                cv2.circle(layer, (int(sx[j] * 4), int(sy[j] * 4)), int(rr * 4), tuple(float(v) * (1 - a / life) * (1.4 if kt >= 1 else 0.7) for v in ink[2]), 3 if kt >= 1 else 2, cv2.LINE_AA, 2)
                if a < 0.2: cv2.circle(layer, (int(sx[j] * 4), int(sy[j] * 4)), int((7 if kt >= 1 else 4) * R / 455 * 4), tuple(float(v) * 1.5 for v in ink[1]), -1, cv2.LINE_AA, 2)
        near = [f for f in self.big if 0 <= i - f < FPS * 1.6]
        if near:
            b = self.big[max(near)]; d = when_of(self.b_t[b]); kt = self.b_kt[b]; s = ('%.0f' if kt >= 10 else '%.1f') % kt
            sx, sy, vis = self.project(self.b_U[b][None], np.ones(1), view, R)
            if vis[0]: labels.append((sx[0], sy[0], '%s kt' % s))
            labels.append((None, None, '%s kt of TNT · %d %s %d%s' % (s, d.day, d.strftime('%b'), d.year, ' · over %s' % self.b_where[b] if self.b_where.get(b) else '')))
        return sun, ('%s FIREBALL%s REPORTED' % (num(k), '' if k == 1 else 'S'), when.strftime('%b %Y').upper())

    def hook_fireballs(self):
        secs = max(1, round(self.n / FPS)); since = 'since %d' % self.first.year if self.span == 'all' else 'in 10 years'
        q = ('how often does a space rock\nexplode over Earth?', 'how many space rocks blew up\nover Earth %s?' % since)
        return {'fact': '%s fireballs %s,\nin %d seconds' % (num(self.total), since, secs), 'question': q[self.ask]}[self.hook]

    # ---------------------------------------------------------------- tropical storms (NOAA IBTrACS)
    def setup_storms(self):
        j = load(self.files['storms.json']); newest = float(j.get('newest') or max(s['pts'][-1][0] for s in j['storms'])); t0 = newest - YEAR
        S = []
        for s in j['storms']:
            pts = [p for p in s['pts'] if p[0] >= t0]; winds = [p[3] for p in pts if p[3] is not None]
            if len(pts) >= 2 and winds and max(winds) >= STORM_KT: S.append(dict(s, pts=pts, peak=max(winds)))
        by = {}
        for s in S: by[s['basin']] = by.get(s['basin'], 0) + 1
        opts = ['world'] + [b for b in BASINS if by.get(b, 0) >= 5]; old = recent('basin'); fresh = [o for o in opts if o not in old] or opts
        self.basin = K.pick('basin', fresh, self.r, weights=[2 if o == 'world' else 1 for o in fresh])
        if self.basin != 'world': S = [s for s in S if s['basin'] == self.basin]
        self.S = S; self.total = len(S); self.taken = when_of(newest); self.first = when_of(t0)
        for s in S:
            a = np.array([[p[0], p[1], p[2], -1 if p[3] is None else p[3]] for p in s['pts']], float)
            s['t'], s['lat'], s['lon'], s['w'] = a[:, 0], a[:, 1], a[:, 2], a[:, 3]; s['U'] = unit(a[:, 1], a[:, 2]); s['done'] = 0
            k = int(np.argmax(a[:, 3])); s['peak_at'] = k; s['nice'] = s['name'].strip().title() if s['name'].strip().upper() not in ('', 'NOT_NAMED', 'UNNAMED') else 'unnamed'
        n = self.n; self.s_end = end = max(2, int(n * 0.9))
        pt = np.array([s['t'][s['peak_at']] for s in S]); pk = np.array([s['peak'] for s in S], float)
        self.clock, self.big = bend(n, self.kicks, pt, pk, max(t0 + 0.04 * YEAR, min(s['t'][0] for s in S) + 2 * 86400), newest, 96.0, last=end, most=max(3, int(n / FPS / 1.5)))   # the storms of 96 knots and more peak on the kicks
        self.paint_map(); self.s_start = np.array([s['t'][0] for s in S])
        if self.basin == 'world':
            way = []
            for f in sorted(self.big, key=lambda f: -pk[self.big[f]]):
                s = S[self.big[f]]
                if len(way) < 6 and all(abs(f - g) >= 2 * FPS for g, _, _ in way) and f > FPS:
                    way.append((f, float(np.clip(s['lat'][s['peak_at']], -30, 30)), float(s['lon'][s['peak_at']])))
            first = S[int(np.argmin(self.s_start))]; self.lat0, self.lon0 = float(np.clip(first['lat'][0], -25, 25)), float(first['lon'][0])
            self.way = [(0, self.lat0, self.lon0)] + sorted(way)
        else:
            self.lat0, self.lon0 = mean_place(np.concatenate([s['lat'] for s in S]), np.concatenate([s['lon'] for s in S])); self.scale = 1.3
            self.way = [(0, self.lat0, self.lon0), (n, self.lat0, self.lon0)]       # held on the basin
        self.src = 'NOAA IBTrACS v4 (newest tracks provisional) · 1-minute wind, storms reaching %d kt' % STORM_KT
        self.count, self.what = self.total, 'tropical storms'

    @staticmethod
    def wind_ink(w): return 4 if w < 0 else 0 if w < 64 else 1 if w < 96 else 2

    def draw_storms(self, i, view, R, ink, layer, marks, labels):
        t = float(self.clock[i]); when = when_of(t); sun = self.camera_sun(view); begun = 0
        for s in self.S:
            if s['t'][0] > t: continue
            begun += 1; k = int(np.searchsorted(s['t'], t, 'right'))
            if k > s['done']:
                a = max(0, s['done'] - 1); x, y = self.map_xy(s['lat'][a:k], s['lon'][a:k])
                for q in range(len(x) - 1):
                    if abs(int(x[q + 1]) - int(x[q])) > OW * 8: continue           # across the date line: not a stroke over the whole map
                    w = max(s['w'][a + q], s['w'][a + q + 1]); c = self.wind_ink(w)
                    if c == 4: continue                                             # no 1-minute wind for this stretch: not drawn in a colour it has not earned
                    cv2.line(self.over, (int(x[q]), int(y[q])), (int(x[q + 1]), int(y[q + 1])), self.ink_of(ink, c), 3 if c < 2 else 5, cv2.LINE_AA, 4)
                s['done'] = k
            if k < len(s['t']) and i < self.s_end:                                 # still going: its head, glowing
                sx, sy, vis = self.project(s['U'][k - 1][None], np.ones(1), view, R)
                if vis[0]:
                    c = self.wind_ink(s['w'][k - 1]); col = tuple(float(v) * 1.3 for v in ink[c])
                    cv2.circle(marks, (int(sx[0] * 4), int(sy[0] * 4)), int(4 * (5 + 3 * self.kick[i])), col, -1, cv2.LINE_AA, 2)
                    cv2.circle(layer, (int(sx[0] * 4), int(sy[0] * 4)), 4 * 12, tuple(float(v) * 0.6 for v in ink[c]), -1, cv2.LINE_AA, 2)
        near = [f for f in self.big if 0 <= i - f < FPS * 1.6]
        if near:
            s = self.S[self.big[max(near)]]; k = s['peak_at']; d = when_of(s['t'][k])
            sx, sy, vis = self.project(s['U'][k][None], np.ones(1), view, R)
            if vis[0]: labels.append((sx[0], sy[0], s['nice']))
            labels.append((None, None, '%s · peak %d kt (%d mph) · %d %s' % (s['nice'], s['peak'], round(s['peak'] * 1.15078), d.day, d.strftime('%b'))))
        else:
            labels.append((None, None, [('under 64 kt', 0), ('  ·  ', None), ('64+ kt', 1), ('  ·  ', None), ('96+ kt', 2)]))
        return sun, ('%s TROPICAL STORM%s' % (num(begun), '' if begun == 1 else 'S'), when.strftime('%d %b %Y').upper())

    def hook_storms(self):
        to = '%s %d' % (day_of(self.taken), self.taken.year)
        if self.basin == 'world':
            return {'fact': 'every tropical storm tracked\nin the 12 months to %s' % to,
                    'question': ('how many tropical storms does\nthe planet make in a year?', 'where do the big storms go?\n12 months to %s' % to)[self.ask]}[self.hook]
        name = BASINS[self.basin]; the = 'the '
        return {'fact': 'every tropical storm of %s%s,\n12 months to %s' % (the, name, to),
                'question': ('a year in %s%s:\nhow many tropical storms?' % (the, name), 'where did the storms of\n%s%s go this year?' % (the, name))[self.ask]}[self.hook]

    # ---------------------------------------------------------------- daylight (computed)
    def setup_daylight(self):
        day = self.taken.date(); self.date = dt.datetime(day.year, day.month, day.day, tzinfo=UTC)
        bands = [(66.6, 90), (58, 66.6), (45, 58), (25, 45), (-15, 25), (-40, -15), (-60, -40)]
        want = int(np.clip(self.n / FPS / 1.7, 4, 7)); P = places(); stops = []
        keep = bands if want >= 7 else [bands[k] for k in sorted({0, 6, 4, 2, 1, 5, 3}, key=[0, 6, 4, 2, 1, 5, 3].index)[:want]]
        for lo, hi in keep:
            opts = [p for p in P if lo <= p['lat'] < hi and p['pop'] >= (15000 if abs(lo) >= 58 or hi <= -40 else 1500000)]
            if not opts: continue
            p = self.r.choices(opts, weights=[p['pop'] ** 0.5 for p in opts])[0]
            m, rise, sset = daylight(p['lat'], p['lon'], self.date); stops.append(dict(p, mins=m, rise=rise, set=sset))
        stops.sort(key=lambda p: p['mins']); self.stops = stops; self.total = len(stops)
        n = self.n; marks = self.kicks or list(range(0, n, FPS)); gap = n * 0.9 / max(1, len(stops)); self.d_at = []
        for k in range(len(stops)):
            want_f = int(k * gap); f = 0 if k == 0 else min(marks, key=lambda m: abs(m - want_f))
            self.d_at.append(f if not self.d_at or f > self.d_at[-1] + FPS * 0.8 else int(want_f))
        way = []
        for k, p in enumerate(stops):                                               # arrive, hold on the city, then move to the next
            f = self.d_at[k]; nxt = self.d_at[k + 1] if k + 1 < len(stops) else n; la = float(np.clip(p['lat'], -48, 48))
            way += [(f, la, p['lon']), (int(f + 0.55 * (nxt - f)), la, p['lon'])]
        self.way = way; self.lat0, self.lon0 = way[0][1], way[0][2]
        self.src = "computed from the sun's position (NOAA solar equations) · cities: Natural Earth"

    def draw_daylight(self, i, view, R, ink, layer, marks, labels):
        e, nn, c = view; lon = math.degrees(math.atan2(c[1], c[0]))                # the sun stands over the camera's own meridian: every city is seen at its noon
        sun = self.sun_at(self.date + dt.timedelta(minutes=720 - 4 * lon))
        k = max(j for j, f in enumerate(self.d_at) if f <= i); p = self.stops[k]
        sx, sy, vis = self.project(unit(np.array([p['lat']]), np.array([p['lon']])), np.ones(1), view, R)
        if vis[0]:
            a = min(1.0, (i - self.d_at[k]) / 6.0) if k else 1.0
            cv2.circle(marks, (int(sx[0] * 4), int(sy[0] * 4)), int(4 * (10 + 14 * (1 - a) + 4 * self.kick[i])), tuple(float(v) * 1.3 for v in ink[2]), 4, cv2.LINE_AA, 2)
            cv2.circle(marks, (int(sx[0] * 4), int(sy[0] * 4)), 4 * 4, tuple(float(v) * 1.3 for v in ink[2]), -1, cv2.LINE_AA, 2)
            labels.append((sx[0], sy[0], p['name']))
        where = '%s · %.1f° %s' % (p['country'], abs(p['lat']), 'N' if p['lat'] >= 0 else 'S')
        labels.append((None, None, where + ('' if p['rise'] is not None else ' · the sun does not rise' if p['mins'] == 0 else ' · the sun does not set')))
        return sun, ('%s · %s' % (p['name'].upper(), hm(p['mins']).upper()), 'OF DAYLIGHT ON %s' % self.date.strftime('%d %b %Y').upper())

    def hook_daylight(self):
        d = day_of(self.date)
        return {'fact': 'the same day, %s:\n%d cities, %d lengths of daylight' % (d, self.total, len({p['mins'] for p in self.stops})),
                'question': ('how long is the day\non %s?' % d, 'how much daylight did\n%s bring?' % d)[self.ask]}[self.hook]
