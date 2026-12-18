#!/usr/bin/env python3
"""Style `tripintro` (psychedelic.station, live 2026-12-18): the whole trip in the life-sim look. Renderer: studio/moment_video.py."""
import os, sys
os.environ.setdefault("CQ_MOMENT", "trip")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import moment_video

if __name__ == "__main__":
    moment_video.main()
