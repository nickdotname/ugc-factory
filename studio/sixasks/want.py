"""want.txt's first line -> the workflow's outputs."""
import json, os, re
w = open(os.path.dirname(os.path.abspath(__file__)) + '/want.txt').readline().split(); C = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/street.json')); n = round((C['end'] - C['start']) * C['fps'])
T = json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/tips.json'))
assert w[0] in ('tips', 'audio', 'mix', 'stills', 'film', 'rest', 'join', 'none') and all(re.fullmatch(r'[\w,/:-]+', x) for x in w); parts, wide, size, spp, arg = ['0'], 1, 100, 24, ''
if w[0] == 'stills': f = w[1].split(','); parts = [','.join(f[i::2]) for i in range(min(2, len(f)))]; wide, size, spp = (int(w[4]) if len(w) > 4 else 2), int(w[2]), int(w[3])
if w[0] == 'film': arg, k, size, spp, wide = w[1], int(w[2]), int(w[3]), int(w[4]), min(2, int(w[5])); parts = ['%d-%d' % (n * i // k, n * (i + 1) // k) for i in range(k)]
old = ''
if w[0] == 'rest': w[0], arg, old, parts, size, spp, wide = 'film', w[1], w[2], w[3].split(','), int(w[4]), int(w[5]), 2       # only these pieces; the others are in run `old`
if w[0] == 'tips':                                                                 # tips NAME,NAME SIZE SPP: each tip in two pieces, one after the other
    arg, size, spp, wide = w[1], int(w[2]), int(w[3]), 2; parts = []
    for n_ in arg.split(','): t = T[n_]; a, m, b = t['frames']; c = (m + b) // 2; parts += ['%d@%d-%d,%d@%d-%d' % (t['old'], a, m + 14, t['new'], m, c), '%d@%d-%d' % (t['new'], c, b)]
until = 0; print('hold=' + ('1' if w[-1] == 'hold' else ''))                       # hold: draw these pieces, do not join yet
if w[0] == 'join': arg, old, until = w[1], w[2], int(w[3])                          # a finished run's pictures up to a frame, joined again
print('until=%d' % until); print('old=' + old); print('what=' + w[0]); print('arg=' + arg); print('parts=' + json.dumps(parts)); print('wide=%d' % wide); print('size=%d' % size); print('spp=%d' % spp)
