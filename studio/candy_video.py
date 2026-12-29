#!/usr/bin/env python3
"""What's really inside popping candy? (@how.does.that, 2026-12-29): the pictures of studio/whats/candy_film.py put together with the words and the song.
    python studio/candy_video.py studio/songs/subway-maintenance 1 out.mp4 --join DIR [--from 180 --to 210]     DIR: 00000.png ... (any size: a small one is only for looking)
    python studio/candy_video.py studio/songs/subway-maintenance 1 out.wav --sound
The song is one stretch of the master, untouched, at full level from the first picture. The knife and the pops lie lightly on top."""
import glob, os, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import inside_video as T                                      # text(), pill(), encoder(): the same letters
from whats import candy_film as C, lists as L
W, H, FPS, SR, N, SONG = 1080, 1920, 30, 48000, C.N, 'subway-maintenance'
SUNG = ['Got a|full platter,', "yeah I'm|eating", 'from the|best plate.', "I'm the|main show,", 'yeah I|show up', 'to the|set late.', 'Take your|girl home', "while you're just", 'tryna|get laid.', "Yeah I'm|talking", 'out of|nothing.', "I'm down|in the dumps", "while I'm|simply bluffing."]          # his confirmed words, in handfuls
_W = None


def sung():
    global _W
    if _W is None:
        import lyrics
        w = lyrics.words(os.path.join(HERE, 'songs', SONG), 57.0, C.REC + C.DUR + .25); want = [(x, h, l) for h, t in enumerate(SUNG) for l, q in enumerate(t.split('|')) for x in q.split()]; assert [a[0] for a in w] == [x for x, _, _ in want], [a[0] for a in w]; _W = []
        for (x, h, l), a in zip(want, w):
            if h == len(_W): _W.append([a[1] - C.REC, None, []])
            _W[h][2].append([x, a[1] - C.REC, l])
        for a, b in zip(_W, _W[1:] + [[C.DUR - .10]]): a[1] = min(b[0], a[2][-1][1] + 1.2)
    return _W


_H = {}
def heavy(ls, col):
    """the sung words with a thick dark line round them: the glass behind is busy"""
    import cv2
    k = (tuple(map(tuple, ls)), col)
    if k not in _H:
        _H[k] = []
        for a, cx, cy in T.text(ls, 104, h=260, shade=0): al = a[..., 3]; o = np.clip(cv2.GaussianBlur(cv2.dilate(al, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19))), (0, 0), 1.2), 0, 1)[..., None]; _H[k].append((np.concatenate([al[..., None] * np.float32(col) + (1 - al[..., None]) * o * np.float32((26, 12, 44)), np.maximum(o, al[..., None])], 2), cx, cy))
    return _H[k]


def finish(im, i):
    import cv2
    t = i / FPS; x = im.astype(np.float32)
    def lay(s, y, z=1., cx=W / 2, cy=None):
        if abs(z - 1) > 1e-3: cy = s.shape[0] / 2 if cy is None else cy; s = cv2.warpAffine(s, np.float32([[z, 0, cx * (1 - z)], [0, z, cy * (1 - z)]]), (W, s.shape[0]), flags=cv2.INTER_LINEAR)
        x[y:y + s.shape[0]] = x[y:y + s.shape[0]] * (1 - s[..., 3:]) + s[..., :3]
    n = C.count(t); last = max([c for c in (*C.CUTS, C.SUGAR, C.GAS, C.ATOM, C.CORE, C.PROTON, C.DARK) if c <= t], default=-9.); pop = 1 + .09 * max(0, 1 - (t - last) / .16) ** 2
    if t < C.CUTS[1] or t >= C.HOME + .10:
        for q in T.text([["What's", 'really'], ['inside', 'popping', 'candy?']], 118, h=300): lay(q[0], 110)
        m = 0 if t >= C.HOME else n; lay(T.pill('%d cut%s  =  %s' % (m, '' if m == 1 else 's', L.size('candy', m))), 415, pop)
    else:
        lay(T.pill('%d cuts' % n), 110, pop); big = L.size('candy', n).split() if t < C.DARK else ['nobody', 'knows']
        for q in T.text([big], 160 if t < C.DARK else 150, h=240): lay(q[0], 195, pop if t < C.WILD or t >= C.SUGAR else 1., W / 2, 120)
        for q in T.text([C.says(t).split()], 56, h=84): lay(q[0], 408)
        if C.CUTS[3] <= t < C.WILD:
            for q in T.text([['(molecules', 'drawn', 'huge)']], 34, h=60): lay(q[0], 484)
    for a, b, ws in sung():
        if not a - .04 <= t < b - .04: continue
        ls = [[w[0] for w in ws if w[2] == l] for l in range(max(w[2] for w in ws) + 1)]; A, B = heavy(ls, (255, 255, 255)), heavy(ls, (255, 224, 40))
        for q, y_, (_, tw, _), nx in zip(A, B, ws, ws[1:] + [[0, b, 0]]):
            if t >= tw - .04: v = min(1., (t - tw + .04) / .14); s = y_ if t < nx[1] - .04 else q; lay(s[0], 1340, 1 + .07 * (1 - v) ** 2, s[1], s[2])
    return np.clip(x + .5, 0, 255).astype(np.uint8)


def sound(out):
    import soundfile as sf
    from scipy.signal import butter, sosfilt
    n = int(round(C.DUR * SR)); raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.4f' % C.REC, '-t', '%.4f' % (C.DUR + .1), '-i', os.path.join(HERE, 'songs', SONG, 'master.ogg'), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout; y = np.frombuffer(raw, 'f4').reshape(-1, 2)[:n].astype('f8'); r = np.random.default_rng(6); fx = np.zeros((n, 2)); Q = lambda s: np.arange(int(s * SR)) / SR; bp = lambda x, a, b: sosfilt(butter(2, (a, b), 'band', fs=SR, output='sos'), x)
    def add(t, x, g, pan=0.): i = int(t * SR); x = x[:max(0, n - i)]; fx[i:i + len(x), 0] += x * g * (1 - max(0, pan)); fx[i:i + len(x), 1] += x * g * (1 + min(0, pan))
    def crack(t, g): q = Q(.22); add(t, .7 * bp(r.normal(0, 1, len(q)), 1800, 7000) * np.exp(-q * 70) + np.sin(2 * np.pi * 140 * q) * np.exp(-q * 40) + .12 * np.sin(2 * np.pi * 2350 * q) * np.exp(-q * 26), g)
    for c in C.CUTS: q = Q(.10); add(c - .10, bp(r.normal(0, 1, len(q)), 700, 4200) * (q / .1) ** 2, .05); crack(c, .16)
    for i in range(2): crack(C.WILD + i * (C.SUGAR - C.WILD) / 2, .08)
    for h in C.HITS:                                          # the popping: small, dry, scattered
        for _ in range(16): q = Q(.03); add(h + r.exponential(.13), bp(r.normal(0, 1, len(q)), 900, 5200) * np.exp(-q * 260), r.uniform(.05, .16), r.uniform(-.7, .7))
    m = y + fx; pk = np.abs(m).max(); m = np.where(np.abs(m) > .95, np.sign(m) * (.95 + .04 * np.tanh((np.abs(m) - .95) / .04)), m); k = int(.006 * SR); m[:k] *= np.linspace(0, 1, k)[:, None]; m[-k:] *= np.linspace(1, 0, k)[:, None]; sf.write(out, m, SR); print('sound: song peak %.2f, with the knife %.2f' % (np.abs(y).max(), pk))


def join(d, song_dir, out, a=0, b=N):
    import cv2, credit
    os.environ['CQ_KNOBS'] = '{"credit": "end"}'; cr = credit.Credit('nycfeel', 1, N, song_dir, look={'cy': 1660}); F = {int(os.path.basename(p)[:-4]): p for p in glob.glob(os.path.join(d, '**', '*.png'), recursive=True)}; miss = [i for i in range(a, b) if i not in F]; assert not miss, 'missing %s' % miss[:12]
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'a.wav'); sound(wav)
        if (a, b) != (0, N): w2 = os.path.join(tmp, 'b.wav'); subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.4f' % (a / FPS), '-t', '%.4f' % ((b - a) / FPS), '-i', wav, w2], check=True); wav = w2
        e = T.encoder(out, wav, 15, '38M')
        for i in range(a, b):
            im = cv2.imread(F[i])[..., ::-1]
            if im.shape[1] != W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
            im = cv2.addWeighted(im, 1.7, cv2.GaussianBlur(im, (0, 0), 1.1), -.7, 0)          # the denoiser is soft; before the words, which need none
            e.stdin.write(np.ascontiguousarray(cr(finish(im, i), i)).tobytes())
        e.stdin.close(); assert e.wait() == 0


def main():
    a = sys.argv[1:]; song_dir, out = a[0], a[2]; opt = lambda k, d: int(a[a.index(k) + 1]) if k in a else d
    if os.path.basename(os.path.normpath(song_dir)) != SONG: print('skip: this film is cut to %s' % SONG); sys.exit(3)
    if '--sound' in a: return sound(out)
    if '--join' in a: return join(a[a.index('--join') + 1], song_dir, out, opt('--from', 0), opt('--to', N))
    print('skip: draw the pictures first (studio/whats/candy_film.py, on runners)'); sys.exit(3)


if __name__ == '__main__': main()
