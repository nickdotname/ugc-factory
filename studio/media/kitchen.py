"""Wallpaper that breathes, in a pale kitchen from 1974. On the drop its flowers get down off the wall and walk, on the beat, and leave their places blank.

Ray-marched: the wall is a real surface with the print a millimetre proud of it, lit by one window. A flower off the wall is the same shape, thicker, with legs."""
import math
from .base import *


class Kitchen(World):
    SHADER = 'kitchen.glsl'; SAY = ('is the wallpaper\nbreathing?', 'ok. nobody\npanic'); INK = ('#5a2f12', '#fff4da')
    #        paper      petals                             cupboards  lino
    PALS = {'harvest': ('#f5e7c6', '#dd6b26', '#e3a92c', '#f3f0dc', '#98a257', '#e9b48c'), 'peach': ('#f9dcc0', '#c9502b', '#f0b23a', '#fbf3e0', '#7fa08a', '#efc36f'), 'avocado': ('#e9e8c2', '#e08a2a', '#c4482a', '#fdf6e0', '#d9a441', '#a9b56a')}
    def plan(self, r): self.pal = self.v.knob('paper', sorted(self.PALS)); self.side = r.choice((-1, 1))
    def look(self, t):
        P = [lin(x) for x in self.PALS[self.pal]]; L = self.v.land / FPS; d = t - L; b = self.beat(t); bl = self.beat(L); u = max(0, min(1, t / L)); w = ease((d + .10) / .8); s = max(0., b - bl - .5); s = math.floor(s) + ease((s - math.floor(s)) / .8)
        breath = (.65 + 1.5 * u) * (.62 + .62 * math.sin(b * math.pi / 2)) * (1 - .8 * ease((d + .1) / .5)); a = ease((d - .2) / 3.2); si = self.side
        ro = (si * (.42 - .30 * u) - .15 * si * a, 1.85 + .10 * math.sin(t * .5) - .22 * a, 4.35 - 1.05 * u - .35 * a); at = (si * .05 * (1 - u), 1.98 + .10 * u - .30 * a, 0)
        return dict(uRo=ro, uAt=at, uF=2.25, uRoll=.03 * math.sin(t * .8), uW=w, uBr=breath, uS=s, uC1=P[0], uC2=P[1], uC3=P[2], uC4=P[3], uC5=P[4], uC6=P[5])
