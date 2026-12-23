"""Word times against a transcriber's, and one mind topic through its planner."""
import json, os, re, sys; sys.path[:0] = ['studio', 'studio/animkit', 'studio/mathviz']
import cast, eleven, voice, numpy as np, soundfile as sf
os.environ['CQ_ELEVEN_PAGES'] = 'mind'
from faster_whisper import WhisperModel
A = WhisperModel('small.en', compute_type='int8'); k = lambda w: re.sub(r'[^a-z]', '', w.lower())
D = [v['lines'] for v in json.load(open('studio/show/voice/day1/read.json'))]; P = eleven.read_lines([' '.join(p) for p in D], cast.ED, 'brisk', 'show', model='eleven_v4'); d = []
for y, w in P:
    sf.write('/tmp/p.wav', y, 48000); h = [(k(x.word), x.start) for s in A.transcribe('/tmp/p.wav', word_timestamps=True, language='en')[0] for x in s.words]; j = 0
    for t, s, _e in w:
        m = next((i for i in range(j, min(len(h), j + 4)) if h[i][0] == k(t)), None)
        if m is not None: d.append(s - h[m][1]); j = m + 1
d = np.array(d); print('word starts, ElevenLabs minus transcriber: n %d, median %+.3f s, middle 80%% %+.3f..%+.3f, worst %.3f' % (len(d), np.median(d), *np.percentile(d, [10, 90]), np.abs(d).max()))
import mind_video as M
t = 'deja_vu' if 'deja_vu' in M.S.TOPICS else sorted(M.S.TOPICS)[0]; g = [i * .5 for i in range(400)]; got = M.voiced(t, 'calm', g, 20.0, 'x'); print('mind', t, voice.engine(), None if not got else (got[0]['dur'], got[0]['voice']))
import time; print('after', eleven.account(), 'ledger', eleven.store().spent(eleven.today()), eleven.store().spent('2026-12-22'))
