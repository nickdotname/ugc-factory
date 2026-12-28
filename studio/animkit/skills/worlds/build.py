#!/usr/bin/env python3
"""One world of `arcade3d` (kit.js + <world>.js in page.html): build.py <spec.json> [--snap 1.5,3.2]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))


def page(world):
    if not re.fullmatch(r'[a-z]+', world) or not (HERE / (world + '.js')).exists(): sys.exit('no world called %r' % world)
    t = (HERE / 'page.html').read_text(encoding='utf-8')
    for mark, name in (('/*@@KIT@@*/', 'kit.js'), ('/*@@WORLD@@*/', world + '.js')): t = t.replace(mark, (HERE / name).read_text(encoding='utf-8'))
    return t


if __name__ == '__main__':
    import anim, json
    if len(sys.argv) < 2: sys.exit('usage: build.py <spec.json> [--snap 1.5,3.2]')
    sj = Path(sys.argv[1]).resolve(); built = sj.with_suffix('.page.html')
    built.write_text(page(json.loads(sj.read_text(encoding='utf-8'))['world']), encoding='utf-8')
    anim.build(built, {'world': '', 'dur': 16.0, 'beats': [], 'seed': 1, 'title': '', 'say': {}, 'pal': 0}, duration=lambda s: float(s['dur']), three=True)
