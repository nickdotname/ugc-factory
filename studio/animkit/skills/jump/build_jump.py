#!/usr/bin/env python3
"""The jump game (jump.html): build_jump.py <spec.json> [--snap 1.5,3.2]
A spec with `episode` ("frog1") is an episode of the frog's story in the same world: frog.js (the cast) and <episode>.js go into the page's two marks."""
import json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))


def page(episode=''):
    t = (HERE / 'jump.html').read_text(encoding='utf-8')
    if episode and (not re.fullmatch(r'frog\d+', episode) or not (HERE / (episode + '.js')).exists()): sys.exit('no episode called %r' % episode)
    for mark, name in (('/*@@CAST@@*/', 'frog.js'), ('/*@@EPISODE@@*/', episode + '.js')): t = t.replace(mark, (HERE / name).read_text(encoding='utf-8') if episode else '')
    return t


if __name__ == '__main__':
    import anim
    if len(sys.argv) < 2: sys.exit('usage: build_jump.py <spec.json> [--snap 1.5,3.2]')
    sj = Path(sys.argv[1]).resolve(); built = sj.with_suffix('.page.html')
    built.write_text(page(json.loads(sj.read_text(encoding='utf-8')).get('episode', '')), encoding='utf-8')
    anim.build(built, {'dur': 18.0, 'beats': [], 'jumps': [], 'pop': 14.0, 'fall': 16.0, 'land': 17.5, 'hero': 'frog', 'light': 'day', 'start': 'garden', 'beyond': 'levels', 'line': '', 'title': '', 'seed': 1, 'episode': '', 'B': [], 'say': {}}, duration=lambda s: float(s['dur']), three=True)
