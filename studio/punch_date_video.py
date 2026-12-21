#!/usr/bin/env python3
"""The song as the punchline on the date notes page (studio/punchline_video.py): the page's own gradients, inks, faces
and recipes come from text_date_video.py; the setups are the 'date' ones in studio/punchlines.json.

    python studio/punch_date_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c]
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import text_date_video  # noqa: F401  (sets the page's looks, inks, faces and recipes on text_video)
import punchline_video as P

P.PAGE = 'date'

if __name__ == '__main__':
    P.run()
