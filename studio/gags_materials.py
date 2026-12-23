#!/usr/bin/env python3
"""A lyric gag verse run through many materials in one take (engine `materials` of the `gags` style, 2026-12-22).

    python studio/gags_materials.py studio/songs/myth-of-sisyphus SEED OUT.mp4 [--frames 1.2,5.6 --sheet X.png] [--mat lava] [--ss 1.25]

Cartoon Dylan and Nick run, a ball after them, and on every bar line the world turns into another stuff: a vinyl toy set, cross-stitch, sushi,
chalk, lava, an X-ray, balloons, a circuit board, felt. One run and one camera feed them all; a material is one file.
  studio/materials/rig.py      the run cycle and the acting            film.py   the passes, the words, the camera's numbers
  studio/materials/scene.glsl  runners, ball, words (distance fields)  seam.glsl how one material grows out of the other     mats/*.glsl  the stuffs
  studio/materials/<slug with _>.py   one song's staging
Drawn with studio/gl.py's off-screen GL (Mesa on a runner, no GPU). studio/gags_video.py calls main(); a song without staging exits 3."""
import importlib, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
FPS = 30


def staging(slug): return slug.replace('-', '_')
def has(slug): return os.path.exists(os.path.join(HERE, 'materials', staging(slug) + '.py'))


def words_of(song_dir, t0, t1):
    with open(os.path.join(song_dir, 'lines.json'), encoding='utf-8') as fh: return [(w, round(s - t0, 3)) for _e, ws in json.load(fh) for w, s in ws if t0 <= s < t1 - .05]


def main(song_dir, seed, out, verse=None):
    slug = os.path.basename(os.path.normpath(song_dir))
    if not has(slug): print('no materials staging for', slug); sys.exit(3)
    import cv2, numpy as np, knobs as K, pagetake as PT
    from materials import film as F
    m = importlib.import_module('materials.' + staging(slug)); n = int(round(m.DUR * FPS)); K.pick('verse', [(verse or {}).get('key', 'materials')], __import__('random').Random(seed))
    arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as fh: title = json.load(fh)['title']
    f = F.Film(m, words_of(song_dir, m.T0, m.T1), float(arg('--ss', os.environ.get('CQ_SS', '1'))), arg('--mat', (verse or {}).get('mat'))); cr = F.credit('%s  ·  @close__quarters' % title)
    draw = lambda i: cr(f.frame(i / n * m.DUR))
    at = arg('--at', arg('--frames'))
    if at:
        ims = [draw(min(n - 1, int(round(float(x) * FPS)))) for x in at.split(',')]; X = arg('--sheet')
        if len(ims) > 1: c = min(8, len(ims)); w = 540 if len(ims) < 5 else 360; ims = [cv2.resize(x, (w, w * 16 // 9), interpolation=cv2.INTER_AREA) for x in ims]; ims += [np.zeros_like(ims[0])] * (-len(ims) % c); ims = [np.vstack([np.hstack(ims[i:i + c]) for i in range(0, len(ims), c)])]
        cv2.imwrite(X, ims[0]); print('sheet', X); return
    tmp = tempfile.mkdtemp(prefix='materials-'); vid = os.path.join(tmp, 'v.mp4')
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '18'), '-preset', os.environ.get('CQ_PRESET', 'medium'), '-maxrate', '16M', '-bufsize', '32M', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    for i in range(n):
        enc.stdin.write(draw(i).tobytes())
        if i % 50 == 0: print('frame', i, 'of', n, flush=True)
    enc.stdin.close()
    if enc.wait(): sys.exit('encode failed')
    d = n / FPS; r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-ss', '%.3f' % m.T0, '-t', '%.3f' % d, '-i', PT.master_of(song_dir), '-map', '0:v', '-map', '1:a', '-af', 'afade=t=in:d=0.012,afade=t=out:st=%.3f:d=0.03' % (d - .035), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-600:])
    with open(out[:-4] + '.json', 'w') as fh: json.dump(dict(K.record(), plan=dict(t0=m.T0, t1=m.T1)), fh, ensure_ascii=False)
    os.remove(vid); os.rmdir(tmp); print('done', out, '%.1f s' % d)


if __name__ == '__main__': main(sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]))
