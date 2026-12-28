#!/usr/bin/env python3
"""From told blocks (studio/whatif/tell.py -> tell/out) to one reading a shot, as studio/whatif_video.py wants them in reads/<film>/.
    python studio/whatif/cut.py FILM          reads studio/whatif/FILM.json: "tell": "<script>.<voice>", and in each shot "cut": [["block", first word, last word (, pause before, dB)], ...]
A block may name another script: "bushwick_guy_b.tired-d2". Words count from 0; every cut is made in the silence round the words."""
import json, os, subprocess, sys
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(HERE, 'tell', 'out')


def main(name):
    F = json.load(open(os.path.join(HERE, name + '.json'))); D = os.path.join(HERE, 'reads', name); os.makedirs(D, exist_ok=True); out, sound = [], {}
    for s in F['film']:
        if not s.get('cut'): continue
        parts, words, at, sr = [], [], 0.0, 24000
        for b, i, j, *o in s['cut']:
            script, block = (b if '-' in b else F['tell'] + '-' + b).rsplit('-', 1); f = os.path.join(T, script); a, sr = sound.setdefault((f, block), sf.read(f + '-' + block + '.flac', dtype='float32')); W = next(x for x in json.load(open(f + '.json')) if x['id'] == block)['words']
            lo = (W[i - 1][2] + W[i][1]) / 2 if i else 0; lo = max(lo, W[i][1] - .10); hi = (W[j][2] + W[j + 1][1]) / 2 if j + 1 < len(W) else len(a) / sr; hi = min(hi, W[j][2] + .30)
            x = a[int(lo * sr):int(hi * sr)].copy(); k = int(.012 * sr); x[:k] *= np.linspace(0, 1, k); x[-k:] *= np.linspace(1, 0, k); p = o[0] if o else 0; x *= 10 ** ((o[1] if len(o) > 1 else 0) / 20); parts += [np.zeros(int(p * sr), 'float32'), x]; at += int(p * sr) / sr; words += [[w, round(at + a0 - lo, 3), round(at + a1 - lo, 3)] for w, a0, a1 in W[i:j + 1]]; at += len(x) / sr
        y = np.concatenate(parts); w = os.path.join(D, s['id'] + '.wav'); sf.write(w, y, sr); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', w, '-c:a', 'libvorbis', '-q:a', '6', w[:-3] + 'ogg'], check=True); os.remove(w)
        assert not s['words'] or len(words) == len(s['words']), (s['id'], [x[0] for x in words], s['words']); out.append(dict(id=s['id'], dur=round(len(y) / sr, 3), words=words)); room = s['half'] * F['beat'] / 2 - words[-1][2]; print('%-10s %4.1f s of %4.1f, %+.2f after the last word' % (s['id'], len(y) / sr, s['half'] * F['beat'] / 2, room))
    json.dump(out, open(os.path.join(D, 'words.json'), 'w'))


if __name__ == '__main__': main(sys.argv[1])
