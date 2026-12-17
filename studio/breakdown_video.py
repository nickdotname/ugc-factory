#!/usr/bin/env python3
"""The breakdown: a song taken apart in front of a crowd, one part at a time, and put back (@close__quarters, style `breakdown`).

    python studio/breakdown_video.py SONG_DIR SEED OUT.mp4          (CQ_WINDOW="t0,t1": where in the song to start looking)
    python studio/breakdown_video.py SONG_DIR SEED SHEET.png --frames 20,200,400

After a friend's reel (2026-12-15, a house producer; one like it passed a million views as a trial reel), measured
before this was built (docs/brain/styles.md, breakdown): a title and a mode label over a letterboxed scene in pixel line
art, a two-line caption under it, a progress line; the full mix, then the beat alone, then the bass alone, then
everything back while the crowd goes off. What makes it work is that you HEAR each part alone: the picture only points
at what the sound is already doing. So this style has one hard rule: the sound is rebuilt from full-quality stems
(44.1 kHz stereo), and where they cannot be had there is no video. The repo's own stems (mono 22 kHz) are for finding
hits, not for listening to. studio/hifi.py separates the stretch a video uses from the master when the video is made
(htdemucs_ft, ~2 min on two cores) and refuses stems that do not add back up to the master.

  bars        mode        sound                       picture (studio/stage2d.py)
  1           FULL MIX    the master                  the whole stage, the crowd nodding
  3           DRUMS       the drum stem alone         the camera goes to the kit; the crowd dips on every kick
  3           BASS        the bass stem alone         to the bass; the crowd sways one way, then the other, note by note
  2           VOCALS      the vocal stem alone        to the mic; hands start going up            (only where the voice plays)
  3           FULL MIX    the master                  everything, the beams on, the crowd jumping on the kick
Every cut is on a bar line. Nothing is lit or moved that is not in the part being heard: the hits come from the song's
Ableton project where it has one (studio/mathviz/beat.py `project`), else from the full-quality stems.

A part is soloed only where it is really playing (`playing`): the stretch within 5 dB of the part's own loud level in
the song, four seconds in five within 9 dB of it, and that loud level within 10 dB of the song's loudest stem (a
separated stem is never silent: where the drums are out, the "drum" stem is the bleed of the bass and guitar, 10 dB
down; docs/brain/traps.md). The stretch is the one nearest the window nightly gave where the whole cut fits.

The lines say only what was measured in this stretch (`facts`): "the kick lands on every beat" is used when it does.
Two looks (knob `look`), one sound, one script and one page: `stage`, the show in pixel line art; `gig`, the same show
in 3D (studio/planet/gig.py, Cycles: a band and a crowd of sprouts in outfits, 720 x 540, fitted to the page's panel
like the line art). Until 2026-12-16 the 3D look (`sprouts`) filled the frame with its own big condensed type over it;
Dylan: "the text is still very AI, base it off of Mackey's text style and format more", so both looks now share the
reference's page and its voice (lines_for).
Knobs (studio/knobs.py): ask (the opening question; the freshness subject), accent (the colour set), look, order (which
part is heard alone first: the table above is `drums-bass-vocals`; the lines follow the order).
Since 2026-12-16 also `mode` (what is done to the sound: `breakdown`, the above, or a take from studio/breakdown_takes.py:
build, strip, filter, room, solo, swap) and more looks for the panel (the 3D rooms foamroom, garage, rooftop from
studio/planet/jam3d.py; bedroom and car in line art from studio/rooms2d.py). Same page, same rule: only what is in the
sound moves or is named.
Exits 3 (no video): no full-quality stems (no separator, or it failed its check), drums or bass not playing, or no
stretch of whole bars that fits.
"""
import importlib.util, json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import stage2d
import hifi
import breakdown_takes as T
import rooms2d

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
PX = 3; SW, SH = stage2d.W, stage2d.H                      # the scene: 360 x 270, three times up
SCENE_Y = 432; MARGIN = 64
SR = 44100
PAGE = (5, 5, 9)
ACCENTS = {'ember': dict(DRUMS=(255, 186, 92), BASS=(96, 222, 230), VOCALS=(255, 146, 196), REST=(186, 170, 255)),
           'mint':  dict(DRUMS=(132, 232, 196), BASS=(176, 160, 255), VOCALS=(255, 206, 120), REST=(255, 150, 160)),
           'coral': dict(DRUMS=(255, 140, 122), BASS=(120, 190, 255), VOCALS=(214, 240, 140), REST=(250, 214, 150)),
           # 2026-12-16 (Dylan: "all of these Mackey styled posts need to be varying and experiment as well"): more of the
           # reference's sets, one warm and one cool part a page, never two neighbours of a hue
           'sodium': dict(DRUMS=(255, 176, 64), BASS=(110, 170, 255), VOCALS=(255, 226, 190), REST=(232, 120, 150)),
           'dusk':  dict(DRUMS=(255, 160, 140), BASS=(150, 140, 255), VOCALS=(120, 226, 204), REST=(250, 208, 110)),
           'ice':   dict(DRUMS=(150, 206, 255), BASS=(255, 120, 172), VOCALS=(242, 232, 160), REST=(140, 236, 210))}
WHITE = (240, 242, 250)
ASKS = {'moving': 'Why does this song\nget your head going?', 'apart': 'Which part of this song\nis your body following?', 'nod': 'What are you actually\nnodding to right now?'}
STEM = {'DRUMS': 'Drums', 'BASS': 'Bass', 'VOCALS': 'Vocals'}
LOUD_OWN, LOUD_SEC, SHARE, LOUD_SONG = 5.0, 9.0, 0.8, 10.0  # dB under its own loud level (the stretch; a second), the share of seconds, and its loud level under the song's loudest stem
JAM = ('foamroom', 'garage', 'rooftop')                     # the 3D rooms of `sides` (studio/planet/jam3d.py): the drummer lit on the left, the bassist on the right
LOOKS2D = ['stage', 'bedroom', 'car']                       # line art: the show (stage2d), a producer's desk and a car at night (rooms2d)
LOOKS = ['stage', 'gig'] + list(JAM) + LOOKS2D[1:]          # `gig` was `sprouts` until 2026-12-16, when its picture moved into the page's panel (clips made before carry the old name and are retired)
ORDERS = ['drums-bass-vocals', 'bass-drums-vocals', 'drums-vocals-bass', 'vocals-drums-bass']       # the order the parts are heard alone
LW, LH, HOLD = 720, 540, 2                                  # the gig look: drawn at 720 x 540 for the page's panel, 15 pictures a second, each held twice
CROWD = [(0.95, 0.5, 0.2), (0.2, 0.6, 0.95), (0.95, 0.8, 0.25), (0.4, 0.85, 0.55), (0.75, 0.45, 0.95)]
STAND = {'BASS': -1.25, 'DRUMS': 0.0, 'VOCALS': 1.25}       # where each player stands in the 3D show (gig.py PLAYERS)
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 - 0.5)
OVER = 0.7                                                  # the bass alone: how much overtone is added, as a share of its low end's energy (see overtones)
BARS = 14                                                   # the wall of light in the gig look: a spectrum of what is being heard
LIFT = 10.0                                                # dB: the most a part alone is turned up towards the full mix


def levels(song_dir):
    """Each stem's level in dB for every second of the song, and its loud level (the 90th percentile)."""
    import soundfile as sf
    out = {}
    for stem in ('Drums', 'Bass', 'Vocals', 'Other'):
        y, sr = sf.read(os.path.join(song_dir, 'stems', stem + '.ogg')); y = y if y.ndim == 1 else y.mean(1)
        n = len(y) // sr; v = np.array([10 * np.log10(np.mean(y[i * sr:(i + 1) * sr] ** 2) + 1e-12) for i in range(n)])
        out[stem] = (v, float(np.percentile(v, 90)) if n else -120.0)
    return out


def playing(lv, stem, t0, t1, off=0.0):
    """Whether the stem is really playing in [t0, t1) (see the module's note on bleed): the song has the part at all (its
    loud level within LOUD_SONG of the loudest stem's), the stretch as a whole is within LOUD_OWN of that loud level, and
    at least SHARE of its seconds are within LOUD_SEC of it (a part may breathe; it may not be absent)."""
    v, loud = lv[stem]; top = max(l for _v, l in lv.values())
    if loud < top - LOUD_SONG: return False
    a, b = int(max(0, math.floor(t0 - off))), int(min(len(v), math.ceil(t1 - off)))
    if b <= a: return False
    seg = v[a:b]; whole = 10 * math.log10(float(np.mean(10 ** (seg / 10))) + 1e-12)
    return whole >= loud - LOUD_OWN and float(np.mean(seg >= loud - LOUD_SEC)) >= SHARE


def fits(lv, sections, off=0.0):
    """Whether a breakdown can be cut on these sections [(mode, t0, t1)]: each part is playing where it is heard alone,
    and the drums and the bass are both in where the full mix plays (so "everything back" is true)."""
    for mode, a, b in sections:
        need = ('Drums', 'Bass') if mode == 'FULL' else (STEM[mode],)
        if not all(playing(lv, s, a, b, off) for s in need): return False
    return True


def facts(kicks, hats, bass, beats):
    """What can be said about this stretch, measured: does the kick land on every beat, do the hats sit between the
    kicks, how much of the bass lands with a kick."""
    near = lambda x, ys, tol: bool(len(ys)) and float(np.min(np.abs(np.asarray(ys) - x))) <= tol
    kt, ht, bt = [t for t, _ in kicks], [t for t, _ in hats], [t for t, _ in bass]
    return dict(four=bool(beats) and np.mean([near(b, kt, 0.07) for b in beats]) >= 0.85,
                between=len(ht) >= 6 and np.mean([not near(h, kt, 0.1) for h in ht]) >= 0.7,
                with_kick=float(np.mean([near(b, kt, 0.07) for b in bt])) if bt else 0.0)


def lines_for(f, parts):
    """The captions, two rows each (white, then the part's colour), by what was measured. Since 2026-12-16 each caption is
    one spoken sentence over two rows, said to the viewer about what the part does to a room (the reference's voice; the
    first set, two clipped fragments a caption, read as machine-written). The label over the picture names the part, so
    the lines never announce it."""
    L = {}
    L['DRUMS'] = [('The kick lands on every beat', 'so the whole room steps together.') if f['four'] else ('Kick, then snare, over and over.', 'That is what your head is on.'),
                  ('The hats fill in the gaps', 'so you never stop moving.') if f['between'] else ('Only the drums are playing', 'and the room is still going.')]
    L['BASS'] = [('Here is the bass', 'with nothing on top of it.'),
                 ('It hits with the kick.', 'That is the thump in your chest.') if f['with_kick'] >= 0.6 else ('It moves around the kick', 'and the whole room leans with it.') if f['four'] else ('That low end is the reason', 'this groove feels heavy.')]
    L['VOCALS'] = [('Now just the voice', 'with the band taken away.')]
    L['FULL'] = [('Put it all back together', 'and look what the room does.'), ('Same song you started with.', 'Now you know what moves you.')]
    return L


def overtones(y):
    """What a phone can play of a bass. Measured on Talk (2026-12-16, after "fix the bass part"): the separated bass is
    right (htdemucs_ft is the best bass model we can run, and the stems add back up to the master) but 70% of its energy
    is under 160 Hz and 92% under 320 Hz, its strongest notes at 40 and 82 Hz. A phone speaker gives almost nothing
    there, so the bass alone sounded like the song had dropped out. The overtones a real bass has above that went to the
    `Other` stem with the guitars and cannot be had back. So they are made again from the stem itself: its low end (under
    180 Hz) through a soft curve (odd and even harmonics), kept between 160 Hz and 1.2 kHz, at OVER of the low end's
    energy. Nothing from any other part goes in."""
    from scipy import signal as sg
    low = sg.sosfiltfilt(sg.butter(4, 180, btype='low', fs=SR, output='sos'), y, axis=0)
    x = low / (np.percentile(np.abs(low), 99.5) + 1e-9); t = np.tanh(2.5 * x)
    h = sg.sosfiltfilt(sg.butter(4, [160, 1200], btype='band', fs=SR, output='sos'), t + 0.6 * np.abs(t), axis=0)
    return (h * math.sqrt(OVER * float(np.mean(low ** 2)) / (float(np.mean(h ** 2)) + 1e-12))).astype(np.float32)


def stretch(bt, lv, off, t0, order):
    """(first beat index, plan, start s, end s) of the breakdown nearest t0 (at or after it first) in which every part is
    playing where it is heard alone, starting on a downbeat; with the voice if it fits, without if not. None: nowhere."""
    bar = float(np.median(np.diff(bt))) * 4
    near = lambda sec, lo, hi: int(min(hi, max(lo, round(sec / bar))))
    bars = dict(DRUMS=near(5.9, 2, 4), BASS=near(5.9, 2, 4), VOCALS=near(3.9, 2, 3))
    plan = [('FULL', near(2.2, 1, 2))] + [(m.upper(), bars[m.upper()]) for m in order.split('-')] + [('FULL', near(5.9, 2, 4))]
    def lay(k, p):
        out, kb = [], k
        for mode, nb in p: out.append((mode, bt[kb], bt[kb + 4 * nb])); kb += 4 * nb
        return out
    for k in sorted(range(0, len(bt) - 4, 4), key=lambda k: (bt[k] < t0 - 0.05, abs(bt[k] - t0))):
        for with_voice in (True, False):
            p = [x for x in plan if with_voice or x[0] != 'VOCALS']; nb = sum(n for _m, n in p)
            if k + 4 * nb >= len(bt): continue
            if fits(lv, lay(k, p), off): return (k, p, bt[k], bt[k + 4 * nb])
    return None


def fits_take(lv, secs, off=0.0):
    """Whether a take can be cut on these sections [(spec, t0, t1)]: every stem in the sound is playing there, and where the
    whole master is heard the drums and the bass are both in (as `fits`)."""
    for sp, a, b in secs:
        need = ('Drums', 'Bass') if set(sp['heard']) == set(T.ALL) else sp.get('need', sp['heard'])
        if not all(playing(lv, s, a, b, off) for s in need): return False
    return True


def stretch_take(bt, lv, off, t0, variants):
    """(first beat index, sections, start s, end s) of the first variant of a take that fits, nearest t0 (at or after it
    first), starting on a downbeat. None: nowhere."""
    for k in sorted(range(0, len(bt) - 4, 4), key=lambda k: (bt[k] < t0 - 0.05, abs(bt[k] - t0))):
        for v in variants:
            nb = sum(sp['n'] for sp in v)
            if k + 4 * nb >= len(bt): continue
            lay, kb = [], k
            for sp in v: lay.append((sp, bt[kb], bt[kb + 4 * sp['n']])); kb += 4 * sp['n']
            if fits_take(lv, lay, off): return (k, v, bt[k], bt[k + 4 * nb])
    return None


def usable(song_dir):
    """Can this song be broken down at all, whichever order the dice give? studio/nightly.py asks before it offers the
    song: on 2026-12-16 it offered Notta Problem, the renderer said no (exit 3) and the band's page got no breakdown."""
    song = json.load(open(os.path.join(song_dir, 'song.json'))); bt = [float(x) for x in song.get('beat_times') or []]
    if len(bt) < 16: return False
    lv = levels(song_dir); off = float(song.get('stems_start_sec') or 0.0)
    return all(stretch(bt, lv, off, 0.0, order) is not None for order in ORDERS)


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        import soundfile as sf
        self.song_dir = song_dir; self.slug = os.path.basename(os.path.normpath(song_dir)); self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json'))); self.song = song
        self.ask = K.pick('ask', sorted(ASKS), r); self.accents = ACCENTS[K.pick('accent', sorted(ACCENTS), r)]
        can3d = importlib.util.find_spec('bpy') is not None                    # no Blender on this host: the line-art stage only
        self.look = K.pick('look', LOOKS if can3d else LOOKS2D, r)
        self.order = K.pick('order', ORDERS, r, weights=[3, 2, 1, 1])
        self.take = K.pick('mode', T.MODES, r)                                  # what is done to the sound (breakdown_takes.py); equal odds, the learner judges them
        lv = levels(song_dir); off = float(song.get('stems_start_sec') or 0.0)
        bt = [float(x) for x in song.get('beat_times') or []]
        if len(bt) < 16: print('not rendered: no measured beats'); sys.exit(3)
        self.bar = float(np.median(np.diff(bt))) * 4; self.spec = None
        if self.take != 'breakdown':
            variants = T.takes(self.take, self.order, self.bar, random.Random(seed + 11), have_other=True)
            got = stretch_take(bt, lv, off, t0, variants)
            if got:
                k0, self.spec, self.t0, self.t1 = got; pick = (k0, [('G%d' % j, sp['n']) for j, sp in enumerate(self.spec)], self.t0, self.t1)
            else:
                print('mode %s: no stretch where its parts all play; a breakdown instead' % self.take); self.take = 'breakdown'; K.CHOSEN['mode'] = 'breakdown'
        if self.take == 'room': K.drop('look')                                  # the room take has its own pictures, one a place
        if self.take == 'breakdown': pick = stretch(bt, lv, off, t0, self.order)
        if not pick:
            print('not rendered: nowhere in %s are the drums and the bass both playing for a whole breakdown (each judged against its own loud level)' % self.slug); sys.exit(3)
        k0, self.plan, self.t0, self.t1 = pick; self.n = int(round((self.t1 - self.t0) * FPS)) // HOLD * HOLD
        # the sound this video is made of: full-quality stems of exactly this stretch (studio/hifi.py); without them, no video
        self.hd = hifi.ensure(self.slug, self.t0, self.t1)
        if not self.hd: print('not rendered: no full-quality stems for %s %.1f-%.1f s (this style never solos the 22 kHz ones)' % (self.slug, self.t0, self.t1)); sys.exit(3)
        self.h0 = float(json.load(open(os.path.join(self.hd, 'meta.json'))).get('start', 0.0))
        fr = lambda sec: int(round((sec - self.t0) * FPS))
        self.sections = []; kb = k0                                             # (mode, first frame, end frame)
        for mode, nb in self.plan:
            self.sections.append((mode, fr(bt[kb]), fr(bt[kb + 4 * nb]))); kb += 4 * nb
        self.sections[-1] = (self.sections[-1][0], self.sections[-1][1], self.n)
        self.parts = [m for m, _a, _b in self.sections if m != 'FULL']
        if self.spec: self.parts = list(dict.fromkeys(T.NAME[sp['lead']] for sp in self.spec if sp['lead']))
        self.beats = [fr(x) for x in bt if self.t0 - 0.01 <= x < self.t1]
        # the hits: from the Ableton project where the song has one (exact, and checked as heard), else from the full-quality stems
        dur = self.t1 - self.t0; P = audio.project(self.slug, self.t0, self.t1); self.source = 'project' if P and len(P['kick']) >= 4 else 'stems'
        hs = lambda name: self.read(name).mean(1)
        if self.source == 'project':
            kicks, snares, hats, bass = P['kick'], P['snare'], P['hats'], P['bass']
        else:
            d = hs('Drums'); t, st = audio.onsets(d, SR, min_gap=0.08, sens=0.5); kinds = audio.drum_kinds(d, SR, t)
            sel = lambda kind: [(float(a), float(min(1, s))) for a, s, kd in zip(t, st, kinds) if kd == kind and a < dur]
            kicks, snares, hats = sel('kick'), sel('snare'), sel('hat'); bass = []
        if len(bass) < 4:
            b = hs('Bass'); t, st = audio.onsets(b, SR, min_gap=0.15, sens=0.5); bass = [(float(a), float(min(1, s))) for a, s in zip(t, st) if a < dur]
        self.hits = dict(kick=kicks, snare=snares, hats=hats, bass=bass)
        self.kick_frames = sorted(int(round(t * FPS)) for t, _s in kicks)
        self.facts = facts(kicks, hats, bass, [(x - self.t0) for x in bt if self.t0 - 0.01 <= x < self.t1])
        self.lines = lines_for(self.facts, self.parts)
        env = lambda hs_, d: self._env([(t, s) for t, s in hs_], d)
        self.e_kick = env(kicks, 4.5); self.e_drum = env(snares + hats, 3.5); self.e_bass = env(bass, 7.0)
        v = hs('Vocals'); hop = SR // FPS
        rms = np.array([np.sqrt(np.mean(v[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(self.n)]); rms = rms / (np.percentile(rms, 95) + 1e-9)
        self.e_voice = np.clip(np.convolve(np.clip(rms, 0, 1.2), np.ones(3) / 3, 'same'), 0, 1)
        o = hs('Other'); rms = np.array([np.sqrt(np.mean(o[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(self.n)]); rms = rms / (np.percentile(rms, 95) + 1e-9)
        self.e_other = np.clip(np.convolve(np.clip(rms, 0, 1.2), np.ones(5) / 5, 'same'), 0, 1)
        self.beat_f = np.array([(x - self.t0) * FPS for x in bt], np.float64)     # every beat of the song, in frames from the start
        self.drum_frames = sorted(int(round(t * FPS)) for t, _s in kicks + snares + hats); self.bass_frames = sorted(int(round(t * FPS)) for t, _s in bass)
        # the sway: the crowd leans one way on a bass note and the other on the next
        sw = np.zeros(self.n, np.float32); side = 1.0; last = 0
        for t, s in sorted(bass):
            f = int(round(t * FPS))
            if f - last >= 5 and 0 <= f < self.n: sw[last:f] = side; side = -side; last = f
        sw[last:] = side; self.sway = np.convolve(sw, np.hanning(9) / np.hanning(9).sum(), 'same')
        self.title = song.get('title', self.slug); self.artist = song.get('artist', 'Close Quarters')
        self.caption = {'breakdown': '%s, one part at a time.', 'build': '%s, built up one part at a time.', 'strip': '%s, taken down to one part.',
                        'filter': '%s through a filter, low to high.', 'room': '%s in five rooms.', 'solo': '%s, one part first.',
                        'swap': '%s, the voice over each part.'}[self.take] % self.title
        self.cols = dict(self.accents); self.room_of = {}
        fig = os.path.join(REPO, 'fonts', 'Figtree.ttf'); mono = os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf')
        def font(size, weight):
            f = ImageFont.truetype(fig, size)
            try: f.set_variation_by_axes([weight])
            except Exception: pass
            return f
        self.f_title = font(92, 900); self.f_small = font(24, 700); self.f_mode = font(31, 800); self.f_cap = font(52, 700)
        self.stage = stage2d.Stage(seed, ImageFont.truetype(mono, 9)); self._caps = {}; self._head = {}
        self._tmp = None; self._last = (None, None); self._sheet = None; self._bars = None; self._over = {}; self.font = font

    # ---- sound
    def read(self, name, a=None, b=None):
        import soundfile as sf
        a = self.t0 if a is None else a; b = self.t1 if b is None else b
        y, sr = sf.read(os.path.join(self.hd, name + '.flac'), start=int(round((a - self.h0) * SR)), stop=int(round((b - self.h0) * SR)), always_2d=True)
        assert sr == SR, 'full-quality stems must be 44.1 kHz'
        return y.astype(np.float32)

    def _env(self, hits, decay):
        e = np.zeros(self.n, np.float32)
        for t, s in hits:
            f = int(round(t * FPS))
            if 0 <= f < self.n:
                k = np.arange(f, min(self.n, f + int(decay * 5))); e[k] = np.maximum(e[k], (0.55 + 0.45 * min(1.0, s)) * np.exp(-(k - f) / decay))
        return e

    def sound(self, out):
        if self.spec: return self.sound_take(out)
        return self.sound_breakdown(out)

    def sound_take(self, out):
        """The sound of a take (breakdown_takes.py): per section, the master, or the sum of the full-quality stems heard
        (lifted towards the full mix as in the breakdown), through the section's filter or room; 12 ms ramps on the bar lines."""
        import soundfile as sf
        m, sr = sf.read(os.path.join(self.song_dir, 'master.ogg'), start=int(round(self.t0 * SR)), stop=int(round(self.t1 * SR)), always_2d=True)
        assert sr == SR; m = m.astype(np.float32)
        if m.shape[1] == 1: m = np.repeat(m, 2, 1)
        n = len(m); mix = np.zeros_like(m); full = float(np.sqrt(np.mean(m ** 2)) + 1e-9); ramp = int(0.012 * SR); self.gains = {}
        stems = {}
        for k, (key, fa, fb) in enumerate(self.sections):
            sp = self.spec[k]; a, b = int(fa / FPS * SR), min(n, int(fb / FPS * SR))
            if set(sp['heard']) == set(T.ALL): src = m[a:b].copy()
            else:
                for st_ in sp['heard']:
                    if st_ not in stems: stems[st_] = self.read(st_)
                y = sum(stems[st_][a:b] for st_ in sp['heard'])
                if 'Bass' in sp['heard'] and 'Drums' not in sp['heard']: y = y + overtones(stems['Bass'][a:b])
                lvl = float(np.sqrt(np.mean(y ** 2)) + 1e-9)
                g = min(10 ** (LIFT / 20), full * 10 ** (-3 / 20) / lvl, 10 ** (4 / 20) * 0.89 / (float(np.abs(y).max()) + 1e-9)); self.gains[key] = 20 * math.log10(g); src = y * g
            fx = sp.get('fx')
            if fx and fx[0] in ('lp', 'hp'): src = T.sweep(src, fx).astype(np.float32)
            if fx and fx[0] == 'room': src = T.room(src, fx[1], full)
            T_ = 0.62; over = np.abs(src) > T_
            if over.any(): src = np.where(over, np.sign(src) * (T_ + (0.89 - T_) * np.tanh((np.abs(src) - T_) / (0.89 - T_))), src).astype(np.float32)
            src = src[:b - a].copy(); kk = min(ramp, len(src) // 2)
            src[:kk] *= np.linspace(0, 1, kk)[:, None]; src[-kk:] *= np.linspace(1, 0, kk)[:, None]
            mix[a:a + len(src)] += src
        end = int(0.25 * SR); mix[-end:] *= np.linspace(1, 0, end)[:, None] ** 0.7
        if out: sf.write(out, np.clip(mix, -1, 1), SR, subtype='PCM_16')
        return mix

    def sound_breakdown(self, out):
        """The clip's sound: the master where everything plays, one full-quality stem where a part is alone, lifted towards
        the full mix's level (at most LIFT dB, never past -1 dBFS), 12 ms ramps on the bar lines."""
        import soundfile as sf
        m, sr = sf.read(os.path.join(self.song_dir, 'master.ogg'), start=int(round(self.t0 * SR)), stop=int(round(self.t1 * SR)), always_2d=True)
        assert sr == SR; m = m.astype(np.float32); n = len(m); mix = np.zeros_like(m)
        if m.shape[1] == 1: m = np.repeat(m, 2, 1); mix = np.zeros_like(m)
        full = float(np.sqrt(np.mean(m ** 2)) + 1e-9); ramp = int(0.012 * SR); self.gains = {}
        for mode, fa, fb in self.sections:
            a, b = int(fa / FPS * SR), min(n, int(fb / FPS * SR))
            if mode == 'FULL': src = m[a:b]
            else:
                y = self.read(STEM[mode])[a:b]
                if mode == 'BASS': y = y + overtones(y)
                lvl = float(np.sqrt(np.mean(y ** 2)) + 1e-9)
                # up towards the full mix, and past its own rare peaks by at most 4 dB: those are rounded off (a bass alone has
                # peaks 16 dB over its level on Talk; held to them it sat 6 dB under the song and sounded like a drop-out)
                g = min(10 ** (LIFT / 20), full * 10 ** (-3 / 20) / lvl, 10 ** (4 / 20) * 0.89 / (float(np.abs(y).max()) + 1e-9)); self.gains[mode] = 20 * math.log10(g); src = y * g
                T = 0.62; over = np.abs(src) > T
                if over.any(): src = np.where(over, np.sign(src) * (T + (0.89 - T) * np.tanh((np.abs(src) - T) / (0.89 - T))), src).astype(np.float32)
            src = src[:b - a].copy(); k = min(ramp, len(src) // 2)
            src[:k] *= np.linspace(0, 1, k)[:, None]; src[-k:] *= np.linspace(1, 0, k)[:, None]
            mix[a:a + len(src)] += src
        end = int(0.25 * SR); mix[-end:] *= np.linspace(1, 0, end)[:, None] ** 0.7
        if out: sf.write(out, np.clip(mix, -1, 1), SR, subtype='PCM_16')
        return mix

    def spectrum(self):
        """(frames, BARS) 0..1: the sound of the clip as it will be heard, in BARS bands from 40 Hz to 12 kHz, each against its
        own loud level in this clip: quick up, slow down. In a solo only that part's bands move."""
        if self._bars is not None: return self._bars
        mono = self.sound(None).mean(1); nfft = 4096; win = np.hanning(nfft); freqs = np.fft.rfftfreq(nfft, 1 / SR); edges = np.geomspace(40, 12000, BARS + 1)
        idx = [np.where((freqs >= edges[k]) & (freqs < edges[k + 1]))[0] for k in range(BARS)]; pad = np.concatenate([np.zeros(nfft), mono, np.zeros(nfft)])
        E = np.zeros((self.n, BARS), np.float32)
        for i in range(self.n):
            c = int((i + 0.5) / FPS * SR) + nfft; P = np.abs(np.fft.rfft(pad[c - nfft // 2:c + nfft // 2] * win)) ** 2
            E[i] = [10 * math.log10(float(P[ix].mean()) + 1e-12) for ix in idx]
        v = np.clip((E - (np.percentile(E, 95, axis=0) - 26)) / 26, 0, 1)
        for i in range(1, self.n): v[i] = np.maximum(v[i], v[i - 1] * 0.86)
        self._bars = v
        return v

    # ---- picture
    def mode_at(self, i):
        for k, (mode, a, b) in enumerate(self.sections):
            if a <= i < b: return k, mode, a, b
        return len(self.sections) - 1, *self.sections[-1]

    def cam_at(self, i):
        """Wide for the full mix, in on the player whose part is alone; half a second to get there, eased."""
        k, mode, a, b = self.mode_at(i)
        tgt = lambda md: (1.0, 180.0) if md == 'FULL' else (1.25, stage2d.SPOTS[md])
        z1, x1 = tgt(mode); z0, x0 = tgt(self.sections[k - 1][0]) if k else (1.06, 180.0)
        u = min(1.0, (i - a) / (0.55 * FPS)); u = u * u * (3 - 2 * u)
        z = z0 + (z1 - z0) * u; x = x0 + (x1 - x0) * u
        if mode == 'FULL': z += 0.012 * float(self.e_kick[i]) * (1 if k else 0) + (0.03 * (1 - (i - a) / max(1, b - a)) if k == 0 else 0.0)
        return (z, x, stage2d.H - (stage2d.H / 2) / z)

    def state(self, i):
        k, mode, a, b = self.mode_at(i); u = (i - a) / max(1, b - a); t = i / FPS
        kick, drum, bass, voice = (float(e[i]) for e in (self.e_kick, self.e_drum, self.e_bass, self.e_voice))
        if mode == 'DRUMS': return dict(accent=self.accents['DRUMS'], bob=1.4 * kick, drum=drum, kick=kick, tag=('DRUMS', min(1.0, max(0.0, (i - a) / FPS - 0.45) / 0.4)))
        if mode == 'BASS': return dict(accent=self.accents['BASS'], sway=float(self.sway[i]), bass=bass, beams=0.25 + 0.75 * bass, fan=0.4 * t, tag=('BASS', min(1.0, max(0.0, (i - a) / FPS - 0.45) / 0.4)))
        if mode == 'VOCALS': return dict(accent=self.accents['VOCALS'], voice=voice, up=0.22 * u, bob=0.5 * voice, sway=1.2 * (voice - 0.4), tag=('VOCALS', min(1.0, max(0.0, (i - a) / FPS - 0.45) / 0.4)))
        if k == 0: return dict(accent=WHITE, bob=0.9 * kick, drum=drum, kick=kick, bass=bass, voice=voice, beams=0.2, fan=0.3 * t)
        rise = min(1.0, (i - a) / (0.8 * FPS))
        return dict(accent=WHITE, jump=kick, bob=0.6 * drum, up=0.62 * rise, sway=0.5 * float(self.sway[i]), drum=drum, kick=kick, bass=bass, voice=voice, beams=0.45 + 0.55 * max(kick, bass), fan=1.6 * t)

    def caption_at(self, i):
        k, mode, a, b = self.mode_at(i)
        if k == 0: return tuple(ASKS[self.ask].split('\n')), WHITE
        rows = self.lines[mode]; j = min(len(rows) - 1, int((i - a) / max(1, b - a) * len(rows)))
        return rows[j], (self.accents[mode] if mode != 'FULL' else WHITE)

    def head(self, mode):
        """The page's fixed part for a mode: the band's name, the title, a rule, the mode's label."""
        if mode in self._head: return self._head[mode]
        im = Image.new('RGB', (W, H), PAGE); d = ImageDraw.Draw(im); x = MARGIN
        for ch in self.artist.upper():                                          # the name, small and spaced out
            d.text((x, 150), ch, font=self.f_small, fill=(132, 140, 168)); x += d.textlength(ch, font=self.f_small) + 9
        title = self.title.upper(); f = self.font(124, 900)                    # as wide as the page allows: a short title is big
        while d.textlength(title, font=f) > W - 2 * MARGIN and f.size > 50: f = self.font(f.size - 4, 900)
        d.text((MARGIN - 4, 294), title, font=f, fill=WHITE, anchor='ls')
        d.line((MARGIN, 318, W - MARGIN, 318), fill=(44, 48, 66), width=2)
        col = WHITE if mode == 'FULL' else self.accents[mode]; label = 'FULL MIX' if mode == 'FULL' else mode
        d.ellipse((MARGIN + 2, 354, MARGIN + 14, 366), fill=col); d.text((MARGIN + 30, 341), label, font=self.f_mode, fill=col)
        d.line((MARGIN, 1512, W - MARGIN - 120, 1512), fill=(40, 44, 60), width=3)
        self._head[mode] = im
        return im

    # ---- the gig look: the same states, sent to Blender
    def plan3d(self, frames):
        out = []; bars = self.spectrum()
        for i in frames:
            k, mode, a, b = self.mode_at(i); st = self.state(i); z, x, _y = self.cam_at(i)
            last = [f for f in self.kick_frames if f <= i]; hop = [-1.0, 0.0]
            if last and mode in ('DRUMS', 'FULL'):
                u = (i - last[-1]) / (0.3 * FPS)
                if u <= 1.15: hop = [u, 1.0 if (mode == 'DRUMS' or k) else 0.45]
            light = {'DRUMS': st.get('kick', 0.0), 'BASS': st.get('bass', 0.0), 'VOCALS': 0.25 + 0.6 * st.get('voice', 0.0)}.get(mode, 0.18 + 0.4 * st.get('kick', 0.0))
            acc = st['accent']
            if mode == 'FULL' and k:                                            # everything back: the room goes through every part's colour, one a kick
                acc = self.accents[self.parts[len(last) % len(self.parts)]]; light = 0.35 + 0.65 * st.get('kick', 0.0)
            px = 0.0 if mode == 'FULL' else STAND[mode]; px0 = 0.0 if (k == 0 or self.sections[k - 1][0] == 'FULL') else STAND[self.sections[k - 1][0]]
            u = min(1.0, (i - a) / (0.55 * FPS)); u = u * u * (3 - 2 * u)
            out.append(dict(i=i, accent=[c / 255.0 for c in acc], light=float(min(1.0, light)), hop=hop, sway=float(st.get('sway', 0.0)), up=float(st.get('up', 0.0)),
                            bass=float(st.get('bass', 0.0)), drum=float(max(st.get('drum', 0.0), st.get('kick', 0.0))), voice=float(st.get('voice', 0.0)),
                            cam=[px0 + (px - px0) * u + 0.05 * math.sin(i / 37.0),                 # a slow drift, and a push in through each part
                                 float(min(1.0, max(0.0, (z - 1.0) / 0.25))) + (0.24 * (i - a) / max(1, b - a) if mode != 'FULL' else 0.10 * st.get('kick', 0.0) if k else 0.0)],
                            bars=[float(x) for x in bars[i]], confetti=float((i - a) / FPS) if (mode == 'FULL' and k) else -1.0))
        return dict(w=LW, h=LH, seed=self.seed, samples=int(os.environ.get('CQ_GIG_SAMPLES', '8')), crowd=[list(c) for c in CROWD], frames=out)

    def blender(self, frames):
        self._tmp = tempfile.mkdtemp(prefix='gig_'); json.dump(self.plan3d(frames), open(os.path.join(self._tmp, 'plan.json'), 'w'))
        log = open(os.path.join(self._tmp, 'blender.log'), 'w')
        p = subprocess.run([sys.executable, os.path.join(HERE, 'planet', 'gig.py'), os.path.join(self._tmp, 'plan.json'), self._tmp], stdout=log, stderr=subprocess.STDOUT)
        if p.returncode: print(open(os.path.join(self._tmp, 'blender.log')).read()[-1500:]); sys.exit('breakdown: Blender failed')

    def frame3d(self, i):
        """The 3D show for the page's panel (1080 x 810): the picture Blender drew, scaled up, its lights blooming. The words
        are the page's (since 2026-12-16; until then they were set over a full-height picture in big condensed capitals,
        which Dylan turned down: "the text is still very AI")."""
        import cv2
        j = i if self._sheet is not None else i // HOLD * HOLD
        if self._last[0] != j:
            rgb = np.ascontiguousarray(cv2.imread(os.path.join(self._tmp, 'f%05d.png' % j))[..., ::-1])
            big = cv2.resize(rgb, (SW * PX, SH * PX), interpolation=cv2.INTER_CUBIC)
            glow = cv2.GaussianBlur(cv2.resize(cv2.subtract(rgb, np.full_like(rgb, 150)), (SW * PX // 4, SH * PX // 4), interpolation=cv2.INTER_AREA), (0, 0), 7)
            self._last = (j, cv2.addWeighted(big, 1.0, cv2.resize(glow, (SW * PX, SH * PX)), 0.8, 0))
        return self._last[1]

    def frame(self, i):
        if self.spec: return self.frame_take(i)
        k, mode, a, b = self.mode_at(i)
        im = self.head(mode).copy(); d = ImageDraw.Draw(im)
        if self.look == 'gig': im.paste(Image.fromarray(self.frame3d(i)), (0, SCENE_Y))
        else:
            sc = self.stage.draw(self.cam_at(i), i / FPS, self.state(i))
            im.paste(Image.fromarray(sc).resize((SW * PX, SH * PX), Image.NEAREST), (0, SCENE_Y))
        (row1, row2), col = self.caption_at(i); y = SCENE_Y + SH * PX + 62
        d.text((W / 2, y), row1, font=self.f_cap, fill=WHITE, anchor='ma'); d.text((W / 2, y + 68), row2, font=self.f_cap, fill=col, anchor='ma')
        x1 = MARGIN + (W - 2 * MARGIN - 120) * (i + 1) / self.n
        d.line((MARGIN, 1512, x1, 1512), fill=col, width=3)
        return np.asarray(im)

    # ---- the takes (breakdown_takes.py): the same page, the picture following what is in the sound
    def heard_at(self, i):
        k, _key, a, b = self.mode_at(i); sp = self.spec[k]
        hd = set(sp['heard'])
        if (sp.get('fx') or ('',))[0] == 'room' and sp['fx'][1] == 'wall': hd = {'Drums', 'Bass'}      # through a wall: only the low end gets through
        return k, sp, hd, a, b

    def beat_at(self, i):
        return float(np.interp(i, self.beat_f, np.arange(len(self.beat_f)))) - float(np.interp(0, self.beat_f, np.arange(len(self.beat_f))))

    def state_take(self, i):
        """What the picture shows at frame i: only the parts in the sound move, light up or are named."""
        k, sp, hd, a, b = self.heard_at(i); t = i / FPS; u = (i - a) / max(1, b - a)
        kick = float(self.e_kick[i]) if 'Drums' in hd else 0.0; drum = float(self.e_drum[i]) if 'Drums' in hd else 0.0
        bass = float(self.e_bass[i]) if 'Bass' in hd else 0.0; voice = float(self.e_voice[i]) if 'Vocals' in hd else 0.0
        rest = float(self.e_other[i]) if 'Other' in hd else 0.0; lead = sp['lead']
        acc = self.cols[T.NAME[lead]] if lead else WHITE
        if (sp.get('fx') or ('',))[0] == 'room': acc = self.label_take(i)[1]
        finale = k == len(self.spec) - 1 and k > 0 and set(sp['heard']) == set(T.ALL) and not sp.get('fx')
        st = dict(accent=acc, heard={T.NAME[x] for x in hd}, cols=self.cols, kick=kick, drum=drum, bass=bass, voice=voice, rest=rest,
                  sway=float(self.sway[i]) if 'Bass' in hd else 0.0, beat=self.beat_at(i), bars=[float(x) for x in self.spectrum()[i]],
                  title=self.title, prog=i / max(1, self.n - 1), phone=1.0 if sp.get('scene') == 'phone' else 0.0, finale=finale)
        st.update(bob=0.9 * kick + 0.5 * voice * (not kick), up=(0.62 * min(1.0, (i - a) / (0.8 * FPS)) if finale else 0.22 * u * voice), jump=kick if finale else 0.0,
                  beams=(0.45 + 0.55 * max(kick, bass)) if finale else 0.2 + 0.5 * max(bass, rest), fan=(1.6 if finale else 0.4) * t)
        if finale and self.parts:
            last = [f for f in self.kick_frames if f <= i]; st['accent'] = self.cols[self.parts[len(last) % len(self.parts)]]
        single = [x for x in sp['heard'] if x != 'Other'] if len(sp['heard']) <= 2 else []
        if lead and T.NAME[lead] in stage2d.TAGS and lead in sp['heard'] and set(sp['heard']) != set(T.ALL):
            st['tag'] = (T.NAME[lead], min(1.0, max(0.0, (i - a) / FPS - 0.45) / 0.4))
        return st

    def cam_take(self, i):
        """The stage's camera in a take: in on a part heard on its own, wide otherwise; half a second to get there."""
        def tgt(sp):
            solo = [x for x in sp['heard'] if x != 'Other']
            return (1.25, stage2d.SPOTS[T.NAME[solo[0]]]) if len(sp['heard']) == 1 and solo else (1.0, 180.0)
        k, sp, _hd, a, b = self.heard_at(i); z1, x1 = tgt(sp); z0, x0 = tgt(self.spec[k - 1]) if k else (1.06, 180.0)
        u = min(1.0, (i - a) / (0.55 * FPS)); u = u * u * (3 - 2 * u); z = z0 + (z1 - z0) * u; x = x0 + (x1 - x0) * u
        if k == 0 and z1 == 1.0: z += 0.03 * (1 - (i - a) / max(1, b - a))
        return (z, x, stage2d.H - (stage2d.H / 2) / z)

    def caption_take(self, i):
        k, sp, _hd, a, b = self.heard_at(i); col = self.label_take(i)[1]
        hold = int(2.6 * FPS)
        if k == 0 and (i - a < hold or not sp['lines']):
            return tuple(T.ask(self.take, self.ask, self.spec[0]['lead'] or self.order.split('-')[0].capitalize()).split('\n')), WHITE
        a2 = a + hold if k == 0 else a; rows = sp['lines']; j = min(len(rows) - 1, int((i - a2) / max(1, b - a2) * len(rows)))
        return rows[j], col

    def label_take(self, i):
        k, sp, _hd, a, b = self.heard_at(i); fx = sp.get('fx'); col = self.cols[T.NAME[sp['lead']]] if sp['lead'] else WHITE
        if fx and fx[0] in ('lp', 'hp'): return '%s  %s' % (sp['label'], T.hz(T.cutoff(fx, (i - a) / max(1, b - a)))), col
        if fx and fx[0] == 'room': col = [self.cols['VOCALS'], self.cols['BASS'], self.cols['DRUMS'], self.cols['REST']][[r[1] for r in T.ROOMS].index(fx[1])]
        return sp['label'], col

    def head_base(self):
        """The page without its mode label: the band's name, the title, the rule, the progress line's track."""
        if 'base' in self._head: return self._head['base']
        im = self.head('FULL').copy(); d = ImageDraw.Draw(im); d.rectangle((MARGIN, 336, W - MARGIN, 372), fill=PAGE)
        self._head['base'] = im
        return im

    def scene_of(self, i):
        k, sp, _hd, _a, _b = self.heard_at(i)
        return sp.get('scene') or self.look

    def panel(self, i):
        """The picture for the page's panel (1080 x 810) at frame i, as an array."""
        import cv2
        scene = self.scene_of(i); st = self.state_take(i)
        if scene == 'gig': pic = self.frame3d(i)
        elif scene in JAM: pic = self.frame_jam(i)
        elif scene == 'stage':
            pic = np.asarray(Image.fromarray(self.stage.draw(self.cam_take(i), i / FPS, st)).resize((SW * PX, SH * PX), Image.NEAREST))
        else:
            if scene not in self.room_of: self.room_of[scene] = rooms2d.Room(scene, self.seed, self.stage.font)
            pic = np.asarray(Image.fromarray(self.room_of[scene].draw(i / FPS, st)).resize((SW * PX, SH * PX), Image.NEAREST))
        k, sp, _hd, a, b = self.heard_at(i); fx = sp.get('fx')
        if fx and fx[0] in ('lp', 'hp'):                                        # the picture goes through the same filter as the sound
            u = (i - a) / max(1, b - a); f = T.cutoff(fx, u); x = pic.astype(np.float32)
            if fx[0] == 'lp':
                sig = 16.0 * max(0.0, 1.0 - math.log(f / fx[1]) / math.log(fx[2] / fx[1])) ** 1.2
                if sig > 0.3: x = cv2.GaussianBlur(x, (0, 0), sig) * (0.55 + 0.45 * (1 - sig / 16.0))
            else:
                w = math.log(f / fx[1]) / math.log(fx[2] / fx[1])
                edge = np.abs(x - cv2.GaussianBlur(x, (0, 0), 3.0)) * 2.6
                x = x * (1 - 0.85 * w) + edge * (0.25 + 0.75 * w)
            pic = np.clip(x, 0, 255).astype(np.uint8)
        return pic

    def plan3d_take(self, frames):
        """The gig look's frames (studio/planet/gig.py) for a take: who plays, the light and the camera follow the sound."""
        out = []; bars = self.spectrum()
        for i in frames:
            k, sp, hd, a, b = self.heard_at(i); st = self.state_take(i)
            last = [f for f in self.kick_frames if f <= i]; hop = [-1.0, 0.0]
            if last and 'Drums' in hd:
                u = (i - last[-1]) / (0.3 * FPS)
                if u <= 1.15: hop = [u, 1.0 if (st['finale'] or hd == {'Drums'}) else 0.45]
            light = min(1.0, 0.18 + 0.4 * st['kick'] + 0.4 * st['bass'] + 0.3 * st['voice'] + (0.3 if st['finale'] else 0.0))
            solo = [x for x in sp['heard'] if x != 'Other']; px = STAND[T.NAME[solo[0]]] if len(sp['heard']) == 1 and solo else 0.0
            out.append(dict(i=i, accent=[c / 255.0 for c in st['accent']], light=float(light), hop=hop, sway=float(st['sway']), up=float(st['up']),
                            bass=st['bass'], drum=float(max(st['drum'], st['kick'])), voice=st['voice'],
                            cam=[px + 0.05 * math.sin(i / 37.0), (0.9 if px else 0.0) + 0.2 * (i - a) / max(1, b - a)],
                            bars=[float(x) for x in bars[i]], confetti=float((i - a) / FPS) if st['finale'] else -1.0))
        return dict(w=LW, h=LH, seed=self.seed, samples=int(os.environ.get('CQ_GIG_SAMPLES', '8')), crowd=[list(c) for c in CROWD], frames=out)

    def plan_jam(self, frames):
        """The 3D rooms (studio/planet/jam3d.py, batch): the drummer's half lit and playing only while the drums are heard,
        the bassist's only while the bass is; the white one hops on the beat while the voice is heard."""
        out = []; beats = [int(round(f)) for f in self.beat_f if 0 <= f < self.n]
        def since(fs, i):
            p = [f for f in fs if f <= i]
            return (len(p), (i - p[-1]) / (0.3 * FPS) if p else -1.0)
        for i in frames:
            k, sp, hd, a, b = self.heard_at(i); st = self.state_take(i); on = ['Drums' in hd, 'Bass' in hd]
            nl, ul = since(self.drum_frames, i); nr, ur = since(self.bass_frames, i); ne, ue = since(beats, i)
            fl = [max(st['kick'], st['drum']), st['bass']]
            out.append(dict(i=i, on=on, fl=fl, lv=[on[h] * (0.30 + 0.70 * fl[h]) for h in (0, 1)], u=dict(L=min(ul, 2.0) if on[0] else -1.0, R=min(ur, 2.0) if on[1] else -1.0,
                            E=min(ue, 2.0) if 'Vocals' in hd else -1.0), n=dict(L=nl, R=nr, E=ne), conf=float((i - a) / FPS) if st['finale'] else -1.0))
        return dict(scene=self.look, seed=self.seed, w=LW, h=LH, samples=int(os.environ.get('CQ_JAM_SAMPLES', '2')), engine=os.environ.get('CQ_JAM_ENGINE', 'CYCLES'),
                    left=[c / 255.0 for c in self.cols['DRUMS']], right=[c / 255.0 for c in self.cols['BASS']], egg='right', frames=out)

    def jam(self, frames):
        self._tmp = tempfile.mkdtemp(prefix='jam_'); json.dump(self.plan_jam(frames), open(os.path.join(self._tmp, 'plan.json'), 'w'))
        log = open(os.path.join(self._tmp, 'blender.log'), 'w')
        p = subprocess.run([sys.executable, os.path.join(HERE, 'planet', 'jam3d.py'), os.path.join(self._tmp, 'plan.json'), self._tmp], stdout=log, stderr=subprocess.STDOUT)
        if p.returncode: print(open(os.path.join(self._tmp, 'blender.log')).read()[-1500:]); sys.exit('breakdown: Blender failed')

    def frame_jam(self, i):
        import cv2
        j = i if self._sheet is not None else i // HOLD * HOLD
        if self._last[0] != j:
            rgb = np.ascontiguousarray(cv2.imread(os.path.join(self._tmp, 'f%05d.png' % j))[..., ::-1])
            big = cv2.resize(rgb, (SW * PX, SH * PX), interpolation=cv2.INTER_CUBIC)
            glow = cv2.GaussianBlur(cv2.resize(cv2.subtract(rgb, np.full_like(rgb, 165)), (SW * PX // 4, SH * PX // 4), interpolation=cv2.INTER_AREA), (0, 0), 6)
            self._last = (j, cv2.addWeighted(big, 1.0, cv2.resize(glow, (SW * PX, SH * PX)), 0.7, 0))
        return self._last[1]

    def frame_take(self, i):
        im = self.head_base().copy(); d = ImageDraw.Draw(im)
        label, lc = self.label_take(i)
        d.ellipse((MARGIN + 2, 354, MARGIN + 14, 366), fill=lc); d.text((MARGIN + 30, 341), label, font=self.f_mode, fill=lc)
        im.paste(Image.fromarray(self.panel(i)), (0, SCENE_Y))
        (row1, row2), col = self.caption_take(i); y = SCENE_Y + SH * PX + 62
        d.text((W / 2, y), row1, font=self.f_cap, fill=WHITE, anchor='ma'); d.text((W / 2, y + 68), row2, font=self.f_cap, fill=col, anchor='ma')
        x1 = MARGIN + (W - 2 * MARGIN - 120) * (i + 1) / self.n
        d.line((MARGIN, 1512, x1, 1512), fill=lc, width=3)
        return np.asarray(im)

    def threed(self, frames):
        """Send the frames that need Blender to it, once, before drawing."""
        if self.spec:
            look = self.look if self.take != 'room' else None
            if look == 'gig': self._tmp = None; self.blender_take(frames)
            elif look in JAM: self.jam(frames)
        elif self.look == 'gig': self.blender(frames)

    def blender_take(self, frames):
        self._tmp = tempfile.mkdtemp(prefix='gig_'); json.dump(self.plan3d_take(frames), open(os.path.join(self._tmp, 'plan.json'), 'w'))
        log = open(os.path.join(self._tmp, 'blender.log'), 'w')
        p = subprocess.run([sys.executable, os.path.join(HERE, 'planet', 'gig.py'), os.path.join(self._tmp, 'plan.json'), self._tmp], stdout=log, stderr=subprocess.STDOUT)
        if p.returncode: print(open(os.path.join(self._tmp, 'blender.log')).read()[-1500:]); sys.exit('breakdown: Blender failed')

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            self._sheet = fs; self.threed(sorted(set(fs)))
            ims = [Image.fromarray(self.frame(f)).resize((360, 640), Image.LANCZOS) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out)
            if self._tmp: shutil.rmtree(self._tmp, ignore_errors=True)
            print('sheet', out, K.record()['knobs'], self.n, 'frames', '%.1f-%.1f s' % (self.t0, self.t1), self.sections, 'hits from', self.source, {k: len(v) for k, v in self.hits.items()}, self.facts); return
        self.threed(list(range(0, self.n, HOLD)))
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 120 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        if self._tmp: shutil.rmtree(self._tmp, ignore_errors=True)
        wav = out[:-4] + '.wav'; self.sound(wav)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(wav)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['plan'] = dict(caption=self.caption, window=[round(self.t0, 2), round(self.t1, 2)], parts=self.parts, hits=self.source, mode=self.take,
                           sections=[(sp['label'] if sp else m, round(a_ / FPS, 2), round(b_ / FPS, 2)) for (m, a_, b_), sp in zip(self.sections, self.spec or [None] * len(self.sections))], lift_db={k: round(v, 1) for k, v in self.gains.items()})
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'], rec['plan'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 60.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
