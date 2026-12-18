#!/usr/bin/env python3
"""Style `arcade3d` (retro.vibes.arcade: PS2-era game scenes (a getaway, a kitchen fire) with our own jokes). The renderer is studio/animkit_video.py; this narrows its skills."""
import os, sys
os.environ.setdefault("CQ_AK_SKILLS", "ps2,sims")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animkit_video

if __name__ == "__main__":
    animkit_video.main()
