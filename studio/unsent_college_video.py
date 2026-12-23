#!/usr/bin/env python3
"""The college page's `unsent` format (studio/typed_video.py, bank studio/notes/typed.json)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import typed_video

if __name__ == '__main__':
    typed_video.run('unsent', 'college')
