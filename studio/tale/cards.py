"""`cards`: a silent film, black and white, crooked painted sets, a man in a nightcap. Nobody speaks. The title cards say what he does not do;
he reads them, takes the word NOT out of one, and the film cannot hold him: it slips, it burns (the only colour), he is gone. Then THE END.
He comes back and puts the word where he wants it, and the film begins again."""
import math, cv2, numpy as np
from . import kit as k
from .kit import Pen, W, H, clamp, ease, lerp, ramp, back, out

F, SMALL = 'GermaniaOne-Regular.ttf', 'lmroman10-italic.otf'
g = lambda v: (v, v, v)


def sleeper(p, t, look=(0, 0), walk=None, lid=0., brow=0., mouth=0., arms='candle', smile=0., cap=0.):
    """Feet at (0, 0), about 800 tall with the cap. arms: candle | pull | carry | shrug."""
    bob = 0 if walk is None else 14 * abs(math.sin(walk)); L = .05
    for s in (-1, 1):
        a = 0 if walk is None else 60 * math.sin(walk) * s; p.oval(s * 46 + a, -14 - (0 if walk is None else 22 * max(0, math.cos(walk) * s)), 48, 19).both(g(.78), g(L), 7)
    with p.at(0, -bob, 0 if walk is None else 2.5 * math.sin(walk)):
        gown = [(-70, -470), (-96, -300), (-150, -60), (-60, -40), (30, -52), (150, -44), (100, -300), (70, -470)]; p.soft(gown, k=.6).fill(g(.90), keep=True); p.line(g(L), 9)
        with p:
            p.soft(gown, k=.6).clip()
            for i in range(-6, 7): p.c.move_to(i * 9, -480); p.c.line_to(i * 27 + 6 * math.sin(t * 4 + i), -30)
            p.line(g(.42), 6); p.soft([(40, -480), (160, -300), (180, 0), (60, -30)]).fill(g(0), .32)
        def arm(pts):
            p.soft(pts, closed=False).line(g(L), 62); p.soft(pts, closed=False).line(g(.86), 46); p.oval(*pts[-1], 26).both(g(.92), g(L), 7)
        if arms == 'candle': arm([(-60, -440), (-120, -350), (-92, -250)])
        elif arms == 'shrug': arm([(-60, -440), (-150, -380), (-180, -480)])
        # head
        with p.at(8 * look[0], -560, 3 * look[0]):
            p.box(-24, 60, 48, 50).both(g(.8), g(L), 6); p.soft([(-82, -20), (-74, -84), (0, -108), (74, -84), (82, -20), (70, 46), (34, 92), (-34, 92), (-70, 46)]).both(g(.95), g(L), 8)
            for s in (-1, 1):
                p.oval(s * 86, 4, 15, 24).both(g(.9), g(L), 7); p.oval(s * 36, -8, 35, 32).fill(g(.30), .75); p.oval(s * 36, -8, 24, 25 * (1 - .92 * lid)).both(g(1), g(L), 5); p.oval(s * 36 + 11 * look[0], -8 + 11 * look[1], 10, 10 * (1 - .9 * lid)).fill(g(L))
                p.soft([(s * 62, -48 - 6 * brow), (s * 38, -60 - 12 * brow), (s * 12, -50 - 20 * brow)], closed=False).line(g(L), 12)
            p.soft([(-4, 0), (16, 32), (-6, 36)], closed=False).line(g(L), 7)
            for s in (-1, 1): p.soft([(0, 44), (s * 32, 40), (s * 78, 50 - 14 * smile), (s * 98, 26 - 16 * smile), (s * 86, 62 - 8 * smile), (s * 36, 62)]).fill(g(.12))
            if mouth > .05: p.oval(0, 72, 15, 4 + 13 * mouth).fill(g(L))
            sw = 26 * math.sin(t * 2.6) + (0 if walk is None else 30 * math.sin(walk)); p.soft([(-88, -62), (-60, -150), (20, -210 - 90 * cap), (104, -196 - 120 * cap), (150 + sw, -90 - 170 * cap), (118 + sw, -88 - 160 * cap), (88, -130 - 60 * cap), (84, -62), (0, -84)], k=.9).both(g(.55), g(L), 8)
            p.oval(136 + sw, -72 - 170 * cap, 27).both(g(.95), g(L), 7); p.soft([(-92, -56), (0, -88), (92, -56), (90, -32), (0, -60), (-90, -32)]).both(g(.95), g(L), 7)
        if arms == 'candle':
            arm([(60, -440), (140, -360), (166, -440)]); p.box(150, -540, 32, 84).both(g(1), g(L), 6); p.oval(166, -452, 48, 13).both(g(.6), g(L), 6); f = 6 * math.sin(t * 13) + 4 * math.sin(t * 21); p.soft([(148, -556), (166 + f, -626), (184, -556), (166, -540)]).fill(g(1))
        elif arms == 'pull': arm([(60, -440), (-60, -330), (-218, -170)]); arm([(-60, -440), (-140, -330), (-226, -230)])
        elif arms == 'shrug': arm([(60, -440), (150, -380), (180, -480)])


class Film:
    rate = 16

    def __init__(self, R, B, credit, seed):
        self.credit, self.B = credit, B; n = lambda t: B.next(t) if len(B.t) else t; c = [0]
        for d in (1.5, 1.9, 2.1, 1.7, 1.5): c.append(n(c[-1] + d))            # face, card, he turns, card, eyes, then the card he walks onto
        self.c = c; self.walkin = c[5] + 1.0; self.flip = n(self.walkin + 2.5); self.grab = n(self.flip + 1.5); self.hit = n(self.grab + 1.3); self.burn = n(self.hit + 1.7); self.gone = self.burn + 1.35; self.end = n(self.gone + .35); self.back = n(self.end + 1.0); self.put = n(self.back + 1.0); self.dur = n(self.put + 2.3)
        self.sfx = [('reel', 0, self.gone), ('clunk', c[1], .6), ('clunk', c[3], .6), ('clunk', c[5], .6), ('pop', self.flip, .7), ('squeak', self.grab + .2, 1), ('squeak', self.grab + .65, 1.2), ('pop', self.hit, 1.5), ('thud', self.hit, 1), ('burn', self.burn - .1, 1.5), ('whoosh', self.gone - .5, .8), ('clunk', self.end, .7), ('squeak', self.back + .2, .7), ('thud', self.put, .9), ('reel', self.put + .9, self.dur - self.put - .9)]
        self.hush = [(self.gone - .1, self.put, .12)]
        yy, xx = np.mgrid[0:H, 0:W].astype('f4'); self.vig = np.clip(1.12 - .62 * (((xx - 540) / 700) ** 2 + ((yy - 960) / 1150) ** 2), .15, 1.05); self.bn = k.noise(5, 150, octaves=4); self.xx, self.yy = xx, yy

    # ---- what is on the film -------------------------------------------------------------------------------------------
    def room(self, p):
        """A bedroom painted by somebody who had not slept."""
        p.ink(g(.34)); p.c.paint(); p.poly([(-50, -50), (420, -50), (330, 1400), (-50, 1520)]).fill(g(.22)); p.poly([(1130, -50), (900, -50), (960, 1420), (1130, 1500)]).fill(g(.25)); p.poly([(-50, 1500), (330, 1390), (960, 1410), (1130, 1490), (1130, 2000), (-50, 2000)]).fill(g(.52))
        for i in range(7): p.poly([(330 + i * 90, 1390), (350 + i * 90, 1390), (120 + i * 190, 2000), (40 + i * 190, 2000)]).fill(g(.4))
        p.poly([(560, 1400), (600, 640), (840, 560), (900, 1404)]).both(g(.12), g(.72), 14); p.oval(640, 1040, 17).fill(g(.85))                                      # a door
        p.poly([(110, 420), (330, 520), (300, 900), (90, 860)]).both(g(.88), g(.06), 16); p.c.move_to(215, 466); p.c.line_to(196, 884); p.c.move_to(100, 650); p.c.line_to(316, 706); p.line(g(.06), 12)      # a window, and its light on the floor
        p.poly([(200, 1560), (520, 1500), (760, 1760), (380, 1860)]).fill(g(.82), .7); p.poly([(330, -50), (420, -50), (640, 420), (600, 560)]).fill(g(.12), .8)

    def border(self, p, c):
        for i, (d, w) in enumerate(((70, 10), (96, 4))): p.box(d, 330, W - 2 * d, 1200, 0).line(g(c), w)
        for x, y, a in ((96, 356, 0), (W - 96, 356, 90), (W - 96, 1504, 180), (96, 1504, 270)):
            with p.at(x, y, a): [p.poly([(0, 0), (120 - i * 34, 0), (0, 120 - i * 34)]).line(g(c), 5) for i in range(3)]

    def words(self, p, rows, y, size, c=.95, skip=None, a=1.):
        """Card lettering; returns where the word `skip` stands (x, y, its width) and leaves it out."""
        spot = None
        for i, r in enumerate(rows):
            x = 540 - k.width(r, F, size) / 2; yy = y + i * size * 1.12
            for w in r.split(' '):
                n = k.width(w, F, size)
                if w == skip: spot = (x, yy, n)
                else: p.text(w, x, yy, size, F, g(c), 'l', a=a)
                x += n + k.width(' ', F, size)
        return spot

    def card(self, rows, t, skip=None, size=176, y=930):
        p = Pen(g(.045)); self.border(p, .8); s = self.words(p, rows, y - (len(rows) - 1) * size * .56 + size * .3, size, skip=skip); return p, s

    def content(self, t):
        c = self.c
        if t < c[1] or c[2] <= t < c[3]:
            first = t < c[1]; u = t if first else t - c[2]; turn = 0 if first else ease(ramp(u, .55, 1.15)); p = Pen()
            with p.at(540, 1000, 0, 1.0 + .02 * u): p.c.translate(-540, -1000); self.room(p)
            z = (2.0 + .06 * u) if first else 1.62 + .35 * turn; lk = (.95 * math.cos(t * 3.2), .1) if first else (lerp(-.9, 0, turn), 0)
            with p.at(540, 2180 if first else 1960 + 300 * turn, 0, z): sleeper(p, t, lk, brow=turn * .8, lid=1 if not first and 1.5 < u < 1.62 else 0)
            return p, .9
        if t < c[2]:                                     # he comes up from under the card to see who is talking
            u = t - c[1]; p = self.card(['HE DOES', 'NOT KNOW', 'WE ARE HERE.'], t, size=152, y=820)[0]; up = out(ramp(u, .45, .75)) * (1 - ease(ramp(u, 1.62, 1.86))); lk = (-.9, -.7) if u < .95 else (.9, -.7) if u < 1.25 else (0, 0)
            with p.at(560, 2560 - 520 * up, 0, 1.0): sleeper(p, t, lk, brow=.8 * (u > 1.25), arms='none')
            return p, .2
        if t < c[4]:                                     # the card says he is not looking. The card is
            u = t - c[3]; p = self.card(['HE IS NOT', 'LOOKING', 'AT YOU.'], t)[0]; op = out(ramp(u, .5, .66)); x = 540 - k.width('LOOKING', F, 176) / 2; lk = (-.9, -.3) if u < .85 else (.9, .3) if u < 1.12 else (0, 0); sh = 1 if 1.42 < u < 1.52 else 0
            for i, ch in enumerate('LOOKING'):
                w = k.width(ch, F, 176)
                if ch == 'O' and op > 0: X, Y = x + w / 2, 930 + 176 * .3 - 176 * .34 - 6; q = 1 + .10 * (u > 1.12); p.oval(X, Y, w * .46, 68 * q * op * (1 - .93 * sh)).both(g(1), g(.045), 12); sh or p.oval(X + 11 * lk[0], Y + 22 * lk[1], 17 * q, 23 * q * op).fill(g(.045))
                x += w
            return p, .2
        if t < c[5]:
            p = Pen(g(.2)); u = t - c[4]
            with p.at(540, 1000 + 2850, 0, 5.2 + .5 * u): sleeper(p, t, (0, 0), lid=1 if .62 < u < .76 else 0, brow=.4)
            return p, .8
        p = None; n = t >= self.flip; pulled = t >= self.hit
        if not n: p, _ = self.card(['HE CAN NOT', 'READ THIS.'], t, y=790)
        else:
            p, sp = self.card(['HE WILL', 'NOT', 'GET OUT.'], t, skip='NOT', size=200, y=840); x, y, wd = sp; pull = ramp(t, self.grab, self.hit); shake = 6 * math.sin(t * 47) * pull
            if not pulled:
                with p.at(x + wd / 2 + shake + 60 * pull ** 2, y, 5 * math.sin(t * 31) * pull, 1 + .34 * pull, 1 - .06 * pull): p.text('NOT', 0, 0, 200, F, g(.95))
        xm = lerp(1330, 780, ease(ramp(t, self.walkin - .4, self.walkin + .8))); Y = 1730; hop = ramp(t, self.grab - .55, self.grab - .1); top = 975; z = lerp(.80, .60, hop)      # he gets up on GET OUT to reach it
        w = t * 11 if t < self.walkin + .8 else None
        if t < self.grab:
            rd = t > self.walkin + .8 and not n; look = (-.8, -.9); sh = not n and t > self.flip - .95
            if sh: look = (0, 0)
            with p.at(lerp(xm, 850, ease(hop)), lerp(Y, top, ease(hop)) - 190 * math.sin(math.pi * hop), 0, z): sleeper(p, t, look, walk=w, mouth=(.5 + .5 * math.sin(t * 17)) if rd and not sh else 0, brow=1 if sh or n else .2, arms='shrug' if sh or 0 < hop < 1 else 'candle', smile=1 if sh else 0)
        elif not pulled:
            pl = ramp(t, self.grab, self.hit)
            with p.at(lerp(850, 905, pl), top, 15 * pl, .60): sleeper(p, t, (-.9, .1), brow=1, arms='pull', cap=.5 * pl, walk=t * 14 * pl)
        elif t < self.gone - .25:
            u = t - self.hit; x = lerp(905, 600, out(u / .4)) if u < .9 else lerp(600, 930, ease(ramp(u, .9, 2.3))); fall = lerp(top, Y, clamp(u / .34) ** 2)
            j = ease(ramp(t, self.gone - .95, self.gone - .3)); jy = -260 * math.sin(math.pi * .5 * j)
            with p.at(x, fall + jy, 16 * j, lerp(.6, .86, clamp(u / .34)) * (1 - .75 * j)): sleeper(p, t, (0 if u < .9 else .9, 0), brow=1, smile=1, walk=t * 15 if u > .9 else None, arms='none', cap=max(0, 1 - u * 2)); self.carry(p, t, 1.)
        return p, .25

    def carry(self, p, t, a):
        """The word, under his arm."""
        with p.at(-10, -300, -14 + 4 * math.sin(t * 9)): p.text('NOT', 0, 60, 190, F, g(.04), a=1); p.letters('NOT', 0, 60, 190, F); p.line(g(1), 9)
        p.soft([(-66, -440), (-150, -330), (-60, -262)], closed=False).line(g(.05), 62); p.soft([(-66, -440), (-150, -330), (-60, -262)], closed=False).line(g(.86), 46); p.oval(-60, -262, 26).both(g(.92), g(.05), 7)

    def last(self, t):
        """White light, black letters, and somebody with a word."""
        p = Pen(g(.96)); y = 800; size = 230; pt = ramp(t, self.put - .12, self.put); show = t >= self.end; dn = back(ramp(t, self.put, self.put + .3))
        if show:
            q = 1 + (.12 * (1 - ramp(t, self.end, self.end + .15))); 
            with p.at(540, y, 0, q): p.text('THE END', 0, 60 * 1 + 40 * dn, size, F, g(.05))
        if t >= self.back:
            if t < self.put: u = t - self.back; x = lerp(-260, 330, ease(ramp(u, 0, .8))); wy = lerp(0, 1, 0)
            else: u = t - self.put; x = lerp(330, 210, ease(ramp(u, 0, .3)))
            if t < self.put:
                with p.at(x, 1730, 0, .8): sleeper(p, t, (.8, -.6), walk=t * 13 if u < .8 else None, arms='none', smile=1); self.carry(p, t, 1)
            else:
                b = 1 + .22 * (1 - ramp(t, self.put, self.put + .18))
                with p.at(540, y - 190, -4, b): p.text('NOT', 0, 60, size * 1.12, F, g(.05))
                with p.at(x, 1730, 0, .8): sleeper(p, t, (0, 0) if u > .5 else (.6, -.9), arms='shrug' if u < 1.0 else 'none', smile=1, brow=1, lid=1 if 1.25 < u < 1.42 else 0, cap=max(0, 1 - 3 * u))
        return p

    # ---- the projector -------------------------------------------------------------------------------------------------
    def draw(self, t):
        t = min(t, self.dur - 1e-3); i = int(t * self.rate); r = np.random.RandomState(i); tail = t >= self.gone + .1
        if tail: a = self.last(t).raw()[..., 0].astype('f4') / 255; glow = 0
        else: p, glow = self.content(t); a = p.raw()[..., 0].astype('f4') / 255
        a = a * (self.vig if not tail else .75 + .25 * self.vig); a = cv2.GaussianBlur(a, (0, 0), 1.3); a = a + .20 * cv2.resize(cv2.GaussianBlur(cv2.resize(np.maximum(a - .6, 0), (W // 4, H // 4)), (0, 0), 12), (W, H))
        # the gate: a small sway, and after the word is out, the film slips off its teeth
        dx, dy = r.uniform(-2.5, 2.5, 2); s = 1.
        if self.hit <= t and not tail:
            u = t - self.hit; slip = (0 if u < .25 else 1500 * ease(ramp(u, .25, .75)) * 1.4 if u < .75 else 2100 + 26 * math.sin(u * 19)); s = lerp(1, .80, ease(ramp(u, 0, .5))); cell = 2100; strip = np.full((H, W), .03, 'f4'); fr = cv2.resize(a, (int(W * s), int(H * s)), interpolation=cv2.INTER_AREA); fh, fw = fr.shape; x0 = (W - fw) // 2; pitch = fh + 60; off = int((slip / cell * pitch) % pitch + (H - fh) / 2)
            for q in (-2, -1, 0, 1):
                y = off + q * pitch; y0, y1 = max(0, y), min(H, y + fh)
                if y1 > y0: strip[y0:y1, x0:x0 + fw] = fr[y0 - y:y1 - y]
            sp = Pen(); n = pitch / 8
            for q in range(-9, 18):
                for x in (x0 / 2 - 4, W - x0 / 2 + 4): sp.box(x - 27, off + q * n + n / 2 - 34, 54, 68, 15).fill(g(1))
            sa = sp.raw()[..., 3].astype('f4') / 255; a = strip * (1 - sa) + sa * .97
        a = cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
        a = a * (1 + .035 * math.sin(i * 1.7) + .02 * r.normal())
        gr = np.roll(k.noise(9, 2.2), (i * 137 % 911, i * 71 % 613), (0, 1)); a = a + .038 * gr
        d = Pen()                                          # scratches and hairs
        for _ in range(r.randint(1, 4)): x = r.uniform(0, W); d.c.move_to(x, 0); d.c.line_to(x + r.uniform(-14, 14), H); d.line(g(1), r.uniform(1, 2.4), r.uniform(.12, .4))
        for _ in range(r.randint(2, 7)): x, y = r.uniform(0, W), r.uniform(0, H); d.soft([(x, y), (x + r.uniform(-24, 24), y + r.uniform(-24, 24)), (x + r.uniform(-40, 40), y + r.uniform(-40, 40))], closed=False).line(g(0 if r.rand() < .5 else 1), r.uniform(2, 5), .7)
        c, al = d.layer(); a = a * (1 - al[..., 0]) + c[..., 0]; a = np.clip(a, 0, 1); a = .02 + .96 * a
        img = np.stack([a * .97, a * .995, a], -1)
        if t >= self.burn - .15 and not tail:              # the lamp goes through it
            u = ramp(t, self.burn - .15, self.gone); R0 = 1750 * u ** 1.7; dist = np.sqrt((self.xx - 900) ** 2 + (self.yy - 1130) ** 2) + 150 * self.bn + 22 * np.roll(k.noise(31, 26), i * 9, 0); e = dist - R0
            hot = np.exp(-np.maximum(e, 0) / 34.) * (e > -2); char = np.clip(1 - np.maximum(e, 0) / 210., 0, 1) ** 1.6; img = img * (1 - .92 * char[..., None])
            img = img + hot[..., None] * np.array([.10, .42, 1.0], 'f4'); w = np.clip(-e / 16., 0, 1)[..., None]; img = img * (1 - w) + np.array([.90, .96, .97], 'f4') * w
        q = Pen(); q.text(self.credit, 540, 1700 if not tail else 1800, 34, SMALL, g(.9) if not tail else g(.1), a=.8); lay = q.layer(); img = k.cast_shadow(img, lay, 0, 2, 10, .6) if not tail else img; img = k.over(img, lay)
        return (np.clip(img, 0, 1) * 255).astype(np.uint8)
