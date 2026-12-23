"""What a crowd game sounds like: the song cut on its own beats into states (the whole of it, the drums alone, the bass alone,
a hush, somebody's earphones, through the floor), each one a full-length take of the same stretch, so the song never loses its place."""
import json, math, os, subprocess, sys
import numpy as np, soundfile as sf
from scipy import signal as sg
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
SR = 44100
PHONE = sg.butter(4, [300, 8000], btype='band', fs=SR, output='sos')
band = lambda y, kind, f, n=4: sg.sosfiltfilt(sg.butter(n, f, btype=kind, fs=SR, output='sos'), y, axis=0)
rms = lambda y: float(np.sqrt(np.mean(np.square(y)) + 1e-12))
db = lambda v: 20 * math.log10(max(v, 1e-9))


def bars(song): return [float(x) for x in song.get('beat_times') or []]


def pick(song_dir, song, t0, beats, alone, drop, silent=()):
    """The first beat of the game: on a bar line near t0 where the drums and the bass both really play in every span of beats
    they are heard alone, and preferably where the song gets bigger at `drop`. alone: [(beat, beat)]. None: nowhere."""
    import breakdown_video as BV
    bt = bars(song); lv = BV.levels(song_dir); off = float(song.get('stems_start_sec') or 0.0); y, sr = sf.read(os.path.join(song_dir, 'master.ogg')); y = y.mean(1) if y.ndim > 1 else y
    lev = lambda a, b: db(rms(y[int(a * sr):int(b * sr)])); loud = lev(0, len(y) / sr); best = None
    for k in range(0, len(bt) - beats - 1, 4):
        T = lambda b: bt[k + b]
        if not 15 <= T(beats) - T(0) <= 28.3: continue
        if not all(BV.playing(lv, s, T(a), T(b), off) for s in ('Drums', 'Bass') for a, b in alone): continue
        big = lev(T(drop), T(beats)) - loud
        if big < -4: continue
        score = abs(T(0) - t0) / 24 - .45 * big + (.4 if T(0) < t0 - 1 else 0)
        if best is None or score < best[0]: best = (score, k)
    return None if best is None else best[1]


class Song:
    def __init__(self, song_dir, a, b, stems):
        """[a, b) seconds of the song. stems: whether the parts are needed on their own (full quality, studio/hifi.py; CQ_CROWD_DRAFT=1 takes
        the repo's 22 kHz ones, for looking at pictures)."""
        self.n = int(round((b - a) * SR)); raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.5f' % a, '-t', '%.5f' % (b - a + .2), '-i', os.path.join(song_dir, 'master.ogg'), '-ar', str(SR), '-ac', '2', '-f', 'f32le', '-'], capture_output=True).stdout
        self.full = self.fit(np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)); self.level = rms(band(self.full, 'band', [300, 8000])); self.parts = {}; self.source = 'master'
        if not stems: return
        import hifi
        d = None if os.environ.get('CQ_CROWD_DRAFT') else hifi.ensure(os.path.basename(os.path.normpath(song_dir)), a, b)
        if not d and not os.environ.get('CQ_CROWD_DRAFT'): print('not rendered: no full-quality stems'); sys.exit(3)
        h0 = json.load(open(os.path.join(d, 'meta.json'))).get('start', 0.0) if d else 0.0; self.source = 'hifi' if d else 'draft'
        for s in ('Drums', 'Bass', 'Vocals', 'Other'):
            f = os.path.join(d, s + '.flac') if d else os.path.join(song_dir, 'stems', s + '.ogg'); sr = sf.info(f).samplerate; y = sf.read(f, start=int(round((a - h0) * sr)), stop=int(round((b - h0) * sr)) + 200, always_2d=True)[0]
            if sr != SR: y = sg.resample_poly(y, SR, sr, axis=0)
            self.parts[s] = self.fit(np.repeat(y, 2, 1) if y.shape[1] == 1 else y)

    def fit(self, y): return np.pad(y, ((0, max(0, self.n - len(y))), (0, 0)))[:self.n].copy()

    def to(self, y, rel):
        """y brought to `rel` dB of the whole song as a phone plays both (300 Hz - 8 kHz), its peaks rounded off."""
        g = self.level * 10 ** (rel / 20) / rms(band(y, 'band', [300, 8000])); y = y * g; T = .60; o = np.abs(y) > T; y[o] = np.sign(y[o]) * (T + .34 * np.tanh((np.abs(y[o]) - T) / .34)); return y

    def state(self, name):
        import breakdown_video as BV
        f = self.full
        if name == 'full': return f
        if name == 'drums': return self.to(self.parts['Drums'], -1.5)
        if name == 'bass': b = self.parts['Bass']; return self.to(b * .8 + 2.2 * BV.overtones(b.astype(np.float32)), -1.5)      # its overtones, or a phone plays nothing
        if name == 'hush': return f * 0
        if name == 'leak': m = band(f.mean(1, keepdims=True), 'band', [1700, 7000]); return self.to(np.repeat(m, 2, 1), -17)          # the song in somebody's earphones, across a silent room
        if name.startswith('low'): return self.to(band(f, 'low', float(name[3:]), 3), {'3': -2, '1': -4, '7': -6, '4': -8}[name[3]])
        if name == 'far': return self.to(band(f, 'band', [260, 1100], 2), -11)
        raise KeyError(name)


def cut(song, segs, t, tails=()):
    """segs [(beat a, beat b, state)] on beat times t(b): one state after another, 6 ms out before the line and 2 ms in after it, so
    every hit keeps its front. tails: beats where what was sounding rings on in a room for a moment (a hush is a room gone quiet, not a dead file)."""
    out = np.zeros((song.n, 2)); takes = {}; ed = lambda b: int(round(t(b) * SR)); fo, fi = int(.006 * SR), int(.002 * SR)
    for a, b, name in segs:
        y = takes.setdefault(name, song.state(name)); i, j = ed(a), min(song.n, ed(b)); seg = y[i:j]; e = np.ones(j - i); e[:fi] = np.linspace(0, 1, fi); e[-fo:] *= np.linspace(1, 0, fo); out[i:j] += (song.to(seg.copy(), -17) if name == 'leak' else seg) * e[:, None]      # each freeze's leak at one level, whatever the bar was doing
    rng = np.random.default_rng(5); n = int(1.1 * SR); q = np.arange(n) / SR; ir = rng.normal(0, 1, (n, 2)) * (np.exp(-q * 6.2) * np.minimum(1, q / .008))[:, None]; ir = band(ir, 'band', [250, 5200], 2); ir /= np.sqrt((ir ** 2).sum(0))
    for b in tails:
        i = ed(b); src = out[max(0, i - int(.5 * SR)):i]; wet = np.stack([sg.fftconvolve(src[:, c], ir[:, c]) for c in (0, 1)], 1)[len(src):]; m = min(len(wet), song.n - i); w = wet[:m] * .34; w[:200] *= np.linspace(0, 1, 200)[:, None]; w[-2000:] *= np.linspace(1, 0, 2000)[:, None]; out[i:i + m] += w
    return out


def rise(n0, n1, n, level):
    """Our own riser: a noise band climbing for as long as they are kept down."""
    rng = np.random.default_rng(9); m = n1 - n0; x = rng.normal(0, 1, m); u = np.arange(m) / m; out = np.zeros(m); st = 12
    for k in range(st):      # a bank of bands, each sounding as the sweep goes by
        c = 400 * 16 ** (k / (st - 1)); w = np.exp(-((u * (st - 1) - k) / 1.1) ** 2); out += band(x, 'band', [c * .8, min(c * 1.25, 9000)], 2) / math.sqrt(c / 400) * w * 3
    out *= u ** 1.6; out *= level / rms(out[m // 2:]); out[-300:] *= np.linspace(1, 0, 300); y = np.zeros((n, 2)); y[n0:n1] = out[:, None]; return y


def lufs(y, tmp='/tmp'):
    f = os.path.join(tmp, 'cq-l-%d.wav' % os.getpid()); sf.write(f, y, SR, subtype='FLOAT'); r = subprocess.run(['ffmpeg', '-hide_banner', '-i', f, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; os.remove(f)
    s = r[r.rindex('Summary'):]; g = lambda k: float(s.split(k)[1].split()[0]); return g('I:'), g('Peak:')


def finish(y, want=-11.0, ceil=-1.6):
    """Up to `want` LUFS under a look-ahead limiter; the ceiling leaves room for what AAC adds."""
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    y = limited(y, want, ceil); w = int(.030 * SR)
    for _ in range(6):                                          # AAC adds up to 3 dB on a lone hit: hear it as it will be posted, and duck only there
        d = aac(y)[:len(y)]; pk = np.abs(sg.resample_poly(np.pad(d, ((0, len(y) - len(d)), (0, 0))), 4, 1, axis=0)).max(1)[:len(y) * 4].reshape(-1, 4).max(1); c = 10 ** (-1.3 / 20)
        if pk.max() <= c * 1.01: break
        g = np.minimum(1, c / np.maximum(pk, 1e-9)) ** 1.15; y = y * uniform_filter1d(minimum_filter1d(g, 2 * w + 1), w)[:, None]
    return y


def aac(y):
    """y after the round trip through the encoder main() uses."""
    f = '/tmp/cq-a-%d' % os.getpid(); sf.write(f + '.wav', y, SR, subtype='FLOAT'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f + '.wav', '-c:a', 'aac', '-b:a', '224k', f + '.m4a'], check=True); r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f + '.m4a', '-f', 'f32le', '-ac', '2', '-'], capture_output=True).stdout; os.remove(f + '.wav'); os.remove(f + '.m4a'); return np.frombuffer(r, np.float32).reshape(-1, 2).astype(np.float64)


def limited(y, want, ceil):
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    L, _ = lufs(y); y = y * 10 ** ((want - L) / 20); c = 10 ** (ceil / 20); up = np.abs(sg.resample_poly(y, 4, 1, axis=0)).max(1); pk = up[:len(up) // 4 * 4].reshape(-1, 4).max(1); g = np.minimum(1, c / np.maximum(pk, 1e-9)); w = int(.004 * SR); g = uniform_filter1d(minimum_filter1d(g, 2 * w + 1), w); return y * np.pad(g, (0, max(0, len(y) - len(g))), constant_values=1)[:len(y), None]
