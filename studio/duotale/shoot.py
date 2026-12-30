#!/usr/bin/env python3
"""Draws a little story.   shoot.py save|mall --stills 0.5,3 OUT.jpg   |   --frames A-B DIR   |   --film DIR OUT.mp4"""
import importlib, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..')]
import numpy as np, cv2


def main(a):
    M = importlib.import_module(a[0])
    if '--film' in a:
        d, out = a[a.index('--film') + 1:][:2]; F = M.Film.__new__(M.Film); look = M.look() if hasattr(M, 'look') else None; song = os.path.join(HERE, '..', 'songs', M.SONG, 'master.ogg'); wav = out[:-4] + '.wav'; import soundtrack; soundtrack.make(M, song, wav)
        p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(M.FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-maxrate', '16M', '-bufsize', '32M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
        fin = finish(M, F)
        for i in range(M.N): p.stdin.write(fin(next(x for x in (cv2.imread('%s/%05d.%s' % (d, i, e)) for e in ('png', 'jpg') if os.path.exists('%s/%05d.%s' % (d, i, e))))[..., ::-1], i).tobytes())
        p.stdin.close(); return p.wait()
    import stage
    F = M.Film(); S = stage.Stage(M.W0, M.H0, M.SPP, M.FLAT, getattr(M, 'BOUNCES', 1)); used = set()
    def draw(i, path):
        m, (e, at, fov), li, wo, roll = F.at(i / M.FPS); S.world(*wo); now = {q[0] for q in li}
        for q in li: S.light(*q)
        for k in set(S.lights) - now: S.lights[k].hide_render = True
        S.set(m.V, m.F, m.C, m.E, m.S); S.shoot(tuple(map(float, e)), tuple(map(float, at)), float(fov), path, roll); im = cv2.imread(path); cv2.imwrite(path, im); return im[..., ::-1]
    if '--stills' in a:
        T, out = a[a.index('--stills') + 1:][:2]; fin = finish(M, F); ims = []
        for t in T.split(','): i = round(float(t) * M.FPS); ims.append(cv2.resize(fin(draw(i, out + '.png'), i, True), (450, 800), interpolation=cv2.INTER_AREA))
        c = 6; ims += [np.zeros_like(ims[0])] * (-len(ims) % c) if len(ims) > c else []; g = np.vstack([np.hstack(ims[k:k + c]) for k in range(0, len(ims), c)]); cv2.imwrite(out, g[..., ::-1]); return 0
    r, d = a[a.index('--frames') + 1:][:2]; os.makedirs(d, exist_ok=True); A, B = map(int, r.split('-')); t0 = time.time()
    for i in range(A, min(B, M.N)):
        p = '%s/%05d.png' % (d, i)
        if not os.path.exists(p): draw(i, d + '/_%d.png' % A); os.replace(d + '/_%d.png' % A, p)
        if i % 30 == 0: print('@@', i, round(time.time() - t0), flush=True)


def finish(M, F):
    if hasattr(M, 'look'): L = M.look()
    else:
        import ps2look; P = ps2look.Post(bloom=.28, thr=.78, trails=.18, bits=5, sat=1.10, haze=((255, 200, 140), .03)); cuts = {round(b * M.FPS) for b in M.B}
        def L(im, i, still=False):
            if still or i in cuts: P.reset()
            return ps2look.to_screen(P(im), 1080, 1920)
    return lambda im, i, still=False: F.over(L(im, i, still) if still else L(im, i), i / M.FPS)


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
