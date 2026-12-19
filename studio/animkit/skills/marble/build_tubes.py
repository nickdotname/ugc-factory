#!/usr/bin/env python3
"""The marble-music scene (tubes.html): studio/tubes_video.py writes the spec (notes, slots, dur, palette)."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import anim

DEFAULTS = {'notes': [], 'slots': [], 'dur': 20.0, 'song_start': 15.0, 'song_t0': 0.0, 'palette': 'rainbow', 'set': '', 'title': '', 'song_dir': '', 'drop': 2.6, 'turns': 'zigzag', 'artist': 'Close Quarters', 'duo': ''}

if __name__ == '__main__':
    anim.build(HERE / 'tubes.html', DEFAULTS, duration=lambda s: float(s.get('dur', 20.0)), three=True)
