#!/usr/bin/env python3
"""The town-law kit (law.html, style `townlaw`, 2026-12-23): one rule, a whole town living with it, one unlucky kid.
The renderer, canvas textures and avatars are story.html's shared kit (between `kit:begin` and `kit:end`), copied in;
the staged actions the stories call by name are law_actions.js, and mayor_kit.js for the days of "the comments are the mayor"
(style `mayor`: its places are only built when SPEC.mayor is set)."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))

DEFAULTS = {'shots': [], 'words': [], 'hud': [], 'credit': '', 'seed': 7, 'dur': 2.0, 'scale': 0.75}
KIT, ACTS = '/*__BLOX_KIT__*/', '/*__ACTIONS__*/'


def page():
    story = (HERE / 'story.html').read_text(encoding='utf-8')
    a, b = story.index('// ---- kit:begin'), story.index('// ---- kit:end')
    html = (HERE / 'law.html').read_text(encoding='utf-8')
    if html.count(KIT) != 1 or html.count(ACTS) != 1: sys.exit('law.html: a marker is missing')
    return html.replace(KIT, story[story.index('\n', a) + 1:b]).replace(ACTS, ''.join((HERE / f).read_text(encoding='utf-8') for f in ('law_actions.js', 'mayor_kit.js')))


if __name__ == '__main__':
    import anim
    if len(sys.argv) < 2: sys.exit('usage: build_law.py <spec.json> [--snap 1.5,3.2]')
    built = Path(sys.argv[1]).resolve().with_suffix('.page.html')
    built.write_text(page(), encoding='utf-8')
    if '--folder' in sys.argv:                       # only the page and its files, for shoot.mjs
        spec = anim.load_spec(Path(sys.argv[1]).resolve(), DEFAULTS); work = Path(sys.argv[1]).resolve().parent / '.work' / 'law'
        anim.check_setup(True); anim.prepare(built, spec, float(spec.get('dur', 2.0)), work, True); sys.exit(print(work))
    anim.build(built, DEFAULTS, duration=lambda s: float(s.get('dur', 2.0)), three=True)
