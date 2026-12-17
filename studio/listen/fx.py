"""What each retro device does to the song (style `listen`): numpy + scipy only, so it runs anywhere and is testable.

    y2 = fx.process('vinyl', y, sr, seed)          # y: (n, 2) float32 stereo; returns the same shape
    f, db = fx.curve('vinyl', sr)                  # the device's frequency response (its filters only), for the HUD

Each device is a chain of steps. The filters (EQ, band limits) are what the HUD draws; the rest is the character:
saturation (tanh drive), wow and flutter (a slowly varying delay read with linear interpolation), crackle and pops,
tape hiss, bit and sample-rate crush, mono, a small room. A section starts with the device's own sound where it has one
(the needle drop on vinyl, the click of a cassette, the tuning sweep of a radio). Levels are matched afterwards so a
device never jumps out much louder or quieter than the one before (the cut is the point, not a volume change)."""
import numpy as np
from scipy import signal as sg

# (filters, character) per device. filters: (kind, freq(s), order or gain dB, q) applied in order.
#   kind: 'hp'/'lp' butterworth, 'bp' band, 'peak' / 'lowshelf' / 'highshelf' RBJ biquads (gain dB, q)
DEVICES = {
    # 2026-12-16, Dylan on the first sample: "very close but the EQing needs to be stronger". Each device is now
    # unmistakable on its own: hard band limits, big boosts, audible noise, real distortion.
    'vinyl':    dict(filters=[('hp', 40, 3), ('lowshelf', 160, 3.0, 0.7), ('highshelf', 5000, -7.0, 0.7), ('lp', 10000, 6)],
                     drive=1.6, wow=(0.5, 0.0016), flutter=(0, 0), crackle=2.6, hiss=0.004, width=0.7, intro='needle'),
    'boombox':  dict(filters=[('hp', 200, 4), ('peak', 1100, 8.0, 0.7), ('peak', 2600, 4.0, 1.2), ('lp', 5000, 6)],
                     drive=6.0, clip=0.55, wow=(0, 0), flutter=(0, 0), crackle=0, hiss=0.006, width=0.0, room=(0.11, 0.25), intro='click'),
    'walkman':  dict(filters=[('hp', 120, 3), ('peak', 300, 2.0, 0.9), ('highshelf', 5000, -5.0, 0.7), ('lp', 9000, 6)],
                     drive=1.6, wow=(0.9, 0.0045), flutter=(8.0, 0.00035), crackle=0, hiss=0.03, width=1.0, intro='click'),
    'car':      dict(filters=[('lowshelf', 120, 10.0, 0.7), ('peak', 60, 4.0, 1.0), ('peak', 2500, -6.0, 0.8), ('lp', 6000, 8)],
                     drive=2.2, wow=(0.4, 0.0008), flutter=(0, 0), crackle=0, hiss=0.004, width=0.5, road=0.12, rain=0.025, intro='click'),
    'jukebox':  dict(filters=[('hp', 150, 4), ('peak', 900, 7.0, 0.8), ('peak', 2200, 3.0, 1.0), ('lp', 6000, 6)],
                     drive=2.2, wow=(0.3, 0.0006), flutter=(0, 0), crackle=0.8, hiss=0.0, width=0.0, room=(0.03, 0.6), intro='needle'),
    'handheld': dict(filters=[('hp', 400, 4), ('peak', 1600, 6.0, 1.0), ('lp', 4000, 8)],
                     drive=3.0, wow=(0, 0), flutter=(0, 0), crackle=0, hiss=0.0, width=0.0, crush=(4, 8000), buzz=0.012, intro=None),
    'radio':    dict(filters=[('hp', 320, 4), ('peak', 1200, 4.0, 0.9), ('lp', 3200, 6)],
                     drive=2.0, wow=(0, 0), flutter=(0, 0), crackle=0, hiss=0.022, width=0.0, fade=0.25, intro='tune'),
    'discman':  dict(filters=[('hp', 25, 2), ('highshelf', 9000, 1.5, 0.7)],
                     drive=1.0, wow=(0, 0), flutter=(0, 0), crackle=0, hiss=0.0, width=1.0, skip=2, intro=None),
    'tv':       dict(filters=[('hp', 90, 2), ('peak', 2000, 2.5, 0.9), ('lp', 9000, 4)],
                     drive=1.4, wow=(0.9, 0.0012), flutter=(0, 0), crackle=0, hiss=0.012, width=0.0, hum=0.006, intro=None),
    'phone':    dict(filters=[('hp', 300, 4), ('lp', 3400, 6), ('peak', 1800, 3.0, 1.0)],
                     drive=1.9, wow=(0, 0), flutter=(0, 0), crackle=0, hiss=0.004, width=0.0, crush=(8, 8000), intro=None),
    'gramophone': dict(filters=[('hp', 250, 4), ('peak', 1100, 6.0, 0.8), ('lp', 2800, 6)],
                       drive=1.8, wow=(0.7, 0.002), flutter=(0, 0), crackle=2.2, hiss=0.02, width=0.0, intro='needle'),
    'now':      dict(filters=[], drive=1.0, wow=(0, 0), flutter=(0, 0), crackle=0, hiss=0.0, width=1.0, intro=None),
}


def _biquad(kind, f0, gain, q, sr):
    """RBJ cookbook biquad as an sos row."""
    A = 10 ** (gain / 40); w = 2 * np.pi * f0 / sr; al = np.sin(w) / (2 * q); cw = np.cos(w)
    if kind == 'peak':
        b = [1 + al * A, -2 * cw, 1 - al * A]; a = [1 + al / A, -2 * cw, 1 - al / A]
    elif kind == 'lowshelf':
        s = 2 * np.sqrt(A) * al
        b = [A * ((A + 1) - (A - 1) * cw + s), 2 * A * ((A - 1) - (A + 1) * cw), A * ((A + 1) - (A - 1) * cw - s)]
        a = [(A + 1) + (A - 1) * cw + s, -2 * ((A - 1) + (A + 1) * cw), (A + 1) + (A - 1) * cw - s]
    else:                                                                          # highshelf
        s = 2 * np.sqrt(A) * al
        b = [A * ((A + 1) + (A - 1) * cw + s), -2 * A * ((A - 1) + (A + 1) * cw), A * ((A + 1) + (A - 1) * cw - s)]
        a = [(A + 1) - (A - 1) * cw + s, 2 * ((A - 1) - (A + 1) * cw), (A + 1) - (A - 1) * cw - s]
    b = np.array(b) / a[0]; a = np.array(a) / a[0]
    return np.r_[b, a][None]


def sos_of(device, sr):
    rows = []
    for spec in DEVICES[device]['filters']:
        kind = spec[0]
        if kind in ('hp', 'lp'):
            rows.append(sg.butter(spec[2], min(spec[1], sr * 0.45), 'highpass' if kind == 'hp' else 'lowpass', fs=sr, output='sos'))
        elif kind == 'bp':
            rows.append(sg.butter(spec[2], spec[1], 'bandpass', fs=sr, output='sos'))
        else:
            rows.append(_biquad(kind, spec[1], spec[2], spec[3], sr))
    return np.vstack(rows) if rows else None


def curve(device, sr=44100, n=96):
    """(frequencies, dB) of the device's filters on a log axis 30 Hz-16 kHz."""
    f = np.geomspace(30, 16000, n)
    sos = sos_of(device, sr)
    if sos is None: return f, np.zeros(n)
    _w, h = sg.sosfreqz(sos, worN=f, fs=sr)
    return f, 20 * np.log10(np.abs(h) + 1e-9)


def _delay(y, sr, d):
    """Read y at t - d(t) (d in seconds, per sample): wow and flutter."""
    n = len(y); idx = np.arange(n) - d * sr; idx = np.clip(idx, 0, n - 1)
    i0 = np.floor(idx).astype(int); fr = (idx - i0)[:, None]; i1 = np.minimum(i0 + 1, n - 1)
    return y[i0] * (1 - fr) + y[i1] * fr


def _crackle(n, sr, amt, r):
    """Vinyl surface: a bed of soft filtered noise and sparse clicks and pops."""
    out = np.zeros(n)
    k = int(n / sr * 14 * amt)                                                    # clicks a second
    pos = r.integers(0, n, k); amp = r.pareto(2.2, k) * 0.03 * amt
    out[pos] = amp * r.choice([-1, 1], k)
    pops = r.integers(0, n, max(1, int(n / sr * 0.8 * amt)))
    for p in pops:
        L = int(sr * r.uniform(0.002, 0.006)); seg = np.hanning(L) * r.uniform(0.05, 0.12) * amt
        out[p:p + L] += seg[:len(out[p:p + L])] * r.choice([-1, 1])
    out = sg.sosfilt(sg.butter(2, [800, 9000], 'bandpass', fs=sr, output='sos'), out)
    bed = sg.sosfilt(sg.butter(2, [300, 3000], 'bandpass', fs=sr, output='sos'), r.normal(0, 1, n)) * 0.0035 * amt
    return out + bed


def _room(y, sr, pre, decay, r):
    """A small room: noise-burst impulse response (pre-delay s, decay s), mixed low."""
    L = int(sr * decay * 1.5); t = np.arange(L) / sr
    ir = r.normal(0, 1, L) * np.exp(-t / (decay / 6.9)); ir[:int(pre * sr)] = 0; ir /= np.sqrt((ir ** 2).sum()) + 1e-9
    wet = np.stack([sg.fftconvolve(y[:, c], ir)[:len(y)] for c in range(y.shape[1])], 1)
    return y + wet * 0.35


def intro_sound(kind, sr, r):
    """The device's own first sound, laid over the start of its section."""
    if kind == 'needle':                                                          # a thud, then a soft run-in hiss
        L = int(sr * 0.35); t = np.arange(L) / sr
        thud = np.sin(2 * np.pi * 55 * t) * np.exp(-t * 28) * 0.35
        hiss = sg.sosfilt(sg.butter(2, [1500, 7000], 'bandpass', fs=sr, output='sos'), r.normal(0, 1, L)) * 0.03 * np.exp(-t * 6)
        return thud + hiss
    if kind == 'click':                                                           # a play key going down
        L = int(sr * 0.12); t = np.arange(L) / sr
        return (sg.sosfilt(sg.butter(2, [1200, 6000], 'bandpass', fs=sr, output='sos'), r.normal(0, 1, L)) * np.exp(-t * 90) * 0.5
                + np.sin(2 * np.pi * 180 * t) * np.exp(-t * 60) * 0.15)
    if kind == 'tune':                                                            # static and a whistle sweeping down into the station
        L = int(sr * 0.4); t = np.arange(L) / sr
        st = sg.sosfilt(sg.butter(2, [500, 4000], 'bandpass', fs=sr, output='sos'), r.normal(0, 1, L)) * 0.12 * (1 - t / t[-1])
        wh = np.sin(2 * np.pi * np.cumsum(3000 * np.exp(-t * 9) + 200) / sr) * 0.05 * (1 - t / t[-1])
        return st + wh
    return np.zeros(1)


def loud(y, sr):
    """Loudness, K-weighted like ITU-R BS.1770 / LUFS (pre-filter + RLB high-pass), as a linear RMS."""
    k = np.vstack([_biquad('highshelf', 1500, 4.0, 0.71, sr), sg.butter(2, 38, 'highpass', fs=sr, output='sos')])
    z = sg.sosfilt(k, np.asarray(y, np.float64), axis=0)
    return float(np.sqrt(np.mean(z ** 2) * (1 if z.ndim == 1 else z.shape[1])) + 1e-12)


def process(device, y, sr, seed=0, intro=True):
    """y: (n, 2) float -> (n, 2) float32, the stretch as heard on `device`."""
    D = DEVICES[device]; r = np.random.default_rng(seed); y = np.asarray(y, np.float64).copy(); n = len(y)
    if y.ndim == 1: y = np.stack([y, y], 1)
    ref_y = y.copy()
    if D.get('crush'):                                                            # sample-rate and bit crush (before the speaker)
        bits, rate = D['crush']; hold = max(1, int(round(sr / rate)))
        y = np.repeat(y[::hold], hold, axis=0)[:n]
        q = 2 ** (bits - 1); y = np.round(y * q) / q
    w = D.get('width', 1.0)
    m = y.mean(1, keepdims=True); y = m + (y - m) * w
    sos = sos_of(device, sr)
    if sos is not None: y = sg.sosfilt(sos, y, axis=0)
    wf, wd = D['wow']; ff, fd = D['flutter']
    if wd or fd:
        t = np.arange(n) / sr; ph = r.uniform(0, 6.28)
        d = wd * (1 + np.sin(2 * np.pi * wf * t + ph)) + fd * (1 + np.sin(2 * np.pi * ff * t + ph * 2)) + 0.0004 * wd / max(wd, 1e-9) * r.normal(0, 1) * 0
        y = _delay(y, sr, d)
    if D.get('room'): y = _room(y, sr, D['room'][0], D['room'][1], r)
    if D['drive'] > 1.0:
        g = D['drive']; pk = np.percentile(np.abs(y), 99.5) + 1e-9
        y = np.tanh(y / pk * g) / np.tanh(g) * pk
    if D.get('clip'):                                                             # a cheap amp driven into hard clipping
        c = D['clip'] * (np.percentile(np.abs(y), 99.5) + 1e-9); y = np.clip(y, -c, c)
        y = sg.sosfilt(sg.butter(4, 5500, 'lowpass', fs=sr, output='sos'), y, axis=0)   # through the same small speaker
    if D.get('fade'):                                                             # AM fading: the station breathing
        t = np.arange(n) / sr; y *= (1 - D['fade'] * (0.5 + 0.5 * np.sin(2 * np.pi * 0.35 * t + r.uniform(0, 6))))[:, None]
    if D.get('skip'):                                                             # a Discman skip: a few ms stuck, repeating
        for _ in range(D['skip']):
            p = int(r.uniform(0.35, 0.85) * n); L = int(sr * r.uniform(0.07, 0.11)); reps = int(r.integers(3, 6))
            if p + L * reps < n:
                chunk = y[p:p + L].copy(); env = np.ones(L); env[:64] = np.linspace(0, 1, 64); env[-64:] = np.linspace(1, 0, 64)
                for k in range(reps): y[p + k * L:p + (k + 1) * L] = chunk * env[:, None]
    # levels: matched in loudness (K-weighted, as LUFS) to the untouched stretch, then the noises on top
    y *= loud(ref_y, sr) / (loud(y, sr) + 1e-9)
    if D['crackle']: c = _crackle(n, sr, D['crackle'], r); y += c[:, None] * (np.array([1.0, 0.9])[None] if w else 1)
    if D['hiss']:
        h = sg.sosfilt(sg.butter(1, 2500, 'highpass', fs=sr, output='sos'), r.normal(0, 1, (n, 2)), axis=0) * D['hiss']
        y += h if w else h.mean(1, keepdims=True)
    if D.get('hum'): t = np.arange(n) / sr; y += (np.sin(2 * np.pi * 60 * t) + 0.5 * np.sin(2 * np.pi * 120 * t))[:, None] * D['hum']
    if D.get('rain'):                                                             # rain on the roof: a hiss of drops
        rn = r.normal(0, 1, n) * (r.random(n) < 0.02) * 3 + r.normal(0, 0.3, n)
        y += sg.sosfilt(sg.butter(2, [1500, 7000], 'bandpass', fs=sr, output='sos'), rn)[:, None] * D['rain']
    if D.get('buzz'):                                                             # the speaker buzzing on the loud bits
        t = np.arange(n) / sr; env = np.abs(y).mean(1); env = np.convolve(env, np.ones(441) / 441, 'same')
        y += (np.sign(np.sin(2 * np.pi * 120 * t)) * env / (env.max() + 1e-9) * D['buzz'])[:, None]
    if D.get('road'): y += sg.sosfilt(sg.butter(2, 180, 'lowpass', fs=sr, output='sos'), r.normal(0, 1, (n, 1)), axis=0) * D['road'] * 6
    if intro and D.get('intro'):
        s = intro_sound(D['intro'], sr, r); L = min(len(s), n); y[:L] += s[:L, None]
        if D['intro'] == 'needle': y[:int(sr * 0.06)] *= np.linspace(0, 1, int(sr * 0.06))[:, None] ** 2
    if np.abs(y).max() > 0.98 and device != 'now': y = np.tanh(y)                           # a soft limiter, not a hard clip
    return np.clip(y, -1, 1).astype(np.float32)


def bands(y, sr, fps, n_frames, nb=8):
    """Per video frame: nb log-spaced band levels 0..1 of y (mono), each normalised to its own 95th percentile so that
    every band moves (lows and highs alike), plus the frame's loudness 0..1."""
    m = y.mean(1) if y.ndim > 1 else y; hop = sr / fps; N = 2048
    edges = np.geomspace(40, 14000, nb + 1); fr = np.fft.rfftfreq(N, 1 / sr); win = np.hanning(N)
    B = np.zeros((n_frames, nb)); R = np.zeros(n_frames)
    for i in range(n_frames):
        c = int(i * hop); seg = m[max(0, c - N // 2):c + N // 2]
        if len(seg) < N: seg = np.pad(seg, (0, N - len(seg)))
        S = np.abs(np.fft.rfft(seg * win))
        for b in range(nb): B[i, b] = S[(fr >= edges[b]) & (fr < edges[b + 1])].mean()
        R[i] = np.sqrt(np.mean(m[int(i * hop):int((i + 1) * hop)] ** 2)) if int(i * hop) < len(m) else 0
    B = np.log1p(B * 50); B /= np.percentile(B, 95, axis=0, keepdims=True) + 1e-9
    return np.clip(B, 0, 1), np.clip(R / (np.percentile(R, 97) + 1e-9), 0, 1)
