#!/usr/bin/env python3
"""A lyric verse in living oil paint (engine `oil` of the `gags` style, 2026-12-23).

    python studio/gags_oil.py studio/songs/prologue SEED OUT.mp4 [--frames 1.2,5.6 --sheet X.png (stills, seconds from the start)]

Every frame is some twenty thousand brush strokes that sit on things in space, ride with them and slide along their form; each leaves colour and
relief, and a lamp rakes across the relief. No footage, no model, no known painting. numba does the brushwork on the CPU.
  studio/oil/brushwork.py the brush, the relief, the lamp        forms.py    strokes in space, tubes, balls, the camera
  studio/oil/figures.py Dylan, hands                           letters.py  the words, stroke by stroke        <slug with _>.py   one song's staging
studio/gags_video.py calls main(song_dir, seed, out, verse); a song without staging exits 3. CQ_SPAN=a,b draws only those seconds, silent."""
import importlib, json, os, subprocess, sys, tempfile
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'oil'))
FPS = 30
_S = {}


def staging(slug): return slug.replace('-', '_')
def has(slug): return os.path.exists(os.path.join(HERE, 'oil', staging(slug) + '.py'))


def credit(title):
    """The song and the page, small, y 218: cream with a dark edge."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('RGBA', (1080, 60), (0, 0, 0, 0)); f = ImageFont.truetype(os.path.join(HERE, '..', 'fonts', 'Poppins-Bold.ttf'), 27); ImageDraw.Draw(im).text((495, 28), title + '  ·  @close__quarters', (255, 248, 226, 255), font=f, anchor='mm', stroke_width=4, stroke_fill=(30, 14, 52, 235)); return np.asarray(im).astype(np.float32)


def _init(song_dir):
    import cv2; cv2.setNumThreads(1)
    slug = os.path.basename(os.path.normpath(song_dir)); m = importlib.import_module(staging(slug))
    with open(os.path.join(song_dir, 'lines.json'), encoding='utf-8') as fh: m.load([(w, round(s - m.T0, 3)) for _e, ws in json.load(fh) for w, s in ws if m.T0 <= s < m.T1])
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as fh: _S.update(m=m, credit=credit(json.load(fh)['title']))


def frame(i):
    import numpy as np, brushwork as paint
    from forms import rgb
    m = _S['m']; R, base = m.scene(i / FPS); col, hgt = paint.canvas(rgb(base[0]), rgb(base[1])); paint.raster(col, hgt, R.astype(np.float32), paint.A, paint.Z, paint.M); im = paint.light(col, hgt)
    c = _S['credit']; a = c[..., 3:] / 255; y = 200; im[y:y + 60] = np.clip(im[y:y + 60] * (1 - a) + c[..., 2::-1] * a, 0, 255).astype(np.uint8); return im


def _bytes(i): return frame(i).tobytes()


def main(song_dir, seed, out, verse=None):
    slug = os.path.basename(os.path.normpath(song_dir))
    if not has(slug): print('no oil staging for', slug); sys.exit(3)
    import cv2, numpy as np, knobs as K, pagetake as PT
    _init(song_dir); m = _S['m']; n = int(round((m.T1 - m.T0) * FPS)); jobs = min(4, os.cpu_count() or 2); K.pick('verse', [(verse or {}).get('key', 'oil')], __import__('random').Random(seed))
    if '--frames' in sys.argv:
        ims = [frame(min(n - 1, int(round(float(x) * FPS)))) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; X = sys.argv[sys.argv.index('--sheet') + 1]
        if len(ims) > 1: c = min(8, len(ims)); ims = [cv2.resize(x, (540, 960), interpolation=cv2.INTER_AREA) for x in ims]; ims += [np.zeros_like(ims[0])] * (-len(ims) % c); ims = [np.vstack([np.hstack(ims[i:i + c]) for i in range(0, len(ims), c)])]
        cv2.imwrite(X, ims[0]); print('sheet', X); return
    span = os.environ.get('CQ_SPAN'); a, b = [int(round(float(x) * FPS)) for x in span.split(',')] if span else (0, n); b = min(b, n)
    tmp = tempfile.mkdtemp(prefix='oil-'); vid = out if span else os.path.join(tmp, 'v.mp4'); frame(a)                                     # one frame here first: numba compiles once
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '18'), '-preset', os.environ.get('CQ_PRESET', 'medium'), '-maxrate', '18M', '-bufsize', '36M', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    with Pool(jobs, _init, (song_dir,)) as p:
        for i, x in enumerate(p.imap(_bytes, range(a, b), 2)):
            enc.stdin.write(x)
            if i % 100 == 0: print('frame', i, 'of', b - a, flush=True)
    enc.stdin.close()
    if enc.wait(): sys.exit('encode failed')
    if span: os.rmdir(tmp); print('part', out); return
    d = n / FPS; r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-ss', '%.3f' % m.T0, '-t', '%.3f' % d, '-i', PT.master_of(song_dir), '-map', '0:v', '-map', '1:a', '-af', 'afade=t=in:d=0.02,afade=t=out:st=%.3f:d=0.05' % (d - .05), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-600:])
    with open(out[:-4] + '.json', 'w') as f: json.dump(dict(K.record(), plan=dict(t0=m.T0, t1=m.T1)), f, ensure_ascii=False)
    os.remove(vid); os.rmdir(tmp); print('done', out, '%.1f s' % d)


if __name__ == '__main__': main(sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]))
