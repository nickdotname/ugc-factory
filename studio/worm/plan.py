import json, os, re, sys
import numpy as np, soundfile as sf
from scipy.signal import resample_poly, butter, sosfilt
SR, FPS = 48000, 24; SG = '/tmp/lock-c1/studio/songs/fixation/'; H0, H1 = 103.46, 111.62
L = [('a', 'elder', "This is my son.", .10), ('b', 'elder', "There's a worm in his ear.", .35), ('c', 'blue', "It sings.", .40), ('d', 'elder', "What does it sing?", .35), ('e', 'blue', "The same song. Since November.", .40), ('f', 'elder', "Let me hear it.", .45), ('*',), ('g', 'elder', "That's pretty good.", .45), ('h', 'elder', "What's it like in there?", .40), ('i', 'narrator', "Close quarters.", .45), ('j', 'blue', "Dad. You have one too.", .60)]
fake = not os.path.exists('v/takes.json'); TK = {} if fake else {r['f']: r for r in json.load(open('v/takes.json'))}; PK = json.load(open('pick.json')) if os.path.exists('pick.json') else {}
n_ = lambda s: re.sub('[^a-z ]', '', s.lower()).split(); t = 0.; at, S = {}, []
for q in L:
    if q[0] == '*': t += .55; song = t; t += H1 - H0; continue
    k, who, tx, gap = q; t += gap
    if fake: e = .35 + .27 * len(tx.split()); y = np.random.default_rng(1).normal(size=int(e * SR)) * .1
    else:
        c = [r for f, r in TK.items() if f.startswith(who + '-' + k)]; bad = lambda r: sum(a != b for a, b in zip(n_(r['heard']), n_(tx))) + 2 * abs(len(n_(r['heard'])) - len(n_(tx))); c.sort(key=lambda r: (bad(r), r['dur'])); g = [r for r in c if bad(r) == bad(c[0])]; r = TK[PK[k]] if k in PK else g[len(g) // 2]; print(k, r['f'], r['dur'], r['heard'], bad(r)); y, sr = sf.read('v/%s.flac' % r['f'], dtype='float32'); y = resample_poly(y, SR, sr).astype('f4'); w = r['raw']; a = max(0, w[0][1] - .06); y = y[int(a * SR):int((w[-1][2] + .25) * SR)]
        if who == 'narrator': i = np.arange(0, len(y) - 1, 1.42); y = np.interp(i, np.arange(len(y)), y)       # the worm is small
        if who == 'elder': i = np.arange(0, len(y) - 1, .90); y = np.interp(i, np.arange(len(y)), y)
        e = len(y) / SR
    y = y * (.13 / np.sqrt(np.mean(np.sort(np.abs(y))[len(y) // 2:] ** 2))); m = int(.02 * SR); y[-m:] *= np.linspace(1, 0, m); at[k] = [t, t + e]; S.append((y, t, who)); t += e
END = t + .55; n = int(END * SR); v = np.zeros(n); T = np.arange(n) / SR
for y, a, who in S: i = int(a * SR); y = y[:n - i]; v[i:i + len(y)] += y
rd = lambda p, a, b: (lambda x, sr: resample_poly(np.repeat(x, 2, 1)[int(a * sr):int(b * sr)] if x.shape[1] == 1 else x[int(a * sr):int(b * sr)], SR, sr, axis=0))(*sf.read(SG + p, dtype='float32', always_2d=True))
y = np.zeros((n, 2)); r = np.random.default_rng(3); bp = lambda x, a, b: sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x)
def wreck(x):          # a tenth copy played through a broken toy phone: wobble, crushed, garbled twice, clipped, tin-can ring, little stutters
    import subprocess
    q = np.random.default_rng(8); u = np.arange(len(x)) / SR; w = .0032 * np.sin(2 * np.pi * 5.3 * u) + .0011 * np.sin(2 * np.pi * 13.7 * u + 1); x = np.interp(u - w, u, x)
    x = bp(x, 420, 2500); x = np.tanh(x * 14) * .5; h = SR // 5200; x = np.repeat(x[::h], h)[:len(x)]; x = np.round(x * 7) / 7
    x = x * (.62 + .38 * np.sin(2 * np.pi * 73 * u))
    for _ in range(2):
        c = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-ar', '8000', '-c:a', 'libmp3lame', '-b:a', '8k', '-f', 'mp3', '-'], input=x.astype('f4').tobytes(), capture_output=True, check=True).stdout
        d = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-f', 'mp3', '-i', '-', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-'], input=c, capture_output=True, check=True).stdout, 'f4').astype('f8'); L_ = np.correlate(np.abs(d[::48]), np.abs(x[::48]), 'full'); lag = max(0, int(np.argmax(L_) - len(x[::48]) + 1) * 48); d = d[lag:lag + len(x)]; x = np.pad(d, (0, len(x) - len(d)))
    for ms, g in ((9, .5), (17, .4), (31, .3)): k = int(ms * SR / 1000); x[k:] += g * x[:-k]
    for a, e in at.values():
        p = a + .25
        while p < e - .15:
            i, k = int(p * SR), int(.045 * SR); x[i + k:i + 2 * k] = x[i:i + k]; p += q.uniform(.35, .7)
    x = np.clip(bp(x, 380, 3000) * 3, -.42, .42); gate = np.zeros(len(x))
    for a, e in at.values(): gate[int((a - .03) * SR):int((e + .10) * SR)] = 1
    f = int(.012 * SR); gate = np.convolve(gate, np.ones(f) / f, 'same'); hiss = bp(q.normal(size=len(x)), 1200, 3400) * .035
    x = (x + hiss) * gate; ref = np.abs(x[gate > .5]); x *= .13 / np.sqrt(np.mean(np.sort(ref)[len(ref) // 2:] ** 2)); return x
# before: the song, very small, out of his ear
pre = rd('master.ogg', H0 - song + at['b'][1], H0); k = int(at['b'][1] * SR); tiny = np.stack([bp(pre[:, c], 900, 3600) for c in (0, 1)], 1); ln = min(len(tiny), int(song * SR) - k); g = np.interp(np.arange(ln) / SR + at['b'][1], [at['b'][1], at['b'][1] + .1, at['f'][0], song - .02, song], [0, .13, .16, .40, .42])[:, None]; y[k:k + ln] += tiny[:ln] * g
m = rd('master.ogg', H0, H1 + .05); i = int(song * SR); f = 120; m[:f] *= np.linspace(0, 1, f)[:, None]; m[-f:] *= np.linspace(1, 0, f)[:, None]; y[i:i + len(m)] += m[:n - i]
a0 = song + H1 - H0; post = rd('master.ogg', H1, H1 + END - a0 + .1); tn = np.stack([bp(post[:, c], 900, 3600) for c in (0, 1)], 1); i = int(a0 * SR); ln = min(len(tn), n - i); u = np.arange(ln) / SR + a0; g = np.interp(u, [a0, at['j'][0], END - .5, END], [.10, .10, .34, .34])[:, None]; y[i:i + ln] += tn[:ln] * g
bird = np.zeros(n)          # a pleasant park
for _ in range(26): a = r.uniform(0, END); u = np.arange(int(.11 * SR)) / SR; f0 = r.uniform(2600, 4200); b = np.sin(2 * np.pi * (f0 * u + 2600 * u * u * r.choice([-1, 1]))) * np.sin(np.pi * u / .11); i = int(a * SR); b = b[:n - i]; bird[i:i + len(b)] += b * .016
bird[(T > song) & (T < a0)] = 0; y += (bird + bp(r.normal(size=n), 200, 900) * .006 * ((T < song) | (T > a0)))[:, None]; y += (wreck(v) * 1.35)[:, None]; pk = np.abs(y); y = np.where(pk > .85, np.sign(y) * (.85 + .13 * np.tanh((pk - .85) / .13)), y); sf.write('/dev/shm/s.wav', y, SR)
vo = rd('stems/Vocals.ogg', H0, H1).mean(1); N = int(END * FPS) + 2; en = lambda x, a: [float(np.sqrt(np.mean(x[max(0, int(((q - .4) / FPS - a) * SR)):max(1, int(((q + 1.1) / FPS - a) * SR))] ** 2) + 1e-12)) if (q / FPS - a) >= 0 and (q / FPS - a) * SR < len(x) else 0. for q in range(N)]
J = np.clip(np.array(en(v, 0)) / .18, 0, 1.05) ** .8; J[J < .16] = 0; G = np.array(en(vo, song)); G = np.clip(G / np.percentile(G[G > 0], 90), 0, 1.1) ** .8; dr = rd('stems/Drums.ogg', H0, H1).mean(1); D = np.array(en(dr, song)); D = np.clip(D / max(D.max(), 1e-6) * 1.4, 0, 1)
bt = [song + b - H0 for b in json.load(open(SG + 'song.json'))['beat_times'] if H0 - .1 < b < H1]; json.dump(dict(at=at, song=song, back=a0, end=END, jaw=J.round(3).tolist(), sing=G.round(3).tolist(), drum=D.round(3).tolist(), beats=bt, shift=song - H0), open('/dev/shm/t.json', 'w')); print('song %.2f back %.2f end %.2f frames %d' % (song, a0, END, END * FPS))
