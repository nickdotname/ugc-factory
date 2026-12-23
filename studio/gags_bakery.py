#!/usr/bin/env python3
"""A lyric gag verse staged in a bakery (engine `bakery` of the `gags` style, 2026-12-22): everyone and every word is dough, crust, icing or jam.

    python studio/gags_bakery.py studio/songs/fixation SEED OUT.mp4 [--frames 1.2,5.6 --sheet X.png (stills, seconds from the start)]

Real 3D drawn on the CPU (moderngl + Mesa llvmpipe, no GPU, no browser, no Blender).
  studio/bakery/oven.py   the renderer: melting blobs, letters of dough, soft light      pastry.py   people, pastries, props, rooms
  studio/bakery/<slug with _>.py   one song's staging
studio/gags_video.py calls main(song_dir, seed, out, verse); a song without staging exits 3."""
import importlib, json, os, subprocess, sys, tempfile, time
from multiprocessing import get_context

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'bakery'))
FPS = 30
_S = {}


def staging(slug): return slug.replace('-', '_')
def has(slug): return os.path.exists(os.path.join(HERE, 'bakery', staging(slug) + '.py'))


def _words(song_dir):
    m = importlib.import_module(staging(os.path.basename(os.path.normpath(song_dir))))
    with open(os.path.join(song_dir, 'lines.json'), encoding='utf-8') as fh: m.load([(w, round(s - m.T0, 3)) for _e, ws in json.load(fh) for w, s in ws if m.T0 <= s < m.T1 + .3])
    return m


def _init(song_dir):
    import numpy as np, cv2, oven
    from PIL import Image, ImageDraw, ImageFont
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as fh: title = json.load(fh)['title']
    im = Image.new('RGBA', (1080, 60)); d = ImageDraw.Draw(im); f = ImageFont.truetype(oven.FONT, 27); s = '%s  ·  @close__quarters' % title; a = np.zeros((60, 1080), np.float32)
    d.text((495, 30), s, font=f, fill=(255, 243, 224, 255), anchor='mm', stroke_width=4, stroke_fill=(60, 26, 12, 255)); _S.update(m=_words(song_dir), st=oven.Stage(), credit=np.asarray(im).astype(np.float32))


def frame(t):
    import numpy as np
    im = _S['m'].shoot(_S['st'], t); a = _S['credit']; k = a[..., 3:] / 255; im[190:250] = (im[190:250] * (1 - k) + a[..., 2::-1] * k).astype(np.uint8); return im
def _bytes(i): return frame(i / FPS).tobytes()


def main(song_dir, seed, out, verse=None):
    slug = os.path.basename(os.path.normpath(song_dir))
    if not has(slug): print('no bakery staging for', slug); sys.exit(3)
    import cv2, numpy as np, knobs as K, pagetake as PT
    m = _words(song_dir); n = int(round((m.T1 - m.T0) * FPS)); K.pick('verse', [(verse or {}).get('key', 'bakery')], __import__('random').Random(seed)); a = sys.argv
    if '--frames' in a:
        _init(song_dir); ims = [frame(float(x)) for x in a[a.index('--frames') + 1].split(',')]; X = a[a.index('--sheet') + 1]
        if len(ims) > 1: c = min(8, len(ims)); q = 540 if len(ims) < 5 else 360; ims = [cv2.resize(x, (q, q * 16 // 9), interpolation=cv2.INTER_AREA) for x in ims]; ims += [np.zeros_like(ims[0])] * (-len(ims) % c); ims = [np.vstack([np.hstack(ims[i:i + c]) for i in range(0, len(ims), c)])]
        cv2.imwrite(X, ims[0]); print('sheet', X); return
    jobs = max(1, min(4, os.cpu_count() or 2)); os.environ['LP_NUM_THREADS'] = '1'; tmp = tempfile.mkdtemp(prefix='bakery-'); vid = os.path.join(tmp, 'v.mp4'); t0 = time.time()          # one picture a core beats one picture on all cores
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '18'), '-preset', os.environ.get('CQ_PRESET', 'medium'), '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    with get_context('spawn').Pool(jobs, _init, (song_dir,)) as p:
        for i, b in enumerate(p.imap(_bytes, range(n), 1)):
            enc.stdin.write(b)
            if i % 30 == 0: print('frame %d of %d, %.0f s' % (i, n, time.time() - t0), flush=True)
    enc.stdin.close()
    if enc.wait(): sys.exit('encode failed')
    d = n / FPS; r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-ss', '%.3f' % m.T0, '-t', '%.3f' % d, '-i', PT.master_of(song_dir), '-map', '0:v', '-map', '1:a', '-af', 'afade=t=in:d=0.02,afade=t=out:st=%.3f:d=0.05' % (d - .05), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-600:])
    with open(out[:-4] + '.json', 'w') as f: json.dump(dict(K.record(), plan=dict(t0=m.T0, t1=m.T1)), f, ensure_ascii=False)
    os.remove(vid); os.rmdir(tmp); print('done', out, '%.1f s of film in %.0f s' % (d, time.time() - t0))


if __name__ == '__main__': main(sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]))
