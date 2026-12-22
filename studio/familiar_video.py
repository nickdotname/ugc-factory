#!/usr/bin/env python3
"""retro.vibes.arcade, style `familiar` (2026-12-17, after a reel Dylan sent: one held PS2 shot, a rooftop at dusk, "this
feels familiar..."): ONE place from the retro sets (studio/listen/rooms.py: a bedroom with a record player, a record
store, a stoop or a basketball court with a boombox, a night bus or a park bench, a car in the rain or on a sunset
highway, a diner with a jukebox, a bedroom floor with a handheld), held for the whole clip with a slow camera drift
pulled wider than in `listen`, the song itself (no device processing), and one small line in the middle.

    python studio/familiar_video.py SONG_DIR SEED OUT.mp4            (CQ_WINDOW="t0,t1")
    python studio/familiar_video.py SONG_DIR SEED SHEET.png --frames 20,140,250

Knobs: film (held: that; burst: twelve places on the beat, then one held, 2026-12-21), set (the place's set), light (night / golden / snow), line (the caption on screen)."""
import json, math, os, random, sys
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import listen_video as L
from listen_video import audio, K, fx, ps2look, FPS, W, H

LINES = ['this feels familiar...', "you've been here before...", 'remember this?', 'it was always summer here...',
         'some places only exist in memory...', 'it felt like this forever...']
SETS = ['rooftop']                      # the wide places built for this style; more to come (mall, cul-de-sac, boardwalk, arcade)
MAX_SEC = 16.0


class Familiar(L.Video):
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.song_dir = song_dir; self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json'))); self.song = song
        self.mode = 'familiar'; self.bars = 0; self.hud = 'none'; self.count = 1
        st = K.pick('set', SETS, r)
        self.light = K.pick('light', ['night', 'golden', 'snow'], r, weights=[3, 3, 1])
        self.grade = 'sa'
        self.line = K.pick('line', LINES, r, weights=[4] + [1] * (len(LINES) - 1))
        b0 = int(math.ceil(audio.beat_of_time(song, t0) / 4.0 - 1e-6) * 4)
        self.ts = audio.time_of_beat(song, b0)
        b1 = b0
        while audio.time_of_beat(song, b1 + 4) <= min(t1, self.ts + MAX_SEC) + 0.05: b1 += 4
        if audio.time_of_beat(song, b1) - self.ts < 8.0: print('not rendered: under 8 s of whole bars'); sys.exit(3)
        self.te = audio.time_of_beat(song, b1); self.n = n = int(round((self.te - self.ts) * FPS)); self.t0, self.t1 = self.ts, self.te
        self.sections = [dict(dev=st, start=0, end=n, shot=r.randrange(2), place=r.choice(L.PLACES.get(st, [''])), wide=r.uniform(1.6, 2.2),
                              t0=self.ts, t1=self.te)]
        self.title = song.get('title', self.slug); self.credit = ''
        self.f_line = ImageFont.truetype(os.path.join(L.REPO, 'fonts', 'DejaVuSansMono-Bold.ttf'), 40)
        self.sound()
        self.post = ps2look.Post(bloom=0.75, thr=0.6, trails=0.35, bits=6, **L.GRADES[self.grade])
        self.curves = {}

    def sound(self):
        m = os.path.join(self.song_dir, 'master.ogg'); info = sf.info(m); sr = self.sr = info.samplerate
        y, _ = sf.read(m, start=int(self.ts * sr), stop=int(self.te * sr), dtype='float32', always_2d=True)
        if y.shape[1] == 1: y = np.repeat(y, 2, 1)
        fi, fo = int(0.05 * sr), int(0.6 * sr); y[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]; y[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
        self.audio = y
        self.bands, self.rms = fx.bands(y, sr, FPS, self.n)
        a = audio.load(self.slug, self.ts, self.te)
        self.kick = audio.hits(a['kicks'], self.n, 7.0) if len(a.get('kicks', [])) else np.zeros(self.n)
        self.beat = np.array([audio.beat_of_time(self.song, self.ts + i / FPS) - audio.beat_of_time(self.song, self.ts) for i in range(self.n)])

    def start_blender(self, frames=None):
        super().start_blender(frames)
        p = os.path.join(self.tmp, 'plan.json'); plan = json.load(open(p))
        plan['sections'][0]['wide'] = self.sections[0]['wide']; json.dump(plan, open(p, 'w'))
        # the render process already read the plan in super(): restart it with the wide shot in
        self.p.kill(); self.p.wait()
        import subprocess
        self.p = subprocess.Popen([sys.executable, os.path.join(HERE, 'listen', 'render.py'), p, self.tmp], stdout=subprocess.PIPE, stderr=self.log, text=True, bufsize=1)

    def small(self, i, raw):
        if i == 0: self.post.reset()
        return self.post(raw).copy()

    def words(self, big, i):
        im = Image.fromarray(big); d = ImageDraw.Draw(im)
        a = min(1.0, i / (FPS * 0.6))                                            # fades in over the first half second
        col = tuple(int(255 * a + 0 * (1 - a)) for _ in range(3))
        d.text((W / 2, H * 0.53), self.line, font=self.f_line, fill=col, anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
        return np.asarray(im)

    def render(self, out):
        super().render(out)
        if os.path.exists(out[:-4] + '.json'):
            j = json.load(open(out[:-4] + '.json')); j['plan'] = dict(caption=self.line, place=self.sections[0]['place'])
            json.dump(j, open(out[:-4] + '.json', 'w'))


# ---- film `burst` (2026-12-21): the held rooftop is one dark still for 13 s (57-72% skip). Twelve places nobody has been to and
# everybody remembers, one a beat, somebody small with their back to us in each, and then it stops in one of them. Drawn by
# nostalgia.html's `pick` sets (onenight_video.py): a scout's note that a page's 6.6 s run of places did 45K against its usual 9K.
BURST = ['po_a', 'p_curb', 'ma_a', 'p_porch', 'tr_a', 'p_level', 'th_a', 'ma_b', 'p_flies', 'po_b', 'tr_b', 'p_cook', 'th_b', 'p_all', 'p_sick']
STOP = ['po_a', 'ma_a', 'th_a', 'tr_a']
BURST_LINES = [("you've been to one of these", 'this one'), ('which one did you dream about?', 'this one'), ('nobody took you here. you remember it anyway.', 'especially this one'),
               ('you were small in one of these', 'this one')]


def burst(song_dir, seed, t0, out):
    import onenight_video as N
    r = random.Random('burst:%d' % seed)
    with open(os.path.join(song_dir, 'song.json')) as f: song = json.load(f)
    stop = K.pick('set', STOP, r); a, b = BURST_LINES[r.randrange(len(BURST_LINES))]
    bt = [x for x in song.get('beat_times') or [] if x >= t0 - .05]
    if len(bt) < 30: print('not rendered: no beats'); sys.exit(3)
    t0 = bt[0]; step = 1
    while bt[step] - bt[0] < .44: step += 1                                   # a place never flashes by faster than ~2 a second
    cuts = [round(x - t0, 3) for x in bt[::step]][:13]; d = round(cuts[12] + 5.2, 3)
    names = [n for n in BURST if n != stop]; kind = lambda n: n[:2] if n[0] != 'p' or n[:2] == 'po' else n      # po_ / ma_ / tr_ / th_ are one place each
    for _ in range(400):                                                       # the brightest first, and never the same place twice running
        r.shuffle(names)
        if names[0] in ('po_a', 'ma_a', 'th_a', 'p_curb') and all(kind(a) != kind(b) for a, b in zip(names, names[1:12] + [stop])): break
    shots = [dict(t0=cuts[i], t1=round(cuts[i] + 2.75, 3), shot=names[i], line=a) for i in range(12)] + [dict(t0=cuts[12], t1=d, shot=stop, line=b)]
    sp = dict(mode='pick', duo=K.pick('duo', ['santa', 'elf'], r), song='\u266a %s \u2014 %s' % (song.get('title', ''), song.get('artist', 'Close Quarters')), dur=d, shots=shots, grid=None)
    N.finish(sp, [('click', c, .35) for c in cuts[1:12]] + [('chime', cuts[12], .6)], song_dir, t0, d, os.path.abspath(out), dict(film='burst', line=a))


if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (23.0, 47.0)
    if K.pick('film', ['held', 'burst'], random.Random('film:%d' % seed)) == 'burst': burst(song_dir, seed, t0, out); sys.exit(0)
    Familiar(song_dir, seed, t0, t1).render(out)
