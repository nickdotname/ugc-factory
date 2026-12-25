#!/usr/bin/env python3
"""Split a song's master into full-quality stems, and say honestly how good they are.

    python studio/stem_split.py SLUG OUTDIR            (needs: pip install "audio-separator[cpu]"; hours on a laptop)
    python studio/stem_split.py SLUG OUTDIR --score    (only the score, from stems already in OUTDIR)

BS-Roformer-SW (six stems: vocals drums bass guitar piano other), then the MDX23C drum splitter on the drum stem
(kick snare toms hh ride crash). 44.1 kHz stereo FLAC, gains as in the master, so the six add back up to it.
The score goes to OUTDIR/score.json:
  sum_db     how far under the master the leftover sits when the stems are added up (higher is better)
  bleed_db   how loud whatever is still in step with the voice is in the instrumental, against the voice itself, while
             someone sings (lower is better); the same number for the repo's small stems stands beside it
"""
import json, os, subprocess, sys
import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__)); SONGS = os.path.join(HERE, 'songs')
SIX = ('vocals', 'drums', 'bass', 'guitar', 'piano', 'other'); KIT = ('kick', 'snare', 'toms', 'hh', 'ride', 'crash')
MODEL, KITMODEL = 'BS-Roformer-SW.ckpt', 'MDX23C-DrumSep-aufr33-jarredou.ckpt'


def separate(wav, model, names, tmp):
    from audio_separator.separator import Separator
    os.makedirs(tmp, exist_ok=True)
    s = Separator(output_dir=tmp, model_file_dir='/tmp/models', output_format='WAV', normalization_threshold=1.0, amplification_threshold=0.0)
    s.load_model(model); files = s.separate(wav); print(model, files, flush=True)
    out = {}
    for f in files:
        low = os.path.basename(f).lower()
        for n in names:
            if '(%s)' % n in low or ('(hi-hat)' in low or '(hihat)' in low) and n == 'hh': out[n] = sf.read(os.path.join(tmp, os.path.basename(f)), always_2d=True, dtype='float32')[0]
    if set(out) != set(names): raise SystemExit('stems missing: %s from %s' % (set(names) - set(out), files))
    return out


def gains(stems, mix):
    """The splitter may turn a stem down to avoid clipping: the gains that make them add up to what they came from."""
    n = min([len(mix)] + [len(v) for v in stems.values()]); X = np.stack([v[:n].ravel() for v in stems.values()]).astype(np.float64)
    G = X @ X.T; g = np.linalg.solve(G + np.eye(len(G)) * 1e-6 * np.trace(G), X @ mix[:n].ravel().astype(np.float64))
    return dict(zip(stems, g))


def left_db(mix, parts):
    n = min([len(mix)] + [len(p) for p in parts]); r = mix[:n] - sum(p[:n] for p in parts)
    return round(float(10 * np.log10((mix[:n] ** 2).sum() / ((r ** 2).sum() + 1e-12))), 1)


def bleed_db(voice, inst, sr, words, stride=1):
    """What is left of the voice in the instrumental: per frequency, the part of it that moves with the voice
    (magnitude and phase) over the sung seconds, less what the same sum gives with the voice shifted by 3-9 s."""
    from scipy.signal import stft
    f, t, V = stft(voice, sr, nperseg=2048, noverlap=1024); _, _, I = stft(inst, sr, nperseg=2048, noverlap=1024)
    n = min(V.shape[1], I.shape[1]); V, I, t = V[:, :n], I[:, :n], t[:n]
    sung = np.zeros(n, bool)
    for a, b in words: sung |= (t >= a) & (t <= b)
    band = (f > 150) & (f < 8000); V, I = V[band], I[band]
    if sung.sum() < 50: return None
    def coh(shift):
        W = np.roll(V, shift, 1)[:, sung]; J = I[:, sung]; k = max(1, W.shape[1] // 40)      # in ~1 s pieces: the leak is not one filter for a whole song
        num = den = 0.0
        for i in range(0, W.shape[1] - k + 1, k):
            w, j = W[:, i:i + k], J[:, i:i + k]; c = (np.conj(w) * j).sum(1); num += (np.abs(c) ** 2 / ((np.abs(w) ** 2).sum(1) + 1e-9)).sum(); den += (np.abs(w) ** 2).sum()
        return num / (den + 1e-12)
    own = coh(0); chance = np.mean([coh(int(s * sr / 1024)) for s in (3, 5, 7, 9)])
    return round(float(10 * np.log10(max(own - chance, 1e-6))), 1)


def score(slug, out):
    sd = os.path.join(SONGS, slug); mix, sr = sf.read(os.path.join(sd, 'master.ogg'), always_2d=True, dtype='float32')
    S = {n: sf.read(os.path.join(out, n + '.flac'), always_2d=True, dtype='float32')[0] for n in SIX}
    D = {n: sf.read(os.path.join(out, n + '.flac'), always_2d=True, dtype='float32')[0] for n in KIT}
    words = [(w[1], w[1] + 0.25) for l in json.load(open(os.path.join(sd, 'lines.json'))) for w in l[1]]
    import librosa
    old = {}
    for n in ('Vocals', 'Drums', 'Bass', 'Other'):
        y, osr = sf.read(os.path.join(sd, 'stems', n + '.ogg'), dtype='float32'); old[n] = y if y.ndim == 1 else y.mean(1)
    lo = librosa.resample(mix.mean(1), orig_sr=sr, target_sr=osr); m = min([len(lo)] + [len(v) for v in old.values()])
    inst = sum(S[n] for n in SIX[1:]).mean(1)
    r = dict(slug=slug, model=MODEL, kit_model=KITMODEL, sum_db=left_db(mix, list(S.values())), old_sum_db=left_db(lo[:m], list(old.values())),
             kit_sum_db=left_db(S['drums'], list(D.values())), bleed_db=bleed_db(S['vocals'].mean(1), inst, sr, words),
             old_bleed_db=bleed_db(old['Vocals'][:m], (old['Drums'][:m] + old['Bass'][:m] + old['Other'][:m]), osr, words),
             level_db={n: round(float(20 * np.log10(np.sqrt((v ** 2).mean()) / np.sqrt((mix ** 2).mean()) + 1e-9)), 1) for n, v in {**S, **D}.items()})
    json.dump(r, open(os.path.join(out, 'score.json'), 'w'), indent=1); print(json.dumps(r), flush=True)
    return r


def main(slug, out):
    os.makedirs(out, exist_ok=True); mix, sr = sf.read(os.path.join(SONGS, slug, 'master.ogg'), always_2d=True, dtype='float32')
    k = 0.89 / max(1e-6, float(np.abs(mix).max())); wav = '/tmp/%s.wav' % slug; sf.write(wav, mix * k, sr, subtype='FLOAT')
    S = separate(wav, MODEL, SIX, '/tmp/six'); g = gains(S, mix * k); print('gains', g, flush=True)
    S = {n: v * (g[n] / k if 0.8 < g[n] < 1.25 else 1.0 / k) for n, v in S.items()}
    kd = 0.89 / max(1e-6, float(np.abs(S['drums']).max())); dw = '/tmp/%s_drums.wav' % slug; sf.write(dw, S['drums'] * kd, sr, subtype='FLOAT')
    D = separate(dw, KITMODEL, KIT, '/tmp/kit'); g = gains(D, S['drums'] * kd); print('gains', g, flush=True)
    D = {n: v * (g[n] / kd if 0.8 < g[n] < 1.25 else 1.0 / kd) for n, v in D.items()}
    for n, v in {**S, **D}.items():
        p = os.path.join(out, n + '.flac'); sf.write(p, np.clip(v[:len(mix)], -1, 1), sr, subtype='PCM_16')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-c:a', 'libvorbis', '-q:a', '6', os.path.join(out, n + '.ogg')], check=True)
    score(slug, out)


if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    (score if '--score' in sys.argv else main)(sys.argv[1], sys.argv[2])
