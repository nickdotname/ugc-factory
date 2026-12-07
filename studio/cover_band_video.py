#!/usr/bin/env python3
"""ASCII cover art on the band's own account (@close__quarters): the cover_video.py format with only the band's own
material, the EDUCATION cover shown as it is (the account is the band's), the dance footage as letter silhouettes, the
Paris video in letters. Every video is a trial reel (plan.trial: src/cli.py `_trial_clips`).

    python studio/cover_band_video.py SONG_DIR SEED OUT.mp4 [--frames 20,140,250]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cover_video as CV          # importing it attaches the `opener` knob (studio/opener.py) to the page, as style cover

# scene -> (module, band?, weight): dance where the band filmed this song (Won't Be the Same Again, Fixation, Full Ride,
# Notta Problem), the cover anywhere, the Paris video inside Won't Be the Same Again's usable stretch.
PIECES = {'dance': ('dance', True, 3), 'education': ('picture', True, 2), 'paris': ('picture', True, 1)}

if __name__ == '__main__':
    CV.main(PIECES, handle='@close__quarters', check_faces=False, fallback=['dance', 'education', 'paris'], clear=True, trial=True)
