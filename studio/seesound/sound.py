"""The sound of "how late is the copy?" (style seesound, film late): one guitar, one box, one question.

Nothing here is an effect plug-in. Every effect is the same line of code, `late`: the guitar again, a little later. How much later is d(t).
Reverb is that line 8,192 times (a sparse random impulse response, "velvet noise": about 1,500 to 2,000 copies a second already sound smooth,
arxiv.org/abs/2403.20090). Delay ranges (Fiore, The Science of Sound, 13.1, phys.libretexts.org): flanging "about 1 to 10 milliseconds",
chorus "20 to 30", echo "a few hundred or more", reverb "a collection of complex echoes, each with some filtering".

The guitar is the real dry take the song was built on (13.714 s, eight bars at 140), which is not in this public repo: CQ_GUITAR names the file.
Without it the left side of the record's own opening is used (the guitar is alone there for 16 bars).
The band comes in on bar 17 of the record (27.4286 s) and so it does here: from T_BAND on the sound is the master and nothing else."""
import os
import numpy as np
SR = 44100; BEAT = 60 / 140; BAR = 4 * BEAT
HOOK = (0., 2 * BEAT, 4 * BEAT, 6 * BEAT)          # chorus | echo | reverb | the guitar alone
T_COPY, T_FLANGE, T_CHORUS, T_SLAP, T_ECHO, T_HALL, T_STOP2, T_BAND, T_END = [b * BAR for b in (3, 4, 6, 8, 10, 12, 15, 16, 20)]
T_STOP1 = T_ECHO + 2.745                            # the guitar is cut where the take itself is quiet; its copy plays on alone
SLAP, ECHO, HOOK_ECHO = BEAT / 4, 2 * BEAT, .75 * BEAT
COPIES = 8192; DOUBLINGS = 13; HALL_LEN, RT60 = 3.0, 3.6
# the knob: (seconds, ms); in between it moves smoothly on a log scale
KNOB = [(0, 20.), (.80, 20.), (.92, HOOK_ECHO * 1e3), (2.45, HOOK_ECHO * 1e3), (3.35, .1), (T_FLANGE, .1), (T_FLANGE + .55, 1.), (T_FLANGE + 1.55, 6.), (T_FLANGE + 2.65, .8), (T_CHORUS - .12, 4.),
        (T_CHORUS + .45, 20.), (T_SLAP - .02, 20.), (T_SLAP + .42, SLAP * 1e3), (T_ECHO - .02, SLAP * 1e3), (T_ECHO + .50, ECHO * 1e3), (T_END - 1.7, ECHO * 1e3), (T_END - .25, 20.), (T_END, 20.)]      # under the band it turns home, to where the film begins


def smooth(t, a, b):
    u = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1); return u * u * u * (u * (6 * u - 15) + 10)


def knob(t):
    """What the big knob says, in ms, at film time t."""
    t = np.asarray(t, float); out = np.full(t.shape, KNOB[0][1])
    for (a, x), (b, y) in zip(KNOB, KNOB[1:]): out = np.where(t >= a, np.exp(np.log(x) + (np.log(y) - np.log(x)) * smooth(t, a, b)), out)
    return out


def drift(t):
    """Chorus: the 20 ms wander by 2.5 either way (what makes it shimmer and not just hollow)."""
    return 2.5 * np.sin(2 * np.pi * .75 * (np.asarray(t, float) - T_CHORUS)) * (smooth(t, T_CHORUS + .4, T_CHORUS + .9) * (1 - smooth(t, T_SLAP - .35, T_SLAP - .02)) + (np.asarray(t) < HOOK[1]))


def copies(t):
    """How many copies there are: 1, then twice as many on every beat, 8,192 on the beat where the guitar stops."""
    return int(2 ** np.clip(np.floor((t - T_HALL) / BEAT + 1e-6) + 1, 0, DOUBLINGS))


def late(x, d, half=16):
    """x, d seconds late (d: one number a sample, any fraction of a sample): windowed-sinc interpolation, so a moving d never clicks."""
    n = np.arange(len(d)); p = n - d * SR; i = np.floor(p).astype(int); f = p - i; out = np.zeros(len(d))
    for k in range(-half + 1, half + 1):
        u = f - k; w = np.sinc(u) * np.cos(np.pi * np.clip(u / (2 * half), -.5, .5)) ** 2; j = i + k; ok = (j >= 0) & (j < len(x)); out[ok] += x[j[ok]] * w[ok]
    return out


def taps():
    """8,192 copies in the order they join: (seconds late, how loud with sign, left or right). The first is the echo that is already there."""
    r = np.random.RandomState(7); u = (np.arange(COPIES) * .6180339887 + .37) % 1; d = .021 + (HALL_LEN - .021) * u ** 1.35; d += r.uniform(0, .0006, COPIES); g = 10 ** (-3 * d / RT60) * r.choice([-1, 1], COPIES); s = r.uniform(-.85, .85, COPIES)
    d[0], g[0], s[0] = ECHO, 10 ** (-3 * ECHO / RT60), 0.; return d, g, s


def dull(x, hz):
    from scipy.signal import butter, sosfiltfilt
    return sosfiltfilt(butter(1, hz, fs=SR, output='sos'), x)


def guitar(slug_dir, n):
    """The dry guitar for the length of the film, looped on the bar, in the record's own tone."""
    import soundfile as sf
    from scipy.signal import welch, firwin2, fftconvolve
    from math import gcd
    m, sr = sf.read(os.path.join(slug_dir, 'master.ogg'), always_2d=True); assert sr == SR; L = round(8 * BAR * SR); f = os.environ.get('CQ_GUITAR')
    if f:
        z, sr = sf.read(f, always_2d=True); assert sr == SR and len(z) == L, 'the take is eight bars at 44.1 kHz'; z = z[:, 0]
        q, a = welch(z, SR, nperseg=8192); _, b = welch(m[:L, 0], SR, nperseg=8192); lq = np.log(q + 1); g = np.linspace(np.log(60), np.log(16000), 40); W = np.exp(-.5 * ((lq[:, None] - g) / .28) ** 2)
        db = 10 * np.log10((W * b[:, None]).sum(0) / (W * a[:, None]).sum(0)); db = np.clip(db - np.interp(np.log(300), g, db), -9, 6); fr = np.r_[0, np.exp(g), SR / 2]; h = firwin2(4097, fr / (SR / 2), 10 ** (np.r_[db[0], db, db[-1]] / 20)); zz = np.r_[z[-4096:], z, z[:4096]]; z = fftconvolve(zz, h, 'same')[4096:4096 + L]
    else: z = m[:L, 0]
    k = round(.004 * SR); w = np.ones(L); w[:k] = np.linspace(0, 1, k); w[-k:] = w[:k][::-1]; z = z * w; return np.resize(z / np.sqrt(np.mean(z ** 2)) * .1, n)


def build(slug_dir):
    """dict: dry (what the guitar plays), wet (the copies), mix (n, 2) what is heard; all from the same arrays the scope draws."""
    import soundfile as sf
    from scipy.signal import fftconvolve
    n = round(T_END * SR); t = np.arange(n) / SR; S = lambda a, b=.02: smooth(t, a, a + b); on = lambda a, b, i=.03, o=.03: S(a, i) * (1 - S(b - o, o)); g = guitar(slug_dir, n)
    g = g * (1 - S(T_STOP1, .05) * (1 - S(T_HALL - .012, .012))) * (1 - S(T_STOP2 - .03, .06))
    # one copy, five delays: (its delay, when it is heard). Between far delays the old copy fades as the new one comes; small moves are one moving delay.
    d1 = (knob(np.minimum(t, T_SLAP - .02)) + drift(t)) / 1e3; moving = 1 - .72 * on(T_SLAP - .02, T_SLAP + .5, .08, .12)
    wet = late(g, np.where(t < 3.3, .020 + drift(t) / 1e3, d1)) * (on(-1, HOOK[1], .01, .05) + on(T_COPY, T_SLAP + .24, .25, .14))
    wet += .85 * late(g, np.full(n, HOOK_ECHO)) * on(HOOK[1], HOOK[2] + .02, .03, .08) + .85 * late(g, np.full(n, SLAP)) * on(T_SLAP + .10, T_ECHO + .34, .14, .16)
    one = late(g, np.full(n, ECHO)) * on(T_ECHO + .18, T_BAND, .16, .13)
    # the hall: groups of copies, each group as big as all before it, one a beat
    d, a, pan = taps(); K = round((HALL_LEN + .01) * SR); W = np.zeros((n, 2)); env = [S(T_HALL + k * BEAT - .05, .15) for k in range(DOUBLINGS)]
    power = [np.sum(a[:2 ** k] ** 2) for k in range(DOUBLINGS + 1)]; p = power[0] + sum(e * (power[k + 1] - power[k]) for k, e in enumerate(env)); level = (.85 + .75 * S(T_HALL, DOUBLINGS * BEAT)) / np.sqrt(p)
    def cloud(x, lo, hi):
        out = np.zeros((n, 2))
        for q, hz in enumerate((8000, 6000, 4300, 3000)):
            j = np.arange(lo, hi)[(np.minimum(d[lo:hi] / HALL_LEN * 4, 3.999)).astype(int) == q]
            if not len(j): continue
            h = np.zeros((K, 2)); i = np.round(d[j] * SR).astype(int); np.add.at(h[:, 0], i, a[j] * np.sqrt((1 - pan[j]) / 2)); np.add.at(h[:, 1], i, a[j] * np.sqrt((1 + pan[j]) / 2)); y = dull(x, hz)
            for c in (0, 1): out[:, c] += fftconvolve(y, h[:, c])[:n]
        return out * np.sqrt(2)
    for k, e in enumerate(env): W += cloud(g, 2 ** k, 2 ** (k + 1)) * (e * level)[:, None]
    one = one * np.where(t > T_HALL, level * a[0], .85); hook = cloud(g * on(HOOK[2] - .02, HOOK[3], .04, .10), 0, COPIES) / np.sqrt(power[-1]) * 1.5 * (1 - S(HOOK[3] + .3, 1.1))[:, None]
    W = (W + hook) * (1 - S(T_BAND - .10, .095))[:, None] + (wet + one)[:, None]
    raw = g[:, None] + W; edges = [0., HOOK[1], HOOK[2], HOOK[3], T_COPY, T_FLANGE, T_CHORUS, T_SLAP, T_ECHO, T_STOP1, T_HALL, T_STOP2]      # every part of the demonstration equally loud: one gain for guitar and copies alike
    lv = [-10 * np.log10(np.mean(raw[int(a * SR):int(b * SR)] ** 2) + 1e-9) for a, b in zip(edges, edges[1:])]; lv = [v + w for v, w in zip(lv, (-17.5, -17.5, -17, -18, -18, -17.5, -17.5, -17.5, -17.5, -17.8, -17.5))]; lv[9] = lv[8]
    gain = np.full(n, lv[0])
    for e, v in zip(edges[1:-1], lv[1:]): q = S(e - .06, .12); gain = gain * (1 - q) + v * q
    mix = raw * 10 ** (gain / 20)[:, None]
    m, _ = sf.read(os.path.join(slug_dir, 'master.ogg') if not os.environ.get('CQ_MASTER') else os.environ['CQ_MASTER'], always_2d=True); m = m[:n] * S(T_BAND - .006, .005)[:, None]
    out = mix * (1 - S(T_BAND - .02, .018))[:, None]; pk = np.abs(out).max(); out *= min(1, .84 / pk); band = m; end = (1 - S(T_END - .010, .009))[:, None]
    return dict(dry=g, wet=W, gain=10 ** (gain / 20), mix=(out + band) * end, band=band, t=t, peak=pk)


def mark(s):
    """The guitar's loudness in 64 steps: which recording this is. The pictures carry it, so they are never put under another one."""
    return [round(float(np.sqrt(np.mean(q ** 2))), 4) for q in np.array_split(s['dry'], 64)]


if __name__ == '__main__':
    import sys, soundfile as sf
    s = build(sys.argv[1]); sf.write(sys.argv[2], s['mix'], SR, subtype='PCM_24'); print('peak of the guitar part before trim %.2f, of all %.3f' % (s['peak'], np.abs(s['mix']).max()))
