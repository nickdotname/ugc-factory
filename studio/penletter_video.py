#!/usr/bin/env python3
"""The pen letter (notes pages, 2026-12-22): a stretch of a song written and drawn as one letter on lined paper, a red pen correcting it.

    python studio/penletter_video.py SONG_DIR SEED OUT.mp4 [--frames 20,140 (OUT is then a sheet)] [--at 165.3,170.5 (song seconds)]

One sheet filmed from above in warm light. A black ballpoint writes each word as it is sung and the picture under it takes the
words literally; the camera runs down the page from drawing to drawing; the red pen is whoever is reading, and it edits. At the
end the page folds itself into a paper plane and the sheet under it is the first one again.

  studio/penletter/ink.py       the engine: strokes, own handwriting in stroke order, paper, pens, torn pieces, the camera's frame
  studio/penletter/people.py    him, her, hands, clothes, whole figures: strokes with poses and expressions
  studio/penletter/fold.py      the paper plane
  studio/penletter/letters/<slug with _>.py   one song's letter: T0, T1, camera(t), page(sketch, t, y0, y1), last(film, t, ...)

A new song needs only a new letter file (docs/brain/styles.md has the steps). A song without one exits 3. The letter sets its own
window: CQ_WINDOW is not used. Sound: the master, with quiet pen scratches made from how fast each nib moves (knob scratch).
No song name, band or end card on screen (house rule on the notes pages); the caption credits the song.
Lines the letter does not write are the letter's business: a private name in a lyric is scribbled over, never written."""
import importlib, json, math, os, random, subprocess, sys, tempfile, wave
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'penletter'))
import knobs as K
SR = 44100
_film = None


def module(slug): return slug.replace('-', '_')
def has_letter(slug): return os.path.exists(os.path.join(HERE, 'penletter', 'letters', module(slug) + '.py'))


def _init(slug):
    global _film
    import cv2, ink
    cv2.setNumThreads(1); _film = ink.Film(importlib.import_module('letters.' + module(slug)))


def _frame(i): return _film.frame(i).tobytes()


def _nibs(i):
    """Where each nib is on the paper at frame i (page units), or None when it is off it."""
    import ink
    L = _film.L; t = i / ink.FPS
    if t >= L.dur: return (None, None)
    y = L.camera(t)[1]; s = ink.Sketch(t); L.page(s, t, y - 960, y + 960); o = []
    for k in (0, 1):
        on = [g for g in s.tips if g[2] == k and g[0] <= t < g[1]]; o.append(tuple(on[-1][3](t)) if on else None)
    return tuple(o)


def scratches(track, fps, n):
    """Pen on paper: hiss shaped by the nib's speed, quieter when lifted. track: per frame ((x, y, up) or None) for two pens."""
    import numpy as np
    from scipy.signal import butter, sosfilt
    dur = n / SR; v = np.zeros(len(track))
    for k in (0, 1):
        for i in range(1, len(track)):
            a, b = track[i - 1][k], track[i][k]
            if a and b: v[i] = max(v[i], min(1., math.hypot(a[0] - b[0], a[1] - b[1]) / 130.) * (.35 if b[2] > 2 else 1.))
            elif b: v[i] = max(v[i], .5)                       # the nib comes down
    e = np.interp(np.arange(n) / SR, np.arange(len(v)) / fps, v); r = np.random.default_rng(3); w = r.standard_normal(n); g = 1 + .5 * np.interp(np.arange(n) / SR * 90, np.arange(int(dur * 90) + 2), r.uniform(-1, 1, int(dur * 90) + 2))
    return sosfilt(butter(2, [2300, 7800], 'band', fs=SR, output='sos'), w) * e * g


def sound(vid, wav, song_dir, t0, n, fps, track, out):
    """The song's stretch under the picture, the scratches (if any) some 20 dB below it."""
    import numpy as np, pagetake as PT
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % t0, '-t', '%.3f' % (n / fps), '-i', PT.master_of(song_dir), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.float32).reshape(-1, 2).copy(); f = int(.02 * SR); a[:f] *= np.linspace(0, 1, f)[:, None]; f = int(.35 * SR); a[-f:] *= np.linspace(1, 0, f)[:, None]
    if track: s = scratches(track, fps, len(a)); g = .085 * np.sqrt((a ** 2).mean()) / max(1e-6, np.sqrt((s[s != 0] ** 2).mean())); a = a + (s * g)[:, None]      # some 20 dB under the song
    pk = np.abs(a).max(); a = a / pk * .97 if pk > .97 else a
    with wave.open(wav, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype('<i2').tobytes())
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-600:])


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); slug = os.path.basename(os.path.normpath(song_dir))
    if not has_letter(slug): print('no letter written for', slug); sys.exit(3)
    import numpy as np, cv2, ink
    L = importlib.import_module('letters.' + module(slug)); rng = random.Random(seed * 7919 + 41)
    K.pick('letter', [slug], rng); scr = K.pick('scratch', ['on', 'off'], rng, weights=[3, 1]); n = int(round(L.dur * ink.FPS)); jobs = min(4, os.cpu_count() or 2); ink.lib()
    if '--frames' in sys.argv or '--at' in sys.argv:
        f = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')] if '--frames' in sys.argv else [int(round((float(x) - L.T0) * ink.FPS)) for x in sys.argv[sys.argv.index('--at') + 1].split(',')]
        with Pool(jobs, _init, (slug,)) as p: ims = [cv2.resize(np.frombuffer(b, np.uint8).reshape(ink.H, ink.W, 3), (360, 640), interpolation=cv2.INTER_AREA) for b in p.imap(_frame, [min(max(0, x), n - 1) for x in f])]
        ims += [np.zeros_like(ims[0])] * (-len(ims) % min(8, len(ims))); c = min(8, len(ims)); cv2.imwrite(out, np.vstack([np.hstack(ims[i:i + c]) for i in range(0, len(ims), c)])); print('sheet', out); return
    tmp = tempfile.mkdtemp(prefix='penletter-'); vid, wav = os.path.join(tmp, 'v.mp4'), os.path.join(tmp, 's.wav')
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (ink.W, ink.H), '-r', str(ink.FPS), '-i', '-', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '18'), '-preset', os.environ.get('CQ_PRESET', 'medium'), '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    with Pool(jobs, _init, (slug,)) as p:
        for i, b in enumerate(p.imap(_frame, range(n), 2)):
            enc.stdin.write(b)
            if i % 100 == 0: print('frame', i, 'of', n, flush=True)
        enc.stdin.close(); track = p.map(_nibs, range(n), 8) if scr == 'on' else []
    if enc.wait(): sys.exit('encode failed')
    sound(vid, wav, song_dir, L.T0, n, ink.FPS, track, out)
    with open(out[:-4] + '.json', 'w') as f: json.dump(dict(K.record(), plan=dict(t0=L.T0, t1=L.T1)), f, ensure_ascii=False)
    for x in (vid, wav): os.remove(x)
    os.rmdir(tmp); print('done', out, '%.1f s' % (n / ink.FPS))


if __name__ == '__main__': main()
