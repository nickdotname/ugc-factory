#!/usr/bin/env python3
"""Two more tests for @8bit.tests, style `playtest` (2026-12-27, for the same reason as studio/oddscene_video.py):
  cables     WHO GETS THE DRUMS? four speakers, each cone moving with its own part of the song, four pairs of headphones and a tangle
             between them; three levels: four colours, two, one
  blackout   ONE THING CHANGES EVERY BLACKOUT: a room, dark for eight frames on every bar line, one thing different each time
Never answered on screen; the answers are in the recipe's plan. Whole bars, so it loops.

    python studio/playtest_video.py SONG_DIR SEED OUT.mp4            (CQ_WINDOW="t0,t1")
    python studio/playtest_video.py SONG_DIR SEED SHEET.png --frames 0,40,90
Knobs: test (the subject), colour (each has three of its own). The drawing is in studio/pixscene/, one file a test. Exits 3 under 9 s."""
import os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, 'pixscene'), HERE]
import kit
import knobs as K
import credit as _credit
from cables import Cables
from blackout import Blackout

SCENES = {'cables': Cables, 'blackout': Blackout}


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.scene = SCENES[K.pick('test', list(SCENES), random.Random(seed))](); s = self.scene; s.song = kit.Song(song_dir, t0, t1); self.n = s.n = s.song.n
        self.credit = '%s - Close Quarters' % s.song.title; s.plan(random.Random(seed + 11), K)

    def frame(self, i): self.scene.credit = self.credit; return self.scene.frame(i)

    def render(self, out): s = self.scene; kit.write(self, s.song, out, K.record, dict(caption=' '.join(s.CLAIM).lower(), answer=s.answer))


_credit.attach(Video, 'playtest')

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 46.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
