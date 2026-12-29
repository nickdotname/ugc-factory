#!/usr/bin/env python3
"""The blox story kit (story.html): what.if.town's Roblox-like look (2026-12-19)."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import anim

DEFAULTS = {'shots': [], 'words': [], 'counter': None, 'credit': '', 'light': 'day', 'scale': 1, 'seed': 7, 'dur': 2.0, 'beat': None, 'creditsize': 0}

if __name__ == '__main__':
    anim.build(HERE / 'story.html', DEFAULTS, duration=lambda s: float(s.get('dur', 2.0)), three=True)
