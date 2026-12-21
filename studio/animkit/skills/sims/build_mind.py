#!/usr/bin/env python3
"""The mind explainer (mind.html, ugc-factory's own scene on the vendored sims kit; studio/mind_video.py writes the spec).
The kit itself is not copied: it is taken out of trip.html (the part between its STYLE KIT banners) and put into
mind.html at /*@@SIMS_KIT@@*/, so both pages always run the same kit."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))
import anim

DEFAULTS = dict(dur=60.0, beats=[], accent='#ff6fb5', lead='red', topic='', kind='mind', series='', next_title='', credit='', wallpaper='teal', look='sims', question='', steps=[])


def kit():
    """The sims kit's code: trip.html from the line before 'STYLE KIT: a 2004 life-sim game' to 'end of the STYLE KIT'."""
    lines = (HERE / 'trip.html').read_text(encoding='utf-8').splitlines()
    a = next(i for i, l in enumerate(lines) if 'STYLE KIT: a 2004 life-sim game' in l) - 1
    b = next(i for i, l in enumerate(lines) if 'end of the STYLE KIT' in l)
    return '\n'.join(lines[a:b + 1])


def page(out_dir):
    """mind.html with the kit in it, written next to the spec (the template anim.build fills)."""
    html = (HERE / 'mind.html').read_text(encoding='utf-8')
    if '/*@@SIMS_KIT@@*/' not in html: sys.exit('mind.html has no /*@@SIMS_KIT@@*/ marker')
    p = Path(out_dir) / 'mind_page.html'
    p.write_text(html.replace('/*@@SIMS_KIT@@*/', kit()), encoding='utf-8')
    return p


def check(spec):
    if not spec['beats']: sys.exit('spec: no beats')


if __name__ == '__main__':
    spec = Path(sys.argv[1]).resolve()
    anim.build(page(spec.parent), DEFAULTS, duration=lambda s: float(s.get('dur', 60.0)), three=True, check=check)
