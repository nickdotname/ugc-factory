#!/usr/bin/env python3
"""A country's (or US state's) outline drawn by spinning circles, more circles on every stage, to a song: @fourier.reveal's
renderer (campaign circle_atlas).

    python studio/reveal_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/reveal_video.py SONG_DIR SEED SHEET.png --frames 0,150,300

The outline is a real country's coastline and borders (Natural Earth 1:110m, public domain: studio/reveal/shapes.json,
built by studio/reveal/build_shapes.py). Its Fourier series is computed here; stage one draws it with 3 circles in
one bar (two beats on a slow song), so a hint of the shape is there inside ~2 s, and every stage adds more (the biggest
terms first) until ~150 circles trace it almost exactly. Each later stage is one full turn of the circles, two beats
long, starting on a beat, and the video ends 3-4 beats after the answer (~8-12 s, whatever stretch nightly hands it). The number of circles and how far the
drawing is from the real outline (mean distance as a share of the country's longer side) are computed, never made up.
Then the answer: the real outline fills in and the name appears. The last frames fade back into frame 0 (loop).
Knobs (studio/knobs.py): country (the subject: a country or a US state; its level, easy or hard, follows from it),
palette, ask (the opening line, short only), finish (fade, or flood: the closed outline fills to the brim from the bottom
up, then the name), length.

`length` (2026-12-19 long 3 : short 1; since 2026-12-21 long 2 : mid 2 : short 1; short is everything above, kept so they can be
compared). **mid** (2026-12-21) is long's page at 15-21 s with two things taken out that gave it nothing to wait for: the ghost
(it showed the answer's outline on frame 0) and the stages past 64 circles (12 s in which the picture stopped changing). **long** is the
standard measured from the niche's top reels: 30-45 s, the circle count doubling 1, 2, 4 ... 256 (nine stages, the first
two half as long), so the guess gets easier step by step; the real outline as a faint ghost behind the drawing from frame
0; small at the top "No. 045" (the series, CQ_SERIES from nightly) and the promise "guess the country before N = 32"
(N = the first stage whose drawing is within 0.75% of the outline, at least 16: where it becomes plain for this shape); large at the bottom
"N = 16" and "error 6.4%" (the same measured distance as above), the song credit under them from frame 0; the fill starts
on the strongest downbeat 27-41 s in (long_plan), and the filled, named shape is held 2.5 s. The renderer takes the
seconds it needs from the song itself, starting at nightly's t0 (long_window); when the song cannot give 32 s the video
is drawn short and says so in its record.
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
import polish as _polish

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
CX, CY, SIZE = W / 2, 900.0, 800.0          # the outline's longer side on screen, centred inside the safe area
M = 1024                                    # samples round the outline
LADDER = [1, 2, 4, 8, 16, 32, 64, 128, 256]   # long: the circle count doubles every stage
SHARE = [.5, .5, .75, 1, 1, 1, 1.1, 1.1, 1.1]  # long: how the seconds before the fill are shared out (1 and 2 circles pass quickly)
MID_LADDER = [1, 2, 4, 8, 16, 32, 64]       # mid: it stops where the eye does (from 64 to 256 circles the outline moves by under a pixel or two)
MID_SHARE = [.7, .8, 1, 1.1, 1.1, 1, .9]
HOLD = 2.5                                  # long: seconds the filled, named shape is held (the frame people screenshot)
WHAT = {'country': 'country', 'state': 'US state'}
EASY_STATES = ['Texas', 'Florida', 'California', 'Alaska', 'Michigan', 'Louisiana', 'Oklahoma', 'Idaho']
EASY = ['the USA', 'Italy', 'Brazil', 'Australia', 'Japan', 'Great Britain', 'France', 'Spain', 'Mexico', 'Chile',
        'Canada', 'Greenland', 'Madagascar', 'Norway', 'Cuba', 'Vietnam', 'South Africa', 'Argentina', 'New Zealand (South Island)',
        'Thailand', 'Turkey', 'Portugal', 'Finland', 'Sweden']
DROP = set(json.load(open(os.path.join(HERE, 'reveal', 'shapes.json'))).get('drop') or ())   # too coarse at 1:110m, or a stray inner line (the list is in shapes.json: nightly reads it too)
PALETTES = {  # background, circles, arm, pen, text
    'chalk': ((30, 38, 36), (92, 108, 102), (150, 165, 160), (255, 214, 90), (236, 240, 232)),
    'blueprint': ((16, 46, 98), (64, 102, 160), (150, 185, 230), (255, 255, 255), (225, 236, 255)),
    'paper': ((240, 233, 216), (196, 186, 168), (120, 112, 100), (214, 58, 48), (38, 36, 44)),
    'night': ((9, 10, 20), (52, 56, 92), (110, 116, 170), (90, 232, 255), (236, 238, 250)),
}
GHOST = 0.22                                # long: the real outline behind the drawing, this far from the background towards the text colour
ASKS = {'name': 'name the country\nbefore the circles do', 'when': 'how many circles\nuntil you know it?',
        'early': 'this is a country.\nguess it early'}


def font(name, size, weight=None):
    p = os.path.join(REPO, 'fonts', name)
    f = ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()
    if weight:
        try: f.set_variation_by_axes([weight])
        except Exception: pass
    return f


def shapes():
    return json.load(open(os.path.join(HERE, 'reveal', 'shapes.json')))['shapes']


def series_no():
    """The number of this drawing in the page's series: CQ_SERIES (nightly counts them), else one past what the page's
    recipes hold."""
    try: return max(1, int(os.environ['CQ_SERIES']))
    except (KeyError, ValueError): pass
    try:
        es = [e for e in json.load(open(os.path.join(REPO, 'campaigns', 'circle_atlas', 'recipes.json'))).get('nightly', []) if e.get('style') == 'reveal']
        return max([len(es)] + [int(e.get('series') or 0) for e in es]) + 1
    except (OSError, ValueError): return 1


def long_window(song_dir, t0, need=46.0, least=32.0):
    """The stretch of the song a long video is cut from: from nightly's t0 for up to `need` seconds. When the song ends
    sooner than `least` seconds after t0, the latest section that leaves room; None when there is none."""
    import soundfile as sf
    m = next((os.path.join(song_dir, 'master' + e) for e in ('.ogg', '.flac', '.wav') if os.path.exists(os.path.join(song_dir, 'master' + e))), None)
    if not m: return None
    dur = sf.info(m).duration - 0.3
    if dur - t0 < least:
        try: starts = [float(x['start']) for x in json.load(open(os.path.join(song_dir, 'song.json'))).get('sections', [])]
        except (OSError, ValueError): starts = []
        starts = [x for x in starts if dur - x >= least + 4]
        if not starts: return None
        t0 = max(starts)
    return round(t0, 2), round(min(dur, t0 + need), 2)


def long_plan(beats, kicks, drums, n, share=SHARE, lo=26.9, hi=41.5, near=33.0):
    """Where a long video's stages fall. beats: [(beat number in the song, frame)], kicks: frames, drums: loudness per
    frame, n: frames on hand. -> (cuts, end) or None: cuts are the ten frames the nine stages start and stop on (the
    last is the fill), every one a beat; end is the video's length in frames.

    The fill lands on a strong beat: of the beats 27-41 s in (so the video runs 30-45 s), the one that scores best on
    being a downbeat (beat 0 of the song is its first downbeat), the first of two or four bars, a kick on it, the drums
    louder after it than before, and being near 33 s."""
    tail = int(round((Video.FLOOD + HOLD) * FPS)) + 9                         # the flood, the hold, the loop fade
    kicks = np.asarray(kicks, int); best = None
    for j, (b, f) in enumerate(beats):
        f = int(round(f)); t = f / FPS
        if f < 0 or not lo <= t <= hi or f + tail > n: continue
        sc = 3.0 * (b % 4 == 0) + 1.5 * (b % 8 == 0) + 1.0 * (b % 16 == 0)
        sc += 2.0 * bool(len(kicks) and np.min(np.abs(kicks - f)) <= 2)
        sc += float(np.mean(drums[f:f + FPS]) - np.mean(drums[max(0, f - FPS):f])) - abs(t - near) / 6.0
        if best is None or sc > best[0]: best = (sc, j)
    if best is None: return None
    j = best[1]; bf = [int(round(f)) for _, f in beats]
    first = next(k for k, f in enumerate(bf) if f >= 0)
    cum = np.cumsum(share) / sum(share); cuts = [0]
    for c in cum[:-1]:
        k = j - 2 * int(round((j - (first + c * (j - first))) / 2))          # an even number of beats before the fill
        cuts.append(bf[max(first, min(j, k))])
    cuts.append(bf[j])
    if any(b - a < FPS for a, b in zip(cuts[:-1], cuts[1:])): return None     # a stage under a second: the stretch is too short
    return cuts, bf[j] + tail


def outline(name):
    d = json.load(open(os.path.join(HERE, 'reveal', 'shapes.json')))['shapes'][name]
    p = np.array(d['pts'], float); p = np.r_[p, p[:1]]
    seg = np.hypot(*np.diff(p, axis=0).T); s = np.r_[0, np.cumsum(seg)]; u = np.linspace(0, s[-1], M, endpoint=False)
    z = np.interp(u, s, p[:, 0]) + 1j * np.interp(u, s, p[:, 1])
    if np.sum(z.real * np.roll(z.imag, -1) - np.roll(z.real, -1) * z.imag) < 0: z = z[::-1]     # always counter-clockwise
    return z


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1
        r = random.Random(seed)
        every = shapes(); names = [n for n in every if n not in DROP]
        pool = sorted(names)                    # one knob over every subject, countries and US states (nightly keeps it fresh: 60 days)
        # 2026-12-19: hard ones 3 : 1 (the research pass and the 12-18 audit: "default hard"). Easy ones were 6 : 1 for the
        # account's first three weeks (2026-11-27 to 2026-12-18), then 3 : 1 for a day.
        self.country = K.pick('country', pool, r, weights=[1 if n in EASY or n in EASY_STATES else 3 for n in pool])
        self.level = 'easy' if self.country in EASY or self.country in EASY_STATES else 'hard'
        self.kind = every[self.country].get('kind', 'country'); self.what = WHAT.get(self.kind, self.kind)
        pal = PALETTES[K.pick('palette', sorted(PALETTES), r)]
        self.bg, self.ring, self.arm, self.pen, self.ink = [np.array(c, np.float32) for c in pal]
        self.ask = K.pick('ask', sorted(ASKS), r)
        # `finish` (2026-12-02, docs/brain/research/satisfying-artsy.md), on its own dice so older seeds come out as before:
        # fade = the real outline tints in over 0.5 s (as before); flood = the pen closes the loop with a flash, then the
        # shape fills with its colour from the bottom up, a wavy surface rising to the brim in ~0.8 s, and the name lands
        # the moment it is full (the satisfying end state: a closed outline, filled exactly, nothing over the line).
        self.finish = K.pick('finish', ['fade', 'flood'], random.Random(seed * 13 + 5))
        # `length` (2026-12-19), on its own dice: long = the 30-45 s doubling ladder with the ghost outline (module docstring)
        self.length = K.pick('length', ['long', 'mid', 'short'], random.Random(seed * 29 + 11), weights=[2, 2, 1])
        self.long = self.length in ('long', 'mid')              # the same page; mid has no ghost and stops at 64 circles
        if self.long:
            win = long_window(song_dir, t0) if self.length == 'long' else long_window(song_dir, t0, 24.0, 20.0)
            if win: t0, t1 = win; self.t0, self.t1 = t0, t1
            else: self.short_instead('the song has too little left')
        a = audio.load(self.slug, t0, t1); self.n = n = a['n']; self.spb = a['spb']
        self.kick = audio.hits(a['kicks'], n, 7.0)
        song = json.load(open(os.path.join(song_dir, 'song.json'))); self.title = song.get('title', self.slug)
        self.credit = '♪ %s — %s' % (self.title.lower(), song.get('artist', 'Close Quarters').lower())
        self.song_line = '%s — %s' % (self.title, song.get('artist', 'Close Quarters'))       # long: in its real case, so it can be searched
        self.series = series_no()

        # The series: z(t) = sum c_k e^{ikt}, terms biggest first (the constant term is the centre and stays put).
        z = outline(self.country); c = np.fft.fft(z) / M; k = np.fft.fftfreq(M, 1 / M).astype(int)
        order = [j for j in np.argsort(-np.abs(c)) if k[j] != 0]
        w, h = np.ptp(z.real), np.ptp(z.imag); self.size = min(SIZE / w, 740.0 / h)     # wide ones 800 px across, tall ones 740 px high
        self.c0 = c[k == 0][0]; self.terms = [(int(k[j]), c[j]) for j in order]; self.true = z

        # Stages on the beat grid: one full turn each, whole beats long; the answer gets the last beats.
        if self.long:
            plan = long_plan(a['beats'], a['kicks'], a['drums'], n) if self.length == 'long' else long_plan(a['beats'], a['kicks'], a['drums'], n, MID_SHARE, 12.4, 18.5, 15.0)
            if plan is None: self.short_instead('no strong beat to fill on in %s %.1f-%.1f s' % (self.slug, t0, t1))
        if self.long:
            cuts, end = plan; ladder = [N for N in (LADDER if self.length == 'long' else MID_LADDER) if N <= len(self.terms)]; cuts = cuts[:len(ladder)] + cuts[-1:]
            self.ladder = ladder; self.n = n = end; self.t1 = t0 + n / FPS; self.kick = self.kick[:n]
            self.stages = [(cuts[j], cuts[j + 1], ladder[j]) for j in range(len(ladder))]; self.reveal = cuts[-1]
            self.credit = ''                 # long draws its own line from frame 0 (song_line): the `credit` knob is persistent | both
            self.finish_setup(z); K.drop('ask')
            self.promise = next((N for N in ladder if self.err[N] < 0.75), ladder[-1])   # the first stage within 0.75% of the outline: by then it is plain
            self.promise = min(max(self.promise, 16), ladder[-2])
            return
        bf = [int(round(f)) for _, f in a['beats'] if 0 <= f < n]
        B = len(bf)
        if B < 12: print('not rendered: %d beats is too short for the circles to get anywhere (%s %.1f-%.1f s)' % (B, self.slug, t0, t1)); sys.exit(3)
        rev = 4 if B >= 18 else 3
        one = 4 if bf[4] <= 2.5 * FPS else 2                                  # stage one: one bar of 3 circles (two beats on a slow song)
        # every later stage is two beats, and the video ends a few beats after the name (2026-11-28): the 1,435-view Finland
        # was a 12 s cut whose circles reached 17 by ~3 s and 150 by ~5 s; the 157-view Great Britain was a 23 s cut that sat
        # on 2 circles for 3 s and stepped every 3 s (up to 8 beats a stage), naming the country at 20 s. A longer stretch
        # is not filled any more: it is cut after the answer, so every video has Finland's pace (~8-12 s).
        per = 2
        st = 1 + max(1, min(6, (B - rev - one) // per))
        ladder = sorted(set(int(round(x)) for x in np.geomspace(3, 150, st)))
        self.ladder = ladder
        ends = np.cumsum([one] + [per] * (len(ladder) - 1))
        last = int(ends[-1]) + rev                                            # the beat the answer's hold ends on: 3-4 beats,
        while last < B - 1 and ends[-1] < B and bf[last] - bf[int(ends[-1])] < 2.4 * FPS: last += 1   # and at least 2.4 s
        if last < B:                                                          # stop there: the stretch is cut to the reveal
            self.n = n = bf[last]; self.t1 = t0 + n / FPS; self.kick = self.kick[:n]
        cuts = [0] + [bf[min(B - 1, int(e))] for e in ends]
        self.stages = [(cuts[j], cuts[j + 1], ladder[j]) for j in range(len(ladder))]
        self.reveal = cuts[-1]
        self.finish_setup(z)

    def short_instead(self, why):
        """A long video that cannot be made here is drawn short, and recorded as short."""
        print('reveal: drawn short (%s)' % why, flush=True); self.length = 'short'; self.long = False; K.CHOSEN['length'] = 'short'

    def finish_setup(self, z):
        th = np.linspace(0, 2 * np.pi, M, endpoint=False)
        self.curves, self.err = {}, {}
        for N in self.ladder:
            zz = self.c0 + sum(cc * np.exp(1j * kk * th) for kk, cc in self.terms[:N])
            self.curves[N] = zz; self.err[N] = float(np.mean(np.abs(zz - z))) * 100   # longer side is 1
        self.f_big = font('Montserrat-ExtraBold.ttf', 74); self.f_name = font('Anton-Regular.ttf', 150)
        self.f_num = font('DejaVuSansMono-Bold.ttf', 66); self.f_mid = font('Figtree.ttf', 46); self.f_small = font('Figtree.ttf', 38); self.f_credit = font('DejaVuSansMono-Bold.ttf', 26)
        self._first = None
        if self.long:
            self.f_n = font('DejaVuSansMono-Bold.ttf', 96); self.f_err = font('DejaVuSansMono-Bold.ttf', 56)
            self.f_promise = font('Figtree.ttf', 50, 700); self.f_tag = font('DejaVuSansMono-Bold.ttf', 36)
            self.f_song = font('Figtree.ttf', 36, 600); self.f_src = font('Figtree.ttf', 30, 500)
            self.ghost = tuple(float(x) for x in self.bg * (1 - GHOST) + self.ink * GHOST)

    def P(self, z):
        return np.c_[CX + self.size * z.real, (885.0 if self.long else CY) - self.size * z.imag]   # long: 15 px higher, clear of the large N

    def stage(self, i):
        for j, (a, b, N) in enumerate(self.stages):
            if a <= i < b: return j, a, b, N
        return None

    def draw(self, i):
        img = np.empty((H, W, 3), np.float32); img[:] = self.bg; k = float(self.kick[min(i, self.n - 1)])
        glow = np.zeros_like(img)
        S16 = lambda x, y: (int(round(x * 16)), int(round(y * 16)))
        s = self.stage(i); long = self.long
        if self.length == 'long':                                                               # the real outline, faint, under everything, from frame 0
            cv2.polylines(img, [(self.P(self.true) * 16).astype(np.int32)], True, self.ghost, 2, cv2.LINE_AA, 4)
        if s is not None:
            j, a, b, N = s; u = (i - a) / max(1, b - a); th = 2 * np.pi * u
            if j > 0:                                                          # the last turn's drawing, fading
                prev = self.P(self.curves[self.stages[j - 1][2]])
                f = 0.45 * (1 - min(1.0, u * 2.5))
                if f > 0.01: cv2.polylines(img, [(prev * 16).astype(np.int32)], True, tuple(float(x) for x in self.bg * (1 - f) + self.pen * f), 3, cv2.LINE_AA, 4)
            m = int(u * M); pts = self.P(self.curves[N][:m + 1])
            if len(pts) > 1:
                cv2.polylines(glow, [(pts * 16).astype(np.int32)], False, tuple(float(x) for x in self.pen), 14, cv2.LINE_AA, 4)
                cv2.polylines(img, [(pts * 16).astype(np.int32)], False, tuple(float(x) for x in self.pen), 6, cv2.LINE_AA, 4)
            pos = self.c0; arms = [pos]
            for kk, cc in self.terms[:N]:
                pos = pos + cc * np.exp(1j * kk * th); arms.append(pos)
            xy = self.P(np.array(arms))
            for q in range(len(arms) - 1):
                rad = self.size * abs(self.terms[q][1])
                if rad >= 2.0: cv2.circle(img, S16(*xy[q]), int(rad * 16), tuple(float(x) for x in self.ring), 2, cv2.LINE_AA, 4)
            cv2.polylines(img, [(xy * 16).astype(np.int32)], False, tuple(float(x) for x in self.arm), 2, cv2.LINE_AA, 4)
            cv2.circle(glow, S16(*xy[-1]), int((16 + 10 * k) * 16), tuple(float(x) for x in self.pen), -1, cv2.LINE_AA, 4)
            cv2.circle(img, S16(*xy[-1]), int((7 + 3 * k) * 16), (255.0, 255.0, 255.0), -1, cv2.LINE_AA, 4)
        elif self.finish == 'flood':                                           # the answer, poured in
            img = self.flood(img, glow, i, k); last = self.P(self.curves[self.ladder[-1]])
            cv2.polylines(glow, [(last * 16).astype(np.int32)], True, tuple(float(x) for x in self.pen), 14, cv2.LINE_AA, 4)
            cv2.polylines(img, [(last * 16).astype(np.int32)], True, tuple(float(x) for x in self.pen), 6, cv2.LINE_AA, 4)
        else:                                                                  # the answer
            u = min(1.0, (i - self.reveal) / (0.5 * FPS)); last = self.P(self.curves[self.ladder[-1]])
            true = self.P(self.true)
            fill = img.copy(); cv2.fillPoly(fill, [(true * 16).astype(np.int32)], tuple(float(x) for x in self.pen), cv2.LINE_AA, 4)
            al = 0.85 if long else 0.32                                         # long ends on a filled shape either way
            img = img * (1 - al * u) + fill * al * u
            cv2.polylines(glow, [(last * 16).astype(np.int32)], True, tuple(float(x) for x in self.pen), 14, cv2.LINE_AA, 4)
            cv2.polylines(img, [(last * 16).astype(np.int32)], True, tuple(float(x) for x in self.pen), 6, cv2.LINE_AA, 4)
        img = img + cv2.GaussianBlur(glow, (0, 0), 12) * (0.55 + 0.35 * k)

        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); ink = tuple(int(x) for x in self.ink)
        sub = tuple(int(x) for x in self.ink * 0.62 + self.bg * 0.38)
        if long: self.words(d, i, s, ink, sub); return np.asarray(im)
        if s is not None:
            j, a, b, N = s
            d.multiline_text((W / 2, 340), ASKS[self.ask].replace('country', self.what), font=self.f_big, fill=ink, anchor='mm', align='center', spacing=14)
            d.text((W / 2, 480), 'level: %s' % self.level, font=self.f_small, fill=sub, anchor='mm')
            pop = 1.0 + 0.25 * max(0.0, 1 - (i - a) / 6.0) if j > 0 else 1.0
            fn = font('DejaVuSansMono-Bold.ttf', int(66 * pop)) if pop > 1.001 else self.f_num
            d.text((W / 2, 1350), '%d circle%s' % (N, '' if N == 1 else 's'), font=fn, fill=tuple(int(x) for x in self.pen), anchor='mm')
            d.text((W / 2, 1415), 'off by %s%% of its size' % ('%.0f' % self.err[N] if self.err[N] >= 1.5 else '%.1f' % max(0.1, self.err[N])),
                   font=self.f_mid, fill=sub, anchor='mm')
        elif self.finish == 'flood' and i < self.reveal + self.FLOOD * FPS:     # the name waits until it is full
            d.text((W / 2, 1350), 'drawn with %d circles' % self.ladder[-1], font=self.f_mid, fill=sub, anchor='mm')
        else:
            t0 = self.reveal + (self.FLOOD * FPS if self.finish == 'flood' else 0)
            u = min(1.0, (i - t0) / (0.35 * FPS)); sc = 0.8 + 0.2 * u
            name = self.country.split(' (')[0].upper(); f = font('Anton-Regular.ttf', int(150 * sc))
            while d.textlength(name, font=f) > 820 and f.size > 60: f = font('Anton-Regular.ttf', f.size - 8)
            d.text((W / 2, 360), name, font=f, fill=ink, anchor='mm')
            extra = {'New Zealand (South Island)': ' (south island)', 'Japan': ' (honshu, its biggest island)'}.get(self.country, '')
            d.text((W / 2, 1350), 'drawn with %d circles%s' % (self.ladder[-1], extra), font=self.f_mid, fill=sub, anchor='mm')
            d.text((W / 2, 1412), 'outline: natural earth', font=self.f_small, fill=sub, anchor='mm')
        d.text((W / 2, 1470), self.credit, font=self.f_credit, fill=sub, anchor='mm')   # inside Instagram's safe area
        return np.asarray(im)

    def words(self, d, i, s, ink, sub):
        """Everything written on a long video, inside Instagram's safe area (y 250-1500): the series number and the
        promise small at the top, N and the error large at the bottom, the song under them; at the end the name."""
        pen = tuple(int(x) for x in self.pen)
        named = s is None and i >= self.reveal + (self.FLOOD * FPS if self.finish == 'flood' else 0)
        if not named:
            d.text((W / 2, 286), 'No. %03d  ·  level: %s' % (self.series, self.level), font=self.f_tag, fill=sub, anchor='mm')
            d.text((W / 2, 352), 'guess the %s before N = %d' % (self.what, self.promise), font=self.f_promise, fill=ink, anchor='mm')
        else:
            t0 = self.reveal + (self.FLOOD * FPS if self.finish == 'flood' else 0); sc = 0.8 + 0.2 * min(1.0, (i - t0) / (0.35 * FPS))
            d.text((W / 2, 286), 'No. %03d  ·  %s' % (self.series, self.what), font=self.f_tag, fill=sub, anchor='mm')
            name = self.country.split(' (')[0].upper(); f = font('Anton-Regular.ttf', int(128 * sc))
            while d.textlength(name, font=f) > 860 and f.size > 56: f = font('Anton-Regular.ttf', f.size - 6)
            d.text((W / 2, 392), name, font=f, fill=ink, anchor='mm')
            extra = {'New Zealand (South Island)': 'south island  ·  ', 'Japan': 'honshu, its biggest island  ·  '}.get(self.country, '')
            d.text((W / 2, 484), extra + 'outline: Natural Earth', font=self.f_src, fill=sub, anchor='mm')
        if s is not None: j, a, N = s[0], s[1], s[3]
        else: j, a, N = 0, 0, self.ladder[-1]
        pop = 1.0 + 0.22 * max(0.0, 1 - (i - a) / 6.0) if j > 0 else 1.0
        fn = font('DejaVuSansMono-Bold.ttf', int(96 * pop)) if pop > 1.001 else self.f_n
        d.text((W / 2, 1338), 'N = %d' % N, font=fn, fill=pen, anchor='mm')
        e = self.err[N]
        d.text((W / 2, 1420), 'error %s%%' % ('%.0f' % e if e >= 9.95 else '%.1f' % e if e >= 0.995 else '%.2f' % max(0.01, e)), font=self.f_err, fill=ink, anchor='mm')
        cr = getattr(self, 'song_credit', None)
        if cr is not None and cr.active and cr.card_on(i) and i >= cr.start + 4: return     # the `credit` knob's end card takes the line's place
        tw = d.textlength(self.song_line, font=self.f_song); x = W / 2 - (tw + 46) / 2; y = 1480
        d.arc((x, y - 13, x + 30, y + 17), 180, 360, fill=sub, width=4)                    # headphones, drawn (no emoji font on the runners)
        d.rounded_rectangle((x - 3, y - 1, x + 6, y + 15), 3, fill=sub); d.rounded_rectangle((x + 24, y - 1, x + 33, y + 15), 3, fill=sub)
        d.text((x + 46, y), self.song_line, font=self.f_song, fill=sub, anchor='lm')

    FLOOD = 0.8                                                                # seconds from the closed loop to the brim

    def flood(self, img, glow, i, k):
        """The real outline filling with the pen's colour from the bottom up; a flash where the pen closed the loop."""
        if not hasattr(self, '_mask'):
            m = np.zeros((H, W), np.uint8); true = self.P(self.true)
            cv2.fillPoly(m, [(true * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); self._mask = m.astype(np.float32) / 255
            ys = np.nonzero(m.max(1))[0]; self._y0, self._y1 = float(ys.min()), float(ys.max())
            self._end = self.P(np.array([self.curves[self.ladder[-1]][0]]))[0]  # where every turn starts and ends
        t = (i - self.reveal) / FPS; u = min(1.0, t / self.FLOOD); e = 1 - (1 - u) ** 2.2
        if t < 0.45:                                                           # the loop closes: a ring flashes out from the pen
            rr = 10 + 260 * (t / 0.45) ** 0.6; a = 1 - t / 0.45
            cv2.circle(glow, (int(self._end[0] * 16), int(self._end[1] * 16)), int(rr * 16), tuple(float(x) * a for x in self.pen), 5 * 16 // 16 + 4, cv2.LINE_AA, 4)
        lvl = self._y1 + 6 - (self._y1 - self._y0 + 40) * e                    # the surface: rises past the top, so it ends full
        xs = np.arange(W, dtype=np.float32)
        surf = lvl + (1 - u) * (9 * np.sin(xs / 46 + t * 9) + 5 * np.sin(xs / 19 - t * 13))
        yy = np.arange(H, dtype=np.float32)[:, None]
        liq = np.clip(yy - surf[None, :] + 1, 0, 1) * self._mask
        shade = 0.78 + 0.22 * np.clip((yy - surf[None, :]) / 220.0, 0, 1)        # lighter under the surface, deeper below
        col = self.pen[None, None, :] * (0.55 + 0.45 * shade[..., None]) + self.bg * (0.45 - 0.45 * shade[..., None])
        a = 0.88 * liq[..., None]
        img = img * (1 - a) + col * a
        if u < 1:                                                              # a bright line on the surface while it rises
            line = np.clip(1 - np.abs(yy - surf[None, :]) / 3.0, 0, 1) * self._mask
            glow += line[..., None] * np.array([255.0, 255.0, 255.0], np.float32) * 0.8
        else:                                                                  # full: one soft pulse through the shape
            p = max(0.0, 1 - (t - self.FLOOD) / 0.4)
            glow += self._mask[..., None] * self.pen * 0.35 * p
        return img

    def frame(self, i):
        o = self.draw(i); tail = 9
        if i >= self.n - tail:                                                 # fade into frame 0, so the reel loops
            if self._first is None: self._first = self.draw(0).astype(np.float32)
            a = (i - (self.n - tail) + 1) / (tail + 1)
            o = (o.astype(np.float32) * (1 - a) + self._first * a).astype(np.uint8)
        return o

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640)) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames', 'stages', self.stages, 'reveal', self.reveal); return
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
        rec = K.record(); rec['outline_source'] = 'Natural Earth 1:110m countries, 1:50m US states (public domain)'
        rec['kind'] = self.kind; rec['seconds'] = round(self.n / FPS, 2); rec['drawn'] = [round(self.t0, 2), round(self.t1, 2)]
        if self.long: rec.update(series=self.series, own_credit=True, ladder=self.ladder, promise=self.promise)   # own_credit: nightly burns no end card over the held frame
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


Video.frame = _polish.wrap(Video.frame, 'reveal')      # bloom, grain, grade, vignette: studio/polish.py
import opener as _opener
_opener.attach(Video, 'reveal', None)      # the `opener` knob: what moves in the first 1.2 s (studio/opener.py)
_credit.attach(Video, 'reveal')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 50.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
