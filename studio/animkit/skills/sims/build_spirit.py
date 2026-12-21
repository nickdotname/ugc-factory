#!/usr/bin/env python3
"""The spirit conversation (spirit.html, style `spirit`, psychedelic.station, 2026-12-20): the duo on their couch at night
talking with a spirit (knobs being, place: spirit_video.py). The sims kit is not copied: it is taken out of trip.html (between its STYLE
KIT banners, as build_mind.py does) and put into spirit.html at /*@@SIMS_KIT@@*/, so every trip page runs the same kit.

    python build_spirit.py <spec.json> [--snap 1.5,8,20]       (studio/spirit_video.py writes the spec)"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))

DEFAULTS = dict(dur=60.0, lines=[], shots=[], title='', credit='', end=0.0, hue='jade', paper='teal', seed=1, lead='red', being='face', place='room',
                off=0.0, total=0.0, pose='sit', events=[], painted=False)
MARK = '/*@@SIMS_KIT@@*/'


def kit():
    """The sims kit's code: trip.html from the line before 'STYLE KIT: a 2004 life-sim game' to 'end of the STYLE KIT'."""
    lines = (HERE / 'trip.html').read_text(encoding='utf-8').splitlines()
    a = next(i for i, l in enumerate(lines) if 'STYLE KIT: a 2004 life-sim game' in l) - 1
    b = next(i for i, l in enumerate(lines) if 'end of the STYLE KIT' in l)
    return '\n'.join(lines[a:b + 1])


def page(name='spirit'):
    """<name>.html with the kit in it (the text anim.build fills)."""
    html = (HERE / ('%s.html' % name)).read_text(encoding='utf-8')
    if html.count(MARK) != 1: sys.exit('%s.html has no %s marker' % (name, MARK))
    return html.replace(MARK, kit())


def check(spec):
    if not spec['lines']: sys.exit('spec: no lines')


if __name__ == '__main__':
    import anim
    if len(sys.argv) < 2: sys.exit('usage: build_spirit.py <spec.json> [--snap 1.5,3.2]')
    built = Path(sys.argv[1]).resolve().with_suffix('.page.html')
    built.write_text(page('spirit'), encoding='utf-8')
    anim.build(built, DEFAULTS, duration=lambda s: float(s.get('dur', 60.0)), three=True, check=check)
