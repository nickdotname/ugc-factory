"""Suspended, 0:50 to 1:10, on one amphora: thirteen jokes painted round it, four turns and a bit. Times are the sung words' (lines.json); places are ribbon
units (wheel.py). Black figures on clay until the wine turns the pot black; NYC is at night; the weeds get white ground; then Midas."""
import math
from brush import *
T0, T1 = 50.40, 70.234
GAIT = 54 / 19.8333                                     # strides a second: a whole number in the film
S = []                                                  # when each word is sung, seconds from the start
SUNG = "why would i put you on a pedestal gotta drink in my right hand fuck being sensible gotta beer i might slam so fried im feeling like a vegetable close quarters its the right band live nyc its ineffable inevitably your thinkin of me youre easy to read like poison on weeds you make my heed like midas ill bleed all gold none of that silver shit".split()
TURN = TAU * 500
COUCH, CUP, SAGE, SLAM, PAN, BANDS, CITY, HILL, ZEUS, WEED, MIDAS, NONE, HOME = 1100, 2200, 2700, 3810, 4850, 5850, 6850, 7760, 8380, 9450, 10500, TURN * 4, TURN * 5


def load(words):
    got = [''.join(c for c in w.lower() if c.isalpha()) for w, _s in words]
    assert got == SUNG, 'the lyrics changed: %s' % got
    S[:] = [s for _w, s in words]


def slide(t, *ks):
    """Through keys (t, v) smoothly without stopping at each."""
    if t <= ks[0][0]: return ks[0][1]
    for i in range(len(ks) - 1):
        a, b = ks[i], ks[i + 1]
        if t < b[0]:
            g = lambda j: 0. if j <= 0 or j >= len(ks) - 1 else (lambda p, q: 0. if p * q <= 0 else 2 * p * q / (p + q))((ks[j][1] - ks[j - 1][1]) / (ks[j][0] - ks[j - 1][0]), (ks[j + 1][1] - ks[j][1]) / (ks[j + 1][0] - ks[j][0]))
            h = b[0] - a[0]; u = (t - a[0]) / h; return (2 * u ** 3 - 3 * u * u + 1) * a[1] + (u ** 3 - 2 * u * u + u) * h * g(i) + (3 * u * u - 2 * u ** 3) * b[1] + (u ** 3 - u * u) * h * g(i + 1)
    return ks[-1][1]


def tip(t): return slide(t, (S[8] - .25, COUCH + 170), (S[9], COUCH + 480), (S[12], CUP - 120), (S[13], CUP), (99, CUP))          # the drink on the end of the arm
def camera(t):
    """U, y, pixels a unit, pitch, roll, shift."""
    s = S; e = T1 - T0
    X = slide(t, (0, -10), (s[7] + .42, 55), (s[8] + .15, COUCH + 130), (s[9] + .06, COUCH + 410), (s[12], CUP - 90), (s[13] + .2, CUP + 30), (s[15], SAGE + 40), (s[17] - .12, SAGE + 330), (s[17] + .10, SLAM - 50), (s[21] + .25, SLAM + 30),
              (s[22] - .04, PAN - 70), (s[28] + .55, PAN + 50), (s[29] - .02, BANDS - 40), (s[35] + .30, BANDS + 35), (s[36] + .02, CITY - 60), (s[38] + .55, CITY + 40), (s[39] + .06, HILL - 60), (s[40] - .20, HILL + 110), (s[41] - .10, ZEUS - 40),
              (s[43] + .3, ZEUS + 25), (s[47] + .16, ZEUS + 35), (s[48] + .08, WEED - 60), (s[55] + .24, WEED + 8), (s[56] + .02, MIDAS - 60), (s[61] + .24, MIDAS + 40), (s[62] + .24, NONE - 40), (s[66] - .06, NONE + 30), (e - .02, HOME - 10))
    y = slide(t, (0, 1.72), (.30, 2.04), (s[8], 2.06), (s[14], 2.08), (s[16], 2.0), (s[20], 2.12), (s[21], 1.98), (s[26], 2.1), (s[28], 2.0), (s[38], 2.06), (s[43] + .12, 2.10), (s[45], 1.62), (s[47], 1.18), (s[48] + .04, 1.25), (s[49] + .10, 1.95), (s[55], 2.10), (s[59], 1.98), (s[61], 1.92), (s[62], 1.72), (e, 1.72))
    z = slide(t, (0, 335), (.34, 560), (s[7], 600), (s[7] + .4, 575), (s[8], 545), (s[9], 590), (s[13], 610), (s[15], 560), (s[17], 545), (s[20], 565), (s[21], 640), (s[22], 560), (s[26], 575), (s[28], 625), (s[29], 555), (s[33], 585), (s[35], 610), (s[36], 545), (s[38] + .3, 595), (s[39], 545), (s[41], 560), (s[43] + .1, 610), (s[45], 600), (s[47], 630), (s[48], 560), (s[51], 580), (s[55] + .1, 625), (s[56], 560), (s[59], 615), (s[61] + .10, 585), (s[62] + .14, 306), (s[65] + .1, 312), (s[66], 338), (e, 335))
    pit = slide(t, (0, 5), (.34, 2), (s[13], 0), (s[21], 3), (s[28], 0), (s[43], -1.5), (s[47], 7), (s[49], 1), (s[61], 1), (s[62], 5), (e, 5))
    ro = 1.6 * math.sin(t * 1.9 + .3) * ease(.0, .5, t) * (1 - ease(s[61], s[62], t)) + 3.0 * math.sin((t - s[16]) * 5) * ease(s[14], s[15], t) * (1 - ease(s[16] + .2, s[17], t))
    k = ring(t - s[21], 44, 6) + .55 * ring(t - s[41], 44, 8) + .5 * ring(t - s[7], 40, 11) + .5 * ring(t - s[61], 44, 8) + .6 * ring(t - s[66], 44, 9)
    sh = -32. + (1 - ease(.0, .3, t)) * 32 + 32 * ease(s[61], s[62], t) - 212 * ease(s[62] - .15, s[64], t) * (1 - ease(s[66] + .02, e - .03, t))
    near = 1 + .15 * clamp((z - 420) / 110)
    return X / 500 + .006 * k, y + .035 * k, z * near * (1 + .02 * k), pit, ro + 1.3 * k, sh


def gold(t):
    """The flood (radius, from x, y) and what is still left of it on frame 0."""
    if t < 1: return 0, 0, 0, 1 - ease(-.10, .42, t)
    d = t - S[61] + .03; return max(0., slide(d, (0, 0), (.10, 420), (.24, 1500), (.34, 6000), (.8, 12000), (3, 40000))), MIDAS + 98, 870, 0
def plinth(t):
    """The column it brought along."""
    j = jug(t); d = t - S[66]
    return None if j is None else (j[0] if d < 0 else 1.62 + 7 * d + 30 * d * d, -.03, .72, 0.)
def crack(t):
    """How far the cracks have run, and how much of them is gold (that is how Midas mends a pot)."""
    if t < 1: return 9999 * (t < .28), 1
    d = t - S[21]; return (0 if d < 0 else slide(d, (0, 60), (.12, 420), (.5, 620), (4, 900), (10, 2100), (13, 3000))), ease(S[59], S[61] - .05, t)
def bump(t): d = t - S[66]; return 0. if d < -.75 else -.035 * math.sin((d + .75) * 13.05) * ease(-.75, -.6, d) * (1 - ease(-.25, -.2, d)) + .10 * ease(-.2, -.06, d) - .24 * ease(-.06, .02, d) + .14 * ease(.02, .24, d)       # the hip: away, then in (radians)
def jug(t):
    """The silver one comes in too close, and goes: x, y, z, tilt."""
    if t < S[63] - .05: return None
    d = t - S[66]; x = 3.4 - 1.78 * outq(S[63] - .05, S[65] + .02, t); sw = ease(S[64], S[65], t); w = .10 * math.sin((t - S[65]) * 13.05) * sw; up = .16 * abs(math.sin((t - S[65]) * 13.05)) * sw
    if d < 0: return x, up, .72, w
    return (x + 9.5 * d, 1.6 * d - 5 * d * d, 2.0 * d + .72, -7 * d) if d < .34 else None


# ---- props
def kylix(p, x, y, k, tilt, t, wine=1.):
    """A drinking cup from the side, k its half width, (x, y) the top of its stem."""
    P = p.P
    with p.at(x, y, tilt, k / 100.):
        for d in (-1, 1): p.c.set_line_width(13); p.line([(82 * d, -62), (128 * d, -78), (132 * d, -44), (74 * d, -28)], P.F, 13)
        if wine and abs(tilt) < 60: a = 5 * math.sin(t * 13); p.curve([(-94, -68), (-60, -74 - a), (-20, -68 + a), (30, -74 - a), (94, -68), (60, -52), (-60, -52)], WINE, SLIP, 2.4, True)
        p.curve([(-101, -68), (-88, -34), (-46, -6), (0, 2), (46, -6), (88, -34), (101, -68), (50, -60), (0, -58), (-50, -60)], P.F, P.L, 2.5, True, .4); p.line([(-93, -50), (0, -40), (93, -50)], SLIP, 3.5)
        for i in (-1, 1): p.dot(38 * i, -26, 13, SLIP, P.L, 2, 9); p.dot(38 * i + 3 * math.sin(t * 5), -26, 5, BLACK)
        p.line([(26, -44), (50, -46)], RED, 4); p.line([(-26, -44), (-50, -46)], RED, 4); p.poly([(-9, 0), (9, 0), (7, 34), (-7, 34)], P.F, P.L, 2)
def foam(p, x, y, w, r, t, n=7):
    for i in range(n): p.dot(x - w / 2 + w * i / (n - 1), y + 5 * math.sin(i * 2 + t * 6), r * (.85 + .3 * h01(i)), SLIP, BLACK, 2.5)
def mug(p, x, y, k, rot, t):
    with p.at(x, y, rot, k / 100.):
        p.line([(56, -70), (108, -66), (104, 20), (54, 24)], CLAY, 20); p.line([(56, -70), (108, -66), (104, 20), (54, 24)], BLACK, 4); p.curve([(-62, -100), (-66, 0), (-54, 90), (54, 90), (66, 0), (62, -100)], CLAY, BLACK, 4, True); p.meander_on(-56, -20, 112, 40); p.line([(-58, 60), (58, 60)], RED, 9); foam(p, 0, -104, 116, 27, t)
        for i in range(3): p.dot(-30 + 30 * i, -122, 22, SLIP, None)
        p.line([(-48, -92), (-50, -52), (-44, -92)], SLIP, 17)
def _mo(p, x, y, w, h):
    n = 4
    for i in range(n): a = x + w * i / n; u = w / n; p.line([(a + 2, y + h), (a + 2, y), (a + u * .75, y), (a + u * .75, y + h * .65), (a + u * .4, y + h * .65), (a + u * .4, y + h * .35)], BLACK, 4)
Brush.meander_on = _mo
def ivy(p, x):
    """A strip of ivy where the ground changes."""
    p.rect(x - 26, 24, 52, 856, SLIP if 0 else BLACK); p.rect(x - 20, 24, 40, 856, CLAY); p.line([(x + 7 * math.sin(i * 1.1), 24 + i * 38) for i in range(23)], BLACK, 4)
    for i in range(22): d = 1 if i % 2 else -1; p.dot(x + 9 * d, 44 + i * 38, 11, BLACK, None, 3, 6.5, 30 * d)
def dylan(p, x, y, h, f=1, **k): return p.man(x, y, h, f, hair='curls', wear='jacket', headk=1.14, **k)
def puff(p, x, y, d, r=90, n=9, col=None):
    if 0 < d < .45:
        for i in range(n): a = TAU * i / n + .3; q = r * (.4 + outq(0, .4, d)); p.line([(x + math.cos(a) * q * .7, y + math.sin(a) * q * .7), (x + math.cos(a) * q * (1.25 - d), y + math.sin(a) * q * (1.25 - d))], col or p.P.F, 9 * (1 - d / .45) + 1)


# ---- the jokes
def pedestal(p, t, X=0.):
    s = S; p.P = BF; live = t > .02
    if live: p.word('WHY WOULD I', X, 74, 72, None, t - s[0] + (.3 if t < .3 else 9), 640); p.word('PUT YOU ON A', X, 162, 70, None, t - s[3], 640)
    bx = X + 168; dr = ('PED', 'ES', 'TAL'); H = 112; up = sum(H * outq(0, .07, t - s[7] - .10 * k) for k in range(3)) if live else 0; kick = clamp((t - s[7] - .34) / .34)
    for k in range(3):
        d = t - s[7] - .10 * k
        if d <= 0 or not live: continue
        lv = up - sum(H * outq(0, .07, t - s[7] - .10 * m) for m in range(k)) if k < 2 else H * outq(0, .07, d); yb = 880 - up + H * sum(1 for m in range(0)) + H * k if d > .0 else 880
        yb = 880 - sum(H * outq(0, .07, t - s[7] - .10 * m) for m in range(k + 1, 3)); xx = bx + 640 * (1 - outq(0, .10, d)); q = kick * kick
        with p.at(xx + (q * (900 if k == 1 else 220 - 160 * k)), yb - H / 2 + (260 * q if k == 0 else 0), q * (200, 90, -40)[k], 1 + .10 * ring(d - .08)):
            p.poly([(-160, -H / 2), (160, -H / 2), (160, H / 2), (-160, H / 2)], SLIP, BLACK, 5)
            for i in range(8): p.line([(-140 + 40 * i, -H / 2 + 5), (-140 + 40 * i, H / 2 - 5)], (212, 194, 160), 6)
            p.word(dr[k], 0, 0, 84, RED if k == 1 else BLACK, 9, 300, thick=.11)
    q = kick * kick; hop = 34 * abs(math.sin((t - s[3]) * 9)) * ease(s[3], s[3] + .05, t) * (1 - ease(s[5], s[6], t)) if live else 0
    with p.at(bx + 130 * q, 880 - up - 16 * (up > 0) - hop + 240 * q, 95 * q): 
        if up > 0: p.poly([(-150, 16), (150, 16), (120, 0), (-120, 0)], SLIP, BLACK, 4); [p.spiral(120 * d, 10, 24, BLACK, 5, 1.6, 0 if d > 0 else math.pi, d) for d in (-1, 1)]
        p.man(0, 0, 262 if up > 0 or t > s[7] else 430 - 0, -1, wear='robe', hair='lady', cloth=RED, arms=((-46, 58), (38, 158 + 6 * math.sin(t * 11))) if q == 0 else ((130, 160), (-130, -160)), hd=dict(face=SLIP, rot=-14 + 5 * math.sin(t * 7), look=(.5, -1.) if q == 0 else (0, 1), brow=1., mouth=.0 if q == 0 else 2.4, lid=.45 if q == 0 else 0))
    sw = math.sin(t * 8.5); k = clamp((t - s[7] - .22) / .12) * (1 - clamp((t - s[7] - .5) / .2))
    dylan(p, X - 200, 880, 545, 1, lean=-3 + 4 * sw - 16 * k, legs=((8 + 78 * k, 0 + 84 * k), (-10, -16)), arms=((62 + 9 * sw, 142 + 10 * sw), (-62 - 9 * sw, -142 - 10 * sw)), hd=dict(rot=6 * sw, look=(.9, -.4), brow=1 + sw * .5, mouth=1.4 * abs(math.sin(t * 13)) if t < s[7] + .2 else .3, smile=k))
    puff(p, bx - 170, 700, t - s[7] - .34, 130)


def drink(p, t):
    s = S; p.P = BF; x = tip(t); d = t - s[14]; wob = lambda q: 560 + 34 * math.sin(q / 95. - t * 7) * ease(COUCH + 60, COUCH + 260, q) * ease(0, 160, x - q)
    for i in range(9):                                              # everybody underneath would like some
        q = COUCH + 250 + 125 * i; h = abs(math.sin(t * 8.2 + i * 1.7)); k = clamp(1.3 - abs(q - x) / 500); p.man(q, 880, 215, 1 if q < x else -1, up=70 * h * k, lean=5, arms=((158 + 12 * h, 176), (-150 + 60 * (1 - k), -172)), legs=((20 * h, -26 * h), (-20 * h, -40 * h)), wear=('tunic', 'robe', 'armor')[i % 3], hair=('plain', 'lady', 'helmet')[i % 3], cloth=(RED, BLACK)[i % 2], hd=dict(mouth=1.5, look=(.5, -1), brow=1, beard=1.0 * (i % 3 == 0)))
    # the couch and the one who owns the arm
    p.rect(COUCH - 330, 700, 420, 40, RED); p.poly([(COUCH - 340, 740), (COUCH + 110, 740), (COUCH + 110, 768), (COUCH - 340, 768)], BLACK); [p.poly([(COUCH + a - 14, 768), (COUCH + a + 14, 768), (COUCH + a + 9, 880), (COUCH + a - 9, 880)], BLACK) for a in (-310, 80)]
    for i in range(8): p.dot(COUCH - 312 + 54 * i, 720, 10, SLIP)
    p.dot(COUCH - 290, 662, 58, SLIP, BLACK, 4, 36, -12); o = dylan(p, COUCH - 150, 706, 560, 1, lean=-18, legs=((84, 70), (72, 88)), arms=((86, 88), (-30, 60)), hands=('grip', None), hd=dict(look=(1, 0), smile=1, mouth=.8 * abs(math.sin(t * 9)), rot=4 * math.sin(t * 8)))
    x0 = COUCH + 0; n = int((x - 60 - x0) / 38) + 2; pts = [(x0 + (x - 60 - x0) * i / (n - 1), wob(x0 + (x - 60 - x0) * i / (n - 1)) if i else 462) for i in range(n)]
    p.line(pts, BLACK, 58); p.line(pts, JACK, 47); [p.line([(a + 6, b - 20), (a + 12, b), (a + 6, b + 20)], CLAY, 2.6) for a, b in pts[1:-1:2]]
    for i in range(4):                                              # small people run after the cup along the arm
        q = x - 250 - 150 * i
        if q > COUCH + 60: a = math.sin(t * 17 + i * 2); p.man(q, wob(q) - 26, 120, 1, lean=14, legs=((38 * a, 38 * a - 20), (-38 * a, -38 * a - 20)), arms=((150, 170), (140, 175)), wear='tunic', cloth=(RED, BLACK)[i % 2], up=6 * abs(a))
    yb = wob(x - 60); til = 9 * math.sin(t * 6) * (d < -.1) + 118 * outq(-.10, .16, d)
    p.dot(x - 62, yb, 40, SLIP, BLACK, 4, 44); [p.spiral(x - 62, yb - 26 + 26 * i, 14, BLACK, 3) for i in range(3)]
    f = ease(s[12] - .12, s[12] + .02, t)                              # the word goes under
    kylix(p, x + 34, yb - 34, 205, til, t); p.hand(x + 8, yb + 4, 46, -4 + til * .3, True)
    p.word('GOT A', x - 10, 84, 84, None, t - s[8] if t < s[10] - .02 else 0); p.word('IN MY', x - 10, 84, 84, None, t - s[10] if t < s[14] - .05 else 0)
    if f < 1 and t < s[12] + .1: p.big('DRINK', x + 20, 262 + 190 * f * f, 150 * (1 - .5 * f), t - s[9], 620, SLIP, each=lambda i, n: (0, 12 * math.sin(t * 11 + i * 1.1), 5 * math.sin(t * 9 + i), 1))
    if 0 < t - s[12] < .5: [p.dot(x + 34 + 200 * math.sin(i * 1.7) * (t - s[12]) * 2.2, 420 - 420 * (t - s[12]) * h01(i) + 900 * (t - s[12]) ** 2, 13 - 6 * h01(i + 3), WINE, SLIP, 2) for i in range(14)]
    if t < s[14] + .02: p.big('RIGHT', x - 205, 228, 150, t - s[12], 415, RED); p.big('HAND', x + 220, 228, 150, t - s[13], 365, RED)


def front(t): return slide(t - S[14], (-.02, CUP + 60), (.18, CUP + 280), (.55, SAGE + 200), (1.1, SAGE + 700), (1.3, 5400))                       # how far the wine has got
def sensible(p, t):
    s = S; d = t - s[14]; fr = front(t); p.P = BF if d < .1 else RF
    crest = lambda q: 775 - 30 * math.sin(q / 90. - t * 9) - 84 * math.exp(-((q - fr + 130) / 170.) ** 2)
    ride = ease(.12, .40, d); sx = SAGE + 20 + (fr - 170 - SAGE - 20) * ease(.25, .55, d) if d > 0 else SAGE + 20; sy = lerp(880, crest(sx) - 24, ride); ti = -12 * ride + 6 * math.sin(t * 8) * ride
    for i in range(3):                                              # his pupils draw their own conclusions
        q = SAGE + 270 + 150 * i + 420 * max(0, d - .05) ** 1.3; a = math.sin(t * 19 + i * 2) * (d > 0); P0 = p.P; p.P = BF if q > fr else RF; p.man(q, 880, 290, -1 if d < 0 else 1, lean=22 * (d > 0), legs=((52 * a, 52 * a - 30), (-52 * a, -52 * a - 30)) if d > 0 else ((6, 0), (-6, -8)), arms=((30, 150), (-20, 20)) if d < 0 else ((150, 170), (120, 160)), cloth=(RED, BLACK, RED)[i], hd=dict(mouth=2.2 * (d > 0), look=(0, -.6))) if q < 3330 else None; p.P = P0
    if d > 0 and fr < 5300:                                          # wine-dark sea
        xs = [CUP - 340 + i * 34 for i in range(int((fr - 60 - CUP + 340) / 34) + 1)]; top = [(q, crest(q)) for q in xs]; c = [(fr - 30, crest(fr - 60) + 6), (fr + 40, crest(fr - 60) + 40), (fr + 26, crest(fr - 60) + 96), (fr - 22, crest(fr - 60) + 84), (fr - 6, 800), (fr + 40, 880)]
        p.curve([(CUP - 340, 884)] + top + c + [(fr, 884)], WINE, SLIP, 7, True)
        for k in range(3): p.line([(q, crest(q) + 50 + 46 * k + 8 * math.sin(q / 40. + t * 12)) for q in xs[::2]], (150, 50, 66), 4) if len(xs) > 6 else None
        for i in range(10): q = CUP - 200 + i * 130; p.spiral(q + 40 * math.sin(t * 3 + i), crest(q) + 34, 26, SLIP, 5, 1.3, 2.5) if q < fr - 150 else None
        for i in range(2): u = (t * 1.1 + i * .5) % 1; p.dolphin(SAGE - 130 + 330 * i + 260 * u, 760 - 330 * math.sin(u * math.pi), 200, -60 + 120 * u, 1, CLAY) if SAGE + 330 * i + 260 * u < fr - 60 else None
    if 0 < d < .5: [p.dot(CUP + 170 + 420 * d * (.5 + h01(i)), 470 - 300 * d * h01(i + 5) + 1100 * d * d, 24 * (1 - d), WINE, SLIP, 3) for i in range(12)]
    if d > -.12 and d < .5: p.curve([(CUP + 90, 520), (CUP + 200, 500), (CUP + 250, 640), (CUP + 260, 884), (CUP + 120, 884), (CUP + 130, 660)], WINE, SLIP, 5, True) if d > .02 else None
    if ride > .1:                                                    # the board he rides
        k = ease(s[16] - .1, s[16] + .03, t) if t < s[16] + .03 else 1 + .06 * ring(t - s[16])
        with p.at(sx, sy + 16, ti): p.curve([(-120 - 250 * k, 0), (-100 - 200 * k, -20 - 48 * k), (100 + 200 * k, -20 - 48 * k), (130 + 270 * k, -44 * k), (100 + 200 * k, 20 + 48 * k), (-100 - 200 * k, 20 + 48 * k)], SLIP, BLACK, 6, True); p.word('SENSIBLE', 0, 0, 92, RED, 9 if t > s[16] - .03 else 0, 610, thick=.11)
    a = math.sin(t * 14); r = math.radians(ti); ky = 64 * ease(s[16] - .1, s[16] + .03, t)
    p.man(sx + math.sin(r) * 50, sy - ky, 520 - 150 * ride, -1 if d < .3 else 1, lean=(6 if d < .1 else -14 + 8 * a), hair='old', wear='robe', cloth=SLIP if p.P is RF else RED, arms=((100 + 24 * a, 165 + 12 * a), (-30, 40)) if d < .1 else ((118 + 26 * a, 150), (-118 + 26 * a, -150)), hands=('point' if d < .1 else None, None), hd=dict(beard=9.8, mouth=2.2 * abs(math.sin(t * 15)) if d < .1 else 2.4, brow=-.6 if d < .1 else 1.6, look=(.6, 0)))
    if d > 0: p.big('#$@!', max(CUP + 330, min(sx - 40, SAGE + 260)), 180, 210, d, 640, RED if p.P is BF else SLIP, each=lambda i, n: (0, 14 * math.sin(t * 16 + i * 2), 9 * math.sin(t * 13 + i * 2), 1)) if t < s[15] + .02 else p.word('BEING', sx - 20, 88, 100, SLIP, t - s[15])


def slam(p, t):
    s = S; p.P = RF; X = SLAM; hx, hy = X + 130, 700; d = t - s[21]
    mx = slide(t, (s[17], X + 10), (s[18], X + 15), (s[20] + .10, X - 150), (s[21] - .10, X - 130), (s[21], hx)); my = slide(t, (s[17] - .2, 640), (s[18] + .05, 560), (s[20] + .10, 262), (s[21] - .10, 240), (s[21], hy - 78)); mr = key(t, (s[18], 0), (s[20], -26), (s[21] - .10, -30), (s[21], 0)) + 9 * ring(d)
    q = max(0, d); j = 26 * abs(ring(d, 18, 5))
    # the people under the table feel it
    for k, tx in enumerate((X + 20, X + 250)): p.man(tx, 880 - j * 1.6, 150, 1 if k else -1, arms=((160, 175), (-160, -175)), cloth=RED, hd=dict(mouth=2, look=(0, -1)))
    for sg in (-1, 1):
        with p.at(hx, hy, sg * (5.5 * outq(0, .08, d) + 1.5 * ring(d))): p.poly([(0, 0), (sg * 330, 0), (sg * 330, 30), (0, 30)], CLAY, BLACK, 5); p.poly([(sg * 300, 30), (sg * 262, 30), (sg * 280, 176), (sg * 306, 176)], CLAY, BLACK, 5); p.line([(sg * 14, 15), (sg * 316, 15)], BLACK, 3)
    dylan(p, X - 225, 880, 580, 1, lean=key(t, (s[18], 0), (s[20] + .1, -14), (s[21] - .1, -16), (s[21], 26)), up=max(0, 46 * math.sin(clamp((t - s[20]) / (s[21] - s[20])) * math.pi)), legs=((26, -6), (-22, -30)), arms=((mx - 60, my + 10, -1), (mx - 70, my + 30, -1)), hands=('grip', 'grip'), hd=dict(mouth=2.2 if t > s[20] else .8 * abs(math.sin(t * 9)), brow=-.6 if t > s[20] else .5, look=(.8, -.6 if d < 0 else .8), smile=t < s[20], rot=8 * math.sin(t * 9) * (d < 0)))
    mug(p, mx, my, 118 if d < 0 else 118 * (1 - .15 * abs(ring(d))), mr, t)
    if 0 < d < .7:
        for i in range(18): a = -math.pi * (i + .5) / 18; v = 700 + 520 * h01(i); p.dot(mx + math.cos(a) * v * d, my - 100 + math.sin(a) * v * d + 1500 * d * d, 22 * (1 - d) * (.6 + h01(i + 9)), SLIP, BLACK, 2)
        puff(p, hx, hy, d, 330, 14, SLIP)
    if t < s[19] - .02: p.word('GOT A', X - 10, 84, 84, None, t - s[17])
    else: p.word('I MIGHT', X + 205, 110, 84, None, t - s[19]) if d < 0 else None
    if d < 0: p.big('BEER', X + 90, 232, 165, t - s[18], 560, each=lambda i, n: (0, 10 * math.sin(t * 8 + i), 0, 1)) if t < s[19] + .1 else None
    p.big('SLAM', X + 10, 172, 235, d, 800, RED, stag=.0, each=lambda i, n: (0, -520 * (1 - outq(0, .07, d)) * 0 - 60 * abs(ring(d - .02 * i, 20, 6)), (-7, 5, -4, 8)[i] * outq(0, .1, d), 1))


def carrot(p, x, y, k, rot, t, land):
    """What he has become: k = height of the root."""
    with p.at(x, y, rot, k / 100.):
        for i in range(5): a = -40 + 20 * i + 6 * math.sin(t * 9 + i); q = (math.sin(math.radians(a)), -math.cos(math.radians(a))); p.line([(0, -146), (q[0] * 30, -146 + q[1] * 34), (q[0] * 66, -146 + q[1] * 62)], SLIP, 6); [p.dot(q[0] * v, -146 + q[1] * v, 8.5, SLIP, BLACK, 1.5, 5, a) for v in (34, 48, 62)]
        p.curve([(-33, -58), (-36, -36), (-24, 0), (-8, 38), (2, 50), (10, 36), (25, 0), (35, -36), (31, -58)], CLAY, BLACK, 3, True)
        for i, (a, b, c) in enumerate(((-32, -30, -4), (30, -20, 6), (-24, -4, 2), (20, 6, 2), (-12, 22, 2), (24, -36, 8))): p.line([(a, b), ((a + c) / 2, b + 3), (c, b + 1)], BLACK, 2.4)
        p.head(-2, -58, 72, hair='curls', look=(.4 * math.cos(t * 15), .8 * math.sin(t * 15)), mouth=1.4, brow=1.4, rot=5 * math.sin(t * 10))
        [(p.dot(-34 + 13.6 * i, -56 + 5 * (i % 2), 11.5, SLIP, BLACK, 2), p.spiral(-34 + 13.6 * i, -56 + 5 * (i % 2), 6.5, BLACK, 1.6)) for i in range(6)]
        for d in (-1, 1): p.line([(d * 32, -36), (d * 54, -46 - 10 * math.sin(t * 13)), (d * 66, -64 - 16 * math.sin(t * 13))], CLAY, 6)
def fried(p, t):
    s = S; p.P = RF; X = PAN; d = t - s[28]; toss = clamp((t - s[25]) / (s[28] - s[25])); fl = -math.sin(toss * math.pi) * (toss < 1); py = 684 + 40 * ring(t - s[25], 14, 6) + 46 * ring(d, 24, 7); pr = 3 * math.sin(t * 20) * (toss <= 0) - 14 * ring(t - s[25] + .05, 12, 7)
    for i in range(13):                                             # the fire
        q = X - 390 + 65 * i; hh = (120 + 80 * h01(i * 3 + int(t * 12) * 7)) * (1.25 if 3 < i < 10 else .8); w = 34; sw = 14 * math.sin(t * 13 + i * 2)
        p.curve([(q - w, 884), (q - w * .9, 884 - hh * .4), (q + sw, 884 - hh), (q + w * .8, 884 - hh * .45), (q + w, 884)], RED, CLAY, 5, True); p.curve([(q - w * .4, 884), (q + sw * .5, 884 - hh * .55), (q + w * .4, 884)], CLAY, None, 0, True)
    body = lambda: dylan(p, 0, 0, 470, 1, lean=-10, legs=((82, 60), (70, 88)), arms=((120 + 30 * math.sin(t * 19), 160), (-110 - 30 * math.sin(t * 17), -150)), hd=dict(mouth=2.2, brow=1.5, look=(math.cos(t * 9) * .6, math.sin(t * 9)), rot=10 * math.sin(t * 16)))
    if toss < 1:
        with p.at(X - 40 + 14 * math.sin(t * 31) * (toss <= 0), py - 34 + 360 * fl, 720 * toss - 0, 1 - .15 * toss if toss < .55 else .85): (body() if toss < .55 else carrot(p, 0, 40, 200, 0, t, 0))
    else:
        carrot(p, X - 20, py - 92 - 60 * abs(ring(d, 16, 5)), 200, 9 * math.sin(t * 9), t, d)
        for i, qx in enumerate((-215, 205)):                       # the others in the pan say hello
            b = 60 * abs(math.sin(t * 10 + i * 1.5)) * ease(0, .2, d)
            with p.at(X + qx, py - 60 - b, 10 * math.sin(t * 11 + i)): p.curve([(-52, 20), (-58, -24), (-18, -66), (0, -108), (16, -66), (58, -24), (52, 20), (0, 38)], SLIP if i else RED, BLACK, 4, True); [p.line([(a, 30), (a * 1.5, -20), (a * .3, -80)], BLACK, 2.4) for a in (-24, 0, 24)]; [(p.dot(e, -16, 12, SLIP, BLACK, 3), p.dot(e + 3, -16, 5, BLACK)) for e in (-18, 18)]; p.dot(0, 10, 9, BLACK, None, 3, 7)
    with p.at(X, py, pr):
        p.curve([(-292, -34), (-262, 34), (-180, 58), (180, 58), (262, 34), (292, -34), (180, -20), (-180, -20)], CLAY, BLACK, 6, True); p.poly([(278, -22), (470, -44), (474, -14), (276, 12)], CLAY, BLACK, 5); p.meander_on(-150, -2, 300, 36)
    for i in range(12): u = (t * 2.2 + h01(i)) % 1; p.dot(X - 250 + 500 * h01(i + 20) + 60 * (h01(i + 3) - .5) * u, py - 40 - 190 * u + 130 * u * u, 8 * (1 - u) + 2, SLIP)
    if t < s[24] - .02:
        p.word('SO', X - 330, 170, 100, None, t - s[22]); p.big('FRIED', X + 75, 165, 170, t - s[23], 610, RED, each=lambda i, n: (0, 9 * math.sin(t * 21 + i * 1.3), 4 * math.sin(t * 17 + i * 2), 1))
    else: p.word("I'M FEELING LIKE A", X, 66, 56, None, t - s[24], 740, stag=.045); p.big('VEGETABLE', X, 168, 124, d, 800, SLIP, fall=260, stag=.012)


def guitar(p, x, y, k, rot, t):
    """Half lyre, half guitar."""
    with p.at(x, y, rot, k):
        p.line([(-40, -18), (-74, -70), (-52, -112)], BLACK, 17); p.line([(40, -18), (74, -70), (52, -112)], BLACK, 17); p.line([(-66, -108), (66, -108)], BLACK, 13); p.curve([(-56, -26), (-62, 26), (-30, 56), (30, 56), (62, 26), (56, -26), (0, -10)], SLIP, BLACK, 5, True); p.dot(0, 18, 16, RED, BLACK, 4)
        for i in range(4): a = -18 + 12 * i; w = 3 * math.sin(t * 60 + i); p.line([(a, -106), (a + w, -40), (a, 36)], BLACK if i % 2 else RED, 3)
def player(p, who, x, t, v=0, jump=0.):
    b = math.sin(t * TAU / .385); y = 880 - jump
    if v == 1: return p.man(x, y, 500, 1 if who else -1, hair='old' if who else 'lady', wear='robe', cloth=(BLACK, RED)[who], arms=((50, 110), (-20, 30)), hd=dict(beard=9.8 * who, face=None if who else SLIP))
    if v == 2: return p.man(x, y, 500, 1 if who else -1, hair='helmet', wear='armor', arms=((80, 150), (-30, 20)), legs=((30, -20), (-30, -50)))
    if who == 0:
        o = lambda u, sh, hip: None; r = dylan(p, x, y, 500, 1, lean=-6 + 5 * b, legs=((16, 2), (-16, -26)), arms=((x + 34, y - 246 + 24 * b, -1), (x + 86, y - 366, -1)), hands=('grip', 'grip'), hd=dict(rot=9 * b, mouth=1.8 * (b > 0), look=(.6, 0), smile=1), front=lambda u, sh, hip: guitar(p, 34, sh[1] + 138, 1.05, 26 + 3 * b, t)); return r
    return p.man(x, y, 505, -1, lean=5 * b, hair='plain', wear='tunic', cloth=RED, legs=((20, -6), (-18, -30)), arms=((x - 76, y - 322, -1), (x - 40 - 34 * max(0, b), y - 276 - 90 * max(0, -b), -1)), headk=1.12, hands=(None, None), hd=dict(rot=-8 * b, mouth=1.6 * (b < 0), smile=1, beard=.55), front=lambda u, sh, hip: (p.dot(78, sh[1] + 120, 92, SLIP, BLACK, 9), p.dot(78, sh[1] + 120, 62, None, RED, 7), p.spiral(78, sh[1] + 120, 34, BLACK, 5)))
def bands(p, t):
    s = S; p.P = BF; X = BANDS; e = t - s[35]; rows = ((330, 512, s[34], 1), (512, 706, s[33], -1), (706, 880, s[32], 1)); W = 820
    if e > .1: rows = ((330, 512, s[34], 1),)
    for a, b, at, sg in rows:                                       # three rings that turn against each other until the right ones meet
        u = max(0, at - t); off = sg * (W * (2.6 * u + 1.2 * u * u) if u > 0 else -26 * ring(t - at, 30, 9)); p.c.save(); p.c.new_path(); p.c.rectangle(p.x0, a if e <= .1 else 280, p.x1 - p.x0, b - a if e <= .1 else 600); p.c.clip()
        for n in range(-6, 7):
            ox = X + off + n * W
            if p.x0 - 330 < ox < p.x1 + 330 and (n == 0 or u > 0 or abs(n) == 1):
                v = (n + (0 if sg > 0 else 0)) % 3; jp = 26 * abs(math.sin((t - s[35]) * TAU / .77)) * (e > 0) if n == 0 else 0
                for who in (0, 1): player(p, who, ox - 195 + 390 * who, t, v, jp)
        p.c.restore()
    if e < 0:
        for y, at in ((330, s[34]), (512, s[33]), (706, s[32])): g = t < at; p.rect(p.x0, y - 5, p.x1 - p.x0, 10, BLACK); [p.dot(X - 460 + 92 * i, y, 8, SLIP if g else GOLD) for i in range(-3, 14)]
    k = ease(s[31] - .10, s[31] + .06, t) * W; p.c.save(); p.c.new_path(); p.c.rectangle(p.x0, 24, p.x1 - p.x0, 302); p.c.clip()
    if k < W:                                                       # shield to shield
        sq = 1 - .42 * ease(s[29] + .05, s[30] + .16, t) + .03 * math.sin(t * 40); [(p.dot(X - k + sg * (400 * sq + 118), 178, 118, BLACK, CLAY, 5), p.dot(X - k + sg * (400 * sq + 118), 178, 96, RED, SLIP, 6), p.spiral(X - k + sg * (400 * sq + 118), 178, 66, SLIP, 9, 1.4, 0, sg)) for sg in (-1, 1)]
        for q, y, h, at in (('CLOSE', 108, 116, s[29]), ('QUARTERS', 244, 116, s[30])):
            with p.at(X - k, y, 0, sq, 1): p.big(q, 0, 0, h * (1 + .22 * (1 - sq)), t - at, 760)
    if k > 0: p.word("IT'S THE RIGHT", X + W - k, 86, 78, None, 9, 700); p.big('BAND', X + W - k - 212, 226, 156, t - s[34], 372, SLIP); p.big('LIVE', X + W - k + 222, 226, 156, e, 330, RED, each=lambda i, n: (0, 14 * math.sin(t * 20 + i * 2), 6 * math.sin(t * 17 + i), 1))
    p.c.restore()
    if e > 0: [p.word('*', X - 400 + 160 * i, 420 + 60 * math.sin(i * 3 + t * 4) - 60 * ((t * 1.5 + i * .3) % 1), 40, RED if i % 2 else BLACK, 9) for i in range(6)]


def city(p, t):
    s = S; p.P = RF; X = CITY; d = t - s[36]; e = t - s[38]
    for i in range(7): p.dot(X - 420 + 140 * i, 70 + 60 * h01(i), 5 + 3 * math.sin(t * 9 + i * 2), SLIP)
    p.dot(X - 330, 150, 58, SLIP, None); p.dot(X - 305, 138, 50, BLACK, None)
    for i in range(9):                                              # towers with temples on top
        q = X - 480 + 120 * i; hh = (300 + 230 * h01(i * 7 + 2)) * pop(d + .12 - .02 * i, 16, 8); w = 104; y = 884 - hh; p.poly([(q - w / 2, 886), (q - w / 2, y), (q + w / 2, y), (q + w / 2, 886)], CLAY if i % 2 else (168, 76, 34), BLACK, 5, wob=.4); p.poly([(q - w * .6, y), (q, y - 46), (q + w * .6, y)], CLAY, BLACK, 5)
        for a in range(3):
            for b in range(int(max(0, hh) / 48)): p.rect(q - 36 + 27 * a, y + 18 + 48 * b, 16, 26, SLIP if h01(i * 31 + a * 7 + b * 3 + int(t * 3 + h01(b + a)) * 5) > .45 else BLACK)
    if t < s[37] + .08: p.big('NYC', X, 330 + 620 * inn(s[37] - .16, s[37] + .08, t) + 420 * (1 - pop(d, 15, 9)), 350, 9 if d > -.05 else 0, 720, SLIP, stag=0, each=lambda i, n: (0, -26 * abs(math.sin(d * 9 + i)), 0, 1))
    u = t - s[37]
    if u > -.05:                                                    # the lady who cannot say it
        k = pop(u + .05, 15, 8); m = clamp(e / .15); a = math.sin(t * 23)
        def crown(): [p.poly([(-.42 + .19 * i, -.93 - .06 * math.sin(i * .9)), (-.34 + .19 * i, -.96 - .06 * math.sin(i * .9)), (-.52 + .29 * i, -1.36 - .09 * math.sin(i * .8))], CLAY, BLACK, .02) for i in range(5)]
        o = p.man(X + 205, 884 + 620 * (1 - k), 580, -1, hair='lady', wear='robe', cloth=(96, 128, 108), arms=((40 + 70 * m, 80 + 65 * m), (-172, -178)), hands=(None, 'grip'), hd=dict(face=SLIP, mouth=2.6 * (.5 + .5 * a) if e < 0 else 2.8, brow=1.6, look=(.5, -.6), rot=5 * a, extra=crown)); hx, hy = o['h1']
        p.poly([(hx - 20, hy - 10), (hx + 20, hy - 10), (hx + 8, hy + 40), (hx - 8, hy + 40)], CLAY, BLACK, 4); p.curve([(hx - 24, hy - 10), (hx - 20, hy - 50), (hx + 14 * a, hy - 96), (hx + 22, hy - 44), (hx + 24, hy - 10)], RED, SLIP, 5, True)
        for i in range(5): v = (t * 1.6 + i * .2) % 1; p.spiral(X + 60 - 330 * v, 470 - 60 * math.sin(v * 5 + i) - 90 * v, 10 + 26 * v, SLIP, 5, 1.5, t * 6 + i) if e < .5 else None           # what comes out instead
    q = X - 760 + 1080 * clamp((t - s[36] - .05) / 1.45); ph = t * 2.6
    p.beast(q + 330, 884, 330, 1, ph, 'horse', SLIP, BLACK); p.line([(q + 220, 760), (q + 90, 790)], CLAY, 7)                                             # a cab, of its time
    with p.at(q, 884 - 6 * abs(math.sin(t * 20)), 0): p.curve([(-120, -70), (-126, -150), (-60, -158), (-40, -112), (60, -112), (96, -180), (112, -176), (104, -66)], CLAY, BLACK, 5, True); [p.rect(-108 + 19 * i, -98 + 13 * (i % 2), 19, 13, BLACK) for i in range(11)]; [(p.dot(a, -44, 44, BLACK, CLAY, 7), [p.line([(a, -44), (a + 40 * math.cos(t * 16 + b * TAU / 6), -44 + 40 * math.sin(t * 16 + b * TAU / 6))], CLAY, 5) for b in range(6)]) for a in (-66, 56)]
    dylan(p, q - 10, 790, 290, 1, lean=-8, arms=((90, 100), (150 + 20 * math.sin(t * 15), 170)), hands=('grip', None), hd=dict(mouth=2, look=(.8, 0)))
    if u > 0: p.word("IT'S", X - 10, 68, 70, None, u); p.big('INEFFABLE', X, 180, 140, e, 810, SLIP, each=lambda i, n: ((6 * math.sin(t * 50 + i * 3)), 260 * max(0, e - .42 - .02 * i) ** 2 * 9, 5 * math.sin(t * 41 + i * 2) + 160 * max(0, e - .42 - .02 * i), 1))


def boulder(p, x, y, r, a, face=0.):
    with p.at(x, y, a): p.curve([(r * (1 + .07 * math.sin(i * 2.3)) * math.cos(i * TAU / 11), r * (1 + .07 * math.sin(i * 2.3)) * math.sin(i * TAU / 11)) for i in range(11)], SLIP, BLACK, 6, True); p.line([(-r * .5, -r * .3), (-r * .1, -r * .5), (r * .2, -r * .3)], BLACK, 5); p.line([(r * .1, r * .5), (r * .5, r * .3)], BLACK, 5); p.line([(-r * .6, r * .2), (-r * .3, r * .45)], BLACK, 5)
def thinking(p, t):
    s = S; p.P = BF; X = HILL; Z = ZEUS; c = X + 270; hill = lambda q: 880 - 330 * ease(X - 520, c, q)
    p.curve([(X - 560, 890)] + [(q, hill(q)) for q in range(X - 540, c + 1, 60)] + [(c + 60, hill(c) + 60), (c + 100, 740), (c + 130, 890)], BLACK, None, 0, True); [p.line([(q, hill(q) + 26), (q + 20, hill(q) + 50)], CLAY, 4) for q in range(X - 460, c, 74)]
    bx = slide(t, (s[39] - .3, X - 150), (s[40] - .15, c - 26), (s[40] + .02, c + 10)); r = 112; by = hill(bx) - r + 4; hit = s[41]; top = 452; d = t - hit; ang = (bx - X) * .5
    if t > s[40] + .02: u = clamp((t - s[40] - .02) / (hit - s[40] - .02)); bx = lerp(c + 10, Z - 30, u); by = lerp(hill(c) - r, top - r + 10, u * u) - 150 * math.sin(u * math.pi); ang += 260 * u
    if d > 0: bx = Z - 30 + 900 * d; by = top - r - 500 * d + 1500 * d * d; ang += 700 * d
    boulder(p, bx, by, r, ang) if by < 900 else None
    a = math.sin(t * 15); push = t < s[40]; o = min(bx, c + 10)
    p.man(o - 175, hill(o - 175) + 6, 400, 1, lean=30 if push else 6, hair='plain', wear='tunic', legs=((40 + 16 * a, 10 + 20 * a), (-30 - 16 * a, -40)), arms=((o - 92, hill(o) - 120, -1), (o - 88, hill(o) - 170, -1)) if push else ((150, 170), (-150, -170)), hd=dict(beard=1.4, brow=-1 if push else 1.6, mouth=.4 if push else 2.4, rot=-10))
    pp = pop(t - s[42] + .02, 15, 7); jaw = 1. if d > 0 else .3 * abs(math.sin(t * 5)); sm = clamp((t - s[44]) / .1)
    if t > s[42] - .05:                                             # born from his head, which happened to him before
        w = math.sin(t * 12); dylan(p, Z + 6, top + 470 - 262 * pp, 440, 1, lean=6 * w, arms=((140 + 18 * w, 168 + 10 * w), (-140 + 18 * w, -168 + 10 * w)) if t < s[44] else ((60, 30), (-60, -20)), hd=dict(mouth=2, smile=1, brow=1, rot=8 * w, look=(.4, .4 * sm)))
    p.curve([(Z - 300, 890), (Z - 250, 790), (Z - 90, 740), (Z + 60, 745), (Z + 210, 800), (Z + 270, 890)], RED, BLACK, 6, True); [p.line([(Z - 230 + 70 * i, 800), (Z - 260 + 90 * i, 884)], CLAY, 5) for i in range(7)]
    with p.at(Z - 20, 770, 0, 1 + .10 * ring(d, 26, 8), 1 - .16 * ring(d, 26, 8)): p.head(0, 0, 350, hair='old', look=(.2, -1.2 if d > 0 else math.sin(t * 4) * .4), mouth=1.4 * jaw, brow=1.8 if d > 0 else -.4 + .5 * math.sin(t * 5), beard=1.9 if t < s[44] - .02 else .7, rot=2 * math.sin(t * 6))
    if d > 0: p.line([(Z - 130, 508), (Z - 96, 478), (Z - 70, 516), (Z - 36, 470), (Z - 8, 512), (Z + 24, 474), (Z + 52, 500)], CLAY, 9); [p.poly([(Z - 40 + v * d * 900 + a, 420 - (900 - 560 * v * v) * d + 1700 * d * d + b) for a, b in ((-18, 10), (4, -16), (20, 12))], SLIP, BLACK, 3) for v in (-.9, -.45, .1, .5, .9)] if d < .8 else None; puff(p, Z - 30, top, d, 210, 13)
    p.big('INEVITABLY', X + 10, 150, 150, t - s[39], 800, SLIP, stag=.075, each=lambda i, n: (0, 16 * math.sin(t * 9 - i * .8), 7 * math.sin(t * 9 - i * .8), 1)) if t < s[40] + .10 else None
    if t < s[44] - .03: p.word("YOU'RE THINKIN' OF" if t > s[42] else "YOU'RE THINKIN'" if t > s[41] else "YOU'RE", Z - 10, 78, 66, None, 9 if t > s[41] else t - s[40], 720 if t > s[42] else None, stag=.0); p.big('ME', Z - 262, 262, 215, t - s[43], 300, RED, each=lambda i, n: (0, 12 * math.sin(t * 14 + i * 2), 0, 1))


def read(p, t):
    """The beard is a blind, and somebody has let go of the cord."""
    s = S; d = t - s[44] + .10
    if d < 0: return
    p.P = BF; Z = ZEUS + 34; y0 = 742; L = slide(d, (0, 0), (.30, 160), (s[46] - s[44], 330), (s[47] - s[44] + .06, 520), (2, 545)) + 14 * ring(t - s[47] - .15); w = 212; sw = 14 * math.sin(t * 7)
    p.poly([(Z - w, y0), (Z + w, y0), (Z + w + sw * .3, y0 + L), (Z - w + sw * .3, y0 + L)], SLIP, BLACK, 5)
    for i in range(int(L / 26)): yy = y0 + 18 + 26 * i; [p.line([(Z + g * (w - 12), yy), (Z + g * (w - 26), yy + 12), (Z + g * (w - 12), yy + 22)], BLACK, 3) for g in (-1, 1)]
    p.c.save(); p.c.new_path(); p.c.rectangle(Z - 300, y0, 600, L); p.c.clip(); p.P = WG
    p.word("YOU'RE", Z, y0 + 58, 62, None, t - s[44] + .05); p.word('EASY', Z, y0 + 180, 138, RED, t - s[45], 366, thick=.12); p.word('TO', Z, y0 + 290, 54, None, t - s[46]); p.word('READ', Z, y0 + 420, 160, RED, t - s[47], 372, thick=.12); p.c.restore(); p.P = BF
    with p.at(Z + sw * .3, y0 + L, 0): p.poly([(-w - 34, -18), (w + 34, -18), (w + 34, 18), (-w - 34, 18)], CLAY, BLACK, 5); [p.dot(g * (w + 40), 0, 24, RED, BLACK, 5) for g in (-1, 1)]


def snake(p, x0, y1, lean, t, i, droop, stare):
    """A weed: a stalk that ends in a head with opinions. Gives back where the head is."""
    top = lerp(y1, 800, droop * .75); sw = 26 * math.sin(t * 5 + i * 1.3) * (1 - droop); hx = x0 + lean + sw + 60 * droop * (1 if i % 2 else -1); mid = (x0 - lean * .4 + sw * .5, (880 + top) / 2 - 90 * droop); p.line([(x0, 884), mid, (hx, top)], BLACK, 17)
    for k in range(3): u = .22 + .22 * k; yy = lerp(884, top, u); g = 1 if (k + i) % 2 else -1; xx = lerp(x0, hx, u) - lean * .3 * math.sin(u * 3); p.dot(xx + g * 28, yy + 14 * droop, 30, BLACK, SLIP, 2, 10, g * (-28 + 60 * droop))
    return hx, top
def weeds(p, t):
    s = S; p.P = WG; X = WEED; d = t - s[49]; W = t - s[51]; droop = ease(s[51] + .30, s[52] + .25, t) * (1 - ease(s[54], s[55] - .02, t)); st = t > s[55] - .04; rise = pop(t - s[48] + .15, 11, 6)
    pour = ease(s[49] - .1, s[49] + .1, t) * (1 - ease(s[52], s[53], t)); jx, jy = X - 182, 486 - 26 * math.sin(t * 9) * pour
    dylan(p, X - 335, 880, 520, 1, lean=6 + 4 * math.sin(t * 8), legs=((18, 4), (-14, -22)), arms=((jx - 34, jy + 10, -1), (jx - 60, jy + 46, -1)), hands=('grip', 'grip'), hd=dict(look=(.8, .3), smile=1, brow=-.5 if pour else 1, mouth=.6 * abs(math.sin(t * 10)), rot=5 * math.sin(t * 8)))
    with p.at(jx, jy, 20 + 72 * pour + 8 * math.sin(t * 14) * pour, 1.0): p.line([(-34, -56), (-82, -50), (-70, 10), (-44, 20)], BLACK, 13); p.curve([(-18, -80), (-20, -50), (-58, -6), (-40, 60), (40, 60), (58, -6), (20, -50), (34, -86), (6, -76)], BLACK, SLIP, 3, True); p.dot(0, 0, 25, SLIP); p.rect(-13, 14, 26, 18, SLIP); [p.dot(a, 0, 7, BLACK) for a in (-10, 10)]; [p.line([(a, 20), (a, 32)], BLACK, 3) for a in (-5, 5)]
    if pour > .3:
        for i in range(16): u = (t * 1.7 + h01(i)) % 1; p.dot(jx + 90 + 90 * u + 430 * h01(i + 4) * u, jy + 20 + 420 * u * u, 13 - 4 * u, WINE, SLIP, 2, 17 - 4 * u)
    for i in range(5):
        x0 = X - 110 + 118 * i; y1 = lerp(900, (500, 560, 470, 575, 510)[i], rise); hx, hy = snake(p, x0, y1, (20, -20, 14, -8, 24)[i], t, i, droop, st); word = W > 0 and t < s[54]
        if word: p.word('WEEDS'[i], hx, hy - 40, 136, RED, W - .03 * i, None, edge=BLACK, thick=.12, rot=(35 * droop) * (1 if i % 2 else -1))
        else:                                                        # heads that turn to you
            f = -1 if t < s[55] - .04 else 0; k = pop(t - s[55] + .04, 22, 9)
            if f: p.curve([(hx + 40, hy + 14), (hx + 24, hy - 34), (hx - 30, hy - 34), (hx - 82, hy - 8), (hx - 78, hy + 6), (hx - 30, hy + 14)], BLACK, SLIP, 3, True); p.dot(hx - 18, hy - 14, 10, SLIP); p.dot(hx - 22, hy - 14, 4, BLACK); p.line([(hx - 80, hy), (hx - 108, hy + 4 * math.sin(t * 30 + i)), (hx - 122, hy - 10)], RED, 5)
            else: p.dot(hx, hy - 20, 56 * k, BLACK, SLIP, 3, 48 * k); [(p.dot(hx + g * 25, hy - 30, 21 * k, SLIP, RED, 4), p.dot(hx + g * 25, hy - 28, 7, BLACK)) for g in (-1, 1)]; p.line([(hx, hy + 14), (hx, hy + 46), (hx + 12, hy + 60)], RED, 6)
    if t < s[52] - .03: p.word('LIKE', X - 40, 62, 62, None, t - s[48]) if t < s[50] else p.word('ON', X + 325, 190, 84, None, t - s[50]); p.big('POISON', X - 78 * ease(s[50], s[50] + .1, t), 186, 142, d, 600, SLIP, each=lambda i, n: (0, 8 * math.sin(t * 10 + i), 0, 1)); [p.line([(X - 330 + 88 * i, 258), (X - 330 + 88 * i, 262 + 70 * ((t * 1.3 + h01(i)) % 1))], WINE, 11) for i in range(7)] if d > .12 else None
    else: p.word('YOU MAKE MY' if t > s[54] else 'YOU MAKE' if t > s[53] else 'YOU', X, 72, 72, None, 9 if t > s[53] else t - s[52], 0); p.big('HEED', X, 208, 168, t - s[55], 620, RED); st and [(p.dot(X + g, 206, 34, SLIP, BLACK, 5), p.dot(X + g + 12 * math.sin(t * 9), 208, 14, BLACK)) for g in (-58, 80)] if t > s[55] + .10 else None


def midas(p, t):
    s = S; p.P = BF; X = MIDAS; d = t - s[57]; b = t - s[59]; g = t - s[61]; fx, fy = X + 98, 610; reach = ease(s[58], s[59], t); tx, ty = lerp(X + 20, fx - 14, reach), lerp(660, fy, reach); w = math.sin(t * 8)
    p.poly([(X + 55 - 300, 884), (X + 55 - 300, 470), (X + 55 - 262, 470), (X + 55 - 262, 700), (X + 55 - 20, 700), (X + 55 - 20, 884), (X + 55 - 54, 884), (X + 55 - 54, 740), (X + 55 - 262, 740), (X + 55 - 262, 884)], BLACK); p.dot(X + 55 - 281, 460, 26, RED, BLACK, 4); [p.dot(X + 55 - 240 + 44 * i, 720, 10, GOLD) for i in range(5)]
    def royal():
        if d > 0:
            for q in (-1, 1): e = pop(d - .10, 14, 7); p.curve([(-.10 + .12 * q, -.92), (-.28 + .22 * q, -.92 - .42 * e), (-.22 + .34 * q, -.92 - .74 * e), (-.02 + .26 * q, -.92 - .40 * e), (.02 + .12 * q, -.92)], BLACK, CLAY, .02, True); p.line([(-.12 + .2 * q, -1.0), (-.18 + .3 * q, -.95 - .5 * e)], SLIP, .05)
            y = -1.02 - 2.2 * (1 - outq(0, .09, d)); p.poly([(-.42, y + .06), (-.50, y - .40), (-.27, y - .16), (-.06, y - .50), (.14, y - .16), (.38, y - .40), (.34, y + .06)], GOLD, BLACK, .03); [p.dot(v, y - .02, .045, RED) for v in (-.24, -.03, .18)]
    dylan(p, X - 105, 880, 590, 1, lean=4 + 3 * w, legs=((78, 4), (66, -4)), arms=((tx, ty, 1), (-24, 60)), hands=('point', None), hd=dict(extra=royal, look=(.9, .3), brow=1. if b < 0 else 1.8, mouth=.3 if b < 0 else 2.4, rot=4 * w - 10 * ring(b), smile=b < 0))
    p.line([(X + 230, 884), (X + 250, 700), (X + 170 + 8 * w, 590), (X + 122, fy + 4)], BLACK, 13); [p.poly([(X + 230 + a, y), (X + 230 + a + h, y - 16), (X + 232 + a, y + 20)], BLACK) for a, y, h in ((6, 830, -44), (14, 780, 46), (18, 720, -46), (-10, 640, 40))]; p.poly([(X + 136, fy - 14), (X + 100, fy + 2), (X + 138, fy + 16)], BLACK); p.dot(X + 272, 690, 40, BLACK, CLAY, 2, 14, -30)
    if b > 0 and g < .02: k = pop(b, 14, 7); u = inn(s[60], s[61] - .03, t); yy = fy + 34 + 270 * u; p.curve([(fx, yy - 46 * k), (fx + 25 * k, yy + 4), (fx + 17 * k, yy + 27 * k), (fx - 17 * k, yy + 27 * k), (fx - 25 * k, yy + 4)], GOLD, BLACK, 4, True); puff(p, fx, fy, b, 110, 9, RED)
    if t < s[58] - .03: p.word('LIKE', X - 10, 76, 78, None, t - s[56]); p.big('MIDAS', X, 200, 170, d, 720, GOLD, each=lambda i, n: (0, 9 * math.sin(t * 10 + i), 0, 1))
    elif t < s[60] - .02: p.word("I'LL", X - 10, 76, 78, None, t - s[58]); p.big('BLEED', X, 200, 170, b, 720, RED); [p.line([(X - 310 + 124 * i, 280), (X - 310 + 124 * i, 282 + 110 * clamp(b * 2 - .2 * h01(i)))], GOLD, 13) for i in range(6)] if b > .1 else None
    else: p.word('ALL', X - 10, 70, 80, None, t - s[60]); p.big('GOLD', X, 222, 205, g, 800, GOLD, stag=0)


def none(p, t):
    s = S; p.P = BF; X = NONE; w = math.sin(t * 10)
    p.word('NONE', X - 142, 150, 190, BLACK, t - s[62], 300, thick=.12); p.word('OF', X + 70, 160, 84, BLACK, t - s[63]); p.word('THAT', X + 245, 150, 190, BLACK, t - s[64], 215, thick=.12)
    o = dylan(p, X - 150, 880, 590, 1, lean=-10 + 4 * w, arms=((84, 88), (-40, -100)), hd=dict(brow=-.8, look=(1, 0), rot=6 * w, mouth=1 * (w > 0))); p.hand(o['h0'][0] + 26, o['h0'][1] + 10, 74, -78 + 6 * w)


def lap(v, n):
    """A speed near v that brings a band of n repeats back to where it began when the film ends."""
    w = TURN / n; T = round((T1 - T0) * 30) / 30; return round(v * T / w) * w / T
def ground(p, t):
    """Everything the pot wears whatever happens: bands, small animals that never stop, and the colour under each joke."""
    x0, x1 = p.x0, p.x1; W = x1 - x0; p.P = BF; p.rect(x0, p.y0, W, p.y1 - p.y0, BLACK); p.rect(x0, -500, W, 232, CLAY); p.palmettes(-478, 190); p.meander(-296, 40, 34, off=t * lap(60, 34)); p.tongues(-176, 134)
    fr = max(front(t), CUP + 60) if t > S[14] - .02 else CUP - 260
    for a, b, c in ((-9e9, 5380, CLAY), (CUP - 260, min(5380, fr), BLACK), (5380, 6340, CLAY), (6340, 7300, BLACK), (7300, 8920, CLAY), (8920, 9985, SLIP), (9985, 9e9, CLAY)):
        if b > a and b > x0 and a < x1: p.rect(max(a, x0), 20, min(b, x1) - max(a, x0), 864, c)
    p.meander(-42, 64, off=-t * lap(70, 40)); p.meander(882, 60, off=t * lap(70, 40)); p.rect(x0, 942, W, 146, CLAY); w = TURN / 6; o = t * lap(520, 6); i = math.floor((x0 - o) / w) - 1
    while i * w + o < x1 + 200:                                       # the hounds have been after that hare for 2,500 years
        x = i * w + o; p.beast(x, 1084, 190, 1, t * GAIT + i / 3, 'hound'); p.beast(x - 170, 1084, 170, 1, t * GAIT + .4 + i / 3, 'hound'); p.beast(x + 190 + 20 * math.sin(t * 3.168), 1084, 125, 1, t * GAIT * 1.25926 + i / 3, 'hare'); i += 1
    p.scrolls(1090, 60, off=-t * lap(150, 44)); p.rays(1160, 1345)


ALL = ((-700, 700, pedestal, 0, 2.2), (COUCH - 600, CUP + 700, drink, 1.2, 3.75), (CUP - 300, 3330, sensible, 2.2, 4.8), (3330, SLAM + 700, slam, 4.0, 6.3), (PAN - 700, 5380, fried, 5.4, 8.1), (5380, 6340, bands, 7.3, 10.1), (6340, 7300, city, 9.3, 11.5), (7300, 8920, thinking, 10.7, 14.9), (8920, 9985, weeds, 13.9, 17.1), (9985, MIDAS + 700, midas, 16.3, 19.2), (NONE - 700, NONE + 700, none, 18.2, 20))
def draw(p, t):
    ground(p, t)
    for a, b, f, ta, tb in ALL:
        if b > p.x0 and a < p.x1 and ta <= t <= tb: p.c.save(); p.c.new_path(); p.c.rectangle(a, 22, b - a, 862); p.c.clip(); f(p, t); p.c.restore()
    for x in (5380, 6340, 7300, 8920, 9985):
        if p.x0 - 40 < x < p.x1 + 40: ivy(p, x)
    if S[44] - .1 < t < S[48] + .4: read(p, t)
    if HOME + 700 > p.x0 and HOME - 700 < p.x1: pedestal(p, 0., HOME)


def silver(p):
    """What the other one has written on it."""
    p.P = WG; p.rect(-600, -100, 1200, 1400, (255, 255, 255)); p.word('SILVER', -60, 330, 200, BLACK, 9, 520, thick=.12); p.meander(100, 60, fg=BLACK, bg=(255, 255, 255)); p.meander(520, 60, fg=BLACK, bg=(255, 255, 255)); p.tongues(-60, 110, bg=(255, 255, 255)); p.rays(700, 860, bg=(255, 255, 255))


def over(p, t):
    """In front of the pot: chips off the blow, flakes of gold, bits of silver. Screen pixels."""
    p.P = RF; s = S
    def bits(d, x, y, n, v, cols, r, life=.8, g=2600, sd=0):
        if 0 < d < life:
            for i in range(n):
                a = TAU * h01(i * 3 + sd); w = v * (.35 + h01(i + 7 + sd)); q = r * (.4 + 1.3 * h01(i * 5 + sd)) * (1 + 1.3 * d); ro = 700 * d * (h01(i + 2) - .5) + 90 * i
                with p.at(x + math.cos(a) * w * d, y + math.sin(a) * w * d - 260 * d + g * d * d * .5, ro, 1, .35 + .65 * abs(math.cos(d * 13 + i))): p.poly([(-q, -q * .5), (q * .2, -q), (q, q * .1), (q * .1, q)], cols[i % len(cols)], cols[(i + 1) % len(cols)] if len(cols) > 1 else None, 3)
    bits(t - s[21], 640, 1010, 26, 1500, (CLAY, BLACK), 30)
    bits(t + .16, 540, 900, 46, 1900, ((255, 206, 70), (196, 132, 26), (255, 238, 160)), 24, .62, 2400, 5)
    d = t - s[66]
    bits(d, 800, 1020, 60, 2300, ((226, 232, 240), (120, 134, 152), (250, 252, 255)), 27, .40, 2000, 9)
    if 0 < d:
        k = 1 - inn(.22, .34, d); p.word('#$@!', 500, 520, 330 * max(k, .001), (236, 240, 246), d, 800, edge=BLACK, thick=.12, lw=44, stag=.0, each=lambda i, n: (0, 20 * math.sin(d * 40 + i * 2), 9 * math.sin(d * 34 + i * 2), 1)) if k > .02 else None
