#!/usr/bin/env python3
"""The 3D race stage (arena.html): studio/race3d.py writes the spec; `mode` is sort, maze, hill or domino."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import anim

if __name__ == '__main__':
    anim.build(HERE / 'arena.html', {'spec': {}, 'dur': 18.0}, duration=lambda s: float(s['dur']), three=True)
