#!/usr/bin/env python3
"""The breakdown: a song taken apart in front of a crowd, one part at a time, and put back (@close__quarters, style `breakdown`).

    python studio/breakdown_video.py SONG_DIR SEED OUT.mp4          (CQ_WINDOW="t0,t1": where in the song to start looking)
    python studio/breakdown_video.py SONG_DIR SEED SHEET.png --frames 20,200,400

After a friend's reel (2026-12-15, a house producer; one like it passed a million views as a trial reel), measured
before this was built (docs/brain/styles.md, breakdown): a title and a mode label over a letterboxed scene in pixel line
art, a two-line caption under it, a progress line; the full mix, then the beat alone, then the bass alone, then
everything back while the crowd goes off. What makes it work is that you HEAR each part alone: the picture only points
at what the sound is already doing. So this style has one hard rule: the sound is rebuilt from full-quality stems
(44.1 kHz stereo, see `stems_dir`), and where they are missing there is no video. The repo's own stems (mono 22 kHz)
are for finding hits, not for listening to. The first sample's were separated from the master with htdemucs_ft
(audio-separator; the four stems sum back to the master within -33 dB); a job that does every song once and keeps them
in a release is not built yet (docs/brain/backlog.md), so the style has no nightly target.

  bars        mode        sound                       picture (studio/stage2d.py)
  1           FULL MIX    the master                  the whole stage, the crowd nodding
  3           DRUMS       the drum stem alone         the camera goes to the kit; the crowd dips on every kick
  3           BASS        the bass stem alone         to the bass; the crowd sways one way, then the other, note by note
  2           VOCALS      the vocal stem alone        to the mic; hands start going up            (only where the voice plays)
  3           FULL MIX    the master                  everything, the beams on, the crowd jumping on the kick
Every cut is on a bar line. Nothing is lit or moved that is not in the part being heard: the hits come from the song's
Ableton project where it has one (studio/mathviz/beat.py `project`), else from the full-quality stems.

A part is soloed only if it is really playing: its level across the stretch within 6 dB of its own loud level in the
song AND that loud level within 14 dB of the song's loudest stem (a separated stem is never silent: where the drums
are out, the "drum" stem is the bleed of the bass and guitar, 10 dB down; docs/brain/traps.md).

The lines say only what was measured in this stretch (`facts`): "the kick lands on every beat" is used when it does.
Knobs (studio/knobs.py): ask (the opening question; the freshness subject), accent (the colour set).
Exits 3 (no video): no full-quality stems, drums or bass not playing, or no stretch of whole bars that fits.
"""
import json, math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import stage2d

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
LOUD_OWN, LOUD_SONG = 6.0, 14.0                            # dB: under its own loud level, and its loud level under the song's loudest stem
LIFT = 10.0                                                # dB: the most a part alone is turned up towards the full mix


def stems_dir(slug):
    """Where this song's full-quality stems are: CQ_HIFI/<slug> if set, else studio/hifi/<slug>. Each has
    Drums/Bass/Vocals/Other.flac (44.1 kHz) and meta.json {start: seconds into the master where the files begin}."""
    for root in (os.environ.get('CQ_HIFI'), os.path.join(HERE, 'hifi')):
        if root and os.path.exists(os.path.join(root, slug, 'meta.json')): return os.path.join(root, slug)
    return None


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
    """Share of the seconds of [t0, t1) in which the stem is really playing (see the module's note on bleed)."""
    v, loud = lv[stem]; top = max(l for _v, l in lv.values())
    if loud < top - LOUD_SONG: return 0.0
    a, b = int(max(0, t0 - off)), int(min(len(v), math.ceil(t1 - off)))
    return float(np.mean(v[a:b] >= loud - LOUD_OWN)) if b > a else 0.0


def facts(kicks, hats, bass, beats):
    """What can be said about this stretch, measured: does the kick land on every beat, do the hats sit between the
    kicks, how much of the bass lands with a kick."""
    near = lambda x, ys, tol: bool(len(ys)) and float(np.min(np.abs(np.asarray(ys) - x))) <= tol
    kt, ht, bt = [t for t, _ in kicks], [t for t, _ in hats], [t for t, _ in bass]
    return dict(four=bool(beats) and np.mean([near(b, kt, 0.07) for b in beats]) >= 0.85,
                between=len(ht) >= 6 and np.mean([not near(h, kt, 0.1) for h in ht]) >= 0.7,
                with_kick=float(np.mean([near(b, kt, 0.07) for b in bt])) if bt else 0.0)


def lines_for(f, parts):
    """The captions, two rows each (white, then the part's colour), by what was measured."""
    L = {}
    L['DRUMS'] = [('The kick lands on every beat.', 'Your foot is already on it.') if f['four'] else ('Start with the drums.', 'Kick and snare set the pace.'),
                  ('The hats sit between the kicks.', 'They keep you moving in the gaps.') if f['between'] else ('Nothing else is playing.', 'You are still nodding.')]
    L['BASS'] = [('Now only the bass.', 'It lands with the kick: that is the weight.') if f['with_kick'] >= 0.6 else ('Now only the bass.', 'It moves while the kick stays put.'),
                 ('This is the part', 'you feel more than hear.')]
    L['VOCALS'] = [('Then the voice,', 'with nothing under it.')]
    L['FULL'] = [('All of it back at once.', 'Watch the room.'), ('Drums for your head.', 'Bass for everything else.')]
    return L


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        import soundfile as sf
        self.song_dir = song_dir; self.slug = os.path.basename(os.path.normpath(song_dir)); self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json'))); self.song = song
        self.ask = K.pick('ask', sorted(ASKS), r); self.accents = ACCENTS[K.pick('accent', sorted(ACCENTS), r)]
        hd = stems_dir(self.slug)
        if not hd: print('not rendered: no full-quality stems for %s (this style never solos the 22 kHz ones)' % self.slug); sys.exit(3)
        self.hd = hd; self.h0 = float(json.load(open(os.path.join(hd, 'meta.json'))).get('start', 0.0))
        self.hlen = sf.info(os.path.join(hd, 'Drums.flac')).duration
        lv = levels(song_dir); off = float(song.get('stems_start_sec') or 0.0)
        bt = [float(x) for x in song.get('beat_times') or []]
        if len(bt) < 16: print('not rendered: no measured beats'); sys.exit(3)
        bar = float(np.median(np.diff(bt))) * 4; self.bar = bar
        near = lambda sec, lo, hi: int(min(hi, max(lo, round(sec / bar))))
        plan = [('FULL', near(2.2, 1, 2)), ('DRUMS', near(5.9, 2, 4)), ('BASS', near(5.9, 2, 4)), ('VOCALS', near(3.9, 2, 3)), ('FULL', near(5.9, 2, 4))]
        # the first downbeat at or after t0 from which every part to be soloed is really playing, inside the full-quality stems
        pick = None
        for k in range(0, len(bt) - 4, 4):
            a = bt[k]
            if a < t0 - 0.05: continue
            if a > max(t1, t0 + 40): break
            for with_voice in (True, False):
                p = [s for s in plan if with_voice or s[0] != 'VOCALS']; nb = sum(n for _m, n in p)
                if k + 4 * nb >= len(bt): continue
                b = bt[k + 4 * nb]
                if a < self.h0 or b > self.h0 + self.hlen - 0.05: continue
                need = ['Drums', 'Bass'] + (['Vocals'] if with_voice else [])
                if all(playing(lv, s, a, b, off) >= 0.9 for s in need): pick = (k, p, a, b); break
            if pick: break
        if not pick:
            print('not rendered: drums and bass are not both playing for a whole breakdown from %.1f s (levels judged against each stem\'s own loud level)' % t0); sys.exit(3)
        k0, self.plan, self.t0, self.t1 = pick; self.n = int(round((self.t1 - self.t0) * FPS))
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
        if mode == 'VOCALS': return dict(accent=self.accents['VOCALS'], voice=voice, up=0.22 * u, bob=0.5 * voice, tag=('VOCALS', min(1.0, max(0.0, (i - a) / FPS - 0.45) / 0.4)))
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

    def frame(self, i):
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
            ims = [Image.fromarray(self.frame(f)).resize((360, 640), Image.LANCZOS) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out)
            print('sheet', out, K.record()['knobs'], self.n, 'frames', '%.1f-%.1f s' % (self.t0, self.t1), self.sections, 'hits from', self.source, {k: len(v) for k, v in self.hits.items()}, self.facts); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 120 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        wav = out[:-4] + '.wav'; self.sound(wav)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(wav)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['plan'] = dict(caption=self.caption, window=[round(self.t0, 2), round(self.t1, 2)], parts=self.parts, hits=self.source, lift_db={k: round(v, 1) for k, v in self.gains.items()})
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'], rec['plan'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 60.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
