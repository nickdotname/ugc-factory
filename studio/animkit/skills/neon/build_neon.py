#!/usr/bin/env python3
"""A lyric gag verse as roadside neon signs (neon.html + glass.js + the song's <song>.js): build_neon.py <spec.json> [--snap 1.5,3.2]"""
import json, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))


def page(song):
    """neon.html with the sign shop (glass.js) and the song's staging put in."""
    s = (HERE / 'neon.html').read_text(encoding='utf-8')
    return s.replace('/*KIT*/', (HERE / 'glass.js').read_text(encoding='utf-8')).replace('/*SONG*/', (HERE / (song + '.js')).read_text(encoding='utf-8'))


if __name__ == '__main__':
    import anim
    with open(sys.argv[1], encoding='utf-8') as fh: song = json.load(fh).get('song', 'prologue')
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / 'neon.html'; p.write_text(page(song), encoding='utf-8')
        anim.build(p, {'song': 'prologue', 'dur': 13.1, 'words': [], 'credit': ''}, duration=lambda s: float(s['dur']), three=True)
