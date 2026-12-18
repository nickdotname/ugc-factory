#!/usr/bin/env python3
"""physics.bounce.lab, style `exam` (2026-12-18, after Dylan's references): an absurd engineering final-exam problem
whose rig is really simulated (studio/csviz/exam.py), through cs_video's frame, beat clock, audio and record."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cs_video
cs_video.TOPICS, cs_video.WEIGHTS = ['exam'], [1]

if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 23.0
    run = cs_video.Run(song_dir, seed, t0)
    if '--frames' in sys.argv: run.sheet(out, sys.argv[sys.argv.index('--frames') + 1].split(','))
    else: run.video(out)
