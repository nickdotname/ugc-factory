#!/usr/bin/env python3
"""A lyric gag verse told by the stained glass of a dark cathedral (engine `glass` of the `gags` style, 2026-12-22).

    python studio/gags_glass.py studio/songs/myth-of-sisyphus SEED OUT.mp4 [--frames 1.2,5.6 --sheet X.png (stills, seconds from the start)]

Every window is drawn in cairo as leaded glass, hung in a stone nave drawn by Mesa on the CPU, and the sun comes through it: on the stone, in the dust.
  studio/stained/kit.py    panes, lead, lettering, borders      cast.py   Dylan, mouse, fish, dice, cards, cookies
  studio/stained/nave.py   the cathedral and its light          film.py   the staging: one joke a phrase, the camera, the weather
studio/gags_video.py calls main(song_dir, seed, out, verse); another song exits 3 (it has no staging here). Needs EGL (libegl1, libgl1-mesa-dri)."""
import json, os, subprocess, sys, tempfile
from multiprocessing import get_context

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
FPS, SLUG = 30, 'myth-of-sisyphus'
_S = {}


def _credit(im):
    """Song and page, cut small into the stone above the window."""
    import numpy as np
    if 'c' not in _S:
        from PIL import Image, ImageDraw, ImageFont, ImageFilter
        f = ImageFont.truetype(os.path.join(HERE, '..', 'fonts', 'GermaniaOne-Regular.ttf'), 38); a, b = Image.new('L', (1080, 80), 0), Image.new('L', (1080, 80), 0); ImageDraw.Draw(a).text((500, 40), _S['credit'], font=f, fill=255, anchor='mm'); ImageDraw.Draw(b).text((500, 41), _S['credit'], font=f, fill=255, anchor='mm', stroke_width=5); _S['c'] = [np.asarray(x, np.float32)[:, :, None] / 255 for x in (a, b.filter(ImageFilter.GaussianBlur(4)))]
    a, b = _S['c']; r = im[178:258].astype(np.float32); im = im.copy(); im[178:258] = np.clip((r * (1 - .8 * b)) * (1 - a) + a * np.array((186, 222, 246), np.float32), 0, 255).astype(np.uint8); return im


def _init(song_dir):
    os.environ.setdefault('LP_NUM_THREADS', '1')
    import cv2; cv2.setNumThreads(1)
    from stained import film as F
    with open(os.path.join(song_dir, 'lines.json'), encoding='utf-8') as fh: ws = [(w, round(s - F.T0, 3)) for _e, ws in json.load(fh) for w, s in ws if F.T0 <= s < F.T1 - .05]
    F.load(ws); F.TH[:] = [s for w, s in ws if w == 'the']       # the four "the": mice, mice, rice, spice
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as fh: _S.update(credit=json.load(fh)['title'] + '  ·  @close__quarters')
    _S.update(F=F, film=F.Film())


def frame(i): return _credit(_S['film'].frame(i, FPS))
def _bytes(i): return frame(i).tobytes()


def main(song_dir, seed, out, verse=None):
    if os.path.basename(os.path.normpath(song_dir)) != SLUG: print('no stained glass staging for', song_dir); sys.exit(3)
    import cv2, numpy as np, knobs as K, pagetake as PT
    from stained import film as F
    n = int(round((F.T1 - F.T0) * FPS)); jobs = min(4, os.cpu_count() or 2); K.pick('verse', [(verse or {}).get('key', 'glass')], __import__('random').Random(seed))
    k = next((a for a in ('--at', '--frames') if a in sys.argv), None)
    if k:
        _init(song_dir); ims = [frame(min(n - 1, int(round(float(x) * FPS)))) for x in sys.argv[sys.argv.index(k) + 1].split(',')]; X = sys.argv[sys.argv.index('--sheet') + 1]
        if len(ims) > 1: c = min(8, len(ims)); w = 1080 // (2 if len(ims) < 5 else 3); ims = [cv2.resize(x, (w, w * 16 // 9), interpolation=cv2.INTER_AREA) for x in ims]; ims += [np.zeros_like(ims[0])] * (-len(ims) % c); ims = [np.vstack([np.hstack(ims[i:i + c]) for i in range(0, len(ims), c)])]
        cv2.imwrite(X, ims[0]); print('sheet', X); return
    tmp = tempfile.mkdtemp(prefix='glass-'); vid = os.path.join(tmp, 'v.mp4')
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '18'), '-preset', os.environ.get('CQ_PRESET', 'medium'), '-maxrate', '16M', '-bufsize', '32M', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    with get_context('spawn').Pool(jobs, _init, (song_dir,)) as p:                 # spawn: a GL context does not survive a fork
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
