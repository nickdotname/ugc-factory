#!/usr/bin/env python3
"""The nostalgia scene (nostalgia.html, ugc-factory's own scene on the vendored sims kit, drawn with a PS2 look): one
house, its street and a kid, cut into shots (spec `shots`: [{t0, t1, shot, text, stamp}]), length = spec `dur`."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import anim, build as B


def check(spec):
    if not spec.get('shots'):
        sys.exit('spec: "shots" is a list of {t0, t1, shot, text}')


if __name__ == '__main__':
    D = dict(B.DEFAULTS, dur=24.0, mode='nap', shots=[])
    anim.build(HERE / 'nostalgia.html', D, duration=lambda s: float(s.get('dur', 24.0)), three=True, check=check)
