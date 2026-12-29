#!/usr/bin/env python3
"""The session as a city (dylancantor23, style `songcity`, 2026-12-22; live 2026-12-23).

    python studio/songcity_video.py SONG_DIR SEED OUT.mp4            (CQ_WINDOW="t0,t1": where nightly wants it)
    python studio/songcity_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

Every building is one track of the song's Ableton session and every window is one hit of that track: a floor is a bar, the
sixteen places on a floor are its sixteenth notes, so a facade is that track's real pattern. The city hangs together with
the sound: all of it for a bar, a power cut, then the drums' quarter alone, the bass's, the melody's, and everything.
The camera drives one lap of the ring road through the quarters, each gate passed on the bar line its part comes in,
and climbs back to where it began, so the video loops.

What may be said on screen, and where it is read from (studio/songs/<slug>/project_hits.json, made by als_hits.py and
project_sync.py from the project file):
- "every building is a track": one building a track that is switched on in the project and has a note or a sound in it.
- the names on the roofs are the tracks' own names, less Live's bracketed dates and freeze marks.
- "every window is a hit": MIDI notes, and attacks found in the audio clips. A floor is a bar of the project.
- the taller a building, the more hits its track has in the whole song.
- a building stands in a quarter only when its track's role says so (its name, or its hits landing on that stem); a
  track that cannot be placed stands behind the others with no sign of what it is, and lights with the full mix only.
Nothing is said about who played, programmed or mixed anything.

The sound is the song's own stems, added up (studio/hifi.py: separated for this stretch), then the master.
Knobs: sky (night | gold | snow), lap (left | right), ask (the words on frame 0)."""
import json, math, os, random, re, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, 'mathviz')): sys.path.insert(0, p)
import knobs as K

FPS, SR = 30, 44100
SKIES = ['night', 'gold', 'snow']
ASKS = {'track': ['every building is', 'a track in this song'], 'song': ['this whole city', 'is one song'], 'wait': ['this city is a song.', 'wait for all of it']}
DISTRICT = {'kick': 'DRUMS', 'snare': 'DRUMS', 'hats': 'DRUMS', 'drums': 'DRUMS', 'bass': 'BASS', 'melody': 'MELODY'}
STEM = {'DRUMS': 'Drums', 'BASS': 'Bass', 'MELODY': 'Other'}
STEPS = 16
# 2026-12-28 (Dylan: "the talk stem splitting of just drums for the city doesn't work properly"): the separator takes Talk's plucked synth bass for a drum. On 253
# bass notes with no drum near them the Drums stem is as loud as on the drums, and louder than the Bass stem on 72. No drums-alone for it until there are stems from the project.
BAD_SPLIT = {'talk'}


def _json(p):
    with open(p, encoding='utf-8') as fh: return json.load(fh)


def clean(name):
    """A track's own name without Live's bracketed dates and freeze marks."""
    n = re.sub(r'\[[^\]]*\]|\((?:Freeze|Freeze tail)\)', '', name); n = re.sub(r'\s+', ' ', n).strip(' -')
    return (n or 'Audio')[:22].strip()


def tracks(song_dir):
    """The session's tracks that are on and hold something: name, quarter, and hits as (project beat, strength)."""
    P = _json(os.path.join(song_dir, 'project_hits.json')); out = []
    for i, t in enumerate(P['tracks']):
        ev = [(n[0], n[2] / 127.0) for n in t['notes']] if 'notes' in t else [(h[0], float(h[1])) for h in t['hits']]
        if not t['on'] or not ev: continue
        out.append(dict(i=i, name=clean(t['name']), role=t['role'], q=DISTRICT.get(t['role'], ''), hits=sorted(ev)))
    return P, out


def shape(spb):
    """How many bars each part gets, for a video of 15-22 s: [full, drums, + bass, + melody, everything]."""
    bar = 4 * spb; last = max(3, min(5, int(round(20.0 / bar)) - 7)); return [1, 2, 2, 2, last]


def choose(song_dir, want, rng=None):
    """The first bar (of the project) for the video: near nightly's stretch, where every part named on screen really
    plays (its stem is up, breakdown_video.playing) and its quarter has hits to show."""
    import breakdown_video as B, soundfile as sf
    P, trs = tracks(song_dir); spb = 60.0 / P['tempo']; a, off = P.get('scale', 1.0), P['offset_sec']; bar = 4 * spb * a
    s0 = float(_json(os.path.join(song_dir, 'song.json')).get('stems_start_sec') or 0); lv = B.levels(song_dir)
    dur = sf.info(os.path.join(song_dir, 'master.ogg')).duration; sh = shape(spb); n = sum(sh); found = []
    def shown(q, b0, b1):                                        # the quarter's tracks with two hits or more in its own bars, and all its hits there
        c = [sum(1 for h in t['hits'] if b0 * 4 <= h[0] < b1 * 4) for t in trs if t['q'] == q]; return sum(1 for x in c if x >= 2), sum(c)
    for b in range(int(math.ceil(-off / bar)), int((dur - off) / bar) - n):
        T = lambda k: off + (b + k) * bar
        if T(0) < 0 or T(n) > dur - 0.4: continue
        parts = []; k = sh[0]; full = 0
        for q, m in zip(('DRUMS', 'BASS', 'MELODY'), sh[1:4]):
            if B.playing(lv, STEM[q], T(k), T(k + m), s0):
                on, hits = shown(q, b + k, b + k + m)
                if on >= 2 and hits >= 4 * m: parts.append(q); full += min(on, 6)
            k += m
        if 'DRUMS' not in parts or len(parts) < 2 or not B.playing(lv, 'Drums', T(0), T(n), s0): continue
        lit = sum(1 for t in trs if any(b * 4 <= h[0] < (b + n) * 4 for h in t['hits']))
        score = 3.0 * len(parts) + 0.35 * full + 6.0 * lit / len(trs) - abs(T(0) - want) / 25.0 + (1.5 if B.playing(lv, 'Vocals', T(7), T(n), s0) else 0)
        found.append((score, b, parts))
    if not found: return None
    top = max(f[0] for f in found); good = [f for f in found if f[0] >= top - 1.2]      # the good stretches of a song: the seed takes one, so a song's second video is another stretch
    return (rng.choice(good) if rng else max(good, key=lambda f: f[0]))[1:]


def plan(song_dir, seed, want):
    r = random.Random(seed * 7919 + 211); song = _json(os.path.join(song_dir, 'song.json'))
    sky = K.pick('sky', SKIES, r); lap = K.pick('lap', ['left', 'right'], r); ask = K.pick('ask', list(ASKS), r)
    if not os.path.exists(os.path.join(song_dir, 'project_hits.json')): return None
    got = choose(song_dir, want, r)
    if not got: return None
    b0, parts = got; P, trs = tracks(song_dir); spb = 60.0 / P['tempo']; a, off = P.get('scale', 1.0), P['offset_sec']; bar = 4 * spb * a
    full, d, bs, sy, last = shape(spb); lens = dict(DRUMS=d, BASS=bs, MELODY=sy)
    if len(parts) == 2:                                          # one part missing here: the other two take its bars
        for q in ('DRUMS', 'BASS', 'MELODY'):
            if q not in parts: lens[parts[0]] += 1; lens[parts[1]] += lens[q] - 1; lens[q] = 0
    n = full + d + bs + sy + last; t0 = off + b0 * bar; dur = n * bar; stages, k = [], full
    for q in parts: stages.append(dict(q=q, bar=k, n=sum(1 for t in trs if t['q'] == q))); k += lens[q]
    allbar = k; builds = []
    for t in trs:
        cells = {}
        for beat, v in t['hits']:
            x = beat / 4 - b0
            if not -1e-6 <= x < n - 1e-3: continue
            fl, st = divmod(int(x * STEPS + 0.35), STEPS)      # an attack found a hair before the line belongs to the line
            if fl < n: cells.setdefault((fl, st), (round(max(0.0, x) * bar, 3), round(v, 2)))
        builds.append(dict(name=t['name'], q=t['q'] if t['q'] in parts else '', role=t['role'], total=len(t['hits']), hits=[[f, s, c[0], c[1]] for (f, s), c in sorted(cells.items())]))
    import beat as audio
    lv = audio.load(os.path.basename(os.path.normpath(song_dir)), t0, t0 + dur); kick = audio.hits(lv['kicks'], lv['n'], 7.0)
    played = sum(1 for t in trs for h in t['hits'] if b0 * 4 <= h[0] < (b0 + n) * 4 - 1e-3)
    words = []
    for _end, ws in _json(os.path.join(song_dir, 'lines.json')):
        for w, t in ws:
            if allbar * bar - 0.05 <= t - t0 < dur - 0.25: words.append([round(t - t0, 3), re.sub(r'[^\w\'’-]', '', w)])
    spec = dict(dur=round(dur, 4), n=int(round(dur * FPS)), bar=round(bar, 5), bars=n, full=full, allbar=allbar, stages=stages, builds=builds, tracks=len(trs),
                words=words, played=played, kick=[round(float(x), 2) for x in kick], voice=[round(float(x), 2) for x in lv['vocals']], sky=sky, lap=lap, ask=ASKS[ask], seed=seed % 100000, title=song['title'], credit='\u266a %s \u2014 %s' % (song['title'], song.get('artist', 'Close Quarters')))
    return spec, t0


def sound(spec, song_dir, t0, wav, draft=False):
    """Everything for a bar, then the stems added one by one, then the master. Exact on the bar lines, 6 ms fades."""
    import soundfile as sf, hifi
    slug = os.path.basename(os.path.normpath(song_dir)); d = spec['dur']; N = int(round(d * SR))
    def read(path, start):
        i = sf.info(path); y, sr = sf.read(path, start=max(0, int(round(start * i.samplerate))), frames=int(math.ceil((d + .2) * i.samplerate)), dtype='float32', always_2d=True)
        if y.shape[1] == 1: y = np.repeat(y, 2, 1)
        if sr != SR: x = np.arange(N) * sr / SR; y = np.stack([np.interp(x, np.arange(len(y)), y[:, c]) for c in (0, 1)], 1).astype(np.float32)
        y = y[:N]; return np.vstack([y, np.zeros((N - len(y), 2), np.float32)]) if len(y) < N else y
    master = read(os.path.join(song_dir, 'master.ogg'), t0); hd = None if draft else hifi.ensure(slug, t0, t0 + d)
    if hd: s0 = _json(os.path.join(hd, 'meta.json'))['start']; st = {q: read(os.path.join(hd, s + '.flac'), t0 - s0) for q, s in STEM.items()}
    elif draft: s0 = float(_json(os.path.join(song_dir, 'song.json')).get('stems_start_sec') or 0); st = {q: read(os.path.join(song_dir, 'stems', s + '.ogg'), t0 - s0) for q, s in STEM.items()}
    else: sys.exit(3)                                            # as in breakdown: no full-quality stems, no video
    def gate(a, b):
        g = np.zeros(N, np.float32); i, j = int(a * spec['bar'] * SR), min(N, int(b * spec['bar'] * SR)); g[i:j] = 1; f = int(.006 * SR); return np.convolve(g, np.ones(f) / f, 'same')[:, None].astype(np.float32)
    al = spec['allbar']; mg = gate(0, spec['full']) + gate(al, spec['bars'] + 1); mix = master * mg
    for s in spec['stages']: mix += st[s['q']] * gate(s['bar'], al)
    f = int(.02 * SR); mix[-f:] *= np.linspace(1, 0, f, dtype=np.float32)[:, None]; mix[:200] *= np.linspace(0, 1, 200, dtype=np.float32)[:, None]
    pk = float(np.abs(mix).max()); mix = mix * min(1.0, 0.89 / max(pk, 1e-6)); sf.write(wav, mix, SR); return bool(hd)


def main():
    import race3d, shutil, subprocess, glob
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); w = os.environ.get('CQ_WINDOW')
    if os.path.basename(os.path.normpath(song_dir)) in BAD_SPLIT and '--frames' not in sys.argv: print('songcity: skip, the separator mixes up the drums and the bass of', song_dir); sys.exit(3)
    got = plan(song_dir, seed, float(w.split(',')[0]) if w else 23.0)
    if not got: print('songcity: no stretch of', song_dir, 'has a project and its parts playing'); sys.exit(3)
    spec, t0 = got; tmp = tempfile.mkdtemp(prefix='songcity-'); vid = os.path.join(tmp, 'v.mp4'); sj = os.path.join(tmp, 'v.json')
    if '--plan' in sys.argv: print(json.dumps(dict(spec, builds=len(spec['builds'])), indent=1)[:2500], t0); return
    if os.environ.get('CQ_SCALE'): spec['scale'] = float(os.environ['CQ_SCALE'])
    with open(sj, 'w', encoding='utf-8') as fh: json.dump(dict(spec=spec, dur=spec['dur'], out=vid), fh, ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    cmd = [sys.executable, os.path.join(HERE, 'animkit', 'skills', 'songcity', 'build_songcity.py'), sj]
    if '--frames' in sys.argv:
        from PIL import Image
        fr = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
        r = subprocess.run(cmd + ['--snap', ','.join('%.4f' % (min(f, spec['n'] - 1) / FPS) for f in fr)], env=env, capture_output=True, text=True)
        shots = sorted(glob.glob(os.path.join(tmp, '*.snaps', '*.png')))
        if not shots: sys.exit('snap failed:\n' + r.stdout[-2500:] + r.stderr[-2500:])
        sheet = Image.new('RGB', (540 * len(shots), 960))
        for j, p in enumerate(shots): sheet.paste(Image.open(p).convert('RGB').resize((540, 960), Image.LANCZOS), (540 * j, 0))
        sheet.save(out); shutil.rmtree(tmp, ignore_errors=True); print('sheet', out, [(s['q'], s['bar'], s['n']) for s in spec['stages']], spec['allbar'], spec['bars'], '%.2f s' % spec['dur'], 't0 %.2f' % t0); return
    wav = os.path.join(tmp, 'a.wav'); hd = sound(spec, song_dir, t0, wav, draft=bool(os.environ.get('CQ_DRAFT')))       # first: without stems there is nothing to draw for
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('city render failed:\n' + r.stdout[-2500:] + r.stderr[-2500:])
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                        '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
    rec = dict(K.record(), plan=dict(t0=round(t0, 3), t1=round(t0 + spec['dur'], 3), tracks=spec['tracks'], stages=spec['stages'], allbar=spec['allbar'], bar=spec['bar'], hifi=hd))
    with open(out[:-4] + '.json', 'w', encoding='utf-8') as fh: json.dump(rec, fh, ensure_ascii=False)
    print('done', out, rec['knobs'], '%.1f s' % spec['dur'])


if __name__ == '__main__': main()
