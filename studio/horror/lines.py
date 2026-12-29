"""The voices of the night light: Kokoro's free ones. A runner only.   python lines.py OUT"""
import sys, os, json, numpy as np, soundfile as sf
from kokoro import KPipeline
out = sys.argv[1]; os.makedirs(out, exist_ok=True); rows = []; P = {k: KPipeline(lang_code=k, repo_id='hexgrad/Kokoro-82M') for k in 'ab'}
TELL = ['You wake up in a mall that closed in nineteen ninety-eight.', 'If she sees your eyes open... you stay.', 'Forty beds. Someone is asleep in every one.', 'They all have a tag, with a date on it. Yours is blank.', 'Then the escalator starts.', 'And she comes up.', 'She tucks them in. She counts them.', 'You close your eyes.', 'Almost.']
HER = ['Thirty-seven.', 'Thirty-eight.', 'Thirty-nine.', 'Forty.', 'Shhhh.']
for who, lines, voices, speeds in (('tell', TELL, ('bm_george', 'bm_lewis', 'am_onyx', 'am_michael', 'af_heart'), (.78, .88)), ('her', HER, ('af_nicole',), (.65, .8))):
    for i, t in enumerate(lines):
        for v in voices:
            for s in speeds: y = np.concatenate([np.asarray(r.audio) for r in P[v[0]](t, voice=v, speed=s)]); f = '%s%d_%s_%d.wav' % (who, i, v, s * 100); sf.write(os.path.join(out, f), y, 24000); rows.append([f, round(len(y) / 24000, 2)])
json.dump(rows, open(os.path.join(out, 'takes.json'), 'w')); print(rows)
