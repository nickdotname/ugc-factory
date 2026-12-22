#!/usr/bin/env python3
"""A line on a real-looking thing for the him notes page (studio/sign_video.py, bank studio/notes/signs.json)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sign_video as S

S.PAGE = 'him'

if __name__ == '__main__':
    S.run()
