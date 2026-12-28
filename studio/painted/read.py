#!/usr/bin/env python3
"""The voices of `painted` films, free (Chatterbox in invented voices, as studio/whatif/tell.py): every take of every breath is kept, with its
word times, so that each line can be chosen by itself.  A runner's python:  read.py VOICE OUTDIR"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
SET = {'guy_soft': dict(ex=(.45, .55, .5, .65), cfg=(.4, .35, .35, .3), pace=2.9), 'guy_dry': dict(ex=(.5, .6, .55, .7), cfg=(.4, .35, .3, .35), pace=3.3),
       'flat': dict(ex=(.35, .45, .4, .5), cfg=(.5, .45, .4, .5), pace=3.0), 'elder': dict(ex=(.45, .6, .5, .35), cfg=(.4, .3, .35, .45), pace=2.9)}
GUY = {'a': "Hi. I lost an umbrella. Um, just the black one.", 'b': "I didn't know I lost that. Wait. That's my grandpa.",
       'c': "I can't carry all this. I took the bus. Is there, like, a storage fee?", 'd': "And this one? Is he mad at me?"}
CLERK = {'a': "You've lost eleven. They're all the black one.", 'b': "While you're here. The summer you were nine.", 'c': "Nobody does. They come in about the umbrella.",
         'd': "The night shift loves him. You've been paying it.", 'e': "That's you. The one who kept drawing.", 'f': "No. He thinks you went to get a pencil."}
LAUGH = {'l1': "Heh heh heh. Ha ha ha ha! Oh, dear. Ha ha!", 'l2': "Ha! Ha ha ha ha ha. Oh, ho ho, that's good."}


def main(who, out):
    import numpy as np, soundfile as sf, torch, librosa, narrator as N
    N.VOICES[who] = dict(SET[who], ref=who if who == 'elder' else 'tell_' + who); os.makedirs(out, exist_ok=True); m, asr = N.models(); v = N.VOICES[who]; rec = []
    todo = dict(GUY if who.startswith('guy') else CLERK)
    if who == 'elder': todo.update(LAUGH)
    for b, text in todo.items():
        N.conds(m, who)
        for k in range(5):
            torch.manual_seed(31 + 97 * k + ord(b[0])); y = np.asarray(m.generate(text, exaggeration=v['ex'][k % 4], cfg_weight=v['cfg'][k % 4], temperature=.8).squeeze(), 'float32').reshape(-1); sr = m.sr
            h = [(x.word.strip(), float(x.start), float(x.end)) for s in asr.transcribe(librosa.resample(y, orig_sr=sr, target_sr=16000), word_timestamps=True, language='en', condition_on_previous_text=False)[0] for x in s.words]
            f = '%s-%s%d' % (who, b, k); sf.write(os.path.join(out, f + '.flac'), y, sr); r = dict(f=f, text=text, dur=round(len(y) / sr, 2), heard=' '.join(x[0] for x in h), raw=h, words=N.fit(text, h) if h else [], pitch=N.pitch(y, sr)); rec.append(r); print('@@', f, r['dur'], r['pitch'], r['heard'], flush=True)
    json.dump(rec, open(os.path.join(out, who + '.json'), 'w'), indent=0)


if __name__ == '__main__': main(*sys.argv[1:3])
