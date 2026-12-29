#!/usr/bin/env python3
"""After closing time (@zoom.into.art, 2026-12-28): first person, inside a famous print. All day the crew under Hokusai's Great Wave hold the pose;
the museum shuts, and on the drop the wave is let go. Everything is made of numbers here (studio/afterhours); the print is from 1831, public domain.
    python studio/afterhours_video.py studio/songs/talk 1 out.mp4                    all of it, one machine
    ... --part 0-177 DIR | --join DIR | --frames 0,90,300 (a sheet) | --sound        parts on several machines, then put together
The song is one stretch of the master, never touched; the film's own few sounds lie on top of it."""
import json, os, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'afterhours'))
W, H, FPS, SR = 1080, 1920, 30, 48000
SONG, T0 = 'talk', 8.73                                      # Talk: the bar line at 16.60 is the drop
import film
N = film.N
SAY = [(0.0, 2.80, None, ['This wave has been', 'about to fall since 1831.']), (2.96, 5.62, None, ['We hold it all day.', 'My arms are killing me.']), (5.94, 7.72, '5:00 PM', ['The museum closes.']), (8.05, 9.75, None, ['So we let it fall.']), (13.98, 15.60, '9:59 AM', ['PLACES!']), (15.92, 17.66, '10:00 AM', ['Nobody ever notices', 'the fish.'])]
_C = {}


def slip(k):
    """a title slip, as on the print: cream paper, two ink rules, a red seal for the hour -> premultiplied rgb, alpha"""
    if k in _C: return _C[k]
    from PIL import Image, ImageDraw, ImageFont
    import cv2
    _, _, hour, lines = SAY[k]; S = 2; big = 118 if lines[0] == 'PLACES!' else 76; f = ImageFont.truetype(os.path.join(HERE, '..', 'fonts', 'Fraunces.ttf'), big * S); g = ImageFont.truetype(os.path.join(HERE, '..', 'fonts', 'Fraunces.ttf'), 44 * S)
    for q, w in ((f, 640), (g, 700)):
        try: ax = q.get_variation_axes(); q.set_variation_by_axes([w if b'eight' in a['name'] else 72 if b'ptical' in a['name'] else a['default'] for a in ax])
        except OSError: pass
    lh = int(big * 1.17) * S; tw = max(f.getlength(x) for x in lines); w, h = int(tw + 76 * S), int(lh * len(lines) + 46 * S); im = Image.new('RGBA', (W * S, 620 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x0, y0 = (W * S - w) // 2, 110 * S
    d.rectangle((x0 + 7 * S, y0 + 9 * S, x0 + w + 7 * S, y0 + h + 9 * S), fill=(16, 26, 46, 110)); d.rectangle((x0, y0, x0 + w, y0 + h), fill=(247, 236, 208, 255), outline=(22, 36, 60, 255), width=5 * S); d.rectangle((x0 + 11 * S, y0 + 11 * S, x0 + w - 11 * S, y0 + h - 11 * S), outline=(22, 36, 60, 255), width=2 * S)
    for i, x in enumerate(lines): d.text((W * S / 2, y0 + 23 * S + lh * (i + .5)), x, font=f, fill=(22, 34, 56, 255), anchor='mm')
    if hour: hw = g.getlength(hour) + 40 * S; d.rectangle((W * S / 2 - hw / 2, y0 - 50 * S, W * S / 2 + hw / 2, y0 + 14 * S), fill=(200, 44, 30, 255), outline=(22, 36, 60, 255), width=4 * S); d.text((W * S / 2, y0 - 18 * S), hour, font=g, fill=(255, 244, 222, 255), anchor='mm')
    a = np.asarray(im, np.float32); al = a[..., 3:] / 255; a = cv2.resize(np.concatenate([a[..., :3] * al, al], 2), (W, 620), interpolation=cv2.INTER_AREA); _C[k] = a; return a


def finish(im, i):
    """the words over a drawn frame (rgb, any size)"""
    import cv2
    t = i / FPS; x = im.astype(np.float32)
    for k, (a, b, _, _) in enumerate(SAY):
        if not a <= t < b: continue
        o = 1. if a == 0 else min(1., (t - a) / .10 + .34); o = min(o, (b - t) / .10); s = slip(k); y = 150
        if a > 0 and t - a < .2: z = 1 + .10 * (1 - (t - a) / .2) ** 2; s = cv2.warpAffine(s, np.float32([[z, 0, W / 2 * (1 - z)], [0, z, 200 * (1 - z)]]), (W, 620), flags=cv2.INTER_LINEAR)          # stamped on
        x[y:y + 620] = x[y:y + 620] * (1 - s[..., 3:] * o) + s[..., :3] * o
    return np.clip(x + .5, 0, 255).astype(np.uint8)


def encoder(out, wav=None, crf=15):
    v = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709']; return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-'] + (['-i', wav] if wav else []) + ['-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf), '-pix_fmt', 'yuv420p'] + v + (['-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', '-maxrate', '24M', '-bufsize', '48M'] if wav else []) + [out], stdin=subprocess.PIPE)


def blur(t):
    """how many moments one picture is made of: the fast part is smeared as a camera would"""
    return 3 if film.DROP + .1 < t < film.SPLASH - .02 else 1


def pictures(frames):
    import world
    w = world.World(W, H, ss=float(os.environ.get('CQ_SS', '1.5')))
    for i in frames:
        t = i / FPS; n = blur(t); a = np.zeros((H, W, 3), np.float32)
        for j in range(n): a += (w.draw(*film.scene(t + j / n * .5 / FPS)).astype(np.float32) / 255) ** 2.2
        yield i, ((a / n) ** (1 / 2.2) * 255 + .5).clip(0, 255).astype(np.uint8)


def part(a, b, d):
    import time
    os.makedirs(d, exist_ok=True); p = encoder(os.path.join(d, '%05d.mkv' % a), crf=8); t = time.time()
    for i, im in pictures(range(a, b)): p.stdin.write(im.tobytes())
    p.stdin.close(); assert p.wait() == 0; print('@@ %d-%d in %.0f s' % (a, b, time.time() - t), flush=True)


def sound(song_dir, wav):
    import soundfile as sf
    from scipy.signal import butter, sosfilt
    n = int(round(N / FPS * SR)); raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.4f' % T0, '-t', '%.4f' % (n / SR + .1), '-i', os.path.join(song_dir, 'master.ogg'), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout; y = np.frombuffer(raw, 'f4').reshape(-1, 2)[:n].copy(); r = np.random.default_rng(5); fx = np.zeros((n, 2), 'f4')
    bp = lambda x, a, b: sosfilt(butter(2, (a, b), 'band', fs=SR, output='sos'), x); T = lambda s: np.arange(int(s * SR)) / SR
    def add(t, x, g, pan=0.):
        i = int(t * SR); x = x[:n - i]; fx[i:i + len(x), 0] += x * g * (1 - max(0, pan)); fx[i:i + len(x), 1] += x * g * (1 + min(0, pan))
    clunk = lambda: (lambda t: np.sin(2 * np.pi * 88 * t) * np.exp(-t * 16) + .5 * bp(r.normal(0, 1, len(t)), 900, 3800) * np.exp(-t * 60) + .3 * np.sin(2 * np.pi * 412 * t) * np.exp(-t * 30))(T(.5))
    clap = lambda: (lambda t: (np.sin(2 * np.pi * 1180 * t) + .6 * np.sin(2 * np.pi * 1905 * t) + .3 * np.sin(2 * np.pi * 2960 * t)) * np.exp(-t * 34) + .4 * bp(r.normal(0, 1, len(t)), 1500, 6000) * np.exp(-t * 120))(T(.35))
    add(film.SHUT, clunk(), .42); add(film.OPEN, clunk(), .30)
    t = T(film.DROP - film.SHUT - .1); add(film.SHUT + .1, bp(r.normal(0, 1, len(t)), 45, 170) * (t / t[-1]) ** 2, .55)                                            # the wave leaning
    for a, f0, p in ((.9, 210, -.5), (3.3, 180, -.3), (4.9, 240, .4), (6.9, 160, 0.)): t = T(.42); add(a, bp(np.sign(np.sin(2 * np.pi * np.cumsum(f0 * (.55 + .5 * np.sin(np.pi * t / .42))) / SR * .25)), 300, 1500) * np.sin(np.pi * t / .42) ** 2, .045, p)          # wood
    t = T(1.1); add(film.SPLASH - .16, bp(r.normal(0, 1, len(t)), 350, 7000) * np.minimum(t / .10, 1) * np.exp(-np.maximum(t - .12, 0) * 5.0), .34)
    t = T(.16); add(film.SLAP, bp(r.normal(0, 1, len(t)), 500, 2600) * np.exp(-t * 42) + .7 * np.sin(2 * np.pi * 170 * t) * np.exp(-t * 34), .55, -.2)
    for k in (0, .492, .861, 1.107, 1.291, 1.414, 1.537): add(film.SPLASH + .246 + k, clap(), .20)                                                                                # the stage clappers, faster and faster
    g = min(1., .94 / np.abs(y).max()); m = y * g; k = int(.008 * SR); m = m + fx * min(1., .5); over = np.abs(m).max(); m = m if over <= .985 else np.where(np.abs(m) > .9, np.sign(m) * (.9 + .085 * np.tanh((np.abs(m) - .9) / .085)), m); m[:k] *= np.linspace(0, 1, k)[:, None]; m[-k:] *= np.linspace(1, 0, k)[:, None]; sf.write(wav, m, SR); lv = lambda a, b: 10 * np.log10((m[int(a * SR):int(b * SR)] ** 2).mean()); print('sound: song gain %.2f, before the drop %.1f dB, after %.1f, peak %.2f' % (g, lv(5, film.DROP), lv(film.DROP, film.SPLASH), np.abs(m).max()))


def join(d, song_dir, out):
    import glob, credit
    os.environ['CQ_KNOBS'] = '{"credit": "end"}'; cr = credit.Credit('nycfeel', 1, N, song_dir); ps = sorted(glob.glob(os.path.join(d, '**', '*.mkv'), recursive=True), key=lambda p: int(os.path.basename(p)[:-4])); i = 0
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'a.wav'); sound(song_dir, wav); e = encoder(out, wav, 15)
        for p in ps:
            assert int(os.path.basename(p)[:-4]) == i, 'a hole before %s (at %d)' % (p, i); f = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
            while len(b := f.stdout.read(W * H * 3)) == W * H * 3: im = finish(np.frombuffer(b, np.uint8).reshape(H, W, 3), i); e.stdin.write(np.ascontiguousarray(cr(im, i)).tobytes()); i += 1
        assert i == N, '%d of %d frames' % (i, N); e.stdin.close(); assert e.wait() == 0


def main():
    a = sys.argv[1:]; song_dir, out = a[0], a[2]
    if os.path.basename(os.path.normpath(song_dir)) != SONG: print('skip: this film is cut to %s' % SONG); sys.exit(3)
    if '--part' in a: x, y = a[a.index('--part') + 1].split('-'); return part(int(x), min(int(y), N), a[a.index('--part') + 2])
    if '--join' in a: return join(a[a.index('--join') + 1], song_dir, out)
    if '--sound' in a: return sound(song_dir, out)
    if '--frames' in a:
        import cv2
        return cv2.imwrite(out, np.hstack([finish(im, i) for i, im in pictures([int(x) for x in a[a.index('--frames') + 1].split(',')])])[..., ::-1], [1, 93])
    with tempfile.TemporaryDirectory() as tmp: part(0, N, tmp); join(tmp, song_dir, out)


if __name__ == '__main__': main()
