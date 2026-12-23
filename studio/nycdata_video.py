#!/usr/bin/env python3
"""@nyc.daily.aesthetic, style `nycdata` (2026-12-22): the city's own records on a night map of it, played to a song.

    python studio/nycdata_video.py SONG_DIR SEED OUT.mp4 [--frames auto|a,b]     (CQ_WINDOW="t0,t1")

  rats      every rat sighting reported to 311 this year, day by day; each block of the city is a tower that grows by one
  icecream  every complaint about an ice cream truck, two summers of them
  nye       every noise complaint of last New Year's Eve, 6 pm to 8 am
  subway    every weekday train on the timetable, 4 to 10 in the morning: the city waking up

Why: the page's clips and postcards sit at 21-90 views, while maps with something true happening on them (earth.data.live's track and
duel) are at 1,400-1,900. Everything counted is in the data: the number is a count of the reports so far, a tower's height is its number
of reports, the names at the end are the neighbourhoods with the most. Reports, not rats: the line under the title says so. The data keeps
a time and a rounded place only (studio/nycdata_prep.py). Knobs: topic (subject), palette, turn."""
import datetime as D, json, math, os, random, subprocess, sys, tempfile
import numpy as np, cv2, cairocffi as cairo
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE); sys.path.insert(0, HERE)
import knobs as K, pagetake as PT
W, H, FPS = 1080, 1920, 30; DATA = os.path.join(HERE, 'data', 'nyc')
TOPICS = {'rats': dict(title='every rat new york\nreported this year', unit='rat sightings', src='311 reports, jan 1 to dec 20. each tower is a few city blocks', cell=.62, tall=7.5),
          'icecream': dict(title='every time new york called\nabout an ice cream truck', unit='complaints', src='311 noise reports, 2025 and 2026', cell=.8, tall=4.8),
          'nye': dict(title='every noise complaint\nlast new year\u2019s eve', unit='complaints', src='311 reports, 6 pm to 8 am, dec 31 2025', cell=.8, tall=5.5),
          'subway': dict(title='new york waking up', unit='trains running', src='every weekday subway train, from the MTA timetable', cell=1, tall=1)}
PALS = {'ember': ((9, 8, 20), (34, 30, 58), [(96, 40, 130), (214, 52, 110), (255, 122, 52), (255, 220, 120)]), 'toxic': ((5, 14, 16), (18, 44, 48), [(12, 70, 78), (24, 132, 92), (170, 230, 70), (246, 255, 170)]), 'ice': ((7, 11, 28), (28, 38, 76), [(52, 70, 170), (60, 150, 235), (130, 225, 255), (255, 255, 255)])}
smooth = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (x - a) / (b - a))))
NICK = {'Bedford-Stuyvesant': 'Bed-Stuy'}
FONT = os.path.join(REPO, 'fonts', 'Poppins-Bold.ttf')


class Run:
    def __init__(self, song_dir, seed):
        r = random.Random(seed * 7919 + 401); self.topic = K.pick('topic', list(TOPICS), r); self.T = TOPICS[self.topic]; self.pal = K.pick('palette', sorted(PALS), r); self.turn = K.pick('turn', ['left', 'right'], r); self.bg, self.land, self.ramp = PALS[self.pal]
        song = self.song = PT.song_of(song_dir); a = PT.window_start(); b = [x for x in song['beat_times'] if x >= a - .01]; self.t0 = b[0]; self.beats = np.array(b) - b[0]; n = int(np.argmin(np.abs(self.beats - 16.5))); n -= n % 4; self.go = self.beats[2]; self.end = self.beats[n]; self.dur = self.end + 4.2; self.n = int(self.dur * FPS)
        self.nta = json.load(open(os.path.join(DATA, 'nta.json'))); self.base = None
        if self.topic == 'subway': self.load_trains(); return
        z = np.load(os.path.join(DATA, self.topic + '.npz')); self.m, self.p = z['t'], z['xy']; self.start = D.datetime.fromisoformat(str(z['start'])); self.last = D.datetime.fromisoformat(str(z['last'])); self.lo = 18 * 60 if self.topic == 'nye' else 0; self.hi = float(self.m[-1])
        s = self.T['cell']; q = np.round(self.p[:, 1] / (s * .866)).astype(int); c = np.round(self.p[:, 0] / s - .5 * (q % 2)).astype(int); key = c * 1000 + q; u, inv, cnt = np.unique(key, return_inverse=True, return_counts=True); inv = inv.ravel(); self.cell = [np.sort(self.m[inv == k]) for k in range(len(u))]
        cc = np.round((u - ((u + 500) % 1000 - 500)) / 1000); qq = (u + 500) % 1000 - 500; self.cx = (cc + .5 * (qq % 2)) * s; self.cy = qq * s * .866; self.hk = self.T['tall'] / max(np.sort(cnt)[-2] * 1.35, 1); self.top = cnt.max(); self.ref = float(np.sort(cnt)[-6:-1].mean())
        self.fr = self.rank()

    def rank(self):
        """Reports per neighbourhood, from the outlines (drawn as numbers on a grid, then looked up)."""
        g = np.zeros((2400, 2400), np.int32)
        for i, f in enumerate(self.nta): cv2.fillPoly(g, [np.round((np.array(q) + 30) * 40).astype(np.int32) for q in f['rings']], i + 1)
        ij = np.round((self.p + 30) * 40).astype(int).clip(0, 2399); k = g[ij[:, 1], ij[:, 0]]; by = {}
        for i, f in enumerate(self.nta):
            if f['type'] == '0': by.setdefault(NICK.get(f['name'].split(' (')[0], f['name'].split(' (')[0].split('-')[0]), []).append(i + 1)      # the parts of one neighbourhood count together
        sel = {n: np.isin(k, v) for n, v in by.items()}; top = sorted(sel, key=lambda n: -sel[n].sum())[:3]; return [(n, int(sel[n].sum()), np.median(self.p[sel[n]], 0)) for n in top]

    def load_trains(self):
        z = np.load(os.path.join(DATA, 'subway.npz')); self.z = {k: z[k] for k in z.files}; Z = self.z; self.lo, self.hi = 240.0, 600.0; self.tr = []; self.lines = []
        P = [Z['pts'][Z['pidx'][k]:Z['pidx'][k + 1]] for k in range(len(Z['pidx']) - 1)]; L = [np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))] for p in P]; use = {}
        for i in range(len(Z['shape'])):
            a, b = Z['idx'][i], Z['idx'][i + 1]; tm, ds = Z['tm'][a:b], Z['dist'][a:b]
            if tm[-1] < self.lo - 1 or tm[0] > self.hi + 1: continue
            k = int(Z['shape'][i]); c = int(Z['color'][i]); self.tr.append((tm, ds, P[k], L[k], c)); use[k] = c
        self.lines = [(P[k], c) for k, c in use.items()]; self.fr = []

    # the camera: the map turned so Manhattan stands up, tilted, seen from the south
    def view(self, u):
        s = 1 if self.turn == 'left' else -1; self.az = math.radians(29 + s * (10 - 22 * u)); self.k = 1 + .10 * u; return self

    def pr(self, x, y, z=0.0):
        x, y = np.asarray(x, float) - 1.2, np.asarray(y, float) - .6; c, s = math.cos(self.az), math.sin(self.az); X = x * c - y * s; Y = x * s + y * c; ti = math.radians(50); d = 78 / self.k; dep = d + Y * math.cos(ti) - z * math.sin(ti); f = 2350 / dep; return 540 + X * f, 905 - (Y * math.sin(ti) + z * math.cos(ti)) * f, dep

    def ground(self, c, glow):
        for f in self.nta:
            park = f['type'] != '0'
            for q in f['rings']:
                q = np.array(q); X, Y, _ = self.pr(q[:, 0], q[:, 1]); c.move_to(X[0], Y[0]); [c.line_to(a, b) for a, b in zip(X[1:], Y[1:])]; c.close_path()
            v = [k / 255 * (.72 if park else 1.0) * (1 + .10 * glow) for k in self.land]; c.set_source_rgb(*[min(1, k) for k in v]); c.fill_preserve(); c.set_source_rgba(*[min(1, k / 255 * 1.9) for k in self.land], .75); c.set_line_width(1.6); c.stroke()

    def colour(self, v):
        v = min(.999, max(0, v)) * (len(self.ramp) - 1); i = int(v); return [(a + (b - a) * (v - i)) / 255 for a, b in zip(self.ramp[i], self.ramp[i + 1])]

    def frame(self, i):
        t = i / FPS; u = min(1.0, t / self.end); self.view(smooth(0, 1, t / self.dur) * .9 + .1 * t / self.dur); q = min(1.0, max(0.0, (t - self.go) / (self.end - self.go))); now = self.lo + (self.hi - self.lo) * q; b = int(np.searchsorted(self.beats, t + 1e-6)) - 1; kick = math.exp(-6 * (t - self.beats[max(0, b)])); A = np.zeros((H, W, 4), np.uint8)
        sf = cairo.ImageSurface.create_for_data(memoryview(A.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4); c = cairo.Context(sf); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgb(*[v / 255 for v in self.bg]); c.paint(); self.ground(c, kick)
        num = self.trains(c, now, t) if self.topic == 'subway' else self.towers(c, now, t, q); sf.flush(); im = A[..., :3].copy(); s = cv2.resize(im, (270, 480), interpolation=cv2.INTER_AREA); s = cv2.subtract(s, np.full_like(s, 96)); g = cv2.GaussianBlur(s, (0, 0), 9); im = cv2.add(im, cv2.resize(cv2.addWeighted(g, 1.1 + .5 * kick, s, 0, 0), (W, H), interpolation=cv2.INTER_LINEAR)); return self.words(im[..., ::-1], num, now, t)

    def towers(self, c, now, t, q):
        s = self.T['cell'] * .5; hx = [(s * math.cos(a), s * math.sin(a)) for a in np.arange(6) * math.pi / 3 + math.pi / 6]; _x, _y, dep = self.pr(self.cx, self.cy); num = 0; span = (self.hi - self.lo) / ((self.end - self.go) * FPS)
        for k in np.argsort(-dep):
            m = self.cell[k]; n = int(np.searchsorted(m, now, 'right')) if q > 0 else 0
            if not n: continue
            num += n; new = max(0.0, 1 - (now - m[n - 1]) / (span * 7)) if q < 1 else 0; z = n * self.hk * (1 + .0 * new); z += .10 * new; X, Y, _ = self.pr([self.cx[k] + a for a, _b in hx], [self.cy[k] + b for _a, b in hx], 0); X2, Y2, _ = self.pr([self.cx[k] + a for a, _b in hx], [self.cy[k] + b for _a, b in hx], z); col = self.colour(.10 + .9 * (n / self.ref) ** .62); col = [v + (1 - v) * .75 * new for v in col]
            for e in range(6):                                          # only the sides that face us
                f = (e + 1) % 6
                if (X[f] - X[e]) * (Y2[e] - Y[e]) - (Y[f] - Y[e]) * (X2[e] - X[e]) >= 0: continue
                sh = .42 + .36 * abs(math.sin(math.atan2(hx[e][1] + hx[f][1], hx[e][0] + hx[f][0]) + self.az + .6)); c.move_to(X[e], Y[e]); c.line_to(X[f], Y[f]); c.line_to(X2[f], Y2[f]); c.line_to(X2[e], Y2[e]); c.close_path(); c.set_source_rgb(*[v * sh for v in col]); c.fill()
            c.move_to(X2[0], Y2[0]); [c.line_to(a, b) for a, b in zip(X2[1:], Y2[1:])]; c.close_path(); c.set_source_rgb(*col); c.fill()
        return num

    def trains(self, c, now, t):
        for p, col in self.lines: X, Y, _ = self.pr(p[:, 0], p[:, 1]); c.move_to(X[0], Y[0]); [c.line_to(a, b) for a, b in zip(X[1:], Y[1:])]; r, g, b = col >> 16, col >> 8 & 255, col & 255; c.set_source_rgba(r / 255, g / 255, b / 255, .22); c.set_line_width(3); c.stroke()
        n = 0
        for tm, ds, p, L, col in self.tr:
            if not tm[0] <= now <= tm[-1]: continue
            n += 1; d = np.interp([now - k for k in (2.2, 1.65, 1.1, .55, 0)], tm, ds); X, Y, _ = self.pr(np.interp(d, L, p[:, 0]), np.interp(d, L, p[:, 1])); r, g, b = [min(1, (v / 255) * .72 + .28) for v in (col >> 16, col >> 8 & 255, col & 255)]
            for k in range(4): c.move_to(X[k], Y[k]); c.line_to(X[k + 1], Y[k + 1]); c.set_source_rgba(r, g, b, .2 + .2 * k); c.set_line_width(3 + 1.3 * k); c.stroke()
            c.arc(X[4], Y[4], 6.4, 0, 6.3); c.set_source_rgb(r, g, b); c.fill()
        return n

    def words(self, im, num, now, t):
        from PIL import Image, ImageDraw, ImageFont
        if not hasattr(self, 'ft'): c_ = {}; self.ft = lambda s: c_.setdefault(s, ImageFont.truetype(FONT, s))
        im = np.ascontiguousarray(im).copy(); p = Image.fromarray(im); d = ImageDraw.Draw(p); dim = tuple(int(v) for v in self.ramp[2]); y = 250; pop = lambda x, y_, s, f, a='mm', col=(255, 255, 255): d.text((x, y_), s, font=self.ft(f), fill=col, anchor=a, stroke_width=max(2, f // 14), stroke_fill=self.bg)
        for l in self.T['title'].split('\n'): pop(540, y, l, 66); y += 76
        pop(540, y + 2, self.T['src'], 30, col=(206, 206, 220)); s = format(num, ','); w = d.textlength(s, font=self.ft(124)); w2 = d.textlength(self.T['unit'], font=self.ft(42)); x = 540 - (w + 22 + w2) / 2; pop(x, 1372, s, 124, 'ls', dim); pop(x + w + 22, 1372, self.T['unit'], 42, 'ls')
        if self.topic == 'subway': h = int(now) // 60; lab = '%d:%02d am' % (h % 12 or 12, int(now) % 60)
        else: w_ = self.start + D.timedelta(minutes=float(now)); lab = w_.strftime('%-I:%M %p').lower() if self.topic == 'nye' else w_.strftime('%B %-d' if self.topic == 'rats' else '%B %Y').lower()
        pop(540, 1428, lab, 46); pop(540, 1484, '%s \u00b7 @close__quarters' % self.song['title'], 28, col=(214, 214, 226))
        on = [(k, *q) for k, q in enumerate(self.fr) if t - self.end - .25 - .42 * k >= 0]; tag = lambda k, name, n: '%d. %s  %s' % (k + 1, name.lower(), format(n, ',')); wide = lambda *q: d.textlength(tag(*q), font=self.ft(40)) + 44
        for k, name, n, at in on:                                   # the lines first, so no line runs over a number
            X, Y, _ = self.pr(at[0], at[1], 0); d.line((44 + wide(k, name, n), 960 + k * 78, X, Y), fill=(255, 255, 255), width=4); d.ellipse((X - 9, Y - 9, X + 9, Y + 9), fill=(255, 255, 255))
        for k, name, n, _at in on: yy = 960 + k * 78; d.rounded_rectangle((44, yy - 32, 44 + wide(k, name, n), yy + 32), 16, fill=(255, 255, 255)); d.text((66, yy), tag(k, name, n), font=self.ft(40), fill=self.bg, anchor='lm')
        return np.asarray(p)


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); R = Run(song_dir, seed)
    if '--frames' in sys.argv:
        a = sys.argv[sys.argv.index('--frames') + 1]; fr = [int(R.n * k) for k in (0.0, .3, .6, .8, .985)] if a == 'auto' else [int(x) for x in a.split(',')]
        cv2.imwrite(out, np.hstack([cv2.resize(R.frame(min(R.n - 1, f)), (432, 768), interpolation=cv2.INTER_AREA) for f in fr])[..., ::-1]); print('sheet', out, '%.1f s' % R.dur, K.record()['knobs'], R.fr); return
    tmp = tempfile.mkdtemp(prefix='nycdata-'); vid = os.path.join(tmp, 'v.mp4'); p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    for i in range(R.n): p.stdin.write(R.frame(i).tobytes())
    p.stdin.close(); p.wait(); PT.mux(vid, song_dir, R.t0, R.n / FPS, out)
    with open(out[:-4] + '.json', 'w') as f: json.dump(dict(K.record(), plan=dict(t0=round(R.t0, 3), t1=round(R.t0 + R.n / FPS, 3), what=R.topic)), f)
    print('done', out, K.record()['knobs'], '%.1f s' % R.dur)


if __name__ == '__main__': main()
