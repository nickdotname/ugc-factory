"""`foxes`: a counting book for bedtime, 1970s flat colour (ochre, rust, olive, cream, soot). One long zoom out: what was the blanket, the hill
and the night turns out to be somebody. Ends on the dark it began in."""
import math, cv2, numpy as np
from . import kit as k
from .kit import Pen, W, H, clamp, ease, lerp, ramp, back, out

CREAM, OCHRE, RUST, DEEP, OLIVE, MOSS, SOOT, BROWN = '#F2E4C3', '#DE9F33', '#BC4B22', '#8A3317', '#7C8236', '#4C5524', '#241A17', '#4A2A19'
SERIF, NUM = 'Fraunces.ttf', 'BagelFatOne-Regular.ttf'
S1, S2, S3 = 5.2, 34.0, 205.0                       # how many times bigger the world gets: blanket, hill, night
CY = 800


def head(p, fur, inner, cream=CREAM, look=(0, 0), lid=0., mouth=0., ears=0., glow=None, nose=SOOT, brow=0.):
    """A fox's face from the front, about 200 wide, chin at y = 88."""
    for s in (-1, 1):
        with p.at(s * 58, -52, s * ears, 1): p.soft([(-s * 34, 20), (-s * 16, -34), (s * 16, -84), (s * 34, -30), (s * 40, 34)], k=.75).fill(fur); p.soft([(-s * 12, 8), (s * 4, -30), (s * 14, -52), (s * 22, -14), (s * 24, 18)], k=.75).fill(inner)
    p.soft([(-100, 8), (-86, -44), (-40, -72), (0, -74), (40, -72), (86, -44), (100, 8), (58, 46), (22, 82), (0, 90), (-22, 82), (-58, 46)], k=.9).fill(fur)
    for s in (-1, 1): p.soft([(s * 100, 8), (s * 74, 0), (s * 40, 14), (s * 14, 40), (0, 60), (0, 90), (s * 22, 82), (s * 58, 46)], k=.8).fill(cream)
    p.soft([(-15, 56), (0, 51), (15, 56), (7, 71), (0, 75), (-7, 71)]).fill(nose)
    if mouth > .05: p.oval(0, 83, 9 + 5 * mouth, 2 + 11 * mouth).fill(inner)
    for s in (-1, 1):
        x, y = s * 43, -8
        if lid > .93: p.c.new_path(); p.soft([(x - 18, y), (x, y + 9), (x + 18, y)], closed=False).line(SOOT if glow is None else glow, 6); continue
        with p:
            p.box(x - 30, y - 24 + 48 * lid, 60, 60).clip(); p.oval(x, y, 20, 21).clip(); p.ink(glow or '#FBF3DC'); p.c.paint(); p.oval(x + 7 * look[0], y + 7 * look[1], 12, 14).fill(SOOT)
            if glow is None: p.oval(x + 7 * look[0] + 4, y + 7 * look[1] - 5, 4).fill('#FBF3DC')
        if brow: p.soft([(x - 16, y - 32 - 6 * brow + s * 4), (x + 16, y - 32 - 6 * brow - s * 4)], closed=False).line(inner, 6)


def ticks(p, box, n, seed, c, w=5, size=22, a=.55, turn=-60):
    """Short dabs of a dry brush: fur, grass, wallpaper."""
    r = np.random.RandomState(seed); x0, y0, x1, y1 = box
    for x, y, d, z in zip(r.uniform(x0, x1, n), r.uniform(y0, y1, n), r.normal(turn, 16, n), r.uniform(.6, 1.3, n)): q = math.radians(d); p.c.move_to(x, y); p.c.line_to(x + math.cos(q) * size * z, y + math.sin(q) * size * z)
    p.line(c, w, a)


class Film:
    rate = 15

    def __init__(self, R, B, credit, seed):
        self.R, self.B, self.credit = R, B, credit; L = R.lines; self.L = L
        self.p2, self.p3 = L[1]['a'] - .22, L[2]['a'] - .22; self.p4 = L[3]['a'] - .2
        self.z1 = (L[4]['a'] - .15, R.said(4, 'blanket') + .1); self.z2 = (L[5]['a'] - .1, R.said(5, 'hill') + .15)
        self.hit = B.near(R.said(6, 'night') + .02) if len(B.t) else R.said(6, 'night'); self.z3 = (L[6]['a'] + .1, self.hit)
        self.g = (L[7]['a'] - .25, L[8]['a'] - .3); self.down = R.said(8, 'lay'); self.dur = L[8]['b'] + 1.75
        self.sfx = [('page', self.p2 - .1, 1), ('page', self.p3 - .1, 1), ('pop', L[3]['a'] + .9, .7), ('purr', self.z1[1] + .1, .7), ('thud', self.z2[1], .8), ('purr', self.z2[1] + .3, 1), ('thud', self.hit, 1), ('whoosh', self.down - .1, .8), ('purr', self.down + .9, 1.1)]
        self.hush = [(self.dur - .5, self.dur, .2)]
        self.caps = [(0, self.p2, L[0]['text']), (self.p2, self.p3, L[1]['text']), (self.p3, self.p4, L[2]['text'])] + [(L[i]['a'] - .1, L[i + 1]['a'] - .1 if i < 8 else self.dur, L[i]['text']) for i in range(3, 9)]
        self.stars = np.random.RandomState(4).uniform(-1, 1, (260, 3))

    # ---- the four worlds, each in its own size -------------------------------------------------------------------------
    def bed(self, p, t, n, night=0.):
        """One to three small foxes under the hem; the smallest is in the middle, and awake."""
        b = self.B.pulse(t); hb = '#9A6A24' if not night else '#3A2B20'
        p.box(-430, -250, 860, 600, 150).fill(hb); p.box(-380, -200, 760, 560, 110).fill(k.mix(hb, OCHRE if not night else SOOT, .35))
        p.box(-360, -60, 720, 260, 90).fill(CREAM if not night else '#8E8670')
        sleep = 1.; r, d = (RUST, DEEP) if not night else ('#7A3520', '#4A2015'); cr = CREAM if not night else '#A89C7C'
        br = 5 * math.sin(t * 2.4)
        if n >= 2:
            with p.at(-215 + (0 if n > 2 else 60), 8 + br - 10 * b, -9, 1.25): head(p, r, d, cr, lid=1 if t > self.p2 + .9 else 0, look=(.6, .3))
        if n >= 3:
            with p.at(220, 4 - br - 10 * b, 10, 1.3): head(p, r, d, cr, lid=1 if t > self.p3 + .9 else 0, look=(-.6, .3))
        x = 0 if n != 2 else 120; count = t >= self.p4 and t < self.z2[0]; look = (0, .1)
        if n == 1: look = (.9 * math.sin(t * 1.9), .1)
        if count: a = (t - self.p4) * 2.6; look = ((-1, .2), (1, .2), (0, 1), (0, 1), (0, -.2))[min(4, int(a))]
        if t >= self.g[0]: look = (0, -.9)
        blink = 1. if (t % 2.7) < .12 else 0.
        with p.at(x, (2 if n > 1 else -48) + 10 * math.sin(t * 2.1) - 16 * b, 0 if not count else 4 * math.sin(t * 5), 1.12 if n > 1 else 1.9): head(p, '#D0602C' if not night else '#8E4426', d, cr, look=look, lid=blink if t > .5 else 0, mouth=self.R.level(t) if self.g[0] <= t < self.g[1] else 0, brow=1 if count or t >= self.g[0] else 0, ears=8 * b)

    def blanket_tail(self, p, t):
        """The tail of the fourth fox, in its own size: its pale tip is the blanket."""
        w = 5 * math.sin(t * 1.6)
        p.soft([(-112, 22), (-60, 10), (0, 7), (60, 6), (110, 4), (210, -30 + w), (330, 10 + w), (430, 130), (470, 290), (420, 400), (330, 330), (300, 230), (220, 175), (120, 168), (0, 150), (-90, 120), (-128, 70)], k=.9)
        p.fill('#C98420', keep=True)
        with p:
            p.clip(); p.poly([(-140, -10)] + [(108 + (14 if i % 2 else -12), -10 + i * 16) for i in range(13)] + [(-140, 190)]).fill(CREAM)
            r = np.random.RandomState(8)
            for i in range(7):
                for j in range(9): x, y = -112 + i * 32 + (j % 2) * 16, 20 + j * 17; p.c.move_to(x - 4, y); p.c.line_to(x + 4, y + 5); p.c.move_to(x + 4, y); p.c.line_to(x - 4, y + 5)
            p.line(OLIVE, 1.7, .8); ticks(p, (130, -40, 470, 400), 120, 5, BROWN, 4, 26, .35, 30)

    def fox4(self, p, t):
        """The blanket. Curled round the bed, asleep, one eye."""
        br = 1 + .012 * math.sin(t * 1.6); o = ramp(t, self.z1[1] - .05, self.z1[1] + .3) * (1 - ramp(t, self.z2[0] + .6, self.z2[0] + 1))
        with p.at(0, 0, 0, br):
            p.soft([(-470, 330), (-440, 80), (-300, -170), (-40, -300), (240, -270), (440, -90), (520, 180), (480, 420), (300, 520), (0, 545), (-280, 520)], k=.95).fill(OCHRE)
            ticks(p, (-400, -230, 430, 380), 260, 3, '#A8691A', 4.5, 24, .55, -35)

    def fox4_front(self, p, t):
        o = ramp(t, self.z1[1] - .05, self.z1[1] + .3) * (1 - ramp(t, self.z2[0] + .6, self.z2[0] + 1))
        p.soft([(-420, 430), (-250, 360), (60, 380), (330, 420), (470, 400), (440, 520), (200, 580), (-150, 580), (-400, 540)]).fill('#C98420')
        with p.at(-250, 400 - 14 * o, -10 - 5 * o, 2.05): head(p, OCHRE, BROWN, lid=1 - .75 * o, look=(.8, -.8), ears=-6 + 10 * self.B.pulse(t))

    def hill(self, p, t):
        """The fifth, asleep under its fields."""
        br = 1 + .01 * math.sin(t * 1.2); o = ramp(t, self.z2[1] - .05, self.z2[1] + .35) * (1 - ramp(t, self.z3[1], self.z3[1] + .5))
        with p.at(0, 60, 0, 1, br):
            with p.at(0, -60):
                p.soft([(-760, 620), (-600, 380), (-400, 190), (-200, 90), (0, 64), (200, 92), (390, 190), (560, 330), (760, 620)], k=1).fill(OLIVE, keep=True)
                with p:
                    p.clip(); r = np.random.RandomState(2)
                    for i in range(7): y = 150 + i * 64; p.soft([(-760, y + 260), (-380, y + 40), (0, y - 20), (380, y + 50), (760, y + 270)], closed=False).line(MOSS, 16 if i % 2 else 5, .8)
                    ticks(p, (-600, 80, 600, 560), 330, 6, '#A7A94E', 4.5, 20, .7, -80)
                    p.soft([(-30, 60), (-60, 150), (20, 240), (-90, 360), (-60, 620), (60, 620), (20, 370), (90, 250), (0, 150), (0, 60)]).fill(OCHRE, .85)            # the road home: its chest
        for x, y, s in ((-330, 175, 1), (-280, 142, .8), (250, 118, .8), (-420, 235, 1.2), (190, 98, .55)):
            with p.at(x, y, 2 * math.sin(t * 1.5 + x), s): p.poly([(-22, 0), (0, -84), (22, 0)]).fill(MOSS); p.poly([(-17, -34), (0, -100), (17, -34)]).fill('#3A421B')
        p.soft([(-770, 650), (-640, 500), (-480, 470), (-330, 520), (-240, 640)]).fill(MOSS)                                      # its tail, a wood at the edge of the field
        p.soft([(-420, 495), (-330, 520), (-240, 640), (-420, 640)]).fill('#C9BE77')
        with p.at(330, 420 - 18 * o, 6 + 5 * o, 2.35): head(p, '#8D9340', '#3A421B', '#DDD08E', lid=1 - .7 * o, look=(-.7, -.9), ears=-4 + 8 * self.B.pulse(t))

    def night(self, p, t):
        """The sixth."""
        e = ramp(t, self.z3[1] - .5, self.z3[1] - .05); d = ease(ramp(t, self.down - .1, self.down + .9)); shut = ease(ramp(t, self.down + .75, self.down + 1.35))
        p.soft([(-560, 760), (-600, 300), (-470, -100), (-260, -330), (0, -380), (260, -330), (470, -100), (600, 300), (560, 760), (0, 860)]).fill(SOOT)
        if t > self.z3[1] - .75:
            with p: p.soft([(-560, 760), (-600, 300), (-470, -100), (-260, -330), (0, -380), (260, -330), (470, -100), (600, 300), (560, 760), (0, 860)]).clip(); self._stars(p, t, (-560, -350, 560, 800))
        return e, d, shut

    def _stars(self, p, t, b):
        for i, (x, y, z) in enumerate(self.stars):
            x, y = lerp(b[0], b[2], (x + 1) / 2), lerp(b[1], b[3], (y + 1) / 2); s = (1.1 + 1.3 * abs(z)) * (1 + .5 * math.sin(t * 3 + i)); p.oval(x, y, s).fill(CREAM if i % 4 else OCHRE, .9)

    def night_head(self, p, t, e, d, shut):
        y = lerp(-330, 215, d)
        with p.at(0, y, 0, lerp(3.5, 5.2, d)):
            head(p, '#2E2220', SOOT, '#3B2D28', lid=1 if shut > .93 else max(1 - e, shut), look=(0, 1 - 1.0 * d), glow=OCHRE if d < .5 else CREAM, ears=10 * self.B.pulse(t) * (1 - d), nose='#120C0B', brow=.0)

    # ---- the page ------------------------------------------------------------------------------------------------------
    def scene(self, t, n=3, night=0.):
        """The world from as far away as the story has come."""
        z = 0.
        for (a, b), s0, s1 in ((self.z1, 0, math.log(S1)), (self.z2, math.log(S1), math.log(S2)), (self.z3, math.log(S2), math.log(S3))):
            if t >= a: z = lerp(s0, s1, ease(ramp(t, a, b)))
        z += .05 * ramp(t, 0, self.z1[0]) if t < self.z1[0] else .05
        cy0 = lerp(20, 130, ramp(z, 0, 1.4)); zoom = math.exp(-z); p = Pen(CREAM)
        # where each world's middle sits in the next one: bed in the curl of 4, 4 on top of the hill, the hill at the night's feet
        y1, y2, y3 = 0, 6, 330
        u0, u1, u2, u3 = zoom, zoom * S1, zoom * S2, zoom * S3
        cam = cy0 * (1 if z < 1.7 else 1)                  # in the current world's pixels
        base = CY - lerp(cam, 0, 0)
        # screen position of the bed's own origin
        foc = lerp(30, 95 / S1 * S1, ramp(z, 0, math.log(S1)))
        ox, oy = W / 2, 800 - 60
        if z > math.log(S1): oy = lerp(740, 560, ease(ramp(z, math.log(S1), math.log(S2))))
        if z > math.log(S2): oy = lerp(560, 1010, ease(ramp(z, math.log(S2), math.log(S3))))
        if u3 < 40:
            with p.at(ox, oy - y3 * u3 * .4, 0, u3): e, d, shut = self.night(p, t)
        else: p.ink(SOOT); p.c.paint(); e = d = shut = 0
        if u3 >= 1.6 and z > .8:
            for i, (x, y, q) in enumerate(self.stars[:120]): p.oval(540 + 620 * x, 700 + 800 * y, 3 + 3 * abs(q)).fill(CREAM if i % 4 else OCHRE, .9 * (.6 + .4 * math.sin(t * 3 + i)))
        if u2 < 60 and z > .5:
            with p.at(ox, oy - 40 * u2, 0, u2): self.hill(p, t)
        if u1 < 30 and u1 > .012:
            with p.at(ox, oy, 0, u1): self.fox4(p, t)
        if u0 > .02:
            with p.at(ox, oy, 0, u0): self.bed(p, t, n, night)
        if u1 > .012:
            with p.at(ox, oy, 0, u1): self.blanket_tail(p, t); self.fox4_front(p, t)
        if u3 < 40 and t > self.z3[0]:
            with p.at(ox, oy - y3 * u3 * .4, 0, u3): self.night_head(p, t, e, d, shut)
        return p, z

    def numeral(self, p, s, t, t0, x, y, size, c):
        b = back(ramp(t, t0, t0 + .28), 2.6)
        with p.at(x, y, -6 * (1 - b) + 2 * math.sin(t * 2), max(.01, b) * (1 + .05 * self.B.pulse(t))): p.text(s, 0, size * .36, size, NUM, c)

    def draw(self, t):
        t = min(t, self.dur - 1e-3)
        if self.g[0] <= t < self.g[1]:                        # the smallest one, looking up at the dark
            p = Pen(SOOT)
            for i, (x, y, q) in enumerate(self.stars[:130]): p.oval(540 + 620 * x, 600 + 700 * y, 3 + 3 * abs(q)).fill(CREAM, .8 * (.6 + .4 * math.sin(t * 3 + i)))
            q = 1.35 + .05 * (t - self.g[0]); 
            with p.at(540, 1040, 0, q): self.bed(p, t, 3, 1.)
            with p.at(540, 1040, 0, q * S1): self.blanket_tail(p, t)
            full, dark = 1., 1.
            a = p.raw()[..., :3]; a[int(1040 + 30 * q):] = (a[int(1040 + 30 * q):] * np.array([.62, .60, .58])).astype(np.uint8)
        else:
            n = 1 if t < self.p2 else 2 if t < self.p3 else 3; p, z = self.scene(t, n); full = ease(ramp(t, self.z1[0], self.z1[0] + .9)); dark = ramp(t, self.z1[0] + .2, self.z1[0] + .8)
            if t < self.z1[0]:                                # its first pages: three wallpapers
                wall = ('#E3A83C', OLIVE, '#C9582B')[n - 1] if t < self.p4 else '#E3A83C'
                q = Pen(wall); r = np.random.RandomState(n)
                for i in range(9):
                    for j in range(12):
                        x, y = 60 + i * 120 + (j % 2) * 60, 130 + j * 120; c = CREAM if n != 1 else '#F6CF78'
                        with q.at(x, y, 20 * math.sin(t * 2 + i + j)): 
                            for v in range(4 if n != 2 else 6): 
                                with q.at(0, 0, v * 360 / (4 if n != 2 else 6)): q.oval(0, -13, 6, 12).fill(c, .55)
                y0 = 850; push = 1 + .05 * ramp(t % 100, 0, self.z1[0]) + .02 * self.B.pulse(t)
                with q.at(540, y0 + 60, 0, 1.06 * push): self.bed(q, t, n)
                with q.at(540, y0 + 60, 0, 1.06 * push * S1): self.blanket_tail(q, t)
                p = q
                if t < self.p4: self.numeral(p, str(n), t + (.3 if n == 1 else 0), (0, self.p2, self.p3)[n - 1], 540, 390, 470, CREAM if n != 2 else OCHRE)
                else: self.numeral(p, '4?', t, self.R.said(3, 'four') - .1, 540, 390, 430, RUST)
            elif t < self.z2[0]: self.numeral(p, '4', t, self.z1[1] - .05, 300, 330, 340, OCHRE)
            elif t < self.z3[0]: self.numeral(p, '5', t, self.z2[1] - .05, 300, 300, 340, '#A7A94E')
            elif t < self.down - .3: self.numeral(p, '6', t, self.hit - .05, 112, 300, 210, RUST)
        img = p.bgr().astype('f4')
        # the page: a picture in its margin at first, then the picture is the page
        m = 1 - full
        if m > .01:
            q = Pen(); q.ink(CREAM); q.c.paint(); a = q.raw(); mk = Pen(); g = m; mk.box(54 * g, 150 * g, W - 108 * g, H - (150 + 560) * g, 44 * g).fill('#ffffff'); mk = mk.raw()[..., 3:].astype('f4') / 255; img = img * mk + a[..., :3] * (1 - mk)
        txt = next((c for c in self.caps if c[0] <= t < c[1]), None); tp = Pen(); lightpage = m > .5
        final = t >= self.hit and not (self.g[0] <= t < self.g[1])
        if txt:
            size = 92; rows = k.wrap(txt[2], SERIF, size, 900); y = 1450 + 60 * (m > .5) - (len(rows) - 1) * 26
            if len(rows) > 3: size = 78; rows = k.wrap(txt[2], SERIF, size, 920); y = 1360
            for i, r in enumerate(rows): tp.text(r, W / 2, y + i * size * 1.16, size, SERIF, BROWN if lightpage else CREAM)
        tp.text(self.credit, W / 2, 1735 if lightpage else 1700, 30, SERIF, BROWN if lightpage else CREAM, a=.75)
        lay = tp.layer(); img /= 255
        if not lightpage: img = k.cast_shadow(img, lay, 0, 3, 16, .75, SOOT)
        img = k.over(img, lay)
        # flat ink on uncoated paper: the red plate sits a hair off, the paper shows through
        j = int(t * 5); img[..., 2] = np.roll(img[..., 2], (1, 2), (0, 1)); img = img * k.paper(3, .04, .012) + .018 * np.roll(k.noise(9, 2), (j * 37 % 97, j * 53 % 89), (0, 1))[..., None]
        if t > self.dur - .3: img *= 1 - ramp(t, self.dur - .3, self.dur - .05)
        return (np.clip(img, 0, 1) * 255).astype(np.uint8)
