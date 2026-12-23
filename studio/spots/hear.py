"""What the flight sounds like (sonic.dancer's `spots`). The song plays from loudspeakers that stand in the set; at some three
points a second along the camera's way tracer.c sends rays through the place (its walls, doors and floors with their real
absorption and transmission) and says how much of each loudspeaker arrives, when, in which octave and at which ear. That
becomes an impulse response a side, the song goes through each, and the results are blended as the camera moves: nothing is a preset.

Four liberties: the time the sound needs to cross the room is taken out (or the picture would be off the beat);
the difference in loudness between far and near is squeezed (SQUEEZE), or the far end is silent on a phone; the tail is noise
shaped by the rays' energy, not single echoes; the bass gets its own overtones where only bass is left (mix.small), for phones."""
import math, os, subprocess
import numpy as np, soundfile as sf
from scipy import signal
import rays
HERE = os.path.dirname(os.path.abspath(__file__)); STUDIO = os.path.dirname(HERE); SR = 44100
BANDS = np.array([63, 125, 250, 500, 1000, 2000, 4000, 8000.]); AIR = [0, .0001, .0003, .0006, .001, .0023, .0068, .024]; SHADE = [0, .05, .14, .30, .55, .72, .84, .90]
ALIKE = [.995, .98, .90, .60, .25, 0, 0, 0]
SQUEEZE, FLOOR = .34, -10.0
db = lambda x: 10 * np.log10(np.maximum(x, 1e-12))


def mesh(rects):
    P, I, A, T, S = [], [], [], [], []
    for r in rects:
        o, u, v = (np.array(r[k], float) for k in 'ouv'); n = len(P); P += [o, o + u, o + u + v, o + v]; I += [[n, n + 1, n + 2], [n, n + 2, n + 3]]; A += [r['ab']] * 2; T += [r['tr']] * 2; S += [r['sc']] * 2
    return np.array(P), np.array(I), np.array(A), np.array(T), np.array(S)


def song(song_dir, t0, dur):
    """The master (n x 2) and its drums taken out of it with the drum stem as a mask (the stems are 22 kHz mono: fine as a map, not to listen to)."""
    import pagetake as PT
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.4f' % t0, '-t', '%.4f' % dur, '-i', PT.master_of(song_dir), '-ar', str(SR), '-ac', '2', '-f', 'f32le', '-'], capture_output=True, check=True).stdout; y = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64); n = int(dur * SR); y = np.pad(y, ((0, max(0, n - len(y))), (0, 0)))[:n]
    off = float(PT.song_of(song_dir).get('stems_start_sec') or 0); Z = {}; f, _, Y = signal.stft(y.T, SR, nperseg=2048, noverlap=1536)
    for s in ('Drums', 'Bass', 'Vocals', 'Other'):
        p = os.path.join(song_dir, 'stems', s + '.ogg'); sr = sf.info(p).samplerate; a = max(0, int((t0 - off) * sr)); x = sf.read(p, start=a, stop=a + int(dur * sr), always_2d=True)[0].mean(1) if a < sf.info(p).frames else np.zeros(1); x = signal.resample_poly(x, SR, sr); x = np.pad(x, (0, max(0, n - len(x))))[:n]; Z[s] = np.abs(signal.stft(x, SR, nperseg=2048, noverlap=1536)[2]) ** 2
    T = sum(Z.values()); m = np.where(T > 1e-9, Z['Drums'] / (T + 1e-12), .3);                      # where a song's stems stop short: a share of everything
    hi = f > 9500; m[hi] = m[(f > 6500) & (f < 9500)].mean(0); d = signal.istft(Y * m[None], SR, nperseg=2048, noverlap=1536)[1].T; return y, np.pad(d, ((0, max(0, n - len(d))), (0, 0)))[:n].mean(1)


def voices(dur, rng, layers=44):
    """A room full of people talking: short cuts of the album's own vocal stems, each at its own speed, dozens at once."""
    root = os.path.join(STUDIO, 'songs'); src = []
    for s in sorted(os.listdir(root)):
        p = os.path.join(root, s, 'stems', 'Vocals.ogg')
        if os.path.exists(p): i = sf.info(p); a = int(i.frames * .3); src.append(signal.resample_poly(sf.read(p, start=a, stop=min(i.frames, a + 40 * i.samplerate), always_2d=True)[0].mean(1), SR, i.samplerate))
    src = [x for x in src if np.sqrt((x ** 2).mean()) > .01]; n = int(dur * SR); out = np.zeros(n + SR * 2)
    for _ in range(layers):
        at = -rng.integers(0, SR)
        while at < n:
            x = src[rng.integers(len(src))]; L = int(rng.uniform(.25, .9) * SR); a = rng.integers(0, len(x) - 2 * L); k = rng.uniform(.8, 1.4); g = np.interp(np.arange(L) * k, np.arange(2 * L), x[a:a + 2 * L]); q = np.sqrt((g ** 2).mean())
            if q > .004 and at >= 0: g = g / q * signal.windows.tukey(L, .4) * rng.uniform(.4, 1); out[at:at + L] += g[:max(0, len(out) - at)]
            at += int(L * rng.uniform(.6, 1.6))
    out = out[:n]; b = signal.butter(2, [180, 5200], 'band', fs=SR, output='sos'); out = signal.sosfilt(b, out); return out / np.sqrt((out ** 2).mean())


def cheer(dur, at, rng, n=26):
    """Whoops: single voices sliding up and down, scattered around the moments `at`."""
    y = np.zeros(int(dur * SR) + 3 * SR); t = np.arange(int(1.5 * SR)) / SR
    for a in at:
        for _ in range(n):
            L = rng.uniform(.5, 1.3); u = np.clip(t / L, 0, 1); f0 = rng.choice([190, 260, 340, 430]) * rng.uniform(.9, 1.1); f = f0 * (1 + rng.uniform(.35, .8) * np.sin(np.pi * u ** rng.uniform(.6, 1.3))) * (1 + .012 * np.sin(2 * np.pi * 5.5 * t)); ph = 2 * np.pi * np.cumsum(f) / SR; x = sum(np.sin(k * ph) * np.exp(-((k * f - 780) / 520) ** 2) + .35 * np.sin(k * ph) * np.exp(-((k * f - 2500) / 700) ** 2) for k in range(1, 12)); x = (x + .04 * rng.normal(size=len(t))) * np.sin(np.pi * u) ** .6 * (u < 1); i = max(0, int((a + rng.normal(.25, .35)) * SR)); s = y[i:i + len(x)]; s += x[:len(s)] * rng.uniform(.3, 1)
    y = y[:int(dur * SR)]; return y / (np.abs(y).max() + 1e-9)


def minphase(g, n=4096):
    """An impulse response with these gains in the eight octaves (amplitude), the short way round (no pre-ring)."""
    f = np.fft.rfftfreq(n, 1 / SR); m = np.exp(np.interp(np.log2(np.maximum(f, 20)), np.log2(BANDS), np.log(np.maximum(g, 1e-5)))); m = np.concatenate([m, m[-2:0:-1]]); c = np.fft.ifft(np.log(m)).real; w = np.zeros(n); w[0] = w[n // 2] = 1; w[1:n // 2] = 2; return np.fft.ifft(np.exp(np.fft.fft(c * w))).real[:n // 2]


def noises(k, rng, n):
    """The tail's own noise, one an ear, a source and an octave; the same at every point, so that the tail glides as the camera moves."""
    F = np.fft.rfftfreq(n, 1 / SR); lf = np.log2(np.maximum(F, 10)); out = np.zeros((k, 2, 8, n), np.float32)
    for b in range(8):
        w = np.clip(1 - np.abs(lf - np.log2(BANDS[b])), 0, 1); w = np.sin(np.pi / 2 * w); w = np.where((b == 0) & (F < 63), np.clip((F - 25) / 30, 0, 1), w); w = np.where((b == 7) & (F > 8000), 1.0, w)
        for s in range(k):
            q = [np.fft.irfft(np.fft.rfft(rng.normal(size=n)) * w, n) for _ in range(3)]; c = ALIKE[b]                       # low notes reach both ears alike
            for e in (0, 1): x = c * q[2] + math.sqrt(1 - c * c) * q[e]; out[s, e, b] = x                 # white noise cut into octaves, so that energy per hertz matches the straight sound's
    return out


def trace(place, cam, door, step, rays_n=3000, dt=.004, nb=520):
    """Energy at every listening point: (points, sources, ear, band, time), what is left of the straight line, the points."""
    at = np.arange(0, len(cam) + step - 1, step).clip(0, len(cam) - 1); S = np.array([[*s[2], *(np.array(s[3]) / np.linalg.norm(s[3]))] for s in place['sources']]); DR = np.array([s[4] for s in place['sources']]); Hs, Ds = [], []
    d = cam[:, 3:6] - cam[:, :3]; right = np.cross(d, [0, 1, 0]); right /= np.linalg.norm(right, axis=1, keepdims=True); groups = []
    for i in at: q = round(float(door[i]), 2); (groups[-1][1].append(i) if groups and groups[-1][0] == q else groups.append((q, [i])))
    for q, idx in groups:
        P, I, A, T, C = mesh(place['rooms'](q)); H, D = rays.rir(P, I, A, T, C, AIR, SHADE, cam[idx, :3], right[idx], S, DR, rays_n, 70, dt, nb); Hs.append(H); Ds.append(D)
    return np.concatenate(Hs), np.concatenate(Ds), at, S, right, dt


def responses(place, tr, cam, k, noise, n):
    """Impulse responses at point k: (sources, 2, n)."""
    H, D, at, S, right, dt = tr; i = at[k]; L = cam[i, :3]; out = np.zeros((len(S), 2, n), np.float32); d = S[:, :3] - L; r = np.linalg.norm(d, axis=1); first = r[[s[0][:5] != 'crowd' for s in place['sources']]].min() / 343; tb = np.arange(n) / SR
    for s in range(len(S)):
        for e in (0, 1):
            h = H[k, s, e]; x = (tb + first) / dt - .5; j = np.clip(x.astype(int), 0, h.shape[1] - 2); u = (x - j).clip(0, 1); amp = np.sqrt(np.maximum(0, (h[:, j] * (1 - u) + h[:, j + 1] * u) / (dt * SR))); out[s, e] = (noise[s, e] * amp).sum(0)
            si = float(d[s] @ right[i]) / max(r[s], .3); g = np.sqrt(D[k, s]) / max(r[s], 1.0) * np.sqrt(np.maximum(0, 1 + (1 if e else -1) * np.array(SHADE) * si)) * np.exp(-np.array(AIR) * r[s] / 2); lag = int(round((r[s] / 343 - first + .00033 * (1 - (1 if e else -1) * si)) * SR)); m = minphase(g); lag = max(0, lag)
            if lag < n: m = m[:n - lag]; out[s, e, lag:lag + len(m)] += m
        out[s] *= 10 ** (place['sources'][s][5] / 20)
    return out


def through(place, cam, door, feeds, step=8, rays_n=3000, seed=1):
    """All loudspeakers through the place along the flight: {source: n x 2}, and the trace (for measuring)."""
    n = len(next(iter(feeds.values()))); tr = trace(place, cam, door, step, rays_n); N = int(.004 * 520 * SR); noise = noises(len(place['sources']), np.random.default_rng(seed), N); at = np.round(tr[2] / 30 * SR).astype(int); at[-1] = max(at[-1], n); out = {s[0]: np.zeros((n, 2)) for s in place['sources']}; X = {s[0]: feeds[s[1]] for s in place['sources']}
    for k in range(len(at)):
        a = at[k - 1] if k else at[0]; b = at[k + 1] if k < len(at) - 1 else at[k]; b = min(b, n)
        if b <= a: continue
        ir = responses(place, tr, cam, k, noise, N); t = np.arange(a, b); w = np.interp(t, [a, at[k], b] if a < at[k] < b else [a, b], [0, 1, 0] if a < at[k] < b else ([1, 0] if at[k] <= a else [0, 1])); w = np.sin(np.pi / 2 * w) ** 2; s0 = max(0, a - N); M = 2 ** int(np.ceil(np.log2(b - s0 + N)))
        for j, s in enumerate(place['sources']):
            Fx = np.fft.rfft(X[s[0]][s0:b], M)
            for e in (0, 1): out[s[0]][a:b, e] += np.fft.irfft(Fx * np.fft.rfft(ir[j, e], M), M)[a - s0:b - s0] * w
    return out, tr


def kweight(x): b, a = signal.butter(1, 90, 'high', fs=SR); y = signal.lfilter(b, a, x, axis=0); s = signal.butter(1, 1700, 'high', fs=SR, output='sos'); return y + .58 * signal.sosfilt(s, y, axis=0)


def level(x, sec=.9): k = int(sec * SR / 3); p = (kweight(x) ** 2).sum(1); [p := np.convolve(np.pad(p, k // 2, 'edge'), np.ones(k) / k, 'valid')[:len(x)] for _ in range(2)]; return db(p)


def squeeze(wet, dry):
    """Far is quieter than near, but by a third of what it really is. Gain per sample."""
    a = level(wet)[::441]; b = level(dry)[::441]; g = a - b; k = 81; g = np.convolve(np.pad(g, k // 2, 'edge'), np.ones(k) / k, 'valid'); top = np.percentile(g, 90); want = np.maximum(FLOOR, (g - top) * SQUEEZE); return np.interp(np.arange(len(wet)), np.arange(len(g)) * 441, 10 ** ((want - g) / 20)), g - top, want


def finish(x, lufs=-14.0, peak=-1.2):
    """To Instagram's loudness, peaks held by a look-ahead limiter; the last samples lead back to the first."""
    from subprocess import run, PIPE
    def meas(y): r = run(['ffmpeg', '-hide_banner', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'ebur128=peak=true', '-f', 'null', '-'], input=y.astype(np.float32).tobytes(), stderr=PIPE, stdout=PIPE).stderr.decode().split('Summary:')[-1]; import re; return float(re.search(r'I:\s+(-?[\d.]+) LUFS', r).group(1)), float(re.search(r'Peak:\s+(-?[\d.]+|-inf) dBFS', r).group(1)), r
    from scipy.ndimage import maximum_filter1d
    g = 0.0
    for _ in range(4):
        y = x * 10 ** (g / 20); c = 10 ** ((peak - .4) / 20); up = np.abs(signal.resample_poly(y, 2, 1, axis=0)).max(1); m = np.maximum(up[::2], up[1::2])[:len(y)]; w = int(.005 * SR); q = np.minimum(1, c / np.maximum(maximum_filter1d(m, 2 * w + 1), 1e-9)); q = np.convolve(np.pad(q, w, 'edge'), np.hanning(2 * w + 1) / np.hanning(2 * w + 1).sum(), 'valid'); y = y * q[:, None]; L, P, _r = meas(y)
        if abs(L - lufs) < .15: break
        g += (lufs - L) * 1.1
    return y, L, P
