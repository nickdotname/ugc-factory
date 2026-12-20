"""Math In Time: "why is a² + b² = c²?" The rearrangement proof, six bars.
python studio/mathviz/pythag.py out.mp4 [--seed N] [--frames a,b,c]

Four copies of one right triangle sit in the corners of a square of side a + b: what is left over is the tilted
square on the hypotenuse, c². Three of them slide (pure translations, one a beat) until they pair into two a x b
rectangles: now what is left over is a² and b². Same big square, same four triangles, so the leftovers are equal.
`legs` is the triangle (a-b); every number shown is computed from it."""
from lab import *

SLUG, SEED, ST, CL, CREDIT, BG, FONT = setup('talk', 96)
A_, B_ = (int(v) for v in knob('legs', ['3-4', '2-3', '5-12', '8-15', '1-2', '4-7', '3-5', '6-8'], SEED, 37).split('-'))
C2 = A_ * A_ + B_ * B_; CI = math.isqrt(C2); WHOLE = CI * CI == C2
SPAN = 610.0; U = SPAN / (A_ + B_); OX, OY = 540 - SPAN / 2, 770 + SPAN / 2      # (0, 0) is the bottom-left corner
P = lambda x, y: (OX + x * U, OY - y * U)
a, b = float(A_), float(B_)
TRI = [[(0, 0), (a, 0), (0, b)], [(a + b, 0), (a + b, a), (a, 0)], [(a + b, a + b), (b, a + b), (a + b, a)], [(0, a + b), (0, b), (b, a + b)]]
MOVE = [(0, 0), (0, b), (-b, -a), (a, 0)]                  # where each slides to: two a x b rectangles
# the proof's own check: after the moves the triangles tile [0,a]x[0,b] and [a,a+b]x[b,a+b], area 2ab, leaving a² + b²
assert abs((a + b) ** 2 - 4 * (a * b / 2) - C2) < 1e-9
SEE, GO, EQ = 3.0, 8.0, 12.0                               # c² named; the slides on GO, GO+1, GO+2; a² + b² named
HITS = {SEE + 1: 0.4, GO: 0.3, GO + 1: 0.3, GO + 2: 0.3, EQ: 0.6, END: 0.9}

def moved(k):
    out = []
    for j, (t, m) in enumerate(zip(TRI, MOVE)):
        u = float(ease_in_out((k - (GO + j - 1)) / 0.8)) if j else 0.0
        out.append([P(x + m[0] * u, y + m[1] * u) for x, y in t])
    return out

def frame(i):
    k, kick, c = begin(CL, BG, i)
    show = shown(k); dim = 0.35 + 0.65 * show
    sq = [P(0, 0), P(a + b, 0), P(a + b, a + b), P(0, a + b)]
    fill(c, sq, mix(ST.bg, ST.fg, 0.07), 1)
    tris = moved(k)
    u = float(ease_in_out((k - GO) / 3.0))                 # 0: the c² picture; 1: the a² + b² picture
    if u < 1:                                              # what is left over, coloured: c²
        tilt = [P(a, 0), P(a + b, a), P(b, a + b), P(0, b)]
        fill(c, tilt, ST.a, (0.55 + 0.25 * kick) * dim * (1 - u) * (1 if k >= SEE or k < TITLE + 0.8 else 0.6))
    if u > 0:
        fill(c, [P(0, b), P(a, b), P(a, a + b), P(0, a + b)], ST.c, (0.6 + 0.2 * kick) * float(ease_out((k - (GO + 2.2)) / 0.6)))
        fill(c, [P(a, 0), P(a + b, 0), P(a + b, b), P(a, b)], ST.d, (0.6 + 0.2 * kick) * float(ease_out((k - (GO + 2.2)) / 0.6)))
    fill_many(c, tris, mix(ST.bg, ST.b, 0.85), dim)
    outline_many(c, tris, mix(ST.bg, ST.fg, 0.9 * dim), 3)
    poly(c, sq, mix(ST.bg, ST.fg, dim), 4, closed=True)
    big = lambda s, col, x, y, al: paste(c, text(s, F(FONT, 76), col, stroke=5, stroke_fill=ST.bg), x, y, 1, al)
    if show > 0:
        al = show * (1 - float(ease_out((k - GO) / 0.5)))
        cx, cy = P((a + b) / 2, (a + b) / 2); big('c²', ST.fg, cx, cy, al * rise(k, SEE, 0.4))
        for s, (x, y) in (('a', P(a / 2, 0)), ('b', P(a + b / 2, 0))): label(c, s, FONT, 48, ST.muted, x, y + 40, show)
        for s, (x, y) in (('b', P(0, b / 2)), ('a', P(0, b + a / 2))): label(c, s, FONT, 48, ST.muted, x - 40, y, show)
        al2 = float(ease_out((k - (GO + 2.4)) / 0.5))
        x, y = P(a / 2, b + a / 2); big('a²', ST.fg, x, y, al2)
        x, y = P(a + b / 2, b / 2); big('b²', ST.fg, x, y, al2)
    hook(c, ST, k, kick, [('why is', 74, ST.fg, 330), ('a² + b² = c²', 128, ST.a, 1270), ('true for every right triangle?', 50, ST.fg, 1385)])
    chips(c, ST, k, [(SEE, GO - 1, 1, '4 triangles in a square', ST.b), (GO - 1, EQ, 2, 'slide them. nothing changes size', ST.b), (EQ, END, 3, 'same square, same triangles', ST.c)])
    if SEE <= k < GO:
        put(c, 'what the triangles leave over:', INTER, 44, ST.fg, 1215, rise(k, SEE))
        put(c, 'c² = %d' % C2 if True else '', FONT, 100, ST.a, 1320, rise(k, SEE + 1, 0.3), pop(k, SEE + 1) * (1 + 0.04 * kick))
        put(c, 'the square on the long side (legs %d and %d)' % (A_, B_), INTER, 38, ST.muted, 1425, rise(k, SEE + 2))
    if GO <= k < EQ:
        n = int(min(3, math.floor(k - GO + 1)))
        put(c, 'slide %d of 3' % n, MONO, 58, ST.fg, 1215, 1)
        put(c, 'the leftover area cannot change', INTER, 44, ST.muted, 1300, rise(k, GO + 0.3))
    if EQ <= k < END:
        put(c, 'now the leftover is two squares:', INTER, 44, ST.fg, 1215, window(k, EQ, END - 0.4, 0.3))
        put(c, 'a² + b² = %d + %d' % (A_ * A_, B_ * B_), FONT, 92, ST.c, 1318, window(k, EQ + 0.5, END - 0.4, 0.3), pop(k, EQ + 0.5) * (1 + 0.04 * kick))
        put(c, '= %d = c²' % C2 + ('   (c = %d)' % CI if WHOLE else '   (c = √%d)' % C2), FONT, 70, ST.a, 1425, window(k, EQ + 2, END - 0.4, 0.3), pop(k, EQ + 2))
    payoff(c, ST, k, kick, [('a² + b² = c²', ST.a)], ST.a, ['same square. same four triangles.', 'so what is left over has to match.'], size=120)
    return end(c, ST, CL, CREDIT, k, kick, HITS, 1.0, 540, 770)

if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
