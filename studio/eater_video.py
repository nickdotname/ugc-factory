#!/usr/bin/env python3
"""The Eater (@glitch.archive.exe, 2026-12-29): a broken picture is a floor of loose blocks, and a small red thing eats the bad ones until Van Gogh's Irises (1890, public domain) is whole.
    python studio/eater_video.py studio/songs/talk 1 out.mp4             all of it, one machine
    ... --part 0-217 DIR | --join DIR | --frames 0,90,300 (a sheet) | --sound        parts on several machines, then put together
The song is one stretch of the master, never touched; his own few noises lie on top before the drop and in the joke at the end."""
import glob, os, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from eater import film
W, H, FPS, SR, N, SONG = 1080, 1920, 30, 48000, film.N, 'talk'
_C = {}


def plate(n):
    """what he is after, without a word: the picture as it should be, a broken block, how many of them are left (the real count) and a bar"""
    if n in _C: return _C[n]
    from PIL import Image, ImageDraw, ImageFont
    import cv2
    S = 2; f = ImageFont.truetype(os.path.join(HERE, '..', 'fonts', 'JetBrainsMono-Bold.ttf'), 84 * S); im = Image.new('RGBA', (W * S, 300 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x0, y0, x1, y1 = [v * S for v in (232, 40, 848, 262)]; d.rounded_rectangle((x0, y0 + 8 * S, x1, y1 + 8 * S), 40 * S, fill=(4, 2, 14, 90)); d.rounded_rectangle((x0, y0, x1, y1), 40 * S, fill=(16, 9, 38, 236), outline=(255, 246, 226, 255), width=5 * S)
    t = Image.fromarray((film.PICTURE * 255).astype('u1')).resize((104 * S, 178 * S), Image.LANCZOS); im.paste(t, (x0 + 26 * S, y0 + 22 * S)); d.rectangle((x0 + 26 * S, y0 + 22 * S, x0 + 130 * S, y0 + 200 * S), outline=(255, 246, 226, 255), width=5 * S)
    bx, by, k = x0 + 200 * S, y0 + 74 * S, 30 * S; d.polygon([(bx, by - k), (bx + k, by - k // 2), (bx, by), (bx - k, by - k // 2)], fill=(255, 120, 235)); d.polygon([(bx - k, by - k // 2), (bx, by), (bx, by + k), (bx - k, by + k // 2)], fill=(214, 20, 190)); d.polygon([(bx + k, by - k // 2), (bx, by), (bx, by + k), (bx + k, by + k // 2)], fill=(140, 10, 150))
    d.text((x1 - 36 * S, by), '{:,}'.format(n), font=f, fill=(255, 246, 226, 255), anchor='rm'); a, b, c, e = x0 + 166 * S, y0 + 142 * S, x1 - 36 * S, y0 + 186 * S; d.rounded_rectangle((a, b, c, e), 22 * S, fill=(214, 20, 190)); g = a + 44 * S + (c - a - 44 * S) * (1 - n / TOTAL)
    if n < TOTAL: d.rounded_rectangle((a, b, g, e), 22 * S, fill=(255, 206, 40))
    a = np.asarray(im, np.float32); al = a[..., 3:] / 255; r = cv2.resize(np.concatenate([a[..., :3] * al, al], 2), (W, 300), interpolation=cv2.INTER_AREA); _C.clear(); _C[n] = r; return r


TOTAL = film.PX * film.PY
def finish(im, i):
    p = plate(film.left(i / FPS)); x = im.astype(np.float32); y = 120; x[y:y + 300] = x[y:y + 300] * (1 - p[..., 3:]) + p[..., :3]; return np.clip(x + .5, 0, 255).astype(np.uint8)


def encoder(out, wav=None, crf=15):
    v = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709']; return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-'] + (['-i', wav] if wav else []) + ['-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf), '-pix_fmt', 'yuv420p'] + v + (['-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', '-maxrate', '30M', '-bufsize', '60M'] if wav else []) + [out], stdin=subprocess.PIPE)


def pictures(frames):
    from eater import draw
    w = draw.World(W, H, ss=float(os.environ.get('CQ_SS', '2')))
    for i in frames: yield i, w.draw(*film.scene(i / FPS))


def part(a, b, d):
    import time
    os.makedirs(d, exist_ok=True); p = encoder(os.path.join(d, '%05d.mkv' % a), crf=8); t = time.time()
    for i, im in pictures(range(a, b)): p.stdin.write(im.tobytes())
    p.stdin.close(); assert p.wait() == 0; print('@@ %d-%d in %.0f s' % (a, b, time.time() - t), flush=True)


def sound(song_dir, wav):
    import soundfile as sf
    from scipy.signal import butter, sosfilt
    n = int(round(N / FPS * SR)); raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.4f' % film.REC, '-t', '%.4f' % (n / SR + .1), '-i', os.path.join(song_dir, 'master.ogg'), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout; y = np.frombuffer(raw, 'f4').reshape(-1, 2)[:n].copy(); r = np.random.default_rng(5); fx = np.zeros((n, 2), 'f4'); bp = lambda x, a, b: sosfilt(butter(2, (a, b), 'band', fs=SR, output='sos'), x); T = lambda s: np.arange(int(s * SR)) / SR
    def add(t, x, g): i = int(t * SR); x = x[:n - i]; fx[i:i + len(x)] += (x * g)[:, None]
    def crunch():
        o = np.zeros(int(.22 * SR))
        for _ in range(9): i = int(r.uniform(0, .10) * SR); q = T(.05); c = bp(r.normal(0, 1, len(q)), 1200, 6500) * np.exp(-q * 130) + .8 * np.sin(2 * np.pi * r.uniform(420, 900) * q) * np.exp(-q * 110); o[i:i + len(q)] += c * r.uniform(.4, 1)
        return o
    gulp = lambda f0, f1, s: (lambda q: np.sin(2 * np.pi * np.cumsum(f0 + (f1 - f0) * (q / s) ** 1.5) / SR) * np.sin(np.pi * q / s) ** .7)(T(s))
    for h in film.BT[1:8]: add(h, crunch(), .10)
    add(film.BT[7] + .30, gulp(260, 120, .16), .16); t = T(1.9); add(film.FRONT, bp(r.normal(0, 1, len(t)), 60, 300) * np.sin(np.pi * t / 1.9) ** 2 + .25 * bp((r.random(len(t)) > .9985) * r.normal(0, 9, len(t)), 700, 5000) * np.sin(np.pi * t / 1.9), .16)          # it grows back
    t = T(.95); add(film.DROP - .97, bp(r.normal(0, 1, len(t)), 300, 2600) * (t / .95) ** 2.2, .16)          # the breath he takes
    add(film.DONE + 1.42, gulp(150, 210, .14), .20); add(film.DONE + 1.92, gulp(210, 95, .30), .22); add(film.BURST - .52, gulp(70, 190, .50), .30)
    m = np.clip(y, -1, 1); room = .985 - np.abs(m).max(); m = m + fx; m = np.where(np.abs(m) > .95, np.sign(m) * (.95 + .045 * np.tanh((np.abs(m) - .95) / .045)), m); k = int(.006 * SR); m[:k] *= np.linspace(0, 1, k)[:, None]; m[-k:] *= np.linspace(1, 0, k)[:, None]; sf.write(wav, m, SR); lv = lambda a, b: 10 * np.log10((m[int(a * SR):int(b * SR)] ** 2).mean()); print('sound: before the drop %.1f dB, after %.1f, peak %.2f, room %.3f' % (lv(1, film.DROP), lv(film.DROP, film.DONE), np.abs(m).max(), room))


def join(d, song_dir, out):
    import credit, cv2
    os.environ['CQ_KNOBS'] = '{"credit": "end"}'; cr = credit.Credit('nycfeel', 1, N, song_dir); ps = sorted(glob.glob(os.path.join(d, '**', '*.mkv'), recursive=True), key=lambda p: int(os.path.basename(p)[:-4])); i = 0
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'a.wav'); sound(song_dir, wav); e = encoder(out, wav, 15)
        for p in ps:
            assert int(os.path.basename(p)[:-4]) == i, 'a hole before %s (at %d)' % (p, i); f = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
            while len(b := f.stdout.read(W * H * 3)) == W * H * 3: im = np.frombuffer(b, np.uint8).reshape(H, W, 3); im = cv2.addWeighted(im, 1.2, cv2.GaussianBlur(im, (0, 0), 1.0), -.2, 0); im = finish(im, i); e.stdin.write(np.ascontiguousarray(cr(im, i)).tobytes()); i += 1
        assert i == N, '%d of %d frames' % (i, N); e.stdin.close(); assert e.wait() == 0


def main():
    a = sys.argv[1:]; song_dir, out = a[0], a[2]
    if os.path.basename(os.path.normpath(song_dir)) != SONG: print('skip: this film is cut to %s' % SONG); sys.exit(3)
    if '--part' in a: x, y = a[a.index('--part') + 1].split('-'); return part(int(x), min(int(y), N), a[a.index('--part') + 2])
    if '--join' in a: return join(a[a.index('--join') + 1], song_dir, out)
    if '--sound' in a: return sound(song_dir, out)
    if '--frames' in a:
        import cv2
        return cv2.imwrite(out, np.hstack([finish(im, i) for i, im in pictures([int(x) for x in a[a.index('--frames') + 1].split(',')])])[..., ::-1], [1, 92])
    with tempfile.TemporaryDirectory() as tmp: part(0, N, tmp); join(tmp, song_dir, out)


if __name__ == '__main__': main()
