#!/usr/bin/env python3
"""Cuts the chosen breaths out of read.py's takes:  pick.py TAKES_DIR FILM.  PICK: moment -> (take, first word, last word)."""
import json, os, subprocess, sys
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__))
PICK = {'chair': {'every': ('suit-a1', 0, 4), 'hamper': ('suit-a1', 5, 9), 'dont': ('suit-b2', 2, 2)},
        'waiting': {'driving': ('blue-c2', 0, 3), 'double': ('woman-a2', 0, 4), 'ohno': ('blue-a0', 7, 8), 'know': ('woman-a2', 5, 6), 'typing': ('blue-b1', 0, 3), 'stopped': ('woman-b2', 0, 1)}}


def main(d, film):
    out = {}; rec = {}
    for f in os.listdir(d):
        if f.endswith('.json'):
            with open(os.path.join(d, f)) as h: rec.update({r['f']: r for r in json.load(h)})
    for name, (take, i, j) in PICK[film].items():
        y, sr = sf.read(os.path.join(d, take + '.flac'), dtype='float32'); W = rec[take]['words']; n = int(.01 * sr); e = np.sqrt((y[:len(y) // n * n].reshape(-1, n) ** 2).mean(1)); q = max(.006, .05 * float(e.max()))
        def quiet(t0, t1):                                               # the middle of the quietest 40 ms between two words
            a, b = max(0, int(t0 * 100)), max(int(t1 * 100), int(t0 * 100) + 5); b = min(b, len(e)); s = np.convolve(e[a:b], np.ones(4) / 4, 'valid'); return (a + int(s.argmin()) + 2) / 100
        a = quiet((W[i - 1][1] + W[i][1]) / 2, W[i][1] + .06) if i else 0.; b = quiet(W[j][1] + .15, W[j + 1][1] + .04) if j + 1 < len(W) else len(y) / sr
        on = np.flatnonzero(e[int(a * 100):int(b * 100)] > q); s0, s1 = a + on[0] / 100, a + (on[-1] + 1) / 100; c0, c1 = max(a, s0 - .03), min(b, s1 + .10); z = y[int(c0 * sr):int(c1 * sr)].copy(); k = int(.02 * sr); z[:k // 2] *= np.linspace(0, 1, k // 2); z[-k:] *= np.linspace(1, 0, k)
        ws = [[w, max(u, s0) - s0, min(max(v, u + .05), s1) - s0] for w, u, v in W[i:j + 1]]; ws[-1][2] = s1 - s0; out[name] = dict(take=take, lead=round(s0 - c0, 3), words=[[w, round(u, 3), round(v, 3)] for w, u, v in ws]); sf.write(os.path.join(HERE, 'reads', film + '-' + name + '.flac'), z, sr); print(name, take, '%.2f s' % (s1 - s0), ' '.join(w for w, _u, _v in ws), 'gap before cut %.4f %.4f' % (e[min(len(e) - 1, int(a * 100))], e[min(len(e) - 1, int(b * 100))]))
    with open(os.path.join(HERE, 'reads', film + '.json'), 'w') as h: json.dump(out, h, indent=0)


if __name__ == '__main__': os.makedirs(os.path.join(HERE, 'reads'), exist_ok=True); main(*sys.argv[1:3])
