#!/usr/bin/env python3
"""The "home before the streetlights" scene (home.html, ugc-factory's own scene on the vendored PS2 kit): ps2's checks,
its own fields (objective, shirt, cap) and length (spec `dur`, default 10 s)."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import anim, build as B

if __name__ == '__main__':
    D = dict(B.DEFAULTS, dur=10.0, objective='OBJECTIVE: get home before the streetlights come on', shirt='#d84a3a', cap='#2a5ab0', title='HOME IN TIME', sub='mom made pizza bagels')
    anim.build(HERE / 'home.html', D, duration=lambda s: float(s.get('dur', 10.0)), three=True, check=B.check)
