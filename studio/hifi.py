#!/usr/bin/env python3
"""Full-quality stems for a stretch of a song, separated from its master when a video needs them.

    python studio/hifi.py SLUG T0 T1 [OUTROOT]      ->  OUTROOT/SLUG/{Drums,Bass,Vocals,Other}.flac + meta.json

Why: the breakdown style (studio/breakdown_video.py) plays one part of the song alone, and the repo's stems are mono
22 kHz: good for finding hits, not for listening to. So the stretch a video uses (about 25 s, plus a second either
side) is cut from master.ogg and separated with htdemucs_ft (the `audio-separator` command), 44.1 kHz stereo. About two
minutes on two cores. Nothing is kept in the repo or in a release: the stems are made for the video and dropped with
the run (the repo is public, and the album's parts in full quality are not ours to hand out there).

The separator lives in its own virtualenv in the studio job (its dependencies must never reach the renderers'): the
command is `CQ_SEPARATOR` (default: `audio-separator` on the PATH), its model folder `CQ_SEP_MODELS`.

Checked before anything is used: the four stems must add back up to the stretch of the master. They are scaled as one
to fit it (the separator normalises peaks), and if what is left over is louder than -18 dB under the master the
separation is refused (`window` returns None): a video is not built on stems that are not the song.
"""
import json, math, os, shutil, subprocess, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SONGS = os.path.join(HERE, 'songs')
STEMS = ('Drums', 'Bass', 'Vocals', 'Other')
MODEL = 'htdemucs_ft.yaml'
SR = 44100
PAD = 1.0                    # seconds separated either side of what was asked for (the model's edges are its weakest part)
WORST = -18.0               # dB under the master: the most the stems' sum may differ from it (htdemucs_ft is four models, one a stem: -23 to -33 dB measured; a wrong file or a shifted one is above -10)


def separator():
    cmd = os.environ.get('CQ_SEPARATOR') or shutil.which('audio-separator')
    return cmd if cmd and (os.path.exists(cmd) or shutil.which(cmd)) else None


def covers(d, t0, t1):
    """Whether a stems folder holds [t0, t1) of the master."""
    try: m = json.load(open(os.path.join(d, 'meta.json')))
    except (OSError, ValueError): return False
    return all(os.path.exists(os.path.join(d, s + '.flac')) for s in STEMS) and m.get('start', 0.0) <= t0 + 1e-3 and t1 <= m.get('start', 0.0) + m.get('seconds', 1e9) + 1e-3


def fit(master, stems):
    """One gain for all four stems so that they add up to the master, and what is left over, in dB under the master."""
    total = sum(stems.values()); n = min(len(total), len(master)); a, b = total[:n].ravel(), master[:n].ravel()
    g = float(np.dot(a, b) / (np.dot(a, a) + 1e-12)); left = b - g * a
    return g, 10 * math.log10((float(np.mean(left ** 2)) + 1e-12) / (float(np.mean(b ** 2)) + 1e-12))


def window(slug, t0, t1, root):
    """Separate [t0 - PAD, t1 + PAD) of the song into root/slug. Returns that folder, or None when there is no separator,
    it fails, or its stems do not add back up to the master."""
    import soundfile as sf
    cmd = separator()
    if not cmd: print('hifi: no separator (audio-separator is not installed; CQ_SEPARATOR)'); return None
    a = max(0.0, t0 - PAD); dur = (t1 + PAD) - a; out = os.path.join(root, slug)
    tmp = tempfile.mkdtemp(prefix='hifi_'); wav = os.path.join(tmp, 'cut.wav')
    try:
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', '%.3f' % a, '-t', '%.3f' % dur, '-i', os.path.join(SONGS, slug, 'master.ogg'), '-ar', str(SR), '-ac', '2', wav], check=True)
        args = [cmd, wav, '-m', MODEL, '--output_dir', tmp, '--output_format', 'FLAC']
        if os.environ.get('CQ_SEP_MODELS'): args += ['--model_file_dir', os.environ['CQ_SEP_MODELS']]
        r = subprocess.run(args, capture_output=True, text=True)
        if r.returncode: print('hifi: the separator failed:', (r.stderr or r.stdout)[-400:]); return None
        master, sr = sf.read(wav, always_2d=True); got = {}
        for s in STEMS:
            f = os.path.join(tmp, 'cut_(%s)_%s.flac' % (s, MODEL.split('.')[0]))
            if not os.path.exists(f): print('hifi: the separator wrote no', s); return None
            got[s] = sf.read(f, always_2d=True)[0]
        g, left = fit(master, got)
        if left > WORST: print('hifi: the stems do not add up to the master (%.1f dB left over)' % left); return None
        os.makedirs(out, exist_ok=True)
        for s in STEMS: sf.write(os.path.join(out, s + '.flac'), (got[s] * g).astype(np.float32), SR, subtype='PCM_16')
        json.dump(dict(start=round(a, 3), seconds=round(len(master) / SR, 3), model=MODEL.split('.')[0], gain=round(g, 4), left_over_db=round(left, 1)), open(os.path.join(out, 'meta.json'), 'w'))
        print('hifi: %s %.1f-%.1f s separated, %.1f dB left over' % (slug, a, a + dur, left))
        return out
    finally: shutil.rmtree(tmp, ignore_errors=True)


def ensure(slug, t0, t1):
    """A folder of full-quality stems that holds [t0, t1) of the song: one already there (CQ_HIFI/<slug>, then
    studio/hifi/<slug>), else a fresh separation into studio/hifi. None when it cannot be had."""
    for root in (os.environ.get('CQ_HIFI'), os.path.join(HERE, 'hifi')):
        if root and covers(os.path.join(root, slug), t0, t1): return os.path.join(root, slug)
    if os.environ.get('CQ_HIFI_ONLY'): return None
    return window(slug, t0, t1, os.path.join(HERE, 'hifi'))


if __name__ == '__main__':
    d = window(sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else os.path.join(HERE, 'hifi'))
    sys.exit(0 if d else 1)
