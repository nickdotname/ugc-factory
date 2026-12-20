#!/usr/bin/env python3
"""The memory one-take (memorytake.html, style `memorytake`, nostalgia.hub.vhs, 2026-12-20): a childhood day in one
camera move through the page's PS2-sims suburb. The house, the street, the kid, the sky and the time-of-day table are
nostalgia.html's (everything before its shots), copied in here so there is one copy of them to keep."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))

DEFAULTS = {'scenes': [], 'beats': [], 'title': '', 'artist': 'Close Quarters', 'album': 'EDUCATION', 'seed': 7, 'dur': 2.0, 'mb': 6, 'tape': 1.0,
            'duo': 'santa', 'line': '', 'date': 'AUG 31 2003', 'song': '', 'shirt': '#c8302a', 'shorts': '#b59a6a'}
MARK = '/*__NOSTALGIA_KIT__*/'
CUT = '// ---- shots: a camera move'
IK = 'const ik = (b1, b2, l1, l2, target, pole, sgn) => {'


def page():
    """memorytake.html with nostalgia.html's kit and house (everything before its shots) in front."""
    nos = (HERE / 'nostalgia.html').read_text(encoding='utf-8')
    if nos.count(CUT) != 1: sys.exit('nostalgia.html: the shots marker moved')
    html = (HERE / 'memorytake.html').read_text(encoding='utf-8')
    if html.count(MARK) != 1: sys.exit('memorytake.html: the kit marker is missing')
    kit = nos[:nos.index(CUT)]
    # the kid is the Sim at .72 scale, but the kit's two-bone IK measures limbs unscaled, so every leg bent into a
    # squat (the `memory` videos show it). Here the limbs are measured at the root's scale; nostalgia.html is untouched.
    if kit.count(IK) != 1: sys.exit('nostalgia.html: the IK line moved')
    kit = kit.replace(IK, IK + ' const ws_ = root.scale.x; l1 *= ws_; l2 *= ws_;')
    return html.replace(MARK, kit)


if __name__ == '__main__':
    import anim
    if len(sys.argv) < 2: sys.exit('usage: build_memorytake.py <spec.json> [--snap 1.5,3.2]')
    built = Path(sys.argv[1]).resolve().with_suffix('.page.html')
    built.write_text(page(), encoding='utf-8')
    anim.build(built, DEFAULTS, duration=lambda s: float(s.get('dur', 2.0)), three=True)
