#!/usr/bin/env python3
"""The free voice for a script the paid guard refused (2026-12-25: `voice` and `thoughts`): Kokoro, a little slower than it speaks by itself, each line cut
to its sound and its last word ending where the sound does (Kokoro's own times run on into the silence). Same files as factlyric_read.py, which replaces
them with the series' narrator on a day the guard has room:  python studio/factlyric_read.py voice thoughts

    python studio/factlyric/free.py --out DIR script ..."""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
SPEED, VOICE, SR = .87, 'am_michael', 48000


def read(sid, out):
    import numpy as np, soundfile as sf, voice
    from factlyric.scripts import S
    parts, rows, t = [], [], 0.0
    for l in S[sid]['lines']:
        w, _d, ws = voice.speak(l, voice=VOICE, speed=SPEED, out_wav=tempfile.mktemp(suffix='.wav'), tail=.1); y, r = sf.read(w, dtype='float32'); y = np.interp(np.arange(int(len(y) * SR / r)) * r / SR, np.arange(len(y)), y).astype('f4')
        n = SR // 100; e = np.sqrt((y[:len(y) // n * n].reshape(-1, n) ** 2).mean(1)); on = np.flatnonzero(e > .012); a = max(0, on[0] * .01 - .05); b = on[-1] * .01 + .01; y = y[int(a * SR):int((b + .12) * SR)]
        ws = [[x, max(0., u - a), min(v, b) - a] for x, u, v in ws]; ws[-1][2] = b - a
        for i, x in enumerate(l.split()):                                  # the script's own spelling, commas and stops: the captions break their rows at them
            if len(ws) == len(l.split()): ws[i][0] = x
        d = len(y) / SR; rows.append(dict(text=l, at=round(t, 3), dur=round(d, 3), words=[[x, round(u, 3), round(v, 3)] for x, u, v in ws])); parts += [y, np.zeros(int(.1 * SR), 'f4')]; t += d + .1
    os.makedirs(out, exist_ok=True); wav = tempfile.mktemp(suffix='.wav'); sf.write(wav, np.concatenate(parts), SR); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-c:a', 'libopus', '-b:a', '96k', os.path.join(out, sid + '.ogg')], check=True)
    with open(os.path.join(out, sid + '.json'), 'w', encoding='utf-8') as f: json.dump(dict(voice=VOICE, engine='kokoro', credits=0, lines=rows), f, ensure_ascii=False)
    print(sid, VOICE, '%.1f s' % t, [r['dur'] for r in rows], flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]; i = a.index('--out'); out = a[i + 1]; del a[i:i + 2]
    for sid in a: read(sid, out)
