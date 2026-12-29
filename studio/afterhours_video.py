#!/usr/bin/env python3
"""After closing time (@zoom.into.art, 2026-12-28): first person, inside a famous print. All day the crew under Hokusai's Great Wave hold the pose;
the museum shuts, and on the drop the wave is let go. Everything is made of numbers here (studio/afterhours); the print is from 1831, public domain.
    python studio/afterhours_video.py studio/songs/talk 1 out.mp4                    all of it, one machine
    ... --part 0-177 DIR | --join DIR | --frames 0,90,300 (a sheet) | --sound        parts on several machines, then put together
The song is one stretch of the master, never touched; the film's own few sounds lie on top of it."""
import json, os, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
W, H, FPS, SR = 1080, 1920, 30, 48000
SONG = 'fixation'                                            # "They only visit me when I'm sleeping": the wave falls on the bar line at 97.12 s
from afterhours import film
N = film.N
SAY = [(0.0, 1.92, None, ['This wave has been', 'about to fall since 1831.']), (2.00, 3.66, None, ['We hold it all day.', 'My arms are killing me.']), (3.84, 5.10, '5:00 PM', ['The museum closes.']), (14.32, 15.50, '9:59 AM', ['PLACES!']), (15.72, 17.56, '10:00 AM', ['Nobody ever notices', 'the fish.'])]
SUNG = ["They only visit me", "when I'm sleeping,", "talking to me", "on my shoulder", "like damn|it's a demon.", "Fillin' the void", "like a heathen,", "don't even know", "what's the reason.", "Stuck in|my own head", "like it's|treason,"]          # his confirmed words, in handfuls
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


POP = 1.10                                                   # a word is never drawn larger than this
_W = None
def sung():
    """[[from, to, [[word, when, line]]]]: only words the band has confirmed (lyrics.py), at the times they are sung"""
    global _W
    if _W is None:
        import lyrics
        w = lyrics.words(os.path.join(HERE, 'songs', SONG), 96.6, 105.9); want = [(x, h, l) for h, t in enumerate(SUNG) for l, q in enumerate(t.split('|')) for x in q.split()]; assert [a[0] for a in w] == [x for x, _, _ in want], [a[0] for a in w]; _W = []
        for (x, h, l), a in zip(want, w):
            if h == len(_W): _W.append([a[1] - film.REC, None, []])
            _W[h][2].append([x, a[1] - film.REC, l])
        for a, b in zip(_W, _W[1:] + [[film.SPLASH + .62]]): a[1] = min(b[0], a[2][-1][1] + 1.6)
    return _W


def big(h):
    """a handful of sung words, cut like a poster: each word its own layer in cream and in red"""
    if ('s', h) in _C: return _C['s', h]
    from PIL import Image, ImageDraw, ImageFont
    import cv2
    ws = sung()[h][2]; n = max(w[2] for w in ws) + 1; S = 2; rows = [[w[0] for w in ws if w[2] == l] for l in range(n)]; size = 168
    while True:
        f = ImageFont.truetype(os.path.join(HERE, '..', 'fonts', 'Fraunces.ttf'), size * S); f.set_variation_by_axes([900 if b'eight' in a['name'] else 144 if b'ptical' in a['name'] else a['default'] for a in f.get_variation_axes()]); sp = f.getlength(' '); wide = lambda x: f.getlength(x) * POP + 18 * S; tw = [sum(wide(x) for x in r) + sp * (len(r) - 1) for r in rows]          # each word has the room it takes at its largest, ink line and all
        if max(tw) < 930 * S: break
        size -= 4
    out = []; lh = size * 1.02 * S; y = 620 * S / 2 - lh * (n - 1) / 2; dark = (14, 20, 56, 255)
    for r, t in zip(rows, tw):
        x = W * S / 2 - t / 2
        for q in r:
            two = []
            for c in ((255, 243, 214, 255), (255, 92, 48, 255)): im = Image.new('RGBA', (W * S, 620 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); xq = x + (wide(q) - f.getlength(q)) / 2; d.text((xq + 7 * S, y + 9 * S), q, font=f, fill=dark, anchor='lm', stroke_width=10 * S, stroke_fill=dark); d.text((xq, y), q, font=f, fill=dark, anchor='lm', stroke_width=9 * S, stroke_fill=dark); d.text((xq, y), q, font=f, fill=c, anchor='lm'); a = np.asarray(im, np.float32); al = a[..., 3:] / 255; two.append(cv2.resize(np.concatenate([a[..., :3] * al, al], 2), (W, 620), interpolation=cv2.INTER_AREA))
            out.append((*two, (x + wide(q) / 2) / S, y / S)); x += wide(q) + sp
        y += lh
    _C['s', h] = out; return out


def finish(im, i):
    """the words over a drawn frame (rgb, any size)"""
    import cv2
    t = i / FPS; x = im.astype(np.float32)
    for k, (a, b, _, _) in enumerate(SAY):
        if not a <= t < b: continue
        o = 1. if a == 0 else min(1., (t - a) / .10 + .34); o = min(o, (b - t) / .10); s = slip(k); y = 150
        if a > 0 and t - a < .2: z = 1 + .10 * (1 - (t - a) / .2) ** 2; s = cv2.warpAffine(s, np.float32([[z, 0, W / 2 * (1 - z)], [0, z, 200 * (1 - z)]]), (W, 620), flags=cv2.INTER_LINEAR)          # stamped on
        x[y:y + 620] = x[y:y + 620] * (1 - s[..., 3:] * o) + s[..., :3] * o
    for h, (a, b, ws) in enumerate(sung()):
        if not a - .04 <= t < b - .04: continue
        for (cream, red, cx, cy), (_, tw, _), nx in zip(big(h), ws, ws[1:] + [[0, b, 0]]):
            if t < tw - .04: continue
            s = red if t < nx[1] - .04 else cream; u = min(1., (t - tw + .04) / .16); z = min(POP, 1 + .10 * (1 - u) ** 2 + .035 * film.hit(t)); s = cv2.warpAffine(s, np.float32([[z, 0, cx * (1 - z)], [0, z, cy * (1 - z)]]), (W, 620), flags=cv2.INTER_LINEAR); x[60:680] = x[60:680] * (1 - s[..., 3:]) + s[..., :3]
    return np.clip(x + .5, 0, 255).astype(np.uint8)


def encoder(out, wav=None, crf=15):
    v = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709']; return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-'] + (['-i', wav] if wav else []) + ['-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf), '-pix_fmt', 'yuv420p'] + v + (['-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', '-maxrate', '24M', '-bufsize', '48M'] if wav else []) + [out], stdin=subprocess.PIPE)


def pictures(frames):
    from afterhours import world
    w = world.World(W, H, ss=float(os.environ.get('CQ_SS', '1.5')))
    for i in frames:
        yield i, w.draw(*film.scene(i / FPS))                    # no smear: averaged moments show as three ghosts, and the ink must stay sharp


def part(a, b, d):
    import time
    os.makedirs(d, exist_ok=True); p = encoder(os.path.join(d, '%05d.mkv' % a), crf=8); t = time.time()
    for i, im in pictures(range(a, b)): p.stdin.write(im.tobytes())
    p.stdin.close(); assert p.wait() == 0; print('@@ %d-%d in %.0f s' % (a, b, time.time() - t), flush=True)


def sound(song_dir, wav):
    import soundfile as sf
    from scipy.signal import butter, sosfilt
    from scipy.signal import fftconvolve
    n = int(round(N / FPS * SR)); k0 = int(film.SONG_IN * SR); raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.4f' % (film.REC + film.SONG_IN), '-t', '%.4f' % ((n - k0) / SR + .1), '-i', os.path.join(song_dir, 'master.ogg'), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout; y = np.zeros((n, 2), 'f4'); y[k0:] = np.frombuffer(raw, 'f4').reshape(-1, 2)[:n - k0]; f = int(.012 * SR); y[k0:k0 + f] *= np.linspace(0, 1, f)[:, None]; r = np.random.default_rng(5); fx = np.zeros((n, 2), 'f4')
    bp = lambda x, a, b: sosfilt(butter(2, (a, b), 'band', fs=SR, output='sos'), x); T = lambda s: np.arange(int(s * SR)) / SR
    def add(t, x, g, pan=0.):
        i = int(t * SR); x = x[:n - i]; fx[i:i + len(x), 0] += x * g * (1 - max(0, pan)); fx[i:i + len(x), 1] += x * g * (1 + min(0, pan))
    clunk = lambda: (lambda t: np.sin(2 * np.pi * 88 * t) * np.exp(-t * 16) + .5 * bp(r.normal(0, 1, len(t)), 900, 3800) * np.exp(-t * 60) + .3 * np.sin(2 * np.pi * 412 * t) * np.exp(-t * 30))(T(.5))
    clap = lambda: (lambda t: (np.sin(2 * np.pi * 1180 * t) + .6 * np.sin(2 * np.pi * 1905 * t) + .3 * np.sin(2 * np.pi * 2960 * t)) * np.exp(-t * 34) + .4 * bp(r.normal(0, 1, len(t)), 1500, 6000) * np.exp(-t * 120))(T(.35))
    add(film.SHUT, clunk(), .42); add(film.OPEN, clunk(), .30)
    t = T(film.SONG_IN); room = bp(r.normal(0, 1, len(t)), 90, 420) * .10 + bp(r.normal(0, 1, len(t)), 500, 2400) * .05 * (.6 + .4 * np.sin(2 * np.pi * t / 3.1)) ** 2; add(0, room * np.minimum(1, (t[-1] - t) / .15), .55)          # a big quiet room, and the sea holding its breath
    ir = r.normal(0, 1, int(1.1 * SR)) * np.exp(-T(1.1) * 6); ir /= np.sqrt((ir ** 2).sum())
    for a, p, g in ((.12, .7, .8), (.66, .55, 1.), (1.20, .4, .9), (1.75, .2, 1.), (2.31, 0, .8), (2.86, -.2, .65), (3.40, -.4, .5)): t = T(.09); q = np.sin(2 * np.pi * 150 * t) * np.exp(-t * 70) + .5 * bp(r.normal(0, 1, len(t)), 900, 3000) * np.exp(-t * 110); q = np.concatenate([q, np.zeros(SR)]); add(a, q + .55 * fftconvolve(q, ir)[:len(q)], .30 * g, p)          # the last visitor walks away
    t = T(film.DROP - film.SHUT - .1); add(film.SHUT + .1, bp(r.normal(0, 1, len(t)), 45, 170) * (t / t[-1]) ** 2, .8)                                            # the wave leaning
    for a, f0, p in ((.5, 210, -.5), (2.2, 180, -.3), (3.1, 240, .4), (4.7, 160, 0.)): t = T(.42); add(a, bp(np.sign(np.sin(2 * np.pi * np.cumsum(f0 * (.55 + .5 * np.sin(np.pi * t / .42))) / SR * .25)), 300, 1500) * np.sin(np.pi * t / .42) ** 2, .09, p)          # wood
    t = T(1.1); add(film.SPLASH - .16, bp(r.normal(0, 1, len(t)), 350, 7000) * np.minimum(t / .10, 1) * np.exp(-np.maximum(t - .12, 0) * 5.0), .34)
    t = T(.16); add(film.SLAP, bp(r.normal(0, 1, len(t)), 500, 2600) * np.exp(-t * 42) + .7 * np.sin(2 * np.pi * 170 * t) * np.exp(-t * 34), .55, -.2)
    for k in (0, .492, .861, 1.107, 1.291, 1.414, 1.537): add(film.SPLASH + .246 + k, clap(), .20)                                                                                # the stage clappers, faster and faster
    g = min(1., .94 / np.abs(y).max()); fx[k0:] *= .5; m = y * g; k = int(.008 * SR); m = m + fx; over = np.abs(m).max(); m = m if over <= .985 else np.where(np.abs(m) > .9, np.sign(m) * (.9 + .085 * np.tanh((np.abs(m) - .9) / .085)), m); m[:k] *= np.linspace(0, 1, k)[:, None]; m[-k:] *= np.linspace(1, 0, k)[:, None]; sf.write(wav, m, SR); lv = lambda a, b: 10 * np.log10((m[int(a * SR):int(b * SR)] ** 2).mean()); print('sound: song gain %.2f, before the drop %.1f dB, after %.1f, peak %.2f' % (g, lv(.5, film.SONG_IN), lv(film.DROP, film.SPLASH), np.abs(m).max()))


def join(d, song_dir, out):
    import glob, credit, cv2
    os.environ['CQ_KNOBS'] = '{"credit": "end"}'; cr = credit.Credit('nycfeel', 1, N, song_dir); ps = sorted(glob.glob(os.path.join(d, '**', '*.mkv'), recursive=True), key=lambda p: int(os.path.basename(p)[:-4])); i = 0
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'a.wav'); sound(song_dir, wav); e = encoder(out, wav, 15)
        for p in ps:
            assert int(os.path.basename(p)[:-4]) == i, 'a hole before %s (at %d)' % (p, i); f = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
            while len(b := f.stdout.read(W * H * 3)) == W * H * 3: im = np.frombuffer(b, np.uint8).reshape(H, W, 3); im = cv2.addWeighted(im, 1.35, cv2.GaussianBlur(im, (0, 0), 1.0), -.35, 0); im = finish(im, i); e.stdin.write(np.ascontiguousarray(cr(im, i)).tobytes()); i += 1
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
