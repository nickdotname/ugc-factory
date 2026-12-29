"""Sound, captions and the join of the lesson film.   python score.py PIECES_DIR out.mp4 [MASTER]      python score.py mouth VOCAL_STEM
Before the drop: the voices (Kokoro, free), a clock and small noises made with numpy. From the drop: the master alone, untouched."""
import glob, json, math, os, subprocess, sys, tempfile
import numpy as np
from score_base import Mix, load, filt, loud, whoosh, thud, pop, noise, t_, env, SR
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); J = json.load(open(os.path.join(HERE, 'film.json'))); D, N = J['drop'], J['frames']


def takes():
    out = []
    for q in J['voice']:
        x = load(os.path.join(HERE, 'voice', q['f']), 1)[:, 0]; x = x[int(q['a'] * SR):int(q['b'] * SR)].copy()
        if 'up' in q: n = int(len(x) / q['up']); x = np.interp(np.arange(n) * q['up'], np.arange(len(x)), x)      # a smaller throat: only before the song
        k = int(.012 * SR); x[:k] *= np.linspace(0, 1, k); x[-k:] *= np.linspace(1, 0, k); x = x / np.sqrt((x[np.abs(x) > .02 * np.abs(x).max()] ** 2).mean()) * .16; out.append((q['who'], q['at'], x))
    return out


def mouth(stem):
    n = int(D * 60) + 10; E = {'goose': np.zeros(n), 'red': np.zeros(n)}; w = SR // 60
    v = filt(load(stem, 1)[:, 0][int(J['at'] * SR):int(J['to'] * SR)], 180, 3500); e = np.array([np.sqrt((v[i:i + w] ** 2).mean()) for i in range(0, len(v) - w, w)]); e = np.convolve(e / np.percentile(e, 90), [.25, .5, .25], 'same').clip(0, 1); E['sing'] = np.r_[np.zeros(int(round(D * 60))), e ** .7]
    for who, at, x in takes():
        e = np.array([np.sqrt((x[i:i + w] ** 2).mean()) for i in range(0, len(x) - w, w)]); e = np.convolve(e / np.percentile(e, 92), [.25, .5, .25], 'same').clip(0, 1); i = int(at * 60); E[who][i:i + len(e)] = np.maximum(E[who][i:i + len(e)], e ** .8)
    json.dump({k: [round(float(x), 3) for x in v] for k, v in E.items()}, open(os.path.join(HERE, 'mouth.json'), 'w'))


def sound(master):
    m = Mix(N / 30); x = load(master); x = x[int(J['at'] * SR):int(J['at'] * SR) + int((N / 30 - D) * SR)].copy(); k = int(.003 * SR); x[:k] *= np.linspace(0, 1, k)[:, None]; k = int(.02 * SR); x[-k:] *= np.linspace(1, 0, k)[:, None]
    s = Mix(N / 30); s.add(x, D); lv = loud(s.y[int(D * SR):int(N / 30 * SR)]); v = Mix(D)
    for who, at, y in takes(): v.add(y + filt(y, 2200, 7000) * .3, at, 1., .15 if who == 'goose' else -.15)
    y = v.y[:int(D * SR)]; y *= 10 ** ((lv - 1.5 - loud(y)) / 20); y = np.tanh(y * 1.1) / 1.1; f = Mix(D)
    f.add(filt(noise(D), 120, 700) * .010, 0)
    for i in range(int(D / .5)): t = t_(.05); f.add(filt(noise(.05), 1800 if i % 2 else 2500, 6000) * env(t, .001, .008) * .5, .25 + .5 * i, 1., .4)
    g = J['say']['grab']; f.add(thud(170, .12), g - .01, .35); f.add(whoosh(.40, 250, 1500), g + .10, .5); f.add(whoosh(.18, 500, 3500), D - .20, 1.); b = thud(80, .22); b[-300:] *= np.linspace(1, 0, 300); f.add(b, D - .05, 1.3)
    f.y = f.y[:int(D * SR)]; f.y[-60:] *= np.linspace(1, 0, 60)[:, None]; y = np.clip(y + f.y, -.98, .98); out = s.y[:int(N / 30 * SR)]; out[:len(y)] += y; print('song %.1f LUFS, talk %.1f' % (lv, loud(y))); return np.clip(out, -1, 1)


def captions():
    from PIL import Image, ImageDraw, ImageFont
    F = os.path.join(REPO, 'fonts', 'BagelFatOne-Regular.ttf'); fc = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'), 38)
    def draw(i):
        t = i / 30; im = Image.new('RGBA', (1080, 1920)); d = ImageDraw.Draw(im); any_ = False
        for c in J['caps']:
            if c['words'][0][1] - .02 <= t < c['to']:
                a = 1 if c['words'][0][1] <= 0 else min(1, (t - c['words'][0][1] + .06) / .12); s = (.80 + .20 * a + .06 * math.sin(math.pi * a)) * c.get('big', 1); f = ImageFont.truetype(F, int(112 * s)); sp = f.getlength(' '); hot = max([q for q, (_, u) in enumerate(c['words']) if u - .02 <= t] or [0]); rows = [[]]
                for q, (word, _) in enumerate(c['words']):                      # a word that starts with a line break opens a new row
                    if word[0] == '\n': rows.append([])
                    rows[-1].append((q, word.strip()))
                for r, row in enumerate(rows):
                    y = 1400 + (r - (len(rows) - 1) / 2) * 118 * s; w = [f.getlength(x) for _, x in row]
                    for step in (0, 1):
                        x = 540 - (sum(w) + sp * (len(w) - 1)) / 2
                        for (q, word), ww in zip(row, w): d.text((x, y + (6 if not step else 0)), word, font=f, anchor='lm', fill=(25, 12, 30) if not step else ((255, 214, 40) if q == hot else (255, 255, 255)), **({'stroke_width': int(15 * s), 'stroke_fill': (25, 12, 30)} if not step else {})); x += ww + sp
                any_ = True
        if t >= D + .3: d.text((540, 1530), J['credit'], font=fc, anchor='mm', fill=(255, 255, 255, 255), stroke_width=5, stroke_fill=(25, 14, 40, 235)); any_ = True
        return np.asarray(im) if any_ else None
    return draw


def main():
    if sys.argv[1] == 'mouth': return mouth(sys.argv[2])
    import soundfile as sf
    pieces, out = sys.argv[1:3]; master = sys.argv[3] if len(sys.argv) > 3 else os.path.join(REPO, 'studio', 'songs', J['song'], 'master.ogg'); a = tempfile.mktemp(suffix='.wav'); sf.write(a, sound(master), SR, subtype='PCM_24')
    if out.endswith('.wav'): os.replace(a, out); return
    P = sorted(glob.glob(os.path.join(pieces, 'lesson_*.mkv')), key=lambda p: int(os.path.basename(p)[7:].split('.')[0].split('_')[0])); c = captions(); i = 0
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '30', '-i', '-', '-i', a, '-vf', 'unsharp=5:5:.6:5:5:0,scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
    for p in P:
        r = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        while len(b := r.stdout.read(1080 * 1920 * 3)) == 1080 * 1920 * 3:
            f = np.frombuffer(b, np.uint8).reshape(1920, 1080, 3); o = c(i)
            if o is not None: m = np.flatnonzero(o[..., 3].any(1)); s = slice(m[0], m[-1] + 1); al = o[s, :, 3:].astype('f4') / 255; f = f.copy(); f[s] = (f[s] * (1 - al) + o[s, :, :3] * al + .5).astype(np.uint8)
            enc.stdin.write(f.tobytes()); i += 1
    enc.stdin.close(); assert enc.wait() == 0; os.remove(a); assert i == N, (i, N); print(out, i, 'frames')


if __name__ == '__main__': main()
