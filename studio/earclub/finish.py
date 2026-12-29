"""earclub: put the parts together with the words and the song. python finish.py PARTS_DIR SONG_DIR OUT.mp4 [START_IN_SONG]
Parts are c0000.mp4, c0033.mp4 ... (first frame in the name). The song is the master, untouched: no level, tone or speed is changed."""
import glob, os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); FONT = os.path.join(HERE, '..', '..', 'fonts', 'BagelFatOne-Regular.ttf'); W, H, FPS, D, BAR = 1080, 1920, 30, 7.9, 1.6902
WORDS = [(0, 2.35, "there's a crowd\nin your ear"), (3.05, 5.05, "she's here\nfor the singer"), (5.75, D - .06, "he only gets up\nfor the bass"), (D + 1.3, D + 2 * BAR - .15, 'there he is'),
         (D + 2 * BAR + .3, D + 3 * BAR - .1, 'the hi-hat crew'), (D + 3 * BAR + .8, D + 6 * BAR + .1, 'about 15,000 of them\nin each ear'), (D + 6 * BAR + .5, D + 7 * BAR, "they don't grow back.\nbe nice to them")]
CALM = [(12.9, 14.9, .82, .33)]      # (from, to, light left, share of the flicker taken out): where the camera sweeps over the bright heads
CREDIT = (D + .1, D + 3 * BAR, 'Hair of the Dog  ·  Close Quarters')


def card(text, size, y, stroke):
    k = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(k); f = ImageFont.truetype(FONT, size); L = text.split('\n')
    for i, l in enumerate(L): d.text((W / 2, y + (i - (len(L) - 1) / 2) * size * 1.08), l, font=f, fill='white', anchor='mm', stroke_width=stroke, stroke_fill=(30, 8, 44))
    a = np.asarray(k).astype(np.float32); box = k.getbbox(); return a, box


def calm_map(fs, total):
    """A gain for every frame on a 27 x 48 grid: the light of each spot is pulled towards its own average over half a second, inside CALM only."""
    L = []
    for p in fs:
        r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-vf', 'scale=27:48:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout; L.append(np.frombuffer(r, np.uint8).reshape(-1, 48, 27, 3))
    L = ((np.concatenate(L)[:total] / 255.) ** 2.2) @ [.2126, .7152, .0722]; L = np.stack([cv2.GaussianBlur(x, (0, 0), 2.0) for x in L]); k = np.exp(-.5 * (np.arange(-24, 25) / 7.) ** 2); k /= k.sum()
    q = np.log(L + .02); S = np.apply_along_axis(lambda c: np.convolve(np.pad(c, 24, 'edge'), k, 'valid'), 0, q); g = np.ones_like(L)
    for a, b, dim, share in CALM:
        for n in range(max(0, int(a * FPS)), min(total, int(b * FPS) + 1)):
            t = n / FPS; e = np.clip(min((t - a) / .35, (b - t) / .35), 0, 1); e = e * e * (3 - 2 * e); g[n] *= np.exp(e * (np.log(dim) + share * np.clip(S[n] - q[n], -1.2, .35)))
    return g ** (1 / 2.2)


def main(parts, song, out, start=1.55):
    fs = sorted(glob.glob(parts + '/c*.mp4')); cards = [(a, b, *card(t, 92, 335, 10)) for a, b, t in WORDS] + [(CREDIT[0], CREDIT[1], *card(CREDIT[2], 44, 1540, 6))]; n = 0
    total = round((D + 7 * BAR) * FPS) + 0; G = calm_map(fs, total); sec = total / FPS
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-ss', str(start), '-t', f'{sec:.4f}', '-i', song + '/master.ogg', '-af', f'afade=t=in:d=0.02,afade=t=out:st={sec - .12:.3f}:d=0.12',
                            '-c:v', 'libx264', '-crf', '17', '-preset', 'slow', '-maxrate', '36M', '-bufsize', '36M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for p in fs:
        assert int(os.path.basename(p)[1:5]) == n, (p, n); r = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-'], stdout=subprocess.PIPE)
        while n < total:
            b = r.stdout.read(W * H * 3)
            if len(b) < W * H * 3: break
            f = np.frombuffer(b, np.uint8).reshape(H, W, 3).astype(np.float32); f += .55 * (f - cv2.GaussianBlur(f, (0, 0), 1.3)); f *= cv2.resize(G[n], (W, H), interpolation=cv2.INTER_CUBIC)[..., None]; t = n / FPS      # a light sharpening of the denoised picture, before the words
            for a, z, k, box in cards:
                if a <= t < z:
                    x0, y0, x1, y1 = box; u = 1 if a == 0 else min(1, (t - a) * FPS / 4 + .25); u *= min(1, (z - t) * FPS / 3 + .2); o = k[y0:y1, x0:x1]; m = o[..., 3:] / 255 * u; f[y0:y1, x0:x1] = f[y0:y1, x0:x1] * (1 - m) + o[..., :3] * m
            enc.stdin.write(f.clip(0, 255).astype(np.uint8).tobytes()); n += 1
        r.stdout.close(); r.wait()
    enc.stdin.close(); enc.wait(); print(out, n, 'of', total, 'frames')


if __name__ == '__main__': main(*sys.argv[1:4], *[float(v) for v in sys.argv[4:]])
