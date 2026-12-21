"""Math In Time: "why do odd numbers always add up to a square?" Six bars.
python studio/mathviz/odds.py out.mp4 [--seed N] [--frames a,b,c]

A square of dots grows one L-shaped border a beat: the border round a k-1 square has 2k-1 dots, the k-th odd number,
so 1 + 3 + ... + (2n-1) = n x n. The running sum and the square are counted from the dots drawn. `side` (6..10) is
how far it goes, so the sum on the last frame differs from video to video."""
from lab import *

SLUG, SEED, ST, CL, CREDIT, BG, FONT = setup('talk', 96)
N = int(knob('side', [6, 7, 8, 9, 10], SEED, 31))
GO = 3.0                                                   # border k lands on beat GO + k - 1 (k = 1..N): the last by beat 12
SUM = GO + N + 0.5                                         # the formula
HITS = {GO + j: 0.25 for j in range(N)}; HITS.update({END: 0.9})
CX, CY, SPAN = 540.0, 800.0, 640.0
STEP = SPAN / N; R = STEP * 0.33
COLS = [ST.a, ST.b, ST.c, ST.d]

def cell(col, row):                                        # row 0 is the bottom row: the square grows up and to the right
    return CX - SPAN / 2 + (col + 0.5) * STEP, CY + SPAN / 2 - (row + 0.5) * STEP

def border(j):
    """The cells of border j (0-based): 2j + 1 of them, an L round the j x j square."""
    return [(j, r) for r in range(j + 1)] + [(cc, j) for cc in range(j - 1, -1, -1)]

assert all(len(border(j)) == 2 * j + 1 for j in range(N)) and sum(len(border(j)) for j in range(N)) == N * N

def frame(i):
    k, kick, c = begin(CL, BG, i)
    show = shown(k)
    if k < SUM:                                            # the whole square, dim: behind the question, then the empty places still to fill (never a blank frame)
        for j in range(N): dots(c, [cell(*p) for p in border(j)], R, mix(ST.bg, COLS[j % 4], 0.30), 1 - 0.55 * show)
    n = int(min(N, max(0, math.floor(k - GO) + 1))) if k >= GO else 0
    for j in range(n):
        since = k - (GO + j); e = float(ease_back(since / 0.4)) if j == n - 1 else 1.0
        dots(c, [cell(*p) for p in border(j)], R * e * (1 + (0.10 * kick if j == n - 1 else 0)), COLS[j % 4], show)
    if n and k < END + 6:                                  # the newest border, outlined: an L
        j = n - 1; x0, y0 = cell(0, 0); h = STEP / 2
        if j:
            L = [(x0 + j * STEP - h, y0 + h), (x0 + (j + 1) * STEP - h, y0 + h), (x0 + (j + 1) * STEP - h, y0 - (j + 1) * STEP + h), (x0 - h, y0 - (j + 1) * STEP + h), (x0 - h, y0 - j * STEP + h), (x0 + j * STEP - h, y0 - j * STEP + h)]
            poly(c, L, mix(ST.bg, COLS[j % 4], 0.8 * window(k, GO + j, GO + j + 0.9, 0.25) if n < N or k < SUM else 0), 3, closed=True)
    hook(c, ST, k, kick, [('why do odd numbers', 74, ST.fg, 318), ('always add up to', 74, ST.fg, 404), ('a square?', 132, ST.a, 1290)])
    chips(c, ST, k, [(GO, GO + 2, 1, 'start with 1 dot', ST.a), (GO + 2, SUM, 2, 'wrap it in an L: the next odd number', ST.b), (SUM, END, 3, 'the L always fits', ST.c)])
    if GO <= k < END and n:
        terms = [2 * j + 1 for j in range(n)]
        s = ' + '.join(str(t) for t in terms) if n <= 5 else '1 + 3 + 5 + … + %d' % terms[-1]
        e = pop(k, GO + n - 1, 0.35)
        put(c, s, MONO, 58, ST.fg, 1215, 1)
        put(c, '= %d = %d × %d' % (sum(terms), n, n), FONT, 92, COLS[(n - 1) % 4], 1325, 1, e * (1 + 0.04 * kick))
        put(c, 'this L has %d dot%s' % (terms[-1], '' if n == 1 else 's'), INTER, 42, ST.muted, 1425, window(k, GO + n - 1 + 0.1, min(SUM, GO + n) - 0.05, 0.25) if n < N else window(k, GO + n - 1 + 0.1, SUM, 0.3))
    if SUM <= k < END:
        paste(c, tex(r'$\sum_{k=1}^{n}\,(2k-1)\ =\ n^{2}$', 40, ST.hx(ST.fg)), W / 2, 1448, pop(k, SUM, 0.5), window(k, SUM, END - 0.4, 0.3))
    payoff(c, ST, k, kick, [('the first %d odd numbers' % N, ST.fg), ('= %d × %d = %d' % (N, N, N * N), ST.a)],
           ST.a, ['every odd number is the next L-shaped border.', 'so the total is always a perfect square.'], size=100)
    return end(c, ST, CL, CREDIT, k, kick, HITS, 1 + 0.02 * float(ease_in_out((k - GO) / 9)), CX, CY)

if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
