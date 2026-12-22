#!/usr/bin/env python3
"""The nostalgia scene (nostalgia.html, ugc-factory's own scene on the vendored sims kit, drawn with a PS2 look): one
house, its street and a kid, cut into shots (spec `shots`: [{t0, t1, shot, text, stamp}]), length = spec `dur`."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import anim, build as B


def check(spec):
    if not spec.get('shots'):
        sys.exit('spec: "shots" is a list of {t0, t1, shot, text}')


if __name__ == '__main__':
    D = dict(B.DEFAULTS, dur=24.0, mode='nap', shots=[], grid=None)
    # 2026-12-21: the kid is the Sim at .72 scale and the kit's two-bone IK measured his limbs unscaled, so he squatted through
    # every `memory` video, leaning on a lamp post with bent knees. Same fix as build_memorytake.py, on the built page.
    html = (HERE / 'nostalgia.html').read_text(encoding='utf-8'); IK = 'const ik = (b1, b2, l1, l2, target, pole, sgn) => {'
    if html.count(IK) != 1: sys.exit('nostalgia.html: the IK line moved')
    page = HERE / 'nostalgia.html'
    if len(sys.argv) > 1:
        page = Path(sys.argv[1]).resolve().with_suffix('.page.html')
        page.write_text(html.replace(IK, IK + ' const ws_ = root.scale.x; l1 *= ws_; l2 *= ws_;'), encoding='utf-8')
    anim.build(page, D, duration=lambda s: float(s.get('dur', 24.0)), three=True, check=check)
