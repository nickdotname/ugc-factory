#!/usr/bin/env python3
"""The one spoken line of a `made` film, read by the storyteller (Chatterbox's stock voice, free): several takes, each with what a recogniser hears.
    read.py PLACE OUTDIR     (on a runner)"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))


def main(place, out):
    import numpy as np, soundfile as sf, torch, librosa, narrator as N
    with open(os.path.join(HERE, '..', 'data', 'made', place + '.json')) as f: text = json.load(f)['hook']
    os.makedirs(out, exist_ok=True); m, asr = N.models(); rec = []
    N.conds(m, 'narrator')
    for k in range(10):
        ex, cfg = ((.6, .4), (.75, .35), (.7, .3), (.5, .45), (.85, .35))[k % 5]; torch.manual_seed(101 + 37 * k); y = np.asarray(m.generate(text, exaggeration=ex, cfg_weight=cfg, temperature=.8).squeeze(), 'float32').reshape(-1)
        w = [(x.word.strip(), round(float(x.start), 2), round(float(x.end), 2)) for s in asr.transcribe(librosa.resample(y, orig_sr=m.sr, target_sr=16000), word_timestamps=True, language='en', condition_on_previous_text=False)[0] for x in s.words]
        f = '%s-hook-%d' % (place, k); sf.write(os.path.join(out, f + '.flac'), y, m.sr); rec.append(dict(f=f, dur=round(len(y) / m.sr, 2), words=w)); print('@@', rec[-1], flush=True)
    with open(os.path.join(out, place + '-hook.json'), 'w') as f: json.dump(rec, f)


if __name__ == '__main__': main(*sys.argv[1:3])
