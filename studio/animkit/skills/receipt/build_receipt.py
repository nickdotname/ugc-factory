#!/usr/bin/env python3
"""The Loose Change's till receipt (receipt.html, style `receipt`, 2026-12-21).  build_receipt.py <spec.json> [--snap 1.5,3.2]"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))

DEFAULTS = {'rows': [], 'hit': 4.0, 'tear': 8.0, 'dur': 8.7, 'kicks': [], 'snares': [], 'coins': [], 'night': 'red', 'paper': 'white', 'seed': 1, 'scale': 0.8}

if __name__ == '__main__':
    import anim
    anim.build(HERE / 'receipt.html', DEFAULTS, duration=lambda s: float(s['dur']), three=True)
