#!/usr/bin/env python3
"""A lyric gag verse as a banknote engraving come alive (engine `banknote` of the `gags` style, 2026-12-22).

    python studio/gags_banknote.py studio/songs/wont-be-the-same-again SEED OUT.mp4 [--frames 1.2,5.6 --sheet X.png (stills, seconds from the start)]

The money is our own: a Quarter Note, worth one quarter note. Intaglio greens and one foil, everything shaded by line. numpy + OpenCV + a page of C
(needs gcc): no browser, no GPU.
  studio/banknote/ink.py + engrave.c   the line work, guilloche, lettering, foil      cast.py   people and things      film.py   the staging
studio/gags_video.py calls main(song_dir, seed, out, verse); another song exits 3 (it has no staging here)."""
import json, os, subprocess, sys, tempfile
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
FPS, SLUG = 30, 'wont-be-the-same-again'
_S = {}


def _init(song_dir):
    import cv2; cv2.setNumThreads(1)
    from banknote import film as F
    with open(os.path.join(song_dir, 'lines.json'), encoding='utf-8') as fh: _S['w'] = [(w, round(s - F.T0, 3)) for _e, ws in json.load(fh) for w, s in ws if F.T0 <= s < F.T1 - .05]
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as fh: _S.update(F=F, credit=json.load(fh)['title'] + ' · @close__quarters')


def frame(i): return _S['F'].draw(i / FPS, _S['w'], _S['credit'])
def _bytes(i): return frame(i).tobytes()


def main(song_dir, seed, out, verse=None):
    if os.path.basename(os.path.normpath(song_dir)) != SLUG: print('no banknote staging for', song_dir); sys.exit(3)
    import cv2, numpy as np, knobs as K, pagetake as PT
    _init(song_dir); F = _S['F']; n = int((F.T1 - F.T0) * FPS); jobs = min(4, os.cpu_count() or 2); K.pick('verse', [(verse or {}).get('key', 'banknote')], __import__('random').Random(seed))
    k = next((a for a in ('--at', '--frames') if a in sys.argv), None)
    if k:
        ims = [frame(min(n - 1, int(round(float(x) * FPS)))) for x in sys.argv[sys.argv.index(k) + 1].split(',')]; X = sys.argv[sys.argv.index('--sheet') + 1]
        if len(ims) > 1: c = min(8, len(ims)); w = 1080 // (2 if len(ims) < 5 else 3); ims = [cv2.resize(x, (w, w * 16 // 9), interpolation=cv2.INTER_AREA) for x in ims]; ims += [np.zeros_like(ims[0])] * (-len(ims) % c); ims = [np.vstack([np.hstack(ims[i:i + c]) for i in range(0, len(ims), c)])]
        cv2.imwrite(X, ims[0]); print('sheet', X); return
    tmp = tempfile.mkdtemp(prefix='banknote-'); vid = os.path.join(tmp, 'v.mp4')
    # fine lines are dear to the encoder: a high ceiling
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '19'), '-preset', os.environ.get('CQ_PRESET', 'medium'), '-maxrate', '18M', '-bufsize', '36M', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    with Pool(jobs, _init, (song_dir,)) as p:
        for i, b in enumerate(p.imap(_bytes, range(n), 2)):
            enc.stdin.write(b)
            if i % 60 == 0: print('frame', i, 'of', n, flush=True)
    enc.stdin.close()
    if enc.wait(): sys.exit('encode failed')
    d = n / FPS; r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-ss', '%.3f' % F.T0, '-t', '%.3f' % d, '-i', PT.master_of(song_dir), '-map', '0:v', '-map', '1:a', '-af', 'afade=t=in:d=0.02,afade=t=out:st=%.3f:d=0.04' % (d - .04), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-600:])
    with open(out[:-4] + '.json', 'w') as f: json.dump(dict(K.record(), plan=dict(t0=F.T0, t1=F.T1)), f, ensure_ascii=False)
    os.remove(vid); os.rmdir(tmp); print('done', out, '%.1f s' % d)


if __name__ == '__main__': main(sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]))
