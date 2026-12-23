#!/usr/bin/env python3
"""The session as a city (songcity.html): studio/songcity_video.py writes the spec."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import anim

if __name__ == '__main__':
    anim.build(HERE / 'songcity.html', {'spec': {}, 'dur': 20.0}, duration=lambda s: float(s['dur']), three=True)
