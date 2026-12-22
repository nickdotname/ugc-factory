#!/usr/bin/env python3
"""8bit.tests, style `timing`: three more tests you can only take with the sound on, after PAUSE ON THE KICK (2,941 views
in its first two hours, 2026-12-21, one post).

    python studio/timing_video.py SONG_DIR SEED OUT.mp4                 (CQ_WINDOW="t0,t1")
    python studio/timing_video.py SONG_DIR SEED SHEET.png --frames 0,60,200
    CQ_KNOBS='{"test":"blackout"}' forces the test.

  blackout  KEEP THE BEAT. Tap along; the song and the lights go out for one bar, then two, then three, and come back
            exactly where the song would be. Nothing on screen moves in time while it is out.
  band      WHO STOPS PLAYING? Four robots play the song's four stems (drums, bass, voice, melody). On a downbeat one part
            drops out of the sound and its robot goes on miming. Three rounds, a different part each, shorter each time.
  catch     PAUSE ON THE SNARE. A thief is at a window only on the song's real snares, for 4, 3, then 2 frames; from
            level 3 a cat turns up on the kicks. A paused frame says CAUGHT, or JUST A CAT.

No answer is given at the end (Dylan's rule for the page's puzzles); every video ends on the question and loops. The
pictures, font, crowd and frame are the kick game's (studio/kickgame_video.py) and the page's own (mathviz/pix8.py).
Only small lamps blink with the beat; the picture as a whole changes brightness a few times in a video, never in a
flicker. Exit 3 (no video) where a stretch lacks the hits or the parts a test needs. Knobs: test (the subject), palette,
crowd."""
import json, math, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'mathviz'))
import knobs as K
import kickgame_video as KG
from kickgame_video import FPS, XC, GOLD, WHITE, MINT, ROSE

TESTS = ['blackout', 'band', 'catch']
PARTS = [('Drums', 'DRUMS'), ('Bass', 'BASS'), ('Vocals', 'VOICE'), ('Other', 'MELODY')]
OUT_BARS = (1, 2, 3)                                      # how long the sound is out, level by level
DIM = (220, 226, 255)


def blackout_plan():
    """[(first beat, last beat, level)] of silence, and the beats in all. Two bars of song first, one bar between."""
    b, out = 8, []
    for lv, bars in enumerate(OUT_BARS, 1): out.append((b, b + 4 * bars, lv)); b += 4 * bars + 4
    return out, b + 2


def band_plan(loud, r):
    """Which part drops out in each of three rounds: [(first beat, last beat, part)], 12 beats a round, and the beats in all.
    loud(part, a, b) = its share of the loudest part over those beats. A part must be plainly there to be missed (0.3);
    the loudest goes first. None where three different parts cannot be found."""
    spans = [(4, 10), (16, 21), (28, 32)]; best = None
    for _ in range(60):
        p = r.sample([k for k, _n in PARTS], 3); v = [loud(k, a, b) for k, (a, b) in zip(p, spans)]
        if min(v) >= .3 and (best is None or v[0] - v[2] + .3 * min(v) > best[0]): best = (v[0] - v[2] + .3 * min(v), p)
    return ([(a, b, k) for (a, b), k in zip(spans, best[1])], 38) if best else None


class Video(KG.Video):
    def __init__(self, song_dir, seed, t0):
        import numpy as np, soundfile as sf
        import beat as audio, duo
        from pix8 import World
        self.np, self.audio, self.duo = np, audio, duo; self.song_dir, self.seed = song_dir, seed; self.slug = os.path.basename(os.path.normpath(song_dir)); r = random.Random(seed * 7919 + 3)
        self.test = K.pick('test', TESTS, r); self.palette = K.pick('palette', sorted(KG.PALETTES), r); self.crowd_look = K.pick('crowd', KG.CROWDS, r); self.who = 'none'
        song = self.songj = KG._jload(os.path.join(song_dir, 'song.json')); self.master = os.path.join(song_dir, 'master.ogg'); end = sf.info(self.master).duration
        spb = 60 / song['tempo']; self.mult = 2 if spb < .42 else 1; self.gspb = spb * self.mult; self.levels = 3
        if self.test == 'catch': nb = max(24, 4 * int(round(16 / (4 * self.gspb)))) + 4
        else: nb = blackout_plan()[1] if self.test == 'blackout' else 38
        b0 = math.ceil(audio.beat_of_time(song, t0) / (4 * self.mult) - 1e-6) * 4 * self.mult
        while b0 > 0 and audio.time_of_beat(song, b0 + nb * self.mult) > end - .3: b0 -= 4 * self.mult
        self.b0, self.nb = b0, nb; self.at = lambda b: audio.time_of_beat(song, b0 + b * self.mult) - self.t0
        self.t0 = audio.time_of_beat(song, b0); self.t1 = audio.time_of_beat(song, b0 + nb * self.mult); self.n = int(round((self.t1 - self.t0) * FPS))
        if self.n < 10 * FPS or audio.time_of_beat(song, b0 + nb * self.mult) > end: print('not rendered: the song ends here'); sys.exit(3)
        self.source = 'stems'; self.events = []; self.level_at = []; self.hit_frames = []; self.final_f = self.n - 1; self.caption = {'blackout': 'keep the beat', 'band': 'who stops playing', 'catch': 'pause on the snare'}[self.test]
        getattr(self, 'plan_' + self.test)()
        self.world = World(KG.PALETTES[self.palette], seed); self.lights = KG.LIGHTS[self.palette]; self.credit_sp = KG.text_pil('\u266a %s \u2014 %s' % (song.get('title', self.slug), song.get('artist', 'Close Quarters')), 30)
        self.people = self._crowd(random.Random(seed * 31 + 7)); yy, xx = np.mgrid[0:480, 0:270]; self.vig = np.clip(1.12 - .55 * (((xx - 135) / 270) ** 2 * 2 + ((yy - 240) / 480) ** 2 * 1.4), .6, 1.0)[..., None].astype(np.float32)

    def beat(self, i): return (self.audio.beat_of_time(self.songj, self.t0 + i / FPS) - self.b0) / self.mult

    # ------------------------------------------------------------ the three plans
    def plan_blackout(self): self.out, _ = blackout_plan(); self.level_at = [round(self.at(a), 3) for a, _b, _l in self.out]

    def plan_band(self):
        np = self.np; import soundfile as sf
        self.stems = {}; off = float(self.songj.get('stems_start_sec') or 0)
        for k, _n in PARTS:
            p = os.path.join(self.song_dir, 'stems', k + '.ogg')
            if not os.path.exists(p) or sf.info(p).duration + off < self.t1: print('not rendered: no %s stem here' % k); sys.exit(3)
            sr = sf.info(p).samplerate; y, _ = sf.read(p, start=max(0, int((self.t0 - off) * sr)), frames=int((self.t1 - self.t0) * sr), dtype='float32', always_2d=True); self.stems[k] = (y.mean(1), sr)
        def rms(k, a, b): y, sr = self.stems[k]; s = y[int(self.at(a) * sr):int(self.at(b) * sr)]; return float(np.sqrt(np.mean(s ** 2) + 1e-12))
        p = band_plan(lambda k, a, b: rms(k, a, b) / max(rms(q, a, b) for q, _n in PARTS), random.Random(self.seed * 13 + 1))
        if p is None: print('not rendered: fewer than three parts play here'); sys.exit(3)
        self.drops = p[0]; self.level_at = [round(self.at(a), 3) for a, _b, _k in self.drops]; self.env = {}
        for k, (y, sr) in self.stems.items(): h = sr / FPS; e = np.array([np.sqrt(np.mean(y[int(i * h):int((i + 1) * h) + 1] ** 2) + 1e-12) for i in range(self.n)]); self.env[k] = np.clip(e / (np.percentile(e, 95) + 1e-6), 0, 1)

    def plan_catch(self):
        a = self.audio; pj = a.project(self.slug, self.t0, self.t1); L = a.load(self.slug, self.t0, self.t1)
        if pj and len(pj['snare']) >= 6: sn, ki, self.source = [t for t, _ in pj['snare']], [t for t, _ in pj['kick']], 'project'
        else: sn, ki = ([t for t, k, _s in L['hit_times'] if k == w] for w in ('snare', 'kick'))
        lv = [self.at(4), self.at(4 + (self.nb - 8) // 3), self.at(4 + 2 * (self.nb - 8) // 3)]; stop = self.at(self.nb - 4) - .1; r = random.Random(self.seed * 17 + 5); last = -9; w0 = None; ev = []; gap = (3.2, 1.6, .7)
        for t in sorted(sn):
            if not lv[0] - .1 <= t < stop: continue
            q = 3 if t >= lv[2] else 2 if t >= lv[1] else 1
            if t - last < gap[q - 1] * self.gspb: continue
            w = r.choice([x for x in range(9) if x not in (w0, 4)]); ev.append((t, 'hit', q, (4, 3, 2)[q - 1], w)); last, w0 = t, w
        for t in sorted(ki):
            if lv[2] <= t < stop and all(abs(t - e[0]) > .4 * self.gspb for e in ev) and r.random() < .8: ev.append((t, 'trap', 3, 3, r.choice([0, 1, 2, 3, 5, 6, 7, 8])))
        hits = [e for e in ev if e[1] == 'hit']
        if len(hits) < 6 or len({e[2] for e in hits}) < 3: print('not rendered: %d snares to play here' % len(hits)); sys.exit(3)
        self.ev = sorted(ev); self.events = [e[:4] for e in self.ev]; self.hit_frames = [int(round(e[0] * FPS)) for e in hits]; self.level_at = [round(x, 3) for x in lv]

    # ------------------------------------------------------------ the pictures
    def small(self, i):
        np = self.np; c = np.zeros((480, 270, 3), np.float32); b = self.beat(i); return np.clip(getattr(self, 'draw_' + self.test)(c, i, b, i / FPS), 0, 255)

    def lamps(self, c, y, lit, col):
        from pix8 import solid, glow, disc_mask
        for j in range(4):
            x = 60 + j * 47; on = lit == j; solid(c, disc_mask(x, y, 13), (52, 46, 74)); solid(c, disc_mask(x, y, 10), col if on else (30, 26, 44), rim=on)
            if on: glow(c, x, y, 26, col, .8)

    def draw_blackout(self, c, i, b, t):
        from pix8 import title, solid
        np = self.np; gone = next((o for o in self.out if o[0] <= b < o[1]), None); nxt = next((o for o in self.out if b < o[0]), None); back = next((o for o in self.out if o[1] <= b < o[1] + 2), None); f = b % 1; k = 0 if gone else math.exp(-f * 5)
        self.world.back(c, t if not gone else self.at(gone[0]), b if not gone else 0, k, 0, 0, 0 if gone else .7, 0)
        if gone:                                                                      # nothing here moves in time
            c *= .22
            for p in sorted(self.people, key=lambda p: p['row']): self.person(c, dict(p, y=p['y'] + 42, ph=0), False, 1, 0)
            c[250:] *= .34; title(c, 'KEEP', XC, 176, 5, (206, 200, 250), (130, 122, 190)); title(c, 'TAPPING', XC, 222, 5, (206, 200, 250), (130, 122, 190)); title(c, 'LEVEL %d/3' % gone[2], XC, 282, 2, (170, 162, 220))
        else:
            from pix8 import glow, disc_mask
            pump = 7 * k; solid(c, disc_mask(XC, 258, 50 + pump), (64, 40, 92)); solid(c, disc_mask(XC, 258, 42 + pump), (238, 232, 220), hi=(255, 255, 250)); solid(c, disc_mask(XC, 258, 14 + pump * .6), self.lights[int(b) % 3]); glow(c, XC, 258, 74, self.lights[int(b) % 3], .5 * k); self.lamps(c, 184, int(b) % 4, GOLD)
            for p in sorted(self.people, key=lambda p: p['row']): self.person(c, dict(p, y=p['y'] + 42), p['row'] >= 0, i, k)
        c *= self.vig
        if gone: title(c, 'NO SOUND', XC, 62, 3, (150, 146, 190), (100, 96, 140)); title(c, '%d BAR%s OF SILENCE' % (OUT_BARS[gone[2] - 1], '' if gone[2] == 1 else 'S'), XC, 92, 1, (150, 146, 190))
        elif back: title(c, 'STILL', XC, 58, 3, WHITE, MINT); title(c, 'ON IT?', XC, 82, 3, WHITE, MINT)
        elif nxt is None: title(c, 'HOW FAR', XC, 58, 3, WHITE, GOLD); title(c, 'DID YOU GET?', XC, 82, 3, WHITE, GOLD)
        else:
            left = nxt[0] - b; title(c, 'KEEP THE BEAT', XC, 58, 3, WHITE, GOLD); title(c, 'WHEN IT STOPS', XC, 82, 3, WHITE, (200, 200, 230))
            if left <= 4: title(c, 'SOUND OFF IN %d' % math.ceil(left), XC, 110, 2, WHITE, ROSE, plate=(40, 10, 24))
            else: title(c, 'SOUND ON. TAP ALONG', XC, 112, 1, DIM); title(c, 'LEVEL %d/3' % nxt[2], XC, 124, 1, GOLD, plate=(20, 14, 34))
        return c

    def robot(self, c, x, y, part, i, col):
        """One player, moved by its own part of the real recording, whether or not that part can be heard."""
        from pix8 import solid, disc_mask, poly_mask, glow, INK
        import cv2
        np = self.np; e = float(self.env[part][min(i, self.n - 1)]); y = y - int(5 * e); box = lambda x0, y0, x1, y1: poly_mask([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
        solid(c, box(x - 9, y + 38, x - 4, y + 52), (70, 66, 92)); solid(c, box(x + 4, y + 38, x + 9, y + 52), (70, 66, 92)); solid(c, box(x - 17, y + 10, x + 17, y + 39), col, grad=.4); solid(c, box(x - 19, y - 20, x + 19, y + 9), (206, 210, 226), hi=(255, 255, 255)); solid(c, box(x - 15, y - 15, x + 15, y + 4), (24, 20, 40), rim=False)
        for s in (-1, 1): c[y - 10:y - 5, x + s * 7 - 2:x + s * 7 + 2] = col
        mw = 3 + int(7 * (e if part == 'Vocals' else .2)); c[y - 1:y + 1 + int(3 * e * (part == 'Vocals')), x - mw:x + mw] = col; c[y - 28:y - 20, x] = INK; solid(c, disc_mask(x, y - 29, 3), col); arm = lambda p, q: (cv2.line(c, p, q, (16, 12, 24), 7), cv2.line(c, p, q, (176, 180, 200), 4))
        if part == 'Drums':
            for s in (-1, 1): solid(c, disc_mask(x + s * 27, y + 40, 12), (230, 226, 236)); h = int(16 * (1 - e)); arm((x + s * 17, y + 16), (x + s * 27, y + 24 - h)); cv2.line(c, (x + s * 27, y + 24 - h), (x + s * 21, y + 32 - h), (250, 210, 120), 2)
        elif part == 'Vocals': arm((x + 17, y + 18), (x + 12, y + 8)); solid(c, disc_mask(x + 9, y + 6, 4), (60, 56, 76)); arm((x - 17, y + 16), (x - 30, y + 18 - int(16 * e)))
        elif part == 'Bass': cv2.line(c, (x - 26, y + 34), (x + 36, y + 6), (16, 12, 24), 7); cv2.line(c, (x - 26, y + 34), (x + 36, y + 6), (190, 120, 60), 4); solid(c, disc_mask(x - 14, y + 30, 11), (214, 96, 60)); arm((x + 17, y + 16), (x + 26, y + 11)); arm((x - 17, y + 16), (x - 12, y + 28 + int(5 * e)))
        else:
            solid(c, box(x - 32, y + 27, x + 32, y + 37), (40, 36, 58)); c[y + 28:y + 33, x - 30:x + 30] = (240, 238, 246); c[y + 28:y + 33, x - 30:x + 30:6] = INK
            for s in (-1, 1): arm((x + s * 17, y + 16), (x + s * (20 - int(8 * e)), y + 26))

    def draw_band(self, c, i, b, t):
        from pix8 import title, solid
        np = self.np; self.world.back(c, t, b, 0, 0, 0, .4, 5 * math.sin(t * .33)); c *= .62; stage = np.zeros((480, 270), bool); stage[352:372, 8:252] = True; solid(c, stage, (92, 62, 84)); stage[:] = False; stage[248:256, 22:238] = True; solid(c, stage, (70, 50, 78)); cols = [ROSE, (255, 176, 70), (110, 210, 255), (190, 140, 255)]; pos = {'Drums': (78, 196), 'Other': (184, 196), 'Vocals': (78, 300), 'Bass': (184, 300)}
        for (k, nm), col in zip(PARTS, cols): x, y = pos[k]; self.robot(c, x, y, k, i, col); title(c, nm, x, y + 60, 1, WHITE, plate=(20, 14, 34))
        c *= self.vig; q = next((j for j, (a, e, _k) in enumerate(self.drops) if b < e + 2), None)
        if q is None: title(c, 'GET ALL 3?', XC, 62, 4, WHITE, GOLD); title(c, 'LISTEN AGAIN', XC, 98, 1, DIM); return c
        a, e, _k = self.drops[q]
        if b < e: title(c, 'WHO STOPS', XC, 58, 3, WHITE, GOLD); title(c, 'PLAYING?', XC, 82, 3, WHITE, GOLD); title(c, 'THEY ALL KEEP MOVING. USE YOUR EARS', XC, 110, 1, DIM)
        else: title(c, 'WHO', XC, 58, 3, WHITE, ROSE); title(c, 'WAS IT?', XC, 82, 3, WHITE, ROSE)
        title(c, 'ROUND %d/3' % (q + 1), XC, 124, 1, GOLD, plate=(20, 14, 34)); return c

    def thief(self, c, x, y):
        from pix8 import solid, disc_mask, poly_mask, INK
        solid(c, poly_mask([(x - 13, y + 20), (x - 11, y + 5), (x + 11, y + 5), (x + 13, y + 20)]), (238, 236, 240))
        for q in (8, 13, 18): c[y + q:y + q + 2, x - 11:x + 12] = (30, 26, 44)
        solid(c, disc_mask(x, y - 4, 9), (246, 200, 160)); solid(c, poly_mask([(x - 10, y - 8), (x - 7, y - 15), (x + 7, y - 15), (x + 10, y - 8)]), (40, 36, 60)); c[y - 7:y - 2, x - 9:x + 10] = INK
        for s in (-1, 1): c[y - 6:y - 3, x + s * 4 - 1:x + s * 4 + 2] = WHITE

    def draw_catch(self, c, i, b, t):
        from pix8 import title, solid, glow, disc_mask, poly_mask, INK
        np = self.np; self.world.back(c, t, b, 0, 0, 0, .3, 4 * math.sin(t * .3)); c *= .55; now = next((e for e in self.ev if int(round(e[0] * FPS)) <= i < int(round(e[0] * FPS)) + e[3]), None); wall = np.zeros((480, 270), bool); wall[146:392, 26:234] = True; solid(c, wall, (74, 54, 78), grad=.5)
        for y in range(152, 390, 8): c[y, 28:232] = (60, 42, 66)
        roof = np.zeros((480, 270), bool); roof[138:148, 20:240] = True; solid(c, roof, (104, 80, 104))
        yy, xx = np.mgrid[0:480, 0:270]; lx, ly = 130 + 92 * math.sin(t * .9), 262 + 84 * math.sin(t * .57 + 1); r2 = ((xx - lx) / 46) ** 2 + ((yy - ly) / 46) ** 2; torch = (r2 < 1) & wall      # a torch wanders over the front; it knows nothing
        for w in range(9):
            if w == 4: continue
            x, y = 62 + 68 * (w % 3), 188 + 74 * (w // 3); m = np.zeros((480, 270), bool); m[y - 24:y + 24, x - 21:x + 21] = True; solid(c, m, (128, 104, 128)); hot = now is not None and now[4] == w; glass = (slice(y - 20, y + 20), slice(x - 17, x + 17)); c[glass] = (255, 214, 120) if hot else (26, 24, 48)
            if hot:
                glow(c, x, y, 40, (255, 200, 100), .6)
                if now[1] == 'hit': self.thief(c, x, y)
                else:
                    solid(c, disc_mask(x, y + 8, 11), (90, 84, 110))
                    for s in (-1, 1): solid(c, poly_mask([(x + s * 10, y + 4), (x + s * 8, y - 8), (x + s * 2, y - 1)]), (90, 84, 110)); c[y + 5:y + 8, x + s * 4 - 1:x + s * 4 + 1] = MINT
            else: c[y - 20:y + 20, x] = (94, 76, 100); c[y, x - 17:x + 17] = (94, 76, 100)
        c[torch] = np.minimum(255, c[torch] * 1.45 + (22, 18, 4)); px = np.zeros((480, 270), bool); px[226:298, 102:158] = True; solid(c, px, (232, 214, 170)); title(c, 'WANTED', 130, 230, 1, (120, 40, 40)); c[242:286, 110:150] = (206, 184, 138); self.thief(c, 130, 266)      # who to look for, up all the time
        c *= self.vig; end = b >= self.nb - 4; lv = 1 + sum(t >= x for x in self.level_at[1:])
        if end: title(c, 'HOW MANY DID', XC, 58, 3, WHITE, GOLD); title(c, 'YOU CATCH?', XC, 82, 3, WHITE, GOLD); return c
        if now and now[1] == 'hit': title(c, 'CAUGHT', XC, 62, 5, WHITE, MINT)
        elif now: title(c, 'JUST A CAT', XC, 68, 4, WHITE, ROSE)
        else: title(c, 'PAUSE ON', XC, 58, 3, WHITE, (200, 200, 230)); title(c, 'THE SNARE', XC, 82, 3, (255, 236, 150), GOLD); title(c, 'CATCH THE THIEF', XC, 110, 1, DIM)
        title(c, 'LEVEL %d/3  %s' % (lv, ('4 FRAMES', '3 FRAMES', 'WATCH FOR THE CAT')[lv - 1]), XC, 124, 1, GOLD, plate=(20, 14, 34)); return c

    # ------------------------------------------------------------ the sound
    def sound(self, out):
        np = self.np; import soundfile as sf; from scipy.signal import butter, sosfiltfilt, resample_poly
        sr = sf.info(self.master).samplerate; y, _ = sf.read(self.master, start=int(self.t0 * sr), frames=int((self.t1 - self.t0) * sr), dtype='float32', always_2d=True); n = len(y); tt = np.arange(n) / sr
        def gate(spans, d=.006): return np.clip(1 - sum(np.clip((tt - a) / d + 1, 0, 1) * np.clip((b - tt) / d, 0, 1) for a, b in spans), 0, 1).astype(np.float32)
        if self.test == 'blackout': y = y * gate([(self.at(a), self.at(b)) for a, b, _l in self.out])[:, None]
        elif self.test == 'band':                                                       # the four stems added up, so all rounds sound alike; the air above them from the master
            mix = np.zeros(n, np.float32); air = sosfiltfilt(butter(6, 10200, 'high', fs=sr, output='sos'), y, axis=0).astype(np.float32); hush = []
            for k, (s, q) in self.stems.items():
                s = resample_poly(s, sr, q).astype(np.float32)[:n]; s = np.pad(s, (0, n - len(s))); sp = [(self.at(a), self.at(b)) for a, b, p in self.drops if p == k]; mix += s * gate(sp)
                if k in ('Drums', 'Vocals'): hush += sp
            g = float(np.sqrt(np.mean(y ** 2)) / (np.sqrt(np.mean(mix ** 2)) + 1e-9)); y = np.tanh((mix * g)[:, None] * .95) + air * (.08 + .92 * gate(hush))[:, None]
        fi, fo = int(.02 * sr), int(.3 * sr); y[:fi] *= np.linspace(0, 1, fi)[:, None]; y[-fo:] *= np.linspace(1, 0, fo)[:, None]; wav = out[:-4] + '.t.wav'; sf.write(wav, np.clip(y, -1, 1), sr); aud = out[:-4] + '.m4a'
        KG.subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', wav, '-c:a', 'aac', '-b:a', '192k', aud], check=True); os.remove(wav); return aud


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); Video(sys.argv[1], int(sys.argv[2]), float(w.split(',')[0]) if w else 30.0).render(sys.argv[3])
