#!/usr/bin/env python3
"""The boss fight (boss.html, style `boss`, retro.vibes.arcade, 2026-12-21) on the shared sims kit (taken out of trip.html
by build_spirit.page, so there is one copy of it).      python build_boss.py <spec.json> [--snap 1.5,8]"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent.parent / 'kit'))

DEFAULTS = dict(dur=16.0, boss='clock', name='', attack='', phase='', win='', sub='', beats=[], hits=[], blows=[], refill=8.0, ko=14.0, cuts=[], credit='', seed=1)

if __name__ == '__main__':
    import anim, build_spirit as S
    if len(sys.argv) < 2: sys.exit('usage: build_boss.py <spec.json> [--snap 1.5,3.2]')
    built = Path(sys.argv[1]).resolve().with_suffix('.page.html')
    built.write_text(S.page('boss'), encoding='utf-8')
    anim.build(built, DEFAULTS, duration=lambda s: float(s.get('dur', 16.0)), three=True)
