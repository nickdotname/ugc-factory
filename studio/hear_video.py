#!/usr/bin/env python3
"""tiny.code.loops, style `hear` (2026-12-30, Dylan's idea after a reel of functions you can hear): two plain functions, then our
song played by functions alone (the notes of its Ableton session), then the graph turns dark and the real recording takes over.

    python studio/hear_video.py studio/songs/talk SEED OUT.mp4 [--frames sec,sec]

What is heard before the switch is made from the equations on screen and nothing else; what is heard after it is the record, untouched."""
import io, json, math, os, subprocess, sys
import numpy as np, cv2, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
import matplotlib; matplotlib.use('Agg'); matplotlib.rcParams['mathtext.fontset'] = 'cm'
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); W, H, FPS, SR = 1080, 1920, 30, 48000
TTF = '/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf'
X0, X1, Y0, Y1 = 90, 930, 560, 1090
COL = dict(hat='#e08a1e', snare='#b8409a', lead='#d8452f', bass='#2b6cb0', kick='#1d1f24', real='#fff')
LIT = dict(hat='#ffb547', snare='#ff7bd5', lead='#ff6d55', bass='#5aa9ff', kick='#e9e9ee', drums='#ffb547', voice='#ffffff')
rgb = lambda h: tuple(int(h.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))
# the bars the maths plays, in beats of the session: the riff on E, then its answer on A, then the record from the next bar
PLAY = dict(talk=dict(bars=[(64, 72), (76, 80)], real=80, beats=24, lead=[(0, 68), (4.25, 63)], tr=['12', '19', '18', '16']))


def font(px, w=700): f = ImageFont.truetype(TTF, px); f.set_variation_by_axes([w]); return f


def eq(s, px, color):
    fig = plt.figure(figsize=(12, 1.2), dpi=200); fig.text(.01, .5, '$' + s + '$', fontsize=px * .36, color=color, va='center'); b = io.BytesIO(); fig.savefig(b, transparent=True); plt.close(fig)
    im = Image.open(b).convert('RGBA'); return im.crop(im.getbbox())


class Film:
    def __init__(s, d):
        s.d = d; s.slug = os.path.basename(d.rstrip('/')); c = s.c = PLAY[s.slug]; j = json.load(open(os.path.join(d, 'project_hits.json'))); s.B = 60 / j['tempo'] * j['scale']; s.off = j['offset_sec']
        T = {t['name'].split('-')[0]: t.get('notes') for t in j['tracks'] if t.get('notes')}; q = 0; s.ev = {k: [] for k in ('bass', 'kick', 'snare', 'hat')}
        for a, b in c['bars']:
            for k, n in zip(s.ev, c['tr']): s.ev[k] += [(x[0] - a + q, x[1]) for x in T[n] if a <= x[0] < b]
            q += b - a
        s.nb = q; s.t1 = 4 * s.B; s.t2 = 8 * s.B; s.t3 = s.t2 + q * s.B; s.dur = s.t3 + c['beats'] * s.B; s.n = int(round(s.dur * FPS)); s.r0 = s.off + c['real'] * s.B
        s.f1 = lambda u: 7 * np.sin(2 * np.pi * u) * (.35 + .65 * u) * 1.15; s.f2 = lambda u: np.floor(u * 8.999)
        for k in s.ev: s.ev[k].sort()
        s.stem = {k: s.env(f) for k, f in (('drums', 'Drums'), ('bass', 'Bass'), ('lead', 'Other'), ('voice', 'Vocals'))}; s.words()

    def env(s, f):
        x = s.read(os.path.join(s.d, 'stems', f + '.ogg'), s.r0, s.dur - s.t3 + .5).mean(1); m = 420; h = len(x) // m; e = np.abs(x[:h * m]).reshape(h, m).max(1); return np.minimum(1, e / (np.percentile(e, 99) + 1e-6)), m / SR

    def read(s, p, t, d):
        o = subprocess.run(['ffmpeg', '-loglevel', 'error', '-ss', '%.4f' % t, '-t', '%.4f' % d, '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout; return np.frombuffer(o, 'f4').reshape(-1, 2).copy()

    # ---- sound: each line is the equation beside it
    def sound(s, wav):
        N = int(s.dur * SR); y = np.zeros(N + SR); hz = lambda m: 440 * 2 ** ((m - 69) / 12); rg = np.random.default_rng(4)
        def tone(p, a, w=(1, .28, .12)): ph = 2 * np.pi * np.cumsum(hz(p)) / SR; return a * sum(k * np.sin((i + 1) * ph) for i, k in enumerate(w))
        def fade(n, a=.006, b=.03): e = np.ones(n); i = int(a * SR); k = int(b * SR); e[:i] = np.linspace(0, 1, i); e[-k:] *= np.linspace(1, 0, k); return e
        for f, a, b, base in ((s.f1, 0, s.t1, 62), (s.f2, s.t1, s.t2, 60)):
            n = int((b - a) * SR); u = np.arange(n) / n; i = int(a * SR); y[i:i + n] += tone(base + f(u), .30) * fade(n)
        o = lambda q: int((s.t2 + q * s.B) * SR)
        for i, (q, m) in enumerate(s.ev['bass']):
            nx = s.ev['bass'][i + 1][0] if i + 1 < len(s.ev['bass']) else s.nb; n = o(min(nx, q + .7)) - o(q); t = np.arange(n) / SR; v = tone(np.full(n, m + 0.) + 5 * np.exp(-60 * t), np.exp(-3.2 * t), (1, .8, .55, .4, .3, .22, .15)); y[o(q):o(q) + n] += .30 * np.tanh(1.6 * v) * fade(n)
        for q, _ in s.ev['kick']: t = np.arange(int(.3 * SR)) / SR; y[o(q):o(q) + len(t)] += .62 * np.sin(2 * np.pi * np.cumsum(48 * 2 ** (30 * np.exp(-26 * t) / 12)) / SR) * np.exp(-9 * t) * fade(len(t), .001)
        for q, _ in s.ev['snare']: t = np.arange(int(.22 * SR)) / SR; y[o(q):o(q) + len(t)] += .26 * rg.uniform(-1, 1, len(t)) * np.exp(-20 * t)
        for q, _ in s.ev['hat']: t = np.arange(int(.09 * SR)) / SR; z = rg.uniform(-1, 1, len(t)); y[o(q):o(q) + len(t)] += .20 * np.diff(z, prepend=0) * np.exp(-55 * t)
        for i, (q, m) in enumerate(s.c['lead']):
            e = s.c['lead'][i + 1][0] if i + 1 < len(s.c['lead']) else s.nb; n = o(e) - o(q); t = np.arange(n) / SR; ph = ((t / s.B + q) % 1) * s.B; y[o(q):o(q) + n] += .17 * tone(np.full(n, float(m)), 1 - np.exp(-9 * ph), (1, .35, .5, .12, .2)) * fade(n)
        k = int(s.t3 * SR); y[k - 200:k] *= np.linspace(1, 0, 200); y[k:] = 0; y = np.stack([y[:N], y[:N]], 1); y[:k] *= .80 / np.abs(y[:k]).max()
        r = s.read(os.path.join(s.d, 'master.ogg'), s.r0, s.dur - s.t3 + .2)[:N - k]; g = np.ones(len(r)); z = int(.7 * SR); g[-z:] = np.linspace(1, 0, z); g[:100] = np.linspace(0, 1, 100); y[k:k + len(r)] = r * g[:, None]
        sf.write(wav, y, SR, subtype='PCM_24')

    # ---- picture
    def words(s):
        s.eq = {1: [('kick', eq(r'y = 8x\,\sin(2\pi x)', 58, '#1d1f24'))], 2: [('kick', eq(r'y = \lfloor 9x \rfloor', 58, '#1d1f24'))],
                3: [('lead', eq(r'y = m_k\,(1-e^{-9t}),\ \ m=(12,\ 7)', 46, COL['lead'])), ('bass', eq(r'y = b_k + 5e^{-60t},\ \ b=(0,0,0,0,0,12,\ldots)', 46, COL['bass'])), ('kick', eq(r'y = 30\,e^{-26t}', 46, COL['kick'])), ('snare', eq(r'y = e^{-20t}\,\mathrm{rand}(-1,1)', 46, COL['snare'])), ('hat', eq(r'y = e^{-55t}\,\Delta\,\mathrm{rand}(-1,1)', 46, COL['hat']))]}

    def text(s, d, xy, t, px, col, w=700, a='mm'): d.text(xy, t, font=font(px, w), fill=col, anchor=a)

    def axes(s, im, col):
        cv2.arrowedLine(im, (X0 - 20, (Y0 + Y1) // 2), (X1 + 25, (Y0 + Y1) // 2), col, 2, cv2.LINE_AA, tipLength=.02); cv2.arrowedLine(im, (X0, Y1 + 20), (X0, Y0 - 25), col, 2, cv2.LINE_AA, tipLength=.03)

    def poly(s, im, xs, ys, col, th):
        if len(xs) > 1: cv2.polylines(im, [np.round(np.stack([xs, ys], 1) * 16).astype('i4')], False, col, th, cv2.LINE_AA, 4)

    def dot(s, im, x, y, col, k=0.): cv2.circle(im, (int(x), int(y)), int(20 + 10 * k), tuple(int(c * .35 + 255 * .65) if s.paper else int(c * .4) for c in col), -1, cv2.LINE_AA); cv2.circle(im, (int(x), int(y)), 9, col, -1, cv2.LINE_AA)

    def frame(s, i):
        t = i / FPS; s.paper = t < s.t3 - .5 / FPS; return s.maths(t) if s.paper else s.real(t - s.t3)

    def head(s, d, n, ink, hot):
        s.text(d, (510, 300), 'math you can hear', 66, ink, 800); s.text(d, (510, 372), '3 of 3 is a real song', 38, hot, 700); s.text(d, (510, 450), '%d / 3' % n, 46, ink, 800)

    def maths(s, t):
        im = np.full((H, W, 3), (243, 241, 234), np.uint8); n = 1 if t < s.t1 else 2 if t < s.t2 else 3; s.axes(im, (150, 150, 150)); mid = (Y0 + Y1) / 2
        if n < 3:
            u = (t - (0, s.t1)[n - 1]) / s.t1; us = np.linspace(0, max(.002, u), 700); y = (s.f1, s.f2)[n - 1](us); yy = mid - y * 27 if n == 1 else Y1 - 30 - y * 55; s.poly(im, X0 + us * (X1 - X0), yy, rgb(COL['kick']), 6); s.dot(im, X0 + u * (X1 - X0), yy[-1], rgb(COL['kick']))
        else:
            q = (t - s.t2) / s.B; px = lambda b: X0 + np.asarray(b) / s.nb * (X1 - X0); lane = dict(hat=590, snare=670, lead=790, bass=930, kick=1070)
            for k in ('hat', 'snare', 'kick'):
                amp, dec = dict(hat=(34, 5), snare=(40, 4), kick=(46, 7))[k]; hit = 0
                for b, _ in s.ev[k]:
                    if b <= q:
                        v = np.linspace(0, min(.42, q - b), 26); e = np.exp(-dec * v / .42 * 1.2); w = np.where(np.arange(26) % 2, 1, -1) * e if k == 'snare' else e; s.poly(im, px(b + v), lane[k] - amp * w + (0 if k == 'snare' else amp * .4), rgb(COL[k]), 5); hit = math.exp(-5 * (q - b))
                s.dot(im, px(q), lane[k], rgb(COL[k]), hit)
            B = s.ev['bass']; y = None
            for a, (b, m) in enumerate(B):
                if b > q: break
                e = min(q, B[a + 1][0] if a + 1 < len(B) else s.nb, b + .7); y = lane['bass'] - (m - 34) * 5.2; v = np.linspace(b, max(b + .01, e), 20); s.poly(im, px(v), y - 26 * np.exp(-9 * (v - b)), rgb(COL['bass']), 7)
            s.dot(im, px(q), y if y is not None else lane['bass'], rgb(COL['bass']), math.exp(-4 * min([q - b for b, _ in B if b <= q] or [9])))
            L = s.c['lead']
            for a, (b, m) in enumerate(L):
                if b > q: break
                e = min(q, L[a + 1][0] if a + 1 < len(L) else s.nb); v = np.arange(b, e + .001, .02); y = lane['lead'] + 45 - (m - 60) * 6 - 44 * (1 - np.exp(-4.4 * (v % 1))); s.poly(im, px(v), y, rgb(COL['lead']), 7); ly = y[-1] if len(y) else lane['lead']
            s.dot(im, px(q), ly, rgb(COL['lead']))
        p = Image.fromarray(im); d = ImageDraw.Draw(p); s.head(d, n, '#1d1f24', '#d8452f'); y = 1175 if n < 3 else 1160
        for k, e in s.eq[n]: x = 510 - e.width // 2; d.ellipse((x - 44, y - 10, x - 24, y + 10), fill=COL[k]); p.paste(e, (x, y - e.height // 2), e); y += 62
        s.text(d, (510, 1486), '♪ Talk · Close Quarters'.replace('♪ ', ''), 28, '#77746c', 600); return np.array(p)

    def real(s, t):
        q = t / s.B; nb = s.c['beats']; im = np.full((H, W, 3), (11, 12, 17), np.uint8); lanes = [('drums', 620), ('bass', 830), ('lead', 1030), ('voice', 1250)]; pul = math.exp(-5 * (q % 1)); px = lambda b: X0 + b / nb * (X1 - X0); glow = np.zeros((H // 4, W // 4, 3), 'f4')
        for k, y in lanes:
            e, h = s.stem[k]; m = max(2, int(t / h)); v = e[:m]; xs = px(np.arange(len(v)) * h / s.B); c = rgb(LIT[k]); a = np.maximum(2, v * 84); pts = np.concatenate([np.stack([xs, y - a], 1), np.stack([xs, y + a], 1)[::-1]]); cv2.line(im, (X0, y), (X1, y), (38, 40, 50), 2, cv2.LINE_AA)
            cv2.fillPoly(im, [np.round(pts * 16).astype('i4')], c, cv2.LINE_AA, 4); cv2.fillPoly(glow, [np.round(pts / 4).astype('i4')], tuple(float(z) for z in c)); s.dot(im, px(q), y, c, float(v[-1]))
        g = cv2.resize(cv2.GaussianBlur(glow, (0, 0), 7), (W, H)); im = np.clip(im + g * (.30 + .22 * pul), 0, 255).astype(np.uint8); p = Image.fromarray(im); d = ImageDraw.Draw(p); s.text(d, (510, 330), 'now the real one', 76 if q > .5 else int(76 + 40 * (.5 - q)), '#fff', 800)
        for k, y in lanes: s.text(d, (X0, y - 104), dict(drums='drums', bass='bass', lead='synth', voice='voice. no equation for this one')[k], 30, LIT[k], 700, 'lm')
        s.text(d, (510, 1430), 'Talk', 54, '#fff', 800); s.text(d, (510, 1486), 'Close Quarters', 32, '#b9bac4', 600); return np.array(p)


def main():
    F = Film(sys.argv[1]); out = sys.argv[3]; print('math %.2f, real %.2f, end %.2f (record from %.2f s)' % (F.t2, F.t3, F.dur, F.r0))
    if '--frames' in sys.argv:
        fs = [cv2.resize(F.frame(int(float(x) * FPS)), (405, 720), interpolation=cv2.INTER_AREA) for x in sys.argv[-1].split(',')]; Image.fromarray(np.hstack(fs)).save(out); return
    wav = out[:-4] + '.wav'; F.sound(wav); p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(F.n): p.stdin.write(F.frame(i).tobytes())
    p.stdin.close(); sys.exit(p.wait())


if __name__ == '__main__': main()
