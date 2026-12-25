#!/usr/bin/env python3
"""Reads the scripts of style `factlyric` once and keeps them: studio/factlyric/reads/<script>.ogg + .json (words and their times), so a
film is timed the same everywhere and nothing is bought when it is drawn. Run on Actions (the key is a secret there).

    python studio/factlyric_read.py [--out DIR] [script ...]

ElevenLabs through studio/eleven.py (its guard, its ledger, its cache: the same words are never paid for twice). If the guard refuses, the
free voice (Kokoro) reads that script whole."""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from factlyric.scripts import S, DRAWN
FREE = 'am_michael'


def read(sid, out):
    import numpy as np, soundfile as sf, tempfile, cast, eleven
    pg = cast.PAGES['factlyric']; v = pg['roles']['narrator']; lines = S[sid]['lines']; parts, words, at, credits, SR = [], [], [], 0, 48000
    try:
        got = eleven.read_lines(lines, v, pg['mood'], 'factlyric', SR, pg['model']); who = 'eleven'; rec = eleven.held(eleven.script(lines, pg['mood']), v, pg['mood'], pg['model']); credits = rec['credits']; name = v['name']
    except eleven.Unavailable as e:
        print('::warning::%s: the free voice (%s)' % (sid, e), flush=True); import voice; got = []; who, name = 'kokoro', FREE
        for l in lines:
            w, _d, ws = voice.speak(l, voice=FREE, speed=1.0, out_wav=tempfile.mktemp(suffix='.wav'), tail=.1); y, r = sf.read(w, dtype='float32'); y = np.interp(np.arange(int(len(y) * SR / r)) * r / SR, np.arange(len(y)), y).astype('f4'); got.append((y, ws))
    t = 0.0; rows = []
    for l, (y, ws) in zip(lines, got): rows.append(dict(text=l, at=round(t, 3), dur=round(len(y) / SR, 3), words=[[a, round(float(b), 3), round(float(c), 3)] for a, b, c in ws])); parts += [y, np.zeros(int(.1 * SR), 'f4')]; t += len(y) / SR + int(.1 * SR) / SR
    os.makedirs(out, exist_ok=True); wav = tempfile.mktemp(suffix='.wav'); sf.write(wav, np.concatenate(parts), SR); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-c:a', 'libopus', '-b:a', '96k', os.path.join(out, sid + '.ogg')], check=True)
    with open(os.path.join(out, sid + '.json'), 'w', encoding='utf-8') as f: json.dump(dict(voice=name, engine=who, credits=credits, lines=rows), f, ensure_ascii=False)
    print(sid, who, name, 'credits', credits, '%.1f s' % t, [r['dur'] for r in rows], flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]; out = os.path.join(HERE, 'factlyric', 'reads')
    if '--out' in a: i = a.index('--out'); out = a[i + 1]; del a[i:i + 2]
    for sid in a or DRAWN: read(sid, out)
