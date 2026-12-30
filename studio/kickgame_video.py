#!/usr/bin/env python3
"""PAUSE ON THE KICK: a party that only has sound on the song's kicks (@8bit.tests, style `kickgame`).

    python studio/kickgame_video.py SONG_DIR SEED OUT.mp4                 (CQ_WINDOW="t0,t1": where in the song)
    python studio/kickgame_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

After a reel Dylan sent (2026-12-20: "LEVEL 1, pause on the kick, plug it in, save the party": a jack swinging over a
socket in a DJ booth, a crowd covering its ears, one hidden frame with the party on). Ours is built from our songs and
drawn in the page's own kit (studio/mathviz/pix8.py: the pixel worlds, the 5x7 font, the outlined titles; a 270 x 480
canvas blown up 4x with a light bloom, like studio/mathviz/tests8.py):

  * A party on a rooftop / in a forest / in a cave, the booth in the middle, the crowd below. The device (knob
    `device`: a jack on its cable, a needle on a record, a light switch, a fuse) swings toward its socket and only
    sits in it on the song's real kicks (from the Ableton project where the song has one, else the drum stem, as
    tests8 reads them), for a few frames: pause there and the party is on (lights, SOUND ON, the crowd cheering, the
    title YOU SAVED THE PARTY). Every other frame: NO SOUND, the world dark, the crowd covering its ears.
  * The sound does the same: between kicks the song is muffled (lowpassed, quiet, a party next door); on every kick
    the device is in, the full mix cuts in for those frames and rings out briefly. So the reward is audible.
  * Levels: LEVEL 1 a kick every bar, LEVEL 2 every beat, LEVEL 3 every kick, off-beat ones too, with traps: on the
    snares the device stops just short (a few pixels), so a pause there shows a miss. A level counter is on screen.
  * The last downbeat plugs it in for good: DID YOU GET IT? (never a win, it would be too easy), held ~1.5 s, then the last 9 frames fade into frame 0
    (which is the challenge, LEVEL 1 PAUSE ON THE KICK), so it loops.

12-25 s. Fast songs (a beat under 0.42 s) count in half time, every move still on the song's kicks. Exits 3 (no video)
where the stretch has too few kicks to play. The duo (studio/duo.py) can stand in the crowd's front row, drawn in pixels
(knob `duo`). Knobs (studio/knobs.py): device (the subject), crowd (round / robots / critters), speed (steady / rush:
how the bars are split between the levels and how long the device stays in), palette (night / aurora / crystal: the
pix8 world and the booth's lights), duo. tests/test_kickgame.py checks the plan against the song.
"""
import json, math, os, random, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import knobs as K
import loopend

W, H, FPS = 1080, 1920, 30
XC = 130                                          # centre of the action: clear of Instagram's buttons on the right
DEVICES = ['plug', 'needle', 'switch', 'fuse']
CROWDS = ['round', 'robots', 'critters']
SPEEDS = {'steady': dict(split=(1 / 3, 1 / 3), dwell=(3, 2, 2)), 'rush': dict(split=(1 / 6, 1 / 3), dwell=(3, 2, 1))}
PALETTES = {'night': 'city', 'aurora': 'forest', 'crystal': 'cave'}     # palette -> the pix8 world
LIGHTS = {'night': [(255, 92, 170), (110, 210, 255), (255, 206, 84)], 'aurora': [(120, 255, 190), (170, 120, 255), (255, 230, 120)],
          'crystal': [(80, 240, 255), (255, 110, 230), (150, 120, 255)]}
SUB = {'plug': 'PLUG IT IN. SAVE THE PARTY', 'needle': 'DROP THE NEEDLE. SAVE THE PARTY', 'switch': 'FLIP IT ON. SAVE THE PARTY',
       'fuse': 'FIX THE FUSE. SAVE THE PARTY'}
LEVEL_NAME = {1: 'EVERY BAR', 2: 'FASTER', 3: 'WATCH THE TRAPS'}
GOLD, WHITE, MINT, ROSE = (255, 206, 84), (255, 255, 255), (120, 255, 170), (255, 90, 110)
HOLD_S = 1.5                                      # the win, held at the end
LOOP_TAIL = 9                                     # the last frames fade into frame 0
MUFFLE_HZ, MUFFLE_GAIN, RELEASE_S = 320.0, 0.32, 0.14
PIVOT = (XC, 138)                                 # the jack's cable hangs from the truss here
REACH = 92                                        # pivot to the tip of the jack: the socket is at PIVOT + REACH
MISS_DEG = 5.0                                    # a trap stops this far short (~6 art pixels at the tip)



def _jload(p, **kw):
    with open(p, **kw) as f:
        return json.load(f)

def plan(kicks, snares, gspb, nb, speed, start=1.0):
    """The game, in seconds from the clip's start. kicks / snares: the song's hits (s). gspb: a game beat (s). nb: bars of
    levels. The clip starts `start` game beats before the first bar line. Returns (events, final, levels):
    events [(t, kind, level, dwell)] with kind 'hit' (a real kick: the device is in for `dwell` frames from its frame)
    or 'trap' (a snare, or a beat with no kick, in level 3: the device stops just short); final: the time of the last
    downbeat (a real kick there when there is one); levels: the three levels' start times."""
    sp = SPEEDS[speed]; l1 = max(1, int(round(nb * sp['split'][0]))); l2 = max(1, int(round(nb * sp['split'][1]))); l3 = max(1, nb - l1 - l2)
    nb = l1 + l2 + l3
    bt = lambda b: (start + b) * gspb                              # time of game beat b (0 = the first bar line)
    tol = 0.22 * gspb
    near = lambda t: min(kicks, key=lambda k: abs(k - t)) if kicks else None
    ev = []
    def add(t, kind, lv):
        if t < 0.45 * gspb: return                                  # frame 0 is the challenge, never a hit
        if any(abs(t - e[0]) < max(7 / FPS, 0.4 * gspb) for e in ev): return
        ev.append((t, kind, lv, sp['dwell'][lv - 1] if kind == 'hit' else 1))
    for b in range(l1):                                             # level 1: the kick on each bar line
        k = near(bt(4 * b))
        if k is not None and abs(k - bt(4 * b)) <= tol: add(k, 'hit', 1)
        else:                                                       # no kick on the one: the first kick in that bar
            ks = [x for x in kicks if bt(4 * b) <= x < bt(4 * b + 4)]
            if ks: add(ks[0], 'hit', 1)
    for g in range(4 * l1, 4 * (l1 + l2)):                          # level 2: the kick on each beat
        k = near(bt(g))
        if k is not None and abs(k - bt(g)) <= tol: add(k, 'hit', 2)
    a2, b2 = bt(4 * l1) - tol, bt(4 * (l1 + l2)) - tol
    for k in kicks:                                                 # and the kicks between the beats, a beat apart at most
        if a2 <= k < b2 and all(abs(k - e[0]) >= 0.9 * gspb for e in ev): add(k, 'hit', 2)
    a3, b3 = bt(4 * (l1 + l2)), bt(4 * nb) - 0.3 * gspb
    for k in kicks:                                                 # level 3: every kick, off the beat too
        if a3 - tol <= k < b3: add(k, 'hit', 3)
    # traps: it stops just short on a snare that is not on a kick, and on every other off-beat (the "and" between beats)
    alone = [s for s in snares if a3 <= s < b3 and all(abs(s - k) > 0.3 * gspb for k in kicks)]
    offs = [bt(g + 0.5) for g in range(4 * (l1 + l2), 4 * nb) if g % 2 == 1]
    for s in alone + offs:
        if all(abs(s - k) > 0.3 * gspb for k in kicks): add(s, 'trap', 3)
    ev.sort()
    fk = near(bt(4 * nb)); final = fk if fk is not None and abs(fk - bt(4 * nb)) <= tol else bt(4 * nb)
    ev = [e for e in ev if e[0] < final - max(7 / FPS, 0.4 * gspb)]
    return ev, final, (0.0, bt(4 * l1) - tol, a3 - tol)


def motion(events, final, n):
    """The device's swing, in degrees, for every frame: 0 means it is in its socket. In for `dwell` frames on each hit,
    just short (MISS_DEG) on a trap, and between them a swing out and back (a pendulum that goes through the socket on a
    hit and turns back on a trap). From the final hit on it stays in."""
    keys = [(int(round(t * FPS)), int(round(t * FPS)) + d - 1, kind) for t, kind, _lv, d in events]
    ff = int(round(final * FPS)); keys.append((ff, n + 10, 'hit'))
    th = [0.0] * n; side = 1.0
    gap0 = (keys[1][0] - keys[0][1]) if len(keys) > 1 else 15
    prev_end, prev_th = keys[0][0] - max(8, gap0), 0.0             # it comes in from the side, as if from an earlier swing
    for a, b, kind in keys:
        tgt = 0.0 if kind == 'hit' else side * MISS_DEG
        span = max(1, a - prev_end); amp = min(44.0, max(16.0, 2.2 * span))
        for i in range(max(0, prev_end + 1), min(n, a)):
            u = (i - prev_end) / span
            th[i] = prev_th * (1 - u) + tgt * u + side * amp * math.sin(math.pi * u) ** 0.6   # ** 0.6: it snaps in and out, so the frames either side of a kick miss plainly
        for i in range(max(0, a), min(n, b + 1)): th[i] = tgt
        prev_end, prev_th = b, tgt
        if kind == 'hit': side = -side                              # through the socket and out the other side
    return th


def low_hits(song_dir, song, t0, t1):
    """Kicks from the drum stem's lows: the stem lowpassed under 110 Hz, its energy in 5 ms steps, and every sharp rise
    that reaches a third of the stretch's loud kicks, at least 0.14 s apart (s from t0)."""
    import numpy as np, soundfile as sf
    from scipy.signal import butter, sosfiltfilt
    p = os.path.join(song_dir, 'stems', 'Drums.ogg')
    if not os.path.exists(p): return []
    off = float(song.get('stems_start_sec') or 0); sr = sf.info(p).samplerate
    a = max(0, int((t0 - off) * sr)); y, _ = sf.read(p, start=a, frames=int((t1 - t0) * sr), dtype='float32', always_2d=True)
    if len(y) < sr: return []
    y = y.mean(1); y = sosfiltfilt(butter(4, 110.0, 'low', fs=sr, output='sos'), y)
    hop = int(sr * 0.005); e = np.sqrt(np.array([np.mean(y[j:j + hop] ** 2) for j in range(0, len(y) - hop, hop)]) + 1e-12)
    d = np.maximum(0, np.diff(e, prepend=e[0])); d = np.convolve(d, np.ones(3), 'same')
    top = np.percentile(e, 98); out = []
    for j in range(1, len(d) - 1):
        if d[j] >= d[j - 1] and d[j] > d[j + 1] and d[j] > 0.12 * top and e[min(len(e) - 1, j + 4)] > top / 3:
            t = j * hop / sr
            if not out or t - out[-1] >= 0.14: out.append(t)
    return out


def text_pil(s, size):
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np
    f = ImageFont.truetype(os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf'), size)
    bb = f.getbbox(s, stroke_width=3); im = Image.new('RGBA', (bb[2] - bb[0] + 8, bb[3] - bb[1] + 8), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - bb[0], 4 - bb[1]), s, font=f, fill=(236, 236, 246, 255), stroke_width=3, stroke_fill=(14, 10, 24, 255))
    return np.asarray(im).astype(np.float32)


class Video:
    def __init__(self, song_dir, seed, t0, t1=None):
        import numpy as np
        import beat as audio
        import duo
        from pix8 import World
        self.np, self.audio, self.duo = np, audio, duo
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.song_dir = song_dir; self.seed = seed
        r = random.Random(seed)
        self.device = K.pick('device', DEVICES, r); self.crowd_look = K.pick('crowd', CROWDS, r)
        self.speed = K.pick('speed', sorted(SPEEDS), r); self.palette = K.pick('palette', sorted(PALETTES), r)
        self.who = K.pick('duo', duo.PICK, random.Random(seed * 7919 + 19), weights=duo.ODDS)
        song = _jload(os.path.join(song_dir, 'song.json')); self.songj = song
        import soundfile as sf
        master = next(os.path.join(song_dir, 'master' + e) for e in ('.ogg', '.flac', '.wav') if os.path.exists(os.path.join(song_dir, 'master' + e)))
        self.master = master; end = sf.info(master).duration
        spb = 60.0 / song['tempo']; self.mult = 2 if spb < 0.42 else 1; gspb = spb * self.mult
        bar = 4 * gspb
        nb = max(6, int(math.ceil((13.0 - HOLD_S - gspb) / bar)))
        while nb > 6 and nb * bar + gspb + HOLD_S > 24.5: nb -= 1
        dur = nb * bar + gspb + HOLD_S
        # the first bar line (four song beats from its first downbeat, in game bars) at or after t0, moved back if the song ends first
        b_t0 = audio.beat_of_time(song, t0)
        b0 = math.ceil(b_t0 / (4 * self.mult)) * 4 * self.mult
        while b0 > 0 and audio.time_of_beat(song, b0) + dur > end - 0.5: b0 -= 4 * self.mult
        self.t0 = audio.time_of_beat(song, b0) - gspb                # one game beat of lead-in before the first bar line
        if self.t0 < 0: b0 += 4 * self.mult; self.t0 = audio.time_of_beat(song, b0) - gspb
        # the game beat follows the song's measured beats (a little drift over 20 s is absorbed by snapping to real kicks)
        gspb = (audio.time_of_beat(song, b0 + 4 * self.mult * nb) - audio.time_of_beat(song, b0)) / (4 * nb)
        self.gspb = gspb; self.nb = nb
        self.t1 = self.t0 + gspb + nb * 4 * gspb + HOLD_S
        self.n = int(round((self.t1 - self.t0) * FPS))
        pj = audio.project(self.slug, self.t0, self.t1)
        if pj and len(pj['kick']) >= 4:
            kicks = [t for t, _ in pj['kick']]; snares = [t for t, _ in pj['snare']]; self.source = 'project'
        else:
            a = audio.load(self.slug, self.t0, self.t1)
            kicks = [t for t, k, _s in a['hit_times'] if k == 'kick']; snares = [t for t, k, _s in a['hit_times'] if k == 'snare']; self.source = 'stems'
            # beat.py's sorter is strict about kicks: the drum stem's lows too, kept only where they sit on the song's
            # eighth-note grid (a low hit off the grid is more likely a tom, a bass bleed or a wrong grid than a kick)
            low = [t for t in low_hits(song_dir, song, self.t0, self.t1) if abs(((audio.beat_of_time(song, self.t0 + t) * 2) + 0.5) % 1 - 0.5) < 0.1]
            low = sorted(set(low) | set(kicks))
            if len(low) > len(kicks):
                kicks = low; snares = [x for x in snares if all(abs(x - k) > 0.05 for k in kicks)]
        merged = []
        for k in sorted(kicks):                                    # one kick heard twice (two layers, two detectors): once
            if not merged or k - merged[-1] > 0.06: merged.append(k)
        self.kicks, self.snares = merged, sorted(snares)
        self.events, self.final, self.level_at = plan(self.kicks, self.snares, gspb, nb, self.speed)
        hits = [e for e in self.events if e[1] == 'hit']
        if len(hits) < 5 or len({e[2] for e in hits}) < 3:
            print('not rendered: %d kicks to play here (%s, %s)' % (len(hits), self.slug, self.source)); sys.exit(3)
        self.theta = motion(self.events, self.final, self.n)
        self.final_f = int(round(self.final * FPS))
        self.on = np.array([abs(x) < 1e-6 for x in self.theta])       # the frames the device is in: party on
        self.on_until = {}                                         # frame -> frames since that hit began (for the bounce)
        for t, kind, lv, d in self.events + [(self.final, 'hit', 3, self.n)]:
            if kind != 'hit': continue
            f = int(round(t * FPS))
            for i in range(f, min(self.n, f + d)): self.on_until[i] = i - f
        self.hit_frames = sorted(int(round(t * FPS)) for t, k, _l, _d in self.events if k == 'hit')
        self.total = len(self.hit_frames) + 1
        self.world = World(PALETTES[self.palette], seed)
        self.lights = LIGHTS[self.palette]
        title = song.get('title', self.slug)
        self.credit = '\u266a %s \u2014 %s' % (title, song.get('artist', 'Close Quarters'))
        import credit as _credit
        self.credit = _credit.handle(seed, self.credit); self.credit_sp = text_pil(self.credit, 36 if '@' in self.credit else 30)
        rr = random.Random(seed * 31 + 7)
        self.people = self._crowd(rr)
        self.confetti = [(rr.uniform(0, 270), rr.uniform(-60, 0), rr.uniform(0.6, 1.4), rr.choice(self.lights + [WHITE]), rr.uniform(0, 6.28)) for _ in range(70)]
        self.caption = 'pause on the kick'
        yy, xx = np.mgrid[0:480, 0:270]
        self.vig = np.clip(1.12 - 0.55 * (((xx - 135) / 270) ** 2 * 2 + ((yy - 240) / 480) ** 2 * 1.4), 0.6, 1.0)[..., None].astype(np.float32)

    # ------------------------------------------------------------ the plan, read back
    def level(self, i):
        t = i / FPS
        return 3 if t >= self.level_at[2] else 2 if t >= self.level_at[1] else 1

    def is_on(self, i): return bool(self.on[min(i, self.n - 1)])

    def won(self, i): return i >= self.final_f

    # ------------------------------------------------------------ the crowd
    def _crowd(self, r):
        np = self.np
        cols = [(196, 160, 255), (120, 220, 200), (255, 176, 140), (150, 200, 255), (255, 214, 120), (230, 140, 200), (170, 230, 140)]
        shirts = [(70, 60, 120), (40, 90, 110), (120, 50, 80), (60, 70, 50), (90, 70, 140), (40, 50, 90)]
        rows = [(299, 6, 12, 22), (321, 8, 9, 30), (346, 11, 6, 46)]           # y of the heads, head radius, how many, spacing
        out = []
        for ri, (y, rad, n, gap) in enumerate(rows):
            x0 = 135 - gap * (n - 1) / 2 + r.uniform(-4, 4)
            for j in range(n):
                out.append(dict(x=x0 + j * gap + r.uniform(-3, 3), y=y + r.uniform(-2, 2), r=rad, row=ri, col=r.choice(cols), shirt=r.choice(shirts),
                                ph=r.uniform(0, 6.28), who=None, hair=r.randrange(3)))
        if self.who in self.duo.WHO:                                            # the duo: two in the front row, middle-left
            front = [p for p in out if p['row'] == 2]; front.sort(key=lambda p: p['x'])
            for p, k in zip(front[1:3], self.duo.kinds(self.who)):
                p['who'] = k; p['col'] = self.duo.HEAD; p['shirt'] = self.duo.WHO[k]['main']
        return out

    def person(self, c, p, happy, i, kick):
        np = self.np
        from pix8 import solid, disc_mask, poly_mask, INK
        x, y, rad = p['x'], p['y'], p['r']
        if happy: y -= 2 * kick + (1 if (i + int(p['ph'] * 3)) % 4 < 2 else 0)
        elif (i // 3 + int(p['ph'] * 5)) % 5 == 0: x += 1 if int(p['ph'] * 9) % 2 else -1   # a miserable shiver
        xi, yi = int(round(x)), int(round(y))
        body = poly_mask([(x - rad * 1.25, y + rad * 3.2), (x - rad * 1.05, y + rad * 0.9), (x + rad * 1.05, y + rad * 0.9), (x + rad * 1.25, y + rad * 3.2)])
        solid(c, body, p['shirt'], grad=0.4)
        if p['who']:                                                            # the duo's white tee under the open shirt
            tee = poly_mask([(x - rad * 0.35, y + rad * 3.2), (x - rad * 0.3, y + rad * 0.95), (x + rad * 0.3, y + rad * 0.95), (x + rad * 0.35, y + rad * 3.2)])
            c[tee] = (240, 238, 236)
        look = self.crowd_look
        if look == 'robots':
            head = np.zeros((480, 270), bool); head[yi - rad:yi + rad, xi - rad:xi + rad] = True
            solid(c, head, p['col'] if not p['who'] else self.duo.HEAD, grad=0.3)
            if not p['who']:
                c[yi - rad - 4:yi - rad, xi] = INK; c[yi - rad - 5:yi - rad - 3, xi - 1:xi + 1] = ROSE if happy else (90, 80, 110)
        else:
            head = disc_mask(x, y, rad)
            solid(c, head, p['col'], grad=0.3)
            if look == 'critters' and not p['who']:
                for s in (-1, 1):
                    ear = poly_mask([(x + s * rad * 0.95, y - rad * 0.2), (x + s * rad * 0.85, y - rad * 1.45), (x + s * rad * 0.2, y - rad * 0.85)])
                    solid(c, ear, p['col'])
            elif look == 'round' and not p['who'] and p['hair'] < 2:
                hair = disc_mask(x, y - rad * 0.35, rad * 1.02) & ~disc_mask(x, y + rad * 0.25, rad * 1.0)
                c[hair & ~head] = INK; c[hair & head] = (40, 30, 50) if p['hair'] == 0 else (120, 70, 50)
        # the face: eyes and a mouth, a few pixels each
        e = max(1, rad // 4); ex = max(2, int(rad * 0.42)); ey = yi - max(1, rad // 6)
        if happy:
            for s in (-1, 1):                                                   # ^ ^
                c[ey, xi + s * ex - e:xi + s * ex + e + 1] = INK; c[ey - 1, xi + s * ex] = INK
            mw = max(2, int(rad * 0.5)); my = yi + max(2, rad // 3)
            c[my:my + max(2, rad // 3), xi - mw:xi + mw + 1] = (60, 20, 40); c[my, xi - mw:xi + mw + 1] = INK
        else:
            for s in (-1, 1):                                                   # squeezed shut: > <
                c[ey, xi + s * ex - e:xi + s * ex + e + 1] = INK
            mw = max(2, int(rad * 0.4)); my = yi + max(2, rad // 3) + 1
            c[my, xi - mw + 1:xi + mw] = INK; c[my + 1, xi - mw] = INK; c[my + 1, xi + mw] = INK   # a frown
        if p['who']: self.hat(c, x, y, rad, p['who'])
        hand = (p['col'] if not p['who'] else self.duo.HEAD)
        if happy:                                                               # arms up, hands in the air
            for s in (-1, 1):
                hx, hy = x + s * rad * 1.5, y - rad * (1.7 + 0.3 * math.sin(i * 0.5 + p['ph']))
                arm = poly_mask([(x + s * rad * 0.9, y + rad * 1.1), (x + s * rad * 1.15, y + rad * 1.1), (hx + s * 1.5, hy), (hx - s * 1.5, hy)])
                solid(c, arm, p['shirt']); solid(c, disc_mask(hx, hy, max(2, rad * 0.32)), hand)
        else:                                                                   # hands over the ears
            for s in (-1, 1):
                solid(c, disc_mask(x + s * rad * 1.02, y + rad * 0.05, max(2, rad * 0.36)), hand)

    def hat(self, c, x, y, rad, who):
        """The duo's hats in pixels: a red Santa hat flopping right with a white brim and pompom, or a tall blue elf hat
        with its light band and a white pompom (studio/duo.py's colours)."""
        from pix8 import solid, disc_mask, poly_mask
        D = self.duo; by = y - rad * 0.55
        if who == 'santa':
            cone = poly_mask([(x - rad * 1.0, by), (x - rad * 0.3, by - rad * 1.5), (x + rad * 0.6, by - rad * 1.35), (x + rad * 1.45, by - rad * 0.55), (x + rad * 1.0, by)])
            solid(c, cone, D.RED); pom = (x + rad * 1.5, by - rad * 0.45)
        else:
            cone = poly_mask([(x - rad * 0.95, by), (x + rad * 0.15, by - rad * 2.3), (x + rad * 0.95, by)])
            solid(c, cone, D.BLUE)
            band = cone & poly_mask([(x - rad, by - rad * 0.75), (x + rad, by - rad * 0.75), (x + rad, by - rad * 1.0), (x - rad, by - rad * 1.0)])
            c[band] = D.BLUE_BAND; pom = (x + rad * 0.15, by - rad * 2.35)
        brim = poly_mask([(x - rad * 1.1, by + rad * 0.2), (x - rad * 1.1, by - rad * 0.25), (x + rad * 1.1, by - rad * 0.25), (x + rad * 1.1, by + rad * 0.2)])
        solid(c, brim, D.FUR); solid(c, disc_mask(pom[0], pom[1], max(1.5, rad * 0.3)), D.FUR)

    # ------------------------------------------------------------ the booth
    def booth(self, c, i, on, kick):
        np = self.np
        from pix8 import solid, glow, disc_mask, poly_mask, INK, title
        L = self.lights
        # the truss with its stage lights
        c[130:136, 0:270] = (34, 30, 52); c[130, 0:270] = (70, 64, 100); c[135, 0:270] = INK
        for x in range(6, 270, 12): c[131:135, x:x + 2] = (20, 16, 32)
        for j, x in enumerate((30, 80, 190, 240)):
            can = np.zeros((480, 270), bool); can[136:146, x - 5:x + 5] = True; solid(c, can, (60, 56, 80))
            lit = L[j % len(L)]
            c[144:146, x - 4:x + 4] = lit if on else (50, 44, 66)
        # speakers, either side
        for sx in (14, 206):
            box = np.zeros((480, 270), bool); box[160:290, sx:sx + 50] = True; solid(c, box, (40, 36, 56), grad=0.5)
            for cy, rr in ((198, 16), (252, 20)):
                pump = (1.5 * kick) if on else 0
                cone = disc_mask(sx + 25, cy, rr + pump); solid(c, cone, (26, 22, 38), rim=False)
                ring = disc_mask(sx + 25, cy, rr + pump) & ~disc_mask(sx + 25, cy, rr - 2 + pump)
                c[ring] = (255, 170, 90) if on else (70, 62, 90)
                c[disc_mask(sx + 25, cy, 4)] = (255, 220, 150) if on else (60, 54, 80)
                if on: glow(c, sx + 25, cy, rr * 1.1, (255, 150, 80), 0.55)
        # the table: a cloth front, the gear on top
        top = np.zeros((480, 270), bool); top[236:244, 66:194] = True; solid(c, top, (70, 64, 96))
        front = np.zeros((480, 270), bool); front[244:292, 70:190] = True; solid(c, front, (30, 26, 46), grad=0.6)
        for x in range(76, 186, 9): c[246:290, x] = (38, 34, 58)
        plate = (40, 140, 90) if on else (120, 26, 40)
        title(c, 'SOUND ON' if on else 'NO SOUND', XC, 262, 1, (220, 255, 230) if on else (255, 120, 130), plate=plate)
        if on: glow(c, XC, 265, 30, (120, 255, 170), 0.5)

    def gear(self, c, i, on, th):
        """The device and what it goes into. th: the swing in degrees (0: in)."""
        np = self.np
        from pix8 import solid, glow, disc_mask, poly_mask, INK, title
        d = self.device; L = self.lights
        # a mixer on the table: faders and meters that come up with the sound
        mix = np.zeros((480, 270), bool); mix[224:236, 92:168] = True; solid(c, mix, (52, 48, 74))
        for j in range(6):
            x = 98 + j * 11; lvl = (3 + (j * 5 + i) % 5) if on else 0
            for q in range(5):
                c[233 - 2 * q, x:x + 6] = ((120, 255, 170) if q < 3 else GOLD if q < 4 else ROSE) if q < lvl else (30, 26, 44)
        if d == 'plug':
            sx, sy = PIVOT[0], PIVOT[1] + REACH                                     # the socket on top of the mixer
            for k in range(-7, 8):                                                  # a dotted outline of where the jack goes
                if k % 2 == 0: c[sy - 20, sx + k] = GOLD
            for q in range(-20, 0, 2): c[sy + q, sx - 7] = GOLD; c[sy + q, sx + 7] = GOLD
            c[sy - 1:sy + 3, sx - 5:sx + 6] = (12, 8, 18)
            a = math.radians(th); ux, uy = math.sin(a), math.cos(a); px, py = -uy, ux
            P = lambda dd, w: (PIVOT[0] + ux * dd + px * w, PIVOT[1] + uy * dd + py * w)
            import cv2
            p0 = (int(round(PIVOT[0])), int(round(PIVOT[1]))); p1 = tuple(int(round(v)) for v in P(REACH - 38, 0))
            cv2.line(c, p0, p1, (16, 12, 24), 4, cv2.LINE_8); cv2.line(c, p0, p1, (64, 60, 86), 2, cv2.LINE_8)
            solid(c, poly_mask([P(REACH - 40, -4), P(REACH - 40, 4), P(REACH - 36, 6.5), P(REACH - 18, 6.5), P(REACH - 18, -6.5), P(REACH - 36, -6.5)]), (44, 40, 56), hi=(120, 114, 140))
            for g in (REACH - 33, REACH - 28, REACH - 23):                          # grip ridges
                q0, q1 = P(g, -6), P(g, 6); cv2.line(c, tuple(int(round(v)) for v in q0), tuple(int(round(v)) for v in q1), (24, 20, 34), 1, cv2.LINE_8)
            solid(c, poly_mask([P(REACH - 18, -5), P(REACH - 18, 5), P(REACH - 14, 5), P(REACH - 14, -5)]), (200, 200, 216))
            solid(c, poly_mask([P(REACH - 14, -3), P(REACH - 14, 3), P(REACH - 2, 3), P(REACH, 0), P(REACH - 2, -3)]), (240, 190, 70), hi=(255, 240, 160))
            for g in (REACH - 9, REACH - 5):
                q0, q1 = P(g, -3), P(g, 3); cv2.line(c, tuple(int(round(v)) for v in q0), tuple(int(round(v)) for v in q1), (120, 80, 20), 1, cv2.LINE_8)
            if on: glow(c, sx, sy - 8, 22, GOLD, 0.9)
        elif d == 'needle':
            cx, cy = XC - 14, 214                                                   # a turntable on the mixer
            deck = np.zeros((480, 270), bool); deck[196:236, 72:188] = True; solid(c, deck, (60, 54, 80))
            yy, xx = np.ogrid[0:480, 0:270]; rec = ((xx - cx) / 40.0) ** 2 + ((yy - cy) / 15.0) ** 2 <= 1
            c[rec] = (18, 14, 24)
            spin = (i * (0.5 if on else 0.05)) % 6.28
            for k in range(3):
                ang = spin + k * 2.09; gx, gy = int(cx + 26 * math.cos(ang)), int(cy + 9 * math.sin(ang)); c[gy, gx] = (90, 84, 110)
            lab = ((xx - cx) / 12.0) ** 2 + ((yy - cy) / 4.5) ** 2 <= 1; c[lab] = L[0]
            tx, ty = cx + 30, cy - 4                                                # the target groove, dotted
            for k in range(-3, 4, 2): c[ty + 3, tx + k] = GOLD
            pvx, pvy = 178, 200
            lift = min(1.0, abs(th) / 30.0); ang = math.atan2(ty - pvy, tx - pvx) - math.radians(abs(th) * 1.4)
            ln = math.hypot(tx - pvx, ty - pvy); hx, hy = pvx + ln * math.cos(ang), pvy + ln * math.sin(ang) - 16 * lift
            import cv2
            cv2.line(c, (pvx, pvy), (int(round(hx)), int(round(hy))), (16, 12, 24), 4, cv2.LINE_8)
            cv2.line(c, (pvx, pvy), (int(round(hx)), int(round(hy))), (200, 200, 220), 2, cv2.LINE_8)
            solid(c, disc_mask(pvx, pvy, 6), (120, 116, 140))
            solid(c, poly_mask([(hx - 6, hy - 3), (hx + 4, hy - 3), (hx + 4, hy + 3), (hx - 6, hy + 3)]), (240, 190, 70))
            if on: glow(c, tx, ty, 14, GOLD, 0.8)
        elif d == 'switch':
            px0, py0 = XC - 17, 158                                                 # a big switch plate on a post
            c[210:224, XC - 2:XC + 3] = (40, 36, 56)
            plate = np.zeros((480, 270), bool); plate[py0:py0 + 52, px0:px0 + 34] = True; solid(c, plate, (230, 226, 240) if on else (150, 146, 170))
            slot = np.zeros((480, 270), bool); slot[py0 + 7:py0 + 45, XC - 4:XC + 5] = True; c[slot] = (30, 26, 40)
            title(c, 'ON', XC, py0 - 10, 1, MINT if on else (110, 104, 130))
            pos = min(1.0, abs(th) / 26.0)                                          # 0: all the way up (ON)
            ly = int(round(py0 + 8 + 26 * pos))
            solid(c, np.pad(np.ones((11, 15), bool), ((ly, 480 - ly - 11), (XC - 7, 270 - XC - 8))), (250, 250, 255) if on else (205, 200, 220))
            for k in range(-8, 9, 2): c[py0 + 7, XC + k] = GOLD                    # the ON mark, dotted
            if on: glow(c, XC, py0 + 13, 20, MINT, 0.7)
        else:                                                                       # fuse
            bx, by = XC - 20, 168
            box = np.zeros((480, 270), bool); box[by:by + 50, bx:bx + 40] = True; solid(c, box, (80, 76, 100), grad=0.4)
            c[by + 4:by + 46, bx + 4:bx + 36] = (22, 18, 32)
            for cx_ in (XC - 9, XC + 8): c[by + 10:by + 40, cx_:cx_ + 2] = (190, 190, 210)   # the clips
            for k in range(by + 10, by + 40, 2): c[k, XC - 11] = GOLD; c[k, XC + 11] = GOLD     # where it goes, dotted
            title(c, 'FUSE', XC, by - 10, 1, GOLD if on else (150, 146, 170))
            off = abs(th) * 1.1; sway = th * 0.25
            fx, fy = XC + sway, by + 11 - off
            body = poly_mask([(fx - 7, fy), (fx + 7, fy), (fx + 7, fy + 26), (fx - 7, fy + 26)])
            solid(c, body, (150, 210, 230) if on else (110, 150, 170))
            for yy_ in (fy, fy + 22):
                solid(c, poly_mask([(fx - 8, yy_), (fx + 8, yy_), (fx + 8, yy_ + 4), (fx - 8, yy_ + 4)]), (220, 220, 236))
            if on:
                c[int(fy) + 5:int(fy) + 22, int(fx)] = (255, 240, 160); glow(c, XC, by + 24, 18, GOLD, 0.8)

    # ------------------------------------------------------------ a frame
    def small(self, i):
        np = self.np
        from pix8 import glow, title, INK
        on = self.is_on(i); won = self.won(i); lv = self.level(i); t = i / FPS
        since = self.on_until.get(i, 99); kick = math.exp(-since / 3.0) if on else 0.0
        c = np.zeros((480, 270, 3), np.float32)
        cam = 6 * math.sin(t * 0.33)
        self.world.back(c, t, t / self.gspb, kick, 0.0, 0.6 if on else 0.0, 0.8 if on else 0.15, cam)
        if not on: c = c * 0.42 + c.mean(2, keepdims=True) * 0.1            # no sound: the party is dark
        if on:                                                              # light beams from the truss
            yy, xx = np.mgrid[0:480, 0:270]
            for j, x in enumerate((30, 80, 190, 240)):
                sw = 0.5 * math.sin(t * 2.3 + j * 1.7) + (j - 1.5) * 0.18
                dx = xx - (x + (yy - 146) * sw)
                beam = (yy > 146) & (np.abs(dx) < 3 + (yy - 146) * 0.09)
                c[beam] += np.array(self.lights[j % len(self.lights)], np.float32) * 0.22
        self.booth(c, i, on, kick)
        self.gear(c, i, on, self.theta[min(i, self.n - 1)])
        for p in sorted(self.people, key=lambda p: p['row']): self.person(c, p, on, i, kick)
        if on and (won or since < 6):                                       # confetti
            tt = (i - self.final_f) if won else since
            for x0, y0, sp, col, ph in self.confetti:
                x = (x0 + 8 * math.sin(tt * 0.2 + ph)) % 270; y = y0 + tt * 3.2 * sp + (140 if not won else 0)
                if 140 < y < 395: c[int(y):int(y) + 2, int(x):int(x) + 2] = col
        c *= self.vig
        # the words: level, title, sub
        if won:
            title(c, 'DID YOU', XC, 58, 3, WHITE, (200, 200, 230)); title(c, 'GET IT?', XC, 82, 3, (255, 236, 150), GOLD)   # in for good is no catch (Dylan, 2026-12-30: too easy)
            title(c, 'IT PLUGGED IN %d TIMES BEFORE THIS' % (self.total - 1), XC, 108, 1, (220, 226, 255))
        elif on:
            title(c, 'YOU SAVED', XC, 58, 3, WHITE, MINT); title(c, 'THE PARTY', XC, 82, 3, WHITE, MINT)
            title(c, 'PAUSED ON THE KICK', XC, 108, 1, (220, 255, 230))
        else:
            title(c, 'PAUSE ON', XC, 58, 3, WHITE, (200, 200, 230))
            w = (8 * 6 - 1) * 3; x0 = XC - w // 2
            title(c, 'THE', x0, 82, 3, WHITE, (200, 200, 230), align='l'); title(c, 'KICK', x0 + 4 * 18, 82, 3, (255, 236, 150), GOLD, align='l')
            title(c, SUB[self.device], XC, 108, 1, (220, 226, 255))
        fresh = not won and (t - self.level_at[lv - 1]) < 0.8 and int(t * 8) % 2 == 0
        title(c, ('LEVEL %d/3  %s' % (lv, LEVEL_NAME[lv])) if not won else 'THE WHOLE SONG', XC, 119, 1,
              WHITE if fresh else GOLD, plate=(20, 14, 34))
        return np.clip(c, 0, 255)

    def frame(self, i):
        import cv2
        np = self.np
        c = self.small(i)
        bloom = cv2.resize(cv2.GaussianBlur(np.clip(c - 150, 0, 255), (0, 0), 3.0), (W, H), interpolation=cv2.INTER_LINEAR)
        big = cv2.resize(c, (W, H), interpolation=cv2.INTER_NEAREST) + bloom * 0.55
        sp = self.credit_sp; h, w = sp.shape[:2]; x0, y0 = int(W / 2 - w / 2), 1486 - h // 2
        a = sp[..., 3:4] / 255.0; big[y0:y0 + h, x0:x0 + w] = big[y0:y0 + h, x0:x0 + w] * (1 - a) + sp[..., :3] * a
        return np.clip(big, 0, 255).astype(np.uint8)

    def looped(self, i):
        np = self.np
        o = self.frame(i); tail = self.n - i
        if tail > LOOP_TAIL: return o
        if not hasattr(self, '_f0'): self._f0 = self.frame(0).astype(np.float32)
        a = (LOOP_TAIL + 1 - tail) / (LOOP_TAIL + 1)
        return loopend.turn(o, self._f0, a)

    # ------------------------------------------------------------ the sound
    def gain(self, sr, length):
        """0..1 per sample: 1 = the full mix (the device is in), 0 = muffled. Full on each hit's frames (from 5 ms before
        the kick), ringing out over RELEASE_S; full from the final downbeat to the end."""
        np = self.np
        g = np.zeros(length, np.float32); tt = np.arange(length) / sr
        for t, kind, _lv, d in self.events:
            if kind != 'hit': continue
            a, b = t - 0.005, int(round(t * FPS) + d) / FPS
            m = (tt >= a) & (tt < b); g[m] = 1
            rel = (tt >= b) & (tt < b + RELEASE_S * 3); g[rel] = np.maximum(g[rel], np.exp(-(tt[rel] - b) / RELEASE_S))
        g[tt >= self.final - 0.005] = 1
        k = max(1, int(sr * 0.003)); g = np.convolve(g, np.ones(k) / k, 'same')      # no clicks
        return g

    def sound(self, out):
        np = self.np
        import soundfile as sf
        from scipy.signal import butter, sosfiltfilt
        info = sf.info(self.master); sr = info.samplerate
        a0 = int(self.t0 * sr); y, _ = sf.read(self.master, start=a0, frames=int((self.t1 - self.t0) * sr), dtype='float32', always_2d=True)
        sos = butter(4, MUFFLE_HZ, 'low', fs=sr, output='sos'); muff = sosfiltfilt(sos, y, axis=0).astype(np.float32) * MUFFLE_GAIN
        g = self.gain(sr, len(y))[:, None]
        mix = y * g + muff * (1 - g)
        fi, fo = int(0.05 * sr), int(0.35 * sr)
        mix[:fi] *= np.linspace(0, 1, fi)[:, None]; mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
        wav = out[:-4] + '.kick.wav'; sf.write(wav, np.clip(mix, -1, 1), sr)
        aud = out[:-4] + '.m4a'
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', wav, '-c:a', 'aac', '-b:a', '192k', aud], check=True)
        os.remove(wav); return aud

    def render(self, out):
        if '--frames' in sys.argv:
            from PIL import Image
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.looped(f)).resize((360, 640), Image.NEAREST) for f in fs]
            cols = min(5, len(ims)); rows = (len(ims) + cols - 1) // cols
            sheet = Image.new('RGB', (360 * cols, 640 * rows))
            for j, im in enumerate(ims): sheet.paste(im, ((j % cols) * 360, (j // cols) * 640))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames; hits', self.hit_frames, 'final', self.final_f); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.looped(i).tobytes())
            if i % 90 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = self.sound(out)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record()
        rec['plan'] = dict(caption=self.caption, source=self.source, hits=self.hit_frames, final=self.final_f,
                           traps=sorted(int(round(t * FPS)) for t, k, _l, _d in self.events if k == 'trap'),
                           levels=[round(x, 3) for x in self.level_at], half_time=self.mult == 2)
        rec['own_credit'] = True
        with open(out[:-4] + '.json', 'w') as f: json.dump(rec, f)
        print('done', out, rec['knobs'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 40.0
    Video(sys.argv[1], int(sys.argv[2]), t0).render(sys.argv[3])
