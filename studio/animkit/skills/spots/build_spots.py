#!/usr/bin/env python3
"""The 3D places of sonic.dancer's `spots` (spots.html): studio/spots_video.py writes the spec and the set's light."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import anim

if __name__ == '__main__':
    anim.build(HERE / 'spots.html', {'spec': {}, 'files': {}, 'dur': 22.0}, duration=lambda s: float(s['dur']), three=True)
