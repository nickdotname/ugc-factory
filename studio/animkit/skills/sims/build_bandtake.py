#!/usr/bin/env python3
"""The band's one-take (bandtake.html, style `bandtake`, close__quarters, 2026-12-21). One copy of everything shared: the
STYLE KIT (renderer, rooms, the duo) is trip.html's, the signs, the dance and the camera with its stunts triptake.html's."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))

DEFAULTS = {'scenes': [], 'beats': [], 'phrases': [], 'title': '', 'artist': 'Close Quarters', 'album': 'EDUCATION', 'seed': 7, 'dur': 2.0,
            'scale': 0.75, 'mb': 4, 'duo': 'santa', 'palette': 'edu'}


def between(s, a, b):
    i = s.index(a); return s[i:s.index(b, i)]


def page():
    read = lambda n: (HERE / n).read_text(encoding='utf-8')
    trip, take, html = read('trip.html'), read('triptake.html'), read('bandtake.html')
    i = trip.index('#  SCENE (ugc-factory)'); kit = trip[:trip.rindex('\n// ####', 0, i) + 1]
    signs = between(take, 'const SC = SPEC.scale', '// ------------------------------------------------------------ the places:')
    core = between(take, '// ------------------------------------------------------------ the take:', '// how far gone the trip is')
    # each place says where its way out is (a corridor's far end, a roof's edge), and may bring its own camera
    core = core.replace('GATE[', '(a.gate || GATE)[').replace('chain.push(Object.assign(info, sc, { g, pos, yaw, i, cam }))', 'chain.push(Object.assign(info, sc, { g, pos, yaw, i, cam: info.cam || cam }))').replace('PLACES.home', 'PLACES.hallway')
    # nearer and lower than the trips' game camera: the two of them and the words over their heads fill a phone
    core = core.replace('[[-2.8 * sx, 3.9, 8.0], [-2.1 * sx, 3.3, 6.8], [0, .8, -.5], [0, .85, -.6]]', '[[-.95 * sx, 2.1, 8.1], [-.25 * sx, 1.85, 7.0], [0, 1.78, -.4], [0, 1.84, -.5]]')
    for mark, part in (('/*__TRIP_KIT__*/', kit), ('/*__TAKE_SIGNS__*/', signs), ('/*__TAKE_CORE__*/', core)):
        if html.count(mark) != 1: sys.exit('bandtake.html: %s is missing' % mark)
        html = html.replace(mark, part)
    return html


if __name__ == '__main__':
    import anim
    if len(sys.argv) < 2: sys.exit('usage: build_bandtake.py <spec.json> [--snap 1.5,3.2]')
    built = Path(sys.argv[1]).resolve().with_suffix('.page.html')
    built.write_text(page(), encoding='utf-8')
    anim.build(built, DEFAULTS, duration=lambda s: float(s.get('dur', 2.0)), three=True)
