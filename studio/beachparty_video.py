"""`beachparty` (close__quarters): a night beach festival in 3D with the band's song as the set. A one-off film, not a nightly style.
    python studio/beachparty_video.py studio/songs/wont-be-the-same-again 1 out.mp4            # from pictures already rendered: CQ_FRAMES=folder of f0000.exr ..
    python studio/beachparty_video.py studio/songs/wont-be-the-same-again 1 sheet.png --frames 5,150,440    # small stills, rendered here
The pictures come from Blender's Cycles (studio/beachparty/world.py), hours of them, split over jobs by .github/workflows/beach_try.yml, whose last job
runs this file. Without them it ends with code 3, which the nightly reads as "nothing to render". Parts: beachparty/beast.py the species and its dances,
people.py the two at the decks, plan.py shots, story and camera, tune.py beats and stems, film.py the finishing."""
import glob, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'beachparty')]
import numpy as np
import tune
FPS = 30


def flashes(luma):
    """The most light-dark-light flashes in any second. luma: small grey pictures 0..1. A change counts when a quarter of the picture moves by a tenth or
    more of full brightness the same way while the darker of the two is below .8 (the WCAG 2.3.1 general flash rule)."""
    L = np.asarray(luma, np.float32); n = len(L); ref = L[0].copy(); d = np.zeros(L[0].shape, np.int8); turns = []      # per pixel: the last extreme, and which way it last went
    for i in range(1, n):
        x = L[i]; up = (x - ref >= .1) & (ref < .8); dn = (ref - x >= .1) & (x < .8); nu, nd = up & (d != 1), dn & (d != -1)
        if max(nu.mean(), nd.mean()) >= .25: turns.append(i)
        d[up] = 1; d[dn] = -1; go = ((d >= 0) & (x > ref)) | ((d <= 0) & (x < ref)); ref = np.where(go | up | dn, x, ref)
    return max((sum(a <= t < a + FPS for t in turns) for a in range(n)), default=0) / 2, turns


def main():
    song, seed, out = sys.argv[1], sys.argv[2], sys.argv[3]; slug = os.path.basename(os.path.normpath(song)); T = tune.load(slug); credit = '%s  \u00b7  %s' % (T['title'], T['artist'])
    if '--frames' in sys.argv:
        import film; F = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; d = tempfile.mkdtemp(prefix='beach-'); json.dump(T, open(d + '/tune.json', 'w')); json.dump(dict(tune=d + '/tune.json', out=d, frames=F, res=[270, 480], samples=12), open(d + '/job.json', 'w'))
        subprocess.run([os.environ.get('CQ_BPY') or sys.executable, os.path.join(HERE, 'beachparty', 'world.py'), d + '/job.json'], check=True); film.sheet([f'{d}/f{i:04d}.exr' for i in F], out, min(6, len(F)), 360, credit); return
    src = os.environ.get('CQ_FRAMES', ''); P = [os.path.join(src, f'f{i:04d}.exr') for i in range(T['n'])]; miss = [p for p in P if not os.path.exists(p)]
    if not src or miss: print('not rendered: %d of %d pictures are missing (see .github/workflows/beach_try.yml)' % (len(miss), len(P))); sys.exit(3)
    import film, cv2; from concurrent.futures import ThreadPoolExecutor
    cv2.setNumThreads(1); film.finish(P[0], 0); tmp = out[:-4] + '.part.mp4'; q = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-ss', '%.4f' % T['t0'], '-t', '%.4f' % (T['n'] / FPS), '-i', os.path.join(song, 'master.ogg'), '-map', '0:v', '-map', '1:a', '-af', 'afade=t=in:d=0.01,afade=t=out:st=%.3f:d=0.03' % (T['n'] / FPS - .03),
        '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    small = []
    with ThreadPoolExecutor(os.cpu_count() or 2) as ex:
        for a in range(0, len(P), 16):
            for x in ex.map(lambda i: film.finish(P[i], i, credit=credit), range(a, min(a + 16, len(P)))): q.stdin.write(x.tobytes()); small.append(cv2.resize(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY), (54, 96), interpolation=cv2.INTER_AREA).astype(np.float32) / 255)
    q.stdin.close()
    if q.wait(): sys.exit('ffmpeg failed')
    os.replace(tmp, out); lin = [np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4) for s in small]; f, t = flashes(lin); print('done', out, 'pictures', len(P), 'worst flashes in a second', f, 'turns at', t)
    json.dump(dict(style='beachparty', song=slug, window=[round(T['t0'], 3), round(T['t1'], 3)], knobs={}, flashes=f), open(out[:-4] + '.json', 'w'))


if __name__ == '__main__': main()
