"""Math In Time: 1 + 1/4 + 1/9 + 1/16 + ... = pi²/6 (the Basel problem). Six bars.
python studio/mathviz/basel.py out.mp4 [--seed N] [--frames a,b,c]

A square of side 1/n has area 1/n². The squares are drawn to scale in a row, one a beat, and each one's area is
poured into a bar whose far mark is pi²/6 = 1.6449...; then the terms speed up (the count is on screen) and the bar
closes on the mark without crossing it. Every partial sum shown is computed. `terms` is how many squares are drawn
one at a time before it speeds up."""
from lab import *

SLUG, SEED, ST, CL, CREDIT, BG, FONT = setup('talk', 96)
SLOW = int(knob('terms', [6, 7, 8], SEED, 53))
GOAL = math.pi ** 2 / 6
BIG = 1000000
PS = np.cumsum(1.0 / np.arange(1, BIG + 1, dtype=np.float64) ** 2)       # PS[n-1]: the first n terms
assert PS[-1] < GOAL and GOAL - PS[-1] < 1.1e-6                          # the tail after n terms is under 1/n
GO = 3.0; FAST = GO + SLOW; FULL = 16.0
HITS = {FAST: 0.4, FULL: 0.6, END: 0.9}
U = 270.0; BASE = 790.0; GAP = 10.0                                    # the unit square is 270 px; its row stands on y 790
SHOW = 10
XS = [100.0]
for n in range(1, SHOW + 1): XS.append(XS[-1] + U / n + GAP)
BX0, BX1, BY = 130.0, 950.0, 970.0                                     # the bar: 0 .. 1.75 of area
BX = lambda v: BX0 + (BX1 - BX0) * v / 1.75
COLS = [ST.a, ST.b, ST.c, ST.d]

def terms(k):
    if k < GO: return 0
    if k < FAST: return int(math.floor(k - GO)) + 1
    u = min(1.0, (k - FAST) / (FULL - FAST))
    return int(round(SLOW * (BIG / SLOW) ** u))                        # geometric: 8 ... 1,000,000

def frame(i):
    k, kick, c = begin(CL, BG, i)
    show = shown(k)
    n = terms(k); seen = min(SHOW, n) if k >= GO else 0
    dim = 1.0
    for j in range(seen + 1, SHOW + 1):                    # the squares still to come, dim: the cover, then their places (never a blank frame)
        s = U / j; x = XS[j - 1]; fill(c, [(x, BASE), (x + s, BASE), (x + s, BASE - s), (x, BASE - s)], COLS[(j - 1) % 4], 0.30 - 0.16 * show)
    for j in range(1, seen + 1):
        s = U / j; x = XS[j - 1]; e = pop(k, GO + j - 1, 0.4) if (k >= GO and j <= SLOW) else 1.0
        e = min(e, 1.15); q = [(x, BASE), (x + s * e, BASE), (x + s * e, BASE - s * e), (x, BASE - s * e)]
        fill(c, q, COLS[(j - 1) % 4], 0.85 * dim)
        if j <= 4 and dim > 0.9: label(c, '1' if j == 1 else '1/%d' % j, FONT, [54, 44, 34, 28][j - 1], ST.bg, x + s / 2, BASE - s / 2, 1)
        if j <= 3 and dim > 0.9: label(c, 'area 1' if j == 1 else '1/%d' % (j * j), MONO, 34, ST.muted, x + s / 2, BASE + 36, 1)
    if k >= GO: label(c, 'side', INTER, 34, ST.muted, 106, BASE - U - 30, show, 'l')
    # the bar the areas are poured into
    fill(c, [(BX0, BY - 26), (BX1, BY - 26), (BX1, BY + 26), (BX0, BY + 26)], mix(ST.bg, ST.fg, 0.10), 1)
    if k >= GO and n:
        prev = 0.0
        for j in range(1, min(n, 40) + 1):
            v = PS[j - 1]; fill(c, [(BX(prev), BY - 26), (BX(v), BY - 26), (BX(v), BY + 26), (BX(prev), BY + 26)], COLS[(j - 1) % 4], 1); prev = v
        if n > 40: fill(c, [(BX(prev), BY - 26), (BX(PS[n - 1]), BY - 26), (BX(PS[n - 1]), BY + 26), (BX(prev), BY + 26)], ST.fg, 1)
    gx = BX(GOAL); poly(c, [(gx, BY - 46), (gx, BY + 46)], ST.c if k < FULL else ST.a, 4)
    label(c, '?' if k < FULL else 'π²/6', FONT, 44, ST.c if k < FULL else ST.a, gx, BY + 80, 0.4 + 0.6 * show)
    for v in (0, 1): label(c, str(v), MONO, 30, ST.muted, BX(v), BY + 60, show)
    hook(c, ST, k, kick, [('1 + 1/4 + 1/9 + 1/16 + …', 70, ST.fg, 330), ('add them forever.', 74, ST.fg, 1250), ('what do you get?', 110, ST.a, 1365)])
    chips(c, ST, k, [(GO, FAST, 1, 'squares of side 1, 1/2, 1/3 …', ST.a), (FAST, FULL, 2, 'keep adding their areas', ST.b), (FULL, END, 3, 'it never passes this mark', ST.c)])
    if GO <= k < END and n:
        put(c, '%s square%s' % (commas(n), '' if n == 1 else 's'), MONO, 54, ST.fg, 1200, 1)
        put(c, 'total area = %.6f' % PS[n - 1], FONT, 78, COLS[(min(n, SLOW) - 1) % 4] if n <= SLOW else ST.fg, 1300, 1, 1 + 0.03 * kick)
        if k >= FAST: put(c, 'still short of the mark by %.6f' % (GOAL - PS[n - 1]), INTER, 42, ST.muted, 1400, rise(k, FAST + 0.3))
        if k >= FULL: put(c, 'the mark is π²/6 = %.6f…' % GOAL, INTER, 46, ST.a, 1465, rise(k, FULL, 0.4))
    if k >= END:
        e = pop(k, END); paste(c, tex(r'$\sum_{n=1}^{\infty}\frac{1}{n^{2}}\ =\ \frac{\pi^{2}}{6}$', 64, ST.hx(ST.a)), W / 2, 1250, e * (1 + 0.04 * kick), min(1, e))
        put(c, '= %.4f…  Euler worked it out in 1734.' % GOAL, INTER, 42, ST.fg, 1422, rise(k, END + 1.4, 0.6))
        put(c, 'squares added up, and a circle’s number comes out.', INTER, 38, ST.muted, 1476, rise(k, END + 2.8, 0.6))
    return end(c, ST, CL, CREDIT, k, kick, HITS, 1.0, 540, 790)

if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
