"""What the `tricks` formats share: the words on the glass and the command line."""
import json, math, os, subprocess, sys, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); STUDIO = os.path.dirname(HERE); FONTS = os.path.join(os.path.dirname(STUDIO), 'fonts'); W, H, FPS = 1080, 1920, 30


class Page:
    def __init__(s, title): s.title = title; s.c = {}
    def plate(s, kind, key):
        if (kind, key) in s.c: return s.c[kind, key]
        from PIL import Image, ImageDraw, ImageFont, ImageFilter
        F = lambda n, z: ImageFont.truetype(os.path.join(FONTS, n), z); m = Image.new('L', (W, 330 if kind == 'cap' else 210), 0); d = ImageDraw.Draw(m); fit = lambda ls, n, z, w: next(q for q in range(z, 20, -2) if max(d.textlength(l, font=F(n, q)) for l in ls) <= w)
        if kind == 'cap': z = fit(key, 'TitanOne-Regular.ttf', 92, 850); [d.text((W // 2 - 30, 165 + (j - (len(key) - 1) / 2) * z * 1.12), l, font=F('TitanOne-Regular.ttf', z), fill=255, anchor='mm') for j, l in enumerate(key)]
        else: z = fit([key], 'TitanOne-Regular.ttf', 66, 820); d.text((W // 2, 70), key, font=F('TitanOne-Regular.ttf', z), fill=255, anchor='mm'); d.text((W // 2, 134), 'Close Quarters', font=F('Montserrat-ExtraBold.ttf', 38), fill=240, anchor='mm')
        a = np.asarray(m, np.float32) / 255; e = np.asarray(m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255; g = np.asarray(m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(12)), np.float32) / 255; s.c[kind, key] = (a, np.minimum(1, e), g); return s.c[kind, key]

    def lay(s, im, p, y, size=1., alpha=1., rgb=(255, 250, 236)):
        a, e, g = p
        if abs(size - 1) > .002: M = cv2.getRotationMatrix2D((W / 2, a.shape[0] / 2), 0, size); a, e, g = (cv2.warpAffine(x, M, (W, x.shape[0]), flags=cv2.INTER_LINEAR) for x in p)
        z = im[y:y + len(a)].astype(np.float32); ink = np.array((20, 14, 30), np.float32); z *= 1 - .38 * alpha * g[..., None]; z += (ink - z) * (.82 * alpha * e)[..., None]; z += (np.array(rgb, np.float32) - z) * (alpha * a)[..., None]; im[y:y + len(a)] = np.clip(z, 0, 255)

    def letter(s, im, words, since, left, y=1235, rgb=(255, 250, 236)):
        s.lay(im, s.plate('title', s.title), 215)
        if words: pop = 1 + .16 * math.exp(-since * 11) * math.cos(since * 24) * (since < .6) if since < 100 else 1; s.lay(im, s.plate('cap', tuple(words)), y, pop, min(1, left / .08), rgb)
        return im


def main(Show, report, info):
    a = sys.argv; song_dir, seed, out = a[1], int(a[2]), os.path.abspath(a[3]); S = Show(song_dir, seed); import knobs as K
    if '--frames' in a:
        q = a[a.index('--frames') + 1]; fr = [int((s['a'] + f * (s['b'] - s['a'])) * FPS + .5) for s in S.shots for f in (.12, .7)] if q == 'auto' else [int(float(x[:-1]) * FPS) if x.endswith('s') else int(x) for x in q.split(',')]
        ims = [cv2.resize(S.frame(min(S.n - 1, f)), (360, 640), interpolation=cv2.INTER_AREA) for f in fr]; per = min(10, len(ims)); ims += [ims[0] * 0] * (-len(ims) % per); cv2.imwrite(out, np.vstack([np.hstack(ims[j:j + per]) for j in range(0, len(ims), per)])[..., ::-1]); print('sheet', out, fr); return
    y = S.sound()
    if '--report' in a: rep = report(S, y); print(json.dumps(rep, indent=1, default=float))
    import soundfile as sf
    if '--sound' in a: sf.write(a[a.index('--sound') + 1], y, 44100); return
    tmp = tempfile.mkdtemp(prefix='tricks-'); wav = os.path.join(tmp, 'a.wav'); sf.write(wav, y, 44100); part = os.path.join(tmp, 'v.mp4')
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-t', '%.4f' % S.dur, '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    import time; t0 = time.time()
    for i in range(S.n):
        p.stdin.write(S.frame(i).tobytes())
        if i % 60 == 0: print('frame', i, '%.0f s' % (time.time() - t0), flush=True)
    p.stdin.close(); p.wait(); os.remove(wav); os.rmdir(tmp)
    with open(out[:-4] + '.json', 'w') as f: json.dump(dict(K.record(), plan=info(S)), f)
    print('done', out, K.record()['knobs'], '%.1f s' % S.dur)
