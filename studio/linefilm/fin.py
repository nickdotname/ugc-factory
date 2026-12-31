"""fin.py times  -> times.json + s.wav ;  fin.py film FRAMES OUT.mp4"""
import json, os, subprocess, sys, re
import numpy as np, soundfile as sf
from scipy.signal import resample_poly, butter, sosfilt
SR = 48000; FPS = 30; T = {r['f']: r for r in json.load(open('v/takes.json'))}; A, B = 'narrator-a1', 'narrator-b1'; SG = '/tmp/lock-c1/studio/songs/wont-be-the-same-again/'
def seg(f, a, b):
    y, sr = sf.read('v/%s.flac' % f, dtype='float32'); w = T[f]['raw']; y = resample_poly(y, SR, sr).astype('f4'); t0 = max(0, w[a][1] - .05); t1 = min(len(y) / SR, (w[b][1] - .04) if b < len(w) else w[-1][2] + .30); x = y[int(t0 * SR):int(t1 * SR)].copy(); m = int(.012 * SR); x[:m] *= np.linspace(0, 1, m); m = int(.04 * SR); x[-m:] *= np.linspace(1, 0, m); return x, [(q[0], q[1] - t0, q[2] - t0) for q in w[a:b]]
def plan():
    n = [re.sub('[^a-z]', '', q[0].lower()) for q in T[A]['raw']]; i1 = n.index('i'); i2 = n.index('i', i1 + 1); S = [seg(A, 0, i1), seg(A, i1, i2), seg(A, i2, len(n)), seg(B, 0, len(T[B]['raw']))]; t = .12; at = []
    for k, (x, w) in enumerate(S): t += (0, .20, .22, 1.05)[k]; at.append(t); t += w[-1][2] if k == 3 else len(x) / SR
    W = [(q, at[k] + a, at[k] + b, k) for k, (x, w) in enumerate(S) for q, a, b in w]; return S, at, W, t
def main():
    S, at, W, e = plan(); L = lambda s: next(a for q, a, b, k in W if s in q.lower()); boom = at[2] + S[2][1][-1][2] + .10; hk = e + .22; END = hk + 91.12 - 86.68; tm = dict(snap=max(.34, L('snapped') - .75), l2=at[1], hit=L('emergency'), jump=boom - .52, boom=boom, l4=at[3], haha=W[-1][1] - at[3] - (.25 if W[-1][0].lower().startswith('ha') and W[-2][0].lower().strip(',.!') == 'ha' else 0), end=END, hook=hk)
    n = int(END * SR); v = np.zeros(n)
    for (x, w), a in zip(S, at): x = x * (.115 / np.sqrt(np.mean(np.sort(np.abs(x))[len(x) // 2:] ** 2))); i = int(a * SR); v[i:i + len(x)] += x[:n - i]
    voc, sr = sf.read(SG + 'stems/Vocals.ogg', dtype='float32', always_2d=True); d = .12; i0 = int((86.68 - hk) * sr); voc = resample_poly(voc[int(86.60 * sr):int(91.3 * sr)].mean(1), SR, sr); full = v.copy(); i = int((hk - .08) * SR); full[i:i + len(voc)] += (voc * .9)[:n - i]
    N = int(END * FPS) + 1; en = lambda y: np.array([np.sqrt(np.mean(y[max(0, int((f - .4) * SR / FPS)):int((f + 1.2) * SR / FPS)] ** 2) + 1e-12) for f in range(N)]); a = en(v); b = en(full); h = int(hk * FPS); J = np.r_[(a[:h] / .16), (b[h:] / np.percentile(b[h:], 92))]; J = np.clip(J, 0, 1.05) ** .8; J[J < .16] = 0; sh = np.zeros(N)
    for q, s, z, k in W:
        c = re.findall('[aeiouy]+', q.lower()) or ['e']; sh[int(s * FPS):int(z * FPS) + 1] = -.8 if c[0][0] in 'ou' else .6 if c[0][0] in 'ei' else .1; q[:1].lower() in 'mbp' and J.__setitem__(slice(int(s * FPS) - 1, int(s * FPS) + 1), .05)
    tm.update(jaw=[round(float(x), 3) for x in J], wide=[round(float(x), 2) for x in np.convolve(sh, [.25, .5, .25], 'same')], words=W); json.dump(tm, open('times.json', 'w'))
    # the sound: the band without the voice, low, while he talks; then the record itself
    st = sum(sf.read(SG + 'stems/%s.ogg' % s, dtype='float32', always_2d=True)[0][int((86.68 - hk) * sr):int(86.9 * sr)] for s in ('Drums', 'Bass', 'Other')); st = resample_poly(st, SR, sr, axis=0); y = np.zeros((n, 2)); i1 = int(hk * SR); y[:i1] += st[:i1] * .30
    m, s2 = sf.read(SG + 'master.ogg', dtype='float32', always_2d=True); m = resample_poly(m[int(86.68 * s2):int((86.68 + END - hk + .2) * s2)], SR, s2, axis=0)[:n - i1]; y[i1 - 240:i1] *= np.linspace(1, 0, 240)[:, None]; q = 120; m[:q] *= np.linspace(0, 1, q)[:, None]; z = int(.12 * SR); m[-z:] *= np.linspace(1, 0, z)[:, None]
    r = np.random.default_rng(1); tt = lambda d: np.arange(int(d * SR)) / SR; bp = lambda x, a, b: sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x)
    def put(x, t, g): i = int(t * SR); x = x[:n - i]; y[i:i + len(x)] += (x * g)[:, None]
    t = tt(1.2); put((np.sin(2 * np.pi * 190 * t * (1 - .15 * t)) + .6 * np.sin(2 * np.pi * 411 * t)) * np.exp(-t / .22) + bp(r.normal(size=len(t)), 1500, 8000) * np.exp(-t / .02) * 2, tm['snap'], .22)
    d = tm['boom'] - tm['snap']; t = tt(d); w = bp(r.normal(size=len(t)), 250, 1800) * (t / d) ** 1.2 * 1.1; put(w * np.minimum(1, (d - t) / .01), tm['snap'], .16)
    t = tt(.16); al = tm['hit']
    while al < tm['boom'] - .2: put(np.sign(np.sin(2 * np.pi * 740 * t)) * np.minimum(1, (.16 - t) / .01), al, .018); al += .36
    k = tm['hit'] - .05
    while k < tm['jump'] - .7: u = tt(.06); put(np.sin(2 * np.pi * 320 * u) * np.exp(-u / .012) + bp(r.normal(size=len(u)), 1500, 6000) * np.exp(-u / .004), k, .16); k += np.pi / 9.5
    t = tt(1.0); put(np.sin(2 * np.pi * 58 * t * (1 - .2 * t)) * np.exp(-t / .16) * 1.4 + bp(r.normal(size=len(t)), 150, 3500) * np.exp(-t / .07) * 1.6, tm['boom'], .50); put(np.sin(2 * np.pi * (900 + 1200 * tt(.12)) * tt(.12)) * np.exp(-tt(.12) / .05), tm['l4'] + tm['haha'] - .30, .12)
    y += (v * 1.5)[:, None]; y = np.tanh(y * 1.1) / 1.1; y[i1:] = 0; y[i1:i1 + len(m)] = m; sf.write('s.wav', y, SR); print({k: v for k, v in tm.items() if k not in ('jaw', 'wide', 'words')}); print([(q, round(a, 2)) for q, a, b, k in W])
def film(d, out):
    import cv2; from PIL import Image, ImageDraw, ImageFont, ImageFilter
    tm = json.load(open('times.json')); W = tm['words']; hk = tm['hook']; H = lambda s: hk + s - 86.68; SUNG = [(q, H(a)) for q, a in [("I'm", 86.71), ('crying,', 86.93), ('cause', 87.37), ('we', 87.57), ('could', 87.79), ('have', 88.01), ('been', 88.21), ('so', 88.61), ('much', 88.79), ('more.', 89.19), ('Baby', 89.55), ('girl', 89.89), ('you', 90.13), ('threw', 90.27), ('it', 90.53), ('away', 90.67)]]
    U = [('THE', 'ELEVATOR', 'CABLE'), ('SNAPPED!',), ('I', 'HIT', 'THE'), ('EMERGENCY', 'BRAKE.'), ('I', 'EVEN', 'JUMPED'), ('RIGHT', 'BEFORE', 'IT', 'LANDED.'), ('AND', 'I', 'STILL', 'FELL', 'HARDER'), ('FOR', 'SOMEONE'), ('WHO', 'REPLIES')]; ws = [a for q, a, b, k in W]; G = []; i = 0
    for u in U: G.append((u, ws[i:i + len(u)])); i += len(u)
    G.append((('\u201cHAHA\u201d',), [ws[i]])); G += [(tuple(q.upper() for q, a in SUNG[x:z]), [a for q, a in SUNG[x:z]]) for x, z in ((0, 2), (2, 7), (7, 10), (10, 12), (12, 16))]
    F = ImageFont.truetype('/tmp/lock-c1/fonts/TitanOne-Regular.ttf', 92); CW = 1080
    def card(g, k):
        im = Image.new('RGBA', (1080, 420), (0, 0, 0, 0)); dr = ImageDraw.Draw(im); sp = dr.textlength(' ', font=F); L = [[]]; x = 0
        for j, w in enumerate(g):
            l = dr.textlength(w, font=F)
            if L[-1] and x + sp + l > 880: L.append([]); x = 0
            L[-1].append((j, w, l)); x += l + sp
        for r, l in enumerate(L):
            x = (1080 - sum(q[2] for q in l) - sp * (len(l) - 1)) / 2
            for j, w, ln in l: dr.text((x, 40 + r * 108), w, font=F, fill=(255, 205, 40) if j == k else (255, 255, 255), stroke_width=13, stroke_fill=(28, 14, 38)); x += ln + sp
        return np.asarray(im).astype('f4')
    ev = []
    for n, (g, a) in enumerate(G):
        e = min(G[n + 1][1][0] - .05, a[-1] + 1.2) if n + 1 < len(G) else tm['end']
        if n == len(U): e = hk - .02
        for j, s in enumerate(a): ev.append((s - .04 if n else max(0, s - .12), a[j + 1] - .04 if j + 1 < len(a) else e, card(g, j)))
    N = int(tm['end'] * FPS); ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', '30', '-i', '-', '-i', 's.wav', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(N):
        im = cv2.imread(os.path.join(d, '%04d.jpg' % f)); im = cv2.resize(im, (1080, 1920), interpolation=cv2.INTER_LANCZOS4); im = cv2.addWeighted(im, 1.35, cv2.GaussianBlur(im, (0, 0), 1.6), -.35, 0).astype('f4'); t = f / FPS
        for a, b, c in ev:
            if a <= t < b:
                p = min(1, (t - a) / .07) if (c is ev[0][2] or True) else 1; al = c[..., 3:] / 255; im[190:610] = im[190:610] * (1 - al) + c[..., 2::-1] * al
        ff.stdin.write((im + .5).clip(0, 255).astype('u1').tobytes())
    ff.stdin.close(); print(ff.wait())
main() if sys.argv[1] == 'times' else film(sys.argv[2], sys.argv[3])
