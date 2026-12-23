#!/usr/bin/env python3
"""An arcade machine of our own with its front open (insides.html); studio/insides_video.py runs the machine and writes the spec."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import anim

if __name__ == '__main__':
    anim.build(HERE / 'insides.html', {'spec': {}, 'files': {}, 'dur': 24.0}, duration=lambda s: float(s['dur']), three=True)
