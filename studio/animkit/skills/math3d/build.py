#!/usr/bin/env python3
"""The 3D maths scenes (solid.html): studio/math3d_video.py writes the spec (topic, look, marks, dur)."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import anim

DEFAULTS = {'topic': 'hexcut', 'look': 'ink', 'marks': [2.5, 5.0, 7.5, 10.0], 'beats': [], 'dur': 13.0, 'hook': '', 'says': [], 'math': '', 'note': '', 'credit': '', 'data': {}}   

if __name__ == '__main__':
    anim.build(HERE / 'solid.html', DEFAULTS, duration=lambda s: float(s.get('dur', 13.0)), three=True)
