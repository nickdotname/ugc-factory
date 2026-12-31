#!/usr/bin/env python3
"""Draws frames of the film: Blender for the light, painter.py for the paint.   render.py --frames 0-90 | 3,40,77 --out DIR SCALE% SAMPLES [--width 1080]"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, cv2
import painter, stage, timeline as T
film = __import__({'1': 'film', '2': 'film_barber'}.get(T.EP, 'film_' + T.EP))


def main(a):
    fr = a[a.index('--frames') + 1]; out = a[a.index('--out') + 1]; W = int(a[a.index('--width') + 1]) if '--width' in a else 1080; num = [int(x) for x in a[a.index('--out') + 2:] if x.isdigit()][:2] or [50, 14]; H = W * 16 // 9; F = [int(x) for x in fr.split(',')] if '-' not in fr else list(range(*[int(x) for x in fr.split('-')])); os.makedirs(out, exist_ok=True)
    M = film.Film(); S = stage.Stage(W * num[0] // 100, H * num[0] // 100, num[1]); P = painter.Painter(W, H, 1); now = None
    for f in F:
        t0 = time.time(); t = f / 30; sh = M.of(t); m, c, (li, wo) = M.at(t); mk = lambda c: painter.Cam(c[0], c[1], c[2], W, H, c[3] if len(c) > 3 else 0.)
        if now != sh[0]:
            # BUSY: shots where things come and go, looked at ten times a second when the strokes are planted
            ts = np.linspace(sh[0], sh[1] - 1 / 30, max(5, int((sh[1] - sh[0]) * 10)) if sh[2].__name__ in getattr(M, 'BUSY', ()) else 5); g = [M.at(x) for x in ts]; P.seed = 1 + int(sh[0] * 30); n = P.plant([x[0].V for x in g], g[0][0].F, [x[0].D for x in g], g[0][0].S, [mk(x[1]) for x in g]); now = sh[0]; print('@@ shot %.2f %s %d verts %d strokes %.1f s' % (sh[0], sh[2].__name__, len(m.V), n, time.time() - t0), flush=True)
        big = 1.35 if sh[2].__name__ in ('wide', 'pile', 'walk', 'lastone', 'rise', 'kid', 'kid2', 'back', 'faces', 'dish', 'hush', 'road', 'moon', 'home', 'hush', 'all_', 'light', 'stare', 'front', 'photo', 'seat', 'ring', 'give') else 1.; S.sc.render.resolution_percentage = round(100 * big); S.world(*wo); [S.light(*q) for q in li]; S.only({q[0] for q in li}); S.set(m.V, m.F, m.C, m.E); cam = mk(c); t1 = time.time(); L = S.shoot(cam, os.path.join(out, '_l%d.png' % os.getpid())); t2 = time.time(); jit, laid = M.pulse(t) if hasattr(M, 'pulse') else (1., 0); im = P.frame(m.V, m.F, cam, L, f + painter.HOLD * laid, jit); cv2.imwrite(os.path.join(out, '%05d.jpg' % f), (im[..., ::-1] * 255 + .5).clip(0, 255).astype('u1'), [cv2.IMWRITE_JPEG_QUALITY, 95]); print('@@ %d %s %d strokes  pose %.1f light %.1f paint %.1f' % (f, sh[2].__name__, P.count, t1 - t0, t2 - t1, time.time() - t2), flush=True)
    os.remove(os.path.join(out, '_l%d.png' % os.getpid()))


if __name__ == '__main__': main(sys.argv[1:])
