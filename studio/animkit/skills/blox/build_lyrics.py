#!/usr/bin/env python3
"""The lyric world (lyrics.html, style `lyricworld`, 2026-12-19): the song's lines built into the blox town.

lyrics.html carries the world and its stagings; the look it shares with what.if.town's stories (the renderer, the canvas
textures, the avatars, houses and trees) is the block of story.html between `kit:begin` and `kit:end`, copied in here so
there is one copy of it to keep."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'kit'))

DEFAULTS = {'shots': [], 'fin': None, 'pal': {}, 'light': 'noon', 'credit': '', 'seed': 7, 'dur': 2.0, 'scale': 0.75, 'debug': False}
MARK = '/*__BLOX_KIT__*/'


def page():
    """lyrics.html with story.html's shared kit copied in."""
    story = (HERE / 'story.html').read_text(encoding='utf-8')
    a, b = story.index('// ---- kit:begin'), story.index('// ---- kit:end')
    html = (HERE / 'lyrics.html').read_text(encoding='utf-8')
    if html.count(MARK) != 1: sys.exit('lyrics.html: the kit marker is missing')
    return html.replace(MARK, story[story.index('\n', a) + 1:b])


if __name__ == '__main__':
    import anim
    if len(sys.argv) < 2: sys.exit('usage: build_lyrics.py <spec.json> [--snap 1.5,3.2]')
    built = Path(sys.argv[1]).resolve().with_suffix('.page.html')
    built.write_text(page(), encoding='utf-8')
    anim.build(built, DEFAULTS, duration=lambda s: float(s.get('dur', 2.0)), three=True)
