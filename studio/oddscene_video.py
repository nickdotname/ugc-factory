#!/usr/bin/env python3
"""Odd One Out, in places: @8bit.tests, style `oddscene` (2026-12-27). Dylan, 12-26: "we prob want to keep odd one out and the other
different tests a little more varied". `oddone` is one screen, a dark grid of small signs; these are the same question asked in a different place
each time, with its own characters, layout, colours, and its own way of being odd:
  cats       a wall of cats follows a feather on the beat; one is looking at you              (gaze)
  washers    thirty washing machines, a quarter turn a beat; one runs backwards                (direction)
  neighbors  thirty lit windows, everybody lands on the beat; one is half a beat late          (time)
  sushi      plates ride a winding belt; one piece opens its eyes                              (alive)
The answer is never shown (Dylan, 2026-12-15) and nothing marks it; it is in the recipe's plan for us. Whole bars, so it loops.

    python studio/oddscene_video.py SONG_DIR SEED OUT.mp4            (CQ_WINDOW="t0,t1")
    python studio/oddscene_video.py SONG_DIR SEED SHEET.png --frames 0,40,90
Knobs: scene (the subject), colour (each has three of its own). The drawing is in studio/pixscene/, one file a scene. Exits 3 under 9 s."""
import os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, 'pixscene'), HERE]
import kit
import knobs as K
import credit as _credit
from cats import Cats
from washers import Washers
from neighbors import Neighbors
from sushi import Sushi

SCENES = {'cats': Cats, 'washers': Washers, 'neighbors': Neighbors, 'sushi': Sushi}


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.scene = SCENES[K.pick('scene', list(SCENES), random.Random(seed))](); s = self.scene; s.song = kit.Song(song_dir, t0, t1); self.n = s.n = s.song.n
        self.credit = '%s - Close Quarters' % s.song.title; s.plan(random.Random(seed + 11), K)

    def frame(self, i): self.scene.credit = self.credit; return self.scene.frame(i)

    def render(self, out): s = self.scene; kit.write(self, s.song, out, K.record, dict(caption=' '.join(s.CLAIM).lower(), answer=s.answer))


_credit.attach(Video, 'oddscene')

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 46.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
