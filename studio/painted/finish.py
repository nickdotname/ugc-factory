#!/usr/bin/env python3
"""Frames -> film: the subtitles and the credit over the paint, the voices, the room, the foley and the song.
    finish.py FRAMES_DIR OUT.mp4 [--sound ONLY.wav]"""
import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, soundfile as sf
import timeline as T
SIZE, PRESET = 93.2e6, os.environ.get('PAINTED_PRESET', 'veryslow'); SR, FPS = 48000, 30; W, H = 1080, 1920
FONT = os.path.join(HERE, '..', '..', 'fonts'); SUBS = {'r1@5': ["Yeah.", "That's just him."], 'r3@5': ["No.", "You were."], 'g2@6': ["Right there.", "In the air."], 's4@6': ["Okay. Stop.", "That one was me."], 'q1@7': ["Hey.", "Who are you talking to?"], 'g1@4': ["Finally.", "I've been here since nine."], 'c5@4': ["Be nice.", "You're her next."], 'c7@4': ["Not yet.", "You'll see how tired he was."], 'm3': ["Nobody invents it.", "Things that connect, connect."], 'm4': ["First, cells.", "Then roots.", "Then cities.", "Then the thing in your hand."], 'g6': ["I send emails.", "About the other emails."], 'm8': ["The roots never asked me that.", "You're the part that asks."], 'b3': ["Ah.", "Consulting."], 'b5': ["Married!", "Nice."], 'b6': ["Good for you.", "I never could."], 'b7': ["There he is.", "Recognize him?"], 'c9': ["That's you.", "The one who kept drawing."], 'c5': ["Nobody does.", "They come in about the umbrella."], 'g4': ["Wait.", "That's my grandpa."], 'g5': ["I can't carry all this.", "I took the bus."], 'c10': ["No.", "He thinks you went to get a pencil."], 'g1': ["Hi.", "I lost an umbrella."]}


def bed(n):
    """The sound of the place: a low room, the lamps' hum, drawers far away."""
    r = np.random.default_rng(2); from scipy.signal import butter, sosfilt
    x = r.normal(size=(n, 2)).astype('f4'); lo = sosfilt(butter(2, [60, 420], 'band', fs=SR, output='sos'), x, axis=0); t = np.arange(n) / SR; hum = .4 * np.sin(2 * np.pi * 120 * t) + .25 * np.sin(2 * np.pi * 240 * t + .3 * np.sin(1.1 * t)); return .010 * lo / lo.std() * (1 + .25 * np.sin(.7 * t))[:, None] + .0016 * hum[:, None]
def noise(d, lo, hi, dec, seed=0, att=.002):
    from scipy.signal import butter, sosfilt
    n = int(d * SR); x = np.random.default_rng(seed).normal(size=n); x = sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x); t = np.arange(n) / SR; x = x / (np.abs(x).max() + 1e-9) * np.exp(-t / dec) * np.minimum(1, t / att); return x
def ding():
    t = np.arange(int(1.6 * SR)) / SR; return sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((2093, .5, .5), (4310, .35, .28), (5630, .2, .2), (7900, .12, .1))) * np.minimum(1, t / .001)
def thud(seed, f=110): t = np.arange(int(.3 * SR)) / SR; return .8 * np.sin(2 * np.pi * f * t * (1 - .5 * t)) * np.exp(-t / .05) + .5 * np.pad(noise(.12, 300, 2600, .025, seed), (0, len(t) - int(.12 * SR)))
def slide(d, seed): x = noise(d, 220, 1500, 9, seed, .08); t = np.linspace(0, 1, len(x)); return x * np.sin(np.pi * t) ** .6 * (1 + .5 * np.sin(2 * np.pi * 23 * t * d))
def step(seed): return .6 * noise(.10, 120, 900, .022, seed) + .3 * noise(.10, 1500, 4000, .01, seed + 1)


def hall_verb(x, wet=.16, d=1.1, seed=4):
    from scipy.signal import fftconvolve, butter, sosfilt
    n = int(d * SR); t = np.arange(n) / SR; r = np.random.default_rng(seed).normal(size=(n, 2)) * np.exp(-t / (d / 5))[:, None]; r = sosfilt(butter(1, [200, 4200], 'band', fs=SR, output='sos'), r, axis=0); r /= np.sqrt((r ** 2).sum(0)); m = x.mean(1) if x.ndim == 2 else x; w = np.stack([fftconvolve(m, r[:, c])[:len(m)] for c in (0, 1)], 1); return (x if x.ndim == 2 else x[:, None]) + wet * w


def foley(put):
    L = T.T; put(ding(), .06, .10, -.05); r = np.random.default_rng(1)
    for k in range(11): put(thud(20 + k, 95 + 7 * (k % 4)), L['c2'][0] - .10 + .05 + .045 * k + .22, .16 * r.uniform(.6, 1.1), .1)
    put(slide(.75, 5), L['c3'][0] + .1, .13, .1); put(thud(7, 130), L['c3'][0] + .85, .16)
    a = L['c5'][1] + .2; k = 0                                                            # their steps down the hall, and the clerk gliding
    w = np.pi / 5.4; t = a + .1
    while t < L['l1'][0] + .85: put(step(40 + k), t, .13, -.2); t += w; k += 1
    put(slide(1.5, 9), a, .05, .3)
    for q in range(5): put(thud(60 + q, 170), L['l1'][0] + .15 + .33 * q, .05, .4)     # the drawer that cannot keep it in
    put(slide(.9, 12), T.DROP - 1.0, .14, .2); put(thud(13, 90), T.DROP - .12, .10)


def snip(seed): x = np.zeros(int(.16 * SR)); a = noise(.05, 2600, 9000, .010, seed); b = noise(.04, 3500, 11000, .006, seed + 1); x[:len(a)] += .7 * a; i = int(.075 * SR); x[i:i + len(b)] += b; return x
def foley2(put):
    """Scissors that never stop, until they do; a chair; a radio nobody listens to is left out."""
    L = T.T; r = np.random.default_rng(3); t, k, stop = .1, 0, L['b6'][1] + .15; talk = [L[i] for i, w, _g, _x in T.LINES if w != 'barber']
    while t < stop:
        if not any(a - .05 < t < b for a, b in talk): put(snip(100 + k), t, .10 * r.uniform(.6, 1.1), .35)
        t += r.choice([.20, .24, .28, .62]); k += 1
    put(slide(1.0, 5), L['b7'][0] - .22, .12, 0.); put(thud(7, 85), L['b7'][0] + .80, .16); put(step(3), L['b9'][0] + .2, .08, .3); put(slide(.7, 12), T.DROP - .75, .10, .2)

def foley3(put):
    """A forest that is paying attention: an owl that thinks better of it, wings of paper, something waking under the floor."""
    L = T.T; r = np.random.default_rng(5); tt = np.arange(int(.5 * SR)) / SR; hoot = np.sin(2 * np.pi * (330 * tt - 40 * tt ** 2)) * np.sin(np.pi * tt / .5) ** 2; put(hoot, .15, .05, -.6); put(hoot, L['g3'][0] - .8, .04, -.5); pop = np.sin(2 * np.pi * (500 * tt + 900 * tt ** 2)) * np.exp(-tt / .05); put(pop, L['m2'][1] + .45, .12, .1)
    for i, k in enumerate((1, 3, 5, 7)): w = T.R['m4']['words'][k][1] if 'm4' in T.R else i; put(thud(30 + i, 70 + 14 * i), L['m4'][0] + w - .15, .10)
    put(slide(1.6, 21), L['g4'][0] - .2, .07, .4)
    for i in range(26): put(noise(.05, 1200, 5000, .014, 200 + i, .006), L['g6'][0] + .5 + i * .16 + r.uniform(-.04, .04), .05 * r.uniform(.5, 1.2), r.uniform(-.7, .7))
    d = 1.3; t = np.arange(int(d * SR)) / SR; put(np.sin(2 * np.pi * (45 * t + 22 * t ** 2)) * (t / d) ** 2, T.DROP - d - .02, .16)

def foley4(put):
    """An office: a number called, a stamp, paper, the light that hums; everybody turning at once."""
    L = T.T; t = np.arange(int(.5 * SR)) / SR; bell = lambda f: np.sin(2 * np.pi * f * t) * np.exp(-t / .16) * np.minimum(1, t / .003); put(bell(784), .05, .10); put(bell(622), .28, .09); put(thud(3, 120), L['c2'][0] - .30, .12, .2); put(thud(4, 120), L['c4'][0] - .30, .10, .2); put(slide(.9, 7), L['c3'][1] + .05, .16, .1)
    for i in range(12): put(noise(.05, 1500, 6000, .012, 300 + i, .004), L['c3'][1] + .3 + .07 * i, .05, .1)
    put(slide(.45, 11), L['c5'][1] + .35, .07, .2); [put(step(70 + i), L['c5'][1] + .55 + .025 * i, .06, -.6 + .11 * i) for i in range(12)]; put(noise(.12, 2000, 9000, .03, 9), T.DROP - .14, .18); put(noise(.9, 3000, 8000, .5, 10, .7) * .5, T.DROP - 1.1, .06)


def swell(d, f0, f1): t = np.arange(int(d * SR)) / SR; return (np.sin(2 * np.pi * (f0 * t + (f1 - f0) * t * t / 2 / d)) + .5 * np.sin(2 * np.pi * 1.5 * (f0 * t + (f1 - f0) * t * t / 2 / d))) * (t / d) ** 2 * np.minimum(1, (d - t) / .02)
def tick(seed): return noise(.03, 1800, 5200, .005, seed)
def foley5(put):
    """A bedroom at night: a clock that is a little too slow, one step nearer, the brim of a hat."""
    L = T.T; t, k = .2, 0
    while t < L['g4'][1]: put(tick(10 + k % 2), t, .05, .4); t += 1.07; k += 1
    put(step(5), L['r2'][1] + .30, .12, .3); put(step(6), L['r2'][1] + .72, .14, .2); put(thud(8, 62), L['r3'][1] + .5, .12); put(slide(1.4, 9), L['r4'][1] + .4, .10, .1); put(swell(2.0, 38, 74), T.DROP - 2.02, .16)
def foley6(put):
    """Wool: a tick of a stitch for every row that goes, quicker and quicker."""
    L = T.T
    def run(a, b, q, g):
        t, k = a, 0
        while t < b: put(noise(.035, 900, 4200, .010, 400 + k, .003), t, g, -.3 + .6 * ((k % 12) / 12)); t += q; k += 1
    run(L['g3'][1] + .1, L['s3'][0] - .2, .085, .10); run(L['g4'][0], L['s4'][0], .065, .10); run(L['s4'][1] + .1, L['g5'][0] - .9, .05, .11); put(slide(.7, 5), L['g3'][1] + .1, .06); put(thud(4, 80), L['g5'][0] - .85, .14); put(noise(.05, 700, 3000, .02, 9), L['g5'][0] - .8, .12); put(swell(1.4, 50, 160), T.DROP - 1.42, .14)
def foley7(put):
    """A kitchen: the fridge, cups, keys in the door, a chair with nobody in it, a tail."""
    L = T.T; tt = np.arange(int(T.DROP * SR)) / SR; put((np.sin(2 * np.pi * 60 * tt) + .4 * np.sin(2 * np.pi * 180 * tt)) * .5, 0, .012, -.5); clink = lambda f: sum(a * np.sin(2 * np.pi * f * m * tt[:SR // 4]) * np.exp(-tt[:SR // 4] / d) for m, a, d in ((1, .6, .05), (2.71, .4, .03), (5.1, .2, .02))); put(clink(1900), .25, .07, -.2); a = L['p2'][1]
    for i in range(5): put(clink(3100 + 370 * (i % 3)), a + .20 + .085 * i, .035, .5)
    put(thud(5, 100), a + .75, .14, .5); [put(step(30 + i), a + 1.0 + .34 * i, .12, .4) for i in range(3)]; put(slide(.35, 6), L['q2'][1] + .3, .06, .3); [put(thud(50 + i, 150), L['q3'][1] + .55 + .19 * i, .06, .4) for i in range(6)]; put(swell(1.3, 44, 88), T.DROP - 1.32, .15)


def mix_():
    n = round(T.N / FPS * SR); di = round(T.DROP * SR); dry = np.zeros((n, 2)); fx = np.zeros((n, 2))
    def put(b, x, t, g=1., pan=0.):
        i = int(t * SR); x = x[:max(0, n - i)]; b[i:i + len(x), 0] += x * g * np.sqrt((1 - pan) / 2) * 1.414; b[i:i + len(x), 1] += x * g * np.sqrt((1 + pan) / 2) * 1.414
    for i, who, _g, _x in T.LINES:
        y, sr = sf.read(os.path.join(HERE, T.READS, i + '.flac')); assert sr == SR; put(dry, y, T.T[i][0], {'laugh': .55, 'voice': .6}.get(who, 1.), {'guy': -.12, 'clerk': .12, 'laugh': .3, 'sam': -.12, 'old': .12, 'man': -.12, 'gran': .12, 'mom': .12, 'dad': .12, 'kid': .12, 'barber': .28, 'me': 0., 'mate': .14, 'sis': .14, 'pal': .14, 'pal2': .24, 'voice': .5}[who])
    {'1': foley, '2': foley2, '3': foley3, '4': foley4, '5': foley5, '6': foley6, '7': foley7}[T.EP](lambda x, t, g=1., pan=0.: put(fx, x, t, g, pan)); L = T.T
    y = hall_verb(dry, .13 if T.EP == '1' else .07) + hall_verb(fx, .35) + bed(n); lvl = 1.55; y *= lvl; y[di:] *= 0; m = int(.012 * SR); y[di - m:di] *= np.linspace(1, 0, m)[:, None]; y = np.tanh(y * .9) / .9
    s, sr = sf.read(os.path.join(HERE, '..', 'songs', T.SONG, 'master.ogg'), always_2d=True); from scipy.signal import resample_poly; from math import gcd; g = gcd(SR, sr); s = resample_poly(s[int(T.S_IN * sr) - sr // 10:int((T.S_END + 1) * sr)], SR // g, sr // g, axis=0)[SR // 10:]; s = s[:n - di]; m = int(.004 * SR); s[:m] *= np.linspace(0, 1, m)[:, None]; m = int(.10 * SR); s[-m:] *= np.linspace(1, 0, m)[:, None]; pk = np.abs(s).max(); y[di:di + len(s)] += s * min(1, .97 / pk); return y


def titles():
    """[(from, to, picture)] laid over the paint."""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    f = lambda name, s: ImageFont.truetype(os.path.join(FONT, name), s); out = []
    def card(lines, font, y, fill=(255, 255, 255), a=255, gap=1.22):
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sh = Image.new('L', (W, H), 0); d, e = ImageDraw.Draw(im), ImageDraw.Draw(sh)
        for i, l in enumerate(lines): x = (W - d.textlength(l, font=font)) / 2; yy = y + i * font.size * gap; e.text((x, yy + 2), l, font=font, fill=255, stroke_width=5); d.text((x, yy), l, font=font, fill=fill + (a,), stroke_width=0)
        sh = sh.filter(ImageFilter.GaussianBlur(5)).point(lambda v: min(200, int(v * 1.1))); b = Image.new('RGBA', (W, H), (8, 4, 24, 0)); b.putalpha(sh); return np.asarray(Image.alpha_composite(b, im)).astype('f4')
    def wrap(s, font, mw=760):
        d = ImageDraw.Draw(Image.new('L', (8, 8))); L = [[]]
        for w in s.split(): L[-1].append(w); (len(L[-1]) > 1 and d.textlength(' '.join(L[-1]), font=font) > mw) and (L[-1].pop(), L.append([w]))
        L = [' '.join(q) for q in L]
        if len(L) == 2: w = s.split(); k = min(range(1, len(w)), key=lambda k: abs(d.textlength(' '.join(w[:k]), font=font) - d.textlength(' '.join(w[k:]), font=font))); L = [' '.join(w[:k]), ' '.join(w[k:])]      # no word alone on the second row
        return L
    q = f('Inter-Bold.otf', 74); out.append((0, 2.55, card({'1': ['what if everything', 'you ever lost', 'is in one place?'], '2': ['tripping at the barber.', 'my reflection', 'has questions.'], '3': ['what if AI', 'was never invented?'], '4': ['what if everyone', 'you meet is you,', 'later?'], '5': ['who is the man', 'in the doorway?'], '6': ['there was a thread', 'hanging in the air.', 'I pulled it.'], '7': ['my friend walked in', 'while I was', 'talking to him.']}[T.EP], q, 300, gap=1.14)))
    for i, who, _g, text in T.LINES:
        if who == 'laugh': continue
        fo = f('Inter-SemiBoldItalic.otf' if who in ('clerk', 'me', 'old') or (T.EP in '4567' and who != 'man') else 'Inter-SemiBold.otf', 50); a, b = T.T[i]; ws = T.R[i]['words']; parts = SUBS.get('%s@%s' % (i, T.EP), SUBS[i] if i in SUBS and ' '.join(SUBS[i]) == text else [text]); k = 0; st = []
        for p in parts: st.append(a + ws[k][1]); k += len(p.split())
        for j, p in enumerate(parts): out.append((max(0, st[j] - .06), st[j + 1] - .06 if j + 1 < len(parts) else b + .22, card(wrap(p, fo), fo, ({'c5': 1500, 'c8': 1500, 'c10': 1376} if T.EP == '1' else {'m8': 1320} if T.EP == '3' else {}).get(i, 1392))))
    out.append((T.DROP + (2.5 if T.EP == '4' else .3), T.END - .15, card(['\u266a %s \u00b7 Close Quarters' % {'1': 'Prologue: Before', '2': "Won't Be the Same Again", '3': 'Myth of Sisyphus', '4': 'Suspended', '5': 'Passage (Waiting)', '6': 'Suspended', '7': 'Talk'}[T.EP]], f('LiberationSans-Regular.ttf', 40), 1478, (255, 246, 226)))); return out


def main(a):
    d, out = a[0], a[1]; wav = tempfile.mktemp(suffix='.wav'); sf.write(wav, mix_(), SR)
    if '--sound' in a: os.replace(wav, a[a.index('--sound') + 1]); return
    import cv2; F = sorted(int(f[:5]) for f in os.listdir(d) if f[:5].isdigit()); a0 = F[0]; assert F == list(range(a0, F[-1] + 1)), 'frames missing: %s' % sorted(set(range(a0, F[-1] + 1)) - set(F))[:20]; t = titles(); th = []; dur = len(F) / FPS
    # Twice, slowly, at the rate that fills SIZE: the posting route takes 100 MB at most and encodes anything bigger again
    kb = int(min(24000, SIZE * 8 / dur / 1000 - 256)); log = tempfile.mktemp(); col = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709']; print('%.1f s at %d kbit' % (dur, kb), flush=True)
    for n in (1, 2):
        cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-'] + (['-ss', '%.4f' % (a0 / FPS), '-i', wav, '-t', '%.4f' % dur, '-map', '0:v', '-map', '1:a'] if n == 2 else []) + ['-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', PRESET, '-b:v', '%dk' % kb, '-maxrate', '%dk' % min(25000, kb * 1.6), '-bufsize', '%dk' % (2 * kb), '-pass', str(n), '-passlogfile', log, '-pix_fmt', 'yuv420p'] + col + (['-an', '-f', 'null', os.devnull] if n == 1 else ['-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', out]); ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for f in F:
            im = cv2.imread(os.path.join(d, '%05d.jpg' % f)).astype('f4'); s = f / FPS
            for u, v, c in t:
                if u <= s < v: k = min(1, (v - s) / .12) * (min(1, (s - u) / .08 + .35) if u > 0 else 1); al = c[..., 3:] / 255 * k; im = im * (1 - al) + c[..., 2::-1] * al
            im = (im + .5).clip(0, 255).astype('u1'); ff.stdin.write(im.tobytes())
            if n == 2 and (f - a0) % max(1, len(F) // 40) == 0: th.append(cv2.resize(im, (270, 480), interpolation=cv2.INTER_AREA))
        ff.stdin.close(); assert ff.wait() == 0
    th += [th[0] * 0] * (-len(th) % 10); cv2.imwrite(out[:-4] + '_sheet.jpg', np.vstack([np.hstack(th[i:i + 10]) for i in range(0, len(th), 10)]), [1, 90])


if __name__ == '__main__': main(sys.argv[1:])
