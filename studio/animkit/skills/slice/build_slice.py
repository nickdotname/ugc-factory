#!/usr/bin/env python3
"""New York round one block (slice.html): studio/slice_video.py writes the spec."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import anim

if __name__ == '__main__':
    anim.build(HERE / 'slice.html', {'spec': {}, 'dur': 20.0}, duration=lambda s: float(s['dur']), three=True)
