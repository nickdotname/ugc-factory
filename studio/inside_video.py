#!/usr/bin/env python3
"""What's really inside a song? (@how.does.that, 2026-12-29, after a reel Dylan sent of a hot dog cut down to an atom): a knife halves 16 bars of our song 21 times and you hear every half,
until it is a note, then nothing; the knife is set down on the record like a needle and the whole song is back.
    python studio/inside_video.py studio/songs/wont-be-the-same-again 1 out.mp4        all of it
    ... --part 0-360 DIR | --join DIR | --frames 0,150 (a sheet) | --sound"""
import glob, os, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from inside import story as S
W, H, FPS, N = 1080, 1920, 30, S.N
SUNG = ["I'm crying,", "cause we|could have", "been so|much more.", "Baby girl you|threw it away", "and you'll be|regretting that", "for your life,", "I don't care,", "I don't|give a f***,"]          # his confirmed words, in handfuls
_C, _W = {}, None


def sung():
    """[[from, to, [[word, when, line]]]], in film seconds"""
    global _W
    if _W is None:
        import lyrics
        off = S.SLAM - S.START; w = [x for x in lyrics.words(S.DIR, S.START, S.START + S.MUSIC * S.BEAT + .3) if x[1] + off < S.DUR - .4]; want = [(x, h, l) for h, t in enumerate(SUNG) for l, q in enumerate(t.split('|')) for x in q.split()]; say = lambda x: 'f***,' if x.lower().startswith('fuck') else x; assert [say(a[0]) for a in w] == [x for x, _, _ in want], [a[0] for a in w]; _W = []
        for (x, h, l), a in zip(want, w):
            if h == len(_W): _W.append([a[1] + off, None, []])
            _W[h][2].append([x, a[1] + off, l])
        for a, b in zip(_W, _W[1:] + [[S.DUR - .12]]): a[1] = min(b[0], a[2][-1][1] + 1.5)
    return _W


def text(lines, size, col=(255, 255, 255), wide=960, h=420, shade=70):
    """lines in the middle of a W x h strip, each word its own layer: [(premultiplied rgba, middle x, middle y)]"""
    k = (tuple(map(tuple, lines)), size, col, h, shade)
    if k in _C: return _C[k]
    from PIL import Image, ImageDraw, ImageFont
    import cv2
    Q = 2
    while True:
        f = ImageFont.truetype(os.path.join(HERE, '..', 'fonts', 'Montserrat-ExtraBold.ttf'), size * Q); sp = f.getlength(' ') * .8; tw = [sum(f.getlength(x) for x in r) * 1.06 + sp * (len(r) - 1) for r in lines]
        if max(tw) < wide * Q: break
        size -= 4
    out = []; lh = size * 1.12 * Q; y = h * Q / 2 - lh * (len(lines) - 1) / 2
    for r, t in zip(lines, tw):
        x = W * Q / 2 - t / 2
        for q in r:
            g = f.getlength(q) * 1.06; im = Image.new('L', (W * Q, h * Q), 0); ImageDraw.Draw(im).text((x + g / 2, y), q, font=f, fill=255, anchor='mm'); a = cv2.resize(np.asarray(im, np.float32) / 255, (W, h), interpolation=cv2.INTER_AREA)[..., None]; s = np.roll(np.pad(cv2.GaussianBlur(a, (0, 0), 7), ((0, 5), (0, 0))), 5, 0)[:h, :, None] * shade / 100; al = a + s * (1 - a); out.append((np.concatenate([a * np.float32(col) + s * (1 - a) * np.float32((18, 10, 30)), al], 2), (x + g / 2) / Q, y / Q)); x += g + sp
        y += lh
    _C[k] = out; return out


def pill(s):
    if ('p', s) in _C: return _C['p', s]
    from PIL import Image, ImageDraw, ImageFont
    import cv2
    Q = 2; f = ImageFont.truetype(os.path.join(HERE, '..', 'fonts', 'Montserrat-ExtraBold.ttf'), 50 * Q); w = f.getlength(s) + 72 * Q; im = Image.new('RGBA', (W * Q, 100 * Q), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle((W * Q / 2 - w / 2, 6 * Q, W * Q / 2 + w / 2, 92 * Q), 43 * Q, fill=(28, 18, 40, 255)); d.text((W * Q / 2, 48 * Q), s, font=f, fill=(255, 255, 255, 255), anchor='mm'); a = np.asarray(im, np.float32); al = a[..., 3:] / 255; _C['p', s] = r = cv2.resize(np.concatenate([a[..., :3] * al, al], 2), (W, 100), interpolation=cv2.INTER_AREA); return r


def finish(im, i):
    import cv2
    t = i / FPS; x = im.astype(np.float32)
    def lay(s, y, z=1., cx=W / 2, cy=None):
        if z != 1: cy = s.shape[0] / 2 if cy is None else cy; s = cv2.warpAffine(s, np.float32([[z, 0, cx * (1 - z)], [0, z, cy * (1 - z)]]), (W, s.shape[0]), flags=cv2.INTER_LINEAR)
        x[y:y + s.shape[0]] = x[y:y + s.shape[0]] * (1 - s[..., 3:]) + s[..., :3]
    n = S.level(t); u = t - (S.CUT[n - 1] if n else -9); pop = 1 + .09 * max(0, 1 - u / .16) ** 2
    if t < S.CUT[1] - 1e-6:                                    # the question, until the second cut
        for q in text([["What's", 'really'], ['inside', 'a', 'song?']], 118, h=300): lay(q[0], 120)
        lay(pill('%d cut%s  =  %s' % (n, '' if n == 1 else 's', S.label(n)[0])), 425, pop)
    elif t < S.SLAM:
        a, b = S.label(n); lay(pill('%d cuts' % n), 130, pop)
        for q in text([a.split()] if n < 21 else [['nothing']], 170, h=260): lay(q[0], 205, pop, W / 2, 130)
        for q in text([(b if n < 21 else 'less than one sample').split()], 58, h=90): lay(q[0], 428)
    else:
        lay(pill('0 cuts  =  16 bars'), 130)
        for h, (a, b, ws) in enumerate(sung()):
            if not a - .04 <= t < b - .04: continue
            ls = [[w[0] for w in ws if w[2] == l] for l in range(max(w[2] for w in ws) + 1)]; W1, W2 = text(ls, 140, h=330), text(ls, 140, (30, 14, 44), h=330, shade=0)
            for q, y_, (_, tw, _), nx in zip(W1, W2, ws, ws[1:] + [[0, b, 0]]):
                if t >= tw - .04: v = min(1., (t - tw + .04) / .15); on = t < nx[1] - .04; s = y_ if on else q; lay(s[0], 235, 1 + .06 * (1 - v) ** 2, s[1], s[2])
    return np.clip(x + .5, 0, 255).astype(np.uint8)


def encoder(out, wav=None, crf=15, rate='20M'):
    v = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709']; return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-'] + (['-i', wav] if wav else []) + ['-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf), '-pix_fmt', 'yuv420p'] + v + (['-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', '-maxrate', rate, '-bufsize', '%dM' % (2 * int(rate[:-1]))] if wav else []) + [out], stdin=subprocess.PIPE)


def pictures(frames):
    from inside import draw
    w = draw.World(W, H); n = int(os.environ.get('CQ_LIGHTS', '20'))
    for i in frames: yield i, w.draw(i / FPS, n)


def part(a, b, d):
    import time
    os.makedirs(d, exist_ok=True); p = encoder(os.path.join(d, '%05d.mkv' % a), crf=8); t = time.time()
    for i, im in pictures(range(a, b)): p.stdin.write(im.tobytes())
    p.stdin.close(); assert p.wait() == 0; print('@@ %d-%d in %.0f s' % (a, b, time.time() - t), flush=True)


def sound(out):
    import soundfile as sf
    from inside import sound as Q
    y, rows, head = Q.make(); sf.write(out, y, S.SR)


def join(d, song_dir, out):
    import credit
    os.environ['CQ_KNOBS'] = '{"credit": "end"}'; cr = credit.Credit('nycfeel', 1, N, song_dir); ps = sorted(glob.glob(os.path.join(d, '**', '*.mkv'), recursive=True), key=lambda p: int(os.path.basename(p)[:-4])); i = 0
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'a.wav'); sound(wav); e = encoder(out, wav, 15)
        for p in ps:
            assert int(os.path.basename(p)[:-4]) == i, 'a hole before %s (at %d)' % (p, i); f = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
            while len(b := f.stdout.read(W * H * 3)) == W * H * 3: im = finish(np.frombuffer(b, np.uint8).reshape(H, W, 3), i); e.stdin.write(np.ascontiguousarray(cr(im, i)).tobytes()); i += 1
        assert i == N, '%d of %d frames' % (i, N); e.stdin.close(); assert e.wait() == 0


def main():
    a = sys.argv[1:]; song_dir, out = a[0], a[2]
    if os.path.basename(os.path.normpath(song_dir)) != S.SONG: print('skip: this film is cut to %s' % S.SONG); sys.exit(3)
    if '--part' in a: x, y = a[a.index('--part') + 1].split('-'); return part(int(x), min(int(y), N), a[a.index('--part') + 2])
    if '--join' in a: return join(a[a.index('--join') + 1], song_dir, out)
    if '--sound' in a: return sound(out)
    if '--frames' in a:
        import cv2
        return cv2.imwrite(out, np.hstack([finish(im, i) for i, im in pictures([int(x) for x in a[a.index('--frames') + 1].split(',')])])[..., ::-1], [1, 92])
    with tempfile.TemporaryDirectory() as tmp: part(0, N, tmp); join(tmp, song_dir, out)


if __name__ == '__main__': main()
