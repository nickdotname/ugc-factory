#!/usr/bin/env python3
"""The Loose Change's show (style `show`, 2026-12-21): the skit engine (build_skit.py, skit.html) with more props
(show_props.js) and the show's own layer (show_over.js) spliced in."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit')); sys.path.insert(0, str(HERE))
import build_skit as S

DEFAULTS = dict(S.DEFAULTS, show={})


def page():
    html = S.page(); read = lambda n: (HERE / n).read_text(encoding='utf-8')
    for a, b in (("(singing && !near ? .82 : 1.12)", "(singing && !near ? .82 : b.cam.startsWith('two') ? .74 : 1.12)"),
                 ("two: [[0, 1.6, 6.4], [0, 1.78, .3], 27]", "two: [[0, 1.55, 6.6], [0, 1.62, .3], 28], twoV: [[0, 1.75, 7.2], [0, 2.02, .3], 30]"),
                 ("thing.clear(); const k = spec.slice(0, spec.indexOf(':'))", "thing.clear(); { const [s, y] = { page: [.86, 1.56], money: [.92, 1.6], billboard: [.72, 1.66], laundromat: [.56, 1.62] }[spec.split(':')[0]] || [1, 1.5]; thing.scale.setScalar(s); thing.position.y = y; } const k = spec.slice(0, spec.indexOf(':'))"),
                 ("  if (k === 'note')", read('show_props.js') + "  if (k === 'note')"),
                 ("window.addEventListener('hf-seek'", read('show_over.js') + "window.addEventListener('hf-seek'"),
                 ("function FACE(what, t, j, a0) {", "function FACE(what, t, j, a0) { if (what !== 'sing') { const m = mouthOf(j, t); if (m) return m; if (what === 'talk') return 'grin'; }")):
        if html.count(a) != 1: sys.exit('skit.html changed: %r' % a[:40])
        html = html.replace(a, b)
    return html


if __name__ == '__main__':
    import anim
    if len(sys.argv) < 2: sys.exit('usage: build_show.py <spec.json> [--snap 1.5,3.2]')
    built = Path(sys.argv[1]).resolve().with_suffix('.page.html')
    built.write_text(page(), encoding='utf-8')
    anim.build(built, DEFAULTS, duration=lambda s: float(s['dur']), three=True)
