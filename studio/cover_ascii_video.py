#!/usr/bin/env python3
"""The fine-grid ASCII code scenes on @ascii.terminal.dreams: the cover_video.py format (a lit 3D picture in 120 x 60
letters, the Python that draws it running underneath) with only the hand-written code scenes, no pictures, no band.

    python studio/cover_ascii_video.py SONG_DIR SEED OUT.mp4 [--frames 20,140,250]

Why (2026-12-08, Dylan: "our ascii still isn't nearly on par with the references"): the page's letter scenes were its
floor and its best posts were pixel worlds, not ASCII. These are the same kind of piece the reference pages post.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cover_video as CV          # importing it attaches the `opener` knob (studio/opener.py) to the page, as style cover

PIECES = {k: CV.PIECES[k] for k in ('cube', 'glass', 'launch', 'horizon', 'burn', 'donut', 'crossing', 'spill', 'dragon', 'rally', 'station', 'saturn', 'lighthouse', 'tunnel', 'record', 'starry', 'wave', 'earthrise', 'nighttrain', 'narcissus', 'snowdrop', 'violet', 'daffodil',
    'stormsea', 'waterfall', 'nightmarket', 'whale', 'escalator', 'snowglobe', 'campfire',
    'merrygoround', 'planewindow', 'balloons', 'volcano', 'coaster', 'tornado', 'bowling', 'countdown')}

if __name__ == '__main__':
    CV.main(PIECES, handle='@ascii.terminal.dreams', check_faces=False)
