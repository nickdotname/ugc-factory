#!/usr/bin/env python3
"""The college page's `ride` (studio/ride_video.py, bank studio/notes/ride.json)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ride_video

if __name__ == '__main__':
    ride_video.run('college')
