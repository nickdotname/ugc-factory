#!/usr/bin/env python3
"""One block, two shapes: a painted block on a table is a circle, and in the mirror behind it a square (@rotation.illusions, style `mirrorshape`).

    python studio/mirrorshape_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/mirrorshape_video.py SONG_DIR SEED SHEET.png --frames 0,130,250,400

The solids are our own, solved from two outlines (studio/realkit/anamorph.py: the top edge is the curve where the camera's rays to one
shape cross the mirror's rays to the other) and photographed by Blender Cycles (studio/realkit/mirror_scene.py). Nothing is swapped or
warped: the mirror is a real mirror in the scene, and the last part shows the block from the side.
  frame 0      "it's a circle. / the mirror says square."
  bar line     it turns half way round in two beats, and the two shapes change places; a bar or two later it turns back
  the drop     the camera leaves the one place where it works: "it's neither. / it only works from there."; a bar before the end it goes back (the loop closes)
tests/test_realkit.py checks the solids' outlines against the shapes from both view directions.

Cost: the holds are single frames (1080 x 1920), only the turn and the camera move are filmed (720 x 1280, scaled up; the turn once, played
back for the way back; the camera's way back is its way out, faster). Knobs: pair (the subject), place. Exits 3 without Blender (bpy)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'spheres')); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'realkit'))
from drop import *
from onewait import W, H, main
import film
import anamorph as A

PAIRS = {'round': 'morning', 'love': 'noon', 'home': 'terrace', 'word': 'studio', 'coins': 'evening'}      # each pair at home in its own place and time of day
SAY = {'round': ('it’s a circle.', 'the mirror says square.'), 'love': ('it’s a heart.', 'the mirror says star.'), 'home': ('it’s a house.', 'the mirror says heart.'),
       'word': ('it says HUH.', 'the mirror says WHY.'), 'coins': ('three circles.', 'the mirror says squares.')}
TURNED = {'round': ('turn it round:', 'now they swap.'), 'love': ('turn it round:', 'now they swap.'), 'home': ('turn it round:', 'now they swap.'), 'word': ('turn them round:', 'now they swap.'), 'coins': ('turn them round:', 'now they swap.')}


class Video(Drop):
    STYLE, AFTER = 'mirrorshape', 6.4

    def lead(self, spb): return max(8, 4 * round(7.8 / spb / 4))

    def plan(self, r):
        self.pair = K.pick('pair', list(PAIRS), r); self.place = K.pick('place', [PAIRS[self.pair]], r)
        b = 1 if self.beatf(2) > .78 * FPS * 2 else 2; self.turn = b                     # beats a half turn takes: two, one in a slow song
        bars = self.leadn // 4; t1 = 8 if bars >= 5 and self.beatf(4) < 55 else 4; t2 = max(t1 + 4, 4 * (bars - 1)) if bars > 2 else t1 + 2
        self.turns = [(int(round(self.beatf(t))), int(round(self.beatf(t + b)))) for t in (t1, t2)]
        after = max(1, round(5.4 / (self.beatf(4) / FPS))); after += self.beatf(self.leadn + 4 * after) < 12 * FPS      # whole bars, 12 seconds at least
        self.n = int(round(self.beatf(self.leadn + 4 * after))); self.t1 = self.t0 + self.n / FPS
        self.out_ = (self.land, self.land + int(1.7 * FPS)); self.back = (self.n - int(1.0 * FPS), self.n)
        self.nt = max(e - s for s, e in self.turns); self.no = self.out_[1] - self.out_[0]
        self.facts = dict(getattr(self, 'facts', {}), pair=[list(p) for p in A.PAIRS[self.pair]], outlines=[A.check(*q) for q in A.row(self.pair)], caption='one block, two shapes')

    # ---- which plate each frame shows
    def where(self, i):
        """(kind, step): 'a' the first hold, 'b' turned, 't' k steps into the turn, 'o' k steps into the camera's way out."""
        (a0, a1), (b0, b1) = self.turns
        if i >= self.back[0]:
            u = ease((i - self.back[0]) / (self.back[1] - self.back[0])); k = int(round((1 - u) * self.no)); return ('o', k) if k else ('a', 0)
        if i >= self.out_[0]:
            k = min(self.no, i - self.out_[0]); return ('o', k) if k else ('a', 0)
        if i >= b0: k = self.nt - int(round((i - b0) / (b1 - b0) * self.nt)); return ('t', k) if k > 0 else ('a', 0)
        if i >= a0: k = int(round((i - a0) / (a1 - a0) * self.nt)); return ('b', 0) if k >= self.nt else ('t', k) if k else ('a', 0)
        return 'a', 0

    def shots(self, need):
        S = []
        for kind, k in sorted(need):
            name = '%s%03d' % (kind, k)
            if kind == 'a': S.append((name, 0, 0, 100, 28))
            elif kind == 'b': S.append((name, 180, 0, 100, 28))
            elif kind == 't': S.append((name, 180 * ease(k / self.nt), 0, 67, 12))
            else: u = ease(k / self.no); S.append((name, 0, u, *((100, 28) if k == self.no else (67, 12))))
        return S

    def rewind(self):
        i = [min(int(x), self.n - 1) if int(x) >= 0 else self.n + int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')] + [0] if '--frames' in sys.argv else range(self.n)
        self.film = film.Film('mirror_scene.py', dict(pair=self.pair, place=self.place, seed=self.seed % 1000, res=[W, H], samples=16), self.shots({self.where(k) for k in i}))

    def picture(self, i):
        kind, k = self.where(i); img = self.film['%s%03d' % (kind, k)]; img = film.breathe(img, i, self.n, self.kick[min(i, len(self.kick) - 1)])
        a0, b0 = self.turns[0][0], self.turns[1][1]
        if i < a0: s, at = SAY[self.pair], 0
        elif i < b0: s, at = TURNED[self.pair], a0
        elif i < self.land + 14: s, at = SAY[self.pair], b0
        elif i < self.back[0] + 8: s, at = ('they’re neither.' if self.pair == 'coins' else 'it’s neither.' if self.pair != 'word' else 'it says nothing.', 'it only works from there.'), self.land + 14
        else: s, at = SAY[self.pair], self.back[0] + 8
        return film.words(img, s, self.credit, 1.0 if at == 0 else min(1, (i - at + 1) / 5), cy=1552)


if __name__ == '__main__': main(Video)
