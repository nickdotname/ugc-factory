"""What a push to nycmore-try asks for (its message, in $M), as outputs for the workflow."""
import json, os, re
from times import FILMS
N = {k: f.N for k, f in FILMS.items()}; N['turn'] = 8


def plan(msg, n=N):
    w = (msg.split('\n')[0].split() + [''] * 6); film = next((x for x in w if x in n), None); num = [x for x in w[1:] if re.fullmatch(r'\d+', x)]; old = ''; jobs = []; what = 'none'
    if film and w[0] == 'stills': f = [int(x) for x in w[2].split(',')]; num = [x for x in w[3:] if x.isdigit()]; what = 'stills'
    elif film and w[0] == 'film': f = list(range(n[film])); what = 'film'
    elif film and w[0] == 'patch': old = w[1]; f = sorted({i for r in w[3].split(',') for i in range(int(r.split('-')[0]), int(r.split('-')[-1]) + 1)}); num = [x for x in w[4:] if x.isdigit()]; what = 'film'
    else: return dict(what='none', film='', jobs='[]', scale='50', spp='12', old='')
    k = min(5, len(f)); jobs = [','.join(map(str, f[i::k])) for i in range(k)]; num += ['50', '12'][len(num):]; return dict(what=what, film=film, jobs=json.dumps(jobs), scale=num[0], spp=num[1], old=old)


if __name__ == '__main__': print('\n'.join('%s=%s' % kv for kv in plan(os.environ.get('M', '')).items()))
