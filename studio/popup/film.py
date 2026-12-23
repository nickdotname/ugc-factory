"""The staging of Full Ride, 77.6 to 92.2 s: a school that unfolds into a royal court, six spreads, and the last picture is the first one inside a smaller book.

    0.0 A  LIKE TO KEEP IT COOL / 68 DEGREES (a thermostat wheel; the degrees are diplomas) UP IN THIS #$@!
    3.4 B  EDUCATION / YOU'RE IN SCHOOL (a school of fish) / CHECK THE SYLLABUS (a silly bus) YOU KNOW I'M RIGHT (its stop arm)
    6.2 C  AIN'T NO TIME (the clock springs off the wall) TO TEACH A LESSON / NO NO NO (three desk lids)
    8.3 D  THIS AIN'T OBSESSION (says he, in front of the shrine)
    9.3 E  CALL ME FATHER (on the phone) / #$@!'S A BLESSING (from a dove)
   10.8 F  YOU AIN'T NO QUEEN (her crown springs off) / BUT YOU'RE REALLY TRYING TO PLAY ME AS THE JESTER (a hand of cards) / TRYNA IMPRESS HER: he opens a tiny
           pop-up book, and the camera goes into it: spread A, t = 0.
Times are seconds from T0; every word's time is lines.json's."""
import math
import numpy as np
from popup import cast as C, press as P, sets as Z
from popup.press import cut, word
from popup.stage import Spread, T, R, S, mat, cl, ease, io, spring, path, W, H

T0, T1, FPS = 77.60, 92.20, 30; DUR = T1 - T0
TURN = [(3.24, 3.66), (6.08, 6.46), (8.24, 8.62), (9.06, 9.46), (10.66, 11.04)]
_C = {}


def K(name, fn, **k):
    """A card, printed once."""
    if name not in _C: _C[name] = cut(fn(), **k)
    return _C[name]


def halves(name, fn, **k):
    if name not in _C: p = fn(); _C[name] = (cut(p, side='L', **k), cut(p, side='R', **k))
    return _C[name]


def bulb():
    if 'bulb' not in _C:
        v = []; n, m = 14, 9; q = lambda i, j: np.array([math.sin(math.pi * j / m) * math.cos(6.28319 * i / n), math.sin(math.pi * j / m) * math.sin(6.28319 * i / n), math.cos(math.pi * j / m)])
        for i in range(n):
            for j in range(m):
                a, b, c, d = q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)
                for u in (a, b, c, a, c, d): v.append([*u, *u, 0, 0, 1])
        _C['bulb'] = P.Card(np.full((4, 4, 4), 255, np.uint8), np.array(v, 'f4'), (0, 0, 1, 1), 1.)
    return _C['bulb']


FACES = dict(cream='#fff4d6', gold=['#d98a10', '#ffd65a', '#fff0b0'], ice=['#4fb4dc', '#c8f2ff', '#ffffff'], red=['#a01824', '#f0505a'], green=['#1c7a44', '#7fe08a'], pink=['#d23a6a', '#ffb0c0'])


def put(out, wd, M, **o):
    for c, z in wd['layers']: out.append((c, M @ T(0, 0, z), o))


class Set:
    """One spread at one moment: its angle, the things on it, and which page the loose words are glued to."""
    def __init__(self, t, opened, closing):
        a = io(t, *opened) if opened else 1.; b = io(t, *closing) if closing else 0.
        self.sp = Spread(180. * a if a < 1 else 180., 180. * b); self.t = t; self.out = []; self.side = 'L' if b > 0 or (closing and t > closing[0] - .3) else 'R'; self.close = closing[0] if closing else 1e9; self.vis = self.sp.th > 1.5; self.open = self.sp.th / 180.

    def add(self, c, M, **o): self.out.append((c, M, o))
    def wall(self, y0, pair, **o): L, R_ = self.sp.wall(y0); self.add(pair[0], L, **o); self.add(pair[1], R_, **o)
    def slot(self, h=.6):
        """Tall figures are pushed up through a slot by the opening pages, and pulled down before they close."""
        return T(0, -h * (1 - ease(self.open, .55, 1.) * (1 - ease(self.t, self.close - .16, self.close + .12))), 0)
    def corners(self, k, xs=(-1.12, 1.18)):
        for x in xs: q = ease(self.open, .8, 1.) * (1 - ease(self.t, self.close - .1, self.close + .06)); q > .02 and self.add(K('prop' + k, lambda: Z.props(k)), self.sp.page(x, -1.42, self.side) @ R('x', 90 * q) @ T(0, .01, 0) @ S(.72))
    def tab(self, on, off=1e9, x=.62, pull=.30):
        """A tab at the page's edge; what it works moves as it is drawn out."""
        q = .10 + pull * (spring(self.t, on, 2.6, .5) - ease(self.t, off, off + .2)); self.add(K('tab', Z.tab), self.sp.page(x, -1.42 - q, self.side) @ T(0, 0, .012))
    def up(self, x, y, z=0., s=1., side=None):
        """A flap hinged on the page at (x, y): s = 0 on its back, 1 upright."""
        return self.sp.page(x, y, side or self.side) @ R('x', 90. * s) @ T(0, z + .01, 0)

    def flap(self, txt, size, face, x, y, on, off=1e9, z=.10, f=3.2, foil=False, sc=1., track=.02):
        """A word that springs up from the page when it is sung and lies down again."""
        s = spring(self.t, on - .10, f * 1.2) * (1 - ease(self.t, off, off + .12)) * (1 - ease(self.t, self.close - .06, self.close + .10)); w0 = P.FONT.layout(txt, 1., track)[1]; size = min(size, (1.36 if y < -.5 else 1.6) / w0)
        if s < .02: return
        put(self.out, W_(txt, size, face, foil, track, base=z), self.up(x, y, z, s) @ S(sc), trans=.25)

    def sign(self, txt, size, face, y, z, on, x=0., off=1e9, n=.10, axis='y', foil=False, track=.02, a=-95.):
        """A word fixed to the wall's direction at height z that swings out when it is sung."""
        w0 = P.FONT.layout(txt, 1., track)[1]; size = min(size, 1.62 / w0); s = spring(self.t, on - .10, 3.8) * (1 - ease(self.t, off, off + .12))
        if s < .03: return
        put(self.out, W_(txt, size, face, foil, track), self.sp.at(.0, y, 'R') @ T(x, z, n) @ R(axis, a * (1 - s)), trans=.25)


def W_(txt, size, face, foil=False, track=.02, base=None):
    k = ('w', txt, size, face, foil, base)
    if k not in _C: _C[k] = word(txt, size, FACES[face], foil=foil, track=track, base=base)
    return _C[k]


def figure(out, M, kind='jacket', mood='cool', hat=None, aL=20., aR=20., hL='open', hR='open', tilt=0., sc=1., kindR=None, neck=0.):
    M = M @ S(sc); out.append((K('body-' + kind, lambda: C.dylan_body(kind)), M, {})); k2 = kindR or kind
    out.append((K('head-%s-%s' % (mood, hat), lambda: C.dylan_head(mood, hat)), M @ T(0, 1.0 + neck, .045) @ R('z', tilt), {}))
    for s, a, h, kk in ((-1, -aL, hL, kind), (1, aR, hR, k2)): out.append((K('arm-%s-%s' % (kk, h), lambda: C.arm(kk, h)), M @ T(s * .225, .885, .05) @ R('z', a), {}))


# ---------------------------------------------------------------- the spreads
def A(t, tiny=False):
    s = Set(t, None, TURN[0]); sp = s.sp; o = s.out; wob = math.sin(t * 5.2)
    s.wall(1.25, halves('a_sky', Z.a_sky)); s.wall(.80, halves('a_trees', Z.a_trees)); s.wall(-.02, halves('a_bank', Z.a_bank))
    D = sp.at(0, .42, 'R'); a = 68 - 56; wh = 15. * a + 15. * 24 * (1 - io(t, .35, 1.24)) * 1.0 + 14 * math.exp(-max(0, t - 1.24) * 5) * math.sin(max(0, t - 1.24) * 26) * (t > 1.24)       # two turns, then it catches on 68
    fan = spring(t, 1.74, 2.4, .22) * (1 - ease(t, 3.05, 3.3))
    if fan > .02:
        for k in range(11): q = (k - 5) * 21. * fan; s.add(K('diploma', C.diploma), D @ T(0, 1.35, -.06 - .012 * (k % 3)) @ R('z', -q + 2 * math.sin(t * 7 + k)) @ T(0, .30 + .32 * fan, 0) @ S(1.02))
    s.add(K('a_dial', Z.a_dial), D); s.add(K('a_wheel', Z.a_wheel, margin=.0), D @ T(0, 1.35, .045) @ R('z', wh)); s.add(K('a_pointer', Z.a_pointer), D @ T(0, 2.17, .10))
    s.flap('HER', .34, 'red', 0, -.82, -.20, -.02, z=.10); s.flap('LIKE TO', .20, 'cream', 0, -.74, .09, .74, z=.48); s.flap('KEEP IT', .27, 'gold', 0, -.84, .41, .74, z=.10); s.corners('A'); s.tab(1.02, 2.80)
    n68 = spring(t, 1.10, 2.8, .2)
    if n68 > .02: put(o, W_('68', .52, 'gold'), D @ T(0, 1.16 - .5 * (1 - n68), .10 + .22 * min(n68, 1.3)) @ R('x', 70 * (1 - n68)), trans=.2)
    s.sign('DEGREES', .175, 'cream', .42, .86, 1.81, n=.40); s.sign('UP IN THIS', .145, 'ice', .42, .60, 2.23, n=.44)
    s.flap('COOL', .345, 'ice', 0, -.80, .83, 2.80, z=.10)
    for k, ch in enumerate('#$@!'): s.flap(ch, .36, 'red', -.46 + .31 * k - .02 * (k > 1), -.80, 2.93 + .03 * k, z=.10, f=4.4)
    cr = 60 + 25 * wob if t > 1.3 else 200 * t; hop = abs(math.sin(t * 4.1))
    G = sp.at(-.90, -.28); s.add(K('crank', Z.crank), D @ T(-.80, .70, .09) @ R('z', 40 - wh * .5)); figure(o, G, 'jacket', 'cool', None, 18 + 6 * wob, 118 + 28 * math.sin(math.radians(wh * .5)), 'open', 'fist', 4 * wob, .80)
    s.add(K('penguin', C.penguin), sp.at(.92, -.30) @ T(0, .04 * hop, 0) @ R('z', 9 * wob) @ S(.98)); s.add(K('penguin', C.penguin), sp.at(1.28 - .12 * math.sin(t * 2.2), .30) @ R('z', -7 * wob) @ S(.72))
    for k in range(7): q = t * .55 + k * .143; q -= math.floor(q); s.add(K('flake%d' % (k % 2), lambda: _flake(k % 2), margin=.008), sp.at(-1.3 + 2.6 * ((k * .618) % 1), .62 - .1 * k) @ T(.12 * math.sin(t * 2 + k), 2.75 - 2.2 * q, 0) @ R('z', 90 * t + 50 * k) @ R('y', 60 * t))
    return s


def _flake(k):
    p = P.Pen((-.12, -.12, .12, .12), 380)
    for i in range(6): p.push(0, 0, 60 * i); p.poly([(0, 0), (0, .10)], False).line('#eafaff', .016); p.poly([(-.03, .085), (0, .055), (.03, .085)], False).line('#eafaff', .012); p.pop()
    return p


FISH = [('#8c2a5a', '#f2788a'), ('#1b6b70', '#4fc0b8'), ('#a8560e', '#f7a42c'), ('#2a4a9c', '#6f9cf0'), ('#4a7a1c', '#a8d85a'), ('#7a2a9c', '#c88af0')]


def B(t):
    s = Set(t, TURN[0], TURN[1]); sp = s.sp; o = s.out
    s.wall(1.25, halves('b_sky', Z.b_sky)); s.wall(.55, halves('b_school', Z.b_school, th=.036, margin=.012)); s.wall(-.05, halves('b_fence', Z.b_fence)); D = sp.at(0, .55, 'R')
    s.sign('EDUCATION', .245, 'gold', .55, 1.32, 3.38, n=.20, axis='x', a=95.)
    s.add(K('bell', Z.bell), D @ T(0, 2.13, .0) @ R('z', 34 * math.sin((t - 3.3) * 13) * math.exp(-max(0, t - 3.7) * .5)))
    for q in (-1, 1): s.add(K('b_door', Z.b_door), D @ T(q * .262, .02, .02) @ S(1.) @ (np.diag([-q, 1, 1, 1.]) @ R('y', -(104 * spring(t, 3.86, 1.8, .3)))))
    s.flap("YOU'RE IN", .16, 'cream', 0, -.50, 3.89, 4.56, z=.84); s.corners('B'); s.tab(4.45, 5.6)
    for k, ch in enumerate('SCHOOL'):                                    # they swim in from the right, one behind the other, and off to the left
        x = 2.6 - 2.95 * io(t, 3.58 + .02 * k, 4.18 + .02 * k) - 2.6 * ease(t, 4.66 + .015 * k, 5.1 + .02 * k) + .285 * k - .28
        if abs(x) > 1.72: continue
        z = .50 + .06 * math.sin(t * 7 - k * .9); M = sp.at(0, -.58, 'R') @ T(x, z, .03 * (k % 2)) @ R('y', 14 * math.sin(t * 11 - k * .8)) @ R('z', 6 * math.cos(t * 7 - k * .9)); s.add(K('fish' + str(k), lambda: C.fish(ch, FISH[k])), M @ S(.53)); s.add(K('wire', lambda: _wire()), sp.at(0, -.58, 'R') @ T(x, 0, -.04) @ np.diag([1, z, 1, 1.]))
    s.flap('CHECK THE', .142, 'cream', -.24, -.80, 4.63, 5.40, z=1.08); tk = spring(t, 4.58, 3.6, .2) * (1 - ease(t, 5.40, 5.5))
    if tk > .02: s.add(K('tick', Z.tick, th=.05), s.up(.60, -.84, 1.10, 1.) @ S(max(tk, .02) * .74) @ R('z', 12 * math.sin(t * 9)))
    bx = -3.2 + 3.24 * io(t, 4.45, 4.98) + .10 * math.sin((t - 4.98) * 9) * math.exp(-max(0, t - 4.98) * 5) * (t > 4.98); hop = .035 * abs(math.sin(t * 15)) * (1 if t < 5.0 else .5)
    if t > 4.45 and s.close + .04 > t:
        BB = s.up(0, -1.02, 0, 1. - ease(t, s.close - .12, s.close + .04)) @ T(bx, 0, 0) @ S(.80)
        if True:
            M = BB @ T(0, hop, 0) @ R('z', 1.6 * math.sin(t * 15)); s.add(K('bus', C.bus, th=.05), M, trans=.3)
            for k in range(5): s.add(K('head-%s' % ('smug-mortar' if k == 4 else 'kid%d' % (k % 3)), lambda: C.dylan_head('smug', 'mortar') if k == 4 else _kid(k % 3)), M @ T(-.88 + .345 * k, .60 if k < 4 else .565, -.09) @ R('z', 8 * math.sin(t * 9 + k * 2)) @ S(.36 if k < 4 else .40), emis=.55)
            for x in (-.70, .62): s.add(K('tyre', C.tyre, th=.06), BB @ T(x, .165, .05) @ R('z', -math.degrees((bx + x) / .13)))
            ar = spring(t, 5.36, 2.6, .22)
            if ar > .02: put(o, W_("YOU KNOW I'M", .150, 'cream'), BB @ T(.14, 1.15, .06) @ R('x', -92 * (1 - ar)), trans=.25)
            aw = spring(t, 5.67, 3.4, .20)
            s.add(K('arrow', Z.arrow, th=.05), BB @ T(-.62, .42, .12) @ R('y', -88 * (1 - aw)) @ S(1.06)) if t > 5.6 else None
    return s


def _wire(): p = P.Pen((-.02, 0, .02, 1), 200); p.rect(-.008, 0, .016, 1).fill('#c9a24a', foil=1.); return p


def _kid(k):
    p = P.Pen((-.40, -.02, .40, .95), 420); sk, sd = (('#8a5230', '#6e3c20'), ('#f6cfa6', '#e5a67a'), ('#c88a5a', '#a86a3c'))[k]; hc = ('#1c1418', '#c8641a', '#2a1a14')[k]
    p.ell(0, .50, .36, .38).both([hc, mix_(hc)], w=.02); p.ell(0, .38, .27, .32).both([sd, sk], w=.018); [p.ell(q * .11, .42, .05, .06).both('#fff', w=.012) for q in (-1, 1)]; [p.ell(q * .11 + .012, .42, .024).fill('#140a08') for q in (-1, 1)]; p.ell(0, .22, .08, .06).both('#7a1a1c', w=.012); return p


def mix_(c): return P.mix(c, '#ffffff', .18)


def Cc(t):
    s = Set(t, TURN[1], TURN[2]); sp = s.sp; o = s.out; s.corners('C'); s.tab(6.5); s.wall(1.15, halves('c_wall', Z.c_wall)); D = sp.at(0, 1.15, 'R')
    s.sign("AIN'T NO", .20, 'cream', 1.15, 1.68, 6.30, x=-.12, n=.08); s.sign('TIME', .34, 'gold', 1.15, 1.30, 6.57, x=.12, n=.14); s.sign('TO TEACH A', .16, 'cream', 1.15, 1.05, 6.81, x=.14, n=.08)
    s.sign('LESSON', .30, 'red', 1.15, .66, 7.31, x=.18, n=.22, axis='x', a=95.)
    pop = spring(t, 6.55, 2.1, .26); cz = .05 + .85 * pop; nod = 10 * math.sin(t * 8) * pop                        # the clock leaves the wall on a paper spring
    for k in range(9): f = (k + .5) / 9; s.add(K('concertina', Z.concertina), D @ T((.62 * pop * f * f), 2.32 - .04 * math.sin(f * 3.1) * pop, cz * f) @ R('x', 38 * (-1) ** k * (1 - .4 * pop)) @ S(1.3), tint=(1, 1, 1))
    CM = D @ T(.62 * pop, 2.30 + .02 * pop, cz + .05) @ R('z', nod) @ R('y', -10 * pop); s.add(K('clock', Z.clock, th=.06), CM)
    f1, f2 = -(t - 6) * 900 if t < 7.3 else -1170 - 60 * math.sin(t * 9) * math.exp(-(t - 7.3)), -(t - 6) * 160; s.add(K('h1', lambda: Z.hand(.33, .014)), CM @ T(0, 0, .055) @ R('z', f1)); s.add(K('h2', lambda: Z.hand(.22, .02)), CM @ T(0, 0, .075) @ R('z', f2))
    tap = 12 * math.sin(t * 14) if t < 7.6 else 0; G = sp.at(-1.08, .28); up = ease(t, 7.55, 7.8); figure(o, G, 'jacket', 'smug' if t < 7.6 else 'sweat', 'mortar', 25 + 90 * up, 112 + tap + 10 * up, 'open', 'fist', 5 * math.sin(t * 6), .92)
    s.add(K('stick', Z.stick), G @ S(.92) @ T(.225, .885, .06) @ R('z', 112 + tap + 10 * up) @ T(0, -.50, .03) @ R('z', 18), noshadow=True)
    for k, (x, on) in enumerate(((-.48, 7.67), (.10, 7.87), (.68, 8.07))):                        # desks: a box each, and a lid
        dn = 1 - ease(t, s.close + .02, s.close + .20); y = -.62 - .10 * (k == 1); lift = spring(t, on - .11, 3.8, .24) * dn; sid = s.side; F = s.up(x, y - .20, 0, dn * ease(s.open, .7, 1.), sid) @ S(.76)
        s.add(K('desk_front', Z.desk_front), F); s.add(K('desk_top', Z.desk_top), F @ T(0, .42 * 1, -.01) @ R('x', -90)); LM = F @ T(0, .435, -.36) @ R('x', 90 * (1 - min(lift, 1.12))); s.add(K('desk_lid', Z.desk_lid, th=.045), LM); s.add(K('desk_top', Z.desk_top), LM @ T(0, .06, -.036) @ R('y', 180))
    return s


def Dd(t):
    s = Set(t, TURN[2], TURN[3]); sp = s.sp; o = s.out; s.wall(1.15, halves('d_wall', Z.d_wall)); s.wall(.05, halves('candles', Z.candles)); D = sp.at(0, 1.15, 'R')
    for k, (x, z, q) in enumerate(((0, 1.62, 1.75), (-1.12, 1.95, .95), (1.12, 1.95, .95), (-1.25, 1.18, 1.0), (1.25, 1.18, 1.0), (-.78, 2.32, .62), (.78, 2.32, .62), (-.80, .78, .7), (.80, .78, .7))):
        F = D @ T(x, z, .06) @ R('y', (-1) ** k * 105 * (1 - spring(t, 8.28 + .035 * k, 3., .2))) @ R('z', 5 * math.sin(t * 6 + k)) @ S(q); s.add(K('frame', Z.frame_), F); s.add(K('q0', C.queen_head), F @ T(0, -.21, .035) @ R('z', 7 * math.sin(t * 5 + k * 2)) @ S(.36)); s.add(K('crown', C.crown), F @ T(0, .17, .05) @ S(.30))
    s.corners('D'); s.tab(8.3); figure(o, sp.at(.02, -.40) @ s.slot(.5), 'jacket', 'sweat', None, 96 + 12 * math.sin(t * 17), 96 - 12 * math.sin(t * 17), 'open', 'open', 5 * math.sin(t * 13), .86)
    s.flap("THIS AIN'T", .175, 'cream', 0, -.86, 8.33, z=.50); s.flap('OBSESSION', .235, 'gold', 0, -1.02, 8.66, z=.10)
    return s


def E(t):
    s = Set(t, TURN[3], TURN[4]); sp = s.sp; o = s.out; s.wall(1.25, halves('e_window', Z.e_window), trans=1.1); s.wall(.75, halves('e_arch1', lambda: Z.e_arch(1.60, 2.35, 1.02, ('#5a5078', '#a99cc4')))); s.wall(.10, halves('e_arch2', lambda: Z.e_arch(1.66, 1.78, 1.20, ('#3c3460', '#8a7cb0'))))
    s.corners('E'); s.tab(9.9); G = sp.at(0.0, -.30, 'R') @ s.slot(.7); g = spring(t, 10.28, 2.6, .2) * (1 - ease(t, 10.56, 10.72)); hit = spring(t, 9.98, 4., .16)
    s.add(K('rays', Z.rays), G @ T(0, 1.50, -.12) @ S(.25 + .82 * g) @ R('z', 50 * t)); ph = 1 - ease(t, 9.9, 10.1)
    figure(o, G, 'robe', 'holy', 'mitre', 30 + 80 * g, 148 * ph + 110 * (1 - ph) + 5 * math.sin(t * 15), 'open', 'fist', -9 * ph + 4 * math.sin(t * 6), .90 - .03 * (hit * math.exp(-(t - 9.98) * 6) if t > 9.98 else 0))
    HP = G @ S(.90) @ T(.225, .885, .10) @ R('z', 148 * ph + 110 * (1 - ph) + 5 * math.sin(t * 15)) @ T(0, -.52, .03) @ R('z', -120); s.add(K('handset', C.handset), HP @ S(.95))
    a = (HP @ np.array([-.05, -.24, 0, 1.]))[:3]; b = (sp.at(.62, -.75) @ np.array([0, .12, 0, 1.]))[:3]                      # the cord: rings of card on a hanging line
    for k in range(15): u = (k + .5) / 15; q = a + (b - a) * u - np.array([0, 0, .35 * math.sin(math.pi * u)]); s.add(K('ring', _ring), mat((1, 0, 0), (0, 0, 1), (0, -1, 0), q) @ R('y', 50) @ R('z', 40 * k + t * 60))
    s.flap('CALL ME', .19, 'cream', -.02, -.98, 9.27, 9.86, z=.52); s.flap('FATHER', .31, 'gold', 0, -1.10, 9.60, 9.86, z=.10)
    dx = 1.9 - 1.75 * io(t, 9.25, 9.93) - 2.2 * ease(t, 10.05, 10.7); dz = 2.22 + .10 * math.sin(t * 9) + .25 * ease(t, 10.05, 10.6)
    if abs(dx) < 1.75:
        M = G @ T(dx, dz, .25) @ R('z', 8 * math.sin(t * 9)); s.add(K('dove', C.dove), M); [s.add(K('wing', C.wing), M @ T(.0, .05, q * .04) @ R('x', q * (15 + 55 * math.sin(t * 21)))) for q in (-1, 1)]
    if t > 9.88:
        f = cl((t - 9.88) / .12); M = G @ T(0, 2.10 - .52 * f * f, .22) @ S(.25 + .95 * f + .25 * (hit - 1) * (f >= 1)); s.add(K('splat', C.splat), M); put(o, W_('#$@!', .17, 'red'), M @ T(0, -.08, .03), trans=.2)
    s.flap("'S A", .20, 'cream', 0, -.98, 10.22, z=.52); s.flap('BLESSING', .275, 'gold', 0, -1.10, 10.34, z=.10)
    return s


def _ring(): p = P.Pen((-.05, -.05, .05, .05), 420); p.ell(0, 0, .034).line('#d23440', .015); return p


BOOK = .20                                                                 # the size of the book in his hands


def tiny(sp): return sp.page(0, 0, 'R') @ T(0, -1.32, .50) @ R('x', 22) @ S(BOOK)


HAND = (('Ks', -2), ('9d', -1), ('Qh', 1), ('7c', 2), ('Jj', 0))


def F(t):
    s = Set(t, TURN[4], None); sp = s.sp; o = s.out; s.wall(1.25, halves('f_castle', Z.f_castle)); s.wall(.85, halves('f_curtain', Z.f_curtain)); s.wall(-.10, halves('f_columns', Z.f_columns))
    top, up = sp.box(.8, .26, 0)                                          # the dais: a parallelogram across the gutter
    for q, u in ((1, sp.uR), (-1, sp.uL)):
        X = np.asarray(u) * q; n = np.cross(X, [0, 1, 0]); s.add(K('dais_top%d' % q, lambda: Z.dais_top()), mat(X * q, (0, 1, 0), n * q, up + np.array([0, .10, 0]))); s.add(K('dais_side', Z.dais_side), mat((0, 1, 0), sp.b, np.cross([0, 1, 0], sp.b), np.asarray(u) * .80 + np.array([0, .10, 0])))
    s.add(K('dais_front', Z.dais_front), sp.at(0, .08, 'R')); TH = sp.at(0, .62, 'R') @ T(0, .24, 0); s.add(K('throne', Z.throne), TH)
    s.corners('F'); s.tab(12.5, 13.7); Q = sp.at(0, .40, 'R') @ s.slot(.7) @ T(0, .24, 0) @ S(.98); an = spring(t, 11.76, 1.9, .3) - spring(t, 13.95, 2., .3) + spring(t, 14.42, 2.4, .3); sway = 3 * math.sin(t * 6)
    s.add(K('qbody', C.queen_body), Q); HD = Q @ T(0, 1.13, .06) @ R('z', sway) @ R('y', 180 * an)
    s.add(K('q0', C.queen_head), HD @ T(0, 0, .02)); s.add(K('q1', lambda: C.queen_head(True)), HD @ R('y', 180) @ T(0, 0, .02))
    for q, a in ((-1, 34 + 14 * math.sin(t * 7)), (1, 34 + 60 * (spring(t, 11.76, 2.) - ease(t, 13.7, 14)) + 10 * math.sin(t * 8))): s.add(K('qarm', C.queen_arm), Q @ T(q * .17, .98, .09) @ R('z', q * a))
    fly = max(0., t - 11.0); cz = 1.13 + 1.10 + (3.1 * fly - 4.2 * fly * fly if fly < .72 else 0); on = fly < .72 or t > 14.02; land = 0 if t < 14.02 else (1 - spring(t, 14.02, 2.6, .2))
    if on: s.add(K('crown', C.crown), Q @ T(.30 * fly if t < 13 else 0, cz + .9 * land - .02, .10) @ R('z', (sway if fly <= 0 or t > 13 else 400 * fly)) @ S(1.15))
    s.flap("YOU AIN'T NO", .185, 'cream', 0, -.92, 10.86, 11.66, z=.62); s.flap('QUEEN', .40, 'gold', 0, -1.06, 11.16, 11.66, z=.10)
    fold = 1 - ease(t, 13.72, 13.88)
    s.flap("BUT YOU'RE", .18, 'cream', 0, -.90, 11.71, 12.56, z=.98); s.flap('REALLY', .27, 'red', 0, -.98, 11.99, 12.56, z=.60); s.flap('TRYING TO', .22, 'cream', 0, -1.06, 12.28, 12.56, z=.24)
    op = spring(t, 12.52, 1.7, .22) * fold
    if op > .02:
        PV = s.up(0, -.88, 0, 1.) @ T(0, -.25 - 1.3 * (1 - min(1, op)), 0)
        for i, (nm, k) in enumerate(HAND):
            kk = 0 if k == 0 else 1; pull = spring(t, 13.02, 2.2, .2) * (1 - kk); s.add(K('pc' + nm, lambda: Z.playcard(nm), margin=0), PV @ T(0, 0, .02 * k + (.16 if k == 0 else 0)) @ R('z', -19. * k * op + 2 * math.sin(t * 6 + k)) @ T(0, .48 + .16 * pull, 0) @ S(1.02 + .06 * pull))
            if k == 0: jm = PV @ T(0, .48 + .16 * pull, .22)
        hd = spring(t, 13.30, 2.0, .16); put_head = K('head-glad-jester', lambda: C.dylan_head('glad', 'jester')); s.add(put_head, jm @ T(0, .30 + .14 * hd, .04 + .42 * hd) @ R('z', 9 * math.sin(t * 9)) @ S(.62 + .10 * hd))
        for k in range(5):
            if hd > .05: s.add(K('concertina', Z.concertina), jm @ T(0, .66, .42 * hd * (k + .5) / 5) @ R('x', 40 * (-1) ** k) @ S(.8))
    s.flap('PLAY ME', .235, 'gold', 0, -1.20, 12.62, 13.02, z=.10); s.flap('AS THE', .15, 'cream', 0, -1.12, 13.10, 13.72, z=.40); s.flap('JESTER', .30, 'gold', 0, -1.22, 13.38, 13.72, z=.10)
    s.sign('TRYNA', .17, 'cream', -1.20, 1.72, 13.76, n=.0, axis='x', a=95.); s.sign('IMPRESS', .175, 'gold', -1.20, 1.44, 13.98, x=.06, n=.03, axis='x', a=95.)
    js = spring(t, 13.74, 2.2, .3)
    if js > .02:                                                          # the jester comes up through the floor with a book
        J = s.up(0, -.98, 0, 1.) @ T(0, -1.7 * (1 - js), 0); figure(o, J, 'jester', 'glad', 'jester', 54, 54, 'open', 'open', 7 * math.sin(t * 8), .72, 'jester2')
        for k in range(3): a = t * 7 + k * 2.09; s.add(K('ball%d' % k, lambda: Z.ball((C.RED, '#f2b41c', '#2b66c8')[k])), J @ T(.66 * math.cos(a), 1.18 + .26 * math.sin(a), -.14) @ R('z', 200 * t))
    return s


def tiny_items(t):
    """Spread A as he opens it, in the big book's space. At t = DUR it is A at 0."""
    op = io(t, 13.86, 14.36)
    if op <= .01: return []
    s = A(t - DUR); q = tiny(Spread())
    if op < 1:                                                            # it opens: the same fold, a smaller book
        Set_ = Set(t - DUR, None, None); s = _A_opening(t - DUR, op)
    return moved(pressed(s) + base(180 * op), q)


def _A_opening(t, op):
    old = Set.__init__
    def ini(self, t_, opened, closing): old(self, t_, None, None); self.sp = Spread(90 + 90 * op, 90 - 90 * op); self.open = op; self.close = 1e9; self.side = 'R'
    Set.__init__ = ini
    try: return A(t)
    finally: Set.__init__ = old


def pressed(s):
    """In a nearly shut spread the raised layers are pressed together, and what stands proud of its panel stops at the page: nothing comes through it."""
    f = ease(s.sp.th, 0, 62); m = np.cross(s.sp.b, [0, 1, 0]); q = np.eye(4); q[:3, :3] -= (1 - max(f, .02)) * np.outer(m, m); pl = [np.append(p[:3, 2], .02) for p in (s.sp.PL, s.sp.PR)]
    return [(c, q @ M, dict(o, clip=pl)) for c, M, o in s.out]


def moved(items, q):
    """The same things seen from another book: q takes this book's space to that one's."""
    qi = np.linalg.inv(q).T; out = []
    for c, M, o in items:
        if 'clip' in o: o = dict(o, clip=[qi @ p for p in o['clip']])
        out.append((c, q @ M, o))
    return out


def base(th=180., nl=3, nr=3):
    """Covers and the pages under the open spread; th: how open."""
    sp = Spread(90 + th / 2, 90 - th / 2); o = []
    for s, u in ((1, sp.uR), (-1, -sp.uL)):
        n = np.cross(u, [0, 1, 0]); k = nr if s > 0 else nl; h = .045 * k; M = mat(u * 1., (0, 1, 0), n, (0, 0, 0)); fx = np.diag([s, 1, 1, 1.])
        o.append((K('block%d' % k, Z.block, th=h, margin=0), M @ fx @ T(0, 0, -h / 2 - .012), dict(ply=9. * k)))
    if th > 179: o.append((K('cover', Z.cover, th=.05, margin=0), T(0, 0, -.045 * max(nl, nr) - .045), {}))
    return o


FL = dict(A=Z.a_floor, B=Z.b_floor, C=Z.c_floor, D=Z.d_floor, E=Z.e_floor, F=Z.f_floor)
def floors(k, sp): L, R_ = halves('fl' + k, lambda: Z.floor(FL[k]), margin=0, th=.012); return [(L, sp.PL @ T(0, 0, -.004), {}), (R_, sp.PR @ T(0, 0, -.004), {})]


SP = [('A', A), ('B', B), ('C', Cc), ('D', Dd), ('E', E), ('F', F)]


# ---------------------------------------------------------------- light
def L(p, d, c, r=1.2, size=.05, fov=140, **k): return dict(p=np.array(p, float), d=np.array(d, float), c=np.array(c, float), r=r, size=size, fov=fov, **k)


WARM, HOT = np.array([1., .62, .28]), np.array([1., .74, .42])
LAMPS = dict(A=[L((-.62, .10, .16), (.32, .55, .85), WARM * 6.0), L((.72, .98, .30), (-.25, -.1, 1.), np.array([.45, .75, 1.]) * 6.)],
             B=[L((-.55, .95, .30), (.2, -.25, .9), WARM * 7.), L((.55, .15, .16), (-.25, .55, .85), HOT * 5.)],
             C=[L((.75, .55, .16), (-.35, .6, .8), WARM * 6.), L((-.60, -.45, .10), (.2, .7, .75), HOT * 3.4)],
             D=[L((0, .55, .25), (0, .5, .85), np.array([1., .45, .30]) * 8.), L((.65, -.35, .10), (-.4, .6, .8), WARM * 4.)],
             E=[L((0, 2.1, 1.35), (0, -1., -.05), np.array([1., .84, .60]) * 5., r=1.6, fov=130), L((-.72, .35, .16), (.35, .2, .9), WARM * 6.)],
             F=[L((-.85, .50, .20), (.45, .15, .9), WARM * 7.), L((.80, 1.05, .25), (-.35, -.05, .95), HOT * 6.)])
KEY = L((-2.3, -4.6, 5.0), (2.3, 5.1, -4.4), np.array([.80, .90, 1.15]) * .95, r=9., size=.45, fov=44, near=1.5)


def light(l, k, M=None, u=1.):
    l = dict(l); l['c'] = l['c'] * k; l['u'] = u
    if M is not None: l['p'] = (M @ np.append(l['p'], 1.))[:3]; l['d'] = M[:3, :3] @ l['d']; l['r'] *= u; l['size'] *= u
    return l


# ---------------------------------------------------------------- camera: (t, eye, at)
CA = [(0, (.0, -4.05, 3.05), (0, .05, 1.02)), (.45, (1.0, -3.5, 1.15), (.0, -.2, 1.10)), (.95, (-.35, -3.7, .62), (0, -.2, 1.12)), (1.45, (-.72, -1.75, 1.02), (.10, .3, 1.62)), (2.0, (.1, -3.3, 1.65), (0, .1, 1.32)), (2.65, (1.0, -3.7, 1.0), (0, -.1, 1.22)), (3.24, (.1, -4.4, 1.6), (0, -.1, 1.12)),
      (3.64, (1.10, -2.75, .40), (.20, .2, 1.30)), (4.02, (-.1, -3.6, .70), (0, .0, 1.12)), (4.3, (-.35, -3.6, .85), (0, .0, 1.12)), (4.7, (-1.1, -3.75, .50), (-.05, -.6, .92)), (5.25, (-.1, -4.0, .55), (-.05, -.9, .85)), (5.85, (.95, -4.0, .90), (.05, -.8, .86)),
      (6.27, (.1, -4.6, 1.8), (0, 0, 1.2)), (6.66, (-.62, -2.15, .98), (-.03, .6, 1.66)), (7.25, (.70, -2.9, 1.25), (.10, .4, 1.36)), (7.8, (.35, -3.9, 1.15), (.05, -.1, .98)), (8.16, (-.2, -4.4, 1.6), (0, -.1, 1.05)),
      (8.58, (-1.05, -3.9, .60), (0, -.2, 1.10)), (9.06, (.65, -4.0, 1.05), (0, -.2, 1.08)), (9.46, (.95, -3.9, .70), (0, -.2, 1.15)), (9.75, (.35, -4.0, .75), (0, -.2, 1.15)), (10.06, (-.60, -2.45, .62), (0, -.3, 1.58)), (10.32, (-.45, -3.9, .75), (0, -.3, 1.20)), (10.6, (.45, -4.35, 1.05), (0, -.2, 1.18)),
      (11.05, (.95, -4.1, .85), (0, -.1, 1.22)), (11.5, (-.65, -4.2, .60), (0, -.1, 1.28)), (12.2, (.85, -4.1, 1.20), (0, -.4, 1.16)), (12.85, (-.85, -4.1, 1.05), (0, -.6, .98)), (13.45, (.55, -4.0, .90), (0, -.8, .95)), (13.95, (.1, -4.2, 1.35), (0, -.7, 1.08))]
KA = [(a, np.array((c[0], c[1] if 6.5 < a < 8.2 or a == 1.45 else min(c[1], -.5), c[2])) - (-.07, 0, .36)) for a, b, c in CA]; KE = [(a, np.array(c) + (np.array(b) - c) * 1.12 - (-.07, 0, .10)) for a, b, c in CA]; FOV = 50.


def camera(t):
    """Eye, target, up and scale in the space of whatever book is being filmed."""
    up = np.array([0, 0, 1.]); u = 1.; e, a = path(KE, t), path(KA, t)
    if t > 13.92:                                                         # into the small book: distances shrink by the same share each moment
        q = tiny(Spread()); e1, a1, u1 = (q @ np.append(path(KE, 0), 1))[:3], (q @ np.append(path(KA, 0), 1))[:3], q[:3, 2] / BOOK; w = (t - 13.92) / (DUR - 13.92); w = w * w * (1.9 - .9 * w)
        d0, d1 = np.linalg.norm(e - a), np.linalg.norm(e1 - a1); d = d0 * (d1 / d0) ** w; g = (d0 - d) / (d0 - d1); a = a + (a1 - a) * g; v0, v1 = (e - KA[-1][1]) / np.linalg.norm(e - KA[-1][1]), (e1 - a1) / d1; v = v0 + (v1 - v0) * w; e = a + v / np.linalg.norm(v) * d; up = up + (u1 - up) * w; u = BOOK ** w
    r = .8 * math.sin(t * 2.1 * 2 * math.pi / DUR * 3) * (1 - ease(t, 13.8, 14.4)) * ease(t, 0, .5); f = (a - e) / np.linalg.norm(a - e); c, s = math.cos(math.radians(r)), math.sin(math.radians(r)); up = up * c + np.cross(f, up) * s
    return e, a, up, u


def fairy(k, M=None):
    """Strings of small lights at the far end of the room, out of focus."""
    o = []
    for i in range(44):
        r = i % 4; x = -5.4 + 1.08 * (i // 4) + .5 * (r % 2); y = 5.2 + .7 * r; z = 1.3 + 1.25 * r + .34 * math.cos(x * 1.3 + r); c = ((1., .55, .2), (1., .72, .36), (1., .42, .3), (.55, .7, 1.))[(i * 7) % 4]; q = T(x, y, z) @ S(.062); o.append((bulb(), q if M is None else M @ q, dict(emis=7. * k, noshadow=True, trans=0., tint=c)))
    return o


def world(t):
    """Everything to draw at t: items, lamps, camera."""
    items, lamps = [], []; turned = sum(t >= b for a, b in TURN); e, a, up, u = camera(t); desk = ease(t, .55, 1.1)
    lamps.append(light(KEY, 1. if t > 1 else ease(t, .0, .8)))
    show = [i for i in range(6) if (i == 0 or t > TURN[i - 1][0] + .02) and (i == 5 or t < TURN[i][1] - .02)]
    for i in show:
        k, fn = SP[i]; s = fn(t); op = s.open
        items += floors(k, s.sp)
        if s.vis: items += pressed(s)
        g = op ** 1.5 * (1 + .05 * math.sin(t * 23 + i) * math.sin(t * 7.1))
        for l in LAMPS[k]:
            if g > .03: lamps.append(light(l, g)); items.append((bulb(), T(*l['p']) @ S(.030), dict(emis=5. * g, noshadow=True, trans=0.)))
    items += base()
    if t < .9:                                                           # the first second still has the big court around the small book
        q = np.linalg.inv(tiny(Spread())); dim = 1 - ease(t, .25, .9); big = F(DUR + t); lamps += [light(l, dim, q, 1 / BOOK) for l in [KEY] + LAMPS['F']]; gone = 1 - ease(t, .40, .87); items += [(c, M, dict(o, tint=(gone,) * 3)) for c, M, o in moved(pressed(big) + floors('F', big.sp) + base(), q)]
        items += [(bulb(), q @ T(*l['p']) @ S(.03), dict(emis=5. * dim, noshadow=True, trans=0.)) for l in LAMPS['F']]; items.append((K('table', Z.table, th=.05, margin=0), q @ T(0, 0, -.245), dict(tint=(2.2 * gone,) * 3, emis=.30))); items += fairy(1 if t < .3 else dim, q)
    if t >= .9: items.append((K('table', Z.table, th=.05, margin=0), T(0, 0, -.245), dict(tint=(2.2 * ease(t, .88, 1.5),) * 3, emis=.30))); items += fairy(ease(t, .9, 1.5))
    ti = tiny_items(t) if t > 13.86 else []
    if ti:
        q = tiny(Spread()); op = io(t, 13.86, 14.36); items += ti + [(c, q @ M, o) for c, M, o in floors('A', Spread(90 + 90 * op, 90 - 90 * op))]
        for l in LAMPS['A']: lamps.append(light(l, op ** 1.5, q, BOOK)); items.append((bulb(), q @ T(*l['p']) @ S(.03), dict(emis=5. * op, noshadow=True, trans=0.)))
    cam = dict(eye=e, at=a, up=up, fov=FOV, focus=float(np.linalg.norm(a - e)) * .93, ap=.034, unit=u, exp=.92, amb=(.050, .060, .105), up_amb=(.055, .036, .028))
    return items, lamps, cam
