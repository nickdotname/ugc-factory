"""The people of the paper videos, as jointed card puppets (brass pins at the joints, faces changed by swapping pieces).

Chump: our main character. A long mustard face with heavy pink eyelids, a drooping red nose and a cloud of 1970s hair in two
colours of scalloped card; pink polo-neck, teal flares. Origin: the base of his neck. His head is about 270 px wide at size 1."""
import math
from .kit import *

def lid(rx, ry, f):
    """The top part of an eye covered by a lid, f of the way down."""
    c = -ry + 2 * ry * f
    s = math.sqrt(max(0, 1 - (c / ry) ** 2)) * rx; up = [(rx * 1.06 * math.cos(b), ry * 1.06 * math.sin(b)) for b in np.linspace(math.asin(clamp(c / ry, -1, 1)), -math.pi - math.asin(clamp(c / ry, -1, 1)), 40)]
    return [np.array(up + [(-s * .5, c + 5), (0, c + 7), (s * .5, c + 5)])]

MOUTH = dict(sad=0, smile=0, o=0, grit=0, flat=0, sick=0, yell=0, puff=0)
def mouths(g, skin):
    m = {k: group(g, 0, -40 if k in ('sad', 'flat', 'puff', 'sick') else -34, 12) for k in MOUTH}
    sheet(m['sad'], smooth([(-52, 22), (-30, -4), (0, -14), (30, -4), (52, 22), (40, 26), (24, 8), (0, 0), (-24, 8), (-40, 26)]), 'plum', curl=0)
    sheet(m['smile'], smooth([(-70, -22), (0, -12), (70, -22), (52, 24), (0, 44), (-52, 24)]), 'plum', curl=0); sheet(m['smile'], smooth([(-56, -14), (0, -5), (56, -14), (50, 4), (0, 12), (-50, 4)]), 'cream', z=6, curl=0); sheet(m['smile'], ell(28, 13, 0, 28), 'verm', z=6, curl=0)
    sheet(m['o'], ell(27, 34), 'plum', curl=0); sheet(m['o'], ell(17, 11, 0, 18), 'verm', z=6, curl=0)
    sheet(m['grit'], smooth([(-62, -18), (0, -22), (62, -18), (62, 20), (0, 24), (-62, 20)]), 'plum', curl=0)
    for i in range(5): sheet(m['grit'], rect(19, 15, -44 + 22 * i, -8), 'cream', z=6, curl=0, th=4); sheet(m['grit'], rect(19, 15, -44 + 22 * i, 10), 'cream', z=6, curl=0, th=4)
    sheet(m['flat'], smooth([(-46, -5), (0, 2), (46, -8), (47, 5), (0, 14), (-46, 7)]), 'plum', curl=0)
    sheet(m['sick'], smooth([(-62, 4), (-40, -16), (-18, 0), (6, -16), (30, 0), (56, -14), (60, 2), (32, 18), (8, 4), (-16, 20), (-42, 4), (-56, 18)]), 'plum', curl=0); sheet(m['sick'], smooth([(4, 4), (34, 8), (36, 44), (20, 58), (4, 44)]), 'verm', z=6, curl=0)
    sheet(m['yell'], smooth([(-62, -34), (0, -46), (62, -34), (70, 30), (44, 78), (0, 88), (-44, 78), (-70, 30)]), 'plum', curl=0); sheet(m['yell'], smooth([(-50, -28), (0, -38), (50, -28), (46, -10), (0, -16), (-46, -10)]), 'cream', z=6, curl=0); sheet(m['yell'], smooth([(-40, 60), (-20, 32), (0, 40), (20, 32), (40, 60), (0, 78)]), 'verm', z=6, curl=0)
    sheet(m['puff'], ell(15, 10), 'plum', curl=0)
    return m

class Chump:
    def __init__(s, parent, x, y, z=100, sc=1, skin='gold', body=True, legs=False, chest=None):
        s.sc = sc; s.skin = skin; s.g = group(parent, x, y, z, 0, sc); g = s.g; s.legs = []
        if legs:
            for k in (-1, 1):
                l = group(g, k * 62, 300, 2 + 14 * (k > 0)); n = sticker(l, smooth([(-46, -16), (46, -16), (52, 130), (84, 296), (0, 306), (-84, 296), (-52, 130)], 6), 'teal'); sheet(l, rect(150, 20, 0, 262), 'gold', z=18, curl=0)
                f = group(l, 0, 300, 22); sticker(f, smooth([(-46, -14), (20 * k, -24), (46 * k + 30 * k, 0), (100 * k, 26), (92 * k, 48), (-46 * k, 48), (-52 * k, 10)], 6), 'verm'); sheet(f, rect(120, 12, 22 * k, 46), 'plum', z=20, curl=0); s.legs.append((l, f))
        if body:
            b = s.body = group(g, 0, 0, 24); sh = smooth([(-66, 6), (-128, 40), (-140, 120), (-128, 330), (0, 344), (128, 330), (140, 120), (128, 40), (66, 6), (0, 0)], 6)
            if chest: sh = hole(sh, *chest)
            s.top = sticker(b, sh, 'pink') if not chest else sheet(b, sh, 'pink', z=8)
            if not chest:
                for i, c in enumerate(('cream', 'verm', 'gold')): sheet(b, smooth([(-134, 0), (-70, 16), (0, 6), (70, 16), (134, 0), (133, 24), (70, 40), (0, 30), (-70, 40), (-133, 24)], 5), c, 0, 168 + 38 * i, 19 + i, curl=0, th=4)
            s.collar = sticker(b, smooth([(-72, -26), (0, -34), (72, -26), (78, 12), (0, 30), (-78, 12)], 6), 'pink', z=34, edge=6); sheet(b, smooth([(-70, -6), (0, 8), (70, -6), (71, 4), (0, 20), (-71, 4)], 5), 'verm', z=50, curl=0, th=3)
        s.arms = [s.arm(g, k) for k in (-1, 1)] if body else []
        h = s.head = group(g, 0, -10, 70)
        s.hair = [sheet(h, scallop(232, 11, .10, 0, -212, .1), 'verm', z=-60), sheet(h, scallop(196, 10, .11, 0, -214, .3), 'plum', z=-45), ]
        for k in (-1, 1): sticker(h, ell(30, 42), skin, k * 138, -150, -34, edge=7); 
        s.face = sticker(h, smooth([(0, -330), (92, -312), (134, -235), (138, -140), (118, -48), (64, 6), (0, 18), (-64, 6), (-118, -48), (-138, -140), (-134, -235), (-92, -312)], 6), skin, z=-14, edge=8)
        s.cheeks = [sheet(h, ell(27), 'pink' if skin == 'gold' else 'gold', k * 92, -104, 6, curl=0, th=3) for k in (-1, 1)]
        s.eyes = []
        for k in (-1, 1):
            e = group(h, k * 51, -196, 8); sheet(e, ell(50, 58), 'plum', curl=0, th=4); sheet(e, ell(45, 53), 'cream', z=6, curl=0, th=4)
            p = group(e, 0, 0, 13); sheet(p, ell(21, 24), 'plum', curl=0, th=4); sheet(p, ell(7), 'cream', 7, -9, 5, curl=0, th=2)
            sw = group(e, 0, 0, 13); a = np.linspace(0, 13, 90); q = np.stack([(4 + 2.7 * a) * np.cos(a), (4 + 2.9 * a) * np.sin(a)], 1); w = np.stack([(-0 + 2.7 * a) * np.cos(a), (0 + 2.9 * a) * np.sin(a)], 1); sheet(sw, [np.concatenate([q, w[::-1]])], 'plum', curl=0, th=4, cut='clean')
            hh = sheet(e, heart(80), 'verm', 0, 0, 16, curl=0); L = {f: sheet(e, lid(47, 55, f), 'pink' if skin == 'gold' else 'plum', z=22, curl=0, th=5) for f in (.32, .52, .97)}; s.eyes.append((e, p, sw, hh, L))
        s.brows = [sheet(h, smooth([(-46, 4), (0, -14), (46, 2), (42, 18), (0, 6), (-42, 20)], 5), 'plum', k * 56, -276, 22, curl=0) for k in (-1, 1)]
        s.nose = sticker(h, smooth([(-14, -46), (14, -46), (24, 0), (36, 28), (22, 52), (0, 58), (-22, 52), (-36, 28), (-24, 0)], 5), 'verm', 0, -136, 28, edge=5)
        s.mouth = mouths(h, skin)
        s.tache = group(h, 0, -84, 26)                       # two halves on one pin: it droops, lifts and flaps with the mouth
        s.wing = [sticker(s.tache, smooth([(k * x, y) for x, y in ((-4, -20), (30, -26), (66, -12), (92, 22), (104, 62), (86, 70), (62, 40), (34, 20), (-4, 14))], 5), 'plum', edge=5, back='cream') for k in (-1, 1)]
        s.fringe = group(h, 0, -300, 30); sheet(s.fringe, smooth([(-140, 62), (-128, -6), (-74, -52), (0, -66), (74, -52), (128, -6), (140, 62), (116, 66), (94, 30), (62, 48), (36, 22), (8, 42), (-20, 20), (-50, 46), (-82, 28), (-112, 66)], 6), 'plum', curl=0, step=7)
        s.face_is()
    def arm(s, g, k):
        u = group(g, k * 116, 62, 60); sticker(u, smooth([(-32, -30), (32, -30), (30, 160), (0, 176), (-30, 160)], 6), 'pink', edge=6); l = group(u, 0, 150, 20); sticker(l, smooth([(-29, -20), (0, -32), (29, -20), (33, 122), (-33, 122)], 6), 'pink', edge=6); sheet(l, rect(74, 22, 0, 116), 'verm', z=16, curl=0)
        sheet(l, ell(11), 'gold', 0, 0, 18, curl=0); sheet(u, ell(11), 'gold', 0, 0, 18, curl=0)
        h = group(l, 0, 128, 34); sticker(h, smooth([(-k * a, b) for a, b in ((-22, -8), (22, -8), (34, 20), (52, 14), (46, 44), (32, 72), (10, 82), (-14, 80), (-32, 64), (-36, 26))], 5), s.skin, edge=6)
        for i in (-1, 1): sheet(h, rect(4, 30, i * 11, 62), 'plum', z=17, curl=0, th=2, cut='clean')
        return u, l, h, k
    def reach(s, i, x, y, bend=None, hand=0, z=60, show=True):
        """Put hand i (0 his right, on our left; 1 the other) at x, y (from the base of the neck)."""
        u, l, h, k = s.arms[i]; sx, sy = k * 116, 62; dx, dy = x - sx, y - sy; A, B = 150, 150; d = clamp(math.hypot(dx, dy), 30, A + B - 1); a = math.atan2(dx, dy); c = math.acos(clamp((A * A + d * d - B * B) / (2 * A * d), -1, 1)); b = bend if bend is not None else k
        up = a + b * c; ex, ey = sx + A * math.sin(up), sy + A * math.cos(up); tx, ty = sx + d * math.sin(a), sy + d * math.cos(a); lo = math.atan2(tx - ex, ty - ey)
        u.at(r=-math.degrees(up), z=z, show=show); l.at(r=-math.degrees(lo - up)); h.at(r=hand)
    def face_is(s, mouth='sad', look=(0, 0), lids=.32, brow=0, eyes='dot', lift=0, tilt=0, nod=0, puff=1, wide=1, spin=0, lid2=None, flap=0):
        s.head.at(r=tilt, dy=nod)
        for k, m in s.mouth.items(): m.at(show=k == mouth)
        for i, (e, p, sw, hh, L) in enumerate(s.eyes):
            e.at(s_=wide); p.at(dx=look[0] * 20, dy=look[1] * 24, show=eyes == 'dot'); sw.at(r=spin * (1 if i else -1), show=eyes == 'swirl'); hh.at(show=eyes == 'heart', s_=1 + .1 * math.sin(math.radians(spin))); f = lids if i == 0 or lid2 is None else lid2
            for q, n in L.items(): n.at(show=f == q)
        w = dict(smile=-24, yell=-10, o=-6, grit=4, puff=-14, flat=6, sick=12, sad=14)[mouth]
        for i, q in enumerate(s.wing): q.at(r=(w + flap) * (1 if i else -1))
        for i, b in enumerate(s.brows): b.at(r=brow * (-1 if i else 1), dy=-lift)
        for i, c in enumerate(s.cheeks): c.at(s_=puff, dx=(puff - 1) * (22 if i else -22), dz=(puff - 1) * 14)
    def breathe(s, t, beat=0):
        for i, h in enumerate(s.hair): h.at(r=(4 + 2 * i) * math.sin(t * 2.2 + i * 2), s_=1 + .05 * beat * (1 + i * .4))


class Girl:
    """The one he should not be crying over: a plum bob, heavy lids, gum. face() alone is what the globe wears. Origin: chin."""
    def __init__(s, parent, x, y, z=100, sc=1, skin='pink', head=True):
        s.g = g = group(parent, x, y, z, 0, sc)
        if head:
            sheet(g, smooth([(-120, -160), (-70, -250), (0, -272), (70, -250), (120, -160), (132, -10), (92, 26), (0, 0), (-92, 26), (-132, -10)], 6), 'gold', z=-16)
            sticker(g, smooth([(-88, -150), (-50, -214), (0, -224), (50, -214), (88, -150), (76, -44), (30, 0), (-30, 0), (-76, -44)], 6), skin, edge=5)
            sheet(g, smooth([(-100, -128), (-94, -210), (0, -252), (94, -210), (100, -128), (60, -166), (0, -174), (-60, -166)], 6), 'gold', z=24, curl=0)
        s.eyes = []
        for k in (-1, 1):
            e = group(g, k * 38, -112, 16); sheet(e, ell(30, 25), 'cream', curl=0, th=4); p = sheet(e, ell(12), 'plum', 0, 4, 6, curl=0, th=4); l = sheet(e, lid(31, 26, .5), 'verm' if head else 'pink', z=12, curl=0, th=4); L = sheet(e, lid(31, 26, .97), 'verm' if head else 'pink', z=12, curl=0, th=4)
            for i in range(3): sheet(e, poly((-3, 0), (3, 0), (1, -20), (-1, -20)), 'plum', k * (18 + 7 * i), -9 + 4 * i, 18, r=k * (22 + 22 * i), curl=0, th=2, cut='clean')
            s.eyes.append((e, p, l, L))
        sheet(g, smooth([(-6, -70), (6, -70), (12, -58), (0, -52), (-12, -58)], 5), 'plum' if not head else 'verm', z=16, curl=0, th=3)
        s.lips = [group(g, 0, -28, 16) for _ in range(2)]
        sheet(s.lips[0], smooth([(-30, 0), (-10, -13), (0, -7), (10, -13), (30, 0), (12, 13), (-12, 13)], 6), 'verm', curl=0, th=4, step=5); sheet(s.lips[0], rect(38, 3, 0, 0), 'plum', z=5, curl=0, th=2, cut='clean')
        sheet(s.lips[1], ell(18, 17), 'verm', curl=0, th=4); sheet(s.lips[1], ell(9), 'plum', z=5, curl=0, th=2)
        sheet(g, ell(4), 'plum', 34, -46, 16, curl=0, th=2)
    def face_is(s, look=(0, 0), shut=False, lips=0):
        for e, p, l, L in s.eyes: p.at(dx=look[0] * 12, dy=look[1] * 9); l.at(show=not shut); L.at(show=shut)
        for i, q in enumerate(s.lips): q.at(show=i == lips)
