#!/usr/bin/env python3
"""A lyric gag verse on a Greek vase that comes alive (engine `vase` of the `gags` style, 2026-12-22).

    python studio/gags_vase.py studio/songs/suspended SEED OUT.mp4 [--frames 1.2,5.6 --sheet X.png (stills, seconds from the start)]

One amphora on a column, painted afresh every frame and ray-marched with real glaze: the camera goes round it and every phrase is the next picture.
  studio/vase/wheel.py    the pot, the light, the cracks, the gold (numba)        brush.py    figures, letters, ornament (cairo)
  studio/vase/<slug with _>.py    one song's staging
No browser, no GPU. studio/gags_video.py calls main(song_dir, seed, out, verse); a song without staging exits 3."""
import importlib, json, os, subprocess, sys, tempfile
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'vase'))
FPS = 30
_S = {}


def staging(slug): return slug.replace('-', '_')
def has(slug): return os.path.exists(os.path.join(HERE, 'vase', staging(slug) + '.py'))


def _init(song_dir):
    import cv2, brush, wheel; cv2.setNumThreads(1); m = importlib.import_module(staging(os.path.basename(os.path.normpath(song_dir))))
    with open(os.path.join(song_dir, 'lines.json'), encoding='utf-8') as fh: m.load([(w, round(s - m.T0, 3)) for _e, ws in json.load(fh) for w, s in ws if m.T0 <= s < m.T1])
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as fh: title = json.load(fh)['title']
    win = (-560, -60, 1.); p = brush.Brush(1120, 1100, win, 0.); m.silver(p); wheel.tables()
    c = brush.Brush(1080, 80, (0, 0, 1), 0., True); c.c.set_font_size(1); c.P = brush.RF; txt = '%s  ·  @close__quarters' % title; _S.update(m=m, jug=p.array()[..., :3], jw=win, credit=_credit(txt))


def _credit(txt):
    """Song and page, small, in the font every runner has."""
    import cairocffi as C, numpy as np
    s = C.ImageSurface(C.FORMAT_ARGB32, 1080, 60); c = C.Context(s); c.select_font_face('DejaVu Sans', C.FONT_SLANT_NORMAL, C.FONT_WEIGHT_BOLD); c.set_font_size(29); e = c.text_extents(txt); c.move_to(500 - e[2] / 2, 40); c.text_path(txt); c.set_source_rgba(.05, .04, .04, .85); c.set_line_width(7); c.set_line_join(C.LINE_JOIN_ROUND); c.stroke_preserve(); c.set_source_rgb(.96, .91, .80); c.fill(); s.flush()
    return np.frombuffer(s.get_data(), np.uint8).reshape(60, -1, 4)[:, :1080].copy()


def _blend(im, a, y0=0):
    import numpy as np
    rows = np.flatnonzero(a[..., 3].any(1))
    if len(rows): r0, r1 = rows[0], rows[-1] + 1; k = a[r0:r1].astype(np.float32); q = im[y0 + r0:y0 + r1]; q[:] = np.clip(q * (1 - k[..., 3:] / 255) + k[..., :3], 0, 255).astype(np.uint8)


def frame(i):
    import cv2, brush, wheel as W
    m = _S['m']; t = i / FPS; cam = m.camera(t); win, w, h = W.window(cam); p = brush.Brush(w, h, win, t); m.draw(p, t); a = p.array()[..., :3]
    k = int(abs(m.camera(t + .008)[0] - m.camera(max(0, t - .008))[0]) / (.016 if t > .008 else .008) * W.PX * win[2] / FPS * .45)                  # the shutter: a turning pot smears sideways
    if k > 3: a = cv2.blur(a, (k | 1, 1))
    j = m.jug(t); im = W.shoot(a, win, cam, m.gold(t), m.crack(t), j, m.bump(t), jugtex=_S['jug'], jugwin=_S['jw'], plinth=m.plinth(t))
    o = brush.Brush(W.W, W.H, (0, 0, 1), t, True); m.over(o, t); _blend(im, o.array()); _blend(im, _S['credit'], 192); return im


def _bytes(i): return frame(i).tobytes()


def main(song_dir, seed, out, verse=None):
    slug = os.path.basename(os.path.normpath(song_dir))
    if not has(slug): print('no vase staging for', slug); sys.exit(3)
    import cv2, numpy as np, knobs as K, pagetake as PT
    _init(song_dir); m = _S['m']; n = int(round((m.T1 - m.T0) * FPS)); jobs = min(4, os.cpu_count() or 2); K.pick('verse', [(verse or {}).get('key', 'vase')], __import__('random').Random(seed))
    k = next((a for a in ('--at', '--frames') if a in sys.argv), None)
    if k:
        ims = [frame(min(n - 1, int(round(float(x) * FPS)))) for x in sys.argv[sys.argv.index(k) + 1].split(',')]; X = sys.argv[sys.argv.index('--sheet') + 1]
        if len(ims) > 1: c = min(8, len(ims)); ims = [cv2.resize(x, (405, 720), interpolation=cv2.INTER_AREA) for x in ims]; ims += [np.zeros_like(ims[0])] * (-len(ims) % c); ims = [np.vstack([np.hstack(ims[i:i + c]) for i in range(0, len(ims), c)])]
        cv2.imwrite(X, ims[0]); print('sheet', X); return
    tmp = tempfile.mkdtemp(prefix='vase-'); vid = os.path.join(tmp, 'v.mp4'); frame(0)                                          # one here first: numba compiles once
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '18'), '-preset', os.environ.get('CQ_PRESET', 'medium'), '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    with Pool(jobs, _init, (song_dir,)) as p:
        for i, b in enumerate(p.imap(_bytes, range(n), 2)):
            enc.stdin.write(b)
            if i % 100 == 0: print('frame', i, 'of', n, flush=True)
    enc.stdin.close()
    if enc.wait(): sys.exit('encode failed')
    d = n / FPS; r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-ss', '%.3f' % m.T0, '-t', '%.3f' % d, '-i', PT.master_of(song_dir), '-map', '0:v', '-map', '1:a', '-af', 'afade=t=in:d=0.02,afade=t=out:st=%.3f:d=0.05' % (d - .05), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-600:])
    with open(out[:-4] + '.json', 'w') as f: json.dump(dict(K.record(), plan=dict(t0=m.T0, t1=m.T1)), f, ensure_ascii=False)
    os.remove(vid); os.rmdir(tmp); print('done', out, '%.1f s' % d)


if __name__ == '__main__': main(sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]))
