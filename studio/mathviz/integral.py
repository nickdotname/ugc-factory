"""Math In Time: "how do you measure the area of a curved shape?" The shape and the question are on screen from
frame 0; left-endpoint Riemann rectangles land on the beat and double, with the area and the error (computed: it
quarters with each doubling, 0.1667 -> 0.0417 -> ... ) under them, then melt into the true area; the answer, 20/3.
python studio/mathviz/integral.py out.mp4 [--seed N] [--beats 44|24] [--frames a,b,c]

24 beats (kit.short()): the question on frame 0, four rectangles one a beat, then doubling every beat, the melt, the
integral written once and its value counted up, and the answer in words; the antiderivative steps (what the 44-beat
scene spends beats 28-40 on) are left out, since the question is what an integral IS. Loops into frame 0."""
import sys, os, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

SLUG, B0, SEED = conf('full-ride', 192)
ST = Style(SEED)
SHORT = short(); Q = lambda long, brief: brief if SHORT else long      # a cue in beats: the 44-beat value, the 24-beat value
CL = Clock(SLUG, B0, Q(44, 24), loop=SHORT)
# the question fades; the first four rectangles (one a beat); n -> infinity; the derivation; the count-up; the answer in words
TITLE, R4, INF, DER, CNT, RES = Q(3.8, 2.4), Q(12, 7), Q(24, 16), Q(28, 18), Q(36, 19), Q(40, 20.5)
DOUBLE = [(R4 + 4, 8), (R4 + Q(6, 5), 16), (R4 + Q(8, 6), 32), (R4 + Q(10, 7), 64)]   # when each doubling lands: every bar, or every beat
CREDIT = credit(SLUG)

f = lambda x: 1 + x - x * x / 4                 # a hill: 1 at both ends, 2 at the top
A_, B_ = 0.0, 4.0; EXACT = 20 / 3
def left_sum(n): dx = (B_ - A_) / n; return sum(f(A_ + j * dx) for j in range(n)) * dx
OX, OY, SX, SY = 150, 1010, 195, 215
X = lambda x: OX + x * SX; Y = lambda y: OY - y * SY
XS = np.linspace(A_, B_, 400)
CURVE = np.stack([X(XS), Y(f(XS))], 1)
REGION = np.concatenate([CURVE, [[X(B_), Y(0)], [X(A_), Y(0)]]])
BG = background(ST)
FONT = FONTS[ST.font]
def mix(c1, c2, t): return tuple(int(a * (1 - t) + b * t) for a, b in zip(c1, c2))
HITS = {INF: 1.0, Q(30, 17): 0.5, Q(36, 19): 1.0, Q(42, 22): 0.6}
HITS.update({b: 0.3 for b in CL.snare_beats if INF <= b < INF + Q(4, 2) or CNT <= b < CNT + Q(4, 2)})
SETTLE = CNT + Q(1.5, 1.2)                      # when the count-up reaches 20/3

def frame(i):
    k = CL.beat(i); kick = float(CL.kick[i])
    c = BG.copy()
    poly(c, [(X(-0.3), OY), (X(4.5), OY)], ST.muted, 4)          # the shape is on screen from frame 0: the hook asks about it
    poly(c, [(OX, Y(-0.15)), (OX, Y(2.45))], ST.muted, 4)
    for xv in range(1, 5): poly(c, [(X(xv), OY - 10), (X(xv), OY + 10)], ST.muted, 3)
    n_now = n_drop = 0
    if R4 <= k < R4 + 4: n_now, n_drop = 4, int(k - R4) + 1
    elif k >= R4 + 4 and k < INF + 2: n_now = next(n for b, n in reversed(DOUBLE) if k >= b)
    smooth = ease_out((k - INF) / Q(2.5, 1.5))
    if k < R4 + 0.5: fill(c, REGION, ST.d, 0.30 * (1 + 0.3 * kick) * (1 - ease_out((k - R4) / 0.5)))
    if n_now and smooth < 1:
        dx = (B_ - A_) / n_now; rects = range(n_drop) if n_drop else range(n_now)
        land0 = {n: b for b, n in DOUBLE}.get(n_now, 0)
        boxes = []
        for r in rects:
            x0 = A_ + r * dx; h = f(x0)               # left endpoints: each rectangle is as tall as f at its left edge
            hd = h * float(ease_back((k - (R4 + r)) / 0.5)) if n_drop else h * (0.85 + 0.15 * float(ease_back((k - land0) / 0.4)))
            gap = 1.0 if n_now <= 16 else 0.0
            boxes.append([(X(x0) + gap, Y(hd)), (X(x0 + dx) - gap, Y(hd)), (X(x0 + dx) - gap, Y(0)), (X(x0) + gap, Y(0))])
        fill_many(c, boxes, ST.b, 0.40 * (1 - smooth))
        if n_now <= 16: outline_many(c, boxes, mix(ST.b, ST.fg, 0.45), 2)
    if smooth > 0: fill(c, REGION, ST.d, min(0.75, 0.42 * smooth * (1 + 0.35 * kick)))
    poly(c, CURVE, ST.a, 7, glow=(0.5 + 0.8 * kick) * ST.glow)
    for xv in (A_, B_): poly(c, [(X(xv), Y(0)), (X(xv), Y(f(xv) + 0.35))], ST.c, 4)
    # words
    if k < TITLE + 0.8:                         # the question, whole, from frame 0
        a = 1 - float(ease_out((k - TITLE + 0.35) / 0.4))        # gone before the next title comes in: the two used to overlap for half a beat
        paste(c, tex(r'$?$', 300, ST.hx(ST.c)), X(2), Y(1.05), 1 + 0.06 * kick, a)
        paste(c, say('how do you measure the area', FONT, 64, ST.fg), W / 2, 372, 1, a)
        paste(c, say('of a curved shape?', FONT, 104, ST.a), W / 2, 466, 1 + 0.03 * kick, a)
        paste(c, say('start with rectangles. watch the error.', INTER, 42, ST.muted), W / 2, 1130, 1, a)
    if k >= TITLE:
        up = float(ease_out((k - TITLE) / 0.8))
        paste(c, say('the area under a curve', FONT, 60, ST.fg), W / 2, 404 - 20 * (1 - up), 1, up * (1 - window(k, R4 - 0.2, INF + Q(4, 2.5) - 0.2, 0.3)))
    paste(c, tex(r'$f(x) = 1 + x - \frac{x^2}{4}$', 44, ST.hx(ST.a)), W / 2, 498, 1, float(ease_out((k - TITLE) / 0.6)) * (1 - float(ease_out((k - (DER - 1)) / 1))))
    for xv, lab in ((A_, r'$a=0$'), (B_, r'$b=4$')): paste(c, tex(lab, 40, ST.hx(ST.c)), X(xv), Y(0) + 46, 1, float(ease_out((k - TITLE) / 0.5)))
    if R4 - 2 <= k < R4 + 0.2: paste(c, say('area = ?', FONT, 90, ST.c), X(2), Y(0.8), float(ease_back((k - R4 + 2) / 0.45)), 1 - float(ease_out((k - R4 + 0.3) / 0.5)))
    chips(c, ST, k, [(R4, R4 + 4, 1, 'slice it into rectangles', ST.b), (R4 + 4, INF, 2, 'double them every %s' % Q('bar', 'beat'), ST.b), (INF, INF + Q(4, 2.5), 3, 'infinitely thin', ST.c)], 392)
    if R4 <= k < INF + 0.2:
        fade = 1 - float(ease_out((k - (INF - 0.4)) / 0.5))
        if n_drop: est = sum(f(A_ + r) for r in range(n_drop)); lab = '%d of 4 rectangles' % n_drop
        else: est = left_sum(n_now); lab = '%d rectangles' % n_now
        paste(c, say(lab, INTER, 46, ST.muted), W / 2, 1105, 1, fade)
        paste(c, say('area ≈ %.4f' % est, MONO, 88, ST.fg), W / 2, 1195, 1 + 0.05 * kick, fade)
        if not n_drop or n_drop == 4:           # the error, once a whole row of rectangles is down: it quarters with every doubling
            paste(c, say('off by %.4f' % (EXACT - left_sum(n_now)), MONO, 56, ST.c), W / 2, 1290, 1, fade)
    if DOUBLE[2][0] <= k < INF + 0.2: paste(c, tex(r'$\sum_{i=0}^{n-1} f(x_i)\,\Delta x$', 48, ST.hx(ST.fg)), W / 2, 1418, float(ease_back((k - DOUBLE[2][0]) / 0.5)), 1 - float(ease_out((k - (INF - 0.4)) / 0.5)))
    if INF <= k < INF + Q(4.5, 2): paste(c, tex(r'$n \to \infty$', 150, ST.hx(ST.c)), W / 2, 1260, float(ease_back((k - INF) / 0.4)) * (1 + 0.06 * kick), 1 - float(ease_out((k - INF - Q(3.6, 1.2)) / 0.8)))
    if DER <= k < RES:
        g = 1 - float(ease_out((k - (RES - 1)) / Q(1, 0.8)))
        if not SHORT: paste(c, tex(r'$\lim_{n\to\infty}\ \sum_{i=0}^{n-1} f(x_i)\,\Delta x$', 54, ST.hx(ST.fg)), W / 2, 1150, 1, float(ease_out((k - 28) / 0.6)) * (1 - float(ease_out((k - 32) / 0.5))))
        up = 1.0 if SHORT else float(ease_out((k - 32) / 0.6)); e = float(ease_back((k - Q(30, DER)) / 0.5))
        paste(c, tex(r'$= \int_0^4 \left(1 + x - \frac{x^2}{4}\right)\,dx$', 58, ST.hx(ST.fg)), W / 2, 1330 - 215 * up, e * (1 - 0.14 * up), min(1, e) * g)
    if not SHORT and 32 <= k < 40:
        g = 1 - float(ease_out((k - 39) / 1))
        paste(c, tex(r'$= \left[\,x + \frac{x^2}{2} - \frac{x^3}{12}\,\right]_0^4$', 52, ST.hx(ST.fg)), W / 2, 1262, 0.9, float(ease_out((k - 32.3) / 0.6)) * g)
        paste(c, tex(r'$= 4 + 8 - \frac{16}{3}$', 52, ST.hx(ST.fg)), W / 2, 1360, 0.9, float(ease_out((k - 34) / 0.6)) * (1 - float(ease_out((k - CNT) / 0.3))))
    if CNT <= k:                                # counted up as a plain number; "20/3" only once it is 20/3
        cnt = EXACT * float(ease_out((k - CNT) / (SETTLE - CNT)))
        s = '= 20/3 ≈ %.3f' % EXACT if k >= SETTLE else '= %.3f' % cnt
        paste(c, say(s, MONO, 72 if k < RES else 84, ST.a), W / 2, 1365 if k < RES else 1140, float(ease_back((k - CNT) / 0.5)) * (1 + 0.05 * kick), 1)
    if RES <= k:
        paste(c, say('add up infinitely many,', FONT, 56, ST.fg), W / 2, 1240, 1, float(ease_out((k - RES) / 0.6)))
        paste(c, say('infinitely thin slices.', FONT, 56, ST.fg), W / 2, 1310, 1, float(ease_out((k - RES - Q(0.8, 0.6)) / 0.6)))
        e = float(ease_back((k - RES - Q(2, 1.4)) / 0.5)); paste(c, say("that's an integral.", FONT, 80, ST.a), W / 2, 1415, e, min(1, e))
    amp, ph = shake_at(k, HITS, ST)
    zoom = 1 + 0.05 * float(ease_in_out((k - R4) / (INF - R4))) * (1 - float(ease_in_out((k - INF) / Q(3, 2)))) + 0.010 * kick
    o = finish(c, k, amp, ph, zoom, X(2), Y(0.9), ST)
    return overlay_fixed(o, ST, k, CL.beats, CREDIT)

if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
