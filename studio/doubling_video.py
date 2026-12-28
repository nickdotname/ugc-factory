#!/usr/bin/env python3
"""An obvious side and a hopeless one, and the hopeless one wins on a bar line (@math.explainer, style `doubling`).

    python studio/doubling_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1"; CQ_KNOBS='{"question":"sand"}')
    python studio/doubling_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

After @gravityplay.lab's "1 ball x2 against 1,000,000" (11.3M and 14M views on a page of 4,283 followers,
docs/brain/reviews/2026-12-22-niche-winners.md, 1): the mechanic only, no balls and no shafts. Every thing in the picture is counted and
drawn, both sides at one scale, the eye pulling back as they grow. The winning step lands on a bar line, after three quarters of a
beat of silence, and the bar is the one, of the next few, where the song's drums come back hardest.
Questions: studio/doubling/questions.py (eight worked out, `built` ones drawn). A new one is a class on race.Race.
Takes (knob `take`, sand and blocks only, half and half since 2026-12-23, Dylan: "We'll just test out the different ones"): `still`, the
first drawing, a fixed eye that only pulls back (sand_still.py, blocks_still.py, as they were before #620), or `flying`, a camera that
travels through a world with things living in it (sand.py, blocks.py). Same question, numbers, looks and win. When to decide:
docs/brain/learning.md.
Knobs: question (the subject), take (sand and blocks), look, turn (blocks), side (dominoes), sky and lily (pond)."""
import os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, 'doubling')); sys.path.insert(0, HERE)
import importlib
import knobs as K

from questions import BUILT, HELD

DRAWN = {'sand': ('sand', 'Sand'), 'blocks': ('blocks', 'Blocks'), 'dominoes': ('dominoes', 'Dominoes'), 'pond': ('pond', 'Pond'), 'penny': ('penny', 'Penny')}
STILL = {'sand': ('sand_still', 'Sand'), 'blocks': ('blocks_still', 'Blocks')}      # the questions with two takes

if __name__ == '__main__':
    q = K.pick('question', BUILT, random.Random(int(sys.argv[2]) * 7919), weights=[0 if x in HELD else 1 for x in BUILT]); mod, cls = DRAWN[q]
    if q in STILL and K.pick('take', ['still', 'flying'], random.Random('take-%s' % sys.argv[2])) == 'still': mod, cls = STILL[q]      # its own dice: the look comes out the same in both
    from onewait import main
    main(getattr(importlib.import_module(mod), cls), default=(0.5, 22.0))
