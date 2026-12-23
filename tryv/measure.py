"""Pace, pauses, pitch, energy, noise and what a transcriber hears, for every clip given. Writes out/measure.json."""
import sys, json, glob, re, warnings, numpy as np, librosa; warnings.filterwarnings('ignore')
from faster_whisper import WhisperModel
A = WhisperModel('base.en', compute_type='int8'); R = {}
for p in sys.argv[1:]:
    try:
        ws = [(x.word.strip(), x.start, x.end) for s in A.transcribe(p, word_timestamps=True, language='en', beam_size=1)[0] for x in s.words]
        y, sr = librosa.load(p, sr=16000, mono=True, duration=25); k = np.nonzero(np.abs(y) > .01)[0]; y = y[k[0]:k[-1]]; d = len(y) / sr; n = sum(1 for w in ws if w[1] < 25)
        r = librosa.feature.rms(y=y, frame_length=640, hop_length=160)[0]; db = 20 * np.log10(r + 1e-6); sp = np.percentile(db, 90); runs, c = [], 0
        for s in list(db < sp - 28) + [False]:
            if s: c += 1
            else: runs += [c / 100] if c >= 20 else []; c = 0
        f = librosa.pyin(y, fmin=60, fmax=420, sr=16000)[0]; f = f[np.isfinite(f)]; q = np.percentile(f, [10, 50, 90])
        R[p] = dict(sec=round(d, 1), wps=round(n / d, 2), speaking=round(n / max(.1, d - sum(runs)), 2), pauses=len(runs), pause=round(float(np.mean(runs or [0])), 2), f0=[int(x) for x in q], st=round(float((12 * np.log2(f / q[1])).std()), 1), floor=int(np.percentile(db, 3) - sp), heard=' '.join(w[0] for w in ws))
        print(p.split('/')[-1], R[p], flush=True)
    except Exception as e: print(p, 'failed', str(e)[:120], flush=True)
json.dump(R, open('out/measure.json', 'w'), indent=0)
