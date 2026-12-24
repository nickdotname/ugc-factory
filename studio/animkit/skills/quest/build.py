#!/usr/bin/env python3
"""An episode of the arcade show (page.html and kit.js of ../worlds + quest.js + <level>.js): build.py <spec.json> [--snap 1.5,3.2]"""
import json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; WORLDS = HERE.parent / 'worlds'
sys.path.insert(0, str(HERE.parent.parent / 'kit'))


def page(level):
    if not re.fullmatch(r'[a-z]+', level) or level == 'quest' or not (HERE / (level + '.js')).exists(): sys.exit('no level called %r' % level)
    t = (WORLDS / 'page.html').read_text(encoding='utf-8'); js = [(HERE / n).read_text(encoding='utf-8') for n in ('quest.js', level + '.js')]
    return t.replace('/*@@KIT@@*/', (WORLDS / 'kit.js').read_text(encoding='utf-8')).replace('/*@@WORLD@@*/', '\n'.join(js) + '\nplay();\n')


if __name__ == '__main__':
    import anim
    if len(sys.argv) < 2: sys.exit('usage: build.py <spec.json> [--snap 1.5,3.2]')
    sj = Path(sys.argv[1]).resolve(); built = sj.with_suffix('.page.html'); built.write_text(page(json.loads(sj.read_text(encoding='utf-8'))['level']), encoding='utf-8')
    anim.build(built, dict(level='', day=1, levels=30, title='', shots=[], rows=[], lives=[], sung=[], hit=0, send=0, vote=[], voteT=[0, 0], bill=0, minutes=0, rate=0, credit='', beats=[], dur=16.0, seed=7), duration=lambda s: float(s['dur']), three=True)
