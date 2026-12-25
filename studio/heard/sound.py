"""The sound of the two films.   python studio/heard/sound.py circle OUT_DIR [STEMS_DIR]   |   places OUT_DIR
circle: the kick alone, then the snare, then all the drums, then the record itself from bar 5 on (the master, untouched but for one gain).
The parts are separated on a runner and dropped with it (hifi.py); only the finished mix leaves the machine."""
import glob, json, math, os, re, subprocess, sys
import numpy as np, soundfile as sf
from scipy import signal
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import timing as T
SR = 44100
OPEN = dict(snare=2, hats=4, all=5)                          # bars at which the circle's parts come in
db = lambda x: 20 * math.log10(max(float(x), 1e-9))


def master(film, extra=1.0):
    t0, g = T.grid(film); p = os.path.join(T.SONGS, T.FILMS[film]['song'], 'master.ogg'); assert sf.info(p).samplerate == SR; i = int(round(t0 * SR))
    return sf.read(p, start=i, stop=i + int((g[-1] + extra) * SR), always_2d=True)[0], t0, g             # by sample: ffmpeg's -ss lands 8-9 ms early in these files


def loudness(y):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'ebur128=peak=true', '-f', 'null', '-'], input=y.astype(np.float32).tobytes(), capture_output=True).stderr.decode().split('Summary:')[-1]
    return float(re.search(r'I:\s+(-?[\d.]+)', r).group(1)), float(re.search(r'Peak:\s+(-?[\d.]+)', r).group(1))


def room(x, rt=.32, wet=.10, seed=2):
    """A small wooden room round a dry part, so that it does not sound cut out."""
    n = int(rt * 1.4 * SR); r = np.random.default_rng(seed); ir = r.normal(size=(n, 2)) * np.exp(-6.9 * np.arange(n) / SR / rt)[:, None]; ir[:int(.006 * SR)] = 0; ir = signal.sosfilt(signal.butter(2, [160, 5000], 'band', fs=SR, output='sos'), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0))
    return x + wet * np.stack([signal.fftconvolve(x.mean(1), ir[:, k])[:len(x)] for k in (0, 1)], 1)


def attacks(x, g, thr=.2, gap=.09):
    """Where hits start (s) and how strong they are. Found where the 12 ms envelope climbs by half or more (a long kick's own ripple does not),
    timed on the 1 ms envelope: the last moment before the top at which it was still under a quarter of the way up."""
    m = np.abs(x).max(1); h = int(.001 * SR); env = lambda sec: np.sqrt(np.convolve(m ** 2, np.ones(int(sec * SR)) / int(sec * SR), 'same'))[::h]; e, w = env(.0015), env(.012); top = np.percentile(w, 99.5); out = []
    before = np.array([w[max(0, i - 30):i + 1].min() for i in range(len(w))]); rise = w - before; pk, _ = signal.find_peaks(rise, height=thr * top, distance=int(gap * 1000))
    for p in pk:
        if w[p] < 1.5 * before[p]: continue
        a, b = max(0, p - 30), min(len(e), p + 14); seg = e[a:b]; j = i = int(np.argmax(seg)); lo = seg[:i + 1].min()
        while j > 0 and seg[j] > lo + .25 * (seg[i] - lo): j -= 1
        t = (a + j) * h / SR; k = int(np.argmin(np.abs(g - t))); out.append(dict(t=round(t, 4), step=k, off=round(float(t - g[k]) * 1000, 1), s=round(float(w[p] / top), 2)))
    return [x for x in out if x['t'] < g[-1] - .03]


def circle(out, stems):
    y, t0, g = master('circle'); meta = json.load(open(os.path.join(stems, 'meta.json'))); n = len(y); a = int(round((t0 - meta['start']) * SR))
    def part(p): f = glob.glob(p); assert f, p; x = sf.read(f[0], always_2d=True)[0]; x = np.pad(x, ((0, max(0, a + n - len(x))), (0, 0))); return x[a:a + n]
    drums = part(stems + '/Drums.flac'); names = sorted(glob.glob(stems + '/kit/*.flac')); print('@@ kit', [os.path.basename(x) for x in names]); kit = {k: part(stems + '/kit/*(%s)*' % k) for k in ('kick', 'snare', 'hh')}; rest = {os.path.basename(x): part(x) for x in names}
    tot = sum(rest.values()); q = float((tot * drums).sum() / (tot ** 2).sum()); kit = {k: v * q for k, v in kit.items()}; print('@@ kit adds up to the drums: %.1f dB left over, gain %.3f' % (db(np.sqrt(((drums - tot * q) ** 2).mean())) - db(np.sqrt((drums ** 2).mean())), q))
    H = {k: attacks(v, g) for k, v in kit.items()}; json.dump(H, open(out + '/circle_hits.json', 'w'))
    for k, v in H.items():
        rows = {}; [rows.setdefault(h['step'] // 16, {}).__setitem__(h['step'] % 16, h['s']) for h in v]; print('@@', k, 'median off %.1f ms' % np.median([abs(h['off']) for h in v]))
        for b in sorted(rows): print('@@  ', b, ''.join('.' if i not in rows[b] else 'X' if rows[b][i] > .5 else 'x' if rows[b][i] > .25 else '-' for i in range(16)))
    on = lambda bar, f=.012: np.clip((np.arange(n) / SR - g[bar * 16] + f + .004) / f, 0, 1)[:, None]            # each part is in 4 ms before its bar starts
    pk = lambda x: np.percentile(np.abs(x).max(1)[np.abs(x).max(1) > .05 * np.abs(x).max()], 99.5); ref = pk(y); s, h, f = (on(OPEN[k]) for k in ('snare', 'hats', 'all')); gd = ref / pk(drums) * .92
    solo = kit['kick'] * (1 - h) + kit['snare'] * s * (1 - h) + drums * h; solo = room(solo * min(gd, 2.2)); z = solo * (1 - f) + y * f; print('@@ solo gain %.2f' % gd); end(z, g, out + '/circle.wav')
    for i, (p, q_) in enumerate(((0, 2), (2, 4), (4, 5), (5, 12))): x = z[int(g[p * 16] * SR):int(g[q_ * 16] * SR)]; print('@@ bars %d-%d: %.1f dB rms, peak %.1f' % (p, q_, db(np.sqrt((x ** 2).mean())), db(np.abs(x).max())))


def end(z, g, path):
    n = int(round(g[-1] * SR)); z = z[:n].copy(); k = int(.004 * SR); z[:k] *= np.linspace(0, 1, k)[:, None]; k = int(.03 * SR); z[-k:] *= np.linspace(1, 0, k)[:, None]; p = np.abs(z).max(); z *= min(1, 10 ** (-1.0 / 20) / p); L, P = loudness(z); k = min(1, 10 ** ((-11.1 - L) / 20)); z *= k; L, P = L + 20 * math.log10(k), P + 20 * math.log10(k); print('@@ %s: %.1f LUFS, peak %.1f' % (os.path.basename(path), L, P)); sf.write(path, z, SR, subtype='PCM_16'); return z


if __name__ == '__main__':
    os.makedirs(sys.argv[2], exist_ok=True)
    if sys.argv[1] == 'circle': circle(sys.argv[2], sys.argv[3])
    else: import places_sound; places_sound.make(sys.argv[2])
