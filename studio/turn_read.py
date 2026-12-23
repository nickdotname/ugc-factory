#!/usr/bin/env python3
"""Reads the scripts of style `turn` with the free voice (Kokoro) and keeps them: studio/turn/reads/<script>.ogg + .json (line and word
times), so a film is timed the same everywhere and needs no model to render. Run where huggingface.co can be reached (Actions).

    python studio/turn_read.py [--voice am_michael] [--out DIR] [script ...]"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from turn.scripts import S, DRAWN


def read(sid, out, name=None):
    import numpy as np, soundfile as sf, tempfile, voice
    s = S[sid]; v = name or s['voice']; tmp = tempfile.mkdtemp(prefix='turn-'); at, parts, lines = 0.0, [], []
    for i, (_part, text, speed, _gap) in enumerate(s['lines']):
        w, d, ws = voice.speak(text, voice=v, speed=speed, out_wav=os.path.join(tmp, '%d.wav' % i), tail=.12)
        y, _ = sf.read(w, dtype='float32'); parts += [y, np.zeros(int(.15 * voice.SR), 'f4')]
        lines.append(dict(text=text, at=round(at, 3), dur=round(len(y) / voice.SR, 3), words=[[a, round(b, 3), round(c, 3)] for a, b, c in ws])); at += len(y) / voice.SR + int(.15 * voice.SR) / voice.SR
    os.makedirs(out, exist_ok=True); wav = os.path.join(tmp, 'all.wav'); sf.write(wav, np.concatenate(parts), voice.SR)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-c:a', 'libopus', '-b:a', '64k', os.path.join(out, sid + '.ogg')], check=True)
    with open(os.path.join(out, sid + '.json'), 'w') as f: json.dump(dict(voice=v, engine='kokoro', lines=lines), f, ensure_ascii=False)
    print(sid, v, '%.1f s' % at, [l['dur'] for l in lines], flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]; opt = {k: a[a.index(k) + 1] for k in ('--voice', '--out') if k in a}
    ids = [x for i, x in enumerate(a) if not x.startswith('--') and (i == 0 or a[i - 1] not in opt)] or DRAWN
    for sid in ids: read(sid, opt.get('--out', os.path.join(HERE, 'turn', 'reads')), opt.get('--voice'))
