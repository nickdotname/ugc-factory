#!/usr/bin/env python3
"""A line on fogged glass for the date notes page (studio/fog_video.py, bank studio/notes/fog.json)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fog_video as F

F.PAGE = 'date'

if __name__ == '__main__':
    F.run()
