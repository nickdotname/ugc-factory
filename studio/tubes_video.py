#!/usr/bin/env python3
"""The marble plays the melody: a striped marble bounces back and forth down a field of dark tubes, and every tube it hits
lights up on a note of the song's melody (physics.bounce.lab, style `tubes`, 2026-12-19). One song a video, our own:
Dylan, on the first cut with public-domain tunes before the hook: "it should only be the song we're doing", and
"it's only going one direction". The tune lists below are kept for reference, unused.

    python studio/tubes_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1": where to look for the hook)
    python studio/tubes_video.py SONG_DIR SEED SHEET.png --frames 2,9,20

After a reel Dylan sent (2026-12-19, @marblemusic4d "First Note Challenge: Easy To Hard", 44.7K likes, 4.3K sends): a
photoreal red-and-white marble rolling and bouncing through rows of dark metal tubes lying across its path; each hit
lights a tube (colours walking the rainbow) and sounds a piano note, so the marble plays a melody; the title sits at the
top with EASY 1-3, MEDIUM 1-2, HARD 1-2 under it and each answer is written in once its tune is over.

Ours: the tunes are public domain (folk songs, carols, Beethoven, Mozart, Grieg...), written out here note by note; the
last HARD answer is the opening of the song's own hook, its melody read off the song's vocal (or lead) stem, and the
master comes in exactly there, so the answer is heard as the song. Notes are rendered from a General MIDI piano
(FluidR3 when the runner has it, else TimGM6mb) with tinysoundfont. The picture is three.js through HyperFrames
(studio/animkit/skills/marble/tubes.html). No question to the comments: the title is the challenge, the answers fill in.
Knobs: set (which tunes), palette (tube colours)."""
import json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'mathviz'))
import knobs as K
import beat as audio

SR = 44100
# public-domain tunes: (name, level, [(midi, beats)], beats per second)
TUNES = {
    'twinkle': ('Twinkle Twinkle', 'easy', [(60, 1), (60, 1), (67, 1), (67, 1), (69, 1), (69, 1), (67, 2), (65, 1), (65, 1), (64, 1), (64, 1), (62, 1), (62, 1), (60, 2)], 2.6),
    'birthday': ('Happy Birthday', 'easy', [(67, .75), (67, .25), (69, 1), (67, 1), (72, 1), (71, 2), (67, .75), (67, .25), (69, 1), (67, 1), (74, 1), (72, 2)], 2.3),
    'jingle': ('Jingle Bells', 'easy', [(64, 1), (64, 1), (64, 2), (64, 1), (64, 1), (64, 2), (64, 1), (67, 1), (60, 1.5), (62, .5), (64, 3)], 2.8),
    'ode': ('Ode to Joy', 'easy', [(64, 1), (64, 1), (65, 1), (67, 1), (67, 1), (65, 1), (64, 1), (62, 1), (60, 1), (60, 1), (62, 1), (64, 1), (64, 1.5), (62, .5), (62, 2)], 3.0),
    'elise': ('Für Elise', 'medium', [(76, .5), (75, .5), (76, .5), (75, .5), (76, .5), (71, .5), (74, .5), (72, .5), (69, 1.5), (60, .5), (64, .5), (69, .5), (71, 1.5)], 2.4),
    'wish': ('We Wish You a Merry Xmas', 'medium', [(62, 1), (67, 1), (67, .5), (69, .5), (67, .5), (66, .5), (64, 1), (64, 1), (64, 1), (69, 1), (69, .5), (71, .5), (69, .5), (67, .5), (66, 1), (62, 1)], 2.8),
    'mountain': ('Mountain King', 'medium', [(57, .5), (59, .5), (60, .5), (62, .5), (64, .5), (60, .5), (64, 1), (63, .5), (59, .5), (63, 1), (62, .5), (58, .5), (62, 1)], 2.6),
    'carol': ('Carol of the Bells', 'medium', [(70, 1), (69, .5), (70, .5), (67, 1), (70, 1), (69, .5), (70, .5), (67, 1), (70, 1), (69, .5), (70, .5), (67, 1)], 3.2),
    'kleine': ('Eine kleine', 'medium', [(67, 1), (62, .5), (67, 1), (62, .5), (67, .5), (62, .5), (67, .5), (71, .5), (74, 2)], 2.8),
    'canon': ("Pachelbel's Canon", 'hard', [(78, 1), (76, 1), (74, 1), (73, 1), (71, 1), (69, 1), (71, 1), (73, 1)], 1.9),
    'green': ('Greensleeves', 'hard', [(57, 1), (60, 2), (62, 1), (64, 1.5), (65, .5), (64, 1), (62, 2), (59, 1), (55, 1.5), (57, .5), (59, 1), (60, 2)], 3.2),
    'tell': ('William Tell', 'hard', [(67, .5), (67, .5), (67, 1), (67, .5), (67, .5), (67, 1), (67, .5), (67, .5), (72, 1), (74, 1), (76, 1)], 3.0),
}
SETS = {
    'holiday': (['jingle', 'birthday', 'twinkle'], ['wish', 'carol'], ['canon']),
    'classic': (['ode', 'twinkle', 'birthday'], ['elise', 'mountain'], ['green']),
    'mixed': (['jingle', 'ode', 'twinkle'], ['elise', 'kleine'], ['tell']),
}
SPEED = 1.18                                 # every tune a little quicker than written: the whole run stays near 40 s
PALETTES = ['rainbow', 'neon', 'warm']
GAP = 0.9                                    # seconds between tunes: the marble rolls on


def soundfont():
    for p in ('/usr/share/sounds/sf2/FluidR3_GM.sf2', '/usr/share/soundfonts/FluidR3_GM.sf2', '/usr/share/sounds/sf2/TimGM6mb.sf2', '/usr/share/sounds/sf2/default-GM.sf2'):
        if os.path.exists(p): return p
    return None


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
    up = 12 if med < 60 else 0                     # a sung line an octave up sits where a piano rings best
    return [(t, int(fold(m)) + up, d) for t, m, d in notes], ts


def plan(song_dir, seed, t0, span=16.0):
    """One song (Dylan 2026-12-19: "it should only be the song we're doing"): the marble hits a tube on every note of
    the song's melody (vocal, else lead stem) through the stretch nightly picked, a beat filling any long gap."""
    r = random.Random(seed * 7919 + 61)
    pal = K.pick('palette', PALETTES, r)
    turn = K.pick('turns', ['zigzag', 'wander'], r)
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
    return dict(notes=notes, slots=[], song_start=0.0, song_t0=round(ts, 3), drop=round(drop, 3), dur=round(span, 2), palette=pal, turns=turn,
                title=title, artist=song.get('artist', 'Close Quarters'))


def piano(spec, wav):
    """The song from the stretch's first beat, muffled until the drop; a piano doubles each melody note the marble
    hits (clear over the muffled start, then tucked under the song), and a soft tock marks every hit."""
    import tinysoundfont as tsf
    from scipy.signal import butter, sosfilt
    n = int(spec['dur'] * SR) + SR
    pno = np.zeros((n, 2), np.float32)
    sf2 = soundfont()
    if sf2:
        syn = tsf.Synth(gain=-3.0, samplerate=SR); sid = syn.sfload(sf2); syn.program_select(0, sid, 0, 0)
        ev = []
        for x in spec['notes']:
            if x.get('midi') is None: continue
            ev.append((x['t'], 'on', x['midi'])); ev.append((x['t'] + 0.45, 'off', x['midi']))
        ev.sort(); pos = 0
        for tt, kind, m in ev:
            s_ = int(tt * SR)
            if s_ > pos:
                buf = np.frombuffer(syn.generate(s_ - pos), dtype=np.float32).reshape(-1, 2); pno[pos:pos + len(buf)] += buf; pos += len(buf)
            (syn.noteon(0, m, 96) if kind == 'on' else syn.noteoff(0, m))
        if n > pos:
            buf = np.frombuffer(syn.generate(n - pos), dtype=np.float32).reshape(-1, 2); pno[pos:pos + len(buf)] += buf
    tk = (np.exp(-np.arange(int(0.05 * SR)) / (0.008 * SR)) * np.sin(2 * np.pi * 2300 * np.arange(int(0.05 * SR)) / SR) * 0.06).astype(np.float32)
    for x in spec['notes']:
        s_ = int(x['t'] * SR)
        if s_ + len(tk) < n: pno[s_:s_ + len(tk)] += tk[:, None]
    pk = np.max(np.abs(pno)) or 1.0; pno *= 0.6 / pk
    m = os.path.join(spec['song_dir'], 'master.ogg'); msr = sf.info(m).samplerate
    y, _ = sf.read(m, start=int(spec['song_t0'] * msr), frames=int((spec['dur'] + 0.5) * msr), dtype='float32', always_2d=True)
    if msr != SR:
        import librosa
        y = np.stack([librosa.resample(y[:, c], orig_sr=msr, target_sr=SR) for c in range(y.shape[1])], 1)
    if y.shape[1] == 1: y = np.repeat(y, 2, 1)
    y = y[:n]; L = len(y)
    muff = sosfilt(butter(4, 500, 'low', fs=SR, output='sos'), y, axis=0).astype(np.float32)
    d = int(spec['drop'] * SR); k = np.clip((np.arange(L) - d) / (0.06 * SR), 0, 1)[:, None]
    song = muff * (1 - k) * 0.55 + y * k
    pg = np.where(np.arange(L) < d, 1.0, 0.35)[:, None]                 # the piano steps back once the song opens
    out = song + pno[:L] * pg
    end = int(spec['dur'] * SR); out = out[:end]
    fi, fo = int(0.02 * SR), int(0.6 * SR); out[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]; out[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
    sf.write(wav, np.clip(out, -1, 1), SR)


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
    wav = os.path.join(tmp, 'a.wav'); piano(sp, wav)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '20'),
                        '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
    rec = K.record()
    json.dump(dict(rec, plan=dict(t0=sp['song_t0'], t1=sp['song_t0'] + sp['dur'], notes=len(sp['notes']))), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, rec['knobs'], '%.1f s' % sp['dur'])


if __name__ == '__main__':
    main()
