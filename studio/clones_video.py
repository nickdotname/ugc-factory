#!/usr/bin/env python3
"""clones: every part of the song gets its own guy (close__quarters and dylancantor23 only, 2026-12-22).

    python studio/clones_video.py SONG_DIR SEED OUT.mp4            (CQ_WINDOW="t0,t1": where in the song to look first)
    python studio/clones_video.py SONG_DIR SEED SHEET.png --frames 0,60,120

The band's own dance footage (studio/lofi/index.json, cut out ten times a second) put to work on the one structure that
has held people on the two band pages. Measured 2026-12-22 on every trial reel with numbers: the videos that take the
song apart (breakdown, sides; n=4) lose 33-48% of viewers in the first seconds and are watched 7-10 s; everything that
is the band in front of moving colours (cutout, lofi, band, mv; n=119) loses 68-76% and is watched about 3 s. The faces
were never the problem, there was nothing to wait for.

One thing to wait for: the stage is full on frame 0, then empties to one of them, dancing to the drums alone, with the
others standing there as shadows. Each time a part comes in, its shadow lights up and starts to dance. When the whole
song is back they multiply, a row a beat, to the back wall.

What is true here: a part is heard only while its own figure is lit, and nothing is lit that is not in the sound. The
sound is the sum of the full-quality stems heard (studio/hifi.py: separated for this stretch; never the repo's 22 kHz
ones), then the master itself. A part is offered only where it really plays (breakdown_video.playing). Each figure is
the same take a few whole beats earlier or later, so they all stay on the beat and no two make the same move. No line
says that they play the instruments.
Knobs: palette, ask (the opening line; the freshness subject), order (what follows the drums), last (how the back rows
are inked). Exits 3: no footage, no full-quality stems, or nowhere the parts play.
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import hifi
import lofi_lib as LIB
import lofi_video as LV                     # the footage by song time, and the record of what was shown
import breakdown_video as B                 # which part plays where, and the bass a phone can play

W, H, FPS, SR = 1080, 1920, 30, 44100; audio.FPS = FPS
INK, PAPER = (17, 14, 20), (250, 246, 236)
FLOOR = 1464                                # where the figures are cut off: the top of the plate (their footage ends at the thigh)
ANTON = os.path.join(REPO, 'fonts', 'Anton-Regular.ttf')
PARTS = ('Drums', 'Bass', 'Other', 'Vocals'); WORD = {'Drums': 'DRUMS', 'Bass': 'BASS', 'Other': 'THE REST', 'Vocals': 'VOICE'}
PALETTES = {'poster': dict(Drums=(255, 92, 40), Bass=(28, 96, 232), Other=(24, 168, 120), Vocals=(240, 60, 140), all=(255, 206, 40)),
            'riso': dict(Drums=(255, 72, 92), Bass=(0, 128, 140), Other=(120, 84, 200), Vocals=(255, 142, 60), all=(232, 236, 92)),
            'night': dict(Drums=(226, 44, 56), Bass=(70, 54, 200), Other=(10, 138, 168), Vocals=(208, 44, 168), all=(255, 122, 44))}
ASKS = {'guy': ('EVERY PART', 'GETS ITS OWN GUY'), 'one': ('ONE GUY', 'PER PART'), 'full': ('NOW ONE PART', 'AT A TIME')}
ORDERS = {'bass': [('Drums', 'Bass', 'Other', 'Vocals'), ('Drums', 'Bass', 'Vocals'), ('Drums', 'Vocals', 'Bass')],
          'voice': [('Drums', 'Vocals', 'Bass'), ('Drums', 'Vocals', 'Other', 'Bass'), ('Drums', 'Bass', 'Vocals')]}
DRAFT = '--frames' in sys.argv


def spring(t): return 1.0 - math.exp(-7.0 * max(0.0, t)) * math.cos(10.0 * max(0.0, t))
def ease(t): t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)


def font(size): return ImageFont.truetype(ANTON, size)


def fitted(text, width, most):
    s = most
    while s > 20 and font(s).getlength(text) > width: s -= 2
    return font(s)


def spans(slug): return [(c['who'], c['offset'] + 0.05, c['offset'] + (c['frames'] - 1) / c['fps']) for c in LIB.clips_for(slug)]


def plan(parts, bar):
    """[(stems heard, bars)]: everything for a moment, one part, one more at a time, everything for longer."""
    near = lambda s, lo, hi: int(min(hi, max(lo, round(s / bar))))
    return [(B.T.ALL, near(1.7, 1, 1))] + [(parts[:k + 1], near(3.4, 1, 3)) for k in range(len(parts))] + [(B.T.ALL, near(6.6, 3, 5))]


def find(slug, song, lv, t0, orders):
    """(who, first beat, parts, sections) nearest t0 where one person's footage covers it and every part that comes in is playing."""
    bt = [float(x) for x in song.get('beat_times') or []]; off = float(song.get('stems_start_sec') or 0.0)
    if len(bt) < 24: return None
    bar = float(np.median(np.diff(bt))) * 4
    for parts in orders:
        secs = plan(parts, bar); nb = sum(n for _p, n in secs) * 4
        for k in sorted(range(0, len(bt) - nb, 4), key=lambda k: abs(bt[k] - t0)):
            who = next((w for w, a, b in spans(slug) if a <= bt[k] and bt[k + nb] <= b), None)
            if not who: continue
            j, ok = k, True
            for heard, n in secs:
                need = ('Drums', 'Bass') if len(heard) == 4 and n == secs[-1][1] and heard is B.T.ALL else heard[-1:]
                if heard is not B.T.ALL and not all(B.playing(lv, s, bt[j], bt[j + 4 * n], off) for s in need): ok = False; break
                if heard is not B.T.ALL and not B.playing(lv, 'Drums', bt[j], bt[j + 4 * n], off): ok = False; break
                j += 4 * n
            if ok: return who, k, parts, secs, bt
    return None


def usable(song_dir):
    """Whether every order can be cut from this song (studio/nightly.py asks before it offers the song)."""
    song = json.load(open(os.path.join(song_dir, 'song.json'))); slug = os.path.basename(os.path.normpath(song_dir)); lv = B.levels(song_dir) if spans(slug) else None
    return bool(lv) and all(find(slug, song, lv, 0.0, o) for o in ORDERS.values())


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.song_dir = song_dir; self.slug = os.path.basename(os.path.normpath(song_dir)); self.song = json.load(open(os.path.join(song_dir, 'song.json')))
        r = random.Random(seed); self.pal = PALETTES[K.pick('palette', sorted(PALETTES), r)]; self.ask = ASKS[K.pick('ask', sorted(ASKS), r)]
        order = K.pick('order', sorted(ORDERS), r); self.last = K.pick('last', ['inks', 'natural'], r, weights=[2, 1])
        for c in LIB.clips_for(self.slug): LV.CLIPS.setdefault(c['who'], []).append((c['id'], c['offset'], c['frames'], c['fps']))
        got = find(self.slug, self.song, B.levels(song_dir), t0, ORDERS[order]) if LV.CLIPS else None
        if not got: print('not rendered: no stretch of %s with footage where the parts all play' % self.slug); sys.exit(3)
        self.who, k0, self.parts, secs, bt = got
        fr = lambda b: int(round((bt[b] - self.t0) * FPS)); self.t0 = bt[k0]; self.sections = []; b = k0
        for heard, n in secs: self.sections.append((heard, fr(b), fr(b + 4 * n))); b += 4 * n
        self.t1 = bt[b]; self.n = self.sections[-1][2]; self.beats = [fr(x) for x in range(k0, b)]; self.spb = float(np.median(np.diff(bt)))
        self.hd = None if DRAFT else hifi.ensure(self.slug, self.t0, self.t1)
        if not DRAFT and not self.hd: print('not rendered: no full-quality stems'); sys.exit(3)
        m = audio.load(self.slug, self.t0, self.t1); self.env = {s: np.asarray(m[s.lower()], np.float32) for s in PARTS}
        self.kick = np.zeros(self.n + 1, np.float32); P = audio.project(self.slug, self.t0, self.t1)
        for f in ([int(round(t * FPS)) for t, _s in P['kick']] if P and len(P['kick']) >= 6 else m['kicks']):
            q = np.arange(max(0, f), min(self.n, f + 12)); self.kick[q] = np.maximum(self.kick[q], np.exp(-(q - f) / 4.0))
        self.title = self.song.get('title', self.slug); self.credit = '%s  –  Close Quarters' % self.title
        # each figure: the same take, a few whole beats away, inside what this person's clip holds
        a, z = next((a, z) for w, a, z in spans(self.slug) if w == self.who and a <= self.t0 and self.t1 <= z)
        lo, hi = int(math.ceil((a - self.t0) / self.spb)), int(math.floor((z - self.t1) / self.spb)); self.reach = (lo, hi)
        room = [d for d in range(max(lo, -24), min(hi, 24) + 1)]; rr = random.Random(seed + 3)
        far = lambda taken: max(room, key=lambda d: (min([abs(d - x) for x in taken] or [9]) if d % 4 else 0, rr.random())) if len(room) > 3 else rr.choice(room)
        self.delay = {self.parts[0]: 0}
        for p in self.parts[1:]: self.delay[p] = far(list(self.delay.values()))
        n = len(self.parts); xs = {3: (236, 540, 844), 4: (170, 416, 664, 910)}[n]
        self.slot = dict(zip(self.parts, [xs[k] for k in ((1, 0, 2) if n == 3 else (1, 2, 0, 3))])); self.hgt = {3: 1010, 4: 900}[n]
        self.rows = []                                                      # the crowd, front to back: (height, floor, [(x, delay, mirrored, ink)])
        h, base, k = self.hgt * 0.94, FLOOR, 0; inks = [self.pal[p] for p in self.parts]
        while k < 7:
            gap = h * 0.33; row = []; x = 540 - gap * (12 if k else 0) + (gap / 2 if k % 2 else 0)
            while x < 540 + gap * 12:
                if k or not xs[0] - 90 < x < xs[-1] + 90: row.append((x, rr.choice(room), rr.random() < 0.5, rr.randrange(len(inks))))
                x += gap
            self.rows.append((h, base, row)); base -= h * 0.20; h *= 0.85; k += 1
        self._sp = {}; self._words = {}; self.f_credit = ImageFont.truetype(LV.INTER_SB, 34)

    # ---- the figures
    def sprite(self, delay, i, ink=None, dark=None, small=False):
        """The cut-out `delay` beats away, premultiplied RGBA float, with its paper edge; ink: printed in one colour; dark: a shadow;
        small: at half size, for the rows behind (a crowd of full-size ones took 2 s a frame and 3 GB)."""
        T = self.t0 + i / FPS + delay * self.spb; key = (int(T * 10), ink, dark, small)
        if key in self._sp: return self._sp[key]
        if len(self._sp) > 150: self._sp.clear()
        im = LV.person(self.who, T)
        if im is None: return None
        if small: im = im.resize((270, 480), Image.BILINEAR)
        q = 2 if small else 1; ew = 540 // q; a = np.asarray(im).astype(np.float32); rgb, al = a[..., :3], a[..., 3:] / 255.0
        al = al * np.minimum(1, np.minimum(np.arange(ew), np.arange(ew)[::-1]) / (26.0 / q))[None, :, None].astype(np.float32)      # an arm that left the phone's picture fades out, never a straight cut
        if dark: rgb = np.zeros_like(rgb) + np.array(dark, np.float32); edge = al
        else:
            if ink is not None:                                            # a two-colour print: ink in the shadows, paper in the light
                l = np.clip((rgb @ np.array([0.3, 0.59, 0.11], np.float32) / 255 - 0.10) * 1.9, 0, 1)[..., None]; c = np.array(ink, np.float32)
                rgb = np.where(l < 0.5, INK + (c - INK) * l * 2, c + (np.array(PAPER, np.float32) - c) * (l - 0.5) * 2)
            else: rgb = np.clip((rgb - 118) * 1.12 + 128, 0, 255)
            edge = cv2.dilate(al[..., 0], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13 // q | 1, 13 // q | 1)))[..., None]
        pm = rgb * al + np.array(PAPER if not dark else dark, np.float32) * (edge - al).clip(0, 1); out = np.concatenate([pm, np.maximum(edge, al)], 2).astype(np.float32)
        cut = 952 // q; out[cut:] = out[cut - 1]; out = np.concatenate([out, np.repeat(out[cut - 1:cut], 340 // q, 0)], 0)                     # the footage ends at the thigh: carried down, so nobody floats
        ys, xs = np.nonzero(al[..., 0] > 0.5); out = (out, q * float(np.median(xs)) if len(xs) else 270.0, q)
        self._sp[key] = out; return out

    def put(self, c, sp, x, base, h, sx=1.0, sy=1.0, rot=0.0, flip=False, cam=(1.0, 540.0), shade=1.0, clip=None):
        """Draw a figure standing at x on `base`, its 960-row frame `h` high, through the camera (zoom about the floor, centre x)."""
        if sp is None: return
        im, mx, half = sp; z, cx = cam; s = h / 960.0 * z; X = 540 + (x - cx) * z; Y = FLOOR + (base - FLOOR) * z
        ax, ay = s * sx * (-1 if flip else 1), s * sy; co, si = math.cos(rot), math.sin(rot)
        M = np.array([[ax * co, -ay * si, 0], [ax * si, ay * co, 0]], np.float32); M[:, 2] = (X, Y) - M[:, :2] @ np.array([mx, 958.0])
        cor = np.array([[0, 0], [540, 0], [540, 1300], [0, 1300]], np.float32) @ M[:, :2].T + M[:, 2]
        x0, y0 = np.floor(cor.min(0)).astype(int) - 1; x1, y1 = np.ceil(cor.max(0)).astype(int) + 1
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(clip or FLOOR, y1)
        if x1 <= x0 or y1 <= y0: return
        M[:, 2] -= (x0, y0); src = im
        M[:, :2] *= half
        lay = cv2.warpAffine(src, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR); reg = c[y0:y1, x0:x1]
        reg *= 1 - lay[..., 3:]; reg += lay[..., :3] * shade

    # ---- the picture
    def section(self, i): return next((k for k, (_h, a, b) in enumerate(self.sections) if i < b), len(self.sections) - 1)

    def word(self, text, width=1000, most=560):
        key = (text, width, most)
        if key not in self._words:
            f = fitted(text, width, most); x0, y0, x1, y1 = f.getbbox(text); im = Image.new('L', (x1 - x0 + 8, y1 - y0 + 8)); ImageDraw.Draw(im).text((4 - x0, 4 - y0), text, font=f, fill=255)
            self._words[key] = np.asarray(im, np.float32)[..., None] / 255
        return self._words[key]

    def stamp(self, c, m, x, y, col, k=1.0):
        """A word on the wall, centred at (x, y), k times its size."""
        if k != 1.0: m = cv2.resize(m, None, fx=k, fy=k, interpolation=cv2.INTER_LINEAR)[..., None]
        h, w = m.shape[:2]; x0, y0 = int(x - w / 2), int(y - h / 2); a, b = max(0, -x0), max(0, -y0); x1, y1 = min(W, x0 + w), min(H, y0 + h)
        if x1 <= x0 + a or y1 <= y0 + b: return
        q = m[b:y1 - y0, a:x1 - x0]; reg = c[y0 + b:y1, x0 + a:x1]; reg *= 1 - q; reg += q * np.array(col, np.float32)

    def frame(self, i):
        s = self.section(i); heard, a, b = self.sections[s]; full = heard is B.T.ALL; end = s == len(self.sections) - 1; u = (i - a) / FPS
        beat = int(np.searchsorted(self.beats, i, 'right')) - 1; since = (i - self.beats[beat]) / FPS if beat >= 0 else 0.0; pump = math.exp(-since * 7)
        new = None if full else heard[-1]; bg = np.array(self.pal['all' if full else new], np.float32)
        c = np.empty((H, W, 3), np.float32); c[:] = bg
        # the wall: big soft dots that swell on the beat, never the whole wall's brightness
        g = 90; yy, xx = np.mgrid[0:FLOOR // 2, 0:W // 2] * 2.0; off = (yy // g % 2) * g / 2
        d = np.hypot((xx + off) % g - g / 2, yy % g - g / 2); rad = (10 + 9 * pump) * (0.35 + yy / FLOOR); dots = cv2.resize(np.clip(rad - d, 0, 2).astype(np.float32) / 2, (W, FLOOR))[..., None]
        c[:FLOOR] = c[:FLOOR] * (1 - 0.13 * dots)
        # the camera: close on whoever is new, wider with each, wide for the crowd
        n = len(self.parts)
        def cam_of(k):
            if self.sections[k][0] is B.T.ALL: return (0.80, 540.0)
            xs = [self.slot[p] for p in self.sections[k][0]]; m = (min(xs) + max(xs)) / 2
            return ({1: 1.34, 2: 1.12}.get(len(xs), 1.0), m if len(xs) < 3 else 540.0)
        z1, x1 = cam_of(s); z0, x0 = cam_of(s - 1) if s > 1 else (z1, x1); q = ease(u / 0.24); z, cx = z0 + (z1 - z0) * q, x0 + (x1 - x0) * q
        z *= 1 + 0.018 * (self.kick[i] if 'Drums' in heard else 0) + (0.05 * ease((i - a) / max(1, b - a)) if not full else 0)
        cam = (z, cx)
        # the word on the wall, behind them
        if full and not end:
            for j, t in enumerate(self.ask): self.stamp(c, self.word(t, 700 if j == 0 and len(t) > 7 else 940, 176), 540, 318 + 172 * j, INK, 1.0)
        else:
            t = self.title.upper() if end else WORD[new]; lines = [t]
            if end and len(t) > 12: ws = t.split(); k = min(range(1, len(ws)), key=lambda k: abs(len(' '.join(ws[:k])) - len(' '.join(ws[k:])))) if len(ws) > 1 else 1; lines = [' '.join(ws[:k]), ' '.join(ws[k:])] if len(ws) > 1 else [t]
            lvl = self.env[new][min(i, self.n - 1)] if new else self.kick[i]; pop = 1 + 0.05 * float(lvl) - 0.25 * math.exp(-u * 16)
            for j, t in enumerate(lines): self.stamp(c, self.word(t, 960, 430 if len(lines) == 1 else 210), 540, (430 if len(lines) == 1 else 330 + 205 * j) if not end else (345 if len(lines) == 1 else 300 + 185 * j), PAPER if not full else INK, pop)
        # the crowd behind, a row a beat
        if full:
            up = [1.0] * len(self.rows) if not end else [spring((i - self.beats[min(len(self.beats) - 1, int(np.searchsorted(self.beats, a)) + k)]) / FPS) if i >= self.beats[min(len(self.beats) - 1, int(np.searchsorted(self.beats, a)) + k)] else 0.0 for k in range(len(self.rows))]
            for k in range(len(self.rows) - 1 if end else 3, -1, -1):
                h, base, row = self.rows[k]
                if up[k] <= 0: continue
                for x, dl, fl, ink in row:
                    if abs(540 + (x - cx) * z - 540) > 540 + h * z * 0.3: continue
                    col = None if self.last == 'natural' else self.pal[self.parts[(ink + k) % n]]
                    hop = 14 * self.kick[i] * (1 if (int(x) + k) % 2 else 0.4)
                    self.put(c, self.sprite(dl, i, ink=col, small=True), x, base + (1 - up[k]) * h * 0.8 - hop, h, flip=fl, cam=cam, shade=1 - 0.06 * k, clip=FLOOR)
        # the ones who are the parts
        for p in sorted(self.parts, key=lambda p: (p in heard, p == new)):
            on = p in heard; x = self.slot[p]; e = float(self.env[p][min(i, self.n - 1)]) if on else 0.0; sx = sy = 1.0; rot = 0.0; hop = 0.0
            if on:
                if p == 'Drums': k = float(self.kick[i]); sx, sy = 1 + 0.05 * k, 1 - 0.05 * k
                elif p == 'Bass': rot = 0.045 * math.sin(math.pi * (beat + ease(since / 0.18))) * min(1, e * 1.3)
                elif p == 'Vocals': sy = 1 + 0.035 * e
                else: rot = -0.03 * math.sin(math.pi * (beat + ease(since / 0.2)))
                if p == new: hop = 60 * math.sin(math.pi * min(1, u / 0.26)) if u < 0.26 else 0.0; sy *= 1 + 0.10 * (spring(u) - 1)
            i2 = i if on else a if not full else i                          # a shadow holds the pose it had when the part went
            self.put(c, self.sprite(self.delay[p], i2, dark=None if on else tuple(int(v * 0.52) for v in bg)), x, FLOOR - hop, self.hgt * (1 if on else 0.93), sx, sy, rot, cam=cam)
        c[FLOOR:] = INK
        im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)); dr = ImageDraw.Draw(im)
        # who is what: a tag on each one that is heard, in its colour, on the edge of the plate
        for p in self.parts:
            if p not in heard: continue
            X = 540 + (self.slot[p] - cx) * z; f = font(46 if n == 3 else 40); w = f.getlength(WORD[p]) + 40; X = min(W - 30 - w / 2, max(30 + w / 2, X)); y = FLOOR
            if full: col = self.pal[p]
            else: col = PAPER if p != new else INK
            dr.rounded_rectangle((X - w / 2, y - 40, X + w / 2, y + 32), 12, fill=col, outline=INK if col != INK else PAPER, width=5); dr.text((X, y - 4), WORD[p], font=f, fill=PAPER if col == INK or full else INK, anchor='mm')
        dr.text((540, FLOOR + 72), self.credit, font=self.f_credit, fill=PAPER, anchor='mm')
        x0, x1 = 190, 890; y = FLOOR + 112; dr.rounded_rectangle((x0, y, x1, y + 8), 4, fill=(70, 64, 78))
        for h_, fa, fb in self.sections:
            if i >= fa: dr.rounded_rectangle((x0 + (x1 - x0) * fa / self.n, y, x0 + (x1 - x0) * min(i, fb) / self.n, y + 8), 3, fill=self.pal['all' if h_ is B.T.ALL else h_[-1]])
        return np.asarray(im)

    # ---- the sound
    def sound(self, out):
        import soundfile as sf
        m, sr = sf.read(os.path.join(self.song_dir, 'master.ogg'), start=int(round(self.t0 * SR)), stop=int(round(self.t1 * SR)), always_2d=True); assert sr == SR
        m = m.astype(np.float32); m = np.repeat(m, 2, 1) if m.shape[1] == 1 else m; N = len(m); mix = np.zeros_like(m); full = float(np.sqrt(np.mean(m ** 2)) + 1e-9); h0 = float(json.load(open(os.path.join(self.hd, 'meta.json'))).get('start', 0.0))
        st = {p: sf.read(os.path.join(self.hd, p + '.flac'), start=int(round((self.t0 - h0) * SR)), frames=N, always_2d=True)[0].astype(np.float32) for p in self.parts}; self.gains = []
        for heard, fa, fb in self.sections:
            a, b = int(fa / FPS * SR), min(N, int(fb / FPS * SR))
            if heard is B.T.ALL: y = m[a:b].copy()
            else:
                y = sum(st[p][a:b] for p in heard); lvl = float(np.sqrt(np.mean(y ** 2)) + 1e-9)
                k = min(10 ** (B.LIFT / 20), full * 10 ** (-3 / 20) / lvl, 10 ** (4 / 20) * 0.89 / (float(np.abs(y).max()) + 1e-9)); y = y * k; self.gains.append(round(20 * math.log10(k), 1))
                t = 0.62; o = np.abs(y) > t; y = np.where(o, np.sign(y) * (t + (0.89 - t) * np.tanh((np.abs(y) - t) / (0.89 - t))), y).astype(np.float32)
            r = min(int(0.012 * SR), len(y) // 2); y[:r] *= np.linspace(0, 1, r)[:, None]; y[-r:] *= np.linspace(1, 0, r)[:, None]; mix[a:a + len(y)] += y
        sf.write(out, np.clip(mix, -1, 1), SR, subtype='PCM_16')

    def render(self, out):
        LV.forget_looks((set(), {}))
        if DRAFT:
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; sheet = Image.new('RGB', (360 * len(fs), 640))
            for j, f in enumerate(fs): sheet.paste(Image.fromarray(self.frame(f)).resize((360, 640), Image.LANCZOS), (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames', round(self.t0, 2), round(self.t1, 2), self.who, self.delay, [(len(h), a, b) for h, a, b in self.sections]); return
        tmp, wav = out[:-4] + '.part.mp4', out[:-4] + '.wav'; self.sound(wav)
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'), '-maxrate', os.environ.get('CQ_MAXRATE', '9M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '18M'),
                              '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 90 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait(); os.remove(wav)
        if p.returncode: sys.exit('encode failed')
        os.replace(tmp, out)
        json.dump(dict(K.record(), plan=dict(caption='%s, one part at a time.' % self.title, window=[round(self.t0, 2), round(self.t1, 2)], parts=list(self.parts), people=[self.who], lift_db=self.gains, own_credit=True, **LV.footage_record()), **LV.used_record()), open(out[:-4] + '.json', 'w'))
        print('done', out, K.record()['knobs'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (20.0, 40.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
