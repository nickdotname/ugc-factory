"""One short line in a few free voices, every take kept with its word times.  line_read.py LINES.json OUTDIR"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, soundfile as sf, torch, librosa, narrator as N
J = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True); m, asr = N.models(); rec = []
for who in (J.get('by') or J['voices']):
    N.conds(m, who)
    for b, text in (J['by'][who] if 'by' in J else J['lines']).items():
        for k in range(J.get('takes', 6)):
            torch.manual_seed(17 + 91 * k + ord(b[-1])); y = np.asarray(m.generate(text, exaggeration=(.7, .85, .6, .95, .75, .5)[k % 6], cfg_weight=(.4, .3, .35, .3, .45, .4)[k % 6], temperature=.8).squeeze(), 'float32').reshape(-1); sr = m.sr
            h = [(x.word.strip(), float(x.start), float(x.end)) for s in asr.transcribe(librosa.resample(y, orig_sr=sr, target_sr=16000), word_timestamps=True, language='en', condition_on_previous_text=False)[0] for x in s.words]
            f = '%s-%s%d' % (who, b, k); sf.write(os.path.join(out, f + '.flac'), y, sr); p = N.pitch(y, sr); rec.append(dict(f=f, dur=round(len(y) / sr, 2), heard=' '.join(x[0] for x in h), raw=h, pitch=p)); print('@@', f, rec[-1]['dur'], p, rec[-1]['heard'], flush=True)
json.dump(rec, open(os.path.join(out, 'takes.json'), 'w'), indent=0)
