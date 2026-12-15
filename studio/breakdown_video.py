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
Two looks (knob `look`), one sound and one script: `stage`, the page above with the show in pixel line art; `sprouts`,
the same show in 3D (studio/planet/gig.py, Cycles: a band and a crowd of sprouts, full frame, hard pixels, the words
drawn sharp over it), which is what Dylan liked about the first stem video ("it just wasn't the right sound").
Knobs (studio/knobs.py): ask (the opening question; the freshness subject), accent (the colour set), look, order (which
part is heard alone first: the table above is `drums-bass-vocals`; the lines follow the order).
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

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
PX = 3; SW, SH = stage2d.W, stage2d.H                      # the scene: 360 x 270, three times up
SCENE_Y = 432; MARGIN = 64
SR = 44100
PAGE = (5, 5, 9)
ACCENTS = {'ember': dict(DRUMS=(255, 186, 92), BASS=(96, 222, 230), VOCALS=(255, 146, 196)),
           'mint':  dict(DRUMS=(132, 232, 196), BASS=(176, 160, 255), VOCALS=(255, 206, 120)),
           'coral': dict(DRUMS=(255, 140, 122), BASS=(120, 190, 255), VOCALS=(214, 240, 140))}
WHITE = (240, 242, 250)
ASKS = {'moving': 'What in this song\nis moving you?', 'apart': 'Take this song apart.\nWhat is doing the work?', 'nod': 'Why does this one\nmake you nod?'}
STEM = {'DRUMS': 'Drums', 'BASS': 'Bass', 'VOCALS': 'Vocals'}
LOUD_OWN, LOUD_SEC, SHARE, LOUD_SONG = 5.0, 9.0, 0.8, 10.0  # dB under its own loud level (the stretch; a second), the share of seconds, and its loud level under the song's loudest stem
LOOKS = ['stage', 'sprouts']
ORDERS = ['drums-bass-vocals', 'bass-drums-vocals', 'drums-vocals-bass', 'vocals-drums-bass']       # the order the parts are heard alone
LW, LH, HOLD = 270, 480, 2                                  # the sprouts look: drawn at 270 x 480, 15 pictures a second, four times up
CROWD = [(0.95, 0.5, 0.2), (0.2, 0.6, 0.95), (0.95, 0.8, 0.25), (0.4, 0.85, 0.55), (0.75, 0.45, 0.95)]
STAND = {'BASS': -1.25, 'DRUMS': 0.0, 'VOCALS': 1.25}       # where each player stands in the 3D show (gig.py PLAYERS)
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 - 0.5)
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
    """The captions, two rows each (white, then the part's colour), in the order the parts are heard, by what was measured."""
    name = {'DRUMS': 'drums', 'BASS': 'bass', 'VOCALS': 'voice'}
    lead = lambda part: ('Start with the %s.', 'Now only the %s.', 'Then the %s, alone.')[min(2, parts.index(part))] % name[part] if part in parts else ''
    L = {}
    L['DRUMS'] = [(lead('DRUMS'), 'The kick lands on every beat.' if f['four'] else 'Kick and snare set the pace.'),
                  ('The hats sit between the kicks.', 'They keep you moving in the gaps.') if f['between'] else ('Nothing else is playing.', 'You are still nodding.')]
    L['BASS'] = [(lead('BASS'), 'It lands with the kick: that is the weight.' if f['with_kick'] >= 0.6 else 'It moves while the kick stays put.' if f['four'] else 'This was under everything.'),
                 ('This is the part', 'you feel more than hear.')]
    L['VOCALS'] = [(lead('VOCALS'), 'Nothing under it.')]
    L['FULL'] = [('All of it back at once.', 'Watch the room.'), ('Drums for your head.', 'Bass for everything else.')]
    return L


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        import soundfile as sf
        self.song_dir = song_dir; self.slug = os.path.basename(os.path.normpath(song_dir)); self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json'))); self.song = song
        self.ask = K.pick('ask', sorted(ASKS), r); self.accents = ACCENTS[K.pick('accent', sorted(ACCENTS), r)]
        can3d = importlib.util.find_spec('bpy') is not None                    # no Blender on this host: the line-art stage only
        self.look = K.pick('look', LOOKS if can3d else ['stage'], r)
        self.order = K.pick('order', ORDERS, r, weights=[3, 2, 1, 1])
        lv = levels(song_dir); off = float(song.get('stems_start_sec') or 0.0)
        bt = [float(x) for x in song.get('beat_times') or []]
        if len(bt) < 16: print('not rendered: no measured beats'); sys.exit(3)
        bar = float(np.median(np.diff(bt))) * 4; self.bar = bar
        near = lambda sec, lo, hi: int(min(hi, max(lo, round(sec / bar))))
        bars = dict(DRUMS=near(5.9, 2, 4), BASS=near(5.9, 2, 4), VOCALS=near(3.9, 2, 3))
        plan = [('FULL', near(2.2, 1, 2))] + [(m.upper(), bars[m.upper()]) for m in self.order.split('-')] + [('FULL', near(5.9, 2, 4))]
        # the downbeat nearest t0 (at or after it first) from which a whole breakdown fits: every part playing where it is heard
        def lay(k, p):
            out, kb = [], k
            for mode, nb in p: out.append((mode, bt[kb], bt[kb + 4 * nb])); kb += 4 * nb
            return out
        starts = sorted(range(0, len(bt) - 4, 4), key=lambda k: (bt[k] < t0 - 0.05, abs(bt[k] - t0)))
        pick = None
        for k in starts:
            for with_voice in (True, False):
                p = [x for x in plan if with_voice or x[0] != 'VOCALS']; nb = sum(n for _m, n in p)
                if k + 4 * nb >= len(bt): continue
                if fits(lv, lay(k, p), off): pick = (k, p, bt[k], bt[k + 4 * nb]); break
            if pick: break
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
        # the sway: the crowd leans one way on a bass note and the other on the next
        sw = np.zeros(self.n, np.float32); side = 1.0; last = 0
        for t, s in sorted(bass):
            f = int(round(t * FPS))
            if f - last >= 5 and 0 <= f < self.n: sw[last:f] = side; side = -side; last = f
        sw[last:] = side; self.sway = np.convolve(sw, np.hanning(9) / np.hanning(9).sum(), 'same')
        self.title = song.get('title', self.slug); self.artist = song.get('artist', 'Close Quarters')
        self.caption = '%s, one part at a time.' % self.title
        fig = os.path.join(REPO, 'fonts', 'Figtree.ttf'); mono = os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf')
        def font(size, weight):
            f = ImageFont.truetype(fig, size)
            try: f.set_variation_by_axes([weight])
            except Exception: pass
            return f
        self.f_title = font(92, 900); self.f_small = font(24, 700); self.f_mode = font(31, 800); self.f_cap = font(52, 700)
        self.stage = stage2d.Stage(seed, ImageFont.truetype(mono, 9)); self._caps = {}; self._head = {}
        self.f_title3 = font(74, 900); self.f_cap3 = font(50, 800); self._tmp = None; self._last = (None, None); self._sheet = None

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
                y = self.read(STEM[mode])[a:b]; lvl = float(np.sqrt(np.mean(y ** 2)) + 1e-9)
                g = min(10 ** (LIFT / 20), full * 10 ** (-3 / 20) / lvl, 0.89 / (float(np.abs(y).max()) + 1e-9)); self.gains[mode] = 20 * math.log10(g); src = y * g
            src = src[:b - a].copy(); k = min(ramp, len(src) // 2)
            src[:k] *= np.linspace(0, 1, k)[:, None]; src[-k:] *= np.linspace(1, 0, k)[:, None]
            mix[a:a + len(src)] += src
        end = int(0.25 * SR); mix[-end:] *= np.linspace(1, 0, end)[:, None] ** 0.7
        sf.write(out, np.clip(mix, -1, 1), SR, subtype='PCM_16')
        return mix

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
        title = self.title.upper(); f = self.f_title
        while d.textlength(title, font=f) > W - 2 * MARGIN and f.size > 50:
            f = ImageFont.truetype(f.path, f.size - 4); f.set_variation_by_axes([900])
        d.text((MARGIN - 4, 188), title, font=f, fill=WHITE)
        d.line((MARGIN, 318, W - MARGIN, 318), fill=(44, 48, 66), width=2)
        col = WHITE if mode == 'FULL' else self.accents[mode]; label = 'FULL MIX' if mode == 'FULL' else mode
        d.ellipse((MARGIN + 2, 354, MARGIN + 14, 366), fill=col); d.text((MARGIN + 30, 341), label, font=self.f_mode, fill=col)
        d.line((MARGIN, 1512, W - MARGIN - 120, 1512), fill=(40, 44, 60), width=3)
        self._head[mode] = im
        return im

    # ---- the sprouts look: the same states, sent to Blender
    def plan3d(self, frames):
        out = []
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
                            cam=[px0 + (px - px0) * u, float(min(1.0, max(0.0, (z - 1.0) / 0.25)))]))
        return dict(w=LW, h=LH, seed=self.seed, samples=int(os.environ.get('CQ_GIG_SAMPLES', '8')), crowd=[list(c) for c in CROWD], frames=out)

    def blender(self, frames):
        self._tmp = tempfile.mkdtemp(prefix='gig_'); json.dump(self.plan3d(frames), open(os.path.join(self._tmp, 'plan.json'), 'w'))
        log = open(os.path.join(self._tmp, 'blender.log'), 'w')
        p = subprocess.run([sys.executable, os.path.join(HERE, 'planet', 'gig.py'), os.path.join(self._tmp, 'plan.json'), self._tmp], stdout=log, stderr=subprocess.STDOUT)
        if p.returncode: print(open(os.path.join(self._tmp, 'blender.log')).read()[-1500:]); sys.exit('breakdown: Blender failed')

    def frame3d(self, i):
        k, mode, a, b = self.mode_at(i); j = i if self._sheet is not None else i // HOLD * HOLD
        if self._last[0] != j:
            rgb = np.asarray(Image.open(os.path.join(self._tmp, 'f%05d.png' % j)).convert('RGB'), np.float32)
            grey = rgb.mean(-1, keepdims=True); rgb = np.clip(grey + (rgb - grey) * 1.15, 0, 255); yy, xx = np.mgrid[0:LH, 0:LW]
            rgb = np.clip(np.round(rgb / 8 + BAYER[yy % 4, xx % 4][..., None]) * 8, 0, 255).astype(np.uint8)            # 32 levels a channel, ordered dither
            self._last = (j, Image.fromarray(rgb).resize((W, H), Image.NEAREST))
        im = self._last[1].copy(); d = ImageDraw.Draw(im); edge = (6, 6, 12)
        col = WHITE if mode == 'FULL' else self.accents[mode]; x = MARGIN
        for ch in self.artist.upper():
            d.text((x, 150), ch, font=self.f_small, fill=(170, 176, 200), stroke_width=3, stroke_fill=edge); x += d.textlength(ch, font=self.f_small) + 9
        title = self.title.upper(); f = self.f_title3
        while d.textlength(title, font=f) > W - 2 * MARGIN and f.size > 44:
            f = ImageFont.truetype(f.path, f.size - 4); f.set_variation_by_axes([900])
        d.text((MARGIN - 3, 184), title, font=f, fill=WHITE, stroke_width=5, stroke_fill=edge)
        d.ellipse((MARGIN + 2, 294, MARGIN + 14, 306), fill=col, outline=edge); d.text((MARGIN + 30, 281), 'FULL MIX' if mode == 'FULL' else mode, font=self.f_mode, fill=col, stroke_width=4, stroke_fill=edge)
        (row1, row2), _c = self.caption_at(i)
        d.text((W / 2, 372), row1, font=self.f_cap3, fill=WHITE, anchor='ma', stroke_width=6, stroke_fill=edge); d.text((W / 2, 436), row2, font=self.f_cap3, fill=col, anchor='ma', stroke_width=6, stroke_fill=edge)
        d.line((MARGIN, 1512, W - MARGIN - 120, 1512), fill=edge, width=7); d.line((MARGIN, 1512, MARGIN + (W - 2 * MARGIN - 120) * (i + 1) / self.n, 1512), fill=col, width=3)
        return np.asarray(im)

    def frame(self, i):
        if self.look == 'sprouts': return self.frame3d(i)
        k, mode, a, b = self.mode_at(i)
        im = self.head(mode).copy(); d = ImageDraw.Draw(im)
        sc = self.stage.draw(self.cam_at(i), i / FPS, self.state(i))
        im.paste(Image.fromarray(sc).resize((SW * PX, SH * PX), Image.NEAREST), (0, SCENE_Y))
        (row1, row2), col = self.caption_at(i); y = SCENE_Y + SH * PX + 62
        d.text((W / 2, y), row1, font=self.f_cap, fill=WHITE, anchor='ma'); d.text((W / 2, y + 68), row2, font=self.f_cap, fill=col, anchor='ma')
        x1 = MARGIN + (W - 2 * MARGIN - 120) * (i + 1) / self.n
        d.line((MARGIN, 1512, x1, 1512), fill=col, width=3)
        return np.asarray(im)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            if self.look == 'sprouts': self._sheet = fs; self.blender(sorted(set(fs)))
            ims = [Image.fromarray(self.frame(f)).resize((360, 640), Image.LANCZOS) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out)
            if self._tmp: shutil.rmtree(self._tmp, ignore_errors=True)
            print('sheet', out, K.record()['knobs'], self.n, 'frames', '%.1f-%.1f s' % (self.t0, self.t1), self.sections, 'hits from', self.source, {k: len(v) for k, v in self.hits.items()}, self.facts); return
        if self.look == 'sprouts': self.blender(list(range(0, self.n, HOLD)))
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
        rec = K.record(); rec['plan'] = dict(caption=self.caption, window=[round(self.t0, 2), round(self.t1, 2)], parts=self.parts, hits=self.source, lift_db={k: round(v, 1) for k, v in self.gains.items()})
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'], rec['plan'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 60.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
