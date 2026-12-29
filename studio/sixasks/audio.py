#!/usr/bin/env python3
"""The sound of a `sixasks` film. The song is never touched but for one thing: in the middle its singer is taken out (master minus the separated vocal,
so the band is the master's own, sample for sample) and a dry voice talks there; before and after it is the plain master.
    audio.py hits HIFI OUT       what the drums, bass and singer do, 30 times a second (json, no sound leaves the runner but the mix)
    audio.py mix HIFI VOICES OUT the mix (wav) and its measurements"""
import json, os, subprocess, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt, resample_poly
H = os.path.dirname(os.path.abspath(__file__)); C = json.load(open(H + '/street.json')); SR = 44100
db = lambda x: 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-9)


def master():
    w = '/tmp/master_cut.wav'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '%s/../songs/%s/master.ogg' % (H, C['song']), '-ar', str(SR), '-ac', '2', '-c:a', 'pcm_f32le', w], check=True)
    y = sf.read(w, always_2d=True, dtype='float64')[0]; a, b = round(C['start'] * SR), round(C['end'] * SR); return y[a:b]


def lag(d):
    """How many samples the separated parts sit late (+) or early against the master as decoded here, measured on their sum."""
    m = json.load(open(d + '/meta.json')); a = round(C['start'] * SR) - round(m['start'] * SR); y = sum(sf.read('%s/%s.flac' % (d, n), always_2d=True, dtype='float64')[0].mean(1) for n in ('Drums', 'Bass', 'Vocals', 'Other')); M = master().mean(1); n = 1 << 21; w = 8 * SR; x = M[w:w + 10 * SR]; z = y[a + w - 4 * SR // 4:a + w + 11 * SR]; c = np.fft.irfft(np.fft.rfft(z, n) * np.conj(np.fft.rfft(x, n)), n)[:2 * SR]; k = int(np.argmax(np.abs(c))); L = k - SR; q = y[a + w + L:a + w + L + len(x)]; g = float(q @ x / (q @ q)); return L, g, db(x - g * q) - db(x)


_L = {}
def stem(d, n):
    if d not in _L: _L[d] = lag(d); print('parts against the master: %d samples, gain %.4f, left over %.1f dB' % _L[d], flush=True)
    m = json.load(open(d + '/meta.json')); y = sf.read('%s/%s.flac' % (d, n), always_2d=True, dtype='float64')[0]; a = round(C['start'] * SR) - round(m['start'] * SR) + _L[d][0]; y = y * _L[d][1]; return y[a:a + round(C['end'] * SR) - round(C['start'] * SR)]


def hits(d, out):
    dr, ba, vo = (stem(d, n).mean(1) for n in ('Drums', 'Bass', 'Vocals')); band = lambda x, a, b: sosfiltfilt(butter(4, [a, b], 'band', fs=SR, output='sos'), x); R = {}
    for k, x in (('kick', band(dr, 35, 110)), ('snare', band(dr, 180, 2500)), ('hat', band(dr, 6000, 10500)), ('bass', band(ba, 30, 400)), ('voice', band(vo, 150, 5000))):
        n = SR // 120; e = np.sqrt(np.convolve(x ** 2, np.ones(n) / n, 'same'))[::SR // 300]; e = e / (np.percentile(e, 99.7) + 1e-9); on = []           # 300 a second
        if k in ('kick', 'snare', 'hat'):
            r = np.maximum(0, e - np.r_[np.zeros(6), e[:-6]])
            for i in range(3, len(r) - 3):
                if r[i] > .28 and r[i] == r[max(0, i - 12):i + 13].max(): on.append([round(i / 300, 3), round(float(min(1, r[i])), 2)])
        R[k] = dict(level=[round(float(min(1.2, e[i * 10:i * 10 + 10].max())), 3) for i in range(len(e) // 10)], on=on)
        print(k, len(on), 'hits')
    m = master().mean(1); n = SR // 30; E = np.geomspace(45, 12000, 13); sp = np.array([np.abs(np.fft.rfft(np.pad(m, (2048, 2048))[i * n:i * n + 4096] * np.hanning(4096))) for i in range(len(m) // n)]); f = np.fft.rfftfreq(4096, 1 / SR); b = np.array([[np.sqrt((s[(f >= x) & (f < y)] ** 2).mean()) for x, y in zip(E, E[1:])] for s in sp]); R['bands'] = [[round(float(v), 3) for v in q] for q in np.clip(b / np.percentile(b, 98, axis=0), 0, 1.1)]
    os.makedirs(out, exist_ok=True); json.dump(R, open(out + '/hits.json', 'w'))


def mix(d, vd, out):
    M, V = master(), stem(d, 'Vocals'); n = min(len(M), len(V)); M, V = M[:n], V[:n]; t = np.arange(n) / SR + C['start']
    hold = np.clip((t - C['vocal_out']) / .03 + .5, 0, 1) * np.clip((C['vocal_in'] - t) / .03 + .5, 0, 1); hold = hold * hold * (3 - 2 * hold); band = M - V * hold[:, None]
    say = np.zeros(n); rec = {}; J = {r['id']: r for r in json.load(open(vd + '/voice.json'))}
    for s in C['say']:
        y, sr = sf.read('%s/%s.wav' % (vd, s['id'])); y = y if y.ndim == 1 else y.mean(1); y = resample_poly(y, SR, sr) if sr != SR else y
        i = round((C['cuts'][s['id']] - C['start'] + (.10 if s['id'] != 'back' else .22)) * SR); y = y[:n - i]; say[i:i + len(y)] += y / (np.sqrt(np.mean(y[np.abs(y) > .02] ** 2)) + 1e-9) * .1; rec[s['id']] = [round(i / SR, 3), round((i + len(y)) / SR, 3), J[s['id']].get('words')]
    lo = sosfiltfilt(butter(2, 95, 'high', fs=SR, output='sos'), say); pres = sosfiltfilt(butter(2, [2200, 5200], 'band', fs=SR, output='sos'), lo); say = lo + .45 * pres
    e = np.sqrt(np.convolve(say ** 2, np.ones(1764) / 1764, 'same')); say = say * np.minimum(1, (np.maximum(e, 1e-6) / .1) ** -.45)       # an even voice
    on = np.abs(say) > .01; vo = db(V[(t < C['vocal_out']) & (np.abs(V[:, 0]) > .02)]); g = 10 ** ((vo + float(os.environ.get('OVER', 3.5)) - db(say[on])) / 20); say *= g      # it sits where the singer sat, a touch over
    y = band + say[:, None]; k = np.abs(y).max(1); lim = np.ones(n)                                             # only the peaks the voice adds are held, never the band under them
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    top = max(.98, np.abs(M).max()); need = np.minimum(1, (top - np.abs(band).max(1)) / np.maximum(np.abs(say), 1e-9)).clip(.75, 1); need = uniform_filter1d(minimum_filter1d(need, 529), 265); y = band + (say * need)[:, None]; hot = np.abs(say) > 1e-6; z = np.abs(y[hot]); y[hot] = np.sign(y[hot]) * np.where(z > .9, .9 + .1 * np.tanh((z - .9) / .1), z)
    f = round(.03 * SR); y[-f:] *= np.linspace(1, 0, f)[:, None]; os.makedirs(out, exist_ok=True); sf.write(out + '/mix.wav', y.astype(np.float32), SR, subtype='FLOAT')
    a, b = C['vocal_out'], C['vocal_in']; q = lambda x, u, v: db(x[(t >= u) & (t < v)]); I = M - V; bar = C['beat'] * 4
    m = dict(peak=float(np.abs(y).max()), opening_minus_master=q(y - M, C['start'], a - .1), ending_minus_master=q(y[:-f] - M[:-f], b + .1, C['end']) if 0 else float(db((y - M)[(t > b + .1) & (t < C['end'] - .04)])),
             band_in_middle_minus_instrumental=q(band - I, a + .1, b - .1), master=q(M, a, b), instrumental=q(I, a, b), singer=q(V, C['start'], a), talk=float(db(say[on])), talk_held_db=float(20 * np.log10(need[on].mean())),
             band_only={k: {'before': round(q(I, c - bar, c), 1), 'after': round(q(I, c, c + bar), 1)} for k, c in (('out', a), ('in', b))},
             step={k: float(np.abs(np.diff(band[(t > c - .05) & (t < c + .05)], axis=0)).max() / np.abs(np.diff(M[(t > c - 1) & (t < c + 1)], axis=0)).max()) for k, c in (('out', a), ('in', b))},
             band_at_most=float(np.abs(band).max()), master_at_most=float(np.abs(M).max()), voice_over_band_1k_4k=None, parts=_L[d], singer_in_band=float(np.sum((M - V) * V) / np.sum(V * V)))
    bp = butter(4, [1000, 4000], 'band', fs=SR, output='sos'); m['voice_over_band_1k_4k'] = float(db(sosfiltfilt(bp, say * need)[on]) - db(sosfiltfilt(bp, band[:, 0])[on])); m['singer_over_band_1k_4k'] = float(db(sosfiltfilt(bp, V[:, 0])[np.abs(V[:, 0]) > .02]) - db(sosfiltfilt(bp, I[:, 0])[np.abs(V[:, 0]) > .02]))
    m['voices'] = rec; json.dump(m, open(out + '/mix.json', 'w'), indent=1); print(json.dumps({k: v for k, v in m.items() if k != 'voices'}, indent=1)); print({k: v[:2] for k, v in rec.items()})


if __name__ == '__main__': {'hits': hits, 'mix': mix}[sys.argv[1]](*sys.argv[2:])
