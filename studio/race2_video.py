#!/usr/bin/env python3
"""Algorithm Races (algorithm.races), style `race2`: two newer races, apart from the live `race` style so they can be
tried as an experiment without touching its knobs.

    python studio/race2_video.py SONG_DIR SEED OUT.mp4

  pi      four ways to find pi (Archimedes' polygons, the Nilakantha and Leibniz series, random darts), one step each
          on the same clock: first to 3.14159 (studio/mathviz/pi.py)
  primes  every prime up to 400: trial division by every divisor, up to the square root, and the sieve of
          Eratosthenes, one operation each on the same clock (studio/mathviz/primes.py)
Drawn by the math kit (studio/mathviz/kit.py) like the sorts and paths races; the `topic` and `beats` knobs as in
math_video.py.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import math_video as M

TOPICS = ['pi', 'primes']
WEIGHTS = [1, 1]

if __name__ == '__main__':
    M.main(TOPICS, WEIGHTS)
