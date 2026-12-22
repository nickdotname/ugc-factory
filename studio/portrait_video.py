#!/usr/bin/env python3
"""fourier.reveal, style `portrait` (2026-12-18, after Dylan's reference): a public-domain portrait drawn by Fourier
circles, 3 to 2,000 harmonics; who it is is never said. The drawing is studio/csviz/portrait.py; this runs it through cs_video's frame, beat
clock, audio and record (same CLI: SONG_DIR SEED OUT.mp4 | SHEET.png --frames a,b,c)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cs_video
cs_video.TOPICS, cs_video.WEIGHTS = ['portrait'], [1]

if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 23.0
    run = cs_video.Run(song_dir, seed, t0)
    if '--frames' in sys.argv: run.sheet(out, sys.argv[sys.argv.index('--frames') + 1].split(','))
    else: run.video(out)
