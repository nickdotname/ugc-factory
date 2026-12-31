import json, re
import numpy as np, soundfile as sf
from scipy.signal import resample_poly, butter, sosfilt
SR, FPS = 48000, 24; SG = '/tmp/lock-c1/studio/songs/notta-problem/'; B0 = 64.83
TX = dict(a="In this town, nobody has ever noticed the bass player.", b="The drummer gets fan mail. The singer has a street named after her. The bass player has been locked in the club twice. Once for a weekend.", c="So one night, in the middle of a song, he stopped.", d="The song fell over. Then the lights went. Then the second floor. A man at the bar forgot how to nod.", e="So he played one note.", f="The whole town was saved. They gave a standing ovation. To the drummer.")
TK = {r['f']: r for r in json.load(open('v/takes.json'))}; PK = dict(a='narrator-a0', b='narrator-b2', c='narrator-c2', d='narrator-d2', e='narrator-e3', f='narrator-f2'); bt = np.array(json.load(open(SG + 'song.json'))['beat_times']); dn = [b for b in bt if b >= B0 - .02]; BAR = dn[4] - dn[0]
W, S, at = [], [], {}
def put_(k, t):
    r = TK[PK[k]]; y, sr = sf.read('v/%s.flac' % PK[k], dtype='float32'); y = resample_poly(y, SR, sr).astype('f4'); raw = r['raw']; e = min(len(y) / SR, raw[-1][2] + .22); y = y[:int(e * SR)]; m = int(.03 * SR); y[-m:] *= np.linspace(1, 0, m); tx = TX[k].split(); assert len(tx) == len(raw), (k, len(tx), len(raw)); W.extend((k, a, t + q[1], t + q[2]) for a, q in zip(tx, raw)); y *= .12 / np.sqrt(np.mean(np.sort(np.abs(y))[len(y) // 2:] ** 2)); S.append((y, t)); at[k] = (t, t + e); return t + e
t = put_('a', .12); t = put_('b', t + .25); t = put_('c', t + .35); stop = [a for k, q, a, b in W if k == 'c'][-1] + .12; t = put_('d', t + .55); t = put_('e', t + .75); note = t + .30; full = note + BAR; tf = put_('f', full + 2 * BAR + .05); END = tf + .15 + 2 * BAR; n = int(END * SR); v = np.zeros(n)
for y, a in S: i = int(a * SR); v[i:i + len(y)] += y[:n - i]
def rd(p, a, b): x, sr = sf.read(SG + p, dtype='float32', always_2d=True); x = np.repeat(x, 2, 1) if x.shape[1] == 1 else x; return resample_poly(x[max(0, int(a * sr)):int(b * sr)], SR, sr, axis=0)
off = B0 - note; L = lambda p: rd(p, off, off + END + .3); bs, dr, ot = L('stems/Bass.ogg'), L('stems/Drums.ogg'), L('stems/Other.ogg'); ms = L('master.ogg'); T = np.arange(n) / SR; fit = lambda x: x[:n]; bs, dr, ot, ms = map(fit, (bs, dr, ot, ms)); y = np.zeros((n, 2)); w = lambda a, b, f=.006: (np.clip((T - a) / f, 0, 1) * np.clip((b - T) / f, 0, 1))[:, None]
y += (bs + dr + ot) * .34 * w(0, stop, .01)
fall = [a for k, q, a, b in W if k == 'd' and q == 'fell'][0]; i0, i1 = int(stop * SR), int(fall * SR); y += (dr + ot) * .34 * w(stop, fall, .01)          # the band without him: thin
q = (dr + ot)[i1:i1 + int(1.4 * SR)]; u = np.arange(int(1.1 * SR)) / SR; ph = (u - .42 * u ** 2) * SR; sl = np.stack([np.interp(ph, np.arange(len(q)), q[:, c]) for c in (0, 1)], 1) * np.clip((1.1 - u) / .5, 0, 1)[:, None]; y[i1:i1 + len(sl)] += sl * .5
y += bs * 1.25 * w(note, full, .004)
y += ms * w(full, at['f'][0] - .02, .004); y += (bs + dr + ot) * .42 * w(at['f'][0] - .02, tf + .12, .01); y += ms * w(tf + .12, END - .02, .03)
r = np.random.default_rng(1); tt = lambda d: np.arange(int(d * SR)) / SR; bp = lambda x, a, b: sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x)
def put(x, t, g): i = int(t * SR); x = x[:n - i]; y[i:i + len(x)] += (x * g)[:, None]
word = lambda k, s: [a for kk, q, a, b in W if kk == k and s in q.lower()][0]
for i in range(9): u = tt(.35); f = r.uniform(260, 900); put((np.sin(2 * np.pi * f * u) + .5 * np.sin(2 * np.pi * f * 2.76 * u)) * np.exp(-u / .05), word('d', 'over') + .10 + .07 * i + r.uniform(0, .03), .05)
u = tt(.12); put(bp(r.normal(size=len(u)), 900, 6000) * np.exp(-u / .008), word('d', 'went') - .02, .4); u = tt(1.1); put(bp(r.normal(size=len(u)), 60, 700) * np.exp(-u / .22) * 2.2 + np.sin(2 * np.pi * 45 * u) * np.exp(-u / .2), word('d', 'floor') + .05, .35)
cl = np.zeros(int(3.6 * SR)); 
for i in range(520): a = r.integers(0, len(cl) - 2000); u = np.arange(1200) / SR; cl[a:a + 1200] += r.normal(size=1200) * np.exp(-u / .004) * r.uniform(.2, 1)
cl = bp(cl, 700, 5200) * np.clip(np.arange(len(cl)) / SR / .5, 0, 1) * np.clip((3.6 - np.arange(len(cl)) / SR) / 1., 0, 1); put(cl, word('f', 'standing'), .055)
y = y + (v * 1.5)[:, None]; pk = np.abs(y).max(); y = np.where(np.abs(y) > .8, np.sign(y) * (.8 + .19 * np.tanh((np.abs(y) - .8) / .19)), y); z = int(.2 * SR); y[-z:] *= np.linspace(1, 0, z)[:, None]; sf.write('s.wav', y, SR)
beats = [round(float(b - off), 3) for b in bt if 0 <= b - off < END]; N = int(END * FPS) + 1; en = lambda x: [round(float(np.sqrt(np.mean(x[int(f * SR / FPS):int((f + 1) * SR / FPS)] ** 2) + 1e-12)), 4) for f in range(N)]
sg = fit(L('stems/Vocals.ogg')); json.dump(dict(W=W, at=at, stop=stop, fall=fall, note=note, full=full, tf=tf, end=END, beats=beats, bass=en(bs), drums=en(dr), sing=en(sg)), open('times.json', 'w')); print('stop %.2f note %.2f full %.2f f %s end %.2f frames %d peak %.2f' % (stop, note, full, at['f'], END, END * FPS, pk), {k: [round(x, 2) for x in q] for k, q in at.items()})
