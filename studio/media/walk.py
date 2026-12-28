"""An eye-level walk down a garden street where every thing beside the path turns into the thing after it, all the time, a wave of it at a time. On
the drop you stop; they do not. They hop past you down the road, still changing.

Ray-marched solids, morphed by blending their distance fields, so every in-between is a solid thing in the sun. The order is a ring of seven."""
import math
from .base import *


class Walk(World):
    SHADER = 'walk.glsl'; SAY = ('don\'t trust\nanything on\nthis street', 'they\'re leaving\nwithout you'); INK = ('#ffffff', '#0e4a52')
    PALS = {'noon': ('#4fbfd0', '#4f9a34'), 'mint': ('#6fd0b4', '#7aa832'), 'blush': ('#ff8468', '#4f9a34')}
    def plan(self, r): self.pal = self.v.knob('day', sorted(self.PALS)); self.side = r.choice((-1, 1)); self.z0 = r.uniform(0, 40)
    def look(self, t):
        L = self.v.land / FPS; b, bl = self.beat(t), self.beat(L); d = max(0., b - bl); P = self.PALS[self.pal]; st = math.floor(b / 2) + ease((b / 2 - math.floor(b / 2)) * 1.0) * 1.0 if b < bl else bl / 2 + d * .5
        v = 1.30; z = self.z0 + v * min(b, bl) * .62 + (1.6 * (1 - math.exp(-d * .9)) if d else 0); k = 1 if self.v.B[1] - self.v.B[0] >= 17 else 2; e = d / k; f = e - math.floor(e); go = math.floor(e) + ease(f / .78); run = (1.9 if k == 1 else 3.0) * go; hop = (math.sin(math.pi * min(1, f / .78)) * .95) if d > 0 else 0.      # on a quick song a hop takes two beats: faster, the shadows flicker
        by = .035 * abs(math.sin(b * math.pi)) if not d else 0.; u = ease(d / 3); ro = (.24 * self.side * math.sin(t * .4), 1.55 + by - .35 * u, z); at = (ro[0] + .55 * self.side * math.sin(b * .19) * (1 - u), 1.62 + .12 * math.sin(t * .5) + .10 * u, z + 5)
        return dict(uRo=ro, uAt=at, uF=1.55, uRoll=.035 * math.sin(b * math.pi / 2) * (1 - u), uStage=st + 20, uRun=run, uHop=hop, uTake=ease(d / 3.5), uRoll2=min(1., .25 + b / bl), uSky=lin(P[0]), uGr=lin(P[1]))
