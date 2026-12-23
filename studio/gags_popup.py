#!/usr/bin/env python3
"""A lyric gag verse as a pop-up book (engine `popup` of the `gags` style, 2026-12-22): thick printed card that folds up as the pages turn, lit from inside.

    python studio/gags_popup.py studio/songs/full-ride SEED OUT.mp4 [--frames 1.2,5.6 --sheet X.png [--w 540] (stills, seconds from the start)]

Real 3D, drawn with OpenGL on the processor (moderngl over EGL and llvmpipe, as studio/gl.py): no browser, no GPU.
  studio/popup/press.py   the printer and the die: art drawn with cairo becomes card with a thickness and real holes
  studio/popup/light.py   lamps with true shadows, light through paper, foil, the lens
  studio/popup/stage.py   the folds: where every panel is, from the angle of the pages alone
  studio/popup/cast.py, sets.py, film.py   the people, the scenery, the staging
studio/gags_video.py calls main(song_dir, seed, out, verse); another song exits 3 (it has no staging here)."""
import json, os, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'popup')]
SLUG = 'full-ride'


def credit(im, text):
    """The song and the page, small, at the top."""
    import cv2, numpy as np
    from press import Pen, word, FONT
    global _CR
    if '_CR' not in globals():
        p = Pen((-.5, -.02, .5, .04), 1080); p.text(text, 0, 0, .0165, track=.05).line('#000000', .006, a=.55); p.text(text, 0, 0, .0165, track=.05).fill('#fff1cf'); _CR = p.array()[0]
    h, w = _CR.shape[:2]; k = im.shape[1] / 1080; a = _CR if k == 1 else cv2.resize(_CR, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); h, w = a.shape[:2]; y = int(190 * k); x = (int(990 * k) - w) // 2 
    x0, x1 = max(x, 0), min(x + w, im.shape[1]); a = a[:, x0 - x:x1 - x]; r = im[y:y + h, x0:x1]; r[:] = np.clip(r * (1 - a[..., 3:]) + 255 * a[..., :3], 0, 255); return im


def main(song_dir, seed, out, verse=None):
    if os.path.basename(os.path.normpath(song_dir)) != SLUG: print('no pop-up staging for', song_dir); sys.exit(3)
    import cv2, numpy as np, film as F, light, knobs as K, pagetake as PT
    K.pick('verse', [(verse or {}).get('key', 'popup')], __import__('random').Random(seed)); arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as fh: cr = json.load(fh)['title'] + '  ·  @close__quarters'
    w = int(arg('--w', 1080)); room = light.Room(w, w * 16 // 9, sm=int(arg('--sm', 1024))); n = int(round(F.DUR * F.FPS)); t0 = time.time()

    def frame(i, prev):
        im, vp = room.draw(*F.world(i / F.FPS), prev, i); return credit(im, cr), vp
    if '--frames' in sys.argv:
        ims = []
        for x in arg('--frames').split(','):
            im, _ = frame(float(x) * F.FPS, None); im = im.copy()
            if '--safe' in sys.argv: s = w / 1080; cv2.rectangle(im, (int(60 * s), int(250 * s)), (int(930 * s), int(1500 * s)), (120, 120, 120), 1); cv2.putText(im, x, (6, 22), 0, .7, (255, 255, 255), 2)
            ims.append(im)
        c = min(int(arg('--cols', 8)), len(ims)); ims += [np.zeros_like(ims[0])] * (-len(ims) % c); cv2.imwrite(arg('--sheet'), np.vstack([np.hstack(ims[i:i + c]) for i in range(0, len(ims), c)])); print('sheet', arg('--sheet'), '%.1f s' % (time.time() - t0)); return
    tmp = tempfile.mkdtemp(prefix='popup-'); vid = os.path.join(tmp, 'v.mp4')
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (room.W, room.H), '-r', str(F.FPS), '-i', '-', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '18'), '-preset', os.environ.get('CQ_PRESET', 'medium'), '-maxrate', '16M', '-bufsize', '32M', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    prev = light.persp(1, 1, .1, 10) @ np.eye(4); prev = None
    for i in range(n):
        im, prev = frame(i, prev); enc.stdin.write(im.tobytes())
        if i % 60 == 0: print('frame', i, 'of', n, '%.0f s' % (time.time() - t0), flush=True)
        if abs(i / F.FPS - .97) < .02 or i == 0: prev = prev if i else None
    enc.stdin.close()
    if enc.wait(): sys.exit('encode failed')
    d = n / F.FPS; r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-ss', '%.3f' % F.T0, '-t', '%.3f' % d, '-i', PT.master_of(song_dir), '-map', '0:v', '-map', '1:a', '-af', 'afade=t=in:d=0.02,afade=t=out:st=%.3f:d=0.04' % (d - .04), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-600:])
    with open(out[:-4] + '.json', 'w') as f: json.dump(dict(K.record(), plan=dict(t0=F.T0, t1=F.T1)), f, ensure_ascii=False)
    os.remove(vid); os.rmdir(tmp); print('done', out, '%.1f s' % d, 'in %.0f s' % (time.time() - t0))


if __name__ == '__main__': main(sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]))
