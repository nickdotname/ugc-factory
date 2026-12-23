"""redo.txt: readings --check turned down (pack key, one a line). Takes them out of the bank here, once, and prints the packs to read again."""
import json, os
B = 'studio/voices/bank/'; packs = []
for l in open('redo.txt'):
    if not l.strip(): continue
    p, k = l.split()[:2]; f = B + p + '.json'
    if not os.path.exists(f): continue
    with open(f, encoding='utf-8') as fh: d = json.load(fh)
    if k in d['takes'] and 'seed' not in d['takes'][k]:
        del d['takes'][k]
        with open(f, 'w', encoding='utf-8') as fh: json.dump(d, fh, ensure_ascii=False)
        packs.append(p) if p not in packs else None
print(' '.join(packs))
