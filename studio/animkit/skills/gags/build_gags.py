#!/usr/bin/env python3
"""Lyrics as gags (gags.html + toon.js + the song's own <song>.js): build_gags.py <spec.json> [--snap 1.5,3.2]"""
import json, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))


def page(song):
    """gags.html with the drawing kit and the song's scenes put in."""
    s = (HERE / 'gags.html').read_text(encoding='utf-8')
    return s.replace('/*KIT*/', (HERE / 'toon.js').read_text(encoding='utf-8')).replace('/*SONG*/', (HERE / (song + '.js')).read_text(encoding='utf-8'))


if __name__ == '__main__':
    import anim
    with open(sys.argv[1], encoding='utf-8') as fh: song = json.load(fh).get('song', 'hair')
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'gags.html'; p.write_text(page(song), encoding='utf-8')
        anim.build(p, {'song': 'hair', 'dur': 14.0, 'beats': [], 'words': [], 'credit': ''}, duration=lambda s: float(s['dur']))
