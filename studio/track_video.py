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

Knobs: palette (night, blueprint, paper), ink (rainbow: a colour a lap / single). Exits 3 (no video) when a day will not
fit (under 8 s).
"""
import json, math, os, random, subprocess, sys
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
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.palette = K.pick('palette', ['night', 'night', 'blueprint', 'paper'], r); self.ink = K.pick('ink', ['rainbow', 'rainbow', 'single'], r)
        self.P = PALETTES[self.palette]
        a = audio.load(self.slug, t0, min(t1, t0 + 16.5)); n = a['n']
        spb = a['spb'] * FPS; self.first = float(a['beats'][0][1]) if a['beats'] else 0.0
        lead = int(0.4 * FPS)
        # beats a lap: the most whole beats that still fit the day (and the hold) into the stretch; half beats if need be
        avail = n - self.first - HOLD * FPS - FADE
        m = math.floor(avail / (LAPS * spb))
        while m < 1 and spb > 8: spb /= 2; m = math.floor(avail / (LAPS * spb))
        if m < 1: print('not rendered: a day does not fit in %.1f s' % (n / FPS)); sys.exit(3)
        self.lap = m * spb                                                        # frames a lap
        self.start = self.first                                                   # the first northward crossing is on the first beat
        self.t_end = self.start + LAPS * self.lap                                 # frame the day is done
        self.n = int(min(n, math.ceil(self.t_end + HOLD * FPS + FADE))); self.t1 = t0 + self.n / FPS
        if self.n < 8 * FPS: print('not rendered: %.1f s is too short' % (self.n / FPS)); sys.exit(3)
        self.lead = lead
        self.title = song.get('title', self.slug); self.credit = '♪ %s – Close Quarters' % self.title
        self.line = LINES[r.randrange(len(LINES))]
        rr = random.Random(seed * 5 + 1); self.lon0 = rr.uniform(-180, 180)
        self.kick = audio.hits(a['kicks'], self.n, decay=6.0) if len(a.get('kicks', [])) else np.zeros(self.n)
        self.base = self.texture(); self.trail = np.zeros((TH, TW), np.float32); self.trail_col = np.zeros((TH, TW, 3), np.float32)
        self.drawn = -1e9; self.sphere()

    # ------------------------------------------------------------ the planet
    def texture(self):
        t = np.empty((TH, TW, 3), np.uint8); t[:] = self.P['ocean']
        g = json.load(open(os.path.join(HERE, 'earthdata', '110m_land.geojson')))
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
        x, y = (xs - CX) / R, (CY - ys) / R; rr = x * x + y * y; self.disc = rr < 1.0
        z = np.sqrt(np.clip(1 - rr, 0, 1))
        # undo the tilt (about the screen's x axis): camera frame -> Earth frame with the pole up
        ye = y * math.cos(TILT) - z * math.sin(TILT); ze = y * math.sin(TILT) + z * math.cos(TILT)
        self.plat = np.degrees(np.arcsin(np.clip(ye, -1, 1))); self.plon = np.degrees(np.arctan2(x, ze))
        self.shade = (0.55 + 0.45 * np.clip(0.35 * x + 0.45 * y + 0.82 * z, 0, 1)) * self.disc        # a soft key from the top left
        self.rim = np.clip(1 - np.abs(np.sqrt(rr) - 1.0) / 0.06, 0, 1) * (rr < 1.12)

    def minutes(self, i):
        return (i - self.start) / self.lap * PERIOD

    def spin(self, i):
        """The camera-frame longitude of Earth-fixed longitude 0 at frame i: the Earth turns east, so it grows."""
        return 360.0 * self.minutes(i) / SIDEREAL - self.lon0 - 30

    # ------------------------------------------------------------ the track
    def paint(self, i):
        """Paint the track up to frame i onto the Earth's texture (incremental; rebuilt if asked out of order)."""
        tb = min(self.minutes(i), DAY)
        if self.drawn > tb: self.trail[:] = 0; self.trail_col[:] = 0; self.drawn = -1e9
        ta = self.minutes(-self.lead) if self.drawn < -1e8 else self.drawn
        if tb <= ta: return
        ts = np.arange(ta, tb + 0.1, 0.25)
        lat, lon = ground(ts, self.lon0)
        X = ((lon + 180) / 360 * TW); Y = ((90 - lat) / 180 * TH)
        lap = np.floor(ts / PERIOD).astype(int)
        for k in range(len(ts) - 1):
            if abs(X[k + 1] - X[k]) > TW / 2: continue
            c = self.lap_col(lap[k])
            p0, p1 = (int(X[k] * 4), int(Y[k] * 4)), (int(X[k + 1] * 4), int(Y[k + 1] * 4))
            cv2.line(self.trail, p0, p1, 1.0, 7, cv2.LINE_AA, 2)
            cv2.line(self.trail_col, p0, p1, c, 7, cv2.LINE_AA, 2)
        self.drawn = tb

    def lap_col(self, k):
        if self.ink == 'single': return tuple(v / 255 for v in self.P['one'])
        return tuple(v / 255 for v in hsv(0.55 + 0.9 * (k % 16) / 16, 0.75, 1.0))

    def raw(self, i):
        P = self.P; self.paint(i)
        f = np.empty((H, W, 3), np.float32); f[:] = P['bg']
        lon = (self.plon - self.spin(i) + 180) % 360 - 180
        mx = ((lon + 180) / 360 * TW - 0.5).astype(np.float32); my = ((90 - self.plat) / 180 * TH - 0.5).astype(np.float32)
        tex = cv2.remap(self.base, mx, my, cv2.INTER_LINEAR)
        a = cv2.remap(self.trail, mx, my, cv2.INTER_LINEAR)[..., None]; col = cv2.remap(self.trail_col, mx, my, cv2.INTER_LINEAR) * 255
        a = np.clip(a, 0, 1); col = col / np.maximum(a, 1e-3)
        surf = tex * (1 - a * 0.92) + col * a * 0.92
        f[self.disc] = (surf * self.shade[..., None])[self.disc]
        # atmosphere rim
        f += (np.array(P['atmo'], np.float32) * 0.55) * self.rim[..., None] ** 2
        # the orbit ring (fixed in space): the far half dim, behind the globe hidden
        u = np.linspace(0, 2 * math.pi, 721)
        m = self.minutes(i); node = self.lon0 + NODAL * m / DAY - 360.0 * m / SIDEREAL
        lat = np.degrees(np.arcsin(math.sin(INC) * np.sin(u))); lon = node + np.degrees(np.arctan2(math.cos(INC) * np.sin(u), np.cos(u)))
        # the ring is at 1.07 R (the station's height, exaggerated so it reads)
        la, lo = np.radians(lat), np.radians(lon) + math.radians(self.spin(i))
        x = np.cos(la) * np.sin(lo); ye = np.sin(la); ze = np.cos(la) * np.cos(lo)
        y = ye * math.cos(TILT) + ze * math.sin(TILT); z = -ye * math.sin(TILT) + ze * math.cos(TILT)
        sx, sy = CX + 1.07 * R * x, CY - 1.07 * R * y
        hidden = (z < 0) & (x * x + y * y < (1 / 1.07) ** 2)
        ring = np.zeros((H, W), np.float32)
        pts = np.stack([sx * 4, sy * 4], 1).astype(np.int32)
        for k in range(len(u) - 1):
            if hidden[k] or hidden[k + 1]: continue
            cv2.line(ring, tuple(pts[k]), tuple(pts[k + 1]), 0.35 if z[k] > 0 else 0.16, 2, cv2.LINE_AA, 2)
        f += ring[..., None] * np.array(P['text'], np.float32)
        # the station: where it is now, lifted to the ring
        mm = min(m, DAY); la1, lo1 = ground(np.array([mm]), self.lon0)
        la_, lo_ = math.radians(la1[0]), math.radians(lo1[0]) + math.radians(self.spin(i))
        x = math.cos(la_) * math.sin(lo_); ye = math.sin(la_); ze = math.cos(la_) * math.cos(lo_)
        y = ye * math.cos(TILT) + ze * math.sin(TILT); z = -ye * math.sin(TILT) + ze * math.cos(TILT)
        front = z > 0 or x * x + y * y > (1 / 1.07) ** 2
        f = np.clip(f, 0, 255).astype(np.uint8)
        if front:
            px, py = int(CX + 1.07 * R * x), int(CY - 1.07 * R * y); col = tuple(int(255 * v) for v in self.lap_col(int(max(mm, 0) // PERIOD)))
            halo = np.zeros_like(f); cv2.circle(halo, (px, py), int(16 + 14 * self.kick[min(i, self.n - 1)]), col, -1, cv2.LINE_AA)
            f = cv2.add(f, cv2.GaussianBlur(halo, (0, 0), 8)); cv2.circle(f, (px, py), 7, (255, 255, 255), -1, cv2.LINE_AA)
            # a thin line down to the ground point
            gx, gy = int(CX + R * x), int(CY - R * y); cv2.line(f, (px, py), (gx, gy), (255, 255, 255), 1, cv2.LINE_AA)
        return self.text(f, i)

    def text(self, f, i):
        P = self.P; im = Image.fromarray(f); d = ImageDraw.Draw(im)
        fl = font(52); w = d.textlength(self.line, font=fl)
        while w > 900: fl = font(fl.size - 2); w = d.textlength(self.line, font=fl)
        d.text(((W - w) / 2, 290), self.line, font=fl, fill=P['text'])
        m = max(0.0, min(self.minutes(i), DAY)); laps = m / PERIOD
        hh, mi = int(m // 60), int(m % 60)
        done = self.minutes(i) >= DAY
        big = font(64); s1 = '%02d h %02d min' % (hh, mi) if not done else '24 hours'
        s2 = 'lap %d of 15.5' % (int(laps) + 1) if not done else '15.5 laps'
        d.text(((W - d.textlength(s1, font=big)) / 2, 1360), s1, font=big, fill=P['text'])
        fs = font(36, False); d.text(((W - d.textlength(s2, font=fs)) / 2, 1440), s2, font=fs, fill=P['dim'])
        if done:
            s3 = 'every lap between 51.6° N and 51.6° S'; d.text(((W - d.textlength(s3, font=fs)) / 2, 368), s3, font=fs, fill=P['dim'])
        else:
            s3 = 'one lap every 92.9 minutes'; d.text(((W - d.textlength(s3, font=fs)) / 2, 368), s3, font=fs, fill=P['dim'])
        if self.credit:
            dv = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'                   # has the note sign; Figtree does not
            fc = ImageFont.truetype(dv, 28) if os.path.exists(dv) else font(30, False)
            txt = self.credit if os.path.exists(dv) else self.credit.replace('♪ ', '')
            d.text(((W - d.textlength(txt, font=fc)) / 2, 1500), txt, font=fc, fill=P['dim'])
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
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames, lap %.1f frames, day done at %d' % (self.lap, self.t_end)); return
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
        rec = K.record(); rec['plan'] = dict(caption=self.line, lon0=round(self.lon0, 2), lap_frames=round(self.lap, 2), seconds=round(self.n / FPS, 2))
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


_credit.attach(Video, 'track')

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
