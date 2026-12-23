#!/usr/bin/env python3
"""Where's the best spot for bass? Two little dancers cross a dance floor looking for the bass, over a heat map of the
real bass note of the song in that room, and the sound changes as they walk (the music-theory page, style `bassspot`).

    python studio/bassspot_video.py SONG_DIR SEED OUT.mp4                 (CQ_WINDOW="t0,t1")
    python studio/bassspot_video.py SONG_DIR SEED SHEET.png --frames 20,200,400
    CQ_KNOBS='{"room":"club"}' forces knobs.

After a reel Dylan sent (2026-12-18, @thebasstheory.co "WHERE'S THE BEST SPOT FOR BASS?", 720 x 1280, 15 s): a small
kicker, a two-line question (second line cyan), two speakers and a DJ box over a square floor coloured from weak
(slate blue) to strong (magenta), with a pink beam down the middle; two chibi dancers start in a cold corner, stop at
"A / WEAKER BASS", keep moving along a dashed trail and end on the hot spot, "B / FOUND IT.", in rings that pulse;
under the floor a weak-to-strong legend, a status line, a ten-step meter, one line and the brand.

Ours computes what theirs illustrates:
* The field is the song's own bass note in that stretch (the strongest 30-160 Hz peak of the master), from the two
  speakers and their reflections off the four walls (image sources, one bounce each way, 2D). The beam down the middle
  is real: every point on it is the same distance from both speakers. The label gives the note and its frequency.
* The sound follows the dancers: the master is split at 150 Hz and the low part is turned down by how weak the field
  is where the lead dancer stands (down to -14 dB in the cold corner), so the viewer hears the bass arrive at B.
* Ours starts on the hot spot (2026-12-22): the bass at once, then they walk off it and it goes, and the rest is finding it again.
* No question to the comments; the outro is the song credit.
Knobs: room (the floor's size and wall reflectivity), ask (the question)."""
import json, math, os, random, subprocess, sys
import numpy as np
import soundfile as sf
import cairocffi as cairo
from scipy.signal import butter, sosfiltfilt

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, 'mathviz'), os.path.join(HERE, 'csviz')): sys.path.insert(0, p)
import knobs as K
import beat as audio
import core
import duo
from core import W, H, FPS, text, text_w, rrect, rgb, clamp, out_cubic, smooth, smoother, lerp, mixc

core.FONT['jb'] = os.path.join(core.REPO, 'fonts', 'JetBrainsMono-Bold.ttf')
S = W / 720.0
BRAND = 'SONIC DANCER'
CYAN, PINK, WHITE, GREY = (78, 214, 226), (244, 64, 140), (240, 242, 246), (150, 154, 170)
BG = (22, 24, 34)
ROOMS = {'club': (8.0, 8.0, 0.45), 'basement': (6.0, 6.0, 0.6), 'hall': (11.0, 11.0, 0.35)}   # width, depth (m), wall reflection
ASKS = {'spot': ("WHERE'S THE BEST", 'SPOT FOR BASS?'), 'stand': ('WHERE SHOULD', 'YOU STAND?'), 'hits': ('WHERE DOES THE', 'BASS HIT HARDEST?')}
NOTES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
FX, FY, FW = 65 * S, 368 * S, 590 * S            # the floor panel (square)
GRID = 160


def note_of(f):
    m = int(round(69 + 12 * math.log2(f / 440.0))); return '%s%d' % (NOTES[m % 12], m // 12 - 1)


def pitch(f):
    """'61 Hz (B1)'; the note is named only when the peak is within a quarter of a semitone of it (Hair of the Dog's 38 Hz
    sits between two notes, and a wrong name is worse than none)."""
    m = 69 + 12 * math.log2(f / 440.0)
    return '%d Hz%s' % (round(f), ' (%s)' % note_of(f) if abs(m - round(m)) <= 0.25 else '')


def bass_note(y, sr):
    """The strongest 30-160 Hz peak of the stretch (Hz)."""
    m = y.mean(1) if y.ndim > 1 else y
    n = 1 << int(math.log2(min(len(m), sr * 8)))
    mags = []
    for s0 in range(0, len(m) - n + 1, max(1, (len(m) - n) // 4 or 1)):
        seg = m[s0:s0 + n] * np.hanning(n); mags.append(np.abs(np.fft.rfft(seg)))
    mag = np.mean(mags, 0); fr = np.fft.rfftfreq(n, 1 / sr)
    band = (fr >= 30) & (fr <= 160)
    return float(fr[band][np.argmax(mag[band])])


def field(f, room_w, room_d, refl):
    """|pressure| on a GRID x GRID floor from two speakers at the top wall, with first-order wall images (2D)."""
    k = 2 * math.pi * f / 343.0
    xs = (np.arange(GRID) + 0.5) / GRID * room_w; ys = (np.arange(GRID) + 0.5) / GRID * room_d
    X, Y = np.meshgrid(xs, ys)
    p = np.zeros_like(X, dtype=complex)
    for sx in (room_w * 0.28, room_w * 0.72):
        sy = 0.6
        imgs = [(sx, sy, 1.0), (-sx, sy, refl), (2 * room_w - sx, sy, refl), (sx, -sy, refl), (sx, 2 * room_d - sy, refl),
                (-sx, -sy, refl * refl), (2 * room_w - sx, 2 * room_d - sy, refl * refl), (-sx, 2 * room_d - sy, refl * refl), (2 * room_w - sx, -sy, refl * refl)]
        for ix, iy, g in imgs:
            r = np.hypot(X - ix, Y - iy) + 1.2
            p += g * np.exp(1j * k * r) / np.sqrt(r)
    a = np.abs(p)
    walk = a[int(GRID * 0.38):int(GRID * 0.86), int(GRID * 0.1):int(GRID * 0.9)]      # where people stand
    lo, hi = np.percentile(walk, 3), walk.max()
    return np.clip((a - lo) / (hi - lo), 0, 1)


class Run:
    def __init__(self, song_dir, seed, t0):
        self.song_dir = song_dir; self.slug = os.path.basename(os.path.normpath(song_dir))
        r = random.Random(seed * 7919 + 41)
        self.room = K.pick('room', list(ROOMS), r, weights=[2, 1, 1])
        self.ask = K.pick('ask', list(ASKS), r, weights=[3, 1, 1])
        song = self.song = json.load(open(os.path.join(song_dir, 'song.json')))
        tempo = float(song['tempo'])
        nb = int(max(8, 4 * round(15.0 * tempo / 240.0))); self.nb = nb
        master = os.path.join(song_dir, 'master.ogg'); dur = sf.info(master).duration
        last = math.floor((audio.beat_of_time(song, dur) - nb - 1) / 4) * 4
        b0 = max(0, min(int(math.ceil(audio.beat_of_time(song, t0) / 4.0 - 1e-6) * 4), last))
        self.b0 = b0; self.ts = audio.time_of_beat(song, b0); self.te = audio.time_of_beat(song, b0 + nb)
        self.n = int(round((self.te - self.ts) * FPS))
        self.bpos = np.array([audio.beat_of_time(song, self.ts + i / FPS) - b0 for i in range(self.n)])
        sr = sf.info(master).samplerate
        self.y, self.sr = sf.read(master, start=int(self.ts * sr), stop=int(self.te * sr), dtype='float32', always_2d=True)
        self.f = bass_note(self.y, sr)
        rw, rd, refl = ROOMS[self.room]
        self.F = field(self.f, rw, rd, refl)
        a = audio.load(self.slug, self.ts, self.te)
        self.kick = audio.hits(a['kicks'], self.n, 7.0) if len(a.get('kicks', [])) else np.zeros(self.n)
        self.title = song.get('title', self.slug); self.artist = song.get('artist', 'Close Quarters')
        self.path(r)
        self.heat = self.heatmap()
        self.frame = core.Frame(seed)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.frame.bg = np.dstack([np.full((H, W), BG[2]), np.full((H, W), BG[1]), np.full((H, W), BG[0]), np.full((H, W), 255)]).astype(np.uint8)
        self.frame.vig = np.clip(self.frame.vig * 1.1, 0, 1)

    # -- where they go --
    def path(self, r):
        F = self.F; g = GRID
        sm = F.copy()
        lo, hi, xl, xr = int(g * 0.4), int(g * 0.84), int(g * 0.14), int(g * 0.86)   # not under the speakers, not at a wall
        sub = sm[lo:hi, xl:xr]
        iy, ix = np.unravel_index(np.argmax(sub), sub.shape); self.B = np.array([ix + xl, iy + lo], float) / g
        # A: a cold spot in the lower-left or lower-right half, away from B
        best, A = 9, None
        side = 0 if self.B[0] > 0.5 else 1
        for _ in range(4000):
            x = r.uniform(0.12, 0.42) + side * 0.46; y = r.uniform(0.45, 0.85)
            v = F[int(y * g), int(x * g)]
            if v < best and np.hypot(x - self.B[0], y - self.B[1]) > 0.35: best, A = v, np.array([x, y])
        self.A = A
        start = self.B                                    # they are on the hot spot at frame 0, and walk off it
        mid = (A + self.B) / 2 + np.array([r.uniform(-0.12, 0.12), r.uniform(0.02, 0.12)])
        self.pts = [start, A, mid, self.B]

    def pos(self, b):
        """Where the lead dancer is at beat b (0..1 floor coords) and how far through the story we are."""
        nb = self.nb; s1, s2, s3 = 3.0, nb * 0.32, nb * 0.68      # 2026-12-22: half the viewers left while nothing happened for two seconds; now the bass is there at once, and gone by the second bar
        p0, pA, pM, pB = self.pts
        if b < s1: return p0, 'here'
        if b < s1 + 3: return p0 + (pA - p0) * smoother((b - s1) / 3), 'gone'
        if b < s2: return pA, 'A'
        if b < s3:
            u = smoother((b - s2) / (s3 - s2))
            q = (1 - u) ** 2 * pA + 2 * (1 - u) * u * pM + u * u * pB
            return q, 'move'
        return pB, 'B'

    def value(self, q):
        g = GRID; x = int(clamp(q[0], 0, 0.999) * g); y = int(clamp(q[1], 0, 0.999) * g)
        return float(self.F[y, x])

    # -- the floor --
    def heatmap(self):
        F = self.F
        lo, mid, hi = np.array([46, 64, 92]), np.array([108, 60, 118]), np.array([236, 58, 138])
        t = F[..., None] ** 1.3
        col = np.where(t < 0.5, lo + (mid - lo) * (t / 0.5), mid + (hi - mid) * ((t - 0.5) / 0.5))
        import cv2
        n = int(FW)
        img = cv2.resize(col.astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC)
        img = np.clip(img, 0, 255).astype(np.uint8)
        bgra = np.dstack([img[..., 2], img[..., 1], img[..., 0], np.full((n, n), 255, np.uint8)]).copy()
        self._heat_arr = bgra
        return cairo.ImageSurface.create_for_data(memoryview(bgra.reshape(-1)), cairo.FORMAT_ARGB32, n, n, n * 4)

    def fxy(self, q): return FX + q[0] * FW, FY + q[1] * FW

    def floor(self, c, b, kick, a):
        c.save(); rrect(c, FX, FY, FW, FW, 10 * S); c.clip()
        c.set_source_surface(self.heat, FX, FY); c.paint_with_alpha(a)
        # speaker rings and a faint dot grid
        c.set_line_width(1.2 * S)
        for sx in (0.28, 0.72):
            for k in range(1, 6):
                rr = (k * 0.18 + (b * 0.04) % 0.18) * FW
                c.arc(FX + sx * FW, FY - 0.02 * FW, rr, 0, math.pi); c.set_source_rgba(1, 1, 1, 0.07 * a); c.stroke()
        c.set_source_rgba(1, 1, 1, 0.10 * a)
        for gx in np.arange(FX + 20 * S, FX + FW, 30 * S):
            for gy in np.arange(FY + 20 * S, FY + FW, 30 * S): c.rectangle(gx - 1, gy - 1, 2, 2)
        c.fill()
        c.restore()
        rrect(c, FX, FY, FW, FW, 10 * S); c.set_source_rgba(*rgb((140, 150, 190), 0.55 * a)); c.set_line_width(2 * S); c.stroke()

    def tag(self, c, q, s, col, a):
        x, y = self.fxy(q); x += 0 * S; y -= 208 * S
        rrect(c, x - 14 * S, y - 14 * S, 28 * S, 28 * S, 3 * S); c.set_source_rgba(*rgb((20, 26, 40), 0.75 * a)); c.fill_preserve()
        c.set_source_rgba(*rgb(col, a)); c.set_line_width(1.8 * S); c.stroke()
        text(c, s, x, y + 1 * S, 'semi', 16 * S, col, a, 'c')

    def chibi(self, c, x, y, col, face, bob, step, a, flip=1):
        sc = 1.4 * S
        c.save(); c.translate(x, y)
        c.save(); c.scale(1, 0.3); c.arc(0, 0, 22 * sc, 0, 2 * math.pi); c.restore(); c.set_source_rgba(0, 0, 0, 0.35 * a); c.fill()
        lift = -bob * 6 * sc
        # legs
        c.set_line_width(5.5 * sc); c.set_line_cap(1); c.set_source_rgba(*rgb(mixc(col, (20, 20, 30), 0.25), a))
        for sgn in (-1, 1):
            c.move_to(sgn * 7 * sc, -22 * sc + lift); c.line_to(sgn * (8 + 4 * step * sgn) * sc, -2 * sc); c.stroke()
        # body
        rrect(c, -14 * sc, -50 * sc + lift, 28 * sc, 32 * sc, 9 * sc); c.set_source_rgba(*rgb(col, a)); c.fill()
        c.rectangle(-3 * sc, -49 * sc + lift, 6 * sc, 30 * sc); c.set_source_rgba(*rgb(duo.FUR, a)); c.fill()   # white shirt under
        # arms
        c.set_line_width(5 * sc)
        for sgn in (-1, 1):
            c.move_to(sgn * 13 * sc, -44 * sc + lift); c.line_to(sgn * (22 + 4 * bob) * sc, (-30 - 14 * bob * (sgn == flip)) * sc + lift); c.stroke()
        # head
        hy = -72 * sc + lift
        c.arc(0, hy, 19 * sc, 0, 2 * math.pi); c.set_source_rgba(*rgb((246, 238, 236), a)); c.fill_preserve()
        c.set_source_rgba(*rgb(col, a)); c.set_line_width(2.5 * sc); c.stroke()
        c.arc(0, hy - 8 * sc, 19 * sc, math.pi * 1.05, math.pi * 1.95); c.set_source_rgba(*rgb((70, 50, 40), a)); c.set_line_width(7 * sc); c.stroke()   # hair
        duo.hat(c, 0, hy, 19 * sc, 8 * flip, 'santa' if col == duo.RED else 'elf', alpha=a)
        c.set_source_rgba(0.1, 0.1, 0.14, a)
        for sgn in (-1, 1): c.arc(sgn * 6.5 * sc, hy - 1 * sc, 2.3 * sc, 0, 2 * math.pi); c.fill()
        c.set_line_width(2.2 * sc)
        if face > 0.5: c.arc(0, hy + 4 * sc, 7 * sc, 0.15 * math.pi, 0.85 * math.pi)
        else: c.arc(0, hy + 13 * sc, 6 * sc, 1.2 * math.pi, 1.8 * math.pi)
        c.stroke(); c.restore()

    def picture(self, i):
        b = float(self.bpos[i]); c = self.frame.begin(); kick = float(self.kick[i])
        end = self.nb - 1.8 * self.song['tempo'] / 60.0
        a = 1.0            # whole from frame 0 (it opened on black) and to the end: the credit takes the bottom line, not the floor
        text(c, BRAND, W / 2, 150 * S, 'jb', 14 * S, GREY, a, 'c', track=3)
        c.set_source_rgba(*rgb((70, 74, 96), a)); c.rectangle(110 * S, 170 * S, 500 * S, 1.2 * S); c.fill()
        q1, q2 = ASKS[self.ask]
        text(c, q1, W / 2, 218 * S, 'bold', 47 * S, WHITE, a, 'c')
        text(c, q2, W / 2, 268 * S, 'bold', 47 * S, CYAN, a, 'c')
        # speakers and the DJ box
        for cx in (233 * S, 487 * S):
            rrect(c, cx - 44 * S, 305 * S, 88 * S, 58 * S, 6 * S); c.set_source_rgba(*rgb((26, 30, 44), a)); c.fill_preserve()
            c.set_source_rgba(*rgb((140, 150, 190), 0.7 * a)); c.set_line_width(2 * S); c.stroke()
            for dx in (-20, 20):
                rr = (11 + 2.2 * kick) * S
                c.arc(cx + dx * S, 334 * S, rr, 0, 2 * math.pi); c.set_source_rgba(*rgb(CYAN, a)); c.set_line_width(2.2 * S); c.stroke()
                c.arc(cx + dx * S, 334 * S, 3.5 * S, 0, 2 * math.pi); c.fill()
        rrect(c, 310 * S, 314 * S, 100 * S, 40 * S, 6 * S); c.set_source_rgba(*rgb((30, 34, 50), a)); c.fill_preserve()
        c.set_source_rgba(*rgb((110, 118, 150), 0.7 * a)); c.set_line_width(1.6 * S); c.stroke()
        text(c, 'DJ', 360 * S, 335 * S, 'semi', 18 * S, (190, 196, 216), a, 'c')
        # the floor shifted down: speakers sit on its top edge
        self.floor(c, b, kick, a)
        lead, phase = self.pos(b)
        v = self.value(lead)
        nb = self.nb
        # the trail
        s2 = nb * 0.32
        if b > s2:
            u = clamp((b - s2) / (nb * 0.68 - s2))
            pA, pM, pB = self.pts[1:]
            c.set_source_rgba(1, 1, 1, 0.75 * a); c.set_line_width(2.2 * S); c.set_dash([7 * S, 7 * S])
            for k in range(0, int(60 * u) + 1):
                w = k / 60.0
                q = (1 - w) ** 2 * pA + 2 * (1 - w) * w * pM + w * w * pB
                x, y = self.fxy(q); (c.move_to if k == 0 else c.line_to)(x, y)
            c.stroke(); c.set_dash([])
        if phase in ('B', 'here'):
            x, y = self.fxy(self.B)
            for k in range(3):
                rr = (24 + k * 20 + 14 * kick) * S
                c.save(); c.translate(x, y); c.scale(1, 0.42); c.arc(0, 0, rr, 0, 2 * math.pi); c.restore()
                c.set_source_rgba(*rgb((255, 190, 220), (0.7 - 0.18 * k) * a)); c.set_line_width(2.4 * S); c.stroke()
        bob = abs(math.sin(math.pi * b)) if phase != 'move' else abs(math.sin(math.pi * b * 2)) * 0.6
        step = math.sin(math.pi * b * 2) if phase in ('move',) or phase == 'gone' else 0.0
        happy = 1.0 if v > 0.6 else 0.0
        x, y = self.fxy(lead)
        fo = np.array([0.092, 0.02]) if phase not in ('B', 'here') else np.array([0.098, 0.028])
        if phase in ('B', 'here'): bob = abs(math.sin(math.pi * b)) * (0.6 + 0.6 * kick)
        x2, y2 = self.fxy(lead - fo)
        self.chibi(c, x2, y2, duo.RED, happy, abs(math.sin(math.pi * (b + 0.5))) if phase in ('B', 'here') else bob, -step, a, -1)
        self.chibi(c, x, y, duo.BLUE, happy, bob, step, a)
        if b > 3: self.tag(c, self.A, 'A', CYAN, a * smooth((b - 3) / 1.0))
        if phase == 'B' or b > nb * 0.6: self.tag(c, self.B, 'B', PINK, a * smooth((b - nb * 0.6) / 1.0))
        # legend, status, meter
        ly = FY + FW + 26 * S
        text(c, 'THIS SONG\u2019S BASS IN THIS ROOM (SIMULATED) \u00b7 %s' % pitch(self.f), W / 2, ly, 'semi', 15 * S, GREY, a, 'c')
        text(c, 'WEAKER', 245 * S, ly + 24 * S, 'semi', 14 * S, CYAN, a, 'r')
        gx0, gx1 = 258 * S, 462 * S
        grd = cairo.LinearGradient(gx0, 0, gx1, 0); grd.add_color_stop_rgba(0, *rgb((46, 64, 92), a)); grd.add_color_stop_rgba(1, *rgb((236, 58, 138), a))
        c.rectangle(gx0, ly + 20 * S, gx1 - gx0, 7 * S); c.set_source(grd); c.fill()
        text(c, 'STRONGER', 475 * S, ly + 24 * S, 'semi', 14 * S, PINK, a, 'l')
        if phase == 'here' or (phase == 'gone' and v > 0.5): st, col = 'FEEL THAT?', PINK
        elif phase == 'gone': st, col = 'WHERE DID IT GO?', WHITE
        elif phase == 'A': st, col = 'A / WEAKER BASS', CYAN
        elif phase == 'move': st, col = 'KEEP MOVING...', WHITE
        else: st, col = 'B / FOUND IT.', PINK
        text(c, st, W / 2, ly + 70 * S, 'bold', 31 * S, col, a, 'c')
        lvl = int(round(clamp(v) * 10))
        for k in range(10):
            x = W / 2 + (k - 4.5) * 39 * S
            rrect(c, x - 16 * S, ly + 100 * S, 32 * S, 15 * S, 3.5 * S)
            on = k < lvl
            colm = PINK if lvl >= 8 else CYAN
            c.set_source_rgba(*rgb(colm if on else (52, 56, 76), a)); c.fill()
        line = 'SAME SONG. DIFFERENT SPOT.' if phase not in ('B',) else 'STAND WHERE IT HITS.'
        o = smooth((b - end) / 0.8)
        text(c, line, W / 2, ly + 150 * S, 'bold', 23 * S, WHITE, a * (1 - smooth((b - end + 0.5) / 0.5)), 'c')
        if o > 0:
            text(c, '\u201c%s\u201d \u00b7 %s \u00b7 EDUCATION' % (self.title, self.artist), W / 2, ly + 150 * S, 'semi', 21 * S, WHITE, o, 'c')
        self._lead_v = v
        return self.frame.finish(i, bloom=0.35)

    def sound(self, wav):
        y, sr = self.y.copy(), self.sr
        sos = butter(4, 150, 'low', fs=sr, output='sos')
        low = sosfiltfilt(sos, y, axis=0).astype(np.float32); high = y - low
        g = np.array([self.value(self.pos(float(self.bpos[i]))[0]) for i in range(self.n)])
        db = -14 + 14 * np.clip((g - 0.15) / 0.75, 0, 1)
        gain = 10 ** (db / 20)
        t = np.arange(len(y)) / sr
        gs = np.interp(t, np.arange(self.n) / FPS, gain).astype(np.float32)
        k = int(sr * 0.08); gs = np.convolve(gs, np.ones(k, np.float32) / k, 'same')
        out = high + low * gs[:, None]
        fi, fo = int(0.02 * sr), int(0.6 * sr)
        out[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]; out[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
        sf.write(wav, out, sr)

    def video(self, out):
        part, wav = out[:-4] + '.part.mp4', out[:-4] + '.wav'
        self.sound(wav)
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-pix_fmt', 'yuv420p', '-movflags', '+faststart', part], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.picture(i).tobytes())
        p.stdin.close(); p.wait()
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', part, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                            '-shortest', '-movflags', '+faststart', out])
        os.remove(part); os.remove(wav)
        if r.returncode: sys.exit('mux failed')
        json.dump(dict(K.record(), plan=dict(t0=self.ts, t1=self.te, beats=self.nb, hz=self.f)), open(out[:-4] + '.json', 'w'))
        print('done', out, K.record()['knobs'], '%.1f s, %.0f Hz' % (self.te - self.ts, self.f))

    def sheet(self, out, frames):
        from PIL import Image
        fs = [min(int(x), self.n - 1) for x in frames]
        ims = [Image.fromarray(self.picture(i)).resize((W // 2, H // 2)) for i in fs]
        s = Image.new('RGB', (W // 2 * len(ims), H // 2))
        for j, im in enumerate(ims): s.paste(im, (j * W // 2, 0))
        s.save(out); print('sheet', out, K.record()['knobs'], 'n=%d %.0f Hz' % (self.n, self.f))


if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 45.0
    run = Run(song_dir, seed, t0)
    if '--frames' in sys.argv: run.sheet(out, sys.argv[sys.argv.index('--frames') + 1].split(','))
    else: run.video(out)
