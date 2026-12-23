#!/usr/bin/env python3
"""The television and the claw machine (suspense.html): build_suspense.py <spec.json> [--snap 1.5,3.2]"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))
if __name__ == '__main__':
    import anim
    anim.build(HERE / 'suspense.html', {'mode': 'corner', 'dur': 8.0, 'beats': [], 'hits': [], 'title': '', 'line': '', 'room': 'bedroom', 'seed': 1, 'path': {}, 'plays': [], 'land': 6.0, 'stamp': ''}, duration=lambda s: float(s['dur']), three=True)
