#!/usr/bin/env python3
"""The trip one-take (triptake.html, style `triptake`, psychedelic.station, 2026-12-20): the duo through a chain of the
page's places on one camera move. The look it shares with the page's trips (the renderer, the painted textures, the
rooms, the Sims, the duo's hats, the game message box) is trip.html's STYLE KIT, copied in here so there is one copy of
it to keep."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))

DEFAULTS = {'scenes': [], 'beats': [], 'title': '', 'artist': 'Close Quarters', 'album': 'EDUCATION', 'seed': 7, 'dur': 2.0, 'scale': 0.75, 'mb': 4,
            'lines': ['You take a huge hit', 'off to the DMT realm'], 'wallpaper': 'teal', 'duo': 'santa', 'hue0': 0.0, 'wedges': 8}
MARK = '/*__TRIP_KIT__*/'


def page():
    """triptake.html with trip.html's kit (everything before its SCENE) in front."""
    trip = (HERE / 'trip.html').read_text(encoding='utf-8')
    i = trip.index('#  SCENE (ugc-factory)'); a = trip.rindex('\n// ####', 0, i) + 1
    html = (HERE / 'triptake.html').read_text(encoding='utf-8')
    if html.count(MARK) != 1: sys.exit('triptake.html: the kit marker is missing')
    return html.replace(MARK, trip[:a])


if __name__ == '__main__':
    import anim
    if len(sys.argv) < 2: sys.exit('usage: build_triptake.py <spec.json> [--snap 1.5,3.2]')
    built = Path(sys.argv[1]).resolve().with_suffix('.page.html')
    built.write_text(page(), encoding='utf-8')
    anim.build(built, DEFAULTS, duration=lambda s: float(s.get('dur', 2.0)), three=True)
