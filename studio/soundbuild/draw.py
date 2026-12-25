"""Draws frames of a `soundbuild` film: python draw.py DIR 0,1,2,...   (Blender's Python; called by soundbuild_video.py) -> DIR/raw/00000.png"""
import importlib, json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)


def main():
    d = sys.argv[1]; frames = [int(x) for x in sys.argv[2].split(',')]; plan = json.load(open(os.path.join(d, 'plan.json'))); line = np.load(os.path.join(d, 'line.npz')); film = importlib.import_module(plan['story'])
    os.makedirs(os.path.join(d, 'raw'), exist_ok=True); fps = plan['n'] / plan['dur']; sc = float(os.environ.get('CQ_SB_SCALE') or .6); spp = int(os.environ.get('CQ_SB_SPP') or 14)
    for q in plan['shots']:
        fr = [i for i in frames if q['t0'] - 1e-6 <= i / fps < q['t1'] - 1e-6]
        if not fr: continue
        try: one(film, plan, q, line, fr, d, fps, sc, spp)
        except Exception:
            if not os.environ.get('CQ_SB_DRAFT'): raise
            import traceback, cv2; print('LOST', q['shot'], traceback.format_exc()[-600:], flush=True); [cv2.imwrite(os.path.join(d, 'raw', '%05d.png' % i), np.full((48, 27, 3), 40, 'u1')) for i in fr]


def one(film, plan, q, line, fr, d, fps, sc, spp):
    import bl, kit
    t = time.time(); bl.PICS.clear(); bl.RNG[0] = np.random.default_rng(5); kit._K.clear(); s = bl.start((int(round(1080 * sc / 2)) * 2, int(round(1920 * sc / 2)) * 2), spp); c = s.cycles; c.max_bounces = 4; c.diffuse_bounces = 1; c.glossy_bounces = 3; c.adaptive_threshold = .08; c.adaptive_min_samples = 6; c.use_light_tree = False; shot = film.SHOTS[q['shot']](plan, q, line); shot.build(); t1 = time.time()
    for i in fr:
        shot.go(i / fps); p = os.path.join(d, 'raw', '%05d.png' % i); bl.shoot(p + '.part.png'); os.replace(p + '.part.png', p)
    print('%-8s %3d frames, built in %.0f s, %.1f s a frame' % (q['shot'], len(fr), t1 - t, (time.time() - t1) / len(fr)), flush=True)


if __name__ == '__main__': main()
