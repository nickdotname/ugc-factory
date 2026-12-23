"""The sound of one flight, put together: hear.py's rooms, the people in them, and the small things near the lens."""
import os
import numpy as np
from scipy import signal
import hear
from hear import SR


def near(cam, at, x, t0=0.0, wet=.35, rt=.5, seed=3):
    """A small sound at a fixed place, for whoever is close: louder and to its side as the lens passes."""
    n = int(len(cam) / 30 * SR); y = np.zeros(n + SR * 2); a = int(t0 * SR); y[a:a + len(x)] += x[:max(0, len(y) - a)]; y = y[:n]; f = np.arange(n) / SR * 30; fi = np.arange(len(cam)); p = np.array(at) - cam[:, :3]; r = np.linalg.norm(p, axis=1); d = cam[:, 3:6] - cam[:, :3]; R = np.cross(d, [0, 1, 0]); R /= np.linalg.norm(R, axis=1, keepdims=True); si = (p * R).sum(1) / np.maximum(r, .3); g = 1 / np.maximum(r, .7) ** 1.15; rng = np.random.default_rng(seed); m = int(rt * 1.2 * SR); out = []
    for e in (-1, 1): ir = rng.normal(size=m) * np.exp(-6.9 * np.arange(m) / SR / rt); ir /= np.sqrt((ir ** 2).sum()); w = signal.fftconvolve(y, ir)[:n]; out.append(np.interp(f, fi, g * (1 + .62 * e * si)) * y + wet * np.interp(f, fi, np.sqrt(g) * .7) * w)
    return np.stack(out, 1)


def clicks(times, seed=4):
    """Two drumsticks tapping: a short wooden knock."""
    rng = np.random.default_rng(seed); L = int(.05 * SR); t = np.arange(L) / SR; y = np.zeros(int((max(times or [0]) + .2) * SR))
    for i, a in enumerate(times): f = 2350 * (1 if i % 2 else 1.12); x = (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 2.31 * t)) * np.exp(-t * 170) + .3 * rng.normal(size=L) * np.exp(-t * 900); j = int(a * SR); y[j:j + L] += x[:len(y) - j] * rng.uniform(.7, 1)
    return y


def thud(f=95, d=26, noise=.4, seed=5, L=.35):
    t = np.arange(int(L * SR)) / SR; return np.sin(2 * np.pi * f * t * (1 + .5 * np.exp(-t * 40))) * np.exp(-t * d) + noise * np.random.default_rng(seed).normal(size=len(t)) * np.exp(-t * 70)


def feeds(R, y, drums, rng):
    n = len(y); hp = signal.butter(4, 80, 'high', fs=SR, output='sos'); lp = signal.butter(4, 105, 'low', fs=SR, output='sos'); m = y.mean(1); ref = np.sqrt((y ** 2).mean()) + 1e-9; sub = signal.sosfilt(lp, m); mid = signal.sosfilt(signal.butter(2, [90, 420], 'band', fs=SR, output='sos'), np.tanh(sub / ref * 1.6) * ref)      # what the subs do to a small speaker: their own overtones
    f = dict(L=signal.sosfilt(hp, y[:, 0]), R=signal.sosfilt(hp, y[:, 1]), mono=signal.sosfilt(hp, m), sub=sub * .5 + mid * .17, drums=drums * 1.4)
    dur = n / SR; at = [R.at[1] * R.dur + .1, R.at[2] * R.dur + .55 * (R.at[3] - R.at[2]) * R.dur][R.name == 'flats':]
    air = signal.butter(1, 1100, 'high', fs=SR, output='sos')
    for k in ('L', 'R', 'mono'): f[k] = f[k] + (.9 if R.name == 'queue' else .3) * signal.sosfilt(air, f[k])                                         # a hall's loudspeakers are tuned brighter, for the air and the people in between
    for k in (0, 1): f['crowd%d' % k] = ref * (1.0 * hear.voices(dur, np.random.default_rng(20 + k)) + 9 * hear.cheer(dur, at, np.random.default_rng(30 + k)))
    return f


def local(R, ref):
    """Things close to the lens."""
    cam = R.ear; n = int(len(cam) / 30 * SR); out = np.zeros((n, 2)); T = R.dur
    if R.name == 'queue':
        lob = np.interp(np.arange(n) / SR * 30, np.arange(len(cam)), np.clip((cam[:, 2] - 22.5) / 2, 0, 1))[:, None]; hits = [t for t, k, s in R.hit_times if k != 'hat' and t < T]; out += near(cam, (-.7, 1.25, 29.7), clicks(hits)) * ref * .55                 # the drummer, in the queue, on nothing
        t = np.arange(n) / SR; hum = sum(np.sin(2 * np.pi * 120 * k * t + k) / k ** 1.2 for k in range(1, 9)); out += near(cam, (0, 2.85, 30.4), hum) * ref * .05
        for i, z in enumerate((31.6, 28.4)): out += near(cam, (-1.1, 1.55, z), hear.voices(T, np.random.default_rng(50 + i), 2)[:n]) * ref * .16
        out *= lob; dt = R.at[1] * T
        out += near(cam, (0, 1.2, 23.9), thud(120, 22, .5), dt - .10) * ref * 2.2 + near(cam, (0, 1.2, 23.9), thud(105, 20, .5), min(T - .3, R.shut)) * ref * 2.0
    if R.name == 'flats':
        rng = np.random.default_rng(6); t = np.arange(int(.5 * SR)) / SR; ting = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((3310, 1), (5230, .5), (7480, .3))) * np.exp(-t * 13); kick = [(a, s) for a, k, s in R.hit_times if k == 'kick' and a < T]; sn = [(a, s) for a, k, s in R.hit_times if k == 'snare' and a < T]

        def play(hits, x, jit=0): y = np.zeros(n + SR); [y.__setitem__(slice(int(a * SR), int(a * SR) + len(x)), y[int(a * SR):int(a * SR) + len(x)] + x * min(1, .5 + .5 * s) * rng.uniform(1 - jit, 1)) for a, s in hits]; return y[:n]
        buzz = np.repeat(ting[None, :int(.05 * SR)], 6, 0).ravel(); buzz = buzz * np.exp(-np.arange(len(buzz)) / SR * 9); out += near(cam, (1.52, 14.3, .42), play(kick, buzz * .5 + ting[:len(buzz)] * .5, .4)) * ref * 2.2                    # the glass on the bedside table
        tick = np.random.default_rng(1).normal(size=400) * np.exp(-np.arange(400) / 40); out += near(cam, (1.7, 14.3, .5), play([(a, 1) for a in np.arange(.3, T, 1.0)], tick)) * ref * .30
        out += near(cam, (.6, 13.1, 2.6), play(sn, thud(170, 24, .35))) * ref * 4.0                            # the broom
        slosh = signal.sosfilt(signal.butter(2, [350, 1500], 'band', fs=SR, output='sos'), rng.normal(size=int(.35 * SR))) * np.hanning(int(.35 * SR)); out += near(cam, (-1.35, 7.4, 1.6), play(kick, slosh, .3), rt=.9) * ref * 2.0
        siz = signal.sosfilt(signal.butter(2, 2600, 'high', fs=SR, output='sos'), rng.normal(size=n)) * (.6 + .4 * np.sin(2 * np.pi * .9 * np.arange(n) / SR)); on = np.interp(np.arange(n) / SR * 30, np.arange(len(cam)), (np.arange(len(cam)) < R.at[2] * T * 30).astype(float)); out += near(cam, (.4, 4.6, .9), siz * on, wet=.1) * ref * .16
    return out[:n]


def small(x, floor=-6.0):
    """For small speakers: where walls have left only bass, the bass's own overtones (330-1000 Hz) are brought up until that band is no
    more than `floor` dB under what it is where the song is loudest. Still no words and no highs, but a phone has something to play."""
    band = signal.butter(2, [330, 1000], 'band', fs=SR, output='sos'); low = signal.sosfilt(signal.butter(2, 170, 'low', fs=SR, output='sos'), x, axis=0); k = np.sqrt((low ** 2).mean()) + 1e-9
    h = signal.sosfilt(band, np.tanh(low / k * 3 + .5) - np.tanh(.5), axis=0); w = int(.5 * SR); e = lambda v: np.sqrt(np.convolve(np.pad((v ** 2).mean(1), w // 2, 'edge'), np.ones(w) / w, 'valid')[:len(v)] + 1e-14); have = e(signal.sosfilt(band, x, axis=0)); want = np.percentile(have, 92) * 10 ** (floor / 20)
    g = np.sqrt(np.maximum(0, want ** 2 - have ** 2)) / np.maximum(e(h), np.percentile(e(h), 60) * .3); return x + h * np.convolve(np.pad(g, w // 2, 'edge'), np.ones(w) / w, 'valid')[:len(x), None]


def render(R):
    y, drums = hear.song(R.dir, R.t0, len(R.cam) / 30); ref = np.sqrt((y ** 2).mean()); f = feeds(R, y, drums, None); out, tr = hear.through(R.P, R.ear, R.door, f, step=8, rays_n=R.rays); music = sum(v for k, v in out.items() if k[:5] != 'crowd'); crowd = sum([v for k, v in out.items() if k[:5] == 'crowd'] or [music * 0]); g, true, want = hear.squeeze(music, y)
    n = len(music); mix = music * g[:, None]; loud = np.sqrt((mix ** 2).mean()); mix = small(mix) / loud * ref + np.tanh(crowd * g[:, None] / loud * ref / (ref * 3)) * ref * 3 + local(R, ref)[:n]
    N = int(R.dur * SR); mix = mix[:N]; k = int(.012 * SR); os.environ.get('CQ_PARTS') and np.savez(os.environ['CQ_PARTS'], music=music * g[:, None] / loud * ref, crowd=crowd * g[:, None] / loud * ref, local=local(R, ref)[:n], dry=y[:n]); mix[:k] *= np.linspace(0, 1, k)[:, None]; mix[-k:] *= np.linspace(1, 0, k)[:, None]; z, L, P = hear.finish(mix); return z, dict(lufs=L, peak=P, true_level_db=[round(float(true[int(u * (len(true) - 1))]), 1) for u in np.linspace(0, 1, 23)], heard_level_db=[round(float(want[int(u * (len(want) - 1))]), 1) for u in np.linspace(0, 1, 23)]), tr
