"""`safety`: the laminated card in the seat pocket. Charcoal line, one orange, grey, a pale green, and nothing else; people drawn in 1974 who have
been calm ever since. One of them uses an exit. The card has no outside, so it folds itself into the only thing it knows, and brings him back."""
import math, cv2, numpy as np
import cairocffi as cairo
from . import kit as k
from .kit import Pen, W, H, clamp, ease, lerp, ramp, back, out

INK, OR, GREY, PALE, GREEN, WHITE, SKIN, LEM = '#2A2D30', '#F0641E', '#C9CDCB', '#E6E8E4', '#9DBBA0', '#F8F8F4', '#F3D2B0', '#F6D66B'
F, SMALL = 'Inter-Bold.otf', 'Inter-Medium.otf'


def face(p, wake=1., look=(0, 0), hair=INK, mask=0., beard=0., lid=0., side=False, calm=0., t=0.):
    """A head about 100 wide, chin at 58. wake 0: the card's own people, no eyes. beard in head lengths."""
    if beard > 0:
        b = 40 + 330 * beard; p.soft([(-46, 6), (-54, 60), (-50, 60 + b * .5), (-16 + 7 * math.sin(t * 2), 60 + b), (16 + 7 * math.sin(t * 2), 60 + b), (50, 60 + b * .5), (54, 60), (46, 6)], k=.8).both(GREY, INK, 5)
        for i in range(-2, 3): p.c.move_to(i * 15, 66); p.c.line_to(i * 9, 40 + b * .85)
        p.line(INK, 3, .6)
    p.box(-15, 40, 30, 36).both(SKIN, INK, 5); p.soft([(-48, -10), (-40, -48), (0, -62), (40, -48), (48, -10), (40, 34), (16, 58), (-16, 58), (-40, 34)], k=.9).both(SKIN, INK, 5)
    p.soft([(-52, 8), (-58, -44), (-30, -80), (24, -82), (58, -46), (52, 8), (43, -4), (38, -34), (0, -46), (-36, -32), (-43, -4)], k=.8).fill(hair)
    for s in (-1, 1): p.box(s * 47 - 7, -10, 14, 36, 5).fill(hair)
    if wake > .05:
        for s in (-1, 1): p.oval(s * 19, -6, 12, 14 * wake * (1 - .92 * lid) + .5).both(WHITE, INK, 4); p.oval(s * 19 + 5 * look[0], -6 + 5 * look[1], 5.5, 6 * wake * (1 - .9 * lid)).fill(INK)
    else:
        for s in (-1, 1): p.c.move_to(s * 19 - 8, -6); p.c.line_to(s * 19 + 8, -6)
        p.line(INK, 5)
    if mask <= 0:
        p.c.move_to(-12, 30); p.c.curve_to(-6, 33, 6, 33, 12, 30); p.line(INK, 5)
    else: p.soft([(-28, 10), (0, 2), (28, 10), (22, 44), (0, 54), (-22, 44)]).both(LEM, INK, 5); p.oval(0, 30, 10).both(WHITE, INK, 4)


def sitter(p, t, coat=OR, belt=True, **kw):
    """Somebody in a seat, waist up, seen from the front; the seat behind. About 260 wide, lap at y = 300."""
    p.box(-122, -40, 244, 400, 46).both(GREEN, INK, 7); p.box(-86, -92, 172, 128, 34).both(PALE, INK, 6)
    p.soft([(-104, 330), (-98, 160), (-56, 86), (0, 74), (56, 86), (98, 160), (104, 330)], k=.7).both(coat, INK, 7); p.poly([(-26, 78), (0, 116), (26, 78)]).both(WHITE, INK, 5)
    for s in (-1, 1): p.soft([(s * 92, 170), (s * 96, 250), (s * 44, 290)], closed=False).line(INK, 48); p.soft([(s * 92, 170), (s * 96, 250), (s * 44, 290)], closed=False).line(coat, 34); p.oval(s * 40, 290, 17).both(SKIN, INK, 5)
    if belt: p.box(-104, 306, 208, 26).both(INK, INK, 3); p.box(-24, 298, 48, 42, 6).both(GREY, INK, 5)
    face(p, t=t, **kw)


def walker(p, t, walk=None, look=(0, 0), coat=OR, arm=0., beard=0., wake=1., lid=0.):
    """The man who asks, standing: feet at (0, 0), 560 tall."""
    bob = 0 if walk is None else 9 * abs(math.sin(walk))
    for s in (-1, 1):
        a = 0 if walk is None else 70 * math.sin(walk) * s; lift = 0 if walk is None else 24 * max(0, math.cos(walk) * s); p.poly([(s * 26 - 24, -230 - bob), (s * 26 + 24, -230 - bob), (s * 26 + a + 38, -12 - lift), (s * 26 + a - 38, -12 - lift)]).both(INK if s > 0 else '#44494D', INK, 5); p.box(s * 26 + a - 34, -16 - lift, 82, 20, 9).both(WHITE, INK, 5)
    with p.at(0, -bob):
        p.soft([(-66, -210), (-74, -360), (-44, -430), (44, -430), (74, -360), (66, -210)], k=.6).both(coat, INK, 7); p.poly([(-26, -434), (0, -398), (26, -434)]).both(WHITE, INK, 5)
        sw = 0 if walk is None else 44 * math.sin(walk)
        for s in (-1, 1):
            e = (s * 88 - sw * s, -240) if s < 0 else (lerp(88 + sw * -1, 170, arm), lerp(-240, -380, arm)); m = ((s * 66 + e[0]) / 2 + s * 14, (-400 + e[1]) / 2 + 10); p.soft([(s * 60, -400), m, e], closed=False).line(INK, 44); p.soft([(s * 60, -400), m, e], closed=False).line(coat, 31); p.oval(*e, 16).both(SKIN, INK, 5)
        with p.at(6 * look[0], -496, 2 * look[0]): face(p, wake, look, beard=beard, lid=lid, t=t)


def arrow(p, x, y, r, s, c=OR):
    with p.at(x, y, r, s): p.poly([(-90, -26), (10, -26), (10, -62), (100, 0), (10, 62), (10, 26), (-90, 26)]).both(c, INK, 7)


class Film:
    rate = 15

    def __init__(self, R, B, credit, seed):
        self.R, self.B, self.credit = R, B, credit; L = self.L = R.lines; n = lambda t: B.near(t) if len(B.t) else t
        self.wake = R.said(0, 'card', 1) + .05; self.c1 = L[1]['a'] - .15; self.c2 = L[2]['a'] - .15; self.c3 = L[3]['a'] - .2; self.hit = n(L[3]['b'] + .62); self.fold = n(self.hit + 1.55); self.fly = self.fold + 1.35; self.c4 = L[4]['a'] - .2; self.dur = L[5]['b'] + 1.8
        self.here = [R.said(2, 'here', i) - .06 for i in range(3)]; self.nob = R.said(2, 'nobody') - .1; self.years = R.said(5, 'nineteen') - .1
        self.caps = R.caps(960, F, 70, 2); self.caps = [(0 if i == 0 else a, b, w, [r.replace('nineteen seventy-four', '1974').replace(' nineteen', '').replace('nineteen ', '').replace('seventy-four', '1974') for r in rows]) for i, (a, b, w, rows) in enumerate(self.caps)]; self.caps[-1] = (self.caps[-1][0], self.dur) + self.caps[-1][2:]
        self.sfx = [('ding', .0, .8), ('pop', self.wake, 1), ('whoosh', R.said(1, 'masks') - .1, .5), ('pop', R.said(1, 'first') - .1, .7)] + [('beep', x, .7) for x in self.here] + [('clunk', self.hit, 1.6), ('whoosh', self.hit + .05, 1.4), ('page', self.fold, 1.5), ('page', self.fold + .45, 1.5), ('page', self.fold + .9, 1.4), ('whoosh', self.fly, 1.2), ('whoosh', self.fly + 1.0, .9), ('ding', self.c4 + .1, 1), ('page', self.years, .8)]

    # ---- the drawings --------------------------------------------------------------------------------------------------
    def panel(self, p, x, y, w, h, n):
        p.box(x, y, w, h, 34).both(WHITE, INK, 8); p.oval(x + 52, y + 52, 32).fill(INK); p.text(str(n), x + 52, y + 68, 44, F, WHITE)

    def whole(self, p, t, wk, empty=False):
        """The card: six drawings."""
        p.ink(PALE); p.c.paint(); p.box(0, 0, W, 210).fill(OR); p.text('SAFETY', 60, 158, 118, F, WHITE, 'l', -.03); p.text('ON BOARD', 1020, 100, 40, F, WHITE, 'r'); p.text('rev. 1974', 1020, 156, 40, SMALL, WHITE, 'r')
        lk = lambda i: (.9 * math.sin(t * 1.3 + i) * (0 if t > self.wake else 1), 0); bl = lambda i: 1 if (t * .9 + i * .37) % 2.3 < .1 and t > self.wake + .3 else 0
        for i in range(6):
            x, y = 40 + (i % 2) * 510, 228 + (i // 2) * 376; self.panel(p, x, y, 490, 360, i + 1)
            with p:
                p.box(x + 4, y + 4, 482, 352, 30).clip(); w2 = back(ramp(t, self.wake + .05 * i, self.wake + .05 * i + .2)) if wk else 0
                if i == 0: 
                    with p.at(x + 250, y + 150, 0, .98): sitter(p, t, wake=w2, lid=bl(0))
                elif i == 1:
                    for s in (0, 1):
                        with p.at(x + 150 + s * 200, y + 190, 0, .72): sitter(p, t, OR if s else GREY, wake=w2, lid=bl(1 + s), mask=1)
                        p.soft([(x + 150 + s * 200, y + 30), (x + 170 + s * 200, y + 120), (x + 150 + s * 200, y + 200)], closed=False).line(INK, 4)
                elif i == 2: self.plane(p, x + 245, y + 185, .37, t, 3)
                elif i == 3:
                    p.box(x + 285, y + 66, 150, 284, 26).both(PALE, INK, 7); p.oval(x + 360, y + 150, 26, 34).both(WHITE, INK, 5)
                    with p.at(x + 170, y + 350, 0, .55): walker(p, t, arm=1, wake=w2, look=(0, 0), lid=bl(3))
                elif i == 4:
                    with p.at(x + 250, y + 200, 0, .8): p.box(-122, -90, 244, 400, 46).both(GREEN, INK, 7); p.soft([(-104, 230), (-90, 40), (0, -20), (90, 40), (104, 230)]).both(GREY, INK, 7); p.oval(0, 6, 62, 58).fill(INK); [p.soft([(s * 96, 130), (s * 84, 10), (s * 24, -34)], closed=False).line(INK, 42) for s in (-1, 1)]; [p.soft([(s * 96, 130), (s * 84, 10), (s * 24, -34)], closed=False).line(GREY, 29) for s in (-1, 1)]; p.oval(-20, -40, 16).both(SKIN, INK, 5); p.oval(20, -40, 16).both(SKIN, INK, 5); w2 > .3 and [p.oval(s * 20, 8, 11, 12).both(WHITE, INK, 4) or p.oval(s * 20, 8, 5).fill(INK) for s in (-1, 1)]
                else:
                    p.poly([(x + 40, y + 390), (x + 330, y + 110), (x + 470, y + 180), (x + 250, y + 390)]).both(LEM, INK, 7)
                    with p.at(x + 230, y + 260, -40, .5): walker(p, t, arm=1, coat=GREY, wake=w2)

    def plane(self, p, x, y, s, t, shown, droop=0.):
        """From above, nose up."""
        with p.at(x, y, 0, s):
            p.poly([(0, -120), (520, 150), (520, 220), (0, 90), (-520, 220), (-520, 150)]).both(GREY, INK, 9); p.poly([(0, 330), (190, 430), (190, 470), (0, 420), (-190, 470), (-190, 430)]).both(GREY, INK, 9)
            p.soft([(-74, 380), (-84, 0), (-80, -300), (0, -450), (80, -300), (84, 0), (74, 380), (0, 480)], k=.8).both(WHITE, INK, 10)
            for j in range(9): [p.box(q * 42 - 13, -260 + j * 66, 26, 38, 7).both(GREEN, INK, 4) for q in (-1, 1)]
            for i, (yy, sd) in enumerate(((-290, 1), (20, -1), (330, 1))):
                a = shown if not isinstance(shown, list) else back(ramp(t, shown[i], shown[i] + .22)); a = min(1, a) if not isinstance(shown, list) else a
                if a > .02:
                    for q in ((-1, 1) if s < .5 else (sd,)): arrow(p, q * (205 + 14 * math.sin(t * 7)), yy + 50 * droop, (0 if q > 0 else 180) + (75 * droop if q > 0 else -75 * droop), a * (1.05 if s > .5 else .9))

    def seats(self, p, t, beard=0., gone=False, wk=1.):
        """Row fourteen."""
        for i, x in enumerate((-60, 250, 560, 870, 1180)):
            me = i == 2
            with p.at(x - 20 + 0, 760, 0, 1.12): sitter(p, t + i, OR if me else [GREY, LEM, OR, GREEN, GREY][i], wake=wk, look=(0, 0), lid=1 if (t * .8 + i * .43) % 2.6 < .11 else 0, beard=beard * (1 if me else [.7, 1.1, 1, .8, 1][i]))

    def sky(self, p, t, sp=1.):
        """Outside: still the card."""
        p.ink(OR); p.c.paint()
        for i in range(12):
            r = np.random.RandomState(i); x = 1300 - ((t * sp * (300 + 260 * r.rand()) + r.rand() * 1700) % 1700); y = 130 + 135 * i; s = r.uniform(.6, 1.3)
            with p.at(x, y, 0, s): p.soft([(-150, 40), (-160, 0), (-100, -30), (-60, -78), (20, -80), (60, -36), (130, -26), (150, 40)], k=.9).both(WHITE, INK, 7 / s)

    def folded(self, card, t):
        """The card (a cairo surface) folding up: corners in, then in half, then away."""
        u = t - self.fold; p = Pen(); self.sky(p, t, .25 + .75 * ramp(u, .6, 1.6)); s = lerp(1, .62, ease(ramp(u, 0, .5))); c = p.c
        a1 = ease(ramp(u, .1, .5)); a2 = ease(ramp(u, .5, .85)); a3 = ease(ramp(u, .85, 1.2)); fl = ramp(u, 1.3, 1.9)

        def img(clip, m=None):
            c.save()
            if m is not None: c.transform(cairo.Matrix(*m))
            p.poly(clip).clip(); c.set_source_surface(card, 0, 0); c.paint(); c.restore()

        def flap(clip, ax, ay, bx, by, a, col):
            """A piece turned about the line a-b by a (0..1 = 0..180 degrees)."""
            dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L; q = math.cos(math.pi * a); m = (ux * ux + q * uy * uy, ux * uy * (1 - q), ux * uy * (1 - q), uy * uy + q * ux * ux); e, f = ax - (m[0] * ax + m[2] * ay), ay - (m[1] * ax + m[3] * ay); mm = (m[0], m[1], m[2], m[3], e, f)
            if a < .5: img(clip, mm)
            else:
                c.save(); c.transform(cairo.Matrix(*mm)); p.poly(clip).fill(col, keep=True); p.line(INK, 9); c.restore()
        if u < 1.3:
            with p.at(540, 900 - 40 * a3, -7 * a1 + 25 * a3, s):
                with p.at(-540, -960):
                    k3 = 1 - .97 * a3; c.translate(540, 0); c.scale(k3 if a3 < 1 else .03, 1); c.translate(-540, 0)
                    body = [(540, 0), (W, 540), (W, H), (0, H), (0, 540)]; img(body); p.poly(body).line(INK, 9)
                    flap([(0, 0), (540, 0), (0, 540)], 540, 0, 0, 540, a1, WHITE); flap([(W, 0), (540, 0), (W, 540)], 540, 0, W, 540, a1, '#EDEEEA')
                    if a2 > 0: flap([(0, 540), (540, 0), (360, H), (0, H)], 540, 0, 330, H, a2 * .98, '#F1F2EE'); flap([(W, 540), (540, 0), (720, H), (W, H)], 540, 0, 750, H, a2 * .98, WHITE)
        if u >= 1.18: self.dart(p, t, u)
        return p

    def dart(self, p, t, u):
        a = out(ramp(u, 1.18, 1.6)); v = u - 1.3; x, y = 540 + 90 * math.sin(v * 1.9), 900 + 70 * math.sin(v * 2.7); z = lerp(.7, 1.12, a) * lerp(1, .12, ease(ramp(v, 1.35, 1.9))); x = lerp(x, 760, ease(ramp(v, 1.35, 1.9))); y = lerp(y, 560, ease(ramp(v, 1.35, 1.9)))
        with p.at(x, y, -8 + 9 * math.sin(v * 2.3), z):
            p.poly([(470, -90), (-420, 150), (-250, 235)]).both('#D9DCD8', INK, 9)
            with p.at(-60, 66, 6, .74): walker(p, t, arm=1, look=(.9, -.1))
            p.poly([(470, -90), (-440, 60), (-360, 270)]).both(WHITE, INK, 9); p.poly([(470, -90), (-250, 235), (-300, 330), (-330, 262)]).both(PALE, INK, 9)
            with p: p.poly([(470, -90), (-440, 60), (-360, 270)]).clip(); p.poly([(-460, 60), (-240, 20), (-170, 220), (-380, 290)]).fill(OR); [p.oval(-90 + i * 95, 90 - i * 24, 17 - i * 2.5).fill(INK) for i in range(4)]

    # ---- the story -----------------------------------------------------------------------------------------------------
    def draw(self, t):
        t = min(t, self.dur - 1e-3); p = Pen(PALE); b = self.B.pulse(t); L = self.L; glare = True
        if t < self.c1:
            o = ease(ramp(t, .35, 1.9)); z = lerp(3.0, 1., o) + .03 * b * (t > self.wake) + .05 * ramp(t, 1.9, self.c1)            # frame 0: one of them, close, and no eyes
            with p.at(540, lerp(690, 830, o), 0, z): p.c.translate(-lerp(290, 540, o), -lerp(385, 830, o)); self.whole(p, t, t >= self.wake)
        elif t < self.c2:
            m = self.R.said(1, 'masks'); on = self.R.said(1, 'yours') + .25; pan = self.R.said(1, 'person') - .1; al = self.R.said(1, 'also') - .15; q = ease(ramp(t, pan, pan + .5)); w = ease(ramp(t, al, al + .9)); z = lerp(1.95, .62, w)
            p.ink(WHITE); p.c.paint(); p.box(0, 0, W, 330).fill(PALE); 
            rows = 1 if w < .05 else 4
            for r in range(rows - 1, -1, -1):
                n = 1 if w < .05 else 5
                for i in range(-n, n + 2):
                    x = 540 + (i - q) * 330 * z + (r % 2) * 165 * z; y = 780 - r * 270 * z + (110 * w); dl = .05 * (abs(i) + r) if w > 0 else 0; dy = lerp(-900, 0, back(ramp(t, m + .05 * i, m + .05 * i + .35), 1.3)); put = 1 if t > (on if i == 0 else pan + .55 if i == 1 else al + .2 + dl) else 0
                    if not -300 < x < W + 300: continue
                    with p.at(x, y, 0, z):
                        sitter(p, t + i, OR, look=(0, .9 if t > m and not put else 0) if t < pan or i > 1 else ((.9 if i == 0 else -.9) * (1 - w), 0), lid=1 if (t * .8 + i * .43 + r * .2) % 2.6 < .11 else 0, mask=put, calm=1)
                        if t > m and not put: my = dy - 10 + 12 * math.sin(t * 3 + i); p.soft([(76, -700), (70, my - 100), (80, my)], closed=False).line(INK, 5); p.soft([(52, my), (80, my - 8), (108, my), (102, my + 34), (80, my + 44), (58, my + 34)]).both(LEM, INK, 5)
                        elif put: p.soft([(26, 34), (110, 0), (92, -250), (76, -700)], closed=False).line(INK, 5)
        elif t < self.c3:
            p.ink(WHITE); p.c.paint(); d = ease(ramp(t, self.nob, self.nob + .7)); y = 800 + 10 * math.sin(t * 1.6); self.plane(p, 540, y, 1.12 + .02 * b, t, self.here, d)
            for i in range(4): yy = 300 + ((t * 420 + i * 420) % 1700) - 200; p.box([60, 980, 150, 900][i], yy, 9, 150, 4).fill(GREY)
        elif t < self.fold:                              # one man did
            p.ink(WHITE); p.c.paint(); o = back(ramp(t, self.hit - .1, self.hit + .25), 1.1); sx = lerp(230, 470, ease(ramp(t, self.c3, self.hit - .35))); go = ramp(t, self.hit + .45, self.fold); lean = 0
            p.box(0, 1330, W, 700).both(GREEN, INK, 8); p.box(0, 0, W, 250).fill(PALE); [p.box(60 + i * 330, 80, 250, 120, 24).both(WHITE, INK, 6) for i in range(4)]
            for i in range(2): p.oval(120 + i * 180, 640, 58, 82).both(PALE, INK, 8)
            p.box(620, 420, 380, 912, 60).both(GREY, INK, 10)
            if o > .02:
                with p: p.box(640, 440, 340, 892, 48).clip(); q = Pen(None, W, H); self.sky(q, t, 1.4); p.c.set_source_surface(q.s, 0, 0); p.c.paint()
                p.box(640, 440, 340, 892, 48).line(INK, 8)
            wd = 340 * (1 - o)
            if wd > 6: p.box(640, 440, wd, 892, min(48, wd / 2)).both(WHITE, INK, 9); p.oval(640 + wd / 2, 620, 58 * wd / 340, 76).both(PALE, INK, 7); p.box(640 + wd * .72, 850, 30 * wd / 340 + 4, 130, 8).both(OR, INK, 6)
            arrow(p, 810, 350, 90, .8)
            sx = lerp(sx, 800, ease(ramp(go, 0, .5))); fy = 1330 + 60 * (1 - ramp(go, .3, .5)); fall = clamp((go - .55) / .45); z = lerp(1.5, .5, fall)
            if fall > 0:
                with p: p.box(640, 440, 340, 892, 48).clip(); 
                with p.at(800 + 40 * fall, fy - 250 - 330 * math.sin(fall * 1.7), 200 * fall, z):
                    with p.at(0, 280): walker(p, t, look=(0, .5), arm=1)
            else:
                with p.at(sx, fy, 0, z): walker(p, t, walk=t * 10 if (t < self.hit - .4 or 0 < go < .5) else None, look=(.9, 0) if t < self.hit - .3 or go > 0 else (0, 0) if t > self.hit + .2 else (.9, .2), arm=ramp(t, self.hit - .45, self.hit - .25) * (1 - ramp(go, 0, .1)))
        elif t < self.c4:
            c = Pen(); self.whole(c, t, True); p = self.folded(c.s, t); glare = t < self.fly
        else:
            u = t - self.c4; be = ease(ramp(t, self.years - .3, self.years + 1.0)); z = lerp(1.25, 1.0, ease(ramp(u, 0, 2.2))); end = ease(ramp(t, self.dur - .95, self.dur - .1))
            p.ink(WHITE); p.c.paint()
            with p.at(540, 760, 0, z):
                p.c.translate(-540, -760); p.box(-200, 130, 1500, 230).fill(PALE)
                for i in range(5):                        # the windows: the same cloud goes by
                    x = 40 + i * 250; 
                    with p: p.box(x - 74, 330, 148, 200, 66).clip(); p.ink(OR); p.c.paint(); xx = (x + 900 - t * 620) % 1250 - 200; p.soft([(xx - 90, 460), (xx - 60, 420), (xx, 400), (xx + 60, 420), (xx + 90, 460)]).both(WHITE, INK, 5)
                    p.box(x - 74, 330, 148, 200, 66).line(INK, 8)
                p.box(-200, 130, 1500, 116).both(GREY, INK, 7); on = u % 1.0 < .7 or u > .9; p.box(420, 150, 240, 80, 14).both(INK, INK, 4); p.text('FASTEN', 540, 184, 30, F, LEM if on else GREY); p.text('SEAT BELT', 540, 216, 30, F, LEM if on else GREY)
                self.seats(p, t, be)
            if t > self.years + .5:                        # what grows in fifty years
                g = ramp(t, self.years + .5, self.years + 1.2)
                for x, r, s in ((-10, 24, 1), (60, 6, .8), (1075, -18, 1.1), (1010, -4, .7)):
                    with p.at(x, 1340, r + 3 * math.sin(t * 2 + x), s * g + .001): p.soft([(0, 0), (-60, -150), (-40, -330), (0, -420), (40, -330), (60, -150)]).both(GREEN, INK, 7)
        img = p.bgr().astype('f4') / 255
        tp = Pen(); cap = next((c for c in self.caps if c[0] <= t < c[1]), None); fold = self.fold <= t < self.c4
        if not fold:                      # the printed strip under the drawings
            tp.box(0, 1360, W, 600).fill(INK); tp.box(0, 1360, W, 14).fill(OR)
        if cap:
            for i, s in enumerate(cap[3]): tp.text(s, 540, 1540 + i * 90 - (len(cap[3]) - 1) * 40, 76, F, WHITE, track=-.02)
        tp.text(self.credit, 540, 1716, 32, SMALL, WHITE if not fold else INK, a=.8); img = k.over(img, tp.layer())
        # laminate: a cold shine that goes over it now and then, a hair of dust
        if glare: x = (t * 520) % 2600 - 500; yy, xx = np.mgrid[0:H:4, 0:W:4].astype('f4'); q = np.abs(xx + yy * .35 - x - 200); m = np.clip(1 - q / 120, 0, 1) * .16 + np.clip(1 - np.abs(q - 190) / 26, 0, 1) * .12; img = img + cv2.resize(m, (W, H))[..., None] * (1 - img) * 1.5
        return (np.clip(img * k.paper(11, .010, .008), 0, 1) * 255).astype(np.uint8)
