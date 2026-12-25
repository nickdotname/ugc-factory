"""The sound under a cold opener: the song as you would hear it from where the thing is (through a wall, a phone's speaker, rubber, down a hall),
the thing's own noises made here, and on the switch the song itself, whole, in eight thousandths of a second."""
import math
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
SR = 48000


def band(y, lo, hi, order=2):
    if lo and hi: s = butter(order, [lo, hi], 'band', fs=SR, output='sos')
    elif hi: s = butter(order, hi, 'low', fs=SR, output='sos')
    else: s = butter(order, lo, 'high', fs=SR, output='sos')
    return sosfilt(s, y, axis=0)


def room(y, secs, damp, wet, seed=1):
    n = int(secs * SR); r = np.random.default_rng(seed).standard_normal((n, 2)) * np.exp(-np.arange(n) / (secs * SR / 6.0))[:, None]; r = band(r, None, damp); r /= np.sqrt((r ** 2).sum(0))
    return y + wet * np.stack([fftconvolve(y[:, c], r[:, c])[:len(y)] for c in range(2)], 1)


def rms(y): return float(np.sqrt(np.mean(y ** 2)) + 1e-9)


def muffled(name, y):
    """`y` (n, 2): the song's last seconds before the switch. Comes back as heard in the scene."""
    n = len(y); u = np.arange(n)[:, None] / n; mono = np.repeat(y.mean(1, keepdims=True), 2, 1); full = rms(y)
    if name == 'phone':                                          # a phone's speaker, on a roof in the wind, nearer as it falls
        z = band(mono, 520, 3600, 2); z = np.tanh(z / (rms(z) * 1.6)); z = band(z, 480, 5200, 2); z = z / rms(z) * full * .30 * (1 + .5 * np.clip((u - .66) / .34, 0, 1) ** 2)
    elif name == 'balloon':                                      # shut in the rubber: it opens a little with every stroke
        a, b = band(mono, None, 260, 4), band(mono, None, 850, 3); z = a * (1 - u) + b * u; z = z / rms(z) * full * (.34 + .22 * u)
    elif name == 'dominoes': z = room(band(mono, None, 520, 3), 1.6, 900, .9); z = z / rms(z) * full * (.30 + .22 * u)
    else: z = room(band(mono, None, 380, 4), .5, 500, .5); z = z / rms(z) * full * .40        # the next room
    return z


def noise(secs, seed=1): return np.random.default_rng(seed).standard_normal(int(secs * SR))
def hump(n, p=1.0): return np.sin(np.pi * np.arange(n) / n) ** p


def put(out, at, y, g=1.0, pan=0.0):
    a = int(round(at * SR)); a0 = max(0, a); b = min(len(out), a + len(y))
    if b > a0: s = y[a0 - a:b - a] * g; out[a0:b, 0] += s * min(1, 1 - pan); out[a0:b, 1] += s * min(1, 1 + pan)


def ping(f, d, secs, seed=0, atk=.0008): t = np.arange(int(secs * SR)) / SR; return np.sin(2 * np.pi * f * t + seed) * np.exp(-t / d) * np.minimum(1, t / atk)


def glass_smash():
    q = np.random.default_rng(7); y = np.zeros(int(1.5 * SR)); t = np.arange(len(y)) / SR
    y += band(noise(1.5, 2), 1800, 14000) * np.exp(-t / .045) * .9 + band(noise(1.5, 3), 90, 700) * np.exp(-t / .03) * .8
    for k in range(70):
        f = float(np.exp(q.uniform(math.log(2100), math.log(10500)))); at = 0 if k < 16 else float(min(1.0, q.exponential(.17))); p = ping(f, q.uniform(.02, .11), .5, k); a = int(at * SR); e = min(len(y), a + len(p)); y[a:e] += p[:e - a] * q.uniform(.05, .24) * math.exp(-at * 2.2)
    y += band(noise(1.5, 5), 500, 5200) * np.clip(t / .03, 0, 1) * np.exp(-t / .13) * .28                                    # the water
    return y / np.abs(y).max()


def effects(name, pre, n):
    """The thing's own noises on a track of n samples; the switch is at `pre` seconds."""
    o = np.zeros((n, 2)); T = lambda t: pre + t
    if name == 'glass':
        for k, (a, b) in enumerate(((-2.44, -2.18), (-1.76, -1.52), (-1.10, -.86))):                                       # glass dragged over wood
            m = int((b - a) * SR); g = np.arange(m) / SR; y = band(noise(b - a, k), 700, 2600) * (.6 + .4 * np.sign(np.sin(2 * np.pi * 47 * g + 2 * np.sin(9 * g)))) * hump(m, .7); put(o, T(a), y / np.abs(y).max(), .16); put(o, T(b - .01), ping(1870 + 60 * k, .10, .5) + .5 * ping(4630, .05, .5), .07)
        for k in range(7): put(o, T(-1.50 + .055 * k ** 1.15), ping(2310, .035, .2) + .4 * ping(5150, .02, .2), .075 * .78 ** k)     # it rocks on its foot
        put(o, T(-.84), ping(980, .02, .2) + band(noise(.2, 9), 300, 1500) * np.exp(-np.arange(int(.2 * SR)) / SR / .02) * .3, .16)
        w = band(noise(.42, 4), 300, 1800) * np.linspace(0, 1, int(.42 * SR)) ** 2; put(o, T(-.42), w / np.abs(w).max(), .10); put(o, T(0), glass_smash(), .62)
    elif name == 'phone':
        r = band(noise(pre, 1), 40, 420); r = r / np.abs(r).max(); g = band(noise(pre, 2), 500, 2400); g = g / np.abs(g).max(); s = np.arange(len(r)) / SR; put(o, 0, r * (.8 + .2 * np.sin(2 * np.pi * .8 * s)), .20); put(o, 0, g * (.55 + .45 * np.sin(2 * np.pi * .55 * s + 1)) ** 2, .07)
        for k, (a, b) in enumerate(((-2.55, -2.15), (-1.85, -1.40), (-1.18, -.86))):
            m = int((b - a) * SR); y = band(noise(b - a, 5 + k), 1100, 5200) * hump(m, .8); put(o, T(a), y / np.abs(y).max(), .17); put(o, T(b), ping(1420, .012, .1) + .6 * ping(2900, .008, .1), .16)
        put(o, T(-.84), ping(760, .02, .2) + .7 * ping(2050, .012, .2), .34); w = band(noise(.8, 8), 250, 1500) * np.linspace(0, 1, int(.8 * SR)) ** 2.4; put(o, T(-.80), w / np.abs(w).max(), .17)
        t = np.arange(int(.4 * SR)) / SR; put(o, T(0), np.sin(2 * np.pi * (52 * t + 60 * .03 * (1 - np.exp(-t / .03)))) * np.exp(-t / .09), .45); put(o, T(0), ping(3100, .01, .1), .12)
    elif name == 'balloon':
        for k, a in enumerate((-2.46, -1.86, -1.26, -.66, -.14)):                                                          # a stroke of air, then the rubber complains, higher each time
            d = .24 if k < 4 else .14; y = band(noise(d, k), 900, 5200) * hump(int(d * SR), .5); put(o, T(a - .02), y / np.abs(y).max(), .15)
            m = int((.34 if k < 4 else .14) * SR); g = np.arange(m) / SR; f = (310 + 95 * k) * (1 + .35 * g / .34 + .05 * np.sin(2 * np.pi * 13 * g)); ph = np.cumsum(f) / SR; stick = np.where((ph % 1) < .5, 1., -1.) * (.5 + .5 * np.sin(2 * np.pi * (33 + 7 * k) * g)); y = band(stick, 500, 3800) * hump(m, .8); put(o, T(a + .05), y / np.abs(y).max(), .055 + .014 * k)
        t = np.arange(int(.5 * SR)) / SR; y = band(noise(.5, 3), 200, 13000) * np.exp(-t / .006) + .9 * np.sin(2 * np.pi * 120 * t * (1 - .4 * t)) * np.exp(-t / .035) + .22 * band(noise(.5, 4), 600, 6000) * np.exp(-t / .06); put(o, T(0), y / np.abs(y).max(), .75)
    else:
        H, w = domino_times(); q = np.random.default_rng(1)
        for h, t in zip(H, w):
            f = 2500 * (H[0] / h) ** .80; d = .010 * (h / H[0]) ** .55; y = ping(f, d, .6, 0) + .55 * ping(f * 2.41, d * .6, .6, 1) + .35 * ping(f * 4.1, d * .4, .6, 2); y += band(noise(.6, 3), min(9000, f), 11000) * np.exp(-np.arange(len(y)) / SR / .003) * .25; put(o, T(t), y / np.abs(y).max(), .13 + .24 * (h / H[-1]) ** .6, pan=-.5 + .5 * h / H[-1])
        w_ = band(noise(1.0, 8), 90, 900) * np.linspace(0, 1, SR) ** 2.6; put(o, T(-1.0), w_ / np.abs(w_).max(), .42); t = np.arange(int(.9 * SR)) / SR; put(o, T(0), np.sin(2 * np.pi * (44 * t + 2.2 * (1 - np.exp(-t / .04)))) * np.exp(-t / .2) + .3 * band(noise(.9, 6), 100, 1400) * np.exp(-t / .03), .60)
    return o


def domino_times(count=13, q=1.27, tall=16.0, first=-3.1, last=-1.10):
    """When each domino strikes the next, and how tall it is: the same sums as scenes/dominoes.py."""
    H = [tall / q ** k for k in range(count, 0, -1)]; w = [math.sqrt(h) for h in H]; t, out = first, []
    for x in w: t += (last - first) * x / sum(w); out.append(t)
    return H, out


def mix(name, song, pre, tail_fade=.03):
    """song: (n, 2) of the master from `pre` seconds before the switch to the film's end. The whole sound of the video."""
    k = int(round(pre * SR)); y = song.astype(np.float64).copy(); f = int(.008 * SR); z = muffled(name, y[:k + f].copy()); up = np.linspace(0, 1, f)[:, None]; y[:k] = z[:k]; y[k:k + f] = z[k:k + f] * (1 - up) + y[k:k + f] * up
    a = int(.05 * SR); y[:a] *= np.linspace(0, 1, a)[:, None]; m = int(tail_fade * SR); y[-m:] *= np.linspace(1, 0, m)[:, None]
    fx = effects(name, pre, len(y)); h = int(.07 * SR); fx[k - h:k] *= np.linspace(1, .12, h)[:, None]; y[k - h:k] *= np.linspace(1, .12, h)[:, None]; y = y + fx      # a held breath, 70 ms, and then all of it
    e = k + int(.6 * SR); c, z = .86, y[:e]; over = np.abs(z) > .66; z[over] = np.sign(z[over]) * (.66 + (c - .66) * np.tanh((np.abs(z[over]) - .66) / (c - .66)))      # only the peaks bend, and only while the noises are there
    return y
