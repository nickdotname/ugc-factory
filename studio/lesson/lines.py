"""The spoken lines of the lesson film: Kokoro's free voices. A runner only.   python lines.py OUT"""
import sys, os, json, numpy as np, soundfile as sf
from kokoro import KPipeline
out = sys.argv[1]; os.makedirs(out, exist_ok=True); rows = []
P = {'b': KPipeline(lang_code='b', repo_id='hexgrad/Kokoro-82M'), 'a': KPipeline(lang_code='a', repo_id='hexgrad/Kokoro-82M')}
SAY = [('ask', 'What is the capital of France?', ('bf_emma', 'bf_isabella', 'bf_alice', 'bf_lily'), (.85, .95)), ('yes', 'Correct.', ('bf_emma', 'bf_isabella', 'bf_alice', 'bf_lily'), (.8, .95)),
       ('grade', 'That is also your grade.', ('bf_emma', 'bf_isabella', 'bf_alice', 'bf_lily'), (.8, .95)), ('grade2', "That's also your grade.", ('bf_emma', 'bf_isabella'), (.8, .95)), ('eff', 'F.', ('am_puck', 'am_adam', 'am_echo', 'am_eric', 'am_liam'), (.8, 1.)), ('eff2', 'Um... F?', ('am_puck', 'am_adam', 'am_echo', 'am_eric', 'am_liam'), (.8, 1.))]
for k, text, voices, speeds in SAY:
    for v in voices:
        for s in speeds:
            y = np.concatenate([np.asarray(r.audio) for r in P[v[0]](text, voice=v, speed=s)]); f = '%s_%s_%d.wav' % (k, v, s * 100); sf.write(os.path.join(out, f), y, 24000); rows.append([f, round(len(y) / 24000, 2)])
json.dump(rows, open(os.path.join(out, 'takes.json'), 'w')); print(rows)
