"""Where the camera goes in the crowd games, in beats. A view is (x, height, z, yaw, roll, zoom): metres, radians, 1 = the still view.

Everything keeps the sun in the picture (the words are on it), so a close view is the camera walking INTO the crowd, not a crop. A shot is
(beat, beat, from, to, how it starts, what must not be hidden, over): 'cut', 'go' (carries on from where the last one was), 'whipL' / 'whipR'
(thrown sideways, everything drags); see: an (x, z) nobody may stand in front of; over: two people with their backs to us at the sides."""
import math
import numpy as np

WIDE = (0, 4.55, 0, 0, 0, 1.); HOME = (.25, 2.75, 3.3, -.02, .03, 1.); CENTRE = (0, 12.)


def finale(red):
    """From the drop on, the same in every game: up off the floor, in among them, over the pit, home."""
    return [(32, 36, (0, 2.2, 4.4, 0, -.04, 1.06), (0, 8.8, -1.5, 0, .05, .94), 'cut', CENTRE, 0), (36, 40, (-.5, 2.4, 3.4, .05, .05, 1.), (.6, 2.2, 5.0, -.05, -.05, 1.08), 'whipL', CENTRE, 1),
            (40, 44, (-3.2, 7.6, 1.6, .20, -.10, 1.), (3.2, 6.2, 2.4, -.20, .10, 1.), 'whipR', None, 0), (44, 48, (0, 5.6, -.4, 0, .04, 1.), HOME, 'cut', CENTRE, 0)]


def shots(game, at):
    """at: where the people the camera visits stand: red, blue, one, two (the freeze's answers), stuck, you."""
    r, b = at['red'], at['blue']; near = lambda p, q=2.7, h=1.95, k=.62, **o: (p[0] * k, h, p[1] - q, -.02 * np.sign(p[0]), .03 * np.sign(p[0]), 1.); mir = lambda v: (-v[0], v[1], v[2], -v[3], -v[4], v[5])
    if game == 'side':
        L1, L2 = (-2.7, 3.5, 2.2, .17, .06, 1.), (-1.5, 2.6, 4.6, .10, .02, 1.)
        return [(0, 4, HOME, (0, 5.0, -.2, 0, -.02, 1.), 'go', CENTRE, 0), (4, 8, L1, L2, 'whipL', None, 0), (8, 12, mir(L1), mir(L2), 'whipR', None, 0), (12, 14, near(r), near(r, 2.2), 'whipL', r, 0), (14, 16, near(b), near(b, 2.2), 'whipR', b, 0),
                (16, 20, (0, 9.6, -1.6, 0, -.09, 1.), (0, 5.4, 1.6, 0, .07, 1.), 'cut', None, 0), (20, 24, (0, 2.7, 1.8, 0, .03, 1.), (0, 2.2, 6.4, 0, -.03, 1.1), 'cut', CENTRE, 0), (24, 28, (0, 5.4, -.8, 0, .10, .96), (0, 3.2, 3.4, 0, -.10, 1.1), 'cut', None, 0),
                (28, 32, (0, 2.9, 3.6, 0, 0, 1.), (0, 1.9, 6.7, 0, .02, 1.12), 'cut', CENTRE, 0)] + finale(r)
    if game == 'freeze':
        one, two = at['one'], at['two']; F2 = (-.9, 4.0, 2.2, .08, .05, 1.)
        G1, G2 = ((-.9, 4.3, .2, .05, .05, 1.), (.7, 3.7, 1.4, -.04, -.04, 1.)) if at.get('pair') else ((-.7, 1.75, 3.4, .04, .06, 1.), (.7, 1.95, 4.8, -.04, -.04, 1.))      # two people to find need the wide view; the sun is best from under everybody's feet
        return [(0, 4, HOME, (0, 4.8, .2, 0, -.02, 1.), 'go', CENTRE, 0), (4, 8, (-.4, 2.4, 3.2, .04, .04, 1.), (.5, 2.3, 4.6, -.04, -.04, 1.06), 'whipL', CENTRE, 1), (8, 12, (1.1, 4.7, .8, -.10, -.03, 1.), F2, 'cut', one, 0), (12, 14, F2, near(one, 3.0, 2.0, .80), 'push', one, 0),
                (14, 18, (2.0, 1.9, 4.9, -.13, .07, 1.), (-1.6, 2.6, 3.6, .10, -.06, 1.), 'whipR', CENTRE, 0), (18, 22, (-2.0, 7.4, -1., .13, .05, 1.), (1.4, 5.6, 2.0, -.08, -.05, 1.), 'cut', two, 0), (22, 24, (1.4, 5.6, 2.0, -.08, -.05, 1.), near(two, 3.4, 2.1, .84), 'push', two, 0),
                (24, 28, (-3.0, 2.3, 3.6, .14, -.06, 1.), (1.6, 2.2, 4.2, -.10, .05, 1.05), 'whipL', None, 0), (28, 33, G1, G2, 'cut', None if at.get('pair') else (0, 14., 1), 0), (33, 36, G2, (0, 8.2, .2, 0, 0, 1.), 'push', None, 0)] + [(36, 38) + s[2:] if s[0] == 32 else (38, 40) + s[2:] if s[0] == 36 else s for s in finale(r)]
    if game == 'wave':
        a, z = (-2.4, 4.6, .8, .12, .05, 1.), (2.2, 3.5, 2.4, -.11, -.05, 1.)
        return [(0, 4, HOME, (0, 4.8, .4, 0, -.02, 1.), 'go', CENTRE, 0), (4, 8, a, z, 'cut', None, 0), (8, 12, z, a, 'go', None, 0), (12, 16, (1.6, 2.2, 5.2, -.10, .07, 1.), (-1.2, 2.3, 6.4, .08, -.07, 1.), 'whipR', CENTRE, 0), (16, 20, (-.5, 2.5, 3.8, .04, -.04, 1.), (.5, 2.3, 5.0, -.04, .05, 1.05), 'whipL', CENTRE, 1),
                (20, 24, (0, 6.7, -3., 0, -.12, 1.), (0, 5.9, -1.2, 0, .12, 1.), 'cut', None, 0), (24, 28, (-2.2, 3.4, 3.0, .12, .06, 1.), (-.5, 2.5, 6.6, .03, -.02, 1.), 'cut', CENTRE, 0), (28, 32, (0, 4.4, 4.6, 0, 0, 1.), (0, 2.5, 8.3, 0, .03, 1.1), 'cut', CENTRE, 0)] + finale(r)
    st = at.get('stuck', r)
    return [(0, 4, HOME, (0, 5.4, 0, 0, -.02, 1.), 'go', CENTRE, 0), (4, 8, (0, 5.4, 0, 0, -.02, 1.), (-.8, 2.9, 3.4, .05, .05, 1.), 'go', None, 0), (8, 12, (2.4, 3.1, 3.2, -.13, -.06, 1.), (.8, 1.6, 5.0, -.05, .03, 1.), 'whipR', None, 0), (12, 16, (-1.4, 1.3, 4.6, .08, .06, 1.), (.6, 1.15, 6.0, -.04, -.03, 1.), 'cut', CENTRE, 0),
            (16, 20, near(r, 2.9, 1.5), near(r, 2.2, 1.35), 'whipL', r, 0), (20, 24, (0, 9.2, -.6, 0, .10, 1.), (0, 7.6, 2.4, 0, -.08, 1.), 'cut', None, 0), (24, 28, (0, 7.6, 2.4, 0, -.08, 1.), (0, 2.4, 6.2, 0, .02, 1.04), 'go', CENTRE, 0), (28, 32, near(st, 4.2, 1.7), near(st, 2.5, 1.35), 'cut', st, 0)] + finale(r)


SM = lambda u: u * u * (3 - 2 * u)


class Director:
    def __init__(self, table): self.t = table; assert table[0][0] == 0 and table[-1][1] == 48 and all(p[1] == q[0] for p, q in zip(table, table[1:]))

    def at(self, b): return next(k for k, s in enumerate(self.t) if s[0] <= b < s[1])

    def view(self, b, still=False):
        """-> the view, the shot's number, how many pixels a whip drags the picture."""
        k = self.at(b); a, z, p, q, how, _see, _over = self.t[k]; u = (b - a) / (z - a); p, q = np.array(p, float), np.array(q, float); e = 1 - (1 - min(1, u * (z - a) / .8)) ** 3 if how == 'push' else .35 * u + .65 * SM(u); v = p + (q - p) * e; drag = 0.
        def throw(s, side): v[3] += side * .75 * s ** 2; return abs(side) * 230 * s * (1130 / 1130)
        if how.startswith('whip') and b - a < .32: drag += throw(1 - (b - a) / .32, -1 if how[-1] == 'R' else 1)
        nx = self.t[(k + 1) % len(self.t)]
        if nx[4].startswith('whip') and z - b < .20: drag += throw(1 - (z - b) / .20, 1 if nx[4][-1] == 'R' else -1)
        return v, k, drag
