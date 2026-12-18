#!/usr/bin/env python3
"""The trip scene (trip.html, ugc-factory's own scene on the vendored sims kit): build.py's spec and checks, its own
length (spec `dur`, default 13 s)."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import anim, build as B

if __name__ == '__main__':
    D = dict(B.DEFAULTS, dur=13.0)
    anim.build(HERE / 'trip.html', D, duration=lambda s: float(s.get('dur', 13.0)), three=True, check=B.check)
