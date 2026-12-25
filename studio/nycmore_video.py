#!/usr/bin/env python3
"""nyc.daily.aesthetic, style `nycmore` (2026-12-25, paused until Dylan has seen the samples): two finished 3D films of New York, drawn in Blender.

    python studio/nycmore_video.py studio/songs/talk SEED OUT.mp4                         film `pigeon` (CQ_KNOBS='{"film":"pigeon"}')
    python studio/nycmore_video.py studio/songs/SONG SEED SHEET.png --frames 0,45,222     a few pictures
    python studio/nycmore_video.py studio/songs/SONG SEED OUT.mp4 --join DIR              the frames are drawn: sound, a little grain, film

pigeon  the pigeon of Dylan's word game Birdbrain, in 3D, and his first errand: a balloon has his bagel. One take, Brooklyn to the Chrysler to Liberty and home.
ferry   the Staten Island Ferry, and the one passenger who does not look up.
Each belongs to one stretch of one song (times.py): with another song it exits 3. The parts, all in studio/nycmore/: bird.py (Pigeon: the reusable
character), landmarks.py, sculpt.py (Liberty), city.py, props.py, errand.py and ferry.py (what happens when), noises.py, render.py (Blender).
A whole film is hours on two cores: .github/workflows/nycmore_try.yml shares it out over five machines."""
import json, os, subprocess, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from nycmore import times as T
FILMS = {'pigeon': 'talk', 'ferry': 'myth-of-sisyphus'}; FPS, W, H = 30, 1080, 1920


def film_of(song_dir):
    slug = os.path.basename(os.path.normpath(song_dir)); own = [f for f, s in FILMS.items() if s == slug]; f = json.loads(os.environ.get('CQ_KNOBS') or '{}').get('film') or (own[0] if own else None)
    if f is None or FILMS.get(f) != slug: print('nycmore: no film for', slug); sys.exit(3)
    return f


def loud(y):
    r = subprocess.run(['ffmpeg', '-nostats', '-f', 'f32le', '-ar', '48000', '-ac', '2', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'], input=y.astype('f4').tobytes(), capture_output=True).stderr.decode(); return float([x for x in r.split('\n') if 'I:' in x][-1].split()[1])


def sound(M, song_dir, out):
    import soundfile as sf
    SR = 48000; bt = json.load(open(os.path.join(song_dir, 'song.json')))['beat_times']; t0 = bt[M.BEAT0]; n = int(round(M.N / FPS * SR)); p = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.4f' % t0, '-t', '%.4f' % (n / SR + .2), '-i', os.path.join(song_dir, 'master.ogg'), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    # The song is left alone: one constant gain, no gaps, no limiter. The noises go in the room above it and are what gives way.
    y = np.frombuffer(p, 'f4').reshape(-1, 2)[:n].astype(float); y *= min(10 ** ((-11.5 - loud(y)) / 20), .84 / np.abs(y).max()); fo = np.tanh(M.noises(n) * .9); fo = np.clip(fo, -.875 - np.minimum(y, 0), .875 - np.maximum(y, 0))
    m = y + fo; f = int(.005 * SR); m[:f] *= np.linspace(0, 1, f)[:, None]; m[-f:] *= np.linspace(1, 0, f)[:, None]; sf.write(out, m, SR); return dict(t0=t0, lufs=round(loud(m), 1), song=round(loud(y), 1), peak_db=round(float(20 * np.log10(np.abs(m).max())), 1))


def finish(img, i):
    """A touch of bloom, contrast in the middle, grain: what a lens would do."""
    import cv2
    x = img.astype('f4') / 255; x = cv2.resize(x, (W, H), interpolation=cv2.INTER_LANCZOS4) if x.shape[1] != W else x; s = cv2.resize(x, (W // 4, H // 4), interpolation=cv2.INTER_AREA); b = cv2.GaussianBlur(np.maximum(s - .72, 0), (0, 0), 11); x = x + cv2.resize(b, (W, H)) * .55; x = np.clip(x, 0, 1); x = x + .10 * (x - .5) * (1 - np.abs(2 * x - 1)); u = cv2.GaussianBlur(x, (0, 0), 1.6); x = x + .35 * (x - u)
    g = np.random.RandomState(i).normal(0, .010, (H // 2, W // 2, 1)).astype('f4'); x = x + cv2.resize(g, (W, H))[..., None]; return (np.clip(x, 0, 1) * 255 + .5).astype('u1')


def join(M, frames, song_dir, out):
    import cv2
    miss = [i for i in range(M.N) if not os.path.exists(os.path.join(frames, '%05d.png' % i))]
    if miss: sys.exit('missing frames: %s' % miss[:20])
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'a.wav'); s = sound(M, song_dir, wav); print('sound', s, flush=True)
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'slow', '-crf', os.environ.get('CQ_CRF', '17'), '-maxrate', '16M', '-bufsize', '32M', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
        for i in range(M.N): im = finish(cv2.imread(os.path.join(frames, '%05d.png' % i)), i); im = M.words(im, i) if hasattr(M, 'words') else im; p.stdin.write(im.tobytes())
        p.stdin.close(); sys.exit('ffmpeg failed') if p.wait() else None
    return s


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; f = film_of(song_dir)
    if '--frames' in sys.argv: want = sys.argv[sys.argv.index('--frames') + 1]
    elif '--join' in sys.argv: want = None
    else: want = 'all'
    if want is None: d = sys.argv[sys.argv.index('--join') + 1]
    else:
        d = tempfile.mkdtemp(prefix='nycmore-'); fr = want if want != 'all' else ','.join(map(str, range(T.FILMS[f].N))); subprocess.run([sys.executable, os.path.join(HERE, 'nycmore', 'render.py'), f, d, '--frames', fr] + (['--scale', '40', '--spp', '8'] if want != 'all' else []), check=True)
        if want != 'all':
            import cv2, glob
            I = [cv2.resize(cv2.imread(p), (270, 480)) for p in sorted(glob.glob(d + '/*.png'))]; I += [np.zeros_like(I[0])] * (-len(I) % 6); cv2.imwrite(out, np.vstack([np.hstack(I[k:k + 6]) for k in range(0, len(I), 6)])); return
    s = join(T.FILMS[f], d, song_dir, out)
    with open(out[:-4] + '.json', 'w') as h: json.dump(dict(knobs=dict(film=f), plan=s), h)


if __name__ == '__main__': main()
