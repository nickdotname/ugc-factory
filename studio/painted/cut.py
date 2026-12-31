#!/usr/bin/env python3
"""From the readings (read.py, every take) to the script's lines: the chosen take of each, cut on its words, evened out, with what the mouth does.
    cut.py READ_DIR          writes reads/script.json and reads/<line>.flac"""
import json, os, re, subprocess, sys, tempfile
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
CLERK, GUY, OLD = 'flat', 'guy_dry', 'elder'
# line: (take, first word, last word + 1)
PICK = {'g1': (GUY + '-a1', 0, 5), 'g2': (GUY + '-a1', 5, 10), 'c1': (CLERK + '-a3', 0, 3), 'c2': (CLERK + '-a3', 3, 8), 'c3': (CLERK + '-b1', 0, 3), 'c4': (CLERK + '-b1', 3, 8), 'g3': (GUY + '-b2', 0, 6), 'c5': (CLERK + '-c2', 0, 8), 'g4': (GUY + '-b2', 6, 10),
        'c7': (CLERK + '-d2', 0, 5), 'g5': (GUY + '-c1', 0, 9), 'g6': (GUY + '-c1', 9, 15), 'c8': (CLERK + '-d2', 5, 9), 'g7': (GUY + '-d4', 0, 3), 'c9': (CLERK + '-e2', 0, 7), 'g8': (GUY + '-d4', 3, 8), 'c10': (CLERK + '-f4', 0, 9)}
SR = 48000; EP = os.environ.get('PAINTED_EP', '1'); OUT = os.path.join(HERE, 'reads' if EP == '1' else 'reads' + EP); TUNE = {GUY: (.8, 1.0), CLERK: (-3.2, 1.08), 'guy_soft': (2.0, 1.0), 'calm': (-2.0, 1.05), 'suit': (.0, 1.0), 'blue': (-1.5, 1.0), 'deep': (-1.2, 1.04), 'kid': (-1.0, 1.0)}          # semitones (the whole throat: a bigger animal), and how much slower it talks

if EP == '2':
    M, G, B = 'calm', 'guy_soft', 'suit'
    PICK = {'b1': (B + '-a5', 0, 6), 'b2': (B + '-a5', 6, 10), 'g1': (G + '-a3', 0, 6), 'g2': (G + '-a3', 6, 10), 'r1': (M + '-a1', 0, 5), 'r2': (M + '-a1', 5, 8), 'b3': (B + '-b0', 0, 2), 'b4': (B + '-b0', 2, 6), 'r3': (M + '-b2', 0, 6), 'g3': (G + '-b0', 0, 5), 'b5': (B + '-c1', 0, 2), 'r4': (M + '-c3', 0, 4), 'g4': (G + '-c3', 0, 2), 'b6': (B + '-d3', 0, 6), 'b7': (B + '-e3', 0, 5), 'g5': (G + '-d0', 0, 6), 'b8': (B + '-f1', 0, 4), 'b9': (B + '-f1', 4, 9), 'r5': (M + '-d3', 0, 3)}
if EP == '3':
    O, G = 'deep', 'kid'
    PICK = {'g1': (G + '-a1', 0, 6), 'g2': (G + '-a1', 6, 10), 'm1': (O + '-a4', 0, 10), 'm2': (O + '-a4', 10, 12), 'g3': (G + '-b3', 0, 4), 'g4': (G + '-b3', 4, 11), 'm3': (O + '-b0', 0, 7), 'm4': (O + '-c2', 0, 12), 'g5': (G + '-c3', 0, 7), 'm5': (O + '-d2', 0, 8), 'm6': (O + '-d2', 8, 12), 'g6': (G + '-d2', 0, 7), 'm7': (O + '-e0', 0, 4), 'g7': (G + '-e1', 0, 5), 'm8': (O + '-f0', 0, 11), 'm9': (O + '-g0', 0, 2)}
if EP == '4':
    G, B, W_, K, F_ = 'blue', 'suit', 'woman', 'kid', 'elder'
    PICK = {'c1': (W_ + '-c0', 0, 2), 'g1': (G + '-a3', 0, 6), 'c2': (B + '-a0', 0, 6), 'g2': (G + '-b3', 0, 7), 'c3': (W_ + '-a4', 0, 2), 'g3': (G + '-c2', 0, 3), 'c4': (K + '-a0', 0, 5), 'g4': (G + '-d3', 0, 4), 'c5': (W_ + '-b1', 0, 5), 'g6': (G + '-f0', 0, 4), 'c7': (F_ + '-a0', 0, 8), 'c8': (W_ + '-d0', 0, 3)}
    LINE_TUNE = {'c1': (-3.0, 1.06), 'c8': (-3.0, 1.06), 'c3': (0, 1.0), 'c5': (0, 1.0), 'c7': (-.6, 1.06), 'g1': (0, 1), 'g2': (0, 1), 'g3': (0, 1), 'g4': (0, 1), 'g6': (-.6, 1.06), 'c2': (0, 1), 'c4': (0, 1)}
# episodes 5, 6, 7 share one reading. line: (reader, breath, first word, last word + 1); which take of the breath is chosen by rule: every word heard as written, then the one of middling length
AUTO = {'5': {'g1': ('blue', '5a', 0, 6), 'g2': ('blue', '5a', 6, 10), 'g3': ('blue', '5b', 0, 5), 'g4': ('blue', '5b', 5, 9), 'r1': ('kid', '5c', 0, 4), 'r2': ('kid', '5c', 4, 7), 'r3': ('kid', '5d', 0, 3), 'r4': ('kid', '5d', 3, 9)},
        '6': {'g1': ('blue', '6a', 0, 4), 'g2': ('blue', '6a', 4, 9), 'g3': ('blue', '6b', 0, 2), 'g4': ('blue', '6b', 2, 5), 'g5': ('blue', '6c', 3, 4), 's1': ('woman', '6d', 0, 1), 's2': ('woman', '6d', 1, 4), 's3': ('woman', '6e', 0, 5), 's4': ('woman', '6e', 5, 11)},
        '7': {'g1': ('blue', '7a', 2, 5), 'g2': ('blue', '7b', 0, 1), 'g3': ('blue', '7b', 1, 8), 'p1': ('kid', '7c', 0, 8), 'p2': ('kid', '7c', 8, 11), 'q1': ('kid', '7d', 0, 6), 'q2': ('kid', '7d', 6, 10), 'q3': ('kid', '7e', 5, 7), 'w1': ('woman', '7f', 0, 5)}}
def auto(T):
    n = lambda s: re.sub("[^a-z ]", '', s.lower()).split(); P = {}
    for i, (who, b, x, y) in AUTO[EP].items():
        c = [r for f, r in T.items() if f.startswith('%s-%s' % (who, b)) and r['words']]; bad = lambda r: sum(p != q for p, q in zip(n(r['heard']), n(r['text']))) + 2 * abs(len(n(r['heard'])) - len(n(r['text']))); m = min(map(bad, c)); c = sorted([r for r in c if bad(r) == m], key=lambda r: r['dur']); P[i] = (c[len(c) // 2]['f'], x, y); print('take', i, P[i][0], 'of', len(c), 'heard:', c[len(c) // 2]['heard'], m)
    return P
if EP in AUTO: TUNE.update(blue=(0, 1.0), kid=(0, 1.0), woman=(0, 1.0)); LINE_TUNE = {'w1': (-1.0, 1.10)} if EP == '7' else {}
SONG = {'5': ('passage-waiting', 39.81, 52.1), '6': ('suspended', 112.74, 124.4), '7': ('talk', 102.17, 114.6), '4': ('suspended', 16.19, 26.3), '3': ('myth-of-sisyphus', 40.26, 54.4), '1': ('prologue', 110.56, 126.1), '2': ('wont-be-the-same-again', 37.90, 51.7)}[EP]


def env(y, sr, fps=30):
    n = int(np.ceil(len(y) / sr * fps)); return np.array([np.sqrt(np.mean(y[max(0, int((i - .3) * sr / fps)):int((i + 1.3) * sr / fps)] ** 2) + 1e-12) for i in range(n)])
def shape(w):
    w = re.sub('[^a-z]', '', w.lower()); v = re.findall('[aeiouy]+', w); v = v[0] if v else 'e'; return -.8 if v[0] in 'ou' or w[:1] == 'w' else .6 if v[0] in 'ei' else .1


def main(d):
    from scipy.signal import resample_poly, butter, sosfilt
    T = {}; [T.update({r['f']: r for r in json.load(open(os.path.join(d, f)))}) for f in sorted(os.listdir(d)) if f.endswith('.json')]; out = {}; os.makedirs(OUT, exist_ok=True); PK = auto(T) if EP in AUTO else PICK
    for i, (f, a, b) in PK.items():
        r = T[f]; y, sr = sf.read(os.path.join(d, f + '.flac'), dtype='float32'); W = r['words']; y0 = W[a][1]; y1 = W[b - 1][2]; e = env(y, sr, 100); on = lambda t: e[min(len(e) - 1, max(0, int(t * 100)))]
        lo = W[a - 1][2] - .02 if a else 0; hi = W[b][1] + .02 if b < len(W) else len(y) / sr
        if a: k = np.arange(int((W[a - 1][1] + .5 * (W[a - 1][2] - W[a - 1][1])) * 100), int((W[a][1] + .10) * 100) + 1); y0 = k[np.argmin(e[np.minimum(k, len(e) - 1)])] / 100 + .01                      # the quietest moment between the two words
        else: y0 = max(0, np.flatnonzero(e > .012)[0] / 100 - .03)
        if b < len(W): k = np.arange(int((W[b - 1][2] - .08) * 100), int((W[b][1] + .06) * 100) + 1); y1 = k[np.argmin(e[np.minimum(k, len(e) - 1)])] / 100
        else: q = np.flatnonzero(e > .010); y1 = min(q[-1] / 100 + .06, y1 + .35)
        x = y[int(y0 * sr):int(y1 * sr)].copy(); m = int(.012 * sr); x[:m] *= np.linspace(0, 1, m); m = int(.05 * sr); x[-m:] *= np.linspace(1, 0, m); q = np.flatnonzero(env(x, sr, 100) > .010); s0 = max(0, q[0] / 100 - .02); x = x[int(s0 * sr):int(min(len(x) / sr, q[-1] / 100 + .08) * sr)]; y0 += s0
        st, slow = globals().get('LINE_TUNE', {}).get(i) or TUNE[f.split('-')[0]]; q = 2 ** (st / 12); a_, b_ = [os.path.join(tempfile.gettempdir(), 'cut_%s.wav' % z) for z in 'ab']; sf.write(a_, x, sr); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a_, '-af', 'asetrate=%d,aresample=%d,atempo=%.4f' % (round(sr * q), SR, 1 / (q * slow)), b_], check=True); x, _ = sf.read(b_, dtype='float32')
        W = [(w, y0 + (s - y0) * slow, y0 + (t - y0) * slow) for w, s, t in W]; x = sosfilt(butter(2, 75, 'high', fs=SR, output='sos'), x).astype('f4'); v = env(x, SR, 50); x *= .105 / np.sqrt(np.mean(np.sort(v)[len(v) // 2:] ** 2)); x = np.tanh(x * 1.1) / 1.1; ev = env(x, SR); j = np.clip((ev / .16) ** .75, 0, 1); j[ev < .012] = 0; words = [(w, round(s - y0, 3), round(t - y0, 3)) for w, s, t in W[a:b]]; wd = []
        for n in range(len(j)):
            t = n / 30; c = next((w for w in words if w[1] - .03 <= t <= w[2] + .03), None); wd.append(shape(c[0]) if c and j[n] > .05 else 0.)
            if c and re.match("[mbp]", c[0].lower()) and t < c[1] + .05: j[n] *= .15
            if c and re.search("[mbp][^a-z]*$", c[0].lower()) and t > c[2] - .05: j[n] *= .3
        wd = np.convolve(np.pad(wd, 1, 'edge'), [.25, .5, .25], 'valid'); sf.write(os.path.join(OUT, i + '.flac'), x, SR); out[i] = dict(take=f, dur=round(len(x) / SR, 3), words=words, jaw=[round(float(q), 2) for q in j], wide=[round(float(q), 2) for q in wd]); print(i, f, out[i]['dur'], ' '.join(w[0] for w in words), 'edge level %.3f %.3f' % (abs(x[:400]).max(), abs(x[-2400:-1200]).max()))
    if EP == '1':
      y, sr = sf.read(os.path.join(d, OLD + '-l22.flac'), dtype='float32'); W = T[OLD + '-l22']['raw']; e1 = W[4][2] + .10 if len(W) > 4 else 2.; y = y[max(0, int((W[0][1] - .05) * sr)):int(e1 * sr)].copy(); m = int(.12 * sr); y[-m:] *= np.linspace(1, 0, m); x = resample_poly(y, SR, sr).astype('f4'); x *= .09 / np.sqrt(np.mean(x ** 2)); sf.write(os.path.join(OUT, 'l1.flac'), x, SR); ev = env(x, SR); out['l1'] = dict(take=OLD + '-l22', dur=round(len(x) / SR, 3), words=[], jaw=[round(float(q), 2) for q in np.clip(ev / .2, 0, 1)], wide=[]); print('l1', out['l1']['dur'])
    v, sr = sf.read(os.path.join(HERE, '..', 'songs', SONG[0], 'stems', 'Vocals.ogg'), dtype='float32', always_2d=True); v = v.mean(1)[int(SONG[1] * sr):int(SONG[2] * sr)]; ev = env(v, sr); out['voc'] = dict(dur=0, jaw=[round(float(q), 2) for q in np.clip((ev / np.percentile(ev, 92)) ** 1.2, 0, 1)])
    json.dump(out, open(os.path.join(OUT, 'script.json'), 'w'))


if __name__ == '__main__': main(sys.argv[1])
