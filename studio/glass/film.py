"""Myth of Sisyphus, "I'm not alright ... forget the spice", told by the windows of a cathedral at candle time. One joke a phrase.
Times are seconds from T0. SEQ is the running order, cam() the walk, sky() the weather outside."""
import math
import numpy as np
from . import cast as C, nave as N
from .kit import *

T0, T1 = 55.90, 74.50
DUR = T1 - T0
WORDS = {}                                                         # (word, nth) -> time, from lines.json
MASK = {'Fuck': '#$@!', 'fuck': '#$@!'}

def load(words):
    WORDS.clear(); n = {}
    for w, s in words: k = MASK.get(w, w).strip(',.').upper(); n[k] = n.get(k, 0) + 1; WORDS[k, n[k]] = s
def w(txt, n=1): return txt, WORDS[txt, n]
def at(txt, n=1): return WORDS[txt, n]
def fit(txt, wd): return wd / width(txt, 1.)
def sing(t, *ts):
    """How open the mouth is: a bump on every word it sings."""
    return max([0.] + [math.sin(math.pi * clamp((t - a + .05) / .24)) for a in ts])
def hit(t, a, d=.3): u = (t - a) / d; return 0. if u < 0 or u > 1 else (1 - u) ** 2
SUNG = lambda t: sing(t, *WORDS.values())

def field(g, f, size=118, seed=2, lead=9): g.pane(rect(-20, -20, 1020, 1520), f, size, lead, seed, .22)
def rays(g, cx, cy, n, turn, a, b, lead=9):
    """Sunburst ground, each ray cut again across."""
    for i in range(n):
        for j, (r0, r1) in enumerate(((0, 330), (330, 620), (620, 960), (960, 1500))): u = turn + i * TAU / n; g.pane(wedge(cx, cy, r0, r1, u, u + TAU / n, 5), mix(a if i % 2 else b, (0, 0, 0), .10 * j), None, lead, i * 5 + j, .25)


# ---------- 1  "I'm not alright": he is all left
def s_dylan(g, t):
    t1 = at('ALRIGHT'); j = hit(t, t1, .35)
    field(g, lambda x, y, k: mix(COBALT, VIOLET if (k[0] + k[1]) % 3 else TURQ, .30 + .30 * math.sin(x * .006 + y * .004 + t * 4)))
    for r, n, c, tu in ((372, 24, (GOLD, AMBER), .5), (300, 16, (RUBY, ORANGE), -.7)):
        for i in range(n): a = i * TAU / n + t * tu; g.pane(wedge(500, 640, r - 74, r, a, a + TAU / n, 4), c[i % 2], None, 9, i, .2)
    g.pane(ell(500, 640, 228), CREAM, 84, 9, 3)
    border(g, 'arch', (RUBY, GOLD, RUBY, EMER))
    with g.at(500 + 5 * math.sin(t * 5), 690 + 22 * j, 2.4 * math.sin(t * 3.1), 1.04, 1.04 * (1 - .05 * j)): C.torso(g, t, bottom=980); C.head(g, t, 'sad', SUNG(t) * .9, (math.sin(t * 2) * .3, .2), brow=1.)
    if t > .30:                                                    # it runs down the middle of him
        u = clamp((t - .30) / .32); m = [(500 + 34 * (1 if i % 2 else -1) * (.5 + h1(i, 2)), 210 + i * 86) for i in range(16)]; q = m[:max(2, int(u * 16))]; g.lead(q, 15)
        for i in range(1, len(q) - 1): d = 1 if i % 2 else -1; g.lead([q[i], (q[i][0] + d * 90 * u, q[i][1] + 34), (q[i][0] + d * 130 * u, q[i][1] - 20)], 7)
    g.line([w("I'M"), w('NOT')], 500, 392, 158, GOLD); g.word('ALRIGHT', 500, 1270, fit('ALRIGHT', 850), t1, CREAM)

# ---------- 2  the boulder; the day goes with it
def s_boulder(g, t):
    b, n = at('BOULDER'), at('TONIGHT'); dk = ss(n - .12, n + .22, t); roll = ss(b + .10, n + .1, t)
    day = lambda x, y, k: mix(mix(AMBER, ROSE, clamp(y / 900)), ORANGE, .3 * h1(*k)); ngt = lambda x, y, k: mix(NAVY, COBALT, .35 * h1(*k) + .25 * math.sin(t * 6 + k[0]))
    field(g, lambda x, y, k: mix(day(x, y, k), ngt(x, y, k), ss(0, 1, dk * 2.2 - (x + y * .3) / 1450)))
    X, Y = 790 - 60 * t, 330 + 420 * ss(1.2, n - .1, t) + 700 * ss(n - .15, n + .2, t)
    for i in range(12): a = i * TAU / 12 + t * .8; g.pane(wedge(X, Y, 92, 150 + 14 * math.sin(t * 9 + i * 2), a, a + TAU / 12 * .8, 3), GOLD, None, 7, i)
    g.pane(ell(X, Y, 86), GOLD, 60, 9, 5)
    if dk > 0:
        for i in range(9): g.pane(star(90 + (i * 263) % 860, 250 + (i * 171) % 520, 34 * back(clamp(dk * 1.6 - i * .06)) * (1 + .15 * math.sin(t * 12 + i)) + .1, 4, .34), CREAM, None, 6, i)
        g.pane(smooth([(236, 560 - 120 * dk), (330, 640 - 120 * dk), (300, 760 - 120 * dk), (180, 780 - 120 * dk), (262, 690 - 120 * dk)], 7), CREAM, 80, 9, 4)
    for i in range(3):                                              # clouds in a hurry
        x = (i * 430 + t * 210) % 1400 - 200; y = 250 + i * 118
        for a, q in ((-74, 46), (74, 42), (0, 68)): g.pane(ell(x + a, y - (12 if a == 0 else 0), q, q * .72, 20), mix(CREAM, COBALT, .6 * dk), None, 8, i * 3 + q, .1)
    sl = lambda x: 900 + .52 * x                                    # the hill, down to the right
    g.pane([(-20, sl(-20)), (1020, sl(1020)), (1020, 1520), (-20, 1520)], lambda x, y, k: mix(mix(EMER, LIME, .5 * h1(k[0], k[1])), NAVY, .55 * dk), 100, 12, 6, .3)
    for i in range(9): x = (i * 131 + 40) % 1000; g.pane([(x - 16, sl(x) + 6), (x + 6 * math.sin(t * 7 + i), sl(x) - 52), (x + 18, sl(x) + 10)], LIME, None, 7, i)
    border(g, 'arch', (EMER, GOLD, COBALT, GOLD))
    up = ss(1.1, 2.3, t) - .16 * math.sin(t * 11) * (t < b); r = lerp(205, 262, back(clamp((t - b + .06) / .16))) if t > b - .06 else 205; dn = clamp((t - b - .28) / (n + .28 - b - .28)); bx = 470 - 165 * up + 1180 * dn ** 1.7; by = sl(bx) - r * .90 - 26; rot = -46 * up + dn ** 1.7 * 430
    flat_ = clamp((bx - 520) / 90); fx = bx + r + 74 if flat_ <= 0 else 690.
    if flat_ < 1:
        with g.at(fx, sl(fx) - 196 + 14 * abs(math.sin(t * 13)) * (1 - roll), 6, .66): C.body(g, t, t * 17 * (1 if t < b else -1.4))
        with g.at(fx + 16, sl(fx) - 306 + 8 * math.sin(t * 13), -10 + 6 * math.sin(t * 9), .56): C.head(g, t, 'yell' if t > b else 'flat', .9 if t > b else SUNG(t), (-1, -.2 - .5 * (t > b)), brow=-1 if t < b else 1)
    else:                                                           # flat
        with g.at(fx, sl(fx) - 12, 27, 1.25, .16 + .05 * math.sin(t * 20)): C.head(g, t, 'flat', 0, (0, 0), 1)
        for i in range(5): a = t * 5 + i * TAU / 5; g.pane(star(fx + 160 * math.cos(a), sl(fx) - 150 + 34 * math.sin(a), 30, 5), GOLD, None, 6, i)
    with g.at(bx, by, rot):
        g.pane(ell(0, 0, r) * (1 + .03 * np.sin(np.arange(36) * 2.4))[:, None], lambda x, y, k: mix(SMOKE, (90, 96, 128), h1(k[0], k[1], 3)), 92, 14, 8, .3)
        if t < b - .02:
            for d in (-1, 1): C.eye(g, d * 70, -30, 40, (.6, .4), .4)
            g.paint(smooth([(-60, 80), (0, 60), (60, 80)], 6, False), 13, 1)
    if flat_ < 1 and dn <= 0:
        for d in (0, 30): g.pane(limb([(fx - 14, sl(fx) - 150 + d), (fx - 40, sl(fx) - 200 + d), (bx + r * .97, by + 46 + d)], 42, 34), JACKET, None, 8, 4 + d); g.pane(ell(bx + r * .95, by + 46 + d, 26), SKIN, None, 7, 3)
    g.line([w('I'), w("AIN'T")], 500, 330, 122, CREAM, out=b + .22); g.word('PUSHING', 500, 470, 150, at('PUSHING'), CREAM, out=b + .16); g.line([w('UP'), w('THIS')], 500, 1370, 150, GOLD, out=b + .2)
    with g.at(bx, by, rot + 46): g.word('BOULDER', 0, 44, fit('BOULDER', 520), b, GOLD)
    if t > b + .25: g.word('BY', 260, 350, 130, at('BY'), CREAM); g.word('TONIGHT', 500, 1340, fit('TONIGHT', 850), n, CREAM)

# ---------- 3  an eighth: the rose is a pizza
def s_pizza(g, t):
    e = at('EIGHTH'); cy = 770; g.pane(ell(500, cy, 520, n=60), lambda x, y, k: mix(NAVY, COBALT, .5 + .5 * math.sin(math.hypot(x - 500, y - cy) * .02 - t * 9)), 96, 9, 4)
    border(g, 'rose', (RUBY, GOLD, EMER, GOLD), 50, 78, -60.)
    times = [at('GONNA') - .02, at('GONNA') + .2, at('FINISH'), at('FINISH') + .22, at('OFF'), at('OFF') + .12, at('AN')]; turn = -.35 - 2.6 * (1 - ss(3.2, 3.95, t)) - .22 * t; chew = 0.
    for i in range(8):
        a = turn + i * TAU / 8; last = i == 7; u = 0. if last else clamp((t - times[i]) / .2); chew = max(chew, 0. if last else sing(t, times[i] + .15))
        if u >= 1: continue
        if last and t > e - .06: continue
        m = a + TAU / 16; push = -330 * u * u + 16 * math.sin(t * 8 + i) * (1 - u); k = 1 - .8 * u * u
        with g.at(500 + push * math.cos(m), cy + push * math.sin(m), 0, k):
            slice_(g, a, TAU / 8 * .95, i, t)
    pf = clamp(sum(t > q + .16 for q in times) / 7) * (1 - ss(e + .25, e + .5, t))
    if t > e - .06:                                                # the last eighth is an eighth
        u = back(clamp((t - e + .06) / .18), 2.4); wob = 6 * math.sin(t * 7)
        with g.at(610, 560, wob - 14 * (1 - u), .3 + .7 * u):
            g.pane(limb([(0, 330), (0, 120), (0, -190)], 40), RUBY, 70, 11, 4); g.pane(ell(-72, 338, 98, 70, 30, -.35), RUBY, 70, 12, 3)
            with g.at(6, -190, 64): slice_(g, -TAU / 16, TAU / 8, 7, t, 60, 400)
    with g.at(500 - 175 * ss(e - .1, e + .1, t), cy + 10, 5 * math.sin(t * 6), .60 + .02 * chew): C.head(g, t, 'yell' if chew > .3 and t < e else 'chew', max(chew, .4 * SUNG(t)), (.6 * math.cos(turn), .5 * math.sin(turn)) if t < e else (.9, -.4), 0, 0, cheeks=pf)
    g.word('GONNA', 500, 440, 140, at('GONNA'), CREAM, out=at('OFF') - .2); g.word('FINISH', 500, 1160, 165, at('FINISH'), CREAM, out=at('OFF') - .02); g.line([w('OFF'), w('AN')], 500, 440, 150, CREAM, out=e - .02); g.word('EIGHTH', 500, 1185, fit('EIGHTH', 660), e, CREAM)
def slice_(g, a, da, i, t, r0=120, r1=440):
    p = wedge(0, 0, r0, r1 * .9, a, a + da, 8); g.pane(p, lambda x, y, k: mix(GOLD, ORANGE, .5 * h1(k[0], k[1], i)), 88, 11, 5 + i, .12)
    for k in range(3): g.pane(wedge(0, 0, r1 * .88, r1, a + da * k / 3, a + da * (k + 1) / 3, 5), (196, 104, 36), None, 10, k + i, .25)
    for k, (q, f) in enumerate(((.50, .5), (.74, .26), (.74, .74))): g.pane(ell(r1 * q * math.cos(a + da * f), r1 * q * math.sin(a + da * f), 31 if k else 25), RUBY, None, 8, i * 3 + k, .2)
    q = a + da * .52; g.pane(ell(r1 * .64 * math.cos(q), r1 * .64 * math.sin(q), 24, 12, 14, q), EMER, None, 6, i)

# ---------- 4  a solo, down a pint
def s_pint(g, t):
    s0, p = at('SOLO'), at('PINT'); fr = clamp((t - s0) / (p - s0 + .1)); lv = 1 - .95 * fr; go = clamp((t - s0 + .1) / .1)
    rays(g, 500, 760, 18, t * .9, PLUM, VIOLET); border(g, 'arch', (GOLD, TURQ, GOLD, RUBY))
    for i in range(9):                                              # what he plays
        u = (t * 1.5 + i / 9) % 1; a = -2.6 + i * .27; X, Y = 460 + (180 + 560 * u) * math.cos(a), 900 + (180 + 640 * u) * math.sin(a)
        if go > 0:
            with g.at(X, Y, 20 * math.sin(t * 9 + i), .8 * go): g.pane(ell(-18, 34, 32, 24, 18, -.3), (GOLD, ROSE, TURQ)[i % 3], None, 8, i); g.pane(limb([(8, 34), (8, -20), (8, -62)], 13), (GOLD, ROSE, TURQ)[i % 3], None, 6, i); g.pane([(8, -66), (52, -36), (44, -4), (8, -34)], (GOLD, ROSE, TURQ)[i % 3], None, 6, i)
    sw = 7 * math.sin(t * 13) * go
    with g.at(420, 620, -7 + sw, 1.0): C.torso(g, t, bottom=1050); C.head(g, t, 'yell' if go else 'flat', .5 + .5 * abs(math.sin(t * 15)) if go else SUNG(t), (.7, .3), 1., .75 * go)
    with g.at(470, 1000, -24 + sw * 1.2, 1 + .04 * math.sin(t * 26) * go):
        fr_ = limb([(150, -10), (400, -10), (640, -10)], 62); g.pane(fr_, (124, 58, 20), 80, 10, 8); 
        for i in range(8): g.lead([(200 + i * 52, -42), (200 + i * 52, 22)], 6)
        g.pane(rect(630, -52, 740, 34), RUBY, None, 10, 3)
        for i in range(4): g.pane(ell(652 + i * 24, -66 if i % 2 else 48, 14), GOLD, None, 6, i)
    with g.at(420, 1040, sw * .7, .88):                             # the glass he plays it on
        bw = lambda y: 168 + 44 * (y / 300); q = [(-bw(-300), -330), (bw(-300), -330), (bw(300) * .8, 330), (-bw(300) * .8, 330)]; hw = lambda y: lerp(bw(-300), bw(300) * .8, (y + 330) / 660); g.pane(q, (196, 226, 232), 120, 15, 7, .1); top = 320 - 590 * lv; tilt = 30 * math.sin(t * 13) * go
        if lv > .02:
            g.pane([(-hw(top) + 12, top - tilt), (hw(top) - 12, top + tilt), (hw(320) - 12, 318), (-hw(320) + 12, 318)], lambda x, y, k: mix(AMBER, (214, 104, 8), clamp((y + 300) / 640) * .8 + .2 * h1(*k)), 84, 10, 3, .2)
            for i in range(8): u = (t * 1.3 + i * .37) % 1; Y = 300 - u * (300 - top); g.pane(ell((h1(i, 4) - .5) * 250, Y, 11 + 5 * (i % 3)), GOLD, None, 5, i)
            for i in range(6): g.pane(ell(-hw(top) + 34 + i * (hw(top) * 2 - 68) / 5, top - 16 + (tilt * (i / 2.5 - 1)) + 7 * math.sin(t * 15 + i * 2), 46, 38), CREAM, None, 8, i, .06)
        g.pane(smooth([(hw(-200), -210), (hw(-200) + 130, -190), (hw(0) + 130, 90), (hw(0), 120), (hw(0), 70), (hw(0) + 74, 50), (hw(-100) + 70, -140), (hw(-200), -156)], 5), (196, 226, 232), 80, 11, 9, .1)
        for i in range(5): g.lead([(-34 + i * 17, -330), (-34 + i * 17 + (5 * math.sin(t * 60 + i * 2) if go else 0), 0), (-34 + i * 17, 300)], 5)
    st = 70 * math.sin(t * 26) * go; C.arm(g, (150, 940), (90, 1180), (330, 1060 + st), 70, 62, .9); C.arm(g, (690, 930), (850, 960), (800, 860 + 40 * math.sin(t * 9) * go), 20, 60, .9)
    g.line([w('AND'), w('THEN')], 500, 330, 118, CREAM, out=at('DOWN') - .14); g.word('SOLO', 500, 1390, fit('SOLO', 600), s0, GOLD, wave=12, out=at('A') - .02); g.word('PINT', 500, 1390, fit('PINT', 640), p, CREAM)
    g.line([w('DOWN'), w('A')], 500, 336, 150, CREAM)

# ---------- 5  not dealing
def s_cards(g, t):
    d, a_ = at('DEALING'), at('THAT'); th = ss(d - .05, d + .12, t); field(g, lambda x, y, k: mix(EMER, (4, 78, 60), .5 + .5 * math.sin((x - y) * .008 + t * 6)), 124, 7)
    for r in (520, 420): g.pane(ell(500, 760, r, r * 1.1, 44), (EMER, (8, 104, 74))[r == 420], 130, 10, 5 + r)
    border(g, 'arch', (RUBY, CREAM, NAVY, CREAM))
    def cards(lo, hi):
        for i in range(lo, hi):
            v = t - d + .04 - i * .035; a = i * 2.399 + 1
            if v < 0:
                if i < 7: 
                    with g.at(500 + (i - 3) * 62, 1080 + abs(i - 3) * 14, (i - 3) * 11): C.card(g, 190, i % 4, (RUBY, NAVY)[i % 2], i)
                continue
            q = 1 - math.exp(-v * 3.2); X, Y = 500 + 640 * q * math.cos(a), 900 + 700 * q * math.sin(a) + 260 * v * v
            with g.at(X, Y, i * 40 + v * 260 * (1 if i % 2 else -1), 1.05 * max(.12, abs(math.cos(v * 5 + i))), 1.05): C.card(g, 200, i % 4, (RUBY, NAVY)[i % 2], i)
    cards(9, 18); no = 17 * math.sin(t * 17)
    with g.at(500, 640, 0, 1.): C.torso(g, t, bottom=900)
    with g.at(500 + no, 600, no * .4, 1.): C.head(g, t, 'flat' if t < d else 'yell', SUNG(t), (-no / 17, .1), 1., .15, visor=1.)
    C.arm(g, (210, 1010), lerp2((120, 1210), (70, 900), th), lerp2((380, 1160), (150, 640), th), lerp(60, -20, th), 72, 1.05); C.arm(g, (790, 1010), lerp2((880, 1210), (930, 900), th), lerp2((620, 1160), (850, 640), th), lerp(-60, 20, th), 72, 1.05); cards(0, 9)
    g.line([('I', at('I', 2)), w("AIN'T", 2)], 500, 320, 124, CREAM, out=at('WITH') - .1); g.word('DEALING', 500, 1290, fit('DEALING', 850), d, GOLD, out=a_ - .16); g.line([w('WITH'), w('ALL')], 500, 330, 140, CREAM)
    if t > a_ - .14:                                                # all that
        for i in range(26):
            v = t - a_ + .14 - h1(i, 3) * .10; y = min(1480 - (i // 5) * 120, 5600 * v * v - 200) if v > 0 else -500
            with g.at(80 + (i % 5) * 210 + 60 * h1(i, 5), y, 60 * h1(i, 6) - 30, 1.15): C.card(g, 210, i % 4, (RUBY, NAVY)[i % 2], i)
        g.word('THAT', 500, 1240, fit('THAT', 800), a_, GOLD)
def lerp2(p, q, u): return lerp(p[0], q[0], u), lerp(p[1], q[1], u)

# ---------- 6  dice: snake eyes
EYE_AT = (300, 765)
def s_dice(g, t):
    d = at('DICE'); rays(g, 500, 800, 16, -t * 1.6, NAVY, COBALT); border(g, 'arch', (VIOLET, GOLD, RUBY, GOLD))
    for i in range(10): a = i * 2.4 + t * 1.4; r = 250 + 230 * h1(i, 3); g.pane(star(500 + r * math.cos(a), 760 + r * 1.2 * math.sin(a), 54, 5, .45, t * 5 + i), GOLD, None, 7, i)
    u = clamp((t - 8.55) / (d - 8.55)); e = 1 - (1 - u) ** 1.5; lk = (.9 * math.sin((t - d) * 9), .2) if t > d else (0, 0); big = 1 if t < d + .08 else 1.5
    for k, col in ((0, RUBY), (1, EMER)):
        s = 1 if k else -1; X = 500 + s * 205 + s * 520 * (1 - e) * math.cos(u * 7); Y = 770 - (440 * abs(math.sin(u * math.pi * 2.5)) * (1 - u)) + 14 * hit(t, d, .3) * 3; R = C.rotm((1 - e) * (9 + k), (1 - e) * -8 * s, (1 - e) * 5 * s) @ C.rotm(.0, -s * .16, 0)
        C.die(g, X, Y, 176 * (1 + .12 * hit(t, d, .25)), R, col, (lk, big) if t > d - .05 else None)
    if t > d + .02:                                                 # a snake after all
        v = back(clamp((t - d - .02) / .14)); g.pane(smooth([(500 - 300 * v, 950), (500, 990 + 20 * v), (500 + 300 * v, 950), (500 + 150 * v, 1110), (500, 1150), (500 - 150 * v, 1110)], 8), LIME, 80, 12, 4); z = 60 * v + 30 * math.sin(t * 30); g.pane([(482, 1060), (518, 1060), (518, 1060 + z), (570, 1120 + z), (500, 1092 + z), (430, 1120 + z), (482, 1060 + z)], RUBY, None, 9, 6)
    g.line([w('ROLLING'), w('LIKE')], 500, 336, 128, CREAM, out=d - .1, wave=10); g.line([w('WE'), w("PLAYIN'")], 500, 1300, 150, CREAM, out=d - .12, wave=10); g.word('DICE', 500, 1370, fit('DICE', 620), d, GOLD)

# ---------- 7  #$@! a cookie; more
def s_cookie(g, t):
    f, c_, gi, m = at('#$@!'), at('COOKIE'), at('GIVE'), at('MORE'); rays(g, 500, 800, 16, t * 1.3, (190, 60, 90), (240, 130, 60)); border(g, 'arch', (TURQ, CREAM, RUBY, CREAM)); gone = t > at('ME') + .02
    op = clamp((t - m + .08) / .12); z = lerp(1.0, 1.42, back(op)); ch = sing(t, c_ + .02, gi + .02, at('ME') + .02)
    with g.at(500, 690 + 60 * op, 3 * math.sin(t * 12), z): C.torso(g, t, bottom=800); C.head(g, t, 'huge' if op else 'yell' if ch > .4 else 'chew', op if op else max(ch, .3), (0, -.8 * op), 1 if op else 0, 0, cheeks=.0 if op else .4 + .5 * gone)
    bites = [b for b, q in (((.72, -.80, .52), c_ + .04), ((-.62, -.86, .60), gi + .04)) if t > q]
    if not gone:
        r = 372; cr = lerp(1.0, .86, ss(10.8, 11.2, t)); C.cookie(g, 500, 770 + 14 * math.sin(t * 9), r * cr, 0, bites, 3)
        for s in (-1, 1): C.arm(g, (500 + s * 290, 1300), (500 + s * 420, 1180), (500 + s * 318 * cr, 930), -s * 58, 70, 1.05)
    for q in (c_ + .04, gi + .04, at('ME') + .02):                  # crumbs
        for i in range(12): v = t - q; a = i * 2.4; X, Y = 500 + 760 * v * math.cos(a), 700 + 760 * v * math.sin(a) + 1500 * v * v; v > 0 and v < .5 and g.pane(ell(X, Y, 20, 16, 7, i), (190, 104, 36), None, 6, i)
    if t < m - .1: g.word('#$@!', 500, 372, fit('#$@!', 500), f, RUBY, out=gi - .1); g.word('A', 170, 1330, 150, at('A', 2), CREAM, out=gi - .2); g.word('COOKIE', 560, 1330, fit('COOKIE', 600), c_, GOLD, out=gi - .2); g.line([w('GIVE'), w('ME')], 500, 1330, 210, CREAM)
    if op > 0:
        for i in range(16):
            u = ((t - m) * 1.9 + i / 16 + .3) % 1; a = -math.pi * (.08 + .84 * h1(i, 5)); r = 900 * (1 - u) ** 1.2; X, Y = 500 + r * math.cos(a), 890 + r * 1.1 * math.sin(a); C.cookie(g, X, Y, 92 * (.45 + .55 * (1 - u)), t * 300 + i * 50, (), i, 5)
        g.word('MORE', 500, 1330, fit('MORE', 800), m, GOLD)

# ---------- 8  like the mice
def s_mouse(g, t):
    a, b = at('MICE'), at('MICE', 2); field(g, lambda x, y, k: mix(VIOLET, ROSE if (k[0] + k[1]) % 4 == 0 else PLUM, .5 + .4 * math.sin(t * 8 + x * .01)), 120, 9); g.pane(ell(500, 660, 400, 400, 40), GOLD, 110, 11, 4); g.pane(ell(500, 660, 330, 330, 40), AMBER, 100, 9, 6); border(g, 'arch', (GOLD, ROSE, GOLD, VIOLET)); m = clamp((t - a + .1) / .2) if t < b - .5 else 1.
    if t < b - .56:
        with g.at(500, 760, 4 * math.sin(t * 11), .98): C.torso(g, t, bottom=900); C.head(g, t, 'chew', SUNG(t) + .2, (math.sin(t * 14) * .8, .3), 0, 0, mix(SKIN, (170, 150, 140), .6 * m), mouse=m)
        g.line([("I'M", at("I'M", 2)), ('LIKE', at('LIKE', 2)), ('THE', TH[0])], 500, 330, 112, CREAM); g.word('MICE', 500, 1330, fit('MICE', 640), a, CREAM)
    else:
        with g.at(500, 700, 5 * math.sin(t * 15), 1.12): C.mouse(g, t, (math.sin(t * 10), .2))
        for s in (-1, 1): g.pane(ell(500 + s * 90, 960 + 16 * math.sin(t * 30) * s, 40, 32), ROSE, None, 8, 3)
        C.cookie(g, 500, 1000 + 10 * math.sin(t * 30), 74, t * 90, ((.7, -.7, .5),), 5, 5)
        g.line([("I'M", at("I'M", 3)), ('LIKE', at('LIKE', 3)), ('THE', TH[1])], 500, 330, 112, CREAM); g.word('MICE', 500, 1370, fit('MICE', 800), b, CREAM)
TH = [0, 0, 0, 0]                                                   # the four "the"
def s_mice(g, t):                                                   # every other window, once
    field(g, lambda x, y, k: mix(TURQ, COBALT, h1(*k)), 120, 5); g.pane(ell(500, 660, 380, 380, 40), GOLD, 110, 11, 4); border(g, 'arch', (GOLD, EMER, GOLD, RUBY))
    with g.at(500, 720, 0, 1.2): C.mouse(g, 1.3, (0, .2), curl=False)
    g.word('MICE', 500, 1400, 320, -9, CREAM)
def s_orn(g, t):
    for i in range(12):
        for j in range(5): g.pane(wedge(500, 770, j * 190, j * 190 + 190, i * TAU / 12, (i + 1) * TAU / 12, 5), (COBALT, RUBY, GOLD, EMER, VIOLET)[(j + (i % 2) * 2) % 5], None, 10, i * 7 + j, .3)
    for i in range(12): a = (i + .5) * TAU / 12; g.pane(ell(500 + 285 * math.cos(a), 770 + 285 * math.sin(a), 48), CREAM, None, 9, i)
    border(g, 'arch', (RUBY, GOLD, COBALT, GOLD))

# ---------- 9  sushi, never mind the rice
def s_sushi(g, t):
    f, r = at('#$@!', 2), at('RICE'); lift = back(clamp((t - f + .06) / .2), 1.2); go = clamp((t - r + .07) / .5); kick = ss(r - .22, r - .05, t)
    field(g, lambda x, y, k: mix(TURQ, NAVY, .35 + .35 * math.sin(x * .01 + t * 5)), 130, 3)
    for j in range(5, -1, -1):
        for i in range(7):
            X, Y = i * 170 + (j % 2) * 85 - 20, 1520 - j * 74 + 10 * math.sin(t * 6 + i + j)
            for q, c in ((94, COBALT), (62, TURQ), (30, CREAM)): g.pane(ell(X, Y, q, n=20), c, None, 7, i + j + q)
    border(g, 'arch', (RUBY, CREAM, RUBY, GOLD)); b = 12 * math.sin(t * 10); en = back(clamp((t - at('SUSHI') + .3) / .3), 1.4); y0 = 900 - 900 * (1 - en)
    if go <= 0:
        with g.at(500, y0 + 40, 0, 1, 1 + .03 * math.sin(t * 13)):
            g.pane(smooth([(-330, -80), (0, -118), (330, -80), (352, 60), (300, 150), (0, 168), (-300, 150), (-352, 60)], 7), CREAM, 48, 11, 9, .10, 1.4)
            for d in (-1, 1): C.eye(g, d * 92, 14, 40, (d * -.2, -.9 if lift > .2 else 0))
            C.mouth(g, 'sad' if lift > .2 else 'grin', .5 + .5 * lift, 80)
    else:
        for i in range(110): v = t - r + .07; a = (h1(i, 1) - .35) * 2.7 - .9; q = 700 + 1500 * h1(i, 2); X, Y = 500 + (h1(i, 3) - .5) * 600 + q * v * math.cos(a), 940 + (h1(i, 4) - .5) * 240 + q * v * math.sin(a) + 1300 * v * v; g.pane(ell(X, Y, 36, 18, 12, i + v * 9), CREAM, None, 7, i, .1)
    if kick > 0:                                                    # his boot
        X = -420 + 640 * kick + 160 * go; g.pane(limb([(X - 420, 1180), (X - 160, 1080), (X + 40, 990)], 130, 104), (44, 72, 160), 90, 11, 5); g.pane(smooth([(X - 10, 900), (X + 70, 900), (X + 130, 960), (X + 230, 960), (X + 250, 1050), (X + 20, 1070), (X - 30, 1000)], 6), RUBY, 70, 11, 6)
    ly = y0 - 90 - 215 * lift + b * lift
    with g.at(500 + 20 * lift, ly, -7 * lift + 3 * math.sin(t * 9) * lift, 1.0):
        g.pane(smooth([(-380, 0), (-220, -82), (120, -92), (370, -30), (384, 46), (200, 32), (-60, 44), (-340, 70)], 7), lambda x, y, k: mix(ORANGE, (255, 92, 70), h1(k[0], k[1], 4)), 82, 13, 3, .15)
        for i in range(6): g.lead(smooth([(-280 + i * 104, 48), (-240 + i * 104, -20), (-260 + i * 104, -72)], 5, False), 5); g.paint(smooth([(-250 + i * 104, 46), (-210 + i * 104, -20), (-230 + i * 104, -76)], 5, False), 13, .75, (255, 226, 200))
        if t > f - .2:
            o = 420 * (1 - clamp((t - f + .2) / .14))
            for s in (-1, 1): g.pane(limb([(60, s * 46 - o), (360, -170 + s * 40 - o), (760, -420 + s * 34 - o)], 26, 44), RUBY, 120, 9, 5 + s)
    g.word('EATING', 500, 336, 130, at('EATING'), CREAM, out=f - .1); g.word('SUSHI', 500, 1310, fit('SUSHI', 780), at('SUSHI'), GOLD, out=f - .02); g.line([w('#$@!', 2), ('THE', TH[2])], 500, 350, 160, RUBY)
    if t > r - .1: g.word('RICE', 500, 1330, fit('RICE', 740), r, CREAM)

# ---------- 10  raw fish
def s_fish(g, t):
    a, f = at('RAW'), at('FISH'); field(g, lambda x, y, k: mix(TURQ, NAVY, clamp(y / 1300) * .9 + .12 * math.sin(t * 9 + x * .012)), 128, 5)
    for j in range(5): Y = 1010 + j * 104; g.pane(np.concatenate([np.stack([np.linspace(-20, 1020, 30), Y + 40 * np.sin(np.linspace(0, 16, 30) + t * (6 + j) * (1 if j % 2 else -1))], 1), [(1020, 1520), (-20, 1520)]]), (TURQ, COBALT, (90, 200, 220), COBALT, NAVY)[j], 104, 11, 3 + j)
    border(g, 'arch', (CREAM, COBALT, CREAM, TURQ)); u = clamp((t - a + .12) / .3); x = lerp(-300, 560, back(u, 1.)) + 1900 * max(0, t - at('EATING', 2) + .12) ** 1.5 * 2.2; y = 800 - 60 * math.sin(clamp((t - a + .1) / .9) * math.pi)
    for i in range(14): v = (t * 1.5 + i * .31) % 1; g.pane(ell(500 + (h1(i, 1) - .5) * 900, 1050 - 620 * v, 15 + 20 * h1(i, 2)), (200, 240, 250), None, 7, i)
    with g.at(x, y, -10 + 14 * clamp((t - a) / .9), .90): C.fish(g, t, 420, .35 + .65 * sing(t, a + .05, a + .2, f + .05, f + .2))
    g.word('RAW', 500, 420, fit('RAW', 560), a, RUBY, wave=10); g.word('FISH', 500, 1330, fit('FISH', 740), f, CREAM)

# ---------- 11, 12  wasabi; forget the spice
def s_wasabi(g, t):
    wa, fo, sp = at('WASABI'), at('FORGET'), at('SPICE'); hot = ss(wa + .40, fo + .12, t); gr = clamp((t - wa - .02) / .26); fl = clamp((t - sp + .08) / .16)
    rays(g, 500, 740, 16, t * (.8 + 1.5 * hot), mix((60, 150, 60), RUBY, hot), mix((130, 190, 50), ORANGE, hot)); border(g, 'arch', (EMER, GOLD, RUBY, GOLD)); sh = 16 * hot * math.sin(t * 70)
    if hot > .2:                                                    # steam
        for s in (-1, 1):
            for i in range(6): v = (t * 2.4 + i / 6) % 1; g.pane(ell(500 + s * (190 + 330 * v), 690 - 170 * v + 20 * math.sin(i + t * 9), 30 + 62 * v), CREAM, None, 8, i, .1)
    with g.at(500 + sh, 700, 2 * math.sin(t * 9), 1.06 + .06 * hot): C.torso(g, t, bottom=900); C.head(g, t, 'huge' if fl else 'yell', max(fl, sing(t, wa - .02, at('EATING', 2)), .8 * hot * (.6 + .4 * math.sin(t * 40))), (0, -.6 * hot), 1 if hot > .3 else 0, 0, SKIN, (mix((110, 196, 40), (232, 26, 22), hot), gr * 1.02), cheeks=.5 * gr * (1 - hot))
    if t < wa + .1:                                                 # down it goes
        u = ss(16.7, wa + .04, t); X, Y = lerp(1000, 520, u), lerp(480, 800, u)
        for s in (-1, 1): g.pane(limb([(X, Y + s * 20), (X + 260, Y - 90 + s * 30), (X + 560, Y - 200 + s * 40)], 22, 40), RUBY, 110, 8, 4 + s)
        g.pane(smooth([(X - 100, Y + 40), (X - 70, Y - 50), (X, Y - 92), (X + 74, Y - 40), (X + 96, Y + 44), (X, Y + 74)], 6), LIME, 56, 11, 5)
    if fl > 0:                                                      # out it comes
        for i in range(26):
            a = math.pi * (.5 + (h1(i, 1) - .5) * 1.7); r = 1150 * back(fl, .6) * (.45 + .55 * h1(i, 2)); X, Y = 500 + sh, 830; q = .13 + .1 * h1(i, 3); wv = .16 * math.sin(t * 40 + i); g.pane(smooth([(X + 30 * math.cos(a), Y + 30 * math.sin(a)), (X + r * .5 * math.cos(a - q), Y + r * .5 * math.sin(a - q)), (X + r * math.cos(a + wv), Y + r * math.sin(a + wv)), (X + r * .5 * math.cos(a + q), Y + r * .5 * math.sin(a + q))], 6), (RUBY, ORANGE, AMBER, GOLD, ORANGE)[int(5 * (i / 26))], 110, 10, i)
    g.line([w('EATING', 2)], 500, 330, 124, CREAM, out=fo - .12); g.word('WASABI', 500, 1340, fit('WASABI', 850), wa, LIME, out=fo - .1); g.line([w('FORGET'), ('THE', TH[3])], 500, 340, 136, CREAM, out=sp + .02); g.word('SPICE', 500, 1300, fit('SPICE', 800), sp, CREAM)


# ---------- the running order
SEQ = dict(dylan=s_dylan, boulder=s_boulder, pizza=s_pizza, pint=s_pint, cards=s_cards, dice=s_dice, cookie=s_cookie, mouse=s_mouse, sushi=s_sushi, fish=s_fish, wasabi=s_wasabi)
#        slot, from, to, design, how it leaves, when, how long
PLAN = [(0, -1, 1.30, 'dylan', 'fall', .80, .52), (0, .80, 3.85, 'boulder', None, 9, 0), (1, 3.25, 5.75, 'pizza', None, 9, 0), (2, 5.2, 7.40, 'pint', 'smash', 6.98, .60), (2, 6.98, 9.3, 'cards', None, 9, 0), (3, 8.75, 10.76, 'dice', None, 99, 0),
        (4, 10.76, 12.80, 'cookie', 'flip', 12.40, .34), (4, 12.40, 14.6, 'mouse', None, 99, 0), (5, 13.0, 14.42, 'mice', 'flip', 14.02, .36), (5, 14.02, 16.2, 'sushi', 'flip', 15.84, .30), (5, 15.84, 17.1, 'fish', None, 99, 0),
        (6, 16.5, 18.6, 'wasabi', 'burst', 18.20, .39), (6, 18.20, 99, 'dylan2', None, 99, 0)]
OPENINGS = {k: 'rose' if k in (1, 7) else 'arch' for k in range(-2, 9)}
STATIC = dict(orn=0, mice=1)
SHARDS = {}

def draw(name, t):
    g = Glass(t, N.TW / W)
    if name == 'orn': s_orn(g, 0)
    elif name == 'mice': s_mice(g, 0)
    elif name == 'runner': C.runner(g)
    elif name == 'dylan2': g.t = t - DUR; s_dylan(g, t - DUR)
    else: SEQ[name](g, t)
    return g.array()

def rot3(ax, a):
    ax = np.asarray(ax, float); ax = ax / np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K

def change(kind, how, slot, la, lb, v, d):
    """The panes of one window on their way from design la to lb, v seconds in."""
    if kind not in SHARDS: SHARDS[kind] = N.shards(kind)
    out = []
    for i, (c, p) in enumerate(SHARDS[kind]):
        r1, r2, r3 = h1(i, 1), h1(i, 2), h1(i, 3); x, y = (c[0] - 500) / 1000, (750 - c[1]) / 1000; F = lambda l, M=None, off=(0, 0, 0), lo=0.: out.append(N._fan(p, slot, l, M, off, lo))
        if how == 'flip' or (how == 'fall' and c[0] < 500 + 40 * (r1 - .5)):
            st = (.26 + .10 * (500 - c[0]) / 500 if how == 'fall' else .55 * d * clamp(math.hypot(x, y) / .85)); a = math.pi * ss(0, .17, v - st); M = rot3((r1 - .5, 1, 0), a if a < math.pi / 2 else a - math.pi); F(la if a < math.pi / 2 else lb, M, (0, 0, .10 * math.sin(a)))
        elif how == 'fall':                                         # his right half leaves
            s = v - .16 * r2 - .10 * (1 - c[1] / 1500)
            if s < 0: F(la)
            else:
                if .16 < s: F(lb, rot3((r1 - .5, 1, 0), math.pi / 2 * (1 - back((s - .16) / .16, 1.5))))
                F(la, rot3((r1 - .5, r2 - .5, r3 - .5), s * (5 + 7 * r3)), ((.25 * r1 + .05) * s, .10 * s - 4.4 * s * s, .02 + (.7 + .9 * r2) * s), clamp(s * 5))
        elif how == 'smash':                                        # one layer breaks away, the next was behind it
            F(lb); s = max(0, v - .05 * math.hypot(x, y)); F(la, rot3((r1 - .5, r2 - .5, r3 - .5), s * (4 + 9 * r3)), ((1.7 * x + (r1 - .5)) * s * 1.5, (1.5 * y + (r2 - .4)) * s * 1.5 - 2.6 * s * s, .004 + (1.4 + 1.8 * r3) * s), clamp(s * 5))
        else:                                                       # burst, and back together as frame one
            u = clamp((v - .03 * r1) / (d - .05)); k = math.sin(math.pi * u ** .8); M = rot3((r1 - .5, r2 - .5, .3 * (r3 - .5)), math.tau * u * (1 if r1 > .5 else -1)); F(la if u < .42 else lb, M, ((.9 * x + .3 * (r1 - .5)) * k, (.8 * y + .3 * (r2 - .5)) * k, .55 * k * (.4 + r3)), clamp(k * 2) * .9)
    return np.concatenate(out)

# ---------- light, camera
KEY = lambda ks, t: next((tuple(lerp(a, b, ss(p, q, t)) for a, b in zip(A, B)) for (p, A), (q, B) in zip(ks, ks[1:]) if p <= t <= q), ks[-1][1])
def sky(t):
    D = (1.02, .92, .76); return KEY([(-1, D), (1.1, D), (1.5, (1.1, .84, .56)), (2.6, (1.1, .74, .46)), (3.15, (1., .62, .42)), (3.42, (.42, .56, .98)), (3.55, (.5, .62, 1.)), (3.9, (1.1, .95, .74)), (5.3, (1.05, .9, .7)), (5.7, (1.15, .92, .62)), (6.9, (1.1, .9, .7)), (7.2, (.95, 1.02, .9)), (8.8, (.95, 1., .9)), (9.2, (1.0, .92, 1.1)), (10.6, (1., .9, 1.05)), (10.8, (1.12, .92, .7)), (12.2, (1.12, .92, .7)), (12.6, (.98, .9, 1.)), (14.0, (1., .92, .92)), (14.3, (.98, 1.04, 1.)), (15.8, (1., 1.04, 1.)), (16.1, (.84, 1.04, 1.14)), (16.7, (.84, 1.02, 1.)), (17., (.92, 1.1, .7)), (17.6, (1.2, .8, .52)), (18.1, (1.35, .82, .5)), (18.3, (1.35, .9, .6)), (18.58, D), (99, D)], t)
BASE = (0., .75, 1.74, 0., 0., 0.)
def st(slot, t, a, b, z0, z1, x0=0., x1=0., y0=0., y1=0., yaw0=0., yaw1=0., rol0=0., rol1=0., pit0=0., pit1=0.):
    u = clamp((t - a) / (b - a)); return np.array([slot * N.PITCH + lerp(x0, x1, u) + .012 * math.sin(t * 2.2), BASE[1] + lerp(y0, y1, u) + .008 * math.sin(t * 2.9), lerp(z0, z1, u), lerp(yaw0, yaw1, u), lerp(pit0, pit1, u), lerp(rol0, rol1, u)])
EY = ((EYE_AT[0] - 500) / 1000, (1500 - EYE_AT[1]) / 1000)
def cam(t):
    S = [(-9, 0, lambda: st(0, t, 0, .8, 1.70, 1.52, rol0=0, rol1=1.2)), (.80, .30, lambda: st(0, t, .8, 3.3, 1.92, 1.62, -.05, .06, .0, .0, 3, -3, -2, 2)), (3.34, .42, lambda: st(1, t, 3.4, 5.4, 1.86, 1.50, -.03, .02, .0, .03, -3, 2, -5, 3)), (5.28, .36, lambda: st(2, t, 5.3, 7., 1.84, 1.60, -.05, .03, .02, -.02, 4, -2, 3, -3)),
         (6.96, .16, lambda: st(2, t, 7., 8.9, 1.98, 1.66, .05, -.03, 0, 0, -4, 3, -2, 2)), (8.80, .40, lambda: st(3, t, 8.9, 10.5, 1.90, 1.62, .06, -.02, 0, 0, 5, 0, 4, 0))]
    if t < 10.76:
        p = S[0][2]()
        for a, d, f in S[1:]:
            if t > a: p = p + (f() - p) * ss(a, a + d, t)
        u = clamp((t - 10.52) / .24); u = u ** 2.4; p = p + (np.array([3 * N.PITCH + EY[0], EY[1], .055, 0, 0, 26.]) - p) * u; return p
    S = [(-9, 0, lambda: st(4, t, 10.8, 12.3, 1.84, 1.62, .03, -.03, .0, .0, -3, 3, 2, -2)), (12.05, .16, lambda: st(4, t, 12., 13.2, 1.50, 1.74, 0, 0, .04, .0, 0, 3, -3, 2)), (13.22, .46, lambda: st(4, t, 13.2, 14.1, 3.25, 2.80, -.2, .25,   .32, .26, 10, -4, -3, 1, -1, -1)), (13.98, .40, lambda: st(5, t, 14., 15.8, 1.94, 1.64, -.05, .03, .0, .0, 4, -3, 2, -2)),
         (15.80, .20, lambda: st(5, t, 15.8, 16.7, 1.80, 1.66, -.06, .05, 0, 0, -4, 3, -3, 2)), (16.62, .34, lambda: st(6, t, 16.7, 18.1, 1.90, 1.52, -.04, 0, .0, .0, 4, 0, 2, 0)), (18.08, .20, lambda: st(6, t, 18., 18.4, 1.95, 1.95)), (18.28, .32, lambda: st(6, t - DUR, 0, .8, 1.70, 1.52))]
    p = S[0][2]()
    for a, d, f in S[1:]:
        if t > a: p = p + (f() - p) * ss(a, a + d, t)
    u = (1 - clamp((t - 10.76) / .40)) ** 3; return p + (np.array([4 * N.PITCH, .73, .05, 0, 0, -30.]) - p) * u
BIG = [('ALRIGHT', 1), ('BOULDER', 1), ('TONIGHT', 1), ('EIGHTH', 1), ('SOLO', 1), ('PINT', 1), ('DEALING', 1), ('THAT', 1), ('DICE', 1), ('MORE', 1), ('MICE', 1), ('RICE', 1), ('RAW', 1), ('FISH', 1), ('WASABI', 1), ('SPICE', 1)]
def shake(t):
    k = sum(hit(t, at(*b), .28) for b in BIG); return np.array([.010 * k * math.sin(t * 71), .013 * k * math.cos(t * 83), -.045 * k, 0, 0, .7 * k * math.sin(t * 57)])


def runners(t):
    """The rest of the family, along the floor."""
    if not 13.15 < t < 14.6: return None
    out = []
    for i in range(11):
        x = 4 * N.PITCH - .75 + (t - 13.15) * 2.0 - i * .27 + .1 * h1(i, 1); z = .78 + .34 * h1(i, 2); h = abs(math.sin(t * 15 + i * 1.3)); s_ = .24 + .06 * h1(i, 3); r = .22 * math.cos(t * 15 + i * 1.3); y = N.FLOOR + .24 * s_ + .05 * h
        for j, k in enumerate(('tail', 'a', 'b', 'body', 'ear')): out.append(N.cut(C.RUNNER[k], 6, (x, y, z + .002 * j), s_, r))
    return np.concatenate(out)


class Film:
    def __init__(s):
        s.n = N.Nave(OPENINGS); s.n.paint(0, draw('orn', 0)); s.n.paint(1, draw('mice', 0)); s.n.paint(6, draw('runner', 0)); fan = {}
        for k in OPENINGS: fan[k] = lambda l, k=k: np.concatenate([N.flat(OPENINGS[k], k, l), N.oculus(k, 0)])
        s.fan = fan
    def frame(s, i, fps=30):
        t = i / fps; meshes, sm = {}, {}; layer = 2; cx = cam(t)[0]; far = cam(t)[2] > 2.2
        for k in OPENINGS:
            if abs(k * N.PITCH - cx) < (4.5 if far else 2.4): l = 1 if 13. < t < 14.8 and k != 4 and OPENINGS[k] == 'arch' else 0; meshes[k] = s.fan[k](l), l; sm[k] = l
        L = {}
        for slot, a, b, name, how, w0, d in PLAN:
            if not a <= t < b or abs(slot * N.PITCH - cx) > 2.6: continue
            if name == 'mice': l = 1
            else: l = layer; layer += 1; s.n.paint(l, draw(name, t))
            L.setdefault(slot, []).append((name, how, w0, d, l))
        ll = 5; hf = any(len(v) > 1 and v[0][1] == 'flip' for v in L.values())
        for slot, v in L.items():
            name, how, w0, d, l = v[0]
            if len(v) == 1: meshes[slot] = s.fan[slot](l), l; sm[slot] = l
            elif t >= w0 + d and how in ('flip', 'fall', 'burst') and not (how == 'fall' and t < w0 + .5): meshes[slot] = s.fan[slot](v[1][4]), v[1][4]; sm[slot] = v[1][4]
            else: meshes[slot] = np.concatenate([change(OPENINGS[slot], how, slot, l, v[1][4], t - w0, d), N.oculus(slot, 0)]), ll; sm[slot] = ll; ll -= 1
        ex = runners(t); p0, p1 = cam(t - .3 / fps), cam(t + .3 / fps); mv = abs(p1[0] - p0[0]) * 1.6 + abs(p1[2] - p0[2]) * .7; n = 1 if mv < .02 else 4 if mv < .06 else 7; im = 0.
        for j in range(n):
            c = (cam(t) if n == 1 else p0 + (p1 - p0) * (j + .5) / n) + shake(t); im = im + s.n.render(t, (*c, N.F), sm, meshes, sky(t), extra=ex, again=j > 0, hole=.40 if hf else 1. if t < 9 else .62, exp=.62 + .22 * clamp((c[2] - 2.) / 1.), airk=.16 + .34 * clamp((c[2] - 1.9) / 1.2)).astype(np.float32)
        return np.clip(im / n + .5 * (n > 1), 0, 255).astype(np.uint8)
