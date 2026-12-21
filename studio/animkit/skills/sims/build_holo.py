#!/usr/bin/env python3
"""The holographic figure (holo.html, style `holo`, psychedelic.station, 2026-12-20): an iridescent ornate figure in a
dreamlike world that dissolves into the next on the bars. The sims kit is taken out of trip.html (build_spirit.kit) and
put into holo.html at /*@@SIMS_KIT@@*/ (the duo-as-statues figure uses the kit's Sims).

    python build_holo.py <spec.json> [--snap 1.5,8,20]        (studio/holo_video.py writes the spec)"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import build_spirit as BS

DEFAULTS = dict(dur=20.0, beats=[], down=[], env=[], cuts=[], worlds=[0, 1, 2, 3], figure='sage', grade='acid', credit='', ask='', seed=1,
                hue0=0.0, melt=0.45, d0=5.2, d1=3.6, az=0.0)


def check(spec):
    if spec['figure'] not in ('sage', 'caduceus', 'duo'): sys.exit('spec: unknown figure %r' % spec['figure'])


if __name__ == '__main__':
    import anim
    if len(sys.argv) < 2: sys.exit('usage: build_holo.py <spec.json> [--snap 1.5,3.2]')
    built = Path(sys.argv[1]).resolve().with_suffix('.page.html')
    built.write_text(BS.page('holo'), encoding='utf-8')
    anim.build(built, DEFAULTS, duration=lambda s: float(s.get('dur', 20.0)), three=True, check=check)
