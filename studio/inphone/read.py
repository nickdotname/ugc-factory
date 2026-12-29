#!/usr/bin/env python3
"""The voices of `inphone` films, free (Chatterbox, the invented voices of studio/voices/ref): every take is kept with its word times, so each line
can be chosen by itself.   read.py OUTDIR FILM   (on a runner)"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
SET = {'tell_guy_dry': dict(ex=(.45, .55, .65, .75), cfg=(.4, .35, .3, .35)), 'blue': dict(ex=(.55, .65, .75, .85), cfg=(.4, .35, .3, .35)),
       'kid': dict(ex=(.6, .75, .7, .9), cfg=(.4, .35, .3, .35)), 'woman': dict(ex=(.6, .7, .75, .85), cfg=(.4, .35, .3, .35))}
HEY = {'a': "He's probably just driving. Who are you? Oh, no.", 'b': "He's typing! He's typing! Everybody be cool.", 'c': "He's probably just driving."}
TWO = {'a': "Hi! I'm the double text. I know. I know.", 'b': "He stopped. He stopped typing.", 'c': "I'm the double text."}
CHAIR = {'a': "He does this every night. The hamper is right there. Right there.", 'b': "Every night. Don't. Do not. Don't you dare."}
READS = {'waiting': {'tell_guy_dry': HEY, 'blue': HEY, 'kid': TWO, 'woman': TWO}, 'chair': {'suit': CHAIR, 'elder': CHAIR}}
SET.update(suit=dict(ex=(.45, .55, .65, .5), cfg=(.45, .4, .35, .3)), elder=dict(ex=(.5, .6, .7, .55), cfg=(.4, .35, .3, .4)))


def main(out, film='waiting'):
    import numpy as np, soundfile as sf, torch, librosa, narrator as N
    os.makedirs(out, exist_ok=True); m, asr = N.models(); rec = []
    for who, todo in READS[film].items():
        v = N.VOICES[who] = dict(SET[who], ref=who, pace=3.3)
        for b, text in todo.items():
            N.conds(m, who)
            for k in range(4):
                torch.manual_seed(31 + 97 * k + ord(b)); y = np.asarray(m.generate(text, exaggeration=v['ex'][k % 4], cfg_weight=v['cfg'][k % 4], temperature=.8).squeeze(), 'float32').reshape(-1)
                h = [(x.word.strip(), float(x.start), float(x.end)) for s in asr.transcribe(librosa.resample(y, orig_sr=m.sr, target_sr=16000), word_timestamps=True, language='en', condition_on_previous_text=False)[0] for x in s.words]
                f = '%s-%s%d' % (who, b, k); sf.write(os.path.join(out, f + '.flac'), y, m.sr); r = dict(f=f, text=text, dur=round(len(y) / m.sr, 2), heard=' '.join(x[0] for x in h), words=N.fit(text, h) if h else [], pitch=N.pitch(y, m.sr)); rec.append(r); print('@@', f, r['dur'], r['pitch'], r['heard'], flush=True)
    with open(os.path.join(out, film + '.json'), 'w') as f: json.dump(rec, f, indent=0)


if __name__ == '__main__': main(*sys.argv[1:3])
