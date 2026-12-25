"""What a push to heard-try asks for (see .github/workflows/heard_try.yml), as lines for GITHUB_OUTPUT."""
import json, re, sys


def plan(msg, length=None):
    w = msg.split('\n')[0].split(); o = dict(what='none', jobs='[]', film='', scale='60', spp='16', old='', a='', b='')
    num = lambda s: re.fullmatch(r'\d+(\.\d+)?', s)
    k = 4
    if len(w) > 2 and re.fullmatch(r'x[1-4]', w[-1]): k = int(w.pop()[1])
    if len(w) == 4 and w[0] == 'sound' and re.fullmatch(r'[a-z-]+', w[1]) and num(w[2]) and num(w[3]): o.update(what='sound', film=w[1], a=w[2], b=w[3]); return o
    if len(w) < 2 or w[0] not in ('stills', 'film', 'patch') or w[1] not in ('places', 'circle'): return o
    o['film'] = w[1]; r = w[2:]
    if w[0] == 'stills' and r and re.fullmatch(r'[\d,]+', r[0]): f = [int(x) for x in r[0].split(',') if x]; r = r[1:]
    elif w[0] == 'film': n = length(w[1]); f = list(range(n))
    elif w[0] == 'patch' and len(r) > 1 and r[0].isdigit() and re.fullmatch(r'\d+-\d+(,\d+-\d+)*', r[1]): o['old'] = r[0]; f = [i for q in r[1].split(',') for i in range(int(q.split('-')[0]), int(q.split('-')[1]) + 1)]; r = r[2:]
    else: return o
    k = min(k, len(f)); o['jobs'] = json.dumps([','.join(map(str, f[i::k])) for i in range(k)]); o['what'] = 'stills' if w[0] == 'stills' else 'film'
    if len(r) > 0 and r[0].isdigit(): o['scale'] = r[0]
    if len(r) > 1 and r[1].isdigit(): o['spp'] = r[1]
    return o


if __name__ == '__main__':
    import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    def length(film): import timing; return timing.FRAMES[film]
    print('\n'.join('%s=%s' % kv for kv in plan(sys.argv[1], length).items()))
