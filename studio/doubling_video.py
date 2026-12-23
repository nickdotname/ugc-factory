#!/usr/bin/env python3
"""An obvious side and a hopeless one, and the hopeless one wins on a bar line (@math.explainer, style `doubling`).

    python studio/doubling_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1"; CQ_KNOBS='{"question":"sand"}')
    python studio/doubling_video.py SONG_DIR SEED SHEET.png --frames 0,60,200
"""
import os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, 'doubling')); sys.path.insert(0, HERE)
import importlib
import knobs as K

QUESTIONS = {'sand': ('sand', 'Sand'), 'blocks': ('blocks', 'Blocks')}

if __name__ == '__main__':
    q = K.pick('question', sorted(QUESTIONS), random.Random(int(sys.argv[2]) * 7919)); mod, cls = QUESTIONS[q]
    from onewait import main
    main(getattr(importlib.import_module(mod), cls), default=(0.5, 22.0))
