"""Sound, eyelids, captions, cards and the join of The Night Light, part 1.   python mix.py PIECES_DIR out.mp4 MASTER   (out.wav: the sound alone)
Before the song: the voices (Kokoro, free) and noises made here with numpy. The song: the master alone, untouched. After it: the room again."""
import glob, math, os, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'lesson')); sys.path.insert(0, HERE)
from score_base import Mix, load, filt, loud, SR
SONG, S0, S1, END = 32.6, 96.63, 109.33, 47.6; N = 1428; R = np.random.default_rng(11); t_ = lambda d: np.arange(int(d * SR)) / SR; ns = lambda d: R.normal(0, .3, int(d * SR))
SAY = [('tell', 0, 88, .10, 'You wake up in a mall that closed in 1998.'), ('tell', 1, 88, 3.60, 'If she sees your eyes open, you stay.'), ('tell', 2, 78, 6.75, 'Forty beds. Someone is asleep in every one.'), ('tell', 3, 88, 10.85, 'They all have a tag, with a date on it. Yours is blank.'), ('tell', 4, 88, 16.0, 'Then the escalator starts.'), ('tell', 5, 88, 18.15, 'And she comes up.'), ('tell', 6, 88, 19.65, 'She tucks them in. She counts them.'), ('her', 0, 65, 21.95, 'Thirty-seven.'), ('her', 1, 65, 23.95, 'Thirty-eight.'), ('tell', 7, 78, 25.75, 'You close your eyes.'), ('tell', 8, 78, 28.15, 'Almost.'), ('her', 2, 65, 29.75, 'Thirty-nine.'), ('her', 3, 65, 45.95, 'Forty.')]


def take(who, i, sp):
    x = load(os.path.join(HERE, 'voice', '%s%d_%s_%d.wav' % (who, i, 'bm_lewis' if who == 'tell' else 'af_nicole', sp)), 1)[:, 0]; w = 480; e = np.array([np.sqrt((x[k:k + w] ** 2).mean()) for k in range(0, len(x) - w, w)]); on = np.flatnonzero(e > .03 * e.max()); x = x[max(0, on[0] * w - 600):(on[-1] + 2) * w].copy(); k = int(.01 * SR); x[:k] *= np.linspace(0, 1, k); x[-k:] *= np.linspace(1, 0, k); return x / np.sqrt((x[np.abs(x) > .02 * np.abs(x).max()] ** 2).mean()) * .16


def words(x, text):
    """When each word is said: shares of the letters, moved to the nearest dip in the voice."""
    ws = text.split(); g = np.array([len(w if w[:4] != '1998' else 'nineteen ninety eight') + 1.6 + 3.2 * (w[-1] in ',.') for w in ws], float); a = np.r_[0, np.cumsum(g)[:-1]] / (g.sum() - 3.2) * len(x) / SR; w = 480; e = np.convolve(np.array([np.sqrt((x[k:k + w] ** 2).mean()) for k in range(0, len(x) - w, w)]), np.ones(3) / 3, 'same'); out = [0.]
    for q in a[1:]: i = int(q * SR / w); lo, hi = max(0, i - 14), min(len(e), i + 15); out.append(max(out[-1] + .08, (lo + int(np.argmin(e[lo:hi]))) * w / SR))
    return list(zip(ws, out))


def hall(x, d=2.6, wet=.5, lo=250, hi=3800):
    """A big empty room: noise that dies away, one for each ear."""
    n = int(d * SR); out = []
    for k in range(2): h = np.random.default_rng(5 + k).normal(0, 1, n) * np.exp(-np.arange(n) / SR * 6.9 / d); h[:int(.018 * SR)] = 0; h = filt(h, lo, hi); h /= np.sqrt((h ** 2).sum()); m = len(x) + n; out.append(np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(h, m), m) * wet + np.pad(x, (0, n)))
    return np.stack(out, 1)


def thimble(f=1., g=1.):
    """A steel cap on an iron rail."""
    t = t_(.5); y = sum(a * np.sin(2 * np.pi * h * f * t + p) * np.exp(-t / d) for h, a, d, p in ((1870, .5, .10, 0), (2940, .7, .07, 1), (4630, .5, .05, 2), (6890, .35, .025, 3), (410, .8, .035, 0))); return (y + filt(ns(.5), 3000, 12000) * np.exp(-t / .0025) * 2) * np.minimum(1, t / .0004) * .30 * g
def rail(f=1.): t = t_(1.6); return sum(a * np.sin(2 * np.pi * h * f * t) * np.exp(-t / d) for h, a, d in ((187, .8, .5), (394, .6, .45), (1003, .35, .3), (1610, .2, .2))) * np.minimum(1, t / .0008) * .22
def clunk(): t = t_(.7); return (np.sin(2 * np.pi * 61 * t * (1 + .5 * np.exp(-t / .02))) * np.exp(-t / .13) + filt(ns(.7), 200, 1500) * np.exp(-t / .05) * 1.6) * .8
def motor(d):
    t = t_(d); w = 1 + .004 * np.sin(2 * np.pi * .7 * t); y = sum(np.sin(2 * np.pi * 47 * k * t * w + k) / k for k in (1, 2, 3, 5, 7)) * .16 + filt(ns(d), 80, 420) * .30; sq = np.zeros(len(t))
    for k in range(int(d / .55)): s = clack = filt(ns(.10), 700, 3200) * np.exp(-t_(.10) / .014) * .55; i = int(k * .55 * SR); sq[i:i + len(s)] += s[:len(sq) - i]
    c = np.sin(2 * np.pi * (780 + 30 * np.sin(2 * np.pi * 1.82 * t)) * t) * np.clip(np.sin(2 * np.pi * .91 * t), 0, 1) ** 6 * .05; return (y + sq + c) * np.minimum(1, t / 1.6)
def breath(d, inn, deep=1.): t = t_(d); e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** (1.2 if inn else .8); return (filt(ns(d), 900 if inn else 380, 4200 if inn else 2100) * .9 + filt(ns(d), 180, 500) * .25) * e * .16 * deep
def creak(d=1.1):
    t = t_(d); y = np.zeros(len(t)); p = 0.
    while p < d - .03: i = int(p * SR); g = filt(ns(.028), 500, 2600) * np.exp(-t_(.028) / .005) + np.sin(2 * np.pi * 640 * (1 + p * .3) * t_(.028)) * np.exp(-t_(.028) / .008) * .3; y[i:i + len(g)] += g[:len(y) - i]; p += .013 + .030 * abs(math.sin(2.7 * p)) + R.uniform(0, .006)
    return y * np.sin(np.pi * t / d) ** .6 * .30
def ratchet(): y = np.zeros(int(.34 * SR)); [y.__setitem__(slice(int(k * .036 * SR), int(k * .036 * SR) + 720), y[int(k * .036 * SR):int(k * .036 * SR) + 720] + filt(ns(.015), 1500, 9000) * np.exp(-t_(.015) / .0022) * 1.1) for k in range(8)]; return y
def lamp_(d): t = t_(d); return sum(np.sin(2 * np.pi * 100 * k * t) * a for k, a in ((1, .5), (2, .6), (3, .25), (6, .2), (9, .12))) * .05
def moth(d): t = t_(d); return filt(ns(d), 900, 5000) * np.clip(np.sin(2 * np.pi * 27 * t), 0, 1) ** 3 * np.clip(np.sin(2 * np.pi * .8 * t + 1), 0, 1) ** 2 * .10
def heart(): t = t_(.45); b = lambda x, f: np.sin(2 * np.pi * f * x) * np.exp(-x / .055) * (x > 0); return (b(t, 48) + .7 * b(t - .17, 56)) * .5


def sound(master, talk=None):
    n = int(END * SR); s = np.zeros((n, 2)); m = load(master); a = int(S0 * SR); L = int((S1 - S0) * SR); x = m[a:a + L].copy(); k = int(.003 * SR); x[:k] *= np.linspace(0, 1, k)[:, None]; k = int(.05 * SR); x[-k:] *= np.linspace(1, 0, k)[:, None]; i0 = int(SONG * SR); s[i0:i0 + L] = x; lv = loud(x)
    v = Mix(END); f = Mix(END); W = []
    for who, i, sp, at, text in SAY:
        y = take(who, i, sp); W.append((who, at, at + len(y) / SR, words(y, text) if who == 'tell' else [(text, 0.)]))
        if who == 'tell': y = y + filt(y, None, 220) * .5; v.add(np.stack([y, y], 1) + hall(y, 1.2, .05)[:len(y)] * .3, at, 1.)
        else:
            y = y + filt(y, 2500, 9000) * .8
            if i < 2: f.add(hall(filt(y, 250, 6000), 2.4, .32), at, .62, .3 if i == 0 else -.3)
            else: z = y * 1.25; d = int(.0006 * SR); st = np.stack([z, np.pad(filt(z, None, 2600), (d, 0))[:len(z)] * .30], 1); f.add(st if i == 2 else st[:, ::-1], at, 1.)
    y = v.y[:n]; y *= 10 ** ((lv - 4.0 - loud(y[:i0])) / 20); y = np.tanh(y * 1.15) / 1.15
    t = t_(END); room = filt(np.cumsum(ns(END)) * .004, 35, 240) * 1.0 + filt(ns(END), 300, 2400) * .006; buzz = sum(np.sin(2 * np.pi * 120 * k_ * t + k_) * a_ for k_, a_ in ((1, .4), (2, .5), (4, .3), (8, .15))) * .012 * (1 - .6 * (R.random(int(END * 9) + 2)[(t * 9).astype(int)] < .10)); quiet = np.interp(t, [0, 25.2, 25.4, 26.2, SONG, 45.3, 46, END], [1, 1, .35, .25, .25, .25, .5, .6]); f.add(np.stack([room + buzz, np.roll(room, 900) + buzz * .8], 1) * quiet[:, None], 0, 1.)
    f.add(hall(clunk(), 3.2, .8), 15.15, .8); e = motor(10.2); e *= np.interp(t_(10.2)[:len(e)], [0, 2.6, 4.6, 9.7, 9.78, 10.2], [.4, 1., .55, .5, 0, 0]); f.add(hall(e, 2.4, .5), 15.6, .50); f.add(hall(clunk() * .7, 3.2, .9), 25.35, .7)      # she looks at you, and it stops
    for at, g, p, w in [(18.6 + .11 * j, .20, .3, .9) for j in range(4)] + [(21.45 + .10 * j, .34, .45, .8) for j in range(4)] + [(23.75 + .10 * j, .44, -.45, .7) for j in range(4)] + [(26.55 + .09 * j, .50, .15, .6) for j in range(4)] + [(27.15 + .08 * j, .72, -.35, .45) for j in range(4)] + [(27.70 + .07 * j, 1.0, -.7, .3) for j in range(4)]: f.add(hall(thimble(R.uniform(.94, 1.06)), 2.2, w), at, g, p)
    f.add(hall(rail(), 1.8, .3), 27.93, 1.0, -.6); f.add(hall(rail(.7), 1.8, .2), 28.02, .8, -.5)
    for at, d, i, g in ((.35, 1.5, 1, .35), (2.1, 1.7, 0, .35), (13.2, 1.2, 1, .4), (14.4, 1.5, 0, .4), (25.45, .45, 1, 1.0), (26.30, .55, 0, .8), (26.95, .45, 1, .9), (27.45, .40, 0, .8)): y_ = breath(d, i); f.add(np.stack([y_, y_ * .9], 1), at, g)
    h = lamp_(4.0); h *= np.interp(t_(4.0), [0, .3, 3.9, 4.0], [0, 1, 1, 0]); f.add(np.stack([h, h * .8], 1), 28.6, .45); mo = moth(3.6); f.add(mo, 28.9, 1.1, -.4); f.add(hall(creak(1.2), 1.0, .15), 30.75, .9, -.2)
    for k_ in range(5): f.add(heart(), 28.75 + .62 * k_, .55)
    for at in (31.60, 31.95, 32.30): f.add(hall(ratchet(), .9, .2)[:int(.36 * SR)], at, .85, .25)
    f.add(np.stack([lamp_(2.2)] * 2, 1) * np.interp(t_(2.2), [0, .3, 2.1, 2.2], [0, 1, 1, 0])[:, None], 45.35, .6); f.add(hall(thimble(.97), 1.6, .3)[:int(.45 * SR)], 47.05, .8, -.4)
    g = f.y[:n].copy(); k = int(.006 * SR); mask = np.ones(n); mask[i0:i0 + L] = 0; mask[i0 - k:i0] = np.linspace(1, 0, k); mask[i0 + L:i0 + L + 2400] = np.linspace(0, 1, 2400); o = (y + g) * mask[:, None]; o = np.clip(o, -.97, .97); print('song %.1f LUFS, before %.1f, after %.1f' % (lv, loud(o[:i0]), loud(o[i0 + L:]) if n - i0 - L > SR else 0)); return np.clip(s + o, -1, 1), W


# ---------- over the picture
ss = lambda a, b, x: (lambda k: k * k * (3 - 2 * k))(min(1, max(0, (x - a) / (b - a))))
CUT = [6.4, 10.6, 13.1, 15.0, 19.4] + [SONG + s - S0 for s in (98.08, 100.50, 103.50, 105.70)]
def lid(t):
    """How far the upper and the lower lid are down."""
    K = [(0, .30, .24), (1.0, .10, .05), (25.9, .10, .05), (26.25, .60, .50), (28.55, .60, .50), (28.95, .375, .33), (30.0, .345, .30), (31.1, .34, .29), (31.6, .17, .10), (SONG, .15, .08), (SONG + .4, .07, .03), (43.7, .07, .03), (44.6, .085, .04), (END, .10, .05)]; a = np.interp(t, [k[0] for k in K], [k[1] for k in K]); b = np.interp(t, [k[0] for k in K], [k[2] for k in K])
    for c in CUT:
        c = math.ceil(c * 30 - 1e-6) / 30; k = 1 - abs((t - c + .016) / (.10 if t < c else .15)); k = min(1, max(0, k) * 1.5)
        if k > 0: a, b = a + (.60 - a) * k, b + (.50 - b) * k
    return a, b


def overlay(W):
    import page as G; from PIL import Image
    def rows(ws, most=19):
        R_, n = [[]], 0
        for w in ws:
            if n + len(w) > most: R_.append([]); n = 0
            R_[-1].append(w); n += len(w) + 1
        return [' '.join(r) for r in R_]
    C_ = []                                                                       # one sentence at a time
    for who, a, b, ws in W:
        cur = []
        for j, (w, q) in enumerate(ws):
            cur.append((w, a + q))
            if w[-1] in '.' or j == len(ws) - 1: C_.append((who, cur)); cur = []
    for l, q in ((["Can't", 'go', 'outside,'], (107.81, 108.05, 108.19)), (['it', 'be', 'freezing.'], (108.67, 108.77, 108.97))): C_.append(('sung', [(w, SONG + s - S0) for w, s in zip(l, q)]))
    st = [c[1][0][1] for c in C_] + [99]
    def draw(im, t):
        a, b = lid(t); im = G.lids(im, a, b, 22) if a > .02 else im
        for i, (who, cur) in enumerate(C_):
            if cur[0][1] - .02 <= t < min(st[i + 1] - .02, cur[-1][1] + (1.5 if who != 'sung' else .75)): k = max(j for j, (_, q) in enumerate(cur) if q - .02 <= t or j == 0); im = G.caption(im, rows([w for w, _ in cur]), k, 215 if who != 'sung' else 190, 74 if who != 'sung' else 86); break
        if SONG + .3 <= t < SONG + S1 - S0: im = G.credit(im, 'fixation / close quarters')
        k = ss(45.35, 45.6, t)
        if k > 0: c = G.cards(im, ['KEEP YOUR', 'EYES SHUT'], ['LOOK', 'AT HER']); im = Image.blend(im, c, k)
        return im
    return draw


def main():
    from PIL import Image; import soundfile as sf
    pieces, out, master = sys.argv[1:4]; y, W = sound(master); a = tempfile.mktemp(suffix='.wav'); sf.write(a, y, SR, subtype='PCM_24')
    if out.endswith('.wav'): os.replace(a, out); return
    sm = float(os.environ.get('NIGHT_SMALL', 1)); w, h = int(1080 * sm) // 2 * 2, int(1920 * sm) // 2 * 2; P = sorted(glob.glob(os.path.join(pieces, 'night_*.mkv'))); draw = overlay(W); i = 0
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (w, h), '-r', '30', '-i', '-', '-i', a, '-vf', ('unsharp=5:5:.6:5:5:0,' if sm == 1 else '') + 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'slow', '-crf', '14' if sm == 1 else '20', '-maxrate', '15M', '-bufsize', '30M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for p in P:
        r = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-vf', 'scale=1080:1920:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        while len(b := r.stdout.read(1080 * 1920 * 3)) == 1080 * 1920 * 3: im = draw(Image.frombytes('RGB', (1080, 1920), b), i / 30); im = im if sm == 1 else im.resize((w, h), Image.LANCZOS); enc.stdin.write(im.tobytes()); i += 1
    enc.stdin.close(); assert enc.wait() == 0; os.remove(a); print(out, i, 'frames of', N)


if __name__ == '__main__': main()
