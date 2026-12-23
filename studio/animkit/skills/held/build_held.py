#!/usr/bin/env python3
"""A whole subway line in one ride, cut open like a dolls' house (held.html); studio/held_video.py writes the spec."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import anim

if __name__ == '__main__':
    anim.build(HERE / 'held.html', {'spec': {}, 'files': {}, 'dur': 30.0}, duration=lambda s: float(s['dur']), three=True)
