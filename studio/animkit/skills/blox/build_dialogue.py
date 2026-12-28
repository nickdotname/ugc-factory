#!/usr/bin/env python3
"""The page of style `dialogue` (dialogue.html) with story.html's shared kit in it, as a folder for kit/shoot.mjs.
    build_dialogue.py <spec.json>  ->  prints the folder. The spec is written by studio/dialogue_video.py."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))
KIT = '/*__BLOX_KIT__*/'


def page():
    story = (HERE / 'story.html').read_text(encoding='utf-8'); a, b = story.index('// ---- kit:begin'), story.index('// ---- kit:end')
    html = (HERE / 'dialogue.html').read_text(encoding='utf-8')
    if html.count(KIT) != 1: sys.exit('dialogue.html: the marker is missing')
    return html.replace(KIT, story[story.index('\n', a) + 1:b])


if __name__ == '__main__':
    import anim
    src = Path(sys.argv[1]).resolve(); built = src.with_suffix('.page.html'); built.write_text(page(), encoding='utf-8')
    spec = json.loads(src.read_text(encoding='utf-8')); work = src.parent / 'page'
    anim.check_setup(True); anim.prepare(built, spec, float(spec['dur']), work, True); print(work)
