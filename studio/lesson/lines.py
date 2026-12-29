"""The spoken lines of the lesson films: Kokoro's free voices. A runner only.   python lines.py OUT"""
import sys, os, json, numpy as np, soundfile as sf
from kokoro import KPipeline
out = sys.argv[1]; os.makedirs(out, exist_ok=True); rows = []; P = {k: KPipeline(lang_code=k, repo_id='hexgrad/Kokoro-82M') for k in 'ab'}
G = ('bf_isabella',); K = ('am_puck', 'am_liam', 'am_eric')
SAY = [('m_one', 'You have one pizza.', G, (.8, .95)), ('m_half', 'I take half.', G, (.8, .95)), ('m_what', 'What do you have?', G, (.8, .95)), ('m_enemy', 'An enemy.', K, (.75, .9)),
       ('g_use', 'Use, "again", in a sentence.', G, (.85, .95)), ('g_again', 'Again.', ('am_liam', 'am_puck'), (.85, 1.)), ('g_again2', 'Again!', ('am_liam', 'am_puck'), (.85, 1.)), ('g_sent', 'In a sentence.', G, (.8, .95)), ('g_more', 'Once more.', G, (.8, .95))]
for k, text, voices, speeds in SAY:
    for v in voices:
        for s in speeds: y = np.concatenate([np.asarray(r.audio) for r in P[v[0]](text, voice=v, speed=s)]); f = '%s_%s_%d.wav' % (k, v, s * 100); sf.write(os.path.join(out, f), y, 24000); rows.append([f, round(len(y) / 24000, 2)])
json.dump(rows, open(os.path.join(out, 'takes.json'), 'w')); print(rows)
