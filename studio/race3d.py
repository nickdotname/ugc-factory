"""The clock, the picture and the sound shared by the 3D races of algorithm.races (sinksort, mazerun, downhill) and the
dominoes of physics.bounce.lab (2026-12-21, Dylan: "algo races could have some stronger formats").

A renderer plans everything in Python (the real run of each algorithm, step by step), puts it in a spec with one number
a frame (how many steps have been taken), and studio/animkit/skills/arena/arena.html draws it with three.js. Nothing in
the picture decides anything: a step on screen is a step in the plan."""
import json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
for p in (HERE, os.path.join(HERE, 'mathviz')): sys.path.insert(0, p)
FPS = 30
PALETTES = {    # four racers, told apart at a glance and by brightness too
    'neon': ['#2fa8ff', '#ff4d6d', '#37e08d', '#ffc23d'],
    'candy': ['#ff7ac2', '#53d6ff', '#ffd65a', '#a98bff'],
    'arcade': ['#3cf0b0', '#ff58d2', '#ff9a3c', '#5aa8ff'],
}


def _json(p):
    with open(p, encoding='utf-8') as fh: return json.load(fh)


class Clock:
    """The stretch of song a race runs over: starts on a bar line at or after t0, GO on beat `intro`, the finish on a
    bar line `race` beats later, then `hold` beats. bpos: the beat (from the start) of every frame."""
    def __init__(self, song_dir, t0, seconds=18.0, intro=4, hold_s=2.4):
        import beat as audio, soundfile as sf
        self.song_dir, self.slug = song_dir, os.path.basename(os.path.normpath(song_dir))
        s = self.song = _json(os.path.join(song_dir, 'song.json')); spb = 60.0 / s['tempo']; self.intro = intro
        self.hold = max(3, int(math.ceil(hold_s / spb)))
        self.race = max(int(math.ceil(9.0 / (4 * spb))) * 4, int(round((seconds - (intro + self.hold) * spb) / (4 * spb))) * 4)
        self.land = intro + self.race; nb = self.beats = self.land + self.hold
        dur = sf.info(os.path.join(song_dir, 'master.ogg')).duration
        last = math.floor((audio.beat_of_time(s, dur) - nb - 1) / 4) * 4
        b0 = max(0, min(int(math.ceil(audio.beat_of_time(s, t0) / 4.0 - 1e-6) * 4), last))
        self.ts, self.te = audio.time_of_beat(s, b0), audio.time_of_beat(s, b0 + nb); self.n = int(round((self.te - self.ts) * FPS))
        self.bpos = np.array([audio.beat_of_time(s, self.ts + i / FPS) - b0 for i in range(self.n)])
        self.go, self.end = self.frame(intro), self.frame(self.land)
        a = self.a = audio.load(self.slug, self.ts, self.te)
        self.kick = audio.hits(a['kicks'], self.n, 8.0) if len(a.get('kicks', [])) else np.zeros(self.n)
        self.snare = audio.hits(a['snares'], self.n, 9.0) if len(a.get('snares', [])) else np.zeros(self.n)
        self.credit = '\u266a %s \u2014 %s' % (s.get('title', self.slug), s.get('artist', 'Close Quarters'))

    def frame(self, beat): return int(np.searchsorted(self.bpos, beat - 1e-6))

    def ticks(self, total, slow=0.5):
        """Steps taken by every frame: none before GO, exactly `total` on the finish frame. The same number for every
        racer; the pace leans on the kicks, snares and downbeats, and the last stretch runs slower so it can be read."""
        b = self.bpos; w = 1 + 1.3 * self.kick + 0.8 * self.snare + 0.9 * np.exp(-6 * np.mod(b, 4.0))
        u = np.clip((b - self.intro) / self.race, 0, 1); w = w * np.clip(b - self.intro, 0, 1) * (1.2 - slow * u ** 2)
        w[self.end + 1:] = 0; w[:self.go] = 0; c = np.cumsum(w); c = c / max(c[self.end], 1e-9)
        return [round(float(x), 3) for x in np.minimum(c, 1) * total]

    def spec(self, seed, palette):
        r2 = lambda v: [round(float(x), 2) for x in v]
        return dict(n=self.n, dur=round(self.n / FPS, 4), go=self.go, land=self.end, bpos=r2(self.bpos), kick=r2(self.kick), snare=r2(self.snare), cols=PALETTES.get(palette, PALETTES['neon']), credit=self.credit, seed=seed % 100000)


def render(spec, song_dir, ts, out, frames=None, rec=None):
    """Draw the spec and lay the song under it. frames: a list of frame numbers for a contact sheet instead."""
    tmp = tempfile.mkdtemp(prefix='arena-'); vid = os.path.join(tmp, 'v.mp4'); sj = os.path.join(tmp, 'v.json')
    with open(sj, 'w', encoding='utf-8') as fh: json.dump(dict(spec=spec, dur=spec['dur'], out=vid), fh)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    cmd = [sys.executable, os.path.join(HERE, 'animkit', 'skills', 'arena', 'build_arena.py'), sj]
    if frames:
        r = subprocess.run(cmd + ['--snap', ','.join('%.4f' % (min(f, spec['n'] - 1) / FPS) for f in frames)], env=env, capture_output=True, text=True)
        import glob; from PIL import Image
        shots = sorted(glob.glob(os.path.join(tmp, '*.snaps', '*.png')))
        if not shots: sys.exit('snap failed:\n' + r.stdout[-2500:] + r.stderr[-2500:])
        ims = [Image.open(p).convert('RGB').resize((540, 960), Image.LANCZOS) for p in shots]
        sheet = Image.new('RGB', (540 * len(ims), 960))
        for j, im in enumerate(ims): sheet.paste(im, (540 * j, 0))
        sheet.save(out); shutil.rmtree(tmp, ignore_errors=True); print('sheet', out); return
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('3D render failed:\n' + r.stdout[-2500:] + r.stderr[-2500:])
    d = spec['dur']
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-ss', '%.4f' % ts, '-t', '%.4f' % d, '-i', os.path.join(song_dir, 'master.ogg'), '-map', '0:v', '-map', '1:a',
                        '-af', 'afade=t=in:d=0.02,afade=t=out:st=%.3f:d=0.35' % (d - 0.35), '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                        '-maxrate', '10M', '-bufsize', '20M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
    if rec is not None:
        with open(out[:-4] + '.json', 'w', encoding='utf-8') as fh: json.dump(rec, fh, ensure_ascii=False)
    print('done', out, rec and rec.get('knobs'))


def cli(plan):
    """plan(song_dir, seed, t0) -> (spec, ts, plan record)."""
    import knobs as K
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; w = os.environ.get('CQ_WINDOW')
    spec, ts, info = plan(song_dir, seed, float(w.split(',')[0]) if w else 23.0)
    fr = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')] if '--frames' in sys.argv else None
    if fr: print(json.dumps(info)[:900], spec['n'], 'frames, go', spec['go'], 'land', spec['land'])
    render(spec, song_dir, ts, out, fr, dict(K.record(), plan=dict(info, t0=round(ts, 3), t1=round(ts + spec['dur'], 3))))
