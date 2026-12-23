"""`theatre`: a toy theatre of cut card on sticks; blush, berry, sage, gold. The hero keeps asking for his line; the one with the book gives him lines that
are not in the play. When he looks up, the scenery folds away. Then we go down into the prompter's box, which is a theatre too."""
import math, cv2, numpy as np
from . import kit as k
from .kit import Pen, W, H, clamp, ease, lerp, ramp, back, out
from .relief import Set

F, SMALL, HAND = 'Fraunces.ttf', 'Fraunces-Italic.ttf', 'CoveredByYourGrace.ttf'
BLUSH, BERRY, SAGE, SAGE2, GOLD, CREAM, PLUM, SKIN, BOARD, ROSE = '#F0B8A5', '#8A2846', '#A4B58F', '#7F9676', '#DBA545', '#FAF0DC', '#33161F', '#F3CDB0', '#C9A77C', '#D66A6E'


class Film:
    rate = 12

    def __init__(self, R, B, credit, seed):
        self.R, self.B, self.credit = R, B, credit; L = self.L = R.lines; n = lambda t: B.next(t) if len(B.t) else t; c = lambda i, d=.12: L[i]['a'] - d
        self.up = R.said(5, 'looks') - .05; self.hit = n(L[5]['b'] + .1); self.box = c(7, .25); self.turns = [L[7]['b'] - 1.1, L[7]['b'] - .25, L[7]['b'] + .3, L[7]['b'] + .75, L[7]['b'] + 1.15]; self.line = c(8, .05); self.out = L[8]['b'] + .30; self.dur = self.out + 2.9
        self.shots = [(0, 'hero'), (c(1), 'eyes'), (c(2), 'hero'), (c(3), 'eyes'), (c(4), 'wide'), (c(5), 'eyes'), (self.up - .1, 'look'), (self.hit, 'fold'), (self.box, 'desk'), (self.out, 'last')]
        self.caps = R.caps(900, F, 84, 2); self.caps[0] = (0,) + self.caps[0][1:]
        self.sfx = [('page', .05, .5), ('page', c(1) + .1, .8), ('page', c(3) + .1, .8), ('squeak', c(4) + .1, .6), ('squeak', self.up, .7), ('thud', self.hit, 1)] + [('page', self.hit + .22 * i, 1.2) for i in range(5)] + [('clunk', self.hit + .22 * i + .16, .6) for i in range(5)] + [('whoosh', self.box - .3, .8)] + [('page', x, 1.3) for x in self.turns] + [('whoosh', self.out, .8), ('page', self.out + 1.5, .8)]
        self.hush = [(c(4, .1), self.hit, .30), (self.turns[1], self.dur, .28)]

    # ---- the workshop ----------------------------------------------------------------------------------------------------
    def card(self, S, d, c, drop=.42, dist=12, th=4):
        """A sheet of card: a cut edge that catches the light, a shadow on the sheet behind."""
        dist = max(2, dist * self.z ** .7)
        S.piece(d, c, 0, round_=th, drop=drop, dist=dist, shine=.25)

    def T(self, p): p.c.translate(540, 780); p.c.scale(self.z, self.z); p.c.translate(-self.fx, -self.fy)
    def sheet(self, S, d, c, **q):
        def g(p):
            with p: self.T(p); d(p); p.fill(c)
        self.card(S, g, c, **q)
    def rod(self, S, pts, c, w, **q):
        def g(p):
            with p: self.T(p); p.soft(pts, closed=False) if len(pts) > 2 else p.poly(pts, False); p.line(c, w)
        self.card(S, g, c, **q)
    def paint(self, S, d):
        p = Pen()
        with p: self.T(p); d(p)
        S.img = k.over(S.img, p.layer())

    # ---- the players -----------------------------------------------------------------------------------------------------
    def prince(self, S, x, y, t, m=0., look=(0, 0), tilt=0., arm=0., s=1., lid=0., scared=0.):
        """On a stick; feet at (x, y), about 560 tall. The jaw is a second piece with a brass pin."""
        r = math.radians(tilt); A = lambda a, b: (x + s * (a * math.cos(r) - b * math.sin(r)), y + s * (a * math.sin(r) + b * math.cos(r)))
        self.rod(S, [A(0, -200), A(0, 520)], '#B98A55', 17 * s)
        for q in (-1, 1): self.sheet(S, lambda p: p.soft([A(q * 16 - 30, -190), A(q * 16 + 30, -190), A(q * 42 + 22, -40), A(q * 46 + 56 * (q > 0) - 10, 0), A(q * 42 - 34 - 44 * (q < 0), 0), A(q * 42 - 22, -50)], k=.5), PLUM if q > 0 else '#4A2230')
        self.sheet(S, lambda p: p.poly([A(-60, -330), A(-150, -40), A(-60, -80), A(20, -60)]), ROSE)
        self.sheet(S, lambda p: p.soft([A(-78, -180), A(-88, -330), A(-50, -366), A(50, -366), A(88, -330), A(78, -180), A(0, -150)], k=.6), BERRY); self.paint(S, lambda p: [p.oval(*A(0, -210 - 40 * i), 7 * s).fill(GOLD) for i in range(4)] and None)
        for q in (-1, 1):
            up = arm if q > 0 else arm * .55; e = A(q * (128 + 40 * up), -250 - 130 * up); h_ = A(q * (150 + 88 * up), -170 - 300 * up); self.sheet(S, lambda p: p.oval(*A(q * 84, -326), 48 * s, 44 * s), ROSE, dist=8); self.rod(S, [A(q * 84, -318), e, h_], BERRY, 38 * s, dist=9); self.sheet(S, lambda p: p.oval(*h_, 23 * s), SKIN, dist=6)
        self.sheet(S, lambda p: p.poly([(A((86 if i % 2 else 62) * math.cos(i * math.pi / 10), -384 + (32 if i % 2 else 23) * math.sin(i * math.pi / 10))) for i in range(20)]), CREAM, dist=8)
        j = 26 * m; self.sheet(S, lambda p: p.soft([A(-52, -452 + j), A(52, -452 + j), A(46, -404 + j), A(0, -384 + j), A(-46, -404 + j)], k=.8), SKIN, dist=5); self.paint(S, lambda p: p.soft([A(-32, -452), A(32, -452), A(28, -444 + j), A(-28, -444 + j)]).fill('#5A1420')) if m > .1 else None
        self.sheet(S, lambda p: p.soft([A(-74, -470), A(-76, -540), A(-50, -592), A(50, -592), A(76, -540), A(74, -470), A(40, -442), A(-40, -442)], k=.8), SKIN, dist=8)
        self.sheet(S, lambda p: p.soft([A(-82, -468), A(-92, -560), A(-44, -612), A(44, -612), A(92, -560), A(82, -468), A(66, -544), A(0, -566), A(-66, -544)], k=.7), '#6A3A22', dist=6)
        self.sheet(S, lambda p: p.poly([A(-66, -586), A(-76, -668), A(-38, -632), A(0, -690), A(38, -632), A(76, -668), A(66, -586)]), GOLD, dist=8); self.paint(S, lambda p: [p.oval(*A(q * 38, -606), 7 * s).fill(ROSE) for q in (-1, 0, 1)] and None)
        def fc(p):
            for q in (-1, 1): X, Y = A(q * 32, -512); p.oval(X, Y, 17 * s, 19 * s * (1 - .9 * lid)).fill(CREAM); lid < .7 and p.oval(X + 8 * s * look[0], Y + 9 * s * look[1], 9 * s).fill(PLUM); p.poly([A(q * 32 - 20, -544 - 10 * scared * (q > 0) + 4 * q * (1 - scared)), A(q * 32 + 20, -544 - 10 * scared * (q < 0) - 4 * q * (1 - scared))], False); p.line('#6A3A22', 9 * s)
            p.oval(*A(-48, -482), 14 * s, 10 * s).fill(ROSE, .6); p.oval(*A(48, -482), 14 * s, 10 * s).fill(ROSE, .6); p.soft([A(0, -506), A(12, -482), A(-3, -478)], closed=False); p.line('#C98E6C', 6 * s)
        self.paint(S, fc); self.sheet(S, lambda p: p.soft([A(0, -466), A(28, -472), A(58, -462), A(74, -480), A(60, -448), A(26, -452), A(0, -456), A(-26, -452), A(-60, -448), A(-74, -480), A(-58, -462), A(-28, -472)], k=.8), '#6A3A22', dist=4)

    def princess(self, S, x, y, t, lid=0.):
        self.rod(S, [(x, y), (x + 4, y + 500)], '#B98A55', 14); self.sheet(S, lambda p: p.soft([(x - 40, y - 170), (x + 40, y - 170), (x + 110, y + 60), (x - 110, y + 60)], k=.5), GOLD); self.sheet(S, lambda p: p.poly([(x - 36, y - 250), (x + 40, y - 250), (x + 74, y - 420)]), ROSE); self.sheet(S, lambda p: p.oval(x, y - 216, 46, 52), SKIN, dist=6); self.sheet(S, lambda p: p.soft([(x - 50, y - 160), (x - 54, y - 240), (x, y - 276), (x + 54, y - 240), (x + 50, y - 160), (x + 36, y - 226), (x - 36, y - 226)], k=.7), '#B5532E', dist=5)
        self.paint(S, lambda p: [p.oval(x + q * 18, y - 212, 8, 8 * (1 - .9 * lid)).fill(PLUM) for q in (-1, 1)] and (p.poly([(x - 10, y - 186), (x + 10, y - 186)], False), p.line(BERRY, 5)) and None)

    def eyes(self, S, x, y, s, look, lid, t):
        """The box under the stage's edge: a hood, a dark, two eyes, a book."""
        self.sheet(S, lambda p: (p.oval(x, y, 150 * s, 118 * s, 0, 180, 360), p.box(x - 150 * s, y - 2, 300 * s, 70 * s)), GOLD, dist=14); self.sheet(S, lambda p: (p.oval(x, y + 6 * s, 122 * s, 92 * s, 0, 180, 360), p.box(x - 122 * s, y + 4 * s, 244 * s, 62 * s)), PLUM, drop=0, th=0)
        def e(p):
            for q in (-1, 1): p.oval(x + q * 34 * s, y - 14 * s, 25 * s, 27 * s * (1 - .92 * lid)).fill(CREAM); lid < .7 and p.oval(x + q * 34 * s + 11 * s * look[0], y - 14 * s + 12 * s * look[1], 12 * s).fill(PLUM)
        self.paint(S, e); fl = 5 * math.sin(t * 5); self.sheet(S, lambda p: p.poly([(x - 104 * s, y + 38 * s), (x, y + 54 * s), (x + 104 * s, y + 38 * s), (x + 96 * s, y + (92 + fl) * s), (x, y + 108 * s), (x - 96 * s, y + (92 - fl) * s)]), CREAM, dist=8); self.paint(S, lambda p: [(p.c.move_to(x + a * s, y + (56 + 12 * i) * s), p.c.line_to(x + b * s, y + (62 + 12 * i) * s), p.line('#9A7F6A', 4 * s)) for i in range(3) for a, b in ((-84, -14), (14, 84))] and None)

    # ---- the house -------------------------------------------------------------------------------------------------------
    def house(self, S, t, dim=0.):
        """Curtains, arch, lip, footlights; all in front of whatever plays."""
        b = self.B.pulse(t)
        for q in (-1, 1):
            for i in range(4): x = 540 + q * (430 - 52 * i); w = 5 * math.sin(t * 1.3 + i); self.sheet(S, lambda p: p.soft([(x - 40, 180), (x + 40, 180), (x + 44 + w, 700), (x + q * 44 + 40, 1230), (x + q * 44 - 40, 1230), (x - 40 + w, 700)], k=.8), (BERRY, '#A03655')[i % 2], dist=12, th=9)
        for i in range(5): x = 168 + i * 186; self.sheet(S, lambda p: p.soft([(x - 104, 170), (x + 104, 170), (x + 92, 268), (x, 330 + 4 * math.sin(t * 1.7 + i)), (x - 92, 268)], k=.8), ('#A03655', BERRY)[i % 2], dist=12, th=9); self.rod(S, [(x - 86, 270), (x, 330), (x + 86, 270)], GOLD, 10, dist=4)
        def arch(p): p.box(-900, -900, 2880, 2130); p.c.new_sub_path(); p.c.move_to(76, 1230); p.c.line_to(76, 330); p.c.curve_to(76, 90, 1004, 90, 1004, 330); p.c.line_to(1004, 1230); p.c.close_path(); p.c.set_fill_rule(1)
        self.sheet(S, arch, '#E9A08F', dist=22, th=7); self.rod(S, [(76, 1230), (76, 330), (190, 176), (540, 128), (890, 176), (1004, 330), (1004, 1230)], GOLD, 24, dist=8)
        for i in range(9): a = math.pi * (i + .5) / 9; x, y = 540 - 500 * math.cos(a), 320 - 224 * math.sin(a); self.sheet(S, lambda p: p.poly([(x + (30 if j % 2 else 13) * math.cos(j * math.pi / 5 + t * .4), y + (30 if j % 2 else 13) * math.sin(j * math.pi / 5 + t * .4)) for j in range(10)]), CREAM, dist=6)
        for x in (-2, 1082): self.sheet(S, lambda p: p.soft([(x - 40, 1240), (x - 30, 460), (x + 30, 460), (x + 40, 1240)], k=.3), CREAM, dist=10); self.sheet(S, lambda p: p.box(x - 56, 420, 112, 54, 20), GOLD, dist=8)
        self.sheet(S, lambda p: p.box(-900, 1226, 2880, 1300), BERRY, dist=-10, th=8); self.sheet(S, lambda p: p.box(-900, 1214, 2880, 34, 10), GOLD, dist=8)
        for i in range(8): x = 96 + i * 127; (abs(x - 540) > 150) and self.sheet(S, lambda p: (p.oval(x, 1218, 34, 32, 0, 180, 360), p.c.close_path()), CREAM, dist=5)

    def sea(self, S, t, folds, still=0.):
        """The scenery, back to front. folds[i]: how far the i-th sheet has gone down flat; behind them all is bare board."""
        mv = 1 - still; tt = t; f = lambda i: max(.001, 1 - ease(folds[i])) if i < len(folds) else 1.
        self.sheet(S, lambda p: p.box(40, 60, 1000, 1200), BOARD, drop=0, th=0); self.paint(S, lambda p: (p.text('sky goes here', 540, 408, 84, HAND, '#7A5A3A'), p.text('(ask Linda)', 540, 480, 66, HAND, '#7A5A3A')) and None)
        if f(0) > .02:
            self.sheet(S, lambda p: p.box(40, 60, 1000, 1180 * f(0)), BLUSH, dist=8); 
            if f(0) > .9: self.sheet(S, lambda p: p.oval(330, 420 + 10 * math.sin(tt * 1.1) * mv, 78), CREAM, dist=16); self.rod(S, [(330, 100), (330, 344 + 10 * math.sin(tt * 1.1) * mv)], PLUM, 4, dist=4); [self.sheet(S, lambda p: (p.oval(x + 26 * math.sin(tt * .7 + x) * mv, y, 74, 34), p.oval(x + 60 + 26 * math.sin(tt * .7 + x) * mv, y - 16, 52, 34)), '#FBE3D3', dist=14) for x, y in ((560, 330), (800, 440))]
        self.sheet(S, lambda p: p.soft([(700, 1240), (720, 1240 - 420 * f(1)), (800, 1240 - 520 * f(1)), (1060, 1240 - 560 * f(1)), (1100, 1240)], k=.6), SAGE2, dist=18)
        if f(1) > .6: self.princess(S, 868, 1240 - 540 * f(1) + 20, t, 1 if t % 3.3 < .13 else 0)
        for i, (y, a, c) in enumerate(((960, 26, '#C6D0B4'), (1040, 30, SAGE), (1120, 34, SAGE2))):
            g = f(i + 2); o = 34 * math.sin(tt * 1.5 + i * 1.9) * mv; self.sheet(S, lambda p: p.soft([(x + o, 1250 - (1250 - y + a * math.cos(x * .046 + i)) * g) for x in range(-40, 1160, 34)] + [(1160, 1400), (-40, 1400)], k=.8), c, dist=16)

    def desk(self, S, t, m, look, page):
        """Under the stage: the one with the book."""
        self.sheet(S, lambda p: p.box(40, 60, 1000, 1200), '#5A3340', drop=0, th=0)
        for j in range(4):
            self.sheet(S, lambda p: p.box(60, 470 + 170 * j, 960, 18), '#8A5A4A', dist=9); r = np.random.RandomState(j); x = 90
            while x < 980: w, h = r.uniform(18, 44), r.uniform(80, 138); self.sheet(S, lambda p: p.box(x, 470 + 170 * j - h, w, h, 3), (ROSE, SAGE2, GOLD, BERRY, CREAM, SAGE)[r.randint(6)], dist=5, th=2); x += w + 5
        x, y = 540, 1010; br = 5 * math.sin(t * 2)
        self.sheet(S, lambda p: p.soft([(x - 250, 1240), (x - 210, y - 100), (x - 80, y - 180), (x + 80, y - 180), (x + 210, y - 100), (x + 250, 1240)], k=.7), SAGE2, dist=18); self.sheet(S, lambda p: p.poly([(x - 60, y - 190), (x, y - 110), (x + 60, y - 190)]), CREAM, dist=6)
        hy = y - 330 + br; j = 34 * m; self.sheet(S, lambda p: p.soft([(x - 74, hy + 60 + j), (x + 74, hy + 60 + j), (x + 60, hy + 140 + j), (x, hy + 164 + j), (x - 60, hy + 140 + j)], k=.8), SKIN, dist=6)
        if m > .1: self.paint(S, lambda p: p.soft([(x - 40, hy + 62), (x + 40, hy + 62), (x + 36, hy + 72 + j), (x - 36, hy + 72 + j)]).fill('#5A1420'))
        self.sheet(S, lambda p: p.soft([(x - 108, hy + 44), (x - 116, hy - 60), (x - 70, hy - 146), (x + 70, hy - 146), (x + 116, hy - 60), (x + 108, hy + 44), (x + 56, hy + 78), (x - 56, hy + 78)], k=.85), SKIN, dist=12)
        for q in (-1, 1): self.sheet(S, lambda p: p.soft([(x + q * 106, hy + 20), (x + q * 146, hy - 20), (x + q * 134, hy - 90), (x + q * 100, hy - 100)], k=.8), CREAM, dist=8)
        lid = 1 if t % 2.6 < .13 else 0
        def fc(p):
            for q in (-1, 1): p.oval(x + q * 50, hy - 20, 42).fill(CREAM); lid or p.oval(x + q * 50 + 18 * look[0], hy - 20 + 18 * look[1], 15).fill(PLUM); p.oval(x + q * 50, hy - 20, 42); p.line(GOLD, 9); p.poly([(x + q * 50 - 34, hy - 84 - 7 * q), (x + q * 50 + 34, hy - 84 + 7 * q)], False); p.line('#C9BBA5', 13)
            p.poly([(x - 10, hy - 20), (x + 10, hy - 20)], False); p.line(GOLD, 9); p.soft([(x, hy - 4), (x + 22, hy + 36), (x - 6, hy + 42)], closed=False); p.line('#C98E6C', 9)
        self.paint(S, fc)
        # the candle, the book
        cx = 838; f = 7 * math.sin(t * 13) + 4 * math.sin(t * 22); self.sheet(S, lambda p: p.box(cx - 26, 930, 52, 250, 8), CREAM, dist=9); self.sheet(S, lambda p: p.soft([(cx - 24, 906), (cx + f, 812), (cx + 24, 906), (cx, 930)], k=.8), GOLD, dist=3); self.sheet(S, lambda p: p.soft([(cx - 11, 908), (cx + f * .6, 860), (cx + 11, 908), (cx, 922)], k=.8), CREAM, drop=0)
        by = 1130; self.sheet(S, lambda p: p.poly([(x - 262, by - 60), (x, by - 20), (x + 262, by - 60), (x + 280, by + 92), (x, by + 130), (x - 280, by + 92)]), BERRY, dist=12); self.sheet(S, lambda p: p.poly([(x - 248, by - 70), (x, by - 32), (x + 248, by - 70), (x + 262, by + 72), (x, by + 112), (x - 262, by + 72)]), CREAM, dist=5)
        blank = t > self.turns[2]
        if not blank: self.paint(S, lambda p: [(p.c.move_to(x + a, by - 34 + 26 * i + (a + 124) * .1 * (1 if a < 0 else 0)), p.c.line_to(x + b_, by - 20 + 26 * i), p.line('#9A7F6A', 6)) for i in range(4) for a, b_ in ((-226, -26), (26, 200))] and None)
        for a in self.turns:                             # pages going over
            u = (t - a) / .34
            if 0 < u < 1: c = math.cos(math.pi * u); self.sheet(S, lambda p: p.poly([(x, by - 32), (x + 248 * c, by - 70 - 190 * math.sin(math.pi * u)), (x + 262 * c, by + 72 - 190 * math.sin(math.pi * u)), (x, by + 112)]), '#FFF8E8', dist=16)
        for q in (-1, 1): self.sheet(S, lambda p: p.oval(x + q * 258, by + 34, 40, 34), SKIN, dist=7)

    def draw(self, t):
        t = min(t, self.dur - 1e-3); a0, shot = [x for x in self.shots if t >= x[0]][-1]; u = t - a0; R, L = self.R, self.L; hm, pm = min(1, R.level(t, 'hero') * 1.15), min(1, R.level(t, 'prompter') * 1.1); b = self.B.pulse(t); bl = lambda o=0: 1 if (t + o + 1) % 2.8 < .13 else 0; wv = math.sin(t * 2.2)
        self.z, self.fx, self.fy = {'hero': (1.40 - .03 * min(u, 3), 540, 868), 'eyes': (2.15 + .05 * u, 540, 1236), 'wide': (1.0 + .04 * u, 540, 700), 'look': (lerp(1.40, 1.95, ease(ramp(u, 0, .7))), lerp(540, 510, ramp(u, 0, 1)), lerp(868, 560, ease(ramp(u, 0, .7)))), 'fold': (lerp(1.25, .80, ease(ramp(u, 0, 2.2))), 540, 740), 'desk': (lerp(1.7, 1.30, out(ramp(u, 0, .7))), 540, 830), 'last': (lerp(1.30, .92, ease(ramp(u, .1, 1.5))), 540, lerp(830, 800, ramp(u, .1, 1.5)))}[shot]
        S = Set(np.zeros((H, W, 3), 'f4') + np.array(k.rgb('#E9A08F')[::-1], 'f4')); under = shot in ('desk', 'last')
        if not under:
            folds = [clamp((t - self.hit - .22 * (4 - i)) / .24) for i in range(5)] if shot == 'fold' else [0] * 5; still = ramp(t, L[4]['a'], L[4]['a'] + .3); self.sea(S, t, folds, still)
            if t < self.up: lk = (.85, .1) if t < L[0]['b'] - .7 or L[2]['a'] < t < L[2]['a'] + 1.2 else (.1, .95); sc = 0; tl = 5 * wv - 4 * hm
            else: q = ease(ramp(t, self.up, self.up + .5)); lk = (.1, lerp(.9, -1., q)); sc = q; tl = -7 * q + 1.5 * wv
            if shot == 'wide': lk = (0, .9) if u < .5 else (0, 0); tl = 1.5 * wv; sc = .6
            self.prince(S, 490 + 18 * wv * (1 - still), 1180 - 10 * b * (1 - still), t, hm, lk, tl, arm=(.9 if t < L[0]['b'] - .7 else .25) if t < L[1]['a'] else (1. if L[2]['a'] < t < L[2]['a'] + 1.3 else .15) if t < self.up else 0, s=1.02, lid=bl(), scared=sc)
        else: self.desk(S, t, pm, (0, .75) if t < self.line - .1 else (0, 0) if t < self.out + 1.0 else (.0, .9), t)
        self.house(S, t); lk = (.5 * math.sin(t * 1.7), .8) if pm < .15 else (0, -.6)
        if under: op = ease(ramp(t, self.out + 1.45, self.out + 1.75)); self.eyes(S, 540, 1262, 1., (0, -.7), 1 - op * (0 if self.out + 2.25 < t < self.out + 2.37 else 1), t)
        else: self.eyes(S, 540, 1262, 1., lk, bl(1.3), t)
        img = S.img * k.paper(21, .030, .012); yy, xx = np.mgrid[0:H:8, 0:W:8].astype('f4'); foot = np.clip((yy - 200) / 1100, 0, 1) if not under else 1.; v = (1.10 - .62 * (((xx - 540) / 780) ** 2 + ((yy - 850) / 1180) ** 2)) * (.82 + .20 * foot)
        if under: X, Y = 540 + (838 - self.fx) * self.z, 780 + (870 - self.fy) * self.z; g = np.exp(-(((xx - X) / 620) ** 2 + ((yy - Y) / 700) ** 2)); v = .34 + .86 * g * (1 + .05 * math.sin(t * 13) + .04 * math.sin(t * 22)); 
        elif shot == 'fold' or shot == 'look': v = v * (1 - .22 * ramp(t, self.up, self.hit + 1.5))
        img = img * cv2.resize(np.clip(v, .10, 1.15).astype('f4'), (W, H))[..., None] * (np.array([.80, .93, 1.05], 'f4') if under else np.array([.97, 1., 1.02], 'f4'))
        p = Pen(); cap = next((c for c in self.caps if c[0] <= t < c[1]), None)
        if cap:
            f, col = (F, CREAM) if cap[2] == 'hero' else (SMALL, '#FFD79A')
            for i, r_ in enumerate(cap[3]): p.text(r_, 540, 1600 + i * 98 - (len(cap[3]) - 1) * 48, 90, f, col)
        p.text(self.credit, 540, 1762, 30, SMALL, CREAM, a=.8); lay = p.layer(); img = k.cast_shadow(img, lay, 0, 4, 18, .85, PLUM); img = k.over(img, lay); return (np.clip(img, 0, 1) * 255).astype(np.uint8)
