#!/usr/bin/env python3
"""Keeps a told film's bought reading in the repo: studio/dialogue/reads/<name>.ogg + .json, cut into its lines. No key and no money: it takes
what the workflow law-try bought (branch voice-cache, `git fetch origin voice-cache` first) and stops if a line was never read.

    python studio/dialogue/keep.py roommates"""
import base64, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
SR = 48000


def main():
    import numpy as np, soundfile as sf, cast, eleven, dialogue_video as D
    name = sys.argv[1]; d = D.load(name); git = lambda *a: subprocess.run(['git', *a], capture_output=True, check=True, cwd=HERE).stdout; got, paid = {}, 0
    paths = {p.split('.')[-3]: p for p in git('ls-tree', '-r', '--name-only', '--full-tree', 'origin/voice-cache').decode().split() if p.startswith('reads/')}
    def raw(text, voice, mood, page, sr, model):
        nonlocal paid; k = eleven.key_of(text, voice, mood, model)
        if k not in paths: sys.exit('never read: %s, %r' % (voice['name'], text))
        r = json.loads(git('show', 'origin/voice-cache:' + paths[k])); paid += r['credits']; y = eleven.samples(r, sr); eleven.sane(r, len(y) / sr); return y, [(w, max(0.0, a - eleven.LATE), b) for w, a, b in r['words']]
    eleven.raw = raw; L = d['spoken']
    for who, v in d['voices'].items():
        ks = [i for i, l in enumerate(L) if l['who'] == who]
        for i, r in zip(ks, eleven.read_lines([L[i]['read'] for i in ks], dict(getattr(cast, v), cap=0, tempo=d.get('tempo', {}).get(who, 1.0)), 'plain', '', SR, 'eleven_v4')): got[i] = r
    parts, rec, at = [], [], 0
    for i, l in enumerate(L): y, ws = got[i]; rec.append(dict(who=l['who'], text=l['text'], at=round(at / SR, 4), dur=round(len(y) / SR, 4), words=[(w, round(a, 3), round(b, 3)) for w, a, b in ws])); parts += [y, np.zeros(SR // 10, 'f4')]; at += len(y) + SR // 10
    os.makedirs(os.path.join(HERE, 'reads'), exist_ok=True); p = os.path.join(HERE, 'reads', name); sf.write('/tmp/keep-%d.wav' % os.getpid(), np.concatenate(parts), SR)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/tmp/keep-%d.wav' % os.getpid(), '-c:a', 'libopus', '-b:a', '96k', p + '.ogg'], check=True); os.remove('/tmp/keep-%d.wav' % os.getpid())
    with open(p + '.json', 'w') as f: json.dump(dict(credits=paid, lines=rec), f)
    for r in rec: print(r['who'], r['dur'], r['words'])
    print('credits', paid)


if __name__ == '__main__': main()
