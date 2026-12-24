"""The stretch of the song and what its parts do in every picture: beats, and the level of drums, bass, melody and the whole spectrum from the stems."""
import json, os
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); FPS = 30; BARS = 16


def load(slug='wont-be-the-same-again', bar0=8, bars=BARS):
    d = os.path.join(REPO, 'studio', 'songs', slug); song = json.load(open(os.path.join(d, 'song.json'))); b = np.array(song['beat_times']); k = bar0 * 4; t0, t1 = float(b[k]), float(b[k + bars * 4]); n = round((t1 - t0) * FPS); beat = (t1 - t0) / (bars * 4); out = dict(slug=slug, title=song['title'], artist='Close Quarters', t0=t0, t1=t1, n=n, beat=beat, bars=bars)
    t = np.arange(n) / FPS + t0
    for name in ('Drums', 'Bass', 'Other'):
        x, sr = sf.read(f'{d}/stems/{name}.ogg'); x = x.mean(1) if x.ndim > 1 else x; e = np.array([np.sqrt((x[int((u - .01) * sr):int((u + .035) * sr)] ** 2).mean() + 1e-9) for u in t]); g = np.zeros(n); v = 0.
        for i in list(range(n)) * 2: v = max(e[i], v * .80); g[i] = v      # quick up, slow down, and it wraps round the loop
        out[name.lower()] = np.round(np.clip(g / np.percentile(g, 98), 0, 1), 3).tolist()
    x, sr = sf.read(f'{d}/master.ogg'); x = x.mean(1) if x.ndim > 1 else x; F = np.fft.rfftfreq(4096, 1 / sr); ed = np.geomspace(45, 9000, 17); S = []
    for u in t: a = np.abs(np.fft.rfft(x[int(u * sr) - 1024:int(u * sr) + 3072] * np.hanning(4096))); S.append([a[(F >= p) & (F < q)].mean() if ((F >= p) & (F < q)).any() else a[np.argmin(abs(F - p))] for p, q in zip(ed[:-1], ed[1:])])
    S = np.log10(np.array(S) + 1e-3); S = np.clip((S - np.percentile(S, 8, 0)) / (np.percentile(S, 99, 0) - np.percentile(S, 8, 0)), 0, 1); out['bands'] = np.round(S, 3).tolist(); return out


if __name__ == '__main__': import sys; json.dump(load(), open(sys.argv[1], 'w'))
