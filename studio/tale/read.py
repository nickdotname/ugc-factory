#!/usr/bin/env python3
"""Buys (once) and keeps the readings of studio/tale/scripts.py: studio/tale/reads/<story>.ogg + .json. Runners only: the key is a GitHub secret.

    python studio/tale/read.py [story ...]          stories whose kept reading is not of today's words are read

One take a voice a story (studio/eleven.py read_lines), so a character keeps one breath. The renderer needs only the kept files."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
SR, MODEL = 48000, 'eleven_v4'


def fresh(name, lines):
    p = os.path.join(HERE, 'reads', name + '.json')
    if not os.path.exists(p): return False
    with open(p) as f: return [(l['who'], l['text']) for l in json.load(f)['lines']] == [(w, t) for w, t, _g in lines]


def main():
    import numpy as np, soundfile as sf, cast, eleven
    from tale import scripts as SC
    jobs = [n for n in (sys.argv[1:] or SC.S) if not fresh(n, SC.S[n])]
    os.makedirs(os.path.join(HERE, 'reads'), exist_ok=True)
    print('characters:', {n: sum(len(t) for _w, t, _g in SC.S[n]) for n in jobs})
    for n in jobs:
        got, lines = {}, SC.S[n]
        for who, v in SC.VOICES[n].items():
            ks = [i for i, l in enumerate(lines) if l[0] == who]
            for k, r in zip(ks, eleven.read_lines([lines[i][1] for i in ks], getattr(cast, v), SC.MOOD[n], 'tale', SR, MODEL)): got[k] = r
        parts, rec, at = [], [], 0
        for i, (who, text, _g) in enumerate(lines):
            y, ws = got[i]; rec.append(dict(who=who, text=text, at=round(at / SR, 4), dur=round(len(y) / SR, 4), words=ws)); parts += [y, np.zeros(SR // 10, 'f4')]; at += len(y) + SR // 10
        sf.write('/tmp/tale.wav', np.concatenate(parts), SR); p = os.path.join(HERE, 'reads', n)
        if os.system('ffmpeg -v error -y -i /tmp/tale.wav -c:a libopus -b:a 80k %s.ogg' % p): sys.exit('ffmpeg')
        with open(p + '.json', 'w') as f: json.dump(dict(voices=SC.VOICES[n], lines=rec), f)
        print(n, round(at / SR, 1), 's')


if __name__ == '__main__': main()
