"""The film's sound: the pieces, looped; the knife; silence; the record as it is."""
import numpy as np
from inside import story as S
SR = S.SR


def loop(n, dur, song):
    """the piece after n cuts, played round and round for dur seconds. Long pieces are the samples themselves (edges joined over 2 ms); short ones are added up from the piece's own
    overtones, so the pitch is exactly 1 / length and nothing clicks or folds back"""
    m = int(round(dur * SR)); P = S.size(n); a = S.begin(n)
    if n <= 9:
        i = int(round(a * SR)); k = int(round(P * SR)); q = song[i:i + k].copy(); f = min(96, k // 8); w = np.linspace(0, 1, f)[:, None]; tail = song[i + k:i + k + f]; q[:f] = q[:f] * w + tail * (1 - w) if k < m else q[:f]
        t = np.round(np.arange(m) % (P * SR)).astype(int) % k; return q[t]          # the turn comes where the arithmetic says, not where the rounded length does
    M = 4096; x = a + P * np.arange(M) / M; X = np.stack([np.interp(x * SR, np.arange(len(song)), song[:, c]) for c in (0, 1)], 1); X = X if n < 12 else np.repeat(X.mean(1, keepdims=True), 2, 1);          # the notes in the middle: left and right half out of step would vanish on a phone
    F = np.fft.rfft(X, axis=0) / M; f0 = 1 / P; t = np.arange(m) / SR; out = np.zeros((m, 2))
    for h in range(1, min(len(F), int(19500 / f0) + 1)): roll = 1 / (1 + (h * f0 / 2600) ** 2) * (h ** -2. if n > 13 else 1.); out += 2 * roll * (F[h][None] * np.exp(2j * np.pi * h * f0 * t)[:, None]).real
    return out


LEVEL = {10: -15, 11: -16, 12: -17, 13: -18, 14: -20, 15: -24, 16: -32, 17: -40, 18: -50, 19: -62}          # dB of the tones: down and down above 1 kHz


def make():
    song = S.pcm('master.ogg', S.START, S.WHOLE + .1); n = int(round(S.DUR * SR)); y = np.zeros((n, 2)); edge = [0, *S.CUT, S.SLAM]; r = np.random.default_rng(4); rows = []
    for k in range(20):
        i, j = int(round(edge[k] * SR)), int(round(edge[k + 1] * SR)); q = loop(k, (j - i) / SR, song); rms = lambda v: 20 * np.log10(np.sqrt((v ** 2).mean()) + 1e-12)
        if k in LEVEL: q = q * 10 ** ((LEVEL[k] - rms(q)) / 20)
        f = 144 if k < 10 else 480; w = np.linspace(0, 1, f)[:, None]
        if k: q[:f] *= w
        q[-f:] *= w[::-1]; y[i:j] += q; rows.append((k, edge[k], *S.label(k), round(rms(q), 1), round(float(np.abs(q).max()), 2)))
    fx = np.zeros((n, 2)); T = lambda s: np.arange(int(s * SR)) / SR
    from scipy.signal import butter, sosfilt
    bp = lambda x, a, b: sosfilt(butter(2, (a, b), 'band', fs=SR, output='sos'), x)
    def add(t, x, g, pan=0.): i = int(t * SR); x = x[:n - i]; fx[i:i + len(x), 0] += x * g * (1 - max(0, pan)); fx[i:i + len(x), 1] += x * g * (1 + min(0, pan))
    for k, t in enumerate(S.CUT):                                       # the knife: a breath of air, a knock on the board, a little steel
        q = T(.09); add(t - .09, bp(r.normal(0, 1, len(q)), 700, 4200) * (q / .09) ** 2, .05); q = T(.30); add(t, np.sin(2 * np.pi * (150 + 5 * k) * q) * np.exp(-q * 32) + .5 * bp(r.normal(0, 1, len(q)), 700, 2600) * np.exp(-q * 85) + .10 * (np.sin(2 * np.pi * 1730 * q) + .6 * np.sin(2 * np.pi * 2610 * q)) * np.exp(-q * 22), .34 if k < 10 else .24)
    t0 = S.SLAM - 1.25 * S.BEAT; q = T(.25); add(t0, np.sin(2 * np.pi * 95 * q) * np.exp(-q * 40) + .6 * bp(r.normal(0, 1, len(q)), 900, 5000) * np.exp(-q * 130), .20)          # the point is set down on the record like a needle,
    q = T(S.SLAM - t0 - .06); c = (r.random(len(q)) > .9994) * r.normal(0, 1, len(q)); add(t0 + .05, bp(c, 900, 7000) * 1.6 + bp(r.normal(0, 1, len(q)), 300, 5000) * .012, .5)          # which crackles for a moment
    i = int(round(S.SLAM * SR)); fx[i:] = 0; y = y + fx; full = S.pcm('master.ogg', S.START, S.MUSIC * S.BEAT); y[i:] = full[:n - i]; w = 96; y[i:i + w] *= np.linspace(0, 1, w)[:, None]; y[-240:] *= np.linspace(1, 0, 240)[:, None]
    head = np.abs(y[:i]).max(); y[:i] = np.where(np.abs(y[:i]) > .9, np.sign(y[:i]) * (.9 + .08 * np.tanh((np.abs(y[:i]) - .9) / .08)), y[:i]); return y, rows, head


if __name__ == '__main__':
    import sys, soundfile as sf
    y, rows, head = make(); sf.write(sys.argv[1], y, SR)
    for k, t, a, b, l, p in rows: print('%2d cuts  %6.3f s  %-12s %-40s %9.3f ms %10.1f samples  %6.1f dB  peak %.2f' % (k, t, a, b, S.size(k) * 1000, S.samples(k), l, p))
    for k in (20, 21): print('%2d cuts  %6.3f s  %-12s %-40s %9.4f ms %10.2f samples' % (k, S.CUT[k - 1], *S.label(k), S.size(k) * 1000, S.samples(k)))
    print('slam %.3f s, end %.3f s, %d frames, peak before the slam %.2f (before the limiter %.2f)' % (S.SLAM, S.DUR, S.N, np.abs(y[:int(S.SLAM * SR)]).max(), head))
