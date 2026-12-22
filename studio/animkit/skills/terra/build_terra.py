#!/usr/bin/env python3
"""The 3D ground of earth.data.live (terra.html): studio/earth3d.py writes the spec; `mode` is people, under or drain."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import anim

if __name__ == '__main__':
    anim.build(HERE / 'terra.html', {'spec': {}, 'files': {}, 'dur': 18.0}, duration=lambda s: float(s['dur']), three=True)
