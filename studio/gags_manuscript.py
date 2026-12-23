#!/usr/bin/env python3
"""A lyric gag verse as an illuminated manuscript that comes alive (engine `manuscript` of the `gags` style, 2026-12-22).

    python studio/gags_manuscript.py studio/songs/evil-close-quarters SEED OUT.mp4 [--frames 1.2,5.6 --sheet X.png (stills, seconds from the start)]

Vellum, iron-gall ink, tempera, gold leaf that takes the light. Drawn in cairo, lit by studio/manuscript/vellum.py: no browser, no GPU.
  studio/manuscript/kit.py    pen, tempera, lettering        folk.py    people, animals, frames
  studio/manuscript/vellum.py the surface, the gold, the page turn        <slug with _>.py    one song's staging
studio/gags_video.py calls main(song_dir, seed, out, verse); a song without staging exits 3."""
import importlib, json, os, subprocess, sys, tempfile
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'manuscript'))
FPS = 30
_S = {}


def staging(slug): return slug.replace('-', '_')
def has(slug): return os.path.exists(os.path.join(HERE, 'manuscript', staging(slug) + '.py'))


def _init(song_dir):
    import cv2; cv2.setNumThreads(1)
    slug = os.path.basename(os.path.normpath(song_dir)); m = importlib.import_module(staging(slug))
    with open(os.path.join(song_dir, 'lines.json'), encoding='utf-8') as fh: m.load([(w, round(s - m.T0, 3)) for _e, ws in json.load(fh) for w, s in ws if m.T0 <= s < m.T1 - .05])
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as fh: _S.update(m=m, title=json.load(fh)['title'])


def _shot(k, t, tl):
    """Scene k at time t: drawn, lit, leaning."""
    import math, kit, vellum as V
    m = _S['m']; _a, _b, draw, cam, page = m.SCENES()[k]; cx, cy, z, ro = cam(t); a = math.radians(ro); ca, sa = math.cos(a), math.sin(a)
    p = kit.Pen(V.BW, V.BH, t); c = p.c; c.translate(V.BW / 2, V.BH / 2); c.rotate(a); c.scale(z, z); c.translate(-cx, -cy); draw(p, t); m.over(p, t)
    inv = (ca / z, sa / z, cx - (ca * V.BW / 2 + sa * V.BH / 2) / z, -sa / z, ca / z, cy - (-sa * V.BW / 2 + ca * V.BH / 2) / z)
    return V.tilt(V.light(p.array(), inv, page or (-10, -14, 1094, 1938), t, m.flash(t)), *tl)


def frame(i):
    import numpy as np, cv2, kit, vellum as V
    m = _S['m']; t = i / FPS; S = m.SCENES(); k = next(j for j, s in enumerate(S) if s[0] <= t < s[1]); tl = m.tilt(t); im = None
    for j, d in m.TURNS():
        c = S[j][1]
        if c - d * .35 <= t < c + d * .65: im = V.turn(_shot(j, t, tl), _shot(j + 1, t, tl), (t - c + d * .35) / d)
    if im is None: im = _shot(k, t, tl)
    dark = im[190:250, 200:800].mean() < 118; a, b = (36, 24, 20), (242, 226, 190); p = kit.Pen(V.W, V.H, 0.); p.small([(_S['title'] + '  ·  @close__quarters', -9)], 500, 232, 38, b if dark else a, None, a if dark else b, weight='Bold')
    a = p.array().astype(np.float32); y0, y1 = 180, 260; im[y0:y1] = np.clip(im[y0:y1] * (1 - a[y0:y1, :, 3:] / 255) + a[y0:y1, :, :3], 0, 255).astype(np.uint8); return im


def _bytes(i): return frame(i).tobytes()


def main(song_dir, seed, out, verse=None):
    slug = os.path.basename(os.path.normpath(song_dir))
    if not has(slug): print('no manuscript staging for', slug); sys.exit(3)
    import cv2, numpy as np, knobs as K, pagetake as PT
    _init(song_dir); m = _S['m']; n = int(round((m.T1 - m.T0) * FPS)); jobs = min(4, os.cpu_count() or 2); K.pick('verse', [(verse or {}).get('key', 'manuscript')], __import__('random').Random(seed))
    k = next((a for a in ('--at', '--frames') if a in sys.argv), None)
    if k:
        ims = [frame(min(n - 1, int(round(float(x) * FPS)))) for x in sys.argv[sys.argv.index(k) + 1].split(',')]; X = sys.argv[sys.argv.index('--sheet') + 1]
        if len(ims) > 1: c = min(8, len(ims)); w = 1080 // (2 if len(ims) < 5 else 3); ims = [cv2.resize(x, (w, w * 16 // 9), interpolation=cv2.INTER_AREA) for x in ims]; ims += [np.zeros_like(ims[0])] * (-len(ims) % c); ims = [np.vstack([np.hstack(ims[i:i + c]) for i in range(0, len(ims), c)])]
        cv2.imwrite(X, ims[0]); print('sheet', X); return
    tmp = tempfile.mkdtemp(prefix='manuscript-'); vid = os.path.join(tmp, 'v.mp4'); frame(0)                                      # one frame here first: numba compiles once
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
