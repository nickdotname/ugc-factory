"""The sound of a little story: its own small noises, made here, then the song, whole and untouched, from the film's DROP."""
import subprocess
import numpy as np, soundfile as sf
SR = 48000


def noise_of(kind, x, rg):
    t = lambda d: np.arange(int(d * SR)) / SR; sq = lambda f, q: np.sign(np.sin(2 * np.pi * f * q)); lp = lambda y, a: __import__('scipy.signal', fromlist=['x']).lfilter([1 - a], [1, -a], y)
    if kind == 'hum': q = t(x); return .05 * (np.sin(2 * np.pi * 55 * q) + .5 * np.sin(2 * np.pi * 82.5 * q) + .3 * np.sin(2 * np.pi * 110.4 * q)) * (1 + .3 * np.sin(2 * np.pi * .4 * q)) * np.minimum(1, q / .3) + .012 * lp(rg.normal(size=len(q)), .97) * 6
    if kind == 'type': return np.concatenate([np.concatenate([.05 * sq(620 + 40 * (i % 3), t(.012)), np.zeros(SR // 30 - int(.012 * SR))]) for i in range(x)])
    if kind == 'move': q = t(.09); return .14 * sq(520 if x == 0 else 780, q) * np.exp(-30 * q)
    if kind == 'press': return np.concatenate([.16 * sq(f, t(.055)) * np.exp(-14 * t(.055)) for f in (660, 990, 1320)])
    if kind == 'coin': return .10 * np.concatenate([sq(988, t(.05)), sq(1319, t(.18)) * np.exp(-14 * t(.18))])
    if kind == 'pause': return np.concatenate([.15 * sq(f, t(.07)) * np.exp(-10 * t(.07)) for f in (990, 660)])
    if kind == 'room': q = t(x); return .035 * lp(rg.normal(size=len(q)), .985) * 9 + .010 * np.sin(2 * np.pi * 60 * q) + .006 * np.sin(2 * np.pi * 120 * q)
    if kind == 'step': q = t(.16); return .30 * lp(rg.normal(size=len(q)), .93) * np.exp(-34 * q) * 3 + .20 * np.sin(2 * np.pi * 92 * q) * np.exp(-26 * q)
    if kind == 'keys': return sum(np.pad(.05 * np.sin(2 * np.pi * f * t(.12)) * np.exp(-30 * t(.12)), (int(d * SR), int((.4 - d) * SR))) for f, d in ((4200, 0), (5300, .05), (3900, .13), (6100, .19), (4700, .30)))
    if kind == 'clunk': q = t(.7); return .55 * np.sin(2 * np.pi * 58 * q) * np.exp(-9 * q) + .30 * lp(rg.normal(size=len(q)), .8) * np.exp(-22 * q)
    if kind == 'buzz': q = t(x); return .06 * sq(120, q) * (np.sin(2 * np.pi * 9.3 * q) > .2) * np.minimum(1, (x - q) / .02)
    if kind == 'whisper': q = t(x); return .16 * np.diff(rg.normal(size=len(q)), prepend=0) * (.35 + .65 * np.abs(np.sin(2 * np.pi * 3.4 * q))) * np.sin(np.pi * q / x)
    raise KeyError(kind)


def make(M, song, wav):
    n = int(M.N / M.FPS * SR); y = np.zeros(n + 4 * SR); rg = np.random.default_rng(1)
    def put(L): 
        for t, k, x in L: v = noise_of(k, x, rg); i = int(t * SR); y[i:i + len(v)] += v[:max(0, len(y) - i)]
    put(M.SOUNDS); d = int(M.DROP * SR); f = int(.02 * SR); y[d - f:d] *= np.linspace(1, 0, f); y[d:] = 0; put(M.AFTER)
    cut = getattr(M, 'CUT', M.END); L = cut - M.DROP; s = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.4f' % M.S_IN, '-t', '%.4f' % L, '-i', song, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, 'f4').reshape(-1, 2) * .86
    o = np.stack([y, y], 1)[:n + SR] * .9; e = np.ones(len(s)); e[:80] = np.linspace(0, 1, 80); k = int(.04 * SR); e[-k:] = np.linspace(1, 0, k); m = min(len(s), len(o) - d); o[d:d + m] += (s * e[:, None])[:m]; sf.write(wav, np.clip(o[:n], -.97, .97), SR, subtype='PCM_24')
