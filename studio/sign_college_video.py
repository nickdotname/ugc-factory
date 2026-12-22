#!/usr/bin/env python3
"""A line on a real-looking thing for the college notes page (studio/sign_video.py, bank studio/notes/signs.json)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sign_video as S

S.PAGE = 'college'

if __name__ == '__main__':
    S.run()
