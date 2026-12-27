#!/usr/bin/env python3
"""Style `walkin` (zoom.into.art, 2026-12-25, paused until Dylan has seen the sample): a famous painting hangs on a wall and one thing in it
is wrong; the camera steps through the frame and the picture is a real room made of its own brush strokes; it goes through the door the
painter kept shut, and comes back out to the painting.

    python studio/walkin_video.py studio/songs/myth-of-sisyphus SEED OUT.mp4            (hours on two cores: .github/workflows/walkin_try.yml shares it out)
    python studio/walkin_video.py studio/songs/myth-of-sisyphus SEED SHEET.png --frames 0,45,222
    python studio/walkin_video.py studio/songs/myth-of-sisyphus SEED OUT.mp4 --join DIR  (the frames are drawn: sound, sharpening, film)

The second (2026-12-27): The Starry Night, June 1889 (MoMA; public domain, Wikimedia Commons), on Suspended: village.py, night.py, bake_night.py,
render_night.py. A star has fallen behind the church; on the drums it goes back up and the sky turns.
The first one: The Bedroom, Vincent van Gogh, 1889 (Art Institute of Chicago, CC0, in the art library). studio/walkin/
  bedroom.py  the room measured off the scan, every outline, where each stroke is taken from, and the sources of what is behind the door
  paint.py    more canvas in the painter's own strokes (patches of the scan laid along their seams), and a bristle brush
  bake.py     every wall, floor and cloth painted once      film.py  what happens when      render.py  Blender
From the painter's eye the room IS the scan, pixel for pixel (every surface shows it, bedroom.F/CX/CY/EYE), so the film opens and ends on the
real painting. Knob: painting. It belongs to one stretch of one song: on another it exits 3. Nothing on screen names what the song sings."""
import json, os, subprocess, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from walkin import bedroom, film, night, village
FILMS = {film.SONG: ('bedroom', film), night.SONG: ('starry', night)}; NAME, M = FILMS.get(os.path.basename(os.path.normpath(sys.argv[1])) if len(sys.argv) > 1 else '', ('bedroom', film))      # each film is cut to one song

SR, FPS, W, H = 48000, 30, 1080, 1920; N = round(M.DUR * FPS)


def low(y, fc, order=2, kind='low'):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(order, fc, kind, fs=SR, output='sos'), y, axis=0)


def loud(y):
    r = subprocess.run(['ffmpeg', '-nostats', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'], input=y.astype('f4').tobytes(), capture_output=True).stderr.decode(); return float([x for x in r.split('\n') if 'I:' in x][-1].split()[1])


def foley(n):
    """The film's own noises, made here: steps on boards, the frame going by, a chair that hops, a hinge, leaves, a blanket."""
    r = np.random.RandomState(4); out = np.zeros((n + SR, 2), 'f4')
    def add(t, y, g, pan=0.0): i = int(t * SR); y = y[max(0, -i):]; i = max(0, i); y = y[:max(0, len(out) - i)]; out[i:i + len(y), 0] += y * g * np.sqrt((1 - pan) / 2) * 1.41; out[i:i + len(y), 1] += y * g * np.sqrt((1 + pan) / 2) * 1.41
    def nz(s, lo, hi): y = low(low(r.normal(0, 1, int(s * SR)), hi), lo, 1, 'high'); return y / (np.abs(y).max() + 1e-9)
    x_ = lambda s: np.arange(int(s * SR)) / SR
    def knock(t, f, g, pan): x = x_(.16); add(t, np.sin(2 * np.pi * f * x) * np.exp(-x * 42) + .5 * np.sin(2 * np.pi * f * 2.7 * x) * np.exp(-x * 70) + .5 * nz(.16, 500, 5000) * np.exp(-x * 130), g, pan)
    for k, t in enumerate((1.45, 1.95, 2.5, 3.05, 3.55, 4.05, 4.55, 5.0, 10.0, 10.5, 11.0, 11.55)): knock(t, r.uniform(88, 104), .15, (-1) ** k * .12)
    for b in M.HOPS + M.BACK: knock(b, r.uniform(205, 235), .30, -.45); knock(b + .045, r.uniform(250, 290), .20, -.45)
    x = x_(.9)
    for t in (1.18, 15.08): add(t - .35, nz(.9, 150, 2400) * np.where(x < .35, (x / .35) ** 2, np.exp(-(x - .35) * 9)), .26)
    for t0, d, up in ((2.90, 1.25, 1), (14.75, .95, -1)):                   # the hinge: stick and slip
        x = x_(d); f = np.interp(x, [0, d * .5, d], [310, 420, 350] if up > 0 else [400, 330, 280]) * (1 + .03 * np.sin(2 * np.pi * 7 * x)); ph = np.cumsum(f) / SR; saw = low((ph % 1) - .5, 2600) * (.6 + .4 * np.sign(np.sin(2 * np.pi * 23 * x + 3 * np.sin(5 * x)))); add(t0, saw * np.sin(np.pi * x / d) ** .6, .07, -.3)
    knock(15.92, 120, .28, -.4)
    def leaves(t, d, g, pan=0.0):
        x = x_(d); e = np.interp(x, np.linspace(0, d, 14), r.uniform(.2, 1, 14)) * np.sin(np.pi * np.minimum(1, x / d)) ** .7; add(t, nz(d, 1800, 9000) * e, g, pan)
    leaves(.55, .42, .10, -.6); leaves(M.DROP - .05, .6, .30); leaves(M.DROP + .06, .5, .18, -.5); leaves(M.DROP + .12, .5, .18, .5); leaves(M.BED - .42, .5, .09); leaves(M.DUR - 1.35, .7, .08, -.6)
    x = x_(.45); add(M.HIDE - .18, nz(.45, 200, 1600) * np.sin(np.pi * x / .45) ** 1.2, .20)
    return out[:n]


def sound(song_dir, out):
    """The song is playing behind that door: dull and far while it is shut, all there from the drums on, shut in again at the end. Ends where it starts."""
    import soundfile as sf
    if NAME == 'starry':                                      # the song as it is, from the first second (Dylan: the master is never touched)
        n = int(round(N / FPS * SR)); y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.4f' % M.T0, '-t', '%.4f' % (n / SR + .1), '-i', os.path.join(song_dir, 'master.ogg'), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4').reshape(-1, 2)[:n].copy(); f = int(.008 * SR); y[:f] *= np.linspace(0, 1, f)[:, None]; y[-f:] *= np.linspace(1, 0, f)[:, None]; sf.write(out, y, SR); return 'the master'
    n = int(round(N / FPS * SR)); p = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.4f' % M.T0, '-t', '%.4f' % (n / SR + .2), '-i', os.path.join(song_dir, 'master.ogg'), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    y = np.frombuffer(p, 'f4').reshape(-1, 2)[:n]; t = np.arange(n) / SR; a = np.interp(t, [0, 2.85, 3.9, M.DROP - .03, M.DROP, 14.8, 15.92, 99], [0, 0, .62, .72, 1, 1, 0, 0])[:, None]              # how open the door is to the ear
    far = low(y, 620, 2); r = np.random.RandomState(2); ir = r.normal(0, 1, int(.5 * SR)) * np.exp(-np.arange(int(.5 * SR)) / SR * 11)
    from scipy.signal import fftconvolve
    wet = np.stack([fftconvolve(far[:, c], np.roll(ir, 211 * c))[:n] for c in (0, 1)], 1); wet *= np.sqrt((far ** 2).mean() / ((wet ** 2).mean() + 1e-12)); far = .8 * far + .5 * wet
    i = int(M.DROP * SR); j = int(14.8 * SR); y = y * 10 ** ((-10.3 - loud(y[i:j])) / 20); far = far * 10 ** ((-17.5 - loud(far[:int(2.8 * SR)])) / 20)
    pre = np.interp(t, [0, 3.9, M.DROP - .02, M.DROP], [1.6, 1.6, 1.35, 1])[:, None]; m = y * pre * a + far * np.sqrt(1 - a) + foley(n) * .8; f = int(.006 * SR); m[:f] *= np.linspace(0, 1, f)[:, None]; m[-f:] *= np.linspace(1, 0, f)[:, None]
    m = np.tanh(m * .98) * .93; sf.write(out, m, SR); return dict(before=round(loud(m[:i]), 1), after=round(loud(m[i:j]), 1), all=round(loud(m), 1), peak=round(float(np.abs(m).max()), 2))


def join(frames, song_dir, out):
    import cv2
    miss = [i for i in range(N) if not os.path.exists(os.path.join(frames, '%05d.png' % i))]
    if miss: sys.exit('missing frames: %s' % miss[:20])
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'a.wav'); print('sound', sound(song_dir, wav))
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'slow', '-crf', os.environ.get('CQ_CRF', '17'), '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
        for i in range(N):
            a = cv2.imread(os.path.join(frames, '%05d.png' % i)).astype('f4')
            if a.shape[1] != W: a = cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC); a = a + .45 * (a - cv2.GaussianBlur(a, (0, 0), 1.3))
            p.stdin.write(np.clip(a, 0, 255).astype('u1').tobytes())
        p.stdin.close(); sys.exit(p.returncode) if p.wait() else None


def draw(tmp, frames, scale, spp):
    """Bakes the room's paint once and draws the frames asked for."""
    if NAME == 'starry':
        scan, tex = os.path.join(tmp, 'scan.jpg'), os.path.join(tmp, 'tex'); run = lambda *a: subprocess.run([sys.executable, os.path.join(HERE, 'walkin', a[0]), *a[1:]], check=True); run('bake_night.py', '--fetch', scan); run('bake_night.py', scan, tex)
        run('render_night.py', tex, os.path.join(tmp, 'f'), '--frames', ','.join(map(str, frames)), '--scale', str(scale), '--spp', str(spp)); return os.path.join(tmp, 'f')
    import art
    scan, tex = os.path.join(tmp, 'scan.jpg'), os.path.join(tmp, 'tex')
    with open(scan, 'wb') as f: f.write(art.download(bedroom.ASSET))
    subprocess.run([sys.executable, os.path.join(HERE, 'walkin', 'bake.py'), scan, tex], check=True); subprocess.run([sys.executable, os.path.join(HERE, 'walkin', 'render.py'), tex, os.path.join(tmp, 'f'), '--frames', ','.join(map(str, frames)), '--scale', str(scale), '--spp', str(spp)], check=True); return os.path.join(tmp, 'f')


def main():
    a = sys.argv[1:]; song_dir, seed, out = a[0], int(a[1]), a[2]; slug = os.path.basename(os.path.normpath(song_dir)); import random, knobs as K
    if slug not in FILMS: print('skip: the walks are cut to %s' % ', '.join(FILMS)); sys.exit(3)
    K.pick('painting', [NAME], random.Random(seed))
    if '--join' in a: join(a[a.index('--join') + 1], song_dir, out)
    elif '--frames' in a:
        import cv2
        with tempfile.TemporaryDirectory() as tmp: f = [int(x) for x in a[a.index('--frames') + 1].split(',')]; d = draw(tmp, f, 50, 12); cv2.imwrite(out, np.hstack([cv2.imread(os.path.join(d, '%05d.png' % i)) for i in f]))
        return
    else:
        with tempfile.TemporaryDirectory() as tmp: join(draw(tmp, range(N), int(os.environ.get('CQ_WALK_SCALE', '75')), int(os.environ.get('CQ_WALK_SPP', '16'))), song_dir, out)
    with open(os.path.splitext(out)[0] + '.json', 'w') as f: json.dump(K.record(), f)


if __name__ == '__main__': main()
