"""The riders: round, faceless-but-for-the-eyes clay people, posed by joints. No game's or film's characters."""
import numpy as np
from .gfx import *


def ik(a, b, l1, l2, bend):
    """The knee or elbow between a and b, pushed towards `bend`."""
    a, b, bend = (np.asarray(v, float) for v in (a, b, bend)); d = b - a; L = np.linalg.norm(d); L2 = min(max(L, 1e-4), (l1 + l2) * .999); u = d / max(L, 1e-6); x = (l1 * l1 - l2 * l2 + L2 * L2) / (2 * L2); h = np.sqrt(max(l1 * l1 - x * x, 0)); s = bend - u * np.dot(bend, u); s /= max(np.linalg.norm(s), 1e-6)
    return a + u * x + s * h, a + u * L2


class Person:
    """Draws into a list of (unit name, matrix, colour, material). Local axes: x right, y up, -z the way they face."""
    def __init__(self, skin='#e8b48c', hair='#3a2418', top='#f4f1ea', legs='#33415c', shoe='#f7f4ee', style='short', extra=None): self.c = {k: hexc(v) for k, v in dict(skin=skin, hair=hair, top=top, legs=legs, shoe=shoe, extra=extra or top).items()}; self.style = style

    def pose(self, M, hip, chest, head, hands, feet, t=0.0, look_=0.0, tilt=0.0, wind=.6, blink=False):
        """hip, chest (between the shoulders), head (middle), hands (l, r), feet (l, r): points in M's space."""
        o = []; c = self.c; V = lambda *a: np.array(a, float); hip, chest, head = V(*hip), V(*chest), V(*head)
        def tb(a, b, r, col, m=0): o.append(('tube', M @ between(a, b, r), col, m)); o.append(('ball', M @ T(*a) @ S(r), col, m)); o.append(('ball', M @ T(*b) @ S(r), col, m))
        up = chest - hip; up /= max(np.linalg.norm(up), 1e-6); right = V(1, 0, 0) - up * up[0]; right /= np.linalg.norm(right); fwd = np.cross(up, right)
        tb(hip, chest - up * .02, .165, c['top']); o.append(('ball', M @ T(*(hip - up * .01)) @ S(.18, .15, .17), c['legs'], 0))
        for s, h, f in ((-1, hands[0], feet[0]), (1, hands[1], feet[1])):
            sh = chest + right * s * .19 - up * .03; el, hd = ik(sh, h, .27, .27, V(s * .9, -.7, .5)); tb(sh, el, .068, c['top']); tb(el, el + (hd - el) * .72, .060, c['top']); tb(el + (hd - el) * .72, hd, .046, c['skin']); o.append(('ball', M @ T(*hd) @ S(.066), c['skin'], 0))
            hp = hip + right * s * .095; kn, ft = ik(hp, V(*f) + V(0, .09, 0), .36, .36, V(s * .35, .15, -1)); tb(hp, kn, .092, c['legs']); tb(kn, ft, .076, c['legs']); o.append(('ball', M @ T(*(ft + V(0, -.035, -.06))) @ S(.085, .062, .155), c['shoe'], 0)); o.append(('ball', M @ T(*(ft + V(0, -.075, -.06))) @ S(.088, .025, .16), (1, 1, 1), 0))
        tb(chest + up * .05, head - V(0, .16, 0), .062, c['skin']); H = M @ T(*head) @ R('y', look_) @ R('x', tilt); o.append(('ball', H @ S(.225, .235, .225), c['skin'], 0))
        for s in (-1, 1): o.append(('ball', H @ T(s * .085, .0, -.205) @ S(.026, .004 if blink else .038, .018), (.06, .05, .06), 6)); o.append(('ball', H @ T(s * .222, -.01, 0) @ S(.03, .05, .04), c['skin'], 0))
        o.append(('ball', H @ T(0, -.05, -.222) @ S(.024, .02, .03), tuple(np.array(c['skin']) * .93), 0)); sw = np.sin(t * 9) * .05
        if self.style == 'pony':
            o.append(('ball', H @ T(0, .045, .035) @ S(.245, .235, .235), c['hair'], 0)); p = V(0, .13, .22); o.append(('ball', H @ T(*p) @ S(.055), c['extra'], 6))
            for k in range(6): q = p + V(np.sin(t * 9 - k * .8) * .028, .02 - .012 * k * k * (1.35 - wind), .078); o.append(('tube', H @ between(p, q, .075 - .007 * k), c['hair'], 0)); o.append(('ball', H @ T(*q) @ S(.075 - .007 * k), c['hair'], 0)); p = q
        elif self.style == 'cap':
            o.append(('ball', H @ T(0, .02, .035) @ S(.24, .205, .225), c['hair'], 0)); o.append(('ball', H @ T(0, .085, .0) @ S(.243, .175, .24), c['extra'], 0)); o.append(('ball', H @ T(0, .075, .235) @ S(.155, .02, .15), c['extra'], 0))
        elif self.style == 'beanie':
            o.append(('ball', H @ T(0, .0, .04) @ S(.24, .2, .22), c['hair'], 0)); o.append(('ball', H @ T(0, .085, .005) @ S(.247, .19, .245), c['extra'], 0)); o.append(('ball', H @ T(0, .29, .0) @ S(.075), (1, 1, 1), 0))
            n = chest + up * .07; o.append(('ball', M @ T(*n) @ S(.15, .06, .15), hexc('#ffce3a'), 0)); p = n + V(.08, 0, .12)
            for k in range(6): q = p + V(np.sin(t * 11 - k) * .035, .02 + np.cos(t * 8 - k) * .02, .10); o.append(('tube', M @ between(p, q, .05), hexc('#ffce3a') if k % 2 else hexc('#e8483f'), 0)); o.append(('ball', M @ T(*q) @ S(.05), hexc('#ffce3a'), 0)); p = q
        elif self.style == 'long':
            o.append(('ball', H @ T(0, .045, .035) @ S(.25, .235, .235), c['hair'], 0))
            for s in (-1.5, -.9, -.3, .3, .9, 1.5):                                             # four locks streaming back in the wind
                p = V(s * .10, .05 + .05 * (1.5 - abs(s)), .10)
                for k in range(5): q = p + V(s * .012 + np.sin(t * 8 - k * .9 + s) * .022, (.015 - .02 * k) * wind - .10 * (1 - wind), .10 * wind + .02); r = .115 - .017 * k; o.append(('tube', H @ between(p, q, r), c['hair'], 0)); o.append(('ball', H @ T(*q) @ S(r), c['hair'], 0)); p = q
        else: o.append(('ball', H @ T(0, .055, .04) @ S(.24, .225, .225), c['hair'], 0)); o.append(('ball', H @ T(.05, .19, -.1) @ S(.14, .07, .1), c['hair'], 0))
        return o
