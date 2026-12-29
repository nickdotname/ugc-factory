"""Sound and captions of a film of studio/hdt, and the join.   python score.py hen PIECES_DIR out.mp4

Before the drop: the voice and small noises drawn with numpy (nothing licensed, no music). From the drop: the master alone, untouched, at full level."""
import json, math, os, subprocess, sys, glob
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); SR = 48000


def load(f, ch=2): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4').reshape(-1, ch)
def filt(x, lo=None, hi=None, o=2):
    from scipy.signal import butter, sosfilt
    if lo: x = sosfilt(butter(o, lo, 'high', fs=SR, output='sos'), x)
    if hi: x = sosfilt(butter(o, hi, 'low', fs=SR, output='sos'), x)
    return x
R_ = np.random.default_rng(3); t_ = lambda d: np.arange(int(d * SR)) / SR; noise = lambda d: R_.normal(0, .3, int(d * SR)); sweep = lambda f: 2 * np.pi * np.cumsum(f) / SR
def env(t, a, d): return np.minimum(1, t / a) * np.exp(-t / d)
def crunch(d=.13): t = t_(d); g = (R_.random(len(t)) < .012) * R_.uniform(.3, 1, len(t)); return filt(np.convolve(g, np.exp(-np.arange(200) / 34) * R_.normal(0, 1, 200))[:len(t)], 700, 6500) * env(t, .003, .05) * .55
def whoosh(d=.45, f0=300, f1=1900): t = t_(d); x = noise(d); k = np.sin(np.pi * t / d) ** 2; return filt(x, f0, f1) * k * .9
def pop(f=420, up=2.2, d=.12): t = t_(d); return np.sin(sweep(f * (1 + (up - 1) * t / d))) * env(t, .002, .035) * .8
def thud(f=95, d=.28): t = t_(d); return (np.sin(sweep(f * (1 + 1.4 * np.exp(-t / .02)))) * env(t, .002, .08) + filt(noise(d), None, 900) * env(t, .001, .02) * .8) * .9
def wicker(): return filt(noise(.16), 900, 5000) * env(t_(.16), .002, .03) * .8 + np.pad(filt(noise(.08), 1200, 6000) * env(t_(.08), .001, .02), (int(.05 * SR), int(.03 * SR))) * .5
def gulp(d=.42): t = t_(d); f = 210 * (1 + .9 * np.sin(np.pi * np.minimum(1, t / .16)) ** 2) * np.exp(-t * 1.2); return (np.sin(sweep(f)) + .3 * np.sin(2 * sweep(f))) * np.sin(np.pi * t / d) ** .7 * .55 + filt(noise(d), 200, 900) * np.exp(-((t - .1) / .05) ** 2) * .4
def cluck(f=520, d=.11): t = t_(d); p = sweep(f * (1 + .5 * np.sin(np.pi * t / d)) * (1 - .3 * t / d)); return filt(np.tanh(2.4 * (np.sin(p) + .6 * np.sin(2 * p) + .4 * np.sin(3 * p) + .25 * np.sin(5 * p))), 350, 4200) * env(t, .006, .045) * .55
def strain(d): t = t_(d); f = 300 + 240 * (t / d) ** 2; p = sweep(f * (1 + .035 * np.sin(2 * np.pi * 15 * t))); return filt(np.tanh(2 * (np.sin(p) + .55 * np.sin(2 * p) + .35 * np.sin(3 * p))) + noise(d) * .5, 380, 3600) * (.25 + .75 * t / d) * np.minimum(1, (d - t) / .02) * .30
def rattle(d): t = t_(d); return filt(noise(d), 1500, 7000) * (np.sin(2 * np.pi * 15.1 * t) > .3) * (t / d) ** 1.5 * .30
def rumble(d): t = t_(d); return np.sin(2 * np.pi * 52 * t) * (t / d) ** 2 * .35
def birds(d):
    y = np.zeros(int(d * SR))
    for _ in range(int(d * 1.6)): a = R_.uniform(0, d - .3); n = R_.integers(2, 5); f = R_.uniform(2600, 4300)
    for _ in range(int(d * 1.6)):
        a = R_.uniform(0, max(.1, d - .4)); f = R_.uniform(2700, 4300)
        for k in range(R_.integers(2, 5)): t = t_(.05); s = int((a + k * .085) * SR); z = np.sin(sweep(f * (1 + .25 * np.sin(np.pi * t / .05)))) * np.sin(np.pi * t / .05) * .05; y[s:s + len(z)] += z[:len(y) - s]
    return y + filt(noise(d), 250, 1100) * .010
def drip(f=900): t = t_(.10); return np.sin(sweep(f * (1 + .8 * t / .1))) * env(t, .002, .022) * .5
def beatbox(f): return thud(f, .14)


class Mix:
    def __init__(s, dur): s.y = np.zeros((int(dur * SR) + SR, 2))
    def add(s, x, at, g=1., pan=0.):
        x = np.asarray(x); x = np.stack([x * math.cos((pan + 1) * math.pi / 4) * 1.414, x * math.sin((pan + 1) * math.pi / 4) * 1.414], 1) if x.ndim == 1 else x; i = int(round(at * SR)); j = max(0, -i); i = max(0, i); n = min(len(x) - j, len(s.y) - i)
        if n > 0: s.y[i:i + n] += x[j:j + n] * g


def loud(y):
    """Integrated loudness, LUFS, by ffmpeg."""
    import re, tempfile, soundfile as sf
    f = tempfile.mktemp(suffix='.wav'); sf.write(f, y, SR); e = subprocess.run(['ffmpeg', '-hide_banner', '-i', f, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; os.remove(f); return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1])


def slow(x, k):
    '''Longer, at the same pitch.'''
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', 'rubberband=tempo=%g:transients=smooth' % k, '-f', 'f32le', '-'], input=x.astype('f4').tobytes(), capture_output=True)
    if r.returncode: r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', 'atempo=%g' % k, '-f', 'f32le', '-'], input=x.astype('f4').tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, 'f4').copy()


def speech(J, mix, level):
    """The takes chosen in the film's json: [{f, a, b, at}] (from a to b of the take, laid at `at`), a dry voice, brought to one loudness."""
    parts = []
    for q in J['voice']:
        x = load(os.path.join(HERE, 'voice', q['f']), 1)[:, 0]; x = x[int(q['a'] * SR):int(q['b'] * SR)].copy(); x = slow(x, q['tempo']) if 'tempo' in q else x; n = int(.008 * SR); x[:n] *= np.linspace(0, 1, n); x[-n * 3:] *= np.linspace(1, 0, n * 3); parts.append((filt(x, 75) * q.get('g', 1.), q['at']))
    y = np.zeros(int((max(a + len(x) / SR for x, a in parts) + .1) * SR))
    for x, a in parts: i = int(a * SR); y[i:i + len(x)] += x
    pres = filt(y, 2200, 6500) * .35; y = y + pres; e = np.sqrt(np.convolve(y ** 2, np.ones(960) / 960, 'same')) + 1e-6; th = np.percentile(e[e > .01], 60); y = y * np.minimum(1, (th / e)) ** .45; y *= 10 ** ((level - loud(np.stack([y, y], 1))) / 20); mix.add(np.tanh(y * 1.05) / 1.05, 0)


def song(J, mix):
    m = load(os.path.join(REPO, 'studio', 'songs', J['song'], 'master.ogg')); x = m[int(J['at'] * SR):int(J['to'] * SR)].copy(); n = int(.004 * SR); x[:n] *= np.linspace(0, 1, n)[:, None]; n = int(.03 * SR); x[-n:] *= np.linspace(1, 0, n)[:, None]; mix.add(x, J['drop'])


# ---------- captions: two or three words, the one being said in colour
def caps(J, W=1080, H=1920, film=''):
    from PIL import Image, ImageDraw, ImageFont
    from gfx import Graphics
    GR = Graphics(film)
    F = ImageFont.truetype(os.path.join(REPO, 'fonts', J.get('font', 'BagelFatOne-Regular.ttf')), J.get('capsize', 92)); fc = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'), 27); hot = tuple(J.get('hot', (255, 92, 70)))
    def row(d, words, k, cy, s=1.):
        f = F if s == 1. else F.font_variant(size=int(F.size * s)); sp = f.getlength(' '); w = [f.getlength(x) for x in words]; x = W / 2 - (sum(w) + sp * (len(w) - 1)) / 2
        for q, (word, ww) in enumerate(zip(words, w)): d.text((x, cy + 5), word, font=f, fill=(25, 12, 30), stroke_width=int(13 * s), stroke_fill=(25, 12, 30), anchor='lm'); x += ww + sp
        x = W / 2 - (sum(w) + sp * (len(w) - 1)) / 2
        for q, (word, ww) in enumerate(zip(words, w)): d.text((x, cy), word, font=f, fill=hot if q == k else (255, 255, 255), anchor='lm'); x += ww + sp
    def draw(i):
        t = i / 30; im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im); any_ = i in GR.g; GR.draw(d, i)
        for c in J['caps']:                                                    # {words: [[word, from]], to, y}
            if c['words'][0][1] - .03 <= t < c['to']:
                k = max([q for q, (_, a) in enumerate(c['words']) if a - .03 <= t] or [0]); a = (t - c['words'][0][1] + .03) / .10; s = .72 + .28 * min(1, a) + .08 * math.sin(math.pi * min(1, a)); row(d, [w.upper() if J.get('upper') else w for w, _ in c['words']], k, c.get('y', J.get('capy', 1310)), round(s * c.get('s', 1.), 2)); any_ = True
        if t >= J.get('credit_from', J['drop']): x = J['credit']; d.text((W / 2, J.get('credity', 1470)), x, font=fc, fill=(255, 255, 255, 215), stroke_width=3, stroke_fill=(20, 10, 25, 150), anchor='mm'); any_ = True
        return np.asarray(im) if any_ else None
    return draw


def main():
    film, pieces, out = sys.argv[1:4]; J = json.load(open(os.path.join(HERE, film + '.json'))); import importlib, soundfile as sf, tempfile
    dur = J['frames'] / 30; mix = Mix(dur); sys.path.insert(0, HERE); song(J, mix); lv = loud(mix.y[int(J['drop'] * SR):int(dur * SR)]); speech(J, mix, J.get('voice_lufs', lv - 2.0)); importlib.import_module(film + '_foley').lay(J, mix, sys.modules['__main__']); from scipy.ndimage import maximum_filter1d, uniform_filter1d; n0 = int(J['drop'] * SR); h = mix.y[:n0]; g = np.minimum(1, .92 / np.maximum(maximum_filter1d(np.abs(h).max(1), 481), 1e-6)); mix.y[:n0] = h * uniform_filter1d(g, 241)[:, None]; y = mix.y[:int(dur * SR)]; pk = np.abs(y[:int(J['drop'] * SR)]).max()
    a = tempfile.mktemp(suffix='.wav'); y = np.clip(y, -1, 1); sf.write(a, y, SR, subtype='PCM_24'); print('song %.1f LUFS, before %.1f LUFS, peak before %.2f' % (lv, loud(y[:int(J['drop'] * SR)]), pk))
    if out.endswith('.wav'): os.replace(a, out); return
    P = sorted(glob.glob(os.path.join(pieces, film + '_*.mkv'))); c = caps(J, film=film); enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', '30', '-i', '-', '-i', a, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-maxrate', '%dk' % (88 * 8000 / dur - 300), '-bufsize', '%dk' % (88 * 8000 / dur * 1.5), '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-t', '%.4f' % dur, out], stdin=subprocess.PIPE); i = 0
    def read(p):
        r = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-vf', 'scale=1080:1920:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        while len(b := r.stdout.read(1080 * 1920 * 3)) == 1080 * 1920 * 3: yield np.frombuffer(b, np.uint8).reshape(1920, 1080, 3)
    st = lambda p: int(os.path.basename(p).split('_')[1].split('.')[0]); over = {st(p) + k: f for p in P if st(p) in J.get('patches', []) for k, f in enumerate(read(p))}; print(len(over), 'frames redrawn')
    gain = None                                                              # a wall that jumps against a dark sky flickers: hold the large light steady in the stretches named in the json
    if J.get('steady'):
        import cv2; from scipy.ndimage import uniform_filter1d, gaussian_filter
        L = []
        for p in P:
            if st(p) not in J.get('patches', []): L += [cv2.resize(f, (18, 32), interpolation=cv2.INTER_AREA).astype('f4').mean(-1) + 6 for f in read(p)]
        L = np.stack(L); t = np.arange(len(L)) / 30; k = np.max([a * np.clip((t - x + .2) / .2, 0, 1) * np.clip((y + .2 - t) / .2, 0, 1) for x, y, a in J['steady']], 0); G = np.clip(uniform_filter1d(gaussian_filter(L, (0, 1, 1)), 13, axis=0) / gaussian_filter(L, (0, 1, 1)), .55, 1.8) ** k[:, None, None]; gain = lambda i: None if k[i] == 0 else cv2.resize(G[i].astype('f4'), (1080, 1920), interpolation=cv2.INTER_CUBIC)[..., None]
    Q = [p for p in P if st(p) not in J.get('patches', [])]; ends = [st(p) for p in Q[1:]] + [J['frames']]
    for p, end in zip(Q, ends):                                                # a piece gives way to the next one that starts inside it
        assert st(p) == i, (p, i)
        for f in read(p):
            if i >= end: break
            f = over.get(i, f); o = c(i); g = gain(i) if gain else None
            if g is not None: f = np.clip(f * g + .5, 0, 255).astype(np.uint8)
            if o is not None: m = np.flatnonzero(o[..., 3].any(1)); s = slice(m[0], m[-1] + 1); al = o[s, :, 3:].astype('f4') / 255; f = f.copy(); f[s] = (f[s] * (1 - al) + o[s, :, :3] * al + .5).astype(np.uint8)
            enc.stdin.write(f.tobytes()); i += 1
    enc.stdin.close(); assert enc.wait() == 0; assert i == J['frames'], i; os.remove(a); print(out, i, 'frames')


if __name__ == '__main__': main()
