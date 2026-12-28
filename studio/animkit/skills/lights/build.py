#!/usr/bin/env python3
"""The streetlights film (lights.js) on the console kit of skills/worlds: build.py <spec.json> [--snap 1.5,3.2]"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; WORLDS = HERE.parent / 'worlds'
sys.path.insert(0, str(HERE.parent.parent / 'kit'))


def page():
    t = (WORLDS / 'page.html').read_text(encoding='utf-8')
    for mark, f in (('/*@@KIT@@*/', WORLDS / 'kit.js'), ('/*@@WORLD@@*/', HERE / 'lights.js')): t = t.replace(mark, f.read_text(encoding='utf-8'))
    return t


if __name__ == '__main__':
    import anim
    if len(sys.argv) < 2: sys.exit('usage: build.py <spec.json> [--snap 1.5,3.2]')
    sj = Path(sys.argv[1]).resolve(); built = sj.with_suffix('.page.html'); built.write_text(page(), encoding='utf-8')
    anim.build(built, {'dur': 21.0, 'beats': [], 'seed': 1, 'title': '', 'say': {}}, duration=lambda s: float(s['dur']), three=True)
