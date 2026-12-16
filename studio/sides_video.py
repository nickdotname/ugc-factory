#!/usr/bin/env python3
"""Pick a side: a game played with the song. Two halves; each only lights up and moves while its own part is the one you
are hearing; the parts trade faster and faster; everyone freezes; everyone goes; and one of them never stopped (style
`sides`).

    python studio/sides_video.py SONG_DIR SEED OUT.mp4          (CQ_WINDOW="t0,t1": where in the song to start looking)
    python studio/sides_video.py SONG_DIR SEED SHEET.png --frames 0,90,200      (CQ_TILE=1080 for full-size frames)

Rebuilt 2026-12-16 from the reel this format comes from (a friend's, 114 K likes), measured frame by frame, after the
first `sides` was turned down ("it just wasn't the right sound"). What that reel does and the first try did not:
  - **The sound is the game.** "Left side only" is the drums alone; "right side" is the bass alone; then they trade every
    two beats, then every beat; in the countdown neither plays; then the whole song. A side is lit because its part is
    what you hear, never as decoration (tests/test_sides.py holds the picture to the sound).
  - **The page**: the artist small and spaced, the title big, a hairline, a row with each part's name and its waveform
    (grey when it is not playing), the picture in a panel, a caption of two centred rows (the second in the side's
    colour), a hairline of progress.
  - **The words talk to the viewer**: short commands, a side at a time. Ours are our own sentences (SCRIPTS).
  - **One who never stops**: white, in one half, moving on every beat, through the freeze too. The last captions point
    it out; that is what people go back for.
The timeline, in bars of the song (seconds on the reel in brackets):
  both 1 (0-2.2)  ->  left 2 (2.2-6.9)  ->  right 2 (6.9-11.5)  ->  two beats each 2 (11.5-14.5)  ->  every beat 1
  (14.5-16.6)  ->  freeze, 3 2 1 (16.6-19)  ->  everybody 4 (19-27.7): the call, the one who never stopped, the question.
The sound: the master where everything plays; one full-quality stem (studio/hifi.py) where a side is alone, lifted
towards the song's level, the bass with its overtones (breakdown_video.overtones); the rest of the song (voice and
other) in the freeze. 12 ms ramps on every switch.

**One game, many hands** (knob `skin`): the same facts drawn in each account's own look. `sprouts` is the band's 3D show
(studio/planet/gig.py, split in two; needs Blender); the drawn ones are one file each in studio/sideskins/ (`terminal`,
`balls`, `dish`, `pixels`, ...). Each skin has its own type, page colour and palettes (its THEME), so two accounts'
videos do not share a template.
Knobs (studio/knobs.py): skin, palette, egg (which half the one who never stops is in), script (the wording).
Exits 3 (no video): no measured beats, nowhere the drums and the bass both play for the whole game, no full-quality stems.
"""
import importlib.util, json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import hifi
import sideskins as SK
import breakdown_video as BV

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
SR = 44100; MARGIN = 64; SCENE_Y = 432; PW, PH = SK.PW, SK.PH
GAP = 0.30                                         # a side cannot start a new hop sooner than this after its last (seconds)
LIFT = 10.0                                        # dB: the most a part alone is turned up towards the full mix
SKINS = SK.load()                                  # the drawn skins, one file each in studio/sideskins/
THEMES = {name: m.THEME for name, m in SKINS.items()}     # each account's own page: type, paper, ink, palettes
THEMES['sprouts'] = dict(font='Figtree.ttf', wt=900, cap='Figtree.ttf', cwt=700, bg=(5, 5, 9), ink=(240, 242, 250), dim=(132, 140, 168), rule=(44, 48, 66), case=None, px=1,
                         palettes={'ember': ((255, 150, 60), (70, 205, 240)), 'candy': ((255, 96, 150), (90, 230, 150)), 'royal': ((255, 206, 70), (150, 110, 255)), 'siren': ((255, 84, 70), (80, 140, 255))})
GAMES = ['parts', 'filter']                        # what the two halves are: two parts of the song, or its low end and its top end (a filter)
PLAYED = {'sprouts', 'daw', 'fretboard', 'pads', 'rehearsal', 'tape', 'jam', 'looper', 'foamroom', 'garage', 'rooftop'}   # skins that draw real instruments: the parts game only
CUT = {'filter': (220.0, 1800.0)}                  # Hz: the lows are the song under the first, the highs over the second
# The wording: {L} {R} the two parts, {side} the half the one who never stops is in. Two rows a caption; a str is one row.
SCRIPTS = {
    'go': dict(open=('Pick a side.', 'Only dance when yours is lit.'), left1=('Left side, go.', 'You get the {L}.'), left2=('Right side, not yet.', 'Stay still.'),
               right1=('Left, stop moving.', 'Right, here is your {R}.'), right2=('Too easy?', 'It speeds up now.'), swap2='Trade every two beats.', swap1='Now every beat.',
               count='Everybody freeze.', all='BOTH SIDES. GO.', egg=('One of you on the {side}', 'never stopped dancing.'), ask=('Did you see them', 'during the freeze?')),
    'choose': dict(open=('Left or right? Choose.', 'Move only when it lights up.'), left1=('Left half first.', 'Stay on the {L}.'), left2=('Right half, hands down.', 'Yours is next.'),
                   right1=('Left, you are done.', 'Right, that {R} is yours.'), right2=('Warm-up is over.', 'Keep up with this.'), swap2='Two beats, then switch.', swap1='Faster. One beat each.',
                   count='Hold it. Nobody moves.', all='EVERYONE. NOW.', egg=('The white one on the {side}', 'never stood still.'), ask=('Even in the freeze.', 'Go back and look.')),
}


def stretch(bt, lv, off, t0):
    """(first beat index, plan [(kind, bars)], start s, end s) of the game nearest t0 (at or after it first), on a downbeat,
    in which the drums and the bass are both really playing from the first bar to the end of the trading and in the
    last section (breakdown_video.playing: judged against each part's own loud level, so bleed does not count). None: nowhere."""
    bar = float(np.median(np.diff(bt))) * 4
    near = lambda sec, lo, hi: int(min(hi, max(lo, round(sec / bar))))
    plan = [('both', near(2.3, 1, 2)), ('left', near(4.7, 2, 3)), ('right', near(4.7, 2, 3)), ('swap2', 2), ('swap1', near(2.0, 1, 2)), ('count', 1), ('all', near(8.0, 3, 5))]
    nb = sum(n for _k, n in plan); trade = sum(n for k, n in plan if k not in ('count', 'all'))
    for k in sorted(range(0, len(bt) - 4, 4), key=lambda k: (bt[k] < t0 - 0.05, abs(bt[k] - t0))):
        if k + 4 * nb >= len(bt): continue
        spans = [(bt[k], bt[k + 4 * trade]), (bt[k + 4 * (trade + 1)], bt[k + 4 * nb])]
        if all(BV.playing(lv, s, a, b, off) for s in ('Drums', 'Bass') for a, b in spans): return (k, plan, bt[k], bt[k + 4 * nb])
    return None


def usable(song_dir):
    """Can the game be played on this song at all? studio/nightly.py asks before it offers the song."""
    song = json.load(open(os.path.join(song_dir, 'song.json'))); bt = [float(x) for x in song.get('beat_times') or []]
    if len(bt) < 16: return False
    return stretch(bt, BV.levels(song_dir), float(song.get('stems_start_sec') or 0.0), 0.0) is not None


class Type:
    """The page's lettering for a theme: text is drawn once as a mask and pasted in any colour. px > 1 draws it small,
    without smoothing, and scales it up with hard edges (the 8-bit page)."""

    def __init__(self, th):
        self.th = th; self._m = {}; self._f = {}

    def font(self, role, size):
        key = (role, size)
        if key not in self._f:
            name, wt = (self.th['font'], self.th['wt']) if role == 'title' else (self.th['cap'], self.th['cwt'])
            f = ImageFont.truetype(os.path.join(REPO, 'fonts', name), max(4, size // self.th['px']))
            if wt:
                try:
                    f.set_variation_by_axes([wt if 'eight' in str(a.get('name')) else a['default'] for a in f.get_variation_axes()])
                except Exception: pass
            self._f[key] = f
        return self._f[key]

    def mask(self, s, role, size, spacing=0):
        key = (s, role, size, spacing)
        if key not in self._m:
            f = self.font(role, size); px = self.th['px']; asc, desc = f.getmetrics(); sp = spacing / px
            w = int(math.ceil(sum(f.getlength(ch) + sp for ch in s) if spacing else f.getlength(s))) + 4
            im = Image.new('L', (max(1, w), asc + desc + 2), 0); d = ImageDraw.Draw(im)
            if px > 1: d.fontmode = '1'
            if spacing:
                x = 0.0
                for ch in s: d.text((x, 0), ch, font=f, fill=255); x += f.getlength(ch) + sp
            else: d.text((0, 0), s, font=f, fill=255)
            if px > 1: im = im.resize((im.width * px, im.height * px), Image.NEAREST)
            self._m[key] = im
        return self._m[key]

    def width(self, s, role, size, spacing=0):
        return self.mask(s, role, size, spacing).width - 4 * self.th['px']

    def put(self, im, x, y, s, role, size, fill, anchor='l', spacing=0):
        m = self.mask(s, role, size, spacing); w = m.width - 4 * self.th['px']
        x = int(x - (w / 2 if anchor == 'm' else w if anchor == 'r' else 0))
        im.paste(tuple(int(c) for c in fill), (x, int(y)), m)
        return w


class Sprouts:
    """The band's own picture: the 3D show, split in two (studio/planet/gig.py `split`), drawn at 720 x 540 and fitted to
    the panel. 15 pictures a second, each held for two frames."""
    LW, LH, HOLD = 720, 540, 2

    def __init__(self, v):
        self.v = v; self.tmp = None; self.where = {}; self._last = (None, None)

    def plan(self, frames):
        v = self.v; out = []; bars = v.spectrum(); hop = lambda a, i: [float(a[i]), 1.0] if a[i] >= 0 else [-1.0, 0.0]
        for i in frames:
            st = v.state(i); k, sec = v.section_at(i); both = sec['kind'] == 'all'
            out.append(dict(i=i, accent=[1, 1, 1], light=0.0, hop=[-1.0, 0.0], sway=0.0, up=0.0, voice=0.0, drum=float(st['flash'][0]), bass=float(st['flash'][1]),
                            L=float(st['on'][0] * (0.30 + 0.70 * st['flash'][0])), R=float(st['on'][1] * (0.30 + 0.70 * st['flash'][1])),
                            hopL=hop(v.U['L'], i), hopR=hop(v.U['R'], i), hopE=hop(v.U['E'], i), upL=0.62 if both else 0.12 * st['on'][0], upR=0.62 if both else 0.12 * st['on'][1],
                            cam=[0.05 * math.sin(i / 37.0), (0.10 * float(v.eK[i]) + 0.12) if both else 0.0], bars=[float(x) for x in bars[i]], confetti=float(st['conf'])))
        return dict(w=self.LW, h=self.LH, seed=v.seed, samples=int(os.environ.get('CQ_GIG_SAMPLES', '8')), crowd=[[1, 1, 1]],
                    split=dict(left=[c / 255.0 for c in v.cols[0]], right=[c / 255.0 for c in v.cols[1]], egg=v.egg_side), frames=out)

    def prepare(self, frames):
        self.tmp = tempfile.mkdtemp(prefix='sides_'); json.dump(self.plan(frames), open(os.path.join(self.tmp, 'plan.json'), 'w'))
        log = open(os.path.join(self.tmp, 'blender.log'), 'w')
        p = subprocess.run([sys.executable, os.path.join(HERE, 'planet', 'gig.py'), os.path.join(self.tmp, 'plan.json'), self.tmp], stdout=log, stderr=subprocess.STDOUT)
        if p.returncode: print(open(os.path.join(self.tmp, 'blender.log')).read()[-1500:]); sys.exit('sides: Blender failed')
        self.where = {int(k): xy for k, xy in json.load(open(os.path.join(self.tmp, 'egg.json'))).items()}; self.have = sorted(self.where)

    def near(self, i):
        j = i // self.HOLD * self.HOLD
        return j if j in self.where else min(self.have, key=lambda f: abs(f - i))

    def draw(self, i, st):
        import cv2
        j = self.near(i)
        if self._last[0] != j:
            rgb = np.ascontiguousarray(cv2.imread(os.path.join(self.tmp, 'f%05d.png' % j))[..., ::-1])
            big = cv2.resize(rgb, (PW, PH), interpolation=cv2.INTER_CUBIC)
            glow = cv2.GaussianBlur(cv2.resize(cv2.subtract(rgb, np.full_like(rgb, 150)), (PW // 4, PH // 4), interpolation=cv2.INTER_AREA), (0, 0), 7)      # the lights bloom
            self._last = (j, cv2.addWeighted(big, 1.0, cv2.resize(glow, (PW, PH)), 0.8, 0))
        return self._last[1]

    def egg(self, i, st):
        x, y = self.where[self.near(i)]
        return (int(x * PW), int(y * PH))

    def done(self):
        if self.tmp: shutil.rmtree(self.tmp, ignore_errors=True)


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.song_dir = song_dir; self.slug = os.path.basename(os.path.normpath(song_dir)); self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json'))); self.song = song
        can3d = importlib.util.find_spec('bpy') is not None                    # no Blender on this host: the drawn skins only
        self.skin_name = K.pick('skin', sorted(n for n in SKINS if can3d or not getattr(SKINS[n], 'THREE_D', False)) + (['sprouts'] if can3d else []), r)   # 3D skins (studio/planet/jam3d.py) need Blender
        self.th = THEMES[self.skin_name]; self.cols = self.th['palettes'][K.pick('palette', sorted(self.th['palettes']), r)]
        self.egg_side = K.pick('egg', ['right', 'left'], r); self.script = dict(SCRIPTS[K.pick('script', sorted(SCRIPTS), r)])
        if self.skin_name in SKINS: self.script.update(getattr(SKINS[self.skin_name], 'SAYS', {}))      # a skin may say some rows its own way (its members are not always people)
        self.game = K.pick('game', GAMES if self.skin_name not in PLAYED else ['parts'], r, weights=[3, 1] if self.skin_name not in PLAYED else None)
        self.names = ('drums', 'bass') if self.game == 'parts' else ('lows', 'highs')
        lv = BV.levels(song_dir); off = float(song.get('stems_start_sec') or 0.0); bt = [float(x) for x in song.get('beat_times') or []]
        if len(bt) < 16: print('not rendered: no measured beats'); sys.exit(3)
        pick = stretch(bt, lv, off, t0)
        if not pick: print('not rendered: nowhere in %s do the drums and the bass both play for a whole game' % self.slug); sys.exit(3)
        k0, plan, self.t0, self.t1 = pick; self.n = int(round((self.t1 - self.t0) * FPS)) // 2 * 2
        self.hd = hifi.ensure(self.slug, self.t0, self.t1)
        if not self.hd: print('not rendered: no full-quality stems for %s %.1f-%.1f s' % (self.slug, self.t0, self.t1)); sys.exit(3)
        self.h0 = float(json.load(open(os.path.join(self.hd, 'meta.json'))).get('start', 0.0))
        fr = lambda sec: int(round((sec - self.t0) * FPS))
        # the sections, and what is heard when: segs = [(start s, end s, 'B' both | 'L' | 'R' | 'N' neither)] from t0
        self.sections = []; self.segs = []; kb = k0
        for kind, nb in plan:
            beats = bt[kb:kb + 4 * nb + 1]; self.sections.append(dict(kind=kind, a=fr(beats[0]), b=fr(beats[-1]), beats=[fr(x) for x in beats[:-1]]))
            for q in range(4 * nb):
                what = {'both': 'B', 'all': 'B', 'left': 'L', 'right': 'R', 'count': 'N', 'swap2': 'LR'[(q // 2) % 2], 'swap1': 'LR'[q % 2]}[kind]
                self.segs.append((beats[q] - self.t0, beats[q + 1] - self.t0, what))
            kb += 4 * nb
        self.sections[-1]['b'] = self.n
        what_at = np.array([next((w for a, b, w in self.segs if a <= (i + 0.5) / FPS < b), self.segs[-1][2]) for i in range(self.n)])
        self.onL = np.isin(what_at, ['B', 'L']); self.onR = np.isin(what_at, ['B', 'R'])
        self.beats = [fr(x) for x in bt if self.t0 - 0.01 <= x < self.t1]
        # the hits: from the Ableton project where the song has one, else found in the full-quality stems
        dur = self.t1 - self.t0; P = audio.project(self.slug, self.t0, self.t1); self.source = 'project' if P and len(P['kick']) >= 4 else 'stems'
        hs = lambda name: self.read(name).mean(1)
        if self.source == 'project': kicks, snares, bass = P['kick'], P['snare'], P['bass']; hats = P.get('hats') or []
        else:
            d = hs('Drums'); t, s_ = audio.onsets(d, SR, min_gap=0.08, sens=0.5); kinds = audio.drum_kinds(d, SR, t)
            sel = lambda kind: [(float(a), float(min(1, s))) for a, s, kd in zip(t, s_, kinds) if kd == kind and a < dur]
            kicks, snares, bass, hats = sel('kick'), sel('snare'), [], sel('hat')
        if len(bass) < 4:
            b = hs('Bass'); t, s_ = audio.onsets(b, SR, min_gap=0.15, sens=0.5); bass = [(float(a), float(min(1, s))) for a, s in zip(t, s_) if a < dur]
        if self.game == 'parts': self.hits = dict(L=sorted(list(kicks) + list(snares)), R=sorted(bass), K=sorted(kicks))
        else: self.hits = dict(L=sorted(list(kicks) + list(bass)), R=sorted(list(snares) + list(hats)), K=sorted(kicks))       # the lows: kick and bass; the highs: snare and hats
        env = lambda hits, decay: BV.Video._env(self, hits, decay)
        self.eL = env(self.hits['L'], 4.5); self.eR = env(self.hits['R'], 7.0); self.eK = env(self.hits['K'], 4.5)
        # the hops: a side hops on its own part's hits while it is the one heard; in the last section everyone hops on the
        # kick (on the beat where the kick is sparse); the one who never stops hops on every beat from first to last
        last = self.sections[-1]; fa = last['a']; kf = [int(round(t * FPS)) for t, _s in self.hits['K']]
        every = [f for f in kf if f >= fa] if len([f for f in kf if f >= fa]) >= 0.7 * len(last['beats']) else list(last['beats'])
        fL = [int(round(t * FPS)) for t, _s in self.hits['L']]; fR = [int(round(t * FPS)) for t, _s in self.hits['R']]
        self.U = dict(L=self.hops([f for f in fL if f < fa] + every, self.onL), R=self.hops([f for f in fR if f < fa] + every, self.onR), E=self.hops(self.beats, np.ones(self.n, bool)))
        self.title = song.get('title', self.slug); self.artist = song.get('artist', 'Close Quarters')
        self.caption = '%s: pick a side.' % self.title
        self.type = Type(self.th); self._mix = None; self._bars = None; self._base = None
        self.skin = Sprouts(self) if self.skin_name == 'sprouts' else SKINS[self.skin_name].Skin(seed, self.cols, self.egg_side)

    # ---- the song
    read = BV.Video.read

    def hops(self, frames, on):
        """Hop phase by frame (-1: on the ground): a hop starts on each of `frames` where `on` is true, GAP apart at least."""
        u = np.full(self.n, -1.0, np.float32); last = -10 ** 6; n = int(math.ceil(1.15 * SK.HOP * FPS))
        for f in sorted(frames):
            if 0 <= f < self.n and on[f] and f - last >= GAP * FPS:
                last = f; k = np.arange(f, min(self.n, f + n + 1)); u[k] = (k - f) / (SK.HOP * FPS)
        u[~np.asarray(on, bool)] = -1.0                                         # the moment a side goes dark it is on the ground: a freeze is a freeze
        return u

    def weights(self, n):
        """How much of each source is in the mix at every sample: (both, left alone, right alone, neither), summing to 1, 12 ms ramps."""
        w = np.zeros((4, n), np.float32)
        for a, b, what in self.segs: w['BLRN'.index(what), int(a * SR):min(n, int(b * SR))] = 1
        w[0, int(self.segs[-1][1] * SR):] = 1
        k = int(0.012 * SR); c = np.cumsum(np.pad(w, ((0, 0), (k, 0)), mode='edge').astype(np.float64), axis=1); w = ((c[:, k:] - c[:, :-k]) / k).astype(np.float32)
        return w / np.maximum(1e-6, w.sum(0))

    def sound(self, out=None):
        """The clip's sound (see the module note); also keeps what each side sounds like on its own, for the picture."""
        import soundfile as sf
        if self._mix is None:
            m, sr = sf.read(os.path.join(self.song_dir, 'master.ogg'), start=int(round(self.t0 * SR)), stop=int(round(self.t1 * SR)), always_2d=True)
            assert sr == SR; m = m.astype(np.float32)
            if m.shape[1] == 1: m = np.repeat(m, 2, 1)
            n = len(m); fit = lambda y: np.pad(y, ((0, max(0, n - len(y))), (0, 0)))[:n]
            if self.game == 'parts':
                D = fit(self.read('Drums')); Bs = fit(self.read('Bass')); Bs = Bs + BV.overtones(Bs); rest = fit(self.read('Vocals')) + fit(self.read('Other'))
            else:                                                                   # the master through a filter: the lows, the highs, and in the freeze a thin middle
                import scipy.signal as sg
                lo, hi = CUT['filter']; band = lambda kind, f: sg.sosfiltfilt(sg.butter(6, f, btype=kind, fs=SR, output='sos'), m, axis=0).astype(np.float32)
                D = band('lowpass', lo); Bs = band('highpass', hi); rest = 0.6 * band('bandpass', [700.0, 1400.0])
            w = self.weights(n); full = float(np.sqrt(np.mean(m ** 2)) + 1e-9); self.gains = {}
            def lifted(y, alone, name):
                sel = alone > 0.5; lvl = float(np.sqrt(np.mean(y[sel] ** 2)) + 1e-9); peak = float(np.abs(y[sel]).max()) + 1e-9
                g = min(10 ** (LIFT / 20), full * 10 ** (-3 / 20) / lvl, 10 ** (4 / 20) * 0.89 / peak); self.gains[name] = 20 * math.log10(g); y = y * g
                T = 0.62; over = np.abs(y) > T
                return np.where(over, np.sign(y) * (T + (0.89 - T) * np.tanh((np.abs(y) - T) / (0.89 - T))), y).astype(np.float32)
            Dl = lifted(D, w[1], self.names[0]); Bl = lifted(Bs, w[2], self.names[1])
            mix = m * w[0][:, None] + Dl * w[1][:, None] + Bl * w[2][:, None] + rest * w[3][:, None]
            end = int(0.25 * SR); mix[-end:] *= np.linspace(1, 0, end)[:, None] ** 0.7
            self._mix = np.clip(mix, -1, 1); self._w = w
            self._side = (D.mean(1) * (w[0] + w[1]), Bs.mean(1) * (w[0] + w[2]))             # each side as it is heard (silent where it is not playing)
            hop = SR // FPS; rms = lambda y: np.array([math.sqrt(float(np.mean(y[i * hop:(i + 1) * hop] ** 2)) + 1e-12) for i in range(self.n)])
            self.level = [np.clip(v / (np.percentile(v, 95) + 1e-9), 0, 1) for v in (rms(self._side[0]), rms(self._side[1]))]
        if out: sf.write(out, self._mix, SR, subtype='PCM_16')
        return self._mix

    def spectrum(self):
        """(frames, 14) 0..1 for the wall of light in the 3D show: seven bands a side, each side's own part as it is heard,
        low notes towards the middle."""
        if self._bars is not None: return self._bars
        self.sound(); nfft = 4096; win = np.hanning(nfft); freqs = np.fft.rfftfreq(nfft, 1 / SR); edges = np.geomspace(40, 9000, 8)
        idx = [np.where((freqs >= edges[k]) & (freqs < edges[k + 1]))[0] for k in range(7)]; out = []
        for y in self._side:
            pad = np.concatenate([np.zeros(nfft), y, np.zeros(nfft)]); E = np.zeros((self.n, 7), np.float32)
            for i in range(self.n):
                c = int((i + 0.5) / FPS * SR) + nfft; P = np.abs(np.fft.rfft(pad[c - nfft // 2:c + nfft // 2] * win)) ** 2
                E[i] = [10 * math.log10(float(P[ix].mean()) + 1e-12) for ix in idx]
            v = np.clip((E - (np.percentile(E, 95, axis=0) - 26)) / 26, 0, 1)
            for i in range(1, self.n): v[i] = np.maximum(v[i], v[i - 1] * 0.86)
            out.append(v)
        self._bars = np.concatenate([out[0][:, ::-1], out[1]], 1)
        return self._bars

    # ---- the picture
    def section_at(self, i):
        for k, s in enumerate(self.sections):
            if s['a'] <= i < s['b']: return k, s
        return len(self.sections) - 1, self.sections[-1]

    def state(self, i):
        self.sound(); k, sec = self.section_at(i); on = (bool(self.onL[i]), bool(self.onR[i]))
        return dict(on=on, flash=(float(self.eL[i]) * on[0], float(self.eR[i]) * on[1]), level=(float(self.level[0][i]), float(self.level[1][i])), u=self.U, names=self.names,
                    conf=(i - sec['a']) / FPS if sec['kind'] == 'all' else -1.0, t=i / FPS)

    def says(self, key):
        v = self.script[key]; f = lambda s: s.format(L=self.names[0], R=self.names[1], side=self.egg_side)
        v = (f(v),) if isinstance(v, str) else tuple(f(s) for s in v)
        return tuple(s.lower() if self.th['case'] == 'lower' else s.upper() if self.th['case'] == 'upper' else s for s in v)

    def caption_at(self, i):
        """(rows, colour of the last row, arrow shown) at frame i. In the trading sections the last row is the side's name."""
        k, sec = self.section_at(i); kind = sec['kind']; u = (i - sec['a']) / max(1, sec['b'] - sec['a']); ink = self.th['ink']; side = 0 if self.onL[i] else 1
        if kind == 'both': return self.says('open'), ink, False
        if kind == 'left': return self.says('left1' if u < 0.5 else 'left2'), self.cols[0], False
        if kind == 'right': return self.says('right1' if u < 0.5 else 'right2'), self.cols[1], False
        if kind in ('swap2', 'swap1'): return self.says(kind) + (('LEFT', 'RIGHT')[side] if self.th['case'] != 'lower' else ('left', 'right')[side],), self.cols[side], False
        if kind == 'count': return self.says('count'), ink, False
        if u < 0.2: return self.says('all'), ink, False
        return (self.says('egg'), ink, True) if u < 0.66 else (self.says('ask'), ink, True)

    def digit_at(self, i):
        k, sec = self.section_at(i)
        if sec['kind'] != 'count': return None
        past = [q for q, f in enumerate(sec['beats']) if f <= i]; q = past[-1] if past else 0
        return {len(sec['beats']) - 3: '3', len(sec['beats']) - 2: '2', len(sec['beats']) - 1: '1'}.get(q)

    def base(self):
        """The page's fixed part: the artist small and spaced, the title as wide as it goes, a hairline, the track of progress."""
        if self._base is None:
            th = self.th; ty = self.type; im = Image.new('RGB', (W, H), th['bg']); d = ImageDraw.Draw(im)
            ty.put(im, MARGIN, 146, self.artist.upper(), 'cap', 24, th['dim'], spacing=9)
            title = self.title.upper(); size = 124
            while ty.width(title, 'title', size) > W - 2 * MARGIN and size > 48: size -= 4
            ty.put(im, MARGIN - 3, 294 - ty.font('title', size).getmetrics()[0] * th['px'], title, 'title', size, th['ink'])      # the capitals' feet on one line, whatever the size
            d.line((MARGIN, 318, W - MARGIN, 318), fill=th['rule'], width=2); d.line((MARGIN, 1512, W - MARGIN - 120, 1512), fill=th['rule'], width=3)
            self._base = im
        return self._base

    def frame(self, i):
        import cv2
        th = self.th; ty = self.type; st = self.state(i); im = self.base().copy(); d = ImageDraw.Draw(im); grey = tuple(int(c * 0.5 + b * 0.5) for c, b in zip(th['dim'], th['bg']))
        # the row of parts: a name and its waveform a side, grey where it is not playing
        for side in (0, 1):
            on = st['on'][side]; col = self.cols[side] if on else grey; name = self.names[side].upper()
            wn = ty.put(im, MARGIN if side == 0 else W - MARGIN, 340, name, 'cap', 30, col, anchor='l' if side == 0 else 'r', spacing=3)
            x0 = (MARGIN + wn + 22) if side == 0 else (W - MARGIN - wn - 22); sgn = 1 if side == 0 else -1; nb = int((W / 2 - 36 - (MARGIN + wn + 22)) // 8)
            for j in range(nb):
                f = i - j; v = float(self.level[side][f]) if (f >= 0 and (self.onL, self.onR)[side][f]) else 0.0; hgt = 2 + 15 * v * (0.55 + 0.45 * math.sin(j * 1.9 + side) ** 2)
                x = x0 + sgn * j * 8; d.rectangle((min(x, x + sgn * 3), 359 - hgt, max(x, x + sgn * 3), 359 + hgt), fill=col if v > 0 else grey)
        pic = self.skin.draw(i, st)
        rows, col, arrow = self.caption_at(i); digit = self.digit_at(i)
        if arrow:                                                               # the arrow at the one who never stopped
            pic = pic.copy(); x, y = self.skin.egg(i, st); y = max(110, y) - 14 - int(5 * math.sin(i / 3.0)); dx = -1 if x > PW / 2 else 1
            head = np.array([(x, y), (x + dx * 44, y - 8), (x + dx * 8, y - 44)], np.int32)
            cv2.line(pic, (x + dx * 86, y - 86), (x + dx * 12, y - 12), (0, 0, 0), 15, cv2.LINE_AA); cv2.polylines(pic, [head], True, (0, 0, 0), 9, cv2.LINE_AA)
            cv2.line(pic, (x + dx * 86, y - 86), (x + dx * 12, y - 12), (255, 255, 255), 7, cv2.LINE_AA); cv2.fillPoly(pic, [head], (255, 255, 255), cv2.LINE_AA)
        im.paste(Image.fromarray(pic), (0, SCENE_Y))
        if digit:
            m = ty.mask(digit, 'title', 220); x = W // 2 - (m.width - 4 * th['px']) // 2
            im.paste((0, 0, 0), (x + 6, SCENE_Y + 40 + 8), m); im.paste(tuple(th['ink']), (x, SCENE_Y + 40), m)
        # the caption: two centred rows under the panel, the last in the side's colour; one row sits between them
        y = SCENE_Y + PH + 58; size = 54; shout = th['case'] is None
        while max(ty.width(r_, 'cap', size) for r_ in rows) > W - 2 * MARGIN and size > 34: size -= 2
        if len(rows) == 1:
            loud = shout and rows[0].isupper(); ty.put(im, W / 2, y + 34, rows[0], 'title' if loud else 'cap', size + (8 if loud else 0), col, anchor='m')
        else:
            big = len(rows[1]) <= 5                                              # LEFT / RIGHT: the word is the instruction
            ty.put(im, W / 2, y, rows[0], 'cap', size, th['ink'], anchor='m'); ty.put(im, W / 2, y + 70, rows[1], 'title' if big else 'cap', size + (10 if big else 0), col, anchor='m')
        x1 = MARGIN + (W - 2 * MARGIN - 120) * (i + 1) / self.n
        d.line((MARGIN, 1512, x1, 1512), fill=tuple(col), width=3)
        return np.asarray(im)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; tw = int(os.environ.get('CQ_TILE', '360')); th_ = tw * H // W
            if self.skin_name == 'sprouts': self.skin.prepare(sorted(set(fs)))
            sheet = Image.new('RGB', (tw * len(fs), th_))
            for j, f in enumerate(fs): sheet.paste(Image.fromarray(self.frame(f)).resize((tw, th_), Image.LANCZOS), (tw * j, 0))
            sheet.save(out); getattr(self.skin, 'done', lambda: None)()
            if self.skin_name == 'sprouts': self.skin.done()
            print('sheet', out, K.record()['knobs'], self.n, 'frames', '%.1f-%.1f s' % (self.t0, self.t1), [(s['kind'], s['a'], s['b']) for s in self.sections], 'hits from', self.source, {k: len(v) for k, v in self.hits.items()}, self.gains); return
        if self.skin_name == 'sprouts': self.skin.prepare(list(range(0, self.n, Sprouts.HOLD)))
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 120 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait(); getattr(self.skin, 'done', lambda: None)()       # a 3D skin's Blender worker stops here
        if self.skin_name == 'sprouts': self.skin.done()
        wav = out[:-4] + '.wav'; self.sound(wav)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(wav)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['plan'] = dict(caption=self.caption, window=[round(self.t0, 2), round(self.t1, 2)], sections=[(s['kind'], s['a'], s['b']) for s in self.sections],
                                             sides=list(self.names), egg=self.egg_side, hits=self.source, lift_db={k: round(v, 1) for k, v in self.gains.items()})
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'], rec['plan'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 60.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
