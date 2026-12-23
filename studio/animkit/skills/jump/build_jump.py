#!/usr/bin/env python3
"""The jump game (jump.html): build_jump.py <spec.json> [--snap 1.5,3.2]"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))
if __name__ == '__main__':
    import anim
    anim.build(HERE / 'jump.html', {'dur': 18.0, 'beats': [], 'jumps': [], 'pop': 14.0, 'fall': 16.0, 'land': 17.5, 'hero': 'frog', 'light': 'day', 'start': 'garden', 'beyond': 'levels', 'line': '', 'title': '', 'seed': 1}, duration=lambda s: float(s['dur']), three=True)
