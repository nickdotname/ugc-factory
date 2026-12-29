#!/usr/bin/env python3
"""The trip in three beats (tripacts.html, style `tripintro`, psychedelic.station, 2026-12-28): spec.json -> video. The bodies, the
painted textures and the small shapes are trip.html's STYLE KIT, taken out of it as build_spirit.py does; the rest is the page's own."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import build_spirit as S

DEFAULTS = dict(angle="game", people="place", dur=17.0, place='dinner', plotname='gravy', drop=8.0, back=14.0, room=2.0, turn=6.0, cuts=[], beats=[], sing=[], subs=[], real=[], title='', credit='', talker='', flavor='realm',
                hue0=0.0, wedges=8, wallpaper='teal', shirt='#6a5136', duo='none', seed=1, grin=False, necks=True, scale=.8, msaa=4, orbit=True, gag='')


def check(spec):
    if not spec['cuts'] or spec['cuts'][0][0] != 0: sys.exit('spec: "cuts" starts at 0')


if __name__ == '__main__':
    import anim
    if len(sys.argv) < 2: sys.exit('usage: build_tripacts.py <spec.json> [--snap 1.5,3.2]')
    built = Path(sys.argv[1]).resolve().with_suffix('.page.html')
    built.write_text(S.page('tripacts'), encoding='utf-8')
    anim.build(built, DEFAULTS, duration=lambda s: float(s['dur']), three=True, check=check)
