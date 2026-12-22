#!/usr/bin/env python3
"""The Loose Change's cartoon skit (skit.html, style `skit`, 2026-12-21): the shared parts are spliced in, one copy each:
trip.html's kit, triptake.html's signs and dance, bandtake.html's amps, drums, guitar and playing."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit')); sys.path.insert(0, str(HERE))
import build_bandtake as B

DEFAULTS = {'scenes': [{'name': 'garage', 't0': 0, 't1': 10}], 'beats': [], 'shots': [], 'sung': [], 'sungEnd': 8.0, 'hit': 4.0, 'who': 'blue', 'dur': 8.0,
            'title': '', 'artist': 'Close Quarters', 'album': 'EDUCATION', 'credit': '', 'room': 'yellow', 'seed': 7, 'scale': 0.75, 'duo': 'santa', 'guitar': False, 'set': ''}


def page():
    read = lambda n: (HERE / n).read_text(encoding='utf-8')
    trip, take, band, html = read('trip.html'), read('triptake.html'), read('bandtake.html'), read('skit.html')
    i = trip.index('#  SCENE (ugc-factory)'); kit = B.moods(trip[:trip.rindex('\n// ####', 0, i) + 1])
    rule = '// ------------------------------------------------------------ '
    parts = {'/*__TRIP_KIT__*/': kit, '/*__TAKE_SIGNS__*/': B.between(take, 'const SC = SPEC.scale', rule + 'the places:'),
             '/*__TAKE_CORE__*/': B.between(take, rule + 'the take:', rule + 'the camera:').replace('PLACES.home', 'PLACES.garage'),
             '/*__BAND_GEAR__*/': B.between(band, 'function amp(', '// ---- the sung words'),
             '/*__BAND_GUITAR__*/': B.between(band, 'const gtr = ', rule + 'the finish:')}
    for mark, part in parts.items():
        if html.count(mark) != 1: sys.exit('skit.html: %s is missing' % mark)
        html = html.replace(mark, part)
    return html


if __name__ == '__main__':
    import anim
    if len(sys.argv) < 2: sys.exit('usage: build_skit.py <spec.json> [--snap 1.5,3.2]')
    built = Path(sys.argv[1]).resolve().with_suffix('.page.html')
    built.write_text(page(), encoding='utf-8')
    anim.build(built, DEFAULTS, duration=lambda s: float(s['dur']), three=True)
