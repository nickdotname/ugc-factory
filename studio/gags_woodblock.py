#!/usr/bin/env python3
"""A lyric gag verse as a woodblock print come alive (engine `woodblock` of the `gags` style, 2026-12-23).

    python studio/gags_woodblock.py studio/songs/talk SEED OUT.mp4 [--frames 1.2,5.6 --sheet X.png (stills, seconds from the start)]

Knife-cut key lines, a colour block each a hair out of register, bokashi, cherry grain that travels with every layer of a long scroll. All our own
compositions. numpy + a page of C (needs gcc): no browser, no GPU.
  studio/woodblock/block.py + press.c   lines, blocks, grain, lettering      cast.py   people, dogs, water, land      film.py   the staging
studio/gags_video.py calls main(song_dir, seed, out, verse); another song exits 3 (it has no staging here)."""
import json, os, subprocess, sys, tempfile
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
FPS, SLUG = 30, 'talk'
_S = {}


def _init(song_dir):
    from woodblock import film as F
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as fh: _S.update(F=F, credit=json.load(fh)['title'] + ' · @close__quarters')


def frame(i): return _S['F'].draw(i / FPS, _S['credit'])
def _bytes(i): return frame(i).tobytes()


def main(song_dir, seed, out, verse=None):
    if os.path.basename(os.path.normpath(song_dir)) != SLUG: print('no woodblock staging for', song_dir); sys.exit(3)
    import cv2, numpy as np, random, knobs as K, pagetake as PT
    _init(song_dir); F = _S['F']; n = int((F.T1 - F.T0) * FPS); jobs = min(4, os.cpu_count() or 2); K.pick('verse', [(verse or {}).get('key', 'woodblock')], random.Random(seed))
    if '--frames' in sys.argv:
        ims = [frame(min(n - 1, int(round(float(x) * FPS)))) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; X = sys.argv[sys.argv.index('--sheet') + 1]
        if len(ims) > 1: c = min(8, len(ims)); w = 540 if len(ims) < 5 else 360; ims = [cv2.resize(x, (w, w * 16 // 9), interpolation=cv2.INTER_AREA) for x in ims]; ims += [np.zeros_like(ims[0])] * (-len(ims) % c); ims = [np.vstack([np.hstack(ims[i:i + c]) for i in range(0, len(ims), c)])]
        cv2.imwrite(X, ims[0]); print('sheet', X); return
    tmp = tempfile.mkdtemp(prefix='woodblock-'); vid = os.path.join(tmp, 'v.mp4')
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '19'), '-preset', os.environ.get('CQ_PRESET', 'medium'), '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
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
