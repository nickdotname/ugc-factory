"""Into one pore of an orange, where it is winter; into a pore of the apple there, where it is spring; into a lemon, where it is summer again and the
orange hangs on its tree. On the drop, back out through all of it, and the picture you end on is the one you began with.

Ray-marched, one unbroken move: the ray that goes into the pore goes on in the next season's air, seen from its own scale (fruit.glsl)."""
import math
from .base import *


class Fruit(World):
    SHADER = 'fruit.glsl'; SCALE = .85; SAY = ('look closer\nat the orange', 'so what are\nwe inside of?'); INK = ('#ffffff', '#23380c')
    D0, E = 9.0, .025
    def plan(self, r): self.first = {'summer': 0, 'winter': 1, 'spring': 2}[self.v.knob('season', ['summer', 'winter', 'spring'])]; self.side = r.choice((-1, 1)); self.SAY = ('look closer\nat the %s' % ('orange', 'apple', 'lemon')[self.first], self.SAY[1])
    def deep(self, t):
        """Where we are: whole numbers are doorways. In by the drop three seasons deep, out again in a rush."""
        L = self.v.land / FPS; b, bl = self.beat(t), self.beat(L)
        if t <= L: x = b / bl; f = b - math.floor(b); return 3 * (.10 + .90 * ((x + (.035 * (ease(f * 1.6) - f) if x < .97 else 0)))) - .30 * (1 - ease(x * 6)) * 0
        u = min(max((t - L - .08) / 4.7, 0), 1); r = .16; v = 1 / (1 - r)                     # an even pace with soft ends: at the peak of an eased curve the seasons flicker
        q = v * u * u / (2 * r) if u < r else 1 - v * (1 - u) ** 2 / (2 * r) if u > 1 - r else v * (u - r / 2); return 3 - 2.70 * q
    def subs(self, i): return 4 if 0 <= i - self.v.land < 146 else self.SUB
    def look(self, t):
        s = max(0., self.deep(t)); k = int(math.floor(min(s, 2.9999))); f = s - k; a = math.log((self.D0 + self.E) / self.E); d = (self.D0 + self.E) * math.exp(-a * f) - self.E; y = .46; x = .22 * self.side; n = math.sqrt(1 + x * x + y * y)
        return dict(uA=(x / n, y / n, 1 / n), uS=float((k + self.first) % 3), uDist=max(d, 1e-4), uD0=self.D0, uE=self.E, uF=1.35, uRoll=.25 * math.sin(s * math.pi * 2 / 3) * self.side)
