#!/usr/bin/env python3
"""earth.data.live, style `track`: one day of the space station, its ground track weaving round a turning Earth.

    python studio/track_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/track_video.py SONG_DIR SEED SHEET.png --frames 0,150,300

Why (docs/brain/reviews/2026-12-16-page-formats.md): the page's three scenes (flights, quakes, satellites) all sit at a
median of 160-190 views with half the viewers gone in the first seconds; each is a snapshot that moves. This is the
page's sand garden: one continuous process (the station painting its path onto the planet), readable at once (a dot,
a line, a globe and "one day of the space station"), a payoff (24 hours: the last of 15.5 laps closes the weave between
51.6 N and 51.6 S) and a seam-free loop (the last 9 frames fade into frame 0).

The orbit is worked out, not looked up: a circular orbit tilted 51.6 degrees, one lap every 92.9 minutes, the Earth
turning under it once a sidereal day and the orbit's plane drifting west 5 degrees a day, which moves each lap's
equator crossing about 23.6 degrees west at 92.9 minutes (NASA's ISS orbit tutorial, eol.jsc.nasa.gov/Tools/orbitTutorial.htm:
51.6 degrees, 90-93 minutes a lap, 15.5-15.9 laps a day, ~22.9 degrees a lap at the lower orbit it was written for). The
camera stays fixed in space, so the orbit is a fixed ring and the Earth turns inside it once over the video, carrying
the painted track round. The clock is the song's: one lap takes a whole number of beats, so every equator crossing
going north lands on a beat, where the lap counter steps and the new lap takes the next colour. Coastlines: Natural
Earth 1:110m (public domain), studio/earthdata/110m_land.geojson.

**2026-12-21 review: `subject`.** The page's best style (median 1,765 views, n=9, every post over 1,600) was one
satellite over and over at four a night. The same picture now follows whatever draws a line on the planet (SUBJECTS):
the ISS, Hubble, China's station, both stations at once, Landsat 9 (pole to pole), Japan's Michibiki (a figure 8), the point under the noon sun
through a year (another figure 8) and magnetic north since 1590. Satellites are flown with SGP4 on CelesTrak's elements
(studio/earthdata.py, fetched daily) over the 24 hours up to the moment the elements were taken, so every line has
already happened; date and source are on screen. Without the elements (a test, a dead release) only the ISS is offered,
on the worked-out orbit above, and the screen says so.

Knobs: subject, palette (night, blueprint, paper), ink (rainbow: a colour a lap / single). Exits 3 (no video) when a day
will not fit (under 8 s).
"""
import datetime as dt, json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
CX, CY, R = 540, 900, 420                       # the globe
TW, TH = 4096, 2048                             # the Earth's texture (equirectangular)
INC = math.radians(51.6)                        # the orbit's tilt (NASA)
PERIOD = 92.9                                   # minutes a lap
SIDEREAL = 1436.07                              # minutes for one turn of the Earth
NODAL = -5.0                                    # degrees a day the orbit's plane drifts (westward)
DAY = 1440.0
LAPS = DAY / PERIOD                             # 15.5
TILT = math.radians(24)                         # the north pole leans toward us
FADE, HOLD = 9, 1.5
PALETTES = {'night': dict(bg=(3, 5, 12), ocean=(10, 22, 48), land=(36, 56, 78), coast=(110, 170, 210), text=(236, 242, 255), dim=(130, 150, 180), atmo=(80, 150, 255), one=(255, 210, 90)),
            'blueprint': dict(bg=(8, 24, 58), ocean=(18, 50, 108), land=(34, 78, 146), coast=(205, 228, 255), text=(240, 246, 255), dim=(150, 180, 225), atmo=(150, 200, 255), one=(255, 255, 255)),
            'paper': dict(bg=(240, 234, 222), ocean=(222, 214, 196), land=(196, 184, 160), coast=(90, 78, 64), text=(34, 30, 26), dim=(110, 100, 90), atmo=(200, 180, 150), one=(200, 50, 40))}
LINES = ['one day of the space station', 'the ISS, one full day, every lap', 'where the space station goes in 24 hours']

# What draws the line. `sats`: the NORAD numbers flown (the first one still in the file for a list of spares). view
# 'space': the camera stands still and the Earth turns under the orbit, so a line that never closes weaves; view
# (lat, lon): the camera hangs over that place, so a line that closes draws a shape. `end`: what the finished line
# shows, its numbers read off the line itself.
SUBJECTS = {
    'iss':       dict(sats=[[25544]], names=['ISS'], view='space', lines=LINES, end='every lap between {n} N and {s} S'),
    'hubble':    dict(sats=[[20580]], names=['Hubble'], view='space', lines=['where Hubble goes in 24 hours', 'one day of the Hubble telescope'], end='it never leaves {n} N to {s} S'),
    'tiangong':  dict(sats=[[48274]], names=['Tiangong'], view='space', lines=["one day of China's space station", 'where Tiangong goes in 24 hours'], end='every lap between {n} N and {s} S'),
    'stations':  dict(sats=[[25544], [48274]], names=['ISS', 'Tiangong'], view='space', lines=['both space stations, one full day', 'ISS vs Tiangong, one full day'], end='ISS reaches {n} N, Tiangong {n2} N'),
    'landsat':   dict(sats=[[49260]], names=['Landsat 9'], view='space', lines=['this satellite photographs all of Earth', 'one day of a satellite that maps the Earth'], end='16 days of this covers the planet'),
    'michibiki': dict(sats=[[42738, 49336, 42965]], names=['Michibiki'], view=(10, 133), lines=['Japan to Australia: a satellite drawing an 8', 'why does this satellite draw an 8?'], end='one lap takes one day, so the line closes'),
    # 2026-12-27, after the station on paper passed 11,000: more of what moves in a way nobody expects
    'starlink':  dict(sats='train', names=['Starlink'], view='space', lines=['{k} Starlinks, launched together', 'one Starlink launch, one full day'], end='{k} satellites, {t} laps in a day'),
    'gps':       dict(sats=[[62339, 55268], [48859, 46826], [45854, 44506], [43873, 41328], [40730, 40534], [39741, 39166]], names=['GPS'], view='space', lines=['your phone finds you with these', 'six GPS satellites, one full day'], end='two laps a day, back where they began'),
    'sun':       dict(sats=[], names=['noon sun'], view=(2, 3), zoom=1.6, lines=['where the noon sun is straight overhead', 'the sun at noon UTC, every day of a year'], end='the tilt and the oval orbit draw this 8'),
    'pole':      dict(sats=[], names=['magnetic north'], view=(74, -100), zoom=1.9, lines=['magnetic north will not stay still', 'where magnetic north has been since {y0}'], end='{km} km of wandering since {y0}'),
}
ODDS = {'iss': 3, 'stations': 2, 'starlink': 2}


def _open(p):
    with open(p, errors='ignore') as fh: return fh.read()


def elements():
    """({NORAD number: the two lines}, when they were taken) from the day's CelesTrak file, or ({}, None)."""
    try:
        import earthdata, sgp4.api                                              # noqa: F401 (no sgp4: no satellites)
        p = os.path.join(earthdata.CACHE, 'tle.txt')
        if not os.path.exists(p):
            if os.environ.get('CQ_EARTH_SAMPLE'): return {}, None
            p = earthdata.pull()['tle.txt']
        rows = [l.rstrip() for l in _open(p).splitlines()]
        taken = dt.datetime.strptime(json.loads(_open(earthdata.LATEST))['tle.txt']['taken'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=dt.timezone.utc)
    except Exception as e:
        print('no orbital elements (%s): the worked-out ISS orbit' % e); return {}, None
    out = {}
    for a, b in zip(rows, rows[1:]):
        if a.startswith('1 ') and b.startswith('2 ') and a[2:7].strip().isdigit(): out[int(a[2:7])] = (a, b)
    TRAIN[:] = train(rows); return out, taken


TRAIN = []                                      # the catalogue numbers of one Starlink launch still flying in a line


def train(rows, most=30):
    """Of the newest Starlink launches, the one that still flies closest together: its satellites, front to back."""
    g = {}
    for n, a, b in zip(rows, rows[1:], rows[2:]):
        if n.startswith('STARLINK') and a.startswith('1 ') and b.startswith('2 '): g.setdefault(a[9:14], []).append(((float(b[34:42]) + float(b[43:51])) % 360, float(b[52:63]), int(a[2:7])))
    best = None
    for k in sorted(g, key=lambda k: (int('20' + k[:2]), int(k[2:])), reverse=True)[:10]:
        v = sorted(g[k]); 
        if len(v) < 15: continue
        u = [x[0] for x in v]; gaps = [(u[(i + 1) % len(u)] - u[i]) % 360 for i in range(len(u))]; i = max(range(len(u)), key=lambda i: gaps[i]); span = 360 - gaps[i]; v = (v[i + 1:] + v[:i + 1])[::-1]
        if best is None or span < best[0]: best = (span, [x[2] for x in v[:most]])
    return best[1] if best and best[0] < 200 else []


def flown(two, t0, minutes):
    """Latitude and longitude (degrees, geocentric) of a satellite `minutes` after t0, by SGP4."""
    from sgp4.api import Satrec
    jd = t0.timestamp() / 86400 + 2440587.5 + np.atleast_1d(np.asarray(minutes, float)) / 1440
    j0 = np.floor(jd - 0.5) + 0.5; e, p, _ = Satrec.twoline2rv(*two).sgp4_array(j0, jd - j0)
    if np.any(e): raise ValueError('sgp4 could not fly it')
    g = np.radians((280.46061837 + 360.98564736629 * (jd - 2451545.0)) % 360)
    lon = np.degrees(np.arctan2(p[:, 1], p[:, 0]) - g)
    return np.degrees(np.arcsin(p[:, 2] / np.linalg.norm(p, axis=1))), (lon + 180) % 360 - 180


def under_sun(year, days):
    """Latitude and longitude of the point under the sun at noon UTC, `days` after 1 January (the Astronomical
    Almanac's low-precision sun, good to about 0.01 degrees)."""
    n = dt.datetime(year, 1, 1, 12, tzinfo=dt.timezone.utc).timestamp() / 86400 + 2440587.5 - 2451545.0 + np.asarray(days, float)
    L = np.radians((280.460 + 0.9856474 * n) % 360); g = np.radians((357.528 + 0.9856003 * n) % 360)
    lam = L + np.radians(1.915) * np.sin(g) + np.radians(0.020) * np.sin(2 * g); eps = np.radians(23.439 - 4e-7 * n)
    ra = np.arctan2(np.cos(eps) * np.sin(lam), np.cos(lam))
    return np.degrees(np.arcsin(np.sin(eps) * np.sin(lam))), -((np.degrees(L - ra) + 180) % 360 - 180)


def poles():
    """[(year, lat, lon)] of the north magnetic dip pole (NOAA NCEI, scripts/fetch_duel_data.py north_pole), or []."""
    try: return [tuple(r) for r in json.loads(_open(os.path.join(HERE, 'data', 'north_pole.json')))['rows']]
    except (OSError, ValueError, KeyError): return []


def font(size, bold=True):
    for p in ((os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'),) if bold else ()) + (os.path.join(REPO, 'fonts', 'Figtree.ttf'), '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def hsv(h, s, v):
    c = cv2.cvtColor(np.uint8([[[int((h % 1) * 180) % 180, int(s * 255), int(v * 255)]]]), cv2.COLOR_HSV2RGB)[0, 0]
    return tuple(int(x) for x in c)


def ground(tmin, lon0):
    """Latitude and Earth-fixed longitude (degrees) of the station tmin minutes after it crossed the equator going north at lon0."""
    u = 2 * math.pi * np.asarray(tmin, float) / PERIOD
    lat = np.degrees(np.arcsin(math.sin(INC) * np.sin(u)))
    node = lon0 + NODAL * np.asarray(tmin) / DAY - 360.0 * np.asarray(tmin) / SIDEREAL
    lon = node + np.degrees(np.arctan2(math.cos(INC) * np.sin(u), np.cos(u)))
    return lat, (lon + 180) % 360 - 180


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0 = t0; self.seed = seed
        r = random.Random(seed); song = json.loads(_open(os.path.join(song_dir, 'song.json')))
        self.palette = K.pick('palette', ['night', 'night', 'blueprint', 'paper'], r); self.ink = K.pick('ink', ['rainbow', 'rainbow', 'single'], r)
        self.P = PALETTES[self.palette]
        self.els, self.taken = elements(); offer = self.offered()
        self.subject = K.pick('subject', offer, random.Random(seed * 31 + 7), weights=[ODDS.get(o, 1) for o in offer])   # its own dice
        self.S = SUBJECTS[self.subject]
        a = audio.load(self.slug, t0, min(t1, t0 + 16.5)); n = a['n']
        rr = random.Random(seed * 5 + 1); self.lon0 = rr.uniform(-180, 180)
        spb = a['spb'] * FPS; self.start = self.first = float(a['beats'][0][1]) if a['beats'] else 0.0
        self.lead = int(0.4 * FPS)
        avail = n - self.first - HOLD * FPS - FADE
        if avail < 5.5 * FPS: print('not rendered: %.1f s is too short' % (n / FPS)); sys.exit(3)
        self.tracks()
        # many laps: one takes a whole number of beats (half beats if need be), so each new lap starts on a beat; a line
        # of one or two laps, a year or four centuries ends on one: the most whole beats that fit, up to 11 s
        laps = self.total / self.period
        if laps > 4:
            m = math.floor(avail / (laps * spb))
            while m < 1 and spb > 8: spb /= 2; m = math.floor(avail / (laps * spb))
            if m < 1: print('not rendered: a day does not fit in %.1f s' % (n / FPS)); sys.exit(3)
            self.lap = m * spb
        else: self.lap = math.floor(min(avail, 11 * FPS) / spb) * spb / laps
        self.t_end = self.start + laps * self.lap                                 # the frame the line is done
        self.n = int(min(n, math.ceil(self.t_end + HOLD * FPS + FADE))); self.t1 = t0 + self.n / FPS
        if self.n < 8 * FPS: print('not rendered: %.1f s is too short' % (self.n / FPS)); sys.exit(3)
        self.title = song.get('title', self.slug); self.credit = '♪ %s – Close Quarters' % self.title
        self.line = r.choice(self.S['lines']).format(**self.facts)
        self.kick = audio.hits(a['kicks'], self.n, decay=6.0) if len(a.get('kicks', [])) else np.zeros(self.n)
        self.base = self.texture(); self.trail = np.zeros((TH, TW), np.float32); self.trail_col = np.zeros((TH, TW, 3), np.float32)
        self.drawn = -1e9; self.sphere()

    # ------------------------------------------------------------ what is drawn: every line as minutes -> (lat, lon)
    def offered(self):
        have = lambda spares: any(x in self.els for x in spares)
        out = [k for k, v in SUBJECTS.items() if v['sats'] and (len(TRAIN) > 14 if v['sats'] == 'train' else all(have(x) for x in v['sats']))] or ['iss']
        return out + ['sun'] + (['pole'] if poles() else [])

    def tracks(self):
        """The points of every line, the clock (`total` minutes, `period` a lap), and the numbers the end line quotes."""
        self.total, self.period, self.real = DAY, PERIOD, False; self.facts = {}
        if self.subject == 'sun':
            self.year = (self.taken or dt.datetime.now(dt.timezone.utc)).year; self.total = self.period = 365.0
            self.ts = np.linspace(0, 365, 1461); self.pts = [under_sun(self.year, self.ts)]
        elif self.subject == 'pole':
            rows = poles(); y, la, lo = (np.array(v, float) for v in zip(*rows)); lo = np.degrees(np.unwrap(np.radians(lo)))
            self.total = self.period = float(y[-1] - y[0]); self.ts = np.linspace(0, self.total, 2 * int(self.total) + 1)
            la, lo = np.interp(self.ts, y - y[0], la), np.interp(self.ts, y - y[0], lo)
            p = np.radians(np.stack([la, lo])); c = np.sin(p[0, 1:]) * np.sin(p[0, :-1]) + np.cos(p[0, 1:]) * np.cos(p[0, :-1]) * np.cos(np.diff(p[1]))
            km = 6371 * np.arccos(np.clip(c, -1, 1)).sum()
            self.facts = dict(y0=int(y[0]), y1=int(y[-1]), km=f'{int(round(km, -2)):,}'); self.pts = [(la, (lo + 180) % 360 - 180)]
        else:
            self.ts = np.arange(0, DAY + 0.01, 0.25); two = [next((self.els[x] for x in sp if x in self.els), None) for sp in ([[x] for x in TRAIN] if self.S['sats'] == 'train' else self.S['sats'])]
            if all(two):
                self.real = True; self.begin = self.taken - dt.timedelta(days=1)
                self.period = DAY / float(two[0][1][52:63]); self.pts = [flown(t, self.begin, self.ts) for t in two]
            else: self.pts = [ground(self.ts, self.lon0)]
            la = self.pts[0][0]
            self.facts = dict(n='%.1f°' % la.max(), s='%.1f°' % -la.min(), n2='%.1f°' % self.pts[-1][0].max(), k=len(self.pts), t=int(self.total / self.period))
        self.view = self.S['view']; self.R = R * self.S.get('zoom', 1.0); self.tilt = TILT; self.mid = None
        if self.view != 'space':
            la, lo = self.view
            if lo is None: lo = float(self.pts[0][1][int(np.argmax(self.pts[0][0]))])
            self.tilt = math.radians(la); self.mid = lo
        elif self.real: self.lon0 = float(self.pts[0][1][0])

    def at(self, k, t):
        """Line k at minute t: (lat, lon)."""
        la, lo = self.pts[k]; i = int(np.clip(np.searchsorted(self.ts, t), 1, len(self.ts) - 1))
        u = min(max((t - self.ts[i - 1]) / (self.ts[i] - self.ts[i - 1]), 0), 1); d = (lo[i] - lo[i - 1] + 180) % 360 - 180
        return la[i - 1] + u * (la[i] - la[i - 1]), lo[i - 1] + u * d

    # ------------------------------------------------------------ the planet
    def texture(self):
        t = np.empty((TH, TW, 3), np.uint8); t[:] = self.P['ocean']
        g = json.loads(_open(os.path.join(HERE, 'earthdata', '110m_land.geojson')))
        polys = []
        for f in g['features']:
            geom = f['geometry']; parts = [geom['coordinates']] if geom['type'] == 'Polygon' else geom['coordinates']
            for poly in parts:
                ring = np.array(poly[0], float)
                polys.append(np.stack([(ring[:, 0] + 180) / 360 * TW, (90 - ring[:, 1]) / 180 * TH], 1).astype(np.int32))
        cv2.fillPoly(t, polys, self.P['land'], cv2.LINE_AA); cv2.polylines(t, polys, True, self.P['coast'], 2, cv2.LINE_AA)
        for lat in range(-60, 61, 30):                                           # a faint graticule
            y = int((90 - lat) / 180 * TH); t[y:y + 2] = (t[y:y + 2].astype(int) * 0.8 + np.array(self.P['coast']) * 0.2).astype(np.uint8)
        return t.astype(np.float32)

    def sphere(self):
        """For every pixel of the disc: its latitude and its longitude in the camera's frame (fixed: only the Earth turns)."""
        ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
        x, y = (xs - CX) / self.R, (CY - ys) / self.R; rr = x * x + y * y; self.disc = rr < 1.0
        z = np.sqrt(np.clip(1 - rr, 0, 1))
        # undo the tilt (about the screen's x axis): camera frame -> Earth frame with the pole up
        ye = y * math.cos(self.tilt) + z * math.sin(self.tilt); ze = -y * math.sin(self.tilt) + z * math.cos(self.tilt)
        self.plat = np.degrees(np.arcsin(np.clip(ye, -1, 1))); self.plon = np.degrees(np.arctan2(x, ze))
        self.shade = (0.55 + 0.45 * np.clip(0.35 * x + 0.45 * y + 0.82 * z, 0, 1)) * self.disc        # a soft key from the top left
        self.rim = np.clip(1 - np.abs(np.sqrt(rr) - 1.0) / 0.06, 0, 1) * (rr < 1.12)

    def minutes(self, i):
        return (i - self.start) / self.lap * self.period

    def spin(self, i):
        """The camera-frame longitude of Earth-fixed longitude 0 at frame i: the Earth turns east, so it grows. Over a
        fixed place the camera only drifts, a few degrees each way."""
        if self.view != 'space': return -self.mid + 9 * math.sin(2 * math.pi * i / self.n)
        return 360.0 * self.minutes(i) / SIDEREAL - self.lon0 - 30

    def screen(self, lat, lon, i, lift=1.0):
        """Earth-fixed degrees -> screen x, y and whether it is in sight (the inverse of sphere())."""
        la, lo = np.radians(lat), np.radians(lon) + math.radians(self.spin(i))
        x = np.cos(la) * np.sin(lo); ye = np.sin(la); ze = np.cos(la) * np.cos(lo)
        y = ye * math.cos(self.tilt) - ze * math.sin(self.tilt); z = ye * math.sin(self.tilt) + ze * math.cos(self.tilt)
        return CX + lift * self.R * x, CY - lift * self.R * y, (z > 0) | (x * x + y * y > 1 / lift ** 2), z

    # ------------------------------------------------------------ the track
    def paint(self, i):
        """Paint the lines up to frame i onto the Earth's texture (incremental; rebuilt if asked out of order)."""
        tb = min(self.minutes(i), self.total)
        if self.drawn > tb: self.trail[:] = 0; self.trail_col[:] = 0; self.drawn = -1e9
        ta = 0.0 if self.drawn < -1e8 else self.drawn
        if tb <= ta: return
        j0, j1 = int(np.searchsorted(self.ts, ta, 'right')) - 1, int(np.searchsorted(self.ts, tb, 'right'))
        for q, (lat, lon) in enumerate(self.pts):
            X = (lon[j0:j1 + 1] + 180) / 360 * TW; Y = (90 - lat[j0:j1 + 1]) / 180 * TH
            # a line of the same weight on the globe at any latitude: the map stretches east-west towards the poles
            for k in range(len(X) - 1):
                t = float(self.ts[j0 + k]); c = self.lap_col(int(t // self.period) if self.total / self.period > 1.5 else 16 * t / self.total, q)
                p0, p1 = (int(X[k] * 4), int(Y[k] * 4)), (int(X[k + 1] * 4), int(Y[k + 1] * 4)); wd = (5 if len(self.pts) > 10 else 7) if self.total / self.period > 4 else 10
                jump = X[k + 1] - X[k]; w4 = TW * 4
                if abs(jump) > TW / 2: ends = [(p0, (p1[0] - int(math.copysign(w4, jump)), p1[1])), ((p0[0] + int(math.copysign(w4, jump)), p0[1]), p1)]      # over the edge of the map: both halves
                else: ends = [(p0, p1)]
                for e0, e1 in ends: cv2.line(self.trail, e0, e1, 1.0, wd, cv2.LINE_AA, 2); cv2.line(self.trail_col, e0, e1, c, wd, cv2.LINE_AA, 2)
        self.drawn = tb

    def lap_col(self, k, q=0):
        if len(self.pts) > 2: return tuple(v / 255 for v in hsv(.52 + .95 * q / len(self.pts), .78, 1.0))        # many: the rainbow runs down the line
        if len(self.pts) > 1: return tuple(v / 255 for v in ((255, 150, 40), (40, 170, 255))[q])     # two lines: a colour each
        if self.ink == 'single': return tuple(v / 255 for v in self.P['one'])
        return tuple(v / 255 for v in hsv(0.55 + 0.9 * (k % 16) / 16, 0.75, 1.0))

    def raw(self, i):
        P = self.P; self.paint(i)
        f = np.empty((H, W, 3), np.float32); f[:] = P['bg']
        lon = (self.plon - self.spin(i) + 180) % 360 - 180
        mx = ((lon + 180) / 360 * TW - 0.5).astype(np.float32); my = ((90 - self.plat) / 180 * TH - 0.5).astype(np.float32)
        tex = cv2.remap(self.base, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        a = cv2.remap(self.trail, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[..., None]; col = cv2.remap(self.trail_col, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * 255
        a = np.clip(a, 0, 1); col = col / np.maximum(a, 1e-3)
        surf = tex * (1 - a * 0.92) + col * a * 0.92
        f[self.disc] = (surf * self.shade[..., None])[self.disc]
        f += (np.array(P['atmo'], np.float32) * 0.55) * self.rim[..., None] ** 2                       # atmosphere rim
        m = self.minutes(i); mm = min(max(m, 0.0), self.total); space = self.view == 'space'; lift = 1.07 if space else 1.0
        if self.R > R:                                                                                # a close-up fades to the page behind the type
            y = np.arange(H, dtype=np.float32); k = np.clip((y - 410) / 90, 0, 1) * np.clip((1330 - y) / 90, 0, 1); k = (k * k * (3 - 2 * k))[:, None, None]
            f = f * k + np.array(P['bg'], np.float32) * (1 - k)
        if space:
            # the orbit ring (fixed in space): one lap round the present moment, seen without the Earth's turning; the far
            # half dim, behind the globe hidden; lifted 7% off the ground so it reads (not to scale)
            ring = np.zeros((H, W), np.float32)
            for q in range(1 if len(self.pts) > 10 else len(self.pts)):
                T = self.period; t0 = min(max(mm - T / 2, 0), self.total - T); tt = np.linspace(t0, t0 + T, 361)
                la = np.interp(tt, self.ts, self.pts[q][0]); lo = np.interp(tt, self.ts, np.degrees(np.unwrap(np.radians(self.pts[q][1]))))
                sx, sy, vis, z = self.screen(la, lo + 360.0 * (tt - mm) / SIDEREAL, i, 1.07); pts = np.stack([sx * 4, sy * 4], 1).astype(np.int32)
                for k in range(len(tt) - 1):
                    if vis[k] and vis[k + 1]: cv2.line(ring, tuple(pts[k]), tuple(pts[k + 1]), 0.35 if z[k] > 0 else 0.16, 2, cv2.LINE_AA, 2)
            f += ring[..., None] * (np.array(P['text'], np.float32) - f)
        f = np.clip(f, 0, 255).astype(np.uint8); self.tags = []
        for q in range(len(self.pts)):                                                                # where each one is now
            la1, lo1 = self.at(q, mm); x, y, vis, z = self.screen(la1, lo1, i, lift)
            if not vis: continue
            px, py = int(x), int(y); lapk = int(mm // self.period) if self.total / self.period > 1.5 else 16 * mm / self.total
            col = tuple(int(255 * v) for v in self.lap_col(lapk, q)); small = len(self.pts) > 10; rad = int((16 + 14 * self.kick[min(i, self.n - 1)]) * (.5 if small else 1))
            halo = np.zeros((H, W), np.float32); cv2.circle(halo, (px, py), rad, 1.0, -1, cv2.LINE_AA); halo = cv2.GaussianBlur(halo, (0, 0), 8)[..., None]
            f = (f * (1 - halo) + np.array(col, np.float32) * halo).astype(np.uint8)                 # reads on paper too (an added glow was white on white)
            if space and not small:
                gx, gy, _, _ = self.screen(la1, lo1, i); cv2.line(f, (px, py), (int(gx), int(gy)), P['text'], 1, cv2.LINE_AA)
            rd = 5 if small else 9; cv2.circle(f, (px, py), rd, (255, 255, 255), -1, cv2.LINE_AA); cv2.circle(f, (px, py), rd, col, 2, cv2.LINE_AA)
            if q < len(self.S['names']): self.tags.append((px, py, self.S['names'][q]))
        return self.text(f, i)

    def clock(self, i):
        """The big line and the small one under the globe at frame i, and whether the line is finished."""
        m = max(0.0, min(self.minutes(i), self.total)); done = self.minutes(i) >= self.total
        if self.subject == 'sun':
            d = dt.date(self.year, 1, 1) + dt.timedelta(days=min(int(m), 364)); return ('a whole year' if done else '%d %s' % (d.day, d.strftime('%B'))), 'noon UTC, %d' % self.year, done
        if self.subject == 'pole': return str(int(self.facts['y0'] + m)), 'the north magnetic pole', done
        laps = self.total / self.period; near = abs(laps - round(laps)) < 0.03; tot = '%d' % round(laps) if near else '%.1f' % laps
        word = 'lap' if tot == '1' else 'laps'
        if done: return '24 hours', '%s %s' % (tot, word), True
        small = 'lap %d of %s' % (min(int(m / self.period) + 1, math.ceil(laps - 0.03)), tot)
        return '%02d h %02d min' % (int(m // 60), int(m % 60)), small, False

    def source(self):
        if self.subject == 'sun': return 'worked out from the sun\'s position (Astronomical Almanac formula)'
        if self.subject == 'pole': return 'data: NOAA NCEI, model positions %d to %d' % (self.facts['y0'], self.facts['y1'])
        if not self.real: return 'worked out from a 51.6° orbit, 92.9 min a lap'
        return 'orbit: CelesTrak · the 24 h to %d %s, %s UTC' % (self.taken.day, self.taken.strftime('%b %Y'), self.taken.strftime('%H:%M'))

    def text(self, f, i):
        P = self.P; im = Image.fromarray(f); d = ImageDraw.Draw(im)
        fl = font(56); w = d.textlength(self.line, font=fl)
        while w > 930: fl = font(fl.size - 2); w = d.textlength(self.line, font=fl)
        d.text(((W - w) / 2, 270), self.line, font=fl, fill=P['text'])
        ft = font(30)
        for x, y, nm in self.tags:                                                                    # the name rides beside the dot
            tw = d.textlength(nm, font=ft); tx = x + 24 if x + 24 + tw < 1020 else x - 24 - tw
            d.text((tx, y - 18), nm, font=ft, fill=P['text'], stroke_width=5, stroke_fill=P['bg'])
        s1, s2, done = self.clock(i); big = font(72); fs = font(38, False)
        d.text(((W - d.textlength(s1, font=big)) / 2, 1340), s1, font=big, fill=P['text'])
        d.text(((W - d.textlength(s2, font=fs)) / 2, 1424), s2, font=fs, fill=P['dim'])
        if done:
            fe = font(42); s3 = self.S['end'].format(**self.facts)
            while d.textlength(s3, font=fe) > 900: fe = font(fe.size - 2)
            u = min(1.0, (i - self.t_end) / 6.0); one = P['one'] if sum(P['bg']) > 380 else (255, 214, 92)
            d.text(((W - d.textlength(s3, font=fe)) / 2, 352), s3, font=fe, fill=tuple(int(b + (c - b) * u) for b, c in zip(P['bg'], one)))
        fc = font(25, False); src = self.source()
        while d.textlength(src, font=fc) > 900: fc = font(fc.size - 1, False)
        d.text(((W - d.textlength(src, font=fc)) / 2, 1474), src, font=fc, fill=P['dim'])
        if self.credit:
            dv = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'                   # has the note sign; Figtree does not
            fc = ImageFont.truetype(dv, 26) if os.path.exists(dv) else font(28, False)
            txt = self.credit if os.path.exists(dv) else self.credit.replace('♪ ', '')
            d.text(((W - d.textlength(txt, font=fc)) / 2, 1512), txt, font=fc, fill=P['dim'])
        return np.asarray(im).copy()

    def frame(self, i):
        f = self.raw(i)
        k = i - (self.n - FADE)
        if k >= 0:
            if not hasattr(self, '_f0'):
                keep = (self.trail.copy(), self.trail_col.copy(), self.drawn); self.drawn = 1e12
                self._f0 = self.raw(0).astype(np.float32); self.trail, self.trail_col, self.drawn = keep
            u = (k + 1) / (FADE + 1); f = (f * (1 - u) + self._f0 * u).astype(np.uint8)
        return f

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((540, 960), Image.LANCZOS) for f in fs]
            sheet = Image.new('RGB', (540 * len(ims), 960))
            for j, im in enumerate(ims): sheet.paste(im, (540 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.facts, self.n, 'frames, lap %.1f frames, done at %d' % (self.lap, self.t_end)); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 90 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['plan'] = dict(caption=self.line, source=self.source(), facts=self.facts, lon0=round(self.lon0, 2), lap_frames=round(self.lap, 2), seconds=round(self.n / FPS, 2))
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


_credit.attach(Video, 'track', look=dict(cy=1528))

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
