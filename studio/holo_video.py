#!/usr/bin/env python3
"""Style `holo` (@psychedelic.station, 2026-12-20, paused until Dylan has seen the sample): an iridescent, ornate,
statue-like figure in a dreamlike world. Its surface is all thin-film colour (the hue turns with the view angle) and
flowing contour lines; the world behind it dissolves into the next one on the bars (an ocean at sunset, a marble floor
with columns, a pyramid of light on dunes, deep space, a giant eye, rainbow mountains, a turning sunburst); the colours
step on every beat, the hits push the chromatic fringes, the glow and the camera; a slow push in all the way.
After two reference reels Dylan sent (a meditating statue, a skeleton with a caduceus): the idea only. Every figure is
built in the page (studio/animkit/skills/sims/holo.html) from simple solids, no scanned or third-party models: `sage`
(a seated meditating figure on a lotus under an arch, halo and aura discs), `caduceus` (an anatomical figure kneeling,
looking up at a winged staff with two snakes) and `duo` (Red and Blue, the kit's own Sims with their hats, meditating as
statues). No text but a small credit line (OWN_CREDIT) and, with knob q, a question over the opening. 15-30 s of whole bars of the song.

Knobs: figure (SUBJECT), grade (acid: a strong gradient map; pearl: light; solar: solarised), pace (a new world every
bar, every two bars, or every two beats), open (the first world), q (on / none, even odds: one heavy question, ASKS, over
the first ~2.5 s; `ask` records which).

    python studio/holo_video.py SONG_DIR SEED OUT.mp4 [--snap 1.5,8,20]      (CQ_WINDOW="t0,t1": where to start looking)
"""
import json, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import knobs as K

FIGURES = ('sage', 'caduceus', 'duo')
WORLDS = ['ocean', 'temple', 'pyramid', 'space', 'eye', 'rainbow', 'burst']
PACES = {'bar': 4, 'twobar': 8, 'beat2': 2}
TARGET, LO, HI = 22.0, 15.0, 30.0
FPS = 30
# knob q (2026-12-21, Dylan: "big heavy questions off the bat that draw the user in to stay"): on = one of these questions
# over the first ~2.5 s (small, readable, then gone); none = the old silent open. Even odds, so learning can test it.
ASKS = ['Is consciousness computable?', 'What if reality is just a projection of numbers?',
        'What if your mind is a guess your brain is making?', 'Why is there something instead of nothing?',
        'What if there is no self, only a model of one?', 'What if you are the universe looking at itself?',
        'What if you appeared one second ago?', 'Could a machine ever feel anything?',
        'What if we already died and this is the replay?', 'How does a mind come out of matter?']
CAMERA = {'sage': dict(d0=5.8, d1=4.3, az=0.0), 'caduceus': dict(d0=5.6, d1=4.0, az=-.12), 'duo': dict(d0=6.2, d1=4.6, az=0.0)}


def downbeats(song):
    """Indices of the beats that start a bar (beat_times from offset_sec, every 4)."""
    bt = song.get('beat_times') or []
    if not bt: return bt, []
    off = float(song.get('offset_sec') or bt[0])
    i0 = min(range(len(bt)), key=lambda i: abs(bt[i] - off)) % 4
    return bt, list(range(i0, len(bt), 4))


def plan(song, t0, n_song, pace, rng=None):
    """Whole bars from the first downbeat at or after t0 (earlier if the song would end first), about TARGET seconds.
    -> (start, dur, beats rel., downbeats rel., cuts rel.): a world changes every PACES[pace] beats."""
    bt, dbi = downbeats(song)
    if len(bt) < 16:
        per = 60.0 / float(song.get('tempo') or 120.0); bt = [i * per for i in range(int((n_song or 180) / per))]; dbi = list(range(0, len(bt), 4))
    bar = (bt[dbi[1]] - bt[dbi[0]]) if len(dbi) > 1 else 2.0
    nb = max(1, int(round(TARGET / bar)))
    while nb * bar > HI and nb > 1: nb -= 1
    while nb * bar < LO: nb += 1
    k = next((j for j, i in enumerate(dbi) if bt[i] >= t0 - 0.05), 0)
    while k > 0 and (k + nb >= len(dbi) or (n_song and bt[dbi[min(k + nb, len(dbi) - 1)]] > n_song - 0.3)): k -= 1
    a = bt[dbi[k]]; z = bt[dbi[min(k + nb, len(dbi) - 1)]] if k + nb < len(dbi) else a + nb * bar
    dur = round(z - a, 3)
    beats = [round(b - a, 3) for b in bt if a - 1e-6 <= b < z]
    downs = [round(bt[i] - a, 3) for i in dbi if a - 1e-6 <= bt[i] < z]
    step = PACES[pace]; cuts = [beats[i] for i in range(step, len(beats), step) if beats[i] < dur - 0.6]
    return round(a, 3), dur, beats, downs, cuts


def envelope(song_dir, start, dur, stems_start=0.0):
    """How hard the drums hit, one value a frame (0-1): the low end of the Drums stem (the master when there is none)."""
    try:
        import numpy as np, soundfile as sf
    except Exception:
        return []
    src = os.path.join(song_dir, 'stems', 'Drums.ogg'); off = start - stems_start
    if not os.path.exists(src): src = next((os.path.join(song_dir, 'master' + e) for e in ('.ogg', '.flac', '.wav') if os.path.exists(os.path.join(song_dir, 'master' + e))), None); off = start
    if not src: return []
    try:
        info = sf.info(src); sr = info.samplerate
        y, sr = sf.read(src, start=max(0, int(off * sr)), frames=int(dur * sr) + sr, dtype='float32', always_2d=True)
    except Exception:
        return []
    y = y.mean(axis=1)
    a = np.exp(-2 * np.pi * 160.0 / sr); lp = np.empty_like(y); acc = 0.0          # a one-pole low pass: the kick
    for i in range(0, len(y), 4096):                                                # chunked, so it stays quick
        seg = y[i:i + 4096]; out = np.empty_like(seg)
        for j, v in enumerate(seg): acc = (1 - a) * v + a * acc; out[j] = acc
        lp[i:i + 4096] = out
    hop = sr // FPS; n = int(dur * FPS) + 1
    rms = np.array([np.sqrt(np.mean(lp[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(n)])
    lo, hi = np.percentile(rms, 30), np.percentile(rms, 97)
    return [round(float(v), 3) for v in np.clip((rms - lo) / max(1e-6, hi - lo), 0, 1)]


def song_len(song_dir):
    try:
        return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', os.path.join(song_dir, 'master.ogg')], capture_output=True, text=True).stdout)
    except ValueError: return 0.0


def main():
    a = sys.argv[1:]
    snap = None
    if '--snap' in a:
        i = a.index('--snap'); snap = a[i + 1]; a = a[:i] + a[i + 2:]
    song_dir, seed, out = a[0], int(a[1]), os.path.abspath(a[2])
    rng = random.Random(seed * 7907 + 211)
    figure = K.pick('figure', list(FIGURES), rng)
    grade = K.pick('grade', ['acid', 'acid', 'pearl', 'solar'], rng)
    pace = K.pick('pace', ['bar', 'bar', 'twobar', 'beat2'], rng)
    first = K.pick('open', WORLDS, rng)
    ask = K.pick('ask', ASKS, rng) if K.pick('q', ['none', 'on'], rng) == 'on' else ''
    order = [w for w in WORLDS if w != first]; rng.shuffle(order); order = [first] + order
    try: song = json.load(open(os.path.join(song_dir, 'song.json')))
    except (OSError, ValueError): song = {}
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 40.0
    n = song_len(song_dir)
    start, dur, beats, downs, cuts = plan(song, t0, n, pace)
    credit = '%s – Close Quarters' % (song.get('title') or os.path.basename(song_dir.rstrip('/')).replace('-', ' ').title())
    sp = dict(dur=dur, beats=beats, down=downs, cuts=cuts, worlds=[WORLDS.index(x) for x in order], figure=figure, grade=grade, credit=credit, ask=ask,
              seed=seed, hue0=round(rng.random(), 3), env=envelope(song_dir, start, dur, float(song.get('stems_start_sec') or 0.0)), **CAMERA[figure])
    tmp = tempfile.mkdtemp(prefix='holo-')
    sj = os.path.join(tmp, 'holo.json'); sp['out'] = os.path.join(tmp, 'holo.mp4')
    json.dump(sp, open(sj, 'w'), ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    build = os.path.join(HERE, 'animkit', 'skills', 'sims', 'build_holo.py')
    print('holo: %s, %s, %s, %.1f s from %.2f, worlds %s' % (figure, grade, pace, dur, start, ' > '.join(order)), flush=True)
    if snap:
        if snap == 'auto': snap = ','.join('%.2f' % x for x in [0.0] + [c + 0.5 for c in cuts[:7]])
        r = subprocess.run([sys.executable, build, sj, '--snap', snap], env=env, capture_output=True, text=True)
        os.makedirs(out, exist_ok=True); sd = os.path.join(tmp, 'holo.snaps')
        for f in sorted(os.listdir(sd)) if os.path.isdir(sd) else []: shutil.copy(os.path.join(sd, f), os.path.join(out, f))
        print(r.stdout[-1500:], r.stderr[-1500:])
        if not os.environ.get('CQ_KEEP'): shutil.rmtree(tmp, ignore_errors=True)
        else: print('kept', tmp)
        return
    r = subprocess.run([sys.executable, build, sj], env=env, capture_output=True, text=True)
    if not os.path.exists(sp['out']): sys.exit('holo scene failed:\n' + r.stdout[-2500:] + r.stderr[-2500:])
    master = next(os.path.join(song_dir, 'master' + e) for e in ('.ogg', '.flac', '.wav') if os.path.exists(os.path.join(song_dir, 'master' + e)))
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', sp['out'], '-ss', '%.3f' % start, '-t', '%.3f' % dur, '-i', master, '-map', '0:v', '-map', '1:a',
                        '-af', 'afade=t=in:d=0.03,afade=t=out:st=%.2f:d=0.5' % max(0.0, dur - 0.5), '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '19'),
                        '-preset', 'veryfast', '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out],
                       capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
    rec = K.record()
    rec['spec'] = dict(figure=figure, worlds=order, cuts=len(cuts), dur=dur)
    json.dump(dict(rec, plan=dict(t0=start, t1=round(start + dur, 3), figure=figure)), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True)
    print('done', out, rec['knobs'], '%.1f s' % dur)


if __name__ == '__main__':
    main()
