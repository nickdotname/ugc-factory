"""A stretch of a song taken apart into up to twenty sounds that add back up to it (what is left over is measured: 14 to 27 dB under), one for each speaker of the `surround` style.

The four stems (studio/hifi.py's full-quality ones where there is a separator; else the repo's 22 kHz ones used as masks on the 44.1 kHz
master, which adds back up to the master) are split further by masks that share every moment of every frequency out and lose none:
  drums   kick (the lows, and the click on top of them) / snare and toms (the middle) / hats and cymbals, hit by hit over four speakers
  bass    note by note over two speakers
  voice   what is in the middle of the mix / what is only on the left / only on the right (doubles, delays, wide backing)
  the rest  what the mix has on the left, on the right (two speakers each, note by note) and in the middle (five, note by note)
"Note by note": the sound changes speaker where a new note starts (onsets found in the part itself, or read from the band's own project
file where there is one), so each note is one speaker's from its attack on. A speaker that is given nothing audible is not counted, and not drawn."""
import json, math, os, subprocess, sys
import numpy as np, soundfile as sf
from scipy import signal as sg
from scipy.ndimage import median_filter, maximum_filter1d, uniform_filter1d
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
SR, NW, HP = 44100, 2048, 512
WIN = dict(fs=SR, window='hann', nperseg=NW, noverlap=NW - HP)
# name: (family, words for it)
KIND = {'kick': 'drums', 'snare': 'drums', 'hats': 'drums', 'bass': 'bass', 'voice': 'voice', 'wide': 'voice', 'left': 'rest', 'right': 'rest', 'mid': 'rest'}
db = lambda v: 20 * math.log10(max(float(v), 1e-9))
rms = lambda y: float(np.sqrt(np.mean(np.square(y, dtype=np.float64)) + 1e-14))
S = lambda y: sg.stft(y, axis=0, **WIN)[2]                                        # bins x (channels x) frames


def back(X, n): y = sg.istft(X, **WIN)[1]; return np.pad(y, (0, max(0, n - len(y))))[:n].astype(np.float32)


def master(song_dir, a, b):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.5f' % a, '-t', '%.5f' % (b - a + .2), '-i', os.path.join(song_dir, 'master.ogg'), '-ar', str(SR), '-ac', '2', '-f', 'f32le', '-'], capture_output=True).stdout
    n = int(round((b - a) * SR)); y = np.frombuffer(raw, np.float32).reshape(-1, 2); return np.pad(y, ((0, max(0, n - len(y))), (0, 0)))[:n].copy()


def stems(song_dir, song, a, b, X):
    """The stretch's four stems as spectra (bins x 2 x frames) that sum to the master's X, and where they came from."""
    import hifi; hifi.WORST = -14.0      # what the four leave over goes to `Other` here, so nothing is lost; the masks place things far less well (the same stretch measured -16.9 one night, -18.6 another)
    names = ('Drums', 'Bass', 'Vocals', 'Other'); n = int(round((b - a) * SR)); d = None if os.environ.get('CQ_SURROUND_DRAFT') else (hifi.ensure(os.path.basename(os.path.normpath(song_dir)), a, b) if hifi.separator() or os.environ.get('CQ_HIFI') else None)
    def read(f, h0):
        sr = sf.info(f).samplerate; y = sf.read(f, start=max(0, int(round((a - h0) * sr))), stop=int(round((b - h0) * sr)) + 200, always_2d=True, dtype='float32')[0]; y = sg.resample_poly(y, SR, sr, axis=0) if sr != SR else y
        return np.pad(y, ((0, max(0, n - len(y))), (0, 0)))[:n]
    if d:
        h0 = json.load(open(os.path.join(d, 'meta.json'))).get('start', 0.0); Z = {s: S(read(os.path.join(d, s + '.flac'), h0)) for s in names}; Z['Other'] = Z['Other'] + X - sum(Z.values()); return Z, 'stems'
    off = float(song.get('stems_start_sec') or 0.0); M = {s: np.abs(S(read(os.path.join(song_dir, 'stems', s + '.ogg'), off))).mean(1) for s in names}; top = int(9500 / SR * NW)
    for s in names:                                                               # the stems stop at 11 kHz: above it, each frame goes on as it was just under
        e = np.sqrt((M[s][top - 90:top] ** 2).mean(0)); M[s][top:] = e * {'Drums': 1.0, 'Bass': .02, 'Vocals': .45, 'Other': .5}[s]
    p = {s: M[s] ** 1.8 + 1e-10 for s in names}; t = sum(p.values()); return {s: X * (p[s] / t)[:, None] for s in names}, 'masks'


def onsets(mag, lo, hi, gap, sens=1.4):
    """Frames where a new note starts in bins lo..hi: peaks of what is newly there, over the local usual."""
    x = np.log1p(200 * mag[lo:hi] / (mag[lo:hi].max() + 1e-9)); fl = np.maximum(0, np.diff(x, axis=1, prepend=x[:, :1])).mean(0); base = median_filter(fl, 41) + .15 * fl.mean(); w = max(1, int(gap * SR / HP)); pk = (fl == maximum_filter1d(fl, 2 * w + 1)) & (fl > sens * base) & (fl > .10 * np.percentile(fl, 98)); return np.flatnonzero(pk)


def project_notes(song_dir, a, b):
    """When the melodic tracks of the band's own session play a new note, where there is a project_hits.json: frames. Two tracks or more on one moment count once."""
    f = os.path.join(song_dir, 'project_hits.json')
    if not os.path.exists(f): return []
    t = sorted(n[0] - a for tr in json.load(open(f))['tracks'] if tr.get('on') and tr.get('role') not in ('drums', 'bass', 'kick', 'snare', 'hats') and (tr.get('match') or {}).get('Other', 0) >= .35 for n in tr.get('notes', []) if a <= n[0] < b); out = []
    for x in t:
        if not out or x - out[-1] > .11: out.append(x)
    return [int(round(x * SR / HP)) for x in out]


def deal(on, k, m, order=None):
    """k curves over m frames that hand the sound round: note j belongs to speaker order[j % k]; 2 frames across, just before the attack."""
    g = np.zeros((k, m), np.float32); ed = [0] + [max(1, int(o) - 1) for o in on if o > 2] + [m]; who = np.zeros(m, int)
    for j in range(len(ed) - 1): who[ed[j]:ed[j + 1]] = (order or list(range(k)))[j % len(order or range(k))]
    g[who, np.arange(m)] = 1; g = uniform_filter1d(g, 3, axis=1, mode='nearest'); return g / g.sum(0, keepdims=True)


def split(song_dir, song, a, b):
    """-> dict(parts=[(name, kind, y mono, onset seconds)], master=y n x 2, source)."""
    y = master(song_dir, a, b); n = len(y); X = S(y); Z, source = stems(song_dir, song, a, b, X); f = np.arange(X.shape[0]) * SR / NW; m = X.shape[2]; out = []; T = lambda fr: [round(float(k * HP / SR), 4) for k in fr]
    mono = lambda A: A.mean(1)
    def put(name, A, on=()): out.append((name, name.rstrip('0123456789'), back(A, n), T(on)))
    # drums
    D = mono(Z['Drums']); M = np.abs(D); lowp = 1 / (1 + (f / 150) ** 4); highp = 1 / (1 + (5200 / np.maximum(f, 1)) ** 4); kon = onsets(M, 1, 7, .12); son = onsets(M, 12, 160, .12); hon = onsets(M, 260, 740, .07, 1.25)
    low = M[1:7].sum(0); body = M[12:160].sum(0); click = np.zeros(m, np.float32)
    for k in kon:
        if low[k:k + 3].max() > .30 * np.percentile(low, 97) and low[k:k + 3].max() * 1.1 > body[k:k + 3].max() * .5: click[max(0, k - 1):k + 4] = np.maximum(click[max(0, k - 1):k + 4], [.5, .8, .8, .5, .25][:len(click[max(0, k - 1):k + 4])])
    mid = 1 - lowp - highp; mid = np.maximum(mid, 0); tot = lowp + highp + mid; lowp, highp, mid = lowp / tot, highp / tot, mid / tot
    put('kick', D * (lowp[:, None] + mid[:, None] * click[None]), kon); put('snare', D * (mid[:, None] * (1 - click[None])), [k for k in son if body[k:k + 3].max() > .35 * np.percentile(body, 97) and click[min(m - 1, k + 1)] < .4])
    g = deal(hon, 4, m, [0, 2, 1, 3]); [put('hats%d' % (k + 1), D * (highp[:, None] * g[k][None]), [o for o in hon if g[k][min(m - 1, o + 1)] > .5]) for k in range(4)]
    # bass
    B = mono(Z['Bass']); on = onsets(np.abs(B), 2, 24, .16); g = deal(on, 2, m); [put('bass%d' % (k + 1), B * g[k][None], [o for o in on if g[k][min(m - 1, o + 1)] > .5]) for k in range(2)]
    def pan(A):      # how far each spot of the spectrum leans to one side, softly, and three shares of it
        L, R = np.abs(A[:, 0]) ** 2, np.abs(A[:, 1]) ** 2; k = np.ones((3, 5)) / 15; L, R = (np.maximum(0, sg.fftconvolve(v, k, 'same')) for v in (L, R)); p = np.clip((R - L) / np.maximum(L + R, 1e-9), -1, 1); s = lambda x: 1 / (1 + np.exp(-x * 14)); r, l = s(p - .30), s(-p - .30); return l, 1 - np.minimum(1, l + r), r
    V = Z['Vocals']; l, c, r = pan(V); side = (V[:, 0] - V[:, 1]) / 2; von = onsets(np.abs(mono(V)), 8, 180, .10); put('voice', mono(V) * c, von); put('wide1', V[:, 0] * l * .5 + V[:, 1] * l * .5 + side * c * .7, von); put('wide2', V[:, 1] * r * .5 + V[:, 0] * r * .5 - side * c * .7, von)
    O = Z['Other']; l, c, r = pan(O); found = project_notes(song_dir, a, b); notes = found if len(found) > (b - a) * 1.2 else None; side = (O[:, 0] - O[:, 1]) / 2
    for nm, w, sg_ in (('left', l, 1), ('right', r, -1)): A = mono(O) * w + sg_ * side * (c * .8 + w); on = onsets(np.abs(A), 5, 260, .12); g = deal(on, 2, m); [put('%s%d' % (nm, k + 1), A * g[k][None], [o for o in on if g[k][min(m - 1, o + 1)] > .5]) for k in range(2)]
    A = mono(O) * c; on = notes or list(onsets(np.abs(A), 5, 260, .11)); g = deal(on, 5, m); [put('mid%d' % (k + 1), A * g[k][None], [o for o in on if g[k][min(m - 1, o + 1)] > .5]) for k in range(5)]
    return dict(parts=out, master=y, source=source, notes='the session' if notes else 'heard')


def heard(parts, floor=-38.0):
    """The parts loud enough to be a speaker's: within `floor` dB of the whole at their own loud moments (the 90th percentile of 50 ms)."""
    whole = sum(p[2] for p in parts); k = SR // 20; lv = lambda y: db(np.percentile(np.sqrt(np.square(y[:len(y) // k * k]).reshape(-1, k).mean(1)), 90)); ref = lv(whole); return [p for p in parts if lv(p[2]) - ref > floor]
