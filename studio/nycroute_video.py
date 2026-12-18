#!/usr/bin/env python3
"""Style `nycroute` (nyc.daily.aesthetic: a 3D map, a route drawn to a New York spot, the pin, the walk time). The renderer is studio/animkit_video.py; this narrows its skills."""
import os, sys
os.environ.setdefault("CQ_AK_SKILLS", "map-route")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animkit_video

if __name__ == "__main__":
    animkit_video.main()
