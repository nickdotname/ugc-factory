#!/usr/bin/env python3
"""A day through a pigeon's eyes (@nyc.daily.aesthetic, 2026-12-28, after a reel Dylan sent): "I only bother one guy."
    python studio/pigeon_video.py PARTS_DIR OUT.mp4            the film from the drawn parts (studio/pigeon/shots.py: s<shot>_<from>.world.mkv + .bird.mkv)
    python studio/pigeon_video.py STILLS_PREFIX OUT.jpg --sheet 1:0.5,2:4.0,...     the same finish on stills, side by side
The picture is drawn small and finished here: the beak laid over the city, a bloom, a warm grade, grain, the eyelids, the clock and the words, the song's end card.
The song is never touched: one stretch of the master, one gain. No voice."""
import glob, math, os, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
W, H, FPS, SR = 1080, 1920, 30, 48000
DUR = [5.2, 4.5, 4.6, 4.2, 4.4, 4.7, 3.6, 4.8]; NF = [int(round(d * FPS)) for d in DUR]; AT = np.cumsum([0] + NF)                   # frames
SONG, DROP, HIT = 'myth-of-sisyphus', 40.50, 4                                 # the record's second of the drop, and the shot that starts on it
SAY = [('7:02 AM', 'I only bother one guy.'), ('7:03 AM', 'There he is. Late.'), ('8:41 AM', 'His breakfast. Mine now.'), ('12:15 PM', 'He bought a new shirt.'), ('12:16 PM', 'He had a new shirt.'), ('5:50 PM', "Same train. I don't pay."), ('9:30 PM', "My place. It's free."), ('9:31 PM', 'His place. $4,200.')]
# warmth (blue, green, red), lift, contrast, colour, bloom
LOOK = [((.90, 1.0, 1.07), .010, 1.14, 1.10, .30), ((.90, 1.0, 1.07), .010, 1.14, 1.10, .30), ((.95, 1.01, 1.05), .012, 1.12, 1.14, .20), ((.95, 1.01, 1.05), .010, 1.12, 1.12, .20), ((.95, 1.01, 1.05), .010, 1.12, 1.12, .20), ((.97, 1.02, 1.02), .012, 1.12, 1.06, .28), ((1.02, .98, 1.04), .012, 1.14, 1.14, .45), ((1.0, 1.01, 1.02), .012, 1.12, 1.04, .34)]
ease = lambda a, b, t: (lambda k: k * k * (3 - 2 * k))(min(1.0, max(0.0, (t - a) / (b - a))))


def font(name, size):
    p = '/tmp/pg_%s.ttf' % name
    if not os.path.exists(p):
        from fontTools.ttLib import TTFont
        f = TTFont(glob.glob(os.path.join(HERE, 'animkit', 'kit', 'fonts', name + '*.woff2'))[0]); f.flavor = None; f.save(p)
    return ImageFont.truetype(p, size)


_L = {}
def words(k):
    """the clock and the words of a shot as separate soft white layers: [(when, premultiplied alpha, shadow)]"""
    if k in _L: return _L[k]
    t, s = SAY[k]; out = []; c = font('jetbrains-mono', 38); f = font('Newsreader', 96); d = ImageDraw.Draw(Image.new('L', (8, 8))); sp = d.textlength(' ', f); ws = s.split(); w = [d.textlength(x, f) for x in ws]; x = (W - sum(w) - sp * (len(ws) - 1)) / 2
    def layer(draw):
        im = Image.new('L', (W, H), 0); draw(ImageDraw.Draw(im)); a = np.asarray(im, np.float32) / 255; sh = np.maximum(cv2.GaussianBlur(a, (0, 0), 7) * 1.5, cv2.GaussianBlur(a, (0, 0), 3) * 1.1); sh = np.clip(sh, 0, 1) * .62; wide = np.clip(cv2.GaussianBlur(a, (0, 0), 34) * 1.9, 0, 1) * .55; return a, 1 - (1 - sh) * (1 - wide)          # a tight shadow, and a broad dim one for pale pavement
    ck = '  '.join(t) if 0 else t; out.append((0.0, *layer(lambda q: [q.text((W / 2 - (len(ck) * 27) / 2 + i * 27 + 13, 330), ch, font=c, fill=255, anchor='mm') for i, ch in enumerate(ck)])))
    for i, (a, b) in enumerate(zip(ws, w)): out.append((.12 + .13 * i, *layer(lambda q, a=a, x=x: q.text((x, 436), a, font=f, fill=255, anchor='lm')))); x += b + sp
    _L[k] = out; return out


def lids(k, u):
    """how open the eyes are, 0..1"""
    if k == 0: return .42 + .16 * ease(0, .25, u) - .50 * ease(.42, .52, u) + .52 * ease(.56, .74, u) + .40 * ease(.74, 1.05, u)
    if k == 7: return 1 - .58 * ease(4.25, 4.78, u)
    return 1.0


_Y, _X = np.mgrid[0:H, 0:W].astype(np.float32); _R = np.hypot((_X - W / 2) / (W * .5), (_Y - H * .48) / (H * .5)); VIG = (1 - .30 * np.clip((_R - .55) / .85, 0, 1) ** 1.6)[..., None]
def finish(world, bird, k, u, i, n):
    """world: bgr; bird: premultiplied bgr and its mask, same size -> the finished frame"""
    up = lambda a: cv2.resize(a, (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32) / 255; w = np.clip(up(world), 0, 1); b, a = np.clip(up(bird[0]), 0, 1), np.clip(up(bird[1]), 0, 1); a = a if a.ndim == 3 else a[..., None]; w = w + .45 * (w - cv2.GaussianBlur(w, (0, 0), 1.6)); x = w * (1 - a) + b; warm, lift, con, sat, blo = LOOK[k]
    s = cv2.resize(x, (270, 480), interpolation=cv2.INTER_AREA); g = np.clip(s - .62, 0, 1) * 1.6; g = cv2.GaussianBlur(g, (0, 0), 6) * .6 + cv2.GaussianBlur(g, (0, 0), 22) * .7; g = cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC) * np.float32((.72, .90, 1.12)); x = 1 - (1 - np.clip(x, 0, 1)) * (1 - np.clip(blo * g, 0, 1)); y = x @ np.float32((.114, .587, .299)); x = y[..., None] + (x - y[..., None]) * sat; x = x * np.float32(warm); x = np.clip(x, 0, 1); x = x + (con - 1) * (x * (1 - x)) * (2 * x - 1) * 4 * .5; x = lift + x * (1 - lift); x = x * VIG
    r = np.random.default_rng(i * 7 + 1); gr = cv2.resize(r.normal(0, 1, (H * 2 // 3, W * 2 // 3)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR); x = x + (gr * .017 * (1 - .5 * np.clip(y, 0, 1)))[..., None]; o = lids(k, u)
    if o < .995:                                                              # two lids meeting in a soft line, a little pink where the light comes through them
        q = np.abs(_X - W / 2) / (W * .5); hh = H * (.02 + .66 * o ** 1.25) * np.sqrt(np.clip(1.32 - q ** 2 * (1.25 - .9 * o), 0, 2)) - H * .03 * (1 - o); d = (hh - np.abs(_Y - H * .47)) / (70 + 60 * o); m = np.clip(d, 0, 1); m = m * m * (3 - 2 * m); x = x * m[..., None] + np.float32((.010, .012, .022)) * (1 - m[..., None])
    left = n - i; last = DUR[k] - u
    for j, (t0, al, sh) in enumerate(words(k)):
        f = (1.0 if k == 0 and u < .2 else ease(t0, t0 + .22, u)) * (ease(0, .14, last) if k not in (3,) else 1.0) * (1 - ease(2.75, 3.0, u) if k == 7 else 1.0)          # his shirt hangs behind the last words: they make room for it
        if f > 0: x = x * (1 - (sh * f)[..., None]); x = x * (1 - (al * f)[..., None]) + np.float32((.93, .965, .985)) * (al * f)[..., None]
    return np.clip(x * 255 + .5, 0, 255).astype(np.uint8)


def reader(p, h2):
    pr = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout.strip().split(','); w, h = map(int, pr[:2]); f = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
    while True:
        b = f.stdout.read(w * h * 3)
        if len(b) < w * h * 3: return
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3)


def film(parts, out):
    import soundfile as sf, credit
    os.environ['CQ_KNOBS'] = '{"credit": "end"}'; n = AT[-1]; song = os.path.join(HERE, 'songs', SONG); cr = credit.Credit('nycfeel', 1, n, song); t0 = DROP - AT[HIT] / FPS; a, sr = sf.read(os.path.join(song, 'master.ogg'), dtype='float32', always_2d=True); a = a[int(round(t0 * sr)):int(round((t0 + n / FPS) * sr))].copy(); g = min(1.0 if np.abs(a).max() > .9 else .93 / np.abs(a).max(), 4); a *= g; k = int(.012 * sr); a[:k] *= np.linspace(0, 1, k)[:, None]; a[-k:] *= np.linspace(1, 0, k)[:, None]; wav = out + '.wav'; sf.write(wav, a, sr); print('song %s %.2f to %.2f s, gain %.2f' % (SONG, t0, t0 + n / FPS, g))
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-maxrate', '15M', '-bufsize', '30M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE); i = 0
    for k in range(8):
        ps = sorted(glob.glob(os.path.join(parts, 's%d_*.world.mkv' % (k + 1))), key=lambda p: int(re.search(r'_(\d+)\.', p).group(1))); f = 0
        for p in ps:
            assert int(re.search(r'_(\d+)\.', p).group(1)) == f, 'a hole before %s (at %d)' % (p, f)
            for w, b in zip(reader(p, 1), reader(p.replace('.world.', '.bird.'), 2)):
                h = b.shape[0] // 2; x = finish(w, (b[:h], b[h:]), k, f / FPS, i, n); x = cr(x, i) if cr.active else x; enc.stdin.write(np.ascontiguousarray(x).tobytes()); f += 1; i += 1
        assert f == NF[k], 'shot %d has %d of %d frames' % (k + 1, f, NF[k]); print('shot', k + 1, 'done', flush=True)
    enc.stdin.close(); enc.wait(); os.remove(wav)


def sheet(pre, out, spec):
    ims = []
    for q in spec.split(','):
        k, u = q.split(':'); w = cv2.imread('%s_%s_%s.png' % (pre, k, u)); z = np.zeros((*w.shape[:2], 3), np.uint8); ims.append(finish(w, (z, z), int(k) - 1, float(u), int(k) * 40, 9999))
    cv2.imwrite(out, np.concatenate(ims, 1) if len(ims) < 5 else np.concatenate([np.concatenate(ims[:len(ims) // 2], 1), np.concatenate(ims[len(ims) // 2:], 1)], 0), [1, 93])


if __name__ == '__main__': sheet(sys.argv[1], sys.argv[2], sys.argv[4]) if '--sheet' in sys.argv else film(sys.argv[1], sys.argv[2])
