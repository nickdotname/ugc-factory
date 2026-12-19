#!/usr/bin/env python3
"""The marble plays the melody: a striped marble bounces back and forth down a field of dark tubes, and every tube it hits
lights up on a note of the song's melody, heard in the song itself (physics.bounce.lab, style `tubes`, 2026-12-19).

    python studio/tubes_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1": the stretch, 12-18 s)
    python studio/tubes_video.py SONG_DIR SEED X --frames 1,4,7    (snapshots, no render)

After a reel Dylan sent (2026-12-19, @marblemusic4d "First Note Challenge", 44.7K likes, 4.3K sends): a photoreal red
and white marble bouncing through rows of dark metal tubes, each hit lighting a tube in the next colour on a note. Ours,
after Dylan's notes on the first cut: one song a video, our own ("it should only be the song we're doing"), no piano
("probably shouldn't make piano sound"), and the run switches sides as it goes down ("it's only going one direction").
The notes are the song's melody read off its vocal stem (else the lead stem) with pyin, octave slips folded back; a
beat fills any rest longer than a beat and a half. On screen from frame one: "This marble plays “<song>”", a note
counter, the credit. The picture is three.js through HyperFrames (studio/animkit/skills/marble/tubes.html).
Knobs: palette (tube colours), turns (zigzag | wander), duo (the marble as one of the network's two characters,
studio/duo.py: red in a Santa hat, blue in an elf hat, or the plain marble)."""
import json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'mathviz'))
import knobs as K
import duo as _duo
import beat as audio

SR = 44100
PALETTES = ['rainbow', 'neon', 'warm']


def hook_melody(song_dir, t0, span=4.2):
    """The hook's opening as notes: pitch of the vocal (else the lead) stem, read with pyin, held notes merged,
    -> [(t_rel, midi, dur)] and the chosen start (snapped to a beat)."""
    import librosa
    song = json.load(open(os.path.join(song_dir, 'song.json')))
    b0 = math.ceil(audio.beat_of_time(song, t0)); ts = audio.time_of_beat(song, b0)
    best = None
    for stem in ('Vocals', 'Other'):
        p = os.path.join(song_dir, 'stems', stem + '.ogg')
        if not os.path.exists(p): continue
        y, sr = librosa.load(p, sr=22050, offset=ts, duration=span, mono=True)
        f0, vf, vp = librosa.pyin(y, fmin=80, fmax=900, sr=sr, frame_length=1024, hop_length=256)
        voiced = np.nan_to_num(vp) * (~np.isnan(f0))
        if best is None or voiced.mean() > best[0]: best = (voiced.mean(), f0, sr)
    if best is None: return [], ts
    _, f0, sr = best; hop = 256 / sr
    midi = np.where(np.isnan(f0), np.nan, 69 + 12 * np.log2(np.where(np.isnan(f0), 440, f0) / 440.0))
    notes, cur, start = [], None, 0
    for i, m in enumerate(list(midi) + [np.nan]):
        q = None if np.isnan(m) else int(round(m))
        if q != cur:
            if cur is not None and (i - start) * hop >= 0.09: notes.append((start * hop, cur, (i - start) * hop))
            cur, start = q, i
    notes = notes[:90]
    if not notes: return [], ts
    med = float(np.median([m for _t, m, _d in notes]))
    def fold(m):                                   # pyin's octave slips: every note within a fifth of the line's middle
        while m - med > 7: m -= 12
        while med - m > 7: m += 12
        return m
    return [(t, int(fold(m)), d) for t, m, d in notes], ts


def plan(song_dir, seed, t0, span=16.0):
    """One song (Dylan 2026-12-19: "it should only be the song we're doing"): the marble hits a tube on every note of
    the song's melody (vocal, else lead stem) through the stretch nightly picked, a beat filling any long gap."""
    r = random.Random(seed * 7919 + 61)
    pal = K.pick('palette', PALETTES, r)
    turn = K.pick('turns', ['zigzag', 'wander'], r)
    who = K.pick('duo', _duo.PICK, random.Random(seed * 7919 + 19), weights=_duo.ODDS)   # the duo (studio/duo.py): the red marble in a Santa hat, a blue one in an elf hat, or the plain marble
    song = json.load(open(os.path.join(song_dir, 'song.json')))
    title = song.get('title', os.path.basename(os.path.normpath(song_dir)))
    mel, ts = hook_melody(song_dir, t0, span)
    notes, last = [], -9
    for tr, m, d in mel:
        if tr - last < 0.13: continue
        notes.append(dict(t=round(tr, 3), midi=m)); last = tr
    filled, k = [], math.ceil(audio.beat_of_time(song, ts))
    beats = []
    while True:
        tt = audio.time_of_beat(song, k) - ts
        if tt > span - 0.3: break
        if tt > 0.05: beats.append(tt)
        k += 1
    for b in beats:                                   # a beat where the melody rests for more than a beat and a half
        if all(abs(b - n['t']) > 0.7 for n in notes): filled.append(dict(t=round(b, 3), midi=None, beat=1))
    notes = sorted(notes + filled, key=lambda n: n['t'])
    drop = next((b for b in beats if b >= 2.4), 2.6)   # the song opens up on a beat after ~2.5 s
    return dict(notes=notes, slots=[], song_start=0.0, song_t0=round(ts, 3), drop=round(drop, 3), dur=round(span, 2), palette=pal, turns=turn, duo=who,
                title=title, artist=song.get('artist', 'Close Quarters'))


def sound(spec, wav):
    """The sound is the song alone, from the stretch's first beat (Dylan 2026-12-19: "probably shouldn't make piano
    sound"): the tubes light on its melody notes; nothing is added."""
    m = os.path.join(spec['song_dir'], 'master.ogg'); msr = sf.info(m).samplerate
    y, _ = sf.read(m, start=int(spec['song_t0'] * msr), frames=int(spec['dur'] * msr), dtype='float32', always_2d=True)
    if y.shape[1] == 1: y = np.repeat(y, 2, 1)
    fi, fo = int(0.02 * msr), int(0.6 * msr); y[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]; y[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
    sf.write(wav, y, msr)


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 45.0
    span = max(12.0, min(18.0, float(w.split(',')[1]) - t0)) if w and ',' in w else 16.0
    sp = plan(song_dir, seed, t0, span); sp['song_dir'] = os.path.abspath(song_dir)
    tmp = tempfile.mkdtemp(prefix='tubes-'); vid = os.path.join(tmp, 'v.mp4'); sp['out'] = vid
    sj = os.path.join(tmp, 'v.json'); json.dump(sp, open(sj, 'w'), ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    build = os.path.join(HERE, 'animkit', 'skills', 'marble', 'build_tubes.py')
    if '--frames' in sys.argv:
        ts = sys.argv[sys.argv.index('--frames') + 1]
        r = subprocess.run([sys.executable, build, sj, '--snap', ts], env=env, capture_output=True, text=True)
        print(r.stdout[-800:], r.stderr[-1500:]); print('snaps in', sj[:-5] + '.snaps'); return
    r = subprocess.run([sys.executable, build, sj], env=env, capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('tubes scene failed:\n' + r.stdout[-2000:] + r.stderr[-2000:])
    wav = os.path.join(tmp, 'a.wav'); sound(sp, wav)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '20'),
                        '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
    rec = K.record()
    json.dump(dict(rec, plan=dict(t0=sp['song_t0'], t1=sp['song_t0'] + sp['dur'], notes=len(sp['notes']))), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, rec['knobs'], '%.1f s' % sp['dur'])


if __name__ == '__main__':
    main()
