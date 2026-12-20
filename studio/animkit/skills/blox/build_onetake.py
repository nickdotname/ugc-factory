#!/usr/bin/env python3
"""The one-take music video (onetake.html): the duo through a chain of worlds on one camera move (2026-12-19)."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import anim

DEFAULTS = {'scenes': [], 'beats': [], 'title': '', 'album': 'EDUCATION', 'artist': 'Close Quarters', 'credit': '', 'seed': 7, 'hue': 0,
            'scale': 1.0, 'mb': 8, 'shutter': 0.85, 'msaa': 4, 'bloom': 0.42, 'lk': 0.34, 'dur': 2.0}

if __name__ == '__main__':
    anim.build(HERE / 'onetake.html', DEFAULTS, duration=lambda s: float(s.get('dur', 2.0)), three=True)
