#!/usr/bin/env python3
"""What if it kept going? One question, a number that climbs, a street that reacts more each bar (style `escalate`).

    python studio/escalate_video.py SONG_DIR SEED OUT.mp4          (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/escalate_video.py SONG_DIR SEED SHEET.png --frames 0,90,200

After a reel Dylan sent on 2026-12-16 as "the good standard of how much going on and quality for @what.if.town" ("What
if you were 1 trillion times heavier?", 48 s, 47K likes): a stylised low-poly person on a bench in a busy New York street,
the question in a big serif over the lower middle, then a HUD mid-left (small spaced capitals saying what is being
measured, a huge serif counter climbing all the time, the target under it) and one italic sentence at the bottom that
changes with each stage, each stage a real comparison and a bigger physical reaction of the world, the camera never still,
a payoff at the end. Ours is about music (the page's niche): streams and what they pay, a speaker turned up past what air
can carry, a beat that gets ten times faster every bar, every listener turning up on the street. `set: band` is the
close__quarters version: the band (their sprouts) playing on the corner and the song itself as the subject.

The picture is Cycles (studio/planet/escalate.py): one street built once per video and changed frame by frame. The words
are drawn here at full size. Stages cut on bar lines; the counter is exactly the stage's number at its cut and climbs
log-linearly between cuts (a story that grows "every bar" grows by its factor at every bar line).
Knobs (studio/knobs.py): story (the freshness subject), set (whatif | band: only forced, band only on the band's own
accounts), grade (day | gold).
Exits 3 (no video) where Blender's Python module is missing or the song is too short for the story.
"""
import importlib.util, json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
LW, LH = 360, 640                  # Cycles draws at a third of the size; scaled up with Lanczos and sharpened
HOLD = 2                           # each picture is held for two frames (15 a second)
MAX_SEC = 20.0                     # the page's clips are short: a story that needs more bars than this loses middle stages
FONTS = os.path.join(REPO, 'fonts')
NOTES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def note(hz):
    """The nearest note to a frequency (A4 = 440 Hz), e.g. 'G#3'."""
    m = int(round(69 + 12 * math.log2(hz / 440.0))); return '%s%d' % (NOTES[m % 12], m // 12 - 1)


def num(v):
    """A count as people write it: 1,000 / 82,500 / 4.1 (below ten, one decimal)."""
    if v < 10 and abs(v - round(v)) > 0.05: return '%.1f' % v
    return '{:,}'.format(int(round(v)))


def usd(v):
    return '$%.2f' % v if v < 10 else '${:,}'.format(int(round(v)))


# ---------------------------------------------------------------------------------------------------------- the stories
# A story: q (the question, per set; '\n' splits its two lines), unit (what the counter is), label (the small capitals
# over the counter, from the counter's value: see fields()), target (the small line under it: where it is going),
# start (the counter's first value), and stages: v (the counter at the stage's cut), pieces (what the street does,
# studio/planet/escalate.py), caption (one sentence; {fields} filled from v), crowd (people on the street by then), shot.
# A story with `per_bar` grows by that factor at every bar line and gives each stage's `bar` instead of `v`.
# The facts the captions use (checked 2026-12-16):
#  - streams pay rights holders about $0.004 each on average (Spotify's published ~$0.003-0.005 per stream; the same rate
#    the page already uses on screen, tests/test_town.py). Who gets it: the owner of the master recording (a label, or
#    the artist if independent) takes the recording share.
#  - 1,000,000,000 streams against ~8.2 billion people alive (UN World Population Prospects 2024 for 2026): one in eight.
#  - dB: 94 dB SPL is a sound pressure of 1 pascal (the calibrator level), a loud small speaker at 1 m. Power x N adds
#    10*log10(N) dB. A thunderclap overhead is ~120 dB, a jet engine at ~30 m ~140 dB (the usual reference tables).
#    194 dB is a pressure swing as large as the atmosphere itself (101 kPa): the loudest undistorted sound air can carry;
#    past it the wave is a shock. 184 dB is 32 kPa = 4.6 psi.
#  - perceived loudness doubles for roughly every +10 dB (Stevens' sone scale), so "twice as loud every bar" is +10 dB a
#    bar. ~110 dB is the front of a rock show, 120 dB the threshold of discomfort, ~130 dB the threshold of pain,
#    eardrums can rupture from ~150-160 dB.
#  - hits closer than ~1/20 s apart stop being heard as separate hits and fuse into a pitch (about 20 Hz, the bottom of
#    hearing); the top of adult hearing is ~20,000 Hz.
#  - capacities: Bowery Ballroom 575, Terminal 5 3,000, Madison Square Garden ~20,000 for concerts, MetLife Stadium
#    82,500; Times Square holds about a million people on New Year's Eve (NYPD / Times Square Alliance estimates).
STORIES = {
    'streams': dict(
        q={'whatif': 'What if your song got\n1 billion streams in a day?', 'band': 'What if {title} got\n1 billion streams in a day?'},
        unit='streams', label='PAID OUT: {usd}', target='1,000,000,000: ONE STREAM FOR EVERY 8 PEOPLE ALIVE', start=1,
        stages=[dict(v=1e3, pieces=['nod'], shot='hero', caption='A thousand plays pays about $4. One coffee.'),
                dict(v=1e5, pieces=['dance'], shot='street', caption='$400. The whole block starts moving.'),
                dict(v=1e7, pieces=['phones', 'crowd'], crowd=60, shot='crane', caption='$40,000. A crowd forms. Phones come out.'),
                dict(v=2e8, pieces=['cash'], crowd=60, shot='wide', caption='$800,000 by tonight. It starts raining money.'),
                dict(v=5e8, pieces=['windows'], crowd=60, shot='street', caption='Half a billion. Every window on the street is playing it.'),
                dict(v=1e9, pieces=['confetti', 'stop'], crowd=60, shot='pull', caption='$4 million. Most of it goes to whoever owns the master.')]),
    'speaker': dict(
        q={'whatif': 'What if your speaker got\n10 billion times louder?'},
        unit='power', label='YOUR SPEAKER: {db} DB', target='10,000,000,000x: THE LOUDEST SOUND AIR CAN CARRY', start=1,
        stages=[dict(v=10, pieces=['nod'], shot='hero', caption='104 dB. Club loud. The whole street turns round.'),
                dict(v=1e3, pieces=['ears'], shot='wide', caption='124 dB, louder than a thunderclap. Hands over ears.'),
                dict(v=1e5, pieces=['alarm'], shot='street', caption='144 dB, a jet engine up close. Every car alarm goes off.'),
                dict(v=1e7, pieces=['shatter'], shot='shops', caption="164 dB. The shop windows can't take it."),
                dict(v=1e9, pieces=['blown'], shot='crane', caption='184 dB: 4.6 psi, a blast wave. People go flying.'),
                dict(v=1e10, pieces=['shock', 'flash'], shot='top', caption="194 dB, the loudest sound air can carry. Past this it's a shockwave.")]),
    'loud': dict(
        q={'whatif': 'What if your song got\ntwice as loud every bar?', 'band': 'What if {title} got\ntwice as loud every bar?'},
        unit='loud', label='ON THE STREET: {db} DB', target='676x: 194 DB, THE LOUDEST SOUND AIR CAN CARRY', start=1, per_bar=2.0,
        stages=[dict(bar=1, pieces=['dance', 'crowd'], crowd=50, shot='hero', caption='110 dB, the front row of a rock show. The street comes over.'),
                dict(bar=2, pieces=['ears'], shot='wide', caption='120 dB, a thunderclap overhead. Hands go over ears.'),
                dict(bar=3, pieces=['alarm'], shot='street', caption='130 dB, the threshold of pain. Every car alarm goes off.'),
                dict(bar=4, pieces=['shatter'], shot='shops', caption='140 dB, a jet engine up close. The shop windows burst.'),
                dict(bar=6, pieces=['blown'], shot='crane', caption='160 dB. Eardrums can burst. The air throws people back.'),
                dict(bar=8, pieces=['shock'], shot='top', caption='180 dB. Every kick is a pressure wave.'),
                dict(bar=9, pieces=['flash'], shot='pull', caption='190 dB and rising. At 194, sound turns into a shockwave.')], reach=676),
    'tempo': dict(
        q={'whatif': 'What if your beat got\n10 times faster every bar?', 'band': 'What if {title} got\n10 times faster every bar?'},
        unit='tempo', label='THE BEAT: {bpm} BPM', target='', start=1, per_bar=10.0, computed=True),
    'crowd': dict(
        q={'whatif': 'What if every listener\nshowed up on your street?'},
        unit='people', label='LISTENERS ON YOUR STREET', target='1,000,000: TIMES SQUARE ON NEW YEAR\'S EVE', start=1,
        stages=[dict(v=575, pieces=['crowd', 'nod'], crowd=30, shot='wide', caption='575 people. Bowery Ballroom is sold out.'),
                dict(v=3000, pieces=['dance'], crowd=70, shot='street', caption="3,000. That's Terminal 5, packed."),
                dict(v=20000, pieces=['stop', 'phones'], crowd=110, shot='crane', caption='20,000, a sold-out Madison Square Garden. Traffic stops.'),
                dict(v=82500, pieces=['confetti'], crowd=140, shot='top', caption='82,500. Every seat in MetLife Stadium.'),
                dict(v=1e6, pieces=['windows'], crowd=140, shot='pull', caption="A million. Times Square on New Year's Eve.")]),
}
SETS = ('whatif', 'band')
SHOT_FOR = {'nod': 'hero', 'dance': 'street', 'spin': 'wide', 'ears': 'hero', 'still': 'pull', 'crowd': 'crane', 'phones': 'wide',
            'cash': 'low', 'windows': 'street', 'confetti': 'pull', 'stop': 'street', 'alarm': 'street', 'shatter': 'shops',
            'blown': 'crane', 'shock': 'top'}
GRADES = {'day': dict(warm=1.0, sat=1.12, lift=0.0), 'gold': dict(warm=1.08, sat=1.18, lift=0.02)}


def tempo_stages(bpm):
    """The tempo story for a song: ten times faster every bar until no one can hear it. Every caption is computed from
    the song's own tempo (a doubling claim at another tempo would be false)."""
    out = []; k = 0
    while True:
        k += 1; b = bpm * 10 ** k; hz = b / 60.0
        if hz < 16: cap, pcs, shot = '{bpm} BPM. {hz} hits a second. Nobody can dance to this.', ['dance', 'spin'], 'street'
        elif hz < 100: cap, pcs, shot = '{bpm} BPM: {hz} hits a second. They blur into one low hum.', ['dance', 'spin'], 'street'
        elif hz < 1000: cap, pcs, shot = '{bpm} BPM. The kick drum is a note now: {note}.', ['ears'], 'hero'
        elif hz < 20000: cap, pcs, shot = '{bpm} BPM. A thin, high {note} whine.', ['alarm'], 'wide'
        else: cap, pcs, shot = '{bpm} BPM. Past 20,000 Hz: no human can hear it.', ['still'], 'crane'
        out.append(dict(bar=k, pieces=pcs, caption=cap, shot=shot))
        if hz >= 20000 or k > 6: break
    out.append(dict(bar=k + 1, pieces=['windows'], shot='pull', caption='The song is still playing. Nobody on the street can hear it.'))
    return out


def fields(story, v, song):
    """What a label or a caption can say about the counter's value v."""
    f = dict(v=num(v))
    u = story['unit']
    if u == 'streams': f['usd'] = usd(v * 0.004)
    if u == 'power': f['db'] = '%d' % round(94 + 10 * math.log10(max(v, 1e-9)))
    if u == 'loud': f['db'] = '%d' % round(100 + 10 * math.log2(max(v, 1e-9)))
    if u == 'tempo':
        b = song['tempo'] * v; hz = b / 60.0
        f.update(bpm=num(b), hz=num(hz), note=note(hz) if hz >= 16 else '')
    return f


def counter_text(story, v):
    return num(v) if story['unit'] in ('streams', 'people') else num(v) + 'x'


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.seed = seed
        r = random.Random(seed)
        self.set = K.pick('set', list(SETS), r, weights=[1, 0])                 # band only when nightly forces it (its own accounts)
        names = sorted(n for n, s in STORIES.items() if self.set in s['q'])
        self.name = K.pick('story', names, r)
        self.grade = K.pick('grade', sorted(GRADES), r)
        self.song = json.load(open(os.path.join(song_dir, 'song.json')))
        st = dict(STORIES[self.name]); self.story = st
        if st.get('computed'): st['stages'] = tempo_stages(self.song['tempo'])
        self.question = st['q'][self.set].format(title=self.song.get('title', self.slug))
        # the stretch: start on a downbeat, as many bars as the story needs (within the window if it can, else longer)
        spb = 60.0 / self.song['tempo']; bar = 4 * spb; self.bar = bar
        b0 = math.ceil(audio.beat_of_time(self.song, t0) / 4 - 1e-6) * 4; t0 = audio.time_of_beat(self.song, b0)
        intro = 1 if bar >= 1.6 else 2
        stages = [dict(s) for s in st['stages']]
        if st.get('per_bar'):
            tail = 1.0 if 'flash' not in stages[-1]['pieces'] else math.log(st['reach'], st['per_bar']) - stages[-1]['bar']
            while (intro + stages[-1]['bar'] + tail) * bar > MAX_SEC + 3 and len(stages) > 2:    # a slow song: end on an earlier stage
                stages.pop(); tail = 1.0
            bars_at = [intro + s['bar'] for s in stages]
            for s in stages: s['v'] = st['per_bar'] ** s['bar']
            total = bars_at[-1] + tail
        else:
            avail = max(len(stages) + intro, int(min(max(t1 - t0, 10.0), MAX_SEC) / bar))
            while intro + len(stages) > avail and len(stages) > 2: stages.pop(len(stages) // 2)
            spare = avail - intro - len(stages); n = len(stages)
            lens = [1] * n
            order = sorted(range(n), key=lambda k: (k != n - 1, -len(stages[k]['caption'])))   # the payoff first, then the longest lines
            for k in order:
                if spare <= 0: break
                lens[k] += 1; spare -= 1
            bars_at = [intro + sum(lens[:k]) for k in range(n)]; total = intro + sum(lens)
        end_t = t0 + total * bar
        self.t0, self.t1 = t0, end_t
        a = audio.load(self.slug, t0, end_t); self.a = a
        self.n = n = a['n'] // HOLD * HOLD
        dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', os.path.join(song_dir, 'master.ogg')], capture_output=True, text=True).stdout.strip() or 0)
        if dur and end_t > dur - 0.2: print('not rendered: the song ends before the story does'); sys.exit(3)
        tb = lambda b: audio.time_of_beat(self.song, b0 + 4 * b) - t0                      # seconds from the start of bar b (fractions allowed)
        self.cut_t = [tb(b) for b in bars_at]; self.intro_t = tb(intro)
        for k, s in enumerate(stages):
            s.setdefault('shot', SHOT_FOR.get(next((p for p in s['pieces'] if p in SHOT_FOR), 'nod'), 'hero'))
            s['t0'] = self.cut_t[k]; s['t1'] = self.cut_t[k + 1] if k + 1 < len(stages) else n / FPS
            s['text'] = s['caption'].format(**fields(st, s['v'], self.song))
        if not st.get('target'):
            last = stages[-1]; st['target'] = '%sx: %s' % (num(last['v']), 'PAST WHAT ANYONE CAN HEAR' if st['unit'] == 'tempo' else '')
        self.stages = stages
        if st.get('per_bar'):                                                   # exactly x per_bar at every bar line from the intro's end, on to the end
            top = st['reach'] if st.get('reach') else stages[-1]['v']           # it climbs to the story's end, then holds
            last = intro + math.log(top, st['per_bar'])
            self.knots = [(tb(intro + j), j * math.log(st['per_bar'])) for j in range(0, int(math.floor(last - intro)) + 1)] + [(tb(last), math.log(top))]
        else:
            self.knots = [(self.intro_t - 0.5 * spb, math.log(st['start']))] + [(s['t0'], math.log(s['v'])) for s in stages]
        self.beats_t = [(f / FPS) for _b, f in a['beats']]
        self.kick = audio.hits(a['kicks'], n, 6.0)
        self.caption = self.question.replace('\n', ' ')
        self.credit = '%s · %s' % (self.song.get('title', self.slug), self.song.get('artist', 'Close Quarters'))
        self._fonts()
        self._tmp = None

    # ---- the numbers
    def value(self, t):
        """The counter at t seconds: log-linear between the knots, held after the last."""
        ks = self.knots
        if t <= ks[0][0]: return math.exp(ks[0][1])
        for (ta, la), (tb, lb) in zip(ks, ks[1:]):
            if t <= tb: return math.exp(la + (lb - la) * (t - ta) / max(1e-6, tb - ta))
        return math.exp(ks[-1][1])

    def stage_at(self, t):
        return max([k for k, s in enumerate(self.stages) if s['t0'] <= t + 1e-6], default=-1)

    # ---- type
    def _fonts(self):
        def serif(size, opsz, wght, italic=False):
            f = ImageFont.truetype(os.path.join(FONTS, 'Fraunces-Italic.ttf' if italic else 'Fraunces.ttf'), size)
            f.set_variation_by_axes([opsz, wght, 30, 0]); return f
        self.serif = serif
        self.f_q = serif(96, 144, 520); self.f_label = serif(34, 9, 640); self.f_target = serif(25, 9, 600)
        self.f_cap = serif(56, 72, 430, True)
        self.f_credit = ImageFont.truetype(os.path.join(FONTS, 'Figtree.ttf'), 28)
        self._ctr = {}

    def counter_font(self, s):
        size = 188
        while size > 80:
            if size not in self._ctr: self._ctr[size] = self.serif(size, 144, 380)
            if self._ctr[size].getlength(s) <= 920: return self._ctr[size]
            size -= 8
        return self._ctr.get(size) or self.serif(size, 144, 380)

    @staticmethod
    def spaced(d, xy, s, font, fill, track):
        x, y = xy
        for ch in s:
            d.text((x, y), ch, font=font, fill=fill); x += font.getlength(ch) + track
        return x

    @staticmethod
    def wrap(s, font, width):
        out, cur = [], ''
        for w in s.split():
            t = (cur + ' ' + w).strip()
            if font.getlength(t) > width and cur: out.append(cur); cur = w
            else: cur = t
        return out + [cur]

    @classmethod
    def balance(cls, s, font, width):
        """Rows no wider than width, as even as they can be (no word left alone on the last row)."""
        rows = cls.wrap(s, font, width)
        if len(rows) != 2: return rows
        ws = s.split(); best = min(range(1, len(ws)), key=lambda k: max(font.getlength(' '.join(ws[:k])), font.getlength(' '.join(ws[k:]))))
        return [' '.join(ws[:best]), ' '.join(ws[best:])]

    def words(self, i):
        """The type for frame i on a transparent layer, and its shadow."""
        t = i / FPS; L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
        fl = self.flash(t); ink = tuple(int(255 - 235 * fl) for _ in range(3))
        # the question: whole on frame 0, gone as the HUD comes in
        qa = 1.0 if t < self.intro_t - 0.25 else max(0.0, 1 - (t - (self.intro_t - 0.25)) / 0.3)
        if qa > 0:
            lines = self.question.split('\n'); y = 1090 - 58 * (len(lines) - 1)
            for ln in lines:
                f = self.f_q
                while f.getlength(ln) > 960: f = self.serif(f.size - 4, 144, 520)
                d.text((W / 2, y), ln, font=f, fill=(255, 255, 255, int(255 * qa)), anchor='mm'); y += 116
        # the HUD, mid-left
        ha = min(1.0, max(0.0, (t - (self.intro_t - 0.5 * 60 / self.song['tempo'])) / 0.25))
        if ha > 0:
            v = self.value(t); a = int(255 * ha); x0 = 74
            lab = self.story['label'].format(**fields(self.story, v, self.song))
            self.spaced(d, (x0, 708), lab, self.f_label, (*ink, a), 5)
            s = counter_text(self.story, v); f = self.counter_font(s)
            d.text((x0 - 6, 748), s, font=f, fill=(*ink, a))
            tgt = self.story['target']
            for k, row in enumerate(self.wrap(tgt, self.f_target, 760)[:2]):
                self.spaced(d, (x0, 984 + 34 * k), row, self.f_target, (*ink, int(a * 0.86)), 3)
        # the caption: one sentence per stage, coming in with the cut
        k = self.stage_at(t)
        if k >= 0:
            s = self.stages[k]; u = t - s['t0']; ca = min(1.0, u / 0.18)
            rows = self.balance(s['text'], self.f_cap, 900); y = 1352 - 34 * (len(rows) - 1) + 14 * (1 - min(1.0, u / 0.25))
            for row in rows:
                d.text((W / 2, y), row, font=self.f_cap, fill=(*ink, int(255 * ca)), anchor='mm'); y += 68
        d.text((W / 2, 1500), self.credit.lower(), font=self.f_credit, fill=(*tuple(int(c * 0.86) for c in ink), int(200 * max(qa, ha))), anchor='mm')
        sh = L.split()[3].filter(ImageFilter.GaussianBlur(9))
        return L, sh

    def flash(self, t):
        """0..1, the white the payoff fades into (a story whose last stage has the `flash` piece)."""
        last = self.stages[-1]
        if 'flash' not in last['pieces']: return 0.0
        a = last['t0'] + 0.35 * (last['t1'] - last['t0'])
        return max(0.0, min(1.0, (t - a) / max(0.3, last['t1'] - a - 0.15))) ** 1.5

    # ---- Blender
    def plan(self, frames):
        pieces = [dict(t0=s['t0'], t1=s['t1'], pieces=[p for p in s['pieces'] if p != 'flash'], shot=s['shot'], crowd=s.get('crowd', 0)) for s in self.stages]
        pieces.insert(0, dict(t0=-1.0, t1=self.stages[0]['t0'], pieces=[], shot='open', crowd=0))     # the question: the street as it is
        return dict(w=LW, h=LH, seed=self.seed, samples=int(os.environ.get('CQ_ESC_SAMPLES', '5')), set=self.set, stages=pieces,
                    beats=self.beats_t, frames=[dict(i=i, t=i / FPS, kick=float(self.kick[min(i, self.n - 1)])) for i in frames])

    def blender(self, frames):
        if importlib.util.find_spec('bpy') is None: print('not rendered: no bpy (Blender as a Python module) on this host'); sys.exit(3)
        self._tmp = tempfile.mkdtemp(prefix='escalate_')
        json.dump(self.plan(frames), open(os.path.join(self._tmp, 'plan.json'), 'w'))
        log = open(os.path.join(self._tmp, 'blender.log'), 'w')
        p = subprocess.run([sys.executable, os.path.join(HERE, 'planet', 'escalate.py'), os.path.join(self._tmp, 'plan.json'), self._tmp], stdout=log, stderr=subprocess.STDOUT)
        if p.returncode: print(open(os.path.join(self._tmp, 'blender.log')).read()[-2000:]); sys.exit('escalate: Blender failed')

    def picture(self, i, keep=False):
        k = i // HOLD * HOLD if not self._sheet else i
        if getattr(self, '_last', (None,))[0] != k:
            p = os.path.join(self._tmp, 'f%05d.png' % k); im = Image.open(p).convert('RGB')
            if not self._sheet: os.remove(p)
            big = im.resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2.2, percent=70, threshold=2))
            self._last = (k, big)
        return self._last[1]

    def frame(self, i):
        t = i / FPS; g = GRADES[self.grade]
        arr = np.asarray(self.picture(i), np.float32) / 255.0
        grey = arr.mean(-1, keepdims=True); arr = grey + (arr - grey) * g['sat']
        arr[..., 0] *= g['warm']; arr[..., 2] /= g['warm']
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32) if not hasattr(self, '_vig') else (None, None)
        if not hasattr(self, '_vig'):
            r2 = ((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2; self._vig = (1 - 0.35 * np.clip(r2, 0, 1) ** 1.3)[..., None]
        arr = arr * self._vig + g['lift']
        fl = self.flash(t)
        if fl: arr = arr * (1 - fl) + fl
        img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
        L, sh = self.words(i)
        shadow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); shadow.putalpha(sh.point(lambda v: int(v * (0.55 - 0.5 * fl))))
        img.paste(shadow, (3, 5), shadow); img.paste(L, (0, 0), L)
        return np.asarray(img)

    # ---- out
    def render(self, out):
        self._sheet = None
        if '--frames' in sys.argv:
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; self._sheet = fs
            self.blender(sorted(set(fs)))
            ims = [Image.fromarray(self.frame(f)).resize((360, 640), Image.LANCZOS) for f in fs]
            if os.environ.get('CQ_FULL'):
                for f in fs: Image.fromarray(self.frame(f)).save(out[:-4] + '_f%d.png' % f)
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); shutil.rmtree(self._tmp, ignore_errors=True)
            print('sheet', out, K.record()['knobs'], self.n, 'frames; cuts', [round(s['t0'], 2) for s in self.stages]); return
        self.blender(list(range(0, self.n, HOLD)))
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait(); shutil.rmtree(self._tmp, ignore_errors=True)
        song = out[:-4] + '.song.m4a'; aud = out[:-4] + '.m4a'
        audio.audio_clip(self.slug, self.t0, self.t0 + self.n / FPS, song)
        try:                                                                  # a whoosh into every stage, a thud under the physical ones, a boom on the payoff
            sys.path.insert(0, os.path.join(HERE, 'lowpoly')); import sfx
            cuts = [int(round(s['t0'] * FPS)) for s in self.stages]
            heavy = [int(round(s['t0'] * FPS)) for s in self.stages if set(s['pieces']) & {'alarm', 'shatter', 'blown', 'shock', 'stop', 'cash'}]
            sfx.mix(song, dict(cuts=cuts[:-1], hits=heavy, payoff=cuts[-1]), FPS, aud, seed=self.seed, duck_db=-4.0)
        except Exception as e:
            print('escalate: no effects (%s)' % e); shutil.copy(song, aud)
        os.remove(song)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['plan'] = dict(caption=self.caption, stages=[dict(t=round(s['t0'], 3), v=s['v'], text=s['text']) for s in self.stages])
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 46.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
